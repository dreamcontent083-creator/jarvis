"""JARVIS: дэлгүүр (хувцас, амьтан, гоо сайхан), салон (үсчин, гоо сайхан), массаж, спагийн интерьер.

jarvis_cafe-тэй ижил үүрэгтэй: төлөвлөлт, тавилга, тоног төхөөрөмж, шалгалт, дэлгээс, дэталь. Зургийн иж бүрдлийг
jarvis_interior.build_office угсарна. Тоног төхөөрөмжийн хэмжээ, чадал нь ердийн загварын жишиг: худалдаж авсан загварын
паспортоор солино.
"""
import math
import re

import jarvis_acadpro as PR
import jarvis_cafe as JC
import jarvis_detail as DT
import jarvis_norms as NM
import jarvis_plan
from jarvis_cafe import Loc

EQ, F, TX, G = JC.EQ, JC.F, JC.TX, JC.G

MN = {"boutique": "Хувцасны дэлгүүр", "petshop": "Амьтны дэлгүүр", "cosmetics": "Гоо сайхны бүтээгдэхүүний дэлгүүр",
      "salon": "Үсчний салон", "beauty": "Гоо сайхны салон", "massage": "Массажны газар", "spa": "Спа"}
GEN = {"boutique": "хувцасны дэлгүүрийн", "petshop": "амьтны дэлгүүрийн", "cosmetics": "гоо сайхны бүтээгдэхүүний дэлгүүрийн",
       "salon": "үсчний салоны", "beauty": "гоо сайхны салоны", "massage": "массажны газрын", "spa": "спагийн"}
RETAIL = ("boutique", "petshop", "cosmetics")
SALON = ("salon", "beauty")
BODY = ("massage", "spa")                     # хүлээн авах хэсэг, коридор, тусдаа өрөөнүүдтэй
HALL = {"boutique": "Худалдааны заал", "petshop": "Худалдааны заал", "cosmetics": "Худалдааны заал",
        "salon": "Үсчний заал", "beauty": "Гоо сайхны заал", "massage": "Хүлээн авах", "spa": "Хүлээн авах"}
UNIT = {"salon": "ажлын сандал", "beauty": "үйлчилгээний суудал, ор", "massage": "массажны ор", "spa": "массажны ор"}
TREAT, FACIAL, SAUNA, POOL, CHANGE, RELAX, SHOWER = ("Массажны өрөө", "Гоо заслын өрөө", "Саунын өрөө", "Жакузитай өрөө",
                                                     "Хувцас солих өрөө", "Тайвшрах өрөө", "Шүршүүрийн өрөө")
GROOM, LAB, STORE, WC, CORR = "Арчилгааны өрөө", "Будаг, ариутгалын өрөө", "Агуулах", "Ариун цэврийн өрөө", "Коридор"
KINDS = (("dining", ("худалдааны заал", "үсчний заал", "гоо сайхны заал")), ("treat", ("массажны өрөө", "гоо заслын өрөө")),
         ("sauna", ("саунын өрөө",)), ("pool", ("жакузи",)), ("change", ("хувцас солих",)), ("relax", ("тайвшрах өрөө",)),
         ("groom", ("арчилгааны өрөө",)), ("lab", ("будаг, ариутгал",)))       # jarvis_interior._kind эхлээд эндээс хайна

# ---------- Хүсэлтийг таних ----------
_B = r"(?<![a-zа-яёөү])"
_BEAUTY = r"(?:гоо\s*сай?хан\w*|гоо\s*сай?хн\w*|goo\s*sai?han\w*|goo\s*sai?hn\w*|beauty)"
_SHOP = r"(?:дэлгүүр|delguur|delgvvr|dalguur|shop|store|лангуу|languu|бутик|butik|boutique)"
WANT = (      # эхэнд нь илүү тодорхой нь
    ("spa", _B + r"(?:спа|spa)(?:гийн|giin|-?ийн|-?iin|\s|$|[^\wа-яёөү])"),
    ("massage", _B + r"(?:массаж|masaj|massaj|massag|масаж|иллэг|illeg)"),
    ("petshop", _B + r"(?:(?:тэжээвэр|tejeever|гэрийн|geriin)?\s*(?:амьтны|амьтан|amitn[iy]*|amitan|амьтад)\s*(?:хоолны\s*|hoolnii\s*)?" + _SHOP + r"|зоо\s*дэлгүүр|zoo\s*delguur|pet\s*-?\s*sh?op|pet\s*store|пет\s*-?\s*шоп)"),
    ("cosmetics", _B + r"(?:" + _BEAUTY + r"\s*(?:бараа\S*|baraa\S*|бүтээгдэхүү\S*|buteegdehuu\S*)?\s*" + _SHOP + r"|косметик\S*\s*" + _SHOP + r"|[ck]osm?eti[ck]\S*\s*" + _SHOP + r"|make\s*-?up\s*" + _SHOP + r"|үнэртний\s*" + _SHOP + r"|unertnii\s*" + _SHOP + r")"),
    ("boutique", _B + r"(?:(?:хувцас\S*|huvtsas\S*|huvcas\S*|huwtsas\S*|гутл\S*|gutl\S*|пүүз\S*|puuz\S*|fashion|clothing|clothes)\s*" + _SHOP + r"|бутик|butik|boutique|бүтик|шоурүүм|showroom|шоу\s*рүүм)"),
    ("salon", _B + r"(?:үсчин|үсчний|үсчнийг|uschin|uschn[iy]*|vschin|usch[iy]n|hair\s*-?\s*salon|barber\S*|барбер\S*|үс\s*засалт?\S*|us\s*zasal\S*|парикмахер\S*)"),
    ("beauty", _B + r"(?:" + _BEAUTY + r"\s*(?:салон|salon|төв|tuv|tov|үйлчилг|uilchilg|газ|gaz|газр)|маникюр|manikur|manicure|nail\s*(?:salon|bar|studio)|хумсны\s*(?:салон|газар)|humsnii\s*(?:salon|gazar)|(?:гоо\s*засл|goo\s*zasl)\S*)"),
    ("salon", _B + r"(?:салон|salon)"),
    # ямар дэлгүүр гэдгээ хэлээгүй ч хэмжээгээ хэлсэн: хувцасны дэлгүүрээр эхэлнэ (хүнс, эм, материалынх бол биш)
    ("boutique", r"^(?!.*(?:хүнс|huns|эмийн|emiin|эм\b|материал|material|барилг|barilg|тавилг|tavilg|номын|nomiin|ном\b|цэцэг|tsetseg|алт|мебель))(?=.*\d\s*[mм]?\s*[xх×*]\s*\d).*" + _B + r"(?:дэлгүүр|delguur|delgvvr)"),
)
_HARD = r"интер[ьи]?ер|interi|intery|дизайн|dizain|design|загвар|zagvar|зур(?!аг)|\bzur(?!ag)|төлөвл|tuluvl|tolovl|план|\bplan|render|рендер|autocad|автокад|sketchup|скетчап|\d\s*[mм]?\s*[xх×*]\s*\d|m2|м2|м²|мкв|дэлгээс|delgees"
JOB = re.compile(_HARD)
NOT = re.compile(r"байшин|baishin|орон сууц|oron suuts|\bhouse|вилла|villa|зочид буудал|zochid|hotel|хаана|\bhaana|ойрхон|oirhon|утасны дугаар|цаг ав|tsag av|захиал|zahial|авах уу|хямд|hyamd|хэдэн төгрөг|өрөөг|orooo?g|uruug|шиг|\bshig|нэм(?:эх|ээд|$|\s)|\bnem(?:eh|eed|$|\s)")
WORDS = ["хувцасны дэлгүүр", "huvtsasnii delguur", "бутик", "butik", "boutique", "амьтны дэлгүүр", "amitnii delguur", "pet shop", "гоо сайхан", "гоо сайхны",
         "goo saihan", "goo saihnii", "үсчин", "uschin", "uschnii", "салон", "salon", "barber", "массаж", "massaj", "massage", "спа", "spa"]
EXTRA_WORDS = [w for w in JC.EXTRA_WORDS if w not in ("хувцас", "huvtsas", "өлгүүр")]


def is_shop(plan):
    return bool(plan) and plan.get("purpose") in MN


def is_public(plan):
    """Кафе, ресторан, бар эсвэл дэлгүүр, салон, спа: тавилга, тоноглолын бүрэн иж бүрдэлтэй зураг."""
    return JC.is_food(plan) or is_shop(plan)


def detect(text):
    """Хүсэлтийн төрөл (MN-ийн түлхүүр) эсвэл None. Нэр дангаараа хангалтгүй: зурах, төлөвлөх гэсэн үг эсвэл хэмжээтэй байх ёстой."""
    t = " ".join((text or "").lower().split())
    if not JOB.search(t) or NOT.search(t):
        return None
    return next((k for k, rx in WANT if re.search(rx, t)), None)


def request(text):
    """Зурах төрөл. "Үсчинтэй оффис" мэт хүсэлтэд үндсэн барилга нь хэвээр: None."""
    t = (text or "").lower()
    kind = detect(t)
    if not kind or re.search(r"(?:оффис|офис|offis|ofis|office)(?!-?\s?(?:ийн|ын|iin|iyn))", t):
        return None
    if JC.detect(t):                                   # "кофе шоптой бутик": эхэнд бичсэн нь; ресторан, кафе бол тэр чиглэлээрээ
        first = min(m.start() for _, rx in WANT for m in [re.search(rx, t)] if m)
        food = min((m.start() for w in JC.WORDS for m in [re.search(re.escape(w), t)] if m), default=0)
        if food <= first:
            return None
    return kind


def unit_count(text):
    """Хэлсэн ажлын сандал, массажны ор, өрөөний тоо. Хэлээгүй бол 0."""
    t = (text or "").lower()
    m = re.search(r"(\d+)\s*(?:-?н\s*)?(?:ажлын\s*|ajliin\s*)?(?:сандал|sandal|үсчин|uschin|мастер|master|ор\b|оронд|ortoi|ортой|\bor\b|суудал|suudal|өрөө|uruu|oroo|хүн|hun\b)", t)
    n = int(m.group(1)) if m else 0
    return n if 0 < n < 60 else 0


