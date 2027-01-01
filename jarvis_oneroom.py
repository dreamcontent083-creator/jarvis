"""JARVIS: "өрөө" гэсэн командыг байшин биш, НЭГ ӨРӨӨ гэж ойлгоно.

"8*6 hemjeetei oroond gal togoo zochnii oroo 2 negdsen baidlaar zur", "5x4 untlagiin oroo zur, zuun tald tsonhtoi". Хэмжээ нь ДОТОР хэмжээ,
цонх нь нэг гадна хананд (ард); өрөө үргэлж өөр өрөөтэй залгадаг тул хаалга нь нимгэн дотор хананд. Өөр талыг зөвхөн хэлсэн үед. Байшин гэж хэлсэн, эсвэл хэд хэдэн өрөө тоолсон бол энэ модуль хамаарахгүй.
"""
import math
import re

import jarvis_furnedit as FE

HEALTH = [
    ("draw", "Гал тогоо, зочны өрөө нэг өрөөнд", "autocad deer 8*6 hemjeetei oroond gal togoo zochnii oroo 2 negdsen baidlaar zur", {"rooms": ["Зочны өрөө, гал тогоо"], "plan": "solo", "sheets": 8}),
    ("draw", "Нэг унтлагын өрөө", "autocad deer 5x4 untlagiin oroo zur", {"rooms": ["Унтлагын өрөө"], "plan": "solo", "sheets": 8}),
    ("draw", "Өрөөний ханыг гадна болгох", "zuun hana gadna hana, zuun tald tsonhtoi", {"after": "autocad deer 5x4 untlagiin oroo zur", "changed": "adj", "sheets": 8}),
]
OPEN = "Зочны өрөө, гал тогоо"
# (нэр, үгс, хэмжээ хэлээгүй үеийн дотор хэмжээ)
KINDS = (("Гал тогоо", r"гал\s*тогоо|gal\s*togo", (4, 3.5)), ("Зочны өрөө", r"зочн|zochn|living", (6, 4.5)), ("Хүүхдийн өрөө", r"хуухд|huuhd|huuhed", (4, 3.5)),
         ("Мастер унтлагын өрөө", r"мастер|master", (5, 4)), ("Унтлагын өрөө", r"унтла|untla", (4.5, 4)), ("Угаалгын өрөө", r"угаал|ugaal", (2.7, 2.3)),
         ("Ариун цэврийн өрөө", r"ариун|ariun|жорлон|jorlon", (2, 1.5)), ("Хоолны өрөө", r"хоолн|hooln", (4.5, 4)),
         ("Хувцасны өрөө", r"хувцас|huvtsas|huwtsas", (3, 2.4)), ("Ажлын өрөө", r"(?:ажлын|ajliin|ajlyn)\s+(?:оро|oro|uru|uro)|кабинет|kabinet", (4, 3.5)))
HOUSE = re.compile(r"байшин|baishin|bayshin|house|хаус|haus|давхар|da[vw]har|(?<!\w)(?:байр|bair)(?!л|l|ш|sh)|кондо|kondo|condo|вилл|vill|сууц|suuts|suuc|(?<!\w)(?:айл|ail|ger|гэр)(?!\w)|гараж|garaj|"
                   r"студи|studi|оффис|offi|ofis|дэлгуур|delguur|салон|salon|спа(?!\w)|(?<!\w)spa(?!\w)|массаж|masaj|massaj|бар(?!\w)|(?<!\w)bar(?!\w)|кафе|cafe|kafe|кофе|kofe|ресторан|restoran|лаунж|launj|"
                   r"коридор|koridor|уудний|uudnii|шат(?!\w)|(?<!\w)shat|мансард|mansard|хурлын|hurliin|тоглоом|game|geim|гейм|сургууль|surguul|эмнэлэг|emneleg|буудал|buudal|ажилч|ajilch")
