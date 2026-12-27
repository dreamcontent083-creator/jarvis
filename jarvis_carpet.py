"""JARVIS: хивсэнцэр (дорож). Хавтан (50x50, 50x25, 25x100 см г.м.) эсвэл бүтнээр (рулоноор), 32 өнгө, 4 гадаргуу, 6 тавилт.

plan["carpets"] = {"v": тоо, "box": хайрцаг дахь м² (хэлсэн бол), "rooms": {"давхар|нэр|дэс": утга}}, түлхүүр нь jarvis_wallpaint.keys.
Утга: "50x50/turn/mix/loop/grey+navy" = хэмжээ (см)/тавилт/өнгөний хуваарилалт/гадаргуу/өнгөнүүд; бүтнээр бол "r400/..." (рулоны өргөн, см).
"carpets"-гүй зураг хуучнаараа. Гал тогоо, ариун цэврийн өрөө, шатанд дэвсэхгүй.

lay() нэг өрөөний хавтан бүрийг мм-ээр өгнө: шалны зураг, тоо, рендер, SketchUp дөрөв бүгд үүнийг хэрэглэнэ.
"""
import math
import random
import re
import zlib

KEY, NAME = "carpets", "Хивсэнцэр"
LAYER = "I-FLOR-CRPT"
TRIM = 100                       # бүтнээр дэвсэхэд зурвас бүрийн огтлох нөөц, мм
BOX = 5.0                        # нэг хайрцагт хэдэн м² гэдгийг хэлээгүй үеийн жишиг
FIRST_TAG = 3                    # Ш-1, Ш-2 нь үндсэн, нойтон шал

SIZES = ["50x50", "50x25", "25x100", "50x100", "60x60", "100x100"]        # каталогт харуулах нь; бусад хэмжээг ч бичиж болно
WIDTHS = [300, 366, 400, 500]    # рулоны түгээмэл өргөн, см
COLORS = {   # түлхүүр: (нэр, өнгө)
    "ash": ("цайвар саарал", "B9B9B6"), "silver": ("мөнгөлөг саарал", "9FA3A6"), "grey": ("саарал", "85878A"), "steel": ("хөхөвтөр саарал", "6A7785"),
    "graphite": ("хар саарал", "4B4E52"), "black": ("хар", "26272A"), "ivory": ("цагаан шаргал", "DDD6C8"), "beige": ("шаргал", "C7B595"),
    "sand": ("элсэн шар", "BDA072"), "greige": ("саарал шаргал", "A39B8C"), "taupe": ("бор саарал", "7F746A"), "camel": ("тэмээн бор", "A57F56"),
    "brown": ("бор", "6E5340"), "choco": ("хар хүрэн", "45332A"), "sky": ("цэнхэр", "8FB0C6"), "blue": ("хөх", "3A6799"),
    "navy": ("хар хөх", "253650"), "teal": ("ногоон хөх", "2F6E74"), "mint": ("цайвар ногоон", "A9BFA3"), "olive": ("чидун ногоон", "75764A"),
    "green": ("ногоон", "4C7A4E"), "forest": ("хар ногоон", "2C4636"), "lime": ("тод ногоон", "9BB53C"), "yellow": ("шар", "D9B23C"),
    "mustard": ("гич шар", "AD812A"), "orange": ("улбар шар", "CF6E2E"), "terra": ("шавар улаан", "A5583F"), "red": ("улаан", "A92F30"),
    "wine": ("дарсан улаан", "642B34"), "pink": ("ягаан", "D29AA0"), "plum": ("нил ягаан", "6A4869"), "lilac": ("цайвар нил ягаан", "A597B8"),
}
KEYS = list(COLORS)
LAYS = {     # тавилт: нэр, таних үгс
    "one": ("бүгд нэг чигт", ["нэг чиг", "neg chig"]),
    "turn": ("чигийг ээлжлүүлсэн (90°)", ["ээлж", "eelj", "эргүүл", "erguul", "ergvvl"]),
    "brick": ("тоосгон өрөлт (хагасаар зөрүүлсэн)", ["тоосго", "toosgo", "зөрүү", "zuruu", "zoruu", "zurvv"]),
    "step": ("шаталсан зөрүүтэй (1/3-аар)", ["шаталсан", "shatalsan", "шатлал", "shatlal", "ashlar"]),
    "herring": ("ёлк", ["ёлк", "yolk", "elk", "ёлочк", "yolochk", "зигзаг", "zigzag", "зиг заг", "zig zag", "загасны яс", "zagasnii yas", "herringbone"]),
    "basket": ("сагсан сүлжээ", ["сагс", "sags", "сүлжээ", "suljee", "svljee", "basket"]),
}
MIXES = {
    "checker": ("шатарчилсан", ["шатар", "shatar", "шахмат", "shahmat"]),
    "stripe": ("зурвасаар ээлжилсэн", ["зурвас", "zurvas", "зураас", "zuraas", "судал", "sudal"]),
    "mix": ("холимог", ["холи", "holi", "санамсаргүй", "sanamsar"]),
}
TEXTURES = {
    "loop": ("гогцоон гадаргуу", ["гогцоо", "gogtsoo", "gogcoo", "loop"]),
    "cut": ("зөөлөн үстэй", ["үстэй", "ustei", "vstei", "үслэг", "usleg", "vsleg", "хөвсгөр", "huvsgur", "hovsgor"]),
    "line": ("шугаман судалтай", ["шугаман", "shugaman", "нарийн шугам", "nariin shugam"]),
    "fleck": ("цоохор ширхэгтэй", ["цоохор", "tsoohor", "coohor", "ширхэгтэй", "shirhegtei"]),
}
POOL = {     # хэв маягт зохих өнгө; "өөр болго" гэхэд ээлжилнэ
    "scandinavian": ("ash", "grey+sky", "silver+ash", "greige", "grey+mint"), "warm_minimal": ("beige", "greige", "ivory+beige", "taupe"),
    "japandi": ("greige", "beige", "taupe+greige", "olive"), "organic_modern": ("greige+olive", "beige", "camel", "mint+greige"),
    "luxury_modern": ("graphite", "taupe", "navy", "choco"), "modern_classic": ("beige", "navy", "wine", "greige"),
    "soft_loft": ("graphite", "graphite+terra", "steel+graphite", "grey+mustard"), "concrete": ("graphite", "greige", "green+grey"), "concrete_bar": ("graphite", "choco"), "mongolian": ("camel", "wine", "terra+camel", "blue"),
    "japanese": ("greige", "olive", "taupe"), "hanok": ("ash", "greige", "beige"), "trend_2026": ("choco", "taupe", "terra", "olive+taupe"),
    "tech_gaming": ("graphite", "black+blue", "graphite+plum", "black+lime"), "mid_century": ("olive", "mustard+taupe", "teal", "terra"),
    "green_office": ("mint+greige", "green+grey", "forest", "ash+mint"), "neo_bar": ("forest", "wine", "black", "navy"),
    "beige_boutique": ("beige", "ivory", "greige"), "velvet_lounge": ("wine", "plum", "choco"), "speakeasy": ("wine", "forest", "choco"),
}


