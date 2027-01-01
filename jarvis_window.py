"""JARVIS: цонхны загварын сан. Хуваалт, өндөр, рамны материал, өнгө.

Нэг загварын хэлбэр (geom) нь фасад, ханын дэлгээс, цонхны жагсаалтын хуудас, SketchUp, рендерт бүгдэд нь ижил ордог.
plan["windows"] = {"all": {"type", "mat", "color"}, "rooms": {өрөөний төрөл: {...}}}. Байхгүй бол өмнөх энгийн цонх (900-2400) хэвээр.
Хэмжээ мм. Рамны өргөн нь жишиг: үйлдвэрлэгчийн профилиор солино.

Аюулгүйн дүрэм: гал тогооны тавцан, угаалтуур, өндөр тавилгын ард болон нойтон өрөө, шатанд цонхны тавцан 900-аас доошгүй.
"""
import json
import math
import re
import threading

import jarvis_plan as P

SILL, LEGACY_H = 900, 1500
MATS = {   # рам: (нэр, хүрээ, хуваагч, нарийн хуваалт мм, таних үгс, үндсэн өнгө)
    "steel": ("металл", 45, 40, 25, ["метал", "metal", "төмөр", "tumur", "tomor", "ган рам", "gan ram", "steel"], "black"),
    "alu": ("хөнгөн цагаан", 60, 55, 30, ["хөнгөн цагаан", "hungun tsagaan", "hongon tsagaan", "hungun cagaan", "алюмин", "alyumin", "alumin", "aluminum"], "graphite"),
    "pvc": ("хуванцар", 75, 90, 28, ["хуванцар", "huvantsar", "huvancar", "вакум", "vakum", "vacuum", "pvc", "пвх"], "white"),
    "wood": ("модон", 80, 80, 32, ["модон", "modon", "мод!", "mod!", "wood"], "brown"),
}
RGB = {"white": "F1EEE6", "beige": "D9C7A6", "grey": "A3A5A5", "graphite": "3B3E42", "black": "232426", "brown": "6B4630", "bronze": "7A5C3A", "green": "4C6350", "blue": "3F5F80", "red": "98432F"}
COLOR_MN = {"white": "цагаан", "beige": "шаргал", "grey": "саарал", "graphite": "хар саарал", "black": "хар", "brown": "бор", "bronze": "хүрэл", "green": "ногоон", "blue": "хөх", "red": "улаан"}
COLOR_WORDS = [("graphite", ["хар саарал", "har saaral", "графит", "grafit", "антрацит", "antratsit"]), ("bronze", ["хүрэл", "hurel", "бронз", "bronz", "алтлаг", "altlag"]),
               ("white", ["цагаан", "tsagaan", "cagaan"]), ("black", ["хар!", "har!", "хараар", "haraar"]), ("grey", ["саарал", "saaral"]), ("beige", ["шаргал", "shargal"]),
               ("brown", ["бор!", "bor!", "хүрэн", "huren"]), ("green", ["ногоон", "nogoon"]), ("blue", ["хөх", "huh!", "hoh!", "цэнхэр", "tsenher"]), ("red", ["улаан", "ulaan"])]
WOOD_RGB = {"brown": "A66E40", "beige": "C79A66", "red": "8C4A2E"}

