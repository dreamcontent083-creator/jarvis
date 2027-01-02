"""JARVIS: 2026 оны чиг хандлага AutoCAD-ийн планд. Айлын ШИНЭ зурагт plan["trend"] = True бол тавилгын хэлбэр, байрлал эндхээр гарна.

Өнгө, хэв маягаас тусдаа: japandi, органик гэх мэт ямар ч орчин үеийн маягт үйлчилнэ. Сонгодог, уламжлалт маяг нэрлэвэл унтарна.
Тэмдэг байхгүй хуучин зураг өмнөх тавилгаараа хэвээр. Хоолны ширээнээс (eat) бусад тавилгын эзлэх хэмжээ өөрчлөгдөхгүй тул гарц, хэмжээс, түүвэр ижил дүрмээр тооцогдоно.
Чиглэлийг нийтлэлүүдээс өөрийн үгээр товчилсон (2027-01-01-нд уншсан), Монголын жижиг айл, өвөлд тохирохыг нь авсан.
"""
import math

import jarvis_catalog as CT

HEALTH = [
    ("draw", "2026 оны хэлбэртэй зочны өрөө", "autocad deer 6x4.5 zochnii oroo zur", {"plan": "trend", "sheets": 10}),
    ("draw", "2026 оны гал тогоо, кофены булан", "autocad deer 8x6 gal togoo zochnii oroo zur", {"plan": "trend isle", "sheets": 10}),
    ("draw", "Маяг нэрлээгүй айл дараалан 2 удаа 2026 оных", "autocad deer 6x4.5 zochnii oroo zur", {"after": "autocad deer 5x4 untlagiin oroo zur", "style": "trend_2026", "plan": "trend"}),
    ("draw", "Нэрлэсэн ретро маяг", "autocad deer 6x4.5 zochnii oroo zur, retro zagvartai", {"style": "mid_century", "sheets": 10}),
    ("draw", "Гал тогооны ширээ 4 хүнд, дугуй биш", "autocad deer 4x3 gal togoo zur", {"plan": "eat", "has": "_dining", "lacks": "_round_table"}),
    ("draw", "Сонгодог айлын ширээ ч дугуй биш", "autocad deer 6x5 gal togoo zochnii oroo zur, songodog zagvartai", {"plan": "eat", "has": "_dining", "lacks": "_round_table"}),
    ("draw", "Хуучин зургийг 2026 оных болгох", "2026 onii trend zagvart oruul", {"after": "autocad deer 6x4.5 zochnii oroo zur, songodog zagvartai", "changed": "trend", "sheets": 10}),
]
SRC = {
    "furniture": ("Homes & Gardens, 2026 оны тавилга", "https://www.homesandgardens.com/interior-design/furniture-trends-2026"),
    "living": ("Livingetc, 2026 оны зочны өрөө", "https://www.livingetc.com/ideas/living-room-trends-2026"),
    "kitchen": ("Builder, NKBA-ийн 2026 оны гал тогоо", "https://www.builderonline.com/design/consumer-trends/6-trends-for-the-2026-kitchen/"),
    "bedroom": ("Homes & Gardens, 2026 оны унтлагын өрөө", "https://www.homesandgardens.com/interior-design/bedrooms/bedroom-trends-2026"),
}
HOME = ("house", "apartment", None)
CLASSIC = ("modern_classic", "mongolian", "japanese", "hanok")          # өөрийн хэлбэртэй маягууд: нэрлэвэл тэр нь давуу
NO = ["трендгүй", "trendgui", "trendgvi", "хуучин хэлбэр", "huuchin helber"]
# Гал тогооны нүүрний оноо (jarvis_harmony): модон нүүр, ногоон, хөх өсөж, цагаан, хар ухарсан
FRONTS = {"oak": 0.5, "walnut": 0.4, "sage": 0.7, "olive": 0.7, "forest": 0.5, "dusty": 0.5, "clay": 0.3, "white": -0.6, "charcoal": -0.6, "blush": -0.5}
PANTRY = (600, 2150, 900, 1350)                # гүн, хаалганы дээд ирмэг, кофены нүхний доод ба дээд түвшин


