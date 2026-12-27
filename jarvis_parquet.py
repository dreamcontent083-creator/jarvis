"""JARVIS: зигзаг шал. Ёлк, хос ёлк, шеврон; модон паркет эсвэл модон хээтэй керамогранит, 24 модны өнгө, банзны хэмжээ сонгоно.

plan["parquet"] = {"v": тоо, "rooms": {"давхар|нэр|дэс": "herring/120x600/oak/wood"}} = хээ/банз (мм)/өнгө (jarvis_veneer.WOODS)/материал; түлхүүр нь jarvis_wallpaint.keys.
"parquet"-гүй зураг хуучнаараа. Нэг өрөөнд хивсэнцэр (jarvis_carpet), зигзаг шалны аль сүүлд сонгосон нь үлдэнэ.
Нойтон өрөөнд зөвхөн нэрлэвэл орно, тэнд керамогранит болно.

lay() банз бүрийг олон өнцөгтөөр мм-ээр өгнө: шалны зураг, рендер, SketchUp, каталог бүгд үүнийг хэрэглэнэ.
"""
import math
import random
import re
import zlib

import jarvis_carpet as CP
import jarvis_veneer as NV

KEY, NAME, WHAT = "parquet", "Зигзаг шал", "parquet"
LAYER = "I-FLOR-PARQ"
TYPES = {    # хээ: нэр, огтлооны хаягдал, анхны банз (мм), таних үгс
    "herring": ("ёлк", 0.10, "120x600", ["ёлк", "yolk", "elk!", "elka", "ёлочк", "yolochk", "загасны яс", "zagasnii yas", "herringbone"]),
    "double": ("хос ёлк", 0.10, "90x600", ["хос ёлк", "hos yolk", "hos elk", "hos zig", "хос зиг", "давхар ёлк", "davhar yolk", "davhar elk", "double"]),
    "chevron": ("шеврон (үзүүр нь нийлсэн)", 0.15, "120x700", ["шеврон", "chevron", "shevron", "үзүүр", "uzuur", "vzvvr", "франц", "frants", "franc"]),
}
SIZES = ["70x490", "90x450", "120x600", "120x700", "150x750"]
MATS = {"wood": ("модон паркет", ["модон", "modon", "паркет", "parket", "parquet"]), "tile": ("модон хээтэй керамогранит", ["плит", "plit", "кафель", "kafel", "керамо", "keramo", "керамик", "keramik"])}
WOODS = NV.WOODS
KEYS = list(WOODS)
CYCLE = ["oak", "walnut", "white_oak", "smoked", "greige_oak", "honey", "grey_oak", "walnut_l"]


# ---------- Утга ----------
def split(value):
    """{"type", "W", "L" (мм), "wood", "mat"}; танихгүй бол None."""
    p = str(value or "").split("/")
    m = re.fullmatch(r"(\d{2,3})x(\d{3,4})", p[1]) if len(p) == 4 else None
    if not m or p[0] not in TYPES or p[2] not in WOODS or p[3] not in MATS:
        return None
    a, b = sorted(map(int, m.groups()))
    return {"type": p[0], "W": a, "L": b, "wood": p[2], "mat": p[3]} if 40 <= a <= 300 and 200 <= b <= 2400 and b >= 2 * a else None


def join(q):
    return f"{q['type']}/{q['W']}x{q['L']}/{q['wood']}/{q['mat']}"


def clean(p):
    rooms = p.get("rooms") if isinstance(p, dict) else None
    if not isinstance(rooms, dict):
        return {}
    v, got = p.get("v"), {str(k)[:80]: join(split(q)) for k, q in rooms.items() if split(q)}
    return {"v": v if isinstance(v, int) and 0 <= v < 100000 else 0, "rooms": got} if got else {}


def title(value):
    q = split(value)
    return f"{TYPES[q['type']][0]}, {MATS[q['mat']][0]}, {WOODS[q['wood']][0]}, банз {q['W']}x{q['L']} мм"


def brief(value):
    q = split(value)
    return f"Зигзаг {TYPES[q['type']][0].split(' (')[0]}: {MATS[q['mat']][0].split()[-1]}, {WOODS[q['wood']][0]}, {q['W']}x{q['L']}"


