"""JARVIS: оффисын интерьерийн зураг төсөл ба гүйцэтгэлийн зургийн иж бүрдэл (AutoCAD-д).

Нэг планаас: 1) зургийн жагсаалт, тайлбар, тооны эх сурвалж, 2) материал, хаалга цонх, тавилгын түүвэр,
3) хаалт хана, 4) тавилга, 5) тааз, 6) шал, 7) залгуурын байгуулалт, 8+) ус, бохир, чадлын жагсаалт (jarvis_mep),
тавилгын 1:20 дэталь (jarvis_detail), өрөө бүрийн ханын дэлгээс (jarvis_elev).
Цахилгааны ачаалал, гэрэлтүүлгийн түвшин, агааржуулалтыг инженер тооцоолж батална.
"""
import math
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_window as WN
import jarvis_arch as AR
import jarvis_cafe as JC
import jarvis_shop as SH
import jarvis_detail as DT
import jarvis_elev as EL
import jarvis_carpet as CP
import jarvis_catalog as CT
import jarvis_finish as FN
import jarvis_light as LT
import jarvis_mep as MEP
import jarvis_norms as NM
import jarvis_parquet as PQ
import jarvis_modern
import jarvis_plan
import jarvis_walls as WD
import jarvis_wardrobe as WR

LAYERS = {
    "I-FURN": (8, 18, "Continuous", "Оффисын тавилга"),
    "I-CLNG": (8, 13, "Continuous", "Таазны хавтан"),
    "I-LITE": (7, 25, "Continuous", "Гэрэлтүүлэг"),
    "I-FLOR-PATT": (8, 9, "Continuous", "Шалны өнгөлгөөний штрих"),
    "I-ELEC": (7, 25, "Continuous", "Залгуур, сүлжээ"),
    "I-PART-TYPE": (7, 25, "Continuous", "Хаалт хананы төрөл"),
}
LAYERS.update(FN.LAYERS)
LAYERS.update(LT.LAYERS)
PR.LAYERS.update(LAYERS)  # AutoCAD, DXF-д бүх давхарга үүснэ
ALL_LAYERS = PR.LAYERS

# "offic", "ofic": "officiin", "oficiin" гэх мэт бичлэг ч орно
OFFICE_WORDS = ["оффис", "офис", "оффиц", "offic", "ofic", "ofis", "offis", "offes", "ажлын байр", "ajliin bair", "кабинет"]
INTERIOR_WORDS = ["интерьер", "interior", "interier", "интериор", "дотор засал", "dotor zasal", "тавилга", "taviga",
                  "taviлга", "гүйцэтгэл", "guitsetgel", "зураг төсөл", "zurag tusul"]

