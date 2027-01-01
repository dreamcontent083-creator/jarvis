"""JARVIS: тэгш өнцөгт хайрцгаас өөр хэлбэртэй байшингийн геометр. Зураг, фасад, SketchUp, Blender бүгд эндээс нэг тоо авна.

Планд нэмэгдэх түлхүүрүүд (бүгд заавал биш):
  yards     [{"x","y","w","d"}] Г, П хэлбэрийн байшингийн хонхор хашаа: урд эсвэл ар ирмэгт тулсан тэгш өнцөгт, барилга биш
  party     [x, ...]  хос айл, таунхаусын айл хоорондын дундын хана (урдаас ар хүртэл)
  basement  {"h", "rooms", "windows"}  зоорийн давхар: levels-д орохгүй, levels[0] нь үргэлж 1-р давхар
  form      төрөл: "mansard", "cabin", "aframe", "twin", "town", "ell", "u", "duplex", "pent"
  roof      ердийн "gable", "hip", "flat"-аас гадна "mansard", "aframe"
Нүх (цонх, хаалга)-ний side, pos хэвээр: хашаан доторх ханыг тэр талаас нь харсан проекцоор олно (wall_at).
Уртын нэгж метр. Өндөр 0 = 1-р давхрын шал.
"""
import math

INNER = 0.12                 # хоёр өрөөний хоорондын хана
PARTY = 0.38                 # айл хоорондын хана: 380 мм тоосго (дуу, гал тусгаарлалтыг инженер батална)
KNEE = 1.0                   # мансардын хажуу ханын өндөр; БНбД 31-01-22, 3 (нэр томьёо 18): дээвэр, фасадын огтлолцол шалнаас ≤1.5 м
STEEP, UPPER, TOP_Z = 65.0, 28.0, 2.75       # мансардын доод, дээд налуу °, хугаралтын өндөр шалнаас
A_DEG, A_KNEE = 60.0, 0.6
OUT = {"mansard": 0.3, "aframe": 0.25}       # дээврийн цухуйлт
OVER, ROOF_T = 0.5, 0.18
SPECIAL = ("mansard", "aframe")
HEALTH = [
    ("draw", "Г хэлбэрийн байшин", "autocad deer g helberiin baishin zur", {"sheets": 15, "plan": "form yards"}),
    ("draw", "П хэлбэрийн байшин", "autocad deer p helberiin baishin zur", {"sheets": 15, "plan": "form yards"}),
]

MN = {"mansard": "Мансардтай байшин", "cabin": "Зуслангийн жижиг байшин", "aframe": "A-frame байшин", "twin": "Хос айлын байшин (твин хаус)", "town": "Таунхаус",
      "ell": "Г хэлбэрийн байшин", "u": "П хэлбэрийн байшин", "duplex": "Хоёр түвшний кондо", "pent": "Пентхаус", "villa": "Сонгодог вилла"}
E = 0.02


# ---------- Хашаа, дундын хана ----------
def clean(plan, p):
    """normalize-д: шинэ түлхүүрүүдийг шалгаж p-д хийнэ (p-д w, d, roof бэлэн байна)."""
    if plan.get("form") in MN:
        p["form"] = plan["form"]
    if plan.get("roof") in SPECIAL and p["purpose"] == "house":
        p["roof"] = plan["roof"]
    W, D, ys = p["w"], p["d"], []
    for q in plan.get("yards") or [] if isinstance(plan.get("yards"), (list, tuple)) else []:
        try:
            x, y, w, d = (round(float(q[k]), 2) for k in ("x", "y", "w", "d"))
        except (TypeError, ValueError, KeyError):
            continue
        if x > -E and y > -E and x + w < W + E and y + d < D + E and w >= 1 and d >= (0.5 if p.get("form") == "villa" else 1) and w < W - 2 and d < D - 2 and (y < E or y + d > D - E):
            ys.append({"x": x, "y": y, "w": w, "d": d})
    if ys:
        p["yards"] = ys[:3]
    ps = []
    for v in plan.get("party") or [] if isinstance(plan.get("party"), (list, tuple)) else []:
        try:
            v = round(float(v), 2)
        except (TypeError, ValueError):
            continue
        if 2 < v < W - 2:
            ps.append(v)
    if ps:
        p["party"] = sorted(set(ps))[:8]


def basement(plan):
    """Зоорийг нэг давхар бие даасан план болгож буцаана (хуудас, шалгалт, 3D-д). Байхгүй бол None."""
    b = plan.get("basement")
    if not b:
        return None
    own = ("basement", "decks", "facade", "windows", "form", "accent", "decor", "wallart", "papers", "paints", "carpets", "parquet", "veneer", "tones", "sconces", "isle", "zones", "deskled", "furn")
    q = {k: v for k, v in plan.items() if k not in own}         # давхар, өрөөний дугаараар бичигдсэн чимэглэл зоорьд хамаарахгүй
    return dict(q, main=plan, floors=1, storey=b["h"], roof="flat", floor_z=-b["h"], levels=[{"rooms": b["rooms"], "openings": b["windows"]}])


