"""JARVIS: кофе шоп, рестораны интерьер. Төлөвлөлт, бар, гал тогооны тоног төхөөрөмж, суудал, дэталь.

Зургийн иж бүрдлийг jarvis_interior.build_office угсардаг; энэ модуль тухайн төрлийн хэсгүүдийг нь өгнө.
Тоног төхөөрөмжийн хэмжээ, чадал нь ердийн загварын жишиг: худалдаж авсан загварын паспортоор солино.
"""
import math
import re

import jarvis_acadpro as PR
import jarvis_arch as AR
import jarvis_detail as DT
import jarvis_norms as NM
import jarvis_plan

LAYERS = {
    "I-EQPT": (4, 25, "Continuous", "Тоног төхөөрөмж"),
    "I-EQPT-UNDR": (8, 13, "Continuous", "Тавцангийн доорх төхөөрөмж, дээрх сорогч"),
}
PR.LAYERS.update(LAYERS)
EQ, UN, F, TX, G = "I-EQPT", "I-EQPT-UNDR", "I-FURN", "A-ANNO-TEXT", "A-GLAZ"

CAFE_WORDS = ["кофе шоп", "кофешоп", "кофе шопын", "coffee shop", "coffeeshop", "cofee shop", "kofe shop", "kofeshop", "coffe shop",
              "кафе", "kafe", "cafe", "кофейн", "kofein"]
REST_WORDS = ["ресторан", "restoran", "restaurant", "зоогийн газар", "zoogiin gazar", "хоолны газар", "hoolnii gazar", "hoolny gazar",
              "khoolnii gazar", "цайны газар", "tsainii gazar", "гуанз", "guanz", "бистро", "bistro", "пицц", "pizza"]
WORDS = CAFE_WORDS + REST_WORDS
COFFEE_RE = re.compile(r"(?<![a-zа-яёөү])(?:[kc]h?of+[eiy]+|коф+[еиэ]+)[ -]?(?:sh?op|шоп)")     # бичих хувилбарууд
MN = {"cafe": "Кофе шоп", "restaurant": "Ресторан", "bar": "Бар", "lounge": "Лаунж"}
GEN = {"cafe": "кофе шопын", "restaurant": "рестораны", "bar": "барын", "lounge": "лаунжийн"}      # харьяалахын тийн ялгал
HALL = "Зочны заал"
# Бар: тусдаа үгээр, барилга/дизайн гэж хэлсэн үед л ("bar-iig tomruul", "bartai baishin" бол тавцан, байшин)
BAR_RE = re.compile(r"(?<![\w-])(?:бар|баар|bar|baar|паб|pub|лаунж|launj|lounge|lounj|laounge|launge)(?:ны|ын|ийн|nii|iin|niy|yn)?(?![\w-])")
BAR_JOB = re.compile(r"интер[ьи]?ер|interi|intery|дизайн|dizain|design|загвар|zagvar|хэв маяг|hev mayag|(?<!\w)(?:зур|zur|план|plan|render|рендер)|суудал|suudal|\d\s*[mм]?\s*[xх×*]\s*\d")
LOUNGE_RE = re.compile(r"лаунж|launj|lounge|lounj|laounge|launge")
NOT_BAR = re.compile(r"chart|график|grafik|диаграм|diagram|байшин|baishin|орон сууц|oron suuts|оффис|офис|offis|office|ofis|нэм|nem|томруул|tomruul|жижигр|jijigr|хас\b|\bhas\b|(?:бар|bar)(?:ны|nii|ын|iin)?\s+(?:сандал|sandal|тавцан|tavtsan|стул|stul|ширээ|shiree)")


def is_food(plan):
    return plan.get("purpose") in MN


def detect(text):
    """Хүсэлтийн төрөл: 'cafe' | 'restaurant' | None."""
    t = (text or "").lower()
    hit = lambda ws: any(re.search(r"(?<![a-zа-яёөү])" + re.escape(w), t) for w in ws)
    if hit(REST_WORDS):
        return "restaurant"
    if hit(CAFE_WORDS) or COFFEE_RE.search(t):
        return "cafe"
    if BAR_RE.search(t) and BAR_JOB.search(t) and not NOT_BAR.search(t):
        return "lounge" if LOUNGE_RE.search(t) else "bar"
    return None


def request(text):
    """Зурах төрөл. "Кофе булантай оффис", "1 давхарт нь кафетай 5 давхар орон сууц" бол оффис, байшин хэвээр: None."""
    t = (text or "").lower()
    kind = detect(t)
    if not kind:
        return None
    if re.search(r"\b([2-9]|\d\d+)\s*(?:-?н\s*)?(?:давхар|davhar)", t) and re.search(r"орон сууц|oron suuts|апартмент|apartment|condo|байр\b|\bbair\b", t):
        return None
    office = re.search(r"(?:оффис|офис|offis|office|offic(?!e)|ofic|ofis)(?!-?\s?(?:ийн|ын|iin|iyn))", t)
    if kind in ("bar", "lounge"):
        return kind
    first = min((m.start() for w in WORDS for m in [re.search(r"(?<![a-zа-яёөү])" + re.escape(w), t)] if m), default=10 ** 6)
    first = min(first, COFFEE_RE.search(t).start() if COFFEE_RE.search(t) else 10 ** 6)
    return None if office and office.start() < first else kind


def seat_count(text):
    """Хэлсэн суудлын тоо. Зөвхөн ширээний тоо хэлсэн бол ширээ бүрийг 4 суудал гэж тооцно. Хэлээгүй бол 0."""
    t = (text or "").lower()
    m = re.search(r"(\d+)\s*(?:-?н\s*)?(?:суудал|суудл|suudal|suudl|хүн|hun|hvn|khun|зочин|зочн|zochin|zochn|seat|person|people|guest)", t)
    if m:
        return int(m.group(1)) if 0 < int(m.group(1)) < 1000 else 0
    m = re.search(r"(\d+)\s*(?:ширээ|shiree|table)", t)
    return int(m.group(1)) * 4 if m and 0 < int(m.group(1)) < 250 else 0


# ---------- Тоног төхөөрөмж ----------
# түлхүүр: (нэр, өргөн, гүн, өндөр, суурийн түвшин, Вт, хүйтэн ус, халуун ус, бохирын Ø)
EQUIP = {
    "espresso": ("Кофе машин, 2 группийн", 750, 550, 510, 900, 3000, 1, 0, 50),
    "grinder": ("Кофе бутлуур", 220, 400, 550, 900, 350, 0, 0, 0),
    "waterheater": ("Ус буцалгагч", 250, 400, 500, 900, 2500, 1, 0, 0),
    "blender": ("Блендер", 250, 300, 450, 900, 1500, 0, 0, 0),
    "barsink": ("Барын угаалтуур", 600, 500, 250, 650, 0, 1, 1, 50),
    "ucfridge": ("Тавцан доорх хөргөгч", 1200, 600, 850, 0, 300, 0, 0, 0),
    "icemaker": ("Мөсний машин", 500, 600, 850, 0, 800, 1, 0, 50),
    "glasswasher": ("Аяга угаагч", 600, 600, 850, 0, 3000, 1, 1, 50),
    "pos": ("Касс (POS)", 400, 400, 400, 860, 150, 0, 0, 0),
    "showcase": ("Бялуу, амттаны хөргөлттэй тавиур", 900, 700, 1300, 0, 500, 0, 0, 0),
    "handsink": ("Гар угаалтуур", 450, 400, 250, 650, 0, 1, 1, 50),
    "sink3": ("3 тасалгаат угаалтуур", 1800, 700, 850, 0, 0, 1, 1, 50),
    "dishwasher": ("Аяга таваг угаах машин", 650, 750, 1450, 0, 8000, 1, 1, 50),
    "oven": ("Конвекцийн зуух", 800, 750, 1500, 0, 5000, 0, 0, 0),
    "microwave": ("Богино долгионы зуух", 500, 400, 350, 900, 1800, 0, 0, 0),
    "combi": ("Комби зуух", 900, 800, 1700, 0, 10000, 1, 0, 50),
    "range": ("Индукцийн плита, 4 нүхтэй", 800, 750, 900, 0, 14000, 0, 0, 0),
    "fryer": ("Шарагч", 400, 750, 900, 0, 6000, 0, 0, 0),
    "worktable": ("Ажлын ширээ, зэвэрдэггүй ган", 1200, 700, 900, 0, 0, 0, 0, 0),
    "fridge2": ("Хөргөгч, 2 хаалгатай", 1200, 750, 2000, 0, 600, 0, 0, 0),
    "fridge1": ("Хөргөгч, 1 хаалгатай", 700, 750, 2000, 0, 400, 0, 0, 0),
    "worktable_s": ("Ажлын ширээ, жижиг", 800, 700, 900, 0, 0, 0, 0, 0),
    "freezer": ("Хөлдөөгч", 700, 750, 2000, 0, 800, 0, 0, 0),
    "hood": ("Сорогч, сэнс", 0, 0, 500, 2000, 750, 0, 0, 0),
}
FIXTURES = {"_" + k: (v[0], v[8], bool(v[7]), 450 if v[8] else 0, 550) for k, v in EQUIP.items() if v[6]}
SMALLER = {"fridge2": "fridge1", "worktable": "worktable_s"}      # багтахгүй бол жижиг хувилбар
HOT = ("range", "fryer", "combi", "oven")            # сорогчийн доор байх
TALL = {"_fridge2", "_fridge1", "_freezer", "_combi", "_oven", "_dishwasher", "_vestibule"}
ON_TOP = {k for k, v in EQUIP.items() if v[4] >= 800}     # тавцан дээр тавигдах
UNDER = ("ucfridge", "icemaker", "glasswasher")

KITCHEN = {"cafe": ("handsink", "sink3", "fridge2", "oven", "worktable", "worktable"),
           "restaurant": ("handsink", "sink3", "dishwasher", "range", "fryer", "combi", "worktable", "fridge2", "worktable"),
           "bar": ("handsink", "sink3", "dishwasher", "worktable", "fridge2", "worktable")}
STORE = ("freezer",)            # агуулахад
BACK_TOP = {"cafe": ("espresso", "grinder", "grinder", "barsink", "waterheater", "blender", "microwave", "blender"),
            "restaurant": ("espresso", "grinder", "barsink", "waterheater", "blender"),
            "bar": ("barsink", "blender", "espresso", "grinder", "blender")}
for _t in (KITCHEN, BACK_TOP):          # лаунж: барын тоног төхөөрөмжтэй
    _t["lounge"] = _t["bar"]

# ---------- Барын хэмжээ, мм ----------
BACK_D, WORK, FRONT_D = 650, 1000, 700
BAR_D = BACK_D + WORK + FRONT_D          # хананаас зочны тал хүртэл
ST_PITCH, ST_D = 620, 470                # барын урдах өндөр сандал: хоорондын зай, тавцангаас эзлэх гүн
SET_L, SET_D = 2700, 1900                # лаунжийн булан: буйдан, намхан ширээ, хоёр талд нь сандал (5 суудал)
QUEUE = 1200                             # барын өмнө захиалга авах, хүлээх зай
WC_PASS = 1300                           # барын үзүүр ба гадна хананы хоорондох зочны гарц
VEST_W, VEST_D = 1900, 1600              # тамбур, шилэн
CH = 500                                 # ширээний ирмэгээс сандлын зай (IBC 1029: 483 мм)
GAP = 310                                # сандал хоорондын нарийн гарц (IBC: 305 мм)
AISLE = 950                              # эгнээ хоорондын гарц (ADA 403.5.1: 915 мм)


class Loc:
    """Нэг хананаас харсан координат: p = хананаас дотогш, q = хананы дагуу."""

    def __init__(self, rect, side):
        self.r, self.side = rect, side
        x0, y0, x1, y1 = rect
        self.P, self.Q = (x1 - x0, y1 - y0) if side in ("left", "right") else (y1 - y0, x1 - x0)

    def pt(self, p, q):
        x0, y0, x1, y1 = self.r
        return {"left": (x0 + p, y0 + q), "right": (x1 - p, y0 + q), "front": (x0 + q, y0 + p), "back": (x0 + q, y1 - p)}[self.side]

    def box(self, p0, q0, p1, q1):
        a, b = self.pt(p0, q0), self.pt(p1, q1)
        return (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))

    def inv(self, box):
        x0, y0, x1, y1 = self.r
        a, b, c, d = box
        return {"left": (a - x0, b - y0, c - x0, d - y0), "right": (x1 - c, b - y0, x1 - a, d - y0),
                "front": (b - y0, a - x0, d - y0, c - x0), "back": (y1 - d, a - x0, y1 - b, c - x0)}[self.side]

    def ang(self, dp, dq):
        a, b = self.pt(0, 0), self.pt(dp, dq)
        return math.atan2(b[1] - a[1], b[0] - a[0])


def _rc(b):
    return [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]


def _sched(B, *rows):
    B.sched = getattr(B, "sched", []) + list(rows)


def _solid(B, box):
    B.boxes.append(box)
    B.furn.append(box)


