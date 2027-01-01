"""JARVIS: тавилгын хавтан эсгэх тооцоо. 18 мм хавтан, 1 мм ирмэг наалт, нугас, шургуулга, хавтанд байрлуулалт, нэг шүүгээний хэмжээст зураг.

Өрөө, планаас хамаарахгүй: шүүгээний гадна хэмжээг өгөхөд деталь бүрийн бэлэн болон эсгэх хэмжээг гаргана. Өрөөний тавилгыг jarvis_joinery холбоно.
  c = cab("Доод корпус", 900, 720, 600, [("doors", 2, None), ("drawer", 180)], shelves=[300], kick=0)
  rows = parts_table([c, c2]); hw = hardware([c, c2]); plan = nest([c, c2]); view(D, c) зурна
Хэмжээ мм. u: зүүнээс баруун, z: корпусын доод ирмэгээс (цоколь орсон) дээш. Деталийн эхний хэмжээ (урт) нь модны хээний дагуу.
"""
import math

T, EDGE, BACK = 18, 1, 4                   # хавтан, ирмэг наалт, арын нимгэн хавтангийн зузаан
GAP, BUMP = 3, 2                           # хоёр нүүрний хоорондын завсар; нүүр, корпус хоёрын хооронд (зөөлөвч)
SHEET, SHEET_BACK = (2800, 2070), (2800, 2090)      # b2b-f.mn: 18 мм ДСП; 4 мм арын хавтан
TRIM, KERF = 10, 4                         # хавтангийн захаас тайрах, хөрөөний зузаан
CUP = {"d": 35, "deep": 13, "in": 22.5, "end": 100, "plate": 37}      # нугасны нүх: голч, гүн, төв нь ирмэгээс, төв нь үзүүрээс, суурь корпусын урд ирмэгээс
RUN_SIDE, RAIL = 13, 100                   # гүйлгэгчийн нэг талын зай; дээд холбоосын өргөн
MAX_SHELF, MAX_DOOR = 900, 620             # 18 мм тавиурын тулгуур хоорондын зай; нэг хаалганы өргөн
KG = 12.6                                  # 18 мм хавтангийн 1 м², кг (700 кг/м³)
MN = {"body": "Их бие, 18 мм", "front": "Тавилгын нүүр, 18 мм", "kitchen": "Гал тогооны нүүр, 18 мм", "back": "Ар, 4 мм"}      # нүүр хоёр өөр өнгөтэй байж болно


def hinges(w, h, kg=None):
    """Нэг хаалганы нугасны тоо. Жингээр (Blum: 2 нугас 4-6 кг, 3 нугас 6-12 кг, 600-аас өргөн бол нэгийг нэмнэ), өндрөөр нь аль их."""
    kg = w * h / 1e6 * KG if kg is None else kg
    by_kg = next((n for n, top in ((2, 6), (3, 12), (4, 17), (5, 22)) if kg <= top), 6)
    by_h = next((n for n, top in ((2, 900), (3, 1600), (4, 2000), (5, 2400)) if h <= top), 6)
    return 2 if h < 400 else max(by_kg, by_h) + (w > 600)        # намхан хаалганд 3 нугас багтахгүй


def hinge_at(h, n, avoid=()):
    """Нугасны төвүүд хаалганы доод ирмэгээс. avoid: тавиурын түвшин (хаалганы координатад), суурь нь тавиуртай мөргөлдөхгүй."""
    end = min(CUP["end"], h / 4)
    out = [end + (h - 2 * end) * k / (n - 1) for k in range(n)]
    for i, z in enumerate(out):
        s = next((s for s in avoid if abs(s - z) < 45), None)
        if s is not None:
            z = s + 50 if i == 0 or (i < n - 1 and z >= s) else s - 50
        out[i] = round(z)
    return out


def _part(name, mat, L, W, n, edges=(0, 0), t=T):
    """edges: (урт талын тоо, өргөн талын тоо) ирмэг наасан. Эсгэх хэмжээ = бэлэн хэмжээ - ирмэгийн зузаан."""
    l, w = edges
    return {"name": name, "mat": mat, "t": t, "L": round(L, 1), "W": round(W, 1), "n": n, "edge": (l, w), "cut": (round(L - w * EDGE, 1), round(W - l * EDGE, 1))}


