"""JARVIS: захиалагчийн байгаа ГАНЦ өрөөг хэмжээгээр нь засах ("minii zochnii uruu 5.2x3.8, undur 2.7, haalga urd, tsonh ard 1.8x1.5").

1. parse: дотор хэмжээ, таазны өндөр, хаалга, цонхны тал, өргөн, өндөр, булангаас хэдэн метрт байгааг уншина. Хэлээгүйг нь таамаглаж, таамгаа хэлнэ.
2. build: тэр хэмжээгээр нэг өрөөтэй план (plan["solo"]). Тавилга, хана, гэрэл, рендер бүгд JARVIS-ийн бусад зурагтай нэг замаар явна.
3. styles: ижил өрөө, ижил тавилгын байрлал, ижил өнцөг; зөвхөн хэв маяг нь өөр 2-4 хувилбар.
4. board: одоогийн зураг, хэмжээст план, хувилбаруудыг нэг хуудсанд (PNG, PDF).
Хэмжээг ЗӨВХӨН хэрэглэгчийн бичсэнээс авна. Одоогийн зураг нь хуудсанд харьцуулах зориулалттай: зургаас хэмжээ, хэлбэр таамаглахгүй.
"""
import json
import re
import time
from pathlib import Path

import jarvis_arch as AR
import jarvis_plan

HEALTH = [
    ("draw", "Нэг өрөөний интерьер, хүсэлт ба план", "@myroom", {}),
    ("blender", "Нэг өрөө, 3 хувилбар нэг хуудсанд", "minii zochnii uruu 5.2x3.8, undur 2.7, haalga urd, tsonh ard 1.8x1.5, 3 huvilbar turgen", {"files": "png"}),
]

SIDE_MN = {"front": "урд", "back": "ард", "left": "зүүн", "right": "баруун"}
OPPOSITE = {"front": "back", "back": "front", "left": "right", "right": "left"}
# Айлын өрөөнд зохих, өөр хоорондоо тод ялгаатай бүлгүүд: эхний гурав нь цайвар мод, дулаан бараан, өвөрмөц
GROUPS = (("japandi", "scandinavian", "warm_minimal"), ("mid_century", "trend_2026", "luxury_modern"), ("modern_classic", "organic_modern", "soft_loft"), ("trend_2026", "warm_minimal", "mongolian"))
EDGE = 0.1                                    # нүх булангаас дор хаяж, м
MIN, MAX = 1.5, 15.0                          # өрөөний дотор тал, м
DEFAULT_H = 2.7
KINDS = (   # (өрөөний нэр, танигдах үгс). Дарааллаар нь
    ("Хүүхдийн өрөө", r"хүүхд|хуухд|huuhd|huuhed|xuuxd|khuukhd"),
    ("Унтлагын өрөө", r"унтлаг|untlag|мастер|master|bedroom"),
    ("Угаалгын өрөө", r"угаалг|ugaalg|ариун\s*цэв|ariun\s*tsev|ванн|vann|bathroom"),
    ("Ажлын өрөө", r"ажлын\s*(?:өрөө|ороо)|ajliin\s*(?:uruu|oroo|urou|uroo)|кабинет|kabinet"),
    ("Гал тогоо", r"гал\s*тогоо|gal\s*togo|kitchen"),
    ("Зочны өрөө", r"зочн|zochn|зочид|том\s*(?:өрөө|ороо)|tom\s*(?:uruu|oroo)|living"),
)
_OWN = r"(?<!\w)(?:миний|minii|манай|manai|өөрийн|ооройн|ooriin|uuriin|одоо\s*байгаа|odoo\s*baigaa|бэлэн|belen|жинхэнэ|jinhene|захиалагч|zahialagch)\w*"
_ROOM = r"(?<!\w)(?:өрөө|ороо|uruu|oroo|urou|uroo|room)\w*"
_MANY = r"(?<!\w)([2-4])\s*(?:өөр\s*|oor\s*|uur\s*)?(?:хувилбар|huvilbar|xuvilbar|загвар|zagvar|хэв\s*маяг|hev\s*mayag|стиль|stil|дизайн|dizain|design)\w*"
_DO = r"(?<!\w)(?:интерьер|interior|interier|interer|интериор|рендер|render|тохиж|tohij|засаж|zasaj|засах|zasah|засвар|zasvar|засал|zasal|дизайн|dizain|design)\w*"
_NOT = (r"(?<!\w)(?:autocad|автокад|avtokad|sketchup|скетчап|skechup|dream|enscape|v-?ray|байшин|baishin|оффис|offis|office|ofis|кофе|kofe|ресторан|restoran|бар|bar|лаунж|launj|дэлгүүр|delguur|салон|salon|спа|spa|"
        r"кондо|condo|давхар|davhar|вилла|villa|гараж|garaj|аваар|хивс|hivs|excel|word)(?!\w)|[2-9]\s*(?:унтлаг|untlag|өрөө|oroo|uruu)")
_DOOR, _WIN = r"(?:хаалг|haalg|xaalg|khaalg|door)", r"(?:цонх|tsonh|conh|tsonkh|window)"
_BALC = r"(?:тагт|tagt|балкон|balkon|balcon)"
_SIDES = (("opp", r"эсрэг|esreg|нөгөө\s*тал|nogoo\s*tal|nuguu\s*tal"), ("front", r"урд|urd|өмнө|omno|umnu|front"), ("back", r"ард|ard|арын|ariin|ар\s*тал|ar\s*tal|хойд|hoid|хойно|hoino|back"),
          ("left", r"зүүн|зуун|zuun|zvvn|left"), ("right", r"баруун|baruun|barun|right"))
_UNIT = r"\s*(мм|mm|см|cm|sm|метр|metr|meter|м|m)?(?![\w])"
_NUM = r"(\d+(?:\.\d+)?)"
_NO = r"\w*\s*(?:-)?(?:гүй|gui|gvi|байхгүй|baihgui|baihgvi)(?!\w)"
_H = r"(?<!\w)(?:өндөр|өндр|ондор|ондр|undr|ondr|undur|ondor|undor|under)\w*"
_PHOTO = r"(?<!\w)(?:зураг|зург|zurag|zurg|фото|foto|photo)\w*"


