"""JARVIS: өлгүүрт өлгөөтэй хувцсыг (цамц, футболк, сүлжмэл, пиджак, пальто, даашинз, өмд) Blender-ийн даавууны физикээр НЭГ удаа
бодож blender/garments.npz болгоно.

Хөгжүүлэгчийн хэрэгсэл: хэрэглэгчийн компьютерт ажиллахгүй, рендер зөвхөн бэлэн garments.npz-ийг уншина (jarvis_garment.py).
    python bake_garments.py гарах_хавтас нэр [нэр ...]      # нэр бүрийг <хавтас>/<нэр>.npz болгоно
    python bake_garments.py гарах_хавтас w_trousers_coat w_coat b_coat     # манекен: өмд, дээд хувцас, бие (MPFB_DATA, GARMENT_RAW=1)
    python bake_garments.py --join гарах_хавтас garments.npz
Эсгүүр: x өргөн (баруун +), z доош хасах, мөр, хүзүүний огтлолцол z = 0. Урд тал нь y < 0.
"""
import math
import os
import random
import sys

import bpy                                                  # bmesh-ээс түрүүнд (pip-ийн bpy)
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bake_soft as BS                                      # noqa: E402

STEP = 0.0125
RAW = os.environ.get("GARMENT_RAW")                       # физикийн үр дүнг хадгалж, чимэглэлийг дахин бодохгүй турших


# ---------------------------------------------------------------- эсгүүр
def curve(pts, step=STEP):
    """Хугарсан шугамыг жигд алхмаар хуваана (төгсгөлийн цэг орохгүй)."""
    out = []
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        n = max(1, round(math.hypot(x1 - x0, z1 - z0) / step))
        out += [(x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n) for i in range(n)]
    return out


def bez(a, b, c, n=8):
    return [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * b[0] + t * t * c[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * b[1] + t * t * c[1]) for t in (i / n for i in range(n + 1))]


def top(neck=0.078, tip=(0.212, -0.047), chest=0.25, hem=0.25, length=0.72, sleeve=0.58, ang=28, arm=0.185, cuff=0.105, drop=0.085, back=0.018, v=0.0, tail=0.0, waist=None, pit=None):
    """Дээгүүр хувцасны баруун тал: (оёдлын шугамууд, урд захын ирмэг, ар захын ирмэг, доод ирмэг, ханцуйн ам)."""
    n0, tp = (neck, 0.0), tip
    s, c = math.sin(math.radians(ang)), math.cos(math.radians(ang))
    pit = pit or (chest, tip[1] - arm - 0.03)
    seams, open_ = [bez(n0, ((n0[0] + tp[0]) / 2, tp[1] * 0.42), tp, 6)], []
    if sleeve:
        out = (tp[0] + sleeve * s, tp[1] - sleeve * c)
        inn = (out[0] - cuff * c, out[1] - cuff * s)
        k = (tp[0] + 0.25 * sleeve * s + 0.012, tp[1] - 0.25 * sleeve * c + 0.004)
        seams[0] = seams[0][:-1] + bez(tp, k, out, 14)
        seams.append(bez(inn, ((inn[0] + pit[0]) / 2 + 0.006, (inn[1] + pit[1]) / 2 - 0.004), pit, 12))
        open_.append([out, inn])
    else:
        seams.append(bez(tp, (tp[0] - 0.03, (tp[1] + pit[1]) / 2 - 0.03), pit, 8))        # ханцуйгүй: суга нь онгорхой ирмэг
        open_.append(seams.pop())
    side = [pit, (hem, -length)] if waist is None else bez(pit, (waist, (pit[1] - length) / 2 * 0.9), (hem, -length), 12)
    seams.append(side)
    bottom = bez((hem, -length), (hem * 0.55, -length - tail * 1.6), (0, -length - tail), 8)
    front = bez((0, -drop), (neck * (0.95 if not v else 0.35), -drop * (1.0 if not v else 0.45)), n0, 10) if not v else [(0, -v), (neck * 0.62, -v * 0.42), n0]
    rear = bez((0, -back), (neck * 0.8, -back), n0, 8)
    return {"seam": seams, "open": open_, "hem": bottom, "front": front, "back": rear, "sleeve": bool(sleeve)}


def loop_of(p, side):
    """Бүтэн тойм (хоёр тал) ба цэг бүр нь оёдол эсэх."""
    pts, kind = [], []

    def add(line, k):
        for q in curve(line):
            pts.append(q)
            kind.append(k)
    add(p[side], 0)                                       # голоос хүзүү хүртэл
    add(p["seam"][0], 1)
    if p["sleeve"]:
        add(p["open"][0], 0)
        add(p["seam"][1], 1)
        add(p["seam"][2], 1)
    else:
        add(p["open"][0], 0)
        add(p["seam"][1], 1)
    add(p["hem"], 0)
    pts.append(p["hem"][-1])
    kind.append(0)
    m = len(pts)
    left = [((-x, z), kind[i], i) for i, (x, z) in enumerate(pts)][1:-1][::-1]
    k2 = kind[:]
    for i in range(1, m):                                 # шугамын төгсгөлийн цэг мөн оёдол
        if kind[i - 1] == 1 and kind[i] == 0:
            k2[i] = 1
    return pts + [q for q, _, _ in left], k2 + [k2[i] for _, _, i in left]


def inside(pts, x, z):
    c, j = False, len(pts) - 1
    for i in range(len(pts)):
        (a, b), (d, e) = pts[i], pts[j]
        if (b > z) != (e > z) and x < (d - a) * (z - b) / (e - b) + a:
            c = not c
        j = i
    return c