def _glyph(B, key, loc, p0, q0, L, D, layer):
    """Төхөөрөмжийн дээрээс харсан тэмдэг. (p0, q0): ханын талын эхлэл, L хананы дагуу, D гүн."""
    b = lambda a, c, d, e: B.pl(layer, _rc(loc.box(p0 + a, q0 + c, p0 + d, q0 + e)))
    ln = lambda a, c, d, e: B.line(layer, loc.pt(p0 + a, q0 + c), loc.pt(p0 + d, q0 + e))
    ci = lambda a, c, r: B.circle(layer, loc.pt(p0 + a, q0 + c), r)
    b(0, 0, D, L)
    if key in ("barsink", "handsink"):
        b(70, 50, D - 50, L - 50)
        ci(D / 2, L / 2, 25)
    elif key == "sink3":
        for k in range(3):
            b(120, 60 + k * (L - 60) / 3, D - 60, (k + 1) * (L - 60) / 3)
            ci(D / 2, 30 + (k + 0.5) * (L - 60) / 3, 25)
    elif key == "range":
        for u in (0.28, 0.72):
            for v in (0.3, 0.72):
                ci(D * v, L * u, 120)
    elif key == "fryer":
        b(120, 60, D - 80, L - 60)
    elif key == "espresso":
        for u in (0.3, 0.7):
            ci(D - 90, L * u, 45)
    elif key in ("grinder", "blender", "waterheater"):
        ci(D / 2, L / 2, min(L, D) * 0.36)
    elif key in ("fridge2", "ucfridge"):
        ln(0, L / 2, D, L / 2)
        ln(D - 50, 0, D - 50, L)
    elif key in ("freezer", "fridge1", "icemaker"):
        ln(0, 0, D, L)
        ln(0, L, D, 0)
    elif key in ("oven", "combi", "dishwasher", "glasswasher", "microwave"):
        ln(D - 70, 0, D - 70, L)
        ln(0, 0, D - 70, L)
    elif key == "showcase":
        ln(D * 0.4, 0, D * 0.4, L)
        ln(D - 40, 0, D - 40, L)


def _equip(B, key, loc, p0, q0, L=None, D=None, layer=EQ):
    """Төхөөрөмж зурж, байрлалыг бүртгэнэ (ханын дэлгээс, ус, цахилгаан, жагсаалт бүгд эндээс авна)."""
    L, D = L or EQUIP[key][1], D or EQUIP[key][2]
    _glyph(B, key, loc, p0, q0, L, D, layer)
    box = loc.box(p0, q0, p0 + D, q0 + L)
    B.items.append(("_" + key, box, L, D))
    B.sides[box] = loc.side
    B.equip = getattr(B, "equip", []) + [(key, box)]
    return box


# ---------- Бар ----------
def _neighbour_side(B, room, words):
    """Өрөөний аль талд words нэртэй өрөө хиллэж байгаа: [(хиллэх урт, тал)]."""
    out = []
    for q in B.plan_lv["rooms"]:
        if q is room or not any(w in q["name"].lower() for w in words):
            continue
        for o, c, a, b in jarvis_plan._shared(room, q, 0.05):
            side = ("left" if abs(c - room["x"]) < 0.06 else "right") if o == "v" else ("front" if abs(c - room["y"]) < 0.06 else "back")
            out.append((b - a, side))
    return max(out)[1] if out else None


def _doors_in(B, loc, room):
    """Энэ ханан дахь дотор хаалганууд: [(q0, q1, гал тогоо руу эсэх)]."""
    lv, plan = B.plan_lv, B.plan
    rooms = lv["rooms"]
    me = rooms.index(room)
    nx0, ny0, *_ = PR.net_rect(room, plan)
    out = []
    for i, j, (o, c, a, b) in jarvis_plan.door_links(lv, plan["w"], plan["d"]):
        if me not in (i, j):
            continue
        edge = {"left": ("v", room["x"]), "right": ("v", room["x"] + room["w"]), "front": ("h", room["y"]),
                "back": ("h", room["y"] + room["d"])}[loc.side]
        if o != edge[0] or abs(c - edge[1]) > 0.06:
            continue
        other = rooms[j if i == me else i]["name"].lower()
        off = nx0 if o == "h" else ny0
        out.append((a * 1000 - off, b * 1000 - off, "гал тогоо" in other or "агуулах" in other))
    return sorted(out)


def _spans(lo, hi, holes):
    return [(a, b) for a, b in jarvis_plan._subtract(lo, hi, holes)]


def bar(B, rect, room, seats):
    """Бар: ар тавцан (хананд), ажлын гарц, урд тавцан. Гал тогоотой хиллэх хананд. Локал координат, эзлэх хүрээг буцаана."""
    side = _neighbour_side(B, room, ("гал тогоо",)) or ("left" if rect[2] - rect[0] >= rect[3] - rect[1] else "back")
    loc = Loc(rect, side)
    if loc.P < BAR_D + QUEUE + 800:
        return loc, None
    doors = _doors_in(B, loc, room)
    lo, hi = 0.0, loc.Q
    for a, b, staff in doors:           # зочны хаалганаас (ариун цэвэр) цааш
        if not staff:
            if (a + b) / 2 < loc.Q / 2:
                lo = max(lo, b + 250, WC_PASS)
            else:
                hi = min(hi, a - 250, loc.Q - WC_PASS)
    zone = lambda a, b: loc.box(0, a, BAR_D, b)
    for z in list(B.keep) + list(B.exits):   # гадна хаалга, багана
        p0, q0, p1, q1 = loc.inv(z)
        if p0 < BAR_D - 100 and q1 > lo and q0 < hi:
            if (q0 + q1) / 2 < loc.Q / 2:
                lo = max(lo, q1 + 100)
            else:
                hi = min(hi, q0 - 100)
    if lo < 1 and hi > loc.Q - 1:       # хоёр үзүүр хоёулаа хананд тулахгүй: нэг талаас нь ажилтан орно
        lo = 1000.0
    want = min(7000.0, 3600 + 55.0 * seats)
    if hi - lo > want:
        kd = [(a, b) for a, b, st in doors if st]
        if hi > loc.Q - 1:
            lo = min(hi - want, min([a for a, _ in kd] + [hi]) - 700 if kd else hi - want)
            lo = max(lo, 0)
        else:
            hi = max(lo + want, max([b for _, b in kd] + [lo]) + 700 if kd else lo + want)
            hi = min(hi, loc.Q)
        if B.plan.get("zones") and hi - lo > want + 800:      # гал тогооны хаалга хананы голд: барыг тэр хавьд нь богино байлгана
            lo = hi - want
    if hi - lo < 2200:
        return loc, None
    open_low = lo > 1                   # ажилтан орох үзүүр
    holes = [(a - 60, b + 60) for a, b, st in doors if st]
    kind = B.plan["purpose"]
    spans = [s for s in _spans(lo, hi, holes) if s[1] - s[0] >= 600]
    # ар тавцан
    for a, b in spans:
        box = loc.box(0, a, BACK_D, b)
        B.pl(F, _rc(box))
        B.items.append(("_backbar", box, b - a, BACK_D))
        _solid(B, box)
    todo = [k for k in BACK_TOP[kind]]
    sinks = []
    for a, b in sorted(spans, key=lambda s: s[0] - s[1]):
        q = a + 60
        for k in list(todo):
            w = EQUIP[k][1]
            if q + w <= b - 40:
                p = 50 if k == "barsink" else 40
                _equip(B, k, loc, p, q)
                if k == "barsink":
                    sinks.append((q, q + w))
                q += w + (90 if k != "grinder" else 50)
                todo.remove(k)
    left = list(UNDER)
    for a, b in sorted(spans, key=lambda s: s[0] - s[1]):
        q = a + 30
        for k in list(left):
            w = EQUIP[k][1]
            for s0, s1 in sinks:                       # угаалтуурын доор хоолой: төхөөрөмж тавихгүй
                if q < s1 and q + w > s0:
                    q = s1 + 10
            if q + w <= b - 20:
                _equip(B, k, loc, 25, q, layer=UN)
                q += w + 30
                left.remove(k)
    # урд тавцан: ажилтны орох үзүүрээс эхлэн касс (намхан хэсэгтэй), амттаны тавиур, гаргалт
    f0, f1 = lo, hi
    p0 = BACK_D + WORK
    box = loc.box(p0, f0, BAR_D, f1)
    B.pl(F, _rc(box))
    B.line(F, loc.pt(BAR_D - 300, f0), loc.pt(BAR_D - 300, f1))
    _solid(B, box)
    B.items.append(("_frontbar", box, f1 - f0, FRONT_D))
    at = lambda q, w: q if open_low else f0 + f1 - q - w
    q = f0
    B.line(F, loc.pt(p0, at(q, 0) + (DT.LOW_W if open_low else -DT.LOW_W)), loc.pt(BAR_D, at(q, 0) + (DT.LOW_W if open_low else -DT.LOW_W)))
    _equip(B, "pos", loc, p0 + 40, at(q + (DT.LOW_W - 400) / 2, 400))
    q += DT.LOW_W + 40
    sw = EQUIP["showcase"][1]
    if f1 - f0 > DT.LOW_W + sw + 900 and not (kind == "bar" and B.plan.get("barseat")):       # баранд амттаны тавиурын оронд сандал
        _equip(B, "showcase", loc, p0, at(q, sw))
        q += sw + 40
    B.bar = {"box": zone(lo, hi), "L": hi - lo, "side": side, "open_low": open_low, "pickup": at(q, f1 - q) if f1 - q > 0 else None}
    if B.plan.get("barseat") and f1 - q >= ST_PITCH:
        _bar_stools(B, loc, *sorted((at(q, 0), f1 if open_low else f0)))
    # бар доторх ажлын зайг тавилгаас чөлөөлнө
    B.keep.append(loc.box(BACK_D, 0 if open_low else lo, BACK_D + WORK, hi if open_low else loc.Q))
    return loc, (lo, hi)


