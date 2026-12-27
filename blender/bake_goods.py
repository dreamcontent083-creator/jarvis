"""JARVIS: эвхсэн хувцас, гар цүнхийг НЭГ удаа бодож garments.npz-д нэмнэ. Хөгжүүлэгчийн хэрэгсэл.

    python bake_goods.py гарах_хавтас f_tee f_shirt f_knit f_jean g_satchel g_tote g_baguette g_chain
Дараа нь bake_garments.py --join. Эх цэг: доод талын төв, x өргөн, урд тал нь y < 0, z дээш.
Материал: 0 үндсэн даавуу (арьс), 1 товч (төмөр), 2 оёдлын утас (дотор).
"""
import math
import os
import sys

import bpy                                                  # bmesh-ээс түрүүнд (pip-ийн bpy)
import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bake_garments as BG                                  # noqa: E402

TAU = 2 * math.pi


# ---------------------------------------------------------------- эвхсэн хувцас
FOLD = {  # нэр: (өргөн, гүн, өндөр, үрчлээний хүч, үр)
    "f_tee": (0.25, 0.29, 0.021, 1.0, 3), "f_shirt": (0.25, 0.33, 0.024, 0.8, 5), "f_knit": (0.29, 0.31, 0.043, 1.5, 7), "f_jean": (0.23, 0.33, 0.032, 1.2, 9)}


def tube(w, d, h, seed):
    """Хажуу хоёр нь нугаларсан хувцсыг урдуураа дахин хоёр нугалсан хэлбэр: хавтгай хоолой, дунд нь эргэсэн."""
    r = np.random.default_rng(seed)
    q, step = h / 4, 0.0055                        # q: нэг давхрын хагас зузаан
    nw, legs = int(w / step), int(d / step)
    side = [(-w / 2 + q + (w - 2 * q) * i / nw, 1) for i in range(nw + 1)]
    ring = [(x, q) for x, _ in side] + [(w / 2 - q + q * math.sin(a), q * math.cos(a)) for a in (0.8, 1.57, 2.34)] + [(x, -q) for x, _ in side[::-1]] + [(-w / 2 + q - q * math.sin(a), -q * math.cos(a)) for a in (0.8, 1.57, 2.34)]
    m = len(ring)
    per = np.concatenate([[0], np.cumsum([math.dist(ring[i], ring[(i + 1) % m]) for i in range(m)])])
    path = [((d / 2 - (d - 2 * q) * i / legs), q, 0.0) for i in range(legs + 1)]                     # доод давхар: араас урагш
    r_ = q + 0.0002
    path += [(-d / 2 + 2 * q - r_ * math.sin(a), q + r_ - r_ * math.cos(a), a) for a in np.linspace(0, math.pi, 11)[1:-1]]
    path += [(-d / 2 + 2 * q + (d - 2 * q - 0.004) * i / legs, q + 2 * r_, math.pi) for i in range(legs + 1)]
    # ар талын хоёр үзүүр нь хоосон хоолой биш: ирмэг нь дугуйрч хаагдсан
    shut = [(0.0022, 0.86), (0.0038, 0.5), (0.0042, 0.0)]
    size = [k for _, k in shut[::-1]] + [1.0] * len(path) + [k for _, k in shut]
    path = [(path[0][0] + e, path[0][1], 0.0) for e, _ in shut[::-1]] + path + [(path[-1][0] + e, path[-1][1], math.pi) for e, _ in shut]
    V, UV, F, S = [], [], [], []
    s = 0.0
    for j, (y, z, a) in enumerate(path):
        if j:
            s += math.dist(path[j - 1][:2], (y, z))
        for i, (x, t) in enumerate(ring):
            t = max(t, -q * 0.75) if 0 < a < math.pi else t                   # t: төв шугамаас гадагш (доод давхарт доош)
            t *= size[j]
            V.append((x * (1 + 0.004 * math.sin(s * 21 + seed)), y - t * math.sin(a), z - t * math.cos(a)))
            UV.append((per[i], s))
    n = len(path)
    for j in range(n - 1):
        for i in range(m):
            f = (j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i)
            top = legs + 11 < j < n - 4 and i <= nw
            F.append(f)
            S.append(0 if top and i < nw else 1)
    return np.array(V), F, np.array(UV), S