# түлхүүр: нэр, тавцан, өндөр (None: тааз хүртэл), санал болгох рам, өнгө, тайлбар, танигдах үгс
TYPES = {
    "standard": dict(name="Энгийн, тэнцүү хуваалттай", sill=900, h=1500, mat="pvc", color="white", info="Хаана ч тохирно", words=["энгийн", "engiin", "стандарт", "standart"]),
    "grid": dict(name="Олон нүдтэй металл (лофт)", sill=600, h=None, mat="steel", color="black", info="Нарийн хар рам, тэгш нүднүүд; тоосго, лофттой гоё", words=["нүдтэй", "nudtei", "nudte", "лофт", "loft", "crittall", "тор хэлбэр", "tor helber"]),
    "slim": dict(name="Нарийн рамтай том шил", sill=450, h=None, mat="alu", color="black", info="Рам бараг харагдахгүй, намхан тавцан дээр сууж болно", words=["нарийн рам", "nariin ram", "нимгэн рам", "nimgen ram", "том шил", "tom shil"]),
    "big": dict(name="Нэг том шил, хажуудаа онгойдог", sill=600, h=None, mat="alu", color="graphite", info="Тэгш бус орчин үеийн хуваалт", words=["тэгш бус", "tegsh bus", "онгойдог", "ongoidog", "хажуудаа", "hajuudaa"]),
    "panorama": dict(name="Шалнаас тааз хүртэл (панорам)", sill=0, h=None, mat="alu", color="graphite", info="Зочны өрөөнд; хамгийн их гэрэл", words=["шалнаас", "shalnaas", "панорам", "panoram", "тааз хүртэл", "taaz hurtel", "taaz xurtel", "витраж", "vitraj", "бүтэн шил", "buten shil"]),
    "french": dict(name="Франц, нүдтэй хос хавтас", sill=0, h=2400, mat="steel", color="black", info="Шалнаас эхэлсэн, хаалга шиг хос хавтастай", words=["франц", "frants", "franc", "хос хавтас", "hos havtas"]),
    "transom": dict(name="Дээд салхивчтай", sill=900, h=1500, mat="pvc", color="graphite", info="Дээд хэсгийг нь тусад нь онгойлгож агааржуулна", words=["салхивч", "salhivch", "фрамуг", "framug"]),
    "fins": dict(name="Өндөр, босоо нарийн хуваалттай", sill=300, h=None, mat="alu", color="black", info="Тааз өндөр харагдана", words=["босоо", "bosoo", "өндөр нарийн", "undur nariin", "ondor nariin"]),
    "colonial": dict(name="Сонгодог жижиг нүдтэй", sill=750, h=None, mat="pvc", color="white", info="Цагаан нарийн тор; сонгодог, Скандинав байшинд", words=["сонгодог", "songodog", "классик", "klassik", "жижиг нүд", "jijig nud"]),
    "arch": dict(name="Нуман оройтой", sill=600, h=None, mat="wood", color="brown", info="Сонгодог, дулаан төрх", words=["нуман", "numan", "арк", "arkan", "ark!", "дугуй орой", "dugui oroi"]),
    "ribbon": dict(name="Өндөрт хэвтээ зурвас", sill=1550, h=700, mat="alu", color="graphite", info="Угаалгын өрөө, гал тогоонд: гадаас харагдахгүй", words=["хэвтээ", "hevtee", "зурвас", "zurvas", "өндөрт", "undurt", "ondort"]),
    "mongol": dict(name="Алхан хээтэй", sill=750, h=None, mat="wood", color="brown", info="Дээд хэсэгтээ монгол алхан хээний сараалжтай", words=["монгол", "mongol", "алхан", "alhan", "хээтэй", "heetei", "хээ!", "hee!"]),
}
ROOMS = {   # төрөл: (нэр, хүсэлтийн үгс, өрөөний нэрээр таних үгс)
    "wet": ("угаалгын өрөө", ["угаалг", "ugaalg", "ариун цэвэр", "ариун цэвр", "ariun tsev", "00!"], ("угаал", "ариун цэвр", "шүршүүр", "душ", "жорлон", "ванн")),
    "stairs": ("шат", ["шатны", "shatnii", "шатанд", "shatand"], ("шат",)),
    "service": ("үүд, агуулах", ["үүдний", "uudnii", "агуулах", "aguulah", "коридор", "koridor", "гараж", "garaj"], ("үүд", "коридор", "тамбур", "хадгал", "агуулах", "техник", "хувцас", "гараж", "сервер")),
    "bedroom": ("унтлагын өрөө", ["унтлаг", "untlag", "хүүхдийн", "huuhdiin", "мастер", "master"], ("унтлаг", "хүүхд", "мастер")),
    "living": ("зочны өрөө, заал", ["зочны", "zochn", "зочин", "zochin", "том өрөө", "tom uruu", "tom oroo", "хоолны", "hoolnii", "заал", "zaal"], ("зочн", "хоолны", "гэр бүл", "заал")),
    "kitchen": ("гал тогоо", ["гал тогоо", "гал тогооны", "gal togoo", "gal togo"], ("гал тогоо", "кофе цэг")),
    "work": ("ажлын өрөө", ["ажлын", "ajliin", "хурлын", "hurliin", "захирл", "zahirl", "оффис", "offis", "ofis"], ("ажлын", "хурлын", "захирл", "нээлттэй", "ресепш", "хүлээн авах")),
}
HABITABLE = ("bedroom", "living", "kitchen", "work", "other")
PRESETS = [   # автоматаар сонгох багцууд: (фасадын хэв маяг, ерөнхий, өрөөгөөр)
    ("modern", ("big", "alu"), {"living": "panorama", "stairs": "fins", "wet": "ribbon"}),
    ("brick", ("grid", "steel"), {"living": "french"}),
    ("scandinavian", ("slim", "alu"), {"living": "panorama", "wet": "ribbon"}),
    ("minimal", ("fins", "alu"), {"living": "panorama", "wet": "ribbon"}),
    ("classic", ("colonial", "pvc"), {"living": "arch"}),
    ("mongolian", ("mongol", "wood"), {}),
]
SOFT = {"_podium", "_mannequin", "_waitsofa", "_pouf", "_sofa_set", "_couch", "_armchair", "_bench", "_desk", "_dining", "_round_table", "_nightstand", "_bed", "_tv", "_table", "_banquette", "_boss_set", "_screen"}      # шалнаас эхэлсэн шилний өмнө байж болох тавилга
_local, _cache = threading.local(), {}


# ---------- Сонголт ----------
def _one(v):
    v = v if isinstance(v, dict) else {}
    return {k: v[k] for k, ok in (("type", TYPES), ("mat", MATS), ("color", RGB)) if isinstance(v.get(k), str) and v[k] in ok}


def clean(value):
    """plan["windows"]: зөвхөн таньдаг утгууд. Юу ч үлдэхгүй бол {}."""
    v = value if isinstance(value, dict) else {}
    out = {"all": _one(v.get("all"))} if _one(v.get("all")) else {}
    rooms = v.get("rooms") if isinstance(v.get("rooms"), dict) else {}
    rooms = {k: _one(rooms[k]) for k in ROOMS if _one(rooms.get(k))}
    return dict(out, rooms=rooms) if rooms else out


def room_kind(name):
    n = str(name).lower()
    if "зочн" in n or "заал" in n:              # "Зочны өрөө, гал тогоо"
        return "living"
    return next((k for k, (_, _, words) in ROOMS.items() if any(w in n for w in words)), "other")


def _room(plan, li, o):
    mid = o["pos"] + o["width"] / 2
    return next((r for r in plan["levels"][li]["rooms"] for s, a, b in P._outer_sides(r, plan["w"], plan["d"]) if s == o["side"] and a <= mid <= b), None)


def _key(li, o):
    return li, o["side"], round(o["pos"], 2)