def mesh2d(pts, seed):
    """Тойм дотор жигд гурвалжин тор."""
    r, P = random.Random(seed), np.array(pts)
    xs, zs = np.arange(P[:, 0].min(), P[:, 0].max(), STEP), np.arange(P[:, 1].min(), P[:, 1].max(), STEP * 0.866)
    A, B = P, np.roll(P, -1, 0)
    inner = []
    for j, z in enumerate(zs):
        for x in xs + (STEP / 2 if j % 2 else 0):
            if not inside(pts, x, z):
                continue
            q = np.array((x, z))
            t = np.clip(((q - A) * (B - A)).sum(1) / np.maximum(((B - A) ** 2).sum(1), 1e-12), 0, 1)[:, None]
            if np.hypot(*(A + (B - A) * t - q).T).min() > STEP * 0.55:
                inner.append((x + r.uniform(-1, 1) * STEP * 0.12, z + r.uniform(-1, 1) * STEP * 0.12))
    v = [Vector(q) for q in pts + inner]
    n = len(pts)
    out = delaunay_2d_cdt(v, [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-6)
    vs, fs, orig = np.array([tuple(q) for q in out[0]]), [tuple(f) for f in out[2]], out[3]
    first = [o[0] if o else -1 for o in orig]
    return vs, fs, first, n


def sew(p, seed, puff=0.028):
    """Урд, ар хэсгийг оёдлоор нь нийлүүлнэ: (3D оройнууд, гурвалжнууд, эсгүүрийн uv, тал)."""
    V, F_, UV, S, seam = [], [], [], [], {}
    for side, sg in (("front", -1), ("back", 1)):
        pts, kind = loop_of(p, side)
        vs, fs, orig, n = mesh2d(pts, seed + (sg > 0))
        P = np.array([q for q, k in zip(pts, kind) if k])
        ids = []
        for i, (x, z) in enumerate(vs):
            o = orig[i]
            if 0 <= o < n and kind[o]:
                key = (round(pts[o][0], 5), round(pts[o][1], 5))
                if key in seam:
                    ids.append(seam[key])
                    continue
                seam[key] = len(V)
                y = 0.0
            else:
                d = np.hypot(P[:, 0] - x, P[:, 1] - z).min()
                y = sg * min(puff, 0.75 * math.sqrt(d * 0.03))
            ids.append(len(V))
            V.append((x, y, z))
            UV.append((x, z))
            S.append(0 if y == 0 else sg)
        for f in fs:
            a, b, c = (vs[i] for i in f)
            up = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            f = f if (up > 0) == (sg < 0) else f[::-1]
            F_.append(tuple(ids[i] for i in f) + (0 if sg < 0 else 1,))
    return np.array(V, float), F_, np.array(UV), np.array(S)


# ---------------------------------------------------------------- өлгүүр
def hanger(tip=(0.2, -0.047), neck=0.02, r=0.0075, wide=0.013):
    """Мөрний дагуу муруй, өргөн өлгүүрийн биет (мөргөлдөөнд)."""
    bm, n, rings = bmesh.new(), 12, []
    for i in range(25):
        a = -1 + 2 * i / 24
        x = a * tip[0]
        z = -0.004 + (tip[1] + 0.004) * abs(a) ** 1.3 - r - 0.003 - 0.016 * max(0.0, abs(a) - 0.8) / 0.2 * max(0.0, abs(a) - 0.8) / 0.2
        w = wide * (0.5 + 0.5 * abs(a)) * (1.0 if abs(a) < 0.85 else 1.0 - 0.55 * ((abs(a) - 0.85) / 0.15) ** 2)
        y0 = -0.012 * abs(a) ** 2                          # үзүүр нь урагш муруй
        rings.append([bm.verts.new((x, y0 + w * math.cos(6.2832 * k / n), z + r * math.sin(6.2832 * k / n))) for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("hanger")
    bm.to_mesh(me)
    ob = bpy.data.objects.new("hanger", me)
    bpy.context.scene.collection.objects.link(ob)
    return BS.solid(ob, thick=0.003, friction=40.0)


def drape(name, V, F_, frames=90, mass=0.25, stiff=18.0, bend=0.15, pin=None, press=None, seed=1, shrink=0.0, float_=0):
    """Унжуулна. press: хоёр талаас нь шахах хавтгайн хагас зай (өлгүүр дээрх хөршүүд)."""
    r = random.Random(seed)
    V = V.copy()
    w = [(r.uniform(9, 30), r.uniform(2, 9), r.uniform(0, 6.28)) for _ in range(8)]
    V[:, 1] += 0.0022 * sum(np.sin(a * V[:, 0] + b * V[:, 2] + c) for a, b, c in w) * (np.abs(V[:, 1]) > 0.004)
    ob = BS.add(name, V, [f[:3] for f in F_])
    if press:
        for s in (-1, 1):
            y = s * (press + 0.05)
            BS.block(-0.8, y - 0.045, -1.6, 0.8, y + 0.045, -0.12, friction=1.0)
    return BS.cloth(ob, frames, mass=mass, stiff=stiff, bend=bend, self_=True, gap=0.0025, damp=5.0, quality=9, hold=pin, shrink=shrink, float_=float_), ob


def relax(v, faces, n=5, k=0.45, fixed=None):
    """Оёдлын араажин ирмэгийг намдаах хөнгөн тэгшилгээ (Taubin: эзлэхүүн багасахгүй)."""
    e = np.unique(np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), 1), axis=0)
    use = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    q, c = np.unique(np.sort(use, 1), axis=0, return_counts=True)
    rim = np.zeros(len(v), bool)
    rim[q[c == 1].ravel()] = True
    both = np.concatenate([e, e[:, ::-1]])
    both = both[~(rim[both[:, 0]] & ~rim[both[:, 1]])]      # онгорхой ирмэгийн цэг зөвхөн ирмэгийнхээ дагуу
    cnt = np.maximum(np.bincount(both[:, 0], minlength=len(v)), 1)[:, None]
    for i in range(n * 2):
        s_ = np.stack([np.bincount(both[:, 0], v[both[:, 1], j], len(v)) for j in range(3)], 1) / cnt
        v = v + (k if i % 2 == 0 else -k * 1.04) * (s_ - v)
    return v


def seams(v, f, n=70):
    """Хоёр талын нийлсэн оёдлыг дагуу нь тэгшилнэ (иржгэр захгүй)."""
    a, b = (set(f[f[:, 3] == k][:, :3].ravel().tolist()) for k in (0, 1))
    on = np.zeros(len(v), bool)
    on[list(a & b)] = True
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.unique(np.sort(e, 1), axis=0)
    e = e[on[e[:, 0]] & on[e[:, 1]]]
    e = np.concatenate([e, e[:, ::-1]])
    cnt = np.bincount(e[:, 0], minlength=len(v))
    mid, old = (cnt == 2)[:, None], v
    for _ in range(n):
        s_ = np.stack([np.bincount(e[:, 0], v[e[:, 1], j], len(v)) for j in range(3)], 1) / np.maximum(cnt, 1)[:, None]
        v = np.where(mid, v * 0.5 + s_ * 0.5, v)
    a = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    a = np.unique(np.concatenate([a, a[:, ::-1]]), axis=0)
    cnt, d = np.maximum(np.bincount(a[:, 0], minlength=len(v)), 1)[:, None], v - old
    move = d.copy()
    for _ in range(8):                                    # оёдлын шилжилтийг хажуугийн даавуу нь дагана
        s_ = np.stack([np.bincount(a[:, 0], move[a[:, 1], j], len(v)) for j in range(3)], 1) / cnt
        move = np.where(on[:, None], d, s_)
    return old + move


class Piece:
    """Унжсан хувцас дээр эсгүүрийн координатаар нь халаас, энгэр, ханцуйвч, товч нааж, зах босгоно."""

    def __init__(self, v, f, uv):
        self.v, self.f, self.uv = np.asarray(v, float), np.asarray(f, int), np.asarray(uv, float)
        fn = np.cross(self.v[self.f[:, 1]] - self.v[self.f[:, 0]], self.v[self.f[:, 2]] - self.v[self.f[:, 0]])
        self.n = np.zeros_like(self.v)
        for i in range(3):
            np.add.at(self.n, self.f[:, i], fn)
        self.n /= np.maximum(np.linalg.norm(self.n, axis=1), 1e-12)[:, None]
        self.V, self.F, self.UV, self.G = [self.v], [tuple(x[:3]) + (0,) for x in self.f], [self.uv], len(self.v)

    def at(self, q, side=0, lift=0.0):
        """Эсгүүрийн (x, z) цэгүүд -> гадаргуу дээрх 3D цэг, нормаль."""
        T_ = self.f[self.f[:, 3] == side][:, :3]
        A, B, C = (self.uv[T_[:, i]] for i in range(3))
        d = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])
        d = np.where(np.abs(d) < 1e-12, 1e-12, d)
        P, N = [], []
        for x, z in q:
            b = ((x - A[:, 0]) * (C[:, 1] - A[:, 1]) - (z - A[:, 1]) * (C[:, 0] - A[:, 0])) / d
            c = ((B[:, 0] - A[:, 0]) * (z - A[:, 1]) - (B[:, 1] - A[:, 1]) * (x - A[:, 0])) / d
            a = 1 - b - c
            i = int(np.argmax(np.minimum(np.minimum(a, b), c)))
            w = np.clip((a[i], b[i], c[i]), 0, 1)
            w = w / w.sum()
            nn = w @ self.n[T_[i]]
            nn = nn / max(np.linalg.norm(nn), 1e-9)
            P.append(w @ self.v[T_[i]] + nn * lift)
            N.append(nn)
        return np.array(P), np.array(N)

    def add(self, v, f, uv, g):
        self.V.append(np.asarray(v))
        self.UV.append(np.asarray(uv))
        self.F += [tuple(int(i) + self.G for i in (x if len(x) == 3 else x[:3])) + (g,) for x in f]
        self.F += [(int(x[0]) + self.G, int(x[2]) + self.G, int(x[3]) + self.G, g) for x in f if len(x) == 4]
        self.G += len(v)

    def patch(self, poly_, side=0, lift=0.0022, g=0, edge=None):
        """Нимгэн давхар даавуу: poly_ эсгүүрийн олон өнцөгт. edge: ирмэгийн зузааныг доош нь."""
        pts = curve(list(poly_) + [poly_[0]])
        vs, fs, _, n = mesh2d(pts, 5)
        P, N = self.at(vs, side, lift)
        P = relax(P, np.array(fs), 6)
        ar = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        k = len(P)
        low = P[:n] - N[:n] * (edge or lift + 0.0004)
        out = []
        for f in fs:
            a, b, c = (vs[i] for i in f)
            up = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            out.append(tuple(f) if (up > 0) == (side == 0) else tuple(f[::-1]))
        for i in range(n):
            j = (i + 1) % n
            q = (k + n + i, k + i, k + j, k + n + j)
            out.append(q if (ar > 0) == (side == 0) else q[::-1])
        self.add(np.concatenate([P, low, P[:n]]), out, np.concatenate([vs, np.array(pts), np.array(pts)]), g)

    def button(self, x, z, r=0.0058, side=0, lift=0.003):
        P, N = self.at([(x, z)], side, lift)
        p, n = P[0], N[0]
        a = np.cross(n, (0, 0, 1.0))
        a /= np.linalg.norm(a)
        b = np.cross(n, a)
        ring = lambda rr, h: [p + n * h + (a * math.cos(6.2832 * i / 14) + b * math.sin(6.2832 * i / 14)) * rr for i in range(14)]
        v = ring(r, 0) + ring(r, 0.0016) + ring(r * 0.8, 0.0022) + ring(r * 0.68, 0.0013) + [p + n * 0.0013]
        f = [(14 * k + i, 14 * k + (i + 1) % 14, 14 * k + 14 + (i + 1) % 14, 14 * k + 14 + i) for k in range(3) for i in range(14)] + [(42 + i, 42 + (i + 1) % 14, 56) for i in range(14)]
        self.add(v, f, [(0, 0)] * len(v), 1)

    def neckline(self, front, back, n=56):
        """Хүзүүний хүрээ: урд голоос баруун мөрөөр ар гол, зүүн мөрөөр буцаж (урд нь онгорхой)."""
        fr = np.array(front)
        bk = np.array(back)[::-1]
        F1, B1 = self.at(fr, 0)[0], self.at(bk, 1)[0]
        F2, B2 = self.at(fr * (-1, 1), 0)[0], self.at(bk * (-1, 1), 1)[0]
        path = np.concatenate([F1, B1[1:], B2[::-1][1:], F2[::-1][1:]])
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        t = np.linspace(0, d[-1], n)
        path = np.stack([np.interp(t, d, path[:, i]) for i in range(3)], 1)
        for _ in range(14):                                 # мөрний оёдол дээрх шовхыг намдаана
            path[1:-1] = path[1:-1] * 0.5 + (path[:-2] + path[2:]) * 0.25
        return path

    def collar(self, line, stand=0.03, fall=0.045, point=0.03, thick=0.0016, open_=0.0, g=0, rib=0.0):
        """Захыг хүрээний дагуу: rib > 0 бол босоо резин, эс бол эргэдэг зах (урд үзүүр нь шовх)."""
        n = len(line)
        rows, uv = [], []
        for i, p in enumerate(line):
            s = abs(2 * i / (n - 1) - 1)                    # 1 = урд үзүүр, 0 = ар гол
            t = line[min(i + 1, n - 1)] - line[max(i - 1, 0)]
            o = np.array((t[1], -t[0], 0.0))
            o = o / max(np.linalg.norm(o), 1e-9)
            up = np.array((0, 0, 1.0))
            if rib:
                prof = [(0.0005, -0.002), (0.0024, rib * 0.3), (0.0018, rib * 0.75), (0.0002, rib), (-0.0016, rib * 0.75), (-0.0012, 0)]
            else:
                h = stand * (1 - 0.35 * s ** 3)
                w = fall + point * max(0.0, (s - 0.72) / 0.28) ** 1.6
                flare = 0.010 + 0.012 * s ** 2
                prof = [(-0.001, -0.003), (-0.002, h * 0.6), (0.0005, h), (0.004, h + 0.0015), (0.0065, h - 0.002), (0.0065 + flare * 0.5, h - w * 0.55), (0.0065 + flare, h - w),
                        (0.0065 + flare - thick, h - w), (0.0045 + flare * 0.5, h - w * 0.55), (0.004, h - 0.006)]
            shift = np.array((0, 0, 0.0))
            if not rib and s > 0.72:                        # үзүүр нь урагш, хажуу тийш сунана
                shift = np.array(((1 if p[0] > 0 else -1) * open_ * (s - 0.72) / 0.28, 0, 0))
            rows.append([p + o * a + up * b + shift * min(1, max(0, (j - 3) / 3)) for j, (a, b) in enumerate(prof)])
            uv.append([(i * 0.012, b) for a, b in prof])
        m = len(rows[0])
        f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
        f += [tuple(range(2, 6)), tuple((n - 1) * m + j for j in range(5, 1, -1))]
        self.add(np.array(rows).reshape(-1, 3), f, np.array(uv).reshape(-1, 2), g)

    def save(self, folder, name):
        v, uv = np.concatenate(self.V), np.concatenate(self.UV)
        np.savez_compressed(os.path.join(folder, name + ".npz"), v=np.round(v * 2e4).astype(np.int16), f=np.asarray(self.F, np.uint16), uv=np.round(uv * 2e4).astype(np.int16))
        print("BAKED", name, len(v), len(self.F), v.min(0).round(3), v.max(0).round(3), flush=True)


