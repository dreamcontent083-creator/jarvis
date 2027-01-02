"""JARVIS: олон айлын байрны (кондо, орон сууц) НЭГ айлын төлөвлөгч, AI-гүй.

Байшингаас ялгаа нь: гадна тал нь зөвхөн цонхтой хана, бусад нь хөрш айл, нийтийн коридорын битүү хана (plan["blind"]); дээвэр, суурь, шат байхгүй.
Схем: цонхны эгнээ (зочны, унтлагын өрөө) | коридор | цонхгүй эгнээ (үүд, угаалга, ариун цэвэр, хадгалах зай). Орох хаалга нийтийн коридорын талд.
Олон хувилбар үүсгэж, бодит цэвэр хэмжээгээр нь шалгаж, оноогоор эрэмбэлнэ. "N өрөө": зочны өрөөг оруулсан тоо (3 өрөө = зочны + 2 унтлагын).
"""
import functools
import itertools
import math
import re

import jarvis_plan as P
import jarvis_planner as PL

HALL, LIVE, KIT, OPEN = "Үүдний хэсэг", "Зочны өрөө", "Гал тогоо", "Зочны өрөө, гал тогоо"
MASTER, BED, OWN = "Мастер унтлагын өрөө", "Унтлагын өрөө", "Хувийн угаалгын өрөө"
BATH, WC, STORE, DRESS, COR = "Угаалгын өрөө", "Ариун цэврийн өрөө", "Хадгалах өрөө", "Хувцасны өрөө", "Коридор"
FRONTS = (LIVE, KIT, OPEN, MASTER, BED)          # студид унтлагын хэсэг нь OPEN дотор (jarvis_house._open_living)
# нэр: (хамгийн бага өргөн м, зорилтот м², сул зай авах жин) гадна тэнхлэгийн хэмжээгээр
ITEM = {HALL: (2.0, 6, 0.3), OPEN: (3.8, 28, 3), LIVE: (3.6, 21, 2.5), KIT: (2.6, 11, 1), MASTER: (3.1, 16, 1.6), BED: (2.8, 13, 1.2),
        BATH: (2.5, 6, 0.15), OWN: (2.4, 5.5, 0.15), WC: (1.6, 3.2, 0), STORE: (1.6, 4, 0.25), DRESS: (1.8, 5, 0.25)}
# цэвэр м²: (хамгийн бага, тохиромжтой доод, дээд). Зочны, унтлага, гал тогооны доод нь БНбД 31-01-22, 5.7 (jarvis_planner.SOURCES), бусад нь дадлагын тоо
GOAL = {HALL: (2.8, 3.8, 9), OPEN: (17, 22, 40), LIVE: (16, 18, 32), KIT: (8, 9, 16), MASTER: (10, 12, 20), BED: (8, 10, 17),
        BATH: (3.4, 4, 8), OWN: (3.2, 3.8, 7.5), WC: (1.6, 2, 4), STORE: (1.4, 2, 6), DRESS: (2, 3, 7), COR: (0, 0, 1e9)}
NET = {0: 34, 1: 48, 2: 70, 3: 95, 4: 125}         # хэмжээ хэлээгүй үеийн цэвэр талбай, унтлагын өрөөний тоогоор
VIEW_MN = {"one": "нэг талдаа цонхтой", "corner": "булангийн, хоёр талдаа цонхтой", "through": "урд, ар хоёр талдаа цонхтой"}
BLIND = {"one": ["back", "left", "right"], "corner": ["back", "left"], "through": ["left", "right"]}
CORR = 1.3