def blocked(plan):
    """Ард нь тавцан, угаалтуур, шүүгээ зэрэг тавилга байрласан цонхнууд: {(давхар, тал, байр)}. Тавилгын байрлал цонхны төрлөөс хамаарахгүй."""
    key = json.dumps({k: v for k, v in plan.items() if k not in ("windows", "facade", "products", "paints", "tones", "accent")}, sort_keys=True, ensure_ascii=False, default=str)
    if key in _cache:
        return _cache[key]
    import jarvis_acadpro as PR
    import jarvis_form as FM
    import jarvis_light as LT
    out, _local.busy = set(), True
    try:
        T, (W, D) = PR.wall_t(plan)[0], (plan["w"] * 1000, plan["d"] * 1000)
        types, grid = PR.opening_types(plan), PR.shared_axes(plan)
        for li, lv in enumerate(plan["levels"]):
            B, _ = PR.floor_ops(plan, li, 100, types, grid=grid, furniture_fn=LT.furniture_fn(plan), tables=False)
            for o in lv["openings"]:
                if o["type"] == "window":
                    a, b, t = o["pos"] * 1000 + 20, (o["pos"] + o["width"]) * 1000 - 20, T + 200
                    k = FM.wall_at(plan, o["side"], o["pos"] + o["width"] / 2) * 1000
                    z = {"front": (a, k, b, k + t), "back": (a, D - k - t, b, D - k), "left": (k, a, k + t, b), "right": (W - k - t, a, W - k, b)}[o["side"]]
                    if any(q[0] not in SOFT and PR._overlap(q[1], z) for q in B.items):
                        out.add(_key(li, o))
    finally:
        _local.busy = False
    if len(_cache) > 40:
        _cache.clear()
    _cache[key] = out
    return out


def at(plan, li, o):
    """Нэг цонхны загвар: {"key", "name", "sill", "top", "mat", "color", "hex", "frame", "geom"}. Загвар сонгоогүй зурагт None."""
    if o["type"] != "window" or getattr(_local, "busy", False):
        return None
    win = clean(plan.get("windows"))
    if not win:
        return None
    r = _room(plan, li, o)
    kind = room_kind(r["name"]) if r else "other"
    base, own = win.get("all", {}), win.get("rooms", {}).get(kind, {})
    key = own.get("type") or base.get("type") or "standard"
    if key == "ribbon" and kind in HABITABLE and (kind != "kitchen" or "type" not in own):
        key = "standard"                        # амьдрах өрөөнд гэрэл нь хүрэлцэхгүй
    v = TYPES[key]
    mat = own.get("mat") or base.get("mat") or v["mat"]
    color = own.get("color") or base.get("color") or (v["color"] if mat == v["mat"] else MATS[mat][5])
    limit = P_ceiling(plan) - 50
    if plan.get("roof") == "mansard" and li and li == len(plan["levels"]) - 1:
        limit = min(limit, 2400)                # мансардын цонх люкарнд багтана (jarvis_form.dormers)
    sill = v["sill"]
    if sill < SILL and (kind in ("wet", "stairs", "service", "kitchen") or _key(li, o) in blocked(plan)):
        sill = SILL
    top = min(limit, sill + v["h"] if v["h"] else limit, 2700 if sill else limit)
    if key == "arch":
        top = min(top, limit - CASING)          # нуман хүрээлэл тааз, дээврийн цухуйлтанд хүрэхгүй
    if top - sill < 400:
        sill = max(SILL, top - 700)
    if o.get("sill") is not None:               # захиалагчийн хэмжсэн цонх (jarvis_myroom): яг тэр хэмжээгээр
        sill = int(round(o["sill"] * 1000))
        top = int(round(min(limit, sill + o.get("height", 1.5) * 1000)))
    w = o["width"] * 1000
    return {"key": key, "name": v["name"], "kind": kind, "sill": sill, "top": top, "mat": mat, "color": color, "hex": hex_of(mat, color), "frame": MATS[mat][1],
            "geom": geom(key, w, top - sill, mat, rail=SILL if li and sill < 300 else 0)}


CASING = 70                                     # нуман цонхны ханын хүрээлэл, мм


def P_ceiling(plan):
    return int(round(plan["storey"] * 1000 - 300))


def z(plan, li, o):
    """(тавцан, дээд ирмэг) мм, шалнаас."""
    s = at(plan, li, o)
    return (s["sill"], s["top"]) if s else (SILL, min(SILL + LEGACY_H, P_ceiling(plan) - 50))


def hex_of(mat, color):
    return WOOD_RGB.get(color, RGB[color]) if mat == "wood" else RGB[color]


def rim_name(s):
    return f"{COLOR_MN[s['color']]} {MATS[s['mat']][0]} рам"


