"""JARVIS: ханын обой. 22 загвар (өнгөн товгор, даавуун, геометр, цэцэг навчит, сонгодог, бүтэн ханын зураг), 9 өнгө.

plan["papers"] = {"v": тоо, "rooms": {"давхар|нэр|дэс": "damask/grey" эсвэл "none"}}; ганц ханынх нь "давхар|нэр|дэс|тал" түлхүүрээр, өрөөнийхөөс давуу
(jarvis_wallpaint-тай ижил түлхүүр). "papers"-гүй хуучин зураг өөрчлөгдөхгүй. Унтлагын өрөөнд орны толгой талын хана тансаг хавтантай (jarvis_walls)
үлдэж, бусад хананд нь обой орно. Нойтон өрөө, шилэн хананд обой наахгүй. Тааз эмульстэй.

tile() нэг загварын давтагдах хэсгийг мм-ээр өгнө: дэлгээс (draw), рендер ба SketchUp (image) бүгд үүнийг зурна.
Рулон: 1 м өргөн, 15 м урт. rolls() зурвас бүрийг огтолж, рулонд багтаан тоолно.
"""
import math
import random
import re

ROLL_W, ROLL_L = 1000, 15000     # нэг рулон, мм
TRIM = 100                       # зурвас бүрийн дээд, доод талын огтлох нөөц
LAYER = "I-WALL-PAPR"
SIDES = ("back", "right", "front", "left")

GROUPS = {"plain": "Өнгөн товгор", "textile": "Даавуун гадаргуутай", "geo": "Геометр", "floral": "Цэцэг навчит", "classic": "Сонгодог хээтэй", "mural": "Бүтэн ханын зураг"}
COLORS = {   # нэр, дэвсгэр, хээ, хоёрдогч хээ, таних үгс
    "white": ("цагаан", "F1EEE7", "DAD4C8", "C6BEAF", ["цагаан", "tsagaan", "cagaan", "white"]),
    "beige": ("шаргал", "E6DBC8", "CDBB9C", "B49D78", ["шаргал", "shargal", "бэж", "beige", "bej!", "элсэн", "elsen", "крем", "krem"]),
    "grey": ("саарал", "D3D2CE", "B3B2AE", "8F8F8D", ["саарал", "saaral", "grey", "gray"]),
    "green": ("ногоон", "CDD3C2", "9BA98A", "6F8063", ["ногоон", "nogoon", "green"]),
    "blue": ("цэнхэр", "CCD6DC", "95A9B6", "5F7889", ["цэнхэр", "tsenher", "tsenhar", "cenher", "хөх", "huh!", "hoh!", "blue"]),
    "pink": ("ягаан", "E8D5CE", "CFA79C", "AD7E73", ["ягаан", "yagaan", "pink"]),
    "yellow": ("шар", "EBDDB2", "D3BA74", "AE9148", ["шар!", "shar!", "алтлаг", "altlag", "yellow"]),
    "brown": ("бор", "C9B39C", "9F8267", "755A43", ["бор!", "bor!", "хүрэн", "huren", "hvren", "brown"]),
    "dark": ("бараан", "3A4148", "5E676D", "A08A5E", ["бараан", "baraan", "хар!", "har!", "dark", "black"]),
}
TYPES = {   # түлхүүр: нэр, бүлэг, дэвсгэрийн бүтэц, хээний давталт (өндөр мм, 0 = тааруулахгүй), анхны өнгө, таних үгс
    "linen": {"name": "Маалинган нэхээс", "g": "plain", "base": "linen", "rep": 0, "c": "beige", "words": ["маалинг", "maaling", "linen"]},
    "stucco": {"name": "Шавардлага шиг товгор", "g": "plain", "base": "stucco", "rep": 0, "c": "white", "words": ["товгор", "tovgor", "шавардлага шиг", "shavardlaga shig"]},
    "stria": {"name": "Нарийн босоо судал", "g": "plain", "base": "stria", "rep": 0, "c": "grey", "words": ["нарийн судал", "nariin sudal", "нарийн босоо", "nariin bosoo"]},
    "silk": {"name": "Торгон гялгар", "g": "textile", "base": "silk", "rep": 0, "c": "beige", "words": ["торго", "torgo", "silk", "гялгар", "gyalgar"]},
    "grass": {"name": "Ургамлын эслэг", "g": "textile", "base": "grass", "rep": 0, "c": "green", "words": ["эслэг", "esleg", "grasscloth", "сүрэл", "surel"]},
    "jute": {"name": "Бүдүүн нэхээстэй даавуу", "g": "textile", "base": "jute", "rep": 0, "c": "brown", "words": ["даавуу", "daavuu", "бүдүүн нэхээс", "buduun neheest", "jute"]},
    "stripe": {"name": "Өргөн босоо зураас", "g": "geo", "base": "paper", "rep": 0, "c": "blue", "words": ["зураас", "zuraas", "судалтай", "sudaltai", "stripe"]},
    "zigzag": {"name": "Зигзаг", "g": "geo", "base": "paper", "rep": 250, "c": "grey", "words": ["зигзаг", "zigzag", "шеврон", "chevron"]},
    "rhomb": {"name": "Ромбон тор", "g": "geo", "base": "paper", "rep": 500, "c": "white", "words": ["ромб", "romb", "diamond"]},
    "honey": {"name": "Зургаан өнцөгт тор", "g": "geo", "base": "paper", "rep": 433, "c": "dark", "words": ["зургаан өнцөг", "zurgaan untsug", "zurgaan ontsog", "зөгийн үүр", "zugiin uur"]},
    "fan": {"name": "Арт-деко дэвүүр", "g": "geo", "base": "paper", "rep": 250, "c": "green", "words": ["дэвүүр", "devuur", "арт деко", "арт-деко", "art deko", "art-deko", "art deco"]},
    "leaf": {"name": "Навчит мөчир", "g": "floral", "base": "paper", "rep": 640, "c": "green", "words": ["мөчир", "muchir", "mochir", "навчит", "navchit", "навчтай", "navchtai", "leaf"]},
    "bloom": {"name": "Том цэцэг", "g": "floral", "base": "paper", "rep": 640, "c": "pink", "words": ["том цэцэг", "tom tsetseg", "цэцэгтэй", "tsetsegtei", "цэцэгт!", "tsetsegt!", "цэцэг", "tsetseg", "цэцгэн", "tsetsgen", "flower"]},
    "palm": {"name": "Халуун орны навч", "g": "floral", "base": "paper", "rep": 700, "c": "white", "words": ["халуун орн", "haluun orn", "пальм", "palm", "далдуу", "dalduu", "тропик", "tropik"]},
    "meadow": {"name": "Жижиг цэцэг", "g": "floral", "base": "paper", "rep": 500, "c": "yellow", "words": ["жижиг цэцэг", "jijig tsetseg", "бяцхан цэцэг", "byatshan tsetseg", "хээрийн цэцэг", "heeriin tsetseg"]},
    "damask": {"name": "Дамаск", "g": "classic", "base": "silk", "rep": 640, "c": "grey", "words": ["дамаск", "damask"]},
    "ogee": {"name": "Долгион тор, медальон", "g": "classic", "base": "paper", "rep": 400, "c": "blue", "words": ["медальон", "medalion", "medallion", "долгион тор", "dolgion tor"]},
    "alkhan": {"name": "Алхан хээ", "g": "classic", "base": "linen", "rep": 250, "c": "brown", "words": ["алхан", "alhan", "alkhan", "монгол хээ", "mongol hee"]},
    "hills": {"name": "Манантай уулс", "g": "mural", "base": "paper", "rep": 0, "c": "blue", "words": ["уул", "uul!", "uuls", "uultai", "uulan", "mountain"]},
    "birch": {"name": "Хусан төгөл", "g": "mural", "base": "paper", "rep": 0, "c": "grey", "words": ["хусан", "husan", "хус!", "hus!", "ой мод", "oi mod", "төгөл", "tugul", "togol"]},
    "ink": {"name": "Усан будгийн урсгал", "g": "mural", "base": "paper", "rep": 0, "c": "beige", "words": ["усан будаг", "usan budag", "усан будгийн", "usan budgiin", "абстракт", "abstrakt", "abstract"]},
    "steppe": {"name": "Тал нутаг, нар", "g": "mural", "base": "paper", "rep": 0, "c": "yellow", "words": ["тал нут", "tal nut", "хээр тал", "heer tal"]},
}
KEYS = list(TYPES)
CODE = {k: f"ОБ-{i}" for i, k in enumerate(TYPES, 1)}
POOL = {    # хэв маягт зохих обой; унтлагын өрөө бүрд ээлжилнэ
    "scandinavian": ("leaf/grey", "linen/white", "meadow/beige", "rhomb/white", "stripe/blue"), "warm_minimal": ("linen/beige", "stucco/white", "grass/beige", "silk/white"),
    "japandi": ("grass/beige", "linen/white", "stria/beige", "leaf/beige"), "organic_modern": ("grass/green", "leaf/green", "stucco/beige", "jute/beige"),
    "luxury_modern": ("silk/beige", "damask/grey", "stria/grey", "ogee/beige"), "modern_classic": ("damask/beige", "ogee/blue", "stripe/beige", "damask/grey"),
    "mongolian": ("alkhan/beige", "linen/beige", "damask/yellow", "jute/brown"), "japanese": ("grass/beige", "linen/beige", "leaf/green"), "hanok": ("linen/white", "grass/beige", "stria/beige"),
    "trend_2026": ("silk/beige", "linen/beige", "stucco/beige", "grass/beige"), "soft_loft": ("jute/grey", "stucco/grey", "zigzag/grey", "linen/grey"), "concrete": ("stucco/grey", "linen/grey", "jute/grey"),
    "tech_gaming": ("honey/dark", "stria/dark", "zigzag/dark"), "mid_century": ("fan/green", "rhomb/yellow", "leaf/yellow", "zigzag/beige"),
    "green_office": ("leaf/green", "grass/green", "linen/white"), "neo_bar": ("fan/dark", "stria/dark", "honey/dark"), "beige_boutique": ("silk/beige", "linen/beige", "fan/beige"),
}


