"""JARVIS: COM ажиллахгүй үед мэргэжлийн планыг DXF (R12, ASCII) файлаар гаргах нөөц арга.

AutoCAD-ийн аль ч хувилбар (LT ч) нээж чадна. Хэмжээсийг шугам+бичиг болгон задалж, штрихийг ташуу шугамаар зурна.
Хуудасны хүрээ, штампыг загварын орон зайд масштабаар нь томруулж байрлуулна (хэвлэхдээ Window-оор 1:N).
"""
import math

import jarvis_acadpro as PR


def _enc(s):
    """ASCII бус тэмдэгтийг AutoCAD-ийн \\U+XXXX болгоно (кирилл, м² зөв гарна)."""
    return "".join(ch if ord(ch) < 128 else f"\\U+{ord(ch):04X}" for ch in str(s))


class _W:
    def __init__(self):
        self.lines = []

    def g(self, code, value):
        self.lines.append(str(code))
        if isinstance(value, float):
            value = f"{value:.4f}"
        self.lines.append(str(value))

    def line(self, layer, a, b):
        self.g(0, "LINE"), self.g(8, layer)
        self.g(10, float(a[0])), self.g(20, float(a[1])), self.g(30, 0.0)
        self.g(11, float(b[0])), self.g(21, float(b[1])), self.g(31, 0.0)

    def pline(self, layer, pts, closed):
        self.g(0, "POLYLINE"), self.g(8, layer), self.g(66, 1), self.g(70, 1 if closed else 0)
        self.g(10, 0.0), self.g(20, 0.0), self.g(30, 0.0)
        for x, y in pts:
            self.g(0, "VERTEX"), self.g(8, layer), self.g(10, float(x)), self.g(20, float(y)), self.g(30, 0.0)
        self.g(0, "SEQEND"), self.g(8, layer)

    def circle(self, layer, c, r):
        self.g(0, "CIRCLE"), self.g(8, layer), self.g(10, float(c[0])), self.g(20, float(c[1])), self.g(30, 0.0)
        self.g(40, float(r))

    def arc(self, layer, c, r, a0, a1):
        self.g(0, "ARC"), self.g(8, layer), self.g(10, float(c[0])), self.g(20, float(c[1])), self.g(30, 0.0)
        self.g(40, float(r)), self.g(50, math.degrees(a0) % 360), self.g(51, math.degrees(a1) % 360)

    def text(self, layer, s, p, h, align="c", rot=0.0):
        self.g(0, "TEXT"), self.g(8, layer), self.g(10, float(p[0])), self.g(20, float(p[1])), self.g(30, 0.0)
        self.g(40, float(h)), self.g(1, _enc(s)), self.g(7, "JARVIS")
        if rot:
            self.g(50, float(rot))
        self.g(72, 0 if align == "l" else 1)
        self.g(11, float(p[0])), self.g(21, float(p[1])), self.g(31, 0.0)
        self.g(73, 2)


def _hatch_poly(w, layer, pts, spacing):
    """45° ташуу штрих: шугам бүрийг олон өнцөгттэй огтлолцуулж, дотор талын хэсгийг зурна."""
    if spacing <= 0 or len(pts) < 3:
        return
    # u = y - x тогтмол шугамууд; v = x + y дагуу параметр
    us = [p[1] - p[0] for p in pts]
    u = math.floor(min(us) / spacing) * spacing + spacing / 2
    n = len(pts)
    while u < max(us):
        hits = []
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            u0, u1 = y0 - x0, y1 - x1
            if (u0 - u) * (u1 - u) < 0:
                t = (u - u0) / (u1 - u0)
                x = x0 + (x1 - x0) * t
                hits.append(x)
        hits.sort()
        for xa, xb in zip(hits[0::2], hits[1::2]):
            if xb - xa > 0.5:
                w.line(layer, (xa, xa + u), (xb, xb + u))
        u += spacing