def _norm(text):
    t = text.lower().replace("×", "x").replace("*", "x")
    t = re.sub(r"(?<=\d)\s*(?:мм|mm|см|cm|метр|metr|м|m)?\s*[xх]\s*(?=\d)", "x", t)
    return re.sub(r"(?<=\d),(?=\d)", ".", t)


def metres(v, unit=None):
    """"1800", "180 sm", "1.8" → 1.8 м."""
    v = float(v)
    if unit in ("мм", "mm"):
        return v / 1000
    if unit in ("см", "cm", "sm"):
        return v / 100
    if unit:
        return v
    return v / 1000 if v >= 400 else v / 100 if v >= 20 else v


def room_size(t):
    """(урд ханын урт, гүн) м, эсвэл None. Цонхны "1.8x1.5"-ыг өрөөний хэмжээ гэж авахгүй: эхний том хэмжээ."""
    for m in re.finditer(_NUM + "x" + _NUM + _UNIT, t):
        a, b = metres(m.group(1), m.group(3)), metres(m.group(2), m.group(3))
        before = t[:m.start()]
        if re.search("(?:" + _DOOR + "|" + _WIN + r")[^,;\n]*$", before):
            continue
        return (round(a, 3), round(b, 3)), m.span()
    n = lambda w: re.search(_NUM + _UNIT + r"\s*(?:" + w + r")\w*", t) or re.search(r"(?<!\w)(?:" + w + r")\w*\s*(?:нь|ni)?\s*" + _NUM + _UNIT, t)
    a, b = n(r"урт|urt"), n(r"өргөн|оргон|urgun|orgon|urgon")
    if a and b and not re.search(_DOOR + "|" + _WIN, t[:max(a.start(), b.start())]):
        return (round(metres(*a.groups()), 3), round(metres(*b.groups()), 3)), (min(a.start(), b.start()), max(a.end(), b.end()))
    return None


def kind_of(t):
    names = [n for n, w in KINDS if re.search(r"(?<!\w)(?:" + w + ")", t)]
    if re.search(r"(?<!\w)(?:студи|studi)", t):        # ортой (jarvis_house._open_living)
        return "Студи: зочны өрөө, гал тогоо"
    if "Гал тогоо" in names and "Зочны өрөө" in names:
        return "Зочны өрөө, гал тогоо"
    return names[0] if names else None


def request(c, saved=False, asking=False):
    """Командыг таньна: {"do": "new"} | {"do": "pick", "n"} | {"do": "more"} | {"do": "edit"} | {"do": "again"} | {"do": "cad", "n"} | None.
    saved: өмнө засуулсан өрөө байгаа эсэх."""
    t = _norm(c)
    own, room, many = re.search(_OWN, t), re.search(_ROOM, t) or kind_of(t), re.search(_MANY, t)
    if saved and re.search(r"(?<!\w)(?:autocad|автокад|avtokad)", t) and not re.search(r"\d\s*x\s*\d", t):
        m = re.search(r"(?<!\w)([1-4])\s*-?\s*(?:р|r|dugaar|дугаар)?\s*(?:хувилбар|huvilbar|xuvilbar)\w*", t)
        if (m or own and room) and re.search(r"(?<!\w)(?:зур|zur|гарга|garga)\w*", t) and not asking:
            return {"do": "cad", "n": int(m.group(1)) if m else None}
    if asking or re.search(_NOT, t):                  # "... chadah uu" гэсэн асуултад зөвхөн хариулна
        return None
    if room and room_size(t) and (own or many or re.search(_DO, t)):
        return {"do": "new"}
    if not saved:
        return None
    m = re.search(r"(?<!\w)([1-4])\s*-?\s*(?:р|r|dugaar|дугаар)?\s*(?:хувилбар|huvilbar|xuvilbar)\w*", t)
    if m and not re.search(r"\d\s*x\s*\d", t):
        plural = re.search(_MANY, t) and not re.search(r"[1-4]\s*-\s*(?:р|r)|[1-4]\s*(?:р|r)(?!\w)", t)
        if re.search(r"(?<!\w)(?:өөр|oor|uur|шинэ|shine)(?!\w)", t) and plural:
            return {"do": "more"}
        if re.search(r"(?<!\w)(?:сонго|songo|ав|av|болго|bolgo|таалагд|taalagd|гоё|goyo|хий|hii|рендер|render)\w*", t) and not plural:
            return {"do": "pick", "n": int(m.group(1))}
    if re.search(r"(?<!\w)(?:өөр|oor|uur)\s+(?:хувилбар|huvilbar|xuvilbar)\w*", t):
        return {"do": "more"}
    if own and room and not re.search(r"\d\s*x\s*\d+\s*(?:м|m)?\s*(?:байшин|baishin)", t):
        if re.search(_DOOR + "|" + _WIN, t) and (_sides(t) or re.search(r"\d", t) or re.search(_NO, t)) or re.search(_H + r"[^,;]*\d", t):
            return {"do": "edit"}
        if many:
            return {"do": "again"}
    return None


def _sides(t):
    return [(m.start(), k) for k, w in _SIDES for m in re.finditer(r"(?<!\w)(?:" + w + r")\w*", t)]