def split(value):
    """"damask/grey" → ("damask", "grey"), танихгүй бол None."""
    k, _, c = str(value or "").partition("/")
    return (k, c if c in COLORS else TYPES[k]["c"]) if k in TYPES else None


def mural(value):
    """Бүтэн ханын зураг эсэх: дээр нь жаазтай зураг өлгөхгүй."""
    return bool(split(value)) and TYPES[split(value)[0]]["g"] == "mural"


def clean(p):
    rooms = p.get("rooms") if isinstance(p, dict) else None
    if not isinstance(rooms, dict):
        return {}
    v = p.get("v")
    out = {str(k)[:80]: "none" if q == "none" else "/".join(split(q)) for k, q in rooms.items() if q == "none" or split(q)}
    return {"v": v if isinstance(v, int) and 0 <= v < 100000 else 0, "rooms": out} if out else {}


def _keys(plan, li):
    import jarvis_wallpaint as WP
    return WP.keys(plan, li)


def rooms(plan):
    """({(давхар, өрөөний дэс, тал): (тэмдэг, утга, ганц хана уу)}, {тэмдэг: утга}). Нойтон, шилэн ханыг jarvis_elev.collect хасна."""
    p = clean(plan.get("papers")).get("rooms") or {}
    at, tags = {}, {}
    for li in range(len(plan["levels"])) if p else ():
        for idx, k in enumerate(_keys(plan, li)):
            for s in SIDES:
                v = p.get(f"{k}|{s}") or p.get(k)
                if v and v != "none":
                    if v not in tags:
                        base = CODE[split(v)[0]]
                        n = sum(t.rstrip("абвгдежз") == base for t in tags.values())      # нэг загвар өөр өнгөөр: ОБ-16, ОБ-16а
                        tags[v] = base + ("абвгдежз"[min(n, 8) - 1] if n else "")
                    at[(li, idx, s)] = (tags[v], v, f"{k}|{s}" in p)
    return at, {t: v for v, t in tags.items()}


def title(value):
    k, c = split(value)
    return f"{TYPES[k]['name']}, {COLORS[c][0]}"


def labels(plan):
    """{"ОБ-16": "Обой: Дамаск, саарал, рулон 1x15 м, хээ 640 мм"}: материалын хүснэгтэд."""
    out = {}
    for t, v in rooms(plan)[1].items():
        q = TYPES[split(v)[0]]
        out[t] = f"Обой: {title(v)}, " + ("ханын хэмжээгээр хэвлэнэ" if q["g"] == "mural" else f"рулон {ROLL_W // 1000}x{ROLL_L // 1000} м" + (f", хээ {q['rep']} мм" if q["rep"] else ""))
    return out


# ---------- Рулоны тооцоо ----------
def _pack(sizes, room):
    """Хэсгүүдийг room урттай савнуудад багтаана (урт нь түрүүлнэ): хэдэн сав."""
    left = []
    for s in sorted(sizes, reverse=True):
        i = next((i for i, r in enumerate(left) if r >= s), None)
        if i is None:
            left.append(room - s)
        else:
            left[i] -= s
    return len(left)


