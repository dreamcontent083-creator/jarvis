"""JARVIS: айлын планд тавьсан тавилгын тухай асуулт, засвар. AI хэрэггүй.

"2 shiree yagaad baigaa yum", "neg shireeg has", "shireeg baruun tiish 1 metr zoo", "buidang zuun hana ruu zoo", "shireeg erguul".
Засварыг plan["furnedit"]-д дарааллаар нь хадгалж, jarvis_house.furniture өрөөг тавилжуулсны дараа хийнэ: план, дэлгээс, гэрэл, рендер бүгд ижил.
"""
import math
import re

HEALTH = [("draw", "Тавилга хасах", "hoolnii shireeg has", {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "changed": "furnedit", "sheets": 15}),
          ("draw", "Гал тогоо, зочны өрөө нэг өрөөнд", "autocad deer 8*6 hemjeetei oroond gal togoo zochnii oroo 2 negdsen baidlaar zur", {"rooms": ["Зочны өрөө, гал тогоо"], "sheets": 1})]

# түлхүүр: (нэр, зурах функцүүд, үгс). Дараалал чухал: "ажлын ширээ" нь "ширээ"-нээс өмнө
ITEMS = {
    "desk": ("ажлын ширээ", ("_desk",), r"(?:ajl|ajil|ажл|bichg|бичг|komp|comp|комп)\w*\s+(?:shire|шире|ширэ)\w*"),
    "coffee": ("намхан ширээ", (), r"(?:jurnal|журнал|namhan|намхан|buidan\w*|буйдан\w*)\w*\s+(?:urdah\s+|урдах\s+)?(?:shire|ширэ)\w*"),
    "night": ("орны шүүгээ", ("_nightstand",), r"(?:ornii|orny|орны)\s+(?:hajuu\w*\s+|хажуу\w*\s+)?(?:shuug|шууг)\w*"),
    "wardrobe": ("хувцасны шүүгээ", ("_wardrobe",), r"(?:huvts|хувц)\w*\s+(?:shuug|шууг|shkaf|шкаф)\w*|(?:shkaf|шкаф)\w*"),
    "shelf": ("тавиур", ("_shelf",), r"(?:taviur|тавиур)\w*|(?:nomiin|nomyn|номын)\s+(?:shuug|шууг)\w*"),
    "armchair": ("түшлэгтэй сандал", ("_armchair",), r"(?:tushleg|тушлэг)\w*(?:\s+(?:sanda|санда)\w*)?|(?:fotel|фотел)\w*"),
    "table": ("хоолны ширээ", ("_dining", "_round_table"), r"(?:shire|ширэ)\w*"),
    "chair": ("сандал", (), r"(?:sanda?l|санда?л)\w*"),
    "sofa": ("буйдан", ("_sofa_set",), r"(?:buidan|buydan|буйдан|divan|диван)\w*"),
    "tv": ("ТВ", ("_tv",), r"(?:tv|тв|televi\w*|телеви\w*|zuragt|зурагт)(?:iig|ийг|г|g|-g)?(?!\w)"),
    "fridge": ("хөргөгч", ("_fridge",), r"(?:horgog|hurgug|horgug|хоргог)\w*"),
    "bed": ("ор", ("_bed",), r"(?:or|ор)(?:iig|ig|yg|ыг|noos|ноос)?(?!\w)"),
}
KEY = {fn: k for k, (_, fns, _) in ITEMS.items() for fn in fns}
GEN = {"desk": "ажлын ширээг", "night": "орны шүүгээг", "wardrobe": "хувцасны шүүгээг", "shelf": "тавиурыг", "armchair": "түшлэгтэй сандлыг",
       "table": "хоолны ширээг", "sofa": "буйданг", "tv": "ТВ-г", "fridge": "хөргөгчийг", "bed": "орыг"}
SIDES = {"left": r"zuun|зуун", "right": r"baruun|баруун", "front": r"urd|урд|omno|umnu|омно|dood|доод|doosh|доош",
         "back": r"hoid|hoit|hoish|хойд|хойт|хойш|deed|дээд|deesh|дээш", "center": r"gold|голд|goliin|golyn|голын|golluu|tov|tuv|тов|dund|дунд"}