ROOM = re.compile(r"(?<!\w)(?:оро[оe]|орон[дыи]|oroo|uruu|uroo|oruu|urou|room)")
MANY = re.compile(r"(?<!\w)(?:[2-9]|\d\d|хоёр|хоер|hoyor|гурван?|gurvan?|дорвон|dorvon|durvun|таван|tavan)\s*(?:-?\s*(?:ш|sh)\s+)?(?:\w+iin\s+|\w+ын\s+|\w+ийн\s+)?(?:оро|oro(?!l)|uru|uro|унтла|untla|угаал|ugaal)|(?:оро|oro|uru|uro)\w*(?:tai|tei|toi|тай|тэй|той)(?!\w)")
SIZE = re.compile(r"(?i)(\d+(?:[.,]\d+)?)\s*(mm|мм|cm|sm|см|m|м)?\s*[xх×*]\s*(\d+(?:[.,]\d+)?)\s*(mm|мм|cm|sm|см|m|м)?(?!\w)")
AREA = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:м2|m2|м²|m²|mkv|мкв|m\.kv|квадрат|kvadrat)")
NAMES = r"(?:tsonh|conh|цонх)"


PAIR = re.compile(r"(\d+(?:[.,]\d+)?)\s*(mm|мм|cm|sm|см|m|м)?(?:etr\w*|етр\w*)?\s*(?:-?(?:iin|ийн|ын)\s+)?(?:urt\w*|урт\w*|на|na|by|-)?\s*,?\s+(\d+(?:[.,]\d+)?)\s*(mm|мм|cm|sm|см|m|м)?(?:etr\w*|етр\w*)?(?=\s+(?:urg\w*|org\w*|орг\w*|ург\w*))"
                  r"|(?:urt|урт)\w*\s+(?:n\s+|ni\s+|нь\s+)?(\d+(?:[.,]\d+)?)\D{0,25}?(?:urg|org|орг|ург)\w*\s+(?:n\s+|ni\s+|нь\s+)?(\d+(?:[.,]\d+)?)"
                  r"|(\d+(?:[.,]\d+)?)\s*(?:m|м|metr\w*|метр\w*)\s*,?\s*(\d+(?:[.,]\d+)?)\s*(?:m|м|metr\w*|метр\w*)(?!\w)|(\d+(?:[.,]\d+)?)\s+(?:на|na)\s+(\d+(?:[.,]\d+)?)")
VERB = re.compile(r"(?<!\w)(?:zur|зур|garga|гарга|hiij|хииж|hii(?!deg)|хии(?!дэг)|interior|интерьер|plan|план|zohio|зохио)")
NOT = re.compile(r"(?<!\w)(?:hereg?gui|hergui|хэрэг?гуй|baihgui|байхгуй|bish|биш|(?!tsonh|conh|цонх|haalga|хаалга)\w{3,}(?:gui|гуй|gvi))(?!\w)")
DROP1 = re.compile(r"(?:\w+(?:iin|yn|ийн|ын|ний|nii)\s+)?(?!tsonh|conh|цонх|haalga|хаалга)\w{3,}(?:gui|гуй|gvi)(?!\w)")


BARE = re.compile(r"(?<!\w)(?:hereg?gui|hergui|хэрэг?гуй|baihgui|байхгуй|bish|биш)(?!\w)")
SIDE_ROOMS = ("Угаалгын өрөө", "Ариун цэврийн өрөө", "Хувцасны өрөө")


def _wanted(t):
    """Хэрэггүй гэсэн өрөөг хасна: "8x6 oroo zur, ugaalga, aguulah hereggui" нь угаалгын өрөө биш."""
    parts = re.split(r"[,;]|(?<!\d)\.|\.(?!\d)", t)
    k = next((i for i, p in enumerate(parts) if NOT.search(p)), None)
    while k is not None:
        i = k
        while i >= 0 and i and not (VERB.search(parts[i]) or re.search(r"\d", parts[i])):
            i -= 1
        if i == k and BARE.search(parts[i]):       # нэг мөрөнд: "8x6 oroo ugaalga aguulah hereggui zur"
            m = BARE.search(parts[i])
            at = [q.start() for q in re.finditer(r"(?<!\w)(?:" + "|".join([rx for n, rx, _ in KINDS if n in SIDE_ROOMS] + [r"агуул|aguul"]) + ")", parts[i][:m.start()])] or \
                 [q.start() for _, rx, _ in KINDS for q in re.finditer(r"(?<!\w)(?:" + rx + ")", parts[i][:m.start()])][-1:] or [m.start()]
            parts[i] = parts[i][:at[0]] + " " + parts[i][m.end():]
        parts = parts[:i] + [DROP1.sub(" ", parts[i]) if i == k else parts[i]] + parts[k + 1:]
        if i == k and NOT.search(parts[i]):
            parts[i] = NOT.sub(" ", parts[i])
        k = next((i for i, p in enumerate(parts) if NOT.search(p)), None)
    return ", ".join(parts)


