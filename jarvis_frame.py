"""JARVIS: "Метал каркас байшин" чадвар. Дурын хэмжээ, 1-5 давхар, 7 загварын төмөр каркас: муруй булан, дугуй нүх, доод давхраасаа түрж гарсан давхар.

"14x10 3 davhar metal karkas baishin zur"                   → 3D, баганын план, давхар бүрийн каркасын план, огтлол, зангилаа, төмрийн түүвэр, Excel
"metal karkasiin zagvar haruul"                             → 7 загварын зураг; "4-r zagvaraar 16x12 metal karkas baishin zur"
"3 davhar bolgo", "tsuhuiltiig 2 m bolgo", "dugui nuhiig 5 bolgo", "g helbertei bolgo", "baganiig 200 bolgo"   → засвар
"karkasiin render hii", "modon ongolgootoi render hii"      → Blender рендер (blender/jarvis_frame.py)

Хөдөлгүүр нэг: загвар зөвхөн давхар бүрийн хүрээг (булан бүр нь радиустай олон өнцөгт) өгнө. Тэнхлэг, багана, дам нуруу, муруй захын дам нуруу, нүхний цагираг, холбоос
бүгд тэр хүрээнээс тооцогдоно. Зураг, 3D, рендер, түүвэр бүгд НЭГ элементийн жагсаалтаас (members) гарна.

Координат мм: x 0..L баруун тийш, y 0..B урдаас хойш, z 0 = 1-р давхрын шал. Профиль: IPE (EN 10365), UPN (EN 10365), квадрат хоолой (EN 10219).
Профилийг LOADS-ийн ачаалал, S355 гангаар ЗӨВХӨН нугалалт, хотойлт, баганын шахалтаар УРЬДЧИЛЖ сонгоно. Газар хөдлөлт, салхи, хажуугийн тогтворжилт, холбоос, суурийг
тооцоогүй: инженер заавал тооцож батална.
"""
import math
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_facade as F
import jarvis_iso as I
import jarvis_metal as M

HEALTH = [
    ("draw", "Метал каркас байшин, муруй булантай", "14x10 3 davhar metal karkas baishin zur", {"sheets": 9}),
    ("draw", "Метал каркас, Г хэлбэр", "18x14 2 davhar g helbertei metal karkas baishin zur", {"sheets": 8}),
    ("draw", "Метал каркас, дугуй байшин", "12x12 2 davhar dugui metal karkas baishin zur", {"sheets": 8}),
    ("draw", "Метал каркас, залруулга", ["14x10 3 davhar metal karkas baishin zur", "dugui helbertei bolgo", "dugui bish dorjoljin"], {"sheets": 9}),
    ("draw", "Метал каркас, олон команд нэг дор", "14x10 3 davhar metal karkas baishin zur\ndugui helbertei bolgo", {"sheets": 8}),
    ("draw", "Метал каркас, шилжсэн давхар", "16x9 3 davhar shiljsen davhartai metal karkas baishin zur", {"sheets": 9}),
    ("draw", "Метал каркас, ташуу", "20x15 4 davhar tashuu helbertei metal karkas baishin zur", {"sheets": 10}),
    ("draw", "Метал каркасын загварууд", "metal karkasiin zagvar haruul", {"files": "png"}),
    ("blender", "Метал каркасын рендер", "14x10 3 davhar metal karkas baishin render hii turgen", {"files": "png", "count": 2}),
]

NAME, WHAT, XLSX = "Метал каркас байшин", "Метал каркасын", "karkasiin_tuuver.xlsx"
# Урьдчилсан ачаалал, кПа: байнгын, ашиглалтын / цасны; итгэлцүүр. Фасад кН/м²
LOADS = {"floor": (3.5, 2.0), "roof": (2.0, 1.5), "gd": 1.35, "gl": 1.5, "wall": 1.0}
FY, E = 355.0, 210000.0
ENGINEER = "Профиль урьдчилсан. Даац, салхи, газар хөдлөлт, холбоос, суурийг инженер заавал тооцож батална."

# IPE: өндөр → (тавиур b, хана tw, тавиурын зузаан tf, кг/м, Wy см³, Iy см⁴)
IPE = {160: (82, 5.0, 7.4, 15.8, 109, 869), 180: (91, 5.3, 8.0, 18.8, 146, 1317), 200: (100, 5.6, 8.5, 22.4, 194, 1943), 220: (110, 5.9, 9.2, 26.2, 252, 2772), 240: (120, 6.2, 9.8, 30.7, 324, 3892),
       270: (135, 6.6, 10.2, 36.1, 429, 5790), 300: (150, 7.1, 10.7, 42.2, 557, 8356), 330: (160, 7.5, 11.5, 49.1, 713, 11770), 360: (170, 8.0, 12.7, 57.1, 904, 16270), 400: (180, 8.6, 13.5, 66.3, 1156, 23130),
       450: (190, 9.4, 14.6, 77.6, 1500, 33740), 500: (200, 10.2, 16.0, 90.7, 1928, 48200), 550: (210, 11.1, 17.2, 106.0, 2441, 67120), 600: (220, 12.0, 19.0, 122.0, 3069, 92080)}
UPN = {160: (65, 7.5, 10.5, 18.8, 116, 925), 180: (70, 8.0, 11.0, 22.0, 150, 1350), 200: (75, 8.5, 11.5, 25.3, 191, 1910), 220: (80, 9.0, 12.5, 29.4, 245, 2690), 240: (85, 9.5, 13.0, 33.2, 300, 3600),
       260: (90, 10.0, 14.0, 37.9, 371, 4820), 280: (95, 10.0, 15.0, 41.8, 448, 6280), 300: (100, 10.0, 16.0, 46.2, 535, 8030)}
SHS = ((120, 6), (140, 6), (150, 8), (160, 8), (180, 8), (200, 8), (200, 10), (250, 10), (300, 10), (300, 12))
ANGLE = (75, 6, 6.85)                  # тэгш булан L75x6

# Элементийн төрөл: марк, нэр, өнгө
ROLES = {
    "col": ("К", "Багана", (52, 92, 150)), "post": ("Т", "Захын тулаас", (92, 132, 186)), "main": ("ГД", "Гол дам нуруу", (196, 84, 48)), "cant": ("КД", "Консол дам нуруу", (222, 128, 44)),
    "sec": ("ТД", "Туслах дам нуруу", (120, 150, 120)), "edge": ("ЗД", "Захын дам нуруу", (150, 60, 90)), "ring": ("Ц", "Нүхний цагираг", (40, 140, 150)), "brace": ("Х", "Босоо холбоос", (110, 100, 160)),
    "plan": ("ХХ", "Хэвтээ холбоос", (150, 140, 180)),
}
KINDS = {  # загвар: нэр, тайлбар, үгс
    "curve": ("Муруй булантай", "Булан бүр нь муруй, дээд давхрууд нь түрж гарсан", ["муруй", "murui", "muruilag", "бөөрөнхий бул", "booronhii bul", "buurunhii bul", "дугуй бул", "dugui bul"]),
    "box": ("Шулуун булантай", "Тэгш өнцөгт, дугуй зүйлгүй, дээврийн цонхгүй", ["шулуун", "shuluun", "тэгш өнцөгт", "tegsh ontsogt", "tegsh untsugt", "дөрвөлж", "dorvolj", "durvulj", "dorwolj", "durwulj", "dorvlj", "dorjolj", "durjulj", "доржолж", "dorbolj", "tegsh ontsg", "минимал", "minimal"]),
    "oval": ("Зууван", "Хоёр үзүүр нь бүтэн хагас тойрог", ["зууван", "zuuvan", "эллипс", "ellips", "oval", "овал"]),
    "round": ("Дугуй", "Бүтэн тойрог план", ["дугуй байш", "dugui baish", "дугуй метал", "dugui metal", "дугуй карк", "dugui kark", "дугуй хэлб", "dugui helb", "дугуй төмөр", "dugui tomor", "dugui tumur", "цилиндр", "tsilindr", "тойрог", "toirog", "дугуй болг", "dugui bolg"]),
    "wedge": ("Ташуу", "Нэг тал нь ташуу огтлогдсон, булангууд нь муруй", ["ташуу", "tashuu", "трапец", "trapets", "гурвалж", "gurvalj"]),
    "ell": ("Г хэлбэр", "Хашаа руугаа харсан хоёр жигүүр, муруй булан", ["г хэлбэр", "g helber", "г-хэлбэр", "g-helber", "l helber"]),
    "shift": ("Шилжсэн давхар", "Давхар бүр ээлжлэн баруун, зүүн тийш түрж гарна", ["шилжс", "shiljs", "зөрсөн", "zorson", "zursun", "зөрүү", "zoruu", "давхцсан хайрцаг", "davhtssan hairtsag"]),
}
ORDER = tuple(KINDS)
SQUARE = ("box", "shift")              # дөрвөлжин загвар: өөрөө хэлээгүй бол дээврийн дугуй цонхгүй, шатны нүх нь тэгш өнцөгт
CLADS = {"wood": ("байгалийн модон зурвас", ["модон", "modon", "мод!", "mod!", "шинэс", "shines"]), "dark": ("бараан модон зурвас", ["бараан", "baraan", "хар мод", "har mod", "термо", "termo"]),
         "white": ("цагаан зурвас", ["цагаан", "tsagaan"]), "grey": ("саарал метал зурвас", ["саарал", "saaral"])}

METALW = ["метал", "metal", "төмөр", "төмр", "tomor", "tomr", "tumur", "tumr", "ган!", "gan!", "steel"]
FRAMEW = ["каркас", "karkas", "карказ", "karkaz", "karks", "karcas", "frame!"]
RAMW = ["рам!", "ram!", "рамтай", "ramtai", "рамны", "ramnii"]
HOUSEW = ["байшин", "baishin", "baishn", "хаус", "haus", "house", "вилл", "villa", "vill"]
SHOWW = ["харуул", "haruul", "үзүүл", "uzuul", "сонголт", "songolt", "жагсаалт", "jagsaalt", "ямар загвар", "yamar zagvar"]
STYLEW = ["загвар", "zagvar", "хэлбэр", "helber", "төрөл", "төрл", "torol", "torl", "turul", "turl", "дизайн", "dizain", "design"]
RENDERW = ["рендер", "render", "rendr", "rendar", "фото", "foto"]
NOT = ["агуулах", "aguulah", "ангар", "angar", "сэндвич", "sendvich", "sendwich", "sandwich", "сип!", "sip!", "хибрид", "hibrid", "hybrid", "модон карк", "modon kark", "modon karc", "интерьер", "interior", "оффис", "ofis", "offis", "office",
       "хавтан", "havtan", "дээврийн төм", "deevriin tom", "deeveriin tom", "sketchup", "скетчап", "аргачлал", "argachlal", "үнэ!", "une!", "мэдээ", "medee", "хай!", "hai!", "өрөөний", "oroonii", "uruunii"]
LIVEW = ["давхар", "davhar", "булан", "bulan", "радиус", "radius", "цухуй", "tsuhui", "түрж", "turj", "консол", "konsol", "нүх", "nuh", "багана", "bagana", "баганы", "baganii", "алхам", "alham", "дам нуруу", "dam nuruu", "өндөр", "ondor", "undur", "өндр", "undr", "ondr", "өнгөлгөө", "ongolgoo", "ungulguu"] + STYLEW
SEC, TOP = 1600.0, 150.0               # туслах дам нурууны хамгийн их алхам; шалны үе (дам нурууны дээд ирмэгээс шал хүртэл)
SCALES = (50, 75, 100, 125, 150, 200, 250, 300, 400)


SHAPEW = ["муруй", "murui", "дугуй", "dugui", "тойрог", "toirog", "өнцөгт", "ontsogt", "untsugt", "ontsg", "тэгш", "tegsh", "г!", "g!"] + [w for k in ("box", "oval", "wedge", "shift") for w in KINDS[k][2] if " " not in w]
SAIDW = SHAPEW + ["хэмжээ", "hemjee", "hemjeeg", "метр", "metr", "м!", "m!", "мм!", "mm!", "см!", "cm!", "sm!", "урт", "urt", "өргөн", "orgon", "urgun", "болго", "bolgo", "өөрчил", "oorchil", "uurchil", "соль", "soli", "нь!", "ni!", "энэ!", "ene!", "харин", "harin", "түүнийг", "байг", "baig", "байх", "baih", "хий", "hii"]
NEG = re.compile(r"([^\s,]+(?:\s+(?:хэлбэр|helber|булан|bulan|загвар|zagvar|байш|baish|зурвас|зурваст|мод|mod)\w*)?)\s+(?:биш|bish|бишээ|bishee|бус|bus)(?!\w)(?!\s+(?:уу|үү|юу|uu|yu)(?!\w)),?")


# ---------- Хүсэлт ----------
def _said(text):
    return re.sub(r"\s+", " ", M._tidy(text).replace("зураас", " ").replace("zuraas", " ")).strip()


def _norm(text):
    """Цэгцэлсэн бичвэр. "dugui bish dorvoljin" гэхийн "dugui"-г хасна: хүсээгүй зүйл нь сонголт болохгүй."""
    return re.sub(r"\s+", " ", NEG.sub(" ", _said(text))).strip()


def _only(t, has):
    """Үг бүр нь каркасын хэмжээ, хэлбэрийн тухай: "16x12 bolgo" тийм, "8x6 oroo bolgo", "tsonhiig dorvoljin bolgo" биш."""
    return all(re.fullmatch(r"\d[\dx.,]*(?:м|m|мм|mm)?", w) or has(w, SAIDW + LIVEW + FRAMEW + METALW + HOUSEW) for w in re.findall(r"[^\s,!?;:]+", t))


def about(t, has):
    """Метал каркас байшингийн тухай мөн үү."""
    return has(t, METALW) and (has(t, FRAMEW) or has(t, RAMW) and has(t, STYLEW) and has(t, HOUSEW)) and not has(t, NOT)