def hex_of(value):
    return WOODS[split(value)["wood"]][1]


# ---------- Өрөөнүүд ----------
def rooms(plan):
    """jarvis_carpet.rooms-тэй ижил бүтэцтэй; тэмдэг нь хивсэнцэрийн дараагийн дугаараас."""
    import jarvis_acadpro as PR
    import jarvis_wallpaint as WP
    p = clean(plan.get(KEY)).get("rooms") or {}
    if not p:
        return []
    soft = CP.rooms(plan)
    taken, first = {t["key"] for t in soft}, CP.FIRST_TAG + len({t["tag"] for t in soft})
    out, tags, bars = [], {}, CP._bars(plan)
    for li, lv in enumerate(plan["levels"]):
        for i, (k, r) in enumerate(zip(WP.keys(plan, li), lv["rooms"])):
            zone = CP._zone(plan, r)
            if k not in p or k in taken or zone == "stairs":
                continue
            tag = tags.setdefault(p[k], f"Ш-{first + len(tags)}")
            out.append({"level": li, "idx": i, "key": k, "tag": tag, "value": p[k], "name": r["name"], "wet": zone == "wet", "rect": PR.net_rect(r, plan), "hole": bars.get((li, i)), "seed": 89 * li + 17 * i + 3})
    return out


# ---------- Тавилт ----------
def clip(pts, r):
    """Гүдгэр олон өнцөгтийг тэгш өнцөгтөөр хайчилна."""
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


def size(pts):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2


def lay(value, rect, hole=None, scale=1.0):
    """[(олон өнцөгт, судлын өнцөг градус)] өрөөнд багтааж огтолсон банзнууд. Хээ өрөөний голоос тэгш хэмтэй, урт талын дагуу гүйнэ.
    scale: зурагт хээг томруулах үржвэр (банзны хэмжээ хэвээр)."""
    import jarvis_render3d as R3
    q = split(value)
    X0, Y0, X1, Y1 = rect
    cx, cy, flip = (X0 + X1) / 2, (Y0 + Y1) / 2, X1 - X0 > Y1 - Y0
    U, V = ((Y1 - Y0) / 2, (X1 - X0) / 2) if flip else ((X1 - X0) / 2, (Y1 - Y0) / 2)      # хээ V дагуу гүйнэ
    W, L, s = q["W"] * scale, q["L"] * scale, math.sqrt(0.5)
    raw = []
    if q["type"] == "chevron":                            # 45° огтолсон банз: багана бүр эсрэг налуу
        c, tall = L * s, W / s
        for i in range(-int(U / c) - 2, int(U / c) + 2):
            up = 1 if i % 2 else -1
            for j in range(-int((V + c) / tall) - 2, int((V + c) / tall) + 2):
                y = j * tall
                a, b = (y, y + c) if up > 0 else (y + c, y)
                raw.append(([(i * c, a), ((i + 1) * c, b), ((i + 1) * c, b + tall), (i * c, a + tall)], 45 * up))
    else:                                                 # 90° огтолсон банз: (B, B), (L, -L)-ээр давтагдана
        n = 2 if q["type"] == "double" else 1
        B, R = W * n, (U + V) * 1.5 + 2 * L
        for i in range(-int(R / B) - 1, int(R / B) + 2):
            for j in range(-int(R / L) - 1, int(R / L) + 2):
                u, v = i * B + j * L, i * B - j * L
                if abs((u - v) * s) > U + 2 * L or abs((u + v) * s) > V + 2 * L:
                    continue
                for k in range(n):
                    for (a, b, d, e), turn in (((u, v + k * W, u + L, v + (k + 1) * W), 45), ((u + L + k * W, v + B - L, u + L + (k + 1) * W, v + B), 135)):
                        raw.append(([((x - y) * s, (x + y) * s) for x, y in ((a, b), (d, b), (d, e), (a, e))], turn))
        mid = (L - B) * s / 2 if n * W < L else 0         # ёлкны нуруу өрөөний голд
        raw = [([(x - mid, y) for x, y in p], t) for p, t in raw]
    parts, out = R3._solids(X0, Y0, X1, Y1, [hole] if hole else []), []
    for pts, turn in raw:
        pts = [(cx + y, cy + x) if flip else (cx + x, cy + y) for x, y in (pts[::-1] if flip else pts)]      # цагийн зүүний эсрэг
        turn = (90 - turn if flip else turn) % 180
        for r in parts:
            p = clip(pts, r)
            if p and size(p) > 25:
                out.append((p, turn))
    return out


