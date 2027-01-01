"""JARVIS: архитекторын мэдлэг ба планы мэргэжлийн үнэлгээ.

Анхаар: JARVIS лицензтэй архитектор биш. Энд байгаа тоо бол олон улсын дадлагад түгээмэл зөвлөмж; Монголын
норм (БНбД, MNS)-ын заалтыг JARVIS бүрэн эхээр нь уншаагүй тул заалтын дугаар, яг тоог legalinfo.mn-ээс заавал
шалгана. Барилгын зураг төслийг мэргэжлийн эрхтэй архитектор, инженер баталгаажуулна.
"""
import math
import re

import jarvis_plan
import jarvis_window

# Нэр, кодыг нь албан эх сурвалжаас (legalinfo.mn-ийн жагсаалт, төрийн байгууллагын баримт) шалгасан нормууд.
# Заалтын агуулгыг JARVIS уншиж баталгаажуулаагүй: зөвхөн "аль нормыг харах вэ" гэдгийг заана.
KNOWN_NORMS = [
    ("БНбД 31-01-01", "Орон сууцны барилгын зураг төсөл төлөвлөлт", "орон сууц, өрөөний талбай, өндөр, гэрэлтүүлэг"),
    ("БНбД 31-03-22", "Олон нийтийн барилга, байгууламж", "оффис, олон нийтийн барилга, дотуур байр"),
    ("БНбД 30-01-04", "Хот байгуулалт, суурин газрын төлөвлөлт, барилгажилт", "газрын төлөвлөлт, зай"),
    ("БНбД 21-04-05", "Барилга байгууламжийн гал унтраах автомат төхөөрөмж, дохиоллын хэрэгсэл", "галын дохиолол, унтраалт"),
    ("MNS 5825", "Орон сууц, олон нийтийн барилга. Өрөөний бичил уур амьсгалын үзүүлэлт", "дулаан, чийг, агаар"),
]
NORM_NOTE = ("Норм: JARVIS БНбД-ийн бүрэн эхийг уншаагүй тул тоо, заалтыг legalinfo.mn-ээс шалгаарай. "
             "Зураг төслийг эрх бүхий архитектор, инженер баталгаажуулна.")

OFFICE_NOTE = ("Норм: БНбД 31-03-22-ыг яамны сайт дахь эхээс уншсан, хүчинтэй эхтэй нь архитектор тулгана. Бусад БНбД-ийн "
               "бүрэн эхийг JARVIS уншаагүй. Зураг төслийг эрх бүхий архитектор, инженер баталгаажуулна.")

ARCH_WORDS = ["архитектур", "arhitektur", "architect", "төлөвлөлт", "tuluvlult", "tolovlolt", "норм", "norm!", "bnbd",
              "бнбд", "фасад", "fasad", "дулаалга", "dulaalga", "нарны", "narnii", "гэрэлтүүлэг", "gereltuuleg",
              "өрөөний байрлал", "zoning", "зонинг", "эвакуаци", "evakuats", "галын", "galiin", "шат", "давхрын өндөр",
              "таазны өндөр", "taaznii", "тамбур", "tambur", "барилгын зураг", "barilgiin zurag", "дизайн", "dizain",
              "интерьер", "interier", "ландшафт", "landshaft", "хийц", "hiits", "материал", "material"]