def request(text, has, live=False):
    """{"do": "draw" | "edit" | "show" | "render"} эсвэл None. live: сүүлд нь метал каркас зурсан."""
    t = _norm(text)
    size, ours = re.search(r"\d\s*x\s*\d", t), about(t, has)
    if ours and has(t, SHOWW) and has(t, STYLEW + SHOWW[4:]) and not size:
        return {"do": "show", "what": "frame"}
    if has(t, RENDERW) and not has(t, NOT):
        if ours or live and (has(t, FRAMEW + ["өнгөлгөө", "ongolgoo", "ungulguu", "гадна", "gadna"]) or len(t.split()) <= 3):
            only = "frame" if has(t, ["каркасын рендер", "karkasiin render", "karkasin render", "зөвхөн каркас", "zovhon karkas", "zuvhun karkas"]) else "house" if has(t, ["өнгөлгөө", "ongolgoo", "ungulguu", "гадна", "gadna"]) else "both"
            return {"do": "render", "what": only}
        return None
    fix = bool(NEG.search(_said(text)))                                   # "dugui bish dorvoljin": болго гэж хэлээгүй ч залруулга
    if live and (fix or has(t, M.EDIT) or kind_of(t, has)) and not has(t, NOT) and not has(t, M.TASK) and _only(t, has) and (size or {"kind"} & set(changes(text, has))):
        return {"do": "edit"}
    if live and not size and not has(t, NOT) and has(t, M.EDIT) and has(t, LIVEW + FRAMEW) and changes(t, has):
        return {"do": "render", "what": "house"} if set(changes(t, has)) == {"clad"} else {"do": "edit"}      # өнгөлгөө нь каркасын зурагт нөлөөлөхгүй
    if ours and has(t, M.EDIT) and not size and live:
        return {"do": "edit"} if changes(t, has) else None
    if ours and has(t, M.TASK) and (has(t, HOUSEW + ["каркасын", "karkasiin", "karkasin", "karkaziin", "3d"]) or kind_of(t, has)):
        return {"do": "draw"}
    return None


def kind_of(t, has):
    m = re.search(r"(?<![\dx.])([1-7])\s*-?\s*(?:р|r|dugaar|дугаар)\w*\s*(?:загвар|zagvar|хэлбэр|helber|төр|tor|tur|дизайн|dizain)", t)
    if m:
        return ORDER[int(m.group(1)) - 1]
    k = next((k for k in ORDER if has(t, KINDS[k][2])), None)
    return k or ("round" if re.search(r"(?<!\w)(?:дугуй|dugui)\s*(?:$|[,.!])", t) and not has(t, ["нүх", "nuh"]) else None)


def changes(text, has):
    """Хэлсэн сонголтууд: загвар, давхар, хэмжээ, радиус, цухуйлт, алхам, нүхний тоо ба голч, багана, дам нуруу, өнгөлгөө."""
    t, out = _norm(text), {}
    num = M.NUM
    k = kind_of(t, has)
    if not k and any(kind_of(_said(m.group(1)), has) in ("curve", "round", "oval") for m in NEG.finditer(_said(text))):
        k = "box"                                                          # "dugui bish" гээд өөрийг хэлээгүй: шулуун
    if k:
        out["kind"] = k
    m = re.search(num + "x" + num, t)
    if m:
        out["L"], out["B"] = M._mm(m.group(1), 200), M._mm(m.group(2), 200)
    m = re.search(r"(?<![\dx.])([1-9])\s*-?\s*(?:давхар|давхр|davhar|davhr|dawhar)", t)
    said = next((i for i, w in enumerate((("нэг", "neg"), ("хоёр", "hoyor", "hoer", "hoyr"), ("гурван", "gurvan"), ("дөрвөн", "dorvon", "durvun", "dorwon"), ("таван", "tavan")), 1)
                 if re.search(r"(?<!\w)(?:%s)\s+(?:давх|davh|dawh)" % "|".join(w), t)), None)
    if m or said:
        out["n"] = int(m.group(1)) if m else said

    def val(words, lo, hi, top=60):
        m = re.search(r"(?:%s)\w*\s*(?:нь|ni|r=|r)?\s*%s\s*(мм|mm|см|cm|sm|м|m)?(?![\w])" % ("|".join(words), num), t) or re.search(num + r"\s*(мм|mm|см|cm|sm|м|m)?(?:этр|etr)?\w*\s*(?:%s)" % "|".join(words), t)
        if not m:
            return None
        unit = m.group(2) or ""
        v = M._n(m.group(1)) * {"см": 10, "cm": 10, "sm": 10, "мм": 1, "mm": 1, "м": 1000, "m": 1000}[unit] if unit else M._mm(m.group(1), top)
        return v if lo <= v <= hi else None
    for key, words, lo, hi in (("r", ["радиус", "radius"], 0, 15000), ("over", ["цухуй", "tsuhui", "түрэлт", "turelt", "түрж гар", "turj gar", "консол", "konsol"], 0, 6000), ("step", ["алхам", "alham", "alkham"], 2500, 9000),
                               ("H", ["давхрын өндөр", "давхрын өндр", "davhriin ondor", "davhriin undur", "davhriin ondr", "davhriin undr", "өндөр", "ondor", "undur", "өндрийг", "ondriig", "undriig"], 2400, 7000)):
        v = val(words, lo, hi)
        if v is not None:
            out[key] = v
    if has(t, ["цухуйлтгүй", "tsuhuiltgui", "консолгүй", "konsolgui", "түрэлтгүй"]):
        out["over"] = 0.0
    if re.search(r"(?:нүх|nuh)\w*(?:гүй|gui)|(?:нүх|nuh)\w*\s*(?:хас|has)", t):
        out["holes"] = 0
    else:
        m = re.search(r"(?<![\dx.,])(\d{1,2})\s*(?:ш|sh|ширхэг|shirheg)?\s*(?:дугуй|dugui)?\s*(?:нүх|nuh)", t) or re.search(r"(?:нүх|nuh)\w*\s*(?:тоо\w*|too\w*)?\s*(\d{1,2})(?![\d.,]|\s*(?:м|m))", t)
        if m and int(m.group(1)) <= 12:
            out["holes"] = int(m.group(1))
        m = re.search(r"(?:нүх|nuh)\w*\s*(?:голч\w*|golch\w*|диаметр\w*|diametr\w*)?\s*" + num + r"\s*(?:м|m)(?![\w])", t) or re.search(num + r"\s*(?:м|m)\w*\s*(?:голч|golch|диаметр|diametr)", t)
        if m and 0.8 <= M._n(m.group(1)) <= 5:
            out["hd"] = M._n(m.group(1)) * 1000
    m = re.search(r"(?:багана|bagana|baganiig|баганыг|baganii|баганы)\w*\s*(\d{3})", t)
    if m and any(b == int(m.group(1)) for b, _ in SHS):
        out["col"] = int(m.group(1))
    m = re.search(r"(?:дам нуруу|dam nuruu|ipe)\w*\s*(?:ipe\s*)?(\d{3})", t)
    if m and int(m.group(1)) in IPE:
        out["main"] = int(m.group(1))
    if not has(t, ["шал!", "shal!"]):
        c = next((k for k in ("dark", "white", "grey", "wood") if has(t, CLADS[k][1])), None)
        if c:
            out["clad"] = c
    return out


def defaults(L, B, n, kind):
    small = min(L, B)
    r = {"curve": min(3000.0, small * 0.3), "wedge": min(2500.0, small * 0.25), "ell": min(2000.0, small * 0.18)}.get(kind, 0.0)
    return {"H": 3300.0, "r": round(r / 100) * 100.0, "over": round(min(1500.0 if n > 1 else 1000.0, small * 0.14) / 100) * 100.0, "step": 5000.0 if max(L, B) <= 24000 else 6000.0, "holes": 0 if kind in SQUARE else 4 if L * B > 90e6 else 3, "hd": 2400.0, "clad": "wood",
            "col": None, "main": None}


def parse(text, has):
    """Хэлсэн хэмжээ, загвараар spec. "ene plang ..." гэж хэмжээгүй хэлсэн бол None: зурсан планаас авна."""
    t, got, assumed = _norm(text), changes(text, has), []
    m = re.search(M.NUM + "x" + M.NUM + r"(?:x" + M.NUM + ")?", t)
    if not m and has(t, ["энэ", "ene!", "зурсан", "zursan", "план", "plan", "дээрх", "deerh"]):
        return None
    kind = got.get("kind") or "curve"
    one = re.search(r"(?<![\dx.,])(\d{1,2}(?:[.,]\d+)?)\s*(?:м|m|метр|metr)\w*(?!\w)", t) if kind == "round" and not m else None
    if one and 6 <= M._n(one.group(1)) <= 40:                       # "14 metr dugui": голч
        L = B = M._n(one.group(1)) * 1000
    elif m:
        L, B = (M._mm(m.group(i), 200) for i in (1, 2))
        if m.group(3) and "H" not in got and "n" not in got:        # 14x10x9: нийт өндөр
            total = M._mm(m.group(3), 60)
            got["n"] = max(1, round(total / 3300))
            got["H"] = total / got["n"]
    else:
        L, B = {"round": (12000.0, 12000.0), "ell": (18000.0, 14000.0), "shift": (16000.0, 9000.0)}.get(kind, (14000.0, 10000.0))
        assumed.append(f"хэмжээ {L / 1000:g}x{B / 1000:g} м")
    n = got.get("n") or 3
    if "n" not in got:
        assumed.append("3 давхар")
    if not got.get("kind"):
        assumed.append("муруй булантай загвар")
    S = dict(defaults(L, B, n, kind), L=L, B=B, n=n, kind=kind, src="size", set=sorted(got), assumed=assumed)
    S.update({k: v for k, v in got.items() if v is not None})
    return finish(S)


def from_plan(plan):
    """Зурсан байшингийн гадна хэмжээ, давхраар: шулуун, цухуйлтгүй каркас (Г хэлбэрийн план бол Г)."""
    L, B, n = plan["w"] * 1000.0, plan["d"] * 1000.0, len(plan["levels"])
    kind = "ell" if plan.get("form") == "ell" else "box"
    S = dict(defaults(L, B, n, kind), L=L, B=B, n=n, kind=kind, src="plan", set=[], assumed=["хэмжээ, давхрыг зурсан планаас"])
    S.update(H=plan.get("storey", 3.0) * 1000.0, over=0.0, r=0.0, holes=0)
    return finish(S)


def change(S, got):
    S = dict(S, note="" if set(got) & {"kind", "L", "B"} else S.get("note", ""))
    kept = {k: S[k] for k in S["set"] if k in S and k not in ("L", "B")}
    size = "L" in got and (got["L"], got["B"]) != (S["L"], S["B"])
    if size:
        S.update(L=got["L"], B=got["B"])
    if size or got.get("kind") and got["kind"] != S["kind"] or got.get("n") and got["n"] != S["n"]:        # загвар солиход хэлээгүй хэмжээс шинэ загварын ердийнхөөр
        base = defaults(S["L"], S["B"], got.get("n") or S["n"], got.get("kind") or S["kind"])
        if S["src"] == "plan":
            base.pop("H")
        S.update(base)
        S.update({k: v for k, v in kept.items() if k not in ("kind", "n") and not (k == "holes" and S["kind"] not in SQUARE and got.get("kind") in SQUARE)})
    S.update(got)
    S["set"] = sorted(set(S["set"]) | set(got))
    words = {"n": "давхар", "kind": "загвар", "L": "хэмжээ"}
    S["assumed"] = [a for a in S["assumed"] if not any(k in got and w in a for k, w in words.items())]
    return finish(S)


def finish(S):
    if S["kind"] == "round" and abs(S["L"] - S["B"]) > 1:                  # хэлсэн хэмжээг хэзээ ч өөрчлөхгүй
        S["kind"] = "oval"
        S["note"] = f"{S['L'] / 1000:g}x{S['B'] / 1000:g} м хэмжээг хадгалахын тулд зууван болголоо. Бүтэн тойрог бол хоёр тал нь тэнцүү байна, жишээ нь \"12x12 bolgo\"."
    elif S["kind"] == "oval" and abs(S["L"] - S["B"]) <= 1:
        S["kind"] = "round"
    small = min(S["L"], S["B"])
    S["r"] = min(S["r"], small * 0.45)
    return S


def limits(S):
    for v, lo, hi, name in ((S["L"], 6, 60, "урт"), (S["B"], 6, 40, "өргөн")):
        if not lo * 1000 <= v <= hi * 1000:
            return f"Байшингийн {name} {v / 1000:g} м байна. Метал каркасыг {lo}-{hi} м-т зурна."
    if S["n"] > 5:
        return f"{S['n']} давхар байна. Метал каркас байшинг 5 хүртэл давхарт зурна."
    if S["over"] > 3000:
        return f"Цухуйлт {S['over'] / 1000:g} м байна. Консолыг 3 м хүртэл зурна, түүнээс урт бол инженер ферм шийднэ."
    if min(S["L"], S["B"]) - 2 * S["over"] < 4000:
        return f"Цухуйлт {S['over'] / 1000:g} м үед 1-р давхар хэт нарийн үлдэнэ. Байшинг томруулах эсвэл цухуйлтыг багасгана."
    if S["kind"] == "ell" and min(S["L"], S["B"]) < 9000:
        return "Г хэлбэрт богино тал нь 9 м-ээс багагүй байх ёстой."
    if S["kind"] == "ell" and min(S["L"], S["B"]) * 0.5 - 2 * S["over"] < 3000:
        return f"Цухуйлт {S['over'] / 1000:g} м үед Г хэлбэрийн жигүүрийн 1-р давхар 3 м-ээс нарийн болно. Байшинг томруулах эсвэл цухуйлтыг багасгана."
    if model(S)["over"]:
        return "Энэ зай, цухуйлт, давхарт IPE 600 дам нуруу ч хүрэлцэхгүй. Баганын алхам эсвэл цухуйлтыг багасгана."
    return ""


# ---------- Хүрээ: олон өнцөгт, булан бүр радиустай, цагийн зүүний эсрэг ----------
def rect(x0, y0, x1, y1, r=0.0):
    return [(x0, y0, r), (x1, y0, r), (x1, y1, r), (x0, y1, r)]


def inset(o, d):
    """Хүрээг d-ээр дотогшлуулна. Гүдгэр булангийн радиус багасна, хотгорынх нэмэгдэнэ."""
    if abs(d) < 0.5:
        return list(o)
    n, lines = len(o), []
    for i in range(n):
        (x0, y0, _), (x1, y1, _) = o[i], o[(i + 1) % n]
        k = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / k, (x1 - x0) / k
        lines.append((x0 + nx * d, y0 + ny * d, (x1 - x0) / k, (y1 - y0) / k))
    out = []
    for i in range(n):
        (ax, ay, ux, uy), (bx, by, vx, vy) = lines[i - 1], lines[i]
        den = ux * vy - uy * vx
        t = ((bx - ax) * vy - (by - ay) * vx) / den
        r = o[i][2]
        out.append((ax + ux * t, ay + uy * t, max(0.0, r - d) if den > 0 else (r + d if r else 0.0)))
    return out


