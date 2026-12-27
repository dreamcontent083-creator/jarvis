"""JARVIS: гэрэлт хайрцагны зурагнуудыг өөрийн 3D загвараар рендерлэнэ (blender/posters/*.jpg). Хөгжүүлэгчийн хэрэгсэл.

    python bake_posters.py гарах_хавтас [нэр ...]
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jarvis_interior3d as R                               # noqa: E402

SH, W = R.SHOP, R.SHOP.W
PAL = {"wood": "B98F63", "metal": "8A6A4A", "fabric": "C9B7A0", "plaster": "E4D8C6", "stone": "E9E4DA_B9AFA2", "seat": "8A6A50", "leather": "8A5E3E", "accent": "8A4F3A", "floor": "C9B08F"}
SIZE = (720, 1556)


def stage(c, floor=None):
    """Нугалаагүй цаасан дэвсгэр (cyclorama)."""
    m = "matt:" + c
    pts = [(-7.0 + 0.5 * i, 0.0) for i in range(14)] + [(0.6 * math.sin(a), 0.6 - 0.6 * math.cos(a)) for a in [math.pi / 2 * i / 16 for i in range(17)]] + [(0.6, 4.0)]
    n = len(pts) - 1
    R.sheet(m, lambda a, b: (-4 + 8 * a, pts[int(round(b * n))][0], pts[int(round(b * n))][1]), 2, n, 8.0, 7.0)


def lights(k=1.0, warm=3500, side=-1):
    for loc, p, s in (((1.7 * side, -1.6, 2.3), 100 * k, 1.1), ((-2.2 * side, -1.8, 1.2), 16 * k, 1.6), ((0.3, -2.4, 3.0), 18 * k, 1.5)):
        aim = tuple(b - a for a, b in zip(loc, (0, 0, 1.0)))
        R.lamp("AREA", loc, p, warm, aim=aim, size=s)


def garment(name, cloth, wood, back, z=1.42, turn=0.32, trousers=None):
    stage(back)
    T = lambda u, v, z_: (u, -v, z_)                     # +v = камер руу
    R.path("metal:B48A4A", [(-3, 0.45, z + 0.075), (3, 0.45, z + 0.075)], 0.008, T)
    half, drop = W.KINDS[name][2:]
    W.place(T, name, 0.0, 0.45, z, turn, cloth, "satin:2A2320")
    W.hanger(T, 0.0, 0.45, z + 0.075, z, half, drop, turn, wood, name)


def care(back, stone, tones, warm):
    stage(back)
    T = lambda u, v, z_: (u, -v, z_)
    R.cyl(stone, (0, 0.55), 0.3, 0.0, 0.42, T, 64)
    SH.BOTTLES = tones
    x = -0.17
    for i, s in enumerate((2.1, 2.5, 1.9)):
        SH.bottle(T, x, 0.58 + 0.06 * (i % 2), 0.42, s, tones[i % len(tones)], i)
        x += 0.165


def calm():
    stage("4A4238")
    T = lambda u, v, z_: (u, -v, z_)
    R.box("wood:5A3E2B", -0.42, 0.25, 0.36, 0.42, 0.85, 0.42, T, 0.006, along="u")
    R.box("wood:5A3E2B", -0.34, 0.3, 0.0, -0.28, 0.8, 0.36, T, 0.004)
    R.box("wood:5A3E2B", 0.28, 0.3, 0.0, 0.34, 0.8, 0.36, T, 0.004)
    SH.towels(T, -0.17, 0.52, 0.42, 3, 0.34, 0.26, "EDE6DA")
    SH.roll(T, -0.17, 0.52, 0.42 + 0.125, 0.3, 0.05, "D9CDBB")
    z = 0.42
    for r, h in ((0.07, 0.035), (0.055, 0.03), (0.04, 0.026)):      # чулуу
        R.soft("satin:2B2A2A", T, (0.13, 0.5, z + h / 2), (r * 2, r * 1.7, h), sq=0.9)
        z += h * 0.93
    for u, h in ((0.29, 0.12), (0.34, 0.08)):
        v = 0.6 if h > 0.1 else 0.42
        R.cyl("plastic:F2E9DA", (u, v), 0.032, 0.42, 0.42 + h, T, 40)
        R.soft("glow:2700-20", T, (u, v, 0.42 + h + 0.018), (0.012, 0.012, 0.032), sq=1.0)
        R.lamp("POINT", T(u, v, 0.42 + h + 0.03), 1.2, 2700, shadow_soft_size=0.01)


def pet():
    stage("D9B48F")
    T = lambda u, v, z_: (u, -v, z_)
    R.cyl("plaster:F0E6D6", (0, 0.55), 0.36, 0.0, 0.3, T, 64)
    SH.petgoods(T, -0.3, 0.3, 0.55, 0.3, 0.45)


SETS = {
    "coat": (lambda: garment("coat", "wool:B4875A", "wood:5A3E2B", "E3D6C3"), 1.0, 1.04, 1.95),
    "dress": (lambda: garment("dress", "silk:F1E7D8", "wood:C9A06E", "A65F45"), 0.85, 1.04, 1.95),
    "blazer": (lambda: garment("blazer", "wool:D8CAB4", "wood:2A2320", "5B5650", 1.3), 0.95, 1.12, 1.6),
    "care": (lambda: care("E9D9C9", "slab:F1ECE3_CFC4B5", ("F4EFE7", "C9A27A", "E3C9BE"), 3500), 1.0, 0.86, 1.75),
    "care2": (lambda: care("8E4F3C", "slab:3A2B26_6E5148", ("F1E9E2", "2A2828", "D9B48A"), 3500), 0.95, 0.86, 1.75),
    "calm": (calm, 0.7, 0.86, 1.75),
    "pet": (pet, 1.0, 0.72, 1.5),
}


def shoot(name, out, quality=128):
    fn, k, mid, high = SETS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    R.S.update({"views": [], "evening": False, "palette": PAL, "style": "beige_boutique", "purpose": "shop", "shop": "boutique", "mood": {}, "size": [8, 8], "items": [], "rooms": [], "screens": {}, "dress": True})
    R.MATS.clear()
    W._mesh.clear()
    R.enter()
    W.ready(), R.F.ready()
    fn()
    lights(k, side=-1)
    R.flush()
    wd = bpy.data.worlds.new("w")
    bpy.context.scene.world = wd
    wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value, wd.node_tree.nodes["Background"].inputs[1].default_value = (1, 0.93, 0.85, 1), 0.25
    R.device()
    R.setup("preview")
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = SIZE
    sc.cycles.samples = quality
    d = bpy.data.cameras.new("c")
    d.sensor_fit, d.lens = "VERTICAL", 60
    ob = bpy.data.objects.new("c", d)
    d.sensor_height = 36
    ob.location, ob.rotation_euler = (0, -0.5 - high * 60 / 36, mid), (math.pi / 2, 0, 0)
    sc.collection.objects.link(ob)
    sc.camera = ob
    sc.view_settings.exposure = 0.0
    sc.view_settings.use_white_balance, sc.view_settings.white_balance_temperature = True, 4500
    sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 88
    sc.render.filepath = os.path.join(out, name + ".jpg")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    for n in sys.argv[2:] or SETS:
        shoot(n, os.path.abspath(sys.argv[1]), int(os.environ.get("SAMPLES", 128)))
        print("POSTER", n, flush=True)