def mark(plan):
    """Давхар, өрөө бүрт хашаа, дундын ханын мэдээллийг тавина: _outer_sides, interior_walls, net_rect үүнийг уншина."""
    ys, party, W, D = plan.get("yards") or [], plan.get("party") or [], plan["w"], plan["d"]
    for li, lv in enumerate(plan["levels"]):
        lv.pop("void", None), lv.pop("party", None), lv.pop("lean", None)
        low = slope_sides(plan, li) if plan.get("roof") in ("mansard", "aframe") else ()
        if low:                                           # хаалга багтах өндөр эхлэх зай, гадна ирмэгээс
            lv["lean"] = ["v" if "front" in low else "h", round(0.38 + reach(plan, li, 2.15), 2)]
        for r in lv["rooms"]:
            r.pop("out", None), r.pop("edge", None)
        if plan.get("adj"):                               # нэг өрөө: өөр өрөөтэй залгаа талын хана нимгэн
            for r in lv["rooms"]:
                on = {"left": r["x"] < E, "front": r["y"] < E, "right": r["x"] + r["w"] > W - E, "back": r["y"] + r["d"] > D - E}
                r["edge"] = {s: INNER for s in plan["adj"] if on[s]}
        if not ys and not party:
            continue
        if ys:
            lv["void"] = [dict(q) for q in ys]
        if party:
            lv["party"] = list(party)
        for r in lv["rooms"]:
            edge, out = {}, []
            x0, y0, x1, y1 = r["x"], r["y"], r["x"] + r["w"], r["y"] + r["d"]
            for q in ys:
                a, b, c, d = q["x"], q["y"], q["x"] + q["w"], q["y"] + q["d"]
                for side, on, lo, hi in (("front", abs(y0 - d) < E, max(x0, a), min(x1, c)), ("back", abs(y1 - b) < E, max(x0, a), min(x1, c)),
                                         ("left", abs(x0 - c) < E, max(y0, b), min(y1, d)), ("right", abs(x1 - a) < E, max(y0, b), min(y1, d))):
                    if on and hi - lo > 0.1:
                        edge[side] = None
                        at = {"front": y0, "back": D - y1, "left": x0, "right": W - x1}[side]
                        if abs(wall_at(plan, side, (lo + hi) / 2) - at) < E:
                            out.append([side, round(lo, 2), round(hi, 2)])
            for v in party:
                if abs(x0 - v) < E:
                    edge["left"] = PARTY / 2
                if abs(x1 - v) < E:
                    edge["right"] = PARTY / 2
            if edge:
                r["edge"] = edge            # None = гадна хана (бүтэн зузаан)
            if out:
                r["out"] = out
    return plan


def wall_at(plan, side, pos):
    """Тухайн талын хана pos цэгт хүрээний ирмэгээс хэдэн метр дотогш вэ (хашаагүй газар 0)."""
    for q in plan.get("yards") or []:
        if side in ("front", "back"):
            if q["x"] - 1e-6 <= pos <= q["x"] + q["w"] + 1e-6 and (q["y"] < E if side == "front" else q["y"] + q["d"] > plan["d"] - E):
                return q["d"]
        elif q["y"] - 1e-6 <= pos <= q["y"] + q["d"] + 1e-6 and (q["x"] < E if side == "left" else q["x"] + q["w"] > plan["w"] - E):
            return q["w"]
    return 0.0


def trim(plan, o, c, a, b, t):
    """Дотор ханын хэрчмийг хонхор хашааны гадна ханын зузаанаар тайрна. o: "v" (x = c) эсвэл "h" (y = c)."""
    for q in plan.get("yards") or []:
        (p0, p1), (q0, q1) = ((q["x"], q["x"] + q["w"]), (q["y"], q["y"] + q["d"])) if o == "v" else ((q["y"], q["y"] + q["d"]), (q["x"], q["x"] + q["w"]))
        if p0 - E < c < p1 + E:
            a = a + t if abs(a - q1) < E else a
            b = b - t if abs(b - q0) < E else b
    return a, b


def segments(plan, side):
    """Тухайн талаас харагдах хананы хэсгүүд: [(a, b, дотогш)]."""
    L = plan["w"] if side in ("front", "back") else plan["d"]
    cuts = {0.0, L}
    for q in plan.get("yards") or []:
        cuts |= {q["x"], q["x"] + q["w"]} if side in ("front", "back") else {q["y"], q["y"] + q["d"]}
    cs, out = sorted(cuts), []
    for a, b in zip(cs, cs[1:]):
        if b - a > E:
            k = wall_at(plan, side, (a + b) / 2)
            if out and abs(out[-1][2] - k) < E:
                out[-1] = (out[-1][0], b, k)
            else:
                out.append((a, b, k))
    return out


