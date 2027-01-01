"""JARVIS: амины байшингийн төрлүүд. Мансардтай, зуслангийн жижиг, A-frame, хос айл (твин хаус), таунхаус, зоорьтой, Г ба П хэлбэрийн, 3 давхар байшин,
2 түвшний кондо, пентхаус. AI-гүй: хувилбар бүрийг jarvis_planner-ийн шалгуураар оноож, зурж шалгана.

"mansardtai baishin zur", "7x6 zuslangiin baishin zur", "9x11 a frame baishin zur", "hos ailiin baishin zur", "4 ailiin taunhaus zur", "zooritoi 12x10 baishin zur",
"songodog villa zur", "g helberiin baishin zur", "p helberiin baishin zur", "3 davhar 12x10 baishin zur", "2 tuvshnii condo zur", "penthouse zur".

Өрөөний зарчим нь jarvis_planner-тай ижил: өмнө амьдрах өрөө | коридор | хойд талд шат, нойтон өрөө. Геометр (хашаа, налуу, дундын хана): jarvis_form.
Норм: БНбД 31-01-22 (олон айлын орон сууц, амины байшинд жишиг): 5.5 зоорьт амьдрах өрөө хориотой; 5.7 мансардын унтлагын, гал тогоо ≥7 м²; 5.8 өндөр 2.7 м, налуу таазтай өрөөнд
багасгаж болно; 3 (18) мансардын дээвэр, фасадын огтлолцол шалнаас ≤1.5 м.
"""
import itertools
import math
import re

import jarvis_form as FM
import jarvis_plan as P
import jarvis_planner as N

HEALTH = [
    ("draw", "Мансардтай байшин", "autocad deer mansardtai 11x9 baishin zur", {"sheets": 15, "plan": "form"}),
    ("draw", "Зуслангийн жижиг байшин", "autocad deer 8x6 zuslangiin baishin zur", {"sheets": 12, "plan": "form"}),
    ("draw", "A-frame байшин", "autocad deer 9x11 a frame baishin zur", {"sheets": 12, "plan": "form"}),
    ("draw", "Хос айлын байшин", "autocad deer hos ailiin baishin zur", {"sheets": 15, "plan": "form party"}),
    ("draw", "Таунхаус", "autocad deer 4 ailiin taunhaus zur", {"sheets": 15, "plan": "form party"}),
    ("draw", "Зоорьтой байшин", "autocad deer 12x10 zooritoi baishin zur", {"sheets": 15, "plan": "basement", "names": ("Зоорийн план", "Зоорийн тавилга", "Зоорийн шал", "Зоорийн тааз, гэрэл", "Зоорийн залгуур", "байгуулалт")}),
    ("draw", "Хос айл, айл бүр гаражтай", "autocad deer hos ailiin garajtai baishin zur", {"sheets": 15, "rooms": ("Гараж",)}),
    ("draw", "Г хэлбэрийн гаражтай байшин", "autocad deer g helberiin garajtai baishin zur", {"sheets": 15, "rooms": ("Гараж",)}),
    ("draw", "Сонгодог вилла", "autocad deer songodog villa zur", {"sheets": 25, "plan": "form yards decks", "rooms": ("Гараж",)}),
    ("draw", "Сонгодог вилла: хэмжээ, гаражгүй", "autocad deer 14x12.6 garajgui villa zur", {"sheets": 20, "plan": "form yards decks"}),
    ("draw", "3 давхар гаражтай байшин", "autocad deer 3 davhar garajtai baishin zur", {"sheets": 20, "rooms": ("Гараж",)}),
    ("draw", "Зоорьтой, гаражтай байшин", "autocad deer zooritoi garajtai baishin zur", {"sheets": 20, "rooms": ("Гараж",), "names": ("Зоорийн тавилга",)}),
    ("draw", "3 давхар байшин", "autocad deer 3 davhar 12x10 baishin zur", {"sheets": 20}),
    ("draw", "Хоёр түвшний кондо", "autocad deer 2 tuvshnii condo zur", {"sheets": 10, "plan": "form"}),
    ("draw", "Пентхаус", "autocad deer penthouse zur", {"sheets": 10, "plan": "form"}),
    ("blender", "Мансардтай байшингийн гадна рендер", "gadna talaas render hii", {"after": "autocad deer mansardtai 11x9 baishin zur", "files": "png"}),
    ("blender", "Сонгодог виллагийн гадна рендер", "gadna talaas render hii", {"after": "autocad deer songodog villa zur", "files": "png"}),
    ("blender", "Мансардын налуу таазтай өрөөний рендер", "untlagiin oroonii render hii turgen", {"after": "autocad deer mansardtai 11x9 baishin zur", "files": "png"}),
    ("blender", "A-frame-ийн дотор рендер", "zochnii oroonii render hii turgen", {"after": "autocad deer 9x11 a frame baishin zur", "files": "png"}),
    ("blender", "Г хэлбэрийн байшингийн гадна рендер", "gadna talaas render hii", {"after": "autocad deer g helberiin baishin zur", "files": "png"}),
]

HALL, LIVE, KIT, OPEN = "Үүдний танхим", "Зочны өрөө", "Гал тогоо", N.OPEN
WC, BATH, TECH, STORE, BED, MASTER = "Ариун цэврийн өрөө", "Угаалгын өрөө", "Техникийн өрөө", "Хадгалах өрөө", "Унтлагын өрөө", "Мастер унтлагын өрөө"
LOW, GARAGE = "Налуу доорх агуулах", "Гараж"
T, TI = N.T, N.TI
_NUM = dict(N._NUM, зургаан=6, zurgaan=6)
_N = r"(?<![\w.,])(\d+|" + "|".join(_NUM) + r")"

WORDS = (
    ("villa", r"вилл|vill"),
    ("pent", r"пент?\s?хаус|pent?\s?ha?o?u?[sz]"),
    ("duplex", r"дуплекс|du?plex|dupleks|(?:2|хоёр|hoyo?r)\s*(?:түвшн|тувшн|tuvshn|tvvshn|tuwshn|t[ou]vshn)\w*\s*(?:кондо|condo|kondo|байр|bair|орон|oron|апарт|apart)|(?:кондо|condo|kondo)\w*\s*(?:2|хоёр|hoyo?r)\s*(?:түвшн|тувшн|tuvshn|давхар|davhar)"),
    ("town", r"таун\s?хаус|(?:town|taun|tawn)\s?ha?o?u?[sz]|(?:залгаа|zalgaa|эгнээ|egnee)\w*\s*(?:байшин|baishin|хаус|haus)"),
    ("twin", r"хос\s*(?:айл|байшин|хаус|house)|hos\s*(?:ail|baishin|haus|house)|(?:твин|twin|tvin)(?!\s*(?:bed|ор|or|oroo|size))|(?:2|хоёр|hoyo?r)\s*(?:айл|ail)\w*\s*(?:байшин|baishin|хаус|haus)|(?:2|хоёр|hoyo?r)\s*(?:айл|ail)(?:ын|iin|iin)"),
    ("aframe", r"(?<![a-zа-я])[aа][\s-]?(?:frame|фрейм|freim|freym|frejm)"),
    ("mansard", r"манс?[ао]р[дт]|mans?[ao]r[dt]|(?:дээврийн|deevriin|deeveriin)\s*(?:өрөө|oroo|uruu)\w*"),
    ("u", r"(?<![a-zа-яөү])[uп][\s-]?(?:хэлбэр|helber|xelber|shape)|(?<![a-z])p[\s-]?(?:helber|xelber)"),
    ("ell", r"(?<![a-zа-яөү])[lгg][\s-]?(?:хэлбэр|helber|xelber|shape)"),
    ("cabin", r"зусла|zusla|кабин|cabin|kabin|жижиг\s*(?:хаус|байшин)|jijig\s*(?:haus|house|baishin)|(?:амралт|amralt)\w*\s*(?:байшин|baishin)"),
)
BASE_W = r"зоор[ьи]|zoor[i']|подвал|podval|подваал|цоколь\w*\s*давхар|(?<!\w)bas[e]?ment"
_L_BASE = "зоорь"