def trim(o, name, p, pat, worn_=False):
    """Захын, энгэрийн, халаасны нарийн ширийн."""
    L, nk = pat["length"], pat.get("neck", 0.078)
    line = o.neckline(p["front"], p["back"])
    sl = lambda s: p["open"][0] if p["sleeve"] else None

    def cuff(w, lift=0.002, g=0, btn=False):
        a, b = np.array(p["open"][0][0]), np.array(p["open"][0][1])
        d = (b - a) / np.linalg.norm(b - a)
        n_ = np.array((-d[1], d[0]))
        n_ = n_ if n_[1] > 0 else -n_
        a, b = a + d * 0.004, b - d * 0.004
        for sg in (1, -1):
            q = [tuple(x * (sg, 1)) for x in (a, b, b + n_ * w, a + n_ * w)]
            for side in (0, 1):
                o.patch(q, side, lift, g)
            if btn:
                o.button(*((a + d * 0.02 + n_ * w * 0.5) * (sg, 1)), r=0.005, lift=lift + 0.0004)
    if name in ("shirt", "shirt2"):
        dr = pat["drop"]
        o.patch([(-0.016, -dr - 0.002), (0.016, -dr - 0.002), (0.016, -L - pat["tail"] + 0.006), (-0.016, -L - pat["tail"] + 0.006)], lift=0.0024)
        for i in range(7):
            o.button(0, -dr - 0.03 - i * 0.088)
        o.patch([(0.065, -0.2), (0.175, -0.2), (0.175, -0.315), (0.12, -0.335), (0.065, -0.315)], lift=0.002)
        if name == "shirt2":
            o.patch([(-0.175, -0.2), (-0.065, -0.2), (-0.065, -0.315), (-0.12, -0.335), (-0.175, -0.315)], lift=0.002)
        cuff(0.062, btn=True)
        o.collar(line[2:-2], 0.03, 0.042, 0.03, open_=0.02)
    elif name == "tee":
        o.collar(line, rib=0.017)
    elif name == "knit":
        o.collar(line, rib=0.03)
        cuff(0.055, 0.0025)
        for s in (0, 1):
            o.patch([(-0.232, -L + 0.004), (0.232, -L + 0.004), (0.236, -L + 0.055), (-0.236, -L + 0.055)], s, 0.0025)
    elif name == "blouse":
        cuff(0.04, 0.0018, btn=True)
        o.collar(line, rib=0.02)
    elif name in ("blazer", "coat"):
        v = pat["v"]
        k = 1.0 if name == "blazer" else 1.15
        for s in (1, -1):
            la = [(0.004 if s > 0 else -0.004, -v - 0.012), (0.068 * k, -v * 0.62), (0.118 * k, -v * 0.36), (0.093 * k, -v * 0.31), (0.108 * k, -v * 0.2), (nk + 0.012, -0.03), (nk * 0.66, -v * 0.36)]
            o.patch([(s * abs(x), z) for x, z in la], lift=0.0048 if s > 0 else 0.004, edge=0.0038)
        o.patch([(0.0, -v - 0.004), (0.019, -v - 0.004), (0.019, -L + 0.03), (0.0, -L + 0.004)], lift=0.0032)
        for i in range(2 if name == "blazer" else 4):
            o.button(-0.006 if name == "blazer" else 0.004, -v - 0.03 - i * 0.11, r=0.0095, lift=0.0036)
        if name == "coat":
            for i in range(4):
                o.button(-0.1, -v - 0.03 - i * 0.11, r=0.0095, lift=0.001)
        z = -0.5 if name == "blazer" else -0.62
        for s in (1, -1):
            o.patch([(s * 0.085, z), (s * 0.222, z + 0.01), (s * 0.222, z - 0.045), (s * 0.085, z - 0.055)], lift=0.0034)
        if name == "blazer":
            o.patch([(0.09, -0.262), (0.185, -0.25), (0.185, -0.274), (0.09, -0.286)], lift=0.002)
        a, b = np.array(p["open"][0][0]), np.array(p["open"][0][1])
        for sg in (1, -1):
            for i in range(3):
                q = a + (b - a) * 0.1 + np.array((-0.43, 0.9)) * (0.03 + 0.02 * i) * (1, 1)
                o.button(sg * q[0], q[1], r=0.006, lift=0.001)
        cut = 0.31 if worn_ else 0.24                      # бие дээр энгэр нь дэлгэгддэг: зах нь мөрөн дээрээ дуусна
        bk = line[int(len(line) * cut):int(len(line) * (1 - cut)) + 1]
        o.collar(bk, 0.024, 0.05, 0.0)
    elif name == "dress":
        o.patch([(-0.17, -0.42), (0.17, -0.42), (0.17, -0.445), (-0.17, -0.445)], 0, 0.002)
        o.patch([(-0.17, -0.42), (0.17, -0.42), (0.17, -0.445), (-0.17, -0.445)], 1, 0.002)


