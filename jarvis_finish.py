"""JARVIS: онцлох ханын өнгөлгөө (хиймэл чулуу, хулсан хавтан, рейк, гантиг, мод ...) ба ханын чимэглэл (зураг, толь ...).
Хүсэлтийг таних, тохирох ханыг сонгох, дэлгээс дээр хээ, чимэглэлийг зурах.

Планд зөвхөн сонголтыг хадгална: plan["accent"] = ["artstone", "wood:meeting", ...] (материал[:өрөөний төрөл]),
plan["decor"], plan["light"], plan["deskled"] = True/False. Аль хана, хаана өлгөхийг зурах бүрт планаас тооцдог тул өрөөг өөрчилсөн ч
дэлгээс, өнгөлгөөний план, гэрэлтүүлэг, материалын хүснэгт хоорондоо таарна. Хэмжээ мм.
"""
import re

import jarvis_veneer as NV
import jarvis_walls as WD

MATS = {
    "wood": {"code": "ХӨ-4", "layer": "I-WALL-WOOD", "short": "модон хавтан",
             "name": "Модон хавтан, босоо ховилтой, галд тэсвэржүүлсэн"},
    "stone": {"code": "ХӨ-5", "layer": "I-WALL-STON", "short": "чулуун хавтан",
              "name": "Нимгэн чулуун хавтан 1200x600 мм, наамал"},
    "artstone": {"code": "ХӨ-6", "layer": "I-WALL-ARTS", "short": "хиймэл чулуу",
                 "name": "Хиймэл чулуу, товгор гадаргуутай, наамал"},
    "bamboo": {"code": "ХӨ-7", "layer": "I-WALL-BAMB", "short": "хулсан хавтан",
               "name": "Хулсан хавтан 2800x1200x8, металл залгаастай"},
    "slat": {"code": "ХӨ-8", "layer": "I-WALL-SLAT", "short": "модон рейк",
             "name": "Акустик модон рейк, эсгий дэвсгэртэй"},
    "marble": {"code": "ХӨ-9", "layer": "I-WALL-MARB", "short": "гантиг хээтэй том хавтан",
               "name": "Гантиг хээтэй том хавтан 1200x2400, матт"},
    "plaster": {"code": "ХӨ-10", "layer": "I-WALL-PLAS", "short": "чимэглэлийн шавардлага",
                "name": "Чимэглэлийн эрдэс шавардлага, элсэн өнгө"},
    "panel": {"code": "ХӨ-11", "layer": "I-WALL-PANL", "short": "тавилгын хавтан",
              "name": "Тавилгын хавтан (Egger, Hansol г.м.), загвар, код сонгоогүй"},
}
LAYERS = {
    "I-WALL-WOOD": (34, 13, "Continuous", "Ханын модон хавтан"),
    "I-WALL-STON": (9, 13, "Continuous", "Ханын чулуун хавтан"),
    "I-WALL-ARTS": (33, 13, "Continuous", "Ханын хиймэл чулуу"),
    "I-WALL-BAMB": (52, 13, "Continuous", "Ханын хулсан хавтан"),
    "I-WALL-SLAT": (32, 13, "Continuous", "Ханын модон рейк"),
    "I-WALL-MARB": (253, 13, "Continuous", "Ханын гантиг хээтэй хавтан"),
    "I-WALL-PLAS": (43, 9, "Continuous", "Ханын чимэглэлийн шавардлага"),
    "I-WALL-PANL": (30, 13, "Continuous", "Ханын тавилгын хавтан"),
    "I-DECO": (14, 25, "Continuous", "Ханын зураг, толь, чимэглэл"),
}
MATS.update({k: {"code": WD.CODE[k], "layer": WD.LAYER, "short": v["name"][0].lower() + v["name"][1:], "name": v["name"]} for k, v in WD.TYPES.items()})      # ханын загварууд
LAYERS["I-WALL-PAPR"] = (253, 9, "Continuous", "Ханын обойн хээ, рулоны заадас")
LAYERS["I-FLOR-PARQ"] = (8, 9, "Continuous", "Зигзаг шалны хээ")
LAYERS["I-FLOR-CRPT"] = (8, 9, "Continuous", "Хивсэнцэр: хавтангийн заадас, өнгө")
LAYERS[WD.LAYER] = (30, 13, "Continuous", "Ханын загвар: зөөлөн хавтан, нуман, гэрэлт г.м.")
CODES = {m["code"]: k for k, m in MATS.items()}
SKIRT = 80
GROOVE, PANEL = 100, 600            # модон хавтан: ховил, хавтангийн өргөн
STONE_W, STONE_H = 1200, 600
RELIEF = ("artstone", "slat", *(k for k, v in WD.TYPES.items() if v["light"] == "graze"))       # товгор гадаргуу: ханын дэргэдээс шүргэсэн гэрэл сүүдрийг тодруулна (jarvis_light)