def pieces(t, ceil):
    """Нэг ханын зурвасууд: [(өргөн, огтлох урт)] мм. Хаалга, цонхоор бүтэн халхлагдсан зурваст зөвхөн дээд, доод хэсэг нь."""
    import jarvis_elev as EL
    import jarvis_plan
    import jarvis_acadpro as PR
    import jarvis_walls as WD
    w = t["wall"]
    if t.get("mat") and not w.get("design"):
        return []
    door_h, top = w.get("door_h", PR.DOOR_H), min(EL.SILL + PR.WIN_H, ceil - 50)
    full = [tuple(q) for q in w["glass"]] + [(a, b) for k, a, b in w["open"] if k == "pass"] + ([tuple(q) for q in WD.spans(w["design"])] if w.get("design") else [])
    holes = []
    for k, a, b in w["open"]:
        if k in jarvis_plan.DOORS:
            holes.append((a, b, 0, w.get("garage_h", 2200) if k == "garage" else door_h))
        elif k == "window":
            s = w["win"].get((a, b))
            holes.append((a, b, s["sill"], s["top"]) if s else (a, b, EL.SILL, top))
    rep, out = TYPES[split(w["paper"])[0]]["rep"], []
    for a, b in jarvis_plan._subtract(0, w["L"], full):
        u = a
        while b - u > 20:
            v = min(u + ROLL_W, b)
            for z0, z1 in jarvis_plan._subtract(0, ceil, [(p, q) for x0, x1, p, q in holes if x0 <= u + 1 and x1 >= v - 1]):
                if z1 - z0 > 20:
                    cut = z1 - z0 + TRIM
                    out.append((v - u, math.ceil(cut / rep) * rep if rep else cut))
            u = v
    return out


def rolls(walls, ceil):
    """{тэмдэг: {"value", "m2", "strips", "len", "rolls"}}; бүтэн ханын зурагт "rolls" None. Хаалганы дээд, цонхны доод богино хэсгийг рулоны үлдэгдлээс гаргана."""
    import jarvis_elev as EL
    got = {}
    for t in walls:
        if t["wall"].get("paper"):
            q = got.setdefault(t["paint"], {"value": t["wall"]["paper"], "m2": 0.0, "rows": []})
            q["m2"] += EL.quantities(t["wall"], t["wet"], ceil, t.get("mat"), t["paint"]).get(t["paint"], 0)
            q["rows"] += pieces(t, ceil)
    out = {}
    for tag, q in got.items():
        if q["m2"] <= 0:
            continue
        cuts = []
        for n in sorted({n for _, n in q["rows"]}, reverse=True):      # 1 м-ээс нарийн захын хэсгүүдийг нэг зурвасаас хувааж авна
            cuts += [n] * _pack([w for w, m in q["rows"] if m == n], ROLL_W)
        mural = TYPES[split(q["value"])[0]]["g"] == "mural"
        out[tag] = {"value": q["value"], "m2": q["m2"], "strips": len(cuts), "len": max(cuts, default=0), "short": sum(n < max(cuts) for n in cuts), "rolls": None if mural else _pack(cuts, ROLL_L)}
    return out


def _need(q):
    return f"{q['m2']:.1f} м², ханын хэмжээгээр захиална" if q["rolls"] is None else f"{q['m2']:.1f} м², {q['strips'] - q['short']} бүтэн зурвас ({q['len'] / 1000:.2f} м)" + (f", {q['short']} богино зурвас (хаалга, цонхны дээд доод)" if q["short"] else "") + f": {q['rolls']} рулон"


def rows(plan, walls, ceil):
    """Материалын хүснэгтэд нэмэх мөрүүд: [("", "ОБ-16: ... зурвас", "3 рулон")]."""
    return [("", f"{t}: {q['strips']} зурвас, огтлох нөөц {TRIM} мм орсон", f"{q['rolls']} рулон") for t, q in rolls(walls, ceil).items() if q["rolls"]]


def report(plan, walls, ceil):
    """Хэрэглэгчид: обой бүр аль өрөөнд, хэдэн рулон."""
    where = {}
    for t in walls:
        if t["wall"].get("paper") and pieces(t, ceil):
            where.setdefault(t["paint"], {}).setdefault(t["room"], []).append(t["n"])
    return [f"{t} {title(q['value'])}: {', '.join(f'{r} (дэлгээс ' + ', '.join(f'{n:02d}' for n in ns) + ')' for r, ns in where.get(t, {}).items())}; {_need(q)}" for t, q in rolls(walls, ceil).items()]


NOTE = "Рулоны тоонд нөөц рулон ороогүй. Хэмжээг газар дээр нь шалгаж, нэг цувралын (batch) рулон аваарай."


# ---------- Сонгох ----------
def _seed(plan):
    import jarvis_kitchen as KT
    return KT.seed(plan)


def pick(style, n):
    pool = POOL.get(style) or POOL["scandinavian"]
    return pool[n % len(pool)]


def auto(plan, style, v=0):
    """Шинэ айлын зураг: унтлагын өрөө бүрд хэв маягт нь зохисон, хоорондоо өөр обой. Орны ард загвартай хавтан үлдэнэ."""
    import jarvis_elev as EL
    import jarvis_finish as FN
    got, sd = {}, _seed(plan) + v
    for li, lv in enumerate(plan["levels"]):
        for k, r in zip(_keys(plan, li), lv["rooms"]):
            if FN.zone(plan, EL._kind(r["name"]), r["name"]) == "bedroom":
                got[k] = pick(style, sd + len(got))
    if got:
        plan["papers"] = {"v": v, "rooms": got}
    return plan


def apply(plan, want, walls, style):
    """Хүсэлтийг тусгасан (papers, тайлбар). Болохгүй бол (None, шалтгаан). walls: jarvis_elev.collect."""
    import jarvis_walls as WD
    old = clean(plan.get("papers")) or {"v": 0, "rooms": {}}
    new, v = dict(old["rooms"]), old["v"] + 1
    key_of = lambda t: _keys(plan, t["level"])[t["idx"]]
    bed = lambda t: any(n == "_bed" for n, *_ in t["wall"]["items"])
    zones, nums = want["rooms"] or ([] if want["bed"] else ["bedroom"]), want.get("walls") or []
    dry = [t for t in walls if (not t["wet"] or t["wall"].get("design")) and not (t["wall"]["glass"] and sum(b - a for a, b in t["wall"]["glass"]) > 0.9 * t["wall"]["L"])]
    if nums:
        there = [t for t in dry if t["n"] in nums]
    elif want["do"] in ("drop", "next") and not want["rooms"] and not want["bed"]:
        there = [t for t in dry if t["wall"].get("paper")]
    else:
        there = [t for t in dry if "*" in zones and WD.zone_of(t) not in ("kitchen", "storage") or not zones or WD.zone_of(t) in zones]      # гал тогоо, агуулахад зөвхөн нэрлэвэл
    mural = want["key"] and TYPES[want["key"]]["g"] == "mural"
    if want["bed"] and not nums:
        there = [t for t in there if bed(t)]
    if not there:
        return None, "Энэ зурагт обойтой хана алга." if want["do"] in ("drop", "next") else "Обой наах хуурай хана энэ зурагт олдсонгүй. Ариун цэврийн өрөө, гал тогооны плитатай хана, шилэн хаалтад обой наадаггүй."
    if mural and not nums and not want["bed"]:             # зураг нэг хананд: орны ард, үгүй бол өрөөний хамгийн задгай хана
        best = {}
        for t in there:
            q = (bed(t), -sum(b - a for _, a, b in t["wall"]["open"]) + t["wall"]["L"])
            if (t["level"], t["idx"]) not in best or q > best[(t["level"], t["idx"])][0]:
                best[(t["level"], t["idx"])] = (q, t)
        there = [t for _, t in best.values()]
    one = bool(nums or want["bed"] or mural)
    if want["do"] == "drop":
        for t in there:
            k = key_of(t)
            if one:
                new[f"{k}|{t['side']}"] = "none"
            else:
                for q in (k, *(f"{k}|{s}" for s in SIDES)):
                    new.pop(q, None)
        return {"v": v, "rooms": new}, ""
    order = list(dict.fromkeys(key_of(t) for t in there))
    now = {}
    for t in there:
        if t["wall"].get("paper"):
            now.setdefault(key_of(t), t["wall"]["paper"])
    for t in there:
        k, i = key_of(t), order.index(key_of(t))
        if want["key"]:
            val = f"{want['key']}/{want['color'] or TYPES[want['key']]['c']}"
        elif want["do"] == "next" or k not in now:
            pool = list(POOL.get(style) or POOL["scandinavian"])
            n = pool.index(now[k]) + 1 if now.get(k) in pool else _seed(plan) + i + (v if k in now else 0)
            val = pool[n % len(pool)]
            val = f"{split(val)[0]}/{want['color']}" if want["color"] else val
        else:
            val = f"{split(now[k])[0]}/{want['color'] or split(now[k])[1]}"
        if one:
            new[f"{k}|{t['side']}"] = val
        else:
            for s in SIDES:
                new.pop(f"{k}|{s}", None)
            new[k] = val
    return {"v": v, "rooms": new}, ""