def on(plan):
    return bool(plan and plan.get("trend")) and plan.get("purpose", "house") in HOME


def wanted(style, text, has):
    """Шинэ зурагт 2026 оны хэлбэр хэрэглэх эсэх."""
    return style not in CLASSIC and not has(text, NO)


# ---------- Дүрс (u: ханын дагуу, v: ханаас) ----------
def rounded(x0, y0, x1, y1, *r):
    """Дугуй булантай хүрээ. r: нэг эсвэл дөрвөн радиус (v бага талын зүүн, баруун, v их талын баруун, зүүн)."""
    lim = min(x1 - x0, y1 - y0) / 2
    a, b, c, d = (min(v, lim) for v in (r * 4)[:4])
    return [(round(x + q * math.cos(math.radians(t + 15 * k)), 1), round(y + q * math.sin(math.radians(t + 15 * k)), 1))
            for x, y, q, t in ((x0 + a, y0 + a, a, 180), (x1 - b, y0 + b, b, 270), (x1 - c, y1 - c, c, 0), (x0 + d, y1 - d, d, 90)) for k in range(7)]


def tables(L, D=1900):
    """Буйдангийн өмнөх хоёр дугуй ширээ: [(u, v, радиус)], мм. Рендер яг үүгээр."""
    return [(L / 2 - 170, D - 300, 300), (L / 2 + 330, D - 220, 200)]


def _sofa_set(L, D):
    q = D - 1000
    out = [("pl", rounded(0, 0, L, q, 280, 280, 200, 200)), ("pl", rounded(200, 230, L - 200, q, 180, 180, 90, 90))]
    out += [("line", (200 + (L - 400) * k / 3, 230), (200 + (L - 400) * k / 3, q)) for k in (1, 2)]
    return out + [("circle", (u, v), r) for u, v, r in tables(L, D)]


def _armchair(L, D):
    return [("pl", rounded(0, 0, L, D, 330, 330, 220, 220)), ("pl", rounded(150, 190, L - 150, D, 200, 200, 150, 150))]


def _bed(L, D):
    """Зөөлөн түшлэг, дугуй дэр, хөлийн талын бүтээлэг."""
    w = (L - 180) / 2 if L > 1200 else L - 120
    out = [("pl", rounded(0, 0, L, D, 40, 40, 90, 90)), ("line", (0, 90), (L, 90)), ("pl", rounded(60, 140, 60 + w, 520, 90))]
    if L > 1200:
        out.append(("pl", rounded(L - 60 - w, 140, L - 60, 520, 90)))
    return out + [("line", (0, 680), (L, 680)), ("line", (0, D - 620), (L, D - 620)), ("line", (0, D - 220), (L, D - 220))]


def _seat(x0, y0, x1, y1, up):
    """Дугуй нуруутай сандал. up: нуруу нь v бага талдаа."""
    a, b = (210, 90) if up else (90, 210)
    return ("pl", rounded(x0, y0, x1, y1, a, a, b, b))


def table(L, D):
    """Хоолны ширээний (урт, өргөн), сандлын зайгүй. L < D: үзүүрийн зайгүй, өргөн нь үргэлж 800."""
    return (L, 800) if L < D else (L - 900, D - 1100)


