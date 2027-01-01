"""JARVIS: дэлгүүрийн гэрэлт самбар Blender дотор: арын гэрэлтэй 3D үсэг, зурагт гэрэлт хайрцаг, гудамжны нүүр хаягтайгаа.

jarvis_shop3d.py дуудна. S["sign"] = {"name", "font", "side"} (jarvis_shopsign.scene), S["screens"]["poster0"...] = хайрцагны зураг.
"""
import itertools
import math
import os
import random

import jarvis_archviz as A
import jarvis_nature as NA

G = {}
_font = {}
NEXT = itertools.count()


def use(ns):
    G.update(ns)


def _text(name, x, z, size, extrude=0.0, bevel=0.0, offset=0.0, space=1.06):
    import bpy
    c = bpy.data.curves.new("sign", "FONT")
    p = (G["S"].get("sign") or {}).get("font")
    if p not in _font:
        try:
            _font[p] = bpy.data.fonts.load(p) if p and os.path.exists(p) else None
        except RuntimeError:
            _font[p] = None
    if _font[p]:
        c.font = _font[p]
    c.body, c.size, c.extrude, c.bevel_depth, c.offset, c.space_character = name, size, extrude, bevel, offset, space
    c.align_x, c.align_y, c.resolution_u = "CENTER", "CENTER", 6
    ob = bpy.data.objects.new("sign", c)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _bright(k, e):
    """Гэрэл нь орчноо гийгүүлдэг гадаргуу (mat()-ийн glow нь зөвхөн харагдана)."""
    m = G["make"](f"glow:{k}-{e}")
    return m


def letters(name, T, u, v, z, wide, tall, face=3500, side="powder:1B1B1C", halo=3000, deep=0.03, gap=0.03, power=1.0):
    """Гэрэлт 3D үсэг: нүүр нь сүүн шил, ирмэг нь металл, ард нь хананд туссан гэрэл. (u, v, z) = төв, v нь ханын гадаргуу."""
    import bpy
    from mathutils import Matrix, Vector
    o = Vector(T(0, 0, 0))
    n = (Vector(T(0, 1, 0)) - o).normalized()
    zz = Vector((0, 0, 1))
    x = zz.cross(n)
    probe = _text(name, x, z, 1.0)
    bpy.context.view_layer.update()
    w, h = max(probe.dimensions.x, 0.01), max(probe.dimensions.y, 0.01)
    bpy.data.objects.remove(probe)
    size = min(wide / w, tall / h)

    def put(ob, off, m):
        p = Vector(T(u, v, z)) + n * off
        ob.matrix_world = Matrix([[x[i], zz[i], n[i], p[i]] for i in range(3)] + [[0, 0, 0, 1]])
        ob.data.materials.append(m)
        return ob
    put(_text(name, x, z, size, deep / 2), gap + deep / 2, G["mat"](side))
    put(_text(name, x, z, size, 0.0, 0.0, -size * 0.006), gap + deep + 0.0012, _bright(face, 9.0))
    if halo:                                              # арын туяа: үсгийн араас хана руу
        ob = put(_text(name, x, z, size, 0.0, 0.0, size * 0.004), gap * 0.55, _bright(halo, 14.0))
        ob.visible_camera = False
        k = max(2, int(size * w / 0.4))
        for i in range(k):
            a = -size * w / 2 + size * w * (i + 0.5) / k
            q = Vector(T(u, v, z)) + x * a + n * (gap + 0.05)
            G["lamp"]("AREA", tuple(q), 1.1 * power * size * w / k, halo, aim=tuple(-n), shape="RECTANGLE", size=size * w / k, size_y=size * h * 0.8)
    return size * w, size * h


