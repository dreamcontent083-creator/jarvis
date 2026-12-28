"""JARVIS: байшингийн барилгын технологи (хийц). Хана нь юугаар, яаж баригдахыг сонгоход план, 3D, зангилаа, тоо бүгд дагаж өөрчлөгдөнө.

6 хийц: хөнгөн блок, полистирол лего блок, СИП хавтан, модон каркас, ICF, цутгамал бетон. 7 дахь "Хибрид байшин" нь jarvis_hybrid (тусдаа чадвар).
"sip baishin zur 12x10"                 → айлын байшингийн ердийн иж бүрдэл, ханын зузаан нь тэр хийцээр (plan["tech"] = {"kind": "sip"})
"icf hiitsiin zurag garga"              → зурсан планаас хийцийн тусдаа зураг: 3D, үе давхарга, ханын угсралт, зангилаа, материалын тоо
"12x10 2 davhar modon karkas hiitsiin zurag zur" → план байхгүй бол төлөвлөгчийн планаар
"hanaa hungun blok bolgo", "baishingiin hiits haruul"

Эх сурвалж: шаардлагат R 3.85 м²·°C/Вт (Улаанбаатар, 7000 °C·хоног, орон сууц) ба λ (Б нөхцөл): БНбД 25-01-20, хүснэгт 5, хавсралт Л
(eco.buildersasso.mn). Автоклавын блок D500 λ 0.147, 625x250: ISTKULT; полистирол бетон блок 600x300x200: productcenter.ru; СИП 1200 өргөн, 15+120+15: Hemsec (NBS);
ICF 1200x400, 100+150+100: NSAI IAB 07/0277; модон каркасны гадна дулаалга, салхивчтай өнгөлгөө: NRCan LEEP. OSB λ 0.13: Hemsec. Бусад зузаан нь JARVIS-ийн жишиг сонголт.

Мм. Ханын огтлол: x = 0 гадна гадаргуу, дотогш нэмэгдэнэ. Талын зураг: u гаднаас харсан хэвтээ, z = 0 нь 1-р давхрын шал.
"""
import functools
import math
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_facade as F
import jarvis_form as FM
import jarvis_iso as I
import jarvis_metal as M

HEALTH = [
    ("draw", "Хийц: хөнгөн блок", "12x10 1 davhar hungun blok hiitsiin zurag zur", {"sheets": 6}),
    ("draw", "Хийц: лего блок", "12x10 1 davhar lego blok hiitsiin zurag zur", {"sheets": 6}),
    ("draw", "Хийц: СИП", "12x10 2 davhar sip hiitsiin zurag zur", {"sheets": 6}),
    ("draw", "Хийц: модон каркас", "12x10 2 davhar modon karkas hiitsiin zurag zur", {"sheets": 6}),
    ("draw", "Хийц: ICF", "12x10 2 davhar icf hiitsiin zurag zur", {"sheets": 6}),
    ("draw", "Хийц: цутгамал бетон", "12x10 2 davhar tsutgamal beton hiitsiin zurag zur", {"sheets": 6}),
    ("draw", "Хийцийг планд солих", "hanaa sip bolgo", {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "changed": "tech", "sheets": 16}),
    ("draw", "СИП байшингийн иж бүрдэл", "autocad deer 12x10 sip baishin zur, 3 untlagiin oroo", {"plan": "tech", "sheets": 16}),
    ("draw", "Хийцүүдийн зураг", "baishingiin hiits haruul", {"files": "png"}),
]

R_NEED, R_SRC = 3.85, "БНбД 25-01-20, хүснэгт 5: Улаанбаатар, орон сууц"
R_SURF = 0.158                     # дотор, гадна гадаргуугийн эсэргүүцэл (1/8.7 + 1/23)
# материал: (нэр, λ Б нөхцөл эсвэл 0 = тооцохгүй, өнгө)
MATS = {
    "render": ("Тортой нимгэн шавардлага", 0.93, (226, 218, 204)), "clad": ("Фасадын өнгөлгөөний банз", 0, (150, 104, 66)), "vent": ("Агаарын зай, босоо лат 45x30", 0, (206, 176, 128)),
    "wool": ("Эрдэс хөвөн дулаалга", 0.045, (222, 196, 116)), "wind": ("Салхины мембран, заадсыг наасан", 0, (120, 176, 206)),
    "aac": ("Автоклавын хөнгөн блок D500, 625x250", 0.147, (214, 214, 208)), "psc": ("Полистирол бетон лего блок D400, 600x200", 0.135, (190, 204, 214)),
    "osb": ("OSB-3 хавтан", 0.13, (204, 160, 96)), "pur": ("СИП-ийн хөөсөн цөм (полиуретан)", 0.04, (240, 226, 150)),
    "stud": ("Модон тулаас 600 алхамтай, хооронд нь хөвөн", 0.0653, (222, 196, 116)), "wood": ("Модон хийц", 0.18, (196, 142, 84)),
    "conc": ("Төмөр бетон", 2.04, (176, 178, 180)), "eps": ("EPS хэв, дулаалга болж үлдэнэ", 0.044, (236, 238, 240)), "vap": ("Уурын хаалт, заадсыг наасан", 0, (90, 130, 190)),
    "svc": ("Утас, хоолойн зай: лат, хөвөнтэй", 0.0585, (232, 210, 150)), "gyps": ("Гипсэн хавтан", 0.21, (240, 240, 236)), "plaster": ("Дотор шавардлага", 0.93, (232, 228, 220)),
    "steel": ("Метал багана, дам нуруу (инженерийн зургаар)", 0, (84, 104, 140)), "bar": ("Арматур", 0, (150, 62, 48)), "xps": ("Суурийн XPS дулаалга", 0.034, (214, 150, 160)),
    "gravel": ("Нягтруулсан хайрга, элс", 0, (190, 180, 164)), "seal": ("Чийг тусгаарлагч, битүүмжлэх тууз", 0, (60, 64, 72)), "bolt": ("Анкер, шураг, бэхэлгээ", 0, (190, 40, 40)),
    "glass": ("Цонхны блок", 0, (156, 196, 220)), "roof": ("Дээврийн хучилт", 0, (92, 98, 108)),
    "flash": ("Ган тууз, ус зайлуулагч", 0, (112, 120, 132)),
}
NO = {k: i + 1 for i, k in enumerate(MATS)}
LEGEND = {NO[k]: v[0] for k, v in MATS.items()}

# хана: гаднаас дотогш (материал, зузаан). 0 = мембран
WALLS = {
    "block": (("render", 10), ("wool", 100), ("aac", 250), ("plaster", 15)),
    "lego": (("render", 10), ("wool", 80), ("psc", 300), ("plaster", 15)),
    "sip": (("clad", 20), ("vent", 30), ("wind", 0), ("wool", 100), ("osb", 15), ("pur", 120), ("osb", 15), ("vap", 0), ("svc", 45), ("gyps", 13)),
    "frame": (("clad", 20), ("vent", 30), ("wind", 0), ("wool", 100), ("osb", 12), ("stud", 140), ("vap", 0), ("svc", 45), ("gyps", 13)),
    "icf": (("render", 10), ("eps", 100), ("conc", 150), ("eps", 100), ("gyps", 13)),
    "conc": (("render", 10), ("wool", 180), ("conc", 200), ("plaster", 15)),
    "frame405": (("clad", 20), ("vent", 30), ("wind", 0), ("wool", 100), ("osb", 12), ("stud", 195), ("vap", 0), ("svc", 35), ("gyps", 13)),      # доорх 405-ын бетонтой гадна, дотор талаараа нэг шугамд
    "steelsip": (("clad", 20), ("vent", 30), ("wind", 0), ("wool", 100), ("osb", 15), ("pur", 120), ("osb", 15), ("vap", 0), ("steel", 100), ("gyps", 13)),
    "rcblock": (("render", 10), ("wool", 150), ("aac", 250), ("plaster", 15)),
}
WARM = {"block": ("wool", 300), "lego": ("wool", 260), "sip": ("wool", 250), "frame": ("wool", 250), "icf": ("eps", 300), "conc": ("wool", 350), "frame405": ("wool", 270), "steelsip": ("wool", 250),
        "rcblock": ("wool", 320)}                                # -40 °C-ийн горим: гадна дулаалгын зузаан (эхний тэр үе)
CORE = {"block": "aac", "lego": "psc", "sip": "pur", "frame": "stud", "icf": "conc", "conc": "conc", "frame405": "stud", "steelsip": "pur", "rcblock": "aac"}
WALL_MN = {"block": "Хөнгөн блокон хана", "lego": "Лего блокон хана", "sip": "СИП хавтантай хана", "frame": "Модон каркас хана", "icf": "ICF хана", "conc": "Цутгамал бетон хана",
           "frame405": "Модон каркас хана (2-р давхар)", "steelsip": "Метал рам дээрх СИП хана", "rcblock": "Бетон рамны блокон дүүргэлт"}
WOODEN = ("sip", "frame", "frame405", "steelsip")              # хөнгөн, модон хучилттай
UNIT = {"block": (625, 250), "rcblock": (625, 250), "lego": (600, 200), "icf": (1200, 400)}
STUD, STUD_W, PANEL_W = 600.0, 45.0, 1200.0
DECK, SLAB = 267.0, 200.0                                      # модон дам нуруу 245 + OSB 22; төмөр бетон хучилт
RING = 250.0                                                   # холбоос бүс, цутгамал хөндлөвч
GROUND = 450.0

# хийц: (нэр, төрлийн нэр "...ийн", давхар бүрийн хана, таних үгс, товч)
TECH = {
    "block": ("Хөнгөн блок", lambda n: ["block"] * n, ["хөнгөн блок", "hungun blok", "hongon blok", "hungun block", "hongon block", "хөнгөн бетон", "hungun beton", "газоблок", "gazoblok", "gazablok", "газобетон",
              "gazobeton", "автоклав", "avtoklav", "aac!", "евро блок", "evro blok", "euro blok", "yvro blok"], "Хөнгөн, галд тэсвэртэй, дулаан сайн барина. Чийгнээс хамгаална."),
    "lego": ("Полистирол лего блок", lambda n: ["lego"] * n, ["лего", "lego", "leg blok", "полистирол блок", "polistirol blok", "polistrol blok", "полистрол блок", "полистирол бетон", "polistirol beton"],
             "Ховил, хэлээрээ шигдэж угсарна. Хучилт, хөндлөвчийг U блокт цутгана."),
    "sip": ("СИП хавтан", lambda n: ["sip"] * n, ["сип", "sip!", "sips", "sipeer", "sipiin", "sip-", "siptei", "sip havtan"], "Хавтангаараа ирж хурдан босно. Заадсын битүүмжлэл, чийгийн хаалт гол нь."),
    "frame": ("Модон каркас", lambda n: ["frame"] * n, ["модон каркас", "modon karkas", "modon carcas", "модон рам", "modon ram", "канад", "kanad", "canad", "модон арагт", "modon aragt", "karkas baishin", "каркас байшин",
              "каркасан", "karkasan", "timber frame"], "Канад технологи. Аль ч улиралд угсарна, чанар нь дулаалга, уурын хаалтаас хамаарна."),
    "icf": ("Полистирол хэвтэй бетон (ICF)", lambda n: ["icf"] * n, ["icf", "ицф", "полистирол хэв", "polistirol hev", "polistrol hev", "хэвтэй бетон", "hevtei beton", "хөөсөн хэв", "huusun hev", "hoosontsor hev"],
            "Хэв нь дулаалга болж үлдэнэ. Битүү тул дулаан буцаадаг агааржуулалт хэрэгтэй."),
    "conc": ("Цутгамал бетон", lambda n: ["conc"] * n, ["цутгамал", "tsutgamal", "cutgamal", "монолит", "monolit", "бетон байшин", "beton baishin", "бетон хийц", "beton hiits"],
             "Бат бөх, газар хөдлөлтөд тэсвэртэй, үнэтэй. Гаднаас нь заавал дулаална."),
}
ORDER = ("block", "lego", "sip", "frame", "icf", "conc")
PLANW = ["хана", "ханы", "hana", "hani", "байшин", "baishin", "план!", "plan!"]      # эдгээрийг хэлсэн бол хийцийн зураг биш, план нь солигдоно
MASONRY = ["тоосгон хийц", "toosgon hiits", "энгийн тоосго", "engiin toosgo"]
ENGINEER = "Даац, газар хөдлөлт, арматур, тулаасын хэмжээ, холбоосыг инженер тооцож батална. JARVIS тооцоо хийгээгүй, харуулсан хэмжээ нь жишиг."
SCALES = (15, 20, 25, 30, 40, 50, 75, 100, 125, 150, 200, 250, 300)
LAYERS = dict(M.LAYERS, **{"T-JOIN": (8, 18, "Continuous", "Хийц: заадас, өрөлт"), "T-MEMB": (5, 35, "Continuous", "Хийц: мембран, хаалт"), "T-OPNG": (4, 35, "Continuous", "Хийц: цонх, хаалга")})