def headboard(plan):
    """Ханын загваргүй хуучин зураг: унтлагын өрөөнд обой орвол орны ард нь тансаг хавтан тавина, бусад өрөөний хана хэвээр."""
    import jarvis_walls as WD
    if not plan.get("wallart"):
        plan["wallart"] = {"v": random.randrange(1000), "rooms": {z: "none" for z in WD.ORDER if z != "bedroom"}, "new": 2}


# ---------- Хүсэлт ----------
WORDS = ["обой", "обои", "oboi", "oboy", "wallpaper"]
COUNT = ["рулон", "rulon", "urlon", "roll", "тооц", "toots", "хэдэн", "heden", "хэд!", "hed!", "бодо", "bodo"]
SHOW = ["харуул", "haruul", "үзүүл", "uzuul", "vzuul", "жагсаа", "jagsaa", "хувилбар", "huvilbar", "төрөл", "turul", "torol", "сонголт", "songolt", "каталог", "katalog", "ямар", "yamar", "юу", "yu!", "uu!", "уу!"]
SET = ["болго", "bolgo", "соль", "soli", "сонгоё", "songoy", "сонго!", "songo!", "сонгоод", "songood", "сонгоно", "songono", "songoorei", "сонгоорой", "тавь", "tavi", "тави", "оруул", "oruul", "хий", "hii", "нэм", "nem", "авъя", "avya", "авья", "зур!", "zur!", "наа", "naa", "нааж", "naaj"]
NEXT = ["өөр", "uur", "oor!", "өөрөөр", "ondoo", "өөрчил", "uurchil", "oorchil", "дараагийн", "daraagiin"]
DROP = ["хас!", "has!", "хасаа", "hasaa", "hasaj", "hasah", "устга", "ustga", "арилга", "arilga", "болиул", "boliul", "обойгүй", "oboigui", "oboigvi"]
ALL = ["бүх", "buh", "bvh", "bugd", "бүгд", "бүхий"]
MORE = {"corridor": ["коридор", "koridor"], "open": ["ажлын талбай", "ajliin talbai"]}


def named_type(c, has):
    """"jijig tsetseg" нь "tsetseg"-ээс, тусгай нэр нь ерөнхийгөөс түрүүнд."""
    return next((k for k in ("meadow", "ink", "honey", "ogee", "stucco", "stria", *TYPES) if has(TYPES[k]["words"])), None)


def _color(c, has):
    c = re.sub(r"\b(?:усан|usan)\s+\w+", " ", c)
    return next((k for k in COLORS if has(COLORS[k][4])), None)


def request(c, has, shown=False):
    """{'do': show|set|next|drop|count, 'key', 'color', 'rooms': [бүс], 'bed': орны ард уу, 'walls': [дэлгээсний дугаар]}, обойн тухай биш бол None.
    shown: сая жагсаалтыг харуулсан, "5-iig songo" гэвэл обойны дугаар."""
    import jarvis_elev as EL
    import jarvis_walls as WD
    m = re.search(r"\b(\d{1,2})\s*-?\s*(?:р|r|ыг|ийг|iig|yg|дугаар|dugaar)\b(?!\s*(?:давхар|давхр|davhar|davhr|өрөө|uruu|oroo|delgees|дэлгээс))", c)
    short = shown and m and len(c.split()) <= 4 and has(["сонго", "songo", "авъя", "avya", "авья", "тавь", "tavi", "naa", "наа"])
    if not has(WORDS) and not short or re.search(r"\d\s*[*xх]\s*\d", c) and not has(COUNT):      # хэмжээтэй бол шинэ зургийн хүсэлт
        return None
    walls = EL.numbers(c)
    zones = [z for z, ws in {**WD.ROOMS, **MORE}.items() if has(ws)] or (["*"] if has(ALL) else [])
    out = {"do": "show", "key": named_type(c, has), "color": _color(c, has), "rooms": zones, "bed": has(WD.BEHIND[WD.BED]), "walls": walls}
    if m and not walls and 1 <= int(m.group(1)) <= len(TYPES) and has(SET + ["сонго", "songo"]):
        return dict(out, do="set", key=KEYS[int(m.group(1)) - 1])
    if has(DROP):
        return dict(out, do="drop")
    if has(NEXT) and not out["key"] and not out["color"]:
        return dict(out, do="next")
    if has(SET) and not has(["харуул", "haruul"]):
        return dict(out, do="set")
    if has(COUNT) and not has(SHOW[6:14]):
        return dict(out, do="count")
    return out


def named(c, has):
    """Шинэ зургийн хүсэлтэд: {"key","color"}, "no" (обойгүй), обой дурдаагүй бол None. Өнгийг зөвхөн обойтой нэг хэсгээс авна."""
    if has(["обойгүй", "oboigui", "oboigvi"]):
        return "no"
    part = next((p for p in re.split(r"[,.;]", c) if re.search(r"обо[йи]|obo[iy]", p)), None)
    if part is None:
        return None
    near = re.split(r"\b(?:baishin|байшин)\w*", part)[-1]
    local = lambda ws: any(re.search(r"(?<!\w)" + re.escape(w.rstrip("!")) + (r"(?!\w)" if w.endswith("!") else ""), near) for w in ws)
    return {"do": "set", "key": named_type(near, local), "color": _color(near, local), "rooms": [], "bed": False, "walls": []}


def listing(now=None):
    out, last = [], None
    for i, (k, q) in enumerate(TYPES.items(), 1):
        if q["g"] != last:
            last = q["g"]
            out.append(f"{GROUPS[last]}:")
        out.append(f"{i}. {q['name']}" + (f" ← одоо: {', '.join(now[k])}" if now and k in now else ""))
    return "\n".join(out) + "\nӨнгө: " + ", ".join(v[0] for v in COLORS.values()) + "."


