"""JARVIS: пентхаус, 2 түвшний кондоны барилгын хэсэг: лифт, гарцын шат, лифтний өмнөх танхим (орцны схем) ба зогсоолын план.

Барилга нь зурагдаагүй тул хоёул САНАЛ: айлын хаалга ар талын нийтийн коридор руу гардаг (plan["blind"]), лифт, шатны цөм тэр коридорын цаана.
Цөм хоёр хуудсанд нэг байрлалтай, нэг хэмжээтэй. Эх сурвалж:
  БНбД 31-01-22 (орон сууц), 4.8, 4.9, 7.2.2, хүснэгт 8.1: лифт ≥5 давхарт, бүхээг ≥2100 мм, хоёр лифтний өмнөх тавцан ≥1.8 м, коридор ≥1.6 м, шатны марш ≥1.2 м
  https://mcis.gov.mn/storage/uploads/process/202402/file_1709088417336448_162364495749810.pdf
  БНбД 21-05-10 "Авто зогсоол" шинэчилсэн төсөл: байр 2.7 x 5.2 м, тэргэнцэртэй хүний байр 3.6 x 6.0 м, цэвэр өндөр ≥2.0 м, налуу замын өргөн ≥3.5 м, налуу ≤18%
  https://mcis.gov.mn/storage/uploads/process/202605/cc65b0f6-31d6-4e32-8a23-bd4e5900dcc6.pdf
Явах замын 6.0 м өргөн нь нормоос биш, түгээмэл хэрэглэдэг хэмжээ (хуудсанд тэгж бичнэ).
"""
from datetime import date

import jarvis_acadpro as PR
import jarvis_elev as EL
import jarvis_facade as F
import jarvis_plan as P

FORMS = {"pent": 2, "duplex": 1}                 # төрөл: айлд ногдох зогсоол
LOBBY = 1800                                     # коридор, хоёр лифтний өмнөх тавцан
LIFT_W, LIFT_D, CAB_W, CAB_D = 2700, 1800, 2100, 1100       # шахт (цэвэр), бүхээг: 630 кг
STAIR_W, STAIR_D = 2700, 5700                    # 1.2 м өргөн 2 марш, 0.3 м завсар
WALL = 200                                       # цөмийн цутгамал хана
CORE_W, CORE_D = STAIR_W + 2 * LIFT_W + 4 * WALL, STAIR_D + 2 * WALL
BAY_W, BAY_D, LANE, WIDE_W, WIDE_D = 2700, 5300, 6000, 3600, 6000
COL = 400
SCALES = (50, 100, 150, 200)
NAMES = ("Лифт, орцны схем", "Зогсоолын план")
EXT, INT, THIN, TXT, HATCH = "A-WALL-EXT", "A-WALL-INT", "A-FURN", "A-ANNO-TEXT", "A-WALL-HATCH"

HEALTH = [("draw", "Пентхаус: лифт, зогсоолын план", "autocad deer penthouse zur", {"sheets": 12, "names": ("Лифт, орцны схем", "Зогсоолын план")}),
          ("draw", "2 түвшний кондо: лифт, зогсоолын план", "autocad deer 2 tuvshnii condo zur", {"sheets": 12, "names": ("Лифт, орцны схем", "Зогсоолын план")})]


def wanted(plan):
    return plan.get("form") in FORMS and any(o["type"] == "door" and o["side"] == "back" for o in plan["levels"][0]["openings"])


def _entry(plan):
    o = next(o for o in plan["levels"][0]["openings"] if o["type"] == "door" and o["side"] == "back")
    return o["pos"] * 1000, (o["pos"] + o["width"]) * 1000


def _core_x(plan):
    """Цөмийн зүүн ирмэг: лифтний хаалга айлын хаалганы ойролцоо, цөм айлын өргөнд багтвал дотор нь."""
    W, m = plan["w"] * 1000, sum(_entry(plan)) / 2
    x = m - (STAIR_W + 2 * WALL + LIFT_W + WALL / 2)
    return min(max(x, 0.0), W - CORE_W) if W >= CORE_W else (W - CORE_W) / 2