# Интерьерийн хэв маяг: түлхүүр -> (нэр, таних үгс, тайлбар, материал: хана, шал, мод, онцлох)
STYLES = {
    "mongolian": ("Монгол уламжлалт", ("монгол хэв", "mongol hev", "монгол загвар", "mongol zagvar", "монгол уламжлал", "mongol ulamjlal", "монгол маяг", "mongol mayag",
                                        "монгол стил", "mongol stil", "монгол интерьер", "mongol inter", "mongolian", "монгол сонгодог", "mongol songodog"),
                  "шинэс мод, эсгий, ноос; цагаан, хүрэн суурь дээр улаан, хөх, алтан шаргалыг цөөн онцлолд; хоймор буюу хаалганы эсрэг талын "
                  "хүндэтгэлийн хэсэг, төвд нь тооно санагдуулах дугуй гэрэл; хээг нэг онцлох зүйлд л",
                  ("plaster_white", "wood_floor", "wood_dark", "brass")),
    "japanese": ("Япон уламжлалт", ("япон хэв", "yapon hev", "япон загвар", "yapon zagvar", "япон уламжлал", "yapon ulamjlal", "япон маяг", "yapon mayag", "япон стил", "yapon stil",
                                    "япон интерьер", "yapon inter", "traditional japan", "япон ресторан", "yapon restoran", "япон хоол", "yapon hool"),
                 "гулсдаг цаасан хаалт, гутал тайлах үүд, татами өнгийн шал, цайвар хиноки мод, шавар хана, хоосон зай, ганц чимэглэл",
                 ("plaster_beige", "wood_light", "wood_light", "wood_dark")),
    "hanok": ("Солонгос ханок", ("ханок", "hanok", "солонгос хэв", "solongos hev", "солонгос загвар", "solongos zagvar", "солонгос уламжлал", "solongos ulamjlal", "солонгос маяг",
                                 "solongos mayag", "солонгос стил", "solongos stil", "солонгос ресторан", "solongos restoran", "солонгос хоол", "solongos hool"),
              "ил модон дам нуруу, цагаан цаасан гэрэл, модон тор хээтэй цонх, төвийн танхим, намхан тавилга, шалны халаалт",
              ("plaster_white", "wood_floor", "wood_dark", "stone")),
    "scandinavian": ("Скандинав", ("скандинав", "skandinav", "scandi", "nordic", "нордик"),
                     "цагаан, цайвар саарал хана; цайвар царс мод; энгийн, ашиглалтад тохирсон тавилга; ноос, маалинган "
                     "даавуу; их байгалийн гэрэл, дулаан өнгийн гэрэлтүүлэг; хар металлын жижиг онцлол",
                     ("white_paint", "wood_light", "wood_light", "metal_dark")),
    "warm_minimal": ("Дулаан минимализм", ("минимал", "minimal"),
                     "цөөн тавилга, шаргал, бор өнгө, мод, шавардлага; нуугдмал хадгалах шүүгээ; зөөлөн гэрэл",
                     ("plaster_beige", "wood_light", "wood_floor", "plaster_beige")),
    "japandi": ("Japandi", ("japandi", "жапанди", "японди"),
                "Япон, Скандинавын хослол: намхан тавилга, цайвар мод, байгалийн даавуу, тайван саармаг өнгө, бага зүйл",
                ("plaster_beige", "wood_light", "wood_light", "wood_dark")),
    "organic_modern": ("Органик модерн", ("органик", "organic"),
                       "муруй хэлбэр, байгалийн чулуу, мод, том цонх, ургамал, шавар, олив өнгө",
                       ("plaster_clay", "wood_floor", "wood_light", "stone")),
    "luxury_modern": ("Тансаг модерн", ("тансаг модерн", "luxury modern", "lux modern", "люкс"),
                      "гантиг, хар модон хавтан, гуулин, далд гэрэлтүүлэг, өндөр чанартай даавуу",
                      ("plaster_white", "marble", "wood_dark", "brass")),
    "modern_classic": ("Орчин үеийн сонгодог", ("сонгодог", "songodog", "classic", "неоклассик"),
                       "ханын хүрээ (молдинг), тэгш хэм, сонгодог гэрэлтүүлэг (лааны дэнлүү), цайвар өнгө, загварлаг шал",
                       ("plaster_white", "wood_floor", "wood_dark", "brass")),
    "soft_loft": ("Зөөлөн лофт", ("лофт", "loft"),
                  "металл, бетон, тоосгыг мод, даавуугаар зөөлрүүлнэ; өндөр тааз, задгай орон зай",
                  ("brick_light", "wood_floor", "wood_light", "metal_dark")),
    "tech_gaming": ("Тех / гейм төв", ("гейм", "game", "gaming", "кибер", "cyber", "pc ", "hi-tech", "хай тек", "хайтек", "tech style", "тех хэв"),
                    "бараан (хар, гүн саарал) хана, тааз; RGB/LED туузан гэрэл, неон онцлол; акустик хавтан; металл, "
                    "шил; эргономик сандал; кабель далд суваг; хүчтэй агааржуулалт",
                    ("plaster_grey", "tile_floor", "metal_dark", "metal_steel")),
    # Доорх ерөнхий үгс: өөр хэв маяг нэрлээгүй үед л таарна (жагсаалтын төгсгөлд)
    "trend_2026": ("2026 оны чиг хандлага", ("2026 он", "2026 on", "26 оны", "26 onii", "чиг хандлаг", "chig handlag", "chig khandlag", "тренд", "trend", "сүүлийн үеийн", "suuliin ueiin", "suuliin uyiin", "suuluun ueiin"),
                   "тайван, давхаргатай орчин; бараан мод, товгор чулуу, шохойн шавардлага; эрдэс өнгө дээр ганц тод онцлол; хром; далд гэрэл",
                   ("plaster_clay", "wood_floor", "wood_dark", "metal_steel")),
}
DEFAULT_STYLE = "scandinavian"
TRADITION_WORDS = ("уламжлал", "ulamjlal", "ulamjilal", "traditional", "tradional")


