"""JARVIS: SketchUp-ийн 3D загварын гадна тал. Фасадын зураг, рендертэй ижил бүсчлэл, материалаар (jarvis_facade) ханын
жинхэнэ нүх, хүрээтэй шил, өнгөлгөө, террас, тагт, саравч, цухуйсан дээврийг зурах Ruby мөрүүд. Хэмжээ метрээр.

Материал бүр нэртэй ("JARVIS Онцлох хэсэг - Бор термо модон өнгөлгөө"), тусдаа group дээр тул V-Ray, Enscape-ийн материалаар нэг дор солиход бэлэн.
"""
import re

import jarvis_facade as F
import jarvis_form as FM
import jarvis_window as WN

BASE = F.BASE / 1000
CLAD = {"accent": 0.03, "trim": 0.045, "glass": 0.05}        # ханын гадаргуугаас гарах зузаан
VAR = {"wall": "f_wall", "accent": "f_accent", "plinth": "f_plinth", "roof": "f_roof", "frame": "f_frame", "door": "f_door", "trim": "f_trim", "glass": "f_glass", "rim": "f_rim"}


def _q(s):
    return "'" + str(s).replace("\\", "\\\\").replace("'", "\\'") + "'"


def mat_label(role, mat):
    """V-Ray нэрэн дэх ":", "," тэмдгийг "_" болгодог, тэгвэл дараагийн үе шат материалаа олохгүй тул тэдгээрийг хэрэглэхгүй.
    (Metal) гэх үгээр Enscape, V-Ray хоёулаа гялбааг нь таньдаг."""
    name = re.sub(r"\s+", " ", re.sub(r"[^\w\s\-]", " ", F.mat_name(mat))).strip()
    part = F.ROLE_MN[role].split(",")[0]
    return f"JARVIS {part} - {name}" + (" (Metal)" if mat.startswith("metal") else "")


def materials(plan):
    """Гадна материалууд. Нэртэй нь загварт байвал хэвээр авна: хэрэглэгчийн V-Ray-ээр сольсон материал үлдэнэ."""
    _, mats, _ = F.look(plan)
    out = []
    for r in F.ROLES:
        name = mat_label(r, mats[r])
        out.append(f"{VAR[r]} = model.materials[{_q(name)}] || JarvisSU.mat(model, {_q(name)}, {list(F.rgb(mats[r]))})")
    out.append("f_glass = model.materials['JARVIS Гадна шил (Glass)'] || JarvisSU.mat(model, 'JARVIS Гадна шил (Glass)', [150, 185, 200], 0.35)")
    return "\n".join(out) + "\n"


def _place(plan, side, a, b, z0, z1, v0, v1):
    """Талын координат (a-b планы дагуу, v ханын гадна нүүрнээс гадагш +) → (x, y, z, w, d, h)."""
    W, D, k = plan["w"], plan["d"], FM.wall_at(plan, side, (a + b) / 2)
    v0, v1 = v0 - k, v1 - k                     # Г, П хэлбэрийн хонхор хашаан дахь хана
    x, y, w, d = {"front": (a, -v1, b - a, v1 - v0), "back": (a, D + v0, b - a, v1 - v0), "left": (-v1, a, v1 - v0, b - a), "right": (W + v0, a, v1 - v0, b - a)}[side]
    return x, y, z0, w, d, z1 - z0


def _box(plan, side, a, b, z0, z1, v0, v1, role, name=None, into="ents"):
    if min(b - a, z1 - z0, v1 - v0) < 0.004:
        return []
    nums = ", ".join(f"{v:.3f}" for v in _place(plan, side, a, b, z0, z1, v0, v1))
    return [f"JarvisSU.box({into}, {nums}, {VAR[role]}" + (f", {_q(name)})" if name else ")")]


