"""JARVIS: хөнгөн ган каркас (LGS) байшингийн рендер. jarvis_lgs.scene3d-ийн JSON-оос: "frame" = цайрдсан C, U профилийн нүцгэн каркас, "house" = ханын давхарга, дээвэр, цонхтой бэлэн байшин.

Ажиллуулах:  blender -b --factory-startup -P jarvis_lgs.py -- scene.json out.png frame|house [day|evening|winter] [preview|final]
Каркас нь зураг, түүвэртэй ижил элементүүдээс, нүх, фронтон, дээврийн хавтгай, фасадын зузаан, өнгөлгөө ч мөн тэндээс. Метр, y=0 нь урд тал. Мод, өвс, камер, шил нь jarvis_frame.py-ийнх.
"""
import json
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jarvis_archviz as A
import jarvis_frame as F

F.GROUND = GROUND = -0.30
CHECK, INNER = F.CHECK, 0.13                 # каркас, дотор хавтангийн зузаан
SKIP = ("purlin", "strap")                   # 3D зурагтай адил: каркас нь харагдана
WALL = {"stone": (0.42, 0.31, 0.21), "render": (0.78, 0.74, 0.67), "wood": (0.42, 0.22, 0.10), "dark": (0.075, 0.05, 0.036), "metal": (0.30, 0.32, 0.34)}


# ---------- Каркас ----------
def profile(m, low):
    """Огтлолын олон өнцөгтүүд (nr, v хавтгайд). Ханын өндөр нь урт тал дагуу; хос профиль нуруугаараа нийлнэ."""
    (a, b), t = m["d"], max(m["t"], 0.0025)       # нимгэн хуудсыг харагдахаар бага зэрэг зузаан
    if m["p"] == "S":
        return [[(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)]]
    turn = b > a
    h, w = (b, a) if turn else (a, b)
    f, lip, out = w / m["n"], 0.015 if m["p"] == "C" else 0.0, []
    for side in ((1, -1) if m["n"] == 2 else (1 if low else -1,)):
        o = 0.0 if m["n"] == 2 else -side * w / 2
        q = [(-h / 2, 0), (h / 2, 0), (h / 2, f)] + ([(h / 2 - lip, f), (h / 2 - lip, f - t)] if lip else []) + [(h / 2 - t, f - t if lip else f), (h / 2 - t, t), (t - h / 2, t), (t - h / 2, f - t if lip else f)]
        q += [(lip - h / 2, f - t), (lip - h / 2, f)] if lip else []
        q = [(x, o + side * y) for x, y in q + [(-h / 2, f)]]
        q = q if side > 0 else q[::-1]
        out.append([(y, x) for x, y in reversed(q)] if turn else q)
    return out


def frame(S, mat, roles=None):
    verts, faces = [], []
    for i, m in enumerate(S["members"]):
        if m["role"] in SKIP or roles and m["role"] not in roles:
            continue
        p, q = m["pts"]
        if m["role"] == "brace" and i % 2:                  # огтлолцсон хоёр тууз нэг хавтгайд давхцахгүй
            p, q = [[c[j] + m["nr"][j] * 0.003 for j in range(3)] for c in (p, q)]
        low = m["role"] != "track" or min(abs(p[2] - z) for z in S["levels"]) < 0.08      # доод налуур дээш, дээд нь доош нээлттэй
        for sec in profile(m, low):
            k, n = len(verts), len(sec)
            verts += [[c[j] + m["nr"][j] * a + m["v"][j] * b for j in range(3)] for c in (p, q) for a, b in sec]
            faces += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)] + [tuple(range(k, k + n))[::-1], tuple(range(k + n, k + 2 * n))]
    ob = A.mesh("Каркас", verts, faces, mat)
    A.fix_normals(ob)
    return ob