def settle(V, w, d, h, amp, seed):
    """Гараар эвхсэн даавууны жигд бус байдал: ирмэг рүүгээ нимгэрч унжсан, давхар бүр нь жаахан зөрсөн, зөөлөн үрчлээтэй."""
    r = np.random.default_rng(seed)
    x, y, z = V.T.copy()
    k = z / h                                             # 0 доод, 1 дээд
    ex, ey = np.clip((np.abs(x) - w / 2 + 0.05) / 0.05, 0, 1), np.clip((-y - d / 2 + 0.05) / 0.05, 0, 1)
    p = r.uniform(0, 6.28, 12)
    wave = 0.5 * np.sin(x * 19 + y * 7 + p[0]) + 0.4 * np.sin(y * 23 - x * 9 + p[1]) + 0.25 * np.sin(x * 41 + y * 31 + p[2])
    z = z * (1 - 0.13 * ex ** 2 - 0.10 * ey ** 2 + 0.045 * amp * wave)
    for _ in range(7):                                    # урт зөөлөн үрчлээ, зөвхөн дээд талдаа
        c, an, ln = r.uniform((-w / 2, -d / 2), (w / 2, d / 2)), r.uniform(0, 3.14), r.uniform(0.04, 0.1)
        u = (x - c[0]) * math.cos(an) + (y - c[1]) * math.sin(an)
        v = -(x - c[0]) * math.sin(an) + (y - c[1]) * math.cos(an) + 0.25 * u ** 2 / ln
        z += amp * 0.002 * r.uniform(0.5, 1) * np.exp(-(u / ln) ** 2 * 2) * (np.exp(-(v / 0.006) ** 2) - 0.5 * np.exp(-((v - 0.011) / 0.009) ** 2)) * k ** 3
    leg = (k > 0.5) * 1.0                                 # давхаргын ирмэг хоорондоо жаахан зөрнө
    side = np.sign(x) * ex
    x += side * amp * (0.0022 * np.sin(y * 17 + p[3] + leg * 2.1) + 0.0014 * np.sin(y * 47 + p[4] + leg)) - leg * side * 0.0015
    y += ey * amp * (0.0022 * np.sin(x * 21 + p[5]) + 0.0011 * np.sin(x * 52 + p[6]))
    z += ey * 0.03 * h * np.sin(x * 33 + p[7]) * k
    z += amp * 0.0012 * ex * (np.sin(y * 38 + p[8]) + 0.6 * np.sin(y * 71 + p[9])) * np.sin(math.pi * k)
    return np.stack([x, y, z], 1)


def fold(folder, name):
    w, d, h, amp, seed = FOLD[name]
    V, F, UV, S = tube(w, d, h, seed)
    co = settle(V, w, d, h, amp, seed)
    f = []
    for q, s in zip(F, S):                                  # дөрвөлжин -> гурвалжин, 4 дэх нь тал
        f += [(q[0], q[1], q[2], s), (q[0], q[2], q[3], s)]
    f = np.array(f)
    a, b, c = (co[f[:, i]] for i in range(3))
    up = np.cross(b - a, c - a)[:, 2][f[:, 3] == 0].mean()
    if up < 0:
        f = f[:, [0, 2, 1, 3]]
    top = f[:, 3] == 0
    uv = UV.copy()
    ids = np.unique(f[top][:, :3])
    s0 = uv[ids, 1].min()
    flat = uv.copy()                                        # дээд талын хавтгай координат: x голоос, y урд ирмэгээс (0) хойш
    flat[:, 0] = uv[:, 0] - uv[ids, 0].max() / 2 - uv[ids, 0].min() / 2
    flat[:, 1] = uv[:, 1] - s0
    o = BG.Piece(BG.relax(co, f[:, :3], 2), f, flat)
    back = d - (0.012 if name == "f_jean" else 0.026)
    if name == "f_shirt":                                   # зах нь урд ирмэг талдаа: энгэр, товч, хоёр үзүүр
        o.patch([(-0.015, 0.004), (0.015, 0.004), (0.015, back - 0.052), (-0.015, back - 0.052)], lift=0.0022)
        for y in (0.045, 0.13, 0.215):
            o.button(0, y, r=0.0055, lift=0.0026)
        for s in (1, -1):
            o.patch([(s * x, y) for x, y in ((0.004, back - 0.05), (0.03, back - 0.112), (0.078, back - 0.03), (0.066, back), (0.03, back - 0.018))], lift=0.0062, edge=0.005)
        band = [(0.066 * math.cos(t), back - 0.002 - 0.048 * math.sin(t)) for t in np.linspace(0, math.pi, 25)]
        ribbon(o, band, 0.02, 0.0065)
        o.patch([(0.045, 0.06), (0.105, 0.06), (0.105, 0.145), (0.075, 0.155), (0.045, 0.145)], lift=0.0018)
    elif name in ("f_tee", "f_knit"):                       # дугуй хүзүүний резин
        k = 1.0 if name == "f_tee" else 1.05
        for a_, b_, wd, lf in ((0.088 * k, 0.082, 0.019 if k == 1 else 0.026, 0.0028 if k == 1 else 0.005), (0.088 * k, 0.026, 0.016, 0.0018)):
            ribbon(o, [(a_ * math.cos(t), back - 0.004 - b_ * math.sin(t)) for t in np.linspace(0.02, math.pi - 0.02, 41)], wd, lf)
        if k == 1:
            ribbon(o, [(-0.018, back - 0.012), (0.018, back - 0.012)], 0.016, 0.0012, g=1)
    else:                                                   # жинсэн өмд: бүс, арын халаас, арьсан шошго
        o.patch([(-w / 2 + 0.012, back - 0.04), (w / 2 - 0.012, back - 0.04), (w / 2 - 0.012, back), (-w / 2 + 0.012, back)], lift=0.0026)
        o.patch([(-0.075, back - 0.08), (0.075, back - 0.08), (0.07, back - 0.205), (0.0, back - 0.23), (-0.07, back - 0.205)], lift=0.0024)
        for e in (0.004, 0.011):                            # давхар оёдол
            ribbon(o, [(-0.075 + e, back - 0.08 - e), (-0.07 + e, back - 0.203 + e * 0.6), (0.0, back - 0.23 + e * 1.1), (0.07 - e, back - 0.203 + e * 0.6), (0.075 - e, back - 0.08 - e)], 0.0011, 0.0031, g=2, fine=True)
        for x in (-0.085, 0.085):
            o.patch([(x - 0.006, back - 0.052), (x + 0.006, back - 0.052), (x + 0.006, back), (x - 0.006, back)], lift=0.0044)
        ribbon(o, [(0.028, back - 0.02), (0.074, back - 0.02)], 0.03, 0.0042, g=1)
    v = np.concatenate(o.V)
    v[:, 2] -= co[:, 2].min()
    o.V = [v]
    o.save(folder, name)