# ---------- Утга ----------
def split(value):
    """Утгыг задлана: {"size", "roll": рулоны өргөн мм эсвэл 0, "L", "W" (урт, богино тал мм), "lay", "mix", "tex", "colors"}; танихгүй бол None."""
    p = str(value or "").split("/")
    if len(p) != 5 or p[1] not in LAYS or p[2] not in ("one", *MIXES) or p[3] not in TEXTURES:
        return None
    cols = [c for c in p[4].split("+") if c in COLORS][:4]
    m, r = re.fullmatch(r"(\d{2,3})x(\d{2,3})", p[0]), re.fullmatch(r"r(\d{3})", p[0])
    if not cols or not (m or r):
        return None
    out = {"size": p[0], "roll": 0, "L": 0, "W": 0, "lay": p[1], "mix": p[2], "tex": p[3], "colors": cols}
    if r:
        w = int(r.group(1))
        return dict(out, roll=w * 10, lay="one", mix="one", colors=cols[:1]) if 100 <= w <= 600 else None
    a, b = int(m.group(1)) * 10, int(m.group(2)) * 10
    return dict(out, L=max(a, b), W=min(a, b)) if 100 <= min(a, b) and max(a, b) <= 2000 else None


def join(q):
    return "/".join((q["size"], q["lay"], q["mix"], q["tex"], "+".join(q["colors"])))


def _whole(q):
    return q["L"] % q["W"] == 0 and q["L"] > q["W"]


def fit(q, said=()):
    """Боломжгүй хослолыг засна (ёлк, сагсанд урт нь өргөндөө бүхлээр хуваагдах ёстой г.м.): (утга, тайлбарууд). said: хэрэглэгчийн нэрлэсэн талбарууд."""
    q, notes = dict(q), []
    if q["size"].startswith("r"):
        if {"lay", "mix"} & set(said) or len(q["colors"]) > 1:
            notes.append(f"Бүтнээр дэвсэхэд өнгө нэг, хээ тавилт байхгүй: {COLORS[q['colors'][0]][0]} өнгөөр авлаа.")
        return dict(q, lay="one", mix="one", colors=q["colors"][:1]), notes
    a, b = (int(v) * 10 for v in q["size"].split("x"))
    q["L"], q["W"] = max(a, b), min(a, b)
    if q["lay"] in ("herring", "basket") and not _whole(q):
        notes.append(f"{LAYS[q['lay']][0].capitalize()} тавилтад {q['size']} см хавтан тохирохгүй (25x100, 50x25 тохирно), тоосгон өрөлтөөр тавилаа.")
        q["lay"] = "brick"
    if q["lay"] == "turn" and q["L"] != q["W"]:
        if "lay" in said:
            notes.append(f"{q['size']} см хавтангийн чигийг ээлжлүүлбэл заадас таарахгүй, тоосгон өрөлтөөр тавилаа.")
        q["lay"] = "brick"
    if q["mix"] != "one" and len(q["colors"]) < 2:
        q["colors"] = q["colors"][:1] + [partner(q["colors"][0])]
    if q["mix"] == "one" and len(q["colors"]) > 1:
        q["mix"] = "mix"
    return q, notes


def _lum(c):
    h = COLORS[c][1]
    return sum(k * int(h[i:i + 2], 16) for k, i in ((0.3, 0), (0.59, 2), (0.11, 4)))


def partner(c):
    """Хоёр өнгөтэй хээнд нэрлээгүй хоёр дахь өнгө."""
    pair = {"beige": "taupe", "ivory": "greige", "sand": "brown", "greige": "taupe", "taupe": "greige", "camel": "choco", "brown": "beige", "choco": "camel"}
    return pair.get(c) or ("graphite" if _lum(c) > 125 else "ash" if c in ("grey", "graphite", "black", "steel") else "silver")


def clean(p):
    rooms = p.get("rooms") if isinstance(p, dict) else None
    if not isinstance(rooms, dict):
        return {}
    v, box = p.get("v"), p.get("box")
    got = {str(k)[:80]: join(fit(split(q))[0]) for k, q in rooms.items() if split(q)}
    out = {"v": v if isinstance(v, int) and 0 <= v < 100000 else 0, "rooms": got} if got else {}
    if out and isinstance(box, (int, float)) and 0.5 <= box <= 30:
        out["box"] = round(float(box), 2)
    return out


def names(q):
    return " + ".join(COLORS[c][0] for c in q["colors"])


def title(value):
    q = split(value)
    if q["roll"]:
        return f"бүтнээр, рулоны өргөн {q['roll'] / 1000:g} м, {names(q)}" + f", {TEXTURES[q['tex']][0]}"
    how = [LAYS[q["lay"]][0]] + ([MIXES[q["mix"]][0]] if q["mix"] != "one" else [])
    return f"{q['size']} см хавтан, {names(q)}" + f", {TEXTURES[q['tex']][0]}" + f"; {', '.join(how)}"


def brief(value, most=2):
    """Хүснэгтийн нүдэнд багтах богино нэр."""
    q = split(value)
    cols = names(q) if len(q["colors"]) <= most else f"{len(q['colors'])} өнгө"
    if q["roll"]:
        return f"Хивсэнцэр бүтнээр, рулон {q['roll'] / 1000:g} м, {cols}"
    return f"Хивсэнцэр {q['size']} см, {cols}; " + ", ".join([LAYS[q["lay"]][0].split(" (")[0]] + ([MIXES[q["mix"]][0]] if q["mix"] != "one" else []))


# ---------- Өрөөнүүд ----------
def EL_kind(name):
    import jarvis_elev as EL
    return EL._kind(name)


def _zone(plan, r):
    import jarvis_elev as EL
    import jarvis_finish as FN
    k = EL._kind(r["name"])
    return "wet" if k in ("wc", "kitchen") else FN.zone(plan, k, r["name"])


def _bars(plan):
    """{(давхар, өрөөний дэс): барын хүрээ}: баар, кассын доор хавтан шал хэвээр."""
    import jarvis_acadpro as PR
    import jarvis_light as LT
    if plan.get("purpose", "house") not in PR.PUBLIC or plan.get("purpose") == "office":
        return {}
    out = {}
    for li in range(len(plan["levels"])):
        B, _ = PR.floor_ops(plan, li, 100, PR.opening_types(plan), grid=PR.shared_axes(plan), furniture_fn=LT.furniture_fn(plan), tables=False)
        b = (getattr(B, "bar", None) or {}).get("box")
        for i, q in enumerate(B.room_rects):
            if b and PR._overlap(q[0], b):
                out[(li, i)] = tuple(b)
                break
    return out


def rooms(plan):
    """[{"level", "idx", "tag", "value", "name", "rect" (мм), "hole", "seed"}] хивсэнцэртэй өрөө бүр; тэмдэг нь Ш-3, Ш-4 ... утга бүрд нэг."""
    import jarvis_acadpro as PR
    import jarvis_wallpaint as WP
    p = clean(plan.get("carpets")).get("rooms") or {}
    out, tags, bars = [], {}, None
    for li, lv in enumerate(plan["levels"]) if p else ():
        for i, (k, r) in enumerate(zip(WP.keys(plan, li), lv["rooms"])):
            if k not in p or _zone(plan, r) in ("wet", "stairs"):
                continue
            bars = _bars(plan) if bars is None else bars
            tag = tags.setdefault(p[k], f"Ш-{FIRST_TAG + len(tags)}")
            out.append({"level": li, "idx": i, "key": k, "tag": tag, "value": p[k], "name": r["name"], "rect": PR.net_rect(r, plan), "hole": bars.get((li, i)), "seed": 97 * li + 13 * i + 5})
    return out


