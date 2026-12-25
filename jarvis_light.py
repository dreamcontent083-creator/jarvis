"""JARVIS: гэрэлтүүлгийн шийдэл (давхаргат гэрэлтүүлэг): ерөнхий, далд, онцлох, чимэглэлийн гэрэл ба гэрлийн сценари.

Өнгөлгөө, чимэглэл (jarvis_finish), тавилгын байрлалаас гэрэл бүрийн байрыг тооцно. Таазны план, ханын дэлгээс, чадлын жагсаалт,
гэрлийн жагсаалт бүгд design()-ийн нэг үр дүнг хэрэглэдэг тул тоо, байрлал нь таарна. Хэмжээ мм.

Зарчим (эх сурвалж нь хуудсан дээр бичигдэнэ):
  товгор хана (чулуу, рейк): ханаас ≤ 300 мм зайд шугаман гэрэл, гадаргууг шүргэж сүүдэр гаргана;
  гөлгөр хана, зураг: 30° налуу чиглүүлэгч, тусах цэг h=1500; зураг ерөнхий гэрлээс ~3 дахин тод; 2700-3000K, CRI 90+.
Гэрлийн тоо урьдчилсан: гэрэлтүүлгийн түвшин, аваарын гэрлийг инженер тооцоолж батална.
"""
import math

import jarvis_acadpro as PR
import jarvis_finish as FN
import jarvis_lamps as LP
import jarvis_norms as NM

LIT, ACC, COVE, LINE = "I-LITE", "I-LITE-ACNT", "I-LITE-COVE", "I-LITE-LINE"
LAYERS = {ACC: (30, 25, "Continuous", "Онцлох, чимэглэлийн гэрэл"), COVE: (40, 35, "Continuous", "Далд LED тууз"),
          LINE: (30, 35, "Continuous", "Ширээний дээгүүр унжсан шугаман гэрэл")}
AIM_Z, AIM_DEG = 1500, 30           # чиглүүлэгчийн тусах өндөр, босоо шугамаас налуу
HANG, LINE_W, LINE_H = 2100, 60, 70  # ширээний дээгүүр унжсан шугаман гэрэл: доод ирмэгийн өндөр, их биеийн өргөн, өндөр
GRAZE, SLOT = 150, 150              # шүргэх гэрэл ханаас; тааз ба хананы хоорондох далд ховил
SPOT_CD = 5000                      # 10 Вт, 24° чиглүүлэгчийн төвийн гэрлийн хүч (жишиг)
UTIL = {"Г1": 0.6, "Г2": 0.3, "Г3": 0.25, "Г4": 0.4}      # ашиглалт x бохирдлын коэффициент (таамаг)

FIX = {   # код: (нэр, Вт, лм, бүлэг); ХГ, ТГ нь метрээр
    "ГЛ": ("LED хавтан 600x600, 4000K, UGR<19", 36, 3600, "Г1"),
    "ШГ": ("Унжсан шугаман LED, 4000K, UGR<19, метр", 30, 3300, "Г1"),
    "ЦГ-1": ("Цэгэн гэрэл Ø90, 3000K", 9, 900, "Г1"),
    "ЦГ-2": ("Цэгэн гэрэл Ø150, 3000-4000K", 18, 1800, "Г1"),
    "ХГ": ("Далд LED тууз, 2700K, метр", 6, 600, "Г2"),
    "ОГ": ("Чиглүүлэгч 24°, 3000K, CRI 90+", 10, 900, "Г3"),
    "ТГ": ("Хана шүргэх шугаман LED, 3000K, метр", 10, 900, "Г3"),
    "УГ": ("Унжсан гэрэл, 2700K", 15, 1200, "Г4"),
    "ХБ": ("Ханын бра, дээш доош, 2700K", 8, 500, "Г4"),
}
FIX.update(LP.fixtures())           # гэрлийн сангийн төрлүүд: УГ-1 ...
LINEAR = ("ШГ", "ХГ", "ТГ", LP.SHELF)
GROUPS = {"Г1": "ерөнхий", "Г2": "далд", "Г3": "онцлох", "Г4": "чимэглэл"}
SCENES = [   # нэр: Г1, Г2, Г3, Г4 (%)
    ("Ажил, цэвэрлэгээ", 100, 50, 0, 100), ("Өдөр, зочин угтах", 80, 80, 100, 100), ("Танилцуулга, кино", 10, 30, 0, 0),
    ("Орой, тансаг уур амьсгал", 10, 30, 100, 30), ("Шөнийн чиглүүлэг", 0, 10, 0, 0),
]
EVENING = 3
LUX = {"corridor": 100, "stairs": 100, "storage": 100, "living": 150, "bedroom": 100, "game": 200, "wc": 200, "other": 150}
COVE_ROOMS = ("reception", "dining", "living", "meeting", "manager", "bedroom", "game", "corridor")
SOURCES = "Эх сурвалж: Architect Magazine (хана шүргэх, угаах), Jon Gas Fine Art (зураг 30°, 3:1), EN 12464-1 (оффис)."


def furniture_fn(plan):
    if plan.get("purpose") in FN.HOME:
        import jarvis_house
        return jarvis_house.furniture
    import jarvis_interior
    return jarvis_interior.furniture if plan.get("purpose") in ("office", "cafe", "restaurant", "bar", "lounge") else None


def lux_target(zone):
    return NM.LUX.get(zone, LUX.get(zone, 150))


def panel_room(plan, zone):
    """600x600 хавтантай тааз үлдэх өрөө (ажлын талбай, гал тогоо, агуулах). Айлд хэрэглэхгүй."""
    return plan.get("purpose") not in FN.HOME and zone in ("open", "kitchen", "storage", "other")


def gypsum(plan, zone):
    """Гипсэн таазтай эсэх (таазны хүснэгт, материалын хэмжээнд)."""
    return not panel_room(plan, zone)


def spot_off(ceil, depth):
    """Чиглүүлэгчийн ханаас зай: тусах цэг рүү 30° налуу. Нарийн өрөөнд өрөөний талаас хэтрэхгүй."""
    return round(max(400, min((ceil - AIM_Z) * math.tan(math.radians(AIM_DEG)), depth * 0.45)) / 10) * 10


def _wash(plan, t):
    return bool(plan.get("light")) and t.get("mat") not in (None, "plaster") and t["mat"] not in FN.RELIEF