def _ops(plan, side):
    """Нүхнүүд планы дагуух координатаар, метрээр: [(төрөл, давхар, a, b, z0, z1, цонхны загвар)]. Террас, тагтны хаалга "deck"."""
    L, out = F._len(plan, side), []
    for o in F.openings(plan, side):
        a, b = (L - o["u1"], L - o["u0"]) if F._flip(side) else (o["u0"], o["u1"])
        win = o["win"]
        if win and F._flip(side):
            win = dict(win, geom=WN.mirror(win["geom"], b - a))
        out.append(("deck" if o["deck"] else o["type"], o["li"], a / 1000, b / 1000, BASE + o["z0"] / 1000, BASE + o["z1"] / 1000, win))
    return out


def walls(plan, li, side):
    """Нэг давхрын нэг талын хана, жинхэнэ нүхтэй."""
    if FM.custom(plan) or plan.get("yards"):
        return "\n".join(form_wall(plan, li, *q) for q in FM.walls(plan, li, plan["wall"]) if q[0] == side)
    W, D, sh = plan["w"], plan["d"], plan["storey"]
    thick = lambda s: FM.INNER if s in (plan.get("adj") or ()) else plan["wall"]
    t = thick(side)
    z0, z1 = BASE + li * sh, BASE + (li + 1) * sh
    a0, a1 = (0.0, W) if side in ("front", "back") else (thick("front"), D - thick("back"))      # булан давхцахгүй
    doors, holes = [], []
    for kind, k, a, b, p, q, win in _ops(plan, side):
        if k == li and win and win["geom"]["ring"]:       # нуман орой
            holes.append([(a + u / 1000, p + v / 1000) for u, v in win["geom"]["line"]])
            continue
        a, b = max(a, a0 + 0.02), min(b, a1 - 0.02)
        if k == li and b - a > 0.1:
            q = min(q, z1 - 0.05)
            doors.append((a, b, q)) if p < z0 + 0.02 else holes.append([(a, p), (b, p), (b, q), (a, q)])
    line = [(a0, z0)]
    for a, b, q in sorted(doors):        # шалнаас эхэлсэн нүхийг контурт нь оруулна
        line += [(a, z0), (a, q), (b, q), (b, z0)]
    line += [(a1, z0), (a1, z1), (a0, z1)]
    flat = side in ("front", "back")
    at = {"front": 0.0, "back": D, "left": 0.0, "right": W}[side]
    pt = lambda u, z: f"[{u:.3f}, {at:.3f}, {z:.3f}]" if flat else f"[{at:.3f}, {u:.3f}, {z:.3f}]"
    into = {"front": "0, 1", "back": "0, -1", "left": "1, 0", "right": "-1, 0"}[side]
    poly = lambda pts: "[" + ", ".join(pt(*p) for p in pts) + "]"
    cut = ", ".join(poly(h) for h in holes)
    return f"JarvisSU.sheet(e, {poly(line)}, [{cut}], {into}, {t}, f_wall)"


def _poly(side, at, pts):
    """Талын хавтгай дээрх [(планы дагуух, z)] → SketchUp-ийн цэгүүд."""
    return "[" + ", ".join(f"[{u:.3f}, {at:.3f}, {z:.3f}]" if side in ("front", "back") else f"[{at:.3f}, {u:.3f}, {z:.3f}]" for u, z in pts) + "]"


INTO = {"front": "0, 1", "back": "0, -1", "left": "1, 0", "right": "-1, 0"}