# Хэв маяг бүрийн өөрөө сонгох материал. Модон суурьтайг гарах зам (коридор, хүлээн авах)-д өөрөө тавихгүй.
AUTO = {
    "scandinavian": ["artstone", "slat", "bamboo", "plaster"], "warm_minimal": ["stone", "slat", "bamboo", "plaster"],
    "japandi": ["slat", "bamboo", "plaster"], "organic_modern": ["stone", "bamboo", "slat", "plaster"],
    "luxury_modern": ["marble", "slat", "wood", "plaster"], "modern_classic": ["marble", "wood", "plaster"],
    "mongolian": ["wood", "slat", "plaster"], "japanese": ["slat", "bamboo", "plaster"], "hanok": ["wood", "stone", "plaster"],
    "trend_2026": ["stone", "wood", "slat", "plaster"],
    "soft_loft": ["artstone", "wood", "slat", "plaster"], "tech_gaming": ["stone", "slat", "plaster"],
}
STONES = ("stone", "marble", "artstone")
# (өрөөний төрөл, хэдэн өрөөнд); чулуунд эхний тохирсон нэг нь
STONE_ROOMS = ("reception", "dining", "living", "game", "open", "corridor", "meeting", "manager", "relax", "other")
PANEL_ROOMS = {"slat": (("meeting", 2), ("bedroom", 2), ("open", 1), ("dining", 1)), "bamboo": (("manager", 2), ("living", 1), ("dining", 1), ("treat", 2)),
               "panel": (("meeting", 1), ("manager", 1), ("living", 1), ("bedroom", 1), ("dining", 1)),
               "wood": (("manager", 2), ("meeting", 2), ("bedroom", 2), ("living", 1))}
PLASTER_ROOMS = ("reception", "corridor", "dining", "living", "manager", "meeting", "treat", "relax", "change")

# ---------- Хүсэлтийг таних ----------
WOOD = ["мод!", "модон", "модоор", "модтой", "mod!", "modon", "modoor", "modtoi", "wood"]
STONE = ["чулуу", "chuluu", "chuluun", "stone"]
ARTSTONE = ["хиймэл чулуу", "hiimel chuluu", "hiimel chuluun", "khiimel chuluu", "зохиомол чулуу", "zohiomol chuluu", "artificial stone",
            "culture stone"]
BAMBOO = ["хулс", "huls", "khuls", "bamboo", "бамбук", "bambuk"]
SLAT = ["рейк", "reik", "slat", "рейх", "reih"]
MARBLE = ["гантиг", "gantig", "marble", "мрамор", "mramor"]
PLASTER = ["чимэглэлийн шавардлага", "chimegleliin shavardlaga", "декоратив", "dekorativ", "микроцемент", "mikrotsement", "travertin"]
PANEL_MAT = ["egger", "эггер", "hansol", "хансол", "cleaf", "тавилгын хавтан", "tavilgiin havtan", "tavilgyn havtan"]
MAT_WORDS = {"panel": PANEL_MAT, "wood": WOOD, "stone": STONE, "artstone": ARTSTONE, "bamboo": BAMBOO, "slat": SLAT, "marble": MARBLE, "plaster": PLASTER}
ALL_MATS = [w for words in MAT_WORDS.values() for w in words]
DECOR = ["декор", "dekor", "decor", "чимэглэл!", "чимэглэлтэй", "чимэглэлийг", "chimeglel!", "chimegleltei", "chimegleliig", "картин", "kartin", "панно", "panno", "толь!", "toli!", "толийг",
         "toliig", "зураг өлг", "zurag ulg", "zurag olg", "зураг чимэг", "zurag chimeg", "хөвдөн", "huvdun"]
LIGHT = ["гэрэлтүүл", "gereltuul", "gereltvvl", "гэрэл!", "gerel!", "гэрлийг", "gerliig", "гэрлийн", "gerliin", "гэрэлтэй", "gereltei", "далд гэрэл", "dald gerel", "lighting",
         "подсветк", "podsvetk"]
LED_LINE = ["унжлаг", "unjlag", "унжсан", "unjsan", "унждаг", "unjdag", "унжуул", "unjuul", "шугаман", "shugaman", "linear", "pendant"]      # ширээний дээгүүр урт LED
SCREEN = ["дэлгэц", "delgets", "brightness", "монитор", "monitor", "нарны", "narnii"]        # компьютерын дэлгэц, нарны гэрэл биш
PLAIN = ["энгийн", "engiin", "хуучин", "huuchin", "basic"]
LUX_WORDS = ["тансаг", "tansag", "luxury", "luxurious", "lux!", "люкс", "атмосфер", "atmosfer", "уур амьсгал", "uur amisgal"]
WALL = ["хана", "ханы", "hana", "hani", "дэлгээс", "delgees", "wall"]
PANEL_WORDS = ["хавтан", "havtan", "khavtan", "панел", "panel", "өнгөлгөө", "ungulguu", "ongolgoo", "өнгөлгө", "ongolgo"]
NICE = ["гоё", "goyo", "goyu", "орчин үе", "orchin ue", "модерн", "modern", "загварлаг", "zagvarlag", "дизайн", "design", "dizain", "тансаг", "tansag", "luxury", "люкс", "баян", "bayan"]
VERBS = ["болго", "bolgo", "оруул", "oruul", "оролц", "orolts", "oroltsuul", "нэм", "nem", "хий", "hii", "тавь", "tavi", "наа", "naa",
         "ашигла", "ashigla", "хэрэглэ", "heregle", "зас", "zas", "өөрчил", "uurchil", "oorchil", "соль", "soli", "өнгөл", "ongol"]
REMOVE = ["хас", "has!", "hasaj", "hasah", "hasaad", "устга", "ustga", "арилга", "arilga", "авч хая", "avch haya", "болиул", "boliul"]
OTHER = ["шал!", "шалы", "шала", "shal!", "shali", "shala", "тааз", "taaz", "хаалг", "haalg", "ширээ", "shiree", "сандал", "sandal",
         "паркет", "parket"]        # ханаас өөр зүйлийн материал
