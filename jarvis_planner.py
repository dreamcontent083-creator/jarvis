"""JARVIS: айлын байшингийн төлөвлөгч. Олон хувилбар гаргаж, эх сурвалжтай шалгуураар оноо өгч, хамгийн сайныг сонгоно.

Схем: өмнө эгнээ (y=0, нарны тал) | коридор | хойд эгнээ. Шат, гал тогоо, нойтон өрөө хойд талд, амьдрах өрөө өмнө талд.
Хувилбар бүрт шатны байр, өрөөний дараалал, эгнээний гүн, коридорын урт өөр. Оноо нь зөвхөн планы бодит хэмжээнээс бодогдоно.
Үнэлгээг AI-ийн гаргасан планд ч ашиглана: score(plan).
"""
import functools
import itertools
import json
import math
import re
from pathlib import Path

import jarvis_form as FM
import jarvis_plan as P

PHI = (1 + 5 ** 0.5) / 2
T, TI = 0.38, 0.12          # гадна, дотор хана (jarvis_acadpro-той ижил)
WIN_H = 1.5
SOURCES = {     # түлхүүр: (юу хэлдэг, эх сурвалж, холбоос). Айлын байшингийн тусдаа Монгол норм олдоогүй: ойролцоох жишиг.
    "area": ("зочны ≥16 м², унтлагын ≥8 м² (2 хүнд 10), гал тогоо ≥8 м²", "БНбД 31-01-22, 5.7 (олон айлын орон сууц; амины байшинд заавал биш, жишиг)",
             "https://mcis.gov.mn/storage/uploads/process/202402/file_1709088417336448_162364495749810.pdf"),
    "light": ("цонх ≥ шалны 1/8", "БНбД 31-01-22, 9.13 (жишиг)", "https://mcis.gov.mn/storage/uploads/process/202402/file_1709088417336448_162364495749810.pdf"),
    "stair": ("шатны өргөн ≥0.9 м; гишгүүр ≤196 мм, гишгэх ≥254 мм, талбай ≥ шатны өргөн", "БНбД 31-01-22, хүснэгт 8.1 (жишиг); IRC (АНУ)",
              "https://www.thisoldhouse.com/stairs/residential-code"),
    "centre": ("голын шат хоёр давхарт богино зам гаргаж, үхмэл зайг багасгана", "Builder, C. Walsh",
               "https://www.builderonline.com/design/move-the-staircase-for-better-circulation-and-storage_o"),
    "sun": ("амьдрах өрөө нарны талд, угаалга, шат, агуулах хүйтэн талд", "BRANZ Level (Шинэ Зеланд; нарны тал нь тэнд хойд)",
            "https://www.level.org.nz/passive-design/location-orientation-and-layout/room-layout/"),
    "ratio": ("1:1, 1:1.41, 3:4, 2:3, 3:5, 1:2 харьцаа", "Палладио, өрөөний 7 харьцаа", "https://aboutscotland.co.uk/harmony/prop3.html"),
    "golden": ("1:1.618 илүү таалагддаг нь нэг туршилтаар батлагдаагүй; тиймээс жин нь бага", "PMC3485848", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3485848"),
}
# (түлхүүр, нэр, жин). "зөвлөмж" гэсэн шалгуурын босго нь JARVIS-ийн дадлагын тоо, норм биш.
CRITERIA = (("access", "Өрөө бүрд хувийн өрөөгөөр дамжихгүй хүрнэ", 16), ("area", "Өрөөний талбай", 14), ("stairs", "Шатны байрлал, хэмжээ", 14),
            ("sun", "Амьдрах өрөө нарны талд", 12), ("flow", "Коридор, танхимын эзлэх хувь", 10), ("light", "Цонхны талбай", 8),
            ("wet", "Нойтон өрөөнүүд нэг дор, дээр дээрээ", 8), ("link", "Гал тогоо, зочны өрөө ойр", 6), ("ratio", "Алтан харьцаа, сайн харьцаа", 8),
            ("load", "Хана дээрх хана, дамнурууны алслал", 4), ("store", "Хадгалах өрөө, агуулах", 6))
STORE_FROM = 90             # энэ нийт талбайгаас (м²) дээш айлд тусдаа агуулах хэрэгтэй гэж үзнэ (JARVIS-ийн зөвлөмж)
OPEN = "Зочны өрөө, гал тогоо"         # нэгдсэн өрөө (jarvis_condo-той ижил нэр)


@functools.lru_cache(maxsize=4000)
def _has(name, *keys):
    n = P._f(name)
    return any(P._f(k) in n for k in keys)


@functools.lru_cache(maxsize=4000)
def _is_bed(n):
    return P._kind(n) == "bed"


@functools.lru_cache(maxsize=4000)
def _is_wet(n):
    return P._kind(n) == "wet"


@functools.lru_cache(maxsize=4000)
def _living(n):
    return _has(n, "зочны өрөө", "гэр бүл", "зочин")


@functools.lru_cache(maxsize=4000)
def _habit(n):
    return _is_bed(n) or _living(n) or _has(n, "ажлын", "хоолны")


def _net(r, W, D):
    """Цэвэр (өргөн, гүн)."""
    e = 0.02
    own = {k: T if v is None else v for k, v in (r.get("edge") or {}).items()}      # хашаа руу харсан, айл хоорондын хана (jarvis_form)
    x0 = r["x"] + own.get("left", T if r["x"] < e else TI / 2)
    y0 = r["y"] + own.get("front", T if r["y"] < e else TI / 2)
    x1 = r["x"] + r["w"] - own.get("right", T if r["x"] + r["w"] > W - e else TI / 2)
    y1 = r["y"] + r["d"] - own.get("back", T if r["y"] + r["d"] > D - e else TI / 2)
    return max(0.0, x1 - x0), max(0.0, y1 - y0)


def ratio(r, W, D):
    w, d = _net(r, W, D)
    return max(w, d) / max(0.1, min(w, d))


def stair_need(storey):
    """(гишгүүрийн тоо, хамгийн бага цэвэр урт): хоёр марш, хоёр үзүүрт 0.9 м талбай, гишгэх ≥0.254 м."""
    n = max(4, math.ceil(storey / 0.17))
    return n, (math.ceil(n / 2) - 1) * 0.254 + 1.8


# (цэвэр хамгийн бага м², тохиромжтой доод, тохиромжтой дээд)
@functools.lru_cache(maxsize=4000)
def _area_goal(name):
    if _has(name, "гараж"):
        return 17, 20, 48
    if _living(name) and _has(name, "гал тогоо"):
        return 24, 27, 42
    if _living(name):
        return 16, 20, 34
    if _has(name, "мастер"):
        return 10, 14, 22
    if _is_bed(name):
        return 8, 11, 18
    if _has(name, "гал тогоо"):
        return 8, 10, 18
    if _has(name, "ажлын", "хоолны"):
        return 6, 8, 16
    if _has(name, "ариун цэвр", "жорлон"):
        return 1.6, 2.2, 4.5
    if _is_wet(name):
        return 3, 4, 8
    if _has(name, "техник"):
        return 2.5, 3.5, 8
    if _has(name, "үүдний"):
        return 3.5, 5, 10
    if P._kind(name) == "aux":
        return 1.5, 2, 8
    return 0, 0, 1e9


def _windows(lv, r, W, D):
    return [(o["side"], o["width"]) for o in lv["openings"] if o["type"] == "window" for s, a, b in P._outer_sides(r, W, D)
            if s == o["side"] and a <= o["pos"] + o["width"] / 2 <= b]


def _clip(v):
    return max(0.0, min(1.0, v))


def _mean(v, empty=1.0):
    return sum(v) / len(v) if v else empty


def score(plan):
    """{"total": 0-100, "parts": {түлхүүр: 0-1}, "facts": {түлхүүр: тайлбар}}. Аль ч айлын планд."""
    W, D, many = plan["w"], plan["d"], len(plan["levels"]) > 1
    small = 0.55 if plan.get("form") in ("cabin", "aframe") else 1.0      # зуслангийн байшинд өрөө жижиг байж болно
    gross = FM.area(plan) * len(plan["levels"])
    parts, facts = {}, {}
    # Хүрэх зам
    soft, hard = len(P.access_problems(plan, True)), len(P.access_problems(plan))
    parts["access"] = _clip(1 - 0.5 * hard - 0.15 * (soft - hard))
    facts["access"] = "бүх өрөө" if not soft else f"{soft} өрөөнд асуудалтай"
    # Талбай
    v, low = [], []
    for li, lv in enumerate(plan["levels"]):
        for r in lv["rooms"]:
            lo, a, b = _area_goal(r["name"])
            if not lo:
                continue
            lo, a = lo * small, a * small
            w, d = _net(r, W, D)
            q = w * d
            v.append(0.0 if q < lo else 0.6 + 0.4 * (q - lo) / max(0.1, a - lo) if q < a else 1.0 if q <= b else _clip(1 - 1.6 * (q - b) / b))
            if q < lo:
                low.append(f"{r['name']} {q:.1f} м²")
    parts["area"] = _clip(_mean(v) - 0.25 * len(low))
    facts["area"] = "жижиг: " + ", ".join(low[:3]) if low else "бүгд жишгээс дээш"
    # Нар: цонх нь аль зүгт
    v, south = [], 0
    for lv in plan["levels"]:
        for r in lv["rooms"]:
            if _habit(r["name"]):
                sides = {s for s, _ in _windows(lv, r, W, D)}
                v.append(1.0 if "front" in sides else 0.65 if sides & {"left", "right"} else 0.1 if sides else 0.0)
                south += "front" in sides
            elif _is_wet(r["name"]) or P.is_stair(r["name"]) or P._kind(r["name"]) == "aux":
                v.append(0.4 if r["y"] < 0.01 and not _has(r["name"], "гараж") else 1.0)
    parts["sun"] = _mean(v)
    n_hab = sum(_habit(r["name"]) for lv in plan["levels"] for r in lv["rooms"])
    facts["sun"] = f"{n_hab} амьдрах өрөөний {south} нь өмнө цонхтой"
    # Коридорын хувь
    circ = sum(r["w"] * r["d"] for lv in plan["levels"] for r in lv["rooms"] if P.is_circulation(r["name"]))
    share = circ / gross
    ok, bad = (0.20, 0.36) if many else (0.15, 0.30)
    parts["flow"] = _clip((bad - share) / (bad - ok))
    facts["flow"] = f"{share * 100:.0f}%" + (" (шаттай)" if many else "")
    # Гэрэл
    v = []
    for lv in plan["levels"]:
        for r in lv["rooms"]:
            if _habit(r["name"]) or _has(r["name"], "гал тогоо"):
                w, d = _net(r, W, D)
                v.append(_clip(sum(x for _, x in _windows(lv, r, W, D)) * WIN_H / max(0.1, w * d) * 8))
    parts["light"] = _mean(v)
    facts["light"] = f"{sum(x >= 0.99 for x in v)}/{len(v)} өрөө 1/8-аас дээш"
    # Нойтон өрөө
    v, up = [], 0
    for li, lv in enumerate(plan["levels"]):
        wet = [r for r in lv["rooms"] if _is_wet(r["name"]) or _has(r["name"], "гал тогоо", "техник")]
        for r in wet:
            if _is_wet(r["name"]):
                if li:
                    below = [q for q in plan["levels"][li - 1]["rooms"] if _is_wet(q["name"]) or _has(q["name"], "гал тогоо", "техник")]
                    over = max([_over(r, q) for q in below] or [0]) / (r["w"] * r["d"])
                    v.append(_clip(over * 1.5))
                    up += over > 0.3
                else:
                    v.append(1.0 if any(q is not r and b - a > 0.5 for q in wet for _, _, a, b in P._shared(r, q, 0.05)) else 0.4)
    parts["wet"] = _mean(v, 0.0)            # угаалгын өрөөгүй байшинд бүтэн оноо өгөхгүй
    facts["wet"] = "угаалгын өрөө, жорлон алга" if not v else "дээд угаалгын өрөө доод нойтон өрөөн дээр" if up else "нэг бүлэгт" if parts["wet"] > 0.9 else "тархсан"
    # Гал тогоо - зочны өрөө
    g = plan["levels"][0]["rooms"]
    kit, liv = [r for r in g if _has(r["name"], "гал тогоо")], [r for r in g if _living(r["name"])]
    if kit and liv and kit[0] is not liv[0]:
        a, b = kit[0], liv[0]
        gap = max(max(a["x"], b["x"]) - min(a["x"] + a["w"], b["x"] + b["w"]), max(a["y"], b["y"]) - min(a["y"] + a["d"], b["y"] + b["d"]), 0)
        parts["link"] = _clip(1 - gap / 4)
        facts["link"] = "хажуу хажуудаа" if gap < 0.1 else f"{gap:.1f} м зайтай"
    else:
        away = not kit and any(_has(r["name"], "гал тогоо") for lv in plan["levels"] for r in lv["rooms"])
        parts["link"], facts["link"] = (0.5, "гал тогоо өөр давхарт") if away else (0.0, "гал тогоо алга") if not kit else (1.0, "нэг орон зай") if liv else (0.5, "зочны өрөө алга")
    # Харьцаа: алтан харьцаа, эсвэл Палладиогийн харьцаанд ойр
    v, gold = [], []
    for li, lv in enumerate(plan["levels"]):
        for r in lv["rooms"]:
            if _habit(r["name"]) or _has(r["name"], "гал тогоо"):
                q = ratio(r, W, D)
                near = max(_clip(1 - abs(q - PHI) / 0.35), 0.85 * max(_clip(1 - abs(q - p) / 0.2) for p in (1.0, 4 / 3, 2 ** 0.5, 1.5, 5 / 3)))
                v.append(near if q <= 2.05 else 0.0)
                if abs(q - PHI) <= 0.08:
                    gold.append(r["name"])
    parts["ratio"] = _mean(v)
    facts["ratio"] = f"{len(gold)}/{len(v)} өрөө 1:1.62-т ойр" + (f" ({', '.join(sorted(set(gold)))})" if gold else "")
    # Даацын хана, алслал
    spans = [min(_net(r, W, D)) for lv in plan["levels"] for r in lv["rooms"]]
    v = [1.0 if max(spans) <= 6 else 0.3]
    if many:
        low_w = [x for x in P.interior_walls(plan["levels"][0], W, D)[0]]
        for lv in plan["levels"][1:]:
            tot = on = 0.0
            for o, c, a, b in P.interior_walls(lv, W, D)[0]:
                tot += b - a
                on += sum(max(0, min(b, q) - max(a, p)) for o2, c2, p, q in low_w if o2 == o and abs(c2 - c) < 0.1)
            v.append(_clip(on / max(0.1, tot) * 1.3))
    parts["load"] = _mean(v)
    facts["load"] = f"хамгийн урт алслал {max(spans):.1f} м"
    # Агуулах
    if gross >= STORE_FROM:
        names = [r["name"] for lv in plan["levels"] for r in lv["rooms"]]
        real, closet = any(_has(n, "хадгал", "агуулах", "гардероб") for n in names), any(_has(n, "хувцас") for n in names)
        parts["store"] = 1.0 if real else 0.5 if closet else 0.0
        facts["store"] = "бий" if real else "зөвхөн хувцасны өрөө" if closet else "алга"
    # Шат
    if many:
        parts["stairs"], facts["stairs"] = _stairs(plan)
    weights = {k: w for k, _, w in CRITERIA if k in parts}
    total = 100 * sum(parts[k] * w for k, w in weights.items()) / sum(weights.values())
    return {"total": round(total, 1), "parts": parts, "facts": facts}


def _over(a, b):
    return max(0, min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])) * max(0, min(a["y"] + a["d"], b["y"] + b["d"]) - max(a["y"], b["y"]))


