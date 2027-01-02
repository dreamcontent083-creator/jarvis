"""JARVIS: дизайны чиг хандлага, уламжлалт загварын санаа, Pinterest хайлт.

Pinterest: хөгжүүлэгчийн дүрэм (policy.pinterest.com/en/developer-guidelines, 2026-12-24-нд уншсан) автоматаар мэдээлэл
татахыг хориглож, API-аар авсан мэдээллийг хадгалах, гуравдагч этгээдэд (AI үйлчилгээ орно) дамжуулахыг зөвшөөрдөггүй.
Тиймээс JARVIS Pinterest-ийг өөрөө уншихгүй: хэрэглэгчийн хөтөч дээр хайлтыг нээнэ. Хэрэглэгч нээсэн зургаа "pinterest har" гэж үзүүлбэл
jarvis_ideas тэр цонхыг нэг удаа харж санаа авна.

IDEAS: нийтлэлүүдээс JARVIS өөрийн үгээр товчилсон чиглэл (зураг, план хуулаагүй), эх сурвалж, огноотой.
Шинэ мэдээ: Gemini-ийн Google хайлт. Тэр хариуг Google-ийн нөхцөлөөр хайлтын саналтай нь хамт хуудсанд харуулна,
зурагт автоматаар оруулахгүй.
"""
import html
import json
import re
import urllib.parse
import urllib.request

import jarvis_arch
import jarvis_plan

CHECKED = "2026-12-24"
SRC = {
    "dezeen": ("Dezeen, 2026 оны интерьерийн чиг хандлага", "https://www.dezeen.com/2026/01/06/interior-design-trends-2026/"),
    "archdaily": ("ArchDaily, 2026 оны интерьерийн 5 чиглэл", "https://www.archdaily.com/1189836/beyond-the-finished-room-five-interior-design-threads-of-2026"),
    "houseplans": ("Houseplans, 2026 оны 10 чиг хандлага", "https://www.houseplans.com/blog/the-top-10-house-plan-trends"),
    "broken": ("AOL, хэсэгчилсэн задгай план", "https://www.aol.com/articles/why-designers-broken-floor-plans-220100804.html"),
    "oktra": ("Oktra, 2026 оны оффис", "https://oktra.co.uk/insights/office-design-trends-in-2026"),
    "block": ("Block Renovation, 2026 оны ресторан", "https://www.blockrenovation.com/guides/restaurant-design-trends-commercial"),
    "ger": ("Discover Mongolia, монгол гэр", "https://www.discovermongolia.mn/about-mongolia/culture-art-history/ger-mongolian-traditional-dwelling"),
}

# (санаа, эх сурвалж)
IDEAS = {
    "home": [
        ("Хэсэгчилсэн задгай план: гал тогоо, зочны өрөө холбоотой ч нуман хаалга, хагас хана, шилээр зааглагдана", "broken"),
        ("Олон зориулалттай нэг өрөө: ажил, дасгал, зочны ор", "houseplans"),
        ("Үүдний гутал, хувцасны хэсэг угаалгын өрөөтэй залгаа", "houseplans"),
        ("Хөдөлдөг хаалт, гулсдаг хаалгаар өрөөг нээж хаадаг болгох", "archdaily"),
        ("Том биш, харин чанартай, сайн ашиглагдах талбай", "houseplans"),
    ],
    "office": [
        ("Чимээгүй бүс: ганцаарчилсан бүхээг, булан, хөл хөдөлгөөнөөс хол", "oktra"),
        ("Муруй модон рейкээр бүсийг хаалгүй зааглах", "oktra"),
        ("Дуу шингээх гадаргуу, хүн өөрөө тохируулдаг гэрэл", "oktra"),
        ("Хялбар зөөж, өөрчилдөг тавилга", "oktra"),
    ],
    "food": [
        ("Гал тогоог шилэн хаалтаар харагдуулж, чимээг нь тусгаарлах", "block"),
        ("Нам хаалт, гүн буйдантай хагас тусгаар булангууд", "block"),
        ("Өглөө цайвар, орой дулаан болдог гэрэл (4000K-ээс 2200K хүртэл)", "block"),
        ("Гар хийцийн плитатай бар, дуу шингээх эсгий хавтан", "block"),
    ],
    "look": [
        ("Тайван, давхаргатай орчин: хэт минимал ч биш, хэт чимэглэлтэй ч биш", "dezeen"),
        ("Бараан мод, товгор чулуу, шохойн шавардлага, хуучрах тусам гоё болдог материал", "dezeen"),
        ("Эрдэс, утаат пастель өнгө дээр ганц тод өнгө; гуулингийн оронд хром", "dezeen"),
        ("Гар урлалын ул мөртэй, төгс бус гадаргуу", "archdaily"),
    ],
}
TRADITION = {
    "mongolian": ("Монгол уламжлалт", [
        ("Хаалга урагш харна: нар тусаж, хойд зүгийн салхинаас хамгаална", "ger"),
        ("Хоймор: зочны өрөөний орох хаалганы эсрэг тал хүндэтгэлийн байр болно", "ger"),
        ("Тооно: төв дээр дугуй гэрэл эсвэл дээврийн цонх", "ger"),
        ("Шинэс мод, эсгий, ноос; хээг ганц онцлох зүйлд л хэрэглэнэ", None),
    ]),
    "japanese": ("Япон уламжлалт", [
        ("Гулсдаг цаасан хаалт (шёжи, фүсума), өрөө нэгдэж салдаг", None),
        ("Гэнкан: шалнаас доош гутал тайлах үүд", None),
        ("Токонома: ганц зураг, ургамалтай тавиур, бусад хана хоосон", None),
    ]),
    "hanok": ("Солонгос ханок", [
        ("Маданг: өрөөнүүд төвийн хашаа эсвэл гэрэлтэй танхимыг тойрно", None),
        ("Дэчон: унтлагын өрөөнүүдийн дундах модон шалтай том танхим", None),
        ("Ондоль: шалны халаалт, намхан тавилга, модон тор хээтэй цонх", None),
    ]),
}
TREND = "trend_2026"

