"""JARVIS: "Хибрид байшин" чадвар. Нэг байшинд хоёр хийцийг хольж, материал бүрийг тохирох газарт нь хэрэглэнэ.

"hibrid baishin haruul"                         → 4 хослолын зураг
"12x10 2 davhar hibrid baishin zur"             → айлын бүрэн иж бүрдэл, хибрид ханатай
"hibrid hiitsiin zurag garga", "2-r hoslol"     → 3D, үе давхарга, угсралт, хоёр материалын уулзварын 3D ба 2D зангилаа, материалын тоо
"hibrid baishin barih argachlal"                → барих дараалал (jarvis_technews.GUIDES)
"shine tehnologi haruul"                        → дэлхийн шинэ материал, технологи (jarvis_technews)

4 хослолыг JARVIS санал болгосон. Зураг, хуудас нь jarvis_buildtech-ийн хөдөлгүүрээр.
"""
import re

import jarvis_buildtech as T
import jarvis_facade as F
import jarvis_iso as I
import jarvis_metal as M

HEALTH = [
    ("draw", "Хибрид байшин: бетон + мод", "12x10 2 davhar hibrid beton mod hiitsiin zurag zur", {"sheets": 8}),
    ("draw", "Хибрид байшин: метал рам + СИП", "12x10 2 davhar hibrid metal sip hiitsiin zurag zur", {"sheets": 8}),
    ("draw", "Хибрид байшин: бетон рам + блок", "12x10 1 davhar hibrid beton blok hiitsiin zurag zur", {"sheets": 8}),
    ("draw", "Хибрид байшин: мод + метал дам нуруу", "12x10 1 davhar hibrid mod metal hiitsiin zurag zur", {"sheets": 8}),
    ("draw", "Хибрид байшингийн иж бүрдэл", "autocad deer 2 davhar 12x10 hibrid baishin zur", {"plan": "tech", "sheets": 20}),
    ("draw", "Хибрид хослолууд", "hibrid baishin haruul", {"files": "png"}),
]

TECH = {
    "concframe": ("Хибрид: бетон + мод", lambda n: ["conc"] + ["frame405"] * (n - 1), [], "1-р давхар бетон, дээд давхар модон каркас. Доод хэсэг нь бат, дээд хэсэг нь хөнгөн."),
    "steelsip": ("Хибрид: метал рам + СИП", lambda n: ["steelsip"] * n, [], "Метал рам ачааг, СИП дулааныг авна. Том цонх, өргөн зайд тохиромжтой, хурдан."),
    "rcblock": ("Хибрид: бетон рам + блок", lambda n: ["rcblock"] * n, [], "Төмөр бетон рам ачааг, хөнгөн блок дулааныг авна. Материал нь олдоц сайтай."),
    "woodsteel": ("Хибрид: мод + метал дам нуруу", lambda n: ["frame"] * n, [], "Модон каркас, том өрөөний дээгүүр метал дам нуруу. Баганагүй том зочны өрөө гарна."),
}
ORDER = tuple(TECH)
WORDS = ["хибрид", "hibrid", "hybrid", "гибрид", "gibrid", "haibrid", "хайбрид", "hibrit", "hybryd"]
PAIRW = ["хослол", "hoslol", "hosolson", "хосолсон", "холимог", "holimog"]
WOOD, STEEL, CONC = ["мод", "mod!", "modon", "modtoi", "каркас", "karkas"], ["метал", "metal", "төмөр рам", "tomor ram", "tumur ram", "ган!", "gan!", "steel"], ["бетон", "beton", "цутгамал", "tsutgamal"]
BLOCK, SIP = ["блок", "blok", "block"], ["сип", "sip!", "sips", "sendvich", "сэндвич", "сендвич", "sandwich"]
DROP = WORDS + PAIRW + ["метал", "metal", "tomor ram", "tumur ram", "төмөр рам", "бетон", "beton", "сэндвич", "sendvich", "sandwich", "модон", "modon", "блок", "blok", "block", "мод!", "mod!", "ган!", "gan!", "steel", "karkas", "каркас", "сип!", "sip!"]
OLD = ["дүнз", "dunz", "дүнзэн", "тоосго", "toosgo", "шавар байшин", "shavar baishin", "шавар тоосго", "shavar toosgo", "сырц", "vakon", "сүрэл", "surel", "уламжлалт", "ulamjlalt", "хуучин", "huuchin"]


