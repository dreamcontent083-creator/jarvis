"""JARVIS: ханын загварын сан (орны ар, ТВ-ийн хана, хүлээн авах, захирал, хурал, заал). 24 загвар.

plan["wallart"] = {"v": тоо, "rooms": {бүс эсвэл "*": загвар эсвэл "none"}, "first": [материал], "no": [материал]}. v нь зураг бүрт өөр тул ижил
байшинд ч өөр хана гарна. rooms: хэрэглэгчийн сонгосон; first: хэрэглэгч нэрлэсэн тул загвараас түрүүнд хана сонгох материал; no: хасуулсан
материалтай загварыг өөрөө сонгохгүй. "wallart"-гүй хуучин зураг өөрчлөгдөхгүй.

shape() нэг загварыг хэсгүүдэд задална: хайрцаг, олон өнцөгт, товгор гадаргуу, далд LED. Дэлгээс (draw), рендер (scene), хувилбарын зураг (picture)
гурвуулаа үүнийг зурна. Координат дэлгээснийх: u зүүнээс баруун, z шалнаас, d ханаас гарах зузаан. Хэмжээ мм.
"""
import math
import re

import jarvis_tvwall as TW

BASE = 80                        # плинтусын өндөр: загвар үүнээс дээш
WIDE = 4800                      # үүнээс урт хананд орны, ТВ-ийн голоос хоёр тийш
SCREEN = (780, 1520)             # ТВ-ийн дэлгэцийн өндөр: ард нь тэгш гадаргуу хэрэгтэй
LAYER = "I-WALL-DSGN"
BED, TV, ANY, BAR = "bed", "tv", "any", "bar"

TYPES = {   # түлхүүр: нэр, материал, газар, хамгийн бага өргөн, гэрэл (led: өөрийн далд гэрэлтэй, graze: таазнаас шүргэх, spot: чиглүүлэгч), материалын бүлэг, таних үгс
    "channel": {"name": "Босоо зөөлөн хавтан, гуулин ирмэг", "info": "даавуун босоо хавтан h=1500, дээр нь металл зураас, дээш туссан LED", "at": (BED,), "min": 1800, "light": "led", "has": ("felt", "led"),
                "words": ["босоо зөөлөн", "bosoo zuulun", "channel", "даавуун хавтан", "daavuun havtan", "зөөлөн хавтан", "zuulun havtan", "zoolon havtan"]},
    "quilt": {"name": "Зөөлөн дөрвөлжин хавтан, модон хашлага", "info": "арьсан зөөлөн хавтан 450x450, хоёр талд нь модон хавтан, металл зураас", "at": (BED,), "min": 2400, "light": "spot", "has": ("leather", "wood"),
              "words": ["дөрвөлжин зөөлөн", "durvuljin zuulun", "арьсан хавтан", "arisan havtan", "quilt"]},
    "arch": {"name": "Нуман хэлбэр, ар талын гэрэлтэй", "info": "нуман гипсэн хавтан, өнгөт шавардлага, тойрсон далд LED", "at": (BED, TV, ANY), "min": 2200, "light": "led", "has": ("led",),
             "words": ["нуман", "numan", "нумтай", "numtai", "арк", "ark!", "arch"]},
    "halo": {"name": "Дугуй хавтан, гэрэлт цагираг", "info": "дугуй модон эсвэл чулуун хээтэй хавтан, ард нь LED цагираг, нимгэн металл хүрээ", "at": (BED, ANY), "min": 2200, "light": "led", "has": ("led",),
             "words": ["дугуй", "dugui", "цагираг", "tsagirag", "halo", "сар шиг", "sar shig"]},
    "boiserie": {"name": "Сонгодог молдинг хүрээ", "info": "гипсэн молдингийн давхар хүрээ, хана өөрөө өнгөт будагтай", "at": (BED, TV, ANY), "min": 2000, "light": "spot", "has": (),
                 "words": ["молдинг", "molding", "moulding", "сонгодог хүрээ", "songodog huree", "boiserie", "буазери"]},
    "marble_slat": {"name": "Гантиг төв, рейк, гуулин зураас", "info": "голд нь гантиг хавтан, хоёр талд нь модон рейк, заагт нь гууль, босоо LED", "at": (TV, ANY), "min": 2800, "light": "led", "has": ("marble", "slat", "led"),
                    "words": ["гантиг рейк", "gantig reik", "гантиг төв", "gantig tuv", "гантиг модтой", "gantig modtoi"]},
    "book": {"name": "Толин хээтэй гантиг", "info": "судал нь эвхмэл ном шиг тусдаг том гантиг хавтангууд, металл хүрээ, хажуугийн LED", "at": (TV, ANY), "min": 2400, "light": "led", "has": ("marble", "led"),
             "words": ["толин хээ", "tolin hee", "bookmatch", "book match", "эрвээхэй", "erveehei"]},
    "fluted": {"name": "Гофр хавтан (хагас дугуй ховил)", "info": "60 мм алхамтай хагас дугуй гипсэн хавтан, будсан, шүргэсэн гэрэл", "at": (BED, TV, ANY), "min": 1500, "light": "graze", "has": (),
               "words": ["гофр", "gofr", "ховилтой", "hoviltoi", "fluted", "хагас дугуй", "hagas dugui"]},
    "wave": {"name": "3D долгионт хавтан", "info": "долгион хэлбэртэй товгор гипсэн хавтан, шүргэсэн гэрэл", "at": (BED, TV, ANY), "min": 1500, "light": "graze", "has": (),
             "words": ["долгион", "dolgion", "3d хавтан", "3d havtan", "3d hana", "3d хана", "wave"]},
    "geo": {"name": "Геометр зураас, гуулин шигтгээ", "info": "өнгөт хавтан дээр өнцөгтэй хуваалт, 6 мм гуулин шигтгээ", "at": (BED, TV, ANY), "min": 2000, "light": "spot", "has": (),
            "words": ["геометр", "geometr", "шигтгээ", "shigtgee", "geometric"]},
    "chevron": {"name": "Модон ёлк хана", "info": "45° налуу модон банз, багана багананаар эсрэг хээтэй, шүргэсэн гэрэл", "at": (BED, TV, ANY), "min": 1800, "light": "graze", "has": ("wood",),
                "words": ["ёлк", "yolk", "elk!", "налуу мод", "naluu mod", "chevron", "шеврон"]},
    "blocks": {"name": "Модон шоо, 3D", "info": "150 мм модон шоо янз бүрийн зузаантай (12-45 мм), шүргэсэн гэрэл", "at": (BED, TV, ANY), "min": 1500, "light": "graze", "has": ("wood",),
               "words": ["шоо", "shoo", "блок", "blok", "blocks"]},
    "niche": {"name": "Гэрэлт тавиуртай ТВ-ийн хана", "info": "голд нь модон хавтан, хоёр талд нь LED-тэй задгай тавиур 220 мм гүн", "at": (TV,), "min": 2900, "light": "led", "has": ("wood", "led"),
              "words": ["тавиуртай", "taviurtai", "ниш", "nish", "niche", "полктой", "polktoi"]},
    "float": {"name": "Хөвөгч хавтан, тойрсон гэрэлтэй", "info": "ханаас 40 мм хөндий тогтсон том хавтан, дөрвөн талаараа LED", "at": (BED, TV, ANY), "min": 2200, "light": "led", "has": ("wood", "led"),
              "words": ["хөвөгч", "huvugch", "hovogch", "floating", "хөвсөн", "huvsun"]},
    "band": {"name": "Намхан модон хашлага, тавцантай", "info": "h=1200 хэвтээ модон хавтан, дээр нь 100 мм тавцан, дээш туссан LED", "at": (BED,), "min": 1800, "light": "led", "has": ("wood", "led"),
             "words": ["хашлага", "hashlaga", "намхан хавтан", "namhan havtan", "тавцантай", "tavtsantai"]},
    "alkhan": {"name": "Алхан хээт хүрээ", "info": "алхан хээний тууз тойрсон модон хавтан, гуулин хээ", "at": (BED, TV, ANY), "min": 2200, "light": "spot", "has": ("wood",),
               "words": ["алхан хээ", "alhan hee", "монгол хээ", "mongol hee", "хээт", "heet!", "угалз", "ugalz"]},
    "mirrorpad": {"name": "Зөөлөн төв, хүрэл толин зурвас", "info": "голд нь зөөлөн хавтан, хоёр талд нь хүрэл толь, захад нь мод", "at": (BED,), "min": 2800, "light": "led", "has": ("felt", "mirror", "led"),
                  "words": ["толин зурвас", "tolin zurvas", "хүрэл толь", "hurel toli", "толин хана", "tolin hana", "толин хавтан", "tolin havtan"]},
    "shoji": {"name": "Модон тор, гэрэлт цаас (шоожи)", "info": "модон торон хүрээ, ард нь гэрэл нэвтрүүлдэг цаасан хавтан", "at": (BED, TV, ANY), "min": 2000, "light": "led", "has": ("wood", "led"),
              "words": ["шоожи", "shooji", "shoji", "торон", "toron", "модон тор", "modon tor"]},
    "mossline": {"name": "Хөвдөн зурвас, модон хавтан", "info": "модон хавтангийн завсраар тогтворжуулсан хөвдний босоо зурвас, усалгаагүй", "at": (TV, ANY), "min": 2000, "light": "spot", "has": ("wood", "moss"),
                 "words": ["хөвд", "huvd", "hovd!", "hovdon", "moss", "ногоон зурвас", "nogoon zurvas"]},
    "brick": {"name": "Тоосгон хана, металл тавиур", "info": "нимгэн тоосгон хавтанцар, нарийн хар металл тавиур, таазнаас шүргэсэн гэрэл", "at": (BED, TV, ANY), "min": 1500, "light": "graze", "has": ("brick",),
              "words": ["тоосго", "toosgo", "brick", "кирпич", "kirpich"]},
    "curve": {"name": "Хоёр өнгийн муруй будаг", "info": "муруй хүрээтэй хоёр өнгийн будаг, хамгийн хямд хувилбар", "at": (BED, ANY), "min": 1500, "light": "spot", "has": (),
              "words": ["муруй", "murui", "хоёр өнгийн", "hoyor ungiin", "hoyor ongiin", "хоёр өнгө", "hoyor ongo"]},
    "concrete": {"name": "Бетон хавтан, цэгэн нүхтэй", "info": "архитектурын бетон хавтан 1200x600, булангууд дээрээ нүхтэй", "at": (TV, ANY, BED), "min": 1800, "light": "spot", "has": ("concrete",),
                 "words": ["бетон", "beton", "concrete"]},
    "hex": {"name": "Зургаан өнцөгт, гэрэлт хавтан", "info": "зургаан өнцөгт хавтан хэдэн өнгө, зузаантай, зарим нь гэрэлтдэг", "at": (ANY, TV, BED), "min": 2000, "light": "led", "has": ("led",),
            "words": ["зургаан өнцөг", "zurgaan untsug", "zurgaan ontsog", "hexagon", "зөгийн үүр", "zugiin uur"]},
    "layers": {"name": "Давхарласан хавтан, шугаман гэрэл", "info": "босоо чулуун ба хэвтээ модон хавтан бие биенээ давхарласан, ирмэгээр нь LED", "at": (TV, BED, ANY), "min": 2600, "light": "led", "has": ("stone", "wood", "led"),
               "words": ["давхарласан", "davharlasan", "давхаргат", "davhargat", "layers"]},
    "ledline": {"name": "Хананд суулгасан босоо LED шугам", "info": "шавардлагатай тэгш хананд шигтгэсэн 18 мм өргөн LED профайл, шалнаас тааз хүртэл", "at": (ANY, TV, BED), "min": 1500, "light": "led", "has": ("led",),
                "words": ["босоо led", "bosoo led", "босоо лед", "bosoo lid", "led шугам", "led shugam", "led зураас", "led zuraas", "босоо гэрэл", "bosoo gerel", "босоо гэрлүүд", "bosoo gerl", "босоо шугам", "bosoo shugam", "led line"]},
    "ledwood": {"name": "Модон хавтан, заадсын босоо LED", "info": "том модон хавтангийн заадас бүрд шигтгэсэн босоо LED шугам", "at": (TV, BED, ANY), "min": 1800, "light": "led", "has": ("wood", "led"),
                "words": ["заадсын led", "zaadsiin led", "модон led", "modon led", "модтой led", "modtoi led"]},
    "ledslat": {"name": "Рейк, завсрын босоо LED", "info": "модон рейкний бүлэг хооронд шигтгэсэн босоо LED шугам", "at": (TV, ANY, BED), "min": 1800, "light": "led", "has": ("slat", "led"),
                "words": ["рейк led", "reik led", "рейктэй led", "reiktei led", "рейкэн led", "reiken led", "завсрын led", "zavsriin led"]},
    "boardform": {"name": "Банзан хэвний ул мөртэй бетон", "info": "хэвтээ 150 мм банзны хээ, судал нь үлдсэн цутгамал бетон гадаргуу, таазнаас шүргэсэн гэрэл", "at": (BED, TV, ANY), "min": 1500, "light": "graze", "has": ("concrete",),
                  "words": ["банзан хэв", "banzan hev", "банзан бетон", "banzan beton", "бетон банз", "beton banz", "банзны ул", "banznii ul", "цутгамал бетон", "tsutgamal beton", "барзгар бетон", "barzgar beton", "board form"]},
    "betonled": {"name": "Том бетон хавтан, заадсын LED", "info": "1200 мм өргөн бетон хавтан шалнаас тааз хүртэл, заадас бүрд босоо LED шугам", "at": (TV, ANY, BED), "min": 1800, "light": "led", "has": ("concrete", "led"),
                 "words": ["бетон led", "beton led", "бетон лед", "beton gereltei", "бетон гэрэлтэй", "гэрэлтэй бетон", "gereltei beton", "led бетон", "led beton"]},
}
TYPES.update(TW.types())          # ТВ ханын иж бүрдэл (v26.2): тавиур, тумбатай нь
NEW = ("ledline", "ledwood", "ledslat")      # v23.7-оос хойшхи зурагт ("new") өөрөө сонгогдоно; хуучин зургийн хана өөрчлөгдөхгүй
LAST = ("boardform", "betonled")      # v24.4-өөс хойшхи зурагт ("new": 2)
LAST_POOL = {"soft_loft": ("boardform", "betonled"), "neo_bar": ("betonled", "boardform"), "tech_gaming": ("betonled",), "trend_2026": ("boardform",), "green_office": ("boardform",), "velvet_lounge": ("boardform",)}
CODE = {k: f"ХЗ-{i}" for i, k in enumerate(TYPES, 1)}
SETS = dict(TW.RECIPES)           # түлхүүр: жор. Хэрэглэгчийн зургаас гаргасан нь add_set-ээр нэмэгдэнэ
MAT_MN = {"marble2": "хар судалтай цагаан гантиг", "graphite": "бараан МДФ хавтан", "lacquer": "будсан МДФ хавтан", "glass": "шилэн хаалга", "wood": "мод", "wood2": "бараан мод", "fabric": "даавуун зөөлөн хавтан", "leather": "арьсан зөөлөн хавтан", "marble": "гантиг", "stone": "чулуун хавтан", "metal": "металл зураас", "plaster": "чимэглэлийн шавардлага",
          "tint": "өнгөт будаг, гипсэн хавтан", "black": "хар металл", "bronze": "хүрэл толь", "moss": "хөвдөн", "brick": "тоосгон хавтанцар", "concrete": "бетон хавтан", "board": "банзан хэвний бетон гадаргуу", "paper": "гэрэлтэх цаасан хавтан"}