# ---------- Тавилга, тоног төхөөрөмж ----------
# түлхүүр: (нэр, ханын дагуух урт, гүн, өндөр, суурийн түвшин, Вт, хүйтэн ус, халуун ус, бохирын Ø)
EQUIP = {
    "rail": ("Ханын өлгүүр, гэрэлтэй", 1200, 450, 2300, 0, 40, 0, 0, 0),
    "litshelf": ("Гэрэлтэй ханын тавиур", 1000, 350, 2300, 0, 60, 0, 0, 0),
    "petshelf": ("Ханын тавиур, тэжээл хэрэгсэл", 1000, 450, 2200, 0, 0, 0, 0, 0),
    "podium": ("Витриний тавцан", 1000, 700, 150, 0, 60, 0, 0, 0),
    "mannequin": ("Манекен", 450, 450, 1850, 150, 0, 0, 0, 0),
    "freerail": ("Дундын өлгүүр, хоёр талтай", 1300, 600, 1400, 0, 0, 0, 0, 0),
    "shoptable": ("Дэлгэцийн ширээ", 1300, 750, 850, 0, 0, 0, 0, 0),
    "gondola": ("Дундын тавиур, хоёр талтай", 1300, 750, 1400, 0, 0, 0, 0, 0),
    "glasscase": ("Шилэн лангуу, гэрэлтэй", 1300, 600, 1000, 0, 40, 0, 0, 0),
    "testbar": ("Туршилтын лангуу, тольтой", 1300, 750, 1450, 0, 80, 0, 0, 0),
    "aquarium": ("Аквариумын тавиур", 1200, 500, 1900, 0, 400, 0, 0, 0),
    "cages": ("Амьтны байр, 2 давхар", 1200, 650, 1800, 0, 60, 0, 0, 0),
    "fitting": ("Хувцас өмсөж үзэх өрөө", 1050, 1250, 2300, 0, 20, 0, 0, 0),
    "fitting_a": ("Өмсөж үзэх өрөө, тэргэнцэртэй", 2150, 1650, 2300, 0, 20, 0, 0, 0),
    "deskback": ("Кассын ард тавиур", 1800, 400, 2300, 0, 40, 0, 0, 0),
    "cashdesk": ("Касс, үйлчилгээний тавцан", 1800, 650, 1050, 0, 0, 0, 0, 0),
    "recdesk": ("Хүлээн авах тавцан", 1800, 650, 1050, 0, 40, 0, 0, 0),
    "lightbox": ("Гэрэлт зурагт хайрцаг (LED)", 1000, 120, 2300, 0, 90, 0, 0, 0),
    "till": ("Касс (POS)", 400, 400, 400, 860, 150, 0, 0, 0),
    "waitsofa": ("Хүлээлгийн буйдан", 1800, 800, 800, 0, 0, 0, 0, 0),
    "pouf": ("Зөөлөн суудал", 1100, 500, 430, 0, 0, 0, 0, 0),
    "station": ("Үсчний ажлын байр, гэрэлтэй толь", 1000, 350, 2050, 0, 1900, 0, 0, 0),
    "salonchair": ("Үсчний сандал, гидравлик", 650, 700, 950, 0, 0, 0, 0, 0),
    "washunit": ("Толгой угаах суудал", 650, 1250, 950, 0, 0, 1, 1, 50),
    "climazone": ("Хөөмий, инфра хатаагч", 700, 900, 1650, 0, 1300, 0, 0, 0),
    "nail": ("Маникюрийн ширээ", 450, 1000, 750, 0, 150, 0, 0, 0),
    "pedi": ("Педикюрийн суудал, ваннтай", 800, 1450, 1150, 0, 150, 1, 1, 50),
    "massbed": ("Массажны ор", 700, 1950, 720, 0, 0, 0, 0, 0),
    "facialbed": ("Гоо заслын ор, цахилгаан", 700, 1950, 720, 0, 200, 0, 0, 0),
    "spacab": ("Намхан шүүгээ, тос, алчуур", 1000, 420, 850, 0, 100, 0, 0, 0),
    "spasink": ("Угаалтуур, шүүгээтэй", 600, 450, 850, 0, 0, 1, 1, 50),
    "lockers": ("Хувцасны шүүгээ, цоожтой", 900, 500, 1900, 0, 0, 0, 0, 0),
    "showercab": ("Шүршүүр, шилэн хаалттай", 900, 900, 2000, 0, 0, 1, 1, 50),
    "saunabench": ("Саунын сандал, 2 түвшин", 2000, 1100, 900, 0, 0, 0, 0, 0),
    "saunaheater": ("Саунын зуух, хамгаалалттай", 550, 500, 850, 0, 9000, 0, 0, 0),
    "jacuzzi": ("Жакузи", 2100, 2100, 950, 0, 3000, 1, 1, 50),
    "lounger": ("Амралтын хэвтээ сандал", 750, 1800, 850, 0, 0, 0, 0, 0),
    "towelrack": ("Алчуурын тавиур", 800, 350, 1800, 0, 0, 0, 0, 0),
    "groomtub": ("Амьтан угаах ванн", 1250, 650, 1300, 0, 0, 1, 1, 50),
    "groomtable": ("Арчилгааны ширээ, өргөгчтэй", 1000, 600, 850, 0, 150, 0, 0, 0),
    "petdryer": ("Амьтны үс хатаагч", 500, 500, 1200, 0, 2000, 0, 0, 0),
    "labsink": ("Будгийн тавцан, угаалтууртай", 1200, 600, 900, 0, 0, 1, 1, 50),
    "steril": ("Багаж ариутгагч", 450, 380, 300, 900, 1500, 0, 0, 0),
    "laundry": ("Алчуур угаагч", 600, 600, 850, 0, 2200, 1, 0, 50),
}
TALL = {"_" + k for k, v in EQUIP.items() if v[3] + v[4] > 1300 and k not in ("mannequin", "saunaheater", "freerail", "gondola", "testbar", "climazone")}
SOCKET_Z = {k: 2150 for k in ("rail", "litshelf", "deskback", "aquarium", "cages", "lightbox")}
SOCKET_Z.update(station=1100, podium=300, saunaheater=300, massbed=300, facialbed=300, nail=300, pedi=300, jacuzzi=300, recdesk=300, petdryer=300, laundry=500)
OWN = frozenset(EQUIP)                     # энэ модулийн нэмсэн түлхүүрүүд
JC.EQUIP.update(EQUIP)
JC.TALL.update(TALL)
JC.FIXTURES.update({"_" + k: (v[0], v[8], bool(v[7]), 0 if k in ("showercab", "jacuzzi", "washunit", "pedi") else 450, 900 if k in ("showercab", "groomtub") else 550)
                    for k, v in EQUIP.items() if v[6]})
SIZED = {k for k, v in EQUIP.items() if not (v[5] or v[6]) or k in ("rail", "litshelf", "lightbox", "podium", "glasscase", "testbar", "fitting", "fitting_a", "deskback", "recdesk", "spacab", "cages")}

DESK_W, STAFF, STATION, WASH = 650, 950, 1400, 900       # тавцангийн гүн, ажилтны зай, үсчний ажлын байрны алхам, угаалгын суудлын алхам
BACK = DT.LOW_W                                          # тавцангийн намхан хэсэг (ADA 904.4.1)
WALK = 1000                                              # тавилга хоорондын үндсэн гарц
WET_WASH = 610                                           # угаалгын суудлын ард үсчин зогсох зай (Minerva: 24 инч)