def _bar_stools(B, loc, a, b):
    """Тавцангийн зочны талд [a, b] хэсэгт өндөр сандлууд: кассын өмнө биш, хаалга, тамбурыг хаахгүй."""
    busy = [loc.inv(z) for z in list(B.doorz) + list(B.keep) + list(B.exits)]
    n = int((b - a) // ST_PITCH)
    q0 = (a + b - n * ST_PITCH) / 2
    spots = []
    for k in range(n):
        box = (BAR_D + 10, q0 + ST_PITCH * k, BAR_D + ST_D, q0 + ST_PITCH * (k + 1))
        if not any(PR._overlap(box, z, 20) for z in busy):
            spots.append(box)
    B.bar["stools"] = spots


# ---------- Тамбур ----------
def vestibule(B, rect):
    """Орох хаалганы дотор талд шилэн тамбур (хүйтэн улирал). Хаалга бүрт биш, гол оролтод."""
    if not B.exits:
        return None
    x0, y0, x1, y1 = rect
    for z in B.exits:
        if not PR._overlap(z, rect):
            continue
        for side in ("front", "back", "left", "right"):
            loc = Loc(rect, side)
            p0, q0, p1, q1 = loc.inv(z)
            if abs(p0) > 5 or not 0 <= (q0 + q1) / 2 <= loc.Q:
                continue
            if q1 - q0 > loc.P * 1.5:
                continue
            w = max(VEST_W, q1 - q0 + 300)
            a = min(max((q0 + q1) / 2 - w / 2, 0), loc.Q - w)
            box = loc.box(0, a, VEST_D, a + w)
            others = [b for b in B.furn if PR._overlap(b, box)]
            if others or loc.Q < w + 600:
                return None
            for t in (0, 60):
                for u in (a + t, a + w - t):
                    B.line(G, loc.pt(0, u), loc.pt(VEST_D, u))
                d0, d1 = (q0 + q1) / 2 - 500, (q0 + q1) / 2 + 500
                B.line(G, loc.pt(VEST_D - t, a), loc.pt(VEST_D - t, d0))
                B.line(G, loc.pt(VEST_D - t, d1), loc.pt(VEST_D - t, a + w))
            B.line("A-DOOR", loc.pt(VEST_D, d0), loc.pt(VEST_D - 1000, d0))
            st = loc.ang(-1, 0)
            en = loc.ang(0, 1)
            lo_, hi_ = sorted((st % (2 * math.pi), en % (2 * math.pi)))
            if hi_ - lo_ > math.pi:
                lo_, hi_ = hi_, lo_ + 2 * math.pi
            B.arc("A-DOOR", loc.pt(VEST_D, d0), 1000, lo_, hi_)
            B.items.append(("_vestibule", box, w, VEST_D))
            _sched(B, ("Шилэн тамбур, дотор хаалгатай", f"{w:.0f}x{VEST_D}", 1))
            B.boxes.append(box)
            keep = loc.box(0, a - 50, VEST_D + 900, a + w + 50)
            B.keep.append(keep)
            return box
    return None


# ---------- Суудал ----------
def _table4(B, loc, t, n):
    """4 суудлын ширээ: t = (p0, q0, p1, q1), сандал p чиглэлийн хоёр талд. n: зурах сандлын тоо."""
    import jarvis_interior as I
    p0, q0, p1, q1 = t
    B.pl(F, _rc(loc.box(*t)))
    B.things.append(("table4",) + tuple(loc.box(*t)))
    L = q1 - q0
    spots = [(p, q) for q in ((q0 + L * 0.27, q0 + L * 0.73) if n > 2 else ((q0 + q1) / 2,)) for p in (p0 - 250, p1 + 250)][:n]
    for p, q in spots:
        I._chair(B, loc.pt(p, q), loc.ang(1 if p < p0 else -1, 0))


def _corners(loc, pmin, pmax, qs, avoid, low):
    """Лаунжийн хана: 3 хүртэл буйдантай булан, үлдсэн зайд 2 суудлын буйдан."""
    out, p, free = [], pmin, lambda box: not any(PR._overlap(box, z, 20) for z in avoid)
    while p + 700 <= pmax:
        a, b = qs(0, SET_D)
        big = (p, a, p + SET_L, b)
        a, b = qs(0, 1750)
        two = (p, a, p + 700, b)
        if p + SET_L <= pmax and sum(c["t"] == "set" for c in out) < 3 and free(big):
            out.append({"t": "set", "n": 5, "box": big, "low": low, "pr": -1})
            p += SET_L + GAP
        elif free(two):
            out.append({"t": "banq", "n": 2, "box": two, "low": low, "pr": 0})
            p += 1010
        else:
            p += 50
    return out


def _draw_set(B, loc, c):
    """Буйдан, намхан ширээ, хажууд нь сандал: c["box"] (p, q), буйдангийн нуруу q-ийн доод (low) эсвэл дээд талд."""
    import jarvis_interior as I
    p0, q0, p1, q1 = c["box"]
    v = lambda d: q0 + d if c["low"] else q1 - d
    mid = (p0 + p1) / 2
    lo_, hi_ = sorted((v(0), v(SET_D)))
    box = loc.box(mid - 1050, lo_, mid + 1050, hi_)
    for s in ("sofa", "table"):
        d0, d1, h = (0, 900, 1050) if s == "sofa" else (1300, SET_D, 600)
        u0, u1 = sorted((v(d0), v(d1)))
        B.pl(F, _rc(loc.box(mid - h, u0, mid + h, u1)))
    B.line(F, loc.pt(mid - 1050, v(220)), loc.pt(mid + 1050, v(220)))
    B.items.append(("_sofa_set", box, 2100, SET_D))
    if c.get("back"):                       # заалын дунд нуруугаараа нийлсэн буйдан: 3D-д аль зүг харахыг заана
        B.sides[box] = c["back"]
    for sg in (-1, 1)[:c["n"] - 3]:
        I._chair(B, loc.pt(mid + sg * 1080, v(1600)), loc.ang(-sg, 0))
    _solid(B, loc.box(*c["box"]))
    B.lights.append(loc.pt(mid, v(1600)))


# ---------- Бүсчилсэн суудал (jarvis_layout-ийн планд) ----------
ISLE = 1000                              # буйдангийн бүлгүүдийн хооронд, гол гарц (Arcedior: 0.9-1.2 м)
FREE = {"left": "front", "right": "front", "front": "left", "back": "left"}


def _at(rect, back, box, t, n, **k):
    """Загварын координаттай суудлыг зурагчийн (Loc, p-q) хэлбэрт: back нь буйдангийн нуруу харсан тал."""
    loc = Loc(rect, FREE[back])
    return dict({"t": t, "n": n, "loc": loc, "box": loc.inv(box), "xy": box, "back": back, "low": back in ("left", "front"), "pr": 0}, **k)


def _wall_seats(rect, sides, avoid, sofas=True, most=99):
    """Ханын дагуу буйдантай булан, үлдсэн зайд 2 суудлын буйдан."""
    out, taken = [], []
    clear = lambda b, pad: not any(PR._overlap(b, z, 20) for z in avoid) and not any(PR._overlap(b, z, pad) for z in taken)
    for side in sides:
        loc = Loc(rect, side)
        for t, n, L, D in (("set", 5, SET_L, SET_D),) * sofas + (("banq", 2, 700, 1750),):
            made, q, run = [], 0.0, []
            while q + L <= loc.Q and len(out) + len(made) < most:
                box = loc.box(0, q, D, q + L)
                if clear(box, GAP - 1):
                    made.append(box)
                    q += L + GAP
                else:
                    q += 50
            out += [_at(rect, side, b, t, n, pr=3 if t == "banq" and sofas else 0) for b in made]
            taken += made
    return out


def _grid(zone, w, h, gx, gy, bad):
    """zone дотор w×h хэмжээтэй зүйлсийг жигд тороор: байрлалын 9 хувилбараас хамгийн олон багтахыг нь."""
    x0, y0, x1, y1 = zone
    nx, ny = int((x1 - x0 + gx) // (w + gx)), int((y1 - y0 + gy) // (h + gy))
    best = []
    if nx < 1 or ny < 1:
        return best
    sx, sy = x1 - x0 - nx * (w + gx) + gx, y1 - y0 - ny * (h + gy) + gy
    for fx in (0.5, 0, 1):
        for fy in (0.5, 0, 1):
            got = [b for i in range(nx) for j in range(ny) for x, y in [(x0 + sx * fx + i * (w + gx), y0 + sy * fy + j * (h + gy))]
                   for b in [(x, y, x + w, y + h)] if not bad(b)]
            if len(got) > len(best):
                best = got
    return best


def _middle(rect, zone, what, flat, avoid, near):
    """Заалын дунд хэсэг: 'sofa' нуруугаараа нийлсэн хоёр буйдан (10 суудал), 'four' 4 суудлын ширээ. flat: эгнээ x тэнхлэгийн дагуу."""
    out = []
    hit = lambda b: any(PR._overlap(b, z, 20) for z in avoid)
    if what == "sofa":
        w, h = (SET_L, 2 * SET_D) if flat else (2 * SET_D, SET_L)
        for x0, y0, x1, y1 in _grid(zone, w, h, ISLE, ISLE, lambda b: hit(b) or any(PR._overlap(b, z, ISLE - 30) for z in near)):
            half = ((("back", (x0, y0, x1, y0 + SET_D)), ("front", (x0, y0 + SET_D, x1, y1))) if flat else
                    (("right", (x0, y0, x0 + SET_D, y1)), ("left", (x0 + SET_D, y0, x1, y1))))
            out += [_at(rect, s, b, "set", 5, pr=-2) for s, b in half]
        return out
    L, D = 750 + 2 * CH, 1200
    w, h, gx, gy = (L, D, GAP, AISLE) if flat else (D, L, AISLE, GAP)
    for b in _grid(zone, w, h, gx, gy, lambda b: hit(b) or any(PR._overlap(b, z, AISLE - 30) for z in near)):
        loc = Loc(rect, "left" if flat else "front")
        out.append({"t": "four", "n": 4, "loc": loc, "box": loc.inv(b), "xy": b, "pr": 1})
    return out


def _busy(rect, solid, st, r):
    """st алхамтай торны solid-оос r-ээс ойр нүднүүд."""
    x0, y0, x1, y1 = rect
    nx, ny = int((x1 - x0) // st) + 1, int((y1 - y0) // st) + 1
    out = set()
    for a, b, e, f in solid:
        js = [(j, max(b - y0 - j * st, 0, y0 + j * st - f) ** 2) for j in range(max(0, math.floor((b - r - y0) / st)), min(ny, math.ceil((f + r - y0) / st) + 1))]
        for i in range(max(0, math.floor((a - r - x0) / st)), min(nx, math.ceil((e + r - x0) / st) + 1)):
            dx = max(a - x0 - i * st, 0, x0 + i * st - e) ** 2
            out.update((i, j) for j, dy in js if dx + dy < r * r)
    return out


def _flood(rect, solid, c):
    """c цэгээс 915 мм өргөн гарцаар хүрэх нүднүүд (150 мм тор)."""
    x0, y0, x1, y1 = rect
    r, st = 457, 150
    nx, ny = int((x1 - x0) // st) + 1, int((y1 - y0) // st) + 1
    busy = _busy(rect, solid, st, r - 8)
    ok = lambda p: 0 <= p[0] < nx and 0 <= p[1] < ny and p not in busy and x0 + r <= x0 + p[0] * st <= x1 - r and y0 + r <= y0 + p[1] * st <= y1 - r
    all_ = [(i, j) for i in range(nx) for j in range(ny) if ok((i, j))]
    seen, todo = set(), sorted(all_, key=lambda p: math.dist((x0 + p[0] * st, y0 + p[1] * st), c))[:1]
    while todo:
        p = todo.pop()
        if p in seen:
            continue
        seen.add(p)
        todo += [q for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)) if ok(q) and q not in seen]
    return seen


def _touch(rect, cells, q, far, st=150):
    """_flood-ийн нүднүүдээс q хүрээнд far мм-ээс ойр нь байгаа эсэх."""
    x0, y0 = rect[:2]
    for i in range(math.ceil((q[0] - far - x0) / st), math.floor((q[2] + far - x0) / st) + 1):
        dx = max(q[0] - x0 - i * st, 0, x0 + i * st - q[2])
        for j in range(math.ceil((q[1] - far + dx - y0) / st), math.floor((q[3] + far - dx - y0) / st) + 1):
            if (i, j) in cells:
                return True
    return False


def _trim(cand, target):
    """Илүү суудлыг хасна: эхлээд ханын завсрын 2 суудлыг, дараа нь ханын булангуудыг нэг нэгээр (дунд хэсэг, ширээ үлдэнэ)."""
    cand, n = list(cand), sum(c["n"] for c in cand)
    for pr in (3, 0, 1):
        pool = [c for c in cand if c.get("pr") == pr]
        for c in pool[1::2] + pool[::2]:
            if n - c["n"] >= target:
                cand.remove(c)
                n -= c["n"]
    return cand


def _zones(B, rect, loc, pmin, target, kind, loose):
    """Заалыг бүсчилж олон янзаар дүүргээд, бүх суудал, хаалганд гарцтай, суудлын холимог сайтайг нь сонгоно."""
    x0, y0, x1, y1 = rect
    room = next(q[1] for q in B.room_rects if q[0] == rect) if any(q[0] == rect for q in B.room_rects) else         next(r for r in B.plan_lv["rooms"] if PR.net_rect(r, B.plan) == rect)
    paths, doors = [], []
    for side in ("left", "right", "front", "back"):
        l_ = Loc(rect, side)
        for a, b, staff in _doors_in(B, l_, room):
            paths.append(l_.box(0, a - 300, 2800, b + 300))
            if not (staff and getattr(B, "bar", None) and l_.side == loc.side):
                doors.append(l_.pt(500, (a + b) / 2))
    bar_ = getattr(B, "bar", None)
    queue = []
    if bar_:
        q = loc.inv(bar_["box"])
        queue = [loc.box(0, q[1] - (1100 if q[1] > 1100 else 0), pmin, q[3] + (1100 if loc.Q - q[3] > 1100 else 0))]
    avoid = list(B.doorz) + list(B.keep) + list(B.furn) + paths + queue
    furn = [b for b in B.furn if PR._overlap(b, rect)]
    vest = next((b for n, b, *_ in B.items if n == "_vestibule"), None)
    src = vest or next((z for z in B.exits if PR._overlap(z, rect)), rect)
    start = ((src[0] + src[2]) / 2, (src[1] + src[3]) / 2)
    walls = [s for s in ("front", "right", "back", "left") if not (bar_ and s == loc.side)]
    lounge = kind == "lounge"
    best = None
    rings = [walls + ([loc.side] if bar_ else [])] if lounge else [[], ["right"], ["front"], ["back"], ["front", "right"], ["back", "right"]]
    for ring in rings:
        wall = _wall_seats(rect, [s for s in ring if s in walls or s == loc.side], avoid, sofas=lounge)
        near = [c["xy"] for c in wall]
        has = {c["back"] for c in wall}
        pad = {s: (SET_D if lounge else 1750) + (ISLE if lounge else AISLE) if s in has else 60 for s in ("left", "right", "front", "back")}
        inner = (x0 + pad["left"], y0 + pad["front"], x1 - pad["right"], y1 - pad["back"])
        across = inner[2] - inner[0] >= inner[3] - inner[1]
        for f in (0.0, 0.35, 0.5, 0.65, 1.0) if lounge else (0.0,):
            for far in (True, False) if 0 < f < 1 else (True,):
                if across:
                    cut = inner[0] + (inner[2] - inner[0]) * (1 - f if far else f)
                    a, b = (inner[0], inner[1], cut, inner[3]), (cut, inner[1], inner[2], inner[3])
                else:
                    cut = inner[1] + (inner[3] - inner[1]) * (1 - f if far else f)
                    a, b = (inner[0], inner[1], inner[2], cut), (inner[0], cut, inner[2], inner[3])
                soft, hard = (b, a) if far else (a, b)
                for flat in (True, False):
                    for flat2 in (True, False):
                        mid = _middle(rect, soft, "sofa", flat, avoid, near) if f > 0 else []
                        # ширээг буйдангийн бүлэггүй хана хүртэл сунгана
                        four = _middle(rect, hard, "four", flat2, avoid, near + [c["xy"] for c in mid]) if f < 1 else []
                        cand = _trim(wall + mid + four, target) if lounge else wall + mid + four
                        n = sum(c["n"] for c in cand)
                        if not n:
                            continue
                        easy = sum(c["n"] for c in cand if c["t"] != "four")
                        share = easy / min(n, target)
                        mix = 1 - abs(min(share, 1.0) - 0.68) if lounge else 0.8 + min(share, 0.2)
                        # дунд хэсэг хоосон үлдэхгүй: буйдангийн арал, хэдэн ширээ хоёулаа байвал дээр
                        core = min(1.0, sum(c["n"] for c in cand if c.get("pr") in (-2, 1)) / (0.5 * min(n, target))) if lounge else 0
                        both = min(1.0, sum(c["t"] == "four" for c in cand) / 4) if lounge else 0
                        val = min(n, target) / target * (1.0 if loose else 3.0) + 0.9 * mix + 0.35 * core + 0.2 * both
                        if best is None or val > best[0] + 1e-9:
                            pts = _flood(rect, furn + ([vest] if vest else []) + [c["xy"] for c in cand], start)
                            lost = [c for c in cand if not _touch(rect, pts, c["xy"], 650)]
                            blocked = sum(not _touch(rect, pts, (d[0], d[1], d[0], d[1]), 500) for d in doors)
                            val -= 0.08 * len(lost) + 0.6 * blocked
                            if best is None or val > best[0] + 1e-9:
                                best = (val, [c for c in cand if c not in lost])
    return best[1] if best else []


def _coats(B, rect):
    """Гадуур хувцасны шүүгээ: орох хаалганы (тамбурын) хажууд, цонх хаахгүй."""
    for z in B.exits[:]:
        if not PR._overlap(z, rect):
            continue
        for side in ("front", "back", "left", "right"):
            loc = Loc(rect, side)
            p0, q0, p1, q1 = loc.inv(z)
            if abs(p0) > 5 or q1 - q0 > loc.P * 1.5 or not 0 <= (q0 + q1) / 2 <= loc.Q:
                continue
            for L in (2400, 1800, 1200):
                for k in range(0, 40):
                    for q in (q1 + 250 + 100 * k, q0 - 250 - L - 100 * k):
                        box, use = loc.box(0, q, 600, q + L), loc.box(600, q, 1500, q + L)
                        if q < 20 or q + L > loc.Q - 20 or any(PR._overlap(box, w) for w in B.winz + B.furn + B.doorz + B.keep):
                            continue
                        T = lambda u, v, q=q: loc.pt(v, q + u)
                        for prim in PR._wardrobe(L, 600):
                            if prim[0] == "pl":
                                B.pl(F, [T(*p) for p in prim[1]])
                            elif prim[0] == "line":
                                B.line(F, T(*prim[1]), T(*prim[2]))
                        B.items.append(("_wardrobe", box, L, 600))
                        B.sides[box] = side
                        _solid(B, box)
                        B.keep.append(use)
                        return box
            return None
    return None


def _rows(B, loc, pmin, stools, sets=None):
    """Суудлын бүх боломжит байрлал: [{'t': төрөл, 'n': суудал, 'box': хүрээ (p, q), ...}]."""
    Q, P = loc.Q, loc.P
    out = []
    pmax = P - 60
    if stools:                              # цонхны өндөр тавцан, хамгийн хол хананд
        n = int((Q - 300) // 620)
        q0 = (Q - n * 620) / 2
        for k in range(n):
            out.append({"t": "stool", "n": 1, "box": (P - 850, q0 + 620 * k, P, q0 + 620 * (k + 1)), "pr": 1})
        pmax = P - 850 - 700
    # эгнээнүүд: зөөлөн суудалтай хана, дундах эгнээ, эсрэг хана
    doors = [loc.inv(z) for z in B.exits]
    low_busy = sum(1 for d in doors if d[1] < 100 and d[3] - d[1] < Q / 2)
    high_busy = sum(1 for d in doors if d[3] > Q - 100 and d[3] - d[1] < Q / 2)
    flip = high_busy > low_busy                 # буйдан: гадна хаалгагүй хананд
    BD, TD = 1750 if sets is None else SET_D, 1200                      # буйдангийн, ширээний эгнээний гүн
    k = max(0, int((Q - BD - TD - AISLE) // (TD + AISLE)))
    free = (Q - BD - TD - k * TD) / (k + 1)
    if free < AISLE:                         # хэт нарийн: зөвхөн буйдан
        TD = 0
    qs = lambda a, b: (a, b) if flip else (Q - b, Q - a)
    n = int((pmax - pmin + GAP) // 1010)
    start = pmin + (pmax - pmin - n * 1010 + GAP) / 2
    if sets is not None:
        out += _corners(loc, pmin, pmax, qs, sets, flip)
    for i in range(n if sets is None else 0):
        a, b = qs(0, BD)
        out.append({"t": "banq", "n": 2, "box": (start + 1010 * i, a, start + 1010 * i + 700, b), "low": flip, "pr": 0})
    pitch = 750 + 2 * CH + GAP
    m = int((pmax - pmin + GAP) // pitch)
    if TD and m:
        start = pmin + (pmax - pmin - m * pitch + GAP) / 2
        for r in range(k + 1):
            q0 = BD + free + r * (TD + free) if r < k else Q - TD
            for i in range(m):
                a, b = qs(q0, q0 + TD)
                out.append({"t": "four", "n": 4, "box": (start + pitch * i, a, start + pitch * i + 750 + 2 * CH, b),
                            "pr": 2 if r < k else 1, "wall": r == k})
    return out


def _seating(B, loc, pmin, target, kind, loose=False, rect=None):
    """Суудлыг байрлуулна. Буцаах: суудлын тоо. loose: тоо хэлээгүй тул лаунжид буйдангийн булан цөөн суудалтай ч болно."""
    import jarvis_interior as I
    avoid = [loc.inv(z) for z in list(B.doorz) + list(B.keep) + list(B.furn)]
    best = None
    for stools in ((True, False) if kind == "cafe" else (False,)):      # кофе шопт цонхны өндөр тавцан, суудал хүрэлцэхгүй бол ширээгээр
        c_ = [c for c in _rows(B, loc, pmin, stools) if not any(PR._overlap(c["box"], z, 20) for z in avoid)]
        n = min(target, sum(c["n"] for c in c_))
        if best is None or n > best[0]:
            best = (n, c_)
    if kind == "lounge" and B.plan.get("barseat"):
        c_ = [c for c in _rows(B, loc, pmin, False, avoid) if not any(PR._overlap(c["box"], z, 20) for z in avoid)]
        n = min(target, sum(c["n"] for c in c_))
        if any(c["t"] == "set" for c in c_) and n >= best[0] * (0.8 if loose else 1):
            best = (n, c_)
    if B.plan.get("zones"):
        c_ = _zones(B, rect or loc.r, loc, pmin, target, kind, loose)
        n = min(target, sum(c["n"] for c in c_))
        if c_ and n >= best[0] * (0.7 if kind == "lounge" and loose else 1):
            if kind == "lounge" and loose:          # тоо хэлээгүй: ганц хоёр сандал дутуу ширээ, ганц 2 суудлын буйдан үлдээхгүй
                c_ = [c for c in c_ if c["t"] != "banq"] if sum(c["n"] for c in c_ if c["t"] != "banq") >= 0.9 * n else c_
                target = n = sum(c["n"] for c in c_)
            best = (n, c_)
    cand = best[1]
    total = sum(c["n"] for c in cand)
    B.seat_cap = total
    # илүү суудлыг хасна: эхлээд дундах эгнээ, барын ойролцоох ширээ
    order = sorted(cand, key=lambda c: (-c["pr"], c["box"][0]))
    for c in order:
        if total - c["n"] >= target:
            cand.remove(c)
            total -= c["n"]
    for c in sorted(cand, key=lambda c: c["box"][0]):
        while total > target and c["t"] == "four" and c["n"] > 2:
            c["n"] -= 1
            total -= 1
    for c in cand:
        while total > target and c["t"] == "set" and c["n"] > 3:      # буйдангийн хажуугийн сандлыг хасна
            c["n"] -= 1
            total -= 1
    for c in [c for c in cand if c["t"] == "stool"]:
        if total <= target:
            break
        cand.remove(c)
        total -= 1
    if total > target and any(c["t"] == "banq" for c in cand):       # сондгой тоо: нэг сандал хасна
        next(c for c in cand if c["t"] == "banq")["n"] = 1
        total -= 1
    B.lights, B.fours = getattr(B, "lights", []), getattr(B, "fours", [])
    home = loc
    four = [c for c in cand if c["t"] == "four"]
    for c in four:
        p0, q0, p1, q1 = c["box"]
        loc = c.get("loc", home)
        t = (p0 + CH, q0, p1 - CH, q1)
        _table4(B, loc, t, c["n"])
        _solid(B, loc.box(*c["box"]))
        B.fours.append(loc.box(*c["box"]))
        B.lights.append(loc.pt((p0 + p1) / 2, (q0 + q1) / 2))
        if c.get("wall"):
            B.items.append(("_cafetable", loc.box(*t), 750, q1 - q0))
    banq = sorted((c for c in cand if c["t"] == "banq"), key=lambda c: c["box"][0])
    for c in banq:
        p0, q0, p1, q1 = c["box"]
        loc = c.get("loc", home)
        sofa, tab, ch = ((q0 + 600, q0 + 550, q0 + 1250) if c["low"] else (q1 - 600, q1 - 1250, q1 - 550))
        B.pl(F, _rc(loc.box(p0, tab, p1, ch)))
        B.things.append(("table2",) + tuple(loc.box(p0, tab, p1, ch)))
        if c["n"] == 2:
            I._chair(B, loc.pt((p0 + p1) / 2, (q0 + q1) / 2 + (1 if c["low"] else -1) * (BANQ_CH - 875)), loc.ang(0, -1 if c["low"] else 1))
        _solid(B, loc.box(*c["box"]))
        B.lights.append(loc.pt((p0 + p1) / 2, (tab + ch) / 2))
    sets = [c for c in cand if c["t"] == "set"]
    for c in sets:
        _draw_set(B, c.get("loc", home), c)
    loc = home
    runs = []                                 # буйданг тасралтгүй хэсэг болгож нийлүүлнэ
    for c in sorted(banq, key=lambda c: (c.get("loc", home).side, c["low"], c["box"][1], c["box"][0])) if B.plan.get("zones") else banq:
        p0, q0, p1, q1 = c["box"]
        l_ = c.get("loc", home)
        if runs and 0 <= p0 - runs[-1][1] < 400 and (runs[-1][5].side, runs[-1][4], runs[-1][2]) == (l_.side, c["low"], q0):
            runs[-1][1] = p1
        else:
            runs.append([p0, p1, q0, q1, c["low"], l_])
    for p0, p1, q0, q1, low, loc in runs:
        a, b = (q0, q0 + 600) if low else (q1 - 600, q1)
        box = loc.box(p0 - 80, a, p1 + 80, b)
        B.pl(F, _rc(box))
        w = (a + 150) if low else (b - 150)
        B.line(F, loc.pt(p0 - 80, w), loc.pt(p1 + 80, w))
        B.items.append(("_banquette", box, p1 - p0 + 160, 600))
        _sched(B, ("Зөөлөн буйдан, түшлэгтэй", f"{p1 - p0 + 160:.0f}x600", 1))
    loc = home
    st = sorted((c for c in cand if c["t"] == "stool"), key=lambda c: c["box"][1])
    groups = []
    for c in st:
        if groups and abs(groups[-1][-1]["box"][3] - c["box"][1]) < 5:
            groups[-1].append(c)
        else:
            groups.append([c])
    for g in groups:
        p1 = g[0]["box"][2]
        a, b = g[0]["box"][1], g[-1]["box"][3]
        box = loc.box(p1 - 400, a, p1, b)
        B.pl(F, _rc(box))
        B.items.append(("_highbar", box, b - a, 400))
        for c in g:
            B.circle(F, loc.pt(p1 - 620, (c["box"][1] + c["box"][3]) / 2), 180)
            B.things.append(("stool",) + tuple(loc.pt(p1 - 620, (c["box"][1] + c["box"][3]) / 2)))
        _solid(B, loc.box(p1 - 850, a, p1, b))
        _sched(B, ("Цонхны өндөр тавцан", f"{b - a:.0f}x400", 1))
    front = getattr(B, "bar_seats", [])
    for box in front:                         # барын тавцангийн урд
        c = loc.pt((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
        B.circle(F, c, 180)
        B.things.append(("stool",) + tuple(c))
        _solid(B, loc.box(*box))
    count = lambda t: sum(c["n"] for c in cand if c["t"] == t)
    rows = [("Ширээ, 4 суудлын", "1200x750", len(four)), ("Ширээ, 2 суудлын", "700x700", len(banq)),
            ("Буйдан, намхан ширээтэй", "2100x1900", len(sets)),
            ("Сандал", "450x450", count("four") + sum(1 for c in banq if c["n"] == 2) + sum(c["n"] - 3 for c in sets)), ("Өндөр сандал", "Ø360", count("stool") + len(front))]
    _sched(B, *[r for r in rows if r[2]])
    B.tables = {"four": len(four), "banq": len(banq), "stool": len(st) + len(front), "set": len(sets)}
    return total + len(front)


BANQ_CH = 1475        # буйдангийн эсрэг талын сандлын төв хүртэл


def _usable(B, rect):
    """Заалын суудалд үлдэх талбай, м² (барын хэсгийг хассан: нормын талбайд үйлчилгээний хэсэг орохгүй)."""
    a = (rect[2] - rect[0]) * (rect[3] - rect[1]) / 1e6
    b = getattr(B, "bar", None)
    if b:
        x0, y0, x1, y1 = b["box"]
        a -= (x1 - x0) * (y1 - y0) / 1e6
    return a


def _hall(B, rect, room):
    kind = B.plan["purpose"]
    halls = [r for lv in B.plan["levels"] for r in lv["rooms"] if _is_hall(r["name"])]
    want = int(B.plan.get("occupants") or 0)
    share = room["w"] * room["d"] / sum(r["w"] * r["d"] for r in halls)
    if want and B.plan.get("zones"):
        want = max(1, want - getattr(B, "vip", 0))
    seats = math.ceil(want * share - 1e-9)
    first = room is max(B.plan["levels"][0]["rooms"], key=lambda r: (_is_hall(r["name"]), r["w"] * r["d"]))
    if first and (rect[2] - rect[0]) * (rect[3] - rect[1]) >= 40e6:      # жижиг заалд тамбур суудлын зайг иднэ: шалгалт анхааруулна
        vestibule(B, rect)
        if B.plan.get("zones"):
            _coats(B, rect)
    if first:
        loc, span = bar(B, rect, room, seats or 30)
    else:
        loc, span = Loc(rect, "left" if rect[2] - rect[0] >= rect[3] - rect[1] else "front"), None
    front = (B.bar.get("stools") or []) if span else []
    pmin = BAR_D + (max(QUEUE, ST_D + AISLE) if front else QUEUE) if span else 100
    area = _usable(B, rect)
    top = int(area / NM.SEAT_M2[kind] + 1e-6)
    roomy = B.plan.get("zones") and kind == "lounge"              # лаунж: буйдан сул байрлана, нормын дээд тоогоор чихэхгүй
    goal = min(seats, top) if seats else min(top, int(area / 2.4)) if roomy else top
    B.bar_seats = front[:goal // 3]                             # гуравны нэгээс ихгүй нь баранд, бусад нь ширээнд
    got = _seating(B, loc, pmin, goal - len(B.bar_seats), kind, loose=not seats)
    B.seats += got
    B.open_seats += got
    B.open_area += area


def reach(B, rect):
    """_reach, 100 мм тороор. 950 мм гарц торны хооронд таарахгүй байж болох тул хаагдсан гэвэл 50 мм тороор дахин шалгана."""
    got = _reach(B, rect, 100)
    return got if got is None or (got[0] and got[1] == got[2]) else _reach(B, rect, 50)


def _reach(B, rect, st):
    """Гол оролтоос 915 мм өргөн гарцаар (ADA 403.5.1) хүрэх газрууд: (ариун цэврийн хаалга, [хүрэх 4 суудлын ширээ], нийт)."""
    x0, y0, x1, y1 = rect
    r = 457
    vest = [(b, L, D) for n, b, L, D in B.items if n == "_vestibule"]
    solid = [b for b in B.furn if PR._overlap(b, rect)] + [b for b, *_ in vest]
    z = next((z for z in B.exits if PR._overlap(z, rect)), None)
    if z is None:
        return None
    nx, ny = int((x1 - x0) // st) + 1, int((y1 - y0) // st) + 1

    ok = {(i, j) for i in range(nx) for j in range(ny) if x0 + r <= x0 + i * st <= x1 - r and y0 + r <= y0 + j * st <= y1 - r} - _busy(rect, solid, st, r - 8)
    src = vest[0][0] if vest else z
    cx, cy = (src[0] + src[2]) / 2, (src[1] + src[3]) / 2

    def near(c, d):
        return [p for p in ok if math.dist((x0 + p[0] * st, y0 + p[1] * st), c) <= d]
    start = near((cx, cy), 1800)
    seen, todo = set(), sorted(start, key=lambda p: math.dist((x0 + p[0] * st, y0 + p[1] * st), (cx, cy)))[:1]
    while todo:
        p = todo.pop()
        if p in seen:
            continue
        seen.add(p)
        todo += [q for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)) if q in ok and q not in seen]
    pts = [(x0 + i * st, y0 + j * st) for i, j in seen]
    room = next(q[1] for q in B.room_rects if q[0] == rect) if any(q[0] == rect for q in B.room_rects) else None
    wc = True
    if room:
        for side in ("left", "right", "front", "back"):
            loc = Loc(rect, side)
            for a, b, staff in _doors_in(B, loc, room):
                if not staff:
                    c = loc.pt(r, (a + b) / 2)
                    wc = wc and any(math.dist(c, p) < 450 for p in pts)
    tabs = getattr(B, "fours", [])
    good = sum(any(max(b[0] - p[0], 0, p[0] - b[2]) + max(b[1] - p[1], 0, p[1] - b[3]) <= 700 for p in pts) for b in tabs)
    return wc, good, len(tabs)


def _is_hall(name):
    n = name.lower()
    return "заал" in n or "зочны танхим" in n or "хоолны танхим" in n


VIP = ("vip", "вип", "тасалга", "караоке")


def _is_vip(name):
    return any(w in name.lower() for w in VIP)


def name_halls(plan):
    """AI "Үйлчилгээний танхим", "Заал" гэх мэт нэрлэсэн зочны хэсгийг HALL гэж нэрлэнэ: тавилга, шалгалт энэ нэрээр танина."""
    import jarvis_interior as I
    if not is_food(plan):
        return plan
    rooms = [r for lv in plan["levels"] for r in lv["rooms"]]
    for r in rooms:
        n = r["name"].lower()
        if _is_vip(n):
            r["name"] = re.sub(r"(?i)заал|зал|танхим", "тасалга", r["name"])
        elif "заал" in n or re.search(r"(зочн|зочин|хоолн|хоолл|үйлчилг|суудл)\S*\s+(зал|танхим|өрөө|хэсэг|талбай)", n):
            r["name"] = HALL
    if not any(r["name"] == HALL for r in rooms):
        free = [r for r in plan["levels"][0]["rooms"] if I._kind(r["name"]) in ("other", "open", "reception") and not _is_vip(r["name"])]
        if free:
            max(free, key=lambda r: r["w"] * r["d"])["name"] = HALL
    return plan


# ---------- Гал тогоо, агуулах, ариун цэвэр ----------
def _line_up(B, rect, keys, order):
    """Төхөөрөмжийг хананы дагуу дарааллаар нь тавина. Урдаа 800 мм ажлын зайтай. Тавьсан түлхүүрүүд."""
    done = []
    use = []                                    # төхөөрөмж бүрийн урдах ажлын зай
    todo = [(k, SMALLER.get(k)) for k in keys]
    while todo:
        key, spare = todo.pop(0)
        L, D = EQUIP[key][1], EQUIP[key][2]
        ok = False
        for side in order:
            loc = Loc(rect, side)
            q = 30.0
            while q + L <= loc.Q - 30 and not ok:
                box, front = loc.box(0, q, D, q + L), loc.box(D, q + 20, D + 800, q + L - 20)
                tall = B.winz if "_" + key in TALL else []
                if loc.P >= D + 800 and not any(PR._overlap(box, z, 15) for z in list(B.doorz) + list(B.keep) + tall + B.furn + use) and \
                        not any(PR._overlap(front, z) for z in B.furn):
                    _equip(B, key, loc, 0, q)
                    if key.startswith("worktable"):
                        _sched(B, (EQUIP[key][0], f"{L}x{D}", 1))
                    _solid(B, box)
                    use.append(front)
                    done.append((key, side, q, q + L, D))
                    ok = True
                q += 50
            if ok:
                break
        if not ok and spare:
            todo.insert(0, (spare, None))
    return done


def _hood(B, rect, done):
    """Халуун тоног төхөөрөмжийн дээрх сорогч: зэргэлдээ хэсэг бүрт, ирмэгээс 150 мм илүү."""
    by = {}
    for key, side, a, b, D in done:
        if key in HOT:
            by.setdefault(side, []).append((a, b, D))
    B.hoods = getattr(B, "hoods", [])
    for side, segs in by.items():
        loc = Loc(rect, side)
        merged = []
        for a, b, D in sorted(segs):
            if merged and a - merged[-1][1] < 700:
                merged[-1][1], merged[-1][2] = b, max(D, merged[-1][2])
            else:
                merged.append([a, b, D])
        for a, b, D in merged:
            q0, q1, dep = max(0, a - 150), min(loc.Q, b + 150), min(loc.P - 100, D + 200)
            box = loc.box(0, q0, dep, q1)
            B.pl(UN, _rc(box))
            B.line(UN, (box[0], box[1]), (box[2], box[3]))
            B.hoods.append(box)
            B.items.append(("_hood", box, q1 - q0, dep))
            B.equip.append(("hood", box))


def furniture(B, rect, room, door_zones):
    """jarvis_interior.furniture-ийн кофе шоп, рестораны хувилбар."""
    import jarvis_interior as I
    if not hasattr(B, "ws"):
        B.ws, B.seats, B.mseats, B.open_seats, B.open_area, B.equip = [], 0, 0, 0, 0.0, []
    k = I._kind(room["name"])
    kind = B.plan["purpose"]
    x0, y0, x1, y1 = rect
    if k == "dining":
        _hall(B, rect, room)
        return True
    if k == "kitchen":
        hall = _neighbour_side(B, room, ("заал",))
        far = {"left": "right", "right": "left", "front": "back", "back": "front"}
        first = far.get(hall, "back")
        order = [first] + [s for s in ("back", "left", "right", "front") if s not in (first, hall)] + ([hall] if hall else [])
        want = KITCHEN[kind]
        if not any("агуулах" in q["name"].lower() for q in B.plan_lv["rooms"]):
            want += STORE
        done = _line_up(B, rect, want, order)
        _hood(B, rect, done)
        table = [d for d in done if d[0].startswith("worktable")]
        if table:
            _, side, a, b, D = table[-1]
            _equip(B, "microwave", Loc(rect, side), 50, a + 60)
        got = [d[0] for d in done]
        B.missing = getattr(B, "missing", []) + [EQUIP[q][0] for q in dict.fromkeys(want) if q not in got and SMALLER.get(q) not in got]
        return True
    if k in ("storage", "server"):
        got = _line_up(B, rect, STORE, ("back", "left", "right", "front"))
        B.missing = getattr(B, "missing", []) + [EQUIP[q][0] for q in STORE if not got]
        (I._put_after if got else I._put)(B, rect, [(I._shelf, 1200, 450, True)])      # хөлдөөгчтэй давхцахгүй
        I._put_after(B, rect, [(I._shelf, 1200, 450, True)] * 3)
        return True
    if _is_vip(room["name"]):
        n = _vip_sofas(B, rect) if B.plan.get("zones") and kind in ("lounge", "bar") else 0
        n = n or I._meeting(B, rect)
        B.seats += n
        B.vip = getattr(B, "vip", 0) + n
        if B.plan.get("zones"):                      # тасалгаа нь зочны талбай: нэг суудалд ногдох талбайд орно
            B.open_area += (x1 - x0) * (y1 - y0) / 1e6
        return True
    if k == "manager" or "ажилтн" in room["name"].lower():
        I._put(B, rect, [(PR._wardrobe, 1200, 500, True)])
        I._put_after(B, rect, [(I._round_table, 1700, 1700, True)])
        return True
    if k == "wc" and B.plan.get("zones") and _stalls(B, rect):
        return True
    if k == "wc":
        # суултуурыг уртын үзүүрт: тэргэнцэр эргэх зай үлдэнэ
        horiz = x1 - x0 >= y1 - y0
        doors = [z for z in B.doorz if PR._overlap(z, rect)]
        mid = ((x0 + x1) / 2, (y0 + y1) / 2)
        dc = ((doors[0][0] + doors[0][2]) / 2, (doors[0][1] + doors[0][3]) / 2) if doors else mid
        side = ("left" if dc[0] > mid[0] else "right") if horiz else ("front" if dc[1] > mid[1] else "back")
        loc = Loc(rect, side)
        q = 60 if loc.Q > 1300 else (loc.Q - 450) / 2
        sub = loc.box(0, q, 900, min(loc.Q, q + 560))
        PR._place_items(B, rect, [(PR._toilet, 450, 700, "A-FLOR-SANT", True)], _blocked_except(B, rect, sub))
        n = len(B.items)
        if loc.Q > 1150:                      # угаалтуур мөн тэр хананд: үлдсэн зай бүхэлдээ чөлөөтэй
            PR._place_items(B, rect, [(PR._basin, 500, 400, "A-FLOR-SANT", True)],
                            _blocked_except(B, rect, loc.box(0, loc.Q - 610, 600, loc.Q - 0)) + list(B.furn))
        if len(B.items) == n:
            PR._place_items(B, rect, [(PR._basin, 500, 400, "A-FLOR-SANT", True)], list(B.doorz) + list(B.keep) + list(B.furn))
        return True
    return k == "corridor"


def _vip_sofas(B, rect):
    """VIP тасалга: хаалгагүй ханануудаар буйдан, намхан ширээ. Суудлын тоо."""
    B.lights = getattr(B, "lights", [])
    avoid = [z for z in list(B.doorz) + list(B.keep) if PR._overlap(z, rect)]
    best = []
    for order in (("back", "front"), ("left", "right"), ("back", "left"), ("back", "right"), ("back",), ("left",), ("right",)):
        got = []
        for side in order:
            loc = Loc(rect, side)
            q = (loc.Q - SET_L) / 2
            opts = [loc.box(0, max(0, v), SET_D, max(0, v) + SET_L) for v in (q, 0, loc.Q - SET_L)] if q >= 0 else []
            box = next((b for b in opts if not any(PR._overlap(b, z, 20) for z in avoid) and not any(PR._overlap(b, c["xy"], 600) for c in got)), None)
            if box:
                got.append(_at(rect, side, box, "set", 5))
        if len(got) > len(best):
            best = got
    for c in best:
        _draw_set(B, c["loc"], c)
    if best:
        _sched(B, ("Буйдан, намхан ширээтэй", "2100x1900", len(best)), ("Сандал", "450x450", 2 * len(best)))
    return 5 * len(best)


def _stalls(B, rect):
    """Олон хүний ариун цэвэр: хаалганы эсрэг хананд тасалгаанууд, хажуу хананд угаалтуурууд. Урд нь тэргэнцэр эргэх зай."""
    import jarvis_interior as I
    doors = [z for z in B.doorz if PR._overlap(z, rect)]
    if not doors or min(rect[2] - rect[0], rect[3] - rect[1]) < 2100:
        return False
    d = doors[0]
    near = {s: abs(Loc(rect, s).inv(d)[0]) for s in ("left", "right", "front", "back")}
    side = {"left": "right", "right": "left", "front": "back", "back": "front"}[min(near, key=near.get)]
    loc = Loc(rect, side)
    n = min(3, int((loc.Q - 120) // I.STALL_W))
    if n < 2 or loc.P < 1500 + 1300:
        return False
    if not PR._place_items(B, rect, [(I._stall, I.STALL_W * n, 1500, "A-FLOR-SANT", True)], _blocked_except(B, rect, loc.box(0, 0, 1500, loc.Q))):
        return False
    for _ in range(2):
        PR._place_items(B, rect, [(PR._basin, 500, 400, "A-FLOR-SANT", True)], list(B.doorz) + list(B.keep) + list(B.furn))
    return True


def _blocked_except(B, rect, sub):
    """rect доторх sub хэсгээс бусдыг хаана: тавилгыг яг тэр буланд тавиулахад."""
    x0, y0, x1, y1 = rect
    a, b, c, d = sub
    pad = 60
    out = [(x0, y0, a - pad, y1), (c + pad, y0, x1, y1), (x0, y0, x1, b - pad), (x0, d + pad, x1, y1)]
    return [z for z in out if z[2] - z[0] > 1 and z[3] - z[1] > 1] + list(B.doorz) + list(B.keep)


# ---------- Төлөвлөлт (AI-гүй, тавилгаар нь шалгаж сонгоно) ----------
SPAN = (9.0, 30.0)
DEPTH = (6.0, 12.0)
EXTRA_WORDS = ["vip", "вип", "тасалга", "tasalga", "караоке", "karaoke", "тайз", "taiz", "террас", "terras", "захирл", "zahirl", "оффис",
               "ofis", "office", "хүүхдийн", "huuhdiin", "сервер", "server", "ажилтны", "ajiltnii", "хувцас", "huvtsas", "өрөөтэй",
               "urootei", "orootoi", "uruutei", "байхгүй", "baihgui", "хэрэггүй", "hereggui", "цонхгүй", "tsonhgui", "өлгүүр"]


def _scheme(L, S, kind, n, a, street="front", second=False):
    """Урт тал x. Зүүн талд гал тогоо (ар), ариун цэвэр (урд); баруун талд нэг том заал. street: гол орох хаалга аль талд. second: заалд хоёр дахь гарц заавал."""
    from jarvis_interior import _windows
    R = lambda name, x, y, w, d: {"name": name, "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "d": round(d, 2)}
    # цөөн суудалтай кофе шопт нэг нийтийн жорлон; нарийн байшинд хоёр нь багтахгүй тул нэгийг тавьж, шалгалт анхааруулна
    two = (n > 20 or kind == "restaurant") and S - 4.0 >= 2.8
    st = round(max(1.9, min(2.6, a * 0.36)), 2)
    if two:
        cor, band = 1.5, 4.0
        wx = round(a - cor - 2.4, 2) if a >= 5.75 else 0        # өргөн бол агуулах ариун цэврийн хажууд багтана
        rooms = [R("Ариун цэврийн өрөө (эр)", wx, 0, a - cor - wx, 2.1), R("Ариун цэврийн өрөө (эм)", wx, 2.1, a - cor - wx, band - 2.1),
                 R("Коридор", a - cor, 0, cor, band)]
    else:
        wc, band = (2.55 if a >= 4 else 2.2), 2.3
        rooms = [R("Агуулах", 0, 0, a - wc, band), R("Ариун цэврийн өрөө", a - wc, 0, wc, band)]
    if two and wx:
        rooms += [R("Агуулах", 0, 0, wx, band), R("Гал тогоо", 0, band, a, S - band)]
        kx = 0
    elif two and (S - band) * a >= 17:
        # агуулах гал тогооны цаана; гал тогоо заалтай хиллэнэ
        rooms += [R("Агуулах", 0, band, st, S - band), R("Гал тогоо", st, band, a - st, S - band)]
        kx = st
    else:
        rooms.append(R("Гал тогоо", 0, band, a, S - band))
        kx = 0
    rooms.append(R(HALL, a, 0, L - a, S))
    people = max(n + max(2, math.ceil(n / 12)), (L - a - 0.4) * (S - 0.76) / 1.4 - 10)     # IBC: 1.4 м²-д нэг хүн, барын хэсгийг хассан
    second = second or people > 49
    bar_end = a + (BAR_D + 60) / 1000
    dw = 1.2 if people > 25 else 1.0
    ops = [{"type": "door", "side": "back", "pos": round(0.6, 2), "width": 1.0}]        # ачаа, ажилтны хаалга
    ww = min(1.4, a - max(kx, 1.8) - 0.6)              # гал тогооны цонх, ачааны хаалганаас зайтай
    if ww >= 0.6:
        ops.append({"type": "window", "side": "back", "pos": round(a - 0.3 - ww, 2), "width": round(ww, 2)})
    if street == "front":
        pos = round(bar_end + 1.15 + (VEST_W / 1000 - dw) / 2, 2)      # бар, тамбурын хооронд 1.1 м гарц: ариун цэвэр рүү
        ops.append({"type": "door", "side": "front", "pos": pos, "width": dw})
        ops += _windows("front", pos + dw + 0.6, L - 0.2, 2.6, 2.2)
        if second:
            ops.append({"type": "door", "side": "back", "pos": round(L - 0.6 - dw, 2), "width": dw})
        ops += _windows("right", 0.3, S - 0.3, 2.8, 2.0)
        ops += _windows("back", bar_end + 0.2, L - (2.0 if second else 0.2), 3.2, 1.8)
    else:
        ops.append({"type": "door", "side": "right", "pos": round(S / 2 - dw / 2, 2), "width": dw})
        ops += _windows("right", 0.3, S / 2 - 1.2, 2.6, 2.2) + _windows("right", S / 2 + 1.2, S - 0.3, 2.6, 2.2)
        if second:
            ops.append({"type": "door", "side": "front", "pos": round(bar_end + 0.3, 2), "width": dw})
        ops += _windows("front", bar_end + 2.0, L - 0.3, 3.4, 1.8)
    return jarvis_plan.normalize({"w": L, "d": S, "floors": 1, "storey": 3.3, "wall": 0.38, "roof": "flat", "purpose": kind,
                                  "occupants": n, "levels": [{"rooms": rooms, "openings": ops}]})


def _turn(plan):
    """Богино тал нь гудамж руу харсан барилга: урт тэнхлэгийг босоо болгож, заалыг урд тал руу харуулна."""
    W, D = plan["w"], plan["d"]                  # шинэ x = хуучин y, шинэ y = W - хуучин x
    side = {"front": "left", "back": "right", "right": "front", "left": "back"}
    lv = plan["levels"][0]
    rooms = [dict(r, x=r["y"], y=round(W - r["x"] - r["w"], 2), w=r["d"], d=r["w"]) for r in lv["rooms"]]
    ops = [dict(o, side=side[o["side"]], pos=o["pos"] if o["side"] in ("left", "right") else round(W - o["pos"] - o["width"], 2))
           for o in lv["openings"]]
    return dict(plan, w=D, d=W, levels=[dict(lv, rooms=rooms, openings=ops)])


def in_range(w, d):
    return SPAN[0] <= max(w, d) <= SPAN[1] and DEPTH[0] <= min(w, d) <= DEPTH[1]


def measure(plan):
    """(шалгалтын мөрүүд, суудал, [B]): хуудасгүй, зөвхөн тавилга тавьж үзнэ."""
    import jarvis_interior as I
    types, grid = PR.opening_types(plan), PR.shared_axes(plan)
    floors = [PR.floor_ops(plan, i, 100, types, grid=grid, furniture_fn=I.furniture, tables=False) for i in range(len(plan["levels"]))]
    return checks(plan, floors), sum(getattr(B, "seats", 0) for B, _ in floors), [B for B, _ in floors]


def food_choices(w, d, kind="cafe", seats=0, top=3):
    """[(план, оноо)]: хоорондоо ялгаатай шилдэг хувилбарууд, эхнийх нь хамгийн сайн. Тохирохгүй хэмжээнд []."""
    import jarvis_layout as LY
    plans = LY.candidates(w, d, kind, seats)
    small = _small_plan(w, d, kind, seats)
    got = LY.ranked(([small] if small else []) + plans, top)
    if got and len(got) < min(top, 2):               # ганц схем тохирсон: гал тогоо нөгөө талдаа байх толин хувилбар
        got += [t for t in LY.ranked([LY.mirror(got[0][0])], 1) if t[1]["parts"]["guest"] >= 0.75]
    return got


def food_plan(w, d, kind="cafe", seats=0):
    got = food_choices(w, d, kind, seats, 1)
    return got[0][0] if got else None


def _small_plan(w, d, kind="cafe", seats=0):
    """w×d м (гадна), богино тал 12 м хүртэлх нэг давхар кофе шоп/рестораны план. Энэ схемд тохирохгүй хэмжээнд None.
    Гал тогоо, туслах хэсгийг том хувилбараас нь эхэлж, хэлсэн суудал багтах эхнийхийг авна."""
    if not in_range(w, d):
        return None
    L, S = max(w, d), min(w, d)
    street = "front" if w >= d else "right"
    ratios = (0.39, 0.36, 0.34, 0.32, 0.30, 0.27, 0.24) if kind == "cafe" else (0.42, 0.38, 0.34, 0.30)
    found = []
    for q in ratios:
        a = round(max(3.5 if kind == "cafe" and L * S < 90 else 4.0, min(8.0, L * q)), 1)
        if L - a < 5.2:
            a = round(L - 5.2, 1)
        if a < 3.4:
            continue
        guess = seats or int((L - a) * S * 0.7 / NM.SEAT_M2[kind])
        for second in (False, True):                 # хүний тоо тавилга тавьсны дараа л тодорхой болно: 49-өөс давбал хоёр дахь гарцтай дахин
            p = _scheme(L, S, kind, guess, a, street, second)
            if p is None:
                break
            p = p if street == "front" else _turn(p)
            if kind in ("bar", "lounge"):
                p["barseat"] = True                  # v22.6: барын урд сандал, лаунжийн булан; хуучин зургууд хуучин байрлалаараа
            rows, got, Bs = measure(p)
            if not any(c[0] == "fail" and c[1].startswith("Заалаас хоёр гарц") for c in rows):
                break
        if p is None:
            continue
        lack = sum(len(getattr(B, "missing", [])) for B in Bs) + sum(9 for B in Bs if not getattr(B, "bar", None)) + \
            (0 if any("агуулах" in q["name"].lower() for q in p["levels"][0]["rooms"]) else 2)
        found.append((min(got, seats or 999) - (1.5 if seats else 3) * lack, a, p))
        if seats and not lack and got >= seats:
            break
    if not found:
        return None
    _, _, p = max(found, key=lambda f: f[:2])
    if p.get("barseat"):                             # жижиг заалд барын сандал ширээ шахаж нийт суудал цөөрвөл тавихгүй
        plain = {k: v for k, v in p.items() if k != "barseat"}
        if measure(plain)[1] > measure(p)[1]:
            p = plain
    if not seats:
        p["occupants"] = 0
    return p


def _quick(w, d, kind, seats):
    """Хэмжээ хайхад: бүх хувилбарыг оноолохгүй, хурдан. (план, суудал) эсвэл None."""
    import jarvis_layout as LY
    p = _small_plan(w, d, kind, seats)
    got = [(measure(q)[1], -i, q) for i, q in enumerate([p] if p else LY.candidates(w, d, kind, seats)[:3])]
    return (max(got)[2], max(got)[0]) if got else None


def better_size(w, d, kind, seats):
    """seats суудал багтах хамгийн бага урт (богино тал нь ижил). Олдохгүй бол None."""
    S = min(w, d)
    import jarvis_layout as LY
    if not DEPTH[0] <= S <= LY.DEPTH[1]:
        return None
    L = math.ceil(max(w, d, SPAN[0], seats * NM.SEAT_M2[kind] / S + 3.4))      # заалын норм талбай + туслах хэсэг
    while L <= (SPAN[1] if S <= DEPTH[1] else LY.SPAN[1]):
        got = _quick(L if w >= d else S, S if w >= d else L, kind, seats)
        if got and got[1] >= seats:
            return (L, S) if w >= d else (S, L)
        L += 1
    return None


def default_size(kind, seats=0):
    """Хэмжээ хэлээгүй үед: суудлын тоонд хүрэх хамгийн бага хэмжээ. (w, d)."""
    seats = seats or (35 if kind == "cafe" else 60)
    for d in ((8, 10, 12, 15, 18) if kind == "cafe" else (10, 12, 15, 18)):
        size = better_size(12, d, kind, seats)
        if size:
            return size
    return SPAN[1], DEPTH[1]


# ---------- Шалгалт ----------
def _metrics(floors):
    import jarvis_interior as I
    m = I._metrics(floors)
    Bs = [B for B, _ in floors]
    keys = [k for B in Bs for k, _ in getattr(B, "equip", [])]
    m.update(kitchen=sum(a for B in Bs for _, r, _, a in B.room_rects if I._kind(r["name"]) in ("kitchen", "storage")),
             bar=next((B.bar["L"] for B in Bs if getattr(B, "bar", None)), 0), handsinks=keys.count("handsink"),
             sink3=keys.count("sink3"), dish=keys.count("dishwasher"), hot=sum(keys.count(k) for k in HOT), hoods=keys.count("hood"),
             vest=any(n == "_vestibule" for B in Bs for n, *_ in B.items), tables=sum(getattr(B, "tables", {}).get("four", 0) for B in Bs),
             missing=[x for B in Bs for x in getattr(B, "missing", [])])
    return m


def checks(plan, floors):
    """Суудал, талбай, ариун цэвэр, гарц, гал тогоо: зурсан тавилгаар, эх сурвалжтай."""
    m = _metrics(floors)
    want, got = int(plan.get("occupants") or 0), m["seats"]
    t = {k: sum(getattr(B, "tables", {}).get(k, 0) for B, _ in floors) for k in ("four", "banq", "stool", "set")}
    detail = f"{got} суудал: 4 суудлын ширээ {t['four']}, буйдантай 2 суудлын {t['banq']}, өндөр сандал {t['stool']}" + (f", буйдантай булан {t['set']}" if t["set"] else "")
    vip = sum(getattr(B, "vip", 0) for B, _ in floors)
    detail += f", тасалгаанд {vip}" if vip else ""
    out = []
    if want:
        out.append(("pass" if got >= want else "fail", f"{want} суудал багтсан", detail + ("" if got >= want else f", {want - got} суудал багтсангүй")))
    else:
        out.append(("pass" if got else "fail", "Суудал", detail + "; тоо хэлээгүй тул нормын талбайгаар"))
    out.append(("pass" if m["bar"] else "fail", "Үйлчилгээний бар", f"{m['bar'] / 1000:.1f} м урт, ажлын гарц {WORK / 1000:g} м" if m["bar"] else "багтсангүй"))
    routes = [q for B, _ in floors for rect, r, *_ in B.room_rects[:] if _is_hall(r["name"]) and B.plan_lv is plan["levels"][0]
              for q in [reach(B, rect)] if q]
    if routes:
        wc, good, n = routes[0]
        out.append(("pass" if wc and good == n else ("warn" if wc else "fail"), "Оролтоос 915 мм гарцаар ариун цэвэр, ширээнд хүрнэ",
                    f"ариун цэвэр: {'хүрнэ' if wc else 'гарц хаагдсан'}, 4 суудлын ширээ {good}/{n} [{NM.tag('ada_table')}]"))
    out.append(("warn" if m["missing"] else "pass", "Гал тогооны тоног төхөөрөмж", ("багтсангүй: " + ", ".join(m["missing"])) if m["missing"] else "бүгд байрласан"))
    return out + NM.food_checks(plan, m)


def capacity_text(plan):
    chk, seats, _ = measure(plan)
    lines = [f"{GEN[plan['purpose']].capitalize()} шалгалт (хаалтанд нь эх сурвалж):"]
    lines += PR.checks_text(chk).splitlines()
    want = int(plan.get("occupants") or 0)
    if want > seats:
        size = better_size(plan["w"], plan["d"], plan["purpose"], want)
        lines.append(f"→ Энэ хэмжээнд ~{seats} суудал багтана. " + (f"{want} суудалд ~{size[0]:g}×{size[1]:g} м тохиромжтой." if size else
                                                                f"{want} суудалд илүү том талбай хэрэгтэй."))
    lines.append(f"{plan['w']:g}×{plan['d']:g} м-ийг гадна хэмжээ гэж тооцсон.")
    lines.append(NM.sources_text(food=True))
    return "\n".join(lines)


# ---------- Ханын дэлгээс ----------
def elev_item(D, name, a, b, face, w, ceil):
    """jarvis_elev._item-ийн нэмэлт: энэ модулийн тавилга, төхөөрөмж. Зурсан бол True."""
    if jarvis_shop.elev_item(D, name, a, b, face, w, ceil):
        return True
    key = name.strip("_")
    L = b - a
    pl = lambda *r, layer=F: D.pl(layer, [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])])
    ln = lambda p, q, layer=F: D.line(layer, p, q)
    if key == "backbar":
        pl(a, 0, b, 900)
        ln((a, 862), (b, 862))
        if face:
            ln((a, 100), (b, 100))
            for z in (1500, 1900):                    # ханын нээлттэй тавиур
                pl(a + 50, z, b - 50, z + 40)
        return True
    if key == "banquette":
        pl(a, 0, b, 1100 if face else 1000)
        if face:
            ln((a, 450), (b, 450))
            ln((a, 100), (b, 100))
            n = max(1, round(L / 700))
            for k in range(1, n):
                ln((a + L * k / n, 450), (a + L * k / n, 1100))
        return True
    if key == "highbar":
        pl(a, 1010, b, 1050)
        n = max(1, math.ceil(L / 1500))
        for k in range(n + 1):
            u = min(max(a + L * k / n, a + 30), b - 30)
            pl(u - 20, 0, u + 20, 1010)
        return True
    if key == "cafetable":
        pl(a, 720, b, 750)
        pl((a + b) / 2 - 30, 0, (a + b) / 2 + 30, 720)
        return True
    if key == "frontbar":
        pl(a, 0, b, 1100)
        return True
    if key == "vestibule":
        top = min(2400, ceil)
        pl(a, 0, b, top, layer=G)
        pl(a + 60, 60, b - 60, top - 60, layer=G)
        return True
    if key not in EQUIP:
        return False
    _, _, _, H, z, *_ = EQUIP[key]
    if key == "hood":
        D.pl(EQ, [(a, 2000), (b, 2000), (b, 2200), (b - 150, 2500), (a + 150, 2500), (a, 2200)])
        return True
    if key in ("barsink", "handsink"):
        c = (a + b) / 2
        D.pl(EQ, [(c - 30, 900), (c - 30, 1150), (c + 100, 1150)], closed=False)
        if key == "handsink":
            pl(a, 750, b, 900, layer=EQ)
        return True
    pl(a, z, b, z + H, layer=EQ)
    if face:
        if key == "fridge2":
            ln(((a + b) / 2, 100), ((a + b) / 2, z + H), EQ)
        elif key in ("freezer", "fridge1", "ucfridge", "icemaker", "glasswasher"):
            ln((a, 100), (b, 100), EQ)
            ln((b - 60, z + H * 0.4), (b - 60, z + H * 0.7), EQ)
        elif key in ("oven", "combi", "dishwasher", "microwave"):
            pl(a + L * 0.1, z + H * 0.35, b - L * 0.1, z + H * 0.8, layer=EQ)
        elif key == "sink3":
            ln((a, 800), (b, 800), EQ)
            for k in range(3):
                pl(a + L * k / 3 + 40, 500, a + L * (k + 1) / 3 - 40, 800, layer=EQ)
                c = a + L * (k + 0.5) / 3
                D.pl(EQ, [(c - 20, 850), (c - 20, 1100), (c + 80, 1100)], closed=False)
        elif key == "range":
            ln((a, 760), (b, 760), EQ)
        elif key.startswith("worktable"):
            ln((a, 860), (b, 860), EQ)
            ln((a, 250), (b, 250), EQ)
    return True


def devices(walls, order):
    """Төхөөрөмж бүрийн залгуур: [(тал, u, z, 'socket')]. Өндөр төхөөрөмжийн залгуур дээгүүр, бусад нь тавцан дээр."""
    out = []
    for s in order:
        seen = []
        doors = [(p, q) for t, p, q in walls[s]["open"] if t == "door"]
        for n, a, b, face in walls[s]["items"]:
            key = n.strip("_")
            if not face or key not in EQUIP or not EQUIP[key][5] or key == "hood":
                continue
            z = jarvis_shop.SOCKET_Z[key] if key in jarvis_shop.SOCKET_Z else 500 if key in UNDER else (2100 if "_" + key in TALL else 1150)
            u = (a + b) / 2
            while any(abs(u - v) < 160 and zz == z for v, zz in seen):
                u += 170
            if 80 <= u <= walls[s]["L"] - 80 and not any(p - 60 < u < q + 60 for p, q in doors):
                seen.append((u, z))
                out.append((s, u, z, "socket"))
    return out


# ---------- Хуудасны нэмэлт зураг ----------
def ceiling_marks(B, rect, room, door_zones):
    """Таазны хуудсанд тавилгын оронд: унжсан гэрлийн байрыг урьдчилан эзэлж, өрөөний дугаартай давхцуулахгүй."""
    if _is_hall(room["name"]):
        for x, y in LIGHTS.get(id(B.plan_lv), []):
            B.boxes.append((rect[0] + x - 260, rect[1] + y - 260, rect[0] + x + 260, rect[1] + y + 260))
    return True


def ceiling_room(B, rect, kind):
    """Заал: ширээ бүрийн дээр унжсан гэрэл, барын дээр чиглүүлэгч, бусад хэсэгт цэгэн гэрэл. Гал тогоо: сорогч. True = зурсан."""
    if kind != "dining":
        return False
    x0, y0, x1, y1 = rect
    L = "I-LITE"
    taken = []
    for x, y in LIGHTS.get(id(B.plan_lv), []):
        x, y = x + rect[0], y + rect[1]
        B.circle(L, (x, y), 180)
        B.line(L, (x - 260, y), (x + 260, y))
        B.line(L, (x, y - 260), (x, y + 260))
        taken.append((x, y))
    nx, ny = max(1, round((x1 - x0) / 2000)), max(1, round((y1 - y0) / 2000))
    for i in range(nx):
        for j in range(ny):
            c = (x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny)
            if all(math.dist(c, t) > 700 for t in taken) and not any(PR._overlap((c[0] - 80, c[1] - 80, c[0] + 80, c[1] + 80), b) for b in B.boxes):
                B.circle(L, c, 80)
    return True


LIGHTS = {}      # {давхрын id: [заалын булангаас тооцсон ширээний төв]}


def remember_lights(plan, floors):
    """Таазны хуудас тавилгагүй зурагддаг тул ширээний төвүүдийг тавилгатай планаас авна."""
    LIGHTS.clear()
    for B in floors:
        for rect, r, _, _ in B.room_rects:
            if _is_hall(r["name"]):
                LIGHTS[id(B.plan_lv)] = [(x - rect[0], y - rect[1]) for x, y in getattr(B, "lights", [])]
                break


def equipment_rows(floors):
    """[(№, түлхүүр, тоо)] зурагт байгаа дарааллаар."""
    n = {}
    for B in floors:
        for k, _ in getattr(B, "equip", []):
            n[k] = n.get(k, 0) + 1
    return [(i + 1, k, n[k]) for i, k in enumerate(q for q in EQUIP if q in n)]


def _tags(D, B, m, rects, num):
    """Төхөөрөмж бүрийн дугаар: дугуйд, багтахгүй бол заагчтай гадагш."""
    r = D.h(2.2)
    taken, todo = [], []
    for key, box in B.equip:
        p, q = m((box[0], box[1])), m((box[2], box[3]))
        todo.append((key, (min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1]))))
    solid = [b for k, b in todo if k != "hood"]
    walls = [(m((x[0], x[1])), m((x[2], x[3]))) for x in rects]
    for key, box in sorted(todo, key=lambda t: -(t[1][2] - t[1][0]) * (t[1][3] - t[1][1])):
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        if key == "hood":
            cx, cy = box[0] + r, box[1] + r
        best = None
        for ring in range(0, 12):
            for k in range(24 if ring else 1):
                a = 2 * math.pi * k / 24
                c = (cx + ring * D.h(1.8) * math.cos(a), cy + ring * D.h(1.8) * math.sin(a))
                bx = (c[0] - r, c[1] - r, c[0] + r, c[1] + r)
                inside = any(w0[0] <= bx[0] and w0[1] <= bx[1] and w1[0] >= bx[2] and w1[1] >= bx[3] for w0, w1 in walls)
                hits = 5 * sum(PR._overlap(bx, t, D.h(0.4)) for t in taken) + (0 if inside else 20)
                other = sum(PR._overlap(bx, t) for t in solid if t != box)      # өөр төхөөрөмж дээр дугаар тавихгүй
                key_ = (hits + 2 * other, ring)
                if best is None or key_ < best[0]:
                    best = (key_, c, bx)
            if best[0][0] == 0:
                break
        _, c, bx = best
        taken.append(bx)
        d = math.dist(c, (cx, cy))
        if d > r:
            D.line(TX, (c[0] + (cx - c[0]) / d * r, c[1] + (cy - c[1]) / d * r), (cx, cy))
            D.circle(TX, (cx, cy), D.h(0.4))
        D.circle(TX, c, r)
        D.text(TX, str(num[key]), c, 2.2)


def equipment_sheets(floors, x0):
    """Бар, гал тогоо, агуулахын томруулсан план, төхөөрөмжийн дугаар, жагсаалт: [(нэр, Builder, төв, масштаб)]."""
    import jarvis_interior as I
    import jarvis_mep as MEP
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    out = []
    for li, B in enumerate(floors):
        if not getattr(B, "equip", None):
            continue
        rects = [q[0] for q in B.room_rects if I._kind(q[1]["name"]) in ("kitchen", "storage")]
        if getattr(B, "bar", None):
            rects.append(B.bar["box"])
        T = PR.wall_t(B.plan)[0]
        W, H = B.plan["w"] * 1000, B.plan["d"] * 1000
        box = (max(0, min(q[0] for q in rects) - T), max(0, min(q[1] for q in rects) - T),
               min(W, max(q[2] for q in rects) + T), min(H, max(q[3] for q in rects) + T))
        sc = next((s for s in (40, 50, 75) if (box[2] - box[0]) / s + 20 + 160 <= vw and (box[3] - box[1]) / s + 34 <= vh), 100)
        D = PR.Builder(sc)
        dx, dy = x0 + 20 * sc - box[0], (vh - 8) * sc - box[3]
        m = lambda p, dx=dx, dy=dy: (p[0] + dx, p[1] + dy)
        MEP._fragment(D, B, box, rects, m, sc / B.sc)
        rows = equipment_rows([B])
        _tags(D, B, m, rects, {k: i for i, k, _ in rows})
        yes = lambda v: "+" if v else "-"
        body = [(str(i), EQUIP[k][0], f"{EQUIP[k][1]}x{EQUIP[k][2]}x{EQUIP[k][3]}" if EQUIP[k][1] else "зургаар", str(n),
                 f"{EQUIP[k][5] / 1000:g}" if EQUIP[k][5] else "-", yes(EQUIP[k][6]), yes(EQUIP[k][7]), f"Ø{EQUIP[k][8]}" if EQUIP[k][8] else "-")
                for i, k, n in rows]
        cols = [("№", 8), ("Нэр", 58), ("ӨxГxӨнд, мм", 28), ("Тоо", 9), ("кВт", 11), ("В1", 9), ("Т3", 9), ("Бохир", 13)]
        tx = x0 + (vw - 147) * sc
        y = PR._table(D, tx, (vh - 12) * sc, "Тоног төхөөрөмж", cols, body)
        for i, t in enumerate(("кВт: нэг ширхгийн чадал. В1 хүйтэн ус, Т3 халуун ус.", "Хэмжээ, чадал жишиг. Худалдаж авсан загварын паспортоор солино.",
                               "Цайвар шугам: тавцангийн доорх төхөөрөмж, дээрх сорогч.")):
            D.text("A-ANNO-TABL", t, (tx, y - D.h(5 + 4.6 * i)), 2.0, "l")
        bar_ = getattr(B, "bar", None)
        if bar_:                                    # барын хэмжээс: урт, гүний гинж
            loc = Loc(bar_["box"], bar_["side"])
            chain = [0, BACK_D, BACK_D + WORK, BAR_D]
            low = bar_["open_low"]
            q0 = 0 if low else loc.Q
            off = (-1 if low else 1) * D.h(7)
            for a, b in zip(chain, chain[1:]):
                p, q, t = m(loc.pt(a, q0)), m(loc.pt(b, q0)), m(loc.pt((a + b) / 2, q0 + off))
                D.dim(p, q, t)
            p, q, t = m(loc.pt(BAR_D, 0)), m(loc.pt(BAR_D, loc.Q)), m(loc.pt(BAR_D + D.h(8), loc.Q / 2))
            D.dim(p, q, t)
        ttl = "Бар, гал тогооны төхөөрөмж" + (f", {li + 1}-р давхар" if len(floors) > 1 else "")
        D.text(TX, f"{ttl}  М 1:{sc}", (x0 + 20 * sc + (box[2] - box[0]) / 2, (vh - 8) * sc - (box[3] - box[1]) - D.h(16)), 4.0)
        out.append((ttl, D, (x0 + vw * sc / 2, vh * sc / 2), sc))
        x0 += vw * sc + 5000
    return out


def floor_points(B):
    """Урд тавцангийн кассын болон хөргөлттэй тавиурын шалны залгуур."""
    for key, box in B.equip:
        if key in ("pos", "showcase"):
            x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            B.pl("I-ELEC", [(x - 130, y - 130), (x + 130, y - 130), (x + 130, y + 130), (x - 130, y + 130)])
            B.line("I-ELEC", (x - 130, y), (x + 130, y))


# ---------- Цахилгааны ачаалал ----------
def watts():
    return {"eq_" + k: (v[0], v[5]) for k, v in EQUIP.items() if v[5]}


def loads(floors):
    """{түлхүүр: [тоо, [өрөөний дугаар]]}"""
    out = {}
    for B in floors:
        for k, box in getattr(B, "equip", []):
            if not EQUIP[k][5]:
                continue
            num = next((n for rect, _, n, _ in B.room_rects if PR._overlap(rect, box)), "-")
            e = out.setdefault("eq_" + k, [0, []])
            e[0] += 1
            if num not in e[1]:
                e[1].append(num)
    return out


# ---------- Дэталь ----------
MATERIALS = [
    ("1", "Нүүрэн хавтан: чийгэнд тэсвэртэй МДФ 18 мм, модон өнгөлгөө"),
    ("2", "Тавцан: хиймэл чулуу 12 мм + фанер 18 мм"),
    ("3", "Цоколь h=100, зэвэрдэггүй ган"),
    ("4", "Каркас: төмөр хоолой 40x40x2, нунтаг будаг"),
    ("5", "Тавцангийн доорх хөргөгч (жагсаалтаар)"),
    ("6", "Кабелийн суваг, тавцанд Ø60 нүх"),
    ("7", "Хөөсөнцөр суудал 120 мм, өндөр нягттай, арчигддаг бүрээс"),
    ("8", "Түшлэг: хөөс 60 мм, фанер 12 мм"),
    ("9", "Ширээний тавцан: модон өнгөлгөө 30 мм, ус тэсвэртэй лак"),
    ("10", "Ширээний хөл: ширэм суурь, Ø60 багана"),
]


def _bar_detail(D, L):
    """Барын урд тавцан: зочны тал, огтлол, дээрээс."""
    rc, cut, call, dims = DT._rc, DT._cut, DT._call, DT._dims
    h, H, low, lh = D.B.h, 1100, DT.LOW_W, DT.LOW_H
    sc = EQUIP["showcase"][1] if L > low + EQUIP["showcase"][1] + 900 else 0
    s0 = low + 40
    D.pl(F, rc(0, 100, low, lh))
    D.line(F, (0, lh - 30), (low, lh - 30))
    x = low
    if sc:
        D.pl(F, rc(low, 100, s0, H))
        D.pl(EQ, rc(s0, 0, s0 + sc, 1300))
        for z in (450, 750, 1020):
            D.line(EQ, (s0 + 40, z), (s0 + sc - 40, z))
        x = s0 + sc
    D.pl(F, rc(x, 100, L, H - 30))
    D.pl(F, rc(x, H - 30, L, H))
    D.pl(F, rc(40, 0, L - 40, 100))
    n = max(1, round((L - x) / 300))
    for k in range(1, n):
        u = x + (L - x) * k / n
        D.line("I-CLNG", (u, 100), (u, H - 30))
    D.line(DT.DS, (-h(3), 0), (L + h(3), 0))
    dims(D, [0, low, x, L] if sc else [0, low, L], 0, -h(8))
    dims(D, [0, L], 0, -h(15))
    dims(D, [0, lh], 0, -h(8), True)
    dims(D, [0, 100, H], L, L + h(8), True)
    DT._title(D, "Нүүр (зочны талаас)", 0, 1300 + h(5))
    # дээрээс
    y = -h(28) - FRONT_D
    D.pl(F, rc(0, y, L, y + FRONT_D))
    D.line(F, (low, y), (low, y + FRONT_D))
    D.line(F, (x, y + 300), (L, y + 300))
    D.pl(EQ, rc((low - 400) / 2, y + 250, (low + 400) / 2, y + 650))
    if sc:
        D.pl(EQ, rc(s0, y, s0 + sc, y + FRONT_D))
        D.text(TX, "Хөргөлттэй тавиур", (s0 + sc / 2, y + FRONT_D / 2), 1.8)
    D.text(TX, "Касс", (low / 2, y + 450), 1.8)
    D.text(TX, "Захиалга гаргах хэсэг", ((x + L) / 2, y + 150), 2.0)
    dims(D, [y, y + 300, y + FRONT_D], L, L + h(8), True)
    DT._title(D, "Дээрээс (доод талд зочин)", 0, y - h(6))


def _bar_section(D):
    rc, cut, call, dims = DT._rc, DT._cut, DT._call, DT._dims
    h, H, W = D.B.h, 1100, FRONT_D
    D.line(DT.DS, (-h(6), 0), (W + h(4), 0))
    cut(D, 0, 100, 18, H - 30)
    cut(D, -40, H - 30, 300, H)
    cut(D, 18, 870, W, 900)
    cut(D, 282, 900, 300, H - 30)
    D.pl(F, rc(40, 0, 58, 100))
    D.pl(F, rc(20, 100, 60, 870))
    D.pl(EQ, rc(80, 20, W - 20, 850))
    D.pl(F, rc(120, 905, 260, 965))
    dims(D, [0, 300, W], 0, -h(8))
    dims(D, [0, 900, H], W, W + h(8), True)
    call(D, "1", (9, 600), (-h(9), 640))
    call(D, "2", (100, H - 12), (300 + h(9), H + h(3)))
    call(D, "3", (49, 50), (-h(9), 90))
    call(D, "4", (40, 350), (-h(9), 370))
    call(D, "5", (W / 2, 450), (W / 2 + h(3), 560))
    call(D, "6", (190, 935), (-h(9), 960))
    DT._title(D, "Огтлол 1-1", 0, H + h(9))


def _banq_detail(D):
    rc, cut, call, dims = DT._rc, DT._cut, DT._call, DT._dims
    h = D.B.h
    D.line(DT.DS, (-h(3), 0), (1700 + h(3), 0))
    D.line(DT.DS, (0, 0), (0, 1300))
    cut(D, 20, 100, 38, 1100)
    D.pl(F, rc(38, 450, 110, 1100))
    cut(D, 20, 312, 600, 330)
    D.pl(F, rc(110, 330, 600, 450))
    cut(D, 560, 100, 578, 312)
    D.pl(F, rc(500, 0, 518, 100))
    D.pl(F, rc(550, 720, 1250, 750))
    D.pl(F, rc(870, 20, 930, 720))
    D.pl(F, rc(680, 0, 1120, 20))
    D.pl(F, rc(1280, 430, 1700, 460))
    D.pl(F, rc(1660, 460, 1700, 820))
    for x in (1300, 1665):
        D.line(F, (x, 0), (x, 430))
    dims(D, [0, 600, 1250, 1700], 0, -h(8))
    dims(D, [0, 450, 1100], 0, -h(8), True)
    dims(D, [0, 750], 1700, 1700 + h(8), True)
    call(D, "7", (420, 390), (420, 620))
    call(D, "8", (75, 900), (330, 960))
    call(D, "9", (1000, 740), (1000, 960))
    call(D, "10", (900, 350), (1100, 350))
    DT._title(D, "Огтлол 2-2: буйдан, 2 суудлын ширээ", 0, 1300 + h(4))


def _table_detail(D):
    rc, dims = DT._rc, DT._dims
    h = D.B.h
    D.line(DT.DS, (-h(3), 0), (1200 + h(3), 0))
    D.pl(F, rc(0, 720, 1200, 750))
    for x in (250, 950):
        D.pl(F, rc(x - 30, 20, x + 30, 720))
        D.pl(F, rc(x - 210, 0, x + 210, 20))
    dims(D, [0, 1200], 0, -h(8))
    dims(D, [0, 750], 1200, 1200 + h(8), True)
    DT._title(D, "4 суудлын ширээ, нүүр", 0, 750 + h(5))
    y = -h(17) - 485 - 750
    D.pl(F, rc(0, y, 1200, y + 750))
    for u in (0.27, 0.73):
        for v in (y - 260, y + 1010):
            D.pl(F, rc(1200 * u - 225, v - 225, 1200 * u + 225, v + 225))
    dims(D, [y, y + 750], 1200, 1200 + h(8), True)
    DT._title(D, "Дээрээс", 0, y - 485 - h(5))


def detail_sheets(floors, x0):
    """[(нэр, Builder, төв, масштаб)]: бар; буйдан, ширээ, материал."""
    import jarvis_elev as EL
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    out = []

    def page(sc):
        D = EL._Elev(sc)
        x = x0 + sum(vw * s + 5000 for *_, s in out)
        out.append((f"Тавилгын дэталь {len(out) + 1}", D, (x + vw * sc / 2, vh * sc / 2), sc))
        return D, x
    L = next((B.bar["L"] for B in floors if getattr(B, "bar", None)), 0)
    if L:
        sc = next((s for s in (20, 25, 30, 40) if L / s + 120 + FRONT_D / s <= vw), 50)
        D, x = page(sc)
        D.text(TX, f"ТД-1 Барын урд тавцан, {L:.0f} мм", (x + 14 * sc, (vh - 6) * sc), 3.5, "l")
        _bar_detail(D.sub(x + 16 * sc, (vh - 24) * sc - 1300), L)
        _bar_section(D.sub(x + (vw - 26) * sc - FRONT_D, (vh - 24) * sc - 1300))
        for i, s in enumerate((f"Кассын {DT.LOW_W} мм намхан хэсэг (h={DT.LOW_H}): тэргэнцэртэй зочинд, ADA 904.4.1 (АНУ, гадаад жишиг).",
                               "Хөргөгч, тавиурын нүхийг худалдаж авсан загварын хэмжээгээр батална.")):
            D.text(TX, s, (x + 14 * sc, (10 - 5 * i) * sc), 2.0, "l")
    sc = 20
    D, x = page(sc)
    D.text(TX, "ТД-2 Буйдан", (x + 14 * sc, (vh - 6) * sc), 3.5, "l")
    _banq_detail(D.sub(x + 18 * sc, (vh - 22) * sc - 1300))
    D.text(TX, "ТД-3 Ширээ 1200x750", (x + 170 * sc, (vh - 6) * sc), 3.5, "l")
    _table_detail(D.sub(x + 178 * sc, (vh - 22) * sc - 750))
    y = PR._table(D, x + 14 * sc, (vh - 122) * sc, "Материал, холбоос (санал)", [("№", 10), ("Нэр", 128)], MATERIALS)
    D.text(TX, "Үйлдвэрлэхийн өмнө бүх хэмжээг газар дээр нь хэмжиж, үйлдвэрлэгчийн ажлын зургаар батална.", (x + 14 * sc, y - D.h(6)), 2.0, "l")
    return out


import jarvis_shop  # noqa: E402,F401  дэлгүүр, салон, спагийн тоног төхөөрөмжийг EQUIP, FIXTURES-д нэмнэ
