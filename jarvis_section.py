"""JARVIS: байшингийн босоо огтлол (1-1), налуу таазны өндрийн хүснэгт, зоорийн план.

Мансард, A-frame, зоорьтой, 3 давхар байшингийн иж бүрдэлд өөрөө нэмэгдэнэ. Огтлол дээвэрийн нурууг хөндлөн зүсэж, шатаар дайрахгүй.
Өндрийн шаардлага: БНбД 31-01-22, 5.8: амьдрах өрөө ≥2.7 м (I, II бүс), налуу таазтай өрөөнд талбайн 50 хүртэл хувь нь намхан байж болно; 5.5: зоорьт амьдрах өрөө байхгүй.
Даац, дулаалга, суурийн гүнийг тооцохгүй: инженер батална. Хэмжээ мм, 0 = 1-р давхрын шал.
"""
import math
from datetime import date

import jarvis_acadpro as PR
import jarvis_elev as EL
import jarvis_facade as F
import jarvis_form as FM

SLAB, GROUND, CEIL = 300.0, 250.0, 220.0          # давхар хоорондын хучилт (шалны хамт), газрын шал, дээд таазны дулаалга
CUT, HATCH, THIN, TXT = "F-OUTL", "A-WALL-HATCH", "F-OPNG", "A-ANNO-TEXT"
SCALES = (50, 75, 100, 150)

HEALTH = [("draw", "Огтлол, налуу таазны өндөр", "autocad deer 9x9.5 a frame baishin zur", {"sheets": 15, "plan": "form"})]


def wanted(plan):
    return plan.get("purpose", "house") == "house" and (plan["roof"] in FM.SPECIAL or bool(plan.get("basement")) or len(plan["levels"]) > 2)


def _along(plan):
    """Огтлолын хэвтээ тэнхлэг: True бол x (нуруу y дагуу)."""
    if FM.custom(plan):
        return "left" in FM.roof(plan)["eaves"]
    return F.roof_geo(plan)["along"] == "y"


def cut_at(plan):
    """Зүсэх байрлал, м: амьдрах өрөө олныг дайрсан, шат, ханаар дайраагүй цэг."""
    x_way = _along(plan)
    k, w, n = ("y", "d", plan["d"]) if x_way else ("x", "w", plan["w"])
    rooms = [(li, r) for li, lv in enumerate(plan["levels"] + ((FM.basement(plan) or {}).get("levels") or [])) for r in lv["rooms"]]
    best = None
    for i in range(6, int(n * 10) - 5):
        s, score = i / 10, 0.0
        for li, r in rooms:
            a, b = r[k], r[k] + r[w]
            if a - 0.12 < s < b + 0.12:
                if min(abs(s - a), abs(s - b)) < 0.15:
                    score -= 6
                name = r["name"].lower()
                score += -4 if PR.jarvis_plan.is_stair(name) else 2 if any(q in name for q in ("унтл", "зочн", "гал тогоо", "гэр бүл", "ажлын")) else 0
        for lv in plan["levels"]:
            score += sum(1.5 for o in lv["openings"] if o["side"] in (("left", "right") if x_way else ("front", "back")) and o["pos"] + 0.1 < s < o["pos"] + o["width"] - 0.1)
        score -= abs(s - n / 2) / n
        if best is None or score > best[0]:
            best = (score, s)
    return best[1]


def _roof_lines(plan, N, T):
    """(гадна шугам [(v, z)] зүүнээс баруун тийш, мм; доод налуугийн тангенс, ердийн дээвэрт None)."""
    if plan["roof"] in FM.SPECIAL:
        prof, o = [(u * 1000, z * 1000) for u, z in FM._profile(plan, N / 2000)], FM.over(plan) * 1000
        k = (prof[1][1] - prof[0][1]) / (prof[1][0] - prof[0][0])
        half = [(-o, prof[0][1] - o * k)] + prof[1:]
        return half + [(N - u, z) for u, z in reversed(half[:-1])], (k,)
    g = F.roof_geo(plan)
    if g["kind"] == "flat":
        return None, None
    o = g["over"]
    return [(-o, g["eave"]), (N / 2, F.top_z(plan) + g["rise"]), (N + o, g["eave"])], None