SIDE_MN = {"left": "зүүн", "right": "баруун", "front": "урд", "back": "хойд", "center": "голд", "window": "цонх"}
OPP = {"left": "right", "right": "left", "front": "back", "back": "front"}
SIDE_RE = re.compile(r"(?<!\w)(?:" + "|".join(f"(?P<{k}>{v})" for k, v in SIDES.items()) + r")\w*")
DROP = re.compile(r"(?<!\w)(?:has(?!san)|хас(?!сан)|ustga(?!san)|устга(?!сан)|arilga(?!san)|арилга(?!сан)|avch\s*ha|авч\s*ха|boliul|болиул|hereggui|хэрэггуй)\w*")
MOVE = re.compile(r"(?<!\w)(?:zoo|zuu(?!n)|зоо|shilju|shiljo|шилжу|hodol|hudul|ходол|oiruul|ойруул|oirt|ойрт)\w*")
PUT = re.compile(r"(?<!\w)(?:tavi|tav|тави|тавь|bolgo|болго|bair|байр)\w*")
TURN = re.compile(r"(?<!\w)(?:ergu|эргу|ergo)\w*")
ADD = re.compile(r"(?<!\w)(?:nem|нэм)\w*")
ONE = re.compile(r"(?<!\w)(?:neg|нэг|1|gants|ганц)(?:hen|хэн)?\s+(?:l\s+|л\s+)?(?:\w+\s+)?(?:bolgo|болго|uldee|улдээ|bailga|байлга)|(?:shireetei|ширээтэй)\s+(?:bolgo|болго)")
ALL = re.compile(r"(?<!\w)(?:bugd|bugdiig|bvgd|buh|bvh|бугд|бух|hoyul|hoyuul|хоюул|хоёул|хоеул)\w*")
WHY = re.compile(r"(?<!\w)(?:yagaad|ygaad|ygd|yagd|yaagaad|яагаад|ягаад|юунд|yund|yuund|why)(?!\w)")
ASK = re.compile(r"(?<!\w)(?:hed|heden|хэд|хэдэн|bilee|билээ|bile|uu|yu|yuu|ve|be|уу|уу|юу|вэ|бэ)(?!\w)|\?")
OTHER = re.compile(r"(?<!\w)(?:hana|hani|хана|ханы|tsonh|conh|цонх|haalg|хаалг|shat|шат|koridor|коридор)\w*")
BY = re.compile(r"(\d+(?:[.,]\d+)?)\s*-?\s*(mm|мм|cm|sm|см|metr\w*|метр\w*|m|м)(?!\w)")
ROOMS = (("зочн", r"zochn|зочн"), ("гал тогоо", r"gal\s*togo|гал\s*тогоо"), ("унтл", r"untla|унтла"), ("хуухд", r"huuhd|хуухд"), ("ажлын", r"(?:ajliin|ажлын)\s+(?:oro|uru|оро)"),
         ("гэр бул", r"ger\s*bul|гэр\s*бул"))


def _fold(t):
    return str(t).lower().translate(str.maketrans("өүё", "оуе"))


def request(text):
    """{"do": "ask|drop|move|turn|add", "item", "side", "pick", "by", "all", "one", "room", "num", "why"}; тавилгын тухай биш бол None."""
    t = _fold(text).replace("ширее", "ширээ")
    found = next(((k, m) for k, (_, _, rx) in ITEMS.items() for m in [re.search(r"(?<!\w)(?:" + rx + ")", t)] if m), None)
    if not found or re.search(r"файл|хавтас|(?<!\w)(?:file|fail|folder|havtas)", t):
        return None
    item, at = found
    rest = t[:at.start()] + " " * (at.end() - at.start()) + t[at.end():]
    sides = [(m.start(), m.lastgroup) for m in SIDE_RE.finditer(rest)]
    by, why, one = BY.search(rest), bool(WHY.search(t)), bool(ONE.search(t))
    do = "drop" if DROP.search(rest) else "move" if MOVE.search(rest) else "turn" if TURN.search(rest) else "drop" if one and not why else \
        "add" if ADD.search(rest) else "move" if PUT.search(rest) and sides else "ask" if why or ASK.search(rest) else None
    if do is None or do in ("drop", "add") and OTHER.search(rest):       # "haniig ustgaad shireeg ...": хана, цонхны засвар AI-д үлдэнэ
        return None
    if do == "ask" and OTHER.search(rest) and not why:
        return None
    out = {"do": do, "item": item, "why": why, "one": one, "all": bool(ALL.search(rest)), "side": None, "pick": None, "by": None, "room": None, "num": None}
    if do == "move":
        out["side"] = sides[-1][1] if sides else "window" if re.search(r"tsonh|conh|цонх", rest) else None
        out["pick"] = sides[0][1] if len(sides) > 1 and sides[0][0] < at.start() else None
        if by:
            out["by"] = float(by[1].replace(",", ".")) * {"mm": 1, "мм": 1, "cm": 10, "sm": 10, "см": 10}.get(by[2], 1000)
    elif sides:
        out["pick"] = sides[0][1]
    m = re.search(r"(?<![\d.])(\d)\.(\d{2})(?!\d)", t) or re.search(r"(?<![\d.])()(\d{1,2})\s*-?\s*(?:r|р)\s+(?:oroo|uruu|uroo|оро)", t)
    if m:
        out["num"] = (int(m[1] or 1) - 1, int(m[2]) - 1)
    out["room"] = next((k for k, rx in ROOMS if re.search(r"(?<!\w)(?:" + rx + ")", rest)), None)
    return out


