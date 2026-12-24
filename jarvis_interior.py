"""JARVIS: оффисын интерьерийн зураг төсөл ба гүйцэтгэлийн зургийн иж бүрдэл (AutoCAD-д).

Нэг планаас 5 хуудас: 1) хаалт хананы план (ханын төрөл), 2) тавилгын план (ажлын байр, хурал, ресепшн...),
3) таазны план (600x600 хавтан, гэрэл), 4) шалны өнгөлгөөний план (материалаар штрих), 5) цахилгаан, сүлжээний
залгуурын план. Хүснэгт: өнгөлгөө (интерьерийн хэв маягаар), тавилгын тоо, тэмдэглэгээ.
Цахилгааны ачаалал, гэрэлтүүлгийн түвшин, агааржуулалтыг инженер тооцоолж батална.
"""
import math
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_arch as AR
import jarvis_plan

LAYERS = {
    "I-FURN": (8, 18, "Continuous", "Оффисын тавилга"),
    "I-CLNG": (8, 13, "Continuous", "Таазны хавтан"),
    "I-LITE": (7, 25, "Continuous", "Гэрэлтүүлэг"),
    "I-FLOR-PATT": (8, 9, "Continuous", "Шалны өнгөлгөөний штрих"),
    "I-ELEC": (7, 25, "Continuous", "Залгуур, сүлжээ"),
    "I-PART-TYPE": (7, 25, "Continuous", "Хаалт хананы төрөл"),
}
PR.LAYERS.update(LAYERS)  # AutoCAD, DXF-д бүх давхарга үүснэ
ALL_LAYERS = PR.LAYERS

OFFICE_WORDS = ["оффис", "office", "ofis", "offis", "ажлын байр", "ajliin bair", "кабинет"]
INTERIOR_WORDS = ["интерьер", "interior", "interier", "интериор", "дотор засал", "dotor zasal", "тавилга", "taviga",
                  "taviлга", "гүйцэтгэл", "guitsetgel", "зураг төсөл", "zurag tusul"]

# Өнгөлгөө: хэв маяг → (шал оффис, шал нойтон, хана, тааз) тайлбар
FINISH = {
    "scandinavian": ("Цайвар царс өнгийн винил хавтан (LVT)", "Цайвар саарал керамогранит 600x600",
                     "Гипсэн хавтан, цагаан будаг (матт)", "Акустик хавтан 600x600 цагаан"),
    "warm_minimal": ("Шаргал өнгийн LVT", "Шаргал керамогранит", "Шаргал шавардлага", "Гипсэн тааз, цагаан"),
    "japandi": ("Цайвар модон паркет", "Саармаг керамогранит", "Шаргал шавардлага, модон рейк", "Гипсэн тааз, модон рейк"),
    "organic_modern": ("Модон паркет", "Байгалийн чулуун хавтан", "Шавар өнгийн шавардлага", "Гипсэн тааз, муруй ирмэг"),
    "luxury_modern": ("Гантиг хэлбэрийн керамогранит", "Гантиг", "Бараан модон хавтан, гуулин зураас", "Гипсэн тааз, далд гэрэл"),
    "modern_classic": ("Ёлк паркет", "Гантиг", "Будаг, молдинг", "Гипсэн тааз, карниз"),
    "soft_loft": ("Микроцемент", "Керамогранит", "Тоосгон өнгөлгөө, бетон", "Задгай тааз (хар будаг)"),
    "tech_gaming": ("Хивсэн хавтан (бараан)", "Бараан керамогранит", "Бараан будаг, LED тууз", "Хар акустик хавтан"),
}

PARTITIONS = [
    ("ХХ-1", "Гипсэн 2x12.5 мм, профиль 75 мм, эрдэс хөвөн, ~125 мм"),
    ("ХХ-2", "Ус тэсвэртэй гипсэн (нойтон өрөө), профиль 75 мм, ~125 мм"),
    ("ХХ-3", "Шилэн хаалт (хурлын өрөө), 10 мм хатууруулсан шил"),
]


def _f(s):
    return jarvis_plan._f(s)


def _kind(name):
    n = _f(name)
    for key, words in (("meeting", ("хурл", "уулзал", "meeting")), ("manager", ("захирал", "захирл", "менежер", "дарга", "даргын", "кабинет")),
                       ("reception", ("ресепшн", "хүлээн авах", "үүдний", "лобби", "reception")),
                       ("kitchen", ("гал тогоо", "кофе", "цайны", "хоол")), ("wc", jarvis_arch_wet()),
                       ("server", ("сервер", "техник")), ("storage", ("агуулах", "архив", "хадгал")),
                       ("open", ("ажлын", "нээлттэй", "open", "оффис", "ажилтн")), ("corridor", ("коридор", "шат"))):
        if any(_f(k) in n for k in words):
            return key
    return "other"


def jarvis_arch_wet():
    return AR.WET


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _chair(B, c, ang):
    """Сандал (450x450) c төвтэй, ang: ширээ рүү харах чиглэл."""
    x, y = c
    B.pl("I-FURN", _rect(x - 225, y - 225, x + 225, y + 225))
    dx, dy = math.cos(ang), math.sin(ang)
    B.line("I-FURN", (x - dx * 225 - dy * 200, y - dy * 225 + dx * 200), (x - dx * 225 + dy * 200, y - dy * 225 - dx * 200))