def draw(plan, sc, x0=0.0, y0=0.0):
    """Огтлолын Builder."""
    B, x_way, s = PR.Builder(sc), _along(plan), cut_at(plan)
    N = (plan["w"] if x_way else plan["d"]) * 1000
    T, TI = PR.wall_t(plan)
    sh, n, top = plan["storey"] * 1000, len(plan["levels"]), F.top_z(plan)
    under = FM.basement(plan)
    k, w, a0, a1 = ("x", "w", "y", "d") if x_way else ("y", "d", "x", "w")
    outer, inner = _roof_lines(plan, N, T)
    sloped, base = plan["roof"] in FM.SPECIAL, FM.base_z(plan) * 1000 if plan["roof"] in FM.SPECIAL else top

    def P(v, z):
        return (x0 + v, y0 + z)

    def cut(pts, hatch=True):
        B.pl(CUT, [P(*p) for p in pts], hatch=(HATCH, "ANSI31", 0.45 * sc) if hatch else None)

    def limit(v):
        """v цэг дээрх налуугийн доод гадаргуу (дотор талаас)."""
        if not sloped:
            return 1e9
        u = min(v, N - v) - T
        return FM.base_z(plan) * 1000 + u * inner[0] if plan["roof"] == "aframe" else (n - 1) * sh + (FM.KNEE * 1000 + max(u, 0) * inner[0])
    flat_z, open_top = n * sh - SLAB, plan["roof"] == "aframe" and n == 1          # нэг давхар A-frame: нуруу хүртэл задгай
    # Гадна хана, цонх
    sides = ("left", "right") if x_way else ("front", "back")
    low = -under["storey"] * 1000 if under else 0.0
    Ta, Tb = (PR.side_t(plan, q) for q in sides)
    for side, v0, v1 in ((sides[0], 0.0, Ta), (sides[1], N - Tb, N)):
        holes = sorted((o["z0"], o["z1"]) for o in F.openings(plan, side) if _hit(plan, side, o, s))
        z = -F.BASE
        for a, b in holes + [(base, base)]:
            a, b = min(a, base), min(b, base)
            if a - z > 1:
                cut(PR._rect(v0, z, v1, a))
            if b - a > 1:
                m = (v0 + v1) / 2
                B.line(THIN, P(v0, a), P(v0, b)), B.line(THIN, P(v1, a), P(v1, b)), B.pl(THIN, [P(*p) for p in PR._rect(m - 35, a, m + 35, b)])
            z = max(z, b)
        if under:
            cut(PR._rect(v0, low - GROUND, v1, -F.BASE))
    # Шал, хучилт
    names, dims = [], []
    for li in range(n + 1):
        z = li * sh
        if li == n and sloped:
            continue
        a, b = Ta, N - Tb
        if sloped and li:           # налуутай давхрын шал налуу хүртэл
            while limit(a) < z - SLAB / 2 and a < N / 2:
                a += 20
            b = N - a
        cut(PR._rect(a, z - (SLAB if li or under else GROUND), b, z))
    if under:
        cut(PR._rect(T, low - GROUND, N - T, low))
    # Дотор хана, өрөөний нэр
    floors = [(li * sh, lv, li) for li, lv in enumerate(plan["levels"])] + ([(low, under["levels"][0], -1)] if under else [])
    for z, lv, li in floors:
        ceil = 1e9 if open_top and li == 0 else z + (sh if li >= 0 else -low) - SLAB
        rows = sorted((r[k] * 1000, (r[k] + r[w]) * 1000, r["name"]) for r in lv["rooms"] if r[a0] <= s < r[a0] + r[a1])
        for (_, e, _), (b, _, _) in zip(rows, rows[1:]):
            h = min(ceil, limit(e))
            if h - z > 200:
                t = FM.PARTY * 1000 if x_way and any(abs(e - v * 1000) < 20 for v in plan.get("party") or []) else TI
                cut(PR._rect(e - t / 2, z, e + t / 2, h))
        for a, b, name in rows:
            a, b = max(a, Ta), min(b, N - Tb)
            h = min(ceil, max(limit(a + (b - a) * q / 20) for q in range(21))) - z
            names.append((name, a, b, z, max(h, 0.0), li))
    # Дээвэр
    if outer:
        if sloped:
            kk, half = inner[0], [p for p in outer if p[0] <= N / 2 + 1]
            v_top = T + (flat_z - base) / kk                       # хавтгай тааз эхлэх цэг
            if plan["roof"] == "mansard":                          # доод налуу дулаалгатай, дээд нь хүйтэн дээврийн хөндий
                (vb, zb), (_, zt) = half[1], half[-1]
                ku = (zt - zb) / (N / 2 - vb)
                back = [(N / 2, zt - CEIL), (max(v_top, vb + (flat_z + 2 * CEIL - zb) / ku), flat_z + CEIL), (v_top, flat_z + CEIL), (v_top, flat_z)]
            else:
                back = [(N / 2, base + (N / 2 - T) * kk)]
            for f in (lambda v: v, lambda v: N - v):
                cut([(f(v), z) for v, z in half + back + [(T, base), (0.0, base)]])
            if v_top < N / 2 and not open_top:
                cut(PR._rect(v_top, flat_z, N - v_top, flat_z + CEIL))
        else:
            cut(outer + [(v, z + F.ROOF_T) for v, z in reversed(outer)], False)
    elif F.roof_geo(plan)["over"] == 0:
        for v0, v1 in ((0.0, T), (N - T, N)):
            cut(PR._rect(v0, top, v1, top + F.PARAPET))
    # Газар
    for a, b in ((-1500.0, 0.0), (N, N + 1500.0)):
        B.line("F-GRND", P(a, -F.BASE), P(b, -F.BASE))
    # Өндрийн шугам налуу давхарт, өрөөний нэр, цэвэр өндөр
    lines = []
    for li in range(n):
        if not FM.slope_sides(plan, li):
            continue
        z = li * sh
        for h in (1500.0, 1900.0, 2700.0):
            v = T
            while limit(v) < z + h - 1 and v < N / 2:
                v += 10
            if v < N / 2 - 150:
                _dash(B, P(v, z + h), P(N - v, z + h), sc)
                lines.append((li, h, v))
    seen = []
    for name, a, b, z, h, li in names:
        lo = FM.slope_sides(plan, li) if li >= 0 else ()
        need = B.h(len(name) * 2.2 * 0.72)
        if h < 700 or b - a < B.h(9):
            continue
        txt = [name] if need < b - a else name.replace(",", "").split()
        if max(B.h(len(t) * 2.2 * 0.72) for t in txt) > b - a:
            txt = []
        y = z + min(h, 2400.0) * 0.36
        c = (a + b) / 2
        if lo:                       # налуу доогуур орсон хэсэгт бичихгүй
            while limit(c - need / 2) < y + B.h(4) and c < N / 2:
                c += 50
            while limit(c + need / 2) < y + B.h(4) and c > N / 2:
                c -= 50
        if not a <= c - B.h(max([len(t) for t in txt] or [0]) * 0.79) or not c + B.h(max([len(t) for t in txt] or [0]) * 0.79) <= b:
            continue
        for i, t in enumerate(txt[:3]):
            B.text(TXT, t, P(c, y - i * B.h(3.2)), 2.2)
        seen.append((name, li))
    _height_dims(B, plan, names, limit, P, N, sh)
    # Түвшин, хэмжээс
    peak = max(z for _, z in outer) if outer else top + (F.PARAPET if F.roof_geo(plan)["over"] == 0 else 0.0)
    marks = sorted({li * sh for li in range(n)} | ({low} if under else set()) | {base if sloped else top, peak})
    x = -1500.0 - B.h(3)
    F._chain(B, {-F.BASE, peak} | {li * sh for li in range(n)} | ({low} if under else set()) | ({top} if not sloped else set()), False, x, x - B.h(5), P)
    F._chain(B, {-F.BASE, peak} | ({low} if under else set()), False, x, x - B.h(12), P)
    last, xr = -1e9, N + 1500.0
    for z in marks:
        if z - last >= B.h(5.5):
            last = z
            B.line("A-ANNO-SYMB", P(N + (200 if z < peak else -N / 2), z), P(xr + B.h(5), z)) if z in (peak, base, top) and z else None
            PR._level(B, P(xr + B.h(3), z), F._fmt(z))
    zb = min(low - GROUND, -F.BASE) - B.h(6)
    xs, ys = PR.shared_axes(plan)
    ax = [(v, str(i + 1)) for i, v in enumerate(xs)] if x_way else [(v, PR.AXIS_LETTERS[i % len(PR.AXIS_LETTERS)]) for i, v in enumerate(ys)]
    F._chain(B, [v for v, _ in ax], True, zb, zb - B.h(5), P), F._chain(B, [0.0, N], True, zb, zb - B.h(12), P)
    for v, t in ax:
        B.line("A-GRID", P(v, zb + B.h(3)), P(v, zb - B.h(15)))
        PR._bubble(B, P(v, zb - B.h(19)), t)
    F._title(B, f"Огтлол 1-1  М 1:{sc}", x0 + N / 2, y0 + zb - B.h(30), 5.0)
    B.text(TXT, f"Зүсэлт: {'урд' if x_way else 'зүүн'} гадна хананаас {s * 1000:.0f} мм", (x0 + N / 2, y0 + zb - B.h(38)), 2.5)
    tx = x0 + xr + B.h(26)
    y = y0 + peak
    notes = []
    if any(FM.slope_sides(plan, li) for li in range(n)):
        rows = [(f"{li + 1}. {r['name']}" if n > 1 else r["name"], f"{r['net']:.1f}", f"{r['lo']:.2f}-{r['hi']:.2f}", f"{r['low']:.1f}", f"{r['pct']:.0f}%") for li, r in rows_of(plan)]
        y = PR._table(B, tx, y, "Налуу таазтай өрөөний өндөр", [("Өрөө", 46), ("Талбай, м²", 18), ("Өндөр, м", 20), ("<1.5 м, м²", 18), (f"≥{FM.LIVE_H:g} м", 14)], rows, 6)
        notes = ["Тасархай шугам: шалнаас 1.5, 1.9, 2.7 м.", "Амьдрах өрөөний 50%-иас доошгүй нь 2.7 м өндөр байна", "(БНбД 31-01-22, 5.8). Дулаалга, даацыг инженер тооцно."]
    if under:
        notes += ["Зоорьт амьдрах өрөө байрлуулаагүй (БНбД 31-01-22, 5.5).", "Салхивч, ус тусгаарлалт, суурийн гүнийг инженер батална."]
    if not notes:
        notes = ["Хучилт, дээврийн хийц, суурийг инженер тооцож батална."]
    for i, t in enumerate(notes):
        B.text("A-ANNO-TABL", t, (tx, y - B.h(6 + 4.5 * i)), 2.5, align="l")
    return B


