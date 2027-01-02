"""JARVIS: хэрэглэгчийн хадгалсан дэлгүүрийн сайтуудаас (data/suppliers.json) материал олж, хэв маягт тохируулж сонгох.

Зөвхөн нийтэд нээлттэй хуудас уншина: нэвтрэхгүй, захиалга, хүсэлт илгээхгүй, robots.txt-ийн хориглосон хаягийг нээхгүй,
хүсэлт хооронд завсарлана. Хайлтын үгийг сайт руу илгээхгүй: каталогийн хуудсыг уншаад энэ компьютер дээр шүүнэ.
Facebook, Instagram-ийг автоматаар уншихгүй (дүрмээрээ хориглодог, бараа нь нэвтрэлтийн цаана): тэндхийн барааг хэрэглэгч зарын
бичвэрээр нь өөрөө оруулна (goods), дараа нь бусад дэлгүүрийн бараатай адил хайгдаж, сонгогдоно.
Хуудасны бичвэр бол зөвхөн өгөгдөл. Олоогүй талбарыг хоосон үлдээнэ, код, үнийг хэзээ ч таамаглахгүй.
"""
import hashlib
import html
import ipaddress
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor, wait
from html.parser import HTMLParser
from pathlib import Path

AGENT = "JARVIS-desktop"
BUDGET = 100                # зураг зурахын өмнө сайтуудыг хүлээх дээд хугацаа, сек
PAUSE = 1.5                 # нэг сайт руу дараалсан хүсэлтийн хоорондох хугацаа, сек
FRESH = 24 * 3600           # хадгалсан каталогийг дахин татахгүй байх хугацаа
MAX_BYTES = 6_000_000
MAX_BRANCH = 8              # танихгүй сайтын нэг удаад орох ангилал
MAX_PAGES = 6               # нэг каталогийн үргэлжлэх хуудас

# Мэддэг сайтууд: төрөл → каталогийн хуудас. Бусад сайтыг хуудасных нь холбоосоор таньж уншина.
_NEXT = "https://next.mn/mn/s/furniture/"
SITES = {
    "b2b-f.mn": {"board": ["https://b2b-f.mn/mn/s/board/mfc", "https://b2b-f.mn/mn/s/board/laminates", "https://b2b-f.mn/mn/s/board/compact"]},
    "koreacc.mn": {"stone": ["https://koreacc.mn/products?category_id=156459"], "board": ["https://koreacc.mn/products?category_id=93716"]},
    "homedeco.mn": {"board": ["https://www.homedeco.mn/mn/s/wall-boards?brand=Hansol"], "floor": ["https://www.homedeco.mn/mn/s/parquet?brand=Hansol"]},
    "b-material.mn": {"paint": ["https://b-material.mn/category/4480"]},
    "ergotechmongolia.zochil.shop": {"desk": ["https://ergotechmongolia.zochil.shop/products?category_id=273030"],
                                     "chair": ["https://ergotechmongolia.zochil.shop/products?category_id=273032"]},
    "homemall.mn": {k: ["https://homemall.mn/t/office"] for k in ("chair", "mtable", "boss")},
    "shinesongolt.mn": {"sofa": ["https://shinesongolt.mn/products?category_id=28450"], "dchair": ["https://shinesongolt.mn/products?category_id=28459"]},
    "next.mn": {"sofa": [_NEXT + "sofa", _NEXT + "sofa?sort=new", _NEXT + "sofa?sort=sale"],       # хуудаслалтын хаяггүй: эрэмбэ бүрийн эхний 36
                "dchair": [_NEXT + "kitchen/chair", _NEXT + "kitchen/chair?sort=new", _NEXT + "kitchen/chair?sort=sale"],
                "chair": [_NEXT + "office-room/chair"], "desk": [_NEXT + "office-room/bichig-table"], "dtable": [_NEXT + "kitchen/table", _NEXT + "kitchen/table?sort=new"]},
    "gobikhangaimebel.mn": {"sofa": ["https://gobikhangaimebel.mn/index.php/catalog/buidan/results,1-100"]},
}
SCRIPTED = {"b2b-f.mn", "homedeco.mn", "progress.mn", "emontaj.mn", "homemall.mn", "next.mn"}      # бараагаа JavaScript-ээр ачаалдаг
DEFAULT_LINKS = [("https://b2b-f.mn/mn", ""), ("https://koreacc.mn/products", ""), ("https://mmmall.mn/brand/", "дэлгүүрүүдийн жагсаалт: барааны үнэ, код алга"),
                 ("https://www.emontaj.mn/", "цахилгааны бараа: хана, шалны материал алга"), ("https://www.progress.mn/", "Noroo будаг"),
                 ("https://spsamhwa.com/en/color/", "Samhwa-гийн өнгөний код"), ("https://b-material.mn/category/4480", ""), ("https://www.homedeco.mn/mn", ""),
                 ("https://ergotechmongolia.zochil.shop/products", "оффисын ширээ, сандал"), ("https://homemall.mn/t/office", "оффисын тавилга"),
                 ("https://shinesongolt.mn/products", "буйдан, сандал"),
                 ("https://next.mn/mn/furniture", "буйдан, хоолны ширээ, сандал"), ("https://gobikhangaimebel.mn/", "буйдан: хэмжээтэй, үнэ нь сайтад нь байхгүй"),
                 ("https://www.facebook.com/miniibaishin/", "Миний Байшин: Европ барилгын материал, LuxHome Mall, утас 8000 6003")]
# Хэрэглэгч нэмсэн байж болох, бараагаа сайтдаа тавьдаггүй дэлгүүрүүд
NO_GOODS = {"woodman.mn": "захиалгаар тавилга хийдэг: сайтад нь барааны жагсаалт, үнэ алга", "kitchenall.mn": "гал тогоо, шкаф: ширээ, сандал, буйдан зардаггүй"}
SOCIAL = {"facebook.com": "facebook.com", "m.facebook.com": "facebook.com", "web.facebook.com": "facebook.com", "mn-mn.facebook.com": "facebook.com",
          "fb.com": "facebook.com", "instagram.com": "instagram.com"}
SOCIAL_NOTE = "автоматаар уншихгүй, зарын бичвэрээр бараа нэмнэ"
HAND_DAYS = 60              # гараар оруулсан үнийг үүнээс хойш хуучирсанд тооцно
COLOR_PAGE = "https://spsamhwa.com/en/color/search/"
IDLE = {"mmmall.mn", "emontaj.mn", "spsamhwa.com", *NO_GOODS}      # эндээс ханын материал хайхгүй
KIND_MN = {"paint": "будаг", "board": "хавтан", "tile": "плита", "floor": "шал", "stone": "чулуун хавтан"}
CODE = {"paint": "ХӨ-1", "tile": "ХӨ-2", "board": "ХӨ-11", "floor": "Ш-1", "stone": "ХӨ-5"}         # зургийн жагсаалтын тэмдэг
FURN = {"desk": "ажлын ширээ", "chair": "ажлын, хурлын сандал", "mtable": "хурлын ширээ", "boss": "захирлын ширээ", "sofa": "буйдан", "dchair": "зоогийн сандал",
        "dtable": "хоолны ширээ"}       # dtable: хайж, үнийг нь харуулна, зурагт хараахан оруулдаггүй
KIND_MN.update(FURN)
KIND_MN.update(front="гал тогооны нүүрний хавтан", cab="тавилгын нүүрний хавтан", deco="ханын загварын хавтан")      # хавтангаас сонгоно (jarvis_fronts)
CODE.update(front="ТХ-1", cab="ТХ-2", deco="ТХ-3")
CODE.update({k: f"Т-{i + 1}" for i, k in enumerate(FURN)})

BRANDS = {"Samhwa": ["samhwa", "самхва", "самхуа", "samhva"], "Noroo": ["noroo", "нороо", "нооро", "nooroo", "нүүрү"],
          "Egger": ["egger", "эггер", "eggeriin", "eger"], "Hansol": ["hansol", "хансол", "hansoliin"], "Cleaf": ["cleaf"], "LX Z:IN": ["lx z:in", "lx zin", "lx hausys"], "NUOMI": ["nuomi"]}
BRAND_KIND = {"Samhwa": "paint", "Noroo": "paint", "Egger": "board", "Hansol": "board", "Cleaf": "board"}
KIND_WORDS = {"paint": ["будаг", "budag", "будг", "budg", "эмульс", "emuls", "paint"],
              "board": ["хавтан", "havtan", "khavtan", "hawtan", "mdf", "мдф", "дсп", "dsp", "ламинат хуулга", "laminat"],
              "stone": ["уян чулуу", "uyan chuluu", "uyn chuluu", "чулуун хавтан", "chuluun havtan"],
              "tile": ["плита", "plita", "хавтанцар", "havtantsar", "havtancar", "керамик", "keramik", "tile"],
              "floor": ["шал!", "shal!", "шалны", "shalnii", "shalny", "паркет", "parket", "parquet"]}
KIND_WORDS.update({     # дараалал чухал: "хурлын ширээ" нь "ширээ"-нээс өмнө
    "mtable": [f"{a} {b}" for a in ("хурлын", "hurliin", "hurlyn", "khurliin") for b in ("ширээ", "shiree", "shire")],
    "boss": [f"{a} {b}" for a in ("захирлын", "zahirliin", "zahirlyn", "дарга", "darga", "даргын", "dargiin") for b in ("ширээ", "shiree", "shire")],
    "sofa": ["буйдан", "buidan", "buydan", "диван", "divan"],
    "dchair": [f"{a} {b}" for a in ("зоогийн", "zoogiin", "гал тогооны", "gal togoonii", "рестораны", "restoranii", "кафены") for b in ("сандал", "sandal")],
    "dtable": [f"{a} {b}" for a in ("зоогийн", "zoogiin", "хоолны", "hoolnii", "hoolni", "гал тогооны", "gal togoonii") for b in ("ширээ", "shiree", "shire")],
    "chair": ["сандал", "sandal", "сандл", "sandl"], "desk": ["ширээ", "shiree", "shire!", "shireeg"],
    "furn": ["тавилга", "tavilga", "tawilga", "тавилг", "tavilg"]})
EXAMPLE = {"paint": "samhwa budag", "board": "egger havtan", "stone": "uyan chuluu", "tile": "plita", "floor": "parket", "mtable": "hurliin shiree",
           "boss": "zahirliin shiree", "sofa": "buidan", "dchair": "zoogiin sandal", "dtable": "hoolnii shiree", "chair": "sandal", "desk": "shiree", "furn": "sandal"}
KIND_ORDER = ("paint", "stone", "tile", "floor", "board", "mtable", "boss", "sofa", "dchair", "chair", "dtable", "desk", "furn")
KIND_MN["furn"] = "тавилга"
KIND_FURN = {*FURN, "furn"}
MATERIAL = ["материал", "material", "matearial"]
SITE_WORDS = ["сайт", "sait", "sitaas", "situud", "site", "вэб", "web", "интернэт", "internet", "онлайн", "online"]
FIND = ["хай", "олж", "олдо", "oldo", "олоод", "олоорой", "олдог", "ол!", "find", "search", "үзүүл", "uzuul", "vzvvl", "харуул", "haruul", "санал болго", "sanal bolgo"] + \
    [w + "!" for w in ("hai", "haij", "haigaad", "haigaarai", "hailt", "haina", "haiya", "ol", "olj", "olood", "oloorei", "olooroi", "oldog")]
