"""JARVIS: таазны загварын сан. Өрөөний хэмжээ, хэв маягт тохирох загварыг сонгож, хэлбэр, далд гэрэл, гэрлийн байрыг тооцно.

plan["ceilings"] = {"v": тоо, "rooms": {бүс эсвэл "*": загвар}}. v нь зураг бүрт өөр: ижил хэмжээтэй байшинд ч өөр тааз гарна. Хэрэглэгч
нэрлэсэн загвар "rooms"-д орж, автомат сонголтоос давуу. "ceilings"-гүй хуучин зураг урьдын адил, хана дагуу далд ховилтой.
Хамгийн доод түвшин нь үргэлж таазны цэвэр өндөр (jarvis_elev.ceiling_z): шат, хөндий нь түүнээс дээш RISE мм. Тиймээс цэвэр өндөр,
дэлгээс, шүүгээ загвараас хамаарч өөрчлөгдөхгүй. "mag": {бүс: {"mods", "white", "wall"}} нь соронзон замын модуль, өнгө, хана руу буух эсэх,
дутуу нь өөрөө сонгогдоно. "raw": 1 бол оффис, дэлгүүр, бар, лаунжид ил бетон тааз ч ээлжилж орно (v24.4-өөс). "mods": 1 тэмдэггүй хуучин зургийн зам зөвхөн СЗ чиглүүлэгчтэй хэвээр. Таазны план, огтлол, рендер гурвуулаа shape()-ийн нэг үр дүнг зурна. Хэмжээ мм.
"""
import math
import re

RISE = 150                       # шаталсан хэсгийн өндөр (хучилт хүртэл 300 мм зайтай)
DEEP = 280                       # ил бетон тааз цэвэр өндрөөс дээш: гипсгүй тул хучилтын доод тал хүртэл
LIP = 60                         # LED-ийг нуух хаалтын өндөр
BACK = 150                       # LED-ийн хөндийн гүн: гэрэл ирмэгээс 100 мм-т
LED = 100
SLAT, PITCH, SLAT_H = 40, 120, 60    # рейкний өргөн, алхам, өндөр
CLEAR = 150                      # гэрлийн төвөөс таазны ирмэг хүртэлх хамгийн бага зай

TYPES = {   # түлхүүр: нэр, тайлбар, хамгийн бага (богино, урт) тал, таних үгс
    "slot": {"name": "Хана дагуу далд ховил", "info": "тэгш гипсэн тааз, ханын дагуу 150 мм ховилд LED", "min": (900, 900),
             "words": ["далд ховил", "dald hovil", "ховилтой", "hoviltoi", "тэгш тааз", "tegsh taaz", "энгийн тааз", "engiin taaz"]},
    "tray": {"name": "Шаталсан тааз, тойрсон далд гэрэл", "info": "захын тууз нам, дунд нь 150 мм өндөр, ирмэгээр нь LED", "min": (2400, 2400),
             "words": ["шаталсан", "shatalsan", "шаттай тааз", "shattai taaz", "түвшинтэй", "tuvshintei"]},
    "soft": {"name": "Шаталсан тааз, дугуй булантай", "info": "шаталсан тааз, булангууд нь дугуй, далд LED", "min": (2600, 2600),
             "words": ["дугуй булан", "dugui bulan", "муруй", "murui", "зөөлөн булан", "zuulun bulan"]},
    "ring": {"name": "Дугуй шаталсан тааз", "info": "голдоо дугуй хонхор, тойрсон далд LED", "min": (2800, 2800),
             "words": ["дугуй", "dugui", "тойрог", "toirog", "цагираг", "tsagirag", "circle"]},
    "island": {"name": "Хөвөгч арал тааз", "info": "голын хавтан ханаас тасархай, захаар нь дээш туссан LED", "min": (2600, 2600),
               "words": ["хөвөгч", "huvugch", "hovogch", "арал", "aral", "floating"]},
    "lines": {"name": "Шугаман LED зураас", "info": "гипсэнд суулгасан зэрэгцээ LED профайл", "min": (1100, 1800),
              "words": ["шугаман", "shugaman", "зураас", "zuraas", "профайл", "profail", "linear"]},
    "frame": {"name": "Гэрэлт хүрээ", "info": "гипсэнд суулгасан тэгш өнцөгт LED хүрээ, дотор нь цэгэн гэрэл", "min": (2400, 2600),
              "words": ["хүрээ", "huree", "дөрвөлжин гэрэл", "durvuljin gerel", "рамтай", "ramtai"]},
    "slats": {"name": "Модон рейктэй тааз", "info": "40x60 рейк 120 мм алхамтай, хооронд нь шугаман LED", "min": (1100, 1800),
              "words": ["рейк", "reik", "модон тааз", "modon taaz", "модтой", "modtoi", "slat"]},
    "coffer": {"name": "Кессон тааз", "info": "нуруугаар хуваасан нүднүүд, нүд бүрийн голд гэрэл", "min": (2800, 2800),
               "words": ["кессон", "kesson", "нүдтэй", "nudtei", "coffer"]},
    "track": {"name": "Соронзон замтай тааз", "info": "таазанд суулгасан хар, цагаан зам, зөөдөг модулиуд", "min": (2200, 2400),
              "words": ["соронзон", "soronzon", "magnet", "магнит"]},
    "concrete": {"name": "Ил бетон тааз, ил хоолой", "info": "ил бетон хучилт, ил агаарын хоолой, кабелийн тавиур, дүүжин хар зам", "min": (1100, 1800),
                 "words": ["бетон", "beton", "concrete", "ил хоолой", "il hooloi", "задгай тааз", "zadgai taaz", "индастриал", "industrial", "industri"]},
    "raft": {"name": "Ил бетон тааз, хөвөгч хавтан", "info": "ил бетон хучилтын доор хөвөгч хавтангууд, захаар нь далд LED", "min": (2600, 2600),
             "words": ["бетон хөвөгч", "beton huvugch", "beton hovogch", "хөвөгч бетон", "бетон арал", "beton aral"]},
}
RAW = ("concrete", "raft")       # гипсэн таазгүй, хучилт нь ил
RAW_POOL = {     # оффис, дэлгүүр, бар, лаунжид ("raw" зураг) өөр хэв маягт ч ээлжилж орох нь
    "soft_loft": ("concrete", "raft"), "neo_bar": ("concrete", "raft"), "tech_gaming": ("concrete",), "trend_2026": ("raft",), "green_office": ("raft",),
    "beige_boutique": ("raft",), "velvet_lounge": ("raft",)}