def clean(v):
    """plan["furnedit"]-ийг шалгаж цэвэрлэнэ."""
    out = []
    for e in v if isinstance(v, list) else []:
        if isinstance(e, dict) and e.get("do") in ("drop", "move", "turn") and e.get("item") in GEN and isinstance(e.get("room"), str):
            try:
                q = {"li": int(e.get("li", 0)), "room": e["room"][:30], "k": int(e.get("k", 0)), "item": e["item"], "n": int(e.get("n", 0)), "do": e["do"]}
                if e["do"] == "move":
                    if e.get("side") not in SIDE_MN:
                        continue
                    q["side"] = e["side"]
                    if e.get("by"):
                        q["by"] = round(min(20000.0, max(0.0, float(e["by"]))))
                out.append(q)
            except (TypeError, ValueError):
                continue
    return out[-40:]


# ---------- Зурах үед ----------
def _take(R, m):
    B, ids = R.B, {id(o) for o in m["ops"]}
    B.ops[:] = [o for o in B.ops if id(o) not in ids]
    for v, box in ((B.items, m["item"]), (B.boxes, m["box"]), (B.furn, m["box"]), (R.solid, m["box"]), (R.use, m["use"]), (R.made, m)):
        for i, x in enumerate(v):
            if x is box:
                del v[i]
                break
    B.sides.pop(m["box"], None)


def _put(R, m, side, box):
    return R.draw(side, box, m["fn"], m["L"], m["D"], m["clear"])


def _spots(R, m, side):
    """Ханын тавилгын тухайн хананд багтах байрууд, голдуу нь эхэнд."""
    import jarvis_house as H
    name = m["fn"].__name__
    R.high = H.HIGH.get(name, 900)
    got = R.spots(m["L"], m["D"], m["clear"], name in H.EL.TALL or m["fn"] is H.PR._bed, (side,))
    R.high = 900
    return sorted(got, key=lambda t: -(R.middle if name in ("_sofa_set", "_tv", "_bed") else R.corner)(*t))


def _sofa(R, side, sofa):
    """Буйданг хананд нь, ТВ-г эсрэг хананд нь; ширээ, түшлэгтэй сандлыг дагуулж дахин байрлуулна."""
    import jarvis_house as H
    mates = [m for m in R.made if KEY.get(m["fn"].__name__) in ("tv", "table", "armchair")]
    for m in [sofa] + mates:
        _take(R, m)
    tv = next((m for m in mates if KEY[m["fn"].__name__] == "tv"), None)
    for _, s, box in _spots(R, dict(sofa, clear=0), side):
        q = None
        if tv:
            along = H._axis(R.rect, side)[0]
            c = s + sofa["L"] / 2 - tv["L"] / 2
            if c < 0 or c + tv["L"] > along:
                continue
            q = H._box(R.rect, OPP[side], c, tv["L"], tv["D"])
            if not R.ok(q, q, False) or H.PR._overlap(q, box):
                continue
        new = _put(R, sofa, side, box)
        if tv:
            _put(R, tv, OPP[side], q)
        c = H.JI._center(new)
        for m in mates:
            if m is tv:
                continue
            if KEY[m["fn"].__name__] == "table":
                ok = R.free(m["fn"], [(m["L"], m["D"])], c)
            else:
                ok = R.wall(m["fn"], [(m["L"], m["D"])], m["clear"], lambda s_, _, b: -math.dist(H.JI._center(b), c) / 1000)
            if not ok:
                return False
        return True
    return False


