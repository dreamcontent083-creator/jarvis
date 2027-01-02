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
import jarvis_ceiling as CL
import jarvis_finish as FN
import jarvis_form as FM
import jarvis_walls as WD
import jarvis_kitchen as KT
import jarvis_lamps as LP
import jarvis_sconce as SC
import jarvis_norms as NM
import jarvis_plan

LIT, ACC, COVE, LINE, SLATS, DUCT = "I-LITE", "I-LITE-ACNT", "I-LITE-COVE", "I-LITE-LINE", "I-CLNG-SLAT", "I-CLNG-DUCT"
LAYERS = {ACC: (30, 25, "Continuous", "Онцлох, чимэглэлийн гэрэл"), COVE: (40, 35, "Continuous", "Далд LED тууз"),
          LINE: (30, 35, "Continuous", "Ширээний дээгүүр унжсан шугаман гэрэл"),
          "I-CLNG-EDGE": (7, 25, "Continuous", "Таазны түвшний ирмэг, соронзон зам"),
          DUCT: (8, 15, "Continuous", "Ил агааржуулалтын хоолой, кабелийн тавиур (жишиг)"),
          SLATS: (32, 9, "Continuous", "Таазны модон рейк")}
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
    "ШЛ": ("Таазанд суулгасан LED профайл, 3000K, метр", 9, 800, "Г1"),
    **{v[0]: (v[5], v[3], v[4], "Г1") for v in CL.MODS.values()},      # соронзон замын модулиуд: СЗ, СЗ-1 ...
    "ХГ": ("Далд LED тууз, 2700K, метр", 6, 600, "Г2"),
    "ОГ": ("Чиглүүлэгч 24°, 3000K, CRI 90+", 10, 900, "Г3"),
    "ХЛ": ("Ханын загварын далд LED, 2700K, метр", 6, 600, "Г2"),
    "ТГ": ("Хана шүргэх шугаман LED, 3000K, метр", 10, 900, "Г3"),
    "УГ": ("Унжсан гэрэл, 2700K", 15, 1200, "Г4"),
    "ХБ": ("Ханын бра, дээш доош, 2700K", 8, 500, "Г4"),
}
FIX.update(LP.fixtures())           # гэрлийн сангийн төрлүүд: УГ-1 ...
FIX.update(SC.fixtures())           # ханын гэрлийн төрлүүд: ХБ-1 ...
LINEAR = ("ШГ", "ШЛ", "ХГ", "ХЛ", "ТГ", LP.SHELF)
GROUPS = {"Г1": "ерөнхий", "Г2": "далд", "Г3": "онцлох", "Г4": "чимэглэл"}
SCENES = [   # нэр: Г1, Г2, Г3, Г4 (%)
    ("Ажил, цэвэрлэгээ", 100, 50, 0, 100), ("Өдөр, зочин угтах", 80, 80, 100, 100), ("Танилцуулга, кино", 10, 30, 0, 0),
    ("Орой, тансаг уур амьсгал", 10, 30, 100, 30), ("Шөнийн чиглүүлэг", 0, 10, 0, 0),
]
EVENING = 3
LUX = {"treat": 150, "sauna": 100, "pool": 150, "change": 150, "relax": 100, "groom": 500, "lab": 300, "corridor": 100, "stairs": 100, "storage": 100, "living": 150, "bedroom": 100, "game": 200, "wc": 200, "other": 150}
COVE_ROOMS = ("reception", "dining", "living", "meeting", "manager", "bedroom", "game", "corridor", "treat", "pool", "relax")
SOURCES = "Эх сурвалж: Architect Magazine (хана шүргэх, угаах), Jon Gas Fine Art (зураг 30°, 3:1), EN 12464-1 (оффис)."


def furniture_fn(plan):
    if plan.get("purpose") in FN.HOME:
        import jarvis_house
        return jarvis_house.furniture
    import jarvis_interior
    return jarvis_interior.furniture if plan.get("purpose") in PR.PUBLIC else None


def lux_target(zone, plan=None):
    return plan and NM.lux_of(plan, zone) or NM.LUX.get(zone, LUX.get(zone, 150))


def panel_room(plan, zone):
    """600x600 хавтантай тааз үлдэх өрөө (ажлын талбай, гал тогоо, агуулах). Айлд хэрэглэхгүй."""
    if zone == "open" and (plan.get("ceilings") or {}).get("open"):      # ажлын талбай ч загвартай таазтай (v23.1)
        return False
    return plan.get("purpose") not in FN.HOME and zone in ("open", "kitchen", "storage", "other")


def gypsum(plan, zone):
    """Гипсэн таазтай эсэх (таазны хүснэгт, материалын хэмжээнд)."""
    return not panel_room(plan, zone)


def spot_off(ceil, depth):
    """Чиглүүлэгчийн ханаас зай: тусах цэг рүү 30° налуу. Нарийн өрөөнд өрөөний талаас хэтрэхгүй."""
    return round(max(400, min((ceil - AIM_Z) * math.tan(math.radians(AIM_DEG)), depth * 0.45)) / 10) * 10