# Өнгөлгөө: хэв маяг → (шал оффис, шал нойтон, хана, тааз) тайлбар
FINISH = {
    "scandinavian": ("Цайвар царс өнгийн винил хавтан (LVT)", "Цайвар саарал керамогранит 600x600",
                     "Гипсэн хавтан, дулаан цагаан будаг (матт)", "Акустик хавтан 600x600 цагаан"),
    "warm_minimal": ("Шаргал өнгийн LVT", "Шаргал керамогранит", "Шаргал шавардлага", "Гипсэн тааз, цагаан"),
    "japandi": ("Цайвар модон паркет", "Саармаг керамогранит", "Шаргал шавардлага, модон рейк", "Гипсэн тааз, модон рейк"),
    "organic_modern": ("Модон паркет", "Байгалийн чулуун хавтан", "Шавар өнгийн шавардлага", "Гипсэн тааз, муруй ирмэг"),
    "luxury_modern": ("Гантиг хэлбэрийн керамогранит", "Гантиг", "Бараан модон хавтан, гуулин зураас", "Гипсэн тааз, далд гэрэл"),
    "modern_classic": ("Ёлк паркет", "Гантиг", "Будаг, молдинг", "Гипсэн тааз, карниз"),
    "soft_loft": ("Микроцемент", "Керамогранит", "Тоосгон өнгөлгөө, бетон", "Задгай тааз (хар будаг)"),
    "mongolian": ("Шинэс модон паркет", "Шаргал керамогранит", "Дулаан цагаан шавардлага", "Гипсэн тааз, цагаан"),
    "japanese": ("Цайвар модон паркет", "Саарал чулуун хээтэй керамогранит", "Шавар өнгийн шавардлага", "Гипсэн тааз, модон рейк"),
    "hanok": ("Модон паркет", "Саарал керамогранит", "Цагаан шавардлага", "Гипсэн тааз, цагаан"),
    "trend_2026": ("Байгалийн царс модон паркет", "Чулуун хээтэй матт керамогранит", "Шохойн шавардлага, цайвар эрдэс өнгө", "Гипсэн тааз, далд гэрэл"),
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
    for key, words in SH.KINDS + (("dining", ("зочны заал", "хоолны заал", "үйлчилгээний заал", "хоолны танхим")), ("meeting", ("хурл", "уулзал", "meeting")), ("manager", ("захирал", "захирл", "менежер", "дарга", "даргын", "кабинет")),
                       ("reception", ("ресепшн", "хүлээн авах", "үүдний", "лобби", "reception")),
                       ("kitchen", ("гал тогоо", "кофе", "цайны", "хоол")), ("wc", jarvis_arch_wet()),
                       ("server", ("сервер", "техник")), ("storage", ("агуулах", "архив", "хадгал")),
                       ("open", ("ажлын", "нээлттэй", "open", "оффис", "ажилтн")), ("corridor", ("коридор", "шат", "тамбур"))):
        if any(_f(k) in n for k in words):
            return key
    return "other"


def jarvis_arch_wet():
    return AR.WET


def venue(plan):
    """Өөрийн тавилга, хуудастай төрлийн модуль: jarvis_cafe, jarvis_shop; оффис, айлд None."""
    return JC if JC.is_food(plan) else SH if SH.is_shop(plan) else None


def name_of(plan):
    m = venue(plan)
    return m.MN[plan["purpose"]] if m else "Оффисын интерьер"


def _seats_text(plan, floors, short=False):
    """Зурсан суудал, ажлын байр, дэлгэцийн урт."""
    if SH.is_shop(plan):
        return SH.count_text(plan, SH._metrics(plan, floors)).split(" (" if short else "\n")[0].capitalize()
    n = sum(getattr(B, "seats", 0) for B, _ in floors)
    if JC.is_food(plan):
        return f"Суудал: {n}" if short else f"{n} суудал зурсан"
    return f"{n} ажлын байр"


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _chair(B, c, ang):
    """Сандал (450x450) c төвтэй, ang: ширээ рүү харах чиглэл."""
    x, y = c
    B.things.append(("chair", x, y, ang))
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
    if desks:
        dw = max(desks[0][2] - desks[0][0], desks[0][3] - desks[0][1])
        B.deskcell = min(dw, getattr(B, "deskcell", dw))
        la, da = CT.dims(B.plan, "desk") or (None, None)      # дэлгүүрийн ширээ: байрандаа багтвал бодит хэмжээгээр нь зурна
        la, da = (la, da) if la and da and la <= dw and da <= DESK_D else (dw, DESK_D)
        B.sched = getattr(B, "sched", []) + [("Ажлын ширээ", f"{la:.0f}x{da:.0f}", len(desks)), ("Ажлын сандал", "", len(desks))]
    for x0, y0, x1, y1, side, b, vert in desks:
        e, g = (dw - la) / 2, DESK_D - da                     # эсрэг талын ширээтэй нийлсэн ирмэг хэвээр
        if vert:
            x0, y0, x1, y1 = x0 + (g if side < 0 else 0), y0 + e, x1 - (g if side > 0 else 0), y1 - e
        else:
            x0, y0, x1, y1 = x0 + e, y0 + (g if side < 0 else 0), x1 - e, y1 - (g if side > 0 else 0)
        B.things.append(("desk", x0, y0, x1, y1, side, vert))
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


def _meeting(B, rect, want=None):
    """Хурлын ширээ, хаалга хаахгүй. Суудлын тоо. Дэлгүүрийн ширээ сонгосон бол яг тэр хэмжээг, багтахгүй бол ердийнхийг."""
    x0, y0, x1, y1 = rect
    LF, SF = want or (None, None)
    avoid = _blocked(B)
    best = None
    for long_x in (True, False):
        lw, sw = (x1 - x0, y1 - y0) if long_x else (y1 - y0, x1 - x0)
        S = min(1200, sw - 2 * 900)
        if S < 800 or (SF and SF > sw - 2 * 900) or (LF and LF > lw - 2 * 900):
            continue
        S, L = SF or S, LF or lw - 2 * 900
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
            if LF:
                break
            L -= 100
    if not best:
        return _meeting(B, rect) if want else 0
    (seats, _), cx, cy, L, S, k, ends, long_x, box = best
    tw, td = (L, S) if long_x else (S, L)
    B.things.append(("meeting", cx - tw / 2, cy - td / 2, cx + tw / 2, cy + td / 2))
    B.sched = getattr(B, "sched", []) + [("Хурлын ширээ", f"{L:.0f}x{S:.0f}", 1), ("Хурлын сандал", "", seats)]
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
    B.tables = getattr(B, "tables", []) + [(cx, cy, tw, td)]
    return seats


def _screen(B, rect, room):
    """Хурлын дэлгэц: цонх, хаалга, шилгүй хананд, аль болох богино талд (ширээний үзүүрт), ханын голд."""
    idx = next((i for i, r in enumerate(B.plan_lv["rooms"]) if r is room), None)
    if idx is None:
        return
    best = None
    for side, w in EL.room_walls(B, B.plan, B.plan_lv, idx, rect).items():
        busy = [(a, b) for _, a, b in w["open"]] + list(w["glass"]) + [(a, b) for n, a, b, _ in w["items"]]
        for a, b in jarvis_plan._subtract(0, w["L"], busy):
            for size in (1450, 1230):       # 65", 55"
                if b - a < size + 200:
                    continue
                m = min(max(w["L"] / 2, a + 100 + size / 2), b - 100 - size / 2)
                (px, py), (qx, qy) = EL.world(rect, side, m - size / 2, 0), EL.world(rect, side, m + size / 2, 80)
                box = (min(px, qx), min(py, qy), max(px, qx), max(py, qy))
                if any(PR._overlap(box, z) for z in B.doorz):
                    continue
                key = (size, abs(m - w["L"] / 2) < 300, -w["L"])
                if best is None or key > best[0]:
                    best = (key, box, size)
    if best:
        _, box, size = best
        B.pl("I-FURN", _rect(*box))
        B.items.append(("_screen", box, size, 80))
        B.boxes.append(box)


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


STALL_W = 950


def _stall(L, D):
    """Ариун цэврийн тасалгаанууд (L // 950 ширхэг): хаалт, дотогш нээгдэх хаалга, суултуур."""
    n = max(1, int(L // STALL_W))
    w, d = L / n, D
    out = [("pl", _rect(0, 0, L, d))]
    for k in range(n):
        x = k * w
        if k:
            out.append(("line", (x, 0), (x, d)))
        out.append(("line", (x + 90, d), (x + 90, d - 650)))   # хаалга нээлттэй байрлалд
        off = x + w / 2 - 225
        for p in PR._toilet(450, 700):
            out.append(("pl", [(u + off, v) for u, v in p[1]]) if p[0] == "pl" else (p[0], (p[1][0] + off, p[1][1])) + p[2:])
    return out


def _put(B, rect, items):
    """Тавилгуудыг хананы дагуу тавина (хаалга, багана, бие биеийг хаахгүй). Тавьсан хүрээнүүд."""
    done = []
    for fn, L, D, wall in items:
        tall = B.winz if fn.__name__ in EL.TALL else []   # өндөр тавилга цонх хаахгүй
        done.append(PR._place_items(B, rect, [(fn, L, D, "I-FURN", wall)],
                                    _blocked(B) + tall + [b for d in done for b in d]))
    return done


def _center(box):
    return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)


def furniture(B, rect, room, door_zones):
    """floor_ops-ийн furniture_fn: оффисын өрөөний төрлөөр тавилга. True = тавьсан."""
    if venue(B.plan):
        return venue(B.plan).furniture(B, rect, room, door_zones)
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
        own = CT.dims(B.plan, "mtable") or (None, None)
        B.mseats += _meeting(B, rect, own if own[0] else None)
        _screen(B, rect, room)
        return True
    if k == "manager":
        own = (CT.dims(B.plan, "boss") or (None, None))[0]
        got = _put(B, rect, [(_boss_set, own or 1600, 2250, True)])
        if own and not got[0]:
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
        own, n = CT.dims(B.plan, "sofa") or (None, None), len(B.items)
        if own[0] and own[1]:
            _put_after(B, rect, [(_couch, *own, True)])
        _put_after(B, rect, ([(_couch, 1600, 800, True)] if len(B.items) == n else []) + [(_shelf, 1200, 450, True)])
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
        if area >= 5:       # олон хүний ариун цэвэр: тасалгаатай
            for n, dep in ((3, 1500), (2, 1500), (2, 1450)):
                if PR._place_items(B, rect, [(_stall, STALL_W * n, dep, "A-FLOR-SANT", True)], _blocked(B)):
                    for _ in range(n):
                        PR._place_items(B, rect, [(PR._basin, 500, 400, "A-FLOR-SANT", True)], _blocked(B) + list(B.furn))
                    return True
        n = 1 if area < 6 else (2 if area < 10 else 3)
        PR._place_items(B, rect, [(PR._toilet, 450, 700, "A-FLOR-SANT", True)] * n
                        + [(PR._basin, 500, 400, "A-FLOR-SANT", True)] * (1 if n < 3 else 2), _blocked(B))
        return True
    return False


def _put_after(B, rect, items):
    """Нэмэлт тавилга: өмнө тавьсантай давхцуулахгүй, багтахгүй бол орхино."""
    for fn, L, D, wall in items:
        tall = B.winz if fn.__name__ in EL.TALL else []
        PR._place_items(B, rect, [(fn, L, D, "I-FURN", wall)], _blocked(B) + tall + list(B.furn))


# ---------- Хуудас бүрийн нэмэлт зураг ----------
PANEL_LM, LIGHT_LOSS = 3600, 0.6   # 600x600 LED хавтангийн гэрлийн урсгал, ашиглалт x бохирдлын коэффициент (таамаг)


def _panels(w, d, lux):
    """w×d м өрөөнд lux хангах хавтангийн (nx, ny), бараг тэгш алхамтай."""
    need = w * d * lux / (PANEL_LM * LIGHT_LOSS)
    lim = (max(1, int(w / 1.2)), max(1, int(d / 1.2)))
    fits = [(a, b) for a in range(1, lim[0] + 1) for b in range(1, lim[1] + 1) if a * b >= need - 0.05]
    if not fits:
        return lim
    return min(fits, key=lambda t: t[0] * t[1] + 2 * abs(math.log((w / t[0]) / (d / t[1]))))


def _tile_grid(B, rect):
    """600x600 хавтангийн тор, өрөөний төвөөс тэгш хэмтэй."""
    x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    x = cx - 600 * math.floor((cx - x0) / 600)
    while x < x1:
        if x > x0 + 1:
            B.line("I-CLNG", (x, y0), (x, y1))
        x += 600
    y = cy - 600 * math.floor((cy - y0) / 600)
    while y < y1:
        if y > y0 + 1:
            B.line("I-CLNG", (x0, y), (x1, y))
        y += 600


def _ceiling(B, P, rects, door_zones):
    if B.plan.get("light"):            # давхаргат гэрэлтүүлэг
        lv = next(i for i, v in enumerate(B.plan["levels"]) if v is B.plan_lv)
        LT.draw_plan(B, rects, [r for r in LT.design(B.plan) if r["level"] == lv], lambda q: _tile_grid(B, q))
        return
    for rect, r, num, area in rects:
        x0, y0, x1, y1 = rect
        k = _kind(r["name"])
        if venue(B.plan) and venue(B.plan).ceiling_room(B, rect, k):
            continue
        if k in ("wc", "server"):
            B.text("I-CLNG", "ГТ", ((x0 + x1) / 2, y0 + B.h(4)), 2.0)  # гипсэн тааз
            r = 100 + B.h(0.5)
            for fy in (0.5, 0.75, 0.3, 0.85, 0.2):      # өрөөний дугаар, хаалганы тэмдэгтэй давхцуулахгүй
                c = ((x0 + x1) / 2, y0 + (y1 - y0) * fy)
                if not any(PR._overlap((c[0] - r, c[1] - r, c[0] + r, c[1] + r), b) for b in B.boxes):
                    break
            B.circle("I-LITE", c, 100)
            continue
        _tile_grid(B, rect)
        # LED хавтан гэрэл 600x600: зорилтот лк-аар урьдчилсан тоо (инженер тооцоолж батална)
        for lx, ly in LT.panel_spots(rect, k):
            B.pl("I-LITE", _rect(lx - 300, ly - 300, lx + 300, ly + 300))
            B.line("I-LITE", (lx - 300, ly - 300), (lx + 300, ly + 300))
            B.line("I-LITE", (lx - 300, ly + 300), (lx + 300, ly - 300))


BARS = {}        # {давхрын id: заалын булангаас тооцсон барын хүрээ} (шалны хуудас тавилгагүй зурагддаг)


def _around(rect, hole):
    """rect-ээс hole-ийг хассан тэгш өнцөгтүүд."""
    x0, y0, x1, y1 = rect
    a, b, c, d = hole
    out = [(x0, y0, a, y1), (c, y0, x1, y1), (a, y0, c, b), (a, d, c, y1)]
    return [q for q in out if q[2] - q[0] > 20 and q[3] - q[1] > 20]


def _floor(B, P, rects, door_zones):
    lv = next(i for i, v in enumerate(B.plan["levels"]) if v is B.plan_lv)
    soft = {t["idx"]: (mod, t) for mod in (CP, PQ) for t in mod.rooms(B.plan) if t["level"] == lv}
    for i, (rect, r, num, area) in enumerate(rects):
        k = _kind(r["name"])
        if i in soft:                  # хивсэнцэр, зигзаг шал: хавтан, банз бүрээр нь
            mod, t = soft[i]
            mod.draw(B, t, rect)
            if t["hole"]:
                x, y = rect[0] - t["rect"][0], rect[1] - t["rect"][1]
                a, b, c, d = t["hole"]
                B.pl("I-FLOR-PATT", _rect(a + x, b + y, c + x, d + y), hatch=("I-FLOR-PATT", "_USER_X", 0.9 * B.sc))
            continue
        wet = k in ("wc", "kitchen")
        pat = ("I-FLOR-PATT", "_USER_X", 0.9 * B.sc) if wet else ("I-FLOR-PATT", "_USER", 1.6 * B.sc)
        x0, y0, x1, y1 = rect
        bar = BARS.get(id(B.plan_lv)) if k == "dining" else None
        if bar:            # барын хэсэгт хавтан, заалд үндсэн шал
            a, b, c, d = bar[0] + x0, bar[1] + y0, bar[2] + x0, bar[3] + y0
            B.pl("I-FLOR-PATT", _rect(a, b, c, d), hatch=("I-FLOR-PATT", "_USER_X", 0.9 * B.sc))
            for q in _around(rect, (a, b, c, d)):
                B.pl("I-FLOR-PATT", _rect(*q), hatch=pat)
            continue
        B.pl("I-FLOR-PATT", _rect(x0, y0, x1, y1), hatch=pat)
    if not (B.plan.get("accent") or B.plan.get("wallart")):
        return
    q = max(60, B.h(1.0))
    tagged = set()
    for t in EL.collect(B.plan, LT.furniture_fn(B.plan)):      # онцлох хана: ханын дагуу өнгөт зурвас, код нь
        if t["level"] != lv or not t.get("mat"):
            continue
        rect, lay = rects[t["idx"]][0], FN.MATS[t["mat"]]["layer"]
        d = t["wall"].get("design")
        for a, b in WD.spans(d) if d else jarvis_plan._subtract(0, t["wall"]["L"], [(p, e) for _, p, e in t["wall"]["open"]]):
            (ax, ay), (bx, by) = EL.world(rect, t["side"], a, 0), EL.world(rect, t["side"], b, q)
            B.pl(lay, _rect(min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)), hatch=(lay, "SOLID", 1))
        if t["mat"] == "plaster":        # өрөөний хэд хэдэн хананд: тэмдгийг нэг удаа
            if t["idx"] in tagged:
                continue
            tagged.add(t["idx"])
        w, h = B.h(4.6), B.h(1.7)
        off = q + B.h(1) + (h if t["side"] in ("back", "front") else w)
        best = None
        for k, more in [(k, e) for e in (0, 5) for k in (0.5, 0.35, 0.65, 0.2, 0.8, 0.1, 0.9)]:    # бичиг, хаалгатай давхцахгүй цэг
            p = EL.world(rect, t["side"], d["x0"] + (d["x1"] - d["x0"]) * k if d else t["wall"]["L"] * k, off + B.h(more))
            box = (p[0] - w, p[1] - h, p[0] + w, p[1] + h)
            n = 3 * sum(PR._overlap(box, z) for z in B.boxes) + sum(PR._overlap(box, z) for z in B.doorz) + \
                (box[0] < rect[0] or box[1] < rect[1] or box[2] > rect[2] or box[3] > rect[3])
            if best is None or n < best[0]:
                best = (n, p, box)
        B.boxes.append(best[2])
        B.pl(lay, _rect(*best[2]))
        B.text("A-ANNO-TEXT", t["tag"], best[1], 2.2)


def _power(B, P, rects, door_zones):
    for (x, y) in getattr(B, "ws", []):
        # ажлын байр бүрт: 2 залгуур + 1 сүлжээ (шалны хайрцаг)
        B.pl("I-ELEC", _rect(x - 150, y - 150, x + 150, y + 150))
        B.line("I-ELEC", (x - 150, y), (x + 150, y))
        B.circle("I-ELEC", (x, y), 60)
    if venue(B.plan):
        venue(B.plan).floor_points(B)
    for idx, (rect, r, num, area) in enumerate(rects):
        walls = EL.room_walls(B, B.plan, B.plan_lv, idx, rect)
        for side, u, z, what in EL.devices(walls, _kind(r["name"])):   # ханын дэлгээстэй нэг байрлал
            p = EL.world(rect, side, u)
            if what == "switch":
                B.pl("I-ELEC", _rect(p[0] - 70, p[1] - 70, p[0] + 70, p[1] + 70))
                continue
            B.circle("I-ELEC", p, 100)
            if side in ("back", "front"):
                B.line("I-ELEC", (p[0] - 100, p[1]), (p[0] + 100, p[1]))
            else:
                B.line("I-ELEC", (p[0], p[1] - 100), (p[0], p[1] + 100))


def _partitions(B, P, rects, door_zones):
    """Хаалт ханын төрөл: хоёр өрөөний хоорондох хэсэг бүрээр; нэг шулуун дээрх ижил төрлийг нэг тэмдгээр."""
    rooms = B.plan_lv["rooms"]
    segs = {}
    for i, r in enumerate(rooms):
        for q in rooms[i + 1:]:
            kinds = {_kind(r["name"]), _kind(q["name"])}
            tag = "ХХ-2" if "wc" in kinds else ("ХХ-3" if EL.is_glass(B.plan, r, q) else "ХХ-1")
            for o, c, a, b in jarvis_plan._shared(r, q, 0.05):
                segs.setdefault((o, round(c, 1), tag), []).append((a, b, c))
    for (o, _, tag), iv in segs.items():
        merged = []
        for a, b, c in sorted(iv):
            if merged and a <= merged[-1][1] + 0.05:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b, c])
        for a, b, c in merged:
            r_ = B.h(4.5)
            best = None
            for t in (0.5, 0.35, 0.65, 0.2, 0.8, 0.1, 0.9):  # хаалга, бичиг давхцахгүй цэг
                m = (a + (b - a) * t) * 1000
                pos = P(m, c * 1000) if o == "h" else P(c * 1000, m)
                box = (pos[0] - r_, pos[1] - r_ * 0.7, pos[0] + r_, pos[1] + r_ * 0.7)
                n = sum(PR._overlap(box, z) for z in list(B.boxes) + list(B.doorz))
                if best is None or n < best[0]:
                    best = (n, pos, box)
            _, pos, box = best
            B.boxes.append(box)
            B.pl("I-PART-TYPE", [(pos[0] - r_, pos[1]), (pos[0], pos[1] + r_ * 0.7), (pos[0] + r_, pos[1]),
                                 (pos[0], pos[1] - r_ * 0.7)])
            B.text("I-PART-TYPE", tag, pos, 1.8)
    B.unmarked = [num for rect, r, num, area in rects if not EL.marker(B, rect)]