POOL = {    # хэв маягт зохих загварууд
    "scandinavian": ("curve", "float", "arch", "boiserie", "band", "shoji", "fluted", "blocks", "niche"), "warm_minimal": ("arch", "fluted", "float", "band", "wave", "layers", "halo", "curve"),
    "japandi": ("shoji", "float", "band", "halo", "arch", "fluted", "niche"), "organic_modern": ("arch", "wave", "halo", "curve", "layers", "fluted", "mossline"),
    "luxury_modern": ("marble_slat", "book", "channel", "mirrorpad", "geo", "layers", "quilt", "halo", "niche"), "modern_classic": ("boiserie", "channel", "book", "quilt", "mirrorpad", "fluted", "geo"),
    "mongolian": ("alkhan", "float", "band", "chevron", "halo", "niche"), "japanese": ("shoji", "float", "band", "halo", "blocks"), "hanok": ("shoji", "band", "float", "boiserie", "blocks"),
    "trend_2026": ("wave", "layers", "arch", "chevron", "channel", "geo", "halo", "fluted", "niche"), "soft_loft": ("brick", "concrete", "chevron", "blocks", "layers", "geo", "niche"),
    "tech_gaming": ("hex", "concrete", "geo", "layers", "wave"), "mid_century": ("chevron", "geo", "float", "blocks", "band", "niche", "curve"),
    "green_office": ("mossline", "float", "blocks", "fluted", "curve"), "earthy_cafe": ("brick", "arch", "mossline", "wave", "chevron", "curve"),
    "speakeasy": ("book", "geo", "chevron", "boiserie", "brick", "marble_slat"), "neo_bar": ("concrete", "hex", "wave", "geo", "book", "layers"), "velvet_lounge": ("halo", "wave", "book", "geo", "fluted", "arch"),
    "beige_boutique": ("fluted", "niche", "layers", "wave", "arch", "float"), "olive_salon": ("fluted", "wave", "arch", "curve", "channel"), "blush_beauty": ("arch", "channel", "curve", "wave", "fluted"),
    "clay_spa": ("arch", "wave", "halo", "layers", "fluted", "mossline"),
    "concrete": ("boardform", "betonled", "ledwood", "mossline", "ledslat"), "concrete_bar": ("betonled", "ledslat", "boardform", "brick", "ledwood", "chevron"),
}
NEW_POOL = {s: ("ledline", "ledwood", "ledslat") for s in ("trend_2026", "luxury_modern", "warm_minimal", "neo_bar", "tech_gaming", "beige_boutique")}
NEW_POOL.update({s: ("ledwood", "ledslat") for s in ("japandi", "mid_century", "soft_loft", "velvet_lounge", "green_office")}, **{s: ("ledline",) for s in ("scandinavian", "organic_modern", "olive_salon", "blush_beauty", "clay_spa", "modern_classic")})
ORDER = {"bedroom": 0, "living": 2, "reception": 0, "manager": 3, "meeting": 1, "dining": 0, "game": 1, "open": 2, "treat": 1, "relax": 2}
LIMIT = {"bedroom": 9, "living": 2, "reception": 1, "manager": 2, "meeting": 3, "dining": 2, "game": 2, "open": 1, "treat": 3, "relax": 1}      # давхарт хэдэн өрөөнд
ANCHOR = {"_bed": BED, "_tv": TV, "_screen": TV, "_front_desk": ANY, "_boss_set": ANY, "_backbar": BAR}
BARS = ("brick", "fluted", "chevron", "blocks", "geo", "concrete", "wave", "alkhan", "boardform")        # барын тавиурын ард: нимгэн, өөрийн тавиур, далд LED-гүй нь


def clean(value):
    """Хадгалсан сонголтоос зөвхөн таньдаг хэсэг; хоосон бол None."""
    if not isinstance(value, dict):
        return None
    try:
        v = max(0, int(value.get("v") or 0)) % 100000
    except (TypeError, ValueError):
        v = 0
    rooms = value.get("rooms") if isinstance(value.get("rooms"), dict) else {}
    out = {"v": v, "rooms": {k: t for k, t in rooms.items() if (k == "*" or k in ORDER) and (t == "none" or t in TYPES)}}
    if value.get("new"):
        out["new"] = 2 if value["new"] == 2 else 1
    if value.get("calm"):                                  # v28.3-аас хойшхи айлын зураг: модон загвар ихдээ нэг (choose)
        out["calm"] = 1
    for k in ("first", "no"):
        rows = [str(m)[:20] for m in value.get(k) or []] if isinstance(value.get(k), (list, tuple)) else []
        if rows:
            out[k] = list(dict.fromkeys(rows))[:12]
    return out


# ---------- Хана, байрлал ----------
def place(t, ceil):
    """Дэлгээс t дээр загвар тавих зурвас: {'x0','x1','z1','p','q','at'} эсвэл None. Хаалга, цонх, өндөр шүүгээг тойрно."""
    import jarvis_elev as EL
    import jarvis_plan
    w = t["wall"]
    if t["wet"] and zone_of(t) == t["zone"] or w["glass"] or ceil < 2250:
        return None
    hit = next(((n, a, b) for n, a, b, face in w["items"] if n in ANCHOR and (face or n in ("_screen", "_front_desk", "_boss_set"))), None)
    busy = [(a - 40, b + 40) for _, a, b in w["open"]] + [(a, b) for n, a, b, _ in w["items"] if n in EL.TALL or n in ("_counter", "_kitchen", "_fridge", "_vestibule")]
    free = [(a, b) for a, b in jarvis_plan._subtract(0, w["L"], busy) if b - a > 1200]
    every = free
    if hit:
        mid = (hit[1] + hit[2]) / 2
        free = [(a, b) for a, b in free if a <= mid <= b]
    if not free:
        return None
    a, b = max(free, key=lambda s: s[1] - s[0])
    p, q = (max(a, hit[1]), min(b, hit[2])) if hit else ((a + b) / 2 - 800, (a + b) / 2 + 800)
    if hit and q - p < 1500:                              # нарийн ор, ТВ: төв хэсэг нь хамгийн багадаа 1500
        c = (p + q) / 2
        p, q = max(a, c - 750), min(b, c + 750)
    if b - a > WIDE + 700:                                # урт хана: голоос хоёр тийш
        c = min(max((p + q) / 2, a + WIDE / 2), b - WIDE / 2)
        a, b = c - WIDE / 2, c + WIDE / 2
    c = {"x0": a, "x1": b, "z1": ceil, "p": p, "q": q, "at": ANCHOR[hit[0]] if hit else ANY}
    if c["at"] == TV and q - p >= TW.MIN:                 # иж бүрдлийн өндөр шүүгээ хаалганаас хол талдаа
        near = min((o[1:] for o in w["open"] if o[0] in jarvis_plan.DOORS), key=lambda o: min(abs(o[0] - q), abs(p - o[1])), default=None)
        c["door"] = None if not near else "right" if near[0] >= q - 1 else "left"
    if c["at"] == BAR:                                    # хаалгаар хуваагдсан ар тавиур: хоёр хэсэгт нь ижил загвар
        rest = [(max(e, s - 60), min(f, g + 60)) for n, s, g, _ in w["items"] if n == "_backbar" for e, f in every if e <= (s + g) / 2 <= f and not e <= (a + b) / 2 <= f]
        c["more"] = [(e, f) for e, f in rest if f - e > 600]
    return c


def zone_of(t):
    """Загварын бүс: зочны өрөөтэй нийлсэн гал тогооны ТВ-ийн хана нь зочны өрөөнийх (плита наахгүй)."""
    import jarvis_plan
    if t["zone"] == "kitchen" and "зочн" in jarvis_plan._f(t["room"]) and any(n == "_tv" and face for n, _, _, face in t["wall"]["items"]):
        return "living"
    return t["zone"]


def fits(key, c):
    v = TYPES[key]
    side = max(c["p"] - c["x0"], c["x1"] - c["q"])
    if key in SETS:                                       # иж бүрдлийн өргөн нь тумбаных
        return c["at"] == TV and c["q"] - c["p"] >= v["min"]
    if c["at"] == BAR:
        return key in BARS and c["x1"] - c["x0"] >= min(v["min"], 1800)
    return c["at"] in v["at"] and c["x1"] - c["x0"] >= v["min"] and not (key == "niche" and side < 420)


