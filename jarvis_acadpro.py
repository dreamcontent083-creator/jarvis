"""JARVIS: мэргэжлийн түвшний архитектурын план (AutoCAD-д зурах үйлдлүүд).

Бүх хэмжээ миллиметрээр. Тэмдэглэгээний хэмжээг (бичиг, хэмжээсийн зай, тэнхлэгийн дугуй) хуудасны мм-ээр
тодорхойлж, масштабаар (1:50, 1:100, 1:200) үржүүлнэ.

Үйлдлүүд (jarvis_acad.draw гүйцэтгэнэ):
  ("pline", layer, pts, closed[, hatch])  hatch = (layer, pattern, scale)
  ("line", layer, p1, p2)
  ("arc", layer, center, r, a0, a1)
  ("circle", layer, center, r)
  ("ellipse", layer, center, major_vec, ratio)
  ("text", layer, s, pt, h[, align])      align: "c" голлох, "l" зүүн
  ("dim", layer, p1, p2, textpos)
"""
import math
import re
from datetime import date

import jarvis_plan
import jarvis_window as WN
import jarvis_struct as ST

EXT_WALL = 380.0   # гадна тоосгон хана
INT_WALL = 120.0   # дотор хаалт хана
SANDWICH_EXT = 150.0   # метал рам: гадна сэндвич хавтан
SANDWICH_INT = 100.0   # дотор сэндвич/гипсэн хаалт
STEEL_COL = 200.0      # метал баганын хэмжээ (тэмдэглэгээ; бодит хэмжээг инженер тогтооно)
STEEL_SPAN = 6000.0    # баганын хамгийн их алхам


def is_steel(plan):
    return plan.get("structure") == "steel_sandwich"


def wall_t(plan):
    """(гадна, дотор) хананы зузаан, мм."""
    if is_steel(plan):
        return SANDWICH_EXT, SANDWICH_INT
    return (round(plan["wall"] * 1000.0), INT_WALL) if plan.get("tech") else (EXT_WALL, INT_WALL)      # tech: jarvis_buildtech-ийн хийц


def side_t(plan, side):
    """Тухайн талын ханын зузаан, мм: нэг өрөөний зурагт өөр өрөөтэй залгаа тал (plan["adj"]) нимгэн."""
    return wall_t(plan)[side in (plan.get("adj") or ())]


WIN_H = 1500       # цонхны өндөр (жагсаалтад)
DOOR_H = 2100      # хаалганы стандарт өндөр; хэрэглэгч өөрөөр хэлсэн бол plan["door_h"] (метр)


def door_h(plan):
    """Планы хаалганы өндөр, мм."""
    return int(round(float((plan or {}).get("door_h") or DOOR_H / 1000) * 1000))


OPENING_MN = {"window": "Цонх", "door": "Хаалга", "garage": "Гаражийн хаалга"}


def garage_h(plan):
    """Гаражийн хаалганы өндөр, мм."""
    return int(round(1000 * next((o.get("height") or jarvis_plan.GARAGE_H for lv in plan["levels"] for o in lv["openings"] if o["type"] == "garage"),
                                 jarvis_plan.GARAGE_H)))


def opening_h(plan, key):
    """key: (төрөл, өргөн мм) эсвэл type_key → өндөр, мм."""
    if len(key) > 2:
        return key[2]
    return WIN_H if key[0] == "window" else garage_h(plan) if key[0] == "garage" else door_h(plan)



LAYERS = {  # нэр: (өнгө, шугамын зузаан 1/100 мм, шугамын төрөл, тайлбар)
    "A-WALL-EXT": (7, 50, "Continuous", "Гадна хана"),
    "A-WALL-INT": (7, 35, "Continuous", "Дотор хана"),
    "A-WALL-HATCH": (8, 9, "Continuous", "Ханын штрих"),
    "A-GRID": (1, 18, "CENTER", "Тэнхлэг"),
    "A-GRID-IDEN": (1, 25, "Continuous", "Тэнхлэгийн дугаар"),
    "A-DOOR": (30, 25, "Continuous", "Хаалга"),
    "A-GLAZ": (4, 25, "Continuous", "Цонх"),
    "A-FURN": (8, 13, "Continuous", "Тавилга"),
    "A-FLOR-SANT": (8, 13, "Continuous", "Ариун цэврийн хэрэгсэл"),
    "A-FLOR-STRS": (7, 25, "Continuous", "Шат"),
    "A-ANNO-TEXT": (7, 25, "Continuous", "Өрөөний нэр, талбай"),
    "A-ANNO-DIMS": (3, 18, "Continuous", "Хэмжээс"),
    "A-ANNO-SYMB": (7, 25, "Continuous", "Түвшин, хойд зүг, тэмдэг"),
    "A-ANNO-TABL": (7, 25, "Continuous", "Хүснэгт"),
    "A-ANNO-TTLB": (7, 50, "Continuous", "Хүрээ, штамп"),
    "S-COLS": (7, 50, "Continuous", "Төмөр бетон багана"),
    "S-CONC-HATCH": (8, 9, "Continuous", "Бетоны штрих"),
    "S-REIN": (1, 35, "Continuous", "Арматур"),
}
AXIS_LETTERS = "АБВГДЕЖИКЛМНПРСТУФ"   # Ё, З, Й, О, Х, Ц, Ч, Ш... -г тэнхлэгт хэрэглэдэггүй
SCALES = (50, 100, 200)
VIEW = (25.0, 65.0, 410.0, 287.0)       # A3 хуудсан дээрх харах цонх (мм)
A3 = (420.0, 297.0)


def _fold(s):
    return s.lower().replace("ө", "о").replace("ү", "у").replace("ё", "е")


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _r(p):
    return (round(p[0], 1), round(p[1], 1))


class Builder:
    def __init__(self, sc):
        self.sc = sc
        self.ops = []
        self.boxes = []   # тавилгын хүрээ (бичиг давхцуулахгүйн тулд)
        self.doorz = []   # хаалганы нээгдэх талбай (шалгалтад)
        self.furn = []    # тавилгын хүрээ (шалгалтад)
        self.chains = []  # (тал, эгнээ, [цэгүүд]) хэмжээсийн гинж (шалгалтад)
        self.col_count = 0
        self.under = None  # (хүрээ, нэр) → налуу таазны доор багтахгүй эсэх
        self.items = []   # тавилга: (зурагчийн нэр, хүрээ, урт, гүн), ханын дэлгээст
        self.winz = []    # цонхны өмнөх зай
        self.exits = []   # гадна хаалганы дотор талын зай
        self.keep = []    # тавилга тавихгүй зай: багана, гарцын өмнөх зай
        self.sides = {}   # тавилгын хүрээ → аль хананд наасан (3D рендерт)
        self.things = []  # items-д ордоггүй тавилга: сандал, ажлын ширээ ... (3D рендерт)

    def h(self, mm):
        """Хуудасны мм → загварын мм."""
        return mm * self.sc

    def pl(self, layer, pts, closed=True, hatch=None):
        op = ("pline", layer, [_r(p) for p in pts], closed)
        self.ops.append(op + (hatch,) if hatch else op)

    def line(self, layer, a, b):
        if layer == "A-GRID":  # штрих-цэгэн шугам: хуудсан дээр ~12 мм зураастай
            self.ops.append(("line", layer, _r(a), _r(b), round(0.4 * self.sc, 2)))
        else:
            self.ops.append(("line", layer, _r(a), _r(b)))

    def arc(self, layer, c, r, a0, a1):
        self.ops.append(("arc", layer, _r(c), round(r, 1), a0, a1))

    def circle(self, layer, c, r):
        self.ops.append(("circle", layer, _r(c), round(r, 1)))

    def ellipse(self, layer, c, major, ratio):
        self.ops.append(("ellipse", layer, _r(c), _r(major), ratio))

    def text(self, layer, s, p, hmm, align="c"):
        self.ops.append(("text", layer, s, _r(p), round(self.h(hmm), 1), align))

    def tag(self, s, p, hmm, alts=(), avoid=()):
        """Хаалга/цонхны тэмдэг. Бусад бичиг, тавилгатай давхцвал өөр байрлал (alts) туршина; бүгд давхцвал
        тэмдгийг орхино (хүснэгтэд тоо нь байгаа). Тавьсан эсэх."""
        w, h = self.h(len(s) * hmm * 0.65), self.h(hmm * 1.3)
        for q in (p,) + tuple(alts):
            box = (q[0] - w / 2, q[1] - h / 2, q[0] + w / 2, q[1] + h / 2)
            if not any(_overlap(box, b) for b in list(self.boxes) + list(avoid)):
                self.text("A-ANNO-TEXT", s, q, hmm)
                self.boxes.append(box)
                return True
        return False

    def dim(self, a, b, tp, txt=None):
        """txt: бичгийн төв (богино хэсэгт гадна талд гаргасан үед)."""
        op = ("dim", "A-ANNO-DIMS", _r(a), _r(b), _r(tp), float(self.sc))
        self.ops.append(op + (_r(txt),) if txt else op)


# ---------- Тавилгын сан (дотоод координат: ханын дагуу u ∈ [0,L], ханаас v ∈ [0,D]) ----------
def _bed(L, D):
    out = [("pl", _rect(0, 0, L, D))]
    pw = (L - 150) / 2 if L > 1200 else L - 100
    out.append(("pl", _rect(50, 60, 50 + pw, 480)))
    if L > 1200:
        out.append(("pl", _rect(L - 50 - pw, 60, L - 50, 480)))
    out.append(("line", (0, 650), (L, 650)))
    out.append(("line", (0, 650), (L * 0.3, 900)))
    return out


def _wardrobe(L, D):
    return [("pl", _rect(0, 0, L, D)), ("line", (0, 0), (L, D)), ("line", (0, D - 40), (L, D - 40))]


def _sofa_set(L, D):
    q = D - 1000                     # буйдангийн гүн: 1900 багцад 900, дэлгүүрийн буйдан өөрийнхөөрөө
    out = [("pl", _rect(0, 0, L, q)), ("pl", _rect(0, 0, L, 220)), ("pl", _rect(0, 220, 220, q)),
           ("pl", _rect(L - 220, 220, L, q))]
    n = 3
    for k in range(1, n):
        x = 220 + (L - 440) * k / n
        out.append(("line", (x, 220), (x, q)))
    out.append(("pl", _rect(L / 2 - 600, q + 400, L / 2 + 600, D)))
    return out


def _tv(L, D):
    return [("pl", _rect(0, 0, L, D)), ("pl", _rect(L / 2 - 550, 120, L / 2 + 550, 180))]


def _kitchen(L, D):
    out = [("pl", _rect(0, 0, L, D))]
    sx = L * 0.3
    out.append(("pl", _rect(sx - 380, 80, sx + 380, 520)))
    out.append(("circle", (sx, 300), 40))
    if L >= 1800:
        cx = L * 0.72
        out.append(("pl", _rect(cx - 290, 10, cx + 290, 590)))
        for dx, dy in ((-130, 160), (130, 160), (-130, 430), (130, 430)):
            out.append(("circle", (cx + dx, dy), 90))
    return out


def _fridge(L, D):
    return [("pl", _rect(0, 0, L, D)), ("line", (0, 0), (L, D)), ("line", (L, 0), (0, D))]


def _toilet(L, D):
    return [("pl", _rect(L / 2 - 200, 0, L / 2 + 200, 180)), ("ellipse", (L / 2, 180 + 250), (0, 250), 0.72)]


def _basin(L, D):
    return [("pl", _rect(0, 0, L, D)), ("ellipse", (L / 2, D / 2 + 20), (L * 0.36, 0), 0.65)]


def _bath(L, D):
    return [("pl", _rect(0, 0, L, D)), ("pl", _rect(70, 70, L - 70, D - 70)), ("circle", (L - 220, D / 2), 35)]


def _shower(L, D):
    return [("pl", _rect(0, 0, L, D)), ("line", (0, 0), (L, D)), ("line", (L, 0), (0, D)), ("circle", (L / 2, D / 2), 40)]


def _desk(L, D):
    return [("pl", _rect(0, 0, L, D)), ("pl", _rect(L / 2 - 250, D + 100, L / 2 + 250, D + 600))]


def _car(L, D):
    return [("pl", _rect(0, 0, L, D)), ("pl", _rect(300, 1300, L - 300, 2500)), ("pl", _rect(300, 3300, L - 300, 3900))]


def _dining(L, D):
    out = [("pl", _rect(450, 550, L - 450, D - 550))]
    tw = L - 900
    for k in range(3):
        cx = 450 + tw * (k + 0.5) / 3
        out.append(("pl", _rect(cx - 220, 50, cx + 220, 500)))
        out.append(("pl", _rect(cx - 220, D - 500, cx + 220, D - 50)))
    return out


# (түлхүүр үгс, [(зүйл, урт, гүн, давхарга, хана руу наах эсэх)])
FURNITURE = [
    (("унтлаг", "untlag", "мастер"), [(_bed, 1600, 2000, "A-FURN", True), (_wardrobe, 1500, 600, "A-FURN", True)]),
    (("хүүхд", "huuhd"), [(_bed, 900, 2000, "A-FURN", True), (_desk, 1200, 600, "A-FURN", True),
                          (_wardrobe, 1000, 600, "A-FURN", True)]),
    (("зочн", "zochn", "амрал", "гэр бүл"), [(_sofa_set, 2200, 1900, "A-FURN", True), (_tv, 1800, 450, "A-FURN", True)]),
    (("гал тогоо", "gal togoo", "тогоо"), [(_kitchen, 2400, 600, "A-FURN", True), (_fridge, 700, 700, "A-FURN", True)]),
    (("хоолн", "hooln"), [(_dining, 2400, 1900, "A-FURN", False)]),
    (("угаалг", "ugaalg", "ариун цэвр", "бие засах", "санузел", "ванн"),
     [(_toilet, 450, 700, "A-FLOR-SANT", True), (_basin, 600, 450, "A-FLOR-SANT", True),
      (_bath, 1700, 750, "A-FLOR-SANT", True)]),
    (("ажлын", "ajlin", "оффис", "кабинет"), [(_desk, 1400, 700, "A-FURN", True), (_wardrobe, 1200, 450, "A-FURN", True)]),
    (("гараж", "garaj"), [(_car, 1900, 4600, "A-FURN", True)]),
]
SMALL_BATH = (_shower, 900, 900, "A-FLOR-SANT", True)