SHEETS = [
    ("partition", "Хаалт хананы байгуулалт", None, _partitions),
    ("furniture", "Тавилгын байгуулалт", furniture, None),
    ("ceiling", "Таазны байгуулалт", None, _ceiling),
    ("floor", "Шалны байгуулалт", None, _floor),
    ("power", "Залгуурын байгуулалт", furniture, _power),
]


def build_office(plan, project="Оффисын интерьер", style=None, author="JARVIS", sc=None, elevations=True):
    """Оффисын интерьерийн иж бүрдэл: давхар бүрт 5 хуудас, дээр нь өрөө бүрийн ханын дэлгээс. acadpro.build-ийн хэлбэрийн үр дүн."""
    style = style or AR.DEFAULT_STYLE
    types = PR.opening_types(plan)
    grid = PR.shared_axes(plan)
    vw, vh = PR.VIEW[2] - PR.VIEW[0] - 10, PR.VIEW[3] - PR.VIEW[1] - 4
    import jarvis_scheme
    fin = jarvis_scheme.finish(plan, FINISH.get(style, FINISH["scandinavian"]))
    food = venue(plan)                     # кофе шоп, бар (jarvis_cafe) эсвэл дэлгүүр, салон, спа (jarvis_shop)
    if food:
        pre = [PR.floor_ops(plan, i, 100, types, grid=grid, furniture_fn=furniture, tables=False)[0] for i in range(len(plan["levels"]))]
        food.remember_lights(plan, pre)
        BARS.clear()
        for B in pre:
            if getattr(B, "bar", None):
                x, y = next((q[0][0], q[0][1]) for q in B.room_rects if PR._overlap(q[0], B.bar["box"]))
                b = B.bar["box"]
                BARS[id(B.plan_lv)] = (b[0] - x, b[1] - y, b[2] - x, b[3] - y)
    scales = (50, 75, 100, 150, 200) if food else PR.SCALES
    sheets_out, model, all_floors = [], [], []
    for s in ([sc] if sc else scales):
        sheets_out, model, all_floors, ok, ox = [], [], [], True, 0.0
        for li in range(len(plan["levels"])):
            for key, title, ffn, ov in SHEETS:
                if key == "floor" and (plan.get("accent") or plan.get("wallart")):
                    title = "Шал, ханын өнгөлгөө"
                if food and key == "ceiling":
                    ffn = food.ceiling_marks
                if key == "ceiling" and plan.get("light"):
                    ffn = LT.reserve(plan)
                name = (f"{li + 1}-р давхар: " if len(plan["levels"]) > 1 else "") + title
                B, rooms = PR.floor_ops(plan, li, s, types, ox=ox, title=name, grid=grid,
                                        furnish=key in ("furniture", "power") or ((food or plan.get("light")) and key == "ceiling"), furniture_fn=ffn, overlay=ov,
                                        tables=False)
                _legend(B, key, rooms, fin, plan)
                bb = PR._bbox(B.ops)
                if (bb[2] - bb[0]) / s > vw or (bb[3] - bb[1]) / s > vh:
                    ok = False
                model += B.ops
                sheets_out.append((name, B, rooms, bb))
                if key == "furniture":
                    all_floors.append((B, rooms))
                ox += max(bb[2] - bb[0] + 15000, 1.3 * (PR.VIEW[2] - PR.VIEW[0]) * s)   # хөрш хуудас цонхонд харагдахгүй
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
    chk += food.checks(plan, all_floors) if food else seat_checks(plan, all_floors)
    res = {"model": model, "sheets": sheets, "sc": s, "types": types, "checks": chk, "seats": seats, "style": style, "purpose": plan.get("purpose"), "count": _seats_text(plan, all_floors)}
    if not elevations:
        return res
    if plan.get("light"):
        res["checks"] += LT.check(plan, LT.design(plan))
    _extra_sheets(res, plan, project, author)
    EL.append(res, plan, furniture, fin[2], project=project, author=author)
    return _front_sheets(res, plan, fin, all_floors, project, author)