def known(t, has):
    return has(t, WORDS) or has(t, PAIRW) and has(t, T.HOUSEW + T.SHEETW)


def combo(t, has):
    """Нэрлэсэн хослол эсвэл None."""
    t = re.sub(r"\b\w*(?:karkas|каркас)\w*", " modon ", t)
    m = re.search(r"(?<!\d)([1-4])\s*-?\s*(?:р|r|dugaar|дугаар)\w*\s*(?:хослол|hoslol|хибрид|hibrid|hybrid|hiits|хийц)", t)
    if m:
        return ORDER[int(m.group(1)) - 1]
    if has(t, SIP):
        return "steelsip"
    if has(t, BLOCK):
        return "rcblock"
    if has(t, CONC) and has(t, WOOD):
        return "concframe"
    if has(t, STEEL) and has(t, WOOD):
        return "woodsteel"
    return "steelsip" if has(t, STEEL) else None


def named(t, has):
    return (combo(t, has) or "concframe") if known(t, has) else None


def request(t, has, live=False, shown=False):
    size, kind = re.search(r"\d\s*x\s*\d", t), named(t, has)
    if has(t, T.SHOW) and not size:
        return {"do": "show", "what": "hybrid"}
    if not size and has(t, ["болго", "bolgo", "соль", "soli"]):
        return {"do": "edit", "kind": kind, "auto": not combo(t, has)}
    if has(t, T.SHEETW) and has(t, T.TASK):
        return {"do": "draw", "kind": kind}
    if not has(t, T.TASK) and len(t.split()) <= 4:
        return {"do": "show", "what": "hybrid"}
    return None


def why_not(kind, floors):
    if kind == "concframe" and floors < 2:
        return "Бетон + мод хослолд дор хаяж 2 давхар хэрэгтэй: доод нь бетон, дээд нь модон каркас. 1 давхарт \"hibrid mod metal\", \"hibrid beton blok\", \"hibrid metal sip\" тохирно."
    return ""


def pick(kind, floors):
    """Хослол нэрлээгүй, давхарт нь таарахгүй бол тохирохыг."""
    return "woodsteel" if why_not(kind, floors) else kind


def beam(S):
    """Мод + метал: урд эгнээний хамгийн өргөн өрөөний дундуур, урд хананаас дотор хана хүртэл."""
    rooms = [r for r in S["plan"]["levels"][0]["rooms"] if r["y"] < 0.05]
    r = max(rooms, key=lambda r: (F.PR._fold("зочны") in F.PR._fold(r["name"]), r["w"]))
    lo, hi, mid = r["x"] * 1000 + 900, (r["x"] + r["w"]) * 1000 - 900, (r["x"] + r["w"] / 2) * 1000
    busy = [(o["u0"] - 260, o["u1"] + 260) for o in S["ops"]["front"]]
    free = [x for x in range(int(lo), int(hi), 50) if not any(a < x < b for a, b in busy)]
    x = float(min(free, key=lambda v: abs(v - mid))) if free else mid
    L = r["d"] * 1000 - S["t"]
    size = next((h for h in (200, 240, 300, 360) if L / h <= 20), 400)
    return {"x": x, "L": L, "name": f"IPE {size}", "h": float(size), "room": r["name"]}