def cab(name, W, H, D, fronts=(("open", None),), shelves=(), rods=(), kick=0, top="panel", back=True, qty=1, where="", notes=(), filler=0, leaf="L", face="front"):
    """Нэг корпус. W, H, D нь гадна хэмжээ: H-д цоколь, D-д хаалга орсон.
    fronts: доороос дээш [(төрөл, ...)], өндөр нь None бол үлдсэн зайг авна:
      ("doors", тоо, өндөр) | ("glass", тоо, өндөр) | ("drawer", өндөр) | ("panel", өндөр) хөдлөхгүй нүүр | ("open", өндөр) | ("void", өндөр) техникийн нүх
    shelves: тохируулдаг тавиурын доод түвшин; rods: өлгүүрийн түвшин; top: "panel" | "rails" (тавцантай) | "cover" (хажууг даран тавина)
    filler: таазны хаалтын өндөр (H-аас гадуур); leaf: нэг хаалгатай бол нугасны тал "L" | "R"; face: нүүрний материал (MN)."""
    z0, parts, hw, warn = kick, [], [], list(notes)
    lid = T if top == "cover" else 0
    zones, fixed = [], sum(f[-1] or 0 for f in fronts)
    free = [f for f in fronts if f[-1] is None]
    z = z0
    for f in fronts:
        h = f[-1] if f[-1] is not None else (H - lid - z0 - fixed) / len(free)
        zones.append({"kind": f[0], "n": f[1] if len(f) > 2 else 1, "z0": z, "z1": z + h})
        z += h
    if abs(z - (H - lid)) > 0.5 or any(q["z1"] - q["z0"] < 60 for q in zones):
        raise ValueError(f"{name}: нүүрний өндрийн нийлбэр {z - z0:.0f}, корпус {H - lid - z0:.0f} мм")
    closed = any(q["kind"] not in ("open", "void") for q in zones)
    d = D - (T + BUMP if closed else 0) - (BACK if back else 0)                 # хажуу хавтангийн гүн
    inner, side_h = W - 2 * T, H - lid - z0
    if inner < 100 or d < 100:
        raise ValueError(f"{name}: хэмжээ хэт бага")
    parts.append(_part("Хажуу", "body", side_h, d, 2, (1, 2)))
    parts.append(_part("Доод", "body", inner, d, 1, (1, 0)))
    if top == "panel":
        parts.append(_part("Дээд", "body", inner, d, 1, (1, 0)))
    elif top == "rails":
        parts.append(_part("Дээд холбоос", "body", inner, RAIL, 2, (1, 0)))
    else:
        parts.append(_part("Дээд таг", "body", W, D, 1, (2, 2)))
    boards = [(z0, z0 + T), (H - lid - T, H - lid)] if top != "cover" else [(z0, z0 + T)]           # хэвтээ хавтангуудын түвшин
    fixed_z = []
    for a, b in zip(zones, zones[1:]):                                        # өөр төрлийн хэсгийн зааг дээр хөдлөхгүй хавтан
        if a["kind"] == b["kind"] and a["kind"] in ("drawer", "panel"):
            continue
        m = b["z0"]
        lo = m - T if b["kind"] == "void" else m if a["kind"] == "void" else m - T / 2
        fixed_z.append((lo, lo + T))
    if fixed_z:
        parts.append(_part("Хөдлөхгүй тавиур", "body", inner, d, len(fixed_z), (1, 0)))
    boards = sorted(boards + fixed_z)
    roof = H if top == "cover" else H - lid - T
    if shelves:
        parts.append(_part("Тавиур", "body", inner - 2, d - 20, len(shelves), (1, 0)))
        hw.append(("Тавиурын тулгуур Ø5", "", 4 * len(shelves), "ш"))
        solid = sorted(boards + [(s, s + T) for s in shelves])
        if any(b[0] - a[1] < 60 for a, b in zip(solid, solid[1:])):
            raise ValueError(f"{name}: тавиур хэт ойр")
    if inner > MAX_SHELF and (shelves or fixed_z or top == "panel"):
        warn.append(f"Тавиурын урт {inner:.0f} мм: 18 мм хавтан нугарч болзошгүй, голд нь тулгуур хийнэ.")
    for r in rods:
        hw.append(("Өлгүүрийн хоолой Ø25", f"{inner - 4:.0f} мм", 1, "ш"))
        hw.append(("Өлгүүрийн суурь", "", 2, "ш"))
    if back:
        parts.append(_part("Ар хавтан", "back", side_h - 4, W - 4, 1, t=BACK))
    if kick:
        parts.append(_part("Цоколь", face if closed else "body", W, kick - 2, 1, (1, 0)))
        hw.append(("Тохируулдаг хөл", f"h={kick}", 6 if W > 900 else 4, "ш"))
    if filler:
        parts.append(_part("Таазны хаалт", face if closed else "body", W, filler, 1, (1, 0)))
    leaves, boxes = [], []
    for i, q in enumerate(zones):
        a, b = q["z0"] + GAP / 2, q["z1"] - GAP / 2
        q["front"] = (a, b)
        if q["kind"] in ("doors", "glass"):
            n = q["n"]
            w, h = math.floor((W - n * GAP) / n), b - a
            cnt = hinges(w, h)
            solid = [(s + e) / 2 - a for s, e in boards + [(s, s + T) for s in shelves] if a < (s + e) / 2 < b]
            at = hinge_at(h, cnt, solid)
            for k in range(n):
                u = k * W / n + (W / n - w) / 2
                left = k == 0 if n > 1 else leaf == "L"
                leaves.append({"box": (u, a, u + w, b), "hinge": "L" if left else "R", "at": at, "glass": q["kind"] == "glass"})
            if q["kind"] == "doors":
                parts.append(_part("Хаалга", face, h, w, n, (2, 2)))
                hw.append(("Нугас 110°, шулуун, тайвшруулагчтай", "Ø35", cnt * n, "ш"))
            else:
                hw.append(("Шилэн хаалга, хөнгөн цагаан хүрээтэй", f"{w:.0f}x{h:.0f} мм", n, "ш"))
                hw.append(("Шилэн хаалганы нугас 110°", "", cnt * n, "ш"))
            hw.append(("Бариул", "", n, "ш"))
            if w > MAX_DOOR + 30:
                warn.append(f"Хаалганы өргөн {w:.0f} мм: 600 мм-ээс нарийн болгох нь дээр.")
        elif q["kind"] in ("drawer", "panel"):
            parts.append(_part("Шургуулганы нүүр" if q["kind"] == "drawer" else "Нүүрний хавтан", face, W - GAP, b - a, 1, (2, 2)))
            if q["kind"] == "drawer":
                lo = max([t for _, t in boards if t <= q["z1"] - 40 and t <= q["z0"] + T + 1] + [q["z0"]])      # дээд, доод саадын хоорондох зай
                hi = min([s for s, _ in boards if s >= q["z0"] + 40] + [q["z1"]])
                bh = math.floor((hi - lo - 35) / 10) * 10
                bh = min(bh, 250)
                run = math.floor((d - 10) / 50) * 50
                if bh < 60 or run < 250:
                    raise ValueError(f"{name}: шургуулга багтахгүй (өндөр {bh}, гүйлгэгч {run})")
                run, bw = min(run, 550), inner - 2 * RUN_SIDE
                parts.append(_part("Шургуулганы хажуу", "body", run, bh, 2, (1, 0)))
                parts.append(_part("Шургуулганы урд, ар", "body", bw - 2 * T, bh, 2, (1, 0)))
                parts.append(_part("Шургуулганы ёроол", "back", bw - 2, run - 2, 1, t=BACK))
                hw.append(("Шургуулганы гүйлгэгч, бүрэн сугардаг", f"{run} мм", 1, "хос"))
                hw.append(("Бариул", "", 1, "ш"))
                boxes.append((T + RUN_SIDE, lo + 15, T + RUN_SIDE + bw, lo + 15 + bh, run))
    for s in shelves:
        if not z0 + T < s < roof - T:
            raise ValueError(f"{name}: тавиур {s} корпусаас гарсан")
    hw.append(("Конфирмат 7x50", "", 4 * (len(fixed_z) + (1 if top == "cover" else 2)) + (4 if top == "rails" else 0), "ш"))
    return {"name": name, "W": W, "H": H, "D": D, "qty": qty, "where": where, "parts": _merge(parts), "hw": _sum(hw), "notes": warn, "kick": kick, "filler": filler,
            "d": d, "closed": closed, "back": back, "zones": zones, "leaves": leaves, "boards": boards, "shelves": list(shelves), "rods": list(rods), "drawers": boxes,
            "lid": lid, "rails": top == "rails", "shape": "cab"}


