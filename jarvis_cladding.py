"""JARVIS: фасадын металл хавтан (хөнгөн цагаан композит кассет, ган кассет) агааржуулалттай каркас дээр. Сэндвич хавтан биш: тэр нь jarvis_metal.

"ene barilgiin fasadiin metal havtangiin zurag gargaa" (зурсан план) эсвэл "20x12x9 fasadiin kompozit havtangiin zurag zur, 8 tsonh 1.5x1.5".
Уулзвар нь цонх, хаалганы ирмэг дээр, эгнээ нь барилгыг тойроод нэг түвшинд таарна. Кассет бүр жинхэнэ хэсэг: ижлийг нь нэг маркт нэгтгэж,
тоо, м², дэлгээсний хэмжээ, хуудасны тоо, рейк, кронштейн бүгд зурсан зүйлээс тоологдоно. Салхи, даацын тооцоо ХИЙХГҮЙ.

Координат мм. u: тухайн талыг гаднаас харсан хэвтээ, 0 = барилгын гадна хананы булан; z: ±0.000 = 1-р давхрын шал. Хавтангийн гадна гадаргуу хананаас off зайд.

Хэмжээсийн эх сурвалж: композит 4 мм, 7.6 кг/м², хуудас 1250/1500 x 6800 хүртэл, тэлэлт 2.4 мм/м 100°C-д: ALUCOBOND processing; кассет хоорондын заадас 10-20,
эвхээс 20-30 мм: композит кассетны тооцооны заавар; ган кассет 23 (нээлттэй, заадас 20), 25 мм (далд, заадас 5-30), ган 0.7-1.2, хуудас 1000/1250: Металл Профиль МП 1005/2005;
кассетны хэмжээ 200-2500 x 280-1040; агаарын зай 60 (доод тал нь 40), кронштейн 600 x 800, ирмэгээс ≥100, рейк 6 м тутамд ≥5 мм завсар: Grand Line НФС заавар.
"""
import math
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_facade as F
import jarvis_form as FM
import jarvis_iso as I
import jarvis_metal as M

HEALTH = [
    ("draw", "Фасадын композит хавтан", "20x12x9 fasadiin kompozit havtangiin zurag zur, 12 tsonh 1.5x1.5, 1 haalga 1.8x2.4", {"sheets": 12}),
    ("draw", "Фасадын ган кассет, нэг хана", "18x7 fasadiin kassetiin zurag zur, kasset 1000x500, 6 tsonh 2x1.5", {"sheets": 5}),
    ("draw", "Фасадын металл хавтан, зурсан планаас", "ene barilgiin fasadiin metal havtangiin zurag gargaa", {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "sheets": 12}),
]

SIDES = F.ORDER
KINDS = {  # нэр, эвхээс (кассетны гүн), заадас, жин кг/м², хуудас [(өргөн, урт)], үндсэн модуль, материалын зузаан
    "acm": ("хөнгөн цагаан композит кассет", 30.0, 15.0, 7.6, [(1250, 4000), (1500, 4000)], (1500, 600), 4.0),
    "steel": ("ган кассет, далд бэхэлгээтэй", 25.0, 10.0, 7.85, [(1000, 2500), (1250, 2500)], (1200, 600), 1.0),
    "open": ("ган кассет, ил бэхэлгээтэй", 23.0, 20.0, 7.85, [(1000, 2500), (1250, 2500)], (1200, 600), 1.0),
}
AIR, INSET, WALL = 60.0, 100.0, 200.0          # агаарын зай; цонхны хүрээ хананы гадна нүүрнээс дотогш; дэталийн хананы зузаан
RAIL_STEP, BRK_STEP, EDGE, RAIL_MAX = 600.0, 800.0, 100.0, 6000.0
MIN_CELL, THIN, KERF = 250.0, 150.0, 5.0
SCALES = (50, 75, 100, 150, 200, 250, 300, 400, 500)
ENGINEER = "Салхи, өөрийн жин, анкерын даац, рейк ба кронштейны алхмыг инженер тооцоолж батална. JARVIS тооцоо хийгээгүй."

LAYERS = dict(M.LAYERS, **{
    "M-PANL": (7, 30, "Continuous", "Металл хавтан"), "M-INSU": (8, 9, "Continuous", "Дулаалга"), "M-MEMB": (4, 18, "Continuous", "Салхины мембран"),
    "M-WALL": (8, 25, "Continuous", "Одоо байгаа хана"), "M-FOLD": (1, 13, "Continuous", "Эвхээсийн шугам"),
})
COLORS = dict(M.COLORS, **{"M-INSU": (190, 160, 90), "M-MEMB": (0, 150, 170), "M-WALL": (110, 110, 110), "M-FOLD": (200, 30, 30)})


# ---------- Хүсэлт ----------
CLAD = ["кассет", "kasset", "kaset", "cassette", "cassete", "композит", "kompozit", "composite", "komposit", "алюкобонд", "alucobond", "alukobond"]
FACE = ["фасад", "fasad", "facade", "fassad", "өнгөлгөө", "ongolgoo", "unguulgoo", "гадна хан", "gadna han", "гадна тал", "gadna tal"]
METAL = ["метал", "metal", "төмөр", "tomor", "tumur"]
SANDWICH = ["сэндвич", "sendvich", "sendwich", "sandwich", "sandvich", "sendvic", "сендвич", "агуулах", "aguulah", "ангар", "angar", "цех", "tseh", "үйлдвэр", "uildver", "гараж", "garaj",
            "pir!", "пир!", "eps!", "дээвэр", "дээвр", "deever", "deevr", "devr"]
NOT = M.OTHER + ["гал тогоо", "gal togoo", "тавилг", "tavilg", "шүүгээ", "shuugee", "тааз", "taaz", "шал!", "shal!", "паркет", "parket", "дэлгээс", "delgees", "3d", "үнийн", "uniin"]
WALLS = {"brick": ("тоосго", "Тоосгон хана", ["тоосго", "toosgo", "tuusgu", "tosgo", "кирпич", "kirpich"]), "conc": ("бетон", "Бетон хана", ["бетон", "beton", "цутгамал", "tsutgamal"])}
BUILDING = ["барилга", "barilga", "байшин", "baishin", "оффис", "offis", "ofis", "office", "дэлгүүр", "delguur", "ресторан", "restoran", "кофе", "kofe", "сургууль", "surguul", "эмнэлэг", "emneleg"]
SHAPE = r"(?<![\d.,x])(\d{3,4})x(\d{3,4})(?![\dx])"


def request(text, has, live=False):
    """{"do": "draw" | "edit"} эсвэл None. live: сүүлд нь фасадын хавтан зурсан."""
    t = M._tidy(text).replace("зураас", " ").replace("zuraas", " ")
    if has(t, FACE) and has(t, M.TASK) and has(t, ["техник", "tehnik", "tekhnik", "tehnig", "зангилаа", "zangilaa", "zangila"]) and not has(t, M.OTHER + SANDWICH[:7]):
        return {"do": "draw"}                              # "fasadiin tehnikiin zurag garga"
    if has(t, NOT):
        return None
    clad, face, panel = has(t, CLAD), has(t, FACE), has(t, M.PANEL)
    if live and (clad or panel or "wall" in changes(t, has) and has(t, ["хана", "hana", "ханы", "hani"])) and has(t, M.EDIT) and not re.search(r"\d+x\d+x\d+", t) and changes(t, has):
        return {"do": "edit"}
    if has(t, SANDWICH) and not clad and not face or has(t, SANDWICH[:7]):
        return None
    if not has(t, M.TASK) or not (clad or panel and has(t, METAL)):
        return None
    if has(t, M.EDIT) and not has(t, M.SHEET + ["кассетын", "kassetiin", "kassetnii"]) and not clad:        # "fasadiig metal havtan bolgo": фасадын өнгө
        return None
    if clad and not (face or panel or has(t, ["кассет", "kasset", "kaset", "хана", "hana", "ханы", "hani"])):
        return None
    if not (clad or face) and _industrial(t, has):
        return None
    return {"do": "draw"}


def _industrial(t, has):
    """Зөвхөн "metal havtan" гэсэн хүсэлтэд сэндвичийн шинж байгаа эсэх: зузаан, ажлын өргөн, дүүргэгч."""
    return bool(re.search(r"(?<![x\d])(50|60|80|100|120|150|170|180|200|250|300)\s*(?:мм|mm)|\b(1000|1150|1160|1190|1200)\b(?!x)", t)) or has(t, M.CORES["pir"][1] + M.CORES["eps"][1])


def changes(text, has):
    """Зөвхөн хэлсэн сонголтууд: төрөл, модуль, дулаалга, заадас, өнгө, талууд, өндөр."""
    t, out = M._tidy(text), {}
    if has(t, ["ил бэхэл", "il behel", "нээлттэй", "neelttei", "open"]):
        out["kind"] = "open"
    elif has(t, ["композит", "kompozit", "composite", "komposit", "алюкобонд", "alucobond", "alukobond"]):
        out["kind"] = "acm"
    elif has(t, ["ган!", "gan!"]) or has(t, ["кассет", "kasset", "kaset", "cassette", "cassete"]) and not has(t, M.EDIT):      # засварт "kassetiig" гэвэл төрөл хэвээр
        out["kind"] = "steel"
    only = has(t, ["зөвхөн", "zovhon", "zuvhun", "zowhon", "zuwhun", "ганц", "gants"])
    picked = []
    for s in re.split(r"[;]|,(?!\d)| ба | ba | болон | bolon ", t):
        if not has(s, M.DOORW + M.WINW):
            m = re.search(SHAPE, s)
            if m and 200 <= int(m.group(1)) <= 4000 and 200 <= int(m.group(2)) <= 4000:
                out["w"], out["h"] = float(m.group(1)), float(m.group(2))
            m = re.search(r"(?:өндөр|ондор|undur|ondor)\w*\s*" + M.NUM, s)
            if m and 2000 <= M._mm(m.group(1)) <= 60000:
                out["H"] = M._mm(m.group(1))
            if only:
                picked += [k for k, ws in M.SIDEW if k != "sides" and has(s, ws)]
        if has(s, ["дулаалга", "dulaalga", "dulaalg", "хөвөн", "hovon", "huvun"]):
            m = re.search(r"(?<!\d)(\d{2,3})\s*(?:мм|mm)", s)
            if has(s, ["дулаалгагүй", "dulaalgagui", "dulaalgaguy", "хөвөнгүй", "huvungui", "hovongui"]):
                out["ins"] = 0.0
            elif m and 30 <= int(m.group(1)) <= 300:
                out["ins"] = float(m.group(1))
        if not has(s, ["цоколь", "tsokol", "шал!", "shal!", "дээвэр", "deever", "өнгө", "ongo", "ungu"]):
            for k in WALLS:                         # ханын материал: "beton hana", "toosgon hanand"
                if has(s, WALLS[k][2]):
                    out["wall"] = k
        m = re.search(r"(?:заадас|zaadas|завсар|zavsar|zawsar)\w*\s*(\d{1,2})(?!\d)|(?<!\d)(\d{1,2})\s*(?:мм|mm)\s*(?:заадас|zaadas|завсар|zavsar|zawsar)", s)
        if m and 5 <= int(m.group(1) or m.group(2)) <= 30:
            out["J"] = float(m.group(1) or m.group(2))
    if picked:
        out["sides"] = [k for k in SIDES if k in picked]
    elif has(t, ["бүх тал", "buh tal", "дөрвөн тал", "durvun tal", "dorvon tal", "4 тал", "4 tal"]):
        out["sides"] = list(SIDES)
    if "w" not in out and has(t, ["босоо", "bosoo"]):
        out["lie"] = "v"
    elif "w" not in out and has(t, ["хэвтээ", "hevtee"]):
        out["lie"] = "h"
    color = next((k for k in ("graphite", "white", "beige", "grey", "black", "red", "brown", "green", "blue", "yellow") if has(t, F.COLORS[k][2])), None)
    if color:
        out["color"] = color
    m = re.search(r"\bral\s*(\d{4})\b", t)
    if m:
        out["color"] = "RAL " + m.group(1)
    return out