def outline(plan):
    """Барилгын суурийн хүрээ, цагийн зүүний эсрэг: [(x, y)]."""
    pts = []
    for a, b, k in segments(plan, "front"):
        pts += [(a, k), (b, k)]
    for a, b, k in reversed(segments(plan, "back")):
        pts += [(b, plan["d"] - k), (a, plan["d"] - k)]
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > 1e-6:
            out.append(p)
    return out


def inset(pts, t):
    """Тэгш өнцөгт булантай хүрээг t-ээр дотогшлуулна."""
    out, n = [], len(pts)
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        d1, d2 = (math.copysign(1, v) if abs(v) > 1e-9 else 0 for v in (b[0] - a[0], b[1] - a[1])), (math.copysign(1, v) if abs(v) > 1e-9 else 0 for v in (c[0] - b[0], c[1] - b[1]))
        (ux, uy), (vx, vy) = tuple(d1), tuple(d2)
        out.append((b[0] + t * (-uy - vy) / (1 if (ux, uy) != (vx, vy) else 2), b[1] + t * (ux + vx) / (1 if (ux, uy) != (vx, vy) else 2)))
    return out


def blocks(plan):
    """Суурийг давхцалгүй тэгш өнцөгтөд хуваана: [(x, y, w, d)] (шал, тааз, суурийн хайрцаг)."""
    fr, out = segments(plan, "front"), []
    cuts = sorted({v for s in ("front", "back") for a, b, _ in segments(plan, s) for v in (a, b)})
    for a, b in zip(cuts, cuts[1:]):
        m = (a + b) / 2
        y0, y1 = wall_at(plan, "front", m), plan["d"] - wall_at(plan, "back", m)
        if out and abs(out[-1][1] - y0) < E and abs(out[-1][1] + out[-1][3] - y1) < E:
            x, y, w, d = out[-1]
            out[-1] = (x, y, w + b - a, d)
        else:
            out.append((a, y0, b - a, y1 - y0))
    return out if fr else [(0, 0, plan["w"], plan["d"])]


def area(plan):
    """Нэг давхрын барилгын талбай, м²."""
    return plan["w"] * plan["d"] - sum(q["w"] * q["d"] for q in plan.get("yards") or [])


def perimeter(plan):
    ps = outline(plan)
    return sum(math.dist(a, b) for a, b in zip(ps, ps[1:] + ps[:1]))


# ---------- Дээвэр ----------
def custom(plan):
    """Хуучин (тэгш өнцөгт gable, hip, flat) замаар зурагдахгүй дээвэр эсэх."""
    return plan["roof"] in SPECIAL or bool(plan.get("yards")) and plan["roof"] != "flat"


def ridge_axis(plan):
    """Нурууны чиглэл "x" | "y". A-frame-ийн нүүр (фронтон) урагшаа харна."""
    if plan["roof"] == "aframe":
        return "y"
    return "x" if plan["w"] >= plan["d"] else "y"


def base_z(plan):
    """Налуу эхлэх хананы дээд ирмэг."""
    n = len(plan["levels"])
    return A_KNEE if plan["roof"] == "aframe" else (n - 1) * plan["storey"] + KNEE if plan["roof"] == "mansard" else n * plan["storey"]


def _profile(plan, half):
    """Карнизын хананаас дотогш зай → өндөр: [(u, z)] хананаас нуруу хүртэл."""
    z = base_z(plan)
    if plan["roof"] == "aframe":
        return [(0.0, z), (half, z + half * math.tan(math.radians(A_DEG)))]
    if plan["roof"] == "mansard":
        r = (TOP_Z - KNEE) / math.tan(math.radians(STEEP))
        return [(0.0, z), (r, z + TOP_Z - KNEE), (half, z + TOP_Z - KNEE + (half - r) * math.tan(math.radians(UPPER)))]
    return [(0.0, z), (half, z + min(half * 0.7, 4.0))]


def wings(plan):
    """Дээврийн хэсгүүд: [(x, y, w, d, нурууны чиглэл, {цухуйлтгүй талууд})]. Г, П хэлбэрт жигүүрийн дээвэр үндсэн нуруу хүртэл орно."""
    W, D = plan["w"], plan["d"]
    ys = plan.get("yards") or []
    if not ys:
        return [(0.0, 0.0, W, D, ridge_axis(plan), set())]
    front = ys[0]["y"] < E
    deep = max(q["d"] for q in ys)
    y0, d = (deep, D - deep) if front else (0.0, D - deep)
    out = [(0.0, y0, W, d, "x", set())]
    for a, b, k in segments(plan, "front" if front else "back"):
        if k < deep - E:
            out.append((a, k, b - a, deep - k + d / 2, "y", {"back"}) if front else (a, y0 + d / 2, b - a, deep - k + d / 2, "y", {"front"}))
    return out