def area(t):
    x0, y0, x1, y1 = t["rect"]
    h = t["hole"]
    cut = max(0, min(x1, h[2]) - max(x0, h[0])) * max(0, min(y1, h[3]) - max(y0, h[1])) if h else 0
    return ((x1 - x0) * (y1 - y0) - cut) / 1e6


# ---------- Тавилт ----------
def _phase(n, step):
    """Хоёр захын хэсэг тэнцүү, аль болох том байхаар эхлэх цэг (мм, <= 0)."""
    best = None
    for c in (0, step / 2):
        p = (n / 2 + c) % step
        edge = p if p > 1 else step
        if best is None or edge > best[0]:
            best = (edge, p)
    return best[1] - step


def lay(value, rect, seed=0):
    """Өрөөг бүрхэх хавтангууд: [(x0, y0, x1, y1, судал нь y дагуу эсэх 0/1, өнгөний дугаар)], мм, хана давсан хэсэгтэй нь. Бүтнээр бол зурвасууд."""
    q = split(value)
    X0, Y0, X1, Y1 = rect
    U, V = X1 - X0, Y1 - Y0
    if q["roll"]:
        flip = strips(q["roll"], U, V)[0]
    else:
        flip = U < V                                      # банзны урт тал өрөөний урт талын дагуу
    if flip:
        U, V = V, U
    out = []                                              # (u, v, du, dv, босоо эсэх, мөр, багана)
    L, W = q["L"], q["W"]
    if q["roll"]:
        out = [(0, i * q["roll"], U, min(q["roll"], V - i * q["roll"]), 0, i, 0) for i in range(math.ceil((V - 1) / q["roll"]))]
    elif q["lay"] == "herring":                           # хананд параллель ёлк: (W, W) ба (2L, 0)-оор давтагдана
        for i in range(-int(L / W) - 1, int(V / W) + int(L / W) + 2):
            for j in range(-int(V / (2 * L)) - 2, int(U / (2 * L)) + 2):
                u, v = i * W + j * 2 * L, i * W
                out += [(u, v, L, W, 0, i, 2 * j), (u + L, v + W - L, W, L, 1, i, 2 * j + 1)]
    elif q["lay"] == "basket":
        n = L // W
        a, b = _phase(U, L), _phase(V, L)
        for i in range(int((U - a) / L) + 1):
            for j in range(int((V - b) / L) + 1):
                for k in range(n):
                    out.append((a + i * L, b + j * L + k * W, L, W, 0, j, i) if (i + j) % 2 == 0 else (a + i * L + k * W, b + j * L, W, L, 1, j, i))
    else:
        b, d = _phase(V, W), {"brick": 1 / 2, "step": 1 / 3}.get(q["lay"], 0)
        a = _phase(U, L) - (L if d else 0)
        for j in range(int((V - b) / W) + 1):
            s = a + L * ((j * d) % 1)
            for i in range(int((U - s) / L) + 1):
                out.append((s + i * L, b + j * W, L, W, (i + j) % 2 if q["lay"] == "turn" else 0, j, i))
    rnd, n, res = random.Random(seed), len(q["colors"]), []
    for u, v, du, dv, turn, j, i in out:
        if u >= U - 1 or v >= V - 1 or u + du <= 1 or v + dv <= 1:
            continue
        if q["mix"] == "one":
            c = 0
        elif q["mix"] == "checker":
            c = (i + j) % n
        elif q["mix"] == "stripe":
            c = j % n
        else:                                             # эхний өнгө давамгай
            c = 0 if rnd.random() < (0.55 if n == 2 else 0.4) else rnd.randrange(1, n)
        x, y, dx, dy = (v, u, dv, du) if flip else (u, v, du, dv)
        res.append((X0 + x, Y0 + y, X0 + x + dx, Y0 + y + dy, turn ^ flip, c))
    return res


def strips(roll, w, d):
    """Бүтнээр: (зурвас y дагуу эсэх, зурвасын тоо, нэг зурвасын урт мм): цөөн заадастай, дараа нь бага метр орох чиг."""
    a, b = (max(1, math.ceil((d - 1) / roll)), w), (max(1, math.ceil((w - 1) / roll)), d)
    flip = (b[0], b[0] * b[1]) < (a[0], a[0] * a[1])
    n, k = b if flip else a
    return flip, n, k + TRIM


def pieces(t):
    """Өрөөнд багтаж огтлогдсон хавтангууд: [(x0, y0, x1, y1, чиг, өнгө, бүтэн эсэх)]. Барын дор бүтэн орсныг хасна."""
    X0, Y0, X1, Y1 = t["rect"]
    h, out = t["hole"], []
    for x0, y0, x1, y1, turn, c in lay(t["value"], t["rect"], t["seed"]):
        a, b, p, q = max(x0, X0), max(y0, Y0), min(x1, X1), min(y1, Y1)
        if p - a < 1 or q - b < 1:
            continue
        if h:                                             # барын хажуугаас шулуун огтолно
            if a >= h[0] - 1 and p <= h[2] + 1 and b >= h[1] - 1 and q <= h[3] + 1:
                continue
            import jarvis_render3d as R3
            parts = R3._solids(a, b, p, q, [h])
        else:
            parts = [(a, b, p, q)]
        for k in parts:
            if k[2] - k[0] >= 1 and k[3] - k[1] >= 1:
                out.append((*k, turn, c, abs((k[2] - k[0]) - (x1 - x0)) < 2 and abs((k[3] - k[1]) - (y1 - y0)) < 2))
    return out


# ---------- Тоо ----------
def _tiles(cuts, L, W):
    """Огтолсон хэсгүүдэд (урт, өргөн) хэдэн хавтан орох вэ: нэг талаар огтолсны үлдэгдлийг дахин хэрэглэнэ, хоёр талаар огтолсонд тус бүр нэг."""
    import jarvis_wallpaper as PP
    ripped = [b for a, b in cuts if a > L - 2]
    short = [a for a, b in cuts if a <= L - 2 and b > W - 2]
    return PP._pack(ripped, W) + PP._pack(short, L) + (len(cuts) - len(ripped) - len(short))


def need(plan):
    """{тэмдэг: {"value", "m2", "rooms": [нэр], "tiles": {өнгө: ширхэг}, "boxes": {өнгө: хайрцаг}, "pcs", "meters", "seams"}}."""
    box, out = clean(plan.get("carpets")).get("box") or BOX, {}
    for t in rooms(plan):
        q = split(t["value"])
        o = out.setdefault(t["tag"], {"value": t["value"], "m2": 0.0, "rooms": [], "full": {}, "cuts": {}, "strips": [], "seams": 0})
        o["m2"] += area(t)
        o["rooms"].append(t["name"])
        if q["roll"]:
            x0, y0, x1, y1 = t["rect"]
            flip, n, k = strips(q["roll"], x1 - x0, y1 - y0)
            wide = (x1 - x0) if flip else (y1 - y0)
            o["strips"] += [(k, q["roll"])] * (n - 1) + [(k, wide - (n - 1) * q["roll"])]
            o["seams"] += n - 1
            continue
        for x0, y0, x1, y1, turn, c, whole in pieces(t):
            key = q["colors"][c]
            o["full"][key] = o["full"].get(key, 0) + whole
            if not whole:
                a, b = (y1 - y0, x1 - x0) if turn and q["L"] != q["W"] else (x1 - x0, y1 - y0)
                o["cuts"].setdefault(key, []).append((a, b))
    import jarvis_wallpaper as PP
    for o in out.values():
        q = split(o["value"])
        if q["roll"]:
            o["meters"] = sum(k * PP._pack([w for n, w in o["strips"] if n == k], q["roll"]) for k in {n for n, _ in o["strips"]}) / 1000      # нарийн захын хэсгүүдийг нэг зурвасаас
            continue
        o["pcs"] = max(1, round(box * 1e6 / (q["L"] * q["W"])))
        o["tiles"] = {c: o["full"].get(c, 0) + _tiles(o["cuts"].get(c, []), q["L"], q["W"]) for c in q["colors"] if c in o["full"]}
        o["boxes"] = {c: math.ceil(n / o["pcs"]) for c, n in o["tiles"].items()}
    return out