def piece(name, W, H, D, parts, front, side, hw=(), qty=1, where="", notes=(), cuts=None):
    """Корпус биш тавилга (ширээ, ор). parts: [_part-ийн аргумент], front, side: [(u0, z0, u1, z1)] хавтангууд; cuts: {"front": ([u], [z]), "side": ([v], [z])} нэмэлт хэмжээс."""
    return {"name": name, "W": W, "H": H, "D": D, "qty": qty, "where": where, "parts": _merge([_part(*p) for p in parts]), "hw": _sum(hw), "notes": list(notes),
            "front": front, "side": side, "cuts": cuts or {}, "shape": "piece", "filler": 0}


def _merge(parts):
    out = {}
    for p in parts:
        k = (p["name"], p["mat"], p["L"], p["W"], p["edge"])
        out[k] = dict(p, n=p["n"] + (out[k]["n"] if k in out else 0))
    return list(out.values())


def _sum(hw):
    out = {}
    for a, b, n, u in hw:
        out[(a, b, u)] = out.get((a, b, u), 0) + n
    return [(a, b, n, u) for (a, b, u), n in out.items()]


# ---------- Нийлбэр ----------
def size(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def dims(pair):
    return f"{size(pair[0])}x{size(pair[1])}"


def edge_text(p):
    l, w = p["edge"]
    return " ".join(x for x in (f"У{l}" if l else "", f"Ө{w}" if w else "") if x) or "-"


def parts_table(cabs):
    """Олон корпусын деталь нэг жагсаалтад: [(корпус, деталь, нийт тоо)]."""
    return [(c, p, p["n"] * c["qty"]) for c in cabs for p in c["parts"]]


def hardware(cabs):
    """[(нэр, хэмжээ, тоо, нэгж)]"""
    return sorted(_sum([(a, b, n * c["qty"], u) for c in cabs for a, b, n, u in c["hw"]]))


def edging(cabs):
    """{материал: ирмэг наалтын урт, м}: нөөцгүй цэвэр урт."""
    out = {}
    for c, p, n in parts_table(cabs):
        m = (p["edge"][0] * p["L"] + p["edge"][1] * p["W"]) * n / 1000
        if m:
            out[p["mat"]] = out.get(p["mat"], 0) + m
    return out


def nest(cabs, sheets=None):
    """Хавтанд байрлуулна: {материал: {"sheet": (L, W), "sheets": [[(x, y, l, w, корпус, деталь)]], "used": 0..1}}.
    Эргүүлэхгүй: урт нь хавтангийн уртын дагуу, хээ таарна. Эхлээд бүтэн уртаар зурваслаж, дараа нь хөндлөн, үлдсэнийг дахин уртааш зүснэ (хавтангийн хөрөөнд тохирно)."""
    sheets, out = sheets or {}, {}
    for mat in MN:
        L, W = sheets.get(mat) or (SHEET_BACK if mat == "back" else SHEET)
        room, todo = (L - 2 * TRIM, W - 2 * TRIM), []
        for c, p, n in parts_table(cabs):
            if p["mat"] == mat:
                if p["cut"][0] > room[0] or p["cut"][1] > room[1]:
                    raise ValueError(f"{c['name']}: {p['name']} {dims(p['cut'])} хавтанд багтахгүй")
                todo += [(p["cut"], c, p)] * n
        if not todo:
            continue
        todo.sort(key=lambda q: (-q[0][1], -q[0][0]))
        strips = []                                                    # [өргөн, ашигласан урт, [багана: [x, урт, ашигласан өргөн, [(y, l, w, c, p)]]]]
        for (l, w), c, p in todo:
            over = [(s[0] - q[2] - w, q[1] - l, k, q) for k, (s, q) in enumerate((s, q) for s in strips for q in s[2]) if q[1] >= l and s[0] - q[2] >= w]
            side = [s for s in strips if s[0] >= w and s[1] + l <= room[0]]
            if over:                                                   # зурвасын өргөний үлдэгдэлд, өмнөх деталийн дээр
                q = min(over)[3]
            else:
                if side:
                    s = min(side, key=lambda s: (s[0] - w, room[0] - s[1] - l))
                else:
                    s = [w, 0, []]
                    strips.append(s)
                q = [s[1], l, 0, []]
                s[2].append(q)
                s[1] += l + KERF
            q[3].append((q[2], l, w, c, p))
            q[2] += w + KERF
        pages = []                                                     # [ашигласан өргөн, [(x, y, l, w, c, p)]]
        for s in strips:
            pg = next((q for q in pages if q[0] + s[0] <= room[1]), None)
            if not pg:
                pg = [0, []]
                pages.append(pg)
            pg[1] += [(TRIM + q[0], TRIM + pg[0] + y, l, w, c, p) for q in s[2] for y, l, w, c, p in q[3]]
            pg[0] += s[0] + KERF
        area = sum(l * w for (l, w), _, _ in todo)
        out[mat] = {"sheet": (L, W), "sheets": [q[1] for q in pages], "used": area / (L * W * len(pages))}
    return out


def verify(cabs, plan=None):
    """Тооцооны шалгалт: [(pass|fail, нэр, тайлбар)]."""
    plan, bad = plan or nest(cabs), []
    want = {}
    for c, p, n in parts_table(cabs):
        want[p["mat"]] = want.get(p["mat"], 0) + n
        l, w = p["edge"]
        if abs(p["cut"][0] + w * EDGE - p["L"]) > 0.05 or abs(p["cut"][1] + l * EDGE - p["W"]) > 0.05:
            bad.append(f"{c['name']}: {p['name']}")
    out = [("fail" if bad else "pass", "Эсгэх хэмжээ + ирмэг наалт = бэлэн хэмжээ", ", ".join(bad[:3]) or f"{sum(want.values())} деталь")]
    bad = [mat for mat, n in want.items() if sum(map(len, plan[mat]["sheets"])) != n]
    for mat, q in plan.items():
        for s in q["sheets"]:
            for i, (x, y, l, w, *_) in enumerate(s):
                if x < TRIM or y < TRIM or x + l > q["sheet"][0] - TRIM + 0.1 or y + w > q["sheet"][1] - TRIM + 0.1:
                    bad.append("хавтангаас гарсан")
                if any(x < a + c + KERF - 0.1 and a < x + l + KERF - 0.1 and y < b + d + KERF - 0.1 and b < y + w + KERF - 0.1 for a, b, c, d, *_ in s[:i]):
                    bad.append("давхацсан")
    out.append(("fail" if bad else "pass", "Деталь бүр хавтандаа давхцалгүй багтсан", ", ".join(dict.fromkeys(bad)) or ", ".join(f"{MN[m]}: {len(q['sheets'])} хавтан" for m, q in plan.items())))
    bad = []
    for c in cabs:
        for f in c.get("leaves") or ():
            a = f["box"][1]
            levels = [(s + e) / 2 for s, e in c["boards"]] + [s + T / 2 for s in c["shelves"]]
            if any(abs(a + z - s) < 30 for z in f["at"] for s in levels) or any(q - p < 60 for p, q in zip(f["at"], f["at"][1:])):
                bad.append(c["name"])
    out.append(("fail" if bad else "pass", "Нугас тавиуртай мөргөлдөхгүй", ", ".join(dict.fromkeys(bad)) or f"{sum(n for a, _, n, _ in hardware(cabs) if 'угас' in a)} нугас"))
    return out


# ---------- Зураг ----------
F, CUT, DM, TX = "I-FURN", "A-WALL-INT", "A-ANNO-DIMS", "A-ANNO-TEXT"


def _rc(a, b, c, d):
    return [(a, b), (c, b), (c, d), (a, d)]


def _chain(D, pts, base, off, vert=False):
    """Гинж хэмжээс; богино хэсгийн бичгийг гадагш ээлжлэн гаргана."""
    h, k = D.B.h, 0
    pts = sorted({round(p, 1) for p in pts})
    for a, b in zip(pts, pts[1:]):
        if b - a < 1:
            continue
        mid, small = (a + b) / 2, b - a < h(7)
        k = k + 1 if small else 0
        t = off + math.copysign(h(2.6 + 3.2 * ((k - 1) % 2)), off - base) if small else None
        if vert:
            D.dim((base, a), (base, b), (off, mid), (t, mid) if small else None)
        else:
            D.dim((a, base), (b, base), (mid, off), (mid, t) if small else None)


def _dash(D, a, b):
    n = max(1, int(math.dist(a, b) / D.B.h(3)))
    at = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    for i in range(n):
        D.line(F, at(i / n), at((i + 0.55) / n))


def view(D, c):
    """Нүүр, хаалгагүй дотор тал, хажуугийн огтлолыг хэмжээтэй зурна. D: jarvis_elev._Sub маягийн зурагч. (нийт өргөн, өндөр)"""
    h, W, H = D.B.h, c["W"], c["H"] + c["filler"]
    step = W + h(36)
    label = lambda s, x: D.text(TX, s, (x, H + h(6)), 3, "l")
    floor = lambda a, b: D.line(CUT, (a - h(3), 0), (b + h(3), 0))
    if c["shape"] == "piece":
        for boxes, x, w, s, k in ((c["front"], 0, W, "Нүүр", "front"), (c["side"], step, c["D"], "Хажуу", "side")):
            for b in boxes:
                D.pl(F, _rc(x + b[0], b[1], x + b[2], b[3]))
            floor(x, x + w)
            us, zs = c["cuts"].get(k, ((), ()))
            if us:
                _chain(D, [x, *(x + u for u in us), x + w], 0, -h(8))
            _chain(D, [x, x + w], 0, -h(16 if us else 8))
            if zs:
                _chain(D, [0, *zs, H], x, x - h(8), True)
            _chain(D, [0, H], x, x - h(16 if zs else 8), True)
            label(s, x)
        return step + c["D"], H
    kick, body = c["kick"], c["H"] - c["lid"]
    # 1. нүүр: хаалга, шургуулга, нугасны байрлал
    if c["lid"]:
        D.pl(F, _rc(0, body, W, c["H"]))
    if kick:
        D.pl(F, _rc(0, 0, W, kick))
    if c["filler"]:
        D.pl(F, _rc(0, c["H"], W, H))
    for q in c["zones"]:
        a, b = q["front"]
        if q["kind"] in ("drawer", "panel"):
            D.pl(F, _rc(GAP / 2, a, W - GAP / 2, b))
            if q["kind"] == "drawer":
                D.line(F, (W / 2 - 64, b - 40), (W / 2 + 64, b - 40))
        elif q["kind"] in ("open", "void"):
            D.pl(F, _rc(0, q["z0"], W, q["z1"]))
            D.pl(F, _rc(T, q["z0"], W - T, q["z1"]))
            if q["kind"] == "void":
                D.text(TX, "Техникийн нүх", (W / 2, (a + b) / 2), 2.5)
    for z in c["shelves"]:
        if any(q["kind"] == "open" and q["z0"] < z < q["z1"] for q in c["zones"]):
            D.pl(F, _rc(T, z, W - T, z + T))
    marks = []
    for f in c["leaves"]:
        u0, a, u1, b = f["box"]
        D.pl(F, _rc(*f["box"]))
        if f["glass"]:
            D.pl(F, _rc(u0 + 40, a + 40, u1 - 40, b - 40))
        x, y = (u0, u1) if f["hinge"] == "L" else (u1, u0)                     # гурвалжны орой нугасны талд
        _dash(D, (y, a), (x, (a + b) / 2))
        _dash(D, (x, (a + b) / 2), (y, b))
        for z in f["at"]:
            D.circle(CUT, (x + math.copysign(CUP["in"], y - x), a + z), CUP["d"] / 2)
        marks += [(a, b, f["at"])] if (a, b, f["at"]) not in marks else []
    floor(0, W)
    edges = {round(f["box"][0] + f["box"][2]) / 2 + s * W / (4 if len(c["leaves"]) > 1 and f["box"][2] - f["box"][0] < W * 0.6 else 2) for f in c["leaves"] for s in (-1, 1)}
    if len(edges) > 2:
        _chain(D, [0, W, *edges], 0, -h(8))
    _chain(D, [0, W], 0, -h(16 if len(edges) > 2 else 8))
    _chain(D, [0, kick, H] + [z for q in c["zones"] for z in (q["z0"], q["z1"])] + ([c["H"]] if c["filler"] or c["lid"] else []), 0, -h(8), True)
    _chain(D, [0, H], 0, -h(16), True)
    for a, b, at in marks:                                                     # нугасны төв хаалганы ирмэгээс
        _chain(D, [a, *(a + z for z in at), b], W, W + h(7), True)
    label("Нүүр, нугасны байрлал" if marks else "Нүүр", 0)
    # 2. хаалгагүй дотор тал
    x = step
    for u in (0, W - T):
        D.pl(CUT, _rc(x + u, kick, x + u + T, body))
    for a, b in c["boards"]:
        D.pl(CUT, _rc(x + T, a, x + W - T, b))
    if c["lid"]:
        D.pl(CUT, _rc(x, body, x + W, c["H"]))
    for z in c["shelves"]:
        D.pl(F, _rc(x + T + 1, z, x + W - T - 1, z + T))
    for z in c["rods"]:
        D.pl(F, _rc(x + T, z - 12.5, x + W - T, z + 12.5))
    for u0, a, u1, b, _ in c["drawers"]:
        D.pl(F, _rc(x + u0, a, x + u1, b))
        D.pl(F, _rc(x + u0 + T, a, x + u1 - T, b))
    for u in (60, W - 90) if kick else ():
        D.pl(F, _rc(x + u, 0, x + u + 30, kick))
    floor(x, x + W)
    _chain(D, [x, x + T, x + W - T, x + W], 0, -h(8))
    zs = [0, kick, c["H"]] + [z for q in c["boards"] for z in q] + [z for s in c["shelves"] for z in (s, s + T)] + list(c["rods"])
    _chain(D, zs, x, x - h(8), True)
    label("Дотор тал, хаалгагүй", x)
    # 3. огтлол: ар нь баруун талд
    x, dd, face = 2 * step, c["D"], (T + BUMP) if c["closed"] else 0
    D.pl(F, _rc(x + face, kick, x + face + c["d"], body))
    if c["back"]:
        D.pl(CUT, _rc(x + dd - BACK, kick + 2, x + dd, body - 2))
    for i, (a, b) in enumerate(c["boards"]):
        if c["rails"] and i == len(c["boards"]) - 1:
            D.pl(CUT, _rc(x + face, a, x + face + RAIL, b))
            D.pl(CUT, _rc(x + face + c["d"] - RAIL, a, x + face + c["d"], b))
        else:
            D.pl(CUT, _rc(x + face, a, x + face + c["d"], b))
    if c["lid"]:
        D.pl(CUT, _rc(x, body, x + dd, c["H"]))
    for z in c["shelves"]:
        D.pl(CUT, _rc(x + face + 20, z, x + face + c["d"], z + T))
    for z in c["rods"]:
        D.circle(CUT, (x + face + c["d"] / 2, z), 12.5)
    for _, a, _, b, run in c["drawers"]:
        D.pl(F, _rc(x + face, a, x + face + run, b))
    for q in c["zones"]:
        if q["kind"] not in ("open", "void"):
            D.pl(CUT, _rc(x, q["front"][0], x + T, q["front"][1]))
    if kick:
        D.pl(CUT, _rc(x + face + 50, 0, x + face + 50 + T, kick - 2))
    if c["filler"]:
        D.pl(CUT, _rc(x + face, c["H"], x + face + T, H))
    floor(x, x + dd)
    _chain(D, [x, x + face, x + face + c["d"], x + dd], 0, -h(8))
    _chain(D, [x, x + dd], 0, -h(16))
    _chain(D, [0, H], x, x - h(8), True)
    label("Огтлол", x)
    return 2 * step + dd, H