# ---------- Хүсэлт ----------
_CONDO = r"(?<![\w])(?:кондо|кондоминиум|kondo|condo|орон\s*сууц|oron\s*suu[ct]|апартмент|apartment|appartment)\w*"
_NUM = {"нэг": 1, "neg": 1, "хоёр": 2, "hoyr": 2, "hoyor": 2, "гурван": 3, "gurvan": 3, "дөрвөн": 4, "dorvon": 4, "durvun": 4, "таван": 5, "tavan": 5}
_N = r"(?<![\w.,])(\d+|" + "|".join(_NUM) + r")\s*(?:-?\s*(?:н|n)\s+)?"
_ROOM = r"(?:өрөө|ороо|uruu|oroo|urou|room)\w*"
_FLAT = _N + _ROOM + r"\s+(?:байр|bair|айл|ail)(?!ш|sh)\w*"          # "3 өрөө байр"
_SIZE = r"(\d+(?:[.,]\d+)?)\s*(?:м|m|metr|метр)?\s*[*xх×]\s*(\d+(?:[.,]\d+)?)"
_AREA = r"(\d+(?:[.,]\d+)?)\s*(?:м2|m2|м²|m²|мкв|mkv|м\.?\s?кв\w*|m\.?\s?kv\w*|кв\w*|kv\w*|метр\s*кв\w*|metr\s*kv\w*)"
_DRAW = r"(?<!\w)(?:зур(?!аг|г)\w*|zur(?!ag|g)\w*|гарга\w*|garga\w*|хий\w*|hii\w*|төлөвлө\w*|t[ou]l[ou]vl[ou]\w*|draw|үүсгэ\w*|uusge\w*)"
_CORNER = r"(?<!\w)(?:булан|bulan|corner)\w*"
_THROUGH = r"(?:(?:2|хоёр|hoyo?r)\s*тал\w*|(?:2|хоёр|hoyo?r)\s*tal\w*|нэвт|nevt)\w*\s*(?:цонх|tsonh|conh|нар|nar)\w*|урд,?\s*ар\w*\s*цонх\w*"
_BALCONY = r"(?<!\w)(?:тагт|tagt|балкон|balkon|лоджи|lodj|loji)\w*"
_SPLIT = r"(?:тусдаа|тусгаар|tusdaa|tusgaar)\s*(?:гал\s*тогоо|gal\s*togoo?)\w*|(?:гал\s*тогоо|gal\s*togoo?)\w*\s*(?:нь\s+|ni\s+)?(?:тусдаа|тусгаар|tusdaa|tusgaar)\w*"
_NO = r"\s*(?:-)?(?:гүй|gui|gvi)"


def _val(s):
    return float(str(s).replace(",", "."))


def request(text):
    """Нэг айлын байрны хүсэлт бол задалсан нь, үгүй бол None.
    {"beds", "w", "d", "area", "view", "balcony", "split", "draw", "building"}; хэлээгүй нь None."""
    t = str(text).lower()
    if not re.search(_CONDO, t) and not re.search(_FLAT, t):
        return None
    out = {"beds": PL.bedrooms(t), "w": None, "d": None, "area": None, "draw": bool(re.search(_DRAW, t))}
    m = re.search(_SIZE, t)
    if m:
        out["w"], out["d"] = _val(m.group(1)), _val(m.group(2))
    rest = re.sub(_SIZE, " ", t)
    m = re.search(_AREA, rest)
    if m:
        out["area"] = _val(m.group(1))
    if out["beds"] is None:
        m = re.search(_N + _ROOM, rest)
        if m:
            out["beds"] = (int(m.group(1)) if m.group(1).isdigit() else _NUM[m.group(1)]) - 1
        elif re.search(r"(?<!\w)(?:студи|studi)\w*", t):
            out["beds"] = 0
    out["view"] = "corner" if re.search(_CORNER, t) else "through" if re.search(_THROUGH, t) else "one"
    m = re.search(_BALCONY, t)
    out["balcony"] = bool(m) and not re.search(_NO + r"$", m.group(0)) and not re.match(_NO, t[m.end():])
    out["split"] = bool(re.search(_SPLIT, t))
    out["building"] = bool(re.search(r"(?<!\w)(?:[2-9]|\d\d+|хоёр|гурван|дөрвөн|таван)\s*(?:-?н\s*)?(?:давхар|davhar)(?!т|t)|(?:\d+|олон|olon)\s*(?:айл|ail)(?:ын|iin|тай|tai)", t)) \
        and not re.search(r"(?<!\d)1\s*(?:айл|ail)", t)
    return out


def strip_known(text):
    """Төлөвлөгч өөрөө биелүүлдэг үгсийг хасна: үлдсэнд нь нэмэлт шаардлага байгаа эсэхийг шалгана."""
    t = str(text).lower()
    for p in (_CONDO, _SIZE, _AREA, _THROUGH, _CORNER, _SPLIT, _BALCONY + r"(?:" + _NO + ")?", r"(?<!\w)(?:студи|studi)\w*"):
        t = re.sub(p, " ", t)
    return t