def _solid(w, layer, pts):
    """Гүдгэр олон өнцөгтийн дүүргэлт: R12-ийн SOLID гурвалжин, дөрвөн өнцөгтөөр. Хотгор дүрсийг алгасна."""
    n = len(pts)
    turn = [(pts[(i + 1) % n][0] - pts[i][0]) * (pts[(i + 2) % n][1] - pts[(i + 1) % n][1]) -
            (pts[(i + 1) % n][1] - pts[i][1]) * (pts[(i + 2) % n][0] - pts[(i + 1) % n][0]) for i in range(n)]
    if n < 3 or (min(turn) < -1e-6 and max(turn) > 1e-6):
        return
    for q in ([pts] if n == 4 else [[pts[0], pts[i], pts[i + 1]] for i in range(1, n - 1)]):
        a, b, c, d = q if len(q) == 4 else (*q, q[2])
        w.g(0, "SOLID"), w.g(8, layer)
        for k, p in enumerate((a, b, d, c)):       # SOLID-ийн 3, 4-р орой солигдсон дараалалтай
            w.g(10 + k, float(p[0])), w.g(20 + k, float(p[1])), w.g(30 + k, 0.0)


def _dim(w, op, sc):
    p1, p2, tp = op[2], op[3], op[4]
    sc = op[5] if len(op) > 5 and op[5] else sc   # хуудас бүр өөр масштабтай байж болно
    layer = op[1]
    horiz = abs(p1[1] - p2[1]) < 1
    q1, q2 = ((p1[0], tp[1]), (p2[0], tp[1])) if horiz else ((tp[0], p1[1]), (tp[0], p2[1]))
    gap, ext, tk = 2 * sc, 2 * sc, 1.2 * sc
    for p, q in ((p1, q1), (p2, q2)):
        s = 1 if ((q[1] - p[1]) if horiz else (q[0] - p[0])) > 0 else -1
        if horiz:
            w.line(layer, (p[0], p[1] + s * gap), (q[0], q[1] + s * ext))
        else:
            w.line(layer, (p[0] + s * gap, p[1]), (q[0] + s * ext, q[1]))
    w.line(layer, q1, q2)
    for q in (q1, q2):
        w.line(layer, (q[0] - tk, q[1] - tk), (q[0] + tk, q[1] + tk))
    label = f"{math.dist(p1, p2):.0f}"
    tc = op[6] if len(op) > 6 and op[6] else None
    if horiz:
        w.text(layer, label, tc or ((q1[0] + q2[0]) / 2, q1[1] + 1.6 * sc), 2.5 * sc)
    else:
        w.text(layer, label, tc or (q1[0] - 1.6 * sc, (q1[1] + q2[1]) / 2), 2.5 * sc, rot=90)


def _emit(w, ops, sc, T=None, hscale=1.0):
    T = T or (lambda p: p)
    for o in ops:
        k = o[0]
        if k == "pline":
            pts = [T(p) for p in o[2]]
            w.pline(o[1], pts, o[3])
            if len(o) > 4 and o[4]:
                hl, pattern, scale = o[4]
                if pattern == "SOLID":
                    _solid(w, hl, pts)
                else:
                    _hatch_poly(w, hl, pts, 3.175 * scale * hscale)
                if pattern == "_USER_X":
                    mirrored = [(-x, y) for x, y in pts]
                    sub = _W()
                    _hatch_poly(sub, hl, mirrored, 3.175 * scale * hscale)
                    for i in range(0, len(sub.lines), 2):  # толин тусгалыг буцааж x-ийг эсрэг болгоно
                        code, val = sub.lines[i], sub.lines[i + 1]
                        if code in ("10", "11"):
                            val = f"{-float(val):.4f}"
                        w.lines += [code, val]
        elif k == "line":
            w.line(o[1], T(o[2]), T(o[3]))
        elif k == "arc":
            w.arc(o[1], T(o[2]), o[3] * hscale, o[4], o[5])
        elif k == "circle":
            w.circle(o[1], T(o[2]), o[3] * hscale)
        elif k == "ellipse":
            c, mj, ra = o[2], o[3], o[4]
            L, ang = math.hypot(*mj), math.atan2(mj[1], mj[0])
            pts = []
            for i in range(24):
                t = 2 * math.pi * i / 24
                x, y = L * math.cos(t), L * ra * math.sin(t)
                pts.append(T((c[0] + x * math.cos(ang) - y * math.sin(ang), c[1] + x * math.sin(ang) + y * math.cos(ang))))
            w.pline(o[1], pts, True)
        elif k == "text":
            w.text(o[1], o[2], T(o[3]), o[4] * hscale, o[5] if len(o) > 5 else "c")
        elif k == "dim":
            _dim(w, o, sc)