def _solid(B, q):
    B.pl(EXT, PR._rect(*q), hatch=(HATCH, "ANSI31", 0.45 * B.sc))


def core(B, x, y):
    """Лифт, шатны цөм: (x, y) = зүүн доод (коридор талын) гадна булан. Лифт бүрийн хаалганы төвийн x-үүдийг буцаана."""
    w, X, Y = WALL, x + CORE_W, y + CORE_D
    s0, l0 = x + w, x + 2 * w + STAIR_W
    back = y + 2 * w + LIFT_D                                # лифтний шахтын ар хана
    doors = [(s0 + STAIR_W / 2 - 500, s0 + STAIR_W / 2 + 500)] + [(l0 + k * (LIFT_W + w) + LIFT_W / 2 - 450, l0 + k * (LIFT_W + w) + LIFT_W / 2 + 450) for k in (0, 1)]
    a = x
    for p, q in doors + [(X, X)]:                              # коридор талын хана, хаалганы нүхтэй
        _solid(B, (a, y, p, y + w))
        a = q
    for q in ((x, y + w, x + w, Y - w), (x, Y - w, X, Y), (l0 - w, y + w, l0, Y - w), (X - w, y + w, X, Y - w), (l0 + LIFT_W, y + w, l0 + LIFT_W + w, back - w), (l0, back - w, X - w, back)):
        _solid(B, q)
    # Шат: коридороос өгсөх, буух хоёр марш
    B.line("A-DOOR", (doors[0][0], y + w), (doors[0][0], y + w + 1000))
    f0, n = y + w + 1500, 9
    for k in range(n + 1):
        v = f0 + k * 300
        B.line("A-FLOR-STRS", (s0, v), (s0 + 1200, v)), B.line("A-FLOR-STRS", (s0 + STAIR_W - 1200, v), (s0 + STAIR_W, v))
    B.pl("A-FLOR-STRS", PR._rect(s0 + 1200, f0, s0 + STAIR_W - 1200, f0 + n * 300))
    B.text(TXT, "Шат", (s0 + STAIR_W / 2, Y - w - 700), 2.5)
    for k in (0, 1):
        a = l0 + k * (LIFT_W + w)
        c = PR._rect(a + (LIFT_W - CAB_W) / 2, y + w + 150, a + (LIFT_W + CAB_W) / 2, y + w + 150 + CAB_D)
        B.pl(INT, c), B.line(THIN, c[0], c[2]), B.line(THIN, c[1], c[3])
        p, q = doors[1 + k]
        B.pl("A-DOOR", PR._rect(p, y + w - 60, q, y + w))
        B.text(TXT, f"Лифт {k + 1}", (a + LIFT_W / 2, y + w + 150 + CAB_D + 270), 2.5)
    B.text(TXT, "Инженерийн шахт,", ((l0 + X - w) / 2, (back + Y - w) / 2 + B.h(2.5)), 2.5)
    B.text(TXT, "хог, цахилгааны өрөө", ((l0 + X - w) / 2, (back + Y - w) / 2 - B.h(2.5)), 2.5)
    B.pl("A-DOOR", PR._rect(l0 - w, Y - w - 1100, l0, Y - w - 200))                       # шатны талбайгаас орно
    return [(a + b) / 2 for a, b in doors[1:]]


