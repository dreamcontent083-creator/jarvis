"""JARVIS: оффисын ус, бохирын байгуулалт ба тоног төхөөрөмжийн чадлын жагсаалт (урьдчилсан).

Нойтон өрөөнүүдийг (ариун цэвэр, гал тогоо) томруулж, планд байгаа суултуур, угаалтуур бүрээс босоо хоолой хүртэл
бохир (К1), хүйтэн ус (В1), халуун ус (Т3)-ны чиглэлийг зурна. Тавилгын план, ханын дэлгээстэй нэг байрлал.
Чадлын жагсаалт: зурсан ажлын байр, гэрэл, залгуураас тоолно. Диаметр, налуу, чадлын эх сурвалж jarvis_norms-д.
Эцсийн диаметр, даралт, кабель, автоматыг эрх бүхий инженер тооцоолж батална.
"""
import math

import jarvis_acadpro as PR
import jarvis_elev as EL
import jarvis_finish as FN
import jarvis_plan
import jarvis_light as LT

LAYERS = {
    "P-SANR": (30, 60, "Continuous", "Бохирын хоолой К1"),
    "P-DOMW-COLD": (5, 30, "Continuous", "Хүйтэн ус В1"),
    "P-DOMW-HOTW": (1, 30, "Continuous", "Халуун ус Т3"),
}
PR.LAYERS.update(LAYERS)
K1, B1, T3, TX = "P-SANR", "P-DOMW-COLD", "P-DOMW-HOTW", "A-ANNO-TEXT"
OFF = {K1: 90, B1: 190, T3: 270}      # хананаас хоолойн тэнхлэг хүртэл (план дээр ялгарахаар)

# зурагчийн нэр: (нэр, бохирын диаметр, халуун ус хэрэгтэй эсэх, гаргалгааны өндөр: бохир, ус)
FIXTURES = {
    "_toilet": ("Суултуур", 110, False, 180, 200),
    "_stall": ("Суултуур (тасалгаанд)", 110, False, 180, 200),
    "_basin": ("Угаалтуур", 50, True, 500, 550),
    "_counter": ("Цайны тавцангийн угаалтуур", 50, True, 450, 550),
    "_kitchen": ("Гал тогооны угаалтуур", 50, True, 450, 550),
    "_bath": ("Угаалгын онгоц", 50, True, 100, 700),
    "_shower": ("Шүршүүр", 50, True, 0, 1100),
    "_washer": ("Угаалгын машин", 50, False, 600, 750),
    "_tank": ("Ус халаагуур", 0, True, 0, 1200),
}
STALL_W = 950


def _food():
    import jarvis_cafe
    return jarvis_cafe


def _is_sanitary(room):
    return any(FIXTURES[f["name"]][1] >= 100 for f in room[3])


# ---------- Нойтон өрөөнүүд ----------
def _side_of(box, L, D, rect):
    """Хэрэгсэл аль хананд тулсан."""
    near = {"back": rect[3] - box[3], "front": box[1] - rect[1], "left": box[0] - rect[0], "right": rect[2] - box[2]}
    flat = abs((box[2] - box[0]) - L) < 2
    cand = ("back", "front") if flat and abs(L - D) > 2 else (("left", "right") if abs(L - D) > 2 else tuple(near))
    return min(cand, key=lambda s: near[s])