def _wash(plan, t):
    return bool(plan.get("light")) and t.get("mat") not in (None, "plaster") and t["mat"] not in FN.RELIEF and WD.TYPES.get(t["mat"], {}).get("light") != "led"      # өөрийн далд гэрэлтэй загварт чиглүүлэгч хэрэггүй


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
        if code.startswith("ХБ") or code == "ХЦ-1":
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
        for side, x, y, z0, z1 in ((r.get("ceil") or {}).get("mag") or {}).get("drops", ()):
            if side == t["side"]:
                out.append(("rail", uv(x, y)[0], z0, z1, 280 if (CL.MODS["grille"][0], x, y, side) in r["fix"] else 600))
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
        elif h[0] == "rail":                                 # соронзон зам хана дагуу буусан хэсэг, модуль нь голд
            _, u, a, b, L = h
            S.pl("I-CLNG-EDGE", [(u - 14, a), (u + 14, a), (u + 14, b), (u - 14, b)])
            z = (a + b) / 2
            S.pl(LIT, [(u - 24, z - L / 2), (u + 24, z - L / 2), (u + 24, z + L / 2), (u - 24, z + L / 2)])
            S.line(LIT, (u, z - L / 2), (u, z + L / 2))
            solid.append((u - 30, a, u + 30, b))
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
    """Гал тогооны арлын тавцан дээрх эгнээ. Арлын хүрээнд сандлын зай багтсан бол тавцан нь гал тогооны талдаа."""
    for name, b, L, D in B.items:
        c = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        if name != "_island" or not (rect[0] <= c[0] <= rect[2] and rect[1] <= c[1] <= rect[3]):
            continue
        near = min((((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) for n, q, *_ in B.items if n == "_kitchen"), key=lambda p: math.dist(p, c), default=c)
        half = KT.island_top(D) / 2
        off, n = D / 2 - half, max(1, min(3, int(L // max(700, d + 400))))
        if abs(b[2] - b[0] - L) < 2:
            y = c[1] + (off if near[1] > c[1] else -off)
            box, row = (b[0], y - half, b[2], y + half), [(b[0] + L * (k + 0.5) / n, y) for k in range(n)]
        else:
            x = c[0] + (off if near[0] > c[0] else -off)
            box, row = (x - half, b[1], x + half, b[3]), [(x, b[1] + L * (k + 0.5) / n) for k in range(n)]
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
    if getattr(B, "lights", None) and (zone == "dining" or B.plan.get("purpose") in jarvis_plan.SHOPS):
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
        if name == "_dining" and L < D:       # нягт тавьсан 4 хүний ширээ: голд нь нэг гэрэл
            return [c]
        if name == "_dining":
            return [(c[0] + (box[2] - box[0]) * k, c[1]) if along_x else (c[0], c[1] + (box[3] - box[1]) * k) for k in (-0.2, 0.2)]
    if zone in ("living", "bedroom"):
        return [((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)]
    return []


def _legs(rect, ts, strips, fix, pend, ceil):
    """Хана руу буух соронзон зам: (таазны хоёр зэрэгцээ зам, [(тал, x, y, z0, z1)]), багтах хана алга бол None. Цонх, хаалга, зураг, өндөр тавилга,
    товгор загвартай ханыг тойрно; намхан тавилгын дээр зогсоно."""
    import jarvis_elev as EL
    graze, best = {s[1] for s in strips if s[0] == "ТГ"}, None
    for t in ts:
        w, side, mat = t["wall"], t["side"], t.get("mat")
        L, depth = w["L"], (rect[3] - rect[1]) if t["side"] in ("back", "front") else (rect[2] - rect[0])
        if side in graze or w["glass"] or mat in FN.RELIEF or mat in WD.TYPES or L < 2200:
            continue
        items = FN._heights(w, ceil)

        def low(u, w=w, t=t, items=items):                 # цонхны хоёр талд хөшигний зай
            if any(a - g < u < b + g for k, a, b in w["open"] for g in [120 if k in jarvis_plan.DOORS else 600]) or \
                    any(q[1] - 120 < u < q[3] + 120 for q in t.get("art", [])) or any(abs(u - v) < 120 and z > 700 for v, z, _ in t["dev"]):
                return None
            z = max([900] + [h + 150 for _, a, b, h in items if a - (250 if h > 1500 else 80) < u < b + (250 if h > 1500 else 80)])
            return z if z <= ceil - 900 else None
        for c in range(400, int(min(1200, L * 0.34)) + 1, 50):
            legs, drops, miss = [], [], 0
            for u in (c, L - c):
                z = low(u)
                far = max(500, min(800, depth * 0.25))
                legs.append((*EL.world(rect, side, u, far if z is None else 0), *EL.world(rect, side, u, depth - far)))
                miss += sum(CL.seg_gap(f[1:3], legs[-1]) < CL.CLEAR - 20 for f in fix) + 3 * sum(CL.seg_gap(q[1:3], legs[-1]) < (LP.LAMPS[LP.KEY[q[0]]]["d"] / 2 if q[0] in LP.KEY else 200) + 80 for q in pend)
                if z is not None:
                    drops.append((side, *EL.world(rect, side, u, 0), z, ceil))
            if drops:
                score = (1.5 * miss - len(drops) + (0.5 if mat else 0) - sum(math.dist(q[:2], q[2:]) for q in legs) / 5000, abs(c - 800))      # урт зам нь өрөөг жигд гэрэлтүүлнэ
                if best is None or score < best[0]:
                    best = (score, legs, drops)
    return best and best[1:]


def _ceiling(plan, key, rect, area, rest, code, fix, strips, pend, lines, rail, ts=(), zone="", ceil=2700):
    """Таазны загвар (jarvis_ceiling): (хэлбэр, шинэчилсэн fix, нэмэгдэх strips). Онцлох чиглүүлэгчийг таазны ирмэгээс холдуулна."""
    x0, y0, x1, y1 = rect
    spots = [(f[3], f[1], f[2]) for f in fix if f[0] == "ОГ"]
    off = {"back": lambda x, y: y1 - y, "front": lambda x, y: y - y0, "left": lambda x, y: x - x0, "right": lambda x, y: x1 - x}
    lumens = rest * area / UTIL["Г1"]
    mag = CL.magnet(plan, zone) if key == "track" else None
    if key == "concrete":                                    # хучилтаас дүүжилсэн хар зам: хана руу буухгүй
        mag = dict(CL.magnet(plan, zone) or {"mods": ["spot"]}, white=False, wall=False)
    legs = _legs(rect, ts, strips, fix, pend, ceil) if mag and mag["wall"] else None
    c = CL.shape(key, rect, {s[1] for s in strips if s[0] == "ТГ"}, SLOT, max((off[s](x, y) for s, x, y in spots), default=0), spots,
                 [q[1:] for q in pend] + [((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) for q in lines], 0 if rail else lumens, FIX["ШЛ"][2], CL.clean(plan["ceilings"])["v"] // 7, bool(plan["ceilings"].get("open")), None if mag is None else legs[0] if legs else ())
    if rail:                                                 # рейкний доогуур замтай чиглүүлэгч: профайлын оронд
        c = CL.shape(key, rect, {s[1] for s in strips if s[0] == "ТГ"}, SLOT, max((off[s](x, y) for s, x, y in spots), default=0), spots, (), 0, 1e9, 0)
        gone = c["glow"]
        c["glow"] = []
        for g in gone:                                       # профайлын завсрыг рейкээр нөхнө
            run_x = abs(g[1] - g[3]) < 1
            c["slats"].append((g[0], g[1] - CL.SLAT / 2, g[2], g[3] + CL.SLAT / 2) if run_x else (g[0] - CL.SLAT / 2, g[1], g[2] + CL.SLAT / 2, g[3]))
    walls = CL.edges(c)
    free = lambda p, m: all(CL.seg_gap(p, s) >= m for s in walls)
    moved = []
    for f in fix:
        if f[0] == "ОГ" and not free(f[1:3], CL.CLEAR - 30):
            ux, uy = {"back": (0, -1), "front": (0, 1), "left": (1, 0), "right": (-1, 0)}[f[3]]
            now = off[f[3]](f[1], f[2])
            depth = (y1 - y0) if f[3] in ("back", "front") else (x1 - x0)
            others = [q[1:3] for q in fix if q[0] == "ОГ" and q is not f]
            t = min((t for t in range(-400, 401, 20) if 350 <= now + t <= depth * 0.45 and free((f[1] + ux * t, f[2] + uy * t), CL.CLEAR - 30)),
                    key=lambda t: (any(math.dist((f[1] + ux * t, f[2] + uy * t), q) < 200 for q in others), abs(t)), default=0)
            f = ("ОГ", f[1] + ux * t, f[2] + uy * t, f[3])
        moved.append(f)
    fix = moved
    keep = [(q[1:], max(450, LP.LAMPS[LP.KEY[q[0]]]["d"] / 2 + 150 if q[0] in LP.KEY else 0)) for q in pend] + [(f[1:3], 350) for f in fix]
    ok = lambda p: x0 + 200 < p[0] < x1 - 200 and y0 + 200 < p[1] < y1 - 200 and free(p, CL.CLEAR) and all(math.dist(p, q) >= m for q, m in keep) and all(_line_gap(p, q) >= 350 for q in lines)
    more = [("ХГ", None, *s) for s in c["cove"]] + [("ШЛ", None, *s) for s in c["glow"]]
    if mag:
        hang = min(600, ceil - CL.HEAD)
        mods = [k for k in mag["mods"] if k != "pend" or hang >= 250] or ["spot"]      # нам таазанд унжуулахгүй
        heads = CL.modules(c, lumens, mods)
        c["mag"] = {"white": mag["white"], "hang": hang, "drops": legs[1] if legs else [], "heads": heads}
        wall = CL.MODS["grille" if mods == ["grille"] else "line"][0]
        return c, fix + [(k, x, y, None) for k, x, y in heads] + [(wall, x, y, s) for s, x, y, *_ in c["mag"]["drops"]], more
    if c["rails"]:
        return c, fix + [("СЗ", x, y, None) for x, y in CL.track_heads(c, lumens, FIX["СЗ"][2])], more
    if key in ("lines", "slats"):
        return c, fix, more
    left, got = lumens - sum(math.dist(s[:2], s[2:]) / 1000 * FIX["ШЛ"][2] for s in c["glow"]), []
    if key == "coffer":                                      # нэг гэрэл хүрэхгүй бол нүд бүрд хоёр, гурав
        k = min(3, max(1, math.ceil(left / (len(c["loops"]) * FIX["ЦГ-2"][2]) - 0.05)))
        a, b = c["loops"][0][0], c["loops"][0][2]
        u, v = (b[0] - a[0], 0) if b[0] - a[0] >= b[1] - a[1] else (0, b[1] - a[1])
        c["downs"] = [(x + u * ((i + 0.5) / k - 0.5), y + v * ((i + 0.5) / k - 0.5)) for x, y in c["downs"] for i in range(k)]
    if c["downs"] is not None:                               # туузны, нүдний голын цэгүүд
        near = [(u, v) for u in range(-300, 301, 100) for v in range(-300, 301, 100)] if key == "coffer" else [(0, 0)]
        for p in c["downs"]:                                 # онцлох, унжсан гэрэлтэй давхцвал нүдэн дотроо хажуу тийш
            p = min(((p[0] + u, p[1] + v) for u, v in near if all(math.dist((p[0] + u, p[1] + v), q) >= m for q, m in keep) and free((p[0] + u, p[1] + v), CL.CLEAR if near[1:] else 0)),
                    key=lambda q, p=p: math.dist(p, q), default=None)
            if p:
                got.append(p)
        big = "ЦГ-2" if len(got) * FIX[code][2] < left * 0.95 and key == "coffer" else code
        left -= len(got) * FIX[big][2]
        fix = fix + [(big, *p, None) for p in got]
        keep += [(p, 700) for p in got]
    if left > FIX[code][2] * 0.35 and key != "coffer":       # дутуу хэсгийг тороор
        areas = [(q[0][0], q[0][1], q[2][0], q[2][1]) for q in c["loops"]] if key in ("island", "raft") else [(x0, y0, x1, y1)]
        for a in areas:                                      # хөвөгч хавтан бүрд тэгш хуваана
            w, d = a[2] - a[0], a[3] - a[1]
            n = math.ceil(left / len(areas) / FIX[code][2] - 0.05)
            nx = max(1, round(math.sqrt(n * w / d)))
            ny = math.ceil(n / nx)
            good = lambda p, a=a: ok(p) and (len(areas) == 1 or a[0] < p[0] < a[2] and a[1] < p[1] < a[3])
            for i in range(nx):
                for j in range(ny):
                    p = (a[0] + w * (i + 0.5) / nx, a[1] + d * (j + 0.5) / ny)
                    if not good(p):
                        p = min(((p[0] + u, p[1] + v) for u in range(-900, 901, 100) for v in range(-900, 901, 100) if good((p[0] + u, p[1] + v))), key=lambda q: math.dist(p, q), default=None)
                    if p:
                        fix = fix + [(code, *p, None)]
                        keep.append((p, 500))
    return c, fix, more


def _flat(plan, li, rect, r, low):
    """Өрөөний хавтгай таазтай (налуугүй) хэсэг, зургийн координатаар мм."""
    nx0, ny0, nx1, ny1 = PR.net_rect(r, plan)
    T, k = PR.wall_t(plan)[0], 0 if low[0] == "left" else 1
    e, L = T + FM.reach(plan, li, plan["storey"] - 0.3) * 1000, (plan["w"], plan["d"])[k] * 1000
    n, q = [nx0, ny0, nx1, ny1], list(rect)
    a, b = max(n[k], e), min(n[k + 2], L - e)
    if b - a < 300:                                                       # бүхэлдээ налуу доор: хамгийн өндөр ирмэгийн дагуу
        mid = min(max(L / 2, n[k]), n[k + 2])
        a, b = max(n[k], mid - 300), min(n[k + 2], mid + 300)
    q[k], q[k + 2] = rect[k] + a - n[k], rect[k] + b - n[k]
    return tuple(q)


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
            tall = zone == "kitchen" and plan.get("purpose") in FN.HOME and "зочн" in PR._fold(r["name"])      # зочны өрөөтэй нийлсэн гал тогоо
            czone = "living" if tall else zone
            full, low = rect, FM.slope_sides(plan, li)
            if low:                                                       # мансард, A-frame: гэрэл хавтгай таазны хэсэгт
                full = _flat(plan, li, rect, r, low)
            fix, strips, ts, shape, key = [], [], walls.get((li, idx), []), None, None
            for t in ts:
                depth = (y1 - y0) if t["side"] in ("back", "front") else (x1 - x0)
                for code, a, b, _z in on_wall(plan, t, ceil):
                    if code == "ТГ":
                        strips.append(("ТГ", t["side"], *EL.world(rect, t["side"], a, GRAZE), *EL.world(rect, t["side"], b, GRAZE)))
                    else:
                        fix.append(("ОГ", *EL.world(rect, t["side"], a, spot_off(ceil, depth)), t["side"]))
                fix += [(a[0], *EL.world(rect, t["side"], (a[1] + a[3]) / 2, 60), t["side"]) for a in t.get("art", []) if a[0].startswith("ХБ")]
            lines = desk_lines(plan, B, rect)
            strips += [("ШГ", None, *q) for q in lines]
            lit = sum(math.dist(q[:2], q[2:]) for q in lines) / 1000 * FIX["ШГ"][2] * UTIL["Г1"] / max(area, 1)      # унжсан шугамын өгөх лк
            if panel_room(plan, zone):
                lux = NM.LUX.get(zone, 200)
                need = max(lux * 0.3, lux - lit)                       # гарц, булан харанхуй үлдэхгүй
                fix += [("ГЛ", x, y, None) for x, y in panel_spots(rect, zone, need, lines)]
            else:
                pend = [] if lines else pendants(plan, B, rect, zone, ceil)
                lux = lux_target(zone, plan)
                code = "ЦГ-2" if lux >= 300 else "ЦГ-1"
                rail = zone in ("dining", "game") and LP.clean(plan.get("lamps")).get("general") == "track"
                key = CL.pick(plan, czone, sum(q["czone"] == czone for q in out), x1 - x0, y1 - y0, rail, tall) if not low and (czone in COVE_ROOMS or zone == "open" and plan.get("purpose") == "office") else None
                rail = rail and key in (None, *CL.WITH_RAIL)
                code = LP.RAIL if rail else code
                keep = [(q[1:], max(450, LP.LAMPS[LP.KEY[q[0]]]["d"] / 2 + 150 if q[0] in LP.KEY else 0)) for q in pend] + [(f[1:3], 350) for f in fix]       # давхцуулахгүй зай
                clash = lambda p: any(math.dist(p, q) < m for q, m in keep) or any(_line_gap(p, q) < 350 for q in lines)
                rest = max(lux * 0.3, lux - lit - sum(FIX[q[0]][2] for q in pend) * UTIL["Г4"] / max(area, 1))    # унжсан гэрлийн хувь
                own = key not in (None, "slot")
                if own:
                    shape, fix, more = _ceiling(plan, key, rect, area, rest, code, fix, strips, pend, lines, rail, ts, czone, ceil)
                    strips += more
                if not own or key == "slats" and rail:
                    (x0, y0, x1, y1), whole = full, (x0, y0, x1, y1)
                    nx, ny = _grid((x1 - x0) / 1000, (y1 - y0) / 1000, rest, FIX[code][2], UTIL["Г1"], 2.4)
                    for i in range(nx):
                        for j in range(ny):
                            p = (x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny)
                            if clash(p):                                 # унжсан, онцлох гэрэлтэй давхцвал хажуу тийш
                                p = min(((p[0] + a, p[1] + b) for a in range(-600, 601, 200) for b in (range(-600, 601, 200) if not rail else (0,))
                                         if x0 + 200 < p[0] + a < x1 - 200 and y0 + 200 < p[1] + b < y1 - 200
                                         and not clash((p[0] + a, p[1] + b))), key=lambda q: math.dist(p, q), default=p)
                            fix.append((code, p[0], p[1], None))
                    x0, y0, x1, y1 = whole
                fix += [(c, x, y, None) for c, x, y in pend]
            if plan.get("lamps") and zone == "dining" and getattr(B, "bar", None):      # барын ар тавцангийн тавиурын доорх тууз
                for name, q, *_ in B.items:
                    if name == "_backbar" and x0 <= (q[0] + q[2]) / 2 <= x1 and y0 <= (q[1] + q[3]) / 2 <= y1:
                        s = B.bar["side"]
                        a, b = {"left": ((q[0] + 150, q[1] + 60), (q[0] + 150, q[3] - 60)), "right": ((q[2] - 150, q[1] + 60), (q[2] - 150, q[3] - 60)),
                                "back": ((q[0] + 60, q[3] - 150), (q[2] - 60, q[3] - 150)), "front": ((q[0] + 60, q[1] + 150), (q[2] - 60, q[1] + 150))}[s]
                        strips.append((LP.SHELF, s, *a, *b))
            if zone in COVE_ROOMS and gypsum(plan, zone) and shape is None:
                walled = {s[1] for s in strips if s[0] == "ТГ"}
                sides = [t for t in ts if t["side"] not in walled and not t["wall"]["glass"]]
                if zone == "corridor":                                   # коридорт нэг урт талд
                    sides = sorted(sides, key=lambda t: -t["wall"]["L"])[:0 if walled else 1]
                for t in sides:
                    p, q = EL.world(rect, t["side"], 50, SLOT / 2), EL.world(rect, t["side"], t["wall"]["L"] - 50, SLOT / 2)
                    strips.append(("ХГ", t["side"], *p, *q))
            if low:
                eave = {s: abs(full[k] - rect[k]) > 50 for k, s in enumerate(("left", "front", "right", "back"))}
                strips = [q for q in strips if not eave.get(q[1])]
                fix = [q for q in fix if not (q[0] == "ОГ" and eave.get(q[3]))]
                fix = [(c, min(max(x, full[0] + 60), full[2] - 60), min(max(y, full[1] + 60), full[3] - 60), s) if not c.startswith("ХБ") else (c, x, y, s) for c, x, y, s in fix]
            g = dict.fromkeys(GROUPS, 0.0)
            for code, *_ in fix:
                g[FIX[code][3]] += FIX[code][2]
            for code, _, *q in strips:
                g[FIX[code][3]] += FIX[code][2] * math.dist(q[:2], q[2:]) / 1000
            wled = sum(WD.led_m(t["wall"].get("design")) for t in ts)      # ханын загварын далд LED: дэлгээс дээр зурагддаг, таазны планд биш
            g["Г2"] += FIX["ХЛ"][2] * wled
            out.append({"level": li, "idx": idx, "rect": rect, "zone": zone, "num": num, "name": r["name"], "area": area, "fix": fix,
                        "bar": tuple(B.bar["box"]) if zone == "dining" and getattr(B, "bar", None) else None, "island": _island_row(B, rect, 0)[0], "strips": strips, "ceil": shape, "ctype": key, "czone": czone, "tall": tall, "wled": wled, "target": lux_target(zone), "lux": {k: v * UTIL[k] / max(area, 1) for k, v in g.items()}})
    return out


def counts(rooms):
    """{код: тоо эсвэл метр}"""
    n = {}
    for r in rooms:
        for code, *_ in r["fix"]:
            n[code] = n.get(code, 0) + 1
        for code, _, *q in r["strips"]:
            n[code] = n.get(code, 0) + math.dist(q[:2], q[2:]) / 1000
        if r.get("wled"):
            n["ХЛ"] = n.get("ХЛ", 0) + r["wled"]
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


def _draw_shape(B, c, dx, dy):
    """Таазны түвшний ирмэг, рейк, соронзон зам."""
    mv = lambda p: (p[0] + dx, p[1] + dy)
    for q in c["loops"]:
        B.pl("I-CLNG-EDGE", [mv(p) for p in q])
    for q in c.get("pipes") or ():                           # ил хоолой, тавиур: бодит өргөнөөр
        a, b, r = mv(q["line"][:2]), mv(q["line"][2:]), q["d"] / 2
        run_x = abs(b[0] - a[0]) > abs(b[1] - a[1])
        B.pl(DUCT, PR._rect(a[0], a[1] - r, b[0], a[1] + r) if run_x else PR._rect(a[0] - r, a[1], a[0] + r, b[1]))
        if q["kind"] == "tray":                              # шатан тавиур
            L = (b[0] - a[0]) if run_x else (b[1] - a[1])
            for i in range(1, int(L // 600) + 1):
                B.line(DUCT, (a[0] + 600 * i, a[1] - r) if run_x else (a[0] - r, a[1] + 600 * i), (a[0] + 600 * i, a[1] + r) if run_x else (a[0] + r, a[1] + 600 * i))
        for p in q["outs"]:                                  # агаар гаргах тор
            x, y = mv(p)
            B.pl(DUCT, PR._rect(x - 200, y - 60, x + 200, y + 60) if run_x else PR._rect(x - 60, y - 200, x + 60, y + 200), hatch=(DUCT, "ANSI31", 0.3 * getattr(B, "sc", 100)))
    for q in c["slats"]:
        a, b = mv(q[:2]), mv(q[2:])
        run_x = b[0] - a[0] > b[1] - a[1]
        m = (a[1] + b[1]) / 2 if run_x else (a[0] + b[0]) / 2
        B.line(SLATS, (a[0], m) if run_x else (m, a[1]), (b[0], m) if run_x else (m, b[1]))
    if c["wood"]:
        B.pl("I-CLNG-EDGE", PR._rect(*mv(c["wood"][:2]), *mv(c["wood"][2:])))
    for q in c["rails"]:
        a, b = mv(q[:2]), mv(q[2:])
        box = PR._rect(min(a[0], b[0]) - 14, min(a[1], b[1]) - 14, max(a[0], b[0]) + 14, max(a[1], b[1]) + 14)
        if (c.get("mag") or {}).get("white"):                # цагаан зам: дүүргэлтгүй
            B.pl("I-CLNG-EDGE", box)
        else:
            B.pl("I-CLNG-EDGE", box, hatch=("I-CLNG-EDGE", "SOLID", 1))


def draw_plan(B, rects, rooms, grid):
    """rects: B.room_rects; rooms: design()-ийн энэ давхрын өрөөнүүд; grid(rect): 600x600 хавтангийн тор зурах функц."""
    for r in rooms:
        rect = rects[r["idx"]][0]
        dx, dy = rect[0] - r["rect"][0], rect[1] - r["rect"][1]
        x0, y0, x1, y1 = rect
        pan = any(f[0] == "ГЛ" for f in r["fix"])
        if pan:
            grid(rect)
        if r.get("ceil"):
            _draw_shape(B, r["ceil"], dx, dy)
        for code, side, ax, ay, bx, by in r["strips"]:
            q = 20 if code == "ХГ" else 35
            ax, bx, ay, by = ax + dx, bx + dx, ay + dy, by + dy
            if side is None and code != "ШГ":   # таазны загварын LED: ямар ч өнцгөөр
                L = math.dist((ax, ay), (bx, by))
                ux, uy, t = (bx - ax) / L, (by - ay) / L, 18 if code == "ХГ" else 25
                B.pl(COVE if code == "ХГ" else LINE, [(ax - uy * t, ay + ux * t), (bx - uy * t, by + ux * t), (bx + uy * t, by - ux * t), (ax + uy * t, ay - ux * t)],
                     hatch=(COVE if code == "ХГ" else LINE, "SOLID", 1))
                continue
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
            elif code == "СЗ":
                B.circle(LIT, (x, y), 70)
                B.pl(LIT, PR._rect(x - 35, y - 35, x + 35, y + 35), hatch=(LIT, "SOLID", 1))
            elif code in CL.KIND:               # соронзон замын модуль: замынхаа дагуу бодит уртаар
                L, q = CL.MODS[CL.KIND[code]][2] / 2, 32
                ux, uy = CL.way(r["ceil"], x - dx, y - dy)
                P = lambda a, b, x=x, y=y, ux=ux, uy=uy: (x + ux * a - uy * b, y + uy * a + ux * b)
                if side:                        # хана дагуу буусан зам
                    B.circle(LIT, (x, y), 90)
                    B.pl(LIT, PR._rect(x - 35, y - 35, x + 35, y + 35), hatch=(LIT, "SOLID", 1))
                elif CL.KIND[code] == "pend":
                    B.circle(LIT, (x, y), 60)
                    B.line(LIT, P(-110, 0), P(110, 0))
                    B.line(LIT, P(0, -110), P(0, 110))
                else:
                    B.pl(LIT, [P(-L, -q), P(L, -q), P(L, q), P(-L, q)], **({"hatch": (LIT, "SOLID", 1)} if CL.KIND[code] == "line" else {}))
                    for k in range(1, 5) if CL.KIND[code] == "grille" else ():
                        B.line(LIT, P(-L + L * 0.4 * k, -q), P(-L + L * 0.4 * k, q))
            elif code.startswith("ЦГ"):
                rad = 75 if code == "ЦГ-1" else 110
                hit = lambda p: any(PR._overlap((p[0] - rad, p[1] - rad, p[0] + rad, p[1] + rad), b) for b in B.boxes)
                p = (x, y)
                if hit(p):                      # өрөөний дугаартай давхцуулахгүй
                    p = min(((x + a, y + b) for a in range(-900, 901, 150) for b in range(-900, 901, 150)
                             if x0 + 200 < x + a < x1 - 200 and y0 + 200 < y + b < y1 - 200 and not hit((x + a, y + b))
                             and (not r.get("ceil") or all(CL.seg_gap((x + a - dx, y + b - dy), s) > rad + 20 for s in CL.edges(r["ceil"])))),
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
                    B.text("I-CLNG", CL.CODE.get(r.get("ctype"), "ГТ"), c, 2.0)
                    B.boxes.append(box)
                    break


def ceiling_rows(plan, rooms):
    """Таазны хуудас, материалын хүснэгтийн мөр: [(тэмдэг, тайлбар)] энэ давхарт байгаа загваруудаар."""
    used = {r["ctype"] for r in rooms if r.get("ctype")}
    if not used:
        return [("ГТ", "Гипсэн тааз, хана дагуу 150 мм далд ховил")]
    return [(CL.CODE[k], CL.TYPES[k]["name"] + (f", +{CL.RISE} мм" if k in ("tray", "soft", "ring", "island", "coffer") else f", +{CL.DEEP} мм" if k in CL.RAW else "")) for k in CL.TYPES if k in used] + \
        ([("", "Ажлын талбай: дуу шингээх нүхтэй гипс, үзлэгийн нүхтэй")] if any(r.get("ctype") and r["ctype"] not in CL.RAW and r["zone"] == "open" for r in rooms) else []) + \
        ([("", "Ажлын талбай: ил бетон цуурайтна, дуу шингээгч нэмнэ")] if any(r.get("ctype") in CL.RAW and r["zone"] == "open" for r in rooms) else []) + \
        ([("", "Хоолой, тавиурын байрлал жишиг, инженер батална"), ("", "Т-11, Т-12 өрөөний ханыг хучилт хүртэл өнгөлнө")] if used & set(CL.RAW) else []) + \
        ([("ГТ", "Тэгш гипсэн тааз")] if any(not r.get("ctype") and gypsum(plan, r["zone"]) for r in rooms) else [])


def ceiling_report(plan, rooms=None):
    """["Зочны өрөө: Т-2 Шаталсан тааз, тойрсон далд гэрэл"]"""
    return [f"{r['num']} {r['name']}: {CL.CODE[r['ctype']]} {CL.TYPES[r['ctype']]['name']}" + mag_text(r) for r in rooms or design(plan) if r.get("ctype")]


def mag_text(r):
    """" (цагаан зам, хана руу буусан, урт шугаман гэрэл 4 ш)": соронзон замын модулиуд."""
    q = (r.get("ceil") or {}).get("mag")
    if not q:
        return ""
    n = [f[0] for f in r["fix"]]
    return f" ({'цагаан' if q['white'] else 'хар'} зам {CL.rail_m(r['ceil']):.1f} м" + (", хана руу буусан" if q["drops"] else "") + "".join(
        f", {v[1]} {n.count(v[0])} ш" for v in CL.MODS.values() if v[0] in n) + ")"


def mag_warning(plan, want, rooms=None):
    """Хүссэн боловч багтаагүй соронзон замын хэсэг."""
    q = want.get("mag") or {}
    on = [r for r in rooms or design(plan) if (r.get("ceil") or {}).get("mag")]
    if not on or want.get("drop"):
        return ""
    out = []
    if q.get("wall") and not any(r["ceil"]["mag"]["drops"] for r in on):
        out.append("Хана руу буулгах сул хана олдсонгүй (цонх, хаалга, өндөр тавилга, товгор загваргүй хана хэрэгтэй), тиймээс зөвхөн таазаар явуулсан.")
    if "pend" in (q.get("mods") or ()) and not any(f[0] == CL.MODS["pend"][0] for r in on for f in r["fix"]):
        out.append("Тааз нам тул унжсан модулийг оруулаагүй: доод ирмэг нь шалнаас 2150 мм-ээс доош орно." if on[0]["ceil"]["mag"]["hang"] < 250 else "Зам богино тул унжсан модуль багтсангүй.")
    return "\n".join("⚠️ " + s for s in out)


def main_room(rooms):
    """Таазны загвартай хамгийн чухал өрөө: хувилбар, огтлолын хуудсанд."""
    good = [r for r in rooms if r.get("ctype") and r["zone"] != "corridor"] or [r for r in rooms if r.get("ctype")]
    return max(good, key=lambda r: ({"living": 2, "dining": 2, "reception": 1.5, "meeting": 1.5}.get(r["czone"], 1)) * r["area"], default=None)


def legend(rooms):
    """Таазны хуудасны хүснэгтийн мөр: энэ давхарт байгаа гэрлүүд, тоотой нь."""
    n = counts(rooms)
    return [(k, f"{FIX[k][0].replace(', метр', '')} ({FIX[k][3]}), " + (f"{n[k]:.0f} м" if k in LINEAR else f"{n[k]} ш")) for k in n] + \
        [("", f"{name}, {L:.1f} м") for name, L in rail_rows(rooms)]


def rail_rows(rooms):
    """[("Соронзон зам 48V, хар", метр)]: гэрэл биш тул FIX-д байхгүй, жагсаалтад тусдаа мөр."""
    n = {}
    for r in rooms:
        q = (r.get("ceil") or {}).get("mag")
        if q:
            k = f"Соронзон зам 48V, {'хучилтаас дүүжилсэн' if r['ceil']['key'] == 'concrete' else 'таазанд суулгадаг'}, {'цагаан' if q['white'] else 'хар'}"
            n[k] = n.get(k, 0) + CL.rail_m(r["ceil"])
    return list(n.items())


# ---------- Гэрэлтүүлгийн шийдлийн хуудас ----------
def slot_shape(r):
    """Далд ховилтой тэгш таазны огтлолын өгөгдөл (jarvis_ceiling.cut-ийн хэлбэрээр)."""
    c = {"key": "slot", "rect": r["rect"], "loops": [], "up": "in", "cove": [], "glow": [], "rails": [], "slats": [], "wood": None}
    return c


def _room_section(D, x, y, ceil, r, rooms):
    """1:20: гол өрөөний бодит таазны огтлол, хоёр захаар нь (голыг нь тасалсан). Хананы гэрэл нь тэр өрөөнд байгаагаараа."""
    k = CL.cut(r["ceil"] or slot_shape(r))
    L, full = k["L"], 2560
    parts = [(0, L, 0)] if L <= full else [(0, 1180, 0), (L - 1180, L, 1380 - (L - 1180))]
    W, top = min(L, full), ceil + 300
    P = lambda u, z: (x + u, y + z)
    wall = ("A-WALL-HATCH", "ANSI31", 0.45 * D.sc)
    for a, b in ((-120, 0), (W, W + 120)):
        D.pl("A-WALL-INT", [P(a, 0), P(b, 0), P(b, top), P(a, top)], hatch=wall)
    D.pl("A-WALL-EXT", [P(-120, top), P(W + 120, top), P(W + 120, top + 120), P(-120, top + 120)])
    D.line("A-WALL-EXT", P(-120, 0), P(W + 120, 0))
    sides = ("left", "right") if k["x"] else ("front", "back")
    cove = {s[1] for s in r["strips"] if s[0] == "ХГ" and s[1]}
    graze = {s[1] for s in r["strips"] if s[0] == "ТГ"}
    spots = {f[3]: f for f in r["fix"] if f[0] == "ОГ"}
    for a, b, off in parts:
        Q = lambda u, z, off=off: P(u + off, z)
        i, j = (SLOT if a == 0 and sides[0] in cove | graze else a), (L - SLOT if b == L and sides[1] in cove | graze else b)
        CL.draw_cut(D, Q, k, ceil, i, j, "I-CLNG", COVE, LINE, SLATS)
    if len(parts) == 2:                                      # тасалсан зураас
        for u in (1230, 1330):
            D.pl("A-ANNO-SYMB", [P(u, 1150), P(u, 1840), P(u - 40, 1880), P(u + 40, 1920), P(u, 1960), P(u, top)], False)
    names = []
    for s, u0, sg in ((sides[0], 0, 1), (sides[1], W, -1)):
        U = lambda v, u0=u0, sg=sg: u0 + sg * v
        box = lambda lay, a, z0, b, z1, **h: D.pl(lay, [P(U(a), z0), P(U(b), z0), P(U(b), z1), P(U(a), z1)], **h)
        if s in cove | graze:
            box("I-CLNG", SLOT, ceil, SLOT + 12, ceil + 120)
        if s in graze:
            z, i = 80, 0
            while z < ceil:                                  # товгор гадаргуу
                h, t = (150, 220, 180, 250)[i % 4], (30, 45, 25, 40)[i % 4]
                box("I-WALL-ARTS", 0, z, t, min(z + h, ceil + 100))
                z, i = z + h, i + 1
            box(ACC, SLOT - 45, ceil + 60, SLOT - 15, ceil + 90, hatch=(ACC, "SOLID", 1))
            for q in ((30, 300), (35, ceil - 900)):
                D.line(ACC, P(U(SLOT - 30), ceil + 60), P(U(q[0]), q[1]))
            names.append("ТГ: товгор хана шүргэсэн гэрэл")
        elif s in cove:
            box(COVE, SLOT - 50, ceil + 60, SLOT - 20, ceil + 90, hatch=(COVE, "SOLID", 1))
            for z in (ceil + 200, ceil - 250):
                D.line(COVE, P(U(SLOT - 35), ceil + 90), P(U(5), z))
        if s in spots:
            f, q = spots[s], r["rect"]
            v = {"back": q[3] - f[2], "front": f[2] - q[1], "left": f[1] - q[0], "right": q[2] - f[1]}[s]
            if v > W / 2 - 100:
                continue
            z = ceil + CL.rise_at(r["ceil"], f[1], f[2])
            box("I-DECO", 0, AIM_Z - 400, 30, AIM_Z + 400)
            box(ACC, v - 45, z, v + 45, z + 110)
            for t in (AIM_Z - 400, AIM_Z, AIM_Z + 400):
                D.line(ACC, P(U(v), z), P(U(30), t))
            D.dim(P(U(v), ceil), P(U(0), ceil), P(U(v / 2), ceil - 350))
            names.append("ОГ: зураг, хана руу налуу чиглүүлэгч")
    if any(f[0].startswith("УГ") for f in r["fix"]):
        names.append("УГ: унжсан гэрэл (энэ огтлолд зураагүй)")
    names = [CL.TYPES[r["ctype"]]["name"]] + list(dict.fromkeys(names))
    if k["led"] or cove:
        names.append("ХГ: далд LED, 2700K")
    if k["glow"]:
        names.append("ШЛ: LED профайл, 3000K")
    if k["rails"]:
        used = {f[0] for f in r["fix"]}
        names += [f"{v[0]}: соронзон замын {v[1]}" for v in CL.MODS.values() if v[0] in used]
    D.dim(P(W + 120, 0), P(W + 120, ceil), P(W + 120 + D.h(9), ceil / 2))
    if k["high"]:
        D.dim(P(W + 120, ceil), P(W + 120, ceil + k["rise"]), P(W + 120 + D.h(9), ceil + k["rise"] / 2), P(W + 120 + D.h(16), ceil + k["rise"] / 2))
        u = next((v for h in k["high"] for v in h if 1 < v <= parts[0][1]), None)
        if u:
            D.dim(P(0, top + 120), P(u, top + 120), P(u / 2, top + 120 + D.h(5)))
    T = "A-ANNO-TEXT"
    for i, s in enumerate(names):
        D.text(T, s, P(W / 2, 1000 - 110 * i), 2.2)
    D.text(T, f"{r['num']} {r['name']}: таазны огтлол  М 1:{D.sc}", P(W / 2, -D.h(9)), 3.0)


def _nodes(D, x0, W, H, rooms, ceil):
    """1:10: зурагт байгаа таазны загвар бүрийн ирмэгийн зангилаа."""
    first = {}
    for r in sorted(rooms, key=lambda r: -r["area"]):
        if r.get("ctype"):
            first.setdefault(r["ctype"], r)
    keys = [k for k in CL.TYPES if k in first][:9]
    rows = math.ceil(len(keys) / 3)
    sw, sh, wide = W / 3, (H - D.h(12)) / max(rows, 2), 1100
    for i, key in enumerate(keys):
        r = first[key]
        P0 = (x0 + sw * (i % 3) + D.h(12), H - sh * (i // 3) - D.h(38))
        k = CL.cut(r["ceil"] or slot_shape(r))
        mark = [v for h in k["high"] for v in h if 1 < v < k["L"] - 1] or k["glow"] or k["rails"] or ([k["wood"][0]] if k["wood"] else [])
        a = max(0, (mark[0] if mark else 0) - 620) if key != "coffer" else 0
        b = min(k["L"], a + wide)
        P = lambda u, z, P0=P0, a=a: (P0[0] + u - a, P0[1] + z - ceil)
        slot = key == "slot"
        if a == 0:
            D.pl("A-WALL-INT", [P(-100, ceil - 380), P(0, ceil - 380), P(0, ceil + 300), P(-100, ceil + 300)], hatch=("A-WALL-HATCH", "ANSI31", 0.45 * D.sc))
        D.pl("A-WALL-EXT", [P(a - 100, ceil + 300), P(b, ceil + 300), P(b, ceil + 360), P(a - 100, ceil + 360)])
        CL.draw_cut(D, P, k, ceil, SLOT if slot else a, b, "I-CLNG", COVE, LINE, SLATS, 0.3)
        if a > 0:
            D.text("A-ANNO-DIMS", f"ханаас {mark[0]:.0f}", (P0[0] + mark[0] - a + D.h(18), P0[1] - D.h(18)), 2.2)
        if slot:
            D.pl("I-CLNG", [P(SLOT, ceil), P(SLOT + 12, ceil), P(SLOT + 12, ceil + 120), P(SLOT, ceil + 120)])
            D.pl(COVE, [P(SLOT - 50, ceil + 60), P(SLOT - 20, ceil + 60), P(SLOT - 20, ceil + 90), P(SLOT - 50, ceil + 90)], hatch=(COVE, "SOLID", 1))
            D.line(COVE, P(SLOT - 35, ceil + 90), P(5, ceil - 250))
            D.dim(P(0, ceil), P(SLOT, ceil), P(SLOT / 2, ceil - D.h(9)), P(SLOT + D.h(6), ceil - D.h(9)))
        for u in (a + 250, b - 150):                         # каркасны дүүжин
            if (not k["raw"] or k["led"]) and not any(h0 - 1 <= u <= h1 + 1 for h0, h1 in k["high"]) and not (slot and u < SLOT):
                D.line("A-ANNO-SYMB", P(u, ceil + 25 + (CL.SLAT_H if k["wood"] and k["wood"][0] < u < k["wood"][1] else 0)), P(u, ceil + 300))
        if a == 0 and mark and mark[0] < b:
            D.dim(P(0, ceil), P(mark[0], ceil), P(mark[0] / 2, ceil - D.h(14)))
        if k["high"]:
            D.dim(P(b, ceil), P(b, ceil + k["rise"]), P(b + D.h(5), ceil + k["rise"] / 2))
        if k["led"] and key != "slot":
            e = min((v for h in k["high"] for v in h if v > 1), key=lambda v: abs(v - k["led"][0]))
            u = k["led"][0]
            if a <= u <= b:
                D.dim(P(min(u, e), ceil), P(max(u, e), ceil), P((u + e) / 2, ceil - D.h(5)), P(max(u, e) + D.h(8), ceil - D.h(5)))
        D.text("A-ANNO-TEXT", f"{CL.CODE[key]}  {CL.TYPES[key]['name']}", (P0[0] + wide / 2, P0[1] - D.h(24)), 2.8)
        D.text("A-ANNO-TEXT", CL.TYPES[key]["info"][:70], (P0[0] + wide / 2, P0[1] - D.h(29)), 2.0)
    for i, s in enumerate(["Хамгийн доод түвшин нь таазны цэвэр өндөр. Хучилт хүртэл 300 мм зайтай; агааржуулалтын хоолой орвол инженертэй тохирно.",
                           "Каркас ПП 60x27, дүүжин 900 мм алхамтай (жишиг). LED-ийг хөнгөн цагаан профайлд, тэжээлийн блокийг үзлэгийн нүхтэй газар байрлуулна."]):
        D.text("A-ANNO-TABL", s, (x0 + D.h(8), D.h(10 - 5 * i)), 2.0, "l")


def variants(plan, room, n=6):
    """Өрөөнд багтах таазны хувилбарууд: [(загвар, design-ийн өрөө)], одоо сонгосон нь эхэнд."""
    x0, y0, x1, y1 = room["rect"]
    keys = [room["ctype"]] + [k for k in CL.options(plan, room["czone"], x1 - x0, y1 - y0, tall=room["tall"]) if k != room["ctype"]]
    old, out = CL.clean(plan["ceilings"]), []
    for k in keys[:n]:
        alt = dict(plan, ceilings={**old, "rooms": {**old["rooms"], room["czone"]: k}})
        got = next(r for r in design(alt) if (r["level"], r["idx"]) == (room["level"], room["idx"]))
        if got["ctype"] == k:
            out.append((k, got))
    return out


def track_variants(plan, room):
    """Соронзон замын 6 хувилбар нэг өрөөнд: [(нэр, design-ийн өрөө)]."""
    old, out = CL.clean(plan["ceilings"]), []
    for q in CL.PRESETS.values():
        alt = dict(plan, ceilings={**old, "rooms": {**old["rooms"], room["czone"]: "track"}, "mag": {room["czone"]: CL._spec(q)}})
        got = next(r for r in design(alt) if (r["level"], r["idx"]) == (room["level"], room["idx"]))
        if got["ctype"] == "track":
            out.append((q["name"], got))
    return out


def _variants(plan, x0, W, H, room, ceil, tracks=()):
    """Нэг өрөөний таазны хувилбарууд зэрэгцээ: план, огтлол, гэрлийн хэмжээ. (Builder, масштаб) буцаана."""
    rows = [("track", r) for _, r in tracks] or variants(plan, room)
    w, d = room["rect"][2] - room["rect"][0], room["rect"][3] - room["rect"][1]
    turn = w < d and w * 2 < d
    best = None
    for cols in (3, 2, 1):
        lines = math.ceil(len(rows) / cols)
        for sc in (20, 25, 40, 50, 75, 100, 150, 200):
            if w / sc <= W / cols - 14 and d / sc + 50 <= (H - 16) / lines:
                if best is None or sc < best[1] or sc == best[1] and cols > best[0]:
                    best = (cols, sc, lines)
                break
    cols, sc, lines = best or (3, 200, 2)
    D = PR.Builder(sc)
    cw, ch = W * sc / cols, (H - 16) * sc / lines
    for i, (key, r) in enumerate(rows):
        cx, top = x0 + cw * (i % cols + 0.5), (H - 6) * sc - ch * (i // cols)
        q = (cx - w / 2, top - D.h(10) - d, cx + w / 2, top - D.h(10))
        D.text("A-ANNO-TEXT", f"{i + 1}. {tracks[i][0]}" if tracks else f"{CL.CODE[key]}. {CL.TYPES[key]['name']}" + (" (сонгосон)" if i == 0 else ""), (cx, top - D.h(4)), 2.8)
        D.pl("A-WALL-EXT", PR._rect(*q))
        D.boxes = []
        draw_plan(D, {r["idx"]: (q,)}, [r], lambda _: None)
        k = CL.cut(r["ceil"] or slot_shape(r))               # шугам, рейкийг хөндлөн огтолно
        if k["L"] > cw * 0.92:
            k = CL.cut(r["ceil"] or slot_shape(r), along=True)
        long = k["L"]
        z = q[1] - D.h(14)
        P = lambda u, h, z=z, a=cx - long / 2: (a + u, z + h - ceil)
        slot = key == "slot"
        CL.draw_cut(D, P, k, ceil, SLOT if slot else 0, long - SLOT if slot else long, "I-CLNG", COVE, LINE, SLATS)
        D.line("A-WALL-EXT", P(0, ceil + 300), P(long, ceil + 300))
        for u in (0, long):
            D.line("A-WALL-INT", P(u, ceil + 300), P(u, ceil - 420))
        n = counts([r])
        watt = sum(FIX[c][1] * n[c] for c in n)
        parts = ", ".join(f"{c} {n[c]:g}" + (" м" if c in LINEAR else "") for c in n if c not in ("ОГ", "ХБ", "ТГ") and c not in LP.KEY and c not in SC.KEY)
        y = z - 420 - D.h(5)
        D.text("A-ANNO-TEXT", parts, (cx, y), 2.2)
        D.text("A-ANNO-TEXT", f"~{r['lux']['Г1'] + r['lux']['Г4']:.0f} лк (зорилт {r['target']}), бүх гэрэл {watt:.0f} Вт", (cx, y - D.h(4.5)), 2.2)
    D.text("A-ANNO-TABL", f"{room['num']} {room['name']}: ижил өрөөг {len(rows)} янзаар. Солих: JARVIS-т " + ("\"3-r taaz songo\" гэж дугаараар нь бичнэ." if tracks else "\"3-r taaz songo\", \"taaziig oor bolgo\" гэж бичнэ. Дугаар нь Т-ийн араас бичсэн тоо."), (x0 + D.h(8), D.h(4)), 2.0, "l")
    return D, sc


def variant_pictures(plan, stem, zones=(), tracks=False):
    """Таазны хувилбаруудын зураг (AutoCAD-гүйгээр): нэрлэсэн бүс бүрийн хамгийн том өрөөнд, нэрлээгүй бол гол өрөөнд. Зураггүй бол жишээ
    6x5 м зочны өрөөнд. Файлуудын зам."""
    import jarvis_elev as EL
    import jarvis_plan
    if not plan or not main_room(design(dict(plan, light=True, ceilings=plan.get("ceilings") or {"v": 0, "rooms": {}}))):
        plan = jarvis_plan.normalize({"w": 6, "d": 5, "floors": 1, "purpose": "house", "style": (plan or {}).get("style") or "scandinavian", "levels": [{
            "rooms": [{"name": "Зочны өрөө", "x": 0, "y": 0, "w": 6, "d": 5}], "openings": [{"type": "window", "side": "front", "pos": 2, "width": 2}, {"type": "door", "side": "left", "pos": 2, "width": 1}]}]})
    plan = dict(plan, light=True, ceilings=plan.get("ceilings") or {"v": 0, "rooms": {}})
    rooms = [r for r in design(plan) if r.get("ctype")]
    pick = [max((r for r in rooms if r["czone"] == z), key=lambda r: r["area"]) for z in zones if any(r["czone"] == z for r in rooms)] or [main_room(rooms)]
    out, vw, vh = [], PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    for i, r in enumerate(pick[:3]):
        got = track_variants(plan, r) if tracks else []
        if tracks and not got:
            continue
        D, s = _variants(plan, 0, vw, vh, r, EL.ceiling_z(plan), got)
        sheet = {"name": "01 Таазны хувилбарууд", "center": (vw * s / 2, vh * s / 2), "sc": s, "ops": D.ops, "bbox": PR._bbox(D.ops),
                 "paper": PR.title_block({"project": r["name"], "sheet_title": "Таазны хувилбарууд", "scale": f"1:{s}", "sheet": "1/1", "date": "", "author": "JARVIS"})}
        path = f"{stem}_{i + 1}.png"
        PR.preview({"model": D.ops, "sheets": [sheet]}, path, px=5)
        out.append(path)
    return out


def _section(D, x, y, ceil, sc_spot):
    """1:20 огтлол (таазны загваргүй хуучин зурагт): зүүн талд товгор хана шүргэх гэрэл, далд ховил; баруун талд зураг онцлох чиглүүлэгч."""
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


def sconce_rooms(plan):
    """Ханын гэрэлтэй өрөөнүүд: [(дугаар, нэр, бүс, төрөл эсвэл None, доод ирмэг, тоо)]."""
    import jarvis_elev as EL
    num = {(r["level"], r["idx"]): r for r in design(dict(plan, light=True))}
    out = []
    for t in EL.collect(dict(plan, light=True), furniture_fn(plan)):
        own = [a for a in t.get("art", []) if a[0].startswith("ХБ")]
        if own:
            r = num[(t["level"], t["idx"])]
            out.append((r["num"], r["name"], t["zone"], SC.KEY.get(own[0][0]), own[0][2], len(own)))
    return out


def sconce_report(plan):
    return [f"{num} {name}: {SC.TYPES[key]['name'] if key else 'дээш доош хайрцаг'}, {n} ш, доод ирмэг шалнаас {z:.0f} мм" for num, name, _, key, z, n in sconce_rooms(plan)]


def _wall_types(D, x0, W, H, rooms, pool):
    """1:10: ханын гэрэл бүр урдаасаа, хажуугаасаа, хэмжээтэй; аль өрөөнд хэдэн ширхэг, ямар өндөрт. Доор нь энэ хэв маягт зохих өөр төрлүүд (pool)."""
    T, used = "A-ANNO-TEXT", {}
    for num, name, _, key, z, n in rooms:
        used.setdefault(key, []).append((num, name, z, n))
    cols, zones = 4, {z for _, _, z, *_ in rooms}
    for key in pool:
        if len(used) < 6 and key not in used and any(SC.fits(key, z) for z in zones):
            used[key] = []
    cw = W / cols
    cells = [k for k in used if used[k]]
    free = [k for k in used if not used[k]]
    at = dict(zip(cells, range(8)))
    at.update(zip(free, range(4 if len(cells) <= 4 else len(cells), 8)))          # доод эгнээний баруун хагаст зургийн нэрийн хүснэгт
    at = {k: i for k, i in at.items() if i < 6}
    at.update(zip([k for k in free if k not in at][:max(0, 4 - len(cells))], range(len(cells), 4)))
    S = __import__("jarvis_elev")._Sub
    for key, i in at.items():
        v, where = SC.TYPES[key], used[key]
        x, mid = x0 + cw * (i % cols), H - D.h(40 if i < cols else 144)
        c, base, wall = x + cw * 0.3, mid - v["h"] / 2, x + cw * 0.62
        SC.draw(S(D, c, base), ACC, key, 0, 0)
        SC.draw(S(D, wall, base), ACC, key, 0, 0, side=True)
        D.pl("A-WALL-EXT", [(wall - 60, base - 90), (wall, base - 90), (wall, base + v["h"] + 90), (wall - 60, base + v["h"] + 90)], hatch=("A-WALL-HATCH", "ANSI31", 0.45 * D.sc))
        D.dim((c - v["w"] / 2, base), (c + v["w"] / 2, base), (c, base - D.h(7)), (c, base - D.h(4.7)) if v["w"] >= 90 else (c + D.h(9), base - D.h(7)))
        D.dim((c - v["w"] / 2, base), (c - v["w"] / 2, base + v["h"]), (c - v["w"] / 2 - D.h(6), mid))
        D.dim((wall, base), (wall + v["d"], base), (wall + v["d"] / 2, base - D.h(7)), (wall + v["d"] / 2, base - D.h(4.7)) if v["d"] >= 90 else (wall + v["d"] + D.h(5), base - D.h(7)))
        y, per = mid - v["h"] / 2 - D.h(17), max(16, int(cw / D.sc / 1.8))
        lines = [""]
        for w in f"{SC.CODE[key]} {v['name']}".split():
            if len(lines[-1]) + len(w) + 1 > per:
                lines.append("")
            lines[-1] = (lines[-1] + " " + w).strip()
        lines += [f"{v['watt']} Вт, {v['lm']} лм, {v['k']}K"]
        per = int(per * 1.1)
        if not where:
            lines += ["Өөр хувилбар:", f"{list(SC.TYPES).index(key) + 1}-r haniin gerliig songo"]
        for num, name, z, n in where[:4]:
            lines += [f"{num} {name}"[:per], f"{n} ш, шалнаас {z:.0f} мм"]
        for k, s in enumerate(lines + (["..."] if len(where) > 4 else [])):
            D.text(T, s, (x + D.h(6), y - D.h(4.6 * k)), 2.5 if k == 0 else 2.2, "l")
    D.text("A-ANNO-TABL", SC.SOURCES, (x0 + D.h(6), D.h(3)), 2.0, "l")
    D.text("A-ANNO-TABL", 'Солих: JARVIS-т "haniin gerliin zagvar haruul", "haniin gerliig oor bolgo" гэж бичнэ. Зүүн талд урдаас, баруун талд хажуугаас нь.', (x0 + D.h(6), D.h(7.5)), 2.0, "l")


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
    body += [("", name, "", f"{L:.1f} м", "", "") for name, L in rail_rows(rooms)]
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
    main = main_room(rooms)
    if main:
        _room_section(D, x0 + 8 * sc, 22 * sc, min(ceil, 3300), main, rooms)
    else:
        _section(D, x0 + 12 * sc, 22 * sc, min(ceil, 3300), spot_off(min(ceil, 3300), 4000))
    x = x0 + 165 * sc
    tight = next((h for h in (6, 5.4, 4.8) if (len(body) + len(SCENES) + 2) * h + 11 + 6 + 25 <= vh - 14), 4.8)        # олон төрлийн гэрэлтэй байшинд мөр нягтарна
    y = PR._table(D, x, top, "Гэрлийн жагсаалт", [("Тэмдэг", 15), ("Нэр", 86), ("Бүлэг", 14), ("Тоо", 15), ("Вт", 11), ("Нийт, Вт", 18)], body, row_mm=tight)
    y = PR._table(D, x, y - D.h(11), "Гэрлийн сценари, бүлгийн асаалт %", [("№", 8), ("Сценари", 71)] + [(f"{g} {GROUPS[g]}", 20) for g in GROUPS],
                  [(str(i + 1), s[0], *map(str, s[1:])) for i, s in enumerate(SCENES)], row_mm=tight)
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
    if main:
        x0 += vw * sc + 12000
        D, s = _variants(plan, x0, vw, vh, main, ceil)
        out.append(("Таазны хувилбарууд", D, (x0 + vw * s / 2, vh * s / 2), s))
        x0 += vw * s + 5000
        D = PR.Builder(10)
        out.append(("Таазны зангилаа", D, (x0 + vw * 5, vh * 5), 10))
        _nodes(D, x0, vw * 10, vh * 10, rooms, ceil)
        x0 += vw * 10 + 5000 - vw * sc - 5000                # дараагийн хуудас нэмэхдээ 1:20-ийн өргөнийг тооцдог
    kinds = kinds_used(plan, rooms, ceil)
    if kinds:
        x0 += vw * sc + 5000
        D = PR.Builder(sc)
        out.append(("Гэрлийн төрөл, өлгөх өндөр", D, (x0 + vw * sc / 2, vh * sc / 2), sc))
        _types(D, x0, vw * sc, vh * sc, kinds, ceil)
    walls = sconce_rooms(plan)
    if walls and plan.get("sconces"):
        x0 += vw * sc + 5000
        D = PR.Builder(10)
        out.append(("Ханын гэрлийн төрөл", D, (x0 + vw * 5, vh * 5), 10))
        _wall_types(D, x0, vw * 10, vh * 10, walls, SC.POOL.get(plan.get("style"), SC.POOL["scandinavian"]))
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
    return "\n".join(f"• {FIX[k][0].replace(', метр', '')} ({k}): " + (f"{n[k]:.0f} м" if k in LINEAR else f"{n[k]} ш") for k in n) + "".join(f"\n• {name}: {L:.1f} м" for name, L in rail_rows(rooms))
