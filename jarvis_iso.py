"""JARVIS: фасадын металл хавтангийн 3D зангилаа: өнгөт давхаргын задаргаа ба шугаман изометр. Бүгд AutoCAD-ын ердийн шугам, өнгөт талбай (3D бие биш).

Хэсэг бүр нь жинхэнэ хэмжээтэй хайрцаг (jarvis_cladding-ийн S-ээс), ард нь нуугдсан талбай, шугамыг тооцож хасдаг тул ямар ч программд зөв харагдана.
Координат мм: x баруун тийш, y хананаас гадагш, z дээш. Зүүн урд дээрээс харна: хайрцгийн урд (y1), зүүн (x0), дээд (z1) нүүр харагдана.
Дараалал: add() дуудсан дарааллаар сүүлд нэмсэн нь өмнөхөө далдална, тиймээс хананаас гадагш дарааллаар нэмнэ.
"""
import math
import random

import jarvis_acadpro as PR
import jarvis_facade as F
import jarvis_metal as M

HEALTH = [("draw", "Фасадын техникийн зураг, 3D зангилаа", "14x10x6 fasadiin tehnikiin zurag garga", {"sheets": 14}),
          ("draw", "Фасадын техникийн зураг, бетон хана", "18x7 fasadiin tehnikiin zurag garga, beton hana", {"sheets": 7})]

EDGE, JOINT = "M-3D-EDGE", "M-3D-JOINT"
MATS = {  # материал: үндсэн өнгө
    "brick": (178, 74, 52), "wool": (214, 190, 120), "memb": (206, 224, 232), "zinc": (188, 194, 200), "pad": (60, 62, 66), "panel": (120, 134, 150),
    "trim": (84, 92, 102), "frame": (70, 74, 80), "glass": (170, 205, 225), "conc": (190, 190, 186), "disc": (240, 240, 236), "bolt": (120, 60, 50),
}
SHADE = {"f": 1.0, "s": 0.74, "t": 1.18}          # урд, зүүн, дээд нүүр


def _layer(mat, face):
    return f"M-3D-{mat.upper()}-{face.upper()}"


def _tone(c, k):
    return tuple(int(min(255, v * k if k <= 1 else v + (255 - v) * (k - 1) * 1.6)) for v in c)


def palette(S=None):
    """(давхаргууд, өнгө). Хавтангийн өнгө нь хэрэглэгчийн хэлсэн өнгө."""
    mats = dict(MATS)
    key = (S or {}).get("color")
    if key in F.COLORS:
        c = F.COLORS[key][1]
        c = c if isinstance(c, (tuple, list)) else tuple(int(str(c).lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        mats["panel"] = tuple(max(38, int(v)) for v in c)
    layers, colors = {EDGE: (7, 18, "Continuous", "3D зангилаа: ирмэг"), JOINT: (8, 35, "Continuous", "3D зангилаа: ханын бүтэц")}, {EDGE: (30, 30, 30), JOINT: (196, 186, 174) if S["wall"] == "brick" else (128, 128, 124)}
    for m, c in mats.items():
        for f, k in SHADE.items():
            layers[_layer(m, f)] = (8, 0, "Continuous", "3D зангилаа: өнгө")
            colors[_layer(m, f)] = _tone(c, k)
    return layers, colors


# ---------- Нуугдсан талбай, шугам ----------
def _ccw(p):
    return p if M._area(p) > 0 else p[::-1]


def _half(poly, a, b, keep):
    """Гүдгэр олон өнцөгтийн a→b шулууны зүүн (keep=1) эсвэл баруун (-1) талын хэсэг."""
    return M._clip_half(poly, lambda p: keep * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])))


def _minus(poly, cut):
    """Гүдгэр poly - гүдгэр cut (хоёул цагийн зүүний эсрэг) → гүдгэр хэсгүүд."""
    out, rest = [], poly
    for a, b in zip(cut, cut[1:] + cut[:1]):
        side = _half(rest, a, b, -1)
        if len(side) > 2 and abs(M._area(side)) > 1.0:
            out.append(side)
        rest = _half(rest, a, b, 1)
        if len(rest) < 3 or abs(M._area(rest)) < 1.0:
            return [poly]
    return out


