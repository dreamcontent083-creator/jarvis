"""JARVIS: SketchUp-ийн 3D загварын гадна тал. Фасадын зураг, рендертэй ижил бүсчлэл, материалаар (jarvis_facade) ханын
жинхэнэ нүх, хүрээтэй шил, өнгөлгөө, террас, тагт, саравч, цухуйсан дээврийг зурах Ruby мөрүүд. Хэмжээ метрээр.

Материал бүр нэртэй ("JARVIS Онцлох хэсэг - Бор термо модон өнгөлгөө"), тусдаа group дээр тул V-Ray, Enscape-ийн материалаар нэг дор солиход бэлэн.
"""
import re

import jarvis_facade as F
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
    W, D = plan["w"], plan["d"]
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
    W, D, t, sh = plan["w"], plan["d"], plan["wall"], plan["storey"]
    z0, z1 = BASE + li * sh, BASE + (li + 1) * sh
    a0, a1 = (0.0, W) if side in ("front", "back") else (t, D - t)      # булан давхцахгүй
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


def _window(plan, side, a, z0, s):
    """Загвар сонгосон цонх: рам, хуваалт, нуман хүрээ, шил. Рамын материал нэртэй тул V-Ray, Enscape-д нэг дор солигдоно."""
    name = f"JARVIS Цонхны рам - {WN.rim_name(s)}" + (" (Metal)" if s["mat"] in ("steel", "alu") else "")
    out = [f"f_rim = model.materials[{_q(name)}] || JarvisSU.mat(model, {_q(name)}, {[int(s['hex'][k:k + 2], 16) for k in (0, 2, 4)]})"]
    m = lambda v: v / 1000
    for u0, v0, u1, v1 in s["geom"]["bars"]:
        d = 0.015 if min(u1 - u0, v1 - v0) < s["frame"] - 1 else 0.0      # хуваалт хүрээнээсээ бага зэрэг шигтгээтэй
        out += _box(plan, side, a + m(u0), a + m(u1), z0 + m(v0), z0 + m(v1), -0.15 + d, -0.07 - d, "rim", into="g")
    flat = side in ("front", "back")
    at = lambda v: {"front": -v, "back": plan["d"] + v, "left": -v, "right": plan["w"] + v}[side]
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
    for op in plan["levels"][0]["openings"]:
        c, side = op["pos"] + op["width"] / 2, op["side"]
        if op["type"] == "door" and not decked(0, side, c):
            out += _box(plan, side, c - 1.2, c + 1.2, 0, BASE, 0.3, 1.1, "plinth", "Орох тавцан")
            out += _box(plan, side, c - 1.2, c + 1.2, 0, BASE / 2, 1.1, 1.4, "plinth", "Гишгүүр")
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