def ribbon(o, line, wide, lift, g=0, fine=False):
    """Гадаргуу дээрх тууз (резин, захын хүрээ, оёдол): line эсгүүрийн координатаар."""
    q = np.array(line, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    n = max(8, int(d[-1] / (0.004 if fine else 0.005)))
    t = np.linspace(0, d[-1], n)
    q = np.stack([np.interp(t, d, q[:, i]) for i in (0, 1)], 1)
    e = np.gradient(q, axis=0)
    e = np.stack([-e[:, 1], e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]
    prof = [(-1, 0.0), (-0.9, 0.7), (-0.5, 1.0), (0, 1.05), (0.5, 1.0), (0.9, 0.7), (1, 0.0)]
    end = np.sqrt(np.clip(np.minimum(t, d[-1] - t) / 0.005, 0, 1))[:, None]             # хоёр үзүүр нь даавуундаа шингэнэ
    rows, uv = [], []
    for k, z in prof:
        p, nn = o.at(q + e * k * wide / 2, 0, 0.0)
        rows.append(p + nn * (lift * z * end - 0.0004))
        uv.append(np.stack([np.full(n, k * wide / 2), t], 1))
    m = len(prof)
    v = np.stack(rows, 1).reshape(-1, 3)
    if not fine:
        r = np.stack(rows, 1)
        for _ in range(6):
            r[1:-1] = r[1:-1] * 0.5 + (r[:-2] + r[2:]) * 0.25
        v = r.reshape(-1, 3)
    f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    a, b, c = v[f[len(f) // 2][0]], v[f[len(f) // 2][1]], v[f[len(f) // 2][2]]
    if np.cross(b - a, c - a)[2] < 0:
        f = [x[::-1] for x in f]
    o.add(v, f, np.stack(uv, 1).reshape(-1, 2), g)


# ---------------------------------------------------------------- гар цүнх
class Bag:
    def __init__(self):
        self.v, self.f, self.uv, self.n = [], [], [], 0

    def add(self, v, f, uv, g=0):
        self.v.append(np.asarray(v, float))
        self.uv.append(np.asarray(uv, float))
        for q in f:
            for i in range(1, len(q) - 1):
                self.f.append((q[0] + self.n, q[i] + self.n, q[i + 1] + self.n, g))
        self.n += len(v)

    def grid(self, P, g=0, wrap=False, flip=False, uv=None):
        """P: (a, b, 3) цэгийн тор."""
        P = np.asarray(P, float)
        a, b = P.shape[:2]
        if uv is None:
            du = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, b // 2], axis=0), axis=1))])
            dv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[a // 2], axis=0), axis=1))])
            uv = np.stack(np.meshgrid(du, dv, indexing="ij"), -1)
        f = [(i * b + j, i * b + (j + 1) % b, ((i + 1) % a) * b + (j + 1) % b, ((i + 1) % a) * b + j) for i in range(a if wrap == "a" else a - 1) for j in range(b if wrap is True else b - 1)]
        self.add(P.reshape(-1, 3), [q[::-1] for q in f] if flip else f, np.asarray(uv).reshape(-1, 2), g)

    def tube(self, line, r, g=0, n=12, flat=1.0, up=(0, 1, 0), closed=False):
        """Шугамын дагуух дугуй (эсвэл хавтгайдуу) биет. flat: up чиглэл дэх харьцаа."""
        L = np.asarray(line, float)
        t = np.gradient(L, axis=0) if not closed else np.roll(L, -1, 0) - np.roll(L, 1, 0)
        t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
        up = np.asarray(up, float)
        a = np.cross(t, up)
        bad = np.linalg.norm(a, axis=1) < 1e-3
        a[bad] = np.cross(t[bad], (1, 0, 0.01))
        a /= np.linalg.norm(a, axis=1)[:, None]
        b = np.cross(a, t)
        r = np.broadcast_to(r, len(L))
        an = np.arange(n) * TAU / n
        P = L[:, None] + (a[:, None] * np.cos(an)[None, :, None] + b[:, None] * (np.sin(an) * flat)[None, :, None]) * r[:, None, None]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))])
        uv = np.stack(np.meshgrid(s, an / TAU * float(r.max()) * 6.28, indexing="ij"), -1)
        i0 = self.n
        b_ = n
        m = len(L)
        f = [(i * b_ + j, i * b_ + (j + 1) % b_, ((i + 1) % m) * b_ + (j + 1) % b_, ((i + 1) % m) * b_ + j) for i in range(m if closed else m - 1) for j in range(b_)]
        if not closed:
            f += [tuple(range(b_))[::-1], tuple((m - 1) * b_ + j for j in range(b_))]
        self.add(P.reshape(-1, 3), f, uv.reshape(-1, 2), g)
        return i0

    def ring(self, c, R, r, normal=(0, 1, 0), g=1, squash=1.0):
        n = Vector(normal).normalized()
        a = n.orthogonal().normalized()
        if abs(n.z) < 0.9:
            a = Vector((0, 0, 1)).cross(n).normalized()
        b = n.cross(a)
        L = [np.array(c) + np.array(a) * R * math.cos(t) + np.array(b) * R * squash * math.sin(t) for t in np.arange(28) * TAU / 28]
        self.tube(L, r, g, 8, up=normal, closed=True)

    def stitch(self, line, normal, g=2, step=0.0056, length=0.0036, r=0.00042):
        """Зүү утасны оёдол: гадаргуугаас үл ялиг товойсон богино зураас."""
        L, N = np.asarray(line, float), np.asarray(normal, float)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))])
        n = int(d[-1] / step)
        for i in range(n):
            t = np.linspace(d[-1] * (i + 0.5) / n - length / 2, d[-1] * (i + 0.5) / n + length / 2, 4)
            p = np.stack([np.interp(t, d, L[:, k]) for k in range(3)], 1)
            q = np.stack([np.interp(t, d, N[:, k]) for k in range(3)], 1)
            self.tube(p + q * np.array((-0.0002, 0.0004, 0.0004, -0.0002))[:, None], r, g, 5, up=q[1])

    def plate(self, pts, y, t, g=1, face=-1, r=0.0012):
        """Урд тал руугаа харсан хавтгай зузаан хавтан (x, z тойм), ирмэг нь мөлгөр."""
        P = np.array(pts, float)
        c = P.mean(0)
        k = lambda s: c + (P - c) * (1 - s / np.maximum(np.linalg.norm(P - c, axis=1), 1e-6))[:, None]
        rows = [(P, 0), (P, t - r), (k(r * 0.35), t - r * 0.3), (k(r), t), (k(r * 4), t), (np.repeat(c[None], len(P), 0), t)]
        self.grid(np.stack([np.stack([q[:, 0], np.full(len(P), y + face * h), q[:, 1]], 1) for q, h in rows]), g, wrap=True, flip=face > 0)

    def save(self, folder, name):
        v, uv, f = np.concatenate(self.v), np.concatenate(self.uv), np.array(self.f)
        a, b, c = (v[f[:, i]] for i in range(3))
        f = f[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-10]
        v[:, 2] -= v[:, 2].min()
        me = bpy.data.meshes.new(name)                      # нормалиудыг гадагш харуулна
        me.from_pydata(v.tolist(), [], f[:, :3].tolist())
        me.polygons.foreach_set("material_index", f[:, 3].astype(np.int32))
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.faces.ensure_lookup_table()
        f = np.array([[w.index for w in q.verts] + [q.material_index] for q in bm.faces])
        uv = uv - uv.min(0)
        np.savez_compressed(os.path.join(folder, name + ".npz"), v=np.round(v * 2e4).astype(np.int16), f=f.astype(np.uint16), uv=np.round(np.clip(uv, 0, 1.6) * 2e4).astype(np.int16))
        print("BAKED", name, len(v), len(f), v.min(0).round(3), v.max(0).round(3), flush=True)


