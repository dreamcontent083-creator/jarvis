"""JARVIS: "Хөнгөн ган каркас" (LGS, ЛСТК) байшин. Нимгэн цайрдсан C, U профилийн ойрхон босоо, фермэн дээвэр. Дурын хэмжээ, 1-3 давхар, 7 хэлбэр.

"14x11 hungun gan karkas baishin zur", "12x9 lgs baishin zur"        → 3D, ханын самбарын план, дам нуруу, фермийн план, огтлол, самбар ба ферм бүрийн зураг, зангилаа, түүвэр, Excel
"dorvoljin lgs baishin 12x8 zur", "3-r zagvaraar 15x12 lgs baishin zur", "lgs zagvar haruul"
"2 davhar bolgo", "naluu 35 gradus bolgo", "alham 400 bolgo", "tsuhuilt 600", "profiliig 150 bolgo", "tsonh 1.8x1.5 bolgo", "dorvoljin bolgo"    → засвар
"karkasiin render hii", "ongolgootoi render hii"                     → Blender рендер (blender/jarvis_lgs.py)

Метал каркас (jarvis_frame) нь том дам нуруу, баганатай; энэ нь ханаараа даадаг өөр хийц. Хөдөлгүүр нэг: хэлбэр зөвхөн жигүүр (тэгш өнцөгт, нурууны чиглэл) ба гадна хүрээг өгнө,
хана, нүх, ферм, дам нуруу бүгд түүнээс гарна. Зураг, 3D, рендер, түүвэр бүгд НЭГ элементийн жагсаалтаас (members).

Координат мм: x 0..L баруун тийш, y 0..B урдаас хойш, z 0 = 1-р давхрын шал (суурийн дээд тал). Элемент = төв шугам + nrm (самбарын хавтгайд перпендикуляр чиглэл) + d (nrm дагуу, хавтгай дотор) хэмжээ.
Профилийг LOADS-ийн ачаалал, S350GD гангаар ЗӨВХӨН хялбаршуулсан шахалт, нугалалт, хотойлтоор УРЬДЧИЛЖ сонгоно. Газар хөдлөлт, тогтворжилт, холбоос, суурийг тооцоогүй: инженер заавал тооцож батална.
"""
import math
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_facade as F
import jarvis_frame as K
import jarvis_gwall as W_
import jarvis_iso as I
import jarvis_metal as M

HEALTH = [
    ("draw", "Хөнгөн ган каркас, огтлолцсон дээвэр", "14x11 hungun gan karkas baishin zur", {"sheets": 9}),
    ("draw", "Хөнгөн ган каркас, дөрвөлжин", "12x8 dorvoljin lgs baishin zur", {"sheets": 8}),
    ("draw", "Хөнгөн ган каркас, 2 давхар Г хэлбэр", "15x12 2 davhar g helbertei lstk baishin zur", {"sheets": 11}),
    ("draw", "Хөнгөн ган каркас, дөрвөн налуу", "13x9 dorvon naluu hungun metal karkas baishin zur", {"sheets": 8}),
    ("draw", "Хөнгөн ган каркасын загварууд", "lgs baishingiin zagvar haruul", {"files": "png"}),
    ("draw", "Хөнгөн ган каркас, засвар", ["14x11 hungun gan karkas baishin zur", "dorvoljin bolgo", "2 davhar bolgo"], {"sheets": 11}),
    ("blender", "Хөнгөн ган каркасын рендер", "12x9 lgs baishin render hii turgen", {"files": "png", "count": 2}),
]

NAME, WHAT, XLSX, SCRIPT = "Хөнгөн ган каркас байшин", "Хөнгөн ган каркасын", "hongon_gan_tuuver.xlsx", "jarvis_lgs.py"
# Урьдчилсан ачаалал, кПа (байнгын, ашиглалтын / цасны), салхи, итгэлцүүр
LOADS = {"floor": (1.5, 2.0), "roof": (0.8, 1.5), "wind": 0.6, "gd": 1.35, "gl": 1.5, "wall": 0.6}
FY, E, EFF = 350.0, 210000.0, 0.7          # EFF: нимгэн ханын орон нутгийн матралтын хялбаршуулсан бууралт
ENGINEER = "Профиль урьдчилсан. Даац, салхи, газар хөдлөлт, холбоос, суурийг инженер заавал тооцож батална."
THICK = (1.2, 1.5, 2.0, 2.5)
TW, HEEL, DECK, FLAT = 100.0, 250.0, 22.0, 3.0     # фермийн зузаан; хана дээрх фермийн өндөр (дулаалга зузаан хэвээр орно); шалны хавтан; хавтгай дээврийн налуу, %
SPAN_F, SPAN_R = 5200.0, 12000.0                   # тулгууртай хананы хоорондох хамгийн их зай: шал, ферм

# Төрөл: марк, нэр, өнгө
ROLES = {
    "stud": ("С", "Босоо", (96, 140, 186)), "jack": ("СН", "Нүхний босоо", (60, 104, 160)), "track": ("Н", "Доод, дээд налуур", (70, 90, 112)), "head": ("ДД", "Нүхний дээд дам нуруу", (196, 84, 48)),
    "sill": ("Ц", "Цонхны доод хөндлөвч", (120, 150, 120)), "brace": ("Х", "Ташуу тууз", (150, 60, 90)), "strap": ("Т", "Хэвтээ тууз", (150, 140, 180)),
    "post": ("Б", "Саравчны багана", (60, 80, 130)), "beam": ("ДН", "Саравчны дам нуруу", (222, 128, 44)), "joist": ("ШД", "Шалны дам нуруу", (214, 160, 60)), "rim": ("ЗН", "Шалны захын налуур", (160, 120, 60)),
    "tc": ("ФД", "Фермийн дээд бүс", (180, 70, 60)), "bc": ("ФС", "Фермийн доод бүс", (150, 84, 70)), "web": ("ФТ", "Фермийн тулаас", (206, 150, 130)), "ledger": ("Л", "Ферм тулах хөндлөвч", (110, 100, 160)),
    "hip": ("ХН", "Хавирга, ендовын налуур", (40, 140, 150)), "ridge": ("НХ", "Уртааш холбоос", (90, 150, 150)), "barge": ("ЗФ", "Захын налуу дам нуруу", (190, 100, 80)), "look": ("ГХ", "Цухуйлтын хөндлөвч", (170, 140, 100)),
    "fascia": ("ДХ", "Дээврийн захын налуур", (100, 110, 120)), "purlin": ("Р", "Дээврийн рейк, Ω", (130, 130, 130)),
}
KINDS = {
    "cross": ("Огтлолцсон хос налуу", "Гол байр, урагш гарсан жигүүр, үүдний жижиг дээвэр", ["огтлолц", "ogtlolts", "ogtlolc", "кросс", "kross", "cross", "зурган дээрх", "zurgan deerh", "зураг шиг", "zurag shig", "zurag deerh"]),
    "gable": ("Хос налуу", "Энгийн тэгш өнцөгт байр, 2 тийш налуу дээвэр", ["хос налуу", "hos naluu", "хоёр налуу", "hoyor naluu", "hoer naluu", "2 налуу", "2 naluu", "gable"]),
    "ell": ("Г хэлбэр", "Хоёр жигүүр, ендовтой хос налуу дээвэр", ["г хэлбэр", "g helber", "г-хэлбэр", "g-helber", "l helber"]),
    "tee": ("Т хэлбэр", "Голдоо урагш гарсан жигүүртэй", ["т хэлбэр", "t helber", "т-хэлбэр", "t-helber"]),
    "hip": ("Дөрвөн налуу", "4 тийш налуу дээвэр, салхинд тогтвортой", ["дөрвөн налуу", "dorvon naluu", "durvun naluu", "dorwon naluu", "4 налуу", "4 naluu"]),
    "shed": ("Нэг налуу", "Орчин үеийн нэг тийш налуу дээвэр", ["нэг налуу", "neg naluu", "1 налуу", "1 naluu"]),
    "box": ("Дөрвөлжин", "Тэгш өнцөгт, хавтгай дээвэр, парапеттай", ["дөрвөлжин", "dorvoljin", "durvuljin", "dorvoljn", "dorwoljin", "dorjoljin", "durvoljin", "тэгш өнцөгт", "tegsh ontsogt", "tegsh untsugt", "хавтгай дээв", "havtgai deev", "havtgai deew", "тэгш дээв", "tegsh deev",
                                                                        "шулуун", "shuluun", "хайрцаг", "hairtsag", "минимал", "minimal"]),
}
ORDER = tuple(KINDS)
SEEK = ("hip", "shed", "gable", "ell", "tee", "cross", "box")       # "dorvoljin hos naluu": дээвэр нь хүчтэй

LGSW = ["lgs", "лгс", "лстк", "lstk", "хөнгөн ган", "hongon gan", "hungun gan", "hungen gan", "хөнгөн метал", "hongon metal", "hungun metal", "хөнгөн төмөр", "hongon tomor", "hungun tumur", "hungun tomor",
        "нимгэн ган", "nimgen gan", "нимгэн профил", "nimgen profil", "цайрдсан профил", "tsairdsan profil", "цайрдсан ган", "tsairdsan gan", "light gauge", "light steel"]
WHOLE = K.HOUSEW + K.FRAMEW + ["барилг", "barilg", "хийц", "hiits", "3d"]
NOT = ["сэндвич", "sendvich", "sendwich", "sandwich", "сип!", "sip!", "хибрид", "hibrid", "hybrid", "модон карк", "modon kark", "интерьер", "interior", "хавтан", "havtan", "дээврийн төм", "deevriin tom", "deeveriin tom", "sketchup", "скетчап", "аргачлал", "argachlal",
       "үнэ!", "une!", "мэдээ", "medee", "хай!", "hai!", "өрөөний", "oroonii", "uruunii", "агуулах", "aguulah", "ангар", "angar"]
LIVEW = ["давхар", "davhar", "налуу", "naluu", "градус", "gradus", "цухуй", "tsuhui", "алхам", "alham", "өндөр", "ondor", "undur", "өндр", "ondr", "undr", "профил", "profil", "цонх", "tsonh", "саравч", "saravch", "довжоо", "dovjoo", "хэмжээ", "hemjee",
         "өнгөлгөө", "ongolgoo", "ungulguu"] + K.STYLEW
SCALES = (40, 50, 75, 100, 125, 150, 200, 250)


# ---------- Хүсэлт ----------
def _norm(text):
    t = K._norm(text)
    q = r"(?:хос|хоёр|нэг|дөрвөн|hos|hoyor|neg|dorvon|durvun|[124])\s+(?:налуу|naluu)\w*"
    return re.sub(r"\s+", " ", re.sub(rf"(?:{q}|(?:г|т|g|t)\s*(?:хэлбэр|helber)\w*|[^\W\d]\w*)\s+(?:биш|bish)(?!\w)", " ", t)).strip()      # "dugui bish dorvoljin" → "dorvoljin"


def about(t, has):
    return has(t, LGSW) and not has(t, NOT)


def request(text, has, live=False):
    """{"do": "draw" | "edit" | "show" | "render"} эсвэл None. live: сүүлд нь хөнгөн ган каркас зурсан."""
    t = _norm(text)
    size, ours = re.search(r"\d\s*x\s*\d", t), about(t, has)
    if ours and has(t, K.SHOWW) and has(t, K.STYLEW + K.SHOWW[4:]) and not size:
        return {"do": "show", "what": "lgs"}
    if has(t, K.RENDERW):
        if not has(t, NOT) and (ours or live and (has(t, K.FRAMEW + ["өнгөлгөө", "ongolgoo", "ungulguu", "гадна", "gadna"]) or len(t.split()) <= 3)):
            only = "frame" if has(t, ["каркасын", "karkasiin", "karkasin", "зөвхөн каркас", "zovhon karkas", "zuvhun karkas"]) else "house" if has(t, ["өнгөлгөө", "ongolgoo", "ungulguu", "гадна", "gadna"]) else "both"
            return {"do": "render", "what": only}
        return None
    if live and has(t, M.EDIT) and has(t, LIVEW + W_.WORDS + ["фасад", "fasad", "facade", "гадна", "gadna", "дулаан", "dulaan"] + LGSW + K.FRAMEW + [w for k in ORDER for w in KINDS[k][2]] + (["bolgo", "болго"] if size else [])) and not has(t, NOT):
        got = changes(t, has)
        if got:
            return {"do": "edit"}
    if ours and (has(t, M.TASK) or size) and (has(t, WHOLE) or size or kind_of(t, has)):
        return {"do": "draw"}
    return None


def kind_of(t, has):
    m = re.search(r"(?<![\dx.])([1-7])\s*-?\s*(?:р|r|dugaar|дугаар)\w*\s*(?:загвар|zagvar|хэлбэр|helber|төр|tor|tur|дизайн|dizain)", t)
    if m:
        return ORDER[int(m.group(1)) - 1]
    return next((k for k in SEEK if has(t, KINDS[k][2])), None)


SIZE = M.NUM + "x" + M.NUM + r"(?:x" + M.NUM + ")?"


def changes(text, has):
    """Хэлсэн сонголтууд."""
    t, out = _norm(text), {}
    w = re.search(r"(?:цонх|tsonh)\w*\s*(?:хэмжээ\w*|hemjee\w*)?\s*(?:ийг|iig)?\s*" + M.NUM + "x" + M.NUM, t) or re.search(M.NUM + "x" + M.NUM + r"\s*(?:м|m|мм|mm)?\s*(?:хэмжээтэй|hemjeetei)?\s*(?:цонх|tsonh)", t)
    if w:
        a, b = M._mm(w.group(1), 10), M._mm(w.group(2), 10)
        if 400 <= a <= 3600 and 400 <= b <= 2400:
            out["win"] = (a, b)
        t = t[:w.start()] + " " + t[w.end():]
    m = re.search(SIZE, t)
    if m:
        out["L"], out["B"] = M._mm(m.group(1), 200), M._mm(m.group(2), 200)
    base = K.changes(re.sub(SIZE, " ", t), has)
    for k in ("n", "H", "over"):
        if k in base:
            out[k] = base[k]
    k = kind_of(t, has)
    if k:
        out["kind"] = k
    m = re.search(M.NUM + r"\s*(?:°|градус|gradus)", t) or re.search(r"(?:налуу|naluu)\w*\s*" + M.NUM + r"(?!\s*(?:м|m|давх|davh))", t)
    if m and 1 <= M._n(m.group(1)) <= 60:
        out["deg"] = M._n(m.group(1))
    m = re.search(r"(?:алхам|alham|alkham)\w*\s*(?:нь|ni)?\s*(\d{3})(?!\d)", t) or re.search(r"(?<!\d)(\d{3})\s*(?:мм|mm)?\s*(?:алхам|alham|alkham)", t)
    if m and 300 <= int(m.group(1)) <= 625:
        out["step"] = float(m.group(1))
    m = re.search(r"(?:профил|profil)\w*\s*(?:c|с)?\s*(100|150|200)(?!\d)", t) or re.search(r"(?<!\d)(?:c|с)?(100|150|200)\s*(?:мм|mm|-?ийн|-?iin)?\s*(?:профил|profil)", t)
    if m:
        out["prof"] = float(m.group(1))
    if has(t, ["саравч", "saravch", "довжоо", "dovjoo"]):
        out["porch"] = not re.search(r"(?:саравч|saravch|довжоо|dovjoo)\w*(?:гүй|gui|\s*(?:хас|has|авч ха|avch ha))", t)
    wall = W_.changes(t, has)
    if wall:
        out["wall"] = wall
    return out


def defaults(kind, n, L, B):
    return {"deg": {"cross": 38.0, "gable": 30.0, "ell": 32.0, "tee": 35.0, "hip": 26.0, "shed": 8.0, "box": round(math.degrees(math.atan(FLAT / 100)), 1)}[kind], "over": 0.0 if kind == "box" else 500.0, "H": 2800.0, "step": 600.0, "prof": None, "win": (1500.0, 1400.0), "wall": {},
            "porch": kind == "cross"}


def parse(text, has):
    """Хэлсэн хэмжээ, хэлбэрээр spec. "ene plang ..." гэж хэмжээгүй хэлсэн бол None: зурсан планаас авна."""
    t, got, assumed = _norm(text), changes(text, has), []
    if "L" not in got and has(t, ["энэ", "ene!", "зурсан", "zursan", "план", "plan", "дээрх", "deerh"]):
        return None
    kind, n = got.get("kind") or "cross", got.get("n") or 1
    if "L" not in got:
        got["L"], got["B"] = {"box": (12000.0, 8000.0), "shed": (12000.0, 8000.0), "gable": (12000.0, 9000.0), "hip": (13000.0, 9000.0)}.get(kind, (14000.0, 11000.0))
        assumed.append(f"хэмжээ {got['L'] / 1000:g}x{got['B'] / 1000:g} м")
    if "n" not in got:
        assumed.append("1 давхар")
    if "kind" not in got:
        assumed.append("огтлолцсон хос налуу загвар")
    S = dict(defaults(kind, n, got["L"], got["B"]), n=n, kind=kind, src="size", ops=None, assumed=assumed)
    S.update(got)
    S["set"] = sorted(got)
    return finish(S)


