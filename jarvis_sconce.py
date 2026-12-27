"""JARVIS: ханын гэрлийн (бра) сан. Зочны өрөө, унтлагын өрөө, заалын хананд хосоор тавигдах гэрлийн төрлүүд.

plan["sconces"] = {"v": хувилбарын тоо, "rooms": {бүс эсвэл "*": төрөл}}. Ийм түлхүүргүй хуучин зурагт дээш доош хайрцаг гэрэл (код ХБ) хэвээр.
Төрлийг хэв маягт зохих сангаас (POOL) өрөө бүрд өөрөөр сонгоно; "rooms" нь хэрэглэгчийн нэрлэсэн нь.

Хэсэг (PARTS) нь дэлгээс, төрлийн хуудас, сонголтын зураг, 3D рендерт ижил орно. Хэмжээ мм: u хананы дагуу (голоосоо), v ханаас өрөө рүү,
z гэрлийн доод ирмэгээс. Вт, лм нь ердийн LED-ийн жишиг, худалдаж авах загварын паспортоор солино.
"""
import math
import re

_ball = lambda u, v, r, z, m: ("turn", (u, v), [(max(1, r * math.cos(a)), z + r * math.sin(a)) for a in [math.pi * (k / 12 - 0.5) for k in range(13)]], m, True)
_plate = lambda z, r=48, m="metal": ("disc", (0, z), [(r, 0), (r, 16)], m, True)             # хананы суурь
_hoop = lambda v, r, w, z, h, m: ("turn", (0, v), [(r - w, z), (r, z), (r, z + h), (r - w, z + h), (r - w, z)], m, False)

