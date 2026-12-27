"""JARVIS: өлгүүртэй бодит хувцас (Blender дотор). garments.npz-ийг bake_garments.py даавууны физикээр нэг удаа бодсон.

Нэг загварыг олон газар тавихдаа торыг хуулахгүй, Blender-ийн холбоос (instance) болгоно: 100 хувцастай дэлгүүр санах ойд
арваад загварынх л байна. jarvis_shop3d.py дуудна.
"""
import math
import os
import random

import numpy as np

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "garments.npz")
G, _data, _mesh = {}, None, {}
rnd = random.Random(23)
# төрөл: (даавууны сонголт, өнгөнүүд, өлгүүрийн хагас өргөн, уналт)
KINDS = {
    "shirt": (("cotton",), ("F2F0EB", "E6EAEE", "C9D3DE", "D8CDBD", "2C2D31", "8FA1B3"), 0.105, 0.026), "shirt2": (("cotton", "denim"), ("EFEBE3", "6F8296", "B9A78F", "7A7F6B", "D9C7BC"), 0.105, 0.026),
    "blouse": (("silk",), ("EFE6DA", "D9BFB2", "C7A98F", "33302F", "B8BFB3", "F4F1EC"), 0.105, 0.026), "tee": (("jersey",), ("F3F1ED", "2A2A2C", "B9B2A6", "8C8478", "56604F", "D8C8B6"), 0.105, 0.026),
    "knit": (("knit",), ("E8DFD0", "C5AC8C", "8A6B52", "3B3A3B", "A7A59C", "6E7566"), 0.105, 0.026), "blazer": (("wool",), ("2E2F34", "8B7760", "C8B79F", "5B5A58", "3C4350"), 0.105, 0.022),
    "coat": (("wool",), ("B99A74", "2B2A2C", "D6C8B2", "6D6A66", "7C5A41"), 0.105, 0.022), "dress": (("silk", "cotton"), ("2A282A", "C9A791", "E9DFD0", "7C8472", "8E4A3E", "D9C9BC"), 0.138, 0.018),
    "trousers": (("wool", "cotton", "denim"), ("2D2E32", "BFAE95", "6A665F", "4A5A6E", "E3DACB"), 0.17, 0.0), "skirt": (("silk", "wool"), ("3A3738", "C3A58B", "D9CDBB", "707864"), 0.15, 0.0)}
SHORT = ("shirt", "blouse", "blazer", "tee", "knit", "shirt2", "trousers", "blazer", "skirt")
LONG = ("coat", "dress", "coat", "dress", "trousers")

# манекен: [(z, x, y, rx, ry)], урд нь +y. Хувцсыг bake_garments.py яг энэ бие дээр өмсгөж унжуулсан тул өөрчилбөл дахин бодно
NECK, WAIST = 1.465, 1.05                                              # хувцасны эх цэгийн (хүзүү, мөрний огтлолцол) өндөр
TORSO = [(1.485, 0, 0, 0.055, 0.056), (1.455, 0, 0, 0.09, 0.063), (1.43, 0, 0, 0.155, 0.072), (1.39, 0, 0, 0.19, 0.085), (1.27, 0, 0.012, 0.16, 0.112), (1.17, 0, 0.005, 0.135, 0.095),
         (1.07, 0, 0, 0.118, 0.085), (0.96, 0, 0, 0.155, 0.1), (0.86, 0, -0.01, 0.168, 0.112), (0.78, 0, 0, 0.15, 0.1), (0.74, 0, 0, 0.12, 0.08)]