# ---------- Хэлбэр ----------
def geom(key, w, h, mat="alu", rail=0):
    """Цонхны зүүн доод булангаас: {"line": гадна контур, "bars": [(u0, z0, u1, z1)] рам, хуваалт, "ring": нумын рамны дөрвөн өнцөгтүүд,
    "glass": шилний контур, "cuts": нүхний босоо зүсмэлүүд [(u0, u1, дээд z)], "case": нуман цонхны ханын хүрээлэл,
    "fill": зүсмэл, нуман хоёрын хоорондох ханын хэсэг}. rail: дээд давхрын хамгаалалтын хөндлөвчийн өндөр."""
    _, f, m, g, _, _ = MATS[mat]
    x0, x1, y0, y1 = f, w - f, f, h - f
    bars, ring = [], []
    rise = min(w / 2, h * 0.4, 600) if key == "arch" else 0
    spring = h - rise

    def vert(u, t, a=y0, b=y1):
        bars.append((u - t / 2, a, u + t / 2, b))

    def horz(v, t, a=x0, b=x1):
        bars.append((a, v - t / 2, b, v + t / 2))

    def split(a, b, step, t, p=y0, q=y1):
        n = max(1, round((b - a) / step))
        for k in range(1, n):
            vert(a + (b - a) * k / n, t, p, q)
        return n

    def rows(a, b, step, t, p=x0, q=x1):
        n = max(1, round((b - a) / step))
        for k in range(1, n):
            horz(a + (b - a) * k / n, t, p, q)

    def leaves():
        return 1 if w < 1100 else 2 if w < 2100 else 3 if w < 3200 else 4
    if key == "standard":
        split(x0, x1, (x1 - x0) / leaves(), m)
    elif key == "grid":
        n = max(1, round(w / 1100))
        split(x0, x1, (x1 - x0) / n, m)
        for k in range(n):
            a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
            split(a, b, 480, g)
        rows(y0, y1, 450, g)
    elif key == "slim":
        split(x0, x1, 1700, g + 5)
    elif key == "big":
        if w >= 1000:
            u = x0 + min(750, (x1 - x0) * 0.32)
            vert(u, m)
            horz(y0 + (y1 - y0) * 0.3, m, x0, u - m / 2)
            if x1 - u > 2600:
                vert((u + x1) / 2, m)
        else:
            horz(y0 + (y1 - y0) * 0.3, m)
    elif key == "panorama":
        split(x0, x1, 900, m)
    elif key == "french":
        n = 2 * max(1, round(w / 1500))
        split(x0, x1, (x1 - x0) / n, m + 15)
        rows(y0, y1, 480, g)
        if (x1 - x0) / n > 650:
            for k in range(n):
                vert(x0 + (x1 - x0) * (k + 0.5) / n, g)
    elif key == "transom":
        v = y0 + (y1 - y0) * 0.72
        horz(v, m)
        split(x0, x1, (x1 - x0) / leaves(), m, y0, v - m / 2)
    elif key == "fins":
        split(x0, x1, 430, g + 8)
    elif key == "colonial":
        n = leaves()
        split(x0, x1, (x1 - x0) / n, m)
        for k in range(n):
            split(x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n, 330, g)
        rows(y0, y1, 380, g)
    elif key == "ribbon":
        split(x0, x1, 1300, m)
    elif key == "mongol":
        band = min(420, (y1 - y0) * 0.27)
        v = y1 - band
        horz(v, m)
        split(x0, x1, (x1 - x0) / leaves(), m, y0, v - m / 2)
        lo, n = v + m / 2, max(1, round((x1 - x0) / (band * 1.05)))
        p, q, t = (x1 - x0) / n, (y1 - lo) / 5, g * 0.9
        for k in range(n):                      # алхан хээ: доод ирмэгээс эхэлж дотогшоо эргэнэ
            a = x0 + p * k
            pt = lambda i, j: (a + p * (0.1 + 0.16 * i), lo + q * j)
            pts = [pt(0, 0), pt(0, 4.1), pt(5, 4.1), pt(5, 1), pt(2, 1), pt(2, 2.6), pt(3.5, 2.6)]
            for (u, s), (e, r) in zip(pts, pts[1:]):
                bars.append((min(u, e) - t / 2, min(s, r) - (t / 2 if s == r else 0), max(u, e) + t / 2, max(s, r) + (t / 2 if s == r else 0)))
    if rail and h > rail + 300 and key in ("panorama", "slim", "fins"):
        horz(rail, m)
    if key != "arch":
        bars[:0] = [(0, 0, f, h), (w - f, 0, w, h), (f, 0, w - f, f), (f, h - f, w - f, h)]
        return {"line": [(0, 0), (w, 0), (w, h), (0, h)], "bars": bars, "ring": ring, "glass": [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], "cuts": [(0, w, h)], "case": [], "fill": []}
    # Нуман орой: тойргийн хэсэг, өндөр нь rise
    R = (w * w / 4 + rise * rise) / (2 * rise)
    cz = h - R
    n = 20
    a0 = math.asin(min(1.0, w / 2 / R))
    if rise > w / 2 - 1:
        a0 = math.pi / 2
    arc = lambda r: [(w / 2 + r * math.sin(-a0 + 2 * a0 * k / n), cz + r * math.cos(-a0 + 2 * a0 * k / n)) for k in range(n + 1)]
    outer = [(min(max(u, 0), w), v) for u, v in arc(R)]
    inner = [(min(max(u, f), w - f), v) for u, v in arc(R - f)]
    ring = [(outer[k], outer[k + 1], inner[k + 1], inner[k]) for k in range(n)]
    dome = lambda u: cz + math.sqrt(max(0.0, (R - f) ** 2 - (u - w / 2) ** 2))
    bars += [(0, 0, f, spring), (w - f, 0, w, spring), (f, 0, w - f, f)]
    horz(spring, m)
    k = 1 if w < 900 else 2 if w < 1900 else 3
    for i in range(1, k):
        u = x0 + (x1 - x0) * i / k
        vert(u, m, y0, spring - m / 2)
    for i in range(1, max(2, k + (k % 2))):        # нуман хэсгийн босоо хуваалт
        u = x0 + (x1 - x0) * i / max(2, k + (k % 2))
        vert(u, g, spring + m / 2, dome(u) + 4)
    cuts, c = 24, CASING
    big = [(-c, spring)] + arc(R + c)[1:-1] + [(w + c, spring)]
    case = [(outer[k], outer[k + 1], big[k + 1], big[k]) for k in range(n)] + [((-c, 0), (0, 0), (0, spring), (-c, spring)), ((w, 0), (w + c, 0), (w + c, spring), (w, spring))]
    out = lambda u: cz + math.sqrt(max(0.0, R * R - (u - w / 2) ** 2))
    steps = [(w * i / cuts, w * (i + 1) / cuts, *(min(h, max(spring, out(w * j / cuts))) for j in (i, i + 1))) for i in range(cuts)]
    return {"line": [(0, 0), (w, 0)] + outer[::-1], "bars": bars, "ring": ring, "glass": [(x0, y0), (x1, y0)] + inner[::-1],
            "cuts": [(a, b, max(s, t)) for a, b, s, t in steps], "case": case, "fill": [((a, s), (b, t), (b, max(s, t)), (a, max(s, t))) for a, b, s, t in steps]}