ASK = [" вэ", " ve", " юу", " yu", " бэ", " be"]
ROOMS = {"meeting": ["хурлын", "hurliin", "hurlin", "meeting"], "manager": ["захирл", "zahirl", "дарга", "darga", "manager"],
         "reception": ["ресепш", "resepsh", "reception", "хүлээн авах", "huleen avah", "үүдний", "uudnii"],
         "open": ["ажлын", "ajliin", "нээлттэй", "neelttei", "open space"], "corridor": ["коридор", "koridor", "corridor"],
         "kitchen": ["гал тогоо", "gal togoo", "кофе", "kofe"], "storage": ["агуулах", "aguulah"],
         "dining": ["заал", "zaal"], "living": ["зочны өрөө", "zochnii", "zochny", "living"], "bedroom": ["унтлаг", "untlag", "хүүхд", "huuhd", "bedroom"],
         "game": ["тоглоом", "togloom", "гейм", "game", "gaming"]}
ROOM_MN = {"meeting": "хурлын өрөө", "manager": "захирлын өрөө", "reception": "хүлээн авах", "open": "ажлын талбай", "treat": "массажны өрөө", "relax": "тайвшрах өрөө",
           "corridor": "коридор", "kitchen": "гал тогоо", "storage": "агуулах",
           "dining": "зочны заал", "living": "зочны өрөө", "bedroom": "унтлагын өрөө", "game": "тоглоомын заал"}


def parse(c, has):
    """Хүсэлтийг задлана; ханын өнгөлгөө, чимэглэл, гэрэлтүүлгийн хүсэлт биш бол None.
    {'add': ['wood', 'stone:meeting'], 'remove': [...], 'auto': материалыг өөрөө сонгох, 'decor': True/False/None, 'light': True/False/None}
    has(үгс): main-ийн _has. c: жижиг үсгээр."""
    if re.search(r"\d+\s*[*xх]\s*\d+", c) or any(re.search(re.escape(a) + r"[\s?.!]*$", c) for a in ASK):
        return None
    wall = has(WALL) or has(PANEL_WORDS)
    out = {"add": [], "remove": [], "auto": False, "decor": None, "light": None, "deskled": None}
    drop = has(REMOVE) and not has(["оруул", "oruul", "оролц", "orolts", "нэм", "nem"])
    act = has(VERBS)
    light, decor = has(LIGHT) and not has(SCREEN), has(DECOR) or (has(["зураг", "zurag"]) and has(["хананд", "hanand", "ханан", "hanan"]) and has(["нэм", "nem", "өлг", "ulg", "olg", "тавь", "tavi"]))
    hang = has(LED_LINE) and (light or has(["гэрл", "gerl", "гэрэл", "gerel", "led", "лед"])) and not has(SCREEN)
    if hang and (drop or act):
        out["deskled"] = not drop
        out["light"] = None if drop else True
    elif light and (drop or act or has(LUX_WORDS)):
        out["light"] = not (drop or has(PLAIN))
    if decor and (drop or act):
        out["decor"] = not drop
    mats = [m for m, words in MAT_WORDS.items() if has(words)]
    if "artstone" in mats and "stone" in mats and not re.search(r"(чулуу|chuluu).*(чулуу|chuluu)", c):
        mats.remove("stone")                # "хиймэл чулуу" гэдгийн "чулуу"
    if "panel" in mats and "wood" in mats:  # "egger modon havtan" гэдгийн "modon" нь хээ
        mats.remove("wood")
    if has(OTHER) and not has(WALL):        # шал, тааз, хаалганы материал
        mats = []
        wall = False
    if mats and drop:
        out["remove"] = mats
    elif act and mats and (wall or has(NICE) or decor or any(m in ("artstone", "bamboo", "slat", "panel") for m in mats)):
        rooms = [k for k, words in ROOMS.items() if has(words)]
        out["add"] = [f"{m}:{r}" for m in mats for r in rooms] if rooms else mats
    elif act and not mats and wall and not drop and (has(NICE) or has(PANEL_WORDS) or has(["материал", "material"])):
        out["auto"] = True
        if out["decor"] is None and has(NICE):
            out["decor"] = True
    shoot = has(["рендер", "render", "rendr", "рэндэр"]) and not has(["болго", "bolgo", "оруул", "oruul", "нэм", "nem", "соль", "soli", "өөрчил", "oorchil", "uurchil", "зас", "zas"])
    if act and not drop and not shoot and has(LUX_WORDS) and not has(OTHER) and not mats and not light and not wall:       # "tansag bolgo": гурвууланг нь
        out.update(auto=True, decor=True, light=True)
    out["lux"] = has(LUX_WORDS)
    return out if out["add"] or out["remove"] or out["auto"] or out["decor"] is not None or out["light"] is not None or out["deskled"] is not None else None


def clean(value):
    """Хадгалсан утгаас зөвхөн таньдаг хэсгийг үлдээнэ."""
    out = []
    for v in value if isinstance(value, (list, tuple)) else []:
        m, _, r = str(v).partition(":")
        if m in MATS and m not in WD.TYPES and (not r or r in ROOMS) and v not in out:
            out.append(str(v))
    return out


def merge(old, req):
    """Өмнөх сонголт дээр шинэ хүсэлтийг тусгана."""
    old = [v for v in clean(old) if v.split(":")[0] not in req["remove"]]
    return clean(req["add"] + old)           # сүүлд нэрлэсэн нь түрүүнд хана сонгоно


