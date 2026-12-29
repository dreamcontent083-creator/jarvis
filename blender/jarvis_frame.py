"""JARVIS: метал каркас байшингийн рендер. jarvis_frame.scene3d-ийн JSON-оос: "frame" = нүцгэн төмөр каркас, "house" = модон зурвас өнгөлгөөтэй бэлэн байшин.

Ажиллуулах:  blender -b --factory-startup -P jarvis_frame.py -- scene.json out.png frame|house [day|evening|winter] [preview|final]
Каркас нь зураг, түүвэртэй ижил элементүүдээс, профилийн жинхэнэ огтлолоор. Байшингийн хана, цонх, хучилт нь мөн тэр хүрээнээс. Метр, y=0 нь урд тал.
"""
import json
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jarvis_archviz as A

GROUND = -0.15
CLAD = {"wood": (0.52, 0.29, 0.13), "dark": (0.075, 0.05, 0.036), "white": (0.72, 0.71, 0.68), "grey": (0.27, 0.28, 0.29)}
CHECK = bool(os.environ.get("JARVIS_CHECK"))


# ---------- Төмөр профиль ----------
def section(m):
    """Огтлолын олон өнцөгт (u хажуу тийш, v дээш). Дам нурууны дээд ирмэг v=0."""
    h, b, tw, tf = m["dims"]
    k = m["prof"]
    if k == "IPE":
        return [(-b / 2, -h), (b / 2, -h), (b / 2, tf - h), (tw / 2, tf - h), (tw / 2, -tf), (b / 2, -tf), (b / 2, 0), (-b / 2, 0), (-b / 2, -tf), (-tw / 2, -tf), (-tw / 2, tf - h), (-b / 2, tf - h)]
    if k == "UPN":                       # хана нь муруйн гадна ирмэгт, тавиур дотогш (цагирагт гадагш)
        s = -1 if m["role"] == "ring" else 1
        q = [(0, -h), (b, -h), (b, tf - h), (tw, tf - h), (tw, -tf), (b, -tf), (b, 0), (0, 0)]
        return q if s > 0 else [(-u, v) for u, v in reversed(q)]
    if k == "L":
        t = tw
        return [(0, 0), (b, 0), (b, t), (t, t), (t, b), (0, b)]
    return [(-b / 2, -b / 2), (b / 2, -b / 2), (b / 2, b / 2), (-b / 2, b / 2)]


def sweep(m, verts, faces):
    """Огтлолыг элементийн шугамын дагуу сунгаж нэг том торонд нэмнэ."""
    pts, prof, closed = m["pts"], section(m), m["closed"]
    if closed:
        pts = pts[:-1]
    n, k, base = len(pts), len(prof), len(verts)
    for i, p in enumerate(pts):
        a = pts[i - 1] if i or closed else p
        b = pts[(i + 1) % n] if i < n - 1 or closed else p
        t = [b[j] - a[j] for j in range(3)]
        L = math.sqrt(sum(v * v for v in t))
        t = [v / L for v in t]
        flat = math.hypot(t[0], t[1])
        if flat < 0.05:
            side, up = (1, 0, 0), (0, 1, 0)
        else:
            side = (-t[1] / flat, t[0] / flat, 0)
            up = (-t[2] * t[0] / flat, -t[2] * t[1] / flat, flat)
        for u, v in prof:
            verts.append([p[j] + side[j] * u + up[j] * v for j in range(3)])
    for i in range(n if closed else n - 1):
        a, b = base + i * k, base + ((i + 1) % n) * k
        faces += [(a + q, a + (q + 1) % k, b + (q + 1) % k, b + q) for q in range(k)]
    if not closed:
        faces += [tuple(range(base, base + k))[::-1], tuple(range(base + (n - 1) * k, base + n * k))]


def steel(S, mat, roles=None):
    verts, faces = [], []
    for m in S["members"]:
        if roles is None or m["role"] in roles:
            sweep(m, verts, faces)
    ob = A.mesh("Каркас", verts, faces, mat)
    A.fix_normals(ob)
    return ob