# түлхүүр: нэр, тайлбар, танигдах үгс, өргөн, өндөр, ханаас гарах, Вт, лм, K, байрлах өндөр (төв, шалнаас), хэсгүүд, гэрэл
# гэрэл: ("spot", цэг, чиглэл, өнцөг°, хувь) | ("point", цэг, хувь)
_both = lambda v, h, a=95: [("spot", (0, v, -15), (0, 0.12, -1), a, 0.5), ("spot", (0, v, h + 15), (0, 0.12, 1), a, 0.5)]
TYPES = {
    "box": dict(name="Дээш доош хайрцаг", info="хана руу дээш, доош хоёр цацраг", words=["хайрцаг", "hairtsag", "hairtsg", "дээш доош", "deesh doosh"], w=100, h=250, d=90, watt=8, lm=500, k=2700, at=1725,
                parts=[("box", (-50, 10, 0, 50, 90, 250), "metal"), ("box", (-35, 20, -1, 35, 80, 1), "glow"), ("box", (-35, 20, 249, 35, 80, 251), "glow")], lights=_both(60, 250)),
    "tube": dict(name="Гуулин цилиндр, дээш доош", info="нарийн гуулин хоолой, хоёр тийш цацрагтай", words=["цилиндр", "tsilindr", "хоолой", "hooloi", "гуулин", "guulin"], w=64, h=300, d=97, watt=8, lm=500, k=2700, at=1725,
                 parts=[("box", (-18, 0, 90, 18, 34, 210), "brass"), ("turn", (0, 65), [(32, 0), (32, 300)], "brass", True), ("turn", (0, 65), [(26, -1), (26, 1)], "glow", True), ("turn", (0, 65), [(26, 299), (26, 301)], "glow", True)],
                 lights=_both(65, 300, 80)),
    "globe": dict(name="Сүүн шилэн бөмбөлөг", info="зөөлөн гэрэл жигд тархана", words=["бөмбөлөг", "bumbulug", "bombolog", "сүүн шил", "suun shil", "globe"], w=150, h=150, d=185, watt=7, lm=550, k=2700, at=1725,
                  parts=[_plate(75), ("rod", (0, 14, 75), (0, 45, 75), 9, "metal"), ("disc", (0, 75), [(34, 34), (34, 48)], "metal", True), _ball(0, 110, 75, 75, "opal")], lights=[("point", (0, 110, 75), 1.0)]),
    "shade": dict(name="Даавуун бүрхүүлтэй", info="дулаан, тайван; унтлага, зочны өрөөнд", words=["даавуу", "daavuu", "бүрхүүл", "burhuul", "фабрик", "fabric"], w=170, h=270, d=185, watt=7, lm=500, k=2700, at=1725,
                  parts=[_plate(60), ("rod", (0, 14, 60), (0, 100, 60), 7, "metal"), ("rod", (0, 100, 55), (0, 100, 150), 7, "metal"), ("turn", (0, 100), [(85, 100), (60, 270)], "fabric", False),
                         ("turn", (0, 100), [(80, 112), (80, 114)], "opal", True)], lights=[("point", (0, 100, 180), 0.5), ("spot", (0, 100, 95), (0, 0, -1), 110, 0.25), ("spot", (0, 100, 275), (0, 0, 1), 110, 0.25)]),
    "disc": dict(name="Гэрэлт диск", info="дискний араас хана руу тойрсон гэрэл", words=["диск", "disc", "disk", "тойрсон гэрэл", "toirson gerel"], w=260, h=260, d=60, watt=10, lm=650, k=2700, at=1725,
                 parts=[("disc", (0, 130), [(70, 0), (70, 36)], "white", True), ("disc", (0, 130), [(112, 32), (112, 40)], "glow", True), ("disc", (0, 130), [(130, 42), (130, 56), (124, 60)], "white", True)],
                 lights=[("point", (120 * math.cos(q), 26, 130 + 120 * math.sin(q)), 0.1) for q in [math.pi * k / 5 for k in range(10)]]),
    "line": dict(name="Босоо шугаман LED", info="нарийн урт зураас, орчин үеийн цэвэр хэлбэр", words=["шугаман", "shugaman", "босоо", "bosoo", "зураас", "zuraas", "linear"], w=30, h=600, d=47, watt=12, lm=800, k=3000, at=1650,
                 parts=[("box", (-15, 0, 0, 15, 45, 600), "metal"), ("box", (-10, 45, 10, 10, 47, 590), "glow")], lights=[("point", (0, 70, z), 0.25) for z in (75, 225, 375, 525)]),
    "candle": dict(name="Лаан хэлбэрийн, хос мөчтэй", info="сонгодог орчинд", words=["лаан", "laan", "хос мөч", "hos much", "hos moch", "сонгодог", "songodog", "candle"], w=236, h=290, d=125, watt=8, lm=600, k=2700, at=1725,
                   parts=[("disc", (0, 90), [(42, 0), (42, 10), (22, 22)], "brass", True), ("rod", (0, 15, 150), (0, 15, 30), 9, "brass")]
                   + [p for s in (-1, 1) for p in (("rod", (0, 20, 80), (s * 45, 75, 50), 6, "brass"), ("rod", (s * 45, 75, 50), (s * 90, 95, 92), 6, "brass"), ("turn", (s * 90, 95), [(10, 88), (25, 96), (28, 110)], "brass", True),
                                                   ("turn", (s * 90, 95), [(11, 110), (11, 205)], "white", True), ("turn", (s * 90, 95), [(3, 205), (14, 222), (10, 250), (1, 280)], "bulb", False))],
                   lights=[("point", (-90, 95, 240), 0.5), ("point", (90, 95, 240), 0.5)]),
    "swing": dict(name="Эргэдэг мөчтэй, уншлагын", info="орны толгой, буйдангийн хажууд; толгойг нь эргүүлнэ", words=["эргэдэг", "ergedeg", "мөчтэй", "muchtei", "mochtei", "уншлаг", "unshlag", "swing"], w=170, h=190, d=300, watt=7, lm=500, k=2700, at=1500,
                  zones=("living", "bedroom", "manager"), parts=[_plate(160, 40), ("rod", (0, 14, 160), (45, 110, 160), 6, "metal"), ("rod", (45, 110, 160), (0, 215, 160), 6, "metal"), ("rod", (45, 110, 148), (45, 110, 172), 9, "metal"),
                                                      ("turn", (0, 215), [(85, 0), (80, 40), (52, 100), (20, 125), (16, 172)], "metal", False), ("turn", (0, 215), [(2, 12), (24, 20), (30, 42), (18, 80)], "bulb", False)],
                  lights=[("spot", (0, 215, 8), (0, -0.1, -1), 120, 0.9), ("point", (0, 215, -20), 0.1)]),
    "paper": dict(name="Цаасан дэнлүү, модон хүрээтэй", info="Япон, Солонгос орчинд; зөөлөн сарнисан гэрэл", words=["цаасан", "tsaasan", "дэнлүү", "denluu", "paper", "lantern"], w=150, h=320, d=130, watt=8, lm=500, k=2700, at=1725,
                  parts=[("box", (-68, 12, 10, 68, 122, 310), "paper")] + [("box", (u - 7, v - 7, 0, u + 7, v + 7, 320), "wood") for u in (-68, 68) for v in (12, 122)]
                  + [("box", (-75, v - 7, z, 75, v + 7, z + 14), "wood") for v in (12, 122) for z in (0, 306)] + [("box", (u - 7, 5, z, u + 7, 129, z + 14), "wood") for u in (-68, 68) for z in (0, 306)]
                  + [("box", (-68, 120, z, 68, 127, z + 7), "wood") for z in (105, 208)] + [("box", (-3, 120, 10, 4, 127, 310), "wood")], lights=[("point", (0, 67, 160), 1.0)]),
    "rattan": dict(name="Сүлжмэл (ротан) бүрхүүлтэй", info="байгалийн материалтай орчинд", words=["ротан", "rotan", "rattan", "сүлжмэл", "suljmel", "зэгсэн", "zegsen"], w=190, h=230, d=205, watt=7, lm=500, k=2700, at=1725,
                   parts=[_plate(195, 42), ("rod", (0, 14, 195), (0, 108, 195), 7, "metal")] + [_hoop(108, r, 6, z, 11, "rattan") for r, z in ((95, 0), (93, 24), (89, 48), (83, 72), (75, 96), (65, 120), (53, 144), (39, 168))]
                   + [("rod", (0.98 * 92 * math.cos(q), 108 + 0.98 * 92 * math.sin(q), 5), (36 * math.cos(q), 108 + 36 * math.sin(q), 176), 2.5, "rattan") for q in [math.pi * k / 6 for k in range(12)]]
                   + [("turn", (0, 108), [(41, 178), (12, 192), (12, 230)], "rattan", True), ("turn", (0, 108), [(2, 70), (22, 80), (30, 105), (22, 135), (13, 168)], "bulb", False)], lights=[("point", (0, 108, 60), 1.0)]),
    "bulb": dict(name="Ил чийдэн (Эдисон)", info="лофт, баарны орчинд", words=["ил чийдэн", "il chiiden", "эдисон", "edison", "филамент", "filament"], w=95, h=260, d=145, watt=6, lm=450, k=2200, at=1725,
                 parts=[_plate(40, 45), ("rod", (0, 14, 40), (0, 95, 40), 8, "metal"), ("turn", (0, 95), [(20, 25), (22, 95)], "brass", True), ("turn", (0, 95), [(17, 95), (24, 115), (46, 175), (40, 220), (20, 252), (2, 260)], "glass", False),
                        ("rod", (0, 95, 120), (0, 95, 215), 5, "bulb")], lights=[("point", (0, 95, 170), 1.0)]),
    "glass": dict(name="Шилэн цилиндр, гуулин тагтай", info="тунгалаг шил гялалзана, тансаг орчинд", words=["шилэн", "shilen", "shiln", "тунгалаг", "tungalag", "glass"], w=100, h=290, d=125, watt=8, lm=550, k=2700, at=1725,
                  parts=[("box", (-22, 0, 80, 22, 18, 210), "brass"), ("rod", (0, 16, 145), (0, 24, 145), 9, "brass"), ("turn", (0, 72), [(50, 0), (50, 22)], "brass", True), ("turn", (0, 72), [(50, 268), (50, 290)], "brass", True),
                         ("turn", (0, 72), [(46, 22), (46, 268)], "glass", False), ("turn", (0, 72), [(17, 24), (17, 262)], "opal", True)], lights=[("point", (0, 72, 145), 1.0)]),
    "bowl": dict(name="Гипсэн хагас аяга, дээш", info="гэрэл дээш тусаж таазнаас ойно; ханын өнгөөр будаж болно", words=["гипс", "gips", "аяга", "ayaga", "хагас", "hagas", "plaster"], w=280, h=140, d=140, watt=10, lm=750, k=2700, at=1800,
                 parts=[("half", (0, 0), [(20, 0), (75, 14), (115, 52), (134, 100), (140, 140), (130, 140), (105, 60), (20, 22)], "white", True), ("half", (0, 0), [(100, 62), (100, 64)], "glow", True)],
                 lights=[("spot", (0, 60, 90), (0, 0.15, 1), 130, 1.0)]),
    "ring": dict(name="Гэрэлт цагираг", info="LED цагираг, орчин үеийн гол чимэг", words=["цагираг", "tsagirag", "бөгж", "bugj", "ring"], w=280, h=280, d=62, watt=12, lm=800, k=3000, at=1725,
                 parts=[("disc", (0, 140), [(38, 0), (38, 20)], "metal", True), ("rod", (0, 18, 140), (0, 40, 140), 8, "metal"), ("rod", (-122, 42, 140), (122, 42, 140), 5, "metal"),
                        ("disc", (0, 140), [(118, 34), (140, 34), (140, 56), (118, 56), (118, 34)], "metal", False), ("disc", (0, 140), [(121, 57), (137, 57), (137, 62), (121, 62), (121, 57)], "glow", False)],
                 lights=[("point", (129 * math.cos(q), 85, 140 + 129 * math.sin(q)), 1 / 6) for q in [math.pi * k / 3 for k in range(6)]]),
}
CODE = {k: f"ХБ-{i}" for i, k in enumerate(TYPES, 1)}
KEY = {c: k for k, c in CODE.items()}
OLD = "ХБ"                      # сонголтгүй хуучин зургийнх
POOL = {    # хэв маягт зохих төрлүүд
    "scandinavian": ("globe", "disc", "swing", "line", "shade", "tube"), "warm_minimal": ("disc", "tube", "bowl", "line", "shade"), "japandi": ("paper", "bowl", "line", "disc"),
    "organic_modern": ("rattan", "bowl", "disc", "globe"), "luxury_modern": ("glass", "ring", "tube", "line", "shade"), "modern_classic": ("candle", "shade", "glass", "globe"),
    "soft_loft": ("bulb", "swing", "box", "tube"), "concrete": ("box", "tube", "line", "swing"), "concrete_bar": ("bulb", "box", "tube", "glass"), "mongolian": ("shade", "tube", "disc", "candle", "globe"), "japanese": ("paper", "bowl", "line", "disc"), "hanok": ("paper", "line", "bowl", "disc"),
    "trend_2026": ("ring", "glass", "bowl", "globe", "disc"), "tech_gaming": ("line", "ring", "box", "tube"), "mid_century": ("globe", "swing", "disc", "shade"), "green_office": ("rattan", "box", "line", "globe"),
    "earthy_cafe": ("rattan", "globe", "bowl", "bulb"), "speakeasy": ("bulb", "glass", "candle", "shade"), "neo_bar": ("ring", "line", "box", "tube"), "velvet_lounge": ("glass", "globe", "candle", "shade"),
    "beige_boutique": ("line", "tube", "disc", "ring"), "olive_salon": ("globe", "glass", "ring", "disc"), "blush_beauty": ("globe", "ring", "glass", "tube"), "clay_spa": ("bowl", "rattan", "disc", "tube"),
}
ZONES = {"living": "зочны өрөө", "bedroom": "унтлагын өрөө", "dining": "заал", "reception": "хүлээн авах", "manager": "захирлын өрөө", "meeting": "хурлын өрөө",
         "game": "тоглоомын өрөө", "treat": "массажны өрөө", "relax": "тайвшрах өрөө"}         # бра тавигддаг өрөөнүүд (jarvis_finish.hang)
