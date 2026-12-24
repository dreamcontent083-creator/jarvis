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
    ("ХХ-1", "Гипсэн хавтан 2x12.5 мм, металл профиль 75 мм, эрдэс хөвөн, нийт ~125 мм (дуу тусгаарлах)"),
    ("ХХ-2", "Ус тэсвэртэй гипсэн хавтан (нойтон өрөө), профиль 75 мм, нийт ~125 мм"),
    ("ХХ-3", "Шилэн хаалт (хурлын өрөө), хөнгөн цагаан хүрээ, 10 мм хатууруулсан шил"),
]


def _f(s):
    return jarvis_plan._f(s)


def _kind(name):
    n = _f(name)
    for key, words in (("meeting", ("хурл", "уулзал", "meeting")), ("manager", ("захирал", "менежер", "дарга", "кабинет")),
                       ("reception", ("ресепшн", "хүлээн авах", "үүдний", "лобби", "reception")),
                       ("kitchen", ("гал тогоо", "кофе", "цайны", "хоол")), ("wc", jarvis_arch_wet()),
                       ("server", ("сервер", "техник")), ("storage", ("агуулах", "архив", "хадгал")),
                       ("open", ("ажлын", "нээлттэй", "open", "оффис", "ажилтн")), ("corridor", ("коридор", "шат"))):
        if any(_f(k) in n for k in words):
            return key
    return "open"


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


def _workstations(B, rect, avoid):
    """Нээлттэй ажлын талбай: 1400x700 ширээг нүүр тулгаж (2 хүн) эгнээлж, гарц ≥1200 мм. Байрны тоо."""
    x0, y0, x1, y1 = rect
    dw, dd, aisle = 1400, 700, 1200
    pad = 600
    n = 0
    y = y0 + pad + 450
    while y + 2 * dd + 450 <= y1 - pad:
        x = x0 + pad
        while x + dw <= x1 - pad:
            box = (x - 50, y - 500, x + dw + 50, y + 2 * dd + 500)
            if not any(PR._overlap(box, a) for a in avoid):
                for k, yy in enumerate((y, y + dd)):
                    B.pl("I-FURN", _rect(x, yy, x + dw, yy + dd))
                    cy = yy - 350 if k == 0 else yy + dd + 350
                    _chair(B, (x + dw / 2, cy), math.pi / 2 if k == 0 else -math.pi / 2)
                    B.ws.append((x + dw / 2, yy + (dd - 80 if k == 0 else 80)))
                    n += 2
                B.boxes.append(box)
            x += dw + 100
        y += 2 * dd + 2 * 450 + aisle
    return n