def _seg_minus(a, b, cut):
    """Хэрчмээс гүдгэр cut-ийн ДОТОР орсон хэсгийг хасна."""
    t0, t1 = 0.0, 1.0
    for p, q in zip(cut, cut[1:] + cut[:1]):
        L = math.dist(p, q) or 1.0
        da, db = (((q[0] - p[0]) * (v[1] - p[1]) - (q[1] - p[1]) * (v[0] - p[0])) / L - 0.3 for v in (a, b))
        if da <= 0 and db <= 0:
            return [(a, b)]
        if da < 0:
            t0 = max(t0, da / (da - db))
        elif db < 0:
            t1 = min(t1, da / (da - db))
    if t1 - t0 <= 1e-6:
        return [(a, b)]

    def at(t):
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
    return [s for s in ((a, at(t0)), (at(t1), b)) if math.dist(*s) > 1.0]


def _hits(p, q):
    return p[0] < q[2] - 0.2 and p[2] > q[0] + 0.2 and p[1] < q[3] - 0.2 and p[3] > q[1] + 0.2


def _bb(p):
    return min(v[0] for v in p), min(v[1] for v in p), max(v[0] for v in p), max(v[1] for v in p)


class Scene:
    def __init__(self, turn=35.0, tilt=25.0):
        a, b = math.radians(turn), math.radians(tilt)
        self.m = (math.cos(a), math.sin(a), math.sin(a) * math.sin(b), math.cos(a) * math.sin(b), math.cos(b))
        self.faces = []                                   # (олон өнцөгт, давхарга, ирмэг зурах эсэх)
        self.marks = []                                   # (a, b, хэдэн нүүрний дараа)

    def at(self, x, y, z):
        cx, sx, ux, uy, uz = self.m
        return x * cx + y * sx, z * uz + x * ux - y * uy

    def face(self, mat, side, pts, edge=True):
        self.faces.append((_ccw([self.at(*p) for p in pts]), _layer(mat, side), edge))

    def box(self, mat, x0, x1, y0, y1, z0, z1, edge=True):
        if x1 - x0 < 0.1 or y1 - y0 < 0.1 or z1 - z0 < 0.1:
            return
        self.face(mat, "t", [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], edge)
        self.face(mat, "s", [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], edge)
        self.face(mat, "f", [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], edge)

    def disc(self, mat, x, y, z, r):
        self.face(mat, "f", [(x + r * math.cos(k * math.pi / 6), y, z + r * math.sin(k * math.pi / 6)) for k in range(12)])

    def stroke(self, a, b, layer=EDGE):
        """Гадаргуу дээрх зураас (бүтэц)."""
        self.marks.append((self.at(*a), self.at(*b), len(self.faces), layer))

    def draw(self, B, ox, oy, color=True):
        boxes = [_bb(f[0]) for f in self.faces]

        def out(p):
            return ox + p[0], oy + p[1]
        seen, lines = set(), []
        for i, (poly, layer, edge) in enumerate(self.faces):
            over = [self.faces[j][0] for j in range(i + 1, len(self.faces)) if _hits(boxes[i], boxes[j])]
            if color:
                parts = [poly]
                for c in over:
                    parts = [q for p in parts for q in (_minus(p, c) if _hits(_bb(p), _bb(c)) else [p])]
                    if not parts:
                        break
                for p in parts:
                    if abs(M._area(p)) > B.h(0.25) ** 2:
                        B.pl(layer, [out(q) for q in p], True, (layer, "SOLID", 1))
            if edge:
                lines += [(a, b, over, EDGE) for a, b in zip(poly, poly[1:] + poly[:1])]
        lines = [(a, b, [f[0] for f in self.faces[k:]], layer) for a, b, k, layer in self.marks] + lines
        for a, b, over, layer in lines:
            segs = [(a, b)]
            for c in over:
                segs = [s for g in segs for s in _seg_minus(g[0], g[1], c)]
            for p, q in segs:
                key = tuple(sorted(((round(p[0]), round(p[1])), (round(q[0]), round(q[1])))))
                if math.dist(p, q) > B.h(0.2) and key not in seen:
                    seen.add(key)
                    B.line(layer, out(p), out(q))


