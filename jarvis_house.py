"""JARVIS: айлын байшин, орон сууцны бүрэн иж бүрдэл (AutoCAD-д).

Давхар бүрийн планы дараа: тавилга, шал, тааз (гэрэл), залгуур ба унтраалга (бүлэг шугамтай), дараа нь гэрэлтүүлгийн шийдэл,
ус ба бохир, чадлын жагсаалт, өрөө бүрийн ханын дэлгээс, эхэнд нь зургийн жагсаалт, материал ба тавилгын түүвэр.
Тавилгын байрлал бүх хуудсанд нэг: jarvis_light.furniture_fn айлд энэ модулийн furniture-ийг өгдөг.
Цахилгаан, ус, бохирын эцсийн тооцоог эрх бүхий инженер хийж батална.
"""
import itertools
import math
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_arch as AR
import jarvis_catalog as CT
import jarvis_elev as EL
import jarvis_finish as FN
import jarvis_form as FM
import jarvis_furnedit as FE
import jarvis_interior as JI
import jarvis_wardrobe as WR
import jarvis_kitchen as KT
import jarvis_modern as MD
import jarvis_light as LT
import jarvis_mep as MEP
import jarvis_plan
import jarvis_tvwall as JT
import jarvis_walls as WD
import jarvis_window as WN

FULL = ("house", "apartment")          # тусад нь хэлээгүй ч бүрэн иж бүрдэл гардаг төрөл (ажилчдын байр: дэлгээс хүссэн үед)
PLAN_ONLY = ["зөвхөн план", "зөвхөн зохион байгуулалт", "план л ", "zuvhun plan", "zovhon plan", "zowhon plan", "zuwhun plan", "plan l ", "only plan"]
TABL = "A-ANNO-TABL"


# AI-аар айлын байшин төлөвлүүлэхэд нэмдэг шаардлага: тавилга, сантехник нь багтахаар
HINT = ("\nHouse rooms must hold real furniture: a bathroom (Угаалгын өрөө) with a toilet, basin and shower or bath needs at least 2.6 x 2.2 m "
        "(outer cell size), a guest WC at least 1.6 x 1.9 m, a kitchen with a dining table at least 3.6 m on its short side (or put the dining "
        "table in a living room of 24 m2 or more), a double bedroom at least 3.2 m on its short side. Every house needs at least one bathroom.")


def plan_only(command):
    """Хэрэглэгч зөвхөн план хүссэн эсэх."""
    c = (command or "").lower() + " "
    return any(w in c for w in PLAN_ONLY)


ISLE = ["арал", "арлыг", "арлаа", "aral!", "aralaa!", "araltai", "araliig", "aralyg", "arlig!", "arliig", "голын тавцан", "голд нь тавцан", "дунд нь тавцан", "дундаа тавцан",
        "goliin tavtsan", "gold ni tavtsan", "dund ni tavtsan", "dundaa tavtsan", "kitchen island"]
NO_ISLE = ["аралгүй", "aralgui", "aralgvi", "aralgu!"]


def island_request(c, has):
    """Нээлттэй зурагт: "gal togoond aral nem" бол True, "araliig has" бол False, өөр бол None. Арлын гэрэл, хөвөгч арал тааз, шинэ зураг энд хамаарахгүй."""
    if not has(ISLE + NO_ISLE) or has(["тааз", "taaz", "гэрэл", "gerel", "өнгө", "ongo", "ungu", "ongiig", "render", "рендер", "байшин зур", "baishin zur", "condo", "кондо", "зураад", "zuraad"]):
        return None
    if has(NO_ISLE + ["хас", "has!", "hasaa", "hasaarai", "hasaad", "hasaach", "авч хая", "avch haya", "устга", "ustga", "хэрэггүй", "hereggui"]):
        return False
    return True if has(["нэм", "nem", "оруул", "oruul", "тави", "tavi", "tavih", "хий", "hii", "болго", "bolgo", "зур", "zur"]) else None


def is_full(plan, command=""):
    """Энэ планд бүрэн иж бүрдэл гаргах эсэх. "зөвхөн план" гэвэл үгүй."""
    return plan.get("purpose", "house") in FULL and not plan_only(command)


# ---------- Тавилгын дүрс (u: ханын дагуу, v: ханаас) ----------
def _nightstand(L, D):
    return [("pl", PR._rect(0, 0, L, D)), ("circle", (L / 2, D / 2), 110)]


def _armchair(L, D):
    return [("pl", PR._rect(0, 0, L, D)), ("pl", PR._rect(0, 0, L, 200)), ("pl", PR._rect(0, 200, 160, D)), ("pl", PR._rect(L - 160, 200, L, D))]


def _bench(L, D):
    return [("pl", PR._rect(0, 0, L, D)), ("line", (0, D / 2), (L, D / 2))]


def _boiler(L, D):
    return [("pl", PR._rect(0, 0, L, D)), ("circle", (L / 2, D / 2), min(L, D) * 0.3), ("line", (0, D - 60), (L, D - 60))]


def _tank(L, D):
    return [("circle", (L / 2, D / 2), min(L, D) / 2 - 10), ("circle", (L / 2, D / 2), min(L, D) / 2 - 70)]


def _treadmill(L, D):
    return [("pl", PR._rect(0, 0, L, D)), ("pl", PR._rect(110, 350, L - 110, D - 60)), ("line", (0, 300), (L, 300))]


def _weights(L, D):
    return [("pl", PR._rect(0, 0, L, D))] + [("circle", (L * k / 6, D / 2), 90) for k in range(1, 6)] + [("line", (L / 6, D / 2), (L * 5 / 6, D / 2))]


def _mat(L, D):
    return [("pl", PR._rect(0, 0, L, D)), ("line", (120, 0), (120, D))]