SOURCES = "Төв нь шалнаас 1500-1800 мм (түгээмэл жишиг). Загвар, Вт, лм нь жишиг: худалдаж авах загварын паспортоор солино."


def clean(value):
    """Хадгалсан сонголтоос зөвхөн таньдаг хэсэг. Буруу бол None."""
    if not isinstance(value, dict):
        return None
    try:
        v = max(0, int(value.get("v") or 0)) % 100000
    except (TypeError, ValueError):
        v = 0
    rooms = value.get("rooms") if isinstance(value.get("rooms"), dict) else {}
    return {"v": v, "rooms": {k: t for k, t in rooms.items() if (k == "*" or k in ZONES) and t in TYPES}}


def fits(key, zone):
    return zone in TYPES[key].get("zones", ZONES)


def choose(plan, zones):
    """Бра тавигдах өрөөнүүдийн (бүсийн жагсаалт, дарааллаараа) төрөл. Сонголтгүй хуучин зурагт None-ууд."""
    own = clean(plan.get("sconces"))
    if own is None:
        return [None] * len(zones)
    pool, out = POOL.get(plan.get("style"), POOL["scandinavian"]), []
    for i, z in enumerate(zones):
        n = len(pool)
        row = [k for k in (pool[(own["v"] + i + j) % n] for j in range(n)) if fits(k, z)]
        out.append(next((k for k in row if k not in out), row[0]))         # зэргэлдээ өрөөнүүд өөр төрөлтэй
    said = [own["rooms"].get(z) or own["rooms"].get("*") for z in zones]
    return [s if s and fits(s, z) else k for s, z, k in zip(said, zones, out)]