# ---------- Хийц ----------
def _wall(s, kind, x0, x1, z0, z1, wall, gap=None, plain=False):
    """Хана. kind: "brick" = тоосго 250x65, "conc" = бетон. Бүтэц нь зураас (талбай биш: AutoCAD хурдан зурна). gap: нүх (x0, z0, x1, z1). plain: бүтэцгүй."""
    s.box(kind, x0, x1, -wall, 0, z0, z1)
    if plain:
        return
    if kind == "conc":                             # дүүргэгчийн жижиг гурвалжин, цэгэн зураас
        rnd = random.Random(7)
        for i in range(int((x1 - x0) * (z1 - z0) / 24000)):
            x, z, a = rnd.uniform(x0 + 25, x1 - 25), rnd.uniform(z0 + 25, z1 - 25), rnd.uniform(0, 6.28)
            if gap and gap[0] - 25 < x < gap[2] + 25 and gap[1] - 25 < z < gap[3] + 25:
                continue
            size, n = (15, 3) if i % 3 == 0 else (5, 1)
            q = [(x + size * math.cos(a + k * 2.09), 0, z + size * math.sin(a + k * 2.09)) for k in range(4)]
            for k in range(n):
                s.stroke(q[k], q[k + 1], JOINT)
        return

    def line(a, b, z, c=None):
        """Урд нүүрний хэвтээ (c=None) эсвэл босоо заадас, нүхийг алгасна."""
        if c is not None:
            if not gap or not (gap[0] < a < gap[2] and gap[1] < (z + c) / 2 < gap[3]):
                s.stroke((a, 0, z), (a, 0, c), JOINT)
        elif gap and gap[1] < z < gap[3]:
            s.stroke((a, 0, z), (gap[0], 0, z), JOINT), s.stroke((gap[2], 0, z), (b, 0, z), JOINT)
        else:
            s.stroke((a, 0, z), (b, 0, z), JOINT)
    n, z = 0, z0
    while z < z1 - 1:
        top = min(z + 77, z1)
        if top < z1:
            line(x0, x1, top), s.stroke((x0, -wall, top), (x0, 0, top), JOINT)
        x = x0 + (131 if n % 2 else 262)
        while x < x1 - 1:
            line(x, x, z, top)
            x += 262
        y = -(131 if n % 2 == 0 else 262)
        while y > -wall + 5:
            s.stroke((x0, y, z), (x0, y, top), JOINT)
            y -= 262
        z, n = top, n + 1


def _bracket(s, x, z, r, part):
    """part 0: ханын тулгуур хэсэг, 1: рейк рүү гарсан иш."""
    if part == 0:
        s.box("pad", x - 2, x + 52, 0, 5, z - 44, z + 44)
        s.box("zinc", x, x + 50, 5, 9, z - 40, z + 40)
        s.box("bolt", x + 20, x + 36, 9, 17, z - 8, z + 8)
    s.box("zinc", x, x + 4, 9, r - 12, z - 32, z + 32)


def _rail(s, x, r, z0, z1):
    s.box("zinc", x - 2, x, r - 45, r - 3, z0, z1)
    s.box("zinc", x - 45, x + 45, r - 3, r, z0, z1)


def _wool(s, x0, x1, i, z0, z1):
    s.box("wool", x0, x1, 0, i, z0, z1)
    k = 0
    for a in range(int(x0) + 40, int(x1) - 60, 125):                 # хөвөнгийн ширхэглэг
        for b in range(int(z0) + 30, int(z1) - 30, 105):
            k += 1
            dx, dz = (k * 37) % 50, (k * 53) % 45
            s.stroke((a + dx, i, b + dz), (a + dx + 34, i, b + dz + (k * 29) % 25 - 12))


