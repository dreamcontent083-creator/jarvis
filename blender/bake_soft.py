"""JARVIS: дэр, хөнжил, жийргэвч, буйдангийн суудлын даавууг Blender-ийн физикээр (cloth) НЭГ удаа бодож blender/soft_goods.npz болгоно.

Хөгжүүлэгчийн хэрэгсэл: хэрэглэгчийн компьютерт ажиллахгүй, рендер зөвхөн бэлэн soft_goods.npz-ийг уншина (jarvis_soft.py).
    python bake_soft.py [гарах.npz] [нэр ...]
"""
import math
import os
import random
import sys

import bpy                                                  # bmesh-ээс түрүүнд (pip-ийн bpy)
import bmesh
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "soft_goods.npz")
FPS = 25


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.gravity = (0, 0, -9.81)


def add(name, v, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f])
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def solid(ob, thick=0.004, friction=30.0):
    ob.modifiers.new("c", "COLLISION")
    ob.collision.thickness_outer, ob.collision.thickness_inner, ob.collision.cloth_friction = thick, 0.05, friction
    return ob


def block(u0, v0, z0, u1, v1, z1, r=0.0, **k):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = ((u0 + u1) / 2 + v.co.x * (u1 - u0), (v0 + v1) / 2 + v.co.y * (v1 - v0), (z0 + z1) / 2 + v.co.z * (z1 - z0))
    if r:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=4, affect="EDGES", profile=0.5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    me = bpy.data.meshes.new("block")
    bm.to_mesh(me)
    ob = bpy.data.objects.new("block", me)
    bpy.context.scene.collection.objects.link(ob)
    return solid(ob, **k)


def cloth(ob, frames, pressure=0.0, mass=0.3, stiff=15.0, bend=0.5, shrink=0.0, gravity=1.0, self_=False, gap=0.004, damp=5.0, quality=8, hold=None, float_=0):
    """Физикийг алхам алхмаар бодож эцсийн оройнуудыг буцаана. hold: оройг анхны байранд нь барих жин.
    float_: эхний хэдэн кадарт жингүй хөвнө (дотор нь бие зузаарч дуустал)."""
    m = ob.modifiers.new("cloth", "CLOTH")
    s, c = m.settings, m.collision_settings
    s.quality, s.mass, s.air_damping = quality, mass, 1.0
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness, s.bending_stiffness = stiff * 0.4, bend
    s.tension_damping = s.compression_damping = s.shear_damping = damp
    s.shrink_min = shrink
    s.effector_weights.gravity = gravity
    if float_:
        for fr, g in ((1, 0.0), (float_, 0.0), (float_ + 12, gravity)):
            s.effector_weights.gravity = g
            ob.keyframe_insert('modifiers["cloth"].settings.effector_weights.gravity', frame=fr)
    if hold is not None:                                  # бүтнээрээ гулсаж унахгүй: дээд талын төвийг сулхан барина
        vg = ob.vertex_groups.new(name="hold")
        for i in np.nonzero(hold)[0].tolist():
            vg.add([i], float(hold[i]), "REPLACE")
        s.vertex_group_mass, s.pin_stiffness = "hold", 0.6
    if pressure:
        s.use_pressure, s.uniform_pressure_force = True, pressure
    c.use_collision, c.collision_quality, c.distance_min, c.friction = True, 4, gap, 20.0
    c.use_self_collision, c.self_distance_min, c.self_friction = self_, gap, 8.0
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, frames
    for k in range(1, frames + 1):
        sc.frame_set(k)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    n = len(ob.data.vertices)
    co = np.empty(n * 3, np.float32)
    ev.data.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    if not np.isfinite(co).all() or np.abs(co).max() > 6:
        raise SystemExit(f"{ob.name}: физик тогтворгүй")
    ob.modifiers.remove(m)
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()
    return co


def polys(ob):
    return np.array([tuple(p.vertices) for p in ob.data.polygons], np.int32)