def eat(plan, L, D):
    """Хоолны ширээ: {"u": үзүүрийн зай, "side": нэг талын сандал, "r": булангийн радиус, "v": ширээний ирмэг хүртэлх зай}, мм. Шинэ планд (eat) нэг хүнд 600 мм; L < D бол үзүүрийн зайгүй нягт хувилбар."""
    u = 0 if L < D else 450
    (w, deep), new = table(L, D), bool(plan and plan.get("eat"))
    shop = new and CT.dims(plan, "dtable") == (w, deep)         # дэлгүүрийн ширээ тэгш өнцөгт
    r = 0 if not on(plan) else 60 if shop or not new and (L, D) != (2400, 1900) else 300 if w < 1500 else 400
    return {"u": u, "side": max(2, min(4, int(w // 600))) if new else 3, "r": r, "v": (D - deep) / 2}


def _dining(L, D, plan=None):
    q = eat(plan or {"trend": True}, L, D)
    box = lambda a, b, c, d: ("pl", [(a, b), (c, b), (c, d), (a, d)])
    v, w = q["v"], L - 2 * q["u"]
    top, c0 = (q["u"], v, L - q["u"], D - v), min(50, v - 400)       # багахан зайд сандал ширээн доогуураа орсон
    out = [("pl", rounded(*top, q["r"])) if q["r"] else box(*top)]
    for k in range(q["side"]):
        c = q["u"] + w * (k + 0.5) / q["side"]
        for v0, v1, up in ((max(c0, 0), v - 50 if v >= 550 else v, True), (D - v + 50 if v >= 550 else D - v, D - max(c0, 0), False)):
            out.append(_seat(c - 220, v0, c + 220, v1, up) if q["r"] else box(c - 220, v0, c + 220, v1))
    return out


def _round_table(L, D):
    """Дугуй ширээ Ø800, дөрвөн талдаа дугуй нуруутай сандал."""
    c, out = L / 2, [("circle", (L / 2, L / 2), 400), ("circle", (L / 2, L / 2), 130)]
    out += [_seat(c - 225, 0, c + 225, 450, True), _seat(c - 225, L - 450, c + 225, L, False)]
    return out + [("pl", rounded(0, c - 225, 450, c + 225, 210, 90, 90, 210)), ("pl", rounded(L - 450, c - 225, L, c + 225, 90, 210, 210, 90))]


def _pantry(L, D):
    """Таазанд тулсан агуулахын шүүгээ, голдоо кофены нүхтэй."""
    return [("pl", [(0, 0), (L, 0), (L, D), (0, D)]), ("line", (0, 0), (L, D)), ("line", (0, D - 40), (L, D - 40)), ("circle", (L / 2, D / 2), 90)]


SHAPE = {f.__name__: f for f in (_sofa_set, _armchair, _bed, _dining, _round_table)}
LABEL = {"_sofa_set": "Буйдан, 2 дугуй ширээтэй", "_armchair": "Дугуй түшлэгтэй сандал", "_bed": "Ор, зөөлөн түшлэгтэй", "_dining": "Зууван ширээ, 6 сандалтай"}


def shape(plan, fn):
    """Зурах функц: 2026 оны хэлбэр байвал тэр, үгүй бол өгсөн нь."""
    if fn.__name__ == "_dining" and plan and (on(plan) or plan.get("eat")):
        return lambda L, D: _dining(L, D, plan)
    return SHAPE.get(fn.__name__, fn) if on(plan) else fn


def label(plan, name, L=None, D=None):
    if name == "_dining" and plan and plan.get("eat"):
        return ("Зууван" if on(plan) and eat(plan, L or 2700, D or 2000)["r"] > 60 else "Хоолны") + " ширээ" + (f", {2 * eat(plan, L, D)['side']} сандалтай" if L else "")
    return LABEL.get(name) if on(plan) else None


def doors(L):
    return max(1, round(L / 450))


def elev(pl, ln, a, b, face, top):
    """Агуулахын шүүгээний нүүр: доод, дээд хаалга, голд нь гэрэлтэй кофены нүх."""
    _, mid, z0, z1 = PANTRY
    pl(a, 0, b, top)
    if not face:
        return
    ln((a, 100), (b, 100))
    pl(a + 20, z0, b - 20, z1)
    ln((a + 20, z0 + 30), (b - 20, z0 + 30))
    if top - mid > 150:
        ln((a, mid), (b, mid))
    for k in range(1, doors(b - a)):
        u = a + (b - a) * k / doors(b - a)
        ln((u, 100), (u, z0)), ln((u, z1), (u, top))


# ---------- Байрлал (R: jarvis_house._Room) ----------
TURN = {"back": ("left", "right"), "front": ("left", "right"), "left": ("front", "back"), "right": ("front", "back")}      # багцын эхэн, төгсгөл талд нуруугаа хандуулна


def chairs(R, side, sofa, fn, most):
    """Түшлэгтэй сандлыг намхан ширээний хажууд, буйдан руу эгц: ярианы бүлэг. Ард нь хана эсвэл ≥0.7 м (том хоолны ширээтэй шинэ планд 0.6 м) гарц. Тавьсан тоо."""
    x0, y0, x1, y1 = R.rect
    flat, n, S, P = side in ("back", "front"), 0, 800, 600 if R.B.plan.get("eat") else 700
    lo, hi = (sofa[0], sofa[2]) if flat else (sofa[1], sofa[3])
    v = {"back": y1 - 1200 - S, "front": y0 + 1200, "left": x0 + 1200, "right": x1 - 1200 - S}[side]
    for back in sorted(TURN[side], key=lambda b: -R.from_door(sofa) if b == TURN[side][0] else 0):
        first = back == TURN[side][0]
        for gap in (100, 200, 300, 400):
            u = lo - gap - S if first else hi + gap
            box = (u, v, u + S, v + S) if flat else (v, u, v + S, u + S)
            edge = (u - (x0 if flat else y0)) if first else ((x1 if flat else y1) - u - S)
            if edge < 0 or not R.ok(box, box, False):
                continue
            strip = {"left": (box[0] - P, box[1], box[0], box[3]), "right": (box[2], box[1], box[2] + P, box[3]),
                     "front": (box[0], box[1] - P, box[2], box[1]), "back": (box[0], box[3], box[2], box[3] + P)}[back]
            hit = any(q[0] < strip[2] and q[2] > strip[0] and q[1] < strip[3] and q[3] > strip[1] for q in R.solid)
            if 200 <= edge < P or hit:
                continue
            R.draw(back, box, fn, S, S, 0)
            n += 1
            break
        if n >= most:
            break
    return n


def pantry(R, kit, near):
    """Агуулах, кофены шүүгээг гал тогооны эгнээтэй залгаа тавина; 0.4 м-ээс хол бол тавихгүй. kit: (тал, хүрээ), near: хөргөгч, тавцангийн хүрээнүүд."""
    far = lambda q: min(math.hypot(max(q[0] - b[2], b[0] - q[2], 0), max(q[1] - b[3], b[1] - q[3], 0)) for b in near)
    for L in (1200, 900, 600):
        got = [t for t in R.spots(L, PANTRY[0], 700, True, (kit[0],)) if far(t[2]) <= 400]
        if got:
            _, _, box = min(got, key=lambda t: far(t[2]))
            return R.draw(kit[0], box, _pantry, L, PANTRY[0], 700)
    return None


# ---------- Тайлбар ----------
def used(plan, names):
    """Зурагт БОДИТООР орсон 2026 оны шийдлүүд. names: зурсан тавилгын нэрс."""
    if not on(plan):
        return []
    rows = (("_sofa_set", "дугуйрсан буйдан, хоёр дугуй ширээ"), ("_armchair", "дугуй түшлэгтэй сандалтай суух булан"), ("_dining", "зууван хоолны ширээ"),
            ("_island", "аралтай гал тогоо"), ("_pantry", "таазанд тулсан агуулахын шүүгээ, кофены нүхтэй"), ("_bed", "зөөлөн өргөн түшлэгтэй ор"))
    return [t for k, t in rows if k in names]