def _furniture_for(name, beds=0, home=False):
    """home: айлын байшин, орон сууц (ариун цэврийн өрөөнд нэг суултуур; ажилчдын байранд эгнээ суултуур)."""
    n = _fold(name)
    if beds:  # ажилчдын байр: ганц ор x тоо + хувцасны шүүгээ
        return [(_bed, 900, 2000, "A-FURN", True)] * beds + [(_wardrobe, 900, 600, "A-FURN", True)]
    if any(k in n for k in ("шуршуур", "shurshuur", "душ", "dush")):
        return [(_shower, 900, 900, "A-FLOR-SANT", True)] * (1 if home else 3) + [(_basin, 600, 450, "A-FLOR-SANT", True)]
    if any(k in n for k in ("ариун цэвр", "бие засах", "жорлон", "jorlon", "wc")):
        return [(_toilet, 450, 700, "A-FLOR-SANT", True)] * (1 if home else 3) + [(_basin, 600, 450, "A-FLOR-SANT", True)]
    if any(k in n for k in ("хурл", "hurl", "уулзал")):
        return [(_dining, 2400, 1900, "A-FURN", False)]
    for keys, items in FURNITURE:
        if any(_fold(k) in n for k in keys):
            return items[-1:] + items[:-1] if home and items[-1][0] is _bath else items      # айлд ванныг түрүүлж буланд
    return []


def _overlap(a, b, pad=0):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def _place_items(B, room_rect, items, blocked):
    """Тавилгыг хананы дагуу, хаалганы нээгдэх талбайд давхцуулахгүй байрлуулна."""
    x0, y0, x1, y1 = room_rect
    rw, rd = x1 - x0, y1 - y0
    placed = []
    for idx, (fn, L, D, layer, wall) in enumerate(items):
        if fn is _bath and min(rw, rd) < 1700 + 450:
            fn, L, D, layer, wall = SMALL_BATH
        done = False
        sides = ("back", "left", "right", "front") if idx == 0 else ("left", "right", "back", "front")
        if not wall:
            sides = ("center",)
        for side in sides:
            along = rw if side in ("back", "front") else rd
            if side == "center":
                along = rw
            if L > along - 100 or D > (rd if side in ("back", "front", "center") else rw) - 200:
                continue
            for frac in (0.0, 1.0, 0.5) if items[0][0] is _bath else (0.5, 0.0, 1.0, 0.25, 0.75):
                s = 50 + (along - 100 - L) * frac
                if side == "back":
                    T = lambda u, v, s=s: (x0 + s + L - u, y1 - v)
                elif side == "front":
                    T = lambda u, v, s=s: (x0 + s + u, y0 + v)
                elif side == "left":
                    T = lambda u, v, s=s: (x0 + v, y0 + s + u)
                elif side == "right":
                    T = lambda u, v, s=s: (x1 - v, y1 - s - u)
                else:
                    cx, cy = x0 + rw / 2 - L / 2, y0 + rd / 2 - D / 2
                    if frac != 0.5:
                        continue
                    T = lambda u, v, cx=cx, cy=cy: (cx + u, cy + v)
                corners = [T(0, 0), T(L, 0), T(L, D), T(0, D)]
                box = (min(p[0] for p in corners), min(p[1] for p in corners),
                       max(p[0] for p in corners), max(p[1] for p in corners))
                if any(_overlap(box, b, 50) for b in blocked + placed) or B.under and B.under(box, fn.__name__):
                    continue
                for prim in fn(L, D):
                    if prim[0] == "pl":
                        B.pl(layer, [T(*p) for p in prim[1]])
                    elif prim[0] == "line":
                        B.line(layer, T(*prim[1]), T(*prim[2]))
                    elif prim[0] == "circle":
                        B.circle(layer, T(*prim[1]), prim[2])
                    elif prim[0] == "ellipse":
                        c = T(*prim[1])
                        o = T(0, 0)
                        m = T(*prim[2])
                        B.ellipse(layer, c, (m[0] - o[0], m[1] - o[1]), prim[3])
                placed.append(box)
                B.items.append((fn.__name__, box, L, D))
                B.sides[box] = side
                done = True
                break
            if done:
                break
    B.boxes += placed
    B.furn += placed
    return placed


def _stair_doors(plan, room, ox=0.0, oy=0.0, li=0):
    """Шатны хаалганы төвүүд (загварын мм). Шат бүх давхарт нэг биет тул 1-р давхрын хаалгаар чиглэнэ."""
    out, lv = [], plan["levels"][li]
    idx = next((k for k, r in enumerate(lv["rooms"]) if jarvis_plan.is_stair(r["name"]) and
                abs(r["x"] - room["x"]) + abs(r["y"] - room["y"]) < 0.1), None)
    for i, j, (o, c, a, b) in jarvis_plan.door_links(lv, plan["w"], plan["d"]):
        if idx in (i, j):
            m = (a + b) / 2
            out.append((ox + (m if o == "h" else c) * 1000, oy + (c if o == "h" else m) * 1000))
    return out


def _stairs(B, rect, storey, doors=(), num=None):
    """Шат. Хангалттай өргөн өрөөнд хоёр марштай: хаалганы үзүүрээс өгсөж, нөгөө үзүүрийн талбайд эргэнэ, өрөөний дугаар
    тэр талбай дээр. Дугаарыг тавьсан бол True."""
    x0, y0, x1, y1 = rect
    along_y = y1 - y0 >= x1 - x0
    L, S = (y1 - y0, x1 - x0) if along_y else (x1 - x0, y1 - y0)
    risers = max(4, int(math.ceil(storey / 170.0)))
    treads = int(math.ceil(risers / 2)) - 1
    r, land = B.h(4.3), max(900.0, B.h(8.8))
    run = min(280.0, max(250.0, (L - land - 900.0) / treads))        # богино өрөөнд гишгэх 250 мм хүртэл
    if S < 1900 or L - treads * run - land < 200 or not num:
        _stair_run(B, rect, storey)
        return False
    # u: хаалганы үзүүрээс эхэлсэн урт, v: хөндлөн
    near = [(p[1] - y0) if along_y else (p[0] - x0) for p in doors]
    across = [(p[0] - x0) if along_y else (p[1] - y0) for p in doors]
    flip = bool(near) and sum(near) / len(near) > L / 2
    mirror = bool(across) and sum(across) / len(across) > S / 2      # эхний марш хаалганы талд
    land = min(max(land, L - treads * run - 1100.0), 1300.0)     # хаалганы талд ~1.1 м зай, илүү гарвал эргэх талбай
    start = L - land - treads * run

    def P(u, v):
        u, v = L - u if flip else u, S - v if mirror else v
        return (x0 + v, y0 + u) if along_y else (x0 + u, y0 + v)
    lay, gap = "A-FLOR-STRS", 50.0
    for k in range(treads + 1):
        u = start + k * run
        B.line(lay, P(u, 0), P(u, S / 2 - gap))
        B.line(lay, P(u, S / 2 + gap), P(u, S))
    B.pl(lay, [P(start, S / 2 - gap), P(start + treads * run, S / 2 - gap), P(start + treads * run, S / 2 + gap), P(start, S / 2 + gap)])
    turn = start + treads * run + 150            # өгсөх зүг: нэг маршаар өгсөж, талбайд эргээд нөгөөгөөр
    B.pl(lay, [P(start - 100, S / 4), P(turn, S / 4), P(turn, S / 2 - r - 60)], closed=False)      # дугаарын дугуйгаар тасарна
    B.pl(lay, [P(turn, S / 2 + r + 60), P(turn, S * 3 / 4), P(start, S * 3 / 4)], closed=False)
    B.pl(lay, [P(start + 250, S * 3 / 4 - 90), P(start, S * 3 / 4), P(start + 250, S * 3 / 4 + 90)], closed=False)
    cx, cy = P(L - land / 2, S / 2)
    a, b = P(start - 100, 0), P(L, S)
    B.boxes.append((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))
    B.circle("A-ANNO-TEXT", (cx, cy), r)
    B.text("A-ANNO-TEXT", num, (cx, cy), 2.5)
    return True


def _stair_run(B, rect, storey):
    x0, y0, x1, y1 = rect
    rw, rd = x1 - x0, y1 - y0
    vertical = rd >= rw
    run = 280.0
    n = max(3, int(round(storey / 170.0)))
    L = rd if vertical else rw
    steps = min(n, int((L - 1000) / run))
    if steps < 2:
        return
    B.pl("A-FLOR-STRS", _rect(x0 + 50, y0 + 50, x1 - 50, y1 - 50))
    for k in range(steps + 1):
        if vertical:
            y = y0 + 300 + k * run
            B.line("A-FLOR-STRS", (x0 + 50, y), (x1 - 50, y))
        else:
            x = x0 + 300 + k * run
            B.line("A-FLOR-STRS", (x, y0 + 50), (x, y1 - 50))
    if vertical:
        cx = (x0 + x1) / 2
        a, b = (cx, y0 + 300), (cx, y0 + 300 + steps * run)
        B.line("A-FLOR-STRS", a, b)
        B.pl("A-FLOR-STRS", [(cx - 100, b[1] - 250), b, (cx + 100, b[1] - 250)], closed=False)
        B.boxes.append((x0, y0, x1, y0 + 300 + steps * run))
    else:
        cy = (y0 + y1) / 2
        a, b = (x0 + 300, cy), (x0 + 300 + steps * run, cy)
        B.line("A-FLOR-STRS", a, b)
        B.pl("A-FLOR-STRS", [(b[0] - 250, cy - 100), b, (b[0] - 250, cy + 100)], closed=False)
        B.boxes.append((x0, y0, x0 + 300 + steps * run, y1))


# ---------- Төрлүүд (хаалга, цонх) ----------
def type_key(plan, li, o):
    """Нэг нүхний төрөл: (төрөл, өргөн), загвар сонгосон цонхонд (…, өндөр, тавцан, хэлбэр, рам) нэмэгдэнэ."""
    s, w = WN.at(plan, li, o), int(round(o["width"] * 1000))
    return ("window", w, int(round(s["top"] - s["sill"])), int(s["sill"]), s["key"], s["mat"], s["color"]) if s else (o["type"], w)


def opening_types(plan):
    """Бүх давхрын цонх, хаалгыг өргөнөөр нь бүлэглэж тэмдэг өгнө: {('window', 1500): 'Ц-1', ...}"""
    wins, doors, gates = set(), set(), set()
    under = jarvis_plan.jarvis_form.basement(plan)
    for li, lv in enumerate(plan["levels"] + (under["levels"] if under else [])):
        for o in lv["openings"]:
            if o["type"] == "garage":
                gates.add(int(round(o["width"] * 1000)))
                continue
            if o["type"] == "window":
                wins.add(type_key(plan, li, o))
            else:
                doors.add(int(round(o["width"] * 1000)))
        _, gaps = jarvis_plan.interior_walls(lv, plan["w"], plan["d"])
        for g in gaps:
            doors.add(int(round((g[3] - g[2]) * 1000)))
    types = {}
    for k, w in enumerate(sorted(wins, reverse=True)):
        types[w] = f"Ц-{k + 1}"
    for k, w in enumerate(sorted(doors, reverse=True)):
        types[("door", w)] = f"Д-{k + 1}"
    for k, w in enumerate(sorted(gates, reverse=True)):
        types[("garage", w)] = f"ГХ-{k + 1}"
    return types


def net_rect(r, plan):
    """Өрөөний цэвэр (хана хассан) тэгш өнцөгт, мм."""
    W, D = plan["w"] * 1000, plan["d"] * 1000
    x0, y0 = r["x"] * 1000, r["y"] * 1000
    x1, y1 = x0 + r["w"] * 1000, y0 + r["d"] * 1000
    e = 30
    T, TI = wall_t(plan)

    def cut(v, edge_lo, edge_hi, lo_side):
        if lo_side:
            return v + (T if v < e else TI / 2)
        return v - (T if v > edge_hi - e else TI / 2)
    edge = r.get("edge") or {}      # хашаа руу харсан гадна хана (None), айл хоорондын хана (м)
    own = {k: T if v is None else v * 1000 for k, v in edge.items()}
    return (x0 + own["left"] if "left" in own else cut(x0, 0, W, True), y0 + own["front"] if "front" in own else cut(y0, 0, D, True),
            x1 - own["right"] if "right" in own else cut(x1, 0, W, False), y1 - own["back"] if "back" in own else cut(y1, 0, D, False))


# ---------- Нэг давхар ----------
def shared_axes(plan):
    """Бүх давхарт нийтлэг тэнхлэг: гадна хана + бүх давхарт байгаа урт (≥40%) дотор хана. 1.5 м-ээс ойрыг нэгтгэнэ."""
    W, D, T = plan["w"] * 1000, plan["d"] * 1000, wall_t(plan)[0]
    if is_steel(plan):
        # Метал рам: багана тэнцүү алхамтай (≤6 м), хөндлөн чиглэлд зөвхөн гадна (портал рам)
        c = T + STEEL_COL / 2
        n = max(1, int(math.ceil((W - 2 * c) / STEEL_SPAN - 1e-6)))
        xs = [round(c + (W - 2 * c) * k / n, 1) for k in range(n + 1)]
        m = max(1, int(math.ceil((D - 2 * c) / 12000 - 1e-6)))
        ys = [round(c + (D - 2 * c) * k / m, 1) for k in range(m + 1)]
        return xs, ys
    per = []
    for lv in plan["levels"]:
        walls, _ = jarvis_plan.interior_walls(lv, plan["w"], plan["d"])
        per.append(walls)

    def common(orient, span):
        sets = []
        for walls in per:
            sets.append({round(c * 1000) for o, c, a, b in walls if o == orient and (b - a) * 1000 >= span * 0.4})
        base = sets[0]
        return [v for v in base if all(any(abs(v - u) < 60 for u in st) for st in sets[1:])]
    xs = _axes([T / 2, W - T / 2] + common("v", D), 1500)
    ys = _axes([T / 2, D - T / 2] + common("h", W), 1500)
    return xs, ys