def path(o):
    """Хүрээ → [("line", p, q) | ("arc", төв, r, эхлэх өнцөг, эргэлт)] дараалсан."""
    n, cut = len(o), []
    for i in range(n):
        (px, py, _), (x, y, r), (qx, qy, _) = o[i - 1], o[i], o[(i + 1) % n]
        a, b = math.hypot(px - x, py - y), math.hypot(qx - x, qy - y)
        u, v = ((px - x) / a, (py - y) / a), ((qx - x) / b, (qy - y) / b)
        half = math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1]))) / 2
        t = min(r / math.tan(half), a / 2, b / 2) if r else 0.0
        r = t * math.tan(half)
        p, q = (x + u[0] * t, y + u[1] * t), (x + v[0] * t, y + v[1] * t)
        if r > 1:
            k = math.hypot(u[0] + v[0], u[1] + v[1])
            c = (x + (u[0] + v[0]) / k * r / math.sin(half), y + (u[1] + v[1]) / k * r / math.sin(half))
            a0, a1 = math.atan2(p[1] - c[1], p[0] - c[0]), math.atan2(q[1] - c[1], q[0] - c[0])
            cut.append((p, q, ("arc", c, r, a0, (a1 - a0 + math.pi) % (2 * math.pi) - math.pi)))
        else:
            cut.append(((x, y), (x, y), None))
    out = []
    for i in range(n):
        if cut[i][2]:
            out.append(cut[i][2])
        p, q = cut[i][1], cut[(i + 1) % n][0]
        if math.dist(p, q) > 5:
            out.append(("line", p, q))
    return out


def seg_pts(s, step=4.0):
    if s[0] == "line":
        return [s[1], s[2]]
    _, c, r, a0, w = s
    n = max(2, math.ceil(abs(math.degrees(w)) / step))
    return [(c[0] + r * math.cos(a0 + w * k / n), c[1] + r * math.sin(a0 + w * k / n)) for k in range(n + 1)]


def seg_len(s):
    return math.dist(s[1], s[2]) if s[0] == "line" else abs(s[4]) * s[2]


def ring_of(o, step=4.0):
    """Хүрээний нарийн олон өнцөгт (хаалттай, давхардсан цэггүй)."""
    out = []
    for s in path(o):
        for p in seg_pts(s, step):
            if not out or math.dist(p, out[-1]) > 1:
                out.append(p)
    return out[:-1] if math.dist(out[0], out[-1]) < 1 else out


def inside(p, ring):
    x, y, c = p[0], p[1], False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def off_edge(p, ring):
    """Хүрээ хүртэлх зай."""
    best = 1e12
    for a, b in zip(ring, ring[1:] + ring[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dy * t))
    return best


def spans(ring, axis, c):
    """x=c (axis 0) эсвэл y=c (axis 1) шулууны хүрээн доторх завсрууд, нөгөө координатаар."""
    hit = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a[axis] > c) != (b[axis] > c):
            hit.append(a[1 - axis] + (b[1 - axis] - a[1 - axis]) * (c - a[axis]) / (b[axis] - a[axis]))
    hit.sort()
    return [(u, v) for u, v in zip(hit[::2], hit[1::2]) if v - u > 1]


def outlines(S):
    """(давхар бүрийн хананы хүрээ [0..n-1], хучилт бүрийн хүрээ [1..n])."""
    L, B, r, ov, n, k = S["L"], S["B"], S["r"], S["over"], S["n"], S["kind"]
    if k == "shift":
        low = rect(ov, ov * 0.6, L - ov, B, r)
        odd, even, wide = rect(0, 0, L - ov, B, r), rect(ov, 0, L, B, r), rect(0, 0, L, B, r)
        st = [low] + [odd if j % 2 else even for j in range(1, n)]
        return st, [wide if n == 1 else odd] + [wide] * (n - 2) + [st[-1]] * (n > 1) if n > 1 else [wide]
    if k in ("oval", "round"):
        full = rect(0, 0, L, B, min(L, B) / 2)
    elif k == "wedge":
        full = [(0, 0, r), (L, 0, r), (L, B * 0.55, r), (0, B, r)]
    elif k == "ell":
        full = [(0, 0, r), (L, 0, r), (L, B * 0.5, r), (L * 0.5, B * 0.5, min(r, 1200.0)), (L * 0.5, B, r), (0, B, r)]
    else:
        full = rect(0, 0, L, B, r)
    low = inset(full, ov)
    st, slabs = [low] + [full] * (n - 1), [full] * n
    if k == "curve" and n >= 3:                       # зураг дээрх шиг дээд давхар нь нэг алхмаар ухарч дэнж үүсгэнэ
        xs = _even(ov + 400, L - ov - 400, S["step"])
        if len(xs) >= 4 and xs[-2] + max(ov, 600.0) < L - 1500:
            top = rect(0, 0, xs[-2] + max(ov, 600.0), B, r)
            st[-1] = slabs[-1] = top
    return st, slabs


def _even(a, b, step):
    n = max(1, math.ceil((b - a) / step - 0.02))
    return [a + (b - a) * k / n for k in range(n + 1)]


# ---------- Профиль ----------
def shs(b, t):
    """Квадрат хоолой: (кг/м, талбай см², инерцийн радиус мм). EN 10219 гадна радиус 2t (t ≤ 6), 2.5t."""
    ro = (2.0 if t <= 6 else 2.5) * t
    ri = ro - t
    A = 2 * t * (2 * b - 2 * t) - (4 - math.pi) * (ro * ro - ri * ri)
    return A * 7.85e-3, A / 100, math.sqrt((b * b + (b - 2 * t) ** 2) / 12) * 0.985


def kg(prof):
    k, *v = prof
    return {"IPE": lambda: IPE[v[0]][3], "UPN": lambda: UPN[v[0]][3], "SHS": lambda: shs(*v)[0], "L": lambda: ANGLE[2]}[k]()


def pname(prof):
    k, *v = prof
    return f"{k} {v[0]}" if k in ("IPE", "UPN") else f"□{v[0]}x{v[1]}" if k == "SHS" else f"L{v[0]}x{v[1]}"


def psize(prof):
    """Хүрээ хэмжээ (өргөн, өндөр)."""
    k, *v = prof
    return (IPE[v[0]][0], v[0]) if k == "IPE" else (UPN[v[0]][0], v[0]) if k == "UPN" else (v[0], v[0])


def _beam(table, M_, w_sls, L, cant=0.0, P=0.0, least=0):
    """Хамгийн хөнгөн профиль: M_ кН·м (тооцооны), w_sls кН/м, L мм. cant=1: консол, P кН үзүүрийн ачаа."""
    for h, v in table.items():
        if h < least or M_ * 1e6 / (v[4] * 1e3) > FY * 0.9:
            continue
        EI = E * v[5] * 1e4
        d = (w_sls * L ** 4 / 8 + P * 1e3 * L ** 3 / 3) / EI if cant else 5 * w_sls * L ** 4 / 384 / EI
        if d <= (L / 125 if cant else L / 250):
            return h, True
    return max(table), False


def _column(N, H):
    """N кН, H мм → квадрат хоолой. Уян хатны χ (муруй c, EN 1993-1-1 6.3.1), 60 % ачаалалт: моментын нөөц үлдээнэ."""
    for b, t in SHS:
        _, A, i = shs(b, t)
        lam = H / i / (math.pi * math.sqrt(E / FY))
        ph = 0.5 * (1 + 0.49 * (lam - 0.2) + lam * lam)
        chi = min(1.0, 1 / (ph + math.sqrt(max(0.0, ph * ph - lam * lam))))
        if N * 1e3 / (chi * A * 100 * FY) <= 0.6 and H / i <= 120:
            return (b, t), True
    return SHS[-1], False


# ---------- Каркас ----------
_CACHE = {}


def model(S):
    """Каркасын бүх элемент. {"members", "xs", "ys", "cols", "holes", "prof", "storeys", "slabs", "over", ...}."""
    key = tuple((k, S[k]) for k in ("L", "B", "n", "H", "r", "over", "step", "holes", "hd", "kind", "col", "main"))
    if key not in _CACHE:
        if len(_CACHE) > 12:
            _CACHE.clear()
        _CACHE[key] = _model(S)
    return _CACHE[key]


def _grid(S, ground):
    """Тэнхлэг: 1-р давхрын хүрээнээс. Муруй буланд багана хүрээн дотроо багтахаар дотогшилно."""
    xs, ys = [v[0] for v in ground], [v[1] for v in ground]
    rg = max(v[2] for v in ground)
    d = 150.0 + min(900.0, 0.293 * rg)
    out = []
    for vals in (xs, ys):
        lo, hi = min(vals) + d, max(vals) - d
        if S["kind"] != "ell":                       # алхам 50 мм-ээр бүхэл, хоёр захад тэнцүү
            k = len(_even(lo, hi, S["step"])) - 1
            cut = (hi - lo) - k * math.floor((hi - lo) / k / 50 + 0.01) * 50
            lo, hi = lo + cut / 2, hi - cut / 2
        marks = [lo, hi]
        if S["kind"] == "ell":
            marks += [v - 150 for v in vals if lo + 1500 < v < hi - 1500]
        marks = sorted(set(round(v, 1) for v in marks))
        line = [marks[0]]
        for a, b in zip(marks, marks[1:]):
            line += _even(a, b, S["step"])[1:]
        out.append(line)
    return out


def _columns(xs, ys, ground):
    ring = ring_of(inset(ground, 149.0))
    got = [(x, y) for x in xs for y in ys if inside((x, y), ring)]
    ends = [(x, v) for x in xs for s in spans(ring, 0, x) for v in s] + [(v, y) for y in ys for s in spans(ring, 1, y) for v in s]
    wide = ring_of(inset(ground, 20.0))
    for p in ends:                                   # тэнхлэгийн төгсгөл: ойролцоо багана байхгүй бол захын багана, болж өгвөл тэнхлэгийн огтлолцолд
        p = next((q for q in ((x, y) for x in xs for y in ys) if math.dist(p, q) < 500 and inside(q, wide)), p)
        if all(math.dist(p, q) > 1500 for q in got):
            got.append(p)
    return sorted(((round(x, 1), round(y, 1)) for x, y in got), key=lambda p: (p[1], p[0]))


def _circle_cells(xs, ys, secs, ring, taken, R, low=500.0, edge=True):
    """Нүх багтах нүднүүд: [(R, төв, захын нүд эсэх)]. Гол дам нурууг огтлохгүй, төв нь туслах дам нурууны шугам дээр."""
    big = 1e9
    gx = ([-big] if edge else []) + xs + ([big] if edge else [])
    gy = ([-big] if edge else []) + ys + ([big] if edge else [])
    x_lo, x_hi, y_lo, y_hi = min(p[0] for p in ring), max(p[0] for p in ring), min(p[1] for p in ring), max(p[1] for p in ring)
    out = []
    for a, b in zip(gx, gx[1:]):
        for c, d in zip(gy, gy[1:]):
            x0, x1, y0, y1 = max(a, x_lo), min(b, x_hi), max(c, y_lo), min(d, y_hi)
            if x1 - x0 < 1000 or y1 - y0 < 1000:
                continue
            best = None
            for cy in [s for s in secs if y0 + 400 < s < y1 - 400] + [(y0 + y1) / 2]:
                for i in range(1, 12):
                    cx = x0 + (x1 - x0) * i / 12
                    if not inside((cx, cy), ring):
                        continue
                    free = min(cx - x0, x1 - cx, cy - y0, y1 - cy, off_edge((cx, cy), ring)) - 220
                    q = (min(R, free), cy in secs, -math.hypot(cx - (x0 + x1) / 2, cy - (y0 + y1) / 2))
                    if best is None or q > best[0]:
                        best = (q, (cx, cy))
            if best and best[0][0] >= low and all(math.dist(best[1], t[0]) > best[0][0] + t[1] + 300 for t in taken):
                out.append((round(best[0][0] / 50) * 50.0, best[1], a == -big or b == big or c == -big or d == big, (a, b, c, d)))
    return out


def _stair_box(xs, ys, secs, rings):
    """Дөрвөлжин шатны нүх: гол дам нурууны алхам дотор, 2 туслах дам нурууны хооронд, ойролцоогоор 4x2.4 м. (x0, y0, x1, y1) эсвэл None."""
    rows, out = sorted(set(secs) | set(ys)), []
    mid = ((xs[0] + xs[-1]) / 2, ys[0] + (ys[-1] - ys[0]) * 0.62)
    for a, b in zip(xs, xs[1:]):
        x = b if b - a < 4900 else a + 4000
        for i, c in enumerate(rows):
            for d in rows[i + 1:]:
                if not 1500 <= d - c <= 3300 or any(c + 1 < y < d - 1 for y in ys) or not all(inside(p, r) and off_edge(p, r) > 90 for r in rings for p in ((a, c), (x, c), (a, d), (x, d), (a, (c + d) / 2), (x, (c + d) / 2))):
                    continue
                out.append(((min(x - a, 3500) < 3000, d - c < 1900, round(abs(d - c - 2400), -2), math.dist(((a + x) / 2, (c + d) / 2), mid)), (a, c, x, d)))
    return min(out)[1] if out else None