def _tray(s, S, x0, x1, z0, z1, mat="panel"):
    r = S["off"] - S["d"]
    s.box(mat, x0, x1, r, S["off"], z0, z1)


def wall_scene(S, turn=35.0, tilt=25.0, plain=False):
    """Ханын давхаргууд: тоосго, кронштейн, дулаалга, мембран, рейк, кассет. Хэсэг бүр зүүн талаасаа шаталж задарсан."""
    s, i, r = Scene(turn, tilt), S["ins"], S["off"] - S["d"]
    W, H, wall, half = 1900.0, 1300.0, 250.0, S["J"] / 2
    xs, zs = (330.0, 930.0, 1530.0), (260.0, 1060.0)
    _wall(s, S["wall"], 0, W, 0, H, wall, None, plain)
    for x in xs:
        for z in zs:
            _bracket(s, x, z, r, 0)
    pts = {}
    if i:
        _wool(s, 640, W, i, 0, 640), _wool(s, 640 + 130, W, i, 646, H - 60)
        s.box("memb", 1040, W, i, i + 2, 0, H - 160)
        for x, z in ((730, 330), (860, 900), (1180, 330), (1180, 900), (1390, 620)):
            s.disc("disc", x, i + (3 if x > 1040 else 1), z, 38), s.disc("pad", x, i + (4 if x > 1040 else 2), z, 9)
        for x in xs[1:]:
            for z in zs:
                s.box("zinc", x, x + 4, i + 2, r - 12, z - 32, z + 32)
    else:
        s.box("memb", 1040, W, 0, 2, 0, H - 160)
        for x in xs[1:]:
            for z in zs:
                _bracket(s, x, z, r, 1)
    for x in xs:
        _rail(s, x, r, 20, H - 20)
    hz = 480.0
    for a, b in ((1240, xs[2] - half), (xs[2] + half, W)):
        _tray(s, S, a, b, 0, hz - half)
    _tray(s, S, xs[2] + half, W, hz + half, 2 * hz - half)
    pts = {1: (1800, S["off"], 720), 2: (xs[0] - 20, r, 700), 3: (xs[0] + 4, r * 0.45, zs[1]), 4: (xs[0] + 28, 17, zs[0]), 5: (700, i, 560), 6: (1300, i + 2, 1080), 9: (120, 0, 1230), 17: (860, i + 2, 900), 18: (xs[0] + 40, 5, zs[1] - 42)}
    if not i:
        for k in (5, 17):
            pts.pop(k)
    return s, pts, {"xs": xs, "zs": zs, "r": r, "W": W, "H": H}


def corner_scene(S):
    """Гадна булан, цоколь: урд ба зүүн тал кассеттай, доод тууз нүхтэй."""
    s, i, r, off, j = Scene(), S["ins"], S["off"] - S["d"], S["off"], S["J"]
    W, H, D = 1000.0, 1000.0, 600.0
    s.box("conc", 0, W, -D, 0, -300, 0)
    _wall(s, S["wall"], 0, W, 0, H, D)
    q = -160.0                                       # хажуу талын рейкийн байр
    for z in (160.0, 900.0):
        _bracket(s, 130, z, r, 0), _bracket(s, 730, z, r, 0)
    if i:
        s.box("wool", -i, 0, -D, i, 0, H - 160), s.box("wool", 0, W, 0, i, 0, H - 160)
        for z in (160.0,):
            s.box("zinc", 730, 734, i, r - 12, z - 32, z + 32)
    for x in (130.0, 730.0):
        _rail(s, x, r, 20, H - 40)
    s.box("zinc", -r, -r + 3, q - 45, q + 45, 20, H - 40)
    s.box("zinc", -r, -r + 60, r - 3, r, 20, H - 40), s.box("zinc", -r, -r + 3, r - 60, r, 20, H - 40)       # булангийн өнцөг
    s.box("trim", -r, W, i, r, -3, 0)
    for z0, z1 in ((0, 480 - j / 2),):
        s.box("panel", -off, -r, -D, off - S["d"] - j, z0, z1)
        s.box("panel", -off, 640, r, off, z0, z1)
        s.box("panel", 640 + j, W, r, off, z0, z1)
    s.box("panel", -off, -r, -D, off - S["d"] - j, 480 + j / 2, 840)
    return s, {1: (300, off, 240), 2: (130, r, 700), 3: (132, r * 0.5, 910), 5: (430, i, 640), 9: (60, 0, 950), 19: (500, 0, -200)}