# ---------------------------------------------------------------- хэлбэр
def shell(nu, nv, w, h, corner=0.03, t=0.004):
    """Ирмэгээрээ оёсон хоёр давхар даавуу (x: өргөн, z: өндөр). (оройнууд, талууд, uv, оёдлын тойрог)."""
    v, uv, idx = [], [], {}
    for side in (1, -1):
        for j in range(nv + 1):
            for i in range(nu + 1):
                rim = i in (0, nu) or j in (0, nv)
                if rim and side < 0:
                    idx[side, i, j] = idx[1, i, j]
                    continue
                a, b = 2 * i / nu - 1, 2 * j / nv - 1
                x, z = a * w / 2, b * h / 2                          # булангаа ялимгүй дотогш авна: жинхэнэ дэрний хэлбэр
                x *= 1 - corner * abs(b) ** 6
                z *= 1 - corner * w / h * abs(a) ** 6
                idx[side, i, j] = len(v)
                v.append((x, 0.0 if rim else -side * t, z))
                uv.append((x, z))
    f = []
    for side in (1, -1):
        for j in range(nv):
            for i in range(nu):
                q = (idx[side, i, j], idx[side, i + 1, j], idx[side, i + 1, j + 1], idx[side, i, j + 1])
                f.append(q if side > 0 else q[::-1])
    rim = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)]
    return np.array(v), f, np.array(uv), [idx[1, i, j] for i, j in rim]


def crumple(v, seed, amp):
    """Анхны бага зэргийн тэгш бус байдал: үрчлээ тэгш хэмтэй болохгүй."""
    r = random.Random(seed)
    w = [(r.uniform(6, 22), r.uniform(6, 22), r.uniform(0, 6.28), r.uniform(0.4, 1)) for _ in range(9)]
    v = v.copy()
    v[:, 1] += amp * sum(k * np.sin(a * v[:, 0] + b * v[:, 2] + c) for a, b, c, k in w) / 5 * np.minimum(1, np.abs(v[:, 1]) / 0.004)
    return v


def lean(v, at, tilt, turn=0.0, roll=0.0):
    """Босоо дэрийг хойш налуулж байранд нь тавина. at: доод ирмэгийн төв."""
    v = v - (0, 0, v[:, 2].min())
    cr, sr, c, s, ct, st = math.cos(roll), math.sin(roll), math.cos(tilt), math.sin(tilt), math.cos(turn), math.sin(turn)
    x, y, z = v[:, 0] * cr - v[:, 2] * sr, v[:, 1], v[:, 0] * sr + v[:, 2] * cr
    y, z = y * c - z * s, z * c + y * s
    return np.stack([at[0] + x * ct - y * st, at[1] + x * st + y * ct, at[2] + z - min(0, z.min())], 1)


DATA = {}
STEP = 0.034                                                # хөнжлийн торны алхам: нарийн тор орноос гулсдаг тул бүдүүнээр бодоод дараа нь нягтруулна


def keep(name, v, f, uv, seam=(), mat=None):
    """mm-ийн 1/10 нарийвчлалтай int16."""
    v, uv = np.asarray(v, np.float32), np.asarray(uv, np.float32)
    DATA[name + ".v"] = np.round(v * 1e4).astype(np.int16)
    DATA[name + ".f"] = np.asarray(f, np.uint16)
    DATA[name + ".uv"] = np.round(uv * 1e4).astype(np.int16)
    DATA[name + ".s"] = np.asarray(seam, np.uint16)
    if mat is not None:
        DATA[name + ".m"] = np.asarray(mat, np.uint8)
    print("BAKED", name, len(v), "bbox", v.min(0).round(3), v.max(0).round(3), flush=True)