def apply(plan, req, style="scandinavian"):
    """Хүсэлтийг тусгасан шинэ план (хуучныг өөрчлөхгүй)."""
    new = dict(plan)
    acc = merge(plan.get("accent"), req)
    if req["auto"]:
        import random
        new["wallart"] = {"v": random.randrange(1000), "rooms": {}, "new": 2, "calm": 1}              # "haniig goyo bolgo": ханын загварууд ч шинэчлэгдэнэ
        auto = AUTO.get(style, AUTO["scandinavian"])
        acc = clean(auto + acc if req.get("lux") else acc + auto)
    if acc or plan.get("accent") is not None:
        new["accent"] = acc
    if WD.clean(new.get("wallart")) and (req["add"] or req["remove"]):         # нэрлэсэн нь түрүүлж хана сонгоно; хасуулсан материалтай загвар гарахгүй
        art = WD.clean(new["wallart"])
        named, gone = [v.split(":")[0] for v in req["add"]], list(req["remove"])
        art["first"] = [m for m in dict.fromkeys(named + art.get("first", [])) if m not in gone]
        art["no"] = [m for m in dict.fromkeys(art.get("no", []) + gone) if m not in named]
        new["wallart"] = WD.clean(art)
    for k in ("decor", "light"):
        if req[k] is not None:
            new[k] = req[k]
    if req["light"] and ("lamps" not in plan or req.get("lux")):            # "gereltuulgiig luxury bolgo": унжсан гэрлийг ч тэр хэв маягаар
        import jarvis_lamps
        new["lamps"] = jarvis_lamps.choose(style, plan)
    led = req.get("deskled")
    if plan.get("purpose") == "office":
        if led is not None or req["light"] and "deskled" not in plan:
            new["deskled"] = led is not False
    elif led is False:                       # оффисоос өөр зурагт урт шугаман гэрэл байхгүй: давхаргат гэрлийг хасна
        new["light"] = False
    if "board" in (new.get("products") or {}) and not any(v.split(":")[0] == "panel" for v in acc):
        new["products"] = {k: v for k, v in new["products"].items() if k != "board"}      # хавтангаа хасуулсан
    return new


def defaults(plan, style="scandinavian", req=None):
    """Шинэ зурагт өгөх сонголт: хэрэглэгч материал нэрлэсэн бол тэр нь, үгүй бол хэв маягт тохирсон нь."""
    req = req or {"add": [], "remove": [], "decor": None, "light": None}
    if "accent" not in plan:
        plan["accent"] = clean(req["add"] + ["plaster"]) if req["add"] else [m for m in AUTO.get(style, AUTO["scandinavian"]) if m not in req["remove"]]
    for k in ("decor", "light"):
        if k not in plan:
            plan[k] = req[k] is not False
    if plan.get("purpose") == "office" and "deskled" not in plan:       # ажлын, хурлын ширээ дагуу унжсан шугаман LED
        plan["deskled"] = req.get("deskled") is not False
    if plan["light"] and "lamps" not in plan:                           # унжсан гэрлийн төрөл хэв маягаар (jarvis_lamps)
        import jarvis_lamps
        plan["lamps"] = jarvis_lamps.choose(style, plan)
    return plan


# ---------- Хана сонгох ----------
HOME = ("house", "apartment", "dormitory")


def zone(plan, kind, name):
    """Өрөөний төрөл, айлын өрөөг ялгасан нь: living, bedroom, game; бусад нь jarvis_interior._kind-ийнх."""
    import jarvis_plan
    n = jarvis_plan._f(name)
    has = lambda *ws: any(jarvis_plan._f(w) in n for w in ws)
    if has("шат"):
        return "stairs"
    if kind in ("other", "open", "dining"):
        if has("унтлаг", "хүүхд", "мастер"):
            return "bedroom"
        if has("тоглоом", "гейм", "game"):
            return "game"
        if kind == "other" and has("зочн", "амрал", "гэр бүл"):
            return "living"
        if kind == "open" and plan.get("purpose") in HOME:
            return "manager"            # айлын ажлын өрөө
    if kind == "reception" and plan.get("purpose") in HOME:
        return "reception"
    return kind


def _free(t):
    """Ханын нүүрний хэдэн хувь нь ил харагдах вэ (хаалга, цонх, өндөр тавилгыг хассан)."""
    import jarvis_elev as EL
    import jarvis_plan
    w = t["wall"]
    busy = [(a, b) for _, a, b in w["open"]] + [(a, b) for n, a, b, _ in w["items"] if n in EL.TALL or n in ("_counter", "_kitchen")]
    return sum(b - a for a, b in jarvis_plan._subtract(0, w["L"], busy)) / max(1.0, w["L"])


def wall_key(plan, t):
    """Ханын тогтвортой нэр: "давхар|өрөө|хэд дэх нь|тал". Өрөө нэмж, дугаар шилжсэн ч тэр ханаа заана."""
    rooms = plan["levels"][t["level"]]["rooms"]
    name = rooms[t["idx"]]["name"]
    return f"{t['level']}|{name}|{sum(q['name'] == name for q in rooms[:t['idx']])}|{t['side']}"