def _count(q, o):
    if q["roll"]:
        return f"{o['meters']:.1f} у.м рулон ({q['roll'] / 1000:g} м өргөн), {'заадасгүй' if not o['seams'] else str(o['seams']) + ' заадас'}"
    return ", ".join((f"{COLORS[c][0]} " if len(o["tiles"]) > 1 else "") + f"{n} ш = {o['boxes'][c]} хайрцаг" for c, n in o["tiles"].items())


def rows(plan):
    """Материалын хүснэгтийн мөрүүд: [("Ш-3", нэр, "м²"), ("", "саарал: 12 хайрцаг", "230 ш")]."""
    out = []
    for tag, o in need(plan).items():
        q = split(o["value"])
        own = clean(plan["carpets"]).get("box")
        out.append((tag, brief(o["value"]), f"{o['m2']:.1f} м²"))
        if q["roll"]:
            out.append(("", f"{TEXTURES[q['tex']][0]}; зурвас бүрд огтлох нөөц {TRIM} мм; заадас {o['seams']}", f"{o['meters']:.1f} у.м"))
        else:
            out += [("", f"{COLORS[c][0]}, {TEXTURES[q['tex']][0]}: {o['boxes'][c]} хайрцаг ({own or BOX:g} м²{'' if own else ' гэж бодов'}, {o['pcs']} ш)", f"{n} ш") for c, n in o["tiles"].items()]
    return out


def report(plan):
    """Хэрэглэгчид: төрөл бүр аль өрөөнд, хэдэн м², хэдэн хайрцаг."""
    return [f"{tag} {title(o['value'])}: {', '.join(dict.fromkeys(o['rooms']))}; {o['m2']:.1f} м², {_count(split(o['value']), o)}" for tag, o in need(plan).items()]


def note(plan):
    got = [split(o["value"]) for o in need(plan).values()]
    if not got:
        return ""
    s = ""
    if any(not q["roll"] for q in got):
        own = clean(plan.get("carpets")).get("box")
        s = f"1 хайрцгийг {own or BOX:g} м² гэж бодов." + ("" if own else " Дэлгүүрийнх өөр бол \"neg hairtsagt 4 m2\" гэж бичээрэй, дахин бодно.") + " "
    return s + "Нөөц ороогүй: солиход зориулж 3-5% илүү, нэг цувралаас (batch) аваарай. Хэмжээг газар дээр нь шалгана."


# ---------- Сонгох ----------
def _default(plan, style, n=0):
    import jarvis_finish as FN
    pool = POOL.get(style) or POOL["scandinavian"]
    cols = pool[n % len(pool)].split("+")
    return {"size": "50x50", "lay": "turn", "mix": "mix" if len(cols) > 1 else "one", "tex": "cut" if plan.get("purpose", "house") in FN.HOME else "loop", "colors": cols}


def _merge(q, want):
    """Одоогийн утга дээр хүсэлтийг тавина: (утга, тайлбар)."""
    q, said = dict(q), [k for k in ("size", "lay", "mix", "tex", "colors") if want.get(k)]
    if want.get("size") and want["size"] != q["size"]:
        old, q["size"] = q["size"], want["size"]
        if not q["size"].startswith("r"):                 # хэмжээ солигдвол тавилтыг нь дагуулж сонгоно
            a, b = (int(v) for v in q["size"].split("x"))
            was = None if old.startswith("r") else [int(v) for v in old.split("x")]
            if not was or (was[0] == was[1]) != (a == b):
                q["lay"] = "turn" if a == b else "step" if max(a, b) >= 3 * min(a, b) else "brick"
    for k in ("lay", "mix", "tex"):
        q[k] = want.get(k) or q[k]
    if want.get("colors"):
        q["colors"] = list(want["colors"])
        if not want.get("mix"):
            q["mix"] = "one" if len(q["colors"]) == 1 else q["mix"] if q["mix"] != "one" else "mix"
    return fit(q, said)


def apply(plan, want, style):
    """Хүсэлтийг тусгасан (carpets, тайлбарууд); болохгүй бол (None, [шалтгаан])."""
    import jarvis_finish as FN
    import jarvis_wallpaint as WP
    old = clean(plan.get("carpets"))
    now, v = dict(old.get("rooms") or {}), old.get("v", 0) + 1
    if want["do"] == "box":
        return (dict(old, box=want["box"]), []) if now else (None, ["Энэ зурагт хавтан хивсэнцэр алга."])
    all_ = [(k, _zone(plan, r), r["name"]) for li, lv in enumerate(plan["levels"]) for k, r in zip(WP.keys(plan, li), lv["rooms"])]
    dry = [q for q in all_ if q[1] not in ("wet", "stairs")]
    zones = want["rooms"]
    if zones and "*" not in zones:
        there = [q for q in dry if q[1] in zones]
        if not there:
            return None, ["Гал тогоо, ариун цэврийн өрөөнд хивсэнцэр дэвсдэггүй (чийг, толбо)." if set(zones) & {"kitchen", "wet"} else "Нэрлэсэн өрөө энэ зурагт алга."]
    elif want["do"] in ("drop", "next") or now and not zones:      # байгаа хивсэнцэрээ өөрчилж байна
        there = [q for q in dry if q[0] in now]
        if not there:
            return None, ["Энэ зурагт хивсэнцэр алга."]
    else:
        skip = () if zones else ("storage", "server") + (("corridor", "reception", "other") if plan.get("purpose", "house") in FN.HOME else ())
        there = [q for q in dry if q[1] not in skip] or dry
        if not there:
            return None, ["Хивсэнцэр дэвсэх хуурай өрөө энэ зурагт олдсонгүй."]
    if want["do"] == "drop":
        for k, *_ in there:
            now.pop(k, None)
        return ({**old, "v": v, "rooms": now} if now else {}), []
    notes, pool = [], list(POOL.get(style) or POOL["scandinavian"])
    for k, *_ in there:
        q = split(now[k]) if k in now else _default(plan, style)
        if want["do"] == "next":
            c = "+".join(q["colors"])
            q["colors"] = pool[(pool.index(c) + 1) % len(pool) if c in pool else v % len(pool)].split("+")
            q["mix"] = "one" if len(q["colors"]) == 1 else q["mix"] if q["mix"] != "one" else "mix"
        q, why = _merge(q, want)
        notes += [n for n in why if n not in notes]
        now[k] = join(q)
    if now == old.get("rooms"):                           # өөрчлөгдөх зүйлгүй: зургийг дахин зурахгүй
        return old, notes
    return {**({"box": old["box"]} if old.get("box") else {}), "v": v, "rooms": now}, notes