def _stairs(plan):
    """Шатны оноо: голдоо ойр, орох хаалганд ойр ч шууд харалдаа биш, хүйтэн талд, хэмжээ нь хүрэлцэнэ, хаалга богино талд."""
    W, D, lv = plan["w"], plan["d"], plan["levels"][0]
    st = next((r for r in lv["rooms"] if P.is_stair(r["name"])), None)
    if st is None:
        return 0.0, "шат алга"
    cx, cy = st["x"] + st["w"] / 2, st["y"] + st["d"] / 2
    centre = _clip(1 - abs(cx - W / 2) / (W / 2))
    door = next((o for o in lv["openings"] if o["type"] == "door"), None)
    dx, dy = {"front": (lambda p: (p, 0)), "back": (lambda p: (p, D)), "left": (lambda p: (0, p)), "right": (lambda p: (W, p))}[door["side"]](
        door["pos"] + door["width"] / 2) if door else (W / 2, 0)
    walk = abs(cx - dx) + abs(cy - dy)
    near = _clip(1.6 - walk / (0.6 * (W + D)))
    outer = 1.0 if P._outer_sides(st, W, D) else 0.4                  # цонхтой байж болно
    north = 1.0 if cy > D / 2 else 0.5
    n, need = stair_need(plan["storey"])
    a, b = _net(st, W, D)
    size = 1.0 if max(a, b) >= need - 0.01 and min(a, b) >= 1.9 else 0.0
    ends = []
    for lv2 in plan["levels"]:
        for i, j, (o, c, p, q) in P.door_links(lv2, W, D):
            r = next((lv2["rooms"][k] for k in (i, j) if P.is_stair(lv2["rooms"][k]["name"])), None)
            if r:
                ends.append((o == "h") != (r["w"] > r["d"]))
    end = _mean([1.0 if e else 0.3 for e in ends], 0.0)
    what = "голд" if centre > 0.7 else "голдоо ойр" if centre > 0.45 else "захад"
    fact = f"{what}, {'хойд' if cy > D / 2 else 'өмнө'} талд, хаалганаас {walk:.0f} м, " + (
        f"{n} гишгүүр багтана" if size else f"урт нь {max(a, b):.1f} м, {need:.1f} м хэрэгтэй")
    return 0.25 * centre + 0.15 * near + 0.1 * outer + 0.1 * north + 0.25 * size + 0.15 * end, fact