def _model(S):
    n, H = S["n"], S["H"]
    storeys, slabs = outlines(S)
    rings = [ring_of(o) for o in storeys]
    srings = [None] + [ring_of(o) for o in slabs]
    xs, ys = _grid(S, storeys[0])
    cols = _columns(xs, ys, storeys[0])
    reach = {}
    for p in cols:
        k = 1
        while k < n and inside(p, rings[k]):
            k += 1
        reach[p] = k
    lv = [k * H for k in range(n + 1)]                          # шалны түвшин
    # туслах дам нурууны шугам (y): тэнхлэг хооронд, мөн захын консол хэсэгт
    secs = []
    lo, hi = min(p[1] for r in srings[1:] for p in r), max(p[1] for r in srings[1:] for p in r)
    marks = [lo] + ys + [hi]
    for i, (a, b) in enumerate(zip(marks, marks[1:])):
        q = _even(a, b, SEC)
        secs += q[1:-1]
    # ----- нүх -----
    holes, stair = {k: [] for k in range(1, n + 1)}, None
    R = S["hd"] / 2
    box = _stair_box(xs, ys, secs, [rings[0]] + srings[1:]) if n > 1 and S["kind"] in SQUARE else None
    if n > 1 and S["kind"] not in SQUARE:                        # шатны дугуй нүх: бүх хучилтад нэг дор, доод давхрын дотор
        low = ring_of(inset(storeys[0], 100))
        c = [q for q in _circle_cells(xs, ys, secs, low, [], 1300.0, 900.0, False) if all(inside(q[1], r) and off_edge(q[1], r) > q[0] + 250 for r in srings[1:])]
        if c:
            mid = ((xs[0] + xs[-1]) / 2, ys[0] + (ys[-1] - ys[0]) * 0.62)
            stair = min(c, key=lambda q: (-q[0], math.dist(q[1], mid)))
            for k in range(1, n):
                holes[k].append((stair[1], stair[0], "stair"))
    if S["holes"]:
        took = []
        cells = _circle_cells(xs, ys, secs, srings[n], [], R)
        if stair and inside(stair[1], srings[n]):                # дээврийн гэрэл шатны яг дээр
            took.append((stair[1], min(R, stair[0])))
            cells = [q for q in cells if q[3] != stair[3]]
        while cells and len(took) < S["holes"]:                  # бие биеэсээ аль болох хол, томыг нь түрүүлж
            q = max(cells, key=lambda q: (q[0] >= 700, min([math.dist(q[1], t[0]) for t in took] or [q[0]]) + q[0] * 2))
            cells.remove(q)
            if all(math.dist(q[1], t[0]) > q[0] + t[1] + 300 for t in took):
                took.append((q[1], q[0]))
        holes[n] = [(c, r, "sky") for c, r in took]
    # ----- босоо элемент -----
    raw = []                                                     # (төрөл, давхар, цэгүүд 3D, урт, радиус, нэмэлт)

    def add(role, k, pts, length=None, r=0.0, **kw):
        raw.append(dict(role=role, level=k, pts=pts, len=length or sum(math.dist(a, b) for a, b in zip(pts, pts[1:])), r=r, **kw))
    posts = {}
    for j in range(1, n):
        got = []
        ring = ring_of(inset(storeys[j], 110))
        for x in xs:
            got += [(x, v) for s in spans(ring, 0, x) for v in s]
        for y in ys:
            got += [(v, y) for s in spans(ring, 1, y) for v in s]
        keep = []
        for p in got:
            if all(math.dist(p, c) > 1000 for c in cols if reach[c] > j) and all(math.dist(p, q) > 900 for q in keep):
                keep.append(p)
        posts[j] = keep
    # ----- дам нуруу -----
    near = 30.0
    for k in range(1, n + 1):
        ring, z = srings[k], lv[k] - TOP
        here = [p for p in cols if reach[p] >= k]
        for x in xs:                                             # y чиглэлийн гол дам нуруу: баганаас багана
            for a, b in spans(ring, 0, x):
                sup = sorted(p[1] for p in here if abs(p[0] - x) < near and a - 1 < p[1] < b + 1)
                ts = [a] + sup + [b]
                for i, (u, v) in enumerate(zip(ts, ts[1:])):
                    if v - u > 60:
                        end = i in (0, len(ts) - 2)
                        tip = [w for w in ((u,) if i == 0 else ()) + ((v,) if i == len(ts) - 2 else ())]
                        add("cant" if end and sup else "main", k, [(x, u, z), (x, v, z)], ends=["edge" if w in tip else "col" for w in (u, v)], axis=0)
        cross = [(x, s) for x in xs for s in spans(ring, 0, x)]
        for y in ys:                                             # x чиглэл: багана, огтлолцсон дам нуруунд
            for a, b in spans(ring, 1, y):
                sup = {round(p[0], 1): "col" for p in here if abs(p[1] - y) < near and a - 1 < p[0] < b + 1}
                for x, s in cross:
                    if a < x < b and s[0] < y < s[1]:
                        sup.setdefault(round(x, 1), "beam")
                q = sorted(sup)
                ts = [a] + q + [b]
                for i, (u, v) in enumerate(zip(ts, ts[1:])):
                    if v - u > 60:
                        ends = ["edge" if i == 0 else sup[u], "edge" if i == len(ts) - 2 else sup[v]]
                        add("cant" if "edge" in ends and "col" in ends else "main", k, [(u, y, z), (v, y, z)], ends=ends, axis=1)
        # туслах дам нуруу: x чиглэлд, нүхийг тойрно
        hs = holes[k]
        for y in secs:
            for a, b in spans(ring, 1, y):
                cut = [a] + [x for x, s in cross if a < x < b and s[0] < y < s[1]] + [b]
                for i, (u, v) in enumerate(zip(cut, cut[1:])):
                    if box and k < n and box[1] + 1 < y < box[3] - 1 and abs(u - box[0]) < 1:      # шатны нүх: хажуугийн дам нуруунаас эхэлнэ
                        if v - box[2] > 250:
                            add("sec", k, [(box[2], y, z), (v, y, z)], ends=["beam", "edge" if i == len(cut) - 2 else "beam"], axis=1)
                        continue
                    parts = [(u, v, "edge" if i == 0 else "beam", "edge" if i == len(cut) - 2 else "beam")]
                    for (cx, cy), r, _ in hs:
                        if abs(y - cy) < r - 60:
                            w = math.sqrt(r * r - (y - cy) ** 2)
                            parts = [q for p in parts for q in (((p[0], cx - w, p[2], "ring"), (cx + w, p[1], "ring", p[3])) if p[0] < cx < p[1] else (p,))]
                    for u0, v0, e0, e1 in parts:
                        if v0 - u0 > 250:
                            add("sec", k, [(u0, y, z), (v0, y, z)], ends=[e0, e1], axis=1)
        if box and k < n and all(abs(box[2] - x) > 1 for x in xs):
            add("sec", k, [(box[2], box[1], z), (box[2], box[3], z)], ends=["beam", "beam"], axis=0)
        for (cx, cy), r, _ in hs:                                # цагираг ба түүний тулгуур
            add("ring", k, [(cx + r * math.cos(i * math.pi / 24), cy + r * math.sin(i * math.pi / 24), z) for i in range(49)], 2 * math.pi * r, r, c=(cx, cy))
            hold = [p for p in raw if p["role"] == "sec" and p["level"] == k and "ring" in p["ends"] and any(abs(math.dist(q[:2], (cx, cy)) - r) < 2 for q in p["pts"])]
            if len(hold) < 2:
                a = max([x for x, s in cross if x < cx and s[0] < cy < s[1]] + [u for u, _ in spans(ring, 1, cy) if u < cx], default=None)
                b = min([x for x, s in cross if x > cx and s[0] < cy < s[1]] + [v for _, v in spans(ring, 1, cy) if v > cx], default=None)
                for u, v in ((a, cx - r), (cx + r, b)):
                    if u is not None and v is not None and v - u > 100:
                        add("sec", k, [(u, cy, z), (v, cy, z)], ends=["ring", "beam"], axis=1)
            rows = [q for q in secs if any(a < cx < b for a, b in spans(ring, 1, q))] + [q for q in ys if any(a < cx < b for a, b in spans(ring, 1, q))]
            side = spans(ring, 0, cx)
            up = min([q for q in rows if q >= cy + r + 40] + [v for _, v in side if v > cy], default=None)
            dn = max([q for q in rows if q <= cy - r - 40] + [u for u, _ in side if u < cy], default=None)
            for u, v in ((dn, cy - r), (cy + r, up)):
                if u is not None and v is not None and v - u > 100:
                    add("sec", k, [(cx, u, z), (cx, v, z)], ends=["ring", "beam"], axis=0)
        # захын дам нуруу: шулуун ба муруй хэсэг, тэнхлэгийн үзүүрт хуваана
        tips = [(x, v) for x in xs for s in spans(ring, 0, x) for v in s] + [(v, y) for y in ys for s in spans(ring, 1, y) for v in s]
        for s in path(slabs[k - 1]):
            T = seg_len(s)
            ts = [0.0, T]
            for p in tips:
                if s[0] == "line":
                    u = ((p[0] - s[1][0]) * (s[2][0] - s[1][0]) + (p[1] - s[1][1]) * (s[2][1] - s[1][1])) / T
                    d = math.hypot(s[1][0] + (s[2][0] - s[1][0]) * u / T - p[0], s[1][1] + (s[2][1] - s[1][1]) * u / T - p[1])
                else:
                    _, c, r, a0, w = s
                    a = ((math.atan2(p[1] - c[1], p[0] - c[0]) - a0) * (1 if w > 0 else -1)) % (2 * math.pi)
                    u, d = a * r, abs(math.dist(p, c) - r)
                if d < 12 and 300 < u < T - 300:
                    ts.append(u)
            ts = M._apart(ts)
            for u, v in zip(ts, ts[1:]):
                if v - u < 150:                                 # гагнаасаар дүүрэх завсар
                    continue
                if s[0] == "line":
                    q = [(s[1][0] + (s[2][0] - s[1][0]) * w / T, s[1][1] + (s[2][1] - s[1][1]) * w / T, z) for w in (u, v)]
                    add("edge", k, q, ends=["edge", "edge"])
                else:
                    part = ("arc", s[1], s[2], s[3] + s[4] * u / T, s[4] * (v - u) / T)
                    add("edge", k, [(x, y, z) for x, y in seg_pts(part, 5.0)], v - u, s[2], ends=["edge", "edge"], arc=part)
    def stub(m):                                                 # богино завсар: дам нуруу биш, хавтангаар холбоно. Дундуур нь өөр элемент тулсан бол үлдээнэ
        if m["role"] not in ("main", "cant", "sec") or m["len"] - 200 * sum(e == "col" for e in m["ends"]) - 60 > 120:
            return False
        ends = [m["pts"][0], m["pts"][-1]]
        return not any(q is not m and _near(p, ends) < 60 and min(math.dist(p, e) for e in ends) > 60 for q in raw if q["level"] == m["level"] for p in (q["pts"][0], q["pts"][-1]))
    raw = [m for m in raw if not stub(m)]
    # ----- профиль сонголт -----
    gd, gl = LOADS["gd"], LOADS["gl"]
    qu, qs = LOADS["floor"][0] * gd + LOADS["floor"][1] * gl, sum(LOADS["floor"])                         # кПа; дээврийнх үүнээс бага
    bay = max([b - a for a, b in zip(xs, xs[1:])] + [b - a for a, b in zip(ys, ys[1:])])
    bad = False
    need_main, need_sec, need_edge = 160, 160, 160
    for m in raw:
        L = m["len"]
        if m["role"] == "main":
            w = bay if m["axis"] == 0 else SEC
            h, ok = _beam(IPE, qu * w * (L / 1000) ** 2 / 8 / 1000, qs * w / 1000, L)
            need_main = max(need_main, h)
        elif m["role"] == "cant":
            a, w = L / 1000, bay / 1000
            up = max(0, n - m["level"])
            P, Ps = (up * (qu * w * a / 2) + up * LOADS["wall"] * gd * H / 1000 * w, up * (qs * w * a / 2) + up * LOADS["wall"] * H / 1000 * w)
            h, ok = _beam(IPE, qu * w * a * a / 2 + P * a, qs * w, L, 1, Ps)
            need_main = max(need_main, h)
        elif m["role"] == "sec":
            h, ok = _beam(IPE, qu * SEC * (L / 1000) ** 2 / 8 / 1000, qs * SEC / 1000, L)
            need_sec = max(need_sec, h)
        elif m["role"] == "edge":
            w = 1.0
            h, ok = _beam(UPN, (qu * w + LOADS["wall"] * gd * H / 1000) * (L / 1000) ** 2 / 8 * (1.3 if m["r"] else 1.0), qs * w + LOADS["wall"] * H / 1000, L)
            need_edge = max(need_edge, h)
        else:
            continue
        bad |= not ok
    need_edge = max(need_edge, min(300, next((h for h in UPN if h >= need_sec), 300)))
    main = S["main"] or max(need_main, need_sec)
    area = [0.0] * len(cols)                                                                       # баганад ногдох талбай: 0.5 м тороор хамгийн ойрхонд нь
    xa, xb = min(p[0] for p in srings[1]), max(p[0] for p in srings[1])
    for i in range(int((xb - xa) / 500) + 1):
        for j in range(int((hi - lo) / 500) + 1):
            p = (xa + 500 * i + 250, lo + 500 * j + 250)
            if inside(p, srings[1]):
                area[min(range(len(cols)), key=lambda c: math.dist(p, cols[c]))] += 0.25
    N = max(area) * qu * n + max(area) ** 0.5 * 2 * LOADS["wall"] * gd * H / 1000 * (n - 1)
    (cb, ct), ok = _column(N, H)
    if cb < IPE[main][0]:                                       # дам нурууны тавиур баганаас өргөн байж болохгүй
        cb, ct = next(q for q in SHS if q[0] >= IPE[main][0])
    bad |= not ok
    if S["col"]:
        cb, ct = next(q for q in SHS if q[0] == S["col"])
    pb = (100, 5) if H <= 3800 else (120, 6)
    ring_h = next((h for h in UPN if h >= need_sec), 300)
    prof = {"col": ("SHS", cb, ct), "post": ("SHS",) + pb, "main": ("IPE", main), "cant": ("IPE", main), "sec": ("IPE", need_sec), "edge": ("UPN", need_edge), "ring": ("UPN", ring_h), "brace": ("SHS", 100, 5), "plan": ("L",) + ANGLE[:2]}
    # ----- багана, тулаас, холбоос (профиль мэдэгдсэний дараа) -----
    for p in cols:
        add("col", reach[p], [(p[0], p[1], 0.0), (p[0], p[1], lv[reach[p]] - TOP)], ends=[])
    for j, q in posts.items():
        for p in q:
            top = lv[j + 1] - TOP - main
            add("post", j + 1, [(p[0], p[1], lv[j] - TOP), (p[0], p[1], top)], ends=[])
    ties = _braces(cols, reach, xs, ys, n)
    for (p, q), up in ties:
        for j in range(up):
            a, b = (p, q) if j % 2 == 0 else (q, p)
            add("brace", j + 1, [(a[0], a[1], (lv[j] - TOP if j else 0.0) + 120), (b[0], b[1], lv[j + 1] - TOP - main - 60)], ends=["gus", "gus"])
    for k in range(1, n + 1):                                                                    # хэвтээ холбоос: булангийн нүднүүдэд
        cells = [((x0, y0), (x1, y1)) for x0, x1 in zip(xs, xs[1:]) for y0, y1 in zip(ys, ys[1:])]
        cells = [(p, q) for p, q in cells if all(any(math.dist(c, v) < near for c in cols if reach[c] >= k) for v in (p, q, (p[0], q[1]), (q[0], p[1]))) and not any(p[0] < c[0] < q[0] and p[1] < c[1] < q[1] for c, _, _ in holes[k] + ([(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), 0, "")] if box and k < n else []))]
        ends = sorted(cells, key=lambda c: (abs((c[0][0] + c[1][0]) / 2 - (xs[0] + xs[-1]) / 2), abs((c[0][1] + c[1][1]) / 2 - (ys[0] + ys[-1]) / 2)), reverse=True)[:4]
        for i, (p, q) in enumerate(sorted(ends)):
            a, b = (p, q) if i % 2 == 0 else ((p[0], q[1]), (q[0], p[1]))
            z = lv[k] - TOP - need_sec - 60
            add("plan", k, [(a[0], a[1], z), (b[0], b[1], z)], ends=["gus", "gus"])
    # ----- огтлох урт ба марк -----
    tw = IPE[main][1] / 2
    trim = {"col": cb / 2 + 10, "beam": tw + 10, "edge": UPN[need_edge][1] + 2, "ring": UPN[ring_h][1] + 2, "gus": 180.0}
    for m in raw:
        m["prof"] = prof[m["role"]]
        m["cut"] = m["len"] if m["role"] in ("edge", "ring", "col", "post") else m["len"] - sum(trim[e] for e in m["ends"])
        if m["role"] == "col":
            m["cut"] = m["len"] - 20 - 30                       # суурийн хавтан, зуурмаг
        elif m["role"] == "post":
            m["cut"] = m["len"] - 20
        m["cut"] = max(50.0, 5.0 * round(m["cut"] / 5))
    groups = {}
    for m in raw:
        groups.setdefault((m["role"], m["cut"], round(m["r"] / 10)), []).append(m)
    count = {}
    for key in sorted(groups, key=lambda q: (list(ROLES).index(q[0]), -q[1], q[2])):
        count[key[0]] = count.get(key[0], 0) + 1
        for m in groups[key]:
            m["mark"] = f"{ROLES[key[0]][0]}-{count[key[0]]}"
    area = [M._area(r) / 1e6 for r in srings[1:]]
    return {"members": raw, "xs": xs, "ys": ys, "cols": cols, "reach": reach, "posts": posts, "holes": holes, "prof": prof, "storeys": storeys, "slabs": slabs, "rings": rings, "srings": srings, "lv": lv, "secs": secs, "over": bad,
            "N": N, "bay": bay, "area": [abs(a) for a in area], "ties": ties, "stair": stair, "box": box, "need": need_main}