def mirror(g, w):
    """Нөгөө талаас нь харсан хэлбэр."""
    pt = lambda p: (w - p[0], p[1])
    return {"line": [pt(p) for p in g["line"]], "bars": [(w - c, b, w - a, d) for a, b, c, d in g["bars"]], "ring": [tuple(pt(p) for p in q) for q in g["ring"]],
            "glass": [pt(p) for p in g["glass"]], "cuts": [(w - b, w - a, t) for a, b, t in reversed(g["cuts"])],
            "case": [tuple(pt(p) for p in q) for q in g["case"]], "fill": [tuple(pt(p) for p in q) for q in reversed(g["fill"])]}


def hole(s, z0=0.0, z1=1e9):
    """Ханын z0-z1 (шалнаас, мм) хэсэгт ногдох нүхний талбай, мм²."""
    tops = [(a, b, t) for a, b, t in s["geom"]["cuts"]]
    if s["geom"]["fill"]:
        tops = [(min(q[0][0], q[1][0]), max(q[0][0], q[1][0]), (q[0][1] + q[1][1]) / 2) for q in s["geom"]["fill"]]
    return sum((b - a) * max(0.0, min(z1, s["sill"] + t) - max(z0, s["sill"])) for a, b, t in tops)


def scene(s, flip=False):
    """Рендерт өгөх хэлбэр, метрээр: нүхний доод булангаас."""
    g = mirror(s["geom"], s["geom"]["line"][1][0]) if flip else s["geom"]
    m = lambda v: round(v / 1000.0, 4)
    return {"bars": [[m(v) for v in b] for b in g["bars"]], **{k: [[[m(u), m(v)] for u, v in q] for q in g[k]] for k in ("ring", "case", "fill")}, "glass": [[m(u), m(v)] for u, v in g["glass"]],
            "cuts": [[m(v) for v in c] for c in g["cuts"]], "hex": s["hex"], "wood": s["mat"] == "wood", "mat": s["mat"], "sill": m(s["sill"])}


# ---------- Планд өгөх ----------
def auto(plan, skip=None):
    """Фасадын хэв маягт тохирсон багц. skip: одоогийнхоос өөр багц (өөр болгож үзэхэд)."""
    import jarvis_facade as F
    style, mats, _ = F.look(plan)
    names = [q[0] for q in PRESETS]
    i = names.index(style) if style in names else 0
    if skip:
        now = clean(plan.get("windows")).get("all", {}).get("type")
        i = next((k for k, q in enumerate(PRESETS) if q[1][0] == now), i - 1) + 1
    _, (key, mat), rooms = PRESETS[i % len(PRESETS)]
    color = mats["frame"].partition(":")[2]
    if skip or mat == "wood" and color not in WOOD_RGB or color not in RGB:
        color = TYPES[key]["color"]
    return {"all": {"type": key, "mat": mat, "color": color}, "rooms": {k: {"type": t} for k, t in rooms.items()}}


INDOOR = {   # дотор хэв маяг → PRESETS-ийн багц: гадна талыг нь зурдаггүй оффис, бар, кафе, кондод
    "scandinavian": "scandinavian", "japandi": "scandinavian", "green_office": "scandinavian", "warm_minimal": "minimal", "trend_2026": "minimal", "japanese": "minimal", "hanok": "minimal",
    "modern_classic": "classic", "earthy_cafe": "classic", "speakeasy": "classic", "soft_loft": "brick", "neo_bar": "brick", "concrete": "brick", "concrete_bar": "brick", "mongolian": "mongolian", "olive_salon": "scandinavian", "blush_beauty": "minimal", "clay_spa": "scandinavian"}


def indoor(plan):
    """Дотор хэв маягт тохирсон багц. Бараан интерьерт рам нь хар."""
    from jarvis_styles import EVENING
    name = INDOOR.get(plan.get("style"), "modern")
    _, (key, mat), rooms = next(q for q in PRESETS if q[0] == name)
    color = "black" if plan.get("style") in EVENING and mat != "wood" else TYPES[key]["color"]
    if plan.get("purpose") in ("boutique", "petshop", "cosmetics", "salon", "beauty"):       # гудамжны витрин: шалнаас эхэлсэн том шил
        return {"all": {"type": "panorama", "mat": "alu", "color": color if color in ("black", "graphite") else "graphite"}, "rooms": {"wet": {"type": "ribbon"}}}
    return {"all": {"type": key, "mat": mat, "color": color}, "rooms": {k: {"type": t} for k, t in rooms.items()}}


def apply(plan, want):
    """Хүссэн загварыг оруулсан шинэ план."""
    import jarvis_facade as F
    p = dict(plan)
    if want.get("auto"):
        p["windows"] = auto(plan, skip=bool(clean(plan.get("windows"))))
    else:
        win = clean(plan.get("windows"))
        spec = {k: want[k] for k in ("type", "mat", "color") if want.get(k)}
        if want["rooms"]:
            rooms = dict(win.get("rooms", {}))
            for r in want["rooms"]:
                old = dict(rooms.get(r, {}))
                now = old.get("type") or win.get("all", {}).get("type")
                rooms[r] = _merge(old, spec, now)
            win["rooms"] = rooms
        else:
            old = win.get("all", {})
            win["all"] = _merge(old, spec, old.get("type"))
            if "type" in spec:                  # бүх цонхонд гэвэл өрөөгөөр тусад нь сонгосныг хасна
                win.pop("rooms", None)
            else:
                win["rooms"] = {k: {a: b for a, b in v.items() if a not in spec} for k, v in win.get("rooms", {}).items()}
        p["windows"] = clean(win)
    c = p["windows"].get("all", {}).get("color")
    if c and p.get("facade") and not want.get("rooms") and F.valid("metal:" + c):      # саравч, ус зайлуулах нь цонхны рамтай нэг өнгөтэй
        p["facade"] = F.clean(dict(p["facade"], frame="metal:" + c))
    return p


