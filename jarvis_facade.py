"""JARVIS: байшингийн гадна тал. 4 талын фасад, өнгөт фасад, дээврийн план, гадна өнгөлгөөний материалын тоо хэмжээ.

Фасад нь планаас бодогдоно: цонх, хаалга, гараж, давхрын өндөр, дээврийн хэлбэр планыхтай яг ижил. Ижил бүсчлэл, өнгийг
3D рендер (blender/jarvis_archviz.py) scene3d()-ээр авна. Бүх хэмжээ мм, ±0.000 нь 1-р давхрын шал.

plan["facade"] = {"style": "modern", "wall": "plaster:white", "roof": "metal:graphite", ...}  (дутууг хэв маягаас нь нөхнө)
"""
import math
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_form as FM
import jarvis_window as WN

BASE = 300.0                 # суурийн өндөр (газраас шал хүртэл)
SILL, OVER, ROOF_T = 900.0, 500.0, 180.0      # цонхны тавцан, дээврийн цухуйлт, дээврийн зузаан
PARAPET = 750.0
CANOPY_UP, CANOPY_T, CANOPY_OUT, STEP_OUT = 250.0, 120.0, 1500.0, 1400.0
GARAGE_H = 2200.0
HOMES = ("house", "apartment")
SCALES = (100, 150, 200, 300, 500)

LAYERS = {
    "F-WALL": (255, 9, "Continuous", "Фасад: үндсэн хана"), "F-ACNT": (33, 9, "Continuous", "Фасад: онцлох өнгөлгөө"),
    "F-PLNT": (251, 9, "Continuous", "Фасад: цоколь"), "F-ROOF": (250, 9, "Continuous", "Фасад: дээвэр"),
    "F-FRAM": (250, 9, "Continuous", "Фасад: хүрээ, металл хийц"), "F-DOOR": (35, 9, "Continuous", "Фасад: хаалга"),
    "F-TRIM": (255, 9, "Continuous", "Фасад: чимэглэлийн тууз, хүрээлэл"), "F-GLAS": (151, 9, "Continuous", "Фасад: шил"),
    "F-TREE": (93, 9, "Continuous", "Фасад: ногоон байгууламж"),
    "F-PATT": (8, 9, "Continuous", "Фасад: материалын зураас"), "F-OPNG": (7, 25, "Continuous", "Фасад: цонх, хаалга, хийц"),
    "F-OUTL": (7, 50, "Continuous", "Фасад: контур"), "F-GRND": (7, 70, "Continuous", "Фасад: газрын түвшин"),
    "F-IDEN": (7, 25, "Continuous", "Фасад: материалын дугаар"),
}
RIMS = ("F-WIN1", "F-WIN2", "F-WIN3", "F-WIN4")      # загвар сонгосон цонхны рамын өнгө бүр
LAYERS.update({_n: (250, 9, "Continuous", f"Фасад: цонхны рам {_k}") for _k, _n in enumerate(RIMS, 1)})
ROLES = ("wall", "accent", "plinth", "roof", "frame", "door", "trim")
ROLE_LAYER = {"wall": "F-WALL", "accent": "F-ACNT", "plinth": "F-PLNT", "roof": "F-ROOF", "frame": "F-FRAM", "door": "F-DOOR",
              "trim": "F-TRIM", "glass": "F-GLAS", "tree": "F-TREE"}
ROLE_MN = {"wall": "Үндсэн хана", "accent": "Онцлох хэсэг", "plinth": "Цоколь, шат", "roof": "Дээвэр", "frame": "Хүрээ, саравч, ус зайлуулах",
           "door": "Орох, гаражийн хаалга", "trim": "Тууз, хүрээлэл"}
for _r in ("wall", "accent", "plinth", "roof", "door", "trim", "glass"):      # сүүдэртэй хувилбар
    _n = ROLE_LAYER[_r]
    LAYERS[_n + "-S"] = (LAYERS[_n][0], 9, "Continuous", LAYERS[_n][3] + ", сүүдэр")
PR.LAYERS.update(LAYERS)
RANK = {n: i for i, n in enumerate(["F-TREE", "F-WALL", "F-ACNT", "F-TRIM", "F-WALL-S", "F-ACNT-S", "F-TRIM-S", "F-PLNT", "F-PLNT-S", "F-FRAM",
                                    "F-GLAS", "F-GLAS-S", *RIMS, "F-DOOR", "F-DOOR-S", "F-ROOF", "F-ROOF-S", "F-PATT", "F-OPNG", "F-OUTL", "F-GRND", "F-IDEN"])}

COLORS = {  # нэр: (монгол нэр, өнгө, үгс)
    "white": ("Цагаан", "F1EEE6", ["цагаан", "tsagaan", "cagaan", "white"]),
    "beige": ("Шаргал", "D9C7A6", ["шаргал", "shargal", "бежевэн", "beige", "цайвар шар", "крем", "krem", "элсэн", "elsen"]),
    "grey": ("Саарал", "A3A5A5", ["саарал", "saaral", "grey", "gray"]),
    "graphite": ("Хар саарал", "3B3E42", ["хар саарал", "har saaral", "графит", "grafit", "антрацит", "antratsit", "graphite", "anthracite"]),
    "black": ("Хар", "232426", ["хар!", "har!", "хараар", "haraar", "black"]),
    "red": ("Улаан", "98432F", ["улаан", "ulaan", "red!"]),
    "brown": ("Бор", "6B4630", ["бор!", "bor!", "борын", "хүрэн", "huren", "hurun", "brown"]),
    "green": ("Ногоон", "4C6350", ["ногоон", "nogoon", "green"]),
    "blue": ("Хөх", "3F5F80", ["хөх", "huh!", "hoh!", "цэнхэр", "tsenher", "blue"]),
    "yellow": ("Шар", "D8B45A", ["шар!", "shar!", "yellow"]),
}
KINDS = {  # материал: (нэр, зураасны төрөл, үгс, үндсэн өнгө)
    "plaster": ("гадна шавардлага, будаг", "", ["шавар", "shavar", "будаг", "budag", "plaster"], "white"),
    "brick": ("өнгөлгөөний тоосго", "brick", ["тоосг", "toosg", "tuusg", "brick"], "red"),
    "stone": ("чулуун өнгөлгөө", "stone", ["чулуу", "chuluu", "stone", "гранит", "granit"], "grey"),
    "wood": ("термо модон өнгөлгөө", "batten", ["мод!", "mod!", "модон", "modon", "модоор", "modoor", "wood", "вагонк", "vagonk"], "brown"),
    "panel": ("фиброцемент хавтан", "panel", ["хавтан", "havtan", "панел", "panel", "сайдинг", "saiding", "siding", "фиброцемент"], "grey"),
    "metal": ("өнгөт метал", "seam", ["метал", "metal", "төмөр", "tumur", "tomor", "черепиц", "cherepits"], "graphite"),
}
TINT = {"wood:brown": "A66E40", "wood:red": "8C4A2E", "wood:beige": "C79A66", "brick:brown": "7C4B38", "brick:beige": "CDB48C", "brick:white": "E3DED4",
        "stone:grey": "77756F", "stone:beige": "B7A88C", "stone:graphite": "4B4A48", "metal:red": "8A3A2C", "metal:brown": "573728", "plaster:red": "A9573F",
        "plaster:yellow": "E0C27A", "plaster:grey": "B9BABA", "plaster:brown": "8A6A52", "metal:grey": "85898C", "metal:green": "3E5646"}
STYLES = {  # хэв маяг: нэр, үгс, өнгөлгөө, бүсчлэл
    "modern": ("Орчин үеийн", ["орчин үе", "orchin ue", "orchin uy", "модерн", "modern"],
               {"wall": "plaster:white", "accent": "wood:brown", "plinth": "stone:graphite", "roof": "metal:graphite", "frame": "metal:graphite",
                "door": "wood:brown", "trim": "metal:graphite"}, {"entry", "spandrel"}),
    "scandinavian": ("Скандинав", ["скандинав", "skandinav", "scandi", "skandi"],
                     {"wall": "panel:white", "accent": "wood:beige", "plinth": "stone:grey", "roof": "metal:black", "frame": "metal:black",
                      "door": "wood:beige", "trim": "panel:white"}, {"entry", "gable"}),
    "minimal": ("Минимал", ["минимал", "minimal"],
                {"wall": "plaster:grey", "accent": "panel:graphite", "plinth": "stone:graphite", "roof": "metal:graphite", "frame": "metal:black",
                 "door": "metal:black", "trim": "panel:graphite"}, {"entry", "spandrel"}),
    "brick": ("Тоосгон", ["лофт", "loft"],
              {"wall": "brick:red", "accent": "plaster:beige", "plinth": "stone:grey", "roof": "metal:graphite", "frame": "metal:graphite",
               "door": "wood:brown", "trim": "plaster:beige"}, {"band", "surround"}),
    "classic": ("Сонгодог", ["сонгодог", "songodog", "классик", "klassik", "classic"],
                {"wall": "plaster:beige", "accent": "plaster:white", "plinth": "stone:beige", "roof": "metal:brown", "frame": "metal:white",
                 "door": "wood:brown", "trim": "plaster:white"}, {"band", "surround"}),
    "mongolian": ("Монгол хээтэй", ["монгол", "mongol"],
                  {"wall": "plaster:white", "accent": "wood:red", "plinth": "stone:grey", "roof": "metal:red", "frame": "metal:brown",
                   "door": "wood:red", "trim": "plaster:blue"}, {"entry", "band", "ornament"}),
}
DEFAULT = "modern"
EXTRAS = {"eaves": "цухуйсан хавтгай дээвэр", "strip": "босоо онцлох зурвас", "glazed": "орох хаалганы дээр өндөр шил",
          "portal": "хоёр давхар өндөр нуман портал", "lantern": "ханын дэнлүү", "bars": "босоо төмөр хашлагатай тагт"}      # хэв маяг дээр нэмдэг онцлог (plan["facade"]["extra"])
EAVE_OUT, EAVE_T, RAIL_H, SLAB_T = 800.0, 380.0, 1100.0, 220.0       # цухуйсан хавтгай дээвэр; тагтны хашлага, хавтан
SIDE_MN = {"front": "урд", "right": "баруун гар", "back": "ар", "left": "зүүн гар"}
ORDER = ("front", "right", "back", "left")


# ---------- Өнгө, материал ----------
def _hex(key):
    kind, _, color = str(key).partition(":")
    return TINT.get(key) or COLORS.get(color, COLORS["white"])[1]


def rgb(key):
    h = _hex(key)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mat_name(key):
    kind, _, color = str(key).partition(":")
    return f"{COLORS[color][0]} {KINDS[kind][0]}"


def valid(key):
    kind, _, color = str(key).partition(":")
    return kind in KINDS and color in COLORS


def jarvis_roofing():
    """Дээврийн хучилтын нэр, үг. Тэр модуль энэ файлыг импортолдог тул хэрэгтэй үед нь ачаална."""
    import jarvis_roofing as R
    return R


def clean(spec):
    """plan["facade"]-ийг цэвэрлэнэ: танихгүй утгыг хаяна."""
    spec = spec if isinstance(spec, dict) else {}
    out = {"style": spec["style"]} if spec.get("style") in STYLES else {}
    out.update({r: spec[r] for r in ROLES if valid(spec.get(r))})
    if jarvis_roofing().cover_name(spec.get("cover")):          # дээврийн хучилт: металл черепиц, фальц, декра ...
        out["cover"] = spec["cover"]
    extra = [f for f in EXTRAS if f in (spec.get("extra") or [])] if isinstance(spec.get("extra"), (list, tuple)) else []
    if extra:
        out["extra"] = extra
    return out


def look(plan):
    """(хэв маягийн түлхүүр, {үүрэг: материал}, бүсчлэлийн тэмдгүүд) дутууг хэв маягаас нөхсөн."""
    spec = clean(plan.get("facade"))
    style = spec.get("style", DEFAULT)
    _, _, mats, flags = STYLES[style]
    mats = dict(mats)
    mats.update({r: spec[r] for r in ROLES if r in spec})
    return style, mats, flags | set(spec.get("extra") or ())