HEAD = [(1.79, 0, 0, 0.004, 0.004), (1.78, 0, 0, 0.035, 0.045), (1.755, 0, 0, 0.06, 0.078), (1.7, 0, 0.004, 0.073, 0.094), (1.64, 0, 0.012, 0.064, 0.084), (1.595, 0, 0.018, 0.05, 0.066), (1.56, 0, 0.008, 0.047, 0.05), (1.52, 0, 0.002, 0.05, 0.052), (1.48, 0, 0, 0.056, 0.057)]
LEG = [(0.84, 0.08, 0, 0.08, 0.095), (0.6, 0.085, 0.01, 0.06, 0.068), (0.47, 0.09, 0.012, 0.045, 0.05), (0.36, 0.092, -0.005, 0.047, 0.055), (0.12, 0.095, 0, 0.027, 0.032), (0.05, 0.095, 0.03, 0.032, 0.07), (0.012, 0.095, 0.045, 0.036, 0.1)]
ARM = [(1.418, 0.168, 0, 0.004, 0.006), (1.41, 0.17, 0, 0.024, 0.03), (1.385, 0.18, 0, 0.038, 0.043), (1.3, 0.212, 0, 0.04, 0.042), (1.12, 0.238, 0.01, 0.031, 0.034), (0.92, 0.25, 0.05, 0.022, 0.025), (0.8, 0.245, 0.075, 0.018, 0.035), (0.72, 0.245, 0.08, 0.006, 0.01)]
WORN = (("w_coat", "w_trousers"), ("w_dress",), ("w_blazer", "w_trousers"), ("w_knit", "w_trousers"), ("w_shirt", "w_trousers"))


def smooth(rows, n=6):
    """Хэрчмүүдийн хооронд Catmull-Rom гөлгөр муруй."""
    r = np.array(rows, float)
    e = np.vstack([r[0], r, r[-1]])
    out = []
    for i in range(1, len(e) - 2):
        for t in (np.arange(n) / n):
            out.append(0.5 * (2 * e[i] + (e[i + 1] - e[i - 1]) * t + (2 * e[i - 1] - 5 * e[i] + 4 * e[i + 1] - e[i + 2]) * t * t + (3 * e[i] - e[i - 1] - 3 * e[i + 1] + e[i + 2]) * t ** 3))
    return [tuple(q) for q in out] + [tuple(r[-1])]


def use(ns):
    G.update(ns)


def ready():
    global _data
    if _data is None:
        try:
            with np.load(FILE) as z:
                _data = {k: z[k] for k in z.files}
        except Exception as x:
            print(f"JARVIS_ROOM garments: {x!r}", flush=True)
            _data = {}
    return bool(_data)


def height(name):
    return -_data[name + ".v"][:, 2].min() / 2e4