def lightbox(T, L, D, H, z0=0.0, image=None):
    """LED гэрэлт хайрцаг: нарийн хөнгөн цагаан хүрээ, даавуун зураг нь жигд гэрэлтэнэ. Хоёр талдаа хар завсартай."""
    box, m = G["box"], "powder:1D1D1E" if G["P"]["metal"] < "A0" else "metal:B9B6AF"
    a = 0.02
    f = 0.028
    box("powder:EDEBE6", a + f, 0.0, z0 + 0.04, L - a - f, D - 0.012, z0 + H - 0.04, T, 0.0)
    for u0, u1, za, zb in ((a, a + f, z0 + 0.02, z0 + H - 0.02), (L - a - f, L - a, z0 + 0.02, z0 + H - 0.02), (a, L - a, z0 + 0.02, z0 + 0.02 + f), (a, L - a, z0 + H - 0.02 - f, z0 + H - 0.02)):
        box(m, u0, 0.0, za, u1, D, zb, T, 0.002)
    u0, u1, za, zb = a + f, L - a - f, z0 + 0.02 + f, z0 + H - 0.02 - f
    keys = sorted(k for k in (G["S"].get("screens") or {}) if k.startswith("poster"))
    v = D - 0.006
    if keys or image:
        k = image or keys[next(NEXT) % len(keys)]
        o, n = T(0, 0, 0), T(0, 1, 0)
        r = T(1, 0, 0)
        flip = (n[0] - o[0]) * (r[1] - o[1]) - (n[1] - o[1]) * (r[0] - o[0]) < 0      # u нь үзэгчийн баруун тийш эсвэл зүүн тийш
        q = 1000 / 2160                                  # зургийг сунгахгүй, хайрцагт тааруулж тайрна
        want = (u1 - u0) / (zb - za)
        cu, cz = (min(1.0, want / q), min(1.0, q / want))
        s0, s1, t0, t1 = (1 - cu) / 2, (1 + cu) / 2, 0.0, 1.0
        if cz < 1:
            t0, t1 = (1 - cz) / 2, (1 + cz) / 2
        uv = [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]
        if flip:
            uv = [uv[1], uv[0], uv[3], uv[2]]
        G["poly"]("image:" + k, [T(u0, v, za), T(u1, v, za), T(u1, v, zb), T(u0, v, zb)], uv)
    else:
        G["poly"]("glow:4000-6", [T(u0, v, za), T(u1, v, za), T(u1, v, zb), T(u0, v, zb)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    c, n = T(L / 2, D + 0.02, (za + zb) / 2), T(L / 2, 1.0, 0)
    o = T(L / 2, 0.0, 0)
    G["lamp"]("AREA", c, 5.5 * (u1 - u0) * (zb - za), 4000, aim=(n[0] - o[0], n[1] - o[1], 0), shape="RECTANGLE", size=u1 - u0, size_y=zb - za)


def behind_desk(T, L, D, H):
    """Кассын ард: тавиурын дээд талын хананд нэрийн гэрэлт үсэг; тааз намхан бол тавиурын дээд хөндлөвч дээр."""
    s = G["S"].get("sign")
    if not s:
        return
    room = G["S"]["ceil"] - H
    if room >= 0.4:
        letters(s["name"], T, L / 2, 0.075, H + min(room * 0.5, 0.42), min(L * 1.15, 2.4), min(0.24, room * 0.45), halo=3000, power=3.0)
    else:
        letters(s["name"], T, L / 2, D, H - 0.09, L * 0.7, 0.085, halo=None, deep=0.012, gap=0.004)


# ---------------------------------------------------------------- гудамж
def street():
    """Дэлгүүрийн нүүр: хаягны самбар, 3D үсэг, хажуугийн гэрэлт хайрцаг, фасадны өнгөлгөө, явган зам. Зөвхөн гудамжны зураг авах үед."""
    S, box = G["S"], G["box"]
    s = S["sign"]
    W, D = S["size"]
    side, h = s["side"], S["h"]
    L = W if side in ("front", "back") else D
    T = {"front": lambda u, v, z: (u, -v, z), "back": lambda u, v, z: (W - u, D + v, z), "left": lambda u, v, z: (-v, D - u, z), "right": lambda u, v, z: (W + v, u, z)}[side]
    span = {"front": lambda b: (b[0], b[3]), "back": lambda b: (W - b[3], W - b[0]), "left": lambda b: (D - b[4], D - b[1]), "right": lambda b: (b[1], b[4])}[side]
    holes = sorted([(*span(w["box"]), w["box"][2], w["box"][5]) for w in S["windows"] if w["side"] == side] + [(*span(d["box"]), d["box"][2], d["box"][5]) for d in S["doors"] if d["side"] == side and d.get("ext")])
    top = max([q[3] for q in holes] or [2.6])
    clad, trim = "cement:" + "6E6A64", "powder:1C1C1D"
    # өнгөлгөө: нүхнүүдийн хооронд, дээр, доор
    for r in G["minus"]((0.0, 0.0, L, top + 0.02), [(a, z0, b, z1) for a, b, z0, z1 in holes]):
        box(clad, r[0], 0.0, r[1], r[2], 0.03, r[3], T, 0.0)
    for a, b, z0, z1 in holes:                             # нүхний хар хүрээлэл
        for q in ((a - 0.05, a, z0, z1 + 0.05), (b, b + 0.05, z0, z1 + 0.05), (a, b, z1, z1 + 0.05)):
            box(trim, q[0], 0.0, q[2], q[1], 0.06, q[3], T, 0.002)
    fz, fh = top + 0.06, max(0.8, h + 0.35 - top)
    box(trim, 0.0, 0.0, fz, L, 0.16, fz + fh, T, 0.004, along="u")                       # хаягны самбар
    box("metal:8A6A4A", 0.0, 0.16, fz + 0.012, L, 0.166, fz + 0.03, T, 0.0, along="u")
    box("metal:8A6A4A", 0.0, 0.16, fz + fh - 0.03, L, 0.166, fz + fh - 0.012, T, 0.0, along="u")
    letters(s["name"], T, L / 2, 0.16, fz + fh * 0.5, min(L * 0.62, 6.5), min(0.46, fh * 0.52), face=4000, halo=3000, deep=0.05, gap=0.045, power=3.0)
    box("glow:3000-9", 0.05, 0.11, fz - 0.006, L - 0.05, 0.13, fz, T)                    # самбарын доорх шугаман гэрэл
    n = max(3, int(L / 1.2))
    for i in range(n):
        G["lamp"]("AREA", T(L * (i + 0.5) / n, 0.13, fz - 0.02), 7.0, 3000, aim=(0, 0, -1), shape="RECTANGLE", size=1.0, size_y=0.05)
    # дээврийн захын хана, хажуу хана: тэнгэр, мод ард нь харагдана
    up, deep = fz + fh, D if side in ("front", "back") else W
    box(clad, -0.06, -0.3, up, L + 0.06, 0.0, up + 0.55, T)
    box(trim, -0.1, -0.34, up + 0.55, L + 0.1, 0.05, up + 0.6, T, 0.004, along="u")
    for x0, x1 in ((-0.06, 0.0), (L, L + 0.06)):
        box(clad, x0, -deep, -0.1, x1, 0.03, up + 0.55, T)
    # гэрэлт дугуй хаяг: явган хүнд хажуугаас харагдана
    gaps = [r for r in zip([0.0] + [q[1] for q in holes], [q[0] for q in holes] + [L]) if r[1] - r[0] > 0.35]
    if gaps:
        a, b = max(gaps, key=lambda r: (min(r[1] - r[0], 1.6), -abs((r[0] + r[1]) / 2 - L / 2)))
        c = (a + b) / 2
        if b - a > 0.95:                                  # хананд зурагт хайрцаг
            w = min(b - a - 0.25, 1.05)
            lightbox(lambda u, v, z: T(c - w / 2 + u, 0.03 + v, z), w, 0.1, min(2.05, top - 0.5), 0.35)
    # явган зам, хашлага, чийгтэй зам
    m = "bigtile:8F8B84"
    x0, x1 = -30.0, L + 30.0
    p = [T(x0, 0.0, -0.02), T(x1, 0.0, -0.02), T(x1, 3.6, -0.02), T(x0, 3.6, -0.02)]
    G["poly"](m, p, [(q[0], q[1]) for q in p])
    box("cement:A09B92", x0, 3.6, -0.12, x1, 3.75, -0.015, T, 0.006)
    road = "cement:3A3A3D"
    p = [T(x0, 3.75, -0.12), T(x1, 3.75, -0.12), T(x1, 16, -0.12), T(x0, 16, -0.12)]
    G["poly"](road, p, [(q[0], q[1]) for q in p])
    A.damp(G["mat"](road), 0.6, 0.1)
    greens(L, deep, T)
    for a, b, z0, z1 in holes:                             # хаалганы хоёр талд ургамал
        if b - a < 2.0 and z0 < 0.1 and z1 < 2.6:
            for u in (a - 0.42, b + 0.42):
                if all(not (q[0] - 0.05 < u < q[1] + 0.05) for q in holes) and "herb" in G:
                    q = [(0.17, 0.0), (0.2, 0.45), (0.17, 0.45)]
                    G["turned"]("satin:2A2A2B", q, (u, 0.36), T, 32)
                    G["herb"](T, u, 0.36, 0.43, 2.6)
            break


def greens(L, deep, T):
    """Дэлгүүрийн хоёр тал, ар талын ногоо: мод, бут, сүглэгэр өвс, модны доорх дулаан гэрэл."""
    rnd = random.Random(11)
    leaf = NA.plant_mat("Навч", (0.032, 0.07, 0.012), (0.2, 0.29, 0.05), 0.42)
    hedge = NA.plant_mat("Бутны навч", (0.016, 0.04, 0.01), (0.1, 0.17, 0.045), 0.25)
    reed = NA.plant_mat("Сүгт өвс", (0.1, 0.13, 0.035), (0.34, 0.33, 0.14), 0.35)
    plume = NA.plant_mat("Өвсний түрүү", (0.45, 0.34, 0.22), (0.72, 0.6, 0.44), 0.4)
    bark = G["mat"]("cement:5A4C40")
    tree = lambda u, v, s: NA.put(NA.leafy(rnd.randrange(3), 6.0, bark, leaf), *T(u, v, -0.05), rnd.uniform(0, 6.3), s)
    for q in (-1, 1):
        edge = 0.0 if q < 0 else L
        bed = lambda d: edge + q * d
        G["box"]("cement:4A4744", bed(0.5), 0.15, -0.1, bed(9.0), 1.25, 0.32, T, 0.01)          # өндөрлөсөн мөөрөн
        for i in range(15):
            u, v = bed(0.8 + i * 0.55), rnd.uniform(0.45, 0.95)
            me = NA.tuft(rnd.randrange(2), reed, plume) if i % 3 == 1 else NA.shrub(rnd.randrange(3), hedge)
            NA.put(me, *T(u, v, 0.3), rnd.uniform(0, 6.3), rnd.uniform(0.65, 0.9))
        for d in (2.2, 6.0):
            tree(bed(d), 0.7, rnd.uniform(0.85, 1.0))
            G["lamp"]("SPOT", T(bed(d - 0.5), 1.15, 0.4), 55.0, 2700, aim=(T(0, 0, 0)[0] - T(0, 0.3, 0)[0], T(0, 0, 0)[1] - T(0, 0.3, 0)[1], 1), spot_size=1.5, spot_blend=0.9, shadow_soft_size=0.05)
    for i in range(int((L + 24) / 3.4)):                   # арын модод
        tree(-12 + i * 3.4 + rnd.uniform(-0.8, 0.8), -deep - rnd.uniform(3.5, 8.0), rnd.uniform(1.1, 1.6))


SKY = {}


def dusk(on):
    """Гудамжны зургийг бүрэнхийд авна: нар жаргаж, үүл ягаарсан тэнгэр. Дараа нь буцаана."""
    import bpy
    S, wd = G["S"], bpy.context.scene.world
    nt = wd.node_tree
    out = nt.nodes.get("World Output")
    if on:
        SKY.update(ev=S["evening"], src=out.inputs[0].links[0].from_socket, sun=[(o, o.data.energy) for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"])
        n, l = nt.nodes.new, nt.links.new
        tc, xyz, ramp, bg = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeValToRGB"), n("ShaderNodeBackground")
        l(tc.outputs["Generated"], xyz.inputs[0])
        l(xyz.outputs[2], ramp.inputs[0])
        el = ramp.color_ramp.elements
        el[0].position, el[1].position = 0.0, 0.75
        el[0].color, el[1].color = (0.95, 0.52, 0.30, 1), (0.10, 0.12, 0.17, 1)
        el.new(0.16).color = (0.56, 0.38, 0.33, 1)
        el.new(0.36).color = (0.24, 0.23, 0.27, 1)
        l(NA.clouds(nt, ramp.outputs[0], (1.5, 0.62, 0.3), (0.62, 0.33, 0.27), (0.10, 0.09, 0.12), 0.85), bg.inputs[0])
        bg.inputs[1].default_value = 0.26
        l(bg.outputs[0], out.inputs[0])
        for o, _ in SKY["sun"]:
            o.data.energy = 0.0
        S["evening"] = True
    elif SKY:
        nt.links.new(SKY["src"], out.inputs[0])
        S["evening"] = SKY["ev"]
        for o, e in SKY["sun"]:
            o.data.energy = e
        SKY.clear()