# ---------- Байшин ----------
class Solid:
    """Нэг материалын олон биеийг нэг торонд."""

    def __init__(self, name, mat):
        self.name, self.mat, self.v, self.f = name, mat, [], []

    def prism(self, low, high):
        k, n = len(self.v), len(low)
        self.v += [tuple(p) for p in low] + [tuple(p) for p in high]
        self.f += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)] + [tuple(range(k, k + n))[::-1], tuple(range(k + n, k + 2 * n))]

    def done(self):
        if self.v:
            A.fix_normals(A.mesh(self.name, self.v, self.f, self.mat))


class Side:
    """Нэг давхрын нэг ханын тэнхлэг: дагуух s, гадагш o."""

    def __init__(self, W, ring, skin):
        near = [min(range(len(ring)), key=lambda i: math.dist(ring[i], W[k])) for k in "ab"]
        a, b = [ring[i] if math.dist(ring[i], W[k]) < 0.16 else W[k] for i, k in zip(near, "ab")]
        L = math.dist(a, b)
        self.a, self.n, self.t, self.len = a, W["n"], ((b[0] - a[0]) / L, (b[1] - a[1]) / L), L
        ds = math.dist(a, W["a"])
        self.ops = [(o[0] + ds, o[1] + ds, W["z"] + o[2], W["z"] + o[3], o[4]) for o in W["ops"]]
        self.z0, self.z1 = W["z"], W["z"] + W["h"]
        self.ext = []
        for i in near:                                     # гүдгэр буланг дараагийн хана нь эхэндээ бүрнэ: нэг хавтгайд давхцвал хар толбо гарна
            p, c, q = ring[i - 1], ring[i], ring[(i + 1) % len(ring)]
            self.ext.append(skin if len(self.ext) == 0 and (c[0] - p[0]) * (q[1] - c[1]) - (c[1] - p[1]) * (q[0] - c[0]) > 0 else 0.0)

    def at(self, s, o, z):
        return (self.a[0] + self.t[0] * s + self.n[0] * o, self.a[1] + self.t[1] * s + self.n[1] * o, z)

    def box(self, B, s0, s1, o0, o1, z0, z1):
        if s1 - s0 > 1e-3 and z1 - z0 > 1e-3:
            q = ((s0, o0), (s1, o0), (s1, o1), (s0, o1))
            B.prism([self.at(s, o, z0) for s, o in q], [self.at(s, o, z1) for s, o in q])

    def around(self, B, s0, s1, o0, o1, z0, z1):
        """Нүхийг тойрсон хана."""
        marks = sorted({s0, s1} | {v for o in self.ops for v in o[:2] if s0 < v < s1})
        for a, b in zip(marks, marks[1:]):
            z = z0
            for o in sorted((o for o in self.ops if o[0] <= a + 1e-4 and o[1] >= b - 1e-4), key=lambda o: o[2]):
                self.box(B, a, b, o0, o1, z, o[2])
                z = o[3]
            self.box(B, a, b, o0, o1, z, z1)


def grow(pts, out, d):
    """Фронтоны хоёр захыг фасадын зузаанаар, дээврийн налуугаар нь өргөнө."""
    k = 1 if abs(out[0]) > 0.5 else 0
    lo, hi = min(p[k] for p in pts), max(p[k] for p in pts)
    zb = min(p[2] for p in pts)

    def up(v):                                             # тухайн захын дээд ирмэгийн налуу
        top = {}
        for p in pts:
            if p[2] > zb + 1e-6:
                top[round(p[k], 3)] = p[2]
        q = sorted(top.items())
        if len(q) < 2:
            return 0.0
        (a, za), (b, zb1) = (q[0], q[1]) if v == lo else (q[-1], q[-2])
        return (zb1 - za) / abs(b - a)
    res = []
    for p in pts:
        q = list(p)
        if abs(p[k] - lo) < 1e-4 or abs(p[k] - hi) < 1e-4:
            v = lo if abs(p[k] - lo) < 1e-4 else hi
            q[k] += -d if v == lo else d
            if p[2] > zb + 1e-6:
                q[2] = max(zb + 0.02, p[2] - d * max(0.0, up(v)))
        res.append(q)
    return res


