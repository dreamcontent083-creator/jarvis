"""JARVIS: гадна рендерийн байгаль. Навч, шилмүүстэй мод, зүлэг, бут, сүглэгэр өвс, уул, үүлтэй тэнгэр. Бүгд кодоор, интернэтгүй.

Нэг загварыг олон газар тавихдаа mesh-ийг нь хуваалцана (instance): видео картын санах ой бага эзэлнэ. Ургамлын өнгө "tone" шинжээр навч бүрд өөр.
"""
import math
import os

import bpy
import numpy as np

LIGHT = bool(os.environ.get("JARVIS_CHECK"))     # шалгалтын үед цөөн навч, өвстэй
_KEEP = {}                                       # нэр → mesh (сцен цэвэрлэхэд clear() хоосолно)


def clear():
    _KEEP.clear()


# ---------------------------------------------------------------- материал
def plant_mat(name, dark, light, through=0.35, rough=0.55, snow=False):
    """Навч, өвс: ширхэг бүр dark..light хооронд өөр өнгөтэй, гэрэл нэвтэрнэ. snow: дээш харсан тал нь цастай."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes.new, nt.links.new
    a, mx, oi, hs = n("ShaderNodeAttribute"), n("ShaderNodeMixRGB"), n("ShaderNodeObjectInfo"), n("ShaderNodeHueSaturation")
    a.attribute_name = "tone"
    mx.inputs[1].default_value, mx.inputs[2].default_value = (*dark, 1), (*light, 1)
    l(a.outputs["Fac"], mx.inputs[0])
    r = n("ShaderNodeMapRange")                  # мод бүр бага зэрэг өөр
    r.inputs[3].default_value, r.inputs[4].default_value = 0.78, 1.18
    l(oi.outputs["Random"], r.inputs[0])
    l(r.outputs[0], hs.inputs["Value"])
    l(mx.outputs[0], hs.inputs["Color"])
    col = hs.outputs[0]
    if snow:
        g, s, rs, w = n("ShaderNodeNewGeometry"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeMapRange"), n("ShaderNodeMixRGB")
        l(g.outputs["Position"], s.inputs[0])
        rs.inputs[1].default_value, rs.inputs[2].default_value = 0.45, 0.6
        l(a.outputs["Fac"], rs.inputs[0])
        w.inputs[2].default_value = (0.86, 0.9, 0.95, 1)
        l(rs.outputs[0], w.inputs[0])
        l(col, w.inputs[1])
        col = w.outputs[0]
    b, t, k = nt.nodes["Principled BSDF"], n("ShaderNodeBsdfTranslucent"), n("ShaderNodeMixShader")
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.3
    l(col, b.inputs["Base Color"])
    l(col, t.inputs[0])
    k.inputs[0].default_value = through
    l(b.outputs[0], k.inputs[1])
    l(t.outputs[0], k.inputs[2])
    l(k.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


def _mesh(name, v, f, tone, mats, which=None):
    """v: (n, 3), f: (m, k) бүгд ижил өнцөгтэй, tone: нүүр бүрийн утга."""
    me = bpy.data.meshes.new(name)
    f = np.asarray(f, dtype=np.int32)
    m, k = f.shape
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.asarray(v, dtype=np.float32).ravel())
    me.loops.add(m * k)
    me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(m)
    me.polygons.foreach_set("loop_start", np.arange(0, m * k, k, dtype=np.int32))
    for q in mats:
        me.materials.append(q)
    if which is not None:
        me.polygons.foreach_set("material_index", np.asarray(which, dtype=np.int32))
    me.update(calc_edges=True)
    at = me.attributes.new("tone", "FLOAT", "FACE")
    at.data.foreach_set("value", np.asarray(tone, dtype=np.float32))
    return me


def put(me, x, y, z=0.0, turn=0.0, s=1.0, sz=None):
    o = bpy.data.objects.new(me.name, me)
    o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, turn), (s, s, sz or s)
    bpy.context.scene.collection.objects.link(o)
    return o


def _unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def _leaves(p, size, rnd, up=0.5, long=1.5, lean=None):
    """p цэг бүрд нэг ромбо навч. lean: навчны үзүүр чиглэх зүг. (оройнууд, нүүрүүд)."""
    n = len(p)
    d = _unit(rnd.normal(size=(n, 3)) + (0 if lean is None else lean))
    nr = _unit(rnd.normal(size=(n, 3)) + np.array([0, 0, up * 2]))
    s = _unit(np.cross(d, nr))
    sz = size * rnd.uniform(0.65, 1.25, (n, 1))
    a, b = d * sz * long / 2, s * sz / 2
    sag = np.cross(s, d) * sz * 0.16
    v = np.stack([p - a, p + b + sag, p + a, p - b + sag], 1).reshape(-1, 3)
    return v, np.arange(4 * n).reshape(-1, 4)


def _tubes(segs, k=7):
    """[(p, q, r0, r1)] → мөчрүүдийн торх."""
    v, f = [], []
    a = np.arange(k) * 2 * math.pi / k
    for p, q, r0, r1 in segs:
        d = _unit(q - p)
        u = _unit(np.cross(d, [0.3, 0.9, 0.2]))
        w = np.cross(d, u)
        ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
        i = len(v) * 2 * k
        v.append(np.concatenate([p + ring * r0, q + ring * r1]))
        f += [(i + j, i + (j + 1) % k, i + k + (j + 1) % k, i + k + j) for j in range(k)]
    return np.concatenate(v), np.array(f)


# ---------------------------------------------------------------- ургамал
def leafy(seed, h=6.0, bark=None, leaf=None, bare=False):
    """Навчит мод (хус, улиас маягийн): салаалсан мөчир, олон мянган навч."""
    key = f"Мод {seed} {h:.0f}"
    if key in _KEEP:
        return _KEEP[key]
    rnd = np.random.default_rng(seed)
    segs, tips = [], []

    def grow(p, d, L, r, lv):
        n = 4 if lv == 0 else 3
        for i in range(n):
            d = _unit(d + rnd.normal(size=3) * (0.07 if lv == 0 else 0.16) + np.array([0, 0, 0.05 * lv]))
            q = p + d * L / n
            segs.append((p, q, r * (1 - 0.6 * i / n), r * (1 - 0.6 * (i + 1) / n)))
            t = (i + 1) / n
            if lv >= 2:
                tips.append((p + q) / 2)
                tips.append(q)
            if lv < 3 and (lv or t > 0.3):
                for _ in range({0: 4, 1: 3, 2: 2}[lv]):
                    a = rnd.uniform(0, 2 * math.pi)
                    side = _unit(np.cross(d, [math.cos(a), math.sin(a), 0.1]))
                    b = _unit(d * rnd.uniform(0.35, 0.8) + side * rnd.uniform(0.7, 1.0))
                    grow(q, b, L * rnd.uniform(0.38, 0.55) * (1.12 - 0.45 * t * (lv == 0)), r * (1 - 0.6 * t) * 0.55, lv + 1)
            p = q
    grow(np.zeros(3), np.array([0.0, 0.0, 1.0]), h * 0.82, h * 0.021, 0)
    v, f = _tubes(segs, 6)
    which, tone = np.zeros(len(f)), np.full(len(f), 0.5)
    if not bare:
        tips = np.array(tips)
        n = 3500 if LIGHT else 30000
        p = tips[rnd.integers(0, len(tips), n)] + rnd.normal(size=(n, 3)) * h * 0.028
        lv_, lf = _leaves(p, h * 0.0125, rnd, lean=np.array([0, 0, -0.5]))
        c = p.mean(0)
        out = np.linalg.norm((p - c) / np.maximum(p.std(0), 0.1), axis=1)
        which = np.concatenate([which, np.ones(n)])
        tone = np.concatenate([tone, np.clip(0.18 + 0.22 * out + rnd.normal(size=n) * 0.16, 0, 1)])      # захын навч цайвар
        f = np.concatenate([f, lf + len(v)])
        v = np.concatenate([v, lv_])
    _KEEP[key] = _mesh(key, v, f, tone, [bark, leaf or bark], which)
    return _KEEP[key]


def spruce(seed, h=7.0, bark=None, leaf=None):
    """Гацуур: унжсан мөчрийн үе бүр шилмүүстэй."""
    key = f"Гацуур {seed} {h:.0f}"
    if key in _KEEP:
        return _KEEP[key]
    rnd = np.random.default_rng(seed)
    segs, pts, way = [(np.zeros(3), np.array([0, 0, h]), h * 0.017, 0.01)], [], []
    z = h * 0.07
    while z < h * 0.985:
        k = 1 - z / h
        R = h * 0.23 * k ** 0.85 + 0.05
        for a in np.arange(0, 2 * math.pi, 2 * math.pi / rnd.integers(8, 12)) + rnd.uniform(0, 6):
            a += rnd.normal() * 0.12
            r = R * rnd.uniform(0.75, 1.1)
            d = np.array([math.cos(a), math.sin(a), 0.0])
            p0 = np.array([0, 0, z])
            sag = lambda t, d=d, r=r, p0=p0: p0 + d * r * t + np.array([0, 0, r * (0.1 * t - 0.42 * t * t + 0.14 * t ** 4)])
            segs.append((p0, sag(0.55), 0.012 + 0.012 * k, 0.008))
            m = int((40 if LIGHT else 260) * r / (h * 0.23)) + 8
            t = rnd.uniform(0.1, 1.0, m) ** 0.8
            side = np.array([-d[1], d[0], 0])
            w = rnd.uniform(-1, 1, m) * (1.05 - t) * r * 0.42
            base = np.array([sag(q) for q in t]) + side * w[:, None] + np.array([0, 0, 1.0]) * (-np.abs(w) * 0.25 + rnd.normal(size=m) * 0.018)[:, None]
            pts.append(base)
            way.append(np.repeat((d * 1.6)[None], m, 0) + side * np.sign(w)[:, None] * 1.1 + np.array([0, 0, -0.25]))
        z += h * 0.03 * (0.6 + k)
    p, way = np.concatenate(pts), np.concatenate(way)
    v, f = _tubes(segs, 5)
    q, lf = _leaves(p, h * 0.0085, rnd, up=0.8, long=3.6, lean=way * 1.3)
    tone = np.concatenate([np.full(len(f), 0.3), np.clip(rnd.uniform(0.05, 0.85, len(p)), 0, 1)])
    which = np.concatenate([np.zeros(len(f)), np.ones(len(p))])
    _KEEP[key] = _mesh(key, np.concatenate([v, q]), np.concatenate([f, lf + len(v)]), tone, [bark, leaf], which)
    return _KEEP[key]


def shrub(seed, leaf, flowers=None):
    """1 м өндөр нягт бут; flowers: цэцгийн материал."""
    key = f"Бут {seed}"
    if key in _KEEP:
        return _KEEP[key]
    rnd = np.random.default_rng(seed + 50)
    n = 900 if LIGHT else 5200
    lumps = rnd.normal(size=(14, 3)) * [0.2, 0.2, 0.15] + [0, 0, 0.5]
    d = _unit(rnd.normal(size=(n, 3)))
    p = lumps[rnd.integers(0, 14, n)] + d * 0.26 * rnd.uniform(0.55, 1.05, (n, 1)) ** 0.6
    p[:, 2] = np.abs(p[:, 2])
    v, f = _leaves(p, 0.045, rnd, up=0.7)
    tone = np.clip(p[:, 2] * 0.75 + rnd.normal(size=n) * 0.16, 0, 1)
    which = np.zeros(n)
    if flowers:
        which[(rnd.uniform(size=n) < 0.09) & (p[:, 2] > 0.4)] = 1
    _KEEP[key] = _mesh(key, v, f, tone, [leaf, flowers or leaf], which)
    return _KEEP[key]


def _blades(root, h, w, lean, rnd, parts=3):
    """Өвсний ир: root цэгээс дээш нарийсч бөхийнө."""
    n = len(root)
    a = rnd.uniform(0, 2 * math.pi, n)
    d, s = np.stack([np.cos(a), np.sin(a), 0 * a], 1), np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
    rows = []
    for i in range(parts + 1):
        t = i / parts
        c = root + d * (lean * h * t * t)[:, None] + np.array([0, 0, 1.0]) * (h * (t - 0.28 * lean * t * t))[:, None]
        e = s * (w * (1 - 0.92 * t) / 2)[:, None]
        rows += [c - e, c + e]
    v = np.stack(rows, 1).reshape(-1, 3)
    k = 2 * (parts + 1)
    f = np.concatenate([np.stack([np.arange(n) * k + 2 * i + j for j in (0, 1, 3, 2)], 1) for i in range(parts)])
    return v, f


def tuft(seed, leaf, plume=None):
    """Чимэглэлийн өндөр өвс (1 м), сүглэгэр түрүүтэй."""
    key = f"Сүгт өвс {seed}"
    if key in _KEEP:
        return _KEEP[key]
    rnd = np.random.default_rng(seed + 90)
    n = 260
    h = rnd.uniform(0.45, 0.85, n)
    v, f = _blades(rnd.normal(size=(n, 3)) * [0.05, 0.05, 0], h, np.full(n, 0.007), rnd.uniform(0.25, 0.95, n), rnd, 5)
    tone, which = np.tile(rnd.uniform(0, 1, n), 5), np.zeros(len(f))
    if plume:
        m = 16
        v2, f2 = _blades(rnd.normal(size=(m, 3)) * [0.04, 0.04, 0], rnd.uniform(0.85, 1.1, m), np.full(m, 0.005), rnd.uniform(0.15, 0.45, m), rnd, 5)
        tip = v2.reshape(m, -1, 3)[:, -1]
        was = v2.reshape(m, -1, 3)[:, -4]
        k = 90
        t = rnd.uniform(-0.15, 1.0, (m, k, 1))
        p = (was[:, None] * (1 - t) + tip[:, None] * t + rnd.normal(size=(m, k, 3)) * 0.011).reshape(-1, 3)
        v3, f3 = _leaves(p, 0.006, rnd, long=4.5, lean=np.array([0, 0, 1.2]))
        tone = np.concatenate([tone, np.full(len(f2), 0.8), rnd.uniform(0.3, 1, len(f3))])
        which = np.concatenate([which, np.zeros(len(f2)), np.ones(len(f3))])
        f = np.concatenate([f, f2 + len(v), f3 + len(v) + len(v2)])
        v = np.concatenate([v, v2, v3])
    _KEEP[key] = _mesh(key, v, f, tone, [leaf, plume or leaf], which)
    return _KEEP[key]


def lawn(leaf, near, blocked, reach=26.0, step=0.6, seed=5, z=0.0):
    """Ширхэгтэй зүлэг: камерын ойролцоо (near) reach м хүртэл. blocked(x, y, зай): зам, байшин."""
    rnd = np.random.default_rng(seed)
    kinds = []
    for k in range(5):
        n = 160 if LIGHT else 1500
        root = np.concatenate([rnd.uniform(-step * 0.62, step * 0.62, (n, 2)), np.zeros((n, 1))], 1)
        h = rnd.uniform(0.028, 0.062, n)
        v, f = _blades(root, h, np.full(n, 0.0055), rnd.uniform(0.2, 1.1, n), rnd, 2)
        kinds.append(_mesh(f"Зүлэг {k}", v, f, np.tile(np.clip(h * 12 + rnd.normal(size=n) * 0.18, 0, 1), 2), [leaf]))
    m, count = int(reach / step), 0
    for i in range(-m, m + 1):
        for j in range(-m, m + 1):
            x, y = near[0] + i * step, near[1] + j * step
            if math.hypot(x - near[0], y - near[1]) > reach or blocked(x, y, step * 0.58):
                continue
            put(kinds[rnd.integers(0, 5)], x, y, z, rnd.integers(0, 4) * math.pi / 2, 1.0, rnd.uniform(0.85, 1.25))
            count += 1
    return count


def hills(near, far, at=(0.0, 0.0)):
    """Тэнгэрийн хаяанд гурван эгнээ уул: холдох тусам манантаж цайрна."""
    for k, (R, H, c) in enumerate(((260, 15, near), (520, 42, None), (1000, 105, far))):
        c = c or tuple((a + b) / 2 for a, b in zip(near, far))
        rnd = np.random.default_rng(31 + k)
        n = 240
        a = np.arange(n) * 2 * math.pi / n
        y = sum(np.sin(a * q + rnd.uniform(0, 6.3)) / q ** 0.85 for q in (2, 3, 5, 8, 13, 21, 34))
        y = H * (0.5 + 0.5 * (y - y.min()) / np.ptp(y))
        v = np.concatenate([np.stack([R * np.cos(a), R * np.sin(a), 0 * a - 2], 1), np.stack([R * 1.35 * np.cos(a), R * 1.35 * np.sin(a), y], 1), np.stack([R * 1.75 * np.cos(a), R * 1.75 * np.sin(a), 0 * a - 2], 1)])      # ар бэл нь дээрээс харахад
        f = np.concatenate([np.stack([np.arange(n), (np.arange(n) + 1) % n, (np.arange(n) + 1) % n + n, np.arange(n) + n], 1) + n * q for q in (0, 1)])
        m = bpy.data.materials.new(f"Уул {k}")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*c, 1), 1.0
        b.inputs["Specular IOR Level"].default_value = 0.0
        me = _mesh(f"Уул {k}", v, f, np.zeros(2 * n), [m])
        me.polygons.foreach_set("use_smooth", np.ones(2 * n, dtype=bool))
        put(me, *at)


def potted(seed, leaf, bark):
    """Тасалгааны мод (чидун маягийн), 1.5 м: нэг ишнээс цацарсан титэм."""
    key = f"Тасалгааны мод {seed}"
    if key in _KEEP:
        return _KEEP[key]
    rnd = np.random.default_rng(seed + 70)
    segs, tips = [], []
    for _ in range(3):                           # сунасан нарийн ишнүүд
        p, d = rnd.normal(size=3) * [0.02, 0.02, 0], _unit(np.array([0, 0, 1.0]) + rnd.normal(size=3) * 0.12)
        for i in range(7):
            q = p + d * 0.125
            segs.append((p, q, 0.011 - i * 0.0009, 0.011 - (i + 1) * 0.0009))
            d = _unit(d + rnd.normal(size=3) * 0.13 + np.array([0, 0, 0.1]))
            p = q
            if i >= 3:
                for _ in range(3):
                    a = rnd.uniform(0, 2 * math.pi)
                    b, r = _unit(np.array([math.cos(a), math.sin(a), rnd.uniform(0.3, 1.2)])), p
                    for j in range(4):
                        t = r + b * rnd.uniform(0.07, 0.11)
                        segs.append((r, t, 0.0045 - j * 0.0008, 0.0037 - j * 0.0008))
                        b, r = _unit(b + rnd.normal(size=3) * 0.28), t
                        tips.append(t)
    tips = np.array(tips)
    v, f = _tubes(segs, 6)
    n = 400 if LIGHT else 2600
    p = tips[rnd.integers(0, len(tips), n)] + rnd.normal(size=(n, 3)) * 0.05
    q, lf = _leaves(p, 0.024, rnd, up=0.4, long=3.0, lean=np.array([0, 0, 0.3]))
    tone = np.concatenate([np.full(len(f), 0.4), np.clip(rnd.normal(0.45, 0.25, n), 0, 1)])
    which = np.concatenate([np.zeros(len(f)), np.ones(n)])
    _KEEP[key] = _mesh(key, np.concatenate([v, q]), np.concatenate([f, lf + len(v)]), tone, [bark, leaf], which)
    return _KEEP[key]


# ---------------------------------------------------------------- тэнгэр
def clouds(nt, color, low, high, shade, cover=0.5, scale=1.0):
    """Тэнгэрийн өнгө (color сокет) дээр үүл нэмнэ. low, high: хаяа, оройн үүлний өнгө (тэнгэрийн нэгжээр), shade: үүлний доод сүүдэр. Үр дүнгийн сокет."""
    n, l = nt.nodes.new, nt.links.new

    def math_(op, a, b=None, c=None, clamp=False):
        q = n("ShaderNodeMath")
        q.operation, q.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if v is not None:
                if isinstance(v, (int, float)):
                    q.inputs[i].default_value = v
                else:
                    l(v, q.inputs[i])
        return q.outputs[0]

    def ramp(src, a, b, to0=0.0, to1=1.0):
        q = n("ShaderNodeMapRange")
        q.interpolation_type = "SMOOTHSTEP"
        for i, v in ((1, a), (2, b), (3, to0), (4, to1)):
            q.inputs[i].default_value = v
        l(src, q.inputs[0])
        return q.outputs[0]

    def mix(f, a, b):
        q = n("ShaderNodeMixRGB")
        l(f, q.inputs[0])
        for i, v in ((1, a), (2, b)):
            if isinstance(v, tuple):
                q.inputs[i].default_value = (*v, 1)
            else:
                l(v, q.inputs[i])
        return q.outputs[0]
    tc, s, xy = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeCombineXYZ")
    l(tc.outputs["Generated"], s.inputs[0])
    z = s.outputs[2]
    k = math_("ADD", math_("MAXIMUM", z, 0.0), 0.16)        # хавтгай үүлний давхарга: хаяа руу шахагдана
    l(math_("DIVIDE", s.outputs[0], k), xy.inputs[0])
    l(math_("DIVIDE", s.outputs[1], k), xy.inputs[1])

    def noise(offset, sc, detail):
        mp, q = n("ShaderNodeMapping"), n("ShaderNodeTexNoise")
        mp.inputs["Location"].default_value = (*offset, 0)
        l(xy.outputs[0], mp.inputs[0])
        l(mp.outputs[0], q.inputs["Vector"])
        q.inputs["Scale"].default_value, q.inputs["Detail"].default_value, q.inputs["Roughness"].default_value, q.inputs["Distortion"].default_value = sc, detail, 0.56, 0.25
        return q.outputs[0]
    a = noise((3.1, 1.7), 0.95 * scale, 12)
    b = noise((3.22, 1.82), 0.95 * scale, 5)                # нар талаас нь бага зэрэг зөрүүлсэн: зузаан тал нь сүүдэртэй
    edge = 0.62 - 0.24 * cover
    mask = math_("MULTIPLY", ramp(a, edge, edge + 0.2), ramp(z, 0.0, 0.14))
    lit = mix(ramp(z, 0.02, 0.5), low, high)
    return mix(math_("MULTIPLY", mask, 0.92), color, mix(ramp(b, edge + 0.06, edge + 0.3), lit, shade))


# ---------------------------------------------------------------- бэлэн зураг
def polish(path, glow=0.16, around=False):
    """Линзний зөөлөн туяа: гэрэл, цонхны эргэн тойронд. Blender-ийн compositor видео картгүй үед унадаг тул бэлэн PNG дээр numpy-аар. around: 360° зураг, хоёр зах нь залгаатай.
    Болохгүй бол зураг хэвээр."""
    try:
        im = bpy.data.images.load(path)
        w, h = im.size
        px = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(px)
        a = px.reshape(h, w, 4)
        c = a[..., :3] ** 2.2
        k = max(2, round(w / 480))
        H, W = h // k, w // k
        s = c[:H * k, :W * k].reshape(H, k, W, k, 3).mean((1, 3))
        s = s * np.clip((s.max(-1, keepdims=True) - 0.62) / 0.3, 0, 1)

        def blur(q, r):
            for ax in (0, 1):
                for _ in range(3):
                    z = np.cumsum(np.pad(q, [(r + 1, r) if i == ax else (0, 0) for i in range(3)], mode="wrap" if around and ax == 1 else "constant"), ax)
                    q = (np.take(z, range(2 * r + 1, z.shape[ax]), ax) - np.take(z, range(0, z.shape[ax] - 2 * r - 1), ax)) / (2 * r + 1)
            return q
        g = 0.5 * blur(s, 3) + 0.3 * blur(s, 9) + 0.2 * blur(s, 24)
        y, x = np.clip((np.arange(h) + 0.5) / k - 0.5, 0, H - 1.001), np.clip((np.arange(w) + 0.5) / k - 0.5, 0, W - 1.001)
        i, j = y.astype(int), x.astype(int)
        fy, fx = (y - i)[:, None, None], (x - j)[None, :, None]
        g = g[i] * (1 - fy) + g[i + 1] * fy
        g = g[:, j] * (1 - fx) + g[:, j + 1] * fx
        c = 1 - (1 - np.clip(c, 0, 1)) * (1 - np.clip(g * glow, 0, 1))
        a[..., :3] = c ** (1 / 2.2)
        im.pixels.foreach_set(a.ravel())
        im.filepath_raw, im.file_format = path, "JPEG" if path.lower().endswith((".jpg", ".jpeg")) else "PNG"
        im.save(quality=90)
        bpy.data.images.remove(im)
    except Exception as e:
        print(f"JARVIS polish: {e!r}", flush=True)