def _aci(c):
    """RGB → AutoCAD-ийн хамгийн ойр индекс өнгө (жинхэнэ өнгийг дараа нь true_colors өгнө)."""
    best = None
    for i in range(10, 256):
        if i >= 250:
            v = (51, 91, 132, 173, 214, 255)[i - 250]
            q = (v, v, v)
        else:
            hue, d = (i // 10 - 1) * 15 / 60, i % 10
            top = (255, 165, 127, 76, 38)[d // 2]
            f = hue % 1
            k = int(hue) % 6
            base = [(1, f, 0), (1 - f, 1, 0), (0, 1, f), (0, 1 - f, 1), (f, 0, 1), (1, 0, 1 - f)][k]
            q = tuple(top * (x if d % 2 == 0 else 0.5 + x / 2) for x in base)
        e = sum(w * (a - b) ** 2 for w, a, b in zip((3, 4, 2), c, q))
        if best is None or e < best[0]:
            best = (e, i)
    return best[1]


def rims(plan):
    """Загвар сонгосон цонхнуудын рамын өнгө → давхарга."""
    return {h: RIMS[min(k, len(RIMS) - 1)] for k, h in enumerate(dict.fromkeys(s["hex"] for _, _, s in WN.used(plan)))}


def _palette(mats, rim=()):
    """Давхаргын өнгийг сонгосон материалаар тохируулна. {давхарга: (r, g, b)}"""
    out = {ROLE_LAYER[r]: rgb(mats[r]) for r in ROLES}
    out["F-GLAS"], out["F-TREE"] = (150, 178, 196), (188, 203, 178)
    for n in list(out):
        if n + "-S" in LAYERS:
            out[n + "-S"] = tuple(int(v * 0.68) for v in out[n])
    out["F-PATT"] = (128, 128, 128)
    for h, n in dict(rim).items():
        out.setdefault(n, tuple(int(h[k:k + 2], 16) for k in (0, 2, 4)))
    for n, c in out.items():
        PR.LAYERS[n] = (_aci(c),) + LAYERS[n][1:]
        PR._COLORS[n] = c
    return out


# ---------- Геометр ----------
def top_z(plan):
    return len(plan["levels"]) * plan["storey"] * 1000


def win_h(plan):
    """Цонхны өндөр: жагсаалт, дэлгээсийнхтэй ижил 1500; нам давхарт дээд ирмэг нь тааз руу орохгүй."""
    return min(float(PR.WIN_H), plan["storey"] * 1000 - SILL - 300)


def roof_geo(plan):
    """Дээврийн геометр, мм. along: нуруу "x" эсвэл "y" дагуу; rise: хананы дээд ирмэгээс нуруу хүртэл; run: нуруунаас хана хүртэл."""
    W, D, kind = plan["w"] * 1000, plan["d"] * 1000, plan["roof"]
    if FM.custom(plan):         # мансард, A-frame, Г, П хэлбэр: геометр нь jarvis_form-д
        g = FM.roof(plan)
        return {"kind": "form", "along": "x" if "front" in g["eaves"] else "y", "rise": (g["top"] - g["base"]) * 1000, "slope": g["slope"], "eave": g["eave"] * 1000,
                "top": g["top"] * 1000 + ROOF_T, "over": g["over"] * 1000, "form": g}
    along, short = ("x", D) if W >= D else ("y", W)
    if kind == "flat" and "eaves" in look(plan)[2]:
        return {"kind": kind, "along": along, "rise": 0.0, "slope": 0.02, "eave": top_z(plan), "top": top_z(plan) + EAVE_T, "over": EAVE_OUT}
    if kind == "flat":
        return {"kind": kind, "along": along, "rise": 0.0, "slope": 0.02, "eave": top_z(plan), "top": top_z(plan) + PARAPET, "over": 0.0}
    if kind == "hip":
        rise = min(short * 0.3, 3500.0)
        slope = rise / (short / 2 + OVER)
        return {"kind": kind, "along": along, "rise": rise, "slope": slope, "eave": top_z(plan), "top": top_z(plan) + rise + ROOF_T, "over": OVER}
    rise = min(short * 0.35, 4000.0)
    slope = rise / (short / 2)
    return {"kind": kind, "along": along, "rise": rise, "slope": slope, "eave": top_z(plan) - OVER * slope, "top": top_z(plan) + rise + ROOF_T, "over": OVER}


def _len(plan, side):
    return (plan["w"] if side in ("front", "back") else plan["d"]) * 1000


def _flip(side):
    """Гаднаас харахад планы дагуух координат эсрэг чиглэлтэй талууд."""
    return side in ("back", "left")


def openings(plan, side):
    """Тухайн талын нүхнүүд гаднаас харсан координатаар: [{"type", "li", "u0", "u1", "z0", "z1"}]."""
    L, out = _len(plan, side), []
    for li, lv in enumerate(plan["levels"]):
        z = li * plan["storey"] * 1000
        for o in lv["openings"]:
            if o["side"] != side:
                continue
            a, b = o["pos"] * 1000, (o["pos"] + o["width"]) * 1000
            if _flip(side):
                a, b = L - b, L - a
            win = WN.at(plan, li, o)
            if win:
                z0, h = z + win["sill"], win["top"] - win["sill"]
                if _flip(side):
                    win = dict(win, geom=WN.mirror(win["geom"], b - a))
            elif o["type"] == "window":
                z0, h = z + SILL, win_h(plan)
            elif o["type"] == "garage":
                z0, h = z, float(o.get("height") or GARAGE_H / 1000) * 1000
            else:
                z0, h = z, float(PR.door_h(plan))
            deck = o["type"] == "door" and any(q["li"] == li and q["side"] == side and q["pos"] <= o["pos"] + o["width"] / 2 <= q["pos"] + q["width"] for q in plan.get("decks") or [])
            out.append({"type": o["type"], "deck": deck, "li": li, "u0": a, "u1": b, "z0": z0, "z1": z0 + h, "win": win})
    return sorted(out, key=lambda o: (o["li"], o["u0"]))


def portal(plan):
    """Орох хаалгыг хүрээлсэн хоёр давхар өндөр нуман портал (урд талд), м: {"c", "r": дотор радиус, "w": хүрээний өргөн, "spring", "out", "band": (u0, z0, u1, z1), "ring": [4 цэгт хэсгүүд], "line"} эсвэл None."""
    door = next((o for o in entries(plan) if o["side"] == "front"), None)
    if "portal" not in look(plan)[2] or not door or len(plan["levels"]) < 2:
        return None
    c, sh = door["pos"] + door["width"] / 2, plan["storey"]
    a, b = next(((a, b) for a, b, _ in FM.segments(plan, "front") if a <= c <= b), (0.0, plan["w"]))
    half = min(c - a, b - c, 2.2) - 0.2                   # хүрээний гадна хагас өргөн
    w = 0.32
    r = half - w
    if r < door["width"] / 2 + 0.1:
        return None
    gabled = any(sd == "front" and pts[0][0] - E_ <= a and pts[-1][0] + E_ >= b for sd, pts in FM.roof(plan)["gables"]) if FM.custom(plan) else False
    spring = 2 * sh + (0.25 if gabled else -0.65) - half
    n = 16
    at = lambda q, k: (c - q * math.cos(math.pi * k / n), spring + q * math.sin(math.pi * k / n))
    ring = [[(c - half, 0.0), (c - r, 0.0), (c - r, spring), (c - half, spring)], [(c + r, 0.0), (c + half, 0.0), (c + half, spring), (c + r, spring)]]
    ring += [[at(half, k), at(r, k), at(r, k + 1), at(half, k + 1)] for k in range(n)]
    line = [(c - half, 0.0)] + [at(half, k) for k in range(n + 1)] + [(c + half, 0.0), (c + r, 0.0)] + [at(r, k) for k in range(n, -1, -1)] + [(c - r, 0.0)]
    dh = PR.door_h(plan) / 1000
    return {"c": c, "r": r, "half": half, "w": w, "spring": spring, "out": 0.2, "band": (c - door["width"] / 2 - 0.12, dh + 0.12, c + door["width"] / 2 + 0.12, min(sh + 0.45, dh + 1.1)), "ring": ring, "line": line}


E_ = 0.05


def lanterns(plan):
    """Ханын гадна дэнлүү: [(тал, планы дагуух байр, өндөр)] м. Порталын хоёр талд, гаражийн хаалганы хоёр талд, урд цонхны хооронд."""
    if "lantern" not in look(plan)[2]:
        return []
    out, ops, z = [], [o for o in plan["levels"][0]["openings"] if o["side"] == "front"], 1.95
    p = portal(plan)
    if p:
        out += [p["c"] - p["half"] + p["w"] / 2, p["c"] + p["half"] - p["w"] / 2]
    else:
        out += [v for o in entries(plan) if o["side"] == "front" for v in (o["pos"] - 0.4, o["pos"] + o["width"] + 0.4)]
    out += [v for o in ops if o["type"] == "garage" for v in (o["pos"] - 0.4, o["pos"] + o["width"] + 0.4)]
    wins = sorted((o["pos"], o["pos"] + o["width"]) for o in ops if o["type"] == "window")
    out += [(a[1] + b[0]) / 2 for a, b in zip(wins, wins[1:]) if 0.7 <= b[0] - a[1] <= 3]
    free = lambda v: 0.25 < v < plan["w"] - 0.25 and all(v + 0.12 < o["pos"] or v - 0.12 > o["pos"] + o["width"] for o in ops)
    return [("front", round(v, 3), z) for v in out if free(v)]


def rail_bars(a, b, step=0.13):
    """Босоо төмөр хашлаганы савхнуудын төв, м (a, b хоёр захыг оруулаад)."""
    n = max(1, round((b - a) / step))
    return [a + (b - a) * k / n for k in range(n + 1)]


def zones(plan, side):
    """Онцлох өнгөлгөөний бүс, тууз, хүрээлэл: [(үүрэг, u0, z0, u1, z1)] гаднаас харсан координатаар."""
    _, _, flags = look(plan)
    L, ops, out = _len(plan, side), openings(plan, side), []
    top = roof_geo(plan)["eave"] if plan["roof"] != "flat" else top_z(plan)
    wins = [o for o in ops if o["type"] == "window"]
    doors = [o for o in ops if o["type"] == "door" and o["li"] == 0 and not o["deck"]]
    if not plan.get("party"):           # хос айл, таунхаусанд айл бүрийн орц ижил онцлогдоно
        doors = doors[:1]
    bays = []
    for entry in doors if "entry" in flags and plan["roof"] != "aframe" else []:
        def grow(items):
            a, b = entry["u0"] - 450, entry["u1"] + 450
            for _ in range(4):
                for o in items:
                    if o["u0"] < b + 200 and o["u1"] > a - 200:
                        a, b = min(a, o["u0"] - 300), max(b, o["u1"] + 300)
            return (0.0 if a < 700 else a), (L if b > L - 700 else b)
        a, b = grow([o for o in ops if o is not entry])
        z1 = top
        if b - a > max(4500.0, L * 0.45):      # хэт өргөн болбол зөвхөн 1-р давхрын орох хэсэг
            a, b = max(0.0, entry["u0"] - 450), min(L, entry["u1"] + 450)
            for o in ops:
                if o is not entry and o["li"] == 0:
                    a = max(a, o["u1"] + 100) if o["u1"] <= entry["u0"] else a
                    b = min(b, o["u0"] - 100) if o["u0"] >= entry["u1"] else b
            z1 = min(plan["storey"] * 1000, top)
        bays.append(("accent", a, 0.0, b, z1))
        out.append(bays[-1])
    for entry in doors if "glazed" in flags else []:         # орох хаалганы саравчнаас дээд цонх хүртэл шил
        hi = next((o for o in wins if o["li"] == 1 and abs(o["u0"] + o["u1"] - entry["u0"] - entry["u1"]) < 1200), None)
        if hi:
            out.append(("glass", hi["u0"], PR.door_h(plan) + CANOPY_UP + CANOPY_T, hi["u1"], hi["z0"]))
    if "strip" in flags and side == "front":        # цонх хоорондын хамгийн өргөн бүтэн хананд
        busy = [(o["u0"], o["u1"]) for o in ops] + [(q[1], q[3]) for q in bays]
        free = [(a, b) for a, b in PR.jarvis_plan._subtract(0.0, L, [(a - 250, b + 250) for a, b in busy]) if b - a >= 900 and a > 1 and b < L - 1]
        if free:
            a, b = max(free, key=lambda t: min(t[1] - t[0], 2400.0) - abs(sum(t) / 2 - L * 0.3) / 1e4)
            half = min(b - a, 2400.0) / 2
            out.append(("accent", (a + b) / 2 - half, 0.0, (a + b) / 2 + half, top))
    if "spandrel" in flags:
        for lo in wins:
            for hi in wins:
                if hi["li"] == lo["li"] + 1 and abs(lo["u0"] + lo["u1"] - hi["u0"] - hi["u1"]) < 200:
                    if all(lo["u0"] >= q[3] or lo["u1"] <= q[1] for q in bays):
                        out.append(("accent", min(lo["u0"], hi["u0"]), lo["z1"], max(lo["u1"], hi["u1"]), hi["z0"]))
    if "band" in flags:
        for li in range(1, len(plan["levels"])):
            z = li * plan["storey"] * 1000
            cuts = [(q[1], q[3]) for q in bays if q[4] > z]
            gate = portal(plan) if side == "front" else None
            if gate:
                cuts = sorted(cuts + [((gate["c"] - gate["half"]) * 1000, (gate["c"] + gate["half"]) * 1000)])
            for a, b in PR.jarvis_plan._subtract(0.0, L, cuts):
                out.append(("trim", a, z - 150, b, z + 150))
    if "surround" in flags:
        gate = portal(plan) if side == "front" else None
        for o in ops:
            if o["win"] and o["win"]["geom"]["case"] or gate and o["type"] == "door" and o["u0"] < gate["c"] * 1000 < o["u1"]:
                continue                    # нуман цонх өөрийн хүрээлэлтэй, порталын хаалга порталаар хүрээлэгдсэн
            t = 120.0
            z0 = o["z0"] - t if o["type"] == "window" else o["z0"]
            out += [("trim", o["u0"] - t, z0, o["u0"], o["z1"]), ("trim", o["u1"], z0, o["u1"] + t, o["z1"]),
                    ("trim", o["u0"] - t, o["z1"], o["u1"] + t, o["z1"] + 1.5 * t)]
            if o["type"] == "window":
                out.append(("trim", o["u0"], z0, o["u1"], o["z0"]))
    return out


def _sashes(w):
    return 1 if w < 1100 else 2 if w < 2100 else 3 if w < 3200 else 4


def entries(plan):
    """1-р давхрын гадна хаалганууд (шат, саравчтай). Террас руу гардаг нь террасын хучлагатай тул орохгүй."""
    return [o for o in plan["levels"][0]["openings"] if o["type"] == "door" and not any(
        q["li"] == 0 and q["side"] == o["side"] and q["pos"] <= o["pos"] + o["width"] / 2 <= q["pos"] + q["width"] for q in plan.get("decks") or [])]


def _decks(plan, side):
    """Террас, тагт энэ талаас: ([урдаас: (төрөл, u0, u1, шалны z)], [хажуугаас: (төрөл, зүүн талд эсэх, гүн, z)]), мм."""
    L, face, prof = _len(plan, side), [], []
    near = {"front": ("left", "right"), "right": ("front", "back"), "back": ("right", "left"), "left": ("back", "front")}[side]
    for q in plan.get("decks") or []:
        z, a, b = q["li"] * plan["storey"] * 1000, q["pos"] * 1000, (q["pos"] + q["width"]) * 1000
        if q["side"] == side:
            face.append((q["kind"],) + ((L - b, L - a) if _flip(side) else (a, b)) + (z,))
        elif q["side"] in near:
            deep = q["depth"] * 1000
            if plan.get("yards"):            # хонхор хэсгийн тагт: өмнөх хана халхалсныг хасна
                k, left = FM.wall_at(plan, q["side"], q["pos"] + q["width"] / 2), q["side"] == near[0]
                end = 0.0 if side in ("left", "front") else (plan["w"] if side == "right" else plan["d"])
                lo, hi = sorted((end, q["pos"] + q["width"] / 2))
                k = min([k] + [s[2] for s in FM.segments(plan, q["side"]) if s[0] < hi and s[1] > lo]) * 1000
                deep -= FM.wall_at(plan, q["side"], q["pos"] + q["width"] / 2) * 1000
                if deep + k < 100:
                    continue
                prof.append((q["kind"], left, deep, z, k))
                continue
            prof.append((q["kind"], q["side"] == near[0], deep, z, 0.0))
    return face, prof


def _deck_parts(plan, kind, a, b, z):
    """Террас, тагтны хэсгүүд: [(үүрэг, u0, z0, u1, z1)]."""
    if kind == "balcony":
        if "bars" in look(plan)[2]:
            return [("trim", a, z - SLAB_T, b, z)] + [("frame", u * 1000 - 8, z + 80, u * 1000 + 8, z + RAIL_H - 50) for u in rail_bars(a / 1000 + 0.02, b / 1000 - 0.02)] + [
                ("frame", a, z + 60, b, z + 90), ("frame", a, z + RAIL_H - 50, b, z + RAIL_H)]
        n = max(1, round((b - a) / 1500))
        posts = [a + (b - a - 50) * k / n for k in range(n + 1)]
        return [("roof", a, z - SLAB_T, b, z), ("glass", a, z + 60, b, z + RAIL_H - 50)] + [("frame", u, z, u + 50, z + RAIL_H) for u in posts] + [
            ("frame", a, z + RAIL_H - 50, b, z + RAIL_H)]
    top = PR.door_h(plan) + CANOPY_UP
    n = max(1, round((b - a) / 3500))
    return [("plinth", a, z - BASE, b, z)] + [("frame", u, z, u + 150, z + top) for u in (a + 100 + (b - a - 350) * k / n for k in range(n + 1))] + [
        ("roof", a, z + top, b, z + top + SLAB_T)]


def _side_profile(plan, side):
    """Хажуугаас харагдах саравч, тавцан, налуу зам: [(төрөл, u0, u1)]. u нь хананы захаас гадагш."""
    L, out = _len(plan, side), []
    near = {"front": ("left", "right"), "right": ("front", "back"), "back": ("right", "left"), "left": ("back", "front")}[side]
    for o in entries(plan) + [q for q in plan["levels"][0]["openings"] if q["type"] == "garage"]:
        if o["side"] in near and FM.wall_at(plan, o["side"], o["pos"] + o["width"] / 2) < 0.1:
            left = o["side"] == near[0]
            out.append((o["type"], left, L))
    return out


# ---------- Зураг ----------
def _clip(r, q):
    a = (max(r[0], q[0]), max(r[1], q[1]), min(r[2], q[2]), min(r[3], q[3]))
    return a if a[2] - a[0] > 1 and a[3] - a[1] > 1 else None


def _roof_shapes(plan, side):
    """Тухайн талаас харагдах дээвэр: ([гүдгэр олон өнцөгт], [нугалаа шугам], frontal эсэх)."""
    g, L, T = roof_geo(plan), _len(plan, side), top_z(plan)
    o = g["over"]
    if g["kind"] == "form":
        return [pts for role, pts, _ in _form_faces(plan, side) if role == "roof"], [], False
    eaves = (side in ("front", "back")) == (g["along"] == "x")       # нуруутай параллель тал
    if g["kind"] == "flat" and o:
        return [PR._rect(-o, g["eave"], L + o, g["top"])], [], True
    if g["kind"] == "flat":
        return [[(-60, g["top"] - 80), (L + 60, g["top"] - 80), (L + 60, g["top"]), (-60, g["top"])]], [], True
    if g["kind"] == "gable":
        if eaves:
            return [PR._rect(-o, g["eave"], L + o, g["top"])], [], True
        m, r = L / 2, T + g["rise"]
        lo = g["eave"]
        return [[(-o, lo), (m, r), (m, r + ROOF_T), (-o, lo + ROOF_T)], [(m, r), (L + o, lo), (L + o, lo + ROOF_T), (m, r + ROOF_T)]], [], False
    run = (min(plan["w"], plan["d"]) * 1000) / 2 + o
    z0, z1 = g["eave"], g["top"]
    if eaves and L > 2 * (run - o) + 1:
        return [PR._rect(-o, z0, L + o, z0 + ROOF_T), [(-o, z0 + ROOF_T), (L + o, z0 + ROOF_T), (L + o - run, z1), (-o + run, z1)]], [], True
    return [PR._rect(-o, z0, L + o, z0 + ROOF_T), [(-o, z0 + ROOF_T), (L + o, z0 + ROOF_T), (L / 2, z1)]], [], True


def _wall_top(plan, side):
    """Ханын харагдах дээд ирмэг (саравч, налуугийн доор)."""
    g = roof_geo(plan)
    if g["kind"] == "form":
        return max(0.0, g["eave"]) if side in g["form"]["eaves"] else g["form"]["base"] * 1000
    if g["kind"] == "flat":
        return g["eave"] if g["over"] else g["top"] - 80
    if g["kind"] == "gable" and (side in ("front", "back")) == (g["along"] == "x"):
        return g["eave"]
    return top_z(plan)


def _form_faces(plan, side):
    """Мансард, A-frame, Г, П дээврийн энэ талаас харагдах нүүрнүүд, холоос ойр руу: [(үүрэг, гүдгэр олон өнцөгт, гүн)], мм, гаднаас харсан координатаар."""
    g, L, o = FM.roof(plan), _len(plan, side), []
    W, D = plan["w"], plan["d"]
    see = {"front": lambda p: (p[0], p[2], p[1]), "back": lambda p: (W - p[0], p[2], D - p[1]), "left": lambda p: (D - p[1], p[2], p[0]), "right": lambda p: (p[1], p[2], W - p[0])}[side]
    out = []
    for pts in g["planes"]:
        q = [see(p) for p in pts]
        flat = [(u * 1000, z * 1000) for u, z, _ in q]
        flat = [p for k, p in enumerate(flat) if math.dist(p, flat[k - 1]) > 1]      # гурвалжин налуугийн давхар орой
        s = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(flat, flat[1:] + flat[:1])) / 2
        if abs(s) < 1000:               # ирмэгээрээ харагдана: дээврийн зузаан
            ends = sorted({p for p in flat})
            a, b = ends[0], ends[-1]
            out.append(("roof", [a, b, (b[0], b[1] + ROOF_T), (a[0], a[1] + ROOF_T)], min(v for *_, v in q) - 0.01))
        elif q[0][2] < q[2][2]:         # доод ирмэг нь ойр: энэ тал руу харсан налуу
            out.append(("roof", flat, sum(v for *_, v in q) / len(q)))
    for sd, pts in g["gables"]:
        if sd == side:
            q = [see(p) for p in pts]
            out.append(("wall", [(u * 1000, z * 1000) for u, z, _ in q], q[0][2]))
    return sorted(out, key=lambda t: -t[2])


def _seen(a, b, hide):
    """a-b хэрчмийн hide (гүдгэр олон өнцөгтүүд)-ээр халхлагдаагүй хэсгүүд."""
    cut = []
    for poly in hide:
        s = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))
        lo, hi = 0.0, 1.0
        for p, q in zip(poly, poly[1:] + poly[:1]):
            nx, ny = (-(q[1] - p[1]), q[0] - p[0]) if s > 0 else (q[1] - p[1], -(q[0] - p[0]))
            k = math.hypot(nx, ny) or 1.0
            f0, f1 = (((v[0] - p[0]) * nx + (v[1] - p[1]) * ny) / k - 1.0 for v in (a, b))      # 1 мм дотогш: ирмэг дээрх шугам харагдана
            if f0 < 0 and f1 < 0:
                lo, hi = 1.0, 0.0
                break
            if f0 < 0:
                lo = max(lo, f0 / (f0 - f1))
            elif f1 < 0:
                hi = min(hi, f0 / (f0 - f1))
        if hi - lo > 1e-6:
            cut.append((lo, hi))
    at = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    return [(at(p), at(q)) for p, q in PR.jarvis_plan._subtract(0.0, 1.0, sorted(cut)) if (q - p) * math.dist(a, b) > 5]