# ---------- Хүсэлтийг таних ----------
PIN = ["pinterest", "pintrest", "пинтерест", "пинтэрест"]
TREND_WORDS = ["чиг хандлаг", "chig handlag", "chig khandlag", "тренд", "trend", "сүүлийн үеийн загвар", "suuliin ueiin zagvar",
               "suuliin uyiin zagvar", "suuluun ueiin zagvar", "suuliin ueiin plan", "сүүлийн үеийн план", "suuliin uyiin plan"]
TRAD_WORDS = ["уламжлал", "ulamjlal", "ulamjilal", "traditional", "tradional", "tradition"]
IDEA_WORDS = ["санаа", "sanaa", "idea"]
DESIGN = ["загвар", "zagvar", "дизайн", "dizain", "design", "интерьер", "interier", "interior", "план", "plan", "өрөө", "uruu", "oroo", "байшин",
          "baishin", "оффис", "офис", "ofis", "offis", "offic", "ofic", "кофе", "kofe", "coffee", "кафе", "kafe", "cafe", "ресторан", "restoran", "restaurant",
          "бутик", "butik", "салон", "salon", "үсчин", "uschin", "массаж", "massaj", "спа!", "spa!",
          "архитектур", "arhitektur", "architect", "гал тогоо", "gal togoo", "унтлаг", "untlag", "хана", "hana", "тавилга", "tavilga", "орон сууц", "oron suuts"]
LIVE_WORDS = ["интернэт", "internet", "хай!", "hai!", "хайгаад", "haigaad", "хайж", "haij", "шинэ", "shine", "хамгийн сүүлийн", "hamgiin suuliin", "одоо", "odoo", "google"]
WALLS = ["дэлгээс", "дэлгэс", "delgees", "delges", "dlgees"]
MAKE = ["зур!", "zur!", "зураад", "zuraad", "зуруул", "zuruul", "зураарай", "zuraarai", "зурж", "zurj", "draw"]
CHANGE = ["болго", "bolgo", "өөрчил", "oorchil", "uurchil", "соль", "soli", "оруул", "oruul", "хувирга", "huvirga"]


def named_style(text):
    """Хүсэлтэд нэрлэсэн хэв маяг, үгүй бол None."""
    import jarvis_arch as AR
    t = jarvis_plan._f(text or "")
    key = AR.detect_style(t)
    return key if key != AR.DEFAULT_STYLE or any(jarvis_plan._f(w) in t for w in AR.STYLES[key][1]) else None


OTHER = ["өөр!", "oor!", "uur!", "өөрөөр", "ooroor", "uuruur", "өөр өөр", "өөрчил", "oorchil", "uurchil", "соль", "soli"]
NOT_ROOM = ["фасад", "fasad", "гадна", "gadna", "дээвэр", "deever", "цонх", "tsonh", "conh", "гэрэл", "gerel", "gerl", "гэрл", "тааз", "taaz", "гал тогоо", "gal togoo", "үсэг", "useg", "font", "word", "excel"]
STYLE_NAME = ["хэв маяг", "hev mayag", "hev mayg", "khev mayag", "стиль", "stil!", "stiliig", "style"]