def window_scene(S):
    """Цонхны нүх: доод тавцан, баруун хажуу, дээд хавтан, хүрээ."""
    s, i, r, off, j = Scene(), S["ins"], S["off"] - S["d"], S["off"], S["J"]
    W, H, a, b, c, d = 1500.0, 1450.0, 420.0, 1120.0, 420.0, 1080.0
    _wall(s, S["wall"], 0, W, 0, H, 250, (a, c, b, d))
    s.face("glass", "f", [(a, -165, c), (b, -165, c), (b, -165, d), (a, -165, d)])                    # нүхний ард: шил
    for x0, x1, z0, z1 in ((a, a + 60, c, d), (b - 60, b, c, d), (a + 60, b - 60, d - 60, d), (a + 60, b - 60, c, c + 60)):
        s.box("frame", x0, x1, -165, -100, z0, z1)
    s.face("trim", "s", [(b, -100, c), (b, off, c), (b, off, d), (b, -100, d)])
    if i:
        s.box("wool", 250, W, 0, i, 0, c), s.box("wool", b, W, 0, i, c, d), s.box("wool", 420, W, 0, i, d, H - 100)
    for x, z0, z1 in ((b + 100, 20, H - 60), (a - 100, 20, c)):
        _rail(s, x, r, z0, z1)
    s.face("trim", "t", [(a, -100, c + 8), (b, -100, c + 8), (b, off + 30, c - 14), (a, off + 30, c - 14)])
    s.face("trim", "f", [(a, off + 30, c - 40), (b, off + 30, c - 40), (b, off + 30, c - 14), (a, off + 30, c - 14)])
    s.box("trim", a, b, i, off, d - 6, d)
    _tray(s, S, a, (a + b) / 2 - j / 2, 0, c - 45), _tray(s, S, (a + b) / 2 + j / 2, b - j / 2, 0, c - 45)
    _tray(s, S, b + j / 2, W, 0, c - j / 2), _tray(s, S, b + j / 2, W, c + j / 2, (c + d) / 2 - j / 2), _tray(s, S, b + j / 2, W, (c + d) / 2 + j / 2, d - j / 2)
    _tray(s, S, 760, b - j / 2, d + j / 2, H - 130), _tray(s, S, b + j / 2, W, d + j / 2, H - 130)
    return s, {1: (1330, off, 200), 2: (a - 100, r, 250), 5: (520, i, 1200), 9: (120, 0, 1150), 10: (a + 30, -100, 850), 11: (b, 20, 640), 12: (620, off * 0.5, c - 4)}