def pool_of(plan):
    """Хэв маягт зохих загварууд; шинэ зурагт босоо LED-тэй нь бусадтайгаа ээлжилж орно."""
    style = plan.get("style") if plan.get("style") in POOL else "scandinavian"
    pool = list(POOL[style])
    new = (clean(plan.get("wallart")) or {}).get("new")
    if new:
        for i, k in enumerate(NEW_POOL.get(style, ())):
            pool.insert(3 * i, k)
    if new == 2 and plan.get("purpose") not in ("house", "apartment", "dormitory", None):      # оффис, дэлгүүр, бар, лаунж
        for i, k in enumerate(LAST_POOL.get(style, ())):
            pool.insert(2 + 4 * i, k)
    return pool


def woody(key):
    """Нэр нь өөрөө модон загвар (ёлк, рейк, тор) эсвэл хэрэглэгчийн зургаас авсан жор: хавтан нь модон хээтэй л байна."""
    return key in SETS or bool(re.search("(?i)мод|рейк|торон", TYPES.get(key, {}).get("name", "")))


def options(plan, c, zone="", no=()):
    """Энэ хананд багтах загварууд: хэв маягт зохих нь түрүүнд."""
    pool, new = pool_of(plan), (clean(plan.get("wallart")) or {}).get("new")
    return [k for k in (*pool, *(k for k in TYPES if k not in pool and (new or k not in NEW) and (new == 2 or k not in LAST) and k not in SETS)) if fits(k, c) and not set(TYPES[k]["has"]) & set(no)]


def targets(plan, walls, ceil, done=()):
    """Загвар тавих ханууд: өрөө бүрээс нэг, [(дэлгээс, байрлал)]. Унтлагын өрөөнд орны толгой талын, зочны өрөөнд ТВ-ийн хана."""
    import jarvis_plan
    out = []
    for li in sorted({t["level"] for t in walls}):
        left = dict(LIMIT)
        for z in ORDER:
            rooms, more = {}, []
            for t in walls:
                if t["level"] != li or zone_of(t) != z or t.get("mat") or t["wall"].get("paper_own") or (li, t["idx"]) in done:
                    continue
                c = place(t, ceil)
                if not c or z in ("bedroom", "living") and c["at"] == ANY and any(n in ("_bed", "_tv") for q in walls if (q["level"], q["idx"]) == (li, t["idx"]) for n, *_ in q["wall"]["items"]):
                    continue
                key = (c["at"] != ANY or any(n in ("_front_desk", "_boss_set") for n, *_ in t["wall"]["items"]), not any(o[0] == "window" for o in t["wall"]["open"]), c["x1"] - c["x0"])
                if t["idx"] not in rooms or key > rooms[t["idx"]][0]:
                    more += [rooms[t["idx"]]] if t["idx"] in rooms else []
                    rooms[t["idx"]] = (key, t, c)
                else:
                    more.append((key, t, c))
            two = [v for v in more if v[0][2] > 2400] if z == "dining" and plan.get("purpose") in ("bar", "lounge", "cafe", "restaurant", *jarvis_plan.SHOPS) else []      # том заалд хоёр хана
            for _, t, c in sorted(rooms.values(), key=lambda v: (-v[0][0], -v[0][2])) + sorted(two, key=lambda v: -v[0][2]):
                if left[z]:
                    left[z] -= 1
                    out.append((t, c))
    return out


def choose(plan, walls, ceil, done=()):
    """Хана бүрт загвараа онооно: t["mat"], t["tag"], t["wall"]["design"]. Нэг зурагт аль болох давтагдахгүй."""
    own = clean(plan.get("wallart"))
    if not own:
        return []
    out, used, nth = [], set(), {}
    pool = pool_of(plan)
    for t, c in targets(plan, walls, ceil, done):
        z = zone_of(t)
        want = own["rooms"].get(z) or own["rooms"].get("*")
        if want == "none":
            continue
        keys = options(plan, c, z, own.get("no", ()))
        if want and fits(want, c):
            key = want
        else:
            keys = [k for k in keys if k in pool] or keys
            if own.get("calm") and plan.get("purpose") in ("house", "apartment", "dormitory", None) and (own["v"] % 2 == 0 or any(woody(k) for k in used)):
                keys = [k for k in keys if not woody(k)] or keys      # мод нь онцлох хэсэг: айлын тал хувьд огт үгүй, үлдсэнд нь нэг хананд л
            if z == "bedroom" and plan.get("papers"):      # обойтой унтлагын өрөөний орны ард: будаг, молдинг биш, тансаг хавтан
                keys = [k for k in keys if k not in ("curve", "boiserie", "brick", "concrete", "boardform")] or keys
            if not keys:
                continue
            n = own["v"] + ORDER[z] + nth.get(z, 0)
            turn = [keys[(n + i) % len(keys)] for i in range(len(keys))]
            key = next((k for k in turn if k not in used), turn[0])
        nth[z] = nth.get(z, 0) + 1
        used.add(key)
        t["mat"], t["tag"], t["wet"] = key, CODE[key], False
        t["wall"]["design"] = shape(key, dict(c, calm=own.get("calm")), own["v"])
        out.append(t)
    return out


# ---------- Хэлбэр ----------
class _Make:
    def __init__(self, c):
        self.c, self.parts, self.leds = c, [], []

    def box(self, m, u0, z0, u1, z1, d, base=0, along=None, bev=2, soft=False, var=0.0, flip=None):
        c = self.c
        u0, u1, z0, z1 = max(u0, c["x0"]), min(u1, c["x1"]), max(z0, BASE), min(z1, c["z1"])
        if u1 - u0 > 3 and z1 - z0 > 3:
            self.parts.append({"k": "box", "m": m, "r": (u0, z0, u1, z1), "b": base, "d": d, "along": along or ("z" if z1 - z0 >= u1 - u0 else "u"), "bev": bev, "soft": soft, "var": var, "flip": flip})

    def poly(self, m, pts, d, base=0, turn=0.0, var=0.0):
        c = self.c
        pts = _clip(pts, (c["x0"], BASE, c["x1"], c["z1"]))
        if len(pts) > 2 and _area(pts) > 200:
            self.parts.append({"k": "poly", "m": m, "p": pts, "b": base, "d": d, "turn": turn, "var": var})

    def bar(self, m, a, b, w, d, base=0):
        """Хоёр цэгийг холбосон w өргөнтэй зураас."""
        L = math.dist(a, b) or 1
        nx, ny = -(b[1] - a[1]) / L * w / 2, (b[0] - a[0]) / L * w / 2
        self.poly(m, [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], d, base)

    def relief(self, m, u0, z0, u1, z1, kind, d, step):
        self.parts.append({"k": "relief", "m": m, "r": (max(u0, self.c["x0"]), max(z0, BASE), min(u1, self.c["x1"]), min(z1, self.c["z1"])), "kind": kind, "b": 0, "d": d, "step": step})

    def ring(self, m, loop, w, d, base=0, close=True):
        """Битүү шугамын дагуух w өргөнтэй хүрээ."""
        rows = list(zip(loop, loop[1:] + loop[:1]))
        for a, b in rows if close else rows[:-1]:
            self.bar(m, a, b, w, d, base)

    def led(self, u0, z0, u1, z1, to, v=20):
        """Далд LED: (u0,z0)-(u1,z1) дагуу, to = (du, dz) чиглэлд ханыг гэрэлтүүлнэ."""
        c = self.c
        q = (min(max(u0, c["x0"]), c["x1"]), min(max(z0, BASE), c["z1"]), min(max(u1, c["x0"]), c["x1"]), min(max(z1, BASE), c["z1"]))
        if math.dist(q[:2], q[2:]) > 40:
            self.leds.append({"s": q, "to": to, "v": v})


def _area(p):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2


def _clip(pts, r):
    """Гүдгэр олон өнцөгтийг тэгш өнцөгтөөр хайчилна; бүхэлдээ дотор нь бол хэвээр (гүдгэр биш ч байж болно)."""
    if all(r[0] - 1 <= u <= r[2] + 1 and r[1] - 1 <= z <= r[3] + 1 for u, z in pts):
        return list(pts)
    for ax, lim, sg in ((0, r[0], 1), (0, r[2], -1), (1, r[1], 1), (1, r[3], -1)):
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            da, db = (a[ax] - lim) * sg, (b[ax] - lim) * sg
            if da >= 0:
                out.append(a)
            if da * db < 0:
                k = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
        pts = out
        if len(pts) < 3:
            return []
    return pts


def _arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def _cells(a, b, step):
    """a-b-г step-д ойролцоо тэнцүү хэсгүүдэд."""
    n = max(1, round((b - a) / step))
    return [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]


def _slats(M, a, b, z0, z1, m="wood", pitch=80, w=40, d=24):
    if b - a < 60:
        return
    M.box("black", a, z0, b, z1, 6, bev=0)
    for u0, u1 in _cells(a, b, pitch):
        c = (u0 + u1) / 2
        M.box(m, c - w / 2, z0, c + w / 2, z1, d, 6, "z", 2, var=0.12)


