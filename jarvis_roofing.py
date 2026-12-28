"""JARVIS: дээврийн төмөр. Дээврийн хэлбэр бүрд (1, 2, 4 налуу, хагас 4 налуу, мансард, A-frame, үндэсний, бөмбөгөр, гэр, Г хэлбэр) тохирсон хуудасны
профиль, хэмжээ, хуваалт, эсгүүр, зангилаа, түүвэр, 3D зураг.

"deevriin tehnikiin zurag garga" (зурсан план), "12x10 dorvon naluu deeveriin tomor zur", "8x6 a frame deeveriin tomriin zurag gargaa", "deeveriin helber haruul", "deeveriin material haruul", эсвэл зурсан
планаас. Байшингийн ердийн иж бүрдэлд эдгээр хуудас ОРОХГҮЙ (файл томрох тул), зөвхөн хүсэхэд. Хавтгай план дээр биш, налуугийн ЖИНХЭНЭ уртаар тооцно. Даац, цас, салхины тооцоо ХИЙХГҮЙ.

Геометр: дээвэр = нүүрнүүд (facet). Нүүрний өөрийн координат: u карнизын дагуу, v карнизаас дээш (планд), s = налуугийн дагуух урт, lo(u)..hi(u) хооронд. Өндөр нь зөвхөн v-ээс
хамаарах тул муруй нүүр (үндэсний, бөмбөгөр) ч хуудас болж дэлгэгдэнэ. Нүүр бүрийг ажлын өргөнөөр зурвас болгож зүснэ. Координат мм, 0,0 = хананы гадна булан, z 0 = шал.

Хэмжээсийн эх сурвалж: С-21, НС-35, Н-60, Н-75, МП-20 ба металл черепицийн нийт/ажлын өргөн, алхам, урт: Металл Профиль, АТР дээвэр 2019; фальц 517/482, h30, ≤12 м, ≥10°, банзны зай:
Grand Line Кликфальц; Декра 1335x415, ажлын 1260x367, 3.10 кг/ш, 0.43 мм, ≥12°: Decra Classic data sheet; налуу ≥12°, босоо давхцал ≥250, карнизаас 30-50 гарна, нурууны завсар 60-80, ендова тэнхлэгээс 60-100, туузны давхцал, банзны алхам: Grand Line профнастил.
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
    ("draw", "Дээврийн төмөр, 4 налуу", "12x10 dorvon naluu deeveriin tomor zur", {"sheets": 7}),
    ("draw", "Дээврийн төмөр, A-frame", "9x7 a frame deeveriin tomriin zurag gargaa", {"sheets": 6}),
    ("draw", "Дээврийн төмөр, үндэсний", "14x10 undesnii ulamjlalt deeveriin tomor zur", {"sheets": 7}),
    ("draw", "Дээврийн төмөр, Г хэлбэр", "14x8 g helberiin deeveriin tomor zur, jiguur 6x4", {"sheets": 7}),
    ("draw", "Дээврийн Декра ваар", "10x8 hoyor naluu dekra deeveriin tehnikiin zurag garga", {"sheets": 6}),
    ("draw", "Дээврийн техникийн зураг, зурсан планаас", "deevriin tehnikiin zurag garga", {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "sheets": 6}),
    ("draw", "Дээврийн хучилт байшингийн планд", "deeveriig dekra bolgo", {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "changed": "facade", "sheets": 15}),
    ("draw", "Дээврийн материал каталогоос", ["deeveriin material haruul", "7-r materialiig songo"], {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "changed": "facade", "sheets": 15}),
    ("draw", "Дээврийн хэлбэр, материалын зураг", ["deeveriin helber haruul", "deeveriin material haruul"], {"files": "png", "count": 2}),
]

# Хучилт: нэр, төрөл, нийт өргөн, ажлын өргөн, өндөр, долгионы алхам, үеийн алхам, хамгийн урт, бага налуу °, давхцал, карнизаас гарах, ган мм, ороомгийн өргөн
COVERS = {
    "c21": ("Профиль төмөр С-21", "prof", 1051, 1000, 21, 100.0, 0, 12000, 12, 250, 40, 0.5, 1250),
    "mp20": ("Профиль төмөр МП-20", "prof", 1150, 1100, 20, 137.5, 0, 12000, 12, 250, 40, 0.5, 1250),
    "hc35": ("Профиль төмөр НС-35", "prof", 1060, 1000, 35, 200.0, 0, 12000, 12, 250, 40, 0.5, 1250),
    "h60": ("Профиль төмөр Н-60", "prof", 902, 845, 60, 211.25, 0, 12000, 12, 250, 40, 0.7, 1250),
    "h75": ("Профиль төмөр Н-75", "prof", 800, 750, 75, 187.5, 0, 12000, 12, 250, 40, 0.7, 1250),
    "tile": ("Металл черепиц", "tile", 1190, 1100, 21, 1100 / 6, 350, 8200, 12, 130, 50, 0.5, 1250),
    "seam": ("Фальцан төмөр", "seam", 517, 482, 30, 482.0, 0, 12000, 10, 130, 25, 0.5, 625),
    "decra": ("Декра, чулуун ширхэгтэй ган ваар", "panel", 1335, 1260, 25, 180.0, 367, 415, 12, 48, 48, 0.43, 0),
}
OTHERS = {"shingle": "Битумэн зөөлөн хавтан", "clay": "Шавар ваар", "sand": "Сэндвич хавтан"}
GALLERY = ("c21", "hc35", "h60", "h75", "tile", "decra", "seam", "shingle", "clay", "sand")
COVER_WORDS = (("decra", ["декра", "dekra", "decra", "чулуун ширхэг", "chuluun shirheg", "чулуун ваар", "chuluun vaar"]), ("clay", ["шавар", "shavar", "керамик", "keramik"]), ("shingle", ["битум", "bitum", "shingl", "шингл", "зөөлөн дээв", "zoolon deev", "зөөлөн хавт", "zoolon havt", "зөөлөн хучил", "zoolon huchil"]),
               ("seam", ["фальц", "falts", "falc", "фалц", "faltz", "кликфал", "klikfal", "clickfal"]), ("tile", ["черепиц", "cherepits", "cherepic", "cherpits", "черпиц", "ваар", "vaar", "monterr", "монтерр"]))
PROFW = ["профнастил", "profnastil", "профлист", "proflist", "профиль", "profil", "долгио", "dolgio"]

# Хэлбэр: нэр, налуу° (доод, дээд), цухуйлт, хучилт, хананы өндөр
SHAPES = {
    "shed": ("Нэг налуу", (15, 15), 500, "hc35", 3000), "gable": ("Хоёр налуу", (30, 30), 500, "tile", 3000), "hip": ("Дөрвөн налуу", (30, 30), 500, "tile", 3000),
    "half": ("Хагас дөрвөн налуу", (40, 40), 500, "tile", 3000), "mansard": ("Мансард", (65, 28), 300, "tile", 3000), "aframe": ("A-frame", (60, 60), 150, "seam", 500),
    "trad": ("Үндэсний уламжлалт", (18, 48), 900, "seam", 3300), "dome": ("Бөмбөгөр", (68, 12), 500, "seam", 3000), "ger": ("Гэр хэлбэр, тоонотой", (30, 30), 300, "seam", 2200),
    "ell": ("Г хэлбэр", (30, 30), 500, "tile", 3000),
}
ORDER = ("shed", "gable", "hip", "tent", "half", "mansard", "aframe", "ell", "trad", "dome", "ger")        # каталогийн дугаар; tent = дөрвөлжин суурьтай 4 налуу
SHAPE_WORDS = (
    ("half", ["хагас дөрвөн", "hagas dorvon", "hagas durvun", "хагас 4", "hagas 4"]), ("mansard", ["мансард", "mansard", "мансарт", "mansart"]),
    ("aframe", ["a frame", "a-frame", "aframe", "а frame", "а-frame", "a freim", "а фрейм", "а-фрейм", "a helber", "а хэлбэр", "a freym"]),
    ("trad", ["үндэсн", "undesn", "undsen", "уламжлал", "ulamjlal", "сүмийн", "sumiin", "хийдийн", "hiidiin"]), ("ger", ["гэр хэлбэр", "ger helber", "тооно", "toono", "гэрийн хэлбэр", "geriin helber"]),
    ("dome", ["мөөг", "moog", "muug", "бөмбөгөр", "bombogor", "bumbugur", "бөөрөнхий", "booronhii", "buurunhii", "купол", "kupol", "dome"]),
    ("tent", ["майхан", "maihan", "пирамид", "piramid", "pyramid"]),
    ("hip", ["дөрвөн нал", "dorvon nal", "durvun nal", "4 нал", "4 nal", "дөрвөн тал", "dorvon tal", "durvun tal", "4 тал", "4 tal", "вальм"]),
    ("gable", ["хоёр нал", "hoyor nal", "hoer nal", "2 нал", "2 nal", "хоёр тал", "hoyor tal", "2 тал", "2 tal"]), ("shed", ["нэг нал", "neg nal", "1 нал", "1 nal", "нэг тал", "neg tal"]))
ROOFW = M.ROOFW + ["deewer", "deewr", "deevir", "devriin", "deveriin", "dever"]
METALW = ["төмөр", "төмр", "tomor", "tomr", "tumur", "tumr", "метал", "metal", "хуудас", "huudas", "хучилт", "huchilt"]
SHOWW = ["харуул", "haruul", "үзүүл", "uzuul", "uzuuleech", "сонголт", "songolt", "жагсаалт", "jagsaalt", "show"]
MATW = ["материал", "material", "хучилт", "huchilt"] + METALW[:8]
KINDW = ["хэлбэр", "helber", "төрөл", "төрл", "torol", "torl", "turul", "turl", "загвар", "zagvar", "янз", "yanz"]
SCALES = (20, 25, 30, 40, 50, 75, 100, 125, 150, 200, 250, 300, 400, 500)
RIDGE_GAP, VALLEY_GAP, MIN_LEN, RING, NGON = 35.0, 80.0, 500.0, 750.0, 12
EDGES = {"eave": "Карниз", "ridge": "Нуруу", "hip": "Ирмэгийн нуруу", "valley": "Хотгор (ендова)", "verge": "Хажуу ирмэг", "break": "Налуугийн хугарал", "top": "Дээд ирмэг", "ring": "Тоононы хүрээ"}
TECH = ["техник", "tehnik", "tekhnik", "tehnig", "зангилаа", "zangilaa", "zangila", "задаргаа", "zadargaa", "zadarga", "бүтэц", "бүтээц", "butets", "buteets"]
ENGINEER = "Цас, салхины ачаалал, дам нуруу, банзны алхам, шургийн тоог инженер тооцоолж батална. JARVIS тооцоо хийгээгүй."
TONES = 14
LAYERS = dict(M.LAYERS, **{
    "M-PANL": (7, 30, "Continuous", "Дээврийн төмрийн хуудас"), "M-RIBS": (8, 9, "Continuous", "Хуудасны үе, долгио"), "M-WOOD": (34, 25, "Continuous", "Модон хийц"),
    "M-MEMB": (4, 25, "Continuous", "Ус тусгаарлах мембран"), "M-3D-EDGE": (7, 18, "Continuous", "3D: ирмэг"), "M-3D-SEAM": (8, 9, "Continuous", "3D: хуудасны зааг"),
    **{f"M-3D-ROOF-{k}": (8, 0, "Continuous", "3D: дээвэр") for k in range(TONES)}, **{f"M-3D-{m}-{f}": (8, 0, "Continuous", "3D: өнгө") for m in ("BODY", "TRIM", "GLAS", "GOLD", "TIMB", "WOOL", "MEMB", "VAPR") for f in "FST"}})
COLORS = dict(M.COLORS, **{"M-WOOD": (165, 105, 50), "M-MEMB": (0, 150, 170), "M-RIBS": (150, 150, 150), "M-3D-EDGE": (35, 35, 38)})
BASE = {"panel": (166, 72, 50), "tile": (134, 50, 42), "seam": (72, 82, 94), "prof": (62, 94, 122)}


# ---------- Хүсэлт ----------
def _norm(text):
    return M._tidy(text).replace("зураас", " ").replace("zuraas", " ")


def _pick(t):
    """"3-r helbereer", "4-r materialaar" → ("shape" | "cover", түлхүүр)."""
    out = {}
    for m in re.finditer(r"(?<![\dx.])(\d{1,2})\s*-?\s*(?:р|r|дугаар|dugaar|dahi|дахь)?\s+(хэлбэр|helber|төрөл|төрл|torol|torl|загвар|zagvar|материал|material|хучилт|huchilt|төмр|төмөр|tomr|tomor)", t):
        n, mat = int(m.group(1)), m.group(2)[0] in "мmт" and m.group(2)[:3] in ("мат", "mat", "төм") or m.group(2)[:2] in ("ху", "hu") or m.group(2)[:3] == "tom"
        pool = GALLERY if mat else ORDER
        if 1 <= n <= len(pool):
            out["cover" if mat else "shape"] = pool[n - 1]
    return out


def request(text, has, live=False, shown=False):
    """{"do": "draw" | "edit" | "show" | "pick", "what"} эсвэл None. pick: каталогоос сонгосон. live: сүүлд нь дээврийн төмөр зурсан, shown: каталогийг саяхан харуулсан."""
    t = _norm(text)
    roof, dims, got = has(t, ROOFW), re.search(r"\d+x\d+", t), changes(t, has)
    if has(t, M.OTHER + ["фасад", "fasad", "facade", "сэндвич", "sendvich", "sendwich", "sandwich", "sandvich"]):
        return None
    if roof and has(t, SHOWW + ["ямар", "yamar"]) and not dims and not has(t, M.EDIT):
        if has(t, MATW + PROFW):
            return {"do": "show", "what": "material"}
        if has(t, KINDW):
            return {"do": "show", "what": "shape"}
    named = "shape" in got or "cover" in got
    if (live or shown) and (roof or named or "maxlen" in got or "ins" in got) and has(t, M.EDIT + ["сонго", "songo", "авъя", "avya"]) and got and not dims:
        return {"do": "edit" if live else "pick"}
    if not roof or not has(t, M.TASK) or has(t, M.PANEL + ["план!", "plan!", "plang", "планы"]) or has(t, M.EDIT) or has(t, ["3d"]) and not has(t, TECH):
        return None
    metal = has(t, METALW + PROFW + TECH) or "cover" in got
    if dims and has(t, M.PLAIN) and (not metal or re.search(r"(дээвэртэй|дээвэртэ|de+[vw]e?r?tei|налуутай|naluutai)", t)):      # "12x10 dorvon naluu deevertei baishin zur": байшингийн план
        return None
    return {"do": "draw"} if metal or "shape" in got else None


def changes(text, has):
    t, out = _norm(text), {}
    if re.search(r"(?<!\w)(г|g|l)[ -]?(хэлбэр|helber|shape)", t):
        out["shape"] = "ell"
    else:
        s = next((k for k, ws in SHAPE_WORDS if has(t, ws)), None)
        if s:
            out["shape"] = s
    code = re.search(r"(?<!\w)(?:(нс|ns|hc|hs)[ -]?35|(мп|mp)[ -]?20|([нhn])[ -]?(60|75)|[сcs][ -]?(20|21))(?!\d)", t)
    if code:
        out["cover"] = "hc35" if code.group(1) else "mp20" if code.group(2) else "h" + code.group(4) if code.group(3) else "c21"
    else:
        s = next((k for k, ws in COVER_WORDS if has(t, ws)), None) or ("c21" if has(t, PROFW) else None)
        if s:
            out["cover"] = s
    out.update(_pick(t))
    m = re.search(M.NUM + r"\s*(%|хувь|huvi|градус|gradus|°)", t)
    if m and 1 <= M._n(m.group(1)) <= 300:
        a = M._n(m.group(1)) if m.group(2) in ("градус", "gradus", "°") else math.degrees(math.atan(M._n(m.group(1)) / 100))
        if a <= 75:
            out["deg"] = round(a, 2)
    m = re.search(r"(?:цухуйлт|tsuhuilt|suhuilt|tsuhuil|цухуйл)\w*\s*" + M.NUM, t)
    if m and 0 <= M._mm(m.group(1), 10) <= 2000:
        out["over"] = M._mm(m.group(1), 10)
    if has(t, ["дулаалгагүй", "dulaalgagui", "хүйтэн дээвэр", "huiten deever"]):
        out["ins"] = 0.0
    m = re.search(r"(?:дулаалга|dulaalg|хөвөн|huvun|hovon)\w*\s*(\d{2,3})(?!\d)|(?<!\d)(\d{2,3})\s*(?:мм|mm)\w*\s*(?:дулаалга|dulaalg|хөвөн|huvun|hovon)", t)
    if m and 50 <= int(m.group(1) or m.group(2)) <= 400:
        out["ins"] = float(m.group(1) or m.group(2))
    m = re.search(r"(?:хуудас|huudas|huudsan|хуудс)\w*\s+(?:урт|urt)\w*\s*" + M.NUM, t)
    if m and 1000 <= M._mm(m.group(1), 20) <= 12000:
        out["maxlen"] = M._mm(m.group(1), 20)
    m = re.search(r"(?:өндөр|ондор|undur|ondor)\w*\s*" + M.NUM, t)
    if m and 200 <= M._mm(m.group(1)) <= 30000:
        out["H"] = M._mm(m.group(1))
    m = re.search(r"(?:жигүүр|jiguur|jigvvr|салаа|salaa)\w*\s*" + M.NUM + "x" + M.NUM, t)
    if m:
        out["wing"] = (M._mm(m.group(1)), M._mm(m.group(2)))
    c = next((k for k in ("graphite", "white", "beige", "grey", "black", "red", "brown", "green", "blue", "yellow") if has(t, F.COLORS[k][2])), None)
    if c:
        out["color"] = c
    return out


def _spec(**k):
    return dict({"shape": "gable", "cover": None, "deg": None, "over": None, "maxlen": None, "H": None, "wing": None, "color": None, "ins": 200.0, "set": [], "drop": True, "more": []}, **k)


def parse(text, has):
    """Хэмжээ хэлсэн хүсэлт → spec, хэлээгүй бол None. Урт x өргөн [x хананы өндөр], дугуй бол голч."""
    t = _norm(text)
    body = re.sub(r"(?:жигүүр|jiguur|jigvvr|салаа|salaa)\w*\s*[\d.,]+x[\d.,]+", " ", t)
    m, got = re.search(M.NUM + "x" + M.NUM + "(?:x" + M.NUM + ")?", body), changes(text, has)
    d = re.search(M.NUM + r"\s*(?:м|m|метр|metr)?\s*(?:голч|golch|диаметр|diametr)|(?:голч|golch|диаметр|diametr)\w*\s*" + M.NUM, body)
    if m:
        a, b = M._mm(m.group(1), 500), M._mm(m.group(2), 500)
        if m.group(3):
            got.setdefault("H", M._mm(m.group(3)))
    elif d:
        a = b = M._mm(d.group(1) or d.group(2), 500)
    else:
        return None
    S = _spec(L=a, B=b, src="size")
    if "shape" not in got:
        S["more"] = ["хэлбэр: хоёр налуу"]
    return change(S, got)


def from_plan(plan):
    """Зурсан планаас: гадна хэмжээ, дээврийн хэлбэр, налуу, цухуйлт нь фасадын зурагтай ижил."""
    g = F.roof_geo(plan)
    kind = {"gable": "gable", "hip": "hip"}.get(g["kind"], "flat")
    if g["kind"] == "form":                 # мансард, A-frame; Г, П хэлбэрийнх шовх жигүүртэй тул энэ модулийн "ell"-ээс өөр
        kind = plan["roof"] if plan["roof"] in SHAPES else "gable"
    S = _spec(L=plan["w"] * 1000.0, B=plan["d"] * 1000.0, src="plan", shape=kind, H=F.top_z(plan))
    if g["kind"] == "form":
        S.update(H=g["form"]["base"] * 1000, over=g["over"], set=["over", "H"])
        if plan.get("yards"):
            S["no"] = "Г, П хэлбэрийн байшингийн дээврийн хуудасны хуваалтыг энэ хэсэг хараахан зурдаггүй. Дээврийн план, талбай, ендов нь байшингийн иж бүрдэлд бий."
        elif kind == "aframe" and plan["w"] > plan["d"]:
            S["no"] = "Энэ A-frame-ийн нуруу богино талынхаа дагуу тул хуудасны хуваалтыг хараахан зурдаггүй. Урт нь өргөнөөсөө их A-frame-д зурна."
        elif kind == "mansard":
            S["brk"] = (FM.TOP_Z - FM.KNEE) / math.tan(math.radians(FM.STEEP)) * 1000 + g["over"]
            S["more"] = ["люкарн цонхны онгойлгыг хуудаснаас хасаагүй"] if FM.dormers(plan) else []
    elif kind != "flat":
        S.update(deg=math.degrees(math.atan(g["slope"])), over=g["over"], drop=kind == "gable", set=["deg", "over", "H"])
    else:
        S["set"] = ["H"]
    look = plan.get("facade") or {}
    if look.get("cover") in COVERS:
        S["cover"], S["set"] = look["cover"], S["set"] + ["cover"]
    c = str(F.look(plan)[1]["roof"]).split(":")[-1]
    S["color"] = c if c in F.COLORS else None
    return finish(S)


def change(S, got):
    S, got = dict(S), dict(got)
    if S["src"] == "plan":
        got.pop("H", None)
    if got.get("shape") and got["shape"] != S["shape"]:            # шинэ хэлбэр өөрийн налуу, цухуйлттай
        S["set"] = [k for k in S["set"] if k in ("cover", "maxlen", "H", "color", "wing", "ins")]
        S["drop"] = True
        S["more"] = [m for m in S["more"] if not m.startswith("хэлбэр")]
    S.update(got)
    S["set"] = sorted(set(S["set"]) | set(got))
    return finish(S)


def finish(S):
    """Хэлээгүй утгыг дээврийн хэлбэрээс нь нөхнө."""
    S = dict(S)
    if S["shape"] == "tent":
        S["shape"] = "hip"
    if S["shape"] == "flat":
        S["assumed"] = []
        return S
    name, (a0, a1), over, cover, H = SHAPES[S["shape"]]
    bend = a0 != a1 and S["shape"] != "mansard"
    if "deg" in S["set"] and not bend:
        a0, a1 = (S["deg"], S["deg"]) if S["shape"] != "mansard" else (a0, S["deg"])
    S["a0"], S["a1"], S["bend"] = a0, a1, bend
    if "over" not in S["set"]:
        S["over"] = float(over)
    if "H" not in S["set"]:
        S["H"] = float(H)
    if "cover" not in S["set"]:
        S["cover"] = "seam" if min(a0, a1) < 12 else cover
    if S["cover"] in COVERS:
        c = COVERS[S["cover"]]
        top = float(min(c[7], 12000 if c[1] == "seam" else 6000))
        if c[1] == "panel":
            S["maxlen"] = float(c[7])
        else:
            S["maxlen"] = min(S["maxlen"], float(c[7])) if "maxlen" in S["set"] else top
    if S["shape"] == "ell" and "wing" not in S["set"]:
        a, b = max(S["L"], S["B"]), min(S["L"], S["B"])
        S["wing"] = (round(min(b, a * 0.45) / 100) * 100.0, round(a * 0.3 / 100) * 100.0)
    out = [] if "deg" in S["set"] and not bend else [f"налуу {_slope(S)}"]
    out += [s for k, s in (("over", f"цухуйлт {S['over']:.0f} мм"), ("cover", "хучилт: " + (COVERS[S["cover"]][0] if S["cover"] in COVERS else "")), ("ins", f"дулаалга {S['ins']:.0f} мм эрдэс хөвөн"), ("H", f"хананы өндөр {S['H'] / 1000:g} м"),
                           ("maxlen", f"хуудасны дээд урт {(S['maxlen'] or 0) / 1000:g} м")) if k not in S["set"] and not (k == "maxlen" and S["cover"] == "decra")]
    if S["shape"] == "ell" and "wing" not in S["set"]:
        out.append(f"жигүүр {S['wing'][0] / 1000:g}x{S['wing'][1] / 1000:g} м")
    S["assumed"] = S["more"] + out
    return S


def _round(S):
    return S["shape"] == "ger" or S["shape"] == "dome" and abs(S["L"] - S["B"]) < 1


def _slope(S):
    if S["a0"] == S["a1"]:
        return f"{S['a0']:.0f}° ({math.tan(math.radians(S['a0'])) * 100:.0f}%)"
    return f"{S['a0']:.0f}°-{S['a1']:.0f}°"


def limits(S):
    if S.get("no"):
        return S["no"]
    if S["shape"] == "flat":
        return "Энэ байшин хавтгай дээвэртэй, түүнд профиль төмөр биш ус тусгаарлах мембран тавина. Налуу болгох бол хэлбэрийг нь хэлээрэй, жишээ нь \"dorvon naluu deeveriin tomor zur\"."
    if S["cover"] in OTHERS:
        tail = " \"24x12x6 aguulahiin sendvich havtangiin zurag zur\" гэж бичээрэй." if S["cover"] == "sand" else " Төмрөөс сонгоорой: профиль төмөр, металл черепиц, фальц."
        return f"{OTHERS[S['cover']]}-ы хуудасны хуваалтыг энэ хэсэг зурдаггүй." + tail
    for v, name in ((S["L"], "урт"), (S["B"], "өргөн")):
        if not 2000 <= v <= 60000:
            return f"Барилгын {name} {v / 1000:g} м байна. 2-60 м байх ёстой."
    c, low = COVERS[S["cover"]], min(S["a0"], S["a1"])
    if low < c[8]:
        return f"{c[0]} {c[8]}°-аас бага налууд ус нэвтрүүлнэ ({low:.0f}° байна)." + (" Фальц 10° хүртэл болно." if low >= 10 else " Ийм налууд мембран эсвэл сэндвич хавтан тохирно.")
    if S["shape"] == "ger" and abs(S["L"] - S["B"]) > 1:
        return "Гэр хэлбэрийн дээвэр дугуй суурьтай. Голчийг нь хэлээрэй, жишээ нь \"8 m golchtoi ger helberiin deeveriin tomor zur\"."
    if S["shape"] == "ell":
        a, b, (w, p) = max(S["L"], S["B"]), min(S["L"], S["B"]), S["wing"]
        if w > b or w > a - b / 2 or not 2000 <= w or not 1000 <= p <= 40000:
            return f"Жигүүр {w / 1000:g}x{p / 1000:g} м энэ байшинд таарахгүй: өргөн нь 2 м-ээс их, үндсэн хэсгийн өргөнөөс ({b / 1000:g} м) хэтрэхгүй байна."
    if S["maxlen"] < 1000 and c[1] != "panel":
        return "Хуудасны урт 1 м-ээс их байх ёстой."
    return ""


# ---------- Геометр ----------
class Curve:
    """Налуугийн профиль: a0° (карниз) → a1° (дээд) нумаар, эсвэл шулуун. z(v) өндөр, s(v) налуугийн дагуух урт."""

    def __init__(self, a0, a1, run):
        self.a, self.b, self.run = math.radians(a0), math.radians(a1), run
        self.flat = abs(a0 - a1) < 1e-6
        if not self.flat:
            self.R = run / (math.sin(self.b) - math.sin(self.a))

    def ang(self, v):
        return self.a if self.flat else math.asin(max(-1.0, min(1.0, math.sin(self.a) + v / self.R)))

    def z(self, v):
        return v * math.tan(self.a) if self.flat else self.R * (math.cos(self.a) - math.cos(self.ang(v)))

    def s(self, v):
        return v / math.cos(self.a) if self.flat else self.R * (self.ang(v) - self.a)

    def v(self, s):
        return s * math.cos(self.a) if self.flat else self.R * (math.sin(self.a + s / self.R) - math.sin(self.a))


def _at(pts, u):
    if u <= pts[0][0]:
        return pts[0][1]
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if u <= b:
            return p + (q - p) * (u - a) / (b - a) if b - a > 1e-9 else q
    return pts[-1][1]


def _seg(pts, kinds):
    """Тэг урттай хэрчмийг хасна."""
    p, k = [pts[0]], []
    for q, e in zip(pts[1:], kinds):
        if q[0] - p[-1][0] > 1e-3:
            p.append(q), k.append(e)
    return p, k


def _facet(name, o, ev, z0, c, lo, hi, left=False, right=False):
    lo, hi = _seg(*lo), _seg(*hi)
    return {"name": name, "o": o, "ev": ev, "eu": (ev[1], -ev[0]), "z0": z0, "c": c, "lo": lo[0], "loe": lo[1], "hi": hi[0], "hie": hi[1], "left": left, "right": right}


def facets(S):
    """Дээврийн нүүрнүүд, ертөнцийн координатад. Нуруу урт талын дагуу."""
    o, a0, a1, shape = S["over"], S["a0"], S["a1"], S["shape"]
    A, D = max(S["L"], S["B"]) + 2 * o, min(S["L"], S["B"]) + 2 * o
    t = D / 2
    out = []

    def eave(c):
        return S["H"] - (c.z(o) if S["drop"] else 0.0)
    if _round(S):
        c = Curve(a0, a1, t)
        side, ring = 2 * t * math.tan(math.pi / NGON), RING if S["shape"] == "ger" else 0.0
        half = side / 2 * ring / t
        for k in range(NGON):
            f = 2 * math.pi * k / NGON - math.pi / 2
            n = (math.cos(f), math.sin(f))
            ev = (-n[0], -n[1])
            eu = (ev[1], -ev[0])
            hi = ([(0, 0), (side / 2 - half, t - ring), (side / 2 + half, t - ring), (side, 0)], ["hip", "ring", "hip"])
            out.append(_facet(f"Нүүр {k + 1}", (t + n[0] * t - eu[0] * side / 2, t + n[1] * t - eu[1] * side / 2), ev, eave(c), c, ([(0, 0), (side, 0)], ["eave"]), hi))
    elif shape == "shed":
        c = Curve(a0, a0, D)
        out = [_facet("Налуу", (0, 0), (0, 1), eave(c), c, ([(0, 0), (A, 0)], ["eave"]), ([(0, D), (A, D)], ["top"]), True, True)]
    elif shape in ("gable", "aframe"):
        c = Curve(a0, a0, t)
        for name, q, ev in (("Урд налуу", (0, 0), (0, 1)), ("Ар налуу", (A, D), (0, -1))):
            out.append(_facet(name, q, ev, eave(c), c, ([(0, 0), (A, 0)], ["eave"]), ([(0, t), (A, t)], ["ridge"]), True, True))
    elif shape == "mansard":
        r = S.get("brk") or min(max(D * 0.12, 700.0), 1300.0)
        c, d = Curve(a0, a0, r), Curve(a1, a1, t - r)
        z = eave(c)
        for name, q, q2, ev in (("Урд", (0, 0), (0, r), (0, 1)), ("Ар", (A, D), (A, D - r), (0, -1))):
            out.append(_facet(name + " доод налуу", q, ev, z, c, ([(0, 0), (A, 0)], ["eave"]), ([(0, r), (A, r)], ["break"]), True, True))
            out.append(_facet(name + " дээд налуу", q2, ev, z + c.z(r), d, ([(0, 0), (A, 0)], ["break"]), ([(0, t - r), (A, t - r)], ["ridge"]), True, True))
    elif shape == "half":
        c, e = Curve(a0, a0, t), t * 0.4
        vb, z = t - e, eave(c)
        for name, q, ev in (("Урд налуу", (0, 0), (0, 1)), ("Ар налуу", (A, D), (0, -1))):
            out.append(_facet(name, q, ev, z, c, ([(0, 0), (A, 0)], ["eave"]), ([(0, vb), (e, t), (A - e, t), (A, vb)], ["hip", "ridge", "hip"]), True, True))
        for name, q, ev in (("Баруун захын налуу", (A, t - e), (-1, 0)), ("Зүүн захын налуу", (0, t + e), (1, 0))):
            out.append(_facet(name, q, ev, z + c.z(vb), Curve(a0, a0, e), ([(0, 0), (2 * e, 0)], ["eave"]), ([(0, 0), (e, e), (2 * e, 0)], ["hip", "hip"])))
    elif shape == "ell":
        w, P, c = S["wing"][0] + 2 * o, S["wing"][1], Curve(a0, a0, t)
        z, q = eave(c), w / 2
        out = [_facet("Зүүн налуу", (0, D), (1, 0), z, c, ([(0, 0), (D + P, 0)], ["eave"]), ([(0, 0), (t, t), (D - q, q), (D + P, q)], ["hip", "hip", "ridge"]), False, True),
               _facet("Ар налуу", (A, D), (0, -1), z, c, ([(0, 0), (A, 0)], ["eave"]), ([(0, t), (A - t, t), (A, 0)], ["ridge", "hip"]), True, False),
               _facet("Урд налуу", (q, 0), (0, 1), z, c, ([(0, q), (q, 0), (A - q, 0)], ["valley", "eave"]), ([(0, q), (t - q, t), (A - q, t)], ["hip", "ridge"]), False, True),
               _facet("Жигүүрийн баруун налуу", (w, -P), (-1, 0), z, c, ([(0, 0), (P, 0), (P + q, q)], ["eave", "valley"]), ([(0, q), (P + q, q)], ["ridge"]), True, False)]
    else:                                                   # дөрвөн налуу: шулуун, үндэсний, бөмбөгөр
        c = Curve(a0, a1, t)
        long = ([(0, 0), (t, t), (A - t, t), (A, 0)], ["hip", "ridge", "hip"])
        end = ([(0, 0), (t, t), (D, 0)], ["hip", "hip"])
        for name, q, ev, n, hi in (("Урд налуу", (0, 0), (0, 1), A, long), ("Баруун налуу", (A, 0), (-1, 0), D, end), ("Ар налуу", (A, D), (0, -1), A, long), ("Зүүн налуу", (0, D), (1, 0), D, end)):
            out.append(_facet(name, q, ev, eave(c), c, ([(0, 0), (n, 0)], ["eave"]), hi))
    turn = S["L"] < S["B"]
    for f in out:
        (x, y), (p, q) = f["o"], f["ev"]
        f["o"] = (D - y - o, x - o) if turn else (x - o, y - o)
        f["ev"] = (-q, p) if turn else (p, q)
        f["eu"] = (f["ev"][1], -f["ev"][0])
        if turn:
            for a, b in (("Урд", "Баруун#"), ("Ар ", "Зүүн# "), ("Баруун ", "Ар# "), ("Зүүн ", "Урд# ")):
                f["name"] = f["name"].replace(a, b, 1) if f["name"].startswith(a) and "#" not in f["name"] else f["name"]
            f["name"] = f["name"].replace("#", "")
    return out


def world(f, u, v):
    return f["o"][0] + f["eu"][0] * u + f["ev"][0] * v, f["o"][1] + f["eu"][1] * u + f["ev"][1] * v, f["z0"] + f["c"].z(v)


def _slabs(f):
    us = sorted({p[0] for p in f["lo"] + f["hi"]})
    return [(a, b, _at(f["lo"], a), _at(f["lo"], b), _at(f["hi"], a), _at(f["hi"], b)) for a, b in zip(us, us[1:]) if b - a > 1e-3]


def height(fs, x, y):
    """Дээврийн өндөр цэг дээр, гадна бол None."""
    best = None
    for f in fs:
        dx, dy = x - f["o"][0], y - f["o"][1]
        u, v = dx * f["eu"][0] + dy * f["eu"][1], dx * f["ev"][0] + dy * f["ev"][1]
        if f["lo"][0][0] - 0.5 <= u <= f["lo"][-1][0] + 0.5 and _at(f["lo"], u) - 0.5 <= v <= _at(f["hi"], u) + 0.5:
            z = f["z0"] + f["c"].z(v)
            best = z if best is None else max(best, z)
    return best


def edges(fs):
    """{төрөл: нийт урт мм} жинхэнэ налуугийн уртаар. Хоёр нүүрний дундын ирмэгийг нэг удаа."""
    out = {}

    def add(kind, f, p, q, share):
        n = 1 if f["c"].flat else 16
        pts = [world(f, p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1)]
        d = sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) * share
        if d > 1:
            out[kind] = out.get(kind, 0.0) + d
    for f in fs:
        for pts, ks in ((f["lo"], f["loe"]), (f["hi"], f["hie"])):
            for p, q, k in zip(pts, pts[1:], ks):
                add(k, f, p, q, 0.5 if k in ("ridge", "hip", "valley", "break") else 1.0)
        for on, i in ((f["left"], 0), (f["right"], -1)):
            if on:
                add("verge", f, f["lo"][i], f["hi"][i], 1.0)
    return out


def footprint(S):
    """Дээврийн планы талбай, нүүрнүүдээс үл хамааран: шалгалтад."""
    o = S["over"]
    a, d = S["L"] + 2 * o, S["B"] + 2 * o
    if _round(S):
        ring = RING if S["shape"] == "ger" else 0.0
        return NGON * math.tan(math.pi / NGON) * ((d / 2) ** 2 - ring ** 2)
    return a * d + ((S["wing"][0] + 2 * o) * S["wing"][1] if S["shape"] == "ell" else 0.0)


# ---------- Хуудас ----------
def _strip(f, a, b):
    """u a..b зурвасын доод, дээд ирмэг (u, s)-ээр; муруйг олон хэсэгт."""
    us = sorted({a, b} | {p[0] for p in f["lo"] + f["hi"] if a < p[0] < b})
    if not f["c"].flat:
        us = sorted(set(us) | {p + (q - p) * k / 6 for p, q in zip(us, us[1:]) for k in range(1, 6)})
    return [(u, f["c"].s(_at(f["lo"], u))) for u in us], [(u, f["c"].s(_at(f["hi"], u))) for u in us]


def _band(lo, hi, s0, s1):
    """Зурвасын s0..s1 хоорондох олон өнцөгт."""
    us = {p[0] for p in lo}
    for line in (lo, hi):
        for (a, p), (b, q) in zip(line, line[1:]):
            for s in (s0, s1):
                if (p - s) * (q - s) < 0:
                    us.add(a + (b - a) * (s - p) / (q - p))
    us = [u for u in sorted(us)]
    down, up = [(u, max(s0, min(s1, _at(lo, u)))) for u in us], [(u, max(s0, min(s1, _at(hi, u)))) for u in us]
    keep = [i for i in range(len(us)) if up[i][1] - down[i][1] > 0.5 or i and up[i - 1][1] - down[i - 1][1] > 0.5 or i + 1 < len(us) and up[i + 1][1] - down[i + 1][1] > 0.5]
    if len(keep) < 2:
        return []
    pts = [down[i] for i in keep] + [up[i] for i in reversed(keep)]
    out = []
    for p in pts:                                       # давхардсан, нэг шулуун дээрх цэгийг хасна
        if not out or math.dist(p, out[-1]) > 0.5:
            out.append(p)
    if math.dist(out[0], out[-1]) < 0.5:
        out.pop()
    n = len(out)
    return [out[i] for i in range(n) if n < 4 or abs((out[i][0] - out[i - 1][0]) * (out[(i + 1) % n][1] - out[i][1]) - (out[i][1] - out[i - 1][1]) * (out[(i + 1) % n][0] - out[i][0])) > 1.0]


def tiers(S, f):
    """Уртын залгаасын түвшин s: [0, .., дээд]."""
    _, kind, _, _, _, _, step, _, _, lap, out, _, _ = COVERS[S["cover"]]
    top = f["c"].s(max(v for _, v in f["hi"]))
    if kind == "panel":
        n = max(1, math.ceil(top / step - 0.05))
        return [step * k for k in range(n)] + [top]
    if top + out <= S["maxlen"]:
        return [0.0, top]
    n = math.ceil((top + out - lap) / (S["maxlen"] - lap))
    d = top / n
    if step:                                            # черепицийн залгаас үеийн алхамд таарна
        d = max(step, math.floor((S["maxlen"] - lap - out) / step) * step if math.ceil(d / step) * step + lap + out > S["maxlen"] else math.ceil(d / step) * step)
    got = [0.0]
    while got[-1] + d < top - 1:
        got.append(got[-1] + d)
    return got + [top]


def sheets_of(S, f):
    """Нэг нүүрний хуудаснууд: {a, b, pts (u, s), len, from, cut}."""
    _, kind, full, cw, _, _, step, longest, _, lap, out, _, _ = COVERS[S["cover"]]
    u0, u1 = f["lo"][0][0], f["lo"][-1][0]
    n = max(1, math.ceil((u1 - u0 - 20) / cw))
    start = u0 if f["left"] else u1 - n * cw if f["right"] else (u0 + u1 - n * cw) / 2
    lines, got = tiers(S, f), []
    ridge = [f["c"].s(p[1]) for p, q, k in zip(f["hi"], f["hi"][1:], f["hie"]) if k in ("ridge", "top", "ring", "break")]
    if kind == "panel":                                    # эгнээ бүр хагас хавтангаар зөрнө
        for j, (s0, s1) in enumerate(zip(lines, lines[1:])):
            u = u0 - (cw / 2 if j % 2 else 0)
            while u < u1 - 1:
                a, b = max(u0, u), min(u1, u + cw)
                u += cw
                if b - a < 1:
                    continue
                pts = _band(*_strip(f, a, b), s0, s1)
                if len(pts) < 3 or abs(M._area(pts)) < 2000:
                    continue
                low, high = min(p[1] for p in pts), max(p[1] for p in pts)
                box = b - a > cw - 1 and abs(M._area(pts)) > cw * step - 2000
                got.append({"a": a, "b": b, "pts": pts, "len": float(longest), "from": low, "low": low, "high": high, "cut": not box, "area": abs(M._area(pts)) / 1e6, "tier": j})
        return got
    for i in range(n):
        a, b = max(u0, start + i * cw), min(u1, start + (i + 1) * cw)
        if i == n - 1 and u1 - b < 21:
            b = u1
        if b - a < 1:
            continue
        lo, hi = _strip(f, a, b)
        for j, (s0, s1) in enumerate(zip(lines, lines[1:])):
            pts = _band(lo, hi, s0, s1)
            if len(pts) < 3 or abs(M._area(pts)) < 2000:
                continue
            low, high = min(p[1] for p in pts), max(p[1] for p in pts)
            frm = math.floor(low / step + 1e-6) * step if step and low > 1 else low
            frm -= out if low < 1 else lap if low < s0 + 1 and j else 0
            end = high - (RIDGE_GAP if j == len(lines) - 2 and any(abs(high - r) < 1 for r in ridge) else 0)
            size = max(MIN_LEN, math.ceil((end - frm) / 10 - 1e-6) * 10)
            box = b - a > cw - 25 and abs(abs(M._area(pts)) - (b - a) * (high - low)) < 2000
            got.append({"a": a, "b": b, "pts": pts, "len": min(size, longest) if size - longest < 10 else size, "from": frm, "low": low, "high": high, "cut": not box, "area": abs(M._area(pts)) / 1e6, "tier": j})
    return got


def layout(S):
    """Ижил нүүрнүүдийг бүлэглэж, хуудас бүрт марк өгнө: (нүүрнүүд, бүлгүүд, түүвэр)."""
    fs, groups = facets(S), []
    for f in fs:
        key = (tuple((round(u), round(v)) for u, v in f["lo"]), tuple((round(u), round(v)) for u, v in f["hi"]), f["left"], f["right"], round(math.degrees(f["c"].a), 2))
        g = next((g for g in groups if g["key"] == key), None)
        if g:
            g["names"].append(f["name"])
        else:
            groups.append({"key": key, "f": f, "names": [f["name"]], "sheets": sheets_of(S, f)})
    rows = {}
    for g in groups:
        for p in g["sheets"]:
            shape = tuple((round((u - p["a"]) / 10), round((s - p["from"]) / 10)) for u, s in p["pts"]) if p["cut"] and COVERS[S["cover"]][1] != "panel" else ()
            k = (p["cut"], -p["len"], shape)
            r = rows.setdefault(k, {"len": p["len"], "cut": p["cut"], "n": 0, "area": 0.0, "p": p, "all": []})
            r["n"] += len(g["names"])
            r["area"] += p["area"] * len(g["names"])
            r["all"].append(p)
    out = []
    for i, k in enumerate(sorted(rows)):
        r = rows[k]
        r["mark"] = f"Х{i + 1}"
        for p in r.pop("all"):
            p["mark"] = r["mark"]
        out.append(r)
    return fs, groups, out


def _kg(S):
    """Нэг уртааш метрийн жин: ган зузаан x ороомгийн өргөн."""
    c = COVERS[S["cover"]]
    if c[1] == "panel":
        return 3.10 / 0.415
    return c[11] * c[12] / 1000 * 7.85


def totals(S, rows):
    full = COVERS[S["cover"]][2] / 1000
    run = sum(r["n"] * r["len"] for r in rows) / 1000
    net = sum(r["area"] for r in rows)
    return {"n": sum(r["n"] for r in rows), "run": run, "net": net, "gross": run * full, "waste": 1 - net / (run * COVERS[S["cover"]][3] / 1000), "kg": run * _kg(S)}


def battens(S):
    """(алхам мм, тайлбар) хамгийн бага налуугаар."""
    kind, deg = COVERS[S["cover"]][1], min(S["a0"], S["a1"])
    if kind == "panel":
        return 367.0, "алхам 367 мм, ваарын ажлын өндөртэй тэнцүү"
    if kind == "tile":
        return 350.0, "алхам 350 мм, үеийн алхамтай тэнцүү"
    if kind == "seam":
        gap = 0 if deg < 16 else 50 if deg < 20 else 100 if deg < 35 else 150
        return 100.0 + gap, "цул банз" if not gap else f"100 мм банз, {gap} мм завсартай"
    if S["cover"] in ("c21", "mp20"):
        d = 300 if deg < 18 else 450 if deg <= 35 else 600
        return float(d), f"алхам {d} мм"
    return 600.0, "алхам 600 мм (бүдүүвч, инженер тогтооно)"


def extras(S, fs, rows):
    """Тууз, модон хийц, бэхэлгээ: (нэр, нэгж, цэвэр, захиалах). Туузны урт 2 м, давхцлыг хассан."""
    e, net, (step, _), kind = {k: v / 1000 for k, v in edges(fs).items()}, sum(r["area"] for r in rows), battens(S), COVERS[S["cover"]][1]
    out = []

    def trim(name, keys, use):
        n = sum(e.get(k, 0) for k in keys)
        if n:
            out.append((name, "м", n, math.ceil(n)))
            if kind != "panel":
                out.append(("  2 м-ийн туузны тоо", "ш", n / use, math.ceil(n / use)))
    trim("Нурууны тууз", ("ridge",), 1.9), trim("Ирмэгийн нурууны тууз", ("hip",), 1.9), trim("Дээд ирмэгийн тууз", ("top",), 1.9), trim("Тоононы хүрээний тууз", ("ring",), 1.9)
    trim("Хотгорын доод тууз 300x300", ("valley",), 1.75), trim("Хотгорын дээд тууз", ("valley",), 1.9), trim("Налуугийн хугарлын тууз", ("break",), 1.9)
    trim("Карнизын тууз (дуслаа)", ("eave",), 1.95), trim("Хажуугийн төгсгөлийн тууз", ("verge",), 1.95)
    out.append(("Ус зайлуулах ховил", "м", e.get("eave", 0), math.ceil(e.get("eave", 0) / 3) * 3))
    if S["a0"] >= 12 and S["shape"] != "aframe":
        out.append(("Цас тогтоогч, 3 м", "ш", e.get("eave", 0) / 3, math.ceil(e.get("eave", 0) / 3)))
    out.append(("Ус тусгаарлах мембран", "м²", net, math.ceil(net * 1.15)))
    out.append(("Банз 100x25-32", "м", net / (step / 1000), math.ceil(net / (step / 1000) * 1.1)))
    out.append(("Эсрэг рейк 50x50, 600 алхамтай", "м", net / 0.6, math.ceil(net / 0.6 * 1.1)))
    if kind == "seam":
        n = sum(r["n"] * (r["len"] / 450 + 1) for r in rows)
        out.append(("Фальцын шураг, 450 мм тутам", "ш", n, math.ceil(n * 1.1 / 50) * 50))
    else:
        out.append(("Дээврийн шураг EPDM, 8 ш/м² (бүдүүвч)", "ш", net * 8, math.ceil(net * 8 * 1.1 / 50) * 50))
    n = sum(v / 0.4 for k, v in e.items())
    out.append(("Туузны шураг", "ш", n, math.ceil(n * 1.1 / 50) * 50))
    return out


# ---------- 3D ----------
def _base(S):
    c = S.get("color")
    if c in F.COLORS:
        v = F.COLORS[c][1]
        v = v if isinstance(v, (tuple, list)) else tuple(int(str(v).lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        return tuple(max(40, int(x)) for x in v)
    return BASE[COVERS[S["cover"]][1]]


def palette(S, base=None):
    b, out = base or _base(S), dict(COLORS)
    for k in range(TONES):
        out[f"M-3D-ROOF-{k}"] = I._tone(b, 0.5 + 0.62 * k / (TONES - 1))
    out["M-3D-SEAM"] = tuple(int(v * 0.5) for v in b)
    for m, c in (("TIMB", (206, 160, 104)), ("WOOL", (222, 196, 112)), ("MEMB", (120, 176, 206)), ("VAPR", (176, 206, 150)), ("BODY", (232, 226, 214)), ("TRIM", (92, 74, 60)), ("GLAS", (150, 190, 214)), ("GOLD", (214, 170, 60))):
        for f, k in (("F", 0.94), ("S", 0.78), ("T", 1.1)):
            out[f"M-3D-{m}-{f}"] = I._tone(c, k)
    return out


class View(I.Scene):
    """x баруун, y ар тийш (планых шиг), z дээш. Баруун урд дээрээс харна."""

    def __init__(self, turn=38.0, tilt=24.0):
        super().__init__(-turn, tilt)
        a, b = math.radians(turn), math.radians(tilt)
        self.eye = (math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))
        self.sun = (0.30, -0.62, 0.72)

    def put(self, mat, side, pts, edge=True):
        self.face(mat, side, [(x, -y, z) for x, y, z in pts], edge)

    def mark(self, a, b, layer=I.EDGE):
        self.stroke((a[0], -a[1], a[2]), (b[0], -b[1], b[2]), layer)

    def near(self, p):
        return sum(a * b for a, b in zip(p, self.eye))

    def tone(self, n):
        d = sum(a * b for a, b in zip(n, self.sun)) / math.sqrt(sum(v * v for v in n)) / math.sqrt(sum(v * v for v in self.sun))
        return str(max(0, min(TONES - 1, round(max(0.0, d) * (TONES - 1)))))


def _spans(f, v):
    """v түвшний хэвтээ шугам нүүрэнд орох u завсрууд."""
    out = []
    for a, b, l0, l1, h0, h1 in _slabs(f):
        t0, t1 = 0.0, 1.0
        for p, q in ((v - l0, v - l1), (h0 - v, h1 - v)):
            if p < 0 and q < 0:
                t0, t1 = 1.0, 0.0
            elif p < 0:
                t0 = max(t0, p / (p - q))
            elif q < 0:
                t1 = min(t1, p / (p - q))
        if t1 > t0:
            p, q = a + (b - a) * t0, a + (b - a) * t1
            if out and p - out[-1][1] < 1:
                out[-1] = (out[-1][0], q)
            else:
                out.append((p, q))
    return out


def scene(S, fs=None, seams=True, coarse=1):
    """Байшин, дээврийн 3D харагдац. coarse: хуудасны заагийг хэд тутамд зурах."""
    fs = fs or facets(S)
    s, L, B, H, c = View(), S["L"], S["B"], S["H"], COVERS[S["cover"]]

    def wall(pts, n, mat="body", edge=True):
        if n[0] * s.eye[0] + n[1] * s.eye[1] > 1e-6:
            s.put(mat, "f" if n[1] < -0.7 else "s", pts, edge)

    def side(p, q):
        """Хана p→q (гаднаас харахад зүүнээс баруун), дээд ирмэг нь дээвэр хүртэл."""
        d = math.dist(p, q)
        n = ((q[1] - p[1]) / d, -(q[0] - p[0]) / d)
        top = []
        for k in range(49):
            x, y = p[0] + (q[0] - p[0]) * k / 48, p[1] + (q[1] - p[1]) * k / 48
            z = height(fs, x + (0.01 if x < 1 else -0.01) * abs(n[0]), y)
            top.append((x, y, H if z is None else z))
        keep = [top[0]]
        for i in range(1, 48):
            if abs(top[i - 1][2] - 2 * top[i][2] + top[i + 1][2]) > 0.5:
                keep.append(top[i])
        wall([(p[0], p[1], 0), (q[0], q[1], 0)] + (keep + [top[-1]])[::-1], n)
        if H < 2300 and not (max(t[2] for t in top) > 3500):
            return
        ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
        w, k = 1100.0, max(1, int(d // 3200))
        for i in range(k):
            u, z0, z1 = d * (i + 0.5) / k - w / 2, 900.0, 2150.0
            if H < 2300:
                z0, z1 = 700.0, 2100.0
            if n[1] < -0.7 and i == k // 2:
                z0 = 0.0
            a, b = u, u + w
            m = [(p[0] + ux * t + n[0] * 5, p[1] + uy * t + n[1] * 5) for t in (a, b)]
            wall([(*m[0], z0), (*m[1], z0), (*m[1], z1), (*m[0], z1)], n, "glas" if z0 else "trim")
    if _round(S):
        r = min(L, B) / 2 / math.cos(math.pi / NGON)
        pts = [(L / 2 + r * math.cos(2 * math.pi * (k + 0.5) / NGON - math.pi / 2), B / 2 + r * math.sin(2 * math.pi * (k + 0.5) / NGON - math.pi / 2)) for k in range(-1, NGON - 1)]
        for k, (p, q) in enumerate(zip(pts, pts[1:] + pts[:1])):
            n = ((p[0] + q[0]) / 2 - L / 2, (p[1] + q[1]) / 2 - B / 2)
            d = math.hypot(*n)
            wall([(*p, 0), (*q, 0), (*q, H), (*p, H)], (n[0] / d, n[1] / d))
            if k % 2 == 0:
                m = [(p[0] + (q[0] - p[0]) * t + n[0] / d * 5, p[1] + (q[1] - p[1]) * t + n[1] / d * 5) for t in (0.25, 0.75)]
                z0 = 0.0 if k == 0 else 900.0
                wall([(*m[0], z0), (*m[1], z0), (*m[1], 2000), (*m[0], 2000)], (n[0] / d, n[1] / d), "trim" if k == 0 else "glas")
    elif S["shape"] == "ell":
        (w, p), turn, D = S["wing"], L < B, min(L, B)
        A = max(L, B)
        T = (lambda x, y: (D - y, x)) if turn else (lambda x, y: (x, y))
        ring = [T(*q) for q in ((0, -p), (w, -p), (w, 0), (A, 0), (A, D), (0, D))]
        for a, b in sorted(zip(ring, ring[1:] + ring[:1]), key=lambda e: s.near(((e[0][0] + e[1][0]) / 2, (e[0][1] + e[1][1]) / 2, 0))):
            side(a, b)
    else:
        ring = [(0, 0), (L, 0), (L, B), (0, B)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            side(a, b)

    def mid(f):
        vs = [world(f, u, v) for u, v in f["lo"] + f["hi"]]
        return s.near([sum(p[i] for p in vs) / len(vs) for i in range(3)])
    for f in sorted(fs, key=mid):
        cv, top = f["c"], max(v for _, v in f["hi"])
        n = 1 if cv.flat else 14
        cuts = [cv.v(cv.s(top) * k / n) for k in range(n + 1)]
        for v0, v1 in zip(cuts, cuts[1:]):
            dz = (cv.z(v1) - cv.z(v0)) / (v1 - v0)
            nrm = (-f["ev"][0] * dz, -f["ev"][1] * dz, 1.0)
            if s.near(nrm) <= 1e-3:
                continue
            for a, b, l0, l1, h0, h1 in _slabs(f):
                poly = [(a, l0), (b, l1), (b, h1), (a, h0)]
                poly = M._clip_half(M._clip_half(poly, lambda p, v0=v0: p[1] - v0), lambda p, v1=v1: v1 - p[1])
                poly = [p for i, p in enumerate(poly) if math.dist(p, poly[i - 1]) > 0.5]
                if len(poly) > 2 and abs(M._area(poly)) > 100:
                    s.put("roof", s.tone(nrm), [world(f, *p) for p in poly], False)
        seen = [s.near((-f["ev"][0] * math.tan(cv.ang(v)), -f["ev"][1] * math.tan(cv.ang(v)), 1.0)) > 0 for v in (0.01, top)]
        k = 1 if cv.flat else 10

        def path(p, q, layer):
            for i in range(k):
                a, b = ((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for t in (i / k, (i + 1) / k))
                dz = math.tan(cv.ang((a[1] + b[1]) / 2))
                if layer == I.EDGE or s.near((-f["ev"][0] * dz, -f["ev"][1] * dz, 1.0)) > 0:
                    s.mark(world(f, *a), world(f, *b), layer)
        if any(seen):
            if seams and c[1] == "panel" and coarse == 1 or seams and c[1] != "panel":
                u0, u1, cw = f["lo"][0][0], f["lo"][-1][0], (420 if c[1] == "panel" else c[3] if c[1] != "prof" else c[5] * max(1, round(200 / c[5]))) * coarse
                m = int((u1 - u0) / cw) + 1
                st = u0 if f["left"] or f["right"] else (u0 + u1) / 2 - (m // 2 + 1) * cw
                for i in range(m + 3):
                    u = st + i * cw
                    if u0 + 5 < u < u1 - 5 and _at(f["hi"], u) - _at(f["lo"], u) > 5:
                        path((u, _at(f["lo"], u)), (u, _at(f["hi"], u)), "M-3D-SEAM")
            if seams and c[6]:
                    for i in range(1, int(cv.s(top) / (c[6] * coarse)) + 1):
                        v = cv.v(i * c[6] * coarse)
                        for a, b in _spans(f, v):
                            path((a, v), (b, v), "M-3D-SEAM")
            for line in (f["lo"], f["hi"]):
                for p, q in zip(line, line[1:]):
                    path(p, q, I.EDGE)
        # Ирмэгийн тууз, карниз
        for on, i, w in ((f["left"], 0, -1), (f["right"], -1, 1)):
            if on and (f["eu"][0] * w * s.eye[0] + f["eu"][1] * w * s.eye[1]) > 1e-6:
                a, b = world(f, *f["lo"][i]), world(f, *f["hi"][i])
                s.put("trim", "s", [(a[0], a[1], a[2] - 170), (b[0], b[1], b[2] - 170), b, a])
        for line, ks, w in ((f["lo"], f["loe"], -1), (f["hi"], f["hie"], 1)):
            for p, q, kind in zip(line, line[1:], ks):
                if kind in ("eave", "top") and (f["ev"][0] * w * s.eye[0] + f["ev"][1] * w * s.eye[1]) > 1e-6:
                    a, b = world(f, *p), world(f, *q)
                    s.put("trim", "f", [(a[0], a[1], a[2] - 150), (b[0], b[1], b[2] - 150), b, a])
    if S["shape"] == "ger":
        f = fs[0]
        z = f["z0"] + f["c"].z(f["hi"][1][1])
        r = RING / math.cos(math.pi / NGON)
        s.put("glas", "t", [(L / 2 + r * math.cos(2 * math.pi * (k + 0.5) / NGON - math.pi / 2), B / 2 + r * math.sin(2 * math.pi * (k + 0.5) / NGON - math.pi / 2), z) for k in range(NGON)])
        for k in range(4):
            a = math.pi * k / 4
            s.mark((L / 2 - RING * math.cos(a), B / 2 - RING * math.sin(a), z), (L / 2 + RING * math.cos(a), B / 2 + RING * math.sin(a), z))
    if S["shape"] in ("trad", "dome"):                     # оройн чимэг (ганжир)
        z = max(world(f, *p)[2] for f in fs for p in f["hi"])
        big = S["shape"] == "trad"
        for w, h0, h1 in ((130, -40, 260), (210, 260, 520), (90, 520, 800), (30, 800, 1150)) if big else ((110, -40, 220), (40, 220, 520)):
            x, y, z0, z1 = L / 2, B / 2, z + h0, z + h1
            s.put("gold", "f", [(x - w, y - w, z0), (x + w, y - w, z0), (x + w, y - w, z1), (x - w, y - w, z1)])
            s.put("gold", "s", [(x + w, y - w, z0), (x + w, y + w, z0), (x + w, y + w, z1), (x + w, y - w, z1)])
            s.put("gold", "t", [(x - w, y - w, z1), (x + w, y - w, z1), (x + w, y + w, z1), (x - w, y + w, z1)])
    return s


# ---------- Бүтцийн давхаргын задаргаа ----------
def layers_of(S):
    """[(дугаар, нэр, зузаан мм)] доороос дээш."""
    c, ins = COVERS[S["cover"]], S["ins"]
    deep = max(150.0, ins)
    out = [(1, "Дотор доторлогоо, модон тор 25 + гипсэн хавтан 12.5", 37.5)] if ins else []
    out += [(2, "Уур тусгаарлагч хальс", 0.2)] if ins else []
    out += [(3, f"Дам нуруу 50x{deep:.0f}, 600 алхамтай (бүдүүвч)", deep)]
    out += [(4, f"Эрдэс хөвөн дулаалга {ins:.0f} мм, дам нурууны завсарт", 0.0)] if ins else []
    return out + [(5, "Ус тусгаарлах, уур нэвтрүүлэх мембран", 0.5), (6, "Эсрэг рейк 50x50, агаарын зай", 50.0), (7, "Банз 100x25, " + battens(S)[1], 25.0), (8, c[0], float(c[4]))]


def build_scene(S, apart=0.0):
    """Налуу дээврийн зүсэм: apart 0 бол шатлан нээсэн, их бол давхаргуудыг салгасан задаргаа. (Scene, {дугаар: цэг})."""
    s, pts, got = View(36.0, 26.0), {}, layers_of(S)
    a = math.radians(24)
    cs, sn, cover = math.cos(a), math.sin(a), S["cover"]
    W, T = (2900.0, 2100.0) if not apart else (2500.0, 1500.0)
    lift = 0.0

    def at(x, t, n):
        return x, t * cs - n * sn, t * sn + n * cs + lift

    def box(mat, x0, x1, t0, t1, n0, n1):
        s.put(mat, "s", [at(x1, t0, n0), at(x1, t1, n0), at(x1, t1, n1), at(x1, t0, n1)])
        s.put(mat, "f", [at(x0, t0, n0), at(x1, t0, n0), at(x1, t0, n1), at(x0, t0, n1)])
        s.put(mat, "t", [at(x0, t0, n1), at(x1, t0, n1), at(x1, t1, n1), at(x0, t1, n1)])
    have = {k for k, _, _ in got}
    deep = next(t for k, _, t in got if k == 3)
    ends = {1: 1.0, 2: 0.93, 3: 0.87, 4: 0.70, 5: 0.60, 6: 0.50, 7: 0.42, 8: 0.31} if not apart else {k: 1.0 for k in range(1, 9)}

    def up(k):
        nonlocal lift
        lift = apart * (k - (0 if 1 in have else 3)) * 1.0
    if 1 in have:
        up(0)
        box("body", 0, W, 0, T, -deep - 40, -deep - 4)
        pts[1] = at(W, T * 0.3, -deep - 20)
        up(1)
        box("vapr", 0, W * ends[2], 0, T, -deep - 4, -deep)
        pts[2] = at(W * (ends[2] - 0.03), T * 0.62, -deep)
    up(2)
    wide = W * ends[4]
    xs = [x for x in (0.0, 600.0, 1200.0, 1800.0, 2400.0) if x + 50 <= W * ends[3] + 60]
    for i, x in enumerate(xs):
        box("timb", x, x + 50, 0, T, -deep, 0)
        if 4 in have and not apart and x + 50 < wide:
            box("wool", x + 50, min(x + 600, wide), 0, T, -deep, 0)
    pts[3] = at(xs[-1] + 25, T * 0.35, 0)
    if 4 in have:
        if apart:
            up(2.62)
            for x in xs[:-1]:
                box("wool", x + 50, x + 600, 0, T, -deep * 0.5, deep * 0.5)
            pts[4] = at(330, 0, 0)                          # урд тал нь: дээд талыг нь дээрх давхарга халхалдаг
        else:
            pts[4] = at(min(wide - 60, xs[-1] - 90), T * 0.5, 0)
    up(3.55)
    box("memb", 0, W * ends[5], 0, T, 0, 4)
    pts[5] = at(W * (ends[5] - 0.03), T * 0.55, 4)
    up(4.2)
    for x in (0.0, 600.0, 1200.0, 1800.0, 2400.0):
        if x + 50 <= W * ends[6] + 60:
            box("timb", x, x + 50, 0, T, 4, 54)
            pts[6] = at(x + 25, T * 0.72, 54)
    up(4.85)
    t = 0.0
    rows = []
    while t + 100 <= T:
        rows.append(t)
        t += battens(S)[0]
    for t in reversed(rows):
        box("timb", 0, W * ends[7], t, t + 100, 54, 79)
    pts[7] = at(W * (ends[7] - 0.03), rows[len(rows) // 2] + 50, 79)
    up(5.6)
    cw = COVERS[cover][5] if COVERS[cover][1] != "seam" else 482.0
    w = max(1, round(W * ends[8] / cw)) * cw
    if w > W * 1.02:
        w = W
    swatch(cover, s, lambda x, t, n: at(x, t - 40, n + 80), w, T + 40, a)
    pts[8] = at(w * 0.7, T * 0.5, 80 + COVERS[cover][4])
    return s, pts, got


def build_sheet(S, sc, x0):
    """Дээврийн бүтэц: шатлан нээсэн 3D, салгасан задаргаа, давхаргын хүснэгт."""
    B = PR.Builder(sc)
    s, pts, got = build_scene(S)
    bb = I._bb([p for f in s.faces for p in f[0]])
    D = _Det(B, S, x0 - bb[0], -bb[1])
    s.draw(B, D.ox, D.oy)

    def calls(D, s, pts, bb):
        P = View(36.0, 26.0)
        I._calls(D, P, {n: (p[0], -p[1], p[2]) for n, p in pts.items()}, bb, B.h(11))
    calls(D, s, pts, bb)
    s2, pts2, _ = build_scene(S, 330.0)
    b2 = I._bb([p for f in s2.faces for p in f[0]])
    E = _Det(B, S, x0 + bb[2] - bb[0] + B.h(52) - b2[0], -b2[1])
    s2.draw(B, E.ox, E.oy)
    calls(E, s2, pts2, b2)
    F._title(B, "Дээврийн бүтэц, шатлан нээсэн", D.ox + (bb[0] + bb[2]) / 2, -B.h(11), 3.5)
    F._title(B, "Давхаргын задаргаа", E.ox + (b2[0] + b2[2]) / 2, -B.h(11), 3.5)
    thick = sum(t for _, _, t in got)
    y = -B.h(27)
    bottom = PR._table(B, x0 - B.h(8), y, "Давхарга, доороос дээш", [("№", 9), ("Материал", 112), ("Зузаан, мм", 22)], [(str(k), n, f"{t:g}" if t else "дам нуруунд") for k, n, t in got] + [("", "Нийт", f"≈{thick:.0f}")], row_mm=5.4)
    for i, t in enumerate(["Дулаалгын зузаан, дам нурууны огтлол, алхмыг дулаан техникийн", "болон даацын тооцоогоор инженер батална.", "Агаар карнизаар орж, нурууны салхивчаар гарна."]):
        B.text("A-ANNO-TABL", t, (x0 - B.h(8), bottom - B.h(5 + 4.6 * i)), 2.5, align="l")
    return B


# ---------- Зургийн хуудас ----------
def _arrow(B, a, b):
    d = math.dist(a, b) or 1.0
    ux, uy, h = (b[0] - a[0]) / d, (b[1] - a[1]) / d, B.h(2.4)
    B.line("A-ANNO-SYMB", a, b)
    for w in (-1, 1):
        B.line("A-ANNO-SYMB", b, (b[0] - ux * h + uy * h * 0.35 * w, b[1] - uy * h - ux * h * 0.35 * w))


def view_sheet(S, fs, rows, sc, x0):
    B, s = PR.Builder(sc), scene(S, fs)
    bb = I._bb([p for f in s.faces for p in f[0]])
    s.draw(B, x0 - bb[0], -bb[1])
    w, h, t, e, c = bb[2] - bb[0], bb[3] - bb[1], totals(S, rows), edges(fs), COVERS[S["cover"]]
    F._title(B, f"{title_of(S)}: ерөнхий харагдац", x0 + w / 2, -B.h(12), 4.0)
    got = [("Хэлбэр", name_of(S)), ("Налуу", _slope(S)), ("Хучилт", c[0]), ("Хуудас, нийт / ажлын өргөн", f"{c[2]} / {c[3]} мм"), *([] if c[1] == "panel" else [("Долгионы өндөр", f"{c[4]} мм")])]
    got += [("Үеийн алхам", f"{c[6]} мм")] if c[6] else []
    got += [("Дээврийн гадаргуу", f"{t['net']:.1f} м²"), ("Хуудасны тоо", f"{t['n']} ш"), ("Нурууны түвшин", F._fmt(max(world(f, *p)[2] for f in fs for p in f["hi"])))]
    got += [(EDGES[k], f"{v / 1000:.1f} м") for k, v in e.items()]
    PR._table(B, x0 + w + B.h(12), B.h(max(h / sc, 100)) - B.h(6), "Дээврийн үзүүлэлт", [("Үзүүлэлт", 52), ("Утга", 58)], got, row_mm=6.2)
    return B


def plan_sheet(S, fs, sc, x0):
    """Дээврийн план: хуудасны зааг, нуруу, хотгор, ус урсах чиглэл, ханын тэнхлэг."""
    B, o = PR.Builder(sc), S["over"]
    c = COVERS[S["cover"]]

    def P(p):
        return x0 + p[0], p[1]
    pts = [world(f, *p) for f in fs for p in f["lo"] + f["hi"]]
    X0, X1, Y0, Y1 = min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)
    for i, f in enumerate(fs):
        top = max(v for _, v in f["hi"])
        us = [u for a, b, l0, l1, h0, h1 in _slabs(f) for u in (a, b)]
        best = max((_at(f["hi"], u) - _at(f["lo"], u), -abs(u - (us[0] + us[-1]) / 2), u) for u in [us[0] + (us[-1] - us[0]) * k / 20 for k in range(1, 20)])
        gap, u = best[0], best[2]
        base = _at(f["lo"], u)
        a, b = world(f, u, base + gap * 0.72), world(f, u, base + gap * 0.3)
        vert = abs(f["ev"][1]) > 0.7
        label = f"{i + 1}: {math.degrees(f['c'].a):.0f}°" + ("" if f["c"].flat else f"-{math.degrees(f['c'].b):.0f}°")
        lw, lh = B.h(len(label) * 1.6 + 1), B.h(2.2)
        m = world(f, u, base + gap * 0.5)
        tx = (m[0] + lw / 2 + B.h(1.5), m[1]) if vert else (m[0], m[1] + B.h(3))
        keep = (tx[0] - lw / 2, tx[1] - lh, tx[0] + lw / 2, tx[1] + lh)
        for p in sheets_of(S, f):
            if p["tier"] == 0 or True:
                v0, v1 = f["c"].v(p["low"]), f["c"].v(p["high"])
                if p["b"] < f["lo"][-1][0] - 5:
                    v0, v1 = max(v0, _at(f["lo"], p["b"])), min(v1, _at(f["hi"], p["b"]))
                    if v1 - v0 > 5:
                        a_, b_ = world(f, p["b"], v0)[:2], world(f, p["b"], v1)[:2]
                        for q in I._seg_minus(a_, b_, PR._rect(*keep)):
                            B.line("M-RIBS", P(q[0]), P(q[1]))
        for s in tiers(S, f)[1:-1]:
            for p, q in _spans(f, f["c"].v(s)):
                for g in I._seg_minus(world(f, p, f["c"].v(s))[:2], world(f, q, f["c"].v(s))[:2], PR._rect(*keep)):
                    B.line("M-PANL", P(g[0]), P(g[1]))
        for line, ks in ((f["lo"], f["loe"]), (f["hi"], f["hie"])):
            for p, q, k in zip(line, line[1:], ks):
                B.line("M-TRIM" if k in ("ridge", "hip", "break", "top", "ring") else "M-OPNG" if k == "valley" else "M-PANL", P(world(f, *p)), P(world(f, *q)))
        for on, k in ((f["left"], 0), (f["right"], -1)):
            if on:
                B.line("M-PANL", P(world(f, *f["lo"][k])), P(world(f, *f["hi"][k])))
        if gap / sc > 6 and i < 4 or not _round(S):
            _arrow(B, P(a), P(b)), B.text("A-ANNO-TEXT", label, P(tx), 2.5)
    # Хана (тасархай) ба хэмжээс
    turn, D, A = S["L"] < S["B"], min(S["L"], S["B"]), max(S["L"], S["B"])
    T = (lambda x, y: (D - y, x)) if turn else (lambda x, y: (x, y))
    if _round(S):
        r = S["L"] / 2 / math.cos(math.pi / NGON)
        ring = [(S["L"] / 2 + r * math.cos(2 * math.pi * (k + 0.5) / NGON), S["B"] / 2 + r * math.sin(2 * math.pi * (k + 0.5) / NGON)) for k in range(NGON)]
    elif S["shape"] == "ell":
        w, p = S["wing"]
        ring = [T(*q) for q in ((0, -p), (w, -p), (w, 0), (A, 0), (A, D), (0, D))]
    else:
        ring = [(0, 0), (S["L"], 0), (S["L"], S["B"]), (0, S["B"])]
    dash = B.h(2.4)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        for k in range(int(L // (dash * 1.6)) + 1):
            p, q = k * dash * 1.6 / L, min(1.0, (k * dash * 1.6 + dash) / L)
            B.line("M-STEL", P((a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p)), P((a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)))
    zb, xb = Y0 - B.h(3), X0 - B.h(3)
    xs, ys = ({X0, X1}, {Y0, Y1}) if _round(S) else ({q[0] for q in ring} | {X0, X1}, {q[1] for q in ring} | {Y0, Y1})
    if len(xs) > 2:
        F._chain(B, xs, True, zb, zb - B.h(6), P2(x0)), F._chain(B, ys, False, xb, xb - B.h(6), P2(x0))
    F._chain(B, [X0, X1], True, zb, zb - B.h(14), P2(x0)), F._chain(B, [Y0, Y1], False, xb, xb - B.h(14), P2(x0))
    F._title(B, f"Дээврийн план  М 1:{sc}", x0 + (X0 + X1) / 2, zb - B.h(25), 4.0)
    for i, s in enumerate(["Саарал шугам: хуудасны зааг, ажлын", f"өргөн {c[3]} мм.", "Улбар шар: нуруу, тууз. Цэнхэр: хотгор.", "Тасархай: доорх ханын гадна ирмэг.", "Сум: ус урсах чиглэл.", f"Цухуйлт: {o:.0f} мм."]):
        B.text("A-ANNO-TABL", s, (x0 + X1 + B.h(10), Y1 - B.h(4 + 5 * i)), 2.5, align="l")
    return B


def P2(x0):
    return lambda x, y: (x0 + x, y)


def facet_sheet(S, groups, sc, x0):
    """Нүүр бүрийн ЖИНХЭНЭ хэмжээтэй дэлгээс: хуудас, марк, үеийн шугам, хэмжээс."""
    B, x, c = PR.Builder(sc), x0, COVERS[S["cover"]]
    B.lost = []
    for g in groups:
        f = g["f"]
        u0, u1, cv = f["lo"][0][0], f["lo"][-1][0], f["c"]
        top = cv.s(max(v for _, v in f["hi"]))
        ox = x + B.h(16) - u0

        def P(u, s):
            return ox + u, s
        for p in g["sheets"]:
            pts = p["pts"]
            B.pl("M-PANL", [P(*q) for q in pts])
            m = (min(u for u, _ in pts) + max(u for u, _ in pts)) / 2       # булангийн жижиг гурвалжин хуудасны өргөнд бүтэн хүрэхгүй
            ss = [s for (a, q), (b, r) in zip(pts, pts[1:] + pts[:1]) if min(a, b) - 1e-6 <= m <= max(a, b) + 1e-6 and abs(b - a) > 1 for s in [q + (r - q) * (m - a) / (b - a)]]
            y0, y1 = min(ss), max(ss)
            wide = p["b"] - p["a"]
            text = f"{p['mark']}"
            size = next((h for h in (2.5, 2.0, 1.6, 1.3) if wide >= B.h(h * 0.68 * len(text) + 0.3) and y1 - y0 >= B.h(h * 1.3)), None)
            if size:
                two = c[1] != "panel" and wide >= B.h(size * 0.68 * 4 + 0.3) and y1 - y0 >= B.h(size * 3.4)      # ваар бүгд ижил урттай
                yy = y0 + (y1 - y0) * (0.42 if p["cut"] else 0.5) + (B.h(size * 0.75) if two else 0)
                B.text("M-MARK", text, P(m, yy), size)
                if two:
                    B.text("M-MARK", f"{p['len']:.0f}", P(m, yy - B.h(size * 1.5)), size * 0.9)
            else:
                B.lost.append(p["mark"])
        base = -B.h(3)
        us = sorted({round(p["a"], 1) for p in g["sheets"]} | {round(u1, 1)})
        F._chain(B, us, True, base, base - B.h(5), P) if len(us) <= 14 and c[3] / sc >= 9 else None
        F._chain(B, [u0, u1], True, base, base - B.h(12), P)
        F._chain(B, sorted({round(cv.s(v), 1) for _, v in f["hi"] + f["lo"]} | (set() if c[1] == "panel" else set(tiers(S, f))) | {0.0}), False, u0 - B.h(3), u0 - B.h(9), P)
        nm = ", ".join(g["names"]) if len(g["names"]) < 4 else f"{g['names'][0]}-{len(g['names'])}"
        F._title(B, nm + (f" ({len(g['names'])} ш)" if len(g["names"]) > 1 else ""), ox + (u0 + u1) / 2, base - B.h(22), 3.0)
        x = ox + max(u1, (u0 + u1) / 2 + B.h(len(nm) * 1.2)) + B.h(12)
    B.text("A-ANNO-TABL", f"Дэлгээс: налуугийн жинхэнэ урт, М 1:{sc}. " + (f"Нэг ваар {c[2]}x{c[7]} мм. Эгнээ бүр хагас ваараар зөрнө, эгнээний алхам {c[6]} мм." if c[1] == "panel" else f"Марк, доор нь захиалах урт (мм). Урт нь карнизын гаралт {c[10]} мм, давхцал {c[9]} мм-ийг агуулна.") + "", (x0, -B.h(42)), 2.5, align="l")
    return B


def _prof(S, x0, x1, start=0.0):
    """Хуудасны хөндлөн огтлолын шугам: x0..x1, x нь start-аас эхэлсэн долгион."""
    _, kind, _, _, h, pitch, _, _, _, _, _, _, _ = COVERS[S["cover"]]
    out = []
    if kind in ("tile", "panel"):
        n = max(2, int((x1 - x0) / 12))
        return [(x, h * (0.5 - 0.5 * math.cos(2 * math.pi * (x - start) / pitch)) ** 0.8) for x in [x0 + (x1 - x0) * k / n for k in range(n + 1)]]
    top, low = pitch * (0.34 if h < 30 else 0.3), pitch * (0.42 if h < 30 else 0.34)
    lean = (pitch - top - low) / 2
    k = math.floor((x0 - start) / pitch) - 1
    while start + k * pitch < x1:
        x = start + k * pitch
        out += [(x, 0), (x + low, 0), (x + low + lean, h), (x + low + lean + top, h)]
        k += 1
    pts = [p for p in out if x0 <= p[0] <= x1]

    def z(x):
        return _at(sorted(out), x)
    return [(x0, z(x0))] + pts + [(x1, z(x1))]


class _Det(M._Det):
    """Зангилааны зурагч. on(): эхлэл ба өнцгөөр эргүүлсэн (t налуугийн дагуу, n түүнд перпендикуляр) координат."""

    def on(self, o, deg, way=1):
        a = math.radians(deg)
        return lambda t, n: (o[0] + way * (t * math.cos(a) - n * math.sin(a)), o[1] + t * math.sin(a) + n * math.cos(a))

    def block(self, R, t0, t1, n0, n1, layer="M-WOOD", hatch=("M-WOOD", "ANSI31", 4.0)):
        self.poly(layer, [R(t0, n0), R(t1, n0), R(t1, n1), R(t0, n1)], hatch)

    def deck(self, R, t0, t1, first=None):
        """Дам нуруу, мембран, эсрэг рейк, банз, төмөр."""
        S, h = self.S, max(COVERS[self.S["cover"]][4], 14)
        self.block(R, t0, t1, -150, 0)
        self.line("M-MEMB", R(t0, 2), R(t1, 2))
        self.poly("M-WOOD", [R(t0, 4), R(t1, 4), R(t1, 54), R(t0, 54)])
        step = min(battens(S)[0], 350)
        t = t0 if first is None else first
        while t + 100 <= t1:
            if t >= t0:
                self.block(R, t, t + 100, 54, 84)
            t += step
        return 84, h

    def steel(self, R, t0, t1, n, h):
        """Төмрийн хуудас уртын дагуу: доод, дээд шугам; черепиц бол үетэй."""
        step = COVERS[self.S["cover"]][6]
        self.line("M-PANL", R(t0, n), R(t1, n))
        if step:
            pts, t = [], t0
            while t < t1 - 1:
                e = min(t1, t + step)
                pts += [R(t, n + h + 12), R(e, n + h)]
                t = e
            self.poly("M-PANL", pts, None, False)
        else:
            self.line("M-PANL", R(t0, n + h), R(t1, n + h))
        self.line("M-PANL", R(t0, n), R(t0, n + h + (12 if step else 0))), self.line("M-PANL", R(t1, n), R(t1, n + h))


LEGEND = {1: "Дээврийн төмөр", 2: "Дээврийн шураг, EPDM зайлагчтай (фальцад далд)", 3: "Банз 100x25-32", 4: "Эсрэг рейк 50x50, агаарын зай", 5: "Ус тусгаарлах мембран", 6: "Дам нуруу (инженерийн зургаар)",
          7: "Карнизын тууз", 8: "Ус зайлуулах ховил, тогтоогчтой", 9: "Нурууны тууз, доогуур нь салхивч зайлагч", 10: "Хотгорын доод тууз 300x300", 11: "Хотгорын дээд тууз", 12: "Хажуугийн тууз", 13: "Хана",
          14: "Хугарлын тууз", 15: "Цул банз", 16: "Салхины банз"}


def _d_eave(D):
    S, (n, deg) = D.S, (COVERS[D.S["cover"]][10], min(D.S["a0"], 65))
    R = D.on((0, 0), deg)
    z, h = D.deck(R, 0, 620, 10)
    D.steel(R, -n - 12, 620, z + 2, h)
    p, q = R(30, z), R(-12, z)
    D.trim(p, q, (q[0], q[1] - 95), (q[0] + 12, q[1] - 100))
    gx, gz = R(-n - 12, z)[0], q[1] - 40
    D.B.arc("M-TRIM", D.p((gx - 5, gz)), 62, math.pi, 2 * math.pi)
    D.line("M-TRIM", (gx - 67, gz), (gx - 67, gz + 8))
    w = R(620, -150)
    x = 150.0
    k = math.tan(math.radians(deg))
    low = min(-190.0, x * k - 260)
    D.poly("M-STEL", [(x, low), (x + 160, low), (x + 160, (x + 160) * k - 152 / math.cos(math.radians(deg))), (x, x * k - 152 / math.cos(math.radians(deg)))], ("A-WALL-HATCH", "ANSI31", 8.0))
    s = R(60, z + 2 + h)
    D.screw(s, R(60, 40))
    D.call(1, R(420, z + h), R(400, z + 170)), D.call(2, s, R(120, z + 190)), D.call(3, R(400, z - 15) if battens(S)[0] == 350 else R(60, z - 15), R(560, z + 200)), D.call(5, R(610, 2), (w[0] + 110, w[1] + 90)), D.call(6, R(580, -90), (w[0] + 110, w[1] + 10))
    D.call(7, (q[0], q[1] - 60), (q[0] - 150, q[1] - 150)), D.call(8, (gx - 60, gz - 25), (gx - 150, gz + 40)), D.call(13, (x + 80, low + 40), (x + 260, low + 30)), D.call(4, R(600, 30), (w[0] + 110, w[1] + 170))
    D.note(f"карнизаас {n} мм гарна", (gx - 40, low + 20))


def _two(D, deg, gap, up=True, ways=(-1, 1)):
    """Нуруу (up) эсвэл хотгорын хөндлөн огтлол. at(x, n): тэнхлэгээс хэвтээ x зайд, гадаргаас n өндөрт байх t."""
    h, T, d = max(COVERS[D.S["cover"]][4], 14), 460.0, math.radians(deg)

    def at(x, n):
        return (x - n * math.sin(d)) / math.cos(d) if up else (x + n * math.sin(d)) / math.cos(d)
    for way in ways:
        R = D.on((0, 0), -deg if up else deg, way)
        D.poly("M-WOOD", [R(0, 0), R(T, 0), R(T, -150), R(at(0, -150), -150)], ("M-WOOD", "ANSI31", 4.0))
        D.line("M-MEMB", R(at(0, 2), 2), R(T, 2))
        D.poly("M-WOOD", [R(at(4, 4), 4), R(T, 4), R(T, 54), R(at(4, 54), 54)])
        if up:
            t = at(20, 54)
            while t + 100 < T:
                D.block(R, t, t + 100, 54, 84)
                t += min(battens(D.S)[0], 330)
        else:
            D.block(R, at(4, 84), T, 54, 84)
        D.steel(R, at(gap, 86), T, 86, h)
    return R, h, at


def _d_ridge(D, deg=None, code=9, name=""):
    deg = min(deg or D.S["a1"], 62)
    Q, h, at = _two(D, deg, RIDGE_GAP)
    a, b = Q(at(165, 86), 86 + h + 5), Q(at(30, 86), 86 + h + 12)
    D.trim((-a[0] - 6, a[1] - 14), (-a[0], a[1]), (-b[0], b[1]), (-15, b[1] + 26), (15, b[1] + 26), (b[0], b[1]), a, (a[0] + 6, a[1] - 14))
    t = at(70, 84)
    s = Q(t, 86 + h + 9)
    D.screw(s, Q(t, 45))
    p = Q(at(RIDGE_GAP, 86), 86)
    D.dim(-p[0], p[0], (p[1], Q(0, 0)[1] - 260))
    e = Q(440, 0)
    D.call(code, (0, b[1] + 26), (60, b[1] + 130)), D.call(2, s, (s[0] + 60, b[1] + 130)), D.call(1, Q(380, 86 + h), Q(400, 86 + h + 110)), D.call(3, Q(at(95, 70), 70), (e[0] + 110, e[1] + 30))
    D.call(4, Q(300, 30), (e[0] + 110, e[1] - 40)), D.call(5, (-Q(250, 2)[0], Q(250, 2)[1]), (-e[0] - 100, e[1] + 20)), D.call(6, (-Q(330, -80)[0], Q(330, -80)[1]), (-e[0] - 100, e[1] - 60))


def _d_top(D):
    """Нэг налуугийн дээд ирмэг: хана, тууз."""
    deg = D.S["a1"]
    Q, h, at = _two(D, deg, 0, True, (-1,))
    k = math.tan(math.radians(deg))
    D.poly("M-WOOD", [(0, -150 / math.cos(math.radians(deg))), (24, -150 / math.cos(math.radians(deg))), (24, 84), (0, 84)], ("M-WOOD", "ANSI31", 4.0))
    a, b = Q(at(150, 86), 86 + h + 5), Q(at(0, 86), 86 + h + 5)
    D.trim((a[0], a[1] - 12), a, (30, b[1] + 6), (30, b[1] - 130), (42, b[1] - 136))
    s = Q(at(70, 84), 86 + h + 6)
    D.screw(s, Q(at(70, 84), 45))
    e = Q(440, 0)
    D.call(9, (30, b[1] - 60), (150, b[1])), D.call(2, s, (s[0], s[1] + 130)), D.call(1, Q(330, 86 + h), Q(330, 86 + h + 120)), D.call(3, Q(at(60, 70), 70), (150, b[1] + 90)), D.call(4, Q(300, 30), (e[0] - 100, e[1] + 60)), D.call(5, Q(380, 2), (e[0] - 100, e[1])), D.call(6, Q(380, -90), (e[0] - 100, e[1] - 70))
    D.note(f"налуу {deg:.0f}°, {k * 100:.0f}%", (-200, -330))


def _d_hip(D):
    _d_ridge(D, math.degrees(math.atan(math.tan(math.radians((D.S["a0"] + D.S["a1"]) / 2)) / math.sqrt(2))))


def _d_valley(D):
    deg = math.degrees(math.atan(math.tan(math.radians(D.S["a0"])) / math.sqrt(2)))
    Q, h, at = _two(D, deg, VALLEY_GAP, False)
    for w in (-1, 1):
        a, b = Q(at(290, 88), 88), Q(at(0, 88), 88)
        D.trim((w * (a[0] - 8), a[1] + 14), (w * a[0], a[1]), (0, b[1]))
        c, d = Q(at(190, 86), 86 + h + 6), Q(at(30, 86), 86 + h + 6)
        D.trim((w * c[0], c[1]), (w * d[0], d[1]), (w * 14, d[1] + 4), (w * 14, d[1] - 22), (0, d[1] - 22))
    p, e = Q(at(VALLEY_GAP, 86), 86), Q(440, 0)
    D.dim(-p[0], p[0], (p[1], Q(0, 0)[1] - 250))
    s = Q(270, 86 + h)
    D.screw(s, Q(270, 45))
    D.call(11, Q(at(110, 86), 86 + h + 6), (30, Q(0, 0)[1] + 330)), D.call(10, (-Q(at(270, 88), 88)[0], Q(at(270, 88), 88)[1]), (-90, Q(0, 0)[1] + 330)), D.call(2, s, (s[0] - 10, s[1] + 150)), D.call(1, Q(400, 86 + h), Q(420, 86 + h + 130))
    D.call(15, Q(400, 70), (e[0] + 110, e[1] + 20)), D.call(5, Q(330, 2), (e[0] + 110, e[1] - 60)), D.call(6, (-Q(330, -80)[0], Q(330, -80)[1]), (-e[0] - 100, e[1] - 70))


def _d_break(D):
    S, h = D.S, max(COVERS[D.S["cover"]][4], 14)
    lo, up = D.on((0, 0), S["a0"] - 180, 1), D.on((0, 0), S["a1"])
    a = math.radians(S["a0"])

    def L(t, n):                                       # доод налуу доошоо, n гадагш
        return -t * math.cos(a) - n * math.sin(a), -t * math.sin(a) + n * math.cos(a)
    m = 150 * math.tan(math.radians(S["a0"] - S["a1"]) / 2)
    for R in (L, up):
        D.poly("M-WOOD", [R(0, 0), R(420, 0), R(420, -150), R(m, -150)], ("M-WOOD", "ANSI31", 4.0)), D.line("M-MEMB", R(0, 2), R(420, 2)), D.poly("M-WOOD", [R(8, 4), R(420, 4), R(420, 54), R(8, 54)])
        for t in (30, 290):
            D.block(R, t, t + 100, 54, 84)
    D.steel(L, 45, 420, 86, h)
    D.steel(up, -45, 420, 86, h)
    p, q = up(60, 85), up(-52, 85)
    r = L(150, 86 + h + 5)
    D.trim(p, q, L(30, 86 + h + 8), r, (r[0] - 8, r[1] - 6))
    e = up(420, 0)
    D.call(14, L(100, 86 + h + 6), (L(100, 86 + h)[0] - 130, L(100, 86 + h)[1] + 90)), D.call(1, up(300, 86 + h), up(280, 86 + h + 110)), D.call(3, up(360, 70), (e[0] + 100, e[1] + 60)), D.call(5, up(410, 2), (e[0] + 100, e[1] - 10)), D.call(6, up(400, -90), (e[0] + 100, e[1] - 90))


def _d_verge(D):
    """Карнизын дагуух огтлол: хуудасны хөндлөн долгио, хажуугийн тууз."""
    S, h = D.S, COVERS[D.S["cover"]][4]
    D.block(lambda t, n: (t, n), 60, 130, -150, 0), D.block(lambda t, n: (t, n), 560, 630, -150, 0)
    D.line("M-MEMB", (0, 2), (760, 2))
    for x in (70, 570):
        D.rect("M-WOOD", x, 4, x + 50, 54)
    D.rect("M-WOOD", 0, 54, 760, 84, ("M-WOOD", "ANSI31", 4.0))
    D.rect("M-WOOD", -26, -40, 0, 84 + h, ("M-WOOD", "ANSI31", 4.0))
    if COVERS[S["cover"]][1] == "seam":
        for a, b in ((2, 484), (484, 760)):
            D.poly("M-PANL", [(a, 86 + h), (a, 86), (b, 86)] + ([(b, 86 + h), (b + 8, 86 + h), (b + 8, 86 + h - 12)] if b < 700 else []), None, False)
    else:
        D.poly("M-PANL", [(x, 86 + z) for x, z in _prof(S, 2, 760)], None, False)
    y = 86 + h
    D.trim((100, y + 8), (100, y + 4), (-32, y + 4), (-32, y - 96), (-20, y - 100))
    D.screw((-34, y - 50), (30, y - 50)), D.screw((60, y + 6), (60, 50))
    D.dim(-32, 100, (y + 4, y + 55))
    D.call(12, (-32, y - 20), (-130, y + 40)), D.call(2, (60, y + 8), (200, y + 110)), D.call(1, (400, 86 + h * 0.4), (400, y + 110)), D.call(3, (650, 70), (860, y + 40)), D.call(4, (600, 30), (860, y - 40)), D.call(5, (720, 2), (860, y - 120)), D.call(6, (620, -110), (860, -110)), D.call(16, (-13, -30), (-130, -80))


def _d_profile(D):
    """Хуудасны хөндлөн огтлол нийт, ажлын өргөнтэй, хажуугийн давхцал."""
    _, kind, full, cw, h, pitch, step, _, _, _, _, t, _ = COVERS[D.S["cover"]]
    if kind == "seam":
        D.poly("M-PANL", [(-17, h - 14), (-17, h), (0, h), (0, 0), (cw, 0), (cw, h), (cw + 17, h), (cw + 17, h - 14)], None, False)
        D.poly("M-PANL", [(cw + 4, h + 4), (cw + 4, 4), (full + 250, 4)], None, False)
        D.dim(-17, full - 17, (h, h + 75)), D.dim(0, cw, (0, -55)), D.dim(0, h, (-17, -60), True)
    else:
        D.poly("M-PANL", _prof(D.S, 0, full), None, False)
        D.poly("M-MARK", [(x, z + 5) for x, z in _prof(D.S, cw, cw + 420, cw)], None, False)
        D.dim(0, full, (h, h + 75)), D.dim(0, cw, (0, -75))
        if kind == "panel":
            D.note("долгионы хэлбэр бүдүүвч", (cw / 2, h + 40))
        else:
            D.dim(0, h, (0, -50), True)
        k = 2 if pitch > 150 else 3
        crest = pitch * (k + 0.5)
        if kind != "panel":
            D.dim(crest, crest + pitch, (h, h + 35))
        D.note("дараагийн хуудас", (cw + 260, h + 40))
    if step:
        y = -260.0
        pts, x = [], 0.0
        for _ in range(3):
            pts += [(x, y + h + 12), (x + step, y + h)]
            x += step
        D.poly("M-PANL", pts, None, False), D.line("M-PANL", (0, y), (x, y))
        D.dim(0, step, (y + h, y + h + 45)), D.dim(step, 2 * step, (y + h, y + h + 45))
        D.note("уртын дагуу: үеийн алхам", (x + 230, y + 15))


def details(S, e):
    out = [("Карниз", _d_eave)]
    if "ridge" in e or "top" in e:
        out.append(("Нуруу", _d_ridge) if "ridge" in e else ("Дээд ирмэг", _d_top))
    out += [(EDGES["hip"], _d_hip)] if "hip" in e else []
    out += [(EDGES["valley"], _d_valley)] if "valley" in e else []
    out += [("Налуугийн хугарал", _d_break)] if "break" in e else []
    return out + ([("Хажуу ирмэг", _d_verge)] if "verge" in e else [])


def detail_sheets(S, fs, x0):
    """М 1:10 зангилаа, эхнийхэд хуудасны профиль 1:10-аар дээгүүр нь."""
    sc, ds, out, used = 10, details(S, edges(fs)), [], set()
    vw = (PR.VIEW[2] - PR.VIEW[0]) * sc
    c, cw = COVERS[S["cover"]], vw / 3 - 60
    boxes = []
    for _, fn in ds:
        C = PR.Builder(sc)
        fn(_Det(C, S))
        boxes.append(M._box(C))
    py = 90 + max(b[3] - b[1] for b in boxes[:3]) + (340 if c[6] else 130)      # профиль: эхний эгнээ зангилааны яг дээр
    B = PR.Builder(sc)
    D = _Det(B, S, x0 + 200, py)
    _d_profile(D)
    F._title(B, f"{c[0]}: нийт {c[2]}, ажлын {c[3]}" + ("" if c[1] == "panel" else f", өндөр {c[4]}") + " мм", x0 + 200 + c[2] / 2, py + c[4] + 155, 3.0)
    lines = [f"Ган {c[11]:g} мм, 3.10 кг/ш, 6.7 кг/м², нэг ваар {c[2]}x{c[7]} мм." if c[1] == "panel" else f"Ган {c[11]:g} мм, {_kg(S):.1f} кг/у.м. Хуудасны урт: {c[7] / 1000:g} м хүртэл.", f"Хамгийн бага налуу {c[8]}°. Уртын давхцал {c[9]} мм.", f"Банз: {battens(S)[1]}.",
             "Хажуугийн давхцал: " + ("түгжээтэй босоо фальц" if c[1] == "seam" else f"{c[2] - c[3]} мм, 500 мм тутамд шургаар"), f"Нурууны хоёр талд {RIDGE_GAP:.0f} мм, хотгорын тэнхлэгээс {VALLEY_GAP:.0f} мм завсар."]
    for i, s in enumerate(lines):
        B.text("A-ANNO-TABL", s, (x0 + 2150, py + 100 - 60 * i), 2.5, align="l")
    k = 0
    for g in range(0, len(ds), 3):
        if g:
            out.append(B)
            x0 += vw + 8000
            B = PR.Builder(sc)
        for i, (name, fn) in enumerate(ds[g:g + 3]):
            bb = boxes[g + i]
            k += 1
            cx = x0 + (i + 0.5) * cw
            D = _Det(B, S, cx - (bb[0] + bb[2]) / 2, 90 - bb[1])
            fn(D)
            used |= D.used
            F._title(B, f"{k}. {name}  М 1:{sc}", cx, 0, 3.0)
    out.append(B)
    n = len(ds) % 3
    lx, ly = (x0 + cw * n + 80, 1150) if n else (x0, -150)
    if not n or len(ds) <= 3 and n:
        lx, ly = x0, -170                                  # зангилааны доор хоёр баганаар
    rows = [(str(i), s) for i, s in LEGEND.items() if i in used]
    if ly < 0:
        h = math.ceil(len(rows) / 2)
        PR._table(B, lx, ly, "Материал", [("№", 10), ("Материал", 104)], rows[:h], row_mm=5.2), PR._table(B, lx + 1250, ly, "Материал (үргэлжлэл)", [("№", 10), ("Материал", 104)], rows[h:], row_mm=5.2)
    else:
        PR._table(B, lx, ly, "Материал", [("№", 10), ("Материал", 104)], rows, row_mm=6)
    return out


def section_sheet(S, fs, sc, x0):
    """Хөндлөн огтлол: налуу, нурууны түвшин, өргөн."""
    B, o, turn = PR.Builder(sc), S["over"], S["L"] < S["B"]
    D, A = min(S["L"], S["B"]), max(S["L"], S["B"])
    mid = A * (0.5 if S["shape"] != "ell" else 0.75)
    n = 160
    prof = []
    for k in range(n + 1):
        y = -o + (D + 2 * o) * k / n
        q = min(max(y, -o + 0.4), D + o - 0.4)
        z = height(fs, *((D - q, mid) if turn else (mid, q)))
        if z is not None:
            prof.append((y, z))
    line = [prof[0]] + [prof[i] for i in range(1, len(prof) - 1) if abs(prof[i - 1][1] - 2 * prof[i][1] + prof[i + 1][1]) > (0.05 if not fs[0]["c"].flat else 2)] + [prof[-1]]

    def P(u, z):
        return x0 + u, z
    T = 260.0
    B.pl("M-PANL", [P(*p) for p in line], False)
    B.pl("M-WOOD", [P(u, z - 40) for u, z in line] + [P(u, z - T) for u, z in reversed(line)], True, ("M-WOOD", "ANSI31", 12.0))
    for u in (0, D - 200):
        top = min(_at(prof, u), _at(prof, u + 200)) - T
        B.pl("M-STEL", [P(*q) for q in PR._rect(u, 0, u + 200, max(50.0, top))], True, ("A-WALL-HATCH", "ANSI31", 12.0))
    B.line("F-OUTL", P(-o - B.h(6), 0), P(D + o + B.h(6), 0))
    peak, low = max(z for _, z in prof), prof[0][1]
    zb = -B.h(4)
    F._chain(B, [-o, 0, D, D + o], True, zb, zb - B.h(6), P), F._chain(B, [-o, D + o], True, zb, zb - B.h(14), P)
    F._chain(B, sorted({0.0, low, peak} | ({fs[1]["z0"]} if S["shape"] == "mansard" else set())), False, -o - B.h(5), -o - B.h(12), P)
    for z in (0.0, low, peak):
        PR._level(B, P(D + o + B.h(14), z), F._fmt(z))
    for f in fs[:2] if S["shape"] == "mansard" else fs[:1]:
        u = {True: D * 0.25, False: D * 0.2}[S["shape"] != "mansard" or f is fs[1]] if f is not fs[0] or S["shape"] != "mansard" else -o + f["c"].run * 0.5
        z = _at(prof, u)
        B.text("A-ANNO-TEXT", _slope(S) if S["shape"] != "mansard" else f"{math.degrees(f['c'].a):.0f}°", P(u - B.h(11 if S["shape"] != "mansard" else 6), z + B.h(5)), 3.0)
    F._title(B, f"Хөндлөн огтлол  М 1:{sc}", x0 + D / 2, zb - B.h(25), 4.0)
    return B


def cut_sheets(S, rows, x0):
    """Эсгүүр: ажлын өргөн дотор зүсэх шугам. Урт нь хэвтээ, зүүн тал = карниз."""
    todo = [r for r in rows if r["cut"]]
    if not todo or COVERS[S["cover"]][1] == "panel":
        return []
    cw = COVERS[S["cover"]][3]
    far = max(r["len"] for r in todo)
    sc = next((s for s in (10, 15, 20, 25, 30, 40, 50, 75, 100, 125, 150) if far / s <= 100), 150)
    rh = cw / sc + 25
    per = max(1, int(212 // rh)) * 3
    while len(todo) > per and sc < 100 and len(todo) % per and len(todo) % per <= 6:      # сүүлийн хуудсанд цөөхөн үлдвэл бага зэрэг жижигрүүлнэ
        sc = SCALES[SCALES.index(sc) + 1] if sc in SCALES else 20
        rh = cw / sc + 25
        per = max(1, int(212 // rh)) * 3
    out = []
    for g in range(0, len(todo), per):
        B = PR.Builder(sc)
        for i, r in enumerate(todo[g:g + per]):
            p = r["p"]
            ox, oy = x0 + B.h(16 + 126 * (i % 3)), -B.h(rh * (i // 3 + 1) - 14)

            def P(s, t, ox=ox, oy=oy):
                return ox + s, oy + t
            off = 0.0 if p["b"] - p["a"] > cw - 25 or p["b"] < p["a"] + cw and p["a"] <= 1 else cw - (p["b"] - p["a"])
            B.pl("M-RIBS", [P(*q) for q in PR._rect(0, 0, r["len"], cw)])
            pts = [(min(r["len"], max(0.0, s - p["from"])) if abs(s - p["low"]) > 1 or p["low"] > 1 else 0.0, cw - (u - p["a"]) - off) for u, s in p["pts"]]
            B.pl("M-PANL", [P(*q) for q in pts])
            F._chain(B, M._apart([0.0, r["len"]] + [q[0] for q in pts if S["bend"] is False]), True, 0, -B.h(5), P)
            F._chain(B, M._apart([q[1] for q in pts if not S["bend"]] + [0.0, float(cw)]), False, 0, -B.h(5), P)
            B.text("A-ANNO-TEXT", f"{r['mark']}: {r['len']:.0f} мм, {r['n']} ш", P(max(r["len"] / 2, B.h(22)), cw + B.h(3.5)), 2.5)
        B.text("A-ANNO-TABL", f"Эсгүүр М 1:{sc}. Хуудсыг дээрээс нь харсан, ажлын өргөн {cw} мм, зүүн тал нь карниз. Зүсэхийн өмнө газар дээр нь хэмжиж шалгана.", (x0, B.h(6)), 2.5, align="l")
        full = COVERS[S["cover"]][2]
        B.text("A-ANNO-TABL", f"Бүдэг хүрээ нь бүтэн хуудас. Нийт өргөн {full} мм: ажлын {cw}, хажуугийн давхцал {full - cw}.", (x0, B.h(1)), 2.5, align="l")
        out.append((B, sc))
        x0 += B.h(400) + 15000
    return out


def table_sheets(S, fs, rows, x0):
    B, out, x, col, per, t = PR.Builder(1), [], x0, 0, 36, totals(S, rows)
    full = COVERS[S["cover"]][2] / 1000
    lines = [(r["mark"], f"{r['len']:.0f}", str(r["n"]), f"{r['len'] * r['n'] / 1000:.1f}", f"{r['len'] * r['n'] / 1000 * full:.1f}", "зүсэлттэй" if r["cut"] else "бүтэн") for r in rows]
    lines.append(("Нийт", "", str(t["n"]), f"{t['run']:.1f}", f"{t['gross']:.1f}", f"хаягдал {t['waste'] * 100:.0f}%"))
    cols = [("Марк", 14), ("Урт, мм", 20), ("Тоо", 12), ("Урт, м", 20), ("Нийт м²", 21), ("Тайлбар", 32)]
    for i in range(0, len(lines), per):
        if col == 3:
            out.append(B)
            x0 += 385 + 15000
            B, x, col = PR.Builder(1), x0, 0
        PR._table(B, x, 0, "Дээврийн хуудасны захиалга", cols, lines[i:i + per], row_mm=5.6)
        x, col = x + 126, col + 1
    if col == 3:
        out.append(B)
        x0 += 385 + 15000
        B, x = PR.Builder(1), x0
    y = PR._table(B, x, 0, "Тууз, модон хийц, бэхэлгээ", [("Нэр", 78), ("Нэгж", 11), ("Цэвэр", 15), ("Захиалах", 19)], [(a, b, f"{c:.0f}", f"{d:.0f}") for a, b, c, d in extras(S, fs, rows)], row_mm=6) - 8
    for s in notes(S, rows):
        for part in PR._wrap(s, 74):
            B.text("A-ANNO-TABL", part, (x, y), 2.5, align="l")
            y -= 4.5
        y -= 1.5
    return out + [B]


def notes(S, rows):
    c = COVERS[S["cover"]]
    out = [f"Хучилт: {c[0]}, ган {c[11]:g} мм, нийт {c[2]}, ажлын {c[3]} мм. Нийт м² = захиалах урт x нийт өргөн."]
    if S["color"]:
        out.append(f"Өнгө: {F.COLORS[S['color']][0].lower()}, RAL кодыг дээжээр сонгоно.")
    if S["bend"]:
        out.append("Муруй налуу: хуудсыг дээврийн муруйгаар нугалж (өнхрүүлж) захиална. Уртыг муруйн дагуу тооцсон.")
    if S["shape"] == "trad":
        out.append("Дөрвөн булангийн өргөлт, чимэглэлийг тооцоогүй, ажлын зурагт тусад нь гаргана.")
    if c[1] == "panel":
        out.append("Декра: чулуун ширхэгтэй бүрээстэй ган ваар. Зүсэлттэй ваар бүрийг бүтнээр тоолсон, үлдэгдлийг нөгөө захад ашиглаж болно.")
    if S["cover"] == "tile":
        out.append("Черепиц: налуу дундаас эхэлсэн хуудсыг доод үеийн 350 мм-ийн алхамд таарахаар урт захиална.")
    if S["shape"] == "ger":
        out.append(f"Тоононы нүх Ø{RING * 2:.0f} мм, хүрээ ба шилийг тусад нь захиална.")
    if S["assumed"]:
        out.append("Хэлээгүй тул JARVIS сонгосон: " + ", ".join(S["assumed"]) + ".")
    return out + ["Яндан, салхивч, дээврийн цонхны нүх ороогүй. Захиалахын өмнө налуугийн уртыг газар дээр нь хэмжинэ.", ENGINEER]


def _first(wide, rest):
    """3D хуудсыг дахин дахин зурахгүйн тулд: зургийн өргөн wide мм, хажуугийн rest хуудасны мм-д багтах анхны масштаб."""
    room = PR.VIEW[2] - PR.VIEW[0] - 4 - rest
    return next((sc for sc in SCALES if wide / sc <= room), SCALES[-1])


def _width(s):
    bb = I._bb([p for f in s.faces for p in f[0]])
    return bb[2] - bb[0]


def _fit(make, x0, start=20):
    B, sc = None, 0
    for sc in SCALES:
        if sc < start:
            continue
        B = make(sc, x0)
        b = M._box(B)
        if (b[2] - b[0]) / sc <= PR.VIEW[2] - PR.VIEW[0] - 4 and (b[3] - b[1]) / sc <= PR.VIEW[3] - PR.VIEW[1] - 4:
            break
    return B, sc


def build(S, project="", author="JARVIS"):
    colors = palette(S)
    PR.LAYERS.update(LAYERS), PR._COLORS.update(colors)
    fs, groups, rows = layout(S)
    made, x0, lost = [], 0.0, []

    def add(title, B, sc):
        nonlocal x0
        made.append((title, B, sc))
        x0 = max(PR._bbox(B.ops)[2], x0 + (PR.VIEW[2] - PR.VIEW[0]) * sc) + 15000 + (PR.VIEW[2] - PR.VIEW[0]) * sc / 2
    add("Ерөнхий харагдац, 3D", *_fit(lambda c, x: view_sheet(S, fs, rows, c, x), x0, max(30, _first(_width(scene(S, fs, False)), 124))))
    add("Дээврийн план", *_fit(lambda c, x: plan_sheet(S, fs, c, x), x0, 30))
    B, sc = _fit(lambda c, x: facet_sheet(S, groups, c, x), x0, 30)
    if sc > 75 and len(groups) > 1:
        for i, g in enumerate(groups):
            B, sc = _fit(lambda c, x: facet_sheet(S, [g], c, x), x0, 30)
            lost += B.lost
            add(f"Хуудасны хуваалт {i + 1}", B, sc)
    else:
        lost += B.lost
        add("Хуудасны хуваалт", B, sc)
    add("Хөндлөн огтлол", *_fit(lambda c, x: section_sheet(S, fs, c, x), x0, 30))
    add("Дээврийн бүтцийн задаргаа", *_fit(lambda c, x: build_sheet(S, c, x), x0, _first(sum(_width(build_scene(S, g)[0]) for g in (0.0, 330.0)), 84)))
    got = detail_sheets(S, fs, x0)
    for i, B in enumerate(got):
        add("Профиль, зангилаа" + (f" {i + 1}" if len(got) > 1 else ""), B, 10)
    got = cut_sheets(S, rows, x0)
    for i, (B, sc) in enumerate(got):
        add("Эсгүүр" + (f" {i + 1}" if len(got) > 1 else ""), B, sc)
    got = table_sheets(S, fs, rows, x0)
    for i, B in enumerate(got):
        add("Захиалга, материал" + (f" {i + 1}" if len(got) > 1 else ""), B, 1)
    sheets, model, bad, over = [], [], [], []
    for k, (title, B, sc) in enumerate(made):
        bb = M._box(B)
        info = {"project": project or title_of(S), "sheet_title": title, "scale": f"1:{sc}" if sc > 1 else "-", "sheet": f"{k + 1}/{len(made)}", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        sheets.append({"name": f"{k + 1:02d} {title}"[:31], "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), "sc": sc, "paper": PR.title_block(info), "bbox": bb, "ops": B.ops, "scale": info["scale"]})
        model += B.ops
        bad += PR.text_overlaps(B.ops)
        if bb[2] - bb[0] > (PR.VIEW[2] - PR.VIEW[0]) * sc + 1 or bb[3] - bb[1] > (PR.VIEW[3] - PR.VIEW[1]) * sc + 1:
            over.append(title)
    res = {"model": model, "sheets": sheets, "sc": made[0][2], "types": {}, "rgb": colors, "describe": f"{len(sheets)} хуудас, {total(S, rows)}"}
    res["checks"] = checks(S, fs, rows, lost)
    res["checks"].append(("warn" if bad else "pass", "Бичиг давхцаагүй", f"{len(bad)} бичиг ойрхон ({', '.join(bad[:3])})" if bad else "зөв"))
    res["checks"].append(("fail" if over else "pass", "Хуудсанд багтсан", ", ".join(over) + " багтаагүй" if over else "зөв"))
    res["metal"] = {"rows": rows, "facets": fs, "groups": groups}
    return res


def name_of(S):
    if S["shape"] == "hip" and abs(S["L"] - S["B"]) < 1:
        return "Майхан"
    return SHAPES[S["shape"]][0]


def title_of(S):
    size = f"Ø{S['L'] / 1000:g}" if _round(S) else f"{S['L'] / 1000:g}x{S['B'] / 1000:g}"
    name = {"trad": "үндэсний", "aframe": "A-frame", "ell": "Г хэлбэр"}.get(S["shape"]) or name_of(S).lower()      # маягтын мөрөнд багтах богино нэр
    return f"Дээвэр: {name}, {size} м"


def total(S, rows):
    t = totals(S, rows)
    return f"{t['n']} хуудас, {t['net']:.1f} м² дээвэр, {t['gross']:.1f} м² захиална, {t['kg'] / 1000:.2f} т"


def checks(S, fs, rows, lost=()):
    out = [("warn", "Конструкцийн тооцоо", "хийгээгүй: цас, салхи, дам нуруу, банзны алхмыг инженер батална")]
    plan = sum((b - a) * ((h0 - l0) + (h1 - l1)) / 2 for f in fs for a, b, l0, l1, h0, h1 in _slabs(f)) / 1e6
    need = footprint(S) / 1e6
    out.append(("fail" if abs(plan - need) > max(0.05, need * 0.002) else "pass", "Дээвэр барилгыг бүрэн бүрхсэн", f"план {need:.1f} м², нүүрнүүд {plan:.1f} м²"))
    real = 0.0
    for f in fs:
        for a, b, l0, l1, h0, h1 in _slabs(f):
            n = 1 if f["c"].flat else 60
            for k in range(n):
                q = (k + 0.5) / n
                real += (b - a) / n * (f["c"].s(h0 + (h1 - h0) * q) - f["c"].s(l0 + (l1 - l0) * q)) / 1e6
    net = sum(r["area"] for r in rows)
    out.append(("fail" if abs(real - net) > max(0.1, real * 0.005) else "pass", "Хуудас налууг бүрэн бүрхсэн", f"налуу {real:.1f} м², хуудас {net:.1f} м²"))
    c = COVERS[S["cover"]]
    long = [r["mark"] for r in rows if r["len"] > S["maxlen"] + c[9] + c[10] + 1 or r["len"] > c[7] + 1]
    out.append(("fail" if long else "pass", "Хуудасны урт зөвшөөрөгдсөн", ", ".join(long) + " хэт урт" if long else f"хамгийн урт {max(r['len'] for r in rows):.0f} мм"))
    if S["bend"] and c[1] != "seam":
        out.append(("warn", "Муруй налууд тохирох хучилт", f"{c[0]} муруй нугалахад тохиромжгүй, фальц зөвлөж байна"))
    if S["shape"] == "ell" and S["cover"] in ("h60", "h75"):
        out.append(("warn", "Хотгорт тохирох хучилт", "өндөр долгиотой хуудас хотгорт битүүмжлэхэд хүндрэлтэй"))
    if min(S["a0"], S["a1"]) < 20 and c[1] == "prof":
        out.append(("warn", "Бага налуугийн битүүмжлэл", "20°-аас бага тул хуудасны хажуу, уртын залгаасыг битүүмжилнэ"))
    if lost:
        out.append(("warn", "Хуудас бүр дээр марк бичигдсэн", f"{len(lost)} жижиг хэсэгт багтаагүй: {', '.join(list(dict.fromkeys(lost))[:8])} (эсгүүр, хүснэгтэд бий)"))
    return out


def describe(S, rows):
    c, whole = COVERS[S["cover"]], sorted({r["len"] for r in rows if not r["cut"]}, reverse=True)
    lines = [f"{title_of(S)}: {total(S, rows)}.", f"{c[0]}: нийт {c[2]}, ажлын {c[3]} мм, налуу {_slope(S)}.",
             (f"Бүтэн хуудасны урт: {', '.join(f'{v:.0f}' for v in whole[:4])} мм. " if whole else "") + f"Зүсэлттэй {sum(r['n'] for r in rows if r['cut'])} ш, хаягдал {totals(S, rows)['waste'] * 100:.0f}%."]
    if S["assumed"]:
        lines.append("Та хэлээгүй тул миний сонгосон: " + ", ".join(S["assumed"]) + ".")
    return "\n".join(lines + [ENGINEER])


NAME, WHAT, XLSX = "Дээврийн төмөр", "Дээврийн төмрийн", "deeveriin_tomor_tuuver.xlsx"
HELP = ("Өөрчлөх бол: \"deeveriig dorvon naluu bolgo\", \"deeveriin tomriig falts bolgo\", \"deeveriin naluug 35 gradus bolgo\", \"deeveriin tsuhuiltiig 700 mm bolgo\", \"huudasnii urt 4 m bolgo\", \"deeveriig dekra bolgo\", \"dulaalga 250 mm bolgo\", \"deeveriig ulaan bolgo\".")
ASK = ("Байшингийн хэмжээ, дээврийн хэлбэрийг хэлээрэй. Жишээ: \"12x10 dorvon naluu deeveriin tomor zur\", \"9x7 a frame deeveriin tomriin zurag gargaa\". "
       "Эсвэл JARVIS-ийн зурсан планаа AutoCAD-д нээгээд \"deevriin tehnikiin zurag garga\" гэж бичээрэй. Хэлбэрүүдийг харах: \"deeveriin helber haruul\".")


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
    ws, full = wb.active, COVERS[S["cover"]][2] / 1000
    ws.title = "Хуудас"
    table(ws, ["Марк", "Урт, мм", "Тоо, ш", "Урт, м", "Нийт м²", "Цэвэр м²", "Тайлбар"],
          [[r["mark"], round(r["len"]), r["n"], f"=B{i}*C{i}/1000", f"=D{i}*{full}", round(r["area"], 2), "зүсэлттэй" if r["cut"] else "бүтэн"] for i, r in enumerate(got["rows"], 2)])
    n = ws.max_row
    ws.append(["Нийт", "", f"=SUM(C2:C{n})", f"=SUM(D2:D{n})", f"=SUM(E2:E{n})", f"=SUM(F2:F{n})", COVERS[S["cover"]][0]])
    where = {}
    for g in got["groups"]:
        for p in g["sheets"]:
            for name in g["names"]:
                where[(name, p["mark"], p["len"])] = where.get((name, p["mark"], p["len"]), 0) + 1
    table(wb.create_sheet("Налуугаар"), ["Налуу", "Марк", "Урт, мм", "Тоо, ш"], [[a, b, round(c), v] for (a, b, c), v in where.items()])
    table(wb.create_sheet("Материал"), ["Нэр", "Нэгж", "Цэвэр", "Захиалах"], [[a.strip(), b, round(c, 1), d] for a, b, c, d in extras(S, got["facets"], got["rows"])])
    wb.save(str(path))
    return path


# ---------- Каталог (PNG) ----------
def _paint(d, s, colors, box, k=None):
    """Scene-ийг PIL дээр box дотор багтаан зурна."""
    bb = I._bb([p for f in s.faces for p in f[0]])
    k = min((box[2] - box[0]) / (bb[2] - bb[0]), (box[3] - box[1]) / (bb[3] - bb[1]))
    B = PR.Builder(max(1.0, 0.25 / k))
    s.draw(B, 0, 0)
    ox, oy = (box[0] + box[2]) / 2 - k * (bb[0] + bb[2]) / 2, box[3] + k * bb[1]

    def T(p):
        return ox + p[0] * k, oy - p[1] * k
    for o in B.ops:
        if o[0] == "pline":
            d.polygon([T(p) for p in o[2]], fill=colors[o[1]], outline=colors[o[1]])
    for o in B.ops:
        if o[0] == "line":
            d.line([T(o[2]), T(o[3])], fill=colors[o[1]], width=2 if o[1] == "M-3D-SEAM" else 3)


def _board(path, title, foot, cells, cols):
    """cells: [(Scene, өнгө, гарчиг, мөрүүд)]."""
    from PIL import Image, ImageDraw
    cw, ch, top = 940, 860, 190
    rows = math.ceil(len(cells) / cols)
    im = Image.new("RGB", (cw * cols + 80, ch * rows + top + 110), (247, 246, 243))
    d = ImageDraw.Draw(im)
    d.text((70, 60), title, fill=(30, 32, 36), font=PR._font(66))
    for i, (s, colors, name, lines) in enumerate(cells):
        x, y = 40 + cw * (i % cols), top + ch * (i // cols)
        d.rounded_rectangle((x + 14, y + 14, x + cw - 14, y + ch - 14), 26, fill="white", outline=(222, 220, 214), width=3)
        _paint(d, s, colors, (x + 70, y + 60, x + cw - 70, y + ch - 270))
        d.ellipse((x + 44, y + ch - 226, x + 112, y + ch - 158), fill=(196, 84, 48))
        d.text((x + 78, y + ch - 192), str(i + 1), fill="white", font=PR._font(38), anchor="mm")
        d.text((x + 130, y + ch - 192), name, fill=(30, 32, 36), font=PR._font(44), anchor="lm")
        for k, t in enumerate(lines):
            d.text((x + 48, y + ch - 128 + 44 * k), t, fill=(92, 94, 98), font=PR._font(31), anchor="lm")
    d.text((70, im.height - 60), foot, fill=(92, 94, 98), font=PR._font(34), anchor="lm")
    im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    im.save(str(path))
    return str(path)


def example(key):
    size = {"tent": (9000, 9000), "aframe": (9000, 7000), "ger": (8000, 8000), "dome": (9000, 9000), "trad": (13000, 10000), "ell": (13000, 7000), "shed": (9000, 7000)}.get(key, (12000, 9000))
    return change(_spec(L=float(size[0]), B=float(size[1]), src="size"), {"shape": key})


def shapes_picture(path):
    cells = []
    for k in ORDER:
        S = example(k)
        name = "Майхан (дөрвөлжин суурь)" if k == "tent" else SHAPES[k][0]
        cells.append((scene(S, coarse=2 if S["cover"] == "tile" else 1), palette(S), name, [f"Налуу {_slope(S)}", f"Тохирох төмөр: {COVERS[S['cover']][0]}"]))
    return _board(path, "Дээврийн хэлбэрүүд", "Сонгох: \"12x10 dorvon naluu deeveriin tomor zur\" эсвэл \"3-r helbereer 12x10 deeveriin tomor zur\"", cells, 4)


SWATCH = {"h75": (120, 140, 126), "decra": (166, 72, 50), "c21": (58, 98, 130), "hc35": (96, 104, 112), "h60": (170, 176, 182), "tile": (140, 48, 40), "seam": (66, 78, 90), "shingle": (104, 84, 70), "clay": (190, 96, 58), "sand": (196, 200, 204)}
MATINFO = {"shingle": ["Хавтгай, цул банз дээр наана", "JARVIS хуваалтыг нь зурахгүй"], "clay": ["Хүнд, бат бөх дам нуруу шаардана", "JARVIS хуваалтыг нь зурахгүй"], "sand": ["Дулаалгатай, агуулах, үйлдвэрт", "\"sendvich havtangiin zurag zur\""]}


def swatch(key, s=None, place=None, W=2000.0, T=1750.0, a=math.radians(30)):
    """Материалын W x T хэсэг жинхэнэ профилиор, a налуугаар. s, place өгвөл тэр үзэгдэлд нэмнэ."""
    s, cs, sn = s or View(32.0, 30.0), math.cos(a), math.sin(a)
    at = place or (lambda x, t, n: (x, t * cs - n * sn, t * sn + n * cs))

    def run(line, t0, t1, n0=0.0, n1=0.0, flip=1):
        """Хөндлөн шугамыг налуугийн дагуу сунгана. n0, n1: доод, дээд захын өргөлт."""
        for (x0, z0), (x1, z1) in sorted(zip(line, line[1:]), key=lambda e: e[0][0]):
            if x1 - x0 < 0.5 and abs(z1 - z0) < 0.5:
                continue
            m = (-(z1 - z0), 0.0, x1 - x0)
            nrm = (m[0], -m[2] * sn, m[2] * cs)
            if s.near(nrm) > 0:
                s.put("roof", s.tone(nrm), [at(x0, t0, z0 + n0), at(x1, t0, z1 + n0), at(x1, t1, z1 + n1), at(x0, t1, z0 + n1)], False)
    if key == "shingle":
        for j in range(12):
            t0 = T * (11 - j) / 12
            for i in range(-1, 7):
                x0, x1 = max(0.0, (i + 0.5 * (j % 2)) * 333), min(W, (i + 1 + 0.5 * (j % 2)) * 333)
                if x1 - x0 > 5:
                    s.put("roof", str(2 + (i * 7 + j * 5) % 4), [at(x0, t0, 8), at(x1, t0, 8), at(x1, t0 + T / 12, 0), at(x0, t0 + T / 12, 0)])
        return s
    if key in ("tile", "clay", "decra"):
        pitch, step, h, lift = (1100 / 6, 350.0, 32.0, 22.0) if key == "tile" else (180.0, 367.0, 34.0, 30.0) if key == "decra" else (250.0, 350.0, 62.0, 34.0)
        n = int(W / pitch * 10)
        line = [(W * k / n, h * (0.5 - 0.5 * math.cos(2 * math.pi * W * k / n / pitch))) for k in range(n + 1)]
        for j in range(math.ceil(T / step - 0.05) - 1, -1, -1):
            end = min(T, (j + 1) * step)
            run(line, j * step, end, lift, 0.0)
            for (x0, z0), (x1, z1) in zip(line, line[1:]):          # үеийн босоо ирмэг
                s.put("roof", "1", [at(x0, j * step, z0 - 4), at(x1, j * step, z1 - 4), at(x1, j * step, z1 + lift), at(x0, j * step, z0 + lift)], False)
            for (x0, z0), (x1, z1) in zip(line, line[1:]):
                s.mark(at(x0, j * step, z0 + lift), at(x1, j * step, z1 + lift))
            if key == "clay":
                for i in range(1, int(W / pitch)):
                    s.mark(at(i * pitch, j * step, lift), at(i * pitch, (j + 1) * step, 0), "M-3D-SEAM")
        if key == "decra":                                  # чулуун ширхэг
            import random
            rnd = random.Random(4)
            for _ in range(int(W * T / 9000)):
                x, t = rnd.uniform(0, W - 14), rnd.uniform(0, T)
                n = _at(line, x) + lift * (1 - (t % step) / step) + 1
                s.mark(at(x, t, n), at(x + 13, t, n), "M-3D-SEAM")
        return s
    if key == "seam":
        line = []
        for i in range(int(W / 482) + 1):
            x = (20 if place is None else 0) + i * 482.0
            line += [(x, 0), (x, 34), (x + 12, 34), (x + 12, 0)]
        line = [p for p in line if p[0] <= W]
        line += [(W, 0)] if line[-1][0] < W - 1 else []
        if len(line) % 4 == 2 and line[-1][1]:
            line.append((W, 0))
    elif key == "sand":
        th = 100.0
        s.put("gold", "f", [at(0, 0, -th), at(W, 0, -th), at(W, 0, 0), at(0, 0, 0)]), s.put("gold", "s", [at(W, 0, -th), at(W, T, -th), at(W, T, 0), at(W, 0, 0)])
        line = [(0, 0)]
        for x in (60, 393, 727, 1060, 1393, 1727):
            line += [(x, 0), (x + 16, 38), (x + 44, 38), (x + 60, 0)]
        line.append((W, 0))
    else:
        line = _prof({"cover": key}, 0, W)
    run(line, 0, T)
    for t in (0, T):
        for (x0, z0), (x1, z1) in zip(line, line[1:]):
            s.mark(at(x0, t, z0), at(x1, t, z1))
    for x, z in line:
        s.mark(at(x, 0, z), at(x, T, z), "M-3D-SEAM")
    return s


def materials_picture(path):
    cells = []
    for k in GALLERY:
        c = COVERS.get(k)
        info = MATINFO.get(k) or [f"Нэг ваар 1335x415, ажлын 1260x367 мм", "Налуу 12°-аас, 6.7 кг/м²"] if k == "decra" else MATINFO.get(k) or [f"Нийт {c[2]}, ажлын {c[3]}, өндөр {c[4]} мм", f"Налуу {c[8]}°-аас, урт {c[7] / 1000:g} м хүртэл"]
        cells.append((swatch(k), palette(None, SWATCH[k]), (c[0] if k != "decra" else "Декра (ган, чулуун ширхэг)") if c else OTHERS[k], info))
    return _board(path, "Дээврийн материал", "Сонгох: \"12x10 hoyor naluu deeveriin tomor zur, falts\" эсвэл \"6-r material 12x10 deeveriin tomor zur\"", cells, 5)


def cover_words(text, has):
    """Байшингийн планд бичих хучилтын түлхүүр: "deeveriig dekra bolgo". Нэрлээгүй бол None."""
    return changes(text, has).get("cover")


def cover_name(key):
    """Хучилтын нэр, танихгүй түлхүүр бол None."""
    return COVERS[key][0] if key in COVERS else OTHERS.get(key)


def for_plan(got):
    """Каталогоос сонгосноос айлын планд орох хэсэг: ({"shape", "cover"}, планд ороогүй хэлбэр эсвэл None)."""
    shape = {"tent": "hip"}.get(got.get("shape"), got.get("shape"))
    out = {"cover": got["cover"]} if got.get("cover") else {}
    if shape in ("gable", "hip"):
        out["shape"] = shape
    return out, shape if shape and "shape" not in out else None


def listing(what):
    if what == "shape":
        return "\n".join(f"{i}. {'Майхан (дөрвөлжин суурь)' if k == 'tent' else SHAPES[k][0]}" for i, k in enumerate(ORDER, 1)) + "\nСонгох: \"12x10 dorvon naluu deeveriin tomor zur\", \"7-r helbereer 9x7 deeveriin tomor zur\". Материал: \"deeveriin material haruul\"."
    return "\n".join(f"{i}. {COVERS[k][0] if k in COVERS else OTHERS[k]}" for i, k in enumerate(GALLERY, 1)) + "\nСонгох: \"12x10 hoyor naluu deeveriin tomor zur, falts\". 1-7-ийн хуудасны хуваалт, эсгүүрийг зурна. Хэлбэр: \"deeveriin helber haruul\"."