DESK_D, DESK_MIN_GAP, BACK_GAP = 700, 1000, 1700   # ширээний гүн; хана-ширээ; нуруугаараа харсан хоёр эгнээний хооронд
MAIN_AISLE = 1200                                   # эгнээний үзүүр дэх гол гарц


def _blocked(B):
    """Тавилга тавихгүй зай: хаалга нээгдэх талбай, багана, гарцын өмнөх зай. (Цонхны өмнө ширээ байж болно.)"""
    return list(B.doorz) + list(B.keep)


def _bench_options(B, rect, avoid):
    """Нүүр тулсан (2 эгнээ) ширээний бүх боломжит зохион байгуулалт: [(тоо, ширээний урт, [ширээ], гарц гадна хаалгатай холбогдсон эсэх)].
    ширээ = (u0, v0, u1, v1, сандлын тал, эгнээ, босоо эсэх); эгнээ нь өрөөний аль ч тэнхлэгийн дагуу байж болно."""
    x0, y0, x1, y1 = rect
    out = []
    for vert in (True, False):      # vert: эгнээ y тэнхлэгийн дагуу сунана
        across, along = (x1 - x0, y1 - y0) if vert else (y1 - y0, x1 - x0)
        for dw in (1400, 1200):
            m = int((along - 100 - MAIN_AISLE) // dw)
            kmax = int((across - 2 * DESK_MIN_GAP + BACK_GAP) // (2 * DESK_D + BACK_GAP))
            for k in range(1, kmax + 1):
                if m < 1:
                    break
                spare = across - k * 2 * DESK_D - 2 * DESK_MIN_GAP - (k - 1) * BACK_GAP
                extra = spare / (k + 1)
                for start in (100, along - 100 - m * dw, (along - m * dw) / 2):
                    desks = []
                    for b in range(k):
                        c = DESK_MIN_GAP + extra + DESK_D + b * (2 * DESK_D + BACK_GAP + extra)
                        for i in range(m):
                            for side in (-1, 1):
                                a0 = start + i * dw
                                u = (c - DESK_D, c) if side < 0 else (c, c + DESK_D)
                                ch = (u[0] - 600, u[1]) if side < 0 else (u[0], u[1] + 600)
                                if vert:
                                    box = (x0 + u[0], y0 + a0, x0 + u[1], y0 + a0 + dw)
                                    use = (x0 + ch[0], y0 + a0, x0 + ch[1], y0 + a0 + dw)
                                else:
                                    box = (x0 + a0, y0 + u[0], x0 + a0 + dw, y0 + u[1])
                                    use = (x0 + a0, y0 + ch[0], x0 + a0 + dw, y0 + ch[1])
                                if not any(PR._overlap(use, z) for z in avoid):
                                    desks.append(box + (side, b, vert))
                    # гол гарц (эгнээний үзүүрийн сул зай) гадна хаалга руу хүрч байвал дээр
                    lo, hi = (0, start) if start > along - 100 - m * dw - start else (start + m * dw, along)
                    strip = (x0, y0 + lo, x1, y0 + hi) if vert else (x0 + lo, y0, x0 + hi, y1)
                    exits = getattr(B, "exits", [])
                    good = any(PR._overlap(strip, z) for z in exits if PR._overlap(rect, z))
                    out.append((len(desks), dw, desks, good))
    return out


def _workstations(B, rect, target=None):
    """Нээлттэй ажлын талбай: ширээг нүүр тулгаж эгнээлнэ, хаалга, гарцыг хаахгүй. target: хэдэн байр хэрэгтэй.
    Буцаах: бодитоор зурсан ажлын байрны тоо."""
    opts = _bench_options(B, rect, _blocked(B))
    if not opts or max(o[0] for o in opts) == 0:
        return 0
    cap = max(o[0] for o in opts)
    if target is None:  # тоо хэлээгүй: нэг байранд ~6 м²
        target = max(1, int((rect[2] - rect[0]) * (rect[3] - rect[1]) / 6e6))
    want = min(cap, target)
    # хангалттай багтаамжтайгаас: урт ширээ (1400), дараа нь илүүдэл багатай
    _, _, desks, _ = min((o for o in opts if o[0] >= want), key=lambda o: (-o[1], not o[3], o[0]))
    desks = desks[:want]
    for x0, y0, x1, y1, side, b, vert in desks:
        B.pl("I-FURN", _rect(x0, y0, x1, y1))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if vert:
            _chair(B, (x0 - 300 if side < 0 else x1 + 300, cy), 0 if side < 0 else math.pi)
            B.ws.append((cx, cy))
        else:
            _chair(B, (cx, y0 - 300 if side < 0 else y1 + 300), math.pi / 2 if side < 0 else -math.pi / 2)
            B.ws.append((cx, cy))
        box = (x0 - (600 if vert and side < 0 else 0), y0 - (600 if not vert and side < 0 else 0),
               x1 + (600 if vert and side > 0 else 0), y1 + (600 if not vert and side > 0 else 0))
        B.boxes.append(box)
        B.furn.append(box)
    return len(desks)


def _meeting(B, rect):
    """Хурлын ширээ, хаалга хаахгүй. Суудлын тоо."""
    x0, y0, x1, y1 = rect
    avoid = _blocked(B)
    best = None
    for long_x in (True, False):
        lw, sw = (x1 - x0, y1 - y0) if long_x else (y1 - y0, x1 - x0)
        S = min(1200, sw - 2 * 900)
        if S < 800:
            continue
        L = lw - 2 * 900
        while L >= 1300:
            for ends in (True, False):
                k = int(L // 700)
                pl, ps = (650 if ends else 0), 650
                for fu in (0.5, 0.0, 1.0):
                    for fv in (0.5, 0.0, 1.0):
                        cu = 200 + pl + L / 2 + (lw - 400 - 2 * pl - L) * fu
                        cv = 200 + ps + S / 2 + (sw - 400 - 2 * ps - S) * fv
                        if lw - 400 - 2 * pl - L < 0 or sw - 400 - 2 * ps - S < 0:
                            continue
                        cx, cy = (x0 + cu, y0 + cv) if long_x else (x0 + cv, y0 + cu)
                        hu, hv = L / 2 + pl, S / 2 + ps
                        box = (cx - hu, cy - hv, cx + hu, cy + hv) if long_x else (cx - hv, cy - hu, cx + hv, cy + hu)
                        if any(PR._overlap(box, z) for z in avoid):
                            continue
                        key = (2 * k + (2 if ends else 0), -abs(fu - 0.5) - abs(fv - 0.5))
                        if best is None or key > best[0]:
                            best = (key, cx, cy, L, S, k, ends, long_x, box)
            L -= 100
    if not best:
        return 0
    (seats, _), cx, cy, L, S, k, ends, long_x, box = best
    tw, td = (L, S) if long_x else (S, L)
    B.pl("I-FURN", _rect(cx - tw / 2, cy - td / 2, cx + tw / 2, cy + td / 2))
    for i in range(k):
        t = -L / 2 + L * (i + 0.5) / k
        for sg in (-1, 1):
            p = (cx + t, cy + sg * (S / 2 + 300)) if long_x else (cx + sg * (S / 2 + 300), cy + t)
            _chair(B, p, math.atan2(-sg, 0) if long_x else (math.pi if sg > 0 else 0))
    if ends:
        for sg in (-1, 1):
            p = (cx + sg * (L / 2 + 300), cy) if long_x else (cx, cy + sg * (L / 2 + 300))
            _chair(B, p, (math.pi if sg > 0 else 0) if long_x else math.atan2(-sg, 0))
    B.boxes.append(box)
    B.furn.append(box)
    B.ws.append((cx, cy))
    return seats


def _sq(u, v, s=225):
    return ("pl", _rect(u - s, v - s, u + s, v + s))


# Тавилгын бүлэг: ханын дагуу u ∈ [0,L], ханаас v ∈ [0,D] (jarvis_acadpro-ийн сангийн хэлбэр)
def _boss_set(L, D):
    return [("pl", _rect(0, 900, L, 1700)), _sq(L / 2, 550), _sq(L / 2 - 400, 2025), _sq(L / 2 + 400, 2025)]


def _front_desk(L, D):
    return [("pl", _rect(0, 900, L, 1500)), ("line", (0, 1200), (L, 1200)), _sq(L / 2, 550)]


def _counter(L, D):
    return [("pl", _rect(0, 0, L, D)), ("circle", (L * 0.3, D / 2), 180)]


def _round_table(L, D):
    c = L / 2
    return [("circle", (c, c), 400), _sq(c, 225), _sq(c, L - 225), _sq(225, c), _sq(L - 225, c)]


def _rack(L, D):
    return [("pl", _rect(0, 0, L, D)), ("line", (0, 0), (L, D))]


def _shelf(L, D):
    return [("pl", _rect(0, 0, L, D)), ("line", (0, 0), (L, D)), ("line", (0, D), (L, 0))]


def _couch(L, D):
    return [("pl", _rect(0, 0, L, D)), ("pl", _rect(0, 0, L, 220))]


def _put(B, rect, items):
    """Тавилгуудыг хананы дагуу тавина (хаалга, багана, бие биеийг хаахгүй). Тавьсан хүрээнүүд."""
    done = []
    for fn, L, D, wall in items:
        done.append((PR._place_items(B, rect, [(fn, L, D, "I-FURN", wall)], _blocked(B) + [b for d in done for b in d])))
    return done


def _center(box):
    return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)


def furniture(B, rect, room, door_zones):
    """floor_ops-ийн furniture_fn: оффисын өрөөний төрлөөр тавилга. True = тавьсан."""
    if not hasattr(B, "ws"):
        B.ws, B.seats, B.mseats, B.open_seats, B.open_area = [], 0, 0, 0, 0.0
        rooms = B.plan_lv["rooms"]
        others = sum(1 for r in rooms if _kind(r["name"]) in ("manager", "reception"))
        n = int(B.plan.get("occupants") or 0)
        opens = [r["w"] * r["d"] for r in rooms if _kind(r["name"]) == "open"]
        # олон давхар эсвэл хэд хэдэн ажлын талбайтай бол хүний тоог талбайгаар нь хуваана
        total = sum(r["w"] * r["d"] for lv in B.plan["levels"] for r in lv["rooms"] if _kind(r["name"]) == "open")
        others = sum(1 for lv in B.plan["levels"] for r in lv["rooms"] if _kind(r["name"]) in ("manager", "reception"))
        B.need = (max(0, n - others), total) if n and opens else None
    k = _kind(room["name"])
    x0, y0, x1, y1 = rect
    area = (x1 - x0) * (y1 - y0) / 1e6
    if k == "open":
        target = None
        if B.need:
            target = math.ceil(B.need[0] * room["w"] * room["d"] / B.need[1] - 1e-9)
        n = _workstations(B, rect, target)
        B.seats += n
        B.open_seats += n
        B.open_area += area
        return True
    if k == "meeting":
        B.mseats += _meeting(B, rect)
        return True
    if k == "manager":
        got = _put(B, rect, [(_boss_set, 1600, 2250, True)])
        if got[0]:
            B.seats += 1
            B.ws.append(_center(got[0][0]))
        extra = [(_shelf, 1200, 450, True)] + ([(_round_table, 1900, 1900, True)] if area > 16 else [])
        _put_after(B, rect, extra)
        return True
    if k == "reception":
        got = _put(B, rect, [(_front_desk, min(2200, max(1400, (x1 - x0) / 2)), 1500, True)])
        if got[0]:
            B.seats += 1
            B.ws.append(_center(got[0][0]))
        _put_after(B, rect, [(_couch, 1600, 800, True), (_shelf, 1200, 450, True)])
        return True
    if k == "kitchen":
        long = max(x1 - x0, y1 - y0)
        _put(B, rect, [(_counter, min(2400, max(1200, long - 700)), 600, True)])
        _put_after(B, rect, [(PR._fridge, 600, 600, True)] + ([(_round_table, 1700, 1700, True)] if area > 7 else []))
        return True
    if k == "server":
        _put(B, rect, [(_rack, 600, 1000, True)])
        _put_after(B, rect, [(_rack, 600, 1000, True)] * (area > 7) + [(_shelf, 1200, 450, True)] * (1 if area < 6 else 2))
        return True
    if k == "storage":
        _put(B, rect, [(_shelf, 1500, 450, True)])
        _put_after(B, rect, [(_shelf, 1500, 450, True)] * 2)
        return True
    if k == "wc":
        n = 1 if area < 6 else (2 if area < 10 else 3)
        PR._place_items(B, rect, [(PR._toilet, 450, 700, "A-FLOR-SANT", True)] * n
                        + [(PR._basin, 500, 400, "A-FLOR-SANT", True)] * (1 if n < 3 else 2), _blocked(B))
        return True
    return False


def _put_after(B, rect, items):
    """Нэмэлт тавилга: өмнө тавьсантай давхцуулахгүй, багтахгүй бол орхино."""
    for fn, L, D, wall in items:
        PR._place_items(B, rect, [(fn, L, D, "I-FURN", wall)], _blocked(B) + list(B.furn))


# ---------- Хуудас бүрийн нэмэлт зураг ----------
def _ceiling(B, P, rects, door_zones):
    for rect, r, num, area in rects:
        x0, y0, x1, y1 = rect
        k = _kind(r["name"])
        if k in ("wc", "server"):
            B.text("I-CLNG", "ГТ", ((x0 + x1) / 2, y0 + B.h(4)), 2.0)  # гипсэн тааз
            B.circle("I-LITE", ((x0 + x1) / 2, (y0 + y1) / 2 + B.h(6)), 150)
            continue
        # 600x600 хавтангийн тор, өрөөний төвөөс тэгш хэмтэй
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        gx = cx - 600 * math.floor((cx - x0) / 600)
        gy = cy - 600 * math.floor((cy - y0) / 600)
        x = gx
        while x < x1:
            if x > x0 + 1:
                B.line("I-CLNG", (x, y0), (x, y1))
            x += 600
        y = gy
        while y < y1:
            if y > y0 + 1:
                B.line("I-CLNG", (x0, y), (x1, y))
            y += 600
        # LED хавтан гэрэл 600x600: ~2.4 м алхамтай (гэрэлтүүлгийн түвшинг инженер тооцоолно)
        step = 1800 if k == "meeting" else 2400
        nx = max(1, int((x1 - x0) // step))
        ny = max(1, int((y1 - y0) // step))
        for i in range(nx):
            for j in range(ny):
                lx = x0 + (x1 - x0) * (i + 0.5) / nx
                ly = y0 + (y1 - y0) * (j + 0.5) / ny
                lx = gx + 600 * round((lx - gx - 300) / 600) + 300
                ly = gy + 600 * round((ly - gy - 300) / 600) + 300
                B.pl("I-LITE", _rect(lx - 300, ly - 300, lx + 300, ly + 300))
                B.line("I-LITE", (lx - 300, ly - 300), (lx + 300, ly + 300))
                B.line("I-LITE", (lx - 300, ly + 300), (lx + 300, ly - 300))


def _floor(B, P, rects, door_zones):
    for rect, r, num, area in rects:
        k = _kind(r["name"])
        wet = k in ("wc", "kitchen")
        pat = ("I-FLOR-PATT", "_USER_X", 0.9 * B.sc) if wet else ("I-FLOR-PATT", "_USER", 1.6 * B.sc)
        x0, y0, x1, y1 = rect
        B.pl("I-FLOR-PATT", _rect(x0, y0, x1, y1), hatch=pat)


def _power(B, P, rects, door_zones):
    for (x, y) in getattr(B, "ws", []):
        # ажлын байр бүрт: 2 залгуур + 1 сүлжээ (шалны хайрцаг)
        B.pl("I-ELEC", _rect(x - 150, y - 150, x + 150, y + 150))
        B.line("I-ELEC", (x - 150, y), (x + 150, y))
        B.circle("I-ELEC", (x, y), 60)
    for rect, r, num, area in rects:
        x0, y0, x1, y1 = rect
        if _kind(r["name"]) in ("corridor",):
            continue
        per = 2 * ((x1 - x0) + (y1 - y0))
        n = max(2, int(per // 4000))
        for i in range(n):  # ханын залгуур ~4 м тутамд (хананы дагуу)
            t = per * (i + 0.5) / n
            if t < x1 - x0:
                p, ang = (x0 + t, y0 + 120), 0
            elif t < (x1 - x0) + (y1 - y0):
                p, ang = (x1 - 120, y0 + t - (x1 - x0)), 1
            elif t < 2 * (x1 - x0) + (y1 - y0):
                p, ang = (x1 - (t - (x1 - x0) - (y1 - y0)), y1 - 120), 0
            else:
                p, ang = (x0 + 120, y1 - (t - 2 * (x1 - x0) - (y1 - y0))), 1
            B.circle("I-ELEC", p, 100)
            if ang == 0:
                B.line("I-ELEC", (p[0] - 100, p[1]), (p[0] + 100, p[1]))
            else:
                B.line("I-ELEC", (p[0], p[1] - 100), (p[0], p[1] + 100))


def _touch(r, o, c, mid):
    """Өрөө (м) нь c (мм) дээрх o чиглэлийн ханатай, mid цэгийн орчим хиллэдэг эсэх."""
    x0, y0, x1, y1 = r["x"] * 1000, r["y"] * 1000, (r["x"] + r["w"]) * 1000, (r["y"] + r["d"]) * 1000
    if o == "v":
        return (abs(x0 - c) < 30 or abs(x1 - c) < 30) and y0 - 1 <= mid <= y1 + 1
    return (abs(y0 - c) < 30 or abs(y1 - c) < 30) and x0 - 1 <= mid <= x1 + 1


def _partitions(B, P, rects, door_zones):
    walls, _ = jarvis_plan.interior_walls(B.plan_lv, B.plan["w"], B.plan["d"])
    for o, c, a, b in walls:
        mid = (a + b) / 2 * 1000
        c = c * 1000
        wet = any(_kind(r["name"]) == "wc" and _touch(r, o, c, mid) for r in B.plan_lv["rooms"])
        glass = any(_kind(r["name"]) == "meeting" and _touch(r, o, c, mid) for r in B.plan_lv["rooms"])
        tag = "ХХ-2" if wet else ("ХХ-3" if glass else "ХХ-1")
        pos = P(mid, c) if o == "h" else P(c, mid)
        r_ = B.h(4.5)
        B.pl("I-PART-TYPE", [(pos[0] - r_, pos[1]), (pos[0], pos[1] + r_ * 0.7), (pos[0] + r_, pos[1]),
                             (pos[0], pos[1] - r_ * 0.7)])
        B.text("I-PART-TYPE", tag, pos, 1.8)


SHEETS = [
    ("partition", "Хаалт хананы план", None, _partitions),
    ("furniture", "Тавилгын план", furniture, None),
    ("ceiling", "Таазны план", None, _ceiling),
    ("floor", "Шалны өнгөлгөөний план", None, _floor),
    ("power", "Залгуур, сүлжээний план", furniture, _power),
]


def build_office(plan, project="Оффисын интерьер", style=None, author="JARVIS", sc=None):
    """Оффисын интерьерийн иж бүрдэл: давхар бүрт 5 хуудас. acadpro.build-ийн хэлбэрийн үр дүн."""
    style = style or AR.DEFAULT_STYLE
    types = PR.opening_types(plan)
    grid = PR.shared_axes(plan)
    vw, vh = PR.VIEW[2] - PR.VIEW[0] - 10, PR.VIEW[3] - PR.VIEW[1] - 10
    fin = FINISH.get(style, FINISH["scandinavian"])
    sheets_out, model, all_floors = [], [], []
    for s in ([sc] if sc else PR.SCALES):
        sheets_out, model, all_floors, ok, ox = [], [], [], True, 0.0
        for li in range(len(plan["levels"])):
            for key, title, ffn, ov in SHEETS:
                name = (f"{li + 1}-р давхар: " if len(plan["levels"]) > 1 else "") + title
                B, rooms = PR.floor_ops(plan, li, s, types, ox=ox, title=name, grid=grid,
                                        furnish=key in ("furniture", "power"), furniture_fn=ffn, overlay=ov,
                                        tables=False)
                _legend(B, key, rooms, fin, plan)
                bb = PR._bbox(B.ops)
                if (bb[2] - bb[0]) / s > vw or (bb[3] - bb[1]) / s > vh:
                    ok = False
                model += B.ops
                sheets_out.append((name, B, rooms, bb))
                if key == "furniture":
                    all_floors.append((B, rooms))
                ox = bb[2] + 15000 + (ox - bb[0])
        if ok or s == PR.SCALES[-1] or sc:
            break
    sheets = []
    n = len(sheets_out)
    for i, (name, B, rooms, bb) in enumerate(sheets_out):
        info = {"project": project, "sheet_title": name, "scale": f"1:{s}", "sheet": f"{i + 1}/{n}",
                "date": date.today().strftime("%Y.%m.%d"), "author": author}
        clean = re.sub(r"[^\w ]", "", name)
        sheets.append({"name": f"{i + 1:02d} {clean}"[:30], "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2),
                       "sc": s, "paper": PR.title_block(info), "bbox": bb, "ops": B.ops})
    chk = PR.checks(plan, all_floors)
    seats = sum(getattr(B, "seats", 0) for B, _ in all_floors)
    chk += seat_checks(plan, all_floors)
    return {"model": model, "sheets": sheets, "sc": s, "types": types, "checks": chk, "seats": seats, "style": style}


def _legend(B, key, rooms, fin, plan):
    """Хуудас бүрийн баруун талд тайлбар хүснэгт."""
    bb = PR._bbox(B.ops)
    if (bb[2] - bb[0]) / B.sc + 6 + 122 <= PR.VIEW[2] - PR.VIEW[0] - 10:
        tx, ty = bb[2] + B.h(6), bb[3] - B.h(18)  # баруун талд багтвал тэнд
    else:
        tx, ty = bb[0] + B.h(30), -B.h(68)  # нэрийн доор (хуудасны өргөнд багтаахын тулд)
    if key == "partition":
        PR._table(B, tx, ty, "Хаалт хананы төрөл", [("Тэмдэг", 16), ("Бүтэц", 104)],
                  [(t, d[:60]) for t, d in PARTITIONS])
    elif key == "furniture":
        tx, ty = bb[2] + B.h(6), bb[3] - B.h(18)  # баруун талд (өндөр хүснэгт)
        y = PR._table(B, tx, ty, "Өрөөний экспликаци", [("№", 10), ("Өрөөний нэр", 46), ("м²", 16)],
                      [(n, nm, f"{a:.1f}") for n, nm, a in rooms] + [("", "Нийт", f"{sum(a for *_, a in rooms):.1f}")])
        B.text("A-ANNO-TABL", f"Ажлын байр: {getattr(B, 'seats', 0)}", (tx, y - B.h(6)), 2.5, align="l")
        if getattr(B, "mseats", 0):
            B.text("A-ANNO-TABL", f"Хурлын суудал: {B.mseats}", (tx, y - B.h(11)), 2.5, align="l")
    elif key == "ceiling":
        PR._table(B, tx, ty, "Тааз, гэрэлтүүлэг", [("Тэмдэг", 16), ("Тайлбар", 104)],
                  [("АХ", fin[3][:60]), ("ГЛ", "LED хавтан гэрэл 600x600 (түвшинг инженер тооцно)"),
                   ("ГТ", "Гипсэн тааз (нойтон, техникийн өрөө)"), ("ЦГ", "Цэгэн гэрэл (дугуй)")])
    elif key == "floor":
        PR._table(B, tx, ty, "Шалны өнгөлгөө", [("Тэмдэг", 16), ("Материал", 104)],
                  [("Ш-1", fin[0][:60] + " (налуу штрих)"), ("Ш-2", fin[1][:60] + " (тор штрих)")])
    elif key == "power":
        PR._table(B, tx, ty, "Залгуур, сүлжээ", [("Тэмдэг", 16), ("Тайлбар", 104)],
                  [("ШХ", "Шалны хайрцаг: 2 залгуур 230В + RJ45 (ажлын байр)"), ("ЗЛ", "Ханын залгуур 230В, h=300 мм"),
                   ("", "Ачаалал, кабель, автоматыг цахилгааны инженер тооцно")])


def describe(res):
    return f"{len(res['sheets'])} хуудас, масштаб 1:{res['sc']}, {res.get('seats', 0)} ажлын байр, хэв маяг: " + \
        AR.STYLES[res.get("style", AR.DEFAULT_STYLE)][0]


# ---------- Хүний багтаамж ----------
MIN_DESK_M2, GOOD_DESK_M2 = 4.5, 6.0   # нээлттэй талбайд нэг ширээнд (дадлагын зөвлөмж, Монголын нормыг шалгах)


def seat_checks(plan, floors):
    """Ажлын байр, талбай, ариун цэвэр: бодитоор зурсан тавилгаар. [(status, нэр, тайлбар)]."""
    out = []
    total = lambda k: sum(getattr(B, k, 0) for B, _ in floors)
    seats, openn, oarea, meet = total("seats"), total("open_seats"), total("open_area"), total("mseats")
    want = int(plan.get("occupants") or 0)
    detail = f"{seats} ажлын байр зурсан (нээлттэй талбайд {openn}, захирал/ресепшнд {seats - openn})"
    if want:
        out.append(("pass" if seats >= want else "fail", f"{want} ажилтан бүгд суудалтай",
                    detail + ("" if seats >= want else f", {want - seats} хүн багтсангүй")))
    else:
        out.append(("pass" if seats else "warn", "Ажлын байр", detail + ", ажилтны тоо хэлээгүй тул талбайгаар тооцов"))
    if openn:
        per = oarea / openn
        ok = per >= MIN_DESK_M2
        out.append(("pass" if ok else "warn", f"Нээлттэй талбайд нэг ширээнд ≥ {MIN_DESK_M2:g} м² (дадлагын зөвлөмж)",
                    f"{oarea:.0f} м² / {openn} = {per:.1f} м²" + ("" if ok else ", шахуу")))
    if meet:
        out.append(("pass", "Хурлын өрөө", f"{meet} суудал"))
    wcs = sum(1 for lv in plan["levels"] for r in lv["rooms"] if _kind(r["name"]) == "wc")
    n = max(want, seats)
    need = 1 if n <= 15 else 2
    out.append(("pass" if wcs >= need else "warn", "Ариун цэврийн өрөө (15-аас олон хүнд эр, эм тусдаа)", f"{wcs} өрөө"))
    return out


def measure(plan):
    """(шалгалтын мөрүүд, нийт байр, нээлттэй байр, нээлттэй талбай м²): хуудасгүй, зөвхөн тавилга тавьж үзнэ."""
    types, grid = PR.opening_types(plan), PR.shared_axes(plan)
    floors = [PR.floor_ops(plan, i, 100, types, grid=grid, furniture_fn=furniture, tables=False)
              for i in range(len(plan["levels"]))]
    g = lambda k: sum(getattr(B, k, 0) for B, _ in floors)
    return seat_checks(plan, floors), g("seats"), g("open_seats"), g("open_area")


def capacity_text(plan):
    """Урьдчилсан цонхонд: хүн багтаж байгаа эсэх, шахуу бол бодит санал."""
    chk, seats, openn, area = measure(plan)
    lines = ["Оффисын багтаамж:"] + PR.checks_text(chk).splitlines()
    want = int(plan.get("occupants") or 0)
    if want and openn and (seats < want or area / openn < MIN_DESK_M2):
        fixed = seats - openn
        comfy = min(seats, fixed + int(area // MIN_DESK_M2))
        lines.append(f"→ Энэ төлөвлөлтөд тав тухтай тоо: ~{comfy} ажилтан."
                     + (f" {want} ажилтанд ~{size[0]:g}×{size[1]:g} м хэмжээ тохиромжтой."
                        if (size := better_size(plan["w"], plan["d"], want))
                        else f" {want} ажилтанд илүү том талбай эсвэл хэд хэдэн давхар хэрэгтэй."))
    lines.append(f"{plan['w']:g}×{plan['d']:g} м-ийг гадна хэмжээ, ажилтны тоонд захирал, ресепшн орсон гэж тооцсон.")
    return "\n".join(lines)


# ---------- Оффисын төлөвлөлт (AI-гүй, тавилгаар нь шалгаж сонгоно) ----------
SPAN = (15.0, 34.0)    # урт тал, м
DEPTH = (7.0, 11.0)    # богино тал, м
_OFFICE_N = (r"(\d+)\s*(?:-?н\s*)?(?:ажилтан|ажилтны|ажилтн|ажилчин|ажлын байр|суудал|хүн|ajiltan|ajiltn|ajilchin|ajliin bair"
             r"|suudal|hun|hvn|khun|person|people|employee|staff|desk|shiree|ширээ)")
# Стандарт бүрдлээс гадуур хүсэлт: ийм үг байвал үндсэн планыг AI-аар тохируулна
EXTRA_WORDS = ["өрөөтэй", "urootei", "orootoi", "uruutei", "хурлын", "hurliin", "hurlin", "захирл", "zahirl", "менежер", "menejer",
               "сервер", "server", "архив", "arhiv", "агуулах", "aguulah", "шүршүүр", "shurshuur", "амралт", "amralt",
               "гал тогоо", "gal togoo", "кофе", "coffee", "kofe", "ресепшн", "resepshn", "reception", "жорлон", "jorlon",
               "00", "тамбур", "tambur", "кабинет", "kabinet", "нягтлан", "nyagtlan", "сургалт", "surgalt", "тусдаа", "tusdaa",
               "цонхгүй", "tsonhgui", "шат!", "shat!", "байхгүй", "baihgui", "хэрэггүй", "hereggui", "meeting", "room"]


def headcount(text):
    m = re.search(_OFFICE_N, (text or "").lower())
    return int(m.group(1)) if m and 0 < int(m.group(1)) < 2000 else 0


def _windows(side, a, b, bay=3.3, wmax=2.0):
    """[a, b] хэсэгт жигд хуваарилсан цонхнууд."""
    n = max(1, round((b - a) / bay))
    step = (b - a) / n
    w = round(min(wmax, step - 0.9), 1)
    if w < 0.6:
        return []
    return [{"type": "window", "side": side, "pos": round(a + step * (i + 0.5) - w / 2, 2), "width": w} for i in range(n)]


def _scheme(L, S, n, kitchen, wc, right, coarse=False):
    """Урт тал нь x: зүүн талд ресепшн, туслах өрөө; дунд нь нээлттэй талбай; баруун талд захирал, хурал."""
    two = n > 15
    back = 2.5                      # ар эгнээ: ариун цэвэр, кофе цэг
    corr = 1.55
    if not two:
        kitchen = max(kitchen, 5.8 - wc - 0.2)   # ресепшн ≥ 3.8 м өргөн үлдэнэ
    a = round((2 * wc if two else wc + 0.2) + kitchen, 2)
    bay, wmax = (4.4, 2.4) if coarse else (3.3, 2.0)   # 1:200 хуудсанд хэмжээсийн тоо багтахаар
    front = round(S - back - corr, 2)
    tech = 2.0
    boss = round(min(3.6, max(3.1, S * 0.4)), 2)
    x2 = round(L - right, 2)
    R = lambda name, x, y, w, d: {"name": name, "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "d": round(d, 2)}
    rooms = [R("Ресепшн", 0, 0, a - tech, front), R("Сервер, агуулах", a - tech, 0, tech, front),
             R("Коридор", 0, front, a, corr), R("Нээлттэй ажлын талбай", a, 0, x2 - a, S),
             R("Захирлын өрөө", x2, 0, right, boss), R("Хурлын өрөө", x2, boss, right, S - boss)]
    if two:
        w1 = wc + 0.13  # гадна ханын зузаанаас болж цэвэр өргөн нь ижил байхаар
        rooms += [R("Ариун цэврийн өрөө (эр)", 0, S - back, w1, back),
                  R("Ариун цэврийн өрөө (эм)", w1, S - back, 2 * wc - w1, back)]
    else:
        rooms.append(R("Ариун цэврийн өрөө", 0, S - back, wc + 0.2, back))
    rooms.append(R("Кофе цэг", a - kitchen, S - back, kitchen, back))
    rec = a - tech
    ops = [{"type": "door", "side": "front", "pos": 0.6, "width": 1.2 if n > 15 else 1.0}]
    if rec > 3.4:
        pos = 2.8 if n > 15 else 2.6     # хаалганаас ~1 м зайтай
        w = round(min(1.5, rec - pos - 0.15), 1)
        if w >= 0.8:
            ops.append({"type": "window", "side": "front", "pos": pos, "width": w})
    ops.append({"type": "door", "side": "front", "pos": round(x2 - 1.4, 2), "width": 1.0})
    ops += _windows("front", a, x2 - 1.9, bay, wmax) + _windows("back", a, x2, bay, wmax)
    ops += _windows("back", a - kitchen, a, wmax=1.2) + _windows("front", x2, L, 6, 2.2) + _windows("back", x2, L, 6, 2.2)
    ops += _windows("right", boss, S, bay=9, wmax=1.8)
    return jarvis_plan.normalize({"w": L, "d": S, "floors": 1, "storey": 3.0, "wall": 0.38, "roof": "flat",
                                  "purpose": "office", "occupants": n, "levels": [{"rooms": rooms, "openings": ops}]})


def _turn(plan):
    """x, y-г солино (богино тал нь урд талдаа байх барилгад)."""
    side = {"front": "left", "left": "front", "back": "right", "right": "back"}
    p = dict(plan, w=plan["d"], d=plan["w"])
    p["levels"] = [{"rooms": [dict(r, x=r["y"], y=r["x"], w=r["d"], d=r["w"]) for r in lv["rooms"]],
                    "openings": [dict(o, side=side[o["side"]]) for o in lv["openings"]]} for lv in plan["levels"]]
    return p


def _pick(L, S, n, coarse=False):
    """Хангалттай уужим хувилбараас эхэлж, n хүн багтах эхнийхийг авна. Багтахгүй бол хамгийн их багтаамжтайг."""
    auto = not n
    found = []
    for kitchen, wc, right in ((3.0, 2.0, 5.4), (2.8, 1.9, 4.8), (2.6, 1.9, 4.4), (2.4, 1.8, 4.0), (2.2, 1.8, 3.8)):
        p = _scheme(L, S, n or 16, kitchen, wc, right, coarse)
        if auto:
            r = next(r for r in p["levels"][0]["rooms"] if _kind(r["name"]) == "open")
            count = 2 + int((r["w"] - 0.12) * (r["d"] - 0.76) // GOOD_DESK_M2)
            p = _scheme(L, S, count, kitchen, wc, right, coarse)
        _, seats, openn, area = measure(p)
        per = area / openn if openn else 0
        roomy = area >= 0.42 * L * S
        if (auto and (roomy or right < 4)) or (n and seats >= n and per >= MIN_DESK_M2):
            return p, seats, per
        found.append((min(seats, n), per, p, seats))
    top = max(f[0] for f in found)
    # тэнцүү багтаамжтайгаас нэг ширээнд хамгийн их талбайтай нь
    _, per, p, seats = max((f for f in found if f[0] == top), key=lambda f: f[1])
    return p, seats, per


def in_range(w, d):
    return SPAN[0] <= max(w, d) <= SPAN[1] and DEPTH[0] <= min(w, d) <= DEPTH[1]


def office_plan(w, d, n=0):
    """w×d м (гадна) нэг давхар оффисын план, n ажилтан (0 = талбайгаар). Энэ схемд тохирохгүй хэмжээнд None."""
    if not in_range(w, d):
        return None
    p, _, _ = _pick(max(w, d), min(w, d), n, coarse=d > w or w > 23)
    return p if w >= d else _turn(p)


def better_size(w, d, n):
    """n хүн тав тухтай (≥4.5 м²/ширээ) багтах, богино тал нь ижил хамгийн бага хэмжээ. Олдохгүй бол None."""
    L, S = max(w, d), min(w, d)
    if not DEPTH[0] <= S <= DEPTH[1]:
        return None
    L = max(math.ceil(L), SPAN[0])
    while L <= SPAN[1]:
        _, seats, per = _pick(L, S, n)
        if seats >= n and per >= MIN_DESK_M2:
            return (L, S) if w >= d else (S, L)
        L += 1
    return None


def preview(plan, path, style=None, px=3):
    """Батлах цонхонд: тавилгын план (иж бүрдлийн үндсэн хуудас), уншихад хангалттай томоор."""
    res = build_office(plan, style=style)
    pages = [s for s in res["sheets"] if "Тавилгын" in s["name"]] or res["sheets"][:1]
    return PR.preview(dict(res, sheets=pages), path, px=px)
