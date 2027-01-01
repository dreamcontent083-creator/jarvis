"""JARVIS: зөөлөн тавилгын геометр: дэр, хөнжил, жийргэвч (soft_goods.npz, bake_soft.py-ээр физикээр бодсон), бүрээстэй зөөлөн хэсэг, оёдол.

jarvis_interior3d.py-ийн цуглуулагч (bin) руу нэмнэ: use(bin, rnd)-ийг эхлээд дуудна.
"""
import math
import os

import numpy as np

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "soft_goods.npz")
_bin = rnd = None
_data = None


def use(bin_, rnd_):
    global _bin, rnd
    _bin, rnd = bin_, rnd_


def ready():
    """Бэлэн загварын файл уншигдах эсэх (байхгүй бол энгийн хэлбэрээр зурна)."""
    global _data
    if _data is None:
        try:
            with np.load(FILE) as z:
                _data = {k: z[k] for k in z.files}
        except Exception as x:
            print(f"JARVIS_ROOM soft goods: {x!r}", flush=True)
            _data = {}
    return bool(_data)


def size(name):
    v = _data[name + ".v"]
    return (v.max(0) - v.min(0)) / 1e4


def edge(name):
    """Дэрний хүрээ: (өргөний, өндрийн) хагас нь хамгийн ихтэйгээ харьцуулсан хувь, -1..1 байрлалаар."""
    v = _data[name + ".v"].astype(float)
    x, z = v[:, 0] / np.abs(v[:, 0]).max(), v[:, 2] / v[:, 2].max() * 2 - 1
    c = np.linspace(-1, 1, 15)

    def table(a, b):
        rows = []
        for sg in (-1, 1):                                # хоёр тал нь өөр өөр хотойсон байдаг
            r = np.array([(a[np.abs(b - q) < 0.09] * sg).max() for q in c])
            rows.append(np.convolve(np.pad(r, 1, mode="edge"), (0.25, 0.5, 0.25), "valid"))
        return lambda q, side: max(0.6, float(np.interp(q, c, rows[side > 0])))
    return table(x, z), table(z, x)


def goods(name, T, material, k=(1, 1, 1), at=None, seam=0.0, second=None, flip=False, trim=None):
    """Бэлэн загварыг тавина. k: тэнхлэг бүрийн масштаб, at(u, v, z): загварын → тавилгын координат, second: дотор талын материал,
    seam: оёдлын хөвөөний радиус (м), trim: хөвөөний материал."""
    v = _data[name + ".v"] / 1e4 * np.array(k) * ((-1, 1, 1) if flip else (1, 1, 1))
    if at:
        v = [at(*p) for p in v.tolist()]
    else:
        v = v.tolist()
    pts = [tuple(T(*p)) for p in v]
    f, uv, luv, mt = _data[name + ".f"], _data[name + ".uv"] / 1e4, _data.get(name + ".luv"), _data.get(name + ".m")
    o = np.array([rnd.random() * 7, rnd.random() * 7])
    luv = (luv / 1e4 if luv is not None else uv[f.ravel()]) * (k[0], k[1]) + o
    luv = luv.reshape(-1, 4, 2)
    for m, pick in ((material, mt != 1 if second else slice(None)), (second, mt == 1 if second else None)):
        if not m:
            continue
        g = _bin(m, 0.0, 2)
        n = len(g["v"])
        g["v"] += pts                                     # хоёр материалтай үед илүү орой нь талд холбогдохгүй
        g["f"] += [tuple(n + i for i in q) for q in f[pick].tolist()]
        g["uv"] += [tuple(p) for p in luv[pick].reshape(-1, 2).tolist()]
        g["c"] += [1.0] * len(f[pick])
    s = _data[name + ".s"]
    if seam and len(s):
        n = len(s) // 2 if name.startswith(("seat", "back")) else len(s)      # суудал: дээд, доод хоёр оёдолтой
        for i in range(0, len(s), n):
            cord(trim or material, [pts[j] for j in s[i:i + n]], seam)


def cord(material, pts, r, closed=True, n=6):
    """Оёдлын хөвөө: битүү муруйн дагуух нарийн хоолой."""
    p = np.array(pts, float)
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    if not closed:
        t[0], t[-1] = p[1] - p[0], p[-1] - p[-2]
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    a = np.zeros_like(t)
    a[np.arange(len(t)), np.abs(t).argmin(1)] = 1.0
    x = np.cross(t, a)
    for i in range(1, len(x)):                            # цагираг мушгирахгүй
        y = x[i - 1] - t[i] * np.dot(x[i - 1], t[i])
        x[i] = y if np.linalg.norm(y) > 1e-6 else x[i]
    x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
    y = np.cross(t, x)
    g = _bin(material, 0.0, 2)
    k, m = len(g["v"]), len(p)
    for i in range(m):
        g["v"] += [tuple(p[i] + r * (x[i] * math.cos(6.2832 * j / n) + y[i] * math.sin(6.2832 * j / n))) for j in range(n)]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for i in range(m if closed else m - 1):
        q = (i + 1) % m
        for j in range(n):
            h = (j + 1) % n
            g["f"].append((k + i * n + j, k + i * n + h, k + q * n + h, k + q * n + j))
            e = s[i] + r
            g["uv"] += [(s[i], r * j), (s[i], r * (j + 1)), (e, r * (j + 1)), (e, r * j)]
            g["c"].append(0.93)