def other_style(c, has):
    """"hev mayagiig oor bolgo": нэр хэлээгүй, өөр хэв маяг хүссэн."""
    return has(STYLE_NAME) and has(CHANGE) and has(OTHER) and not has(NOT_ROOM) and not named_style(c)


def request(c, has):
    """None | 'pinterest' | 'ideas' | 'live' | 'restyle'. has(үгс): main-ийн _has; c жижиг үсгээр."""
    sized = re.search(r"\d+\s*(?:m|м|metr|метр)?\s*[*xх×]\s*\d+", c)
    if has(PIN):
        return None if sized or has(MAKE) else "pinterest"
    if not sized and has(WALLS) and named_style(c) and has(MAKE + CHANGE + ["хий!", "hii!", "хийгээд", "hiigeed", "хийж", "hiij", "хийгээч", "hiigeech", "хийгээрэй", "hiigeerei", "гарга", "garga"]) \
            and not has(["рендер", "render", "rendr", "рэндэр", "санаа", "sanaa"]):
        return "restyle"                   # "26 onii trend zagvaraar haniin delgees hii": нээлттэй зургийн ханыг тэр хэв маягаар
    if sized or has(MAKE):
        return None                        # шинэ зураг: хэв маягийг detect_style таньж хэрэглэнэ
    if has(CHANGE) and not has(["нэм", "nem"]) and named_style(c) and (has(TREND_WORDS + TRAD_WORDS) or has(["загвар", "zagvar", "хэв маяг", "hev mayag", "стиль", "stil", "style"])):
        return "restyle"
    if has(CHANGE) and (jarvis_arch.CONCRETE_RE.search(c) or named_style(c) == "concrete" and has(["интерьер", "interier", "interior"])) or other_style(c, has):      # "taaz hanaa beton bolgo": бүхэлд нь ил бетон
        return "restyle"
    if has(TREND_WORDS) and has(DESIGN) or has(TRAD_WORDS) and has(DESIGN) and has(IDEA_WORDS + TREND_WORDS + ["ямар", "yamar", "харуул", "haruul"]):
        return "live" if has(LIVE_WORDS) else "ideas"
    return None


def topic(c, has):
    """Ямар барилгын тухай: 'office' | 'food' | 'home'."""
    if has(["оффис", "офис", "ofis", "offis", "offic", "ofic"]):
        return "office"
    if has(["кофе", "kofe", "coffee", "кафе", "kafe", "cafe", "ресторан", "restoran", "restaurant"]):
        return "food"
    return "home"


QUERY = [   # монгол үг -> англи хайлтын үг
    (["хувцасны дэлгүүр", "huvtsasnii delguur", "бутик", "butik", "boutique"], "clothing boutique"), (["амьтны дэлгүүр", "amitnii delguur"], "pet shop"),
    (["гоо сайхны дэлгүүр", "goo saihnii delguur", "косметик", "kosmetik"], "cosmetics store"), (["үсчин", "uschin", "үсчний", "uschnii"], "hair salon"),
    (["гоо сайхан", "goo saihan", "гоо сайхны", "goo saihnii"], "beauty salon"), (["массаж", "massaj", "masaj"], "massage room"), (["спа!", "spa!"], "spa"),
    (["кофе", "kofe", "coffee", "кафе", "kafe", "cafe"], "coffee shop"), (["ресторан", "restoran", "restaurant"], "restaurant"),
    (["оффис", "офис", "ofis", "offis", "offic", "ofic"], "office"), (["гал тогоо", "gal togoo", "kitchen"], "kitchen"), (["унтлаг", "untlag", "bedroom"], "bedroom"),
    (["угаалга", "ugaalg", "ариун цэвр", "bathroom"], "bathroom"), (["зочны", "zochn", "living"], "living room"), (["хүүхд", "huuhd"], "kids room"),
    (["орон сууц", "oron suuts", "apartment"], "apartment"), (["байшин", "baishin", "house"], "house"),
]
STYLE_EN = {"scandinavian": "scandinavian", "warm_minimal": "warm minimalist", "japandi": "japandi", "organic_modern": "organic modern",
            "luxury_modern": "luxury modern", "modern_classic": "modern classic", "soft_loft": "soft loft", "concrete": "exposed concrete industrial", "concrete_bar": "exposed concrete bar lounge", "tech_gaming": "gaming room",
            "mongolian": "mongolian traditional", "japanese": "traditional japanese", "hanok": "korean hanok", TREND: "2026 trend"}