def roofing(S, M):
    """Дээврийн хавтгай бүр: зузаан, доод өнгөлгөө, босоо нугалаастай хуудас."""
    slab, seam = Solid("Дээврийн хавтан", M["fascia"]), Solid("Дээврийн хуудас", M["roof"])
    for f in S["roofs"]:
        slab.prism([(x, y, z - 0.15) for x, y, z in f], [(x, y, z) for x, y, z in f])
        seam.prism([(x, y, z + 0.002) for x, y, z in f], [(x, y, z + 0.022) for x, y, z in f])
        a, b, c = f[0], f[1], f[2]
        u, w = [b[i] - a[i] for i in range(3)], [c[i] - b[i] for i in range(3)]
        n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        g = math.hypot(n[0], n[1])
        if abs(n[2]) < 1e-9 or g / abs(n[2]) < 0.05 or CHECK:
            continue
        d = (-n[1] / g, n[0] / g)                          # ирмэг (хэвтээ) чиглэл; нугалаас түүнд перпендикуляр
        e = (-d[1], d[0])
        pos = [p[0] * d[0] + p[1] * d[1] for p in f]
        s = math.floor(min(pos) / 0.45) * 0.45 + 0.225
        while s < max(pos):
            hit = []
            for i, p in enumerate(f):
                q, pa, pb = f[(i + 1) % len(f)], pos[i], pos[(i + 1) % len(f)]
                if (pa - s) * (pb - s) < 0:
                    k = (s - pa) / (pb - pa)
                    hit.append([p[j] + (q[j] - p[j]) * k for j in range(3)])
            if len(hit) == 2 and math.dist(*hit) > 0.15:
                q = [(h[0] + d[0] * v, h[1] + d[1] * v, h[2]) for h, v in ((hit[0], -0.012), (hit[0], 0.012), (hit[1], 0.012), (hit[1], -0.012))]
                seam.prism([(x, y, z + 0.01) for x, y, z in q], [(x, y, z + 0.055) for x, y, z in q])
            s += 0.45
    slab.done(), seam.done()