def _chunks(t):
    """Хаалга, цонх тус бүрийн тайлбарын хэсэг: [(төрөл, текст)]. Нэг өгүүлбэрт олон байвал үгийн дараалал (тал нь урдаа эсвэл хойноо)-аар хуваана."""
    out = []
    for part in re.split(r"[,;\n]|\.(?!\d)|(?<!\w)(?:ба|ba|болон|bolon|бас|bas)(?!\w)", t):
        keys = [(m.start(), m.end(), "balcony" if re.search(_BALC, part[max(0, m.start() - 14):m.end()]) and re.match(_DOOR, m.group(0)) else "door" if re.match(_DOOR, m.group(0)) else "window")
                for m in re.finditer("(?:" + _DOOR + "|" + _WIN + r")\w*", part)]
        # "цонх нь хаалганы эсрэг хананд": хаалга нь зөвхөн чиг заасан үг
        keys = [k for k in keys if not (len(keys) > 1 and re.match(r"\s*(?:хананы|hananii)?\s*(?:эсрэг|esreg)", part[k[1]:]))]
        if not keys:
            if out and (_sides(part) or re.search(r"булан|bulan|шалнаас|shalnaas|тавцан|tavtsan", part) or re.fullmatch(r"\s*(?:" + _H + r"\s*|өргөн\w*\s*|urgun\w*\s*|orgon\w*\s*)?" + _NUM + "(?:x" + _NUM + ")?" + _UNIT + r"\s*(?:хэмжээтэй|hemjeetei)?\s*", part)):
                tall = re.search(_H + r"(?:\s*(?:нь|ni))?\s*" + _NUM + _UNIT, part)
                if not tall or out[-1][2] and metres(*tall.groups()) < (2.4 if out[-1][0] != "window" else 2.2):      # "..., undur 2.7" нь өрөөний өндөр
                    out[-1][1] += " ; " + part
                    continue
            if out:
                out[-1][2] = False                  # дараагийн "өндөр 2.7" нь өрөөнийх
            continue
        marks = sorted(p for p, _ in _sides(part))
        after = not marks or keys[0][0] < marks[0]       # "цонх ард хананд" | "ард хананд цонх"
        cut = 0
        for i, (a, b, k) in enumerate(keys):
            last = i == len(keys) - 1
            hi = len(part) if last else keys[i + 1][0] if after else next((p for p in marks if b <= p < keys[i + 1][0]), b)      # "ard hanand 2 tsonh 1.2x1.4 | zuun hanand haalga"
            out.append([k, part[cut:hi], True])
            cut = hi
    return [(k, s) for k, s, _ in out]


STD = {"door": (0.9, 2.1, 0.0), "window": (1.5, 1.5, 0.9), "balcony": (0.8, 2.2, 0.0)}       # өргөн, өндөр, шалнаас


def _opening(kind, s):
    """Нэг хэсгээс: {"type", "side", "w", "h", "sill", "at", "from", "n", "no"}. Хэлээгүй нь None."""
    o = {"type": kind, "side": None, "w": None, "h": None, "sill": None, "at": None, "from": None, "n": 1, "no": False}
    if re.search("(?:" + _DOOR + "|" + _WIN + ")" + _NO, s):
        return dict(o, no=True)
    m = re.search(r"(?<!\w)(?:зүүн|зуун|zuun|баруун|baruun|урд|urd|ард|ard)?\s*(?:булан|bulan)\w*(?:\s*(?:нь|ni))?\s*" + _NUM + _UNIT, s)
    if m:
        o["at"] = metres(m.group(1), m.group(2))
        o["from"] = next((k for _, k in _sides(m.group(0))), None)
        s = s[:m.start()] + " " + s[m.end():]
    m = re.search(r"(?<!\w)(?:шалнаас|shalnaas|тавцан|tavtsan)\w*(?:\s*(?:нь|ni|дээш|deesh))?\s*" + _NUM + _UNIT, s)
    if m:
        o["sill"] = metres(m.group(1), m.group(2))
        s = s[:m.start()] + " " + s[m.end():]
    found = sorted(_sides(s))
    if found:
        o["side"] = next((k for _, k in found if k == "opp"), found[0][1])
    m = re.search(_NUM + "x" + _NUM + _UNIT, s)
    if m:
        o["w"], o["h"] = metres(m.group(1), m.group(3)), metres(m.group(2), m.group(3))
        s = s[:m.start()] + " " + s[m.end():]
    m = re.search(_H + r"(?:\s*(?:нь|ni))?\s*" + _NUM + _UNIT, s)
    if m:
        o["h"] = metres(m.group(1), m.group(2))
        s = s[:m.start()] + " " + s[m.end():]
    m = re.search(r"(?<![\w.])([2-4])\s*(?:ширхэг|shirheg|ш|sh)?\s*(?=" + _WIN + "|" + _DOOR + ")|(?:" + _WIN + "|" + _DOOR + r")\w*\s*([2-4])\s*(?:ширхэг|shirheg|ш|sh)(?!\w)", s)
    if m:
        o["n"] = int(m.group(1) or m.group(2))
        s = s[:m.start()] + " " + s[m.end():]
    m = re.search(r"(?<![\w.])" + _NUM + _UNIT, s)
    if m and o["w"] is None:
        o["w"] = metres(m.group(1), m.group(2))
    return o