def _points(name, box, L, side):
    """Хэрэгслийн холболтын цэгүүд, хананы дагуух координатаар."""
    lo, hi = (box[0], box[2]) if side in ("back", "front") else (box[1], box[3])
    if name == "_stall":
        n = max(1, int(L // STALL_W))
        return [lo + (hi - lo) * (k + 0.5) / n for k in range(n)]
    if name in ("_counter", "_kitchen"):   # угаалтуур уртын 0.3-т, зурагчийн u чиглэлээр
        return [hi - L * 0.3 if side in ("back", "right") else lo + L * 0.3]
    return [(lo + hi) / 2]


def wet_groups(B):
    """Хана дундаа нийлдэг нойтон өрөөнүүдийн бүлэг: [[(rect, room, num, [fixture])]]."""
    rooms = []
    food, shop = _food().is_food(B.plan), _food().jarvis_shop.is_shop(B.plan)
    if food or shop:
        FIXTURES.update(_food().FIXTURES)
    for rect, r, num, _ in B.room_rects:
        fx = []
        if food and getattr(B, "bar", None) and EL._kind(r["name"]) == "dining":
            b = B.bar["box"]              # заалаас зөвхөн барын хэсэг
            rect = (max(rect[0], b[0]), max(rect[1], b[1]), min(rect[2], b[2]), min(rect[3], b[3]))
        for name, box, L, D in B.items:
            if name in FIXTURES and box[0] >= rect[0] - 1 and box[1] >= rect[1] - 1 and box[2] <= rect[2] + 1 and box[3] <= rect[3] + 1:
                side = _side_of(box, L, D, rect)
                fx += [{"name": name, "side": side, "at": p, "box": box} for p in _points(name, box, L, side)]
        if fx and shop and EL._kind(r["name"]) in ("dining", "reception", "other"):      # том заалаас зөвхөн ус хэрэглэх хэсэг
            bs = [f["box"] for f in fx]
            rect = (max(rect[0], min(b[0] for b in bs) - 700), max(rect[1], min(b[1] for b in bs) - 700), min(rect[2], max(b[2] for b in bs) + 700), min(rect[3], max(b[3] for b in bs) + 700))
        if fx:
            rooms.append((rect, r, num, fx))
    groups = []
    for room in rooms:
        # гал тогоо, барын үйлдвэрлэлийн бохир (өөх баригчтай) ариун цэврийн бохироос тусдаа
        hit = [] if food and not _is_sanitary(room) else \
            [g for g in groups if any(PR._overlap(room[0], q[0], 260) and (not food or _is_sanitary(q)) for q in g)]
        merged = [room] + [q for g in hit for q in g]
        groups = [g for g in groups if g not in hit] + [merged]
    return [sorted(g, key=lambda t: (t[0][0], t[0][1])) for g in groups]


class _Frame:
    """Босоо хоолойтой ханын координат: t = ханын дагуу, n = хананаас дотогш."""

    def __init__(self, side, c):
        self.side, self.c = side, c

    def pt(self, t, n):
        return {"back": (t, self.c - n), "front": (t, self.c + n), "left": (self.c + n, t), "right": (self.c - n, t)}[self.side]

    def span(self, box):
        """(t0, t1, n0, n1)"""
        if self.side in ("back", "front"):
            n = (self.c - box[3], self.c - box[1]) if self.side == "back" else (box[1] - self.c, box[3] - self.c)
            return (box[0], box[2]) + n
        n = (self.c - box[2], self.c - box[0]) if self.side == "right" else (box[0] - self.c, box[2] - self.c)
        return (box[1], box[3]) + n


EDGE = {"back": 3, "front": 1, "left": 0, "right": 2}


def _doorways(B):
    """Дотор хаалга, задгай гарцын нүх, хоёр тал руугаа 300 мм (B-ийн координат): босоо хоолой энд зогсохгүй."""
    if not getattr(B, "room_rects", None):
        return []
    rect, r, *_ = B.room_rects[0]
    nx0, ny0, _, _ = PR.net_rect(r, B.plan)
    ox, oy = rect[0] - nx0, rect[1] - ny0
    out = []
    for go, gc, ga, gb in jarvis_plan.interior_walls(B.plan_lv, B.plan["w"], B.plan["d"])[1]:
        c, a, b = gc * 1000, ga * 1000, gb * 1000
        out.append((ox + a, oy + c - 300, ox + b, oy + c + 300) if go == "h" else (ox + c - 300, oy + a, ox + c + 300, oy + b))
    return out


def routes(floors):
    """Давхар бүрийн бүлгүүдийн шугам, доороос дээш: босоо хоолой аль болох доод давхрынхаа дээр. [[route()]]
    floors: бүгд нэг эхлэлтэй (ox=0) floor_ops-ийн B-үүд."""
    out, low = [], []
    for B in floors:
        rs = [route(g, low, _doorways(B)) for g in wet_groups(B)]
        low = [R["frame"].pt(R["stack"], 0) for R in rs]
        out.append(rs)
    return out


def route(group, below=(), doorways=()):
    """Нэг бүлгийн шугам: {'frame', 'stack', 'runs': [(давхарга, [цэг], диаметр)], 'traps', 'cleanouts', 'points'}."""
    fx = [(room, f) for room in group for f in room[3]]
    toilets = [(room, f) for room, f in fx if FIXTURES[f["name"]][1] >= 100] or fx
    # гол шугам: хамгийн олон нойтон өрөөнд нийтлэг хана (тэнцвэл суултуур олонтой нь)
    best = None
    for s_ in EL.ORDER:
        for room in group:
            c = room[0][EDGE[s_]]
            on = [q for q in group if abs(q[0][EDGE[s_]] - c) < 60]
            key = (-len(on), -sum(1 for q, f in toilets if f["side"] == s_ and q in on), -sum(1 for q, f in fx if f["side"] == s_))
            if best is None or key < best[0]:
                best = (key, s_, c)
    _, side, c = best
    fr = _Frame(side, c)
    # босоо хоолой: суултууртай өрөөний булан, хэрэгсэлгүй, суултууруудад ойр
    ts = [f["at"] if f["side"] == side else fr.span(f["box"])[0] for _, f in toilets]
    best = None
    for rect, _, _, items in [room for room in group if any(FIXTURES[f["name"]][1] >= 100 for f in room[3])] or group:
        t0, t1, *_ = fr.span(rect)
        steps = max(1, int((t1 - t0 - 260) // 50))
        for t in [t0 + 130 + (t1 - t0 - 260) * i / steps for i in range(steps + 1)]:
            box = (t - 90, t + 90)
            a, b = fr.pt(t - 90, 0), fr.pt(t + 90, 180)
            spot = (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
            hits = 9 * any(PR._overlap(spot, d) for d in doorways) + sum(1 for f in items if fr.span(f["box"])[2] < 560 and box[0] < fr.span(f["box"])[1] and box[1] > fr.span(f["box"])[0])
            off = min((math.dist(fr.pt(t, 0), q) for q in below), default=0)
            key = (hits, off if off < 4000 else 4000, min(t - t0, t1 - t) > 150, sum(abs(t - q) for q in ts), t)   # чөлөөт зай, булан, ойр
            if best is None or key < best[0]:
                best = (key, t, rect)
    _, st, srect = best
    runs, points, reach = [], [], {}
    for room, f in fx:
        name, dia, hot, *_ = FIXTURES[f["name"]]
        t0, t1, n0, n1 = fr.span(room[0])
        for layer in ((K1,) if dia else ()) + (B1,) + ((T3,) if hot else ()):
            off = OFF[layer]
            shift = {K1: 0, B1: -70, T3: 70}[layer] if hot else {K1: 0, B1: 130}[layer]
            a = f["at"] + shift
            if f["side"] == side:                       # тулгуур ханан дээр: шууд гол шугам руу
                path = [(a, n0 + off + (230 if layer == K1 else 60)), (a, off)]
            elif f["side"] in ("back", "front", "left", "right") and (f["side"] in ("back", "front")) == (side in ("back", "front")):
                e, s_ = (t0, 1) if abs(a - t0) < abs(a - t1) else (t1, -1)      # эсрэг хана: хажуу ханыг дагаж
                path = [(a, n1 - off - 60), (a, n1 - off), (e + s_ * off, n1 - off), (e + s_ * off, off)]
            else:                                         # хажуу хана: түүнийг дагаж
                low = f["side"] in ("left", "front") if side in ("back", "front") else f["side"] == "front"
                e, s_ = (t0, 1) if low else (t1, -1)
                b = {"back": fr.c - a, "right": fr.c - a, "front": a - fr.c, "left": a - fr.c}[side]
                path = [(e + s_ * (off + 60), b), (e + s_ * off, b), (e + s_ * off, off)]
            runs.append((layer, [fr.pt(*p) for p in path], dia if layer == K1 else 20))
            points.append((layer, fr.pt(*path[0]), f["name"]))
            reach.setdefault(layer, []).append((path[-1][0], dia if layer == K1 else 20))
    # шалны трап: ариун цэврийн өрөө бүрт, хэрэгсэл, хаалганаас зайдуу
    traps = []
    for rect, r, num, items in group:
        if not any(FIXTURES[f["name"]][1] >= 100 or f["name"] in ("_sink3", "_tank", "_shower") for f in items):
            continue
        t0, t1, n0, n1 = fr.span(rect)
        cand = []
        for i in range(1, 10):
            for j in range(3, 9):
                t, n = t0 + (t1 - t0) * i / 10, n0 + (n1 - n0) * j / 10
                gap = min(max(s[0] - t, t - s[1], s[2] - n, n - s[3]) for s in (fr.span(f["box"]) for f in items))
                near = min(abs(t - f["at"]) for f in items if f["side"] == side) if any(f["side"] == side for f in items) else 999
                cand.append((gap < 120, near < 150, abs(i - 5) + j, t, n))
        *_, t, n = min(cand)
        traps.append(fr.pt(t, n))
        runs.append((K1, [fr.pt(t, n), fr.pt(t, OFF[K1])], 50))
        reach.setdefault(K1, []).append((t, 50))
    # гол шугам: босоо хоолойн хоёр тал руу
    main, clean = [], []
    for layer, ends in reach.items():
        riser = st if layer == K1 else st
        for sgn in (-1, 1):
            far = [(abs(t - riser), t, d) for t, d in ends if (t - riser) * sgn > 1]
            if not far:
                continue
            big = [x for x in far if x[2] >= 100]
            cut = riser
            if layer == K1 and big:
                cut = max(big)[1]
                main.append((K1, [fr.pt(riser, OFF[K1]), fr.pt(cut, OFF[K1])], 110))
            end = max(far)[1]
            if abs(end - cut) > 1:
                main.append((layer, [fr.pt(cut, OFF[layer]), fr.pt(end, OFF[layer])], 50 if layer == K1 else 20))
            if layer == K1:
                clean.append((fr.pt(end, OFF[K1]), sgn))
    return {"frame": fr, "stack": st, "rect": srect, "runs": runs, "main": main, "traps": traps, "clean": clean,
            "points": points, "group": group}


def lengths(routes):
    """Планаар хэмжсэн урт, м: {(давхарга, диаметр): м}. Давхацсан хэсгийг нэг удаа, том диаметрээр нь тооцно."""
    lines = {}
    for R in routes:
        for layer, pts, dia in R["runs"] + R["main"]:
            for a, b in zip(pts, pts[1:]):
                k = 0 if abs(a[1] - b[1]) < 1 else 1          # 0: хэвтээ, 1: босоо
                lines.setdefault((layer, k, round(a[1 - k] / 20)), []).append((min(a[k], b[k]), max(a[k], b[k]), dia))
    out = {}
    for (layer, *_), segs in lines.items():
        cuts = sorted({v for a, b, _ in segs for v in (a, b)})
        for a, b in zip(cuts, cuts[1:]):
            on = [d for p, q, d in segs if p <= a and q >= b]
            if on:
                out[(layer, max(on))] = out.get((layer, max(on)), 0) + (b - a) / 1000
    return out


# ---------- Томруулсан фрагмент ----------
def _clip_poly(pts, box):
    """Олон өнцөгтийг тэгш өнцөгтөөр таслана (Sutherland-Hodgman)."""
    for axis, lim, keep_low in ((0, box[0], False), (0, box[2], True), (1, box[1], False), (1, box[3], True)):
        out = []
        inside = lambda p: p[axis] <= lim if keep_low else p[axis] >= lim
        for k, q in enumerate(pts):
            p = pts[k - 1]
            if inside(p) != inside(q):
                f = (lim - p[axis]) / (q[axis] - p[axis])
                out.append((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f))
            if inside(q):
                out.append(q)
        pts = out
        if not pts:
            return []
    return pts


def _clip_line(a, b, box):
    t0, t1 = 0.0, 1.0
    d = (b[0] - a[0], b[1] - a[1])
    for p, q in ((-d[0], a[0] - box[0]), (d[0], box[2] - a[0]), (-d[1], a[1] - box[1]), (d[1], box[3] - a[1])):
        if p == 0:
            if q < 0:
                return None
        elif p < 0:
            t0 = max(t0, q / p)
        else:
            t1 = min(t1, q / p)
    return None if t0 >= t1 else ((a[0] + d[0] * t0, a[1] + d[1] * t0), (a[0] + d[0] * t1, a[1] + d[1] * t1))


def _fragment(D, B, box, rects, m, k):
    """floor_ops-ийн хана, хаалга, цонх, хэрэгслийг box-оор тасалж m шилжүүлгээр зурна. k: штрихийн харьцаа."""
    def inside(o):
        b = PR._bbox([o])
        return b[0] >= box[0] - 1 and b[1] >= box[1] - 1 and b[2] <= box[2] + 1 and b[3] <= box[3] + 1

    def in_room(o):
        b = PR._bbox([o])
        return any(b[0] >= r[0] - 2 and b[1] >= r[1] - 2 and b[2] <= r[2] + 2 and b[3] <= r[3] + 2 for r in rects)
    for o in B.ops:
        kind, layer = o[0], o[1]
        if kind in ("text", "dim") or layer.startswith(("A-GRID", "A-ANNO")):
            continue
        if layer in ("A-FLOR-SANT", "I-FURN", "A-FURN", "I-EQPT", "I-EQPT-UNDR"):
            if kind == "ellipse":
                c, mj = o[2], o[3]
                if any(r[0] <= c[0] <= r[2] and r[1] <= c[1] <= r[3] for r in rects):
                    D.ellipse(layer, m(c), mj, o[4])
                continue
            if not in_room(o):
                continue
        if kind == "pline":
            pts = _clip_poly(o[2], box) if o[3] else (o[2] if inside(o) else [])
            if pts:
                h = (o[4][0], o[4][1], o[4][2] * k) if len(o) > 4 and o[4] else None
                D.pl(layer, [m(p) for p in pts], o[3], h)
        elif kind == "line":
            if layer == "A-DOOR" and not inside(o):
                continue
            s = _clip_line(o[2], o[3], box)
            if s:
                D.line(layer, m(s[0]), m(s[1]))
        elif kind == "arc" and inside(("line", layer, o[2], (o[2][0] + o[3] * math.cos(o[4]), o[2][1] + o[3] * math.sin(o[4])))) \
                and inside(("line", layer, o[2], (o[2][0] + o[3] * math.cos(o[5]), o[2][1] + o[3] * math.sin(o[5])))):
            D.arc(layer, m(o[2]), o[3], o[4], o[5])
        elif kind == "circle" and inside(o):
            D.circle(layer, m(o[2]), o[3])


def _dashed(D, layer, pts):
    on, off = D.h(3), D.h(1.3)
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        s = 0.0
        while s < L - 1:
            e = min(L, s + on)
            f = lambda v: (a[0] + (b[0] - a[0]) * v / L, a[1] + (b[1] - a[1]) * v / L)
            D.line(layer, f(s), f(e))
            s = e + off


def _pipe(D, layer, pts):
    if layer == T3:
        _dashed(D, layer, pts)
    else:
        for a, b in zip(pts, pts[1:]):
            if math.dist(a, b) > 1:
                D.line(layer, a, b)


def _draw_group(D, B, R, m, box, sheet_k, no=1, floor=""):
    group, fr = R["group"], R["frame"]
    _fragment(D, B, box, [r[0] for r in group], m, sheet_k)
    for layer, pts, dia in R["runs"] + R["main"]:
        _pipe(D, layer, [m(p) for p in pts])
    # босоо хоолойнууд
    risers = {K1: fr.pt(R["stack"], OFF[K1]), B1: fr.pt(R["stack"], OFF[B1]), T3: fr.pt(R["stack"], OFF[T3])}
    used = {layer for layer, *_ in R["runs"]}
    for layer, r in ((K1, 55), (B1, 28), (T3, 28)):
        if layer in used:
            c = m(risers[layer])
            D.circle(layer, c, max(r, D.h(0.9)))
    prod = _food().is_food(B.plan) and not any(_is_sanitary(room) for room in group)
    sys_ = "К3" if prod else "К1"
    for p in R["traps"]:
        c = m(p)
        s = 75
        D.pl(K1, [(c[0] - s, c[1] - s), (c[0] + s, c[1] - s), (c[0] + s, c[1] + s), (c[0] - s, c[1] + s)])
        D.circle(K1, c, 40)
    for layer, p, _ in R["points"]:
        D.circle(layer, m(p), D.h(0.6))
    horiz = fr.side in ("back", "front")
    boxes, marks = [], []

    def put(s, spots, h=2.0, layer=TX):
        best = None
        for p in spots:
            w = D.h(len(s) * h * 0.62) / 2
            bx = (p[0] - w, p[1] - D.h(h * 0.7), p[0] + w, p[1] + D.h(h * 0.7))
            n = sum(PR._overlap(bx, b) for b in boxes)
            if best is None or n < best[0]:
                best = (n, p, bx)
            if not n:
                break
        boxes.append(best[2])
        marks.append(best[2])
        D.text(layer, s, best[1], h)
    for f in [f for room in group for f in room[3]]:
        b = f["box"]
        p, q = m((b[0], b[1])), m((b[2], b[3]))
        boxes.append((p[0], p[1], q[0], q[1]))
    for p in R["traps"]:
        c = m(p)
        boxes.append((c[0] - 90, c[1] - 90, c[0] + 90, c[1] + 90))
    # өрөөний дугаар, нэр
    for rect, r, num, _ in group:
        a, b = m((rect[0], rect[1])), m((rect[2], rect[3]))
        spots = [((a[0] + b[0]) / 2 + (b[0] - a[0]) * i / 8, a[1] + (b[1] - a[1]) * j / 10)
                 for j in (4, 3, 5, 6, 2, 7) for i in (0, 1, -1, 2, -2)]
        put(num, spots, 3.5)
    for p in R["traps"]:
        c = m(p)
        put("Т", [(c[0] + dx * D.h(5), c[1] + dy * D.h(4)) for dx, dy in ((1, 0), (-1, 0), (0, -1), (0, 1))], 2.2, K1)
    # хоолойн тэмдэглэгээ: гол шугамын гадна талд, ханан дээр заагчтай
    away = {"back": (0, 1), "front": (0, -1), "left": (-1, 0), "right": (1, 0)}[fr.side]
    edge = m(fr.pt(R["stack"], -PR.side_t(B.plan, fr.side)))
    lo, hi = m((box[0], box[1])), m((box[2], box[3]))           # дотор хана гаднаасаа нимгэн: заагч фрагментаас цааш гарахгүй
    edge = (min(max(edge[0], lo[0]), hi[0]), min(max(edge[1], lo[1]), hi[1]))
    ends = []
    for layer, pts, dia in [x for x in R["main"] if x[0] == K1 and math.dist(*x[1]) > 150]:
        a, b = m(pts[0]), m(pts[1])
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        lab = f"{sys_} Ø{dia}, i={'0.02' if dia > 100 else '0.03'}"
        if horiz:
            to = (mid[0], edge[1] + away[1] * D.h(5))
            t = (mid[0], to[1] + away[1] * D.h(2))
        else:
            to = (edge[0] + away[0] * D.h(5), mid[1])
            t = (to[0] + away[0] * D.h(13), mid[1])
        ends.append((to[0] if horiz else to[1], mid, to, t, lab))
    s = R["stack"]
    base = m(fr.pt(s, OFF[K1]))
    names = f"{floor}Ст. {sys_}-{no}" + (f", В1-{no}" if B1 in used else "") + (f", Т3-{no}" if T3 in used else "")
    if horiz:
        to = (base[0], edge[1] + away[1] * D.h(11.5))
        D.line(TX, base, to)
        D.text(TX, names, (to[0], to[1] + away[1] * D.h(2.3)), 2.5)
        if prod:
            D.text(TX, "өөх баригчтай", (to[0] + D.h(36), to[1] + away[1] * D.h(2.3)), 2.0)
    else:
        to = (edge[0] + away[0] * D.h(5), base[1])
        D.line(TX, base, to)
        if floor:               # хажуу талын зай богино: давхрыг тусдаа мөрөнд
            D.text(TX, floor.strip(), (to[0] + away[0] * D.h(23), to[1] + D.h(3.8)), 2.5)
        D.text(TX, names[len(floor):], (to[0] + away[0] * D.h(23), to[1]), 2.5)
        if prod:
            D.text(TX, "өөх баригчтай", (to[0] + away[0] * D.h(23), to[1] + D.h(3.6)), 2.0)
        # шугамын бичгийг босоо хоолойн бичгээс холдуулна
        near = lambda q: (q[0], max(q[1], base[1] + D.h(8)) if q[1] >= base[1] else min(q[1], base[1] - D.h(5)))
        ends = [(near(to_)[1], mid, near(to_), near(t), lab) for _, mid, to_, t, lab in ends]
    ends.sort()
    last = None
    for v, mid, to, t, lab in ends:
        w = D.h(len(lab) * 2.0 * 0.72 + 3) if horiz else D.h(4)
        if last is not None and v < last + w:      # ойрхон бол цааш шилжүүлнэ
            sh = last + w - v
            t = (t[0] + sh, t[1]) if horiz else (t[0], t[1] + sh)
            to = (to[0] + sh, to[1]) if horiz else (to[0], to[1] + sh)
            v += sh
        last = v
        half = D.h(len(lab) * 2.0 * 0.72 / 2 + 1), D.h(2)
        hit = lambda q: any(q[0] - half[0] < b[2] and q[0] + half[0] > b[0] and q[1] - half[1] < b[3] and q[1] + half[1] > b[1] for b in marks)
        for out in (D.h(2 * k) for k in range(9)):         # өрөөний дугаар дээр давхцвал гадагш холдуулна
            if not hit((t[0] + away[0] * out, t[1] + away[1] * out)):
                t, to = ((q[0] + away[0] * out, q[1] + away[1] * out) for q in (t, to))
                break
        D.line(TX, mid, to)
        D.text(TX, lab, t, 2.0)
    for p, sgn in R["clean"]:
        c = m(p)
        d = D.h(1.2)
        D.line(K1, (c[0] - d, c[1] - d), (c[0] + d, c[1] + d))
        D.line(K1, (c[0] - d, c[1] + d), (c[0] + d, c[1] - d))
    # хэмжээс: дотор талд, хананы нүүр ба холболтын тэнхлэгүүд
    rects = [r[0] for r in group]
    vals = set()
    for rect in rects:
        t0, t1, *_ = fr.span(rect)
        vals |= {round(t0), round(t1)}
    for room in group:
        vals |= {round(f["at"]) for f in room[3] if f["side"] == fr.side}
    vals = sorted(vals)
    far = max(fr.span(r)[3] for r in rects)
    far_pt = m(fr.pt(vals[0], far + PR.wall_t(B.plan)[1]))
    for k, seq in enumerate((vals, [vals[0], vals[-1]])):
        segs = [(a, b) for a, b in zip(seq, seq[1:]) if b - a >= 15]
        for (a, b), slot in zip(segs, PR._dim_text_slots(D, segs)):
            p, q = m(fr.pt(a, far)), m(fr.pt(b, far))
            narrow = (b - a) / D.sc < 7
            if horiz:
                y = far_pt[1] - away[1] * D.h(9 + 7 * k)
                D.dim((p[0], far_pt[1]), (q[0], far_pt[1]), ((p[0] + q[0]) / 2, y),
                      (m(fr.pt(slot, far))[0], y - D.h(2.2)) if narrow else None)
            else:
                x = far_pt[0] - away[0] * D.h(9 + 7 * k)
                D.dim((far_pt[0], p[1]), (far_pt[0], q[1]), (x, (p[1] + q[1]) / 2),
                      (x + D.h(2.4), m(fr.pt(slot, far))[1]) if narrow else None)


def _legend(D, x, y, food=False):
    """Тэмдэглэгээ: шугам, холболт, трап, цэвэрлэгээ."""
    D.text(TX, "Тэмдэглэгээ", (x, y + D.h(4)), 3.0, "l")
    rows = [(K1, "К1 бохир" + (", К3 үйлдвэрийн" if food else "")), (B1, "В1 хүйтэн ус"), (T3, "Т3 халуун ус"), ("riser", "Ст. босоо хоолой"), ("trap", "Т шалны трап Ø50"),
            ("clean", "Цэвэрлэгээний таг")]
    for i, (k, s) in enumerate(rows):
        yy = y - D.h(3 + 5.5 * i)
        a, b = (x, yy), (x + D.h(12), yy)
        c = (x + D.h(6), yy)
        if k in (K1, B1, T3):
            _pipe(D, k, [a, b])
        elif k == "riser":
            D.circle(K1, c, D.h(1.4))
        elif k == "trap":
            h = D.h(1.5)
            D.pl(K1, [(c[0] - h, yy - h), (c[0] + h, yy - h), (c[0] + h, yy + h), (c[0] - h, yy + h)])
            D.circle(K1, c, D.h(0.8))
        else:
            h = D.h(1.2)
            D.line(K1, (c[0] - h, yy - h), (c[0] + h, yy + h))
            D.line(K1, (c[0] - h, yy + h), (c[0] + h, yy - h))
        D.text(TX, s, (x + D.h(15), yy), 2.2, "l")


def _outer(u, plan, T):
    """Хүрээний (зүүн, доод, баруун, дээд) тал гадна хананд тулсан эсэх."""
    W, H = plan["w"] * 1000, plan["d"] * 1000
    return (u[0] < T + 60, u[1] < T + 60, u[2] > W - T - 60, u[3] > H - T - 60)


def water_sheets(plan, floors, x0):
    """Ус, бохирын хуудсууд: [(нэр, Builder, төв, масштаб)]. floors: тавилгатай floor_ops-ийн B-үүд."""
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    T, TI = PR.wall_t(plan)
    todo, found, lines = [], [], routes(floors)
    food = _food().is_food(plan)
    under = "floor_z" in floors[0].plan if floors else False           # эхнийх нь зоорь (jarvis_house.whole)
    for li, B in enumerate(floors):
        many = f"{li + (0 if under else 1)}-р давхар: " if li or not under else "Зоорь: "
        for no, R in enumerate(lines[li], 1):
            g = R["group"]
            R["no"], R["floor"] = no, many if len(floors) > 1 else ""
            u = (min(r[0][0] for r in g), min(r[0][1] for r in g), max(r[0][2] for r in g), max(r[0][3] for r in g))
            todo.append((li, B, R, tuple(v + sg * (PR.side_t(plan, s) if out_ else TI + 60) for v, sg, out_, s in zip(u, (-1, -1, 1, 1), _outer(u, plan, T), ("left", "front", "right", "back"))), R["frame"].side in ("left", "right")))
            found.append(R)
    if not todo:
        return []
    top = 7.0 if all(t[4] for t in todo) else 17.0
    side = 47.0 if any(t[4] for t in todo) else 24.0                      # фрагментийн дээд, хажуу зай (заагч, хэмжээс), хуудасны мм
    area_h = vh - (4 if food or _food().jarvis_shop.is_shop(plan) else 72)                            # доор нь хүснэгт
    size = lambda b, s: ((b[2] - b[0]) / s + 2 * side, (b[3] - b[1]) / s + 2 * top + 2)
    sc = next((s for s in (25, 50, 100) if all(size(t[3], s)[0] <= vw and size(t[3], s)[1] <= area_h for t in todo)), 100)
    pages, used = [[]], 0.0
    for t in todo:
        w = size(t[3], sc)[0]
        if pages[-1] and used + w > vw:
            pages.append([])
            used = 0.0
        pages[-1].append((used, t))
        used += w
    out = []
    count = {}
    for R in found:
        for room in R["group"]:
            for f in room[3]:
                count[f["name"]] = count.get(f["name"], 0) + 1
    ntrap = sum(len(R["traps"]) for R in found)
    big = food or _food().jarvis_shop.is_shop(plan)
    if big:
        pages.append([])            # олон төхөөрөмжтэй: хүснэгтүүд тусдаа хуудсанд
    for k, page in enumerate(pages):
        D = PR.Builder(sc)
        for u, (li, B, R, box, _) in page:
            ox = x0 + (u + side) * sc - box[0]
            oy = (vh - top) * sc - box[3]
            _draw_group(D, B, R, lambda p, ox=ox, oy=oy: (p[0] + ox, p[1] + oy), box, sc / B.sc, R["no"],
                        R["floor"])
        y = (vh - 12 if big else 60) * sc
        if k == (len(pages) - 1 if big else 0):
            rows = [(str(i + 1), FIXTURES[n][0], str(count[n]), f"Ø{FIXTURES[n][1]}" if FIXTURES[n][1] else "-", str(FIXTURES[n][3]) if FIXTURES[n][1] else "-",
                     "В1, Т3" if FIXTURES[n][2] else "В1", str(FIXTURES[n][4])) for i, n in enumerate(q for q in FIXTURES if q in count)]
            rows.append((str(len(rows) + 1), "Шалны трап", str(ntrap), "Ø50", "0", "-", "-"))
            if food:
                rows.append((str(len(rows) + 1), "Өөх баригч (К3 шугамд)", str(sum(1 for *_, R, _, _ in todo if not any(
                    _is_sanitary(q) for q in R["group"]))), "Ø50", "0", "-", "-"))
            by = PR._table(D, x0 + 4 * sc, y, "Холболтын хүснэгт", [("№", 8), ("Хэрэгсэл", 62), ("Тоо", 12), ("Бохир", 16), ("h, мм", 14), ("Ус", 18),
                                                                ("h, мм", 14)], rows, row_mm=min(7.0, 57 / (len(rows) + 1)) if not big else 7)
            m = lengths(found)
            rows = [(f"{ {K1: 'К1, К3' if food else 'К1', B1: 'В1', T3: 'Т3'}[a]}", f"{'PVC бохирын хоолой' if a == K1 else 'PP-R/PEX усны хоолой'} Ø{d}", f"{v:.1f} м")
                    for (a, d), v in sorted(m.items(), key=lambda kv: ([K1, B1, T3].index(kv[0][0]), -kv[0][1]))]
            PR._table(D, x0 + 156 * sc, y, "Хоолойн урт (план дээр)", [("Систем", 16), ("Материал", 62), ("Урт", 18)], rows, row_mm=min(7.0, 57 / (len(rows) + 1)) if not big else 7)
            _legend(D, x0 + 262 * sc, y, food)
            own = plan.get("purpose", "house") == "house"
            for i, s in enumerate(("Налуу: Ø50 i=0.03, Ø110 i=0.02", "(СНиП 2.04.01-85*, гадаад жишиг).", "Урт: босоо хэсэг, холбох хэрэгсэл ороогүй.",
                                   *(("Гадна ус, бохирын холболт (төв шугам,", "худаг, септик) энэ зурагт ороогүй.") if own else
                                     ("Босоо хоолойг барилгын байгаа", "босоо хоолойн байрлалтай тулгана.")),
                                   *(("Зоорийн бохир гудамжны шугамаас доор", "бол өргөх насостой худаг хэрэгтэй.") if under else ()), "Хоолой гадна ханын дотор талд, дулаанд.",
                                   "Диаметр, даралтыг инженер батална.")):
                D.text(TX, s, (x0 + 318 * sc, y - D.h(1 + 4.6 * i)), 1.8, "l")
        title = "Ус, бохирын байгуулалт" + (f" {k + 1}" if len(pages) > 1 else "")
        if big and not page:
            title = "Ус, бохирын холболт"
        out.append((title, D, (x0 + vw * sc / 2, vh * sc / 2), sc))
        x0 += vw * sc + 5000
    return out


# ---------- Чадлын жагсаалт ----------
WATT = {   # нэр: (Вт, эх сурвалж)
    "desk": ("Ажлын байр (компьютер, дэлгэц)", 300), "panel": ("LED хавтан 600x600", 36), "spot": ("Цэгэн LED гэрэл", 10),
    **{"lt_" + k: (v[0], v[1]) for k, v in LT.FIX.items() if k != "ГЛ"},
    "printer": ("Лазер принтер, олшруулагч", 800), "tv": ("Дэлгэц/проектор (хурлын өрөө)", 150), "kettle": ("Ус буцалгагч", 2000),
    "coffee": ("Кофе чанагч", 1200), "micro": ("Богино долгионы зуух", 1300), "fridge": ("Хөргөгч", 150),
    "rack": ("Серверийн тавиур, сүлжээ", 1500), "boiler": ("Ус халаагуур (төвийн халуун усгүй бол)", 2000),
    "outlet": ("Ханын залгуур, чөлөөт", 150),
}
HOME_DEMAND = 0.5        # нэг айл: таамаг, инженер баталгаажуулна
FOOD_DEMAND = 0.7        # кофе шоп, ресторан: таамаг, инженер баталгаажуулна
SHOP_DEMAND = 0.7       # дэлгүүр, салон, спа: таамаг, инженер баталгаажуулна
DEMAND = 0.6             # оффисын барилгын нийт хэрэглээний коэффициент 0.5-0.6 (СП 256-ийн жишиг тооцоо); инженер баталгаажуулна
GROUP_W = 2200           # нэг бүлгийн зорилтот дээд ачаалал, Вт (16 А автоматад нөөцтэй)
COS = 0.95


def loads(plan, floors, panels):
    """[(түлхүүр, байршил, тоо)] зурсан планаас. panels(w, d, өрөөний төрөл) → хавтангийн тоо."""
    if plan.get("purpose", "house") in FN.HOME:
        import jarvis_house
        return jarvis_house.home_loads(plan, floors)
    n = {}

    def add(key, where, k=1):
        if k:
            n.setdefault(key, [0, []])
            n[key][0] += k
            if where not in n[key][1]:
                n[key][1].append(where)
    food = _food().is_food(plan) or _food().jarvis_shop.is_shop(plan)
    if food:
        WATT.update(_food().watts())
    for B in floors:
        for idx, (rect, r, num, _) in enumerate(B.room_rects):
            kind = EL._kind(r["name"])
            inside = [name for name, box, *_ in B.items if PR._overlap(box, rect)]
            pts = sum(1 for x, y in getattr(B, "ws", []) if rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3])
            if kind != "meeting":
                add("desk", num, pts)
            w, d = (rect[2] - rect[0]) / 1000, (rect[3] - rect[1]) / 1000
            if plan.get("light"):
                pass                       # доор: jarvis_light-ийн яг тоо
            elif kind in ("wc", "server"):
                add("spot", num)
            else:
                add("panel", num, panels(w, d, kind))
            dev = EL.devices(EL.room_walls(B, plan, B.plan_lv, idx, rect), kind)
            sockets = sum(1 for _, _, z, what in dev if what == "socket" and z != EL.SCREEN_Z)     # дэлгэц тусдаа мөртэй
            if food:
                eq = sum(1 for x in _food().devices(EL.room_walls(B, plan, B.plan_lv, idx, rect), EL.ORDER))
                add("outlet", num, max(0, sockets - eq))
            elif kind == "kitchen":
                for k in ("kettle", "coffee", "micro", "fridge"):
                    add(k, num)
            else:
                add("outlet", num, sockets)
            if kind == "meeting":
                add("tv", num)
            if kind == "open":
                add("printer", num, max(1, math.ceil(pts / 30)))
            if kind == "server":
                add("rack", num, inside.count("_rack") if food else max(1, inside.count("_rack")))      # баар, рестораны техникийн өрөө сервергүй
            if kind == "wc" and "boiler" not in n:
                add("boiler", num)
    if plan.get("light"):
        for room in LT.design(plan):
            for k, q in LT.counts([room]).items():
                add("panel" if k == "ГЛ" else "lt_" + k, room["num"], q)
        for k in LT.LINEAR:                # метрээр
            if "lt_" + k in n:
                n["lt_" + k][0] = math.ceil(n["lt_" + k][0] - 1e-6)
    if food:
        n.update(_food().loads(floors))
    return [(k, ", ".join(n[k][1]), n[k][0]) for k in WATT if k in n]


def groups(rows):
    """Групп шугамын санал: [(юу, Вт, А)]. Том хэрэглэгч бүр тусдаа, бусад нь GROUP_W хүртэл."""
    by = {k: q for k, _, q in rows}
    out = []

    def split(name, keys):
        total = [(WATT[k][1], by.get(k, 0)) for k in keys]
        w = sum(a * b for a, b in total)
        if not w:
            return
        n = math.ceil(w / GROUP_W)
        unit = total[0][0]
        if len(keys) == 1:                      # ижил хэрэглэгчийг бүхлээр нь хуваана
            q = by[keys[0]]
            per = max(1, int(GROUP_W // unit))
            for i in range(0, q, per):
                c = min(per, q - i)
                out.append((f"{name} ({c} ш)", c * unit))
        else:
            for i in range(n):
                out.append((name + (f" {i + 1}/{n}" if n > 1 else ""), w / n))
    split("Гэрэлтүүлэг", ("panel", "spot") + tuple(k for k in WATT if k.startswith("lt_")))
    split("Ажлын байр", ("desk",))
    split("Ханын залгуур", ("outlet",))
    import jarvis_shop
    small = [k for k in by if k[3:] in jarvis_shop.OWN and WATT[k][1] <= 200] if any(k.startswith("eq_") for k in by) else []      # өлгүүр, тавиурын LED, касс: нийлүүлнэ
    if small:
        out.append(("Тавилгын гэрэл, касс", sum(WATT[k][1] * by[k] for k in small)))
    for k in ("printer", "tv", "kettle", "coffee", "micro", "fridge", "rack", "boiler") + tuple(k for k in by if k.startswith("eq_") and k not in small):
        for _ in range(by.get(k, 0)):
            out.append((WATT[k][0].split(" (")[0], WATT[k][1]))
    # 5 кВт ба түүнээс их хэрэглэгч гурван фазаар (400 В)
    return [(s + (", 3ф" if w >= 5000 else ""), w, w / ((math.sqrt(3) * 400 if w >= 5000 else 230) * COS)) for s, w in out]


def power_sheets(plan, floors, panels, x0):
    """Чадлын жагсаалтын хуудас (хүснэгт)."""
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    sc = 100
    rows = loads(plan, floors, panels)
    D = PR.Builder(sc)
    top = (vh - 12) * sc
    total = sum(WATT[k][1] * q for k, _, q in rows)
    food = _food().is_food(plan)
    home = plan.get("purpose", "house") in FN.HOME
    demand = FOOD_DEMAND if food else SHOP_DEMAND if _food().jarvis_shop.is_shop(plan) else HOME_DEMAND if home else DEMAND
    body = [(str(i + 1), WATT[k][0], w if len(w) <= 20 else w[:w.rfind(",", 0, 18)] + "...", str(q), str(WATT[k][1]), f"{WATT[k][1] * q / 1000:.2f}")
            for i, (k, w, q) in enumerate(rows)]
    body += [("", "Суурилуулсан чадал, нийт", "", "", "", f"{total / 1000:.2f}"),
             ("", f"Тооцооны чадал, Кс = {demand:g}", "", "", "", f"{total * demand / 1000:.2f}")]
    y = PR._table(D, x0 + 400, top, "Тоног төхөөрөмж, чадал", [("№", 10), ("Нэр", 74), ("Өрөө №", 36), ("Тоо", 14), ("Вт", 16), ("Нийт, кВт", 22)], body,
                  row_mm=next((h for h in (7, 6.5, 6, 5.5) if (len(body) + 1) * h <= vh - 16), 5))        # урт жагсаалт хуудаснаас халихгүй
    notes = ["Чадал нь ердийн хэрэгслийн жишиг утга (Virginia Tech Extension, Engineering ToolBox). Гэрлийн болон",
             "серверийн чадал, Кс нь таамаг. Худалдаж авах загварын паспортын чадлаар солино.",
             "Халаалт, агааржуулалт, агаар хөргөгчийн чадал ороогүй.",
             "Нойтон өрөө, гал тогооны залгуур 30 мА УЗО-той, газардуулгатай байна (инженер баталгаажуулна).",
             "Кабелийн огтлол, автомат, фазын тэнцвэрийг цахилгааны инженер тооцоолж батална."]
    if food:
        notes[:2] = ["Чадал нь ердийн загварын жишиг утга (KitchenAll, IPEC). Гэрлийн чадал, Кс нь таамаг.",
                     "Худалдаж авах загварын паспортын чадлаар солино. 3ф: гурван фаз, 400 В."]
    if home:
        import jarvis_house
        notes[:2] = ["Чадал нь ердийн хэрэгслийн жишиг утга, гэрлийн чадал ба Кс нь таамаг.", "Худалдаж авах загварын паспортын чадлаар солино. 3ф: гурван фаз, 400 В."]
        notes[2] = "Цахилгаан халаалт, агаар хөргөгчийн чадал ороогүй."
    gr = [(f"Гр. {i + 1}", s, f"{w / 1000:.2f}", f"{a:.1f}") for i, (s, w, a) in
          enumerate(jarvis_house.groups(plan, floors) if home else groups(rows))]
    cols = [("Групп", 14), ("Хэрэглэгч", 60), ("кВт", 13), ("А, 230В", 15)]
    if len(gr) > 20:                                  # олон бүлэг: хоёр баганад
        cols[3] = ("А", 11)
        half = math.ceil(len(gr) / 2)
        nx, y2 = x0 + 18400, PR._table(D, x0 + 18400, top, "Групп шугамын санал", cols, gr[:half])
        PR._table(D, x0 + 28500, top, "Үргэлжлэл", cols, gr[half:])
    else:
        nx, y2 = x0 + 19600, PR._table(D, x0 + 19600, top, "Групп шугамын санал", cols, gr)
    at = (x0 + 400, y) if y - D.h(28) > 0 else (nx, y2)       # урт жагсаалт: тайлбар баруун талд
    for i, s in enumerate(notes):
        D.text("A-ANNO-TABL", s, (at[0], at[1] - D.h(6 + 5 * i)), 2.2, "l")
    return [("Чадлын жагсаалт", D, (x0 + vw * sc / 2, vh * sc / 2), sc)]