def from_plan(plan):
    """Зурсан байшингийн гадна хэмжээ, давхар, дээвэр, цонх хаалганы жинхэнэ байрлалаар."""
    g, L, B, n = F.roof_geo(plan), plan["w"] * 1000.0, plan["d"] * 1000.0, len(plan["levels"])
    plain = not plan.get("yards") and not plan.get("form")
    kind = "ell" if plan.get("form") == "ell" else {"gable": "gable", "hip": "hip", "flat": "box"}.get(g["kind"], "gable")
    S = dict(defaults(kind, n, L, B), L=L, B=B, n=n, kind=kind, src="plan", ops=None, set=["L", "B", "n", "kind"], assumed=["хэмжээ, давхрыг зурсан планаас"])
    if g["kind"] in ("gable", "hip"):
        S["deg"], S["over"] = round(math.degrees(math.atan(g["slope"])), 1), min(800.0, g["over"])
    S["H"] = min(3600.0, max(2400.0, plan.get("storey", 3.0) * 1000.0 - 200.0))
    if plain:
        S["ops"] = {s: [(o["li"], o["u0"], o["u1"], o["z0"] - o["li"] * plan["storey"] * 1000, o["z1"] - o["li"] * plan["storey"] * 1000, o["type"]) for o in F.openings(plan, s)] for s in F.ORDER}
        S["assumed"].append("цонх, хаалгыг зурсан планаас")
    else:
        S["assumed"].append("цонх, хаалганы байрлалыг JARVIS")
    return finish(S)


def change(S, got):
    S, got = dict(S), dict(got)
    if got.get("kind") and got["kind"] != S["kind"]:                # шинэ хэлбэр өөрийн налуу, цухуйлттай
        base = defaults(got["kind"], got.get("n") or S["n"], S["L"], S["B"])
        S.update({k: base[k] for k in ("deg", "over", "porch")})
        S["set"] = [k for k in S["set"] if k not in ("deg", "over", "porch")]
    if S["ops"] and (any(k in got and got[k] != S[k] for k in ("L", "B", "n", "win")) or got.get("kind") in ("cross", "ell", "tee")):
        S["ops"] = None                                             # планы нүх шинэ хэмжээнд таарахгүй
        S["assumed"] = [a for a in S["assumed"] if not a.startswith("цонх")] + ["цонх, хаалганы байрлалыг JARVIS"]
    if "wall" in got:
        got["wall"] = dict(S["wall"], **got["wall"])
        if got["wall"].get("ins") == "eps" and W_.clean(got["wall"])["ins"] == "wool":
            got["wall"].pop("ins")
    S.update(got)
    S["set"] = sorted(set(S["set"]) | set(got))
    words = {"n": "давхар", "kind": "загвар", "L": "хэмжээ"}
    S["assumed"] = [a for a in S["assumed"] if not any(k in got and w in a for k, w in words.items())]
    return finish(S)


def finish(S):
    if S["kind"] == "box":
        S["over"], S["deg"] = 0.0, min(S["deg"], 5.0)
    S["win"] = tuple(S["win"])
    return S


def limits(S):
    for v, lo, hi, name in ((S["L"], 5, 40, "урт"), (S["B"], 4, 30, "өргөн")):
        if not lo * 1000 <= v <= hi * 1000:
            return f"Байшингийн {name} {v / 1000:g} м байна. Хөнгөн ган каркасыг {lo}-{hi} м-т зурна."
    if S["n"] > 3:
        return f"{S['n']} давхар байна. Хөнгөн ган каркасыг 3 хүртэл давхарт зурна, түүнээс өндөрт \"metal karkas baishin\" тохиромжтой."
    if not 2400 <= S["H"] <= 4000:
        return f"Ханын өндөр {S['H'] / 1000:g} м байна. 2.4-4 м-т зурна."
    if S["over"] > 1000:
        return f"Дээврийн цухуйлт {S['over'] / 1000:g} м байна. Хөнгөн ган фермд 1 м хүртэл зурна."
    lo, hi = {"shed": (3, 20), "box": (1, 5), "hip": (12, 45)}.get(S["kind"], (12, 55))
    if not lo <= S["deg"] <= hi:
        return f"{KINDS[S['kind']][0]} дээврийн налуу {S['deg']:g}° байна. {lo}-{hi}°-т зурна."
    if S["kind"] in ("cross", "ell", "tee") and (S["L"] < 8000 or S["B"] < 7000):
        return f"{KINDS[S['kind']][0]} загварт байшин 8x7 м-ээс багагүй байх ёстой. Жижиг байшинд \"hos naluu\" эсвэл \"dorvoljin\" загвар тохиромжтой."
    if model(S)["over"]:
        return "Энэ хэмжээ, ачаалалд хөнгөн ган профиль хүрэлцэхгүй. Алхмыг 400 болгох, байшинг багасгах, эсвэл \"metal karkas baishin\" сонгоорой."
    return ""


# ---------- Профиль ----------
def cee(h, t, b=50.0, c=15.0):
    """C профиль: (талбай мм², Ix мм⁴ (өндрийнхөө дагуу), Wx мм³). Дунд шугамаар."""
    H, Bf, Cl = h - t, b - t, c - t / 2
    A = t * (H + 2 * Bf + 2 * Cl)
    Ix = t * (H ** 3 / 12 + 2 * Bf * (H / 2) ** 2 + 2 * (Cl ** 3 / 12 + Cl * (H / 2 - Cl / 2) ** 2))
    return A, Ix, Ix / (h / 2)


def kg(p):
    k, *v = p
    if k == "C":
        return cee(v[0], v[3], v[1], v[2])[0] * 7.85e-3
    if k == "U":
        return v[2] * (v[0] + 2 * v[1] - 2 * v[2]) * 7.85e-3
    if k == "W":                                    # Ω рейк: 28 өндөр, дэлгээс 120 мм
        return v[1] * 120 * 7.85e-3
    return v[0] * v[1] * 7.85e-3


def pname(p):
    k, *v = p
    return "Ω28x{:g}".format(v[1]) if k == "W" else {"C": "C", "U": "U", "S": "тууз "}[k] + "x".join(f"{q:g}" for q in v)


def C(h, t):
    return ("C", h, 50.0, 15.0, t)


def U(h, t):
    return ("U", h + 2 * math.ceil(t), 40.0, t)


def _chi(L, i):
    lam = L / i / (math.pi * math.sqrt(E / FY))
    ph = 0.5 * (1 + 0.34 * (lam - 0.2) + lam * lam)
    return min(1.0, 1 / (ph + math.sqrt(max(0.0, ph * ph - lam * lam))))


def _stud(N, q, H, sizes):
    """N кН, q кН/м салхи, H мм → C профиль. Сул тэнхлэгт нь хавтан, хэвтээ тууз барина."""
    for h in sizes:
        for t in THICK[:3]:
            A, Ix, W = cee(h, t)
            use = N * 1e3 / (_chi(H, math.sqrt(Ix / A)) * A * EFF * FY) + q * H * H / 8 / (W * EFF * FY)
            if use <= 0.8 and 5 * q / LOADS["gl"] * H ** 4 / 384 / E / Ix <= H / 300:
                return C(h, t), True
    return C(sizes[-1], THICK[2]), False


def _flex(qu, qs, L, sizes, k=1, lim=350):
    """Нугалалт: qu, qs кН/м, L мм, k ширхэг C."""
    for h in sizes:
        for t in THICK[1:]:
            _, Ix, W = cee(h, t)
            if qu * L * L / 8 / (k * W * FY * 0.85) <= 1 and 5 * qs * L ** 4 / 384 / E / (k * Ix) <= L / lim:
                return C(h, t), True
    return C(sizes[-1], THICK[-1]), False


# ---------- Хэлбэр ----------
def _r100(v):
    return round(v / 100) * 100.0


def layout(S):
    """(гадна хүрээ цагийн зүүний эсрэг, жигүүрүүд). Жигүүр: r хүрээ, ax нурууны тэнхлэг, roof, lv хэддүгээр давхрын дээр дээвэртэй. Эхнийх нь гол байр, бусад нь урагшаа түүнээс гарна."""
    L, B, k, n = S["L"], S["B"], S["kind"], S["n"]
    if k in ("cross", "ell", "tee"):
        D = _r100({"cross": 0.70, "ell": 0.52, "tee": 0.62}[k] * B)
        D = min(max(D, 4000.0), L)
        p = B - D
        W = _r100(min(D, L * {"cross": 0.40, "ell": 0.46, "tee": 0.40}[k]))
        a = {"cross": _r100(max(1100.0, L * 0.09)), "ell": 0.0, "tee": _r100((L - W) / 2)}[k]
        ring = [(a, 0.0), (a + W, 0.0), (a + W, p), (L, p), (L, B), (0.0, B)] + ([(0.0, p), (a, p)] if a else [])
        wings = [{"r": (0.0, p, L, B), "ax": "x", "roof": "gable", "lv": n}, {"r": (a, 0.0, a + W, p), "ax": "y", "roof": "gable", "lv": n}]
        lo, hi = a + W + 2 * S["over"] + 100, L - S["over"] - 300
    else:
        ax = "x" if L >= B or k in ("shed", "box") else "y"
        ring, wings, p, lo, hi = [(0.0, 0.0), (L, 0.0), (L, B), (0.0, B)], [{"r": (0.0, 0.0, L, B), "ax": ax, "roof": {"box": "flat"}.get(k, k if k in ("hip", "shed") else "gable"), "lv": n}], 0.0, S["over"] + 300, L - S["over"] - 300
    if S["porch"]:
        w, d = 2400.0, 1500.0
        x = _r100(min(max(lo, (lo + hi - w) / 2 - (hi - lo) * (0.1 if p else 0.0)), hi - w))
        if x >= lo - 1 and (wings[0]["ax"] == "x"):
            wings.append({"r": (x, p - d, x + w, p), "ax": "y", "roof": "gable", "lv": 1, "porch": True, "join": n == 1 and wings[0]["roof"] == "gable"})
    for w in wings[1:]:
        w.setdefault("porch", False), w.setdefault("join", True)
    return ring, wings


def half(w):
    x0, y0, x1, y1 = w["r"]
    return ((y1 - y0) if w["ax"] == "x" else (x1 - x0)) / 2


def _even(a, b, n):
    return [a + (b - a) * i / n for i in range(1, n)]


def bearing(S, w):
    """Дотор даацын хананы шугам (нуруутай зэрэгцээ), төвөөр."""
    x0, y0, x1, y1 = w["r"]
    a, b = (y0, y1) if w["ax"] == "x" else (x0, x1)
    return _even(a, b, math.ceil((b - a) / (SPAN_F if S["n"] > 1 else SPAN_R) - 0.01))


def _runs(lo, hi, holes, least=0.0):
    out = []
    for a, b in sorted(holes) + [(hi, hi)]:
        if a - lo > least:
            out.append((lo, a))
        lo = max(lo, b)
    return out


# ---------- Каркас ----------
_CACHE = {}


def model(S):
    key = repr([S[k] for k in ("L", "B", "n", "H", "kind", "deg", "over", "step", "prof", "win", "porch", "ops")])
    if key not in _CACHE:
        if len(_CACHE) > 12:
            _CACHE.clear()
        _CACHE[key] = _model(S)
    return _CACHE[key]