def outline(w0, w1, h, r0, r1, n=30, belly=0.0):
    """Урд талын тойм (x, z): доод өргөн w0, дээд w1, булангийн радиус доод r0, дээд r1. Доод голоос цагийн эсрэг."""
    c = [(w0 / 2, 0.0, r0), (w1 / 2, h, r1), (-w1 / 2, h, r1), (-w0 / 2, 0.0, r0)]
    out = []
    for i, (x, z, r) in enumerate(c):
        p, a, b = np.array((x, z)), np.array(c[i - 1][:2]), np.array(c[(i + 1) % 4][:2])
        da, db = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p)
        k = r / math.tan(math.acos(np.clip(da @ db, -1, 1)) / 2)
        s, e = p + da * k, p + db * k
        out += [(1 - t) ** 2 * s + 2 * t * (1 - t) * (p * 0.94 + (s + e) * 0.03) + t * t * e for t in np.linspace(0, 1, 14)]
    P = np.array(out + [out[0]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    t = np.linspace(0, d[-1], n * 4 + 1)[:-1]
    P = np.stack([np.interp(t, d, P[:, k]) for k in (0, 1)], 1)
    P[:, 1] -= belly * np.maximum(0, 1 - (P[:, 0] / (w0 / 2)) ** 2) * (P[:, 1] < h * 0.3)
    return P


def inset(P, e):
    """Битүү тоймыг дотогш e зайд."""
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    n = np.stack([-t[:, 1], t[:, 0]], 1) / np.linalg.norm(t, axis=1)[:, None]
    return P + n * e


def body(B, P, D, bulge=0.012, open_=0.0, soft=0.0, seed=0, top=None):
    """Хоёр нүүр (төв рүүгээ зөөлөн товгор), дундуур нь дотогш хонхойсон хажуу, ирмэгээр нь хөвөө, оёдол. Буцаах: урд нүүрний y(x, z)."""
    r = np.random.default_rng(seed)
    c = P.mean(0)
    ph = r.uniform(0, 6.28, 6)

    def face(x, z):
        k = np.array([np.linalg.norm(q - c) for q in P])
        an = np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])
        o = np.argsort(an)
        rad = np.interp(np.arctan2(z - c[1], x - c[0]), an[o], k[o], period=TAU)
        s = np.clip(np.hypot(x - c[0], z - c[1]) / rad, 0, 1)
        crease = soft * (np.sin(x * 30 + z * 17 + ph[0]) + 0.7 * np.sin(z * 41 - x * 12 + ph[1]) + 0.5 * np.sin(x * 55 + ph[2])) * (1 - s ** 4)
        return D / 2 + bulge * (1 - s ** 2.6) + crease * 0.5
    for sg in (-1, 1):
        rows = []
        for s in np.linspace(1, 0, 13):
            q = c + (P - c) * s
            rows.append(np.stack([q[:, 0], sg * face(q[:, 0], q[:, 1]), q[:, 1]], 1))
        rows = np.array(rows)
        B.grid(rows, 0, wrap=True, uv=np.stack([rows[..., 0] + 0.4, rows[..., 2]], -1))
        B.tube(np.stack([P[:, 0], np.full(len(P), sg * (D / 2 + 0.0005)), P[:, 1]], 1), 0.0021, 0, 8, closed=True)
        q = inset(P, 0.0075)
        q = np.concatenate([q, q[:1]])
        y = face(q[:, 0], q[:, 1])
        B.stitch(np.stack([q[:, 0], sg * y, q[:, 1]], 1), np.tile((0, sg * 1.0, 0), (len(q), 1)))
    rows = []
    for t in np.linspace(-1, 1, 13):
        q = inset(P, 0.006 * (1 - abs(t) ** 3) + 0.0004)
        rows.append(np.stack([q[:, 0], np.full(len(P), t * D / 2), q[:, 1]], 1))
    B.grid(np.array(rows), 0, wrap=True)
    return face