# ---------- Хээ ----------
def _lens(x, y, n, w, turn, bend=0.0, k=9):
    """Навч: (x, y)-ээс turn градус руу n урт, w өргөн."""
    a = math.radians(turn)
    side = [(n * i / k, w / 2 * math.sin(math.pi * (i / k) ** 0.85)) for i in range(k + 1)]
    pts = [(u, v + bend * (u / n) ** 2) for u, v in side] + [(u, -v + bend * (u / n) ** 2) for u, v in side[-2:0:-1]]
    return [(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)) for u, v in pts]


def _rose(x, y, r, n, deep=0.25, turn=0.0):
    k = n * 8
    return [(x + r * (1 - deep + deep * abs(math.cos(n * t / 2))) * math.cos(t + turn), y + r * (1 - deep + deep * abs(math.cos(n * t / 2))) * math.sin(t + turn)) for t in (2 * math.pi * i / k for i in range(k))]


def _ring(x, y, r, k=28):
    return [(x + r * math.cos(2 * math.pi * i / k), y + r * math.sin(2 * math.pi * i / k)) for i in range(k)]


def tile(key):
    """(өргөн, өндөр, хэлбэрүүд): давтагдах хэсэг мм-ээр, y дээшээ. Хэлбэр: (цэгүүд, өнгө 0-2, зураасны өргөн эсвэл 0 = дүүргэсэн, дэлгээс дээр зурах уу).
    Өргөн нь 1 м рулонд бүхлээр хуваагдана: зурвасын заадас дээр хээ тасрахгүй."""
    S = []
    fill = lambda pts, tone=1, cad=False: S.append((pts, tone, 0, cad))
    line = lambda pts, tone=1, w=5, cad=False: S.append((pts, tone, w, cad))
    if key == "stripe":
        fill([(0, 0), (100, 0), (100, 200), (0, 200)])
        for x in (6, 94):
            line([(x + (8 if x > 50 else -8) * 2, 0), (x + (8 if x > 50 else -8) * 2, 200)], 2, 3)
        return 200, 200, S
    if key == "zigzag":
        for y, t, w in ((60, 1, 46), (150, 2, 10)):
            line([(-250, y + 125), (0, y), (250, y + 125), (500, y), (750, y + 125)], t, w)
        line([(0, 60), (250, 185), (500, 60)], 1, 0.1, True)
        return 500, 250, S
    if key == "rhomb":
        for y in (0, 500):
            line([(0, y), (125, y + 250), (250, y), (125, y - 250), (0, y)], 1, 7)
        line([(125, 0), (250, 250), (125, 500), (0, 250), (125, 0)], 1, 7, True)
        for x, y in ((125, 250), (0, 0)):
            fill([(x, y - 70), (x + 35, y), (x, y + 70), (x - 35, y)], 2)
        return 250, 500, S
    if key == "honey":
        s, h = 250 / math.sqrt(3), 433
        for cx, cy in ((0, 0), (125, h / 2)):
            for r, t, w in ((1.0, 2, 6), (0.72, 1, 4)):
                p = [(cx + r * s * math.sin(math.radians(60 * i)), cy + r * s * math.cos(math.radians(60 * i))) for i in range(7)]
                line(p, t, w, r == 1.0)
        return 250, h, S
    if key == "fan":
        for cx, cy in ((250, 125), (0, 0)):
            for r, t in ((250, 0), (205, 0), (160, 0), (115, 0), (70, 1)):
                fill(_ring(cx, cy, r, 60), t)
                line(_ring(cx, cy, r - 5, 60) + _ring(cx, cy, r - 5, 60)[:1], 1 if r != 250 else 2, 7)
            arc = [(cx + 250 * math.cos(math.radians(a)), cy + 250 * math.sin(math.radians(a))) for a in range(30, 151, 15)]
            S.append((arc, 2, 0.1, True))
        return 500, 250, S
    if key == "leaf":
        for x0, y0, d in ((125, 0, 1), (375, 320, -1)):
            stem = [(x0 + 34 * math.sin(2 * math.pi * (y + y0) / 640), y) for y in range(-40, 700, 40)]
            line(stem, 2, 5)
            S.append(([p for p in stem if 0 <= p[1] <= 640], 2, 0.1, True))
            for i in range(8):
                y = 80 * i + 10
                x, s = x0 + 34 * math.sin(2 * math.pi * (y + y0) / 640), 1 if i % 2 else -1
                fill(_lens(x, y, 118, 46, 90 - s * 48, s * -10), 1 + (i % 4 == d % 4), i % 4 == 0)
        return 500, 640, S
    if key == "bloom":
        for x, y, r in ((150, 190, 125), (395, 505, 105)):
            for a in (200, 250, 330, 20, 100):
                fill(_lens(x + r * 0.6 * math.cos(math.radians(a)), y + r * 0.6 * math.sin(math.radians(a)), r * 1.05, r * 0.42, a, 12), 2, a in (250, 20))
            for q, n, t in ((1.0, 7, 1), (0.74, 6, 0), (0.66, 6, 1), (0.42, 5, 0), (0.35, 5, 2)):
                fill(_rose(x, y, r * q, n, 0.2, q * 3), t, q == 1.0)
        for x, y, r in ((360, 130, 34), (110, 510, 38)):
            fill(_rose(x, y, r, 5, 0.3), 1, True)
            fill(_ring(x, y, r * 0.3), 2)
        return 500, 640, S
    if key == "palm":
        for x, y, turn, n, t in ((120, 40, 62, 420, 1), (420, 330, 118, 380, 2), (330, 20, 95, 260, 1)):
            a = math.radians(turn)
            for i in range(11):
                f = (i + 1) / 12
                px, py = x + n * f * math.cos(a), y + n * f * math.sin(a)
                for s in (1, -1):
                    fill(_lens(px, py, n * 0.42 * math.sin(math.pi * (0.18 + 0.72 * f)), 19, turn + s * (62 - 28 * f), -s * 14, 7), t)
            line([(x, y), (x + n * math.cos(a), y + n * math.sin(a))], t, 6)
            out = [(x, y)] + [(x + n * f * math.cos(a) - s * n * 0.33 * math.sin(math.pi * f) * math.sin(a), y + n * f * math.sin(a) + s * n * 0.33 * math.sin(math.pi * f) * math.cos(a)) for s, fs in ((1, (0.2, 0.4, 0.6, 0.8, 1)), (-1, (0.8, 0.6, 0.4, 0.2))) for f in fs] + [(x, y)]
            S.append((out, t, 0.1, True))
            S.append(([(x, y), (x + n * math.cos(a), y + n * math.sin(a))], t, 0.1, True))
        return 500, 700, S
    if key == "meadow":
        for i, (x, y) in enumerate(((70, 60), (300, 110), (190, 260), (430, 300), (90, 400), (330, 430))):
            line([(x, y), (x - 8, y - 45), (x + 4, y - 88)], 2, 3)
            fill(_lens(x - 6, y - 55, 42, 13, 40), 2)
            fill(_lens(x - 6, y - 65, 38, 12, 140), 2)
            fill(_rose(x, y, 27 if i % 2 else 21, 5, 0.45, i), 1, i % 2 == 0)
            fill(_ring(x, y, 6, 12), 2)
        return 500, 500, S
    if key == "damask":
        for cx, cy in ((125, 160), (375, 480)):
            for s in (1, -1):
                for a, n, w, bx, by in ((78, 128, 42, 6, 28), (48, 122, 40, 12, 14), (18, 104, 36, 12, 0), (-24, 100, 34, 10, -18), (-58, 118, 32, 8, -30)):
                    fill(_lens(cx + s * bx * 1.3, cy + by * 1.3, n * 1.3, w * 1.25, a if s > 0 else 180 - a, s * 16), 1, a in (48, -24))
                curl = [(cx + s * (78 + 34 * math.cos(q / 3) * (1 - q / 26)), cy - 150 + 34 * math.sin(q / 3) * (1 - q / 26)) for q in range(20)]
                line(curl, 1, 9)
            fill(_lens(cx, cy + 8, 200, 62, 90), 1, True)
            fill(_lens(cx, cy + 40, 125, 26, 90), 0)
            fill(_lens(cx, cy - 6, 185, 50, -90), 1, True)
            fill(_rose(cx, cy, 34, 6, 0.3), 2)
            fill(_ring(cx, cy, 11), 0)
        return 500, 640, S
    if key == "ogee":
        ys = [400 * i / 24 for i in range(25)]
        a = [(62.5 + 62.5 * math.cos(2 * math.pi * y / 400), y) for y in ys]
        b = [(250 - x, y) for x, y in a]
        for c in (a, b):
            line(c, 1, 12)
            line([(x, y) for x, y in c], 0, 3)
            S.append((c[::2], 1, 0.1, True))
        for x, y in ((125, 200), (0, 0)):
            for s in range(6):
                fill(_lens(x, y, 74 if s % 3 else 100, 26, 90 + 60 * s), 1)
            fill(_rose(x, y, 24, 6, 0.3), 2, x > 0)
        return 250, 400, S
    if key == "alkhan":
        u = 250 / 8
        for dy, t in ((0.6, 1), ):
            key_ = [(0, 0), (0, 5.4), (6, 5.4), (6, 1.8), (2.6, 1.8), (2.6, 3.6), (4.3, 3.6)]
            line([(x * u + 16, (y + dy) * u) for x, y in key_], t, 13)
            line([(-20, dy * u), (270, dy * u)], t, 13)
            S.append(([(x * u + 16, (y + dy) * u) for x, y in key_], t, 0.1, True))
        line([(-20, 7.2 * u), (270, 7.2 * u)], 2, 4)
        return 250, 250, S
    return 1000, 1000, S                                  # хээгүй: зөвхөн дэвсгэрийн бүтэц