# ---------- Хүрээний туслах ----------
class Ring:
    """Хаалттай хүрээ: дагуух уртаар (s) цэг, гадагш чиглэл авна."""

    def __init__(self, pts):
        self.pts, self.s = pts, [0.0]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            self.s.append(self.s[-1] + math.dist(a, b))
        self.len = self.s[-1]
        n = len(pts)
        dirs = [((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)) for a, b in zip(pts, pts[1:] + pts[:1])]
        self.dirs, self.corner = dirs, []
        for i in range(n):                                  # оройн offset вектор: зэргэлдээ хоёр ирмэгийн
            u, v = dirs[i - 1], dirs[i]
            x, y = u[1] + v[1], -(u[0] + v[0])
            k = 1 + u[0] * v[0] + u[1] * v[1]
            self.corner.append((x / k, y / k))

    def at(self, s, off=0.0):
        """(x, y), шүргэгч."""
        s = min(max(s, 0.0), self.len - 1e-6)
        i = next(i for i in range(len(self.pts)) if self.s[i + 1] > s)
        t = (s - self.s[i]) / (self.s[i + 1] - self.s[i])
        a, b, ca, cb = self.pts[i], self.pts[(i + 1) % len(self.pts)], self.corner[i], self.corner[(i + 1) % len(self.pts)]
        p = [a[j] + ca[j] * off + (b[j] + cb[j] * off - a[j] - ca[j] * off) * t for j in (0, 1)]
        return p, self.dirs[i]

    def off(self, d):
        return [(p[0] + c[0] * d, p[1] + c[1] * d) for p, c in zip(self.pts, self.corner)]

    def cuts(self, a, b):
        """[a, b] доторх оройн байрлалууд, үзүүрүүдтэй."""
        return [a] + [s for s in self.s if a + 1e-4 < s < b - 1e-4] + [b]


def inside(p, ring):
    x, y, c = p[0], p[1], False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def plate(name, pts, z, material, down=False):
    q = [(x, y, z) for x, y in pts]
    return A.mesh(name, q[::-1] if down else q, [tuple(range(len(q)))], material)


def ribbon(R, off, a, b, z0, z1, verts, faces):
    for s0, s1 in zip(R.cuts(a, b), R.cuts(a, b)[1:]):
        (p, _), (q, _) = R.at(s0 + 1e-6, off), R.at(s1 - 1e-6, off)
        k = len(verts)
        verts += [(*p, z0), (*q, z0), (*q, z1), (*p, z1)]
        faces.append((k, k + 1, k + 2, k + 3))


def clad(name, R, z0, z1, M, wins=(), step=0.085):
    """Босоо зурвасан өнгөлгөө, ард нь бараан мембран. wins: [(s0, s1, z0, z1)] нүх."""
    back, bf, sv, sf = [], [], [], []
    marks = sorted({0.0, R.len} | {v for w in wins for v in w[:2]})
    for a, b in zip(marks, marks[1:]):
        w = next((w for w in wins if w[0] <= a + 1e-4 and w[1] >= b - 1e-4), None)
        for lo, hi in ([(z0, z1)] if not w else [(z0, w[2]), (w[3], z1)]):
            if hi - lo > 0.01:
                ribbon(R, 0.20, a, b, lo, hi, back, bf)
    n = int(R.len / step)
    for i in range(n):
        s = (i + 0.5) * R.len / n
        w = next((w for w in wins if w[0] - 0.02 < s < w[1] + 0.02), None)
        p, t = R.at(s, 0.225)
        o = (t[1], -t[0])
        for lo, hi in ([(z0, z1)] if not w else [(z0, w[2]), (w[3], z1)]):
            if hi - lo < 0.02:
                continue
            k = len(sv)
            q = [(p[0] + t[0] * u + o[0] * v, p[1] + t[1] * u + o[1] * v) for u, v in ((-0.029, -0.022), (0.029, -0.022), (0.029, 0.022), (-0.029, 0.022))]
            sv += [(*c, lo) for c in q] + [(*c, hi) for c in q]
            sf += [(k, k + 1, k + 5, k + 4), (k + 1, k + 2, k + 6, k + 5), (k + 2, k + 3, k + 7, k + 6), (k + 3, k, k + 4, k + 7), (k + 4, k + 5, k + 6, k + 7), (k, k + 3, k + 2, k + 1)]
    A.mesh(name + " мембран", back, bf, M["dark"])
    A.fix_normals(A.mesh(name + " зурвас", sv, sf, M["clad"]))