def choose(plan, walls):
    """Дэлгээсний жагсаалтаас онцлох ханыг сонгож t["mat"], t["tag"]-ийг тавина. Нойтон өрөө, шилэн хаалт, ихэнх нь
    хаалга, цонх, шүүгээгээр халхлагдсан ханыг авахгүй. Гарах зам (коридор, үүд)-д модыг өөрөө сонгохгүй."""
    want = clean(plan.get("accent"))
    bare = set(plan.get("bare") or ())      # хэрэглэгч шавардлагын оронд будаг хүссэн хана
    for t in walls:
        t["zone"] = zone(plan, t["kind"], t["room"])
    own = WD.clean(plan.get("wallart"))
    if not want and not own:
        return []
    picked = []
    full = {(t["level"], t["idx"]) for t in walls if t["wall"].get("paper_own") and any(n == "_bed" for n, *_ in t["wall"]["items"])}      # орны ард нь обой сонгосон өрөө: өөр хананд онцлох материал нэмэхгүй

    def plaster(group):
        """Шавардлага: өрөөний үлдсэн хуурай хана бүгд (цагаан будгийн оронд)."""
        for t in group:
            if not (t["wet"] or t["wall"]["glass"] or t.get("mat") or t["wall"].get("paper") or bare and wall_key(plan, t) in bare):
                t["mat"], t["tag"] = "plaster", MATS["plaster"]["code"]
                picked.append(t)

    def pick(mat, group, limit, named=False):
        rooms = {}
        done = set() if named else full | {(t["level"], t["idx"]) for t in picked}      # нэг өрөөнд нэг онцлох хана
        for t in group:
            if (t["level"], t["idx"]) in done:
                continue
            if t["wet"] or t["wall"]["glass"] or t.get("mat") or t["wall"].get("paper_own") or t["wall"]["L"] < 1400:
                continue
            f = _free(t)
            if f < 0.55:
                continue
            behind = any(n in ("_boss_set", "_front_desk", "_bed", "_tv", "_backbar", "_deskback") for n, *_ in t["wall"]["items"])
            window = any(o[0] == "window" for o in t["wall"]["open"])
            key = (behind, not window, round(f, 1), t["wall"]["L"])
            if t["idx"] not in rooms or key > rooms[t["idx"]][0]:
                rooms[t["idx"]] = (key, t)
        best = sorted((v for v in rooms.values()), key=lambda v: v[0], reverse=True)[:limit]
        for _, t in best:
            t["mat"], t["tag"] = mat, MATS[mat]["code"]
            picked.append(t)
        return len(best)

    for li in sorted({t["level"] for t in walls}):
        lv = [t for t in walls if t["level"] == li]
        of = lambda k: [t for t in lv if t["zone"] == k]
        for v in [v for v in want if ":" in v]:          # хэрэглэгч өрөөг нь нэрлэсэн
            m, r = v.split(":")
            if m == "plaster":
                plaster(of(r))
            else:
                pick(m, of(r), 99, named=True)
        plain = [v for v in want if ":" not in v]
        first = [m for m in plain if own and m in own.get("first", ()) and m != "plaster"]
        for m in first:                                   # хэрэглэгч нэрлэсэн материал загвараас түрүүнд хана сонгоно
            if m in STONES:
                next((1 for k in STONE_ROOMS if pick(m, of(k), 1)), 0)
            else:
                next((1 for k in [k for k, _ in PANEL_ROOMS[m]] + ["other"] if pick(m, of(k), 1)), 0)
        if own:
            import jarvis_elev
            picked += WD.choose(plan, lv, jarvis_elev.ceiling_z(plan), full | {(li, t["idx"]) for t in picked if t["level"] == li})
        plain = [m for m in plain if m not in first]
        for m in [m for m in plain if m != "plaster"]:            # жагсаалтын дараалал = давуу эрх
            if m in STONES:                               # чулуу: хамгийн түрүүнд харагдах нэг хана
                next((1 for k in STONE_ROOMS if pick(m, of(k), 1)), 0)
                if len(plain) == 1:
                    pick(m, of("meeting"), 1)
            else:                                         # хавтан: дулаан, дуу шингээнэ
                n = sum(pick(m, of(k), lim) for k, lim in PANEL_ROOMS[m])
                if not n or len(plain) == 1:
                    pick(m, of("open") or of("game") or of("dining") or of("other"), 1)
        if "plaster" in plain:
            for k in PLASTER_ROOMS:
                plaster(of(k))
    return sorted(picked, key=lambda t: t["n"])


def names(walls=(), plan=None):
    """Материалын хүснэгтийн нэр: {код: нэр}, аль дэлгээс дээр байгаатай нь."""
    out, own = {}, NV.labels(plan)
    for k, m in MATS.items():
        n = [f"{t['n']:02d}" for t in walls if t.get("mat") == k]
        out[m["code"]] = own.get(m["code"], m["name"]) + (" (дэлгээс " + ", ".join(n[:6]) + ("..." if len(n) > 6 else "") + ")" if n and not (k == "bamboo" and len(n) > 1) else "")
    return out


def report(picked, ceil, quantities, side_mn):
    """Хэрэглэгчид хэлэх мөрүүд: аль өрөөний аль хана, ямар материал, хэдэн м². Шавардлагыг өрөөгөөр нь нэгтгэнэ."""
    out, rest = [], {}
    for t in picked:
        m2 = quantities(t["wall"], t["wet"], ceil, t["mat"]).get(t["tag"], 0)
        if t["mat"] in WD.TYPES:
            out.append("• " + WD.report([t])[0])
            continue
        if t["mat"] == "plaster":
            rest[t["room"]] = rest.get(t["room"], 0) + m2
        else:
            out.append(f"• Дэлгээс {t['n']:02d}: {t['room']}, {side_mn[t['side']]} хана, {MATS[t['mat']]['short']} ({t['tag']}), {m2:.1f} м²")
    if rest:
        out.append(f"• {MATS['plaster']['short'].capitalize()} ({MATS['plaster']['code']}): " +
                   ", ".join(f"{r} {a:.1f} м²" for r, a in rest.items()))
    return out