SPEC = {   # нэр: (эсгүүр, даавуу)
    "shirt": (dict(length=0.72, tail=0.03, hem=0.255, drop=0.07), dict(mass=0.18, bend=0.06, seed=3)),
    "shirt2": (dict(length=0.7, tail=0.02, hem=0.26, chest=0.258, drop=0.07, ang=24), dict(mass=0.16, bend=0.04, seed=8)),
    "tee": (dict(length=0.66, sleeve=0.22, ang=46, arm=0.135, cuff=0.14, drop=0.09, hem=0.245), dict(mass=0.22, bend=0.05, seed=5)),
    "knit": (dict(length=0.64, sleeve=0.56, arm=0.19, cuff=0.09, drop=0.075, hem=0.24, chest=0.265), dict(mass=0.4, bend=0.8, seed=6)),
    "blazer": (dict(length=0.74, sleeve=0.6, arm=0.19, cuff=0.125, v=0.36, hem=0.26, waist=0.225, neck=0.082, tip=(0.218, -0.043)), dict(mass=0.38, bend=2.5, stiff=30, seed=7)),
    "coat": (dict(length=1.08, sleeve=0.61, arm=0.205, cuff=0.14, v=0.3, hem=0.3, chest=0.27, neck=0.085, tip=(0.222, -0.043)), dict(mass=0.5, bend=2.5, stiff=30, seed=9)),
    "dress": (dict(length=1.12, sleeve=0, neck=0.105, tip=(0.165, -0.022), chest=0.21, hem=0.36, waist=0.165, drop=0.13, back=0.08, arm=0.17), dict(mass=0.16, bend=0.12, seed=4)),
    "blouse": (dict(length=0.64, sleeve=0.57, arm=0.2, cuff=0.13, v=0.17, hem=0.27, chest=0.26), dict(mass=0.12, bend=0.01, seed=12)),
}