def parse(text, old=None):
    """Командаас өрөөний тодорхойлолт: {"name", "w", "d", "h", "openings": [{"type", "side", "at", "w", "h", "sill"}], "said": [таамаг, тайлбар], "bad": алдаа}.
    at: тухайн ханын зүүн (эсвэл урд) булангаас, м. old: өмнөх тодорхойлолт, зөвхөн хэлснийг нь солино."""
    t = _norm(text)
    said, got = [], room_size(t)
    spec = {k: v for k, v in (old or {}).items() if k in ("name", "w", "d", "h")}
    if got:
        (spec["w"], spec["d"]), (a, b) = got
        t = t[:a] + " , " + t[b:]
    if not spec.get("w"):
        return {"bad": "Өрөөний хэмжээг бичээрэй, жишээ нь \"minii zochnii uruu 5.2x3.8\"."}
    if not all(MIN <= spec[k] <= MAX for k in ("w", "d")):
        return {"bad": f"{spec['w']:g}x{spec['d']:g} м гэж ойлголоо. Өрөөний тал {MIN:g}-{MAX:g} м байх ёстой. Хэмжээгээ метрээр дахин бичээрэй, жишээ нь \"5.2x3.8\"."}
    name = kind_of(re.sub(_DOOR + r"\w*|" + _WIN + r"\w*", " ", t))
    spec["name"] = (spec.get("name") if old else None) or name or "Зочны өрөө"
    if not old and not name:
        said.append("өрөөний төрлийг хэлээгүй тул зочны өрөө гэж үзсэн")
    parts = _chunks(t)
    rest = t
    for _, s in parts:
        for q in s.split(" ; "):
            rest = rest.replace(q, " ", 1)
    m = re.search(_H + r"(?:\s*(?:нь|ni))?\s*" + _NUM + _UNIT, rest) or re.search(_NUM + _UNIT + r"\s*" + _H, rest)
    if m:
        h = metres(m.group(1), m.group(2))
        if not 2.1 <= h <= 5:
            return {"bad": f"Таазны өндөр {h:g} м гэж ойлголоо. 2.1-5 м-ийн хооронд байх ёстой."}
        spec["h"] = round(h, 3)
    elif not spec.get("h"):
        spec["h"] = DEFAULT_H
        said.append(f"таазны өндрийг {DEFAULT_H:g} м гэж үзсэн")
    asked = [_opening(k, s) for k, s in parts]
    ops = []
    doors, wins = [o for o in asked if o["type"] == "door"], [o for o in asked if o["type"] != "door"]
    for group, kind in ((doors, "door"), (wins, "window")):
        before = [dict(o) for o in (old or {}).get("openings", []) if (o["type"] == "door") == (kind == "door")]
        if not group:
            if old:
                ops += before
            elif kind == "door":
                ops.append({"type": "door", "side": "front", "at": None, "w": None, "h": None, "sill": None, "n": 1})
                said.append("хаалгыг урд хананд гэж үзсэн")
            else:
                ops.append({"type": "window", "side": "opp", "at": None, "w": None, "h": None, "sill": None, "n": 1})
                said.append("цонхыг хаалганы эсрэг хананд гэж үзсэн")
            continue
        if any(o["no"] for o in group):
            continue
        for o in group:
            same = before[0] if len(before) == 1 and len(group) == 1 and before[0]["type"] == o["type"] else None
            if same:                                   # засвар: хэлээгүй хэмжээ нь хэвээр
                moved = o["side"] and o["side"] != same["side"]
                o = dict(o, **{k: same[k] for k in ("w", "h", "sill") if o[k] is None}, side=o["side"] or same["side"])
                if o["at"] is None and not moved and o["w"] == same["w"]:
                    o["at"] = same["at"]
            ops.append(o)
    door = next((o for o in ops if o["type"] == "door"), None)
    if door and door["side"] in (None, "opp"):
        door["side"] = "front"
        said.append("хаалгыг урд хананд гэж үзсэн")
    for o in ops:
        if o["type"] != "door" and o["side"] in (None, "opp"):
            if o["side"] is None and "цонхыг хаалганы эсрэг хананд гэж үзсэн" not in said:
                said.append("цонхыг хаалганы эсрэг хананд гэж үзсэн")
            o["side"] = OPPOSITE[door["side"] if door else "front"]
        elif o["side"] in (None, "opp"):
            o["side"] = OPPOSITE[door["side"]]
    spec["openings"], loose, bad = _place(spec, ops)
    if bad:
        return {"bad": bad}
    spec["said"] = said + ([", ".join(loose) + "ыг булангаас хэмжиж хэлээгүй тул тааруулж тавьсан"] if loose else [])
    return spec


def _place(spec, ops):
    """Нүх бүрийн байр, хэмжээг ханандаа багтаана. Булангаас хэмжээ хэлсэн нь яг тэр байрандаа. ([нүх], тайлбар, алдаа)."""
    out, said = [], []
    for o in ops:
        for _ in range(o.get("n") or 1):
            w0, h0, s0 = STD[o["type"]]
            L = spec["w"] if o["side"] in ("front", "back") else spec["d"]
            w = o["w"] or min(w0, max(0.6, L - 1.0))
            what = {"door": "Хаалга", "window": "Цонх", "balcony": "Тагтны хаалга"}[o["type"]]
            if not 0.4 <= w <= L - 2 * EDGE:
                return [], [], f"{what} {w:g} м өргөн гэж ойлголоо, гэтэл {SIDE_MN[o['side']]} хана {L:g} м. Хэмжээгээ шалгаад дахин бичээрэй."
            top = spec["h"] - 0.05
            h, sill = o["h"], o["sill"]
            if o["type"] != "window":
                sill, h = 0.0, h or min(h0, top)
            elif sill is None:
                sill = s0 if h is None or s0 + h <= top else max(0.0, round(top - h, 3))
            h = h or min(h0, top - sill)
            if not 0.3 <= h <= spec["h"] - sill + 1e-6:
                return [], [], f"{what} шалнаас {sill:g} м, өндөр {h:g} м гэж ойлголоо, таазны өндөр {spec['h']:g} м-т багтахгүй байна."
            out.append({"type": o["type"], "side": o["side"], "at": o["at"], "w": round(w, 3), "h": round(min(h, top - sill), 3), "sill": round(sill, 3), "from": o.get("from")})
    for side in SIDE_MN:
        here = [o for o in out if o["side"] == side]
        L = spec["w"] if side in ("front", "back") else spec["d"]
        far = ("right",) if side in ("front", "back") else ("back",)
        for o in here:
            if o["at"] is not None and o.pop("from", None) in far:
                o["at"] = round(L - o["at"] - o["w"], 3)
            o.pop("from", None)
        fixed = sorted((o for o in here if o["at"] is not None), key=lambda o: o["at"])
        free = [o for o in here if o["at"] is None]
        if sum(o["w"] for o in here) + 0.1 * (len(here) + 1) > L:
            return [], [], f"{SIDE_MN[side].capitalize()} хана {L:g} м тул хаалга, цонх нь багтахгүй байна. Хэмжээ, талыг нь шалгаарай."
        for a, b in zip(fixed, fixed[1:]):
            if a["at"] + a["w"] > b["at"]:
                return [], [], f"{SIDE_MN[side].capitalize()} хананд хаалга, цонх давхцаж байна. Булангаас авсан хэмжээгээ шалгаарай."
        if any(o["at"] < 0 or o["at"] + o["w"] > L for o in fixed):
            return [], [], f"{SIDE_MN[side].capitalize()} хана {L:g} м тул булангаас авсан хэмжээ багтахгүй байна."
        doors, wins = [o for o in free if o["type"] == "door"], [o for o in free if o["type"] != "door"]
        busy = [(o["at"], o["at"] + o["w"]) for o in fixed]
        for o in doors:
            gap = _gap(busy, L, o["w"])
            if gap is None:
                return [], [], f"{SIDE_MN[side].capitalize()} хананд хаалга багтах зай алга."
            o["at"] = round(gap, 3)
            busy.append((gap, gap + o["w"]))
        spans = jarvis_plan._subtract(0.0, L, [(a - EDGE, b + EDGE) for a, b in sorted(busy)]) if busy else [(0.0, L)]
        if wins:
            a, b = max(spans, key=lambda s: s[1] - s[0], default=(0, 0))
            room = b - a - sum(o["w"] for o in wins)
            if room < 0:
                return [], [], f"{SIDE_MN[side].capitalize()} хана {L:g} м тул цонх нь хаалгатайгаа багтахгүй байна. Талыг нь шалгаарай."
            x = a
            for o in wins:                            # сул зайг тэнцүү хуваана: ганц цонх голд нь
                x += room / (len(wins) + 1)
                o["at"] = round(x, 3)
                x += o["w"]
        if free:
            said.append(f"{SIDE_MN[side]} ханын " + " ба ".join(dict.fromkeys("хаалганы" if o["type"] == "door" else "цонхны" for o in free)) + " байр")
    return sorted(out, key=lambda o: (o["type"] != "door", o["side"], o["at"])), said, None