def house(S, M, P):
    skin, ring = S["skin"], S["storeys"][0]
    out, inn = Solid("Гадна хана", M["wall"]), Solid("Дотор хана", M["iwall"])
    fr, gl, sill, leaf = Solid("Цонхны хүрээ", M["frame"]), Solid("Шил", M["glass"]), Solid("Цонхны тавцан", M["frame"]), Solid("Хаалга", M["door"])
    base = Solid("Цоколь", M["plinth"])
    for W in S["walls"]:
        D = Side(W, ring, skin)
        D.around(out, -D.ext[0], D.len + D.ext[1], 0.0, skin, D.z0 - 0.02, D.z1)
        D.around(inn, 0, D.len, -INNER, 0.0, D.z0, D.z1)
        if D.z0 < 0.01:
            D.box(base, -max(0.0, D.ext[0] - 0.03), D.len, 0.0, max(0.05, skin - 0.03), GROUND, -0.02)
        for a, b, z0, z1, kind in D.ops:
            o, t = 0.02, 0.06
            if kind == "door":
                D.box(leaf, a + t, b - t, o, o + 0.05, z0, z1 - t)
                D.box(gl, a + (b - a) * 0.68, a + (b - a) * 0.80, o + 0.045, o + 0.062, z0 + 0.35, z1 - 0.35)
                for s in (a, b - t):
                    D.box(fr, s, s + t, o - 0.02, o + 0.07, z0, z1)
                D.box(fr, a, b, o - 0.02, o + 0.07, z1 - t, z1)
                D.box(sill, a, b, 0.0, skin + 0.02, z0 - 0.03, z0 + 0.01)
                D.box(base, a - 0.35, b + 0.35, skin, skin + 1.1, GROUND, z0 - 0.03)
                if not S["porch"]:
                    D.box(base, a - 0.35, b + 0.35, skin + 1.1, skin + 1.4, GROUND, (z0 + GROUND) / 2)
                continue
            n = max(1, round((b - a) / 0.95))
            gv = [D.at(s, o + 0.03, z) for s, z in ((a, z0), (b, z0), (b, z1), (a, z1))]
            k = len(gl.v)
            gl.v += gv
            gl.f.append((k, k + 1, k + 2, k + 3))
            for i in range(n + 1):
                s = min(max(a + (b - a) * i / n - t / 2, a), b - t)
                D.box(fr, s, s + t, o, o + 0.06, z0, z1)
            for z in (z0, z1 - t):
                D.box(fr, a, b, o, o + 0.06, z, z + t)
            D.box(sill, a - 0.03, b + 0.03, o, skin + 0.04, z0 - 0.03, z0 + 0.005)
        if S["flat"]:
            D.box(sill, -D.ext[0] - 0.03, D.len - INNER - 0.03, -INNER - 0.03, skin + 0.03, D.z1, D.z1 + 0.05)
    for e in S["ends"]:
        q, zb = grow(e["pts"], e["out"], skin if e.get("wide", True) else 0.0), min(p[2] for p in e["pts"])
        out.prism([(p[0] - e["out"][0] * 0.02, p[1] - e["out"][1] * 0.02, p[2] - 0.01) for p in q], [(p[0] + e["out"][0] * skin, p[1] + e["out"][1] * skin, p[2] - 0.01 - (skin * e.get("k", 0.0) if p[2] > zb + 1e-4 else 0.0)) for p in q])
    wood = Solid("Саравчны багана", M["wall2"])
    for m in S["members"]:                                 # саравчны багана, дам нурууг бүрж өнгөлнө
        if m["role"] in ("post", "beam"):
            a, b = m["d"][0] / 2 + 0.035, m["d"][1] / 2 + 0.035
            q = [[[c[j] + m["nr"][j] * x + m["v"][j] * y for j in range(3)] for x, y in ((-a, -b), (a, -b), (a, b), (-a, b))] for c in m["pts"]]
            wood.prism(*q)
    if S["porch"]:
        x0, y0, x1, y1 = S["porch"]
        base.prism([(x, y, GROUND) for x, y in ((x0 - 0.1, y0 - 0.1), (x1 + 0.1, y0 - 0.1), (x1 + 0.1, y1), (x0 - 0.1, y1))], [(x, y, -0.02) for x, y in ((x0 - 0.1, y0 - 0.1), (x1 + 0.1, y0 - 0.1), (x1 + 0.1, y1), (x0 - 0.1, y1))])
        base.prism([(x, y, GROUND) for x, y in ((x0, y0 - 0.4), (x1, y0 - 0.4), (x1, y0 - 0.1), (x0, y0 - 0.1))], [(x, y, GROUND / 2) for x, y in ((x0, y0 - 0.4), (x1, y0 - 0.4), (x1, y0 - 0.1), (x0, y0 - 0.1))])
    for B in (out, inn, fr, gl, sill, leaf, base, wood):
        B.done()
    roofing(S, M)
    # шал, тааз, дотор гэрэл
    R, tops = F.Ring(ring), S["levels"][1:] + [min(p[2] for f in S["roofs"] for p in f)]
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    for k, (z, zt) in enumerate(zip(S["levels"], tops)):
        F.plate("Шал", R.off(-0.02), z + 0.012, M["floor"])
        F.plate("Тааз", R.off(-0.02), zt - 0.03 if k < len(S["levels"]) - 1 else S["walls"][-1]["z"] + min(S["walls"][-1]["h"], 2.8) - 0.01, M["iwall"], True)
        rnd = random.Random(k)
        for i in range(8):
            p = (min(xs) + (max(xs) - min(xs)) * (i + 0.5) / 8, min(ys) + (max(ys) - min(ys)) * rnd.uniform(0.2, 0.8))
            if F.inside(p, ring):
                bpy.ops.object.light_add(type="AREA", location=(*p, z + 2.4))
                lamp = bpy.context.active_object.data
                lamp.energy, lamp.size, lamp.color = 14.0 + P["interior"] * 0.6, 0.9, (1.0, 0.80, 0.58)