# ---------- Хувилбар гаргах ----------
def _fill(items, depth, total):
    """Эгнээний өрөөнүүдийн өргөн. items: [(нэр, хамгийн бага өргөн, зорилтот м², уян)]. Багтахгүй бол None."""
    if not items:
        return [] if total < 0.01 else None
    base = [max(m, a / depth) for _, m, a, _ in items]
    low = [m for _, m, _, _ in items]
    extra = total - sum(base)
    if extra < -1e-6:
        room = sum(b - m for b, m in zip(base, low))
        if room < -extra - 1e-6:
            return None
        base = [b + extra * (b - m) / room for b, m in zip(base, low)]
    else:
        extra, flex = max(0.0, extra), sum(f for *_, f in items)
        if not flex:
            return None if extra > 0.6 else [b + extra / len(base) for b in base]
        base = [b + extra * f / flex for b, (*_, f) in zip(base, items)]
    out = [round(b, 1) for b in base]
    k = max(range(len(out)), key=lambda i: (items[i][3], out[i]))
    out[k] = round(out[k] + total - sum(out), 2)
    return out if all(o >= m - 0.06 for o, m in zip(out, low)) else None


def _item(name, kit=3.3):
    """(нэр, хамгийн бага өргөн, зорилтот м² (гадна хэмжээ), сул зай авах жин)."""
    if name == OPEN:
        return name, 4.4, 34, 3
    for keys, row in ((("зочны өрөө",), (3.9, 27, 3)), (("мастер",), (3.2, 19, 2)), (("унтлаг",), (2.9, 15, 1.6)), (("гал тогоо",), (kit, 16, 1.6)),
                      (("гэр бүл",), (3.2, 16, 2)), (("ажлын", "хоолны"), (2.6, 11, 0.8)), (("үүдний",), (1.8, 7.5, 0.15)), (("шат",), (2.4, 0, 0)),
                      (("угаал",), (2.4, 7, 0.1)), (("ариун",), (1.5, 3.5, 0)), (("техник",), (1.6, 6, 0.1)), (("хадгал", "хувцас"), (1.7, 5, 0.1))):
        if _has(name, *keys):
            return (name,) + row
    return name, 1.8, 6, 0.2


LEG = 1.3                   # гаражийн ард гарах коридорын салааны өргөн
OWN_BATH = "Хувийн угаалгын өрөө"      # зөвхөн мастер унтлагын өрөөнөөс ордог
BACK = {"Ариун цэврийн өрөө": "Агуулах", "Угаалгын өрөө": "Хувцасны өрөө"}      # урд нь нойтон өрөө, ард нь хажуугийн өрөөнөөс ордог агуулах


def _front_d(pair):
    """"A+B" хос өрөөний коридор талын өрөөний гүн."""
    return 1.9 if "Ариун" in pair else 2.5 if "Агуулах" in pair else 2.8