def _auto(E_, H, win, door, wide, gate=False):
    """Нэг хананы нүхнүүд: [(u0, u1, z0, z1, төрөл)]. door: хаалганы төв (None бол үгүй), wide: нэг том цонх."""
    ww, wh = win
    head = min(2200.0, H - 400)
    wh = min(wh, head - 200)
    out, free = [], [(300.0, E_ - 300.0)]
    if door is not None:
        c = min(max(door, 1000.0), E_ - 1000.0)
        out.append((c - 500, c + 500, 0.0, min(2100.0, H - 400), "door"))
        free = [(300.0, c - 900), (c + 900, E_ - 300.0)]
    for a, b in free:
        if wide and b - a > 3200:
            w = min(2700.0, b - a - 900)
            out.append(((a + b - w) / 2, (a + b + w) / 2, head - 2000, head, "window"))
            continue
        w = ww if b - a >= ww + 900 else min(ww, 800.0)
        if b - a < w + 500:
            continue
        k = max(1, int((b - a) // max(3200.0, w + 1500)))
        for i in range(k):
            c = a + (b - a) * (i + 0.5) / k
            out.append((c - w / 2, c + w / 2, head - wh, head, "window"))
    return sorted(out)


class _Wall:
    """Нэг давхрын нэг хана. a→b гадна гадаргуугийн дагуу, n гадагш; u нь a-аас, гаднаас харахад баруун тийш."""

    def __init__(self, a, b, n, z, h, lv, w, ext):
        self.a, self.b, self.n, self.z, self.h, self.lv, self.w, self.ext = a, b, n, z, h, lv, w, ext
        self.len = math.dist(a, b)
        self.d = ((b[0] - a[0]) / self.len, (b[1] - a[1]) / self.len)
        self.ops, self.panels, self.name = [], [], ""

    def at(self, u, z, out=0.0):
        """Самбарын төв хавтгай дээрх цэг; out: төвөөс гадагш."""
        k = out - self.w / 2
        return (self.a[0] + self.d[0] * u + self.n[0] * k, self.a[1] + self.d[1] * u + self.n[1] * k, self.z + z)

    def grid(self, s):
        o, d = (self.a[0], self.d[0]) if abs(self.d[0]) > 0.5 else (self.a[1], self.d[1])
        lo, hi = sorted((o, o + d * self.len))
        return sorted((k * s - o) * d for k in range(math.ceil(lo / s - 1e-6), math.floor(hi / s + 1e-6) + 1))


def _model(S):
    n, H, s, over = S["n"], S["H"], S["step"], S["over"]
    tan = math.tan(math.radians(S["deg"]))
    cos = math.cos(math.radians(S["deg"]))
    ring, wings = layout(S)
    gd, gl = LOADS["gd"], LOADS["gl"]
    ru, rs = LOADS["roof"][0] * gd + LOADS["roof"][1] * gl, sum(LOADS["roof"])
    fu, fs = LOADS["floor"][0] * gd + LOADS["floor"][1] * gl, sum(LOADS["floor"])
    bad = False
    # ----- профиль -----
    spans_, clear = [], 0.0
    for w in wings:
        if w.get("porch"):
            continue
        a, b = (w["r"][1], w["r"][3]) if w["ax"] == "x" else (w["r"][0], w["r"][2])
        q = [a] + bearing(S, w) + [b]
        spans_.append(max(v - u for u, v in zip(q, q[1:])))
        clear = max(clear, spans_[-1] if n == 1 else (b - a if b - a <= SPAN_R else spans_[-1]))
    clear = max(clear, max(spans_))
    joist, ok = _flex(fu * s / 1000, fs * s / 1000, max(spans_), (200.0, 250.0, 300.0)) if n > 1 else (C(200.0, 2.0), True)
    bad |= not ok
    jd = joist[1] if n > 1 else 0.0
    N = (ru * (clear / 2 + over) / 1000 + (n - 1) * (fu * max(spans_) / 1000 + LOADS["wall"] * gd * H / 1000)) * s / 1000
    sizes = (S["prof"],) if S["prof"] else (100.0, 150.0, 200.0)
    if S["kind"] == "box" and not S["prof"] and n > 1:
        sizes = (150.0, 200.0)
    stud, ok = _stud(N, LOADS["wind"] * gl * s / 1000, H, sizes)
    bad |= not ok
    w_ = stud[1]
    main, flat = wings[0], wings[0]["roof"] == "flat"
    span = 2 * half(main)
    rise = span * tan
    heel = max(HEEL, min(700.0, clear / 18)) if flat else HEEL
    parapet = heel + rise + 25 + 300 if flat else 0.0
    z_ = [k * (H + jd + DECK) for k in range(n)] if n > 1 else [0.0]
    zt = z_[-1] + H
    depth = heel if main["roof"] in ("flat", "shed") else HEEL + tan * clear / 2 * 0.8        # бүсний хүчний мөр
    if main["roof"] == "shed":
        depth = HEEL + rise * 0.5
    Nc = ru * s / 1000 * (clear / 1000) ** 2 / 8 / (depth / 1000) / cos
    tk = next((t for t in THICK if Nc * 1e3 <= _chi(1500, 18.0) * cee(TW, t)[0] * EFF * FY * 0.8), None)
    bad |= tk is None
    chord = C(TW, tk or THICK[-1])
    prof = {"stud": stud, "jack": stud, "track": U(w_, 1.5), "sill": U(w_, 1.5), "brace": ("S", 100.0, 1.5), "strap": ("S", 40.0, 1.0), "post": C(100.0, 2.0), "joist": joist, "rim": U(jd or 200.0, 1.5), "tc": chord, "bc": chord, "web": C(TW, 1.2), "ledger": U(150.0, 2.0),
            "hip": C(150.0, 1.5), "ridge": C(TW, 1.2), "barge": chord, "look": C(TW, 1.2), "fascia": U(TW, 1.2), "purlin": ("W", 28.0, 0.8)}
    raw, walls, trusses, joists = [], [], [], []

    def add(role, p, q, nrm, d, n=1, prof_=None, trim=0.0, **kw):
        L = math.dist(p, q)
        if L < 40:
            return
        raw.append(dict(role=role, pts=[p, q], nrm=nrm, d=d, n=n, prof=prof_ or prof[role], len=L, cut=max(40.0, 5.0 * round((L - trim) / 5)), **kw))
    # ----- хана -----
    n_ring = len(ring)
    turn = []
    for i in range(n_ring):
        a, b, c = ring[i - 1], ring[i], ring[(i + 1) % n_ring]
        turn.append((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 0)
    porch = next((w for w in wings if w.get("porch")), None)
    door_x = (porch["r"][0] + porch["r"][2]) / 2 if porch else None
    y_front = main["r"][1]
    sides = {(0, -1): "front", (0, 1): "back", (-1, 0): "left", (1, 0): "right"}
    for lv in range(n):
        h = H + (parapet if lv == n - 1 else 0.0)
        for i in range(n_ring):
            a, b = ring[i], ring[(i + 1) % n_ring]
            L = math.dist(a, b)
            d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            horiz = abs(d[0]) > 0.5
            e0, e1 = ((0.0 if turn[i] else w_), (0.0 if turn[(i + 1) % n_ring] else w_)) if horiz else ((-w_ if turn[i] else 0.0), (-w_ if turn[(i + 1) % n_ring] else 0.0))
            W = _Wall((a[0] - d[0] * e0, a[1] - d[1] * e0), (b[0] + d[0] * e1, b[1] + d[1] * e1), (d[1], -d[0]), z_[lv], h, lv, w_, True)
            side = sides[(round(d[1]), round(-d[0]))]
            if S["ops"] is not None:
                W.ops = [(max(60.0 + e0, u0 + e0), min(W.len - 60, u1 + e0), max(0.0, z0), min(z1, H - 200), "door" if k != "window" else k) for l, u0, u1, z0, z1, k in S["ops"][side] if l == lv]
            else:
                front = side == "front"
                door = None
                if lv == 0 and front:
                    if porch:
                        door = door_x - a[0] if a[0] < door_x < b[0] and abs(a[1] - y_front) < 1 else None
                    elif n_ring == 4:
                        door = L * 0.5
                    elif S["kind"] == "tee" or S["kind"] == "cross":
                        door = L * 0.3 if abs(a[1] - y_front) < 1 and a[0] > S["L"] / 2 - 1 else None
                    else:
                        door = 1300.0 if abs(a[1] - y_front) < 1 else None
                W.ops = [(u0 + e0, u1 + e0, z0, z1, k) for u0, u1, z0, z1, k in _auto(L, H, S["win"], door, front and n_ring > 4 and a[1] < 1 and "win" not in S["set"])]
            walls.append(W)
        for w in wings:
            if w.get("porch"):
                continue
            x0, y0, x1, y1 = w["r"]
            for c in bearing(S, w) if lv < n - 1 or 2 * half(w) > SPAN_R or n == 1 else ():
                W = _Wall((x0 + w_, c - w_ / 2), (x1 - w_, c - w_ / 2), (0, -1), z_[lv], H, lv, w_, False) if w["ax"] == "x" else _Wall((c + w_ / 2, y0 + w_), (c + w_ / 2, y1), (1, 0), z_[lv], H, lv, w_, False)
                k = max(1, round(W.len / 4500))
                W.ops = [(W.len * (i + 0.5) / k - (450 if i % 2 else 900), W.len * (i + 0.5) / k + (450 if i % 2 else 900), 0.0, 2100.0, "door") for i in range(k)]
                walls.append(W)
            if w is not main:                                       # жигүүр рүү нээгдэх даацын хана
                W = _Wall((x0 + w_, y1), (x1 - w_, y1), (0, -1), z_[lv], H, lv, w_, False)
                k = min(2700.0, W.len - 1600)
                if k > 700:
                    W.ops = [((W.len - k) / 2, (W.len + k) / 2, 0.0, min(2300.0, H - 350), "door")]
                walls.append(W)
    # ----- самбар -----
    count = {}
    for W in walls:
        count[W.lv] = count.get(W.lv, 0) + 1
        W.name = f"{W.lv + 1}Х{count[W.lv]:02d}"
        W.ops.sort()
        ops = []
        for o in W.ops:                                             # хэт ойрхон, богино нүх орохгүй
            if o[1] - o[0] >= 300 and (not ops or o[0] - ops[-1][1] >= 200) and o[1] <= W.len - 60:
                ops.append(o)
        W.ops = ops
        k = math.ceil(W.len / 6000 - 0.01)
        cuts = [0.0]
        for i in range(1, k):                                       # 6 м-ээс урт хана: самбаруудад, нүх огтлохгүй
            c = W.len * i / k
            near = [v for v in range(int(cuts[-1] + 1000), int(W.len - 800), 50) if all(v < o[0] - 180 or v > o[1] + 180 for o in W.ops)]
            if near:
                c = min(near, key=lambda v: abs(v - c))
                if c - cuts[-1] > 900:
                    cuts.append(float(c))
        cuts.append(W.len)
        nrm = (W.n[0], W.n[1], 0.0)
        grid = W.grid(s)

        def put(role, u0, z0, u1, z1, d=(w_, 50.0), out=0.0, **kw):
            add(role, W.at(u0, z0, out), W.at(u1, z1, out), nrm, d, wall=W.name, loc=((u0, z0), (u1, z1)), panel=W.panels[-1]["name"], lv=W.lv, **kw)
        for i, (c0, c1) in enumerate(zip(cuts, cuts[1:])):
            W.panels.append({"name": W.name + (f"-{i + 1}" if len(cuts) > 2 else ""), "u": (c0, c1), "h": W.h})
            here = [o for o in W.ops if o[0] >= c0 and o[1] <= c1]
            at = [c0 + 25, c1 - 25]
            for a, b, sill, head, kind in here:
                clear_u = b - a
                q = ((ru * (clear / 2 + over) / 1000 if W.lv == n - 1 else 0.0) + (n - 1 - W.lv) * fu * max(spans_) / 1000 + (ru * clear / 2000 if W.lv < n - 1 else 0.0))
                room = W.h - head - 45
                sz = [v for v in (150.0, 200.0, 250.0, 300.0) if v <= room] or [150.0]
                hp, ok = _flex(q, q / 1.42, clear_u + 100, sz, 2, 300)
                bad |= not ok
                for sg, e in ((-1, a), (1, b)):
                    put("jack", e + sg * 25, 0.0, e + sg * 25, head)
                    if c0 + 75 <= e + sg * 75 <= c1 - 75 and all(abs(e + sg * 75 - v) > 50 for v in at):
                        at.append(e + sg * 75)
                put("head", a - 50, head + hp[1] / 2, b + 50, head + hp[1] / 2, (w_, hp[1]), n=2, prof_=hp)
                if sill > 100:
                    put("sill", a, sill - 20, b, sill - 20, (w_ + 3, 40.0))
                for g in [v for v in grid if a + 100 < v < b - 100] or ([(a + b) / 2] if clear_u > 700 else []):
                    if sill > 200:
                        put("jack", g, 0.0, g, sill - 40)
                    if W.h - head - hp[1] > 150:
                        put("jack", g, head + hp[1], g, W.h)
            for g in grid:
                if c0 + 74 < g < c1 - 74 and all(abs(g - v) >= 50 for v in at) and all(g < o[0] - 125 or g > o[1] + 125 for o in here):
                    at.append(g)
            for g in sorted(at):
                put("stud", g, 0.0, g, W.h, trim=5)
            doors = [(o[0], o[1]) for o in here if o[2] < 1]
            for a, b in _runs(c0, c1, doors):
                put("track", a, 20.0, b, 20.0, (w_ + 3, 40.0))
            put("track", c0, W.h - 20, c1, W.h - 20, (w_ + 3, 40.0))
            for a, b in _runs(c0, c1, [(o[0] - 50, o[1] + 50) for o in here if o[2] < W.h / 2 < o[3]], 400):
                put("strap", a, W.h / 2, b, W.h / 2, (1.5, 40.0), w_ / 2 + 2, n=2)
        if W.ext:                                                   # ташуу тууз: ханын хоёр захын нүхгүй зайд, гадна талд нь
            free = _runs(0.0, W.len, [(o[0] - 50, o[1] + 50) for o in W.ops], 900)
            for a, b in ([free[0], free[-1]] if len(free) > 1 else free):
                k = min(b - a, W.h * 1.1)
                a, b = (a, a + k) if (a, b) == free[0] else (b - k, b)
                for u, v in ((a, b), (b, a)):
                    put("brace", u, 40.0, v, W.h - 40, (2.0, 100.0), w_ / 2 + 5)
    # ----- шалны дам нуруу -----
    stair = None
    for lv in range(1, n):
        z = z_[lv] - DECK - jd / 2
        for w in wings:
            if w.get("porch"):
                continue
            x0, y0, x1, y1 = w["r"]
            alongx = w["ax"] == "x"
            a, b, lo, hi = (y0, y1, x0, x1) if alongx else (x0, x1, y0, y1)
            q = [a] + bearing(S, w) + [b]

            def J(c, v0, v1, role="joist", k=1):
                p, r = ((c, v0, z), (c, v1, z)) if alongx else ((v0, c, z), (v1, c, z))
                add(role, p, r, (0.0, 0.0, 1.0), (jd, 50.0 * k), n=k, trim=10, lv=lv)
            hole = None
            if w is main:
                c = max(1, len(q) - 2)
                wall_v, sg = (q[c], 1) if len(q) > 2 else (q[-1], -1)
                k = math.ceil(3000 / s)
                g0 = math.ceil((lo + (hi - lo) * 0.52) / s) * s
                g0 = min(g0, math.floor((hi - 700) / s - k) * s)
                if g0 > lo + 600 and q[c] - q[c - 1] > 2200:
                    e = wall_v + sg * (w_ / 2 + 1050)
                    hole = (g0, g0 + k * s, wall_v, e)
                    stair = (g0 + 25, min(wall_v + sg * w_ / 2, e), g0 + k * s - 25, max(wall_v + sg * w_ / 2, e)) if alongx else (min(wall_v + sg * w_ / 2, e), g0 + 25, max(wall_v + sg * w_ / 2, e), g0 + k * s - 25)
            grid = [lo + 25] + [k * s for k in range(math.ceil((lo + 150) / s), math.floor((hi - 150) / s) + 1)] + [hi - 25]
            for g in grid:
                for v0, v1 in zip(q, q[1:]):
                    if hole and hole[0] + 1 < g < hole[1] - 1 and min(v0, v1) - 1 <= (hole[2] + hole[3]) / 2 <= max(v0, v1):
                        J(g, *((hole[3], v1) if hole[3] > hole[2] else (v0, hole[3])))
                    else:
                        J(g, v0, v1, "joist", 2 if hole and abs(g - hole[0]) < 1 or hole and abs(g - hole[1]) < 1 else 1)
            for v, off in [(q[0], 1), (q[-1], -1)]:                 # захын налуур
                c = v + off * 20
                p, r = ((lo, c, z), (hi, c, z)) if alongx else ((c, lo, z), (c, hi, z))
                add("rim", p, r, (0.0, 0.0, 1.0), (jd, 40.0), lv=lv)
            if hole:
                p, r = ((hole[0], hole[3], z), (hole[1], hole[3], z)) if alongx else ((hole[3], hole[0], z), (hole[3], hole[1], z))
                add("rim", p, r, (0.0, 0.0, 1.0), (jd, 100.0), n=2, prof_=joist, lv=lv)
    # ----- дээвэр -----
    types = {}

    def truss(w, c, pts, zb, tails=(0.0, 0.0), sup=(), studs=False, ends=True):
        """Нэг хавтгай ферм. pts: дээд бүсний төв шугамын хугарлууд (v, z), zb: доод бүсний төв."""
        v0, v1, segs = pts[0][0], pts[-1][0], []

        def top(v):
            for (a, p), (b, r) in zip(pts, pts[1:]):
                if v <= b + 0.1:
                    return p + (r - p) * (v - a) / (b - a)
            return pts[-1][1]
        for i, (p, r) in enumerate(zip(pts, pts[1:])):
            k = (r[1] - p[1]) / (r[0] - p[0])
            a = tails[0] if i == 0 else 0.0
            b = tails[1] if i == len(pts) - 2 else 0.0
            segs.append(("tc", (p[0] - a, p[1] - a * k), (r[0] + b, r[1] + b * k)))
        segs.append(("bc", (v0, zb), (v1, zb)))
        a, b = v0 + 25, v1 - 25
        if ends:
            segs += [("web", (v, zb), (v, top(v))) for v in (a, b) if top(v) - zb > 120]
        if studs:
            segs += [("web", (v, zb), (v, top(v))) for v in [k * s for k in range(math.ceil((v0 + 150) / s), math.floor((v1 - 150) / s) + 1)] if top(v) - zb > 180]
        else:
            low = max(top(a), top(b)) - zb < 900
            nodes = [a]
            for (p, _), (r, _) in zip(pts, pts[1:]):
                k = max(1, math.ceil((r - p) / (900 if low else 1500) - 0.05))
                nodes += [p + (r - p) * i / k for i in range(1, k + 1)]
            nodes[-1] = b
            mids = [(p + r) / 2 for p, r in zip(nodes, nodes[1:])]
            for i, m in enumerate(mids):
                for t in (nodes[i], nodes[i + 1]):
                    if top(t) - zb > (150 if low else 450):
                        segs.append(("web", (m, zb), (t, top(t))))
            segs += [("web", (v, zb), (v, top(v))) for v in sup if min(abs(v - m) for m in mids) > 60]
        base = pts[0][0]
        sig = tuple(sorted((r, round((p[0] - base) / 10), round((p[1] - zb) / 10), round((q[0] - base) / 10), round((q[1] - zb) / 10)) for r, p, q in segs))
        if sig not in types:
            types[sig] = {"name": f"Ф-{len(types) + 1}", "n": 0, "segs": segs, "base": base, "zb": zb, "v": (v0, v1), "top": max(p[1] for p in pts), "studs": studs}
        T = types[sig]
        T["n"] += 1
        at = (lambda v, z: (c, v, z)) if w["ax"] == "x" else (lambda v, z: (v, c, z))
        nrm = (1.0, 0.0, 0.0) if w["ax"] == "x" else (0.0, 1.0, 0.0)
        for r, p, q in segs:
            add(r, at(*p), at(*q), nrm, (TW, 50.0), trim=60 if r == "web" else 0, truss=T["name"], loc=((p[0] - base, p[1] - zb), (q[0] - base, q[1] - zb)))
        trusses.append({"type": T["name"], "ax": w["ax"], "c": c, "v": (v0 - tails[0], v1 + tails[1]), "sit": (v0, v1), "zb": zb})

    lines, faces = [], []                                           # планд: (төрөл, a, b); рендерт: дээврийн гадаргуу
    joined = [w for w in wings[1:] if w["join"]]
    skin = 25 / cos + 30

    def slope(w, side, d):
        """Налуугийн d зайн (захаас хэвтээгээр) шугамын хэрчмүүд, нуруутай зэрэгцээ. side 0: бага координатын тал."""
        x0, y0, x1, y1 = w["r"]
        lo, hi = (x0, x1) if w["ax"] == "x" else (y0, y1)
        oe = over
        if w["roof"] == "hip":
            return [(lo + d, hi - d)] if hi - lo - 2 * d > 50 else []
        if w is main:
            cut = [(q["r"][0] + d, q["r"][2] - d) for q in joined if side == 0 and d < half(q) - 1]
            return _runs(lo - oe, hi + oe, cut, 60)
        return [(lo - oe, (hi + min(d, half(w))) if w["join"] else hi)]
    for w in wings:
        x0, y0, x1, y1 = w["r"]
        zw = zt if w["lv"] == n else z_[w["lv"] - 1] + H
        zb, hz = zw + 25, zw + heel
        alongx = w["ax"] == "x"
        lo, hi, a, b = (x0, x1, y0, y1) if alongx else (y0, y1, x0, x1)
        hf = (b - a) / 2
        grid = [k * s for k in range(math.ceil((lo + 200) / s), math.floor((hi - 200) / s) + 1)]
        sup = bearing(S, w) if (2 * hf > SPAN_R or n == 1) and not w.get("porch") else []
        P3 = (lambda r, v, z: (r, v, z)) if alongx else (lambda r, v, z: (v, r, z))
        rdir = (1.0, 0.0, 0.0) if alongx else (0.0, 1.0, 0.0)
        if w["roof"] == "flat":
            pts = [(a + w_, hz + (b - a) * tan), (b - w_, hz + w_ * tan)]
            for c in grid:
                truss(w, c, pts, zb, sup=sup)
            for v, nn in ((a + w_ + 20, -1), (b - w_ - 20, 1)):
                add("ledger", P3(lo + w_, v, zw - 80), P3(hi - w_, v, zw - 80), (0.0, 0.0, 1.0), (150.0, 40.0))
            faces.append([P3(lo + w_, a + w_, pts[0][1] + skin), P3(hi - w_, a + w_, pts[0][1] + skin), P3(hi - w_, b - w_, pts[1][1] + skin), P3(lo + w_, b - w_, pts[1][1] + skin)])
            k = math.ceil((b - a) / 600)
            for i in range(k + 1):
                v = a + w_ + (b - a - 2 * w_) * i / k
                add("purlin", P3(lo + w_, v, hz + (b - v) * tan + 25), P3(hi - w_, v, hz + (b - v) * tan + 25), (0.0, 0.0, 1.0), (28.0, 60.0))
            continue
        if w["roof"] == "shed":
            pts = [(a, hz), (b, hz + (b - a) * tan)]
            for c in [lo + TW / 2] + grid + [hi - TW / 2]:
                truss(w, c, pts, zb, (over, over), sup, c < lo + TW or c > hi - TW)
            slopes, ridge = [(0, b - a + over)], None
        elif w["roof"] == "gable":
            pts = [(a, hz), (a + hf, hz + hf * tan), (b, hz)]
            ends = [lo + TW / 2] + ([hi - TW / 2] if w is main else [])
            for c in ends + grid:
                if w is main:
                    t0 = min([over] + [0.0 if q["r"][0] - 1 <= c <= q["r"][2] + 1 else min(abs(c - q["r"][0]), abs(c - q["r"][2])) for q in joined])
                    tl = (t0, over)
                else:
                    tl = (min(over, hi - c),) * 2 if w["join"] else (over, over)
                truss(w, c, pts, zb, tl, sup, c in ends)
            if w is not main and w["join"]:                         # гол дээвэр дээр суух жижиг фермүүд
                for c in [k * s for k in range(math.ceil((hi + 100) / s), math.floor((hi + hf) / s) + 1)]:
                    z0 = zt + heel + (c - hi) * tan + 60
                    e = (c - hi) + 100 / tan
                    if hf - e > 350:
                        truss(w, c, [(a + e, hz + e * tan), (a + hf, hz + hf * tan), (b - e, hz + e * tan)], z0, studs=True, ends=False)
                for sg, x in ((1, a), (-1, b)):
                    p, q = (x - sg * over, hi - over, hz - over * tan), (x + sg * hf, hi + hf, hz + hf * tan)
                    add("hip", p, q, (-sg * 0.7071, 0.7071, 0.0), (50.0, 100.0))
                    lines.append(("Ендов", p[:2], q[:2]))
            slopes, ridge = [(0, hf), (1, hf)], hf
        else:                                                       # дөрвөн налуу
            m0 = next((g - lo for g in grid if g - lo >= min(1500.0, hf * 0.6)), hf)
            inner = [g for g in grid if g - lo >= m0 - 1 and hi - g >= m0 - s * 0.6]
            for c in inner:
                m = min(c - lo, hi - c)
                pts = [(a, hz), (a + hf, hz + hf * tan), (b, hz)] if m >= hf - 60 else [(a, hz), (a + m, hz + m * tan), (b - m, hz + m * tan), (b, hz)]
                truss(w, c, pts, zb, (over, over), sup)
            for sg, e, g in ((1, lo, inner[0]), (-1, hi, inner[-1])):
                m = abs(g - e)
                for v in [k * s for k in range(math.ceil((a + 200) / s), math.floor((b - 200) / s) + 1)]:
                    r = min(m, v - a, b - v)
                    top = hz + r * tan
                    nrm = (0.0, 1.0, 0.0) if alongx else (1.0, 0.0, 0.0)
                    add("tc", P3(e - sg * over, v, hz - over * tan), P3(e + sg * r, v, top), nrm, (TW, 50.0))
                    add("bc", P3(e, v, zb), P3(g - sg * TW / 2, v, zb), nrm, (TW, 50.0))
                    add("web", P3(e + sg * 25, v, zb), P3(e + sg * 25, v, hz + 25 * tan), nrm, (TW, 50.0), trim=40)
                    if r > 900:
                        add("web", P3(e + sg * r * 0.5, v, zb), P3(e + sg * r, v, top), nrm, (TW, 50.0), trim=60)
                for u in [q for q in grid if min(e, g) + 150 < q < max(e, g) - 150]:
                    r = abs(u - e)
                    for v, sv in ((a, 1), (b, -1)):
                        add("tc", P3(u, v - sv * over, hz - over * tan), P3(u, v + sv * r, hz + r * tan), rdir, (TW, 50.0))
                for v, sv in ((a, 1), (b, -1)):
                    p, q = P3(e - sg * over, v - sv * over, hz - over * tan), P3(e + sg * hf, v + sv * hf, hz + hf * tan)
                    if 2 * hf <= hi - lo + 1:
                        k = 0.7071 * (1 if (q[0] - p[0]) * (q[1] - p[1]) > 0 else -1)
                        add("hip", p, q, (-k, 0.7071, 0.0), (50.0, 100.0))
                        lines.append(("Хавирга", p[:2], q[:2]))
            slopes, ridge = [(0, hf), (1, hf)], hf

        def hgt(d):
            return hz + d * tan
        if ridge:
            seg = slope(w, 1, ridge if w["roof"] != "hip" else hf)
            for r0, r1 in seg:
                add("ridge", P3(r0, a + hf, hgt(hf) - 60), P3(r1, a + hf, hgt(hf) - 60), (0.0, 0.0, 1.0), (50.0, TW))
                lines.append(("Нуруу", P3(r0, a + hf, 0)[:2], P3(r1, a + hf, 0)[:2]))
        for side, D in slopes + ([(2, hf), (3, hf)] if w["roof"] == "hip" else []):
            def Q(r, d, up=0.0):
                if side < 2:
                    return P3(r, a + d if side == 0 else b - d, hgt(d) + up)
                return P3(lo + d if side == 2 else hi - d, r, hgt(d) + up)
            at = (lambda d: slope(w, side, d)) if side < 2 else (lambda d: [(a + d, b - d)] if b - a - 2 * d > 50 else [])
            for r0, r1 in at(-over):
                add("fascia", Q(r0, -over), Q(r1, -over), (0.0, 0.0, 1.0), (TW, 40.0))
                lines.append(("", Q(r0, -over)[:2], Q(r1, -over)[:2]))
            k = max(1, math.ceil((D + over) / cos / 400))
            for i in range(k + 1):
                d = -over + 40 + (D + over - 90) * i / k
                for r0, r1 in at(d):
                    add("purlin", Q(r0, d, 45 / cos), Q(r1, d, 45 / cos), (0.0, 0.0, 1.0), (28.0, 60.0))
            for d in ((D - over) * 0.5,) if D > 2400 and side < 2 else ():      # налуугийн дундуур уртааш холбоос, бүсний доор
                for r0, r1 in at(d):
                    add("ridge", Q(r0, d, -65), Q(r1, d, -65), (0.0, 0.0, 1.0), (50.0, TW))
            if w["roof"] != "hip" and over > 0:                     # фронтоны цухуйлт
                for e, sg in [(lo, 1)] + ([(hi, -1)] if w is main else []):
                    add("barge", Q(e - sg * over, -over), Q(e - sg * over, D), rdir, (50.0, TW))
                    lines.append(("", Q(e - sg * over, -over)[:2], Q(e - sg * over, D)[:2]))
                    k = max(1, round(D / 1200))
                    for i in range(k):
                        d = D * (i + 0.5) / k
                        add("look", Q(e - sg * over, d), Q(e + sg * s, d), (0.0, 0.0, 1.0), (50.0, TW * 0.6))
            r0, r1 = (lo - over, hi + over) if w is main or w["roof"] == "hip" else (lo - over, hi)
            if w["roof"] == "hip":
                p0, p1 = (lo, hi) if side < 2 else (a, b)
                q = [Q(p0 - over, -over, skin), Q(p1 + over, -over, skin), Q(p1 - hf, hf, skin), Q(p0 + hf, hf, skin)]
                faces.append(q if math.dist(q[2], q[3]) > 60 else q[:3])
            else:
                e0, e1 = (hi - over, hi + D) if w is not main and w["join"] else (r1, r1)
                faces.append([Q(r0, -over, skin), Q(e0, -over, skin), Q(e1, D, skin), Q(r0, D, skin)])
        if w.get("porch"):
            bm, ok = _flex(ru * (b - a) / 2000, rs * (b - a) / 2000, max(hi - lo, b - a), (200.0, 250.0), 2, 300)
            zc = zw - bm[1] / 2
            for v in (a + 50, b - 50):
                add("post", P3(lo + 50, v, 0.0), P3(lo + 50, v, zw - bm[1]), (1.0, 0.0, 0.0), (100.0, 100.0), n=2)
                add("beam", P3(lo, v, zc), P3(hi, v, zc), (1.0, 0.0, 0.0) if not alongx else (0.0, 1.0, 0.0), (100.0, bm[1]), n=2, prof_=bm)
            add("beam", P3(lo + 50, a + 100, zc), P3(lo + 50, b - 100, zc), rdir, (100.0, bm[1]), n=2, prof_=bm)
    # ----- марк -----
    groups = {}
    for m in raw:
        groups.setdefault((m["role"], m["prof"], m["cut"], m["n"]), []).append(m)
    num = {}
    for key in sorted(groups, key=lambda q: (list(ROLES).index(q[0]), -q[2], str(q[1]))):
        num[key[0]] = num.get(key[0], 0) + 1
        for m in groups[key]:
            m["mark"] = f"{ROLES[key[0]][0]}-{num[key[0]]}"
    area = abs(M._area(ring)) / 1e6
    ridge_z = max(max(p[2] for p in m["pts"]) for m in raw if m["role"] in ("tc", "stud"))
    return {"members": raw, "walls": walls, "trusses": trusses, "types": list(types.values()), "ring": ring, "wings": wings, "z": z_, "zt": zt, "top": ridge_z, "w": w_, "prof": prof, "stair": stair, "lines": lines, "faces": faces, "over": bad, "area": area * n, "foot": area,
            "parapet": parapet, "N": N, "span": max(spans_), "clear": clear, "jd": jd}


# ---------- Түүвэр ----------
def schedule(S):
    out = {}
    for m in model(S)["members"]:
        r = out.setdefault(m["mark"], {"mark": m["mark"], "role": m["role"], "name": ROLES[m["role"]][1], "prof": m["prof"], "len": m["cut"], "n": 0})
        r["n"] += m["n"]
    rows = list(out.values())
    for r in rows:
        r["kg1"] = r["len"] / 1000 * kg(r["prof"])
        r["kg"] = r["kg1"] * r["n"]
    order = list(ROLES)
    return sorted(rows, key=lambda r: (order.index(r["role"]), int(r["mark"].split("-")[1])))


def bars(rows, stock=6000.0):
    """Профиль бүрийн захиалга: [(профиль, нийт урт м, 6 м саваа, жин кг, үлдэгдэл %)]."""
    out = []
    for prof in sorted({r["prof"] for r in rows}, key=lambda p: (p[0], p[1:])):
        cuts, bins = [], []
        for r in rows:
            if r["prof"] == prof:
                for _ in range(r["n"]):
                    v = r["len"]
                    while v > stock:
                        cuts.append(stock)
                        v -= stock
                    cuts.append(v)
        total_ = sum(cuts)
        for v in sorted(cuts, reverse=True):
            i = next((i for i, b in enumerate(bins) if b + v <= stock + 5), None)
            if i is None:
                bins.append(v + 3)
            else:
                bins[i] += v + 3
        out.append((prof, total_ / 1000, len(bins), total_ / 1000 * kg(prof), max(0.0, 100 * (1 - total_ / (len(bins) * stock)))))
    return out


def total(S, rows=None):
    w = sum(r["kg"] for r in rows or schedule(S))
    return w, w / model(S)["area"]


def fixings(S):
    """Ойролцоо тоо: шураг, анкер."""
    G = model(S)
    base = sum(m["len"] for m in G["members"] if m["role"] == "track" and m.get("lv") == 0 and m["loc"][0][1] < 100)
    ends = sum(m["n"] for m in G["members"] if m["role"] not in ("purlin", "strap"))
    hold = 2 * sum(1 for m in G["members"] if m["role"] == "brace" and m.get("lv") == 0) // 2 + 2 * sum(1 for w in G["walls"] if w.lv == 0 for o in w.ops if o[2] < 1)
    return [("Өөрөө өрөмдөх шураг 4.8x16, самбар, фермд", f"≈ {math.ceil(ends * 8 / 100) * 100}"), ("Шураг 5.5x19, рейк", f"≈ {math.ceil(sum(m['len'] for m in G['members'] if m['role'] == 'purlin') / S['step'] * 2 / 100) * 100}"),
            ("Анкер M12, доод налуурт 600 мм алхамтай", f"≈ {math.ceil(base / 600 + 2 * sum(len(w.panels) for w in G['walls'] if w.lv == 0))}"), ("Булан, нүхний хажуугийн татуурга анкер M16", f"≈ {hold}")]


# ---------- Давхарга ----------
LAYERS = {"LG-EDGE": (7, 9, "Continuous", "Хөнгөн каркас 3D: ирмэг"), "LG-WALL": (8, 18, "Continuous", "Самбарын хүрээ"), "LG-LINE": (4, 25, "DASHED", "Дээврийн нуруу, ендов, зах"), "LG-BOLT": (1, 25, "Continuous", "Шураг, анкер"),
          "LG-WOOL": (52, 13, "Continuous", "Дулаалга"), "LG-CONC": (8, 25, "Continuous", "Бетон"), "LG-GYPS": (9, 18, "Continuous", "Гипс, OSB хавтан"), "LG-CLAD": (34, 25, "Continuous", "Гадна өнгөлгөө"), "LG-DOOR": (30, 18, "Continuous", "Хаалга, цонхны нүх")}
COLORS = {"LG-EDGE": (44, 50, 58), "LG-WALL": (120, 126, 134), "LG-LINE": (0, 120, 150), "LG-BOLT": (200, 30, 30), "LG-WOOL": (205, 170, 70), "LG-CONC": (130, 130, 126), "LG-GYPS": (120, 120, 130), "LG-CLAD": (170, 110, 55), "LG-DOOR": (0, 110, 190)}
for _k, (_a, _n, _c) in ROLES.items():
    LAYERS[f"LG-{_k.upper()}"] = (5, 25 if _k in ("stud", "tc", "head", "joist") else 18, "Continuous", "Хөнгөн каркас: " + _n.lower())
    COLORS[f"LG-{_k.upper()}"] = tuple(int(v * 0.85) for v in _c)
    for _f, _v in K._tones(_c).items():
        LAYERS[f"LG-3D-{_k.upper()}-{_f}"] = (8, 0, "Continuous", "Хөнгөн каркас 3D: өнгө")
        COLORS[f"LG-3D-{_k.upper()}-{_f}"] = _v


def lay(role):
    return "LG-" + role.upper()


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def frame_of(m):
    """(дагуух, nrm, хавтгай доторх) нэгж векторууд."""
    p, q = m["pts"]
    L = math.dist(p, q)
    u = tuple((q[i] - p[i]) / L for i in range(3))
    v = _cross(m["nrm"], u)
    k = math.sqrt(sum(c * c for c in v)) or 1.0
    v = tuple(c / k for c in v)
    return u, _cross(u, v), v


# ---------- 3D ----------
HIDE = ("purlin", "strap")


def scene(S, turn=32.0, tilt=20.0, cut=1500.0, coarse=False):
    """Каркасын аксонометр: элемент бүр жинхэнэ хүрээ хэмжээтэй. Рейк, хэвтээ туузыг харуулахгүй: каркас нь харагдана."""
    G, s = model(S), I.Scene(turn, tilt)
    a, b = math.radians(turn), math.radians(tilt)
    D = (-math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))

    def flip(p):
        return (p[0], S["B"] - p[1], p[2])

    def dot(u):
        return sum(u[j] * D[j] for j in range(3))
    items = []
    x0, y0, x1, y1 = 0.0, 0.0, S["L"], S["B"]
    for m in G["members"]:
        if m["role"] in HIDE or coarse and m["role"] in ("brace", "look", "ridge"):
            continue
        u, nr, v = frame_of(m)
        p, q = m["pts"]
        L = math.dist(p, q)
        ax, ay = tuple(c * max(m["d"][0], 6.0) / 2 for c in nr), tuple(c * m["d"][1] / 2 for c in v)
        ax, ay, p, q = (ax[0], -ax[1], ax[2]), (ay[0], -ay[1], ay[2]), flip(p), flip(q)
        n = max(1, math.ceil(L / cut))
        for i in range(n):
            e = [tuple(p[j] + (q[j] - p[j]) * t / n for j in range(3)) for t in (i, i + 1)]
            items.append((dot([(e[0][j] + e[1][j]) / 2 for j in range(3)]), "LG-3D-" + m["role"].upper(), e, ax, ay))
    items.sort(key=lambda t: t[0])
    ring = [flip((x, y, -20.0)) for x, y in _grow(G["ring"], 200.0)]
    s.faces.append((I._ccw([s.at(*p) for p in ring]) if len(ring) == 4 else [s.at(*p) for p in ring], "LG-CONC", False)) if len(ring) == 4 else None
    for p, q in zip(ring, ring[1:] + ring[:1]):
        s.stroke(p, q, "LG-EDGE")
    for _, layer, (p, q), ax, ay in items:
        edges = []
        for n1, n2 in ((ax, ay), (ay, ax)):
            sg = 1.0 if dot(n1) > 0 else -1.0
            c = [tuple(e[j] + sg * n1[j] + t * n2[j] for j in range(3)) for e, t in ((p, -1), (q, -1), (q, 1), (p, 1))]
            nz, side = abs(n1[2]) / (math.sqrt(sum(v * v for v in n1)) or 1), abs(n1[0]) > abs(n1[1])
            poly = I._ccw([s.at(*v) for v in c])
            if abs(M._area(poly)) > 50:
                s.faces.append((poly, f"{layer}-{'T' if nz > 0.7 else 'S' if side else 'F'}", False))
                edges += [(c[0], c[1]), (c[3], c[2])]
        for u, v in edges:
            s.stroke(u, v, "LG-EDGE")
    return s


def _grow(ring, d):
    """Хүрээг d-ээр томруулна."""
    return [(p[0], p[1]) for p in K.inset([(x, y, 0.0) for x, y in ring], -d)]


def view_sheet(S, sc, x0, seen):
    B, G = PR.Builder(sc), model(S)
    for p, layer in seen[0]:
        if layer != "LG-CONC" and abs(M._area(p)) > B.h(0.3) ** 2:
            B.pl(layer, [(x0 + u, v) for u, v in p], True, (layer, "SOLID", 1))
    for a, b in seen[1]:
        if math.dist(a, b) > B.h(0.5):
            B.line("LG-EDGE", (x0 + a[0], a[1]), (x0 + b[0], b[1]))
    bb = PR._bbox(B.ops)
    M._title(B, "Хөнгөн ган каркасын 3D зураг", (bb[0] + bb[2]) / 2, bb[1] - B.h(12), 4.0)
    x, y = bb[2] + B.h(8), bb[3]
    w, per = total(S)
    rows = [("Хэмжээ", f"{S['L'] / 1000:g} x {S['B'] / 1000:g} м, {S['n']} давхар"), ("Загвар", KINDS[S["kind"]][0]), ("Ханын өндөр", f"{S['H'] / 1000:g} м"), ("Дээврийн налуу", f"{S['deg']:g}°"), ("Хамгийн өндөр цэг", f"{G['top'] / 1000:.2f} м"), ("Босоо, фермийн алхам", f"{S['step']:.0f} мм"),
            ("Шалны талбай", f"{G['area']:.0f} м²"), ("Гангийн жин", f"{w / 1000:.1f} т, {per:.0f} кг/м²"), ("Самбар, ферм", f"{sum(len(q.panels) for q in G['walls'])} самбар, {len(G['trusses'])} ферм")]
    y = PR._table(B, x, y, "Үндсэн үзүүлэлт", [("Нэр", 40), ("Утга", 48)], rows, row_mm=6) - B.h(12)
    use = [(ROLES[k][1], pname(G["prof"][k])) for k in ("stud", "track", "tc", "web", "joist", "purlin", "brace") if any(m["role"] == k for m in G["members"])]
    y = PR._table(B, x, y, "Гол профиль", [("Нэр", 46), ("Профиль", 42)], use, row_mm=6) - B.h(8)
    for line in PR._wrap("Рейк, хэвтээ туузыг 3D-д харуулаагүй. " + ENGINEER, 50):
        B.text("A-ANNO-TABL", line, (x, y), 2.5, align="l")
        y -= B.h(4.6)
    return B


# ---------- План ----------
def _axes(B, G, P, S, off=0.0):
    """Гадна хүрээний хэмжээ, тэнхлэг."""
    ring = G["ring"]
    xs, ys = sorted({p[0] for p in ring}), sorted({p[1] for p in ring})
    lo, hi = -off, 0.0
    y_low = min([ys[0]] + [w["r"][1] for w in G["wings"]]) - off
    for i, x in enumerate(xs):
        B.line("A-GRID", P(x, y_low - B.h(19)), P(x, ys[-1] + off + B.h(3)))
        PR._bubble(B, P(x, y_low - B.h(23)), str(i + 1))
    for i, y in enumerate(ys):
        B.line("A-GRID", P(lo - B.h(24), y), P(S["L"] + off + B.h(3), y))
        PR._bubble(B, P(lo - B.h(28), y), PR.AXIS_LETTERS[i % len(PR.AXIS_LETTERS)])
    F._chain(B, xs, True, y_low, y_low - B.h(8), P), F._chain(B, {xs[0], xs[-1]}, True, y_low, y_low - B.h(15), P)
    F._chain(B, ys, False, lo, lo - B.h(13), P), F._chain(B, {ys[0], ys[-1]}, False, lo, lo - B.h(20), P)
    return y_low - B.h(31)


def _notes(B, x, y, lines, width=120):
    for s in lines:
        for t in PR._wrap(s, width):
            B.text("A-ANNO-TABL", t, (x, y), 2.5, align="l")
            y -= B.h(4.6)


def _strip(B, layer, a, b, w, solid=False):
    L = math.dist(a, b)
    if L < 1:
        return
    nx, ny = -(b[1] - a[1]) / L * w / 2, (b[0] - a[0]) / L * w / 2
    B.pl(layer, [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], True, *(((layer, "SOLID", 1),) if solid else ()))


def _wall_plan(B, W, P, studs, s):
    """Хана планд: налуурын хүрээ, босоонууд, нүхний завсар."""
    def Q(u, k):
        return P(W.a[0] + W.d[0] * u - W.n[0] * k, W.a[1] + W.d[1] * u - W.n[1] * k)
    for a, b in _runs(0.0, W.len, [(o[0], o[1]) for o in W.ops]):
        B.pl("LG-WALL", [Q(a, 0), Q(b, 0), Q(b, W.w), Q(a, W.w)])
    for o in W.ops:
        if o[4] == "window":
            for k in (0, W.w / 2, W.w):
                B.line("LG-DOOR", Q(o[0], k), Q(o[1], k))
        elif W.ext:
            B.line("LG-DOOR", Q(o[0], W.w / 2), Q(o[1], W.w / 2))
    for u in studs:
        B.pl(lay("stud"), [Q(u - 25, 6), Q(u + 25, 6), Q(u + 25, W.w - 6), Q(u - 25, W.w - 6)], True, (lay("stud"), "SOLID", 1))
    for p in W.panels[1:]:
        B.line("LG-BOLT", Q(p["u"][0], -80), Q(p["u"][0], W.w + 80))


def wall_plan(S, lv, sc, x0):
    B, G = PR.Builder(sc), model(S)

    def P(x, y):
        return (x0 + x, y)
    studs = {}
    for m in G["members"]:
        if m["role"] in ("stud", "jack") and m["lv"] == lv and m["loc"][0][1] < 1:
            studs.setdefault(m["wall"], []).append(m["loc"][0][0])
    for W in [w for w in G["walls"] if w.lv == lv]:
        _wall_plan(B, W, P, studs.get(W.name, []), S["step"])
    if lv == 0:
        for m in G["members"]:
            if m["role"] == "post":
                x, y = m["pts"][0][:2]
                B.pl(lay("post"), [P(*p) for p in PR._rect(x - 50, y - 50, x + 50, y + 50)], True, (lay("post"), "SOLID", 1))
            elif m["role"] == "beam":
                _strip(B, lay("beam"), P(*m["pts"][0][:2]), P(*m["pts"][1][:2]), 100)
    if G["stair"] and lv < S["n"]:
        a, b, c, d = G["stair"]
        B.pl("LG-LINE", [P(*p) for p in PR._rect(a, b, c, d)])
        B.tag("шат", P((a + c) / 2, (b + d) / 2), 2.5)
    end = _axes(B, G, P, S, 200.0)
    for W in [w for w in G["walls"] if w.lv == lv]:
        for p in W.panels:
            u = (p["u"][0] + p["u"][1]) / 2
            out = []
            for du in (0.0, 0.2, -0.2, 0.35, -0.35):
                for k in (-1, 1):
                    q = u + du * (p["u"][1] - p["u"][0])
                    e = (W.w + B.h(3.2) + abs(W.n[0]) * B.h(3.5)) if k > 0 else -(B.h(3.2) + abs(W.n[0]) * B.h(3.5))
                    out.append(P(W.a[0] + W.d[0] * q - W.n[0] * e, W.a[1] + W.d[1] * q - W.n[1] * e))
            out = out[1::2] + out[0::2]                              # эхлээд дотор талд
            B.tag(p["name"], out[0], 2.3, out[1:])
    top = PR._bbox(B.ops)[3]
    M._title(B, f"{lv + 1}-р давхрын ханын самбар, {F._fmt(G['z'][lv])}", x0 + S["L"] / 2, top + B.h(12), 4.0)
    _notes(B, x0 - B.h(20), end, [f"Гадна, даацын хана: босоо {pname(G['prof']['stud'])}, {S['step']:.0f} мм алхамтай; доод, дээд налуур {pname(G['prof']['track'])}. Улаан зураас: самбарын залгаа.",
                                  "Дотор дулаан, чимээ тусгаарлах ердийн хана энэ зурагт ороогүй. " + ("Доод налуурыг M12 анкераар 600 мм алхамтай, самбарын үзүүр, нүхний хоёр талд нэмж бэхэлнэ." if lv == 0 else "Самбарыг доод давхрын босоотой нэг шугамд тавина.")])
    return B


def floor_plan(S, lv, sc, x0):
    B, G = PR.Builder(sc), model(S)

    def P(x, y):
        return (x0 + x, y)
    for W in [w for w in G["walls"] if w.lv == lv - 1]:
        q = [(W.a[0] - W.n[0] * k, W.a[1] - W.n[1] * k) for k in (0, W.w)] + [(W.b[0] - W.n[0] * k, W.b[1] - W.n[1] * k) for k in (W.w, 0)]
        B.pl("LG-WALL", [P(*p) for p in q])
    ms = [m for m in G["members"] if m["role"] in ("joist", "rim") and m["lv"] == lv]
    for m in ms:
        _strip(B, lay(m["role"]), P(*m["pts"][0][:2]), P(*m["pts"][1][:2]), m["d"][1])
    if G["stair"]:
        a, b, c, d = G["stair"]
        B.pl("LG-LINE", [P(*p) for p in PR._rect(a, b, c, d)])
        B.line("LG-LINE", P(a, b), P(c, d)), B.line("LG-LINE", P(a, d), P(c, b))
        B.tag("шатны нүх", P((a + c) / 2, (b + d) / 2), 2.5)
    end = _axes(B, G, P, S, 200.0)
    for m in ms:
        p, q = m["pts"]
        vert = abs(p[1] - q[1]) > abs(p[0] - q[0])
        w = B.h(len(m["mark"]) * 0.8 + 0.8)
        out = [P(p[0] + (q[0] - p[0]) * t + (w * sg + 25 * sg if vert else 0), p[1] + (q[1] - p[1]) * t + (0 if vert else (B.h(2) + 25) * sg)) for t in (0.5, 0.4, 0.6, 0.3, 0.7) for sg in (1, -1)]
        B.tag(m["mark"], out[0], 2.0, out[1:])
    M._title(B, f"{lv + 1}-р давхрын шалны дам нуруу", x0 + S["L"] / 2, PR._bbox(B.ops)[3] + B.h(12), 4.0)
    _notes(B, x0 - B.h(20), end, [f"Дам нуруу {pname(G['prof']['joist'])}, {S['step']:.0f} мм алхамтай, хамгийн их алгаслал {G['span'] / 1000:.1f} м. Дээр нь {DECK:.0f} мм OSB эсвэл профиль хуудас, нимгэн бетон.", "Шатны нүхний хажуугийн дам нуруу хос. Шатны байрлалыг архитектурын зурагтай тааруулна."])
    return B


def roof_plan(S, sc, x0):
    B, G = PR.Builder(sc), model(S)

    def P(x, y):
        return (x0 + x, y)
    B.pl("LG-WALL", [P(*p) for p in G["ring"]]), B.pl("LG-WALL", [P(*p) for p in _grow(G["ring"], -G["w"])])
    for w in G["wings"]:
        if w.get("porch"):
            B.pl("LG-WALL", [P(*p) for p in PR._rect(*w["r"])])
    for t in G["trusses"]:
        a, b = ((t["c"], t["v"][0]), (t["c"], t["v"][1])) if t["ax"] == "x" else ((t["v"][0], t["c"]), (t["v"][1], t["c"]))
        _strip(B, lay("tc"), P(*a), P(*b), TW * 0.6)
    for m in G["members"]:
        if m["role"] == "tc" and not m.get("truss"):
            _strip(B, lay("tc"), P(*m["pts"][0][:2]), P(*m["pts"][1][:2]), TW * 0.6)
        elif m["role"] == "look":
            B.line(lay("look"), P(*m["pts"][0][:2]), P(*m["pts"][1][:2]))
    for name, a, b in G["lines"]:
        B.line("LG-LINE", P(*a), P(*b))
    end = _axes(B, G, P, S, S["over"] + 100)
    for t in G["trusses"]:
        w = B.h(len(t["type"]) * 0.8 + 0.6)
        ln, out = t["v"][1] - t["v"][0], []
        for k in (0.28, 0.72, 0.4, 0.6, 0.15, 0.85, 0.5):
            for sg in (1, -1):
                v = t["v"][0] + ln * k
                out.append(P(t["c"] + sg * (w + 30), v) if t["ax"] == "x" else P(v, t["c"] + sg * (B.h(2) + 30)))
        B.tag(t["type"], out[0], 2.2, out[1:])
    for name, a, b in G["lines"]:
        if name:
            v = abs(b[1] - a[1]) > abs(b[0] - a[0])
            B.tag(name, P((a[0] + b[0]) / 2 + (B.h(8) if v else 0), (a[1] + b[1]) / 2 + (0 if v else B.h(2.5))), 2.5, [P(a[0] + (b[0] - a[0]) * k + (e * B.h(8) if v else 0), a[1] + (b[1] - a[1]) * k + (0 if v else e * B.h(2.5))) for k in (0.3, 0.7, 0.15, 0.85) for e in (1, -1)])
    M._title(B, "Фермийн байрлал, дээвэр", x0 + S["L"] / 2, PR._bbox(B.ops)[3] + B.h(12), 4.0)
    snow = LOADS["roof"]
    notes = [f"Ферм {S['step']:.0f} мм алхамтай, доод босоотойгоо нэг шугамд. Налуу {S['deg']:g}°, цухуйлт {S['over']:.0f} мм." if S["kind"] != "box" else f"Ферм {S['step']:.0f} мм алхамтай, парапетын ханын дотор хөндлөвчид тулна. Дээвэр хойшоо {100 * math.tan(math.radians(S['deg'])):.0f}% налуу.",
             f"Тооцоонд авсан: дээврийн жин {snow[0]:g} кПа, цас {snow[1]:g} кПа (бүс нутгийнхаа цасны ачааллаар инженер шалгана). Рейк Ω28, хуудасны төрлөөс хамаарч 350-400 мм."]
    if any(w.get("join") for w in G["wings"][1:]):
        notes.append("Ендовын цаана гол дээвэр дээр суух жижиг фермүүд (дээрээ суурилсан) нь жигүүрийн дээврийг үргэлжлүүлнэ.")
    _notes(B, x0 - B.h(20), end, notes)
    return B


# ---------- Огтлол ----------
def section_sheet(S, sc, x0):
    """Нэг фермийн хавтгайгаар: тэр хавтгайд байгаа бүх элемент."""
    B, G = PR.Builder(sc), model(S)
    w = G["wings"][0]
    ax = 0 if w["ax"] == "x" else 1
    joined = [q["r"] for q in G["wings"][1:] if not q.get("porch")]
    cs = [t["c"] for t in G["trusses"] if t["ax"] == w["ax"]]
    mid = (joined[0][0] + joined[0][2]) / 2 if joined else (w["r"][ax] + w["r"][ax + 2]) / 2
    cs = [c for c in cs if w["r"][ax] + 300 < c < w["r"][ax + 2] - 300]
    have = {c: sum(1 for m in G["members"] if m["role"] == "stud" and abs(m["pts"][0][ax] - c) < 30) for c in set(cs)}
    c = min(cs, key=lambda q: (-min(have[q], 2 * S["n"]), abs(q - mid)))
    v0, v1 = min(p[1 - ax] for p in G["ring"]), max(p[1 - ax] for p in G["ring"])
    if not (joined and joined[0][0] < c < joined[0][2]) and joined and ax == 0:
        v0 = w["r"][1]

    def P(u, z):
        return (x0 + u, z)
    B.pl("LG-CONC", [P(*p) for p in PR._rect(v0 - 100, -200, v1 + 100, 0)], True, ("LG-CONC", "_USER_X", 0.9 * sc))
    for u in (v0, v1 - 400):
        B.pl("LG-CONC", [P(*p) for p in PR._rect(u, -900, u + 400, -200)], True, ("LG-CONC", "_USER_X", 0.9 * sc))
    B.line("LG-CONC", P(v0 - 1200, -300), P(v1 + 1200, -300))
    zs = [0.0]
    for W in G["walls"]:                                            # огтлогдсон хана: налуур, босоо
        if abs(W.n[1 - ax]) < 0.5:
            continue
        a, b = sorted((W.a[ax], W.b[ax]))
        if not a < c < b:
            continue
        u, W_u = W.a[1 - ax] - W.n[1 - ax] * W.w / 2, abs(c - W.a[ax])
        o = next((o for o in W.ops if o[0] < W_u < o[1]), None)
        for z0, z1 in ([(0.0, W.h)] if not o else [q for q in ((0.0, o[2]), (o[3], W.h)) if q[1] - q[0] > 1]):
            B.pl(lay("stud"), [P(*p) for p in PR._rect(u - W.w / 2, W.z + z0, u + W.w / 2, W.z + z1)])
            for z in (W.z + z0, W.z + z1 - 40):
                B.pl(lay("track"), [P(*p) for p in PR._rect(u - W.w / 2, z, u + W.w / 2, z + 40)], True, (lay("track"), "SOLID", 1))
        zs += [W.z + W.h]
    for m in G["members"]:
        p, q = m["pts"]
        if m["role"] in ("stud", "jack", "strap", "brace", "track", "sill", "head"):
            continue
        if abs(p[ax] - c) < 60 and abs(q[ax] - c) < 60:
            _strip(B, lay(m["role"]), P(p[1 - ax], p[2]), P(q[1 - ax], q[2]), m["d"][0] if m["role"] == "joist" else m["d"][1])
        elif m["role"] in ("purlin", "ridge", "fascia", "rim", "ledger") and min(p[ax], q[ax]) < c < max(p[ax], q[ax]) and abs(p[1 - ax] - q[1 - ax]) < 1:
            dv, dz = (m["d"][1], m["d"][0])
            B.pl(lay(m["role"]), [P(*r) for r in PR._rect(p[1 - ax] - dv / 2, p[2] - dz / 2, p[1 - ax] + dv / 2, p[2] + dz / 2)], True, (lay(m["role"]), "SOLID", 1))
    for z in G["z"][1:]:
        B.pl("LG-GYPS", [P(*p) for p in PR._rect(v0, z - DECK, v1, z)], True, ("LG-GYPS", "SOLID", 1))
    bb = PR._bbox(B.ops)
    top = max(max(m["pts"][0][2], m["pts"][1][2]) for m in G["members"] if m["role"] in ("tc", "stud") and abs(m["pts"][0][ax] - c) < 60)
    marks = sorted(set([0.0] + G["z"] + [z + S["H"] for z in G["z"]] + [top + 25]))
    F._chain(B, marks, False, bb[0], bb[0] - B.h(8), lambda u, z: (u, z))
    cols = {v0, v1} | {W.a[1 - ax] - W.n[1 - ax] * W.w / 2 for W in G["walls"] if not W.ext and W.lv == 0 and abs(W.n[1 - ax]) > 0.5 and min(W.a[ax], W.b[ax]) < c < max(W.a[ax], W.b[ax])}
    F._chain(B, cols, True, -900, -900 - B.h(8), P), F._chain(B, {v0, v1}, True, -900, -900 - B.h(15), P)
    last = -1e9
    for z in sorted({0.0, *G["z"], G["z"][-1] + S["H"], top + 25}):          # давхар бүрийн шал, дээд хана, орой
        if z - last > B.h(6):
            PR._level(B, (bb[2] + B.h(4), z), F._fmt(z))
            last = z
    M._title(B, "Огтлол 1-1, фермийн хавтгайгаар", x0 + (v0 + v1) / 2, bb[3] + B.h(12), 4.0)
    _notes(B, bb[0], -900 - B.h(22), [f"Ханын өндөр {S['H']:.0f} мм. Хана дээрх фермийн өндөр {HEEL:.0f} мм: таазны дулаалга хана дээр ч зузаанаараа орно." if S["kind"] != "box" else "Парапетын хана тасралтгүй босоотой, ферм дотор талын хөндлөвчид тулна.", "Суурийн гүн, хэмжээ жишиг: хөрсний дүгнэлт, хөлдөлтийн гүнээр инженер тооцно."], 100)
    return B


# ---------- Самбар, фермийн зураг ----------
def _member(B, m, P, w=None, solid=False):
    a, b = (P(*q) for q in m["loc"])
    _strip(B, lay(m["role"]), a, b, w or m["d"][1], solid)


def draw_wall(B, S, W, ox, oy):
    G = model(S)

    def P(u, z):
        return (ox + u, oy + z)
    ms = [m for m in G["members"] if m.get("wall") == W.name]
    for m in ms:
        if m["role"] == "brace":
            B.line(lay("brace"), P(*m["loc"][0]), P(*m["loc"][1]))
        elif m["role"] == "strap":
            B.line(lay("strap"), P(*m["loc"][0]), P(*m["loc"][1]))
        else:
            _member(B, m, P, solid=m["role"] == "track")
    for o in W.ops:
        B.line("LG-DOOR", P(o[0], o[2]), P(o[1], o[3])), B.line("LG-DOOR", P(o[0], o[3]), P(o[1], o[2]))
        B.tag(f"{o[1] - o[0]:.0f}x{o[3] - o[2]:.0f}", P((o[0] + o[1]) / 2, (o[2] + o[3]) / 2 + B.h(3)), 2.3, [P((o[0] + o[1]) / 2, (o[2] + o[3]) / 2 - B.h(3))])
    F._chain(B, {0.0, W.len} | {v for o in W.ops for v in o[:2]}, True, 0.0, -B.h(6), P)
    F._chain(B, {p["u"][0] for p in W.panels} | {W.len}, True, 0.0, -B.h(12), P)
    F._chain(B, {0.0, W.h}, False, 0.0, -B.h(6), P)
    for m in sorted(ms, key=lambda m: ("head", "stud", "jack", "sill", "track", "brace", "strap").index(m["role"])):
        (u0, z0), (u1, z1) = m["loc"]
        if m["role"] in ("stud", "jack"):
            w = B.h(len(m["mark"]) * 0.75 + 0.3) + 25
            out = [P(u0 + sg * w, z0 + (z1 - z0) * k) for k in (0.62, 0.36, 0.74, 0.25, 0.86, 0.14) for sg in (1, -1)]
        else:
            q = {"track": B.h(1.8) + 25, "brace": 0.0, "strap": B.h(1.6)}.get(m["role"], 0.0) * (-1 if z0 < 100 and m["role"] == "track" else 1)
            if m["role"] == "track" and z0 < 100:
                q = B.h(1.8) + 25
            out = [P(u0 + (u1 - u0) * k, z0 + (z1 - z0) * k + q * e) for k in (0.5, 0.3, 0.7, 0.2, 0.8) for e in ((1, -1) if m["role"] == "strap" else (1,))]
        B.tag(m["mark"], out[0], 2.0, out[1:])
    names = ", ".join(p["name"] for p in W.panels)
    kgs = sum(m["cut"] / 1000 * kg(m["prof"]) * m["n"] for m in ms)
    B.text("A-ANNO-TEXT", f"{names}: {W.len:.0f}x{W.h:.0f}, {kgs:.0f} кг" + ("" if W.ext else ", дотор даацын"), P(W.len / 2, W.h + B.h(6.5)), 3.0)


def draw_truss(B, S, T, ox, oy):
    G = model(S)
    first = next(t for t in G["trusses"] if t["type"] == T["name"])
    every = [m for m in G["members"] if m.get("truss") == T["name"]]
    ms = every[:len(every) // T["n"]]

    def P(u, z):
        return (ox + u, oy + z)
    for m in ms:
        _member(B, m, P)
    ends = [v for m in ms if m["role"] == "tc" for v in (m["loc"][0][0], m["loc"][1][0])]
    lo, hi, W = min(ends), max(ends), T["v"][1] - T["v"][0]
    zmin = min(v for m in ms for _, v in m["loc"])
    F._chain(B, {lo, 0.0, W, hi} | {round(v) for v in ends if 0 <= v <= W}, True, min(-25.0, zmin), min(-25.0, zmin) - B.h(6), P)
    F._chain(B, {0.0, T["top"] - T["zb"]}, False, lo, lo - B.h(6), P)
    seen = set()
    for m in sorted(ms, key=lambda m: ("tc", "bc", "web").index(m["role"])):
        (u0, z0), (u1, z1) = m["loc"]
        L = math.dist((u0, z0), (u1, z1))
        nx, nz = -(z1 - z0) / L, (u1 - u0) / L
        wide = B.h(len(m["mark"]) * 0.7) * abs(nx) + B.h(1.7) * abs(nz) + 28
        out = [P(u0 + (u1 - u0) * k + nx * wide * e, z0 + (z1 - z0) * k + nz * wide * e) for k in (0.5, 0.38, 0.62, 0.28, 0.72) for e in (1, -1)]
        B.tag(m["mark"], out[0], 2.0, out[1:])
    w = sum(m["cut"] / 1000 * kg(m["prof"]) for m in ms)
    B.text("A-ANNO-TEXT", f"{T['name']}: {T['n']} ш, {w:.0f} кг", P(W / 2, T["top"] - T["zb"] + B.h(5)), 3.0)


def pack(S, items, title, x0):
    """items: [(өргөн, өндөр, зурах)] → хуудсууд. Нэг масштаб, эгнээ эгнээгээр."""
    vw, vh = PR.VIEW[2] - PR.VIEW[0] - 8, PR.VIEW[3] - PR.VIEW[1] - 22
    mx, my = 24.0, 27.0                                             # хэмжээс, бичгийн зай, хуудасны мм
    big = max(w for w, _, _ in items)
    sc = next((s for s in ((75, 100, 125) if title == "Фермүүд" and len(items) > 4 and big > 6000 else (40, 50, 75, 100, 125)) if big / s + mx <= vw and max(h for _, h, _ in items) / s + my <= vh), 150)
    sheets, rows, row, used = [], [], [], 0.0
    for it in items:
        w = it[0] / sc + mx
        if row and used + w > vw:
            rows.append(row)
            row, used = [], 0.0
        row.append(it)
        used += w
    rows.append(row)
    page, high = [], 0.0
    for r in rows:
        h = max(i[1] for i in r) / sc + my
        if page and high + h > vh:
            sheets.append(page)
            page, high = [], 0.0
        page.append(r)
        high += h
    sheets.append(page)
    out = []
    for page in sheets:
        B, y = PR.Builder(sc), 0.0
        for r in page:
            h = max(i[1] for i in r)
            y -= h + B.h(8)
            x = x0 + B.h(14)
            for w, _, fn in r:
                fn(B, x, y)
                x += w + B.h(mx)
            y -= B.h(my - 8)
        bb = PR._bbox(B.ops)
        M._title(B, title, (bb[0] + bb[2]) / 2, bb[3] + B.h(9), 4.0)
        out.append((B, sc))
        x0 += (PR.VIEW[2] - PR.VIEW[0]) * sc * 1.5 + 15000
    return out


def fit_wall(S, x0):
    for sc in (10, 12, 15, 20):
        B = W_.sheet(S["wall"], model(S)["w"], S["step"], sc, x0)
        b = M._box(B)
        if (b[2] - b[0]) / sc <= PR.VIEW[2] - PR.VIEW[0] - 4 and (b[3] - b[1]) / sc <= PR.VIEW[3] - PR.VIEW[1] - 4:
            break
    return B, sc


def skin_area(S):
    """(гадна ханын цэвэр талбай, фронтон ба фермийн захын талбай) м²."""
    G, out = model(S), 0.0
    net = sum(W.len * (W.h + (G["jd"] + DECK if W.lv < S["n"] - 1 else 0.0)) - sum((o[1] - o[0]) * (o[3] - o[2]) for o in W.ops) for W in G["walls"] if W.ext) / 1e6
    for e in scene3d(S)["ends"]:
        p = e["pts"]
        k = 1 if abs(e["out"][0]) > 0.5 else 0
        out += abs(M._area([(q[k], q[2]) for q in p]))
    return net, out


def wall_sheets(S, x0):
    G, items, seen = model(S), [], []
    for W in sorted(G["walls"], key=lambda w: (w.lv, not w.ext, w.name)):
        items.append((W.len, W.h, lambda B, x, y, W=W: draw_wall(B, S, W, x, y)))
    return pack(S, items, "Ханын самбарууд, гаднаас харсан", x0)


def truss_sheets(S, x0):
    G, items = model(S), []
    for T in sorted(G["types"], key=lambda t: -(t["v"][1] - t["v"][0])):
        us = [v for _, p, q in T["segs"] for v in (p[0] - T["base"], q[0] - T["base"])]
        zs = [v for _, p, q in T["segs"] for v in (p[1] - T["zb"], q[1] - T["zb"])]
        lo, low = min(us), min(zs)
        items.append((max(us) - lo, max(zs) - low, lambda B, x, y, T=T, lo=lo, low=low: draw_truss(B, S, T, x - lo, y - low)))
    return pack(S, items, "Фермүүд", x0)


# ---------- Зангилаа М 1:5, 1:10 ----------
LEGEND = {1: "Босоо, C профиль", 2: "Доод, дээд налуур, U профиль", 3: "Анкер M12, 600 мм", 4: "Булангийн татуурга анкер, M16", 5: "Чийгийн тусгаарлагч тууз", 6: "Дулаалга, хөндийд эрдэс хөвөн", 7: "Гадна тасралтгүй дулаалга", 8: "Чийг тусгаарлагч, уур нэвтрүүлдэг",
          9: "Уурын хаалт, дотор талд", 10: "Гипс 12.5, замаск, обой", 11: "OSB 12 мм", 12: "Гадна өнгөлгөө: чулуу, шавардлага", 13: "Нүхний дээд дам нуруу, 2C", 14: "Нүхний босоо", 15: "Цонхны хүрээ", 16: "Фермийн доод бүс", 17: "Фермийн дээд бүс",
          18: "Фермийн тулаас", 19: "Шураг 4.8x16", 20: "Бэхэлгээний булан L100x100x2", 21: "Дээврийн рейк Ω28", 22: "Дээврийн хуудас", 23: "Шалны дам нуруу", 24: "Шалны захын налуур", 25: "OSB 22 мм шал", 26: "Бетон суурь", 27: "Косынка, 1.5 мм ган", 28: "Ферм тулах хөндлөвч"}


class _Det(K._Det):
    def solid(self, layer, a, b, c, d):
        self.rect(layer, a, b, c, d, (layer, "SOLID", 1))

    def cee(self, x, y, h, layer="LG-STUD", side=1, t=4.0, vert=False):
        """Огтлогдсон C: хана нь x-ийн дагуу h урт (vert: y-ийн дагуу), тавиур нь side тийш. Зузааныг харагдахаар 4 мм зурна."""
        b, c = 50.0 * side, 15.0
        q = [(0, 0), (h, 0), (h, b), (h - c, b), (h - c, b - t * side), (h - t, b - t * side), (h - t, t * side), (t, t * side), (t, b - t * side), (c, b - t * side), (c, b), (0, b)]
        self.poly(layer, [(x + v, y + u) if vert else (x + u, y + v) for u, v in q], (layer, "SOLID", 1))

    def you(self, x, y, h, layer="LG-TRACK", side=1, t=4.0, vert=False):
        b = 40.0 * side
        q = [(0, 0), (h, 0), (h, b), (h - t, b), (h - t, t * side), (t, t * side), (t, b), (0, b)]
        self.poly(layer, [(x + v, y + u) if vert else (x + u, y + v) for u, v in q], (layer, "SOLID", 1))

    def wool(self, a, b, c, d):
        self.rect("LG-WOOL", a, b, c, d, ("LG-WOOL", "ANSI31", 6.0))

    def bar(self, layer, a, b, w):
        L = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / L * w / 2, (b[0] - a[0]) / L * w / 2
        self.poly(layer, [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)])

    def screw_at(self, *pts):
        for x, y in pts:
            self.B.circle("LG-BOLT", self.p((x, y)), 5), self.line("LG-BOLT", (x - 5, y), (x + 5, y)), self.line("LG-BOLT", (x, y - 5), (x, y + 5))

    def skin(self, a, b, at, up=True):
        """Каркасаас гадагш, дотогш үеүд. a, b: дагуух хэрчим; at(гүн, дагуу) → цэг. Гүн: 0 = каркасын гадна нүүр, гадагш сөрөг, дотогш w-ээс цааш."""
        w, x, self.x = model(self.S)["w"], 0.0, {}
        q = W_.rows(self.S["wall"], w, self.S["step"])
        k = next(i for i, (m, _) in enumerate(q) if m == "stud")

        def band(m, u, v):
            pts = [at(u, a), at(u, b), at(v, b), at(v, a)]
            if m in ("eps", "wool"):
                self.poly("LG-WOOL", pts, ("LG-WOOL", "ANSI31" if m == "wool" else "_USER_X", 6.0))
            elif m in ("osb", "osb2", "gyps"):
                self.poly("LG-GYPS", pts)
            elif m in ("stone", "render", "wood", "dark", "metal"):
                self.poly("LG-CLAD", pts, ("LG-CLAD", "SOLID", 1) if m != "render" else None)
        code = {"eps": 7, "wool": 7, "wrb": 8, "osb": 11, "osb2": 11, "gyps": 10, "vap": 9, "stone": 12, "render": 12, "wood": 12, "dark": 12, "metal": 12}
        for m, t in reversed(q[:k]):
            if t:
                band(m, x - t, x)
            elif m in ("wrb", "wind"):
                self.line("M-SEAL", at(x - 1, a), at(x - 1, b))
            if m in code:
                self.x[code[m]] = x - t / 2
            x -= t
        self.out, x = x, w
        for m, t in q[k + 1:]:
            if t > 5:
                band(m, x, x + t)
            elif m == "vap":
                self.line("M-SEAL", at(x + 1, a), at(x + 1, b))
            if m in code and m != "osb2":
                self.x[code[m]] = x + t / 2
            x += t
        self.inn = x

    def wall(self, w, z0, z1, wool=True):
        """Босоо огтлол, зүүн нь гадна. Каркас 0..w."""
        if wool:
            self.wool(2, z0, w - 2, z1)
        self.skin(z0, z1, lambda u, z: (u, z))


def _d_base(D):
    w = model(D.S)["w"]
    D.rect("LG-CONC", -20, -420, w + 520, -8, ("LG-CONC", "_USER_X", 7.0))
    D.solid("M-SEAL", -20, -8, w + 20, 0)
    D.wall(w, 0, 420)
    e = D.x[7] * 2 + 24 - 12
    D.rect("LG-WOOL", min(-60.0, e + 12), -420, -22, -8, ("LG-WOOL", "_USER_X", 6.0))
    D.you(0, 0, w)
    D.rect("LG-STUD", 3, 5, w - 3, 420)
    D.solid("LG-BOLT", w / 2 - 6, -160, w / 2 + 6, 30), D.solid("LG-BOLT", w / 2 - 12, 4, w / 2 + 12, 14)
    D.solid("LG-HEAD", w - 12, 6, w - 6, 230), D.solid("LG-HEAD", w - 52, 6, w - 6, 14)
    D.screw_at((w - 26, 110), (w - 26, 150), (w - 26, 190), (12, 24))
    D.note("гадна", (D.out - 60, 400)), D.note("дотор", (w + 110, 400))
    for n, at, z in ((10, (D.x[10], 330), 330), (9, (w + 1, 270), 270), (1, (w - 8, 215), 210), (4, (w - 9, 170), 150), (2, (w - 2, 30), 90), (5, (w + 15, -4), 30), (3, (w / 2, -130), -130), (26, (w + 60, -300), -300)):
        D.call(n, at, (w + 300, z))
    for n, z in ((12, 300), (7, 230), (8, 160), (11, 90)):
        D.call(n, (D.x[n], z), (D.out - 170, z))


def _d_corner(D):
    """Булан, план. Гадна нь доод, зүүн тал: хоёр ханын үеүд ташуу залгаагаар уулзана."""
    w = model(D.S)["w"]
    D.wool(2, 2, 620, w - 2), D.wool(2, w + 2, w - 2, 620)
    D.skin(0, 620, lambda u, v: (u if v < 1 else v, u))
    D.skin(0, 620, lambda u, v: (u, u if v < 1 else v))
    for x in (0, 60, 420):
        D.cee(x, 0, w, side=1, vert=True)
    D.cee(0, w + 4, w), D.cee(0, 460, w)
    D.screw_at((25, w + 4), (75, w + 4), (55, w / 2))
    for i, (n, at) in enumerate(((10, (500, D.x[10])), (9, (470, w + 1)), (1, (440, w / 2)), (6, (560, 25)), (11, (480, D.x[11])), (8, (520, D.x[8])), (7, (430, D.x[7])), (12, (380, D.x[12])))):
        D.call(n, at, (790, w + 150 - i * 68))
    D.call(19, (75, w + 4), (w + 190, w + 270))


def _d_head(D):
    """Цонхны дээд, доод: босоо огтлол."""
    w, hd = model(D.S)["w"], 200.0
    zb = -360.0
    D.wall(w, 0, hd + 190), D.wall(w, zb - 260, zb)
    D.you(0, hd + 190, w, side=-1)
    for x, s in ((w / 2 - 3, -1), (w / 2 + 3, 1)):
        D.cee(x, 0, hd, "LG-HEAD", s, vert=True)
    D.you(0, hd + 2, w)
    D.you(0, zb, w, "LG-SILL", -1)
    for a, b in ((-70, 0), (zb + 0, zb + 70)):
        D.rect("LG-DOOR", 10, min(a, b), 80, max(a, b))
    D.line("LG-DOOR", (38, zb + 70), (38, -70)), D.line("LG-DOOR", (52, zb + 70), (52, -70))
    D.line("LG-JACK", (0, zb), (0, 0)), D.line("LG-JACK", (w, zb), (w, 0))
    D.rect("LG-GYPS", D.out, -14, 8, -2), D.rect("LG-GYPS", D.out - 25, zb + 2, 8, zb + 12)
    for n, at, z in ((2, (w - 2, hd + 160), 370), (13, (w / 2 + 30, hd - 3), 230), (10, (D.x[10], 60), 90), (14, (w, -160), -160), (15, (76, -40), -40), (6, (w - 25, zb - 170), zb - 170)):
        D.call(n, at, (w + 280, z))
    D.call(7, (D.x[7], 120), (D.out - 170, 120)), D.call(11, (D.x[11], 280), (D.out - 170, 280)), D.call(12, (D.x[12], 200), (D.out - 170, 200))


def _d_heel(D):
    """Ферм хана дээр."""
    G = model(D.S)
    w, k = G["w"], math.tan(math.radians(D.S["deg"]))
    D.wall(w, -330, 0)
    D.rect("LG-STUD", 3, -330, w - 3, -4), D.you(0, 0, w, side=-1)
    D.rect("LG-BC", 0, 2, 620, 52)
    x1 = 480
    ov = min(320.0, D.S["over"]) or 0.0
    top = lambda x: HEEL + x * k
    D.bar("LG-TC", (-ov, top(-ov)), (x1, top(x1)), 50)
    D.rect("LG-WEB", 0, 52, 50, HEEL - 28)
    D.bar("LG-WEB", (560, 40), (330, top(330) - 20), 50)
    D.poly("LG-HEAD", [(6, 60), (6, HEEL - 40), (150, top(150) - 34), (150, 60)])
    c = math.cos(math.radians(D.S["deg"]))
    off = 25 / c
    for x in (-ov + 40, 60, 330) if ov > 200 else (60, 330):
        z = top(x) + off
        D.solid("LG-PURLIN", x - 26, z, x + 26, z + 28)
    D.line("LG-CLAD", (-ov - 30, top(-ov - 30) + off + 32), (x1, top(x1) + off + 32)), D.line("LG-CLAD", (-ov - 30, top(-ov - 30) + off + 36), (x1, top(x1) + off + 36))
    D.wool(150, 58, 620, 215)
    D.solid("LG-BOLT", w - 4, -90, w, 60), D.solid("LG-BOLT", w, 52, w + 70, 56)
    D.screw_at((30, 110), (30, 160), (110, 130), (110, 200), (w + 40, 30))
    hi = top(x1) + 60
    for n, at, z in ((22, (400, top(400) + off + 34), hi), (17, (430, top(430)), hi - 90), (18, (470, top(330) * 0.55), hi - 190), (6, (600, 150), 120), (16, (600, 25), 20), (20, (w - 2, -60), -70), (2, (w - 2, -20), -150), (1, (w - 8, -250), -240)):
        D.call(n, at, (780, z))
    e = min(D.out, -ov) - 130
    D.call(27, (12, HEEL - 60), (e, HEEL - 60)), D.call(21, (60, top(60) + off + 14), (e, HEEL + 130)), D.call(7, (D.x[7], -200), (e, -200))


def _d_ledger(D):
    """Хавтгай дээвэр: парапет, ферм тулах хөндлөвч."""
    w = model(D.S)["w"]
    D.wall(w, -260, 760)
    D.rect("LG-STUD", 3, -260, w - 3, 756), D.you(0, 760, w, side=-1)
    D.you(w + 4, -150, 150, "LG-LEDGER", 1, vert=True)
    D.rect("LG-BC", w + 10, 2, w + 560, 52), D.rect("LG-TC", w + 10, 380, w + 560, 430)
    D.rect("LG-WEB", w + 10, 52, w + 60, 380), D.bar("LG-WEB", (w + 60, 380), (w + 380, 40), 50)
    D.wool(w + 60, 58, w + 560, 230)
    D.solid("LG-GYPS", w + 34, 458, w + 560, 480)
    for x in (w + 80, w + 420):
        D.solid("LG-PURLIN", x, 430, x + 52, 458)
    D.line("M-SEAL", (w + 560, 484), (w + 34, 484)), D.line("M-SEAL", (w + 34, 484), (w + 34, 770)), D.solid("LG-CLAD", D.out - 20, 766, w + 50, 774)
    D.screw_at((w + 30, -40), (w + 30, -80), (w + 35, 27), (w + 35, 405))
    for n, at, z in ((2, (w - 3, 745), 700), (22, (w + 300, 484), 590), (21, (w + 446, 444), 500), (17, (w + 520, 400), 400), (18, (w + 200, 230), 300), (6, (w + 540, 150), 170), (16, (w + 540, 25), 40), (28, (w + 8, -120), -120), (1, (w - 6, -220), -230)):
        D.call(n, at, (w + 720, z))
    D.call(7, (D.x[7], 200), (D.out - 170, 200)), D.call(12, (D.x[12], 320), (D.out - 170, 320))


def _d_ridge(D):
    """Фермийн орой, нэг налуу бол хээ зангилаа."""
    k, c = math.tan(math.radians(D.S["deg"])), math.cos(math.radians(D.S["deg"]))
    for s in (-1, 1):
        D.bar("LG-TC", (s * 6, -6 * k), (s * 520, -520 * k), 50)
        D.bar("LG-WEB", (s * 40, -40 * k - 40), (s * 230, -560 - 40 * k), 50)
        for x in (90, 420):
            z = -x * k + 25 / c
            D.solid("LG-PURLIN", s * x - 26, z, s * x + 26, z + 28)
        D.line("LG-CLAD", (0, 25 / c + 34), (s * 520, -520 * k + 25 / c + 34))
    D.poly("LG-HEAD", [(-200, -200 * k + 20), (0, 20), (200, -200 * k + 20), (150, -200 * k - 150), (-150, -200 * k - 150)])
    D.screw_at(*[(s * x, -x * k - y) for s in (-1, 1) for x, y in ((60, 0), (110, 0), (160, 0), (70, 95), (90, 140))])
    for n, at, z in ((22, (240, -240 * k + 25 / c + 34), 110), (21, (420, -420 * k + 25 / c + 14), 10), (17, (470, -470 * k), -110), (27, (130, -200 * k - 130), -330), (19, (90, -90 * k - 140), -230), (18, (200, -500), -480)):
        D.call(n, at, (690, z))


def _d_floor(D):
    G = model(D.S)
    w, jd = G["w"], G["jd"]
    D.wall(w, 0, jd + DECK, False), D.wall(w, -280, 0), D.wall(w, jd + DECK, jd + 320)
    k = D.out
    D.rect("LG-STUD", 3, -280, w - 3, -4), D.you(0, 0, w, side=-1)
    D.you(0, 0, jd, "LG-RIM", 1, vert=True)
    D.rect("LG-JOIST", 6, 2, 560, jd - 2), D.line("LG-JOIST", (6, 8), (560, 8)), D.line("LG-JOIST", (6, jd - 8), (560, jd - 8))
    D.solid("LG-GYPS", 0, jd, 560, jd + DECK)
    D.you(0, jd + DECK, w), D.rect("LG-STUD", 3, jd + DECK + 5, w - 3, jd + 320)
    D.solid("LG-HEAD", 12, 30, 62, jd - 30)
    D.screw_at((37, 60), (37, jd / 2), (37, jd - 60), (w / 2, jd + 12))
    D.wool(w + 40, 10, 560, 110)
    for n, at, z in ((1, (w - 8, jd + 250), jd + 250), (25, (470, jd + 11), jd + 120), (23, (520, jd - 20), jd - 10), (6, (500, 60), 60), (2, (w - 3, -25), -60), (10, (D.x[10], -200), -200)):
        D.call(n, at, (720, z))
    D.call(24, (2, 50), (k - 170, 50)), D.call(7, (D.x[7], jd + 90), (k - 170, jd + 90))


def _d_profiles(D):
    """Профилийн огтлол, хэмжээ."""
    G = model(D.S)
    st, tr = G["prof"]["stud"], G["prof"]["track"]
    x = 0.0
    D.cee(x, 0, st[1]), D.dim(x, x + st[1], (0, -30)), D.dim(0, 50, (x, x - 30), True)
    D.note(pname(st), (x + st[1] / 2, -75)), D.note("босоо", (x + st[1] / 2, -112))
    x += st[1] + 200
    D.you(x, 0, tr[1]), D.dim(x, x + tr[1], (0, -30)), D.dim(0, 40, (x, x - 30), True)
    D.note(pname(tr), (x + tr[1] / 2, -75)), D.note("налуур", (x + tr[1] / 2, -112))
    y, x = -280.0, 0.0
    ch = G["prof"]["tc"]
    D.cee(x, y, ch[1], "LG-TC"), D.dim(x, x + ch[1], (y, y - 30)), D.note(pname(ch), (x + 50, y - 75)), D.note("фермийн бүс", (x + 50, y - 112))
    x += st[1] + 200
    D.poly("LG-PURLIN", [(x, y), (x + 25, y), (x + 33, y + 25), (x + 67, y + 25), (x + 75, y), (x + 100, y), (x + 100, y + 3), (x + 77, y + 3), (x + 69, y + 28), (x + 31, y + 28), (x + 23, y + 3), (x, y + 3)], ("LG-PURLIN", "SOLID", 1))
    D.note(pname(G["prof"]["purlin"]), (x + 50, y - 75)), D.note("дээврийн рейк", (x + 50, y - 112))


def details(S):
    flat = S["kind"] == "box"
    out = [("Хана, суурийн зангилаа", _d_base), ("Гадна булан, план", _d_corner), ("Цонхны дээд, доод", _d_head)]
    out.append(("Ферм, парапет", _d_ledger) if flat else ("Ферм хана дээр", _d_heel))
    if S["kind"] not in ("box", "shed"):
        out.append(("Фермийн орой", _d_ridge))
    if S["n"] > 1:
        out.append(("Давхар хоорондын зангилаа", _d_floor))
    return out + [("Профилийн огтлол", _d_profiles)]


def detail_sheets(S, x0):
    sc, ds, out = 10, details(S), []
    for g in range(0, len(ds), 3):
        B, used, cell = PR.Builder(sc), set(), 1260.0
        for i, (name, fn) in enumerate(ds[g:g + 3]):
            Q = PR.Builder(sc)
            fn(_Det(Q, S))
            bb = M._box(Q)
            D = _Det(B, S, x0 + (i + 0.5) * cell - (bb[0] + bb[2]) / 2, -bb[3])
            fn(D)
            used |= D.used
            M._title(B, f"{g + i + 1}. {name}  М 1:{sc}", x0 + (i + 0.5) * cell, B.h(9), 3.0)
        lo, names = M._box(B)[1], sorted(used)
        k = max(1, math.ceil(len(names) / 3))
        for i in range(0, len(names), k):
            PR._table(B, x0 + 20 + (i // k) * cell, lo - 130, "Тайлбар", [("№", 10), ("Материал, элемент", 76)], [(str(n), LEGEND[n]) for n in names[i:i + k]], row_mm=5.4)
        out.append((B, sc))
        x0 += 3800 + 15000
    return out


# ---------- Хүснэгт ----------
def table_sheets(S, rows, x0):
    G, out, B, col, x = model(S), [], PR.Builder(1), 0, x0
    w, per = total(S, rows)

    def flush():
        nonlocal B, col, x, x0
        out.append((B, 1))
        x0 += 385 + 15000
        B, col, x = PR.Builder(1), 0, x0

    def place(title, cols, lines, row_mm=5.6):
        nonlocal col, x
        wide, n = sum(c for _, c in cols), 36
        parts = [lines[i:i + n] for i in range(0, len(lines), n)] or [[]]
        for i, c in enumerate(parts):
            if x + wide > x0 + 378:
                flush()
            PR._table(B, x, 0.0, title + (f" ({i + 1}/{len(parts)})" if len(parts) > 1 else ""), cols, c, row_mm=row_mm)
            x, col = x + wide + 6, col + 1
    lines = [(r["mark"], r["name"], pname(r["prof"]), f"{r['len']:.0f}", str(r["n"]), f"{r['kg']:.1f}") for r in rows] + [("Нийт", "", "", "", str(sum(r["n"] for r in rows)), f"{w:.0f}")]
    place("Гангийн түүвэр", [("Марк", 14), ("Нэр", 39), ("Профиль", 31), ("Урт", 13), ("Тоо", 11), ("Жин, кг", 14)], lines)
    pl = []
    for W in G["walls"]:
        for p in W.panels:
            k = sum(m["cut"] / 1000 * kg(m["prof"]) * m["n"] for m in G["members"] if m.get("panel") == p["name"])
            pl.append((p["name"], f"{p['u'][1] - p['u'][0]:.0f}x{p['h']:.0f}", f"{k:.0f}"))
    place("Самбарууд", [("Самбар", 18), ("Хэмжээ", 24), ("Жин, кг", 16)], pl)
    if x + 112 > x0 + 378:
        flush()
    y = PR._table(B, x, 0.0, "Захиалга, 6 м саваагаар", [("Профиль", 34), ("Урт, м", 18), ("Саваа, ш", 18), ("Жин, кг", 18), ("Үлдэгдэл", 18)], [(pname(p), f"{a:.0f}", str(n), f"{k:.0f}", f"{e:.0f}%") for p, a, n, k, e in bars(rows)] + [("Нийт", "", "", f"{w:.0f}", "")], row_mm=5.6) - 12
    area = skin_area(S)
    mats = W_.materials(S["wall"], G["w"], S["step"], *area)
    if x + 230 > x0 + 378:
        out.append((B, 1))
        x0 += 385 + 15000
        B, x, y = PR.Builder(1), x0, 0.0
        y2 = PR._table(B, x, 0.0, "Гадна ханын материал, 10% нөөцтэй", [("Нэр", 84), ("Тоо", 18), ("Нэгж", 18)], mats, row_mm=5.6)
        x += 130
    else:
        PR._table(B, x + 112, 0.0, "Гадна ханын материал, 10% нөөцтэй", [("Нэр", 84), ("Тоо", 18), ("Нэгж", 18)], mats, row_mm=5.6)
    y = PR._table(B, x, y, "Бэхэлгээ, ойролцоо", [("Нэр", 78), ("Тоо, ш", 28)], fixings(S), row_mm=5.6) - 9
    f, r = LOADS["floor"], LOADS["roof"]
    notes = [f"Нийт {w / 1000:.1f} т, шалны 1 м²-т {per:.0f} кг. S350GD+Z275 цайрдсан ган.", "Үйлдвэрт уртаар нь бэлдвэл үлдэгдэл бараг гарахгүй; 6 м саваа авбал дээрх тоогоор.", f"Гадна ханын цэвэр талбай {area[0]:.0f} м², фронтон {area[1]:.0f} м² (фронтонд дулаалга ороогүй).", "Дотор ердийн хана, шат, дээврийн хуудас, таазны дулаалга, цонх, хаалга ороогүй.",
             f"Сонголтын ачаалал: дээвэр {r[0]:g}+{r[1]:g} кПа" + (f", шал {f[0]:g}+{f[1]:g} кПа" if S["n"] > 1 else "") + f", салхи {LOADS['wind']:g} кПа.", ENGINEER]
    if S["assumed"]:
        notes.append("Хэлээгүй тул сонгосон: " + ", ".join(S["assumed"]) + ".")
    for s in notes:
        for line in PR._wrap(s, 66):
            B.text("A-ANNO-TABL", line, (x, y), 2.5, align="l")
            y -= 4.4
        y -= 1.2
    out.append((B, 1))
    return out


# ---------- Иж бүрдэл ----------
def build(S, project="", author="JARVIS"):
    PR.LAYERS.update(M.LAYERS), PR._COLORS.update(M.COLORS)
    PR.LAYERS.update(dict(LAYERS, **W_.LAYERS)), PR._COLORS.update(dict(COLORS, **W_.COLORS))
    G, rows, made, x0 = model(S), schedule(S), [], 0.0

    def add(title, B, sc):
        nonlocal x0
        made.append((title, B, sc))
        x0 = max(PR._bbox(B.ops)[2], x0 + (PR.VIEW[2] - PR.VIEW[0]) * sc) + 15000 + (PR.VIEW[2] - PR.VIEW[0]) * sc / 2

    def fit(make):
        for sc in SCALES:
            B = make(sc, x0)
            b = M._box(B)
            if (b[2] - b[0]) / sc <= PR.VIEW[2] - PR.VIEW[0] - 4 and (b[3] - b[1]) / sc <= PR.VIEW[3] - PR.VIEW[1] - 4:
                break
        return B, sc
    seen = K._visible(scene(S))
    add("Каркасын 3D", *fit(lambda c, x: view_sheet(S, c, x, seen)))
    for lv in range(S["n"]):
        if lv:
            add(f"{lv + 1}-р давхрын дам нуруу", *fit(lambda c, x: floor_plan(S, lv, c, x)))
        add(f"{lv + 1}-р давхрын самбар", *fit(lambda c, x: wall_plan(S, lv, c, x)))
    add("Фермийн план", *fit(lambda c, x: roof_plan(S, c, x)))
    add("Огтлол 1-1", *fit(lambda c, x: section_sheet(S, c, x)))
    add("Ханын давхарга", *fit_wall(S, x0))
    for name, make in (("Самбар", wall_sheets), ("Ферм", truss_sheets), ("Зангилаа", detail_sheets), ("Гангийн түүвэр", lambda s, x: table_sheets(s, rows, x))):
        q = make(S, x0)
        for i, (B, sc) in enumerate(q):
            add(name + (f" {i + 1}" if len(q) > 1 else ""), B, sc)
    sheets, model_, bad = [], [], []
    for k, (title, B, sc) in enumerate(made):
        bb = M._box(B)
        info = {"project": project or title_of(S), "sheet_title": title, "scale": f"1:{sc}" if sc > 1 else "-", "sheet": f"{k + 1}/{len(made)}", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        sheets.append({"name": f"{k + 1:02d} {title}"[:31], "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), "sc": sc, "paper": PR.title_block(info), "bbox": bb, "ops": B.ops, "scale": info["scale"]})
        model_ += B.ops
        bad += PR.text_overlaps(B.ops)
    w, per = total(S, rows)
    res = {"model": model_, "sheets": sheets, "sc": made[0][2], "types": {}, "rgb": dict(M.COLORS, **dict(COLORS, **W_.COLORS)), "describe": f"{len(sheets)} хуудас, {w / 1000:.1f} т ган", "metal": {"rows": rows}}
    res["checks"] = checks(S, rows) + [("warn" if bad else "pass", "Бичиг давхцаагүй", f"{len(bad)} бичиг ойрхон ({', '.join(bad[:3])})" if bad else "зөв")]
    return res


def title_of(S):
    return f"Хөнгөн ган каркас, {S['L'] / 1000:g}x{S['B'] / 1000:g} м"


def unaligned(S):
    """Доороо босоо, дам нуруугүй газар тулсан фермүүд."""
    G, out = model(S), []
    if S["kind"] == "box":
        return out
    top = [w for w in G["walls"] if w.lv == S["n"] - 1]
    for t in G["trusses"]:
        if abs(t["zb"] - 25 - G["zt"]) > 1:                         # гол дээвэр дээр суух, саравчны ферм
            continue
        for v in t["sit"]:
            p = (t["c"], v) if t["ax"] == "x" else (v, t["c"])
            if not any(K._near(p, [w.a, w.b]) < w.w + 1 for w in top) and not any(q.get("porch") and q["r"][0] - 1 <= p[0] <= q["r"][2] + 1 and q["r"][1] - 1 <= p[1] <= q["r"][3] + 1 for q in G["wings"]):
                out.append((t["type"], p))
    return out


def checks(S, rows):
    G = model(S)
    out = [("warn", "Конструкцийн тооцоо", "профиль урьдчилсан: инженер тооцож батална")]
    loose = unaligned(S)
    out.append(("fail" if loose else "pass", "Ферм бүр даацын хананд тулсан", f"{len(loose)} үзүүр тулгуургүй" if loose else f"{len(G['trusses'])} ферм"))
    wide = [w.name for w in G["walls"] for a, b in _runs(0.0, w.len, [(o[0], o[1]) for o in w.ops]) for g in [sorted(m["loc"][0][0] for m in G["members"] if m["role"] in ("stud", "jack") and m["wall"] == w.name and m["loc"][0][1] < 1 and a - 1 <= m["loc"][0][0] <= b + 1)] if any(q - p > S["step"] + 76 for p, q in zip(g, g[1:]))]
    out.append(("fail" if wide else "pass", "Босоогийн алхам хэтрээгүй", f"{', '.join(sorted(set(wide))[:3])} самбарт хэтэрсэн" if wide else f"{S['step']:.0f} мм-ээс ихгүй"))
    lost = [w.name for w in G["walls"] for o in w.ops if not any(m["role"] == "head" and m["wall"] == w.name and abs(m["loc"][0][0] + 50 - o[0]) < 1 for m in G["members"])]
    out.append(("fail" if lost else "pass", "Нүх бүр дээд дам нуруутай", f"{len(lost)} нүх дутуу" if lost else f"{sum(len(w.ops) for w in G['walls'])} нүх"))
    have = sum(m["cut"] / 1000 * kg(m["prof"]) * m["n"] for m in G["members"])
    out.append(("pass" if abs(have - sum(r["kg"] for r in rows)) < 1 else "fail", "Түүвэр зурагтай таарсан", f"{sum(r['n'] for r in rows)} элемент"))
    q = W_.rows(S["wall"], G["w"], S["step"])
    R, bad = W_.resist(q, G["w"], S["step"]), W_.wet(q)[0]
    out.append(("warn" if R < W_.R_NEED or bad else "pass", "Гадна ханын дулаан, чийг", f"R {R:.1f}, норм {W_.R_NEED}" + ("; -40 °C-д чийг хуримтлах эрсдэлтэй, дулаалгыг зузаална" if bad else "")))
    if S["porch"] and not any(w.get("porch") for w in G["wings"]):
        out.append(("warn", "Үүдний саравч", "энэ хэмжээнд багтахгүй тул орхисон"))
    return out


def describe(S, rows):
    G = model(S)
    w, per = total(S, rows)
    P = G["prof"]
    text = [f"{title_of(S)}, {S['n']} давхар. Загвар: {KINDS[S['kind']][0].lower()}, дээврийн налуу {S['deg']:g}°.",
            f"Босоо {pname(P['stud'])}, фермийн бүс {pname(P['tc'])}, алхам {S['step']:.0f} мм" + (f", шалны дам нуруу {pname(P['joist'])}" if S["n"] > 1 else "") + ".",
            f"{sum(len(q.panels) for q in G['walls'])} ханын самбар, {len(G['trusses'])} ферм ({len(G['types'])} төрөл), {sum(len(q.ops) for q in G['walls'] if q.ext)} гадна нүх.",
            W_.text(S["wall"], G["w"], S["step"]),
            f"Нийт {w / 1000:.1f} т ган, шалны 1 м²-т {per:.0f} кг."]
    if S["assumed"]:
        text.append("Хэлээгүй тул сонгосон: " + ", ".join(S["assumed"]) + ".")
    text.append("⚠️ " + ENGINEER)
    return "\n".join(text)


HELP = ("Өөрчлөх бол: \"2 davhar bolgo\", \"naluu 35 gradus bolgo\", \"dorvoljin bolgo\", \"alham 400 bolgo\", \"tsuhuilt 600 bolgo\", \"tsonh 1.8x1.5 bolgo\", \"hemjeeg 16x12 bolgo\", \"dulaalgiig huvun bolgo\", \"dulaalga 200 mm bolgo\", \"gadnaa shavardlaga bolgo\". Өнгөт зураг: \"karkasiin render hii\", \"ongolgootoi render hii\".")
ASK = "Байшингийн хэмжээг хэлээрэй. Жишээ: \"14x11 hungun gan karkas baishin zur\"."
RENDER_MORE = "karkasiin render hii etssiin chanar"


def write_xlsx(S, res, out):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    G, wb, rows = model(S), Workbook(), res["metal"]["rows"]

    def table(ws, head, lines, widths):
        ws.append(head)
        for c in ws[1]:
            c.font = Font(bold=True)
        for r in lines:
            ws.append(r)
        for i, w in enumerate(widths):
            ws.column_dimensions["ABCDEFGH"[i]].width = w
        ws.freeze_panes = "A2"
    ws = wb.active
    ws.title = "Түүвэр"
    table(ws, ["Марк", "Нэр", "Профиль", "Урт, мм", "Тоо, ш", "Нэгж жин, кг", "Нийт жин, кг"], [[r["mark"], r["name"], pname(r["prof"]), round(r["len"]), r["n"], round(r["kg1"], 3), f"=E{i}*F{i}"] for i, r in enumerate(rows, 2)], (10, 28, 20, 11, 9, 14, 14))
    n = ws.max_row
    ws.append(["Нийт", "", "", "", f"=SUM(E2:E{n})", "", f"=SUM(G2:G{n})"])
    per = {}
    for m in G["members"]:
        for k in ("panel", "truss"):
            if m.get(k):
                q = per.setdefault(m[k], {})
                q[m["mark"]] = (q.get(m["mark"], (0,))[0] + m["n"], m)
    table(wb.create_sheet("Самбар бүрээр"), ["Самбар", "Марк", "Нэр", "Профиль", "Урт, мм", "Тоо, ш"], [[p["name"], k, ROLES[m["role"]][1], pname(m["prof"]), round(m["cut"]), c] for W in G["walls"] for p in W.panels for k, (c, m) in per.get(p["name"], {}).items()], (12, 10, 28, 20, 11, 9))
    table(wb.create_sheet("Ферм бүрээр"), ["Ферм", "Фермийн тоо", "Марк", "Нэр", "Профиль", "Урт, мм", "1 фермд, ш"], [[T["name"], T["n"], k, ROLES[m["role"]][1], pname(m["prof"]), round(m["cut"]), c // T["n"]] for T in G["types"] for k, (c, m) in per.get(T["name"], {}).items()], (10, 13, 10, 28, 20, 11, 12))
    table(wb.create_sheet("Захиалга 6 м"), ["Профиль", "Нийт урт, м", "6 м саваа, ш", "Жин, кг", "Үлдэгдэл, %"], [[pname(p), round(a, 1), k, round(g), round(e)] for p, a, k, g, e in bars(rows)], (22, 14, 14, 12, 14))
    table(wb.create_sheet("Ханын материал"), ["Нэр", "Тоо (10% нөөцтэй)", "Нэгж"], [[a, float(b), c] for a, b, c in W_.materials(S["wall"], G["w"], S["step"], *skin_area(S))], (52, 20, 10))
    table(wb.create_sheet("Нүх"), ["Хана", "Төрөл", "Өргөн, мм", "Өндөр, мм", "Доод ирмэг, мм", "Гадна хана"], [[W.name, "цонх" if o[4] == "window" else "хаалга, гарц", round(o[1] - o[0]), round(o[3] - o[2]), round(o[2]), "тийм" if W.ext else "үгүй"] for W in G["walls"] for o in W.ops], (10, 16, 12, 12, 16, 12))
    table(wb.create_sheet("Анхаарах"), ["Тайлбар"], [[ENGINEER], ["Дотор ердийн хана, шат, дээврийн хуудас, таазны дулаалга, цонх, хаалга ороогүй."]] + [[f"{a}: {b} ш"] for a, b in fixings(S)], (100,))
    wb.save(str(out))
    return out


# ---------- Каталог ----------
def example(kind, n=1):
    L, B = {"cross": (14000.0, 11000.0), "ell": (14000.0, 12000.0), "tee": (15000.0, 11000.0), "gable": (12000.0, 9000.0), "hip": (13000.0, 9000.0)}.get(kind, (12000.0, 8000.0))
    return finish(dict(defaults(kind, n, L, B), L=L, B=B, n=n, kind=kind, src="size", ops=None, set=[], assumed=[]))


class _Fast(K._Fast):
    """Жижиг зурагт ирмэгийн шугам бүх зүйлийг харлуулдаг тул зөвхөн өнгөт талууд."""

    def draw(self, B, x0, y0):
        for p, layer in self.faces:
            if layer != "LG-CONC":
                B.pl(layer, [(x0 + u, y0 + v) for u, v in p], True)


def picture(out):
    import jarvis_roofing as R
    cells = []
    for k in ORDER:
        S = example(k)
        w, per = total(S)
        cells.append((_Fast(scene(S, coarse=True)), COLORS, KINDS[k][0], PR._wrap(KINDS[k][1], 44)[:2] + [f"Жишээ {S['L'] / 1000:g}x{S['B'] / 1000:g} м, {w / 1000:.1f} т ган"]))
    return R._board(out, "Хөнгөн ган каркас байшин: 7 загвар", "Зурах: \"14x11 hungun gan karkas baishin zur\" эсвэл \"3-r zagvaraar 15x12 lgs baishin zur\". Хэмжээ дурын, 1-3 давхар.", cells, 4)


def listing():
    return "\n".join(f"{i}. {KINDS[k][0]}: {KINDS[k][1]}" for i, k in enumerate(ORDER, 1))


# ---------- Рендерт өгөх өгөгдөл ----------
def scene3d(S):
    """blender/jarvis_lgs.py-д өгөх JSON (метр)."""
    G = model(S)

    def m(p):
        return [round(v / 1000, 4) for v in p]
    ms = []
    for q in G["members"]:
        _, nr, v = frame_of(q)
        ms.append({"role": q["role"], "p": q["prof"][0], "t": q["prof"][-1] / 1000, "n": q["n"], "d": m(q["d"]), "pts": [m(p) for p in q["pts"]], "nr": [round(c, 5) for c in nr], "v": [round(c, 5) for c in v]})
    ends = []                                                       # фронтон: (a, b, гадагш, оройн цэгүүд)
    tan = math.tan(math.radians(S["deg"]))
    for w in G["wings"]:
        x0, y0, x1, y1 = w["r"]
        zw = G["zt"] if w["lv"] == S["n"] else G["z"][w["lv"] - 1] + S["H"]
        a, b, lo, hi = (y0, y1, x0, x1) if w["ax"] == "x" else (x0, x1, y0, y1)
        hz, D = zw + HEEL, b - a
        prof = {"gable": [(a, zw), (a, hz), ((a + b) / 2, hz + D / 2 * tan), (b, hz), (b, zw)], "shed": [(a, zw), (a, hz), (b, hz + D * tan), (b, zw)]}.get(w["roof"])
        for c, out in ((lo, -1), (hi, 1)) if prof else ():
            if w is not G["wings"][0] and out > 0:
                continue
            ends.append({"pts": [m((c, v, z) if w["ax"] == "x" else (v, c, z)) for v, z in prof], "out": [out, 0] if w["ax"] == "x" else [0, out]})
        if w["roof"] in ("gable", "hip", "shed") and not w.get("porch"):      # хана дээрх фермийн зах
            for v, out in ((a, -1), (b, 1)):
                z = hz + (D * tan if w["roof"] == "shed" and out > 0 else 0.0)
                ends.append({"pts": [m((r, v, q) if w["ax"] == "x" else (v, r, q)) for r, q in ((lo, zw), (hi, zw), (hi, z), (lo, z))], "out": [0, out] if w["ax"] == "x" else [out, 0], "k": 0.0 if w["roof"] == "shed" and out > 0 else tan, "wide": False})
        if w["roof"] == "hip":
            for c, out in ((lo, -1), (hi, 1)):
                ends.append({"pts": [m((c, v, q) if w["ax"] == "x" else (v, c, q)) for v, q in ((a, zw), (b, zw), (b, hz), (a, hz))], "out": [out, 0] if w["ax"] == "x" else [0, out], "k": tan})
    walls = [{"a": m(W.a), "b": m(W.b), "n": list(W.n), "z": W.z / 1000, "h": (W.h + (G["jd"] + DECK if W.lv < S["n"] - 1 else 0.0)) / 1000, "ops": [m(o[:4]) + [o[4]] for o in W.ops]} for W in G["walls"] if W.ext]
    ring = [m(p) for p in G["ring"]]
    return {"L": S["L"] / 1000, "B": S["B"] / 1000, "n": 1, "H": (G["top"] + 100) / 1000, "clad": W_.clean(S["wall"])["fin"], "skin": round(sum(t for m, t in W_.rows(S["wall"], G["w"], S["step"])[:[m for m, _ in W_.rows(S["wall"], G["w"], S["step"])].index("stud")]) / 1000, 4), "kind": S["kind"], "members": ms, "cols": [], "storeys": [ring], "slabs": [ring], "walls": walls, "ends": ends, "roofs": [[m(p) for p in f] for f in G["faces"]],
            "porch": next((m(w["r"]) for w in G["wings"] if w.get("porch")), None), "levels": m(G["z"]), "flat": S["kind"] == "box", "y0": min(w["r"][1] for w in G["wings"]) / 1000}