# ---------- Орчин ----------
def surroundings(S, M, P, mode):
    L, B, y0 = S["L"], S["B"], min(0.0, S["y0"])
    big = 160
    A.box("Газар", -big, -big, GROUND - 0.05, 2 * big + L, 2 * big + B, 0.05, M["ground"])
    door = next((D for W in S["walls"] if W["z"] < 0.01 and W["n"][1] < -0.5 for D in [Side(W, S["storeys"][0], 0.0)] if any(o[4] == "door" for o in D.ops)), None)
    path = None
    if mode == "frame":
        A.box("Талбай", -5, y0 - 5, GROUND - 0.02, L + 10, B - y0 + 10, 0.03, M["soil"])
        R = F.Ring(S["storeys"][0])
        slab = Solid("Суурийн хавтан", M["slab"])
        slab.prism([(*p, GROUND) for p in R.off(0.12)], [(*p, -0.003) for p in R.off(0.12)])
        if S["porch"]:
            x0, a, x1, b = S["porch"]
            q = ((x0 - 0.12, a - 0.12), (x1 + 0.12, a - 0.12), (x1 + 0.12, b), (x0 - 0.12, b))
            slab.prism([(*p, GROUND) for p in q], [(*p, -0.004) for p in q])
        slab.done()
    elif door:
        o = next(o for o in door.ops if o[4] == "door")
        x, y, _ = door.at((o[0] + o[1]) / 2, 0.3, 0)
        path = (x - 0.9, x + 0.9)
        A.box("Явган зам", path[0], y0 - 14, GROUND, 1.8, y - y0 + 14, 0.04, M["path"])
    if mode == "house":
        for i, D in enumerate(Side(W, S["storeys"][0], S["skin"]) for W in S["walls"] if W["z"] < 0.01):      # ус зайлуулах хаяавч; дотор буланд давхцах тул өндөр нь ялимгүй зөрнө
            b = Solid("Хаяавч", M["path"])
            D.box(b, -0.8 if D.ext[0] else 0.0, D.len, 0.0, 0.8, GROUND - 0.02, GROUND + 0.03 + i * 0.001)
            b.done()
    F.backdrop(P)
    if P["snow"]:
        return
    rnd = random.Random(11)
    kinds = [F.tree(M, i, h) for i, h in enumerate((6.5, 8.0, 5.2))]
    spots = [(-8.5, 5.0), (-10, B * 0.9), (L + 9, B * 0.6), (L + 12, B + 3)] + [(-24 + i * (L + 48) / 13 + rnd.uniform(-1.2, 1.2), B + 12 + rnd.uniform(-2, 5)) for i in range(14)]
    spots += [(L + 18 + rnd.uniform(-2, 4), -4 + i * 4.5) for i in range(6)] + [(-19 + rnd.uniform(-4, 2), -2 + i * 4.5) for i in range(6)]
    back = [(-70 + i * 4.2 + rnd.uniform(-1.5, 1.5), B + 30 + rnd.uniform(-4, 8)) for i in range(int((L + 150) / 4.2))] + [(sx + rnd.uniform(-4, 4), -20 + i * 4.5) for sx in (-46, L + 46) for i in range(12)]
    for i, (x, y) in enumerate(spots + ([] if CHECK else back)):
        far = i >= len(spots)
        F.place(kinds[i % 3], x, y, rnd.uniform(0, 6.28), rnd.uniform(1.1, 1.7) if far else rnd.uniform(0.85, 1.25))
    if mode == "house":
        pad = F.Ring(S["storeys"][0]).off(1.6)
        px = S["porch"]
        F.beds(M, F.Ring(S["storeys"][0]), 1.2, lambda x, y: bool(path) and path[0] - 0.5 < x < path[1] + 0.5 and y < B * 0.6 or bool(px) and px[0] - 1.0 < x < px[2] + 1.0 and px[1] - 1.4 < y < px[3])
        F.grass(M, (-14, y0 - 16, L + 18, B * 0.7), lambda x, y: F.inside((x, y), pad) or bool(path) and path[0] - 0.6 < x < path[1] + 0.6 and y < B * 0.6 or bool(px) and px[0] - 1.4 < x < px[2] + 1.4 and px[1] - 1.6 < y < px[3])