def need(plan):
    """{тэмдэг: {"value", "m2", "rooms", "order": хаягдалтай м², "pcs": банз, "dry", "wet": м²}}."""
    out = {}
    for t in rooms(plan):
        o = out.setdefault(t["tag"], {"value": t["value"], "m2": 0.0, "rooms": [], "dry": 0.0, "wet": 0.0})
        a = CP.area(t)
        o["m2"] += a
        o["wet" if t["wet"] else "dry"] += a
        o["rooms"].append(t["name"])
    for o in out.values():
        q = split(o["value"])
        o["order"] = o["m2"] * (1 + TYPES[q["type"]][1])
        o["pcs"] = math.ceil(o["order"] * 1e6 / (q["W"] * q["L"]))
    return out


def rows(plan):
    """Материалын хүснэгтийн мөрүүд."""
    out = []
    for tag, o in need(plan).items():
        out += [(tag, brief(o["value"]), f"{o['m2']:.1f} м²"),
                ("", f"огтлооны хаягдал {TYPES[split(o['value'])['type']][1] * 100:.0f}% орсон захиалга: ~{o['pcs']} банз", f"{o['order']:.1f} м²")]
    return out


def report(plan):
    return [f"{tag} {title(o['value'])}: {', '.join(dict.fromkeys(o['rooms']))}; {o['m2']:.1f} м², огтлооны {TYPES[split(o['value'])['type']][1] * 100:.0f}% хаягдалтай {o['order']:.1f} м² (~{o['pcs']} банз)" for tag, o in need(plan).items()]


def note(plan):
    return "Хаягдлын хувь нь жишиг, яг хэмжээг плитачин, паркетчинтайгаа тулгаарай. Хээ өрөөний голоос тэгш хэмтэй эхэлнэ." if need(plan) else ""