def _minus(poly, hole):
    """Гүдгэр олон өнцөгтөөс гүдгэр нүхийг хассан гүдгэр хэсгүүд (дүүргэлт давхарга дарааллаар орохоос сэргийлнэ)."""
    def cut(ps, a, b, keep):
        out, f = [], lambda p: ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) * keep
        for p, q in zip(ps, ps[1:] + ps[:1]):
            u, v = f(p), f(q)
            if u >= 0:
                out.append(p)
            if u * v < 0:
                out.append((p[0] + (q[0] - p[0]) * u / (u - v), p[1] + (q[1] - p[1]) * u / (u - v)))
        return out
    area = lambda ps: sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ps, ps[1:] + ps[:1])) / 2
    s, out, rest = 1 if area(hole) > 0 else -1, [], poly
    for a, b in zip(hole, hole[1:] + hole[:1]):
        if math.dist(a, b) < 1 or len(rest) < 3:
            continue
        out.append(cut(rest, a, b, -s))
        rest = cut(rest, a, b, s)
    if len(rest) < 3 or abs(area(rest)) < 1000:
        return [poly]
    return [p for p in out if len(p) > 2 and abs(area(p)) > 1000]


def _dormers(plan, side):
    """Мансардын люкарн энэ талаас: [(u0, z0, u1, z1)] мм; хажуугаас харагдах нь [[олон өнцөгт]]."""
    L, face, prof = _len(plan, side), [], []
    for q in FM.dormers(plan):
        if q["side"] == side:
            a, b = q["a"] * 1000, q["b"] * 1000
            face.append(((L - b, q["z0"] * 1000, L - a, q["z1"] * 1000) if _flip(side) else (a, q["z0"] * 1000, b, q["z1"] * 1000)))
        elif FM.roof(plan)["eaves"] == {"front", "back"} and side in ("left", "right") or FM.roof(plan)["eaves"] == {"left", "right"} and side in ("front", "back"):
            near = {"right": "front", "left": "back", "front": "left", "back": "right"}[side] == q["side"]       # u = 0 талынх
            P = [(0.0, q["z0"] * 1000), (0.0, q["z1"] * 1000), (q["u"] * 1000, q["z1"] * 1000)]
            prof.append(P if near else [(L - u, z) for u, z in P])
    return face, prof[:1] + [p for p in prof[1:] if p != prof[0]]


def _draw_form(B, plan, side, fill, P, mats, gable_role):
    """Дээврийн нүүрнүүд (холоос ойр руу), халхлагдсан шугамгүй."""
    faces = _form_faces(plan, side)
    dorm, cheeks = _dormers(plan, side)
    over = [PR._rect(a - 100, z0, b + 100, z1 + 120) for a, z0, b, z1 in dorm]
    lit = KINDS[mats["roof"].split(":")[0]][1] == "seam"
    for pts in cheeks:
        fill("wall", pts, dark=True)
        B.pl("F-OPNG", [P(*p) for p in pts])
    for i, (role, pts, _) in enumerate(faces):
        hide = [q for _, q, _ in faces[i + 1:]] + over
        parts = [pts]
        for q in hide:
            parts = [r for p in parts for r in _minus(p, q)]
        for p in parts:
            fill("roof" if role == "roof" else gable_role, p)
        for a, b in zip(pts, pts[1:] + pts[:1]):
            for p, q in _seen(a, b, hide):
                B.line("F-OUTL" if role == "roof" else "F-OPNG", P(*p), P(*q))
        zs, us = [z for _, z in pts], [u for u, _ in pts]
        if role == "roof" and lit and max(us) - min(us) > 1500 and max(zs) - min(zs) > 400 and abs(zs[0] - zs[1]) < 1:
            n = max(2, int((max(us) - min(us)) / max(500.0, 5 * B.sc)))
            for k in range(1, n):
                u = min(us) + (max(us) - min(us)) * k / n
                at = [a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0]) for a, b in zip(pts, pts[1:] + pts[:1]) if min(a[0], b[0]) <= u < max(a[0], b[0])]
                for p, q in _seen((u, min(at)), (u, max(at)), hide) if at else ():
                    B.line("F-PATT", P(*p), P(*q))
    for a, z0, b, z1 in dorm:
        fill("wall", PR._rect(a, z0, b, z1)), B.pl("F-OPNG", [P(*p) for p in PR._rect(a, z0, b, z1)])
        fill("roof", PR._rect(a - 100, z1, b + 100, z1 + 120)), B.pl("F-OUTL", [P(*p) for p in PR._rect(a - 100, z1, b + 100, z1 + 120)])