def _gap(busy, L, w):
    """Хаалганы байр: булангаас 0.2 м-ээс эхэлж чөлөөтэй эхний зай."""
    for k in range(int(L * 20) + 1):
        a = min(0.2, max(EDGE, (L - w) / 2)) + 0.05 * k
        if a + w <= L - EDGE + 1e-6 and all(a + w + EDGE <= p or a >= q + EDGE for p, q in busy):
            return a
    return None


# ---------- План ----------
def build(spec):
    """Дотор хэмжээ яг spec-ийнх байх план: гадна ханын зузаан (380 мм) нэмэгдэнэ."""
    import jarvis_acadpro as PR
    adj = spec.get("adj") or []                    # jarvis_oneroom: өөр өрөөтэй залгаа талын хана нимгэн
    T = {s: (PR.INT_WALL if s in adj else PR.EXT_WALL) / 1000 for s in SIDE_MN}
    ops = []
    for o in spec["openings"]:
        typ = "door" if o["type"] == "door" else "window"
        ops.append({"type": typ, "side": o["side"], "pos": o["at"] + T["left" if o["side"] in ("front", "back") else "front"], "width": o["w"]})
        if typ == "window":
            ops[-1].update(sill=o["sill"], height=o["h"])
    w, d = spec["w"] + T["left"] + T["right"], spec["d"] + T["front"] + T["back"]
    lit = {o["side"] for o in ops if o["type"] == "window"}
    door = next((o for o in spec["openings"] if o["type"] == "door"), None)
    plan = {"w": w, "d": d, "floors": 1, "storey": spec["h"] + 0.3, "wall": 0.38, "roof": "flat", "purpose": "apartment", "solo": True, "isle": False,
            "blind": [s for s in SIDE_MN if s not in lit][:3], "windows": {"all": {"type": "standard", "mat": "pvc", "color": "white"}},
            "levels": [{"rooms": [{"name": spec["name"], "x": 0, "y": 0, "w": w, "d": d}], "openings": ops}]}
    if door and abs(door["h"] - 2.1) > 0.01:
        plan["door_h"] = door["h"]
    if "adj" in spec:
        plan.pop("blind")
        plan["adj"] = list(adj)
    return jarvis_plan.normalize(plan)


def describe(spec):
    """Юуг яаж ойлгосноо хэлэх мөрүүд: хэрэглэгч алдааг нь шууд харна."""
    f = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")
    out = [f"{spec['name']}: урд, ард хана {f(spec['w'])} м, зүүн, баруун хана {f(spec['d'])} м, өндөр {f(spec['h'])} м ({spec['w'] * spec['d']:.1f} м²)."]
    for o in spec["openings"]:
        what = {"door": "Хаалга", "window": "Цонх", "balcony": "Тагтны хаалга"}[o["type"]]
        corner = "зүүн" if o["side"] in ("front", "back") else "урд"
        out.append(f"{what}: {SIDE_MN[o['side']]} хананд, {f(o['w'])}x{f(o['h'])} м, {corner} булангаас {f(o['at'])} м" + (f", шалнаас {f(o['sill'])} м" if o["type"] == "window" else "") + ".")
    return out


# ---------- Хэв маяг ----------
def count(c):
    m = re.search(_MANY, _norm(c))
    return int(m.group(1)) if m else 3


def named(c):
    """Командад нэрлэсэн хэв маягууд, дарааллаар нь: "japandi, loft, songodog"."""
    t, out = AR._f(c), []
    for key, (_, words, *_) in AR.STYLES.items():
        at = [t.find(AR._f(w)) for w in words if re.search(r"(?<!\w)" + re.escape(AR._f(w)), t)]
        if at:
            out.append((min(at), key))
    return [k for _, k in sorted(out)]


def choose(c, area, used=()):
    """Хэв маягууд: нэрлэснийг эхэлж, үлдсэнийг өөр өөр бүлгээс. used: өмнө харуулсан нь (давтахгүй)."""
    import jarvis_styles as ST
    first = [k for k in named(c) if k not in ST.EVENING][:4]
    n = max(count(c), len(first))
    out = list(first)
    fits = lambda k: area * 4 >= ST.BIG_ONLY.get(k, 0)          # BIG_ONLY нь бүтэн айлын талбай; өрөө нь түүний дөрөвний нэг орчим
    for avoid in (set(used), set()):
        for g in GROUPS + ((tuple(k for q in GROUPS for k in q)),) * 3:
            if len(out) >= n:
                break
            if avoid or not used:
                if len(g) < 5 and first and any(k in out for k in g):
                    continue
            k = next((k for k in g if k not in out and k not in avoid and fits(k)), None)
            if k:
                out.append(k)
    return out[:n]