PICK = ["сонго", "songo", "songi", "будаарай", "budaarai", "наа", "naa", "ав!", "av!", "авъя", "avya", "avii", "тавь", "tavi", "оруул", "oruul", "хэрэглэ", "heregle", "ашигла", "ashigla", "болго", "bolgo"]
CLEAR = ["хас", "has!", "hasaad", "hasaj", "болиул", "boliul", "арилга", "arilga"]
COLORS = {   # хэрэглэгчийн үг: каталогийн нэрэнд байх үгс
    "цагаан": (["цагаан", "tsagaan", "cagaan"], ["white", "цагаан", "snow", "ivory"]),
    "саарал": (["саарал", "saaral"], ["grey", "gray", "саарал", "graphite", "concrete"]),
    "хар": (["хар!", "har!", "хар өнг", "har ong"], ["black", "хар", "charcoal", "onyx"]),
    "шаргал": (["шаргал", "shargal", "элсэн", "elsen", "беж", "bej"], ["beige", "sand", "cream", "шаргал", "almond", "taupe", "cashmere", "ivory", "camel", "travertine", "oyster"]),
    "бор": (["бор!", "bor!", "хүрэн", "huren"], ["brown", "walnut", "бор", "хүрэн", "tobacco"]),
    "ногоон": (["ногоон", "nogoon"], ["green", "ногоон"]),
    "цэнхэр": (["цэнхэр", "tsenher", "хөх!", "huh!"], ["blue", "цэнхэр", "хөх"]),
    "модон": (["модон", "modon", "мод!", "mod!", "царс", "tsars"], ["oak", "walnut", "beech", "wood", "ash", "pine", "maple", "teak", "мод", "царс"]),
    "гантиг": (["гантиг", "gantig", "marble"], ["marble", "calacatta", "carrara", "гантиг", "pietra"]),
    "чулуун": (["чулуу", "chuluu", "stone"], ["stone", "granite", "slate", "limestone", "travertine", "чулуу", "pietra"]),
}

# Хэв маяг: (хавтан, чулууны нэрнээс хайх өнгө давуу эрхээр нь, ханын будгийн зорилтот өнгө)
STYLE = {
    "scandinavian": (("модон", "шаргал", "цагаан"), "#F1EADF"), "warm_minimal": (("шаргал", "модон", "цагаан"), "#E9DDCB"),
    "japandi": (("модон", "шаргал"), "#E5DBCB"), "organic_modern": (("шаргал", "чулуун", "модон"), "#E3D8C6"),
    "luxury_modern": (("гантиг", "чулуун", "бор"), "#E6E0D8"), "modern_classic": (("гантиг", "цагаан", "шаргал"), "#EFEBE3"),
    "soft_loft": (("саарал", "чулуун", "бор"), "#D9D4CC"), "tech_gaming": (("саарал", "хар"), "#3A3D42"),
    "mongolian": (("модон", "бор", "шаргал"), "#F2EDE2"), "japanese": (("модон", "шаргал"), "#E4DAC8"),
    "hanok": (("модон", "бор", "цагаан"), "#F3EFE6"), "trend_2026": (("чулуун", "бор", "модон"), "#D8D0C2"),
}

_T = "2026-12-24"            # доорх жагсаалтыг сайтуудаас уншсан өдөр


def _s(kind, name, brand, price, unit, url, code="", size="", group=""):
    return {"kind": kind, "name": name, "brand": brand, "code": code, "size": size, "price": price, "unit": unit, "url": url, "group": group, "date": _T}


_B = "https://b2b-f.mn/mn/product/"
SAVED = [     # сайт ажиллахгүй үеийн жижиг нөөц: худалдагчийн хуудсанд бичсэнээр. Хоосон талбар = тэнд олдоогүй
    _s("board", "Story wall WS Light travertine ханын хавтан", "Hansol", 72000, "", "https://www.homedeco.mn/mn/product/story-wall-ws-light-travertine", "WS-Light_travertine", group="ханын хавтан"),
    _s("board", "U7122 STU8 Giavino Graphite Grey", "Egger", 495000, "ш", _B + "160103_u7122_stu8", "160103_U7122_STU8", "2800x2070x18 мм", "ДСП хавтан"),
    _s("board", "H3349 ST22 Kaisersberg Oak", "Egger", 799000, "ш", _B + "h3349-st22-kaisersberg-oak-160302_h3349_st22", "160302_H3349_ST22", "2790x2060x3 мм", "Компакт хавтан"),
    _s("board", "U156 ST9 Sand Beige", "Egger", 330000, "", _B + "u156-st9-sand-beige-laminate", group="Ламинат/Хуулга"),
    _s("stone", "Travertine", "", 60500, "", "https://koreacc.mn/products/156459/408962", group="уян чулуун хавтан"),
    _s("stone", "Rough Granite", "", 198000, "", "https://koreacc.mn/products/156459/666320", group="уян чулуун хавтан"),
    _s("paint", "Эмульс Samhwa 18л /дотор/", "Samhwa", 170000, "", "https://b-material.mn/product/22670"),
    _s("paint", "Эмульс 18л Noroo", "Noroo", 140000, "", "https://b-material.mn/product/22506"),
    _s("floor", "FL Monte carrara", "Hansol", 81000, "м²", "https://www.homedeco.mn/mn/product/fl-monte-carrara-fl-1205-53b9", "FL-1205", "1200x390x8 мм"),
]


class CatalogError(Exception):
    pass


# ---------- Хүсэлт ----------
FILES = {"pdf", "dwg", "dxf", "docx", "doc", "xlsx", "xls", "csv", "pptx", "png", "jpg", "jpeg", "txt", "json", "skp", "zip", "rar", "exe", "psd", "py", "js",
         "html", "css", "bat", "mp3", "mp4", "blend", "stl", "obj", "rvt", "ifc", "cs", "cpp", "log", "ini", "xml"}
ADD = ["нэм", "nem", "хадгал", "hadgal", "бүртг", "burtg", "оруулж ав", "oruulj av"]
SHOW = ["жагсаалт", "jagsaalt", "харуул", "haruul", "ямар", "yamar"]
SHOPS = ["дэлгүүр", "delguur", "delgvvr", "холбоос", "holboos", "нийлүүлэгч", "niiluulegch"]
OTHER = ["өөр", "uur", "oor", "ondoo", "ондоо", "соль", "soli", "сольё"]
TINT = ["өнгө", "ongo", "ungu", "ungo", "ongi", "unguu"]


def link_in(c):
    """Бичвэрт байгаа сайтын хаяг: (сайт, бүтэн хаяг) эсвэл None."""
    m = re.search(r"(?<![@\w])(?:https?://)?((?:[a-z0-9-]+\.)+[a-z]{2,})(/[^\s\"')\]]*)?", c)
    if not m or m.group(1).rsplit(".", 1)[1] in FILES:
        return None
    url = "https://" + m.group(1) + (m.group(2) or "/").rstrip(".,:;")
    return _site(url), url


SOCIAL_WORDS = ["facebook", "fbook!", "fb!", "фэйсбүүк", "фейсбүүк", "фэйсбук", "фейсбук", "instagram", "инстаграм"]
GOODS = ["бараа", "baraa", "зар!", "zar!", "зарыг", "zariig", "зараас", "zaraas"]


def social_request(c, has):
    """Facebook, Instagram дэлгүүрийн зар оруулах хүсэлт: {'do': 'goods', 'site', 'url'} эсвэл None.
    "https://facebook.com/miniibaishin baraa nem: Egger H1180 хавтан 2800x2070x18 165,000₮"."""
    link = link_in(c)
    link = link if link and is_social(link[0]) else None
    if not (link or has(SOCIAL_WORDS)) or not has(ADD) or has(FIND):
        return None
    if not has(GOODS) and not (link and any(_cost(t)[0] for t in c.splitlines())):
        return None
    return {"do": "goods", "site": link[0] if link else None, "url": link[1] if link else None}


TAKE = ["тат", "tat", "унш", "unsh", "авч", "avch", "авах", "avah", "авдаг", "avdag", "авна", "avna", "авъя", "холбо", "holbo", "ороод", "orood", "ордог", "ordog", "орж", "orj",
        "ашигла", "ashigla", "хэрэглэ", "heregle", "мэд", "med", "чад", "chad", "болох", "boloh", "болно", "bolno"]
ASKS = re.compile(r"(?:\?|(?<!\w)(?:уу|үү|юу|юү|вэ|бэ|uu|vv|yu|yuu|ve|we|be|bnuu|bnu|bgau|bgauu))[\s.!?]*$")
FROM_SHOP = ["дэлгүүрээс", "дэлгүүрүүдээс", "delguurees", "delguuruudees", "delguurvvdees", "delgvvrees"]


KITCHEN_WORDS = ["гал тогоо", "gal togoo", "galtogoo", "кухн", "kuhn", "kitchen"]
CASE_WORDS = ["тавилг", "tavilg", "tawilg", "шүүгээ", "shuugee", "shvvgee", "шкаф", "shkaf", "гардероб", "garderob"]
OTHERWISE = ["ханын", "ханан", "hanan", "haniin", "hanii", "шал!", "шалны", "shal", "тааз", "taaz", "тавцан", "tavtsan"]


def front_role(c, has):
    """Хавтангийн хүсэлт гал тогоо, тавилгын нүүрийнх үү: 'front' | 'cab' | None. "gal togoonii havtang oor bolgo"."""
    if not has(KIND_WORDS["board"] + ["нүүр", "nuur"]) or has(OTHERWISE):
        return None
    return "front" if has(KITCHEN_WORDS) else "cab" if has(CASE_WORDS) else None


def question(c, has):
    """Дэлгүүрээс материал авч чадах эсэхийг асуусан өгүүлбэр: {'site', 'kind'} эсвэл None. "b2b-f.mn ene sitnaas havtan tatan avch baigaa yu".
    Хайх тушаал ("b2b-f.mn-ees havtan hai") асуулт биш."""
    c = c.strip()
    how = has(["хэрхэн", "herhen", "яаж", "yaaj", "yaj!"])
    if not ASKS.search(c) and not how or has(FIND) and not how and not ASKS.search(c.rstrip(" ?!.")):       # "... havtan hai?" бол хайх тушаал
        return None
    link = link_in(c)
    site = link[0] if link else next((s for s in SITES if re.search(rf"(?<![\w.-]){re.escape(s.rsplit('.', 1)[0])}(?![\w.])", c)), None)
    kind = next((k for k in KIND_ORDER if has(KIND_WORDS[k])), None) or next((BRAND_KIND.get(b) for b, words in BRANDS.items() if has(words)), None)
    goods = kind or has(MATERIAL + ["бараа", "baraa", "үнэ", "une!", "vne!", "uniig", "каталог", "katalog", "catalog"])
    if site:
        return {"site": site, "kind": kind} if goods else None
    if not goods or has(["зураг", "zurag", "zurgiig", "зургийг", "файл", "fail", "file"]) or not has(TAKE + FIND):
        return None
    return {"site": None, "kind": kind} if has(SITE_WORDS + FROM_SHOP) else None