def _mix(i, j, v=0):
    """Тогтмол "санамсаргүй" 0-1: дахин зурахад ижил."""
    n = (i * 374761393 + j * 668265263 + v * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65536


def shape(key, c, v=0):
    """Загварын хэлбэр. Хаалгаар хуваагдсан хананд (c["more"]) хэсэг бүр өөрийн хэлбэртэй, нийлээд нэг загвар."""
    d = _shape(key, c, v)
    for a, b in c.get("more", ()):
        e = _shape(key, dict(c, x0=a, x1=b, p=a, q=b), v)
        d = dict(d, parts=d["parts"] + e["parts"], leds=d["leds"] + e["leds"], spans=spans(d) + [(a, b)], x0=min(d["x0"], a), x1=max(d["x1"], b), back=max(d["back"], e["back"]))
    return d


def spans(d):
    """Загварын эзэлсэн хэсгүүд ханын дагуу: [(эхлэл, төгсгөл)]."""
    return list(d.get("spans") or [(d["x0"], d["x1"])])


def _shape(key, c, v=0):
    """Нэг загвар: {'key','x0','x1','z1','parts','leds','light'}."""
    if key in SETS:
        c = dict(c, x0=c["p"], x1=c["q"])
    M = _Make(c)
    x0, x1, z0, z1, p, q = c["x0"], c["x1"], BASE, c["z1"], c["p"], c["q"]
    mid, W, H = (p + q) / 2, x1 - x0, z1 - z0
    tv, bed = c["at"] == TV, c["at"] == BED
    rnd = lambda i, j: _mix(i, j, v)
    flat = lambda a, e, b, f: tv and a < q - 60 and b > p + 60 and e < SCREEN[1] and f > SCREEN[0]
    if key in SETS:
        more = TW.shape(M, SETS[key], c.get("door"))
    elif key == "channel":
        top = min(1500, z1 - 700)
        for a, b in _cells(x0, x1, 190):
            M.box("fabric", a + 2, z0, b - 2, top, 55, soft=True, var=0.03)
        M.box("metal", x0, top, x1, top + 14, 60, along="u")
        M.box("plaster", x0, top + 14, x1, z1, 5, bev=0)
        M.led(x0 + 40, top + 22, x1 - 40, top + 22, (0, 1), 35)
    elif key == "quilt":
        a, b = max(x0, p - 420), min(x1, q + 420)
        cols, rows = _cells(a, b, 450), _cells(z0, z1, 450)
        for i, (u0, u1) in enumerate(cols):
            for s, t in rows:
                M.box("leather", u0 + 3, s + 3, u1 - 3, t - 3, 45, soft=True, var=0.03)
        for e, f in ((x0, a), (b, x1)):
            for u0, u1 in _cells(e, f, 600) if f - e > 60 else ():
                M.box("wood", u0 + 2, z0, u1 - 2, z1, 20, var=0.06)
        for u in (a, b):
            M.box("metal", u - 7, z0, u + 7, z1, 52, along="z")
    elif key == "arch":
        r = min((q - p) / 2 + 220, (W - 200) / 2, 1250)
        cc = min(max(mid, x0 + r + 60), x1 - r - 60)
        top = min(z1 - 220, z0 + 2500)
        s = max(z0 + 500, top - r)
        r = min(r, top - s)
        body = lambda k: [(cc - k, z0), (cc + k, z0)] + _arc(cc, s, k, 0, 180, 32)
        M.box("plaster", x0, z0, x1, z1, 5, bev=0)
        M.poly("tint", body(r), 18, 32)
        if v % 2:                                          # дотор нь жижиг нум
            M.poly("plaster", body(r - 170), 10, 50)
            M.ring("metal", body(r - 165)[1:] + body(r - 165)[:1], 10, 14, 50, False)
        else:
            M.ring("metal", body(r - 40)[1:] + body(r - 40)[:1], 8, 4, 50, False)
        edge = _arc(cc, s, r - 25, 0, 180, 12)
        for a, b in zip(edge, edge[1:]):
            m = ((a[0] + b[0]) / 2 - cc, (a[1] + b[1]) / 2 - s)
            n = math.hypot(*m)
            M.led(*a, *b, (m[0] / n, m[1] / n))
        for sg in (-1, 1):
            M.led(cc + sg * (r - 25), z0 + 40, cc + sg * (r - 25), s, (sg, 0))
    elif key == "halo":
        r = min(950, (W - 300) / 2, (z1 - 160 - 700) / 2)
        cz, cc = z1 - 160 - r, min(max(mid, x0 + r + 120), x1 - r - 120)
        M.box("plaster", x0, z0, x1, z1, 5, bev=0)
        M.poly(("marble", "wood", "stone")[v % 3], _arc(cc, cz, r, 0, 360, 72)[:-1], 18, 40)
        M.ring("metal", _arc(cc, cz, r + 90, 0, 360, 72)[:-1], 10, 14, 5)
        e = _arc(cc, cz, r - 30, 0, 360, 20)
        for a, b in zip(e, e[1:]):
            m = ((a[0] + b[0]) / 2 - cc, (a[1] + b[1]) / 2 - cz)
            n = math.hypot(*m)
            M.led(*a, *b, (m[0] / n, m[1] / n))
    elif key == "boiserie":
        M.box("tint", x0, z0, x1, z1, 5, bev=0)
        cols = [(p - 60, q + 60)] if p - 60 > x0 + 300 and q + 60 < x1 - 300 else [(x0, x1)] if W < 2600 else []
        if cols:
            cols = [s for s in _cells(x0, p - 60, 900)] * (p - 60 > x0 + 300) + cols + [s for s in _cells(q + 60, x1, 900)] * (q + 60 < x1 - 300)
        else:
            cols = _cells(x0, x1, 1100)

        def frame(a, s, b, t, w=34, d=22):
            for r in ((a, s, b, s + w), (a, t - w, b, t), (a, s + w, a + w, t - w), (b - w, s + w, b, t - w)):
                M.box("tint", *r, d, 5, bev=6)
        M.box("tint", x0, 900, x1, 940, 30, 5, "u", 6)
        for a, b in cols:
            a, b = a + 80, b - 80
            if b - a < 220:
                continue
            frame(a, z0 + 110, b, 820)
            frame(a, 1030, b, z1 - 130)
            if b - a > 420:
                frame(a + 70, 1100, b - 70, z1 - 200, 14, 12)
    elif key == "marble_slat":
        a, b = max(x0, p - 260), min(x1, q + 260)
        for i, (u0, u1) in enumerate(_cells(a, b, 1250)):
            M.box("marble", u0 + 1, z0, u1 - 1, z1, 16, 14, "z", 1, flip=i % 2)
        for e, f in ((x0, a), (b, x1)):
            _slats(M, e, f, z0, z1)
        for u, sg in ((a, -1), (b, 1)):
            if x0 + 60 < u < x1 - 60:
                M.box("metal", u - 5, z0, u + 5, z1, 42, along="z")
                M.led(u + sg * 12, z0 + 30, u + sg * 12, z1 - 30, (sg, 0), 36)
    elif key == "book":
        a, b = (x0 + 140, x1 - 140) if W > 2600 else (x0 + 80, x1 - 80)
        n = max(2, 2 * round((b - a) / 2400))
        for i in range(n):
            M.box("marble", a + (b - a) * i / n + 1, z0, a + (b - a) * (i + 1) / n - 1, z1, 16, 26, "z", 1, flip=i % 2)
        for u, e, sg in ((a, x0, -1), (b, x1, 1)):
            M.box("wood2", min(u, e), z0, max(u, e), z1, 12, along="z")
            M.box("metal", u - 6, z0, u + 6, z1, 48, along="z")
            M.led(u + sg * 14, z0 + 30, u + sg * 14, z1 - 30, (sg, 0))
    elif key == "fluted":
        s = [(x0, x1)]
        if tv:                                             # ТВ-ийн ард тэгш хавтан
            s = [(x0, p), (q, x1)]
            M.box("wood" if v % 2 else "stone", p, z0, q, z1, 22, var=0.0)
            for u in (p, q):
                M.box("metal", u - 5, z0, u + 5, z1, 34, along="z")
        for a, b in s:
            if b - a > 120:
                M.relief("tint", a, z0, b, z1, "flute", 26, (b - a) / max(1, round((b - a) / 60)))
        if bed:
            M.box("metal", x0, 1180, x1, 1192, 30, along="u")
    elif key == "wave":
        s = [(x0, x1)]
        if tv:
            s = [(x0, p - 100), (q + 100, x1)]
            M.box("wood", p - 100, z0, q + 100, z1, 22)
        for a, b in s:
            if b - a > 200:
                M.relief("tint", a, z0, b, z1, "wave", 40, 340)
    elif key == "geo":
        M.box("tint", x0, z0, x1, z1, 12, bev=0)
        P = lambda f, g: (x0 + W * f, z0 + H * g)
        sets = [[((0, .62), (.34, 1)), ((.17, .81), (.52, .3)), ((.52, .3), (1, .74)), ((.52, .3), (.62, 0)), ((.76, .52), (.6, 1)), ((0, .25), (.4, .475))],
                [((.2, 0), (.2, 1)), ((.2, .7), (.62, 1)), ((.2, .35), (.8, .78)), ((.8, 0), (.8, 1)), ((.8, .5), (1, .32)), ((0, .55), (.2, .35))],
                [((0, 0), (.5, .9)), ((1, 0), (.5, .9)), ((.5, .9), (.5, 1)), ((0, .5), (.28, 1)), ((1, .5), (.72, 1)), ((.25, .45), (0, .8)), ((.75, .45), (1, .8))]][v % 3]
        if v % 3 == 0:
            M.poly("wood", [P(.52, .3), P(1, .74), P(1, 0), P(.62, 0)], 10, 8)
        elif v % 3 == 1:
            M.poly("wood", [P(0, 0), P(.2, 0), P(.2, 1), P(0, 1)], 10, 8)
        else:
            M.poly("wood", [P(0, 0), P(1, 0), P(.5, .9)], 10, 8)
        for a, b in sets:
            M.bar("metal", P(*a), P(*b), 8, 6, 16)
    elif key == "chevron":
        M.box("black", x0, z0, x1, z1, 5, bev=0)
        cols, h = _cells(x0, x1, 520), 115
        for i, (a, b) in enumerate(cols):
            rise = (b - a) * (1 if i % 2 else -1)
            k = z0 - abs(rise) - h
            j = 0
            while k < z1 + abs(rise):
                M.poly("wood", [(a + 1, k + 2), (b - 1, k + 2 + rise), (b - 1, k + h - 2 + rise), (a + 1, k + h - 2)], 16, 5, math.degrees(math.atan2(rise, b - a)), 0.22 * (rnd(i, j) - 0.5))
                k, j = k + h, j + 1
    elif key == "blocks":
        M.box("black", x0, z0, x1, z1, 5, bev=0)
        for i, (a, b) in enumerate(_cells(x0, x1, 150)):
            for j, (s, t) in enumerate(_cells(z0, z1, 150)):
                M.box("wood" if rnd(i, j) < 0.75 else "wood2", a + 1, s + 1, b - 1, t - 1, 12 if flat(a, s, b, t) else 12 + 33 * rnd(i + 3, j), 5, "u" if (i + j) % 2 else "z", 2, var=0.3 * (rnd(j, i) - 0.5))
    elif key == "niche":
        a = p - 120 if p - 120 - x0 > 380 else x0
        b = q + 120 if x1 - q - 120 > 380 else x1
        for u0, u1 in _cells(a, b, 700):
            M.box("wood", u0 + 1.5, z0, u1 - 1.5, z1, 20, var=0.05)
        for e, f in ((x0, a), (b, x1)):
            if f - e < 60:
                continue
            f, e = min(f, e + 900) if e == b else f, e if e == b else max(e, f - 900)       # тавиур 900-аас урт бол унжина
            M.box("tint", e, z0, f, z1, 8, bev=0)
            for u in (e, f - 20):
                M.box("wood", u, z0, u + 20, z1, 220, along="z")
            rows = _cells(z0, z1, 480)
            for k, (s, _) in enumerate(rows):
                M.box("wood", e + 20, s, f - 20, s + 22, 218, along="u")
                if k:
                    M.led(e + 45, s - 5, f - 45, s - 5, (0, -1), 30)
            M.box("wood", e + 20, z1 - 22, f - 20, z1, 218, along="u")
    elif key == "float":
        g = 230 if W > 2800 else 140
        a, b, s, t = x0 + g, x1 - g, z0 + (60 if tv or bed else 180), z1 - 230
        M.box("plaster", x0, z0, x1, z1, 5, bev=0)
        m = "wood" if v % 3 else "stone"
        for u0, u1 in _cells(a, b, 900):
            M.box(m, u0 + 1.5, s, u1 - 1.5, t, 20, 40, var=0.05)
        M.led(a + 40, t - 25, b - 40, t - 25, (0, 1))
        M.led(a + 25, s + 40, a + 25, t - 40, (-1, 0))
        M.led(b - 25, s + 40, b - 25, t - 40, (1, 0))
        if not (tv or bed):
            M.led(a + 40, s + 25, b - 40, s + 25, (0, -1))
    elif key == "band":
        top = 1200
        for s, t in _cells(z0, top, 280):
            M.box("wood", x0, s + 2, x1, t - 2, 28, along="u", var=0.1)
        M.box("wood", x0, top, x1, top + 24, 100, along="u")
        M.box("plaster" if v % 2 else "tint", x0, top + 24, x1, z1, 5, bev=0)
        M.led(x0 + 40, top + 32, x1 - 40, top + 32, (0, 1), 30)
    elif key == "alkhan":
        M.box("wood", x0, z0, x1, z1, 14, bev=0)
        n = max(8, round((W - 300) / 210))                 # хээний нэгж 7 тор
        g = (W - 300) / (n * 7)
        a, b, t = x0 + 150, x1 - 150, z1 - 130
        unit = [((0, 0), (7, 0)), ((0, 0), (0, 5)), ((0, 5), (5, 5)), ((5, 5), (5, 2)), ((5, 2), (2, 2)), ((2, 2), (2, 3.4))]
        low = z0 + 130
        m = max(4, round((t - low) / (7 * g)))
        gz = (t - low) / (7 * m)
        sq = lambda u, w: M.box("metal", min(u[0], w[0]) - g * .22, min(u[1], w[1]) - g * .22, max(u[0], w[0]) + g * .22, max(u[1], w[1]) + g * .22, 10, 14, bev=1)
        for k in range(n):                                 # дээд, доод тууз
            for s, w in unit:
                f = lambda e, k=k: (a + g * (7 * k + e[0]), t - 5 * g + g * e[1])
                sq(f(s), f(w))
        sq((b, t - 5 * g), (b, t))
        for sg, u in ((1, a), (-1, b)):                    # босоо тууз
            for k in range(m - 1):
                f = lambda e, k=k: (u + sg * g * e[1], low + gz * (7 * k + e[0]))
                for s, w in unit:
                    sq(f(s), f(w))
        in0, in1 = a + 8 * g, b - 8 * g
        M.box("tint", in0, low, in1, t - 8 * g, 12, 10, bev=0)
        for r in ((in0, low, in1, low + 10), (in0, t - 8 * g - 10, in1, t - 8 * g), (in0, low, in0 + 10, t - 8 * g), (in1 - 10, low, in1, t - 8 * g)):
            M.box("metal", *r, 16, 10, bev=1)
    elif key == "mirrorpad":
        a, b = max(x0, p - 140), min(x1, q + 140)
        for u0, u1 in _cells(a, b, 560):
            for s, t in _cells(z0, z1, 620):
                M.box("fabric", u0 + 3, s + 3, u1 - 3, t - 3, 50, soft=True, var=0.03)
        for e, f, sg in ((x0, a, -1), (b, x1, 1)):
            if f - e < 80:
                continue
            n = min(420, f - e)
            r = (f - n, f) if sg < 0 else (e, e + n)
            for u0, u1 in _cells(*r, 210):
                M.box("bronze", u0 + 1, z0, u1 - 1, z1, 8, 6, bev=0)
            u = r[0] if sg < 0 else r[1]
            if abs(u - (x0 if sg < 0 else x1)) > 60:
                for u0, u1 in _cells(min(u, x0 if sg < 0 else x1), max(u, x0 if sg < 0 else x1), 600):
                    M.box("wood", u0 + 1.5, z0, u1 - 1.5, z1, 20, var=0.05)
                M.led(u + sg * 6, z0 + 30, u + sg * 6, z1 - 30, (-sg, 0), 24)
            M.box("metal", (a if sg < 0 else b) - 6, z0, (a if sg < 0 else b) + 6, z1, 56, along="z")
    elif key == "shoji":
        s = [(x0, x1)]
        if tv or bed and W > 3400:
            a, b = max(x0, p - 150), min(x1, q + 150)
            s = [(x0, a), (b, x1)]
            for u0, u1 in _cells(a, b, 700):
                M.box("wood", u0 + 1.5, z0, u1 - 1.5, z1, 20, var=0.05)
        for a, b in s:
            if b - a < 260:
                if b - a > 60:
                    M.box("wood", a, z0, b, z1, 20)
                continue
            for u0, u1 in _cells(a, b, 900):
                M.box("paper", u0 + 20, z0 + 20, u1 - 20, z1 - 20, 6, 16, bev=0)
                for r in ((u0, z0, u0 + 40, z1), (u1 - 40, z0, u1, z1), (u0 + 40, z0, u1 - 40, z0 + 50), (u0 + 40, z1 - 50, u1 - 40, z1)):
                    M.box("wood", *r, 45)
                for e, f in _cells(u0 + 40, u1 - 40, 270)[1:]:
                    M.box("wood", e - 8, z0 + 50, e + 8, z1 - 50, 14, 22, "z")
                for e, f in _cells(z0 + 50, z1 - 50, 380)[1:]:
                    M.box("wood", u0 + 40, e - 8, u1 - 40, e + 8, 14, 22, "u")
    elif key == "mossline":
        u, k = x0, 0
        while u < x1 - 5:
            w = min(x1 - u, 420 + 260 * rnd(k, 1))
            if x1 - u - w < 160:
                w = x1 - u
            M.box("wood", u, z0, u + w, z1, 24, var=0.08)
            u += w
            g = 110 + 70 * rnd(k, 2)
            if u + g < x1 - 100 and not (tv and u < q - 250 and u + g > p + 250):       # дэлгэцийн ард хөвдөн биш, мод
                M.relief("moss", u, z0, u + g, z1, "moss", 48, 60)
                u += g
            k += 1
    elif key == "brick":
        M.box("brick", x0, z0, x1, z1, 18, bev=0)
        if not tv and c["at"] != BAR:
            zz = 1750 if z1 > 2400 else 1650
            a, b = max(x0, mid - 900), min(x1, mid + 900)
            M.box("black", a, zz, b, zz + 12, 170, 18, "u", 1)
            M.box("black", a, zz + 12, b, zz + 60, 8, 18, "u", 1)
    elif key == "curve":
        n = 40
        f = lambda t: z0 + H * (0.52 + 0.17 * math.sin(math.pi * (1.35 * t + 0.35 * (v % 3))) - 0.05 * math.cos(5 * t))
        pts = [(x0 + W * k / n, f(k / n)) for k in range(n + 1)]
        for a, b in zip(pts, pts[1:]):
            M.poly("tint", [(a[0], z0), (b[0], z0), b, a], 7)
        r = min(330, W * 0.12)
        side = x0 + W * (0.8 if v % 2 else 0.2)
        cz = min(z1 - r - 160, f((side - x0) / W) + r + 260)
        if cz - r > f((side - x0) / W) + 40:
            M.poly("metal", _arc(side, cz, r, 0, 360, 48)[:-1], 9)
    elif key == "concrete":
        M.box("black", x0, z0, x1, z1, 5, bev=0)
        for i, (s, t) in enumerate(_cells(z0, z1, 640)):
            for j, (a, b) in enumerate(_cells(x0, x1, 1250)):
                M.box("concrete", a + 3, s + 3, b - 3, t - 3, 20, 5, "u", 1, var=0.16 * (rnd(i, j) - 0.5))
                for u in (a + 110, b - 110):
                    for e in (s + 110, t - 110):
                        M.poly("black", _arc(u, e, 14, 0, 360, 16)[:-1], 1, 25)
    elif key == "boardform":                               # банз бүр өөр зузаан, өнгөтэй; босоо залгаас нь зөрүүтэй
        M.box("concrete", x0, z0, x1, z1, 14, bev=0)
        for i, (s, t) in enumerate(_cells(z0, z1, 150)):
            cut = x0 + 600 + 1700 * rnd(i, 3)
            joints = [x0] + [u for u in (cut + 2400 * k for k in range(int(W / 2400) + 1)) if x0 + 200 < u < x1 - 200] + [x1]
            for j, (a, b) in enumerate(zip(joints, joints[1:])):
                M.box("board", a, s + 1, b, t - 1, 4 + 7 * rnd(i, j), 14, "u", 1, var=0.12 * (rnd(j, i) - 0.5))
    elif key == "betonled":
        M.box("black", x0, z0, x1, z1, 5, bev=0)
        n = max(2, round(W / 1200))
        w = (W - 24 * (n - 1)) / n
        for i in range(n):
            a = x0 + (w + 24) * i
            M.box("concrete", a, z0, a + w, z1, 22, 5, "z", 1, var=0.14 * (rnd(i, 1) - 0.5))
            for u in (a + 150, a + w - 150):
                for e in (z0 + 420, z0 + 1300, z0 + 2180):
                    if e < z1 - 60:
                        M.poly("black", _arc(u, e, 14, 0, 360, 16)[:-1], 1, 27)
            if i:
                M.led(a - 12, z0, a - 12, z1, (0, 0), 26)
    elif key == "hex":
        M.box("plaster", x0, z0, x1, z1, 5, bev=0)
        r = 190
        dx, dz = r * 1.5, r * math.sqrt(3)
        for i in range(int(W / dx) + 2):
            for j in range(int(H / dz) + 2):
                u, z = x0 + dx * i, z0 + dz * (j + 0.5 * (i % 2))
                edge = abs(z - (z0 + H / 2)) / H + 0.18 * rnd(i, j)     # дээд, доод захдаа сийрэгжинэ
                if edge > 0.5 or u - r < x0 or u + r > x1 or z - dz / 2 < z0 or z + dz / 2 > z1:
                    continue
                k = rnd(i + 2, j + 5)
                on = flat(u - r, z - r, u + r, z + r) or bed and z < 1100 and p - 100 < u < q + 100
                m = "paper" if k > 0.86 and not on else ("tint", "wood", "black", "tint")[int(k * 4) % 4]
                M.poly(m, _arc(u, z, r - 6, 0, 360, 6)[:-1], 14 if on else 14 + 26 * rnd(j, i), 5, 0.0, 0.05)
    elif key in NEW:
        g, dep = 9, 24                                     # ховилын хагас өргөн, хавтангийн зузаан
        side = [(a, b) for a, b in ((x0, p - 60), (q + 60, x1)) if b - a > 200] if tv or bed else [(x0, x1)]
        lines = []                                         # (u, доод, дээд)
        if key in ("ledslat", "ledwood") and c.get("calm") and len(side) == 2:      # ТВ, орны хоёр тал ижил: нэг нэг LED шугам, голоосоо тэнцүү зайд
            near = min(mid - x0, x1 - mid)
            far = max((q - p) / 2 + 60, near * 0.62)
            lines, side = [(mid - far, z0, z1), (mid + far, z0, z1)], []
        for i, (a, b) in enumerate(side):
            w = b - a
            if key == "ledslat":
                n = max(1, round(w / 560))
                lines += [(a + w * (k + 0.5) / n, z0, z1) for k in range(n)]
            elif key == "ledwood":
                n = max(1, round(w / 620))
                lines += [(a + w * k / n, z0, z1) for k in range(n + 1) if x0 + 80 < a + w * k / n < x1 - 80] or [(a + w / 2, z0, z1)]
            elif v % 3 == 0:                               # жигд алхам
                n = max(1, round(w / 750))
                lines += [(a + w * (k + 0.5) / n, z0, z1) for k in range(n)]
            elif v % 3 == 1:                               # хос шугам
                n = max(1, round(w / 1300))
                lines += [(a + w * (k + 0.5) / n + e, z0, z1) for k in range(n) for e in (-55, 55)]
            else:                                          # өөр өөр урттай
                n = max(2, round(w / 420))
                for k in range(n):
                    up = (k + i) % 2
                    lines.append((a + w * (k + 0.5) / n, z0 + (0 if up else H * (0.28 + 0.2 * rnd(k, i))), z1 - (H * (0.22 + 0.2 * rnd(i, k)) if up else 0)))
        lines = sorted(lines) or [(x0 + 100, z0, z1), (x1 - 100, z0, z1)]
        m = "wood" if key == "ledwood" else "wood2" if v % 2 else "wood"
        if key == "ledline":
            m = "tint" if v % 2 else "plaster"
        cut = [x0] + [u for u, *_ in lines] + [x1]
        for i, (a, b) in enumerate(zip(cut, cut[1:])):
            a, b = a + (g if i else 0), b - (g if i < len(cut) - 2 else 0)
            if key == "ledslat" and not ((tv or bed) and a < mid < b):
                _slats(M, a + 12, b - 12, z0, z1, m, 60, 34, dep - 6)
            else:
                M.box(m, a, z0, b, z1, dep, along="z", bev=0 if key == "ledline" else 2, var=0.05 if key == "ledwood" else 0.0)
        for u, s, t in lines:
            for e, f in ((z0, s), (t, z1)):                # богино шугамын дээд, доод битүү хэсэг
                if f - e > 5:
                    M.box(m, u - g, e, u + g, f, dep, along="z", bev=0)
            if key == "ledslat":
                for sg in (-1, 1):
                    M.box("metal", u + sg * g - 2, s, u + sg * g + 2, t, dep, along="z", bev=0)
            M.led(u, s + 4, u, t - 4, (0, 0), 16)
    elif key == "layers":
        M.box("plaster", x0, z0, x1, z1, 5, bev=0)
        a, b = (max(x0 + 60, p - 350), mid + 100) if v % 2 else (mid - 100, min(x1 - 60, q + 350))
        for i, (u0, u1) in enumerate(_cells(a, b, 1300)):
            M.box("stone", u0 + 1, z0, u1 - 1, z1, 18, 14, "z", 1)
        lo, hi = (650, 1750) if tv else (z0 + 60, 1350) if bed else (900, 1900)
        e, f = max(x0 + 100, p - 700), min(x1 - 100, q + 700)
        for s, t in _cells(lo, hi, 550):
            M.box("wood", e, s + 1.5, f, t - 1.5, 20, 52, "u", 2, var=0.05)
        M.led(e + 40, hi - 25, f - 40, hi - 25, (0, 1), 44)
        if not bed:
            M.led(e + 40, lo + 25, f - 40, lo + 25, (0, -1), 44)
        for u, sg in ((a, -1), (b, 1)):
            M.led(u + sg * 4, hi + 60, u + sg * 4, z1 - 40, (sg, 0), 12)
    half = TW.TV_W / 2 - 60 if key in SETS else (q - p) / 2 - 250
    back = max([s["b"] + s["d"] for s in M.parts if tv and _over(s, ((p + q) / 2 - half, SCREEN[0], (p + q) / 2 + half, SCREEN[1]))] or [0])
    return {"key": key, "x0": x0, "x1": x1, "z1": z1, "at": c["at"], "back": back, "parts": M.parts, "leds": M.leds, **(more if key in SETS else {})}


def _bounds(s):
    if s["k"] != "poly":
        return s["r"]
    us, zs = [e[0] for e in s["p"]], [e[1] for e in s["p"]]
    return min(us), min(zs), max(us), max(zs)


def _over(s, r):
    a = _bounds(s)
    return a[0] < r[2] and a[2] > r[0] and a[1] < r[3] and a[3] > r[1]


# ---------- Хэмжээ ----------
def area(d):
    """Загварын эзэлсэн талбай, мм² (плинтусаас тааз хүртэл)."""
    return sum(b - a for a, b in spans(d)) * (d["z1"] - BASE)


def led_m(d):
    """Далд LED-ийн нийт урт, м."""
    return sum(math.dist(s["s"][:2], s["s"][2:]) for s in d["leds"]) / 1000 if d else 0.0


def bill(d):
    """Загварын материал: [(нэр, тоо, нэгж)]. Нимгэн зураас метрээр, бусад нь м²-аар; ар дэвсгэрийг оруулахгүй."""
    m2, run, order = {}, {}, []
    for s in d["parts"]:
        m, r = s["m"], _bounds(s)
        if m == "black" and d["key"] not in ("brick", "hex") or s["k"] == "box" and s["b"] + s["d"] <= 8 and m == "plaster":
            continue
        if m not in order:
            order.append(m)
        if m == "metal" and d["key"] != "curve":
            run[m] = run.get(m, 0) + (max(math.dist(a, b) for a in s["p"] for b in s["p"]) if s["k"] == "poly" else max(r[2] - r[0], r[3] - r[1]))
        else:
            m2[m] = m2.get(m, 0) + (_area(s["p"]) if s["k"] == "poly" else (r[2] - r[0]) * (r[3] - r[1]))
    name = {**MAT_MN, **({"wood": d["deco"], "wood2": d["deco"] + ", бараан"} if d.get("deco") else {})}      # дэлгүүрээс сонгосон хавтан (jarvis_fronts)
    out = [(name[m], m2[m] / 1e6, "м²") if m in m2 else (name[m], run[m] / 1000, "м") for m in order]
    if d["leds"]:
        out.append(("шигтгэсэн LED профайл 2700K" if d["key"] in NEW else "далд LED 2700K", led_m(d), "м"))
    return [(n, round(q, 1), u) for n, q, u in out if q >= 0.05]


# ---------- Дэлгээс ----------
def draw(S, d, boxes, sc, lay=LAYER, led="I-LITE-COVE"):
    """Загварын хэсгүүдийг дэлгээс дээр зурна. boxes: тавилга, хаалга, бичгийн эзлэх хэсэг (дээгүүр нь зурахгүй)."""
    seen = set()

    def line(a, b, layer=lay):
        key = tuple(sorted(((round(a[0]), round(a[1])), (round(b[0]), round(b[1])))))
        if (layer, key) in seen or math.dist(a, b) < 2:
            return
        seen.add((layer, key))
        for p, q in _visible(a, b, boxes):
            S.line(layer, p, q)

    def loop(pts):
        for a, b in zip(pts, pts[1:] + pts[:1]):
            line(a, b)
    small = 45 if sc <= 50 else 90                         # үүнээс нарийн хэсгийг нэг шугамаар
    for s in d["parts"]:
        r = _bounds(s)
        if s["k"] == "relief":
            loop([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])])
            if s["kind"] == "flute":
                n = max(1, round((r[2] - r[0]) / (s["step"] * (1 if sc <= 50 else 3))))
                for k in range(1, n):
                    u = r[0] + (r[2] - r[0]) * k / n
                    line((u, r[1]), (u, r[3]))
            elif s["kind"] == "wave":
                for k in range(1, int((r[2] - r[0]) / 170) + 1):
                    u = r[0] + 170 * k
                    pts = [(min(max(u + _sway(z), r[0]), r[2]), z) for z in [r[1] + (r[3] - r[1]) * i / 24 for i in range(25)]]
                    for a, b in zip(pts, pts[1:]):
                        line(a, b)
            else:                                          # хөвдөн: сийрэг дугуй
                for k in range(int((r[3] - r[1]) / 170)):
                    c = ((r[0] + r[2]) / 2 + 25 * (-1) ** k, r[1] + 90 + 170 * k)
                    if not any(b[0] - 40 < c[0] < b[2] + 40 and b[1] - 40 < c[1] < b[3] + 40 for b in boxes):
                        S.circle(lay, c, 38)
        elif s["k"] == "poly":
            w = _area(s["p"]) / max(1.0, max(math.dist(a, b) for a in s["p"] for b in s["p"]))
            if s["m"] == "metal" and w < small and len(s["p"]) < 7:
                (a, b, c, e) = s["p"][:4] if len(s["p"]) > 3 else (*s["p"], s["p"][-1])
                line(((a[0] + e[0]) / 2, (a[1] + e[1]) / 2), ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2))
            elif d["key"] == "curve" and len(s["p"]) == 4:
                line(s["p"][2], s["p"][3])
            elif len(s["p"]) == 16:
                if sc <= 50 and not any(b[0] < s["p"][0][0] < b[2] and b[1] < s["p"][0][1] < b[3] for b in boxes):
                    S.circle(lay, (sum(e[0] for e in s["p"]) / 16, sum(e[1] for e in s["p"]) / 16), 14)
            else:
                loop(s["p"])
        elif min(r[2] - r[0], r[3] - r[1]) < small:
            if r[3] - r[1] > r[2] - r[0]:
                line(((r[0] + r[2]) / 2, r[1]), ((r[0] + r[2]) / 2, r[3]))
            else:
                line((r[0], (r[1] + r[3]) / 2), (r[2], (r[1] + r[3]) / 2))
        else:
            if s["m"] == "brick":                          # тоосгоны өрлөг: 2 эгнээ тутамд нэг шугам
                for k in range(1, int((r[3] - r[1]) / 150)):
                    line((r[0], r[1] + 150 * k), (r[2], r[1] + 150 * k))
                    for j in range(int((r[2] - r[0]) / 500) + 1):
                        u = r[0] + 500 * j + 250 * (k % 2)
                        if r[0] < u < r[2]:
                            line((u, r[1] + 150 * (k - 1)), (u, r[1] + 150 * k))
            loop([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])])
            if s["m"] == "marble":                         # судал; эргүүлсэн хавтанд толин тусгалаар
                w, h = r[2] - r[0], r[3] - r[1]
                for z, t in ((0.12, 0.0), (0.45, 0.3), (0.75, 0.6)):
                    f = [(i / 10, z + 0.35 * i / 10 + 0.035 * math.sin(i * 1.7 + 9 * t)) for i in range(11)]
                    pts = [(r[0] + w * (1 - e if s["flip"] else e), r[1] + h * g) for e, g in f if g < 1]
                    for a, b in zip(pts, pts[1:]):
                        line(a, b)
    for s in d["leds"]:
        line(s["s"][:2], s["s"][2:], led)