def _glyph(B, key, loc, p0, q0, L, D):
    """Дээрээс харсан тэмдэг: p гүн, q ханын дагуу."""
    lay = F if key in SIZED else EQ
    b = lambda a, c, d, e, y=lay: B.pl(y, JC._rc(loc.box(p0 + a, q0 + c, p0 + d, q0 + e)))
    ln = lambda a, c, d, e, y=lay: B.line(y, loc.pt(p0 + a, q0 + c), loc.pt(p0 + d, q0 + e))
    ci = lambda a, c, r, y=lay: B.circle(y, loc.pt(p0 + a, q0 + c), r)
    if key == "mannequin":
        ci(D / 2, L / 2, L * 0.42)
        ci(D / 2, L / 2, 90)
        return
    b(0, 0, D, L)
    if key in ("rail", "freerail"):                       # өлгүүр, хувцасны зураас
        ln(D / 2, 60, D / 2, L - 60)
        n = int((L - 160) // 110)
        for k in range(n + 1):
            ln(D * 0.18, 80 + k * 110, D * 0.82, 100 + k * 110)
    elif key in ("litshelf", "petshelf", "deskback", "towelrack", "lockers"):
        n = max(1, round(L / (450 if key == "lockers" else 900)))
        for k in range(1, n):
            ln(0, L * k / n, D, L * k / n)
        if key == "lockers":
            ln(D - 60, 0, D - 60, L)
    elif key in ("gondola", "testbar"):
        ln(D / 2, 0, D / 2, L)
        if key == "testbar":
            for v in (0.27, 0.73):
                ci(D * 0.25, L * v, 90)
                ci(D * 0.75, L * v, 90)
    elif key in ("shoptable", "glasscase", "spacab", "groomtable"):
        b(60, 60, D - 60, L - 60)
    elif key == "podium":
        ln(D - 60, 0, D - 60, L)
    elif key in ("aquarium", "cages"):
        n = max(1, round(L / 600))
        for k in range(n):
            b(50, L * k / n + 30, D - 50, L * (k + 1) / n - 30)
    elif key in ("fitting", "fitting_a"):                 # гурван тал нь хана, урдаа хөшигтэй; дотор суудал, толь
        b(0, 0, D, 50)
        b(0, L - 50, D, L)
        w = 450 if key == "fitting_a" else 350
        if key == "fitting_a":
            b(50, L - 50 - w, 1150, L - 50)
        else:
            b(50, 50, 50 + w, L - 50)
        n = 8
        pts = [loc.pt(p0 + D - 30 + (25 if k % 2 else -25), q0 + 50 + (L - 100) * k / n) for k in range(n + 1)]
        B.pl(F, pts, closed=False)
    elif key in ("cashdesk", "recdesk"):
        ln(D - 300, 0, D - 300, L)
        ln(0, BACK, D, BACK)
    elif key in ("waitsofa", "pouf"):
        if key == "waitsofa":
            ln(200, 0, 200, L)
            for k in (1, 2):
                ln(200, L * k / 3, D, L * k / 3)
    elif key == "station":
        ln(60, 60, 60, L - 60)
        ln(D - 40, 60, D - 40, L - 60)
    elif key == "salonchair":
        ci(D / 2, L / 2, 210)
        ln(D - 60, 60, D - 60, L - 60)
    elif key == "washunit":
        ci(230, L / 2, 190)
        b(420, 60, D - 40, L - 60)
    elif key == "climazone":
        ci(D * 0.35, L / 2, 260)
    elif key == "pedi":
        b(60, 90, 850, L - 90)
        ci(D - 300, L / 2, 220)
    elif key in ("massbed", "facialbed"):
        ci(170, L / 2, 130)
        ln(330, 0, 330, L)
    elif key in ("spasink", "labsink"):
        ci(D / 2, L * 0.5 if key == "spasink" else L * 0.25, 170)
    elif key == "showercab":
        ln(0, 0, D, L)
        ln(0, L, D, 0)
        ci(D / 2, L / 2, 50)
    elif key == "saunabench":
        ln(D / 2, 0, D / 2, L)
        for k in range(1, 5):
            for q in (0, D / 2):
                ln(q + D / 10 * k, 30, q + D / 10 * k, L - 30)
    elif key == "saunaheater":
        b(90, 90, D - 90, L - 90)
    elif key == "jacuzzi":
        ci(D / 2, L / 2, min(L, D) * 0.42)
        ci(D / 2, L / 2, min(L, D) * 0.3)
    elif key == "lounger":
        ln(520, 0, 520, L)
    elif key == "groomtub":
        b(80, 80, D - 80, L - 80)
        ci(D / 2, L * 0.2, 35)
    elif key in ("petdryer", "laundry"):
        ci(D / 2, L / 2, min(L, D) * 0.33)
    elif key == "steril":
        ln(D - 60, 0, D - 60, L)


def _add(B, key, loc, p0, q0, L=None, D=None, solid=True):
    """Зурж, бүртгэнэ: ханын дэлгээс, ус, цахилгаан, жагсаалт, рендер бүгд B.items, B.equip-ээс авна."""
    L, D = L or EQUIP[key][1], D or EQUIP[key][2]
    _glyph(B, key, loc, p0, q0, L, D)
    box = loc.box(p0, q0, p0 + D, q0 + L)
    B.items.append(("_" + key, box, L, D))
    B.sides[box] = loc.side
    B.equip.append((key, box))
    if solid:
        JC._solid(B, box)
    return box


def _free(B, box, tall=False, front=None, windows=False):
    """Хаалга, гарц, тавилга, өмнөх ажлын зайтай давхцахгүй эсэх. front: энэ тавилгын өмнө чөлөөтэй байх зай."""
    use = getattr(B, "use", [])
    if any(PR._overlap(box, z, 10) for z in list(B.doorz) + list(B.keep) + (B.winz if tall or windows else []) + use) or any(PR._overlap(box, z) for z in B.furn):
        return False
    return front is None or not any(PR._overlap(front, z) for z in B.furn)


def _along(B, rect, side, key, n, lo=0.0, hi=None, L=None, D=None, clear=900, pitch=None, tall=None, p0=0.0, rev=False, off=0.0):
    """side хананд key-г n хүртэл ширхэг тавина. clear: урдах чөлөөтэй зай. Тавьсан [(q0, box)]."""
    loc = Loc(rect, side)
    L, D = L or EQUIP[key][1], D or EQUIP[key][2]
    hi = loc.Q if hi is None else min(hi, loc.Q)
    tall = "_" + key in TALL if tall is None else tall
    B.use = getattr(B, "use", [])
    out, q = [], float(max(lo, off))
    if loc.P < p0 + D + clear:
        return out
    while len(out) < n and q + L <= hi + 0.5:
        a = q if not rev else hi - (q - max(lo, 0)) - L
        box, front = loc.box(p0, a, p0 + D, a + L), loc.box(p0 + D, a + 20, p0 + D + clear, a + L - 20)
        if a >= -0.5 and _free(B, box, tall, front):
            _add(B, key, loc, p0, a, L, D)
            B.use.append(front)
            out.append((a, box))
            q += pitch or L
        else:
            q += 50
    return out


def _desk(B, rect, key, back=True, prefer=None, sizes=(1800, 1500, 1300)):
    """Касс / хүлээн авах тавцан: ханын тавиур, ажилтны зай, урд тавцан. Ойр нь ажилтан орох гарц. Байрлуулсан (loc, q0, L) эсвэл None."""
    B.use = getattr(B, "use", [])
    bd = EQUIP["deskback"][2] if back else 0
    for L in sizes:
        best = None
        for side in ("back", "left", "right", "front"):
            loc = Loc(rect, side)
            deep = bd + STAFF + DESK_W
            if loc.P < deep + 1100 or loc.Q < L + 800:
                continue
            for k in range(0, int((loc.Q - L) // 100) + 1):
                q = k * 100.0
                if 1 < q < 850 and 1 < loc.Q - L - q < 850:                       # хоёр талдаа ч багтахгүй нарийн
                    continue
                if q < 1 and loc.Q - L < 850:
                    continue
                gap_lo, gap_hi = q >= 850, loc.Q - L - q >= 850
                if not (gap_lo or gap_hi):
                    continue
                whole = loc.box(0, q, deep, q + L)
                front = loc.box(deep, q, deep + 1100, q + L)
                if not _free(B, whole, back, front):
                    continue
                gate = loc.box(bd, q - 800, deep, q) if gap_lo else loc.box(bd, q + L, deep, q + L + 800)
                if any(PR._overlap(gate, z) for z in B.furn):
                    continue
                score = (prefer(loc, q, L) if prefer else 0) + (0 if q < 1 or q + L > loc.Q - 1 else 0.6)
                if best is None or score < best[0]:
                    best = (score, loc, q, gate)
        if best:
            _, loc, q, gate = best
            if back:
                _add(B, "deskback", loc, 0, q, L)
            _add(B, key, loc, bd + STAFF, q, L)
            _add(B, "till", loc, bd + STAFF + 60, q + (BACK - 400) / 2, solid=False)
            B.use += [loc.box(bd, q, bd + STAFF, q + L), gate, loc.box(bd + STAFF + DESK_W, q, bd + STAFF + DESK_W + 1100, q + L)]
            B.lights += [loc.pt(bd + STAFF + DESK_W * 0.6, q + L * f) for f in ((0.2, 0.5, 0.8) if L >= 2300 else (0.27, 0.73))]
            B.desks = getattr(B, "desks", []) + [(loc.box(bd + STAFF, q, bd + STAFF + DESK_W, q + L), L)]
            return loc, q, L
    return None


def _street(B, rect):
    """Гол орох хаалгатай хана."""
    x0, y0, x1, y1 = rect
    for z in B.exits:
        if PR._overlap(z, rect):
            near = {"front": abs(z[1] - y0), "back": abs(z[3] - y1), "left": abs(z[0] - x0), "right": abs(z[2] - x1)}
            wide = {"front": z[2] - z[0], "back": z[2] - z[0], "left": z[3] - z[1], "right": z[3] - z[1]}
            return min(near, key=lambda s: (near[s] > 5, -wide[s])), z
    return "front", None


OPP = {"left": "right", "right": "left", "front": "back", "back": "front"}


def _start(B, rect):
    """Заалын эхлэл: тамбур, гол хана. (гудамжны тал, Loc)."""
    B.lights = getattr(B, "lights", [])
    B.use = getattr(B, "use", [])
    if (rect[2] - rect[0]) * (rect[3] - rect[1]) >= 45e6:
        JC.vestibule(B, rect)
    side, z = _street(B, rect)
    if z:                                                   # хаалганаас заал руу орох гол гарц хаагдахгүй
        loc = Loc(rect, side)
        _, a, _, b = loc.inv(z)
        c = (a + b) / 2
        B.use.append(loc.box(0, c - 550, min(loc.P * 0.55, 3200), c + 550))
    return side, Loc(rect, side)


def _islands(B, rect, keys, n_max, gap=WALK):
    """Заалын дундах тавилга тэгш торонд, хооронд нь gap гарцтай."""
    x0, y0, x1, y1 = rect
    W, H = x1 - x0, y1 - y0
    side = "front" if W >= H else "left"
    loc = Loc(rect, side)                                  # q урт тэнхлэгийн дагуу
    L, D = max(EQUIP[k][1] for k in keys), max(EQUIP[k][2] for k in keys)
    best = []
    for dp in range(0, 1200, 100):
        for dq in range(0, 1200, 150):
            spots = []
            p = 1300.0 + dp
            while p + D <= loc.P - 1300:
                q = 1300.0 + dq
                while q + L <= loc.Q - 1300:
                    box = loc.box(p, q, p + D, q + L)
                    if _free(B, box) and not any(PR._overlap(loc.box(p - gap + 60, q - gap + 60, p + D + gap - 60, q + L + gap - 60), z) for z in B.furn):
                        spots.append((p, q))
                    q += L + gap
                p += D + gap
            if len(spots) > len(best):
                best = spots
    for k, (p, q) in enumerate(best[:n_max]):
        key = keys[k % len(keys)]
        l, d = EQUIP[key][1], EQUIP[key][2]
        _add(B, key, loc, p + (D - d) / 2, q + (L - l) / 2)
        if key in ("shoptable", "testbar", "glasscase"):
            B.lights.append(loc.pt(p + D / 2, q + L / 2))
    return min(len(best), n_max)


def _windows_of(B, rect, side):
    """Энэ ханын гадна хаалгагүй хэсгүүд (витрин): [(q0, q1)]."""
    loc = Loc(rect, side)
    busy = []
    for z in list(B.keep) + list(B.doorz) + [b for n, b, *_ in B.items if n == "_vestibule"]:
        p0, q0, p1, q1 = loc.inv(z)
        if p0 < 800 and q1 > 0 and q0 < loc.Q and z not in B.winz:
            busy.append((q0 - 60, q1 + 60))
    return [(a, b) for a, b in jarvis_plan._subtract(0, loc.Q, busy) if b - a >= 1000]


def _retail(B, rect):
    kind = B.plan["purpose"]
    side, loc = _start(B, rect)
    area = (rect[2] - rect[0]) * (rect[3] - rect[1]) / 1e6
    back = OPP[side]
    rear = [s for s in ("left", "right", "front", "back") if s not in (side, back)]
    if kind == "boutique":                                  # өмсөж үзэх өрөө эхэлж: арын булан, тэргэнцэртэйд том нь
        n = max(1, min(5, round(area / 22)))
        opts = [(s, rev) for s in [back] + rear for rev in (False, True)]
        got = []
        for s, rev in opts:
            Q = Loc(rect, s).Q
            half = (0, Q) if s == back else ((Q * 0.35, Q) if (s in ("left", "right")) == (side == "front") else (0, Q * 0.65))
            got = _along(B, rect, s, "fitting_a", 1, *half, clear=1000, rev=rev)
            if got:
                a = got[0][0]
                w = EQUIP["fitting_a"][1]
                rest = [(a + w, Q), (0, a)] if not rev else [(0, a), (a + w, Q)]
                for lo, hi in rest:
                    if n > 1:
                        more = _along(B, rect, s, "fitting", n - 1, lo, hi, clear=1000, rev=lo < a)
                        n -= len(more)
                break
        if not got:                                         # жижиг дэлгүүр: ердийн нэг өрөө
            for s, rev in opts:
                got = _along(B, rect, s, "fitting", 1, clear=900, rev=rev)
                if got:
                    break
    far = lambda q_loc, q, L: math.dist(q_loc.pt(1200, q + L / 2), loc.pt(0, loc.Q / 2)) / -9000 + (0 if q_loc.side == back else 0.35)
    _desk(B, rect, "cashdesk", prefer=far)
    for a, b in _windows_of(B, rect, side):                 # витрин
        if kind == "petshop":
            n = int((b - a) // 1300)
            for k in range(n):
                q = a + (b - a) * (k + 0.5) / n - 650
                if _free(B, loc.box(0, q, 600, q + 1300)):
                    _add(B, "glasscase", loc, 0, q)
            continue
        L = b - a - 100
        if _free(B, loc.box(0, a + 50, 700, a + 50 + L)):
            _add(B, "podium", loc, 0, a + 50, L)
            if kind == "boutique":
                n = max(1, int(L // 1000))
                for k in range(n):
                    _add(B, "mannequin", loc, 120, a + 50 + L * (k + 0.5) / n - 225, solid=False)
    if kind == "petshop":
        for key, n in (("aquarium", 2 if area > 40 else 1), ("cages", 2 if area > 50 else 1)):
            for s in rear + [back]:
                n -= len(_along(B, rect, s, key, n, rev=s == "right"))
                if n <= 0:
                    break
    wall = {"boutique": "rail", "petshop": "petshelf", "cosmetics": "litshelf"}[kind]
    _posters(B, rect, rear + [back], wall)
    for s in rear + [back]:
        lo = 0.0
        while True:                                         # тасралтгүй хэсгүүд
            got = _along(B, rect, s, wall, 99, lo)
            if not got:
                break
            lo = got[-1][0] + EQUIP[wall][1] + 50
    mid = {"boutique": ("freerail", "shoptable"), "petshop": ("gondola",), "cosmetics": ("testbar", "gondola", "glasscase")}[kind]
    n = _islands(B, rect, mid, 14)
    if not n:
        _islands(B, rect, ("pouf",), 1, 850)
    B.display = getattr(B, "display", 0) + sum(L * (2 if k in ("_freerail", "_gondola", "_testbar") else 1) for k, b, L, _ in B.items
                                               if k in ("_rail", "_litshelf", "_petshelf", "_freerail", "_shoptable", "_gondola", "_glasscase", "_testbar", "_aquarium", "_cages") and PR._overlap(b, rect)) / 1000


def _runs(B, rect, side, D, clear, step=50):
    """Хананд D гүнтэй өндөр тавилга тавьж болох тасралтгүй хэсгүүд: [(эхлэл, төгсгөл)]."""
    loc, out, a = Loc(rect, side), [], None
    if loc.P < D + clear:
        return out
    n = int(loc.Q // step)
    for i in range(n + 1):
        q = i * step
        ok = i < n and _free(B, loc.box(0, q, D, q + step), True, loc.box(D, q, D + clear, q + step))
        if ok and a is None:
            a = q
        elif not ok and a is not None:
            out.append((a, q))
            a = None
    return out


def _posters(B, rect, sides, wall, most=2):
    """Гэрэлт зурагт хайрцаг: урт ханын тавиурын голд, тавиурын тоог аль болох багасгахгүй байрлана."""
    L, D = EQUIP[wall][1:3]
    for s in sides:
        runs = [(b - a, a, b) for a, b in _runs(B, rect, s, D, 900)]
        if not runs or most <= 0:
            continue
        run, a, b = max(runs)
        n = int(run // L)
        w = min(1000, run - (n - 1) * L if run - n * L < 700 else run - n * L)
        left = n if run - n * L >= 700 else n - 1           # хайрцагны хажууд үлдэх тавиур
        if left < 2:
            continue
        q = a + L * (left // 2)
        loc = Loc(rect, s)
        if _free(B, loc.box(0, q, EQUIP["lightbox"][2], q + w), True, loc.box(D, q + 20, D + 900, q + w - 20)):
            _add(B, "lightbox", loc, 0, q, w)
            B.use.append(loc.box(EQUIP["lightbox"][2], q + 10, 900, q + w - 10))
            most -= 1


def _poster(B, rect, sides, L=900):
    """Салон, спагийн хүлээн авах хэсэгт нэг гэрэлт хайрцаг (зай гарвал)."""
    return any(_along(B, rect, s, "lightbox", 1, L=x, clear=800) for x in (L, 700) for s in sides)


def _wait(B, rect, side, n=1):
    """Хүлээлгийн буйдан: гудамжны цонхны дор, үгүй бол хажуу хананд."""
    for s in (side, *[q for q in ("left", "right", "back", "front") if q != side]):
        for L in (1800, 1300):
            got = _along(B, rect, s, "waitsofa", n, L=L, clear=700, tall=False)
            if got:
                return True
    return False


def _stations(B, rect, sides, n, lo_hi):
    """Үсчний ажлын байрууд: толь, тавиур хананд, сандал урд нь. Алхам 1400 мм. Тавьсан тоо."""
    got = 0
    reach_ = 350 + 300 + 700 + 900                            # толь, хөлийн зай, сандал, үсчний зогсох зай
    for s in sides:
        loc = Loc(rect, s)
        if loc.P < reach_ + 200:
            continue
        lo, hi = lo_hi(s, loc)
        q = lo
        while got < n and q + STATION <= hi + 0.5:
            box, zone = loc.box(0, q + 200, 350, q + 1200), loc.box(350, q + 60, reach_, q + STATION - 60)
            if _free(B, box, True, zone) and not any(PR._overlap(zone, z) for z in list(B.keep) + list(B.doorz) if z not in B.winz) and \
                    not any(PR._overlap(zone, z) for z in B.use):
                _add(B, "station", loc, 0, q + 200)
                _add(B, "salonchair", loc, 650, q + STATION / 2 - 325)
                B.use.append(zone)
                got += 1
                q += STATION
            else:
                q += 50
    return got


def _washes(B, rect, sides, n):
    """Толгой угаах суудлууд: ард нь үсчин зогсох зайтай. Тавьсан тоо."""
    for s in sides:
        for k in range(n, 0, -1):
            loc = Loc(rect, s)
            W, D = WASH * k, WET_WASH + 1250
            for i in range(0, int(max(0, loc.Q - W) // 100) + 1):
                for q in (i * 100.0, loc.Q - W - i * 100.0):
                    zone, front = loc.box(0, q, D, q + W), loc.box(D, q, D + 800, q + W)
                    if loc.P >= D + 900 and 0 <= q and _free(B, zone, False, front):
                        for j in range(k):
                            _add(B, "washunit", loc, WET_WASH, q + WASH * j + (WASH - 650) / 2)
                        B.use += [zone, front]
                        return k
    return 0


def _salon(B, rect):
    side, loc = _start(B, rect)
    back = OPP[side]
    rear = [s for s in ("left", "right", "front", "back") if s not in (side, back)]
    area = (rect[2] - rect[0]) * (rect[3] - rect[1]) / 1e6
    want = int(B.plan.get("occupants") or 0)
    near = lambda q_loc, q, L: math.dist(q_loc.pt(1200, q + L / 2), loc.pt(0, loc.Q / 2)) / 9000 + (0.5 if q_loc.side == side else 0)
    n = want or max(2, round(area / 9))
    washes = max(1, math.ceil(n / 3))
    got = _washes(B, rect, [back] + rear, washes)
    B.washes = getattr(B, "washes", 0) + got
    _desk(B, rect, "recdesk", prefer=near, sizes=(1500, 1300))
    done = _stations(B, rect, rear + [back], n, lambda s, l: (0.0, l.Q))
    B.seats += done
    B.stations = getattr(B, "stations", 0) + done
    _wait(B, rect, side)
    if done >= n or not want:
        for s in rear + [back, side]:
            if _along(B, rect, s, "climazone", 1, clear=600, tall=False):
                break
    for s in rear + [back]:
        if _along(B, rect, s, "litshelf", 2 if area > 40 else 1, clear=800):
            break
    _nails(B, rect, [side] + rear, 1 if area > 45 else 0)
    _poster(B, rect, rear + [back])


def _nails(B, rect, sides, n):
    """Маникюрийн ширээ: хананд тулсан, хоёр талдаа сандалтай. Тавьсан тоо."""
    import jarvis_interior as I
    got, W, D = 0, 1700, 1050
    for s in sides:
        loc = Loc(rect, s)
        q = 0.0
        while got < n and q + W <= loc.Q:
            zone, front = loc.box(0, q, D, q + W), loc.box(D, q, D + 850, q + W)
            if loc.P >= D + 900 and _free(B, zone, False, front):
                c = q + W / 2
                _add(B, "nail", loc, 30, c - 225, solid=False)
                for sg in (-1, 1):
                    I._chair(B, loc.pt(530, c + sg * 520), loc.ang(0, -sg))
                JC._solid(B, zone)
                B.use.append(front)
                B.lights.append(loc.pt(530, c))
                got += 1
                q += W
            else:
                q += 50
    if got:
        JC._sched(B, ("Сандал", "450x450", 2 * got))
    return got


def _beauty(B, rect):
    side, loc = _start(B, rect)
    back = OPP[side]
    rear = [s for s in ("left", "right", "front", "back") if s not in (side, back)]
    area = (rect[2] - rect[0]) * (rect[3] - rect[1]) / 1e6
    want = int(B.plan.get("occupants") or 0)
    beds = sum(FACIAL in r["name"] for lv in B.plan["levels"] for r in lv["rooms"])
    n = max(2, want - beds) if want else max(3, round(area / 9))
    near = lambda q_loc, q, L: math.dist(q_loc.pt(1200, q + L / 2), loc.pt(0, loc.Q / 2)) / 9000 + (0.5 if q_loc.side == side else 0)
    pedi = 0
    for s in rear + [back]:
        pedi += len(_along(B, rect, s, "pedi", max(1, n // 3) - pedi, pitch=1100, clear=700, tall=False, rev=s in ("left", "right") and side == "back"))
        if pedi >= max(1, n // 3):
            break
    _desk(B, rect, "recdesk", prefer=near, sizes=(1500, 1300))
    nails = _nails(B, rect, rear + [side, back], n - pedi)
    B.seats += nails + pedi
    B.nails, B.pedis = nails, pedi
    _wait(B, rect, side)
    for s in rear + [back]:
        if _along(B, rect, s, "litshelf", 3 if area > 40 else 2, clear=800):
            break
    _poster(B, rect, rear + [back])
    _islands(B, rect, ("pouf",), 2, 900)


def _reception(B, rect):
    side, loc = _start(B, rect)
    area = (rect[2] - rect[0]) * (rect[3] - rect[1]) / 1e6
    near = lambda q_loc, q, L: math.dist(q_loc.pt(1200, q + L / 2), loc.pt(0, loc.Q / 2)) / -9000 + (0.5 if q_loc.side == side else 0)
    _desk(B, rect, "recdesk", prefer=near, sizes=(2200, 1800, 1500, 1300))
    _wait(B, rect, side)
    if area > 22:
        _wait(B, rect, side)
    for s in ("left", "right", "back", "front"):
        if s != side and _along(B, rect, s, "litshelf", 2 if area > 18 else 1, clear=800):
            break
    _poster(B, rect, [s for s in ("back", "left", "right") if s != side])


def _treat(B, rect, facial):
    """Массаж, гоо заслын өрөө: ор өрөөний голд, толгой талдаа хананаас 600 мм; том өрөөнд хоёр ор."""
    x0, y0, x1, y1 = rect
    W, H = x1 - x0, y1 - y0
    key = "facialbed" if facial else "massbed"
    b, l = EQUIP[key][1], EQUIP[key][2]
    doors = [z for z in B.doorz if z not in B.winz and PR._overlap(z, rect)]
    best = None
    for s in ("back", "front", "left", "right"):
        loc = Loc(rect, s)
        if loc.P < l + 500 or loc.Q < b + 1000:
            continue
        two = loc.Q >= 2 * b + 3 * 850 and not facial
        qs = [loc.Q / 2 - b / 2] if not two else [loc.Q / 3 - b / 2 - 60, loc.Q * 2 / 3 - b / 2 + 60]
        for head in (600, 450, 300, 100):
            if loc.P < head + l + 300:
                continue
            boxes = [loc.box(head, q, head + l, q + b) for q in qs]
            if any(PR._overlap(bx, z) for bx in boxes for z in doors + list(B.keep)):
                continue
            side_free = min(qs[0], loc.Q - qs[-1] - b)
            door_far = min((math.dist(loc.pt(0, loc.Q / 2), ((z[0] + z[2]) / 2, (z[1] + z[3]) / 2)) for z in doors), default=0)
            score = (len(qs), min(side_free, 1150), head, door_far)
            if best is None or score > best[0]:
                best = (score, loc, head, qs)
            break
    if not best:
        return 0
    (_, free, *_), loc, head, qs = best
    for q in qs:
        _add(B, key, loc, head, q)
        if q == qs[0]:
            B.bedside = getattr(B, "bedside", []) + [free]
    B.use = getattr(B, "use", []) + [loc.box(max(0, head - 450), max(0, qs[0] - 600), head + l + 200, qs[-1] + b + 600)]
    use, B.use = B.use, []
    order = [OPP[loc.side], *[s for s in ("left", "right", "front", "back") if s not in (loc.side, OPP[loc.side])], loc.side]
    for k, L in (("spasink", 600), ("spacab", 1000), ("spacab", 700)):
        if k == "spacab" and any(n == "_spacab" and PR._overlap(bx, rect) for n, bx, *_ in B.items):
            continue
        for s in order:
            if _along(B, rect, s, k, 1, L=L, clear=500, tall=False, off=40) or _along(B, rect, s, k, 1, L=L, clear=500, tall=False, off=40, rev=True):
                break
    B.use = use
    B.seats += len(qs)
    B.beds = getattr(B, "beds", 0) + len(qs)
    return len(qs)


def _sauna(B, rect):
    x0, y0, x1, y1 = rect
    doors = [z for z in B.doorz if z not in B.winz and PR._overlap(z, rect)]
    dc = ((doors[0][0] + doors[0][2]) / 2, (doors[0][1] + doors[0][3]) / 2) if doors else ((x0 + x1) / 2, y0)
    far = sorted(("back", "front", "left", "right"), key=lambda s: -math.dist(Loc(rect, s).pt(0, Loc(rect, s).Q / 2), dc))
    for s in far:
        loc = Loc(rect, s)
        for D in (1100, 1000, 600):
            box = loc.box(0, 0, D, loc.Q)
            if loc.P >= D + 1100 and _free(B, box):
                _add(B, "saunabench", loc, 0, 0, loc.Q, D)
                break
        else:
            continue
        break
    for s in (*far[::-1],):
        if _along(B, rect, s, "saunaheater", 1, clear=300, tall=False, off=80) or _along(B, rect, s, "saunaheater", 1, clear=300, tall=False, off=80, rev=True):
            break


def _pool(B, rect):
    x0, y0, x1, y1 = rect
    W, H = x1 - x0, y1 - y0
    B.use = getattr(B, "use", [])
    for a in (2300, 2100, 1900, 1700):
        best = None
        for s in ("back", "left", "right", "front"):
            loc = Loc(rect, s)
            for q in ((loc.Q - a) / 2, 700.0, loc.Q - a - 700.0):
                box = loc.box(350, q, 350 + a, q + a)
                if loc.P >= a + 350 + 1000 and q >= 500 and loc.Q - q - a >= 500 and _free(B, box):
                    score = -abs(q - (loc.Q - a) / 2) + (500 if loc.Q >= loc.P else 0)
                    if best is None or score > best[0]:
                        best = (score, loc, q)
        if best:
            _, loc, q = best
            _add(B, "jacuzzi", loc, 350, q, a, a)
            B.use.append(loc.box(350 + a, q, 350 + a + 900, q + a))
            break
    for s in ("left", "right", "front", "back"):
        if len([1 for n, b, *_ in B.items if n == "_lounger" and PR._overlap(b, rect)]) >= 2:
            break
        _along(B, rect, s, "lounger", 2, pitch=950, clear=600, tall=False, off=80)
    for s in ("left", "right", "front", "back"):
        if _along(B, rect, s, "towelrack", 1, clear=600):
            break


def _fill(B, rect, jobs):
    """jobs: [(түлхүүр, тоо, урдах зай, алхам)] хана дагуу аль багтах талд."""
    miss = []
    order = sorted(("back", "left", "right", "front"), key=lambda s: -Loc(rect, s).Q)
    for key, n, clear, pitch in jobs:
        left = n
        for s in order:
            for rev in (False, True):
                if left > 0:
                    left -= len(_along(B, rect, s, key, left, clear=clear, pitch=pitch, off=40, rev=rev))
        if left == n:
            miss.append(EQUIP[key][0])
    B.missing = getattr(B, "missing", []) + miss


def furniture(B, rect, room, door_zones):
    """jarvis_interior.furniture-ийн дэлгүүр, салон, спагийн хувилбар."""
    import jarvis_interior as I
    if not hasattr(B, "ws"):
        B.ws, B.seats, B.mseats, B.open_seats, B.open_area, B.equip = [], 0, 0, 0, 0.0, []
        B.lights, B.use, B.missing = [], [], []
    k = I._kind(room["name"])
    kind = B.plan["purpose"]
    x0, y0, x1, y1 = rect
    area = (x1 - x0) * (y1 - y0) / 1e6
    deep = 800 if k in ("dining", "reception") else 600        # нөгөө тал руугаа нээгддэг хаалганы өмнөх зай ч чөлөөтэй
    for z in list(B.doorz):
        for hit, box in ((z[0] < x0 and abs(z[2] - x0) < 150, (x0, z[1], x0 + deep, z[3])), (z[2] > x1 and abs(z[0] - x1) < 150, (x1 - deep, z[1], x1, z[3])),
                         (z[1] < y0 and abs(z[3] - y0) < 150, (z[0], y0, z[2], y0 + deep)), (z[3] > y1 and abs(z[1] - y1) < 150, (z[0], y1 - deep, z[2], y1))):
            if hit and PR._overlap(box, rect):
                B.keep.append(box)
    if k == "dining":
        (_retail if kind in RETAIL else _beauty if kind == "beauty" else _salon)(B, rect)
        B.open_area += area
    elif k == "reception":
        _reception(B, rect)
        B.open_area += area
    elif k == "treat":
        if not _treat(B, rect, "заслын" in room["name"].lower()):
            B.missing.append(EQUIP["massbed"][0])
    elif k == "sauna":
        _sauna(B, rect)
    elif k == "pool":
        _pool(B, rect)
    elif k == "change":
        _fill(B, rect, [("lockers", max(2, min(6, int(area // 2.5))), 900, None), ("pouf", 1, 500, None)])
    elif k == "relax":
        _fill(B, rect, [("lounger", max(2, min(5, int(area // 5))), 700, 1150), ("towelrack", 1, 600, None)])
    elif k == "groom":
        _fill(B, rect, [("groomtub", 1, 900, None), ("groomtable", 1, 800, None), ("petdryer", 1, 600, None)])
    elif k == "lab":
        _fill(B, rect, [("labsink", 1, 800, None), ("laundry", 1, 600, None), ("towelrack", 1, 600, None)])
        sink = next(((b, B.sides[b]) for n, b, *_ in B.items if n == "_labsink" and PR._overlap(b, rect)), None)
        if sink:
            loc = Loc(rect, sink[1])
            _add(B, "steril", loc, 60, loc.inv(sink[0])[1] + 700, solid=False)
    elif k == "wc" and "шүршүүр" in room["name"].lower():
        _fill(B, rect, [("showercab", max(1, min(4, int(area // 3))), 700, 950)])
        PR._place_items(B, rect, [(PR._basin, 500, 400, "A-FLOR-SANT", True)], list(B.doorz) + list(B.keep) + list(B.furn))
    elif k == "wc":
        return JC.furniture(B, rect, room, door_zones)
    elif k in ("storage", "server"):
        I._put(B, rect, [(I._shelf, 1200, 450, True)])
        I._put_after(B, rect, [(I._shelf, 1200, 450, True)] * 3)
        if kind in BODY and area > 6:
            _fill(B, rect, [("laundry", 1, 600, None)])
    elif k == "manager" or "ажилтн" in room["name"].lower():
        return JC.furniture(B, rect, room, door_zones)
    return True


# ---------- Төлөвлөлт (AI-гүй, тавилгаар нь шалгаж сонгоно) ----------
SPAN = {"hall": ((4.5, 32.0), (5.0, 22.0)), "body": ((8.5, 30.0), (5.0, 12.5))}      # заалтай: (гудамжны өргөн, гүн); өрөөнүүдтэй: (урт, богино тал)
DEFAULT = {"boutique": (12, 8), "petshop": (12, 9), "cosmetics": (10, 8), "salon": (10, 9), "beauty": (11, 8), "massage": (15, 10), "spa": (19, 10)}
CORRIDOR = 1.5


def _r(name, x, y, w, d):
    return {"name": name, "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "d": round(d, 2)}


def _stretch(items, total):
    """[(нэр, хамгийн бага, дээд)] → өргөнүүд, нийлбэр нь total. Илүү зайг дээд хэмжээ хүртэл, дараа нь тэнцүү хуваана."""
    w = [a for _, a, _ in items]
    left = total - sum(w)
    room = [b - a for _, a, b in items]
    if sum(room) > 0:
        k = min(1.0, left / sum(room))
        w = [a + r * k for a, r in zip(w, room)]
        left = total - sum(w)
    big = sum(b for *_, b in items)
    return [round(a + left * b / big, 2) for a, (_, _, b) in zip(w, items)] if left > 0.005 else [round(a, 2) for a in w]


def _service(kind, W, D, n, side):
    """Арын хэсгийн өрөөнүүд: [(нэр, хамгийн бага, дээд урт)]. Сүүлийнх нь багтахгүй бол хасагдана."""
    length = D if side else W
    big = W * D
    if kind == "petshop":
        rooms = [(STORE, 2.3, 4.0), (WC, 2.2, 2.5)] + ([(GROOM, 2.8, 4.0)] if big >= 75 else [])
    elif kind == "salon":
        rooms = [(LAB, 2.2, 3.2), (WC, 2.2, 2.6)] + ([(STORE, 1.9, 3.0)] if big >= 85 else [])
    elif kind == "beauty":
        k = 2 if big >= 130 or n >= 8 else 1
        rooms = [(LAB, 2.1, 2.8), (WC, 2.2, 2.5)] + [(FACIAL + (f" {i + 1}" if k > 1 else ""), 2.9, 3.8) for i in range(k)]
    else:
        rooms = [(STORE, 2.3, 4.5), (WC, 2.2, 2.5)]
    if kind not in SALON and length > 11.5:          # том дэлгүүр: ажилтны өрөө, их урттай бол техникийн өрөө
        rooms += [("Ажилтны өрөө", 2.6, 4.0)] + ([("Техникийн өрөө", 2.0, 3.0)] if length > 15 else [])
    if big >= 200:                                   # олон зочинтой: эр, эм тусдаа (БНбД 31-03-22, 5.14.1)
        k = next(i for i, q in enumerate(rooms) if q[0] == WC)
        rooms[k:k + 1] = [(WC + " (эр)", 2.1, 2.4), (WC + " (эм)", 2.1, 2.4)]
    while sum(a for _, a, _ in rooms) > length + 1e-6 and len(rooms) > 2:
        rooms.pop()
    return rooms if sum(a for _, a, _ in rooms) <= length + 1e-6 else None


def _hall_plan(W, D, kind, n, side, b, frac):
    """Заалтай төрлүүд. side: туслах өрөөнүүд зүүн талд (True) эсвэл ард. b: туслах хэсгийн гүн. frac: орох хаалганы байр (0-1)."""
    from jarvis_interior import _windows
    rooms = _service(kind, W, D, n, side)
    if not rooms:
        return None
    hw, hd = (W - b, D) if side else (W, D - b)
    if hw < 3.9 or hd < 3.9:
        return None
    sizes = _stretch(rooms, D if side else W)
    if kind not in SALON and max(sizes) > (6.5 if W * D < 200 else 11) or max(sizes) > 7.5:            # хэт урт агуулах
        return None
    out, at = [], 0.0
    x0 = b if side else 0.0
    ops = []
    for i, ((name, _, _), s) in enumerate(zip(rooms, sizes)):
        s = round((D if side else W) - at, 2) if i == len(rooms) - 1 else s
        out.append(_r(name, 0, at, b, s) if side else _r(name, at, D - b, s, b))
        wall = "left" if side else "back"
        if i == 0:                                                       # ачаа, ажилтны хаалга
            ops.append({"type": "door", "side": wall, "pos": round(at + 0.6, 2), "width": 1.0})
        elif FACIAL in name or name == GROOM:
            ops.append({"type": "window", "side": wall, "pos": round(at + s / 2 - 0.6, 2), "width": 1.2})
        at = round(at + s, 2)
    out.append(_r(HALL[kind], x0, 0, hw, hd))
    people = hw * hd / (5.6 if kind in RETAIL else 13.9)                   # IBC 1004.5
    dw = 1.2 if people > 24 or W * D > 90 else 1.0
    pos = round(min(max(x0 + hw * frac - dw / 2, x0 + 0.5), W - dw - 0.5), 2)
    ops.append({"type": "door", "side": "front", "pos": pos, "width": dw})
    for a, b_ in ((x0 + 0.25, pos - 0.45), (pos + dw + 0.45, W - 0.45)):
        if b_ - a >= 1.6:
            ops += _windows("front", a, b_, 3.0, 2.4)
    if people > 49:
        ops.append({"type": "door", "side": "right", "pos": round(hd - 1.9, 2), "width": 1.2})
    return jarvis_plan.normalize({"w": W, "d": D, "floors": 1, "storey": 3.5, "wall": 0.38, "roof": "flat", "purpose": kind, "occupants": n,
                                  "levels": [{"rooms": out, "openings": ops}]})


def _body_plan(L, S, kind, n, rw, street):
    """Массаж, спа: баруун талд хүлээн авах, зүүн тийш коридор, хоёр талд нь өрөөнүүд. street: орох хаалга аль талд (front | right)."""
    from jarvis_interior import _windows
    X = round(L - rw, 2)
    two = S >= 8.0
    c0 = round((S - CORRIDOR) / 2, 2) if two else 0.0
    c1 = round(c0 + CORRIDOR, 2)
    if S - c1 < 2.9 or X < 4.5:
        return None
    tr = (TREAT, 3.35, 3.8)
    if kind == "spa":
        top = [(CHANGE, 2.6, 3.4), (SHOWER, 2.2, 2.8), (SAUNA, 2.4, 3.0), (POOL, 4.0, 5.2)]
        low, spare = [(WC, 2.2, 2.5)], [(STORE, 1.8, 2.4)]
        if sum(a for _, a, _ in top) > X:
            top = [q for q in top if q[0] != POOL] if n or X < 9.6 else top
        if sum(a for _, a, _ in top) > X:
            return None
    else:
        top, low, spare = [(SHOWER, 2.0, 2.6), (WC, 2.2, 2.5)], [], [(STORE, 1.8, 2.6)]
    if not two:
        if kind == "spa":
            return None
        top, low = top + spare, []
    else:
        low += spare
    rows = [top, low] if two else [top]
    left, made = n or 99, 0
    free = [X - sum(a for _, a, _ in q) for q in rows]
    for i in (range(len(rows))):
        k = min(left, int((free[i] + 1e-6) // tr[1]))
        rows[i] = [tr] * k + rows[i]
        left, made = left - k, made + k
    if not made:
        return None
    if n and left and two:                                  # агуулахын оронд нэг өрөө нэмэх шаардлагагүй: том хэмжээг better_size санал болгоно
        pass
    rooms, ops, i = [_r(CORR, 0, c0, X, CORRIDOR)], [], 0
    for q, (y, d) in zip(rows, ((c1, S - c1), (0.0, c0))):
        q = [(q[0][0], q[0][1] + 0.2, q[0][2] + 0.3)] + q[1:]             # булангийн өрөө: гадна хана зузаан
        at, sizes = 0.0, _stretch(q, X)
        for k, ((name, *_), s) in enumerate(zip(q, sizes)):
            s = round(X - at, 2) if k == len(q) - 1 else s
            if name == TREAT:
                i += 1
                name = f"{TREAT} {i}" if made > 1 else TREAT
            rooms.append(_r(name, at, y, s, d))
            if TREAT in name or name in (RELAX, POOL):
                w = min(1.5, s - 1.2)
                ops.append({"type": "window", "side": "back" if y else "front", "pos": round(at + (s - w) / 2, 2), "width": round(w, 2)})
            at = round(at + s, 2)
    rear = 3.4 if S >= 8.4 else 0.0
    if rear:
        rooms.append(_r(RELAX if kind == "spa" else "Ажилтны өрөө", X, S - rear, rw, rear))
        ops += _windows("back", X + 0.4, L - 0.5, 3.2, 1.8)
    rooms.append(_r(HALL[kind], X, 0, rw, S - rear))
    dw = 1.2
    if street == "front":
        pos = round(L - 0.6 - dw, 2)
        ops.append({"type": "door", "side": "front", "pos": pos, "width": dw})
        if pos - 0.4 - X > 1.4:
            ops += _windows("front", X + 0.2, pos - 0.3, 2.8, 2.2)
        ops += _windows("right", 1.2, S - rear - 0.3, 3.0, 2.0)
    else:
        pos = round(0.7, 2)
        ops.append({"type": "door", "side": "right", "pos": pos, "width": dw})
        ops += _windows("right", pos + dw + 0.4, S - rear - 0.2, 3.0, 2.2)
    if X > 3:
        ops.append({"type": "door", "side": "left", "pos": round(c0 + 0.45 if two else c0 + 0.5, 2), "width": 0.9 if two else 0.9})
    p = jarvis_plan.normalize({"w": L, "d": S, "floors": 1, "storey": 3.3, "wall": 0.38, "roof": "flat", "purpose": kind, "occupants": n,
                               "levels": [{"rooms": rooms, "openings": ops}]})
    return p if street == "front" else JC._turn(p)


def in_range(w, d, kind):
    if kind in BODY:
        (a, b), (c, e) = SPAN["body"]
        return a <= max(w, d) <= b and (c if kind == "massage" else 8.0) <= min(w, d) <= e
    (a, b), (c, e) = SPAN["hall"]
    return a <= w <= b and c <= d <= e


def measure(plan):
    """(шалгалтын мөрүүд, нэгжийн тоо, [B]): хуудасгүй, зөвхөн тавилга тавьж үзнэ."""
    import jarvis_interior as I
    types, grid = PR.opening_types(plan), PR.shared_axes(plan)
    floors = [PR.floor_ops(plan, i, 100, types, grid=grid, furniture_fn=I.furniture, tables=False) for i in range(len(plan["levels"]))]
    return checks(plan, floors), sum(getattr(B, "seats", 0) for B, _ in floors), [B for B, _ in floors]


def shop_plan(w, d, kind, n=0):
    """w×d м (гадна), гудамж урд талд. Боломжит байрлалуудыг тавилгатай нь зурж үзээд хамгийн сайныг авна. Тохирохгүй хэмжээнд None."""
    if not in_range(w, d, kind):
        return None
    tries = []
    if kind in BODY:
        L, S = max(w, d), min(w, d)
        for q in (0.3, 0.26, 0.34):
            tries.append(_body_plan(L, S, kind, n, round(max(3.7, min(6.0, L * q)), 1), "front" if w >= d else "right"))
    else:
        deep = (3.6, 3.2) if kind == "beauty" else (2.6, 3.0)
        for side in (False, True):
            for b in deep if min(w, d) > 6 else (2.4,):
                for frac in (0.5, 0.22, 0.78):
                    tries.append(_hall_plan(w, d, kind, n, side, b, frac))
    best = None
    for p in tries:
        if p is None:
            continue
        chk, got, Bs = measure(p)
        bad = sum({"fail": 12, "warn": 2}.get(c[0], 0) for c in chk)
        gain = sum(getattr(B, "display", 0) for B in Bs) if kind in RETAIL else 5 * (min(got, n) if n else got)
        if best is None or gain - bad > best[0] + 1e-6:
            best = (gain - bad, p)
    return best and best[1]


def better_size(w, d, kind, n):
    """n ажлын байр, ор багтах хамгийн бага хэмжээ: богино талыг хэвээр үлдээж уртасгана."""
    if kind in RETAIL:
        return None
    for k in range(1, 15):
        q = (w + k, d) if w >= d else (w, d + k)
        if not in_range(*q, kind):
            return None
        p = shop_plan(*q, kind, n)
        if p and measure(p)[1] >= n:
            return q
    return None


def default_size(kind, n=0):
    w, d = DEFAULT[kind]
    if n and kind not in RETAIL:
        p = shop_plan(w, d, kind, n)
        if not p or measure(p)[1] < n:
            return better_size(w, d, kind, n) or (w, d)
    return w, d


def name_rooms(plan):
    """AI өөрөөр нэрлэсэн өрөөг тавилга, шалгалт таних нэртэй болгоно."""
    import jarvis_interior as I
    if not is_shop(plan):
        return plan
    kind = plan["purpose"]
    rooms = [r for lv in plan["levels"] for r in lv["rooms"]]
    swap = ((r"сауна|\bсаун\b", SAUNA), (r"жакузи|бассейн", POOL), (r"массаж", TREAT), (r"косметолог|нүүр будалт|гоо\s*засал", FACIAL),
            (r"хувцас сольж|хувцасны өрөө|гардероб", CHANGE), (r"амрах|амралт|релакс", RELAX), (r"^шүршүүр|душ", SHOWER))
    num = {}
    for r in rooms:
        if I._kind(r["name"]) != "other":
            continue
        for rx, name in swap:
            if re.search(rx, r["name"].lower()):
                num[name] = num.get(name, 0) + 1
                r["name"] = name + (f" {num[name]}" if num[name] > 1 else "")
                break
    main = "reception" if kind in BODY else "dining"
    if not any(I._kind(r["name"]) == main for r in rooms):
        hall = [r for r in plan["levels"][0]["rooms"] if "заал" in r["name"].lower()] or \
            [r for r in plan["levels"][0]["rooms"] if I._kind(r["name"]) in ("other", "open", "reception")]
        if hall:
            max(hall, key=lambda r: r["w"] * r["d"])["name"] = HALL[kind]
    return plan


# ---------- Шалгалт ----------
def reach(B, rect):
    """Гол оролтоос 915 мм гарцаар (ADA 403.5.1): (хүрэхгүй тавилгын нэрс, хүрэхгүй хаалганы тоо)."""
    x0, y0, x1, y1 = rect
    r, st = 457, 100
    side, z = _street(B, rect)
    if z is None:
        return [], 0
    vest = next((b for n, b, *_ in B.items if n == "_vestibule" and PR._overlap(b, rect)), None)
    solid = [b for b in B.furn if PR._overlap(b, rect)] + ([vest] if vest else [])
    nx, ny = int((x1 - x0) // st) + 1, int((y1 - y0) // st) + 1
    ok = {(i, j) for i in range(nx) for j in range(ny)
          if x0 + r <= x0 + i * st <= x1 - r and y0 + r <= y0 + j * st <= y1 - r and all(
              max(b[0] - x0 - i * st, 0, x0 + i * st - b[2]) ** 2 + max(b[1] - y0 - j * st, 0, y0 + j * st - b[3]) ** 2 >= (r - 8) ** 2 for b in solid)}
    loc = Loc(rect, side)
    src = loc.inv(vest or z)
    c = loc.pt(min(loc.P - r, (src[2] if vest else 0) + r + 50), (src[1] + src[3]) / 2)
    todo = sorted(ok, key=lambda p: math.dist((x0 + p[0] * st, y0 + p[1] * st), c))[:1]
    seen = set()
    while todo:
        p = todo.pop()
        if p in seen:
            continue
        seen.add(p)
        todo += [q for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)) if q in ok and q not in seen]
    pts = [(x0 + i * st, y0 + j * st) for i, j in seen]
    gap = lambda b: min((max(b[0] - x, 0, x - b[2]) + max(b[1] - y, 0, y - b[3]) for x, y in pts), default=9e9)
    skip = ("_lightbox", "_station", "_deskback", "_till", "_mannequin", "_podium", "_vestibule", "_steril")
    lost = [EQUIP[n[1:]][0] for n, b, *_ in B.items if n[1:] in EQUIP and n not in skip and PR._overlap(b, rect) and gap(b) > 700]
    doors = [d for d in B.doorz if d not in B.winz and PR._overlap(d, rect) and not PR._overlap(d, z)]
    return lost, sum(gap(d) > 500 for d in doors)


def _metrics(plan, floors):
    import jarvis_interior as I
    m = I._metrics(floors)
    Bs = [B for B, _ in floors]
    keys = [k for B in Bs for k, _ in getattr(B, "equip", [])]
    total = lambda k: sum(getattr(B, k, 0) for B in Bs)
    rooms = [(rect, r, B) for B in Bs for rect, r, _, _ in B.room_rects]
    kinds = [I._kind(r["name"]) for _, r, _ in rooms]
    treat = [(min(q[2] - q[0], q[3] - q[1]), max(q[2] - q[0], q[3] - q[1])) for (q, r, _), k in zip(rooms, kinds) if k == "treat"]
    fit_a = [b for B in Bs for n, b, *_ in B.items if n == "_fitting_a"]
    sauna = [(q, [b for b in B.furn if PR._overlap(b, q)]) for (q, r, B), k in zip(rooms, kinds) if k == "sauna"]
    m.update(keys=keys, kinds=kinds, display=total("display"), stations=total("stations"), washes=total("washes"), nails=total("nails"), pedis=total("pedis"),
             beds=total("beds"), treat=treat, bedside=min([v for B in Bs for v in getattr(B, "bedside", [])], default=0), fit=keys.count("fitting") + len(fit_a),
             fit_a=len(fit_a), sauna=[(NM.turning_ok(q, s), any(n == "_saunabench" and PR._overlap(b, q) for B in Bs for n, b, *_ in B.items)) for q, s in sauna],
             desk=max([L for B in Bs for _, L in getattr(B, "desks", [])], default=0), vest=any(n == "_vestibule" for B in Bs for n, *_ in B.items),
             missing=[x for B in Bs for x in getattr(B, "missing", [])], area=sum((q[2] - q[0]) * (q[3] - q[1]) / 1e6 for q, _, _ in rooms),
             gross=plan["w"] * plan["d"] * len(plan["levels"]), sinks=sum(keys.count(k) for k in ("spasink", "labsink")))
    hall = [(q, B) for (q, r, B), k in zip(rooms, kinds) if k == ("reception" if plan["purpose"] in BODY else "dining")]
    m["reach"] = reach(hall[0][1], hall[0][0]) if hall else ([], 0)
    return m


def count_text(plan, m):
    kind = plan["purpose"]
    if kind in RETAIL:
        return f"{m['display']:.0f} м дэлгэцийн урт (өлгүүр, тавиур)" + (f", өмсөж үзэх өрөө {m['fit']}" if kind == "boutique" else "")
    if kind == "salon":
        return f"{m['stations']} үсчний ажлын сандал, {m['washes']} угаалгын суудал" + (f", маникюр {m['nails'] or m['keys'].count('nail')}" if m["keys"].count("nail") else "")
    if kind == "beauty":
        return f"маникюр {m['nails']}, педикюр {m['pedis']}, гоо заслын ор {m['beds']}"
    return f"{m['beds']} массажны ор, {len(m['treat'])} өрөө" + ("" if kind == "massage" else f", саун {m['kinds'].count('sauna')}, жакузи {m['keys'].count('jacuzzi')}")


def checks(plan, floors):
    """Тавилга, гарц, хүртээмж: зурсан тавилгаар, эх сурвалжтай."""
    m = _metrics(plan, floors)
    kind, want, got = plan["purpose"], int(plan.get("occupants") or 0), m["seats"]
    text = count_text(plan, m)
    if kind in RETAIL:
        out = [("pass" if m["display"] >= 6 else "warn", "Бараа дэлгэх урт", text)]
    elif want:
        out = [("pass" if got >= want else "fail", f"{want} {UNIT[kind]} багтсан", text + ("" if got >= want else f"; {want - got} нь багтсангүй"))]
    else:
        out = [("pass" if got else "fail", UNIT[kind].capitalize(), text + "; тоо хэлээгүй тул багтаамжаар")]
    lost, doors = m["reach"]
    out.append(("fail" if doors else "warn" if lost else "pass", "Оролтоос 915 мм гарцаар тавилга, хаалга бүрд хүрнэ",
                (f"хүрэхгүй: {', '.join(sorted(set(lost))[:3])}" if lost else "бүгдэд хүрнэ") + (f", {doors} хаалга хаагдсан" if doors else "") + f" [{NM.tag('ada_table')}]"))
    if m["missing"]:
        out.append(("warn", "Тавилга, төхөөрөмж", "багтсангүй: " + ", ".join(sorted(set(m["missing"])))))
    return out + NM.shop_checks(plan, m, kind in RETAIL)


def capacity_text(plan):
    chk, got, _ = measure(plan)
    lines = [f"{GEN[plan['purpose']].capitalize()} шалгалт (хаалтанд нь эх сурвалж):"] + PR.checks_text(chk).splitlines()
    want = int(plan.get("occupants") or 0)
    if want > got and plan["purpose"] not in RETAIL:
        size = better_size(plan["w"], plan["d"], plan["purpose"], want)
        lines.append(f"→ Энэ хэмжээнд {got} {UNIT[plan['purpose']]} багтана. " + (f"{want}-д ~{size[0]:g}×{size[1]:g} м тохиромжтой." if size else "Илүү том талбай хэрэгтэй."))
    lines.append(f"{plan['w']:g}×{plan['d']:g} м-ийг гадна хэмжээ гэж тооцсон.")
    lines.append(NM.sources_text(plan["purpose"]))
    return "\n".join(lines)


# ---------- Таазны хуудас: jarvis_cafe-гийн зураг ----------
remember_lights, ceiling_marks, ceiling_room = JC.remember_lights, JC.ceiling_marks, JC.ceiling_room


def floor_points(B):
    """Тавцангийн доорх кассын шалны залгуур."""
    for key, box in B.equip:
        if key == "till":
            x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            B.pl("I-ELEC", [(x - 130, y - 130), (x + 130, y - 130), (x + 130, y + 130), (x - 130, y + 130)])
            B.line("I-ELEC", (x - 130, y), (x + 130, y))


# ---------- Ханын дэлгээс ----------
def elev_item(D, name, a, b, face, w, ceil):
    """Энэ модулийн тавилгын нүүр (face) эсвэл хажуу. Зурсан бол True."""
    key = name[1:]
    if key not in EQUIP:
        return False
    L, H, z0 = b - a, EQUIP[key][3], EQUIP[key][4]
    lay = F if key in SIZED else EQ
    pl = lambda *r, layer=lay: D.pl(layer, [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])])
    ln = lambda p, q, layer=lay: D.line(layer, p, q)
    top = min(z0 + H, ceil - 100)
    if key in ("mannequin",):
        c = (a + b) / 2
        D.circle(lay, (c, top - 130), 90)
        D.pl(lay, [(c - 190, top - 330), (c + 190, top - 330), (c + 130, top - 720), (c + 170, top - 950), (c + 90, z0 + 40), (c - 90, z0 + 40), (c - 170, top - 950), (c - 130, top - 720)])
        return True
    if key in ("salonchair", "washunit", "till", "climazone", "jacuzzi", "nail"):
        pl(a, z0, b, top)
        return True
    if not face:                                              # хажуугаас: хүрээ, гол шугам
        pl(a, z0, b, top)
        return True
    if key == "rail":                                         # гэрэлтэй хавтан, хоёр түвшний өлгүүр, хувцас
        pl(a, 0, b, top)
        for z in (top - 200, 1950, 1000):
            ln((a, z), (b, z))
        half = a + L / 2
        for z, lo, hi, long in ((1900, a + 40, half - 20, 750), (950, a + 40, half - 20, 700), (1900, half + 20, b - 40, 1300)):
            ln((lo, z), (hi, z))
            n = max(2, int((hi - lo) // 130))
            for k in range(n):
                u = lo + 30 + (hi - lo - 100) * k / (n - 1)
                D.pl(lay, [(u, z - 60), (u + 60, z - 60), (u + 66, z - long), (u - 6, z - long)])
    elif key in ("litshelf", "petshelf", "deskback", "towelrack"):
        pl(a, 0, b, top)
        zs = {"litshelf": (450, 800, 1150, 1500, 1850), "petshelf": (150, 600, 1050, 1450, 1850), "deskback": (900, 1300, 1650, 2000), "towelrack": (150, 550, 950, 1350)}[key]
        for z in zs:
            ln((a, z), (b, z))
        if key in ("litshelf", "deskback"):                   # доод тал хаалттай
            ln(((a + b) / 2, 100), ((a + b) / 2, zs[0]))
            ln((a, 100), (b, 100))
    elif key == "lightbox":
        pl(a + 20, 20, b - 20, top - 20)
        pl(a + 50, 50, b - 50, top - 50)
        ln((a + 50, 50), (b - 50, top - 50))
    elif key == "podium":
        pl(a, 0, b, H)
    elif key in ("aquarium", "cages"):
        pl(a, 0, b, top)
        n = max(1, round(L / 600))
        for z, h in ((650, 500), (1250, 500)) if key == "aquarium" else ((150, 750), (1000, 720)):
            for k in range(n):
                p, q = a + L * k / n + 30, a + L * (k + 1) / n - 30
                pl(p, z, q, z + h)
                if key == "cages":
                    for i in range(1, 5):
                        ln((p + (q - p) * i / 5, z), (p + (q - p) * i / 5, z + h))
                else:
                    ln((p, z + h - 60), (q, z + h - 60))
    elif key in ("fitting", "fitting_a"):
        pl(a, 0, b, top)
        pl(a + 50, 120, b - 50, 2150)
        n = max(4, int(L // 170))
        for k in range(1, n):
            ln((a + 50 + (L - 100) * k / n, 120), (a + 50 + (L - 100) * k / n, 2110))
        ln((a + 50, 2110), (b - 50, 2110))
    elif key == "station":                                    # тавцан, бие харах гэрэлтэй толь
        pl(a, 750, b, 800)
        pl(a + 60, 100, b - 60, 750)
        pl(a + 180, 850, b - 180, top)
        pl(a + 210, 880, b - 210, top - 30, layer=G)
    elif key == "waitsofa":
        pl(a, 100, b, H)
        ln((a, 420), (b, 420))
        for k in (1, 2):
            ln((a + L * k / 3, 420), (a + L * k / 3, H))
    elif key == "lockers":
        pl(a, 0, b, top)
        n = max(1, round(L / 450))
        for k in range(1, n):
            ln((a + L * k / n, 100), (a + L * k / n, top))
        for z in (100, 1000):
            ln((a, z), (b, z))
    elif key == "showercab":
        pl(a, 0, b, 60)
        pl(a, 60, b, top, layer=G)
        ln(((a + b) / 2, 1100), ((a + b) / 2, 1950))
        D.circle(lay, ((a + b) / 2, 1980), 90)
    elif key == "saunabench":
        for z in (450, 900):
            pl(a, z - 60, b, z)
        for k in range(max(2, round(L / 700)) + 1):
            u = min(max(a + L * k / max(2, round(L / 700)), a + 30), b - 30)
            pl(u - 25, 0, u + 25, 840)
        for z in range(1100, int(ceil) - 150, 150):          # модон доторлогоо
            ln((a, z), (b, z))
    elif key == "saunaheater":
        pl(a, 100, b, H)
        for k in range(1, 5):
            ln((a + L * k / 5, 100), (a + L * k / 5, H))
    elif key in ("spasink", "labsink"):
        pl(a, 100, b, H)
        c = (a + b) / 2 if key == "spasink" else a + L * 0.25
        D.pl(lay, [(c - 20, H), (c - 20, H + 280), (c + 90, H + 280)], closed=False)
        ln((a, H - 40), (b, H - 40))
    elif key == "groomtub":
        pl(a, 0, b, 850)
        pl(a, 850, b, top)
        D.circle(lay, (a + L * 0.2, 1100), 50)
    elif key in ("laundry", "petdryer"):
        pl(a, z0, b, top)
        D.circle(lay, ((a + b) / 2, (z0 + top) / 2), min(L, H) * 0.3)
    else:                                                     # спаны шүүгээ, пуф, тавцан, ор
        pl(a, z0, b, top)
        if key in ("spacab", "glasscase", "shoptable"):
            ln((a, top - 40), (b, top - 40))
            ln(((a + b) / 2, 100), ((a + b) / 2, top - 40))
    return True


# ---------- Хуудасны нэмэлт зураг ----------
def equipment_rows(B):
    """[(№, түлхүүр, хэмжээ, тоо)] зурсан тавилгаар; урт нь олон янз бол хязгаараар."""
    size, n = {}, {}
    for k, box in B.equip:
        n[k] = n.get(k, 0) + 1
    for name, box, L, D in B.items:
        if name[1:] in n:
            size.setdefault(name[1:], []).append((round(L), round(D)))
    out = []
    for k in EQUIP:
        if k in n:
            Ls, Ds = [q[0] for q in size[k]], [q[1] for q in size[k]]
            out.append((len(out) + 1, k, (f"{min(Ls)}" if min(Ls) == max(Ls) else f"{min(Ls)}-{max(Ls)}") + f"x{max(Ds)}x{EQUIP[k][3]}", n[k]))
    return out


def equipment_sheets(floors, x0):
    """Томруулсан план, тавилга бүрийн дугаар, жагсаалт, хэмжээс: [(нэр, Builder, төв, масштаб)]."""
    import jarvis_mep as MEP
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    out = []
    for li, B in enumerate(floors):
        if not getattr(B, "equip", None):
            continue
        W, H = B.plan["w"] * 1000, B.plan["d"] * 1000
        tw = 146
        sc = next((s for s in (40, 50, 60, 75, 100) if W / s + 24 + tw <= vw and H / s + 30 <= vh), 100)
        D = PR.Builder(sc)
        dx, dy = x0 + 12 * sc, (vh - 10) * sc - H
        m = lambda p, dx=dx, dy=dy: (p[0] + dx, p[1] + dy)
        rects = [q[0] for q in B.room_rects]
        MEP._fragment(D, B, (0, 0, W, H), rects, m, sc / B.sc)
        rows = equipment_rows(B)
        JC._tags(D, B, m, rects, {k: i for i, k, *_ in rows})
        yes = lambda v: "+" if v else "-"
        body = [(str(i), EQUIP[k][0], size, str(n), f"{EQUIP[k][5] / 1000:g}" if EQUIP[k][5] else "-", yes(EQUIP[k][6]), f"Ø{EQUIP[k][8]}" if EQUIP[k][8] else "-") for i, k, size, n in rows]
        tx = x0 + (vw - tw) * sc
        y = PR._table(D, tx, (vh - 12) * sc, "Тавилга, тоног төхөөрөмж", [("№", 8), ("Нэр", 62), ("ӨxГxӨнд, мм", 34), ("Тоо", 9), ("кВт", 10), ("Ус", 8), ("Бохир", 13)], body)
        for i, t in enumerate(("кВт: нэг ширхгийн чадал. Хэмжээ, чадал жишиг: худалдаж авсан", "загварын паспортоор солино. Тавилгыг газар дээр нь хэмжиж захиална.")):
            D.text("A-ANNO-TABL", t, (tx, y - D.h(5 + 4.6 * i)), 2.0, "l")
        ttl = "Тоноглолын байрлал" + (f", {li + 1}-р давхар" if len(floors) > 1 else "")
        D.text(TX, f"{ttl}  М 1:{sc}", (x0 + 12 * sc + W / 2, (vh - 10) * sc - H - D.h(14)), 4.0)
        out.append((ttl, D, (x0 + vw * sc / 2, vh * sc / 2), sc))
        x0 += vw * sc + 5000
    return out


# ---------- Дэталь ----------
MATERIALS = [
    ("1", "Нүүрэн хавтан: МДФ 18 мм, модон эсвэл будсан өнгөлгөө"),
    ("2", "Тавцан: хиймэл чулуу 12 мм + фанер 18 мм"),
    ("3", "Цоколь h=100, зэвэрдэггүй ган"),
    ("4", "Каркас: төмөр хоолой 40x40x2, нунтаг будаг"),
    ("5", "Далд LED тууз 2700-3000K, CRI 90+, хөнгөн цагаан профайлтай"),
    ("6", "Кабелийн суваг, тавцанд Ø60 нүх"),
    ("7", "Өлгүүрийн хоолой Ø30, хар нунтаг будаг, ачаалал 40 кг/м"),
    ("8", "Ханын бэхэлгээ: анкер эсвэл гипсэн ханын ард фанер 18 мм"),
    ("9", "Толь 5 мм, аюулгүйн хальстай, ар талын гэрэлтэй"),
    ("10", "Чийгэнд тэсвэртэй хавтан, ирмэг ABS 2 мм"),
]


def _desk_detail(D, L):
    """Үйлчилгээний тавцан: зочны тал (намхан хэсэгтэй), дээрээс."""
    rc, dims, h = DT._rc, DT._dims, D.B.h
    H, low, lh = EQUIP["cashdesk"][3], BACK, DT.LOW_H
    D.pl(F, rc(0, 100, low, lh))
    D.line(F, (0, lh - 30), (low, lh - 30))
    D.pl(F, rc(low, 100, L, H - 30))
    D.pl(F, rc(low, H - 30, L, H))
    D.pl(F, rc(40, 0, L - 40, 100))
    n = max(2, round((L - low) / 60))
    for k in range(1, n):
        D.line("I-CLNG", (low + (L - low) * k / n, 100), (low + (L - low) * k / n, H - 30))
    D.line(DT.DS, (-h(3), 0), (L + h(3), 0))
    dims(D, [0, low, L], 0, -h(8))
    dims(D, [0, lh], 0, -h(8), True)
    dims(D, [0, 100, H], L, L + h(8), True)
    DT._title(D, "Нүүр (зочны талаас)", 0, H + h(5))
    y = -h(24) - DESK_W
    D.pl(F, rc(0, y, L, y + DESK_W))
    D.line(F, (low, y), (low, y + DESK_W))
    D.line(F, (low, y + 300), (L, y + 300))
    D.text(TX, "Касс", (low / 2, y + DESK_W / 2), 1.8)
    dims(D, [y, y + 300, y + DESK_W], L, L + h(8), True)
    DT._title(D, "Дээрээс (доод талд зочин)", 0, y - h(6))


def _desk_section(D):
    rc, cut, call, dims, h = DT._rc, DT._cut, DT._call, DT._dims, D.B.h
    H, W = EQUIP["cashdesk"][3], DESK_W
    D.line(DT.DS, (-h(6), 0), (W + h(4), 0))
    cut(D, 0, 100, 18, H - 30)
    cut(D, -40, H - 30, 300, H)
    cut(D, 18, 720, W, 750)
    cut(D, 282, 750, 300, H - 30)
    D.pl(F, rc(40, 0, 58, 100))
    D.pl(F, rc(20, 100, 60, 720))
    D.pl(F, rc(-34, H - 48, -14, H - 32))
    dims(D, [0, 300, W], 0, -h(8))
    dims(D, [0, 750, H], W, W + h(8), True)
    call(D, "1", (9, 560), (-h(9), 600))
    call(D, "2", (100, H - 12), (300 + h(9), H + h(3)))
    call(D, "3", (49, 50), (-h(9), 60))
    call(D, "4", (40, 330), (-h(9), 330))
    call(D, "5", (-24, H - 40), (-h(9), H - 160))
    call(D, "6", (450, 735), (450, 560))
    DT._title(D, "Огтлол 1-1", 0, H + h(9))


def _rail_detail(D):
    """Гэрэлтэй ханын өлгүүр: нүүр, огтлол."""
    rc, cut, call, dims, h = DT._rc, DT._cut, DT._call, DT._dims, D.B.h
    H = EQUIP["rail"][3]
    D.line(DT.DS, (-h(3), 0), (1200 + h(3), 0))
    elev_item(D, "_rail", 0, 1200, True, {}, 9999)
    dims(D, [0, 600, 1200], 0, -h(8))
    dims(D, [0, 1000, 1950, H], 0, -h(8), True)
    DT._title(D, "Нүүр", 0, H + h(5))
    S = D.sub(1200 + 26 * h(1), 0)
    S.line(DT.DS, (-h(3), 0), (450 + h(4), 0))
    S.line(DT.DS, (0, 0), (0, H + 150))
    cut(S, 0, 0, 18, H)
    cut(S, 18, H - 200, 450, H - 182)
    cut(S, 432, H - 182, 450, H)
    cut(S, 18, 60, 450, 90)
    S.pl(F, rc(30, H - 230, 50, H - 205))
    for z in (1900, 950):
        S.circle(F, (260, z), 15)
        S.line(F, (18, z), (245, z))
    dims(S, [0, 260, 450], 0, -h(8))
    call(S, "10", (9, 1400), (-h(6), 1500))
    call(S, "5", (40, H - 218), (300, H - 420))
    call(S, "7", (260, 1900), (450 + h(5), 1800))
    call(S, "8", (9, 1950), (-h(6), 2080))
    DT._title(S, "Огтлол 2-2", 0, H + h(5))


def _mirror_detail(D):
    """Үсчний ажлын байр: толь, тавиур."""
    rc, cut, call, dims, h = DT._rc, DT._cut, DT._call, DT._dims, D.B.h
    H = EQUIP["station"][3]
    D.line(DT.DS, (-h(3), 0), (1000 + h(3), 0))
    elev_item(D, "_station", 0, 1000, True, {}, 9999)
    dims(D, [0, 180, 820, 1000], 0, -h(8))
    dims(D, [0, 100, 800, H], 0, -h(8), True)
    DT._title(D, "Нүүр", 0, H + h(5))
    S = D.sub(1000 + 26 * h(1), 0)
    S.line(DT.DS, (-h(3), 0), (350 + h(4), 0))
    S.line(DT.DS, (0, 0), (0, H + 150))
    cut(S, 0, 750, 350, 780)
    cut(S, 0, 100, 330, 118)
    cut(S, 312, 118, 330, 750)
    S.pl(G, rc(45, 850, 51, H))
    S.pl(F, rc(18, 870, 45, 895))
    S.pl(F, rc(18, H - 45, 45, H - 20))
    dims(S, [0, 350], 0, -h(8))
    call(S, "9", (48, 1500), (330, 1600))
    call(S, "5", (32, H - 32), (330, H - 60))
    call(S, "2", (250, 765), (350 + h(6), 900))
    call(S, "1", (321, 400), (350 + h(6), 420))
    call(S, "6", (100, 780), (330, 1150))
    DT._title(S, "Огтлол 2-2", 0, H + h(5))


def _bed_detail(D, name):
    """Массаж, гоо заслын ор: дээрээс чөлөөт зайтай нь."""
    rc, dims, h = DT._rc, DT._dims, D.B.h
    W, L = 700, 1950
    D.pl(F, rc(0, 0, L, W))
    D.circle(F, (170, W / 2), 130)
    D.line(F, (330, 0), (330, W))
    D.pl(DT.DS, rc(-600, -800, L + 400, W + 800))
    dims(D, [-600, 0, L, L + 400], -800, -800 - h(8))
    dims(D, [-800, 0, W, W + 800], -600, -600 - h(8), True)
    DT._title(D, f"{name}: чөлөөт зай (өндөр 720)", -600, W + 800 + h(5))


def detail_sheets(floors, x0):
    """[(нэр, Builder, төв, масштаб)]: тавцан; төрөлд нь тохирсон тавилга, материал."""
    import jarvis_elev as EL
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    kind = floors[0].plan["purpose"]
    keys = {k for B in floors for k, _ in getattr(B, "equip", [])}
    out = []

    def page(sc):
        D = EL._Elev(sc)
        x = x0 + sum(vw * s + 5000 for *_, s in out)
        out.append((f"Тавилгын дэталь {len(out) + 1}", D, (x + vw * sc / 2, vh * sc / 2), sc))
        return D, x
    L = next((q for B in floors for _, q in getattr(B, "desks", [])), 0)
    if L:
        sc = 20
        D, x = page(sc)
        D.text(TX, f"ТД-1 {'Касс, үйлчилгээний' if kind in RETAIL else 'Хүлээн авах'} тавцан, {L:.0f} мм", (x + 14 * sc, (vh - 6) * sc), 3.5, "l")
        _desk_detail(D.sub(x + 18 * sc, (vh - 24) * sc - 1050), L)
        _desk_section(D.sub(x + 190 * sc, (vh - 26) * sc - 1050))
        for i, s in enumerate((f"Намхан хэсэг {BACK} мм (h={DT.LOW_H}): тэргэнцэртэй зочинд, ADA 904.4.1 (АНУ, гадаад жишиг).", "Кассын аппарат, дэлгэцийн нүхийг худалдаж авсан загвараар батална.")):
            D.text(TX, s, (x + 14 * sc, (10 - 5 * i) * sc), 2.0, "l")
    sc = 20
    D, x = page(sc)
    y0 = (vh - 24) * sc
    if "rail" in keys:
        D.text(TX, "ТД-2 Гэрэлтэй ханын өлгүүр", (x + 14 * sc, (vh - 6) * sc), 3.5, "l")
        _rail_detail(D.sub(x + 34 * sc, y0 - EQUIP["rail"][3]))
    elif "station" in keys:
        D.text(TX, "ТД-2 Үсчний ажлын байр", (x + 14 * sc, (vh - 6) * sc), 3.5, "l")
        _mirror_detail(D.sub(x + 34 * sc, y0 - EQUIP["station"][3]))
    elif "massbed" in keys or "facialbed" in keys:
        D.text(TX, "ТД-2 Орны эргэн тойрны зай", (x + 14 * sc, (vh - 6) * sc), 3.5, "l")
        _bed_detail(D.sub(x + 34 * sc + 600, y0 - 1500), "Массажны ор" if "massbed" in keys else "Гоо заслын ор")
    else:
        D.text(TX, "ТД-2 Ханын тавиур", (x + 14 * sc, (vh - 6) * sc), 3.5, "l")
        S = D.sub(x + 34 * sc, y0 - 2300)
        key = next((k for k in ("litshelf", "petshelf") if k in keys), "litshelf")
        elev_item(S, "_" + key, 0, 1000, True, {}, 9999)
        S.line(DT.DS, (-S.h(3), 0), (1000 + S.h(3), 0))
        DT._dims(S, [0, 1000], 0, -S.h(8))
        DT._dims(S, [0, {"litshelf": 450, "petshelf": 150}[key], EQUIP[key][3]], 0, -S.h(8), True)
        DT._title(S, f"Нүүр, гүн {EQUIP[key][2]} мм", 0, EQUIP[key][3] + S.h(5))
    y = PR._table(D, x + 214 * sc, (vh - 14) * sc, "Материал, холбоос (санал)", [("№", 10), ("Нэр", 122)], MATERIALS)
    D.text(TX, "Үйлдвэрлэхийн өмнө бүх хэмжээг газар дээр нь хэмжиж,", (x + 214 * sc, y - D.h(6)), 2.0, "l")
    D.text(TX, "үйлдвэрлэгчийн ажлын зургаар батална.", (x + 214 * sc, y - D.h(11)), 2.0, "l")
    return out


# ---------- SketchUp: тавилгын энгийн хэлбэр (jarvis_condo._SHAPE-тэй ижил бичлэг) ----------
def su_shapes(soft, wood, white, dark):
    """{"_нэр": [(u0, v0, u1, v1, z0, z1, материал)]}; u: ханын дагуу, v: ханаас, 0-1 нь хувь, 1-ээс их нь мм, хасах нь захаасаа."""
    def case(h, zs, back=wood, shelf=wood, base=80):            # хажуу, ар самбар, тавиурууд
        return [(0, 0, 1, 20, 0, h, back), (0, 20, 25, 1, 0, h, back), (-25, 20, 1, 1, 0, h, back), (25, 20, -25, 1, 0, base, back),
                (25, 20, -25, 1, h - 30, h, back)] + [(25, 20, -25, 1, z, z + 25, shelf) for z in zs]

    def goods(zs, h, step=0.25, m=white):                       # тавиур дээрх бараа
        return [(k * step + step * 0.18, 0.3, k * step + step * 0.82, 0.85, z, z + h, m if (k + i) % 2 else soft) for i, z in enumerate(zs) for k in range(int(1 / step))]
    hang = lambda z0, z1, v0, v1: [(k / 14 + 0.02, v0, k / 14 + 0.05, v1, z0, z1, (soft, white, dark, soft)[k % 4]) for k in range(1, 13)]
    desk = [(0, 0, 1, 1, 0, 1010, wood), (0, 0, 1, 1, 1010, 1050, white)]
    chair = [(0.08, 0.1, 0.92, 0.9, 380, 520, soft), (0.12, 0, 0.88, 0.2, 520, 950, soft), (0.4, 0.4, 0.6, 0.6, 40, 380, dark), (0.15, 0.15, 0.85, 0.85, 0, 40, dark)]
    bed = [(0.08, 0.1, 0.92, 0.9, 0, 560, wood), (0, 0, 1, 1, 560, 680, white), (0.05, 0.62, 0.95, 1, 680, 720, soft), (0.2, 0.02, 0.8, 0.16, 680, 760, white)]
    out = {
        "rail": case(2300, (1900,)) + [(25, 0.48, -25, 0.55, 1700, 1725, dark)] + hang(850, 1700, 0.15, 0.95) + goods((80,), 200),
        "litshelf": case(2300, (430, 780, 1130, 1480, 1830)) + goods((455, 805, 1155, 1505), 180),
        "petshelf": case(2200, (450, 850, 1250, 1650)) + goods((80, 475, 875, 1275), 280),
        "deskback": case(2300, (900, 1300, 1700)) + goods((925, 1325), 220),
        "podium": [(0, 0, 1, 1, 0, 150, white)],
        "lightbox": [(20, 0, -20, -6, 20, 2280, dark), (50, -6, -50, 1, 50, 2250, white)],
        "mannequin": [(0.1, 0.1, 0.9, 0.9, 150, 165, dark), (0.36, 0.42, 0.48, 0.58, 165, 950, dark), (0.52, 0.42, 0.64, 0.58, 165, 950, dark), (0.26, 0.34, 0.74, 0.66, 950, 1560, soft),
                      (0.45, 0.45, 0.55, 0.55, 1560, 1650, dark), (0.36, 0.36, 0.64, 0.64, 1650, 1900, dark)],
        "freerail": [(0, 0.45, 25, 0.55, 0, 1400, dark), (-25, 0.45, 1, 0.55, 0, 1400, dark), (0, 0.1, 25, 0.9, 0, 25, dark), (-25, 0.1, 1, 0.9, 0, 25, dark),
                     (0, 0.48, 1, 0.52, 1375, 1400, dark)] + hang(550, 1370, 0.1, 0.9),
        "shoptable": [(0, 0, 1, 1, 810, 850, white), (0, 0, 40, 40, 0, 810, dark), (-40, 0, 1, 40, 0, 810, dark), (0, -40, 40, 1, 0, 810, dark), (-40, -40, 1, 1, 0, 810, dark),
                      (0.02, 0.05, 0.98, 0.95, 250, 280, wood)] + goods((850,), 120),
        "gondola": [(0, 0.48, 1, 0.52, 0, 1400, wood)] + [(0, 0, 1, 1, z, z + 25, wood) for z in (100, 500, 900)] + goods((125, 525, 925), 260),
        "glasscase": [(0, 0, 1, 1, 0, 550, wood), (0, 0, 1, 1, 550, 1000, "glass")],
        "testbar": [(0, 0, 1, 1, 0, 860, wood), (0, 0, 1, 1, 860, 900, white), (0.1, 0.48, 0.9, 0.52, 900, 1450, "glass")] + goods((900,), 110),
        "aquarium": [(0, 0, 1, 1, 0, 600, dark), (0.02, 0.05, 0.98, 0.95, 600, 1150, "glass"), (0, 0, 1, 1, 1150, 1250, dark), (0.02, 0.05, 0.98, 0.95, 1250, 1800, "glass"), (0, 0, 1, 1, 1800, 1900, dark)],
        "cages": case(1800, (900,), white, white) + [(25, -20, -25, 1, 100, 880, "glass"), (25, -20, -25, 1, 930, 1770, "glass"), (0.1, 0.2, 0.45, 0.7, 80, 200, soft), (0.55, 0.2, 0.9, 0.7, 925, 1045, soft)],
        "fitting": [(0, 0, 50, 1, 0, 2300, wood), (-50, 0, 1, 1, 0, 2300, wood), (0.2, 0, 0.8, 30, 200, 2000, "glass"), (50, -60, 0.55, -20, 60, 2200, soft), (0.55, 0.3, -50, 0.62, 400, 450, wood)],
        "cashdesk": desk, "recdesk": desk,
        "till": [(0.35, 0.35, 0.65, 0.65, 1050, 1110, dark), (0.05, 0.4, 0.95, 0.5, 1110, 1330, dark)],
        "waitsofa": [(0, 0, 1, 1, 100, 430, soft), (0, 0, 1, 200, 430, 800, soft), (0, 0, 150, 1, 430, 600, soft), (-150, 0, 1, 1, 430, 600, soft)],
        "pouf": [(0, 0, 1, 1, 0, 430, soft)],
        "station": [(0.1, 0, 0.9, 30, 900, 2050, "glass"), (0, 0, 1, 1, 760, 800, wood), (0.05, 0, 0.95, 0.8, 560, 760, wood)],
        "salonchair": chair,
        "washunit": [(0.1, 0, 0.9, 0.35, 0, 850, dark), (0.05, 0, 0.95, 0.38, 850, 950, white), (0.05, 0.38, 0.95, 1, 200, 450, soft), (0.1, 0.36, 0.9, 0.5, 450, 850, soft)],
        "climazone": [(0.1, 0.35, 0.9, 1, 380, 480, soft), (0.1, 0.35, 0.9, 0.5, 480, 1000, soft), (0.45, 0, 0.55, 0.1, 0, 1600, dark), (0.1, 0.05, 0.9, 0.5, 1350, 1650, white)],
        "nail": [(0, 0, 1, 1, 720, 750, white), (0, 0.05, 1, 0.25, 0, 720, wood), (0.4, 0.4, 0.6, 0.6, 750, 960, dark)],
        "pedi": [(0, 0, 1, 0.65, 0, 520, soft), (0, 0, 1, 0.18, 520, 1150, soft), (0, 0.15, 0.15, 0.65, 520, 720, wood), (0.85, 0.15, 1, 0.65, 520, 720, wood), (0.1, 0.68, 0.9, 1, 0, 350, white)],
        "massbed": bed, "facialbed": bed,
        "spacab": [(0, 0, 1, 1, 0, 820, wood), (0, 0, 1, 1, 820, 850, white), (0.1, 0.2, 0.4, 0.8, 850, 970, white)],
        "spasink": [(0, 0, 1, 1, 0, 720, wood), (0, 0, 1, 1, 720, 850, white)],
        "lockers": [(0, 0, 1, 1, 0, 1900, wood)] + [(k / 2 + 0.02, -5, k / 2 + 0.48, 1, z, z + 900, white) for k in (0, 1) for z in (60, 980)],
        "showercab": [(0, 0, 1, 1, 0, 60, white), (0, -15, 1, 1, 60, 2000, "glass"), (0.45, 0, 0.55, 40, 1000, 2100, dark)],
        "saunabench": [(0, 0, 1, 0.55, 820, 900, wood), (0, 0.5, 1, 1, 380, 450, wood), (0, 0.5, 1, 0.55, 0, 820, wood), (0, -40, 1, 1, 0, 380, wood)],
        "saunaheater": [(0.05, 0.05, 0.95, 0.95, 80, 700, dark), (0.1, 0.1, 0.9, 0.9, 700, 850, soft)],
        "jacuzzi": [(0, 0, 1, 0.12, 0, 950, white), (0, 0.88, 1, 1, 0, 950, white), (0, 0.12, 0.12, 0.88, 0, 950, white), (0.88, 0.12, 1, 0.88, 0, 950, white), (0.12, 0.12, 0.88, 0.88, 0, 850, "glass")],
        "lounger": [(0, 0.3, 1, 1, 300, 400, soft), (0, 0, 1, 0.35, 400, 750, soft), (0.1, 0.1, 0.9, 0.9, 0, 300, wood)],
        "towelrack": case(1800, (400, 800, 1200, 1500)) + goods((425, 825, 1225), 220, 0.5),
        "groomtub": [(0, 0, 1, 1, 0, 600, white), (0, 0, 1, 0.1, 600, 1300, white), (0, 0.9, 1, 1, 600, 900, white), (0, 0.1, 0.06, 0.9, 600, 900, white), (0.94, 0.1, 1, 0.9, 600, 900, white)],
        "groomtable": [(0, 0, 1, 1, 800, 850, dark), (0.4, 0.3, 0.6, 0.7, 0, 800, white), (0.05, 0.05, 0.1, 0.15, 850, 1500, dark)],
        "petdryer": [(0, 0, 1, 1, 0, 1200, white)],
        "labsink": [(0, 0, 1, 1, 0, 860, wood), (0, 0, 1, 1, 860, 900, white), (0, 0, 1, 0.5, 1450, 2050, wood)],
        "steril": [(0, 0, 1, 1, 900, 1200, white)], "laundry": [(0, 0, 1, 1, 0, 850, white)],
    }
    out["fitting_a"] = out["fitting"]
    return {**{"_" + k: v for k, v in out.items()}, "_vestibule": [(0, 0, 40, 1, 0, 2400, "glass"), (-40, 0, 1, 1, 0, 2400, "glass"), (40, -40, -40, 1, 0, 2400, "glass")]}