def _wave(p, q):
    return (math.sin(q[0] * p[0] + q[1] * p[1] + q[2] * p[2] + q[3]) + math.sin(q[4] * p[0] - q[5] * p[1] + q[6] * p[2] + q[7])) / 2


def pad(material, u0, v0, z0, u1, v1, z1, T, r=0.03, crown=0.008, lump=0.0015, step=0.03, var=1.0, welt=()):
    """Бүрээстэй зөөлөн хэсэг: ирмэг нь бөөрөнхий, тал бүр нь дотроосоо дүүрсэн, бага зэрэг тэгш бус. Товгор нь хэмжээнээс гадагш crown хүртэл.
    welt: оёдлын хөвөөтэй талууд ('z1': дээд, 'z0', 'v1': урд, 'v0', 'u0', 'u1')."""
    lo, hi = (min(u0, u1), min(v0, v1), min(z0, z1)), (max(u0, u1), max(v0, v1), max(z0, z1))
    d = [hi[i] - lo[i] for i in range(3)]
    if min(d) < 0.004:
        return
    r = min(r, min(d) * 0.49)
    q = [rnd.uniform(4, 13) for _ in range(8)]
    ts = []
    for i in range(3):                                    # ирмэг орчимдоо нягт тор
        n = max(2, min(26, round((d[i] - 2 * r) / step)))
        e = [r * (1 - math.cos(a * math.pi / 8)) for a in range(4)]
        ts.append([lo[i] + v for v in e] + [lo[i] + r + (d[i] - 2 * r) * j / n for j in range(n + 1)] + [hi[i] - v for v in e[::-1]])
    g = _bin(material, 0.0, 2)
    seen, o = {}, (rnd.random() * 7, rnd.random() * 7)

    def point(p, ax, sg):
        key = tuple(round(x, 5) for x in p)
        if key in seen:
            return seen[key]
        c = [min(max(p[i], lo[i] + r), hi[i] - r) for i in range(3)]
        w = [p[i] - c[i] for i in range(3)]
        n = math.sqrt(sum(x * x for x in w)) or 1.0
        w = [x / n for x in w]
        b = 1.0
        for i in range(3):
            if i != ax:
                b *= 1 - (2 * (p[i] - lo[i]) / d[i] - 1) ** 2 if d[i] > 0 else 0
        out = [c[i] + w[i] * r for i in range(3)]
        out[ax] += sg * (crown * b ** 0.6 + lump * _wave(p, q) * min(1.0, b * 4))
        seen[key] = len(g["v"])
        g["v"].append(tuple(T(*out)))
        return seen[key]
    for ax in range(3):
        a, b = [i for i in range(3) if i != ax]
        for sg, w in ((-1, lo[ax]), (1, hi[ax])):
            A, B = ts[a], ts[b]
            ids = []
            for y in B:
                row = []
                for x in A:
                    p = [0, 0, 0]
                    p[ax], p[a], p[b] = w, x, y
                    row.append(point(p, ax, sg))
                ids.append(row)
            for j in range(len(B) - 1):
                for i in range(len(A) - 1):
                    f = (ids[j][i], ids[j][i + 1], ids[j + 1][i + 1], ids[j + 1][i])
                    if len(set(f)) < 4:
                        continue
                    g["f"].append(f)
                    g["uv"] += [(A[i + s] + o[0], B[j + t] + o[1]) for s, t in ((0, 0), (1, 0), (1, 1), (0, 1))]
                    g["c"].append(var)
            name = "uvz"[ax] + ("1" if sg > 0 else "0")
            if name in welt:
                k = r * 0.29                              # бөөрөнхий ирмэгийн орой дээр
                ca, cb = max(r, 0.012), max(r, 0.012)
                loop = []
                for sx, sy, t0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
                    cx = (hi[a] if sx > 0 else lo[a]) - sx * (k + ca)
                    cy = (hi[b] if sy > 0 else lo[b]) - sy * (k + cb)
                    loop += [(cx + ca * math.cos((t0 + h / 5) * math.pi / 2), cy + cb * math.sin((t0 + h / 5) * math.pi / 2)) for h in range(6)]
                pts = []
                for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]):
                    m = max(1, round(math.hypot(x1 - x0, y1 - y0) / 0.04))
                    for h in range(m):
                        p = [0, 0, 0]
                        p[ax], p[a], p[b] = w - sg * k, x0 + (x1 - x0) * h / m, y0 + (y1 - y0) * h / m
                        pts.append(tuple(T(*p)))
                cord(material, pts, 0.0035)