def _braces(cols, reach, xs, ys, n):
    """Чиглэл тус бүрт хоёр захын тэнхлэгт нэг хос багана: ((p, q), давхрын тоо)."""
    out = []
    for axis, lines in ((1, ys), (0, xs)):
        rows = []
        for c in lines:
            on = sorted((p for p in cols if abs(p[axis] - c) < 30), key=lambda p: p[1 - axis])
            pairs = [(p, q) for p, q in zip(on, on[1:]) if 1500 < math.dist(p, q) < 9000]
            if pairs:
                full = max(min(reach[p], reach[q]) for p, q in pairs)
                good = [pq for pq in pairs if min(reach[pq[0]], reach[pq[1]]) == full]
                rows.append((good[len(good) // 2], full))
        for r in ([rows[0], rows[-1]] if len(rows) > 1 else rows):
            if r not in out:
                out.append(r)
    return out


# ---------- Түүвэр ----------
def schedule(S):
    """Марк бүрийн мөр."""
    out = {}
    for m in model(S)["members"]:
        r = out.setdefault(m["mark"], {"mark": m["mark"], "role": m["role"], "name": ROLES[m["role"]][1], "prof": m["prof"], "len": m["cut"], "r": m["r"], "n": 0})
        r["n"] += 1
    rows = list(out.values())
    for r in rows:
        r["kg1"] = r["len"] / 1000 * kg(r["prof"])
        r["kg"] = r["kg1"] * r["n"]
    order = list(ROLES)
    return sorted(rows, key=lambda r: (order.index(r["role"]), int(r["mark"].split("-")[1])))


def bars(rows, stock=12000.0):
    """Профиль бүрийн захиалга: [(профиль, нийт урт м, 12 м саваа, жин кг, хаягдал %)]. Урт савааг сүүлийн багтах газарт (FFD)."""
    out = []
    for prof in sorted({r["prof"] for r in rows}, key=lambda p: (p[0], p[1:])):
        cuts = sorted((r["len"] for r in rows if r["prof"] == prof for _ in range(r["n"])), reverse=True)
        total, parts, bins = sum(cuts), [], []
        for v in cuts:
            while v > stock:                                    # 12 м-ээс урт: угсралтын залгаас
                parts.append(stock)
                v -= stock
            parts.append(v)
        for v in sorted(parts, reverse=True):
            i = next((i for i, b in enumerate(bins) if b + v + 5 <= stock + 5), None)
            if i is None:
                bins.append(v + 5)
            else:
                bins[i] += v + 5
        out.append((prof, total / 1000, len(bins), total / 1000 * kg(prof), 100 * (1 - total / (len(bins) * stock))))
    return out


def total(S, rows=None):
    rows = rows or schedule(S)
    w, a = sum(r["kg"] for r in rows), sum(model(S)["area"])
    return w, w / a


# ---------- Зураг: давхарга ----------
def _tones(c):
    return {"T": I._tone(c, 1.18), "F": c, "S": I._tone(c, 0.72)}


LAYERS = {"FR-EDGE": (7, 13, "Continuous", "Каркас 3D: ирмэг"), "FR-SLAB": (8, 13, "DASHED", "Хучилтын хүрээ"), "FR-BOLT": (1, 25, "Continuous", "Каркас: боолт, гагнуур"),
          "FR-WOOD": (34, 25, "Continuous", "Модон өнгөлгөө"), "FR-WOOL": (52, 18, "Continuous", "Дулаалга"), "FR-CONC": (8, 25, "Continuous", "Бетон")}
COLORS = {"FR-EDGE": (40, 40, 44), "FR-SLAB": (140, 140, 140), "FR-BOLT": (200, 30, 30), "FR-WOOD": (170, 110, 55), "FR-WOOL": (205, 170, 70), "FR-CONC": (130, 130, 126)}
for _k, (_a, _n, _c) in ROLES.items():
    LAYERS[f"FR-{_k.upper()}"] = (5, 35 if _k in ("col", "main", "cant", "edge") else 25, "Continuous", "Каркас: " + _n.lower())
    COLORS[f"FR-{_k.upper()}"] = tuple(int(v * 0.85) for v in _c)
    for _f, _v in _tones(_c).items():
        LAYERS[f"FR-3D-{_k.upper()}-{_f}"] = (8, 0, "Continuous", "Каркас 3D: өнгө")
        COLORS[f"FR-3D-{_k.upper()}-{_f}"] = _v


def lay(role):
    return "FR-" + role.upper()


# ---------- 3D ----------
def scene(S, turn=32.0, tilt=28.0, cut=2600.0, coarse=False):
    """Каркасын аксонометр: элемент бүр жинхэнэ хүрээ хэмжээтэй. Урд зүүн дээрээс."""
    G, s = model(S), I.Scene(turn, tilt)
    a, b = math.radians(turn), math.radians(tilt)
    D = (-math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))

    def flip(p):
        return (p[0], S["B"] - p[1], p[2])
    items = []
    for m in G["members"]:
        w, h = psize(m["prof"])
        pts = [flip(p) for p in m["pts"]]
        if len(pts) > 2 and coarse:
            pts = pts[::2] if len(pts) % 2 else pts[::2] + pts[-1:]
        layer = "FR-3D-" + m["role"].upper()
        for p, q in zip(pts, pts[1:]):
            L = math.dist(p, q)
            n = max(1, math.ceil(L / cut))
            u = tuple((q[i] - p[i]) / L for i in range(3))
            if abs(u[2]) > 0.95:                                     # босоо
                ax, ay, dz = (w / 2, 0, 0), (0, w / 2, 0), 0.0
            else:
                k = math.hypot(u[0], u[1])
                ax = (-u[1] / k * w / 2, u[0] / k * w / 2, 0.0)
                ay = tuple(h / 2 * v for v in (-u[2] * u[0] / k, -u[2] * u[1] / k, k))
                dz = -h / 2 if m["role"] not in ("brace", "plan") else 0.0
            for i in range(n):
                e = [tuple(p[j] + (q[j] - p[j]) * t / n + (dz if j == 2 else 0.0) for j in range(3)) for t in (i, i + 1)]
                items.append((sum((e[0][j] + e[1][j]) / 2 * D[j] for j in range(3)), layer, e, ax, ay, len(pts) == 2))
    items.sort(key=lambda t: t[0])

    def dot(u):
        return sum(u[j] * D[j] for j in range(3))
    for _, layer, (p, q), ax, ay, sharp in items:
        lines = []
        for n1, n2 in ((ax, ay), (ay, ax)):
            sg = 1.0 if dot(n1) > 0 else -1.0
            c = [tuple(e[j] + sg * n1[j] + t * n2[j] for j in range(3)) for e, t in ((p, -1), (q, -1), (q, 1), (p, 1))]
            nz, side = abs(n1[2]) / (math.sqrt(sum(v * v for v in n1)) or 1), abs(n1[0]) > abs(n1[1])
            s.faces.append((I._ccw([s.at(*v) for v in c]), f"{layer}-{'T' if nz > 0.7 else 'S' if side else 'F'}", False))
            lines += [(c[0], c[1]), (c[3], c[2])]
        for u, v in lines:
            s.stroke(u, v, "FR-EDGE")
    return s


def _visible(s):
    """Харагдах хэсгүүд: ([(олон өнцөгт, давхарга)], [(a, b)]). I.Scene.draw-тай ижил дүрэм, гэхдээ дэлгэцийн торонд хувааж хайдаг тул олон мянган нүүртэй каркаст хурдан."""
    cell, grid = 700.0, {}
    boxes = [I._bb(f[0]) for f in s.faces]

    def cells(b):
        return [(i, j) for i in range(int(b[0] // cell), int(b[2] // cell) + 1) for j in range(int(b[1] // cell), int(b[3] // cell) + 1)]
    for k, b in enumerate(boxes):
        for c in cells(b):
            grid.setdefault(c, []).append(k)

    def over(b, first):
        return [s.faces[k][0] for k in sorted({k for c in cells(b) for k in grid.get(c, ()) if k >= first}, reverse=True) if I._hits(b, boxes[k])]
    faces, lines = [], []
    for i, (poly, layer, _) in enumerate(s.faces):
        parts = [poly]
        for c in over(boxes[i], i + 1):
            parts = [q for p in parts for q in (I._minus(p, c) if I._hits(I._bb(p), I._bb(c)) else [p])]
            if not parts:
                break
        faces += [(p, layer) for p in parts]
    for a, b, first, _ in s.marks:
        segs = [(a, b)]
        for c in over(I._bb((a, b)), first):
            segs = [q for g in segs for q in I._seg_minus(g[0], g[1], c)]
            if not segs:
                break
        lines += segs
    # нэг шулуун дээрх залгаа хэсгүүдийг нэг шугам болгоно: AutoCAD-д объект цөөрнө
    rows = {}
    for a, b in lines:
        a, b = sorted((a, b))
        t = math.atan2(b[1] - a[1], b[0] - a[0])
        rows.setdefault((round(t, 3), round((a[1] * math.cos(t) - a[0] * math.sin(t)) / 3)), []).append((a, b))
    out = []
    for q in rows.values():
        q.sort()
        cur = q[0]
        for a, b in q[1:]:
            if math.dist(a, cur[1]) < 3 or cur[0] <= a <= cur[1]:
                cur = (cur[0], max(cur[1], b))
            else:
                out.append(cur)
                cur = (a, b)
        out.append(cur)
    return faces, out


def view_sheet(S, sc, x0, seen):
    B, G = PR.Builder(sc), model(S)
    for p, layer in seen[0]:
        if abs(M._area(p)) > B.h(0.35) ** 2:
            B.pl(layer, [(x0 + u, v) for u, v in p], True, (layer, "SOLID", 1))
    for a, b in seen[1]:
        if math.dist(a, b) > B.h(0.4):
            B.line("FR-EDGE", (x0 + a[0], a[1]), (x0 + b[0], b[1]))
    bb = PR._bbox(B.ops)
    M._title(B, "Каркасын 3D зураг", (bb[0] + bb[2]) / 2, bb[1] - B.h(12), 4.0)
    x, y = bb[2] + B.h(10), bb[3]
    w, per = total(S)
    rows = [("Хэмжээ", f"{S['L'] / 1000:g} x {S['B'] / 1000:g} м, {S['n']} давхар"), ("Давхрын өндөр", f"{S['H'] / 1000:g} м"), ("Загвар", KINDS[S["kind"]][0]), ("Цухуйлт", f"{S['over'] / 1000:g} м" if S["over"] else "үгүй"),
            ("Хучилтын талбай", f"{sum(G['area']):.0f} м²"), ("Төмрийн жин", f"{w / 1000:.1f} т, {per:.0f} кг/м²"), ("Багана", f"{len(G['cols'])} ш")]
    y = PR._table(B, x, y, "Үндсэн үзүүлэлт", [("Нэр", 34), ("Утга", 50)], rows, row_mm=6) - B.h(12)
    y = PR._table(B, x, y, "Элемент, профиль", [("Марк", 14), ("Нэр", 42), ("Профиль", 28)], [(ROLES[k][0], ROLES[k][1], pname(G["prof"][k])) for k in ROLES if any(m["role"] == k for m in G["members"])], row_mm=6) - B.h(8)
    for line in PR._wrap(ENGINEER, 48):
        B.text("A-ANNO-TABL", line, (x, y), 2.5, align="l")
        y -= B.h(4.6)
    return B


# ---------- План ----------
def _axes(B, S, P, lo, hi):
    G = model(S)
    (ax, ay), (bx, by) = lo, hi
    o = B.h(20)
    for i, x in enumerate(G["xs"]):
        B.line("A-GRID", P(x, ay - o), P(x, by + B.h(4)))
        PR._bubble(B, P(x, ay - o - B.h(4)), str(i + 1))
    for i, y in enumerate(G["ys"]):
        B.line("A-GRID", P(ax - o - B.h(10), y), P(bx + B.h(4), y))
        PR._bubble(B, P(ax - o - B.h(14), y), PR.AXIS_LETTERS[i % len(PR.AXIS_LETTERS)])
    F._chain(B, G["xs"], True, ay, ay - B.h(8), P)
    F._chain(B, {ax, bx}, True, ay, ay - B.h(15), P)
    F._chain(B, G["ys"], False, ax, ax - B.h(19), P)
    F._chain(B, {ay, by}, False, ax, ax - B.h(26), P)


def _outline(B, o, P, layer):
    for s in path(o):
        if s[0] == "line":
            B.line(layer, P(*s[1]), P(*s[2]))
        else:
            _, c, r, a0, w = s
            B.arc(layer, P(*c), r, *((a0, a0 + w) if w > 0 else (a0 + w, a0)))


def _strip(B, m, P):
    """Элемент планд: тавиурын өргөнтэй давхар шугам."""
    layer, w = lay(m["role"]), psize(m["prof"])[0] / 2
    if m["role"] == "ring":
        B.circle(layer, P(*m["c"]), m["r"]), B.circle(layer, P(*m["c"]), m["r"] + 2 * w)
    elif m.get("arc"):
        _, c, r, a0, s = m["arc"]
        for q in (r, r - 2 * w if s > 0 else r + 2 * w):
            B.arc(layer, P(*c), q, *((a0, a0 + s) if s > 0 else (a0 + s, a0)))
    else:
        (x0, y0, _), (x1, y1, _) = m["pts"][0], m["pts"][-1]
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / L * w, (x1 - x0) / L * w
        if m["role"] == "edge":                                # гадна ирмэг нь хүрээ дээр
            B.line(layer, P(x0, y0), P(x1, y1)), B.line(layer, P(x0 + 2 * nx, y0 + 2 * ny), P(x1 + 2 * nx, y1 + 2 * ny))
        elif m["role"] == "plan":
            B.line(layer, P(x0, y0), P(x1, y1))
        else:
            B.line(layer, P(x0 + nx, y0 + ny), P(x1 + nx, y1 + ny)), B.line(layer, P(x0 - nx, y0 - ny), P(x1 - nx, y1 - ny))


def _tag(B, m, P):
    """Марк: элементийн дундуур, багтахгүй бол дагуу нь шилжүүлнэ."""
    pts = m["pts"]
    if m["role"] == "ring":
        c, r = m["c"], m["r"]
        return B.tag(f"{m['mark']} Ø{2 * r:.0f}", P(c[0], c[1]), 2.2, [P(c[0], c[1] + r * k) for k in (0.4, -0.4, 0.7, -0.7)])
    if len(pts) > 2:
        c, q = m["arc"][1], pts[len(pts) // 2]
        out, sg = [], 1 if m["arc"][4] > 0 else -1
        for p in (q, pts[len(pts) // 4], pts[3 * len(pts) // 4]):
            k = sg / max(1.0, math.dist(c, p[:2]))
            ux, uy = (p[0] - c[0]) * k, (p[1] - c[1]) * k
            out.append((p[0] + ux * B.h(11.5), p[1] + uy * B.h(3.5)))
        return B.tag(f"{m['mark']} R{m['r']:.0f}", P(*out[0]), 2.2, [P(*p) for p in out[1:]])
    (x0, y0, _), (x1, y1, _) = pts
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    d = B.h(2.3) + psize(m["prof"])[0] / 2
    out = m["role"] == "edge"
    off = [(uy, -ux)] if out else [(-uy, ux), (uy, -ux)]
    wide = B.h(len(m["mark"]) * 0.75) if abs(uy) > 0.7 else 0.0
    cands = [(x0 + (x1 - x0) * t + n[0] * (d + wide), y0 + (y1 - y0) * t + n[1] * (d + wide)) for t in ((0.25, 0.75, 0.4, 0.6) if abs(uy) > 0.7 and not out else (0.5, 0.35, 0.65, 0.22, 0.78)) for n in off]
    return B.tag(m["mark"], P(*cands[0]), 2.2, [P(*c) for c in cands[1:]])


def plan_sheet(S, k, sc, x0):
    """k = 0: баганын байрлал, k ≥ 1: k-р хучилтын каркас."""
    B, G = PR.Builder(sc), model(S)
    ring = G["srings"][k] if k else G["rings"][0]
    lo, hi = (min(p[0] for p in ring), min(p[1] for p in ring)), (max(p[0] for p in ring), max(p[1] for p in ring))

    def P(x, y):
        return (x0 + x, y)
    _axes(B, S, P, lo, hi)
    cb = G["prof"]["col"][1] / 2
    if k == 0:
        _outline(B, G["storeys"][0], P, "FR-CONC")
        for x, y in G["cols"]:
            B.pl(lay("col"), [P(*p) for p in PR._rect(x - cb, y - cb, x + cb, y + cb)], True, (lay("col"), "SOLID", 1))
            B.pl("FR-CONC", [P(*p) for p in PR._rect(x - cb - 100, y - cb - 100, x + cb + 100, y + cb + 100)])
        for (p, q), _ in G["ties"]:
            B.line(lay("brace"), P(*p), P(*q))
        for m in [m for m in G["members"] if m["role"] == "col"]:
            x, y = m["pts"][0][:2]
            B.tag(m["mark"], P(x + cb + B.h(4.5), y + cb + B.h(3)), 2.2, [P(x - cb - B.h(4.5), y + cb + B.h(3)), P(x + cb + B.h(4.5), y - cb - B.h(3))])
        for m in [m for m in G["members"] if m["role"] == "brace" and m["level"] == 1]:
            _tag(B, m, P)
        title = "Баганын байрлал, ±0.000"
        notes = [f"Багана {pname(G['prof']['col'])}, {len(G['cols'])} ш. Суурийн хавтан {2 * cb + 200:.0f}x{2 * cb + 200:.0f}x20, 4 анкер M24 (жишиг).",
                 f"Баганын суурьд ирэх тооцооны ачаа ойролцоогоор {G['N']:.0f} кН хүртэл. Суурийг хөрсний дүгнэлтээр инженер тооцно.", "Нил ягаан шугам: босоо холбоостой алхам (Х)."]
    else:
        ms = [m for m in G["members"] if m["level"] == k and m["role"] in ("main", "cant", "sec", "edge", "ring", "plan")]
        for m in ms:
            _strip(B, m, P)
        for x, y in G["cols"]:
            if G["reach"][(x, y)] >= k:
                B.pl(lay("col"), [P(*p) for p in PR._rect(x - cb, y - cb, x + cb, y + cb)], True, (lay("col"), "SOLID", 1))
        pb = G["prof"]["post"][1] / 2
        for x, y in G["posts"].get(k, []):                      # энэ хучилт дээр зогсох тулаас
            B.pl(lay("post"), [P(*p) for p in PR._rect(x - pb, y - pb, x + pb, y + pb)], True, (lay("post"), "SOLID", 1))
        if k > 1 or S["over"]:
            _outline(B, G["storeys"][k - 1], P, "FR-SLAB")
        open_ = G["box"] if k < S["n"] else None
        if open_:                                               # шатны нүх: диагональ, хэмжээ
            a, c, b, d = open_
            B.line("FR-SLAB", P(a, c), P(b, d)), B.line("FR-SLAB", P(a, d), P(b, c))
            for i, line in enumerate(("Шатны нүх", f"{b - a:.0f}x{d - c:.0f}")):
                B.text("A-ANNO-TABL", line, P(a + (b - a) * 0.5, c + (d - c) * 0.72 - B.h(3.4) * i), 2.2)
        order = ("ring", "edge", "main", "cant", "sec", "plan")
        for m in sorted(ms, key=lambda m: order.index(m["role"])):
            _tag(B, m, P)
        roof = k == S["n"]
        title = f"{'Дээврийн' if roof else f'{k + 1}-р давхрын шалны'} каркас, {F._fmt(G['lv'][k])}"
        used = [r for r in ("main", "sec", "edge", "ring", "plan") if any(m["role"] == r for m in ms)]
        notes = [", ".join(f"{ROLES[r][0]}{', КД' if r == 'main' else ''}: {pname(G['prof'][r])}" for r in used) + ".", f"Дам нурууны дээд ирмэг {F._fmt(G['lv'][k] - TOP)}." + (" Захын муруйг үйлдвэрт R радиусаар нугална." if any(m.get("arc") for m in ms) else ""),
                 "Дугуй нүх: " + ("дээврийн гэрэл." if roof else "шат.") if G["holes"][k] else f"Шатны нүх {open_[2] - open_[0]:.0f}x{open_[3] - open_[1]:.0f} мм, тэгш өнцөгт." if open_ else "Нүхгүй.", "Багтаагүй маркийг түүврийн хүснэгтээс урт, профилиор нь олно."]
    mx = x0 + (lo[0] + hi[0]) / 2
    M._title(B, title, mx, hi[1] + B.h(12), 4.0)
    y = lo[1] - B.h(33)
    for s in notes:
        B.text("A-ANNO-TABL", s, (x0 + lo[0], y), 2.5, align="l")
        y -= B.h(4.8)
    return B


# ---------- Огтлол ----------
def _ibeam(B, x, z, prof, layer, side=1):
    """Огтлогдсон IPE эсвэл UPN, (x, z) = дээд ирмэгийн төв."""
    h = prof[1]
    b, tw, tf = (IPE if prof[0] == "IPE" else UPN)[h][:3]
    if prof[0] == "IPE":
        q = [(-b / 2, 0), (b / 2, 0), (b / 2, -tf), (tw / 2, -tf), (tw / 2, tf - h), (b / 2, tf - h), (b / 2, -h), (-b / 2, -h), (-b / 2, tf - h), (-tw / 2, tf - h), (-tw / 2, -tf), (-b / 2, -tf)]
    else:
        q = [(0, 0), (b, 0), (b, -tf), (tw, -tf), (tw, tf - h), (b, tf - h), (b, -h), (0, -h)]
    B.pl(layer, [(x + side * u, z + v) for u, v in q], True, (layer, "SOLID", 1))


def section_sheet(S, axis, sc, x0):
    """axis 0: x = дунд тэнхлэгээр (урдаас хойш), 1: y = тэнхлэгээр (уртааш). Огтлол дээрх элементүүд."""
    B, G = PR.Builder(sc), model(S)
    lines = G["xs"] if axis == 0 else G["ys"]
    i = max(range(len(lines)), key=lambda i: (sum(abs(p[axis] - lines[i]) < 30 for p in G["cols"]), -abs(i - (len(lines) - 1) / 2)))
    c, main = lines[i], G["prof"]["main"][1]
    lo, hi = min(spans(G["srings"][k], axis, c)[0][0] for k in range(1, S["n"] + 1) if spans(G["srings"][k], axis, c)), max(spans(G["srings"][k], axis, c)[-1][1] for k in range(1, S["n"] + 1) if spans(G["srings"][k], axis, c))

    def P(u, z):
        return (x0 + u, z)
    g0, g1 = spans(G["rings"][0], axis, c)[0][0], spans(G["rings"][0], axis, c)[-1][1]
    B.pl("FR-CONC", [P(*p) for p in PR._rect(g0 - 150, -300, g1 + 150, 0)], True, ("FR-CONC", "_USER_X", 0.9 * sc))
    B.line("FR-CONC", P(lo - 1500, -300), P(hi + 1500, -300))
    for k in range(1, S["n"] + 1):
        for a, b in spans(G["srings"][k], axis, c):
            B.pl("FR-SLAB", [P(*p) for p in PR._rect(a, G["lv"][k] - TOP, b, G["lv"][k])], True, ("FR-SLAB", "ANSI31", 0.6 * sc))
    axes = []
    for m in G["members"]:
        p, q, layer = m["pts"][0], m["pts"][-1], lay(m["role"])
        w, h = psize(m["prof"])
        flat = abs(p[axis] - c) < 30 and abs(q[axis] - c) < 30 and len(m["pts"]) == 2
        if m["role"] in ("col", "post") and flat:
            u = p[1 - axis]
            B.pl(layer, [P(*v) for v in PR._rect(u - w / 2, p[2], u + w / 2, q[2])], True, (layer, "SOLID", 1))
            if m["role"] == "col":
                axes.append(u)
                B.pl("FR-CONC", [P(*v) for v in PR._rect(u - 500, -1500, u + 500, -1100)], True, ("FR-CONC", "_USER_X", 0.9 * sc))
                B.pl("FR-CONC", [P(*v) for v in PR._rect(u - 200, -1100, u + 200, -300)])
        elif m["role"] == "brace" and flat:
            for d in (-w / 2, w / 2):
                B.line(layer, P(p[1 - axis], p[2] + d), P(q[1 - axis], q[2] + d))
        elif m["role"] in ("main", "cant", "sec") and flat:
            u, v = sorted((p[1 - axis], q[1 - axis]))
            B.pl(layer, [P(*r) for r in PR._rect(u, p[2] - h, v, p[2])])
            tf = IPE[h][2]
            B.line(layer, P(u, p[2] - tf), P(v, p[2] - tf)), B.line(layer, P(u, p[2] - h + tf), P(v, p[2] - h + tf))
        elif m["role"] in ("main", "cant", "sec") and min(p[axis], q[axis]) < c - 30 < c + 30 < max(p[axis], q[axis]) and abs(p[1 - axis] - q[1 - axis]) < 1:
            _ibeam(B, x0 + p[1 - axis], p[2], m["prof"], layer)
    for k in range(1, S["n"] + 1):
        for a, b in spans(G["srings"][k], axis, c):
            _ibeam(B, x0 + a, G["lv"][k] - TOP, G["prof"]["edge"], lay("edge"), 1), _ibeam(B, x0 + b, G["lv"][k] - TOP, G["prof"]["edge"], lay("edge"), -1)
    axes = M._apart(axes)
    zs = [-300.0, 0.0] + G["lv"][1:]
    F._chain(B, axes, True, -1500, -1500 - B.h(8), P)
    F._chain(B, {lo, hi} | set(axes[:1]) | set(axes[-1:]), True, -1500, -1500 - B.h(15), P)
    F._chain(B, zs, False, lo, lo - 1000 - B.h(8), P)
    for z in zs[1:]:
        PR._level(B, P(hi + 700, z), F._fmt(z))
    other = G["ys"] if axis == 0 else G["xs"]
    for u in axes:
        j = next((j for j, v in enumerate(other) if abs(v - u) < 30), None)
        B.line("A-GRID", P(u, -1500 - B.h(17)), P(u, G["lv"][-1] + B.h(4)))
        if j is not None:
            PR._bubble(B, P(u, -1500 - B.h(21)), PR.AXIS_LETTERS[j % len(PR.AXIS_LETTERS)] if axis == 0 else str(j + 1))
    name = str(i + 1) if axis == 0 else PR.AXIS_LETTERS[i % len(PR.AXIS_LETTERS)]
    M._title(B, f"Огтлол {'1-1' if axis == 0 else '2-2'}, {name} тэнхлэгээр", x0 + (lo + hi) / 2, G["lv"][-1] + B.h(12), 4.0)
    return B


# ---------- Зангилаа М 1:10 ----------
LEGEND = {1: "Багана", 2: "Гол дам нуруу, консол", 3: "Туслах дам нуруу", 4: "Захын дам нуруу, UPN", 5: "Нүхний цагираг, UPN нугалсан", 6: "Босоо холбоос", 7: "Суурийн хавтан 20 мм", 8: "Анкер M24, 4 ш",
          9: "Агшдаггүй зуурмаг 30 мм", 10: "Төгсгөлийн хавтан 20 мм", 11: "Боолт M20 (8.8)", 12: "Хөшүүн хавтан 12 мм", 13: "Косынка 12 мм", 14: "Бетон, арматуртай", 15: "Профиль төмөр + бетон шал",
          16: "Дулаалга, гадна талаар тасралтгүй", 17: "Салхины мембран", 18: "Модон рейк, агаарын зай", 19: "Босоо модон зурвас", 20: "Захын тулаас"}


class _Det(M._Det):
    def solid(self, layer, a, b, c, d):
        self.rect(layer, a, b, c, d, (layer, "SOLID", 1))

    def h_beam(self, layer, x0, x1, top, prof):
        """Хажуугаас харсан дам нуруу."""
        h = prof[1]
        tf = (IPE if prof[0] == "IPE" else UPN)[h][2]
        self.rect(layer, x0, top - h, x1, top)
        self.solid(layer, x0, top - tf, x1, top), self.solid(layer, x0, top - h, x1, top - h + tf)

    def cut(self, layer, x, top, prof, side=1):
        _ibeam(self.B, self.ox + x, self.oy + top, prof, layer, side)

    def tube(self, x, z0, z1, b, t, layer="FR-COL"):
        self.rect(layer, x - b / 2, z0, x + b / 2, z1)
        for d in (-b / 2 + t, b / 2 - t):
            self.line("A-ANNO-TEXT", (x + d, z0), (x + d, z1))

    def bolt(self, x, z, across=30):
        self.solid("FR-BOLT", x - across, z - 6, x + across, z + 6)

    def concrete(self, a, b, c, d):
        self.rect("FR-CONC", a, b, c, d, ("FR-CONC", "_USER_X", 9.0))


def _d_base(D):
    G = model(D.S)
    _, b, t = G["prof"]["col"]
    w = b / 2 + 100
    D.concrete(-w - 120, -480, w + 120, -50)
    D.rect("FR-WOOL", -w, -50, w, -20, ("FR-WOOL", "ANSI31", 3.0))
    D.solid("FR-COL", -w, -20, w, 0)
    D.tube(0, 0, 420, b, t)
    for s in (-1, 1):
        D.poly("FR-COL", [(s * b / 2, 0), (s * (w - 20), 0), (s * (w - 20), 30), (s * b / 2, 160)])
        x = s * (w - 45)
        D.solid("FR-BOLT", x - 12, -380, x + 12, 45), D.solid("FR-BOLT", x - 20, 0, x + 20, 20)
    D.dim(-w, w, (-480, -540))
    for n, at, z in ((1, (b / 2 - 4, 330), 330), (12, (w - 50, 40), 200), (7, (w - 5, -10), 90), (9, (w - 10, -35), -40), (8, (w - 45, -250), -170), (14, (w + 60, -400), -300)):
        D.call(n, at, (w + 260, z))


def _d_frame(D):
    G = model(D.S)
    _, b, t = G["prof"]["col"]
    main = G["prof"]["main"]
    h, tf = main[1], IPE[main[1]][2]
    D.tube(0, -h - 330, 300, b, t)
    for s in (-1, 1):
        a = s * (b / 2)
        D.solid("FR-CANT", min(a, a + s * 20), -h - 40, max(a, a + s * 20), 40)
        x0, x1 = sorted((a + s * 20, s * 560))
        D.h_beam("FR-CANT" if s > 0 else "FR-MAIN", x0, x1, 0, main)
        for z in (-tf - 45, -h / 2, -h + tf + 45):
            D.bolt(a + s * 12, z, 34)
    for z in (0, -h + tf):
        D.solid("FR-COL", -b / 2 + t, z - tf, b / 2 - t, z)
    D.note("консол", (420, 70)), D.note("алхам", (-420, 70))
    for n, at, z in ((1, (b / 2 - 3, 200), 260), (2, (520, -tf / 2), 130), (10, (b / 2 + 14, 20), 195), (12, (0, -tf / 2), 330), (11, (b / 2 + 40, -h + tf + 45), -h - 120)):
        D.call(n, at, (690, z))


def _d_sec(D):
    G = model(D.S)
    main, sec = G["prof"]["main"], G["prof"]["sec"]
    b, tw = IPE[main[1]][0], IPE[main[1]][1]
    D.cut("FR-MAIN", 0, 0, main)
    x = b / 2 + 12
    for s in (-1, 1):
        a, c = sorted((s * x, s * 480))
        D.h_beam("FR-SEC", a, c, 0, sec)
        a, c = sorted((s * tw / 2, s * (x + 90)))
        D.rect("FR-COL", a, -sec[1] + 28, c, -28)
        for z in (-sec[1] * 0.3, -sec[1] * 0.7):
            D.solid("FR-BOLT", s * (x + 45) - 11, z - 11, s * (x + 45) + 11, z + 11)
    for n, at, z in ((2, (0, -main[1] + 4), -main[1] - 130), (3, (450, -4), 90), (12, (x + 80, -40), 20), (11, (x + 45, -sec[1] * 0.7), -sec[1] - 40)):
        D.call(n, at, (600, z))
    D.dim(-sec[1], 0, (-480, -540), True)


def _d_edge(D):
    """Захын дам нуруу, тулаас, фасадын давхарга: дулаалга тасралтгүй. Зүүн тал нь гадна."""
    G = model(D.S)
    main, edge = G["prof"]["main"], G["prof"]["edge"]
    h, pb = main[1], G["prof"]["post"][1]
    D.h_beam("FR-CANT", 24, 620, 0, main)
    D.solid("FR-CANT", 10, -h, 24, 0)
    D.cut(lay("edge"), 0, 0, edge, -1)
    D.tube(24 + 50 + pb / 2, 20, 420, pb, G["prof"]["post"][2], "FR-POST"), D.solid("FR-POST", 40, 0, 110 + pb, 20)
    D.rect("FR-CONC", 90 + pb, 0, 620, 150, ("FR-CONC", "_USER_X", 7.0))
    e = -UPN[edge[1]][0]
    D.rect("FR-WOOL", e - 210, -h - 210, e - 10, 420, ("FR-WOOL", "ANSI31", 6.0))
    D.rect("FR-WOOL", e - 10, -h - 210, 620, -h - 10, ("FR-WOOL", "ANSI31", 6.0))
    D.line("M-SEAL", (e - 214, -h - 214), (e - 214, 420)), D.line("M-SEAL", (e - 214, -h - 214), (620, -h - 214))
    D.rect("FR-WOOD", e - 264, -h - 190, e - 216, 420)
    D.rect("FR-WOOD", e - 304, -h - 264, e - 264, 420, ("FR-WOOD", "SOLID", 1))
    D.rect("FR-WOOD", e - 264, -h - 264, 620, -h - 236, ("FR-WOOD", "SOLID", 1))
    for z in (180, -h - 100):
        D.bolt(e - 130, z, 120)
    D.note("гадна", (e - 390, 380)), D.note("дотор", (560, 380))
    for n, at, z in ((20, (70 + pb, 330), 330), (15, (560, 90), 200), (2, (600, -4), 80), (4, (e + 20, -edge[1] + 5), -60), (16, (300, -h - 100), -h - 60), (17, (400, -h - 214), -h - 160), (18, (e - 240, 60), -h - 380), (19, (500, -h - 250), -h - 270)):
        D.call(n, at, (760, z))


def _d_ring(D):
    """Нүхний цагираг, план."""
    G = model(D.S)
    ring, sec = G["prof"]["ring"], G["prof"]["sec"]
    b, w, R = UPN[ring[1]][0], IPE[sec[1]][0], 900.0
    a0, a1 = math.radians(128), math.radians(232)
    pts = [(R + r * math.cos(a), r * math.sin(a)) for r, seq in ((R, range(25)), (R + b, range(24, -1, -1))) for a in [a0 + (a1 - a0) * i / 24 for i in seq]]
    D.poly("FR-RING", pts)
    for r in (R + 9,):
        q = [(R + r * math.cos(a0 + (a1 - a0) * i / 24), r * math.sin(a0 + (a1 - a0) * i / 24)) for i in range(25)]
        D.poly("FR-RING", q, None, False)
    D.rect("FR-SEC", -520, -w / 2, -b - 12, w / 2)
    D.line("FR-SEC", (-520, -3), (-b - 12, -3)), D.line("FR-SEC", (-520, 3), (-b - 12, 3))
    D.solid("FR-COL", -b - 105, 3, -9, 15)
    for x in (-b - 80, -b - 40):
        D.solid("FR-BOLT", x - 8, -22, x + 8, 34)
    D.note("нүх", (260, 0))
    D.note("цагираг 2 хагасаар ирж, талбай дээр гагнагдана", (-60, -800), 2.5)
    for n, at, z in ((5, (R + (R + b / 2) * math.cos(math.radians(150)), (R + b / 2) * math.sin(math.radians(150))), 420), (3, (-430, w / 2), 240), (12, (-b - 100, 9), 120), (11, (-b - 40, -22), -160)):
        D.call(n, at, (-680 if n == 3 else 330, z))


def _d_brace(D):
    G = model(D.S)
    _, b, t = G["prof"]["col"]
    main, br = G["prof"]["main"], G["prof"]["brace"][1]
    h = main[1]
    D.tube(0, -h - 520, 120, b, t)
    D.h_beam("FR-MAIN", b / 2 + 20, 620, 0, main), D.solid("FR-MAIN", b / 2, -h - 30, b / 2 + 20, 30)
    D.poly("FR-COL", [(b / 2, -h - 30), (b / 2 + 320, -h), (b / 2 + 320, -h - 80), (b / 2 + 130, -h - 330), (b / 2, -h - 330)])
    u = (math.cos(math.radians(-45)), math.sin(math.radians(-45)))
    p, q, n = (b / 2 + 110, -h - 110), (b / 2 + 470, -h - 470), (br / 2 * 0.7071, br / 2 * 0.7071)
    D.poly("FR-BRACE", [(p[0] - n[0], p[1] - n[1]), (q[0] - n[0], q[1] - n[1]), (q[0] + n[0], q[1] + n[1]), (p[0] + n[0], p[1] + n[1])])
    for k in (40, 110):
        c = (p[0] + u[0] * k, p[1] + u[1] * k)
        D.B.circle("FR-BOLT", D.p(c), 11)
    for n_, at, z in ((2, (560, -4), 80), (1, (b / 2 - 3, 80), 150), (13, (b / 2 + 290, -h - 60), -h - 40), (11, (p[0] + u[0] * 110, p[1] + u[1] * 110), -h - 150), (6, (q[0] - 60, q[1] + 60), -h - 330)):
        D.call(n_, at, (740, z))


def details(S):
    out = [("Багана, суурь", _d_base), ("Багана, дам нуруу, консол", _d_frame), ("Туслах дам нурууны холбоос", _d_sec), ("Захын дам нуруу, фасад", _d_edge)]
    if any(model(S)["holes"].values()):
        out.append(("Дугуй нүхний цагираг, план", _d_ring))
    return out + [("Босоо холбоос", _d_brace)]


def detail_sheets(S, x0):
    """М 1:10, хуудсанд 2: өндөр дам нуруутай ч багтана."""
    sc, ds, out = 10, details(S), []
    for g in range(0, len(ds), 2):
        B, used = PR.Builder(sc), set()
        for i, (name, fn) in enumerate(ds[g:g + 2]):
            C = PR.Builder(sc)
            fn(_Det(C, S))
            bb = PR._bbox(C.ops)
            D = _Det(B, S, x0 + (i + 0.5) * 1850 - (bb[0] + bb[2]) / 2, -(bb[3]))
            fn(D)
            used |= D.used
            M._title(B, f"{g + i + 1}. {name}  М 1:{sc}", x0 + (i + 0.5) * 1850, B.h(9), 3.5)
        lo = PR._bbox(B.ops)[1]
        names = sorted(used)
        half = math.ceil(len(names) / 2)
        for i, part in enumerate((names[:half], names[half:])):
            if part:
                PR._table(B, x0 + 150 + i * 1000, lo - 130, "Тайлбар", [("№", 10), ("Материал, элемент", 82)], [(str(n), LEGEND[n]) for n in part], row_mm=5.6)
        out.append(B)
        x0 += 3700 + 15000
    return out


# ---------- Хүснэгт ----------
def table_sheets(S, rows, x0):
    out, B, col, x = [], PR.Builder(1), 0, x0
    cols = [("Марк", 15), ("Нэр", 37), ("Профиль", 21), ("Урт", 15), ("R", 13), ("Тоо", 11), ("Жин, кг", 16)]
    lines = [(r["mark"], r["name"], pname(r["prof"]), f"{r['len']:.0f}", f"{r['r']:.0f}" if r["r"] else "", str(r["n"]), f"{r['kg']:.0f}") for r in rows]
    w, per = total(S, rows)
    lines.append(("Нийт", "", "", "", "", str(sum(r["n"] for r in rows)), f"{w:.0f}"))

    def flush():
        nonlocal B, col, x, x0
        out.append(B)
        x0 += 385 + 15000
        B, col, x = PR.Builder(1), 0, x0
    chunks = [lines[i:i + 36] for i in range(0, len(lines), 36)]
    for i, c in enumerate(chunks):
        if col > 1:
            flush()
        PR._table(B, x, 0.0, "Төмрийн түүвэр" + (f" ({i + 1}/{len(chunks)})" if len(chunks) > 1 else ""), cols, c, row_mm=5.6)
        x, col = x + 140, col + 1
    if col > 1:
        flush()
    y = PR._table(B, x, 0.0, "Захиалга, 12 м саваагаар", [("Профиль", 24), ("Урт, м", 20), ("Саваа, ш", 20), ("Жин, кг", 22), ("Үлдэгдэл", 20)],
                  [(pname(p), f"{a:.1f}", str(n), f"{k:.0f}", f"{e:.0f}%") for p, a, n, k, e in bars(rows)] + [("Нийт", "", "", f"{w:.0f}", "")], row_mm=6) - 10
    f, r = LOADS["floor"], LOADS["roof"]
    notes = ["Урт мм: холбоосын зай хассан огтлох урт. Муруй элементийн урт нь гадна ирмэгээр.", f"Нийт {w / 1000:.1f} т, хучилтын 1 м²-т {per:.0f} кг. Хавтан, боолт, гагнуурт дээр нь 6-8% нэмнэ.", "Саваанд хуваахад зүсэлт 5 мм. Нугалах үйлдвэр муруй хэсэгт 200-500 мм нэмэлт урт шаардаж болно.",
             f"Профилийг урьдчилж сонгосон ачаалал: шал {f[0]:g}+{f[1]:g} кПа, фасад {LOADS['wall']:g} кН/м², S355 (Q355B) ган. Дээвэр {r[0]:g}+{r[1]:g} кПа тул шалныхаар авсан.", "Тооцсон нь зөвхөн нугалалт, хотойлт, баганын шахалт.", ENGINEER,
             "Нийлүүлэгчид IPE, UPN байхгүй бол ижил Wx, Ix-тэй H, C профилиор солихыг инженер зөвшөөрнө.", "Зэврэлт, галаас хамгаалах бүрхүүлийг тусад нь тогтооно."]
    if S["assumed"]:
        notes.append("Хэлээгүй тул JARVIS сонгосон: " + ", ".join(S["assumed"]) + ".")
    for s in notes:
        for line in PR._wrap(s, 74):
            B.text("A-ANNO-TABL", line, (x, y), 2.5, align="l")
            y -= 4.5
        y -= 1.5
    out.append(B)
    return out


# ---------- Иж бүрдэл ----------
def build(S, project="", author="JARVIS"):
    PR.LAYERS.update(M.LAYERS), PR._COLORS.update(M.COLORS)
    PR.LAYERS.update(LAYERS), PR._COLORS.update(COLORS)
    rows, made, x0 = schedule(S), [], 0.0

    def fit(make):
        for sc in SCALES:
            B = make(sc, x0)
            b = M._box(B)
            if (b[2] - b[0]) / sc <= PR.VIEW[2] - PR.VIEW[0] - 4 and (b[3] - b[1]) / sc <= PR.VIEW[3] - PR.VIEW[1] - 4:
                break
        return B, sc

    def add(title, B, sc):
        nonlocal x0
        made.append((title, B, sc))
        x0 = max(PR._bbox(B.ops)[2], x0 + (PR.VIEW[2] - PR.VIEW[0]) * sc) + 15000 + (PR.VIEW[2] - PR.VIEW[0]) * sc / 2
    seen = _visible(scene(S))
    add("Каркасын 3D", *fit(lambda c, x: view_sheet(S, c, x, seen)))
    add("Баганын план", *fit(lambda c, x: plan_sheet(S, 0, c, x)))
    for k in range(1, S["n"] + 1):
        add("Дээврийн каркас" if k == S["n"] else f"{k + 1}-р давхрын каркас", *fit(lambda c, x: plan_sheet(S, k, c, x)))
    for a in (0, 1):
        add(f"Огтлол {a + 1}-{a + 1}", *fit(lambda c, x: section_sheet(S, a, c, x)))
    for name, make, sc in (("Зангилаа", lambda: detail_sheets(S, x0), 10), ("Төмрийн түүвэр", lambda: table_sheets(S, rows, x0), 1)):
        sheets_ = make()
        for i, B in enumerate(sheets_):
            add(name + (f" {i + 1}" if len(sheets_) > 1 else ""), B, sc)
    sheets, model_, bad = [], [], []
    for k, (title, B, sc) in enumerate(made):
        bb = M._box(B)
        info = {"project": project or title_of(S), "sheet_title": title, "scale": f"1:{sc}" if sc > 1 else "-", "sheet": f"{k + 1}/{len(made)}", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        sheets.append({"name": f"{k + 1:02d} {title}"[:31], "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), "sc": sc, "paper": PR.title_block(info), "bbox": bb, "ops": B.ops, "scale": info["scale"]})
        model_ += B.ops
        bad += PR.text_overlaps(B.ops)
    w, per = total(S, rows)
    res = {"model": model_, "sheets": sheets, "sc": made[0][2], "types": {}, "rgb": dict(M.COLORS, **COLORS), "describe": f"{len(sheets)} хуудас, {w / 1000:.1f} т төмөр", "metal": {"rows": rows}}
    res["checks"] = checks(S, rows) + [("warn" if bad else "pass", "Бичиг давхцаагүй", f"{len(bad)} бичиг ойрхон ({', '.join(bad[:3])})" if bad else "зөв")]
    return res


def title_of(S):
    return f"Метал каркас, {S['L'] / 1000:g}x{S['B'] / 1000:g} м, {S['n']} давхар"


def checks(S, rows):
    G = model(S)
    out = [("warn", "Конструкцийн тооцоо", "профиль урьдчилсан: инженер тооцож батална")]
    if S["main"] and S["main"] < G["need"]:
        out.append(("warn", "Дам нурууны хэмжээ", f"таны хэлсэн IPE {S['main']} урьдчилсан тооцооны IPE {G['need']}-аас бага"))
    loose = unsupported(S)
    out.append(("fail" if loose else "pass", "Дам нуруу бүр тулгууртай", f"{len(loose)} элемент тулгуургүй ({', '.join(m['mark'] for m in loose[:3])})" if loose else "бүгд багана, дам нуруунд тулсан"))
    hit = [h for k, hs in G["holes"].items() for h in hs for m in G["members"] if m["level"] == k and m["role"] in ("main", "cant") and _near(h[0], m["pts"]) < h[1] - 1]
    out.append(("fail" if hit else "pass", "Дугуй нүх гол дам нурууг огтлоогүй", f"{len(hit)} нүх огтолсон" if hit else "зөв"))
    if S["n"] > 1 and not G["stair"] and not G["box"]:
        out.append(("warn", "Шатны нүх", "гол дам нурууны хооронд багтсангүй: баганын алхмыг томруулна"))
    have = sum(m["cut"] / 1000 * kg(m["prof"]) for m in G["members"])
    same = abs(have - sum(r["kg"] for r in rows)) < 1
    out.append(("pass" if same else "fail", "Түүвэр зурагтай таарсан", f"{sum(r['n'] for r in rows)} элемент"))
    got = len(G["holes"][S["n"]])
    if S["holes"] and got < S["holes"]:
        out.append(("warn", "Дээврийн дугуй нүх", f"{S['holes']} хүссэнээс {got} нь гол дам нурууны хооронд багтсан"))
    return out


def _near(p, pts):
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    k = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / k)) if k else 0.0
    return math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dy * t)


def unsupported(S):
    """Аль нэг үзүүр нь багана, дам нуруу, цагираг дээр буугаагүй хэвтээ элементүүд. Захын дам нуруу нь консолын үзүүрт тулна."""
    G, out = model(S), []
    beams = {}
    for m in G["members"]:
        if m["role"] in ("main", "cant", "sec", "edge", "ring"):
            beams.setdefault(m["level"], []).append(m)
    for k, ms in beams.items():
        cols = [p for p in G["cols"] if G["reach"][p] >= k]
        for m in ms:
            if m["role"] in ("edge", "ring"):
                continue
            for p in (m["pts"][0], m["pts"][-1]):
                if any(math.dist(p[:2], c) < 60 for c in cols):
                    continue
                if not any(q is not m and min(_near(p, [a, b]) for a, b in zip(q["pts"], q["pts"][1:])) < 60 for q in ms):
                    out.append(m)
                    break
    return out


def describe(S, rows):
    G = model(S)
    w, per = total(S, rows)
    P = G["prof"]
    text = [f"{title_of(S)}. Загвар: {KINDS[S['kind']][0].lower()}.",
            f"Тэнхлэг {len(G['xs'])}x{len(G['ys'])}, {len(G['cols'])} багана {pname(P['col'])}, гол дам нуруу {pname(P['main'])}, туслах {pname(P['sec'])}, захын {pname(P['edge'])}.",
            f"Цухуйлт {S['over'] / 1000:g} м" + (f", булангийн радиус {S['r'] / 1000:g} м" if S["r"] else "") + (f", дээврийн дугуй нүх {len(G['holes'][S['n']])}" if G["holes"][S["n"]] else ", дээврийн цонхгүй") + (", шатны дугуй нүх давхар бүрд" if G["stair"] else f", шатны тэгш өнцөгт нүх {(G['box'][2] - G['box'][0]) / 1000:.1f}x{(G['box'][3] - G['box'][1]) / 1000:.1f} м" if G["box"] else "") + ".",
            f"Нийт {w / 1000:.1f} т төмөр, {per:.0f} кг/м²."]
    if S.get("note"):
        text.append("ℹ️ " + S["note"])
    if S["assumed"]:
        text.append("Хэлээгүй тул сонгосон: " + ", ".join(S["assumed"]) + ".")
    text.append("⚠️ " + ENGINEER)
    return "\n".join(text)


HELP = ("Өөрчлөх бол: \"16x12 bolgo\", \"dorvoljin bolgo\", \"2 davhar bolgo\", \"tsuhuiltiig 2 m bolgo\", \"bulangiin radius 2 m bolgo\", \"dugui nuhiig 5 bolgo\", \"g helbertei bolgo\", \"baganiin alham 4 m bolgo\". Өнгөт зураг: \"karkasiin render hii\", \"modon ongolgootoi render hii\".")
ASK = "Байшингийн хэмжээг хэлээрэй. Жишээ: \"14x10 3 davhar metal karkas baishin zur\"."


def write_xlsx(S, res, out):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb, rows = Workbook(), res["metal"]["rows"]
    ws = wb.active
    ws.title = "Түүвэр"

    def table(ws, head, lines):
        ws.append(head)
        for c in ws[ws.max_row]:
            c.font = Font(bold=True)
        for r in lines:
            ws.append(r)
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(10, min(48, max(len(str(c.value or "")) for c in col) + 2))
        ws.freeze_panes = "A2"
    table(ws, ["Марк", "Нэр", "Профиль", "Урт, мм", "Радиус, мм", "Тоо, ш", "Нэгж жин, кг", "Нийт жин, кг"], [])
    for i, r in enumerate(rows, 2):
        ws.append([r["mark"], r["name"], pname(r["prof"]), round(r["len"]), round(r["r"]) or None, r["n"], round(r["kg1"], 2), f"=F{i}*G{i}"])
    n = ws.max_row
    ws.append(["Нийт", "", "", "", "", f"=SUM(F2:F{n})", "", f"=SUM(H2:H{n})"])
    for c, w in zip("ABCDEFGH", (10, 24, 14, 11, 12, 9, 14, 14)):
        ws.column_dimensions[c].width = w
    table(wb.create_sheet("Захиалга 12 м"), ["Профиль", "Нийт урт, м", "12 м саваа, ш", "Жин, кг", "Үлдэгдэл, %"], [[pname(p), round(a, 1), k, round(g), round(e)] for p, a, k, g, e in bars(rows)])
    table(wb.create_sheet("Анхаарах"), ["Тайлбар"], [[ENGINEER], [f"Сонголтын ачаалал: шал {LOADS['floor'][0]}+{LOADS['floor'][1]} кПа, фасад {LOADS['wall']} кН/м², S355."], ["Хавтан, боолт, гагнуур ороогүй: 6-8% нэмнэ."]])
    wb.save(str(out))
    return out


# ---------- Каталог ----------
def example(kind):
    L, B = {"round": (12000.0, 12000.0), "ell": (17000.0, 14000.0), "shift": (15000.0, 9000.0), "oval": (16000.0, 9000.0), "wedge": (15000.0, 12000.0)}.get(kind, (14000.0, 10000.0))
    return finish(dict(defaults(L, B, 3, kind), L=L, B=B, n=3, kind=kind, src="size", set=[], assumed=[]))


class _Fast:
    """R._paint-д өгөх зураг: харагдах хэсгийг нь урьдчилан бодсон Scene."""
    def __init__(self, s):
        self.faces, self.lines = _visible(s)

    def draw(self, B, x0, y0):
        for p, layer in self.faces:
            B.pl(layer, [(x0 + u, y0 + v) for u, v in p], True)
        for a, b in self.lines:
            B.line("FR-EDGE", (x0 + a[0], y0 + a[1]), (x0 + b[0], y0 + b[1]))


def picture(out):
    import jarvis_roofing as R
    cells = []
    for k in ORDER:
        S = example(k)
        w, per = total(S)
        cells.append((_Fast(scene(S, coarse=True)), COLORS, KINDS[k][0], PR._wrap(KINDS[k][1], 44)[:2] + [f"Жишээ {S['L'] / 1000:g}x{S['B'] / 1000:g} м, {w / 1000:.0f} т төмөр"]))
    return R._board(out, "Метал каркас байшин: 7 загвар", "Зурах: \"14x10 3 davhar metal karkas baishin zur\" эсвэл \"4-r zagvaraar 12x12 metal karkas baishin zur\". Хэмжээ, давхар дурын.", cells, 4)


def listing():
    return "\n".join(f"{i}. {KINDS[k][0]}: {KINDS[k][1]}" for i, k in enumerate(ORDER, 1))


# ---------- Рендерт өгөх өгөгдөл ----------
def _windows(o, j, n, H):
    """Дээд давхрын цонх: [(s0, s1, z0, z1)] хүрээний дагуух уртаар (м), шалнаас. Том, хаалган өндөр, нарийн цонх ээлжилнэ."""
    out, s, i = [], 0.0, j
    top = min(H - 600, 2600.0)
    kinds = ((3000.0, 500.0), (1000.0, 0.0), (2200.0, 900.0), (350.0, 300.0))
    for q in path(o):
        L = seg_len(q)
        if q[0] == "line" and L > 1600:
            u = 700.0
            while True:
                w, sill = kinds[i % 4]
                if u + w > L - 600:
                    w, sill = next(((a, b) for a, b in kinds if u + a <= L - 600), (0.0, 0.0))
                    if not w:
                        break
                out.append((s + u, s + u + w, sill, top))
                u += w + 1300.0
                i += 1
        elif q[0] == "arc" and L > 7000:                    # дугуй, зууван: муруй хана өөрөө гол фасад
            k = int((L - 600) // 3300)
            for c in range(k):
                w, sill = ((2000.0, 500.0), (900.0, 0.0), (1500.0, 900.0))[(i + c) % 3]
                mid = s + L * (c + 0.5) / k
                out.append((mid - w / 2, mid + w / 2, sill, top))
            i += k
        elif q[0] == "arc" and L > 2500 and i % 2:
            out += [(s + L * k - 175, s + L * k + 175, 300.0, top) for k in (0.35, 0.65)]
        s += L
    return [[round(v / 1000, 3) for v in w] for w in out]


def scene3d(S):
    """blender/jarvis_frame.py-д өгөх JSON (метр)."""
    G = model(S)

    def m(p):
        return [round(v / 1000, 4) for v in p]
    ms = []
    for q in G["members"]:
        k, *v = q["prof"]
        t = IPE[v[0]] if k == "IPE" else UPN[v[0]] if k == "UPN" else None
        dims = [v[0], t[0], t[1], t[2]] if t else [v[0], v[0], v[1], v[1]]
        ms.append({"role": q["role"], "prof": k, "dims": m(dims), "pts": [m(p) for p in q["pts"]], "closed": q["role"] == "ring"})
    return {"L": S["L"] / 1000, "B": S["B"] / 1000, "n": S["n"], "H": S["H"] / 1000, "top": TOP / 1000, "clad": S["clad"], "kind": S["kind"], "members": ms, "cols": [m(c) for c in G["cols"]],
            "storeys": [[m(p) for p in ring_of(o, 3.0)] for o in G["storeys"]], "slabs": [[m(p) for p in ring_of(o, 3.0)] for o in G["slabs"]],
            "holes": [[[m(c), r / 1000, kind] for c, r, kind in G["holes"][k]] for k in range(1, S["n"] + 1)], "windows": [[]] + [_windows(G["storeys"][j], j, S["n"], S["H"]) for j in range(1, S["n"])] if S["n"] > 1 else [[]]}