def puffed(name, w, h, n, seed, pressure, corner, thick, **k):
    """Агаарт хийлсэн дэр → объект. Захын хуниас физикээс өөрөө гарна; зузааныг нь дараа нь тааруулна."""
    nu, nv = n, max(8, round(n * h / w))
    v, f, uv, seam = shell(nu, nv, w, h, corner)
    ob = add(name, crumple(v, seed, 0.004), f)
    v = cloth(ob, 60, pressure=pressure, gravity=0.0, mass=0.1, stiff=25, bend=0.3, damp=20, **k)
    v = v - (v.min(0) + v.max(0)) / 2
    v *= (w / 1.09 / np.ptp(v[:, 0]), thick / np.ptp(v[:, 1]), h / 1.09 / np.ptp(v[:, 2]))
    ob.data.vertices.foreach_set("co", v.astype(np.float32).ravel())
    return ob, v, f, uv, seam


def finer(co, nu, nv, uv):
    """Торыг хоёр дахин нягтруулна (Catmull-Rom)."""
    def up(g):
        e = np.concatenate([2 * g[:1] - g[1:2], g, 2 * g[-1:] - g[-2:-1]])
        out = np.empty((2 * len(g) - 1, *g.shape[1:]))
        out[::2], out[1::2] = g, (9 * (g[:-1] + g[1:]) - e[:-3] - e[3:]) / 16
        return out
    a = [up(up(np.asarray(x, float).reshape(nv + 1, nu + 1, -1)).swapaxes(0, 1)).swapaxes(0, 1) for x in (co, uv)]
    return a[0].reshape(-1, 3), 2 * nu, 2 * nv, a[1].reshape(-1, 2)


def padded(name, co, nu, nv, uv, t, seed, rim_r=0.02, lump=0.004):
    """Нэг давхар унжуулсан даавууг зузаантай (хөвөнтэй) болгоно: ирмэг рүүгээ бөөрөнхийлж нимгэрнэ."""
    g = co.reshape(nv + 1, nu + 1, 3)
    du, dv = np.gradient(g, axis=1), np.gradient(g, axis=0)
    n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    for _ in range(3):
        n[1:-1, 1:-1] = (n[1:-1, 1:-1] * 2 + n[:-2, 1:-1] + n[2:, 1:-1] + n[1:-1, :-2] + n[1:-1, 2:]) / 6
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    q = uv.reshape(nv + 1, nu + 1, 2)
    e = np.minimum(np.minimum(q[..., 0] - q[..., 0].min(), q[..., 0].max() - q[..., 0]), np.minimum(q[..., 1] - q[..., 1].min(), q[..., 1].max() - q[..., 1]))
    h = np.sqrt(np.clip(1 - (1 - np.clip(e / rim_r, 0, 1)) ** 2, 0, 1))
    r = random.Random(seed)
    w = sum(np.sin(r.uniform(5, 26) * q[..., 0] + r.uniform(5, 26) * q[..., 1] + r.uniform(0, 6.28)) for _ in range(12)) / 4
    a = g + n * (h * (t / 2 + lump * w))[..., None]
    b = g - n * (h * t / 2)[..., None]
    vs, uu, idx = [], [], {}
    for side, L in ((1, a), (-1, b)):
        for j in range(nv + 1):
            for i in range(nu + 1):
                if side < 0 and (i in (0, nu) or j in (0, nv)):
                    idx[side, i, j] = idx[1, i, j]
                    continue
                idx[side, i, j] = len(vs)
                vs.append(L[j, i])
                uu.append(q[j, i])
    f, mt = [], []
    for side in (1, -1):
        for j in range(nv):
            for i in range(nu):
                k = (idx[side, i, j], idx[side, i + 1, j], idx[side, i + 1, j + 1], idx[side, i, j + 1])
                f.append(k if side > 0 else k[::-1])
                mt.append(0 if side > 0 else 1)
    rim = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)]
    keep(name, vs, f, uu, [idx[1, i, j] for i, j in rim], mt)