def write(res, path):
    """jarvis_acadpro.build() -ийн үр дүнг DXF болгож бичнэ."""
    sc = res["sc"]
    w = _W()
    # HEADER
    w.g(0, "SECTION"), w.g(2, "HEADER")
    w.g(9, "$ACADVER"), w.g(1, "AC1009")
    w.g(9, "$LTSCALE"), w.g(40, 0.4 * sc)
    w.g(9, "$INSBASE"), w.g(10, 0.0), w.g(20, 0.0), w.g(30, 0.0)
    w.g(0, "ENDSEC")
    # TABLES
    w.g(0, "SECTION"), w.g(2, "TABLES")
    w.g(0, "TABLE"), w.g(2, "LTYPE"), w.g(70, 2)
    w.g(0, "LTYPE"), w.g(2, "CONTINUOUS"), w.g(70, 0), w.g(3, "Solid line"), w.g(72, 65), w.g(73, 0), w.g(40, 0.0)
    w.g(0, "LTYPE"), w.g(2, "CENTER"), w.g(70, 0), w.g(3, "Center ____ _ ____ _"), w.g(72, 65), w.g(73, 4)
    w.g(40, 50.8)
    for v in (31.75, -6.35, 6.35, -6.35):
        w.g(49, v)
    w.g(0, "ENDTAB")
    layers = dict(PR.LAYERS)
    layers["0"] = (7, 25, "Continuous", "")
    w.g(0, "TABLE"), w.g(2, "LAYER"), w.g(70, len(layers))
    for name, (color, _lw, lt, _d) in layers.items():
        w.g(0, "LAYER"), w.g(2, name), w.g(70, 0), w.g(62, color), w.g(6, "CENTER" if lt == "CENTER" else "CONTINUOUS")
    w.g(0, "ENDTAB")
    w.g(0, "TABLE"), w.g(2, "STYLE"), w.g(70, 1)
    w.g(0, "STYLE"), w.g(2, "JARVIS"), w.g(70, 0), w.g(40, 0.0), w.g(41, 1.0), w.g(50, 0.0), w.g(71, 0)
    w.g(42, 2.5), w.g(3, "arial.ttf"), w.g(4, "")
    w.g(0, "ENDTAB")
    w.g(0, "ENDSEC")
    # ENTITIES
    w.g(0, "SECTION"), w.g(2, "ENTITIES")
    _emit(w, res["model"], sc)
    vx, vy = (PR.VIEW[0] + PR.VIEW[2]) / 2, (PR.VIEW[1] + PR.VIEW[3]) / 2
    for sh in res["sheets"]:
        cx, cy = sh["center"]
        s = sh["sc"]
        T = (lambda p, cx=cx, cy=cy, s=s: ((p[0] - vx) * s + cx, (p[1] - vy) * s + cy))
        _emit(w, sh["paper"], s, T, hscale=s)
    w.g(0, "ENDSEC")
    w.g(0, "EOF")
    with open(path, "w", encoding="ascii", newline="\r\n") as f:
        f.write("\n".join(w.lines) + "\n")
    return path