def base(key, ceil, low=0):
    """Доод ирмэгийн өндөр: тавилгаас (low) дээш, таазнаас доош багтана."""
    v = TYPES[key]
    return round(min(max(v["at"] - v["h"] / 2, low + 150), ceil - 150 - v["h"]))


def fixtures():
    """jarvis_light.FIX-ийн мөрүүд."""
    return {CODE[k]: (f"Ханын гэрэл: {v['name'][0].lower() + v['name'][1:]}, {v['k']}K", v["watt"], v["lm"], "Г4") for k, v in TYPES.items()}


# ---------- Дүрс ----------
def outline(key, side=False):
    """Урдаас (u, z), эсвэл хажуугаас (v, z) харсан дүрс: [("poly", цэгүүд, материал) | ("circle", төв, радиус, материал) | ("line", a, b, материал)]."""
    out = []
    rect = lambda a, b, c, d, m: ("poly", [(a, b), (c, b), (c, d), (a, d)], m)
    for p in TYPES[key]["parts"]:
        if p[0] == "half" and p[3] == "glow":            # аяганы дотор, харагдахгүй
            continue
        if p[0] == "box":
            u0, v0, z0, u1, v1, z1 = p[1]
            out.append(rect(v0, z0, v1, z1, p[2]) if side else rect(u0, z0, u1, z1, p[2]))
        elif p[0] in ("turn", "half"):
            c, prof = p[1][1 if side else 0], p[2]
            if prof[0] == prof[-1]:
                R, z0, z1 = max(r for r, _ in prof), min(z for _, z in prof), max(z for _, z in prof)
                prof = [(R, z0), (R, z1)]
            elif p[0] == "half":                         # гадна тал нь л харагдана
                prof = prof[:max(range(len(prof)), key=lambda i: prof[i][0]) + 1]
            left = [(0, z) for _, z in reversed(prof)] if side and p[0] == "half" else [(c - r, z) for r, z in reversed(prof)]
            out.append(("poly", [(c + r, z) for r, z in prof] + left, p[3]))
        elif p[0] == "disc":
            (u, z), prof = p[1], p[2]
            R = max(r for r, _ in prof)
            if side:
                out.append(rect(min(v for _, v in prof), z - R, max(v for _, v in prof), z + R, p[3]))
            else:
                out.append(("circle", (u, z), R, p[3]))
                if not p[4]:
                    out.append(("circle", (u, z), min(r for r, _ in prof), "back"))
        else:
            _, a, b, r, m = p
            i = 1 if side else 0
            if math.dist((a[i], a[2]), (b[i], b[2])) > 2:
                out.append(("line", (a[i], a[2]), (b[i], b[2]), m, r))
    return out