@functools.lru_cache(maxsize=20000)
def _band(names, x0, x1, y0, y1, corridor_low, kit=3.3):
    """Нэг эгнээ → өрөөнүүд. "A+B": A нь коридор талд, B нь ард нь."""
    if any("+" in n and y1 - y0 - _front_d(n) < 1.4 for n in names):
        return None
    got = _fill([_item(n, kit) if "+" not in n else (n, 2.1 if "Ариун" in n else 2.5 if "Агуулах" in n else 2.6, 0, 0) for n in names], y1 - y0, x1 - x0)
    if got is None:
        return None
    out, x = [], x0
    for n, w in zip(names, got):
        if "+" in n:
            a, b = n.split("+")
            f = _front_d(n)
            ya, yb = (y0, y0 + f) if corridor_low else (y1 - f, y0)
            out.append(dict(name=a, x=x, y=ya, w=w, d=f))
            out.append(dict(name=b, x=x, y=yb, w=w, d=y1 - y0 - f))
        else:
            out.append(dict(name=n, x=x, y=y0, w=w, d=y1 - y0))
        x = round(x + w, 2)
    for r in out:
        for k in ("x", "y", "w", "d"):
            r[k] = round(r[k], 2)
    return out


def _with_corridor(south, north, W, D, s, c, garage=False):
    """Коридор нэмж, хоёр үзүүрт өмнө эсвэл хойд захын өрөөг коридорын төгсгөл рүү сунгаж богиносгосон хувилбарууд."""
    for left in ("", "S", "N"):
        for right in ("",) if garage else ("", "S", "N"):         # гараж руу коридорын үзүүрээс орно
            a, b = 0.0, W
            S, N = [dict(r) for r in south], [dict(r) for r in north]
            ok = True
            for end, at in ((left, 0), (right, -1)):
                if not end:
                    continue
                r, other = (S[at], N) if end == "S" else (N[at], S)
                if not (_habit(r["name"]) or _has(r["name"], "гал тогоо")) or (end == "N" and r["y"] > s + c + 0.01):
                    ok = False
                    break
                r["d"] = round(r["d"] + c, 2)
                if end == "N":
                    r["y"] = s
                if at == 0:
                    a = r["x"] + r["w"]
                else:
                    b = r["x"]
            if not ok or b - a < 1.5:
                continue
            for r in S + N:         # коридорт тулж байсан өрөө бүр ≥1.25 м-ээр тулсан хэвээр
                touch = abs(r["y"] + r["d"] - s) < 0.01 or abs(r["y"] - s - c) < 0.01
                if touch and min(b, r["x"] + r["w"]) - max(a, r["x"]) < 1.25 and not (_has(r["name"], "гал тогоо") and any(
                        _living(q["name"]) and q["d"] > s and min(q["x"] + q["w"], r["x"] + r["w"]) - max(q["x"], r["x"]) > 1.25 for q in S)):
                    ok = False      # (гал тогоо зочны өрөөнөөс орж болно)
            if ok:
                yield S + N + [dict(name="Коридор", x=round(a, 2), y=s, w=round(b - a, 2), d=c)]


def _openings(rooms, W, D, ground, blind=(), door="front"):
    """Орох хаалга, цонх: амьдрах өрөөнд шалны ~1/7, өмнө талыг түрүүлж; нойтон, шатны өрөөнд жижиг."""
    ops = []

    def add(kind, side, a, b, width, at=None):
        L = W if side in ("front", "back") else D
        lo, hi = max(a + 0.2, 0.7), min(b - 0.2, L - 0.7)
        width = round(min(width, hi - lo), 1)
        if width < (0.9 if kind == "door" else 0.6):
            return 0
        pos = (lo + hi - width) / 2 if at is None else min(max(at, lo), hi - width)
        ops.append(dict(type=kind, side=side, pos=round(pos, 2), width=width))
        return width
    def outer(r):
        """Гадна талууд; blind талд (хөрш айл) цонхгүй. Жигүүрийн гадна булангаас цонхыг холдуулна."""
        out, own = [], {k for k, v in (r.get("edge") or {}).items() if v is None}
        for s, a, b in P._outer_sides(r, W, D):
            lo, hi = ("left", "right") if s in ("front", "back") else ("front", "back")
            out.append((s, a + (0.35 if lo in own else 0), b - (0.35 if hi in own else 0)))
        return [t for t in out if t[0] not in blind or t[0] == door and _has(r["name"], "үүдний")]
    for r in rooms:
        sides = sorted(outer(r), key=lambda t: ("front", "right", "left", "back").index(t[0]))
        w, d = _net(r, W, D)
        if _has(r["name"], "гараж"):
            s, a, b = sides[0]
            wdt = 5.0 if b - a >= 6.2 else 2.6
            ops.append(dict(type="garage", side=s, pos=round((a + b - T + TI / 2 - wdt) / 2, 2), width=wdt, height=P.GARAGE_H))
        elif ground and _has(r["name"], "үүдний"):
            for s, a, b in sides:
                if s == door:
                    add("door", s, a, b, 1.0)
        elif _habit(r["name"]) or _has(r["name"], "гал тогоо"):
            need = max(w * d / 7, r["w"] * r["d"] / 7.9) / WIN_H
            for s, a, b in sides:
                if need > 2.45 and b - a > 5.6:         # урт хананд хоёр цонх
                    for p, q in ((a, (a + b) / 2), ((a + b) / 2, b)):
                        need -= add("window", s, p, q, min(2.4, math.ceil(need * 5) / 10) if p == a else max(1.0, min(2.4, math.ceil(need * 10) / 10)))
                elif need > 0.25:
                    need -= add("window", s, a, b, max(1.0, min(2.4, math.ceil(need * 10) / 10)))
        elif sides and (P.is_stair(r["name"]) or _is_wet(r["name"]) or _has(r["name"], "техник")):
            s, a, b = sides[-1]
            add("window", s, a, b, 1.2 if P.is_stair(r["name"]) else 0.6)
    return ops


def _orders(names):
    return sorted(set(itertools.permutations(names)))


def _depths(D, stair_len):
    """(өмнө эгнээний гүн, коридор). Хойд эгнээнд босоо шат багтах эсэхээс хамаарч."""
    out = set()
    c = 1.5 if D >= 11.5 else 1.3
    for s in (3.4, 3.8, 4.2, 4.6, 5.0, 5.4):
        if 2.6 <= round(D - s - c, 2) <= (5.4 if D < 11.5 else 6.1):
            out.add((s, c))
    if stair_len:           # шатанд яг хүрэлцэх хойд эгнээ
        s = math.floor((D - c - stair_len) * 10) / 10
        if 3.2 <= s <= 5.4:
            out.add((s, c))
    return sorted(out)