def draw_face(B, plan, side, ox, oz, color=False, dims=True, numbers=None, trees=False):
    """Нэг талын фасадыг (ox, oz) = зүүн доод булан, ±0.000 түвшинд зурна. color: өнгөт. numbers: {үүрэг: дугаар}."""
    _, mats, flags = look(plan)
    L, T, g = _len(plan, side), top_z(plan), roof_geo(plan)
    wt = _wall_top(plan, side)
    ops, zs, rim = openings(plan, side), zones(plan, side), rims(plan)
    gable = g["kind"] == "gable" and (side in ("front", "back")) != (g["along"] == "x")

    def P(u, z):
        return (ox + u, oz + z)

    def fill(role, pts, dark=False):
        if color:
            n = ROLE_LAYER[role] + ("-S" if dark else "")
            B.pl(n, [P(*p) for p in pts], hatch=(n, "SOLID", 1))

    def rect(layer, a, z0, b, z1):
        B.pl(layer, [P(*p) for p in PR._rect(a, z0, b, z1)])

    def line(layer, a, z0, b, z1):
        B.line(layer, P(a, z0), P(b, z1))
    flat = [("wall", (0.0, 0.0, L, wt))] + [(r, _clip((a, z0, b, z1), (0, 0, L, wt))) for r, a, z0, b, z1 in zs]
    flat = [(r, q) for r, q in flat if q]
    if trees and color:
        for u, h in ((-1900.0, 4600.0), (L + 1700.0, 3800.0)):
            r = h * 0.27
            pts = [(u + r * math.cos(k * math.pi / 6), h - r - BASE + 1.25 * r * math.sin(k * math.pi / 6)) for k in range(12)]
            fill("tree", PR._rect(u - 70, -BASE, u + 70, h - 2 * r))
            fill("tree", pts)
    for role, q in flat:
        fill(role, PR._rect(*q))
    if gable:
        tri = "accent" if "gable" in flags else "wall"
        fill(tri, [(0, T), (L, T), (L / 2, T + g["rise"])])
    # Цоколь
    fill("plinth", PR._rect(-40, -BASE, L + 40, 0))
    rect("F-OUTL", -40, -BASE, L + 40, 0)
    # Сүүдэр (45°): цухуйлт, саравч
    doors = [o for o in ops if o["type"] == "door" and o["li"] == 0 and not o["deck"]]
    faced, profile = _decks(plan, side)
    ch = PR.door_h(plan) + CANOPY_UP
    canopy = [(max(-300.0, (o["u0"] + o["u1"]) / 2 - 1300), ch, min(L + 300.0, (o["u0"] + o["u1"]) / 2 + 1300), ch + CANOPY_T) for o in doors]
    shade = [] if gable or (g["kind"] == "flat" and not g["over"]) or g["kind"] == "form" and side not in g["form"]["eaves"] else [(0.0, wt - OVER, L, wt)]
    shade += [(a, z - SLAB_T - 700, b, z - SLAB_T) if k == "balcony" else (a, ch - 900, b, ch) for k, a, b, z in faced]
    shade += [(a, z0 - 700, b, z0) for a, z0, b, _ in canopy] if not (side == "front" and portal(plan)) else []
    if color:
        for q in shade:
            for role, r in flat:
                s = _clip(q, r)
                if s:
                    fill(role, PR._rect(*s), dark=True)
        if gable:
            s, m, r = g["slope"], L / 2, T + g["rise"]
            fill("accent" if "gable" in flags else "wall", [(0, T), (m, r), (m, r - 350), (350 / s, T)], dark=True)
            fill("accent" if "gable" in flags else "wall", [(m, r), (L, T), (L - 350 / s, T), (m, r - 350)], dark=True)
    if g["kind"] == "form":
        _draw_form(B, plan, side, fill, P, mats, "accent" if "gable" in flags else "wall")
        low, front = _wall_top(plan, side), FM.segments(plan, side)
        for (_, u, k0), (_, _, k1) in zip(front, front[1:]):          # жигүүрийн босоо ирмэг
            u = L - u * 1000 if _flip(side) else u * 1000
            line("F-OUTL", u, 0, u, low)
    # Цонх, хаалга
    for o in ops:
        a, b, z0, z1 = o["u0"], o["u1"], o["z0"], o["z1"]
        shut = [_clip((a, z0, b, z1), q) for q in shade]
        if o["win"]:
            shape, f = o["win"]["geom"], o["win"]["frame"]
            high = max(v for _, v in shape["glass"]) if not shape["ring"] else min(v for q in shape["ring"] for _, v in q)     # нуман хэсэгт сүүдэр унагахгүй
            fill("glass", [(a + u, z0 + v) for u, v in shape["glass"]])
            for s in shut + [(a, z0 + high - 120, b, z0 + high)]:
                s = s and _clip(s, (a + f, z0 + f, b - f, z0 + high))
                if s:
                    fill("glass", PR._rect(*s), dark=True)
            if color:
                n = rim[o["win"]["hex"]]
                for q in [PR._rect(*q) for q in shape["bars"]] + shape["ring"] + shape["case"]:
                    B.pl(n, [P(a + u, z0 + v) for u, v in q], hatch=(n, "SOLID", 1))
                B.pl("F-OPNG", [P(a + u, z0 + v) for u, v in (WN.contour(shape) if shape["case"] else shape["line"])])
            else:
                WN.draw(lambda pts: B.pl("F-OPNG", [P(*p) for p in pts]), None, shape, a, z0)
            if z0 - o["li"] * plan["storey"] * 1000 > 100:
                rect("F-OPNG", a - 50, z0 - 40, b + 50, z0)
        elif o["type"] == "window":
            fill("frame", PR._rect(a, z0, b, z1))
            n, f = _sashes(b - a), 60.0
            w = (b - a - f) / n
            for k in range(n):
                p, q = a + f + k * w, a + k * w + w
                fill("glass", PR._rect(p, z0 + f, q, z1 - f))
                for s in shut + [(p, z1 - f - 120, q, z1 - f)]:
                    s = s and _clip(s, (p, z0 + f, q, z1 - f))
                    if s:
                        fill("glass", PR._rect(*s), dark=True)
                rect("F-OPNG", p, z0 + f, q, z1 - f)
                if k % 2 == 0 and not color:       # нээгддэг хавтасны тэмдэг: орой нь нугас талд
                    m = (z0 + z1) / 2
                    line("F-PATT", q, z0 + f, p, m), line("F-PATT", p, m, q, z1 - f)
            rect("F-OPNG", a, z0, b, z1)
            rect("F-OPNG", a - 50, z0 - 40, b + 50, z0)
        elif o["type"] == "garage":
            fill("door", PR._rect(a, z0, b, z1))
            for s in shut:
                if s:
                    fill("door", PR._rect(*s), dark=True)
            rect("F-OPNG", a, z0, b, z1)
            rows = max(4, int(round((z1 - z0) / 500)))
            for k in range(1, rows):
                z = z0 + (z1 - z0) * k / rows
                line("F-OPNG", a, z, b, z)
            nw = max(2, int((b - a) / 700))
            zt = z1 - (z1 - z0) / rows
            for k in range(nw):
                c = a + (b - a) * (k + 0.5) / nw
                q = (c - 200, zt + 110, c + 200, z1 - 110)
                fill("glass", PR._rect(*q)), rect("F-PATT", *q)
        else:
            leaf = min(1000.0, b - a) if b - a < 1500 else (b - a) / 2
            fill("frame", PR._rect(a, z0, b, z1))
            fill("glass" if o["deck"] else "door", PR._rect(a + 50, z0, a + leaf - 20, z1 - 50))      # террас, тагтны хаалга шилэн
            rest = (a + leaf + 20, z0 + 50, b - 50, z1 - 50)
            if rest[2] - rest[0] > 80:
                fill("glass" if b - a < 1500 else "door", PR._rect(*rest))
                rect("F-OPNG", *rest)
            for s in shut:
                s = s and _clip(s, (a + 50, z0, a + leaf - 20, z1 - 50))
                if s:
                    fill("glass" if o["deck"] else "door", PR._rect(*s), dark=True)
            rect("F-OPNG", a, z0, b, z1)
            rect("F-OPNG", a + 50, z0, a + leaf - 20, z1 - 50)
            for k in () if o["deck"] else (1, 2, 3):
                z = z0 + (z1 - z0) * k / 4
                line("F-PATT", a + 130, z, a + leaf - 180, z)
            line("F-OPNG", a + leaf - 110, z0 + 850, a + leaf - 110, z0 + 1250)
    # Орох хэсэг: саравч, тавцан, гишгүүр
    gate = portal(plan) if side == "front" else None
    if gate:                          # портал, хаалганы дээрх хар тууз
        m = lambda pts: [(u * 1000, z * 1000) for u, z in pts]
        q = [v * 1000 for v in gate["band"]]
        fill("frame", PR._rect(*q)), rect("F-OPNG", *q)
        for pts in gate["ring"]:
            fill("trim", m(pts))
        B.pl("F-OUTL", [P(*p) for p in m(gate["line"])])
    for sd, u, z in lanterns(plan) if side == "front" else ():
        u, z = u * 1000, z * 1000
        fill("frame", PR._rect(u - 80, z - 40, u + 80, z + 320)), fill("glass", PR._rect(u - 55, z, u + 55, z + 260))
        rect("F-OPNG", u - 80, z - 40, u + 80, z + 320)
    for a, z0, b, z1 in canopy:
        if not gate:
            fill("frame", PR._rect(a, z0, b, z1))
            rect("F-OUTL", a, z0, b, z1)
        c = (a + b) / 2
        fill("plinth", PR._rect(c - 1200, -BASE, c + 1200, 0)), fill("plinth", PR._rect(c - 1200, -BASE, c + 1200, -BASE / 2), dark=True)
        rect("F-OPNG", c - 1200, -BASE, c + 1200, 0), line("F-OPNG", c - 1200, -BASE / 2, c + 1200, -BASE / 2)
    for o in ops:
        if o["type"] == "garage":      # налуу замын ирмэг
            line("F-OPNG", o["u0"] - 150, -BASE, o["u0"] - 150, 0), line("F-OPNG", o["u1"] + 150, -BASE, o["u1"] + 150, 0)
    for kind, left, _ in _side_profile(plan, side):
        def X(v):
            return -v if left else L + v
        if kind == "door":
            for a, b, z0, z1, role in () if portal(plan) and left == (side == "right") else ((0, CANOPY_OUT, ch, ch + CANOPY_T, "frame"), (40, STEP_OUT - 300, -BASE, 0, "plinth"),
                                       (STEP_OUT - 300, STEP_OUT, -BASE, -BASE / 2, "plinth")):
                a, b = sorted((X(a), X(b)))
                fill(role, PR._rect(a, z0, b, z1)), rect("F-OUTL", a, z0, b, z1)
        else:
            line("F-OUTL", X(40), 0, X(3000), -BASE)
    parts = [t for k, a, b, z in faced for t in _deck_parts(plan, k, a, b, z)]
    for k, left, deep, z, sunk in profile:
        parts += _deck_parts(plan, k, *((-deep, sunk) if left else (L - sunk, L + deep)), z)
    for role, a, z0, b, z1 in parts:
        fill(role, PR._rect(a, z0, b, z1)), rect("F-OUTL" if role in ("roof", "plinth") else "F-OPNG", a, z0, b, z1)
    # Дээвэр, хоолой
    shapes, _, seams = _roof_shapes(plan, side)
    for s in shapes if g["kind"] != "form" else ():
        fill("roof", s)
        B.pl("F-OUTL", [P(*p) for p in s])
    gutter = g["kind"] == "hip" or (g["kind"] == "gable" and not gable) or g["kind"] == "form" and plan["roof"] == "mansard" and side in g["form"]["eaves"]
    pipes = []
    if gutter:
        zg = g["eave"]
        fill("frame", PR._rect(-g["over"], zg - 60, L + g["over"], zg + 60)), rect("F-OPNG", -g["over"], zg - 60, L + g["over"], zg + 60)
        if side in ("front", "back") or g["kind"] in ("gable", "form"):
            pipes = [(120.0, 220.0), (L - 220, L - 120)]
            for a, b in pipes:
                if any(o["u0"] < b + 60 and o["u1"] > a - 60 for o in ops):
                    continue
                fill("frame", PR._rect(a, -BASE + 150, b, zg - 60)), rect("F-OPNG", a, -BASE + 150, b, zg - 60)
    # Контур
    line("F-OUTL", 0, 0, 0, wt), line("F-OUTL", L, 0, L, wt)
    for r, q in flat[1:]:
        rect("F-OPNG", *q)
    line("F-GRND", -2900 if trees else -_reach(plan, side, True), -BASE, L + (2500 if trees else _reach(plan, side, False)), -BASE)
    # Материалын дугаар
    solid = [tuple(t[1:]) for t in parts if t[0] != "frame"]
    marks = _marks(B, plan, side, flat, ops, canopy + solid, shapes, gable, numbers or {}, P)
    # Материалын зураас
    _texture(B, plan, side, mats, flags, flat, ops, canopy + solid, pipes, marks, shapes, seams, gable, P)
    if dims:
        _dims(B, plan, side, ops, P)