def request(c, has, listed=0):
    """Хүсэлт: {'do': 'search'|'pick'|'use'|'clear'|'add'|'remove'|'links', ...} эсвэл None. listed: сүүлд харуулсан жагсаалтын урт.
    use: JARVIS өөрөө хамгийн тохирохыг сонгож зурна ("budgiig Noroo bolgo")."""
    kind = next((k for k in KIND_ORDER if has(KIND_WORDS[k])), None)
    brand = [b for b, words in BRANDS.items() if has(words)]
    kind = kind or (BRAND_KIND.get(brand[0]) if brand else None)
    brand = brand[0] if len(brand) == 1 else None         # хэд хэдэн брэнд нэрлэвэл бүгдийг нь харуулна
    kind = BRAND_KIND.get(brand) if brand and kind not in ("floor", "tile") else kind
    size = re.search(r"\d+\s*[*xх]\s*\d+", c)
    m = re.match(r"\s*(?:№\s*)?(\d{1,2})(?:\s*[-.]?\s*(?:р|r|ыг|ийг|г|iig|iiig|yg|g|дугаар\w*|dugaar\w*|дахь\w*|dahi\w*)(?=[\s.,!]|$)|\s+(?:сонго|songo|songi|ав|av)\w*)", c)
    if listed and m and has(PICK) and not size and len(c.split()) <= 8:
        return {"do": "pick", "n": int(m.group(1)), "color": color_code(c)}
    link = link_in(c)
    if link and has(ADD) and not has(FIND):
        return {"do": "add", "site": link[0], "url": link[1]}
    if link and has(CLEAR + ["устга", "ustga"]):
        return {"do": "remove", "site": link[0]}
    if has(SHOW) and has(MATERIAL) and has(SHOPS + SITE_WORDS):
        return {"do": "links"}
    if has(CLEAR) and has(["сонгосон", "songoson", "сонголт", "songolt"]) and (kind or has(MATERIAL + ["бараа", "baraa"])):
        return {"do": "clear", "kind": kind}
    role = front_role(c, has)
    if role and not size and not (kind == "paint"):
        want = {"kind": "board", "role": role, "brand": brand, "site": link[0] if link else None, "url": None,
                "colors": [k for k, (words, _) in COLORS.items() if has(words) and not (k == "модон" and has(["модон тавилг", "modon tavilg"]))], "codes": re.findall(r"\b[uhwf]\d{3,4}\b", c), "color": ""}
        if has(FIND + SHOW) or has(OTHER) and has(["санал", "sanal"]):
            return dict(want, do="search")
        if has(OTHER + PICK + ["соль", "soli"]) and not has(CLEAR):
            return dict(want, do="use")
    out = {"kind": kind, "brand": brand, "site": link[0] if link else None, "url": link[1] if link and link[0] not in SITES else None,
           "colors": [k for k, (words, _) in COLORS.items() if has(words)], "codes": re.findall(r"\b[uhwf]\d{3,4}\b", c), "color": color_code(c)}
    named = any(has(w) for w in BRANDS.values())
    if has(FIND) or (link and has(["тат", "tat"])) or (has(OTHER) and has(["санал", "sanal"])):
        if (kind in FURN and not has(["зураг", "zurag", "файл", "fail", "file", "видео", "video", "youtube", "google"])) or named or ((kind or has(MATERIAL)) and (link or has(SITE_WORDS + MATERIAL + OTHER))):
            return dict(out, do="search")
        return None
    if size or not has(PICK + ["соль", "soli"]) or has(CLEAR):
        return None
    if (kind in FURN or kind == "furn") and has(["сонго", "songo", "соль", "soli", "дэлгүүр", "delguur"]) and not has(["байр", "bair", "байрлал"]):
        return dict(out, do="use")
    if brand or (kind == "paint" and (out["color"] or (out["colors"] and has(TINT)))):
        return dict(out, do="use")
    return None


def color_code(text):
    """Хэрэглэгчийн өөрөө бичсэн өнгөний код (NCS: S 1010-R, RAL 9010). JARVIS өөрөө код зохиохгүй."""
    m = re.search(r"(?i)\b(?:ncs\s*|sh\s*)?s\s?(\d{4})\s?-\s?([nrgyb](?:\d{2}[rgyb])?)(?![\w])", text)
    if m:
        return f"S {m.group(1)}-{m.group(2).upper()}"
    m = re.search(r"(?i)\bral\s?(\d{4})\b", text)
    return f"RAL {m.group(1)}" if m else ""


# ---------- Хуудас татах ----------
def _host(url):
    return re.sub(r"^www\.", "", (urllib.parse.urlsplit(url).hostname or "").lower())


def _site(url):
    """Дэлгүүрийн нэр: ердийн сайтад хост нь, Facebook, Instagram-д хуудас бүр тусдаа дэлгүүр ("facebook.com/miniibaishin")."""
    host = _host(url)
    if host not in SOCIAL:
        return host
    u = urllib.parse.urlsplit(url)
    parts = [x for x in u.path.split("/") if x]
    if len(parts) == 1:
        parts = [re.sub(r"-[^\W\d]{1,5}$", "", parts[0])]        # "facebook.com/miniibaishin-ees havtan hai": нэрэнд нь зураас байдаггүй
    if parts and parts[0].lower() == "profile.php":
        who = re.search(r"(?:^|&)id=(\d+)", u.query)
        return f"{SOCIAL[host]}/{who.group(1)}" if who else SOCIAL[host]
    if parts and parts[0].lower() in ("p", "people", "pages", "groups", "pg") and len(parts) > 1:
        parts = parts[1:]
        parts = parts[1:] if len(parts) > 1 and parts[1].isdigit() else parts       # /people/Нэр/1000...
    if not parts or parts[0].lower() in ("share", "watch", "reel", "reels", "photo", "photo.php", "story.php", "permalink.php", "marketplace", "login", "events", "stories", "explore"):
        return SOCIAL[host]
    return f"{SOCIAL[host]}/{urllib.parse.unquote(parts[0]).lower()}"


def is_social(site):
    return site.split("/")[0] in SOCIAL


def _public(url):
    """Зөвхөн нийтийн https сайт: дотоод сүлжээ, IP, нууц үгтэй хаяг нээхгүй."""
    u = urllib.parse.urlsplit(url)
    host = u.hostname or ""
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    return u.scheme == "https" and "." in host and not u.username and u.port in (None, 443) and \
        not host.endswith((".local", ".lan", ".internal", ".home", ".localhost"))


class _Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if _host(newurl) != _host(req.full_url):
            raise CatalogError(f"{_host(req.full_url)} өөр сайт руу шилжүүлж байна ({_host(newurl)})")
        if not _public(newurl):
            raise CatalogError(f"{_host(req.full_url)} хамгаалалтгүй (http) хаяг руу шилжүүлж байна")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(url, timeout=25):
    if not _public(url):
        raise CatalogError("энэ хаягийг нээхгүй")
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept-Language": "mn,en;q=0.7"})
    with urllib.request.build_opener(_Redirect()).open(req, timeout=timeout) as r:
        return r.read(MAX_BYTES).decode(r.headers.get_content_charset() or "utf-8", errors="replace")


def _browser():
    """Edge (Windows 10/11-д бэлэн) эсвэл Chrome."""
    for env in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        for tail in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
            p = os.path.join(os.environ.get(env) or "", tail)
            if os.environ.get(env) and os.path.isfile(p):
                return p
    return shutil.which("msedge") or shutil.which("chromium") or shutil.which("google-chrome")