class Wall(str):
    """Ханын түлхүүр. warm: -40 °C-ийн зузаан дулаалгатай хувилбар (нэр, угсралт нь ижил, дулаалга нь өөр)."""
    warm = False


def layers(wall):
    rows = WALLS[wall]
    if not getattr(wall, "warm", False):
        return rows
    m, t = WARM[wall]
    i = next(i for i, q in enumerate(rows) if q[0] == m)
    return rows[:i] + ((m, t),) + rows[i + 1:]


def hybrid():
    import jarvis_hybrid
    return jarvis_hybrid


def tech(kind):
    """(нэр, давхрын хана, үгс, товч) эсвэл None. Хибрид хослолыг jarvis_hybrid-ээс."""
    return TECH.get(kind) or hybrid().TECH.get(kind)


def clean(spec):
    """plan["tech"]: {"kind", "warm": -40 °C-ийн горим} эсвэл {}."""
    k = (spec or {}).get("kind") if isinstance(spec, dict) else None
    return dict({"kind": k}, **({"warm": True} if spec.get("warm") else {})) if isinstance(k, str) and tech(k) else {}


def fit(plan):
    """normalize-ийн төгсгөлд: хийц айлын байшинд л хамаарна, давхрын тоо нь таарахгүй бол авна. plan["wall"] = зузаан, м."""
    got = clean(plan.get("tech"))
    if not got or plan.get("purpose", "house") != "house" or plan.get("structure") == "steel_sandwich" or why_not(got["kind"], plan["floors"]):
        plan.pop("tech", None)
        return plan
    plan["tech"], plan["wall"] = got, thick(got["kind"], plan["floors"], bool(got.get("warm"))) / 1000
    return plan


def why_not(kind, floors):
    return hybrid().why_not(kind, floors) if kind not in TECH else ""


def levels(kind, floors, warm=False):
    out = [Wall(w) for w in tech(kind)[1](max(1, floors))]
    for w in out:
        w.warm = bool(warm)
    return out


@functools.lru_cache(maxsize=200)
def thick(kind, floors=1, warm=False):
    """Гадна ханын зузаан, мм (бүх давхарт ижил)."""
    return float(max(total_t(w) for w in levels(kind, floors, warm)))


def total_t(wall):
    return sum(t for _, t in layers(wall))


def spots(wall):
    """[(материал, x0, x1)] гадна гадаргуугаас."""
    out, x = [], 0.0
    for m, t in layers(wall):
        out.append((m, x, x + t))
        x += t
    return out


def core(wall):
    """Даацын үеийн (x0, x1): СИП-д хоёр OSB-г оруулна."""
    q = [(a, b) for m, a, b in spots(wall) if m == CORE[wall] or wall in ("sip", "steelsip") and m == "osb"]
    return q[0][0], q[-1][1]


def resistance(wall):
    """(нийт R, [(материал, зузаан, λ, R)]). Салхивчтай өнгөлгөө тооцоонд орохгүй."""
    rows = [(m, t, MATS[m][1], t / 1000 / MATS[m][1] if MATS[m][1] and t else 0.0) for m, t in layers(wall)]
    return R_SURF + sum(r[3] for r in rows), rows


# ---------- Хүсэлт ----------
TASK = M.TASK + ["гаргаж", "gargaj", "gargaad", "hiigeerei"]
SHEETW = ["хийц", "hiits", "hiic", "технолог", "tehnolog", "technolog", "tehnikiin", "техникийн", "угсралт", "ugsralt", "бүтцийн", "buttsiin", "zadargaa", "задаргаа", "зангилаа", "zangilaa"]
SHOW = ["харуул", "haruul", "жагсаалт", "jagsaalt", "ямар ямар", "yamar yamar", "төрлүүд", "torluud", "turluud", "каталог", "katalog"]
HOUSEW = ["байшин", "baishin", "bayshin", "хаус", "haus", "house", "айл", "ail!", "ailiin", "хана", "hana", "ханы", "hani", "барилг", "barilg"]
EDITW = M.EDIT + ["bolgoj", "болгож", "сольж", "solij", "хий", "hii"]
NOT = M.OTHER + M.ROOFW + ["гал тогоо", "gal togoo", "тавилг", "tavilg", "тааз", "taaz", "шал!", "shal!", "фасад", "fasad", "facade", "агуулах", "aguulah", "оффис", "offis", "ofis", "office", "дэлгүүр", "delguur",
                           "кофе", "kofe", "coffee", "ресторан", "restoran", "бар!", "bar!", "дэлгээс", "delgees", "өнгөлгөө", "ongolgoo", "үнэ", "une!", "hed ve", "ил бетон", "il beton", "toy", "тоглоом", "togloom"]
METHOD = ["аргачлал", "argachlal", "яаж барих", "yaaj barih", "яаж хийх", "yaaj hiih", "хэрхэн барих", "herhen barih", "барих арга", "barih arga", "хийх арга", "hiih arga", "барих заавар", "barih zaavar", "алхам алхмаар", "alham alhmaar"]


def _norm(text):
    return M._tidy(text)


def named(text, has):
    """Нэрлэсэн хийц эсвэл хибрид хослол, "masonry" (буцаах), None."""
    t = _norm(text)
    k = hybrid().named(t, has)
    if k:
        return k
    if has(t, ["биш", "bish"]) and not has(t, ["bolgo", "болго"]):
        return None
    k = next((k for k in ("icf", "lego", "sip", "frame", "block", "conc") if has(t, TECH[k][2])), None)
    return k or ("masonry" if has(t, MASONRY) else None)


def drop_words(text):
    """Хийцийн үгийг хассан бичвэр: "karkas", "metal", "beton" үг өөр (сэндвич, ил бетон) команд болохгүй."""
    out = re.sub(r"(?i)(?<!\d)(?<!\d )(?:[-−–]|хасах\s*|hasah\s*|минус\s*|minus\s*)\s*(?:3[5-9]|4\d|50)(?![\dx.,])\s*(?:°\s*[cсC]?)?(?:[\s-]*(?:градус|gradus|хэм|hem|горим|gorim|iin|ийн|ын)\w*)*", " ", str(text))
    for ws in [v[2] for v in TECH.values()] + [hybrid().DROP]:
        for w in sorted(ws, key=len, reverse=True):
            out = re.sub(r"(?i)(?<!\w)" + re.escape(w.rstrip("!")) + r"\w*", " байшин " if re.search("baishin|байшин", w) else " ", out)
    return re.sub(r"\s{2,}", " ", out)


def request(text, has, live=False, shown=False):
    """{"do": "draw" | "edit" | "show" | "how", ...} эсвэл None. shown: сая каталогийг харуулсан."""
    t = _norm(text)
    if has(t, NOT):
        return None
    kind = named(t, has)
    if has(t, METHOD) and not has(t, ["зураг", "zurag", "3d", "план", "plan", "рендер", "render"]) and (kind or has(t, hybrid().OLD + SHEETW) or has(t, HOUSEW) and not has(t, ["яаж хийх", "yaaj hiih"])):
        return {"do": "how", "kind": kind}
    if hybrid().known(t, has):
        return hybrid().request(t, has, live, shown)
    m = re.search(r"(?<!\d)([1-6])\s*-?\s*(?:р|r|dugaar|дугаар)?\w*\s*(?:хийц|hiits|hiic|технологи|tehnologi)", t)
    if m and not kind and (shown or has(t, HOUSEW)) and not has(t, SHOW):
        kind = ORDER[int(m.group(1)) - 1]
        if shown and not has(t, TASK):
            return {"do": "edit", "kind": kind}
    if not kind and chill(t, has) and not re.search(r"\d\s*x\s*\d", t) and has(t, ["болго", "bolgo", "шилж", "shilj", "зузаал", "zuzaal"]):
        return {"do": "edit", "kind": None}
    if not kind and has(t, ["хийцийн", "hiitsiin", "hiitsiig", "hiicin", "hiiciin"]) and has(t, TASK):      # "hiitsiin zurag garga": зурсан планы өөрийн хийцээр
        return {"do": "draw", "kind": None}
    if not kind:
        return {"do": "show"} if has(t, ["хийц", "hiits", "hiic", "технолог", "tehnolog"]) and has(t, SHOW) and has(t, HOUSEW) else None
    size = re.search(r"\d\s*x\s*\d", t)
    if live and not size and len(t.split()) <= 5 and has(t, ["болго", "bolgo", "соль", "soli"]):
        return {"do": "edit", "kind": kind}
    if not size and has(t, EDITW) and has(t, HOUSEW + ["хийц", "hiits", "hiic", "план!", "plan!", "үүнийг", "uuniig", "энийг", "eniig"]) and has(t, ["болго", "bolgo", "соль", "soli"]):
        return {"do": "edit", "kind": kind}
    if kind != "masonry" and has(t, SHEETW) and has(t, TASK):
        return {"do": "draw", "kind": kind}
    return None


def wants_house(text, has):
    """"sip baishin zur 12x10": хийцтэй шинэ айлын байшин."""
    t = _norm(text)
    k = None if has(t, NOT) else named(t, has)
    if not k and not has(t, NOT) and chill(t, has) and has(t, HOUSEW) and has(t, TASK):
        return "sip"
    return k if k and k != "masonry" and has(t, HOUSEW) and has(t, TASK) else None


def changes(text, has):
    """Хийцийн зургийн засвар: хийцээ солих, давхар."""
    t, out = _norm(text), {}
    k = named(t, has)
    if k and k != "masonry":
        out["kind"], out["auto"] = k, bool(hybrid().known(t, has) and not hybrid().combo(t, has))
    if chill(t, has):
        out["warm"] = True
    elif has(t, ["энгийн дулаалга", "engiin dulaalga", "нормын дулаалга", "normiin dulaalga"]):
        out["warm"] = False
    return out


def chill(t, has):
    import jarvis_buildheat
    return jarvis_buildheat.cold(t, has)


def named_tech(text, has, plan=None):
    """Хэлсэн хийц, -40 горимыг plan["tech"] болгоно. "masonry" бол {}, юу ч хэлээгүй бол None. plan: одоогийн план (хийц нь хэвээр үлдэж болно)."""
    got, now = changes(text, has), clean((plan or {}).get("tech"))
    if named(text, has) == "masonry":
        return {}
    if not got:
        return None
    floors = int((plan or {}).get("floors") or 1)
    kind = got.get("kind") or now.get("kind") or "sip"            # зөвхөн "-40 gorim" гэсэн бол хамгийн бага алддаг СИП
    if got.get("auto"):
        kind = hybrid().pick(kind, floors)
    warm = got.get("warm", now.get("warm"))
    return dict({"kind": kind}, **({"warm": True} if warm else {}))


def parse(text, has):
    """Хэмжээ хэлсэн бол тэр хэмжээний төлөвлөгчийн планаар, эс бөгөөс None (зурсан планаас авна)."""
    import jarvis_planner as PL
    import jarvis_sketchup as SK
    t = _norm(text)
    if not re.search(r"\d\s*x\s*\d", t):
        return None
    p, cars, beds = SK.parse_house(text), PL.cars(text), PL.bedrooms(text)
    kind = named(t, has)
    w, d, floors = max(p["w"], p["d"]), min(p["w"], p["d"]), p["floors"]
    said = bool(re.search(r"\d\s*-?\s*(?:р\s*)?(?:давхар|davhar)|(?:нэг|neg|хоёр|hoyor|hoyr)\s+(?:давхар|davhar)", t))
    if not said and kind and why_not(kind, floors):
        floors = 2
    items = PL.design(w, d, floors, beds or PL.default_beds(w, d, floors, cars), garage=cars, storey=p["storey"], roof=p["roof"], top=1)
    plan = items[0][0] if items else _box_plan(w, d, floors, p["storey"], p["roof"])
    S = change(from_plan(plan, kind), changes(text, has))
    S["src"] = "size"
    S["assumed"] = ["өрөө, цонх, хаалганы байрлал (төлөвлөгчийн 1-р хувилбар)" if items else "цонх, хаалганы байрлал (3 м тутамд цонх)"] + ([] if said else [f"{floors} давхар"])
    return S