def draw(S, layer, key, u, z, side=False, sg=1):
    """Дэлгээс, төрлийн хуудас дээр. side: хажуугаас, u нь хананы гадаргуу; sg: өрөө аль талд нь."""
    at = lambda p: (u + p[0] * (sg if side else 1), z + p[1])
    rows = outline(key, side)
    if not side:                                             # их биеийн ард бүтэн далдлагдсан суурийг зурахгүй
        def ext(o):
            q = o[1] if o[0] == "poly" else [(o[1][0] - o[2], o[1][1] - o[2]), (o[1][0] + o[2], o[1][1] + o[2])] if o[0] == "circle" else o[1:3]
            return min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q)
        solid = [(i, ext(o)) for i, o in enumerate(rows) if o[0] != "line" and o[-1] not in ("glass", "glow", "back") and not (i + 1 < len(rows) and rows[i + 1][-1] == "back")]
        rows = [o for i, o in enumerate(rows) if not any(j > i and q[0] < ext(o)[0] and q[1] < ext(o)[1] and q[2] > ext(o)[2] and q[3] > ext(o)[3] for j, q in solid)]
    for o in rows:
        if o[0] == "poly":
            S.pl(layer, [at(p) for p in o[1]])
        elif o[0] == "circle":
            S.circle(layer, at(o[1]), o[2])
        else:
            S.line(layer, at(o[1]), at(o[2]))