def form_wall(plan, li, side, k, line):
    """Мансард, A-frame, Г, П хэлбэрийн хананы хэсэг: фронтон, люкарны нүүр, хонхор булан контуртаа орсон."""
    lo, hi, z0 = min(u for u, _ in line), max(u for u, _ in line), li * plan["storey"]
    doors, holes = [], []
    for kind, n, a, b, p, q, win in _ops(plan, side) if abs(FM.wall_at(plan, side, (lo + hi) / 2) - k) < 0.02 else ():
        if n != li or not lo < (a + b) / 2 < hi:
            continue
        p, q = p - BASE, q - BASE
        if win and win["geom"]["ring"]:
            holes.append([(a + u / 1000, p + v / 1000) for u, v in win["geom"]["line"]])
        elif p < z0 + 0.02:
            doors.append((max(a, lo + 0.02), min(b, hi - 0.02), q))
        else:
            holes.append([(a, p), (b, p), (b, q), (a, q)])
    out = []
    for p, q in zip(line, line[1:] + line[:1]):
        out.append(p)
        if abs(p[1] - z0) < 1e-6 and abs(q[1] - z0) < 1e-6:               # шалны шугам: хаалганы нүх
            fwd = q[0] > p[0]
            for a, b, h in sorted(doors, reverse=not fwd):
                a, b = (a, b) if fwd else (b, a)
                out += [(a, z0), (a, h), (b, h), (b, z0)]
    at = {"front": k, "back": plan["d"] - k, "left": k, "right": plan["w"] - k}[side]
    up = lambda pts: _poly(side, at, [(u, z + BASE) for u, z in pts])
    return f"JarvisSU.sheet(e, {up(out)}, [{', '.join(up(h) for h in holes)}], {INTO[side]}, {plan['wall']}, f_wall)"


def form_roof(plan):
    """Мансард, A-frame, Г, П дээвэр: налуу бүр, фронтон, люкарн, ховил."""
    s, t = FM.shell(plan), 0.1
    out = ["rf = ents.add_group\nrf.name = 'Дээвэр'\nre = rf.entities"]
    for part in s["parts"]:
        quads = ", ".join("[" + ", ".join(f"[{x:.3f}, {y:.3f}, {z + BASE + 0.03:.3f}]" for x, y, z in dict.fromkeys(tuple(v) for v in p)) + "]" for p in part if len({(round(x, 3), round(y, 3)) for x, y, _ in p}) >= 3)
        out.append(f"[{quads}].each {{ |q| re.add_face(q.map {{ |p| JarvisSU.pt(*p) }}) }}")
    out.append("rf.material = f_roof")
    for side, k, line in s["gables"]:
        at = {"front": k, "back": plan["d"] - k, "left": k, "right": plan["w"] - k}[side]
        out.append(f"JarvisSU.sheet(ents, {_poly(side, at, [(u, z + BASE) for u, z in line])}, [], {INTO[side]}, {t}, f_wall, 'Фронтон')")
    for q in s["dormers"]:
        side = q["side"]
        L = plan["d"] if side in ("front", "back") else plan["w"]
        at = (lambda r: r) if side in ("front", "left") else (lambda r: L - r)
        other, into = ("left", "1, 0") if side in ("front", "back") else ("front", "0, 1")
        for u in (q["a"], q["b"] - t):
            out.append(f"JarvisSU.sheet(ents, {_poly(other, u, [(at(r), z + BASE) for r, z in ((0.0, q['z0']), (0.0, q['z1']), (q['u'], q['z1']))])}, [], {into}, {t}, f_wall, 'Люкарны хажуу')")
        cap = [(-0.15, q["z1"]), (q["u"] + 0.1, q["z1"]), (q["u"] + 0.1, q["z1"] + 0.1), (-0.15, q["z1"] + 0.1)]
        out.append(f"JarvisSU.sheet(ents, {_poly(other, q['a'] - 0.1, [(at(r), z + BASE) for r, z in cap])}, [], {into}, {q['b'] - q['a'] + 0.2:.3f}, f_roof, 'Люкарны дээвэр')")
    return "\n".join(out)


def low_wall(plan, li, o, c, a, b, it, z, top):
    """Налуу таазтай давхрын дотор хана: дээд ирмэг нь налуугаар тайрагдана. z: шалны түвшин, top: хавтгай таазны өндөр шалнаас."""
    x_way = "left" in FM.slope_sides(plan, li)
    N, t = plan["w"] if x_way else plan["d"], plan["wall"]
    lim = lambda v: min(top, FM.clear(plan, li, max(0.0, min(v, N - v) - t)))
    if (o == "v") == x_way:                                   # карнизтай параллель
        h = lim(c)
        pts = [(a, 0), (b, 0), (b, h), (a, h)] if h > 0.2 else []
    else:
        k = t + FM.reach(plan, li, top)
        z_ = t + FM.reach(plan, li, 0.15)
        a, b = max(a, z_), min(b, N - z_)
        vs = sorted({a, b} | {v for v in (k, N - k) if a < v < b})
        pts = [(a, 0), (b, 0)] + [(v, lim(v)) for v in reversed(vs)] if b - a > 0.1 else []
    side, into = ("front", "0, 1") if o == "h" else ("left", "1, 0")
    return [f"JarvisSU.sheet(e, {_poly(side, c - it / 2, [(u, z + h) for u, h in pts])}, [], {into}, {it}, iwall)"] if pts else []