# ---------- Уулзвар: 2D, М 1:10 ----------
def _j_concframe(D):
    """Доор бетон, дээр модон каркас: гадна дулаалга нэг шугамд, салхивчийн доод ирмэг торон хаалттай."""
    low, high = D.S["walls"][0], D.S["walls"][1]
    a, b = T.core(low)
    c, d = T.core(high)
    t, far = T.total_t(low), T.total_t(low) + 460
    ins = T.layers(high)[3][1] + 50.0
    D.strip(low, -680, -T.SLAB, skip=("wool", "render"))
    D.strip(low, -680, 0, skip=("conc", "plaster"))
    D.m("conc", a, -T.SLAB, far, 0)
    for z in (-T.SLAB + 35, -35):
        D.rod((a + 40, z), (far - 20, z), 5)
    for x in (a + 45, b - 45):
        D.dot(x, -T.SLAB + 55), D.dot(x, -55)
    if a > c - 1:                                            # бетоны дээд булангийн өмнөх зай: дүүжин бетон дээр бүтэн сууна
        c0 = a
    else:
        c0 = c
    D.m("seal", max(a, c0), 0, d, 8)
    D.m("wood", c, 8, d, 53)
    D.strip(high, 53, 480, low={"clad": 20, "vent": 20, "wind": 8, "wool": 8, "osb": 8, "svc": 8, "gyps": 14, "vap": 4})
    D.m("wood", c + 45, 53, d, 53.0)
    D.shape("flash", [(-30, -8), (ins, 12), (ins, 60), (ins + 4, 60), (ins + 4, 6), (-30, -14)])
    D.line("T-JOIN", (20, 14), (50, 14)), D.line("T-JOIN", (20, 18), (50, 18))
    D.bolt(((c0 + d) / 2, 62), ((c0 + d) / 2, -140))
    D.m("wool", t, 0, far, 30), D.m("osb", t, 30, far, 52)
    T._tag(D, [("render", (5, -420)), ("wool", (90, -120)), ("flash", (-20, -9)), ("clad", (10, 200)), ("wind", (50, 330))], -190)
    T._tag(D, [("bar", (t + 120, -35)), ("conc", (t + 250, -110)), ("bolt", ((c0 + d) / 2, -60)), ("seal", (d - 20, 4)), ("wood", (d - 30, 30)), ("vap", (T.spots(high)[-3][1], 160)), ("stud", (d - 60, 300)), ("osb", (t + 300, 41))], far + 110)
    D.dim(-T.SLAB, 0, (far, far + 50), True)


def _j_steelsip(D):
    """План: метал багана ба СИП. Багана бүхэлдээ дулаан талд."""
    wall = D.S["walls"][0]
    a, b = T.core(wall)
    t, L = T.total_t(wall), 900.0
    m = L / 2
    for k, p, q in T.spots(wall):
        if k == "steel":
            continue
        D.film((0, t - p), (L, t - p)) if p == q else D.m(k, 0, t - q, L, t - p)
    D.m("wood", m - 45, t - b + 15, m, t - a - 15), D.m("wood", m, t - b + 15, m + 45, t - a - 15)
    D.m("seal", m - 4, t - b, m + 4, t - a)
    y0, y1 = t - b - 100, t - b
    D.m("steel", m - 50, y0, m + 50, y1)
    D.rect(I.EDGE, m - 44, y0 + 6, m + 44, y1 - 6, ("A-ANNO-DIMS", "ANSI31", 4.0))
    D.m("seal", m - 50, y1, m + 50, y1 + 5)
    D.m("wool", 0, y0, m - 52, y1), D.m("wool", m + 52, y0, L, y1)
    for x in (m - 30, m + 30):
        D.bolt((x, t - a + 8), (x, y1 - 10))
    T._tag(D, [("clad", (120, t - 10)), ("wool", (120, t - 100)), ("osb", (120, t - a - 8)), ("pur", (120, t - (a + b) / 2)), ("gyps", (120, 6))], -150)
    T._tag(D, [("steel", (m + 47, y0 + 40)), ("seal", (m + 40, y1 + 2)), ("bolt", (m + 30, t - a - 40)), ("wood", (m + 30, t - (a + b) / 2 + 20)), ("vap", (L - 60, y1))], L + 130)