def _size(t):
    m = SIZE.search(t)
    if not m:
        q = PAIR.search(t)
        if q:
            m = SIZE.search("x".join([x for x in q.groups() if x and x[0].isdigit()][:2]))
    if m:
        a, b, u = float(m[1].replace(",", ".")), float(m[3].replace(",", ".")), m[4] or m[2] or ""
        k = 1000 if u in ("mm", "мм") or not u and min(a, b) >= 500 else 100 if u in ("cm", "sm", "см") or not u and min(a, b) >= 100 else 1
        return round(a / k, 3), round(b / k, 3)
    m = AREA.search(t)
    if m:
        q = float(m[1].replace(",", "."))
        w = round(math.sqrt(q * 1.25), 1)
        return w, round(q / w, 1)
    return None


# Талын тухай хэлсэн зүйл: "zuun tald tsonhtoi, baruun tald n oor oroo, haalga urd tald"
OUT, ADJ = r"gadna|gadaa|гадна|гадаа", (r"(?:oor|uur|оор|hajuu\w*|хажуу\w*|nogoo|ногоо)\s+(?:oroo|uruu|uroo|oruu|оро)\w*|zergel\w*|зэргэл\w*|koridor\w*|коридор\w*|"
                                        r"(?:zalga|залга)\w*|(?:dotor|дотор)\s+(?:han|хан)\w*")
MARK = re.compile(r"(?<!\w)(?:" + "|".join(f"(?P<{k}>{v.pattern if hasattr(v, 'pattern') else v})" for k, v in (
    ("left", r"zuun|зуун"), ("right", r"baruun|баруун"), ("front", r"urd|урд|omno|umnu|омно|dood|доод"), ("back", r"hoid|hoit|хойд|хойт|deed|дээд|ard|ар(?=д|ын|\s+(?:тал|хан))|ar(?=iin|yn|\s+(?:tal|han))"),
    ("window", NAMES), ("door", r"haalg|хаалг"), ("adj", ADJ), ("out", OUT))) + r")\w*")
GUI = re.compile(r"gui|гуй|gvi")
EVERY = re.compile(r"(?:buh|bvh|бух|4|dorvon|дорвон)\s+(?:tal|тал|han|хан)\w*\s+(?:\w+\s+)?" + NAMES + r"(?!\w*(?:gui|гуй|gvi))")
PICK = ("back", "left", "right", "front")           # цонхны талыг хэлээгүй үед
DOOR = ("front", "right", "left", "back")


def _said(t):
    """{"window", "blank", "door", "adj", "out": [талууд]}: талыг дараагийн нь үгтэй, "tsonh n zuun tald" гэвэл өмнөх үгтэй нь холбоно."""
    got = {"window": [], "blank": [], "door": [], "adj": [], "out": []}
    for part in re.split(r"[,;.]|(?<!\w)(?:bogood|богоод)(?!\w)", t):
        marks = [(m.lastgroup, m[0]) for m in MARK.finditer(part)]
        words = [k for k, (g, _) in enumerate(marks) if g in ("window", "door", "adj", "out")]
        for k, (g, _) in enumerate(marks):
            if g not in DOOR or not words:
                continue
            on = next((i for i in words if i > k), None) if words[0] > next(i for i, q in enumerate(marks) if q[0] in DOOR) else None
            g2, w = marks[on if on is not None else max((i for i in words if i < k), default=words[0])]
            got["blank" if g2 == "window" and GUI.search(w) else g2].append(g)
    if EVERY.search(t):
        got["window"] = list(DOOR)
    return {k: list(dict.fromkeys(v)) for k, v in got.items()}


def _clear(t):
    """Зэргэлдээ өрөө, гадна талын тухай хэсгийг хасна: "baruun tald n koridor" нь байшингийн коридор биш."""
    def keep(part):
        groups = {m.lastgroup for m in MARK.finditer(part)}
        return not (groups & {"adj"} and groups & set(DOOR))
    return ",".join(p for p in re.split(r"[,;]", t) if keep(p))