def _hit(plan, side, o, s):
    """Нүх (гаднаас харсан координаттай) зүсэлтийн цэгт таарах эсэх."""
    L = (plan["w"] if side in ("front", "back") else plan["d"]) * 1000
    a, b = (L - o["u1"], L - o["u0"]) if F._flip(side) else (o["u0"], o["u1"])
    return a <= s * 1000 <= b


def _dash(B, a, b, sc):
    n = max(1, int((b[0] - a[0]) / (4.0 * sc)))
    for i in range(n):
        p = (b[0] - a[0]) / n
        B.line("A-ANNO-DIMS", (a[0] + i * p, a[1]), (a[0] + (i + 0.6) * p, a[1]))


def _height_dims(B, plan, names, limit, P, N, sh):
    """Давхар бүрт цэвэр өндөр нэг газар."""
    for li in sorted({q[5] for q in names}):
        best = max((q for q in names if q[5] == li and q[4] > 1000), key=lambda q: (q[4], q[2] - q[1]), default=None)
        if best:
            _, a, b, z, h, _ = best
            v = b - B.h(5) if b - a > B.h(20) else (a + b) / 2
            while limit(v) < z + h - 1 and v > N / 2:
                v -= 50
            B.dim(P(v, z), P(v, z + h), P(v, z + h / 2))