# ---------------------------------------------------------------- ор
def bed(name, L, D=2.0):
    """Ор бүтнээрээ: матрас дээр дэр, хөнжил, бүтээлэг хоорондоо жинхэнээсээ хүрэлцэж хэвтэнэ."""
    reset()
    n = 2 if L > 1.2 else 1
    block(-0.4, -0.1, 0.2, L + 0.4, 0.105, 1.3)                                         # түшлэг
    block(0.015, 0.1, 0.24, L - 0.015, D - 0.015, 0.5, 0.05)                              # матрас
    block(-0.002, 0.1, 0.02, L + 0.002, D, 0.27, 0.01)
    pw = min(0.7, L / n - 0.1)
    rows = [("a", pw, 0.48, 0.225, 0.2, 1), ("b", pw * 0.96, 0.44, 0.385, 0.34, 2)]

    def rest(v, at, tilt, turn, roll, wall):
        """Жиндээ суусан дэр: доошоо зузаан, матрас, арын тулгуурт хүрсэн хэсэг нь хавтгайрна (физик мөргөлдөөнөөс тогтвортой)."""
        z = (v[:, 2] - v[:, 2].min()) / np.ptp(v[:, 2])
        v = v * np.stack([np.ones(len(v)), 1.2 - 0.38 * z ** 1.4, np.ones(len(v))], 1)
        v[:, 2] -= 0.018 * np.cos(np.clip(v[:, 0] / np.ptp(v[:, 0]) * 2, -1, 1) * 1.57) * z ** 2          # дээд ирмэг нь дундаа ялимгүй унжина
        v = lean(v, at, tilt, turn, roll)
        soft = lambda x, k: k * np.logaddexp(0, x / k)
        v[:, 2] = 0.503 + soft(v[:, 2] - 0.503 - 0.022, 0.009)
        v[:, 1] = wall + soft(v[:, 1] - wall, 0.01)
        return v
    for tag, w, h, y, tilt, s in rows:
        for i in range(n):
            ob, v, f, uv, seam = puffed(f"{name}.pillow_{tag}{i}", w * 1.09, h * 1.09, 46, s * 10 + i + 1, 1.2, 0.03, 0.165)
            r = random.Random(s * 7 + i)
            v = rest(v, (L * (i + 0.5) / n + r.uniform(-0.015, 0.015), y, 0.503), tilt, r.uniform(-0.05, 0.05), r.uniform(-0.03, 0.03), 0.095 if tag == "a" else 0.12)
            keep(ob.name, v, f, uv, seam)
            ob.data.vertices.foreach_set("co", v.astype(np.float32).ravel())
            solid(ob, 0.003, 60)
    ob, v, f, uv, seam = puffed(f"{name}.accent", 0.5, 0.34, 40, 3, 1.5, 0.03, 0.14)
    v = rest(v, (L / 2 + 0.03, 0.55, 0.503), 0.5, 0.07, 0.03, 0.2)
    keep(ob.name, v, f, uv, seam)
    ob.data.vertices.foreach_set("co", v.astype(np.float32).ravel())
    solid(ob, 0.003, 60)

    # хөнжил: толгой талын 0.34 м нь буцааж эвхсэн
    over, foot, fold, v0, t = 0.3, 0.27, 0.34, 0.68, 0.012
    W, H = L + 2 * over, D - v0 + foot + fold
    nu, nv = round(W / STEP), round(H / STEP)

    def line(s):
        """Уртын дагуух байрлал: (v, z, нормал)."""
        r = 0.03
        if s < fold:
            return v0 + r + fold - s, 0.56 + 2 * r, -1.0, 0.0
        s -= fold
        if s < math.pi * r:
            a = s / r
            return v0 + r - r * math.sin(a), 0.56 + r + r * math.cos(a), -math.cos(a), math.sin(a)
        return v0 + r + s - math.pi * r, 0.56, 1.0, 0.0
    vs, uv = [], []
    r = random.Random(4)
    waves = [(r.uniform(3, 14), r.uniform(3, 14), r.uniform(0, 6.28)) for _ in range(10)]
    for j in range(nv + 1):
        y, z, _, _ = line(H * j / nv)
        for i in range(nu + 1):
            x = -over + W * i / nu
            e = 0.004 * sum(math.sin(a * x + b * y + c) for a, b, c in waves) / 4      # эвхсэн хоёр давхар огтлолцохгүй
            vs.append((x, y, z + e))
            uv.append((x, H * j / nv))
    f = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    ob = add(name + ".duvet", vs, f)
    q = np.array(uv)
    hold = 0.12 * np.clip(np.minimum(q[:, 0], L - q[:, 0]) / 0.25 - 0.4, 0, 1) * np.clip((q[:, 1] - fold - 0.15) / 0.2, 0, 1) * np.clip((D - 0.25 - (v0 + q[:, 1] - fold)) / 0.2, 0, 1)
    v = cloth(ob, 65, mass=0.3, stiff=12, bend=0.35, shrink=-0.04, self_=True, gap=0.01, damp=6, hold=hold)
    v[:, 2] += 0.012                                       # хөвөнгийн хагас зузаан: дор нь матрас руу орохгүй
    padded(ob.name, *finer(v, nu, nv, uv), 0.028, 3)
    ob.data.vertices.foreach_set("co", v.astype(np.float32).ravel())
    ob.data.update()
    solid(ob, 0.02, 40)

    # хөл талын бүтээлэг: ялимгүй ташуу шидсэн
    W, H = L + 0.62, 0.62
    nu, nv = round(W / 0.017), round(H / 0.017)
    vs, uv = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            x, y = -0.31 + W * i / nu, D - 0.86 + H * j / nv
            e = 0.012 * math.sin(9 * x + 5 * y) * math.sin(31 * y + 2 * x)
            vs.append((x + 0.02 * math.sin(7 * y), y + 0.045 * (x / L - 0.5) + 0.012 * math.sin(4 * x), 0.68 + e))
            uv.append((W * i / nu, H * j / nv))
    f = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    ob = add(name + ".throw", vs, f)
    v = cloth(ob, 70, mass=0.35, stiff=10, bend=0.15, shrink=-0.05, gap=0.005, damp=6)
    padded(ob.name, v, nu, nv, np.array(uv), 0.009, 9, 0.008, 0.001)