PUBLIC = ("office", "cafe", "restaurant", "bar", "lounge", "boutique", "petshop", "cosmetics", "salon", "beauty", "massage", "spa")     # олон хүнтэй байр: jarvis_interior-ийн иж бүрдэлтэй төрлүүд


def _swing_order(plan, lv, o, c, mid):
    """Хаалга аль тал руу нээгдэхийг эхэлж туршихыг хэлнэ (+1/-1). Оффист өрөө рүүгээ, коридороос өргөн тал руу."""
    def room(sgn):
        x, y = (mid, c + sgn * 0.2) if o == "h" else (c + sgn * 0.2, mid)
        return next((r for r in lv["rooms"] if r["x"] <= x <= r["x"] + r["w"] and r["y"] <= y <= r["y"] + r["d"]), None)
    if plan.get("purpose") not in PUBLIC:       # айл: шатны гишгүүр рүү хаалга нээхгүй
        for sgn in (1, -1):
            r = room(sgn)
            if r and jarvis_plan.is_stair(r["name"]):
                return (-sgn,)
    def weight(r):
        if r is None:
            return 0
        return (1000 if not jarvis_plan.is_circulation(r["name"]) else 0) + r["w"] * r["d"]
    return (1, -1) if weight(room(1)) >= weight(room(-1)) else (-1, 1)