def _val(t):
    return int(t) if t.isdigit() else _NUM[t]


def kind(text):
    """Хүсэлтэд нэрлэсэн байшингийн төрөл, эсвэл None. Дээврийн төмөр, рендерийн үгс энд хамаагүй."""
    t = " ".join(str(text).lower().split())
    return next((k for k, w in WORDS if re.search(w, t)), None)


def request(text):
    """{"kind", "base": зоорьтой эсэх, "units", "attic"} эсвэл None: энэ модулийн зурах төрөл."""
    t = " ".join(str(text).lower().split())
    k, base = kind(t), bool(re.search(BASE_W, t))
    three = re.search(r"(?<![\w.,])(?:3|гурван|гурав|gurvan|gurav)\s*(?:-?н\s*)?(?:давхар|davhar|dawhar|давхр|davhr)", t)
    if not k and base:
        k = "base"
    if not k and three:
        k = "three"
    if not k:
        return None
    m = re.search(_N + r"\s*(?:ш\s*|ширхэг\s*)?(?:айл|ail|нэгж|negj|хаалга|секц|sekts)", t)
    return {"kind": k, "base": base, "units": _val(m.group(1)) if m else None}


def strip_known(text):
    """Энэ модулийн ойлгосон үгсийг авч хаяна: үлдсэнд нь өөр нэмэлт шаардлага байвал AI тусгана."""
    t = " ".join(str(text).lower().split())
    for _, w in WORDS:
        t = re.sub(w + r"[\w-]*", " ", t)
    if (request(text) or {}).get("kind") in ("pent", "duplex"):       # лифт, зогсоолын санал тусдаа хуудсанд гардаг (jarvis_lobby)
        t = re.sub(r"(?:лифт|lift|зогсоол|zogsool)\w*", " ", t)
    return re.sub("(?:" + BASE_W + r")\w*", " ", t)


# ---------- Ерөнхий хайлт ----------
def _finish(plan, skip=(), door="front"):
    """Хашаа, дундын ханыг тэмдэглэж, цонх, хаалга тавина."""
    FM.mark(plan)
    for li, lv in enumerate(plan["levels"]):
        if not lv.get("openings"):
            lv["openings"] = N._openings(lv["rooms"], plan["w"], plan["d"], li == 0, skip, door)
    return plan


def _plan(W, D, levels, form, storey=3.0, roof="gable", **more):
    p = N._plan(W, D, [dict(rooms=[dict(r) for r in rooms], openings=[]) for rooms in levels], storey, roof)
    if form:
        p["form"] = form
    p.update(more)
    return p


def _top(found, n):
    return N._best(found, n)


def engine(W, D, programs, form, storey=3.0, roof="gable", top=3, skip=(), door="front", stairs=True, dress=None, keep=4, kits=(3.3, 3.0), under=None, ends="", garage=0, **more):
    """Коридортой схемийг давхар бүрт нь programs-аар бөглөнө. programs: [{(өмнө, хойд)}] давхраар. dress(rooms, s, c, li): жигүүр залгаж өрөөнүүдийг буцаана (үгүй бол None).
    under: зоорийн бүрдэл. ends: коридор хүрэх ёстой үзүүр ("L", "R")."""
    need = N.stair_need(storey)[1] + T + TI / 2
    found, gw = {}, N._garage_w(garage)             # гараж 1-р давхрын баруун захад, дээр нь өрөөнүүд үргэлжилнэ
    inner, box = round(W - gw, 2), (gw, 6.4) if garage else None
    if garage and inner < 8.5:
        return []
    for kit in kits:
        for s, c in N._depths(D, need if stairs else None):
            n = round(D - s - c, 2)
            if stairs and n < 2.4:
                continue
            sw = 2.5 if n >= need - 0.01 else round(need + 0.1, 1)
            spots = sorted({round(x, 1) for x in [0.0, inner - sw, (inner - sw) / 2] + [float(k) for k in range(2, int(inner - sw - 1))]}) if stairs else [None]
            for x in spots:
                per = []
                for li, prog in enumerate(programs + ([under] if under else [])):
                    got = N._search(prog, W if li else inner, D, s, c, W, None if li else box, None if x is None else (x, sw), 60 if ends else 40 if under and li == len(programs) else keep, kit)
                    if ends:
                        cor = lambda rs: next(r for r in rs if r["name"] == "Коридор")
                        got = [rs for rs in got if ("L" not in ends or cor(rs)["x"] < 0.01) and ("R" not in ends or cor(rs)["x"] + cor(rs)["w"] > W - 0.01)][:keep]
                    if dress:
                        got = [q for q in (dress(rs, s, c, li) for rs in got) if q]
                    per.append(got)
                    if not got:
                        break
                if len(per) < len(programs) + bool(under) or not all(per):
                    continue
                combos = itertools.product(*per)
                if under:                             # зоорийн угаалгын өрөө 1-р давхрын нойтон өрөөн дор: бохирын босоо хоолой нэг шугамд
                    combos = (up + (min(per[-1], key=lambda rs: _wet_gap(up[0], rs)),) for up in itertools.product(*per[:-1]))
                for combo in itertools.islice(combos, 40):
                    extra = dict(more)
                    levels = list(combo)
                    if under:
                        if garage:                    # зуух зоорьд: гаражийн ардах өрөө агуулах болно
                            levels[0] = [dict(r, name="Агуулах") if r["name"] == TECH else r for r in levels[0]]
                        extra["basement"] = {"h": 2.7, "rooms": levels.pop(), "windows": []}
                    WW = max(r["x"] + r["w"] for r in levels[0])
                    DD = max(r["y"] + r["d"] for r in levels[0])
                    plan = _finish(_plan(round(WW, 2), round(DD, 2), levels, form, storey, roof, **extra), skip, door)
                    if all(N._reach(lv, plan["w"], plan["d"]) for lv in plan["levels"]):
                        N._keep(found, plan, (None if x is None else round(x / 2.5), N._layout_key(levels[0])[1] if x is None else 0))
        if found and max(q["total"] for _, q in found.values()) >= 88:
            break
    return _top(found, top)


def _wet_gap(top, low):
    """Доод давхрын нойтон өрөөнөөс дээдийн хамгийн ойр нойтон өрөө хүртэл, м (өрөөний төвөөр)."""
    mid = lambda rs: [(r["x"] + r["w"] / 2, r["y"] + r["d"] / 2) for r in rs if P._kind(r["name"]) == "wet"]
    a, b = mid(top), mid(low)
    return max((min(math.dist(p, q) for p in a) for q in b), default=0) if a else 0


