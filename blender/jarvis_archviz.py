"""JARVIS архитектурын рендер (Blender + Cycles). JARVIS-ийн байшингийн планаас (jarvis_plan JSON) барилгыг
бодит материал, тэнгэр, нар, шил, газар, мод, бутаар бүрдүүлж, босоо шугам нь шулуун (2 цэгийн перспектив)
архитектурын камераар рендерлэнэ. Гаднаас ирсэн код биш: туршсан, тогтмол загвар.

Ажиллуулах:  blender -b -P jarvis_archviz.py -- plan.json out.png [day|evening|winter] [preview|final] [front|corner]
"""
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jarvis_nature as NA                                  # noqa: E402

BASE = 0.3      # суурийн өндөр
SILL, WIN_H = 0.9, 1.5
OVER = 0.5      # дээврийн цухуйлт
DOOR_H = 2.1

# clouds: (хаяаны, оройн үүлний өнгө, доод сүүдэр, бүрхэц) тэнгэрийн нэгжээр; facade: фасадын чиглүүлэгчийн хүч, Вт
PRESETS = {
    "day": {"sun_elev": 32, "sun_rot": 215, "sun_strength": 6.2, "sun_color": (1.0, 0.87, 0.68), "sky": 0.8, "interior": 14.0, "facade": 0.0, "snow": False, "exposure": 0.1,
            "clouds": ((7.5, 7.2, 6.8), (10.5, 10.4, 10.2), (4.2, 4.6, 5.2), 0.85)},
    "evening": {"sun_elev": 1.2, "sun_rot": 250, "sun_strength": 0.5, "sun_color": (1.0, 0.55, 0.3), "sky": 1.0, "interior": 11.0, "facade": 60.0, "snow": False, "exposure": 1.85,
                "clouds": ((2.1, 0.72, 0.3), (0.8, 0.45, 0.46), (0.13, 0.17, 0.32), 0.9)},
    "winter": {"sun_elev": 14, "sun_rot": 205, "sun_strength": 3.4, "sun_color": (1.0, 0.86, 0.7), "sky": 0.9, "interior": 22.0, "facade": 0.0, "snow": True, "exposure": -0.5,
               "clouds": ((3.6, 3.4, 3.3), (4.2, 4.2, 4.3), (2.2, 2.4, 2.8), 0.55)},
}


# ---------------------------------------------------------------- туслах
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    NA.clear()


