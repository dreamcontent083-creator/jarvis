"""JARVIS: онцлох ханын өнгөлгөө (мод, чулуун хавтан). Хүсэлтийг таних, тохирох ханыг сонгох, дэлгээс дээр хээг зурах.

Планд зөвхөн plan["accent"] = ["wood", "stone:meeting", ...] гэж хадгална (материал[:өрөөний төрөл]). Аль хана болохыг
зурах бүрт планаас тооцдог тул өрөөг өөрчилсөн ч дэлгээс, өнгөлгөөний план, материалын хүснэгт хоорондоо таарна. Хэмжээ мм.
"""
import re

MATS = {
    "wood": {"code": "ХӨ-4", "layer": "I-WALL-WOOD", "short": "модон хавтан",
             "name": "Модон хавтан, босоо ховилтой, галд тэсвэржүүлсэн"},
    "stone": {"code": "ХӨ-5", "layer": "I-WALL-STON", "short": "чулуун хавтан",
              "name": "Нимгэн чулуун хавтан 1200x600 мм, наамал"},
}
LAYERS = {
    "I-WALL-WOOD": (34, 13, "Continuous", "Ханын модон хавтан"),
    "I-WALL-STON": (9, 13, "Continuous", "Ханын чулуун хавтан"),
}
CODES = {m["code"]: k for k, m in MATS.items()}
SKIRT = 80
GROOVE, PANEL = 100, 600            # модон хавтан: ховил, хавтангийн өргөн
STONE_W, STONE_H = 1200, 600

# ---------- Хүсэлтийг таних ----------
WOOD = ["мод!", "модон", "модоор", "модтой", "mod!", "modon", "modoor", "modtoi", "wood", "рейк", "reik"]
STONE = ["чулуу", "chuluu", "chuluun", "гантиг", "gantig", "marble", "stone"]
WALL = ["хана", "ханы", "hana", "hani", "дэлгээс", "delgees", "wall"]
PANEL_WORDS = ["хавтан", "havtan", "khavtan", "панел", "panel", "өнгөлгөө", "ungulguu", "ongolgoo", "өнгөлгө", "ongolgo"]
NICE = ["гоё", "goyo", "goyu", "орчин үе", "orchin ue", "модерн", "modern", "загварлаг", "zagvarlag", "дизайн", "design", "dizain"]
VERBS = ["болго", "bolgo", "оруул", "oruul", "оролц", "orolts", "oroltsuul", "нэм", "nem", "хий", "hii", "тавь", "tavi", "наа", "naa",
         "ашигла", "ashigla", "хэрэглэ", "heregle", "зас", "zas", "өөрчил", "uurchil", "oorchil", "соль", "soli", "өнгөл", "ongol"]
REMOVE = ["хас", "has!", "hasaj", "hasah", "hasaad", "устга", "ustga", "арилга", "arilga", "авч хая", "avch haya", "болиул", "boliul"]
OTHER = ["шал!", "шалы", "шала", "shal!", "shali", "shala", "тааз", "taaz", "хаалг", "haalg", "ширээ", "shiree", "сандал", "sandal",
         "паркет", "parket"]        # ханаас өөр зүйлийн материал
ASK = [" вэ", " ve", " юу", " yu", " бэ", " be"]
ROOMS = {"meeting": ["хурлын", "hurliin", "hurlin", "meeting"], "manager": ["захирл", "zahirl", "дарга", "darga", "manager"],
         "reception": ["ресепш", "resepsh", "reception", "хүлээн авах", "huleen avah", "үүдний", "uudnii"],
         "open": ["ажлын", "ajliin", "нээлттэй", "neelttei", "open space"], "corridor": ["коридор", "koridor", "corridor"],
         "kitchen": ["гал тогоо", "gal togoo", "кофе", "kofe"], "storage": ["агуулах", "aguulah"]}
ROOM_MN = {"meeting": "хурлын өрөө", "manager": "захирлын өрөө", "reception": "хүлээн авах", "open": "ажлын талбай",
           "corridor": "коридор", "kitchen": "гал тогоо", "storage": "агуулах"}


def parse(c, has):
    """Хүсэлтийг задлана: {'add': ['wood', 'stone:meeting'], 'remove': [...]}; ханын өнгөлгөөний хүсэлт биш бол None.
    has(үгс): main-ийн _has. c: жижиг үсгээр."""
    wall = has(WALL) or has(PANEL_WORDS)
    if re.search(r"\d+\s*[*xх]\s*\d+", c) or (has(OTHER) and not has(WALL)):
        return None
    if any(re.search(re.escape(a) + r"[\s?.!]*$", c) for a in ASK):
        return None
    mats = [m for m, words in (("wood", WOOD), ("stone", STONE)) if has(words)]
    if has(REMOVE) and mats and not has(["оруул", "oruul", "оролц", "orolts", "нэм", "nem"]):
        return {"add": [], "remove": mats}
    if not has(VERBS):
        return None
    if not mats:
        if not (wall and (has(NICE) or has(PANEL_WORDS))):
            return None
        mats = ["wood", "stone"]
    elif not (wall or has(NICE)):
        return None
    rooms = [k for k, words in ROOMS.items() if has(words)]
    return {"add": [f"{m}:{r}" for m in mats for r in rooms] if rooms else mats, "remove": []}