def floor_ops(plan, li, sc, types, ox=0.0, oy=0.0, title=None, cols=None, grid=None, tables_below=False,
              furnish=True, furniture_fn=None, overlay=None, tables=True):
    """furnish: тавилга тавих эсэх; furniture_fn(B, rect, room, door_zones) True буцаавал өөрийн тавилгыг тавьсан;
    overlay(B, P, rects): тухайн хуудасны нэмэлт зураг (тааз, шал, залгуур); tables: хүснэгтүүдийг зурах эсэх."""
    B = Builder(sc)
    lv = plan["levels"][li]
    B.plan, B.plan_lv = plan, lv
    W, D = plan["w"] * 1000, plan["d"] * 1000
    T, TI = wall_t(plan)
    hatch_ext = ("A-WALL-HATCH", "ANSI31", (0.3 if is_steel(plan) else 0.45) * sc)  # хуудсан дээр ~1.4 мм алхам
    hatch_int = ("A-WALL-HATCH", "ANSI31", 0.3 * sc)

    def P(x, y):
        return (ox + x, oy + y)
    door_zones = []
    deck = {s: max([q["depth"] * 1000 for q in plan.get("decks") or [] if q["li"] == li and q["side"] == s] or [0.0]) for s in ("front", "back", "left", "right")}      # хэмжээсийг гадагш нь шилжүүлнэ
    side_geo = {"front": ((0, 0), (1, 0), W, (0, 1)), "back": ((0, D), (1, 0), W, (0, -1)),
                "left": ((0, 0), (0, 1), D, (1, 0)), "right": ((W, 0), (0, 1), D, (-1, 0))}
    open_pts = {s: [] for s in side_geo}
    # Гадна хана: булангуудаар тасралтгүй, нүх хоорондын хэсэг бүр нэг контур
    adj = plan.get("adj") or ()
    for pts in form_pieces(plan, T, lv["openings"]) if plan.get("yards") else exterior_pieces(W, D, T, lv["openings"], adj):
        B.pl("A-WALL-EXT", [P(*p) for p in pts], hatch=hatch_ext)
    for side in adj:                    # өөр өрөөтэй залгаа хана: хоёр гадна ханын хооронд нимгэн хамар хана
        flat, t = side in ("front", "back"), side_t(plan, side)
        ends = [0 if flat and s in adj else side_t(plan, s) for s in (("left", "right") if flat else ("front", "back"))]
        for a, b in jarvis_plan._subtract(ends[0], (W if flat else D) - ends[1], [(o["pos"] * 1000, (o["pos"] + o["width"]) * 1000) for o in lv["openings"] if o["side"] == side]):
            q = {"front": (a, 0, b, t), "back": (a, D - t, b, D), "left": (0, a, t, b), "right": (W - t, a, W, b)}[side]
            B.pl("A-WALL-INT", [P(*p) for p in _rect(*q)], hatch=hatch_int)
    for side, ((sx, sy), (dx, dy), length, (nx, ny)) in side_geo.items():
        for o in lv["openings"]:
            if o["side"] != side:
                continue
            a, b = o["pos"] * 1000, (o["pos"] + o["width"]) * 1000
            open_pts[side] += [a, b]
            T = side_t(plan, side)
            k = jarvis_plan.jarvis_form.wall_at(plan, side, (a + b) / 2000) * 1000        # Г, П хэлбэрийн хашаан доторх хана
            sx, sy = side_geo[side][0][0] + nx * k, side_geo[side][0][1] + ny * k
            p0, p1 = (sx + dx * a, sy + dy * a), (sx + dx * b, sy + dy * b)
            mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            tag = types.get(type_key(plan, li, o), "")
            if o["type"] == "window":
                for k in (0.0, 0.42, 0.58, 1.0):
                    B.line("A-GLAZ", P(p0[0] + nx * T * k, p0[1] + ny * T * k), P(p1[0] + nx * T * k, p1[1] + ny * T * k))
                # гадна тагт (подоконник) шугам
                B.line("A-GLAZ", P(p0[0] - nx * 60 - dx * 60, p0[1] - ny * 60 - dy * 60),
                       P(p1[0] - nx * 60 + dx * 60, p1[1] - ny * 60 + dy * 60))
                B.tag(tag, P(mid[0] - nx * B.h(3.5), mid[1] - ny * B.h(3.5)), 2.5)
                q0, q1 = P(p0[0] + nx * (T + 700), p0[1] + ny * (T + 700)), P(*p1)
                door_zones.append((min(q0[0], q1[0]), min(q0[1], q1[1]), max(q0[0], q1[0]), max(q0[1], q1[1])))
                B.winz.append(door_zones[-1])
            elif o["type"] == "garage":      # дээш өргөгдөх хаалга: хавтан ба нээгдсэн байрлал (тасархай)
                for k in (0.35, 0.6):
                    B.line("A-DOOR", P(p0[0] + nx * T * k, p0[1] + ny * T * k), P(p1[0] + nx * T * k, p1[1] + ny * T * k))
                up = 2000.0
                for u0, v0, u1, v1 in ((0, T, 0, up), (1, T, 1, up), (0, up, 1, up)):
                    q0, q1 = [(p0[0] + (p1[0] - p0[0]) * u + nx * v, p0[1] + (p1[1] - p0[1]) * u + ny * v) for u, v in ((u0, v0), (u1, v1))]
                    m = max(1, int(math.dist(q0, q1) // 300))
                    for i in range(m):
                        f0, f1 = i / m, (i + 0.55) / m
                        B.line("A-DOOR", *[P(q0[0] + (q1[0] - q0[0]) * f, q0[1] + (q1[1] - q0[1]) * f) for f in (f0, f1)])
                q0, q1 = P(p0[0], p0[1]), P(p1[0] + nx * (T + 300), p1[1] + ny * (T + 300))
                door_zones.append((min(q0[0], q1[0]), min(q0[1], q1[1]), max(q0[0], q1[0]), max(q0[1], q1[1])))
                B.tag(tag, P(mid[0] - nx * B.h(3.5), mid[1] - ny * B.h(3.5)), 2.5)
            elif plan.get("purpose") in PUBLIC:  # олон хүнтэй байр: гадна хаалга гарах зүгт (гадагш) нээгдэнэ
                door_zones.append(_door(B, P(p0[0] + nx * T, p0[1] + ny * T), (dx, dy), (-nx, -ny), b - a, T))
                q0, q1 = P(p0[0] + nx * T, p0[1] + ny * T), P(p1[0] + nx * (T + 1200), p1[1] + ny * (T + 1200))
                B.keep.append((min(q0[0], q1[0]), min(q0[1], q1[1]), max(q0[0], q1[0]), max(q0[1], q1[1])))
                B.exits.append(B.keep[-1])
                B.tag(tag, P(mid[0] + nx * (T + B.h(3)), mid[1] + ny * (T + B.h(3))), 2.5)
            else:
                z = _door(B, P(*p0), (dx, dy), (nx, ny), b - a, T)
                door_zones.append(z)
                B.tag(tag, P(mid[0] - nx * B.h(3.5), mid[1] - ny * B.h(3.5)), 2.5)
    T = wall_t(plan)[0]
    for q in plan.get("decks") or []:       # террас (хучлагын тулгууртай), тагт (хашлагатай)
        if q["li"] != li:
            continue
        a, b, e = q["pos"] * 1000, (q["pos"] + q["width"]) * 1000, q["depth"] * 1000
        sunk = jarvis_plan.jarvis_form.wall_at(plan, q["side"], (a + b) / 2000) * 1000

        def Q(u, v):
            v -= sunk
            return P(*{"front": (u, -v), "back": (u, D + v), "left": (-v, u), "right": (W + v, u)}[q["side"]])
        for k in (0.0, 60.0) if q["kind"] == "balcony" else (0.0,):
            B.pl("A-FLOR-STRS", [Q(a + k, 0), Q(a + k, e - k), Q(b - k, e - k), Q(b - k, 0)], closed=False)
        if q["kind"] == "terrace":
            n = max(1, round((b - a) / 3500))
            for u in (a + 100 + (b - a - 350) * k / n for k in range(n + 1)):
                B.pl("A-FLOR-STRS", [Q(u, e - 250), Q(u + 150, e - 250), Q(u + 150, e - 100), Q(u, e - 100)])
        wide = q["side"] in ("front", "back")
        c = Q((a + b) / 2, e / 2 if e > B.h(14) or not wide else e + B.h(3))        # нам тагтны нэр хашлаганы гадна талд: цонхны тэмдэгтэй давхцахгүй
        name = f"{jarvis_plan.DECK_MN[q['kind']]} {q['width'] * q['depth']:.1f} м²"
        B.text("A-ANNO-TEXT", name if wide else name.split()[0], c, 2.5 if wide or e > B.h(14) else 1.8)
    # Дотор хана
    walls, gaps = jarvis_plan.interior_walls(lv, plan["w"], plan["d"])
    for o, c, a, b in walls:
        c, a, b = c * 1000, a * 1000, b * 1000
        lo, hi = ("left", "right") if o == "h" else ("front", "back")
        a, b = max(a, side_t(plan, lo)), min(b, (W if o == "h" else D) - side_t(plan, hi))
        half = jarvis_plan.jarvis_form.PARTY * 500 if o == "v" and any(abs(v * 1000 - c) < 20 for v in lv.get("party") or ()) else TI / 2
        holes = [(ga * 1000, gb * 1000) for go, gc, ga, gb in gaps if go == o and abs(gc * 1000 - c) < 20]
        for pa, pb in jarvis_plan._subtract(a, b, holes):
            r = _rect(pa, c - half, pb, c + half) if o == "h" else _rect(c - half, pa, c + half, pb)
            B.pl("A-WALL-INT" if half == TI / 2 else "A-WALL-EXT", [P(*p) for p in r], hatch=hatch_int if half == TI / 2 else hatch_ext)
    for _, _, (o, c, a, b), kind in jarvis_plan.passes(lv):       # арк, задгай: таазны доорх ирмэгийг тасархай шугамаар, урд нь тавилга тавихгүй
        c, a, b = c * 1000, a * 1000, b * 1000
        for k in (-TI / 2, TI / 2):
            for p in range(int(a), int(b), 300):
                q = min(p + 180, b)
                B.line("A-DOOR", P(*((p, c + k) if o == "h" else (c + k, p))), P(*((q, c + k) if o == "h" else (c + k, q))))
        free = 700 if kind == "arch" else 400
        q0, q1 = (P(a, c - free), P(b, c + free)) if o == "h" else (P(c - free, a), P(c + free, b))
        door_zones.append((min(q0[0], q1[0]), min(q0[1], q1[1]), max(q0[0], q1[0]), max(q0[1], q1[1])))
        mid = P(*(((a + b) / 2, c + B.h(2.2)) if o == "h" else (c + B.h(8.5 if kind == "arch" else 6.5), (a + b) / 2)))
        B.text("A-ANNO-TEXT", f"Арк {b - a:.0f}" if kind == "arch" else "Задгай", mid, 2.0)
    door_tags = []
    for o, c, a, b in gaps:
        c, a, b = c * 1000, a * 1000, b * 1000
        tag = types.get(("door", int(round(b - a))), "")
        width = b - a
        if o == "h":
            face, along, n = (a, c - TI / 2), (1, 0), (0, 1)
        else:
            face, along, n = (c - TI / 2, a), (0, 1), (1, 0)
        # 4 хувилбар: нээгдэх тал (2) x нугас (2) — бусад хаалгатай мөргөлдөхгүйг сонгоно
        opts = []
        for sgn in _swing_order(plan, lv, o, c / 1000, (a + b) / 2000):
            base = face if sgn == 1 else (face[0] + n[0] * TI, face[1] + n[1] * TI)
            nn = (n[0] * sgn, n[1] * sgn)
            opts.append((base, along, nn))
            opts.append(((base[0] + along[0] * width, base[1] + along[1] * width), (-along[0], -along[1]), nn))
        choice = opts[0]
        for op_ in opts:
            z = _door_zone(P(*op_[0]), op_[1], op_[2], width, TI)
            if not any(_overlap((z[0] + 30, z[1] + 30, z[2] - 30, z[3] - 30), d) for d in B.doorz):
                choice = op_
                break
        z = _door(B, P(*choice[0]), choice[1], choice[2], width, TI)
        door_zones.append(z)
        mid = ((a + b) / 2, c) if o == "h" else (c, (a + b) / 2)
        off = TI / 2 + B.h(2.5)
        if o == "h":
            door_tags.append((tag, [P(mid[0], mid[1] + k) for k in (-off, off, -off - width, off + width)]))
        else:
            door_tags.append((tag, [P(mid[0] + k, mid[1]) for k in (-off - B.h(1), off + B.h(1), -off - B.h(1) - width, off + B.h(1) + width)]))
    stair_rects = [net_rect(r, plan) for r in lv["rooms"] if jarvis_plan.is_stair(r["name"])]
    for tag, cands in door_tags:        # тэмдгийг шатны гишгүүр дээр тавихгүй
        if plan.get("purpose") in PUBLIC:
            cands = cands[:2]
        cands = [p for p in cands if not any(q[0] <= p[0] - ox <= q[2] and q[1] <= p[1] - oy <= q[3] for q in stair_rects)]
        B.tag(tag, cands[0], 2.0, alts=cands[1:], avoid=door_zones)
    xs, ys = grid or shared_axes(plan)
    # Төмөр бетон багана: тэнхлэгүүдийн огтлолцол бүрт
    B.col_count = 0
    if is_steel(plan):  # метал багана (H хэлбэр), зөвхөн тэнхлэгийн огтлолцол дээр
        a_ = STEEL_COL / 2
        tf, tw = 12, 8
        for x in xs:
            for y in ys:
                hs = [(-a_, -a_), (a_, -a_), (a_, -a_ + tf), (tw / 2, -a_ + tf), (tw / 2, a_ - tf), (a_, a_ - tf), (a_, a_),
                      (-a_, a_), (-a_, a_ - tf), (-tw / 2, a_ - tf), (-tw / 2, -a_ + tf), (-a_, -a_ + tf)]
                B.pl("S-COLS", [P(x + u, y + v) for u, v in hs], hatch=("S-COLS", "SOLID", 1))
                B.boxes.append((ox + x - a_ - 100, oy + y - a_ - 100, ox + x + a_ + 100, oy + y + a_ + 100))
                B.keep.append((ox + x - a_, oy + y - a_, ox + x + a_, oy + y + a_))
                B.col_count += 1
        B.tag("МК-1", P(xs[0] + a_ + B.h(5), ys[0] + a_ + B.h(3)), 2.5)
    if cols and not is_steel(plan):
        cb, ch = cols["b"], cols["h"]
        for x in xs:
            for y in ys:
                q = _rect(x - cb / 2, y - ch / 2, x + cb / 2, y + ch / 2)
                B.pl("S-COLS", [P(*p) for p in q], hatch=("S-CONC-HATCH", "_USER_X", 0.25 * sc))
                B.boxes.append((ox + x - cb / 2 - 100, oy + y - ch / 2 - 100, ox + x + cb / 2 + 100, oy + y + ch / 2 + 100))
                B.col_count += 1
        # тэмдэг: зөвхөн зүүн доод баганад, бусад нь адил төрөл гэж хүснэгтэд
        B.tag("К-1", P(xs[0] + cb / 2 + B.h(4), ys[0] + ch / 2 + B.h(2.5)), 2.5)
    # Өрөө: тавилга, нэр, талбай
    def home_wet(name):      # айлын нойтон өрөө: суултуур, угаалтуур цонхны (тавцан 0.9 м) доор байж болно
        return plan.get("purpose", "house") in ("house", "apartment") and any(k in _fold(name) for k in ("угаалг", "ариун цэвр", "жорлон"))
    rooms = []
    for n, r in enumerate(lv["rooms"]):
        nx0, ny0, nx1, ny1 = net_rect(r, plan)
        area = max(0.0, (nx1 - nx0) * (ny1 - ny0) / 1e6)
        num = f"{li + 1}.{n + 1:02d}" if len(plan["levels"]) > 1 else f"0.{n + 1:02d}" if "floor_z" in plan else f"{n + 1}"
        rooms.append((num, r["name"], area))
        rect = (ox + nx0, oy + ny0, ox + nx1, oy + ny1)
        B.room_rects = getattr(B, "room_rects", []) + [(rect, r, num, area)]
        if "шат" in _fold(r["name"]) or "shat" in _fold(r["name"]):
            if _stairs(B, rect, plan["storey"] * 1000, _stair_doors(plan, r, ox, oy), num):
                continue        # дугаарыг нь шатны талбай дээр тавьсан
        elif not furnish:
            pass
        elif not (furniture_fn and furniture_fn(B, rect, r, door_zones)):
            _place_items(B, rect, _furniture_for(r["name"], r.get("beds", 0), plan.get("purpose", "house") in ("house", "apartment")), (
                [z for z in door_zones if z not in B.winz] if home_wet(r["name"]) else door_zones) + list(B.boxes))
        _room_label(B, rect, num, r["name"], area, door_zones)
    if overlay:
        overlay(B, P, B.room_rects, door_zones)
    # Тэнхлэг
    ext = B.h(36)
    gap0, gap1 = B.h(6), B.h(12.5)   # 1-р эгнээний хэмжээсийн бичиг дээгүүр тэнхлэг гаргахгүй
    # Тэмдэглэгээ (дугуй) доод ба зүүн талд; дээд, баруун талд шугам хэмжээсийн гадна эгнээнд дуусна (зай хэмнэнэ)
    for k, x in enumerate(xs if not adj else ()):           # нэг өрөөнд барилгын тэнхлэг байхгүй: оронд нь дотор хэмжээ
        for a, b in ((-ext + B.h(4) - deck["front"], -gap1 - deck["front"]), (0 if deck["front"] else -gap0, D + (0 if deck["back"] else gap0)), (D + gap1 + deck["back"], D + B.h(27) + deck["back"])):
            B.line("A-GRID", P(x, a), P(x, b))
        _bubble(B, P(x, -ext - deck["front"]), str(k + 1))
    for k, y in enumerate(ys if not adj else ()):
        for a, b in ((-ext + B.h(4) - deck["left"], -gap1 - deck["left"]), (0 if deck["left"] else -gap0, W + (0 if deck["right"] else gap0)), (W + gap1 + deck["right"], W + B.h(27) + deck["right"])):
            B.line("A-GRID", P(a, y), P(b, y))
        _bubble(B, P(-ext - deck["left"], y), AXIS_LETTERS[k % len(AXIS_LETTERS)])
    # Хэмжээс: 3 эгнээ (нүх, тэнхлэг, нийт) 4 талд
    for side in ("front", "back", "left", "right"):
        horiz = side in ("front", "back")
        length = W if horiz else D
        base = 0 if side in ("front", "left") else (D if side == "back" else W)
        sign = -1 if side in ("front", "left") else 1
        row1 = sorted({0.0, length} | set(open_pts[side]))
        axes = [side_t(plan, "left" if horiz else "front"), length - side_t(plan, "right" if horiz else "back")] if adj else xs if horiz else ys
        rows = ([row1] if len(row1) > 2 else []) + [axes, [0.0, length]]
        B.chains.append((side, length, rows))
        for k, pts in enumerate(rows):
            off = base + sign * (B.h(11 + 7 * k) + deck[side])
            segs = [(a, b) for a, b in zip(pts, pts[1:]) if b - a >= 10]
            where = _dim_text_lanes(B, segs)
            for (a, b), (u, low) in zip(segs, where):
                moved = low or abs(u - (a + b) / 2) > 1
                if horiz:
                    B.dim(P(a, base), P(b, base), P((a + b) / 2, off), P(u, off + B.h(-2.1 if low else 2.3)) if moved else None)
                else:
                    B.dim(P(base, a), P(base, b), P(off, (a + b) / 2), P(off - B.h(-2.1 if low else 2.3), u) if moved else None)
    # Түвшний тэмдэг, хойд зүг, гарчиг
    lvl = li * plan["storey"] + plan.get("floor_z", 0.0)
    spots = []
    for r in sorted(lv["rooms"], key=lambda r: -r["w"] * r["d"]):
        rx0, ry0, rx1, ry1 = net_rect(r, plan)
        spots += [(rx0 + B.h(3), ry0 + B.h(3)), (rx1 - B.h(17), ry0 + B.h(3)), (rx0 + B.h(3), ry1 - B.h(8)),
                  (rx1 - B.h(17), ry1 - B.h(8))]
    big = max(lv["rooms"], key=lambda r: r["w"] * r["d"])
    rx0, ry0, rx1, ry1 = net_rect(big, plan)
    spots += [(rx0 + B.h(3) + (rx1 - rx0 - B.h(20)) * i / 12, ry0 + B.h(1) + (ry1 - ry0 - B.h(8)) * j / 12)
              for j in range(13) for i in range(13)]
    spot = spots[0]
    for x, y in spots:
        box = (ox + x - B.h(2), oy + y, ox + x + B.h(14), oy + y + B.h(5))
        if not any(_overlap(box, b) for b in B.boxes + door_zones):
            spot = (x, y)
            break
    else:                   # сул зай алга: хамгийн бага давхцах газар
        cut = lambda q: sum(max(0, min(q[2], b[2]) - max(q[0], b[0])) * max(0, min(q[3], b[3]) - max(q[1], b[1])) for b in B.boxes + door_zones)
        spot = min(spots, key=lambda p: cut((ox + p[0] - B.h(2), oy + p[1], ox + p[0] + B.h(14), oy + p[1] + B.h(5))))
    _level(B, P(*spot), "±0.000" if lvl == 0 else f"{lvl:+.3f}")
    B.boxes.append((ox + spot[0], oy + spot[1], ox + spot[0] + B.h(14), oy + spot[1] + B.h(5)))
    name = title or (f"{li + 1}-р давхрын план" if len(plan["levels"]) > 1 else "План")
    tp = P(max(W / 2, B.h(26)), -B.h(52) - deck["front"])      # нарийн барилгад хойд зүгийн тэмдэгтэй давхцуулахгүй
    B.text("A-ANNO-TEXT", f"{name}  М 1:{sc}", tp, 5.0)
    B.line("A-ANNO-TEXT", (tp[0] - B.h(40), tp[1] - B.h(4)), (tp[0] + B.h(40), tp[1] - B.h(4)))
    if plan.get("blind"):           # олон айлын байр: зүг мэдэгдэхгүй тул сум тавихгүй, битүү ханын цаана юу байгааг бичнэ
        for side in plan["blind"]:
            entry = any(o["type"] == "door" and o["side"] == side for o in lv["openings"])
            if side in ("front", "back"):
                y = -B.h(4) if side == "front" else D + B.h(4)
                doors = [(o["pos"] + o["width"] / 2) * 1000 for o in lv["openings"] if o["side"] == side]
                x = W * (0.25 if doors and doors[0] > W / 2 else 0.75) if doors else W / 2
                B.text("A-ANNO-TEXT", ("Зэргэлдээ өрөө, коридор" if entry else "Зэргэлдээ өрөө") if plan.get("adj") else "Нийтийн коридор" if entry else "Хөрш айл", P(x, y), 2.0)
            else:
                x = -B.h(4) if side == "left" else W + B.h(4)
                for k, t in enumerate(("Өөр", "өрөө") if plan.get("adj") else ("Орц",) if entry else ("Хөрш", "айл")):
                    B.text("A-ANNO-TEXT", t, P(x, D * (0.75 if adj and any(o["side"] == side and o["pos"] < plan["d"] / 2 for o in lv["openings"]) else 0.3) - k * B.h(2.6)), 1.8)
    else:
        _north(B, P(-B.h(30) - deck["left"], -B.h(48) - deck["front"]))
    if not tables:
        return B, rooms
    # Хүснэгтүүд баруун талд: хэмжээсийн хамгийн гадна эгнээнээс 8 мм зайтай (хуудсанд багтаахын тулд)
    tx = _bbox(B.ops)[2] + B.h(8)
    ty = oy + D + B.h(5)
    counts = {}
    for o in lv["openings"]:
        key = type_key(plan, li, o)
        counts[key] = counts.get(key, 0) + 1
    for g in gaps:
        key = ("door", int(round((g[3] - g[2]) * 1000)))
        counts[key] = counts.get(key, 0) + 1
    rows = []
    for key, tag in sorted(types.items(), key=lambda kv: (kv[1].split("-")[0], int(kv[1].split("-")[-1]))):
        if key in counts:
            hgt = opening_h(plan, key)
            rows.append((tag, OPENING_MN[key[0]], f"{key[1]}x{hgt}", str(counts[key])))
    rh = 7.0
    if sc >= 100:                   # олон өрөөтэй (хос айл, таунхаус): мөрийг нарийсгаж хуудсанд багтаана
        room = VIEW[3] - VIEW[1] - 24 - max(0.0, (_bbox(B.ops)[3] - ty) / sc)
        rh = max(3.8, min(rh, room / (len(rooms) + len(rows) + 3)))
    ty = _table(B, tx, ty, "Өрөөний экспликаци", [("№", 12), ("Өрөөний нэр", 48), ("Талбай, м²", 22)],
                [(n, nm, f"{a:.1f}") for n, nm, a in rooms] + [("", "Нийт", f"{sum(a for _, _, a in rooms):.1f}")], row_mm=rh)
    ty = _table(B, tx, ty - B.h(10), "Цонх, хаалганы жагсаалт",
                [("Тэмдэг", 16), ("Төрөл", 34 if any(k[0] == "garage" for k in counts) else 22), ("Хэмжээ, мм", 28), ("Тоо", 16)], rows, row_mm=rh)
    if is_steel(plan):
        ty = _table(B, tx, ty - B.h(10), "Метал рам, хана", [("Тэмдэг", 16), ("Нэр", 38), ("Хэмжээ", 28)],
                    [("МК-1", "Метал багана", "инженер тогтооно"), ("СХ-1", "Гадна сэндвич хавтан", f"{SANDWICH_EXT:.0f} мм"),
                     ("СХ-2", "Дотор хаалт", f"{SANDWICH_INT:.0f} мм")])
        B.text("A-ANNO-TABL", f"Багана: {B.col_count} ш. Хэмжээ, холбоосыг инженер тооцоогоор батална.",
               (tx, ty - B.h(5)), 2.5, align="l")
    if cols and not is_steel(plan):
        _table(B, tx, ty - B.h(10), "Баганын жагсаалт", [("Тэмдэг", 16), ("Хэмжээ, мм", 22), ("Арматур", 30), ("Тоо", 14)],
               [("К-1", f"{cols['b']}x{cols['h']}", f"{cols['n']}Ø{cols['d']}, Ø{cols['ds']}/{cols['s']}",
                 str(B.col_count))])
    return B, rooms


def exterior_pieces(W, D, T, openings, adj=()):
    """Гадна ханыг периметрийн дагуу (урд → баруун → ар → зүүн) нүхнүүдээр тасалж, хэсэг бүрийн
    гадна ба дотор контурыг нэг олон өнцөгт болгоно. Булангууд заадасгүй. adj: энд зурахгүй (хамар хана) талууд."""
    P_ = 2 * (W + D)
    lo = {s: 0 if s in adj else T for s in ("front", "back", "left", "right")}

    def s_of(o):
        a, b = o["pos"] * 1000, (o["pos"] + o["width"]) * 1000
        return {"front": (a, b), "right": (W + a, W + b), "back": (W + D + (W - b), W + D + (W - a)),
                "left": (2 * W + D + (D - b), 2 * W + D + (D - a))}[o["side"]]

    def outer(s):
        s %= P_
        if s <= W:
            return (s, 0.0)
        if s <= W + D:
            return (W, s - W)
        if s <= 2 * W + D:
            return (W - (s - W - D), D)
        return (0.0, D - (s - 2 * W - D))

    def inner(s):
        x, y = outer(s)
        return (min(max(x, lo["left"]), W - lo["right"]), min(max(y, lo["front"]), D - lo["back"]))
    corners = [W, W + D, 2 * W + D, P_]
    holes = sorted([s_of(o) for o in openings if o["side"] not in adj] + [s_of({"side": s, "pos": 0, "width": (W if s in ("front", "back") else D) / 1000}) for s in adj])
    if not holes:
        pieces = [(0.0, P_)]
    else:
        pieces = []
        for (a0, a1), (b0, b1) in zip(holes, holes[1:] + [(holes[0][0] + P_, holes[0][1] + P_)]):
            if b0 - a1 > 1:
                pieces.append((a1, b0))
    out = []
    for s0, s1 in pieces:
        cs = sorted(c + k * P_ for k in (0, 1) for c in corners if s0 < c + k * P_ < s1)
        o_pts = [outer(s0)] + [outer(c) for c in cs] + [outer(s1)]
        i_pts = [inner(s0)] + [inner(c) for c in cs] + [inner(s1)]
        out.append(o_pts + i_pts[::-1])
    return out


def form_pieces(plan, T, openings):
    """exterior_pieces-ийн адил, Г, П хэлбэрийн хүрээгээр: нүх хоорондын хэсэг бүрийн гадна, дотор контур."""
    F = jarvis_plan.jarvis_form
    out_, W, D = [(x * 1000, y * 1000) for x, y in F.outline(plan)], plan["w"] * 1000, plan["d"] * 1000
    in_ = F.inset(out_, T)
    n, at = len(out_), [0.0]
    for i in range(n):
        at.append(at[-1] + math.dist(out_[i], out_[(i + 1) % n]))
    total, holes = at[-1], []
    for o in openings:
        a, b = o["pos"] * 1000, (o["pos"] + o["width"]) * 1000
        k, m = F.wall_at(plan, o["side"], (a + b) / 2000) * 1000, (a + b) / 2
        x, y = {"front": (m, k), "back": (m, D - k), "left": (k, m), "right": (W - k, m)}[o["side"]]
        for i in range(n):
            (x0, y0), (x1, y1) = out_[i], out_[(i + 1) % n]
            if min(x0, x1) - 1 <= x <= max(x0, x1) + 1 and min(y0, y1) - 1 <= y <= max(y0, y1) + 1 and ((abs(y0 - y1) < 1) == (o["side"] in ("front", "back"))):
                c = at[i] + math.dist((x0, y0), (x, y))
                holes.append((c - (b - a) / 2, c + (b - a) / 2))
                break

    def point(s, inner):
        s %= total
        i = next(i for i in range(n) if s <= at[i + 1] + 1e-6)
        a, b = out_[i], out_[(i + 1) % n]
        L = at[i + 1] - at[i]
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        x, y = a[0] + ux * (s - at[i]), a[1] + uy * (s - at[i])
        return (x - uy * T, y + ux * T) if inner else (x, y)
    holes.sort()
    pieces = [(0.0, total)] if not holes else [(a1, b0) for (_, a1), (b0, _) in zip(holes, holes[1:] + [(holes[0][0] + total, 0)]) if b0 - a1 > 1]
    out = []
    for s0, s1 in pieces:
        ks = [(at[i] + k * total, i) for k in (0, 1) for i in range(n) if s0 + 1 < at[i] + k * total < s1 - 1]
        if holes:
            out.append([point(s0, False)] + [out_[i] for _, i in ks] + [point(s1, False), point(s1, True)] + [in_[i] for _, i in reversed(ks)] + [point(s0, True)])
        else:
            out.append(out_ + out_[:1] + in_[:1] + in_[::-1])
    return out


def _door_zone(p0, along, normal, width, t):
    ax, ay = along
    nx, ny = normal
    hinge = (p0[0] + nx * t, p0[1] + ny * t)
    far = (hinge[0] + ax * width + nx * width, hinge[1] + ay * width + ny * width)
    return (min(p0[0], far[0]), min(p0[1], far[1]), max(p0[0], far[0]), max(p0[1], far[1]))


def _door(B, p0, along, normal, width, t):
    ax, ay = along
    nx, ny = normal
    hinge = (p0[0] + nx * t, p0[1] + ny * t)
    tip = (hinge[0] + nx * width, hinge[1] + ny * width)
    a_open, a_closed = math.atan2(ny, nx), math.atan2(ay, ax)
    a0, a1 = sorted((a_open, a_closed))
    if a1 - a0 > math.pi:
        a0, a1 = a1, a0 + 2 * math.pi
    B.pl("A-DOOR", [hinge, tip, (tip[0] + ax * 40, tip[1] + ay * 40), (hinge[0] + ax * 40, hinge[1] + ay * 40)])
    B.arc("A-DOOR", hinge, width, a0, a1)
    far = (hinge[0] + ax * width + nx * width, hinge[1] + ay * width + ny * width)
    B.doorz.append((min(p0[0], far[0]), min(p0[1], far[1]), max(p0[0], far[0]), max(p0[1], far[1])))
    return (min(p0[0], far[0]), min(p0[1], far[1]), max(p0[0], far[0]), max(p0[1], far[1]))


def _axes(vals, min_gap=300):
    """Ойрхон тэнхлэгүүдийг нэгтгэнэ. Гадна (эхний, сүүлийн) тэнхлэг үргэлж үлдэнэ."""
    vals = sorted(vals)
    if not vals:
        return []
    lo, hi = vals[0], vals[-1]
    out = [lo]
    for v in vals[1:-1]:
        if v - out[-1] >= min_gap and hi - v >= min_gap:
            out.append(v)
    if hi - out[-1] > 1:
        out.append(hi)
    return out


def _bubble(B, c, label):
    B.circle("A-GRID-IDEN", c, B.h(4))
    B.text("A-GRID-IDEN", label, c, 3.5)


def _dim_text_width(B, length):
    return B.h(len(f"{length:.0f}") * 2.5 * 0.72 + 1.0)


def _dim_text_lanes(B, segs):
    """[(бичгийн төв, шугамын доор бичих эсэх)]. Нэг эгнээнд багтахгүй бол бичгийг хэмжээсийн шугамын дээр, доор ээлжлүүлж өөрийнх нь хэсгийн голд тавина."""
    row, width = _dim_text_slots(B, segs), [_dim_text_width(B, b - a) for a, b in segs]
    hit = lambda i, u, k, v: abs(u - v) < (width[i] + width[k]) / 2
    if not any(hit(i, row[i], i + 1, row[i + 1]) or row[i] > row[i + 1] for i in range(len(row) - 1)):
        return [(u, False) for u in row]
    out = []
    for i, (a, b) in enumerate(segs):
        m = (a + b) / 2
        free = lambda u, low: not any(l == low and hit(i, u, k, v) for k, (v, l) in enumerate(out))
        near = [(max([v + (width[i] + width[k]) / 2 + 1 for k, (v, l) in enumerate(out) if l == low], default=m), low) for low in (False, True)]
        spots = [(m, False), (m, True)] + sorted((s for s in near if 0 < s[0] - m <= width[i] * 0.75), key=lambda s: s[0]) + [(v, low) for v in (b + width[i] / 2 + B.h(1), a - width[i] / 2 - B.h(1)) for low in (True, False)]
        out.append(next((s for s in spots if free(*s)), (m, True)))
    return out


def _dim_text_slots(B, segs, hi=None):
    """Эгнээн дэх хэмжээс бүрийн бичгийн төв (тэнхлэгийн дагуух координат). Багтахгүй богино хэсгийн бичгийг хамгийн ойрын сул зайд
    гаргана; зай хүрэхгүй бол хажуугийн урт хэсгийн бичгийг өөрийнх нь хэсэг дотор түлхэж зай гаргана. hi: бичиг үүнээс цааш гарахгүй."""
    out, small, g = [None] * len(segs), [], B.h(1.2)
    width = [_dim_text_width(B, b - a) for a, b in segs]
    for i, (a, b) in enumerate(segs):
        if b - a >= width[i] + B.h(1):
            out[i] = (a + b) / 2
        else:
            small.append(i)

    def clash(i, u):
        """Бусад бичигтэй давхцсан урт (завсрыг оруулаад); 0 бол сул."""
        return sum(max(0.0, (width[i] + width[k]) / 2 + g / 2 - abs(u - v)) for k, v in enumerate(out) if v is not None and k != i)

    def nearest(i):
        a, b = segs[i]
        right, left = b + g + width[i] / 2, a - g - width[i] / 2
        far = width[i] * 3 + 4 * g
        spots = [(0.0, right), (0.01, left)]
        for k, v in enumerate(out):         # бусад бичгийн яг хажууд
            if v is not None:
                e = (width[i] + width[k]) / 2 + g / 2
                spots += [(abs(u - n) + 0.02, u) for u, n in ((v + e, right), (v - e, left)) if (u >= right or u <= left) and abs(u - n) <= far]
        spots = [t for t in spots if hi is None or t[1] + width[i] / 2 <= hi] or spots[1:2]
        return min(spots, key=lambda t: (clash(i, t[1]) > 1e-6, t[0] if clash(i, t[1]) <= 1e-6 else clash(i, t[1])))[1]

    for i in small:
        u = nearest(i)
        if clash(i, u) > 1e-6:              # хажуугийн урт хэсгийн бичгийг түлхэнэ
            for k, way in ((i + 1, 1), (i - 1, -1)):
                if not 0 <= k < len(segs) or k in small:
                    continue
                a, b = segs[k]
                n = segs[i][1] + g + width[i] / 2 if way == 1 else segs[i][0] - g - width[i] / 2
                v = n + way * ((width[i] + width[k]) / 2 + g / 2)
                if (hi is None or n + width[i] / 2 <= hi) and a <= v - width[k] / 2 and v + width[k] / 2 <= b and clash(k, v) <= 1e-6:
                    was, out[k] = out[k], v
                    if clash(i, n) <= 1e-6:
                        u = n
                        break
                    out[k] = was
        a, b = segs[i]
        if clash(i, u) > 1e-6 and b - a >= width[i] and clash(i, (a + b) / 2) <= 1e-6:      # сул зай алга: өөрийн хэсэгтээ яг багтана
            u = (a + b) / 2
        out[i] = u
    return out


def _room_label(B, rect, num, name, area, avoid=()):
    """Өрөөний дугаар дугуй дотор (нэр, талбай нь экспликацийн хүснэгтэд)."""
    x0, y0, x1, y1 = rect
    sizes = [max(3.2, len(num) * 1.0 + 1.2)] + ([4.3] if len(num) >= 4 else [])     # багтахгүй бол жижиг дугуй
    for size in sizes:
        r = B.h(size)
        w = hh = 2 * r + B.h(1)
        cands = [((x0 + x1) / 2, (y0 + y1) / 2)]
        for fx in (0.5, 0.3, 0.7):
            for fy in (0.5, 0.3, 0.7, 0.2, 0.8):
                cands.append((x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy))
        cands += [(x0 + (x1 - x0) * i / 20, y0 + (y1 - y0) * j / 20) for i in range(2, 19) for j in range(2, 19)
                  if x0 + w / 2 <= x0 + (x1 - x0) * i / 20 <= x1 - w / 2 and y0 + hh / 2 <= y0 + (y1 - y0) * j / 20 <= y1 - hh / 2]
        pos = cands[0]
        for c in cands:
            box = (c[0] - w / 2, c[1] - hh / 2, c[0] + w / 2, c[1] + hh / 2)
            if not any(_overlap(box, b) for b in list(B.boxes) + list(avoid)):
                pos = c
                break
        else:
            continue
        break
    else:                                       # нарийн коридор: хаалганы нээгдэх талбайд орж болно, бичиг дээр давхрахгүй
        for size in (sizes[-1], 2.7):
            q = B.h(size)
            free = [c for c in cands if not any(_overlap((c[0] - q, c[1] - q, c[0] + q, c[1] + q), b) for b in B.boxes)]
            if free:
                pos, r, w, hh = free[0], q, 2 * q, 2 * q
                break
    cx, cy = pos
    B.boxes.append((cx - w / 2, cy - hh / 2, cx + w / 2, cy + hh / 2))
    B.circle("A-ANNO-TEXT", (cx, cy), r)
    B.text("A-ANNO-TEXT", num, (cx, cy), 2.5)


def _level(B, p, label):
    x, y = p
    s = B.h(2.5)
    B.pl("A-ANNO-SYMB", [(x, y), (x - s / 2, y + s * 0.87), (x + s / 2, y + s * 0.87)])
    B.line("A-ANNO-SYMB", (x - s / 2, y + s * 0.87), (x + B.h(13), y + s * 0.87))
    B.text("A-ANNO-SYMB", label, (x + B.h(6.5), y + s * 0.87 + B.h(2)), 2.5)


def _north(B, c):
    r = B.h(6)
    x, y = c
    B.circle("A-ANNO-SYMB", c, r)
    B.pl("A-ANNO-SYMB", [(x, y + r), (x - r * 0.35, y - r * 0.7), (x, y - r * 0.35)], hatch=("A-ANNO-SYMB", "SOLID", 1))
    B.pl("A-ANNO-SYMB", [(x, y + r), (x + r * 0.35, y - r * 0.7), (x, y - r * 0.35)])
    B.text("A-ANNO-SYMB", "Х", (x, y + r + B.h(3)), 3.5)


def _table(B, x, y, title, cols, rows, row_mm=7):
    """Дээд зүүн булангаас (x, y) доош хүснэгт. Доод ирмэгийн y-г буцаана."""
    rh = B.h(row_mm)
    widths = [B.h(w) for _, w in cols]
    total = sum(widths)
    B.text("A-ANNO-TABL", title, (x + total / 2, y + B.h(4)), 3.5)
    n = len(rows) + 1
    bottom = y - n * rh
    B.pl("A-ANNO-TABL", _rect(x, bottom, x + total, y))
    for k in range(1, n):
        B.line("A-ANNO-TABL", (x, y - k * rh), (x + total, y - k * rh))
    cx = x
    for wdt in widths[:-1]:
        cx += wdt
        B.line("A-ANNO-TABL", (cx, bottom), (cx, y))
    for r, row in enumerate([tuple(c for c, _ in cols)] + list(rows)):
        cx = x
        for k, cell in enumerate(row):
            yy = y - (r + 0.5) * rh
            if k == 1 and r > 0 and (len(cols) == 3 or cols[1][1] >= 60):
                B.text("A-ANNO-TABL", str(cell), (cx + B.h(2), yy), 2.5, align="l")
            else:
                B.text("A-ANNO-TABL", str(cell), (cx + widths[k] / 2, yy), 2.5)
            cx += widths[k]
    return bottom


def _bbox(ops):
    xs, ys = [], []
    for o in ops:
        if o[0] in ("pline",):
            xs += [p[0] for p in o[2]]
            ys += [p[1] for p in o[2]]
        elif o[0] in ("line",):
            xs += [o[2][0], o[3][0]]
            ys += [o[2][1], o[3][1]]
        elif o[0] in ("circle", "arc"):
            xs += [o[2][0] - o[3], o[2][0] + o[3]]
            ys += [o[2][1] - o[3], o[2][1] + o[3]]
        elif o[0] == "text":
            w = len(o[2]) * o[4] * 0.6
            xs += [o[3][0] - (0 if o[5] == "l" else w / 2), o[3][0] + (w if o[5] == "l" else w / 2)]
            ys += [o[3][1] - o[4], o[3][1] + o[4]]
        elif o[0] == "dim":
            xs += [o[4][0]]
            ys += [o[4][1]]
    return (min(xs), min(ys), max(xs), max(ys))


# ---------- Хуудас (A3) ----------
def title_block(info):
    """A3 хэвтээ хуудасны хүрээ ба штамп (хуудасны мм). Ерөнхий хэлбэр, MNS-ийн яг маягт гэж үзэхгүй."""
    ops = []
    W, H = A3

    def pl(pts, layer="A-ANNO-TTLB"):
        ops.append(("pline", layer, pts, True))

    def ln(a, b):
        ops.append(("line", "A-ANNO-TTLB", a, b))

    def tx(s, p, h, align="c"):
        ops.append(("text", "A-ANNO-TTLB", s, p, h, align))
    pl(_rect(0, 0, W, H))
    pl(_rect(20, 5, W - 5, H - 5))
    x0, y0, x1, y1 = W - 5 - 185, 5, W - 5, 60
    pl(_rect(x0, y0, x1, y1))
    # зүүн хэсэг: гарын үсэг
    lx = x0 + 65
    ln((lx, y0), (lx, y1))
    for k in range(1, 5):
        ln((x0, y0 + k * 11), (lx, y0 + k * 11))
    ln((x0 + 22, y0), (x0 + 22, y1))
    ln((x0 + 50, y0), (x0 + 50, y1))
    for k, (role, who) in enumerate([("Зурсан", info.get("author", "JARVIS")), ("Шалгасан", ""), ("Т.хяналт", ""),
                                     ("Батласан", ""), ("Огноо", info.get("date", ""))][::-1]):
        tx(role, (x0 + 2, y0 + 5.5 + k * 11), 2.5, "l")
        tx(who, (x0 + 23, y0 + 5.5 + k * 11), 2.5, "l")
    # баруун хэсэг
    ln((lx, y0 + 40), (x1, y0 + 40))
    ln((lx, y0 + 15), (x1, y0 + 15))
    tx(info.get("project", ""), ((lx + x1) / 2, y0 + 47.5), 5)
    cx = x1 - 50
    ln((cx, y0 + 15), (cx, y0 + 40))
    tx(info.get("sheet_title", ""), ((lx + cx) / 2, y0 + 27.5), 3.5)
    for k, (lab, val) in enumerate([("Үе шат", info.get("stage", "Эскиз")), ("Масштаб", info.get("scale", "")),
                                    ("Хуудас", info.get("sheet", ""))]):
        yy = y0 + 40 - (k + 1) * 25 / 3
        if k:
            ln((cx, yy + 25 / 3), (x1, yy + 25 / 3))
        tx(lab, (cx + 2, yy + 25 / 6), 2.5, "l")
        tx(val, (cx + 37, yy + 25 / 6), 3)
    ln((cx + 25, y0 + 15), (cx + 25, y0 + 40))
    tx(info.get("org", ""), ((lx + x1) / 2, y0 + 7.5), 3.5)
    return ops


def _wrap(text, width):
    out, line = [], ""
    for w in text.split():
        if len(line) + len(w) + 1 > width:
            out.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    if line:
        out.append(line)
    return out


def column_detail(cs, example, count, ox=0.0, oy=0.0, sc=10):
    """К-1 баганын огтлол (1:sc), арматурын хүснэгт, тэмдэглэл. Builder буцаана."""
    B = Builder(sc)
    b, h, c, ds, d = cs["b"], cs["h"], cs["cover"], cs["ds"], cs["d"]

    def P(x, y):
        return (ox + x, oy + y)
    B.pl("S-COLS", [P(*p) for p in _rect(-b / 2, -h / 2, b / 2, h / 2)])
    # хамут (гадна, дотор ирмэг) + 135° дэгээ
    for off in (c, c + ds):
        B.pl("S-REIN", [P(*p) for p in _rect(-b / 2 + off, -h / 2 + off, b / 2 - off, h / 2 - off)])
    hx, hy = -b / 2 + c + ds / 2, h / 2 - c - ds / 2
    L = 10 * ds
    B.line("S-REIN", P(hx, hy), P(hx + L * 0.707, hy - L * 0.707))
    B.line("S-REIN", P(hx + ds * 0.7, hy), P(hx + ds * 0.7 + L * 0.707, hy - L * 0.707))
    # үндсэн арматур (дүүргэсэн дугуй)
    for (x, y) in ST.bar_positions(cs):
        r = d / 2
        B.pl("S-REIN", [P(x + r * math.cos(k * math.pi / 8), y + r * math.sin(k * math.pi / 8)) for k in range(16)],
             hatch=("S-REIN", "SOLID", 1))
    # тэмдэглэгээ (заагч шугам)
    bx, by = ST.bar_positions(cs)[2]
    lx = b / 2 + B.h(12)
    B.line("A-ANNO-TEXT", P(bx, by), P(lx, h / 2 + B.h(6)))
    B.line("A-ANNO-TEXT", P(lx, h / 2 + B.h(6)), P(lx + B.h(42), h / 2 + B.h(6)))
    B.text("A-ANNO-TEXT", f"1  {cs['n']}Ø{d} {cs['steel']}", P(lx + B.h(1), h / 2 + B.h(8)), 3.0, align="l")
    sy = -h / 2 + c + ds / 2
    B.line("A-ANNO-TEXT", P(b / 2 - c - ds / 2, sy + (h - 2 * c - ds) * 0.3), P(lx, -h / 2 - B.h(4)))
    B.line("A-ANNO-TEXT", P(lx, -h / 2 - B.h(4)), P(lx + B.h(42), -h / 2 - B.h(4)))
    B.text("A-ANNO-TEXT", f"2  Ø{ds} {cs['stirrup_steel']}, алхам {cs['s']}", P(lx + B.h(1), -h / 2 - B.h(2)), 3.0,
           align="l")
    # хэмжээс
    for k, pts in enumerate(([-b / 2, -b / 2 + c, b / 2 - c, b / 2], [-b / 2, b / 2])):
        for a, e in zip(pts, pts[1:]):
            B.dim(P(a, -h / 2), P(e, -h / 2), P((a + e) / 2, -h / 2 - B.h(8 + 7 * k)))
    for k, pts in enumerate(([-h / 2, -h / 2 + c, h / 2 - c, h / 2], [-h / 2, h / 2])):
        for a, e in zip(pts, pts[1:]):
            B.dim(P(-b / 2, a), P(-b / 2, e), P(-b / 2 - B.h(8 + 7 * k), (a + e) / 2))
    B.text("A-ANNO-TEXT", f"1-1 огтлол (К-1)  М 1:{sc}", P(0, -h / 2 - B.h(30)), 5.0)
    # арматурын хүснэгт
    rows, total = ST.schedule(cs, count)
    tx, ty = ox + b / 2 + B.h(62), oy + h / 2 + B.h(20)
    ty = _table(B, tx, ty, f"Арматурын хүснэгт ({count} багана)",
                [("Поз", 10), ("Арматур", 26), ("Урт, мм", 18), ("Ш/1 баг.", 16), ("Нийт, м", 18), ("Жин, кг", 18)],
                [(str(p), lab, str(L), str(n), f"{tm:.1f}", f"{kg:.1f}") for p, lab, L, n, tm, kg in rows] +
                [("", "Нийт", "", "", "", f"{total:.1f}")])
    notes = [f"Бетон {cs['concrete']}. Хамгаалах үе {c} мм. Баганын өндөр {cs['height']} мм.",
             "Үндсэн арматурын урт = баганын өндөр (нийлэлт, анкер ороогүй).",
             f"Хамутын урт = төв шугамын периметр + 2 дэгээ (2x10d). Хамутын тоо = (өндөр - 100)/{cs['s']} + 1."]
    if example:
        notes.append("ЖИШЭЭ утга (хэрэглэгч өгөөгүй): " + ST.missing_text(example) + ".")
    notes.append(ST.ENGINEER_NOTE)
    y = ty - B.h(8)
    for n in notes:
        big = n == ST.ENGINEER_NOTE
        for line in _wrap(n, 52 if big else 62):
            B.text("A-ANNO-TEXT", line, (tx, y), 3.0 if big else 2.5, align="l")
            y -= B.h(5.2 if big else 4.5)
    return B


def build_columns_only(cs, example, project="Төмөр бетон багана", count=1, author="JARVIS"):
    vw, vh = VIEW[2] - VIEW[0] - 10, VIEW[3] - VIEW[1] - 10
    for sc in (5, 10, 20):  # багтах хамгийн том масштаб
        B = column_detail(cs, example, count, sc=sc)
        bb = _bbox(B.ops)
        if (bb[2] - bb[0]) / sc <= vw and (bb[3] - bb[1]) / sc <= vh:
            break
    info = {"project": project, "sheet_title": "Багана К-1, огтлол, арматур", "scale": f"1:{sc}", "sheet": "1/1",
            "date": date.today().strftime("%Y.%m.%d"), "author": author, "stage": "Эскиз"}
    sheet = {"name": "К-1 багана", "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), "sc": sc,
             "paper": title_block(info), "bbox": bb}
    chk = [("warn", "Конструкцийн тооцоо", "хийгээгүй, инженер тооцоолж батална")] + ST.detail_checks(cs)
    return {"model": B.ops, "sheets": [sheet], "sc": sc, "types": {}, "checks": chk}


def build(plan, project="Орон сууцны байшин", sc=None, author="JARVIS", columns=None, elevations=False):
    """Бүх давхрын загварын үйлдэл, хуудаснууд. {'model', 'sheets':[{'name','center','sc','paper'}], 'sc'}"""
    import jarvis_light
    types, furn = opening_types(plan), jarvis_light.furniture_fn(plan)
    vw, vh = VIEW[2] - VIEW[0] - 10, VIEW[3] - VIEW[1] - 10
    for s in ([sc] if sc else SCALES):
        floors, ok = [], True
        ox = 0.0
        for i in range(len(plan["levels"])):
            B, rooms = floor_ops(plan, i, s, types, ox=ox, cols=columns["spec"] if columns else None, furniture_fn=furn)
            bb = _bbox(B.ops)
            floors.append((B, rooms, bb))
            if (bb[2] - bb[0]) / s > vw or (bb[3] - bb[1]) / s > vh:
                ok = False
            ox = bb[2] + 15000 + (ox - bb[0])  # дараагийн давхрын хүрээ 15 м зайтай эхэлнэ
        if ok or s == SCALES[-1] or sc:
            break
    model, sheets = [], []
    n = len(floors)
    for i, (B, rooms, bb) in enumerate(floors):
        model += B.ops
        name = f"{i + 1}-р давхрын план" if n > 1 else "План"
        info = {"project": project, "sheet_title": name, "scale": f"1:{s}", "sheet": f"{i + 1}/{n}",
                "date": date.today().strftime("%Y.%m.%d"), "author": author}
        sheets.append({"name": f"{i + 1:02d} {name}"[:30], "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2),
                       "sc": s, "paper": title_block(info), "bbox": bb, "ops": B.ops})
    chk = checks(plan, [(B, rooms) for B, rooms, _ in floors])
    if columns:
        cs = dict(columns["spec"])
        cs["height"] = cs.get("height") or int(plan["storey"] * 1000)
        count = sum(B.col_count for B, _, _ in floors)
        det = build_columns_only(cs, columns["example"], project=project, count=count, author=author)
        dx = floors[-1][2][2] + 15000 - det["sheets"][0]["bbox"][0]
        moved = _shift(det["model"], dx)
        model += moved
        sh = det["sheets"][0]
        bb = sh["bbox"]
        sh["bbox"] = (bb[0] + dx, bb[1], bb[2] + dx, bb[3])
        sh["center"] = (sh["center"][0] + dx, sh["center"][1])
        sh["name"] = f"{len(sheets) + 1:02d} К-1 багана"
        sh["ops"] = moved
        sheets.append(sh)
        n = len(sheets)
        for k, s_ in enumerate(sheets):  # хуудасны дугаарыг шинэчилнэ
            for i, op in enumerate(s_["paper"]):
                if op[0] == "text" and re.fullmatch(r"\d+/\d+", str(op[2])):
                    s_["paper"][i] = op[:2] + (f"{k + 1}/{n}",) + op[3:]
        chk += det["checks"]
    res = {"model": model, "sheets": sheets, "sc": s, "types": types, "checks": chk}
    if elevations:      # өрөө бүрийн ханын дэлгээс (хэрэглэгч хүссэн үед)
        import jarvis_elev
        import jarvis_finish
        import jarvis_interior
        if plan.get("purpose", "house") in jarvis_finish.HOME:       # айл: тавилга, шал, тааз, залгуур, ус, чадал, дэлгээс бүгд
            import jarvis_house
            if plan.get("form"):                                  # пентхаус, 2 түвшний кондо: лифт, зогсоол
                import jarvis_lobby
                jarvis_lobby.append(res, plan, project, author)
            if plan.get("purpose", "house") == "house":          # 4 талын фасад, өнгөт фасад, дээврийн план
                import jarvis_facade
                import jarvis_section
                jarvis_section.append(res, plan, project, author)       # огтлол, зоорийн план: мансард, A-frame, зоорьтой, 3 давхар
                jarvis_facade.append(res, plan, project, author)
                if plan.get("tech"):
                    import jarvis_buildtech
                    jarvis_buildtech.append(res, plan, project, author)
            return jarvis_house.append(res, plan, s, project, author)
        if plan.get("light"):
            jarvis_interior.home_sheets(res, plan, s, project, author)
        jarvis_elev.append(res, plan, project=project, author=author)
    return res


def to_paper(ops, center, sc, view=VIEW):
    """Загварын үйлдлүүдийг хуудсан дээр (мм) яг 1:sc масштабаар буулгана. Харах цонх ажиллахгүй үед
    хуудсыг найдвартай гаргах зам: масштаб нь тооцоогоор баталгаатай. Хэмжээс бодит урт (DIMLFAC=sc) харуулна."""
    vc = ((view[0] + view[2]) / 2, (view[1] + view[3]) / 2)

    def t(p):
        return (round((p[0] - center[0]) / sc + vc[0], 3), round((p[1] - center[1]) / sc + vc[1], 3))
    out = []
    for o in ops:
        k = o[0]
        if k == "pline":
            op = o[:2] + ([t(p) for p in o[2]], o[3])
            if len(o) > 4 and o[4]:
                hl, pat, hs = o[4]
                op += ((hl, pat, hs / sc),)
            out.append(op)
        elif k == "line":
            op = o[:2] + (t(o[2]), t(o[3]))
            if len(o) > 4 and o[4]:
                op += (round(o[4] / sc, 3),)
            out.append(op)
        elif k == "arc":
            out.append(o[:2] + (t(o[2]), o[3] / sc) + o[4:])
        elif k == "circle":
            out.append(o[:2] + (t(o[2]), o[3] / sc))
        elif k == "ellipse":
            out.append(o[:2] + (t(o[2]), (o[3][0] / sc, o[3][1] / sc), o[4]))
        elif k == "text":
            out.append(o[:3] + (t(o[3]), round(o[4] / sc, 3)) + o[5:])
        elif k == "dim":
            tp = t(o[6]) if len(o) > 6 and o[6] else None
            out.append(("dim", o[1], t(o[2]), t(o[3]), t(o[4]), 1.0, tp, float(sc)))
    return out


def _shift(ops, dx):
    """Үйлдлүүдийг x тэнхлэгээр dx-ээр шилжүүлнэ."""
    def mv(p):
        return (p[0] + dx, p[1])
    out = []
    for o in ops:
        k = o[0]
        if k == "pline":
            out.append(o[:2] + ([mv(p) for p in o[2]],) + o[3:])
        elif k in ("line",):
            out.append(o[:2] + (mv(o[2]), mv(o[3])) + o[4:])
        elif k in ("arc", "circle", "ellipse"):
            out.append(o[:2] + (mv(o[2]),) + o[3:])
        elif k == "text":
            out.append(o[:3] + (mv(o[3]),) + o[4:])
        elif k == "dim":
            out.append(o[:2] + (mv(o[2]), mv(o[3]), mv(o[4])) + o[5:6] + ((mv(o[6]),) if len(o) > 6 and o[6] else ()))
        else:
            out.append(o)
    return out


def describe(res):
    n = {}
    for o in res["model"]:
        n[o[0]] = n.get(o[0], 0) + 1
    return (f"{len(res['sheets'])} хуудас, масштаб 1:{res['sc']}, {n.get('dim', 0)} хэмжээс, "
            f"{len(res['types'])} төрлийн хаалга/цонх")


# ---------- Автомат шалгалт ----------
HABITABLE = ("зочн", "унтлаг", "хүүхд", "гал тогоо", "ажлын", "хоолн", "zochn", "untlag", "huuhd", "gal togoo")
MIN_AREA = (("унтлаг", 9.0), ("хүүхд", 8.0), ("зочн", 14.0), ("гал тогоо", 6.0), ("угаалг", 2.5), ("ариун цэвр", 1.2))


def checks(plan, floors):
    """Зурсны дараах шалгалт. floors = [(Builder, rooms)]. [(status, нэр, тайлбар)] status: pass/warn/fail."""
    out = []

    def add(ok, name, detail, warn=False):
        out.append(("pass" if ok else ("warn" if warn else "fail"), name, detail))
    # 1. Өрөөнүүд талбайг бүрэн, давхцалгүй дүүргэсэн эсэх
    probs = []
    for i, lv in enumerate(plan["levels"]):
        rs = lv["rooms"]
        total = sum(r["w"] * r["d"] for r in rs)
        over = 0.0
        for k, r1 in enumerate(rs):
            for r2 in rs[k + 1:]:
                ox_ = min(r1["x"] + r1["w"], r2["x"] + r2["w"]) - max(r1["x"], r2["x"])
                oy_ = min(r1["y"] + r1["d"], r2["y"] + r2["d"]) - max(r1["y"], r2["y"])
                if ox_ > 0 and oy_ > 0:
                    over += ox_ * oy_
        gap = jarvis_plan.jarvis_form.area(plan) - (total - over)
        if over > 0.05:
            probs.append(f"{i + 1}-р давхарт өрөөнүүд {over:.1f} м² давхцсан")
        if gap > 0.05:
            probs.append(f"{i + 1}-р давхарт {gap:.1f} м² өрөөгүй хэсэг")
    add(not probs, "Өрөөнүүд талбайг бүрэн дүүргэсэн, давхцалгүй", "; ".join(probs[:3]) or "зөрүүгүй")
    # 2. Хэмжээсийн гинж нийлбэрээрээ тохирох
    bad = []
    for i, (B, _) in enumerate(floors):
        for side, length, rows in B.chains:
            first = rows[0]
            total = sum(b - a for a, b in zip(first, first[1:]))
            if first[0] == 0.0 and abs(total - length) > 1:
                bad.append(f"{i + 1}-р давхар, {jarvis_plan.SIDE_MN[side]} тал: {total:.0f} ≠ {length:.0f}")
            if abs(rows[-1][-1] - rows[-1][0] - length) > 1:
                bad.append(f"{i + 1}-р давхар, {jarvis_plan.SIDE_MN[side]} тал: нийт хэмжээ буруу")
    add(not bad, "Хэмжээсийн гинж нийт хэмжээтэй тэнцүү", "; ".join(bad[:3]) or "бүх тал тохирсон")
    # 3. Хаалганы нээгдэх талбай хоорондоо болон тавилгатай давхцахгүй
    hits = 0
    for B, _ in floors:
        dz = B.doorz
        for k, a in enumerate(dz):
            for b in dz[k + 1:]:
                if _overlap((a[0] + 30, a[1] + 30, a[2] - 30, a[3] - 30), b):
                    hits += 1
            for f in B.furn:
                if _overlap((a[0] + 30, a[1] + 30, a[2] - 30, a[3] - 30), f):
                    hits += 1
    add(hits == 0, "Хаалга нээгдэхэд саадгүй", f"{hits} газар мөргөлдөж байна" if hits else "мөргөлдөөн алга", warn=True)
    # 4. Нүхнүүд (цонх, хаалга) хоорондоо давхцахгүй, булангаас хол
    bad = []
    for i, lv in enumerate(plan["levels"]):
        for side in jarvis_plan.SIDES:
            ops = sorted((o["pos"], o["pos"] + o["width"]) for o in lv["openings"] if o["side"] == side)
            length = plan["w"] if side in ("front", "back") else plan["d"]
            for (a0, a1), (b0, b1) in zip(ops, ops[1:]):
                if b0 < a1 + 0.3:
                    bad.append(f"{i + 1}-р давхар, {jarvis_plan.SIDE_MN[side]} тал: нүхнүүд хэт ойр")
            for a0, a1 in ops:
                part = next(((p, q) for p, q, _k in jarvis_plan.jarvis_form.segments(plan, side) if p <= (a0 + a1) / 2 <= q), (0, length))
                if a0 < part[0] or a1 > part[1]:
                    bad.append(f"{i + 1}-р давхар, {jarvis_plan.SIDE_MN[side]} тал: жигүүрийн булантай давхцсан")
                t0, t1 = (side_t(plan, s) / 1000 for s in (("left", "right") if side in ("front", "back") else ("front", "back")))
                if a0 < t0 + 0.1 or a1 > length - t1 - 0.1:
                    bad.append(f"{i + 1}-р давхар, {jarvis_plan.SIDE_MN[side]} тал: булангийн ханатай давхцсан")
    add(not bad, "Цонх, хаалга давхцалгүй, булангаас зайтай", "; ".join(bad[:3]) or "зөв", warn=True)
    # 5. Амьдрах өрөө бүр цонхтой
    bad = []
    for i, lv in enumerate(plan["levels"]):
        for r in lv["rooms"]:
            if not any(_fold(h) in _fold(r["name"]) for h in HABITABLE):
                continue
            lit = False
            for o in lv["openings"]:
                if o["type"] != "window":
                    continue
                a, b = o["pos"], o["pos"] + o["width"]
                lit = lit or any(s == o["side"] and a < q and b > p for s, p, q in r.get("out") or ())
                if o["side"] == "front" and r["y"] < 0.01 and a < r["x"] + r["w"] and b > r["x"]:
                    lit = True
                if o["side"] == "back" and r["y"] + r["d"] > plan["d"] - 0.01 and a < r["x"] + r["w"] and b > r["x"]:
                    lit = True
                if o["side"] == "left" and r["x"] < 0.01 and a < r["y"] + r["d"] and b > r["y"]:
                    lit = True
                if o["side"] == "right" and r["x"] + r["w"] > plan["w"] - 0.01 and a < r["y"] + r["d"] and b > r["y"]:
                    lit = True
            if not lit:
                bad.append(f"{r['name']} ({i + 1}-р давхар)")
    add(not bad, "Амьдрах өрөө бүр цонхтой", ", ".join(bad[:4]) + " цонхгүй" if bad else "бүгд цонхтой")
    # 6. Өрөөний хамгийн бага талбай
    bad = []
    for B, rooms in floors:
        for num, name, area in rooms:
            for key, need in MIN_AREA:
                if _fold(key) in _fold(name) and area < need:
                    bad.append(f"{num} {name} {area:.1f} м² (< {need:g})")
    add(not bad, "Өрөөний талбай хангалттай", "; ".join(bad[:3]) or "бүгд хангалттай", warn=True)
    # 7. Гадна орох хаалга
    has_door = any(o["type"] == "door" for o in plan["levels"][0]["openings"])
    add(has_door, "1-р давхарт гадна орох хаалга бий", "бий" if has_door else "алга")
    # 8. Шат давхар бүрт ижил байрлалтай
    if len(plan["levels"]) > 1:
        pos = []
        for lv in plan["levels"]:
            st = [(r["x"], r["y"], r["w"], r["d"]) for r in lv["rooms"] if "шат" in _fold(r["name"])]
            pos.append(st[0] if st else None)
        same = all(p is not None and all(abs(a - b) < 0.05 for a, b in zip(p, pos[0])) for p in pos)
        add(same, "Шат давхар бүрт нэг байрлалд", "тохирсон" if same else "давхруудын шат зөрсөн")
    # 9. Өрөөний талбайн нийлбэр зөв (цэвэр ≤ нийт)
    for i, (B, rooms) in enumerate(floors):
        net = sum(a for _, _, a in rooms)
        gross = jarvis_plan.jarvis_form.area(plan)
        add(0 < net < gross, f"{i + 1}-р давхрын талбайн нийлбэр", f"цэвэр {net:.1f} м², барилгын {gross:.1f} м²")
    # 10. Өрөө бүр нэг хаалгатай (коридор, танхимаас бусад), бүх өрөөнд орж болно
    bad = []
    for i, lv in enumerate(plan["levels"]):
        links = jarvis_plan.door_links(lv, plan["w"], plan["d"])
        cnt = {}
        for a_, b_, _ in links:
            cnt[a_] = cnt.get(a_, 0) + 1
            cnt[b_] = cnt.get(b_, 0) + 1
        for x in jarvis_plan.passes(lv):        # аркаар орж болно
            cnt.setdefault(x[0], 1)
            cnt.setdefault(x[1], 1)
        for k, r in enumerate(lv["rooms"]):
            if jarvis_plan.is_circulation(r["name"]):
                continue
            if cnt.get(k, 0) == 0 and not (i == 0 and any(o["type"] == "door" for o in lv["openings"]) and len(lv["rooms"]) == 1):
                bad.append(f"{i + 1}-р давхрын {r['name']} руу орох хаалга алга")
            elif cnt.get(k, 0) > 2 and not (plan.get("purpose", "house") in jarvis_plan.ACCESS_PURPOSES and jarvis_plan.pass_cost(r["name"]) < 2):
                bad.append(f"{i + 1}-р давхрын {r['name']} {cnt[k]} хаалгатай")
    add(not bad, "Өрөө бүр нэг хаалгатай, бүх өрөөнд орж болно", "; ".join(bad[:4]) or "тийм")
    if plan.get("purpose") in jarvis_plan.PUBLIC_PURPOSES and any(len(lv["rooms"]) > 1 for lv in plan["levels"]):
        hard = jarvis_plan.access_problems(plan)
        add(not hard, "Орох хаалганаас өрөө бүрд хүрэх зам бий", "; ".join(hard[:3]) or "тийм")
    if plan.get("purpose", "house") in jarvis_plan.ACCESS_PURPOSES and any(len(lv["rooms"]) > 1 for lv in plan["levels"]):
        hard, soft = jarvis_plan.access_problems(plan), jarvis_plan.access_problems(plan, soft=True)
        add(not soft, "Орох хаалганаас өрөө бүр, шатанд хувийн өрөөгөөр дамжихгүй хүрнэ", "; ".join((hard or soft)[:3]) or "тийм", warn=not hard)
    if plan.get("purpose", "house") in ("house", "apartment"):
        bad = []
        for B, _ in floors:
            for rect, r, num, _a in getattr(B, "room_rects", []):
                if any(k in _fold(r["name"]) for k in ("ариун цэвр", "жорлон")) and not any(
                        it[0] in ("_toilet", "_stall") and _overlap(it[1], rect) for it in B.items):
                    bad.append(f"{num} {r['name']}: суултуур")
                elif "угаалг" in _fold(r["name"]) and "тасалгаа" not in _fold(r["name"]) and not any(
                        it[0] in ("_bath", "_shower") and _overlap(it[1], rect) for it in B.items):
                    bad.append(f"{num} {r['name']}: ванн, шүршүүр")
        add(not bad, "Нойтон өрөөний тоноглол багтсан", ", ".join(bad) + " багтсангүй" if bad else "тийм", warn=True)
    if len(plan["levels"]) > 1:      # шатны хаалга бүх давхарт нэг үзүүрт
        ends = []
        for li, lv in enumerate(plan["levels"]):
            r = next((r for r in lv["rooms"] if jarvis_plan.is_stair(r["name"])), None)
            for x, y in _stair_doors(plan, r, li=li) if r else ():
                ends.append((x / 1000 - r["x"] > r["w"] / 2) if r["w"] > r["d"] else (y / 1000 - r["y"] > r["d"] / 2))
        add(len(set(ends)) < 2, "Шатны хаалга бүх давхарт нэг үзүүрт", "тийм" if len(set(ends)) < 2 else "өөр үзүүрт байна: шатны нэг талын хаалга эргэх талбай руу гарна", warn=True)
    # 11. Бичгүүд (тэмдэг, дугаар, хэмжээсийн тоо, тэнхлэгийн тэмдэг) хоорондоо давхцаагүй
    hits = []
    for i, (B, rooms) in enumerate(floors):
        n = text_overlaps(B.ops)
        if n:
            hits.append(f"{i + 1}-р давхар: {len(n)} газар ({', '.join(n[:3])})")
    add(not hits, "Бичиг, тоо хоорондоо давхцаагүй", "; ".join(hits) or "давхцал алга", warn=True)
    return out


def text_boxes(ops):
    """Бичиг бүрийн ойролцоо хүрээ (загварын мм): [(бичиг, (x0, y0, x1, y1))]. Хүснэгт, штамп орохгүй."""
    out = []
    for o in ops:
        if o[0] == "text" and o[1] in ("A-ANNO-TEXT", "A-ANNO-SYMB", "A-GRID-IDEN"):
            s, (x, y), h = str(o[2]), o[3], o[4]
            w = len(s) * h * 0.62
            x0 = x if (len(o) > 5 and o[5] == "l") else x - w / 2
            out.append((s, (x0, y - h / 2, x0 + w, y + h / 2)))
        elif o[0] == "dim":
            p1, p2, tp = o[2], o[3], o[4]
            sc = o[5] if len(o) > 5 else 100
            s = f"{math.dist(p1, p2):.0f}"
            h, w = 2.5 * sc, len(s) * 2.5 * 0.62 * sc
            horiz = abs(p1[1] - p2[1]) < 1
            if len(o) > 6 and o[6]:
                c = o[6]
            elif horiz:
                c = ((p1[0] + p2[0]) / 2, tp[1] + 2.3 * sc)
            else:
                c = (tp[0] - 2.3 * sc, (p1[1] + p2[1]) / 2)
            if horiz:
                out.append((s, (c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2)))
            else:
                out.append((s, (c[0] - h / 2, c[1] - w / 2, c[0] + h / 2, c[1] + w / 2)))
    return out


def text_overlaps(ops):
    """Давхцсан бичгийн хосууд ("a/b")."""
    bx = text_boxes(ops)
    bad = []
    for i in range(len(bx)):
        for j in range(i + 1, len(bx)):
            a, b = bx[i][1], bx[j][1]
            ix = min(a[2], b[2]) - max(a[0], b[0])
            iy = min(a[3], b[3]) - max(a[1], b[1])
            if ix > 0 and iy > 0 and ix * iy > 0.15 * min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])):
                bad.append(f"{bx[i][0]}/{bx[j][0]}")
    return bad