def entry_sheet(plan, sc, x0=0.0):
    """Айл (бүдэг), коридор, лифтний танхим, шат."""
    B, W, D, T = PR.Builder(sc), plan["w"] * 1000, plan["d"] * 1000, PR.wall_t(plan)[0]
    X = lambda v: x0 + v
    a, b = _entry(plan)
    lv, pent = plan["levels"][0], plan["form"] == "pent"
    for q in ((0, 0, W, T), (0, T, T, D - T), (W - T, T, W, D - T), (0, D - T, a, D), (b, D - T, W, D)):
        _solid(B, (X(q[0]), q[1], X(q[2]), q[3]))
    walls, gaps = P.interior_walls(lv, plan["w"], plan["d"])
    for o, c, p, q in walls:
        c, p, q = c * 1000, max(p * 1000, T), min(q * 1000, (W if o == "h" else D) - T)
        for u, v in P._subtract(p, q, [(ga * 1000, gb * 1000) for go, gc, ga, gb in gaps if go == o and abs(gc * 1000 - c) < 20]):
            B.pl(THIN, [(X(s), t) for s, t in (PR._rect(u, c - 60, v, c + 60) if o == "h" else PR._rect(c - 60, u, c + 60, v))])
    for r in lv["rooms"]:
        big = r["w"] * 1000 > B.h(len(r["name"]) * 1.7)
        cx, cy = X((r["x"] + r["w"] / 2) * 1000), (r["y"] + r["d"] / 2) * 1000
        words = [r["name"]] if big or " " not in r["name"] else [" ".join(r["name"].split()[:-1]), r["name"].split()[-1]]
        for k, s in enumerate(words if r["w"] * 1000 > B.h(max(map(len, words)) * 1.35) and r["d"] * 1000 > B.h(4 * len(words)) else ()):
            B.text(TXT, s, (cx, cy + B.h(2) * (len(words) - 1) - B.h(4) * k), 2.0)
    B.line("A-DOOR", (X(a), D), (X(a), D - (b - a)))
    # Коридор: хоёр тал нь пентхауст өөрийн хаалт, кондод цааш үргэлжилнэ
    cx = _core_x(plan)
    lo, hi = min(0.0, cx), max(W, cx + CORE_W)
    y = D + LOBBY
    lifts = core(B, X(cx), y)
    for p, q in ((lo, cx), (cx + CORE_W, hi)):
        if q - p > 50:
            _solid(B, (X(p), y, X(q), y + WALL))
    for s, v in ((-1, lo), (1, hi)):
        if pent:
            _solid(B, (X(min(v, v - s * WALL)), D, X(max(v, v - s * WALL)), y))
        else:
            z = X(v)                                       # тасалдлын тэмдэг
            B.pl(THIN, [(z, D - 300), (z, D + LOBBY / 2 - 200), (z - 150, D + LOBBY / 2 - 70), (z + 150, D + LOBBY / 2 + 70), (z, D + LOBBY / 2 + 200), (z, y + 300)], closed=False)
            B.text(TXT, "Хөрш айл", (z + s * B.h(13), D / 2), 2.5)
            B.text(TXT, "Коридор", (z + s * B.h(13), D + LOBBY / 2), 2.5)
    m = (a + b) / 2
    B.text(TXT, "Айлын хаалга", (X(m), D + 250 + B.h(0.5)), 2.0)
    B.text(TXT, "Лифтний танхим" if pent else "Нийтийн коридор, лифтний танхим", (X(min(max(cx + CORE_W * 0.62, lo + 3000), hi - 3000)), D + LOBBY - 400), 2.5)
    B.dim((X(hi), D), (X(hi), y), (X(hi) + B.h(8 if pent else 27), D + LOBBY / 2))
    B.dim((X(cx), y + CORE_D), (X(cx + CORE_W), y + CORE_D), (X(cx + CORE_W / 2), y + CORE_D + B.h(8)))
    B.dim((X(cx + CORE_W), y), (X(cx + CORE_W), y + CORE_D), (X(cx + CORE_W) + B.h(8), y + CORE_D / 2))
    B.dim((X(0), 0), (X(W), 0), (X(W / 2), -B.h(8)))
    F._title(B, f"{NAMES[0]} (санал)  М 1:{sc}", X(W / 2), -B.h(20), 5.0)
    tx, y = X(hi) + B.h(48), y + CORE_D
    way = min(abs(v - X(m)) for v in lifts) / 1000 + LOBBY / 1000
    y = PR._table(B, tx, y, "Лифт, гарц", [("Үзүүлэлт", 52), ("Энэ зурагт", 24), ("Норм", 24)],
                  [("Лифтний тоо", "2", "*"), ("Бүхээг, мм", f"{CAB_W}x{CAB_D}", "≥2100"), ("Лифтний өмнөх тавцан, м", f"{LOBBY / 1000:.1f}", "≥1.8"), ("Коридорын өргөн, м", f"{LOBBY / 1000:.1f}", "≥1.6"),
                   ("Шатны маршийн өргөн, м", "1.2", "≥1.2"), ("Айлын хаалгаас лифт хүртэл, м", f"{way:.1f}", "-")], 6)
    for k, s in enumerate(("Норм: БНбД 31-01-22, 4.8, 4.9, 7.2.2, хүснэгт 8.1.", "* Лифтний тоог давхрын тоогоор (хавсралт Б) барилгын", "архитектор тогтооно. 5 ба түүнээс дээш давхарт лифт заавал.",
                           "Барилгын зураг байхгүй тул энэ нь санал:", "бодит барилгын лифт, шатны байрлалтай тулгана.")):
        B.text("A-ANNO-TABL", s, (tx, y - B.h(6 + 4.5 * k)), 2.5, align="l")
    return B