def _j_rcblock(D):
    """План: бетон багана ба блокон дүүргэлт, хөндий, уян холбоос."""
    wall = D.S["walls"][0]
    a, b = T.core(wall)
    t, L = T.total_t(wall), 1000.0
    for k, p, q in T.spots(wall):
        if k != "aac":
            D.m(k, 0, t - q, L, t - p)
    x0, x1 = 375.0, 625.0
    D.m("aac", 0, t - b, x0 - 15, t - a), D.m("aac", x1 + 15, t - b, L, t - a)
    D.m("seal", x0 - 15, t - b, x0, t - a), D.m("seal", x1, t - b, x1 + 15, t - a)
    D.m("conc", x0, t - b, x1, t - a)
    for x in (x0 + 45, x1 - 45):
        for y in (t - b + 45, t - a - 45):
            D.dot(x, y)
    D.poly("M-FAST", [(x0 + 35, t - b + 35), (x1 - 35, t - b + 35), (x1 - 35, t - a - 35), (x0 + 35, t - a - 35)])
    for x, w in ((x0, -1), (x1, 1)):
        y = t - (a + b) / 2
        D.bolt((x + 6 * w, y), (x - 60 * w, y)), D.m("bolt", min(x, x + 260 * w), y - 14, max(x, x + 260 * w), y - 10)
    T._tag(D, [("render", (100, t - 5)), ("wool", (100, t - 90)), ("aac", (100, t - (a + b) / 2 + 40)), ("plaster", (100, 7))], -150)
    T._tag(D, [("conc", (x1 - 90, t - a - 80)), ("bar", (x1 - 45, t - b + 45)), ("bolt", (x1 - 40, t - (a + b) / 2)), ("seal", (x1 + 8, t - a - 40)), ("bolt", (x1 + 200, t - (a + b) / 2 - 12))], L + 130)


def _j_woodsteel(D):
    """Босоо огтлол: метал дам нуруу модон хананд тулах."""
    S, wall = D.S, D.S["walls"][0]
    a, b = T.core(wall)
    t, h = T.total_t(wall), S["beam"]["h"]
    top, far = -90.0, t + 520
    bot = top - h
    D.strip(wall, -760, 0)
    D.m("wood", a, -760, b, bot - 10), D.m("wood", a, top, b, 0)
    D.m("wool", a, bot - 10, a + 60, top)
    D.m("steel", a + 60, bot - 10, b, bot)
    D.m("steel", a + 65, bot, far, bot + 12), D.m("steel", a + 65, top - 12, far, top)
    D.m("vent", a + 65, bot + 12, far, top - 12)
    D.m("wood", t + 60, bot + 12, t + 105, top - 12), D.m("wood", t + 330, bot + 12, t + 375, top - 12)
    D.m("osb", b, top, far, top + 22)
    for x in (a + 90, b - 15):
        D.bolt((x, bot + 14), (x, bot - 110))
    D.film((b, -760), (b, bot - 20)), D.film((b, top + 26), (b, 0))
    T._tag(D, [("clad", (10, -120)), ("wool", (100, -300)), ("osb", (a - 6, -520))], -190)
    T._tag(D, [("steel", (far - 60, bot + 6)), ("wood", (t + 350, (bot + top) / 2)), ("osb", (far - 120, top + 11)), ("bolt", (b - 15, bot - 60))], far + 110)
    D.dim(bot, top, (far, far + 50), True)


JOINT = {"concframe": ("Уулзвар: бетон хана дээр модон каркас", _j_concframe), "steelsip": ("Уулзвар, план: метал багана ба СИП", _j_steelsip),
         "rcblock": ("Уулзвар, план: бетон багана ба блок", _j_rcblock), "woodsteel": ("Уулзвар: метал дам нуруу модон хананд", _j_woodsteel)}