LEARNED = {}            # {төрөл: хэв маягийн түлхүүр}: хэрэглэгчийн зургаас сурсан (jarvis_styles.Mine бөглөнө)
MY_WORDS = ("миний хэв маяг", "minii hev mayag", "миний загвар", "minii zagvar", "миний стил", "minii stil")


def learned(text, plan=None):
    """"minii zagvar" гэвэл тухайн төрөлд сурсан хэв маяг: командад нэрлэсэн төрөл, эсвэл зургийн төрөл, эсвэл хамгийн олон зурагтай нь."""
    if not LEARNED or not any(_f(w) in _f(text or "") for w in MY_WORDS):
        return None
    import jarvis_styles
    kind = jarvis_styles.kind_of(str(text).lower()) or jarvis_styles.OF.get((plan or {}).get("purpose"))
    return LEARNED.get(kind) or next(iter(LEARNED.values()))


_TAAZ, _HANA, _AND = r"(?:тааз|taaz)\w*", r"(?:хан[аы]|han[ai])\w*", r"\W+(?:(?:ба|ba|бас|bas|болон|bolon|ил|il|бетон\w*|beton\w*)\W+){0,2}"
CONCRETE_RE = re.compile(rf"(?<!\w)(?:(?:бетон|beton|concrete)\w*\W+(?:{_TAAZ}{_AND}{_HANA}|{_HANA}{_AND}{_TAAZ})"      # "betonon taaz hanatai", "beton hanatai kesson taaz" биш
                         rf"|(?:{_TAAZ}{_AND}{_HANA}|{_HANA}{_AND}{_TAAZ})\W+(?:(?:ил|il)\W+)?(?:бетон|beton))")      # "taaz hanaa beton bolgo"


def fit_style(key, plan):
    """Ил бетон хэв маяг бар, лаунжид бараан, оройн хувилбараараа орно."""
    return "concrete_bar" if key == "concrete" and (plan or {}).get("purpose") in ("bar", "lounge") else key


def detect_style(text):
    """Хэрэглэгчийн нэрлэсэн хэв маяг, эс бөгөөс үндсэн (Скандинав)."""
    if learned(text):
        return learned(text)
    t = _f(text or "")
    if CONCRETE_RE.search(str(text or "").lower()):     # "betonon taaz hanatai offis"
        return "concrete"
    for key, (_, words, _, _) in STYLES.items():
        if any(_f(w) in t for w in words):
            return key
    if any(_f(w) in t for w in TRADITION_WORDS):        # аль ардынх гэж хэлээгүй уламжлалт
        return "mongolian"
    return DEFAULT_STYLE


def style_of(plan, command):
    """Зургийн хэв маяг: дараа нь сольсон бол планд хадгалсан нь, үгүй бол анхны хүсэлтээс."""
    key = (plan or {}).get("style")
    if key in STYLES:
        return key
    key = learned(command, plan) or detect_style(command)
    return fit_style(key, plan)


def style_text(key):
    name, _, desc, _ = STYLES[key]
    return f"{name}: {desc}"


STYLE_PROMPT = ("Interior styles JARVIS knows (use the one the user names; otherwise suggest one that suits the project, not always Scandinavian): "
                + "; ".join(f"{v[0]} = {v[2]}" for v in STYLES.values()) + ".")