def query(c, has):
    """Pinterest, Google-д өгөх англи хайлт: ерөнхий үгс л орно (төслийн нэр, хаяг илгээхгүй). Сэдэв танигдаагүй бол ''."""
    st = named_style(c)
    rooms = [en for words, en in QUERY if has(words)][:2]
    plan = has(["план", "plan", "layout", "байршил", "bairshil"])
    if not (st or rooms or plan or has(TREND_WORDS + TRAD_WORDS)):
        return ""
    head = STYLE_EN.get(st, "") or ("traditional" if has(TRAD_WORDS) else "2026 trend" if has(TREND_WORDS) else "")
    return " ".join(x for x in (head, " ".join(rooms) or "house", "floor plan" if plan else "interior design") if x)


def pin_url(q):
    return "https://www.pinterest.com/search/pins/?q=" + urllib.parse.quote(q) if q else "https://www.pinterest.com"


PIN_NOTE = ("Pinterest-ийн дүрэм програмаар автоматаар уншихыг хориглодог тул би өөрөө гүйлгэж, татахгүй. Таалагдсан зургаа дарж томруулаад "
            "\"pinterest har\" гэж бичээрэй: би тэр цонхыг нэг удаа харж, санааг нь дугаартай хадгална.")


def ideas_text(kind, style=None):
    """Санаануудын жагсаалт, эх сурвалжтай нь."""
    rows, title = [], {"home": "байшин, орон сууц", "office": "оффис", "food": "кофе шоп, ресторан"}[kind]
    if style in TRADITION:
        name, items = TRADITION[style]
        rows.append((name, items))
    else:
        rows += [(f"План ({title})", IDEAS[kind]), ("Өнгө, материал", IDEAS["look"])]
    out, used = [], []
    for name, items in rows:
        out.append(name + ":")
        for text, src in items:
            if src and src not in used:
                used.append(src)
            out.append("• " + text + (f" [{used.index(src) + 1}]" if src else ""))
    if used:
        out.append(f"Эх сурвалж ({CHECKED}-нд уншсан):")
        out += [f"[{i}] {SRC[s][0]}: {SRC[s][1]}" for i, s in enumerate(used, 1)]
    if style in TRADITION and any(not s for _, s in TRADITION[style][1]):
        out.append("Дугааргүй нь JARVIS-ийн ерөнхий мэдлэг, эх сурвалжаар шалгаагүй.")
    return "\n".join(out)


# ---------- Планд өгөх чиглэл ----------
HINT = {
    "home": ("keep kitchen and living room neighbours but as two defined zones; when the area allows, one flexible room (\"Олон зориулалтын өрөө\"); "
             "put the laundry/bathroom next to the entrance hall; keep circulation short and prefer well-proportioned rooms over many small ones"),
    "mongolian": ("traditional Mongolian spatial order in a modern house: main door on the front (south) side; the living room is the heart of the "
                  "home, close to square (not longer than 1:1.35), entered from the entrance hall, so that the wall opposite its door is the "
                  "place of honour (khoimor); other rooms are arranged around it"),
    "japanese": ("traditional Japanese order: a distinct entrance hall (genkan) at the front door, the living room opening to a neighbouring room, "
                 "bath and toilet as separate rooms"),
    "hanok": ("Korean hanok order: a central wooden-floored living hall (daecheon) with bedrooms on both sides of it, and the entrance hall leading into it"),
}


def plan_hint(command):
    """Шинэ байшингийн планд AI-д өгөх нэмэлт чиглэл. Хэрэглэгчийн хүсэлт, норм, хэмжээ үргэлж давуу."""
    st = named_style(command)
    return ("\nOptional design direction (houses and apartments only; the user's request, the minimum sizes, the climate and all rules above always win, "
            "never drop or shrink a requested room for it): " + HINT.get(st, HINT["home"]) + ".")


def _touch(a, b, eps=0.05):
    ox = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    oy = min(a["y"] + a["d"], b["y"] + b["d"]) - max(a["y"], b["y"])
    return (abs(ox) <= eps and oy > 0.8) or (abs(oy) <= eps and ox > 0.8)