def rows_of(plan):
    """[(давхар, headroom мөр)] налуу таазтай бүх өрөө."""
    return [(li, r) for li in range(len(plan["levels"])) for r in FM.headroom(plan, li, *(t / 1000 for t in PR.wall_t(plan)))]


def checks(plan):
    out = []
    rows = [(li, r) for li, r in rows_of(plan) if any(q in r["name"].lower() for q in ("унтл", "зочн", "гэр бүл", "ажлын", "гал тогоо"))]
    if rows:
        bad = [f"{r['name']} {r['pct']:.0f}%" for _, r in rows if r["pct"] < 50]
        out.append(("warn" if bad else "pass", "Налуу таазтай өрөөний талаас илүү нь 2.7 м өндөр", ", ".join(bad) if bad else f"{len(rows)} өрөө, хамгийн бага нь {min(r['pct'] for _, r in rows):.0f}%"))
    if plan.get("basement"):
        bad = [r["name"] for r in plan["basement"]["rooms"] if "унтл" in r["name"].lower() or "зочн" in r["name"].lower()]
        out.append(("fail" if bad else "pass", "Зоорьт амьдрах өрөө байхгүй", ", ".join(bad) or "байхгүй"))
    return out


def append(res, plan, project="", author="JARVIS"):
    """Иж бүрдэлд зоорийн план, огтлолыг нэмнэ (дугаарлалтыг дуудагч тал шинэчилнэ)."""
    if not wanted(plan):
        return res
    made, x, under = [], EL.right_edge(res) + 15000, FM.basement(plan)
    if under:
        import jarvis_light
        for sc in PR.SCALES:
            B, _ = PR.floor_ops(under, 0, sc, res["types"], ox=x + 40 * sc, title="Зоорийн план", grid=PR.shared_axes(under), furniture_fn=jarvis_light.furniture_fn(under))
            if F._fits(B, sc):
                break
        made.append(("Зоорийн план", B, sc))
        x = max(PR._bbox(B.ops)[2], x + (PR.VIEW[2] - PR.VIEW[0]) * sc) + 15000
    for sc in SCALES:
        B = draw(plan, sc, x + 60 * sc)
        if F._fits(B, sc):
            break
    made.append(("Огтлол 1-1", B, sc))
    bad = []
    for title, B, sc in made:
        bb = PR._bbox(B.ops)
        info = {"project": project, "sheet_title": title, "scale": f"1:{sc}", "sheet": "1/1", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        res["sheets"].append({"name": f"{len(res['sheets']) + 1:02d} {title}", "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), "sc": sc, "paper": PR.title_block(info),
                              "bbox": bb, "ops": B.ops, "scale": f"1:{sc}", "section": True})
        res["model"] = res["model"] + B.ops
        bad += PR.text_overlaps(B.ops)
    res["checks"] += checks(plan)
    res["checks"].append(("warn" if bad else "pass", "Огтлол" + (", зоорийн план" if under else ""), f"{len(bad)} бичиг ойрхон ({', '.join(bad[:3])})" if bad else f"{len(made)} хуудас"))
    return res
