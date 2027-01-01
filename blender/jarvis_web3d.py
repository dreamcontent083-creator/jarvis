"""JARVIS: вэб 3D планы загвар ба өрөөний 360° зураг (Blender + Cycles). Сценийг jarvis_web3d.py бэлдэнэ.

Ажиллуулах:  blender -b --factory-startup -P jarvis_web3d.py -- job.json
job: {"mode": "ext", "plan": .., "out": .j3d}           гадна тал (jarvis_archviz.building)
     {"mode": "level", "scene": .., "out": .j3d}        нэг давхрын дотор тал, өнцгийн сүүдрийг нь зурагт шингээсэн
     {"mode": "pano", "scene": .., "quality": ..}       scene["views"][i]: {"room", "pos", "yaw", "fov", "out": .jpg}
Файл бүр бэлэн болоход "JARVIS_WEB_DONE <i> <зам>" гэж хэвлэнэ.

.j3d: 4 байт толгойн урт, JSON толгой, дараа нь 4 байтаар тэгшилсэн массивууд (web/viewer.html уншина).
"""
import json
import math
import os
import struct
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jarvis_archviz as A                                  # noqa: E402
import jarvis_interior3d as J                               # noqa: E402

PANO = {"preview": (2048, 1024, 48), "good": (4096, 2048, 96), "final": (4096, 2048, 320)}
SHELL = ("paint", "tile", "parquet", "zigtile", "plaster", "plank", "slabfloor", "marble", "marblefloor", "herringbone", "carpet", "cement", "bigtile", "brick", "slab", "molding", "panel", "mosaic", "artstone", "stone", "beton", "slabform")
SOFT = ("fabric", "velvet", "linen", "boucle", "leather", "sheer")
ROOF = ("Ховил", "Хоолой", "Босоо", "Дээвэр", "Дээврийн", "Фронтон", "Нугалаас", "Парапет", "Малгай", "Цухуйлт")
TEX = 512                                                   # загварын зургийн дээд хэмжээ
AO = 2048
BAKE = (48, 32)                                             # сүүдэр шатаах түүвэр: том гадаргуу, бусад
if os.environ.get("JARVIS_CHECK"):                          # jarvis_health-ийн шалгалт
    PANO, AO, BAKE = dict.fromkeys(PANO, (512, 256, 8)), 512, (4, 4)


# ---------------------------------------------------------------- материал
def simple(name, color, rough=0.7):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*color, 1), rough
    return m