def _car(B, x, y):
    c = PR._car(1800, 4500)
    for prim in c:
        if prim[0] == "pl":
            B.pl(THIN, [(x + p[0], y + p[1]) for p in prim[1]])
        elif prim[0] == "line":
            B.line(THIN, (x + prim[1][0], y + prim[1][1]), (x + prim[2][0], y + prim[2][1]))
        elif prim[0] == "circle":
            B.circle(THIN, (x + prim[1][0], y + prim[1][1]), prim[2])


def layout(plan):
    """Зогсоолын байрлал, цөмийн зүүн доод булан (0, 0): {"bays": [(x0, y0, x1, y1, төрөл)], "cols", "size": (x0, y0, x1, y1), "own"}.
    Дээд эгнээ цөмийн хоёр талд, явах зам, доод эгнээ. Айлын зогсоол нь лифтэд хамгийн ойр."""
    n = FORMS[plan["form"]]
    lane1 = -LOBBY                                           # замын дээд ирмэг: цөмийн өмнө явган зурвас
    lane0, bays = lane1 - LANE, []
    pitch = 3 * BAY_W + COL                                  # 3 машин тутамд багана
    for k in (-1, 1):                                        # цөмийн хоёр тал
        x = -COL if k < 0 else CORE_W + COL
        for i in range(3):
            a, b = (x - (i + 1) * BAY_W, x - i * BAY_W) if k < 0 else (x + i * BAY_W, x + (i + 1) * BAY_W)
            bays.append([a, lane1, b, lane1 + BAY_D, "guest"])
    lo, hi = -COL - 3 * BAY_W, CORE_W + COL + 3 * BAY_W
    x, cols = lo, []
    while x + BAY_W <= hi + 1:
        i = 0
        while i < 3 and x + BAY_W <= hi + 1:
            bays.append([x, lane0 - BAY_D, x + BAY_W, lane0, "guest"])
            x, i = x + BAY_W, i + 1
        if x + COL + BAY_W <= hi + 1:
            cols.append((x, lane0 - 700 - COL, x + COL, lane0 - 700))
        x += COL
    cols += [(q, lane1 + BAY_D - 700 - COL, q + COL, lane1 + BAY_D - 700) for q in (-COL, CORE_W)] + [(q, lane1 + 700, q + COL, lane1 + 700 + COL) for q in (-COL, CORE_W)]
    near = sorted(range(6), key=lambda i: (bays[i][0] < 0, abs((bays[i][0] + bays[i][2]) / 2 - (STAIR_W + 2 * WALL + LIFT_W))))      # лифтний тал (баруун) эхэлж
    for i in near[:n]:
        bays[i][4] = "own"
    # Тэргэнцэртэй хүний байр: зүүн дээд 3 байрны оронд 2 өргөн байр
    left = [q for q in bays[:6] if q[0] < 0]
    if all(q[4] == "guest" for q in left):
        bays = [q for q in bays if q not in left] + [[-COL - (i + 1) * WIDE_W, lane1, -COL - i * WIDE_W, lane1 + WIDE_D, "wide"] for i in (0, 1)]
    return {"bays": bays, "cols": cols, "lane": (lane0, lane1), "size": (lo, lane0 - BAY_D, hi, CORE_D)}


