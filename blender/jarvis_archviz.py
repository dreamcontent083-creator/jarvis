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

BASE = 0.3      # суурийн өндөр
SILL, WIN_H = 0.9, 1.4
DOOR_H = 2.1

PRESETS = {
    "day": {"sun_elev": 34, "sun_rot": 215, "sun_strength": 4.5, "sun_color": (1.0, 0.95, 0.88), "sky": 1.0,
            "interior": 0.0, "snow": False, "exposure": -0.35},
    "evening": {"sun_elev": 0.8, "sun_rot": 250, "sun_strength": 1.2, "sun_color": (1.0, 0.5, 0.25), "sky": 0.45,
                "interior": 160.0, "snow": False, "exposure": 0.9},
    "winter": {"sun_elev": 14, "sun_rot": 200, "sun_strength": 3.5, "sun_color": (1.0, 0.9, 0.8), "sky": 1.0,
               "interior": 25.0, "snow": True, "exposure": -0.55},
}


# ---------------------------------------------------------------- туслах
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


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
def wall_with_openings(name, side, w, d, t, z, h, openings, M, door_h=DOOR_H):
    """Гадна хана: нүхний хоорондох хэсэг + цонхны доод/дээд хэсэг. Нүхэнд шил, хүрээ, хаалга."""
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
        if side in ("left", "right") and material is M["wall"]:
            a, b = max(a, t), min(b, length - t)  # хажуу хана урд/ар ханын хооронд (давхцсан гадаргуу хар болдог)
        if b - a <= 0.001 or hh <= 0.001:
            return
        if side == "front":
            box(name, a, inset, z0, b - a, depth, hh, material)
        elif side == "back":
            box(name, w - b, d - t + inset, z0, b - a, depth, hh, material)
        elif side == "left":
            box(name, inset, d - b, z0, depth, b - a, hh, material)
        else:
            box(name, w - t + inset, a, z0, depth, b - a, hh, material)

    cur = 0.0
    for a, b, o in cuts:
        piece(cur, a, z, h, M["wall"])
        if o["type"] == "door":
            top = z + door_h
            piece(a, b, top, z + h - top, M["wall"])
            piece(a, b, z, door_h, M["door"], depth=0.06, inset=t * 0.45)
            piece(a - 0.06, a, z, door_h + 0.06, M["frame"], depth=t * 0.6, inset=t * 0.2)
            piece(b, b + 0.06, z, door_h + 0.06, M["frame"], depth=t * 0.6, inset=t * 0.2)
        else:
            bot, top = z + SILL, z + SILL + WIN_H
            piece(a, b, z, SILL, M["wall"])
            piece(a, b, top, z + h - top, M["wall"])
            piece(a, b, bot + 0.05, WIN_H - 0.1, M["glass"], depth=0.02, inset=t * 0.5)
            for fa, fb, fz, fh in ((a, b, bot, 0.05), (a, b, top - 0.05, 0.05), (a, a + 0.05, bot, WIN_H),
                                   (b - 0.05, b, bot, WIN_H), ((a + b) / 2 - 0.025, (a + b) / 2 + 0.025, bot, WIN_H)):
                piece(fa, fb, fz, fh, M["frame"], depth=0.07, inset=t * 0.5 - 0.025)
            piece(a - 0.04, b + 0.04, bot - 0.04, 0.04, M["sill"], depth=t + 0.06, inset=-0.06 if side in ("front", "left") else 0.0)
        cur = b
    piece(cur, length, z, h, M["wall"])


def roof(plan, M, top):
    w, d, kind = plan["w"], plan["d"], plan["roof"]
    o = 0.5  # хэрээс
    th = 0.18
    if kind == "flat":
        box("Дээвэр", -0.1, -0.1, top, w + 0.2, d + 0.2, 0.25, M["slab"])
        for (x, y, ww, dd) in ((-0.1, -0.1, w + 0.2, 0.15), (-0.1, d - 0.05, w + 0.2, 0.15),
                               (-0.1, -0.1, 0.15, d + 0.2), (w - 0.05, -0.1, 0.15, d + 0.2)):
            box("Парапет", x, y, top + 0.25, ww, dd, 0.5, M["wall"])
        return
    rise = min(min(w, d) * 0.35, 4.0)
    if kind == "hip":
        r = min(d * 0.3, 3.5)
        x0, y0, x1, y1 = -o, -o, w + o, d + o
        ridge = [(x0 + (y1 - y0) / 2, (y0 + y1) / 2, top + r), (x1 - (y1 - y0) / 2, (y0 + y1) / 2, top + r)]
        if ridge[0][0] > ridge[1][0]:
            ridge = [((x0 + x1) / 2, (y0 + y1) / 2, top + r)] * 2
        v = [(x0, y0, top), (x1, y0, top), (x1, y1, top), (x0, y1, top), ridge[0], ridge[1]]
        faces = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
        ob = mesh("Дээвэр", v, faces, M["roof"])
        ob.modifiers.new("th", "SOLIDIFY").thickness = th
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
    ob.modifiers.new("th", "SOLIDIFY").thickness = th
    for i, g in enumerate(gables):
        gm = mesh(f"Фронтон {i}", g, [(0, 1, 2)], M["wall"])
        gm.modifiers.new("th", "SOLIDIFY").thickness = 0.25