def _visible(a, b, boxes):
    """Хэрчмийг хайрцгуудын гадна талын хэсгүүдэд тасална."""
    import jarvis_plan
    L, busy = math.dist(a, b), []
    if L < 1:
        return []
    for x0, y0, x1, y1 in boxes:
        t0, t1 = 0.0, 1.0
        for i, lo, hi in ((0, x0, x1), (1, y0, y1)):
            d = b[i] - a[i]
            if abs(d) < 1e-9:
                if not lo < a[i] < hi:
                    t0, t1 = 1.0, 0.0
                    break
                continue
            u, v = sorted(((lo - a[i]) / d, (hi - a[i]) / d))
            t0, t1 = max(t0, u), min(t1, v)
        if t1 > t0:
            busy.append((t0 * L, t1 * L))
    at = lambda t: (a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L)
    return [(at(p), at(q)) for p, q in jarvis_plan._subtract(0, L, busy) if q - p > 1]


def _sway(z):
    return 70 * math.sin(z / 260) + 35 * math.sin(z / 110 + 1)


# ---------- Рендер ----------
def scene(d):
    """Рендерт өгөх хэсгүүд, метрээр (blender/jarvis_interior3d.py wall_design)."""
    m = lambda v: round(v / 1000.0, 4)
    out = {"key": d["key"], "x0": m(d["x0"]), "x1": m(d["x1"]), "z1": m(d["z1"]), "back": m(d["back"]), "parts": [], "leds": [[[m(e) for e in s["s"]], [round(e, 3) for e in s["to"]], m(s["v"])] for s in d["leds"]]}
    for s in d["parts"]:
        r = dict(s, b=m(s["b"]), d=m(s["d"]))
        if s["k"] == "poly":
            r["p"] = [[m(u), m(z)] for u, z in s["p"]]
        else:
            r["r"] = [m(e) for e in s["r"]]
        if "bev" in s:
            r["bev"] = m(s["bev"])
        if "step" in s:
            r["step"] = m(s["step"])
        if "wrap" in s:
            r["wrap"] = dict(s["wrap"], d=m(s["wrap"]["d"]))
        out["parts"].append(r)
    if d.get("cab"):                                      # ТВ ханын иж бүрдэл: тумба, тавиурын дотор
        k = d["cab"]
        out["cab"] = dict(k, x0=m(k["x0"]), x1=m(k["x1"]), h=m(k["h"]), free=[m(e) for e in k["free"]], n=TW.doors(k["x1"] - k["x0"]))
        out["show"] = [{"u": [m(e) for e in s["u"]], "z": [m(e) for e in s["z"]], "h": m(s["h"]), "v": m(s["v"])} for s in d["show"]]
    return out