def _night(beds, extra=False):
    """Унтлагын давхрын бүрдлүүд."""
    out, names = set(), (MASTER,) + (BED,) * (beds - 1) if beds else ()
    pair = BATH + "+" + N.BACK[BATH]
    for k in range(max(0, len(names) - 3), len(names) + 1):
        for w in (BATH, pair):
            for a, b in (((), ()), ((), (STORE,)), (("Гэр бүлийн өрөө",), ()), ((), ("Гэр бүлийн өрөө",)), (("Гэр бүлийн өрөө",), (STORE,)), (("Ажлын өрөө",), ()), (("Ажлын өрөө",), (STORE,)),
                         (("Гэр бүлийн өрөө",), ("Ажлын өрөө",)), (("Гэр бүлийн өрөө", "Ажлын өрөө"), ()), ((), ("Ажлын өрөө", STORE))):
                out.add((names[:k] + a, (w,) + names[k:] + b))
    return {(a, b) for a, b in out if a and len(b) <= 5}


# ---------- Төрлүүд ----------
def three(W, D, beds=5, storey=3.0, roof="gable", top=3, office=False, garage=0):
    beds = max(2, min(8, beds))
    down = 1 if beds >= 6 else 0
    up2 = max(1, (beds - down) // 2)
    up1 = max(1, beds - down - up2)
    low, _ = N._programs(2, 4 if down else 3, office, garage, 1 if W - N._garage_w(garage) < 11 or D < 10 else 0)
    return engine(W, D, [low, _night(up1), _night(up2)], None, storey, roof, top, keep=3, garage=garage)


def mansard(W, D, floors=1, beds=3, storey=3.0, top=3, garage=0):
    """floors: мансардаас доош давхрын тоо."""
    if floors >= 2:
        items = three(W, D, beds, storey, "gable", top + 2, garage=garage)
    else:
        items = N.design(W, D, 2, beds, storey=storey, garage=garage, top=top + 2)
    out = []
    for p, _ in items:
        q = dict(p, roof="mansard", form="mansard")
        out.append((q, N.score(q)))
    return _checked(out)[:top]


def _checked(items):
    """Хэлбэрийг нь сольсны дараа зурж шалгана: алдаатайг хасна."""
    out = []
    for p, q in items:
        p = P.normalize(p)
        m = N._drawn(p)
        if m is not None:
            out.append((m - q["total"], len(out), p, q))
    return [(p, q) for *_, p, q in sorted(out, key=lambda t: t[:2])]


def based(W, D, floors=1, beds=3, storey=3.0, roof="gable", top=3, garage=0):
    """Зоорьтой 1-2 давхар байшин. Зоорьт амьдрах өрөө тавихгүй (БНбД 31-01-22, 5.5)."""
    gym = "Спортын өрөө"
    under = {((gym, "Агуулах"), (TECH, STORE)), ((gym, "Агуулах"), (TECH, "Угаалгын өрөө")), (("Агуулах", gym), (TECH, "Угаалгын өрөө", STORE)), ((gym, "Агуулах"), (TECH, "Угаалгын өрөө", STORE))}
    if floors == 1:
        low = set()
        for sm in (0, 1, 2):
            low |= {(a, b) for a, b in N._programs(1, beds, False, garage, sm)[0] if len(b) <= 5}
        return engine(W, D, [low], None, storey, roof, top, under=under, keep=6, garage=garage)
    low, _ = N._programs(2, beds, False, garage, 1 if W - N._garage_w(garage) < 11 or D < 10 else 0)
    return engine(W, D, [low, _night(beds - (1 if beds >= 4 else 0))], None, storey, roof, top, under=under, garage=garage)


def _column(ww, top_y, dw, s, c, Dm, beds, li, garage=False):
    """Жигүүрийн багана, баруун гар тал (x = 0..ww): коридорын салаа зүүн (хашаа) талдаа. Унтлагын өрөөний тоо тохирохгүй бол None."""
    y1 = round(dw + s + c, 2)                 # коридорын дээд ирмэг
    end = 3.7 if dw >= 3.7 else dw if dw >= 3.2 else 3.4
    if garage and not li:                     # жигүүрийн үзүүрт гараж, хашааны талд гарах коридороор гэрт орно
        end = 6.2
    leg, side = N.LEG, round(ww - N.LEG, 2)
    rooms = [dict(name=(GARAGE if garage else MASTER) if not li else BED, x=0.0, y=0.0, w=ww, d=end), dict(name="Коридор", x=0.0, y=end, w=leg, d=round(y1 - end, 2))]
    rooms.append(dict(name=MASTER if garage and not li else BED, x=0.0, y=y1, w=ww, d=round(dw + Dm - y1, 2)))
    y, rest = end, round(y1 - end, 2)
    if rest < 2.2:
        return None
    rooms.append(dict(name=BATH, x=leg, y=y, w=side, d=2.2))
    rest, y = round(rest - 2.2, 2), round(y + 2.2, 2)
    if beds >= 3:
        if rest < 3.0:
            return None
        extra = 1.6 if rest >= 5.2 else 0.0
        rooms.append(dict(name=BED, x=leg, y=y, w=side, d=round(rest - extra, 2)))
        y, rest = round(y + rest - extra, 2), extra
    if rest * side > 13:                      # дэндүү том хувцасны өрөө: ийм урт жигүүрт унтлагын өрөө нэмсэн хувилбарыг авна
        return None
    if rest >= 1.4:
        rooms.append(dict(name=TECH if garage and not li else "Хувцасны өрөө", x=leg, y=y, w=side, d=rest))
    elif rest > 0.01:
        rooms[-1]["d"] = round(rooms[-1]["d"] + rest, 2)
    if rooms[2]["d"] < 3.0:
        return None
    return rooms


def _mirror(rooms, W):
    return [dict(r, x=round(W - r["x"] - r["w"], 2)) for r in rooms]


def winged(W, D, u=False, floors=1, beds=3, storey=3.0, top=3, garage=0):
    """Г (нэг жигүүр), П (хоёр жигүүр) хэлбэр. Хашаа урагшаа, наранд; орох хаалга хашаанаас, унтлагын өрөөнүүд жигүүрт."""
    best = []
    sides = 2 if u else 1
    for ww in (4.4, 4.8, 5.2) if garage < 2 else (6.8, 7.2):
        w2 = 4.6 if garage > 1 else ww                       # П хэлбэрийн гаражгүй жигүүр
        inner = round(W - ww - (w2 if u else 0), 2)
        if inner < 7.2 or inner > 16:
            continue
        for Dm in (8.0, 8.6, 9.2):
            dw = round(D - Dm, 2)
            if not 2.6 <= dw <= 9:
                continue
            col_beds = [min(3, beds)] if not u else ([3, 2] if beds >= 5 else [2, 2])
            if garage and floors == 1:                       # гараж нэг унтлагын өрөөний байрыг эзэлнэ: дунд хэсэг эсвэл жигүүрт нэмнэ
                col_beds = [3 if dw >= 5.6 and beds > (2 if not u else 3) else 2] + col_beds[1:]
                if u and dw >= 5 and beds > 3:
                    col_beds[1] = 3
            left_over = max(0, beds - sum(max(2, b) for b in col_beds) + (1 if garage and floors == 1 else 0))
            low = set()
            if floors == 1:
                for sm in (0, 1, 2):
                    low |= N._programs(1, left_over, False, 0, sm)[0] if left_over else {
                        ((HALL, LIVE), (KIT, TECH, WC)), ((HALL, LIVE), (KIT, TECH, WC, STORE)), ((HALL, LIVE, "Хоолны өрөө"), (KIT, TECH, WC)), ((HALL, LIVE, "Ажлын өрөө"), (KIT, TECH, WC, STORE)),
                        ((HALL, LIVE), (KIT, TECH, WC + "+Агуулах")), ((HALL, OPEN), (TECH, WC, "Ажлын өрөө")), ((HALL, OPEN), (TECH, WC, STORE)), ((HALL, LIVE, "Ажлын өрөө"), (KIT, TECH, WC))}
                progs = [low]
            else:
                low = N._programs(2, 3, False, 0, 1 if inner < 11 else 0)[0]
                progs = [low, {(("Гэр бүлийн өрөө",), (STORE,)), (("Гэр бүлийн өрөө", "Ажлын өрөө"), (STORE,)), (("Гэр бүлийн өрөө", "Ажлын өрөө"), ("Спортын өрөө",)), ((BED, "Гэр бүлийн өрөө"), (STORE,)),
                              (("Гэр бүлийн өрөө",), ("Ажлын өрөө", STORE))}]
                if beds > 4:
                    col_beds = [3] * len(col_beds) if not u else col_beds

            def dress(rooms, s, c, li, ww=ww, w2=w2, Dm=Dm, dw=dw, inner=inner, cb=col_beds):
                dx = w2 if u else 0.0
                out = [dict(r, x=round(r["x"] + dx, 2), y=round(r["y"] + dw, 2), name=BED if garage and r["name"] == MASTER else r["name"]) for r in rooms]
                col = _column(ww, D, dw, s, c, Dm, cb[0], li, bool(garage))
                if not col:
                    return None
                out += [dict(r, x=round(r["x"] + dx + inner, 2)) for r in col]
                if u:
                    two = _column(w2, D, dw, s, c, Dm, cb[1], li)
                    if not two:
                        return None
                    if not li:
                        two[0] = dict(two[0], name=BED)
                    out += _mirror(two, w2)
                return out
            yard = [dict(x=w2 if u else 0.0, y=0.0, w=inner, d=dw)]
            got = engine(inner, Dm, progs, "u" if u else "ell", storey, "gable", top, stairs=floors > 1, dress=dress, keep=5, ends="LR" if u else "R", yards=yard)
            best += got
    for p, _ in best:                             # Г хэлбэрт жигүүрийн коридорт хашаа руу харсан цонх
        for lv in p["levels"]:
            for r in lv["rooms"]:
                if r["name"] == "Коридор" and r["w"] < 1.5:
                    for s, a, b in r.get("out") or []:
                        if b - a >= 1.6 and not any(o["side"] == s and o["pos"] < b and o["pos"] + o["width"] > a for o in lv["openings"]):
                            w = 1.2 if b - a >= 2 else 0.8
                            lv["openings"].append({"type": "window", "side": s, "pos": round((a + b - w) / 2, 2), "width": w})
    return N._ranked(best)[:top]

# ---------- Сонгодог вилла ----------
SET_G, NOOK = 0.6, 1.3                                 # гараж порталаас хойш суух зай; порталын ард гарах хонгилын өргөн
VILLA_LOOK = {"style": "classic", "wall": "stone:beige", "accent": "plaster:white", "plinth": "stone:grey", "roof": "metal:blue", "frame": "metal:black", "door": "metal:black", "trim": "stone:beige",
              "extra": ["portal", "lantern", "bars"]}
VILLA_WIN = {"all": {"type": "arch", "mat": "steel", "color": "black"}, "rooms": {"wet": {"type": "standard", "mat": "steel", "color": "black"}, "service": {"type": "standard", "mat": "steel", "color": "black"}}}


def villa(W, D, beds=5, storey=3.0, top=3, garage=2):
    """Сонгодог 2 давхар вилла: урагш гарсан порталтай танхим голд, гараж (эсвэл ажлын өрөө) зүүн гарт, зочны өрөө баруун гарт хонхор талд.
    Хойд эгнээ, шатыг _split-ээр туршина. Урд хонхрууд нь yards тул фронтон, фасад, SketchUp, рендер jarvis_form-оос гарна."""
    R = lambda n, x, y, w, d: dict(name=n, x=round(x, 2), y=round(y, 2), w=round(w, 2), d=round(d, 2))
    need, gw = N.stair_need(storey)[1] + T + TI / 2, N._garage_w(garage) or 4.4
    found, down = {}, 1 if beds >= 4 else 0
    fam, study, gym, dine = "Гэр бүлийн өрөө", "Ажлын өрөө", "Спортын өрөө", "Хоолны өрөө"
    guest = (BED,) * down
    low = [(KIT, TECH) + guest + e for e in ((), (dine,), (study,), (STORE,), (dine, STORE), (study, STORE))]
    for s in ((round(SET_G + 6.4, 2),) if garage else (6.4, 7.0)):
        c = 1.3
        n = round(D - s - c, 2)
        if not 2.6 <= n <= 6.2:
            continue
        sw = 2.5 if n >= need - 0.01 else round(need + 0.1, 1)
        for hw in (3.4, 3.8):
            lw = round(W - gw - hw, 2)
            if not 4.4 <= lw <= 8.6:
                continue
            x1 = gw + hw
            for q in (1.6, 2.0, 2.4):
                if s - q < 3.6:
                    continue
                two = lw >= 6.39 and beds - down >= 3
                h, k = round(s - 2.0, 2), 3.4                    # танхимын гүн; дээд давхрын өрөөний гүн
                S0 = [R(GARAGE if garage else study, 0, SET_G, gw, s - SET_G), R(HALL, gw, 0, hw, h), R("Коридор", gw, h, NOOK, s - h), R(WC, gw + NOOK, h, hw - NOOK, s - h), R(LIVE, x1, q, lw, s - q)]
                bw = 3.3 if gw > 5 else gw                       # мастерын угаалгын өрөө
                own = R(N.OWN_BATH, 0, s - 2.1, bw, 2.1)
                S1 = [R(BATH, gw + NOOK, k, hw - NOOK, s - k), R(study, gw, 0, hw, k), R("Коридор", gw, k, NOOK, s - k), R(MASTER, 0, SET_G, gw, s - SET_G - 2.1)] + ([R(STORE, bw, s - 2.1, gw - bw, 2.1)] if gw > 5 else [])
                S1 += [R(BED, x1, q, lw / 2, s - q), R(BED, x1 + lw / 2, q, lw / 2, s - q)] if two else [R(BED, x1, q, lw, s - q)]
                left = max(0, beds - down - 1 - (2 if two else 1))
                up = [(BED,) * left + e for e in ((fam,), (fam, STORE), (fam, gym), (fam, gym, STORE), (fam, "Хувцасны өрөө")) if left or len(e) > 1]
                spots = sorted({round(v, 1) for v in [0.0, W - sw, gw, x1 - sw, (W - sw) / 2] + [float(i) for i in range(2, int(W - sw - 1), 2)] if 0 <= v <= W - sw + 0.01})
                for x in spots:
                    got = []
                    for li, (S, progs) in enumerate(((S0, low), (S1, up))):
                        rows = []
                        for prog in progs:
                            for a, b in N._split(prog):
                                A = N._band(tuple(a), 0.0, x, round(s + c, 2), D, True)
                                B = N._band(tuple(b), round(x + sw, 2), W, round(s + c, 2), D, True) if A is not None else None
                                if B is None or not A + B:
                                    continue
                                Nn = sorted(A + [R("Шат", x, s + c, sw, n)] + B, key=lambda r: r["x"])
                                rows.append((N._fast(Nn, W, D), len(rows), Nn))
                        rows.sort(key=lambda t: -t[0])
                        out = []
                        for _, _, Nn in rows[:12]:
                            for rooms in N._with_corridor(S, Nn, W, D, s, c):
                                cor = rooms[-1]
                                if garage and not li and cor["x"] > gw - 1.25:
                                    continue
                                rooms = rooms + [dict(own)] if li else rooms
                                out.append((N._fast(rooms, W, D), len(out), rooms))
                        out.sort(key=lambda t: -t[0])
                        got.append([r for *_, r in out[:5]])
                        if not out:
                            break
                    if len(got) < 2 or not all(got):
                        continue
                    yards = [dict(x=0.0, y=0.0, w=gw, d=SET_G), dict(x=round(x1, 2), y=0.0, w=lw, d=q)]
                    for a, b in itertools.product(*got):
                        plan = _finish(_plan(W, D, [a, b], "villa", storey, "hip", yards=yards))
                        if all(N._reach(lv, W, D) for lv in plan["levels"]):
                            N._keep(found, _front(plan, gw, hw, lw, q), (round(x / 2.5), q), _day)
    return N._best(found, top, _day)


def villa_like(look, size=None):
    """Үзүүлсэн зургийн хэв шинж (jarvis_housepic) сонгодог вилла шиг эсэх: 2 давхар, 4 налуу дээвэр, нуман цонх, тагттай; хэлсэн хэмжээ нь ч багтах ёстой."""
    if not look or look.get("floors") != 2 or look.get("roof") != "hip" or (look.get("win") or {}).get("type") != "arch" or "balcony" not in look.get("feat", ()):
        return False
    return not size or 13 <= max(size) <= 20 and 11.5 <= min(size) <= 14


def _day(plan):
    """Гал тогоо зочны өрөөтэй залгаа эсэх: 1, үгүй бол 0. Өдрийн хэсэг нэг дор байсныг илүүд үзнэ."""
    rs = plan["levels"][0]["rooms"]
    a, b = (next(r for r in rs if r["name"] == n) for n in (KIT, LIVE))
    return float(any(q - p > 1.2 for _, _, p, q in P._shared(a, b, 0.05)))


def _front(plan, gw, hw, lw, q):
    """Виллагийн урд тал: порталын голд хос хаалга, дээр нь нуман цонх; гаражийн дээр ба хонхор хэсэгт тагт, доор нь террас."""
    W, x1 = plan["w"], gw + hw
    mid = lambda a, b, w: round((a + b - w) / 2, 2)
    g, up = plan["levels"]
    for lv in plan["levels"]:
        lv["openings"] = [o for o in lv["openings"] if o["side"] != "front"]
    win = lambda pos, w: {"type": "window", "side": "front", "pos": round(pos, 2), "width": round(w, 2)}
    door = lambda pos, w: {"type": "door", "side": "front", "pos": round(pos, 2), "width": round(w, 2)}
    g["openings"].append(door(mid(gw, x1, 1.6), 1.6))
    up["openings"].append(win(mid(gw, x1, 1.6), 1.6))
    if any(r["name"] == GARAGE for r in g["rooms"]):
        dw = 5.0 if gw > 6 else 2.6
        g["openings"].append({"type": "garage", "side": "front", "pos": mid(0, gw, dw), "width": dw, "height": P.GARAGE_H})
    else:
        g["openings"] += [win(mid(0, gw, 1.8), 1.8)]

    def row(a, b):
        """Хаалга ба хоёр талдаа цонх: [(төрөл, байр, өргөн)] хонхор ханын a-b хэсэгт; зай хүрэхгүй бол нэг цонх, хаалга."""
        c, ww = (a + b) / 2, min(1.6, (b - a - 1.0 - 4 * 0.45) / 2)
        if ww >= 0.9:
            return [door(c - 0.5, 1.0), win(c - 0.95 - ww, ww), win(c + 0.95, ww)]
        t = min(1.6, b - a - 1.85 - 0.55)
        return [door(a + 0.5, 1.0), win(a + 1.85, t)] if t >= 0.79 else [door(c - 0.5, 1.0)]
    up["openings"] += row(0.0, gw)
    n = 2 if lw < 6.6 else 3
    ww = min(1.8, round(lw / n - 1.05, 2))
    g["openings"] += [win(x1 + lw * (i + 0.5) / n - ww / 2, ww) for i in range(n)]
    rooms = sorted((r for r in up["rooms"] if r["x"] > x1 - 0.05 and abs(r["y"] - q) < 0.05), key=lambda r: r["x"])
    for r in rooms:
        up["openings"] += row(r["x"], r["x"] + r["w"])
    m = 0.3
    plan["decks"] = [{"kind": "balcony", "li": 1, "side": "front", "pos": round(m + 0.1, 2), "width": round(gw - 2 * m - 0.1, 2), "depth": 1.0},
                     {"kind": "balcony", "li": 1, "side": "front", "pos": round(x1 + 0.05, 2), "width": round(lw - 0.35, 2), "depth": round(min(1.6, q - 0.2), 2)}]
    plan["facade"], plan["windows"] = dict(VILLA_LOOK), dict(VILLA_WIN)
    return plan


def cabin(W, D, beds=1, storey=3.0, roof="gable", top=3):
    """Зуслангийн жижиг байшин, 1 давхар."""
    found = {}

    def put(key, rooms):
        if all(r["w"] >= 1.4 and r["d"] >= 1.4 for r in rooms):
            plan = _finish(_plan(W, D, [[dict(r, **{k: round(r[k], 2) for k in "xywd"}) for r in rooms]], "cabin", storey, roof))
            N._keep(found, plan, key)
    R = lambda n, x, y, w, d: dict(name=n, x=x, y=y, w=w, d=d)
    for hw in (1.7, 1.9):
        for bt in (2.3, 2.5, 2.8):
            if beds == 0:
                k = hw + 0.3                      # булангийн танхим: орох хаалга гадна хананаас хойш багтана
                put("studio", [R(HALL, 0, 0, k, D - bt), R(BATH, 0, D - bt, k, bt), R(OPEN, k, 0, W - k, D)])
            for bw in (2.8, 3.0, 3.3, 3.6):
                a = W - hw - bw
                if a < 3.3 or beds not in (1, 2):
                    continue
                left = [R(OPEN, 0, 0, a, D), R(HALL, a, 0, hw, D - bt), R(BATH, a, D - bt, hw, bt)]
                if beds == 1:
                    if D * bw <= 22:
                        put("side", left + [R(BED, a + hw, 0, bw, D)])
                    put("side", left + [R(BED, a + hw, 0, bw, D - 2.0), R(TECH, a + hw, D - 2.0, bw, 2.0)])
                elif D - bt - D / 2 >= 1.25:
                    put("two", left + [R(BED, a + hw, 0, bw, D / 2), R(BED, a + hw, D / 2, bw, D / 2)])
                else:
                    m = D - bt - 1.25
                    put("two", left + [R(BED, a + hw, 0, bw, m), R(BED, a + hw, m, bw, D - m)])
        for bk in (2.8, 3.0, 3.3, 3.6):           # унтлагын өрөө ар талд, өдрийн өрөө урд
            f = D - bk
            if beds == 1 and f >= 2.4:
                for k in (2.0, 2.2):
                    put("deep", [R(HALL, 0, 0, k, f), R(OPEN, k, 0, W - k, f), R(BATH, 0, f, k, bk), R(BED, k, f, W - k, bk)])
            if beds == 2 and f >= 2.4 and W >= 7.4:
                b = (W - 1.9) / 2
                put("deep2", [R(OPEN, 0, 0, W - 2.0, f), R(HALL, W - 2.0, 0, 2.0, f), R(BED, 0, f, b, bk), R(BED, b, f, b, bk), R(BATH, W - 1.9, f, 1.9, bk)])
    return _top(found, top)


def aframe(W, D, beds=1, loft=None, top=3):
    """A-frame: нүүр (фронтон) урагшаа, хажуу талууд нь газар хүртэл дээвэр тул цонхгүй. Нам хэсэгт агуулах, угаалга; шат, коридор голын өндөр хэсэгт."""
    found, storey = {}, 3.0
    loft = W >= 8.8 and beds > 0 if loft is None else loft
    R = lambda n, x, y, w, d: dict(name=n, x=round(x, 2), y=round(y, 2), w=round(w, 2), d=round(d, 2))
    need = N.stair_need(storey)[1] + T + TI / 2

    def put(key, levels):
        plan = _finish(_plan(W, D, levels, "aframe", storey, "aframe", isle=False), ("left", "right"), "back")
        for li, lv in enumerate(plan["levels"]):          # цонхны дээд ирмэг налуунаас доош багтана
            u = (li * storey + 2.45 - FM.A_KNEE) / math.tan(math.radians(FM.A_DEG)) + 0.05
            ok = []
            for o in lv["openings"]:
                a, b = max(o["pos"], u), min(o["pos"] + o["width"], W - u)
                if b - a < (0.9 if o["type"] == "door" else 0.6):
                    if o["type"] == "door":
                        return
                    continue
                o["pos"], o["width"] = round(a, 2), round(b - a, 2)
                ok.append(o)
            lv["openings"] = ok
        if len(plan["levels"]) > 1:                        # мансардын унтлагын өрөөний цонх нурууны доор, голд
            free = round(min(2.0, W - 2 * (storey + 2.45 - FM.A_KNEE) / math.tan(math.radians(FM.A_DEG)) - 0.2), 1)
            if free < 1.0:
                return
            plan["levels"][1]["openings"] = [{"type": "window", "side": "front", "pos": round((W - free) / 2, 2), "width": free}]
        front = [o for o in plan["levels"][0]["openings"] if o["side"] == "front"]
        if front:                                          # урд талд том шил, террас руу гарах хаалга
            u = (2.45 - FM.A_KNEE) / math.tan(math.radians(FM.A_DEG)) + 0.1
            free = W - 2 * u
            plan["levels"][0]["openings"] = [o for o in plan["levels"][0]["openings"] if o["side"] != "front"]
            side = min(2.4, (free - 1.0 - 0.8) / 2)
            if side >= 0.8:
                c = W / 2
                plan["levels"][0]["openings"] += [{"type": "door", "side": "front", "pos": round(c - 0.5, 2), "width": 1.0}] + [
                    {"type": "window", "side": "front", "pos": round(x, 2), "width": round(side, 2)} for x in (c - 0.9 - side, c + 0.9)]
                plan["decks"] = [{"kind": "terrace", "li": 0, "side": "front", "pos": round(u, 2), "width": round(free, 2), "depth": 2.5}]
            else:
                plan["levels"][0]["openings"] += front
        N._keep(found, plan, key)
    for hw in (1.4, 1.6, 1.8):
        if loft:                                   # шат, коридор, унтлагын өрөө нь толгой хүрэхгүй голын зурваст; хажуугийн нам хэсэг агуулах
            bk = max(4.5, round(need + 0.1, 1))
            f, sw = D - bk, 2.5
            a = round((W - sw - hw) / 2, 2)
            if f < 3.4 or FM.A_KNEE + a * math.tan(math.radians(FM.A_DEG)) - storey < 1.75:
                continue
            up = [R(LOW, 0, 0, a, D), R(MASTER, a, 0, W - 2 * a, f), R("Шат", a, f, sw, bk), R("Коридор", a + sw, f, hw, bk), R(LOW, W - a, 0, a, D)]
            r = a + sw + hw
            g = [R(OPEN, 0, 0, W, f), R("Шат", a, f, sw, bk), R(HALL, a + sw, f, hw, bk)]
            if beds < 2:
                put("loft", [g + [R("Агуулах", 0, f, a, bk), R(BATH, r, f, a, 2.5), R(TECH, r, f + 2.5, a, bk - 2.5)], up])
            elif a >= 2.9:
                put("loft2", [g + [R(BATH, 0, f, a, 2.5), R(TECH, 0, f + 2.5, a, bk - 2.5), R(BED, r, f, a, bk)], up])
        else:
            for bk in (3.0, 3.4, 3.8):
                f = D - bk
                if f < 3.0:
                    continue
                for bath in (2.2, 2.5, 2.8):
                    b = W - bath - hw
                    if beds and b >= 2.8:
                        put("one", [[R(OPEN, 0, 0, W, f), R(BATH, 0, f, bath, bk), R(HALL, bath, f, hw, bk), R(BED, bath + hw, f, b, bk)]])
                    elif not beds:
                        put("zero", [[R(OPEN, 0, 0, W, f), R(BATH, 0, f, bath, bk), R(HALL, bath, f, hw, bk), R(TECH, bath + hw, f, b, bk)]])
    return _top(found, top)


def narrow(w, D, floors=2):
    """Нарийн нэгж (6-8.4 м өргөн, хажуу талууд нь хөрш): зүүн зурваст танхим, шат; баруунд гал тогоо урд, зочны өрөө ар талд. [[өрөөнүүд] давхраар], хувилбарууд."""
    R = lambda n, x, y, ww, d: dict(name=n, x=round(x, 2), y=round(y, 2), w=round(ww, 2), d=round(d, 2))
    out = []
    for s in (2.5, 2.6):
        for st in (4.3, 4.5):
            h, b = D - st, w - s
            for wc in (1.5, 1.7):
                f = round(h - 1.25 - wc, 2)
                if f < 2.9 or b < 3.3:
                    continue
                low = [R(HALL, 0, 0, s, h), R("Шат", 0, h, s, st), R(KIT, s, 0, b, f), R(WC, s, f, 1.7, wc), R(TECH, s + 1.7, f, b - 1.7, wc), R(LIVE, s, f + wc, b, D - f - wc)]
                for bt in (2.3, 2.6):
                    ups = []
                    for cl in (1.6, 1.4, 0.0):
                        fb = round(h - 1.25 - cl, 2)
                        fb = min(fb, 4.6)
                        if fb < bt + 1.25 or (cl and D - fb - cl < 3):
                            continue
                        up = [R(BATH, 0, 0, s, bt), R("Коридор", 0, bt, s, h - bt), R("Шат", 0, h, s, st), R(BED, s, 0, b, fb)]
                        if cl:
                            up.append(R(STORE, s, fb, b, cl))
                        ups.append(up + [R(MASTER, s, fb + cl, b, D - fb - cl)])
                    for up in ups:
                        out.append([low] + [up] + [[dict(r, name={MASTER: BED, BED: "Гэр бүлийн өрөө"}.get(r["name"], r["name"])) for r in up]] * (floors - 2))
    return out


def narrow_garage(w, D):
    """Гаражтай нарийн нэгж, 3 давхар: доор танхим, гараж, ажлын өрөө; 2-р давхарт гал тогоо, зочны өрөө; дээр унтлагын."""
    R = lambda n, x, y, ww, d: dict(name=n, x=round(x, 2), y=round(y, 2), w=round(ww, 2), d=round(d, 2))
    out = []
    for s in (2.5, 2.6):
        h, b, g = D - 4.4, w - s, 5.9
        if b < 3.9 or h - g < 1.2:
            continue
        lows = [[R(HALL, 0, 0, s, h), R("Шат", 0, h, s, 4.4), R(GARAGE, s, 0, b, g), R("Ажлын өрөө", s, g, b, D - g)]]
        if h - g - 1.6 >= 1.2:
            lows.insert(0, lows[0][:3] + [R(WC, s, g, 1.7, 1.6), R(TECH, s + 1.7, g, b - 1.7, 1.6), R("Ажлын өрөө", s, g + 1.6, b, D - g - 1.6)])
        for f in (round(h - 1.3, 2), round(h - 1.8, 2)):
            day = [R(WC, 0, 0, s, 2.0), R("Коридор", 0, 2.0, s, h - 2.0), R("Шат", 0, h, s, 4.4), R("Гал тогоо", s, 0, b, f), R(LIVE, s, f, b, D - f)]
            for low in lows:
                for one in narrow(w, D, 2):
                    if abs(one[1][2]["w"] - s) < 0.01 and abs(one[1][2]["d"] - 4.3) > 0.1:
                        up = [dict(r, y=h, d=4.4) if r["name"] == "Шат" else dict(r, d=round(h - r["y"], 2)) if r["name"] == "Коридор" else r for r in one[1]]
                        out.append([low, day, up])
    return out[:18]


def rowed(W, D, units=2, floors=2, beds=3, storey=3.0, top=3, garage=0):
    """Хос айл (units = 2), таунхаус: айл бүр урд талдаа өөрийн орох хаалгатай, хооронд нь дундын хана. Хос айлд хоёр тал толин тусгал."""
    u, form = round(W / units, 2), "twin" if units == 2 else "town"
    party = [round(u * k, 2) for k in range(1, units)]
    singles = []
    if units == 2 and u - N._garage_w(garage) >= 8.5 and D <= 13:
        if floors == 1:
            low = set()
            for sm in (0, 1, 2):
                low |= N._programs(1, min(beds, 3), False, garage, sm)[0]
            progs = [low]
        else:
            down = 1 if beds >= 4 else 0
            progs = [N._programs(2, 4 if down else 3, False, garage, 1 if u - N._garage_w(garage) < 11 or D < 10 else 0)[0]] + [_night(max(1, beds - down))] * (floors - 1)
        singles = [[lv["rooms"] for lv in p["levels"]] for p, _ in engine(u, D, progs, None, storey, top=4, stairs=floors > 1, skip=("right",), keep=5, garage=garage)]
    elif garage and floors > 2:
        singles = narrow_garage(u, D)
    elif floors > 1 and not garage:
        singles = narrow(u, D, floors)
    found = {}
    for n, one in enumerate(singles):
        levels = []
        for rooms in one:
            clean = [{k: r[k] for k in ("name", "x", "y", "w", "d")} for r in rooms]
            row = []
            for k in range(units):
                part = _mirror(clean, u) if k % 2 else clean
                row += [dict(r, x=round(r["x"] + u * k, 2)) for r in part]
            levels.append(row)
        plan = _plan(round(u * units, 2), D, levels, form, storey, "gable", party=party)
        N._keep(found, _finish(plan), n // (1 if len(singles) < 6 else 4))
    return _top(found, top)


def duplex(W, D, beds=3, pent=False, storey=3.0, top=3):
    """2 түвшний кондо: доор өдрийн хэсэг, дээр унтлагын; орц ар талын нийтийн коридороос. Пентхаус: дээд давхарт, 3 талдаа цонхтой, том террастай."""
    hall = HALL
    low = set()
    for a in ((LIVE, KIT), (OPEN,), (LIVE, "Хоолны өрөө", KIT), (OPEN, "Ажлын өрөө"), (LIVE, KIT, "Ажлын өрөө")):
        for b in ((hall, WC), (hall, WC, STORE), (hall, WC + "+Агуулах"), (hall, WC, "Хувцасны өрөө")):
            low.add((a, b))
    names = (MASTER,) + (BED,) * (beds - 1)
    up = set()
    for w in ((BATH,), (BATH, STORE), (BATH, "Хувцасны өрөө"), (BATH, "Хувцасны өрөө", STORE), (BATH, OWN_WC, STORE)):
        up.add((names, w))
        up.add((names + ("Гэр бүлийн өрөө",), w))
    if pent:
        for k in range(1, len(names)):
            up.add((names[:k] + ("Гэр бүлийн өрөө",), (BATH,) + names[k:]))
            up.add((names[:k], (BATH, STORE) + names[k:]))
    blind = ["back"] if pent else ["back", "left", "right"]
    items = engine(W, D, [low, up], "pent" if pent else "duplex", storey, "flat", top + 2, skip=tuple(blind), door="back", keep=5, blind=blind, purpose="apartment")
    if pent:
        items = [(_terrace(p), q) for p, q in items]
    return items[:top]


OWN_WC = "Ариун цэврийн өрөө"


def _terrace(plan):
    """Пентхаусын террас: урд талдаа бүтэн өргөнөөр, зочны өрөөнөөс гарна."""
    p = P.normalize(plan)
    lv = p["levels"][0]
    r = next((q for q in lv["rooms"] if N._living(q["name"])), None)
    if not r:
        return plan
    a, b = max(r["x"] + 0.25, 0.7), min(r["x"] + r["w"] - 0.25, p["w"] - 0.7)
    ops = [o for o in lv["openings"] if not (o["side"] == "front" and a - 0.3 <= o["pos"] + o["width"] / 2 <= b + 0.3)]
    free = b - a - 1.45                                   # хаалганаас цааш бүх хэсэгт өргөн цонх эгнүүлнэ
    n = max(1, math.ceil((free + 0.45) / 2.85))
    w = math.floor(((free + 0.45) / n - 0.45) * 100) / 100
    ops += [{"type": "door", "side": "front", "pos": round(a, 2), "width": 1.0}] + (
        [{"type": "window", "side": "front", "pos": round(a + 1.45 + i * (w + 0.45), 2), "width": w} for i in range(n)] if w >= 0.8 else [])
    q = P.normalize(dict(p, levels=[dict(lv, openings=ops)] + p["levels"][1:], decks=[{"kind": "terrace", "li": 0, "side": "front", "pos": 0, "width": min(12.0, p["w"]), "depth": 3.0}]))
    return q if N._drawn(q) is not None else plan


# ---------- Хүсэлтээс ----------
DEFAULT = {"mansard": lambda b, f: N.default_size(2, b), "cabin": lambda b, f: {0: (6.5, 5.0), 1: (8.0, 6.8)}.get(b, (9.0, 8.0)), "aframe": lambda b, f: (9.0, 9.5) if b <= 1 else (10.5, 10.5),
           "twin": lambda b, f: (18.0, 9.5) if f > 1 else (22.0, 10.0), "ell": lambda b, f: (14.0, 13.0), "villa": lambda b, f: (16.4, 12.6), "u": lambda b, f: (19.0, 13.0), "three": lambda b, f: (11.5, 9.5), "base": lambda b, f: (13.0, 10.0) if f == 1 else (11.5, 9.5),
           "duplex": lambda b, f: (9.0 if b <= 2 else 10.5, 9.0), "pent": lambda b, f: (14.0, 10.0)}
LIMIT = {"mansard": "мансардтай байшин урт 8.5-24 м, богино 8-13 м", "cabin": "зуслангийн байшин 4.5-12 x 4.2-9 м, 0-2 унтлагын өрөө", "aframe": "A-frame 6-11 м өргөн, 6.5-14 м урт", "twin": "хос айл нийт урт 12-26 м, гүн 8-13 м",
         "town": "таунхаус 3-6 айл, айл бүр 6-8.4 м өргөн, 10-13 м гүн, 2-3 давхар", "ell": "Г хэлбэр 12-22 x 10.6-18 м", "villa": "вилла урт 13-20 м, гүн 11.5-14 м, 2 давхар, 3-6 унтлагын өрөө", "u": "П хэлбэр 16-26 x 10.6-18 м", "three": "3 давхар байшин урт 9.5-20 м, богино 8-13 м",
         "base": "зоорьтой байшин урт 9.5-20 м, богино 8-13 м", "duplex": "2 түвшний кондо цонхтой тал 7-14 м, гүн 7.5-12 м", "pent": "пентхаус 9-20 x 8-13 м"}
MN = dict(FM.MN, three="3 давхар байшин", base="Зоорьтой байшин")


def _default(k, beds, floors, garage=0):
    """Хэмжээ хэлээгүй үеийн (урт, өргөн); гаражтай бол түүний өргөн, гүнийг нэмнэ."""
    w, d = DEFAULT[k](beds, floors)
    if not garage:
        return w, d
    gw = N._garage_w(garage)
    return {"villa": (w, d), "twin": (w + 2 * gw, max(d, 10.0)), "ell": (w + (2.4 if garage > 1 else 0), 14.0), "u": (w + (2.4 if garage > 1 else 0), 14.0)}.get(k, (w + gw, d))


def start(text, size=None, floors=None, beds=None, storey=3.0, roof="gable", garage=0):
    """Төрөл хэлсэн хүсэлт → {"kind", "items": [(план, оноо)], "notes": [хэлэх зүйл], "size"}; энэ модулийн төрөл биш бол None.
    size: хэлсэн (урт, өргөн); floors, beds: хэлсэн бол тоо, үгүй бол None."""
    q = request(text)
    if not q:
        return None
    k, notes, said = q["kind"], [], floors
    beds0 = beds
    if k == "town" or k == "twin" and (q["units"] or 2) > 2:
        k = "town"
        n = q["units"] or 4
        units = max(3, min(6, n))
        if units != n:
            notes.append(f"Таунхаусыг 3-6 айлаар зурдаг тул {units} айлаар зурлаа.")
        floors = max(2, min(3, floors or 2))
        if garage and floors < 3:
            floors = 3
            notes.append("Гаражтай таунхаус нарийн тул доод давхрыг гараж, танхим эзэлнэ. Иймээс 3 давхар зурлаа.")
        if garage > 1:
            garage = 1
            notes.append("Таунхаусын айл бүрд 1 машины гараж багтана.")
        w, d = size or (units * (6.8 if garage else 6.6), 12.6 if garage else 11.5)
        items = rowed(max(w, d), min(w, d), units, floors, beds or 3, storey, garage=garage)
        size_ = (max(w, d), min(w, d))
    else:
        floors = {"mansard": max(1, min(2, floors or 1)), "cabin": 1, "aframe": 1, "three": 3, "duplex": 2, "pent": 2, "villa": 2}.get(k, max(1, min({"twin": 3}.get(k, 2), floors or (2 if k == "twin" else 1))))
        beds = beds if beds is not None else {"cabin": 1, "aframe": 1, "ell": 3, "u": 4, "three": 5, "duplex": 3, "pent": 3, "villa": 5 if not size or max(size) >= 16.3 else 4}.get(k, 3)
        if k == "cabin" and size and beds0 is None:
            beds = 0 if size[0] * size[1] < 32 else 1 if size[0] * size[1] < 50 else 2
        if k == "villa" and not garage and not re.search(r"(garaj|garage|гараж)\w*\s*(gui|гүй|bai?hgui)|garajgui|гаражгүй", text.lower()):
            garage = 2 if not size or max(size) >= 15.9 else 1
            notes.append(f"Вилланд {garage} машины гараж оруулсан. Хэрэггүй бол \"garajgui\" гэж нэмж бичээрэй.")
        garage = min(garage, 2)
        if garage and k in ("cabin", "aframe", "duplex", "pent"):
            if k in ("cabin", "aframe"):
                notes.append(f"{MN[k]}г гаражгүй зурлаа: жижиг суурьт гараж багтахгүй. Машиныг хашаанд, тусдаа саравчинд тавина.")
            garage = 0
        w, d = size or _default(k, beds, floors, garage)
        size_ = (max(w, d), min(w, d)) if k != "aframe" else (min(w, d), max(w, d))
        W, D = size_
        make = {"mansard": lambda b: mansard(W, D, floors, b, storey, garage=garage), "cabin": lambda b: cabin(W, D, min(2, b), storey, roof) or cabin(D, W, min(2, b), storey, roof), "aframe": lambda b: aframe(W, D, b),
                "twin": lambda b: rowed(W, D, 2, floors, b, storey, garage=garage), "ell": lambda b: winged(W, D, False, floors, b, storey, garage=garage), "u": lambda b: winged(W, D, True, floors, b, storey, garage=garage),
                "three": lambda b: three(W, D, b, storey, roof, garage=garage), "base": lambda b: based(W, D, floors, b, storey, roof, garage=garage), "villa": lambda b: villa(W, D, b, storey, garage=garage), "duplex": lambda b: duplex(W, D, max(1, min(4, b))), "pent": lambda b: duplex(W, D, max(1, min(5, b)), True)}[k]
        items = make(beds)
        if not items and beds0 is None:            # өрөөний тоог JARVIS сонгосон: өөрөөр үзнэ
            for b in [b for b in (beds - 1, beds + 1, beds - 2) if b >= 1]:
                items = make(b)
                if items:
                    break
        if garage and k == "base":
            notes.append("Зоорь гаражийн доор ч үргэлжилнэ: гаражийн доорх хучилтыг машины ачаанд инженер тооцно.")
        if k == "mansard":
            notes.append(f"Мансардыг {floors} бүтэн давхрын дээр нэмсэн: хажуу хана {FM.KNEE:g} м, доод налуу {FM.STEEP:.0f}°, хавтгай тааз 2.7 м.")
        elif said and said != floors and k not in ("three",):
            notes.append(f"{MN[k]}г {floors} {'түвшинтэй' if k in ('duplex', 'pent') else 'давхар'} зурлаа.")
    if k in ("duplex", "pent"):
        notes.append("Барилгын зураг байхгүй тул орцыг ар талын нийтийн коридороос гэж үзлээ. Лифт, гарцын шат, коридор, айлын " + ("2 зогсоолыг" if k == "pent" else "зогсоолыг") + " санал болгож тусдаа хуудсанд зурна, доод давхрууд энэ зурагт ороогүй" + (", гадна рендерт пентхаус газар дээр тусдаа харагдана." if k == "pent" else "."))
    if q["base"] and k != "base":
        notes.append(f"{MN[k]}нд зоорийг хараахан хамт зурдаггүй тул зоорьгүй зурлаа.")
    if not items:
        fit = {"town": (27.2, 12.6) if garage else (26.4, 11.5)}.get(k) or _default(k, beds or 3, floors, garage)
        notes.append(f"Энэ хэмжээ, өрөөнд шаардлага хангасан план олдсонгүй. Боломжтой хэмжээ: {LIMIT[k]}. Жишээ нь {fit[0]:g}x{fit[1]:g} м.")
    return {"kind": k, "items": items, "notes": notes, "size": size_, "beds": beds, "floors": floors}