def basement(plan):
    """Зоорийн давхар: шал, гадна ба дотор хана, шат. Газрын түвшнээс доош."""
    q, t, P = FM.basement(plan), plan["wall"], F.PR.jarvis_plan
    W, D, h, it = plan["w"], plan["d"], q["storey"], 0.12
    z = BASE - h
    b = ["gb = ents.add_group\ngb.name = 'Зоорь'\ne = gb.entities", f"JarvisSU.box(e, 0, 0, {z - 0.2:.3f}, {W}, {D}, 0.2, slab, 'Зоорийн шал')"]
    for x, y, w, d in ((0, 0, W, t), (0, D - t, W, t), (0, t, t, D - 2 * t), (W - t, t, t, D - 2 * t)):
        b.append(f"JarvisSU.box(e, {x:.3f}, {y:.3f}, {z:.3f}, {w:.3f}, {d:.3f}, {-z:.3f}, wall, 'Зоорийн хана')")
    lines, gaps = P.interior_walls(q["levels"][0], W, D)
    dh = min(plan.get("door_h") or 2.1, h - 0.4)
    for o, c, a, bb in lines:
        holes = [(ga, gb) for go, gc, ga, gb in gaps if go == o and abs(gc - c) < 0.05]
        a, bb = max(a, t), min(bb, (W if o == "h" else D) - t)
        for pa, pb, z0 in [(*s, 0.0) for s in P._subtract(a, bb, holes)] + [(ga, gb, dh) for ga, gb in holes]:
            x, y, w, d = (pa, c - it / 2, pb - pa, it) if o == "h" else (c - it / 2, pa, it, pb - pa)
            b.append(f"JarvisSU.box(e, {x:.3f}, {y:.3f}, {z + z0:.3f}, {w:.3f}, {d:.3f}, {-z - z0:.3f}, iwall)")
    return "\n".join(b)


def _window(plan, side, a, z0, s):
    """Загвар сонгосон цонх: рам, хуваалт, нуман хүрээ, шил. Рамын материал нэртэй тул V-Ray, Enscape-д нэг дор солигдоно."""
    name = f"JARVIS Цонхны рам - {WN.rim_name(s)}" + (" (Metal)" if s["mat"] in ("steel", "alu") else "")
    out = [f"f_rim = model.materials[{_q(name)}] || JarvisSU.mat(model, {_q(name)}, {[int(s['hex'][k:k + 2], 16) for k in (0, 2, 4)]})"]
    m = lambda v: v / 1000
    for u0, v0, u1, v1 in s["geom"]["bars"]:
        d = 0.015 if min(u1 - u0, v1 - v0) < s["frame"] - 1 else 0.0      # хуваалт хүрээнээсээ бага зэрэг шигтгээтэй
        out += _box(plan, side, a + m(u0), a + m(u1), z0 + m(v0), z0 + m(v1), -0.15 + d, -0.07 - d, "rim", into="g")
    flat = side in ("front", "back")
    k = FM.wall_at(plan, side, a + m(s["geom"]["bars"][0][0]) + 0.05) if s["geom"]["bars"] else FM.wall_at(plan, side, a + 0.05)
    at = lambda v: {"front": k - v, "back": plan["d"] - k + v, "left": k - v, "right": plan["w"] - k + v}[side]
    into = {"front": "0, 1", "back": "0, -1", "left": "1, 0", "right": "-1, 0"}[side]
    poly = lambda pts, v: "[" + ", ".join(f"[{a + m(u):.3f}, {at(v):.3f}, {z0 + m(z):.3f}]" if flat else f"[{at(v):.3f}, {a + m(u):.3f}, {z0 + m(z):.3f}]" for u, z in pts) + "]"
    if s["geom"]["ring"]:
        arc = [q[0] for q in s["geom"]["ring"]] + [s["geom"]["ring"][-1][1]] + [s["geom"]["ring"][-1][2]] + [q[3] for q in reversed(s["geom"]["ring"])]
        out.append(f"JarvisSU.sheet(g, {poly(arc, -0.07)}, [], {into}, 0.08, f_rim)")
    if s["geom"]["case"]:                       # ханын хүрээлэл: контур, дотор нь цонхны хэлбэртэй нүх
        out.append(f"JarvisSU.sheet(g, {poly(WN.contour(s['geom']), 0.05)}, [{poly(s['geom']['line'], 0.05)}], {into}, 0.06, f_rim)")
    out.append(f"JarvisSU.sheet(g, {poly(s['geom']['glass'], -0.105)}, [], {into}, 0.01, f_glass)")
    return out