# ---------- Хувилбар гаргах ----------
@functools.lru_cache(maxsize=50000)
def _widths(names, d, total):
    return PL._fill([(n,) + ITEM[n] for n in names], d, total)


def _band(names, x0, x1, y0, d):
    got = _widths(tuple(names), d, round(x1 - x0, 2))
    if got is None:
        return None
    out, x = [], x0
    for n, w in zip(names, got):
        out.append(dict(name=n, x=round(x, 2), y=round(y0, 2), w=round(w, 2), d=round(d, 2)))
        x += w
    return out


def _programs(beds, split, view):
    """[(цонхны эгнээ, цонхгүй эгнээ)] өрөөний бүрдэл: дэлгэрэнгүйгээс нь хураангуй руу."""
    if beds == 0:
        return [((OPEN,), (HALL, BATH) + x) for x in ((), (STORE,), (DRESS,))]
    day = (LIVE, KIT) if split else (OPEN,)
    rooms = (MASTER,) + (BED,) * (beds - 1)
    if beds == 1:
        backs = [(HALL, BATH) + x for x in ((STORE,), (DRESS,), (), (STORE, WC))]
    elif beds == 2:
        backs = [(HALL, BATH) + x for x in ((WC, STORE), (WC,), (STORE,), (OWN, STORE), (OWN,), (WC, STORE, DRESS), ())]
    else:
        backs = [(HALL, BATH) + x for x in ((OWN, STORE), (OWN, WC, STORE), (OWN, DRESS, STORE), (OWN, WC, STORE, DRESS), (WC, STORE), (WC, STORE, DRESS), (WC,), (OWN,))]
    out = [(day + rooms, b) for b in backs]
    if view != "one" and beds >= 2:           # нэг өрөө ар эсвэл хажуугийн цонхтой талд
        out += [(day + rooms[:-1], b + (BED,)) for b in backs]
        if view == "through":
            out += [(day + rooms[:-2], b + (BED, BED)) for b in backs if beds >= 3]
            if split:
                out += [((LIVE,) + rooms, b + (KIT,)) for b in backs]
                out += [((LIVE,) + rooms[:-1], b + (KIT, BED)) for b in backs]
    return out


def _span(a, b):
    return min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])


def _windows(rooms, W, D, view):
    """Амьдрах өрөө бүрт шалны 1/7 орчим цонх, зөвхөн гадагш харсан хананд."""
    ops = []
    for r in rooms:
        if r["name"] not in FRONTS:
            continue
        sides = [q for q in P._outer_sides(r, W, D) if q[0] not in BLIND[view]]
        w, d = PL._net(r, W, D)
        need = max(w * d / 7, r["w"] * r["d"] / 7.8) / PL.WIN_H
        for s, a, b in sorted(sides, key=lambda q: ("front", "right", "back").index(q[0])):
            L = W if s in ("front", "back") else D
            lo, hi = max(a + 0.25, 0.7), min(b - 0.25, L - 0.7)
            width = min(max(1.2, math.ceil(need * 10) / 10), 3.4, math.floor((hi - lo) * 10 + 1e-6) / 10)
            if need > 0.2 and width >= 0.9:
                ops.append(dict(type="window", side=s, pos=round((lo + hi - width) / 2, 2), width=round(width, 1)))
                need -= width
    return ops


def _door(hall, W, D, view):
    """Нийтийн коридороос орох хаалга: ар талд, эсвэл (урд, ар цонхтой бол) хажуу талд."""
    if view != "through":
        return dict(type="door", side="back", pos=round(hall["x"] + hall["w"] / 2 - 0.5, 2), width=1.0) if hall["w"] >= 1.9 else None
    side = "left" if hall["x"] < 0.01 else "right" if hall["x"] + hall["w"] > W - 0.01 else None
    if not side or hall["d"] < 2.0:
        return None
    return dict(type="door", side=side, pos=round(min(hall["y"] + hall["d"] / 2 - 0.5, D - 1.6), 2), width=1.0)


def _fronts(names):
    """Цонхны эгнээний дарааллууд: зочны өрөө захад, гал тогоо хажууд нь. Зөвхөн зүүн захад нь: толь тусгалыг дараа нь."""
    day = [n for n in names if n in (LIVE, KIT, OPEN)]
    beds = sorted(set(itertools.permutations([n for n in names if n not in day])))
    return [tuple(day) + b for b in beds]