def _marks(B, plan, side, flat, ops, canopy, shapes, gable, numbers, P):
    """Материалын дугаарыг гадаргуу дээр нь, багтахгүй бол заагчтай тавина. Зураас тавихгүй тэгш өнцөгтүүдийг буцаана."""
    if not numbers:
        return []
    L, r = _len(plan, side), B.h(2.3)
    busy = [(o["u0"] - 100, o["z0"] - 100, o["u1"] + 100, o["z1"] + 100) for o in ops] + [(a - 50, z0 - 50, b + 50, z1 + 50) for a, z0, b, z1 in canopy]
    out = []

    def put(role, c, at=None):
        if at:
            d = math.dist(c, at)
            B.line("F-IDEN", P(c[0] + (at[0] - c[0]) * r / d, c[1] + (at[1] - c[1]) * r / d), P(*at))
            B.circle("F-IDEN", P(*at), B.h(0.4))
        B.circle("F-IDEN", P(*c), r)
        B.text("F-IDEN", str(numbers[role]), P(*c), 2.5)
        out.append((c[0] - r, c[1] - r, c[0] + r, c[1] + r))
        busy.append(out[-1])

    def spot(q, others, near=None):
        n = 14
        best = None
        for i in range(n + 1):
            for j in range(n + 1):
                if q[2] - q[0] < 2.2 * r or q[3] - q[1] < 2.2 * r:
                    return None
                c = (q[0] + 1.1 * r + (q[2] - q[0] - 2.2 * r) * i / n, q[1] + 1.1 * r + (q[3] - q[1] - 2.2 * r) * j / n)
                box = (c[0] - r, c[1] - r, c[0] + r, c[1] + r)
                if any(_clip(box, b) for b in busy + others):
                    continue
                k = math.dist(c, near) if near else abs(i - n / 2) + abs(j - n * 0.6)
                if best is None or k < best[0]:
                    best = (k, c)
        return best and best[1]
    for role in ("wall", "accent", "trim"):
        if role not in numbers:
            continue
        for q in sorted([q for rr, q in flat if rr == role], key=lambda q: -(q[2] - q[0]) * (q[3] - q[1])):
            c = spot(q, [z for rr, z in flat if rr != role and rr != "wall"])
            if c:
                put(role, c)
                break
        else:
            q = next((q for rr, q in flat if rr == role), None)
            c = q and spot((0, 0, L, _wall_top(plan, side)), [z for rr, z in flat if rr != "wall"])
            if c:
                near = (min(max(c[0], q[0] + 30), q[2] - 30), min(max(c[1], q[1] + 30), q[3] - 30))
                put(role, c, near)
    if gable and "accent" in numbers and "gable" in look(plan)[2] and not any(rr == "accent" for rr, _ in flat):
        put("accent", (L / 2, top_z(plan) + roof_geo(plan)["rise"] * 0.35))
    zb = -BASE - B.h(3.6)
    put("plinth", (L * 0.72, zb), (L * 0.72 - B.h(2), -BASE / 2))
    big = max(shapes, key=lambda s: max(p[1] for p in s) - min(p[1] for p in s))
    if gable or plan["roof"] == "flat":
        m = ((big[0][0] + big[1][0]) / 2, (big[0][1] + big[2][1]) / 2) if gable else (L * 0.3, big[0][1] + 40)
        put("roof", (m[0] - B.h(5), m[1] + B.h(6)), m)
    else:
        put("roof", (L * 0.5 if plan["roof"] == "gable" else sum(p[0] for p in big) / len(big), min(p[1] for p in big) + (max(p[1] for p in big) - min(p[1] for p in big)) * 0.4))
    w = next((o for o in ops if o["type"] == "window" and (not o["win"] or o["win"]["hex"] == "%02X%02X%02X" % tuple(rgb(look(plan)[1]["frame"])))), None)     # өөр өнгийн рамыг цонхны хуудаст бичнэ
    c = w and spot((0, 0, L, _wall_top(plan, side)), [z for rr, z in flat if rr != "wall"] + [(0, 0, L, w["z0"] - B.h(6)), (0, w["z1"] + B.h(3), L, 1e6)], ((w["u0"] + w["u1"]) / 2, (w["z0"] + w["z1"]) / 2))
    if c:
        put("frame", c, (w["u0"] + 30 if c[0] < w["u0"] else w["u1"] - 30, min(max(c[1], w["z0"] + 100), w["z1"] - 100)))
    d = next((o for o in ops if o["type"] != "window"), None)
    if d:
        u = d["u0"] + min(500.0, (d["u1"] - d["u0"]) / 2)
        put("door", (u, d["z0"] + (d["z1"] - d["z0"]) * 0.6))
    return out