def _rooms(S, N, W, D, s, c, garage, fixed):
    """Эгнээнүүдээс нэг давхрын өрөөнүүдийн хувилбарууд."""
    if fixed:
        N = N + [dict(name="Шат", x=fixed[0], y=round(s + c, 2), w=fixed[1], d=round(D - s - c, 2))]
    N = sorted(N, key=lambda r: (r["x"], r["y"]))
    for rooms in _with_corridor(S, N, W, D, s, c, bool(garage)):
        if garage and garage[2:] == ("wing",):      # гаражийн ард зочны унтлагын өрөө, угаалга, техник; коридорын салаагаар орно
            g = round(max(garage[1], s + c), 2)
            if D - g < 5.4:         # угаалга 2.1, унтлагын өрөө ≥3.3 м
                continue
            yield rooms + [dict(name="Коридор", x=round(W - LEG, 2), y=round(s + c, 2), w=LEG, d=round(D - s - c, 2)), dict(name="Гараж", x=W, y=0.0, w=garage[0], d=g),
                           dict(name="Угаалгын өрөө", x=W, y=g, w=2.7, d=2.1), dict(name="Техникийн өрөө", x=round(W + 2.7, 2), y=g, w=round(garage[0] - 2.7, 2), d=2.1),
                           dict(name="Унтлагын өрөө", x=W, y=round(g + 2.1, 2), w=garage[0], d=round(D - g - 2.1, 2))]
            continue
        if garage:              # гараж баруун талд; ард нь үлдсэн зайд бойлерын өрөө
            g = (garage[0], max(garage[1], s + c))      # коридорын үзүүр гаражид бүтэн тулна
            g = g if D - g[1] >= 1.8 else (garage[0], D)
            rooms = rooms + [dict(name="Гараж", x=W, y=0.0, w=g[0], d=round(g[1], 2))]
            if g[1] < D:
                rooms.append(dict(name="Техникийн өрөө", x=W, y=round(g[1], 2), w=g[0], d=round(D - g[1], 2)))
        yield rooms


def _search(programs, W, D, s, c, full, garage=None, fixed=None, keep=6, kit=3.3):
    """Нэг давхрын хамгийн сайн keep хувилбар: [(хурдан оноо, өрөөнүүд)]. programs: {(өмнө, хойд)}; W: гаражгүй өргөн."""
    out = []
    E = round(W - LEG, 2) if garage and garage[2:] == ("wing",) else W      # хойд эгнээний баруун зах
    for south, north in programs:
        Ss = sorted(((_fast(b, full, D), k, b) for k, o in enumerate(_mirror_free(south) if not fixed and not garage else _orders(south))
                     for b in [_band(tuple(o), 0.0, W, 0.0, s, False, kit)] if b), key=lambda t: -t[0])[:8]
        if not Ss:
            continue
        Ns = []
        for left, right in (_split(north) if fixed else ((o, None) for o in _orders(north))):
            if not _back_ok(left, right or ()):
                continue
            if fixed:
                a = _band(tuple(left), 0.0, fixed[0], round(s + c, 2), D, True, kit)
                b = _band(tuple(right), round(sum(fixed), 2), E, round(s + c, 2), D, True, kit) if a is not None else None
                if b is None:
                    continue
                band = a + b
            else:
                band = _band(tuple(left), 0.0, E, round(s + c, 2), D, True, kit)
                if band is None:
                    continue
            Ns.append((_fast(band, full, D), len(Ns), band))
        Ns.sort(key=lambda t: -t[0])
        for _, _, S in Ss:
            for _, _, N in Ns[:14]:
                if any(r["w"] * r["d"] > 15 and (_is_wet(r["name"]) or _has(r["name"], "хадгал", "хувцас")) for r in N):
                    continue
                for rooms in _rooms(S, N, W, D, s, c, garage, fixed):
                    out.append((_fast(rooms, full, D), len(out), rooms))
    out.sort(key=lambda t: -t[0])
    return [r for _, _, r in out[:keep]]


def _plan(W, D, levels, storey, roof):
    return dict(w=W, d=D, floors=len(levels), storey=storey, wall=T, roof=roof, purpose="house", structure="masonry", occupants=0, notes=[], luxury=False, isle=True, levels=levels)


def _programs(floors, beds, office, garage, small=0):
    """({(1-р давхрын өмнө, хойд)}, {(2-р давхрын өмнө, хойд)}) өрөөний бүрдэл.
    small: 2 давхарт -1 бол том дээд давхарт ажлын өрөө нэмнэ, 1 бол гал тогоог өмнө эгнээнд тавьсан бүрдлийг нэмнэ; нэг давхарт 1 бол хоёр дахь ариун цэврийн өрөөгүй, 2 бол техникийн өрөө ч үгүй."""
    bed = lambda n, master=True: (("Мастер унтлагын өрөө",) if n and master else ()) + ("Унтлагын өрөө",) * (n - (1 if master and n else 0))
    hall, live, kit, wc, bath = "Үүдний танхим", "Зочны өрөө", "Гал тогоо", "Ариун цэврийн өрөө", "Угаалгын өрөө"
    pair = lambda n: n + "+" + BACK[n]
    tech = () if garage or small > 1 else ("Техникийн өрөө",)
    extra = ("Ажлын өрөө",) if office else ()
    low, up = set(), set()
    if floors == 1:
        for k in range(beds + 1):
            b = bed(beds)
            for w in (bath, pair(bath), bath + "+Агуулах"):       # ардах агуулах руу гал тогооноос орно
                wet = (w,) + ((wc,) if beds >= 3 and not small else ())
                for ex_s, ex_n in ((extra, ()), ((), extra)):
                    for store in ((), ("Хадгалах өрөө",)):
                        low.add(((hall, live) + b[:k] + ex_s, (kit,) + tech + wet + b[k:] + ex_n + store))
                        low.add(((hall, OPEN) + b[:k] + ex_s, tech + wet + b[k:] + ex_n + store))
        return {(a, b) for a, b in low if len(b) <= 6 and len(a) <= 5}, up
    down = bed(1, False) if beds >= 4 else ()
    over = bed(beds - len(down))
    for ex_s, ex_n in ((extra + down, ()), (extra, down), (down, extra), ((), extra + down), (extra + down + ("Хоолны өрөө",), ()),
                       (extra + ("Хоолны өрөө",), down)):
        for w in (wc, pair(wc)):
            low.add(((hall, live) + ex_s, (kit, w) + tech + ex_n))
            if small:
                low.add(((hall, live, kit) + ex_s, (w,) + tech + ex_n))      # хэвтээ шат хойд эгнээг эзлэхэд гал тогоо урд
    big = ((("Гэр бүлийн өрөө",), ("Ажлын өрөө",)), (("Гэр бүлийн өрөө",), ("Ажлын өрөө", "Хадгалах өрөө"))) if small < 0 and not office else ()
    for k in range(max(0, len(over) - 3), len(over) + 1):
        for w in (bath, pair(bath)):
            for more_s, more_n in (((), ()), ((), ("Хадгалах өрөө",)), (("Гэр бүлийн өрөө",), ()), ((), ("Гэр бүлийн өрөө",)),
                                   ((), ("Гэр бүлийн өрөө", "Хадгалах өрөө")), (("Гэр бүлийн өрөө",), ("Хадгалах өрөө",))) + big:
                up.add((over[:k] + more_s, (w,) + over[k:] + more_n))
    return low, {(a, b) for a, b in up if a and len(b) <= 5}