def top_scene(S):
    """Парапет: таг, рейкийн дээд төгсгөл."""
    s, i, r, off, j = Scene(), S["ins"], S["off"] - S["d"], S["off"], S["J"]
    W, H, wall = 1300.0, 900.0, 250.0
    _wall(s, S["wall"], 0, W, 0, H, wall)
    for x in (240.0, 840.0):
        _bracket(s, x, 600, r, 0), _bracket(s, x, 120, r, 0)
    if i:
        _wool(s, 470, W, i, 0, H)
        s.box("memb", 640, W, i, i + 2, 0, H)
        for z in (120.0, 600.0):
            s.box("zinc", 840, 844, i + 2, r - 12, z - 32, z + 32)
    for x in (240.0, 840.0):
        _rail(s, x, r, 0, H - 30)
    _tray(s, S, 760, 840 - j / 2, 0, 420 - j / 2), _tray(s, S, 840 + j / 2, W, 0, 420 - j / 2), _tray(s, S, 840 + j / 2, W, 420 + j / 2, H - 12)
    # таг: дотогшоо налуу, урд нүүр
    x0 = 620
    s.face("trim", "s", [(x0, -wall - 30, H + 20), (x0, off + 32, H + 42), (x0, off + 32, H + 38), (x0, -wall - 30, H + 16)])
    s.face("trim", "t", [(x0, -wall - 30, H + 20), (W, -wall - 30, H + 20), (W, off + 32, H + 42), (x0, off + 32, H + 42)])
    s.face("trim", "f", [(x0, off + 32, H - 38), (W, off + 32, H - 38), (W, off + 32, H + 42), (x0, off + 32, H + 42)])
    return s, {1: (1100, off, 640), 2: (240, r, 420), 3: (244, r * 0.5, 600), 5: (560, i, 300), 9: (80, 0, 800), 14: (960, 0, H + 32)}


# ---------- Хуудас ----------
def _calls(D, s, pts, bb, gap):
    """Дугаарыг зургийн хоёр талд, өндрийн дарааллаар, шугам огтлолцохгүй байрлуулна."""
    mid = (bb[0] + bb[2]) / 2
    groups = {-1: [], 1: []}
    for n, p in pts.items():
        q = s.at(*p)
        groups[-1 if q[0] < mid else 1].append((q[1], q[0], n))
    for way, got in groups.items():                 # нэг тал дүүрвэл голд ойрыг нөгөө рүү
        while len(got) > len(groups[-way]) + 2:
            m = min(got, key=lambda t: abs(t[1] - mid))
            got.remove(m), groups[-way].append(m)
    for way, got in groups.items():
        got.sort()
        x = bb[0] - gap if way < 0 else bb[2] + gap
        room, last = D.B.h(9), -1e9
        ys = []
        for y, _, _ in got:
            last = max(y, last + room)
            ys.append(last)
        over = max(0.0, (ys[-1] if ys else 0) - bb[3])
        for (y, xx, n), to in zip(got, ys):
            D.call(n, (xx, y), (x, to - over))


def _iso_dim(D, a, b, shift, text, way=1):
    """Изометр хэмжээс: a, b цэгээс shift вектороор гаргасан шугам, ташуу зураастай, бичиг хажууд нь."""
    p, q = (a[0] + shift[0], a[1] + shift[1]), (b[0] + shift[0], b[1] + shift[1])
    for u, v in ((a, p), (b, q)):
        D.line("A-ANNO-SYMB", u, (v[0] + shift[0] * 0.08, v[1] + shift[1] * 0.08))
    D.line("A-ANNO-SYMB", p, q)
    t = D.B.h(1.2)
    for v in (p, q):
        D.line("A-ANNO-SYMB", (v[0] - t, v[1] - t), (v[0] + t, v[1] + t))
    L = math.dist(p, q)
    nx, ny = (q[1] - p[1]) / L * way, -(q[0] - p[0]) / L * way
    D.note(text, ((p[0] + q[0]) / 2 + nx * D.B.h(4), (p[1] + q[1]) / 2 + ny * D.B.h(4)), 3.5)