# Хэв маяг бүрийн (буйдан, ор; өргөлт; хана) өнгө: зэрэгцүүлэхэд хувилбарууд хоорондоо тод ялгарна. Ил тоосго, хавтантай хананд хана нь None
LOOK = {"japandi": ("B5AC97", "6F7A63", "E6DCCB"), "scandinavian": ("A5ADAE", "C99A45", "F1EFEA"), "warm_minimal": ("B59F82", "8A5A3C", "E8DCC8"),
        "mid_century": ("4F5F45", "C08A2B", "EFE7D6"), "trend_2026": ("7C3B32", "C9A58A", "D9C6B2"), "luxury_modern": ("2F4A4A", "B08D4F", None),
        "modern_classic": ("5F7285", "B59A62", "DCE0E0"), "organic_modern": ("7D8062", "B5785A", "DCCAB2"), "soft_loft": ("7A4F33", "4B5358", None), "mongolian": ("8C2F2A", "2F4E6E", "F0E9DC")}

COOL = ("modern_classic", "scandinavian")          # цагаавтар гэрэлтэй


def variant(plan, style, turn=0):
    """Ижил өрөө, өөр хэв маяг. "mine": рендер өөр маягаар сольж болохгүй."""
    p = dict(json.loads(json.dumps(plan)), style=style, furn=turn, mine=["style"])
    if style in LOOK:
        p["tones"] = {"all": {k: v for k, v in zip(("main", "accent", "wall"), LOOK[style]) if v}}
        if style in COOL:
            p["tones"]["all"]["temp"] = "cool"
    key = tv_wall(plan, style, turn)
    if key:
        p["wallart"] = {"v": turn, "rooms": {"living": key}, "new": 2}
    return p


def tv_ranked(plan, style):
    """ТВ хананд зохих иж бүрдлүүд, зохих дарааллаар. Зайгүй бол []."""
    import jarvis_elev as EL
    import jarvis_light as LT
    import jarvis_tvwall as TW
    import jarvis_walls as WD
    walls = EL.collect(plan, LT.furniture_fn(plan))
    ceil = EL.ceiling_z(plan)
    c = next((c for t, c in WD.targets(plan, [dict(t, mat=None) for t in walls], ceil) if WD.zone_of(t) == "living" and c["at"] == WD.TV), None)
    if not c or c["q"] - c["p"] < TW.MIN:
        return []
    lv = plan["levels"][0]
    w, d = plan["w"] - 0.76, plan["d"] - 0.76
    glass = sum(o["width"] * o.get("height", 1.5) for o in lv["openings"] if o["type"] == "window")
    return [k for k, *_ in TW.rank(style, c["q"] - c["p"], w * d, min(w, d), glass / (w * d), WD.SETS)]


def tv_wall(plan, style, turn=0):
    """Зочны өрөөний ТВ хананд хамгийн зохих иж бүрдэл; turn: дахин хүсэхэд дараагийнх нь. Тохирох зайгүй бол None."""
    rows = tv_ranked(plan, style)
    return rows[turn % len(rows)] if rows else None


HERO = ("sofa_set", "bed", "kitchen", "couch", "desk", "dining", "basin", "bath")      # үндсэн өнцөгт заавал багтах тавилга, чухлаас нь


def angles(sc, room):
    """[үндсэн өнцөг, нөгөө тал]. Үндсэн нь гол тавилга (буйдан, ор), цонхоо харуулна; нөгөө нь эсрэг талын онцлох хана. Өрөө хэт жижиг бол нэг л байна."""
    import math
    import jarvis_render3d as R
    hero = next((i for n in HERO for i in sc["items"] if i["name"] == n), None)
    walls = []
    for w in room["walls"]:                            # загвартай ханын татах хүчийг аваад гол тавилга, цонхонд өгнө
        pull = [["ref", q[0], 0, q[2], 0] for q in w["win"] + [h for h in w["holes"] if h[1] > 0 and h[2] - h[0] > 0.25] for _ in range(2)]
        if hero and hero["side"] == w["side"]:
            b, (x0, y0, x1, y1) = hero["box"], room["rect"]
            u = {"back": (b[0] + b[2]) / 2 - x0, "front": x1 - (b[0] + b[2]) / 2, "left": (b[1] + b[3]) / 2 - y0, "right": y1 - (b[1] + b[3]) / 2}[w["side"]]
            pull += [["ref", u - 0.5, 0, u + 0.5, 0]] * 5
        walls.append(dict(w, design=None, mat=None, art=pull))
    main = R.cameras(sc, dict(room, walls=walls), 1)
    if not main:
        return R.cameras(sc, room, 2)
    tv = next((w for w in room["walls"] if (w.get("design") or {}).get("cab")), None)
    if tv:                                             # ТВ ханын иж бүрдлийг бүтнээр нь, эсрэг хананаас эгцлэн
        (x0, y0, x1, y1), side, k = room["rect"], tv["side"], tv["design"]["cab"]
        depth = (y1 - y0 if side in ("front", "back") else x1 - x0) - 0.35
        u = (k["x0"] + k["x1"]) / 2
        u += 0.35 if u < tv["L"] / 2 else -0.35        # яг голоос биш: гүн нь мэдрэгдэнэ
        pos = {"back": (x0 + u, y1 - depth), "front": (x1 - u, y0 + depth), "left": (x0 + depth, y0 + u), "right": (x1 - depth, y1 - u)}[side]
        mid = (k["x0"] + k["x1"]) / 2
        aim = {"back": (x0 + mid, y1), "front": (x1 - mid, y0), "left": (x0, y0 + mid), "right": (x1, y1 - mid)}[side]
        fov = min(1.5, 2 * math.atan(max((k["x1"] - k["x0"] + 1.3) / 2, min(room.get("ceil") or sc["ceil"], 3.0) * 1.03) / depth))
        return main + [dict(main[0], pos=[round(pos[0], 3), round(pos[1], 3), 1.3], yaw=round(math.atan2(aim[1] - pos[1], aim[0] - pos[0]) % (2 * math.pi), 4), fov=round(fov, 4))]
    turn = lambda q: abs((q["yaw"] - main[0]["yaw"] + math.pi) % (2 * math.pi) - math.pi)
    return main + [q for q in R.cameras(sc, room, 4) if turn(q) > math.radians(80)][:1]