def _meeting(B, rect):
    x0, y0, x1, y1 = rect
    w, d = x1 - x0, y1 - y0
    long_x = w >= d
    L = (w if long_x else d) - 2 * 900
    S = min(1200, (d if long_x else w) - 2 * 900)
    if L < 1200 or S < 800:
        return 0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tw, td = (L, S) if long_x else (S, L)
    B.pl("I-FURN", _rect(cx - tw / 2, cy - td / 2, cx + tw / 2, cy + td / 2))
    k = max(1, int(L // 700))
    seats = 0
    for i in range(k):
        t = -L / 2 + L * (i + 0.5) / k
        if long_x:
            _chair(B, (cx + t, cy - td / 2 - 350), math.pi / 2)
            _chair(B, (cx + t, cy + td / 2 + 350), -math.pi / 2)
        else:
            _chair(B, (cx - tw / 2 - 350, cy + t), 0)
            _chair(B, (cx + tw / 2 + 350, cy + t), math.pi)
        seats += 2
    B.boxes.append((cx - tw / 2 - 600, cy - td / 2 - 600, cx + tw / 2 + 600, cy + td / 2 + 600))
    B.ws.append((cx, cy))
    return seats


def _manager(B, rect):
    x0, y0, x1, y1 = rect
    cx = (x0 + x1) / 2
    B.pl("I-FURN", _rect(cx - 900, y1 - 1700, cx + 900, y1 - 900))   # ширээ 1800x800
    _chair(B, (cx, y1 - 550), -math.pi / 2)
    for dx in (-400, 400):
        _chair(B, (cx + dx, y1 - 2100), math.pi / 2)
    if y1 - y0 > 4000:  # уулзалтын жижиг ширээ
        B.circle("I-FURN", (cx, y0 + 1300), 500)
    B.pl("I-FURN", _rect(x0 + 50, y1 - 500, x0 + 1250, y1 - 50))  # шүүгээ
    B.ws.append((cx, y1 - 1700))
    B.boxes.append((cx - 1000, y1 - 2400, cx + 1000, y1))
    return 1


def _reception(B, rect):
    x0, y0, x1, y1 = rect
    cx = (x0 + x1) / 2
    w = min(2400, x1 - x0 - 1200)
    if w < 1200:
        return 0
    B.pl("I-FURN", [(cx - w / 2, y1 - 1500), (cx + w / 2, y1 - 1500), (cx + w / 2, y1 - 900), (cx - w / 2, y1 - 900)])
    B.line("I-FURN", (cx - w / 2, y1 - 1200), (cx + w / 2, y1 - 1200))
    _chair(B, (cx, y1 - 500), -math.pi / 2)
    B.ws.append((cx, y1 - 900))
    if y1 - y0 > 3500:  # хүлээлгийн буйдан
        B.pl("I-FURN", _rect(x0 + 300, y0 + 300, x0 + 300 + min(2000, x1 - x0 - 600), y0 + 1100))
    B.boxes.append((cx - w / 2 - 200, y1 - 1700, cx + w / 2 + 200, y1))
    return 1


def _kitchenette(B, rect):
    x0, y0, x1, y1 = rect
    L = min(3000, x1 - x0 - 200)
    B.pl("I-FURN", _rect(x0 + 100, y1 - 700, x0 + 100 + L, y1 - 100))
    B.circle("I-FURN", (x0 + 100 + L * 0.3, y1 - 400), 180)  # угаалтуур
    if y1 - y0 > 2800 and x1 - x0 > 2000:
        cx, cy = (x0 + x1) / 2, y0 + (y1 - y0 - 700) / 2
        B.circle("I-FURN", (cx, cy), 450)
        for a in range(4):
            ang = a * math.pi / 2
            _chair(B, (cx + 800 * math.cos(ang), cy + 800 * math.sin(ang)), ang + math.pi)
    return 0


def furniture(B, rect, room, door_zones):
    """floor_ops-ийн furniture_fn: оффисын өрөөний төрлөөр тавилга. True = тавьсан."""
    if not hasattr(B, "ws"):
        B.ws, B.seats = [], 0
    k = _kind(room["name"])
    avoid = list(door_zones)
    if k == "open":
        B.seats += _workstations(B, rect, avoid)
        return True
    if k == "meeting":
        _meeting(B, rect)
        return True
    if k == "manager":
        B.seats += _manager(B, rect)
        return True
    if k == "reception":
        B.seats += _reception(B, rect)
        return True
    if k == "kitchen":
        _kitchenette(B, rect)
        return True
    if k == "server":
        x0, y0, x1, y1 = rect
        for i in range(max(1, min(3, int((x1 - x0 - 400) // 700)))):
            B.pl("I-FURN", _rect(x0 + 200 + i * 700, y1 - 1300, x0 + 800 + i * 700, y1 - 200))
            B.line("I-FURN", (x0 + 200 + i * 700, y1 - 1300), (x0 + 800 + i * 700, y1 - 200))
        return True
    return False  # WC, агуулах: ердийн сан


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
    area = sum(a for _, rooms in all_floors for *_, a in rooms)
    per = area / seats if seats else 0
    chk.append(("pass" if not seats or per >= 6 else "warn", "Ажлын байр нэг хүнд ≥6 м² (нийт цэвэр талбайгаар)",
                f"{seats} ажлын байр, {per:.1f} м²/хүн" if seats else "ажлын байр алга"))
    return {"model": model, "sheets": sheets, "sc": s, "types": types, "checks": chk, "seats": seats, "style": style}


def _legend(B, key, rooms, fin, plan):
    """Хуудас бүрийн баруун талд тайлбар хүснэгт."""
    bb = PR._bbox(B.ops)
    tx, ty = bb[0] + B.h(40), -B.h(68)  # нэрийн доор (хуудасны өргөнд багтаахын тулд)
    if key == "partition":
        PR._table(B, tx, ty, "Хаалт хананы төрөл", [("Тэмдэг", 16), ("Бүтэц", 82)],
                  [(t, d[:46]) for t, d in PARTITIONS])
    elif key == "furniture":
        tx, ty = bb[2] + B.h(6), bb[3] - B.h(18)  # баруун талд (өндөр хүснэгт)
        y = PR._table(B, tx, ty, "Өрөөний экспликаци", [("№", 10), ("Өрөөний нэр", 46), ("м²", 16)],
                      [(n, nm, f"{a:.1f}") for n, nm, a in rooms] + [("", "Нийт", f"{sum(a for *_, a in rooms):.1f}")])
        B.text("A-ANNO-TABL", f"Ажлын байр: {getattr(B, 'seats', 0)}", (tx, y - B.h(6)), 2.5, align="l")
    elif key == "ceiling":
        PR._table(B, tx, ty, "Тааз, гэрэлтүүлэг", [("Тэмдэг", 16), ("Тайлбар", 82)],
                  [("АХ", fin[3][:46]), ("ГЛ", "LED хавтан гэрэл 600x600 (түвшинг инженер тооцно)"),
                   ("ГТ", "Гипсэн тааз (нойтон, техникийн өрөө)"), ("ЦГ", "Цэгэн гэрэл (дугуй)")])
    elif key == "floor":
        PR._table(B, tx, ty, "Шалны өнгөлгөө", [("Тэмдэг", 16), ("Материал", 82)],
                  [("Ш-1", fin[0][:46] + " (налуу штрих)"), ("Ш-2", fin[1][:46] + " (тор штрих)")])
    elif key == "power":
        PR._table(B, tx, ty, "Залгуур, сүлжээ", [("Тэмдэг", 16), ("Тайлбар", 82)],
                  [("ШХ", "Шалны хайрцаг: 2 залгуур 230В + RJ45 (ажлын байр)"), ("ЗЛ", "Ханын залгуур 230В, h=300 мм"),
                   ("", "Ачаалал, кабель, автоматыг цахилгааны инженер тооцно")])


def describe(res):
    return f"{len(res['sheets'])} хуудас, масштаб 1:{res['sc']}, {res.get('seats', 0)} ажлын байр, хэв маяг: " + \
        AR.STYLES[res.get("style", AR.DEFAULT_STYLE)][0]