def mesh(name, cloth, button, below=None):
    """Загвар + материалын нэг тор (дахин ашиглана)."""
    import bpy
    k = (name, cloth, button, below)
    if k not in _mesh:
        v, f, uv = _data[name + ".v"] / 2e4, _data[name + ".f"].astype(int), _data[name + ".uv"] / 2e4
        if below is not None:                             # дээрээс нь өмссөн хувцсанд далдлагдсан хэсгийг зурахгүй
            f = f[v[f[:, :3], 2].max(1) < below]
        me = bpy.data.meshes.new("garment_" + name)
        me.from_pydata(v.tolist(), [], f[:, :3].tolist())
        lay = me.uv_layers.new(name="UV")
        lay.data.foreach_set("uv", uv[f[:, :3].ravel()].astype(np.float32).ravel())
        me.polygons.foreach_set("material_index", f[:, 3].astype(np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        at = me.attributes.new("var", "FLOAT_COLOR", "FACE")
        at.data.foreach_set("color", np.tile(np.array((1, 1, 1, 0), np.float32), len(f)))
        for m in (cloth, button):
            me.materials.append(G["mat"](m))
        _mesh[k] = me
    return _mesh[k]


def place(T, name, u, v, z, turn=0.0, cloth=None, button="satin:3A3430", k=(1, 1, 1), tilt=0.0, below=None):
    """Хувцсыг тавина: (u, v, z) = хүзүүний төв. turn = 0 бол нүүр нь +v, 90° бол +u руу. tilt: хажуу тийш хазайлт."""
    import bpy
    from mathutils import Matrix
    o0 = np.array(T(0, 0, 0), float)
    U, V, Z = (np.array(T(*a), float) - o0 for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    c, s = math.cos(turn), math.sin(turn)
    front = V * c + U * s                                   # загварын -y (урд)
    y = -front
    x = np.cross(y, Z)                                      # баруун гарын систем: толин эргэлт үүсэхгүй
    x, zz = x * math.cos(tilt) + Z * math.sin(tilt), Z * math.cos(tilt) - x * math.sin(tilt)
    p = np.array(T(u, v, z), float)
    ob = bpy.data.objects.new("garment_" + name, mesh(name, cloth, button, below))
    ob.matrix_world = Matrix([[x[i] * k[0], y[i] * k[1], zz[i] * k[2], p[i]] for i in range(3)] + [[0, 0, 0, 1]])
    bpy.context.scene.collection.objects.link(ob)


def shoulder(name, half, n=6, r=0.0075):
    """Өлгүүрийн муруй: мөрний даавууны доод талаар, хувцсыг нэвт гарахгүй. [(0..1, z)] төвөөс үзүүр хүртэл."""
    v = _data[name + ".v"] / 2e4
    top = v[(v[:, 2] > -0.1) & (np.abs(v[:, 1]) < 0.02)]

    def under(x):
        z = []
        for s in (-1, 1):                                 # хоёр мөрний намхан нь
            q = top[np.abs(top[:, 0] - s * x) < 0.009]
            if len(q):
                z.append(q[:, 2].min())
        return max(-0.045, (min(z) if z else -0.03) - r - 0.005)
    x0 = 0.118 if name == "dress" else 0.095                             # захын дотор талд мөр байхгүй: шулуун үргэлжлүүлнэ
    a, b = under(x0), under(half)
    rise = max(0.0, (a - b) / max(half - x0, 0.01))
    return [(i / n, under(half * i / n) if half * i / n >= x0 else a + min(0.012, rise * (x0 - half * i / n))) for i in range(n + 1)]


def hanger(T, u, v, bar, z, half, drop, turn, wood, name=None):
    """Өлгүүр: мөрний муруй мод (эсвэл хар нимгэн), ган дэгээ. bar: саваан төв, z: хүзүүний төв."""
    c, s = math.cos(turn), math.sin(turn)
    at = lambda a, b=0.0: (u - c * a + s * b, v + s * a + c * b)
    pts = [(-1 + i / 6) for i in range(13)]
    fit = shoulder(name, half) if name and drop else None
    arm = [(*at(a * half), z + (fit[abs(i - 6)][1] if fit else 0.016 if not drop else -0.012 - drop * abs(a) ** 1.3)) for i, a in enumerate(pts)]
    G["path"](wood, arm, 0.007 if wood != "steel" else 0.0028, T)
    r = 0.0165
    hook = [(*at(0), arm[6][2]), (*at(0), bar - 0.03)] + [(*at(0, -r * math.sin(t) * 1.0), bar + 0.0 + -r * math.cos(t)) for t in (0.0, 0.7, 1.4, 2.1, 2.8, 3.5, 4.1)]
    G["path"]("steel", hook, 0.0017, T)
    if drop == 0.0:                                       # өмд, юбка: хавчаар
        for a in (-0.76, 0.76):
            q = at(a * half)
            G["path"]("steel", [(*q, z + 0.016), (*q, z - 0.045)], 0.006, T)


def hang(T, a, b, v, bar, long, tones=None, room=0.5):
    """a..b зайд хувцсыг өлгөнө. long: доош гарах зай (м), room: гүний дагуух зай (өлгүүрийн өргөн)."""
    if not ready():
        return False
    names = [n for n in (LONG if long > 0.95 else SHORT) if n + ".v" in _data and height(n) + 0.075 < long * 1.13 or n == "trousers" and long < 0.95]
    names = [n for n in names if n + ".v" in _data] or ["tee"]
    wood, u, last = rnd.choice(("wood:C9A06E", "wood:5A3E2B", "satin:1D1C1C")), a + 0.02, None
    face = rnd.choice((1, 1, -1))
    while u < b - 0.02:
        name = rnd.choice([n for n in names if n != last] or names)
        last = name
        kinds, colors, half, drop = KINDS[name]
        cl, col, th = rnd.choice(kinds), rnd.choice(colors), {"coat": 0.078, "blazer": 0.07, "knit": 0.064}.get(name, 0.052)
        if cl == "denim":
            col = rnd.choice(("4A5E78", "2E3B4E", "8296AB"))
        for i in range(rnd.randint(2, 4)):                # нэг загвараас размерээр нь хэд хэдээр
            if u > b - 0.02:
                break
            w = min(1.0, room / 0.56) * rnd.uniform(0.97, 1.02)
            kz = min(1.0, (long + 0.05) / (height(name) + 0.075)) if name != "trousers" or long > 0.95 else 1.0
            turn = face * (math.pi / 2 + rnd.uniform(-0.13, 0.13))
            z = bar - 0.075
            if name == "trousers" and long < 0.95:
                folded(T, u, v, bar, cl + ":" + col, half, turn, wood)
            else:
                place(T, name, u, v, z, turn, cl + ":" + col, "satin:" + ("2A2624" if col > "6" else "CFC6B8"), (w, 0.8 * th / 0.06, kz), rnd.uniform(-0.012, 0.012))
                hanger(T, u, v, bar, z, half * w, drop, turn, wood, name)
            u += th * rnd.uniform(0.95, 1.3)
        u += rnd.uniform(0.01, 0.05)
    return True


def dressed(T, u, v, body, kind=None):
    """Манекен: гөлгөр бие, өөр дээр нь унжуулсан хувцас. Нүүр нь +v."""
    fit = WORN[(rnd.randrange(len(WORN)) if kind is None else kind) % len(WORN)]
    long, legs = fit[0] != "w_dress", "w_trousers" in fit

    def limb(rows, sx=1, n=36, lo=0.0, hi=9.0):             # хувцасны доорх хэсгийг зурахгүй: цухуйхгүй
        r = [q for q in smooth(rows) if lo <= q[0] <= hi]
        k = len(r) - 1

        def at(a, b):
            z, x, y, rx, ry = r[min(k, int(round(b * k)))]
            an = 2 * math.pi * a
            return T(u + sx * (x + rx * math.cos(an)), v + y + ry * math.sin(an), z)
        G["sheet"](body, at, n, k, 0.8, abs(r[0][0] - r[-1][0]))
    limb(TORSO, 1, 48, 1.0 if legs else 0.0)
    limb(HEAD, 1, 40)
    for s in (-1, 1):
        limb(LEG, s, 28, 0.0, 0.3 if legs else 9.0)
        limb(ARM, s, 24, 0.0, 1.05 if long else 9.0)
    for name in fit:
        if name + ".v" not in _data:
            continue
        kinds, colors, *_ = KINDS[name[2:]]
        cl, col = kinds[0], rnd.choice(colors)
        if name == "w_trousers":
            cl, col = rnd.choice((("wool", "2D2E32"), ("cotton", "C9BBA4"), ("denim", "3F5068"), ("wool", "6A665F")))
        place(T, name, u, v, NECK if name != "w_trousers" else WAIST, 0.0, cl + ":" + col, "satin:" + ("2A2624" if col > "6" else "CFC6B8"), (0.96, 0.93, 1) if name == "w_trousers" else (1, 1, 1),
              below={"w_coat": 0.55, "w_knit": 0.91, "w_shirt": 0.845}.get(fit[0], 0.83) - WAIST if name == "w_trousers" else None)


def folded(T, u, v, bar, cloth, half, turn, wood):
    """Өлгүүрийн хөндлөвч дээр хоёр нугалсан өмд."""
    c, s = math.cos(turn), math.sin(turn)
    z = bar - 0.075
    hanger(T, u, v, bar, z, 0.195, 0.045, turn, wood)
    low = z - 0.115
    G["path"](wood, [(u - c * a, v + s * a, low + (0.058 if abs(a) > 0.15 else 0)) for a in (-0.19, -0.14, 0.14, 0.19)], 0.0045, T)
    f0 = rnd.uniform(0, 6.28)
    d1, d2 = rnd.uniform(0.46, 0.5), rnd.uniform(0.5, 0.54)
    for lay, r in enumerate((0.0065, 0.011)):             # хоёр шуумаг
        ha, hb = d1 - 0.012 * lay, d2 - 0.012 * lay

        def at(a, b, r=r, ha=ha, hb=hb):
            x, t = (a - 0.5) * 2 * 0.118, b * (ha + hb)
            q, h = (-1, ha - t) if t < ha else (1, t - ha)
            y = q * r * min(1.0, h / 0.012) ** 0.5 + 0.004 * min(1, h / 0.25) * math.sin(9 * x / 0.118 + f0 + q)
            zz = low + 0.0045 + r * (1 - min(1.0, h / 0.012)) ** 2 - h
            x2 = x * (1 + 0.12 * h / 0.5)
            return T(u - c * x2 + s * y, v + s * x2 + c * y, zz)
        G["sheet"](cloth, at, 24, 72, 0.24, 1.0)