def _texture(B, plan, side, mats, flags, flat, ops, canopy, pipes, marks, shapes, seams, gable, P):
    sub = PR.jarvis_plan._subtract
    L = _len(plan, side)
    holes = [(o["u0"] - 50, o["z0"] - 40, o["u1"] + 50, o["z1"]) for o in ops] + list(canopy) + list(marks) + [(a, -BASE, b, 1e6) for a, b in pipes]

    def lines(q, tex, cuts):
        """q тэгш өнцөгтийг зураасаар дүүргэнэ, cuts нүхнүүдийг тойрно."""
        x0, z0, x1, z1 = q
        horiz = tex in ("brick", "stone", "panel")
        step = {"brick": 300.0, "stone": 300.0, "panel": 600.0, "batten": 150.0, "seam": 500.0}[tex]
        step = max(step, 1.4 * B.sc)
        lo, hi, a, b = (z0, z1, x0, x1) if horiz else (x0, x1, z0, z1)
        v = lo + step
        while v < hi - step * 0.3:
            cut = [((h[0], h[2]) if horiz else (h[1], h[3])) for h in cuts if ((h[1] < v < h[3]) if horiz else (h[0] < v < h[2]))]
            for s, e in sub(a, b, cut):
                if e - s > 60:
                    B.line("F-PATT", P(s, v) if horiz else P(v, s), P(e, v) if horiz else P(v, e))
            v += step
    for k, (role, q) in enumerate(flat):
        tex = KINDS[mats[role].split(":")[0]][1] if role != "glass" else ""
        if tex and role != "trim":
            lines(q, tex, holes + [z for j, (rr, z) in enumerate(flat) if j > k])
    if "ornament" in flags:           # алхан хээ: туузны дагуу тасралтгүй нэг шугам
        for role, q in flat:
            if role == "trim" and q[2] - q[0] > 900:
                n, z0, z1 = int((q[2] - q[0]) // 600), q[1] + 60, q[3] - 60
                s = (q[2] - q[0]) / n
                pts = []
                for i in range(n):
                    x = q[0] + i * s
                    pts += [(x + s * f, z0 if k == 0 else z1 if k == 2 else (z0 + z1) / 2) for f, k in
                            ((0.05, 0), (0.05, 2), (0.7, 2), (0.7, 1), (0.35, 1), (0.35, 0), (0.95, 0))]
                B.pl("F-PATT", [P(*p) for p in pts], closed=False)
    kind = KINDS[mats["plinth"].split(":")[0]][1]
    if kind in ("stone", "brick"):
        cuts = [((a + b) / 2 - 1200, (a + b) / 2 + 1200) for a, _, b, _ in canopy] + [(o["u0"] - 150, o["u1"] + 150) for o in ops if o["type"] == "garage"]
        for a, b in sub(0, L, cuts):
            n = max(1, int((b - a) / 600))
            for i in range(1, n):
                B.line("F-PATT", P(a + (b - a) * i / n, -BASE), P(a + (b - a) * i / n, 0))
    if seams and plan["roof"] != "flat" and KINDS[mats["roof"].split(":")[0]][1] == "seam":
        big = shapes[-1]
        z0, z1 = min(p[1] for p in big), max(p[1] for p in big)
        x0, x1 = min(p[0] for p in big), max(p[0] for p in big)
        n = max(2, int((x1 - x0) / max(500.0, 5 * B.sc)))
        for i in range(1, n):
            x = x0 + (x1 - x0) * i / n
            zt = z1
            if plan["roof"] == "hip":
                run = (min(plan["w"], plan["d"]) * 1000) / 2 + OVER
                zt = z0 + (z1 - z0) * min(1.0, min(x - x0, x1 - x) / run)
            for s, e in sub(z0, zt, [(h[1], h[3]) for h in marks if h[0] < x < h[2]]):
                if e - s > 60:
                    B.line("F-PATT", P(x, s), P(x, e))


def _chain(B, pts, horiz, base, off, P):
    """Нэг эгнээ хэмжээс. Багтахгүй богино хэсгийн тоог хажуугийн сул зайд гаргана."""
    pts = sorted(set(round(p, 1) for p in pts))
    segs = [(a, b) for a, b in zip(pts, pts[1:]) if b - a >= 10]
    wide = [B.h(len(f"{b - a:.0f}") * 1.55 + 0.4) for a, b in segs]
    at, taken = {}, []
    for k, (a, b) in enumerate(segs):
        if b - a >= wide[k]:
            at[k] = (a + b) / 2
            taken.append((at[k] - wide[k] / 2, at[k] + wide[k] / 2))
    for k, (a, b) in enumerate(segs):
        if k in at:
            continue
        w, g = wide[k], B.h(0.8)
        cands = [c for n in range(6) for c in ((a - g - w / 2 - n * w / 2, b + g + w / 2 + n * w / 2) if k < len(segs) / 2 else (b + g + w / 2 + n * w / 2, a - g - w / 2 - n * w / 2))]
        at[k] = next((u for u in cands if not any(u + w / 2 > t0 and u - w / 2 < t1 for t0, t1 in taken)), cands[0])
        taken.append((at[k] - w / 2, at[k] + w / 2))
    for k, (a, b) in enumerate(segs):
        u, moved = at[k], abs(at[k] - (a + b) / 2) > 1
        if horiz:
            B.dim(P(a, base), P(b, base), P((a + b) / 2, off), P(u, off + B.h(2.3)) if moved else None)
        else:
            B.dim(P(base, a), P(base, b), P(off, (a + b) / 2), P(off - B.h(2.3), u) if moved else None)


def _reach(plan, side, left):
    """Хананаас хажуу тийш хамгийн хол гарсан хийц (цухуйлт, саравч, гаражийн налуу зам), мм."""
    return max([roof_geo(plan)["over"] + 200] + [CANOPY_OUT + 200 if k == "door" else 3200 for k, lf, _ in _side_profile(plan, side) if lf == left] +
               [deep + 200 for _, lf, deep, _, _ in _decks(plan, side)[1] if lf == left])


def _fmt(z):
    return "±0.000" if abs(z) < 0.5 else f"{'+' if z > 0 else '-'}{abs(z) / 1000:.3f}"


def axes(plan, side):
    """[(u, тэмдэг)] гаднаас харсан дарааллаар; планы тэнхлэгтэй ижил."""
    xs, ys = PR.shared_axes(plan)
    L = _len(plan, side)
    got = [(x, str(k + 1)) for k, x in enumerate(xs)] if side in ("front", "back") else [
        (y, PR.AXIS_LETTERS[k % len(PR.AXIS_LETTERS)]) for k, y in enumerate(ys)]
    return sorted((L - u if _flip(side) else u, t) for u, t in got)


def name_of(plan, side):
    ax = axes(plan, side)
    return f"Фасад {ax[0][1]}-{ax[-1][1]} ({SIDE_MN[side]} тал)"


def _dims(B, plan, side, ops, P):
    L, g = _len(plan, side), roof_geo(plan)
    ax = axes(plan, side)
    zb = -BASE - B.h(7)
    row = sorted({0.0, L} | {v for o in ops if o["li"] == 0 for v in (o["u0"], o["u1"])})
    k = 0
    for pts in ([row] if len(row) > 2 else []) + [[u for u, _ in ax]]:
        _chain(B, pts, True, zb, zb - B.h(5 + 7 * k), P)
        k += 1
    end = zb - B.h(5 + 7 * k)
    for u, t in ax:
        B.line("A-GRID", P(u, -BASE - B.h(1)), P(u, end))
        PR._bubble(B, P(u, end - B.h(4)), t)
    # Өндрийн хэмжээс зүүн талд, түвшний тэмдэг баруун талд
    T, wt = top_z(plan), _wall_top(plan, side)
    zs = {-BASE, 0.0, T} | {li * plan["storey"] * 1000 for li in range(len(plan["levels"]))}
    zs |= {v for o in ops if o["type"] == "window" and not o["win"] for v in (o["z0"], o["z1"])}
    for v in (v for o in ops if o["win"] for v in (o["z0"], o["z1"])):        # бичвэр багтахгүй ойрхон түвшнийг алгасна, цонхны хуудаст бий
        if all(abs(v - q) >= 500 for q in zs):
            zs.add(v)
    x = -_reach(plan, side, True) - B.h(1)
    _chain(B, zs, False, x, x - B.h(5), P)
    _chain(B, {-BASE, 0.0, wt, g["top"]}, False, x, x - B.h(12), P)
    marks = [0.0] + [li * plan["storey"] * 1000 for li in range(1, len(plan["levels"]))] + [wt, g["top"]]
    x0 = L + _reach(plan, side, False)
    xr, last = x0 + B.h(3), -1e9
    for z in sorted(marks):
        if z - last >= B.h(5.5) and (z == g["top"] or g["top"] - z >= B.h(5.5)):
            last = z
            B.line("A-ANNO-SYMB", P(x0, z), P(xr + B.h(1.5), z))
            PR._level(B, P(xr, z), _fmt(z))
    z, q = -BASE, B.h(2.5)           # газрын түвшин: тэмдэг нь доошоо, ±0.000-тай давхцахгүй
    B.line("A-ANNO-SYMB", P(x0, z), P(xr + B.h(1.5), z))
    B.pl("A-ANNO-SYMB", [P(xr, z), P(xr - q / 2, z - q * 0.87), P(xr + q / 2, z - q * 0.87)])
    B.line("A-ANNO-SYMB", P(xr - q / 2, z - q * 0.87), P(xr + B.h(13), z - q * 0.87))
    B.text("A-ANNO-SYMB", _fmt(z), P(xr + B.h(6.5), z - q * 0.87 - B.h(2)), 2.5)


# ---------- Дүн ----------
def quantities(plan):
    """[(үүрэг, хэмжигдэхүүн, утга)] гадна өнгөлгөөний тоо хэмжээ (нүх хассан)."""
    W, D, g = plan["w"] * 1000, plan["d"] * 1000, roof_geo(plan)
    _, _, flags = look(plan)
    area = {r: 0.0 for r in ROLES}
    glass = 0.0
    for side in ORDER:
        L, wt = _len(plan, side), _wall_top(plan, side)
        ops, zs = openings(plan, side), zones(plan, side)
        full = L * (wt if g["kind"] == "flat" else top_z(plan))
        cover = 0.0
        for role, a, z0, b, z1 in zs:
            q = _clip((a, z0, b, z1), (0, 0, L, top_z(plan)))
            if not q:
                continue
            s = (q[2] - q[0]) * (q[3] - q[1]) - sum((h[2] - h[0]) * (h[3] - h[1]) for o in ops for h in [_clip(q, (o["u0"], o["z0"], o["u1"], o["z1"]))] if h)
            if role == "glass":
                glass += s * 1.0
            else:
                area[role] += s
            cover += s
        holes = sum((o["u1"] - o["u0"]) * (o["z1"] - o["z0"]) for o in ops)
        glass += sum((o["u1"] - o["u0"]) * (o["z1"] - o["z0"]) for o in ops if o["type"] == "window" or o["deck"])
        area["door"] += sum((o["u1"] - o["u0"]) * (o["z1"] - o["z0"]) for o in ops if o["type"] != "window" and not o["deck"])
        area["wall"] += full - cover - holes
        if g["kind"] == "gable" and (side in ("front", "back")) != (g["along"] == "x"):
            area["accent" if "gable" in flags else "wall"] += L * g["rise"] / 2
    area["plinth"] = 2 * (W + D) * BASE
    o = g["over"]
    if g["kind"] == "form":
        f = g["form"]
        up = sum(FM.plane_area([p for p in pts]) for _, pts in f["gables"]) + sum((q["b"] - q["a"]) * (q["z1"] - q["z0"]) for q in FM.dormers(plan))
        holes = sum((q["u1"] - q["u0"]) * (q["z1"] - q["z0"]) for sd in ORDER for q in openings(plan, sd)) / 1e6
        area["wall"] = max(0.0, (FM.perimeter(plan) * f["base"] + up - holes) * 1e6 - area["accent"] - area["trim"])
        area["plinth"], area["roof"] = FM.perimeter(plan) * BASE * 1000, FM.roof_area(plan) * 1e6
        return {r: a / 1e6 for r, a in area.items()}, glass / 1e6
    flat = (W + 2 * o) * (D + 2 * o)
    area["roof"] = flat if g["kind"] == "flat" else flat * math.hypot(1, g["slope"])
    return {r: a / 1e6 for r, a in area.items()}, glass / 1e6


def glazing(plan):
    """{тал: шилтэй талбай / ханын талбай}."""
    out = {}
    for side in ORDER:
        s = sum((o["u1"] - o["u0"]) * (o["z1"] - o["z0"]) for o in openings(plan, side) if o["type"] == "window")
        out[side] = s / (_len(plan, side) * top_z(plan))
    return out


def used_roles(plan):
    area, _ = quantities(plan)
    return [r for r in ROLES if r == "frame" or area.get(r, 0) > 0.05]


def _table(B, plan, x, y, numbers, swatch=False):
    _, mats, _ = look(plan)
    area, glass = quantities(plan)
    rows = []
    for r in used_roles(plan):
        name = "Мембран, метал малгай" if r == "roof" and plan["roof"] == "flat" else mat_name(mats[r])
        rows.append((str(numbers[r]), ROLE_MN[r], name, "-" if r == "frame" else f"{area[r]:.1f}"))
    rows.append(("", "Цонх", "Шилэн багц", f"{glass:.1f}"))
    cols = [("№", 8), ("Хэсэг", 48), ("Материал, өнгө", 56), ("м²", 14)]
    if swatch:
        cols.append(("Өнгө", 16))
        rows = [r + ("",) for r in rows]
    bottom = PR._table(B, x, y, "Гадна өнгөлгөөний материал", cols, rows)
    if swatch:
        x0 = x + B.h(sum(w for _, w in cols[:-1]))
        for k, r in enumerate(used_roles(plan) + ["glass"]):
            z = y - B.h(7) * (k + 1)
            n = ROLE_LAYER[r]
            B.pl(n, PR._rect(x0 + B.h(1.5), z - B.h(6), x0 + B.h(14.5), z - B.h(1)), hatch=(n, "SOLID", 1))
    return bottom


def _title(B, s, x, y, h=4.0):
    B.text("A-ANNO-TEXT", s, (x, y), h)
    w = B.h(len(s) * h * 0.33)
    B.line("A-ANNO-TEXT", (x - w, y - B.h(3.4)), (x + w, y - B.h(3.4)))


def _fits(B, sc):
    bb = PR._bbox(B.ops)
    return (bb[2] - bb[0]) / sc <= PR.VIEW[2] - PR.VIEW[0] - 6 and (bb[3] - bb[1]) / sc <= PR.VIEW[3] - PR.VIEW[1] - 4


def _line_sheet(plan, sides, sc, x0, numbers, table):
    """Хоёр талын фасад нэг хуудсанд."""
    B, x = PR.Builder(sc), x0
    low = 0.0
    for side in sides:
        C = PR.Builder(sc)
        draw_face(C, plan, side, 0, 0, numbers=numbers)
        bb = PR._bbox(C.ops)
        dx = x - bb[0]
        B.ops += PR._shift(C.ops, dx)
        _title(B, f"{name_of(plan, side)}  М 1:{sc}", dx + _len(plan, side) / 2, bb[1] - B.h(7))
        low = min(low, bb[1] - B.h(11))
        x = dx + bb[2] + B.h(9)
    if table:
        _table(B, plan, x0 + B.h(10), low - B.h(9), numbers)
    return B


def _color_sheet(plan, sc, x0, numbers):
    """4 фасад өнгөтэй, материалын дээжтэй."""
    B, x, g = PR.Builder(sc), x0, roof_geo(plan)
    up = g["top"] + BASE + B.h(17)
    wl = max(_len(plan, "front"), _len(plan, "back")) + 6000
    for k, side in enumerate(ORDER):
        col, row = k % 2, k // 2
        ox, oz = x0 + 3200 + col * wl, -row * up
        draw_face(B, plan, side, ox, oz, color=True, dims=False, trees=True)
        _title(B, name_of(plan, side), ox + _len(plan, side) / 2, oz - BASE - B.h(6), 3.5)
    tx = x0 + wl + _len(plan, "right") + 5900 + B.h(3)
    low = _table(B, plan, tx, g["top"] - B.h(6), numbers, swatch=True)
    style = look(plan)[0]
    notes = [f"Хэв маяг: {STYLES[style][0]}", "Өнгө зөвхөн харьцуулах зориулалттай: захиалахын", "өмнө RAL/NCS дээжээр баталгаажуулна.",
             "Дулаалга, бэхэлгээний зангилааг ажлын зурагт гаргана."]
    for i, t in enumerate(notes):
        B.text("A-ANNO-TABL", t, (tx, low - B.h(7 + 5 * i)), 2.5, align="l")
    return B


def _roof_sheet(plan, sc, x0):
    B, g = PR.Builder(sc), roof_geo(plan)
    W, D, o = plan["w"] * 1000, plan["d"] * 1000, g["over"]

    def P(x, y):
        return (x0 + x, y)
    e = o or 60.0
    form = g.get("form")
    if form and plan.get("yards"):
        ring = [(x * 1000, y * 1000) for x, y in FM.outline(plan)]
        B.pl("F-OUTL", [P(*p) for p in FM.inset(ring, -e)]), B.pl("F-PATT", [P(*p) for p in ring])
    else:
        B.pl("F-OUTL", [P(*p) for p in PR._rect(-e, -e, W + e, D + e)])
        B.pl("F-PATT", [P(*p) for p in PR._rect(0, 0, W, D)])
    pct, deg = g["slope"] * 100, math.degrees(math.atan(g["slope"]))
    mark = f"i={pct:.0f}%" + ("" if g["kind"] == "flat" else f" ({deg:.0f}°)")
    seams, arrows, pipes = [], [], []
    mx, my = W / 2, D / 2
    if plan["roof"] == "mansard":
        mark = f"{FM.STEEP:.0f}°/{FM.UPPER:.0f}°"
    if form:
        for a, b in form["ridges"] + form["breaks"] + form["valleys"] + form["hips"]:
            B.line("F-OUTL", P(a[0] * 1000, a[1] * 1000), P(b[0] * 1000, b[1] * 1000))
        for x, y, w, d, along, plain in FM.wings(plan):
            x, y, w, d = (v * 1000 for v in (x, y, w, d))
            if along == "x":
                cx = x + w * (0.5 if not plan.get("yards") else 0.42)
                if form["hips"]:
                    arrows += [((x + d * 0.3, y + d / 2), (x + 300, y + d / 2)), ((x + w - d * 0.3, y + d / 2), (x + w - 300, y + d / 2))]
                arrows += [((cx, y + d / 2 - 500), (cx, y + 400)), ((cx, y + d / 2 + 500), (cx, y + d - 400))]
            else:
                cy = y + (d * 0.3 if "back" in plain else d * 0.7 if "front" in plain else d / 2)
                arrows += [((x + w / 2 - 300, cy), (x + 300, cy)), ((x + w / 2 + 300, cy), (x + w - 300, cy))]
        ring = FM.inset(FM.outline(plan), -(o - 60) / 1000)
        if plan["roof"] != "aframe":
            pipes = [(a * 1000, b * 1000) for a, b in ring]
    elif g["kind"] == "gable":
        if g["along"] == "x":
            B.line("F-OUTL", P(-o, my), P(W + o, my))
            arrows = [((mx, my - 700), (mx, 500)), ((mx, my + 700), (mx, D - 500))]
            pipes = [(170, -o + 60), (W - 170, -o + 60), (170, D + o - 60), (W - 170, D + o - 60)]
            seams = [((x, -o), (x, D + o)) for x in _steps(-o, W + o)]
        else:
            B.line("F-OUTL", P(mx, -o), P(mx, D + o))
            arrows = [((mx - 700, my), (500, my)), ((mx + 700, my), (W - 500, my))]
            pipes = [(-o + 60, 170), (-o + 60, D - 170), (W + o - 60, 170), (W + o - 60, D - 170)]
            seams = [((-o, y), (W + o, y)) for y in _steps(-o, D + o)]
    elif g["kind"] == "hip":
        run = min(W, D) / 2 + o
        r0, r1 = ((-o + run, my), (W + o - run, my)) if g["along"] == "x" else ((mx, -o + run), (mx, D + o - run))
        corners = [((-o, -o), r0), ((W + o, D + o), r1), ((-o, D + o), r0 if g["along"] == "x" else r1), ((W + o, -o), r1 if g["along"] == "x" else r0)]
        if math.dist(r0, r1) > 1:
            B.line("F-OUTL", P(*r0), P(*r1))
        for a, b in corners:
            B.line("F-OUTL", P(*a), P(*b))
        k = run * 0.35
        arrows = [((mx, my - k), (mx, 300)), ((mx, my + k), (mx, D - 300)), ((run * 0.6, my), (200, my)), ((W - run * 0.6, my), (W - 200, my))]
        pipes = [(170, -o + 60), (W - 170, -o + 60), (170, D + o - 60), (W - 170, D + o - 60)]
    else:
        B.pl("F-OPNG", [P(*p) for p in PR._rect(250, 250, W - 250, D - 250)])
        pipes = [(W * 0.25, my), (W * 0.75, my)]
        B.line("F-OPNG", P(mx, 250), P(mx, D - 250))
        for c in pipes:
            for a in ((250 if c[0] < mx else mx, 250), (250 if c[0] < mx else mx, D - 250), (mx if c[0] < mx else W - 250, 250), (mx if c[0] < mx else W - 250, D - 250)):
                B.line("F-PATT", P(*a), P(*c))
        arrows = [((c[0], 900), (c[0], my - 700)) for c in pipes] + [((c[0], D - 900), (c[0], my + 700)) for c in pipes]
    cut = [(a[0] + B.h(0.5), (a[1] + b[1]) / 2 - B.h(2), a[0] + B.h(22), (a[1] + b[1]) / 2 + B.h(2)) if abs(a[0] - b[0]) < 1 else
           ((a[0] + b[0]) / 2 - B.h(11), a[1] + B.h(0.5), (a[0] + b[0]) / 2 + B.h(11), a[1] + B.h(4.5)) for a, b in arrows]
    for a, b in seams:            # налуугийн бичиг дээгүүр зураас гарахгүй
        v = a[0] == b[0]
        for s, t in PR.jarvis_plan._subtract(a[1] if v else a[0], b[1] if v else b[0], [(q[1], q[3]) if v else (q[0], q[2]) for q in cut if (q[0] < a[0] < q[2] if v else q[1] < a[1] < q[3])]):
            B.line("F-PATT", P(a[0], s) if v else P(s, a[1]), P(a[0], t) if v else P(t, a[1]))
    for a, b in arrows:
        d = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
        s = B.h(2)
        B.line("F-OPNG", P(*a), P(*b))
        B.pl("F-OPNG", [P(b[0] - ux * s - uy * s / 2, b[1] - uy * s + ux * s / 2), P(*b), P(b[0] - ux * s + uy * s / 2, b[1] - uy * s - ux * s / 2)], closed=False)
        if abs(ux) < 0.5:
            B.text("F-IDEN", mark, P(a[0] + B.h(1.5), (a[1] + b[1]) / 2), 2.5, align="l")
        else:
            B.text("F-IDEN", mark, P((a[0] + b[0]) / 2, a[1] + B.h(2.5)), 2.5)
    for c in pipes:
        B.circle("F-OPNG", P(*c), 70)
        B.circle("F-OPNG", P(*c), 110)
    caps = []
    for o_ in entries(plan) if not portal(plan) else ():          # орох хаалганы саравч
        c, w = (o_["pos"] + o_["width"] / 2) * 1000, 1300
        q = {"front": (c - w, -CANOPY_OUT, c + w, -e), "back": (c - w, D + e, c + w, D + CANOPY_OUT),
             "left": (-CANOPY_OUT, c - w, -e, c + w), "right": (W + e, c - w, W + CANOPY_OUT, c + w)}[o_["side"]]
        k = FM.wall_at(plan, o_["side"], c / 1000) * 1000        # хонхор хашаан дахь орц
        if k:
            lo_, hi_ = next((a * 1000, b * 1000) for a, b, _ in FM.segments(plan, o_["side"]) if a <= c / 1000 <= b)
            dx, dy = {"front": (0, k), "back": (0, -k), "left": (k, 0), "right": (-k, 0)}[o_["side"]]
            q = (q[0] + dx, q[1] + dy, q[2] + dx, q[3] + dy)
            q = (max(q[0], lo_ + e * (lo_ > 1)), q[1], min(q[2], hi_ - e * (hi_ < W - 1)), q[3]) if dy else q
        B.pl("F-OPNG", [P(*p) for p in PR._rect(*q)])
        caps.append(q)
        B.text("F-IDEN", "Саравч", P((q[0] + q[2]) / 2, (q[1] + q[3]) / 2), 2.5 if o_["side"] in ("front", "back") else 1.8)
    for q in plan.get("decks") or []:       # террасын хучлага, тагт
        a, b, r = q["pos"] * 1000, (q["pos"] + q["width"]) * 1000, (q["depth"] - FM.wall_at(plan, q["side"], q["pos"] + q["width"] / 2)) * 1000
        if r - e < B.h(3):
            continue
        q_ = {"front": (a, -r, b, -e), "back": (a, D + e, b, D + r), "left": (-r, a, -e, b), "right": (W + e, a, W + r, b)}[q["side"]]
        if not any(_clip(q_, c) for c in caps):
            B.pl("F-OPNG", [P(*p) for p in PR._rect(*q_)])
            B.text("F-IDEN", "Террасын хучлага" if q["kind"] == "terrace" else "Тагт", P((q_[0] + q_[2]) / 2, (q_[1] + q_[3]) / 2), 2.5 if q["side"] in ("front", "back") else 1.8)
    # Тэнхлэг, хэмжээс
    xs, ys = PR.shared_axes(plan)
    out = max([CANOPY_OUT if any(q["side"] in ("front", "left") for q in entries(plan)) else e] +
              [q["depth"] * 1000 for q in plan.get("decks") or [] if q["side"] in ("front", "left")])
    lo = -out - B.h(4)
    _chain(B, xs, True, lo, lo - B.h(5), P), _chain(B, [-e, 0, W, W + e], True, lo, lo - B.h(12), P)
    _chain(B, ys, False, lo, lo - B.h(5), P), _chain(B, [-e, 0, D, D + e], False, lo, lo - B.h(12), P)
    for k, x in enumerate(xs):
        B.line("A-GRID", P(x, lo + B.h(1)), P(x, lo - B.h(16)))
        PR._bubble(B, P(x, lo - B.h(20)), str(k + 1))
    for k, y in enumerate(ys):
        B.line("A-GRID", P(lo + B.h(1), y), P(lo - B.h(16), y))
        PR._bubble(B, P(lo - B.h(20), y), PR.AXIS_LETTERS[k % len(PR.AXIS_LETTERS)])
    _title(B, f"Дээврийн план  М 1:{sc}", x0 + mx, lo - B.h(31), 5.0)
    # Дээврийн үзүүлэлт
    area, _ = quantities(plan)
    _, mats, _ = look(plan)
    kind = {"form": {"mansard": "Мансард, хоёр хугаралттай", "aframe": "A-frame, газар хүртэл налуу"}.get(plan["roof"], "Дөрвөн налуу, фронтонтой (ендовтой)" if form and form["hips"] else "Хоёр налуу, жигүүртэй (ендовтой)"), "gable": "Хоёр талдаа налуу", "hip": "Дөрвөн талдаа налуу", "flat": "Хавтгай, цухуйсан ирмэгтэй" if o else "Хавтгай, парапеттай"}[g["kind"]]
    gut = {"form": sum(math.dist(a, b) for a, b in form["eaveline"]) * 1000 if form and plan["roof"] != "aframe" else 0, "gable": 2 * ((W if g["along"] == "x" else D) + 2 * o), "hip": 2 * (W + D + 4 * o), "flat": 0}[g["kind"]] / 1000
    rows = [("Хэлбэр", kind), ("Өнгөлгөө", "Ус тусгаарлах мембран" if g["kind"] == "flat" else COLORS[mats["roof"].partition(":")[2]][0] if clean(plan.get("facade")).get("cover") in ("clay", "shingle") else mat_name(mats["roof"])),
            ("Хучилт", cover_text(plan)), ("Налуу", mark.replace("i=", "")), ("Дээврийн гадаргуу", f"{area['roof']:.1f} м²"), ("Дээд түвшин", _fmt(g["top"])),
            ("Цухуйлт", f"{o:.0f} мм" if o else "байхгүй")]
    rows = [q for q in rows if q[1]]
    rows += [("Ус зайлуулах ховил", f"{gut:.1f} м")] if gut else []
    if plan["roof"] != "aframe":
        rows += [("Босоо хоолой" if gut else "Ус хүлээн авах цорго", f"{len(pipes)} ш")]
    y = PR._table(B, x0 + W + e + B.h(24), D + e, "Дээврийн үзүүлэлт", [("Үзүүлэлт", 46), ("Утга", 58)], rows)
    for i, t in enumerate(["Дээврийн даацын хийц, цасны ачааллыг", "конструкторын тооцоогоор батална.", "Цасны хориг, салхивчийн нүхийг ажлын зурагт гаргана."]):
        B.text("A-ANNO-TABL", t, (x0 + W + e + B.h(24), y - B.h(6 + 5 * i)), 2.5, align="l")
    return B


def cover_text(plan):
    """Планд бичих дээврийн хучилт: сонгосон нь, эсвэл хэлбэрт нь тохирох санал. Хавтгай дээвэрт хоосон."""
    if roof_geo(plan)["kind"] == "flat":
        return ""
    R, key = jarvis_roofing(), clean(plan.get("facade")).get("cover")
    return R.cover_name(key) if key else R.COVERS[R.from_plan(plan)["cover"]][0] + " (санал)"


def _steps(a, b, step=600.0):
    n = max(1, int((b - a) / step))
    return [a + (b - a) * i / n for i in range(1, n)]


def sheets(plan, x0=0.0):
    """[(гарчиг, Builder, масштаб)]"""
    numbers = {r: i + 1 for i, r in enumerate(used_roles(plan))}
    out = []

    def add(title, make):
        nonlocal x0
        for sc in SCALES:
            B = make(sc, x0)
            if _fits(B, sc):
                break
        out.append((title, B, sc))
        x0 = max(PR._bbox(B.ops)[2], x0 + (PR.VIEW[2] - PR.VIEW[0]) * sc) + 15000 + (PR.VIEW[2] - PR.VIEW[0]) * sc / 2

    def pair(sides):
        def make(sc, x):
            B = _line_sheet(plan, sides, sc, x, numbers, True)
            return B if _fits(B, sc) else _line_sheet(plan, sides, sc, x, numbers, False)
        return make
    short = [name_of(plan, s).split(" (")[0].replace("Фасад ", "") for s in ORDER]
    add(f"Фасад {short[0]}, {short[1]}", pair(("front", "right")))
    add(f"Фасад {short[2]}, {short[3]}", pair(("back", "left")))
    add("Өнгөт фасад, материал", lambda sc, x: _color_sheet(plan, sc, x, numbers))
    add("Дээврийн план", lambda sc, x: _roof_sheet(plan, sc, x))
    return out


def _head(plan, side, o):
    """Нүхний дээр байх дээд өндөр: хананы ирмэг, мансардын люкарн, фронтоны налуу."""
    g = roof_geo(plan)
    if g["kind"] != "form":
        return _wall_top(plan, side)
    if any(a <= o["u0"] and o["u1"] <= b and z1 >= o["z1"] for a, _, b, z1 in _dormers(plan, side)[0]):
        return 1e9
    best = _wall_top(plan, side)
    for role, pts, _ in _form_faces(plan, side):
        if role == "wall" and min(u for u, _ in pts) <= o["u0"] and max(u for u, _ in pts) >= o["u1"]:
            line = [(p, q) for p, q in zip(pts, pts[1:]) if abs(p[0] - q[0]) > 1]
            m = min(max(p[1] + (q[1] - p[1]) * (u - p[0]) / (q[0] - p[0]) for p, q in line if min(p[0], q[0]) <= u <= max(p[0], q[0])) for u in (o["u0"], o["u1"]))
            best = max(best, m)
    return best


def checks(plan):
    rows = []
    up = [(li, o, s) for s in (ORDER if plan.get("form") != "villa" else ORDER[1:]) for li in range(1, len(plan["levels"])) for o in openings(plan, s) if o["type"] == "window" and o["li"] == li]
    if up:
        low = {(s, li): [o for o in openings(plan, s) if o["li"] == li] for s in ORDER for li in range(len(plan["levels"]))}
        off = [s for li, o, s in up if low[(s, li - 1)] and not any(abs(o["u0"] + o["u1"] - q["u0"] - q["u1"]) < 200 for q in low[(s, li - 1)])]
        rows.append(("warn" if off else "pass", "Дээд, доод давхрын цонх нэг босоо тэнхлэгт",
                     f"{len(up) - len(off)}/{len(up)}" + (f", {', '.join(sorted({SIDE_MN[s] for s in off}))} талд зөрсөн. Засах: \"fasadiin tsonhiig tegshle\"" if off else "")))
    blank = [SIDE_MN[s] for s, v in glazing(plan).items() if v < 0.03 and not (plan["roof"] == "aframe" and s in ("left", "right"))]
    rows.append(("warn" if blank else "pass", "Цонхгүй бүтэн хана алга", f"{', '.join(blank)} тал бараг цонхгүй" if blank else "4 талдаа цонхтой"))
    bad = [o for s in ORDER for o in openings(plan, s) if o["z1"] > _head(plan, s, o) + 1]
    rows.append(("fail" if bad else "pass", "Цонх, хаалга дээврийн цухуйлтын доор багтсан", f"{len(bad)} нүх гарсан" if bad else "багтсан"))
    return rows


def append(res, plan, project="", author="JARVIS"):
    """Иж бүрдэлд фасад, дээврийн хуудсуудыг нэмнэ."""
    import jarvis_elev as EL
    res["rgb"] = dict(res.get("rgb") or {}, **_palette(look(plan)[1], rims(plan)))
    made = sheets(plan, EL.right_edge(res) + 15000)
    bad, ops = [], []
    for title, B, sc in made:
        B.ops.sort(key=lambda o: RANK.get(o[1], 99))
        bb = PR._bbox(B.ops)
        info = {"project": project, "sheet_title": title, "scale": f"1:{sc}", "sheet": "1/1", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        clean_ = re.sub(r"[^\w \-]", "", title)
        res["sheets"].append({"name": f"{len(res['sheets']) + 1:02d} {clean_}"[:31], "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), "sc": sc,
                              "paper": PR.title_block(info), "bbox": bb, "ops": B.ops, "scale": f"1:{sc}", "facade": True})
        ops += B.ops
        bad += PR.text_overlaps(B.ops)
    # Дүүргэлт нь шугамын доор орохын тулд давхаргын дарааллаар (AutoCAD-д зурах дараалал = давхаргын анхны дараалал)
    res["model"] = res["model"] + sorted(ops, key=lambda o: RANK.get(o[1], 99))
    EL.renumber(res)
    res["checks"] += checks(plan)
    res["checks"].append(("warn" if bad else "pass", "Фасад, дээврийн хуудас", f"{len(made)} хуудас" + (f", {len(bad)} бичиг ойрхон ({', '.join(bad[:2])})" if bad else "")))
    res["facades"] = len(made)
    return res


# ---------- Цонхны зохицол (планыг өөрчилнө) ----------
def compose(plan):
    """Дээд давхрын цонхыг доод цонх, хаалганы голтой тэгшилж, доороо цонхтой хоосон хэсэгт цонх нэмнэ.
    Өрөөний хил, булангийн зайг баримтална. (шинэ план, тэмдэглэл)"""
    import copy
    JP = PR.jarvis_plan
    p = copy.deepcopy(plan)
    if p.get("purpose", "house") not in HOMES or len(p["levels"]) < 2:
        return p, []
    W, D, moved, added = p["w"], p["d"], 0, []
    for li in range(1, len(p["levels"])):
        lv, below = p["levels"][li], p["levels"][li - 1]
        for side in ORDER if p.get("form") != "villa" else ORDER[1:]:        # виллагийн урд талыг төлөвлөгч нь тагттай нь зохиосон
            length = W if side in ("front", "back") else D
            segs = [(r, max(a + 0.15, 0.6), min(b - 0.15, length - 0.6)) for r in lv["rooms"] for s, a, b in JP._outer_sides(r, W, D) if s == side]
            here = [o for o in lv["openings"] if o["side"] == side]
            low = sorted((o["pos"] + o["width"] / 2, o["width"], o["type"]) for o in below["openings"] if o["side"] == side)
            free = list(low)

            def ok(o, pos, w):
                return all(pos >= q["pos"] + q["width"] + 0.4 or pos + w <= q["pos"] - 0.4 for q in here if q is not o)
            for o in sorted(here, key=lambda o: min([abs(c - o["pos"] - o["width"] / 2) for c, _, _ in low] or [9])):
                mid = o["pos"] + o["width"] / 2
                seg = next(((a, b) for _, a, b in segs if a - 0.2 <= mid <= b + 0.2), None)
                if o["type"] != "window" or not seg:
                    continue
                for t in sorted(free, key=lambda t: abs(t[0] - mid)):
                    pos = round(t[0] - o["width"] / 2, 2)
                    if abs(t[0] - mid) <= 1.8 and pos >= seg[0] - 1e-6 and pos + o["width"] <= seg[1] + 1e-6 and ok(o, pos, o["width"]):
                        moved += abs(pos - o["pos"]) > 0.02
                        o["pos"] = pos
                        free.remove(t)
                        break
            for c, w, kind in free:
                if kind != "window":
                    continue
                for r, a, b in segs:
                    if not a <= c <= b or any(o["pos"] < b and o["pos"] + o["width"] > a for o in here):
                        continue
                    wdt = round(min(0.9 if JP._kind(r["name"]) == "wet" else 1.5, w, 2 * (c - a), 2 * (b - c)), 2)
                    pos = round(c - wdt / 2, 2)
                    if wdt >= 0.6 and ok(None, pos, wdt):
                        o = {"type": "window", "side": side, "pos": pos, "width": wdt}
                        lv["openings"].append(o)
                        here.append(o)
                        added.append(f"{li + 1}-р давхрын {r['name']}")
    notes = ([f"фасад дээр {moved} цонхыг доод давхрынхтай нь тэгшиллээ"] if moved else []) + (
        [f"фасадын хоосон хэсэгт цонх нэмлээ: {', '.join(added)}"] if added else [])
    return glaze(p), notes


def glaze(plan):
    """Өндөр шилэн орох хэсэг сонгосон бол орох хаалганы дээрх цонхыг голлуулж өргөсгөнө (өрөөний хил дотор)."""
    lv = plan["levels"]
    door = next((o for o in entries(plan) if o["side"] == "front"), None)
    if "glazed" not in look(plan)[2] or len(lv) < 2 or not door:
        return plan
    c = door["pos"] + door["width"] / 2
    room = next(((max(a + 0.2, 0.6), min(b - 0.2, plan["w"] - 0.6)) for r in lv[1]["rooms"] for s, a, b in PR.jarvis_plan._outer_sides(r, plan["w"], plan["d"])
                 if s == "front" and a <= c <= b), None)
    if not room:
        return plan
    w = next((o for o in lv[1]["openings"] if o["type"] == "window" and o["side"] == "front" and abs(o["pos"] + o["width"] / 2 - c) < 1.8 and room[0] - 0.2 <= o["pos"] + o["width"] / 2 <= room[1] + 0.2), None)
    others = [o for o in lv[1]["openings"] if o is not w and o["side"] == "front"]
    a, b = max([room[0]] + [o["pos"] + o["width"] + 0.4 for o in others if o["pos"] < c]), min([room[1]] + [o["pos"] - 0.4 for o in others if o["pos"] >= c])
    width = round(min(2.4, 2 * (c - a), 2 * (b - c)), 2)
    if width >= max(1.2, w["width"] - 0.4 if w else 0):
        if w is None:
            w = {"type": "window", "side": "front"}
            lv[1]["openings"].append(w)
        w["pos"], w["width"] = round(c - width / 2, 2), width
    return plan


# ---------- 3D рендерт ----------
def scene3d(plan):
    """jarvis_archviz-д өгөх гадна талын өгөгдөл (метр): өнгө, материалын төрөл, онцлох бүс. Планы координатаар (гаднаас харснаар биш)."""
    style, mats, flags = look(plan)
    out = {"style": style, "eaves": roof_geo(plan)["over"] / 1000 if plan["roof"] == "flat" else 0, "gable": "gable" in flags, "win": [SILL / 1000, win_h(plan) / 1000], "zones": [],
           "mats": {r: {"rgb": [round((v / 255) ** 2.2, 4) for v in rgb(k)], "tex": KINDS[k.split(":")[0]][1]} for r, k in mats.items()}}
    top = _wall_top
    for side in ORDER:
        L = _len(plan, side)
        for role, a, z0, b, z1 in zones(plan, side):
            q = _clip((a, z0, b, z1), (0, 0, L, top(plan, side)))
            if q:
                a, b = (L - q[2], L - q[0]) if _flip(side) else (q[0], q[2])
                for s0, s1, _ in FM.segments(plan, side):           # хонхор хашаатай тал: ханын хэсэг бүрт тусад нь
                    u, v = max(a / 1000, s0), min(b / 1000, s1)
                    if v - u > 0.02:
                        out["zones"].append([side, role] + [round(e, 3) for e in (u, q[1] / 1000, v, q[3] / 1000)])
    if FM.custom(plan):
        out["form"] = FM.scene(plan, plan["wall"])
    gate = portal(plan)
    if gate:
        out["portal"] = {k: gate[k] for k in ("ring", "band", "out", "c", "half", "r", "spring")}
    if lanterns(plan):
        out["lanterns"] = [list(q) for q in lanterns(plan)]
    if "bars" in flags:
        out["bars"] = True
    out["looks"] = [[li, k, WN.scene(s)] for li, lv in enumerate(plan["levels"]) for k, o in enumerate(lv["openings"]) for s in [WN.at(plan, li, o)] if s]
    return out


# ---------- Хүсэлт ----------
WORDS = ["фасад", "fasad", "facade", "fassad", "гадна төл", "гадна тол", "gadna tol", "gadna tul", "гадна тал", "gadna tal", "гадна өнг", "гадна онг", "gadna ong", "gadna ung",
         "гадна зур", "gadna zur", "гадна хан", "gadna han", "гадна мат", "gadna mat", "гадна диз", "gadna diz", "гадна зас", "gadna zas",
         "гадна хаалг", "gadna haalg", "цонхны хүрээ", "tsonhnii huree", "tsonhny huree", "цоколь", "цокол", "tsokol"]
SHOW = ["фасад", "fasad", "facade", "fassad", "гадна төл", "gadna tol", "gadna tul", "гадна тал", "gadna tal", "гадна зур", "gadna zur"]
DRAW = ["зур", "zur", "гарга", "garga", "хий", "hii", "нэм", "nem", "харуул", "haruul", "draw"]
ROLE_WORDS = [("roof", ["дээвр", "дээвэр", "deevr", "deever", "devr", "дээврийн"]), ("plinth", ["цокол", "tsokol", "суурь", "suuri", "суурийн"]),
              ("frame", ["цонхны", "tsonhn", "tsonhnii", "хүрээ", "huree", "саравч", "saravch"]), ("door", ["хаалг", "haalg"]),
              ("accent", ["онцлох", "ontsloh", "акцент", "accent"]), ("trim", ["тууз", "tuuz", "хүрээлэл", "хээ", "hee!"]),
              ("wall", ["хана", "hana", "ханын", "haniin", "ханыг", "haniig", "фасад", "fasad", "facade", "гадна", "gadna"])]
VERBS = ["болго", "bolgo", "соль", "сольё", "soli", "solij", "өөрчил", "oorchil", "uurchil", "хий", "hii", "оруул", "oruul", "будаж", "budaj", "буд!", "bud!"]
ALIGN = ["тэгшил", "тэгшл", "tegshl", "tegshil", "эгнүүл", "egnuul", "эгнээ", "egnee", "жигдэл", "jigdel", "jigdl"]
KIND_ROOF = {"flat": ["хавтгай", "havtgai"], "hip": ["дөрвөн нал", "dorvon nal", "durvun nal", "4 нал", "4 nal", "дөрвөн талдаа", "dorvon taldaa"],
             "gable": ["хоёр нал", "hoyor nal", "2 нал", "2 nal", "хоёр талдаа", "hoyor taldaa"]}


def parse(text, has):
    """Хүсэлт дэх гадна талын сонголт: {"style", "wall", ..., "shape": дээврийн хэлбэр}. has(текст, үгс)."""
    out = {}
    for s in re.split(r"[,.;]| ба | ba | бөгөөд |, ", " " + text.lower() + " "):
        role = next((r for r, ws in ROLE_WORDS if has(s, ws)), None)
        color = next((k for k in ("graphite", "white", "beige", "grey", "black", "red", "brown", "green", "blue", "yellow") if has(s, COLORS[k][2])), None)
        kind = next((k for k in ("brick", "stone", "wood", "panel", "metal", "plaster") if has(s, KINDS[k][2])), None)
        shape = next((k for k, ws in KIND_ROOF.items() if has(s, ws)), None) if role == "roof" else None
        if shape:
            out["shape"] = shape
        cover = jarvis_roofing().cover_words(s, has) if role == "roof" else None
        if cover:
            out["cover"], kind = cover, None                  # "chuluun shirhegtei dekra": чулуу биш, хучилт
        if role and (color or kind) and not (kind == "metal" and role == "wall" and not color):
            home = {"roof": "metal", "frame": "metal", "door": "wood", "plinth": "stone", "accent": "wood", "wall": "plaster", "trim": "plaster"}[role]
            kind = kind if role in ("wall", "accent", "plinth", "door", "trim") and kind else home
            if role == "door" and color in ("black", "graphite", "grey", "white") and kind == "wood":
                kind = "metal"
            out[role] = f"{kind}:{color or KINDS[kind][3]}"
        if not color and not kind and not cover:
            style = next((k for k, v in STYLES.items() if has(s, v[1])), None)
            if style:
                out["style"] = style
    return out


def request(text, has):
    """Зурагдсан байшингийн гадна талын хүсэлт: {"do": "draw" | "edit" | "align", "set": {...}} эсвэл None. Хэмжээтэй шинэ зураг бол None."""
    t = text.lower()
    if re.search(r"\d+\s*[*xх×]\s*\d+", t):
        return None
    named, roof = has(t, WORDS), has(t, ROLE_WORDS[0][1])
    if not named and not roof:
        return None
    if named and has(t, ALIGN):
        return {"do": "align", "set": {}}
    got = parse(t, has)
    if got and (named or has(t, VERBS)):
        return {"do": "edit", "set": got}
    if has(t, SHOW) and has(t, ["болго", "bolgo", "өөрчил", "oorchil", "uurchil", "соль", "soli"]):
        return {"do": "help", "set": {}}
    if has(t, SHOW) and has(t, DRAW) or has(t, ["дээврийн план", "deevriin plan", "deeveriin plan", "deevriin zurag", "дээврийн зураг"]) and has(t, DRAW):
        return {"do": "draw", "set": {}}
    return None


def apply(plan, got):
    """parse()-ийн сонголтыг планд оруулсан хуулбар. Хэв маяг солиход өмнөх тусдаа сонголтыг цэвэрлэнэ."""
    p = dict(plan)
    got = dict(got)
    shape = got.pop("shape", None)
    if shape:
        p["roof"] = shape
    if got:
        spec = clean(p.get("facade"))
        spec = {k: spec[k] for k in spec if k == "cover"} if "style" in got else spec
        p["facade"] = clean(dict(spec, **got))
    return p


def describe(plan):
    style, mats, _ = look(plan)
    return f"{STYLES[style][0]} хэв маяг: " + ", ".join(f"{ROLE_MN[r].lower()} {mat_name(mats[r]).lower()}" for r in used_roles(plan) if r != "frame") + (
        f", дээврийн хучилт {cover_text(plan).lower()}" if cover_text(plan) else "")


HELP = ("Гадна талыг ингэж өөрчилж болно: \"fasadiig toosgon bolgo\", \"deeveriig ulaan bolgo\", \"gadna hanaig saaral bolgo\", "
        "\"fasadiig mongol heetei bolgo\", \"deeveriig dekra bolgo\". Дээврийн техникийн зураг: \"deevriin tehnikiin zurag garga\". Хэв маяг: " + ", ".join(v[0].lower() for v in STYLES.values()) + ".")