def _wish_programs(beds, wish):
    """Хэрэглэгчийн үзүүлсэн байшингийн өрөөний бүрдлээр: нэг давхарт задгай өдрийн хэсэг, дээд давхарт мастер хувийн угаалгатай.
    wish: {"down": 1-р давхрын унтлагын өрөө, "wing": гаражийн ард, "dining", "ensuite", "lounge", "study"}."""
    kit, wc, bath, bed = "Гал тогоо", "Ариун цэврийн өрөө", "Угаалгын өрөө", "Унтлагын өрөө"
    day = ("Үүдний танхим", "Зочны өрөө") + (("Хоолны өрөө",) if wish.get("dining") else ())
    low, up = set(), set()
    room = (bed,) * (0 if wish.get("wing") else wish.get("down", 0)) + (("Ажлын өрөө",) if wish.get("study") else ())
    for w in (wc, wc + "+" + BACK[wc]):
        for k in range(len(room) + 1):
            for t in ((),) if wish.get("garage") else (("Техникийн өрөө",),):
                low.add((day + room[:k], (kit, w) + t + room[k:]))
    more = beds - wish.get("down", 0) - 1
    baths = ((bath + "+" + OWN_BATH,),) if wish.get("ensuite") else ((bath,), (bath + "+" + BACK[bath],))
    live = ("Гэр бүлийн өрөө",) if wish.get("lounge") else ()
    for w in baths:
        for k in range(more + 1):
            for extra in ((), ("Хувцасны өрөө",), ("Хадгалах өрөө",), ("Хувцасны өрөө", "Хадгалах өрөө")):
                for a, b in ((live, ()), ((), live)) if live else (((), ()),):
                    up.add((a + (bed,) * k, w + ("Мастер унтлагын өрөө",) + (bed,) * (more - k) + b + extra))
                    if not wish.get("ensuite"):
                        up.add((a + ("Мастер унтлагын өрөө",) + (bed,) * k, w + (bed,) * (more - k) + b + extra))
    return low, {(a, b) for a, b in up if a and len(b) <= 5}


def _split(names):
    """Шатны зүүн, баруун талын өрөөнүүдийн бүх хуваарилалт."""
    for order in _orders(names):
        for k in range(len(order) + 1):
            yield list(order[:k]), list(order[k:])


def fits(W, D, floors, beds, garage=0):
    return floors in (1, 2) and 8.5 <= W - _garage_w(garage) and W <= 24 and 8 <= D <= 13 and D <= W * 1.12 and 1 <= beds <= 5


def _garage_w(cars):
    """Гаражийн өргөн: машин бүрт ~3 м ба хажуугийн зай."""
    return {0: 0.0, 1: 4.0, 2: 6.6}[min(cars, 2)]


def design(*a, **k):
    """_design: гал тогоонд хоолны ширээ багтах өргөнөөр (3.3 м), тийм схем олдохгүй бол 3.0 м-ээр."""
    items = _design(*a, **k)
    if items and items[0][1]["total"] >= 90:
        return items
    return _ranked(items + _design(*a, **k, kit=3.0))[:k.get("top", 3)]


def _design(W, D, floors=1, beds=3, office=False, garage=0, storey=3.0, roof="gable", top=3, wish=None, joined=None, kit=3.3):
    """Хамгийн сайн хувилбарууд: [(план, үнэлгээ)], оноогоор буурна; шатны байр (нэг давхарт өрөөний дараалал) нь өөр өөр.
    garage: машины тоо. wish: _wish_programs-ийн бүрдэл (2 давхарт); "like"(план) 0-1 нь үзүүлсэн зурагтай ойр байрлалыг илүүд үзнэ. Тохирох схем олдохгүй бол [].
    joined: нэг давхарт True = гал тогоо, зочны өрөө нэг өрөөнд, False = тусдаа, None = аль ч байж болно."""
    if not fits(W, D, floors, beds, garage):
        return []
    need = stair_need(storey)[1] + T + TI / 2
    gw = _garage_w(garage)
    box, inner = ((gw, 6.4) if garage else None), round(W - gw, 2)
    low, up = _programs(floors, beds, office, garage, 1 if floors == 2 and (D < 10 or inner < 11) else -1 if W * D > 150 else 0)
    like = None
    if wish and floors == 2:
        wing = bool(garage and wish.get("down") == 1 and D - 6.4 >= 5.4 and inner >= 9.5)
        low, up = _wish_programs(beds, dict(wish, wing=wing, garage=garage))
        like, box = wish.get("like"), box + ("wing",) if wing else box
    found = {}

    def level(rooms, ground):
        return dict(rooms=rooms, openings=_openings(rooms, W, D, ground))
    if floors == 1:
        for small in (0, 1, 2):
            for s, c in _depths(D, None):
                for rooms in _search(_programs(1, beds, office, garage, small)[0], inner, D, s, c, W, box, keep=40, kit=kit):
                    if joined is not None and joined != any(r["name"] == OPEN for r in rooms):
                        continue
                    _keep(found, _plan(W, D, [level(rooms, True)], storey, roof), _layout_key(rooms))
            if found:
                break
        return _best(found, top)
    for s, c in _depths(D, need):
        n = round(D - s - c, 2)
        if n < 2.4:
            continue
        sw = 2.5 if n >= need - 0.01 else round(need + 0.1, 1)       # босоо, эсвэл (гүехэн эгнээнд) хэвтээ шат
        spots = sorted({round(x, 1) for x in [0.0, inner - sw, (inner - sw) / 2] + [float(k) for k in range(2, int(inner - sw - 1))]})
        for x in spots:
            a = _search(low, inner, D, s, c, W, box, (x, sw), 4, kit)
            b = _search(up, W, D, s, c, W, None, (x, sw), 5, kit) if a else []
            A, B = ([lv for lv in ls if _reach(lv, W, D)] for ls in ([level(r, True) for r in a], [level(r, False) for r in b]))
            for p, q in itertools.product(A, B):
                _keep(found, _plan(W, D, [p, q], storey, roof), round(x / 2.5), like)
    return _best(found, top, like)


def _layout_key(rooms):
    """Өөр байрлал гэж тооцох шинж: өмнө эгнээний амьдрах өрөөнүүдийн дараалал, хойд талд гал тогоо аль талд, аль өрөөнүүд байгаа."""
    row = [r["name"] for r in sorted(rooms, key=lambda r: r["x"]) if r["y"] < 0.01 and _habit(r["name"])]
    kit = next((r for r in rooms if _has(r["name"], "гал тогоо")), None)
    mid = max(r["x"] + r["w"] for r in rooms) / 2
    return tuple(row), kit is not None and kit["x"] + kit["w"] / 2 > mid


def signature(plan):
    """Планы өрөөний байрлалын таних тэмдэг (нэр, байрлал 0.5 м-ээр бүдүүвчилсэн)."""
    return "|".join(f"{li}:{r['name']}@{round(r['x'] * 2)},{round(r['y'] * 2)}" for li, lv in enumerate(plan["levels"]) for r in sorted(lv["rooms"], key=lambda r: (r["y"], r["x"])))