ARCH_PROMPT = (
    "\nARCHITECT MODE: the user asks about architecture/building design. Answer like a senior practising architect with "
    "deep expertise (design theory, Mongolian cold climate, building physics, codes): think through site and climate "
    "(Mongolia: very cold winters, -30..-40 C, strong NW winds, high heating demand, much sun), orientation (living rooms "
    "and bedrooms to the south/SE/SW, service rooms north), compact form, entrance vestibule (тамбур) against cold, "
    "zoning (day/night, wet rooms stacked and grouped), circulation efficiency, daylight (window ≈1/8-1/6 of floor), "
    "ventilation, thermal envelope, accessibility, fire escape, structure and cost. Give concrete numbers, reasons and "
    "trade-offs, and a clear recommendation. " + STYLE_PROMPT + " LIGHTING: plan light in four dimmable layers: general, cove (indirect), accent, decorative. Graze textured walls (stone, slats) "
    "from within 30 cm; wash smooth walls from 75-90 cm; aim art spots about 30 degrees from vertical and make art about 3x brighter "
    "than the room; 2700-3000K and CRI 90+ for guest, dining and home areas, 4000K UGR<19 for desks (500 lx, EN 12464-1); propose scenes "
    "(work, welcome, presentation, evening, night). Do not cover every wall: one feature wall per room, calm plaster on the rest; "
    "combustible panels off escape routes. Mongolian norms you may name ONLY by these verified codes: "
    + "; ".join(f"{c} ({t})" for c, t, _ in KNOWN_NORMS) +
    ". You have not read their full text: never invent clause numbers or exact values; say the value is common "
    "practice and should be checked at legalinfo.mn. Never claim to be a licensed architect; final drawings need a "
    "licensed architect's and engineer's approval. Answer in Mongolian Cyrillic, structured but concise.")

WET = ("угаал", "ариун цэвр", "шүршүүр", "душ", "жорлон", "ванн", "санузел", "бие засах")
HABIT = ("зочн", "унтлаг", "хүүхд", "ажлын", "хоолн", "хурл", "амрах")


def _f(s):
    return jarvis_plan._f(s)


def _is(r, keys):
    n = _f(r["name"])
    return any(_f(k) in n for k in keys)


def _inter(a, b):
    w = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    d = min(a["y"] + a["d"], b["y"] + b["d"]) - max(a["y"], b["y"])
    return max(0.0, w) * max(0.0, d)