# ---------- Хүсэлт ----------
WORDS = ["хивсэнцэр", "хивсэнцр", "hivsentser", "hivsentsr", "hivsencer", "hivsenser", "hivsenter", "хивсэн", "hivsen", "дорож", "дрож", "doroj", "droj", "dorozh", "ковролин", "kovrolin", "kovralin", "ковралин", "carpet"]
RUG = ["хивс", "hivs"]
ROLL = ["бүтнээр", "butneer", "bvtneer", "бүтэн", "buten", "bvten", "рулон", "rulon"]
COUNT = ["хайрцаг", "hairtsag", "hairtsg", "hairchag", "haircag", "ширхэг", "shirheg", "тооц", "toots", "хэдэн", "heden", "хэд!", "hed!", "бодо", "bodo"]
SHOW = ["харуул", "haruul", "үзүүл", "uzuul", "vzuul", "жагсаа", "jagsaa", "сонголт", "songolt", "каталог", "katalog", "ямар", "yamar", "юу", "yu!", "uu!", "уу!", "vv!", "төрөл", "turul", "torol"]
SET = ["болго", "bolgo", "соль", "soli", "сонгоё", "songoy", "сонго!", "songo!", "сонгоод", "songood", "сонгоорой", "songooroi", "тавь", "tavi", "тави", "оруул", "oruul", "хий", "hii", "нэм", "nem", "авъя", "avya", "авья",
       "зур!", "zur!", "дэвс", "devs", "наа", "naa"]
NEXT = ["өөр", "uur", "oor!", "өөрөөр", "ondoo", "өөрчил", "uurchil", "oorchil", "дараагийн", "daraagiin"]
DROP = ["хас!", "has!", "хасаа", "hasaa", "hasaj", "hasah", "устга", "ustga", "арилга", "arilga", "болиул", "boliul", "дорожгүй", "drojgui", "dorojgui"]
ALL = ["бүх", "buh", "bvh", "bugd", "бүгд", "бүхий"]
NEW = ["зур!", "zur!", "зураад", "zuraad", "төлөвл", "tuluvl", "tolovl", "хийж", "hiij"]
PLACES = ["оффис", "офис", "offic", "ofic", "offis", "ofis", "байшин", "baishin", "хаус", "haus", "house", "condo", "кондо", "кафе", "kafe", "cafe", "дэлгүүр", "delguur", "ресторан", "restoran", "салон", "salon", "bar!", "бар!"]
MORE = {"corridor": ["коридор", "koridor", "corridor"], "open": ["ажлын талбай", "ajliin talbai", "ажлын байр", "ajliin bair"], "kitchen": ["гал тогоо", "gal togoo"], "wet": ["ариун цэвр", "ariun tsevr", "угаалг", "ugaalg", "жорлон", "jorlon"],
        "relax": ["тайвшр", "taivshr"], "treat": ["массаж", "massaj"]}
_END = r"(?:аар|оор|ээр|өөр|aar|oor|eer|uur|ыг|ийг|iig|yg|ig|той|тэй|тай|toi|tei|tai|ын|ийн|iin|yn|руу|ruu)?(?!\w)"
_BASE = [("grey", "саарал|saaral|sarl|grey|gray"), ("beige", "шаргал|shargal|бэж|bej|крем|krem"), ("yellow", "шар|shar"), ("brown", "бор|bor"), ("choco", "хурэн|хурен|huren|hvren|шоколад|shokolad"), ("sky", "цэнхэр|tsenher|tsenhar|cenher|tsenkher"),
         ("blue", "хох|хух|huh|hoh|hvh|khukh"), ("green", "ногоон|nogoon|nogon"), ("red", "улаан|ulaan|ulan"), ("pink", "ягаан|yagaan|yagan"), ("ivory", "цагаан|tsagaan|cagaan"), ("black", "хар|har")]
_SPECIAL = [("lilac", "(?:цайвар|tsaivar|caivar) (?:нил|nil) (?:ягаан|yagaan)"), ("plum", "(?:нил|nil) (?:ягаан|yagaan)"), ("orange", "(?:улбар|ulbar)(?: (?:шар|shar))?|жүрж|jurj|orange"), ("mustard", "(?:гич|gich) (?:шар|shar)"),
            ("steel", r"(?:хохов|хухов|huhuv|hohov|huhev)\w* (?:саарал|saaral)|(?:хох|huh|hoh) (?:саарал|saaral)"), ("silver", r"(?:монголог|мунгулуг|mungulug|mongolog|мөнгөлөг)(?: (?:саарал|saaral))?"),
            ("greige", "(?:саарал|saaral) (?:шаргал|shargal)"), ("taupe", "(?:бор|bor) (?:саарал|saaral)|(?:саарал|saaral) (?:бор|bor)"), ("sand", r"(?:элсэн|elsen)(?: (?:шар|shar)(?!\w))?"), ("camel", r"(?:тэмээн|temeen)(?: (?:бор|bor)(?!\w))?"),
            ("teal", "(?:ногоон|nogoon) (?:хох|huh|hoh)|(?:хох|huh|hoh) (?:ногоон|nogoon)"), ("olive", r"(?:чидун|chidun)(?: (?:ногоон|nogoon))?"), ("lime", "(?:тод|tod) (?:ногоон|nogoon)"), ("ivory", "(?:цагаан|tsagaan|cagaan) (?:шаргал|shargal)"),
            ("wine", r"(?:дарс|dars)\w*(?: (?:улаан|ulaan))?|(?:бараан|хар|baraan|har) (?:улаан|ulaan)|бордо|bordo"), ("terra", r"(?:шавар|shavar)(?: (?:улаан|ulaan))?|терракот\w*|terrakot\w*")]
_DARK = {"grey": "graphite", "blue": "navy", "sky": "blue", "green": "forest", "brown": "choco", "choco": "choco", "beige": "camel", "yellow": "mustard", "pink": "plum", "red": "wine"}
_LIGHT = {"grey": "ash", "blue": "sky", "green": "mint", "brown": "camel", "beige": "ivory", "yellow": "sand", "red": "terra", "choco": "brown"}


def colors(c):
    """Бичвэрт нэрлэсэн өнгөнүүд, дарааллаараа: "har huh, saaral holij" → ["navy", "grey"]."""
    c = c.lower().replace("ө", "о").replace("ү", "у").replace("ё", "е")
    found = []

    def take(rx, key):
        nonlocal c
        for m in re.finditer(rx, c):
            found.append((m.start(), key(m) if callable(key) else key))
        c = re.sub(rx, lambda m: " " * len(m.group(0)), c)
    for key, words in _SPECIAL:
        take(r"(?<!\w)(?:" + words + r")" + _END, key)
    for mod, table in ((r"бараан|хар|baraan|har", _DARK), (r"цайвар|tsaivar|caivar", _LIGHT)):
        for key, words in _BASE:
            if key in table:
                take(rf"(?<!\w)(?:{mod}) (?:{words}){_END}", table[key])
    for key, words in _BASE:
        take(rf"(?<!\w)(?:{words}){_END}", key)
    take(r"(?<!\w)(?:бараан|baraan)" + _END, "graphite")
    take(r"(?<!\w)(?:цайвар|tsaivar|caivar)" + _END, "ash")
    return list(dict.fromkeys(k for _, k in sorted(found)))[:4]