def _layout(t):
    """Аль хананд цонх, хаалга, аль нь өөр өрөөтэй залгаа вэ. Хаалга үргэлж зэргэлдээ өрөө, коридор руу гарна."""
    q = _said(t)
    bare = any(GUI.search(m[0]) for m in re.finditer(NAMES + r"\w*", t)) and not q["blank"]
    wins = [] if bare else [s for s in q["window"] if s not in q["adj"] + q["blank"]]
    door = (q["door"] or [s for s in q["adj"]] or [s for s in DOOR if s not in wins + q["out"]] or [s for s in DOOR if s not in q["out"]] or DOOR)[0]
    if not wins and not bare:
        free = [s for s in PICK if s != door and s not in q["adj"] + q["blank"]]
        wins = ([s for s in free if s in q["out"]] or free)[:1]
    wins = [s for s in wins if s != door]
    adj = [s for s in DOOR if s == door or s not in wins + q["out"]]
    return {"windows": wins, "door": door, "adj": adj, "picked": not (q["window"] or q["adj"] or q["out"])}


def request(text):
    """{"name", "w", "d", "sized", "windows", "door", "adj", "picked"} эсвэл None. Нэргүй өрөө бол name нь "Өрөө"."""
    t = _wanted(FE._fold(text))
    size, full = _size(t), AREA.sub(" ", PAIR.sub(" ", SIZE.sub(" ", t)))
    rest = re.sub(r"(?<!\w)(?:baishin|bayshin|байшин|bair|байр)(?:g?iin|гийн|nii|ны)\s+(?=(?:\w+\s+)?(?:" + "|".join(rx for _, rx, _ in KINDS) + "))", "", _clear(full))
    if HOUSE.search(rest) or MANY.search(rest):
        return None
    kinds = [(n, q) for n, rx, q in KINDS if re.search(r"(?<!\w)(?:" + rx + ")", rest)]
    names = [n for n, _ in kinds]
    if names == ["Хүүхдийн өрөө", "Унтлагын өрөө"] or names == ["Мастер унтлагын өрөө", "Унтлагын өрөө"]:
        kinds = kinds[:1]
    if len(names) > 1 and not set(names) - {"Гал тогоо", "Зочны өрөө", "Хоолны өрөө"}:      # нэгдсэн нэг том өрөө
        name = OPEN if {"Гал тогоо", "Зочны өрөө"} <= set(names) else "Гал тогоо, хоолны өрөө" if "Гал тогоо" in names else "Зочны өрөө"
        usual = (7, 5)
    elif len(kinds) == 1:
        name, usual = kinds[0]
    elif not kinds and ROOM.search(rest) and (size or VERB.search(rest)):
        name, usual = "Өрөө", (5, 4)
    else:
        return None
    w, d = size or usual
    if not (1.2 <= min(w, d) and max(w, d) <= 30):
        return None
    return {"name": name, "w": w, "d": d, "sized": bool(size), **_layout(full)}


def _small(name):
    return name in SIDE_ROOMS


def _door(name, w, d, side):
    L, dw = w if side in ("front", "back") else d, 0.8 if _small(name) else 0.9
    at = (L - dw) / 2 if L >= 6 and name == OPEN else 0.3
    return {"type": "door", "side": side, "at": round(min(at, (L - dw) / 2), 3), "w": dw, "h": 2.1}


def _wins(name, w, d, side, share):
    """Нэг ханын цонхнууд: нийт талбай нь шалны 1/8-аас багагүй (share талд хуваана)."""
    L, wet = w if side in ("front", "back") else d, _small(name)
    free = L - 0.6
    total = 0.6 if wet else max(1.0, w * d / 8 / 1.5 * 1.05 / share)
    n = max(1, math.ceil(total / 2.4))
    n = n if free >= n * 0.9 + (n - 1) * 0.3 else 1
    one = round(min(2.4, total / n, (free - 0.3 * (n - 1)) / n), 1)
    if one < 0.5:
        return []
    gap = (free - n * one) / (n + 1)
    return [{"type": "window", "side": side, "at": round(0.3 + gap + k * (one + gap), 3), "w": one, "h": 0.6 if wet else 1.5, "sill": 1.6 if wet else 0.9} for k in range(n)]