WHY = {
    "concframe": ["Бетон чийг дамжуулдаг: дүүжингийн доор чийг тусгаарлагч тууз заавал.", "Гадна дулаалга хоёр давхарт нэг шугамд, тасралтгүй: хучилтын ирмэгээр хөлдөхгүй.", "Модон хэсгийн агаарын зайн доод амыг торлож, ус тусгаарлах тууз (отлив) хийнэ.",
                  "Анкерын голч, алхмыг инженер тогтооно."],
    "steelsip": ["Метал дулаан сайн дамжуулна: багана бүхэлдээ дулаалгын дотор талд байна.", "Метал ба OSB-ийн хооронд битүүмжлэх тууз: чимээ, конденсатаас хамгаална.", "СИП-ийн заадас баганын голд таарна, хөөс ба туузаар хоёр талаас нь битүүлнэ.",
                 "Метал рамыг галаас хамгаалах өнгөлгөөг инженер тогтооно."],
    "rcblock": ["Багана, блокийн хооронд 10-20 мм уян хөндий: рам хөдлөхөд блок хагарахгүй.", "Багана дулааны гүүр болдог тул гаднаас нь 150 мм-ээс багагүй тасралтгүй дулаална.", "Блокийг баганатай уян холбоосоор 2-3 үе тутам холбоно.", "Дүүргэлт ханан дээр рам ачаа өгөхгүй."],
    "woodsteel": ["Дам нурууны доор хос биш, 3 давхар модон тулаас, суурь хүртэл тасралтгүй.", "Металын үзүүр гадна хананд хөндлөн гарахгүй: өмнө нь 60 мм-ээс багагүй дулаалга.", "Мод хатаж суудаг, метал суудаггүй: модон дам нурууг метал дотор нь тэгш биш, бага зэрэг өндөр тавина.",
                  "Дам нурууны хэмжээ жишиг, инженер тооцно."],
}


def details(S):
    return [JOINT[S["kind"]]] if S["kind"] in JOINT else []


