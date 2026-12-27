"""JARVIS: гэрлийн сан. Оффис, айл, баар, кофе шоп, рестораны унжсан, чимэглэлийн гэрлийн төрлүүд: хэлбэр, хэмжээ, гэрлийн хүч, өлгөх өндөр.

Нэг төрлийн хэлбэр (PARTS) нь ханын дэлгээс, гэрлийн төрлийн хуудас, сонголтын зураг, 3D рендерт дөрвүүлэнд нь ижил ордог.
plan["lamps"] = {байр: төрөл}: байр нь PLACES, төрөл нь LAMPS-ийн түлхүүр. Хэмжээ мм. Вт, лм нь ердийн LED-ийн жишиг, худалдаж авах
загварын паспортоор солино.

plan["shades"] = {"table"|"floor": төрөл}: ширээний, шалны абажур (SHADES). Зөвхөн рендерт орно; сонгоогүй бол хэв маягаар нь өрөө бүрт өөр.

Өлгөх өндөр, хэмжээний дүрэм (эх сурвалж хуудсан дээр бичигдэнэ): ширээ, тавцангаас 30-36 инч (760-910 мм) дээш; дугуй гэрэл ширээний
өргөний 1/2-2/3; хүн явдаг газарт доод ирмэг шалнаас 7 фут (2130 мм)-аас доошгүй; тавцан дээр төв хооронд 24-30 инч (610-760 мм).
"""
import math

PLACES = {   # байр: (нэр, доод ирмэгийн өндөр, товчилсон тайлбар)
    "table": ("ширээ", 1550, "ширээнээс 800"), "bar": ("барын тавцан", 1900, "тавцангаас 800"),
    "reception": ("хүлээн авах тавцан", 1900, "тавцангаас 800"), "meeting": ("хурлын ширээ", 1650, "ширээнээс 900"),
    "living": ("зочны өрөө", 2150, "шалнаас ≥ 2130"), "bedroom": ("унтлагын өрөө", 2150, "шалнаас ≥ 2130"), "island": ("гал тогооны арал", 1700, "аралаас 800"),
}
PLACE_WORDS = {
    "island": ["арал", "арлын", "aral!", "arald", "arali", "aralyn", "arlin", "arliin", "arlyn"],
    "bar": ["барын", "bariin", "баар", "baar", "бар!", "bar!", "тавцан", "tavtsan", "counter"],
    "reception": ["ресепш", "resepsh", "reception", "хүлээн авах", "huleen avah"],
    "meeting": ["хурлын", "hurliin", "hurlin", "meeting"],
    "living": ["зочны өрөө", "zochnii uruu", "zochnii oroo", "zochny", "том өрөө", "tom uruu", "living"],
    "bedroom": ["унтлаг", "untlag", "bedroom"],
    "table": ["ширээ", "shiree", "заал", "zaal", "хоолны", "hoolnii", "зоог", "zoog"],
}
# Хэсэг: ("turn", [(радиус, доод ирмэгээс өндөр)], материал, битүү эсэх) эргэлтийн бие; ("rod", (x, y, z), (x, y, z), радиус, материал)
_ring = lambda r, w, z, h, m: ("turn", [(r - w, z), (r, z), (r, z + h), (r - w, z + h), (r - w, z)], m, False)
_ball = lambda r, z, m: ("turn", [(max(1, r * math.cos(a)), z + r * math.sin(a)) for a in [math.pi * (k / 12 - 0.5) for k in range(13)]], m, True)
_at = lambda r, k, n: (r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n))
_bulb = lambda z: ("turn", [(2, z), (22, z + 8), (30, z + 30), (24, z + 58), (13, z + 85)], "bulb", False)
_fold = lambda prof, m, n, a=0.02, b=None: ("pleat", (0, 0), prof, m, (n, a, a if b is None else b))      # хуниас: n нугалаа, далайц нь доод (a), дээд (b) ирмэгт радиусын хувиар


def _soft(prof, n=4):
    """Цөөн цэгтэй хажуу дүрсийг зөөлөн муруй болгоно (Catmull-Rom)."""
    out, q = [], [prof[0], *prof, prof[-1]]
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for k in range(n):
            t = k / n
            out.append(tuple(max(0.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3), 1 if i == 0 else -1e9) for i in (0, 1)))
    return out + [prof[-1]]


_cap = lambda z: ("turn", [(18, z), (18, z + 60)], "dark", True)


def _arms(n, r, z, zc, m, tip):
    """Төвөөс салаалсан мөч, үзүүрт нь чийдэн."""
    out = []
    for k in range(n):
        x, y = _at(r, k, n)
        out += [("rod", (0, 0, zc), (x, y, z), 7, m), ("spot", x, y, z, tip)]
    return out