def over(plan):
    return OUT.get(plan["roof"], OVER)


def roof(plan):
    """{"planes": [[(x, y, z)]] дээврийн гадаргуу, "gables": [(тал, [(x, y, z)])] фронтон хана, "eave", "top", "ridges": [((x,y),(x,y))], "breaks", "slope", "eaves": {ус унах талууд}}."""
    o, planes, gables, ridges, breaks, tops, valleys, eaveline, hips, count = over(plan), [], [], [], [], [], [], [], [], []
    ws = wings(plan)
    hip = plan["roof"] == "hip" and len(ws) > 1 and ws[0][2] > ws[0][3]      # үндсэн дээвэр 4 налуу, жигүүр бүр фронтонтой
    main = min(ws[0][2:4]) / 2
    for i, (x, y, w, d, along, plain) in enumerate(ws):
        half = (d if along == "x" else w) / 2
        prof = _profile(plan, half)
        slope0 = (prof[1][1] - prof[0][1]) / (prof[1][0] - prof[0][0])
        if i and prof[-1][1] > _profile(plan, main)[-1][1]:       # жигүүрийн нуруу үндсэнээс өндөр болохгүй
            up = _profile(plan, main)[-1][1]
            prof = [prof[0], (half, up)]
            slope0 = (up - prof[0][1]) / half
        line = [(-o, prof[0][1] - o * slope0)] + prof[1:]
        L = w if along == "x" else d
        lo, hi = (-o, L + o)
        if "front" in plain:
            lo = 0.0
        if "back" in plain:
            hi = L
        pt = (lambda s, u, z: (x + s, y + u, z)) if along == "x" else (lambda s, u, z: (x + u, y + s, z))
        full = 2 * half
        ends = [(lo, hi), (lo, hi)]              # карниз, нурууны дээрх төгсгөл
        if i:                                   # жигүүрийн налуу ендовоор дуусна
            my, md = ws[0][1], ws[0][3]
            mp = _profile(plan, main)
            u = (prof[-1][1] - mp[0][1]) / ((mp[1][1] - mp[0][1]) / mp[1][0])
            e = o * u / half
            ends = [(lo, my - e - y), (lo, my + u - y)] if "back" in plain else [(my + md + e - y, hi), (my + md - u - y, hi)]
        elif hip:
            ends = [(lo, hi), (half, L - half)]
        had = len(planes)
        for a, b in zip(line, line[1:]):
            (l0, h0), (l1, h1) = ends if i or hip else [(lo, hi)] * 2
            planes.append([pt(l0, a[0], a[1]), pt(h0, a[0], a[1]), pt(h1, b[0], b[1]), pt(l1, b[0], b[1])])
            planes.append([pt(l0, full - a[0], a[1]), pt(h0, full - a[0], a[1]), pt(h1, full - b[0], b[1]), pt(l1, full - b[0], b[1])])
        if hip and not i:                       # хоёр захын гурвалжин налуу: дээд ирмэг нь нэг цэг
            for s, c in ((lo, half), (hi, L - half)):
                planes.append([pt(s, -o, line[0][1]), pt(s, full + o, line[0][1]), pt(c, half, line[-1][1]), pt(c, half, line[-1][1])])
            eaveline += [((x + s, y - o), (x + s, y + d + o)) for s in (lo, hi)]
        count.append(len(planes) - had)
        for u, _ in line[1:-1]:
            breaks += [(pt(lo, u, 0)[:2], pt(hi, u, 0)[:2]), (pt(lo, full - u, 0)[:2], pt(hi, full - u, 0)[:2])]
        a, b = pt(ends[1][0], half, 0)[:2], pt(ends[1][1], half, 0)[:2]
        if hip and not i:
            hips += [[(x + s, y + v), (x + c, y + half)] for s, c in ((lo, half), (hi, L - half)) for v in (-o, full + o)]
        if i:                                   # жигүүрийн нуруу үндсэн налууд тулж дуусна, хоёр талдаа ендовтой
            if "back" in plain:
                b = (b[0], my + u)
                two = [((x - o, my - e), b), ((x + w + o, my - e), b)]
            else:
                a = (a[0], my + md - u)
                two = [((x - o, my + md + e), a), ((x + w + o, my + md + e), a)]
            for s, v in zip((x, x + w), two):
                top = v[1]
                if hip and (s < E or s > plan["w"] - E):         # захын жигүүрийн налуу үндсэн дээврийн захын налуутай нэг хавтгай: ендовгүй, ирмэг нь нуруунаас эхэлнэ
                    for h in hips:
                        if abs(h[0][0] - s) < o + E and abs(h[0][1] - v[0][1]) < o + E:
                            h[0] = top
                    continue
                side = next((q for q in ws[1:] if q[5] == plain and min(abs(q[0] - s), abs(q[0] + q[2] - s)) < E and abs(q[0] - x) > E), None)
                if side:                                 # хоёр жигүүр залгаа: дундын ендов
                    m = my if "back" in plain else my + md
                    if s > x + E:
                        near = max(y, side[1]) - o if "back" in plain else min(y + d, side[1] + side[3]) + o
                        valleys.append(((s, near), (s, m)))
                    v = ((s, m), top)
                valleys.append(v)
        ridges.append((a, b))
        eaveline += [(pt(lo, 0, 0)[:2], pt(hi, 0, 0)[:2])] * 2 if not i else [((x, y), (x, y + d - main))] * 2
        shape = [(u, z) for u, z in prof] + [(full - u, z) for u, z in reversed(prof[:-1])]
        for s, side in ((0.0, "left" if along == "x" else "front"), (L, "right" if along == "x" else "back")):
            if side not in plain and (i or not hip):
                gables.append((side, [pt(s, u, z) for u, z in shape]))
        tops.append(prof[-1][1])
    prof = _profile(plan, main)
    slope0 = (prof[1][1] - prof[0][1]) / (prof[1][0] - prof[0][0])
    return {"planes": planes, "gables": gables, "eave": base_z(plan) - o * slope0, "base": base_z(plan), "top": max(tops), "ridges": ridges, "breaks": breaks, "valleys": valleys, "hips": [tuple(h) for h in hips], "count": count, "eaveline": eaveline, "slope": slope0, "over": o,
            "eaves": {"front", "back", "left", "right"} if hip else {"front", "back"} if ws[0][4] == "x" else {"left", "right"}, "deg": math.degrees(math.atan(slope0))}