def materials(S, P):
    M = F.materials(dict(S, clad="wood"), P)
    fin = S["clad"] if S["clad"] in WALL else "render"
    c, snow = WALL[fin], P["snow"]
    M["wall"] = A.mat("Фасад", c, 0.35 if fin == "metal" else 0.8, metal=0.5 if fin == "metal" else 0.0, noise_var=0.5 if fin in ("wood", "dark") else 0.0, bump=0.12 if fin == "render" else 0.0)
    if fin in ("stone", "metal"):
        A.texture(M["wall"], {"stone": "stone", "metal": "panel"}[fin], c)
    elif fin in ("wood", "dark"):
        battens(M["wall"])
    M.update({
        "zinc": A.mat("Цайрдсан ган", (0.60, 0.61, 0.62), 0.42, metal=0.6, noise_var=0.35), "door": A.mat("Хаалга", (0.16, 0.075, 0.035), 0.45, noise_var=0.3), "wall2": A.mat("Багана", (0.30, 0.16, 0.075), 0.55, noise_var=0.3),
        "roof": A.mat("Дээврийн хуудас", (0.9, 0.92, 0.95) if snow else (0.055, 0.06, 0.068), 0.7 if snow else 0.42, metal=0.0 if snow else 0.55), "fascia": A.mat("Дээврийн зах", (0.075, 0.078, 0.085), 0.5),
        "plinth": A.mat("Цоколь", (0.26, 0.255, 0.25), 0.85, bump=0.15), "path": A.mat("Бетон зам", (0.9, 0.92, 0.95) if snow else (0.40, 0.39, 0.37), 0.85, bump=0.1),
        "slab": A.mat("Бетон суурь", (0.46, 0.45, 0.43), 0.85, bump=0.12, noise_var=0.2),
    })
    return M


def battens(m):
    """Босоо модон зурвасны ан: x+y дагуу 140 мм."""
    nt = m.node_tree
    pos, sep, add, wave = (nt.nodes.new(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath"))
    com, b = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeBump")
    wave.operation, wave.inputs[1].default_value = "PINGPONG", 0.07
    com.operation, com.inputs[1].default_value = "GREATER_THAN", 0.006
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 1.0, 0.02
    nt.links.new(pos.outputs["Position"], sep.inputs[0]), nt.links.new(sep.outputs["X"], add.inputs[0]), nt.links.new(sep.outputs["Y"], add.inputs[1])
    nt.links.new(add.outputs[0], wave.inputs[0]), nt.links.new(wave.outputs[0], com.inputs[0]), nt.links.new(com.outputs[0], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], nt.nodes.get("Principled BSDF").inputs["Normal"])


def main(argv):
    path, out, mode = argv[:3]
    preset, quality = (argv + ["day", "preview"][len(argv) - 3:])[3:5]
    with open(path, encoding="utf-8") as f:
        S = json.load(f)
    A.clear()
    P = dict(A.PRESETS.get(preset, A.PRESETS["day"]))
    if preset == "day":
        P["sun_rot"] = 232 if mode == "frame" else 305
    M = materials(S, P)
    if mode == "frame":
        frame(S, M["zinc"])
    else:
        house(S, M, P)
    surroundings(S, M, P, mode)
    A.world(P)
    F.camera(S, mode, rise=0.24)
    device = A.setup_render(quality, P)
    if quality != "final" and not CHECK:
        bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1280, 720
        bpy.context.scene.cycles.samples = 64
    bpy.context.scene.render.filepath = out
    print(f"JARVIS_ARCHVIZ device={device} mode={mode}", flush=True)
    bpy.ops.render.render(write_still=True)
    A.NA.polish(out, 0.3 if P["facade"] else 0.14)
    print("JARVIS_ARCHVIZ_DONE " + out, flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if args:
        main(args)