# ---------- Ханын чимэглэл ----------
EYE = 1450                          # зургийн төв: шалнаас 57 инч (галерейн түгээмэл жишиг)
GAP = 75                            # олон хэсэгт зургийн хоорондын зай (2-3 инч)
DECO = {   # код: (нэр, хэмжээ, өргөн, өндөр)
    "ЗР-1": ("Ханын зураг, хүрээтэй", "600x900", 600, 900),
    "ЗР-2": ("Ханын зураг, хүрээтэй", "1200x800", 1200, 800),
    "ЗР-3": ("Гурвалсан зураг, хүрээтэй", "3 ш 600x900", 1800 + 2 * GAP, 900),
    "ТЛ-1": ("Дугуй толь, нимгэн хүрээтэй", "Ø800", 800, 800),
    "НХ-1": ("Ногоон хөвдөн панно (тогтворжуулсан)", "1800x600", 1800, 600),
    "ХЦ-1": ("Ханын цаг", "Ø400", 400, 400),
}
HANG = {   # өрөөний төрөл: [хана тус бүрт өлгөх зүйл, том нь багтахгүй бол дараагийнх]
    "reception": [("ЗР-3", "ЗР-2", "ЗР-1"), ("ТЛ-1",)], "corridor": [("ЗР-1",)], "open": [("НХ-1", "ЗР-2", "ЗР-1"), ("ХЦ-1",)],
    "manager": [("ЗР-2", "ЗР-1")], "meeting": [("ЗР-2", "ЗР-1")], "dining": [("ЗР-3", "ЗР-2", "ЗР-1"), ("ТЛ-1", "ЗР-1")],
    "living": [("ЗР-3", "ЗР-2", "ЗР-1"), ("ТЛ-1",)], "bedroom": [("ЗР-2", "ЗР-1")], "game": [("ЗР-3", "ЗР-2")], "other": [("ЗР-1",)], "treat": [("ЗР-1",)], "relax": [("ЗР-2", "ЗР-1")],
}
LOW = {"_sofa_set", "_couch", "_bed", "_banquette", "_boss_set", "_front_desk", "_desk"}       # дээгүүр нь зураг өлгөж болох тавилга


def _heights(w, ceil):
    """Ханын дагуух тавилга: [(нэр, u0, u1, дээд өндөр)] дэлгээс дээр зурагддаг хэмжээгээр нь."""
    import jarvis_acadpro as PR
    import jarvis_elev as EL
    out = []
    for name, a, b, face in w["items"]:
        B = PR.Builder(50)
        EL._item(B, name, a, b, face, w, ceil)
        if B.ops:
            q = PR._bbox(B.ops)
            out.append((name, min(a, q[0]), max(b, q[2]), q[3]))
        else:
            out.append((name, a, b, 1100))
    return out


def _spans(t, ceil):
    """Зураг өлгөж болох хэсгүүд: [(u0, u1, доод өндөр, дээр нь төвлөрүүлэх тавилга)]."""
    import jarvis_plan
    w = t["wall"]
    items = _heights(w, ceil)
    bad = [(a - 150, b + 150) for _, a, b in w["open"]] + [(a - 120, b + 120) for _, a, b, z in items if z > 1150] + \
          [(u - 150, u + 150) for u, z, _ in t["dev"] if z > 950]
    out = []
    for a, b in jarvis_plan._subtract(0, w["L"], bad):
        low = [(n, p, q, z) for n, p, q, z in items if z <= 1150 and p < b and q > a]
        mid = next(((p + q) / 2 for n, p, q, z in low if n in LOW and p >= a and q <= b), None)
        out.append((a, b, max([z for *_, z in low] + [0]), mid))
    return out