def scenes(plans):
    """Хувилбар бүрийн рендерийн сцен, БҮГД нэг өнцгүүдээс, өдрийн гэрлээр."""
    import jarvis_render3d as R
    import jarvis_styles as ST
    out, cams = [], None
    for p in plans:
        sc = R.scene(p, 0, p["style"], False)
        sc["mood"] = ST.mood(p, False)
        room = sc["rooms"][0]
        cams = cams or angles(sc, room)
        if not cams:
            return []
        sc["views"] = [dict(q, room=room["idx"], name=room["name"], view=k + 1, rank=k) for k, q in enumerate(cams)]
        out.append(sc)
    return out


def missing(spec, sc):
    """Энэ хэмжээнд багтаагүй үндсэн тавилгын нэрс: чимээгүй орхихгүй."""
    import jarvis_house as HS
    have = {"_" + i["name"] for i in sc["items"]}
    need = [i for key, items in HS.NEED for i in items if AR._f(key) in AR._f(spec["name"])]
    return [HS.JI.FURN_MN.get(i, i.strip("_")).split(",")[0].lower() for i in dict.fromkeys(need) if i not in have]


# ---------- Нэг хуудас ----------
def _hex(v):
    v = str(v[1] if isinstance(v, (list, tuple)) else v).lstrip("#")
    return "#" + v if re.fullmatch(r"[0-9A-Fa-f]{6}", v) else None


def swatches(sc):
    """[(нэр, өнгө)]: рендерт ашигласан яг тэр өнгө."""
    import jarvis_scheme as SC
    pal = {**sc["palette"], **(sc["rooms"][0].get("pal") or {})}
    rows = [("Тааз", pal.get("ceil")), ("Хана", pal.get("wall")), ("Шал", pal.get("wet" if sc["rooms"][0]["wet"] else "floor")), ("Мод", pal.get("wood")), ("Буйдан" if sc.get("sofa") else "Даавуу", SC.SOFA.get(sc.get("sofa")) or pal.get("fabric")), ("Металл", pal.get("metal"))]
    return [(n, _hex(v)) for n, v in rows if v and _hex(v)]


def plan_picture(plan, spec, path, sc=None):
    """Дотор хэмжээ, хаалга, цонхны байрыг тавьсан тавилгатай план: хэрэглэгч өрөөтэйгөө тулгана."""
    import jarvis_styles as ST
    from PIL import Image, ImageDraw
    ST.present(plan, path, plan["style"], names=False)
    with Image.open(path) as q:
        im = q.convert("RGB")
    W, D = plan["w"] * 1000, plan["d"] * 1000
    k = min(2400 / W, 1500 / D)                          # jarvis_styles.present-ийн масштаб, зах
    pad, head = int(1050 * k) + 20, 70
    T = lambda x, y: (pad + x * k, head + pad + (D - y) * k)
    d, t = ImageDraw.Draw(im), (W - spec["w"] * 1000) / 2
    d.rectangle((0, 0, im.width, head + 20), fill="white")
    gray, red, size = (60, 60, 60), (176, 58, 46), int(D * k / 21)
    font, e = jarvis_plan._font(size), size * 0.35
    f = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")

    def dim(side, a, b, row, color):
        """side ханын гадна талд a-b (дотор булангаас, м) хэмжээс."""
        off = (size * (1.9 if side in ("front", "left", "right") else 0.9) + row * size * 2.1) / k      # бичиг нь шугам, хана хоёрын хооронд багтана
        a, b = a * 1000 + t, b * 1000 + t
        p, q = {"front": ((a, -off), (b, -off)), "back": ((a, D + off), (b, D + off)), "left": ((-off, a), (-off, b)), "right": ((W + off, a), (W + off, b))}[side]
        p, q = T(*p), T(*q)
        d.line([p, q], fill=color, width=3)
        flat = side in ("front", "back")
        for x, y in (p, q):
            d.line([(x - e, y + e), (x + e, y - e)], fill=color, width=4)
        text, mid = f((b - a) / 1000), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if flat:
            d.text((mid[0], mid[1] - size * 0.2), text, font=font, fill=color, anchor="mb")
        else:
            box = Image.new("RGBA", (int(d.textlength(text, font=font)) + 8, int(size * 1.5)), (255, 255, 255, 0))
            ImageDraw.Draw(box).text((box.width / 2, box.height / 2), text, font=font, fill=color, anchor="mm")
            box = box.rotate(90, expand=True)
            im.paste(box, (int(mid[0] - box.width - 2), int(mid[1] - box.height / 2)), box)
    for side in SIDE_MN:
        L, here = spec["w"] if side in ("front", "back") else spec["d"], sorted((o for o in spec["openings"] if o["side"] == side), key=lambda o: o["at"])
        pts = [0.0] + [v for o in here for v in (o["at"], o["at"] + o["w"])] + [L]
        for i, (a, b) in enumerate(zip(pts, pts[1:])) if here else ():
            if b - a > 0.02:
                dim(side, a, b, 0, red if i % 2 else gray)
        if side in ("front", "left"):
            dim(side, 0.0, L, 1 if here else 0, gray)
    used = im.convert("L").point(lambda v: 255 if v < 250 else 0).getbbox()
    im = im.crop((max(0, used[0] - 20), max(0, used[1] - 20), min(im.width, used[2] + 20), min(im.height, used[3] + 20)))
    im.save(path)
    return path


def _fit(im, w, h):
    """Харьцаагаа хадгалж (w, h)-д багтаана."""
    from PIL import Image
    k = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