def on_wall(plan, t, ceil):
    """Нэг хананд тусах гэрэл: [(код, u0, u1, тусах z)]. Таазны план, дэлгээс хоёулаа үүнийг хэрэглэнэ."""
    if not plan.get("light") or t["wet"]:
        return []
    import jarvis_plan
    w, out = t["wall"], []
    if t.get("mat") in FN.RELIEF:
        out.append(("ТГ", 50, w["L"] - 50, 0))
    elif _wash(plan, t):
        tall = [(p, q) for n, p, q, z in FN._heights(w, ceil) if z > 1900]
        for a, b in jarvis_plan._subtract(0, w["L"], [(p, q) for _, p, q in w["open"]] + tall):
            if b - a >= 500:
                n = max(1, int(round((b - a) / 1100)))
                out += [("ОГ", a + (b - a) * (k + 0.5) / n, a + (b - a) * (k + 0.5) / n, AIM_Z) for k in range(n)]
    for code, a, z0, b, z1 in t.get("art", []):
        if code == "ХБ" or code == "ХЦ-1":
            continue
        n = 3 if code == "ЗР-3" else 1
        out += [("ОГ", a + (b - a) * (k + 0.5) / n, a + (b - a) * (k + 0.5) / n, z1) for k in range(n)]
    return out