def bake(folder, name, frames=90):
    BS.reset()
    if name.startswith("w_"):
        return worn(folder, name)
    if name in ("trousers", "skirt"):
        return bottoms(folder, name)
    pat, fab = SPEC[name]
    p = top(**pat)
    V, F_, UV, S = sew(p, 10, 0.03 if name in ("coat", "blazer") else 0.026)
    tip = pat.get("tip", (0.212, -0.047))
    hanger((tip[0] - 0.022, tip[1] * 0.93))
    pin = np.where((np.abs(V[:, 0]) < pat.get("neck", 0.078) + 0.03) & (V[:, 1] == 0) & (V[:, 2] > -0.04), 1.0, 0.0)
    co, _ = drape(name, V, F_, frames, pin=pin, press=0.045, **fab)
    if RAW:
        np.savez(os.path.join(folder, "raw_" + name), co=co, F=F_, UV=UV)
    finish(folder, name, co, F_, UV)


def finish(folder, full, co, F_, UV):
    name = "trousers" if "trousers" in full else full[2:] if full.startswith("w_") else full
    f = np.asarray(F_, int)
    o = Piece(relax(seams(np.asarray(co, float), f), f[:, :3]), f, UV)
    if name in SPEC:
        trim(o, name, top(**fit(full)), fit(full), full.startswith("w_"))
    else:
        w = 0.163 if full.startswith("w_") else 0.186 if name == "trousers" else 0.166
        for s in (0, 1):
            o.patch([(-w, -0.002), (w, -0.002), (w + 0.004, -0.038), (-w - 0.004, -0.038)], s, 0.0022)
        if name == "trousers":
            o.patch([(0.0, -0.038), (0.03, -0.038), (0.03, -0.17), (0.004, -0.2)], 0, 0.0018)
            o.button(0.008, -0.02, r=0.008)
            for s in (1, -1):
                for x in (0.075, 0.15):
                    o.patch([(s * (x - 0.005), 0.0), (s * (x + 0.005), 0.0), (s * (x + 0.005), -0.044), (s * (x - 0.005), -0.044)], 0, 0.0036)
    o.save(folder, full)