HOMES = ("house", "apartment", "dormitory", None)
MODS = {     # соронзон замын модуль: код, товч нэр, урт (зам дагуу), Вт, лм, гэрлийн жагсаалтын нэр
    "spot": ("СЗ", "чиглүүлэгч", 60, 12, 1000, "Соронзон замын чиглүүлэгч 36°, 3000K, CRI 90+"),
    "line": ("СЗ-1", "урт шугаман гэрэл", 600, 12, 1000, "Соронзон замын шугаман гэрэл 600 мм, 3000K, CRI 90+"),
    "grille": ("СЗ-2", "олон нүдтэй grille", 280, 10, 800, "Соронзон замын 10 нүдтэй grille 280 мм, 36°, 3000K, UGR<16"),
    "pend": ("СЗ-3", "унжсан модуль", 60, 7, 500, "Соронзон замын унжсан модуль Ø45, 3000K"),
}
KIND = {v[0]: k for k, v in MODS.items()}
MIXES = (("line", "spot"), ("grille", "spot"), ("line", "grille"), ("spot", "pend"), ("line", "spot", "grille"), ("grille", "pend"))
PRESETS = {   # "soronzon zam haruul"-ын хувилбарууд
    "m1": {"name": "Урт шугаман гэрэлтэй", "mods": ["line"], "white": False, "wall": False}, "m2": {"name": "Олон нүдтэй grille", "mods": ["grille"], "white": False, "wall": False},
    "m3": {"name": "Унжсан модуль, чиглүүлэгч", "mods": ["pend", "spot"], "white": False, "wall": False}, "m4": {"name": "Цагаан зам, шугаман ба grille", "mods": ["line", "grille"], "white": True, "wall": False},
    "m5": {"name": "Хана руу буусан L зам", "mods": ["line", "spot"], "white": False, "wall": True}, "m6": {"name": "Холимог: шугаман, чиглүүлэгч, grille", "mods": ["line", "spot", "grille"], "white": False, "wall": False},
}
PALE = ("scandinavian", "warm_minimal", "japandi", "organic_modern", "trend_2026", "beige_boutique", "blush_beauty", "clay_spa", "modern_classic")      # цагаан зам зохих
HEAD = 2150                      # унжсан модулийн доод ирмэг үүнээс доошгүй: хүн доогуур нь явна
CODE = {k: f"Т-{i}" for i, k in enumerate(TYPES, 1)}
POOL = {    # хэв маягт зохих загварууд
    "scandinavian": ("slot", "lines", "island", "tray", "slats", "soft"), "warm_minimal": ("tray", "slot", "soft", "lines", "slats"),
    "japandi": ("slats", "island", "slot", "lines", "soft"), "organic_modern": ("soft", "ring", "slats", "island", "slot"),
    "luxury_modern": ("tray", "frame", "island", "coffer", "track", "ring"), "modern_classic": ("coffer", "tray", "ring", "soft"),
    "soft_loft": ("track", "lines", "slats", "frame"), "mongolian": ("ring", "slats", "tray", "coffer", "soft"),
    "japanese": ("slats", "island", "slot", "tray"), "hanok": ("slats", "coffer", "slot", "lines"),
    "trend_2026": ("soft", "slats", "track", "island", "lines", "tray"), "tech_gaming": ("frame", "lines", "track", "island"),
    "mid_century": ("slats", "tray", "lines", "ring", "slot"), "green_office": ("slats", "lines", "island", "soft"), "earthy_cafe": ("slats", "soft", "ring", "slot"),
    "speakeasy": ("coffer", "tray", "slats", "track"), "neo_bar": ("frame", "track", "lines", "island"), "velvet_lounge": ("ring", "tray", "soft", "coffer"),
    "beige_boutique": ("slot", "track", "frame", "tray", "lines"), "olive_salon": ("ring", "slats", "island", "soft"), "blush_beauty": ("ring", "island", "soft", "slot"), "clay_spa": ("soft", "slot", "slats", "tray"),
    "concrete": ("concrete", "raft"), "concrete_bar": ("concrete", "raft"),
}
ORDER = {"living": 0, "bedroom": 1, "dining": 0, "meeting": 1, "reception": 3, "manager": 2, "corridor": 0, "game": 2, "open": 1, "treat": 1, "pool": 3, "relax": 2}      # сангийн хэд дэхээс эхлэх: зэргэлдээ өрөөнүүд өөр
NARROW = ("corridor",)           # коридорт зөвхөн эдгээр:
NARROW_OK = ("lines", "slats", "slot", "concrete")
WITH_RAIL = ("slot", "slats")    # заалын гадна замтай чиглүүлэгчтэй (jarvis_lamps.RAIL) зохих нь
RAFT_GAP = 700                   # хөвөгч хавтангуудын хоорондох завсар
OPEN_OK = ("lines", "slats", "frame", "island", *RAW)      # оффисын нээлттэй ажлын талбайд: гэрэл нь том талбайд жигд хүрдэг
WALLED = ("slot", "island", *RAW)      # ханын ирмэгээр нээлттэй: таазанд тулсан шүүгээтэй хананд болохгүй


def clean(value):
    """Хадгалсан сонголтоос зөвхөн таньдаг хэсэг. Хоосон бол None."""
    if not isinstance(value, dict):
        return None
    try:
        v = max(0, int(value.get("v") or 0)) % 100000
    except (TypeError, ValueError):
        v = 0
    rooms = value.get("rooms") if isinstance(value.get("rooms"), dict) else {}
    out = {"v": v, "rooms": {k: t for k, t in rooms.items() if (k == "*" or k in ORDER) and t in TYPES}}
    mag = value.get("mag") if isinstance(value.get("mag"), dict) else {}
    mag = {k: _spec(q) for k, q in mag.items() if (k == "*" or k in ORDER) and isinstance(q, dict)}
    if mag:
        out["mag"] = mag
    if value.get("mods"):                                  # соронзон зам нь олон модультай (v24.0-ээс)
        out["mods"] = 1
    if value.get("open"):                                  # нээлттэй ажлын талбай ч загвартай; үгүй бол 600x600 хавтантай (v21.7 хүртэлх зураг)
        out["open"] = True
    if value.get("raw"):
        out["raw"] = 2 if value["raw"] == 2 else 1
    return out


def _spec(q):
    """Соронзон замын сонголтын таньдаг хэсэг."""
    out = {k: bool(q[k]) for k in ("white", "wall") if q.get(k) is not None}
    mods = [k for k in MODS if k in (q.get("mods") or ())]
    return dict(out, mods=mods) if mods else out


def fresh(v, style=None):
    """Шинэ зургийн таазны сонголт. Ил бетон хэв маягт өрөө бүр эхлээд бүтэн ил хучилттай ("raw": 2); хөвөгч хавтан нь "өөр болго" гэхэд гарна."""
    return {"v": v, "rooms": {}, "open": True, "mods": 1, "raw": 2 if style in ("concrete", "concrete_bar") else 1}


def magnet(plan, zone):
    """Энэ бүсийн соронзон зам: {'mods', 'white', 'wall'}. Нэрлээгүйг нь v, хэв маягаар. Зөвхөн чиглүүлэгчтэй хуучин зурагт None."""
    own = clean(plan.get("ceilings")) or {"v": 0}
    q = (own.get("mag") or {}).get(zone, (own.get("mag") or {}).get("*"))
    if q is None and not own.get("mods"):
        return None
    n = own["v"] // 3 + ORDER.get(zone, 0)
    return {"mods": list(MIXES[n % len(MIXES)]), "white": plan.get("style") in PALE and n % 2 == 0, "wall": n % 4 == 3, **({"white": False, "wall": False} if (q or {}).get("mods") else {}), **(q or {})}


def fits(key, zone, w, d):
    lo, hi = sorted((w, d))
    a, b = TYPES[key]["min"]
    return lo >= a and hi >= b and (zone not in NARROW or key in NARROW_OK) and (zone != "open" or key in OPEN_OK)


def pool_of(plan):
    """Хэв маягт зохих загварууд; шинэ зурагт айлаас бусад газарт ил бетон тааз ч орно."""
    style = plan.get("style")
    pool = POOL.get(style, POOL["scandinavian"])
    if (clean(plan.get("ceilings")) or {}).get("raw") and plan.get("purpose") not in HOMES:
        pool = (*(k for k in RAW_POOL.get(style, ())), *pool)
    return pool