def _render(url, timeout=60):
    """JavaScript-ээр бараагаа ачаалдаг хуудсыг харагдахгүй цонхонд нээж уншина. Түр хоосон профайл: таны нэвтрэлт, күүки орохгүй."""
    exe = _browser()
    if not exe or not _public(url):
        return ""
    tmp = tempfile.mkdtemp(prefix="jarvis_web_")
    try:
        r = subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions", "--mute-audio",
                            "--blink-settings=imagesEnabled=false", f"--user-data-dir={tmp}", "--virtual-time-budget=12000", "--dump-dom", url],
                           capture_output=True, timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.stdout[:MAX_BYTES].decode("utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return ""
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class Web:
    """Нэг хайлтын татагч: robots.txt, завсарлага."""

    def __init__(self, opener=_open, render=_render, pause=PAUSE):
        self.opener, self.render, self.pause = opener, render, pause
        self.robots, self.last = {}, {}

    def _wait(self, host):
        gap = self.last.get(host, 0) + self.pause - time.time()
        if gap > 0:
            time.sleep(gap)
        self.last[host] = time.time()

    def allowed(self, url):
        u = urllib.parse.urlsplit(url)
        root = f"https://{u.netloc}"
        if root not in self.robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                self._wait(_host(url))
                text = self.opener(root + "/robots.txt")
            except urllib.error.HTTPError as e:
                if e.code in (401, 403) or e.code >= 500:
                    raise CatalogError(f"{_host(url)} уншихыг зөвшөөрсөнгүй ({e.code})")
                text = ""
            rp.parse([] if "<html" in text[:2000].lower() else text.splitlines())
            self.robots[root] = rp
        return self.robots[root].can_fetch(AGENT, url)

    def get(self, url, rendered=False):
        if not self.allowed(url):
            raise CatalogError(f"{_host(url)}-ийн дүрэм (robots.txt) энэ хуудсыг автоматаар уншихыг хориглосон")
        self._wait(_host(url))
        return self.render(url) if rendered else self.opener(url)


# ---------- Хуудас унших ----------
PRICE = re.compile(r"₮\s*(\d{1,3}(?:[,' ]\d{3})+|\d{3,9})|(\d{1,3}(?:[,' \u00a0]\d{3})+|\d{3,9})\s*(?:₮|төг|MNT)", re.I)
BARE = re.compile(r"^\d{1,3}(?:,\d{3})+$")
SIZE = re.compile(r"\d{2,4}\s*[*xхXХ×]\s*\d{2,4}(?:\s*[*xхXХ×]\s*\d+(?:[.,]\d+)?)?(?:\s*(?:мм|mm))?")
WLT = re.compile(r"(\d{2,4})\s*W\s*x\s*(\d{2,4})\s*L(?:\s*x\s*(\d+(?:\.\d+)?)\s*T)?")
DECOR = re.compile(r"\b[UHWF]\d{3,4}\b")
_ITEM = re.compile(r"/(?:products?|item|baraa)/[^/?#]+", re.I)


class _Page(HTMLParser):
    """Хуудсыг (холбоос, бичвэр) дараалал болгоно."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.flow, self.links, self.ld, self.h1 = [], [], [], None
        self._href, self._skip, self._ld, self._h = None, 0, False, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a":
            self._href = a.get("href")
            if self._href:
                self.links.append(self._href)
        elif tag == "script":
            self._ld = (a.get("type") or "") == "application/ld+json"
            self._skip += 1
        elif tag in ("style", "noscript", "svg"):
            self._skip += 1
        elif tag == "h1":
            self._h = self.h1 is None
        elif tag == "img" and a.get("alt") and self._href:
            self.flow.append((self._href, a["alt"].strip(), True))

    def handle_endtag(self, tag):
        if tag == "a":
            self._href = None
        elif tag in ("script", "style", "noscript", "svg"):
            self._skip, self._ld = max(0, self._skip - 1), False
        elif tag == "h1":
            self._h = False

    def handle_data(self, data):
        if self._ld:
            self.ld.append(data)
        t = " ".join(data.split())
        if self._skip or not t:
            return
        if self._h:
            self.h1 = f"{self.h1} {t}" if self.h1 else t
            if not hasattr(self, "h1_at"):
                self.h1_at = len(self.flow)
        self.flow.append((self._href, t, False))


def _page(text):
    p = _Page()
    p.feed(text)
    p.close()
    return p


def _price(t):
    m = PRICE.search(t)
    if m:
        return int(re.sub(r"\D", "", m.group(1) or m.group(2)))
    return int(t.replace(",", "")) if BARE.match(t) else None


def _dims(t):
    m = WLT.search(t)
    if m:
        return "x".join(x for x in m.groups() if x) + " мм"
    m = SIZE.search(t)
    return "x".join(re.findall(r"\d+(?:[.,]\d+)?", m.group(0))) + " мм" if m else ""


def brand_of(text):
    low = text.lower()
    return next((b for b, words in BRANDS.items() if any(re.search(r"(?<!\w)" + re.escape(w), low) for w in words)), "")


def kind_of(row):
    """Барааны төрөл: ангилал, нэрээр нь. '' = хана, шалны материал биш (ирмэг, цавуу, нугас ...), None = мэдэгдэхгүй."""
    g, n = row.get("group", "").lower(), row["name"].lower()
    t = f"{g} {n}"
    if any(w in t for w in ("ирмэг", "цавуу", "холбогч", "worktop", "ажлын тавцан", "грунт", "олифа", "edging", "плинтус", "хүрээ", "угсралт", "цэвэрлэгч", "ширээ", "сандал", "унтраалга", "бариул")):
        return ""
    if re.search(r"\b(?:22|23|28)\s*[*xх]\s*[\d.]+\s*мм\]", n):
        return ""                         # ирмэгний хэмжээ
    if any(w in t for w in ("эмульс", "будаг", "paint")):
        return "" if any(w in t for w in ("төмрийн", "гадна", "шүршдэг", "резин", "лак")) else "paint"     # дотор хананых биш
    if "чулуун хавтан" in t:
        return "stone"
    if "ханын хавтан" in t or "ханын гоёл" in t:
        return "board"
    if any(w in t for w in ("плита", "керамогранит")) or re.search(r"\btiles?\b", t) and "хавтан" not in g:
        return "tile"
    if any(w in t for w in ("шал", "паркет", "floor", "parquet")):
        return "floor"
    if any(w in g for w in ("хавтан", "ламинат", "хуулга", "аргиллит", "chipboard", "дсп", "mdf")) or DECOR.search(row["name"]) or "хавтан" in n:
        return "board"
    return None


def _categories(text):
    """Хуудсан дотор байгаа ангиллын дугаар → нэр ({"id":156459,"name":"УЯН ЧУЛУУН ХАВТАН"...})."""
    return {a: b.lower() for a, b in re.findall(r'\\?"id\\?":(\d{3,9}),\\?"name\\?":\\?"([^"\\]{2,50})\\?",\\?"uid', text)}


def furn_kind(name):
    """Тавилгын нэрээр төрөл; '' = JARVIS-ийн зурдаггүй, эсвэл багц (ширээ сандал цуг) бараа."""
    low = name.lower()
    for k, words in (("mtable", ("х/ширээ", "хурлын ширээ")), ("boss", ("д/ширээ", "дарга ширээ", "захирлын ширээ")), ("sofa", ("буйдан", "sofa", "диван")),
                     ("", ("тавиур", "шүүгээ", " set", "багц", "+", "coffee", "кофе")), ("dchair", ("dining chair", "гал тогооны ширээний сандал")),
                     ("chair", ("сандал", "chair")), ("desk", ("ширээ", "desk"))):
        if any(w in low for w in words):
            return k
    return ""


_NOT_FURN = re.compile(r"(?i)тавиур|шүүгээ|бүрээс|дэр(?!э)|зөөлөвч|хүүхд|хүүхэд|барын|bar (?:chair|stool)|стул|массаж|эвхдэг|аялал|зуслан|гадаа|тоглоом|косметик|гоо сайхн|үсчин|маникюр|"
                       r"журнал|кофе|coffee|side table|гоёл|толь|нүүр будалт|тв\b|tv\b|зурагт|үйлчилгээ|угаалга|засвар|сэлбэг|дугуй хөл|\bset\b|багц|иж бүрдэл|комплект|\+")


_SOLO = re.compile(r"(?i)(?<!\d)1 (?:хүний )?суудал|массаж|зөөлөн сандал|gaming sofa")      # ганц хүний кресло: буйдан ч, ажлын сандал ч биш


def shop_kind(name, hint=None):
    """Танихгүй сайтын барааны тавилгын төрөл: нэрээр, нэрэнд нь үг байхгүй бол ангиллаар нь (hint).
    Эргэлзээтэйг '' болгоно: JARVIS өөрөө сонгохдоо журналын ширээ, хүүхдийн сандлыг оффист тавих ёсгүй."""
    low = name.lower()
    sofa, seat, table = (bool(re.search(w, low)) for w in (r"буйдан|диван|\bsofa", r"сандал|\bchair", r"ширээ(?!ний сандал)|\bdesk|\btable"))
    if _NOT_FURN.search(low) or _SOLO.search(low) or sofa + seat + table > 1:
        return ""
    eat = re.search(r"зоог|хоол|гал тогоо|ресторан|кафе|dining", low)
    if sofa:
        return "sofa"
    if seat:
        return "dchair" if eat or hint in ("dchair", "dtable") else "chair" if hint == "chair" or re.search(r"оффис|ажлын|хурлын|компьютер|захирл|эргэдэг|office|gaming|ergo", low) else ""
    if table:
        return "mtable" if re.search(r"хурл|х/ширээ|meeting|conference", low) else "boss" if re.search(r"захирл|дарг|д/ширээ|executive", low) else \
            "dtable" if eat or hint == "dtable" else "desk" if hint == "desk" or re.search(r"оффис|ажлын|компьютер|бичгийн|office|\bdesk", low) else ""
    return hint if hint in FURN else ""


def shop_branch(name):
    """Сайтын цэсний нэрээр тавилгын төрөл; 'furn' = холимог тавилга, None = тавилга биш."""
    low = name.lower()
    if re.search(r"бүрээс|дэр(?!э)|хүүхд|хүүхэд|гадаа|үйлчилгээ", low):
        return None
    got = shop_kind(name)
    return got or ("furn" if re.search(r"тавилга|мебель|буйдан|сандал|ширээ|furniture|sofa|chair|table|desk", low) else None)


def furn_size(size):
    """Тавилгын (урт, өргөн) мм; дэлгүүр бичээгүй нь None."""
    m = re.match(r"(\d{3,4})x(\d{3,4})", size or "")
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.match(r"урт (\d{4})", size or "")
    return (int(m.group(1)) if m else None), None


def _furn_dims(size, name):
    """Тавилгыг ихэвчлэн см-ээр бичдэг ("280 x 101 x 89", "2.8м"): мм болгоно."""
    n = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", size or "")]
    if len(n) >= 2 and max(n) <= 400:
        n = [10 * x for x in n]
    if len(n) >= 2:
        return "x".join(f"{x:.0f}" for x in n[:3]) + " мм"
    m = re.search(r"(?<![\d.,])(\d(?:[.,]\d{1,2})?)\s*м(?!\w)", name)
    return f"урт {1000 * float(m.group(1).replace(',', '.')):.0f} мм" if m else ""


def parse_list(text, base):
    """Каталогийн хуудас → [{'name','group','price','url'}]. Сайтын бүтцээс үл хамааран /product/ холбоосоор нь бүлэглэнэ."""
    p, rows, cur, cats, nxt = _page(text), {}, None, _categories(text), _host(base) == "next.mn"
    for href, t, alt in p.flow:
        if href and _ITEM.search(href):
            url = urllib.parse.urljoin(base, href).split("#")[0]
            cur = rows.setdefault(url, {"texts": [], "alt": "", "price": None, "after": 0, "sold": False, "code": "", "size": "", "unit": "", "digits": ""}) if _host(url) == _host(base) else None
        elif href:
            cur = None if cur and cur["texts"] and cur["price"] else cur
        if cur is None:
            continue
        if alt:
            cur["alt"] = cur["alt"] or t
            continue
        if re.fullmatch(r"\d{1,3}", t) and not cur["price"] and href:          # "170" "000" гэж тусдаа бичсэн үнэ
            cur["digits"] = cur["digits"] + t if cur["digits"] and len(t) == 3 else t
            if len(cur["digits"]) > 3:
                cur["split"] = int(cur["digits"])
            continue
        v = _price(t)
        if v is not None and nxt:                    # "+21,999 ₮ Бонус", "96,879 ₮ Сарын төлөлт", дараа нь үнэ, хямдарсан үнэ
            cur["price"] = cur["price"] if t.startswith("+") else min(cur["price"] or v, v)
        elif nxt and t.lower() == "сарын төлөлт":
            cur["price"] = None
        elif v is not None:
            cur["price"] = cur["price"] or v
        elif t.lower() == "үйлдвэрээс захиалах":
            cur["order"] = True
        elif t.lower() in ("дууссан", "дуусcан", "sold out", "out of stock"):
            cur["sold"] = True
        elif t.lower() in ("ш", "ширхэг", "м²", "м2", "мкв", "/мкв", "/ш", "метр квадрат"):
            cur["unit"] = cur["unit"] or ("м²" if "м" in t.lower() else "ш")
        elif re.fullmatch(r"#\s?\S{3,}", t):
            cur["code"] = t[1:].strip()
        elif len(t) > 2 and cur["after"] < 6 and not re.match(r"^[-\d.,%\s]+$", t):
            cur["texts"].append(t)
        cur["after"] += 0 if href and _ITEM.search(href) else 1
    out = []
    for url, r in rows.items():
        texts = list(dict.fromkeys(r["texts"]))
        dims = next((d for d in map(_dims, texts) if d), "")
        plain = [t for t in texts if not re.match(r"[^:]{3,20}: ", t)] or texts
        slug = set(re.findall(r"[a-zа-я0-9]{3,}", urllib.parse.unquote(url).lower()))
        score = lambda s: (len(slug & set(re.findall(r"[a-zа-я0-9]{3,}", s.lower()))), bool(DECOR.search(s)), min(len(s), 60))
        name = r["alt"] if len(r["alt"]) > 3 and (not plain or score(r["alt"]) >= max(map(score, plain))) else max(plain, key=score, default="")
        if _host(base) == "homemall.mn":          # нэр нь хоёр мөр: "Хурлын ширээ", "Х/ширээ 2.8м /саарал/"
            name = ", ".join(plain[:2])
        if nxt:                                   # хэмжээг нь барааны хуудаснаас: энд тоонуудын дараалал нь бичигдээгүй
            name, dims = texts[0] if texts else name, ""
        if not name:
            continue
        group = next((s for s in texts if s != name and re.search(r"(?i)хавтан|ламинат|хуулга|аргиллит|chipboard|ирмэг|worktop|плита|шал|паркет|будаг|эмульс", s)), "")
        group = group or next((cats[seg] for seg in urllib.parse.urlsplit(url).path.split("/") if seg in cats), "")
        out.append({"name": html.unescape(name)[:90], "group": group.split(": ")[-1][:40], "price": r["price"] or r.get("split"), "url": url, "size": dims,
                    "sold": r["sold"], "order": bool(r.get("order")), "code": r["code"], "unit": r["unit"], "brand": brand_of(" ".join(texts + [name]))})
    return out


def parse_gobi(text, base):
    """gobikhangaimebel.mn: "Ор болдог булантай буйдан", "Код: 285", "Хэмжээ: 285x95x195". Үнэ нь сайтад нь байхгүй."""
    out = {}
    for href, t, alt in _page(text).flow:
        if alt or not href and not out:
            continue
        m = re.match(r"(?i)код:\s*(.+)", t) if href else None
        if m:
            out[href]["code"] = m.group(1).strip()[:40] if href in out else ""
        elif href and re.search(r"(?i)буйдан", t) and re.search(r"/catalog/buidan/[^/,]+$", href):
            out.setdefault(href, {"name": t[:90], "group": "", "price": None, "url": urllib.parse.urljoin(base, href), "size": "", "sold": False, "code": "", "unit": "ш", "brand": ""})
        elif not href and out and (d := re.match(r"(?i)хэмжээ:", t) and _dims(t)):
            last = out[next(reversed(out))]
            last["size"] = last["size"] or d
    return [r for r in out.values() if r["code"]]          # кодгүй нь цэсний холбоос


def parse_cards(text, base):
    """Барааны холбоосгүй хуудас (товчоор нээгддэг дэлгүүр): нэр, дараа нь ₮-тэй үнэ, үлдэгдэл гэсэн дараалал."""
    p, out, name = _page(text), {}, ""
    brands = {b for b in map(brand_of, (t for _, t, _ in p.flow)) if b}
    last = None
    for _, t, alt in p.flow:
        if alt:
            continue
        if (m := re.search(r"(?i)үлдэгдэл\W*(\d+)", t)):
            if last:
                last["sold"] = m.group(1) == "0"
            continue
        v = _price(t) if "₮" in t else None
        if v is None:
            name = t if re.search(r"[^\W\d_]{3}", t) and len(t) <= 90 else name
        elif name:
            last = out.setdefault(name, {"name": name, "group": "", "price": v, "url": base.split("#")[0] + "#" + urllib.parse.quote(name), "size": "",
                                         "sold": False, "code": "", "unit": "", "brand": brand_of(name) or (next(iter(brands)) if len(brands) == 1 else "")})
            name = ""
    return list(out.values())


def pages(text, base):
    """Каталогийн үргэлжлэх хуудсууд (?page=2 ...): холбоосноос хамгийн сүүлийн дугаарыг олж, завсрыг нь нөхнө."""
    here, last, sample = urllib.parse.urlsplit(base), 1, None
    for href in _page(text).links:
        u = urllib.parse.urlsplit(urllib.parse.urljoin(base, href))
        m = re.search(r"(?:^|&)page=(\d+)", u.query)
        if m and u.netloc == here.netloc and u.path == here.path and int(m.group(1)) > last:
            last, sample = int(m.group(1)), u
    return [urllib.parse.urlunsplit(sample._replace(query=re.sub(r"(^|&)page=\d+", rf"\g<1>page={k}", sample.query), fragment=""))
            for k in range(2, min(last, MAX_PAGES) + 1)] if sample else []


def branches(text, base):
    """Танихгүй сайтын нүүрнээс материалын ангилал, барааны жагсаалт руу орох холбоосууд: [(хаяг, төрөл)]."""
    out = {}
    for href, t, _ in _page(text).flow:
        if not href or len(t) > 60:
            continue
        url, low = urllib.parse.urljoin(base, href).split("#")[0], t.lower()
        if _host(url) != _host(base) or url.rstrip("/") == base.rstrip("/") or _ITEM.search(href):
            continue
        kind = kind_of({"name": t, "group": t}) or shop_branch(t)
        if kind or any(w in low for w in ("бүтээгдэхүүн", "бүх бараа", "каталог", "products", "shop", "интерьер")):
            out.setdefault(url, kind or None)
    return sorted(out.items(), key=lambda kv: kv[1] is None)[:MAX_BRANCH]


def parse_product(text):
    """Барааны хуудсаас олдсон талбарууд; байхгүй бол түлхүүр нь ч байхгүй."""
    p, out = _page(text), {}
    try:
        for block in p.ld:
            data = json.loads(block)
            for d in data if isinstance(data, list) else [data]:
                if isinstance(d, dict) and d.get("@type") == "Product":
                    offer = d.get("offers") or {}
                    offer = offer[0] if isinstance(offer, list) and offer else offer
                    brand = d.get("brand")
                    out = {"name": d.get("name"), "code": d.get("sku"), "brand": brand.get("name") if isinstance(brand, dict) else brand,
                           "price": int(float(offer["price"])) if isinstance(offer, dict) and offer.get("price") else None}
    except (ValueError, TypeError, KeyError):
        pass
    out = {k: v for k, v in out.items() if v}
    at = max(0, getattr(p, "h1_at", 0) - 3)          # брэнд нь гарчгийн дээр байдаг
    texts = [t for _, t, alt in p.flow[at:at + 160] if not alt]
    stop = next((i for i, t in enumerate(texts) if i > 45 and re.search(r"(?i)төстэй|холбоотой бараа|санал болгох", t) or re.fullmatch(r"(?i)төстэй (?:бүтээгдэхүүн|бараанууд)", t)), len(texts))
    texts = texts[:stop]
    body = " | ".join(texts)
    if p.h1:
        out.setdefault("name", p.h1)
    if (m := re.search(r"(?:#[\s|]*|код:?[\s|]*)([A-Za-z0-9][\w./-]{3,})", body)):
        out.setdefault("code", m.group(1))
    if (d := next((d for d in map(_dims, texts) if d), "")):
        m = re.search(r"(?i)хэмжээ \(өргөн\W+өндөр\W+гүн[^|]*\| \d+(?:[.,]\d+)?\W(\d+(?:[.,]\d+)?)\W(\d+(?:[.,]\d+)?)", body)
        n = d.split(" ")[0].split("x")
        out["size"] = f"{n[0]}x{n[2]}x{n[1]} мм" if m and len(n) == 3 else d        # дэлгүүр өндрийг нь гүнээс өмнө бичсэн
    if (m := re.search(r"(?i)үлдэгдэл[\W_]{0,8}(\d+)", body)):
        out["stock"] = int(m.group(1))
    if re.search(r"(?i)метр квадрат|/\s*(?:мкв|м²|м2)(?!\w)", body):
        out["unit"] = "м²"
    elif re.search(r"(?i)\d[\s|]*(?:ш|ширхэг)(?!\w)", body) or (out.get("stock") and out.get("size", "").count("x") == 2):
        out["unit"] = "ш"                  # "/ 1 ш", "20ш дээш", эсвэл бүтэн хавтангийн хэмжээ + үлдэгдлийн тоо
    if (m := re.search(r"(?i)(\d{1,3})(?:\s*-\s*\d{1,3})?\s*мкв", body)):
        out["cover"] = int(m.group(1))     # 1 сав будаг хүрэх талбай: худалдагчийн бичсэний бага нь
    if (b := brand_of(body)):
        out.setdefault("brand", b)
    if (v := next((v for v in map(_price, texts) if v), None)):
        out.setdefault("price", v)
    return out


# ---------- Хэрэглэгчийн хуулсан зарын бичвэр (Facebook, Instagram) ----------
_NUM = r"\d{1,3}(?:,\d{3})+(?!\d)|\d{1,3}(?:\.\d{3})+(?!\d)|\d{1,3}(?:'\d{3})+(?!\d)|\d{1,3}(?:[ \u00a0]\d{3})+(?![\d.,'])|\d+(?:[.,]\d{1,2})?"
_MONEY = re.compile(rf"(?i)(?:₮\s*(?P<a>{_NUM})|(?<![\d.,])(?P<b>{_NUM})\s*(?P<m>мянган?|мян|myanga|mynga|сая|saya|[кk](?!\w))?\s*(?P<c>₮|төгрөг\w*|төг\w*|tugrug|tug!?|mnt)?)")
_RANGE = re.compile(rf"(?:{_NUM})\s*(?:мянга|мян|[кk])?\s*₮?\s*[-–—~]\s*(?:{_NUM})\s*(?:мянга|мян|[кk](?!\w)|₮|төг)", re.I)
_PER = re.compile(r"(?i)(?:/|нэг\s+)?\s*(?<!\w)(м2|м²|мкв|м\.кв|m2|m²|ш|ширхэг|sh|shirheg)(?!\w)\.?")
_LABEL = re.compile(r"(?i)(?<!\w)(?:үндсэн\s+|шинэ\s+|хямдарсан\s+|хямдралтай\s+|одоогийн\s+)?(?:үнэ|vne|une|үнийн дүн|price)(?!\w)\s*[:=\-]?")
_OLD_PRICE = re.compile(r"(?i)хуучин үнэ|өмнөх үнэ|үндсэн үнэ")
_SKIP = re.compile(r"(?i)^#|https?://|www\.|@\w|утас|утсаар|холбогдо|хаяг\b|хаяг:|байршил|цагийн хуваарь|ажиллах цаг|хүргэлт|see more|like|comment|share|чат\w* бич|messenger|^\W*\d{4}[ -]?\d{4}\W*$")


def _hide(t):
    """Хэмжээ (600x1200), зузаан, жин, эзлэхүүний (18л, 8мм) тоог үсгээр түр орлуулна."""
    swap = lambda m: m.group(0).translate(_AS_LETTER)
    return re.sub(r"(?i)\d+(?:[.,]\d+)?\s*(?:мм|см|mm|cm|кг|kg|л|l|м|m)(?![\w²2])", swap, SIZE.sub(swap, t))


_AS_LETTER = {ord("0") + i: 0xE000 + i for i in range(10)}
_AS_DIGIT = {v: k for k, v in _AS_LETTER.items()}


def _show(t):
    return t.translate(_AS_DIGIT)


def _hand_dims(t):
    """Хэмжээ мм-ээр. Зард плитаг "60x120" эсвэл "60x60 см" гэж см-ээр бичдэг."""
    d, m = _dims(t), SIZE.search(t)
    if not d or not m or WLT.search(t):
        return d
    n = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", d)]
    unit = re.match(r"\s*(см|cm|мм|mm)", t[m.end():], re.I)
    cm = unit and unit.group(1).lower() in ("см", "cm") or not unit and not re.search(r"(?i)мм|mm", m.group(0)) and max(n[:2]) <= 120
    return "x".join(f"{x * 10 if cm else x:g}" for x in n) + " мм"


def _cost(t):
    """Мөрийн үнэ: (төгрөг эсвэл None, үнэгүй бичвэр). Үнэ гэж тэмдэглээгүй тоог (хэмжээ, утас, код) үнэ гэж тооцохгүй."""
    t = _hide(t)                                    # "2800x2070x18 165,000₮": хэмжээний тоо үнэтэй нийлэхгүй
    if _RANGE.search(t):
        return None, _show(t)
    tagged = _LABEL.search(t)
    for m in _MONEY.finditer(t, tagged.end() if tagged else 0):
        num, scale = m.group("a") or m.group("b"), (m.group("m") or "").lower()
        if not (m.group("a") or m.group("c") or scale or tagged):
            continue
        if re.fullmatch(r"\d{1,3}(?:[.,' \u00a0]\d{3})+", num):
            v = int(re.sub(r"\D", "", num))
        else:
            v = float(num.replace(",", "."))
        v = round(v * (1_000_000 if scale.startswith(("са", "sa")) else 1000 if scale else 1))
        if v < 500:
            continue
        rest = t[:m.start()] + " " + t[m.end():]
        return v, _show(_LABEL.sub(" ", rest))
    return None, _show(t)


def goods_text(command, url):
    """Чатын тушаалаас хаяг, "facebook", "baraa nem" гэсэн үгсийг хасаж зөвхөн зарын бичвэрийг үлдээнэ."""
    page = re.escape(_site(url).split("/")[-1])
    t = re.sub(r"(?i)(?:https?://)?(?:[a-z-]+\.)*(?:facebook|instagram|fb)\.com\S*", " ", command)
    t = re.sub(rf"(?i)(?<!\w)(?:{page}[\w-]*|facebook[\w-]*|fbook[\w-]*|fb|instagram[\w-]*|фэйсбү?үк[\w-]*|фейсбү?үк[\w-]*|(?:дэлгүүр|delguur|хуудас|huudas)\w*"
               r"|бараа|барааг|baraa|baraag|зар|зарыг|zar|zariig|нэм|нэмээрэй|нэмээд|нэмнэ|nem|nemeerei|nemeed|nemne)(?!\w)", " ", t)
    return "\n".join(x for x in (re.sub(r"[ \t]+", " ", y).strip(" :,-") for y in t.splitlines()) if x)


def parse_goods(text, kind=None):
    """Зарын бичвэр → [{'name','group','price','size','unit','code','kind'}]. Мөр бүрийн үнэ нь өмнөх нэрэндээ хамаарна.
    kind: хэрэглэгчийн сонгосон төрөл, үгүй бол нэрээр нь таньж, танигдаагүй бол None үлдээнэ."""
    out, head, size, was = [], [], "", False

    def tidy(t):
        t = re.sub(r"^\s*(?:[^\w(]+|\d{1,2}[.)]\s+)+", "", t)
        return re.sub(r"\s+", " ", re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", " ", t)).strip(" -–—:;,.|/=*•")

    def named(t):
        return bool(re.search(r"[^\W\d_]{3}", t)) and not _SKIP.search(t)

    def put(name, price, dims, unit):
        group = next((h for h in head if h != name), "")
        row = {"name": name[:90].strip(), "group": group[:30], "price": price, "size": dims, "unit": unit, "code": (DECOR.search(name) or [""])[0]}
        row["kind"] = kind or furn_kind(name) or kind_of(row)
        if row["kind"] is None:                      # латинаар бичсэн: "havtan", "parket", "budag"
            low = f"{name} {group}".lower()
            row["kind"] = next((k for k in KIND_ORDER if k in CODE for w in KIND_WORDS[k]
                                if re.search(r"(?<!\w)" + re.escape(w.rstrip("!")) + (r"(?!\w)" if w.endswith("!") else ""), low)), None)
        out.append(row)
    for line in text.splitlines():
        if not line.strip() or _SKIP.search(line) and _cost(line)[0] is None:
            continue
        price, rest = _cost(line)
        dims = _hand_dims(rest)
        per = _PER.search(rest) if price else None
        unit = ("м²" if per.group(1).lower().startswith(("м", "m")) else "ш") if per else ""
        if price is None:
            t = tidy(rest)
            bare = tidy(re.sub(r"(?i)хэмжээ|зузаан|size", "", WLT.sub("", SIZE.sub("", t))))
            if dims and not named(bare):                 # зөвхөн хэмжээний мөр
                if out and not head and not out[-1]["size"]:
                    out[-1]["size"] = dims
                else:
                    size = dims
            elif named(t) and len(t) <= 160:
                head = [t] if was else head + [t]
                size, was = dims or ("" if was else size), False
            continue
        if _OLD_PRICE.search(line):
            continue
        name = tidy(_PER.sub(" ", rest, count=1) if per else rest)
        name = name if named(re.sub(r"(?i)хямд\w*|хэмжээ|зузаан|одоо|шинэ|зөвхөн|ердөө|метр|мм", "", name)) else ""
        if name:
            put(name, price, dims or size, unit)
        elif head and not was:
            put(head[0], price, dims or size, unit)
        elif out and re.search(r"(?i)хямд|одоо|шинэ|sale", line):
            out[-1]["price"] = price                     # "Үнэ 90,000₮", дараагийн мөрөнд "Хямдарсан үнэ 70,000₮"
        size, was = "", True
    if not out and head:                                 # үнэгүй зар: эхний мөр нь бараа
        put(next((h for h in head if kind_of({"name": h}) or furn_kind(h)), head[0]), None, size, "")
    return out


# ---------- Каталог, хайлт ----------
class Catalog:
    """Хадгалсан холбоосууд (suppliers.json) ба сүүлд уншсан каталог (materials.json). Хоёулаа data/ дотор тул шинэчлэлтэд хадгалагдана."""

    def __init__(self, data_dir, web=None):
        self.dir = Path(data_dir)
        self.web = web or Web()
        self.lock = threading.Lock()
        self.cache = self._read("materials.json")
        self.links_data = self._read("suppliers.json")

    def _read(self, name):
        try:
            d = json.loads((self.dir / name).read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def _write(self, name, data):
        tmp = (self.dir / name).with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.dir / name)

    # ----- дэлгүүрийн холбоос -----
    def links(self):
        """[{'url','site','note'}]: анхны жагсаалт + хэрэглэгчийн нэмсэн, хассаныг нь оруулахгүй."""
        gone = set(self.links_data.get("removed") or [])
        out = {_site(u): {"url": u, "site": _site(u), "note": n} for u, n in DEFAULT_LINKS if _site(u) not in gone}
        for r in self.links_data.get("links") or []:
            if isinstance(r, dict) and r.get("url") and _public(r["url"]):
                out[_site(r["url"])] = {"url": r["url"], "site": _site(r["url"]), "note": self._known(_site(r["url"])) or str(r.get("note") or "")}
        for site, r in out.items():
            if is_social(site):
                n = len(self.goods(site))
                r["note"] = "; ".join(x for x in (r["note"], f"таны оруулсан {n} бараа" if n else SOCIAL_NOTE) if x)
        return list(out.values())

    @staticmethod
    def _known(site):
        """Мэддэг сайтын тайлбар: өмнөх хувилбарын хадгалсан "олдсонгүй" гэсэн тэмдэглэлийг дарна."""
        return NO_GOODS.get(site) or next((n for u, n in DEFAULT_LINKS if _site(u) == site), "")

    # ----- гараар оруулсан бараа (Facebook, Instagram) -----
    def goods(self, site=None):
        """Хэрэглэгчийн зарын бичвэрээс оруулсан бараа. Хуучирсан үнэ нь old: өөрөө сонгохгүй, жагсаалтад анхааруулгатай."""
        out = []
        for r in self.links_data.get("goods") or []:
            if not isinstance(r, dict) or not r.get("name") or r.get("kind") not in CODE or (site and r.get("site") != site):
                continue
            try:
                age = (time.time() - time.mktime(time.strptime(str(r.get("date")), "%Y-%m-%d"))) / 86400
            except (ValueError, OverflowError):
                age = HAND_DAYS + 1
            out.append(dict({"brand": "", "group": "", "price": None, "size": "", "unit": "", "code": ""}, **r, hand=True, sold=False, old=age > HAND_DAYS))
        return out

    def add_goods(self, url, text, kind=None):
        """Зарын бичвэрийн барааг хадгална. Хэрэглэгчид хэлэх бичвэр: юуг яаж ойлгосноо мөр бүрээр."""
        url = re.sub(r"^http://", "https://", url if "://" in url else "https://" + url)
        site = _site(url)
        if not _public(url) or not is_social(site) or "/" not in site:
            raise CatalogError("Facebook, Instagram дэлгүүрийн хуудасны хаяг хэрэгтэй (жишээ: https://www.facebook.com/miniibaishin/).")
        rows = parse_goods(text, kind)
        good = [r for r in rows if r["kind"] in CODE]
        bad = [r["name"] for r in rows if r["kind"] not in CODE]
        if not rows:
            raise CatalogError("Бичвэрээс бараа танигдсангүй. Нэр, үнийг нь ингэж бичнэ үү: \"Egger H1180 хавтан 2800x2070x18 мм, 165,000₮\".")
        day, page = time.strftime("%Y-%m-%d"), next((r["url"] for r in self.links() if r["site"] == site), url.split("#")[0])
        keep = list(self.links_data.get("goods") or [])
        for r in good:
            r.update(site=site, date=day, brand=brand_of(f"{r['name']} {r['group']}"),
                     url=page + "#" + hashlib.md5(f"{r['name'].lower()}|{r['size']}".encode()).hexdigest()[:10])
            if r["kind"] in FURN:
                r.update(size=_furn_dims(r["size"], r["name"]), unit="ш")
            keep = [k for k in keep if k.get("url") != r["url"]] + [r]           # дахин оруулбал үнэ, огноо нь шинэчлэгдэнэ
        if good:
            self.links_data = dict(self.links_data, goods=keep)
            if site not in {r["site"] for r in self.links()}:
                self._keep(page, "")
            else:
                self._write("suppliers.json", self.links_data)
        out = [f"{site}: {len(good)} бараа нэмлээ."] if good else [f"{site}: бараа нэмсэнгүй."]
        out += [f"• {KIND_MN[r['kind']]}: {r['name']}" + (f", {r['size']}" if r["size"] else "") + f", {money(r)}" for r in good]
        if any(r["price"] and not r["unit"] and r["kind"] != "paint" for r in good):
            out.append("⚠️ Нэгж нь бичигдээгүй үнэ бий. Нийт дүнд оруулахын тулд \"165,000₮/ш\" эсвэл \"45,000₮/м²\" гэж дахин оруулаарай.")
        if bad:
            out.append("⚠️ Төрөл нь танигдаагүй тул оруулаагүй: " + "; ".join(bad[:6]) + ". Нэр дээр нь будаг, хавтан, плита, шал гэх мэт төрлийг нь нэмж бичээрэй.")
        return "\n".join(out)

    def remove_goods(self, url):
        self.links_data = dict(self.links_data, goods=[r for r in self.links_data.get("goods") or [] if r.get("url") != url])
        self._write("suppliers.json", self.links_data)

    def add(self, url):
        """Холбоос хадгалаад, уншиж болох эсэхийг шууд шалгана. Хэрэглэгчид хэлэх нэг мөр."""
        url = url.strip()
        url = url if "://" in url else "https://" + url
        url = re.sub(r"^http://", "https://", url)
        if not _public(url):
            raise CatalogError("Зөв сайтын хаяг биш байна (жишээ: https://b2b-f.mn/mn).")
        site = _site(url)
        if is_social(site):
            if "/" not in site:
                raise CatalogError("Энэ нь дэлгүүрийн хуудасны хаяг биш байна. Хуудсыг нь нээгээд хаягийн мөрнөөс нь хуулаарай (жишээ: https://www.facebook.com/miniibaishin/).")
            self._keep(url, next((n for u, n in DEFAULT_LINKS if _site(u) == site), ""))
            return f"{site} хадгаллаа. Facebook, Instagram-ийг автоматаар унших боломжгүй: барааны зарынх нь бичвэрийг хуулаад 🏬 цонхны \"Бараа нэмэх\" товчоор оруулаарай."
        self._keep(url, "")                          # эхлээд хадгална: шалгалт удаан байж болно
        if site in IDLE:
            note = self._known(site)
            self._keep(url, note)
            return f"{site} хадгаллаа. {note[0].upper() + note[1:]}."
        rows, errors = [], []
        for u, kind in self._sources(site, url, None):
            got, err = self._load(u, kind)
            rows += got
            errors += [err] if err else []
        good = [r for r in rows if r.get("kind")]
        count = {k: sum(r["kind"] == k for r in good) for k in KIND_ORDER}
        kinds = ", ".join(f"{KIND_MN[k]} {n}" for k, n in count.items() if n)
        note = f"{len(good)} бараа уншигдсан: {kinds}" if good else \
            (errors[0] if errors and not rows else f"{len(rows)} бараа уншсан ч материал, ширээ, сандал, буйдан алга" if rows else "бараа уншигдсангүй")
        self._keep(url, note)
        return f"{site} хадгаллаа. " + (note[0].upper() + note[1:] + "." if good else f"⚠️ Гэхдээ одоогоор эндээс бараа сонгож чадахгүй: {note}.")

    def _keep(self, url, note):
        site = _site(url)
        rows = [r for r in self.links_data.get("links") or [] if _site(r.get("url", "")) != site]
        self.links_data = {**self.links_data, "links": rows + [{"url": url, "note": note}], "removed": [h for h in self.links_data.get("removed") or [] if h != site]}
        self._write("suppliers.json", self.links_data)

    def remove(self, site):
        if site not in {r["site"] for r in self.links()}:
            return False
        self.links_data = {**self.links_data, "links": [r for r in self.links_data.get("links") or [] if _site(r.get("url", "")) != site],
                           "goods": [r for r in self.links_data.get("goods") or [] if r.get("site") != site],
                           "removed": sorted(set(self.links_data.get("removed") or []) | {site})}
        self._write("suppliers.json", self.links_data)
        return True

    def answer(self, ask):
        """question()-ий хариу: тухайн дэлгүүрээс юу уншдаг, сүүлд хэзээ уншсан, яаж хайлгах."""
        site, kind = ask["site"], ask["kind"]
        saved = {r["site"]: r for r in self.links()}
        if site and is_social(site):
            return f"Үгүй, {site.split('/')[0]}-ийг автоматаар уншдаггүй: дүрмээрээ хориглодог. Зарынх нь бичвэрийг хуулаад 🏬 цонхны \"Бараа нэмэх\" товчоор оруулбал бусад дэлгүүрийн бараатай адил хайж, сонгоно."
        if site and site not in saved:
            return f"{site} одоогоор миний жагсаалтад алга. \"https://{site} sait nem\" гэж бичвэл нэмээд, эндээс материал уншиж болох эсэхийг шууд шалгаад хэлнэ."
        if site in IDLE:
            return f"Үгүй, {site}-ээс материал хайдаггүй ({saved[site]['note']})."
        if not site:
            names = ", ".join(s for s in saved if s in SITES)
            return f"Тийм, хадгалсан дэлгүүрүүдийнхээ сайтаас материалын нэр, код, үнэ, хэмжээ, холбоосыг уншиж чадна: {names}. Ингэж бичээрэй: \"{EXAMPLE.get(kind, 'egger havtan')} hai\"."
        sells = list(SITES.get(site, {}))
        names = ", ".join(KIND_MN[k] for k in sells)
        if kind and kind != "furn" and sells and kind not in sells:
            return f"{site}-ээс {KIND_MN[kind]} уншдаггүй, эндээс зөвхөн {names} уншдаг. Бусад дэлгүүрээс хайлгах бол: \"{EXAMPLE[kind]} hai\"."
        kind = kind if kind in KIND_WORDS and kind != "furn" else sells[0] if sells else None
        with self.lock:
            read = [self.cache[u] for u, _ in self._sources(site, saved[site]["url"], kind) if (self.cache.get(u) or {}).get("rows")]
        n = sum(r.get("kind") == kind if kind else bool(r.get("kind")) for x in read for r in x["rows"])
        last = f" Сүүлд {time.strftime('%Y-%m-%d', time.localtime(max(x.get('time', 0) for x in read)))}-нд {n} бараа уншсан." if n else " Одоогоор уншсан бараа хадгалагдаагүй байна."
        return f"Тийм, {site}-ээс {KIND_MN[kind] if kind else 'материал'} уншиж чадна: нэр, код, үнэ, хэмжээ, холбоосыг нь авдаг, зургийг нь татдаггүй.{last} " \
            f"Одоо хайлгах бол ингэж бичээрэй: \"{site}-ees {re.sub('^(?:egger|samhwa) ', '', EXAMPLE.get(kind, 'material'))} hai\"."

    # ----- унших -----
    def _sources(self, site, url, kind):
        """[(каталогийн хуудас, төрөл)]"""
        if site in SITES:
            return [(u, k) for k, us in SITES[site].items() if kind in (None, k) for u in us]
        return [(url, None)]

    def _load(self, url, kind=None):
        """Нэг каталог: (мөрүүд, алдаа). Сүлжээ тасарвал, сайт унавал өмнөх хуулбар."""
        with self.lock:
            old = self.cache.get(url) or {}
        if old.get("rows") and time.time() - old.get("time", 0) < FRESH:
            return old["rows"], ""
        web, site = self.web, _host(url)
        try:
            rows, seen = {}, ""
            for rendered in (True, False) if site in SCRIPTED else (False, True):
                text = web.get(url, rendered)
                seen = seen or text
                for r in parse_gobi(text, url) if site == "gobikhangaimebel.mn" else parse_list(text, url):
                    rows[r["url"]] = r
                root = site not in SITES and urllib.parse.urlsplit(url).path.strip("/") in ("", "mn", "en") and bool(branches(text, url))
                if rows and not root:
                    for nxt in pages(text, url):
                        more = parse_list(web.get(nxt, rendered), nxt)
                        if not {r["url"] for r in more} - set(rows):
                            break                    # хуудаслалт ажиллахгүй байна
                        rows.update({r["url"]: r for r in more})
                    break
                if site not in SITES and rendered and not rows:   # холбоосгүй карт
                    rows = {r["url"]: r for r in parse_cards(text, url)}
                    if rows:
                        break
                if site not in SITES:                # нүүр хуудас: материалын ангиллууд руу нь орно
                    for sub, k in branches(text, url)[:4 if rendered else MAX_BRANCH]:
                        try:
                            got = parse_list(web.get(sub, rendered), sub)
                        except (CatalogError, OSError):      # нэг ангилал нээгдэхгүй бол бусдыг нь уншина
                            continue
                        for r in got:
                            old_hint = (rows.get(r["url"]) or {}).get("hint")
                            rows[r["url"]] = dict(r, hint=old_hint if old_hint not in (None, "furn") else k)
                    if rows:
                        break
            if not rows:
                raise CatalogError(f"{site} дээр бараа уншигдсангүй" + (" (робот шалгалттай)" if re.search(r"(?i)security checkpoint|verify (?:your browser|you are human)|just a moment", seen) else ""))
            day, out = time.strftime("%Y-%m-%d"), []
            for r in rows.values():
                k = kind_of(r)
                hint = r.pop("hint", None)
                r = dict(r, date=day, kind=(None if hint in KIND_FURN else hint) or kind if k is None else k)
                if kind is None and site not in SITES and not r["kind"]:          # танихгүй сайтын тавилга
                    r["kind"] = shop_kind(r["name"], hint) or r["kind"]
                    if r["kind"] in FURN:
                        r.update(size=_furn_dims(r["size"], r["name"]), unit="ш", group="")
                if kind in FURN:
                    got = furn_kind(r["name"])
                    r.update(kind=got if site == "homemall.mn" or (got == "" and kind != "dchair") else kind, size=_furn_dims(r["size"], r["name"]), unit="ш", group="")
                if site == "next.mn" and (r["kind"] in ("sofa", "chair", "dchair")) and _SOLO.search(r["name"]):
                    r["kind"] = ""
                if kind == "stone" and k is not None and k != "":
                    r["kind"] = "stone"
                if site == "homedeco.mn":
                    r["brand"] = r["brand"] or "Hansol"
                if site == "b2b-f.mn" and not r["brand"] and EGGER.match(r["name"]):
                    r["brand"], r["guess"] = "Egger", True
                out.append(r)
            with self.lock:
                self.cache[url] = {"time": time.time(), "rows": out}
                self._write("materials.json", self.cache)
            return out, ""
        except CatalogError as e:
            return old.get("rows") or [], str(e)
        except urllib.error.HTTPError as e:
            return old.get("rows") or [], f"{site} одоогоор автоматаар уншуулсангүй ({'робот шалгалттай, ' if e.code in (403, 409, 429) else ''}{e.code}), дараа дахин оролдоно"
        except (OSError, ValueError) as e:         # URLError, timeout, SSL бүгд OSError
            return old.get("rows") or [], f"{site} нээгдсэнгүй ({type(e).__name__})"

    def rows(self, kinds=None, site=None, url=None, budget=BUDGET):
        """Хадгалсан сайтуудыг зэрэг уншина (сайт бүрт нэг урсгал). (мөрүүд, алдаанууд, амжсан сайтууд)"""
        if site:
            url = url or next((r["url"] for r in self.links() if r["site"] == site), f"https://{site}/")
            todo = {} if is_social(site) else {site: self._sources(site, url, None)}
        else:
            todo = {r["site"]: self._sources(r["site"], r["url"], None) for r in self.links() if r["site"] not in IDLE and not is_social(r["site"])}
        if kinds:
            todo = {h: [(u, k) for u, k in us if k in kinds or k is None] for h, us in todo.items()}
        todo = {h: us for h, us in todo.items() if us}

        def work(us):
            return [self._load(u, k) for u, k in us]
        pool = ThreadPoolExecutor(max_workers=max(1, len(todo)))
        jobs = {pool.submit(work, us): h for h, us in todo.items()}
        done, late = wait(jobs, timeout=budget)
        pool.shutdown(wait=False)                    # удаан сайт цаанаа дуусаад дараагийн удаад бэлэн болно
        out, errors, read = {}, [f"{jobs[j]} удаан байна, энэ удаад хүлээсэнгүй" for j in late], []
        for j in jobs:
            if j not in done:
                continue
            for got, err in j.result():
                if err:
                    errors.append(err)
                else:
                    read.append(jobs[j])
                for r in got:
                    out.setdefault(r["url"], dict(r, old=bool(err)))
        for r in SAVED:                        # сайт уншигдаагүй бол л нөөц жагсаалт
            h = _host(r["url"])
            if h in todo and h not in read and r["url"] not in out:
                out[r["url"]] = dict(r, old=True, sold=False)
        mine = self.goods(site) if not site or is_social(site) else []
        for r in mine:
            out.setdefault(r["url"], r)
        if site and is_social(site) and not mine:
            errors.append(f"{site}-ээс оруулсан бараа алга: зарынх нь бичвэрийг 🏬 цонхны \"Бараа нэмэх\" товчоор оруулна уу")
        return [r for r in out.values() if r["kind"] and (not kinds or r["kind"] in kinds)], sorted(set(errors)), sorted(set(read))

    def search(self, req, limit=6, style="scandinavian"):
        """{'rows', 'errors', 'loose': өнгө таараагүй, 'total'}"""
        kind = req.get("kind")
        rows, errors, _ = self.rows({kind} if kind else None, req.get("site"), req.get("url"))
        rows, loose = narrow(rows, req)
        rows = rank(rows, style, bool(req.get("colors")))
        top = _mix(rows)[:limit] if kind not in FURN else rows[:limit]
        if kind in FURN:                            # хэмжээ, код нь зөвхөн барааны хуудсанд байдаг
            for i, r in enumerate(top):
                top[i], err = (r, "") if r["old"] else self.detail(r)
                errors = errors + [err] if err and err not in errors else errors
        return {"rows": top, "errors": errors, "loose": loose, "total": len(rows)}

    # ----- өөрөө сонгох -----
    def colors(self):
        """Samhwa-гийн өнгөний хуудас: [(hex, код, нэр, хуудас)]. (мөрүүд, алдаа)"""
        with self.lock:
            old = self.cache.get(COLOR_PAGE) or {}
        if old.get("rows") and time.time() - old.get("time", 0) < 30 * FRESH:
            return old["rows"], ""
        try:
            rows = parse_colors(self.web.get(COLOR_PAGE))
            if not rows:
                raise CatalogError("spsamhwa.com-оос өнгөний код уншигдсангүй")
            with self.lock:
                self.cache[COLOR_PAGE] = {"time": time.time(), "rows": rows, "date": time.strftime("%Y-%m-%d")}
                self._write("materials.json", self.cache)
            return rows, ""
        except CatalogError as e:
            return old.get("rows") or [], str(e)
        except (OSError, ValueError) as e:
            return old.get("rows") or [], f"spsamhwa.com нээгдсэнгүй ({type(e).__name__})"

    def color(self, style, words=(), code=""):
        """Ханын будгийн код: хэрэглэгч хэлсэн бол тэр нь, үгүй бол Samhwa-гийн хуудаснаас хэв маягийн зорилтот өнгөтэй хамгийн ойр нь."""
        if "spsamhwa.com" not in {r["site"] for r in self.links()}:
            return code, ""
        rows, err = self.colors()
        if code:
            r = next((r for r in rows if r[1].upper().endswith(code.upper())), None)
            return (f"{r[1]} {r[2]}" if r else code), ""
        goal = STYLE.get(style, STYLE["scandinavian"])[1]
        if words:
            goal = PAINT_GOAL.get(words[0], goal)
        rgb = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
        g = rgb(goal)
        r = min(rows, key=lambda r: (sum((a - b) ** 2 for a, b in zip(rgb(r[0]), g)), r[1]), default=None)
        return (f"{r[1]} {r[2]}" if r else ""), err

    def auto(self, kinds, style, req=None):
        """Хэрэглэгчээс асуухгүйгээр төрөл бүрээс нэгийг сонгоно. ({төрөл: бараа}, анхааруулга)"""
        rows, errors, _ = self.rows(set(kinds), (req or {}).get("site"), (req or {}).get("url"))
        out = {}
        for k in kinds:
            some = [r for r in rows if r["kind"] == k]
            if req:
                some, loose = narrow(some, req)
                if loose:
                    errors.append(f"\"{', '.join(req['colors'])}\" гэсэн нэртэй {KIND_MN[k]} олдсонгүй, ойролцоог авлаа")
            best = pick(some, style, bool(req and req.get("colors")))
            if not best:
                errors.append(f"{KIND_MN[k]}: тохирох бараа олдсонгүй")
                continue
            best, err = (best, "") if best["old"] else self.detail(best)
            errors += [err] if err else []
            if k == "paint" and best["brand"] in ("Samhwa", ""):
                best["color"], err = self.color(style, (req or {}).get("colors") or (), (req or {}).get("color") or "")
                errors += [err] if err else []
            elif k == "paint":
                best["color"] = (req or {}).get("color") or ""
            out[k] = best
        return clean(out), errors

    def detail(self, row):
        """Сонгосон барааны хуудсыг нээж код, хэмжээ, нэгж, үлдэгдлийг нөхнө. (мөр, алдаа)"""
        if "#" in row["url"]:                          # барааны тусдаа хуудасгүй дэлгүүр
            return row, ""
        key = "detail " + row["url"]
        with self.lock:
            old = self.cache.get(key) or {}
        try:
            if time.time() - old.get("time", 0) < FRESH:
                got = old["got"]
            else:
                page = self.web.get(row["url"])
                if re.search(r"(?i)security checkpoint", page[:20000]):
                    raise CatalogError(f"{_host(row['url'])} барааны хуудсаа автоматаар уншуулсангүй")
                got = parse_product(page)
                with self.lock:
                    self.cache[key] = {"time": time.time(), "got": got}
                    self._write("materials.json", self.cache)
        except CatalogError as e:
            return row, str(e)
        except (OSError, ValueError) as e:
            return row, f"{_host(row['url'])} нээгдсэнгүй ({type(e).__name__})"
        if row["kind"] in FURN:
            got["size"] = _furn_dims(got.get("size"), row["name"])
            if _host(row["url"]) != "homemall.mn" and got.get("name"):
                row = dict(row, name=got["name"])          # жагсаалтад "Эрэлттэй" гэх мэт шошго холилддог
        out = {k: v for k, v in row.items() if not (k == "brand" and row.get("guess") and got.get("brand"))}
        for k in ("code", "size", "brand", "price", "stock", "unit") + (("cover",) if row["kind"] == "paint" else ()):       # жагсаалтын үнэ нь үндсэн хавтангийнх: хуудсанд ирмэгийн үнэ ч бий
            if not out.get(k) and got.get(k):
                out[k] = got[k]
        return out, ""


PAINT_GOAL = {"цагаан": "#F4F2EE", "саарал": "#CFCFCC", "хар": "#2B2B2C", "шаргал": "#E9DDC8", "бор": "#8A6F58", "ногоон": "#A9B8A2", "цэнхэр": "#B4C6D3"}


def parse_colors(text):
    """Samhwa-NCS 950 хуудасны товчнууд: өнгө, NCS код, нэр, номын хуудас."""
    out = {}
    for tag in re.findall(r"<button[^>]*data-colorcode=[^>]*>", text):
        a = dict(re.findall(r'data-(colorcode|colorcodename|colorname|pageinfo)="([^"]*)"', tag))
        if re.fullmatch(r"#[0-9A-Fa-f]{6}", a.get("colorcode", "")) and re.search(r"S \d{4}-[A-Z]", a.get("colorcodename", "")) and a.get("colorname"):
            out.setdefault(a["colorcodename"], [a["colorcode"].upper(), html.unescape(a["colorcodename"])[:20], html.unescape(a["colorname"])[:30], a.get("pageinfo", "")[:8]])
    return list(out.values())


DARK = re.compile(r"(?i)walnut|espresso|dark|black|brown|smoked|charcoal|burgundy|хар|хүрэн")
EGGER = re.compile(r"^[UHWF]\d{3,5} (?:ST|PM|PG|STU)")          # b2b-f.mn: Egger-ийн загварын код; сонгоход барааны хуудаснаас брэндийг нь уншина


def _hits(r, color):
    return any(re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", r["name"].lower()) for w in COLORS[color][1])


def narrow(rows, req):
    """Брэнд, код, өнгөөр шүүнэ. (мөрүүд, өнгө таараагүй эсэх)"""
    if req.get("brand"):
        rows = [r for r in rows if r["brand"] == req["brand"]]
    if req.get("codes"):
        rows = [r for r in rows if any(k in r["name"].lower() for k in req["codes"])]
    colors = req.get("colors") or []
    if not colors or req.get("kind") == "paint":
        return rows, False
    hit = [r for r in rows if all(_hits(r, c) for c in colors)]
    return hit or rows, bool(rows) and not hit


def rank(rows, style, any_color=False):
    """Хэв маягт хамгийн тохирох: байгаа бараа > ханын зориулалттай > өнгө > үнэтэй, хямд нь. Ижил өгөгдөлд үргэлж ижил сонголт."""
    want = STYLE.get(style, STYLE["scandinavian"])[0]
    if rows and rows[0]["kind"] in FURN:
        return sorted(rows, key=lambda r: (r.get("sold", False), r["old"], not r["price"], r["price"] or 0, r["name"]))
    prices = sorted(r["price"] for r in rows if r["price"])
    mid = prices[len(prices) // 2] if prices else 0

    def key(r):
        tone = 0 if any_color else next((len(want) - i for i, c in enumerate(want) if _hits(r, c)), 0)
        low = f"{r['name']} {r.get('group', '')}".lower()
        wall = ("дотор" in low) + ("18л" in low.replace(" ", "")) if r["kind"] == "paint" else "ханын" in low
        gloom = style not in ("luxury_modern", "tech_gaming") and not any_color and bool(DARK.search(r["name"]))
        return (r["old"], not r["price"], r["kind"] == "paint" and r["brand"] != "Samhwa", -wall, gloom, bool(r.get("order")), -tone, abs((r["price"] or 0) - mid), r["name"])
    return sorted(rows, key=lambda r: (r.get("sold", False), key(r)))


def pick(rows, style, any_color=False):
    return next((dict(r) for r in rank(rows, style, any_color) if not r.get("sold")), None)


def _mix(rows):
    """Брэнд бүрээс ээлжлэн: эхний хэдэд нэг л брэнд дүүрэхгүй."""
    groups = {}
    for r in rows:
        groups.setdefault((r["old"], r["kind"], r["brand"]), []).append(r)
    out = []
    for old in (False, True):
        gs = [g for k, g in groups.items() if k[0] == old]
        while any(gs):
            out += [g.pop(0) for g in gs if g]
    return out


# ---------- Хэрэглэгчид харуулах, планд хадгалах ----------
def money(r):
    return f"{r['price']:,}₮" + (f"/{r['unit']}" if r.get("unit") else "") if r.get("price") else "үнэ бичээгүй"


def text(res, req):
    if not res["rows"]:
        return "Тохирох бараа олдсонгүй." + ("\n" + "\n".join(f"⚠️ {e}" for e in res["errors"]) if res["errors"] else "") + \
            "\nӨөр брэнд, өнгө хэлж болно. Каталог, үнийн санал файлаар байвал надад уншуулж болно."
    out = []
    if res["loose"]:
        out.append(f"\"{', '.join(req['colors'])}\" гэсэн нэртэй нь олдсонгүй, ойролцоог харуулъя.")
    for i, r in enumerate(res["rows"]):
        extra = ", ".join(x for x in (r["brand"] if r["brand"].lower() not in r["name"].lower() else "", r.get("group"), r.get("size")) if x)
        name = r["name"] + (f" {r['code']}" if r["kind"] in FURN and r.get("code") else "")
        out.append(f"{i + 1}. {name}" + (f" ({extra})" if extra else "") + f", {money(r)}\n   {r['url'].split('#')[0]}\n   " +
                   ("ДУУССАН. " if r.get("sold") else "Үйлдвэрээс захиалдаг. " if r.get("order") else "") + (("⚠️ хуучирсан байж магадгүй, " if r["old"] else "") + "таны оруулсан: " if r.get("hand") else "⚠️ хадгалсан мэдээлэл, " if r["old"] else "Сайтаас уншсан: ") + r["date"] + (f". ⚠️ {r['note']}" if r.get("note") else ""))
    if res.get("total", 0) > len(res["rows"]):
        out.append(f"Нийт {res['total']} олдсоноос эхнийх нь. Брэнд, өнгө, кодоор нарийсгаж болно.")
    out += [f"⚠️ {e}" for e in res["errors"]]
    out.append("Аль нь вэ? \"1-iig songo\" гэвэл зурагт оруулна." +
               (" Будгийн өнгөний кодоо мэдэж байвал цуг бичээрэй (\"1-iig songo, S 1010-R\")." if any(r["kind"] == "paint" for r in res["rows"]) else ""))
    return "\n".join(out)


KEEP = {"name": 90, "brand": 20, "code": 40, "size": 30, "group": 30, "unit": 6, "url": 300, "date": 10, "color": 50, "own": 1, "note": 50, "goal": 60}


def clean(products):
    """Планд хадгалах хэсэг: зөвхөн таньдаг төрөл, богино бичвэр."""
    out = {}
    for k, r in products.items() if isinstance(products, dict) else ():
        if k in CODE and isinstance(r, dict) and str(r.get("name") or "").strip():
            out[k] = {f: re.sub(r"[\x00-\x1f{}\\;]+", " ", str(r.get(f) or ""))[:n].strip() for f, n in KEEP.items()}
            for f in ("price", "cover"):               # cover: 1 сав будаг хүрэх м²
                out[k][f] = int(r[f]) if isinstance(r.get(f), (int, float)) else None
    return out


def _cut(s, n):
    return s if len(s) <= n else s[:n - 1].rstrip(" ,") + "…"


def label(kind, r, n=74):
    """Зургийн жагсаалтын нэр."""
    name = r["name"] if r["brand"].lower() in r["name"].lower() else f"{r['brand']} {r['name']}"
    tail = [r["color"] or "өнгөний код сонгоогүй"] if kind == "paint" else [r["size"]] if r["size"] and r["size"].split(" ")[0].lower() not in r["name"].lower() else []
    if kind in FURN:
        name += f" {r['code']}" if r["code"] and r["code"].lower() not in name.lower() else ""
        tail = [r["size"] or "хэмжээ бичигдээгүй"]
    if kind == "stone" and r["group"]:
        tail.insert(0, r["group"])
    tail = "".join(", " + t for t in tail)
    return _cut(name, n - len(tail)) + tail


def labels(plan):
    """{'ХӨ-1': 'Эмульс Samhwa ...'}: сонгосон барааны нэрээр ерөнхий нэрийг солино."""
    return {CODE[k]: label(k, r) for k, r in clean(plan.get("products")).items()}


def dims(plan, kind):
    """Сонгосон хавтангийн (өргөн, өндөр) мм, мэдэгдэхгүй бол None: дэлгээсний заадас бодит хэмжээгээр."""
    if kind in FURN:
        r = clean(plan.get("products")).get(kind)
        return furn_size(r["size"]) if r else (None, None)
    m = re.match(r"(\d{3,4})x(\d{3,4})", (clean(plan.get("products")).get(kind) or {}).get("size", ""))
    return tuple(sorted(map(int, m.groups()))) if m else None


def notes(plan, furniture=False):
    """furniture: тавилгын мөрүүд, үгүй бол өнгөлгөөнийх. Түүврийн хүснэгтийн эх сурвалжийн мөрүүд: [(сайт, огноо, барааны код; үнэ)]."""
    return [(f"{CODE[k]}: {_site(r['url'])}, {r['date']}" + (", үнийг захиалагч өгсөн" if r["own"] else "") + (f", код {r['code']}" if r["code"] else ""), money(r).replace("₮", " төг") if r["price"] else "")
            for k, r in clean(plan.get("products")).items() if (k in FURN) == furniture]


def report(plan):
    return [f"• {CODE[k]} {label(k, r, 110)}, {money(r)}{' (таны өгсөн үнэ)' if r['own'] else ''}, {_site(r['url'])} ({r['date']}){'. ' + r['goal'][:1].upper() + r['goal'][1:] if k in FURN and r['goal'] else ''}{'. ⚠️ ' + r['note'] if r['note'] else ''}\n  {r['url'].split('#')[0]}" for k, r in clean(plan.get("products")).items()]


def links_text(links):
    return "Материал хайдаг дэлгүүрүүд:\n" + "\n".join(f"• {r['url']}" + (f" ({r['note']})" if r["note"] else "") for r in links) + \
        "\nНэмэх: \"https://... sait nem\". Хасах: \"koreacc.mn sait has\". Эсвэл 🏬 товч." + \
        "\nFacebook дэлгүүрийн бараа: \"https://facebook.com/miniibaishin baraa nem: Egger H1180 хавтан 2800x2070x18 165,000₮\"."