def _numbers(c):
    """"5-r ongo", "3, 12-r ongiig holi" → өнгөний түлхүүрүүд."""
    m = re.search(r"(?<![\w.])((?:\d{1,2}\s*(?:,|ба|ba|болон|bolon|\+|-?\s*(?:р|r)\s*(?:,|ба|ba|болон|bolon)?)\s*)*\d{1,2})\s*-?\s*(?:р|r|ыг|ийг|iig|yg|дугаар|dugaar)(?!\w)(?!\s*(?:давхар|давхр|davhar|davhr|өрөө|uruu|oroo|delgees|дэлгээс))", c)
    return list(dict.fromkeys(KEYS[int(n) - 1] for n in re.findall(r"\d+", m.group(1)) if 1 <= int(n) <= len(KEYS)))[:4] if m else []


def size_of(c, has):
    """Хавтангийн хэмжээ см-ээр "50x25", бүтнээр бол "r400"; хэлээгүй бол None. Байшингийн хэмжээг (12x10 м) авахгүй."""
    for m in re.finditer(r"(?<![\d.,])(\d{2,4})\s*[*xх×]\s*(\d{2,4})(?![\d.,]*\d)", c):
        a, b = int(m.group(1)), int(m.group(2))
        if max(a, b) > 200 and min(a, b) >= 200:          # мм
            a, b = a // 10, b // 10
        if min(a, b) >= 20 and max(a, b) <= 200 and min(a, b) % 1 == 0:
            return f"{a}x{b}"
    if has(ROLL):
        m = re.search(r"(?<![\d.,xх*])([2-5](?:[.,]\d{1,2})?)\s*(?:м|m|метр\w*|metr\w*)(?!\w|2|²)", c)
        return f"r{round(float(m.group(1).replace(',', '.')) * 100)}" if m else "r400"
    return None


def _parse(c, has):
    import jarvis_walls as WD
    zones = [z for z, ws in {**WD.ROOMS, **MORE}.items() if has(ws)] or (["*"] if has(ALL) else [])
    if "open" in zones and "manager" in zones:
        zones.remove("manager")
    pick = lambda table: next((k for k, v in table.items() if has(v[1])), None)
    return {"do": "show", "size": size_of(c, has), "lay": pick(LAYS), "mix": pick(MIXES), "tex": pick(TEXTURES), "colors": _numbers(c) or colors(c), "rooms": zones, "box": None}


def is_new(c, has):
    """Шинэ зургийн хүсэлт: "22x8 offis zur, saaral drojtoi"."""
    return bool(has(PLACES) and (has(NEW) or re.search(r"(?<!\d)\d{1,2}(?:[.,]\d)?\s*[*xх]\s*\d(?:[.,]\d)?(?!\d)", c)) and re.search(r"\d\s*[*xх]\s*\d", c))


def request(c, has, shown=False):
    """{"do": show|set|next|drop|count|box, "size", "lay", "mix", "tex", "colors", "rooms", "box"}; хивсэнцэрийн тухай биш бол None.
    shown: сая каталог, тооцоог нь харуулсан тул "5-r ongiig songo", "neg hairtsagt 4 m2" гэвэл хивсэнцэрийнх."""
    named = has(WORDS) or has(RUG) and (has(ROLL[:6]) or bool(size_of(c, lambda ws: False)))
    short = shown and len(c.split()) <= 6 and (has(COUNT[:5]) or bool(_numbers(c)) and has(["сонго", "songo", "авъя", "avya", "авья", "тавь", "tavi", "болго", "bolgo", "холи", "holi"]))
    if not named and not short:
        return None
    if is_new(c, has):                                    # named()
        return None
    out = _parse(c, has)
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:м2|м²|m2|m²|мкв|mkv|м\.?кв|метр кв|metr kv)", c)
    if m and has(COUNT[:5]) and 0.5 <= float(m.group(1).replace(",", ".")) <= 30:
        return dict(out, do="box", box=float(m.group(1).replace(",", ".")))
    if has(DROP):
        return dict(out, do="drop")
    told = any(out[k] for k in ("size", "lay", "mix", "tex", "colors"))
    if has(["харуул", "haruul", "сонголт", "songolt", "каталог", "katalog"]) and not has(["нэм", "nem"]) and not has(["тавь", "tavi", "дэвс", "devs"]):
        return out
    if has(NEXT) and not told and (has(SET) or not has(SHOW)):
        return dict(out, do="next")
    if has(COUNT) and not told:
        return dict(out, do="count")
    if has(SET):
        return dict(out, do="set")
    return dict(out, do="count") if has(COUNT) else dict(out, do="set") if told and not has(SHOW) else out


def named(c, has_in):
    """Шинэ зургийн командад: зөвхөн хивсэнцэр дурдсан хэсгээс нь хэмжээ, өнгөө авна. Дурдаагүй бол None. has_in(хэсэг, үгс): main-ийн _has."""
    parts = re.split(r"[.;\n]|,(?!\s*\d+\s*-?\s*[рr]\b)", c)
    i = next((i for i, p in enumerate(parts) if has_in(p, WORDS)), None)
    if i is None or has_in(parts[i], DROP):
        return None
    part = parts[i]
    while i and not has_in(parts[i - 1], PLACES) and (size_of(parts[i - 1], lambda ws: False) or len(colors(parts[i - 1])) * 2 >= len(parts[i - 1].split()) > 0):      # "50x50 saaral, har huh holimog drojtoi"
        i -= 1
        part = parts[i] + ", " + part
    k = re.search(r"\w*(?:" + "|".join(re.escape(p) for p in PLACES if not p.endswith("!")) + r")\w*", part)
    word = min((m.start() for w in WORDS for m in [re.search(r"(?<!\w)" + re.escape(w.rstrip("!")), part)] if m), default=0)
    if k and k.start() < word:                            # "nogoon offis zur saaral drojtoi": барилгын өнгө биш
        part = part[k.end():]
    return dict(_parse(part, lambda ws: has_in(part, ws)), do="set")


def listing(plan=None):
    out = ["Хэмжээ: " + ", ".join(SIZES) + " см хавтан, эсвэл бүтнээр (рулон 3-5 м өргөн). Өөр хэмжээг ч бичиж болно.",
           "Өнгө: " + ", ".join(f"{i}. {v[0]}" for i, v in enumerate(COLORS.values(), 1)) + ".",
           "Тавилт: " + ", ".join(v[0] for v in LAYS.values()) + ".", "Олон өнгөтэй бол: " + ", ".join(v[0] for v in MIXES.values()) + ".",
           "Гадаргуу: " + ", ".join(v[0] for v in TEXTURES.values()) + "."]
    got = report(plan) if plan else []
    return "\n".join(out + (["Одоо зурагт:"] + ["• " + r for r in got] if got else []))


# ---------- Шалны зураг ----------
def _merge_lines(segs):
    """Нэг шулуун дээрх хэрчмүүдийг нэгтгэнэ: {(чиг, байрлал): [(a, b)]} → [(чиг, байрлал, a, b)]."""
    out = []
    for (o, c), row in segs.items():
        row.sort()
        a, b = row[0]
        for p, q in row[1:]:
            if p <= b + 2:
                b = max(b, q)
            else:
                out.append((o, c, a, b))
                a, b = p, q
        out.append((o, c, a, b))
    return out