class Layouts:
    """Ижил хэмжээтэй байшин дахин хүсэхэд өмнөхөөс өөр байрлал өгнө. data/layout_history.json: зөвхөн өрөөний байрлал."""
    WITHIN = 11             # хамгийн сайнаас ихдээ ийм оноогоор дутуу хувилбарыг ээлжинд оруулна

    def __init__(self, data_dir):
        self.path = Path(data_dir) / "layout_history.json"

    def _read(self):
        try:
            return [k for k in json.loads(self.path.read_text(encoding="utf-8")) if isinstance(k, str)]
        except (OSError, ValueError, TypeError):
            return []

    def order(self, items, top=3):
        """(хувилбарууд, өмнө зурсан байрлалыг тойрсон эсэх): эхнийх нь ойртоогүй буюу хамгийн эрт зурсан байрлал."""
        if not items:
            return items, False
        last = {k: i for i, k in enumerate(self._read())}
        best = items[0][1]["total"]
        pool = [t for t in items if t[1]["total"] >= best - self.WITHIN]
        prev = set(max(last, key=last.get).split("|")) if last else set()

        def alike(t):           # сүүлд зурсантай ижил байрандаа үлдэх өрөөний хувь: бараг адил нь сүүлд ээлжилнэ
            now = signature(t[0]).split("|")
            return sum(x in prev for x in now) / len(now)
        first = min(pool, key=lambda t: (last.get(signature(t[0]), -1), alike(t) > 0.3))        # тэнцвэл жагсаалтын түрүүнийх
        rest = sorted((t for t in items if t is not first), key=lambda t: signature(t[0]) in last)      # зураагүй нь түрүүнд
        return [first] + rest[:top - 1], signature(items[0][0]) in last and first is not items[0]

    def add(self, plan):
        try:
            self.path.write_text(json.dumps((self._read() + [signature(plan)])[-200:], ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass


def _ranked(items):
    """Оноо их, ор, буйдан, хоолны ширээ нь багтсан нь түрүүнд; ижил байрлал давтагдахгүй."""
    seen = {signature(t[0]): t for t in reversed(items)}
    return sorted(seen.values(), key=lambda t: (_drawn(t[0]) or 0) - _worth(*t, None))


def choices(*a, **k):
    """design()-ийн олон хувилбар: задгай (гал тогоо, зочны өрөө нэг) байрлалыг ч оруулна."""
    items = design(*a, **dict(k, top=8))
    if items and (a[2] if len(a) > 2 else k.get("floors", 1)) == 1 and not any(r["name"] == OPEN for p, _ in items for r in p["levels"][0]["rooms"]):
        items += design(*a, **dict(k, top=2, joined=True))
    items = _ranked(items)
    full = [t for t in items if (_drawn(t[0]) or 0) < 4]       # ор, буйдан, хоолны ширээ бүгд багтсан
    return full if len(full) >= 3 and full[0] is items[0] else items       # багтаагүйг ээлжид оруулахгүй


def _reach(lv, W, D):
    """Давхрын өрөө бүр коридортой холбогдсон эсэх: үгүй бол хослуулж оноо бодохгүй."""
    seen, todo = set(), [0]
    links = P.door_links(lv, W, D) + P.open_links(lv)
    while todo:
        i = todo.pop()
        if i not in seen:
            seen.add(i)
            todo += [b if a == i else a for a, b, _ in links if i in (a, b)]
    return len(seen) == len(lv["rooms"])


def _mirror_free(names):
    """Дарааллууд; толин тусгалыг нь хасна (тэгш хэмтэй хувилбар ижил оноотой)."""
    seen = set()
    for o in _orders(names):
        if o[::-1] not in seen:
            seen.add(o)
            yield o


def _back_ok(*groups):
    """Нойтон өрөөний ардах агуулах, хувцасны өрөөний хажууд түүнд орох гал тогоо эсвэл унтлагын өрөө байх ёстой."""
    for g in groups:
        for i, n in enumerate(g):
            if "+" in n:
                want = ("гал тогоо",) if "Агуулах" in n else ("мастер",) if OWN_BATH in n else ("унтлаг",)
                if not any(_has(g[k], *want) for k in (i - 1, i + 1) if 0 <= k < len(g)):
                    return False
    return True


def _fast(rooms, W, D):
    """Хурдан ойролцоо оноо: талбай, харьцаа, нар, коридор."""
    v = 0.0
    k = 0
    for r in rooms:
        lo, a, b = _area_goal(r["name"])
        w, d = _net(r, W, D)
        q = w * d
        if lo:
            v += -2.0 if q < lo else (q - lo) / max(0.1, a - lo) * 0.4 + 0.6 if q < a else 1.0 if q <= b else max(0.0, 1 - 1.6 * (q - b) / b)
            k += 1
        if _habit(r["name"]):
            rr = max(w, d) / max(0.1, min(w, d))
            v += (0.5 if r["y"] < 0.01 else 0.1) + 0.3 * _clip(1 - abs(rr - PHI) / 0.6) - (0.8 if rr > 2.05 else 0)
        if r["name"] == "Коридор":
            v -= r["w"] * r["d"] / (W * D) * 6
    kit, liv = (next((r for r in rooms if _has(r["name"], n)), None) for n in ("гал тогоо", "зочны өрөө"))
    if kit and liv:
        v += 0.6 * _clip(min(kit["x"] + kit["w"], liv["x"] + liv["w"]) - max(kit["x"], liv["x"]))
    if W * D >= STORE_FROM and any(_has(r["name"], "хадгал", "агуулах") for r in rooms):
        v += 1.0
    return v / max(1, k)


BED_MIN = 9.0               # норм 8 м²; 9 м²-аас бага унтлагын өрөөг зургийн шалгалт анхааруулдаг тул өөр арга байвал сонгохгүй


def tight(plan):
    """Жишгээс жижиг өрөөнүүд (цэвэр м²): {(давхар, нэр): [талбай, ...]}."""
    out = {}
    for li, lv in enumerate(plan["levels"]):
        for r in lv["rooms"]:
            w, d = _net(r, plan["w"], plan["d"])
            if w * d < (BED_MIN if _is_bed(r["name"]) else _area_goal(r["name"])[0]) - 0.05:
                out.setdefault((li, r["name"]), []).append(round(w * d, 1))
    return out


def squeezed(new, old):
    """Засварын дараа шинээр хэт жижиг болсон өрөөнүүд: ["Унтлагын өрөө 8.0 м²"]. Өмнө нь ч жижиг байсныг тоохгүй."""
    if new.get("purpose", "house") not in ("house", "apartment") or old.get("purpose", "house") not in ("house", "apartment"):
        return []
    was = tight(old)
    return [f"{k[1]} {a:g} м²" for k, v in tight(new).items() for a in sorted(v)[:max(0, len(v) - len(was.get(k, ())))]]


def _worth(plan, q, like):
    return q["total"] + (15 * like(plan) if like else 0) - 6 * len(tight(plan))


def _keep(found, plan, key, like=None):
    q = score(plan)
    if q["parts"]["access"] < 0.99 or "жижиг" in q["facts"]["area"]:
        return
    if key not in found or _worth(plan, q, like) > _worth(*found[key], like):
        found[key] = (plan, q)


def _drawn(plan):
    """Планыг үнэхээр зурж шалгасан торгууль: зураг дээрх анхааруулга бүр 1.5; алдаатай бол None."""
    import jarvis_acadpro as A
    import jarvis_house as H
    states = [c[0] for c in A.build(plan)["checks"]]
    if "fail" in states:
        return None
    return 1.5 * states.count("warn") + 4 * sum(c[0] != "pass" for c in H.checks(plan, H._floors(plan)))      # ор, буйдан, хоолны ширээ, шүршүүр багтсан эсэх


def _best(found, top, like=None):
    """Оноогоор эрэмбэлж, тэргүүлэгчдийг зурж шалгаад алдаатайг хасна, анхааруулгатайг хойш тавина."""
    ok = []
    for p, q in sorted(found.values(), key=lambda t: -_worth(*t, like)):
        plan = P.normalize(p)
        minus = _drawn(plan)
        if minus is not None:
            ok.append((minus - _worth(plan, q, like), len(ok), plan, q))
        if len(ok) == top + 3:
            break
    return [(p, q) for *_, p, q in sorted(ok, key=lambda t: t[:2])[:top]]


# ---------- Хүсэлт, тайлбар ----------
_NUM = {"нэг": 1, "neg": 1, "хоёр": 2, "hoyr": 2, "hoyor": 2, "гурван": 3, "gurvan": 3, "дөрвөн": 4, "dorvon": 4, "durvun": 4, "таван": 5, "tavan": 5}
_BED = r"(?:унтлаг|untlag|untalg|спальн|bedroom)"


def bedrooms(text, default=None):
    """Хүсэлт дэх унтлагын өрөөний тоо. Хэлээгүй бол default."""
    t = str(text).lower()
    m = re.search(r"(\d+|" + "|".join(_NUM) + r")\s*(?:ш\s*|ширхэг\s*)?" + _BED, t)
    if m:
        return int(m.group(1)) if m.group(1).isdigit() else _NUM[m.group(1)]
    return default


def cars(text):
    """Гаражийн машины тоо: 0 хэлээгүй, 1 эсвэл 2."""
    t = str(text).lower()
    if not re.search(r"гараж|гараш|garaj|garash|garazh|garage", t):
        return 0
    return 2 if re.search(r"(?:\b2|хоёр|hoyr|hoyor)\s*(?:машин|mashin|car)", t) else 1


STUDY_WORDS = ["ажлын өрөө", "ajliin oroo", "ajliin uruu", "кабинет", "kabinet", "study"]
# Айлын байшин биш, эсвэл өөр схем шаардах барилга: AI төлөвлөнө
OTHER_WORDS = ["кондо", "condo", "kondo", "орон сууц", "oron suuts", "oron suuc", "apartment", "ажилч", "ajilch", "ажилтн", "ajiltn", "кэмп", "kemp", "camp", "дотуур байр", "dotuur bair",
               "гейм", "game", "geim", "дэлгүүр", "delguur", "агуулахын байр", "сургууль", "surguuli", "эмнэлэг", "emneleg", "зочид буудал", "zochid buudal", "hotel"]
# Схемд байхгүй зүйл хэлсэн бол AI нэмж тусгана
EXTRA_WORDS = ["саун", "saun", "террас", "terras", "тагт", "tagt", "балкон", "balkon", "бассейн", "basein", "зоорь", "zoori", "подвал", "podval",
               "мансард", "mansard", "хоолны өрөө", "hoolnii oroo", "hoolnii uruu", "хувцасны", "huvtsasnii", "номын", "nomiin", "спорт", "sport", "фитнес", "fitnes", "кино", "kino",
               "ариун цэврийн өрөөтэй", "хүүхд", "huuhd", "huuhed", "тоглоом", "togloom", "лифт", "lift", "студи", "studi",
               "угаалгын өрөөтэй", "ugaalgiin", "м2", "m2", "м²", "квадрат", "kvadrat", "зуух", "zuuh", "камин", "kamin", "baruun", "баруун", "zuun tal", "зүүн", "hoid", "хойд", "omno", "өмнө"]


def default_size(floors, beds, garage=0):
    """Хэмжээ хэлээгүй үед: өрөөний тоонд хүрэлцэх, алтан харьцаанд ойр суурь."""
    area = (70 if floors == 2 else 62) + (12 if floors == 2 else 22) * max(0, beds - (2 if floors == 2 else 1)) + (18 if floors == 2 else 0)
    d = max(9.0, min(11.0, round((area / 1.35) ** 0.5 * 2) / 2))
    return round(area / d * 2) / 2 + _garage_w(garage), d


def default_beds(W, D, floors, garage=0):
    """Унтлагын өрөөний тоо хэлээгүй үед амьдрах хэсгийн талбайгаар."""
    area = (W - _garage_w(garage)) * D * floors
    return max(2, min(5, round(area / 70))) if floors > 1 else max(1, min(4, round(area / 40)))


def report(items, pick=0, criteria=None, foot=None):
    """Сонгосон (pick) хувилбарын оноо, шалтгаан, бусадтай нь харьцуулалт."""
    if not items:
        return ""
    criteria = criteria or CRITERIA
    names = {k: n for k, n, _ in criteria}
    q = items[pick][1]
    lines = [f"Төлөвлөлтийн оноо: {q['total']:.0f}/100" + (f" ({len(items)} өөр хувилбараас {pick + 1}-р нь)" if len(items) > 1 else "")]
    for k, n, _ in criteria:
        if k in q["parts"]:
            lines.append(f"  {n}: {q['parts'][k] * 100:.0f}% ({q['facts'][k]})")
    for i, (_, other) in enumerate(items):
        if i == pick:
            continue
        diff = sorted((q["parts"][k] - other["parts"][k], k) for k in q["parts"])
        less = [names[k].lower() for d, k in reversed(diff[-2:]) if d > 0.04]
        more = [names[k].lower() for d, k in diff[:1] if d < -0.04]
        lines.append(f"{i + 1}-р хувилбар {other['total']:.0f}: " + (("шат " + other["facts"]["stairs"].split(",")[0] + "; ") if "stairs" in other["facts"] else "") +
                     "; ".join((["сул нь " + ", ".join(less)] if less else []) + (["давуу нь " + more[0]] if more else []) or ["оноо бараг ижил, өрөөний байрлал өөр"]))
    if len(items) > 1:
        lines.append("Өөр хувилбарыг авах бол \"2-r huvilbar\" гэж бичнэ.")
    lines.append(foot or "Оноо нь JARVIS-ийн дүрмээр бодсон харьцуулалт, архитекторын дүгнэлт биш. Дүрмийн эх сурвалж: \"tolovloltiin durem haruul\".")
    return "\n".join(lines)


def choice(text):
    """"2-r huvilbar", "3 хувилбарыг ав" → 2, 3."""
    m = re.search(r"\b(\d)\s*-?\s*(?:р|r|dugaar|дугаар)?\s*(?:хувилбар|huvilbar|xuvilbar)", str(text).lower())
    return int(m.group(1)) if m else None


RULE_WORDS = ["төлөвлөлтийн дүрэм", "төлөвлөлтийн дүрм", "tolovloltiin durem", "tolovloltiin durm", "tuluvlultiin durem", "tuluvlultiin durm", "байшингийн дүрэм", "baishingiin durem"]


def rules_text():
    out = ["Айлын байшинг төлөвлөх шалгуур (жин):"] + [f"- {n}: {w}" for _, n, w in CRITERIA]
    out.append("Эх сурвалж:")
    out += [f"- {what}. {src}\n  {url}" for what, src, url in SOURCES.values()]
    out.append("БНбД 31-01-22 нь олон айлын орон сууцных бөгөөд амины байшинд заавал мөрдөхгүй (1.2-р заалт), тиймээс жишиг болгож авсан. "
               "Жин, коридорын хувь, тохиромжтой талбайн дээд хязгаар нь JARVIS-ийн сонголт. Зургийг эрх бүхий архитектор, инженер батална.")
    return "\n".join(out)