def _extra_sheets(res, plan, project, author):
    """Ус, бохирын байгуулалт, тавилгын дэталь, чадлын жагсаалтыг үндсэн планы дараа нэмнэ."""
    types, grid = PR.opening_types(plan), PR.shared_axes(plan)
    floors = [PR.floor_ops(plan, i, 100, types, grid=grid, furniture_fn=furniture, tables=False)[0] for i in range(len(plan["levels"]))]

    def panels(w, d, kind):
        nx, ny = _panels(w, d, NM.LUX.get(kind, 200))
        return nx * ny
    for make in (lambda x: WN.sheets(plan, x), lambda x: LT.sheets(plan, x), lambda x: venue(plan).equipment_sheets(floors, x) if venue(plan) else [], lambda x: MEP.water_sheets(plan, floors, x), lambda x: (venue(plan) or DT).detail_sheets(floors, x), lambda x: MEP.power_sheets(plan, floors, panels, x)):
        for title, D, center, sc in make(EL.right_edge(res) + 15000):
            scale = "-" if title.startswith("Чадлын") else f"1:{sc}"
            info = {"project": project, "sheet_title": title, "scale": scale, "sheet": "1/1", "date": date.today().strftime("%Y.%m.%d"), "author": author}
            res["sheets"].append({"name": f"01 {title}"[:30], "center": center, "sc": sc, "paper": PR.title_block(info), "bbox": PR._bbox(D.ops),
                                  "ops": D.ops, "scale": scale})
            res["model"] = res["model"] + D.ops
            bad = PR.text_overlaps(D.ops)
            if bad:
                res["checks"].append(("warn", title, f"{len(bad)} бичиг ойрхон ({', '.join(bad[:2])})"))


def _side_note(B, tx, ty, lines, beside=False):
    """Хүснэгтийн баруун талд, эсвэл багтахгүй бол дор нь тайлбар мөрүүд."""
    bb = PR._bbox(B.ops)
    wide = B.h(126 + max(len(t) for t in lines) * 1.35)
    if beside:
        x, y = x_of(B, 0) - B.h(8), ty - B.h(3.5)
    elif max(bb[2], tx + wide) - min(bb[0], tx) <= B.h(PR.VIEW[2] - PR.VIEW[0] - 10):
        x, y = tx + B.h(126), ty - B.h(3.5)
    else:
        x, y = tx, min(o[2][k][1] for o in B.ops[-60:] if o[0] == "pline" and o[1] == "A-ANNO-TABL" for k in range(4)) - B.h(4)
    for i, t in enumerate(lines):
        B.text("A-ANNO-TABL", t, (x, y - B.h(5 * i)), 2.2, align="l")


FURN_MN = {"_backbar": "Барын ар тавцан", "_frontbar": "Барын урд тавцан", "_boss_set": "Захирлын ширээ, 3 сандалтай", "_front_desk": "Ресепшний тавцан, сандалтай", "_counter": "Цайны тавцан, угаалтууртай",
           "_round_table": "Дугуй ширээ, 4 сандалтай", "_rack": "Серверийн тавиур", "_shelf": "Тавиур, шүүгээ", "_couch": "Буйдан",
           "_screen": "Ханын дэлгэц (хурлын өрөө)", "_fridge": "Хөргөгч", "_toilet": "Суултуур", "_basin": "Угаалтуур", "_stall": "Ариун цэврийн тасалгаа, суултууртай"}