# манекены иж бүрдэл: дээд хувцас -> (байрлал, өмдтэй эсэх, эсгүүрийн өргөн, өндрийн харьцаа)
WEAR = {"coat": ("f0", True, 0.97, 0.97), "dress": ("f1", False, 0.96, 0.99), "blazer": ("m0", True, 1.09, 1.04), "knit": ("f1", True, 0.95, 0.96), "shirt": ("m1", True, 1.08, 1.05)}
FIT = {"coat": dict(tip=(0.198, -0.045), chest=0.235, ang=30, sleeve=0.665), "blazer": dict(tip=(0.212, -0.043), chest=0.238, sleeve=0.64, arm=0.225, cuff=0.155), "knit": dict(tip=(0.198, -0.047), chest=0.238, hem=0.225, sleeve=0.61, arm=0.195, cuff=0.125), "shirt": dict(tip=(0.21, -0.047), chest=0.236, hem=0.245, sleeve=0.625, arm=0.225, cuff=0.155)}
REACH = {"coat": 31, "blazer": 28, "knit": 30, "shirt": 28}             # гар ханцуйны голд байх анхны өнцөг
FRAMES = 135
FLOOR = 1.0                                                 # w_, b_ нэртэй загварын эх цэг шалнаас энэ өндөрт


def fit(name):
    """Эсгүүр: манекенд бол биед нь таарсан мөр, суга."""
    pat = dict(SPEC[name[2:] if name.startswith("w_") else name][0])
    return dict(pat, **FIT.get(name[2:], {})) if name.startswith("w_") else pat


def actor(pose, start=None, over=0.0):
    """Манекены бие хөдөлгөөнт саад болж: хавтгай байснаа зузаарч, дараа нь эцсийн байрлалдаа орно. (бие, эцсийн оройнууд).
    over: доогуур нь өмсөөтэй өмдний зузаан (ташаа, хөлийг төдийгөөр бүдүүрүүлнэ)."""
    import bake_body as BB
    B = BB.Body(pose[0])
    end = BB.POSES[pose]
    first = dict(end)
    if start is not None:
        for side in "LR":                                 # гар нь ханцуйны эсгүүрийн дагуу
            first["upperarm01." + side], first["lowerarm01." + side] = [("down", start + 6)], [("bend", 3)]
    mix = lambda t: {k: [(ax, (dict((str(o[0]), o[1]) for o in first[k]).get(str(ax), 0.0)) * (1 - t) + v * t) for ax, v in ops] for k, ops in end.items()}
    remap = np.full(len(B.v), -1)
    remap[B.use] = np.arange(len(B.use))
    F = [tuple(int(remap[i]) for i in q) for q in B.faces]
    if over:
        waist = B.v[B.trunk()][:, 2].max() * 0.62
        a = np.array([q[:3] for q in F])
        plain = B.pose
        def fat(spec):
            v = plain(spec)
            u = v[B.use]
            nn, t = np.zeros_like(u), np.cross(u[a[:, 1]] - u[a[:, 0]], u[a[:, 2]] - u[a[:, 0]])
            for i in range(3):
                np.add.at(nn, a[:, i], t)
            nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
            v[B.use] = u + nn * (over * B.trunk()[B.use] * np.clip((waist - u[:, 2]) / 0.03, 0, 1))[:, None]
            return v
        B.pose = fat
    start = B.pose(mix(0))
    slim = [B.thin(start)[B.use], B.thin(start, 0.62, 0.55)[B.use]]
    P = [B.pose(mix(t))[B.use] for t in (0, 0.33, 0.67, 1)]
    grow(BS.add("body", P[-1] - (0, 0, FLOOR), F), [q - (0, 0, FLOOR) for q in slim + P], (1, 25, 50, 62, 74, 86))
    return B, P[-1]


def grow(ob, steps, at):
    """Саадын хэлбэрийг кадраар солино."""
    for i, q in enumerate(steps):
        k = ob.shape_key_add(name=f"k{i}", from_mix=False)
        k.data.foreach_set("co", np.asarray(q, np.float32).ravel())
    key = ob.data.shape_keys
    key.use_relative = False
    for k in key.key_blocks:
        k.interpolation = "KEY_LINEAR"
    for i, fr in enumerate(at):
        key.eval_time = key.key_blocks[i].frame
        key.keyframe_insert("eval_time", frame=fr)
    BS.solid(ob, thick=0.004, friction=12.0)