def checks_text(res):
    mark = {"pass": "✅", "warn": "⚠️", "fail": "❌"}
    return "\n".join(f"{mark[s]} {n}: {d}" for s, n, d in res)


# ---------- Урьдчилсан зураг (PNG, AutoCAD-гүйгээр) ----------
_COLORS = {"A-WALL-HATCH": (110, 110, 110), "A-GRID": (190, 40, 40), "A-GRID-IDEN": (190, 40, 40), "A-DOOR": (200, 110, 0),
           "A-GLAZ": (0, 120, 200), "A-FURN": (130, 130, 130), "A-FLOR-SANT": (130, 130, 130), "A-ANNO-DIMS": (0, 130, 60),
           "I-WALL-WOOD": (176, 112, 48), "I-WALL-STON": (120, 128, 140), "I-WALL-ARTS": (150, 125, 100), "I-WALL-BAMB": (150, 150, 60), "I-WALL-SLAT": (165, 95, 40),
           "I-WALL-MARB": (140, 140, 155), "I-WALL-PLAS": (205, 180, 140), "I-WALL-DSGN": (150, 95, 45), "I-DECO": (150, 40, 70), "I-LITE-ACNT": (230, 130, 0), "I-LITE-LINE": (200, 90, 0), "I-CLNG-SLAT": (176, 112, 48), "I-LITE-COVE": (240, 175, 40), "I-FLOR-CRPT": (120, 120, 120), "I-FLOR-PARQ": (150, 115, 80), "P-SANR": (130, 80, 20), "P-DOMW-COLD": (0, 70, 200), "P-DOMW-HOTW": (210, 30, 30)}


