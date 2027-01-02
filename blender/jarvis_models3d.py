"""JARVIS: 3D сангийн загварыг (jarvis_models.py татсан) Blender-ийн сценд тавих.

Анх ашиглахад нь нэг объект болгож, доод төвийг нь эхлэл болгож, текстурыг нь багасгаад хажууд нь ready.blend болгож хадгална:
дараагийн удаа шууд уншина. Загварын урд тал -Y тийш.
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

MODELS = {}                     # төрөл → [{'key', 'file'}] (сценээс)
PARTS = {}                      # файл → [объект (сценд холбоогүй)]
MANY = ("books", "bottles", "tree")     # нэг файлд олон тусдаа зүйлтэй төрлүүд
SIZE = {"art_tall": 2048, "art_wide": 2048, "clock": 1024, "mouse": 512, "mug": 512, "keyboard": 1024}      # текстурын дээд хэмжээ
# Урд тал нь -Y биш загварууд: Z тэнхлэгээр эргүүлэх градус
TURN = {}
rnd = random.Random(11)


def _load(path):
    """Файлаас объектуудыг уншина."""
    before = set(bpy.data.objects)
    low = path.lower()
    if low.endswith(".blend"):
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = list(src.objects)
        obs = [o for o in dst.objects if o]
        for o in obs:
            bpy.context.scene.collection.objects.link(o)
    elif low.endswith((".glb", ".gltf")):
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        bpy.ops.wm.obj_import(filepath=path, forward_axis="Y", up_axis="Z")
    bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o not in before]


def _texture(ob, path):
    """obj-ийн хажуудах texture.png."""
    t = os.path.join(os.path.dirname(path), "texture.png")
    if not os.path.exists(t):
        return
    m = bpy.data.materials.new("scan")
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    n = m.node_tree.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(t)
    m.node_tree.links.new(n.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.42
    ob.data.materials.clear()
    ob.data.materials.append(m)


def _images(obs):
    out = set()
    for o in obs:
        for m in o.data.materials:
            if m and m.use_nodes:
                out |= {n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
    return out


def _bounds(me):
    xs = [tuple(v.co) for v in me.vertices]
    return [min(p[i] for p in xs) for i in range(3)], [max(p[i] for p in xs) for i in range(3)]


def _prepare(path, slot, key):
    new = _load(path)
    meshes = [o for o in new if o.type == "MESH" and o.data and len(o.data.vertices) and not o.hide_render]
    if not meshes:
        raise ValueError("mesh алга")
    for o in meshes:
        o.data = o.data.copy()
        w = o.matrix_world.copy()
        o.parent = None
        o.data.transform(w)
        if w.determinant() < 0:
            o.data.flip_normals()
        o.matrix_world = Matrix.Identity(4)
        for md in list(o.modifiers):
            o.modifiers.remove(md)
    if path.lower().endswith(".obj"):
        for o in meshes:
            _texture(o, path)
    groups = {}
    for o in meshes:                                          # модны иш, навч нь тусдаа: "..._bark_a", "..._leaves_a"
        groups.setdefault("" if slot not in MANY else o.name.split(".")[0].rsplit("_", 1)[-1] if slot == "tree" else o.name, []).append(o)
    for g in groups.values():
        g.sort(key=lambda o: "bark" not in o.name)
        if len(g) > 1:
            with bpy.context.temp_override(active_object=g[0], object=g[0], selected_objects=g, selected_editable_objects=g):
                bpy.ops.object.join()
    meshes = [g[0] for g in groups.values()]
    names = {o.name for o in meshes}
    for o in [o for o in new if _alive(o) and o.name not in names]:
        bpy.data.objects.remove(o)
    for o in meshes:
        if TURN.get(key):
            o.data.transform(Matrix.Rotation(math.radians(TURN[key]), 4, "Z"))
        lo, hi = _bounds(o.data)
        c = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2]
        if slot == "tree":                                    # ишний доод хэсэг эхлэл болно: титэм нь нэг тийш хазайсан байдаг
            low = [v.co for v in o.data.vertices if v.co.z < lo[2] + 0.04 * (hi[2] - lo[2])]
            c = [sum(p[i] for p in low) / len(low) for i in (0, 1)]
        o.data.transform(Matrix.Translation((-c[0], -c[1], -lo[2])))
    top = SIZE.get(slot, 1024)
    for im in _images(meshes):
        w, h = im.size
        if max(w, h) > top:
            k = top / max(w, h)
            im.scale(max(1, round(w * k)), max(1, round(h * k)))
        if not im.packed_file or max(w, h) > top:
            im.pack()
    return meshes


def _front(o, turn=0):
    """Зургаас хийсэн буйдангийн урд талыг -Y руу: урт тал нь X, түшлэг (өндөр хэсэг) нь +Y. turn: хэрэглэгчийн нэмж эргүүлсэн өнцөг."""
    lo, hi = _bounds(o.data)
    deg = 90 if hi[1] - lo[1] > 1.1 * (hi[0] - lo[0]) else 0
    n, top = [0.0, 0.0], lo[2] + 0.72 * (hi[2] - lo[2])
    for p in o.data.polygons:                                 # талбайгаар жигнэнэ: оройн нягт нь жигд биш
        c = p.center
        if c.z > top:
            n[0] += p.area
            n[1] += p.area * (c.x if deg else c.y)            # 90 эргэхэд x нь y болно
    if n[0] and n[1] / n[0] < 0:
        deg += 180
    if (deg + turn) % 360:
        o.data.transform(Matrix.Rotation(math.radians(deg + turn), 4, "Z"))


def _alive(o):
    try:
        return bool(o.name)
    except ReferenceError:
        return False


def parts(slot, i=0):
    """Төрлийн i дахь загварын объектууд. Уншиж чадахгүй бол []."""
    es = MODELS.get(slot) or []
    if not es:
        return []
    e = es[i % len(es)]
    path = e["file"]
    if path in PARTS:
        return PARTS[path]
    obs = []
    try:
        if os.path.basename(path) == "ready.blend":
            obs = [o for o in _load(path) if o.type == "MESH"]
        else:
            obs = _prepare(path, slot, e["key"])
            if e["key"].startswith("shop:"):
                for o in obs:
                    _front(o, e.get("turn") or 0)
            elif not e["key"].startswith("my:"):
                ready = os.path.join(os.path.dirname(path), "ready.blend")
                bpy.data.libraries.write(ready + ".tmp", set(obs), fake_user=True, compress=True)
                os.replace(ready + ".tmp", ready)
        obs.sort(key=lambda o: o.name)
        for o in obs:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            for m in o.data.materials:
                if m:
                    m.cycles.emission_sampling = "NONE"
    except Exception as x:
        print(f"JARVIS_ROOM model {e['key']}: {x!r}", flush=True)
        obs = []
    PARTS[path] = obs
    return obs


def ready(slot):
    return bool(parts(slot))


def size(ob):
    if "jsize" not in ob:
        lo, hi = _bounds(ob.data)
        ob["jsize"] = [hi[i] - lo[i] for i in range(3)]
    return tuple(ob["jsize"])


def put(slot, T, at, face, fit=None, i=0, part=0, k=None, center=False, turn=0.0, stretch=None, back=False, grow=False):
    """Загварыг тавина. T: тухайн тавилгын координат, at: (u, v, z) доод төв, face: (du, dv) урд тал нь харах зүг.
    fit: (өргөн, гүн, өндөр) энэ хайрцагт жигд масштабаар багтаана (None утга = хамаагүй); stretch: яг энэ хэмжээтэй болгоно; k: шууд масштаб.
    center: at нь өндрийн төв. Амжилтгүй бол None, амжилттай бол (өргөн, гүн, өндөр)."""
    obs = parts(slot, i)
    if not obs:
        return None
    src = obs[part % len(obs)]
    s = size(src)
    if stretch:
        ks = [(stretch[a] / s[a]) if stretch[a] and s[a] > 1e-6 else 1.0 for a in range(3)]
    else:
        q = k or 1.0
        if fit:
            q = min([f / s[a] for a, f in enumerate(fit) if f and s[a] > 1e-6] + ([] if grow else [q]))      # grow: томруулж ч болно
        ks = [q] * 3
    p, d = Vector(T(*at)), Vector(T(at[0] + face[0], at[1] + face[1], at[2])) - Vector(T(*at))
    yaw = math.atan2(d.y, d.x) + math.pi / 2 + turn          # -Y → d
    if back:                                                  # at нь ард талынх нь хавтгай
        p += d.normalized() * s[1] * ks[1] / 2
    if center:
        p.z -= s[2] * ks[2] / 2
    o = src.copy()                                            # mesh нь дундаа: олон сандал санах ой нэмж эзлэхгүй
    o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Diagonal((*ks, 1.0))
    bpy.context.scene.collection.objects.link(o)
    return tuple(s[a] * ks[a] for a in range(3))
