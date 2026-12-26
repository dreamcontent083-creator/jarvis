"""JARVIS: захиалгаар хийлгэх тавилгын дэталь зураг, М 1:20 (нүүр, огтлол, дээрээс харсан байдал, материал).

Урт нь тавилгын планд зурсан хэмжээ, өндөр нь ханын дэлгээстэй ижил. Материал, холбоос нь санал: үйлдвэрлэгч
ажлын зургаа гаргаж, газар дээрх хэмжээтэй тулгаж батална.
"""
import re

import jarvis_acadpro as PR
import jarvis_elev as EL

SC = 20
F, TX, DS = "I-FURN", "A-ANNO-TEXT", "A-WALL-INT"
BOARD, TOP = 18, 38             # хавтангийн, тавцангийн зузаан, мм
DESK_H, COUNTER_H = 750, 1100   # ажлын тавцан, зочны тавцангийн өндөр
LOW_W, LOW_H = 920, 860         # тэргэнцэртэй хүнд хүрэх хэсэг: ADA 904.4.1 (урт ≥ 915, өндөр ≤ 915)

MATERIALS = [
    ("1", "ЛДСП хавтан 18 мм, ABS ирмэг 2 мм"),
    ("2", "Тавцан 38 мм, HPL өнгөлгөөтэй (чийгэнд тэсвэртэй)"),
    ("3", "Цоколь h=100, хөнгөн цагаан эсвэл чийгэнд тэсвэртэй хавтан"),
    ("4", "Ар хавтан ХДФ 4 мм (харагдах бол ЛДСП 18 мм)"),
    ("5", "Зөөлөн хаагддаг нугас, гүйлгэгч (soft-close)"),
    ("6", "Тохируулдаг хөл h=100, Ø30"),
    ("7", "Угаалтуур, холигч: худалдан авсан загварын хэмжээгээр нүхлэх"),
    ("8", "Кабелийн суваг, тавцанд Ø60 нүх"),
    ("9", "Метал хүрээ 40x40x2, нунтаг будаг"),
    ("10", "Ширээний тавцан: ЛДСП 25 мм, ABS ирмэг 2 мм"),
]