def options(plan, zone, w, d, rail=False, tall=False):
    """Энэ өрөөнд өөрөө санал болгох загварууд, хэв маягт зохих нь түрүүнд. Айлд рейкэн тааз орохгүй, гипсэн нь л: рейкийг зөвхөн нэрлэвэл (pick). tall: гал тогооны таазанд тулсан шүүгээтэй өрөө."""
    keys = _fitting(plan, zone, w, d, rail, tall)
    return [k for k in keys if k != "slats" or plan.get("purpose") not in HOMES] or [None if tall else "slot"]


def _fitting(plan, zone, w, d, rail, tall):
    pool, raw = pool_of(plan), (clean(plan.get("ceilings")) or {}).get("raw")
    return [k for k in (*pool, *(k for k in TYPES if k not in pool and (raw or k not in RAW))) if fits(k, zone, w, d) and not (rail and k not in (*WITH_RAIL, *RAW)) and not (tall and k in WALLED)]


def pick(plan, zone, nth, w, d, rail=False, tall=False):
    """Өрөөний загвар. nth: ижил бүсийн хэд дэх өрөө (унтлагын өрөөнүүд хоорондоо өөр). Хэрэглэгч нэрлээд багтаж байвал тэр нь; үгүй бол хэв маягийн сангаас v, өрөө бүрд өөр."""
    own = clean(plan.get("ceilings"))
    if not own:
        return None
    want = own["rooms"].get(zone) or own["rooms"].get("*")
    if want and fits(want, zone, w, d) and not (tall and want in WALLED):
        return want
    pool = pool_of(plan)
    keys = [k for k in _fitting(plan, zone, w, d, rail, tall) if k in pool] or _fitting(plan, zone, w, d, rail, tall) or [None if tall else "slot"]
    if own.get("raw") == 2 and "concrete" in keys:
        return "concrete"
    n = own["v"] + ORDER.get(zone, 0) + (nth if zone not in NARROW else 0)
    if keys[n % len(keys)] == "slats" and plan.get("purpose") in HOMES:      # зөвхөн рейк таарсан өрөө гипсэн загвар авна, бусад өрөө өмнөх зургийнхаараа үлдэнэ
        keys = [k for k in keys if k != "slats"] or [k for k in options(plan, zone, w, d, rail, tall) if k not in RAW] or ["slot"]
    return keys[n % len(keys)]


# ---------- Хэлбэр ----------
def _loop(q, r=0.0, n=8):
    """Дугуй булантай тэгш өнцөгт (цагийн зүүний эсрэг). r=0 бол дөрвөн цэг."""
    x0, y0, x1, y1 = q
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    if r <= 1:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(n + 1):
            t = math.radians(a + 90 * k / n)
            p = (cx + r * math.cos(t), cy + r * math.sin(t))
            if not out or math.dist(out[-1], p) > 1:
                out.append(p)
    if math.dist(out[0], out[-1]) < 1:
        out.pop()
    return out


def _grow(q, by):
    return (q[0] - by, q[1] - by, q[2] + by, q[3] + by)


def _segments(loop, coarse=False):
    """Битүү шугамын хэрчмүүд. coarse: дугуй хэсгийг хоёр хоёроор нь нийлүүлнэ."""
    pts = loop[::2] if coarse and len(loop) > 8 and len(loop) % 2 == 0 else loop
    return [(*a, *b) for a, b in zip(pts, pts[1:] + pts[:1]) if math.dist(a, b) > 20]