def bar(R, s, off, w, d, z0, z1, verts, faces):
    p, t = R.at(s, off)
    o, k = (t[1], -t[0]), len(verts)
    q = [(p[0] + t[0] * u + o[0] * v, p[1] + t[1] * u + o[1] * v) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    verts += [(*c, z0) for c in q] + [(*c, z1) for c in q]
    faces += [(k, k + 1, k + 5, k + 4), (k + 1, k + 2, k + 6, k + 5), (k + 2, k + 3, k + 7, k + 6), (k + 3, k, k + 4, k + 7), (k + 4, k + 5, k + 6, k + 7), (k, k + 3, k + 2, k + 1)]


def rail(R, a, b, off, z0, z1, d, verts, faces):
    """Хүрээ дагасан хэвтээ хүрээ (цонхны рам)."""
    for s0, s1 in zip(R.cuts(a, b), R.cuts(a, b)[1:]):
        k = len(verts)
        q = [R.at(s0 + 1e-6, off - d / 2)[0], R.at(s1 - 1e-6, off - d / 2)[0], R.at(s1 - 1e-6, off + d / 2)[0], R.at(s0 + 1e-6, off + d / 2)[0]]
        verts += [(*c, z0) for c in q] + [(*c, z1) for c in q]
        faces += [(k, k + 1, k + 5, k + 4), (k + 1, k + 2, k + 6, k + 5), (k + 2, k + 3, k + 7, k + 6), (k + 3, k, k + 4, k + 7), (k + 4, k + 5, k + 6, k + 7), (k, k + 3, k + 2, k + 1)]


def glazing(name, R, wins, M, off, unit=1.7):
    """Шил ба бараан хүрээ."""
    gv, gf, fv, ff = [], [], [], []
    for a, b, z0, z1 in wins:
        ribbon(R, off, a, b, z0, z1, gv, gf)
        n = max(1, round((b - a) / unit))
        for i in range(n + 1):
            bar(R, min(max(a + (b - a) * i / n, a + 0.03), b - 0.03), off, 0.055, 0.09, z0, z1, fv, ff)
        rail(R, a, b, off, z0, z0 + 0.06, 0.09, fv, ff), rail(R, a, b, off, z1 - 0.06, z1, 0.09, fv, ff)
    if gv:
        A.mesh(name + " шил", gv, gf, M["glass"])
        A.fix_normals(A.mesh(name + " хүрээ", fv, ff, M["frame"]))


def reveals(R, wins, M):
    """Цонхны нүхний хажуу, дээд, доод хацар: өнгөлгөөнөөс шил хүртэл."""
    v, f = [], []
    for a, b, z0, z1 in wins:
        for s in (a, b):
            p, q = R.at(s, 0.25)[0], R.at(s, 0.0)[0]
            k = len(v)
            v += [(*p, z0), (*q, z0), (*q, z1), (*p, z1)]
            f.append((k, k + 1, k + 2, k + 3))
        rail(R, a, b, 0.125, z0 - 0.02, z0, 0.26, v, f), rail(R, a, b, 0.125, z1, z1 + 0.02, 0.26, v, f)
    if v:
        A.mesh("Цонхны хацар", v, f, M["frame"])


# ---------- Байшин ----------
def house(S, M, P):
    n, H = S["n"], S["H"]
    low = -0.55                                              # хучилтын доод тал: шал, дам нуруу, дулаалга
    st, sl = [Ring(o) for o in S["storeys"]], [None] + [Ring(o) for o in S["slabs"]]
    z = [k * H for k in range(n + 1)]
    plate("Суурь", st[0].off(0.15), 0.0, M["stone"])
    v, f = [], []
    ribbon(st[0], 0.15, 0, st[0].len, GROUND, 0.0, v, f)
    A.mesh("Цоколь", v, f, M["stone"])
    plate("1-р давхрын шал", st[0].off(-0.05), 0.012, M["floor"])
    # 1-р давхар: шилэн хана, ар талдаа битүү модон хэсэг
    ys = [p[1] for p in st[0].pts]
    split = min(ys) + (max(ys) - min(ys)) * 0.72
    n0 = max(8, round(st[0].len / 1.5))
    solid, glass = [], []
    for i in range(n0):
        a, b = st[0].len * i / n0, st[0].len * (i + 1) / n0
        (solid if st[0].at((a + b) / 2)[0][1] > split else glass).append((a, b, 0.02, H + low))
    glazing("1-р давхар", st[0], glass, M, 0.0, 1.5)
    if solid:
        v, f = [], []
        for a, b, z0, z1 in solid:
            ribbon(st[0], 0.02, a, b, z0, z1, v, f)
        A.mesh("Битүү хана", v, f, M["dark"])
    steel(S, M["steel"], ("col",))
    for k in range(1, n + 1):
        roof = k == n
        clad(f"Хучилт {k}", sl[k], z[k] + low, z[k] + (0.35 if roof else 0.05), M)
        plate("Доод өнгөлгөө", sl[k].off(0.2), z[k] + low + 0.01, M["soffit"], True)
        plate("Дээд тал", sl[k].off(0.19), z[k] + (0.05 if roof else 0.0), M["roof"] if roof else M["deck"])
        if not roof:
            plate("Шал", st[k].off(-0.02), z[k] + 0.015, M["floor"])
            wins = [(a, b, z[k] + max(0.06, c), min(z[k] + d, z[k + 1] + low)) for a, b, c, d in S["windows"][k]]
            clad(f"{k + 1}-р давхар", st[k], z[k] + 0.05, z[k + 1] + low, M, wins)
            glazing(f"{k + 1}-р давхар", st[k], wins, M, 0.05)
            reveals(st[k], wins, M)
            terrace(sl[k], st[k], z[k], M)
        if roof:
            for c, r, _ in S["holes"][k - 1]:
                A.cylinder("Гэрлийн цагираг", (*c, z[k]), r + 0.12, 0.42, M["frame"], 48)
                A.cylinder("Гэрлийн шил", (*c, z[k] + 0.42), r, 0.05, M["glass"], 48)
    # дотор тал: цагаан цөм хана, таазны гэрэл
    xs = [p[0] for p in st[0].pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    for k in range(n):
        ring = S["storeys"][k]
        cx, cy = (x0 + x1) / 2, y0 + (y1 - y0) * 0.6
        w, d = (x1 - x0) * 0.3, 0.2
        if inside((cx - w / 2, cy), ring) and inside((cx + w / 2, cy), ring):
            A.box("Дотор хана", cx - w / 2, cy, z[k] + 0.01, w, d, H + low, M["iwall"])
        rnd = random.Random(k)
        for i in range(6):
            p = (x0 + (x1 - x0) * (i + 0.5) / 6, y0 + (y1 - y0) * rnd.uniform(0.25, 0.75))
            if inside(p, ring):
                bpy.ops.object.light_add(type="AREA", location=(*p, z[k + 1] + low - 0.05))
                lamp = bpy.context.active_object.data
                lamp.energy, lamp.size, lamp.color = (25.0 + P["interior"] * 0.6), 0.9, (1.0, 0.80, 0.58)


def terrace(slab, storey, z, M):
    """Ухарсан давхрын өмнөх дэнж: шилэн хашлага."""
    n = max(20, int(slab.len / 0.25))
    keep = []
    for i in range(n):
        s = slab.len * (i + 0.5) / n
        p = slab.at(s, 0.0)[0]
        far = min(math.dist(p, storey.at(storey.len * j / 200, 0.0)[0]) for j in range(200))
        keep.append(far > 0.35 and not inside(p, storey.pts))
    runs, start = [], None
    for i in range(n + 1):
        on = i < n and keep[i]
        if on and start is None:
            start = i
        elif not on and start is not None:
            runs.append((slab.len * start / n, slab.len * i / n, z + 0.05, z + 1.1))
            start = None
    glazing("Хашлага", slab, [r for r in runs if r[1] - r[0] > 0.6], M, 0.05, 1.5)


# ---------- Орчин ----------
def tree(name, M, seed, h):
    """Навч бүр нь жижиг хавтгай: ойроос ч мод шиг харагдана. Нэг тор, олон хуулбар."""
    rnd = random.Random(seed)
    v, f = [], []
    blobs = [(rnd.uniform(-0.21, 0.21) * h, rnd.uniform(-0.21, 0.21) * h, h * rnd.uniform(0.3, 0.9), h * rnd.uniform(0.12, 0.2)) for _ in range(17)]
    for _ in range(1500 if CHECK else 20000):
        bx, by, bz, r = rnd.choice(blobs)
        a, c = rnd.uniform(0, 6.283), rnd.uniform(-1, 1)
        q = r * rnd.uniform(0.55, 1.0)
        k = math.sqrt(1 - c * c)
        p = (bx + q * k * math.cos(a), by + q * k * math.sin(a), bz + q * c * 0.85)
        u = [rnd.gauss(0, 1) for _ in range(3)]
        w = [rnd.gauss(0, 1) for _ in range(3)]
        e = rnd.uniform(0.05, 0.09) * (2.2 if CHECK else 1.0)
        lu, lw = math.sqrt(sum(x * x for x in u)), math.sqrt(sum(x * x for x in w))
        b = len(v)
        v += [[p[j] + e * (s * u[j] / lu + t * w[j] / lw * 0.6) for j in range(3)] for s, t in ((-1, 0), (0, -1), (1, 0), (0, 1))]
        f.append((b, b + 1, b + 2, b + 3))
    leaves = A.mesh(name, v, f, M["leaves"])
    trunk = A.cylinder(name + " их бие", (0, 0, 0), h * 0.026, h * 0.55, M["bark"], 9)
    return leaves, trunk


def place(obs, x, y, turn, k):
    for ob in obs:
        c = bpy.data.objects.new(ob.name, ob.data)
        bpy.context.scene.collection.objects.link(c)
        a, b = math.cos(turn), math.sin(turn)
        lx, ly, lz = ob.location
        c.location = (x + (lx * a - ly * b) * k, y + (lx * b + ly * a) * k, GROUND + lz * k)
        c.rotation_euler, c.scale = (0, 0, turn), (k, k, k)


def grass(M, zone, blocked):
    """1x1 м талбайн өвсийг олон хувилж тавина."""
    rnd, v, f = random.Random(3), [], []
    for _ in range(250 if CHECK else 1300):
        x, y, h, a, l = rnd.random(), rnd.random(), rnd.uniform(0.035, 0.075), rnd.uniform(0, 6.283), rnd.uniform(-0.02, 0.02)
        dx, dy, b = math.cos(a) * 0.004, math.sin(a) * 0.004, len(v)
        v += [(x - dx, y - dy, 0), (x + dx, y + dy, 0), (x + l, y + l * 0.6, h)]
        f.append((b, b + 1, b + 2))
    src = A.mesh("Өвс", v, f, M["blade"])
    x0, y0, x1, y1 = zone
    for i in range(int(x0), int(x1)):
        for j in range(int(y0), int(y1)):
            if not blocked(i + 0.5, j + 0.5):
                c = bpy.data.objects.new("Өвс", src.data)
                bpy.context.scene.collection.objects.link(c)
                c.location, c.rotation_euler = (i + 0.5, j + 0.5, GROUND), (0, 0, rnd.randrange(4) * math.pi / 2)
                c.location.x += -0.5 * math.cos(c.rotation_euler.z) + 0.5 * math.sin(c.rotation_euler.z)
                c.location.y += -0.5 * math.sin(c.rotation_euler.z) - 0.5 * math.cos(c.rotation_euler.z)
    bpy.data.objects.remove(src)


def surroundings(S, M, P, mode):
    L, B = S["L"], S["B"]
    big = 160
    A.box("Газар", -big, -big, GROUND - 0.05, 2 * big + L, 2 * big + B, 0.05, M["ground"])
    rnd = random.Random(11)
    if mode == "frame":                          # барилгын талбай: бетон суурь, шороо
        A.box("Талбай", -4, -4, GROUND - 0.02, L + 8, B + 8, 0.03, M["soil"])
        plate("Суурийн хавтан", Ring(S["storeys"][0]).off(0.25), -0.01, M["slab"])
        v, f = [], []
        R = Ring(S["storeys"][0])
        ribbon(R, 0.25, 0, R.len, GROUND, -0.01, v, f)
        A.mesh("Суурийн ирмэг", v, f, M["slab"])
        for x, y in S["cols"]:
            A.box("Суурийн хавтан", x - 0.18, y - 0.18, -0.01, 0.36, 0.36, 0.02, M["steel"])
    else:
        A.box("Явган зам", L * 0.52, -9.5, GROUND, 2.4, 9.5 + 2.0, 0.05, M["path"])
        A.box("Дэнж", -1.2, -2.6, GROUND, L + 2.4, 2.6 + B + 1.0, 0.045, M["path"])
        A.box("Усан сангийн хүрээ", L + 3.0, -5.5, GROUND, 4.2, B * 0.8 + 6.4, 0.09, M["path"])
        A.box("Ус", L + 3.35, -5.15, GROUND + 0.03, 3.5, B * 0.8 + 5.7, 0.07, M["water"])
    if P["snow"]:
        kinds = []
    else:
        kinds = [tree(f"Мод {i}", M, i, h) for i, h in enumerate((6.5, 8.0, 5.2))]
        spots = [(-7.5, 4.0), (-10, B * 0.8), (-6, B + 6), (L + 12, B * 0.5), (L + 11, B + 3)] + [(-24 + i * (L + 48) / 13 + rnd.uniform(-1.2, 1.2), B + 13 + rnd.uniform(-2, 5)) for i in range(14)]
        spots += [(L + 18 + rnd.uniform(-2, 4), -4 + i * 4.5) for i in range(6)] + [(-19 + rnd.uniform(-4, 2), -2 + i * 4.5) for i in range(6)]
        back = [(-70 + i * 4.2 + rnd.uniform(-1.5, 1.5), B + 30 + rnd.uniform(-4, 8)) for i in range(int((L + 150) / 4.2))]
        back += [(sx + rnd.uniform(-4, 4), -20 + i * 4.5) for sx in (-46, L + 46) for i in range(12)]
        for x, y in back if not CHECK else ():                                        # алсын мод: тэнгэрийн хаяаг халхална
            place(kinds[rnd.randrange(3)], x, y, rnd.uniform(0, 6.28), rnd.uniform(1.1, 1.7))
        for i, (x, y) in enumerate(spots):
            place(kinds[i % 3], x, y, rnd.uniform(0, 6.28), rnd.uniform(0.85, 1.3))
        for q in kinds:
            for ob in q:
                bpy.data.objects.remove(ob)
        pad = Ring(S["slabs"][0])
        if mode == "house":
            grass(M, (-16, -20, L + 22, 3), lambda x, y: L * 0.52 - 0.5 < x < L * 0.52 + 2.9 and -10 < y < 0.5 or -1.7 < x < L + 1.7 and y > -3.1 or L + 2.5 < x < L + 7.7 and y > -6.0 or inside((x, y), pad.pts))


def materials(S, P):
    M = A.materials(P)
    c = CLAD.get(S["clad"], CLAD["wood"])
    M.update({
        "clad": A.mat("Модон зурвас", c, 0.55 if S["clad"] != "grey" else 0.35, metal=0.6 if S["clad"] == "grey" else 0.0, noise_var=0.35 if S["clad"] in ("wood", "dark") else 0.05),
        "soffit": A.mat("Доод өнгөлгөө", tuple(min(1, v * 1.05) for v in c), 0.55, noise_var=0.25), "dark": A.mat("Бараан мембран", (0.018, 0.017, 0.016), 0.8),
        "steel": A.mat("Будсан ган", (0.045, 0.13, 0.25), 0.38, metal=0.15), "stone": A.mat("Цоколь", (0.30, 0.30, 0.29), 0.8, bump=0.1), "deck": A.mat("Дэнжийн банз", (0.36, 0.26, 0.17), 0.6, noise_var=0.3),
        "soil": A.mat("Шороо", (0.30, 0.235, 0.165), 0.95, bump=0.5, noise_var=0.35), "water": A.mat("Ус", (0.03, 0.20, 0.25), 0.03, metal=0.1, bump=0.03),
        "blade": A.mat("Өвс", (0.13, 0.27, 0.05), 0.6), "roof": A.mat("Хавтгай дээвэр", (0.9, 0.92, 0.95) if P["snow"] else (0.2, 0.2, 0.2), 0.8),
    })
    if not P["snow"]:
        M["ground"] = A.mat("Зүлэг", (0.095, 0.17, 0.035), 0.95, bump=0.4, noise_var=0.35)
        M["leaves"] = A.mat("Навч", (0.075, 0.15, 0.03), 0.6)
    M["glass"] = window_glass()
    return M


def window_glass():
    """Цонхны нимгэн шил: гэрлийг нэвтрүүлж, өнцгөөс хамаарч тэнгэр, модыг ойлгоно (хугаралгүй тул шуугиан бага)."""
    m = bpy.data.materials.new("Цонхны шил")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, mix, tr, gl, fr = (nt.nodes.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeFresnel"))
    tr.inputs["Color"].default_value = (0.62, 0.68, 0.70, 1)
    gl.inputs["Roughness"].default_value = 0.01
    fr.inputs["IOR"].default_value = 1.9
    nt.links.new(fr.outputs[0], mix.inputs[0]), nt.links.new(tr.outputs[0], mix.inputs[1]), nt.links.new(gl.outputs[0], mix.inputs[2]), nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def camera(S, mode, aspect=16 / 9, rise=0.42):
    """frame: дээрээс ташуу, каркас бүхэлдээ. house: хүний нүдний өндрөөс, босоо шугам шулуун."""
    from mathutils import Vector
    L, B, top = S["L"], S["B"], S["n"] * S["H"] + 0.4
    cam = bpy.data.cameras.new("Камер")
    ob = bpy.data.objects.new("Камер", cam)
    sc = bpy.context.scene
    sc.collection.objects.link(ob)
    sc.camera = ob
    cam.sensor_width = 36
    cam.clip_end = 500
    c = Vector((L / 2, B / 2, top * 0.47))
    pts = [Vector((x, y, z)) for x in (0, L) for y in (0, B) for z in (GROUND, top)]
    if mode == "frame":
        cam.lens = 32
        d = Vector((-0.52, -0.85, rise)).normalized()
    else:
        cam.lens = 26
        d = Vector((0.50, -0.866, 0)).normalized()
    hx = 0.5 * cam.sensor_width / cam.lens
    hy = hx / aspect
    dist = 6.0
    fwd = -d
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd)
    while dist < 200:                                          # бүх булан 86 %-ийн дотор багтах хамгийн ойр зай
        eye = c + d * dist
        if mode == "house":
            eye.z = 1.55
        rel = [p - eye for p in pts]
        dep = [r.dot(fwd) for r in rel]
        if min(dep) > 1:
            xs, ys = [r.dot(right) / k for r, k in zip(rel, dep)], [r.dot(up) / k for r, k in zip(rel, dep)]
            if max(xs) - min(xs) < 2 * hx * 0.80 and max(ys) - min(ys) < 2 * hy * (0.84 if mode == "frame" else 0.72):
                break
        dist += 0.25
    ob.location = eye
    ob.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    cam.shift_x = (max(xs) + min(xs)) / 2 / (2 * hx)
    cam.shift_y = (max(ys) + min(ys)) / 2 / (2 * hx) + (0.0 if mode == "frame" else 0.015)


def main(argv):
    path, out, mode = argv[:3]
    preset, quality = (argv + ["day", "preview"][len(argv) - 3:])[3:5]
    with open(path, encoding="utf-8") as f:
        S = json.load(f)
    A.clear()
    P = dict(A.PRESETS.get(preset, A.PRESETS["day"]))
    if preset == "day":
        P["sun_rot"], P["sun_elev"], P["sun_strength"], P["exposure"] = 232 if mode == "frame" else 305, 42, 4.6, -0.5
    M = materials(S, P)
    if mode == "frame":
        steel(S, M["steel"])
    else:
        house(S, M, P)
    surroundings(S, M, P, mode)
    A.world(P)
    camera(S, mode)
    device = A.setup_render(quality, P)
    if quality != "final" and not CHECK:
        bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1280, 720
        bpy.context.scene.cycles.samples = 64
    bpy.context.scene.render.filepath = out
    print(f"JARVIS_ARCHVIZ device={device} mode={mode}", flush=True)
    bpy.ops.render.render(write_still=True)
    print("JARVIS_ARCHVIZ_DONE " + out, flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if args:
        main(args)