def flat(name):
    """Хээг нь вэб хуудас өөрөө зурдаг тул зөвхөн нэр, үндсэн өнгө хэрэгтэй. Дэлгэцийн зураг хэвээр."""
    if name in J.MATS:
        return J.MATS[name]
    kind, _, arg = name.partition(":")
    try:
        color = J.rgb(arg[:6]) if len(arg) >= 6 and kind not in ("image", "glow") else (0.8, 0.8, 0.8)
    except ValueError:
        color = (0.8, 0.8, 0.8)
    m = J.MATS[name] = simple(name, color)
    if kind == "wallpaper" and arg in (J.S.get("papers") or {}):                # UV нь метрээр: collect() хээний хэмжээнд хуваана
        q = J.S["papers"][arg]
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(q["file"])
        m.node_tree.links.new(n.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
        m["span"] = [q["w"], q["h"]]
    if kind == "rugtile" and arg in (J.S.get("carpets") or {}):                 # хивсэнцэр: 1x1 м нэхээс
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(J.S["carpets"][arg])
        m.node_tree.links.new(n.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
        m["span"] = [1.0, 1.0]
    if kind == "image" and arg in (J.S.get("screens") or {}):
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(J.S["screens"][arg])
        m.node_tree.links.new(n.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def picture(m):
    """Материалын үндсэн өнгөний зураг, байхгүй бол None."""
    if not m or not m.use_nodes:
        return None
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    todo, seen = [k.from_node for k in b.inputs["Base Color"].links] if b else [], set()
    while todo:
        n = todo.pop(0)
        if n.type == "TEX_IMAGE" and n.image:
            return n.image
        if n.name not in seen:
            seen.add(n.name)
            todo += [k.from_node for i in n.inputs for k in i.links]
    return next((n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None) if b is None else None


def look(m):
    """(шугаман өнгө, барзгар, металл)."""
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.use_nodes else None
    if not b:
        return [0.7, 0.7, 0.7], 0.8, 0.0
    c = m.get("web") or list(b.inputs["Base Color"].default_value)[:3]
    return [round(float(v), 4) for v in c], round(b.inputs["Roughness"].default_value, 2), round(b.inputs["Metallic"].default_value, 2)


# ---------------------------------------------------------------- шат: зурагтай ижил (jarvis_acadpro._stairs)
def flight(room, up, down):
    f = room.get("flight")
    if not f:
        return STRAIGHT(room)
    x0, y0, x1, y1 = room["rect"]
    L, W = (y1 - y0, x1 - x0) if f["along_y"] else (x1 - x0, y1 - y0)
    n, run, start, H = f["treads"], f["run"], f["start"], J.S["h"]
    r, end, half = H / (2 * (n + 1)), f["start"] + f["treads"] * f["run"], W / 2 - 0.04
    wood, white, dark = "wood:" + J.P["wood"], "paint:E9E6DF", "powder:2A2A2C"

    def T(u, v, z):
        u, v = L - u if f["flip"] else u, W - v if f["mirror"] else v
        return (x0 + v, y0 + u, z) if f["along_y"] else (x0 + u, y0 + v, z)

    def climb(z):
        for i in range(n):
            a = start + i * run
            J.box(wood, a - 0.02, 0.02, z + (i + 1) * r - 0.05, a + run, half, z + (i + 1) * r, T)
            J.box(white, a, 0.02, z + max(0, i - 1) * r, a + run, half, z + (i + 1) * r - 0.05, T)
            b = end - i * run
            J.box(wood, b - run, W - half, z + (n + 2 + i) * r - 0.05, b + 0.02, W - 0.02, z + (n + 2 + i) * r, T)
            J.box(white, b - run, W - half, z + (n + i) * r, b, W - 0.02, z + (n + 2 + i) * r - 0.05, T)
        J.box(wood, end, 0.02, z + (n + 1) * r - 0.08, L - 0.02, W - 0.02, z + (n + 1) * r, T)
    if up:
        climb(0)
    if down:                                              # дээд давхраас харахад доош буусан марш
        climb(-H)
        for q in ((0, -0.02, -H, L, 0, 0), (0, W, -H, L, W + 0.02, 0), (L, 0, -H, L + 0.02, W, 0)):
            J.box(white, *q, T)
        J.box("plank:" + J.P["floor"][1], start, 0, -H - 0.02, L, W, -H, T)
        J.box("plank:" + J.P["floor"][1], 0, 0, -0.02, start - 0.02, W, 0, T)
        a, b = (0, half) if not up else (0, 0)
        if b > a:                                         # өгсөх марш байхгүй талд хашлага
            for k in range(10):
                v = a + 0.03 + k * (b - a - 0.06) / 9
                J.box(dark, start - 0.045, v - 0.007, 0, start - 0.03, v + 0.007, 0.9, T)
            J.box(dark, start - 0.06, a, 0.9, start - 0.015, b, 0.94, T)


STRAIGHT = J.stairs


# ---------------------------------------------------------------- загвар
def inside(sc):
    none = lambda *a, **k: None
    J.ceiling = J.lights = J.world = none
    floors, top = J.floors, sc["top"]
    J.floors = lambda r: None if r["zone"] == "stairs" and r.get("flight") and sc["level"] > 0 else floors(r)
    J.stairs = lambda r: flight(r, sc["level"] < top, sc["level"] > 0)
    J.mat = flat
    J.build(sc)


def outside(plan):
    P = A.PRESETS["day"]
    A.clear()
    ext, sh, n = plan["ext"], plan["storey"], len(plan["levels"])
    A.SILL, A.WIN_H = ext["win"]
    z = []
    for side, role, a, z0, b, z1 in ext["zones"]:         # онцлох бүсийг давхраар тасална: давхар бүр тусдаа өргөгдөнө
        cs = [z0] + [k * sh for k in range(1, n) if z0 < k * sh < z1] + [z1]
        z += [[side, role, a, p, b, q] for p, q in zip(cs, cs[1:])]
    ext["zones"] = z
    for li, k, w in ext.get("looks") or []:
        plan["levels"][li]["openings"][k]["look"] = w
    M = A.materials(P, ext)
    for m in M.values():
        b = m and m.node_tree.nodes.get("Principled BSDF")
        if b and b.inputs["Base Color"].links:            # хээг хасаж, үндсэн өнгийг нь үлдээнэ
            for q in list(b.inputs["Base Color"].links):
                m.node_tree.links.remove(q)
    for role, key in (("wall", "wall"), ("accent", "accent"), ("plinth", "plinth"), ("roof", "roof"), ("frame", "frame"), ("door", "door"), ("trim", "trim")):
        if M.get(key):
            M[key]["web"] = list(ext["mats"][role]["rgb"])
    A.building(plan, M, P)
    for o in list(bpy.data.objects):
        if o.type != "MESH" or o.name.startswith(("Дотор", "Шал", "Тааз")):
            bpy.data.objects.remove(o)


def part_of(o, sh, n):
    zs = [v.co.z for v in o.data.vertices]
    if o.name.startswith(ROOF):
        return "roof"
    if min(zs) < A.BASE and max(zs) < A.BASE + 0.3:
        return "base"
    return "e%d" % min(n - 1, max(0, int(((min(zs) + max(zs)) / 2 - A.BASE) / sh)))


def collect(exterior, sh=3.0, n=1):
    """Сценийн бүх гадаргууг бүлэглэж нэгтгэнэ: {(бүлэг, төрөл): объект}."""
    sc, vl = bpy.context.scene, bpy.context.view_layer
    for o in list(sc.objects):
        if o.type != "MESH" or not len(o.data.polygons):
            bpy.data.objects.remove(o)
    obs = list(sc.objects)
    pic = {}
    for o in obs:
        if o.data.users > 1:
            o.data = o.data.copy()
        for md in o.modifiers:
            if md.type == "BEVEL":
                md.segments = 1
        pic[o.name] = any(picture(m) for m in o.data.materials)
        size = len(o.data.polygons)
        lim = 5000 if pic[o.name] else 9000 if o.name.startswith(SOFT) else 1400 if o.name.startswith("garment_") else 0     # дэлгүүрт зуу гаруй хувцас, цүнх байдаг
        if lim and size > lim:
            o.modifiers.new("d", "DECIMATE").ratio = max(lim / size, 0.06)
    vl.update()
    dg = bpy.context.evaluated_depsgraph_get()
    new = {o: bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg) for o in obs}
    groups = {}
    for o, me in new.items():
        o.modifiers.clear()
        w = o.matrix_world.copy()
        o.parent = None
        o.data = me
        me.transform(w)
        if w.determinant() < 0:
            me.flip_normals()
        o.matrix_world.identity()
        if not len(me.polygons):
            continue
        name = me.materials[0].name if me.materials and me.materials[0] else "x"
        if exterior:
            key = (part_of(o, sh, n), "glass" if name in ("Шил", "Ханын шил") else "ext")
        elif pic[o.name]:
            key = ("in", "model")
        elif name.startswith(("glass", "sheer")):
            key = ("in", "glass")
        else:
            key = ("in", "shell" if name.split(":")[0] in SHELL else "furn")
        groups.setdefault(key, []).append(o)
    for o in obs:
        m = o.data.materials[0] if o.data.materials else None
        if m and m.get("span") and len(o.data.uv_layers):
            uv = o.data.uv_layers.active or o.data.uv_layers[0]
            for q in uv.data:
                q.uv = (q.uv[0] / m["span"][0], q.uv[1] / m["span"][1])
    out = {}
    for key, v in groups.items():
        for o in v:                                       # UV-гийн нэр зөрвөл нэгтгэхэд салж хоосорно
            uv = o.data.uv_layers
            if not len(uv):
                uv.new(name="UV")
            keep = uv.active or uv[0]
            keep.name = "UV"
            for name in [q.name for q in uv if q.name != "UV"]:
                uv.remove(uv[name])
        if len(v) > 1:
            with bpy.context.temp_override(active_object=v[0], object=v[0], selected_objects=v, selected_editable_objects=v):
                bpy.ops.object.join()
        out[key] = v[0]
    return out


def bake(parts, png):
    """Өнцөг, тавилгын доорх зөөлөн сүүдэр: хана, шалыг зурагт, бусдыг оройн өнгөнд."""
    sc, vl = bpy.context.scene, bpy.context.view_layer
    J.device()
    cy = sc.cycles
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.light_settings.distance = 1.6
    for (_, kind), o in parts.items():
        o.hide_render = kind == "glass"

    def select(o):
        for x in sc.objects:
            x.select_set(x is o)
        vl.objects.active = o
    shell = next((o for (_, k), o in parts.items() if k == "shell"), None)
    if shell:
        me = shell.data
        me.uv_layers.active = me.uv_layers.new(name="LM")
        select(shell)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0015, area_weight=0, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        img = bpy.data.images.new("ao", AO, AO)
        nodes = []
        for m in shell.data.materials:
            n = m.node_tree.nodes.new("ShaderNodeTexImage")
            n.image, m.node_tree.nodes.active = img, n
            nodes.append((m, n))
        cy.samples = BAKE[0]
        bpy.ops.object.bake(type="AO", margin=8)
        px = np.empty(AO * AO * 4, np.float32)
        img.pixels.foreach_get(px)
        v = (90 + np.clip(px.reshape(AO, AO, 4)[:, :, 0], 0, 1) * 165) / 255
        px = np.ones((AO, AO, 4), np.float32)
        px[:, :, :3] = v[:, :, None]
        img.pixels.foreach_set(px.ravel())
        save(img, png, 76)
        for m, n in nodes:
            m.node_tree.nodes.remove(n)
    cy.samples = BAKE[1]
    for (_, kind), o in parts.items():
        if kind in ("furn", "model"):
            me = o.data
            me.color_attributes.active_color = me.color_attributes.new("AO", "BYTE_COLOR", "CORNER")
            select(o)
            bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")


def save(img, path, quality=80):
    """Зургийг JPEG болгож бичнэ."""
    img.filepath_raw, img.file_format = path, "JPEG"
    try:
        img.save(filepath=path, quality=quality)
    except TypeError:                                     # хуучин Blender
        img.save()


# ---------------------------------------------------------------- файл
class Pack:
    def __init__(self):
        self.data, self.at = [], 0

    def add(self, raw):
        at = self.at
        raw += b"\0" * (-len(raw) % 4)
        self.data.append(raw)
        self.at += len(raw)
        return at


def corners(o, kind):
    """Гурвалжин бүрийн оройнууд: байрлал, чиг, UV, сүүдэр."""
    me = o.data
    me.calc_loop_triangles()
    nt, nl = len(me.loop_triangles), len(me.loops)
    tri, face = np.empty(nt * 3, np.int32), np.empty(nt, np.int32)
    me.loop_triangles.foreach_get("loops", tri)
    me.loop_triangles.foreach_get("polygon_index", face)
    vi = np.empty(nl, np.int32)
    me.loops.foreach_get("vertex_index", vi)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    no = np.empty(nl * 3, np.float32)
    if hasattr(me, "corner_normals"):
        me.corner_normals.foreach_get("vector", no)
    else:                                                 # Blender 4.0 ба өмнөх
        me.calc_normals_split()
        me.loops.foreach_get("normal", no)
    uv = {}
    for q in me.uv_layers:
        a = np.empty(nl * 2, np.float32)
        q.data.foreach_get("uv", a)
        uv[q.name] = a.reshape(-1, 2)
    col = np.ones(nl, np.float32)
    ao = me.color_attributes.get("AO")
    if ao:
        a = np.empty(nl * 4, np.float32)
        ao.data.foreach_get("color", a)
        col *= 0.25 + 0.75 * np.clip(a.reshape(-1, 4)[:, :3].mean(1), 0, 1)
    var = me.attributes.get("var")
    if var and var.domain == "FACE":
        a, k = np.empty(len(me.polygons) * 4, np.float32), np.empty(len(me.polygons), np.int32)
        var.data.foreach_get("color", a)
        me.polygons.foreach_get("loop_total", k)
        v = a.reshape(-1, 4)[:, 0]
        col *= np.clip(np.repeat(np.where(v > 0, v, 1), k), 0.3, 1)
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    zero = np.zeros((nl, 2), np.float32)
    return {"pos": co.reshape(-1, 3)[vi][tri], "nor": no.reshape(-1, 3)[tri], "uv": uv.get("UV", zero)[tri], "lm": uv.get("LM", zero)[tri],
            "col": col[tri], "mat": np.repeat(mi[face], 3)}


def write(parts, out, tmp):
    pk, meshes, images = Pack(), [], {}

    def span(a, bits=65535):
        lo, hi = a.min(0), a.max(0)
        k = np.where(hi - lo > 1e-9, (hi - lo) / bits, 1.0)
        return np.round((a - lo) / k).astype(np.uint16), [round(float(v), 6) for v in lo], [float(v) for v in k]
    for (group, kind), o in parts.items():
        c = corners(o, kind)
        for mi in np.unique(c["mat"]):
            m = o.data.materials[mi] if mi < len(o.data.materials) else None
            pick = c["mat"] == mi
            im = picture(m) if kind != "glass" else None
            if im and im.name not in images:
                im.pixels[0]                              # санах ойд ачаална
                big, lim = max(im.size), TEX * 2 if m.get("span") else TEX
                if big > lim:
                    im.scale(max(1, round(im.size[0] * lim / big)), max(1, round(im.size[1] * lim / big)))
                p = f"{tmp}_{len(images)}.jpg"
                save(im, p)
                with open(p, "rb") as f:
                    raw = f.read()
                os.remove(p)
                images[im.name] = [len(images), pk.add(raw), len(raw)]
            pos, plo, pk_ = span(c["pos"][pick])
            uv, ulo, uk = span(c["uv"][pick])
            cols = [pos, np.round(np.clip(c["nor"][pick], -1, 1) * 127).astype(np.int8).view(np.uint8).astype(np.uint16), uv]
            if kind == "shell":
                cols.append(np.round(np.clip(c["lm"][pick], 0, 1) * 65535).astype(np.uint16))
            cols.append(np.round(c["col"][pick] * 63).astype(np.uint16)[:, None] * 4)
            rows = np.concatenate(cols, 1)
            rows = np.ascontiguousarray(rows)
            _, first, back = np.unique(rows.view([("", rows.dtype)] * rows.shape[1]).ravel(), return_index=True, return_inverse=True)
            rank = np.empty(len(first), np.int64)         # анх гарсан дарааллаар: сайн шахагдана
            order = np.argsort(first)
            rank[order] = np.arange(len(first))
            idx, rows = rank[back.ravel()], rows[first[order]]
            keep = (idx.reshape(-1, 3)[:, 0] != idx.reshape(-1, 3)[:, 1]) & (idx.reshape(-1, 3)[:, 1] != idx.reshape(-1, 3)[:, 2])
            idx = idx.reshape(-1, 3)[keep].ravel()
            if not len(idx):
                continue
            wide = len(rows) > 65535
            color, rough, metal = look(m)
            e = {"g": group, "k": kind, "m": (m.name if m else "x"), "c": color, "r": rough, "e": metal, "n": len(rows), "ni": len(idx), "w": int(wide),
                 "i": pk.add(idx.astype(np.uint32 if wide else np.uint16).tobytes()),
                 "p": pk.add(np.pad(rows[:, :3], ((0, 0), (0, 1))).astype(np.uint16).tobytes()), "pl": plo, "pk": pk_,
                 "no": pk.add(np.pad(rows[:, 3:6], ((0, 0), (0, 1))).astype(np.uint8).tobytes()),
                 "u": pk.add(rows[:, 6:8].tobytes()), "ul": ulo, "uk": uk,
                 "a": pk.add(np.repeat(rows[:, -1:], 4, 1).astype(np.uint8).tobytes())}
            if kind == "shell":
                e["l"] = pk.add(rows[:, 8:10].tobytes())
            if im:
                e["t"] = images[im.name][0]
            meshes.append(e)
    head = json.dumps({"meshes": meshes, "images": [[a, n] for _, a, n in sorted(images.values())]}, ensure_ascii=False).encode("utf-8")
    head += b" " * (-len(head) % 4)
    with open(out + ".tmp", "wb") as f:
        f.write(struct.pack("<I", len(head)) + head + b"".join(pk.data))
    os.replace(out + ".tmp", out)


# ---------------------------------------------------------------- 360°
def pano(sc, quality):
    J.build(sc)
    J.setup(quality)
    w, h, n = PANO[quality]
    s = bpy.context.scene
    J.device()
    s.render.use_compositing = False                      # гэрлийн туяа зургийн хоёр захад зөрнө
    print(f"JARVIS_WEB device={s.cycles.device} panos={len(sc['views'])}", flush=True)
    for i, v in enumerate(sc["views"]):
        d = bpy.data.cameras.new("Камер")
        d.type, d.clip_start = "PANO", 0.03
        (d if hasattr(d, "panorama_type") else d.cycles).panorama_type = "EQUIRECTANGULAR"      # 5.0-оос өмнө cycles дотор байсан
        o = bpy.data.objects.new("Камер", d)
        o.location, o.rotation_euler = v["pos"], (math.pi / 2, 0, 0)      # зургийн гол нь +Y
        s.collection.objects.link(o)
        s.camera = o
        s.render.resolution_x, s.render.resolution_y, s.cycles.samples = w, h, n
        ev = J.expose(os.path.splitext(v["out"])[0] + "_t.exr")
        J.tune(s.view_settings.exposure, False)
        im = s.render.image_settings
        im.file_format, im.quality = "JPEG", 88
        s.render.resolution_x, s.render.resolution_y, s.cycles.samples = w, h, n
        print(f"JARVIS_WEB_START {i} exposure={ev:.2f}", flush=True)
        J.shoot(v["out"])
        J.NA.polish(v["out"], around=True)
        if os.path.exists(v["out"]):
            print(f"JARVIS_WEB_DONE {i} {v['out']}", flush=True)


def main(path):
    with open(path, encoding="utf-8") as f:
        job = json.load(f)
    if job["mode"] == "pano":
        with open(job["scene"], encoding="utf-8") as f:
            return pano(json.load(f), job.get("quality", "good"))
    out, tmp = job["out"], os.path.splitext(job["out"])[0]
    if job["mode"] == "ext":
        with open(job["plan"], encoding="utf-8") as f:
            plan = json.load(f)
        outside(plan)
        write(collect(True, plan["storey"], len(plan["levels"])), out, tmp)
    else:
        with open(job["scene"], encoding="utf-8") as f:
            inside(json.load(f))
        parts = collect(False)
        bake(parts, tmp + "_ao.jpg")
        write(parts, out, tmp)
    print(f"JARVIS_WEB_DONE 0 {out}", flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if args:
        main(args[0])