# ---------- Уулзвар: 3D ----------
def joint_scene(S):
    """Хоёр материалын уулзвар өнгөт 3D: дулаалга, өнгөлгөөг шаталж зүссэн."""
    k, s, pts, W = S["kind"], I.Scene(38.0, 24.0), {}, 1800.0
    no = T.NO
    if k == "concframe":
        low, high = T.layers(S["walls"][0]), T.layers(S["walls"][1])
        w = low[1][1]
        s.box("conc", 0, W, 0, 200, -800, -200), s.box("conc", 0, W, -500, 200, -200, 0)
        for x in range(1700, 0, -200):
            s.box("bar", x, x + 12, -500, -496, -110, -98, False)
        s.box("seal", 0, W, 0, 200, 0, 8), s.box("wood", 0, W, 5, 200, 8, 53)
        for x in (1200.0, 600.0, 0.0):
            s.box("wool", x + 45, min(W, x + 600), 5, 200, 53, 800), s.box("wood", x, x + 45, 5, 200, 53, 800)
        for x in (1500.0, 900.0, 300.0):
            s.box("bolt", x - 25, x + 25, 85, 135, 53, 62) if x < 350 else None
        s.box("osb", 420, W, 200, 212, 8, 760)
        s.box("wool", 700, W, 200, 200 + w, -800, 0)
        s.box("wool", 760, W, 212, 212 + high[3][1], 8, 700)
        s.box("render", 1100, W, 200 + w, 210 + w, -800, -10)
        y = 212 + high[3][1]
        s.box("wind", 1000, W, y, y + 2, 8, 640)
        for x in (1700.0, 1150.0):
            s.box("vent", x, x + 45, y + 2, y + 32, 14, 600)
        s.box("flash", 1000, W, y, y + 60, 4, 12)
        s.box("clad", 1320, W, y + 32, y + 52, 20, 560)
        pts = {no["conc"]: (200, 200, -500), no["seal"]: (120, 200, 4), no["wood"]: (22, 200, 420), no["stud"]: (300, 200, 600), no["bolt"]: (300, 135, 58), no["osb"]: (560, 212, 660), no["wool"]: (860, 200 + w, -400),
               no["render"]: (1500, 210 + w, -500), no["wind"]: (1080, y + 2, 560), no["vent"]: (1172, y + 32, 330), no["flash"]: (1060, y + 60, 8), no["clad"]: (1600, y + 52, 300)}
    elif k == "steelsip":
        a = 700.0
        s.box("steel", 0, W, -100, 0, 700, 800), s.box("steel", a - 50, a + 50, -100, 0, -700, 700)
        s.box("seal", a - 40, a + 40, 0, 5, -700, 700)
        for x0, x1 in ((a + 2, W), (260.0, a - 2)):
            s.box("osb", x0, x1, 5, 20, -700, 760), s.box("pur", x0, x1, 20, 140, -700, 760)
        s.box("wood", a - 45, a + 45, 22, 138, -700, 762)
        s.box("osb", a + 2, W, 140, 155, -700, 760), s.box("osb", 420, a - 2, 140, 155, -700, 760)
        for z in (500.0, 100.0, -300.0):
            s.disc("bolt", a - 25, 156, z, 14), s.disc("bolt", a + 25, 156, z, 14)
        w = T.layers(S["walls"][0])[3][1]
        s.box("wool", 1050, W, 155, 155 + w, -700, 680), s.box("wind", 1250, W, 155 + w, 157 + w, -700, 600)
        s.box("vent", 1420, 1465, 157 + w, 187 + w, -700, 540), s.box("clad", 1500, W, 187 + w, 207 + w, -700, 480)
        s.box("steel", 0, 260, -100, 0, 700, 800)
        pts = {no["steel"]: (120, 0, 750), no["osb"]: (500, 155, 400), no["pur"]: (330, 140, 300), no["wood"]: (a, 138, 755), no["bolt"]: (a + 25, 156, 100), no["wool"]: (1150, 155 + w, 400), no["wind"]: (1330, 157 + w, 500),
               no["vent"]: (1440, 187 + w, 200), no["clad"]: (1650, 207 + w, 100)}
    elif k == "rcblock":
        s.box("conc", 0, W, 0, 250, 700, 950), s.box("conc", 500, 750, 0, 250, -700, 700)
        for x in (710.0, 530.0):
            for y in (30.0, 205.0):
                s.box("bar", x, x + 16, y, y + 16, 950, 1100, False)
        for i in range(5):
            z = -700 + 280 * i
            s.box("aac", 765, W, 0, 250, z, z + 278), s.box("seal", 750, 765, 0, 250, z, z + 280)
            s.stroke((765 + (520 if i % 2 else 320), 250, z), (765 + (520 if i % 2 else 320), 250, z + 278), I.JOINT)
            s.box("aac", 0, 485, 0, 250, z, z + 278), s.box("seal", 485, 500, 0, 250, z, z + 280)
        for z in (-142.0, 418.0):
            s.box("bolt", 300, 560, 250, 254, z - 15, z + 15)
        w = T.layers(S["walls"][0])[1][1]
        s.box("wool", 1000, W, 250, 250 + w, -700, 860), s.box("render", 1400, W, 250 + w, 260 + w, -700, 760)
        pts = {no["conc"]: (620, 250, 100), no["bar"]: (538, 221, 1060), no["aac"]: (200, 250, 250), no["seal"]: (757, 250, 300), no["bolt"]: (330, 254, -142), no["wool"]: (1200, 250 + w, 500), no["render"]: (1600, 260 + w, 200)}
    elif k == "woodsteel":
        h = S["beam"]["h"]
        s.box("steel", 640, 760, -900, 40, -h, -h + 12), s.box("steel", 696, 704, -900, 40, -h + 12, -12), s.box("steel", 640, 760, -900, 40, -12, 0)
        for y in (-760.0, -360.0):
            s.box("wood", 704, W, y, y + 45, -h + 12, -12), s.box("wood", 0, 696, y, y + 45, -h + 12, -12)
        for x in (1500.0, 900.0):
            s.box("wood", x, x + 45, 0, 140, -900, 0)
        for x in (745.0, 700.0, 655.0):
            s.box("wood", x - 22, x + 23, 0, 140, -900, -h - 10)
        s.box("steel", 630, 770, 0, 140, -h - 10, -h)
        s.box("wood", 300, 345, 0, 140, -900, 0), s.box("wood", 0, W, 0, 140, 0, 90)
        s.box("wool", 1545, W, 0, 140, -900, 0), s.box("wool", 945, 1500, 0, 140, -900, 0)
        s.box("osb", 1050, W, 140, 152, -900, 90)
        w = T.layers(S["walls"][0])[3][1]
        s.box("wool", 1300, W, 152, 152 + w, -900, 40), s.box("clad", 1560, W, 182 + w, 202 + w, -900, -20)
        pts = {no["steel"]: (700, 40, -h / 2), no["wood"]: (660, 140, -700), no["osb"]: (1150, 152, -300), no["wool"]: (1420, 152 + w, -400), no["clad"]: (1700, 202 + w, -500)}
    return s, pts