def building(plan, M, P):
    w, d, sh, t = plan["w"], plan["d"], plan["storey"], plan["wall"]
    box("Суурь", -0.15, -0.15, 0, w + 0.3, d + 0.3, BASE, M["plinth"])
    for i, lv in enumerate(plan["levels"]):
        z = BASE + i * sh
        for side in ("front", "back", "left", "right"):
            wall_with_openings(f"Хана {i + 1} {side}", side, w, d, t, z, sh, lv["openings"], M, plan.get("door_h") or DOOR_H)
        box(f"Шал {i + 1}", t, t, z, w - 2 * t, d - 2 * t, 0.05, M["floor"])
        box(f"Тааз {i + 1}", t, t, z + sh - 0.22, w - 2 * t, d - 2 * t, 0.2, M["ceiling"])
        if i < plan["floors"] - 1:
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
                L.data.color = (1.0, 0.72, 0.45)
                L.rotation_euler = (0, 0, 0)
                L.data.shape = "SQUARE"
    top = BASE + plan["floors"] * sh
    roof(plan, M, top)
    front_door = next((o for o in plan["levels"][0]["openings"] if o["type"] == "door" and o["side"] == "front"), None)
    if front_door:  # үүдний шат, тавцан
        cx = front_door["pos"] + front_door["width"] / 2
        box("Үүдний тавцан", cx - 1.2, -1.4, 0, 2.4, 1.4, BASE, M["plinth"])
        box("Үүдний саравч", cx - 1.3, -1.5, BASE + (plan.get("door_h") or DOOR_H) + 0.25, 2.6, 1.6, 0.12, M["band"])
    return top


# ---------------------------------------------------------------- орчин
def landscape(plan, M, P, rng_seed=7):
    import random
    rnd = random.Random(rng_seed)
    w, d = plan["w"], plan["d"]
    box("Газар", -60, -60, -0.05, 120 + w, 120 + d, 0.05, M["ground"])
    front_door = next((o for o in plan["levels"][0]["openings"] if o["type"] == "door"), None)
    cx = front_door["pos"] + front_door["width"] / 2 if front_door else w / 2
    box("Явган зам", cx - 0.7, -9, 0.0, 1.4, 7.6, 0.03, M["path"])
    box("Машины зам", w + 1.0, -14, 0.0, 3.2, 13 + d * 0.5, 0.03, M["path"])
    box("Зам", -60, -16, 0.0, 120 + w, 5, 0.02, M["asphalt"])
    # бут сөөг ханын дагуу
    for i in range(int(w / 1.3)):
        x = 0.5 + i * 1.3 + rnd.uniform(-0.2, 0.2)
        if abs(x - cx) < 1.6:
            continue
        sphere("Бут", (x, -0.9 + rnd.uniform(-0.15, 0.15), 0.35), 0.45 + rnd.uniform(0, 0.2),
               M["snowtree"] if P["snow"] else M["bush"], 3, 0.8, displace=0.18)
    # мод
    spots = [(-5.5, 3.0), (-4.0, d + 3.5), (w + 6.5, d * 0.7), (w + 7.0, -4.5), (-8.0, -6.0), (w / 2 + 3.0, d + 7.5)]
    for k, (x, y) in enumerate(spots):
        h = rnd.uniform(4.0, 6.5)
        cylinder("Модны их бие", (x, y, 0), 0.16, h * 0.55, M["bark"])
        if P["snow"]:  # өвөл: цастай гацуур
            for j in range(4):
                r0, z0 = h * (0.34 - j * 0.07), h * (0.25 + j * 0.18)
                bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=r0, radius2=0.05, depth=h * 0.32, location=(x, y, z0 + h * 0.16))
                c = bpy.context.active_object
                c.data.materials.append(M["spruce"])
                bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=r0 * 0.8, radius2=0.04, depth=h * 0.12, location=(x, y, z0 + h * 0.27))
                c = bpy.context.active_object
                c.data.materials.append(M["snowtree"])
        else:
            for j in range(4):
                off = (rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8), rnd.uniform(-0.4, 0.8))
                sphere("Навч", (x + off[0], y + off[1], h * 0.72 + off[2]), h * rnd.uniform(0.2, 0.27), M["leaves"], 3,
                       0.85, displace=0.5)
    # хашаа (ар тал)
    for i in range(int((w + 16) / 2.5)):
        box("Хашааны багана", -8 + i * 2.5, d + 10, 0, 0.12, 0.12, 1.4, M["band"])
    box("Хашаа", -8, d + 10, 0.9, w + 16, 0.05, 0.12, M["band"])
    box("Хашаа", -8, d + 10, 0.4, w + 16, 0.05, 0.12, M["band"])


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
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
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
    top = BASE + plan["floors"] * plan["storey"] + min(min(w, d) * 0.35, 4.0)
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
    ob.location = (px, py, eye)
    ob.rotation_euler = (math.radians(90), 0, yaw)
    # босоо shift: барилгын дунд өндрийг кадрын төв рүү
    vfov_half = math.atan((cam.sensor_width / aspect) / (2 * cam.lens))
    mid = top * 0.42
    cam.shift_y = max(0.0, min(0.35, ((mid - eye) / dist) / (2 * math.tan(vfov_half))))
    return ob