# түлхүүр: код, нэр, танигдах үгс, диаметр, өндөр, Вт, лм, K, тархалт (down / all), зориулалт (байрууд), товч тайлбар, хэсгүүд
LAMPS = {
    "dome": dict(code="УГ-1", name="Төмөр бүрхүүлтэй унжсан гэрэл", words=["төмөр бүрхүүл", "tumur burhuul", "төмөр унж", "tumur unj", "dome"], d=330, h=210, w=12, lm=1100, k=2700, emit="down",
                 places=("table", "bar", "reception", "meeting"), info="Гэрлийг ширээ рүү чиглүүлнэ, нүд гялбуулахгүй",
                 parts=[("turn", [(165, 0), (150, 50), (90, 130), (30, 170), (22, 210)], "dark", False), _bulb(15)]),
    "globe": dict(code="УГ-2", name="Сүүн шилэн бөмбөлөг", words=["бөмбөлөг", "bumbulug", "bombolog", "бөмбөгөр", "bumbugur", "сүүн шил", "suun shil", "globe"], d=250, h=290, w=10, lm=900, k=2700, emit="all",
                  places=("table", "bar", "reception", "living", "bedroom"), info="Зөөлөн, жигд тархана",
                  parts=[_ball(125, 125, "opal"), ("turn", [(35, 245), (35, 290)], "brass", True)]),
    "paper": dict(code="УГ-3", name="Цаасан дэнлүү", words=["цаасан", "tsaasan", "дэнлүү", "denluu", "paper", "lantern"], d=450, h=400, w=12, lm=1000, k=2700, emit="all",
                  places=("table", "living", "bedroom", "reception"), info="Япон, Скандинав орчинд; зөөлөн гэрэл",
                  parts=[("turn", [(90, 0), (165, 55), (212, 130), (225, 200), (212, 270), (165, 345), (90, 400)], "paper", False), _ring(92, 6, 0, 8, "dark"), _ring(92, 6, 392, 8, "dark")]),
    "rattan": dict(code="УГ-4", name="Сүлжмэл (ротан) бүрхүүлтэй", words=["ротан", "rotan", "rattan", "сүлжмэл", "suljmel", "зэгсэн", "zegsen"], d=420, h=260, w=12, lm=900, k=2700, emit="down",
                   places=("table", "living", "bedroom"), info="Байгалийн материалтай орчинд; хананд сүүдрийн хээ гаргана",
                   parts=[_ring(r, 7, z, 14, "rattan") for r, z in ((210, 0), (207, 32), (200, 64), (188, 96), (170, 128), (146, 160), (114, 192), (72, 224))]
                   + [("turn", [(74, 238), (20, 260)], "rattan", False), _bulb(60)]),
    "tube": dict(code="УГ-5", name="Нарийн цилиндр", words=["цилиндр", "tsilindr", "cylinder", "нарийн унж", "nariin unj"], d=80, h=300, w=9, lm=800, k=2700, emit="down",
                 places=("bar", "reception", "table", "meeting"), info="Тавцан, ширээг нарийн цацрагаар онцолно",
                 parts=[("turn", [(40, 0), (40, 300)], "dark", True), ("turn", [(34, -1), (34, 1)], "glow", True)]),
    "bulb": dict(code="УГ-6", name="Ил чийдэн (Эдисон)", words=["ил чийдэн", "il chiiden", "эдисон", "edison", "филамент", "filament"], d=95, h=230, w=6, lm=500, k=2200, emit="all",
                 places=("bar", "table"), info="Лофт, баарт; димертэй, бүдэг ассан нь сайхан",
                 parts=[("turn", [(2, 0), (34, 12), (47, 48), (42, 90), (24, 135), (17, 150)], "glass", False), ("rod", (0, 0, 35), (0, 0, 125), 5, "bulb"), ("turn", [(20, 150), (20, 230)], "brass", True)]),
    "bell": dict(code="УГ-7", name="Тунгалаг шилэн хонх", words=["хонх", "honh", "тунгалаг шил", "tungalag shil", "bell"], d=220, h=300, w=8, lm=700, k=2700, emit="all",
                 places=("bar", "table", "reception"), info="Орон зайг хаахгүй, гялалзана",
                 parts=[("turn", [(110, 0), (108, 70), (92, 150), (55, 215), (30, 240)], "glass", False), _bulb(120), ("turn", [(32, 238), (32, 300)], "brass", True)]),
    "drum": dict(code="УГ-8", name="Даавуун бүрхүүлтэй (хүрд)", words=["даавуу", "daavuu", "хүрд", "drum", "фабрик", "fabric"], d=500, h=250, w=24, lm=2200, k=2700, emit="all",
                 places=("bedroom", "living", "table"), info="Дулаан, тайван; тааз намтай өрөөнд",
                 parts=[("turn", [(250, 0), (250, 250)], "fabric", False), ("turn", [(244, 12), (244, 15)], "opal", True), _ring(251, 3, 0, 6, "brass"), _ring(251, 3, 244, 6, "brass")]),
    "ring": dict(code="УГ-9", name="LED цагираг", words=["цагираг", "tsagirag", "ring", "бөгж", "bugj"], d=800, h=60, w=40, lm=3600, k=3000, emit="all",
                 places=("living", "reception", "meeting", "table"), info="Орчин үеийн том, цэвэр хэлбэр",
                 parts=[_ring(400, 26, 12, 48, "brass"), _ring(399, 24, 0, 11, "glow")] + [("rod", (*_at(388, k, 3), 60), (0, 0, 700), 1.5, "dark") for k in range(3)]),
    "candle": dict(code="УГ-10", name="Лаан хэлбэрийн салаат люстр", words=["лаан", "laan", "сонгодог люстр", "songodog lustr", "candelabra", "салаат", "salaat"], d=700, h=430, w=40, lm=3200, k=2700, emit="all",
                   places=("living", "table", "reception"), info="Сонгодог орчинд, өндөр таазанд",
                   parts=[("turn", [(4, 0), (30, 40), (14, 90), (22, 150), (12, 230), (18, 430)], "brass", True)] + _arms(8, 330, 130, 60, "brass", "candle")),
    "sputnik": dict(code="УГ-11", name="Олон салаат бөмбөлөг (спутник)", words=["спутник", "sputnik", "олон салаа", "olon salaa"], d=700, h=450, w=48, lm=3800, k=2700, emit="all",
                    places=("living", "table", "reception"), info="Өрөөний гол чимэг болно",
                    parts=[_ball(45, 225, "brass"), ("rod", (0, 0, 225), (0, 0, 450), 9, "brass")] +
                    [p for k in range(9) for x, y in [_at((340, 250, 300)[k % 3], k, 9)] for z in [(225, 385, 65)[k % 3]] for p in (("rod", (0, 0, 225), (x, y, z), 5, "brass"), ("spot", x, y, z, "small"))]),
    "disc": dict(code="УГ-12", name="Давхарласан диск", words=["диск", "disc", "disk", "давхарласан", "davharlasan"], d=500, h=230, w=14, lm=1200, k=2700, emit="down",
                 places=("table", "living", "meeting", "bedroom"), info="Скандинав сонгодог; чийдэн нүдэнд харагдахгүй",
                 parts=[("turn", [(250, 60), (235, 78), (120, 118), (60, 128)], "white", False), ("turn", [(150, 25), (140, 38), (70, 66)], "white", False),
                        ("turn", [(62, 0), (55, 10), (2, 24)], "white", False), ("turn", [(85, 170), (75, 190), (20, 230)], "white", False), ("rod", (0, 0, 20), (0, 0, 200), 8, "brass"), ("turn", [(26, 75), (30, 95), (26, 115)], "bulb", False)]),
    "toono": dict(code="УГ-13", name="Тооно хэлбэрийн модон люстр", words=["тооно", "toono"], d=900, h=120, w=45, lm=3600, k=2700, emit="all",
                  places=("living", "reception", "table"), info="Монгол уламжлалт орчинд",
                  parts=[_ring(450, 45, 30, 70, "wood"), _ring(440, 25, 18, 12, "glow"), _ring(170, 30, 60, 60, "wood")] + [("rod", (*_at(165, k, 8), 95), (*_at(420, k, 8), 70), 13, "wood") for k in range(8)]
                  + [("rod", (*_at(430, k, 4), 100), (0, 0, 700), 3, "dark") for k in range(4)]),
    "flush": dict(code="ТП", name="Таазанд наадаг дугуй плафон", words=["плафон", "plafon", "таазанд наа", "taazand naa", "flush"], d=500, h=90, w=30, lm=2700, k=3000, emit="all",
                  places=("living", "bedroom"), info="2.6 м хүртэлх намхан таазанд",
                  parts=[("turn", [(235, 0), (250, 25), (250, 70)], "opal", True), ("turn", [(252, 68), (252, 90)], "brass", True)]),
    "pleat": dict(code="УГ-14", name="Хуниастай даавуун абажур", words=["хуниас", "huniast", "huniastai", "плиссе", "plisse", "pleated"], d=450, h=300, w=18, lm=1500, k=2700, emit="all",
                  places=("table", "living", "bedroom", "reception"), info="2026 оны гол трэнд; зөөлөн, дулаан гэрэл", new=True,
                  parts=[_fold([(225, 0), (120, 260)], "linen", 56), _ring(228, 4, 0, 8, "terra"), _ring(123, 4, 254, 8, "terra"), ("turn", [(215, 12), (215, 14)], "opal", True), ("turn", [(18, 250), (18, 300)], "brass", True)]),
    "napkin": dict(code="УГ-15", name="Алчуур шиг нугалаатай абажур", words=["алчуур", "alchuur", "нугалаатай", "nugalaatai", "napkin", "долгиотой", "dolgiotoi"], d=440, h=300, w=12, lm=1000, k=2700, emit="all",
                   places=("table", "living", "bedroom", "reception"), info="Унжсан даавуу мэт урсмал хэлбэр, сүүн шил", new=True,
                   parts=[_fold(_soft([(205, 0), (185, 60), (150, 140), (95, 220), (25, 262)]), "opal", 7, 0.2, 0.02), ("turn", [(26, 256), (26, 300)], "brass", True)]),
    "hat": dict(code="УГ-16", name="Өргөн малгай абажур, шаварлаг өнгө", words=["малгай", "malgai", "өргөн абажур", "urgun abajur", "urgun abjur", "terracotta", "терракот"], d=600, h=260, w=18, lm=1500, k=2700, emit="down",
                places=("living", "bedroom", "meeting", "reception"), info="Том хэмжээтэй, шаварлаг дулаан өнгөтэй даавуу", new=True,
                parts=[("turn", [(300, 0), (70, 220)], "terra", False), _ring(301, 4, 0, 6, "brass"), ("turn", [(285, 10), (285, 12)], "opal", True), ("turn", [(20, 215), (20, 260)], "brass", True)]),
    "saucer": dict(code="УГ-17", name="Таваг хэлбэрийн дэнлүү", words=["таваг", "tavag", "saucer", "хавтгай дэнлүү", "havtgai denluu"], d=620, h=250, w=18, lm=1500, k=2700, emit="all",
                   places=("living", "bedroom", "table", "meeting"), info="Хавирган хүрээтэй, цаас мэт бүрхүүл; намхан таазанд сайн", new=True,
                   parts=[_fold(_soft([(60, 0), (190, 28), (285, 80), (310, 125), (285, 170), (190, 222), (60, 250)]), "paper", 24, 0.012), _ring(62, 6, -2, 8, "dark"), _ring(62, 6, 244, 8, "dark")]),
    "mushroom": dict(code="УГ-18", name="Мөөг хэлбэрийн шилэн гэрэл", words=["мөөг", "moog", "muug", "mushroom"], d=400, h=260, w=12, lm=1100, k=2700, emit="all",
                     places=("table", "bar", "bedroom", "living", "reception"), info="Ретро 70-аад он; бөөрөнхий сүүн шил, хув өнгийн хүзүү", new=True,
                     parts=[("turn", _soft([(150, 0), (192, 30), (200, 70), (180, 120), (125, 160), (55, 180)]), "opal", True), ("turn", [(55, 178), (42, 215), (46, 240)], "amber", True), ("turn", [(20, 238), (20, 260)], "brass", True)]),
    "alabaster": dict(code="УГ-19", name="Алебастр чулуун аяга", words=["алебастр", "alebastr", "alabaster", "чулуун аяга", "chuluun ayaga", "аяга", "ayaga"], d=500, h=130, w=24, lm=2000, k=2700, emit="all",
                      places=("living", "table", "bedroom", "meeting", "reception"), info="Гэрэл нэвтэрдэг байгалийн чулуу; тайван, тансаг", new=True,
                      parts=[("turn", _soft([(30, 0), (150, 14), (225, 55), (250, 110), (250, 130)]) + [(238, 130)], "alab", True), ("turn", [(22, -14), (22, 0)], "brass", True)]
                      + [("rod", (*_at(236, k, 3), 125), (0, 0, 620), 3, "brass") for k in range(3)]),
    "deco": dict(code="УГ-20", name="Арт-деко шаталсан люстр", words=["арт деко", "art deko", "art deco", "деко", "deko", "deco", "шаталсан люстр", "shatalsan lustr"], d=620, h=400, w=42, lm=3400, k=2700, emit="all",
                 places=("living", "reception", "table"), info="Гурван давхар гуулин цагираг, ховилтой сувдан шил", new=True,
                 parts=[q for R, z, n in ((310, 270, 60), (215, 145, 42), (120, 20, 26)) for q in (_fold([(R - 8, z), (R - 8, z + 105)], "pearl", n, 0.012), _ring(R, 14, z + 105, 12, "brass"), _ring(R, 14, z - 10, 12, "brass"))]
                 + [("turn", [(3, -20), (22, 0), (10, 25), (10, 400)], "brass", True)] + [("rod", (*_at(300, k, 4), 385), (0, 0, 700), 3, "brass") for k in range(4)]),
    "drops": dict(code="УГ-21", name="Бөөгнөрсөн шилэн дусал", words=["дусал", "dusal", "бөөгнөрсөн", "boognorson", "buugnursun", "cluster", "drops"], d=480, h=440, w=30, lm=2400, k=2700, emit="all",
                  places=("living", "table", "reception", "bedroom"), info="Янз бүрийн өндөртэй хув ба сүүн шилэн таван дусал", new=True,
                  parts=[q for i, (x, y, z, R, m) in enumerate(((0, 0, 0, 95, "amber"), (145, 40, 130, 80, "opal"), (-120, 95, 210, 75, "amber"), (-90, -125, 90, 85, "opal"), (95, -120, 250, 70, "opal")))
                         for q in (("turn", _soft([(2, z), (R * 0.62, z + R * 0.14), (R, z + R * 0.8), (R * 0.66, z + R * 1.5), (R * 0.3, z + R * 1.85), (18, z + R * 2)]), m, True, (x, y)), ("rod", (x, y, z + R * 2), (x, y, 1500), 2, "dark"))]),
    "tulip": dict(code="УГ-22", name="Алтанзул цэцэг, салаа мөчиртэй люстр", words=["алтанзул", "altanzul", "алтан зул", "altan zul", "tulip", "цэцэг", "tsetseg", "мөчир", "muchir", "mochir"], d=760, h=400, w=40, lm=3200, k=2700, emit="all",
                  places=("living", "table", "reception"), info="Муруй гуулин мөчир, цэцэг хэлбэрийн зургаан шил", new=True,
                  parts=[("turn", [(3, 60), (26, 85), (12, 130), (12, 400)], "brass", True)] + [q for k in range(6) for q in (("rod", (0, 0, 110), (*_at(190, k, 6), 60), 6, "brass"), ("rod", (*_at(190, k, 6), 60), (*_at(320, k, 6), 130), 6, "brass"),
                         ("spot", *_at(320, k, 6), 130, "tulip"))]),
    "petal": dict(code="УГ-23", name="Дэлбээ давхарласан абажур", words=["дэлбээ", "delbee", "petal", "сарнай", "sarnai"], d=520, h=290, w=18, lm=1500, k=2700, emit="all",
                  places=("bedroom", "living", "table"), info="Цэцгийн дэлбээ мэт гурван давхар долгиот ирмэг", new=True,
                  parts=[_fold([(R, z), (R * 0.86, z + 70), (R * 0.4, z + 118)], "linen", 10, 0.08, 0.0) for R, z in ((245, 0), (190, 80), (130, 160))] + [("turn", [(14, 262), (14, 290)], "brass", True)]),
    "straw": dict(code="УГ-24", name="Сүрлэн малгай, өргөн", words=["сүрэл", "surel", "сүрлэн", "surlen", "straw", "зэгсэн малгай", "zegsen malgai"], d=640, h=240, w=14, lm=1100, k=2700, emit="down",
                  places=("living", "bedroom"), info="Байгалийн гаралтай сүлжээс, таазанд зөөлөн сүүдэр", new=True,
                  parts=[_ring(320 - 31 * k, 9, 24 * k, 12, "rattan") for k in range(9)] + [("rod", (*_at(316, k, 16), 4), (*_at(66, k, 16), 200), 3, "rattan") for k in range(16)] + [("turn", [(66, 200), (20, 240)], "rattan", False), _bulb(70)]),
    "twodrum": dict(code="УГ-25", name="Хос давхар даавуун хүрд", words=["хос давхар", "hos davhar", "давхар хүрд", "davhar hurd", "чидун", "chidun", "olive"], d=560, h=330, w=30, lm=2600, k=2700, emit="all",
                    places=("living", "bedroom", "reception"), info="Чидун ногоон, цайвар маалинган хоёр хүрд, гууль ирмэгтэй", new=True,
                    parts=[("turn", [(280, 0), (280, 170)], "olive", False), ("turn", [(272, 10), (272, 12)], "opal", True), ("turn", [(190, 172), (190, 320)], "linen", False), _ring(281, 4, 0, 6, "brass"), _ring(281, 4, 165, 6, "brass"), _ring(191, 4, 315, 6, "brass"),
                           ("rod", (0, 0, 12), (0, 0, 330), 7, "brass")]),
}
SPOTS = {   # салаа мөчний үзүүр
    "candle": [("turn", [(26, 0), (30, 12)], "brass", True), ("turn", [(11, 12), (11, 90)], "white", True), ("turn", [(2, 90), (13, 105), (9, 130), (1, 152)], "bulb", False)],
    "small": [_ball(38, 0, "opal")],
    "tulip": [("turn", [(14, -12), (20, 6)], "brass", True), ("turn", _soft([(20, 0), (52, 30), (60, 70), (52, 105), (62, 128)]), "opal", False)],
}
# Абажуртай ширээний ("table") ба шалны ("floor") чийдэн: z нь тавцан, шалнаас; at нь гэрлийн цэгийн өндөр
_foot = lambda r, h, m: ("turn", [(r, 0), (r, h - 3), (r - 3, h)], m, True)
SHADES = {
    "t_pleat": dict(kind="table", name="Хуниастай абажур, керамик суурь", words=["хуниас", "huniast"], d=320, h=460, lm=420, at=330, info="орны хажууд, зочны өрөөнд",
                    parts=[("turn", _soft([(50, 0), (92, 45), (100, 95), (78, 150), (30, 195), (16, 215), (12, 270)]), "clay", True), _fold([(160, 240), (95, 455)], "linen", 48), _ring(162, 3, 240, 6, "terra"), _ring(97, 3, 450, 6, "terra")]),
    "t_mushroom": dict(kind="table", name="Мөөг хэлбэрийн шилэн", words=["мөөг", "moog", "muug", "mushroom"], d=280, h=340, lm=400, at=250, info="ретро, зөөлөн гэрэл",
                       parts=[("turn", [(75, 0), (70, 12), (38, 60), (34, 190)], "amber", True), ("turn", _soft([(105, 185), (138, 210), (140, 245), (122, 290), (75, 325), (4, 340)]), "opal", True)]),
    "t_marble": dict(kind="table", name="Гантиг суурьтай, хар бүрхүүл", words=["гантиг", "gantig", "marble", "чулуун суурь", "chuluun suuri"], d=300, h=450, lm=420, at=330, info="тансаг, чамин",
                     parts=[("turn", [(48, 0), (48, 230)], "marble", True), ("turn", [(8, 230), (8, 300)], "brass", True), ("turn", [(148, 262), (108, 443)], "gold", False), ("turn", [(150, 260), (110, 445)], "ink", False)]),
    "t_petal": dict(kind="table", name="Дэлбээ ирмэгтэй, ногоон шил", words=["дэлбээ", "delbee", "petal", "ногоон шил", "nogoon shil"], d=300, h=420, lm=400, at=320, info="долгиот ирмэг, гуулин иш",
                    parts=[_foot(75, 16, "brass"), ("turn", [(9, 14), (9, 330)], "brass", True), _fold(_soft([(150, 270), (138, 330), (95, 385), (20, 415)]), "jade", 12, 0.07, 0.0)]),
    "t_drum": dict(kind="table", name="Маалинган хүрд, гуулин иш", words=["маалинга", "maalinga", "хүрд", "hurd!", "drum"], d=300, h=470, lm=420, at=360, info="сонгодог, бүх маягт зохино",
                   parts=[_foot(80, 18, "brass"), ("turn", [(8, 16), (8, 300)], "brass", True), ("turn", [(150, 275), (140, 465)], "linen", False)]),
    "t_paper": dict(kind="table", name="Цаасан дэнлүү, модон суурь", words=["цаасан", "tsaasan", "paper", "дэнлүү", "denluu"], d=240, h=400, lm=380, at=220, info="Япон, Солонгос орчинд",
                    parts=[_foot(85, 22, "wood"), _fold(_soft([(75, 24), (112, 90), (120, 190), (112, 310), (75, 395)]), "paper", 20, 0.012), _ring(77, 5, 392, 8, "wood")]),
    "t_rattan": dict(kind="table", name="Ротан бүрхүүл, гантиг суурь", words=["ротан", "rotan", "rattan", "сүлжмэл", "suljmel"], d=320, h=430, lm=380, at=310, info="байгалийн материалтай орчинд",
                     parts=[("turn", [(62, 0), (62, 40)], "marble", True), ("turn", [(8, 40), (8, 330)], "brass", True)] + [_ring(R, 5, z, 10, "rattan") for R, z in ((160, 250), (158, 272), (152, 294), (143, 316), (130, 338), (112, 360), (88, 382), (56, 404))]
                     + [("rod", (*_at(157, k, 14), 252), (*_at(50, k, 14), 412), 2.5, "rattan") for k in range(14)] + [("turn", [(2, 275), (22, 285), (30, 310), (20, 340), (12, 360)], "bulb", False)]),
    "f_pleat": dict(kind="floor", name="Шалны хуниастай абажур", words=["хуниас", "huniast"], d=460, h=1580, lm=900, at=1380, info="буйдангийн хажууд",
                    parts=[_foot(140, 22, "brass"), ("turn", [(10, 20), (10, 1400)], "brass", True), _fold([(230, 1240), (130, 1570)], "linen", 60), _ring(233, 4, 1240, 8, "terra"), _ring(133, 4, 1565, 8, "terra")]),
    "f_arc": dict(kind="floor", name="Нуман иштэй, том бүрхүүлтэй", words=["нуман", "numan", "нум", "num!", "arc"], d=420, h=1850, lm=900, at=1500, reach=620, info="буйдан дээгүүр тонгойно",
                  parts=[_foot(150, 50, "marble")] + [("rod", a, b, 9, "brass") for q in [[(0, 0, 45)] + [(620 * (1 - math.cos(math.pi * k / 16)) / 1.2, 0, 900 + 930 * math.sin(math.pi * k / 16)) for k in range(0, 11)]] for a, b in zip(q, q[1:])]
                  + [("turn", [(200, 1480), (170, 1590), (90, 1680), (14, 1700)], "brass", False, (714, 0)), ("turn", [(190, 1490), (190, 1492)], "opal", True, (714, 0))]),
    "f_paper": dict(kind="floor", name="Өндөр цаасан багана", words=["цаасан", "tsaasan", "paper", "багана", "bagana", "дэнлүү", "denluu"], d=340, h=1400, lm=900, at=750, info="зөөлөн гэрэлт багана",
                    parts=[_foot(120, 18, "dark"), _fold(_soft([(120, 20), (165, 160), (130, 330), (168, 520), (132, 720), (166, 900), (130, 1090), (160, 1240), (110, 1395)]), "paper", 24, 0.01), _ring(112, 5, 1392, 8, "dark")]),
    "f_tripod": dict(kind="floor", name="Гурван хөлт модон, том хүрд", words=["гурван хөл", "gurvan hul", "gurvan hol", "tripod", "хүрд", "hurd!"], d=480, h=1560, lm=900, at=1370, info="Скандинав, дундад зууны маяг",
                     parts=[("rod", (*_at(250, k + 0.25, 3), 8), (*_at(26, k + 0.25, 3), 1180), 14, "wood") for k in range(3)] + [("turn", [(45, 1150), (45, 1190)], "brass", True), ("turn", [(9, 1190), (9, 1300)], "brass", True), ("turn", [(240, 1230), (210, 1555)], "linen", False)]),
    "f_mushroom": dict(kind="floor", name="Шалны мөөг, сүүн шил", words=["мөөг", "moog", "muug", "mushroom"], d=420, h=1350, lm=900, at=1220, info="ретро, гялалзсан суурь",
                       parts=[_foot(150, 20, "chrome"), ("turn", [(18, 18), (18, 1160)], "chrome", True), ("turn", _soft([(150, 1140), (205, 1175), (210, 1225), (175, 1290), (100, 1335), (4, 1350)]), "opal", True)]),
    "f_wicker": dict(kind="floor", name="Сүлжмэл багана", words=["сүлжмэл", "suljmel", "ротан", "rotan", "rattan", "wicker"], d=360, h=1300, lm=800, at=700, info="хананд сүүдрийн хээ гаргана",
                     parts=[_ring(150 + 28 * math.sin(math.pi * k / 26), 6, 20 + 48 * k, 12, "rattan") for k in range(27)] + [("rod", (*_at(150, k, 18), 20), (*_at(177, k, 18), 650), 3, "rattan") for k in range(18)] + [("rod", (*_at(177, k, 18), 650), (*_at(150, k, 18), 1280), 3, "rattan") for k in range(18)]
                     + [("turn", [(70, 60), (70, 1200)], "linen", True)]),
    "f_dark": dict(kind="floor", name="Хар конус, гуулин дотор", words=["хар конус", "har konus", "конус", "konus", "cone"], d=420, h=1600, lm=900, at=1420, info="тансаг, лофт орчинд",
                   parts=[_foot(140, 22, "dark"), ("turn", [(9, 20), (9, 1440)], "dark", True), ("turn", [(208, 1302), (98, 1593)], "gold", False), ("turn", [(210, 1300), (100, 1595)], "ink", False)]),
}
SHADE_KINDS = {"table": "ширээний", "floor": "шалны"}
SHADE_POOL = {   # хэв маяг: (ширээний, шалны)
    "trend_2026": (("t_pleat", "t_mushroom", "t_petal", "t_marble"), ("f_pleat", "f_arc", "f_mushroom", "f_paper")), "scandinavian": (("t_mushroom", "t_drum", "t_paper"), ("f_tripod", "f_paper", "f_pleat")),
    "japandi": (("t_paper", "t_drum"), ("f_paper", "f_tripod", "f_wicker")), "organic_modern": (("t_rattan", "t_pleat", "t_petal"), ("f_wicker", "f_pleat", "f_paper")), "luxury_modern": (("t_marble", "t_pleat", "t_mushroom"), ("f_arc", "f_dark", "f_pleat")),
    "modern_classic": (("t_drum", "t_pleat", "t_marble"), ("f_pleat", "f_dark")), "soft_loft": (("t_marble", "t_mushroom"), ("f_dark", "f_arc", "f_tripod")), "mid_century": (("t_mushroom", "t_petal", "t_drum"), ("f_mushroom", "f_tripod", "f_arc")),
    "tech_gaming": (("t_mushroom",), ("f_mushroom", "f_dark")), "speakeasy": (("t_petal", "t_marble"), ("f_dark", "f_pleat")), "velvet_lounge": (("t_petal", "t_pleat", "t_mushroom"), ("f_arc", "f_pleat", "f_mushroom")),
}
SHADE_POOL.update(concrete=SHADE_POOL["soft_loft"], concrete_bar=SHADE_POOL["speakeasy"])
SHADE_POOL.update({k: SHADE_POOL["japandi"] for k in ("japanese", "hanok")}, **{k: SHADE_POOL["organic_modern"] for k in ("mongolian", "earthy_cafe", "clay_spa", "green_office")}, warm_minimal=SHADE_POOL["trend_2026"])
WALK = 2130                 # хүн явдаг газар гэрлийн доод ирмэг
PITCH = 700                 # тавцан дээрх гэрлийн төв хоорондын зай
RAIL, SHELF = "ТЗ", "БГ"     # замтай чиглүүлэгч; барын тавиурын доорх тууз
SOURCES = "Эх сурвалж: Homes & Gardens, Livingetc, Shades 4 Seasons (2026 оны хэлбэр), This Old House, Arteriors, Crate & Barrel (өндөр, хэмжээ), Toast (баар: 2700-3000K, CRI 90+, хойд тавиурын LED)."