def scene(codes):
    """Рендерт өгөх хэлбэр, метрээр: {код: {...}}."""
    m = lambda v: round(v / 1000.0, 4)
    out = {}
    for code in codes:
        v, parts = TYPES[KEY[code]], []
        for p in v["parts"]:
            if p[0] == "box":
                parts.append(["box", [m(c) for c in p[1]], p[2]])
            elif p[0] == "rod":
                parts.append(["rod", [m(c) for c in p[1]], [m(c) for c in p[2]], m(p[3]), p[4]])
            else:
                parts.append([p[0], [m(c) for c in p[1]], [[m(a), m(b)] for a, b in p[2]], p[3], p[4]])
        out[code] = {"parts": parts, "k": v["k"], "lm": v["lm"], "lights": [[q[0], [m(c) for c in q[1]], *q[2:]] for q in v["lights"]]}
    return out


# ---------- Хүсэлт ----------
BRA = ["бра!", "браг", "браны", "бранууд", "bra!", "brag!", "braig!", "braa!", "braanii", "branii", "branuud", "sconce"]
HANA = r"(?:ханын|хананы|ханан дээрх|hananii|haniin|hanin|hanii|hanyn|hanan deerh)"
LAMP = r"(?:гэрэл|гэрл|gerel|gerl)(?!түүл|tuul|tuil|tvvl)"
SHOW = ["хувилбар", "huvilbar", "загвар", "zagvar", "сан!", "san!", "сангаа", "sangaa", "төрөл", "төрл", "turul", "torol", "turl", "torl", "жагсаалт", "jagsaalt", "сонголт", "songolt", "ямар", "yamar", "дизайн", "dizain", "design", "харуул", "haruul"]
SET = ["болго", "bolgo", "соль", "soli", "сонго", "songo", "тавь", "tavi", "оруул", "oruul", "хий", "hii", "нэм", "nem", "авъя", "avya", "авья"]
OTHER = ["өөр", "uur", "oor!", "өөрөөр", "ondoo", "өөрчил", "uurchil", "oorchil", "дараагийн", "daraagiin", "соль", "soli", "олон төрл", "olon turl", "olon torl", "olon turul", "olon torol"]
ROOMS = {"living": ["зочны", "zochnii", "zochny", "том өрөө", "tom uruu", "tom oroo"], "bedroom": ["унтлаг", "untlag", "хүүхд", "huuhd"], "dining": ["заал!", "заалны", "заалын", "zaal!", "zaalnii", "zaaliin", "zaalnii", "хоолны", "hoolnii"], "reception": ["хүлээн авах", "huleen avah", "ресепшн", "resepshn"],
         "manager": ["захирл", "zahirl"], "meeting": ["хурл", "hurl", "hural"], "game": ["тоглоом", "togloom"]}


def _said(c, has):
    """Ханын гэрлийн тухай өгүүлбэр эсэх: "ханын гэрэл", "ханын 3-р гэрлийг", "ханын ротан гэрэл", "бра"."""
    if has(BRA):
        return True
    m = re.search(rf"\b{HANA}\s+((?:\S+\s+){{0,3}}?){LAMP}", c)
    if not m or re.search(r"загварыг|zagvar[iy]+g", m.group(1)):      # "haniin zagvariig gerelt tsagirag bolgo" нь ханын загвар (jarvis_walls)
        return False
    known = [w.rstrip("!") for t in TYPES.values() for q in t["words"] for w in q.split()] + ["загвар", "zagvar", "хэлбэр", "helber", "olon", "олон"]
    return all(re.match(r"\d", w) or w in ("r", "р", "dugaar", "дугаар") or any(w.startswith(k) for k in known) for w in m.group(1).split())


def named_type(has):
    return next((k for k, t in TYPES.items() if has(t["words"])), None)