# ---------------------------------------------------------------- жийргэвч, суудал
def cushion(name, w, h, seed, pressure, thick, chop=0.0):
    """Дөрвөлжин жийргэвч, босоо: доод ирмэгийн төв (0, 0, 0). chop: дээд ирмэгийг гараар цохисон хонхор."""
    reset()
    ob, v, f, uv, seam = puffed(name, w * 1.09, h * 1.09, 48, seed, pressure, 0.03, thick)
    z = (v[:, 2] - v[:, 2].min()) / np.ptp(v[:, 2])
    v[:, 1] *= 1.12 - 0.3 * z ** 1.5                       # дүүргэлт нь доошоо суусан
    v[:, 2] -= chop * np.exp(-(v[:, 0] / (0.15 * w)) ** 2) * z ** 3
    keep(name, v - (0, 0, v[:, 2].min()), f, uv, seam)


def slab(name, w, d, t, seed, pressure, sag=0.0, n=44, frames=45):
    """Хажуу зурвастай (boxing) зузаан жийргэвч: дээд, доод оёдолтой. x: өргөн, y: гүн, z: зузаан (0-ээс)."""
    reset()
    nu, nv, nt = n, max(8, round(n * d / w)), max(4, round(n * t / w))
    key, v, f, uv = {}, [], [], []

    def vert(i, j, k):
        if (i, j, k) not in key:
            a, b = 2 * i / nu - 1, 2 * j / nv - 1
            q = 0.04                                                                      # босоо ирмэг бага зэрэг бөөрөнхий
            x, y = w / 2 * a * (1 - q * abs(b) ** 10), d / 2 * b * (1 - q * w / d * abs(a) ** 10)
            key[i, j, k] = len(v)
            v.append((x, y, t * k / nt))
        return key[i, j, k]

    def quad(ps, us):
        f.append(tuple(vert(*p) for p in ps))
        uv.extend(us)
    for k in (0, nt):
        for j in range(nv):
            for i in range(nu):
                ps = [(i, j, k), (i + 1, j, k), (i + 1, j + 1, k), (i, j + 1, k)]
                quad(ps if k else ps[::-1], [(w * p[0] / nu, d * p[1] / nv) for p in (ps if k else ps[::-1])])
    rim = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)]
    for q, (p0, p1) in enumerate(zip(rim, rim[1:] + rim[:1])):
        for k in range(nt):
            s = w / nu
            quad([(*p0, k), (*p1, k), (*p1, k + 1), (*p0, k + 1)], [(s * (q + a), t * (k + b) / nt) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))])
    seams = [key[(*p, nt)] for p in rim] + [key[(*p, 0)] for p in rim]
    r = random.Random(seed)
    arr = np.array(v)
    ws = [(r.uniform(5, 20), r.uniform(5, 20), r.uniform(0, 6.28)) for _ in range(8)]
    arr[:, 2] += 0.0025 * sum(np.sin(a * arr[:, 0] + b * arr[:, 1] + c) for a, b, c in ws) / 3
    ob = add(name, arr, f)
    co = cloth(ob, frames, pressure=pressure, gravity=0.0, mass=0.1, stiff=25, bend=0.4, shrink=-0.01, damp=20)
    co -= (co.min(0) + co.max(0)) / 2
    co *= (w / np.ptp(co[:, 0]), d / np.ptp(co[:, 1]), 1.0)
    lo = co[:, 2] < 0
    co[lo, 2] *= 0.45                                      # доод тал нь суурин дээрээ хавтгай сууна
    co[:, 2] -= co[:, 2].min()
    if sag:                                                                                # суусан мөр: төвөөсөө ялимгүй хойш хонхор
        a, b = co[:, 0] / (w * 0.32), (co[:, 1] + 0.05 * d) / (d * 0.34)
        co[:, 2] -= sag * np.exp(-(a * a + b * b)) * np.clip(co[:, 2] / t, 0, 1)
    DATA[name + ".luv"] = np.round(np.array(uv, np.float32) * 1e4).astype(np.int16)        # хажуу, дээд тал тусдаа uv-тэй: талын булан бүрээр
    lo, hi = co.min(0), co.max(0)
    co = (co - ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
    keep(name, co, f, np.zeros((len(co), 2)), seams)


JOBS = {
    "bed2": lambda: bed("bed2", 1.6),
    "bed1": lambda: bed("bed1", 0.9),
    "cush0": lambda: cushion("cush0", 0.46, 0.46, 1, 1.0, 0.16),
    "cush1": lambda: cushion("cush1", 0.46, 0.46, 2, 4.0, 0.15, 0.06),
    "cush2": lambda: cushion("cush2", 0.52, 0.34, 3, 1.5, 0.14),
    "seat0": lambda: slab("seat0", 0.72, 0.68, 0.15, 1, 0.5, 0.012),
    "seat1": lambda: slab("seat1", 0.72, 0.68, 0.15, 5, 0.3, 0.02),
    "back0": lambda: slab("back0", 0.72, 0.46, 0.13, 3, 0.5),
    "back1": lambda: slab("back1", 0.72, 0.46, 0.13, 7, 0.5),
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    if os.path.exists(out):
        with np.load(out) as z:
            DATA.update({k: z[k] for k in z.files})
    for k in sys.argv[2:] or JOBS:
        JOBS[k]()
    np.savez_compressed(out, **DATA)
    print("SAVED", out, os.path.getsize(out))