def _merge(old, spec, now):
    out = dict(old, **spec)
    if "type" not in spec and spec.get("mat") == "steel" and now in (None, "standard"):
        out["type"] = "grid"                    # "хар металл рамтай": нарийн металл рамыг олон нүдээр нь танина
    if "type" in spec and "mat" not in spec:    # шинэ загвар өөрийн рамтай ирнэ, өнгө хэлсэн бол өнгө нь үлдэнэ
        out["mat"] = TYPES[spec["type"]]["mat"]
        if "color" not in spec:
            out["color"] = TYPES[spec["type"]]["color"]
    elif "mat" in spec and "color" not in spec:
        out["color"] = MATS[spec["mat"]][5]
    return out


def used(plan):
    """[(давхар, нүх, загвар)] бүх цонх."""
    return [(li, o, s) for li, lv in enumerate(plan["levels"]) for o in lv["openings"] for s in [at(plan, li, o)] if s]


def report(plan):
    """Ямар өрөөнд ямар цонх орсныг мөр мөрөөр."""
    rows = {}
    for li, o, s in used(plan):
        r = _room(plan, li, o)
        rows.setdefault((s["name"], rim_name(s)), []).append(r["name"].lower() if r else "")
    out = []
    for (name, rim), rooms in rows.items():
        names = list(dict.fromkeys(filter(None, rooms)))
        out.append(f"{name}, {rim}: {len(rooms)} ш ({', '.join(names[:5])}{' ...' if len(names) > 5 else ''})")
    return out


def notes(plan):
    """Анхаарах зүйл: зөвхөн энэ зурагт хамаатай нь."""
    got, out = used(plan), []
    low = [(li, o, s) for li, o, s in got if s["sill"] < 300]
    if low:
        out.append("Шалнаас эхэлсэн шил аюулгүйн (хатаасан эсвэл давхарласан) шил байна. Монголын өвөлд 3 давхар шил, доор нь халаалт хэрэгтэй, дулааны тооцоог инженер хийнэ.")
    if any(li for li, _, _ in low):
        out.append("Дээд давхрын намхан цонхонд 900 мм-ийн өндөрт хөндлөвч тавьсан: хамгаалалтын хашлагыг архитектороор батлуулна.")
    want = clean(plan.get("windows"))
    kinds = {k: v.get("type") or want.get("all", {}).get("type") for k, v in want.get("rooms", {}).items()}
    up = {s["kind"] for li, o, s in got if s["sill"] == SILL and TYPES[s["key"]]["sill"] < SILL and s["kind"] in kinds}
    if up:
        out.append("Тавцан, угаалтуур, өндөр тавилгын ард болон нойтон өрөөнд цонх 900 мм-ээс эхэлсэн: " + ", ".join(ROOMS[k][0] for k in ROOMS if k in up) + ".")
    return out


# ---------- Хүсэлт ----------
WINDOW = r"(?<!\w)(?:цонх|tsonh|tsonx|conh|tsonkh|tzonh)\w*"
NOT = ["хөшиг", "hushig", "hoshig", "жалюз", "jalyuz", "рендер", "render", "тэгшил", "тэгшл", "tegshl", "tegshil", "эгнүүл", "egnuul", "excel", "word!", "chrome", "blender", "browser", "програм", "program",
       "pinterest", "нээгээд", "neegeed", "хаагаад", "haagaad"]
SHOW = ["загвар", "zagvar", "дизайн", "dizain", "design", "төрөл", "turul", "torol", "төрлүүд", "turluud", "torluud", "сонголт", "songolt", "сан!", "san!", "санг", "sang!", "жагсаалт", "jagsaalt", "ямар", "yamar"]
ASK = ["харуул", "haruul", "үзүүл", "uzuul", "оруул", "oruul", "нэм", "nem", "гарга", "garga", "ямар", "yamar", "юу байна", "yu bn", "yu baina", "байна уу", "bn uu", "baina uu", "жагсаа", "jagsaa"]
SET = ["болго", "bolgo", "соль", "soli", "сольё", "сонго", "songo", "тавь", "tavi", "tavij", "оруул", "oruul", "хий", "hii", "нэм", "nem", "өөрчил", "uurchil", "oorchil", "авъя", "avya", "авья"]
AUTO = ["өөр!", "uur!", "oor!", "янз бүр", "yanz bur", "yanz buriin", "гоё", "goyo", "goy!", "өөрөө", "uuruu", "ooroo", "санал", "sanal", "тохирсон", "tohirson"]


def _spec(t, has):
    """Текст дэх загвар, рам, өнгө."""
    out = {}
    m = re.search(r"(?<![\d.,])(\d{1,2})\s*-?\s*(?:р|r)\s+(?:загвар\w*\s+|zagvar\w*\s+)?" + WINDOW, t) or re.search(WINDOW + r"\s+(\d{1,2})\s*-?\s*(?:р|r|ыг|ийг|iig|yg)(?!\w)", t)
    if m and 1 <= int(m.group(1)) <= len(TYPES):
        out["type"] = list(TYPES)[int(m.group(1)) - 1]
    else:
        hit = [k for k, v in TYPES.items() if has(v["words"])]
        if "colonial" in hit and "grid" in hit:             # "жижиг нүдтэй"
            hit.remove("grid")
        if hit:
            out["type"] = hit[0]
    mat = next((k for k in ("alu", "steel", "pvc", "wood") if has(MATS[k][4])), None)
    if mat:
        out["mat"] = mat
    t2 = re.sub(r"(?:хөнгөн|h[uo]ng[uo]n)\s+(?:цагаан|tsagaan|cagaan)", " ", t)
    for key, words in COLOR_WORDS:
        if has(words) and any(re.search(r"(?<!\w)" + re.escape(w.rstrip("!")), t2) for w in words):
            out["color"] = key
            break
    return out