def _rough(rooms, W, D):
    """Хурдан ойролцоо оноо; хэт жижиг өрөөтэй бол None."""
    v = 0.0
    for r in rooms:
        lo, a, b = GOAL[r["name"]]
        w, d = PL._net(r, W, D)
        q = w * d
        if q < lo or r["name"] == HALL and min(w, d) < 1.4:
            return None
        big = 3 if r["name"] in FRONTS else 1
        v += big * (0.6 + 0.4 * (q - lo) / max(0.1, a - lo) if q < a else 1.0 if q <= b else 1 - 1.6 * (q - b) / b)
        if r["name"] in FRONTS:
            v -= 2.0 * max(0.0, max(w, d) / min(w, d) - 1.75)
        elif r["name"] in (HALL, COR):
            v -= 14 * r["w"] * r["d"] / (W * D)
        elif max(w, d) / min(w, d) > 2.2:
            v -= 0.6
    return v


def _layouts(W, D, beds, view, split, step=0.2):
    """Боломжит байрлалууд: [(ойролцоо оноо, өрөөнүүд)]."""
    out = []
    deep = [round(3.4 + step * k, 1) for k in range(int(3.6 / step + 1.01))]
    for front, back in _programs(beds, split, view):
        tail = [n for n in back if n in FRONTS]
        orders = []
        for o in sorted(set(itertools.permutations(back))):
            if OWN in o and OWN not in (o[0], o[-1]) or DRESS in o and OWN in o and abs(o.index(DRESS) - o.index(OWN)) > 1:
                continue
            if view == "corner" and tail and o[-1] not in tail or view == "through" and HALL not in (o[0], o[-1]):
                continue
            orders.append(o)
        for s, c in itertools.product(deep, (0.0, CORR) if beds <= 1 else (CORR,)):
            n = round(D - s - c, 2)
            if not (2.2 if beds == 0 else 2.4) <= n <= (4.6 if tail else 3.8):
                continue
            for fo in _fronts(front):
                for flip in ((False, True) if view != "one" else (False,)):
                    names = fo[::-1] if flip else fo
                    S0 = _band(names, 0.0, W, 0.0, s)
                    if S0 is None:
                        continue
                    for left, right in itertools.product(("", "S", "F"), repeat=2):
                        S = [dict(r) for r in S0]
                        x0, x1, a, b, ok = 0.0, W, 0.0, W, True
                        for end, r, at in ((left, S[0], 0), (right, S[-1], 1)):
                            if not end:
                                continue
                            if len(S) == 1 or c == 0 and end == "S" or end == "F" and r["name"] not in (OPEN, LIVE):
                                ok = False
                                break
                            r["d"] = round(D if end == "F" else s + c, 2)
                            edge = r["x"] + r["w"] if not at else r["x"]
                            if at:
                                b, x1 = edge, edge if end == "F" else x1
                            else:
                                a, x0 = edge, edge if end == "F" else x0
                        if not ok or c and b - a < 1.4:
                            continue
                        cor = [dict(name=COR, x=round(a, 2), y=s, w=round(b - a, 2), d=c)] if c else []
                        if any(PL.ratio(q, W, D) > 2.3 for q in S):
                            continue
                        for o in orders:
                            N = _band(o, x0, x1, s + c, n)
                            if N is None or not _joined(S, N, cor):
                                continue
                            rooms = S + N + cor
                            v = _rough(rooms, W, D)
                            if v is not None:
                                out.append((v / len(front) + 0.12 * len(back), len(out), rooms))
    out.sort(key=lambda q: -q[0])
    return [r for _, _, r in out]