def _blank_spec():
    return {"kind": "acm", "w": None, "h": None, "lie": "h", "J": None, "ins": 100.0, "wall": "brick", "color": None, "step": 6000.0, "ground": F.BASE, "dir": "h", "over": 0.0, "k": 0.0, "along": "x"}


NAMES = (("kind", "төрөл"), ("w", "модуль"), ("ins", "дулаалга"), ("J", "заадас"), ("H", "өндөр"), ("wall", "хана"))


def _assume(S, got):
    n, d = KINDS[S["kind"]][0], S
    out = [s for k, s in (("kind", f"төрөл: {n}"), ("w", f"модуль ≤{d['w']:.0f}x{d['h']:.0f} мм"), ("ins", f"дулаалга {d['ins']:.0f} мм эрдэс хөвөн"), ("J", f"заадас {d['J']:.0f} мм"), ("wall", "хана: " + WALLS[d["wall"]][0])) if k not in got]
    return out


def parse(text, has):
    """Хэмжээ хэлсэн хүсэлт → spec, хэлээгүй бол None. Гурван тоо = барилга, хоёр тоо = нэг хана (урт x өндөр), барилгын үгтэй бол урт x өргөн."""
    t = M._tidy(text)
    three = re.search(M.NUM + "x" + M.NUM + "x" + M.NUM, t)
    two = None
    if not three:
        for s in re.split(r"[;]|,(?!\d)| ба | ba | болон | bolon ", t):
            for m in re.finditer(M.NUM + "x" + M.NUM, s):
                if not has(s, M.DOORW + M.WINW) and not (200 <= M._n(m.group(1)) <= 4000 and 200 <= M._n(m.group(2)) <= 4000):
                    two = two or m
    m = three or two
    if not m:
        return None
    a, b = M._mm(m.group(1), 500), M._mm(m.group(2), 500)
    got, S, more = changes(text, has), _blank_spec(), []
    building = bool(three) or has(t, BUILDING)
    S.update(src="size", roof="flat", asked=M._openings(text, has))
    if building:
        H = M._mm(three.group(3), 500) if three else got.get("H")
        if not H:
            H = 6000.0
            more.append("өндөр 6 м")
        S.update(L=a, B=b, H=H, sides=list(SIDES))
    else:
        S.update(L=a, B=0.0, H=b, sides=["front"])
        got.pop("sides", None), got.pop("H", None)
    if not S["asked"] and not has(t, ["хаалгагүй", "haalgagui", "цонхгүй", "tsonhgui", "нүхгүй", "nuhgui"]):
        if building:
            n = max(1, round(S["H"] / 3600)) * 2 * max(1, math.ceil(S["L"] / S["step"]))
            S["asked"] = [{"type": "door", "w": 1800.0, "h": 2400.0, "n": 1, "side": "front", "sill": None}, {"type": "window", "w": 1800.0, "h": 1500.0, "n": n, "side": None, "sill": None}]
            more.append("хаалга, цонхны тоо ба хэмжээ")
        else:
            more.append("цонх, хаалгагүй хана")
    S["more"], S["set"] = more, sorted(set(got) & {k for k, _ in NAMES})
    S.update({k: v for k, v in got.items() if k != "H"})
    return finish(S)


def from_plan(plan):
    """JARVIS-ийн зурсан планаас. Гадна хэмжээ, нүх, дээвэр нь фасадын зурагтай ижил."""
    g, S = F.roof_geo(plan), _blank_spec()
    xs, ys = PR.shared_axes(plan)
    flat = g["kind"] == "flat"
    S.update(src="plan", L=plan["w"] * 1000.0, B=plan["d"] * 1000.0, xs=list(xs), ys=list(ys), along=g["along"], sides=list(SIDES), over=g["over"], k=0.0 if flat else g["slope"],
             roof="gable" if g["kind"] == "gable" else "eave" if g["over"] else "flat", H=F.top_z(plan) + (F.PARAPET if flat and not g["over"] else 0.0), more=[], set=[], asked=[], dropped=[],
             decks=len(plan.get("decks") or []), rooftype=g["kind"],
             ops={s: [{"type": "gate" if o["type"] == "garage" else o["type"], "u0": o["u0"], "u1": o["u1"], "z0": o["z0"], "z1": o["z1"]} for o in F.openings(plan, s)] for s in SIDES})
    S["no"] = no_form(plan)
    return finish(S)


def no_form(plan):
    """Налуу хана, хонхор хашаатай байшинд хавтангийн хуваалт тэгш өнцөгт хананых шиг гарахгүй: шалтгааныг хэлнэ."""
    if FM.custom(plan) or plan.get("yards"):
        return f"{FM.MN.get(plan.get('form'), 'Ийм хэлбэртэй байшин')}гийн ханын хавтангийн хуваалтыг хараахан зурдаггүй. Фасад, дээврийн план нь байшингийн иж бүрдэлд бий."
    return ""


def finish(S):
    """Хэлээгүй утгыг төрлөөс нь нөхөж, тэнхлэг, нүхийг тогтооно."""
    S = dict(S)
    _, S["d"], j, _, _, (w, h), S["thick"] = KINDS[S["kind"]]
    if "w" not in S["set"]:
        S["w"], S["h"] = (w, h) if S["lie"] == "h" else (h, w)
    if "J" not in S["set"]:
        S["J"] = j
    S["off"] = S["ins"] + AIR + S["d"]
    if S["src"] == "size":
        def even(v):
            n = max(1, math.ceil(v / S["step"] - 1e-6))
            return [v * i / n for i in range(n + 1)]
        S["xs"], S["ys"] = even(S["L"]), even(S["B"]) if S["B"] else []
        place(S)
    S["assumed"] = _assume(S, S["set"]) + S["more"]
    return S


def change(S, got):
    S, got = dict(S), dict(got)
    if S["src"] == "plan" or not S["B"]:
        got.pop("H", None)
    if not S["B"]:
        got.pop("sides", None)
    if "lie" in got and "w" in S["set"]:           # хэлсэн хэмжээг эргүүлнэ
        w, h = max(S["w"], S["h"]), min(S["w"], S["h"])
        S["w"], S["h"] = (w, h) if got["lie"] == "h" else (h, w)
    S["set"] = sorted(set(S["set"]) | (set(got) & {k for k, _ in NAMES}))
    if "H" in got:
        S["more"] = [m for m in S["more"] if not m.startswith("өндөр")]
    S.update(got)
    return finish(S)


def limits(S):
    if S.get("no"):
        return S["no"]
    for v, lo, hi, name in ((S["L"], 2000, 200000, "урт"), (S["B"] or 3000, 2000, 200000, "өргөн"), (S["H"], 2000, 60000, "өндөр")):
        if not lo <= v <= hi:
            return f"Барилгын {name} {v / 1000:g} м байна. {lo // 1000}-{hi // 1000} м байх ёстой."
    name, d, _, _, sheets, _, _ = KINDS[S["kind"]]
    a, b = sorted((S["w"] - S["J"] + 2 * d, S["h"] - S["J"] + 2 * d))
    big = max(sheets)
    if a > big[0] or b > big[1]:
        return f"{S['w']:.0f}x{S['h']:.0f} мм кассет {big[0]}x{big[1]} мм хуудаснаас гарахгүй (эвхээстэйгээ {a:.0f}x{b:.0f} мм)."
    if min(S["w"], S["h"]) < 280:
        return f"Кассетны бага тал {min(S['w'], S['h']):.0f} мм байна. 280 мм-ээс их байх ёстой."
    return ""


# ---------- Геометр ----------
def _beside(side):
    return {"front": ("left", "right"), "right": ("front", "back"), "back": ("right", "left"), "left": ("back", "front")}[side]


def span_of(S, side):
    """Хавтангаар бүрэх зай (u0, u1). Урд, ар тал булангаа бүрхэнэ, хажуу тал тэдний ард заадастай тулна."""
    n, off = M.length(S, side), S["off"]
    out = off if side in ("front", "back") else off - S["d"] - S["J"]
    e = [out if S["B"] and q in S["sides"] else 0.0 for q in _beside(side)]
    return -e[0], n + e[1]


def profile(S, side):
    """Хавтангийн дээд ирмэг [(u, z)]. Налуу дээврийн карниз нь хавтангийн хавтгай дээр нам болно."""
    a, b = span_of(S, side)
    if S["roof"] == "gable" and (side in ("left", "right")) == (S["along"] == "x"):
        n = M.length(S, side)
        return [(a, S["H"] + S["k"] * a), (n / 2, S["H"] + S["k"] * n / 2), (b, S["H"] + S["k"] * (n - b))]
    z = S["H"] - S["k"] * S["off"]
    return [(a, z), (b, z)]


def top_at(S, side, u):
    pts = profile(S, side)
    u = min(max(u, pts[0][0]), pts[-1][0])
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if u <= b + 1e-6:
            return p + (q - p) * (u - a) / (b - a)
    return pts[-1][1]


def _lines(lo, hi, marks, step):
    """Уулзварын шугамууд: эхлээд нүхний ирмэгүүд (их давтагдсан нь түрүүлж), дараа нь зайг step-ээс ихгүй тэнцүү хуваана."""
    got = [lo, hi]
    for m in sorted(marks, key=lambda m: (-marks[m], m)):
        if lo < m < hi and all(abs(m - x) >= MIN_CELL for x in got):
            got.append(m)
    got.sort()
    out = [lo]
    for a, b in zip(got, got[1:]):
        n = max(1, math.ceil((b - a) / step - 1e-3))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return out


def rows_z(S):
    """Барилгыг тойрсон хэвтээ уулзварууд."""
    marks, half = {}, S["J"] / 2
    for s in S["sides"]:
        for o in S["ops"].get(s, []):
            for z in (o["z0"], o["z1"]):
                if z > 1:
                    marks[round(z, 1)] = marks.get(round(z, 1), 0) + o["u1"] - o["u0"]
    tops = [max(z for _, z in profile(S, s)) for s in S["sides"]]
    for z in tops:
        if z < max(tops) - 1:
            marks[round(z + half, 1)] = 1e9
    return _lines(-half, max(tops) + half, marks, S["h"])