def inside(p, loop):
    x, y, hit = p[0], p[1], False
    for (ax, ay), (bx, by) in zip(loop, loop[1:] + loop[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit


def seg_gap(p, s):
    """Цэгээс хэрчим хүртэлх зай."""
    ax, ay, bx, by = s
    L = (bx - ax) ** 2 + (by - ay) ** 2
    t = max(0.0, min(1.0, ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / L)) if L else 0.0
    return math.dist(p, (ax + (bx - ax) * t, ay + (by - ay) * t))


def high_of(c):
    """Өндөр хэсэг нь доод түвшнээс хэдэн мм дээш."""
    return DEEP if c and c["key"] in RAW else RISE


def rise_at(c, x, y):
    """Тухайн цэг дээрх тааз доод түвшнээс хэдэн мм өндөр вэ."""
    if c and c["key"] == "concrete":
        return DEEP
    if not c or not c["loops"]:
        return 0
    hit = any(inside((x, y), q) for q in c["loops"])
    return high_of(c) if hit == (c["up"] == "in") else 0


def _inset(want, gaps, side):
    """Ирмэгийн ханаас зай: онцлох чиглүүлэгчид (gaps: ханаас зайнууд) аль болох дээр нь таарахгүй, өрөөний 0.3-аас хэтрэхгүй."""
    top = max(300, side * 0.3)
    return min((v for v in range(300, 1201, 20) if v <= top), key=lambda v: (sum(abs(v - g) < CLEAR - 20 for g in gaps), abs(v - want)))


def _spread(a, b, n, avoid=()):
    """a-b дээр n зэрэгцээ шугам, avoid: [(цэг, зай)] (унжсан гэрэл, чиглүүлэгч) аль болох зайтай."""
    base = [a + (b - a) * (k + 0.5) / n for k in range(n)]
    step = (b - a) / n
    best = min((round(step * 0.45 * k / 14) for k in range(-14, 15)),
               key=lambda s: (sum(abs(v + s - p) < gap for p, gap in avoid for v in base), abs(s)))
    return [v + best for v in base]


def shape(key, rect, walled=(), slot=150, spot=0, spots=(), pend=(), lumens=0.0, line_lm=1100, v=0, split=False, legs=None):
    """Нэг өрөөний тааз. walled: ханыг шүргэх гэрлийн ховилтой талууд; spot: онцлох чиглүүлэгчийн ханаас хамгийн их зай, spots: [(тал, x, y)]; pend: унжсан гэрлийн төвүүд;
    legs: хана руу буух соронзон замын шулуунууд (jarvis_light._legs); lumens: ерөнхий гэрлээс авах урсгал; line_lm: LED профайлын лм/м. Буцаах dict:
    inner: ховилыг хассан тааз; loops: түвшин өөрчлөгдөх битүү шугамууд; back: LED-ийн хөндийн ар ирмэг; up: "in" бол дотор нь, "out" бол гадна нь өндөр;
    cove: далд LED хэрчмүүд; glow: LED профайл; rails: соронзон зам; slats: рейкүүд; wood: рейктэй талбай; downs: гэрлийн бэлэн цэгүүд (None бол тороор)."""
    x0, y0, x1, y1 = rect
    q = (x0 + (slot if "left" in walled else 0), y0 + (slot if "front" in walled else 0),
         x1 - (slot if "right" in walled else 0), y1 - (slot if "back" in walled else 0))
    w, d = x1 - x0, y1 - y0
    gaps = [g for _, x, y in spots for g in (x - x0, x1 - x, y - y0, y1 - y)]
    lo, along = min(w, d), w >= d                         # along: урт тал нь x тэнхлэгийн дагуу
    out = {"key": key, "rect": rect, "inner": q, "loops": [], "back": [], "up": "in", "cove": [], "glow": [], "rails": [], "slats": [], "wood": None, "downs": None}
    if key in ("tray", "soft"):
        c = _inset((500, 600, 450)[v % 3], gaps, lo)
        k = (x0 + c, y0 + c, x1 - c, y1 - c)
        r = min(600, (lo - 2 * c) * 0.35) if key == "soft" else 0
        out["loops"], out["back"] = [_loop(k, r)], [_loop(_grow(k, BACK), r + BACK if r else 0)]
        out["cove"] = _segments(_loop(_grow(k, LED), r + LED if r else 0, 4))
        out["downs"] = _band(rect, c, lumens)
    elif key == "ring":
        n = 2 if max(w, d) / lo > 1.7 else 1
        cell = (w / n, d) if along else (w, d / n)
        r = min(min(cell) * 0.34, 1500)
        for i in range(n):
            c = (x0 + cell[0] * (i + 0.5), y0 + d / 2) if along else (x0 + w / 2, y0 + cell[1] * (i + 0.5))
            k = (c[0] - r, c[1] - r, c[0] + r, c[1] + r)
            out["loops"].append(_loop(k, r, 12))
            out["back"].append(_loop(_grow(k, BACK), r + BACK, 12))
            out["cove"] += _segments(_loop(_grow(k, LED), r + LED, 5))
    elif key == "concrete":
        out.update(_raw(rect, w, d, along, pend, spots, legs is not None, lumens))
    elif key in ("island", "raft"):
        c = _inset((400, 500)[v % 2], gaps, lo)
        k = (x0 + c, y0 + c, x1 - c, y1 - c)
        rafts = [k]
        if split and (v // 2 % 2 or key == "raft") and max(w, d) >= 6500 and lo >= 3500:           # том өрөөнд хэд хэдэн хөвөгч хавтан, завсар нь өндөр
            n, o = max(2, round(max(w, d) / 4000)), 0 if along else 1
            step = (k[o + 2] - k[o] + RAFT_GAP) / n
            hits = [p[1 + o] for p in spots]
            ends = [min((k[o] + step * i - RAFT_GAP / 2 + t for t in range(-300, 301, 50)), key=lambda e: (sum(abs(abs(p - e) - RAFT_GAP / 2) < CLEAR for p in hits), abs(e - (k[o] + step * i - RAFT_GAP / 2)))) for i in range(1, n)]
            cuts = [k[o]] + [s for e in ends for s in (e - RAFT_GAP / 2, e + RAFT_GAP / 2)] + [k[o + 2]]
            rafts = [(a, k[1], b, k[3]) if along else (k[0], a, k[2], b) for a, b in zip(cuts[::2], cuts[1::2])]
        out.update(loops=[_loop(r) for r in rafts], back=[_loop(_grow(r, -BACK)) for r in rafts], up="out", cove=[s for r in rafts for s in _segments(_loop(_grow(r, -LED)))])
    elif key == "coffer":
        edge, half = 200, 90
        nx, ny = (max(2, round((s - 2 * edge) / 1500)) for s in (w, d))
        mid = ((x0 + x1) / 2, (y0 + y1) / 2)
        if any(math.dist(p, mid) < 50 for p in pend):     # төвийн люстр нүдний голд
            nx, ny = nx + (nx % 2 == 0), ny + (ny % 2 == 0)
        step = 2 if any(math.dist(p, mid) < 50 for p in pend) else 1

        def place(base, size, n, i):                       # (захын зай, нүдний тоо): чиглүүлэгч нуруу эсвэл нүдний голд буухаар
            def miss(e, k):
                c = (size - 2 * e) / k
                return sum(35 < min((p[i] - base - e) % c, c - (p[i] - base - e) % c) < 150 for p in spots)
            return min(((e, k) for k in (n, n + step, n - step) if k >= 2 or k == n for e in range(200, 501, 20) if (size - 2 * e) / k > 700), key=lambda t: (miss(*t), abs(t[1] - n), t[0]), default=(200, n))
        (ex, nx), (ey, ny) = place(x0, w, nx, 1), place(y0, d, ny, 2)
        a0, b0, cw, ch = x0 + ex, y0 + ey, (w - 2 * ex) / nx, (d - 2 * ey) / ny
        cells = [(a0 + cw * i + half, b0 + ch * j + half, a0 + cw * (i + 1) - half, b0 + ch * (j + 1) - half) for i in range(nx) for j in range(ny)]
        out["loops"] = [_loop(c) for c in cells]
        out["downs"] = [((c[0] + c[2]) / 2, (c[1] + c[3]) / 2) for c in cells]
    elif key == "frame":
        c = _inset(700, gaps, lo)
        out["glow"] = _segments(_loop((x0 + c, y0 + c, x1 - c, y1 - c)))
    elif key == "track":
        c = _inset(800, gaps, lo)
        if legs is not None:                               # унжсан гэрлийн дээгүүр зам гаргахгүй
            hang = [g for x, y in pend for g in (x - x0, x1 - x, y - y0, y1 - y)]
            c = min(range(400, max(401, int(min(1200, lo * 0.34)) + 1), 20), key=lambda v: (3 * sum(abs(v - g) < 400 for g in hang) + sum(abs(v - g) < CLEAR - 20 for g in gaps), abs(v - c)))
        k = (x0 + c, y0 + c, x1 - c, y1 - c)
        if legs:
            out["rails"] = list(legs)
        elif v % 2:                                        # хоёр зэрэгцээ зам
            out["rails"] = [(k[0], k[1], k[2], k[1]), (k[0], k[3], k[2], k[3])] if along else [(k[0], k[1], k[0], k[3]), (k[2], k[1], k[2], k[3])]
        else:
            out["rails"] = _segments(_loop(k))
    elif key in ("lines", "slats"):
        run_x = along if key == "slats" or lo < 1800 or v % 2 == 0 else not along      # шугамын чиглэл
        area = q
        if key == "slats":
            hit = {s for s, *_ in spots}
            m = {s: max(150, spot + CLEAR if s in hit else 0) for s in ("left", "front", "right", "back")}
            a = (x0 + m["left"], y0 + m["front"], x1 - m["right"], y1 - m["back"])
            if a[2] - a[0] < w * 0.45 or a[3] - a[1] < d * 0.45:
                a = _grow(rect, -150)
            area = out["wood"] = (max(a[0], q[0]), max(a[1], q[1]), min(a[2], q[2]), min(a[3], q[3]))
        L0, L1, S0, S1 = (area[0], area[2], area[1], area[3]) if run_x else (area[1], area[3], area[0], area[2])
        e = 0 if key == "slats" else min(400, (L1 - L0) * 0.12)
        run, wide = L1 - L0 - 2 * e, S1 - S0
        n = max(1 if wide < 1800 else 2, math.ceil(lumens / max(1, line_lm * run / 1000) - 0.05), 0 if key == "slats" else math.ceil(wide / 1900 - 0.05))
        n = min(n, max(1, int(wide // 330)))
        off = [(p[1] if run_x else p[0], 250) for p in pend] + [(y if run_x else x, 130) for _, x, y in spots]
        at = _spread(S0, S1, n, off)
        out["glow"] = [(L0 + e, s, L1 - e, s) if run_x else (s, L0 + e, s, L1 - e) for s in at]
        if key == "lines":
            out["glow"] = [_trim(s, run_x, [p[1:] for p in spots]) for s in out["glow"]]
        if key == "slats":
            k = int((wide - SLAT) // PITCH)
            first = S0 + (wide - k * PITCH - SLAT) / 2
            rows = [first + PITCH * i for i in range(k + 1)]
            out["slats"] = [(L0, s, L1, s + SLAT) if run_x else (s, L0, s + SLAT, L1) for s in rows if all(abs(s + SLAT / 2 - t) > SLAT / 2 + 25 for t in at)]
    return out


def _raw(rect, w, d, along, pend, spots, mag, lumens):
    """Ил бетон таазны инженерийн шугам: урт талын дагуу хоолой, кабелийн тавиур, дүүжин зам. Унжсан, онцлох гэрлээс зайтай."""
    x0, y0, x1, y1 = rect
    L0, L1, S0, S1 = (x0, x1, y0, y1) if along else (y0, y1, x0, x1)
    wide, o = S1 - S0, 1 if along else 0
    hang, lamp = [p[o] for p in pend], [p[1 + o] for p in spots]
    put = lambda a, s, b: (a, s, b, s) if along else (s, a, s, b)
    taken = []

    def free(want, gap, lo, hi):
        """want-д хамгийн ойр, аль хэдийн тавьсан зүйлтэй давхцахгүй байрлал."""
        rows = [v for v in range(int(S0 + lo), int(S1 - hi) + 1, 20) if all(abs(v - t) >= gap + g for t, g in taken)]
        if not rows:
            return None
        v = min(rows, key=lambda v: (sum(abs(v - p) < gap + 60 for p in hang + lamp), abs(v - want)))
        taken.append((v, gap))
        return v
    e = min(400, (L1 - L0) * 0.08)
    n = 1 if wide < 2400 else max(2, math.ceil(wide / 2600 - 0.05))
    rails = [r for r in (free(S0 + wide * (k + 0.5) / n, 60, 350, 350) for k in range(n)) if r is not None]
    pipes = []
    if wide >= 2400:                                       # спираль хоолой: өрөөний өргөнөөр Ø
        dia = 250 if wide >= 4500 else 160
        s = free(S0 + wide * 0.3, dia / 2 + 40, dia / 2 + 150, dia / 2 + 150)
        if s is not None:
            k = max(1, round((L1 - L0) / 2800))
            pipes.append({"kind": "duct", "d": dia, "line": put(L0, s, L1), "outs": [put(a, s, a)[:2] for a in (L0 + (L1 - L0) * (i + 0.5) / k for i in range(k))]})
    if wide >= 1500:
        s = free(S0 + wide * 0.72, 140, 260, 260)
        if s is not None:
            pipes.append({"kind": "tray", "d": 200, "line": put(L0, s, L1), "outs": []})
    s = free(S1 - 200, 30, 120, 120)
    if s is not None:
        pipes.append({"kind": "tube", "d": 32, "line": put(L0, s, L1), "outs": []})
    return {"rails": [put(L0 + e, s, L1 - e) for s in rails], "pipes": pipes}


def _trim(s, run_x, spots):
    """Шугамын төгсгөлийг онцлох чиглүүлэгчээс 150 мм зайд дуусгана."""
    i = 0 if run_x else 1
    s = list(s)
    for p in spots:
        if seg_gap(p, s) < CLEAR - 20 and s[i + 2] - s[i] > 1200:
            if p[i] - s[i] < s[i + 2] - p[i]:
                s[i] = p[i] + CLEAR
            else:
                s[i + 2] = p[i] - CLEAR
    return tuple(s)


def _band(rect, c, lumens):
    """Нам туузны тойрсон цэгүүд, булангаас тэгш зайтай."""
    x0, y0, x1, y1 = rect
    a, b, e, f = x0 + c / 2, y0 + c / 2, x1 - c / 2, y1 - c / 2
    n = max(4, math.ceil(lumens / 900 - 0.05))
    P = 2 * (e - a + f - b)
    nx = max(1, round(n * (e - a) / P), math.ceil((e - a) / 2600))
    ny = max(0, math.ceil((n - 2 * nx) / 2))
    nx, ny = min(nx, max(1, int((e - a) // 600))), min(ny, max(0, int((f - b) // 700)))
    out = [(a + (e - a) * (k + 0.5) / nx, y) for k in range(nx) for y in (b, f)]
    return out + [(x, b + (f - b) * (k + 0.5) / ny) for k in range(ny) for x in (a, e)]


def edges(c):
    """Гэрэл дээр нь таарч болохгүй шугамууд."""
    return [s for q in c["loops"] for s in _segments(q)] + list(c["glow"]) + list(c["rails"]) + [q["line"] for q in c.get("pipes") or ()]


def track_heads(c, lumens, each=1000):
    """Замын дагуух чиглүүлэгчийн цэгүүд."""
    total = sum(math.dist(r[:2], r[2:]) for r in c["rails"])
    n = max(len(c["rails"]), min(int(total // 400), math.ceil(lumens / each - 0.05)))
    out = []
    for r in c["rails"]:
        k = max(1, round(n * math.dist(r[:2], r[2:]) / total))
        out += [(r[0] + (r[2] - r[0]) * (i + 0.5) / k, r[1] + (r[3] - r[1]) * (i + 0.5) / k) for i in range(k)]
    return out


def modules(c, lumens, mods):
    """Замын дагуух модулиуд: [(код, x, y)]. Замын голоос хоёр тийш тэгш хэмтэй, нэрлэсэн төрөл бүр дор хаяж нэг орно."""
    L = [math.dist(r[:2], r[2:]) for r in c["rails"]]
    lm = sum(MODS[k][4] for k in mods) / len(mods)
    size = [MODS[k][2] for k in mods]
    pitch = max(sum(size) / len(size) + 150, max(size) + 20)
    top = [max(1, int(s // max(pitch, 400))) for s in L]
    n = [min(t, max(1, round(math.ceil(lumens / lm - 0.05) * s / sum(L)))) for s, t in zip(L, top)]

    def lay():
        return [[mods[(min(i, k - 1 - i) + j) % len(mods)] for i in range(k)] for j, k in enumerate(n)]
    while set(mods) - {m for r in lay() for m in r}:       # цөөн модультай бол нэмнэ
        j = min((j for j in range(len(n)) if n[j] < top[j]), key=lambda j: n[j] / L[j], default=None)
        if j is None:
            break
        n[j] += 1
    out = []
    for r, row in zip(c["rails"], lay()):
        for i, k in enumerate(row):
            f = (i + 0.5) / len(row)
            out.append((MODS[k][0], r[0] + (r[2] - r[0]) * f, r[1] + (r[3] - r[1]) * f))
    return out


def way(c, x, y):
    """Тэр цэг дээрх замын чиглэл: нэгж вектор."""
    r = min(c["rails"], key=lambda s: seg_gap((x, y), s))
    n = math.dist(r[:2], r[2:]) or 1
    return (r[2] - r[0]) / n, (r[3] - r[1]) / n


def rail_m(c):
    """Соронзон замын нийт урт, метр: хана руу буусан хэсэгтэй."""
    return (sum(math.dist(r[:2], r[2:]) for r in c["rails"]) + sum(q[4] - q[3] for q in (c.get("mag") or {}).get("drops", ()))) / 1000


def scene(c):
    """Рендерт өгөх хэлбэр, метрээр (blender/jarvis_interior3d.py ceiling)."""
    m = lambda v: round(v / 1000.0, 4)
    pts = lambda rows: [[[m(x), m(y)] for x, y in q] for q in rows]
    rects = lambda rows: [[m(v) for v in q] for q in rows]
    mag = c.get("mag")
    if mag:                                                # x, y, чиглэл; хананых нь өндөртэй
        mag = {"white": mag["white"], "hang": m(mag["hang"]), "drops": [[s] + [m(v) for v in q] for s, *q in mag["drops"]],
               "heads": [[KIND[k], m(x), m(y), *map(lambda t: round(t, 4), way(c, x, y))] for k, x, y in mag["heads"]]}
    more = {}
    if c["key"] in RAW:
        more["raw"] = [[q["kind"], m(q["d"]), [m(v) for v in q["line"]], [[m(v) for v in p] for p in q["outs"]]] for q in c.get("pipes") or ()]
    return {**more, "mag": mag, "key": c["key"], "inner": [m(v) for v in c["inner"]], "loops": pts(c["loops"]), "back": pts(c["back"]), "up": "out" if c["key"] == "concrete" else c["up"], "rise": m(high_of(c)), "lip": m(LIP),
            "slats": rects(c["slats"]), "slat_h": m(SLAT_H), "wood": [m(v) for v in c["wood"]] if c["wood"] else None, "rails": rects(c["rails"])}


# ---------- Огтлол ----------
def _cross(loop, axis, at):
    """Битүү шугамыг axis=at шулуунаар огтолсон хэсгүүд."""
    o = 1 - axis
    v = sorted(a[o] + (b[o] - a[o]) * (at - a[axis]) / (b[axis] - a[axis]) for a, b in zip(loop, loop[1:] + loop[:1]) if (a[axis] > at) != (b[axis] > at))
    return list(zip(v[::2], v[1::2]))


def cut(c, along=None):
    """Өрөөний голоор огтолсон хэсэг: {'L', 'high': [(u0, u1)], 'led': [u], 'glow': [u], 'rails': [u], 'slats': [(u0, u1)], 'wood': (u0, u1)|None, 'x': огтлолын чиглэл}.
    Шугаман гэрэл, рейкний хөндлөн огтолно."""
    x0, y0, x1, y1 = c["rect"]
    lines = c["glow"] or c["rails"] or c["slats"]
    rafts = c["key"] in ("island", "raft") and len(c["loops"]) > 1
    if rafts:                                              # хавтангууд, завсрыг нь хөндлөн
        along = abs(c["loops"][0][0][0] - c["loops"][1][0][0]) > 1
    if along is None:
        if c["key"] in ("lines", "slats") or c["key"] == "track" and len(c["rails"]) == 2 or c["key"] == "concrete":
            s = lines[0]
            along = abs(s[2] - s[0]) < abs(s[3] - s[1])
        else:
            along = x1 - x0 <= y1 - y0 if c["key"] != "ring" else x1 - x0 >= y1 - y0
    o, ax = (0, 1) if along else (1, 0)                    # o: огтлолын дагуух тэнхлэг
    base, L = c["rect"][o], c["rect"][o + 2] - c["rect"][o]
    at = (c["rect"][ax] + c["rect"][ax + 2]) / 2
    if c["key"] == "coffer" or rafts:
        q = min(c["loops"], key=lambda p: abs(sum(t[ax] for t in p) / len(p) - at))
        at = sum(t[ax] for t in q) / len(q)
    high = sorted((a - base, b - base) for q in c["loops"] for a, b in _cross(q, ax, at + 0.5))
    led = []
    if c["cove"]:
        led = [v for a, b in high for v in ((a - LED, b + LED) if c["up"] == "in" else (a + LED, b - LED))]
    if c["up"] == "out" and high:
        high = [(a, b) for a, b in zip([0] + [h[1] for h in high], [h[0] for h in high] + [L])]
    pierce = lambda rows: sorted({round(r[o] - base, 1) for r in rows if abs(r[o] - r[o + 2]) < 1 and min(r[ax], r[ax + 2]) <= at <= max(r[ax], r[ax + 2])})
    if c["key"] == "concrete":
        high = [(0, L)]
    pipes = [(q["kind"], q["d"], q["line"][o] - base) for q in c.get("pipes") or () if abs(q["line"][o] - q["line"][o + 2]) < 1]
    return {"L": L, "x": along, "high": high, "led": led, "raw": c["key"] in RAW, "pipes": pipes, "rise": high_of(c), "glow": pierce(c["glow"]), "rails": pierce(c["rails"]),
            "slats": sorted((r[o] - base, r[o + 2] - base) for r in c["slats"]), "wood": (c["wood"][o] - base, c["wood"][o + 2] - base) if c["wood"] else None}


def draw_cut(D, P, k, ceil, a, b, lay, cove, glow, wood, ray=1.0):
    """Таазны огтлолыг [a, b] хооронд зурна. ray: доош туссан гэрлийн зураасны урт. P(u, z): хуудсан дээрх цэг; lay, cove, glow, wood: давхаргууд."""
    T, rise, raw = 25, k.get("rise", RISE), k.get("raw")
    clip = lambda u0, u1: (max(a, u0), min(b, u1))

    def rc(layer, u0, z0, u1, z1, solid=False):
        u0, u1 = clip(u0, u1)
        if u1 - u0 > 1:
            D.pl(layer, [P(u0, z0), P(u1, z0), P(u1, z1), P(u0, z1)], **({"hatch": (layer, "SOLID", 1)} if solid else {}))
    low, at = [], 0
    for h0, h1 in k["high"] + ([k["wood"]] if k["wood"] else []):
        low.append((at, h0))
        at = h1
    low.append((at, k["L"]))
    for u0, u1 in low:
        rc(lay, u0, ceil, u1, ceil + T)
    if raw:                                                # ил хучилтын доод гадаргуу, хоолой, тавиур, дүүжин зам
        rc(lay, 0, ceil + rise, k["L"], ceil + rise + 8)
        for kind, dia, u in k["pipes"]:
            if not a + dia / 2 <= u <= b - dia / 2:
                continue
            z = ceil + rise - 20 - dia / 2
            if kind == "tray":
                rc(lay, u - dia / 2, ceil + rise - 110, u + dia / 2, ceil + rise - 105)
                for t in (-1, 1):
                    rc(lay, u + t * dia / 2 - 3, ceil + rise - 110, u + t * dia / 2 + 3, ceil + rise - 60)
                    D.line(lay, P(u + t * dia / 2, ceil + rise - 60), P(u + t * dia / 2, ceil + rise))
            else:
                D.circle(lay, P(u, z), dia / 2)
                D.line(lay, P(u, z + dia / 2), P(u, ceil + rise))
        for u in k["rails"]:
            if a <= u <= b:
                D.line(lay, P(u, ceil + 50), P(u, ceil + rise))
    for h0, h1 in k["high"]:
        deep = BACK if k["led"] else 0                     # LED-ийн хөндий нам хавтангийн дээр үргэлжилнэ
        if not raw:
            rc(lay, max(0, h0 - deep), ceil + rise, min(k["L"], h1 + deep), ceil + rise + T)
        for u, sg in ((h0, -1), (h1, 1)):
            if not 1 < u < k["L"] - 1:
                continue
            rc(lay, min(u, u + sg * 12), ceil, max(u, u + sg * 12), ceil + (LIP if deep else rise))
            if deep:
                w = u + sg * deep
                rc(lay, min(w, w + sg * 12), ceil + T, max(w, w + sg * 12), ceil + (LIP if raw else rise))
    for u in k["led"]:
        rc(cove, u - 15, ceil + T, u + 15, ceil + T + 12, True)
        near = min((v for h in k["high"] for v in h), key=lambda v: abs(v - u))
        sg = 1 if near > u else -1
        for far, z in ((420, rise - 4), (180, rise - 4)):
            if a <= u + sg * far <= b and a <= u <= b:
                D.line(cove, P(u, ceil + T + 12), P(u + sg * far, ceil + z))
    for u in k["glow"]:
        rc(glow, u - 18, ceil, u + 18, ceil + 45, True)
        for t in (-260, 0, 260):
            if a <= u + t <= b and a <= u <= b:
                D.line(glow, P(u, ceil), P(u + t * ray, ceil - 330 * ray))
    for u in k["rails"]:
        rc(lay, u - 14, ceil - 1, u + 14, ceil + 50, True)
        if a <= u <= b:
            rc(glow, u - 22, ceil - 130, u + 22, ceil - 5)
            for t in (-120, 120):
                D.line(glow, P(u, ceil - 130), P(u + t * ray, ceil - 130 - 290 * ray))
    if k["wood"]:
        rc(lay, k["wood"][0], ceil + SLAT_H, k["wood"][1], ceil + SLAT_H + T)
        for u0, u1 in k["slats"]:
            rc(wood, u0, ceil, u1, ceil + SLAT_H, True)


# ---------- Хүсэлт ----------
WORD = ["тааз", "taaz", "потолок", "potolok", "ceiling"]
SHOW = ["хувилбар", "huvilbar", "загвар", "zagvar", "сан!", "san!", "төрөл", "turul", "torol", "жагсаалт", "jagsaalt", "сонголт", "songolt", "ямар", "yamar", "дизайн", "dizain", "design"]
SEE = ["харуул", "haruul", "үз", "uzuul", "uzii", "гарга", "garga", "жагсаа", "jagsaa", "байна", "baina", "bn!"]
SET = ["болго", "bolgo", "соль", "soli", "сонго", "songo", "тавь", "tavi", "оруул", "oruul", "хий", "hii", "нэм", "nem", "авъя", "avya", "авья", "зур", "zur"]
OTHER = ["өөр", "uur", "oor!", "өөрөөр", "ondoo", "өөрчил", "uurchil", "oorchil", "дараагийн", "daraagiin"]
ALL = ["бүх", "buh", "bugd"]
ROOMS = {"living": ["зочны", "zochnii", "zochny"], "bedroom": ["унтлаг", "untlag", "хүүхд", "huuhd"], "dining": ["заал", "zaal"], "meeting": ["хурл", "hurl", "hural"],
         "reception": ["хүлээн авах", "huleen avah", "ресепшн", "resepshn"], "manager": ["захирл", "zahirl", "ажлын өрөө", "ajliin uruu", "ajliin oroo"],
         "corridor": ["коридор", "koridor", "хонгил", "hongil"], "game": ["тоглоом", "togloom"],
         "open": ["ажлын талбай", "ajliin talbai", "ajlyn talbai", "нээлттэй", "neelttei", "open space", "ажлын заал", "ajliin zaal"]}


def request(c, has, shown=0):
    """Таазны загварын хүсэлт: {'do': 'show'|'set'|'next', 'key', 'rooms'}, үгүй бол None. shown: хамгийн сүүлд харуулсан
    загваруудын жагсаалт (дугаараар сонгоход)."""
    if re.search(r"\d\s*[*xх]\s*\d", c):                   # хэмжээтэй бол шинэ зургийн хүсэлт
        return None
    mag = track_request(c, has)
    if mag:
        return mag
    short = bool(shown) and len(c.split()) <= 3 and re.match(r"\s*\d{1,2}\s*-?\s*[a-zа-яөү]", c) and has(["сонго", "songo", "авъя", "avya", "авья"])
    light = has(["гэрэлтүүлгийн", "gereltuulgiin", "гэрэлтүүлгийг", "gereltuulgiig"]) and (has(["хувилбар", "huvilbar"]) or has(["шийдэл", "shiidel", "shiidl", "шийдл"]) and has(OTHER))
    if not has(WORD) and not short and not light:          # "gereltuulgiin shiidliig oor bolgo" нь тааз, гэрлийг цуг солино
        return None
    rooms = [z for z, words in ROOMS.items() if has(words)]
    if not rooms and has(ALL):
        rooms = ["*"]
    key = named_type(c, has)
    m = re.search(r"\b(\d{1,2})\s*-?\s*(?:р|r|ыг|ийг|iig|yg|дугаар|dugaar)\b(?!\s*(?:давхар|давхр|davhar|davhr|өрөө|uruu|oroo))", c)
    keys = list(shown or TYPES)
    if not key and m and has(SET) and 1 <= int(m.group(1)) <= len(keys):
        key = keys[int(m.group(1)) - 1]
    if key in PRESETS:
        return {"do": "set", "key": "track", "rooms": rooms, "mag": _spec(PRESETS[key])}
    if key and has(SET):
        return {"do": "set", "key": key, "rooms": rooms}
    if has(OTHER) and has(SET + OTHER[4:]):
        return {"do": "next", "key": None, "rooms": rooms}
    if has(SHOW) and has(SEE) or has(["хувилбар", "huvilbar"]):
        return {"do": "show", "key": None, "rooms": rooms}
    return None


MAGNET = ["соронзон", "soronzon", "magnet", "магнит"]
RAILY = ["зам", "zam", "гэрэл", "gerel", "гэрл", "gerl", "модуль", "modul", "тааз", "taaz", "чиглүүлэгч", "chigluulegch", "трек", "trek", "track", "шугам", "shugam"]
MOD_WORDS = {"line": ["шугам", "shugam", "урт гэрэл", "urt gerel", "linear", "линейн"], "grille": ["grille", "грилл", "гриль", "олон нүд", "olon nud", "нүдтэй", "nudtei", "nudte"],
             "pend": ["унжсан", "unjsan", "унждаг", "unjdag", "дүүжин", "duujin", "pendant"], "spot": ["бөөрөнхий", "buurunhii", "boorenhii", "цилиндр", "tsilindr", "спот", "spot", "чиглүүлэгч", "chigluulegch"]}
WHITE_WORDS, BLACK_WORDS = ["цагаан", "tsagaan", "tsgaan"], ["хар!", "har!", "хараар", "haraar"]
WALL_WORDS = ["хана руу", "hana ruu", "хана уруу", "hana uruu", "ханаар", "hanaar", "ханан дээр", "hanan deer", "хананд", "hanand", "l!"]
DROP = ["хас", "has!", "hasaad", "hasah", "hasch"]


def track_spec(c, has):
    """Соронзон замын тодорхойлолт {'mods', 'white', 'wall'}: нэрлэсэн нь л. Соронзон замын тухай биш бол None."""
    ell = re.search(r"(?<!\w)l\s*-?\s*(?:хэлбэр|helber|зам|zam)", c) and has(["зам", "zam"])
    if not (has(MAGNET) and has(RAILY + MOD_WORDS["grille"]) or has(["grille", "грилл", "гриль"]) and has(RAILY) or has(["унжсан модул", "unjsan modul"]) or ell):
        return None
    out = {"mods": [k for k in MODS if has(MOD_WORDS[k])]}
    if has(["холимог", "holimog", "олон төрл", "olon turl", "olon torl", "олон төрөл", "olon turul", "olon torol", "бүх төрл", "buh turl", "buh turul"]):
        out["mods"] = ["spot", "line", "grille"]
    if has(WHITE_WORDS) or has(BLACK_WORDS):
        out["white"] = has(WHITE_WORDS)
    if has(WALL_WORDS) or ell:
        out["wall"] = True
    return out


def track_request(c, has):
    """Соронзон замын хүсэлт: модуль, өнгө, L хэлбэр. "nem" бол байгаа дээр нь нэмнэ, "has" бол хасна."""
    q = track_spec(c, has)
    if q is None:
        return None
    rooms = [z for z, words in ROOMS.items() if has(words)] or (["*"] if has(ALL) else [])
    if has(DROP):
        if q["mods"] or q.get("wall") or "white" in q:
            return {"do": "set", "key": "track", "rooms": rooms, "mag": q, "drop": True}
        return {"do": "set", "key": "slot", "rooms": rooms, "only": "track"}
    if has(SET) or has(OTHER):
        return {"do": "set", "key": "track", "rooms": rooms, "mag": q, "add": has(["нэм", "nem"])}
    if has(SEE) or has(["хувилбар", "huvilbar", "төрөл", "turul", "torol", "сонголт", "songolt"]):
        return {"do": "show", "key": None, "rooms": rooms, "mag": True}
    return None


def _mag(now, want):
    """Одоогийн соронзон замын сонголтод хүсэлтийг тусгана. now: magnet()-ийн бүрэн сонголт эсвэл {}."""
    q, base = want.get("mag") or {}, now.get("mods") or ["spot"]
    out = dict(now)
    if want.get("drop"):
        out["mods"] = [k for k in base if k not in q["mods"]] or ["spot"]
        out.update({k: False for k in ("white", "wall") if q.get(k)})
        return out
    if q.get("mods"):
        out["mods"] = [k for k in MODS if k in q["mods"] or want.get("add") and k in base]
    out.update({k: q[k] for k in ("white", "wall") if k in q})
    return out


def named_type(c, has):
    """Нэрлэсэн загвар. "дугуй булантай шаталсан", "дугуй шаталсан" нь энгийн шаталсанаас түрүүнд шалгагдана."""
    if has(TYPES["raft"]["words"]) or has(["бетон", "beton"]) and has(["хөвөгч", "huvugch", "hovogch", "huwugch", "howogch"]):
        return "raft"
    if re.search(r"(?<!\w)(?:бетон|beton|concrete)\w*\s+(?:\w+\s+)?(?:тааз|taaz|ceiling)", c):      # "beton hanatai, kesson taaztai" биш
        return "concrete"
    return next((k for k in ("soft", "ring", *TYPES) if has(TYPES[k]["words"])), None)


def named(c, has):
    """Шинэ зургийн хүсэлтэд нэрлэсэн тааз ("12x10 baishin zur, zochnii uruu kesson taaztai"): {'key', 'rooms'} эсвэл None. "тааз" гэдэг үгтэй ижил хэсэгт
    байгаа загвар, өрөөг л авна: "дугуй ширээ", "модон шал" тааз биш."""
    parts = [p for p in re.split(r"[,.;]", c) if any(w in p for w in (*MAGNET, "grille"))]
    if parts:
        at = min(parts[0].find(w) for w in (*MAGNET, "grille") if w in parts[0])
        near = " ".join([*parts[0][:at].split()[-4:], parts[0][at:], *parts[1:]])
        look = lambda ws, s=near: any(re.search(r"(?<!\w)" + re.escape(w.rstrip("!")) + (r"(?!\w)" if w.endswith("!") else ""), s) for w in ws)
        q = track_spec(near, look)
        if q is not None:
            return {"key": "track", "rooms": [z for z, ws in ROOMS.items() if look(ws)], "mag": q}
    for part in re.split(r"[,.;]|\bба\b|\bbolon\b|\bболон\b", c):
        if any(w in part for w in WORD[:4]):
            at = min(part.find(w) for w in WORD[:4] if w in part)
            near = " ".join(part[:at].split()[-4:]) + " " + part[at:]
            local = lambda ws, s=near: any(w.rstrip("!") in s for w in ws)
            key = named_type(near, local)
            if key:
                return {"key": key, "rooms": [z for z, ws in ROOMS.items() if local(ws)]}
    return None


def assign(plan, want, rooms):
    """Хүсэлтийг тусгасан (шинэ сонголт, тайлбар). rooms: jarvis_light.design-ийн таазны загвартай өрөөнүүд. Болохгүй бол (None, шалтгаан)."""
    old = clean(plan.get("ceilings")) or {"v": 0, "rooms": {}}
    keep = {k: old[k] for k in ("open", "mods", "mag", "raw") if k in old}
    there = [r for r in rooms if r.get("ctype") and (not want["rooms"] or "*" in want["rooms"] or r["czone"] in want["rooms"])]
    if not there:
        return None, "Энэ зурагт гипсэн таазтай тийм өрөө алга."
    if want.get("key"):
        key = want["key"]
        ok = [r for r in there if fits(key, r["czone"], r["rect"][2] - r["rect"][0], r["rect"][3] - r["rect"][1]) and not (r["tall"] and key in WALLED)]
        if not ok:
            a, b = TYPES[key]["min"]
            return None, f"{TYPES[key]['name']} эдгээр өрөөнд тохирохгүй: дор хаяж {a / 1000:.1f}x{b / 1000:.1f} м өргөн өрөө хэрэгтэй" + (", коридорт тавихгүй" if key not in NARROW_OK else "") + (", таазанд тулсан шүүгээтэй гал тогоонд болохгүй." if key in WALLED else ".")
        zones = {r["czone"] for r in ok}
        on = {r["czone"] for r in ok if r["ctype"] == "track"}
        if not want["rooms"] and on and (want.get("mag") is not None or want.get("only")):      # соронзон замтай өрөө байвал түүнийг нь
            zones = on
        elif want.get("only"):
            return None, "Энэ зурагт соронзон зам алга."
        elif not want["rooms"]:                              # өрөө нэрлээгүй: хувилбарыг нь харуулсан гол өрөө (main)
            zones = {want["main"]} if want.get("main") in zones else {max(ok, key=lambda r: r["area"])["czone"]}
        if key in RAW and (("open" in want["rooms"]) or "*" in want["rooms"] or not want["rooms"]) and any(r["czone"] == "open" for r in ok):
            zones |= {"open"}
        if key == "track":
            keep["mag"] = {**(old.get("mag") or {}), **{z: _mag((magnet(plan, z) or {"mods": ["spot"], "white": False, "wall": False}) if z in on else {}, want) for z in zones}}
        return {**keep, "v": old["v"], "rooms": {**{k: t for k, t in old["rooms"].items() if k not in zones}, **{z: key for z in zones}}}, ""
    zones = {r["czone"] for r in there} if want["rooms"] and "*" not in want["rooms"] else None
    if zones is None:
        new = {**{k: keep[k] for k in keep if k != "mag"}, "mods": 1, "raw": 1, "v": old["v"] + 1, "rooms": {}}
        if old.get("raw") == 2:                            # бүтэн ил хучилттай эхэлсэн зураг: гол өрөө нь заавал солигдоно
            r = max(there, key=lambda r: r["area"])
            size = (r["rect"][2] - r["rect"][0], r["rect"][3] - r["rect"][1])
            new["v"] = next((v for v in range(new["v"], new["v"] + 4) if pick(dict(plan, ceilings=dict(new, v=v)), r["czone"], 0, *size, tall=r["tall"]) != r["ctype"]), new["v"])
        return new, ""
    new = dict(old["rooms"])
    for z in zones:                                        # зөвхөн энэ өрөөнийх дараагийн загварт шилжинэ
        r = max((r for r in there if r["czone"] == z), key=lambda r: r["area"])
        keys = options(plan, z, r["rect"][2] - r["rect"][0], r["rect"][3] - r["rect"][1], tall=r["tall"])
        now = r["ctype"]
        new[z] = keys[(keys.index(now) + 1) % len(keys)] if now in keys else keys[0]
    return {**keep, "v": old["v"], "rooms": new}, ""


def track_listing():
    return "\n".join(f"{i}. {q['name']}" for i, q in enumerate(PRESETS.values(), 1))


def listing(now=()):
    """Сангийн жагсаалт. now: {загвар: [өрөөний нэр]} зурагт одоо байгаа нь."""
    now = dict(now or {})
    return "\n".join(f"{i}. {t['name']}: {t['info']}." + (f" Одоо: {', '.join(now[k])}." if k in now else "") for i, (k, t) in enumerate(TYPES.items(), 1))