def clean(value):
    """Хадгалсан утгаас зөвхөн таньдаг хэсгийг үлдээнэ."""
    out = []
    for v in value if isinstance(value, (list, tuple)) else []:
        m, _, r = str(v).partition(":")
        if m in MATS and (not r or r in ROOMS) and v not in out:
            out.append(str(v))
    return out


def merge(old, req):
    """Өмнөх сонголт дээр шинэ хүсэлтийг тусгана."""
    old = [v for v in clean(old) if v.split(":")[0] not in req["remove"]]
    return clean(old + req["add"])


# ---------- Хана сонгох ----------
def _free(t):
    """Ханын нүүрний хэдэн хувь нь ил харагдах вэ (хаалга, цонх, өндөр тавилгыг хассан)."""
    import jarvis_elev as EL
    import jarvis_plan
    w = t["wall"]
    busy = [(a, b) for _, a, b in w["open"]] + [(a, b) for n, a, b, _ in w["items"] if n in EL.TALL or n in ("_counter", "_kitchen")]
    return sum(b - a for a, b in jarvis_plan._subtract(0, w["L"], busy)) / max(1.0, w["L"])


def choose(plan, walls):
    """Дэлгээсний жагсаалтаас онцлох ханыг сонгож t["mat"], t["tag"]-ийг тавина. Нойтон өрөө, шилэн хаалт, ихэнх нь
    хаалга, цонх, шүүгээгээр халхлагдсан ханыг авахгүй. Гарах зам (коридор, үүд)-д модыг өөрөө сонгохгүй."""
    want = clean(plan.get("accent"))
    if not want:
        return []
    picked = []

    def pick(mat, group, limit, named=False):
        rooms = {}
        done = set() if named else {(t["level"], t["idx"]) for t in picked}      # нэг өрөөнд нэг онцлох хана
        for t in group:
            if (t["level"], t["idx"]) in done:
                continue
            if t["wet"] or t["wall"]["glass"] or t.get("mat") or t["wall"]["L"] < 1400:
                continue
            f = _free(t)
            if f < 0.55:
                continue
            behind = any(n in ("_boss_set", "_front_desk") for n, *_ in t["wall"]["items"])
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
        of = lambda k: [t for t in lv if t["kind"] == k]
        for v in [v for v in want if ":" in v]:          # хэрэглэгч өрөөг нь нэрлэсэн
            m, r = v.split(":")
            pick(m, of(r), 99, named=True)
        plain = [v for v in want if ":" not in v]
        if "stone" in plain:                              # чулуу: хамгийн түрүүнд харагдах нэг хана
            next((1 for k in ("reception", "open", "corridor", "meeting", "manager", "other") if pick("stone", of(k), 1)), 0)
            if "wood" not in plain:
                pick("stone", of("meeting"), 1)
        if "wood" in plain:                               # мод: захирлын болон хурлын өрөө (дулаан, дуу шингээнэ)
            n = pick("wood", of("manager"), 2) + pick("wood", of("meeting"), 2)
            if not n or "stone" not in plain:
                pick("wood", of("open") or of("other"), 1)
    return sorted(picked, key=lambda t: t["n"])


def names(walls=()):
    """Материалын хүснэгтийн нэр: {код: нэр}, аль дэлгээс дээр байгаатай нь."""
    out = {}
    for k, m in MATS.items():
        n = [f"{t['n']:02d}" for t in walls if t.get("mat") == k]
        out[m["code"]] = m["name"] + (" (дэлгээс " + ", ".join(n[:6]) + ("..." if len(n) > 6 else "") + ")" if n else "")
    return out


def report(picked, ceil, quantities, side_mn):
    """Хэрэглэгчид хэлэх мөрүүд: аль өрөөний аль хана, ямар материал, хэдэн м²."""
    return [f"• Дэлгээс {t['n']:02d}: {t['room']}, {side_mn[t['side']]} хана, {MATS[t['mat']]['short']} ({t['tag']}), "
            f"{quantities(t['wall'], t['wet'], ceil, t['mat']).get(t['tag'], 0):.1f} м²" for t in picked]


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


def pattern(S, mat, L, ceil, boxes, sc):
    """Дэлгээс дээр хавтангийн бодит заадлыг зурна. boxes: хаалга, цонх, тавилга, бичгийн эзлэх хэсэг."""
    lay = MATS[mat]["layer"]

    def v(x, z0, z1):
        for a, b in _cut(z0, z1, x, boxes, True):
            S.line(lay, (x, a), (x, b))

    def h(z, x0, x1):
        for a, b in _cut(x0, x1, z, boxes, False):
            S.line(lay, (a, z), (b, z))
    if mat == "wood":
        step = GROOVE if sc <= 50 else PANEL              # жижиг масштабт зөвхөн хавтангийн заадас
        off = (L % PANEL) / 2                              # тэгш хэмтэй хуваалт
        x = off % step
        while x < L - 1:
            if x > 1:
                v(x, SKIRT, ceil)
            x += step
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