def build(want):
    """Дотор хэмжээ нь яг хэлснээр: цонхтой гадна хана зузаан, өөр өрөөтэй залгаа хана нимгэн (plan["adj"]); jarvis_myroom-той адил "solo"."""
    import jarvis_myroom as MR
    name, w, d = want["name"], want["w"], want["d"]
    ops = [_door(name, w, d, want["door"])] + [o for s in want["windows"] for o in _wins(name, w, d, s, len(want["windows"]))]
    return MR.build({"name": name, "w": w, "d": d, "h": 2.7, "openings": ops, "adj": want["adj"]})


def _thick(plan, side):
    import jarvis_acadpro as PR
    return PR.side_t(plan, side) / 1000


def inner(plan):
    return round(plan["w"] - _thick(plan, "left") - _thick(plan, "right"), 2), round(plan["d"] - _thick(plan, "front") - _thick(plan, "back"), 2)


def only(new, old, text):
    """AI-ийн засвар хэлээгүй өрөө (угаалга, агуулах) нэмсэн бол хасна. Хэрэглэгч шинэ өрөө нэрлэсэн бол тэр нь л үлдэнэ."""
    rooms, t = new["levels"][0]["rooms"], _wanted(FE._fold(text))
    mine = {r["name"] for r in old["levels"][0]["rooms"]}
    asked = [] if FE.DROP.search(t) else [n for n, rx, _ in KINDS if re.search(r"(?<!\w)(?:" + rx + ")", t)] + (["Агуулах"] if re.search(r"агуулах|aguulah", t) and not FE.DROP.search(t) else [])
    fold = lambda s: FE._fold(s)
    named = lambda r: r["name"] in mine or any(fold(n)[:5] in fold(r["name"]) for n in asked)
    if len(new["levels"]) == 1 and len(rooms) <= len(mine) + len(asked) and all(map(named, rooms)) and {r["name"] for r in rooms} & mine:
        return new
    base = old["levels"][0]
    full = [dict(base["rooms"][0], x=0, y=0, w=new["w"], d=new["d"])] if len(base["rooms"]) == 1 else base["rooms"]
    if len(base["rooms"]) > 1:
        new = dict(new, w=old["w"], d=old["d"])
    return dict(new, floors=1, levels=[dict(new["levels"][0], rooms=full)])


def _names(plan):
    return " + ".join(r["name"] for r in plan["levels"][0]["rooms"])


def title(plan):
    """Штамп, хариунд бичих нэр."""
    w, d = inner(plan)
    return f"{_names(plan)} {w:g}x{d:g} м"


def line(plan):
    w, d = inner(plan)
    return f"{'Нэг өрөө' if len(plan['levels'][0]['rooms']) == 1 else 'Өрөөнүүд'}: {_names(plan)}, дотор хэмжээ {w:g}×{d:g} м ({w * d:.0f} м²)"


def _sides(plan, typ):
    return [s for s in DOOR if any(o["side"] == s and (o["type"] == "door") == (typ == "door") for o in plan["levels"][0]["openings"])]


def walls(plan):
    """Аль хана өөр өрөөтэй залгаа, цонх хаана байгааг хэлэх өгүүлбэр."""
    from jarvis_plan import SIDE_MN
    say = lambda ss: ", ".join(SIDE_MN[s] for s in ss)
    door, wins, adj = _sides(plan, "door"), _sides(plan, "window"), [s for s in DOOR if s in plan.get("adj", ())]
    rest = [s for s in adj if s not in door]
    out = f"Хаалга {say(door)} хананд: зэргэлдээ өрөө, коридор руу гарна." if door else ""
    out += f" {say(rest).capitalize()} хана мөн өөр өрөөтэй залгаа, нимгэн." if rest else ""
    return (out + (f" Цонх зөвхөн {say(wins)} (гадна) хананд." if wins else " Цонхгүй.")).strip()


def hint(plan):
    """Сонголтыг богино мессежээр өөрчлөх жишээ."""
    side = next((s for s in ("left", "right", "back", "front") if s in plan.get("adj", ()) and s not in _sides(plan, "door")), None)
    word = {"left": "zuun", "right": "baruun", "back": "hoid", "front": "urd"}
    return f"Өөр бол \"{word[side]} hana gadna hana\" эсвэл \"{word[side]} tald tsonh nem\" гэж бичээрэй." if side else "Өөр бол \"zuun tald oor oroo baigaa\" гэж бичээрэй."