def request(c, has, shown=False):
    """Зурсан зургийн цонхны хүсэлт: {"do": "show"} | {"do": "set", "type", "mat", "color", "rooms", "auto"} | None. c: жижиг үсгээр."""
    if re.search(r"\d\s*(?:м|m)?\s*[*xх×]\s*\d", c) or not re.search(WINDOW, c) or has(NOT) or re.search(r"(?<!\w)(?:зур|zur)(?!аг|ag|г|g)\w*", c):
        return None
    want = _spec(c, has)
    rooms = [k for k, (_, words, _) in ROOMS.items() if has(words)]
    numbered = re.search(r"\d", c) and "type" in want
    if want and has(SET) and (len(want) > 0 and (not numbered or shown or has(["загвар", "zagvar", "сонго", "songo", "болго", "bolgo", "тавь", "tavi"]))):
        return dict(want, do="set", rooms=rooms)
    if has(SHOW) and has(ASK) or has(["цонхны сан", "tsonhnii san"]):
        return {"do": "show"}
    if has(AUTO) and has(SET) and not has(["шинэ цонх", "shine tsonh"]):
        return {"do": "set", "auto": True, "rooms": []}
    return None


def named(text, has):
    """Шинэ зургийн хүсэлтэд нэрлэсэн цонх: "12x10 байшин зур, хар металл рамтай цонхтой". Цонхны тухай хэсгийг л уншина.
    has(текст, үгс). [хүсэлт, ...]"""
    out = []
    for part in re.split(r"[,.;\n]", text.lower()):
        hit = re.search(WINDOW, part)
        if not hit:
            continue
        ctx = part[:hit.end()]
        ctx = re.split(r"(?<!\w)(?:зур|zur|гарга|garga|хий|hii)(?!аг|ag|г|g)\w*|(?<!\w)(?:байшин|baishin|кондо|condo|хаус|house|оффис|offis|ресторан|restoran|кофе\s*шоп|kofe\s*shop)\w*", ctx)[-1]
        spec = _spec(ctx, lambda ws: has(ctx, ws))
        if not spec and not re.search(r"(?:той|toi|тай|tai)$", hit.group(0)):      # "цонхыг нь хар металл рамтай болго"
            ctx = part[hit.start():]
            spec = _spec(ctx, lambda ws: has(ctx, ws))
        if spec:
            out.append(dict(spec, do="set", rooms=[k for k, (_, words, _) in ROOMS.items() if has(ctx, words)]))
    return sorted(out, key=lambda q: bool(q["rooms"]))      # ерөнхий нь түрүүлж, өрөөгөөр хэлсэн нь дараа нь


def listing(plan=None):
    now = {s["key"] for _, _, s in used(plan)} if plan and clean(plan.get("windows")) else set()
    out = []
    for i, (k, v) in enumerate(TYPES.items(), 1):
        size = "шалнаас" if not v["sill"] else f"{v['sill']} мм-ээс"
        out.append(f"{i}. {v['name']} ({size} {'тааз хүртэл' if v['h'] is None else str(v['sill'] + v['h']) + ' мм хүртэл'}), {COLOR_MN[v['color']]} {MATS[v['mat']][0]} рам. {v['info']}." + (" Энэ зурагт байгаа." if k in now else ""))
    return "\n".join(out)


HELP = ("Сонгох: \"2-r tsonhiig songo\", \"zochnii oroonii tsonhiig shalnaas taaz hurtel bolgo\", \"tsonhnii ramiig har metall bolgo\". "
        "Рам: металл, хөнгөн цагаан, хуванцар, модон. Өнгө: " + ", ".join(COLOR_MN.values()) + ". Шинэ зурагт: \"12x10 baishin zur, har metall ramtai tsonhtoi\".")