def hang(plan, walls, ceil):
    """Чимэглэлийн байрлал: t["art"] = [(код, u0, z0, u1, z1)]. Чулуу, рейк зэрэг өөрөө чимэг болсон хананд өлгөхгүй."""
    if not (plan.get("decor") or plan.get("light")):
        return
    import jarvis_sconce as SC
    import jarvis_wallpaper as PP
    rooms, lit, own_type = {}, [], SC.clean(plan.get("sconces")) is not None
    for t in walls:
        t["art"] = []
        if not t["wet"] and not t["wall"]["glass"] and t.get("mat") in (None, "plaster") and \
                not any(n == "_screen" for n, *_ in t["wall"]["items"]):
            rooms.setdefault((t["level"], t["idx"]), []).append(t)
    for group in rooms.values():
        z = group[0]["zone"]
        if z == "kitchen" and any(n in ("_sofa_set", "_couch") for t in group for n, *_ in t["wall"]["items"]):      # гал тогоотой нийлсэн зочны өрөө
            z = "living"
        free = sorted(((mid is not None, b - a, t, a, b, base, mid) for t in group for a, b, base, mid in _spans(t, ceil)),
                      key=lambda v: (v[0], v[1]), reverse=True)
        for wish in (HANG.get(z, []) if plan.get("decor") else []):
            done = False
            for code in wish:
                _, _, W, H = DECO[code]
                for v in free:
                    _, size, t, a, b, base, mid = v
                    z0 = max(EYE - H / 2, base + 200)
                    if t["art"] or code.startswith("ЗР") and PP.mural(t["wall"].get("paper")) or size < W + 300 or z0 + H > ceil - 250:
                        continue
                    n = max(1, min(3, int(size // 1300))) if z == "corridor" else 1
                    for k in range(n):
                        c = a + size * (k + 0.5) / n if n > 1 or mid is None else min(max(mid, a + W / 2 + 100), b - W / 2 - 100)
                        t["art"].append((code, c - W / 2, z0, c + W / 2, z0 + H))
                    done = True
                    break
                if done:
                    break
        if plan.get("light") and z in (SC.ZONES if own_type else ("dining", "living", "bedroom")):      # ханын бра хосоор: зураг, орны хоёр талд, эсвэл сул хананд
            for _, size, t, a, b, base, mid in free:
                own = [q for q in t["art"] if q[1] >= a and q[3] <= b]
                if t["art"] and not own:
                    continue
                if own:
                    us = (own[0][1] - 300, own[0][3] + 300)
                elif own_type and z == "dining" and plan.get("purpose") not in HOME and size >= 4800:      # заалын урт хананд эгнээгээр
                    n = min(6, int(size // 2200))
                    us = tuple(a + size * (k + 0.5) / n for k in range(n))
                elif size >= 1800:
                    us = (a + size * 0.25, a + size * 0.75)
                else:
                    continue
                if us[0] >= a + 80 and us[-1] <= b - 80 and base < 1500:
                    t["art"] += [("ХБ", u - 50, 1600, u + 50, 1850) for u in us]
                    lit.append((t, base))
                    break
    for (t, low), key in zip(lit, SC.choose(plan, ["living" if t["zone"] == "kitchen" else t["zone"] for t, _ in lit])):      # төрлийг нь хэв маяг, өрөөгөөр (jarvis_sconce)
        if key:
            v, z0 = SC.TYPES[key], SC.base(key, ceil, low)
            t["art"] = [(SC.CODE[key], (a + b - v["w"]) / 2, z0, (a + b + v["w"]) / 2, z0 + v["h"]) if code == SC.OLD else (code, a, c, b, d) for code, a, c, b, d in t["art"]]


def art_rows(walls, parts=False, plan=None):
    """Түүвэрт: [(нэр, хэмжээ, тоо)]. parts: ханын загварын материалыг задалж нэмнэ."""
    n, made = {}, []
    if plan and any(t.get("mat") == "bamboo" for t in walls):
        import jarvis_elev as EL
        made = NV.bill(plan, walls, EL.ceiling_z(plan))
    for t in walls:
        for code, *_ in t.get("art", []):
            if code in DECO:
                n[code] = n.get(code, 0) + 1
    for t in walls if parts else ():
        if t.get("mat") in WD.TYPES:
            made += [(f"{t['tag']} {name}, дэлгээс {t['n']:02d}", unit, f"{q:g}") for name, q, unit in WD.bill(t["wall"]["design"])]
    return [(f"{code} {DECO[code][0]}", DECO[code][1], n[code]) for code in DECO if code in n] + made


def art_report(walls):
    return [f"• {name}, {size}: {n} ш" for name, size, n in art_rows(walls)]


def draw_art(S, art):
    """Чимэглэлийг дэлгээс дээр зурна (S: зүүн доод цэгээс)."""
    D = "I-DECO"
    rc = lambda x0, z0, x1, z1, lay=D: S.pl(lay, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
    for code, a, z0, b, z1 in art:
        if code in DECO:
            S.text("A-ANNO-TEXT", code, ((a + b) / 2, z0 - S.B.h(1.7)), 1.8)
        c, m = (a + b) / 2, (z0 + z1) / 2
        if code in ("ТЛ-1", "ХЦ-1"):
            S.circle(D, (c, m), (b - a) / 2)
            S.circle(D, (c, m), (b - a) / 2 - 25)
            if code == "ХЦ-1":
                S.line(D, (c, m), (c, m + 120))
                S.line(D, (c, m), (c + 80, m))
            else:
                S.line(D, (c - 180, m + 40), (c + 40, m + 260))
                S.line(D, (c - 60, m + 40), (c + 80, m + 180))
        elif code == "ХБ":
            rc(a, z0, b, z1, "I-LITE-ACNT")
        elif code.startswith("ХБ-"):
            import jarvis_sconce as SC
            SC.draw(S, "I-LITE-ACNT", SC.KEY[code], c, z0)
            S.text("A-ANNO-TEXT", code, (c, z0 - S.B.h(1.7)), 1.8)
        elif code == "НХ-1":
            rc(a, z0, b, z1)
            for i in range(9):
                for j in range(3):
                    S.circle(D, (a + (b - a) * (i + 0.5 + 0.25 * (j % 2)) / 9.3, z0 + (z1 - z0) * (j + 0.5) / 3), 45 + 15 * ((i * 7 + j * 5) % 3))
        else:
            n = 3 if code == "ЗР-3" else 1
            w = (b - a - (n - 1) * GAP) / n
            hz = [(0, .32), (.22, .5), (.45, .36), (.7, .62), (1, .44)]       # нэг уулын шугам бүх хэсгээр үргэлжилнэ
            sun = a + (b - a) * 0.8
            for k in range(n):
                x0 = a + k * (w + GAP)
                x1 = x0 + w
                rc(x0, z0, x1, z1)
                rc(x0 + 35, z0 + 35, x1 - 35, z1 - 35)
                p, q = x0 + 35, x1 - 35
                for dz, sc_ in ((0, 1.0), (-0.12, 0.7)):
                    def y(u):
                        f = (u - a) / (b - a)
                        i = next(i for i in range(len(hz) - 1) if f <= hz[i + 1][0] or i == len(hz) - 2)
                        (f0, v0), (f1, v1) = hz[i], hz[i + 1]
                        return z0 + (z1 - z0) * ((v0 + (v1 - v0) * (f - f0) / (f1 - f0)) * sc_ + dz + 0.1)
                    us = [p] + [a + (b - a) * f for f, _ in hz if p < a + (b - a) * f < q] + [q]
                    S.pl(D, [(u, y(u)) for u in us], False)
                if p + 70 < sun < q - 70:
                    S.circle(D, (sun, z0 + (z1 - z0) * 0.82), 60)


# ---------- Зураг ----------
def _cut(line_a, line_b, fixed, boxes, vertical):
    """Шугамыг хөндлөн саадуудаар тасална: [(a, b)]."""
    import jarvis_plan
    busy = []
    for x0, z0, x1, z1 in boxes:
        lo, hi, a, b = (x0, x1, z0, z1) if vertical else (z0, z1, x0, x1)
        if lo < fixed < hi:
            busy.append((a, b))
    return [(a, b) for a, b in jarvis_plan._subtract(line_a, line_b, busy) if b - a > 1]


def pattern(S, mat, L, ceil, boxes, sc, dims=None, design=None, plan=None):
    """Дэлгээс дээр хавтангийн бодит заадлыг зурна. boxes: хаалга, цонх, тавилга, бичгийн эзлэх хэсэг."""
    lay = MATS[mat]["layer"]

    def v(x, z0, z1):
        for a, b in _cut(z0, z1, x, boxes, True):
            S.line(lay, (x, a), (x, b))

    def h(z, x0, x1):
        for a, b in _cut(x0, x1, z, boxes, False):
            S.line(lay, (a, z), (b, z))
    def free(pts):
        """Дурын шугамыг саадгүй хэсгээр нь зурна."""
        run = []
        for p in pts + [None]:
            if p and 0 < p[0] < L and SKIRT < p[1] < ceil and not any(x0 < p[0] < x1 and z0 < p[1] < z1 for x0, z0, x1, z1 in boxes):
                run.append(p)
                continue
            if len(run) > 1:
                S.pl(lay, run, False)
            run = []
    if design:
        return WD.draw(S, design, boxes, sc)
    rnd = lambda i, j: ((i * 73 + j * 151 + i * j * 37) % 97) / 97       # тогтмол "санамсаргүй": дахин зурахад ижил
    if mat == "wood":
        step = GROOVE if sc <= 50 else PANEL              # жижиг масштабт зөвхөн хавтангийн заадас
        off = (L % PANEL) / 2                              # тэгш хэмтэй хуваалт
        x = off % step
        while x < L - 1:
            if x > 1:
                v(x, SKIRT, ceil)
            x += step
        return
    if mat == "panel" or (mat == "stone" and dims and dims[1] >= 1500):      # том хавтан: босоо заадас, хавтангийн өндрөөс дээш хэвтээ заадас
        pw, ph = dims or (1035, 2800)
        x = (L % pw) / 2 or pw
        while x < L - 1:
            if x > 60:
                v(x, SKIRT, ceil)
            x += pw
        for z in range(SKIRT + ph, int(ceil), ph):
            h(z, 0, L)
        return
    if mat == "slat":                                      # рейк: хосолсон босоо шугам
        step, x = (160 if sc <= 50 else 400), 0
        while x < L - 1:
            for q in (x + 20, x + 60):
                if q < L - 1:
                    v(q, SKIRT, ceil)
            x += step
        return
    if mat == "bamboo":                                    # ханын уртаар тэнцүү хуваасан хавтан, хооронд нь металл залгаас (хоёр зураас)
        for x0, z0, x1, z1 in NV.layout(L, ceil, NV.trim(plan or {})[1], NV.lay(plan or {}))["strips"]:
            if x1 - x0 < z1 - z0:
                v(x0, z0, z1)
                v(x1, z0, z1)
            else:
                h(z0, x0, x1)
                h(z1, x0, x1)
        return
    if mat == "artstone":                                  # товгор чулуу: янз бүрийн өндөр, урттай өрлөг
        f = 1 if sc <= 50 else 2
        z, k = SKIRT, 0
        while z < ceil - 1:
            top = min(z + f * (150, 220, 180, 250)[k % 4], ceil)
            if z > SKIRT:
                h(z, 0, L)
            x, i = f * (250 + 400 * rnd(k, 3)), 0
            while x < L - 1:
                v(x, z, top)
                x += f * (380 + 420 * rnd(k, i))
                i += 1
            z, k = top, k + 1
        return
    if mat == "marble":                                    # том хавтан, тасралтгүй судал
        off = (L % 1200) / 2
        x = off if off > 1 else 1200
        while x < L - 1:
            v(x, SKIRT, ceil)
            x += 1200
        if ceil - SKIRT > 2400:
            h(SKIRT + 2400, 0, L)
        for k in range(int(L // 900) + 2):
            x0 = -600 + 900 * k
            free([(x0 + 1100 * i / 30 + 60 * ((i * 5 + k * 3) % 7) / 7, SKIRT + (ceil - SKIRT) * i / 30) for i in range(31)])
        return
    if mat == "plaster":                                   # цөөн, намуухан зурвас
        for k in range(int(L // 900) + 1):
            for j in range(3):
                x0, z0 = 900 * k + 700 * rnd(k, j), SKIRT + (ceil - SKIRT) * (j + 0.2 + 0.6 * rnd(j, k)) / 3
                free([(x0 + 30 * i, z0 + 6 * i) for i in range(8)])
        return
    z, k = SKIRT, 0
    while z < ceil - 1:
        top = min(z + STONE_H, ceil)
        if z > SKIRT:
            h(z, 0, L)
        x = STONE_W / 2 if k % 2 else STONE_W              # хагас шилжилттэй өрлөг
        while x < L - 1:
            v(x, z, top)
            x += STONE_W
        z, k = top, k + 1