def review(plan):
    """Архитекторын үнэлгээ: [(status, нэр, тайлбар, зөвлөмж)] status: pass/warn. Тоонууд нь дадлагын зөвлөмж."""
    out = []
    W, D = plan["w"], plan["d"]
    office = plan.get("purpose") in ("office", "cafe", "restaurant", "bar", "lounge", *jarvis_plan.SHOPS)     # олон нийтийн: тоог jarvis_norms шалгана
    dorm = office or plan.get("purpose") == "dormitory"

    def add(ok, name, detail, advice=""):
        out.append(("pass" if ok else "warn", name, detail, "" if ok else advice))
    # 1. Өрөөний харьцаа
    bad = [f"{r['name']} {max(r['w'], r['d']) / min(r['w'], r['d']):.1f}:1"
           for lv in plan["levels"] for r in lv["rooms"] if _is(r, HABIT) and max(r["w"], r["d"]) > 2.2 * min(r["w"], r["d"])]
    add(not bad, ("Өрөөний харьцаа (≤ 1:2)" if office else "Амьдрах өрөөний харьцаа (≤ 1:2)"), "; ".join(bad[:3]) or "тохиромжтой",
        "Хэт урт өрөөнд тавилга тавихад хэцүү, гүн хэсэг нь харанхуй. Хуваах эсвэл өргөсгөх.")
    # 2. Коридорын өргөн
    need = 1.4 if dorm else 1.1
    bad = [f"{i + 1}-р давхар {min(r['w'], r['d']):.2f} м" for i, lv in enumerate(plan["levels"]) for r in lv["rooms"]
           if jarvis_plan.is_circulation(r["name"]) and "шат" not in _f(r["name"]) and min(r["w"], r["d"]) < need]
    if not office:  # оффисыг jarvis_norms эх сурвалжтай нь шалгана
        add(not bad, f"Коридорын өргөн (≥ {need:g} м)", "; ".join(bad[:3]) or "хангалттай",
            "Нүүрэлдэн өнгөрөх, эвакуацид өргөн коридор хэрэгтэй. Галын нормоор шалгах.")
    # 3. Нойтон өрөө давхар дамжин босоо шугаман дээр
    if len(plan["levels"]) > 1:
        miss = []
        for i, lv in enumerate(plan["levels"][1:], start=2):
            below = [r for r in plan["levels"][i - 2]["rooms"] if _is(r, WET) or "гал тогоо" in _f(r["name"])]
            for r in lv["rooms"]:
                if _is(r, WET) and not any(_inter(r, b) > 0.3 * r["w"] * r["d"] for b in below):
                    miss.append(f"{i}-р давхрын {r['name']}")
        add(not miss, "Нойтон өрөөнүүд давхар дамжин давхцсан", "; ".join(miss[:3]) or "давхцсан",
            "Сантехникийн босоо шугам богино, ус алдалт, дуу чимээний эрсдэл бага болно. Доорх нойтон өрөөний дээр байрлуул.")
    # 4. Тамбур (хүйтэн уур амьсгал)
    l0 = plan["levels"][0]
    door = next((o for o in l0["openings"] if o["type"] == "door"), None)
    entry = None
    if door:
        for r in l0["rooms"]:
            for s, a, b in jarvis_plan._outer_sides(r, W, D):
                if s == door["side"] and a <= door["pos"] + door["width"] / 2 <= b:
                    entry = r
    ok = entry is not None and (jarvis_plan.is_circulation(entry["name"]) or "тамбур" in _f(entry["name"]))
    add(ok, "Гадна хаалга танхим/тамбур руу нээгдэнэ",
        (entry["name"] if entry else "гадна хаалга алга") if not ok else entry["name"],
        "Монголын өвөлд гадна хаалганы ард давхар хаалгатай тамбур (≥1.5 м гүн) хийж дулаан алдагдлыг багасгана.")
    # 5. Чиг баримжаа: урд тал (y=0) = өмнө (зураг дээр хойд сум дээшээ)
    north_only = []
    for i, lv in enumerate(plan["levels"]):
        for r in lv["rooms"]:
            if not _is(r, HABIT):
                continue
            sides = {o["side"] for o in lv["openings"] if o["type"] == "window" and any(
                s == o["side"] and a < o["pos"] + o["width"] and o["pos"] < b for s, a, b in jarvis_plan._outer_sides(r, W, D))}
            if sides and sides <= {"back"}:
                north_only.append(f"{i + 1}.{r['name']}")
    if not office and not plan.get("blind"):       # олон айлын байр: барилгын зүг мэдэгдэхгүй
        add(not north_only or dorm, "Амьдрах өрөө нарны тал руу (урд тал = өмнө гэж үзэв)",
            ("хоёр талдаа өрөөтэй коридорын төлөвлөлт: хойд талын өрөөнүүдийг зөвшөөрөгдөх гэж үзэв" if north_only and dorm
             else "; ".join(north_only[:4]) or "өмнө/зүүн/баруун тийш"),
            "Хойд зүгт харсан унтлага, зочны өрөө хүйтэн, нар тусахгүй. Боломжтой бол өмнө тал руу шилжүүл, эсвэл "
            "хажуугийн цонх нэм.")
    # 6. Цонхны талбай ≈ шалны 1/8-аас их
    low = []
    for i, lv in enumerate(plan["levels"]):
        for r in lv["rooms"]:
            if not _is(r, HABIT):
                continue
            area_w = sum(o["width"] * (jarvis_window.hole(w) / o["width"] / 1e6 if (w := jarvis_window.at(plan, i, o)) else 1.5) for o in lv["openings"] if o["type"] == "window" and any(
                s == o["side"] and a < o["pos"] + o["width"] and o["pos"] < b for s, a, b in jarvis_plan._outer_sides(r, W, D)))
            if area_w and area_w < r["w"] * r["d"] / 8:
                low.append(f"{i + 1}.{r['name']} 1:{r['w'] * r['d'] / area_w:.0f}")
    add(not low, "Байгалийн гэрэл (цонх ≥ шалны 1/8)", "; ".join(low[:4]) or "хангалттай",
        "Цонхыг өргөсгө эсвэл нэм. Яг харьцааг БНбД 31-01-01-ээс шалга.")
    # 7. Ариун цэврийн өрөө гал тогоо руу шууд нээгдэхгүй
    bad = []
    for i, lv in enumerate(plan["levels"]):
        rs = lv["rooms"]
        for a, b, _ in jarvis_plan.door_links(lv, W, D):
            pair = (rs[a], rs[b])
            if any(_is(x, WET) for x in pair) and any("гал тогоо" in _f(x["name"]) for x in pair):
                bad.append(f"{i + 1}-р давхар")
    add(not bad, "Ариун цэврийн өрөө гал тогоо руу нээгдээгүй", "; ".join(bad) or "тийм",
        "Эрүүл ахуйн хувьд ариун цэврийн өрөөг коридор, танхимаас ор.")
    # 7б) Орох хаалганаас бүх өрөө, шатанд хүрэх зам
    if plan.get("purpose", "house") in jarvis_plan.ACCESS_PURPOSES:
        bad = jarvis_plan.access_problems(plan, soft=True)
        add(not bad, "Өрөө бүр, шатанд танхим, коридор, зочны өрөөгөөр хүрнэ", "; ".join(bad[:4]) or "тийм",
            "Ариун цэврийн, ажлын, унтлагын өрөө, гал тогоогоор дамжиж өөр өрөө, шат руу орохгүй: үүдний танхимыг коридор эсвэл "
            "зочны өрөөтэй, коридорыг шаттай ≥1.2 м нийтлэг ханатай болго.")
    # 8. Шатны хэмжээ: давхрын өндөр / 0.17 м гишгүүр, 0.28 м гишгэх
    st = [r for r in l0["rooms"] if "шат" in _f(r["name"])]
    if len(plan["levels"]) > 1:
        risers = math.ceil(plan["storey"] / 0.17)
        run = (math.ceil(risers / 2) - 1) * 0.28 + 2 * 0.9 + plan["wall"] + 0.06  # хоёр маршт, хоёр үзүүрт 0.9 м талбай, хана
        ok = bool(st) and max(st[0]["w"], st[0]["d"]) >= run and min(st[0]["w"], st[0]["d"]) >= 2.2
        add(ok, f"Шатны өрөө хангалттай ({risers} гишгүүр, ~{run:.1f} м урт, ≥2.2 м өргөн)",
            (f"{st[0]['w']:g}×{st[0]['d']:g} м" if st else "шат алга"),
            "Гишгүүрийн өндөр ~150-170 мм, гишгэх 280-300 мм, маршийн өргөн ≥1.0-1.2 м. Шатны өрөөг томруул.")
    # 9. Эвакуаци: олон хүнтэй барилгад 2 гарц
    if dorm and (not office or len(plan["levels"]) > 1) and (plan.get("occupants", 0) > 15 or len(plan["levels"]) > 1):
        exits = sum(1 for o in l0["openings"] if o["type"] == "door")
        stairs = sum(1 for r in l0["rooms"] if "шат" in _f(r["name"]))
        add(exits >= 2, "Эвакуацийн 2 гарц (олон хүнтэй барилга)", f"гадна хаалга {exits}, шат {stairs}",
            ("Олон хүнтэй байранд бие биеэсээ зайтай хоёр гарц хэрэгтэй: том танхимаас нөөц гарц нэм. "
             if office else
             "Ажилчдын байр зэрэг олон хүн унтдаг барилгад хоёр тусдаа гарц, коридорын хоёр үзүүрт шат/гарц тавих нь "
             "түгээмэл шаардлага. ") + "Галын нормоор (онцгой байдлын байгууллага) заавал шалгуул.")
    # 10. Айлын/тансаг байшингийн бүрдэл
    if plan.get("purpose") == "gaming":
        names = [_f(r["name"]) for lv in plan["levels"] for r in lv["rooms"]]
        want = (("Сервер / техникийн өрөө (агааржуулалттай)", ("сервер", "техник")),
                ("Касс, хүлээлгийн хэсэг", ("касс", "ресепшн", "хүлээлг", "лобби")),
                ("Ариун цэврийн өрөө", ("ариун цэвр", "жорлон", "угаал")),
                ("VIP / стрим өрөө", ("vip", "вип", "стрим", "тусгай")))
        miss = [w for w, keys in want if not any(any(_f(k) in n for k in keys) for n in names)]
        add(not miss, "PC гейм төвийн бүрдэл", "; ".join(miss) or "бүрэн",
            "Компьютер бүр ~0.5-0.8 кВт дулаан ялгаруулна: агааржуулалт, хөргөлтийг инженерээр тооцуул. Суудлын алхам "
            "1.2-1.4 м, гарцын өргөн ≥1.2 м, кабелийг шалан доор/суваг дотор, дуу шингээх хавтан хэрэглэнэ.")
    if plan.get("purpose", "house") == "apartment":
        names = [_f(r["name"]) for lv in plan["levels"] for r in lv["rooms"]]
        miss = [w for w, keys in (("Үүдний хэсэг (хувцасны шүүгээтэй)", ("үүдний", "коридор")),
                                  ("Хадгалах шүүгээ / агуулах", ("хадгал", "агуулах", "гардероб")))
                if not any(any(_f(k) in n for k in keys) for n in names)]
        add(not miss, "Орон сууцны (condo) бүрдэл", "; ".join(miss) or "бүрэн",
            "Орон сууцанд үүдэнд гадуур хувцас, гутлын шүүгээтэй үүдний хэсэг, хадгалах зай заавал хэрэгтэй.")
    if plan.get("purpose", "house") == "house":
        names = [_f(r["name"]) for lv in plan["levels"] for r in lv["rooms"]]

        def have(*keys):
            return any(any(_f(k) in n for k in keys) for n in names)
        lux = plan.get("luxury")
        want = [("Гал тогоо", ("гал тогоо",)), ("Ариун цэврийн өрөө / угаалгын өрөө", ("жорлон", "ариун цэвр", "угаал", "шүршүүр", "санузел")),
                ("Техникийн (бойлер, халаалтын) өрөө", ("техник", "бойлер", "котел", "халаалт")),
                ("Хадгалах өрөө / агуулах", ("хадгал", "агуулах", "гардероб", "шүүгээ"))]
        bedrooms = sum(1 for n in names if "унтлаг" in n or "мастер" in n)
        if bedrooms >= 3 or lux:
            want.append(("Зочны жорлон (өдрийн бүсэд)", ("жорлон", "ариун цэвр", "угаал")))
        if lux:
            want += [("Мастер унтлагын өрөө (өөрийн угаалгын өрөө, хувцасны өрөөтэй)", ("мастер", "эзэн")),
                     ("Хувцасны өрөө (walk-in)", ("гардероб", "хувцасны")),
                     ("Гараж эсвэл гутал тайлах өрөө", ("гараж", "гутал", "тамбур")),
                     ("Террас / тагт", ("террас", "тагт", "веранда"))]
        miss = [w for w, keys in want if not have(*keys)]
        add(not miss, "Айлын байшингийн бүрдэл" + (" (тансаг)" if lux else ""), "; ".join(miss) or "бүрэн",
            "Монголд халаалтын зуух/бойлер, хүйтэн улиралд гутал, хувцас хадгалах зай заавал хэрэгтэй. "
            + ("Тансаг байшинд мастер унтлагын хэсэг (унтлага + угаалга + хувцасны өрөө), зочны жорлон, гараж, "
               "террас нь стандарт бүрдэл." if lux else "Дутуу өрөөнүүдийг нэмэхийг санал болгож байна."))
    if plan.get("solo"):                       # нэг өрөө: тамбур, зуух, агуулах, хүрэх зам гэх мэт байшингийн зөвлөмж хамаарахгүй
        return [x for x in out if x[1].startswith(("Амьдрах өрөөний харьцаа", "Байгалийн гэрэл"))]
    # 11. Гадна хана/цонхны дулаан
    if plan.get("structure") == "steel_sandwich":
        out.append(("warn", "Гадна хана: сэндвич хавтангийн зузаан", "150 мм",
                   "Улаанбаатарын уур амьсгалд 150 мм эрдэс хөвөн/PIR хавтан дулааны хувьд хүрэлцэх эсэхийг дулаан "
                   "техникийн тооцоогоор шалга (ихэвчлэн 150-200 мм хэрэглэдэг). Хүйтний гүүрээс (метал рам) сэргийл."))
    return out


def review_text(items):
    mark = {"pass": "✅", "warn": "💡"}
    lines = [f"{mark[s]} {n}: {d}" + (f"\n     → {a}" if a else "") for s, n, d, a in items]
    return "\n".join(lines)


def improvement_request(items):
    """AI-д өгөх засварын хүсэлт (зөвхөн планаар засагдах зүйлс)."""
    fix = [f"{n}: {d}. {a}" for s, n, d, a in items if s == "warn" and not n.startswith("Гадна хана")
           and not n.startswith("Эвакуацийн")]
    if not fix:
        return None
    return ("As a senior architect, improve the plan to fix these review findings while keeping every room the user "
            "asked for and the outer size: " + " | ".join(fix))


def score(items):
    return sum(1 for s, *_ in items if s == "pass")