# Хэв маяг: байр → төрөл (эхнийх нь зурагт автоматаар орно)
STYLE = {
    "scandinavian": dict(table="disc", bar="globe", reception="globe", meeting="disc", living="disc", bedroom="paper"),
    "warm_minimal": dict(table="globe", bar="tube", reception="tube", meeting="tube", living="ring", bedroom="drum"),
    "japandi": dict(table="paper", bar="tube", reception="paper", meeting="disc", living="paper", bedroom="paper"),
    "organic_modern": dict(table="rattan", bar="globe", reception="globe", meeting="disc", living="rattan", bedroom="rattan"),
    "luxury_modern": dict(table="globe", bar="tube", reception="ring", meeting="ring", living="ring", bedroom="drum"),
    "modern_classic": dict(table="bell", bar="bell", reception="globe", meeting="ring", living="candle", bedroom="drum"),
    "soft_loft": dict(table="dome", bar="bulb", reception="dome", meeting="dome", living="sputnik", bedroom="drum"),
    "mongolian": dict(table="globe", bar="globe", reception="toono", meeting="disc", living="toono", bedroom="drum"),
    "japanese": dict(table="paper", bar="paper", reception="paper", meeting="disc", living="paper", bedroom="paper"),
    "hanok": dict(table="paper", bar="globe", reception="paper", meeting="disc", living="paper", bedroom="paper"),
    "trend_2026": dict(table="globe", bar="globe", reception="globe", meeting="ring", living="sputnik", bedroom="drum"),
    "speakeasy": dict(table="bell", bar="bulb", reception="bell", meeting="tube", living="sputnik", bedroom="drum"),
    "neo_bar": dict(table="tube", bar="bell", reception="ring", meeting="ring", living="ring", bedroom="drum"),
    "velvet_lounge": dict(table="globe", bar="globe", reception="globe", meeting="ring", living="sputnik", bedroom="drum"),
    "earthy_cafe": dict(table="rattan", bar="globe", reception="globe", meeting="disc", living="rattan", bedroom="rattan"),
    "green_office": dict(table="disc", bar="tube", reception="rattan", meeting="ring", living="disc", bedroom="paper"),
    "mid_century": dict(table="globe", bar="globe", reception="sputnik", meeting="disc", living="sputnik", bedroom="drum"),
    "tech_gaming": dict(table="tube", bar="tube", reception="tube", meeting="ring", living="ring", bedroom="ring"),
}
STYLE.update(concrete=dict(table="dome", bar="tube", reception="ring", meeting="tube", living="sputnik", bedroom="drum"),
             concrete_bar=dict(table="bell", bar="bulb", reception="bell", meeting="tube", living="sputnik", bedroom="drum"),
             beige_boutique=dict(table="tube", bar="tube", reception="tube", meeting="disc", living="ring", bedroom="drum"),
             olive_salon=dict(table="globe", bar="globe", reception="ring", meeting="disc", living="ring", bedroom="drum"),
             blush_beauty=dict(table="globe", bar="globe", reception="ring", meeting="disc", living="ring", bedroom="drum"),
             clay_spa=dict(table="rattan", bar="rattan", reception="rattan", meeting="disc", living="rattan", bedroom="rattan"))