def materials(P):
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
        "glass": mat("Шил", (0.85, 0.9, 0.92), 0.02, transmission=1.0, ior=1.45),
        "frame": mat("Хүрээ", (0.08, 0.08, 0.09), 0.35, metal=0.6),
        "sill": mat("Тавцан", (0.7, 0.7, 0.68), 0.6),
        "door": mat("Хаалга", (0.30, 0.18, 0.10), 0.5, noise_var=0.3),
        "ground": mat("Цас" if snow else "Зүлэг", (0.92, 0.94, 0.97) if snow else (0.16, 0.33, 0.09),
                      0.7 if snow else 0.9, bump=0.15 if snow else 0.4, noise_var=0.1 if snow else 0.45),
        "path": mat("Хавтан", (0.62, 0.6, 0.56) if not snow else (0.85, 0.86, 0.88), 0.75, bump=0.1, noise_var=0.15),
        "asphalt": mat("Асфальт", (0.08, 0.08, 0.085), 0.85, bump=0.1, noise_var=0.2),
        "bark": mat("Холтос", (0.20, 0.13, 0.08), 0.9, bump=0.3),
        "leaves": mat("Навч", (0.10, 0.28, 0.06), 0.7, noise_var=0.5, bump=0.3),
        "bush": mat("Бут", (0.08, 0.22, 0.05), 0.75, noise_var=0.5, bump=0.3),
        "snowtree": mat("Цастай мод", (0.9, 0.92, 0.95), 0.7, bump=0.2),
        "spruce": mat("Гацуур", (0.04, 0.14, 0.07), 0.8, noise_var=0.4, bump=0.3),
    }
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
    cy.samples = (256 if device == "GPU" else 128) if final else 32
    cy.use_denoising = True
    cy.max_bounces = 8
    cy.transmission_bounces = 8
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    w, h = res or ((1920, 1080) if final else (960, 540))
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
    M = materials(P)
    building(plan, M, P)
    landscape(plan, M, P)
    world(P)
    camera(plan, view)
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


def build_model(view_path, preset="day", view="sketchup"):
    clear()
    with open(view_path, encoding="utf-8") as f:
        vd = json.load(f)
    P = dict(PRESETS.get(preset, PRESETS["day"]))
    objs = import_obj(os.path.join(os.path.dirname(view_path), "model.obj"))
    tune_materials(vd.get("materials") or {})
    lo, hi = model_bounds(objs)
    size = hi - lo
    big = max(size.x, size.y, 10.0)
    M = materials(P)
    box("Газар", lo.x - big * 3, lo.y - big * 3, lo.z - 0.06, size.x + big * 6, size.y + big * 6, 0.05, M["ground"])
    sun = vd.get("sun")
    if preset == "day" and sun and sun[2] > 0.15:
        P["sun_elev"] = math.degrees(math.asin(max(-1.0, min(1.0, sun[2]))))
        P["sun_rot"] = math.degrees(math.atan2(sun[1], sun[0]))
    world(P)
    flo, fhi = model_bounds(objs, focus=True)
    flo.z = lo.z
    model_camera(vd, flo, fhi, view)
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
        P = build(plan, preset, "front" if view == "front" else "corner")
    device = setup_render(quality, P)
    bpy.context.scene.render.filepath = out
    print(f"JARVIS_ARCHVIZ device={device} preset={preset} quality={quality}", flush=True)
    bpy.ops.render.render(write_still=True)
    print("JARVIS_ARCHVIZ_DONE " + out, flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if args:
        main(args)