def schedule(floors):
    """Тавилга, тоноглолын түүвэр: [(нэр, хэмжээ, тоо)] зурсан тавилгаас."""
    out = {}
    for B, _ in floors:
        for name, size, n in getattr(B, "sched", []):
            out[(name, size)] = out.get((name, size), 0) + n
        for fn, _, L, D in B.items:
            if fn[1:] in JC.EQUIP and fn[1:] not in SH.SIZED or fn in ("_vestibule", "_banquette", "_highbar", "_cafetable") or fn == "_sofa_set" and JC.is_food(B.plan):   # өөрийн жагсаалттай
                continue
            n = max(1, int(L // STALL_W)) if fn == "_stall" else 1
            size = {"_stall": f"{L / n:.0f}x{D:.0f}", "_boss_set": f"{L:.0f}x800", "_front_desk": f"{L:.0f}x600",
                    "_round_table": "Ø800"}.get(fn, f"{L:.0f}x{D:.0f}")
            if B.plan.get("purpose", "house") in FN.HOME:
                import jarvis_house
                size = jarvis_house.size(fn, L, D)
            key = (WR.label(B.plan, fn, L, D) or FURN_MN.get(fn) or JC.EQUIP.get(fn[1:], (fn.strip("_"),))[0], size)
            out[key] = out.get(key, 0) + n
    return [(a, b or "жишиг загвар", n) for (a, b), n in out.items()]


SEATS = {"_boss_set": 3, "_front_desk": 1, "_round_table": 4}          # тавилгын бүлэг дотор зурсан сандал


HOME_FN = {"sofa": "_sofa_set", "dtable": "_dining"}          # айлд дэлгүүрээс сонгодог тавилга


def _home_slots(floors, plan):
    """Айлын slots. all: {тавилга: тоо}, wide: зурсан сандлын хамгийн их өргөн, мм."""
    import jarvis_house
    items = [(fn, L, D) for B, _ in floors for fn, _, L, D in B.items]
    out = {}
    for kind, name in HOME_FN.items():
        got = [tuple(map(int, jarvis_house.size(fn, L, D).split("x"))) for fn, L, D in items if fn == name]
        if got:
            out[kind] = {"n": len(got), "sizes": [(q, got.count(q)) for q in dict.fromkeys(got)]}
    names = [fn for fn, *_ in items]
    import jarvis_modern
    eat = [(jarvis_modern.eat(plan, L, D), L) for fn, L, D in items if fn == "_dining"]
    if n := sum(2 * q["side"] for q, _ in eat) + 4 * names.count("_round_table"):
        out["dchair"] = {"n": n, "sizes": [], "wide": min([(L - 2 * q["u"]) / q["side"] for q, L in eat] + [600])}
    if out:
        out["all"] = {fn: names.count(fn) for fn in names}
    return out


def home_code(plan, fn, size):
    """Айлын тавилгын нэрний өмнөх тэмдэг ("Т-5 "): дэлгүүрээс сонгосон, яг тэр хэмжээгээр зурагдсан бол."""
    kind = next((k for k, v in HOME_FN.items() if v == fn), None)
    have = (CT.clean(plan.get("products")).get(kind) if kind and plan.get("purpose", "house") in FN.HOME else None) or {}
    return CT.CODE[kind] + " " if have and "{}x{}".format(*CT.furn_size(have["size"])) == size else ""


def slots(floors):
    """Дэлгүүрээс сонгож болох тавилга: {төрөл: {'n': тоо, 'sizes': [(зурсан хэмжээ, тоо)], 'cell': ширээний зай}}."""
    rows = schedule(floors)
    if floors and floors[0][0].plan.get("purpose", "house") in FN.HOME:
        return _home_slots(floors, floors[0][0].plan)
    out = {}
    for kind, name in (("desk", "Ажлын ширээ"), ("mtable", "Хурлын ширээ"), ("boss", FURN_MN["_boss_set"]), ("sofa", FURN_MN["_couch"])):
        got = [(s, n) for a, s, n in rows if a == name and re.fullmatch(r"\d+x\d+", s)]
        if got:
            out[kind] = {"n": sum(n for _, n in got), "sizes": [(tuple(map(int, s.split("x"))), n) for s, n in got]}
    n = sum(n for a, _, n in rows if a in ("Ажлын сандал", "Хурлын сандал")) + sum(SEATS.get(fn, 0) for lv in floors for fn, *_ in lv[0].items)
    dn = sum(n for a, _, n in rows if a == "Сандал")
    out.update({k: {"n": v, "sizes": []} for k, v in (("chair", n), ("dchair", dn)) if v})
    if "desk" in out:
        out["desk"]["cell"] = min(lv[0].deskcell for lv in floors if hasattr(lv[0], "deskcell"))
    return out


def plan_slots(plan):
    """slots, гэхдээ бүх хуудсыг зуралгүйгээр."""
    types, grid = PR.opening_types(plan), PR.shared_axes(plan)
    fn = LT.furniture_fn(plan) if plan.get("purpose", "house") in FN.HOME else furniture
    return slots([(PR.floor_ops(plan, i, 100, types, grid=grid, furniture_fn=fn, tables=False)[0], None) for i in range(len(plan["levels"]))])


def bought(plan, sl):
    """{төрөл: тоо}: сонгосон барааны хэмжээгээр бодитоор зурагдсан ширхэг. Багтаагүй бол байхгүй."""
    out = {}
    for k, r in CT.clean(plan.get("products")).items():
        if k in CT.FURN and k in sl:
            L, D = CT.furn_size(r["size"])
            n = sl[k]["n"] if k in ("chair", "dchair") else sum(n for (a, b), n in sl[k]["sizes"] if a == L and (k == "boss" or D in (None, b)))
            if n:
                out[k] = n
    return out


FURN_ROW = {"desk": "Ажлын ширээ", "mtable": "Хурлын ширээ", "boss": FURN_MN["_boss_set"], "sofa": FURN_MN["_couch"], "dchair": "Сандал"}


def _furn_rows(plan, floors):
    """Түүврийн мөрүүд: дэлгүүрээс сонгосон тавилгад тэмдэг, барааны нэр; доор нь эх сурвалж, үнэ."""
    have, n = CT.clean(plan.get("products")), bought(plan, slots(floors))
    mark, home = {}, plan.get("purpose", "house") in FN.HOME
    for k in n if not home else ():
        size = "{}x{}".format(*CT.furn_size(have[k]["size"]))
        for name in ("Ажлын сандал", "Хурлын сандал") if k == "chair" else (FURN_ROW[k],):
            mark[name] = (k, size)
    rows = []
    if home:                                             # айлд хоолны сандал ширээтэйгээ нэг мөрөнд
        own = {WR.label(plan, fn, *q) or FURN_MN.get(fn): k for k, fn in HOME_FN.items() if k in n for q in {i[2:] for f in floors for i in f[0].items if i[0] == fn}}
        mark = {name: (k, "{}x{}".format(*CT.furn_size(have[k]["size"]))) for name, k in own.items()}
    for name, size, c in schedule(floors):
        k, own = mark.get(name, (None, ""))
        if (home or k in ("desk", "sofa")) and size != own or k in ("mtable", "boss") and not size.startswith(own.split("x")[0] + "x"):
            k = None
        rows.append((f"{CT.CODE[k]} {name}".replace("Зууван", "Хоолны") if k else name, size, c))
    src = []
    for k, c in n.items():
        r = have[k]
        src.append((f"{CT.CODE[k]}: {CT.label(k, r, 43)}"[:48], (CT.money(r).replace("₮", " төг") if r["price"] else "")[:20], c))
        src.append((f"{CT._site(r['url'])}, {r['date']}", "захиалагчийн үнэ" if r["own"] else "", ""))
    return rows, src


def _front_sheets(res, plan, fin, floors, project, author):
    """Иж бүрдлийн эхний хоёр хуудас: зургийн жагсаалт + ерөнхий тайлбар + эх сурвалж; материал, тавилгын түүвэр."""
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    sc, furn, home = 100, LT.furniture_fn(plan), plan.get("purpose", "house") in FN.HOME
    T = "A-ANNO-TABL"
    left = min(sh["bbox"][0] for sh in res["sheets"]) - 15000
    made = []

    def sheet(title, x):
        B = PR.Builder(sc)
        made.append((title, B, x))
        return B
    x2 = left - vw * sc
    x1 = x2 - vw * sc - 15000
    # 1: жагсаалт, тайлбар
    B = sheet("Зургийн жагсаалт, тайлбар", x1)
    top = (vh - 14) * sc
    n0 = len(res["sheets"]) + 2
    rows = [("01", "Зургийн жагсаалт, ерөнхий тайлбар", "-"), ("02", "Материал, тавилгын түүвэр", "-")]
    plans = [sh for sh in res["sheets"] if not sh.get("elev")]
    elev = [sh for sh in res["sheets"] if sh.get("elev")]
    rows += [(f"{i + 3:02d}", re.sub(r"^\d+ ", "", sh["name"]), sh.get("scale", f"1:{sh['sc']}")) for i, sh in enumerate(plans)]
    if elev:
        a, b = len(plans) + 3, n0
        rows.append((f"{a:02d}-{b:02d}" if b > a else f"{a:02d}", f"Ханын дэлгээс 01-{res.get('walls', 0):02d}, өрөө бүрээр", f"1:{elev[0]['sc']}"))
    PR._table(B, x1 + 500, top, "Зургийн жагсаалт", [("Хуудас", 18), ("Зургийн нэр", 92), ("Масштаб", 22)], rows[:27])
    if home and len(rows) > 27:
        PR._table(B, x1 + 14500, top, "Зургийн жагсаалт, үргэлжлэл", [("Хуудас", 18), ("Зургийн нэр", 92), ("Масштаб", 22)], rows[27:])
    people = int(plan.get("occupants") or 0)
    y = top - B.h(7 * max(0, len(rows) - 26)) if home else _source_table(B, x1 + 14500, top, plan["purpose"] if SH.is_shop(plan) else JC.is_food(plan))
    food = venue(plan)
    notes = [f"{food.MN[plan['purpose']]} {plan['w']:g} x {plan['d']:g} м (гадна хэмжээ), {_seats_text(plan, floors)}." if food else
             f"Барилга {plan['w']:g} x {plan['d']:g} м (гадна хэмжээ), {people or res['seats']} ажилтан, {res['seats']} ажлын байр зурсан.",
             "Бүх хэмжээ миллиметрээр, түвшин метрээр. Хэмжээг зургаас масштабаар бүү хэмж, тоогоор нь дага.",
             "Захиалга, угсралтын өмнө бүх хэмжээг газар дээр нь хэмжиж баталгаажуулна.",
             "Материалын хэмжээ цэвэр тоо, хаягдал, нөөц ороогүй.",
             "Цахилгаан, гэрэлтүүлэг, агааржуулалт, сантехник, галын хэсгийг эрх бүхий инженер тооцоолж батална.",
             "МН: Монголын норм (яамны сайт дахь эхээс уншсан, архитектор хүчинтэй эхтэй нь тулгана).",
             "Гадаад, зөвлөмж: харьцуулах жишиг, Монголд заавал мөрдөх шаардлага биш."]
    if home:
        notes[0] = f"Байшин {plan['w']:g} x {plan['d']:g} м (гадна хэмжээ), {len(plan['levels'])} давхар, давхрын өндөр {plan['storey']:g} м."
        now = jarvis_modern.used(plan, {n for lv in floors for n, *_ in lv[0].items})
        half = (len(now) + 1) // 2
        notes[5:] = ([f"2026 оны чиг хандлагаар: {', '.join(now[:half])}" + "."] + ["Мөн " + ", ".join(now[half:]) + "."] * bool(now[half:]) if now else []) + ["Тавилгын байрлал бүх хуудсанд нэг: план, дэлгээс, залгуур, ус бохир хоорондоо таарна.",
                     "Халаалт, агааржуулалт, гадна шугам сүлжээ, конструкцийн тооцоо энэ иж бүрдэлд ороогүй."]
    B.text(T, "Ерөнхий тайлбар", (x1 + 14500, y - B.h(9)), 3.5, "l")
    for i, t in enumerate(notes):
        B.text(T, f"{i + 1}. {t}", (x1 + 14500, y - B.h(16 + 5.2 * i)), 2.2, "l")
    # 2: түүвэр
    B = sheet("Материал, тавилгын түүвэр", x2)
    total = EL.wall_totals(plan, furn)
    under = jarvis_plan.jarvis_form.basement(plan)
    for k, v in (EL.wall_totals(under, furn) if under else {}).items():         # зоорийн хана түүвэрт хамт
        total[k] = total.get(k, 0) + v
    names = EL.finish_names(fin[2], [t for t in EL.collect(plan, furn) if t.get("mat")] if plan.get("accent") or plan.get("wallart") else (), plan)
    floor1 = CT.labels(plan).get("Ш-1", fin[0])
    dry = sum(a for lv in floors for rect, r, _, a in lv[0].room_rects if _kind(r["name"]) not in ("wc", "kitchen"))
    wet = sum(a for lv in floors for rect, r, _, a in lv[0].room_rects if _kind(r["name"]) in ("wc", "kitchen"))
    gyp = sum(a for lv in floors for rect, r, _, a in lv[0].room_rects if _kind(r["name"]) in ("wc", "server"))
    bars = sum((b[2] - b[0]) * (b[3] - b[1]) / 1e6 for b in (getattr(lv[0], "bar", {}).get("box") for lv in floors) if b)
    dry, wet = dry - bars, wet + bars          # барын доор хавтан
    raw = 0.0
    if plan.get("light"):
        lit = LT.design(plan) + (LT.design(under) if under else [])
        gyp = sum(r["area"] for r in lit if LT.gypsum(plan, r["zone"]) and r["ctype"] not in LT.CL.RAW)
        raw = sum(r["area"] for r in lit if r["ctype"] in LT.CL.RAW)
    soft = {k: o["m2"] for k, o in CP.need(plan).items()}
    zig = PQ.need(plan)
    bare = max(0.0, dry - sum(soft.values()) - sum(o["dry"] for o in zig.values()))          # хивсэнцэр, зигзаг шалгүй үлдсэн хуурай шал
    left = max(0.0, wet - sum(o["wet"] for o in zig.values()))
    soft.update({k: o["m2"] for k, o in zig.items()})
    res["areas"] = {**total, "Ш-1": bare, "Ш-2": left, **soft, **{CT.CODE[k]: n for k, n in bought(plan, slots(floors)).items()}}       # үнийн дүн (jarvis_cost) яг энэ хэмжээгээр бодогдоно
    rows = [(k, names[k], f"{total[k]:.1f} " + ("м" if k == "ПЛ-1" else "м²")) for k in names if k in total]
    if plan.get("papers"):                               # обойны рулон; айлын таазыг эмульсдэнэ
        import jarvis_wallpaper as PP
        rows += PP.rows(plan, EL.collect(plan, furn), EL.ceiling_z(plan))
        if home:
            rows.append(("ТБ", "Таазны эмульс, цагаан", f"{dry + wet:.1f} м²"))
    rows += [("Ш-1", floor1, f"{bare:.1f} м²")] * (not soft or bare > 0.05) + [("Ш-2", fin[1], f"{left:.1f} м²")] * (not zig or left > 0.05) + CP.rows(plan) + PQ.rows(plan)
    rows += [("АХ", "Акустик хавтан 600x600" if plan.get("light") else fin[3], f"{dry + wet - gyp - raw:.1f} м²"),
             ("ГТ", "Гипсэн тааз" + (", загвар Т-1 ... таазны хуудсанд" if plan.get("ceilings") and plan.get("light") else ", далд гэрлийн ховилтой" if plan.get("light") else ""), f"{gyp:.1f} м²")]
    rows = [q for q in rows if q[0] != "АХ" or dry + wet - gyp - raw > 0.05]
    if raw:
        rows.append(("ИБ", "Ил бетон тааз: цэвэрлэх, засах, тоос тогтоогч матт лак", f"{raw:.1f} м²"))
    if any(k in total for k in ("ХӨ-5", "ХӨ-6", "ХӨ-9") if k not in CT.labels(plan)):
        rows.append(("", "Чулууны жин ~50-75 кг/м²: гипсэн хаалтын бэхэлгээг инженер шалгана", ""))
    rows += [("", n[:76], cost[:16]) for n, cost in CT.notes(plan)]          # сонгосон барааны эх сурвалж, огноо
    counts = {}
    for pl, li, lv in [(plan, li, lv) for li, lv in enumerate(plan["levels"])] + ([(under, 0, under["levels"][0])] if under else []):
        _, gaps = jarvis_plan.interior_walls(lv, plan["w"], plan["d"])
        for key in [PR.type_key(pl, li, o) for o in lv["openings"]] + \
                [("door", int(round((g[3] - g[2]) * 1000))) for g in gaps]:
            counts[key] = counts.get(key, 0) + 1
    res["takeoff"] = {"finish": list(rows)}                  # захиалагчид өгөх Excel (jarvis_bundle) яг энэ тоогоор гарна
    fit = min(7, 188 / (len(rows) + min(10, sum(k in counts for k in res["types"])) + 2))      # будгийн өнгө олон бол хоёр хүснэгтийг шахаж багтаана
    y = PR._table(B, x2 + 500, top, "Өнгөлгөөний материал", [("Тэмдэг", 16), ("Материал", 124), ("Хэмжээ", 26)], rows, row_mm=fit)
    rows = [(t, PR.OPENING_MN[k[0]] + f" {k[1]}x{PR.opening_h(plan, k)} мм" + (f", {WN.TYPES[k[4]]['name'].lower()}, {WN.COLOR_MN[k[6]]} {WN.MATS[k[5]][0]}" if len(k) > 2 else ""), str(counts[k]))
            for k, t in sorted(res["types"].items(), key=lambda kv: (kv[1].split("-")[0], int(kv[1].split("-")[-1]))) if k in counts]
    res["takeoff"]["openings"] = list(rows)
    PR._table(B, x2 + 500, y - B.h(12), "Цонх, хаалганы түүвэр", [("Тэмдэг", 16), ("Нэр, хэмжээ", 124), ("Тоо", 26)], rows[:10], row_mm=fit)
    frows, src = _furn_rows(plan, floors)
    items = frows + FN.art_rows(EL.collect(plan, furn), True, plan)
    res["takeoff"]["furniture"] = list(items)
    cap = (42 if home else 28) - len(src)                # айлд мөр олон: хүснэгтийг шахаж багтаана
    if len(items) > cap:
        items = items[:cap - 1] + [(f"өөр {len(items) - cap + 1} нэр төрөл: тавилгын хуудсуудад", "", "")]
    PR._table(B, x2 + 19500, top, "Тавилга, тоноглолын түүвэр", [("№", 12), ("Нэр", 96), ("Хэмжээ, мм", 40), ("Тоо", 20)],
              [(str(i + 1), a, b, str(n)) for i, (a, b, n) in enumerate(items)] + [("", a, b, str(n)) for a, b, n in src],
              row_mm=min(7, 203 / (len(items) + len(src) + 1)))
    front = []
    for title, B, x in made:
        info = {"project": project, "sheet_title": title, "scale": "-", "sheet": "1/1", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        front.append({"name": f"01 {title}", "center": (x + vw * sc / 2, vh * sc / 2), "sc": sc, "paper": PR.title_block(info),
                      "bbox": PR._bbox(B.ops), "ops": B.ops})
        res["model"] = res["model"] + B.ops
        bad = PR.text_overlaps(B.ops)
        if bad:
            res["checks"].append(("warn", title, f"{len(bad)} бичиг ойрхон ({', '.join(bad[:2])})"))
    res["sheets"] = front + res["sheets"]
    EL.renumber(res)
    return res


def _source_table(B, x, y, food=False):
    """Эх сурвалжийн хүснэгт (агуулга нь урт тул жижиг үсгээр)."""
    T, rh = "A-ANNO-TABL", B.h(6.2)
    rows = [("Төрөл", "Эх сурвалж", "Агуулга")] + NM.rows(food)
    cols = [B.h(w) for w in (18, 74, 142)]
    B.text(T, "Тооны эх сурвалж", (x + sum(cols) / 2, y + B.h(4)), 3.5)
    bottom = y - rh * len(rows)
    B.pl(T, _rect(x, bottom, x + sum(cols), y))
    for k in range(1, len(rows)):
        B.line(T, (x, y - k * rh), (x + sum(cols), y - k * rh))
    for c in (cols[0], cols[0] + cols[1]):
        B.line(T, (x + c, bottom), (x + c, y))
    for k, row in enumerate(rows):
        cx = x
        for w, cell in zip(cols, row):
            B.text(T, cell, (cx + B.h(1.5), y - (k + 0.5) * rh), 2.0, "l")
            cx += w
    return bottom


def x_of(B, t):
    """Планы өргөний t хувьд харгалзах загварын x (хуудас бүр өөр эхлэлтэй)."""
    x0 = min(rect[0] for rect, *_ in B.room_rects) - 1000 * B.plan["wall"]
    return x0 + 1000 * B.plan["w"] * t


def _legend(B, key, rooms, fin, plan):
    """Хуудас бүрийн баруун талд тайлбар хүснэгт."""
    bb = PR._bbox(B.ops)
    if (bb[2] - bb[0]) / B.sc + 6 + 122 <= PR.VIEW[2] - PR.VIEW[0] - 10:
        tx, ty = bb[2] + B.h(6), bb[3] - B.h(18)  # баруун талд багтвал тэнд
        beside = False
    else:
        beside = B.plan["w"] * 1000 >= B.h(230 if key == "furniture" else 180)      # урт план: зургийн нэрийн баруун талд
        tx, ty = (x_of(B, 0.5) + B.h(64), -B.h(54)) if beside else (bb[0] + B.h(30), -B.h(68))  # эсвэл нэрийн доор
    if key == "partition":
        PR._table(B, tx, ty, "Хаалт хананы төрөл", [("Тэмдэг", 16), ("Бүтэц", 104)],
                  [(t, d[:60]) for t, d in PARTITIONS[:2 if venue(plan) else 3]])
        _side_note(B, tx, ty, ["А, Б, В, Г: ханын дэлгээсний чиг", "(дээд, баруун, доод, зүүн хана).", "Тэмдэггүй жижиг өрөөнд ч ижил чиглэл."], beside)
    elif key == "furniture":
        food = venue(plan)
        count = _seats_text(plan, [(B, None)], True) if food else f"Ажлын байр: {getattr(B, 'seats', 0)}"
        rows = [(n, nm, f"{a:.1f}") for n, nm, a in rooms] + [("", "Нийт", f"{sum(a for *_, a in rooms):.1f}")]
        cols = [("№", 10), ("Өрөөний нэр", 46), ("м²", 16)]
        if beside and len(rows) <= 12:       # урт план: нэрийн хоёр талд
            cols = [("№", 8), ("Өрөөний нэр", 43), ("м²", 12)]
            tx = x_of(B, 0.5) + B.h(54)
            PR._table(B, x_of(B, 0) - B.h(8), ty, "Өрөөний экспликаци", cols, rows[:4])
            rest = rows[4:]
            k = 4
            for i in range(0, len(rest), k):
                PR._table(B, tx + B.h(63) * (i // k), ty, "Үргэлжлэл" if not i else "", cols, rest[i:i + k])
            B.text("A-ANNO-TABL", count if food else f"{count}, хурлын суудал: {getattr(B, 'mseats', 0)}",
                   (x_of(B, 0.5), -B.h(62)), 2.5)
            return
        tx, ty = bb[2] + B.h(6), bb[3] - B.h(18)  # баруун талд (өндөр хүснэгт)
        y = PR._table(B, tx, ty, "Өрөөний экспликаци", [("№", 10), ("Өрөөний нэр", 46), ("м²", 16)],
                      rows)
        B.text("A-ANNO-TABL", count, (tx, y - B.h(6)), 2.5, align="l")
        if getattr(B, "mseats", 0):
            B.text("A-ANNO-TABL", f"Хурлын суудал: {B.mseats}", (tx, y - B.h(11)), 2.5, align="l")
    elif key == "ceiling" and plan.get("light"):
        lv = next(i for i, v in enumerate(plan["levels"]) if v is B.plan_lv)
        own = [r for r in LT.design(plan) if r["level"] == lv]
        rows = LT.legend(own) + LT.ceiling_rows(plan, own)
        if any(LT.panel_room(plan, r["zone"]) for r in own):
            rows.append(("АХ", "Акустик хавтан 600x600 (тортой хэсэг)"))
        cols = [("Тэмдэг", 16), ("Тайлбар, гэрлийн бүлэг", 100)]
        lines = any(s[0] == "ШГ" for r in own for s in r["strips"])
        notes = [f"Таазны цэвэр өндөр +{EL.ceiling_z(plan) / 1000:.3f}", "ОГ-ийн үзүүр онцлох хана руугаа.", f"ШГ-ийн доод ирмэг шалнаас {LT.hang_z(plan)} мм." if lines else "Унжсан гэрлийн өндөр: гэрлийн төрлийн хуудсанд." if plan.get("lamps") else "Унжсан гэрэл ширээнээс ~800 дээш.",
                 "Гэрлийн тоог инженер батална."]
        # айлын зурагт тавилгын түүвэр хуудас байхгүй тул чимэглэлийн жагсаалтыг энд
        deco = [tuple(a.split(" ", 1)) + (b, str(n)) for a, b, n in FN.art_rows(EL.collect(plan, LT.furniture_fn(plan)), plan=plan)] if plan.get("purpose") in FN.HOME and lv == 0 else []
        dcols = [("Тэмдэг", 16), ("Нэр", 60), ("Хэмжээ, мм", 26), ("Тоо", 12)]
        if tx > bb[2]:                     # зургийн баруун талд
            # Мөр олон бол (олон төрлийн гэрэл, чимэглэл) мөрийг нягтална: багана хуудаснаас гарахгүй, план 1:100 хэвээр
            room = PR.VIEW[3] - PR.VIEW[1] - 6 - (bb[3] - ty) / B.sc - (38 if deco else 24)
            mm = min(7, max(4.7, room / (len(rows) + 1 + (len(deco) + 1 if deco else 0))))
            y = PR._table(B, tx, ty, "Тааз, гэрэлтүүлэг", cols, rows, row_mm=mm)
            for i, t in enumerate(notes):
                B.text("A-ANNO-TABL", t, (tx, y - B.h(5 + 5 * i)), 2.2, align="l")
            if deco:
                PR._table(B, tx, y - B.h(38), "Ханын чимэглэл, бүх давхар", dcols, deco, row_mm=mm)
            return
        tx, ty = bb[0] + B.h(4), -B.h(62)   # зургийн доор: хоёр баганаар (масштабыг жижигрүүлэхгүйн тулд)
        half = (len(rows) + 1) // 2
        PR._table(B, tx, ty, "Тааз, гэрэлтүүлэг", cols, rows[:half], row_mm=min(4.7, 28.2 / (half + 1)))
        PR._table(B, tx + B.h(119), ty, "Үргэлжлэл", cols, rows[half:], row_mm=min(4.7, 28.2 / (half + 1)))
        if deco:
            PR._table(B, tx + B.h(240), ty, "Ханын чимэглэл, бүх давхар", dcols, deco, row_mm=4.7)
            return
        for i, t in enumerate(notes):
            B.text("A-ANNO-TABL", t, (tx + B.h(240), ty - B.h(3 + 5 * i)), 2.2, align="l")
    elif key == "ceiling" and venue(plan):
        PR._table(B, tx, ty, "Тааз, гэрэлтүүлэг", [("Тэмдэг", 16), ("Тайлбар", 104)],
                  [("УГ", "Унжсан гэрэл, ширээ, тавцангийн дээр (загалмайтай), h=1600"), ("ЦГ", "Цэгэн гэрэл (жижиг дугуй), дулаан өнгө 2700-3000K"),
                   ("ГЛ", ("Туслах өрөө" if SH.is_shop(plan) else "Гал тогоо") + ": битүү LED 600x600, арчигддаг хавтантай"), ("ЗТ", "Заал: " + fin[3][:50])])
        _side_note(B, tx, ty, [f"Таазны цэвэр өндөр +{EL.ceiling_z(plan) / 1000:.3f}", "Гэрэл, агааржуулалтыг инженер тооцно."], beside)
    elif key == "ceiling":
        PR._table(B, tx, ty, "Тааз, гэрэлтүүлэг", [("Тэмдэг", 16), ("Тайлбар", 104)],
                  [("АХ", fin[3][:60]), ("ГЛ", f"LED 600x600, ~{PANEL_LM} лм; ажлын байр 500 лк (EN 12464-1)"),
                   ("ГТ", "Гипсэн тааз (нойтон, техникийн өрөө)"), ("ЦГ", "Цэгэн гэрэл (дугуй)")])
        _side_note(B, tx, ty, [f"Таазны цэвэр өндөр +{EL.ceiling_z(plan) / 1000:.3f}", "Гэрлийн тоог инженер тооцоолж батална."], beside)
    elif key == "floor":
        real = {**FN.NV.labels(plan), **CT.labels(plan)}
        rows = [("Ш-1", real.get("Ш-1", fin[0])[:60] + " (налуу штрих)"), ("Ш-2", fin[1][:60] + " (тор штрих)")]
        lv = next(i for i, v in enumerate(plan["levels"]) if v is B.plan_lv)
        rows += CP.legend(plan, lv) + PQ.legend(plan, lv, B.sc)
        used = {t["mat"] for t in EL.collect(plan, LT.furniture_fn(plan)) if t.get("mat")} if plan.get("accent") or plan.get("wallart") else ()
        rows += [(m["code"], real.get(m["code"], m["name"])) for k, m in FN.MATS.items() if k in used]
        PR._table(B, tx, ty, "Шал, онцлох ханын өнгөлгөө" if used else "Шалны өнгөлгөө", [("Тэмдэг", 16), ("Материал", 104)], rows,
                  row_mm=7 if tx > bb[2] or len(rows) < 4 else 4.7)      # зургийн доор олон мөр: масштабыг жижигрүүлэхгүй
    elif key == "power" and venue(plan):
        PR._table(B, tx, ty, "Залгуур", [("Тэмдэг", 16), ("Тайлбар", 104)],
                  [("ШХ", "Тавцангийн доор: касс, " + ("дэлгэц" if SH.is_shop(plan) else "хөргөлттэй тавиур") + ", 230В + RJ45"), ("ЗЛ", "Залгуур h, мм: чөлөөт 300, тавцан 1150, доорх 500, дээд 2100"),
                   ("", "5 кВт-аас их төхөөрөмж тусдаа 3 фазын шугамтай"), ("", "Ачаалал, кабель, автоматыг цахилгааны инженер тооцно")])
    elif key == "power":
        PR._table(B, tx, ty, "Залгуур, сүлжээ", [("Тэмдэг", 16), ("Тайлбар", 104)],
                  [("ШХ", "Шалны хайрцаг: 2 залгуур 230В + RJ45 (ажлын байр)"), ("ЗЛ", f"Ханын залгуур 230В, h=300 мм (хурлын дэлгэцийн ард {EL.SCREEN_Z})"),
                   ("", "Ачаалал, кабель, автоматыг цахилгааны инженер тооцно")])


def describe(res):
    extra = f" (үүнээс {res['elevations']} нь ханын дэлгээс)" if res.get("elevations") else ""
    return f"{len(res['sheets'])} хуудас{extra}, масштаб 1:{res['sc']}, {res['count'] + ', ' if res.get('count') else ''}хэв маяг: " + \
        AR.STYLES[res.get("style", AR.DEFAULT_STYLE)][0]


# ---------- Хүний багтаамж ----------
MIN_DESK_M2 = GOOD_DESK_M2 = NM.DESK_M2   # БНбД 31-03-22, 5.5.2: ажлын өрөөнд нэг ажлын байранд 6 м²


def _metrics(floors):
    """Бодитоор зурсан тавилгаас хэмжсэн тоонууд (jarvis_norms.office_checks-д)."""
    total = lambda k: sum(getattr(B, k, 0) for B, _ in floors)
    wc = [(rect, [box for _, box, _, _ in B.items if PR._overlap(box, rect)], [n for n, box, _, _ in B.items if PR._overlap(box, rect)])
          for B, _ in floors for rect, r, _, _ in B.room_rects if _kind(r["name"]) == "wc"]
    fixtures = [n for *_, names in wc for n in names]
    stalls = sum(int(L // STALL_W) for B, _ in floors for n, _, L, _ in B.items if n == "_stall")
    return {"seats": total("seats"), "open_seats": total("open_seats"), "open_area": total("open_area"), "wcs": len(wc),
            "toilets": fixtures.count("_toilet") + stalls, "basins": fixtures.count("_basin"),
            "turn": any(NM.turning_ok(rect, boxes) for rect, boxes, _ in wc)}


def seat_checks(plan, floors):
    """Ажлын байр, талбай, ариун цэвэр, гарц: бодитоор зурсан тавилгаар, эх сурвалжтай. [(status, нэр, тайлбар)]."""
    out = []
    m = _metrics(floors)
    seats, openn = m["seats"], m["open_seats"]
    meet = sum(getattr(B, "mseats", 0) for B, _ in floors)
    want = int(plan.get("occupants") or 0)
    detail = f"{seats} ажлын байр зурсан (нээлттэй талбайд {openn}, захирал/ресепшнд {seats - openn})"
    if want:
        out.append(("pass" if seats >= want else "fail", f"{want} ажилтан бүгд суудалтай",
                    detail + ("" if seats >= want else f", {want - seats} хүн багтсангүй")))
    else:
        out.append(("pass" if seats else "warn", "Ажлын байр", detail + ", ажилтны тоо хэлээгүй тул талбайгаар тооцов"))
    if meet:
        out.append(("pass", "Хурлын өрөө", f"{meet} суудал"))
    return out + NM.office_checks(plan, m)


def measure(plan):
    """(шалгалтын мөрүүд, нийт байр, нээлттэй байр, нээлттэй талбай м²): хуудасгүй, зөвхөн тавилга тавьж үзнэ."""
    types, grid = PR.opening_types(plan), PR.shared_axes(plan)
    floors = [PR.floor_ops(plan, i, 100, types, grid=grid, furniture_fn=furniture, tables=False)
              for i in range(len(plan["levels"]))]
    g = lambda k: sum(getattr(B, k, 0) for B, _ in floors)
    return seat_checks(plan, floors), g("seats"), g("open_seats"), g("open_area")


def capacity_text(plan):
    """Урьдчилсан цонхонд: хүн багтаж байгаа эсэх, шахуу бол бодит санал."""
    if venue(plan):
        return venue(plan).capacity_text(plan)
    chk, seats, openn, area = measure(plan)
    lines = ["Оффисын шалгалт (хаалтанд нь эх сурвалж):"] + PR.checks_text(chk).splitlines()
    want = int(plan.get("occupants") or 0)
    if want and openn and (seats < want or area / openn < MIN_DESK_M2 - 0.05):
        fixed = seats - openn
        comfy = min(seats, fixed + int(area // MIN_DESK_M2))
        lines.append(f"→ Энэ төлөвлөлтөд нормд нийцэх тоо: ~{comfy} ажилтан."
                     + (f" {want} ажилтанд ~{size[0]:g}×{size[1]:g} м хэмжээ тохиромжтой."
                        if (size := better_size(plan["w"], plan["d"], want))
                        else f" {want} ажилтанд илүү том талбай эсвэл хэд хэдэн давхар хэрэгтэй."))
    lines.append(f"{plan['w']:g}×{plan['d']:g} м-ийг гадна хэмжээ, ажилтны тоонд захирал, ресепшн орсон гэж тооцсон.")
    lines.append(NM.sources_text())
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
    two = n > 5                     # эр, эм тусдаа (БНбД 31-03-22, 5.14.1)
    real = min(n, 2 + int(L * S * 0.5 / 3.2))      # багтахгүй олон хүн хэлсэн үед ариун цэвэр хэт томрохгүй
    wcw = max(wc, 3.3) if real > 25 else wc   # эмэгтэйчүүдийн өрөөнд 2 тасалгаа
    back = 2.5                      # ар эгнээ: ариун цэвэр, кофе цэг
    corr = 1.55
    if not two:
        kitchen = max(kitchen, 5.8 - wc - 0.2)   # ресепшн ≥ 3.8 м өргөн үлдэнэ
    wcm = max(wc, 3.3) if real > 50 else wc
    a = round((wcm + wcw if two else wc + 0.2) + kitchen, 2)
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
        w1 = wcm + 0.13  # гадна ханын зузаанаас болж цэвэр өргөн нь ижил байхаар
        rooms += [R("Ариун цэврийн өрөө (эр)", 0, S - back, w1, back),
                  R("Ариун цэврийн өрөө (эм)", w1, S - back, wcm + wcw - w1, back)]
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
    ops.append({"type": "door", "side": "front", "pos": round(x2 - (1.6 if n > 25 else 1.4), 2), "width": 1.2 if n > 25 else 1.0})
    ops += _windows("front", a, x2 - (2.1 if n > 25 else 1.9), bay, wmax) + _windows("back", a, x2, bay, wmax)
    ops += _windows("back", a - kitchen, a, wmax=1.2) + _windows("front", x2, L, 6, 2.2) + _windows("back", x2, L, 6, 2.2)
    ops += _windows("right", boss, S, bay=9, wmax=1.8)
    return jarvis_plan.normalize({"w": L, "d": S, "floors": 1, "storey": 3.3, "wall": 0.38, "roof": "flat",
                                  "purpose": "office", "occupants": n, "levels": [{"rooms": rooms, "openings": ops}]})


def _turn(plan):
    """x, y-г солино (богино тал нь урд талдаа байх барилгад)."""
    side = {"front": "left", "left": "front", "back": "right", "right": "back"}
    p = dict(plan, w=plan["d"], d=plan["w"])
    p["levels"] = [{**lv, "rooms": [dict(r, x=r["y"], y=r["x"], w=r["d"], d=r["w"]) for r in lv["rooms"]],
                    "openings": [dict(o, side=side[o["side"]]) for o in lv["openings"]]} for lv in plan["levels"]]
    return p


def _pick(L, S, n, coarse=False):
    """Хангалттай уужим хувилбараас эхэлж, n хүн багтах эхнийхийг авна. Багтахгүй бол хамгийн их багтаамжтайг."""
    auto = not n
    found = []
    for kitchen, wc, right in ((3.0, 2.0, 5.4), (2.8, 1.9, 4.8), (2.6, 1.9, 4.4), (2.4, 1.8, 4.0), (2.2, 1.8, 3.8)):
        p = _scheme(L, S, n or 16, kitchen, wc, right, coarse)
        if auto:
            count = 999
            while True:     # хүн нэмэгдэхэд ариун цэвэр томорч, ажлын талбай багасдаг тул тогтвортой болтол
                r = next(r for r in p["levels"][0]["rooms"] if _kind(r["name"]) == "open")
                fit = 2 + int((r["w"] - 0.12) * (r["d"] - 0.76) // GOOD_DESK_M2)
                if fit >= count:
                    break
                count = fit
                p = _scheme(L, S, count, kitchen, wc, right, coarse)
        _, seats, openn, area = measure(p)
        per = area / openn if openn else 0
        roomy = area >= 0.42 * L * S
        if (auto and (roomy or right < 4)) or (n and seats >= n and per >= MIN_DESK_M2 - 0.05):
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
        import jarvis_layout
        deep = jarvis_layout.office_choices(w, d, n, 1)      # гүн, том оффис
        return deep[0][0] if deep else None
    p, _, _ = _pick(max(w, d), min(w, d), n, coarse=d > w or w > 30 or (d > 10 and w > 20))
    return p if w >= d else _turn(p)


def better_size(w, d, n):
    """n хүн нормын дагуу (≥6 м²/ширээ) багтах, богино тал нь ижил хамгийн бага хэмжээ. Олдохгүй бол None."""
    L, S = max(w, d), min(w, d)
    if not DEPTH[0] <= S <= DEPTH[1]:
        return None
    L = max(math.ceil(L), SPAN[0])
    while L <= SPAN[1]:
        _, seats, per = _pick(L, S, n)
        if seats >= n and per >= MIN_DESK_M2 - 0.05:
            return (L, S) if w >= d else (S, L)
        L += 1
    return None


def home_sheets(res, plan, sc, project, author):
    """Айлын зурагт: таазны байгуулалт (давхар бүр), гэрэлтүүлгийн шийдэл."""
    types, grid = PR.opening_types(plan), PR.shared_axes(plan)
    made = []
    for li in range(len(plan["levels"])):
        ox = max(EL.right_edge(res), *[PR._bbox(m[1].ops)[2] for m in made] or [0]) + 15000 + 40 * sc
        name = (f"{li + 1}-р давхар: " if len(plan["levels"]) > 1 else "") + "Таазны байгуулалт"
        B, rooms = PR.floor_ops(plan, li, sc, types, ox=ox, title=name, grid=grid, furnish=True, furniture_fn=LT.reserve(plan), overlay=_ceiling, tables=False)
        _legend(B, "ceiling", rooms, FINISH["scandinavian"], plan)
        bb = PR._bbox(B.ops)
        made.append((name, B, ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), sc))
    made += LT.sheets(plan, max(PR._bbox(m[1].ops)[2] for m in made) + 15000 + 200 * sc)
    for title, D, center, s in made:
        info = {"project": project, "sheet_title": title, "scale": f"1:{s}", "sheet": "1/1", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        clean = re.sub(r"[^\w ]", "", title)          # f-string дотор "\\" бичвэл Python 3.11 ба түүнээс доош ажиллахгүй
        res["sheets"].append({"name": f"01 {clean}"[:30], "center": center, "sc": s, "paper": PR.title_block(info),
                              "bbox": PR._bbox(D.ops), "ops": D.ops})
        res["model"] = res["model"] + D.ops
        bad = PR.text_overlaps(D.ops)
        if bad:
            res["checks"].append(("warn", title, f"{len(bad)} бичиг ойрхон ({', '.join(bad[:2])})"))
    res["checks"] += LT.check(plan, LT.design(plan))


def preview(plan, path, style=None, px=3):
    """Батлах цонхонд: тавилгын план (иж бүрдлийн үндсэн хуудас), уншихад хангалттай томоор."""
    res = build_office(plan, project=name_of(plan), style=style, elevations=False)
    pages = [s for s in res["sheets"] if "Тавилгын" in s["name"]] or res["sheets"][:1]
    return PR.preview(dict(res, sheets=pages), path, px=px)