def request(c, has, shown=False):
    """{'do': 'show'|'set'|'next', 'key', 'rooms'}, ханын гэрлийн хүсэлт биш бол None. shown: сангаа саяхан харуулсан (дугаараар сонгоход)."""
    if re.search(r"\d\s*[*xх]\s*\d", c):                   # хэмжээтэй бол шинэ зургийн хүсэлт
        return None
    short = shown and len(c.split()) <= 3 and re.match(r"\s*\d{1,2}\s*-?\s*[a-zа-яөү]", c) and has(["сонго", "songo", "авъя", "avya", "авья"]) and not has(["хана", "hana"])
    if not short and not _said(c, has):
        return None
    rooms = [z for z, words in ROOMS.items() if has(words)]
    key = named_type(has)
    m = re.search(r"\b(\d{1,2})\s*-?\s*(?:р|r|ыг|ийг|iig|yg|дугаар|dugaar)\b(?!\s*(?:давхар|давхр|davhar|davhr|өрөө|uruu|oroo))", c)
    if not key and m and has(SET) and 1 <= int(m.group(1)) <= len(TYPES):
        key = list(TYPES)[int(m.group(1)) - 1]
    if key and has(SET):
        return {"do": "set", "key": key, "rooms": rooms}
    if has(OTHER) and has(SET + OTHER[7:]):
        return {"do": "next", "key": None, "rooms": rooms}
    if has(SHOW):
        return {"do": "show", "key": None, "rooms": rooms}
    return None


def named(c, has_in):
    """Шинэ зургийн хүсэлтэд нэрлэсэн ханын гэрэл ("12x10 baishin zur, zochnii uruund laan helbertei haniin gereltei"): ({'key', 'rooms'} эсвэл None, үлдсэн
    хүсэлт). Үлдсэнд нь унжсан гэрлийн нэр давхар танигдахгүй. has_in(текст, үгс)."""
    got, rest = None, []
    for part in re.split(r"([,.;]|\bба\b|\bbolon\b|\bболон\b|\bba\b)", c):
        h = lambda ws, p=part: has_in(p, ws)
        if _said(part, h):
            key = named_type(h)
            if key:
                got = {"key": key, "rooms": [z for z, ws in ROOMS.items() if h(ws)]}
                continue
            part = re.sub(rf"\b{HANA}\s+(?:\S+\s+){{0,3}}?{LAMP}\S*", " ", part)      # төрөлгүй нэрлэсэн ч ханын загвар болж танигдахгүй
        rest.append(part)
    return got, "".join(rest)


def assign(plan, want, there):
    """Хүсэлтийг тусгасан (шинэ сонголт, тайлбар). there: [(бүс, одоогийн төрөл)] бра тавигдсан өрөөнүүд. Болохгүй бол (None, шалтгаан)."""
    old = clean(plan.get("sconces")) or {"v": 0, "rooms": {}}
    zones = list(dict.fromkeys(z for z, _ in there if not want["rooms"] or z in want["rooms"]))
    if not zones:
        return None, "Энэ зурагт ханын гэрэл тавих " + ("тийм өрөө, эсвэл сул хана" if want["rooms"] else "сул хана") + " алга (чулуу, рейкгүй, тавилгаар хаагдаагүй хана хэрэгтэй)."
    if want.get("key"):
        key = want["key"]
        ok = [z for z in zones if fits(key, z)]
        if not ok:
            return None, f"{TYPES[key]['name']} гэрэл энд тохирохгүй ({', '.join(ZONES[z] for z in zones)}): ханаас {TYPES[key]['d']} мм гардаг тул хүн дайрна."
        return {"v": old["v"], "rooms": {**{z: t for z, t in old["rooms"].items() if z != "*" or want["rooms"]}, **{z: key for z in ok}}}, ""
    if not want["rooms"]:
        return {"v": old["v"] + (1 if plan.get("sconces") else 0), "rooms": {}}, ""
    pool, new = POOL.get(plan.get("style"), POOL["scandinavian"]), dict(old["rooms"])
    for z in zones:                                        # зөвхөн нэрлэсэн өрөөнийх дараагийн төрөлд шилжинэ
        row, now = [k for k in pool if fits(k, z)], next((k for q, k in there if q == z), None)
        new[z] = row[(row.index(now) + 1) % len(row)] if now in row else row[0]
    return {"v": old["v"], "rooms": new}, ""


def listing(now=None):
    """Сангийн жагсаалт. now: {төрөл: [өрөөний нэр]} зурагт одоо байгаа нь."""
    now = now or {}
    return "\n".join(f"{i}. {t['name']}: {t['info']}." + (f" Одоо: {', '.join(now[k])}." if k in now else "") for i, (k, t) in enumerate(TYPES.items(), 1))