def curves(key, W, H):
    """Бүтэн ханын зургийн гол шугамууд, мм: [(цэгүүд, гүн 0-1)]; рендер, дэлгээс хоёулаа үүнийг зурна."""
    def ridge(n, base, amp, rough):
        rnd = random.Random(31 * n + len(key))
        w = [(rnd.uniform(0.6, 1.4) * 2 ** i, rnd.uniform(0, 6.3), rough ** i) for i in range(6)]
        s = sum(q[2] for q in w)
        return [(W * i / 60, H * (base + amp * sum(g * math.sin(f * 2.2 * (W / 4000) * math.pi * i / 60 + p) for f, p, g in w) / s)) for i in range(61)]
    if key == "hills":
        return [(ridge(n, 0.74 - 0.13 * n, 0.2 - 0.02 * n, 0.55), (n + 1) / 5) for n in range(5)]
    if key == "steppe":
        return [(ridge(n, 0.46 - 0.1 * n, 0.09, 0.3), (n + 1) / 4) for n in range(4)]
    rnd = random.Random(5)
    if key == "birch":
        out = []
        for d, n in ((0.35, 9), (0.65, 6), (1.0, 4)):
            for i in range(max(2, round(n * W / 4000))):
                x, r, tilt = W * (i + rnd.uniform(0.15, 0.85)) / max(2, round(n * W / 4000)), 22 + 58 * d * rnd.uniform(0.8, 1.2), rnd.uniform(-60, 60)
                out.append(([(x - r, 0), (x - r * 0.75 + tilt, H), (x + r * 0.75 + tilt, H), (x + r, 0)], d))
        return out
    return [([(W * i / 40, H * (0.2 + 0.16 * n + 0.12 * math.sin(i / 40 * 5 * W / 4000 + n * 1.1) + 0.05 * math.sin(i / 40 * 13 * W / 4000 + n * 2.3))) for i in range(41)], (n + 1) / 5) for n in range(5)]


# ---------- Өнгөт зураг ----------
_rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
_blend = lambda a, b, t: tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def _noise(size, cells, rnd):
    """Ирмэгээрээ үргэлжилдэг зөөлөн толбо 0-255. cells: (хэвтээ, босоо) нүдний тоо."""
    from PIL import Image
    a, b = max(1, cells[0]), max(1, cells[1])
    src = Image.frombytes("L", (a, b), bytes(rnd.randrange(256) for _ in range(a * b)))
    pad = Image.new("L", (a * 3, b * 3))
    for i in range(3):
        for j in range(3):
            pad.paste(src, (i * a, j * b))
    W, H = size
    return pad.resize(size, Image.BICUBIC, box=(a, b, 2 * a, 2 * b))


def _ground(im, kind, mm, rnd):
    """Дэвсгэрийн бүтэц: зургийг шууд тодруулж, бүдгэрүүлнэ. mm: зургийн хэмжээ."""
    from PIL import Image, ImageChops
    (W, H), (w, h) = im.size, mm
    thread = lambda along, step: _noise((W, H), (max(1, int(w / step)), max(1, int(h / 90))) if along == "v" else (max(1, int(w / 90)), max(1, int(h / step))), rnd)
    layers = {"linen": [("v", 2.6, 0.13), ("h", 2.6, 0.13)], "jute": [("v", 6, 0.26), ("h", 6, 0.26)], "grass": [("h", 3.2, 0.34), ("h", 9, 0.12)], "stria": [("v", 3.5, 0.24), ("v", 14, 0.1)],
              "silk": [("v", 4, 0.08), ("h", 7, 0.07)], "paper": [("v", 2.5, 0.03), ("h", 2.5, 0.03)], "stucco": []}[kind]
    out = [(thread(d, s), k) for d, s, k in layers]
    if kind == "stucco":
        out += [(_noise((W, H), (int(w / 9), int(h / 9)), rnd), 0.1), (_noise((W, H), (int(w / 26), int(h / 26)), rnd), 0.09)]
    if kind == "silk":
        out.append((_noise((W, H), (5, 4), rnd), 0.07))
    for n, k in out:
        lut = [round(255 * (1 - k * (1 - v / 255))) for v in range(256)]
        im = ImageChops.multiply(im, Image.merge("RGB", [n.point(lut)] * 3))
    up = 1 / math.prod(1 - k / 2 for _, k in out)         # бүтэц нь дундаж өнгийг бараантуулахгүй
    return im.point([min(255, round(v * up)) for v in range(256)] * 3)