def _joined(S, N, cor):
    """Өрөө бүр коридор, үүдтэй ≥1.25 м хиллэнэ; хувийн угаалга зөвхөн мастер өрөөнөөс. Хурдан урьдчилсан шалгуур."""
    hall = next(r for r in N if r["name"] == HALL)
    way = cor[0] if cor else hall
    if cor and _span(hall, way) < 1.25:
        return False
    master = next((r for r in S if r["name"] == MASTER), None)
    for r in S:
        if _span(r, way) < 1.25 and not (r["d"] > S[len(S) // 2]["d"] or r["d"] > way["y"]):
            return False
    for r in N:
        if r is hall:
            continue
        if r["name"] == OWN:
            if master is None or abs(master["y"] + master["d"] - r["y"]) > 0.01 or _span(r, master) < 1.25 or cor and _span(r, way) > 1.15:
                return False
        elif cor and _span(r, way) < 1.25 and not (r["name"] == DRESS and master and abs(master["y"] + master["d"] - r["y"]) < 0.01 and _span(r, master) >= 1.25):
            return False
    return True


def _access_ok(plan):
    """Орох хаалганаас өрөө бүрд зөв замаар: нийтийн угаалга, ариун цэвэр үүд, коридороос; хувийн угаалга мастераас."""
    if P.access_problems(plan, True):
        return False
    lv = plan["levels"][0]
    rooms = lv["rooms"]
    near = {}
    for i, j, _ in P.door_links(lv, plan["w"], plan["d"]) + P.open_links(lv):
        near.setdefault(i, []).append(rooms[j]["name"])
        near.setdefault(j, []).append(rooms[i]["name"])
    for i, r in enumerate(rooms):
        to = near.get(i, [])
        if r["name"] == OWN and to != [MASTER] or r["name"] in (BATH, WC, STORE) and not any(P.is_circulation(n) for n in to):
            return False
    return True


def score(plan):
    """jarvis_planner.score-той ижил хэлбэр. Зүг нь мэдэгдэхгүй тул нарны шалгуургүй."""
    W, D, lv = plan["w"], plan["d"], plan["levels"][0]
    q = PL.score(plan)
    parts = {k: q["parts"][k] for k in ("access", "flow", "light", "wet", "link", "ratio")}
    facts = {k: q["facts"][k] for k in parts}
    v, low = [], []
    for r in lv["rooms"]:
        goal = GOAL.get(r["name"]) or PL._area_goal(r["name"])
        if not goal[1]:
            continue
        lo, a, b = goal
        w, d = PL._net(r, W, D)
        m2 = w * d
        v.append(0.0 if m2 < lo else 0.6 + 0.4 * (m2 - lo) / max(0.1, a - lo) if m2 < a else 1.0 if m2 <= b else PL._clip(1 - 1.6 * (m2 - b) / b))
        if m2 < lo:
            low.append(f"{r['name']} {m2:.1f} м²")
    parts["area"] = PL._clip(PL._mean(v) - 0.25 * len(low))
    facts["area"] = "жижиг: " + ", ".join(low[:3]) if low else "бүгд жишгээс дээш"
    weights = {k: w for k, _, w in PL.CRITERIA if k in parts}
    return {"total": round(100 * sum(parts[k] * w for k, w in weights.items()) / sum(weights.values()), 1), "parts": parts, "facts": facts}


def net_area(plan):
    return sum(w * d for w, d in (PL._net(r, plan["w"], plan["d"]) for lv in plan["levels"] for r in lv["rooms"]))


def _make(rooms, W, D, view, storey):
    hall = next(r for r in rooms if r["name"] == HALL)
    door = _door(hall, W, D, view)
    if not door:
        return None
    return P.normalize(dict(w=W, d=D, floors=1, storey=storey, wall=PL.T, roof="flat", purpose="apartment", structure="masonry", blind=BLIND[view], isle=True,
                            levels=[dict(rooms=[dict(r) for r in rooms], openings=[door] + _windows(rooms, W, D, view))]))


def _sizes(area, beds, view):
    """Цэвэр талбайд таарах (урт, гүн) хэмжээнүүд."""
    out = []
    for k in range(13, 25):
        D = k / 2
        W = round((area / 0.94 / (D - 2 * PL.T) + 2 * PL.T) * 10) / 10
        if 4.4 <= W <= 20 and (0.5 if beds < 2 else 0.8) <= W / D <= 2.0:
            out.append((W, D))
    return out


def beds_for(net):
    return 0 if net < 40 else 1 if net < 58 else 2 if net < 85 else 3 if net < 115 else 4


def design(w=None, d=None, area=None, beds=None, view="one", split=False, balcony=False, storey=3.0, top=3):
    """[(план, үнэлгээ)] сайнаас нь. Хэмжээ (w: цонхны талын урт, d: гүн) эсвэл цэвэр талбай эсвэл өрөөний тоогоор."""
    if beds is None:
        beds = beds_for(area or (w * d * 0.83 if w else NET[2]))
    if not 0 <= beds <= 4:
        return []
    sizes = [(w, d)] if w else _sizes(area or NET[beds] + (10 if split else 0), beds, view)
    pool = []
    for W, D in sizes:
        if not (4 <= W <= 24 and 5.5 <= D <= 14):
            continue
        seen = {}
        for rooms in _layouts(W, D, beds, view, split, 0.2 if w else 0.4)[:400]:
            key = tuple((r["name"]) for r in sorted(rooms, key=lambda r: (r["y"], r["x"])))
            if seen.get(key, 0) >= 2 or sum(seen.values()) >= (60 if len(sizes) == 1 else 14):
                continue
            plan = _make(rooms, W, D, view, storey)
            if not plan or not _access_ok(plan):
                continue
            seen[key] = seen.get(key, 0) + 1
            q = score(plan)
            if "жижиг" in q["facts"]["area"] or q["parts"]["light"] < 0.99:
                continue
            miss = abs(net_area(plan) - area) / area if area else 0.0
            names = [r["name"] for r in rooms]
            day = next(r for r in rooms if r["name"] in (OPEN, LIVE))
            worth = q["total"] - 150 * max(0.0, miss - 0.02) - 12 * max(0.0, PL.ratio(day, W, D) - 1.7) + 3 * (STORE in names or DRESS in names)
            worth += (3 * (OWN in names or WC in names) + 2 * (OWN in names and beds > 2)) if beds > 1 else 0      # хоёр дахь ариун цэвэр, мастерын угаалга
            pool.append((worth, len(pool), plan, q))
    pool.sort(key=lambda t: (-t[0], t[1]))
    ok, keys = [], set()
    for worth, _, plan, q in pool:              # өөр өөр байрлалтай тэргүүлэгчдийг үнэхээр зурж шалгана
        rs = plan["levels"][0]["rooms"]
        key = (tuple(r["name"] for r in sorted(rs, key=lambda r: (r["y"] > 0.01, r["x"]))), plan["d"] if not w else 0)
        if key in keys:
            continue
        keys.add(key)
        if balcony:
            plan = add_balcony(plan)
        minus = _drawn(plan)
        if minus is not None:
            ok.append((minus - worth, len(ok), plan, q, worth))
        if sum(m[0] < 15 - m[4] for m in ok) >= top + 3 or len(ok) >= 24:
            break
    return [(p, q) for _, _, p, q, _ in sorted(ok, key=lambda t: t[:2])[:top]]


def _drawn(plan):
    """Зурж үзээд анхааруулга бүрт 1.5, багтаагүй үндсэн тавилгад 15 оноо хасна; алдаатай бол None."""
    import jarvis_acadpro as A
    import jarvis_house as H
    states = [c[0] for c in A.build(plan)["checks"]]
    if "fail" in states:
        return None
    return 1.5 * states.count("warn") + 15 * sum(s != "pass" for s, *_ in H.checks(plan, H._floors(plan)))


def add_balcony(plan):
    """Зочны өрөөний урд тагт: шилэн хаалгатай. Багтахгүй бол план хэвээр."""
    import copy
    import jarvis_housepic as HP
    p = copy.deepcopy(plan)
    lv = p["levels"][0]
    r = next(r for r in lv["rooms"] if r["name"] in (OPEN, LIVE))
    a, b = r["x"], r["x"] + r["w"]
    was = [o for o in lv["openings"] if o["type"] == "window" and o["side"] == "front" and a <= o["pos"] <= b]
    at = HP._exit(lv, "front", a, b, p["w"])
    if at is None or any(o["width"] < 1.0 for o in was):
        return plan
    lv["openings"].append({"type": "door", "side": "front", "pos": at, "width": 1.0})
    lo, hi = max(0.2, a + 0.1), min(p["w"] - 0.2, b - 0.1)
    p["decks"] = [{"kind": "balcony", "li": 0, "side": "front", "pos": round(lo, 2), "width": round(hi - lo, 2), "depth": 1.4}]
    return P.normalize(p)


# ---------- Тайлбар ----------
def is_unit(plan):
    return bool(plan) and plan.get("purpose") == "apartment" and (len(plan["levels"]) == 1 or plan.get("form") in ("duplex", "pent"))


def view_of(plan):
    blind = sorted(plan.get("blind") or [])
    return next((k for k, v in BLIND.items() if sorted(v) == blind), None)


def rooms_of(plan):
    """Монголоор хэлдэг "өрөөний тоо": унтлагын өрөөнүүд + зочны өрөө."""
    return 1 + sum(P._kind(r["name"]) == "bed" for lv in plan["levels"] for r in lv["rooms"])


def title(plan):
    n = rooms_of(plan)
    if plan.get("form"):
        import jarvis_form
        return f"{jarvis_form.MN[plan['form']]}, {n} өрөө"
    return "Кондо, студи байр" if n == 1 else f"Кондо, {n} өрөө байр"


def describe(plan):
    v = view_of(plan)
    return f"{title(plan)}, гадна тэнхлэгээр {plan['w']:g}×{plan['d']:g} м, цэвэр {net_area(plan):.0f} м²" + (f", {VIEW_MN[v]}" if v else "")


LIMITS = ("Одоогоор нэг айлын, нэг түвшний, студиэс 5 өрөө хүртэлх байр зурна: цонхтой талын урт 4-24 м, гүн 5.5-14 м. "
          "Жишээ: \"3 oroo condo zur, 75 m2\", \"10x8 condo zur, tagttai\", \"bulangiin 4 oroo condo zur\".")


# ---------- SketchUp: зурагтай ижил байрлалтай тавилга ----------
_SOFT, _WOOD, _WHITE, _DARK = "JARVIS бүтээлэг", "JARVIS мод тавилга", "JARVIS цагаан тавилга", "JARVIS бараан тавилга"
_RGB = {_SOFT: (150, 152, 145), _WOOD: (176, 134, 92), _WHITE: (240, 239, 235), _DARK: (45, 45, 48)}
# нэр: [(u0, v0, u1, v1, z0, z1, материал)]; u: ханын дагуу, v: ханаас; 0-1 нь хувь, 1-ээс их нь мм
_SHAPE = {
    "_bed": [(0, 0, 1, 1, 0, 300, _WOOD), (30, 60, -30, -20, 300, 520, _WHITE), (30, 600, -30, -20, 520, 550, _SOFT), (0, 0, 1, 60, 0, 1000, _WOOD)],
    "_sofa_set": [(0, 0, 1, 900, 80, 420, _SOFT), (0, 0, 1, 220, 420, 820, _SOFT), (0, 0, 180, 900, 420, 620, _SOFT), (-180, 0, 1, 900, 420, 620, _SOFT),
                  (0.2, 1300, 0.8, 1, 340, 390, _WOOD), (0.45, 1450, 0.55, -150, 0, 340, _DARK)],
    "_armchair": [(0, 0, 1, 1, 80, 420, _SOFT), (0, 0, 1, 200, 420, 800, _SOFT)],
    "_tv": [(0, 0, 1, 1, 0, 450, _WOOD), (0.1, 40, 0.9, 90, 600, 1250, _DARK)],
    "_kitchen": [(0, 0, 1, 1, 0, 860, _WHITE), (0, 0, 1, 1, 860, 900, _DARK)],
    "_dining": [(450, 550, -450, -550, 710, 750, _WOOD), (0.45, 600, 0.55, -600, 0, 710, _DARK)],
    "_round_table": [(0.27, 0.27, 0.73, 0.73, 710, 750, _WOOD), (0.45, 0.45, 0.55, 0.55, 0, 710, _DARK)],
    "_island": [(0, 0, 1, 900, 0, 900, _WHITE)],
    "_toilet": [(0, 0, 1, 180, 0, 800, _WHITE), (0.1, 180, 0.9, 1, 0, 400, _WHITE)],
    "_bath": [(0, 0, 1, 1, 0, 560, _WHITE)], "_shower": [(0, 0, 1, 1, 0, 80, _WHITE), (0, -20, 1, 1, 80, 1950, "glass")],
    "_basin": [(0, 0, 1, 1, 0, 850, _WHITE)], "_washer": [(0, 0, 1, 1, 0, 850, _WHITE)], "_fridge": [(0, 0, 1, 1, 0, 1850, _WHITE)],
    "_wardrobe": [(0, 0, 1, 1, 0, 2100, _WOOD)], "_shelf": [(0, 0, 1, 1, 0, 1800, _WOOD)], "_nightstand": [(0, 0, 1, 1, 0, 480, _WOOD)],
    "_bench": [(0, 0, 1, 1, 0, 450, _WOOD)], "_pantry": [(0, 0, 1, 1, 0, 900, _WOOD), (0, 0, 1, 250, 900, 1350, _DARK), (0, 0, 1, 1, 1350, 2500, _WOOD)],
}


def su_furniture(plan, base):
    """Тавилга бүрийг энгийн хайрцгуудаас бүтсэн, нэртэй group болгож зурах Ruby мөрүүд."""
    import jarvis_house as H
    import jarvis_cafe as JC
    import jarvis_interior as JI
    import jarvis_shop as SH
    B = H._floors(plan)[0]
    shapes = {**_SHAPE, **SH.su_shapes(_SOFT, _WOOD, _WHITE, _DARK)}
    import jarvis_wardrobe as WR
    if WR.height(plan):                        # таазанд тулсан шүүгээ: цайвар хаалга, модон шургуулганы зурвас
        q = WR.kit(1800, WR.height(plan))
        shapes["_wardrobe"] = [(0, 0, 1, -60, 0, q["kick"], _DARK), (0, 0, 1, 1, q["kick"], q["base"], _WHITE), (0, 0, 1, 1, q["base"], q["band"], _WOOD), (0, 0, 1, 1, q["band"], q["H"], _WHITE)]
    import jarvis_render3d as R3
    rgb, pal = dict(_RGB), R3.PALETTE.get(plan.get("style"))
    if pal:                                    # рендертэй ижил мод, даавуу, металл
        rgb.update({k: tuple(int(pal[c][i:i + 2], 16) for i in (0, 2, 4)) for k, c in ((_SOFT, "fabric"), (_WOOD, "wood"), (_DARK, "metal"))})
    out = [f"fm = {{{', '.join(f'{k!r} => JarvisSU.mat(model, {k!r}, {list(v)})' for k, v in rgb.items())}, 'glass' => glass}}"]

    def at(v, L):
        return v * L if 0 <= v <= 1 else v if v > 0 else L + v
    for name, (x0, y0, x1, y1), L, D in B.items:
        side = B.sides.get((x0, y0, x1, y1), "front")
        side = side if side in P.SIDES else "front"
        along = x1 - x0 if side in ("front", "back") else y1 - y0
        deep = y1 - y0 if side in ("front", "back") else x1 - x0
        out.append(f"g = ents.add_group\ng.name = {P._rb(JC.EQUIP[name[1:]][0] if name[1:] in SH.OWN else WR.label(plan, name, L, D) or JI.FURN_MN.get(name, name.strip('_')))}\nge = g.entities")
        own = [(0, (D - 800) / 2, 1, -(D - 800) / 2, 710, 750, _WOOD), (0.35, D / 2 - 340, 0.65, D / 2 + 340, 0, 710, _DARK)] if name == "_dining" and L < D else None        # үзүүрийн зайгүй хоолны ширээ
        for u0, v0, u1, v1, z0, z1, m in own or shapes.get(name, [(0, 0, 1, 1, 0, 750, _WOOD)]):
            a, c, b, d = at(u0, along), at(v0, deep), at(u1, along), min(at(v1, deep), deep)
            if b - a < 5 or d - c < 5:
                continue
            q = {"front": (x0 + a, y0 + c, x0 + b, y0 + d), "back": (x1 - b, y1 - d, x1 - a, y1 - c),
                 "left": (x0 + c, y0 + a, x0 + d, y0 + b), "right": (x1 - d, y1 - b, x1 - c, y1 - a)}[side]
            out.append(f"JarvisSU.box(ge, {q[0] / 1000:.3f}, {q[1] / 1000:.3f}, {base + z0 / 1000 + 0.012:.3f}, {(q[2] - q[0]) / 1000:.3f}, {(q[3] - q[1]) / 1000:.3f}, "
                       f"{(z1 - z0) / 1000:.3f}, fm[{m!r}])")
    return out