def draw_on_wall(S, lamps, ceil):
    for code, a, b, z in lamps:
        if code == "ТГ":
            S.pl(ACC, [(a, ceil - 45), (b, ceil - 45), (b, ceil - 15), (a, ceil - 15)])
            n = max(1, int((b - a) // 600))
            for k in range(n):
                u = a + (b - a) * (k + 0.5) / n
                S.line(ACC, (u, ceil - 45), (u, ceil - 200))
        else:
            S.pl(ACC, [(a - 40, ceil), (a + 40, ceil), (a + 40, ceil - 50), (a - 40, ceil - 50)])
            low = max(z + 40, ceil - 450)
            for sg in (-1, 1):
                S.line(ACC, (a, ceil - 50), (a + sg * (ceil - 50 - low) * 0.32, low))


def _grid(w, d, lux, lm, util, step):
    """w x d м өрөөнд lux хангах (nx, ny): хоорондын зай 1.0-step м, бараг тэгш алхам."""
    lo = (max(1, math.ceil(w / step - 0.05)), max(1, math.ceil(d / step - 0.05)))
    hi = (max(lo[0], int(w / 1.0)), max(lo[1], int(d / 1.0)))
    need = lux * w * d / (lm * util)
    fits = [(a, b) for a in range(lo[0], hi[0] + 1) for b in range(lo[1], hi[1] + 1) if a * b >= need - 0.05]
    return min(fits, key=lambda t: t[0] * t[1] + 2 * abs(math.log((w / t[0]) / (d / t[1])))) if fits else hi


def panel_spots(rect, zone, lux=None, lines=()):
    """600x600 LED хавтангийн төвүүд: таазны тортой таарна. lux: хавтангаас авах хэсэг; lines: унжсан гэрлүүд, яг дээр нь хавтан тавихгүй."""
    import jarvis_interior as I
    x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    gx, gy = cx - 600 * math.floor((cx - x0) / 600), cy - 600 * math.floor((cy - y0) / 600)
    nx, ny = I._panels((x1 - x0) / 1000, (y1 - y0) / 1000, lux or NM.LUX.get(zone, 200))
    far = lambda p: all(_line_gap(p, q) >= 450 for q in lines)
    out = []
    for i in range(nx):
        for j in range(ny):
            lx, ly = x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny
            p = (gx + 600 * round((lx - gx - 300) / 600) + 300, gy + 600 * round((ly - gy - 300) / 600) + 300)
            if lines and (not far(p) or p in out):            # торны хамгийн ойрын сул нүд рүү
                p = min(((p[0] + 600 * a, p[1] + 600 * b) for a in range(-3, 4) for b in range(-3, 4)
                         if x0 + 300 <= p[0] + 600 * a <= x1 - 300 and y0 + 300 <= p[1] + 600 * b <= y1 - 300
                         and far((p[0] + 600 * a, p[1] + 600 * b)) and (p[0] + 600 * a, p[1] + 600 * b) not in out),
                        key=lambda q: math.dist(p, q), default=None)
            if p:
                out.append(p)
    return out


def _line_gap(p, q):
    """Цэгээс тэнхлэгийн дагуух шугам хүртэлх зай."""
    dx = max(min(q[0], q[2]) - p[0], 0, p[0] - max(q[0], q[2]))
    dy = max(min(q[1], q[3]) - p[1], 0, p[1] - max(q[1], q[3]))
    return math.hypot(dx, dy)


def hang_z(plan):
    """Унжсан шугаман гэрлийн доод ирмэгийн өндөр: толгойн дээгүүр, таазнаас дор хаяж 300 мм доош."""
    import jarvis_elev as EL
    return min(HANG, EL.ceiling_z(plan) - LINE_H - 300)


def desk_lines(plan, B, rect):
    """Оффисын ажлын болон хурлын ширээний яг дээгүүр, уртын дагуу нь унжсан шугаман гэрэл: [(x0, y0, x1, y1)].
    Нүүр тулсан хоёр эгнээнд дундуур нь нэг шугам."""
    if not (plan.get("light") and plan.get("deskled") and plan.get("purpose") == "office"):
        return []
    inside = lambda x, y: rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3]
    rows, out = {}, []
    for t in B.things:
        if t[0] == "desk" and inside((t[1] + t[3]) / 2, (t[2] + t[4]) / 2):
            x0, y0, x1, y1, side, vert = t[1:]
            face = (x1 if side < 0 else x0) if vert else (y1 if side < 0 else y0)       # эсрэг ширээтэй нийлсэн ирмэг
            rows.setdefault((vert, round(face)), []).append(((y0, y1) if vert else (x0, x1), side, (x0 + x1) / 2 if vert else (y0 + y1) / 2))
    for (vert, face), desks in rows.items():
        c = face if len({s for _, s, _ in desks}) == 2 else desks[0][2]
        runs = []
        for a, b in sorted(q for q, _, _ in desks):
            if runs and a - runs[-1][1] <= 450:                # дэлгүүрийн богино ширээний хоорондох зай
                runs[-1][1] = max(runs[-1][1], b)
            else:
                runs.append([a, b])
        for a, b in runs:
            L = 300 * math.floor((b - a - 200) / 300)          # 300 мм алхамтай угсардаг
            if L >= 900:
                p, q = (a + b - L) / 2, (a + b + L) / 2
                out.append((c, p, c, q) if vert else (p, c, q, c))
    for cx, cy, w, d in getattr(B, "tables", []):
        L = 300 * math.floor((max(w, d) - 300) / 300)
        if inside(cx, cy) and L >= 900:
            out.append((cx - L / 2, cy, cx + L / 2, cy) if w >= d else (cx, cy - L / 2, cx, cy + L / 2))
    return out


def hung_on(plan, rooms, t, ceil, near=2500):
    """Дэлгээс t дээр харагдах унжсан гэрлүүд: [("line", u0, u1, z) | ("lamp", төрөл, u, z) | ("shelf", u0, u1)]. Шугаман нь ханаас near мм,
    ширээний гэрэл нь 1.5 м дотор байгаа нь."""
    out = []
    for r in rooms:
        if (r["level"], r["idx"]) != (t["level"], t["idx"]):
            continue
        x0, y0, x1, y1 = r["rect"]
        uv = {"back": lambda x, y: (x - x0, y1 - y), "right": lambda x, y: (y1 - y, x1 - x),
              "front": lambda x, y: (x1 - x, y - y0), "left": lambda x, y: (y - y0, x - x0)}[t["side"]]
        for code, side, ax, ay, bx, by in r["strips"]:
            (u0, v0), (u1, v1) = uv(ax, ay), uv(bx, by)
            u0, u1 = min(u0, u1), max(u0, u1)
            if code == "ШГ" and min(v0, v1) <= near:
                out.append(("line", u0, u1, hang_z(plan)) if u1 - u0 > 1 else ("line", u0 - LINE_W / 2, u1 + LINE_W / 2, hang_z(plan)))
            elif code == LP.SHELF and side == t["side"]:
                out.append(("shelf", u0, u1))
        zone = {"dining": "table"}.get(r["zone"], r["zone"])
        bar = LP.pick(plan, "bar", ceil)
        for code, x, y, _ in r["fix"]:
            key = LP.KEY.get(code)
            u, v = uv(x, y)
            if key and v <= (near if r["zone"] in ("living", "bedroom") else 1500) and not any(o[0] == "lamp" and abs(o[2] - u) < LP.LAMPS[key]["d"] for o in out):
                own = LP.pick(plan, zone if zone in LP.PLACES else "table", ceil)
                if place_of(r, x, y) == "island":
                    out.append(("lamp", key, u, LP.pick(plan, "island", ceil)[1]))
                    continue
                out.append(("lamp", key, u, (own if own and own[0] == key and not over_bar(r, x, y) else bar or own)[1]))
    return sorted(set(out), key=str)


def over_bar(r, x, y):
    """Гэрэл барын тавцан дээр байгаа эсэх."""
    b = r.get("bar")
    return bool(b) and b[0] <= x <= b[2] and b[1] <= y <= b[3]


def place_of(r, x, y):
    """Гэрэл аль байрных вэ: jarvis_lamps.PLACES-ийн түлхүүр."""
    b, zone = r.get("island"), {"dining": "table"}.get(r["zone"], r["zone"])
    if b and b[0] <= x <= b[2] and b[1] <= y <= b[3]:
        return "island"
    return "bar" if over_bar(r, x, y) else zone if zone in LP.PLACES else "table"


def draw_hung(S, hung, ceil):
    """Дэлгээс дээр: гэрлийн их бие, таазнаас татсан утас. Хээ давхцуулахгүй хэсгүүдийг буцаана."""
    solid = []
    for h in hung:
        if h[0] == "line":
            _, a, b, z = h
            S.pl(LINE, [(a, z), (b, z), (b, z + LINE_H), (a, z + LINE_H)])
            n = max(1, math.ceil((b - a) / 1800))
            for u in [(a + b) / 2] if b - a < 300 else [a + 100 + (b - a - 200) * k / n for k in range(n + 1)]:
                S.line(LINE, (u, z + LINE_H), (u, ceil))
            solid.append((a, z, b, z + LINE_H))
        elif h[0] == "shelf":
            S.pl(ACC, [(h[1], 1478), (h[2], 1478), (h[2], 1498), (h[1], 1498)])
        else:
            _, key, u, z = h
            LP.draw(S, ACC, key, u, z, ceil)
            q = LP.LAMPS[key]
            solid.append((u - q["d"] / 2, z, u + q["d"] / 2, z + min(q["h"], LP.top(key))))
    return solid


def _row(a, b, d, want):
    """a-b шугамын дагуу хэдэн гэрэл: том (≥ 600 мм) гэрлийг цөөлнө. 0-1 хувиуд."""
    n = want if d < 600 else max(1, int(math.dist(a, b) // (d + 600)))
    return [(a[0] + (b[0] - a[0]) * (k + 0.5) / n, a[1] + (b[1] - a[1]) * (k + 0.5) / n) for k in range(n)]


def _bar_row(plan, B, rect, d):
    """Барын урд тавцангийн дээрх цэгүүд."""
    bar = getattr(B, "bar", None)
    if not bar:
        return []
    x0, y0, x1, y1 = bar["box"]
    if not (rect[0] <= (x0 + x1) / 2 <= rect[2] and rect[1] <= (y0 + y1) / 2 <= rect[3]):
        return []
    s = bar["side"]
    a, b = {"left": ((x1 - 300, y0 + 400), (x1 - 300, y1 - 400)), "right": ((x0 + 300, y0 + 400), (x0 + 300, y1 - 400)),
            "back": ((x0 + 400, y0 + 300), (x1 - 400, y0 + 300)), "front": ((x0 + 400, y1 - 300), (x1 - 400, y1 - 300))}[s]
    return _row(a, b, d, max(1, int(math.dist(a, b) // max(LP.PITCH, d + 400))))


def _island_row(B, rect, d):
    """Гал тогооны арлын тавцан дээрх эгнээ. Арлын хүрээнд сандлын зай багтсан тул тавцан нь гал тогооны талд 900 гүн."""
    for name, b, L, D in B.items:
        c = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        if name != "_island" or not (rect[0] <= c[0] <= rect[2] and rect[1] <= c[1] <= rect[3]):
            continue
        near = min((((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) for n, q, *_ in B.items if n == "_kitchen"), key=lambda p: math.dist(p, c), default=c)
        off, n = (D - 900) / 2, max(1, min(3, int(L // max(700, d + 400))))
        if abs(b[2] - b[0] - L) < 2:
            y = c[1] + (off if near[1] > c[1] else -off)
            box, row = (b[0], y - 450, b[2], y + 450), [(b[0] + L * (k + 0.5) / n, y) for k in range(n)]
        else:
            x = c[0] + (off if near[0] > c[0] else -off)
            box, row = (x - 450, b[1], x + 450, b[3]), [(x, b[1] + L * (k + 0.5) / n) for k in range(n)]
        return box, row
    return None, []


def pendants(plan, B, rect, zone, ceil):
    """Унжсан гэрлүүд: [(код, x, y)]. Сангаас сонгосон төрөлтэй бол тэр нь (jarvis_lamps), сонголтгүй хуучин зурагт ердийн УГ."""
    place = {"dining": "table", "living": "living", "bedroom": "bedroom", "meeting": "meeting", "reception": "reception"}.get(zone, "table")
    got = LP.pick(plan, place, ceil)
    pts = _pendants(B, rect, zone, LP.LAMPS[got[0]]["d"] if got else 0)
    out = [(LP.LAMPS[got[0]]["code"] if got else "УГ", x, y) for x, y in pts]
    bar = LP.pick(plan, "bar", ceil) if zone == "dining" else None
    if bar:
        v = LP.LAMPS[bar[0]]
        out += [(v["code"], x, y) for x, y in _bar_row(plan, B, rect, v["d"]) if all(math.dist((x, y), p) > 500 for p in pts)]
    isl = LP.pick(plan, "island", ceil)
    out += [(LP.LAMPS[isl[0]]["code"] if isl else "УГ", x, y) for x, y in _island_row(B, rect, LP.LAMPS[isl[0]]["d"] if isl else 0)[1]]
    return out


def _pendants(B, rect, zone, big=0):
    """Унжсан гэрлийн цэгүүд: ширээ, тавцангийн яг дээр. big: гэрлийн диаметр (том бол цөөлнө)."""
    inside = lambda x, y: rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3]
    if zone == "dining" and getattr(B, "lights", None):
        return [p for p in B.lights if inside(*p)]
    if zone == "meeting":
        for cx, cy, w, d in getattr(B, "tables", []):
            if inside(cx, cy):
                n = max(1, int(round(max(w, d) / 1000))) if big < 600 else max(1, int(max(w, d) // (big + 600)))
                return [(cx + w * ((k + 0.5) / n - 0.5), cy) if w >= d else (cx, cy + d * ((k + 0.5) / n - 0.5)) for k in range(n)]
    for name, box, L, D in B.items:
        c = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
        if not inside(*c):
            continue
        along_x = box[2] - box[0] >= box[3] - box[1]
        if name in ("_front_desk", "_dining") and big >= 600 and name == "_dining":
            return [c]
        if name == "_front_desk":           # тавцан нь ханаас 0.9-1.5 м-т, хүрээний гадна талд
            ax = abs(box[2] - box[0] - L) < 2 and abs(box[3] - box[1] - D) < 2
            if ax:
                y = box[1] + 1200 if box[1] - rect[1] < rect[3] - box[3] else box[3] - 1200
                return [(box[0] + (box[2] - box[0]) * k, y) for k in ((0.2, 0.5, 0.8) if big < 600 else (0.5,))]
            x = box[0] + 1200 if box[0] - rect[0] < rect[2] - box[2] else box[2] - 1200
            return [(x, box[1] + (box[3] - box[1]) * k) for k in ((0.2, 0.5, 0.8) if big < 600 else (0.5,))]
        if name == "_round_table" and B.plan.get("purpose") in FN.HOME:
            return [c]
        if name == "_dining":
            return [(c[0] + (box[2] - box[0]) * k, c[1]) if along_x else (c[0], c[1] + (box[3] - box[1]) * k) for k in (-0.2, 0.2)]
    if zone in ("living", "bedroom"):
        return [((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)]
    return []


def design(plan):
    """Өрөө бүрийн гэрэл: [{'level','idx','rect','zone','num','name','area','fix': [(код, x, y, хананы тал|None)],
    'strips': [(код, тал, x0, y0, x1, y1)], 'target', 'lux': {бүлэг: лк}}]. Барилгын координат, мм."""
    import jarvis_elev as EL
    fn = furniture_fn(plan)
    walls, ceil = {}, EL.ceiling_z(plan)
    for t in EL.collect(plan, fn):
        walls.setdefault((t["level"], t["idx"]), []).append(t)
    types, grid = PR.opening_types(plan), PR.shared_axes(plan)
    out = []
    for li in range(len(plan["levels"])):
        B, _ = PR.floor_ops(plan, li, 100, types, grid=grid, furniture_fn=fn, tables=False)
        for idx, (rect, r, num, area) in enumerate(B.room_rects):
            x0, y0, x1, y1 = rect
            w, d = (x1 - x0) / 1000, (y1 - y0) / 1000
            kind = EL._kind(r["name"])
            zone = FN.zone(plan, kind, r["name"])
            fix, strips, ts = [], [], walls.get((li, idx), [])
            for t in ts:
                depth = (y1 - y0) if t["side"] in ("back", "front") else (x1 - x0)
                for code, a, b, _z in on_wall(plan, t, ceil):
                    if code == "ТГ":
                        strips.append(("ТГ", t["side"], *EL.world(rect, t["side"], a, GRAZE), *EL.world(rect, t["side"], b, GRAZE)))
                    else:
                        fix.append(("ОГ", *EL.world(rect, t["side"], a, spot_off(ceil, depth)), t["side"]))
                fix += [("ХБ", *EL.world(rect, t["side"], (a[1] + a[3]) / 2, 60), t["side"]) for a in t.get("art", []) if a[0] == "ХБ"]
            lines = desk_lines(plan, B, rect)
            strips += [("ШГ", None, *q) for q in lines]
            lit = sum(math.dist(q[:2], q[2:]) for q in lines) / 1000 * FIX["ШГ"][2] * UTIL["Г1"] / max(area, 1)      # унжсан шугамын өгөх лк
            if panel_room(plan, zone):
                lux = NM.LUX.get(zone, 200)
                need = max(lux * 0.3, lux - lit)                       # гарц, булан харанхуй үлдэхгүй
                fix += [("ГЛ", x, y, None) for x, y in panel_spots(rect, zone, need, lines)]
            else:
                pend = [] if lines else pendants(plan, B, rect, zone, ceil)
                lux = lux_target(zone)
                code = "ЦГ-2" if lux >= 300 else "ЦГ-1"
                rail = zone in ("dining", "game") and LP.clean(plan.get("lamps")).get("general") == "track"
                code = LP.RAIL if rail else code
                keep = [(q[1:], max(450, LP.LAMPS[LP.KEY[q[0]]]["d"] / 2 + 150 if q[0] in LP.KEY else 0)) for q in pend] + [(f[1:3], 350) for f in fix]       # давхцуулахгүй зай
                clash = lambda p: any(math.dist(p, q) < m for q, m in keep) or any(_line_gap(p, q) < 350 for q in lines)
                rest = max(lux * 0.3, lux - lit - sum(FIX[q[0]][2] for q in pend) * UTIL["Г4"] / max(area, 1))    # унжсан гэрлийн хувь
                nx, ny = _grid(w, d, rest, FIX[code][2], UTIL["Г1"], 2.4)
                for i in range(nx):
                    for j in range(ny):
                        p = (x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny)
                        if clash(p):                                     # унжсан, онцлох гэрэлтэй давхцвал хажуу тийш
                            p = min(((p[0] + a, p[1] + b) for a in range(-600, 601, 200) for b in (range(-600, 601, 200) if not rail else (0,))
                                     if x0 + 200 < p[0] + a < x1 - 200 and y0 + 200 < p[1] + b < y1 - 200
                                     and not clash((p[0] + a, p[1] + b))), key=lambda q: math.dist(p, q), default=p)
                        fix.append((code, p[0], p[1], None))
                fix += [(c, x, y, None) for c, x, y in pend]
            if plan.get("lamps") and zone == "dining" and getattr(B, "bar", None):      # барын ар тавцангийн тавиурын доорх тууз
                for name, q, *_ in B.items:
                    if name == "_backbar" and x0 <= (q[0] + q[2]) / 2 <= x1 and y0 <= (q[1] + q[3]) / 2 <= y1:
                        s = B.bar["side"]
                        a, b = {"left": ((q[0] + 150, q[1] + 60), (q[0] + 150, q[3] - 60)), "right": ((q[2] - 150, q[1] + 60), (q[2] - 150, q[3] - 60)),
                                "back": ((q[0] + 60, q[3] - 150), (q[2] - 60, q[3] - 150)), "front": ((q[0] + 60, q[1] + 150), (q[2] - 60, q[1] + 150))}[s]
                        strips.append((LP.SHELF, s, *a, *b))
            if zone in COVE_ROOMS and gypsum(plan, zone):
                walled = {s[1] for s in strips if s[0] == "ТГ"}
                sides = [t for t in ts if t["side"] not in walled and not t["wall"]["glass"]]
                if zone == "corridor":                                   # коридорт нэг урт талд
                    sides = sorted(sides, key=lambda t: -t["wall"]["L"])[:0 if walled else 1]
                for t in sides:
                    p, q = EL.world(rect, t["side"], 50, SLOT / 2), EL.world(rect, t["side"], t["wall"]["L"] - 50, SLOT / 2)
                    strips.append(("ХГ", t["side"], *p, *q))
            g = dict.fromkeys(GROUPS, 0.0)
            for code, *_ in fix:
                g[FIX[code][3]] += FIX[code][2]
            for code, _, *q in strips:
                g[FIX[code][3]] += FIX[code][2] * math.dist(q[:2], q[2:]) / 1000
            out.append({"level": li, "idx": idx, "rect": rect, "zone": zone, "num": num, "name": r["name"], "area": area, "fix": fix,
                        "bar": tuple(B.bar["box"]) if zone == "dining" and getattr(B, "bar", None) else None, "island": _island_row(B, rect, 0)[0], "strips": strips, "target": lux_target(zone), "lux": {k: v * UTIL[k] / max(area, 1) for k, v in g.items()}})
    return out


def counts(rooms):
    """{код: тоо эсвэл метр}"""
    n = {}
    for r in rooms:
        for code, *_ in r["fix"]:
            n[code] = n.get(code, 0) + 1
        for code, _, *q in r["strips"]:
            n[code] = n.get(code, 0) + math.dist(q[:2], q[2:]) / 1000
    return {k: (round(n[k], 1) if k in LINEAR else n[k]) for k in FIX if k in n}


def scene_lux(room, k):
    return sum(room["lux"][g] * p / 100 for g, p in zip(GROUPS, SCENES[k][1:]))


def contrast(plan, room):
    """Оройн сценд зураг, онцлох хананд тусах гэрэл ерөнхийгөөс хэд дахин тод вэ (ойролцоо). Онцлох гэрэлгүй бол None."""
    if not any(f[0] == "ОГ" for f in room["fix"]):
        return None
    import jarvis_elev as EL
    h = max(500, EL.ceiling_z(plan) - AIM_Z)
    a = math.radians(AIM_DEG)
    spot = SPOT_CD * math.sin(a) / (h / math.cos(a)) ** 2 * 1e6 * SCENES[EVENING][3] / 100
    return spot / max(20, scene_lux(room, EVENING))


# ---------- Таазны план ----------
def reserve(plan):
    """floor_ops-ийн furniture_fn: таазны хуудсанд унжсан гэрлийн байрыг эзэлж, өрөөний дугаарыг давхцуулахгүй."""
    rooms = {(r["level"], r["idx"]): r for r in design(plan)}

    def fn(B, rect, room, door_zones):
        li = next(i for i, v in enumerate(plan["levels"]) if v is B.plan_lv)
        idx = next(i for i, v in enumerate(B.plan_lv["rooms"]) if v is room)
        r = rooms[(li, idx)]
        for code, x, y, _ in r["fix"]:
            if code.startswith("УГ") or code in LP.KEY:
                x, y = x + rect[0] - r["rect"][0], y + rect[1] - r["rect"][1]
                q = LP.LAMPS[LP.KEY[code]]["d"] / 2 + 90 if code in LP.KEY else 270
                B.boxes.append((x - q, y - q, x + q, y + q))
        for code, _, ax, ay, bx, by in r["strips"]:
            if code == "ШГ":
                dx, dy = rect[0] - r["rect"][0], rect[1] - r["rect"][1]
                B.boxes.append((min(ax, bx) + dx - 90, min(ay, by) + dy - 90, max(ax, bx) + dx + 90, max(ay, by) + dy + 90))
        return True
    return fn


def draw_plan(B, rects, rooms, grid):
    """rects: B.room_rects; rooms: design()-ийн энэ давхрын өрөөнүүд; grid(rect): 600x600 хавтангийн тор зурах функц."""
    for r in rooms:
        rect = rects[r["idx"]][0]
        dx, dy = rect[0] - r["rect"][0], rect[1] - r["rect"][1]
        x0, y0, x1, y1 = rect
        pan = any(f[0] == "ГЛ" for f in r["fix"])
        if pan:
            grid(rect)
        for code, side, ax, ay, bx, by in r["strips"]:
            q = 20 if code == "ХГ" else 35
            ax, bx, ay, by = ax + dx, bx + dx, ay + dy, by + dy
            if code == "ШГ":                    # их бие, хоёр үзүүрийн дүүжин
                q = LINE_W / 2
                B.pl(LINE, PR._rect(min(ax, bx) - q, min(ay, by) - q, max(ax, bx) + q, max(ay, by) + q), hatch=(LINE, "SOLID", 1))
                for x, y in ((ax, ay), (bx, by)):
                    B.circle(LINE, (x, y), 90)
                continue
            B.pl(COVE if code == "ХГ" else ACC, PR._rect(min(ax, bx) - q, min(ay, by) - q, max(ax, bx) + q, max(ay, by) + q),
                 hatch=(COVE if code == "ХГ" else ACC, "SOLID", 1))
        rows = {}
        for code, x, y, _ in r["fix"]:
            if code == LP.RAIL:
                rows.setdefault(round(y), []).append(x)
        for y, xs in rows.items():              # чиглүүлэгчийн зам
            B.line(LIT, (max(x0, min(xs) - 300 + dx), y + dy), (min(x1, max(xs) + 300 + dx), y + dy))
        for code, x, y, side in r["fix"]:
            x, y = x + dx, y + dy
            if code == LP.RAIL:
                B.circle(LIT, (x, y), 45)
                B.pl(LIT, PR._rect(x - 45, y + 45, x + 45, y + 190))
            elif code in LP.KEY:                # сангийн унжсан гэрэл: бодит диаметрээр
                q = LP.LAMPS[LP.KEY[code]]["d"] / 2
                B.circle(ACC, (x, y), q)
                for a, b in (((x - q - 80, y), (x + q + 80, y)), ((x, y - q - 80), (x, y + q + 80))):
                    B.line(ACC, a, b)
            elif code == "ГЛ":
                B.pl(LIT, PR._rect(x - 300, y - 300, x + 300, y + 300))
                B.line(LIT, (x - 300, y - 300), (x + 300, y + 300))
                B.line(LIT, (x - 300, y + 300), (x + 300, y - 300))
            elif code.startswith("ЦГ"):
                rad = 75 if code == "ЦГ-1" else 110
                hit = lambda p: any(PR._overlap((p[0] - rad, p[1] - rad, p[0] + rad, p[1] + rad), b) for b in B.boxes)
                p = (x, y)
                if hit(p):                      # өрөөний дугаартай давхцуулахгүй
                    p = min(((x + a, y + b) for a in range(-900, 901, 150) for b in range(-900, 901, 150)
                             if x0 + 200 < x + a < x1 - 200 and y0 + 200 < y + b < y1 - 200 and not hit((x + a, y + b))),
                            key=lambda q: math.dist(q, (x, y)), default=p)
                B.circle(LIT, p, rad)
                if code == "ЦГ-2":
                    B.circle(LIT, p, 55)
            elif code == "УГ":
                B.circle(ACC, (x, y), 180)
                B.line(ACC, (x - 260, y), (x + 260, y))
                B.line(ACC, (x, y - 260), (x, y + 260))
            else:
                ux, uy = {"back": (0, 1), "front": (0, -1), "left": (-1, 0), "right": (1, 0)}[side]
                if code == "ОГ":                # чиглэл нь хана руу
                    B.circle(ACC, (x, y), 60)
                    B.pl(ACC, [(x + ux * 260, y + uy * 260), (x + uy * 60, y + ux * 60), (x - uy * 60, y - ux * 60)],
                         hatch=(ACC, "SOLID", 1))
                else:                           # бра
                    B.pl(ACC, [(x + ux * 60 + uy * 100, y + uy * 60 + ux * 100), (x + ux * 60 - uy * 100, y + uy * 60 - ux * 100),
                               (x - ux * 110, y - uy * 110)])
        if not pan:
            h = B.h(1.6)
            for fx, fy in [(a, b) for b in (0.18, 0.82, 0.35, 0.65) for a in (0.5, 0.25, 0.75)]:
                c = (x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy)
                box = (c[0] - 1.6 * h, c[1] - h, c[0] + 1.6 * h, c[1] + h)
                busy = [(f[1] + dx - 200, f[2] + dy - 200, f[1] + dx + 200, f[2] + dy + 200) for f in r["fix"]]
                if not any(PR._overlap(box, b) for b in list(B.boxes) + busy):
                    B.text("I-CLNG", "ГТ", c, 2.0)
                    B.boxes.append(box)
                    break


def legend(rooms):
    """Таазны хуудасны хүснэгтийн мөр: энэ давхарт байгаа гэрлүүд, тоотой нь."""
    n = counts(rooms)
    return [(k, f"{FIX[k][0].replace(', метр', '')} ({FIX[k][3]}), " + (f"{n[k]:.0f} м" if k in LINEAR else f"{n[k]} ш")) for k in n]


# ---------- Гэрэлтүүлгийн шийдлийн хуудас ----------
def _section(D, x, y, ceil, sc_spot):
    """1:20 огтлол: зүүн талд товгор хана шүргэх гэрэл, далд ховил; баруун талд зураг онцлох чиглүүлэгч."""
    W = 2300
    P = lambda u, z: (x + u, y + z)
    rc = lambda lay, a, z0, b, z1, **k: D.pl(lay, [P(a, z0), P(b, z0), P(b, z1), P(a, z1)], **k)
    top = ceil + 300
    wall = ("A-WALL-HATCH", "ANSI31", 0.45 * D.sc)
    rc("A-WALL-INT", -120, 0, 0, top, hatch=wall)
    rc("A-WALL-INT", W, 0, W + 120, top, hatch=wall)
    rc("A-WALL-EXT", -120, top, W + 120, top + 120)
    D.line("A-WALL-EXT", P(-120, 0), P(W + 120, 0))
    rc("I-CLNG", SLOT, ceil, W - SLOT, ceil + 25)                         # гипсэн тааз, хоёр талдаа ховилтой
    for u in (SLOT, W - SLOT):
        rc("I-CLNG", u - 12, ceil, u + 12, ceil + 120)
    z, k = 80, 0
    while z < ceil:                                                        # товгор чулуу
        h, t = (150, 220, 180, 250)[k % 4], (30, 45, 25, 40)[k % 4]
        rc("I-WALL-ARTS", 0, z, t, min(z + h, ceil + 100))
        z, k = z + h, k + 1
    rc(ACC, GRAZE - 45, ceil + 60, GRAZE - 15, ceil + 90, hatch=(ACC, "SOLID", 1))
    D.line(ACC, P(GRAZE - 30, ceil + 60), P(30, 300))
    D.line(ACC, P(GRAZE - 30, ceil + 60), P(35, ceil - 900))
    rc(COVE, W - SLOT + 20, ceil + 60, W - SLOT + 50, ceil + 90, hatch=(COVE, "SOLID", 1))
    D.line(COVE, P(W - SLOT + 35, ceil + 90), P(W - 5, ceil + 200))
    D.line(COVE, P(W - SLOT + 35, ceil + 90), P(W - 5, ceil - 250))
    rc("I-DECO", W - 30, AIM_Z - 400, W, AIM_Z + 400)
    s = (W - sc_spot, ceil)
    rc(ACC, s[0] - 45, ceil, s[0] + 45, ceil + 110)
    for z in (AIM_Z - 400, AIM_Z, AIM_Z + 400):
        D.line(ACC, P(s[0], ceil), P(W - 30, z))
    D.dim(P(W - sc_spot, ceil), P(W, ceil), P(W - sc_spot / 2, ceil - 350))
    D.dim(P(W + 120, 0), P(W + 120, AIM_Z), P(W + 120 + D.h(7), AIM_Z / 2))
    D.dim(P(W + 120, 0), P(W + 120, ceil), P(W + 120 + D.h(14), ceil / 2))
    D.dim(P(0, top + 120), P(GRAZE, top + 120), P(GRAZE / 2, top + 120 + D.h(5)), P(GRAZE / 2 + D.h(7), top + 120 + D.h(5)))
    T = "A-ANNO-TEXT"
    for s_, at in (("ТГ: товгор хана шүргэсэн гэрэл", (240, ceil - 700)), ("чулуу, рейкний сүүдрийг тодруулна", (240, ceil - 800)),
                   ("ОГ: 30° налуу чиглүүлэгч", (560, 1050)), ("зураг, гөлгөр хавтан тодруулна", (560, 950)),
                   ("ХГ: далд ховил, 2700K", (900, ceil + 180))):
        D.text(T, s_, P(*at), 2.2, "l")
    D.text(T, f"Далд ба онцлох гэрлийн огтлол  М 1:{D.sc}", P(W / 2, -D.h(9)), 3.0)


def kinds_used(plan, rooms, ceil):
    """Зурагт орсон сангийн гэрлүүд: [(байр, төрөл, доод ирмэгийн өндөр, тоо)]."""
    n = {}
    for r in rooms:
        for code, x, y, _ in r["fix"]:
            if code in LP.KEY:
                place = place_of(r, x, y)
                n[place] = n.get(place, 0) + 1
    return [(p, *LP.pick(plan, p, ceil), n[p]) for p in LP.PLACES if p in n]


def lamp_places(plan):
    """Зурагт гэрэл унждаг байрууд: jarvis_lamps.PLACES-ийн түлхүүрүүд, замтай гэрэл тавьж болох заалтай бол "general" ч."""
    import jarvis_elev as EL
    probe = dict(plan, light=True, lamps=LP.choose("scandinavian"))
    rooms = design(probe)
    out = {p for p, *_ in kinds_used(probe, rooms, EL.ceiling_z(probe))}
    return out | ({"general"} if any(r["zone"] in ("dining", "game") for r in rooms) else set())


def lamp_report(plan):
    """["барын тавцан: Ил чийдэн (Эдисон) Ø95, доод ирмэг 1900 мм, 5 ш"]"""
    import jarvis_elev as EL
    ceil = EL.ceiling_z(plan)
    return [f"{LP.PLACES[p][0]}: {LP.LAMPS[k]['name']} Ø{LP.LAMPS[k]['d']}, доод ирмэг шалнаас {z:.0f} мм, {n} ш" for p, k, z, n in kinds_used(plan, design(plan), ceil)]


def _types(D, x0, W, H, kinds, ceil):
    """1:20: гэрэл бүр ширээ, тавцангийнхаа дээр, хэмжээтэй."""
    T, step = "A-ANNO-TEXT", W / len(kinds)
    base = H - ceil - D.h(22)
    for i, (place, key, z, n) in enumerate(kinds):
        v, c = LP.LAMPS[key], x0 + step * (i + 0.5)
        half = min(step / 2 - D.h(4), 900)
        D.line("A-WALL-EXT", (c - half, base), (c + half, base))
        D.line("A-WALL-EXT", (c - half, base + ceil), (c + half, base + ceil))
        S = D.sub(c, base) if hasattr(D, "sub") else __import__("jarvis_elev")._Sub(D, c, base)
        LP.draw(S, ACC, key, 0, z, ceil)
        top = {"table": 750, "meeting": 750, "bar": 1100, "reception": 1100, "island": 900}.get(place, 0)
        q = min(half - D.h(12), 450)
        if top:
            S.pl("I-FURN", [(-q, top - 40), (q, top - 40), (q, top), (-q, top)])
            for u in (-q + 60, q - 60):
                S.line("I-FURN", (u, 0), (u, top - 40))
            D.dim((c + q, base + top), (c + q, base + z), (c + q + D.h(4), base + (top + z) / 2))
        D.dim((c - q, base), (c - q, base + z), (c - q - D.h(4), base + z / 2))
        r = v["d"] / 2
        D.dim((c - r, base + z), (c + r, base + z), (c, base + z - D.h(5)), (c, base + z - D.h(2.7)) if v["d"] >= 200 else (c + r + D.h(7), base + z - D.h(5)))
        per = max(14, int(step / D.sc / 1.75))
        words, lines = f"{v['code']} {v['name']}".split(), [""]
        for w in words:
            if len(lines[-1]) + len(w) + 1 > per and lines[-1]:
                lines.append("")
            lines[-1] = (lines[-1] + " " + w).strip()
        for k, s in enumerate(lines[:3] + [f"{LP.PLACES[place][0]}, {n} ш", f"{v['w']} Вт, {v['lm']} лм, {v['k']}K"]):
            D.text(T, s, (c, base - D.h(8 + 5 * k)), 2.5 if k < len(lines[:3]) else 2.2)
    for k, s in enumerate(["Ширээ, тавцангаас 760-910 мм дээш. Хүн явдаг газарт доод ирмэг шалнаас 2130 мм-ээс доошгүй.",
                           "Загвар, Вт, лм нь жишиг. Худалдаж авах загварын паспортоор солино.", LP.SOURCES]):
        D.text("A-ANNO-TABL", s, (x0 + D.h(6), D.h(20 - 5 * k)), 2.0, "l")


def sheets(plan, x0):
    """[(гарчиг, Builder, төв, масштаб)]: гэрлийн жагсаалт, сценари, өрөө бүрийн түвшин, огтлол."""
    if not plan.get("light"):
        return []
    import jarvis_elev as EL
    rooms, ceil = design(plan), EL.ceiling_z(plan)
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    sc = 20
    n = counts(rooms)
    body = [(k, FIX[k][0], FIX[k][3], f"{n[k]:g}", str(FIX[k][1]), f"{FIX[k][1] * n[k]:.0f}") for k in n]
    body.append(("", "Нийт", "", "", "", f"{sum(FIX[k][1] * n[k] for k in n):.0f}"))
    rrows = []
    for r in rooms:
        c = contrast(plan, r)
        work = r["lux"]["Г1"] + r["lux"]["Г4"]
        rrows.append((r["num"], r["name"][:24], str(r["target"]), f"{work:.0f}", f"{scene_lux(r, EVENING):.0f}", f"{c:.0f}x" if c else "-"))
    cols = [("№", 11), ("Өрөө", 46), ("Зорилт, лк", 20), ("Г1+Г4, лк", 20), ("Орой, лк", 18), ("Онцлох", 15)]
    out = []

    def page(first):
        D = PR.Builder(sc)
        out.append(("Гэрэлтүүлгийн шийдэл" if first else f"Гэрэлтүүлгийн шийдэл {len(out) + 1}", D, (x0 + vw * sc / 2, vh * sc / 2), sc))
        return D
    D = page(True)
    top = (vh - 14) * sc
    _section(D, x0 + 12 * sc, 22 * sc, min(ceil, 3300), spot_off(min(ceil, 3300), 4000))
    x = x0 + 165 * sc
    y = PR._table(D, x, top, "Гэрлийн жагсаалт", [("Тэмдэг", 15), ("Нэр", 86), ("Бүлэг", 14), ("Тоо", 15), ("Вт", 11), ("Нийт, Вт", 18)], body, row_mm=6)
    y = PR._table(D, x, y - D.h(11), "Гэрлийн сценари, бүлгийн асаалт %", [("№", 8), ("Сценари", 71)] + [(f"{g} {GROUPS[g]}", 20) for g in GROUPS],
                  [(str(i + 1), s[0], *map(str, s[1:])) for i, s in enumerate(SCENES)], row_mm=6)
    notes = ["Г1-Г4 бүлэг бүр тусдаа шугам, димертэй (DALI эсвэл ухаалаг унтраалга).", "Онцлох гэрэл CRI 90+. Амралт, зочны хэсэгт 2700-3000K.",
             "Лк нь урьдчилсан тооцоо. Инженер тооцоолж батална, аваарын гэрлийг тусад нь төлөвлөнө.",
             "Онцлох: оройн сценд зураг, хана ерөнхий гэрлээс хэд дахин тод (жишиг 3x).", SOURCES]
    free = y / sc - 11 - 4 - 5 * len(notes)
    rh = next((h for h in (6, 5.4, 4.8) if (len(rrows) + 1) * h <= free), 6)        # нэг хоёр мөрөөс болж илүү хуудас гаргахгүй
    room_left = int(free // rh) - 1
    part, rest = (rrows, []) if len(rrows) <= room_left else (rrows[:max(0, room_left)], rrows[max(0, room_left):])
    if part:
        y = PR._table(D, x, y - D.h(11), "Өрөөний гэрэлтүүлэг", cols, part, row_mm=rh)
    for i, s in enumerate(notes):
        D.text("A-ANNO-TABL", s, (x, y - D.h(6 + 5 * i)), 2.0, "l")
    while rest:
        x0 += vw * sc + 5000
        D = page(False)
        for c in range(2):
            if rest:
                PR._table(D, x0 + (10 + 150 * c) * sc, top, "Өрөөний гэрэлтүүлэг, үргэлжлэл", cols, rest[:32], row_mm=6)
                rest = rest[32:]
    kinds = kinds_used(plan, rooms, ceil)
    if kinds:
        x0 += vw * sc + 5000
        D = PR.Builder(sc)
        out.append(("Гэрлийн төрөл, өлгөх өндөр", D, (x0 + vw * sc / 2, vh * sc / 2), sc))
        _types(D, x0, vw * sc, vh * sc, kinds, ceil)
    return out


def check(plan, rooms):
    """[(төлөв, нэр, тайлбар)]"""
    low = [f"{r['num']} {r['lux']['Г1'] + r['lux']['Г4']:.0f}/{r['target']} лк" for r in rooms if r["lux"]["Г1"] + r["lux"]["Г4"] < r["target"] * 0.9]
    con = [contrast(plan, r) for r in rooms if contrast(plan, r)]
    out = [("warn" if low else "pass", "Ерөнхий гэрэлтүүлэг зорилтот түвшинд (урьдчилсан, инженер батална)", ", ".join(low[:5]) or "бүх өрөөнд хүрсэн")]
    if con:
        out.append(("pass" if min(con) >= 3 else "warn", "Онцлох гэрэл ерөнхийгөөс ≥ 3 дахин тод (оройн сценари, ойролцоо)", f"{min(con):.1f}-{max(con):.1f} дахин"))
    return out


def report(rooms):
    n = counts(rooms)
    return "\n".join(f"• {FIX[k][0].replace(', метр', '')} ({k}): " + (f"{n[k]:.0f} м" if k in LINEAR else f"{n[k]} ш") for k in n)