def sheets(S, frames, x0, Det, legend):
    """[(нэр, Builder, масштаб)]: ханын задаргаа (өнгөт ба шугаман), бусад зангилаа."""
    out = []
    sc = 15
    B = PR.Builder(sc)
    s, pts, g = wall_scene(S)
    bb = _bb([p for f in s.faces for p in f[0]])
    D = Det(B, S, x0 - bb[0], -bb[1])
    s.draw(B, D.ox, D.oy)
    _calls(D, s, pts, bb, B.h(12))
    used = set(D.used)
    s2, _, g = wall_scene(S, 45.0, 35.264, True)
    b2 = _bb([p for f in s2.faces for p in f[0]])
    E = Det(B, S, x0 + bb[2] - bb[0] + B.h(48) - b2[0], -b2[1])
    s2.draw(B, E.ox, E.oy, False)
    (xa, xb, _), (za, zb), r = g["xs"], g["zs"], g["r"]
    p = s2.at(xa - 45, r, za)
    _iso_dim(E, p, s2.at(xa - 45, r, zb), (b2[0] - B.h(7) - p[0], 0), "A", -1)
    _iso_dim(E, s2.at(xa, r, 20), s2.at(xb, r, 20), (0, -B.h(12)), "B")
    c0, c1 = s2.at(g["W"], 0, g["H"]), s2.at(g["W"], S["off"], g["H"])
    _iso_dim(E, c0, c1, (0, B.h(9)), "C", -1)
    M._title(B, "Ханын давхаргын задаргаа", D.ox + (bb[0] + bb[2]) / 2, E.oy + s2.at(xa, r, 20)[1] - B.h(19), 3.5)
    M._title(B, "Каркасын байрлал, изометр", E.ox + (b2[0] + b2[2]) / 2, E.oy + s2.at(xa, r, 20)[1] - B.h(19), 3.5)
    y = E.oy + s2.at(xa, r, 20)[1] - B.h(33)
    PR._table(B, x0 - B.h(12), y, "Давхарга", [("№", 10), ("Материал", 104)], [(str(n), t) for n, t in legend.items() if n in used], row_mm=5.4)
    gaps_z = [b - a for rails, brk in frames.values() for u, p, q in rails for zz in [sorted(z for v, z in brk if v == u and p <= z <= q)] for a, b in zip(zz, zz[1:])]
    gaps_u = [b - a for rails, _ in frames.values() for us in [sorted({t[0] for t in rails})] for a, b in zip(us, us[1:]) if b - a > 150]
    PR._table(B, x0 + B.h(120), y, "Алхам", [("", 9), ("Хэмжээ", 62), ("Дээд тал", 20), ("Энэ зурагт", 24)], [
        ("A", "Кронштейн, босоогоор", "800", f"{max(gaps_z):.0f}" if gaps_z else "-"), ("B", "Рейк, хэвтээгээр", "600", f"{max(gaps_u):.0f}" if gaps_u else "-"), ("C", "Хананаас хавтангийн нүүр хүртэл", "", f"{S['off']:.0f}")], row_mm=5.4)
    out.append(("Ханын 3D задаргаа", B, sc))
    x0 += B.h(400) + 12000
    ops = [o for q in S["sides"] for o in S["ops"].get(q, [])]
    todo = ([("Гадна булан, цоколь", corner_scene)] if S["B"] else []) + ([("Цонхны нүх", window_scene)] if any(o["type"] == "window" for o in ops) else []) + (
        [("Парапет", top_scene)] if S["roof"] == "flat" else [])
    if todo:
        B, x, used = PR.Builder(sc), x0, set()
        for name, fn in todo:
            s, pts = fn(S)
            if not S["ins"]:
                pts.pop(5, None)
            bb = _bb([p for f in s.faces for p in f[0]])
            D = Det(B, S, x - bb[0], -bb[1])
            s.draw(B, D.ox, D.oy)
            _calls(D, s, pts, bb, B.h(8))
            used |= D.used
            M._title(B, name, D.ox + (bb[0] + bb[2]) / 2, D.oy + bb[1] - B.h(5), 3.5)
            x += bb[2] - bb[0] + B.h(26)
        PR._table(B, x0 - B.h(8), -B.h(20), "Материал", [("№", 10), ("Материал", 104)], [(str(n), t) for n, t in legend.items() if n in used], row_mm=6)
        out.append(("3D зангилаа", B, sc))
    return out