def draw(B, t, rect):
    """Шалны хуудсанд: хавтан бүрийн заадас, хоёр дахь өнгө штрихтэй, эхлэх цэг, тэмдэг. rect: өрөөний хуудсан дээрх байрлал."""
    import jarvis_acadpro as PR
    dx, dy = rect[0] - t["rect"][0], rect[1] - t["rect"][1]
    q, segs, runs = split(t["value"]), {}, {}
    B.pl(LAYER, PR._rect(*rect))
    for x0, y0, x1, y1, turn, c, _ in pieces(t):
        for o, k, a, b in (("h", y0, x0, x1), ("h", y1, x0, x1), ("v", x0, y0, y1), ("v", x1, y0, y1)):
            lo, hi = (t["rect"][1], t["rect"][3]) if o == "h" else (t["rect"][0], t["rect"][2])
            if lo + 2 < k < hi - 2:
                segs.setdefault((o, round(k)), []).append((a, b))
        if c:
            runs.setdefault((c, round(y0), round(y1)), []).append((x0, x1))
    for o, k, a, b in _merge_lines(segs):
        B.line(LAYER, (a + dx, k + dy) if o == "h" else (k + dx, a + dy), (b + dx, k + dy) if o == "h" else (k + dx, b + dy))
    for (c, y0, y1), row in runs.items():                 # зэргэлдээ ижил өнгийг нэг штрихээр
        for _, _, a, b in _merge_lines({("h", 0): row}):
            B.pl(LAYER, PR._rect(a + dx, y0 + dy, b + dx, y1 + dy), hatch=(LAYER, "_USER_X" if c == 3 else "_USER", {1: 0.3, 2: 0.6, 3: 0.45}[c] * B.sc))
    put_tag(B, t["tag"], rect, LAYER)


def put_tag(B, tag, rect, layer):
    """Шалны тэмдэг: өрөөний дугаар, хаалгатай давхцахгүй цэгт."""
    import jarvis_acadpro as PR
    w, h = B.h(4.2), B.h(1.7)
    x0, y0, x1, y1 = rect
    best = None
    for fy in (0.5, 0.3, 0.7, 0.18, 0.82):
        for fx in (0.5, 0.25, 0.75, 0.15, 0.85):
            c = (x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy)
            box = (c[0] - w, c[1] - h, c[0] + w, c[1] + h)
            n = 3 * sum(PR._overlap(box, z) for z in B.boxes) + sum(PR._overlap(box, z) for z in B.doorz)
            if best is None or n < best[0]:
                best = (n, c, box)
    B.boxes.append(best[2])
    B.pl(layer, PR._rect(*best[2]))
    B.text("A-ANNO-TEXT", tag, best[1], 2.2)


def legend(plan, level):
    """Шалны хуудасны тайлбар: [("Ш-3", ...)] зөвхөн энэ давхрынх."""
    out = []
    for tag, v in {t["tag"]: t["value"] for t in rooms(plan) if t["level"] == level}.items():
        q = split(v)
        out.append((tag, brief(v, 1)))
        if len(q["colors"]) > 1:
            out.append(("", "штрихгүй: " + COLORS[q["colors"][0]][0] + "; штрихтэй: " + ", ".join(f"{COLORS[c][0]}{('', ' (сийрэг)', ' (тор)')[i]}" for i, c in enumerate(q["colors"][1:]))))
    return out


# ---------- Зураг ----------
_rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
UNIT = 1000                      # нэхээсийн зургийн тал, мм


def fibre(tex, color, px=1200):
    """1x1 м нэхээс, давтагдахдаа ирмэг нь таарна; судал нь босоо."""
    from PIL import Image, ImageChops
    import jarvis_wallpaper as PP
    rnd, h = random.Random(len(tex) * 7 + KEYS.index(color)), _rgb(COLORS[color][1])
    n = lambda a, b: PP._noise((px, px), (max(1, int(UNIT / a)), max(1, int(UNIT / b))), rnd)
    layers = {"loop": [(n(3.4, 4.2), 0.42), (n(9, 14), 0.12), (n(3.4, 120), 0.12)], "cut": [(n(2, 2), 0.3), (n(14, 14), 0.1), (n(140, 140), 0.1)],
              "line": [(n(5, 260), 0.42), (n(3.2, 4.2), 0.3), (n(26, 700), 0.16)], "fleck": [(n(3.4, 4.2), 0.36), (n(12, 16), 0.1)]}[tex]
    im = Image.new("RGB", (px, px), h)
    if tex == "fleck":                                    # цайвар, бараан ширхэг
        for k, tone in ((1, tuple(min(255, round(v * 1.55 + 26)) for v in h)), (2, tuple(round(v * 0.5) for v in h))):
            im.paste(Image.new("RGB", (px, px), tone), (0, 0), n(4, 5).point(lambda v, k=k: 255 if v > 200 + 6 * k else 0))
    for g, k in layers:
        lut = [round(255 * (1 - k * (1 - v / 255))) for v in range(256)]
        im = ImageChops.multiply(im, Image.merge("RGB", [g.point(lut)] * 3))
    up = 1 / math.prod(1 - k / 2 for _, k in layers)
    return im.point([min(255, round(v * up)) for v in range(256)] * 3)