def parking_sheet(plan, sc, x0=0.0):
    """Зогсоолын давхрын хэсэгчилсэн план: цөм нь орцны схемтэй нэг байрлалд."""
    B, q = PR.Builder(sc), layout(plan)
    lo, y0, hi, y1 = q["size"]
    X = lambda v: x0 - lo + v
    lane0, lane1 = q["lane"]
    lifts = core(B, X(0), 0.0)
    t, k = 300, 0
    _solid(B, (X(lo - t), y0 - t, X(hi + t), y0))                                         # гадна хана
    for a, b in ((lo - t, 0), (CORE_W, hi + t)):
        _solid(B, (X(a), y1 - t, X(b), y1))
    for v in (lo - t, hi):
        _solid(B, (X(v), y0, X(v + t), lane0)), _solid(B, (X(v), lane1, X(v + t), y1 - t))
    for c in q["cols"]:
        _solid(B, (X(c[0]), c[1], X(c[2]), c[3]))
    for a, c, b, d, what in sorted(q["bays"], key=lambda v: (-v[1], v[0])):
        k += 1
        B.pl(INT if what == "own" else THIN, PR._rect(X(a), c, X(b), d), **({"hatch": (HATCH, "ANSI31", 1.6 * sc)} if what == "own" else {}))
        up = c >= lane1 - 1
        if what == "own":
            B.pl(INT, PR._rect(X(a) + 60, c + 60, X(b) - 60, d - 60))
        _car(B, X((a + b) / 2) - 900, c + ((d - c) - 4500) / 2)
        B.text(TXT, "Өөрийн" if what == "own" else "Тэргэнцэр" if what == "wide" else f"З-{k}", (X((a + b) / 2), d + B.h(2.4) if up else c + B.h(1.6)), 2.0) if up else \
            B.text(TXT, f"З-{k}", (X((a + b) / 2), lane0 + B.h(2.0)), 2.0)
    m = (lane0 + lane1) / 2
    for s, v in ((1, 0.25), (-1, 0.75)):                                                   # хөдөлгөөний сум
        a = X(lo + (hi - lo) * v)
        B.line("A-ANNO-SYMB", (a - 1500, m - s * 1200), (a + 1500, m - s * 1200))
        for e in (-250, 250):
            B.line("A-ANNO-SYMB", (a + s * 1500, m - s * 1200), (a + s * 1000, m - s * 1200 + e))
    B.text(TXT, "Явах зам", (X((lo + hi) / 2), m), 2.5)
    B.text(TXT, "Налуу зам руу", (X(hi) + B.h(16), m), 2.5)
    B.text(TXT, "Явган зурвас, лифтний танхим", (X(CORE_W / 2), -LOBBY / 2), 2.5)
    side = X(lo - t) - B.h(8)
    for a, b in ((y0, lane0), (lane0, lane1), (lane1, lane1 + BAY_D)):
        B.dim((X(lo - t), a), (X(lo - t), b), (side, (a + b) / 2))
    low = sorted(v for v in q["bays"] if v[1] < lane0 - 10)
    B.dim((X(low[0][0]), y0), (X(low[0][2]), y0), (X((low[0][0] + low[0][2]) / 2), y0 - t - B.h(7)))
    B.dim((X(lo), y0), (X(hi), y0), (X((lo + hi) / 2), y0 - t - B.h(14)))
    F._title(B, f"{NAMES[1]} (санал)  М 1:{sc}", X((lo + hi) / 2), y0 - t - B.h(26), 5.0)
    own = [v for v in q["bays"] if v[4] == "own"]
    far = max(min(abs(X((v[0] + v[2]) / 2) - u) for u in lifts) for v in own) / 1000 + (LOBBY + 500) / 1000
    wide = sum(v[4] == "wide" for v in q["bays"])
    tx = X(hi) + B.h(36)
    y = PR._table(B, tx, y1, "Зогсоол", [("Үзүүлэлт", 52), ("Энэ зурагт", 24), ("Норм", 24)],
                  [("Айлын зогсоол", f"{len(own)}", "**"), ("Зогсоолын байр, м", f"{BAY_W / 1000:g}x{BAY_D / 1000:g}", "2.7x5.2"), *([("Тэргэнцэртэй хүний байр, м", f"{WIDE_W / 1000:g}x{WIDE_D / 1000:.1f}", "≥3.6x6.0")] if wide else []),
                   ("Явах замын өргөн, м", f"{LANE / 1000:.1f}", "*"), ("Цэвэр өндөр, м", "2.4", "≥2.0"), ("Налуу зам: өргөн, налуу", "3.5 м, 15%", "≥3.5, ≤18%"), ("Зогсоолоос лифт хүртэл, м", f"{far:.0f}", "-")], 6)
    for k, s in enumerate(("Норм: БНбД 21-05-10 \"Авто зогсоол\", шинэчилсэн төсөл.", "* 6.0 м нь түгээмэл хэмжээ, нормын хавсралт А-аар шалгана.", f"** Айлд {len(own)} зогсоол гэж JARVIS үзсэн.",
                           "Штрихтэй нь айлын өөрийн зогсоол, бусад нь хөрш айл, зочны.", "Барилгын зураг байхгүй тул багана, налуу зам, агааржуулалт,", "гал унтраалтыг барилгын инженерүүд тогтооно.")):
        B.text("A-ANNO-TABL", s, (tx, y - B.h(6 + 4.5 * k)), 2.5, align="l")
    return B