# ---------- Зураг ----------
def picture(path, width=2000):
    """Сангийн зураг: загвар бүр нэг масштабтай, хүнтэй харьцуулсан."""
    from PIL import Image, ImageDraw, ImageFont

    def font(size, bold=False):
        for f in ("arialbd.ttf" if bold else "arial.ttf", "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(f, size)
            except OSError:
                continue
        return ImageFont.load_default()
    cols, S2 = 4, 2
    cw, ch = width // cols, 460
    rows = math.ceil(len(TYPES) / cols)
    im = Image.new("RGB", (width * S2, (110 + rows * ch + 20) * S2), "#f7f5f1")
    d = ImageDraw.Draw(im)
    q = lambda *v: tuple(int(round(a * S2)) for a in v)
    d.text(q(30, 34), "Цонхны загварууд", font=font(40 * S2, True), fill="#222222")
    k, ceil = 316 / 2700.0, 2700
    for i, (key, v) in enumerate(TYPES.items()):
        x, y = (i % cols) * cw, 110 + (i // cols) * ch
        d.rounded_rectangle(q(x + 10, y + 8, x + cw - 10, y + ch - 8), 14 * S2, fill="#ffffff", outline="#ddd8ce", width=S2)
        w = 2200 if key not in ("arch",) else 1700
        top = min(ceil - 50, v["sill"] + v["h"] if v["h"] else ceil - 50)
        g = geom(key, w, top - v["sill"], v["mat"])
        floor = y + 30 + ceil * k
        X, Z = (lambda u, x=x, w=w: x + cw / 2 + 25 + (u - w / 2) * k), (lambda s, b=floor, s0=v["sill"]: b - (s + s0) * k)
        d.rectangle(q(x + 26, y + 30, x + cw - 26, floor), fill="#ebe6dc")
        d.rectangle(q(x + 26, floor, x + cw - 26, floor + 6), fill="#b99b78")
        d.polygon([q(X(u), Z(s)) for u, s in g["line"]], fill="#b9d3df")
        c = "#" + hex_of(v["mat"], v["color"])
        edge = "#8d8a83" if v["color"] == "white" else c
        for poly in g["ring"]:
            d.polygon([q(X(u), Z(s)) for u, s in poly], fill=c)
        for a, b, e, t in g["bars"]:
            d.rectangle(q(X(a), Z(t), X(e), Z(b)), fill=c)
        d.line([q(X(u), Z(s)) for u, s in g["line"] + g["line"][:1]], fill=edge, width=S2)
        px, m = x + 62, 1700 * k                        # хүний дүрс 1.7 м
        d.ellipse(q(px - 8, floor - m, px + 8, floor - m + 18), fill="#9a9488")
        d.rounded_rectangle(q(px - 13, floor - m + 21, px + 13, floor - m * 0.45), 8 * S2, fill="#9a9488")
        d.rectangle(q(px - 10, floor - m * 0.5, px - 2, floor), fill="#9a9488"), d.rectangle(q(px + 2, floor - m * 0.5, px + 10, floor), fill="#9a9488")
        d.ellipse(q(x + 22, y + 24, x + 64, y + 66), fill="#222222")
        d.text(q(x + 43, y + 45), str(i + 1), font=font(22 * S2, True), fill="#ffffff", anchor="mm")
        yy = floor + 20
        for text, f, col in ((v["name"], font(21 * S2, True), "#222222"), (f"{COLOR_MN[v['color']].capitalize()} {MATS[v['mat']][0]} рам. {v['info']}", font(17 * S2), "#666055")):
            line = ""
            for word in text.split() + [None]:
                if word is None or d.textlength((line + " " + word).strip(), font=f) > (cw - 56) * S2:
                    d.text(q(x + 28, yy), line, font=f, fill=col)
                    yy += f.size / S2 * 1.3
                    line = word or ""
                else:
                    line = (line + " " + word).strip()
            yy += 3
    im.save(path)
    return path


def contour(g):
    """Нуман хүрээлэлийн гадна ирмэг."""
    arc = [q[3] for q in g["case"][:-2]] + [g["case"][-3][2]]
    if arc[0][0] > arc[-1][0]:
        arc.reverse()
    return [(arc[0][0], 0)] + arc + [(arc[-1][0], 0)]


def draw(put, line, g, x, y):
    """Хэлбэрийг (x, y) доод булангаас: put(цэгүүд), line(a, b)."""
    put([(x + u, y + v) for u, v in g["line"]])
    if g["ring"]:
        put([(x + u, y + v) for u, v in g["glass"]])
        put([(x + u, y + v) for u, v in contour(g)])
    for a, b, c, d in g["bars"]:
        put([(x + a, y + b), (x + c, y + b), (x + c, y + d), (x + a, y + d)])


def sheets(plan, x0):
    """Цонхны төрлийн хуудас: төрөл бүрийн дүрс, хэмжээ, рам, тоо. [(гарчиг, Builder, төв, масштаб)]"""
    import jarvis_acadpro as PR
    rows, types = {}, PR.opening_types(plan)
    for li, o, s in used(plan):
        rows.setdefault(PR.type_key(plan, li, o), [s, 0])[1] += 1
    if not rows:
        return []
    items = sorted(rows.items(), key=lambda t: int(types[t[0]].split("-")[1]))
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    out, sc = [], 50
    page, x, y = None, 0.0, 0.0
    tall = max(s["sill"] + s["geom"]["line"][2][1] if not s["geom"]["ring"] else s["top"] for _, (s, _) in items)
    step = tall + 48 * sc
    for key, (s, n) in items:
        w, h = key[1], s["top"] - s["sill"]
        room = max(w + 22 * sc, 62 * sc)
        if page is None or x + room > (vw - 4) * sc:
            if page is None or y - step - 8 * sc < 0:
                page = PR.Builder(sc)
                out.append([page, x0 + len(out) * (vw * sc + 15000)])
                y = (vh - 16) * sc
                page.text("A-ANNO-TEXT", "Цонхны төрөл, гаднаас нь харснаар", (out[-1][1] + vw * sc / 2, y + 9 * sc), 4.0)
            else:
                y -= step
            x = 6 * sc
        B, ox = page, out[-1][1]
        a, floor = ox + x + 14 * sc, y - tall
        B.line("A-ANNO-SYMB", (a - 6 * sc, floor), (a + max(w, 40 * sc) + 3 * sc, floor))
        draw(lambda pts: B.pl("A-GLAZ", pts), None, s["geom"], a, floor + s["sill"])
        B.dim((a, floor + s["sill"]), (a + w, floor + s["sill"]), (a + w / 2, floor - 6 * sc))
        zs = [0, s["sill"], s["top"]] if s["sill"] else [0, s["top"]]
        for p, q in zip(zs, zs[1:]):
            B.dim((a, floor + p), (a, floor + q), (a - 8 * sc, floor + (p + q) / 2))
        for k, (text, size) in enumerate(((f"{types[key]}  {w}x{h}, {n} ш", 3.0), (s["name"], 2.2), (rim_name(s).capitalize() + f", {s['frame']} мм", 2.2), (f"Шил, рам нийт {hole(s) / 1e6:.2f} м²", 2.2))):
            B.text("A-ANNO-TEXT", text, (a - 6 * sc, floor - (13 + 5 * k) * sc), size, "l")
        x += room
    many = len(out) > 1
    for i, (B, ox) in enumerate(out):
        B.text("A-ANNO-TEXT", "Хэмжээг газар дээр нь хэмжиж, рамны профиль, шилний давхарга, онгойх чиглэлийг үйлдвэрлэгчтэй тохирно.", (ox + 6 * sc, 5 * sc), 2.2, "l")
        out[i] = (f"Цонхны төрөл {i + 1}" if many else "Цонхны төрөл", B, (ox + vw * sc / 2, vh * sc / 2), sc)
    return out