def worn(folder, name):
    """Манекен дээр өмсгөнө. w_coat гэх мэт дээд хувцас, w_trousers_coat гэх мэт түүний өмд (өмдийг нь түрүүлж бодно)."""
    import bake_body as BB
    wear = name.split("_")[-1]
    pose, legs, kx, kz = WEAR[wear]
    if name.startswith("w_trousers"):
        B, P = actor(pose)
        T_ = P[B.trunk()[B.use]]
        crotch = T_[(np.abs(T_[:, 0]) < 0.012) & (T_[:, 2] > 0.6)][:, 2].min()
        waist = crotch + 0.255

        def ring(z, n=72):                                # тухайн өндөр дэх биеийн тойрог (гадна талын цэгүүд)
            q = T_[np.abs(T_[:, 2] - z) < 0.016]
            c = np.array((0, (q[:, 1].min() + q[:, 1].max()) / 2))
            d = q[:, :2] - c
            an = np.arange(n) * 2 * math.pi / n
            r = np.array([(d @ (math.cos(t), math.sin(t))).max() for t in an])     # тулгуур функц: гүдгэр бүрхүүл
            dr = (np.roll(r, -1) - np.roll(r, 1)) / (4 * math.pi / n)
            h = np.stack([r * np.cos(an) - dr * np.sin(an), r * np.sin(an) + dr * np.cos(an)], 1) + c
            return h, np.linalg.norm(h - np.roll(h, 1, 0), axis=1).sum()
        belt, cw = ring(waist - 0.02)
        ch = max(ring(z)[1] for z in np.arange(crotch - 0.0, crotch + 0.12, 0.02))
        kx, kz = max((cw + 0.02) / 0.672, (ch + 0.035) / 0.888), (waist - 0.075) / 0.96
        print("PANTS", name, "waist", round(waist, 3), "circ", round(cw, 3), round(ch, 3), "k", round(kx, 3), round(kz, 3), flush=True)
        V, F_, UV, _ = pants("worn")
        up = V[:, 2] > -0.04
        c = np.array((0, (belt[:, 1].min() + belt[:, 1].max()) / 2))
        t = np.clip(V[:, 0] / 0.168, -1, 1)
        for i in np.nonzero(up)[0]:                       # бүсэлхий нь эхнээсээ биеэ тойрсон
            side = belt[(belt[:, 1] > c[1]) if V[i, 1] > 0 else (belt[:, 1] <= c[1])]
            side = side[np.argsort(side[:, 0])]
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(side, axis=0), axis=1))]) / max(1e-9, np.linalg.norm(np.diff(side, axis=0), axis=1).sum())
            q = np.array([np.interp((t[i] + 1) / 2, s, side[:, j]) for j in (0, 1)])
            q = c + (q - c) * (1 + 0.007 / max(0.05, np.linalg.norm(q - c)))
            V[i, 0], V[i, 1] = q
        V[~up, 0] *= kx
        V[:, 2] = V[:, 2] * kz + waist - FLOOR
        fab, pin = dict(mass=0.25, bend=0.6, seed=2), np.where(up, 1.0, 0.0)
    else:
        pat = fit(name)
        B, P = actor(pose, REACH.get(wear, 24), 0.007 if legs else 0.0)
        top_ = P[np.abs(np.abs(P[:, 0]) - 0.082) < 0.01]
        z0 = top_[(top_[:, 2] < BB.HEIGHT[pose[0]] - 0.2) & (np.abs(top_[:, 1]) < 0.03)][:, 2].max() + 0.008
        print("TOP", name, "neck", round(z0, 3), flush=True)
        V, F_, UV, _ = sew(top(**pat), 10, 0.03)
        V = V * (kx, 1, kz) + (0, 0, z0 - FLOOR)
        fab, pin, up = dict(SPEC[wear][1]), None, None
        fab["bend"] = max(fab["bend"], 0.25)
    co, _ = drape(name, V, F_, FRAMES, pin=pin, float_=0 if up is not None else 50, **fab)
    if RAW:
        np.savez(os.path.join(folder, "raw_" + name), co=co, F=F_, UV=UV)
    finish(folder, name, co, F_, UV)


def cover(folder, wear):
    """Хувцсанд бүрэн далдлагдсан биеийн болон өмдний хэсгийг хасна (хэзээ ч цухуйхгүй, хөнгөн), биеийг b_<нэр>.npz болгоно."""
    from mathutils.bvhtree import BVHTree
    import bake_body as BB
    pose, legs, *_ = WEAR[wear]
    B = BB.Body(pose[0])
    P, F = BB.tidy(B, B.pose(BB.POSES[pose]), tris=14000)
    P = P - (0, 0, FLOOR)

    def load(n):
        with np.load(os.path.join(folder, n + ".npz")) as z:
            return z["v"] / 2e4, z["f"].astype(int), z["uv"]
    tree = lambda v, f: BVHTree.FromPolygons(v.tolist(), f[:, :3].tolist())

    def hidden(v, f, trees, rings, skin=False):
        a, b, c = (v[f[:, i]] for i in range(3))
        n, m = np.cross(b - a, c - a), (a + b + c) / 3
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        hid = np.zeros(len(f), bool)
        for i in range(len(f)):
            N, M = Vector(n[i]), Vector(m[i])
            t = N.orthogonal().normalized()
            q = N.cross(t)
            hid[i] = all(any(T_.ray_cast(M - N * 0.02, d.normalized(), 0.22)[0] is not None for T_ in trees) for d in (N, N + t, N - t, N + q, N - q))
            if skin and not hid[i]:                       # даавуу арьсан дотор нь бага зэрэг орсон газар: арьсыг хасна
                hid[i] = any(T_.ray_cast(M, -N, 0.06 if abs(M.x) > 0.17 and M.z > 0.25 else 0.026)[0] is not None for T_ in trees)
        for _ in range(rings):                            # ирмэгээс дотогш хэдэн эгнээ үлдээнэ
            show = np.zeros(len(v), bool)
            show[f[~hid][:, :3].ravel()] = True
            hid &= ~show[f[:, :3]].any(1)
        return hid

    def keep(v, f, uv, hid):
        f = f[~hid]
        u, i = np.unique(f[:, :3], return_inverse=True)
        return v[u], np.concatenate([i.reshape(-1, 3), f[:, 3:]], 1), uv[u]
    top_ = load("w_" + wear)
    trees = [tree(*top_[:2])]
    if legs:
        old = os.path.join(folder, "all_w_trousers_" + wear + ".npz")
        n = "w_trousers_" + wear
        if not os.path.exists(old):
            os.rename(os.path.join(folder, n + ".npz"), old)
        v, f, uv = load("all_" + n)
        v = tuck(v, P, F, top_[0][:, 2].min())
        hid = hidden(v, f, trees, 4)
        trees.append(tree(v, f))
        write(folder, n, *keep(v, f, uv, hid))
    if "v" in SPEC[wear][0]:                              # энгэр нь задгай: дотуур нь биед наалдсан подволк
        v, g = inner(P, F)
        g = np.concatenate([g, np.zeros((len(g), 1), int)], 1)
        write(folder, "u_" + wear, *keep(v, g, np.round(v[:, [0, 2]] * 2e4), hidden(v, g, trees, 2, True)))
        trees.append(tree(v, g))
    f = np.concatenate([F, np.zeros((len(F), 1), int)], 1)
    write(folder, "b_" + wear, *keep(P, f, np.round(P[:, [0, 2]] * 2e4), hidden(P, f, trees, 1, True)))


def tuck(v, P, F, hem):
    """Дээд хувцасны доорх өмдийг биедээ наана (нэвт цухуйхгүй)."""
    from mathutils.bvhtree import BVHTree
    t, v = BVHTree.FromPolygons(P.tolist(), F.tolist()), v.copy()
    k = np.clip((v[:, 2] - hem - 0.015) / 0.05, 0, 1)
    for i in np.nonzero(k)[0]:
        p, n, _, d = t.find_nearest(Vector(v[i]))
        out = (Vector(v[i]) - p).dot(n)
        if out > 0.003:
            v[i] -= np.array(n) * (out - 0.003) * k[i]
    return v