def _island(L, D, r=300):
    """Арал: дугуй булантай тавцан. D=1300 бол 900 гүн, цаад талдаа барын сандалтай; D=800 бол сандалгүй. v=0 нь гал тогооны тал."""
    n, d = max(2, int(L // 600)), KT.island_top(D)
    top = [(u + r * math.cos(math.radians(a + 15 * k)), v + r * math.sin(math.radians(a + 15 * k)))
           for u, v, a in ((L - r, r, -90), (L - r, d - r, 0), (r, d - r, 90), (r, r, 180)) for k in range(7)] if r else PR._rect(0, 0, L, d)
    return [("pl", top), ("line", (0, 600), (L, 600))] + ([("circle", (L * (k + 0.5) / n, 1080), 180) for k in range(n)] if D > d else [])


def _island_square(L, D):
    return _island(L, D, 0)


_island_square.__name__ = "_island"                        # зураг, рендер, хэмжээнд ижил тавилга


def _washer(L, D):
    return [("pl", PR._rect(0, 0, L, D)), ("circle", (L / 2, D / 2), 190), ("line", (0, D - 60), (L, D - 60))]


NAMES = {
    "_bed": "Ор, матрастай", "_nightstand": "Орны шүүгээ", "_wardrobe": "Хувцасны шүүгээ, h=2100", "_sofa_set": "Буйдан, намхан ширээтэй",
    "_armchair": "Түшлэгтэй сандал", "_tv": "ТВ тавиур, дэлгэцтэй", "_kitchen": "Гал тогооны тавцан, плитатай", "_dining": "Хоолны ширээ, 6 сандалтай",
    "_desk": "Ажлын ширээ, сандалтай", "_bench": "Гутлын суудал, тавиуртай", "_treadmill": "Гүйлтийн зам", "_weights": "Гантель, штангны тавиур", "_mat": "Дасгалын дэвсгэр", "_boiler": "Халаалтын зуух", "_tank": "Ус халаагуур, босоо",
    "_washer": "Угаалгын машин", "_island": "Гал тогооны арал", "_shower": "Шүршүүрийн кабин", "_bath": "Угаалгын онгоц", "_car": "Машины зогсоол",
    "_pantry": "Өндөр шүүгээ, кофены нүхтэй",
}
JI.FURN_MN.update({k: v for k, v in NAMES.items() if k not in JI.FURN_MN})
SIZE = {"_sofa_set": lambda L, D: (L, D - 1000), "_dining": MD.table, "_island": lambda L, D: (L, KT.island_top(D))}


def size(name, L, D):
    """Түүвэрт бичих хэмжээ: сандлын зайгүй, зөвхөн тавилга нь."""
    return "Ø800" if name == "_round_table" else "{:.0f}x{:.0f}".format(*SIZE.get(name, lambda L, D: (L, D))(L, D))


# ---------- Байрлуулагч ----------
def _axis(rect, side):
    """(ханын урт, өрөөний гүн) тухайн ханаар."""
    w, d = rect[2] - rect[0], rect[3] - rect[1]
    return (w, d) if side in ("back", "front") else (d, w)


def _box(rect, side, s, L, D, off=0.0):
    x0, y0, x1, y1 = rect
    return {"back": (x0 + s, y1 - off - D, x0 + s + L, y1 - off), "front": (x0 + s, y0 + off, x0 + s + L, y0 + off + D),
            "left": (x0 + off, y0 + s, x0 + off + D, y0 + s + L), "right": (x1 - off - D, y0 + s, x1 - off, y0 + s + L)}[side]


def _landings(B, rect):
    """Хаалга бүрийн өмнөх чөлөөт зай энэ өрөөний талд (хаалга нөгөө тал руу нээгддэг байсан ч)."""
    r = next(q for q in B.plan_lv["rooms"] if q is B.now)
    nx0, ny0, _, _ = PR.net_rect(r, B.plan)
    ox, oy = rect[0] - nx0, rect[1] - ny0
    out = []
    for go, gc, ga, gb in jarvis_plan.interior_walls(B.plan_lv, B.plan["w"], B.plan["d"])[1]:
        c, a, b = gc * 1000, ga * 1000, gb * 1000
        q = (ox + a, oy + c - 900, ox + b, oy + c + 900) if go == "h" else (ox + c - 900, oy + a, ox + c + 900, oy + b)
        if PR._overlap(q, rect):
            out.append((max(q[0], rect[0]), max(q[1], rect[1]), min(q[2], rect[2]), min(q[3], rect[3])))
    return out


HIGH = {"_pantry": 2150, "_shelf": 1900, "_rack": 1900, "_wardrobe": 2100, "_fridge": 1850, "_kitchen": 2150, "_tv": 1550, "_boiler": 1450, "_tank": 1550, "_shower": 2000, "_toilet": 1200, "_basin": 1900, "_bath": 1000}      # налуу таазны доорх шаардлагатай өндөр, мм


class _Room:
    """Нэг өрөөний тавилгыг дарааллаар нь тавина: биет нь бие биетэй, хаалгатай, өмнөх ашиглах зайтай давхцахгүй."""

    def __init__(self, B, rect, room):
        self.B, self.rect = B, rect
        B.now = room
        self.doors = _landings(B, rect)
        self.hard = list(B.doorz) + list(B.keep) + self.doors      # бичгийн хүрээг оруулахгүй: масштабаас хамаарч тавилга өөрчлөгдөх ёсгүй
        self.solid, self.use, self.high = [], [], 900
        self.view = None                                 # буйдангаас ТВ хүртэлх харах зай (шинэ планд): ширээ, арал тавихгүй
        self.made = []                                   # хэрэглэгчийн засварт (jarvis_furnedit): тавилга бүр ямар зураас, зайтай
        nx0, ny0, _, _ = PR.net_rect(room, B.plan)
        li, (ox, oy), T = next(k for k, lv in enumerate(B.plan["levels"]) if lv is B.plan_lv), (rect[0] - nx0, rect[1] - ny0), PR.wall_t(B.plan)[0] / 1000
        self.low = (lambda q: 1000 * FM.lowest(B.plan, li, ((q[0] - ox) / 1000, (q[1] - oy) / 1000, (q[2] - ox) / 1000, (q[3] - oy) / 1000), T)) if FM.slope_sides(B.plan, li) else None

    def ok(self, box, use, tall):
        x0, y0, x1, y1 = self.rect
        if self.low and self.low(box) < self.high:        # налуу таазны доор багтахгүй
            return False
        return x0 - 1 <= box[0] and y0 - 1 <= box[1] and box[2] <= x1 + 1 and box[3] <= y1 + 1 and \
            x0 - 1 <= use[0] and y0 - 1 <= use[1] and use[2] <= x1 + 1 and use[3] <= y1 + 1 and \
            not any(PR._overlap(box, z) for z in self.hard + self.solid + self.use + (self.B.winz if tall else [])) and \
            not any(PR._overlap(use, z) for z in self.solid)

    def spots(self, L, D, clear, tall, sides=EL.ORDER, side_gap=0):
        """Боломжит байрлалууд: [(тал, s, хүрээ)]. clear: урдаа чөлөөтэй байх зай, side_gap: хоёр хажуудаа."""
        out = []
        for side in sides:
            along, depth = _axis(self.rect, side)
            n = int((along - L) // 100)
            if along < L or depth < D + clear:
                continue
            for s in sorted({0.0, along - L, (along - L) / 2} | {k * 100.0 for k in range(n + 1)}):
                box = _box(self.rect, side, s, L, D)
                use = _box(self.rect, side, s - side_gap, L + 2 * side_gap, D + clear)
                if self.ok(box, use, tall) and not (side_gap and any(PR._overlap(use, z) for z in self.B.doorz)):
                    out.append((side, s, box))
        return out

    def draw(self, side, box, fn, L, D, clear, layer="A-FURN"):
        """fn-ийн дүрсийг box дотор, side ханаас нь зурж, бүртгэнэ (jarvis_acadpro._place_items-ийн чиглэлтэй адил)."""
        B, (x0, y0, x1, y1) = self.B, box
        T = {"back": lambda u, v: (x1 - u, y1 - v), "front": lambda u, v: (x0 + u, y0 + v),
             "left": lambda u, v: (x0 + v, y0 + u), "right": lambda u, v: (x1 - v, y1 - u)}["front" if side == "center" else side]
        start = len(B.ops)
        for prim in MD.shape(B.plan, fn)(L, D):
            if prim[0] == "pl":
                B.pl(layer, [T(*p) for p in prim[1]])
            elif prim[0] == "line":
                B.line(layer, T(*prim[1]), T(*prim[2]))
            elif prim[0] == "circle":
                B.circle(layer, T(*prim[1]), prim[2])
        B.items.append((fn.__name__, box, L, D))
        B.sides[box] = side
        B.boxes.append(box)
        B.furn.append(box)
        self.solid.append(box)
        if side != "center" and clear:
            q = {"back": (x0, y0 - clear, x1, y0), "front": (x0, y1, x1, y1 + clear), "left": (x1, y0, x1 + clear, y1), "right": (x0 - clear, y0, x0, y1)}[side]
            self.use.append(q)
        self.made.append(dict(fn=fn, side=side, box=box, L=L, D=D, clear=clear, ops=B.ops[start:], item=B.items[-1], use=self.use[-1] if side != "center" and clear else None))
        return box

    def wall(self, fn, sizes, clear=600, score=None, side_gap=0, sides=EL.ORDER, window=True):
        """Хананд наасан тавилга: багтах хамгийн том хэмжээ, оноо хамгийн өндөр байр. (тал, хүрээ) эсвэл None. window: цонхны доор байж болох эсэх."""
        tall = not window or fn.__name__ in EL.TALL or fn is PR._bed
        for L, D in sizes:
            self.high = HIGH.get(fn.__name__, 900)
            got = self.spots(L, D, clear, tall, sides, side_gap)
            self.high = 900
            if got:
                side, _, box = max(got, key=lambda t: (score or self.corner)(*t))
                return side, self.draw(side, box, fn, L, D, clear)
        return None

    def corner(self, side, s, box):
        """Булан руу шахсан, хаалганаас хол."""
        along = _axis(self.rect, side)[0]
        L = (box[2] - box[0]) if side in ("back", "front") else (box[3] - box[1])
        return -min(s, along - L - s) / 1000 + 0.15 * self.from_door(box) - (0.6 if any(PR._overlap(box, w) for w in self.B.winz) else 0)

    def middle(self, side, s, box):
        along = _axis(self.rect, side)[0]
        L = (box[2] - box[0]) if side in ("back", "front") else (box[3] - box[1])
        return -abs(s + L / 2 - along / 2) / 1000 + 0.2 * self.from_door(box)

    def from_door(self, box):
        c = JI._center(box)
        return min([math.dist(c, JI._center(z)) for z in self.doors] or [3000]) / 1000

    def free(self, fn, sizes, want=None, fit=None, memo=None):
        """Чөлөөт байрлалтай (ширээ). want: ойр байх цэг. memo: өрөө өөрчлөгдөөгүй үед чөлөөт байруудыг дахин хайхгүй."""
        x0, y0, x1, y1 = self.rect
        want = want or ((x0 + x1) / 2, (y0 + y1) / 2)
        for L, D in sizes:
            got = memo.get((L, D)) if memo is not None else None
            if got is not None:
                got = [q for q in got if not fit or fit(q[1])]
                if got:
                    _, box, flat = min(got)
                    return self.draw("center" if flat else "left", box, fn, L, D, 0)
                continue
            got = []
            for w, d in {(L, D), (D, L)}:
                for i in range(int((x1 - x0 - w - 200) // 100) + 1):
                    for j in range(int((y1 - y0 - d - 200) // 100) + 1):
                        box = (x0 + 100 + i * 100, y0 + 100 + j * 100, x0 + 100 + i * 100 + w, y0 + 100 + j * 100 + d)      # ханын тавилга биш: дэлгээст орохгүй
                        if self.ok(box, box, False):
                            got.append((math.dist(JI._center(box), want), box, w == L))
            if memo is not None:
                memo[(L, D)] = got
            got = [q for q in got if not fit or fit(q[1])]
            if got:
                _, box, flat = min(got)
                return self.draw("center" if flat else "left", box, fn, L, D, 0)
        return None


# Хоолны ширээ (сандалтайгаа) бусад тавилга, хананаас: эхлээд чөлөөтэй гарц, багтахгүй бол шат шатаар ойртоно, мм
ROOMY = ((750, 500), (600, 400), (600, 250), (450, 150), (300, 100))


def _gaps(R, box):
    """(хамгийн ойрын тавилга хүртэл, хана хүртэл) зай, мм."""
    x0, y0, x1, y1 = R.rect
    far = lambda q: math.hypot(max(q[0] - box[2], box[0] - q[2], 0), max(q[1] - box[3], box[1] - q[3], 0))
    return min([far(q) for q in R.solid if q is not box] or [9e9]), min(box[0] - x0, box[1] - y0, x1 - box[2], y1 - box[3])


def _bought(plan, kind):
    """Дэлгүүрээс сонгосон буйдан, хоолны ширээний багцын (урт, гүн), сандал, намхан ширээтэйгээ; сонгоогүй бол None."""
    L, D = CT.dims(plan, kind) if (plan.get("products") or {}).get(kind) else (None, None)
    if not L or not D:
        return None
    return (L, D + 1000) if kind == "sofa" else (L + 900, D + 1100)


# Шинэ планд (eat) хоолны ширээ дугуй биш: 1800x900 6 хүнд, 1400x800, 1200x800 4 хүнд; L < D нь ижил ширээ, үзүүрийн 450 мм зайгүй; сүүлийн хоёрт сандал нь ширээн доогуураа орно
EAT = ((2700, 2000), (2300, 1900), (2100, 1900), (1400, 1900), (1200, 1900), (1200, 1700), (1200, 1500))


def _eat(plan, sizes=((2400, 1900),)):
    """Хоолны ширээний хэмжээнүүд: дэлгүүрийн ширээ байвал түүнийг түрүүлж үзнэ."""
    own = _bought(plan, "dtable")
    if plan.get("eat"):
        return ((own,) if own else ()) + (EAT if (2400, 1900) in sizes else EAT[1:])
    return (own, *(q for q in sizes if q != own)) if own and (2400, 1900) in sizes else sizes


_spots = {}              # ижил өрөөг хуудас бүрт дахин зурахад ширээний байрыг дахин хайхгүй: {өрөөний байдал: (хэмжээ, байр)}


def _table(R, want=None, sizes=((2400, 1900), (1700, 1700), (1500, 1500))):
    """Хоолны ширээ. Шинэ планд (roomy) сандлын ард гарц үлдэх байр, тийм байр байхгүй бол л жижиг зайтайг нь авна."""
    sizes, fn = _eat(R.B.plan, sizes), lambda L, D: PR._dining if L != D else JI._round_table
    if not R.B.plan.get("roomy"):
        return next((b for L, D in sizes for b in [R.free(fn(L, D), [(L, D)], want)] if b), None)
    X, Y = R.rect[:2]
    rel = lambda qs: tuple(tuple(round(v - (Y if k % 2 else X), 1) for k, v in enumerate(q)) for q in qs)
    key = None if R.low else (rel([R.rect]), rel(R.hard), rel(R.solid), rel(R.use), rel([want or JI._center(R.rect)]), sizes, any(q is R.view for q in R.use))
    if key in _spots:
        got = _spots[key]
        return got and R.draw(got[0], (got[1][0] + X, got[1][1] + Y, got[1][2] + X, got[1][3] + Y), fn(*got[2]), *got[2], 0)
    box = _find_table(R, want, sizes, fn)
    if key:
        if len(_spots) > 400:
            _spots.clear()
        _spots[key] = box and (R.B.sides[box], (box[0] - X, box[1] - Y, box[2] - X, box[3] - Y), R.B.items[-1][2:])
    return box


def _find_table(R, want, sizes, fn):
    steps = ROOMY + ((0, 0),)
    tries = [(a, b, L, D) for a, b in steps for L, D in sizes]
    if R.B.plan.get("eat"):         # үзүүртээ зайтай нь түрүүлж, нягт хувилбар дараа нь (дэлгүүрийн ширээ D >= 1800)
        tries = [(a, b, L, D) for some in (steps[:4], steps[4:]) for tight in (False, True) for a, b in some for L, D in sizes if (L < D) == tight and D >= 1800]
        tries += [(a, b, L, D) for a, b in steps for L, D in sizes if D < 1800]      # сандал нь шахмал: өөр юу ч багтахгүй үед л
    if not R.solid:                 # тусдаа хоолны өрөө: 6 хүний ширээг түрүүлж
        tries.sort(key=lambda t: sizes.index(t[2:]))
    view = [q for q in R.use if q is R.view]
    for clear in (True, False) if view else (True,):
        if not clear:                   # буйдан, ТВ хоёрын голоос өөр газар багтсангүй
            R.use[:] = [q for q in R.use if q is not R.view]
        memo, gaps = {}, {}
        for a, b, L, D in [t for t in tries if t[0] >= 300] if view and clear else tries:
            box = R.free(fn(L, D), [(L, D)], want, lambda q: (lambda g: g[0] >= a and g[1] >= b)(gaps.get(q) or gaps.setdefault(q, _gaps(R, q))), memo)
            if box:
                R.use += [] if clear else view
                return box
    R.use += view
    return None


def _seat_gap(R):
    """Хоолны ширээний сандлаас ойрын тавилга хүртэлх зай, мм; ширээгүй бол -1."""
    got = [m["box"] for m in R.made if m["fn"] in (PR._dining, JI._round_table)]
    return min(_gaps(R, b)[0] for b in got) if got else -1


def _extra(R, put):
    """Заавал биш тавилга (түшлэгтэй сандал, тавиур): шинэ планд хоолны сандлын гарцыг нарийсгавал тавихгүй."""
    save, gap = _Save(R), _seat_gap(R)
    put()
    if R.B.plan.get("roomy") and _seat_gap(R) < min(gap, 600):
        save.back()


def _dining_elsewhere(B):
    """Энэ давхарт хоолны ширээ багтах гал тогоо, хоолны өрөө бий эсэх (богино тал ≥ 3.1 м)."""
    for r in B.plan_lv["rooms"]:
        x0, y0, x1, y1 = PR.net_rect(r, B.plan)
        if any(k in PR._fold(r["name"]) for k in ("тогоо", "хоолн")) and min(x1 - x0, y1 - y0) >= 3100 and max(x1 - x0, y1 - y0) >= 3600:
            return True
    return any(it[0] in ("_dining", "_round_table") for it in B.items)


def _seating(R, found, table, opp):
    """Шинэ планд буйдан, ТВ, хоолны ширээг хамтад нь сонгоно: ТВ цонхгүй хананд, хоёрын дунд юу ч байхгүй, сандлын ард гарцтай."""
    picks, seen = [], set()
    for q in sorted(found, key=lambda q: q[0], reverse=True):
        key = (q[1], q[3], round(q[2][0] / 600), round(q[2][1] / 600))
        if key not in seen:
            seen.add(key)
            picks.append(q)
    groups = {}                        # хана, буйдангийн урт бүрээс хэдийг нь: нэг хананы ойролцоо байрууд бүх оролдлогыг эзлэхгүй
    for q in picks:
        groups.setdefault((q[1], q[3]), []).append(q)
    ends = lambda v: {id(q): q for q in (v[0], min(v, key=lambda q: q[2][:2]), max(v, key=lambda q: q[2][:2]))}.values()
    picks = sorted((q for v in groups.values() for q in ends(v)), key=lambda q: q[0], reverse=True)

    def put(q):
        _, side, box, L, tl, tv = q
        R.draw(side, box, PR._sofa_set, L, _deep(box, side), 300)
        R.draw(opp[side], tv, PR._tv, tl, 450, 500)
        flat = side in ("back", "front")
        lo, hi = (min(box[3], tv[3]), max(box[1], tv[1])) if flat else (min(box[2], tv[2]), max(box[0], tv[0]))
        R.view = (tv[0], lo, tv[2], hi) if flat else (lo, tv[1], hi, tv[3])
        R.use.append(R.view)
        t = table() if table else None
        return (bool(t), q[0][0], bool(t) and not PR._overlap(t, R.view), min(600, _seat_gap(R)) // 150)
    top = None
    for q in picks if table else picks[:1]:
        save = _Save(R)
        rank = put(q)
        if not table or rank == (True, True, True, 4):
            return q
        save.back()
        if top is None or rank > top[0]:
            top = (rank, q)
    put(top[1])
    return top[1]


def _deep(box, side):
    return box[3] - box[1] if side in ("back", "front") else box[2] - box[0]


def _living(R, area, family=False, away=None, table=None):
    """Буйдан ба ТВ нүүр тулж, нэг тэнхлэгт. away: энэ цэгээс (гал тогооны тавцан) хол байхыг илүүд үзнэ."""
    opp = {"back": "front", "front": "back", "left": "right", "right": "left"}
    art = ((R.B.plan.get("wallart") or {}).get("rooms") or {})
    wide = JT.WIDE if R.B.plan.get("solo") or art.get("living") in WD.SETS else ()      # ТВ ханын иж бүрдэл (jarvis_tvwall): урт тумба
    best, roomy, found = None, R.B.plan.get("roomy"), []
    own = _bought(R.B.plan, "sofa")
    for L, deep in ([own] if own else []) + [(2600, 1900), (2200, 1900), (1900, 1900)]:
        if found and own:                                # дэлгүүрийн буйдан багтсан бол ерөнхийг үзэхгүй
            break
        for side, s, box in R.spots(L, deep, 0, False):
            depth = _axis(R.rect, side)[1]
            for tl in (*wide, 1800, 1400):
                c = s + L / 2 - tl / 2
                along = _axis(R.rect, side)[0]
                if c < 0 or c + tl > along or depth < deep + 450 + 500:
                    continue
                tv = _box(R.rect, opp[side], c, tl, 450)
                if tl > 1800 and any(PR._overlap((tv[0] - 150, tv[1] - 150, tv[2] + 150, tv[3] + 150), z) for z in R.hard):
                    continue                                 # хаалганы хүрээнд тулахгүй
                if R.ok(tv, tv, False) and (not R.low or R.low(tv) >= HIGH["_tv"]) and not PR._overlap(tv, box):
                    window = any(PR._overlap(tv, w) for w in R.B.winz)
                    key = (L + tl) / 2000 + (min(tl, 3200) / 800 if wide else 0) + R.middle(side, s, box) - 1.5 * window - max(0, depth - 5200) / 1500 + (math.dist(JI._center(box), away) / 1000 if away else 0)
                    key = (bool(roomy) and not window, key)                  # шинэ планд чөлөөт хана байвал ТВ цонхыг халхлахгүй
                    found.append((key, side, box, L, tl, tv))
                    if best is None or key > best[0]:
                        best = found[-1]
        if best and not roomy:                           # шинэ планд богино буйдантай байруудыг ч харьцуулна
            break
    if roomy and area > 24 and not family and not table and not _dining_elsewhere(R.B):
        table = lambda: _table(R, JI._center(best[2]) if best else JI._center(R.rect))
    if best and roomy:
        best = _seating(R, found, table, opp)
    elif best:
        _, side, box, L, tl, tv = best
        R.draw(side, box, PR._sofa_set, L, _deep(box, side), 300)
        R.draw(opp[side], tv, PR._tv, tl, 450, 500)
    if best:
        box = best[2]
        if MD.on(R.B.plan):
            if area > 15:
                _extra(R, lambda: MD.chairs(R, best[1], box, _armchair, 2 if area > 30 else 1))
        elif area > 18:
            c = JI._center(box)
            _extra(R, lambda: R.wall(_armchair, [(800, 800)], 300, lambda s_, _, b: -math.dist(JI._center(b), c) / 1000))
    else:
        R.wall(PR._sofa_set, ([own] if own else []) + [(2200, 1900), (1900, 1900)], 0, R.middle)
        R.wall(PR._tv, [(1400, 450), (1200, 400)], 500, R.middle)
    if table and (not best or not roomy):
        table()
    if area > 24 and not family and not roomy and not _dining_elsewhere(R.B):
        c = JI._center(best[2]) if best else JI._center(R.rect)
        _table(R, c)
    if area > 14 and not (family and away and MD.on(R.B.plan)):      # нэгдсэн өрөөнд оронд нь агуулах, кофены шүүгээ
        _extra(R, lambda: R.wall(JI._shelf, [(1500, 400), (1200, 400), (900, 400)]))


def _bedroom(R, area, child):
    B = R.B
    if child:
        R.wall(PR._bed, [(1000, 2000), (900, 2000)], 400)
        R.wall(PR._desk, [(1200, 600)], 750, lambda side, s, b: R.corner(side, s, b) + 1.2 * any(PR._overlap(b, w) for w in B.winz))
        R.wall(PR._wardrobe, [(1500, 600), (1200, 600), (1000, 600)], 700)
        if area > 13:
            R.wall(JI._shelf, [(900, 350)])
        return
    for L, gap in ((1800, 600), (1600, 600), (1600, 500), (1400, 0)):
        got = R.spots(L, 2000, 600, True, side_gap=gap)
        if got:
            side, s, box = max(got, key=lambda t: R.middle(*t))
            R.draw(side, box, PR._bed, L, 2000, 600)
            for u in (s - 550, s + L + 50) if gap else ():
                q = _box(R.rect, side, u, 500, 400)
                if R.ok(q, q, False):
                    R.draw(side, q, _nightstand, 500, 400, 0)
            break
    else:                           # нарийн өрөө: хөлийн талын зайг 0.4 м болгож ганц хажуугаас нь ордог ор
        R.wall(PR._bed, [(1400, 2000), (1200, 2000), (900, 2000)], 400)
    R.wall(PR._wardrobe, [(2400, 600), (2000, 600), (1600, 600), (1200, 600), (900, 600)], 700)
    if area > 14:
        R.wall(PR._tv, [(1400, 400), (1200, 400)], 500, R.middle, window=False)
        if MD.on(B.plan):           # унших булан: цонхны гэрэлд ойр
            R.wall(_armchair, [(800, 800)], 500, lambda side, s, b: R.corner(side, s, b) - min([math.dist(JI._center(b), JI._center(w)) for w in B.winz] or [0]) / 700)


def _tall(R, side, box):
    """Өндөр (зуух, шилэн) шүүгээг планд тэмдэглэнэ: дэлгээс, рендертэй ижил."""
    x0, y0, x1, y1 = box
    L = max(x1 - x0, y1 - y0)
    head = {"back": (x1 - 600, y0, x1, y1), "front": (x0, y0, x0 + 600, y1), "left": (x0, y0, x1, y0 + 600), "right": (x0, y1 - 600, x1, y1)}[side]
    if L >= KT.TALL_L and not any(PR._overlap(head, w) for w in R.B.winz):
        a, b, c, d = head
        R.B.pl("A-FURN", PR._rect(a, b, c, d))
        R.B.line("A-FURN", (a, b), (c, d))


def _legacy_island(R, side, box):
    """v22.2-оос өмнөх дүрэм: хуучин зураг дахин зурахад тавилга нь өөрчлөгдөхгүй."""
    x0, y0, x1, y1 = box
    c = (x0 + x1) / 2 if side in ("back", "front") else (y0 + y1) / 2
    for L in (2400, 2100, 1800):
        q, use = _island_box(R, side, box, c - L / 2, L, 1300, 1100, 600)
        if R.ok(q, use, False) and _can_eat(R, [q]):
            return _draw_island(R, side, q, L, 1300)
    return None


def _island_box(R, side, box, u, L, D, gap, back):
    """(аралын хүрээ, цаад талын явах зайтай хүрээ). u: хана дагуух эхлэл (планы координат), gap: тавцангаас, back: аралын ард."""
    x0, y0, x1, y1 = box
    put = {"back": lambda p, q: (u, y0 - q, u + L, y0 - p), "front": lambda p, q: (u, y1 + p, u + L, y1 + q),
           "left": lambda p, q: (x1 + p, u, x1 + q, u + L), "right": lambda p, q: (x0 - q, u, x0 - p, u + L)}[side]
    return put(gap, gap + D), put(gap, gap + D + back)


def _can_eat(R, taken):
    """Арал тавьсны дараа ч энэ давхарт хоолны ширээ байх эсэх."""
    if any(it[0] in ("_dining", "_round_table") for it in R.B.items) or any("хоолн" in PR._fold(r["name"]) and r is not R.B.now for r in R.B.plan_lv["rooms"]):
        return True
    keep = R.solid
    R.solid = keep + taken
    try:
        return _fits_table(R)
    finally:
        R.solid = keep


def _draw_island(R, side, q, L, D):
    square = ((R.B.plan.get("tones") or {}).get("kitchen") or {}).get("island") == "square"
    return R.draw(side, q, _island_square if square else _island, L, D, 0)


# (хүрээний гүн, гал тогооны тавцангаас, цаана нь): эхлээд сандалтай, багтахгүй бол сандалгүй нарийн
ISLES = ((1300, 1100, 900), (1300, 1100, 600), (1300, 1000, 600), (800, 1100, 750), (800, 1000, 750))


def _put_island(R, side, box, deep=(1300, 800), eat=True):
    """Арал: гал тогооны тавцангийн өмнө, өрөөний голд. Тавцангаас ≥ 1.0 м, хажуугаар нь ≥ 0.9 м (нэг талд нь ≥ 0.6 м) зайтай.
    eat: хоолны ширээ энэ давхарт багтахгүй болох бол тавихгүй."""
    on = R.B.plan.get("isle")
    if on is None:
        return _legacy_island(R, side, box) if eat else None
    if not on:
        return None
    flat = side in ("back", "front")
    lo, hi = (R.rect[0], R.rect[2]) if flat else (R.rect[1], R.rect[3])
    a, b = (box[0], box[2]) if flat else (box[1], box[3])
    for D, gap, back in ISLES:
        if D not in deep:
            continue
        for L in ((3000, 2700) if hi - lo >= 6000 else ()) + (2400, 2100, 1800, 1500):
            for ends in (900, 600):
                spots = [u for u in (lo + 50.0 * k for k in range(int((hi - lo - L) // 50) + 1))
                         if min(u - lo, hi - u - L) >= ends and max(u - lo, hi - u - L) >= 900 and a - 300 <= u + L / 2 <= b + 300]
                for u in sorted(spots, key=lambda u: (abs(u + L / 2 - (a + b) / 2), u)):
                    q, use = _island_box(R, side, box, u, L, D, gap, back)
                    if R.ok(q, use, False) and (not eat or _can_eat(R, [q, use])):
                        R.use.append(use)
                        return _draw_island(R, side, q, L, D)
    return None


class _Save:
    """Өрөөний тавилгыг туршиж тавиад буцаах боломж."""

    def __init__(self, R):
        B = R.B
        self.R, self.lists = R, [(o, k, list(getattr(o, k))) for o, k in ((B, "ops"), (B, "items"), (B, "boxes"), (B, "furn"), (R, "solid"), (R, "use"), (R, "made"))]
        self.sides = dict(B.sides)

    def back(self):
        for o, k, v in self.lists:
            getattr(o, k)[:] = v
        self.R.B.sides.clear()
        self.R.B.sides.update(self.sides)


def _open_living(R, area, studio):
    """Байрны нэгдсэн зочны өрөө, гал тогоо. Том бол аралыг буйдангаас түрүүлж тавина; ингэснээр өөр тавилга хасагдах, жижгэрэх бол аралгүй."""
    save = _Save(R)
    _open_set(R, area, studio, ())
    if not R.B.plan.get("isle") or area <= 20:
        return
    need = _worth(R, save)
    if "_island" in need:
        return
    for deep in ((1300,), (800,)):
        save.back()
        _open_set(R, area, studio, deep)
        got = _worth(R, save)
        if "_island" in got and all(got.get(k, 0) >= v for k, v in need.items()):
            return
    save.back()
    _open_set(R, area, studio, ())


def _worth(R, save):
    """Энэ өрөөний гол тавилга: {нэр: урт}. Хоолны ширээ дугуй, тэгш өнцөгт аль нь ч болно, буйдан 2.2 м-ээс урт бол хангалттай."""
    out = {}
    for name, box, L, _ in R.B.items[len(save.lists[1][2]):]:
        if name in ("_dining", "_round_table"):
            out["table"] = 1 if not R.B.plan.get("roomy") else 1 + sum(g >= a for g in [_gaps(R, box)[0]] for a in (300, 450, 600))      # арал ширээг шахвал арлыг нь богиносгоно
        elif name == "_sofa_set":
            out[name] = min(L, 2200)
        elif name in ("_bed", "_wardrobe", "_island", "_kitchen", "_fridge", "_tv"):
            out[name] = 1 if name in ("_tv", "_island") else L
    if R.B.plan.get("roomy") and R.view:           # буйдан, ТВ-ийн хооронд юу ч саадгүй
        out["view"] = int(not any(q[0] not in ("_sofa_set", "_tv") and PR._overlap(q[1], R.view) for q in R.B.items[len(save.lists[1][2]):]))
    return out


def _open_set(R, area, studio, deep):
    """Тавцан, (арал), (студид ор), буйдан ба ТВ, хоолны ширээ; арал түрүүлж ороогүй бол үлдсэн зайд нь."""
    got = _kitchen(R, area, "гал тогоо", extras=False)
    isle = _put_island(R, *got, deep=deep, eat=False) if got and deep else None
    kit = JI._center(got[1]) if got else JI._center(R.rect)
    far = lambda side, s, b: math.dist(JI._center(b), kit) / 1000 + 0.5 * R.corner(side, s, b)      # гал тогооноос хол
    if studio:
        for L in (1600, 1400):
            if R.wall(PR._bed, [(L, 2000)], 500, far):
                break
        R.wall(PR._wardrobe, [(1600, 600), (1200, 600), (900, 600)], 600)
    c = [(a + b) / 2 for a, b in zip(kit, JI._center(R.rect))]
    if R.B.plan.get("roomy"):           # ширээ нь түшлэгтэй сандал, тавиураас түрүүлж чөлөөтэй байраа авна
        _living(R, area, family=True, away=kit, table=lambda: _table(R, c, ((2400, 1900), (1700, 1700), (1500, 1500)) if area > 20 else ((1700, 1700), (1500, 1500))))
    else:
        _living(R, area, family=True, away=kit)
        R.free(PR._dining, _eat(R.B.plan), c) if area > 20 else None
        if not any(it[0] == "_dining" and PR._overlap(it[1], R.rect) for it in R.B.items):
            R.free(JI._round_table, [(1700, 1700), (1500, 1500)], c)
    if got and not isle and area > 26:
        save, gap = _Save(R), _seat_gap(R)
        if _put_island(R, *got) and R.B.plan.get("roomy") and _seat_gap(R) < min(gap, 600):
            save.back()                 # арал хоолны сандалд тулна: аралгүй үлдээнэ
    _pantry_by(R, got)


def _pantry_by(R, got):
    """2026 оны гал тогоо: хөргөгч, тавцантай залгаа агуулах, кофены өндөр шүүгээ. Хоолны сандлын гарцыг нарийсгавал тавихгүй."""
    if got and MD.on(R.B.plan):
        near = [m["box"] for m in R.made if m["fn"] in (PR._kitchen, PR._fridge)]
        _extra(R, lambda: MD.pantry(R, got, near))


def _fits_table(R):
    x0, y0, x1, y1 = R.rect
    return any(R.ok(b, b, False) for L, D in (((1200, 1500), (1500, 1200)) if R.B.plan.get("eat") else ((2400, 1900), (1900, 2400), (1500, 1500))) for i in range(int((x1 - x0 - L - 200) // 200) + 1)
               for j in range(int((y1 - y0 - D - 200) // 200) + 1) for b in [(x0 + 100 + i * 200, y0 + 100 + j * 200, x0 + 100 + i * 200 + L, y0 + 100 + j * 200 + D)])


def _kitchen(R, area, name, extras=True):
    n, isle = PR._fold(name), None
    if "тогоо" in n or "кофе" in n or "togoo" in n:
        def hob(side, s, box):
            L = (box[2] - box[0]) if side in ("back", "front") else (box[3] - box[1])
            hi = side in ("back", "right")
            return _box(R.rect, side, s + (L * 0.28 if hi else L * 0.72) - 290, 580, 600)

        def under_window(q):
            return any(PR._overlap(hob(*q), w) for w in R.B.winz)

        def stove(side, s, box):       # плита цонхны доор орохгүй, хөргөгч зэргэлдээ нь багтана
            L = (box[2] - box[0]) if side in ("back", "front") else (box[3] - box[1])
            nxt = [_box(R.rect, side, u, 700, 700) for u in (s - 700, s + L)]
            room = any(R.ok(q, q, True) for q in nxt)
            return R.corner(side, s, box) - 4 * under_window((side, s, box)) + 1.5 * room
        longest = max(R.rect[2] - R.rect[0], R.rect[3] - R.rect[1])
        sizes = [L for L in (3600, 3000, 2700, 2400, 2100, 1800) if L <= longest - 700] or [1800]
        sizes = [L for L in sizes if any(not under_window(q) for q in R.spots(L, 600, 800, False))] or sizes
        got = R.wall(PR._kitchen, [(L, 600) for L in sizes + [1500, 1200]], 800, stove)
        near = JI._center(got[1]) if got else JI._center(R.rect)
        if got:
            _tall(R, *got)
        R.wall(PR._fridge, [(700, 700), (600, 600)], 700, lambda side, s, b: (bool(got) and side == got[0]) - math.dist(JI._center(b), near) / 1000)
        if not extras:
            return got
        save = _Save(R)
        isle = _put_island(R, *got) if got and area > 14 else None
    if area > 8.5 or "хоолн" in n:
        _table(R)
        if isle and R.B.plan.get("roomy") and _seat_gap(R) < 450:
            with_isle, lists = _seat_gap(R), _Save(R)
            save.back()
            _table(R)
            if _seat_gap(R) <= with_isle:
                lists.back()
    if ("тогоо" in n or "togoo" in n) and area > 9:
        _pantry_by(R, got)


def _under_slope(R, items, zones):
    """Налуу таазтай угаалгын өрөө: өндөр хэрэгслийг өндөр талд. Бүгд багтах хүртэл дарааллыг сольж, дараа нь өндрийн шаардлагыг сулруулна."""
    B = R.B
    lists = (B.ops, B.items, B.boxes, B.furn)
    size = [len(v) for v in lists]
    for k in (1.0, 0.85, 0.7, 0.6, 0.0):
        for order in itertools.permutations(items):
            B.under = lambda q, name: R.low(q) < (k if k == 0 or name != "_shower" else max(k, 0.95)) * HIGH.get(name, 900)
            got = PR._place_items(B, R.rect, order, zones)
            B.under = None
            if len(got) == len(items) or k == 0:
                return
            for v, n in zip(lists, size):
                del v[n:]
            for q in got:
                B.sides.pop(q, None)


def furniture(B, rect, room, door_zones):
    """floor_ops-ийн furniture_fn: айлын өрөөний төрлөөр, дараа нь хэрэглэгчийн засвар. True = тавьсан; үгүй бол jarvis_acadpro-ийн ердийн тавилга."""
    if room.get("beds"):
        return False
    R = _Room(B, rect, room)
    if not _furnish(B, R, rect, room, door_zones):
        return False
    FE.apply(R)
    return True


def _furnish(B, R, rect, room, door_zones):
    n = PR._fold(room["name"])
    has = lambda *ws: any(PR._fold(w) in n for w in ws)
    area = (rect[2] - rect[0]) * (rect[3] - rect[1]) / 1e6
    if any(PR._fold(w) in n for w in AR.WET):
        home = B.plan.get("purpose", "house") in FULL
        zones = [z for z in door_zones if not home or z not in B.winz]      # суултуур, угаалтуур цонхны доор байж болно
        items = PR._furniture_for(room["name"], 0, home)
        if R.low:
            _under_slope(R, items, zones + R.doors)
        else:
            PR._place_items(B, rect, items, zones + R.doors)
        R.solid += [b for b in B.furn if PR._overlap(b, rect)]
        if has("угаалг") and area > 4.5:
            R.wall(_washer, [(600, 600)], 600)
    elif has("гараж"):
        for _ in range(2 if min(rect[2] - rect[0], rect[3] - rect[1]) > 5400 else 1):
            R.free(PR._car, [(1800, 4500), (1700, 4100)])
    elif has("техник", "зуух", "бойлер"):
        R.wall(_boiler, [(600, 700)], 700)
        R.wall(_tank, [(600, 600)], 500)
        R.wall(JI._shelf, [(1200, 400), (900, 400)])
    elif has("хувцас"):
        for _ in range(2):
            R.wall(PR._wardrobe, [(L, 600) for L in (3000, 2400, 2000, 1600, 1200, 900)], 700)
    elif has("агуулах", "хадгал", "складын"):
        for _ in range(2 if area < 8 else 3):
            R.wall(JI._shelf, [(L, 450) for L in (2400, 1800, 1500, 1200, 900)], 700)
    elif has("үүдн", "тамбур", "холл"):
        R.wall(PR._wardrobe, [(1800, 600), (1500, 600), (1200, 600), (900, 600), (900, 450)], 700)
        R.wall(_bench, [(1000, 400), (800, 400), (600, 350)], 600)
    elif (B.plan.get("purpose") == "apartment" or B.plan.get("isle") is not None) and has("гал тогоо") and has("зочн"):
        _open_living(R, area, B.plan.get("purpose") == "apartment" and (not B.plan.get("solo") or has("студи")) and not any(jarvis_plan._kind(r["name"]) == "bed" for r in B.plan_lv["rooms"]))
    elif has("гал тогоо", "хоолн", "кофе", "gal togoo"):
        _kitchen(R, area, room["name"])
        if has("зочн"):
            _living(R, area)
    elif has("унтлаг", "мастер", "untlag", "хүүхд", "huuhd"):
        _bedroom(R, area, has("хүүхд", "huuhd"))
    elif has("зочн", "амрал", "гэр бүл", "zochn"):
        _living(R, area, has("гэр бүл"))
        eat = has("гэр бүл") or any(k in PR._fold(r["name"]) for r in B.plan_lv["rooms"] for k in ("хоолн", "тогоо") if k == "хоолн" or r["w"] * r["d"] > 11)
        if area > 30 and not eat and not any(m["fn"] in (PR._dining, JI._round_table) for m in R.made):      # _living аль хэдийн тавьсан бол хоёр дахийг тавихгүй
            R.free(PR._dining, _eat(R.B.plan))
    elif has("спорт", "фитнес"):
        for fn, ls, gap in ((_treadmill, [(800, 1900)], 600), (_weights, [(1500, 600), (1200, 600)], 1200), (_mat, [(1800, 700)], 0)):
            R.wall(fn, ls, gap)
    elif has("ажлын", "номын", "кабинет", "ajlin"):
        R.wall(PR._desk, [(1600, 700), (1400, 700), (1200, 600)], 900, lambda side, s, b: R.corner(side, s, b) + 1.0 * any(PR._overlap(b, w) for w in B.winz))
        R.wall(JI._shelf, [(1800, 400), (1200, 400), (900, 400)])
        if area > 10:
            R.wall(JI._couch, [(1800, 850), (1500, 800)], 500, R.middle)
    else:
        return False
    return True


# ---------- Цахилгааны бүлэг шугам ----------
DEDICATED = {"_washer": "hm_wash", "_tv": "hm_tv", "_kitchen": "hm_stove", "_fridge": "fridge"}       # тусдаа мөртэй хэрэгсэл
MEP.WATT.update({
    "hm_stove": ("Цахилгаан плита, зуух", 7000), "hm_hood": ("Гал тогооны утаа сорогч", 150), "hm_wash": ("Угаалгын машин", 2200),
    "hm_tv": ("Телевизор", 150), "hm_heat": ("Халаалтын зуухны автоматик, насос", 200),
})
SOCKETS_PER = 8          # нэг бүлэгт холбох залгуурын дээд тоо (таамаг, инженер батална)


def _floors(plan, sc=100):
    types, grid = PR.opening_types(plan), PR.shared_axes(plan)
    return [PR.floor_ops(plan, i, sc, types, grid=grid, furniture_fn=LT.furniture_fn(plan), tables=False)[0] for i in range(len(plan["levels"]))]


def _under(plan):
    """Зоорийн давхрын тавилгатай зураг, зоорьгүй бол []."""
    return _floors(FM.basement(plan)) if plan.get("basement") else []


def whole(plan):
    """Цахилгаан, усны тооцооны бүх давхар доороос дээш: зоорь, дараа нь 1, 2-р давхар. Зоорийн планаас дуудахад ч бүтэн байшинг авна."""
    plan = plan.get("main") or plan
    return plan, _under(plan) + _floors(plan)


def _floor_names(floors, short="давхар"):
    """Давхар бүрийн нэр: ["Зоорь", "1-р давхар", ...]; ганц давхарт [""]."""
    if len(floors) < 2:
        return [""]
    down = "floor_z" in floors[0].plan
    return ["зоорь" if down and not k else f"{k + (0 if down else 1)}-р {short}" for k in range(len(floors))]


def _in(B, rect):
    return [q[0] for q in B.items if PR._overlap(q[1], rect)]


def rooms_power(plan, floors):
    """Өрөө бүрийн цахилгаан: [{'level','num','kind','sockets','light','items'}] (шат, коридорыг оруулаад)."""
    lit = {(p is not plan, r["level"], r["idx"]): sum(LT.FIX[c][1] for c, *_ in r["fix"]) + sum(LT.FIX[c][1] * math.dist(q[:2], q[2:]) / 1000 for c, _, *q in r["strips"])
           for p in [plan] + [B.plan for B in floors if "floor_z" in B.plan] for r in LT.design(p)} if plan.get("light") else {}
    out, down = [], bool(floors) and "floor_z" in floors[0].plan
    for li, B in enumerate(floors):
        for idx, (rect, r, num, _) in enumerate(B.room_rects):
            kind, items = EL._kind(r["name"]), _in(B, rect)
            dev = EL.devices(EL.room_walls(B, B.plan, B.plan_lv, idx, rect), kind)
            n = sum(1 for *_, what in dev if what == "socket") - sum(items.count(k) for k in EL.POINTS)
            w = lit[(down and not li, 0 if down and not li else li - down, idx)] if lit else (10 if kind in ("wc", "server") else 36 * len(LT.panel_spots(rect, kind)))
            out.append({"level": li, "num": num, "kind": kind, "sockets": max(0, n), "light": w, "items": items})
    return out


def heater(rows):
    """Ус халаагуурын байрлах өрөө: зурсан бол тэнд, үгүй бол эхний ариун цэвэр. (өрөө, зурсан эсэх)"""
    drawn = next((r for r in rows if "_tank" in r["items"]), None)
    return (drawn or next((r for r in rows if r["kind"] == "wc"), None)), bool(drawn)


def home_loads(plan, floors):
    """jarvis_mep.loads-ийн айлын хувилбар: зурсан тавилга, залгуур, гэрлээс. [(түлхүүр, өрөөнүүд, тоо)]"""
    n = {}

    def add(key, num, k=1):
        if k:
            n.setdefault(key, [0, []])
            n[key][0] += k
            if num not in n[key][1]:
                n[key][1].append(num)
    rows = rooms_power(plan, floors)
    for r in rows:
        if "_kitchen" in r["items"]:
            for k in ("hm_stove", "hm_hood", "kettle", "micro"):
                add(k, r["num"])
            add("coffee", r["num"], r["items"].count("_pantry"))
        else:
            add("outlet", r["num"], r["sockets"])
        for item, key in (("_fridge", "fridge"), ("_washer", "hm_wash"), ("_tv", "hm_tv"), ("_boiler", "hm_heat")):
            add(key, r["num"], r["items"].count(item))
        if not plan.get("light"):
            add(*(("spot", r["num"], 1) if r["kind"] in ("wc", "server") else ("panel", r["num"], round(r["light"] / 36))))
    at, _ = heater(rows)
    if at:
        add("boiler", at["num"])
    if plan.get("light"):
        for room in LT.design(plan) + (LT.design(FM.basement(plan)) if plan.get("basement") else []):
            for k, q in LT.counts([room]).items():
                add("panel" if k == "ГЛ" else "lt_" + k, room["num"], q)
        for k in LT.LINEAR:
            if "lt_" + k in n:
                n["lt_" + k][0] = math.ceil(n["lt_" + k][0] - 1e-6)
    return [(k, ", ".join(n[k][1]), n[k][0]) for k in MEP.WATT if k in n]


def circuits(plan, floors):
    """Бүлэг шугам: [{'name', 'w', 'rooms': [№], 'what': 'light'|'socket'|'own'}]. Залгуурын план ба чадлын жагсаалтад нэг дугаар."""
    rows, W = rooms_power(plan, floors), lambda k: MEP.WATT[k][1]
    names, brief = ([", " + s if s else "" for s in _floor_names(floors, t)] for t in ("давхар", "дав."))
    out = []

    def put(name, w, rooms, what):
        if w and rooms:
            out.append({"name": name, "w": w, "rooms": rooms, "what": what})
    for li in range(len(floors)):
        own = [r for r in rows if r["level"] == li]
        cur, w = [], 0
        for r in own:
            if cur and w + r["light"] > MEP.GROUP_W:
                put("Гэрэл" + names[li], w, cur, "light")
                cur, w = [], 0
            cur, w = cur + [r["num"]], w + r["light"]
        put("Гэрэл" + names[li], w, cur, "light")
    for li in range(len(floors)):
        cur, k, tv = [], 0, 0
        name = "Залгуур" + brief[li]
        for r in rows:
            q = r["sockets"] + r["items"].count("_tv")
            if r["level"] != li or r["kind"] == "wc" or "_kitchen" in r["items"] or not q:
                continue
            if cur and k + q > SOCKETS_PER:
                put(f"{name} ({k} ш)", k * W("outlet"), cur, "socket")
                cur, k = [], 0
            cur, k = cur + [r["num"]], k + q
        put(f"{name} ({k} ш)", k * W("outlet"), cur, "socket")
    for r in rows:
        if "_kitchen" in r["items"]:
            put("Плита, зуух", W("hm_stove"), [r["num"]], "own")
            put("Тавцангийн залгуур, УЗО", W("kettle") + W("micro"), [r["num"]], "socket")
            put("Кофены булан, УЗО", W("coffee") * r["items"].count("_pantry"), [r["num"]], "own")
            put("Хөргөгч, утаа сорогч", W("fridge") * r["items"].count("_fridge") + W("hm_hood"), [r["num"]], "own")
    for r in rows:
        if r["kind"] == "wc" and r["sockets"]:
            put("Ариун цэврийн залгуур, УЗО", r["sockets"] * W("outlet"), [r["num"]], "socket")
        if "_washer" in r["items"]:
            put("Угаалгын машин, УЗО", W("hm_wash"), [r["num"]], "own")
        if "_boiler" in r["items"]:
            put("Халаалтын зуух, насос", W("hm_heat"), [r["num"]], "own")
    at, _ = heater(rows)
    if at:
        put("Ус халаагуур, УЗО", W("boiler"), [at["num"]], "own")
    return out


def groups(plan, floors):
    """jarvis_mep.power_sheets-ийн хүснэгтэд: [(нэр ба өрөөнүүд, Вт, А)]."""
    out = []
    for c in circuits(plan, floors):
        three = c["w"] >= 5000
        rooms = "" if len(c["rooms"]) > 3 or c["what"] == "light" else ": " + ", ".join(c["rooms"])
        out.append((c["name"] + rooms + (", 3ф" if three else ""), c["w"], c["w"] / ((math.sqrt(3) * 400 if three else 230) * MEP.COS)))
    return out


# ---------- Хуудсууд ----------
def _spot(B, rect, w, h, near):
    """Өрөөн доторх бичгийн чөлөөт байр: (төв, хүрээ, давхцал)."""
    best = None
    for i in range(25):
        for j in range(25):
            c = (rect[0] + w / 2 + 40 + (rect[2] - rect[0] - w - 80) * i / 24, rect[1] + h / 2 + 40 + (rect[3] - rect[1] - h - 80) * j / 24)
            box = (c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2)
            key = (sum(PR._overlap(box, b) for b in list(B.boxes) + list(B.doorz)), math.dist(c, near))
            if best is None or key < best[0]:
                best = (key, c, box)
    return best[1], best[2], best[0][0]


def item_rows(B):
    """Нэг давхрын тавилга: [(дугаар, нэр, хэмжээ, тоо, [хүрээ])], ижил нэр, хэмжээтэйг нэг дугаараар."""
    out = {}
    for name, box, L, D in B.items:
        code = JI.home_code(getattr(B, "plan", None) or {}, name, size(name, L, D))
        text = code + (WR.label(getattr(B, "plan", None), name, L, D) or JI.FURN_MN.get(name, name.strip("_")))
        out.setdefault((text.replace("Зууван", "Хоолны") if code else text, size(name, L, D)), []).append(box)
    return [(str(i + 1), n, s, str(len(q)), q) for i, ((n, s), q) in enumerate(out.items())]


def _furn_overlay(B, P, rects, door_zones):
    for no, _, _, _, boxes in item_rows(B):
        for b in boxes:
            w, h = B.h(1.5 * len(no) + 0.8), B.h(2.6)
            spots = [(JI._center(b)[0] + dx * (b[2] - b[0]), JI._center(b)[1] + dy * (b[3] - b[1])) for dx, dy in
                     ((0, 0), (0, 0.25), (0, -0.25), (0.25, 0), (-0.25, 0), (0.3, 0.3), (-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3))]
            boxed = lambda c: (c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2)
            texts = [t for _, t in PR.text_boxes(B.ops)]
            q = next((c for c in spots if not any(PR._overlap(boxed(c), t) for t in texts)), spots[0])      # өрөөний дугаар дээр биш
            B.pl("A-ANNO-SYMB", PR._rect(q[0] - w / 2, q[1] - h / 2, q[0] + w / 2, q[1] + h / 2), hatch=None)
            B.text("A-ANNO-TEXT", no, q, 2.0)


def _power_overlay(B, P, rects, door_zones):
    plan = B.plan
    JI._power(B, P, rects, door_zones)
    for idx, (rect, r, num, _) in enumerate(rects):
        for side, u, z, what in EL.devices(EL.room_walls(B, plan, B.plan_lv, idx, rect), JI._kind(r["name"])):
            p = EL.world(rect, side, u)
            B.boxes.append((p[0] - 130, p[1] - 130, p[0] + 130, p[1] + 130))
    li = next(i for i, v in enumerate(plan["levels"]) if v is B.plan_lv)
    if li == 0 and "main" not in plan:
        _board(B, rects)
    own = {}
    for i, c in enumerate(circuits(*whole(plan))):
        if c["what"] != "light":
            for num in c["rooms"]:
                own.setdefault(num, []).append(str(i + 1))
    for rect, r, num, _ in rects:
        if num in own:
            s = "Гр. " + ", ".join(own[num])
            c, box, hit = _spot(B, rect, B.h(len(s) * 1.45), B.h(3), JI._center(rect))
            if hit:            # багтахгүй жижиг өрөө: групп нь баруун талын хүснэгтэд өрөөний дугаартай бий
                continue
            B.boxes.append(box)
            B.text("I-ELEC", s, c, 2.0)


def _board(B, rects):
    """Хуваарилах самбар: гадна орох хаалгатай өрөөний хананд, хаалга, өндөр тавилгагүй хэсэгт."""
    def entry(r):
        return any(o["type"] == "door" and s == o["side"] and a <= o["pos"] + o["width"] / 2 <= b
                   for o in B.plan_lv["openings"] for s, a, b in jarvis_plan._outer_sides(r, B.plan["w"], B.plan["d"]))
    # орох хэсэгт багтахгүй бол коридор, техникийн өрөөнд
    order = [i for i, q in enumerate(rects) if entry(q[1])]
    order += [i for i, q in enumerate(rects) if i not in order and "шат" not in PR._fold(q[1]["name"]) and
              (jarvis_plan.is_circulation(q[1]["name"]) or "техник" in PR._fold(q[1]["name"]))]
    for idx in order:
        rect = rects[idx][0]
        for side, w in EL.room_walls(B, B.plan, B.plan_lv, idx, rect).items():
            for u in range(300, int(w["L"]) - 300, 100):
                p, q = EL.world(rect, side, u - 200, 0), EL.world(rect, side, u + 200, 150)
                box = (min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1]))
                if any(PR._overlap(box, b) for b in list(B.boxes) + list(B.doorz)) or \
                        any(a < u + 250 and b > u - 250 for _, a, b in w["open"]):
                    continue
                B.pl("I-ELEC", PR._rect(*box), hatch=("I-ELEC", "SOLID", 1))
                B.boxes.append(box)
                c, tb, _ = _spot(B, rect, B.h(6), B.h(3), JI._center(box))
                B.boxes.append(tb)
                B.text("I-ELEC", "ХС-1", c, 2.0)
                return


def _side_tables(B, tables, notes=()):
    """Хүснэгтүүд: зургийн баруун талд багтвал тэнд, үгүй бол доор нь зэрэгцүүлж. tables: [(гарчиг, баганууд, мөрүүд)]."""
    bb = PR._bbox(B.ops)
    wide = max(sum(w for _, w in cols) for _, cols, _ in tables)
    if (bb[2] - bb[0]) / B.sc + 6 + wide <= PR.VIEW[2] - PR.VIEW[0] - 10:
        x, y = bb[2] + B.h(6), bb[3] - B.h(6)
        total = sum(len(rows) + 1 for *_, rows in tables)
        rh = min(6.5, max(4.4, (PR.VIEW[3] - PR.VIEW[1] - 20 - 11 * len(tables) - 5 * len(notes)) / max(1, total)))
        for title, cols, rows in tables:
            y = PR._table(B, x, y, title, cols, rows, row_mm=rh) - B.h(11)
        for i, t in enumerate(notes):
            B.text(TABL, t, (x, y + B.h(6 - 5 * i)), 2.2, "l")
        return
    x, y = bb[0] + B.h(4), bb[1] - B.h(10)
    for title, cols, rows in tables:
        for k in range(0, max(1, len(rows)), 9):                   # урт жагсаалтыг баганаар
            PR._table(B, x, y, title if not k else "Үргэлжлэл", cols, rows[k:k + 9], row_mm=4.7)
            x += B.h(sum(w for _, w in cols) + 5)
    for i, t in enumerate(notes):
        B.text(TABL, t, (x, y - B.h(3 + 5 * i)), 2.2, "l")


def _tables(B, key, rooms, fin, plan):
    names = [(n, nm, f"{a:.1f}") for n, nm, a in rooms]
    if key == "furniture":
        _side_tables(B, [("Тавилга, тоноглол", [("№", 9), ("Нэр", 62), ("Хэмжээ, мм", 24), ("Тоо", 11)], [r[:4] for r in item_rows(B)]),
                         ("Өрөөний экспликаци", [("№", 12), ("Өрөөний нэр", 62), ("м²", 16)], names)],
                     ["Дөрвөлжин доторх тоо: тавилгын №."])
    elif key == "power":
        rows = [("Гр. " + str(i + 1), c["name"], ", ".join(c["rooms"]) if len(c["rooms"]) < 6 else f"{c['rooms'][0]} - {c['rooms'][-1]}")
                for i, c in enumerate(circuits(*whole(plan))) if set(c["rooms"]) & {n for n, *_ in rooms}]
        _side_tables(B, [("Тэмдэглэгээ", [("Тэмдэг", 16), ("Тайлбар", 92)],
                          [("○", f"Залгуур 230В, h={EL.SOCKET_Z} (тавцан {EL.COUNTER_Z}, ор {EL.BED_Z})"), ("□", f"Унтраалга, h={EL.SWITCH_Z}"),
                           ("ХС-1", "Хуваарилах самбар (автомат, УЗО), h=1500")]),
                         ("Бүлэг шугам, энэ давхарт", [("Групп", 16), ("Хэрэглэгч", 60), ("Өрөө №", 32)], rows)],
                     ["Гэрэлтүүлгийн цэгүүд таазны хуудсанд.", "Кабель, автоматыг цахилгааны инженер тооцож батална."])
    else:
        JI._legend(B, key, rooms, fin, plan)


SHEETS = [("furniture", "Тавилгын байгуулалт", "тавилга", _furn_overlay), ("floor", "Шалны байгуулалт", "шал", JI._floor),
          ("ceiling", "Таазны байгуулалт", "тааз, гэрэл", JI._ceiling), ("power", "Залгуурын байгуулалт", "залгуур", _power_overlay)]


def _fits(B):
    bb = PR._bbox(B.ops)
    return (bb[2] - bb[0]) / B.sc <= PR.VIEW[2] - PR.VIEW[0] - 4 and (bb[3] - bb[1]) / B.sc <= PR.VIEW[3] - PR.VIEW[1] - 4


def append(res, plan, sc, project, author="JARVIS"):
    """Планы хуудсуудын ард айлын бүрэн иж бүрдлийг, урд нь зургийн жагсаалт, түүврийг нэмнэ."""
    types, grid = PR.opening_types(plan), PR.shared_axes(plan)
    style = plan.get("style") if plan.get("style") in JI.FINISH else AR.DEFAULT_STYLE
    import jarvis_scheme
    fin = jarvis_scheme.finish(plan, JI.FINISH.get(style, JI.FINISH["scandinavian"]))
    furn = LT.furniture_fn(plan)
    floors, under = _floors(plan), FM.basement(plan)
    many, every = len(floors) > 1, whole(plan)[1]
    pages = [(plan, li, f"{li + 1}-р давхрын " if many or under else "") for li in range(len(floors))] + ([(under, 0, "Зоорийн ")] if under else [])
    made, x = [], EL.right_edge(res) + 15000
    for key, title, short, overlay in SHEETS:
        for pl, li, which in pages:
            name = which + short if which else title       # штампын нүдэнд багтах урт
            ffn = LT.reserve(pl) if key == "ceiling" and plan.get("light") else furn
            for s in [v for v in PR.SCALES if v >= sc] or [sc]:
                B, rooms = PR.floor_ops(pl, li, s, types, ox=x + 40 * s, title=name, grid=PR.shared_axes(pl) if pl is under else grid, furnish=key != "floor" and (key != "ceiling" or bool(plan.get("light"))),
                                        furniture_fn=ffn, overlay=overlay, tables=False)
                _tables(B, key, rooms, fin, pl)
                if _fits(B):
                    break
            bb = PR._bbox(B.ops)
            made.append((name, B, ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), s))
            x = max(bb[2], (bb[0] + bb[2]) / 2 + (PR.VIEW[2] - PR.VIEW[0]) / 2 * s) + 15000
    for make in (lambda q: WN.sheets(plan, q), lambda q: LT.sheets(plan, q), lambda q: MEP.water_sheets(plan, every, q), lambda q: MEP.power_sheets(plan, every, None, q)):
        got = make(x)
        made += got
        if got:
            x = max(c[0] + (PR.VIEW[2] - PR.VIEW[0]) / 2 * s for _, _, c, s in got) + 15000
    for title, D, center, s in made:
        scale = "-" if title.startswith("Чадлын") else f"1:{s}"
        info = {"project": project, "sheet_title": title, "scale": scale, "sheet": "1/1", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        clean = re.sub(r"[^\w ,-]", "", title)
        res["sheets"].append({"name": f"01 {clean}"[:30], "center": center, "sc": s, "paper": PR.title_block(info), "bbox": PR._bbox(D.ops),
                              "ops": D.ops, "scale": scale})
        res["model"] = res["model"] + D.ops
        bad = PR.text_overlaps(D.ops)
        if bad:
            res["checks"].append(("warn", title, f"{len(bad)} бичиг ойрхон ({', '.join(bad[:2])})"))
    if plan.get("light"):
        res["checks"] += LT.check(plan, LT.design(plan))
    res["checks"] += checks(plan, every)
    EL.append(res, plan, furn, fin[2], project=project, author=author)
    res["seats"] = 0
    return JI._front_sheets(res, plan, fin, [(B, None) for B in every], project, author)


# ---------- Шалгалт ----------
NEED = (("унтлаг", ("_bed", "_wardrobe")), ("хүүхд", ("_bed",)), ("гал тогоо", ("_kitchen", "_fridge")), ("угаалг", ("_basin",)), ("ариун цэвр", ("_toilet", "_basin")),
        ("зочн", ("_sofa_set",)), ("ажлын", ("_desk",)))


def checks(plan, floors):
    """[(төлөв, нэр, тайлбар)]: үндсэн тавилга бүрэн, босоо хоолой давхарлан таарсан эсэх."""
    lack = []
    for B in floors:
        for rect, r, num, _ in B.room_rects:
            have = _in(B, rect)
            if r.get("beds"):
                continue
            for key, items in NEED:
                if PR._fold(key) in PR._fold(r["name"]):
                    lack += [f"{num} {r['name']}: {JI.FURN_MN.get(i, i.strip('_')).split(',')[0].lower()}" for i in items if i not in have]
        if plan.get("purpose") == "apartment" and not plan.get("solo") and not any(it[0] == "_bed" for it in B.items):
            lack.append("ор")
    out = [("warn" if lack else "pass", "Өрөө бүрийн үндсэн тавилга багтсан", ("багтаагүй: " + "; ".join(lack[:4])) if lack else "бүгд байрласан")]
    if plan.get("solo"):                       # ганц өрөө: хоолны ширээ, шүршүүр нь өөр өрөөнд бий
        return out
    whole = [(it[0] in ("_dining", "_round_table"), it[0] in ("_bath", "_shower")) for B in floors for it in B.items]
    out.append(("pass" if any(a for a, _ in whole) else "warn", "Хоолны ширээтэй", "тийм" if any(a for a, _ in whole) else
                "гал тогоо, зочны өрөөнд хоолны ширээ багтсангүй: аль нэгийг нь өргөсгөх"))
    out.append(("pass" if any(b for _, b in whole) else "warn", "Шүршүүр эсвэл онгоцтой", "тийм" if any(b for _, b in whole) else
                "угаалгын өрөөнд багтсангүй: ойролцоогоор 2.4x2.2 м болгож томруулах"))
    stacks, lines = [], dict(zip(floors, MEP.routes(floors)))
    for B in floors:
        rs = lines[B]
        stacks.append([R["frame"].pt(R["stack"], 0) for R in rs if any(MEP.FIXTURES[f["name"]][1] for room in R["group"] for f in room[3])])
    tags = [s.replace("давхар", "давхрын") for s in _floor_names(floors)]
    off = [f"{tags[li + 1]} босоо хоолой доод давхрынхаас {min(math.dist(p, q) for q in low) / 1000:.1f} м зөрсөн"
           for li, (low, up) in enumerate(zip(stacks, stacks[1:])) if low for p in up if min(math.dist(p, q) for q in low) > 1500]
    if len(floors) > 1:
        out.append(("warn" if off else "pass", "Бохирын босоо хоолой давхар давхартаа ойролцоо", "; ".join(off[:3]) or "зөрүү 1.5 м-ээс бага"))
    return out