def paint(value, w, d, k, seed=5):
    """w x d мм шалны дээрээс харсан зураг, k пиксел/мм; y дээшээ."""
    from PIL import Image, ImageDraw
    q = split(value)
    W, H = max(2, round(w * k)), max(2, round(d * k))
    n = max(16, round(UNIT * k))
    tex = [fibre(q["tex"], c, 1200 if k > 0.6 else 600).resize((n, n), Image.LANCZOS) for c in q["colors"]]
    tex = [(t, t.transpose(Image.ROTATE_90)) for t in tex]
    im, rnd = Image.new("RGB", (W, H), _rgb(COLORS[q["colors"][0]][1])), random.Random(3)
    dr = ImageDraw.Draw(im)
    for x0, y0, x1, y1, turn, c in lay(value, (0, 0, w, d), seed):
        a, b, p, r = round(max(0, x0) * k), round(H - min(d, y1) * k), round(min(w, x1) * k), round(H - max(0, y0) * k)
        if p <= a or r <= b:
            continue
        t, tone = tex[c][turn], (0.955 if turn else 1.0) * rnd.uniform(0.985, 1.015)
        big = Image.new("RGB", (p - a, r - b))
        ox, oy = (0, 0) if q["roll"] else (rnd.randrange(n), rnd.randrange(n))
        for i in range(-1, (p - a) // n + 1):
            for j in range(-1, (r - b) // n + 1):
                big.paste(t, (i * n + ox, j * n + oy))
        im.paste(big.point([min(255, round(v * tone)) for v in range(256)] * 3), (a, b))
        if k > 0.12:
            dark = tuple(round(v * 0.72) for v in _rgb(COLORS[q["colors"][c]][1]))
            dr.line((a, b, p, b), fill=dark), dr.line((a, b, a, r), fill=dark)
    return im


def hex_of(value):
    """Шалны дундаж өнгө."""
    q = split(value)
    k = [1.0] if len(q["colors"]) == 1 else [0.55, 0.45] if len(q["colors"]) == 2 and q["mix"] == "mix" else [1 / len(q["colors"])] * len(q["colors"])
    return "".join(f"{round(sum(f * _rgb(COLORS[c][1])[i] for f, c in zip(k, q['colors']))):02X}" for i in range(3))


# ---------- Рендер ----------
def scene(t):
    """Нэг өрөөний хивсэнцэр рендерт, метрээр."""
    q, f = split(t["value"]), lambda v: round(v / 1000, 4)
    return {"tex": q["tex"], "roll": bool(q["roll"]), "mats": [f"{q['tex']}_{c}" for c in q["colors"]], "hex": [COLORS[c][1] for c in q["colors"]],
            "hole": [f(v) for v in t["hole"]] if t["hole"] else None, "tiles": [[f(x0), f(y0), f(x1), f(y1), turn, c] for x0, y0, x1, y1, turn, c, _ in pieces(t)]}


def dress(sc, folder):
    """Рендерийн сценд нэхээсийн зургийг бэлдэнэ: sc["carpets"] = {"loop_grey": файл}."""
    from pathlib import Path
    out = {}
    for r in sc["rooms"]:
        for name in (r.get("carpet") or {}).get("mats", ()):
            if name not in out:
                path = Path(folder) / f"{name}.png"
                path.parent.mkdir(parents=True, exist_ok=True)
                fibre(*name.split("_")).save(path)
                out[name] = str(path)
    sc["carpets"] = out
    return out


# ---------- SketchUp ----------
def su_floor(plan, base):
    return su_layer(plan, base, rooms(plan), "Хивсэнцэр", "carpet", lambda t, w, d, k: paint(t["value"], w, d, k, t["seed"]), hex_of)


def su_layer(plan, base, items, name, var, image, color):
    """Ruby мөрүүд: өрөө бүрд 6 мм шалны давхарга, тавилтынхаа зурагтай (хивсэнцэр, зигзаг шал). image(t, w, d, k): PIL зураг, color(утга): дундаж өнгө."""
    import tempfile
    from pathlib import Path
    from PIL import ImageChops
    import jarvis_render3d as R3
    import jarvis_su3d as SU
    out, g = [], f"{var}_g"
    for i, t in enumerate(items):
        x0, y0, x1, y1 = t["rect"]
        w, d, m = x1 - x0, y1 - y0, f"{var}{i}"
        if not out:
            out.append(f"{g} = ents.add_group\n{g}.name = {SU._q(name)}\n{g} = {g}.entities")
        label = SU._q(f"JARVIS {t['tag']} {t['name']} {t['level'] + 1}-{t['idx'] + 1}")
        out.append(f"{m} = JarvisSU.mat(model, {label}, {list(_rgb(color(t['value'])))})")
        try:
            im = image(t, w, d, min(0.5, 1800 / max(w, d)))
            im = ImageChops.offset(im, round(x0 / w * im.width) % im.width, -round(y0 / d * im.height) % im.height)      # SketchUp зургийг эх цэгээс давтана
            path = Path(tempfile.gettempdir()) / "jarvis_shal" / f"{zlib.crc32(repr((t['value'], t['rect'], t['hole'], t['seed'])).encode()):x}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            im.save(path)
            f = SU._q(str(path).replace("\\", "/"))
            out.append(f"if File.exist?({f})\n  {m}.texture = {f}\n  {m}.texture.size = [{w / 1000:.3f}.m, {d / 1000:.3f}.m] if {m}.texture\nend")
        except Exception:                                 # зураггүй бол дундаж өнгөөр
            pass
        z = base + t["level"] * plan["storey"] + 0.008
        for a, b, p, q in R3._solids(x0, y0, x1, y1, [t["hole"]] if t["hole"] else []):
            out.append(f"JarvisSU.box({g}, {a / 1000:.3f}, {b / 1000:.3f}, {z:.3f}, {(p - a) / 1000:.3f}, {(q - b) / 1000:.3f}, 0.006, {m}, {SU._q(name + ' ' + t['tag'])})")
    return out


# ---------- Каталог ----------
SAMPLES = ["50x50/turn/one/loop/grey", "50x50/one/checker/loop/ash+graphite", "50x50/turn/mix/fleck/steel+navy+sky", "50x25/brick/one/loop/beige", "50x25/herring/one/line/taupe",
           "25x100/step/mix/line/grey+graphite+teal", "25x100/herring/stripe/line/greige+olive", "25x100/basket/one/line/navy", "50x100/brick/checker/loop/camel+choco", "r400/one/one/cut/wine"]


def picture(path, color=None):
    """Каталог (PNG): дээр нь дугаартай 32 өнгө, доор нь хэмжээ, тавилт, гадаргуугийн жишээ."""
    from PIL import Image, ImageDraw
    import jarvis_acadpro as PR
    pad, cw, ch, cap = 24, 300, 150, 44
    W = 8 * (cw + pad) + pad
    bw = (W - 6 * pad) // 5
    rows_ = math.ceil(len(COLORS) / 8)
    top = 70 + rows_ * (ch + cap + 12) + 20
    H = top + 60 + 2 * (bw * 3 // 4 + 84) + 70 + 210 + cap + pad
    im = Image.new("RGB", (W, H), (250, 248, 244))
    dr, ink = ImageDraw.Draw(im), (40, 38, 36)
    text = lambda x, y, s, n=24, fill=ink, a="lm": dr.text((x, y), s, font=PR._font(n), fill=fill, anchor=a)
    text(pad, 36, "Өнгө: дугаараар нь сонгоно", 30)
    for i, (k, v) in enumerate(COLORS.items()):
        x, y = pad + (i % 8) * (cw + pad), 70 + (i // 8) * (ch + cap + 12)
        im.paste(fibre("loop", k, 600).crop((0, 0, cw, ch)), (x, y))
        dr.rounded_rectangle((x + 8, y + 8, x + 52, y + 44), 8, fill=ink)
        text(x + 30, y + 26, str(i + 1), 24, (255, 255, 255), "mm")
        text(x, y + ch + 22, v[0], 24)
    text(pad, top + 24, "Хэмжээ, тавилт (3.2 x 2.4 м хэсэг)", 30)
    for i, v in enumerate(SAMPLES):
        q = split(v)
        if color and not q["roll"]:
            q["colors"] = ([color] + [c for c in q["colors"] if c != color])[:len(q["colors"])]
        elif color:
            q["colors"] = [color]
        x, y = pad + (i % 5) * (bw + pad), top + 60 + (i // 5) * (bw * 3 // 4 + 84)
        im.paste(paint(join(q), 3200, 2400, bw / 3200).resize((bw, bw * 3 // 4)), (x, y))
        text(x, y + bw * 3 // 4 + 22, "Бүтнээр, рулоноор" if q["roll"] else f"{q['size']} см", 25)
        how = names(q) if q["roll"] else LAYS[q["lay"]][0].split(" (")[0] + (f", {MIXES[q['mix']][0]}" if q["mix"] != "one" else "")
        text(x, y + bw * 3 // 4 + 52, how, 21, (105, 100, 94))
    y = top + 60 + 2 * (bw * 3 // 4 + 84)
    text(pad, y + 30, "Гадаргуу (40 x 14 см, ойроос)", 30)
    tw = (W - 5 * pad) // 4
    for i, (k, v) in enumerate(TEXTURES.items()):
        x = pad + i * (tw + pad)
        im.paste(fibre(k, color or "steel").crop((0, 0, 480, 168)).resize((tw, 210), Image.LANCZOS), (x, y + 66))
        text(x, y + 66 + 210 + 24, v[0], 24)
    im.save(path)
    return path