def _shift(R, m, side, by):
    dx, dy = {"left": (-by, 0), "right": (by, 0), "front": (0, -by), "back": (0, by)}[side]
    x0, y0, x1, y1 = m["box"]
    box = (x0 + dx, y0 + dy, x1 + dx, y1 + dy)
    u = m["use"] and (m["use"][0] + dx, m["use"][1] + dy, m["use"][2] + dx, m["use"][3] + dy)
    _take(R, m)
    import jarvis_house as H
    R.high = H.HIGH.get(m["fn"].__name__, 900)
    ok = R.ok(box, u or box, m["fn"].__name__ in H.EL.TALL or m["fn"] is H.PR._bed)
    R.high = 900
    return bool(ok and _put(R, m, m["side"], box))


def _free(R, m, want, turned=False):
    """Чөлөөт тавилга (ширээ): хүссэн цэгт хамгийн ойр багтах байр."""
    x0, y0, x1, y1 = R.rect
    w, d = m["box"][2] - m["box"][0], m["box"][3] - m["box"][1]
    if turned:
        w, d = d, w
    got = []
    for i in range(int((x1 - x0 - w - 200) // 100) + 1):
        for j in range(int((y1 - y0 - d - 200) // 100) + 1):
            a, b = x0 + 100 + i * 100, y0 + 100 + j * 100
            box = (a, b, a + w, b + d)
            if R.ok(box, box, False):
                got.append((math.dist((a + w / 2, b + d / 2), want), box))
    if not got:
        return None
    box = min(got)[1]
    return _put(R, m, "center" if w == m["L"] else "left", box)


def _one(R, e, m):
    import jarvis_house as H
    key, side, c = e["item"], e.get("side"), H.JI._center(m["box"])
    if e["do"] == "drop":
        _take(R, m)
        return True
    if e["do"] == "turn":
        if key != "table" or m["L"] == m["D"]:
            return False
        _take(R, m)
        return bool(_free(R, m, c, True))
    if e.get("by") and side in OPP:
        return _shift(R, m, side, e["by"])
    if key == "table":
        x0, y0, x1, y1 = R.rect
        wins = [H.JI._center(z) for z in R.B.winz if H.PR._overlap(z, (x0 - 50, y0 - 50, x1 + 50, y1 + 50))]
        if side == "window" and not wins:
            return False
        want = {"left": (x0, c[1]), "right": (x1, c[1]), "front": (c[0], y0), "back": (c[0], y1), "center": ((x0 + x1) / 2, (y0 + y1) / 2)}.get(side) or \
            min(wins, key=lambda p: math.dist(p, c))
        _take(R, m)
        box = _free(R, m, want)
        return bool(box) and math.dist(H.JI._center(box), want) < math.dist(c, want) - 99
    if side not in OPP:
        return False
    sofa = next((q for q in R.made if q["fn"].__name__ == "_sofa_set"), None)
    if key == "sofa" or key == "tv" and sofa:
        side = side if key == "sofa" else OPP[side]
        return sofa["side"] != side and _sofa(R, side, sofa)
    if m["side"] == side:
        return False
    beside = [q for q in R.made if q["fn"].__name__ == "_nightstand"] if key == "bed" else []
    for q in [m] + beside:
        _take(R, q)
    for _, s, box in _spots(R, m, side):
        _put(R, m, side, box)
        for q, u in zip(beside, (s - q_w(beside) - 50, s + m["L"] + 50)):
            spot = H._box(R.rect, side, u, q["L"], q["D"])
            if R.ok(spot, spot, False):
                _put(R, q, side, spot)
        return True
    return False


def q_w(beside):
    return beside[0]["L"] if beside else 0


def apply(R):
    """Өрөөний тавилга байрласны дараа хэрэглэгчийн засваруудыг дарааллаар нь хийнэ. Багтахгүй бол тэр засварын өмнөх байрандаа үлдэнэ."""
    import jarvis_house as H
    B, room = R.B, R.B.now
    li = next(i for i, lv in enumerate(B.plan["levels"]) if lv is B.plan_lv)
    k = sum(r["name"] == room["name"] for r in B.plan_lv["rooms"][:next(i for i, r in enumerate(B.plan_lv["rooms"]) if r is room)])
    for i, e in enumerate(B.plan.get("furnedit") or []):
        if (e["li"], e["room"], e["k"]) != (li, room["name"], k):
            continue
        same = [m for m in R.made if KEY.get(m["fn"].__name__) == e["item"]]
        save = H._Save(R)
        done = e["n"] < len(same) and _one(R, e, same[e["n"]])
        if done:
            B.edited = getattr(B, "edited", set()) | {i}
        else:
            save.back()
    B.laid = getattr(B, "laid", []) + [dict(li=li, room=room["name"], k=k, item=KEY[m["fn"].__name__], side=m["side"], box=m["box"], rect=R.rect) for m in R.made if m["fn"].__name__ in KEY]


# ---------- Хүсэлт ----------
def laid(plan):
    """Планд одоо байгаа, засаж болох тавилга: [{"li", "room", "k", "item", "n", "box", "rect"}]. n: тэр өрөөний ижил тавилга дотор."""
    import jarvis_house as H
    out = [q for B in H._floors(plan) for q in getattr(B, "laid", [])]
    seen = {}
    for q in out:
        key = (q["li"], q["room"], q["k"], q["item"])
        q["n"] = seen[key] = seen.get(key, -1) + 1
    return out


def _where(plan, q):
    num = next((n for n, r in enumerate([r for r in plan["levels"][q["li"]]["rooms"]]) if r["name"] == q["room"]
                and sum(x["name"] == q["room"] for x in plan["levels"][q["li"]]["rooms"][:n]) == q["k"]), 0) + 1
    return (f"{q['li'] + 1}.{num:02d}" if len(plan["levels"]) > 1 else f"{num}-р өрөө") + f" ({q['room']})"


def _cap(s):
    return s[0].upper() + s[1:]


def _count(plan, rows, item):
    groups = {}
    for q in rows:
        groups.setdefault((q["li"], q["room"], q["k"]), []).append(q)
    return ", ".join(f"{_where(plan, v[0])}: {len(v)} {ITEMS[item][0]}" for v in groups.values()), max(map(len, groups.values()), default=0)


def run(plan, want):
    """(шинэ план эсвэл None, хариу). План өөрчлөгдөөгүй бол None."""
    item, do = want["item"], want["do"]
    every = laid(plan)
    if item == "table" and not any(q["item"] == "table" for q in every) and any(q["item"] == "desk" for q in every) and do != "add":
        item = "desk"
    name = ITEMS[item][0]
    if item in ("coffee", "chair"):
        host = "буйдантай" if item == "coffee" else "хоолны ширээтэй"
        return None, f"{name.capitalize()} {host} нэг иж бүрдэл тул тусад нь засдаггүй. План өөрчлөгдөөгүй."
    rows = [q for q in every if q["item"] == item]
    if want["num"]:
        rows = [q for q in rows if _where(plan, q).startswith((f"{want['num'][0] + 1}.{want['num'][1] + 1:02d} ",) if len(plan["levels"]) > 1 else (f"{want['num'][1] + 1}-р ",))]
    elif want["room"]:
        rows = [q for q in rows if want["room"] in _fold(q["room"])]
    edits = list(plan.get("furnedit") or [])
    if do == "add":
        i = next((i for i in range(len(edits) - 1, -1, -1) if edits[i]["do"] == "drop" and edits[i]["item"] == item), None)
        if i is None:
            return None, f"Тавилга нэмж чаддаггүй, өрөөний хэмжээгээр өөрөө тавьдаг. Одоо {_count(plan, rows, item)[0] or name + ' алга'}. Хасах, зөөх, эргүүлэх боломжтой."
        return dict(plan, furnedit=edits[:i] + edits[i + 1:]), f"Хассан {GEN[item]} буцааж тавилаа."
    if not rows:
        return None, f"Энэ планд {'тэр өрөөнд ' if want['num'] or want['room'] else ''}{name} алга. План өөрчлөгдөөгүй."
    text, most = _count(plan, rows, item)
    if do == "ask":
        note = " Буйдангийн урд талын намхан ширээг энд тоолоогүй." if item == "table" and any(q["item"] == "sofa" for q in every) else ""
        return None, f"Одоо {text}." + note + (" Тавилгыг JARVIS өрөөний хэмжээ, нэрээр өөрөө тавьдаг." if want["why"] or most > 1 else "") + \
            (f" Илүүг нь хасах бол \"нэг {GEN[item]} хас\" гэж бичээрэй." if most > 1 else f" Хасах бол \"{GEN[item]} хас\", зөөх бол \"{GEN[item]} баруун тийш зөө\" гэж бичээрэй.")
    places = {(q["li"], q["room"], q["k"]) for q in rows}
    if len(places) > 1 and not want["all"]:
        if want["one"]:
            return None, f"Аль өрөөнийхийг үлдээх вэ? Одоо {text}. Жишээ: \"2-р өрөөний {GEN[item]} хас\"."
        return None, f"Аль өрөөнийхийг вэ? Одоо {text}. Өрөөний дугаартай нь бичээрэй, жишээ: \"2-р өрөөний {GEN[item]} " + ("хас" if do == "drop" else "баруун тийш зөө") + "\"."
    if want["pick"]:
        mid = lambda q: ((q["box"][0] + q["box"][2]) / 2, (q["box"][1] + q["box"][3]) / 2)
        cx, cy = ((rows[0]["rect"][i] + rows[0]["rect"][i + 2]) / 2 for i in (0, 1))
        rank = {"left": lambda q: mid(q)[0], "right": lambda q: -mid(q)[0], "front": lambda q: mid(q)[1], "back": lambda q: -mid(q)[1],
                "center": lambda q: math.dist(mid(q), (cx, cy))}[want["pick"]]
        rows.sort(key=rank)
    elif not want["all"]:
        rows = rows[::-1]                        # хамгийн сүүлд тавьсан нь
    if do == "move" and not want["side"]:
        return None, f"{_cap(GEN[item])} аль тийш зөөх вэ? Жишээ: \"{GEN[item]} баруун тийш зөө\", \"{GEN[item]} зүүн тийш 1 метр зөө\"."
    if do == "move" and want["side"] in OPP and not want["by"] and item != "table" and rows[0]["side"] == want["side"]:
        return None, f"{ITEMS[item][0][0].upper() + ITEMS[item][0][1:]} аль хэдийн {SIDE_MN[want['side']]} талд байна. План өөрчлөгдөөгүй."
    if do == "turn" and item != "table":
        return None, f"Зөвхөн хоолны ширээг эргүүлдэг. {_cap(GEN[item])} өөр хананд зөөх бол \"{GEN[item]} зүүн хана руу зөө\" гэж бичээрэй."
    if want["one"] and do == "drop":
        if len(rows) < 2:
            return None, f"Аль хэдийн ганц {name} байна. План өөрчлөгдөөгүй."
        rows = rows[:-1]
    elif not (do == "drop" and want["all"]):
        rows = rows[:1]
    base = {k: want[k] for k in ("side", "by") if want[k]} if do == "move" else {}
    for q in sorted(rows, key=lambda q: -q["n"]):          # ардаас нь: үлдсэн дугаар хөдлөхгүй
        edits.append({"li": q["li"], "room": q["room"], "k": q["k"], "item": item, "n": q["n"], "do": do, **base})
    edits = clean(edits)
    new = dict(plan, furnedit=edits)
    import jarvis_house as H
    done = set().union(*(getattr(B, "edited", set()) for B in H._floors(new)))
    if len(edits) - 1 not in done:
        return None, f"{_cap(GEN[item])} ингэж " + ("эргүүлэх" if do == "turn" else "зөөх") + " зай алга: хана, хаалга эсвэл бусад тавилга саад болж байна. План өөрчлөгдөөгүй."
    left = _count(plan, [q for q in laid(new) if q["item"] == item], item)[0]
    if do == "drop":
        return new, f"{len(rows)} {GEN[item]} хаслаа. " + (f"Одоо {left}." if left else f"Планд {name} үлдээгүй.") + " Буцаах бол \"butsaa\" гэж бичээрэй."
    return new, f"{_cap(GEN[item])} " + ("эргүүллээ." if do == "turn" else f"{want['by'] / 1000:g} м {SIDE_MN[want['side']]} тийш зөөлөө." if want["by"] and want["side"] in OPP else
                                                "голд нь зөөлөө." if want["side"] == "center" else f"{SIDE_MN[want['side']]} {'руу' if want['side'] == 'window' else 'тал руу'} зөөлөө.") + \
        (" ТВ, ширээг нь дагуулж байрлууллаа." if item in ("sofa", "tv") and not want["by"] else "") + " Буцаах бол \"butsaa\" гэж бичээрэй."