def used(plan, style=None):
    """Планд БОДИТООР байгаа санаанууд (хэмжээ, байрлалаар шалгасан). Байхгүйг нь хэлэхгүй."""
    if plan.get("purpose", "house") not in ("house", "apartment"):
        return []
    rooms = plan["levels"][0]["rooms"]
    pick = lambda *ws: [r for r in rooms if any(jarvis_plan._f(w) in jarvis_plan._f(r["name"]) for w in ws)]
    living, hall = pick("зочны өрөө", "амрах", "гэр бүл"), pick("үүдний", "тамбур", "танхим")
    front = any(o["type"] == "door" and o["side"] == "front" for o in plan["levels"][0]["openings"])
    near = lambda a, b: any(_touch(x, y) for x in a for y in b if x is not y)
    out = []
    if style == "mongolian":
        if front:
            out.append("гол хаалга урд талдаа")
        if any(max(r["w"], r["d"]) <= 1.35 * min(r["w"], r["d"]) for r in living) and near(living, hall):
            out.append("үүднээс ордог, дөрвөлжиндүү зочны өрөө (хойморыг хаалганы эсрэг талд гаргана)")
    elif style == "hanok":
        beds = pick("унтлаг", "хүүхд")
        if any(sum(_touch(l, b) for b in beds) >= 2 for l in living):
            out.append("унтлагын өрөөнүүд төвийн танхимыг тойрсон")
    elif style == "japanese":
        if hall and front:
            out.append("тусдаа үүдний хэсэг (гэнкан)")
        if pick("ариун цэвр", "жорлон") and pick("угаалг", "ванн", "шүршүүр"):
            out.append("угаалгын өрөө, жорлон тусдаа")
    else:
        kitchen = [r for r in pick("гал тогоо") if r not in living]
        if near(kitchen, living):
            out.append("гал тогоо, зочны өрөө залгаа боловч тусдаа бүс")
        if pick("олон зориулалт"):
            out.append("олон зориулалтын өрөө")
        if near(pick("угаалг"), hall):
            out.append("угаалгын өрөө үүдэнд ойр")
    return out


# ---------- Шинэ мэдээ: Gemini + Google хайлт ----------
LIVE_PROMPT = ("Search the web for the newest articles about: {q}. Prefer architecture and design media from the last 12 months. "
               "Summarise in Mongolian Cyrillic, plain text without markdown: 5-7 short lines about floor plan layout, proportions, materials, "
               "colours and mood. Your own words, no copied sentences, no invented facts.")


def parse_live(data):
    """generateContent-ийн хариу -> (бичвэр, [(гарчиг, холбоос)], Google-ийн хайлтын саналын HTML). Хайлтгүй хариуг хүлээж авахгүй."""
    cand = (data.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts") or [] if not p.get("thought")).strip()
    meta = cand.get("groundingMetadata") or {}
    links = []
    for ch in meta.get("groundingChunks") or []:
        web = ch.get("web") or {}
        uri = str(web.get("uri") or "")
        if uri.startswith("https://") and uri not in [u for _, u in links]:
            links.append((str(web.get("title") or uri), uri))
    if not text or not links:
        raise ValueError("хайлтын эх сурвалжгүй хариу")
    return text, links, str((meta.get("searchEntryPoint") or {}).get("renderedContent") or "")


def live(q, key, model, context=None, timeout=90):
    """Gemini-ээр Google-ээс хайлгана. Зөвхөн ерөнхий хайлтын үг илгээнэ."""
    body = {"contents": [{"parts": [{"text": LIVE_PROMPT.format(q=q)}]}], "tools": [{"google_search": {}}]}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{urllib.parse.quote(model)}:generateContent",
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout, context=context) as r:
        return parse_live(json.loads(r.read().decode("utf-8")))


def live_page(q, text, links, suggestions, title="Шинэ чиг хандлага"):
    """Хариуг эх сурвалж, Google-ийн хайлтын саналтай нь харуулах хуудас. Саналыг тусгаарласан хүрээнд (скриптгүй) харуулна."""
    e = html.escape
    items = "".join(f'<li><a href="{e(u, True)}" target="_blank" rel="noopener">{e(t)}</a></li>' for t, u in links)
    frame = (f'<iframe sandbox="allow-popups allow-popups-to-escape-sandbox" title="Google хайлт" srcdoc="{e(suggestions, True)}"></iframe>'
             if suggestions else "")
    return (f'<!DOCTYPE html><html lang="mn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{e(q)}</title><style>'
            "body{font:17px/1.6 'Segoe UI',sans-serif;max-width:720px;margin:40px auto;padding:0 20px;color:#1d2327;background:#fbfaf7}"
            "h1{font-size:24px}h2{font-size:18px;margin-top:28px}.t{white-space:pre-line}iframe{width:100%;height:90px;border:0}small{color:#555}</style></head><body>"
            f'<h1>{e(title)}</h1><small>Хайлт: {e(q)}</small><p class="t">{e(text)}</p><h2>Эх сурвалж</h2><ul>{items}</ul>{frame}'
            "<p><small>Google хайлтаар Gemini бэлтгэсэн. Алдаатай байж болох тул эх сурвалжаас шалгаарай.</small></p></body></html>")