def cols_u(S, side):
    marks, half = {}, S["J"] / 2
    for o in S["ops"].get(side, []):
        for u in (o["u0"], o["u1"]):
            marks[round(u, 1)] = marks.get(round(u, 1), 0) + o["z1"] - o["z0"]
    a, b = span_of(S, side)
    return _lines(a - half, b + half, marks, S["w"])


def place(S):
    """Хэлсэн тооны нүхийг давхар, тэнхлэгийн зай бүрийн голд жигд байрлуулна."""
    S["ops"], S["dropped"] = {s: [] for s in SIDES}, []
    every = list(SIDES) if S["B"] else ["front"]             # зурахгүй талд ч нүх байрлана: нэг тал руу шахахгүй
    floors = max(1, round(S["H"] / 3600)) if S["B"] else max(1, int(S["H"] // 3000))
    fh = S["H"] / floors
    longs = [s for s in (("front", "back") if S["L"] >= S["B"] else ("right", "left")) if s in every]
    ends = [s for s in every if s not in longs]
    for q in sorted(S["asked"], key=lambda q: ("gate", "door", "window").index(q["type"])):
        sides = [q["side"]] if q["side"] in every else (ends or longs) if q["side"] == "sides" else longs + ends
        slots = []
        for tier, group in enumerate((sides,) if q["type"] != "window" or q["side"] else (longs, ends)):
            for s in group:
                ax = [u for u, _ in M.axes(S, s)]
                bays = list(zip(ax, ax[1:]))
                for i, (p, r) in enumerate(bays):
                    many = max(1, int((r - p - 300) // (q["w"] + 700))) if q["type"] == "window" else 1
                    for m in range(many):
                        for f in range(floors if q["type"] == "window" else 1):
                            u = p + (r - p) * (m + 0.5) / many
                            slots.append((tier, m if many > 1 else 0, f if q["type"] == "window" else 0, abs(i - (len(bays) - 1) / 2) if q["type"] != "window" else 0, group.index(s), i, s, u, f, many))
        few = [x for x in slots if x[9] > 1 and q["n"] <= len({(x[6], x[5], x[8]) for x in slots})]
        if few:                                     # зай бүрд нэг цонх хүрэлцэнэ: голд нь
            mid = {s: [u for u, _ in M.axes(S, s)] for s in every}
            slots = [x[:7] + ((mid[x[6]][x[5]] + mid[x[6]][x[5] + 1]) / 2,) + x[8:] for x in slots if x[1] == 0]
        left = q["n"]
        chosen = _even([x for x in sorted(slots) if _free(S, x, q, fh)], left) if q["type"] == "window" else sorted(slots)
        for x in chosen:
            if not left:
                break
            spot = _free(S, x, q, fh)
            if spot:
                S["ops"][x[6]].append(dict(spot, type=q["type"]))
                left -= 1
        if left:
            S["dropped"].append(f"{ {'gate': 'том хаалга', 'door': 'хаалга', 'window': 'цонх'}[q['type']]} {q['w']:.0f}x{q['h']:.0f}: {q['n']}-аас {left} нь багтсангүй")
    for s in SIDES:
        S["ops"][s].sort(key=lambda o: (o["u0"], o["z0"]))


def _even(slots, n):
    """n цонхыг эгнээ (тал, давхар)-ээр дүүргэж, сүүлийн дутуу эгнээг жигд тархаана."""
    rows = {}
    for x in slots:
        rows.setdefault((x[0], x[2], x[4]), []).append(x)
    out = []
    for k in sorted(rows):
        r, need = sorted(rows[k], key=lambda x: x[7]), n - len(out)
        if need <= 0:
            break
        out += r if need >= len(r) else [r[int((i + 0.5) * len(r) / need)] for i in range(need)]
    return out


def _free(S, x, q, fh):
    s, u, f = x[6], x[7], x[8]
    sill = (q["sill"] if q["sill"] is not None else min(900.0, max(0.0, fh - q["h"] - 400))) if q["type"] == "window" else 0.0
    a, b, z0 = u - q["w"] / 2, u + q["w"] / 2, f * fh + sill
    if a < 300 or b > M.length(S, s) - 300 or z0 + q["h"] > S["H"] - 200:
        return None
    if any(a < o["u1"] + 300 and b > o["u0"] - 300 and z0 < o["z1"] + 200 and z0 + q["h"] > o["z0"] - 200 for o in S["ops"][s]):
        return None
    return {"u0": a, "u1": b, "z0": z0, "z1": z0 + q["h"]}


def _under(poly, prof):
    for (u0, z0), (u1, z1) in zip(prof, prof[1:]):
        k = (z1 - z0) / (u1 - u0)
        poly = M._clip_half(poly, lambda p, k=k, u0=u0, z0=z0: z0 + k * (p[0] - u0) - p[1] + 1e-6)
        if len(poly) < 3:
            return []
    return poly


def _cells_area(p):
    return sum((c[1] - c[0]) * ((c[3] - c[2]) + (c[5] - c[4])) / 2 for c in p["cells"])


def pieces(S):
    """(кассетууд, модулийн нийт талбай мм²). Кассет = модуль - заадас, нүх ба дээврийн налуугаар зүсэгдсэн."""
    out, cover, g = [], 0.0, S["J"] / 2
    zs = rows_z(S)
    for side in S["sides"]:
        prof, us = profile(S, side), cols_u(S, side)
        a, b, top = prof[0][0], prof[-1][0], max(z for _, z in prof)
        ops = S["ops"].get(side, [])
        for z0, z1 in zip(zs, zs[1:]):
            if z0 >= top:
                continue
            row = [o for o in ops if o["z0"] < z1 - 1 and o["z1"] > z0 + 1]
            mine = us[:1] + [u for u in us[1:-1] if not any(1 < o["u0"] - u < MIN_CELL or 1 < u - o["u1"] < MIN_CELL for o in row)] + us[-1:]      # нүхний хажууд нарийн зурвас үлдээхгүй
            for u0, u1 in zip(mine, mine[1:]):
                near = [o for o in ops if o["u0"] < u1 and o["u1"] > u0 and o["z0"] < z1 and o["z1"] > z0]
                full = _under(PR._rect(max(a, u0), max(0.0, z0), min(b, u1), z1), prof)
                if full:
                    cover += sum(_cells_area(p) for p in M.split(full, [(o["u0"], o["z0"], o["u1"], o["z1"]) for o in near]))
                face = _under(PR._rect(u0 + g, z0 + g, u1 - g, z1 - g), prof)
                if len(face) < 3 or abs(M._area(face)) < 2000:
                    continue
                for p in M.split(face, [(o["u0"] - g, o["z0"] - g, o["u1"] + g, o["z1"] + g) for o in near]):
                    pts = [q for lp in p["loops"] for q in lp]
                    area = _cells_area(p)
                    if not pts or area < 2000:
                        continue
                    sa, sb, ta, tb = min(q[0] for q in pts), max(q[0] for q in pts), min(q[1] for q in pts), max(q[1] for q in pts)
                    cut = len(p["loops"]) > 1 or len(p["loops"][0]) != 4 or area < 0.998 * (sb - sa) * (tb - ta)
                    sig = tuple(sorted(tuple(M._turn([(round(x - sa), round(y - ta)) for x, y in lp])) for lp in p["loops"])) if cut else ()
                    out.append(dict(p, side=side, len=sb - sa, wid=tb - ta, area=area / 1e6, cut=cut, sig=sig, at=(sa, ta), dir="h", mod=(u0, z0, u1, z1)))
    names = {}
    for p in sorted(out, key=lambda p: (p["cut"], -round(p["wid"]), -round(p["len"]), p["sig"])):
        p["mark"] = names.setdefault((round(p["len"]), round(p["wid"]), p["sig"]), f"К{len(names) + 1}")
    return out, cover


def frame(S, side):
    """Каркас: (рейк [(u, z0, z1)], кронштейн [(u, z)])."""
    n, ops, us = M.length(S, side), S["ops"].get(side, []), cols_u(S, side)
    base = []
    for i, (a, b) in enumerate(zip(us, us[1:])):
        k = max(1, math.ceil((b - a) / RAIL_STEP - 1e-3))
        base += [a + (b - a) * j / k for j in range(0 if i == 0 else 1, k + 1)]
    base = sorted({round(min(max(u, EDGE), n - EDGE), 1) for u in base})
    lean = [u for i, u in enumerate(base) if i == 0 or u - base[i - 1] >= 150 or u == base[-1]]
    jambs = []
    for o in ops:
        for u, way in ((o["u0"] - EDGE, -1), (o["u1"] + EDGE, 1)):
            edge = o["u0"] if way < 0 else o["u1"]
            lim = [q["u1"] if way < 0 else q["u0"] for q in ops if q is not o and q["z0"] < o["z1"] and q["z1"] > o["z0"] and (q["u1"] <= edge + 1 if way < 0 else q["u0"] >= edge - 1)] + [0.0 if way < 0 else n]
            far = max(lim) if way < 0 else min(lim)
            if abs(edge - far) < 2 * EDGE:
                u = (edge + far) / 2
            jambs.append((round(u, 1), o["z0"], o["z1"]))
    keep = []
    for u, z0, z1 in sorted(set(jambs)):                      # нарийн завсарт хоёр нүхний рейк давхцвал нэг
        same = next((i for i, (v, a, b) in enumerate(keep) if abs(u - v) < EDGE and z0 < b and z1 > a), None)
        if same is None:
            keep.append((u, z0, z1))
        else:
            v, a, b = keep[same]
            keep[same] = (v, min(a, z0), max(b, z1))
    rails = []
    for u in lean:
        free = [(20.0, top_at(S, side, u) - 30)]
        for z0, z1 in [(o["z0"], o["z1"]) for o in ops if o["u0"] - EDGE < u < o["u1"] + EDGE] + [(a, b) for v, a, b in keep if abs(u - v) < 2 * EDGE]:
            free = [q for a, b in free for q in ((a, min(b, z0)), (max(a, z1), b)) if q[1] - q[0] >= 120]
        rails += [(u, a, b) for a, b in free]
    rails += [(u, max(a, 20.0), b) for u, a, b in keep]
    # Нэг шугам дээр залгаа рейкүүдийг нийлүүлээд 6 м-ээр таслана
    joined = []
    for u, a, b in sorted(rails):
        if joined and joined[-1][0] == u and a - joined[-1][2] < 1:
            joined[-1] = (u, joined[-1][1], max(b, joined[-1][2]))
        else:
            joined.append((u, a, b))
    out, brk = [], []
    for u, a, b in joined:
        k = math.ceil((b - a) / RAIL_MAX - 1e-6)
        for j in range(k):
            p, q = a + (b - a) * j / k + (5 if j else 0), a + (b - a) * (j + 1) / k - (5 if j < k - 1 else 0)
            out.append((u, p, q))
            if q - p <= 350:
                brk.append((u, (p + q) / 2))
                continue
            m = max(1, math.ceil((q - p - 2 * EDGE) / BRK_STEP - 1e-6))
            brk += [(u, p + EDGE + (q - p - 2 * EDGE) * i / m) for i in range(m + 1)]
    return out, brk


# ---------- Тоо хэмжээ ----------
def blank(S, p):
    """Дэлгээсний хэмжээ (өргөн, өндөр): нүүр + 2 эвхээс."""
    return round(p["len"]) + 2 * S["d"], round(p["wid"]) + 2 * S["d"]


def _kg(S):
    return KINDS[S["kind"]][3] * (S["thick"] if S["kind"] != "acm" else 1)


def schedule(S, ps):
    rows = {}
    for p in ps:
        rows.setdefault(p["mark"], []).append(p)
    out = []
    for m, q in sorted(rows.items(), key=lambda r: int(r[0][1:])):
        p, (bw, bh) = q[0], blank(S, q[0])
        rim = 2 * (bw + bh) * S["d"] / 1e6 - 4 * S["d"] ** 2 / 1e6
        out.append({"mark": m, "len": p["len"], "wid": p["wid"], "n": len(q), "area": sum(x["area"] for x in q), "blank": (bw, bh), "cut": p["cut"], "p": p,
                    "kg": len(q) * (p["area"] + rim) * _kg(S), "note": "зүсэлттэй" if p["cut"] else ""})
    return out


def nest(S, ps):
    """Дэлгээсийг хуудсанд эгнүүлэн багтаана: {"sheet", "n", "use", "turn"}. Бүх кассетны хээ нэг чиглэлтэй: бүгдийг нэг талаар нь тавина."""
    best = None
    blanks = [blank(S, p) for p in ps]
    for W, L in KINDS[S["kind"]][4]:
        for turn in (False, True):
            items = sorted(((h, w) if not turn else (w, h) for w, h in blanks), reverse=True)            # (хуудасны өргөний дагуу, уртын дагуу)
            if any(a > W or b > L for a, b in items):
                continue
            sheets = []                                   # [ашигласан өргөн, [[эгнээний өргөн, ашигласан урт]]]
            for a, b in items:
                for sh in sheets:
                    row = next((r for r in sh[1] if a <= r[0] and r[1] + KERF + b <= L), None)
                    if row:
                        row[1] += KERF + b
                        break
                    if sh[0] + KERF + a <= W:
                        sh[0] += KERF + a
                        sh[1].append([a, b])
                        break
                else:
                    sheets.append([a, [[a, b]]])
            got = {"sheet": (W, L), "n": len(sheets), "use": sum(a * b for a, b in items) / (len(sheets) * W * L), "turn": turn}
            if best is None or got["n"] * W * L < best["n"] * best["sheet"][0] * best["sheet"][1]:
                best = got
    return best


def wall_area(S, side):
    prof = profile(S, side)
    return sum((b - a) * (p + q) / 2 for (a, p), (b, q) in zip(prof, prof[1:])) - sum((o["u1"] - o["u0"]) * (o["z1"] - o["z0"]) for o in S["ops"].get(side, []))


def extras(S, ps, frames):
    """[(нэр, нэгж, цэвэр, захиалах)]."""
    ops = [o for s in S["sides"] for o in S["ops"].get(s, [])]
    area = sum(wall_area(S, s) for s in S["sides"]) / 1e6
    rail = sum(b - a for r, _ in frames.values() for _, a, b in r) / 1000
    brk = sum(len(b) for _, b in frames.values())
    around = sum(2 * (o["z1"] - o["z0"]) + (o["u1"] - o["u0"]) for o in ops) / 1000
    sill = sum(o["u1"] - o["u0"] for o in ops if o["type"] == "window") / 1000
    base = (sum(span_of(S, s)[1] - span_of(S, s)[0] for s in S["sides"]) - sum(o["u1"] - o["u0"] for o in ops if o["z0"] < 1)) / 1000
    top = sum(math.dist(p, q) for s in S["sides"] for p, q in zip(profile(S, s), profile(S, s)[1:])) / 1000
    nst, up = nest(S, ps), math.ceil
    deep = S["off"] + INSET
    out = []
    if nst:
        w, h = nst["sheet"]
        out.append((f"{'Композит' if S['kind'] == 'acm' else 'Өнгөт ган'} хуудас {w}x{h}, {S['thick']:g} мм", "ш", nst["n"], up(nst["n"] * 1.03)))
    if S["kind"] == "acm":
        pins = sum(2 * (max(1, up((p["wid"] - 100) / 500)) + 1) for p in ps)
        out.append(("Өлгүүрийн боолт, гулсуур (дэгээ бүрт 1)", "ш", pins, up(pins * 1.05)))
    else:
        k = sum(max(1, up((p["len"] + S["J"]) / RAIL_STEP - 1e-3)) + 1 for p in ps) * (2 if S["kind"] == "open" else 1)
        out.append(("Кассетны шураг, EPDM зайлагчтай", "ш", k, up(k * 1.05)))
    out += [("Босоо рейк", "м", rail, up(rail * 1.07)), ("Кронштейн, дулаан тусгаарлах жийргэвчтэй", "ш", brk, up(brk * 1.03)), ("Анкер (кронштейнд 1)", "ш", brk, up(brk * 1.05))]
    near = [q for s in S["sides"] for q in _beside(s)[1:] if S["B"] and q in S["sides"]]
    angle = (len(near) * S["H"] + sum(2 * (o["z1"] - o["z0"]) for o in ops)) / 1000
    if angle:
        out.append(("Тулгуур өнцөг: булан, нүхний хажуу", "м", angle, up(angle * 1.07)))
    if S["ins"]:
        out += [(f"Дулаалга, эрдэс хөвөн {S['ins']:.0f} мм", "м²", area, up(area * 1.05)), ("Дулаалгын таваг дюбель (5 ш/м²)", "ш", up(area * 5), up(area * 5.25))]
    out.append(("Салхи, чийгийн мембран", "м²", area, up(area * 1.15)))
    if around:
        out.append((f"Нүхний хажуу, дээд хавтан, гүн {deep:.0f} мм", "м", around, up(around * 1.1)))
    if sill:
        out.append((f"Цонхны доод тавцан, гүн {deep + 30:.0f} мм", "м", sill, up(sill * 1.1)))
    out.append(("Доод нүхтэй (агааржуулах) тууз", "м", base, up(base * 1.1)))
    out.append(("Парапетын таг" if S["roof"] == "flat" else "Дээврийн доорх тууз, агаарын гарцтай", "м", top, up(top * 1.1)))
    return out


# ---------- Хуудас ----------
def name_of(S, side):
    ax = M.axes(S, side)
    return f"Фасад {ax[0][1]}-{ax[-1][1]} ({F.SIDE_MN[side]} тал)" if S["B"] else "Фасадын хана"


def _openings(B, S, side, tag=True):
    for o in S["ops"].get(side, []):
        u0, u1, z0, z1 = o["u0"], o["u1"], o["z0"], o["z1"]
        B.pl("M-OPNG", PR._rect(u0, z0, u1, z1))
        if o["type"] == "window":
            k = max(1, round((u1 - u0) / 1200))
            for j in range(k):
                B.pl("M-OPNG", PR._rect(u0 + (u1 - u0) * j / k + 50, z0 + 50, u0 + (u1 - u0) * (j + 1) / k - 50, z1 - 50))
        else:
            B.line("M-OPNG", (u0, z0), ((u0 + u1) / 2, z1)), B.line("M-OPNG", ((u0 + u1) / 2, z1), (u1, z0))
        s = f"{'Ц' if o['type'] == 'window' else 'Х'} {u1 - u0:.0f}x{z1 - z0:.0f}"
        size = next((h for h in (2.5, 2.0, 1.6) if u1 - u0 >= B.h(len(s) * h * 0.85)), None)
        if size and tag:
            k = 1 if o["type"] != "window" else max(1, round((u1 - u0) / 1200))
            B.text("A-ANNO-TEXT", s, ((u0 + u1) / 2, z0 + (z1 - z0) * (0.3 if o["type"] != "window" else 0.5)), size)


def _shell(B, S, side):
    """Газар, цоколь, дээвэр, түвшин, тэнхлэг. Зүүн, баруун тийш гарсан зайг буцаана."""
    n, prof = M.length(S, side), profile(S, side)
    a, b = prof[0][0], prof[-1][0]
    ov = S["over"] if S["roof"] != "flat" else 0.0
    e0, e1 = min(a, -ov), max(b, n + ov)
    if S["roof"] == "flat":
        B.pl("M-TRIM", PR._rect(a - 20, prof[0][1], b + 20, prof[0][1] + 50))
        top = prof[0][1] + 50
    else:
        t = F.ROOF_T if S["k"] else F.EAVE_T
        line = [(e0, S["H"] + S["k"] * e0), prof[1], (e1, S["H"] + S["k"] * (n - e1))] if len(prof) > 2 else [(e0, prof[0][1]), (e1, prof[0][1])]
        B.pl("M-TRIM", line + [(u, z + t) for u, z in reversed(line)])
        top = max(z for _, z in line) + t
    B.pl("F-OUTL", PR._rect(0, -S["ground"], n, 0))
    B.line("F-GRND", (e0 - B.h(3), -S["ground"]), (e1 + B.h(3), -S["ground"]))
    return e0, e1, top


def _axes(B, S, side, k):
    end = -S["ground"] - B.h(3) - B.h(5 + 7 * k + 3)
    for u, t in M.axes(S, side):
        B.line("A-GRID", (u, -S["ground"] - B.h(1)), (u, end))
        PR._bubble(B, (u, end - B.h(4)), t)


def _levels(B, x, zs, top):
    last = -1e9
    for z in sorted(zs):
        if z - last >= B.h(5.5) and (z == top or top - z >= B.h(5.5)):
            last = z
            B.line("A-ANNO-SYMB", (x, z), (x + B.h(5.5), z))
            PR._level(B, (x + B.h(4), z), F._fmt(z))


def _P(u, z):
    return u, z


def _dense(B, vals):
    gaps = [q - p for p, q in zip(vals, vals[1:])]
    return sum(g < B.h(5.2) for g in gaps) > len(gaps) * 0.35


def side_sheet(S, side, ps, sc, x0):
    """Хавтангийн хуваалт: кассет бүр марктай."""
    B, lost = PR.Builder(sc), []
    e0, e1, top = _shell(B, S, side)
    a, b = span_of(S, side)
    mine = [p for p in ps if p["side"] == side]
    for p in mine:
        for lp in p["loops"]:
            B.pl("M-PANL", lp)
        M._label(B, S, p, _P, lost)
    _openings(B, S, side)
    us = [a] + [u for u in cols_u(S, side)[1:-1]] + [b]
    zt = max(z for _, z in profile(S, side))
    zs = [0.0] + [z for z in rows_z(S)[1:-1] if z < zt - 60] + [zt]
    zb, k = -S["ground"] - B.h(3), 0
    ops = S["ops"].get(side, [])
    skip = _dense(B, us) or _dense(B, zs)
    low = [v for o in ops for v in (o["u0"], o["u1"])]
    for pts in ([] if _dense(B, us) else us, ([a] + sorted(low) + [b]) if low and _dense(B, us) else [], [u for u, _ in M.axes(S, side)], [a, b]):
        if pts:
            F._chain(B, pts, True, zb, zb - B.h(5 + 7 * k), _P)
            k += 1
    _axes(B, S, side, k - 1)
    x = e0 - B.h(2)
    if not _dense(B, zs):
        F._chain(B, zs, False, x, x - B.h(5), _P)
    F._chain(B, [-S["ground"], 0.0, zt], False, x, x - B.h(12), _P)
    _levels(B, e1, {0.0, S["H"], zt, top}, top)
    bb = PR._bbox(B.ops)
    mid = M.length(S, side) / 2
    M._title(B, f"{name_of(S, side)}, хавтангийн хуваалт  М 1:{sc}", mid, bb[1] - B.h(6))
    B.text("A-ANNO-TEXT", f"{len(mine)} кассет, {sum(p['area'] for p in mine):.1f} м², модуль ≤{S['w']:.0f}x{S['h']:.0f}, заадас {S['J']:.0f} мм" + (", хэмжээг түүврээс" if skip else ""), (mid, bb[1] - B.h(13)), 2.5)
    B.ops = PR._shift(B.ops, x0 - bb[0])
    B.lost = lost
    return B


def frame_sheet(S, side, got, sc, x0):
    """Каркас: рейк, кронштейн. Кассетны уулзвар нимгэн шугамаар."""
    B, (rails, brk) = PR.Builder(sc), got
    e0, e1, top = _shell(B, S, side)
    prof = profile(S, side)
    B.pl("M-CORE", [(prof[0][0], 0.0)] + prof + [(prof[-1][0], 0.0)])
    _openings(B, S, side, False)
    for u, p, q in rails:
        B.pl("M-STEL", PR._rect(u - 30, p, u + 30, q))
    r = max(25.0, B.h(0.55))
    for u, z in brk:
        B.pl("M-FAST", PR._rect(u - r, z - r, u + r, z + r), True, ("M-FAST", "SOLID", 1))
    n, zb = M.length(S, side), -S["ground"] - B.h(3)
    us = [0.0] + sorted({u for u, _, _ in rails}) + [n]
    main = []
    for u in us:
        if not main or u - main[-1] >= B.h(5.2):            # нүхний хажуугийн 100 мм-ийг тайлбарт бичнэ
            main.append(u)
    if n - main[-1] > 1:
        main[-1 if n - main[-1] < B.h(5.2) else len(main):] = [n]
    k = 0
    for pts in ([] if _dense(B, main) else main, [u for u, _ in M.axes(S, side)], [0.0, n]):
        if pts:
            F._chain(B, pts, True, zb, zb - B.h(5 + 7 * k), _P)
            k += 1
    _axes(B, S, side, k - 1)
    x = e0 - B.h(2)
    longest = max(rails, key=lambda t: (t[2] - t[1], -t[0]))
    zz = []
    for z in sorted({round(z, 1) for u, z in brk if u == longest[0]}):
        if not zz or z - zz[-1] >= B.h(5.5):               # рейкийн залгаасны хоёр кронштейныг нэгээр
            zz.append(z)
    F._chain(B, [0.0] + zz, False, x, x - B.h(5), _P)
    B.text("A-ANNO-TEXT", "кронштейн", (x - B.h(5), zz[-1] + B.h(7)), 2.0)
    _levels(B, e1, {0.0, S["H"], top}, top)
    bb, mid = PR._bbox(B.ops), n / 2
    M._title(B, f"{name_of(S, side)}, каркас  М 1:{sc}", mid, bb[1] - B.h(6))
    B.text("A-ANNO-TEXT", f"Рейк {sum(q - p for _, p, q in rails) / 1000:.1f} м, кронштейн {len(brk)} ш (улаан дөрвөлжин). Алхам: рейк ≤{RAIL_STEP:.0f}, кронштейн ≤{BRK_STEP:.0f}, нүх ба булангаас {EDGE:.0f} мм", (mid, bb[1] - B.h(13)), 2.5)
    B.ops = PR._shift(B.ops, x0 - bb[0])
    B.lost = []
    return B


# ---------- Зангилаа ----------
LEGEND = {1: "Металл хавтан (кассет)", 2: "Босоо рейк, булан ба нүхний захад тулгуур өнцөгтэй", 3: "Кронштейн, дулаан тусгаарлах жийргэвчтэй", 4: "Анкер (инженерийн зургаар)", 5: "Эрдэс хөвөн дулаалга", 6: "Салхи, чийгийн мембран",
          7: "Кассетны бэхэлгээ: өлгүүрийн боолт эсвэл шураг", 8: "Агаарын зай ≥40 мм", 9: "Одоо байгаа хана", 10: "Цонх, хаалганы хүрээ", 11: "Нүхний хажуу, дээд хавтан", 12: "Цонхны доод тавцан, налуутай",
          13: "Нүхтэй тууз: агаар орно", 14: "Парапетын таг, дотогш налуутай", 15: "Дээврийн цухуйлт", 16: "Хөөс чигжээс, битүүмжлэх тууз",
          17: "Дулаалгын таваг дюбель", 18: "Дулаан тусгаарлах жийргэвч", 19: "Цоколь"}


def legend(S):
    return {**LEGEND, 9: WALLS[S["wall"]][1]}


class _Det(M._Det):
    def wall(self, *pts):
        self.poly("M-WALL", list(pts), ("A-WALL-HATCH", "ANSI31", 7.0) if self.S["wall"] == "brick" else ("A-WALL-HATCH", "_USER_X", 5.0))

    def wool(self, *pts):
        self.poly("M-INSU", list(pts), ("M-INSU", "_USER_X", 9.0))

    def skin(self, *pts):
        """Хавтан, туузны нимгэн хэсэг (бодит зузаан харагдахгүй тул 4 мм)."""
        self.poly("M-PANL", list(pts), ("M-PANL", "SOLID", 1))

    def bar(self, a, b, c, d):
        self.skin(*PR._rect(a, b, c, d))


def _back(S):
    """Рейкийн гадна хавтгай (кассетны ар), хананаас зай."""
    return S["off"] - S["d"]


def _v_wall(D, z0, z1):
    S = D.S
    D.wall(*PR._rect(0, z0, WALL, z1))
    if S["ins"]:
        D.wool(*PR._rect(-S["ins"], z0, 0, z1))
        D.line("M-MEMB", (-S["ins"] - 1.5, z0), (-S["ins"] - 1.5, z1))


def _v_rail(D, z0, z1):
    r = _back(D.S)
    D.steel(-r, z0, -r + 3, z1)
    D.rect("M-STEL", -r + 3, z0, -r + 45, z1)


def _v_bracket(D, z):
    r = _back(D.S)
    D.rect("M-STEL", -r + 12, z - 32, -8, z + 32), D.steel(-8, z - 40, -4, z + 40)
    D.tape(-4, z - 42, 0, z + 42)
    D.line("M-FAST", (-14, z + 22), (85, z + 22))
    D.steel(-14, z + 15, -8, z + 29)


def _v_tray(D, z0, z1, low, high):
    """Кассет босоо огтлолд: гадна хуудас, доод/дээд эвхээс."""
    S = D.S
    o, d, r = S["off"], S["d"], _back(S)
    D.bar(-o, z0, -o + 4, z1)
    if low:
        D.bar(-o + 4, z0, -r - 1, z0 + 4)
        if S["kind"] == "steel":
            D.bar(-r - 7, z0 - 10, -r - 4, z0 + 4)                 # дэгээ
        elif S["kind"] == "open":
            D.bar(-r - 4, z0, -r - 1, z0 + 24)
    if high:
        D.bar(-o + 4, z1 - 4, -r - 1, z1)
        if S["kind"] != "acm":
            D.bar(-r - 3, z1, -r, z1 + (38 if S["kind"] == "steel" else -24))


def _v_fix(D, z):
    """Кассетны бэхэлгээ хэвтээ уулзварын орчим."""
    r = _back(D.S)
    if D.S["kind"] == "acm":
        D.B.circle("M-FAST", D.p((-r - D.S["d"] / 2, z + 60)), 5), D.B.circle("M-FAST", D.p((-r - D.S["d"] / 2, z + 60)), 2.5)
        return (-r - D.S["d"] / 2, z + 60)
    zz = z + (D.S["J"] / 2 + 18 if D.S["kind"] == "steel" else -D.S["J"] / 2 - 14)
    D.line("M-FAST", (-r - 9, zz), (-r + 22, zz))
    D.steel(-r - 9, zz - 5, -r - 4, zz + 5)
    return (-r - 6, zz)


def _d_hjoint(D):
    S, j = D.S, D.S["J"] / 2
    o, r = S["off"], _back(S)
    _v_wall(D, -230, 230), _v_rail(D, -230, 230), _v_bracket(D, -130)
    _v_tray(D, j, 230, True, False), _v_tray(D, -230, -j, False, True)
    at = _v_fix(D, 0)
    D.dim(-j, j, (-o, -o - 45), True)
    D.dim(-o, 0, (-230, -270))
    D.dim(-r, -S["ins"], (230, 262))
    left, right = -o - 95, WALL + 55
    D.call(1, (-o + 2, 170), (left, 190)), D.call(7, at, (left, 95)), D.call(2, (-r + 30, -190), (left, -190)), D.call(8, (-r + 52 if S["ins"] == 0 else -(r + S["ins"]) / 2 + 10, -70), (left, -95))
    D.call(9, (WALL * 0.7, 180), (right, 190)), D.call(4, (70, -108), (right, -60)), D.call(3, (-6, -160), (right, -160))
    if S["ins"]:
        D.call(5, (-S["ins"] / 2, 130), (right, 110)), D.call(6, (-S["ins"] - 1.5, 40), (right, 30))


def _h_rail(D, x):
    """Рейк хэвтээ огтлолд (Т хэлбэр), кронштейнтэй. y: гадагш сөрөг."""
    r = _back(D.S)
    D.steel(x - 45, -r, x + 45, -r + 3), D.steel(x - 1.5, -r + 3, x + 1.5, -r + 48)
    D.steel(x + 2, -r + 12, x + 5, -4), D.steel(x + 2, -8, x + 48, -4)
    D.tape(x, -4, x + 50, 0)
    D.line("M-FAST", (x + 28, -14), (x + 28, 85)), D.steel(x + 21, -14, x + 35, -8)


def _h_tray(D, a, b, left, right):
    S = D.S
    o, r = S["off"], _back(S)
    D.bar(a, -o, b, -o + 4)
    if left:
        D.bar(a, -o + 4, a + 4, -r - 1)
    if right:
        D.bar(b - 4, -o + 4, b, -r - 1)
    for x, way, on in ((a, 1, left), (b, -1, right)):
        if on:
            if S["kind"] == "acm":
                p, q = sorted((x + way * 4, x + way * 12))
                D.rect("M-FAST", p, -r - S["d"] / 2 - 4, q, -r - S["d"] / 2 + 4)
            else:
                p, q = sorted((x, x + way * 26))
                D.bar(p, -r - 3, q, -r)


def _h_wall(D, a, b):
    D.wall(*PR._rect(a, 0, b, WALL))
    if D.S["ins"]:
        D.wool(*PR._rect(a, -D.S["ins"], b, 0))
        D.line("M-MEMB", (a, -D.S["ins"] - 1.5), (b, -D.S["ins"] - 1.5))


def _d_vjoint(D):
    S, j = D.S, D.S["J"] / 2
    o, r = S["off"], _back(S)
    _h_wall(D, -240, 240), _h_rail(D, 0)
    _h_tray(D, -240, -j, False, True), _h_tray(D, j, 240, True, False)
    if S["kind"] == "acm":
        D.line("M-FAST", (-j - 12, -r - S["d"] / 2), (j + 12, -r - S["d"] / 2))
    D.dim(-j, j, (-o, -o - 40))
    D.dim(-o, 0, (-240, -285), True)
    D.call(1, (-160, -o + 2), (-190, -o - 60)), D.call(7, (j + 8, -r - S["d"] / 2), (120, -o - 60)), D.call(2, (38, -r + 1), (300, -r - 20)), D.call(3, (3.5, -S["ins"] * 0.6 - 5), (300, -r + 70)), D.call(4, (28, 60), (300, 60))
    D.call(9, (-150, WALL * 0.7), (300, 160))
    if S["ins"]:
        D.call(5, (-130, -S["ins"] / 2), (-150, WALL + 50)), D.call(6, (-200, -S["ins"] - 1.5), (-230, WALL + 50))
    D.note("гадна тал", (220, -o - 60))


def _d_corner(D):
    S, i = D.S, D.S["ins"]
    o, r, d, j = S["off"], _back(S), S["d"], S["J"]
    m = 330
    D.wall((0, 0), (m, 0), (m, WALL), (WALL, WALL), (WALL, m), (0, m))
    if i:
        D.wool((-i, -i), (m, -i), (m, 0), (0, 0), (0, m), (-i, m))
        D.poly("M-MEMB", [(m, -i - 1.5), (-i - 1.5, -i - 1.5), (-i - 1.5, m)], None, False)
    _h_rail(D, EDGE)
    q = EDGE + 60                                           # хажуу талын рейк, 90° эргүүлсэн
    D.steel(-r, q - 45, -r + 3, q + 45), D.steel(-r + 3, q - 1.5, -r + 48, q + 1.5), D.steel(-r + 12, q + 2, -4, q + 5), D.steel(-8, q + 2, -4, q + 48)
    D.tape(-4, q, 0, q + 50)
    D.line("M-FAST", (-14, q + 28), (85, q + 28))
    D.steel(-r, -r, EDGE - 45, -r + 3), D.steel(-r, -r + 3, -r + 3, q - 45)                          # булангийн тулгуур өнцөг
    D.bar(-o, -o, m, -o + 4), D.bar(-o, -o + 4, -o + 4, -r - 1)
    y0 = -o + d + j
    D.bar(-o, y0, -o + 4, m), D.bar(-o + 4, y0, -r - 1, y0 + 4)
    D.dim(-o, 0, (m, m + 45)), D.dim(-o + d, y0, (-o, -o - 45), True)
    D.call(1, (220, -o + 2), (260, -o - 65)), D.call(2, (EDGE + 38, -r + 1), (m + 70, -r - 10)), D.call(3, (EDGE + 3.5, -i * 0.6 - 5), (m + 70, -r + 75)), D.call(9, (m - 40, 120), (m + 70, 150))
    if i:
        D.call(5, (m - 90, -i / 2), (m + 70, 40))
    D.note("гадна тал", (-o + 60, -o - 60))


def _d_head(D):
    S, j, o, r = D.S, D.S["J"] / 2, D.S["off"], _back(D.S)
    _v_wall(D, 0, 330), _v_rail(D, 25, 330), _v_bracket(D, 125)
    _v_tray(D, j, 330, True, False)
    D.rect("M-OPNG", INSET, -75, INSET + 70, -10), D.line("M-OPNG", (INSET + 23, -75), (INSET + 23, -190)), D.line("M-OPNG", (INSET + 47, -75), (INSET + 47, -190))
    D.fill(INSET, -10, INSET + 70, 0)
    D.skin((-o - 2, -10), (INSET, -4), (INSET, 0), (-o - 2, -6)), D.bar(-o - 2, -22, -o + 2, -10)
    at = _v_fix(D, 0)
    D.dim(-o, INSET, (-75, -235)), D.dim(-o, 0, (330, 365))
    left, right = -o - 95, WALL + 55
    D.call(1, (-o + 2, 250), (left, 280)), D.call(7, at, (left, 130)), D.call(11, (-o * 0.5, -6), (left, -70)), D.call(2, (-r + 30, 200), (left, 205)), D.call(10, (INSET + 60, -50), (right, -90)), D.call(16, (INSET + 60, -4), (right, 10)), D.call(9, (WALL * 0.7, 250), (right, 280))
    D.call(3, (-6, 95), (right, 100))
    if S["ins"]:
        D.call(5, (-S["ins"] / 2, 210), (right, 190))


def _d_sill(D):
    S, j, o, r = D.S, D.S["J"] / 2, D.S["off"], _back(D.S)
    _v_wall(D, -330, 0), _v_rail(D, -330, -40), _v_bracket(D, -200)
    _v_tray(D, -330, -30 - j, False, True)
    D.rect("M-OPNG", INSET, 12, INSET + 70, 77), D.line("M-OPNG", (INSET + 23, 77), (INSET + 23, 190)), D.line("M-OPNG", (INSET + 47, 77), (INSET + 47, 190))
    D.fill(INSET, 0, INSET + 70, 12)
    D.skin((INSET, 12), (INSET, 8), (-o - 32, -16), (-o - 32, -12)), D.bar(-o - 32, -46, -o - 28, -14)
    D.dim(-o - 30, -o, (-330, -365)), D.dim(-o, 0, (-330, -365))
    left, right = -o - 105, WALL + 55
    D.call(12, (-o * 0.55, -o * 0.0 - 2), (left, 90)), D.call(1, (-o + 2, -250), (left, -280)), D.call(2, (-r + 30, -120), (left, -110)), D.call(10, (INSET + 60, 50), (right, 90)), D.call(16, (INSET + 60, 6), (right, 0)), D.call(3, (-6, -230), (right, -230))
    D.call(9, (WALL * 0.7, -290), (right, -310))
    if S["ins"]:
        D.call(5, (-S["ins"] / 2, -110), (right, -110))


def _d_jamb(D):
    S, j, o, r = D.S, D.S["J"] / 2, D.S["off"], _back(D.S)
    _h_wall(D, -380, 0), _h_rail(D, -EDGE), D.steel(-EDGE + 45, -r, -j - 5, -r + 3)
    _h_tray(D, -380, -j, False, True)
    D.rect("M-OPNG", 10, INSET, 75, INSET + 70), D.line("M-OPNG", (75, INSET + 23), (190, INSET + 23)), D.line("M-OPNG", (75, INSET + 47), (190, INSET + 47))
    D.fill(0, INSET, 10, INSET + 70)
    D.bar(0, -o - 2, 4, INSET), D.bar(4, -o - 2, 16, -o + 2)
    D.dim(-o, INSET, (4, 130), True), D.dim(-EDGE, 0, (WALL, WALL + 40))
    D.call(1, (-300, -o + 2), (-320, -o - 60)), D.call(2, (-EDGE - 40, -r + 1), (-190, -o - 60)), D.call(11, (2, -o * 0.4), (60, -o - 60)), D.call(10, (60, INSET + 35), (230, 160)), D.call(16, (5, INSET + 60), (60, WALL + 50)), D.call(9, (-310, WALL * 0.7), (-320, WALL + 50))
    D.note("гадна тал", (180, -o - 60))


def _d_base(D):
    S, o, r, g = D.S, D.S["off"], _back(D.S), D.S["ground"]
    D.wall(*PR._rect(0, -260, WALL, 230))
    if S["ins"]:
        D.wool(*PR._rect(-S["ins"], 0, 0, 230))
        D.line("M-MEMB", (-S["ins"] - 1.5, 0), (-S["ins"] - 1.5, 230))
    _v_rail(D, 20, 230), _v_bracket(D, 120)
    _v_tray(D, 0, 230, True, False)
    for k in range(6):                                     # нүхтэй тууз тасархай
        w = (r - S["ins"] - 6) / 6
        D.bar(-r + 2 + k * w, 0, -r + 2 + k * w + w * 0.55, 3)
    x = -(r + S["ins"]) / 2
    D.line("A-ANNO-SYMB", (x, -90), (x, -20)), D.line("A-ANNO-SYMB", (x, -20), (x - 8, -38)), D.line("A-ANNO-SYMB", (x, -20), (x + 8, -38))
    D.dim(-o, 0, (230, 265))
    left, right = -o - 95, WALL + 55
    D.call(1, (-o + 2, 170), (left, 190)), D.call(2, (-r + 30, 190), (left, 110)), D.call(13, (-r + 14, 2), (left, 10)), D.call(8, (x, -60), (left, -80)), D.call(9, (WALL * 0.7, 180), (right, 190)), D.call(3, (-6, 90), (right, 100))
    D.note(f"газар: {F._fmt(-g)}", (-o - 40, -190))
    PR._level(D.B, D.p((WALL + 30, 0)), "±0.000")


def _d_top(D):
    S, o, r = D.S, D.S["off"], _back(D.S)
    left, right = -o - 95, WALL + 65
    if S["roof"] == "flat":
        _v_wall(D, -330, 0), _v_rail(D, -330, -30), _v_bracket(D, -150)
        _v_tray(D, -330, -12, False, True)
        D.skin((-o - 30, 42), (WALL + 30, 22), (WALL + 30, 18), (-o - 30, 38)), D.bar(-o - 34, -38, -o - 30, 42), D.bar(WALL + 30, -40, WALL + 34, 22)
        D.rect("M-STEL", -r, 6, WALL, 10)
        x = -(r + S["ins"]) / 2
        D.line("A-ANNO-SYMB", (x, -110), (x, -20)), D.line("A-ANNO-SYMB", (x, -20), (x - 8, -38)), D.line("A-ANNO-SYMB", (x, -20), (x + 8, -38))
        D.call(14, (0, 32), (0, 110))
        D.dim(-o - 32, -o, (-330, -365)), D.dim(-o, 0, (-330, -365))
        D.note("дотогш 3-5%", (WALL - 20, 90))
    else:
        k, i, low = S["k"], S["ins"], -470
        D.wall((0, low), (WALL, low), (WALL, k * WALL), (0, 0))
        if i:
            D.wool((-i, low), (0, low), (0, 0), (-i, -k * i))
            D.line("M-MEMB", (-i - 1.5, low), (-i - 1.5, -k * i))
        _v_rail(D, low, -k * r - 45), _v_bracket(D, -260)
        e, x = -o - 60, -(r + i) / 2
        _v_tray(D, low, -k * o - 30, False, True)
        D.poly("M-TRIM", [(e, k * e), (WALL, k * WALL), (WALL, k * WALL + 90), (e, k * e + 90)])
        D.line("A-ANNO-SYMB", (x, -330), (x, -230)), D.line("A-ANNO-SYMB", (x, -230), (x - 8, -248)), D.line("A-ANNO-SYMB", (x, -230), (x + 8, -248))
        D.call(15, (0, 50), (-90, 130))
        D.dim(-o, 0, (low, low - 35))
        D.note("агаар гарах завсар 30 мм", (-o - 20, low - 35 - D.B.h(7)))
        D.call(8, (x, -310), (left, -270)), D.call(2, (-r + 30, -390), (left, -350)), D.call(1, (-o + 2, -440), (left, -430)), D.call(9, (WALL * 0.7, -420), (right, -430)), D.call(3, (-6, -290), (right, -280))
        if i:
            D.call(5, (-i / 2, -170), (right, -170))
        return
    D.call(1, (-o + 2, -250), (left, -280)), D.call(2, (-r + 30, -210), (left, -190)), D.call(8, (-(r + S["ins"]) / 2, -120), (left, -110)), D.call(9, (WALL * 0.7, -290), (right, -300)), D.call(3, (-6, -180), (right, -190))
    if S["ins"]:
        D.call(5, (-S["ins"] / 2, -90), (right, -90))


def details(S):
    ops = [o for s in S["sides"] for o in S["ops"].get(s, [])]
    out = [("Хэвтээ уулзвар (босоо огтлол)", _d_hjoint), ("Босоо уулзвар (хэвтээ огтлол)", _d_vjoint)]
    if S["B"] and any(q in S["sides"] for s in S["sides"] for q in _beside(s)):
        out.append(("Гадна булан (хэвтээ огтлол)", _d_corner))
    if any(o["type"] == "window" for o in ops):
        out += [("Цонхны дээд тал", _d_head), ("Цонхны доод тал", _d_sill)]
    if ops:
        out.append(("Нүхний хажуу (хэвтээ огтлол)", _d_jamb))
    return out + [("Цоколь", _d_base), ("Парапет" if S["roof"] == "flat" else "Дээврийн цухуйлт", _d_top)]


def detail_sheets(S, x0):
    """М 1:5 зангилаа, хуудсанд 3. Сүүлийнхэд материалын жагсаалт."""
    sc, ds, out, used = 5, details(S), [], set()
    vw = (PR.VIEW[2] - PR.VIEW[0]) * sc
    cw = vw / 3 - 5
    groups = [ds[i:i + 3] for i in range(0, len(ds), 3)]
    if len(groups[-1]) > 2:
        groups.append([])
    k = 0
    for g, group in enumerate(groups):
        B = PR.Builder(sc)
        for i, (name, fn) in enumerate(group):
            C = PR.Builder(sc)
            fn(_Det(C, S))
            bb = M._box(C)
            cx, k = x0 + (i + 0.5) * cw, k + 1
            D = _Det(B, S, cx - (bb[0] + bb[2]) / 2, -bb[1])                # доод ирмэг нэг шугамд
            fn(D)
            used |= D.used
            M._title(B, f"{k}. {name}  М 1:{sc}", cx, -B.h(9), 3.0)
        if g == len(groups) - 1:
            PR._table(B, x0 + cw * len(group) + B.h(8), B.h(110), "Зангилааны материал", [("№", 10), ("Материал", 104)], [(str(n), s) for n, s in legend(S).items() if n in used], row_mm=6)
        out.append(B)
        x0 += vw + 8000
    return out


def blank_sheets(S, rows, x0):
    """Дэлгээс: зүсэлттэй кассет бүр ба хамгийн олон 3 энгийн кассет. Тасархай биш улаан шугам = эвхээс."""
    plain = sorted((r for r in rows if not r["cut"]), key=lambda r: -r["n"])[:3]
    todo = plain + [r for r in rows if r["cut"]]
    if not todo:
        return []
    d = S["d"]
    far, tall = max(r["blank"][0] for r in todo), max(r["blank"][1] for r in todo)
    sc = next((s for s in (10, 15, 20, 25, 30, 40, 50) if far / s <= 100 and tall / s <= 72), 50)
    rh = tall / sc + 30
    per = max(1, int(248 // rh)) * 3
    per = math.ceil(len(todo) / math.ceil(len(todo) / per))
    out = []
    for g in range(0, len(todo), per):
        B = PR.Builder(sc)
        for i, r in enumerate(todo[g:g + per]):
            p, (bw, bh) = r["p"], r["blank"]
            ox, oy = x0 + B.h(20 + 128 * (i % 3)), -B.h(rh * (i // 3 + 1) - 16)

            def P(s, t):
                return ox + d + s, oy + d + t
            w, h = p["len"], p["wid"]
            loops = [[(s - p["at"][0], t - p["at"][1]) for s, t in lp] for lp in p["loops"]]
            if not r["cut"]:
                c = d
                B.pl("M-PANL", [P(*q) for q in ((0, -c), (w, -c), (w, 0), (w + c, 0), (w + c, h), (w, h), (w, h + c), (0, h + c), (0, h), (-c, h), (-c, 0), (0, 0))])
                B.pl("M-FOLD", [P(*q) for q in PR._rect(0, 0, w, h)])
                if S["kind"] == "acm":                       # өлгүүрийн ховил хажуугийн эвхээст
                    k = max(1, math.ceil((h - 100) / 500))
                    for x in (-c / 2, w + c / 2):
                        for q in range(k + 1):
                            B.circle("M-FAST", P(x, 50 + (h - 100) * q / k), 6)
            else:
                for lp in loops:
                    B.pl("M-FOLD", [P(*q) for q in lp])
                    B.pl("M-PANL", [P(*q) for q in _grow(lp, d)])
            pts = [q for lp in loops for q in lp]
            base = -d
            F._chain(B, M._apart([q[0] for q in pts]), True, base, base - B.h(5), P)
            F._chain(B, M._apart([q[1] for q in pts]), False, base, base - B.h(5), P)
            if r["cut"]:
                B.text("A-ANNO-TEXT", f"{r['mark']}: {r['len']:.0f}x{r['wid']:.0f}, {r['n']} ш, зүсэлттэй", P(w / 2, h + d + B.h(4)), 2.5)
            else:
                B.text("A-ANNO-TEXT", f"{r['mark']}: {r['n']} ш, дэлгээс {bw:.0f}x{bh:.0f}", P(w / 2, h + d + B.h(4)), 2.5)
        out.append((B, sc))
        x0 += B.h(400) + 15000
    return out


def _grow(lp, d):
    """Битүү контурыг материалаас гадагш d-ээр (нүх бол нүх рүү). _loops-ийн чиглэл: материал зүүн талд."""
    n = len(lp)
    sides = []
    for a, b in zip(lp, lp[1:] + lp[:1]):
        L = math.dist(a, b)
        nx, ny = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
        sides.append(((a[0] + nx * d, a[1] + ny * d), (b[0] - a[0], b[1] - a[1])))
    out = []
    for i in range(n):
        (p, u), (q, v) = sides[i - 1], sides[i]
        k = u[0] * v[1] - u[1] * v[0]
        if abs(k) < 1e-6:
            out.append(q)
            continue
        t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / k
        out.append((p[0] + u[0] * t, p[1] + u[1] * t))
    return out


def table_sheets(S, rows, ps, frames, x0):
    B, out, x, col, per = PR.Builder(1), [], x0, 0, 37
    cols = [("Марк", 13), ("Нүүр, мм", 24), ("Дэлгээс, мм", 25), ("Тоо", 11), ("м²", 15), ("Жин, кг", 16), ("Тайлбар", 18)]
    lines = [(r["mark"], f"{r['len']:.0f}x{r['wid']:.0f}", f"{r['blank'][0]:.0f}x{r['blank'][1]:.0f}", str(r["n"]), f"{r['area']:.2f}", f"{r['kg']:.0f}", r["note"]) for r in rows]
    lines.append(("Нийт", "", "", str(sum(r["n"] for r in rows)), f"{sum(r['area'] for r in rows):.1f}", f"{sum(r['kg'] for r in rows):.0f}", ""))

    def flush():
        nonlocal B, x, x0, col
        out.append(B)
        x0 += 385 + 15000
        B, x, col = PR.Builder(1), x0, 0
    chunks = [lines[i:i + per] for i in range(0, len(lines), per)]
    if len(chunks) > 1 and len(chunks[-1]) < 4:                       # сүүлийн баганад ганц мөр үлдээхгүй
        chunks[-2:] = [chunks[-2][:-6], chunks[-2][-6:] + chunks[-1]]
    for i, c in enumerate(chunks):
        if col == 3:
            flush()
        PR._table(B, x, 0, "Кассетны түүвэр" + (f" ({i + 1}/{len(chunks)})" if len(chunks) > 1 else ""), cols, c, row_mm=5.6)
        x += 125
        col += 1
    if col == 3:
        flush()
    y = PR._table(B, x, 0, "Материалын жагсаалт", [("Нэр", 80), ("Нэгж", 11), ("Цэвэр", 15), ("Захиалах", 19)], [(n, u, f"{v:.0f}", f"{w:.0f}") for n, u, v, w in extras(S, ps, frames)], row_mm=6)
    y -= 8
    for s in notes(S, ps):
        for line in PR._wrap(s, 74):
            B.text("A-ANNO-TABL", line, (x, y), 2.5, align="l")
            y -= 4.5
        y -= 1.5
    out.append(B)
    return out


def notes(S, ps):
    name, nst = KINDS[S["kind"]][0], nest(S, ps)
    out = [f"Хавтан: {name}, {S['thick']:g} мм, гүн {S['d']:.0f} мм, заадас {S['J']:.0f} мм.", f"Хананаас хавтангийн гадна гадаргуу хүртэл {S['off']:.0f} мм: дулаалга {S['ins']:.0f}, агаарын зай {AIR:.0f}, кассет {S['d']:.0f}."]
    if S["color"]:
        out.append("Өнгө: " + (S["color"] if S["color"].startswith("RAL") else F.COLORS[S["color"]][0].lower() + ", RAL кодыг дээжээр сонгоно") + ".")
    if nst:
        out.append(f"Хуудасны эсгүүр: {nst['n']} ш, ашиглалт {nst['use'] * 100:.0f}%, бүх кассет хээний нэг чиглэлтэй. Нүхний хажуу, тавцангийн материал тусдаа.")
    out += ["м² нь кассетны нүүрний цэвэр талбай, заадас ороогүй. Дэлгээс = нүүр + 2 эвхээс, нугалаасын нөөцийг үйлдвэрлэгч тооцно.", f"Цонхны хүрээ хананы гадна нүүрнээс {INSET:.0f} мм дотогш гэж авсан.",
            "Захиалахын өмнө хана, нүхний хэмжээг газар дээр нь шалгана."]
    if S["assumed"]:
        out.append("Хэлээгүй тул JARVIS сонгосон: " + ", ".join(S["assumed"]) + ".")
    if S["kind"] == "acm":
        out.append("Композитын дүүргэгчийн галын зэрэглэлийг (FR, A2) барилгын өндөр, зориулалтад нийцүүлж мэргэжлийн байгууллагаар шалгуулна.")
    return out + [ENGINEER]


def _fit(make, x0):
    for sc in SCALES:
        B = make(sc, x0)
        b = M._box(B)
        if (b[2] - b[0]) / sc <= PR.VIEW[2] - PR.VIEW[0] - 4 and (b[3] - b[1]) / sc <= PR.VIEW[3] - PR.VIEW[1] - 4:
            break
    return B, sc


def build(S, project="", author="JARVIS"):
    layers, colors = I.palette(S)
    PR.LAYERS.update(LAYERS), PR.LAYERS.update(layers)
    PR._COLORS.update(COLORS), PR._COLORS.update(colors)
    ps, cover = pieces(S)
    rows, frames = schedule(S, ps), {s: frame(S, s) for s in S["sides"]}
    made, x0, lost = [], 0.0, []

    def add(title, B, sc):
        nonlocal x0
        made.append((title, B, sc))
        x0 = max(PR._bbox(B.ops)[2], x0 + (PR.VIEW[2] - PR.VIEW[0]) * sc) + 15000 + (PR.VIEW[2] - PR.VIEW[0]) * sc / 2

    def tag(s):
        return " " + name_of(S, s).split(" (")[0].replace("Фасад ", "") if S["B"] else ""
    for s in S["sides"]:
        B, sc = _fit(lambda c, x: side_sheet(S, s, ps, c, x), x0)
        lost += B.lost
        add("Хавтангийн хуваалт" + tag(s), B, sc)
    for s in S["sides"]:
        add("Каркас" + tag(s), *_fit(lambda c, x: frame_sheet(S, s, frames[s], c, x), x0))
    for name, got in (("Зангилаа", [(B, 5) for B in detail_sheets(S, x0)]), ):
        for i, (B, sc) in enumerate(got):
            add(name + f" {i + 1}", B, sc)
    for name, B, sc in I.sheets(S, frames, x0, _Det, legend(S)):
        add(name, B, sc)
    got = blank_sheets(S, rows, x0)
    for i, (B, sc) in enumerate(got):
        add("Кассетны дэлгээс" + (f" {i + 1}" if len(got) > 1 else ""), B, sc)
    got = table_sheets(S, rows, ps, frames, x0)
    for i, B in enumerate(got):
        add("Хавтангийн тоо, материал" + (f" {i + 1}" if len(got) > 1 else ""), B, 1)
    sheets, model, bad = [], [], []
    for k, (title, B, sc) in enumerate(made):
        bb = M._box(B)
        info = {"project": project or title_of(S), "sheet_title": title, "scale": f"1:{sc}" if sc > 1 else "-", "sheet": f"{k + 1}/{len(made)}", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        sheets.append({"name": f"{k + 1:02d} {title}"[:31], "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), "sc": sc, "paper": PR.title_block(info), "bbox": bb, "ops": B.ops, "scale": info["scale"]})
        model += B.ops
        bad += PR.text_overlaps(B.ops)
    res = {"model": model, "sheets": sheets, "sc": made[0][2], "types": {}, "rgb": dict(COLORS, **colors), "describe": f"{len(sheets)} хуудас, {total(rows)}"}
    res["checks"] = checks(S, ps, cover, rows, frames, lost)
    res["checks"].append(("warn" if bad else "pass", "Бичиг давхцаагүй", f"{len(bad)} бичиг ойрхон ({', '.join(bad[:3])})" if bad else "зөв"))
    res["metal"] = {"rows": rows, "pieces": ps, "frames": frames}
    return res


def title_of(S):
    size = f"{S['L'] / 1000:g}x{S['B'] / 1000:g}" + (f"x{S['H'] / 1000:g}" if S["src"] == "size" else "") if S["B"] else f"{S['L'] / 1000:g}x{S['H'] / 1000:g}"
    return f"Металл фасад, {size} м"


def total(rows):
    return f"{sum(r['n'] for r in rows)} кассет, {sum(r['area'] for r in rows):.1f} м², {sum(r['kg'] for r in rows) / 1000:.1f} т"


def checks(S, ps, cover, rows, frames, lost=()):
    out = [("warn", "Конструкцийн тооцоо", "хийгээгүй: салхи, анкер, рейк, кронштейны алхмыг инженер батална")]
    need = sum(wall_area(S, s) for s in S["sides"]) / 1e6
    out.append(("fail" if abs(need - cover / 1e6) > max(0.05, need * 0.002) else "pass", "Хавтан фасадыг бүрэн бүрхсэн", f"фасад {need:.1f} м², модуль {cover / 1e6:.1f} м², кассетны нүүр {sum(p['area'] for p in ps):.1f} м²"))
    bad = [o for s in S["sides"] for o in S["ops"].get(s, []) if o["u0"] < 0 or o["u1"] > M.length(S, s) or o["z1"] > min(top_at(S, s, o["u0"]), top_at(S, s, o["u1"]))]
    out.append(("fail" if bad else "pass", "Цонх, хаалга хананд багтсан", f"{len(bad)} нүх хананаас гарсан" if bad else "багтсан"))
    if S["dropped"]:
        out.append(("fail", "Хэлсэн цонх, хаалга бүгд орсон", "; ".join(S["dropped"])))
    hit = 0
    for s in S["sides"]:
        for u, a, b in frames[s][0]:
            hit += any(o["u0"] - 1 < u < o["u1"] + 1 and a < o["z1"] - 1 and b > o["z0"] + 1 for o in S["ops"].get(s, []))
    out.append(("fail" if hit else "pass", "Рейк нүх огтлоогүй", f"{hit} рейк нүхэн дээр" if hit else "зөв"))
    loose = [p["mark"] for s in S["sides"] for p in ps if p["side"] == s and not any(p["at"][0] - 160 <= u <= p["at"][0] + p["len"] + 160 and a < p["at"][1] + p["wid"] and b > p["at"][1] for u, a, b in frames[s][0])]
    out.append(("warn" if loose else "pass", "Кассет бүр рейктэй", ", ".join(dict.fromkeys(loose)) + ": нэмэлт рейк хэрэгтэй" if loose else "зөв"))
    nst = nest(S, ps)
    out.append(("pass" if nst else "fail", "Кассет хуудаснаас гарна", f"{nst['n']} хуудас {nst['sheet'][0]}x{nst['sheet'][1]}, ашиглалт {nst['use'] * 100:.0f}%" if nst else "дэлгээс нь хуудаснаас том"))
    if S["kind"] == "acm":
        grow = max(p["len"] for p in ps) / 1000 * 2.4
        out.append(("pass" if grow < S["J"] else "warn", "Заадас дулааны тэлэлтэд хүрэлцэнэ", f"тэлэлт {grow:.1f} мм (100°C), заадас {S['J']:.0f} мм"))
    thin = sorted({p["mark"] for p in ps if min(p["len"], p["wid"]) < THIN or any(c[1] - c[0] < THIN or max(c[3] - c[2], c[5] - c[4]) < THIN for c in p["cells"])}, key=lambda m: int(m[1:]))
    out.append(("warn" if thin else "pass", f"{THIN:.0f} мм-ээс нарийн хэсэг алга", ", ".join(thin[:8]) + ": нугалах, бэхлэхэд хүндрэлтэй" if thin else "зөв"))
    if S["roof"] != "flat" and S["over"] < S["off"] + 50:
        out.append(("warn", "Дээврийн цухуйлт хавтанг бүрхэнэ", f"цухуйлт {S['over']:.0f} мм, хавтан хананаас {S['off']:.0f} мм гарна"))
    if S.get("decks"):
        out.append(("warn", "Тагт, террас", f"{S['decks']} тагт, террасын уулзвар ороогүй: тэнд хавтанг газар дээр нь тааруулна"))
    if lost:
        out.append(("warn", "Кассет бүр дээр марк бичигдсэн", f"{len(lost)} жижиг хэсэгт багтаагүй: {', '.join(list(dict.fromkeys(lost))[:8])} (түүвэрт бий)"))
    return out


def describe(S, rows):
    n = {k: sum(o["type"] == k for s in S["sides"] for o in S["ops"].get(s, [])) for k in ("gate", "door", "window")}
    ops = ", ".join(f"{n[k]} {name}" for k, name in (("gate", "том хаалга"), ("door", "хаалга"), ("window", "цонх")) if n[k])
    lines = [f"{title_of(S)}: {total(rows)}.", f"{KINDS[S['kind']][0].capitalize()}, модуль ≤{S['w']:.0f}x{S['h']:.0f}, заадас {S['J']:.0f}, дулаалга {S['ins']:.0f} мм, хана {WALLS[S['wall']][0]}.",
             f"Нүх: {ops or 'байхгүй'}." + (" Багтаагүй: " + "; ".join(S["dropped"]) + "." if S["dropped"] else "")]
    if len(S["sides"]) < 4 and S["B"]:
        lines.append("Зөвхөн: " + ", ".join(F.SIDE_MN[s] for s in S["sides"]) + " тал.")
    if S["assumed"]:
        lines.append("Та хэлээгүй тул миний сонгосон: " + ", ".join(S["assumed"]) + ".")
    return "\n".join(lines + [ENGINEER])


NAME = "Фасадын металл хавтан"
XLSX = "fasad_havtan_tuuver.xlsx"
HELP = ("Өөрчлөх бол: \"kassetiig 1200x600 bolgo\", \"havtangiig bosoo bolgo\", \"havtangiig gan kasset bolgo\", \"havtangiin zaadas 10 mm bolgo\", \"havtangiin dulaalga 150 mm bolgo\", "
        "\"havtang zuvhun urd tald bolgo\", \"hanaig beton bolgo\", \"hanaig toosgo bolgo\".")
ASK = ("Барилгын хэмжээг хэлээрэй: урт x өргөн x өндөр, метрээр. Жишээ: \"20x12x9 fasadiin kompozit havtangiin zurag zur, 12 tsonh 1.5x1.5\". Нэг хана бол \"18x7 fasadiin kassetiin zurag zur\". "
       "Эсвэл JARVIS-ийн зурсан планаа AutoCAD-д нээгээд \"fasadiin metal havtangiin zurag gargaa\" гэж бичээрэй. Агуулахын сэндвич хавтан бол \"sendvich havtan\" гэж хэлнэ.")


def write_xlsx(S, res, path):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb, got = Workbook(), res["metal"]

    def table(ws, head, lines):
        ws.append(head)
        for c in ws[ws.max_row]:
            c.font = Font(bold=True)
        for r in lines:
            ws.append(r)
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(10, min(56, max(len(str(c.value or "")) for c in col) + 2))
    ws = wb.active
    ws.title = "Кассет"
    table(ws, ["Марк", "Өргөн, мм", "Өндөр, мм", "Дэлгээс өргөн", "Дэлгээс өндөр", "Тоо, ш", "Цэвэр м²", "Жин, кг", "Тайлбар"],
          [[r["mark"], round(r["len"]), round(r["wid"]), round(r["blank"][0]), round(r["blank"][1]), r["n"], round(r["area"], 2), round(r["kg"], 1), r["note"]] for r in got["rows"]])
    n = ws.max_row
    ws.append(["Нийт", "", "", "", "", f"=SUM(F2:F{n})", f"=SUM(G2:G{n})", f"=SUM(H2:H{n})", ""])
    where = {}
    for p in got["pieces"]:
        k = (F.SIDE_MN[p["side"]], p["mark"])
        where[k] = where.get(k, 0) + 1
    table(wb.create_sheet("Талаар"), ["Тал", "Марк", "Тоо, ш"], [[a, b, v] for (a, b), v in where.items()])
    table(wb.create_sheet("Материал"), ["Нэр", "Нэгж", "Цэвэр", "Захиалах"], [[a, b, round(c, 1), d] for a, b, c, d in extras(S, got["pieces"], got["frames"])])
    wb.save(str(path))
    return path