def checks(plan):
    q = layout(plan)
    bays = q["bays"] + [[*c, "col"] for c in q["cols"]] + [[0, 0, CORE_W, CORE_D, "core"]]
    hit = [(a[4], b[4]) for i, a in enumerate(bays) for b in bays[i + 1:] if min(a[2], b[2]) - max(a[0], b[0]) > 1 and min(a[3], b[3]) - max(a[1], b[1]) > 1]
    lane = [b for b in bays if b[1] < q["lane"][1] - 1 and b[3] > q["lane"][0] + 1]
    n = sum(b[4] == "own" for b in bays)
    return [("pass" if not hit and not lane and n == FORMS[plan["form"]] else "fail", "Лифт, зогсоол (санал)", f"{len(hit)} давхцал, замд орсон {len(lane)}" if hit or lane else f"лифт 2, айлын зогсоол {n}")]


def append(res, plan, project="", author="JARVIS"):
    """Иж бүрдэлд лифт, орцны схем ба зогсоолын планыг нэмнэ (дугаарлалтыг дуудагч тал шинэчилнэ)."""
    if not wanted(plan):
        return res
    x, bad = EL.right_edge(res) + 15000, []
    for title, draw in zip(NAMES, (entry_sheet, parking_sheet)):
        for sc in SCALES:
            B = draw(plan, sc, x + 40 * sc)
            if F._fits(B, sc):
                break
        bb = PR._bbox(B.ops)
        info = {"project": project, "sheet_title": title, "scale": f"1:{sc}", "sheet": "1/1", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        res["sheets"].append({"name": f"{len(res['sheets']) + 1:02d} {title}", "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), "sc": sc, "paper": PR.title_block(info),
                              "bbox": bb, "ops": B.ops, "scale": f"1:{sc}", "section": True})
        res["model"] = res["model"] + B.ops
        bad += PR.text_overlaps(B.ops)
        x = bb[2] + 15000
    res["checks"] += checks(plan)
    if bad:
        res["checks"].append(("warn", "Лифт, зогсоолын хуудас", f"{len(bad)} бичиг ойрхон ({', '.join(bad[:3])})"))
    return res