def _wrap(d, text, font, w):
    out = [""]
    for word in text.split():
        if out[-1] and d.textlength(out[-1] + " " + word, font=font) > w:
            out.append("")
        out[-1] = (out[-1] + " " + word).strip()
    return out


def board(spec, rows, plan_png, out_png, out_pdf=None, photo=None):
    """A3 босоо хуудас. rows: [{"n", "style", "out", "more", "sc"}]: out нь үндсэн өнцөг, more нь нөгөө тал (байхгүй бол None). photo: одоогийн зураг (PIL) эсвэл None."""
    from PIL import Image, ImageDraw
    F = jarvis_plan._font
    W, H, M, ink, soft = 2480, 3508, 90, (28, 28, 28), (105, 105, 105)
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    f = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")
    d.text((M, 62), f"{spec['name']}, {len(rows)} хувилбар", font=F(76), fill=ink)
    d.text((M, 165), f"Дотор хэмжээ {f(spec['w'])} x {f(spec['d'])} м, өндөр {f(spec['h'])} м, талбай {spec['w'] * spec['d']:.1f} м²", font=F(40), fill=soft)
    y, x, top = 255, M, 700
    with Image.open(plan_png) as q:
        plan_im = q.convert("RGB")
    if photo is not None:
        ph = _fit(photo.convert("RGB"), (W - 2 * M) * 0.5, top - 55)
        d.text((x, y), "Одоо", font=F(36), fill=soft)
        im.paste(ph, (x, y + 55))
        x += ph.width + 70
    pl = _fit(plan_im, W - M - x if photo is not None else 1250, top - 55)
    d.text((x, y), "План, дотор хэмжээ метрээр", font=F(36), fill=soft)
    im.paste(pl, (x, y + 55))
    tx, ty = x + pl.width + 70, y + 55
    if W - M - tx > 420:
        for line in describe(spec)[1:]:
            for s in _wrap(d, line, F(34), W - M - tx):
                d.text((tx, ty), s, font=F(34), fill=ink)
                ty += 48
            ty += 14
    y += top + 45
    gap = 45
    with Image.open(rows[0]["out"]) as q:
        ratio = q.width / q.height
    h = min((H - 100 - y - gap * (len(rows) - 1)) / len(rows), 1560 / ratio)
    h, iw = int(h), int(h * ratio)
    for r in rows:
        with Image.open(r["out"]) as q:
            im.paste(q.convert("RGB").resize((iw, h), Image.LANCZOS), (M, y))
        tx, ty, tw = M + iw + 55, y, W - 2 * M - iw - 55
        name, desc = AR.STYLES[r["style"]][0], AR.STYLES[r["style"]][2]
        for line in _wrap(d, f"{r['n']}. {name}", F(50), tw):
            d.text((tx, ty - 8), line, font=F(50), fill=ink)
            ty += 62
        sw = swatches(r["sc"])
        sy = y + h - 128
        room = sy - 30 - ty                                # тайлбар, нөгөө өнцөг хоёрт үлдсэн өндөр
        ih = int(min(tw / ratio, room * 0.72)) if r.get("more") else 0
        most, lines = max(1, int((room - ih - 30) // 42)), _wrap(d, desc[:1].upper() + desc[1:], F(31), tw)
        for i, line in enumerate(lines[:most]):
            d.text((tx, ty + 6), line.rstrip(",;") + "…" if i == most - 1 and len(lines) > most else line, font=F(31), fill=soft)
            ty += 42
        if ih > 120:
            with Image.open(r["more"]) as q:
                im.paste(q.convert("RGB").resize((int(ih * ratio), ih), Image.LANCZOS), (tx, sy - 30 - ih))
        step = tw / max(1, len(sw))
        for i, (n, c) in enumerate(sw):
            a = round(tx + i * step)
            d.rectangle((a, sy, a + round(step) - 14, sy + 80), fill=c, outline=(190, 190, 190))
            d.text((a, sy + 90), n, font=F(28), fill=soft)
        y += h + gap
    y -= gap
    d.text((M, min(H - 62, y + 40)), "Ижил өрөө, ижил өнцөг, ижил тавилгын байрлал. Өнгө, материал нь хэв маягаараа ялгаатай. Бодит материалын өнгө дэлгэцээс зөрж болно.", font=F(28), fill=soft)
    if H - 100 - y > 250:                                 # 2 хувилбар: доод хоосон зайг тайрна
        im = im.crop((0, 0, W, y + 110))
    im.save(out_png)
    if out_pdf:
        im.save(out_pdf, "PDF", resolution=W / 11.69)          # A3
    return out_png


# ---------- Хадгалах ----------
class Store:
    """data/my_room.json: сүүлд засуулсан өрөө, хувилбарууд."""

    def __init__(self, folder):
        self.file = Path(folder) / "my_room.json"

    def get(self):
        try:
            d = json.loads(self.file.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) and d.get("spec") and d.get("plans") else None
        except (OSError, ValueError):
            return None

    def put(self, spec, plans, used, photo=None):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps({"spec": spec, "plans": plans, "used": list(used)[-12:], "photo": str(photo) if photo else None, "time": time.time()}, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.file)


def wants_photo(c):
    """Одоогийн зургаа хавсаргах гэж буй эсэх: "zuragtai", "zurgiig ni havsargasan", "huulsan zurag". "zurag zur" гэдэг нь биш."""
    t = _norm(c)
    return bool(re.search(r"(?<!\w)(?:зурагтай|zuragtai|зургийг\s*нь|zurgiig\s*ni|зургаа|zurgaa|зургаар|zurgaar)(?!\w)|(?:хавсарга|havsarga|хуулсан|huulsan|одоогийн|odoogiin|одоо\s*байгаа|odoo\s*baigaa)\w*\s+(?:\w+\s+)?" + _PHOTO[7:], t))


def open_photo(src):
    """Зураг (PIL): утасны зургийн эргэлтийг засна."""
    from PIL import Image, ImageOps
    im = src if hasattr(src, "convert") else Image.open(src)
    return ImageOps.exif_transpose(im).convert("RGB")