def mat(name, color, rough=0.5, metal=0.0, transmission=0.0, ior=1.45, emission=None, bump=0.0, noise_var=0.0,
        alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["IOR"].default_value = ior
    if transmission:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission[0], 1)
        bsdf.inputs["Emission Strength"].default_value = emission[1]
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
    if noise_var or bump:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 18.0
        tex.inputs["Detail"].default_value = 8.0
        if noise_var:
            ramp = nt.nodes.new("ShaderNodeMixRGB")
            ramp.blend_type = "MULTIPLY"
            ramp.inputs["Fac"].default_value = noise_var
            ramp.inputs["Color1"].default_value = (*color, 1)
            nt.links.new(tex.outputs["Fac"], ramp.inputs["Color2"])
            mix = nt.nodes.new("ShaderNodeMixRGB")
            mix.inputs["Fac"].default_value = 0.5
            mix.inputs["Color1"].default_value = (*color, 1)
            nt.links.new(ramp.outputs["Color"], mix.inputs["Color2"])
            nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
        if bump:
            b = nt.nodes.new("ShaderNodeBump")
            b.inputs["Strength"].default_value = bump
            nt.links.new(tex.outputs["Fac"], b.inputs["Height"])
            nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def box(name, x, y, z, w, d, h, material, coll=None):
    if w <= 0.001 or d <= 0.001 or h <= 0.001:
        return None
    me = bpy.data.meshes.new(name)
    v = [(x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z),
         (x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def mesh(name, verts, faces, material, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(material)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def sphere(name, loc, r, material, sub=3, squash=1.0, seed=0, displace=0.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale.z = squash
    ob.data.materials.append(material)
    for p in ob.data.polygons:
        p.use_smooth = True
    if displace:
        tex = bpy.data.textures.new(name + "_n", "CLOUDS")
        tex.noise_scale = 0.35
        m = ob.modifiers.new("disp", "DISPLACE")
        m.texture = tex
        m.strength = displace
        m.mid_level = 0.5
        tex.noise_basis = "BLENDER_ORIGINAL"
        ob.location.x += seed * 0.0
    return ob


def cylinder(name, loc, r, h, material, verts=10):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(loc[0], loc[1], loc[2] + h / 2))
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(material)
    return ob


# ---------------------------------------------------------------- барилга
def texture(m, kind, color):
    """Ханын өнгөлгөөний зураас: тоосго, чулуу, хавтан. Ханын дагуух (x+y) ба өндрийн (z) координатаар, бодит хэмжээгээр."""
    size = {"brick": (0.25, 0.075, 0.010, 0.5), "stone": (0.6, 0.3, 0.008, 0.5), "panel": (2.4, 0.6, 0.012, 0.5)}.get(kind)
    if not size:
        return
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    pos, sep = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
    add, com = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(pos.outputs["Position"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], add.inputs[0]), nt.links.new(sep.outputs["Y"], add.inputs[1])
    nt.links.new(add.outputs[0], com.inputs["X"]), nt.links.new(sep.outputs["Z"], com.inputs["Y"])
    b = nt.nodes.new("ShaderNodeTexBrick")
    b.offset = size[3]
    b.inputs["Scale"].default_value = 1.0
    b.inputs["Brick Width"].default_value, b.inputs["Row Height"].default_value = size[0], size[1]
    b.inputs["Mortar Size"].default_value = size[2]
    k = 0.82 if kind == "brick" else 0.94
    b.inputs["Color1"].default_value = (*color, 1)
    b.inputs["Color2"].default_value = (*[c * k for c in color], 1)
    b.inputs["Mortar"].default_value = (*([c * 0.35 for c in color] if kind == "panel" else [0.45, 0.43, 0.40]), 1)
    nt.links.new(com.outputs[0], b.inputs["Vector"])
    nt.links.new(b.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value, bump.invert = 0.5, 0.01, True
    nt.links.new(b.outputs["Fac"], bump.inputs["Height"]), nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def recess(plan, side, u):
    """Г, П хэлбэрийн хонхор хашаанд хана гадна хүрээнээс хэдэн метр дотогш вэ."""
    segs = ((plan.get("ext") or {}).get("form") or {}).get("segs") or {}
    return next((k for a, b, k in segs.get(side, []) if a - 0.01 <= u <= b + 0.01), 0.0)


def face_box(name, plan, side, a, b, z0, z1, out0, out1, material):
    """Ханын гадна нүүрнээс out0..out1 зайд гадагш байрлах хайрцаг. a, b: планы дагуух координат (урд/ар: x, зүүн/баруун: y)."""
    w, d = plan["w"], plan["d"]
    r = recess(plan, side, (a + b) / 2)
    out0, out1 = out0 - r, out1 - r
    if side == "front":
        return box(name, a, -out1, z0, b - a, out1 - out0, z1 - z0, material)
    if side == "back":
        return box(name, a, d + out0, z0, b - a, out1 - out0, z1 - z0, material)
    if side == "left":
        return box(name, -out1, a, z0, out1 - out0, b - a, z1 - z0, material)
    return box(name, w + out0, a, z0, out1 - out0, b - a, z1 - z0, material)


def holes_of(plan, side):
    """Тухайн талын нүхнүүд: [(a, b, z0, z1)] (z нь 1-р давхрын шалнаас)."""
    out = []
    for i, lv in enumerate(plan["levels"]):
        for o in lv["openings"]:
            if o["side"] == side:
                g = o.get("look")
                if g:
                    z = i * plan["storey"] + g["sill"]
                    out += [(o["pos"] + a, o["pos"] + b, z, z + h) for a, b, h in g["cuts"]]
                    continue
                z = i * plan["storey"] + (SILL if o["type"] == "window" else 0.0)
                h = WIN_H if o["type"] == "window" else o.get("height") or 2.2 if o["type"] == "garage" else plan.get("door_h") or DOOR_H
                out.append((o["pos"], o["pos"] + o["width"], z, z + h))
    return out


def cladding(plan, M, ext):
    """Фасадын зурагтай ижил онцлох бүс, тууз, цонхны хүрээлэл (jarvis_facade.scene3d)."""
    for side, role, a, z0, b, z1 in ext["zones"]:
        holes = [h for h in holes_of(plan, side) if h[0] < b and h[1] > a and h[2] < z1 and h[3] > z0]
        out = 0.05 if role == "accent" else 0.07
        if role == "accent" and ext["mats"][role]["tex"] == "batten":
            n = max(1, round((b - a) / 0.145))
            cols = [(a + (b - a) * k / n + 0.006, a + (b - a) * (k + 1) / n - 0.006) for k in range(n)]
            thin = sorted({v for h in holes if h[1] - h[0] < 0.25 for v in h[:2]})      # нуман цонхны зүсмэлээр банзыг тайрна
            cols = [c for p, q in cols for v in [[p] + [x for x in thin if p + 0.001 < x < q - 0.001] + [q]] for c in zip(v, v[1:])]
        else:
            xs = sorted({a, b} | {min(max(v, a), b) for h in holes for v in h[:2]})
            cols = list(zip(xs, xs[1:]))
        for p, q in cols:
            cur = z0
            for h in sorted((h for h in holes if h[0] < q - 0.002 and h[1] > p + 0.002), key=lambda h: h[2]):
                if h[2] > cur:
                    face_box("Өнгөлгөө", plan, side, p, q, BASE + cur, BASE + h[2], 0.0, out, M["glaze" if role == "glass" else role])
                cur = max(cur, h[3])
            if z1 > cur:
                face_box("Өнгөлгөө", plan, side, p, q, BASE + cur, BASE + z1, 0.0, out, M["glaze" if role == "glass" else role])


def seam(p, q, material, r=0.018, up=0.05):
    """Дээврийн нугалаас: p-ээс q хүртэл нарийн хавирга."""
    along_x = abs(p[1] - q[1]) > abs(p[0] - q[0])       # хавирга y дагуу бол өргөн нь x-ээр
    dx, dy = (r, 0) if along_x else (0, r)
    v = [(c[0] + s * dx, c[1] + s * dy, c[2] + z) for c in (p, q) for s, z in ((-1, 0), (1, 0), (1, up), (-1, up))]
    mesh("Нугалаас", v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], material)


def rims(g):
    """Цонхны рамын материал: металл, хуванцар эсвэл мод."""
    name = "Цонхны рам " + g["hex"] + g["mat"]
    c = [(int(g["hex"][k:k + 2], 16) / 255) ** 2.2 for k in (0, 2, 4)]
    return bpy.data.materials.get(name) or mat(name, c, 0.55 if g["wood"] else 0.35 if g["mat"] == "pvc" else 0.42, 0.0 if g["wood"] or g["mat"] == "pvc" else 0.35)


def wall_with_openings(name, side, w, d, t, z, h, openings, M, door_h=DOOR_H, back=None):
    """Гадна хана: нүхний хоорондох хэсэг + цонхны доод/дээд хэсэг. Нүхэнд шил, хүрээ, хаалга. back(u): өгвөл хана нь тусдаа (form_walls), зөвхөн нүхний хийцийг u цэгийн
    ханын байрлалд тавина."""
    length = w if side in ("front", "back") else d
    ops = sorted([o for o in openings if o["side"] == side], key=lambda o: o["pos"])
    cuts, cur = [], 0.0
    for o in ops:
        a, b = max(0.0, o["pos"]), min(length, o["pos"] + o["width"])
        if b - a < 0.3 or a < cur:
            continue
        cuts.append((a, b, o))
        cur = b

    def piece(a, b, z0, hh, material, depth=t, inset=0.0):
        if back:
            if material is M["wall"]:
                return
            inset += back((a + b) / 2)
        if side in ("left", "right") and material is M["wall"]:
            a, b = max(a, t), min(b, length - t)  # хажуу хана урд/ар ханын хооронд (давхцсан гадаргуу хар болдог)
        if b - a <= 0.001 or hh <= 0.001:
            return
        if side == "front":
            box(name, a, inset, z0, b - a, depth, hh, material)
        elif side == "back":
            box(name, a, d - inset - depth, z0, b - a, depth, hh, material)
        elif side == "left":
            box(name, inset, a, z0, depth, b - a, hh, material)
        else:
            box(name, w - inset - depth, a, z0, depth, b - a, hh, material)

    cur = 0.0
    for a, b, o in cuts:
        piece(cur, a, z, h, M["wall"])
        if o["type"] == "door":
            top = z + door_h
            piece(a, b, top, z + h - top, M["wall"])
            piece(a, b, z, door_h, M["glass" if o.get("glass") else "door"], depth=0.06, inset=t * 0.45)
            piece(a - 0.06, a, z, door_h + 0.06, M["frame"], depth=t * 0.6, inset=t * 0.2)
            piece(b, b + 0.06, z, door_h + 0.06, M["frame"], depth=t * 0.6, inset=t * 0.2)
            if b - a > 1.4 and not o.get("glass"):        # хос хаалга: дундын зааг, шилэн оруулга, хоёр бариул
                c = (a + b) / 2
                piece(c - 0.012, c + 0.012, z, door_h, M["frame"], depth=0.02, inset=t * 0.45 - 0.015)
                for p, q in ((a + 0.14, c - 0.2), (c + 0.2, b - 0.14)):
                    piece(p, q, z + 0.95, door_h - 1.15, M["glass"], depth=0.015, inset=t * 0.45 - 0.012)
                    piece(p - 0.02, q + 0.02, z + 0.2, 0.55, M["frame"], depth=0.015, inset=t * 0.45 - 0.012)
                for s in (-1, 1):
                    piece(c + s * 0.09 - 0.014, c + s * 0.09 + 0.014, z + 0.8, 0.6, M.get("brass", M["frame"]), depth=0.04, inset=t * 0.45 - 0.055)
            else:
                piece(b - 0.17, b - 0.14, z + 0.85, 0.4, M["frame"], depth=0.04, inset=t * 0.45 - 0.05)
        elif o["type"] == "garage":
            gh = o.get("height") or 2.2
            piece(a, b, z + gh, h - gh, M["wall"])
            rows = max(4, round(gh / 0.5))
            for k in range(rows):        # секц хаалга
                piece(a, b, z + gh * k / rows, gh / rows - 0.012, M["door"], depth=0.05, inset=t * 0.4)
            piece(a, b, z, gh, M["frame"], depth=0.03, inset=t * 0.4 + 0.05)
        elif o.get("look"):            # загвар сонгосон цонх: рам, хуваалт, нуман орой (jarvis_window.scene)
            g = o["look"]
            rec = back((a + b) / 2) if back else 0.0
            bot, rim, u0, on = z + g["sill"], rims(g), o["pos"], lambda u, v, k, side=side, r=rec: {
                "front": (u, r + k, v), "back": (u, d - r - k, v), "left": (r + k, u, v), "right": (w - r - k, u, v)}[side]
            piece(a, b, z, g["sill"], M["wall"])
            for p, q, hh in g["cuts"]:
                piece(u0 + p, u0 + q, bot + hh, z + h - bot - hh, M["wall"])
            for p, y, q, v in g["bars"]:
                k = 0.0 if min(q - p, v - y) > 0.055 else 0.012
                piece(u0 + p, u0 + q, bot + y, v - y, rim, depth=0.07 - 2 * k, inset=t * 0.5 - 0.035 + k)
            for quads, k0, k1, m in ((g["ring"], t * 0.5 - 0.035, t * 0.5 + 0.035, rim), (g["case"], -0.075, 0.01, rim), (g["fill"], 0.0, t, M["wall"])):
                for q in quads:
                    mesh(name, [on(u0 + u, bot + v, k) for k in (k0, k1) for u, v in q],
                         [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m)
            n = len(g["glass"])
            mesh(name, [on(u0 + u, bot + v, t * 0.5 + k) for k in (-0.006, 0.006) for u, v in g["glass"]],
                 [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)], M["glass"])
            if g["sill"] > 0.1:
                piece(a - 0.04, b + 0.04, bot - 0.04, 0.04, M["sill"], depth=t + 0.09, inset=-0.09)
        else:
            bot, top = z + SILL, z + SILL + WIN_H
            piece(a, b, z, SILL, M["wall"])
            piece(a, b, top, z + h - top, M["wall"])
            piece(a, b, bot + 0.05, WIN_H - 0.1, M["glass"], depth=0.02, inset=t * 0.5)
            n = 1 if b - a < 1.1 else 2 if b - a < 2.1 else 3 if b - a < 3.2 else 4
            posts = [(a + (b - a) * k / n - 0.025, a + (b - a) * k / n + 0.025, bot, WIN_H) for k in range(1, n)]
            for fa, fb, fz, fh in [(a, b, bot, 0.05), (a, b, top - 0.05, 0.05), (a, a + 0.05, bot, WIN_H), (b - 0.05, b, bot, WIN_H)] + posts:
                piece(fa, fb, fz, fh, M["frame"], depth=0.07, inset=t * 0.5 - 0.025)
            piece(a - 0.04, b + 0.04, bot - 0.04, 0.04, M["sill"], depth=t + 0.09, inset=-0.09)
        cur = b
    piece(cur, length, z, h, M["wall"])


def prism(name, quads, material):
    """quads: [(ойр 4 цэг, хол 4 цэг)] → нэг биет болгоно."""
    v, f = [], []
    for near, far in quads:
        n, m = len(v), len(near)
        v += list(near) + list(far)
        f += [tuple(range(n, n + m)), tuple(range(n + 2 * m - 1, n + m - 1, -1))] + [(n + k, n + m + k, n + m + (k + 1) % m, n + (k + 1) % m) for k in range(m)]
    ob = mesh(name, v, f, material)
    fix_normals(ob)
    return ob


def fix_normals(ob):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def form_wall(plan, side, k, line, holes, t, material, name="Хана"):
    """Дурын контуртай хана (фронтон, люкарн): босоо зурваст хувааж нүхийг гаргана. line: [(планы дагуух, z)], holes: [(a, b, z0, z1)] ижил z-ээр."""
    w, d = plan["w"], plan["d"]
    xs = sorted({u for u, _ in line} | {min(max(v, min(u for u, _ in line)), max(u for u, _ in line)) for h in holes for v in h[:2]})
    def span(u):                       # босоо шулуунтай огтлолцох доод, дээд z
        zs = [a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0]) for a, b in zip(line, line[1:] + line[:1]) if min(a[0], b[0]) <= u <= max(a[0], b[0]) and abs(a[0] - b[0]) > 1e-9]
        return (min(zs), max(zs)) if zs else (0.0, 0.0)
    def at(u, z, q):
        return {"front": (u, k + q, BASE + z), "back": (u, d - k - q, BASE + z), "left": (k + q, u, BASE + z), "right": (w - k - q, u, BASE + z)}[side]
    quads = []
    for p, q in zip(xs, xs[1:]):
        if q - p < 1e-4:
            continue
        (l0, h0), (l1, h1) = span(p + 1e-5), span(q - 1e-5)
        cur = (l0, l1)
        for h in sorted((h for h in holes if h[0] < q - 0.002 and h[1] > p + 0.002), key=lambda h: h[2]):
            if h[2] > max(cur) + 1e-3:
                quads.append((cur, (min(h[2], h0), min(h[2], h1)), p, q))
            cur = (max(cur[0], h[3]), max(cur[1], h[3]))
        if h0 > cur[0] + 1e-3 or h1 > cur[1] + 1e-3:
            quads.append((cur, (max(h0, cur[0]), max(h1, cur[1])), p, q))
    prism(name, [([at(p, lo[0], 0), at(q, lo[1], 0), at(q, hi[1], 0), at(p, hi[0], 0)], [at(p, lo[0], t), at(q, lo[1], t), at(q, hi[1], t), at(p, hi[0], t)]) for lo, hi, p, q in quads], material)


def form_roof(plan, M, form):
    """Мансард, A-frame, Г, П дээвэр: jarvis_form.shell-ийн хавтгайнууд, люкарн, ховил."""
    th = 0.18
    for i, part in enumerate(form["parts"]):
        v, f, ids = [], [], {}
        for pts in part:
            pts = [tuple(p) for p in pts]
            a, b, c = pts[0], pts[1], pts[2]
            up = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            face = []
            for p in (pts if up > 0 else pts[::-1]):
                q = tuple(round(e, 3) for e in p)
                if q not in ids:
                    ids[q] = len(v)
                    v.append((p[0], p[1], BASE + p[2]))
                if ids[q] not in face:
                    face.append(ids[q])
            f.append(face)
            if "seam" in M:
                k = 0 if abs(b[0] - a[0]) > abs(b[1] - a[1]) else 1
                run, rise = pts[3][1 - k] - pts[0][1 - k], pts[3][2] - pts[0][2]
                nz, nh = abs(run) / math.hypot(run, rise), -math.copysign(rise, run) / math.hypot(run, rise)      # гадаргуугийн нормаль: дээш, гадагш
                s0, s1 = min(p[k] for p in pts), max(p[k] for p in pts)
                for n in range(math.ceil(s0 / 0.55 + 0.01), int(s1 / 0.55 - 0.01) + 1):
                    s, hit = n * 0.55, []
                    for p, q in zip(pts, pts[1:] + pts[:1]):
                        if (p[k] - s) * (q[k] - s) < 0:
                            e = (s - p[k]) / (q[k] - p[k])
                            hit.append(tuple(p[c] + (q[c] - p[c]) * e for c in range(3)))
                    if len(hit) == 2 and math.dist(*hit) > 0.15:
                        rib = [[tuple(p[c] + (dx if c == k else nh * e if c == 1 - k else BASE + nz * e) for c in range(3)) for dx, e in ((-0.018, th - 0.01), (0.018, th - 0.01), (0.018, th + 0.05), (-0.018, th + 0.05))] for p in hit]
                        prism("Нугалаас", [rib], M["seam"])
        ob = mesh(f"Дээвэр {i + 1}", v, f, M["roof"])
        m = ob.modifiers.new("th", "SOLIDIFY")
        m.thickness, m.offset, m.use_even_offset = th, 1.0, True
    for side, k, line in form["gables"]:
        form_wall(plan, side, k, [tuple(p) for p in line], [], 0.25, M["gable"], "Фронтон")
    for q in form["dormers"]:
        side, a, b, z0, z1, u = (q[k] for k in ("side", "a", "b", "z0", "z1", "u"))
        w, d = plan["w"], plan["d"]
        at = {"front": lambda s, r, z: (s, r, BASE + z), "back": lambda s, r, z: (s, d - r, BASE + z), "left": lambda s, r, z: (r, s, BASE + z), "right": lambda s, r, z: (w - r, s, BASE + z)}[side]
        full = [(0.0, z0), (0.0, z1), (u, z1)]
        for s in (a, b - 0.1):
            prism("Люкарны хажуу", [([at(s, r, z) for r, z in full], [at(s + 0.1, r, z) for r, z in full])], M["wall"])
        cap = [(-0.15, z1), (u + 0.12, z1), (u + 0.12, z1 + 0.12), (-0.15, z1 + 0.12)]
        prism("Люкарны дээвэр", [([at(a - 0.1, r, z) for r, z in cap], [at(b + 0.1, r, z) for r, z in cap])], M["roof"])
    for p, q in form["gutters"]:
        x, y, z = min(p[0], q[0]), min(p[1], q[1]), BASE + p[2]
        if abs(p[0] - q[0]) > abs(p[1] - q[1]):
            box("Ховил", x, y - (0.12 if y < plan["d"] / 2 else 0.0), z - 0.06, abs(p[0] - q[0]), 0.12, 0.14, M["frame"])
        else:
            box("Ховил", x - (0.12 if any(abs(x - e) < 0.02 for e in left_eaves(form)) else 0.0), y, z - 0.06, 0.12, abs(p[1] - q[1]), 0.14, M["frame"])


def left_eaves(form):
    """y дагуух карнизуудаас зүүн тийш харсан нь (ховил гадна талд нь байрлана)."""
    out = []
    for part in form["parts"]:
        xs = [p[0] for pts in part for p in pts]
        out.append(min(xs))
    return out


def form_body(plan, M, P, form):
    """Мансард, A-frame, Г, П хэлбэрийн байшингийн хана, шал, суурь."""
    w, d, sh, t = plan["w"], plan["d"], plan["storey"], plan["wall"]
    for i, (x, y, bw, bd) in enumerate(form["blocks"]):
        e = 0.15 - 0.002 * i                # хэсгүүдийн давхцсан гадаргуу нэг хавтгайд таарахгүй
        box("Суурь", x - e, y - e, 0, bw + 2 * e, bd + 2 * e, BASE - 0.001 * i, M["plinth"])
    for i, lv in enumerate(plan["levels"]):
        z, one = BASE + i * sh, dict(plan, levels=[lv if k == i else {"openings": []} for k in range(len(plan["levels"]))])
        for side, k, line in form["walls"][i]:
            lo, hi = min(u for u, _ in line), max(u for u, _ in line)
            form_wall(plan, side, k, [tuple(p) for p in line], [h for h in holes_of(one, side) if lo < (h[0] + h[1]) / 2 < hi and abs(recess(plan, side, (lo + hi) / 2) - k) < 0.02], t, M["wall"])
        for side in ("front", "back", "left", "right"):
            wall_with_openings(f"Нүх {i + 1} {side}", side, w, d, t, z, sh, lv["openings"], M, plan.get("door_h") or DOOR_H, back=lambda u, side=side: recess(plan, side, u))
        fl = form["floors"][i]
        for x, y, bw, bd in fl["floor"]:
            box(f"Шал {i + 1}", x + t, y + t, z, bw - 2 * t, bd - 2 * t, 0.05, M["floor"])
        for x, y, bw, bd in fl["ceil"]:
            box(f"Тааз {i + 1}", x + t, y + t, z + sh - 0.22, bw - 2 * t, bd - 2 * t, 0.2, M["ceiling"])
        for r in lv["rooms"]:
            if not fl["sloped"]:
                for x, y, ww, dd in ((r["x"], r["y"] + r["d"] - 0.06, r["w"], 0.12), (r["x"] + r["w"] - 0.06, r["y"], 0.12, r["d"])):
                    x, ww = (x + t, ww - 2 * t) if ww > dd else (x, ww)                # гадна хананд хүрэхгүй
                    y, dd = (y + t, dd - 2 * t) if dd > ww else (y, dd)
                    if any(bx + t < x + ww / 2 < bx + bw - t and by + t < y + dd / 2 < by + bd - t for bx, by, bw, bd in form["blocks"]):
                        box("Дотор хана", x, y, z, ww, dd, sh - 0.22, M["iwall"])
            if P["interior"] and "агуулах" not in r["name"].lower():
                bpy.ops.object.light_add(type="AREA", location=(r["x"] + r["w"] / 2, r["y"] + r["d"] / 2, z + (1.9 if fl["sloped"] else sh - 0.3)))
                L = bpy.context.active_object
                L.data.size, L.data.energy, L.data.color, L.data.shape = min(r["w"], r["d"]) * 0.4, P["interior"] * r["w"] * r["d"] / 6, (1.0, 0.72, 0.45), "SQUARE"


def roof(plan, M, top):
    w, d, kind = plan["w"], plan["d"], plan["roof"]
    o = OVER
    th = 0.18
    eave = (plan.get("ext") or {}).get("eaves")
    if kind == "flat" and eave:          # цухуйсан хавтгай дээвэр: доод тал нь модон
        box("Дээвэр", -eave, -eave, top + 0.03, w + 2 * eave, d + 2 * eave, 0.35, M["roof"])
        box("Дээврийн доод тал", -eave + 0.05, -eave + 0.05, top - 0.005, w + 2 * eave - 0.1, d + 2 * eave - 0.1, 0.04, M["accent"])
        return
    if kind == "flat":
        box("Дээвэр", -0.1, -0.1, top, w + 0.2, d + 0.2, 0.25, M["slab"])
        for (x, y, ww, dd) in ((-0.1, -0.1, w + 0.2, 0.15), (-0.1, d - 0.05, w + 0.2, 0.15),
                               (-0.1, -0.1, 0.15, d + 0.2), (w - 0.05, -0.1, 0.15, d + 0.2)):
            box("Парапет", x, y, top, ww, dd, 0.7, M["wall"])
            box("Малгай", x - 0.03, y - 0.03, top + 0.7, ww + 0.06, dd + 0.06, 0.05, M["roof"])
        return
    rise = min(min(w, d) * 0.35, 4.0)
    if kind == "hip":
        r = min(min(w, d) * 0.3, 3.5)
        x0, y0, x1, y1 = -o, -o, w + o, d + o
        run = min(x1 - x0, y1 - y0) / 2
        v = [(x0, y0, top), (x1, y0, top), (x1, y1, top), (x0, y1, top)]
        if w >= d:
            v += [(x0 + run, d / 2, top + r), (x1 - run + 0.001, d / 2, top + r)]
            faces = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
        else:
            v += [(w / 2, y0 + run, top + r), (w / 2, y1 - run + 0.001, top + r)]
            faces = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
        box("Цухуйлт", x0, y0, top - 0.02, x1 - x0, y1 - y0, 0.02, M["band"])
        ob = mesh("Дээвэр", v, faces, M["roof"])
        m = ob.modifiers.new("th", "SOLIDIFY")
        m.thickness, m.offset = th, 1.0
        if "seam" in M:
            for k in range(1, int((x1 - x0) / 0.55)):
                x = x0 + k * 0.55
                f = min(1.0, min(x - x0, x1 - x) / run)
                for ya, s in ((y0, 1), (y1, -1)):
                    seam((x, ya, top + th), (x, ya + s * run * f, top + th + r * f), M["seam"])
            for k in range(1, int((y1 - y0) / 0.55)):
                y = y0 + k * 0.55
                f = min(1.0, min(y - y0, y1 - y) / run)
                for xa, s in ((x0, 1), (x1, -1)):
                    seam((xa, y, top + th), (xa + s * run * f, y, top + th + r * f), M["seam"])
        return
    along_x = w >= d
    if along_x:
        v = [(-o, -o, top - o * rise / (d / 2)), (w + o, -o, top - o * rise / (d / 2)), (w + o, d / 2, top + rise),
             (-o, d / 2, top + rise), (-o, d + o, top - o * rise / (d / 2)), (w + o, d + o, top - o * rise / (d / 2))]
        faces = [(0, 1, 2, 3), (3, 2, 5, 4)]
        gables = [[(0, 0, top), (0, d, top), (0, d / 2, top + rise)], [(w, 0, top), (w, d / 2, top + rise), (w, d, top)]]
    else:
        v = [(-o, -o, top - o * rise / (w / 2)), (-o, d + o, top - o * rise / (w / 2)), (w / 2, d + o, top + rise),
             (w / 2, -o, top + rise), (w + o, -o, top - o * rise / (w / 2)), (w + o, d + o, top - o * rise / (w / 2))]
        faces = [(0, 3, 2, 1), (3, 4, 5, 2)]
        gables = [[(0, 0, top), (w / 2, 0, top + rise), (w, 0, top)], [(0, d, top), (w, d, top), (w / 2, d, top + rise)]]
    ob = mesh("Дээвэр", v, faces, M["roof"])
    m = ob.modifiers.new("th", "SOLIDIFY")
    m.thickness, m.offset = th, 1.0
    if "seam" in M:
        half, low, up = (d if along_x else w) / 2, top - o * rise / ((d if along_x else w) / 2), th * 1.2
        L = w if along_x else d
        for k in range(1, int((L + 2 * o) / 0.55) + 1):
            c = -o + k * 0.55
            for e in (-o, 2 * half + o):
                p, q = ((c, e, low + up), (c, half, top + rise + up)) if along_x else ((e, c, low + up), (half, c, top + rise + up))
                seam(p, q, M["seam"])
    for i, g in enumerate(gables):
        gm = mesh(f"Фронтон {i}", g, [(0, 1, 2)], M["gable"])
        gs = gm.modifiers.new("th", "SOLIDIFY")
        gs.thickness, gs.offset = 0.25, 1.0       # дотогш: хананы гадна нүүртэй тэгш


def portal(plan, M, g):
    """Орох хаалгыг хүрээлсэн хоёр давхар өндөр нуман портал (jarvis_facade.portal)."""
    r = recess(plan, "front", g["c"])
    at = lambda pts, v: [(u, r - v, BASE + z) for u, z in pts]
    prism("Портал", [(at(q, 0.0), at(q, g["out"])) for q in g["ring"]], M["trim"])
    c = g["c"]
    for s in (-1, 1):                         # тулгуурын суурь, толгой
        u = c + s * (g["half"] + g["r"]) / 2
        w = (g["half"] - g["r"]) / 2 + 0.05
        for z0, z1 in ((0.0, 0.35), (g["spring"] - 0.12, g["spring"] + 0.08)):
            face_box("Порталын суурь", plan, "front", u - w, u + w, BASE + z0, BASE + z1, 0.0, g["out"] + 0.05, M["trim"])
    a, z0, b, z1 = g["band"]
    face_box("Порталын тууз", plan, "front", a, b, BASE + z0, BASE + z1, 0.0, 0.08, M["frame"])
    for k in range(4):                        # туузны чимэглэл
        u = a + (b - a) * k / 4
        face_box("Порталын тууз", plan, "front", u + 0.06, u + (b - a) / 4 - 0.06, BASE + z0 + 0.1, BASE + z1 - 0.1, 0.08, 0.1, M["frame"])


def lantern(plan, M, P, side, u, z, v):
    """Ханын гадна дэнлүү: хар хүрээ, гэрэлтэх шил."""
    glow = bpy.data.materials.get("Дэнлүү")
    if not glow:
        glow = bpy.data.materials.new("Дэнлүү")
        glow.use_nodes = True
        nt = glow.node_tree
        nt.nodes.clear()
        e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        e.inputs["Color"].default_value, e.inputs["Strength"].default_value = (1.0, 0.62, 0.3, 1), 9.0 if P["interior"] else 2.5
        nt.links.new(e.outputs[0], o.inputs["Surface"])
    B = lambda a, b, c, d, p, q, m: face_box("Дэнлүү", plan, side, u + a, u + b, z + c, z + d, v + p, v + q, m)
    B(-0.05, 0.05, 0.05, 0.3, 0.0, 0.03, M["frame"]), B(-0.02, 0.02, 0.34, 0.37, 0.0, 0.13, M["frame"])
    B(-0.09, 0.09, -0.04, 0.0, 0.03, 0.21, M["frame"]), B(-0.1, 0.1, 0.28, 0.32, 0.02, 0.22, M["frame"]), B(-0.05, 0.05, 0.32, 0.37, 0.07, 0.17, M["frame"])
    B(-0.055, 0.055, 0.0, 0.28, 0.065, 0.175, glow)
    for a in (-0.085, 0.07):
        for p in (0.035, 0.19):
            B(a, a + 0.015, 0.0, 0.28, p, p + 0.015, M["frame"])
    if P["interior"]:
        r = recess(plan, side, u)
        q = {"front": (u, r - v - 0.4), "back": (u, plan["d"] - r + v + 0.4), "left": (r - v - 0.4, u), "right": (plan["w"] - r + v + 0.4, u)}[side]
        bpy.ops.object.light_add(type="POINT", location=(*q, z + 0.12))
        L = bpy.context.active_object.data
        L.energy, L.color, L.shadow_soft_size = 14.0, (1.0, 0.66, 0.36), 0.1


def rail(plan, M, side, a, b, e, z):
    """Тагтны босоо төмөр хашлага."""
    def row(p, q, step=0.13):
        n = max(1, round((q - p) / step))
        return [p + (q - p) * k / n for k in range(n + 1)]
    for k, u in enumerate(row(a + 0.02, b - 0.02)):
        w = 0.02 if k % 8 == 0 else 0.008
        face_box("Хашлага", plan, side, u - w, u + w, z, z + 1.06, e - 0.032 - w, e - 0.032 + w, M["frame"])
    for u in (a + 0.02, b - 0.02):
        for v in row(0.1, e - 0.14):
            face_box("Хашлага", plan, side, u - 0.008, u + 0.008, z, z + 1.06, v - 0.008, v + 0.008, M["frame"])
    for z0, z1 in ((0.08, 0.11), (0.9, 0.92), (1.05, 1.1)):
        face_box("Бариул", plan, side, a, b, z + z0, z + z1, e - 0.055, e - 0.01, M["frame"])
        for p, q in ((a, a + 0.04), (b - 0.04, b)):
            face_box("Бариул", plan, side, p, q, z + z0, z + z1, 0.0, e - 0.055, M["frame"])


def building(plan, M, P):
    for q in plan.get("decks") or []:            # террас, тагт руу гарах хаалга шилэн
        for o in plan["levels"][q["li"]]["openings"]:
            if o["type"] == "door" and o["side"] == q["side"] and q["pos"] <= o["pos"] + o["width"] / 2 <= q["pos"] + q["width"]:
                o["glass"] = True
    w, d, sh, t = plan["w"], plan["d"], plan["storey"], plan["wall"]
    form = (plan.get("ext") or {}).get("form")
    if form:
        form_body(plan, M, P, form)
    else:
        box("Суурь", -0.15, -0.15, 0, w + 0.3, d + 0.3, BASE, M["plinth"])
    for i, lv in enumerate(plan["levels"] if not form else []):
        z = BASE + i * sh
        for side in ("front", "back", "left", "right"):
            wall_with_openings(f"Хана {i + 1} {side}", side, w, d, t, z, sh, lv["openings"], M, plan.get("door_h") or DOOR_H)
        box(f"Шал {i + 1}", t, t, z, w - 2 * t, d - 2 * t, 0.05, M["floor"])
        box(f"Тааз {i + 1}", t, t, z + sh - 0.22, w - 2 * t, d - 2 * t, 0.2, M["ceiling"])
        if i < plan["floors"] - 1 and not plan.get("ext"):
            box(f"Давхрын зааг {i + 1}", -0.03, -0.03, z + sh - 0.2, w + 0.06, d + 0.06, 0.2, M["band"])
        for r in lv["rooms"]:  # дотор хана (цонхоор харагдах гүн)
            for x, y, ww, dd in ((r["x"], r["y"] + r["d"] - 0.06, r["w"], 0.12), (r["x"] + r["w"] - 0.06, r["y"], 0.12, r["d"])):
                if t < x < w - t or t < y < d - t:
                    box("Дотор хана", max(x, t), max(y, t), z, min(ww, w - t - max(x, t)), min(dd, d - t - max(y, t)),
                        sh - 0.22, M["iwall"])
            if P["interior"]:  # оройн / өвлийн дулаан гэрэл
                bpy.ops.object.light_add(type="AREA", location=(r["x"] + r["w"] / 2, r["y"] + r["d"] / 2, z + sh - 0.3))
                L = bpy.context.active_object
                L.data.size = min(r["w"], r["d"]) * 0.6
                L.data.energy = P["interior"] * r["w"] * r["d"] / 6
                L.data.color = (1.0, 0.5, 0.2)
                L.rotation_euler = (0, 0, 0)
                L.data.shape = "SQUARE"
    top = BASE + plan["floors"] * sh
    if form:
        form_roof(plan, M, form)
    else:
        roof(plan, M, top)
    dh = plan.get("door_h") or DOOR_H
    ext = plan.get("ext") or {}
    gate = ext.get("portal")
    if gate:
        portal(plan, M, gate)
    for side, u, z in ext.get("lanterns") or []:
        lantern(plan, M, P, side, u, BASE + z, gate["out"] if gate and abs(abs(u - gate["c"]) - gate["half"]) < 0.4 else 0.0)
    for op in plan["levels"][0]["openings"]:       # орох хаалга бүрт тавцан, гишгүүр, саравч; гаражид налуу зам
        c, side = op["pos"] + op["width"] / 2, op["side"]
        if op["type"] == "door" and any(q["li"] == 0 and q["side"] == side and q["pos"] <= c <= q["pos"] + q["width"] for q in plan.get("decks") or []):
            continue                                # террас руу гарах хаалга
        if op["type"] == "door":
            face_box("Тавцан", plan, side, c - 1.2, c + 1.2, 0, BASE, 0, 1.1, M["plinth"])
            face_box("Гишгүүр", plan, side, c - 1.2, c + 1.2, 0, BASE / 2, 1.1, 1.4, M["plinth"])
            if not (gate and side == "front"):
                face_box("Саравч", plan, side, c - 1.3, c + 1.3, BASE + dh + 0.25, BASE + dh + 0.37, 0, 1.5, M["frame"])
        elif op["type"] == "garage":
            a, b, n = op["pos"] - 0.15, op["pos"] + op["width"] + 0.15, 20
            for k in range(n):
                face_box("Налуу зам", plan, side, a, b, 0, BASE * (1 - k / n), 3.0 * k / n, 3.0 * (k + 1) / n, M["path"])
    for q in plan.get("decks") or []:
        a, b, e, side = q["pos"], q["pos"] + q["width"], q["depth"], q["side"]
        z = BASE + q["li"] * sh
        if q["kind"] == "terrace":
            face_box("Террас", plan, side, a, b, 0, z - 0.01, 0, e, M["path"])
            face_box("Террасын хучлага", plan, side, a, b, z + dh + 0.25, z + dh + 0.47, 0, e, M["roof"])
            n = max(1, round((b - a) / 3.5))
            for u in (a + 0.1 + (b - a - 0.35) * k / n for k in range(n + 1)):
                face_box("Террасын багана", plan, side, u, u + 0.15, z - 0.01, z + dh + 0.25, e - 0.25, e - 0.1, M["frame"])
        else:
            face_box("Тагт", plan, side, a, b, z - 0.22, z, 0, e, M["trim" if ext.get("bars") else "roof"])
            face_box("Тагтны доод тал", plan, side, a + 0.03, b - 0.03, z - 0.24, z - 0.22, 0, e - 0.03, M["accent" if plan.get("ext") else "roof"])
            if ext.get("bars"):
                rail(plan, M, side, a, b, e, z)
                continue
            for u0, u1, v0, v1 in ((a, b, e - 0.04, e - 0.02), (a + 0.02, a + 0.04, 0, e - 0.04), (b - 0.04, b - 0.02, 0, e - 0.04)):
                face_box("Шилэн хашлага", plan, side, u0, u1, z + 0.05, z + 1.05, v0, v1, M["glass"])
                face_box("Бариул", plan, side, u0 - 0.01, u1 + 0.01, z + 1.05, z + 1.1, max(0, v0 - 0.01), v1 + 0.01, M["frame"])
    if ext:
        cladding(plan, M, ext)
    if plan["roof"] != "flat" and not form:           # ус зайлуулах ховил, босоо хоолой
        along_x = w >= d
        z = top - (OVER * min(min(w, d) * 0.35, 4.0) / (min(w, d) / 2) if plan["roof"] == "gable" else 0)
        sides = ("front", "back") if along_x and plan["roof"] == "gable" else ("left", "right") if plan["roof"] == "gable" else ("front", "back", "left", "right")
        for side in sides:
            L = w if side in ("front", "back") else d
            face_box("Ховил", plan, side, -OVER, L + OVER, z - 0.06, z + 0.08, OVER, OVER + 0.12, M["frame"])
            if plan["roof"] == "gable" or side in ("front", "back"):
                for a in (0.12, L - 0.22):
                    face_box("Босоо хоолой", plan, side, a, a + 0.1, 0.15, z, 0.03, 0.13, M["frame"])
                    face_box("Хоолойн тохой", plan, side, a, a + 0.1, z - 0.12, z - 0.02, 0.03, OVER + 0.06, M["frame"])
    return top


# ---------------------------------------------------------------- орчин
def pavers(m, sx, sy, gap=0.008, offset=0.5, vary=0.16, joint=0.35):
    """Хэвтээ гадаргуугийн хавтан: бодит хэмжээтэй заадас, хавтан бүр өөр өнгөтэй."""
    nt = m.node_tree
    n, l, b = nt.nodes.new, nt.links.new, nt.nodes["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
    c = tuple(b.inputs["Base Color"].default_value)[:3]
    geo, br, mx, bp = n("ShaderNodeNewGeometry"), n("ShaderNodeTexBrick"), n("ShaderNodeMixRGB"), n("ShaderNodeBump")
    br.offset = offset
    for k, v in (("Scale", 1.0), ("Brick Width", sx), ("Row Height", sy), ("Mortar Size", gap), ("Mortar Smooth", 0.2)):
        br.inputs[k].default_value = v
    for k, v in (("Color1", 1 - vary), ("Color2", 1 + vary * 0.4), ("Mortar", joint)):
        br.inputs[k].default_value = (v, v, v, 1)
    l(geo.outputs["Position"], br.inputs["Vector"])
    mx.blend_type, mx.inputs[0].default_value, mx.inputs[1].default_value = "MULTIPLY", 1.0, (*c, 1)
    if src:
        l(src, mx.inputs[1])
    l(br.outputs["Color"], mx.inputs[2])
    l(mx.outputs[0], b.inputs["Base Color"])
    bp.invert, bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = True, 0.6, 0.006
    l(br.outputs["Fac"], bp.inputs["Height"])
    l(bp.outputs[0], b.inputs["Normal"])
    return m


def damp(m, dry=0.75, wet=0.12, scale=0.35):
    """Чийгтэй зам: толбо толбоор гялалзаж, гэрэл ойно."""
    nt = m.node_tree
    n, l, b = nt.nodes.new, nt.links.new, nt.nodes["Principled BSDF"]
    geo, no, r = n("ShaderNodeNewGeometry"), n("ShaderNodeTexNoise"), n("ShaderNodeMapRange")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, 7
    for i, v in ((1, 0.42), (2, 0.6), (3, wet), (4, dry)):
        r.inputs[i].default_value = v
    l(geo.outputs["Position"], no.inputs["Vector"])
    l(no.outputs[0], r.inputs[0])
    l(r.outputs[0], b.inputs["Roughness"])


def landscape(plan, M, P, rng_seed=7, view="corner", eye=(0.0, -12.0)):
    import random
    rnd = random.Random(rng_seed)
    w, d, snow = plan["w"], plan["d"], P["snow"]
    box("Газар", -1500, -1500, -0.05, 3000 + w, 3000 + d, 0.05, M["ground"])
    front_door = next((o for o in plan["levels"][0]["openings"] if o["type"] == "door" and o["side"] == "front"), None)
    garage = next((o for o in plan["levels"][0]["openings"] if o["type"] == "garage"), None)
    cx = front_door["pos"] + front_door["width"] / 2 if front_door else w / 2
    own_drive = garage and garage["side"] == "front"
    drive = (garage["pos"] - 0.15, garage["pos"] + garage["width"] + 0.15, -2.9) if own_drive else (w + 1.0, w + 4.2, d * 0.5 - 1)
    flat = [(cx - 0.7, -10.0, cx + 0.7, -1.4 + recess(plan, "front", cx)), (drive[0], -10.0, drive[1], drive[2])]      # зүлэггүй талбайнууд
    for q in flat:
        box("Явган зам", q[0], q[1], 0.0, q[2] - q[0], q[3] - q[1], 0.03, M["path"])
    box("Явган хүний зам", -300, -11.6, 0.0, 600 + w, 1.6, 0.05, M["walk"])
    box("Хашлага чулуу", -300, -11.8, 0.0, 600 + w, 0.2, 0.13, M["kerb"])
    box("Зам", -300, -19, 0.0, 600 + w, 7.2, 0.02, M["asphalt"])
    flat.append((-300, -40.0, 300 + w, -10.0))
    for q in plan.get("decks") or []:                       # террасын доор
        if q["li"] == 0:
            a, b, e = q["pos"], q["pos"] + q["width"], q["depth"]
            flat.append({"front": (a, -e, b, 0), "back": (a, d, b, d + e), "left": (-e, a, 0, b), "right": (w, a, w + e, b)}[q["side"]])
    # хананы дагуух цэцгийн мандал: хаалга, гараж, террасын өмнө тасарна
    beds = []
    for side, L in (("front", w), ("left", d), ("right", d)) if view != "back" else (("back", w), ("left", d), ("right", d)):
        stop = [(o["pos"] - (1.3 if o["type"] == "door" else 0.4), o["pos"] + o["width"] + (1.3 if o["type"] == "door" else 0.4)) for o in plan["levels"][0]["openings"] if o["side"] == side and o["type"] in ("door", "garage")]
        stop += [(q["pos"] - 0.2, q["pos"] + q["width"] + 0.2) for q in plan.get("decks") or [] if q["side"] == side and q["li"] == 0]
        cuts = sorted({0.0, L} | {min(max(v, 0.0), L) for s in stop for v in s})
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 0.9 or any(s[0] < (a + b) / 2 < s[1] for s in stop) or side == "right" and not own_drive and view != "back":
                continue
            if len({recess(plan, side, a + (b - a) * k / 6) for k in range(1, 6)}) > 1:
                continue
            k = recess(plan, side, (a + b) / 2)
            face_box("Мандал", plan, side, a, b, 0.0, 0.07, 0.16, 1.35, M["mulch"])
            for e in ((a, b, 1.35, 1.43), (a - 0.08, a, 0.16, 1.43), (b, b + 0.08, 0.16, 1.43)):
                face_box("Мандлын хүрээ", plan, side, e[0], e[1], 0.0, 0.13, e[2], e[3], M["kerb"])
            beds.append((side, a, b, k))
            flat.append({"front": (a, k - 1.43, b, k), "back": (a, d, b, d + 1.43), "left": (-1.43, a, 0, b), "right": (w, a, w + 1.43, b)}[side])
    at = {"front": lambda u, v, k: (u, k - v), "back": lambda u, v, k: (u, d - k + v), "left": lambda u, v, k: (k - v, u), "right": lambda u, v, k: (w - k + v, u)}
    for side, a, b, k in beds:                              # урд эгнээнд намхан, ард өндөр; цонхны доогуур
        u = a + 0.35
        while u < b - 0.25:
            x, y = at[side](u, 0.55 + rnd.uniform(-0.06, 0.06), k)
            if rnd.random() < 0.55 or snow:
                NA.put(NA.shrub(rnd.randrange(3), M["hedge"]), x, y, 0.03, rnd.uniform(0, 6.3), rnd.uniform(0.66, 0.9))
            else:
                NA.put(NA.tuft(rnd.randrange(2), M["reed"], M["plume"]), x, y, 0.05, rnd.uniform(0, 6.3), rnd.uniform(0.85, 1.05))
            x, y = at[side](u + rnd.uniform(0.15, 0.4), 1.06 + rnd.uniform(-0.05, 0.05), k)
            NA.put(NA.shrub(3 + rnd.randrange(2), M["hedge"], None if snow else M["bloom"]), x, y, 0.03, rnd.uniform(0, 6.3), rnd.uniform(0.3, 0.45))
            u += rnd.uniform(0.62, 0.95)
    blocked = lambda x, y, r: -0.2 - r < x < w + 0.2 + r and -0.2 - r < y < d + 0.2 + r or any(q[0] - r < x < q[2] + r and q[1] - r < y < q[3] + r for q in flat)
    sgn = -1 if view == "back" else 1
    if not snow:
        near = (eye[0] * 0.55 + w / 2 * 0.45, eye[1] * 0.55 + (d / 2) * 0.45)
        NA.lawn(M["blade"], near, blocked, reach=min(24.0, 9 + math.hypot(eye[0] - w / 2, eye[1] - d / 2) * 0.62))
    # мод: байшингийн хажуу, ард; камерын өмнө биш
    leafy = lambda s, h: NA.leafy(s, h, M["birch"], M["leaves"], bare=snow)
    spruce = lambda s, h: NA.spruce(s, h, M["bark"], M["spruce"])
    spots = [(-5.2, 3.5, "L", 1.0), (-7.5, d + 3.0, "S", 1.0), (-3.6, d + 5.0, "L", 1.15), (w + 6.8, d * 0.75, "S", 1.1), (w + 8.5, d * 0.2, "L", 1.05), (w + 7.0, -5.5, "L", 0.85), (w / 2 + 3.0, d + 7.5, "L", 1.2)]
    if view == "back":                                      # ар талаас харахад байшинг халхлах модгүй
        spots = [(w + 5.2, d - 3.5, "L", 1.0), (w + 7.5, -3.0, "S", 1.0), (-6.8, d * 0.25, "S", 1.1), (-8.5, d * 0.8, "L", 1.05), (w / 2, -7.5, "L", 1.2)]
    for x, y, kind, s in spots:
        NA.put(leafy(rnd.randrange(3), 6.0) if kind == "L" else spruce(rnd.randrange(3), 7.0), x, y, 0, rnd.uniform(0, 6.3), s * rnd.uniform(0.92, 1.1))
    for k in range(70):                                     # алсын ой: байшингийн ар, хажууд
        a, r = rnd.uniform(-0.25, math.pi + 0.25), rnd.uniform(26, 75)
        x, y = w / 2 + r * math.cos(a) * 1.5, d / 2 + sgn * (r * math.sin(a) + 6)
        if math.hypot(x - eye[0], y - eye[1]) < 24 or blocked(x, y, 3.0):
            continue
        NA.put(spruce(rnd.randrange(3), 7.0) if rnd.random() < 0.55 else leafy(rnd.randrange(3), 6.0), x, y, -0.1, rnd.uniform(0, 6.3), rnd.uniform(0.9, 1.5))
    far = ((0.42, 0.46, 0.5), (0.6, 0.66, 0.74)) if snow else ((0.13, 0.16, 0.07), (0.26, 0.33, 0.4))
    NA.hills(*far)
    if P["facade"]:                                         # замын намхан гэрэл
        for y in (-3.2, -5.6, -8.0):
            for x in (cx - 1.0, cx + 1.0):
                if drive[0] - 0.1 < x < drive[1] + 0.1:     # машины зам дээр биш
                    continue
                cylinder("Замын гэрэл", (x, y, 0.0), 0.045, 0.5, M["frame"], 20)
                cylinder("Замын гэрэл", (x, y, 0.5), 0.045, 0.05, M["lampglow"], 20)
                cylinder("Замын гэрэл", (x, y, 0.55), 0.06, 0.03, M["frame"], 20)
                bpy.ops.object.light_add(type="POINT", location=(x, y, 0.5))
                L = bpy.context.active_object.data
                L.energy, L.color, L.shadow_soft_size = 3.0, WARM, 0.09


WARM = (1.0, 0.52, 0.22)


def washers(plan, M, P):
    """Фасадын гэрэл: дээврийн доороос хана руу чиглэсэн чиглүүлэгч. Цонхны завсарт."""
    top = BASE + plan["floors"] * plan["storey"]
    for side, L in (("front", plan["w"]), ("left", plan["d"]), ("right", plan["d"]), ("back", plan["w"])):
        holes = [(a, b) for a, b, *_ in holes_of(plan, side)]
        cuts = [0.0] + sorted(v for h in holes for v in h) + [L]
        us = [(a + b) / 2 for a, b in zip(cuts[::2], cuts[1::2]) if b - a > 0.45]
        if len(holes) < 2:
            us = [L * (k + 0.5) / max(2, round(L / 2.6)) for k in range(max(2, round(L / 2.6)))]
        for u in us:
            r = recess(plan, side, u)
            z = top - 0.22
            face_box("Чиглүүлэгч", plan, side, u - 0.05, u + 0.05, z - 0.14, z + 0.06, 0.12, 0.22, M["frame"])
            x, y = {"front": (u, r - 0.27), "back": (u, plan["d"] - r + 0.27), "left": (r - 0.27, u), "right": (plan["w"] - r + 0.27, u)}[side]
            bpy.ops.object.light_add(type="SPOT", location=(x, y, z - 0.16))
            o = bpy.context.active_object
            o.data.energy, o.data.color, o.data.spot_size, o.data.spot_blend, o.data.shadow_soft_size = P["facade"], WARM, math.radians(82), 0.9, 0.04
            t = {"front": (0.16, 0), "back": (-0.16, 0), "left": (0, 0.16), "right": (0, -0.16)}[side]      # хана руу бага зэрэг налуу
            o.rotation_euler = (t[0], -t[1], 0)


def drapes(plan, M):
    """Цонхны ард хөшиг: гаднаас хоосон өрөө харагдахгүй."""
    t = plan["wall"]
    for side in ("front", "back", "left", "right"):
        for a, b, z0, z1 in holes_of(plan, side):
            if b - a < 0.7 or b - a > 3.0:
                continue
            k = (b - a) * 0.2
            for p, q in ((a - 0.05, a + k), (b - k, b + 0.05)):
                n = max(3, round((q - p) / 0.07))
                for i in range(n):                          # хуниас
                    v = 0.03 * (i % 2)
                    face_box("Хөшиг", plan, side, p + (q - p) * i / n, p + (q - p) * (i + 1) / n, BASE + max(0.06, z0 - 0.1), BASE + z1 + 0.05, -t - 0.16 - v, -t - 0.12 - v, M["drape"])


def world(P):
    sc = bpy.context.scene
    wd = bpy.data.worlds.new("Тэнгэр")
    sc.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    bg = nt.nodes.get("Background")
    sky = nt.nodes.new("ShaderNodeTexSky")
    for kind in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            sky.sky_type = kind
            break
        except TypeError:
            continue
    try:
        sky.sun_elevation = math.radians(P["sun_elev"])
        sky.sun_rotation = math.radians(P["sun_rot"])
        sky.sun_disc = False
        sky.altitude = 300
    except AttributeError:
        pass
    low, high, under, cover = P["clouds"]
    nt.links.new(NA.clouds(nt, sky.outputs["Color"], low, high, under, cover), bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.22 * P["sky"]
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.active_object
    sun.data.energy = P["sun_strength"]
    sun.data.color = P["sun_color"]
    sun.data.angle = math.radians(0.8)
    el, rot = math.radians(P["sun_elev"]), math.radians(P["sun_rot"])
    sun.rotation_euler = (math.pi / 2 - el, 0, rot + math.pi / 2)


def camera(plan, view="corner", aspect=16 / 9):
    """Архитектурын камер: түвшин (босоо шугам шулуун), өндрийг shift-ээр тааруулна."""
    w, d = plan["w"], plan["d"]
    form = (plan.get("ext") or {}).get("form")
    top = BASE + (form["top"] if form else plan["floors"] * plan["storey"] + min(min(w, d) * 0.35, 4.0))
    cam = bpy.data.cameras.new("Камер")
    cam.lens = 24
    cam.sensor_width = 36
    ob = bpy.data.objects.new("Камер", cam)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.scene.camera = ob
    eye = 1.6
    cx, cy = w / 2, d / 2
    if view == "front":
        yaw = 0.0
    else:
        yaw = math.radians(-32)
    span = max(w * abs(math.cos(yaw)) + d * abs(math.sin(yaw)), top * aspect * 0.9)
    hfov = 2 * math.atan(cam.sensor_width / (2 * cam.lens))
    dist = (span * 0.72) / math.tan(hfov / 2) + d * 0.5
    px = cx + math.sin(yaw) * dist
    py = cy - math.cos(yaw) * dist
    if view == "back":        # ар талаас, эсрэг булангаас
        px, py, yaw = 2 * cx - px, 2 * cy - py, yaw + math.pi
    ob.location = (px, py, eye)
    ob.rotation_euler = (math.radians(90), 0, yaw)
    # босоо shift: барилгын дунд өндрийг кадрын төв рүү
    vfov_half = math.atan((cam.sensor_width / aspect) / (2 * cam.lens))
    mid = top * 0.42
    cam.shift_y = max(0.0, min(0.35, ((mid - eye) / dist) / (2 * math.tan(vfov_half))))
    return ob


def materials(P, ext=None):
    snow = P["snow"]
    M = {
        "wall": mat("Шавардлага", (0.78, 0.75, 0.70), 0.85, bump=0.05, noise_var=0.08),
        "iwall": mat("Дотор хана", (0.92, 0.9, 0.86), 0.9),
        "ceiling": mat("Тааз", (0.95, 0.95, 0.94), 0.9),
        "floor": mat("Модон шал", (0.45, 0.30, 0.18), 0.45, noise_var=0.2),
        "plinth": mat("Чулуун суурь", (0.28, 0.27, 0.26), 0.8, bump=0.2, noise_var=0.25),
        "band": mat("Хар саарал", (0.12, 0.12, 0.13), 0.5, metal=0.3),
        "roof": mat("Дээвэр", (0.93, 0.95, 0.98) if snow else (0.11, 0.11, 0.12), 0.6 if snow else 0.55,
                    metal=0.0 if snow else 0.2, bump=0.1),
        "slab": mat("Бетон", (0.6, 0.6, 0.58), 0.8, bump=0.1),
        "glaze": mat("Ханын шил", (0.03, 0.045, 0.06), 0.04, metal=0.3) if ext else None,
        "glass": mat("Шил", (0.85, 0.9, 0.92), 0.02, transmission=1.0, ior=1.45),
        "frame": mat("Хүрээ", (0.08, 0.08, 0.09), 0.35, metal=0.6),
        "sill": mat("Тавцан", (0.7, 0.7, 0.68), 0.6),
        "door": mat("Хаалга", (0.30, 0.18, 0.10), 0.5, noise_var=0.3),
        "ground": mat("Цас" if snow else "Зүлэг", (0.92, 0.94, 0.97) if snow else (0.08, 0.1, 0.034),
                      0.7 if snow else 0.9, bump=0.15 if snow else 0.4, noise_var=0.1 if snow else 0.45),
        "path": mat("Хавтан", (0.62, 0.6, 0.56) if not snow else (0.85, 0.86, 0.88), 0.75, bump=0.1, noise_var=0.15),
        "asphalt": mat("Асфальт", (0.08, 0.08, 0.085), 0.85, bump=0.1, noise_var=0.2),
        "bark": mat("Холтос", (0.20, 0.13, 0.08), 0.9, bump=0.3),
        "walk": pavers(mat("Явган зам", (0.8, 0.82, 0.85) if snow else (0.42, 0.40, 0.37), 0.7, noise_var=0.2), 0.4, 0.4, 0.007, 0.0),
        "kerb": mat("Хашлага", (0.45, 0.44, 0.42), 0.8, bump=0.1, noise_var=0.2),
        "mulch": mat("Мандлын хөрс", (0.85, 0.87, 0.9) if snow else (0.045, 0.03, 0.02), 0.95, bump=0.9, noise_var=0.6),
        "drape": mat("Хөшиг", (0.72, 0.67, 0.6), 0.9),
        "lampglow": mat("Замын гэрлийн шил", (1, 0.8, 0.6), 0.5, emission=(WARM, 7.0)),
        "birch": mat("Хусны холтос", (0.55, 0.52, 0.47), 0.8, bump=0.3, noise_var=0.9),
        "leaves": NA.plant_mat("Навч", (0.032, 0.07, 0.012), (0.2, 0.29, 0.05), 0.42),
        "hedge": NA.plant_mat("Бутны навч", (0.016, 0.04, 0.01), (0.1, 0.17, 0.045), 0.25, snow=snow),
        "bloom": NA.plant_mat("Цэцэг", (0.55, 0.45, 0.5), (0.85, 0.8, 0.82), 0.3),
        "reed": NA.plant_mat("Сүгт өвс", (0.1, 0.13, 0.035), (0.34, 0.33, 0.14), 0.35),
        "plume": NA.plant_mat("Өвсний түрүү", (0.45, 0.34, 0.22), (0.72, 0.6, 0.44), 0.4),
        "blade": NA.plant_mat("Зүлэгний ир", (0.036, 0.055, 0.014), (0.2, 0.24, 0.075), 0.35, 0.5),
        "spruce": NA.plant_mat("Шилмүүс", (0.01, 0.026, 0.014), (0.05, 0.1, 0.045), 0.15, snow=snow),
    }
    pavers(M["path"], 0.6, 0.3)
    M["ground"].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0      # алсын зүлэг тэнгэрээр хөхрөхгүй
    if not snow:
        damp(M["asphalt"], 0.7, 0.16 if P["facade"] else 0.4)
    M["gable"] = M["wall"]
    if ext:        # фасадын зурагт сонгосон өнгө, материал
        look = {"wall": ("wall", 0.85, 0.0), "accent": ("accent", 0.55, 0.0), "plinth": ("plinth", 0.8, 0.0), "roof": ("roof", 0.45, 0.35),
                "frame": ("frame", 0.35, 0.5), "door": ("door", 0.45, 0.0), "trim": ("trim", 0.8, 0.0)}
        for role, (key, rough, metal) in look.items():
            if role == "roof" and snow:
                continue
            c, tex = tuple(ext["mats"][role]["rgb"]), ext["mats"][role]["tex"]
            if tex == "batten":                     # модон өнгө дулаан гэрэлд улбар болохоос сэргийлнэ
                g = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
                c = tuple(g + (v - g) * 0.78 for v in c)
            M[key] = mat("Фасад " + role, c, rough, metal=metal if tex == "seam" else 0.0, noise_var=0.35 if tex == "batten" else 0.06, bump=0.05)
            texture(M[key], tex, c)
        if ext["mats"]["roof"]["tex"] == "seam" and not snow:
            M["seam"] = M["roof"]
        M["band"] = M["frame"]
        M["gable"] = M["accent"] if ext.get("gable") else M["wall"]
    return M


def setup_render(quality, P, res=None):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    prefs = bpy.context.preferences.addons.get("cycles")
    device = "CPU"
    if prefs:
        cp = prefs.preferences
        for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
            try:
                cp.compute_device_type = kind
                cp.get_devices()
                devs = [x for x in cp.devices if x.type == kind]
                if devs:
                    for x in cp.devices:
                        x.use = x.type == kind
                    device = "GPU"
                    break
            except Exception:
                continue
    cy.device = device
    final = quality == "final"
    cy.samples = (384 if device == "GPU" else 128) if final else 64 if device == "GPU" else 32
    cy.use_adaptive_sampling, cy.adaptive_threshold = True, 0.01 if final else 0.04
    cy.sample_clamp_indirect = 8.0
    cy.use_denoising = True
    cy.max_bounces = 8
    cy.transmission_bounces = 8
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    w, h = res or ((2560, 1440) if final and device == "GPU" else (1920, 1080) if final else (1280, 720) if device == "GPU" else (960, 540))
    if os.environ.get("JARVIS_CHECK"):      # jarvis_health-ийн шалгалт
        cy.samples, w, h = 8, w * 384 // max(w, h), h * 384 // max(w, h)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = P["exposure"]
    sc.render.image_settings.file_format = "PNG"
    return device


def build(plan, preset="day", view="corner"):
    clear()
    P = PRESETS.get(preset, PRESETS["day"])
    ext = plan.get("ext")
    if ext:
        global SILL, WIN_H
        SILL, WIN_H = ext["win"]
        for li, k, look in ext.get("looks") or []:
            plan["levels"][li]["openings"][k]["look"] = look
    M = materials(P, ext)
    building(plan, M, P)
    drapes(plan, M)
    if P["facade"]:
        washers(plan, M, P)
    eye = camera(plan, view).location
    landscape(plan, M, P, view=view, eye=(eye.x, eye.y))
    world(P)
    return P


# ---------------------------------------------------------------- SketchUp-ийн загвар (OBJ)
GLASS_RE = ("glass", "glaz", "window", "шил", "цонх", "water", "ус")
METAL_RE = ("metal", "steel", "alum", "төмөр", "ган", "хүрээ", "frame")


def import_obj(path):
    before = set(bpy.data.objects)
    try:
        bpy.ops.wm.obj_import(filepath=path, forward_axis="Y", up_axis="Z")
    except AttributeError:
        bpy.ops.import_scene.obj(filepath=path, axis_forward="Y", axis_up="Z")
    return [o for o in bpy.data.objects if o not in before]


def tune_materials(names):
    """OBJ-оос ирсэн материалыг бодит болгоно: шил тунгалаг, металл гялгар, бусад нь бүдэг."""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        label = (names.get(m.name.split(".")[0], "") + " " + m.name).lower()
        alpha = bsdf.inputs["Alpha"].default_value
        if alpha < 0.9 or any(k in label for k in GLASS_RE):
            bsdf.inputs["Alpha"].default_value = 1.0
            bsdf.inputs["Transmission Weight"].default_value = 1.0
            bsdf.inputs["Roughness"].default_value = 0.02
            bsdf.inputs["IOR"].default_value = 1.45
            for link in list(m.node_tree.links):
                if link.to_socket == bsdf.inputs["Alpha"]:
                    m.node_tree.links.remove(link)
        elif any(k in label for k in METAL_RE):
            bsdf.inputs["Metallic"].default_value = 0.8
            bsdf.inputs["Roughness"].default_value = 0.3
        else:
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.6
        try:
            bsdf.inputs["Specular IOR Level"].default_value = 0.4
        except KeyError:
            pass


def model_bounds(objs, focus=False):
    """Загварын хүрээ. focus=True үед газрын том хавтгайг (хэвтээ, хамгийн доод түвшинд) тооцохгүй - камерыг
    барилга руу чиглүүлэхэд."""
    from mathutils import Vector
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    meshes = [o for o in objs if o.type == "MESH"]
    zmin = min(((o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices), default=0.0)
    for o in meshes:
        mw = o.matrix_world
        for poly in o.data.polygons:
            pts = [mw @ o.data.vertices[i].co for i in poly.vertices]
            if focus and abs(poly.normal.z) > 0.95 and max(p.z for p in pts) < zmin + 0.3:
                continue
            for w in pts:
                lo = Vector(map(min, lo, w))
                hi = Vector(map(max, hi, w))
    if lo.x > hi.x:
        return model_bounds(objs) if focus else (Vector((0, 0, 0)), Vector((1, 1, 1)))
    return lo, hi


def model_camera(view_data, lo, hi, view, aspect=16 / 9):
    from mathutils import Vector
    cam = bpy.data.cameras.new("Камер")
    cam.sensor_width = 36
    ob = bpy.data.objects.new("Камер", cam)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.scene.camera = ob
    if view == "sketchup" and view_data.get("perspective") and view_data.get("fov"):
        eye, target = Vector(view_data["eye"]), Vector(view_data["target"])
        ob.location = eye
        ob.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
        fov = math.radians(view_data["fov"])
        if view_data.get("fov_is_height", True):
            fov = 2 * math.atan(math.tan(fov / 2) * aspect)  # хэвтээ өнцөг болгоно
        cam.angle = min(max(fov, math.radians(20)), math.radians(120))
        return ob
    size = hi - lo
    center = (lo + hi) / 2
    cam.lens = 24
    yaw = 0.0 if view == "front" else math.radians(-32)
    hfov = 2 * math.atan(cam.sensor_width / (2 * cam.lens))
    span = max(size.x * abs(math.cos(yaw)) + size.y * abs(math.sin(yaw)), size.z * aspect * 1.1, 1.0)
    dist = (span * 0.72) / math.tan(hfov / 2) + max(size.x, size.y) * 0.5
    eye_h = lo.z + min(1.6, max(size.z * 0.5, 1.0)) if size.z < 30 else lo.z + size.z * 0.3
    ob.location = (center.x + math.sin(yaw) * dist, center.y - math.cos(yaw) * dist, eye_h)
    ob.rotation_euler = (math.radians(90), 0, yaw)
    vfov_half = math.atan((cam.sensor_width / aspect) / (2 * cam.lens))
    mid = lo.z + size.z * 0.45
    cam.shift_y = max(-0.2, min(0.35, ((mid - eye_h) / dist) / (2 * math.tan(vfov_half))))
    return ob


def around_model(M, P, lo, hi, flo, fhi, cam):
    """SketchUp загварын эргэн тойрон: газар, алсын уул, ар талын мод, барилга орчмын зүлэг. Загварын дотор болон камерын өмнө юу ч тавихгүй."""
    import random
    rnd = random.Random(7)
    z = lo.z - 0.01
    cx, cy, half = (flo.x + fhi.x) / 2, (flo.y + fhi.y) / 2, math.hypot(fhi.x - flo.x, fhi.y - flo.y) / 2
    box("Газар", lo.x - 1500, lo.y - 1500, z - 0.05, hi.x - lo.x + 3000, hi.y - lo.y + 3000, 0.05, M["ground"])
    NA.hills(*(((0.42, 0.46, 0.5), (0.6, 0.66, 0.74)) if P["snow"] else ((0.13, 0.16, 0.07), (0.26, 0.33, 0.4))), at=(cx, cy))
    if not 2.2 < fhi.z - lo.z < 60 or half > 60:             # тавилга, эсвэл хороолол: мод хэмжээ нь таарахгүй
        return
    if P["facade"]:                                          # орой: цонхоор дулаан гэрэл
        for k in range(max(1, min(5, round((fhi.z - lo.z - 1.0) / 3.0)))):
            for u, v in ((-0.25, -0.2), (0.25, -0.2), (0.0, 0.25)):
                at = (cx + u * (fhi.x - flo.x), cy + v * (fhi.y - flo.y), lo.z + 2.3 + 3.0 * k)
                if not bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), at, (0, 0, 1))[0]:      # дээр нь тааз, дээвэр алга: барилгын гадна
                    continue
                bpy.ops.object.light_add(type="POINT", location=at)
                q = bpy.context.active_object.data
                q.energy, q.color, q.shadow_soft_size = 45.0, WARM, 0.2
    e, view = cam.location, math.pi / 2 + cam.rotation_euler.z
    hit = lambda x, y, r: lo.x - r < x < hi.x + r and lo.y - r < y < hi.y + r
    for _ in range(60):
        a, r = view + rnd.uniform(-1.9, 1.9), half + rnd.uniform(5, 60)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        if hit(x, y, 3.0) or math.hypot(x - e[0], y - e[1]) < 12:
            continue
        NA.put(NA.spruce(rnd.randrange(3), 7.0, M["bark"], M["spruce"]) if rnd.random() < 0.5 else NA.leafy(rnd.randrange(3), 6.0, M["birch"], M["leaves"], bare=P["snow"]), x, y, z, rnd.uniform(0, 6.3), rnd.uniform(0.9, 1.4))
    if not P["snow"]:
        NA.lawn(M["blade"], (cx, cy), lambda x, y, r: hit(x, y, r), reach=min(28.0, half + 10), z=z)


def build_model(view_path, preset="day", view="sketchup"):
    clear()
    with open(view_path, encoding="utf-8") as f:
        vd = json.load(f)
    P = dict(PRESETS.get(preset, PRESETS["day"]))
    objs = import_obj(os.path.join(os.path.dirname(view_path), "model.obj"))
    tune_materials(vd.get("materials") or {})
    lo, hi = model_bounds(objs)
    size = hi - lo
    M = materials(P)
    sun = vd.get("sun")
    if preset == "day" and sun and sun[2] > 0.15:
        P["sun_elev"] = math.degrees(math.asin(max(-1.0, min(1.0, sun[2]))))
        P["sun_rot"] = math.degrees(math.atan2(sun[1], sun[0]))
    world(P)
    flo, fhi = model_bounds(objs, focus=True)
    flo.z = lo.z
    around_model(M, P, lo, hi, flo, fhi, model_camera(vd, flo, fhi, view))
    print(f"JARVIS_ARCHVIZ model faces={vd.get('faces')} size={tuple(round(v, 1) for v in size)}", flush=True)
    return P


def main(argv):
    plan_path, out = argv[0], argv[1]
    preset = argv[2] if len(argv) > 2 else "day"
    quality = argv[3] if len(argv) > 3 else "preview"
    view = argv[4] if len(argv) > 4 else "corner"
    with open(plan_path, encoding="utf-8") as f:
        plan = json.load(f)
    if "eye" in plan and "faces" in plan:  # SketchUp-аас гаргасан загвар
        P = build_model(plan_path, preset, view)
    else:
        P = build(plan, preset, view if view in ("front", "back") else "corner")
    device = setup_render(quality, P)
    bpy.context.scene.render.filepath = out
    print(f"JARVIS_ARCHVIZ device={device} preset={preset} quality={quality}", flush=True)
    bpy.ops.render.render(write_still=True)
    NA.polish(out, 0.3 if P["facade"] else 0.14)
    print("JARVIS_ARCHVIZ_DONE " + out, flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if args:
        main(args)