def add_set(key, name, recipe, words=()):
    """Хэрэглэгчийн зургаас гаргасан ТВ ханын жорыг (jarvis_tvwall.clean) дугаартай загвар болгоно."""
    import jarvis_finish as FN
    TYPES[key], SETS[key] = TW.wall_type(name, recipe, words), recipe
    CODE.setdefault(key, f"ХЗ-{len(CODE) + 1}")
    FN.MATS[key] = {"code": CODE[key], "layer": LAYER, "short": name[0].lower() + name[1:], "name": name}
    FN.CODES[CODE[key]] = key


# ---------- Хувилбарын зураг ----------
TONE = {"wood": "wood", "fabric": "fabric", "leather": "seat", "metal": "metal", "plaster": "plaster"}
FIXED = {"marble2": "EFEFED", "graphite": "3A3B3E", "lacquer": "E6DECF", "glass": "C9D3D2", "marble": "E9E5DC", "stone": "9A8F80", "black": "242322", "bronze": "7A5C44", "moss": "55703A", "brick": "A9674B", "concrete": "9C9A95", "board": "A3A09A", "paper": "FFE9C4"}


def _mul(h, k):
    return tuple(max(0, min(255, round(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4))


def tint_of(pal):
    """Өнгөт хананы өнгө: цайвар өрөөнд даавуу, шавардлагын дундаж; бараан ханатай өрөөнд (бар, лаунж) тэр ханаас гүнзгий өнгө."""
    kind, wall = pal["wall"][:2]
    rgb = lambda h: [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    dark = kind in ("paint", "plaster", "concrete") and sum(rgb(wall)) < 459
    a, b, p, q = (pal["fabric"], wall, 0.2, 0.55) if dark else (pal["fabric"], pal["plaster"], 0.5, 0.5)
    return "".join(f"{round(x * p + y * q):02X}" for x, y in zip(rgb(a), rgb(b)))


def color(m, pal, k=1.0):
    if m == "wood2":
        return _mul(pal["wood"], 0.55 * k)
    return _mul(tint_of(pal) if m == "tint" else FIXED.get(m) or pal[TONE[m]], k)


def paint(d, pal, size=(760, 520), L=None, things=()):
    """Нэг загварын өнгөт дүрслэл (PIL зураг). things: урд талд нь зогсох тавилга [(төрөл, u0, u1)]."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    L = L or d["x1"] + d["x0"]
    q = 2
    W, H = size[0] * q, size[1] * q
    floor = int(H * 0.1)
    k = max(W / L, (H - floor) / d["z1"]) if W / L < 1.1 * (H - floor) / d["z1"] else (H - floor) / d["z1"]
    ox = (W - L * k) / 2
    X = lambda u, z: (ox + u * k, H - floor - z * k)
    im = Image.new("RGB", (W, H), _mul(pal["wall"][1], 0.93))
    dr = ImageDraw.Draw(im)
    dr.rectangle((0, H - floor, W, H), fill=_mul(pal["floor"][1], 0.9))
    rows = sorted(d["parts"], key=lambda s: s["b"] + s["d"])
    for s in rows:
        r, out = _bounds(s), s["b"] + s["d"]
        var = 1 + (s.get("var") or 0) * (0.5 if s["k"] == "poly" else ((r[0] * 7 + r[1] * 3) % 10) / 10 - 0.5)
        c = color(s["m"], pal, var)
        a, b = X(r[0], r[3]), X(r[2], r[1])
        if out > 9:                                        # ойролцоо сүүдэр
            o = min(14, out * k * 0.7) + 1
            dark = _mul("40382F", 1.0)
            if s["k"] == "poly":
                dr.polygon([(x + o, y + o) for x, y in (X(*e) for e in s["p"])], fill=dark) if _area(s["p"]) > 40000 and s["m"] != "wood" else None
            elif min(r[2] - r[0], r[3] - r[1]) > 200 and out > 30:
                dr.rectangle((a[0] + o, a[1] + o, b[0] + o, b[1] + o), fill=dark)
        if s["k"] == "poly":
            dr.polygon([X(*e) for e in s["p"]], fill=c, outline=_mul("%02X%02X%02X" % c, 0.8) if s["m"] not in ("tint", "metal") else None)
            continue
        if s["k"] == "relief":
            n = int(b[0] - a[0])
            for i in range(n + 1):
                u = (i / max(1, n)) * (r[2] - r[0])
                if s["kind"] == "flute":
                    f = 0.78 + 0.34 * math.sin(math.pi * ((u / s["step"]) % 1))
                    dr.line((a[0] + i, a[1], a[0] + i, b[1]), fill=_mul("%02X%02X%02X" % c, f))
            if s["kind"] == "wave":
                for y in range(int(a[1]), int(b[1]), 3):
                    z = (H - floor - y) / k
                    for x in range(int(a[0]), int(b[0]), 3):
                        f = 0.9 + 0.2 * math.sin(2 * math.pi * ((x - ox) / k - _sway(z)) / 340)
                        dr.rectangle((x, y, min(x + 2, b[0]), min(y + 2, b[1])), fill=_mul("%02X%02X%02X" % c, f))
            if s["kind"] == "moss":
                dr.rectangle((*a, *b), fill=_mul("%02X%02X%02X" % c, 0.7))
                for i in range(int((b[0] - a[0]) * (b[1] - a[1]) / 60)):
                    x, y = a[0] + (i * 7919 % 1000) / 1000 * (b[0] - a[0]), a[1] + (i * 104729 % 9973) / 9973 * (b[1] - a[1])
                    dr.ellipse((x - 5, y - 5, x + 5, y + 5), fill=_mul("%02X%02X%02X" % c, 0.75 + 0.5 * (i * 31 % 10) / 10))
            continue
        dr.rectangle((*a, *b), fill=c)
        if s["soft"]:                                      # дүүргэлттэй хавтан: ирмэг рүүгээ бараан
            e = min(12, (b[0] - a[0]) / 4)
            for i in range(int(e)):
                dr.rectangle((a[0] + i, a[1] + i, b[0] - i, b[1] - i), outline=_mul("%02X%02X%02X" % c, 0.72 + 0.3 * i / e))
        elif s["m"] == "marble2":                          # цагаан гантиг, бараан салаа судал
            w, h = b[0] - a[0], b[1] - a[1]
            for i in range(5):
                t, x, y = r[0] * 0.013 + i * 2.1, a[0] + w * ((i * 0.37 + r[0] * 0.0007) % 1), a[1]
                pts = []
                while y < b[1] and a[0] <= x <= b[0]:
                    pts.append((x, y))
                    x, y = x + w * 0.09 * math.sin(t + y * 0.021), y + h / 26
                if len(pts) > 1:
                    dr.line(pts, fill=(86, 88, 94), width=1 + i % 2)
        elif s["m"] == "marble":
            w, h = b[0] - a[0], b[1] - a[1]
            for z, t, g in ((0.1, 0.0, 3), (0.42, 0.3, 2), (0.7, 0.6, 3), (0.3, 0.8, 1)):
                f = [(i / 24, z + 0.4 * i / 24 + 0.03 * math.sin(i * 0.9 + 9 * t) + 0.012 * math.sin(i * 2.3)) for i in range(25)]
                pts = [(a[0] + w * (1 - e if s["flip"] else e), b[1] - h * y) for e, y in f if y < 1]
                dr.line(pts, fill=(168, 160, 148), width=g)
        elif s["m"] == "brick":
            dr.rectangle((*a, *b), fill=(150, 138, 126))
            for j in range(int((r[3] - r[1]) / 75) + 1):
                for i in range(-1, int((r[2] - r[0]) / 250) + 1):
                    p0 = X(max(r[0], r[0] + 250 * i + 125 * (j % 2)), min(r[3], r[1] + 75 * j + 66))
                    p1 = X(min(r[2], r[0] + 250 * i + 125 * (j % 2) + 241), r[1] + 75 * j)
                    if p1[0] > p0[0] and p1[1] > p0[1]:
                        dr.rectangle((*p0, *p1), fill=_mul(FIXED["brick"], 0.85 + 0.3 * _mix(i, j)))
        elif s["m"] in ("wood", "wood2") and b[0] - a[0] > 14 and b[1] - a[1] > 14:      # модны судал
            up = s["along"] == "z"
            n = int(((b[0] - a[0]) if up else (b[1] - a[1])) / 7)
            for i in range(1, n):
                t = i * 7 + (i * 37 % 5)
                f = _mul("%02X%02X%02X" % c, 0.93 + 0.1 * (i * 29 % 7) / 7)
                dr.line((a[0] + t, a[1], a[0] + t, b[1]) if up else (a[0], a[1] + t, b[0], a[1] + t), fill=f)
            dr.rectangle((*a, *b), outline=_mul("%02X%02X%02X" % c, 0.78))
        elif s["m"] in ("stone", "concrete", "board", "bronze") or s["m"] == "tint" and out > 9:
            dr.rectangle((*a, *b), outline=_mul("%02X%02X%02X" % c, 0.8))
    if d["leds"] or any(s["m"] == "paper" for s in rows):   # далд гэрэл: чиглэл рүүгээ сарнисан туяа
        f = 4
        g = Image.new("RGB", (W // f, H // f))
        gd = ImageDraw.Draw(g)
        top = max(s["b"] + s["d"] for s in rows)
        for s in d["leds"]:
            u0, z0, u1, z1 = s["s"]
            if s["to"] == (0, 0):                          # гадаргуутай тэгш шугам: хоёр тийш зөөлөн туяа
                a, b = X(u0, z0), X(u1, z1)
                for w, c in ((130, (50, 35, 16)), (70, (110, 78, 38)), (26, (215, 165, 95))):
                    gd.line((a[0] / f, a[1] / f, b[0] / f, b[1] / f), fill=c, width=max(1, int(w * k / f)))
                continue
            for i in range(10):
                t, e = i * 38, 1 - i / 10
                a, b = X(u0 + s["to"][0] * t, z0 + s["to"][1] * t), X(u1 + s["to"][0] * t, z1 + s["to"][1] * t)
                gd.line((a[0] / f, a[1] / f, b[0] / f, b[1] / f), fill=(int(190 * e * e), int(140 * e * e), int(78 * e * e)), width=max(2, int(42 * k / f)))
        for s in rows:
            if s["m"] == "paper":
                r = _bounds(s)
                a, b = X(r[0], r[3]), X(r[2], r[1])
                gd.rectangle((a[0] / f, a[1] / f, b[0] / f, b[1] / f), fill=(60, 44, 24))
        g = g.filter(ImageFilter.GaussianBlur(7)).resize((W, H), Image.BILINEAR)
        im = ImageChops.screen(im, g)
        dr = ImageDraw.Draw(im)
        for s in d["leds"]:
            if s["to"] == (0, 0):
                dr.line((*X(*s["s"][:2]), *X(*s["s"][2:])), fill=(255, 232, 190), width=max(3, int(18 * k)))
    white, soft = (240, 236, 228), _mul(pal["seat"], 1.15)
    for name, a, b in things:
        R = lambda u0, z0, u1, z1, c, r=6: dr.rounded_rectangle((*X(u0, z1), *X(u1, z0)), r, fill=c)
        if name == BED:
            R(a, 80, b, 1000, _mul(pal["fabric"], 0.8), 16)
            R(a, 0, b, 320, color("wood", pal, 0.9))
            R(a - 25, 200, b + 25, 560, white, 26)
            for i in (0, 1):
                w = (b - a) / 2
                R(a + w * i + 50, 520, a + w * (i + 1) - 50, 800, (250, 248, 243), 24)
            R(a - 30, 150, b + 30, 420, soft, 22)
            for u in (a - 560, b + 90):
                if u > 60 and u + 470 < L - 60:
                    R(u, 60, u + 470, 500, color("wood", pal, 0.8))
                    R(u + 200, 500, u + 270, 640, color("metal", pal))
                    R(u + 130, 640, u + 340, 840, (255, 240, 212), 12)
        elif name == TV and d.get("cab"):
            cab, x0, x1 = d["cab"], d["x0"], d["x1"]
            tone = {"cream": "lacquer", "wood": "wood", "dark": "graphite", "tint": "tint", "marble": "marble"}
            low = {"float": 170, "plinth": 70, "floor": 60}[cab["base"]]
            if cab["base"] != "float":
                R(x0 + 30, 0, x1 - 30, low, (30, 29, 28), 0)
            R(x0, low, x1, 450, color(tone[cab["body"]], pal, 0.9), 0)
            n = TW.doors(x1 - x0)
            for i in range(n):
                R(x0 + 20 + (x1 - x0 - 40) * i / n + 4, low + 12, x0 + 20 + (x1 - x0 - 40) * (i + 1) / n - 4, 415, color(tone[cab["front"]], pal), 0)
            R(x0, 420, x1, 450, color(tone[cab["top"]], pal), 0)
            c = (x0 + x1) / 2
            R(c - TW.TV_W / 2, TW.TV_Z[0], c + TW.TV_W / 2, TW.TV_Z[1], (18, 18, 20), 5)
            R(c - TW.TV_W / 2 + 12, TW.TV_Z[0] + 12, c + TW.TV_W / 2 - 12, TW.TV_Z[1] - 12, (34, 40, 50), 3)
        elif name == TV:
            R(a, 60, b, 450, color("wood", pal, 0.78))
            R(a + (b - a) * 0.15, 800, b - (b - a) * 0.15, 1500, (18, 18, 20), 5)
            R(a + (b - a) * 0.15 + 10, 812, b - (b - a) * 0.15 - 10, 1488, (34, 40, 50), 3)
    return im.resize(size, Image.LANCZOS)


def sample(key, at=None, v=1):
    """Каталогт зориулсан жишээ хана 4.4x2.7 м."""
    at = at or TYPES[key]["at"][0]
    mid, half = 2200, 1700 if key in SETS else {BED: 800, TV: 900, ANY: 800}[at]
    c = {"x0": 0, "x1": 4400, "z1": 2700, "p": mid - half, "q": mid + half, "at": at}
    return shape(key, c, v), [(at, mid - half, mid + half)] if at != ANY else []


LOOK = {k: next((s for s in ("luxury_modern", "modern_classic", "mongolian", "japandi", "soft_loft", "tech_gaming", "green_office", "organic_modern", "mid_century", "scandinavian") if k in POOL[s]), "japandi") for k in TYPES}
LOOK.update({k: v["styles"][0] for k, v in SETS.items()})


def picture(path, keys=None, at=None, style=None, cols=4):
    """Загваруудын дугаартай каталог (PNG)."""
    from PIL import Image, ImageDraw
    import jarvis_acadpro as PR
    import jarvis_render3d as R3
    keys = [k for k in (keys or TYPES)]
    cw, ch, head, pad = 760, 520, 62, 26
    rows = math.ceil(len(keys) / cols)
    im = Image.new("RGB", (cols * (cw + pad) + pad, rows * (ch + head + pad) + pad), (250, 248, 244))
    dr = ImageDraw.Draw(im)
    for i, k in enumerate(keys):
        x, y = pad + (i % cols) * (cw + pad), pad + (i // cols) * (ch + head + pad)
        d, things = sample(k, at if at in TYPES[k]["at"] else None)
        im.paste(paint(d, R3.PALETTE.get(style or LOOK.get(k), R3.PALETTE["scandinavian"]), (cw, ch), 4400, things), (x, y + head))
        n = str(list(TYPES).index(k) + 1)
        dr.rounded_rectangle((x, y + 6, x + 54, y + head - 8), 8, fill=(40, 38, 36))
        dr.text((x + 27, y + 30), n, font=PR._font(28), fill=(255, 255, 255), anchor="mm")
        dr.text((x + 66, y + 30), TYPES[k]["name"], font=PR._font(28 if len(TYPES[k]["name"]) < 36 else 25), fill=(40, 38, 36), anchor="lm")
    im.save(path)
    return path


# ---------- Хүсэлт ----------
WALL = ["хана", "ханы", "ханад", "hana", "hani", "стен", "sten", "wall"]
BEHIND = {BED: ["орны ар", "ornii ar", "орны ард", "ornii ard", "ornii ariin", "орны арын", "орны толгой", "ornii tolgoi", "толгойн хана", "tolgoin hana"], TV: ["tv", "тв", "телевиз", "televiz", "зурагт!", "zuragt!", "зурагтын", "zuragtiin", "зурагтны", "zuragtnii"]}
SHOW = ["хувилбар", "huvilbar", "загвар", "zagvar", "сан!", "san!", "сангаа", "sangaa", "төрөл", "turul", "torol", "жагсаалт", "jagsaalt", "сонголт", "songolt", "ямар", "yamar", "дизайн", "dizain", "design", "заслын", "zasliin", "zaslyn", "zaslin"]
SEE = ["харуул", "haruul", "үз", "uzuul", "uzii", "uzi", "гарга", "garga", "жагсаа", "jagsaa", "байна", "baina", "bn!"]
SET = ["болго", "bolgo", "соль", "soli", "сонго", "songo", "тавь", "tavi", "оруул", "oruul", "хий", "hii", "нэм", "nem", "авъя", "avya", "авья", "зур", "zur", "суулга", "suulga", "шигтгэ", "shigtge"]
NEXT = ["өөр", "uur", "oor!", "өөрөөр", "ondoo", "өөрчил", "uurchil", "oorchil", "дараагийн", "daraagiin"]
DROP = ["хас", "has!", "hasaj", "hasah", "hasaad", "устга", "ustga", "арилга", "arilga", "болиул", "boliul"]
COLOR = ["будаг", "budag", "будг", "budg", "өнгө!", "ongo!", "ungu!", "өнгийг", "ungiig", "ongiig", "өнгөтэй", "ongotoi", "ungutei"]
ROOMS = {"living": ["зочны", "zochnii", "zochny"], "bedroom": ["унтлаг", "untlag", "хүүхд", "huuhd"], "dining": ["заал", "zaal", "барын", "bariin", "лаунж", "launj", "lounge", "кафе", "kafe", "cafe"], "meeting": ["хурл", "hurl", "hural"],
         "reception": ["хүлээн авах", "huleen avah", "ресепш", "resepsh"], "manager": ["захирл", "zahirl", "ажлын өрөө", "ajliin uruu", "ajliin oroo"], "game": ["тоглоом", "togloom"]}


def named_type(c, has):
    """Нэрлэсэн загвар: "хагас дугуй" (гофр) нь "дугуй"-гаас, "давхарласан" нь бусдаас түрүүнд."""
    return next((k for k in (*SETS, "betonled", "boardform", "ledwood", "ledslat", "ledline", "fluted", "marble_slat", "quilt", "channel", *TYPES) if has(TYPES[k]["words"])), None)


def request(c, has, shown=()):
    """Ханын загварын хүсэлт: {'do': 'show'|'set'|'next'|'drop', 'key', 'rooms', 'at'}, үгүй бол None. shown: сүүлд харуулсан загваруудын дараалал."""
    if re.search(r"\d\s*[*xх]\s*\d", c):                   # хэмжээтэй бол шинэ зургийн хүсэлт
        return None
    at = next((k for k, ws in BEHIND.items() if has(ws)), None)
    m = re.search(r"\b(\d{1,2})\s*-?\s*(?:р|r|ыг|ийг|iig|yg|дугаар|dugaar)\b(?!\s*(?:давхар|давхр|davhar|davhr|өрөө|uruu|oroo))", c)
    short = bool(shown) and len(c.split()) <= 4 and m and has(["сонго", "songo", "авъя", "avya", "авья", "тавь", "tavi"])
    if not has(WALL) and not short and not (at and (has(SHOW + ["засал", "zasal"]) or named_type(c, has) and has(SET))):
        return None
    if has(COLOR) and not has(["загвар", "zagvar", "хоёр өнг", "hoyor ong", "hoyor ung"]) or has(["гадна", "gadna", "фасад", "fasad"]):       # будгийн өнгө нь jarvis_wallpaint-ийнх
        return None
    rooms = [z for z, ws in ROOMS.items() if has(ws)] or ({BED: ["bedroom"], TV: ["living"]}[at] if at else [])
    if not rooms and has(["бүх", "buh", "bugd"]):
        rooms = ["*"]
    out = lambda do, key=None: {"do": do, "key": key, "rooms": rooms, "at": at}
    key = named_type(c, has)
    style = has(["загвар", "zagvar", "дизайн", "dizain", "design", "заслыг", "zasliig"])
    if has(DROP) and style:
        return out("drop")
    if m and has(SET) and (style or short or has(["сонго", "songo"])) and 1 <= int(m.group(1)) <= len(TYPES):
        return out("set", list(TYPES)[int(m.group(1)) - 1])
    if key and has(SET):
        return out("set", key)
    if has(NEXT) and has(SET + NEXT[4:]) and (style or at):
        return out("next")
    if has(SHOW) and has(SEE) or has(["хувилбар", "huvilbar"]):
        return out("show")
    return None


def named(c, has):
    """Шинэ зургийн хүсэлтэд нэрлэсэн загвар ("12x10 baishin zur, untlagiin uruu numan hanatai"): {'key','rooms'} эсвэл None. Хана гэдэг үгтэй ижил
    хэсэгт байгааг л авна: "нуман хаалга", "дугуй ширээ" хана биш."""
    for part in re.split(r"[,.;]|\bба\b|\bbolon\b|\bболон\b", c):
        hit = [m.start() for w in ("хана", "hana", "ханы", "hani") for m in re.finditer(r"\b" + w, part)]
        if hit:
            near = " ".join(part[:min(hit)].split()[-3:]) + " " + part[min(hit):]
            local = lambda ws, s=near: any(w.rstrip("!") in s for w in ws)
            key = named_type(near, local)
            if key:
                whole = lambda ws, s=part: any(w.rstrip("!") in s for w in ws)
                return {"do": "set", "key": key, "rooms": [z for z, ws in ROOMS.items() if whole(ws)], "at": None}
    return None


def assign(plan, want, walls, ceil):
    """Хүсэлтийг тусгасан (шинэ сонголт, тайлбар). Болохгүй бол (None, шалтгаан). walls: jarvis_elev.collect."""
    old = clean(plan.get("wallart")) or {"v": 0, "rooms": {}}
    new = dict(old, rooms=dict(old["rooms"]))
    bare = [dict(t, mat=None) for t in walls]
    there = [(t, c) for t, c in targets(plan, bare, ceil) if not want["rooms"] or "*" in want["rooms"] or zone_of(t) in want["rooms"]]
    if not there:
        return None, "Энэ зурагт загвар тавих тохиромжтой хана (хаалга, цонх, өндөр шүүгээгүй хэсэг нь 1.5 м-ээс урт) олдсонгүй."
    if want["do"] == "drop":
        for z in {zone_of(t) for t, _ in there}:
            new["rooms"][z] = "none"
        return new, ""
    if want["do"] == "next":
        plan, new = dict(plan, wallart=dict(old, new=2)), dict(new, new=2)
        now = {zone_of(t): t["mat"] for t in walls if t.get("mat") in TYPES}
        if want["rooms"] and "*" not in want["rooms"]:
            for z in want["rooms"]:
                c = next((c for t, c in there if zone_of(t) == z), None)
                keys = options(plan, c, z, old.get("no", ())) if c else []
                pool = [k for k in keys if k in pool_of(plan)] or keys
                if pool:
                    new["rooms"][z] = pool[(pool.index(now[z]) + 1) % len(pool)] if now.get(z) in pool else pool[0]
        else:
            new["rooms"], new["v"] = {}, old["v"] + 1
        return new, ""
    key = want["key"]
    if key in SETS and not any(fits(key, c) for _, c in there):      # тумбыг нь уртасгаж дахин байрлуулна
        import jarvis_elev as EL
        import jarvis_light as LT
        wide = dict(plan, wallart=dict(new, rooms=dict(new["rooms"], living=key)))
        bare = [dict(t, mat=None) for t in EL.collect(wide, LT.furniture_fn(wide))]
        there = [(t, c) for t, c in targets(wide, bare, ceil) if zone_of(t) == "living"] or there
    ok = [(t, c) for t, c in there if fits(key, c)]
    if not ok:
        v, c = TYPES[key], there[0][1]
        why = f"зочны өрөөний ТВ-ийн хананд {v['min'] / 1000:.1f} м сул зай хэрэгтэй" if key in SETS else f"хамгийн багадаа {v['min'] / 1000:.1f} м сул хана хэрэгтэй" if c["at"] in v["at"] and c["x1"] - c["x0"] < v["min"] else \
            {(BED,): "зөвхөн орны ар талын хананд зориулсан", (TV,): "зөвхөн ТВ-ийн хананд зориулсан, хажуудаа 420 мм зай хэрэгтэй"}.get(v["at"], "энэ өрөөнд тохирохгүй")
        good = ", ".join(f"{list(TYPES).index(k) + 1}. {TYPES[k]['name']}" for k in options(plan, c)[:4])
        return None, f"\"{v['name']}\" загвар {why}." + (f" Энд тохирох нь: {good}." if good else "")
    zones = {zone_of(t) for t, _ in ok}
    if not want["rooms"]:                                  # өрөө нэрлээгүй: загварын үндсэн газар
        first = {BED: ("bedroom",), TV: ("living", "meeting")}.get(TYPES[key]["at"][0], ("living", "reception", "dining"))
        zones = {next((z for z in (*first, *ORDER) if z in zones), None)}
    for z in zones:
        new["rooms"][z] = key
    return new, ""


def listing(now=None, at=None):
    """Дугаартай жагсаалт. now: {загвар: [өрөө]} одоо зурагт байгаа нь."""
    where = {BED: "орны ар", TV: "ТВ-ийн хана", ANY: "бусад хана"}
    return "\n".join(f"{i}. {v['name']}: {v['info']} ({', '.join(where[a] for a in v['at'])})" + (f" ← одоо: {', '.join(now[k])}" if now and k in now else "")
                     for i, (k, v) in enumerate(TYPES.items(), 1) if not at or at in v["at"])


def report(walls):
    """Зурсан загварууд, материалын хэмжээтэй нь."""
    return [f"{t['room']}: {TYPES[t['mat']]['name']} ({t['tag']}, дэлгээс {t['n']:02d}); " + ", ".join(f"{n} {q:g} {u}" for n, q, u in bill(t["wall"]["design"])) for t in walls if t.get("mat") in TYPES]