def _mural(key, c, W, H):
    """Бүтэн ханын зураг: 1 пиксел ~ 3 мм."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    base, a, b = (_rgb(v) for v in COLORS[c][1:4])
    k = 0.34
    w, h = max(64, round(W * k)), max(64, round(H * k))
    X = lambda pts: [(x * k, h - y * k) for x, y in pts]
    top = _blend(base, (255, 255, 255), 0.45) if c != "dark" else base
    im = Image.new("RGB", (1, 64))
    im.putdata([_blend(top, base, i / 63) for i in range(64)])
    im = im.resize((w, h), Image.BICUBIC)
    rnd = random.Random(9)
    rows = curves(key, W, H)
    if key in ("hills", "steppe"):
        if key == "steppe":
            glow = Image.new("RGB", (w, h))
            r, cx, cy = h * 0.085, w * 0.7, h * 0.34
            ImageDraw.Draw(glow).ellipse((cx - r * 2, cy - r * 2, cx + r * 2, cy + r * 2), fill=(70, 55, 30))
            im = ImageChops.add(im, glow.filter(ImageFilter.GaussianBlur(r)))
            ImageDraw.Draw(im).ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 250, 236))
        for pts, d in rows:
            tone = _blend(base, a, d * 1.5) if d < 0.6 else _blend(a, b, (d - 0.6) / 0.4)
            mask = Image.new("L", (w, h))
            ImageDraw.Draw(mask).polygon(X(pts) + [(w, h), (0, h)], fill=255)
            fog = Image.new("L", (1, 64))
            y0 = 1 - max(y for _, y in pts) / H                # уулын хормойд манан
            fog.putdata([round(255 * max(0.0, min(1.0, (i / 63 - y0) * 2.6)) * (0.62 if d < 0.95 else 0.15)) for i in range(64)])
            layer = Image.composite(Image.new("RGB", (w, h), top), Image.new("RGB", (w, h), tone), fog.resize((w, h), Image.BICUBIC))
            im.paste(layer, (0, 0), mask)
        if key == "steppe":
            dr = ImageDraw.Draw(im)
            for _ in range(int(w * 1.2)):
                x, y, n = rnd.uniform(0, w), h - rnd.uniform(0, h * 0.07), rnd.uniform(0.02, 0.07) * h
                dr.line((x, y, x + rnd.uniform(-0.3, 0.3) * n, y - n), fill=_blend(a, b, rnd.uniform(0.3, 1.2) if c != "dark" else 0.5))
    elif key == "birch":
        for d in (0.35, 0.65, 1.0):
            dr = ImageDraw.Draw(im)
            for pts, e in rows:
                if e != d:
                    continue
                q = X(pts)
                light = _blend(base, (250, 249, 245), 0.4 + 0.5 * d)
                dr.polygon(q, fill=light)
                dr.line((q[2], q[3]), fill=_blend(light, b, 0.45 * d), width=max(2, round((q[3][0] - q[0][0]) * 0.2)))
                y = h * 0.02
                while y < h:
                    f, n = 1 - y / h, rnd.uniform(0.15, 0.85)
                    x0, x1 = q[0][0] + (q[1][0] - q[0][0]) * f, q[3][0] + (q[2][0] - q[3][0]) * f
                    s = x0 if rnd.random() < 0.5 else x1 - (x1 - x0) * n
                    dr.line((s, y, s + (x1 - x0) * n, y + rnd.uniform(-2, 2)), fill=_blend(base, (62, 58, 54), 0.25 + 0.6 * d), width=rnd.choice((1, 2, 2, 4)) if d > 0.5 else 1)
                    y += rnd.uniform(0.012, 0.05) * h
            if d < 1:
                im = Image.blend(im, im.filter(ImageFilter.GaussianBlur(3)), 0.7)
                im = Image.blend(im, Image.new("RGB", (w, h), top), 0.2)
    else:
        for i, (pts, d) in enumerate(rows[::-1]):
            mask = Image.new("L", (w, h))
            ImageDraw.Draw(mask).polygon(X(pts) + [(w, h), (0, h)], fill=150)
            mask = ImageChops.multiply(mask.filter(ImageFilter.GaussianBlur(4 + 9 * (i % 2))), _noise((w, h), (7, 5), rnd).point(lambda v: 110 + v * 145 // 255))
            im.paste(Image.new("RGB", (w, h), _blend(a, b, 0.6) if i % 2 else _blend(base, a, 0.9)), (0, 0), mask)
        dr = ImageDraw.Draw(im)
        for pts, d in rows[1::2]:
            dr.line(X(pts), fill=(186, 150, 88), width=3, joint="curve")
    return im


def image(value, size=None):
    """(PIL зураг, өргөн мм, өндөр мм). Давтагддаг хэсэг; бүтэн ханын зурагт size = ханын (өргөн, өндөр) мм."""
    from PIL import Image, ImageDraw
    key, c = split(value)
    q = TYPES[key]
    if q["g"] == "mural":
        W, H = size or (4000, 2700)
        return _ground(_mural(key, c, W, H), "paper", (W, H), random.Random(3)), W, H
    w, h, shapes = tile(key)
    k, s = (1.4 if not shapes else 1.6), 2                  # пиксел/мм, гөлгөржүүлэх үржвэр
    W, H = round(w * k), round(h * k)
    tones = [_rgb(v) for v in COLORS[c][1:4]]
    im = Image.new("RGB", (W * s, H * s), tones[0])
    dr = ImageDraw.Draw(im)
    fx, fy = W * s / w, H * s / h
    for dy in (1, 0, -1):                                 # дээрээс доош: дэвүүрийн давхцал зөв гарна
        for pts, tone, wide, _ in shapes:
            if wide == 0.1:
                continue
            for dx in (-1, 0, 1):
                p = [((x + dx * w) * fx, H * s - (y + dy * h) * fy) for x, y in pts]
                if max(y for _, y in p) < -40 or min(y for _, y in p) > H * s + 40 or max(x for x, _ in p) < -40 or min(x for x, _ in p) > W * s + 40:
                    continue
                if wide:
                    dr.line(p, fill=tones[tone], width=max(1, round(wide * fx)), joint="curve")
                else:
                    dr.polygon(p, fill=tones[tone])
    return _ground(im.resize((W, H), Image.LANCZOS), q["base"], (w, h), random.Random(3)), w, h


def hex_of(value):
    """Обойны дундаж өнгө "RRGGBB"."""
    from PIL import Image
    key, c = split(value)
    im = image(value)[0].resize((1, 1), Image.BOX)
    return "%02X%02X%02X" % im.getpixel((0, 0))


def save(value, folder, size=None):
    """Зургийг хавтсанд хадгална: {"file", "w", "h" (м), "hex", "base"}."""
    from pathlib import Path
    im, w, h = image(value, size)
    path = Path(folder) / ("oboi_" + value.replace("/", "_") + (f"_{round(w)}x{round(h)}" if size and TYPES[split(value)[0]]["g"] == "mural" else "") + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return {"file": str(path), "w": w / 1000, "h": h / 1000, "base": TYPES[split(value)[0]]["base"]}


# ---------- Рендер ----------
def dress(sc, folder):
    """Рендерийн сценд (jarvis_render3d.scene) обойны зургийг бэлдэнэ: sc["papers"] = {нэр: save()}. Ханын "paint" нь ["paper", нэр] болно."""
    out = {}
    for r in sc["rooms"]:
        for w in r["walls"]:
            if not w.get("paper"):
                continue
            mural = TYPES[split(w["paper"])[0]]["g"] == "mural"
            size = (w["L"] * 1000, sc["ceil"] * 1000) if mural else None
            name = w["paper"] + (f"@{w['L']:.2f}" if mural else "")
            if name not in out:
                out[name] = save(w["paper"], folder, size)
            w["paint"] = ["paper", name]
    sc["papers"] = out
    return out


# ---------- Дэлгээс ----------
MAX_LINES = 260                  # нэг хананд зурах хээний шугамын дээд тоо: зураг хүндрэхгүй


def draw(S, value, L, ceil, boxes, sc, skirt=80):
    """Обойны хээ, рулоны заадсыг дэлгээс дээр зурна. boxes: хаалга, цонх, тавилга, бичгийн эзлэх хэсэг."""
    import jarvis_walls as WD
    key, _ = split(value)
    inside = lambda x, y: 0 < x < L and skirt < y < ceil and not any(a < x < c and b < y < d for a, b, c, d in boxes)

    def run(pts):
        if len(pts) == 2:
            (x0, y0), (x1, y1) = pts
            if x0 == x1 and 0 < x0 < L:
                for p, q in WD._visible((x0, max(y0, skirt)), (x1, min(y1, ceil)), boxes):
                    S.line(LAYER, p, q)
                return
            pts = [(x0 + (x1 - x0) * i / 6, y0 + (y1 - y0) * i / 6) for i in range(7)]
        cur = []
        for p in list(pts) + [None]:
            if p and inside(*p):
                cur.append(p)
                continue
            if len(cur) > 1:
                S.pl(LAYER, cur, False)
            cur = []
    for k in range(1, int((L - 1) // ROLL_W) + 1):        # рулоны заадас
        run([(k * ROLL_W, skirt), (k * ROLL_W, ceil)])
    if TYPES[key]["g"] == "mural":
        for pts, d in curves(key, L, ceil):
            if key == "birch" and d < 0.6:
                continue
            for q in ((pts[:2], pts[2:]) if key == "birch" else (pts,)):
                run(q)
        return
    if key == "stripe":
        step = 100 if sc <= 50 else 200
        for i in range(1, int((L - 1) // step) + 1):
            if (i * step) % ROLL_W:
                run([(i * step, skirt), (i * step, ceil)])
        return
    w, h, shapes = tile(key)
    shapes = [(p + p[:1] if not wide else p) for p, _, wide, cad in shapes if cad]
    if not shapes:
        return
    cols, rows_ = math.ceil(L / w), math.ceil(ceil / h)
    every = max(1, math.ceil(cols * rows_ * len(shapes) / (MAX_LINES if sc <= 50 else MAX_LINES // 2)))
    for i in range(cols):
        for j in range(rows_):
            if (i + j) % every == 0:
                for p in shapes:
                    run([(x + i * w, y + j * h) for x, y in p])


# ---------- SketchUp ----------
def su_material(value, name):
    """Ruby мөр: обойны зурагтай материал. Бүтэн ханын зурагт зөвхөн дундаж өнгө (SketchUp-д зургийг ханын эхнээс тааруулах боломжгүй)."""
    import tempfile
    from pathlib import Path
    import jarvis_su3d as SU
    h = hex_of(value)
    line = f"{name} = JarvisSU.mat(model, {SU._q('JARVIS обой ' + title(value))}, {[int(h[i:i + 2], 16) for i in (0, 2, 4)]})"
    if TYPES[split(value)[0]]["g"] == "mural":
        return line
    f = save(value, Path(tempfile.gettempdir()) / "jarvis_oboi")
    path = SU._q(f["file"].replace("\\", "/"))
    return line + f"\nif File.exist?({path})\n  {name}.texture = {path}\n  {name}.texture.size = [{f['w']:.3f}.m, {f['h']:.3f}.m] if {name}.texture\nend"


# ---------- Каталог ----------
def picture(path, color=None, cols=6):
    """Бүх загварын дугаартай каталог (PNG), доор нь өнгөнүүд."""
    from PIL import Image, ImageDraw
    import jarvis_acadpro as PR
    cw, ch, head, pad = 440, 400, 50, 22
    n = math.ceil(len(TYPES) / cols)
    im = Image.new("RGB", (cols * (cw + pad) + pad, n * (ch + head + pad) + pad + 130), (250, 248, 244))
    dr = ImageDraw.Draw(im)
    for i, (k, q) in enumerate(TYPES.items()):
        x, y = pad + (i % cols) * (cw + pad), pad + (i // cols) * (ch + head + pad)
        patch(im, f"{k}/{color or q['c']}", (x, y + head, x + cw, y + head + ch))
        dr.rounded_rectangle((x, y + 4, x + 46, y + head - 6), 8, fill=(40, 38, 36))
        dr.text((x + 23, y + 24), str(i + 1), font=PR._font(24), fill=(255, 255, 255), anchor="mm")
        dr.text((x + 58, y + 24), q["name"], font=PR._font(24), fill=(40, 38, 36), anchor="lm")
    y = n * (ch + head + pad) + pad + 20
    for i, v in enumerate(COLORS.values()):
        x = pad + i * 300
        for j, h in enumerate(v[1:4]):
            dr.rectangle((x + j * 34, y, x + j * 34 + 34, y + 60), fill=_rgb(h))
        dr.text((x + 114, y + 30), v[0], font=PR._font(26), fill=(40, 38, 36), anchor="lm")
    im.save(path)
    return path


def patch(im, value, box, wide=2400):
    """Зураг дээр wide мм өргөн обойтой хана, шалны хөвөөтэй нь."""
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = box
    k = (x1 - x0) / wide
    H = (y1 - y0) / k
    t, w, h = image(value, (wide, H))
    if TYPES[split(value)[0]]["g"] == "mural":
        im.paste(t.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    else:
        f = 2
        s = t.resize((max(1, round(w * k * f)), max(1, round(h * k * f))), Image.LANCZOS)
        big = Image.new("RGB", ((x1 - x0) * f, (y1 - y0) * f))
        for i in range(big.width // s.width + 1):
            for j in range(big.height // s.height + 1):
                big.paste(s, (i * s.width, big.height - (j + 1) * s.height))
        im.paste(big.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    ImageDraw.Draw(im).rectangle((x0, y1 - max(2, round(80 * k)), x1, y1), fill=(243, 241, 236))