def _rc(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _cut(D, x0, y0, x1, y1):
    """Огтлогдсон хавтан: тод хүрээ, дүүргэлт."""
    D.B.pl(DS, [D.m(p) for p in _rc(x0, y0, x1, y1)], True, ("A-WALL-HATCH", "SOLID", 1))


def _call(D, n, at, to):
    """Материалын дугаар: дугуй, заагч шугам."""
    r = D.B.h(2.6)
    dx, dy = at[0] - to[0], at[1] - to[1]
    L = max(1.0, (dx * dx + dy * dy) ** 0.5)
    D.circle(TX, to, r)
    D.text(TX, n, to, 2.2)
    D.line(TX, (to[0] + dx / L * r, to[1] + dy / L * r), at)
    D.circle(TX, at, D.B.h(0.4))


def _dims(D, pts, base, off, vert=False):
    """Гинж хэмжээс. pts: координатууд, base: хэмжих ирмэг, off: шугамын байрлал."""
    for a, b in zip(pts, pts[1:]):
        if b - a < 1:
            continue
        mid, h = (a + b) / 2, D.B.h
        small = (b - a) < h(7)
        if vert:
            D.dim((base, a), (base, b), (off, mid), (off + h(2.6), mid) if small else None)
        else:
            D.dim((a, base), (b, base), (mid, off), (mid, off - h(2.4)) if small else None)


def _title(D, s, x, z):
    D.text(TX, s, (x, z), 2.5, "l")


def reception(D, L):
    """Ресепшний тавцан: зочны талаас, огтлол, дээрээс. (0, 0) = шалны зүүн цэг. Эзлэх (өргөн, доошоо) буцаана."""
    h = D.B.h
    low = LOW_W if L >= 1600 else 0
    # нүүр (зочны талаас)
    if low:
        D.pl(F, _rc(0, 100, low, LOW_H - TOP))
        D.pl(F, _rc(0, LOW_H - TOP, low, LOW_H))
    D.pl(F, _rc(low, 100, L, COUNTER_H - TOP))
    D.pl(F, _rc(low, COUNTER_H - TOP, L, COUNTER_H))
    D.pl(F, _rc(40, 0, L - 40, 100))
    n = max(1, round((L - low) / 500))
    for k in range(1, n):
        x = low + (L - low) * k / n
        D.line(F, (x, 100), (x, COUNTER_H - TOP))
    D.line(DS, (-h(3), 0), (L + h(3), 0))
    _dims(D, [0, low, L] if low else [0, L], 0, -h(8))
    if low:
        _dims(D, [0, L], 0, -h(15))
        _dims(D, [0, LOW_H], 0, -h(8), True)
    _dims(D, [0, 100, COUNTER_H - TOP, COUNTER_H], L, L + h(8), True)
    _title(D, "Нүүр (зочны талаас)", 0, COUNTER_H + h(5))
    # огтлол: зүүн талд зочин
    s = L + h(28)
    D.line(DS, (s - h(3), 0), (s + 600 + h(3), 0))
    _cut(D, s, 100, s + BOARD, COUNTER_H - TOP)                       # нүүрэн хавтан
    _cut(D, s - 40, COUNTER_H - TOP, s + 300, COUNTER_H)              # зочны тавцан
    _cut(D, s + BOARD, DESK_H - TOP, s + 600, DESK_H)                 # ажлын тавцан
    _cut(D, s + 282, DESK_H, s + 300, COUNTER_H - TOP)
    D.pl(F, _rc(s + 40, 0, s + 58, 100))
    D.pl(F, _rc(s + BOARD, 100, s + 560, DESK_H - TOP))               # хажуугийн хана
    D.pl(F, _rc(s + 380, DESK_H - TOP - 90, s + 540, DESK_H - TOP - 20))   # кабелийн суваг
    if low:
        for a in range(0, 340, 60):       # намхан хэсгийн тавцан (цаана харагдана)
            D.line(F, (s - 40 + a, LOW_H), (s - 40 + min(a + 36, 340), LOW_H))
    _dims(D, [s, s + 300, s + 600], 0, -h(8))
    _dims(D, [0, DESK_H, COUNTER_H], s + 600, s + 600 + h(8), True)
    _title(D, "Огтлол 1-1", s, COUNTER_H + h(5))
    _call(D, "1", (s + 9, 450), (s - h(9), 380))
    _call(D, "2", (s + 100, COUNTER_H - 15), (s + 300 + h(9), COUNTER_H + h(1)))
    _call(D, "3", (s + 49, 50), (s - h(9), 90))
    _call(D, "8", (s + 460, DESK_H - TOP - 55), (s + 330, 330))
    # дээрээс: доор нь зочин
    y = -h(27) - 600
    D.pl(F, _rc(0, y, L, y + 600))
    D.line(F, (low, y + 300), (L, y + 300))
    if low:
        D.line(F, (low, y), (low, y + 600))
        D.text(TX, f"h={LOW_H}", (low / 2, y + 300), 2.2)
    D.text(TX, f"h={COUNTER_H}", ((low + L) / 2, y + 150), 2.2)
    D.text(TX, f"h={DESK_H}", ((low + L) / 2, y + 450), 2.2)
    for x in ((low + L) / 2 + 200, low / 2 if low else L / 4):
        D.circle(F, (x, y + 560), 30)
    _dims(D, [y, y + 300, y + 600], L, L + h(8), True)
    _title(D, "Дээрээс (доод талд зочин)", 0, y - h(6))


def counter(D, L):
    """Цайны тавцан: дээд шүүгээтэй бүрэн хувилбар. Цонхтой хананд дээд шүүгээг дэлгээсээр орхино."""
    h, top, base = D.B.h, 850, 100
    n = max(1, int(round(L / 600)))
    sx = L * 0.3
    D.line(DS, (-h(3), 0), (L + h(3), 0))
    D.pl(F, _rc(0, base, L, top - TOP))
    D.pl(F, _rc(0, top - TOP, L, top))
    D.pl(F, _rc(20, 0, L - 20, base))
    D.pl(F, _rc(0, 1450, L, 2150))
    for k in range(n):
        a, b = L * k / n, L * (k + 1) / n
        if k:
            D.line(F, (a, base), (a, top - TOP))
            D.line(F, (a, 1450), (a, 2150))
        hinge = a if k % 2 == 0 else b                 # нээгдэх тал
        far = b if k % 2 == 0 else a
        for z0, z1 in ((base, top - TOP), (1450, 2150)):
            D.line("I-CLNG", (far, z0), (hinge, (z0 + z1) / 2))
            D.line("I-CLNG", (far, z1), (hinge, (z0 + z1) / 2))
    D.pl(F, [(sx - 30, top), (sx - 30, top + 250), (sx + 120, top + 250)], closed=False)
    _dims(D, [L * k / n for k in range(n + 1)], 0, -h(8))
    if n > 1:
        _dims(D, [0, L], 0, -h(15))
    _dims(D, [0, top, 1450, 2150], L, L + h(8), True)
    _title(D, "Нүүр", 0, 2150 + h(5))
    s = L + h(28)
    D.line(DS, (s - h(3), 0), (s + 600 + h(3), 0))
    D.line(DS, (s + 600, 0), (s + 600, 2150 + h(4)))                  # хана
    _cut(D, s - 20, top - TOP, s + 600, top)
    _cut(D, s + 20, base, s + 590, base + BOARD)
    _cut(D, s, base, s + BOARD, top - TOP - 4)                        # хаалга
    _cut(D, s + 588, base, s + 592, top - TOP)
    D.pl(F, _rc(s + 20, 450, s + 560, 450 + BOARD))
    D.pl(F, _rc(s + 60, 0, s + 78, base))
    for x in (s + 110, s + 540):
        D.pl(F, _rc(x - 15, 0, x + 15, base))
    D.pl(F, [(s + 120, top), (s + 140, top - 180), (s + 460, top - 180), (s + 480, top)], closed=False)   # угаалтуур
    for z in (1450, 2150 - BOARD):
        _cut(D, s + 250 + BOARD, z, s + 600, z + BOARD)
    _cut(D, s + 250, 1450, s + 250 + BOARD, 2150)
    D.pl(F, _rc(s + 280, 1790, s + 590, 1790 + BOARD))
    _dims(D, [s, s + 600], 0, -h(8))
    _dims(D, [s + 250, s + 600], 2150, 2150 + h(8))
    _dims(D, [0, top, 1450, 2150], s + 600, s + 600 + h(8), True)
    _title(D, "Огтлол 2-2", s - h(12), 2150 + h(14))
    _call(D, "1", (s + 9, 600), (s - h(9), 660))
    _call(D, "2", (s + 40, top - 15), (s - h(9), top + h(5)))
    _call(D, "3", (s + 69, 50), (s - h(9), 60))
    _call(D, "5", (s + 12, 300), (s - h(9), 330))
    _call(D, "7", (s + 300, top - 170), (s + 300, 620))
    _call(D, "6", (s + 540, 50), (s + 400, 260))
    y = -h(27) - 600
    D.pl(F, _rc(0, y, L, y + 600))
    D.pl(F, _rc(sx - 220, y + 90, sx + 220, y + 490))
    D.circle(F, (sx, y + 290), 40)
    D.circle(F, (sx, y + 540), 18)
    D.line(DS, (-h(3), y + 600), (L + h(3), y + 600))
    _dims(D, [y, y + 600], L, L + h(8), True)
    _dims(D, [0, sx, L], y, y - h(8))
    _title(D, "Дээрээс", 0, y - h(15))


def shelf(D, L):
    """Тавиур, шүүгээ: доод хэсэг хаалгатай, дээр нь нээлттэй тавиур."""
    h, H, W = D.B.h, 2000, 450
    n = max(1, round(L / 600))
    D.line(DS, (-h(3), 0), (L + h(3), 0))
    D.pl(F, _rc(0, 0, L, H))
    D.line(F, (0, 100), (L, 100))
    levels = [100, 800, 1200, 1600]
    for z in levels[1:]:
        D.pl(F, _rc(BOARD, z, L - BOARD, z + BOARD))
    for k in range(1, n):
        D.pl(F, _rc(L * k / n - 9, 100, L * k / n + 9, H - BOARD))
    D.line(F, (0, H - BOARD), (L, H - BOARD))
    for k in range(n):
        a, b = L * k / n, L * (k + 1) / n
        hinge, far = (a, b) if k % 2 == 0 else (b, a)
        D.line("I-CLNG", (far, 100), (hinge, 450))
        D.line("I-CLNG", (far, 800), (hinge, 450))
    _dims(D, [L * k / n for k in range(n + 1)], 0, -h(8))
    if n > 1:
        _dims(D, [0, L], 0, -h(15))
    _dims(D, [0] + levels + [H], L, L + h(8), True)
    _title(D, "Нүүр", 0, H + h(5))
    s = L + h(36)
    D.line(DS, (s - h(3), 0), (s + W + h(3), 0))
    D.line(DS, (s + W, 0), (s + W, H + h(4)))
    D.pl(F, _rc(s, 0, s + W, H))
    _cut(D, s, 100, s + BOARD, 800)
    _cut(D, s + W - 8, 100, s + W - 4, H)
    for z in (100, 450, 800, 1200, 1600, H - BOARD):
        _cut(D, s + (BOARD if z < 800 else 0), z, s + W - 8, z + BOARD)
    D.pl(F, _rc(s + 40, 0, s + 58, 100))
    _dims(D, [s, s + W], 0, -h(8))
    _title(D, "Огтлол 3-3", s, H + h(5))
    _call(D, "1", (s + 150, 1209), (s - h(9), 1290))
    _call(D, "5", (s + 12, 650), (s - h(9), 690))
    _call(D, "3", (s + 49, 50), (s - h(9), 60))
    _call(D, "4", (s + W - 6, 1000), (s + 200, 1000))
    D.text(TX, "Ханад 2-оос доошгүй цэгээр бэхэлнэ (хөмрөхөөс).", (0, -h(23)), 2.0, "l")


def desk(D, L, W):
    """Ажлын ширээ (нэг байр)."""
    h = D.B.h
    D.line(DS, (-h(3), 0), (L + h(3), 0))
    D.pl(F, _rc(0, DESK_H - 25, L, DESK_H))
    for x in (30, L - 70):
        D.pl(F, _rc(x, 0, x + 40, DESK_H - 25))
    D.pl(F, _rc(70, DESK_H - 65, L - 70, DESK_H - 25))
    D.pl(F, _rc(30, DESK_H, L - 30, DESK_H + 400))
    _dims(D, [0, L], 0, -h(8))
    _dims(D, [0, DESK_H, DESK_H + 400], L, L + h(8), True)
    D.text(TX, "Дуу намсгах хаалт h=400", (L / 2, DESK_H + 200), 2.0)
    _title(D, "Нүүр", 0, DESK_H + 400 + h(5))
    s = L + h(36)
    D.line(DS, (s - h(3), 0), (s + W + h(3), 0))
    _cut(D, s, DESK_H - 25, s + W, DESK_H)
    for x in (s + 40, s + W - 80):
        D.pl(F, _rc(x, 0, x + 40, DESK_H - 25))
    D.pl(F, _rc(s + 80, DESK_H - 65, s + W - 80, DESK_H - 25))
    D.pl(F, _rc(s + W - 20, DESK_H - 100, s + W, DESK_H + 400))
    D.pl(F, _rc(s + W - 240, DESK_H - 165, s + W - 100, DESK_H - 85))
    _dims(D, [s, s + W], 0, -h(8))
    _title(D, "Огтлол 4-4", s, DESK_H + 400 + h(5))
    _call(D, "10", (s + 120, DESK_H - 12), (s + 60, DESK_H + h(9)))
    _call(D, "9", (s + 60, 250), (s + 250, 250))
    _call(D, "8", (s + W - 170, DESK_H - 125), (s + 330, 430))


def sheets(floors, x0):
    """Дэталийн хуудсууд: [(нэр, Builder, төв, масштаб)]. Хэмжээг планд зурсан тавилгаас авна."""
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    size = {}
    for B in floors:
        for name, _, L, W in B.items:
            size.setdefault(name, (L, W))
    out = []

    def page():
        D = EL._Elev(SC)
        out.append((f"Тавилгын дэталь {len(out) + 1}", D, (x0 + vw * SC / 2 + len(out) * (vw * SC + 5000), vh * SC / 2), SC))
        return D, x0 + (len(out) - 1) * (vw * SC + 5000)

    def head(D, s, x, top):
        D.text(TX, s, (x, top), 3.5, "l")
    top = (vh - 5) * SC
    if "_front_desk" in size or "_counter" in size:
        D, x = page()
        if "_front_desk" in size:
            L = size["_front_desk"][0]
            head(D, f"ТД-1 Ресепшний тавцан, {L:.0f} мм", x + 12 * SC, top)
            reception(D.sub(x + 12 * SC, top - 14 * SC - COUNTER_H), L)
        if "_counter" in size:
            L = size["_counter"][0]
            head(D, f"ТД-2 Цайны тавцан, {L:.0f} мм", x + 197 * SC, top)
            counter(D.sub(x + 197 * SC, top - 24 * SC - 2150), L)
    D, x = page()
    head(D, "ТД-3 Тавиур, шүүгээ", x + 14 * SC, top)
    shelf(D.sub(x + 14 * SC, top - 14 * SC - 2000), size.get("_shelf", (1200, 450))[0])
    la, da = next(((int(m.group(1)), int(m.group(2))) for B in floors for n, s, _ in getattr(B, "sched", []) if n == "Ажлын ширээ" and (m := re.match(r"(\d+)x(\d+)", s))), (1400, 700))
    head(D, f"ТД-4 Ажлын ширээ {la}x{da}" + (" (дэлгүүрийн бараа: хийц нь үйлдвэрийнхээр)" if any((B.plan.get("products") or {}).get("desk") for B in floors) else ""),
         x + 165 * SC, top)
    desk(D.sub(x + 165 * SC, top - 14 * SC - DESK_H - 400), la, da)
    y = PR._table(D, x + 165 * SC, (vh - 108) * SC, "Материал, холбоос (санал)", [("№", 10), ("Нэр", 128)], MATERIALS)
    for i, s in enumerate(("Үйлдвэрлэхийн өмнө бүх хэмжээг газар дээр нь хэмжиж, үйлдвэрлэгчийн ажлын зургаар батална.",
                           f"Ресепшний {LOW_W} мм намхан хэсэг (h={LOW_H}): тэргэнцэртэй зочинд, ADA 904.4.1 (АНУ, гадаад жишиг).",
                           "ТД-2: цонхтой хананд дээд шүүгээг ханын дэлгээсээр нь орхино.")):
        D.text(TX, s, (x + 165 * SC, y - D.h(5 + 4.6 * i)), 2.0, "l")
    return out


detail_sheets = sheets                    # jarvis_cafe, jarvis_shop-той ижил нэр