def sheets(S, fit):
    if S["kind"] not in JOINT:
        return []

    def make(sc, x0):
        B = T.PR.Builder(sc)
        s, pts = joint_scene(S)
        bb = T._bb(s)
        D = T.Det(B, S, x0 - bb[0], -bb[1])
        s.draw(B, D.ox, D.oy)
        I._calls(D, s, pts, bb, B.h(11))
        M._title(B, JOINT[S["kind"]][0].replace(", план", ""), x0 + (bb[2] - bb[0]) / 2, -B.h(10), 3.5)
        x, y = x0 + bb[2] - bb[0] + B.h(32), bb[3] - bb[1] - B.h(6)
        y = T.PR._table(B, x, y, "Материал", [("№", 9), ("Материал", 100)], [(str(n), T.LEGEND[n]) for n in sorted(D.used)], row_mm=6) - B.h(9)
        B.text("A-ANNO-TABL", "Анхаарах зүйл", (x, y), 3.0, align="l")
        y -= B.h(6.5)
        rows = WHY[S["kind"]] + ([f"Дам нуруу {S['beam']['name']}, урт {S['beam']['L'] / 1000:.1f} м ({S['beam']['room'].lower()})."] if S.get("beam") else []) + [T.ENGINEER]
        for q in rows:
            for i, part in enumerate(T.PR._wrap(q, 62)):
                B.text("A-ANNO-TABL", ("- " if i == 0 else "  ") + part, (x, y), 2.5, align="l")
                y -= B.h(4.6)
            y -= B.h(1.2)
        return B
    B, sc = fit(make)
    return [("Уулзварын зангилаа 3D", B, sc)]


def board_scene(kind):
    """Каталогийн зураг: жишиг байшингийн уулзвар."""
    S = T.from_plan(T._box_plan(10.0, 8.0, 2, 3.0, "gable"), kind)
    return joint_scene(S)[0]


def picture(path):
    return T.picture(path, ORDER, "Хибрид байшин: 4 хослол", "Сонгох: \"12x10 2 davhar hibrid baishin zur\", \"hibrid metal sip hiitsiin zurag zur 12x10\"", 2)


def listing():
    short = [TECH[k][0].split(": ")[1] for k in ORDER]
    return "\n".join(f"{i}. {n[0].upper() + n[1:]}: {TECH[k][3]}" for i, (k, n) in enumerate(zip(ORDER, short), 1))