NEW = {   # 2026 оны төрлүүд: зураг бүрт STYLE-ийн сонголттой ээлжилнэ. table, bar: 460 мм хүртэл (жижиг ширээнээс томгүй)
    "trend_2026": dict(table=("pleat", "napkin", "mushroom"), reception=("alabaster", "deco", "pleat"), meeting=("alabaster", "saucer"), living=("deco", "drops", "tulip", "alabaster"), bedroom=("pleat", "petal", "twodrum", "napkin")),
    "scandinavian": dict(table=("mushroom",), living=("saucer",), bedroom=("pleat", "saucer")), "warm_minimal": dict(table=("pleat",), living=("alabaster", "saucer"), bedroom=("pleat", "hat")),
    "japandi": dict(living=("saucer",), bedroom=("saucer",)), "japanese": dict(living=("saucer",)), "hanok": dict(living=("saucer",)), "organic_modern": dict(table=("napkin",), living=("straw", "petal"), bedroom=("straw", "petal", "hat")),
    "luxury_modern": dict(table=("mushroom",), reception=("alabaster", "deco"), meeting=("alabaster",), living=("deco", "alabaster", "drops"), bedroom=("pleat", "alabaster")),
    "modern_classic": dict(table=("pleat",), living=("tulip", "deco"), bedroom=("pleat", "petal")), "soft_loft": dict(living=("drops",), bedroom=("hat",)), "mongolian": dict(bedroom=("hat", "twodrum")),
    "speakeasy": dict(living=("deco",), bedroom=("twodrum",)), "velvet_lounge": dict(table=("mushroom", "napkin"), living=("drops", "deco", "tulip")), "mid_century": dict(table=("mushroom",), living=("saucer", "drops"), bedroom=("twodrum", "saucer")),
    "earthy_cafe": dict(living=("straw",), bedroom=("straw",)), "green_office": dict(living=("saucer",)), "blush_beauty": dict(table=("napkin", "pleat"), reception=("pleat",), living=("petal",)), "olive_salon": dict(table=("mushroom",), living=("twodrum",)),
    "clay_spa": dict(living=("straw", "hat"), bedroom=("straw", "hat")),
}
TRACK = ("soft_loft", "tech_gaming", "neo_bar", "beige_boutique", "concrete", "concrete_bar")      # заалын ерөнхий гэрэл нь замтай чиглүүлэгч