def _font(size):
    from PIL import ImageFont
    for f in ("arial.ttf", "C:/Windows/Fonts/arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, max(6, int(size)))
        except Exception:
            continue
    return ImageFont.load_default()


def preview(res, path, px=4):
    """Бүх хуудсыг (A3) нэг PNG болгож зурна. AutoCAD-д зурахаас өмнө харуулахад."""
    from PIL import Image, ImageDraw
    W, H = A3
    pages = []
    for sh in res["sheets"]:
        im = Image.new("RGB", (int(W * px), int(H * px)), "white")
        d = ImageDraw.Draw(im)
        sc = sh["sc"]
        vx, vy = (VIEW[0] + VIEW[2]) / 2, (VIEW[1] + VIEW[3]) / 2
        cx, cy = sh["center"]

        def Tm(p):
            return (((p[0] - cx) / sc + vx) * px, (H - ((p[1] - cy) / sc + vy)) * px)

        def Tp(p):
            return (p[0] * px, (H - p[1]) * px)

        def lw(layer):
            return max(1, int(LAYERS.get(layer, (0, 25))[1] / 100 * px * 1.3))

        def paint(ops, T, scale):
            for o in ops:
                if o[0] == "pline" and len(o) > 4 and o[4]:
                    pts = [T(p) for p in o[2]]
                    if o[4][1] == "SOLID":
                        d.polygon(pts, fill=_COLORS.get(o[4][0], (0, 0, 0)))
                        continue
                    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                    x0, x1, y0, y1 = int(min(xs)), int(max(xs)) + 1, int(min(ys)), int(max(ys)) + 1
                    if x1 - x0 < 1 or y1 - y0 < 1:
                        continue
                    tile = Image.new("RGB", (x1 - x0, y1 - y0), "white")
                    td = ImageDraw.Draw(tile)
                    step = max(3, int(px * 0.9))
                    for k in range(-(y1 - y0), x1 - x0 + step, step):
                        td.line([(k, y1 - y0), (k + (y1 - y0), 0)], fill=(110, 110, 110), width=1)
                        if o[4][1] == "_USER_X":
                            td.line([(k, 0), (k + (y1 - y0), y1 - y0)], fill=(110, 110, 110), width=1)
                    mask = Image.new("L", tile.size, 0)
                    ImageDraw.Draw(mask).polygon([(p[0] - x0, p[1] - y0) for p in pts], fill=255)
                    im.paste(tile, (x0, y0), mask)
            for o in ops:
                c = _COLORS.get(o[1], (0, 0, 0))
                w = lw(o[1])
                if o[0] == "pline":
                    pts = [T(p) for p in o[2]]
                    d.line(pts + ([pts[0]] if o[3] else []), fill=c, width=w)
                elif o[0] == "line":
                    a, b = T(o[2]), T(o[3])
                    if o[1] == "A-GRID":
                        L = math.dist(a, b)
                        n = int(L / (px * 16)) + 1
                        for k in range(n):
                            for t0, t1 in ((0, 0.75), (0.84, 0.9)):
                                u0, u1 = (k + t0) / n, (k + t1) / n
                                d.line([(a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0),
                                        (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)], fill=c, width=w)
                    else:
                        d.line([a, b], fill=c, width=w)
                elif o[0] in ("arc", "circle"):
                    ctr, r = o[2], o[3]
                    a0, a1 = (o[4], o[5]) if o[0] == "arc" else (0, 2 * math.pi)
                    if a1 < a0:
                        a1 += 2 * math.pi
                    d.line([T((ctr[0] + r * math.cos(a0 + (a1 - a0) * k / 40), ctr[1] + r * math.sin(a0 + (a1 - a0) * k / 40)))
                            for k in range(41)], fill=c, width=w)
                elif o[0] == "ellipse":
                    ctr, mj, ra = o[2], o[3], o[4]
                    L, ang = math.hypot(*mj), math.atan2(mj[1], mj[0])
                    pts = []
                    for k in range(41):
                        t = 2 * math.pi * k / 40
                        x, y = L * math.cos(t), L * ra * math.sin(t)
                        pts.append(T((ctr[0] + x * math.cos(ang) - y * math.sin(ang), ctr[1] + x * math.sin(ang) + y * math.cos(ang))))
                    d.line(pts, fill=c, width=w)
                elif o[0] == "text":
                    d.text(T(o[3]), o[2], fill=c, font=_font(o[4] / scale * px * 1.25),
                           anchor="lm" if (len(o) > 5 and o[5] == "l") else "mm")
                elif o[0] == "dim":
                    p1, p2, tp = o[2], o[3], o[4]
                    horiz = abs(p1[1] - p2[1]) < 1
                    q1, q2 = ((p1[0], tp[1]), (p2[0], tp[1])) if horiz else ((tp[0], p1[1]), (tp[0], p2[1]))
                    for p, q in ((p1, q1), (p2, q2)):
                        s_ = 1 if (q[1] - p[1] if horiz else q[0] - p[0]) > 0 else -1
                        g = 2 * scale
                        if horiz:
                            d.line([T((p[0], p[1] + s_ * g)), T((q[0], q[1] + s_ * g))], fill=c, width=1)
                        else:
                            d.line([T((p[0] + s_ * g, p[1])), T((q[0] + s_ * g, q[1]))], fill=c, width=1)
                    d.line([T(q1), T(q2)], fill=c, width=1)
                    tk = 1.2 * scale
                    for q in (q1, q2):
                        d.line([T((q[0] - tk, q[1] - tk)), T((q[0] + tk, q[1] + tk))], fill=c, width=max(1, int(px * 0.5)))
                    f = _font(2.5 * px * 1.25)
                    label = f"{math.dist(p1, p2):.0f}"
                    tc = o[6] if len(o) > 6 and o[6] else None
                    if horiz:
                        d.text(T(tc or ((q1[0] + q2[0]) / 2, q1[1] + 1.6 * scale)), label, fill=c, font=f, anchor="mm")
                    else:
                        t = Image.new("RGBA", (int(px * 20), int(px * 5)), (0, 0, 0, 0))
                        ImageDraw.Draw(t).text((t.width / 2, t.height / 2), label, fill=c, font=f, anchor="mm")
                        t = t.rotate(90, expand=True)
                        pp = T(tc or (q1[0] - 1.6 * scale, (q1[1] + q2[1]) / 2))
                        im.paste(t, (int(pp[0] - t.width / 2), int(pp[1] - t.height / 2)), t)
        paint(res["model"], Tm, sc)
        a, b = Tp((VIEW[0], VIEW[3])), Tp((VIEW[2], VIEW[1]))
        mask = Image.new("L", im.size, 255)
        ImageDraw.Draw(mask).rectangle([a, b], fill=0)
        im.paste(Image.new("RGB", im.size, "white"), (0, 0), mask)
        paint(sh["paper"], Tp, 1)
        pages.append(im)
    out = Image.new("RGB", (pages[0].width, sum(p.height for p in pages) + 20 * (len(pages) - 1)), (200, 200, 200))
    y = 0
    for p in pages:
        out.paste(p, (0, y))
        y += p.height + 20
    out.save(str(path))
    return path