def openings(plan):
    """Хүрээ, хөндлөвч, шил, хаалга: ханын нүхэнд 8 см шигтгэсэн."""
    out = []
    for side in F.ORDER:
        for kind, li, a, b, z0, z1, win in _ops(plan, side):
            name = {"window": "Цонх", "door": "Гадна хаалга", "garage": "Гаражийн хаалга", "deck": "Шилэн хаалга"}[kind] + f", {li + 1}-р давхар"
            out.append(f"g = ents.add_group\ng.name = {_q(name)}\ng = g.entities")
            if win:
                out += _window(plan, side, a, z0, win)
                continue
            box = lambda *q: out.extend(_box(plan, side, *q, into="g"))
            f = 0.06
            for q in ((a, a + f, z0, z1), (b - f, b, z0, z1), (a + f, b - f, z1 - f, z1)) + (((a + f, b - f, z0, z0 + f),) if kind in ("window", "deck") else ()):
                box(*q, -0.15, -0.07, "frame")
            if kind in ("window", "deck"):
                n = F._sashes((b - a) * 1000)
                for k in range(1, n):
                    u = a + (b - a) * k / n
                    box(u - 0.025, u + 0.025, z0 + f, z1 - f, -0.14, -0.08, "frame")
                box(a + f, b - f, z0 + f, z1 - f, -0.115, -0.105, "glass")
            elif kind == "door":
                box(a + f, b - f, z0, z1 - f, -0.14, -0.09, "door")
                box(b - 0.19, b - 0.16, z0 + 0.8, z0 + 1.4, -0.09, -0.05, "frame")
            else:
                n = max(3, round((z1 - z0) / 0.5))
                for k in range(n):          # хэсэгчилсэн өргөдөг хаалга
                    h = (z1 - f - z0) / n
                    box(a + f, b - f, z0 + k * h + 0.01, z0 + (k + 1) * h, -0.14, -0.09, "door")
    return out


def _free(a, b, z0, z1, holes):
    """Тэгш өнцөгтөөс нүхнүүдийг хассан тэгш өнцөгтүүд."""
    rest = [(a, b, z0, z1)]
    for p, q, r, s in holes:
        new = []
        for a, b, z0, z1 in rest:
            if p >= b or q <= a or r >= z1 or s <= z0:
                new.append((a, b, z0, z1))
                continue
            lo, hi = max(a, p), min(b, q)
            new += [t for t in ((a, lo, z0, z1), (hi, b, z0, z1), (lo, hi, z0, r), (lo, hi, s, z1)) if t[1] - t[0] > 0.004 and t[3] - t[2] > 0.004]
        rest = new
    return rest