def inner(P, F):
    """Биеийн цээжнээс 3 мм гадагш подволк: хүзүүний хүрээ нь налуу хавтгайгаар тэгш зүсэгдсэн."""
    bm = bmesh.new()
    vs = [bm.verts.new(q) for q in P]
    for f in F:
        bm.faces.new([vs[i] for i in f])
    q = P[(np.abs(np.abs(P[:, 0]) - 0.082) < 0.01) & (P[:, 2] < P[:, 2].max() - 0.2) & (np.abs(P[:, 1]) < 0.03)][:, 2].max()
    geom = lambda: list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom(), plane_co=(0, 0, q - 0.014), plane_no=(0, -0.8, 1), clear_outer=True)
    bmesh.ops.bisect_plane(bm, geom=geom(), plane_co=(0, 0, 0.12), plane_no=(0, 0, -1), clear_outer=True)
    for sx in (-1, 1):                                    # мөрөнд нь пиджакаар нэвт цухуйхгүй
        bmesh.ops.bisect_plane(bm, geom=geom(), plane_co=(sx * 0.125, 0, 0), plane_no=(sx, 0, 0), clear_outer=True)
    bm.normal_update()
    n = {w: w.normal.copy() for w in bm.verts}
    rim = [e for e in bm.edges if e.is_boundary and e.verts[0].co.z > 0.2 and max(abs(w.co.x) for w in e.verts) < 0.1249]
    for w in bm.verts:
        w.co += n[w] * 0.003
    old = {w for e in rim for w in e.verts}
    new = [g for g in bmesh.ops.extrude_edge_only(bm, edges=rim)["geom"] if isinstance(g, bmesh.types.BMVert) and g not in old]
    for w in new:
        w.co += Vector((-w.co.x, -w.co.y, 0)).normalized() * 0.005
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.index_update()
    return np.array([tuple(w.co) for w in bm.verts]), np.array([[w.index for w in f.verts] for f in bm.faces])


def write(folder, name, v, f, uv):
    np.savez_compressed(os.path.join(folder, name + ".npz"), v=np.round(v * 2e4).astype(np.int16), f=f.astype(np.uint16), uv=np.asarray(uv).astype(np.int16))
    print("KEPT", name, len(v), len(f), flush=True)


def pants(name="trousers"):
    """Өмд, юбканы эсгүүр."""
    if name == "worn":
        half = [(0.0, 0.0), (0.168, 0.0), (0.222, -0.2), (0.19, -0.6), (0.15, -0.96), (0.03, -0.96), (0.022, -0.6), (0.0, -0.29)]
    elif name == "trousers":
        half = [(0.0, 0.0), (0.19, 0.0), (0.225, -0.2), (0.2, -0.6), (0.165, -1.02), (0.045, -1.02), (0.028, -0.6), (0.0, -0.28)]
    else:
        half = [(0.0, 0.0), (0.17, 0.0), (0.23, -0.2), (0.33, -0.72), (0.0, -0.75)]
    line = curve(half) + [half[-1]]
    pts = line + [(-x, z) for x, z in line[1:-1][::-1]]
    V, F_, UV, seam = [], [], [], {}
    low = min(z for _, z in half)
    is_open = lambda x, z: z > -1e-6 and abs(x) < half[1][0] - 1e-6 or (z < low + 0.031 if name == "skirt" else z < low + 1e-6)
    P = np.array([q for q in pts if not is_open(*q)])
    for sg in (-1, 1):
        vs, fs, orig, n = mesh2d(pts, 20 + sg)
        ids = []
        for i, (x, z) in enumerate(vs):
            o = orig[i]
            if 0 <= o < n and not is_open(*pts[o]):
                key = (round(pts[o][0], 5), round(pts[o][1], 5))
                if key in seam:
                    ids.append(seam[key])
                    continue
                seam[key], y = len(V), 0.0
            else:
                y = sg * min(0.02, 0.7 * math.sqrt(np.hypot(P[:, 0] - x, P[:, 1] - z).min() * 0.02))
            ids.append(len(V))
            V.append((x, y, z))
            UV.append((x, z))
        for f in fs:
            a, b, c = (vs[i] for i in f)
            up = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            f = f if (up > 0) == (sg < 0) else f[::-1]
            F_.append(tuple(ids[i] for i in f) + (0 if sg < 0 else 1,))
    return np.array(V), F_, np.array(UV), low


def bottoms(folder, name):
    """Өмд, юбка: бүсээр нь хавчаартай өлгүүрт."""
    V, F_, UV, low = pants(name)
    pin = np.where((V[:, 2] > -0.03) & (np.abs(np.abs(V[:, 0]) - 0.13) < 0.025), 1.0, 0.0)
    V[pin > 0, 1] *= 0.15
    co, _ = drape(name, V, F_, 90, mass=0.3, bend=0.3 if name == "trousers" else 0.05, pin=pin, press=0.045, seed=2)
    if RAW:
        np.savez(os.path.join(folder, "raw_" + name), co=co, F=F_, UV=UV)
    finish(folder, name, co, F_, UV)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--join":
        out = {}
        for f in sorted(os.listdir(a[1])):
            if f.endswith(".npz") and not f.startswith(("raw_", "all_")):
                with np.load(os.path.join(a[1], f)) as z:
                    out.update({f"{f[:-4]}.{k}": z[k] for k in z.files})
        np.savez_compressed(a[2], **out)
        print("JOINED", len(out), os.path.getsize(a[2]) // 1024, "KB")
    else:
        for n in a[1:]:
            if n.startswith("b_"):
                cover(a[0], n[2:])
                continue
            old = os.path.join(a[0], "raw_" + n + ".npz")
            if RAW == "2" and os.path.exists(old):
                with np.load(old) as z:
                    finish(a[0], n, z["co"], z["F"], z["UV"])
            else:
                bake(a[0], n)