# ---------- Сонгох ----------
def _default(style):
    """Хэв маягийн шалны өнгөнд хамгийн ойр түгээмэл мод."""
    import jarvis_render3d as R3
    kind, h = (R3.PALETTE.get(style) or R3.PALETTE["scandinavian"])["floor"]
    rgb = lambda c: [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    wood = min(CYCLE, key=lambda k: sum((a - b) ** 2 for a, b in zip(rgb(WOODS[k][1]), rgb(h)))) if kind in ("plank", "herringbone") else "oak"
    return {"type": "herring", "W": 120, "L": 600, "wood": wood, "mat": "wood"}


def apply(plan, want, style):
    """Хүсэлтийг тусгасан (parquet, тайлбарууд); болохгүй бол (None, [шалтгаан])."""
    import jarvis_finish as FN
    import jarvis_wallpaint as WP
    old = clean(plan.get(KEY))
    now, v, zones, notes = dict(old.get("rooms") or {}), old.get("v", 0) + 1, want["rooms"], []
    # "Зочны өрөө, гал тогоо" нэг өрөө бол зочны өрөөгөөр нь тооцно
    zone = lambda r: "living" if re.search("зочны|амралтын", r["name"].lower()) and CP.EL_kind(r["name"]) == "kitchen" else CP._zone(plan, r)
    all_ = [(k, zone(r), r["name"], CP.EL_kind(r["name"])) for li, lv in enumerate(plan["levels"]) for k, r in zip(WP.keys(plan, li), lv["rooms"])]
    all_ = [q for q in all_ if q[1] != "stairs"]
    if zones and "*" not in zones:
        there = [q for q in all_ if q[1] in zones or q[3] == "kitchen" and "kitchen" in zones or q[1] == "wet" and ("kitchen" if q[3] == "kitchen" else "wet") in zones]
        if not there:
            return None, ["Нэрлэсэн өрөө энэ зурагт алга."]
        if want["do"] != "set":
            there = [q for q in there if q[0] in now]
    elif want["do"] in ("drop", "next") or now and not zones:
        there = [q for q in all_ if q[0] in now]
    else:
        skip = ("wet",) if zones else ("wet", "storage", "server")
        there = [q for q in all_ if q[1] not in skip]
    if not there:
        return None, ["Энэ зурагт зигзаг шал алга." if want["do"] != "set" else "Зигзаг шал тавих өрөө энэ зурагт олдсонгүй."]
    if want["do"] == "drop":
        for q in there:
            now.pop(q[0], None)
        return ({"v": v, "rooms": now} if now else {}), []
    for k, zone, *_ in there:
        q = split(now[k]) if k in now else _default(style)
        if want["do"] == "next":
            q["wood"] = CYCLE[(CYCLE.index(q["wood"]) + 1) % len(CYCLE)] if q["wood"] in CYCLE else CYCLE[v % len(CYCLE)]
        if want.get("type") and want["type"] != q["type"] or k not in now:
            q["type"] = want.get("type") or q["type"]
            q["W"], q["L"] = map(int, TYPES[q["type"]][2].split("x"))
        if want.get("size"):
            q["W"], q["L"] = want["size"]
        q["wood"], q["mat"] = want.get("wood") or q["wood"], want.get("mat") or q["mat"]
        if zone == "wet" and q["mat"] == "wood":
            q["mat"] = "tile"
            if "Гал тогоо, ариун цэврийн өрөөнд модон паркетын оронд модон хээтэй керамогранит тавилаа." not in notes:
                notes.append("Гал тогоо, ариун цэврийн өрөөнд модон паркетын оронд модон хээтэй керамогранит тавилаа.")
        if not split(join(q)):
            return None, [f"{q['W']}x{q['L']} мм банзаар зигзаг шал эвлэхгүй: өргөн 40-300 мм, урт нь өргөнөөсөө дор хаяж 2 дахин их байх ёстой."]
        now[k] = join(q)
    return (old if now == old.get("rooms") else {"v": v, "rooms": now}), notes


def give_way(plan, key):
    """key ("carpets"/"parquet") сүүлд сонгогдсон: тэр өрөөнүүдээс нөгөөг нь хасна."""
    other = "carpets" if key == KEY else KEY
    mine, his = (plan.get(key) or {}).get("rooms") or {}, plan.get(other)
    if his and his.get("rooms"):
        left = {k: v for k, v in his["rooms"].items() if k not in mine}
        if left:
            plan[other] = dict(his, rooms=left)
        else:
            plan.pop(other)


# ---------- Хүсэлт ----------
ZIG = ["зигзаг", "zigzag", "зиг заг", "zig zag", "зиг-заг", "zig-zag", "zigzak", "zig zak"]
FLOOR = ["шал!", "шалд", "шаланд", "шалыг", "шалны", "шалтай!", "шалаа", "shal!", "shald", "shaland", "shaliig", "shalig", "shalnii", "shalny", "shaltai!", "shalaa", "паркет", "parket", "parquet"]
NOT = ["хана!", "ханын", "хананд", "ханыг", "hana!", "haniin", "hanand", "haniig", "обой", "oboi", "oboy", "тааз", "taaz", "гэрэл", "gerel", "фасад", "fasad"]
WOOD_WORDS = [("walnut_d", ["бараан хүрэн", "baraan huren", "har huren"]), ("smoked", ["бараан", "baraan", "хүрэн", "huren", "hvren"]), ("grey_oak", ["саарал", "saaral"]), ("white_oak", ["цайвар", "tsaivar", "caivar"]),
              ("bleached", ["цагаан", "tsagaan", "cagaan"]), ("black_oak", ["хар!", "har!"]), ("honey", ["шар!", "shar!", "алтлаг", "altlag"]), ("walnut", ["бор!", "bor!"]), ("oak", ["шаргал", "shargal"])]


def _size(c):
    """Банзны хэмжээ мм-ээр (жижиг, том тал); эвлэхгүй хэмжээг apply() тайлбарлаж буцаана."""
    m = re.search(r"(?<![\d.,])(\d{1,4})\s*[*xх×]\s*(\d{1,4})(?!\d)", c)
    if not m:
        return None
    a, b = sorted(map(int, m.groups()))
    return (a * 10, b * 10) if a <= 30 and b <= 240 else (a, b)      # 12x60 = см


def _parse(c, has):
    q = CP._parse(c, has)
    wood = NV._pick(WOODS, 2, has) or next((k for k, ws in WOOD_WORDS if has(ws)), None)
    kind = next((k for k in ("double", "chevron", "herring") if has(TYPES[k][3])), None)
    return {"what": WHAT, "do": "show", "type": kind, "size": _size(c), "wood": wood, "mat": "tile" if has(MATS["tile"][1]) else "wood" if has(MATS["wood"][1]) else None, "rooms": q["rooms"]}


def request(c, has, shown=False):
    """{"what": "parquet", "do": show|set|next|drop|count, "type", "size", "wood", "mat", "rooms"}; зигзаг шалны тухай биш бол None.
    shown: сая каталог нь харагдсан, "9-r ongiig songo" гэвэл энэ шалных."""
    zig = has(ZIG) or any(has(v[3][:-1] if k == "double" else v[3]) for k, v in TYPES.items() if k != "chevron") or has(TYPES["chevron"][3][:3])
    m = re.search(r"(?<![\d.])(\d{1,2})\s*-?\s*(?:р|r|ыг|ийг|iig|yg|дугаар|dugaar)(?!\w)(?!\s*(?:давхар|давхр|davhar|davhr|өрөө|uruu|oroo|delgees|дэлгээс))", c)
    pick = KEYS[int(m.group(1)) - 1] if m and 1 <= int(m.group(1)) <= len(KEYS) else None
    short = shown and len(c.split()) <= 6 and pick and not has(NOT + CP.WORDS) and has(["сонго", "songo", "авъя", "avya", "авья", "тавь", "tavi", "болго", "bolgo"])
    if not short and (not zig or not has(FLOOR) or has(NOT) or has(CP.WORDS)):
        return None
    if CP.is_new(c, has):                                 # шинэ зургийн хүсэлт: named()
        return None
    out = _parse(c, has)
    out["wood"] = pick or out["wood"]
    if has(CP.DROP):
        return dict(out, do="drop")
    if has(["харуул", "haruul", "сонголт", "songolt", "каталог", "katalog"]) and not has(["нэм", "nem", "тавь", "tavi", "оруул", "oruul"]):
        return out
    if has(CP.SET) or short:
        return dict(out, do="next" if has(CP.NEXT) and not any(out[k] for k in ("type", "size", "wood", "mat")) else "set")
    if has(CP.COUNT):
        return dict(out, do="count")
    return out if has(CP.SHOW) else dict(out, do="set")


def named(c, has_in):
    """Шинэ зургийн командад зигзаг шал дурдсан бол: зөвхөн тэр хэсгээс."""
    for part in re.split(r"[.;,\n]", c):
        has = lambda ws, part=part: has_in(part, ws)
        if (has(ZIG) or has(TYPES["herring"][3]) or has(TYPES["chevron"][3][:3])) and has(FLOOR) and not has(NOT + CP.WORDS + CP.DROP):
            k = [m for m in re.finditer(r"\w*(?:" + "|".join(re.escape(p) for p in CP.PLACES if not p.endswith("!")) + r")\w*", part)]
            tail = part[k[-1].end():] if k else part
            part = tail if has_in(tail, FLOOR) else part
            return dict(_parse(part, lambda ws, part=part: has_in(part, ws)), do="set")
    return None


def listing(plan=None):
    out = ["Хээ: " + ", ".join(v[0] for v in TYPES.values()) + ".", "Модны өнгө: " + ", ".join(f"{i}. {v[0]}" for i, v in enumerate(WOODS.values(), 1)) + ".",
           "Банз: " + ", ".join(SIZES) + " мм. Өөр хэмжээг ч бичиж болно.", "Материал: " + ", ".join(v[0] for v in MATS.values()) + "."]
    got = report(plan) if plan else []
    return "\n".join(out + (["Одоо зурагт:"] + ["• " + r for r in got] if got else []))


# ---------- Шалны зураг ----------
def _grow(q, sc):
    """Зурагт хээг хэд дахин томруулах: цаасан дээр банз 1.8 мм-ээс нарийн болохгүй."""
    return max(1.0, 1.8 * sc / (q["W"] * (2 if q["type"] == "double" else 1)))


def draw(B, t, rect):
    """Шалны хуудсанд зигзаг хээ, тэмдэг. Нарийн банзыг цаасан дээр 1.8 мм-ээс нягт болгохгүйн тулд хээг томруулна."""
    import jarvis_acadpro as PR
    dx, dy, q = rect[0] - t["rect"][0], rect[1] - t["rect"][1], split(t["value"])
    k = _grow(q, B.sc)
    x0, y0, x1, y1 = t["rect"]
    segs = {}
    for pts, _ in lay(t["value"], t["rect"], t["hole"], k):
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if any(abs(a[i] - m) < 1 and abs(b[i] - m) < 1 for i, m in ((0, x0), (0, x1), (1, y0), (1, y1))) or math.dist(a, b) < 5:
                continue
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180
            ang = 0 if ang > 179.5 else round(ang)
            c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            segs.setdefault((ang, round((a[1] * c - a[0] * s) / 4)), []).append((*sorted((a[0] * c + a[1] * s, b[0] * c + b[1] * s)), a[1] * c - a[0] * s))
    B.pl(LAYER, PR._rect(*rect))
    for (ang, _), row in segs.items():                    # нэг шулуун дээрх ирмэгүүдийг нэгтгэнэ
        c, s, off = math.cos(math.radians(ang)), math.sin(math.radians(ang)), row[0][2]
        for _, _, a, b in CP._merge_lines({(0, 0): [r[:2] for r in row]}):
            B.line(LAYER, (a * c - off * s + dx, a * s + off * c + dy), (b * c - off * s + dx, b * s + off * c + dy))
    CP.put_tag(B, t["tag"], rect, LAYER)


def legend(plan, level, sc=0):
    got = sorted({t["tag"]: t["value"] for t in rooms(plan) if t["level"] == level}.items(), key=lambda q: int(q[0][2:]))
    return [(tag, brief(v)) for tag, v in got] + [("", "зигзаг хээг томруулж зурсан, банзны хэмжээ дээр бичсэнээр")] * any(_grow(split(v), sc) > 1.05 for _, v in got)


# ---------- Зураг ----------
def _grain(wood, px=700):
    """Судал нь хэвтээ модны гадаргуу."""
    from PIL import Image
    return NV.swatch("wood:" + WOODS[wood][1], px // 2, px, KEYS.index(wood)).rotate(90, expand=True).resize((px * 2, px), Image.BICUBIC)


def paint(value, w, d, k):
    """w x d мм шалны дээрээс харсан зураг, k пиксел/мм."""
    from PIL import Image, ImageDraw
    q, rnd = split(value), random.Random(4)
    W, H, s = max(2, round(w * k)), max(2, round(d * k)), 2
    wide, big = _grain(q["wood"]), Image.new("L", (W * s, H * s))
    n = max(24, round(q["L"] * k * 1.6))
    src = wide.resize((2 * n, max(8, round(q["W"] * k * 6))), Image.LANCZOS)
    base = tuple(int(WOODS[q["wood"]][1][i:i + 2], 16) for i in (0, 2, 4))
    im = Image.new("RGB", (W, H), tuple(round(v * 0.45) for v in base))
    turned = {}
    for pts, turn in lay(value, (0, 0, w, d)):
        if turn not in turned:                            # өнцөг бүрд том судалтай зураг нэг удаа
            full = Image.new("RGB", (4 * n, 4 * n))
            for y in range(0, 4 * n, src.height):
                for x in range(-rnd.randrange(n), 4 * n, src.width):
                    full.paste(src, (x, y))
            r = full.rotate(turn, Image.BICUBIC)
            turned[turn] = r.crop((n * 2 - round(n * 1.4), n * 2 - round(n * 1.4), n * 2 + round(n * 1.4), n * 2 + round(n * 1.4)))
        p = [(x * k, H - y * k) for x, y in pts]
        a, b = int(min(x for x, _ in p)), int(min(y for _, y in p))
        e, f = math.ceil(max(x for x, _ in p)) + 1, math.ceil(max(y for _, y in p)) + 1
        t, tone = turned[turn], rnd.uniform(0.84, 1.13)
        if e - a >= t.width or f - b >= t.height:
            continue
        ox, oy = rnd.randrange(t.width - (e - a)), rnd.randrange(t.height - (f - b))
        mask = Image.new("L", ((e - a) * s, (f - b) * s))
        mx, my = sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p)
        ImageDraw.Draw(mask).polygon([((x - a) * s, (y - b) * s) for x, y in p], fill=255)
        im.paste(t.crop((ox, oy, ox + e - a, oy + f - b)).point([min(255, round(v * tone)) for v in range(256)] * 3), (a, b), mask.resize((e - a, f - b), Image.LANCZOS))
        if k > 0.08:
            q2 = [(x + (mx - x) * 0.002, y + (my - y) * 0.002) for x, y in p]
            ImageDraw.Draw(im).line(q2 + q2[:1], fill=tuple(round(v * 0.62) for v in base), width=1)
    return im


# ---------- Рендер ----------
def scene(t):
    q = split(t["value"])
    return {"hex": WOODS[q["wood"]][1], "mat": q["mat"], "hole": [round(v / 1000, 4) for v in t["hole"]] if t["hole"] else None,
            "planks": [[[[round(x / 1000, 4), round(y / 1000, 4)] for x, y in pts], turn] for pts, turn in lay(t["value"], t["rect"], t["hole"])]}


# ---------- SketchUp ----------
def su_floor(plan, base):
    return CP.su_layer(plan, base, rooms(plan), "Зигзаг шал", "parquet", lambda t, w, d, k: paint(t["value"], w, d, k), hex_of)


# ---------- Каталог ----------
def picture(path, wood=None):
    """Каталог (PNG): дээр нь гурван хээ, доор нь дугаартай 24 модны өнгө."""
    from PIL import Image, ImageDraw
    import jarvis_acadpro as PR
    pad, ink = 24, (40, 38, 36)
    cw, ch = 300, 190
    W = 8 * (cw + pad) + pad
    bw = (W - 5 * pad) // 4
    bh = bw * 3 // 4
    H = 70 + bh + 100 + 50 + 3 * (ch + 60) + pad
    im = Image.new("RGB", (W, H), (250, 248, 244))
    dr = ImageDraw.Draw(im)
    text = lambda x, y, s, n=24, fill=ink, a="lm": dr.text((x, y), s, font=PR._font(n), fill=fill, anchor=a)
    text(pad, 36, "Зигзаг шалны хээ (2.8 x 2.1 м хэсэг)", 30)
    for i, (v, how) in enumerate((("herring/120x600/oak/wood", "Ёлк"), ("double/90x600/walnut_l/wood", "Хос ёлк"), ("chevron/120x700/white_oak/wood", "Шеврон, үзүүр нь нийлсэн"), ("herring/70x490/smoked/wood", "Ёлк, нарийн банз"))):
        q = split(v)
        q["wood"] = wood or q["wood"]
        x = pad + i * (bw + pad)
        im.paste(paint(join(q), 2800, 2100, bw / 2800).resize((bw, bh)), (x, 70))
        text(x, 70 + bh + 26, how, 26)
        text(x, 70 + bh + 58, f"банз {q['W']}x{q['L']} мм, {WOODS[q['wood']][0]}", 21, (105, 100, 94))
    y0 = 70 + bh + 100
    text(pad, y0 + 20, "Модны өнгө: дугаараар нь сонгоно", 30)
    for i, (k, v) in enumerate(WOODS.items()):
        x, y = pad + (i % 8) * (cw + pad), y0 + 50 + (i // 8) * (ch + 60)
        im.paste(paint(f"herring/90x450/{k}/wood", 1500, 950, cw / 1500).resize((cw, ch)), (x, y))
        dr.rounded_rectangle((x + 8, y + 8, x + 52, y + 44), 8, fill=ink)
        text(x + 30, y + 26, str(i + 1), 24, (255, 255, 255), "mm")
        text(x, y + ch + 24, v[0], 23)
    im.save(path)
    return path