COLORS = {"metal": "#3a3a3d", "back": "#e9e4db"}


def picture(path, width=2000):
    """Сангийн зураг: төрөл бүр урдаасаа, хананд тусах гэрэлтэйгээ, дугаар, хэмжээтэй. Бүгд нэг масштабтай."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
    import jarvis_lamps as LP
    colors = dict(LP.COLORS, **COLORS)

    def font(size, bold=False):
        for f in ("arialbd.ttf" if bold else "arial.ttf", "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(f, size)
            except OSError:
                continue
        return ImageFont.load_default()
    cols, cw, ch, top, k = 5, width // 5, 500, 100, 0.40
    rows = math.ceil(len(TYPES) / cols)
    im = Image.new("RGB", (width, top + rows * ch + 20), "#f7f5f1")
    glow = Image.new("L", im.size, 0)
    d, g = ImageDraw.Draw(im), ImageDraw.Draw(glow)
    cells = [(key, (i % cols) * cw, top + (i // cols) * ch) for i, key in enumerate(TYPES)]
    for key, x, y in cells:                                # хана, гэрлийн туссан толбо
        d.rectangle((x + 10, y + 8, x + cw - 10, y + 348), fill="#b9b1a5")
        v, X, Z = TYPES[key], x + cw / 2, y + 178 + TYPES[key]["h"] * k / 2
        for q in v["lights"]:
            u, _, z = q[1]
            if q[0] == "spot":
                a, r = math.radians(q[3] / 2 * 0.8), 125
                s = -1 if q[2][2] > 0 else 1
                g.polygon([(X + u * k - 8, Z - z * k), (X + u * k + 8, Z - z * k), (X + u * k + r * math.sin(a), Z - z * k + s * r), (X + u * k - r * math.sin(a), Z - z * k + s * r)], fill=150)
            else:
                r = 62 if len(v["lights"]) == 1 else 38
                g.ellipse((X + u * k - r, Z - z * k - r, X + u * k + r, Z - z * k + r), fill=150)
    mask = Image.new("L", im.size, 0)
    for _, x, y in cells:
        ImageDraw.Draw(mask).rectangle((x + 10, y + 8, x + cw - 10, y + 348), fill=255)
    im.paste(Image.new("RGB", im.size, "#fff0cf"), (0, 0), ImageChops.multiply(glow.filter(ImageFilter.GaussianBlur(24)), mask))
    d = ImageDraw.Draw(im)
    d.text((30, 26), "Ханын гэрлийн сан", font=font(40, True), fill="#222222")
    for i, (key, x, y) in enumerate(cells, 1):
        v, X, Z = TYPES[key], x + cw / 2, y + 178 + TYPES[key]["h"] * k / 2
        P = lambda p: (X + p[0] * k, Z - p[1] * k)
        for o in outline(key):
            if o[0] == "poly":
                d.polygon([P(p) for p in o[1]], fill=colors[o[2]], outline="#6d675c")
            elif o[0] == "circle":
                (a, b), r = P(o[1]), o[2] * k
                d.ellipse((a - r, b - r, a + r, b + r), fill=colors[o[3]], outline="#6d675c")
            else:
                d.line([P(o[1]), P(o[2])], fill=colors[o[3]], width=max(2, round(o[4] * 2 * k)))
        d.ellipse((x + 22, y + 20, x + 64, y + 62), fill="#222222")
        d.text((x + 43, y + 41), str(i), font=font(22, True), fill="#ffffff", anchor="mm")
        yy = y + 358
        for f, color, s, step, most in ((font(21, True), "#222222", v["name"], 27, 2), (font(17), "#666055", f"{v['w']}x{v['h']} мм, {v['watt']} Вт, {v['lm']} лм, {v['k']}K", 23, 1), (font(17), "#666055", v["info"], 22, 2)):
            line, lines = "", []
            for w in s.split():
                if d.textlength((line + " " + w).strip(), font=f) > cw - 44:
                    lines.append(line)
                    line = ""
                line = (line + " " + w).strip()
            for q in (lines + [line])[:most]:
                d.text((x + 20, yy), q, font=f, fill=color)
                yy += step
    im.save(path)
    return path