def _box_plan(w, d, floors, storey, roof):
    """Төлөвлөгчийн схемд ордоггүй хэмжээ: нэг том өрөө, жигд цонхтой."""
    def row(length, side, door):
        n = max(1, int(length / 3))
        return [dict(type="door" if door and i == n // 2 else "window", side=side, pos=round((i + 0.5) * length / n - 0.6, 2), width=1.0 if door and i == n // 2 else 1.2) for i in range(n)]
    lv = [dict(rooms=[dict(name="Өрөө", x=0.0, y=0.0, w=w, d=d)], openings=[o for s, q in (("front", w), ("back", w), ("left", d), ("right", d)) for o in row(q, s, s == "front" and not li)]) for li in range(floors)]
    return PR.jarvis_plan.normalize(dict(w=w, d=d, floors=floors, storey=storey, wall=0.38, roof=roof, purpose="house", levels=lv))


def from_plan(plan, kind=None):
    return finish({"plan": plan, "kind": kind or clean(plan.get("tech")).get("kind"), "warm": bool(clean(plan.get("tech")).get("warm")), "src": "plan", "assumed": []})


def finish(S):
    plan = dict(S["plan"])
    plan.pop("tech", None)
    if S["kind"]:
        plan["tech"] = dict({"kind": S["kind"]}, **({"warm": True} if S.get("warm") else {}))
    S["plan"] = PR.jarvis_plan.normalize(plan)
    p = S["plan"]
    if S.get("auto") and S["kind"]:
        S["kind"] = hybrid().pick(S["kind"], len(p["levels"]))
        S["plan"] = p = PR.jarvis_plan.normalize(dict(p, tech={"kind": S["kind"], "warm": bool(S.get("warm"))}))
    S.update(W=p["w"] * 1000, D=p["d"] * 1000, H=p["storey"] * 1000, n=len(p["levels"]))
    if S["kind"] and not why_not(S["kind"], S["n"]):
        S["walls"], S["t"] = levels(S["kind"], S["n"], S["warm"]), thick(S["kind"], S["n"], S["warm"])
        S["ops"] = {q: F.openings(p, q) for q in F.ORDER}
        S["beam"] = hybrid().beam(S) if S["kind"] == "woodsteel" else None
    return S


def change(S, got):
    return finish(dict(S, **got))


def limits(S):
    if not S["kind"]:
        return "Ямар хийцээр зурахыг хэлээгүй байна: " + ", ".join(v[0] for v in TECH.values()) + ", эсвэл хибрид."
    if S["plan"].get("purpose", "house") != "house":
        return "Хийцийн зургийг одоогоор айлын байшинд гаргадаг."
    if FM.custom(S["plan"]) or S["plan"].get("yards") or S["plan"].get("basement"):
        return (f"{FM.MN.get(S['plan'].get('form'), 'Зоорьтой байшин')}: хийцийн угсралтын зургийг хараахан гаргадаггүй. Хийцийг планд сольж болно (\"hanaa sip bolgo\"): "
                "ханын зузаан, үе давхаргын хуудас нь иж бүрдэлд орно.")
    return why_not(S["kind"], S["n"])


# ---------- Ханын угсралт: тэгш өнцөгт хэсгүүд ----------
def minus(r, holes):
    """Тэгш өнцөгтөөс нүхнүүдийг хасна → тэгш өнцөгтүүд."""
    out = [r]
    for h in holes:
        nxt = []
        for a, b, c, d in out:
            if h[0] >= c - 0.5 or h[2] <= a + 0.5 or h[1] >= d - 0.5 or h[3] <= b + 0.5:
                nxt.append((a, b, c, d))
                continue
            u0, u1 = max(a, h[0]), min(c, h[2])
            nxt += [q for q in ((a, b, u0, d), (u1, b, c, d), (u0, b, u1, max(b, h[1])), (u0, min(d, h[3]), u1, d)) if q[2] - q[0] > 0.5 and q[3] - q[1] > 0.5]
        out = nxt
    return out


def area(rs):
    return sum((c - a) * (d - b) for a, b, c, d in rs)


def span(S, side, wall):
    """Даацын үеийн u хязгаар: урд, ар тал булангаараа бүтэн, хажуу тал тэдгээрийн хооронд."""
    a, b = core(wall)
    L = S["W"] if side in ("front", "back") else S["D"]
    e = a if side in ("front", "back") else b
    return e, L - e


def holes_of(S, side, li):
    return [(o["u0"], o["z0"], o["u1"], o["z1"]) for o in S["ops"][side] if o["li"] == li]


def level_z(S, li):
    """Нэг давхрын ханын (доод, дээд) z: дээд хязгаар нь хучилтын доод тал (сүүлийн давхарт ханын орой)."""
    wood = S["walls"][li] in WOODEN
    return li * S["H"], (li + 1) * S["H"] - (DECK if wood and li < S["n"] - 1 else SLAB if not wood and li < S["n"] - 1 else 0.0)


def posts(S, side, li, w, step):
    """Рамны баганын u төвүүд: булан бүрд, хооронд нь step-ээс ихгүй, аль ч давхрын нүхэнд орохгүй."""
    a, b = span(S, side, S["walls"][li])
    busy = [(o["u0"] - w / 2 - 20, o["u1"] + w / 2 + 20) for o in S["ops"][side]]
    ok = lambda u: not any(p < u < q for p, q in busy)
    out, end = [a + w / 2], b - w / 2
    while end - out[-1] > step:
        got = next((u for u in (out[-1] + step - 25 * k for k in range(int((step - 900) / 25))) if ok(u)), None)
        if got is None:
            got = next((u for u in (out[-1] + step + 25 * k for k in range(400)) if u < end - 600 and ok(u)), None)
        if got is None:
            break
        out.append(got)
    return out + [end]


def _coursing(S, side, li, wall):
    (bw, bh), (u0, u1), (z0, z1) = UNIT[wall], span(S, side, wall), level_z(S, li)
    holes, out = holes_of(S, side, li), []
    ring = z1 - RING if wall != "icf" else z1
    block = CORE[wall] if wall != "icf" else "eps"
    if wall != "icf":
        out.append(dict(k="conc", name="Холбоос бүс, U блокт" if wall == "lego" else "Холбоос бүс", rs=[(u0, ring, u1, z1)], li=li))
        for a, b, c, d in holes:                               # цонх, хаалганы дээрх цутгамал хөндлөвч
            if d < ring - 1:
                out.append(dict(k="conc", name="Хөндлөвч", rs=[(max(u0, a - RING), d, min(u1, c + RING), min(ring, d + (200.0 if wall == "lego" else RING)))], li=li))
        if wall == "rcblock":
            out += [dict(k="conc", name="Рамны багана 250x250", rs=[(u - 125, z0, u + 125, ring)], li=li, post=True) for u in posts(S, side, li, 250.0, 4500.0)]
    solid = holes + [r for p in out for r in p["rs"]]
    z, i = z0, 0
    while z < ring - 1:
        top = min(z + bh, ring)
        u = u0 - (bw / 2 if i % 2 else 0)
        while u < u1 - 1:
            full = (max(u, u0), z, min(u + bw, u1), top)
            rs = minus(full, solid)
            if area(rs) > 1500:
                out.append(dict(k=block, name="", rs=rs, li=li, cut=area(rs) < bw * bh - 50))
            u += bw
        z, i = top, i + 1
    return out


def _panels(S, side, li, wall):
    (u0, u1), (z0, z1) = span(S, side, wall), level_z(S, li)
    holes, out, u = holes_of(S, side, li), [], u0
    while u < u1 - 1:
        v = min(u + PANEL_W, u1)
        rs = minus((u, z0, v, z1), holes)
        if area(rs) > 2000:
            out.append(dict(k="osb", name="СИП", rs=rs, li=li, size=(v - u, z1 - z0), at=u, cut=area(rs) < (v - u) * (z1 - z0) - 50 or v - u < PANEL_W - 1))
        u = v
    if wall == "steelsip":
        for x in posts(S, side, li, 100.0, 3600.0):
            out.append(dict(k="steel", name="Метал багана 100x100", rs=[(x - 50, z0, x + 50, z1 - 100)], li=li, post=True))
        out.append(dict(k="steel", name="Метал дам нуруу", rs=[(u0, z1 - 100, u1, z1)], li=li, post=True))
    return out


def _studs(S, side, li, wall):
    """Канад каркас: доод дүүжин 1, дээд 2 давхар, 600 алхамтай тулаас, нүх бүрд хос тулаас, толгой, тавцан."""
    (u0, u1), (z0, z1), out = span(S, side, wall), level_z(S, li), []
    holes, w, lo, hi = holes_of(S, side, li), STUD_W, z0 + STUD_W, z1 - 2 * STUD_W

    def add(name, *r):
        if r[2] - r[0] > 5 and r[3] - r[1] > (90 if name == "Богино тулаас" else 5):
            out.append(dict(k="wood", name=name, rs=[r], li=li))
    for a, b in PR.jarvis_plan._subtract(u0, u1, [(h[0], h[2]) for h in holes if h[1] <= z0 + 1]):
        add("Доод дүүжин", a, z0, b, lo)
    add("Дээд дүүжин", u0, hi, u1, hi + w), add("Дээд дүүжин", u0, hi + w, u1, z1)
    near = []
    for a, b, c, d in holes:
        head = min(195.0, hi - d)
        near.append((a - 2 * w, c + 2 * w, b, d + head))
        for x in (a - w, c):
            add("Дэмжих тулаас", x, lo, x + w, d)
        for x in (a - 2 * w, c + w):
            add("Тулаас", x, lo, x + w, hi)
        add("Толгой 2x45x195", a - w, d, c + w, d + head)
        if b > z0 + 1:
            add("Цонхны тавцан", a, b - w, c, b)
    xs = [u0] + [u0 + STUD * k - w / 2 for k in range(1, int((u1 - u0) / STUD) + 1) if u0 + STUD * k < u1 - 2 * w] + [u1 - w]
    if S.get("beam") and side == "front" and li < S["n"]:
        xs = [x for x in xs if abs(x - S["beam"]["x"]) > 130] + [S["beam"]["x"] + w * (k - 1.5) for k in range(3)]
    for x in xs:
        hit = next((h for h in near if x + w > h[0] + 1 and x < h[1] - 1), None)
        if not hit:
            add("Тулаас", x, lo, x + w, hi)
        elif hit[0] + 2 * w - 1 <= x and x + w <= hit[1] - 2 * w + 1:
            add("Богино тулаас", x, lo, x + w, hit[2] - w), add("Богино тулаас", x, hit[3], x + w, hi)
    return out


def _pour(S, side, li, wall):
    (u0, u1), (z0, z1) = span(S, side, wall), level_z(S, li)
    return [dict(k="conc", name="Бетон", rs=minus((u0, z0, u1, z1), holes_of(S, side, li)), li=li)]


def layout(S, side):
    """Нэг талын бүх хэсэг: [{"k": материал, "name", "rs": тэгш өнцөгтүүд, "li", "cut"}]."""
    out = []
    for li, wall in enumerate(S["walls"]):
        fn = _coursing if wall in UNIT else _panels if CORE[wall] == "pur" else _studs if CORE[wall] == "stud" else _pour
        out += fn(S, side, li, wall)
    return out


def bars(S, side, li, wall):
    """Жишиг арматурын тор: босоо, хэвтээ d12, алхам 200 (ICF-д 400), нүхийг тойрсон. [(u0, z0, u1, z1)]."""
    (u0, u1), (z0, z1), step, out = span(S, side, wall), level_z(S, li), 400.0 if wall == "icf" else 200.0, []
    for k in range(int((u1 - u0 - 100) / step) + 1):
        u = u0 + 50 + k * step
        out += [(u, a, u, b) for a, b in PR.jarvis_plan._subtract(z0, z1, [(h[1] - 40, h[3] + 40) for h in holes_of(S, side, li) if h[0] - 40 < u < h[2] + 40]) if b - a > 100]
    for k in range(int((z1 - z0 - 100) / step) + 1):
        z = z0 + 50 + k * step
        out += [(a, z, b, z) for a, b in PR.jarvis_plan._subtract(u0, u1, [(h[0] - 40, h[2] + 40) for h in holes_of(S, side, li) if h[1] - 40 < z < h[3] + 40]) if b - a > 100]
    return out


# ---------- Тоо хэмжээ ----------
def net_area(S, li):
    """Нэг давхрын гадна ханын цэвэр м² (гадна периметрээр, нүхийг хассан)."""
    return (2 * (S["W"] + S["D"]) * S["H"] - sum(area(holes_of(S, q, li)) for q in F.ORDER)) / 1e6


def up(v):
    return math.ceil(v - 1e-6)


def count(S):
    """{"rows": [(нэр, нэгж, цэвэр, захиалах)], "cuts": [(бүлэг, нэр, хэмжээ, тоо)], "panels": {(тал, i): марк}}."""
    rows, cuts, got, marks = {}, {}, {q: layout(S, q) for q in F.ORDER}, {}

    def add(name, unit, v, spare=1.05):
        a = rows.setdefault((name, unit), [0.0, spare])
        a[0] += v
    for li, wall in enumerate(S["walls"]):
        A = net_area(S, li)
        for m, t in layers(wall):
            if m in ("wool", "xps"):
                add(f"{MATS[m][0]}, {t} мм", "м²", A)
            elif m in ("render", "plaster", "clad", "gyps", "wind", "vap"):
                add(MATS[m][0] + (f", {t} мм" if t else ""), "м²", A, 1.15 if not t else 1.1)
            elif m == "osb" and wall not in ("sip", "steelsip"):
                add(f"OSB-3, {t} мм", "м²", A, 1.1)
            elif m == "stud":
                add(f"Тулаас хоорондын хөвөн, {t} мм", "м²", A * 0.85)
            elif m == "svc":
                add(f"Утасны зайн хөвөн, {t} мм", "м²", A * 0.9), add(f"Лат 45x{t}", "у.м", A / 0.6, 1.1)
            elif m == "vent":
                add("Салхивчийн лат 45x30", "у.м", A / 0.6, 1.1)
        if wall in ("icf", "conc"):
            L = 2 * sum(b - a for a, b in [span(S, "front", wall), span(S, "left", wall)])
            conc = sum(area(minus((span(S, q, wall)[0], level_z(S, li)[0], span(S, q, wall)[1], level_z(S, li)[1]), holes_of(S, q, li))) for q in F.ORDER) / 1e6
            t = next(t for m, t in layers(wall) if m == "conc") / 1000
            add("Ханын бетон B25", "м³", conc * t)
            run = sum(math.dist(b[:2], b[2:]) for q in F.ORDER for b in bars(S, q, li, wall)) / 1000 * (1 if wall == "icf" else 2)
            add("Ханын арматур d12 (жишиг)", "кг", run * 0.888, 1.1)
            if wall == "conc":
                add("Хэв хашмал, хоёр тал", "м²", conc * 2, 1.0)
    for q in F.ORDER:
        for i, p in enumerate(got[q]):
            wall = S["walls"][p["li"]]
            if p["k"] in ("aac", "psc", "eps"):
                name = {"aac": "Хөнгөн блок D500, 625x250x250", "psc": "Лего блок, 600x300x200", "eps": f"ICF блок 1200x400x{core(wall)[1] - core(wall)[0] + layers(wall)[1][1] + 100:.0f}"}[p["k"]]
                add(name, "ш", 1)
                cuts[(name, "зүсэлттэй" if p["cut"] else "бүтэн")] = cuts.get((name, "зүсэлттэй" if p["cut"] else "бүтэн"), 0) + 1
            elif p["k"] == "conc" and p["name"] != "Бетон":
                w = 0.30 if wall == "lego" else 0.25
                add(p["name"].split(",")[0] + ", бетон B25", "м³", area(p["rs"]) / 1e6 * w)
            elif p["k"] == "osb":
                w, h = p["size"]
                holes = tuple(sorted((round(a - p["at"]), round(b), round(c - p["at"]), round(d)) for a, b, c, d in p["rs"]))
                key = (round(w), round(h), holes)
                marks[(q, i)] = marks.setdefault(key, f"П{len([k for k in marks if len(k) == 3]) + 1}")
                add(f"СИП хавтан 15+120+15, {h:.0f} өндөр", "м²", w * h / 1e6, 1.03)
                name = (marks[key], f"{w:.0f}x{h:.0f}", "зүсэлттэй" if p["cut"] and area(p["rs"]) < w * h - 50 else "бүтэн" if w > PANEL_W - 1 else "нарийсгасан")
                cuts[name] = cuts.get(name, 0) + 1
                add("Залгаасын мод 45x120 (хавтангийн ирмэг)", "у.м", 2 * h / 1000, 1.1)
                add("Угсралтын хөөс, заадсын тууз", "у.м", 2 * (w + h) / 1000, 1.1)
            elif p["k"] == "wood":
                a, b, c, d = p["rs"][0]
                L, dep = max(c - a, d - b), 195 if wall == "frame405" else 140
                two = 2 if p["name"].startswith("Толгой") else 1
                add(f"Мод 45x{195 if two == 2 else dep}", "у.м", L / 1000 * two, 1.1)
                name = (p["name"], f"45x{195 if two == 2 else dep}, {round(L / 5) * 5:.0f}", "")
                cuts[name] = cuts.get(name, 0) + two
            elif p["k"] == "steel":
                a, b, c, d = p["rs"][0]
                add(p["name"] + " (жишиг)", "у.м", max(c - a, d - b) / 1000)
    for li, wall in enumerate(S["walls"]):
        A = net_area(S, li)
        if wall in ("block", "rcblock"):
            add("Блокны нимгэн цавуу", "кг", A * 0.25 * 28, 1.05)                    # ≈25-30 кг/м³
            add("Өрлөгийн арматур d8, 4 үе тутам", "у.м", 2 * 2 * (S["W"] + S["D"]) / 1000 * (S["H"] / 1000), 1.1)
        if li < S["n"] - 1:
            fl = (S["W"] - 2 * S["t"]) * (S["D"] - 2 * S["t"]) / 1e6
            if wall in WOODEN:
                add("Дам нуруу 45x245, 400 алхам", "у.м", fl / 0.4, 1.1), add("Шалны OSB 22 мм", "м²", fl, 1.1)
            else:
                add("Төмөр бетон хучилт 200 мм, B25", "м³", (S["W"] - 2 * core(wall)[0]) * (S["D"] - 2 * core(wall)[0]) / 1e6 * SLAB / 1000)
    if S.get("beam"):
        add(f"Метал дам нуруу {S['beam']['name']} (жишиг)", "у.м", S["beam"]["L"] / 1000 * S["n"], 1.0)
    out = [(n, u, v, up(v * s) if u != "м³" else round(v * s, 1)) for (n, u), (v, s) in rows.items()]
    return {"rows": out, "cuts": [(k[0], k[1], k[2] if len(k) > 2 else "", v) for k, v in cuts.items()], "marks": {k: v for k, v in marks.items() if len(k) == 2}, "sides": got}


# ---------- Өнгө, давхарга ----------
def palette():
    """(давхаргууд, өнгө): 3D, огтлолд нэг материал нэг өнгөтэй."""
    layers = dict(LAYERS, **{I.EDGE: (7, 18, "Continuous", "Хийц: ирмэг"), I.JOINT: (8, 13, "Continuous", "Хийц: бүтэц")})
    colors = dict(M.COLORS, **{I.EDGE: (40, 42, 46), I.JOINT: (128, 128, 126), "T-JOIN": (120, 120, 120), "T-MEMB": (30, 100, 190), "T-OPNG": (0, 110, 170)})
    for m, (_, _, c) in MATS.items():
        for f, k in I.SHADE.items():
            layers[I._layer(m, f)] = (8, 0, "Continuous", "Хийц: өнгө")
            colors[I._layer(m, f)] = I._tone(c, k)
    return layers, colors


def register(res=None):
    layers, colors = palette()
    PR.LAYERS.update(layers), PR._COLORS.update(colors)
    if res is not None:
        res["rgb"] = dict(res.get("rgb") or {}, **colors)
    return colors


class Det(M._Det):
    """Огтлолын зурагч: материал бүр 3D-тэйгээ ижил өнгөтэй."""

    def m(self, mat, a, b, c, d):
        if c - a > 0.1 and d - b > 0.1:
            self.rect(I.EDGE, a, b, c, d, (I._layer(mat, "f"), "SOLID", 1))

    def shape(self, mat, pts):
        self.poly(I.EDGE, pts, (I._layer(mat, "f"), "SOLID", 1))

    def film(self, *pts):
        self.poly("T-MEMB", list(pts), None, False)

    def dot(self, x, z, r=8.0):
        self.shape("bar", [(x + r * math.cos(k * math.pi / 4), z + r * math.sin(k * math.pi / 4)) for k in range(8)])

    def rod(self, a, b, r=6.0):
        L = math.dist(a, b) or 1.0
        nx, ny = -(b[1] - a[1]) / L * r, (b[0] - a[0]) / L * r
        self.shape("bar", [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)])

    def bolt(self, a, b):
        self.screw(a, b)

    def strip(self, wall, z0, z1, skip=(), low=None):
        """Босоо огтлол дахь ханын үеүүд z0..z1. skip: зурахгүй материал; low: {материал: өөр доод z}."""
        for m, a, b in spots(wall):
            if m in skip:
                continue
            z = (low or {}).get(m, z0)
            if a == b:
                self.film((a, z), (a, z1))
            else:
                self.m(m, a, z, b, z1)
        if wall in UNIT and CORE[wall] not in skip and wall != "icf":
            a, b = core(wall)
            h, z = UNIT[wall][1], z0
            while z + h < z1 - 1:
                z += h
                self.line(I.JOINT, (a, z), (b, z))
        if CORE[wall] == "conc" and "conc" not in skip:
            a, b = core(wall)
            for x in ((a + b) / 2,) if wall == "icf" else (a + 40, b - 40):
                self.rod((x, z0), (x, z1))
                for k in range(int((z1 - z0) / 200)):
                    self.dot(x + (14 if x < (a + b) / 2 + 1 else -14), z0 + 100 + 200 * k, 6)


# ---------- 3D: үе давхаргын задаргаа ----------
def layer_scene(wall, turn=35.0, tilt=25.0):
    """Үе бүр зүүн, дээд талаасаа шаталж задарсан хана. Дотор гадаргуу ард, гадна өнгөлгөө урд."""
    s, W, H, pts = I.Scene(turn, tilt), 2300.0, 1500.0, {}
    T, seq = total_t(wall), list(reversed(spots(wall)))
    n = len(seq)
    dx, dz = min(230.0, 1650.0 / n), min(95.0, 700.0 / n)
    film = 0
    for i, (m, a, b) in enumerate(seq):
        x0, h, y0, y1 = i * dx, H - i * dz, T - b, T - a
        if a == b:
            film += 1
            s.box(m, x0, W, y0, y0 + 2, 0, h)
        elif m in ("stud", "svc", "vent"):
            horiz = m == "svc"
            if horiz:
                z = 0.0
                while z < h - 1:
                    s.box("wood", x0, W, y0, y1, z, min(h, z + 45))
                    s.box("wool", x0, W, y0, y1, min(h, z + 45), min(h, z + 600), True)
                    z += 600
            else:
                lo, hi = (45.0, h - 90) if m == "stud" else (0.0, h)
                if m == "stud":
                    s.box("wood", x0, W, y0, y1, 0, lo)
                xs = [x0] + [x for x in (600.0 * k for k in range(5)) if x0 + 150 < x < W - 50]
                for k in range(len(xs) - 1, -1, -1):
                    x, to = xs[k], xs[k + 1] if k + 1 < len(xs) else W
                    if m == "stud":
                        s.box("wool", x + 45, to, y0, y1, lo, hi)
                    s.box("wood", x, x + 45, y0, y1, lo, hi)
                if m == "stud":
                    s.box("wood", x0, W, y0, y1, hi, hi + 45), s.box("wood", x0, W, y0, y1, hi + 45, h)
        elif m == "steel":
            for x in (x0 + 700, x0):
                s.box("steel", x, x + 100, y0, y1, 0, h - 100)
            s.box("steel", x0, W, y0, y1, h - 100, h)
        else:
            if m == "conc" and wall in ("conc", "icf"):
                for x in [x0 + 60 + (400 if wall == "icf" else 200) * k for k in range(12)][::-1]:
                    if x < W - 30:
                        s.box("bar", x, x + 14, (y0 + y1) / 2 - 7, (y0 + y1) / 2 + 7, h, h + 170, False)
            s.box(m, x0, W, y0, y1, 0, h)
            _grain(s, m, x0, W, y0, y1, h)
        pts.setdefault(NO[m], (x0 + dx * 0.45, y1 + (2 if a == b else 0), h * (0.86 - 0.62 * (i % 3) / 2)))
    if wall in ("conc", "icf"):
        i = next(i for i, q in enumerate(seq) if q[0] == "conc")
        pts[NO["bar"]] = (i * dx + 67 + (400 if wall == "icf" else 200), T - (seq[i][1] + seq[i][2]) / 2, H - i * dz + 140)
    if any(m in ("stud", "svc", "vent") for m, _, _ in seq):
        i, (m, a, b) = next((i, q) for i, q in enumerate(seq) if q[0] in ("stud", "vent"))
        pts[NO["wood"]] = (i * dx + 22, T - a, (H - i * dz) * 0.3)
    return s, pts


def _grain(s, m, x0, x1, y0, y1, h):
    """Гадаргуугийн бүтэц: блокны заадас, банз, хавтангийн залгаас."""
    if m in ("aac", "psc", "eps"):
        bw, bh = {"aac": (625, 250), "psc": (600, 200), "eps": (1200, 400)}[m]
        z, i = 0.0, 0
        while z < h - 1:
            top = min(h, z + bh)
            if top < h:
                s.stroke((x0, y1, top), (x1, y1, top), I.JOINT), s.stroke((x0, y0, top), (x0, y1, top), I.JOINT)
            for x in [bw * k - (bw / 2 if i % 2 else 0) for k in range(9)]:
                if x0 + 5 < x < x1 - 5:
                    s.stroke((x, y1, z), (x, y1, top), I.JOINT)
            z, i = top, i + 1
    elif m == "clad":
        for k in range(1, int(h / 145) + 1):
            if 145 * k < h - 5:
                s.stroke((x0, y1, 145 * k), (x1, y1, 145 * k), I.JOINT)
    elif m in ("osb", "gyps", "wool"):
        for x in (1200.0,) if m != "wool" else (1000.0, 1600.0, 2200.0):
            if x0 + 5 < x < x1 - 5:
                s.stroke((x, y1, 0), (x, y1, h), I.JOINT)


# ---------- 3D: байшингийн даацын бүтэц ----------
def house_scene(S):
    """Дээвэргүй, дулаалга өнгөлгөөгүй байдал: суурь, хучилт, ханын угсралт, рам. Урд ба зүүн тал харагдана."""
    s, W, D, H, n = I.Scene(38.0, 27.0), S["W"], S["D"], S["H"], S["n"]
    got = {q: layout(S, q) for q in ("front", "left")}
    s.box("conc", 0, W, 0, D, -GROUND, 0)
    for li, wall in enumerate(S["walls"]):
        a, b = core(wall)
        z0, z1 = level_z(S, li)
        base = {"aac": "aac", "psc": "psc", "pur": "osb", "stud": "wool", "conc": "eps" if wall == "icf" else "conc"}[CORE[wall]]
        last = li == n - 1
        if li:
            under = S["walls"][li - 1]
            c = core(under)[0]
            s.box("wood" if under in WOODEN else "conc", c, W - c, c, D - c, level_z(S, li - 1)[1], z0)
        bare = wall == "steelsip" and last                      # сүүлийн давхрын баруун урд хэсэгт рамыг ил үлдээнэ
        cut = a + round((W - 2 * a) * 0.55 / PANEL_W) * PANEL_W if bare else W - a
        if last:
            s.box(base, a, W - a, a, b, z0, z1), s.box(base, W - b, W - a, b, D - b, z0, z1)
            for q in ([] if not S.get("beam") else [S["beam"]]):
                s.box("steel", q["x"] - 60, q["x"] + 60, D - b - q["L"], D - b, z1 - 240, z1)
            if wall in WOODEN and S.get("beam"):
                for k in range(int((W - 2 * b) / 1200)):
                    x = b + 600 + 1200 * k
                    if abs(x - S["beam"]["x"]) > 200:
                        s.box("wood", x, x + 45, b, D - b, z1 - 145, z1)
        s.box(base, a, b, a, D - a, z0, z1)
        _dress(s, S, got["left"], li, wall, lambda u, z: (a, u, z), "s", z0, z1)
        if bare:
            for u in posts(S, "front", li, 100.0, 3600.0)[::-1]:
                if u > cut:
                    s.box("steel", u - 50, u + 50, D - b, D - b + 100, z0, z1 - 100)
            s.box("steel", cut - 100, W - a, D - b, D - b + 100, z1 - 100, z1)
        s.box(base, a, cut, D - b, D - a, z0, z1)
        _dress(s, S, got["front"], li, wall, lambda u, z: (u, D - a, z), "f", z0, z1, cut)
    return s


def _dress(s, S, parts, li, wall, at, side, z0, z1, limit=1e9):
    mine = [p for p in parts if p["li"] == li and (p["rs"][0][2] <= limit + 1)]
    quad = lambda r: [at(r[0], r[1]), at(r[2], r[1]), at(r[2], r[3]), at(r[0], r[3])]
    for p in mine:
        if p["k"] in ("wood", "conc") and p["name"] != "Бетон":
            for r in p["rs"]:
                s.face(p["k"], side, quad(r))
    ax = "front" if side == "f" else "left"
    if wall in ("conc",):                                      # хэв хашмалын заадас
        u0, u1 = span(S, ax, wall)
        for k in range(1, int((u1 - u0) / 1200) + 1):
            s.stroke(at(u0 + 1200 * k, z0), at(u0 + 1200 * k, z1), I.JOINT)
        s.stroke(at(u0, z0 + 1500), at(u1, z0 + 1500), I.JOINT)
    for p in mine:
        if p["k"] in ("aac", "psc", "eps", "osb") and (p["k"] == "osb" or not p.get("cut") or len(p["rs"]) == 1):
            a, b, c, d = min(r[0] for r in p["rs"]), min(r[1] for r in p["rs"]), max(r[2] for r in p["rs"]), max(r[3] for r in p["rs"])
            s.stroke(at(a, b), at(a, d), I.JOINT), s.stroke(at(a, b), at(c, b), I.JOINT)
    for o in S["ops"][ax]:
        if o["li"] == li and o["u1"] <= limit + 1:
            s.face("glass" if o["type"] == "window" else "clad", side, quad((o["u0"], o["z0"], o["u1"], o["z1"])))


# ---------- Зангилаа, М 1:10 ----------
def _ground(D, x0, x1, z):
    D.line("F-GRND", (x0, z), (x1, z))
    for k in range(int((x1 - x0) / 60)):
        D.line("F-GRND", (x0 + 60 * k, z), (x0 + 60 * k - 35, z - 35))


def _tag(D, items, x):
    """Дугаарыг нэг баганад, өндрийн дарааллаар, шугам огтлолцохгүй."""
    room, last = D.B.h(8), -1e9
    for mat, at in sorted(items, key=lambda t: t[1][1]):
        z = max(at[1], last + room)
        last = z
        D.call(NO[mat], at, (x, z))


def n_base(D):
    """Суурь, цоколь, 1-р давхрын шал."""
    wall, S = D.S["walls"][0], D.S
    a, b = core(wall)
    T, wood = total_t(wall), wall in WOODEN
    fb = max(b, a + 200)
    D.m("conc", a, -760, fb, -20 if wood else 0)
    D.m("xps", a - 100, -760, a, -10)
    e = 60.0 if S["warm"] else 0.0                             # -40 °C-ийн горимд шалны дулаалга зузаан
    D.m("gravel", fb, -560 - e, T + 420, -400 - e), D.m("xps", fb, -400 - e, T + 420, -250), D.m("xps", fb, -250, fb + 20, 0), D.m("conc", fb + 20, -250, T + 420, -150)
    D.m("xps", fb + 20, -150, T + 420, -60), D.m("conc", fb + 20, -60, T + 420, 0), D.film((fb, -250), (T + 420, -250))
    D.m("seal", a, -20 if wood else 0, b, -12 if wood else 6)
    if wood:
        D.m("wood", a, -12, b, 45)
        D.bolt(((a + b) / 2, 52), ((a + b) / 2, -240))
        low = {m: 45 for m in ("osb", "pur", "stud", "svc", "steel", "gyps")}
        low.update({"clad": -60, "vent": -60, "wind": -10, "wool": -10, "gyps": 10, "vap": 0})
        D.strip(wall, 0, 480, low=low)
        D.line("T-JOIN", (20, -62), (50, -62))
    else:
        D.strip(wall, 6, 480, low={"render": -10, "wool": -10})
        for x in ((a + b) / 2,) if wall != "conc" else (a + 40, b - 40):
            D.rod((x, -560), (x, 300 if CORE[wall] == "conc" else -60))
    D.dot(a + 50, -700), D.dot(fb - 50, -700), D.dot(a + 50, -100), D.dot(fb - 50, -100)
    _ground(D, -110, a - 100, -GROUND + 90)
    D.dim(0, T, (480, 560))
    PR._level(D.B, D.p((T + 330, 0)), "±0.000")
    items = [("xps", (a - 50, -500)), ("conc", (a + 30, -400)), ("seal", (a + 8, -16 if wood else 3)), ("gravel", (T + 200, -480))]
    _tag(D, [i for i in items if i[0] != "gravel"] + ([("wood", (a + 20, 20)), ("wind", (50, 260)), ("clad", (10, 380))] if wood else [("wool" if wall != "icf" else "eps", (60, 260)), ("render", (5, 380))]), -190)
    _tag(D, [("gravel", (T + 200, -480)), ("bolt", ((a + b) / 2, -140)) if wood else ("bar", ((a + b) / 2 if wall != "conc" else b - 40, -330)), (("vap" if wood else "plaster" if wall != "icf" else "gyps"), (next((x for m, x, _ in spots(wall) if m == "vap"), T - 6), 300)),
             (CORE[wall] if wall != "icf" else "conc", (b - 30, 200))], T + 540)


def n_floor(D, li=0):
    """Давхар хоорондын хучилт: гадна дулаалга тасрахгүй."""
    wall = D.S["walls"][li]
    a, b = core(wall)
    T, far = total_t(wall), total_t(wall) + 460
    if wall in WOODEN:
        outer = {m for m, _ in layers(wall)} - {"clad", "vent", "wind", "wool"}
        for m, x0, x1 in spots(wall):
            if m not in outer:
                D.film((x0, -680), (x0, 420)) if x0 == x1 else D.m(m, x0, -680, x1, 420)
        D.strip(wall, 0, 420, skip=("clad", "vent", "wind", "wool"), low={"stud": 45, "pur": 45})
        D.strip(wall, -680, -DECK, skip=("clad", "vent", "wind", "wool"))
        D.m("wood", a, 0, b, 45)
        for k in (1, 2):
            D.m("wood", a, -DECK - 45 * k, b, -DECK - 45 * (k - 1))
        D.m("wood", a, -DECK, a + 45, -22), D.m("wool", a + 45, -DECK, b + 90, -22), D.m("wood", b + 90, -DECK, far, -22)
        D.m("osb", a, -22, far, 0)
        D.m("gyps", T, -DECK - 13, far, -DECK)
        D.film((b, -DECK - 200), (b + 6, -DECK - 6), (a + 46, -DECK - 4), (a + 46, -26), (b + 6, 2), (b, 120))           # уурын хаалт хучилтыг тойрно
        D.bolt(((a + b) / 2, 50), ((a + b) / 2, -120))
        _tag(D, [("clad", (10, 300)), ("vent", (36, 180)), ("wool", (100, -100)), ("wind", (50, -300))], -190)
        _tag(D, [("vap", (b + 6, -DECK - 60)), ("osb", (T + 200, -11)), ("wood", (T + 200, -130)), ("bolt", ((a + b) / 2, 30)), ("gyps", (T + 260, -DECK - 6)), ("svc" if wall != "steelsip" else "steel", (T - 30, 250))], far + 110)
        D.dim(-DECK, 0, (far, far + 50), True)
        return
    hot = CORE[wall] if wall != "icf" else "none"
    inside = {"plaster", "gyps"} | ({hot} if wall != "conc" else {"conc"})
    keep = [q for q in spots(wall) if q[0] not in inside and not (wall == "icf" and (q[0] == "conc" or q[1] > a))]
    for m, x0, x1 in keep:
        D.m(m, x0, -680, x1, 420)
    D.strip(wall, 0, 420, skip={m for m, _, _ in keep} - ({"eps"} if wall == "icf" else set()))
    if wall == "icf":
        D.strip(wall, -680, -SLAB, skip=("render",))
    else:
        D.strip(wall, -680, -SLAB - (0 if wall == "conc" else RING - SLAB), skip={m for m, _, _ in keep})
        if wall != "conc":
            D.m("conc", a, -RING, b, 0)
    D.shape("conc", [(a, -SLAB), (far, -SLAB), (far, 0), (a, 0)])
    for z in (-SLAB + 35, -35):
        D.rod((a + 40, z), (far - 20, z), 5)
    for x in (a + 45, b - 45):
        D.dot(x, -SLAB + 55), D.dot(x, -55)
    out = keep[1][0] if len(keep) > 1 else keep[0][0]
    _tag(D, [("render", (5, 300)), (out, (keep[1][1] + 40 if len(keep) > 1 else 40, -100))], -190)
    _tag(D, [("bar", (T + 150, -35)), ("conc", (T + 250, -110)), (CORE[wall], ((a + b) / 2 + 30, 250)), (layers(wall)[-1][0], (T - 6, -450))], far + 110)
    D.dim(-SLAB, 0, (far, far + 50), True)


def n_roof(D):
    """Ханын орой, модон дээвэр эсвэл хавтгай дээвэр."""
    S, wall = D.S, D.S["walls"][-1]
    a, b = core(wall)
    T, wood, far = total_t(wall), wall in WOODEN, total_t(wall) + 460
    D.strip(wall, -520, 0, skip=(CORE[wall],) if wall in UNIT and wall != "icf" else ())
    if wall in UNIT and wall != "icf":
        D.strip(wall, -520, -RING, skip=[m for m, _ in layers(wall) if m != CORE[wall]])
        D.m("conc", a, -RING, b, 0), D.dot(a + 45, -RING + 45), D.dot(b - 45, -RING + 45), D.dot(a + 45, -45), D.dot(b - 45, -45)
    if wood:
        for k in (1, 2):
            D.m("wood", a, -45 * k, b, -45 * (k - 1))
    if S["plan"]["roof"] == "flat":
        if wood:
            D.m("wood", a, 0, far, 245), D.m("osb", a, 245, far, 267)
        else:
            D.m("conc", a, 0, far, 200)
        z = 267 if wood else 200
        D.film((a, z + 2), (far, z + 2)), D.m("wool", a + 100, z + 4, far, z + 304), D.m("seal", a + 100, z + 304, far, z + 312)
        D.m("wood" if wood else CORE[wall] if wall != "icf" else "conc", a, z + 4, a + 100, z + 560), D.shape("roof", [(-30, z + 560), (a + 130, z + 575), (a + 130, z + 583), (-30, z + 568)])
        for m, x0, x1 in spots(wall):
            if x1 <= a and x1 > x0:
                D.m(m, x0, 0, x1, z + 556)
        _tag(D, [("roof", (0, z + 564)), ("wool" if wall != "icf" else "eps", (a - 30, 120))], -190)
        _tag(D, [("seal", (T + 200, z + 308)), ("wool", (T + 240, z + 150)), ("wood" if wood else "conc", (T + 200, 100)), ("vap", (T + 120, z + 2))], far + 110)
        return
    g = F.roof_geo(S["plan"])
    k = min(1.0, max(0.18, g["slope"]))
    L = lambda x: 5 + x * k                                      # дам нурууны доод ирмэг: гадна дулаалгын дээгүүр гарна
    deep = 540.0 if S["warm"] else 300.0
    if not wood:
        D.m("seal", a, 0, a + 145, 4)
    D.shape("wood", [(a, 4 if not wood else 0), (a + 145, 4 if not wood else 0), (a + 145, L(a + 145)), (a, L(a))])
    x0, x1, up_ = -330.0, far, 200 * math.hypot(1, k)
    D.shape("wood", [(x0, L(x0)), (x1, L(x1)), (x1, L(x1) + up_), (x0, L(x0) + up_)])
    D.shape("vent", [(x0, L(x0) + up_), (x1, L(x1) + up_), (x1, L(x1) + up_ + 50), (x0, L(x0) + up_ + 50)])
    D.shape("roof", [(x0 - 40, L(x0 - 40) + up_ + 50), (x1, L(x1) + up_ + 50), (x1, L(x1) + up_ + 75), (x0 - 40, L(x0 - 40) + up_ + 75)])
    q = a + 145
    D.shape("wool", [(q, 0), (far, 0), (far, min(deep, L(far)))] + ([((deep - 5) / k, deep)] if L(far) > deep else []) + [(q, min(deep, L(q)))])
    D.film((T, -30), (T, -2), (far, -2)), D.m("gyps", T, -18, far, -5)
    D.bolt((a + 72, L(a + 72) + 60), (a + 72, -90))
    _tag(D, [("roof", (-250, L(-250) + up_ + 60)), ("vent", (-150, L(-150) + up_ + 25)), ("wood", (-200, L(-200) + 90)), ("wool" if wall != "icf" else "eps", (a - 40, -200))], -470)
    _tag(D, [("wool", (T + 200, 80)), ("vap", (T + 100, -2)), ("gyps", (T + 220, -12)), ("bolt", (a + 72, -40)), ("wood" if wood else "conc", (b - 20, -30 if wood else -180))], far + 110)


def n_corner(D):
    """Гадна булан, план: үе бүр булангаа тойрно."""
    S, wall = D.S, D.S["walls"][-1]
    T, R = total_t(wall), total_t(wall) + 620
    for m, a, b in spots(wall):
        if a == b:
            D.film((a, R), (a, a), (R, a))
        else:
            D.shape(m, [(a, a), (R, a), (R, b), (b, b), (b, R), (a, R)])
    a, b = core(wall)
    if CORE[wall] == "stud":
        for x, y in ((a, a), (b, a), (a, b + 0.0)):
            D.m("wood", x, y, x + (45 if y == a else b - a), y + (b - a if y == a else 45))
        for k in (1,):
            D.m("wood", b + 45 + 420 * k, a, b + 90 + 420 * k, b), D.m("wood", a, b + 45 + 420 * k, b, b + 90 + 420 * k)
    elif CORE[wall] == "pur":
        x0, x1 = a + 15, b - 15
        D.m("wood", x0, a + 15, x0 + 45, b), D.m("wood", b, x0, b + 45, x1)
        D.line("T-JOIN", (b, a), (b, b))
        D.bolt((a - 6, b - 60), (b + 40, b - 60)), D.bolt((a - 6, a + 60), (b + 40, a + 60))
        if wall == "steelsip":
            D.m("steel", b, b, b + 100, b + 100)
    elif CORE[wall] == "conc":
        for p, q in ((a + 40, R), (b - 40, R)) if wall == "conc" else (((a + b) / 2, R),):
            D.rod((p, p), (p, q)), D.rod((p, p), (q, p))
            for k in range(3):
                D.dot(p + 14, b + 60 + 200 * k), D.dot(b + 60 + 200 * k, p + 14)
    else:
        w = UNIT[wall][0]
        D.line("T-JOIN", (b, a), (b, b))
        D.line("T-JOIN", (a + w, a), (a + w, b)), D.line("T-JOIN", (a, b + w / 2), (b, b + w / 2))
        if wall == "rcblock":
            D.m("conc", a, a, b, b)
            for x in (a + 45, b - 45):
                for y in (a + 45, b - 45):
                    D.dot(x, y)
    D.dim(0, T, (R, R + 70))
    mats = [m for m, _ in layers(wall) if m not in ("osb",)]
    xs = {m: ((x0 + x1) / 2, R - 60 - 52 * i) for i, (m, x0, x1) in enumerate(spots(wall))}
    _tag(D, [(m, xs[m]) for m in dict.fromkeys(mats) if xs[m][0] < T / 2], -170)
    _tag(D, [(m, (xs[m][0], xs[m][1])) for m in dict.fromkeys(mats) if xs[m][0] >= T / 2], R + 90)


def _frame_at(wall):
    """Цонхны блокийн x байр: дулаалгын дотор ирмэг дээр, дулаан тасралтгүй."""
    a, _ = core(wall)
    return a - 35.0, a + 45.0


def n_jamb(D):
    """Цонхны хажуу, план: нүх баруун талд."""
    wall = D.S["walls"][-1]
    a, b = core(wall)
    T, L = total_t(wall), 560.0
    f0, f1 = _frame_at(wall)
    # план дээр x → зузаан (босоо), нүх нь x > L
    for m, p, q in spots(wall):
        end = L + (30 if q <= f0 + 1 and m in ("render", "wool", "eps", "clad") else 0)
        if p == q:
            D.film((0, T - p), (L, T - p))
        else:
            D.m(m, 0, T - q, end, T - p)
    if CORE[wall] == "stud":
        for x in (L - 45, L - 90, 40):
            D.m("wood", x, T - b, x + 45, T - a)
    elif CORE[wall] == "pur":
        D.m("wood", L - 45, T - b + 15, L, T - a - 15)
    elif wall == "icf":
        D.m("wood", L - 45, T - b, L, T - a)
    D.m("seal", L, T - f1, L + 15, T - f0)
    D.m("glass", L + 15, T - f1, L + 85, T - f0), D.m("glass", L + 85, T - (f0 + f1) / 2 - 16, L + 330, T - (f0 + f1) / 2 + 16)
    D.film((L, T - f1 - 2), (L + 18, T - f1 - 2)), D.film((L, T - f0 + 2), (L + 18, T - f0 + 2))
    D.m(layers(wall)[-1][0], L, 0, L + 13, T - f1)
    D.bolt((L + 60, T - (f0 + f1) / 2), (L - 90, T - (f0 + f1) / 2))
    _tag(D, [("glass", (L + 230, T - (f0 + f1) / 2)), ("seal", (L + 8, T - f1 + 14)), ("bolt", (L + 50, T - (f0 + f1) / 2))], L + 440)
    _tag(D, [(m, (90, T - (p + q) / 2)) for m, p, q in spots(wall) if m in (CORE[wall], "wool", "vap", "render", "clad") or wall == "icf" and p < a and m == "eps"], -140)


def n_window(D):
    """Цонхны дээд, доод тал, босоо огтлол (дунд нь тасалсан)."""
    wall = D.S["walls"][-1]
    a, b = core(wall)
    T = total_t(wall)
    f0, f1 = _frame_at(wall)
    top = 360.0
    D.strip(wall, -420, 0), D.strip(wall, top, top + 430)
    if CORE[wall] in ("aac", "psc"):
        D.m("conc", a, top, b, top + 250), D.dot(a + 45, top + 45), D.dot(b - 45, top + 45), D.dot(a + 45, top + 205), D.dot(b - 45, top + 205)
    elif CORE[wall] == "stud":
        for x in (a, b - 45):
            D.m("wood", x, top, x + 45, top + 195)
        D.m("wood", a, -45, b, 0), D.m("wood", a, top + 195, b, top + 240)
    elif CORE[wall] == "pur":
        D.m("wood", a + 15, top, b - 15, top + 45), D.m("wood", a + 15, -45, b - 15, 0)
    elif wall == "icf":
        D.m("wood", a, -45, b, 0), D.m("wood", a, top, b, top + 45)
    D.m("glass", f0, 20, f1, 90), D.m("glass", f0, top - 90, f1, top - 15)
    c = (f0 + f1) / 2
    D.m("glass", c - 16, 90, c + 16, 160), D.m("glass", c - 16, top - 160, c + 16, top - 90)
    D.m("seal", f0, 0, f1, 20), D.m("seal", f0, top - 15, f1, top)
    D.shape("flash", [(-45, -6), (f0, 14), (f0, 18), (-45, -2)]), D.shape("flash", [(-45, -30), (-41, -30), (-41, -2), (-45, -2)])
    D.m("wood", f1, 2, T + 45, 26), D.film((f1 + 2, 0), (f1 + 2, 24)), D.film((f0 - 2, 0), (f0 - 2, 22))
    _tag(D, [("flash", (-20, 4)), ("glass", (c, 120)), ("seal", (f0 + 8, top - 8)), (("wool" if wall != "icf" else "eps"), (max(20, a - 40), top + 300))], -190)
    _tag(D, [("wood", (T + 30, 14)), ("conc" if CORE[wall] not in ("stud", "pur") else "wood", (b - 25, top + 110 if CORE[wall] != "pur" else top + 22)), (CORE[wall], ((a + b) / 2, -250))], T + 150)


def details(S):
    """[(нэр, зурагч)]."""
    out = [("Суурь, цоколь", n_base)]
    out += hybrid().details(S)
    if S["n"] > 1 and not (S["kind"] == "concframe" and S["n"] == 2):
        out.append(("Давхар хоорондын хучилт", lambda D: n_floor(D, S["n"] - 2)))
    return out + [("Ханын орой, дээвэр", n_roof), ("Гадна булан, план", n_corner), ("Цонхны хажуу, план", n_jamb), ("Цонхны дээд, доод тал", n_window)]


# ---------- Хуудас ----------
def _bb(s):
    return I._bb([p for f in s.faces for p in f[0]])


def notes(S):
    out = [f"{tech(S['kind'])[0]}: {tech(S['kind'])[3]}", f"Гадна ханын зузаан {S['t']:.0f} мм."]
    for w in dict.fromkeys(S["walls"]):
        r = resistance(w)[0]
        out.append(f"{WALL_MN[w]}: тооцоот R = {r:.2f}, шаардлага ≥ {R_NEED} м²·°C/Вт ({R_SRC}). Жишиг тооцоо, дулааны гүүрийг оруулаагүй.")
    if S["assumed"]:
        out.append("Хэлээгүй тул JARVIS сонгосон: " + ", ".join(S["assumed"]) + ".")
    return out + [ENGINEER]


def view_sheet(S, sc, x0):
    B = PR.Builder(sc)
    s = house_scene(S)
    bb = _bb(s)
    s.draw(B, x0 - bb[0], -bb[1])
    mid = x0 + (bb[2] - bb[0]) / 2
    M._title(B, "Даацын бүтэц: дээвэр, дулаалга, өнгөлгөөгүй байдал", mid, -B.h(9), 3.5)
    x, y = x0 + bb[2] - bb[0] + B.h(14), bb[3] - bb[1] - B.h(6)
    rows = [("Хэмжээ", f"{S['W'] / 1000:g}x{S['D'] / 1000:g} м, {S['n']} давхар"), ("Гадна хана", f"{S['t']:.0f} мм")]
    for i, w in enumerate(S["walls"]):
        rows.append((f"{i + 1}-р давхар", WALL_MN[w].replace(" (2-р давхар)", "")))
    y = PR._table(B, x, y, "Хийц", [("Зүйл", 28), ("Утга", 84)], rows, row_mm=6.5) - B.h(10)
    used = list(dict.fromkeys(m for w in S["walls"] for m, _ in layers(w) if m in ("aac", "psc", "osb", "conc", "eps", "stud", "steel") and not (m == "osb" and CORE[w] == "stud"))) + (["conc"] if not any("conc" == m for w in S["walls"] for m, _ in layers(w)) else [])
    used = [q for m in used for q in (("wood", "wool") if m == "stud" else (m,))]
    for m in dict.fromkeys(used):
        B.pl(I.EDGE, PR._rect(x, y - B.h(4), x + B.h(8), y), hatch=(I._layer(m, "f"), "SOLID", 1))
        B.text("A-ANNO-TABL", MATS[m][0], (x + B.h(11), y - B.h(2)), 2.5, align="l")
        y -= B.h(6.5)
    y -= B.h(3)
    for n in notes(S):
        for part in PR._wrap(n, 62):
            B.text("A-ANNO-TABL", part, (x, y), 2.5, align="l")
            y -= B.h(4.4)
        y -= B.h(1.4)
    return B


def layer_sheet(wall, sc, x0):
    """Нэг ханын 3D задаргаа, дулааны хүснэгт."""
    B = PR.Builder(sc)
    s, pts = layer_scene(wall)
    bb = _bb(s)
    D = Det(B, None, x0 - bb[0], -bb[1])
    s.draw(B, D.ox, D.oy)
    I._calls(D, s, pts, bb, B.h(11))
    M._title(B, f"{WALL_MN[wall]}: үе давхарга", x0 + (bb[2] - bb[0]) / 2, -B.h(10), 3.5)
    R, rows = resistance(wall)
    x, y = x0 + bb[2] - bb[0] + B.h(30), bb[3] - bb[1] - B.h(8)
    lines = [(str(NO[m]), MATS[m][0], f"{t}" if t else "мембран", f"{k:g}" if k and t else "-", f"{r:.2f}" if r else "-") for m, t, k, r in rows]
    lines += [("", "Гадаргуугийн эсэргүүцэл", "", "", f"{R_SURF:.2f}"), ("", "Нийт", f"{total_t(wall)}", "", f"{R:.2f}")]
    y = PR._table(B, x, y, "Гаднаас дотогш", [("№", 9), ("Материал", 84), ("Мм", 17), ("λ, Вт/(м·°C)", 24), ("R", 13)], lines, row_mm=6) - B.h(8)
    text = [f"Тооцоот R = {R:.2f} м²·°C/Вт, U = {1 / R:.2f} Вт/(м²·°C).", f"Шаардлага R ≥ {R_NEED}: {'хангасан' if R >= R_NEED else 'ХАНГААГҮЙ'} ({R_SRC}).",
            "λ: БНбД 25-01-20, Б нөхцөл; хөнгөн блок, OSB нь үйлдвэрлэгчийнх. Модны эзлэх хувийг дундажлан тооцсон, анкер, булан, хучилтын дулааны гүүрийг оруулаагүй. Эцсийн тооцоог мэргэжлийн инженер гаргана."]
    for q in text:
        for part in PR._wrap(q, 78):
            B.text("A-ANNO-TABL", part, (x, y), 2.5, align="l")
            y -= B.h(4.6)
        y -= B.h(1.4)
    extra = [(str(n), LEGEND[n]) for n in sorted(D.used) if n not in {NO[m] for m, *_ in rows}]
    if extra:
        PR._table(B, x, y - B.h(8), "Бусад", [("№", 9), ("Материал", 84)], extra, row_mm=6)
    return B


def side_sheet(S, sides, C, sc, x0):
    """Ханын угсралт гаднаас."""
    B = PR.Builder(sc)
    for q in sides:
        L = S["W"] if q in ("front", "back") else S["D"]
        P = lambda u, z: (x0 + u, z)
        R4 = lambda r: [P(r[0], r[1]), P(r[2], r[1]), P(r[2], r[3]), P(r[0], r[3])]
        top = S["n"] * S["H"]
        B.pl("A-WALL-EXT", R4((0, 0, L, top)))
        for li, wall in enumerate(S["walls"]):
            if CORE[wall] == "conc":
                for a, b, c, d in bars(S, q, li, wall):
                    B.line("T-JOIN", P(a, b), P(c, d))
        order = sorted(range(len(C["sides"][q])), key=lambda i: bool(C["sides"][q][i].get("post")) or C["sides"][q][i]["k"] == "wood")
        for i in order:
            p = C["sides"][q][i]
            if p["k"] == "conc" and p["name"] == "Бетон":
                continue
            for r in p["rs"]:
                if p["k"] in ("wood", "conc", "steel"):
                    B.pl(I.EDGE, R4(r), hatch=(I._layer(p["k"], "f"), "SOLID", 1))
                elif len(p["rs"]) == 1:
                    B.pl("T-JOIN" if p["k"] != "osb" else I.EDGE, R4(r))
            if len(p["rs"]) > 1 and p["k"] not in ("wood", "conc", "steel"):
                for a, b in _outline(p["rs"]):
                    B.line("T-JOIN" if p["k"] != "osb" else I.EDGE, P(*a), P(*b))
            mark = C["marks"].get((q, i))
            if mark:
                a, b, c, d = max(p["rs"], key=lambda r: min(r[2] - r[0], (r[3] - r[1])) * 10 + (r[3] - r[1]) * 0.1)
                w = B.h(len(mark) * 2.5 * 0.65)
                if c - a > w and d - b > B.h(4):
                    B.text("M-MARK", mark, P((a + c) / 2, (b + d) / 2), 2.5)
        for o in S["ops"][q]:
            r = (o["u0"], o["z0"], o["u1"], o["z1"])
            B.pl("T-OPNG", R4(r))
            B.line("T-OPNG", P(r[0], r[1]), P(r[2], r[3])), B.line("T-OPNG", P(r[0], r[3]), P(r[2], r[1]))
        us = sorted({0.0, L} | {v for o in S["ops"][q] if o["li"] == 0 for v in (o["u0"], o["u1"])})
        for a, b in zip(us, us[1:]):
            small = b - a < B.h(8)
            B.dim(P(a, 0), P(b, 0), P((a + b) / 2, -B.h(8)), P((a + b) / 2, -B.h(12)) if small else None)
        B.dim(P(0, 0), P(L, 0), P(L / 2, -B.h(17)))
        for li in range(S["n"]):
            B.dim(P(0, li * S["H"]), P(0, (li + 1) * S["H"]), P(-B.h(8), (li + 0.5) * S["H"]))
        M._title(B, f"{F.name_of(S['plan'], q)}: ханын угсралт", x0 + L / 2, top + B.h(6), 3.5)
        x0 += L + B.h(24)
    return B


def _outline(rs):
    """Тэгш өнцөгтүүдийн нэгдлийн гадна ирмэгүүд."""
    out = []
    for i, (a, b, c, d) in enumerate(rs):
        for k, (p, q) in enumerate((((a, b), (c, b)), ((a, d), (c, d)), ((a, b), (a, d)), ((c, b), (c, d)))):
            hor = k < 2
            v, lo, hi = (p[1], p[0], q[0]) if hor else (p[0], p[1], q[1])
            cuts = [((r[0], r[2]) if hor else (r[1], r[3])) for j, r in enumerate(rs) if j != i and (abs(r[1] - v) < 1 or abs(r[3] - v) < 1 if hor else abs(r[0] - v) < 1 or abs(r[2] - v) < 1)]
            out += [((x, v), (y, v)) if hor else ((v, x), (v, y)) for x, y in PR.jarvis_plan._subtract(lo, hi, cuts) if y - x > 1]
    return out


def detail_sheets(S, x0):
    sc, ds, out, used = 10, details(S), [], set()
    vw, vh = (PR.VIEW[2] - PR.VIEW[0]) * sc, (PR.VIEW[3] - PR.VIEW[1]) * sc
    boxes = []
    for _, fn in ds:
        C = PR.Builder(sc)
        fn(Det(C, S))
        boxes.append(M._box(C))
    groups, row, wide = [], [], 0.0
    for i, b in enumerate(boxes):
        w = b[2] - b[0] + 90
        if row and wide + w > vw - 60:
            groups.append(row)
            row, wide = [], 0.0
        row, wide = row + [i], wide + w
    groups.append(row)
    k = 0
    for g in groups:
        B, room = PR.Builder(sc), (vw - 60 - sum(boxes[i][2] - boxes[i][0] for i in g)) / (len(g) + 1)
        x = x0
        for i in g:
            bb = boxes[i]
            k += 1
            x += room
            D = Det(B, S, x - bb[0], 90 - bb[1])
            ds[i][1](D)
            used |= D.used
            M._title(B, f"{k}. {ds[i][0]}  М 1:{sc}", x + (bb[2] - bb[0]) / 2, 0, 3.0)
            x += bb[2] - bb[0]
        rows = [(str(n), LEGEND[n]) for n in sorted(D_used(S, [ds[i] for i in g]))]
        h, each = 0, math.ceil(len(rows) / 3)
        for c in range(3):
            if rows[c * each:(c + 1) * each]:
                PR._table(B, x0 + 40 + c * 1290, -190, "Материал" + (" (үргэлжлэл)" if c else ""), [("№", 9), ("Материал", 112)], rows[c * each:(c + 1) * each], row_mm=5.4)
        out.append((B, max(boxes[i][3] - boxes[i][1] for i in g) + 400 + each * 54 <= vh))
        x0 += vw * 1.5 + 15000
    return out


def D_used(S, ds):
    out = set()
    for _, fn in ds:
        D = Det(PR.Builder(10), S)
        fn(D)
        out |= D.used
    return out


def table_sheets(S, C, x0):
    out, B, x = [], PR.Builder(1), x0
    y = PR._table(B, x, 0, "Материалын тоо (гадна хана, давхар хоорондын хучилт)", [("№", 9), ("Нэр", 92), ("Нэгж", 14), ("Цэвэр", 19), ("Захиалах", 21)],
                  [(str(i), a, b, f"{c:.1f}" if c < 100 else f"{c:.0f}", f"{d:g}") for i, (a, b, c, d) in enumerate(C["rows"], 1)], row_mm=6) - 8
    for n in notes(S)[1:] + ["Суурь, дээвэр, дотор хана, цонх, хаалга орохгүй. \"Захиалах\" нь 3-15% нөөцтэй."]:
        for part in PR._wrap(n, 88):
            B.text("A-ANNO-TABL", part, (x, y), 2.5, align="l")
            y -= 4.5
        y -= 1.5
    x += 160
    cuts, per, left = sorted(C["cuts"], key=lambda r: (r[0][0], len(r[0]), r[0], r[1])), 38, 2
    for i in range(0, len(cuts), per):
        if not left:
            out.append(B)
            x0 += 385 + 15000
            B, x, left = PR.Builder(1), x0, 3
        PR._table(B, x, 0, "Хэсгүүдийн жагсаалт", [("Нэр", 32), ("Хэмжээ, мм", 34), ("Төрөл", 24), ("Тоо", 14)] if any(r[2] for r in cuts) and max(len(r[0]) for r in cuts) < 20 else
                  [("Нэр", 62), ("Хэмжээ", 28), ("Тоо", 14)], [(r[0], r[1], r[2], str(r[3])) if any(q[2] for q in cuts) and max(len(q[0]) for q in cuts) < 20 else (r[0], r[1], str(r[3])) for r in cuts[i:i + per]], row_mm=5.6)
        x, left = x + 112, left - 1
    return out + [B]


def _fit(make, x0, start=15):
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
    colors, C = register(), count(S)
    made, x0 = [], 0.0

    def add(title, B, sc):
        nonlocal x0
        made.append((title, B, sc))
        x0 = max(PR._bbox(B.ops)[2], x0) + 15000 + (PR.VIEW[2] - PR.VIEW[0]) * sc
    add("Бүтцийн 3D зураг", *_fit(lambda c, x: view_sheet(S, c, x), x0, 50))
    uniq = list(dict.fromkeys(S["walls"]))
    for w in uniq:
        add("Ханын үе давхарга" + (f" {uniq.index(w) + 1}" if len(uniq) > 1 else ""), *_fit(lambda c, x, w=w: layer_sheet(w, c, x), x0))
    for t, B, sc in hybrid().sheets(S, lambda f: _fit(f, x0)):
        add(t, B, sc)
    for i, qs in enumerate((("front", "back"), ("left", "right"))):
        B, sc = _fit(lambda c, x: side_sheet(S, qs, C, c, x), x0, 40)
        if sc > 75:
            for q in qs:
                add(f"Угсралт {F.name_of(S['plan'], q)}", *_fit(lambda c, x: side_sheet(S, (q,), C, c, x), x0, 40))
        else:
            add(f"Ханын угсралт {i + 1}", B, sc)
    got = detail_sheets(S, x0)
    for i, (B, _) in enumerate(got):
        add(f"Зангилаа {i + 1}", B, 10)
    got = table_sheets(S, C, x0)
    for i, B in enumerate(got):
        add("Материалын тоо" + (f" {i + 1}" if len(got) > 1 else ""), B, 1)
    sheets, model, bad, over = [], [], [], []
    for k, (title, B, sc) in enumerate(made):
        bb = M._box(B)
        info = {"project": project or title_of(S), "sheet_title": title, "scale": f"1:{sc}" if sc > 1 else "-", "sheet": f"{k + 1}/{len(made)}", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        sheets.append({"name": f"{k + 1:02d} {title}"[:31], "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), "sc": sc, "paper": PR.title_block(info), "bbox": bb, "ops": B.ops, "scale": info["scale"]})
        model += B.ops
        bad += PR.text_overlaps(B.ops)
        if bb[2] - bb[0] > (PR.VIEW[2] - PR.VIEW[0]) * sc + 1 or bb[3] - bb[1] > (PR.VIEW[3] - PR.VIEW[1]) * sc + 1:
            over.append(title)
    res = {"model": model, "sheets": sheets, "sc": made[0][2], "types": {}, "rgb": colors, "describe": f"{len(sheets)} хуудас, {tech(S['kind'])[0]}, хана {S['t']:.0f} мм"}
    res["checks"] = checks(S, C)
    res["checks"].append(("warn" if bad else "pass", "Бичиг давхцаагүй", f"{len(bad)} бичиг ойрхон ({', '.join(bad[:3])})" if bad else "зөв"))
    res["checks"].append(("fail" if over else "pass", "Хуудсанд багтсан", ", ".join(over) + " багтаагүй" if over else "зөв"))
    res["metal"] = {"rows": C}
    return res


def checks(S, C):
    out = [("warn", "Конструкцийн тооцоо", "хийгээгүй: даац, арматур, холбоосыг инженер батална")]
    for w in dict.fromkeys(S["walls"]):
        r = resistance(w)[0]
        out.append(("pass" if r >= R_NEED else "warn", f"Дулаан: {WALL_MN[w]}", f"R {r:.2f}, шаардлага {R_NEED} (жишиг тооцоо)"))
    miss = []
    for q in F.ORDER:                                          # хэсгүүд нийлээд даацын үеийг яг бүрхэнэ (модон каркаст үл хамаарна)
        for li, wall in enumerate(S["walls"]):
            if CORE[wall] == "stud":
                continue
            (u0, u1), (z0, z1) = span(S, q, wall), level_z(S, li)
            need = area(minus((u0, z0, u1, z1), holes_of(S, q, li)))
            parts = [r for p in C["sides"][q] if p["li"] == li and not (wall == "steelsip" and p.get("post")) for r in p["rs"]]
            have = need - sum(area(minus(r, parts)) for r in minus((u0, z0, u1, z1), holes_of(S, q, li)))
            if abs(have - need) > need * 0.004:
                miss.append(f"{F.name_of(S['plan'], q)}, {li + 1}-р давхар {(need - have) / 1e6:.2f} м²")
    out.append(("fail" if miss else "pass", "Угсралт ханыг бүрэн бүрхсэн", "; ".join(miss[:3]) or "зөв"))
    if S["kind"] == "icf":
        out.append(("warn", "Агааржуулалт", "битүү байшин тул дулаан буцаадаг агааржуулалт төлөвлөнө"))
    return out


def title_of(S):
    return f"{tech(S['kind'])[0]}, {S['W'] / 1000:g}x{S['D'] / 1000:g} м, {S['n']} давхар"


def describe(S, C):
    lines = [title_of(S) + f". Гадна хана {S['t']:.0f} мм."] + [f"{WALL_MN[w]}: R {resistance(w)[0]:.2f} (шаардлага {R_NEED}, жишиг тооцоо)." for w in dict.fromkeys(S["walls"])]
    lines.append("; ".join(f"{a}: {d:g} {b}" for a, b, c, d in C["rows"] if b in ("ш", "м³") or a.startswith(("СИП", "Мод 45", "Метал")))[:420] + ".")
    if S["assumed"]:
        lines.append("Та хэлээгүй тул миний сонгосон: " + ", ".join(S["assumed"]) + ".")
    return "\n".join(lines + [ENGINEER])


NAME, WHAT, XLSX = "Байшингийн хийц", "Байшингийн хийцийн", "baishingiin_hiits_tuuver.xlsx"
HELP = ("Хийцээ солих бол: \"sip bolgo\", \"modon karkas bolgo\", \"icf bolgo\", \"hungun blok bolgo\", \"tsutgamal beton bolgo\", \"hibrid bolgo\". Барих дараалал: \"sip baishin barih argachlal\".")
ASK = ("Байшингийн хэмжээ, хийцийг хэлээрэй. Жишээ: \"12x10 2 davhar sip hiitsiin zurag zur\". Эсвэл JARVIS-ийн зурсан планаа AutoCAD-д нээгээд \"icf hiitsiin zurag garga\" гэж бичээрэй. "
       "Хийцүүдийг харах: \"baishingiin hiits haruul\".")


def write_xlsx(S, res, path):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb, C = Workbook(), res["metal"]["rows"]

    def table(ws, head, lines):
        ws.append(head)
        for c in ws[ws.max_row]:
            c.font = Font(bold=True)
        for r in lines:
            ws.append(list(r))
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(10, min(64, max(len(str(c.value or "")) for c in col) + 2))
    ws = wb.active
    ws.title = "Материал"
    table(ws, ["Нэр", "Нэгж", "Цэвэр", "Захиалах", "Нэгж үнэ", "Дүн"], [(a, b, round(c, 1), d, None, f"=D{i}*E{i}") for i, (a, b, c, d) in enumerate(C["rows"], 2)])
    ws.append(["Нийт", "", "", "", "", f"=SUM(F2:F{ws.max_row})"])
    table(wb.create_sheet("Хэсгүүд"), ["Нэр", "Хэмжээ, мм", "Төрөл", "Тоо"], C["cuts"])
    ws = wb.create_sheet("Дулаан")
    for w in dict.fromkeys(S["walls"]):
        R, rows = resistance(w)
        table(ws, [WALL_MN[w], "Мм", "λ", "R"], [(MATS[m][0], t, k or None, round(r, 3)) for m, t, k, r in rows] + [("Нийт (гадаргуутай)", total_t(w), None, round(R, 2)), (f"Шаардлага: {R_SRC}", None, None, R_NEED), ()])
    wb.save(str(path))
    return path


# ---------- Айлын иж бүрдэлд ----------
def append(res, plan, project="", author="JARVIS"):
    """Хийц сонгосон байшингийн иж бүрдэлд ханын үе давхаргын хуудсыг нэмнэ (бүтэн хийцийн зураг нь тусдаа команд)."""
    kind = clean(plan.get("tech")).get("kind")
    if not kind:
        return res
    import jarvis_elev as EL
    register(res)
    S = from_plan(plan)
    made = [(WALL_MN[w].replace(" (2-р давхар)", ", 2 давхар"), lambda c, x, w=w: layer_sheet(w, c, x)) for w in dict.fromkeys(S["walls"])]
    ops, bad = [], []
    for title, fn in made:
        B, sc = _fit(fn, EL.right_edge(res) + 15000)
        bb = M._box(B)
        clean_title = re.sub(r"[^\w \-]", "", title)
        info = {"project": project, "sheet_title": title, "scale": f"1:{sc}", "sheet": "1/1", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        res["sheets"].append({"name": f"{len(res['sheets']) + 1:02d} {clean_title}"[:31], "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), "sc": sc, "paper": PR.title_block(info),
                              "bbox": bb, "ops": B.ops, "scale": f"1:{sc}"})
        res["model"] = res["model"] + B.ops
        bad += PR.text_overlaps(B.ops)
    EL.renumber(res)
    res["checks"] += [c for c in checks(S, count(S)) if c[1].startswith("Дулаан")] + [("warn" if bad else "pass", "Ханын хийцийн хуудас", f"{len(made)} хуудас" + (f", {len(bad)} бичиг ойрхон" if bad else ""))]
    return res


# ---------- Каталог ----------
def picture(path, keys=ORDER, title="Байшингийн ханын 6 хийц", foot="Сонгох: \"12x10 sip baishin zur\", зурсан планд \"hanaa icf bolgo\", техникийн зураг \"icf hiitsiin zurag garga\"", cols=3):
    import jarvis_roofing as R
    colors, cells = palette()[1], []
    for k in keys:
        w = levels(k, 2)
        s = layer_scene(w[0])[0] if k in TECH else hybrid().board_scene(k)
        r = min(resistance(q)[0] for q in w)
        info = PR._wrap(tech(k)[3], 44)[:2]
        cells.append((s, colors, tech(k)[0], [f"Хана {thick(k, 2):.0f} мм, R {r:.1f} (шаардлага {R_NEED})"] + info))
    return R._board(path, title, foot, cells, cols)


def listing():
    return "\n".join(f"{i}. {TECH[k][0]}, хана {thick(k):.0f} мм. {TECH[k][3]}" for i, k in enumerate(ORDER, 1)) + "\n7. Хибрид байшин: 4 хослолтой, \"hibrid baishin haruul\"."