def arch(x, z0, h, y=0.0, n=36, p=2.4):
    """Бариулын нум: хөл нь босоо, дээд тал нь хавтгайвтар."""
    t = np.linspace(math.pi, 0, n)
    cx, sz = np.cos(t), np.sin(t)
    return np.stack([x * np.sign(cx) * np.abs(cx) ** (2 / p), np.full(n, y), z0 + h * np.abs(sz) ** (2 / p)], 1)


def flap(B, face, w, H, D, drop, corner, lift=0.004, back=0.03, shape=2.6, fine=1):
    """Таг: араас дээгүүр урд тал руу бүрсэн, доод булан нь дугуй, ирмэгээрээ оёсон. Буцаах: урд нүүрний цэг (x, доошоо s) -> 3D."""
    n, m = 40 * fine, 46 * fine
    path = []                                               # (y, z, normal)
    y0 = D / 2 + 0.003
    for z in np.linspace(H - back, H - 0.012, 6):
        path.append((y0, z))
    for a in np.linspace(0, math.pi, 12)[1:-1]:
        path.append((y0 * math.cos(a), H - 0.012 + 0.016 * math.sin(a) ** 0.7))
    zs = np.linspace(H - 0.012, H - drop, m)
    k = len(path)
    rows = {0: [], 1: []}
    edge, en = [], []
    for j in range(k + m):
        front = j >= k
        z = zs[j - k] if front else path[j][1]
        dn = max(0.0, (H - z - (drop - corner)) / corner) if front else 0.0
        half = w / 2 * (1 - min(1.0, dn) ** shape) ** (1 / shape) if dn else w / 2
        half = max(half, 0.0008)
        x = np.linspace(-half, half, n)
        if front:
            y = -np.array([max(float(face(np.array([q]), np.array([z]))[0]), D / 2) for q in x]) - lift
            if j == k:
                y = np.full(n, -(D / 2 + lift * 0.9))
        else:
            y = np.full(n, path[j][0] if path[j][0] > 0 else path[j][0] * (D / 2 + lift) / y0)
        rows[0].append(np.stack([x, y, np.full(n, z)], 1))
    P = np.array(rows[0])
    du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0)
    N = np.cross(du, dv)
    N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
    if N[k + 5, n // 2, 1] > 0:
        N = -N
    B.grid(P, 0, uv=np.stack([P[..., 0] + 0.4, np.repeat(np.arange(k + m)[:, None] * 0.005, n, 1)], -1))
    B.grid(P - N * 0.0026, 0)
    left, right = P[:, 0], P[::-1, -1]
    rim = np.concatenate([left, right[1:]]) - np.concatenate([N[:, 0], N[::-1, -1][1:]]) * 0.0013
    B.tube(rim, 0.0017, 0, 8)
    e = 0.0065
    L, Ln = [], []
    for j in list(range(k + m - 3 * fine)):
        half = abs(P[j, 0, 0])
        t = np.clip(e / max(half, 1e-6) / 2, 0, 0.5) * (n - 1)
        i = int(t)
        L.append(P[j, i] * (1 - (t - i)) + P[j, min(i + 1, n - 1)] * (t - i))
        Ln.append(N[j, i])
    L, Ln = np.array(L), np.array(Ln)
    keep = L[:, 2] > H - drop + e * 1.1
    L, Ln = L[keep | (np.arange(len(L)) < k)], Ln[keep | (np.arange(len(Ln)) < k)]
    mir, mn = L[::-1] * (-1, 1, 1), Ln[::-1] * (-1, 1, 1)
    B.stitch(np.concatenate([L, mir]), np.concatenate([Ln, mn]))
    return lambda x, z: -float(max(face(np.array([x]), np.array([z]))[0], D / 2)) - lift


def disc(x, z, a, b, n=32, p=2.0):
    t = np.arange(n) * TAU / n
    return [(x + a * math.copysign(abs(math.cos(q)) ** (2 / p), math.cos(q)), z + b * math.copysign(abs(math.sin(q)) ** (2 / p), math.sin(q))) for q in t]


def handle(B, x, z0, h, y, r=0.0062, tab=0.03, face=None):
    """Дугуй бариул, төмөр цагираг, арьсан тэвдэг."""
    line = arch(x, z0 + 0.012, h, y)
    B.tube(line, r, 0, 14, up=(0, 1, 0))
    s = np.sign(y) or -1
    e = line + np.array((0, 0, 1.0)) * 0
    c = np.array((0, y, z0))
    out = (e - c) / np.linalg.norm(e - c, axis=1)[:, None]
    B.stitch((e - out * r)[3:-3], -out[3:-3])
    for sx in (-1, 1):
        B.ring((sx * x, y, z0 + 0.006), 0.0098, 0.0017, (0, 1, 0))
        yy = lambda z: s * (float(face(np.array([sx * x]), np.array([z]))[0]) + 0.0002) if face else y
        pts = disc(sx * x, z0 - tab / 2 - 0.002, 0.0095, tab / 2, 28, 3.2)
        B.plate(pts, yy(z0 - tab / 2), 0.0028, 0, s, 0.001)
        B.plate(disc(sx * x, z0 - tab * 0.62, 0.0034, 0.0034, 20), yy(z0 - tab / 2) + s * 0.0026, 0.0018, 1, s, 0.0008)


def satchel(B):
    """Хатуу хэлбэртэй, тагтай, эргэдэг түгжээтэй ажлын цүнх."""
    H, D = 0.2, 0.105
    P = outline(0.285, 0.25, H, 0.016, 0.022)
    f = body(B, P, D, 0.007)
    y = flap(B, f, 0.245, H, D, 0.125, 0.05)
    B.plate(disc(0, H - 0.098, 0.017, 0.0115, 40, 4), y(0, H - 0.098), 0.0022, 1)
    B.plate(disc(0, H - 0.098, 0.0032, 0.0085, 24, 4), y(0, H - 0.098) - 0.002, 0.0062, 1)
    handle(B, 0.062, H + 0.003, 0.082, 0.0, 0.0068)
    for sx in (-1, 1):                                      # хажуугийн цагираг, ёроолын хөл
        B.ring((sx * 0.128, 0, H - 0.018), 0.0085, 0.0016, (0, 1, 0))
        for sy in (-1, 1):
            B.tube([(sx * 0.115, sy * 0.036, -0.0045), (sx * 0.115, sy * 0.036, -0.004), (sx * 0.115, sy * 0.036, 0.004)], (0.0035, 0.0052, 0.0052), 1, 14, up=(0, 1, 0))


def tote(B):
    """Зөөлөн том цүнх: ам нь онгорхой, хоёр урт бариул, дотор тал нь даавуун."""
    H, n = 0.27, 120
    ph = 1.3

    def ring(z, k=1.0):
        t = z / H
        w, d = (0.155 + 0.032 * t) * k, (0.062 - 0.012 * t ** 2) * k
        an = np.arange(n) * TAU / n
        p = 4.6 - 1.4 * t
        x = w * np.sign(np.cos(an)) * np.abs(np.cos(an)) ** (2 / p)
        y = d * np.sign(np.sin(an)) * np.abs(np.sin(an)) ** (2 / p)
        side = np.abs(np.cos(an)) ** 6
        x = x * (1 - 0.07 * side * t)                       # хажуу нь дотогшоо нугалаатай
        sag = 0.0022 * (np.sin(x * 34 + z * 25 + ph) + 0.8 * np.sin(z * 46 + x * 9)) * math.sin(math.pi * min(1, t * 1.05)) + 0.004 * t ** 3 * np.sin(2.3 * an + 0.6)
        return np.stack([x, y + np.sign(np.sin(an)) * sag, np.full(n, z) - 0.007 * t ** 6 * (1 - np.abs(np.cos(an)))], 1)
    rows = [ring(0.0, k) * (1, 1, 0) for k in (0.02, 0.35, 0.7, 0.93)] + [ring(0.0, 0.985) + (0, 0, 0.0008), ring(0.004)] + [ring(z) for z in np.linspace(0.012, H, 34)]
    B.grid(np.array(rows), 0, wrap=True)
    B.grid(np.array([ring(z, 1.0) * (0.984, 0.955, 1) for z in np.linspace(H, 0.01, 14)] + [ring(0.01, 0.02)]), 2, wrap=True)
    B.tube(ring(H) * (0.992, 0.978, 1), 0.0019, 0, 8, closed=True, up=(0, 0, 1))
    for z in (H - 0.008, 0.022):
        q = ring(z)
        q = np.concatenate([q, q[:1]])
        nn = q * (0.3, 3, 0)
        B.stitch(q, nn / np.linalg.norm(nn, axis=1)[:, None])
    y_at = lambda x, z, s: (lambda q: s * np.interp(x, *(lambda k: (q[k, 0][np.argsort(q[k, 0])], np.abs(q[k, 1])[np.argsort(q[k, 0])]))(q[:, 1] * s > 0.01)))(ring(z))
    for s, lean, hh in ((-1, 0.03, 0.17), (1, 0.012, 0.185)):
        line = []
        for z in np.linspace(H - 0.075, H, 9):
            line.append((-0.066, y_at(-0.066, z, s) + s * 0.0022, z))
        a = arch(0.066, H, hh, 0, 40, 2.2)[1:-1]
        up = [(x, y_at(-0.066 if x < 0 else 0.066, H, s) + s * 0.0022 + s * lean * ((z - H) / hh) ** 1.4, z) for x, _, z in a]
        line = np.array(line + up + [(-x, y_at(0.066, z, s) + s * 0.0022, z) for x, y, z in line[::-1]])
        B.tube(line, 0.0098, 0, 12, 0.17, up=(0, 1, 0))
        t = np.gradient(line, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        sd = np.cross(t, (0, 1, 0))
        for e in (-0.0072, 0.0072):
            B.stitch(line + sd * e + np.array((0, s * 0.0014, 0)), np.tile((0, s * 1.0, 0), (len(line), 1)))
        for x in (-0.066, 0.066):
            for z in (H - 0.066, H - 0.026):
                B.plate(disc(x, z, 0.0032, 0.0032, 18), y_at(x, z, s) + s * 0.0036, 0.0016, 1, s, 0.0007)


def baguette(B):
    """Мөрний богино цүнх: доошоо дугуй, цахилгаантай, өргөн нэг бариултай."""
    H, D = 0.135, 0.062
    P = outline(0.2, 0.262, H, 0.05, 0.02, belly=0.006)
    f = body(B, P, D, 0.011, soft=0.0016, seed=4)
    y = flap(B, f, 0.254, H, D, 0.088, 0.055, 0.0036, shape=2.1)
    z = H - 0.071
    B.ring((0, y(0, z) - 0.0024, z), 0.0125, 0.0021, (0, 1, 0), squash=0.8)
    B.plate(disc(0, z + 0.012, 0.005, 0.013, 24, 4), y(0, z + 0.012), 0.0032, 0)
    line = arch(0.112, H - 0.006, 0.155, 0, 48, 2.05)
    B.tube(line, 0.0115, 0, 12, 0.2, up=(0, 1, 0))
    B.tube(line, 0.0115, 0, 12, 0.2, up=(0, 1, 0))
    t = np.gradient(line, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    sd = np.cross(t, (0, 1, 0))
    for e in (-0.0085, 0.0085):
        B.stitch(line + sd * e - (0, 0.0021, 0), np.tile((0, -1.0, 0), (len(line), 1)))
    for sx in (-1, 1):
        B.ring((sx * 0.112, 0, H - 0.002), 0.0125, 0.0019, (0, 1, 0))


def chain(B):
    """Ширээсэн, гинжин оосортой жижиг цүнх."""
    H, D = 0.15, 0.062
    P = outline(0.225, 0.22, H, 0.014, 0.014)
    quilt = 0.026

    f = body(B, P, D, 0.005)
    w, drop = 0.222, 0.108
    soft = lambda x, z: f(x, z) + 0.0055 * (np.abs(np.sin(math.pi * (x + z) / quilt / 1.414)) * np.abs(np.sin(math.pi * (x - z) / quilt / 1.414))) ** 0.45
    y = flap(B, soft, w, H, D, drop, 0.03, 0.003, shape=4.0, fine=2)
    z = H - drop + 0.024
    B.plate(disc(0, z, 0.014, 0.0105, 40, 5), y(0, z) - 0.002, 0.0026, 1)
    B.ring((0, y(0, z) - 0.0058, z), 0.0058, 0.0012, (0, 1, 0))
    line = []                                               # гинж: хажуугийн нүхнээс гарч дээр нь овоорч, урдуур унжина
    ctl = np.array([(-0.1, 0.012, H - 0.004), (-0.092, 0.004, H + 0.012), (-0.045, -0.004, H + 0.014), (0.0, 0.01, H + 0.013), (0.05, 0.006, H + 0.014), (0.085, -0.012, H + 0.013), (0.098, -0.038, H + 0.002), (0.1, -0.046, H - 0.04), (0.092, -0.047, H - 0.085), (0.07, -0.047, H - 0.1),
                    (0.046, -0.047, H - 0.082), (0.042, -0.046, H - 0.03), (0.036, -0.034, H + 0.004), (0.02, -0.01, H + 0.017), (-0.03, 0.014, H + 0.016), (-0.07, 0.018, H + 0.014), (-0.1, 0.016, H + 0.0)])
    import jarvis_garment as JG
    line = np.array(JG.smooth([tuple(q) for q in ctl], 14))
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    n = int(d[-1] / 0.0078)
    for i in range(n):
        s = d[-1] * (i + 0.5) / n
        c = np.array([np.interp(s, d, line[:, k]) for k in range(3)])
        t = np.array([np.interp(min(d[-1], s + 0.003), d, line[:, k]) - np.interp(max(0, s - 0.003), d, line[:, k]) for k in range(3)])
        t /= np.linalg.norm(t)
        a = np.cross(t, (0.13, 0.4, 0.9))
        a /= np.linalg.norm(a)
        if i % 2:
            a = np.cross(t, a)
        an = np.arange(14) * TAU / 14
        B.tube(c + np.outer(np.cos(an) * 0.0062, t) + np.outer(np.sin(an) * 0.0038, a), 0.00125, 1, 6, up=np.cross(t, a), closed=True)
    for sx in (-1, 1):
        B.ring((sx * 0.1, 0.012, H - 0.002), 0.006, 0.0014, (1, 0, 0))


if __name__ == "__main__":
    out = sys.argv[1]
    for nm in sys.argv[2:]:
        if nm.startswith("f_"):
            fold(out, nm)
        else:
            b = Bag()
            {"satchel": satchel, "tote": tote, "baguette": baguette, "chain": chain}[nm[2:]](b)
            b.save(out, nm)