def clean(value):
    """Зөвхөн таньдаг байр, төрлийг үлдээнэ."""
    v = value if isinstance(value, dict) else {}
    out = {p: v[p] for p in PLACES if v.get(p) in LAMPS}
    if v.get("general") in ("track", "down"):
        out["general"] = v["general"]
    if v.get("own"):                            # хэрэглэгч өөрөө сонгосон
        out["own"] = 1
    return out


def choose(style, plan=None):
    """Хэв маягт тохирсон сонголт. plan өгвөл 2026 оны төрлүүдтэй ээлжилнэ: зураг бүрт өөр, нэг зурагт тогтмол."""
    if style not in STYLE:                      # хэрэглэгчийн зургаас сурсан хэв маяг: бараан бол барынх, гэрэлтэй бол Скандинав
        import jarvis_styles
        style = "speakeasy" if style in jarvis_styles.EVENING else "scandinavian"
    out = dict(STYLE[style])
    if plan is not None:
        n = _seed(plan)
        for i, (p, keys) in enumerate(NEW.get(style, {}).items()):
            turn = keys if style == "trend_2026" else (*keys, out[p])
            out[p] = turn[(n // (i + 1)) % len(turn)]
    out["general"] = "track" if style in TRACK else "down"
    return out


def _seed(plan):
    import jarvis_kitchen
    return jarvis_kitchen.seed(plan)


def is_auto(plan, style):
    """plan["lamps"] нь JARVIS-ийн өөрийн сонголт уу (хэрэглэгч гараар сольсон бол үгүй)."""
    own, base = clean(plan.get("lamps")), choose(style)
    new = NEW.get(style, {})
    return not own.get("own") and all(own.get(p) == base[p] or own.get(p) in new.get(p, ()) for p in base)


def shades(plan, style, room=0):
    """Өрөөний абажур: {"table": төрөл, "floor": төрөл}. Сонгосон нь plan["shades"]-ээс, үгүй бол хэв маягаар, өрөө бүрт өөр."""
    if style not in SHADE_POOL:
        import jarvis_styles
        style = "speakeasy" if style in jarvis_styles.EVENING else "trend_2026"
    own = clean_shades(plan.get("shades"))
    return {k: own.get(k) or pool[(_seed(plan) + room) % len(pool)] for k, pool in zip(SHADE_KINDS, SHADE_POOL[style])}


def clean_shades(value):
    v = value if isinstance(value, dict) else {}
    return {k: v[k] for k in SHADE_KINDS if v.get(k) in SHADES and SHADES[v[k]]["kind"] == k}


class Store:
    """Абажурын сонголтыг зурагтай нь холбож data/shades.json-д хадгална."""

    def __init__(self, data_dir):
        from pathlib import Path
        self.path = Path(data_dir) / "shades.json"

    def _read(self):
        import json
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def get(self, plan):
        return clean_shades(self._read().get(str(_seed(plan)))) or clean_shades(plan.get("shades"))

    def put(self, plan, value):
        import json
        d, k = self._read(), str(_seed(plan))
        d.pop(k, None)
        d[k] = value
        self.path.write_text(json.dumps(dict(list(d.items())[-60:]), ensure_ascii=False, indent=1), encoding="utf-8")


def fixtures():
    """jarvis_light.FIX-ийн мөрүүд: {код: (нэр, Вт, лм, бүлэг)}."""
    out = {v["code"]: (f"{v['name']} Ø{v['d']}, {v['k']}K", v["w"], v["lm"], "Г4") for v in LAMPS.values()}
    out[RAIL] = ("Замтай чиглүүлэгч 36°, 3000K, CRI 90+", 15, 1400, "Г1")
    out[SHELF] = ("Барын тавиурын LED, 2700K, CRI 90+, метр", 8, 700, "Г3")
    return out


KEY = {v["code"]: k for k, v in LAMPS.items()}


def pick(plan, place, ceil):
    """Тухайн байрны төрөл: (түлхүүр, доод ирмэгийн өндөр); сонголтгүй хуучин зурагт None. Намхан таазанд таазанд наадаг нь."""
    own = clean(plan.get("lamps"))
    key = own.get(place) or ({"tube": "globe"}.get(own.get("bar"), own.get("bar")) if place == "island" else None)      # арал: сонгоогүй бол барын тавцангийнх, нарийн цилиндрийн оронд шилэн бөмбөлөг
    if not key:
        return None
    z = PLACES[place][1]
    v = LAMPS[key]
    if place in ("living", "bedroom"):
        if key == "flush" or ceil - v["h"] - 100 < WALK:
            return "flush", ceil - LAMPS["flush"]["h"]
        return key, max(WALK, min(ceil - v["h"] - 250, 2400))
    return key, min(z, ceil - v["h"] - 100)


def body(key):
    """Хэсгүүд, мөчний үзүүрийг задалсан: [("turn", (x, y), prof, материал, битүү) | ("pleat", (x, y), prof, материал, (n, доод, дээд далайц)) | ("rod", a, b, r, материал)]."""
    out = []
    for p in (LAMPS.get(key) or SHADES[key])["parts"]:
        if p[0] == "turn":
            out.append(("turn", p[4] if len(p) > 4 else (0, 0), p[1], p[2], p[3]))
        elif p[0] in ("rod", "pleat"):
            out.append(p)
        else:
            _, x, y, z, tip = p
            out += [("turn", (x, y), [(r, h + z) for r, h in q[1]], q[2], q[3]) for q in SPOTS[tip]]
    return out


def outline(key):
    """Урд талаас харсан дүрс: [("poly", [(x, z)], материал) | ("line", a, b, материал)], z нь доод ирмэгээс."""
    out = []
    for p in body(key):
        if p[0] in ("turn", "pleat"):
            _, (x, _), prof, m, fold = p
            if prof[0] == prof[-1]:                  # цагираг: урдаас тэгш өнцөгт
                R, z0, z1 = max(r for r, _ in prof), min(z for _, z in prof), max(z for _, z in prof)
                prof = [(R, z0), (R, z1)]
            out.append(("poly", [(x + r, z) for r, z in prof] + [(x - r, z) for r, z in reversed(prof)], m))
            if p[0] == "pleat":                      # хуниасны шугам
                n = min(9, fold[0])
                for f in [math.sin(math.pi * (k / (n + 1) - 0.5)) for k in range(1, n + 1)]:
                    out += [("line", (x + a[0] * f, a[1]), (x + b[0] * f, b[1]), "fold") for a, b in zip(prof, prof[1:])]
        else:
            _, a, b, r, m = p
            out.append(("line", (a[0], a[2]), (b[0], b[2]), m))
    return out


def top(key):
    """Дүрсийн дээд цэг (утас эндээс таазанд хүрнэ)."""
    return max(z for o in outline(key) for _, z in (o[1] if o[0] == "poly" else o[1:3]))


def draw(S, layer, key, u, z, ceil):
    """Дэлгээс, төрлийн хуудас: дүрс ба утас. Таазнаас дээш гарсан татлагыг тайрна."""
    cut = lambda a, b: (b[0] + (a[0] - b[0]) * (ceil - z - b[1]) / (a[1] - b[1]), ceil - z) if a[1] > ceil - z and a[1] != b[1] else a
    for o in outline(key):
        if o[0] == "poly":
            S.pl(layer, [(u + x, z + h) for x, h in o[1]])
        else:
            a, b = cut(o[1], o[2]), cut(o[2], o[1])
            S.line(layer, (u + a[0], z + a[1]), (u + b[0], z + b[1]))
    if key != "flush" and z + top(key) < ceil:
        S.line(layer, (u, z + top(key)), (u, ceil))
        S.pl(layer, [(u - 50, ceil), (u + 50, ceil), (u + 50, ceil - 20), (u - 50, ceil - 20)])


def scene(keys):
    """Рендерт өгөх хэлбэр, метрээр: {түлхүүр: {'parts', 'top', 'd', 'k', 'lm', 'emit'}}."""
    m = lambda v: round(v / 1000.0, 4)
    out = {}
    for key in keys:
        v, parts = LAMPS.get(key) or SHADES[key], []
        for p in body(key):
            if p[0] in ("turn", "pleat"):
                parts.append([p[0], [m(c) for c in p[1]], [[m(r), m(z)] for r, z in p[2]], p[3], p[4]])
            else:
                parts.append(["rod", [m(c) for c in p[1]], [m(c) for c in p[2]], m(p[3]), p[4]])
        out[key] = {"parts": parts, "top": m(top(key)), "d": m(v["d"]), "k": v.get("k", 2700), "lm": v["lm"], "emit": v.get("emit", "all"), "flush": key == "flush",
                    **({"at": m(v["at"]), "reach": m(714 if v.get("reach") else 0)} if key in SHADES else {})}
    return out


# ---------- Хүсэлт ----------
SHOW = ["гэрлийн сан", "gerliin san", "гэрлийн төрөл", "gerliin turul", "gerliin torol", "гэрлийн төрлүүд", "gerliin turluud", "гэрлийн сонголт", "gerliin songolt",
        "гэрлийн загвар", "gerliin zagvar", "гэрлийн жагсаалт", "gerliin jagsaalt", "ямар гэрэл", "yamar gerel", "өөр гэрэл", "uur gerel", "oor gerel", "өөр люстр", "uur lustr", "люстрын сан", "lustriin san", "люстр харуул", "lustr haruul", "абажур харуул", "abajur haruul", "abjur haruul", "абажурын сан", "abajuriin san", "abjuriin san", "абажурын загвар", "abajuriin zagvar", "abjuriin zagvar"]
LAMP = ["гэрэл", "gerel", "гэрл", "gerl", "люстр", "lustr", "lyustr", "дэнлүү", "denluu", "плафон", "plafon", "чийдэн", "chiiden", "абажур", "abajur", "abjur", "abazhur", "abajuur", "торшер", "torsher"]
SHADE = ["абажур", "abajur", "abjur", "abazhur", "abajuur", "торшер", "torsher"]
FLOOR = ["шалны", "shalnii", "shalny", "shaln", "торшер", "torsher"]
TABLE = ["ширээ", "shiree", "орны", "ornii", "хажуу", "hajuu", "тумб", "tumb", "шүүгээ", "shuugee"]
SET = ["болго", "bolgo", "соль", "soli", "сонго", "songo", "тавь", "tavi", "оруул", "oruul", "өлг", "ulg", "olg", "хий", "hii", "нэм", "nem", "авъя", "avya", "авья"]
TRACK_WORDS = ["замтай", "zamtai", "трек", "trek", "track"]


ALL = [*LAMPS, *SHADES]        # сангийн дугаарлалт


def request(c, has, shown=0):
    """Гэрлийн сангийн хүсэлт бол {'do': 'show'} эсвэл {'do': 'set', 'key': .., 'places': [..]}, үгүй бол None.
    shown: хамгийн сүүлд харуулсан сангийн төрлийн тоо (дугаараар сонгоход)."""
    import re
    if re.search(r"\d\s*[*xх]\s*\d", c):          # хэмжээтэй бол шинэ зургийн хүсэлт
        return None
    if not has(LAMP) and not (shown and re.match(r"\s*\d{1,2}\s*-?\s*[a-zа-яөү]", c) and len(c.split()) <= 4 and has(["сонго", "songo", "авъя", "avya", "авья"])):
        return None
    places = [p for p, words in PLACE_WORDS.items() if has(words)]
    if len(places) > 1 and "table" in places and ("meeting" in places or "bar" in places or "reception" in places):
        places.remove("table")                    # "хурлын ширээ", "барын ширээ"
    kind = ("floor" if has(FLOOR) else "table" if has(TABLE) else None) if has(SHADE) else None
    names = {k: v for k, v in SHADES.items() if v["kind"] == kind} if kind else LAMPS
    key = max((k for k in names if has(names[k]["words"])), key=lambda k: max(len(w) for w in names[k]["words"] if has([w])), default=None)      # хамгийн урт таарсан үгээр
    m = re.search(r"\b(\d{1,2})\s*-?\s*(?:р|r|ыг|ийг|iig|yg|дугаар|dugaar)\b(?!\s*(?:давхар|давхр|davhar|davhr|өрөө|uruu|oroo))", c)
    if not key and m and (has(SET) if shown else has(["сонго", "songo"])) and 1 <= int(m.group(1)) <= len(ALL):
        key = ALL[int(m.group(1)) - 1]
    if key in SHADES and has(SET):
        return {"do": "shade", "key": key, "places": places}
    if key and has(SET):
        return {"do": "set", "key": key, "places": places}
    if has(TRACK_WORDS) and not has(["соронзон", "soronzon", "магнит", "magnet"]) and (has(SET) or has(["хас", "has!"])):
        return {"do": "set", "key": "down" if has(["хас", "has!"]) else "track", "places": ["general"]}
    if has(SHOW):
        return {"do": "show", "places": places}
    return None


def named(c, has):
    """Шинэ зургийн хүсэлтэд нэрлэсэн гэрэл ("16x8 кофе шоп зур, ротан гэрэлтэй"): request-ийн адил, эсвэл None."""
    import re
    return request(re.sub(r"\d+\s*[*xх]\s*\d+", " ", c), lambda ws: ws is SET or has(ws)) if has(LAMP) else None


def assign(old, want, there, small=False):
    """Хүссэн төрлийг байруудад тавина. there: энэ зурагт гэрэл унждаг байрууд, small: ширээ нь
    кафены жижиг ширээ (600 мм-ээс том гэрэл ширээнээсээ том болно). (шинэ сонголт, тавьсан байрууд, тайлбар) буцаана."""
    key, places = want["key"], want["places"]
    if places == ["general"]:
        if "general" not in there:
            return None, [], "Замтай гэрлийг кофе шоп, ресторан, бар, тоглоомын заалд тавьдаг. Энэ зурагт тийм заал алга."
        return dict(old, general=key, own=1), places, ""
    v = LAMPS[key]
    ok = [p for p in (*v["places"], *(("island",) if "bar" in v["places"] or "table" in v["places"] and v["d"] <= 500 else ())) if not (small and p == "table" and v["d"] > 600)]
    good = [PLACES[p][0] for p in ok]
    got = [p for p in places or ok if p in there]
    if not got:
        where = ", ".join(PLACES[p][0] for p in PLACES if p in there)
        return None, [], (", ".join(PLACES[p][0] for p in places) or v["name"]) + ": энэ зурагт ийм гэрэл өлгөх газар алга" + (" (кафены жижиг ширээнээс том)." if small and not places and "table" in v["places"] else ".") + (f" Байгаа нь: {where}." if where else "")
    fits = [p for p in got if p in ok]
    if not fits:
        return None, [], f"{v['name']} ({PLACES[got[0]][0]}) тохирохгүй. Энэ гэрэл тохирох газар: {', '.join(good)}. \"gerliin san haruul\" гээд өөрийг сонгоорой."
    return dict(old, own=1, **{p: key for p in fits}), fits, ""


def listing(plan=None, there=()):
    """Сангийн жагсаалт, дугаартай; there: зурагт гэрэл унждаг байрууд, тэнд одоо байгааг тэмдэглэнэ."""
    used = {}
    for p, k in clean((plan or {}).get("lamps")).items():
        if p in PLACES and p in there:
            used.setdefault(k, []).append(PLACES[p][0])
    out = []
    for i, (k, v) in enumerate(LAMPS.items(), 1):
        out.append(f"{i}. {v['name']}, Ø{v['d']} мм, {v['lm']} лм, {v['k']}K. {v['info']}." + (f" Одоо: {', '.join(used[k])}." if k in used else ""))
    now = clean_shades((plan or {}).get("shades")).values()
    for i, (k, v) in enumerate(SHADES.items(), len(LAMPS) + 1):
        out.append(f"{i}. Абажур ({SHADE_KINDS[v['kind']]}): {v['name']}, өндөр {v['h']} мм, 2700K. {v['info'][0].upper() + v['info'][1:]}." + (" Одоо сонгосон." if k in now else ""))
    return "\n".join(out)


COLORS = {"dark": "#2b2b2d", "brass": "#b48a4a", "wood": "#a9794a", "rattan": "#c49a62", "white": "#f4f2ec", "fabric": "#ead9bd", "paper": "#fbeecb", "opal": "#fff3d6", "glow": "#ffd98a",
          "bulb": "#ffc85c", "glass": "#dfeaee", "fold": "#b9a98c", "linen": "#f3e6cd", "terra": "#d08a5e", "olive": "#a3a067", "amber": "#e2a04e", "alab": "#f6e6cb", "pearl": "#f7efe2", "jade": "#8fb08f",
          "clay": "#b5694a", "marble": "#e6e1d8", "chrome": "#c4c8cc", "ink": "#2f2c2a", "gold": "#e8bf6a"}


def picture(path, keys=None, width=2000):
    """Сангийн зураг: төрөл бүрийн дүрс, дугаар, хэмжээ, хаана тохирох. Хэмжээ нь бүгд нэг масштабтай."""
    from PIL import Image, ImageDraw, ImageFont

    def font(size, bold=False):
        for f in ("arialbd.ttf" if bold else "arial.ttf", "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(f, size)
            except OSError:
                continue
        return ImageFont.load_default()
    keys = list(keys or ALL)
    cols, S2 = 5, 2
    cw, ch = width // cols, 470
    rows = math.ceil(len(keys) / cols)
    im = Image.new("RGB", (width * S2, (110 + rows * ch + 20) * S2), "#f7f5f1")
    d = ImageDraw.Draw(im)
    q = lambda *v: tuple(int(a * S2) for a in v)
    d.text(q(30, 34), "Гэрлийн сан", font=font(40 * S2, True), fill="#222222")
    numbers = {key: i for i, key in enumerate(ALL, 1)}
    for i, key in enumerate(keys):
        v, stand = LAMPS.get(key) or SHADES[key], key in SHADES
        k = {"table": 0.42, "floor": 0.122}[v["kind"]] if stand else (cw - 70) / 900.0
        x, y = (i % cols) * cw, 110 + (i // cols) * ch
        d.rounded_rectangle(q(x + 10, y + 8, x + cw - 10, y + ch - 8), 14 * S2, fill="#ffffff", outline="#ddd8ce", width=S2)
        ceil_y, bottom = y + 34, y + 278
        X, Z = (lambda u, x=x: x + cw / 2 + u * k), (lambda z, b=bottom: b - z * k)
        if key == "flush":
            Z = lambda z, t=ceil_y, h=v["h"]: t + (h - z) * k
        base = bottom if stand else ceil_y                 # тавцан, шал эсвэл тааз
        d.line(q(x + 40, base, x + cw - 40, base), fill="#8c8c8c", width=2 * S2)
        lim = (bottom - ceil_y) / k
        if key != "flush" and not stand and top(key) < lim:
            d.line(q(X(0), ceil_y, X(0), Z(top(key))), fill="#444444", width=S2)
        for o in sorted(outline(key), key=lambda o: 1 if o[0] == "poly" else 2 if o[3] == "fold" else 0):
            if o[0] == "poly":
                d.polygon([q(X(u), Z(z)) for u, z in o[1]], fill=COLORS[o[2]], outline="#6d675c")
            else:
                a, b = o[1], o[2]
                if b[1] > lim or a[1] > lim:
                    lo, hi = sorted((a, b), key=lambda p: p[1])
                    f = (lim - lo[1]) / (hi[1] - lo[1])
                    a, b = lo, (lo[0] + (hi[0] - lo[0]) * f, lim)
                d.line([q(X(a[0]), Z(a[1])), q(X(b[0]), Z(b[1]))], fill=COLORS[o[3]], width=S2 if o[3] == "fold" else int(2.5 * S2))
        d.ellipse(q(x + 24, y + 48, x + 66, y + 90), fill="#222222")
        t = str(numbers[key])
        if v.get("new") or stand:
            d.text(q(x + cw - 30, y + 60), "2026", font=font(17 * S2, True), fill="#b4532a", anchor="ra")
        d.text(q(x + 45, y + 69), t, font=font(22 * S2, True), fill="#ffffff", anchor="mm")
        words, lines = v["name"].split(), [""]
        f = font(21 * S2, True)
        for w in words:
            if d.textlength((lines[-1] + " " + w).strip(), font=f) > (cw - 60) * S2:
                lines.append("")
            lines[-1] = (lines[-1] + " " + w).strip()
        yy = y + 300
        for s in lines[:2]:
            d.text(q(x + 30, yy), s, font=f, fill="#222222")
            yy += 27
        f = font(17 * S2)
        for s in ((f"Абажур, {SHADE_KINDS[v['kind']]}. Өндөр {v['h']} мм, Ø{v['d']} мм, 2700K", v["info"]) if stand else
                  (f"Ø{v['d']} мм, {v['w']} Вт, {v['lm']} лм, {v['k']}K", ", ".join(PLACES[p][0] for p in v["places"]))):
            words, line = s.split(), ""
            for w in words + [None]:
                if w is None or d.textlength((line + " " + w).strip(), font=f) > (cw - 60) * S2:
                    d.text(q(x + 30, yy + 4), line, font=f, fill="#666055")
                    yy += 23
                    line = w or ""
                else:
                    line = (line + " " + w).strip()
    im.save(path)
    return path