def cladding(plan):
    """Онцлох бүс, тууз, шилэн хэсэг. Модон өнгөлгөө нь босоо банзаар."""
    _, mats, _ = F.look(plan)
    wood, out = mats["accent"].startswith("wood"), []
    data = F.scene3d(plan)["zones"]
    for side in F.ORDER:
        holes = [h for _, _, a, b, p, q, win in _ops(plan, side) for h in (
            [(a + u / 1000, a + v / 1000, p, p + t / 1000) for u, v, t in win["geom"]["cuts"]] if win else [(a, b, p, q)])]
        zs = [(role, a, b, BASE + p, BASE + q) for s, role, a, p, b, q in data if s == side]
        panes = [z[1:] for z in zs if z[0] == "glass"]
        for role, a, b, p, q in zs:
            if role == "glass":
                out += _box(plan, side, a, b, p, q, 0, CLAD[role] - 0.01, "frame", "Шилэн хэсгийн ар тал") + _box(plan, side, a + 0.05, b - 0.05, p, q, CLAD[role] - 0.01, CLAD[role], "glass", "Өндөр шил")
                continue
            cut, t = holes + panes, CLAD[role]
            out.append(f"g = ents.add_group\ng.name = {_q(F.ROLE_MN[role] + ', ' + F.SIDE_MN[side] + ' тал')}\ng = g.entities")
            if role == "accent" and wood:
                for s in _free(a, b, p, q, cut):
                    out += _box(plan, side, *s, 0, t - 0.018, "accent", into="g")
                n = max(1, round((b - a) / 0.15))
                for k in range(n):
                    u = a + (b - a) * k / n
                    for s in _free(u + 0.006, u + (b - a) / n - 0.006, p, q, cut):
                        out += _box(plan, side, *s, t - 0.018, t, "accent", into="g")
            else:
                for s in _free(a, b, p, q, cut):
                    out += _box(plan, side, *s, 0, t, role, into="g")
    return out