def plane_area(pts):
    n = [0.0, 0.0, 0.0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return math.sqrt(sum(v * v for v in n)) / 2


def roof_area(plan):
    """Дээврийн гадаргуу, м². Г, П: жигүүрийн үндсэн дээвэр доогуур орсон хэсгийг хасна."""
    g = roof(plan)
    s = sum(plane_area(p) for p in g["planes"])
    if plan.get("yards"):
        cos = math.cos(math.radians(g["deg"]))
        o = g["over"]
        s = (area(plan) + perimeter(plan) * o + 4 * o * o) / cos
    return s


def dormers(plan):
    """Мансардын карнизын талын цонх бүр босоо люкарнтай: [{"side", "a", "b", "z0", "z1", "u"}] (a, b планы дагуу; u: арагшаа налууд тулах гүн)."""
    if plan["roof"] != "mansard":
        return []
    out, li, sh = [], len(plan["levels"]) - 1, plan["storey"]
    for o in plan["levels"][li]["openings"]:
        if o["type"] == "window" and o["side"] in roof(plan)["eaves"]:
            z1 = li * sh + TOP_Z - 0.2
            out.append({"side": o["side"], "a": o["pos"] - 0.2, "b": o["pos"] + o["width"] + 0.2, "z0": li * sh + KNEE, "z1": z1,
                        "u": (z1 - li * sh - KNEE) / math.tan(math.radians(STEEP))})
    return out


def slope_sides(plan, li):
    """Тухайн давхарт налуу таазтай талууд."""
    if plan["roof"] == "aframe" or plan["roof"] == "mansard" and li == len(plan["levels"]) - 1:
        return ("front", "back") if ridge_axis(plan) == "x" else ("left", "right")
    return ()


def clear(plan, li, u):
    """Дотор хананаас u м зайд шалнаас налуу хүртэлх цэвэр өндөр (хавтгай тааз хүртэл). Дулаалгатай дээврийн зузаан гадна ханынхтай ойролцоо (~0.35 м хэвтээ)."""
    top = plan["storey"] - 0.3
    if plan["roof"] == "aframe":
        z = A_KNEE + u * math.tan(math.radians(A_DEG)) - li * plan["storey"]
        return max(0.0, z if li == len(plan["levels"]) - 1 and li == 0 else min(z, top))
    return min(top, KNEE + u * math.tan(math.radians(STEEP)))


def reach(plan, li, h):
    """Дотор хананаас хэдэн м-ээс цааш өндөр нь h-ээс дээш вэ."""
    if plan["roof"] == "aframe":
        return max(0.0, (h + li * plan["storey"] - A_KNEE) / math.tan(math.radians(A_DEG)))
    return max(0.0, (h - KNEE) / math.tan(math.radians(STEEP)))


def lowest(plan, li, box, T=0.38):
    """Барилгын координаттай (м) хүрээн доторх хамгийн нам цэвэр өндөр; налуугүй давхарт хавтгай тааз."""
    sides = slope_sides(plan, li)
    if not sides:
        return plan["storey"] - 0.3
    L, k = (plan["w"], 0) if sides[0] == "left" else (plan["d"], 1)
    return clear(plan, li, max(0.0, min(box[k], L - box[k + 2]) - T))


def slopes(plan, li, T=0.38):
    """Дотор талаас харагдах налуу тааз: [[(x, y, z), ...]] олон өнцөгтүүд (м, тухайн давхрын шалнаас); люкарны дээвэр, хажуугийн хацар орно."""
    sides = slope_sides(plan, li)
    if not sides:
        return []
    top, W, D = plan["storey"] - 0.3, plan["w"], plan["d"]
    tan, z0 = (math.tan(math.radians(A_DEG)), A_KNEE - li * plan["storey"]) if plan["roof"] == "aframe" else (math.tan(math.radians(STEEP)), KNEE)
    u = lambda z: max(0.0, (z - z0) / tan)
    out = []
    for side in sides:
        at = {"front": lambda s, v, z: (s, T + v, z), "back": lambda s, v, z: (s, D - T - v, z), "left": lambda s, v, z: (T + v, s, z), "right": lambda s, v, z: (W - T - v, s, z)}[side]
        low, base = max(0.0, z0), u(max(0.0, z0))
        hole = sorted((max(q["a"], T), min(q["b"], (W if side in ("front", "back") else D) - T), q["z1"] - li * plan["storey"]) for q in dormers(plan) if q["side"] == side)
        x = T
        for a, b, z1 in hole + [((W if side in ("front", "back") else D) - T, None, 0)]:
            if a - x > 0.01:
                out.append([at(x, base, low), at(a, base, low), at(a, u(top), top), at(x, u(top), top)])
            if b is None:
                break
            z1 = min(z1, top)
            out.append([at(a, 0, z1), at(b, 0, z1), at(b, u(z1), z1), at(a, u(z1), z1)])              # люкарны тааз
            out += [[at(s, 0, low), at(s, u(z1), z1), at(s, 0, z1)] for s in (a, b)]                   # хоёр хацар
            if top - z1 > 0.01:
                out.append([at(a, u(z1), z1), at(b, u(z1), z1), at(b, u(top), top), at(a, u(top), top)])
            x = b
    return out


def wall_top(plan, li, r, side, T=0.38, TI=0.12):
    """Өрөөний нэг ханын дээд шугам налуу таазтай давхарт: [(барилгын координат ханын дагуу, өндөр)] м, дараалсан; бүтэн өндөр бол []."""
    sides = slope_sides(plan, li)
    if not sides:
        return []
    k = 0 if side in ("front", "back") else 1                 # ханын дагуух тэнхлэг
    L, D = ((plan["w"], plan["d"]), (plan["d"], plan["w"]))[k]
    p, s = ((r["x"], r["w"]), (r["y"], r["d"]))[k]
    a, b = max(p + TI / 2, T), min(p + s - TI / 2, L - T)
    top = plan["storey"] - 0.3
    if side not in sides and ("left" in sides) == (k == 0):   # фронтон тал, хөндлөн хана: налуугаар тайрагдана
        e = reach(plan, li, top)
        us = sorted({a, b} | {v for v in (T + e, L - T - e, L / 2, T + reach(plan, li, 0.0), L - T - reach(plan, li, 0.0)) if a < v < b})
        pts = [(v, max(0.0, clear(plan, li, min(v, L - v) - T))) for v in us]
    else:
        q, w = ((r["y"], r["d"]), (r["x"], r["w"]))[k]
        c = max(T, q + TI / 2) if side in ("front", "left") else min(D - T, q + w - TI / 2)
        z = max(0.0, clear(plan, li, max(0.0, min(c, D - c) - T)))
        pts = [(a, z)]
        for d in sorted((d for d in dormers(plan) if d["side"] == side and side in sides and min(c, D - c) - T < 0.05), key=lambda d: d["a"]):
            g, h, t = max(a, d["a"]), min(b, d["b"]), min(top, d["z1"] - li * plan["storey"])
            pts += [(g, z), (g, t), (h, t), (h, z)] if h > g else []
        pts.append((b, z))
    return pts if min(z for _, z in pts) < top - 0.01 else []


LIVE_H, LOW_H, WALK_H = 2.7, 1.5, 1.9        # БНбД 31-01-22, 5.8: амьдрах өрөө ≥2.7 м (I, II бүс), налуу таазтай өрөөнд талбайн ≤50%-д намхан байж болно


def hatch(plan, li, o, c, dh, T=0.38, TI=0.12):
    """Дотор ханын хаалганы өндөр, м: налуу доорх агуулахын хананд 2.1 м багтахгүй бол нам люк."""
    sides = slope_sides(plan, li)
    if not sides or (o == "h") != ("front" in sides):
        return dh
    L = plan["d"] if o == "h" else plan["w"]
    return min(dh, math.floor((clear(plan, li, max(0.0, min(c, L - c) - TI / 2 - T)) - 0.05) * 20) / 20)


def headroom(plan, li, T=0.38, TI=0.12):
    """Налуу таазтай давхрын өрөө бүр: [{"name", "net", "low" (<1.5 м), "full" (≥2.7 м), "pct", "lo", "hi"}]."""
    sides = slope_sides(plan, li)
    if not sides:
        return []
    x_way = sides[0] == "left"
    L, out = plan["w"] if x_way else plan["d"], []
    need = min(LIVE_H, plan["storey"] - 0.3)
    for r in plan["levels"][li]["rooms"]:
        a, w = (r["x"], r["w"]) if x_way else (r["y"], r["d"])
        k = (r["d"] if x_way else r["w"]) - TI
        p, q = max(a + TI / 2, T), min(a + w - TI / 2, L - T)
        net, low, full, hs = 0.0, 0.0, 0.0, []
        n = max(1, int((q - p) / 0.02))
        for i in range(n):
            s = p + (q - p) * (i + 0.5) / n
            h = clear(plan, li, min(s, L - s) - T)
            hs.append(h)
            net += (q - p) / n
            low += (q - p) / n * (h < LOW_H)
            full += (q - p) / n * (h >= need - 0.01)
        out.append({"name": r["name"], "net": net * k, "low": low * k, "full": full * k, "pct": 100 * full / max(net, 0.01), "lo": min(hs), "hi": max(hs)})
    return out


# ---------- 3D (SketchUp, Blender) ----------
def _clip_x(pts, lo, hi):
    """Олон өнцөгтийг [lo, hi] хэвтээ зурваст тайрна."""
    for edge, s in ((lo, 1), (hi, -1)):
        out = []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            u, v = (p[0] - edge) * s, (q[0] - edge) * s
            if u >= -1e-9:
                out.append(p)
            if u * v < -1e-12:
                out.append((edge, p[1] + (q[1] - p[1]) * u / (u - v)))
        pts = [p for p, q in zip(out, out[1:] + out[:1]) if math.dist(p, q) > 1e-6]
    return pts


def walls(plan, li, T):
    """Нэг давхрын гадна ханууд: [(тал, дотогш, [(планы дагуух, z)])] м, z = 0 нь 1-р давхрын шал. Булан давхцахгүй, фронтон, люкарны нүүр орсон."""
    out, sh, n = [], plan["storey"], len(plan["levels"])
    z0, z1 = li * sh, (li + 1) * sh
    special = plan["roof"] in SPECIAL
    eaves = roof(plan)["eaves"] if special else set()
    for side in ("front", "back", "left", "right"):
        segs = segments(plan, side)
        L = plan["w"] if side in ("front", "back") else plan["d"]
        for i, (a, b, k) in enumerate(segs):
            sloped = special and (plan["roof"] == "aframe" or li == n - 1)
            lo, hi = a, b
            if side in eaves if sloped else side in ("left", "right"):          # энэ хос нөгөө хосынхоо хооронд орно; хонхор буланд гүнзгийрнэ
                lo = a + (T if i == 0 or segs[i - 1][2] > k else -T)
                hi = b - (T if i == len(segs) - 1 or segs[i + 1][2] > k else -T)
            if not sloped:
                out.append((side, k, [(lo, z0), (hi, z0), (hi, z1), (lo, z1)]))
            elif side in eaves:
                top = base_z(plan)
                if top <= z0 + E:
                    continue
                up = [(hi, top)]
                for q in sorted((q for q in dormers(plan) if q["side"] == side), key=lambda q: -q["a"]):
                    up += [(q["b"], top), (q["b"], q["z1"]), (q["a"], q["z1"]), (q["a"], top)]
                out.append((side, k, [(lo, z0), (hi, z0)] + up + [(lo, top)]))
            else:
                prof = _profile(plan, L / 2)
                line = [(0.0, -9.0)] + prof + [(L - u, z) for u, z in reversed(prof[:-1])] + [(L, -9.0)]
                flip = [(z, u) for u, z in line]                                   # босоо тэнхлэгээр тайрна
                flip = _clip_x(flip, z0, z1 if li < n - 1 else 99.0)
                out.append((side, k, [(u, z) for z, u in flip]))
    for q in plan.get("yards") or []:               # П хэлбэрийн жигүүрүүдийн хашаа руу харсан хана: хажуугаас харагдахгүй тул segments-д байхгүй
        if q["x"] > E and q["x"] + q["w"] < plan["w"] - E:
            lo, hi = (T, q["d"] + T) if q["y"] < E else (q["y"] - T, plan["d"] - T)
            for side, k in (("right", plan["w"] - q["x"]), ("left", q["x"] + q["w"])):
                out.append((side, k, [(lo, z0), (hi, z0), (hi, z1), (lo, z1)]))
    return out


def shell(plan):
    """Дээврийн 3D: {"parts": [[хавтгай (x, y, z)]] жигүүр бүрээр, люкарны нүх гарсан; "gables": Г, П-ийн фронтон [(тал, дотогш, [(планы дагуух, z)])]; "dormers"; "eave"; "top"; "gutters"}."""
    g, ds, W, D = roof(plan), dormers(plan), plan["w"], plan["d"]
    parts, at_ = [], 0
    for per in g["count"]:
        part, at_ = [], at_ + per
        for p in g["planes"][at_ - per:at_]:
            along = 0 if abs(p[1][0] - p[0][0]) > abs(p[1][1] - p[0][1]) else 1
            side = ("front" if p[0][1] < D / 2 else "back") if along == 0 else ("left" if p[0][0] < W / 2 else "right")
            mine = sorted((q for q in ds if q["side"] == side), key=lambda q: q["a"]) if p[0][2] < base_z(plan) - E else []
            s0, s1 = p[0][along], p[1][along]
            at = lambda s, z: tuple(s if c == along else p[0][c] + (p[3][c] - p[0][c]) * (z - p[0][2]) / (p[3][2] - p[0][2]) for c in (0, 1)) + (z,)
            cur = s0
            for q in mine:
                part.append([at(cur, p[0][2]), at(q["a"], p[0][2]), at(q["a"], p[3][2]), at(cur, p[3][2])])
                for za, zb in ((p[0][2], q["z0"]), (q["z1"], p[3][2])):
                    part.append([at(q["a"], za), at(q["b"], za), at(q["b"], zb), at(q["a"], zb)])
                cur = q["b"]
            part.append([at(cur, p[0][2]), at(s1, p[0][2]), at(s1, p[3][2]), at(cur, p[3][2])] if mine else [tuple(v) for v in p])
        parts.append(part)
    gables = []
    if plan["roof"] not in SPECIAL:
        for side, pts in g["gables"]:
            c, at0 = (0, pts[0][1]) if side in ("front", "back") else (1, pts[0][0])
            k = {"front": at0, "back": D - at0, "left": at0, "right": W - at0}[side]
            gables.append((side, k, [(p[c], p[2]) for p in pts]))
    gutters = []
    if plan["roof"] != "aframe":
        for i, part in enumerate(parts):
            for p in part:
                if p[0][2] < base_z(plan) - E:
                    a, b = p[0], p[1]
                    if i == 0 and len(parts) > 1 and abs(a[1] - b[1]) < E:              # үндсэн ховил жигүүрийн доор тасарна
                        o, spans = g["over"], [(x, x + w) for (x, y, w, d, _, plain) in wings(plan)[1:] if ("back" in plain) == (a[1] < D / 2)]
                        x = a[0]
                        for u, v in sorted(spans) + [(b[0] + o, b[0] + o)]:
                            if u - o - x > 0.2:
                                gutters.append([[x, a[1], a[2]], [u - o, a[1], a[2]]])
                            x = max(x, v + o)
                    else:
                        gutters.append([list(a), list(b)])
    return {"parts": parts, "gables": gables, "dormers": ds, "eave": g["eave"], "base": g["base"], "top": g["top"], "gutters": gutters}


def floor_inset(plan, li, z):
    """Тухайн өндөрт налуу дээврээс дотогш хэдэн м-т хучилт дуусах вэ (дулаалгатай)."""
    return 0.0 if not slope_sides(plan, li) else max(0.0, (z - base_z(plan)) / math.tan(math.radians(A_DEG if plan["roof"] == "aframe" else STEEP)))


def scene(plan, T=0.38):
    """jarvis_archviz-ийн гадна рендерт өгөх геометр (JSON болно)."""
    s = shell(plan)
    n, sh = len(plan["levels"]), plan["storey"]
    x_way = plan["roof"] == "aframe" or plan["roof"] == "mansard" and ridge_axis(plan) == "y"
    floors = []
    for li in range(n):
        rows = []
        for z in (li * sh, (li + 1) * sh - 0.22):
            k = floor_inset(plan, li, z + 0.2)
            for x, y, w, d in blocks(plan):
                x, y, w, d = (x + k, y, w - 2 * k, d) if x_way else (x, y + k, w, d - 2 * k)
                rows.append([round(v, 3) for v in (x, y, w, d)] if min(w, d) > 0.3 else None)
        half = len(rows) // 2
        floors.append({"floor": [r for r in rows[:half] if r], "ceil": [r for r in rows[half:] if r], "sloped": bool(slope_sides(plan, li))})
    return dict(s, walls=[walls(plan, li, T) for li in range(n)], blocks=blocks(plan), floors=floors, segs={side: segments(plan, side) for side in ("front", "back", "left", "right")},
                eaves=sorted(roof(plan)["eaves"]), special=plan["roof"] in SPECIAL)