def _reshape(plan, w, d, door, wins, adj, fresh=False):
    """Дотор хэмжээг хадгалж ханын зузаан, цонх, хаалгыг солино; хөндөөгүй талын цонх, хаалга байрандаа. fresh: бүгдийг шинээр байрлуулна."""
    import jarvis_myroom as MR
    lv = plan["levels"][0]
    name, ops = lv["rooms"][0]["name"], []
    for s in DOOR:
        lo = _thick(plan, "left" if s in ("front", "back") else "front")
        for typ, on in (("door", s == door), ("window", s in wins)):
            old = [dict(o, at=round(o["pos"] - lo, 3), w=o["width"]) for o in lv["openings"] if o["side"] == s and o["type"] == typ]
            if on and old and not fresh:
                ops += [dict(type=typ, side=s, at=o["at"], w=o["w"], h=o.get("height", 2.1 if typ == "door" else 1.5), sill=o.get("sill", 0.9)) for o in old]
            elif on:
                ops += [_door(name, w, d, s)] if typ == "door" else _wins(name, w, d, s, len(wins))
    new = MR.build({"name": name, "w": w, "d": d, "h": plan["storey"] - 0.3, "openings": ops, "adj": adj})
    import jarvis_plan
    return jarvis_plan.normalize(dict({k: v for k, v in plan.items() if k != "blind"}, **{k: new[k] for k in ("w", "d", "adj", "levels")}))


def edit(text, plan):
    """Нэг өрөөний хана, цонх, хаалгыг богино үгээр өөрчилнө (AI хэрэггүй): (шинэ план эсвэл None, хариу). Хамаагүй бол None."""
    if not plan or not plan.get("adj") or not plan.get("solo") or len(plan["levels"][0]["rooms"]) > 1:
        return None
    t = FE._fold(text)
    size, q = _size(t), _said(t)
    w, d = inner(plan)
    door, wins, adj = (_sides(plan, "door") or ["front"])[0], _sides(plan, "window"), list(plan["adj"])
    if size and not AREA.search(SIZE.sub(" ", t)) and not any(q.values()) and not re.search(NAMES + "|haalg|хаалг", t) and not any(re.search(rx, t) for k, (_, _, rx) in FE.ITEMS.items() if k != "bed"):
        if not (1.2 <= min(size) and max(size) <= 30):
            return None
        new = _reshape(plan, *size, door, wins, adj, fresh=True)
        return new, line(new) + "."
    if re.search(r"\d", t) or not any(q.values()):
        return None
    if q["window"] and FE.DROP.search(t):
        q["blank"], q["window"] = q["window"] + q["blank"], []
    move = bool(FE.MOVE.search(t))
    if q["window"] and not move and not (q["adj"] or q["out"] or q["door"]) and all(s in wins for s in q["window"]):
        return None                                   # байгаа цонхны хэмжээ, загвар: өөр засвар
    new_door = q["door"][0] if q["door"] and not FE.DROP.search(t) else door
    shut = [s for s in q["window"] + q["out"] if s == new_door]
    if shut:
        return None, "Хаалгатай хана өөр өрөө, коридор руу гардаг тул тэр ханыг гадна хана болгох, цонх тавих боломжгүй. Эхлээд хаалгыг өөр хананд зөөгөөрэй (жишээ: \"haalgiig baruun hanand zoo\")."
    adj = [s for s in DOOR if s == new_door or s in q["adj"] or s in adj and s not in q["window"] + q["out"]]
    had = list(wins)
    wins = [s for s in DOOR if s not in adj + q["blank"] and (s in q["window"] or s in wins and not (move and q["window"]))]
    moved = had and not wins and not q["blank"]
    if moved:                                         # цонхтой ганц хана өөр өрөөтэй залгаа болсон: цонхыг өөр гадна хананд
        s = next((s for s in PICK if s not in adj), None) or next(s for s in PICK if s != new_door and s not in q["adj"]) if set(q["adj"]) | {new_door} != set(DOOR) else None
        if s:
            wins, adj = [s], [x for x in adj if x != s]
    if (new_door, set(wins), set(adj)) == (door, set(had), set(plan["adj"])):
        return None, "Өрөө аль хэдийн ийм байна. " + walls(plan)
    new = _reshape(plan, w, d, new_door, wins, adj)
    return new, "Заслаа. " + walls(new) + f" Дотор хэмжээ хэвээр: {w:g}×{d:g} м."