def outside(plan):
    """Орох тавцан, гишгүүр, саравч, гаражийн налуу, террас, тагт."""
    out, dh, sh = [], plan.get("door_h") or 2.1, plan["storey"]
    decked = lambda li, side, c: any(q["li"] == li and q["side"] == side and q["pos"] <= c <= q["pos"] + q["width"] for q in plan.get("decks") or [])
    can, ct, co = F.CANOPY_UP / 1000, F.CANOPY_T / 1000, F.CANOPY_OUT / 1000
    gate, flags = F.portal(plan), F.look(plan)[2]
    if gate:
        out.append(f"JarvisSU.sheet(ents, {_poly('front', FM.wall_at(plan, 'front', gate['c']) - gate['out'], [(u, z + BASE) for u, z in gate['line']])}, [], {INTO['front']}, {gate['out']}, f_trim, 'Портал')")
        a, z0, b, z1 = gate["band"]
        out += _box(plan, "front", a, b, z0 + BASE, z1 + BASE, 0, 0.05, "frame", "Порталын тууз")
    for side, u, z in F.lanterns(plan):
        v = gate["out"] if gate and abs(abs(u - gate["c"]) - gate["half"]) < 0.4 else 0.0
        out += _box(plan, side, u - 0.08, u + 0.08, z + BASE - 0.04, z + BASE, v, v + 0.18, "frame", "Дэнлүү") + _box(plan, side, u - 0.055, u + 0.055, z + BASE, z + BASE + 0.26, v + 0.03, v + 0.15, "glass", "Дэнлүүний шил")
        out += _box(plan, side, u - 0.08, u + 0.08, z + BASE + 0.26, z + BASE + 0.32, v, v + 0.18, "frame", "Дэнлүү")
    for op in plan["levels"][0]["openings"]:
        c, side = op["pos"] + op["width"] / 2, op["side"]
        if op["type"] == "door" and not decked(0, side, c):
            out += _box(plan, side, c - 1.2, c + 1.2, 0, BASE, 0.3, 1.1, "plinth", "Орох тавцан")
            out += _box(plan, side, c - 1.2, c + 1.2, 0, BASE / 2, 1.1, 1.4, "plinth", "Гишгүүр")
            if not (gate and side == "front"):
                out += _box(plan, side, c - 1.3, c + 1.3, BASE + dh + can, BASE + dh + can + ct, 0.0, co, "frame", "Саравч")
        elif op["type"] == "garage":
            a, b, n = op["pos"] - 0.15, op["pos"] + op["width"] + 0.15, 10
            for k in range(n):
                out += _box(plan, side, a, b, 0, BASE * (1 - k / n), 0.3 + 2.7 * k / n, 0.3 + 2.7 * (k + 1) / n, "plinth", "Налуу зам")
    for q in plan.get("decks") or []:
        a, b, e, side, z = q["pos"], q["pos"] + q["width"], q["depth"], q["side"], BASE + q["li"] * sh
        if q["kind"] == "terrace":
            out += _box(plan, side, a, b, 0, z - 0.01, 0.3, e, "plinth", "Террас")
            out += _box(plan, side, a, b, z + dh + can, z + dh + can + 0.22, 0, e, "roof", "Террасын хучлага")
            n = max(1, round((b - a) / 3.5))
            for k in range(n + 1):
                u = a + 0.1 + (b - a - 0.35) * k / n
                out += _box(plan, side, u, u + 0.15, z - 0.01, z + dh + can, e - 0.25, e - 0.1, "frame", "Террасын багана")
        else:
            out += _box(plan, side, a, b, z - 0.22, z, 0.06, e, "roof", "Тагт")
            out += _box(plan, side, a + 0.03, b - 0.03, z - 0.24, z - 0.22, 0.06, e - 0.03, "accent", "Тагтны доод тал")
            if "bars" in flags:                       # босоо төмөр хашлага
                out += [r for u in F.rail_bars(a + 0.02, b - 0.02) for r in _box(plan, side, u - 0.008, u + 0.008, z + 0.08, z + 1.05, e - 0.04, e - 0.024, "frame", "Хашлага")]
                out += [r for u in (a + 0.02, b - 0.02) for v in F.rail_bars(0.1, e - 0.14) for r in _box(plan, side, u - 0.008, u + 0.008, z + 0.08, z + 1.05, v - 0.008, v + 0.008, "frame", "Хашлага")]
                for z0, z1 in ((z + 0.05, z + 0.08), (z + 1.05, z + 1.1)):
                    out += _box(plan, side, a, b, z0, z1, e - 0.05, e - 0.01, "frame", "Бариул") + _box(plan, side, a, a + 0.04, z0, z1, 0.06, e - 0.05, "frame", "Бариул") + _box(plan, side, b - 0.04, b, z0, z1, 0.06, e - 0.05, "frame", "Бариул")
                continue
            for u0, u1, v0, v1 in ((a, b, e - 0.04, e - 0.02), (a + 0.02, a + 0.04, 0.06, e - 0.04), (b - 0.04, b - 0.02, 0.06, e - 0.04)):
                out += _box(plan, side, u0, u1, z + 0.05, z + 1.05, v0, v1, "glass", "Шилэн хашлага")
                out += _box(plan, side, u0 - 0.01, u1 + 0.01, z + 1.05, z + 1.1, max(0.06, v0 - 0.01), v1 + 0.01, "frame", "Бариул")
    return out


def eaves(plan):
    """Цухуйсан хавтгай дээвэр: доод тал нь онцлох материалаар."""
    W, D, o, z = plan["w"], plan["d"], F.EAVE_OUT / 1000, BASE + plan["floors"] * plan["storey"]
    s = f"JarvisSU.box(ents, {-o}, {-o}, {z + 0.02:.3f}, {W + 2 * o:.3f}, {D + 2 * o:.3f}, {F.EAVE_T / 1000 - 0.02}, f_roof, 'Хавтгай дээвэр')"
    i = o - 0.05
    out = [s]
    for x, y, w, d in ((-i, -i, W + 2 * i, i), (-i, D, W + 2 * i, i), (-i, 0, i, D), (W, 0, i, D)):
        out.append(f"JarvisSU.box(ents, {x:.3f}, {y:.3f}, {z:.3f}, {w:.3f}, {d:.3f}, 0.02, f_accent, 'Дээврийн доод тал')")
    return "\n".join(out)
