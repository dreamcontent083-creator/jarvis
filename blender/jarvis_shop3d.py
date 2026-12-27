"""JARVIS: дэлгүүр, салон, спагийн 3D тавилга (Blender дотор, jarvis_interior3d.py дуудна).

Нэр, хэмжээ нь jarvis_shop.EQUIP-тэй ижил тул AutoCAD зураг, рендер нэг загвартай. use(ns) нь үндсэн скриптийн
зурах функцүүдийг (box, path, turned, sheet, led...) авна. T(u, v, z): u ханын дагуу, v ханаас өрөө рүү, z дээш, метрээр.
"""
import itertools
import math
import random

import jarvis_shopsign3d as SIGN                            # гэрэлт самбар
import jarvis_garment as W                                  # физикээр унжуулсан бодит хувцас

G = {}
DRESS = itertools.cycle(tuple(enumerate((0, 1, 2, 4, 1, 3))))                # зэрэгцээ манекенууд өөр өөр хувцастай
rnd = random.Random(11)
CLOTH = ("E9E2D6", "CDBBA0", "A98F72", "6E5A48", "2B2A2C", "F4F1EB", "8D8A86", "C9B6A8", "4C5148", "B79C86")
BOTTLES = ("F1E9E2", "E3C9BE", "2A2828", "C9A27A", "D9D2CB", "B7776B", "EFE6D2", "8E9A86")
KEYS = {"lightbox", "rail", "litshelf", "petshelf", "podium", "mannequin", "freerail", "shoptable", "gondola", "glasscase", "testbar", "aquarium", "cages", "fitting", "fitting_a", "deskback",
        "cashdesk", "recdesk", "till", "waitsofa", "pouf", "station", "salonchair", "washunit", "climazone", "nail", "pedi", "massbed", "facialbed", "spacab", "spasink", "lockers",
        "showercab", "saunabench", "saunaheater", "jacuzzi", "lounger", "towelrack", "groomtub", "groomtable", "petdryer", "labsink", "steril", "laundry"}


def use(ns):
    G.update(ns)
    W.use(ns)
    SIGN.use(ns)


# ---------------------------------------------------------------- бараа
def _loop(material, T, rows, n=26, fold=0.0, k=9, w=1.2):
    """Хэвтээ зууван хэрчмүүдээр бүрсэн бие: rows = [(z, u төв, v төв, ru, rv)], fold: даавууны атираа."""
    f0 = rnd.uniform(0, 6.28)

    def at(a, b):
        t = b * (len(rows) - 1)
        i = min(int(t), len(rows) - 2)
        q = t - i
        z, cu, cv, ru, rv = (x + (y - x) * q for x, y in zip(rows[i], rows[i + 1]))
        an = 2 * math.pi * a
        s = 1 + fold * b * math.sin(k * an + f0)
        return T(cu + ru * s * math.cos(an), cv + rv * s * math.sin(an), z)
    G["sheet"](material, at, n, (len(rows) - 1) * 4, w, abs(rows[0][0] - rows[-1][0]))


def garment(T, u, v, z, long, color, wide=0.4):
    """Өлгүүр дээрх хувцас: мөрнөөс доош зөөлөн өргөссөн, нимгэн; дэгээтэй өлгүүр."""
    kind = rnd.choice(("fabric", "fabric", "linen", "velvet")) if long < 1.1 else rnd.choice(("fabric", "linen"))
    m, h, t = kind + ":" + color, wide / 2, rnd.uniform(0.016, 0.026)
    rows = [(z - 0.075, u, v, t * 0.4, 0.05), (z - 0.1, u, v, t * 0.8, h * 0.62), (z - 0.145, u, v, t, h), (z - 0.3, u, v, t * 1.25, h * 0.93),
            (z - long * 0.6, u, v, t * 1.2, h * 0.88), (z - long, u, v, t * 1.35, h * (1.08 if long > 0.9 else 0.95))]
    _loop(m, T, rows, 30, 0.14, 11, 0.9)
    if long < 1.0:                                        # ханцуй
        for s in (-1, 1):
            a = v + s * (h - 0.012)
            _loop(m, T, [(z - 0.13, u, a, t * 0.8, 0.03), (z - 0.3, u, a + s * 0.03, t, 0.045), (z - long * 0.92, u, a + s * 0.035, t * 0.9, 0.036)], 16, 0.05, 5, 0.3)
    G["path"]("steel", [(u, v, z + 0.012), (u, v, z - 0.05), (u, v - h * 0.7, z - 0.105)], 0.0024, T)
    G["path"]("steel", [(u, v, z - 0.05), (u, v + h * 0.7, z - 0.105)], 0.0024, T)


def hang(T, a, b, v, z, long, tones=None, room=0.5):
    """a..b хооронд өлгөсөн хувцаснууд: ижил өнгийн хэдэн ширхэгээр. room: гүний дагуух чөлөөт зай."""
    if W.hang(T, a, b, v, z, long, room=room):
        return
    tones, u = tones or CLOTH, a
    while u < b:
        c, n, ln = rnd.choice(tones), rnd.randint(2, 4), long * rnd.uniform(0.9, 1.04)
        for _ in range(n):
            if u >= b:
                break
            garment(T, u, v, z, ln, c)
            u += rnd.uniform(0.05, 0.075)
        u += 0.03


def fold(T, u, v, z, n=4, w=0.3, d=0.26):
    """Эвхсэн хувцасны овоо: футболк, цамц, сүлжмэл эсвэл жинсэн өмд. Урд тал нь +v."""
    if W.stack(T, u, v, z, n, w, d):
        return
    c = rnd.choice(CLOTH)
    for i in range(n):
        q = rnd.uniform(-0.006, 0.006)
        G["F"].pad("fabric:" + (c if rnd.random() < 0.7 else rnd.choice(CLOTH)), u - w / 2 + q, v - d / 2, z + 0.032 * i, u + w / 2 + q, v + d / 2, z + 0.032 * (i + 1) + 0.004, T, 0.013, 0.004)


def shoes(T, u, v, z):
    """Хос гутал: лоферь, пүүз эсвэл богино түрийтэй. Хоншоор нь +v."""
    kind, c = rnd.randrange(3), rnd.choice(("2A2624", "6B4A35", "B99B77", "F0EDE8", "3A3F48"))
    sole = "plastic:" + ("F4F1EA" if kind == 1 else "2A2320")
    upper = ("suede:" if kind == 2 else "leather:") + c if kind != 1 else "leather:" + ("F0EDE8" if c == "2A2624" else c)
    upper = upper.replace("suede:", "velvet:")
    top = ((0.060, 0.056, 0.052, 0.05), (0.082, 0.077, 0.066, 0.058), (0.165, 0.165, 0.162, 0.072))[kind]     # өсгийгөөс уяа хүртэл
    heel = 0.022 if kind != 1 else 0.028
    for s in (-0.054, 0.054):
        # уртын дагуух хэрчим: (v, хагас өргөн, дээд өндөр)
        prof = [(-0.133, 0.012, top[0] * 0.7), (-0.125, 0.027, top[0]), (-0.095, 0.034, top[1]), (-0.045, 0.034, top[2]), (-0.005, 0.036, top[3]), (0.035, 0.042, 0.052), (0.08, 0.045, 0.04), (0.115, 0.038, 0.031), (0.135, 0.022, 0.023), (0.142, 0.006, 0.012)]
        r = W.smooth([(q[0], q[1], q[2], 0, 0) for q in prof], 4)
        n = len(r) - 1

        def at(a, b, s=s):
            y, w, h, *_ = r[min(n, int(round(b * n)))]
            an = math.pi * (1 - a)
            p = 0.72 if y < 0 else 0.85                    # хажуу нь босоо, дээд тал нь бөөрөнхий
            c0, s0 = math.cos(an), math.sin(an)
            bend = 0.006 * math.sin(math.pi * (y + 0.13) / 0.27) * (-1 if s > 0 else 1)
            return T(u + s + bend + max(0.004, w) * math.copysign(abs(c0) ** p, c0), v + y, z + heel + max(0.004, h) * abs(s0) ** p)
        G["sheet"](upper, at, 24, n, 0.14, 0.3)
        ring = [(u + s + 0.006 * math.sin(math.pi * (y + 0.13) / 0.27) * (-1 if s > 0 else 1) + sg * (max(0.005, w) + 0.0035), v + y) for sg, rr in ((1, r), (-1, r[::-1])) for y, w, *_ in rr]
        low = 0.0 if kind == 1 else 0.012
        G["prism"](sole, ring, z + low, z + heel + 0.004, T)
        if low:                                           # өсгий
            G["prism"](sole, [q for q in ring if q[1] < v - 0.045], z, z + low + 0.001, T)
        o = 0.024
        G["prism"]("fabric:1B1918" if c < "6" else "fabric:5A4636", [(u + s + o * 0.92 * math.cos(6.2832 * i / 24), v - 0.082 + 0.043 * math.sin(6.2832 * i / 24)) for i in range(24)], z + heel + top[1] * 0.6, z + heel + top[1] + 0.0015, T)
        if kind == 1:                                     # үдээс
            for k in range(4):
                y, h = -0.022 + 0.017 * k, 0.0
                G["path"]("fabric:F6F4EF", [(u + s + a * 0.02, v + y, z + heel + 0.062 - 0.0036 * k - abs(a) * 0.006) for a in (-1, -0.5, 0, 0.5, 1)], 0.0022, T)
        elif kind == 0:                                   # лоферийн хөндлөн сур
            G["path"](upper, [(u + s + 0.041 * math.cos(math.pi * i / 10), v + 0.012, z + heel + 0.049 * abs(math.sin(math.pi * i / 10)) ** 0.85) for i in range(11)], 0.0035, T)


def bag(T, u, v, z, w=0.27, h=0.2, room=0.3):
    """Гар цүнх: тагтай ажлын, зөөлөн том, мөрний богино, гинжтэй."""
    if W.handbag(T, u, v, z, room):
        return
    c = "leather:" + rnd.choice(("7A5238", "2B2624", "C7AF90", "9A8B78"))
    G["F"].pad(c, u - w / 2, v - 0.055, z, u + w / 2, v + 0.055, z + h, T, 0.02, 0.006)
    G["path"](c, [(u - w * 0.28, v, z + h - 0.01), (u - w * 0.2, v, z + h + 0.09), (u + w * 0.2, v, z + h + 0.09), (u + w * 0.28, v, z + h - 0.01)], 0.006, T)


def bottle(T, u, v, z, s, c, k):
    """Гоо сайхны бүтээгдэхүүн: k = 0 шил, 1 тостой сав, 2 хайрцаг, 3 тунгалаг дусаагуур."""
    if k == 0:
        G["turned"]("satin:" + c, [(0.024 * s, z), (0.025 * s, z + 0.1 * s), (0.012 * s, z + 0.112 * s), (0.012 * s, z + 0.12 * s)], (u, v), T, 20)
        G["cyl"](G["metal"](), (u, v), 0.0135 * s, z + 0.118 * s, z + 0.15 * s, T, 18)
    elif k == 1:
        G["turned"]("gloss:" + c, [(0.034 * s, z), (0.035 * s, z + 0.04 * s)], (u, v), T, 24)
        G["cyl"](G["metal"](), (u, v), 0.036 * s, z + 0.04 * s, z + 0.062 * s, T, 24)
    elif k == 2:
        G["box"]("matt:" + c, u - 0.025 * s, v - 0.018 * s, z, u + 0.025 * s, v + 0.018 * s, z + 0.13 * s, T, 0.0015)
    else:
        G["cyl"]("glass", (u, v), 0.022 * s, z, z + 0.095 * s, T, 20)
        G["cyl"]("gloss:" + c, (u, v), 0.019 * s, z + 0.003, z + 0.07 * s, T, 20)
        G["cyl"]("plastic:1B1B1C", (u, v), 0.012 * s, z + 0.095 * s, z + 0.13 * s, T, 16)


def bottles(T, a, b, v, z, s=1.0):
    """Нэг тавиур: ижил бүтээгдэхүүнийг хэд хэдээр нь эгнүүлж тавина."""
    u = a + 0.05
    while u < b - 0.03:
        c, k = rnd.choice(BOTTLES), rnd.randrange(4)
        for _ in range(rnd.randint(3, 5)):
            if u > b - 0.04:
                break
            for q in (0.0, -0.075) if s > 0.95 else (0.0,):
                bottle(T, u, v + q, z, s, c, k)
            u += 0.072 * s
        u += 0.04


def petgoods(T, a, b, v, z, h):
    """Тэжээлийн уут, лааз, аяга, тоглоом."""
    u, k = a + 0.03, rnd.randrange(3)
    tones = ("C8553D", "3E6B7A", "D9A441", "5E7A57", "E6E0D4", "7A4F6B")
    while u < b - 0.08:
        c = rnd.choice(tones)
        if k == 0 and h > 0.3:
            w = 0.24 if h > 0.38 else 0.18
            if u + w > b:
                break
            G["F"].pad("satin:" + c, u, v - 0.06, z, u + w - 0.02, v + 0.06, z + min(h - 0.06, w * 1.45), T, 0.03, 0.01)
            G["box"]("matt:F3EEE4", u + 0.03, v + 0.066, z + 0.07, u + w - 0.05, v + 0.069, z + w * 0.75, T, 0.001)
            u += w
        elif k == 1:
            for i in range(2):
                G["cyl"]("satin:" + c, (u + 0.04, v), 0.037, z + 0.085 * i, z + 0.083 + 0.085 * i, T, 24)
                G["cyl"]("steel", (u + 0.04, v), 0.0375, z + 0.078 + 0.085 * i, z + 0.084 + 0.085 * i, T, 24)
            u += 0.085
        else:
            G["bowl"](T, u + 0.09, v, z, 0.08, 0.06, "satin:" + c)
            u += 0.2
        if rnd.random() < 0.2:
            k = rnd.randrange(3)


def towels(T, u, v, z, n=4, w=0.34, d=0.24, c=None):
    for i in range(n):
        G["F"].pad("boucle:" + (c or G["P"].get("linen", "EFE8DB")), u - w / 2, v - d / 2, z + 0.055 * i, u + w / 2, v + d / 2, z + 0.055 * (i + 1) + 0.003, T, 0.024, 0.008)


def roll(T, u, v, z, w=0.36, r=0.055, c="EFE8DB"):
    G["tube"]("boucle:" + c, T(u - w / 2, v, z + r), T(u + w / 2, v, z + r), r, 24)
    for e in (-w / 2, w / 2):
        G["tube"]("boucle:" + G["tone_of"](c, 0.82), T(u + e * 0.99, v, z + r), T(u + e * 1.003, v, z + r), r * 0.55, 20)


# ---------------------------------------------------------------- тавиур, өлгүүр
def case(T, L, D, H, zs, back, fill, low=0.0, k=3000, watt=4.5):
    """Гэрэлтэй ханын тавиур: ар хавтан, хажуу, дээд хөндлөвч, тавиур бүрийн доор LED. fill(a, b, z, зай) бараа тавина."""
    box, t = G["box"], 0.02
    box(back, 0, 0, 0, L, 0.018, H, T, 0, 0.95, "z")
    for u in (0, L - t):
        box(back, u, 0.018, 0, u + t, D, H, T, 0.001, along="z")
    box(back, t, 0.018, H - 0.18, L - t, D, H, T, 0.001, along="u")
    if low:
        G["cabinet"](T, t, L - t, 0.018, D, 0.08, low, max(1, round(L / 0.5)), back, False)
        box("plastic:2A2A2A", t, 0.02, 0, L - t, D - 0.05, 0.08, T)
    edge = [z for z in zs if z > low + 0.01]
    for z in edge:
        box(back, t, 0.018, z - 0.022, L - t, D - 0.03, z, T, 0.001, along="u")
        G["led"](T, t + 0.01, L - t - 0.01, D - 0.045, z - 0.023, watt * 0.6, k)
    G["led"](T, t + 0.01, L - t - 0.01, D - 0.05, H - 0.181, watt, k)
    all_z = ([low] if low else []) + edge
    for i, z in enumerate(all_z):
        nxt = all_z[i + 1] - 0.03 if i + 1 < len(all_z) else H - 0.2
        fill(t + 0.03, L - t - 0.03, z, nxt - z)


def rail(T, L, D, H):
    box, w, m = G["box"], G["wood"](), G["metal"]()
    box(w, 0, 0, 0, L, 0.018, H, T, 0, 0.95, "z")
    for u in (0, L - 0.018):
        box(w, u, 0.018, 0, u + 0.018, D, H, T, 0.001, along="z")
    box(w, 0.018, 0.018, H - 0.2, L - 0.018, D, H, T, 0.001, along="u")
    box(w, 0.018, 0.018, 0.0, L - 0.018, D, 0.09, T, 0.001, along="u")
    G["led"](T, 0.03, L - 0.03, 0.04, H - 0.201, 7.0, 3000, 14)
    G["led"](T, 0.03, L - 0.03, D - 0.05, H - 0.201, 5.0, 3000)
    half, v = L / 2, 0.255
    box(w, half - 0.009, 0.018, 0.09, half + 0.009, D - 0.02, H - 0.2, T, 0.001, along="z")
    tones = rnd.sample(CLOTH, 5)
    for a, b, z, long in ((0.018, half, 1.95, 0.78), (0.018, half, 1.0, 0.72), (half, L - 0.018, 1.95, 1.25)):
        G["path"](m, [(a, v, z), (b, v, z)], 0.0125, T)
        if long < 0.75:
            G["led"](T, a + 0.02, b - 0.02, 0.03, 1.09, 3.0, 3000)
            box(w, a, 0.018, 1.09, b, 0.2, 1.108, T, 0.001, along="u")
        hang(T, a + 0.05, b - 0.05, v, z, long, tones, 0.47)
    if D > 0.4:
        for u in (half + 0.16, half + 0.4):
            shoes(T, u, D - 0.17, 0.09)


def freerail(T, L, D, H):
    m, box = G["metal"](), G["box"]
    c = D / 2
    for u in (0.03, L - 0.03):
        G["path"](m, [(u, 0.04, 0.012), (u, D - 0.04, 0.012)], 0.012, T)
        G["path"](m, [(u, c, 0.012), (u, c, H)], 0.012, T)
    G["path"](m, [(0.03, c, H), (L - 0.03, c, H)], 0.012, T)
    box(G["wood"](), 0.05, c - 0.16, 0.2, L - 0.05, c + 0.16, 0.222, T, 0.002, along="u")
    hang(T, 0.12, L - 0.14, c, H, 0.95, rnd.sample(CLOTH, 4), 0.56)
    for k in range(3):
        shoes(T, L * (0.22 + 0.28 * k), c, 0.222)


def table(T, L, D, H, kind):
    box, m = G["box"], G["metal"]()
    box(G["top"](), 0, 0, H - 0.035, L, D, H, T, 0.004)
    box(G["wood"](), 0.06, 0.06, 0.24, L - 0.06, D - 0.06, 0.262, T, 0.002, along="u")
    for u in (0.03, L - 0.03):
        for v in (0.03, D - 0.03):
            box(m, u - 0.014, v - 0.014, 0, u + 0.014, v + 0.014, H - 0.035, T, 0.002)
    if kind == "boutique":
        for i, u in enumerate((0.2, 0.55, 0.9)):
            if u < L - 0.15:
                fold(T, u, D * 0.3, H, 3 + i % 2)
                fold(T, u, D * 0.72, H, 2 + (i + 1) % 3)
        bag(T, L - 0.2, D * 0.5, H, room=0.6)
        for k in range(3):
            fold(T, 0.28 + 0.37 * k, D / 2, 0.262, 5)
    elif kind == "petshop":
        petgoods(T, 0.05, L - 0.05, D * 0.3, H, 0.45)
        petgoods(T, 0.05, L - 0.05, D * 0.72, H, 0.3)
        petgoods(T, 0.1, L - 0.1, D * 0.5, 0.262, 0.4)
    else:
        for i in range(3):
            box(G["top"](), L * (0.12 + 0.28 * i), D * 0.25, H, L * (0.32 + 0.28 * i), D * 0.75, H + 0.05 + 0.05 * i, T, 0.003)
            bottles(T, L * (0.12 + 0.28 * i), L * (0.32 + 0.28 * i), D * 0.5, H + 0.05 + 0.05 * i)


def gondola(T, L, D, H):
    box, w, c = G["box"], G["wood"](), D / 2
    box(w, 0, c - 0.012, 0, L, c + 0.012, H, T, 0.001, along="z")
    for u in (0, L - 0.02):
        box(w, u, 0.0, 0, u + 0.02, D, H * 0.25, T, 0.001, along="u")
        box(w, u, 0.1, H * 0.25, u + 0.02, D - 0.1, H, T, 0.001, along="z")
    for z, q in ((0.12, 0.0), (0.52, 0.04), (0.9, 0.08)):
        box(w, 0.02, q, z - 0.022, L - 0.02, D - q, z, T, 0.001, along="u")
        for v in (c - (c - q) * 0.52, c + (c - q) * 0.52):
            petgoods(T, 0.04, L - 0.04, v, z, 0.36)
    box(w, 0, 0.09, H - 0.02, L, D - 0.09, H, T, 0.002, along="u")


def glasscase(T, L, D, H):
    box = G["box"]
    box(G["wood"](), 0, 0, 0, L, D, 0.5, T, 0.003, along="u")
    for a, b in (((0, 0, 0.5), (L, 0.008, H)), ((0, D - 0.008, 0.5), (L, D, H)), ((0, 0, 0.5), (0.008, D, H)), ((L - 0.008, 0, 0.5), (L, D, H)), ((0, 0, H - 0.01), (L, D, H))):
        box("glass", *a, *b, T)
    box("glass", 0.01, 0.02, 0.74, L - 0.01, D - 0.04, 0.748, T)
    G["led"](T, 0.02, L - 0.02, D - 0.02, H - 0.012, 4.0, 3500)
    for z in (0.5, 0.748):
        bottles(T, 0.04, L - 0.04, D * 0.62, z, 1.0)


def testbar(T, L, D, H):
    """Туршилтын лангуу: хоёр талтай, голдоо гэрэлтэй дугуй толинууд."""
    box, c = G["box"], D / 2
    box(G["wood"](), 0.05, 0.05, 0, L - 0.05, D - 0.05, 0.84, T, 0.004, along="z")
    box(G["top"](), 0, 0, 0.84, L, D, 0.88, T, 0.004)
    box(G["top"](), 0.02, c - 0.09, 0.88, L - 0.02, c + 0.09, 1.0, T, 0.004)
    for f in (0.27, 0.73):
        u = L * f
        ring(T, u, c, 1.27, 0.17)
        G["path"](G["metal"](), [(u, c, 1.0), (u, c, 1.1)], 0.01, T)
    bottles(T, 0.05, L - 0.05, c, 1.0, 0.8)
    for v in (0.17, D - 0.17):
        bottles(T, 0.08, L - 0.08, v, 0.88, 0.85)


def ring(T, u, v, z, r, k=3500, face=0):
    """Гэрэлт хүрээтэй дугуй толь. face: 0 = хоёр тал, 1 = зөвхөн өрөө рүү."""
    q = lambda x, y, h: T(u + x, v + h, z + y)
    G["cyl"]("mirror", (0, 0), r * 0.93, 0.004 if face else -0.006, 0.008, q, 56)
    G["turned"](G["metal"](), [(r * 0.93, -0.012), (r, -0.012), (r, 0.012), (r * 0.93, 0.012), (r * 0.93, -0.012)], (0, 0), q, 56, cap=False)
    for h in ((0.0125,) if face else (0.0125, -0.0125)):
        G["turned"](f"glow:{k}-7", [(r * 0.94, h), (r * 0.99, h)], (0, 0), q, 56, cap=False)
    G["lamp"]("POINT", T(u, v + 0.1, z), 2.2, k, shadow_soft_size=r)


def aquarium(T, L, D, H):
    box, w = G["box"], G["wood"]()
    box(w, 0, 0, 0, L, D, 0.62, T, 0.002, along="u")
    n = max(1, round(L / 0.6))
    for z in (0.65, 1.25):
        for k in range(n):
            a, b = L * k / n + 0.02, L * (k + 1) / n - 0.02
            box("matt:16323B", a, 0.03, z, b, 0.04, z + 0.46, T)
            box("glass", a, D - 0.03, z, b, D - 0.022, z + 0.46, T)
            box("stone:C9B48F", a, 0.04, z, b, D - 0.03, z + 0.05, T)
            for _ in range(3):
                G["herb"](T, rnd.uniform(a + 0.08, b - 0.08), rnd.uniform(0.12, D - 0.14), z + 0.0, rnd.uniform(0.8, 1.2), "stone:8A7A60")
            for _ in range(7):                            # загас
                u, v, h = rnd.uniform(a + 0.06, b - 0.06), rnd.uniform(0.15, D - 0.08), rnd.uniform(z + 0.15, z + 0.4)
                _loop("gloss:" + rnd.choice(("E0702A", "F0C33C", "D8D8D8", "3B7FC4")), lambda x, y, g, u=u, v=v, h=h: T(u + g, v + y, h + x), [(-0.028, 0, 0, 0.002, 0.002), (-0.01, 0, 0, 0.014, 0.006), (0.014, 0, 0, 0.011, 0.005), (0.022, 0, 0, 0.003, 0.002), (0.034, 0, 0, 0.012, 0.001)], 12)
            G["led"](T, a, b, D * 0.5, z + 0.47, 9.0, 4000, 12)
        box("powder:1E1F21", 0, 0, z + 0.48, L, D, z + 0.56, T, 0.002)
    for u in (0, L - 0.02):
        box("powder:1E1F21", u, 0, 0.62, u + 0.02, D, H, T, 0.001)


def cages(T, L, D, H):
    box, w = G["box"], G["wood"]()
    n = max(1, round(L / 0.6))
    for z, h in ((0.15, 0.75), (1.0, 0.72)):
        for k in range(n):
            a, b = L * k / n, L * (k + 1) / n
            for q in ((a, 0, z, a + 0.018, D, z + h), (b - 0.018, 0, z, b, D, z + h), (a, 0, z, b, 0.018, z + h), (a, 0, z, b, D, z + 0.018), (a, 0, z + h, b, D, z + h + 0.018)):
                box(w, *q, T, 0.001)
            box("glass", a + 0.03, D - 0.012, z + 0.03, b - 0.03, D - 0.004, z + h - 0.02, T)
            for u in (a + 0.024, b - 0.03):
                box(G["metal"](), u, D - 0.014, z + 0.02, u + 0.008, D, z + h - 0.01, T)
            G["soft"]("boucle:" + rnd.choice(("D9CDB9", "A9A093", "C7B299")), T, ((a + b) / 2, D * 0.45, z + 0.07), (0.42, 0.4, 0.13), sq=0.8)
            G["bowl"](T, b - 0.13, D - 0.13, z + 0.02, 0.06, 0.045, "steel")
            G["led"](T, a + 0.03, b - 0.03, 0.05, z + h - 0.004, 2.5, 3500)
            if rnd.random() < 0.75:
                puppy(T, (a + b) / 2, D * 0.45, z + 0.1)


def puppy(T, u, v, z):
    """Хэвтэж буй бяцхан амьтан (ерөнхий хэлбэр)."""
    c = "boucle:" + rnd.choice(("E8DDCB", "B98A5C", "5A4A40", "F2EEE6"))
    s = rnd.choice((-1, 1))
    G["soft"](c, T, (u, v, z + 0.055), (0.24, 0.16, 0.12), sq=0.95)
    G["soft"](c, T, (u + 0.12 * s, v + 0.03, z + 0.09), (0.11, 0.11, 0.1), sq=1.0)
    for e in (-0.035, 0.035):
        G["soft"](c, T, (u + 0.12 * s + e, v + 0.02, z + 0.145), (0.03, 0.02, 0.045), sq=1.0)
    G["soft"]("plastic:1A1716", T, (u + 0.12 * s, v + 0.09, z + 0.09), (0.018, 0.014, 0.014), sq=1.0)


def mannequin(T, L, D, H):
    """Хар манекен, цув эсвэл даашинзтай. Нүүр нь өрөө, цонх руу (v+)."""
    m, c, d = "plastic:1C1C1D" if G["P"]["metal"] < "80" else "satin:EDE6DC", L / 2, D / 2
    k = rnd.uniform(-0.06, 0.06)
    G["cyl"]("steel", (c, d), 0.19, 0, 0.012, T, 64)
    if W.ready():                                         # бие дээр нь физикээр унжуулсан хувцас
        n = next(DRESS)
        a = math.pi + (0.35, -0.3, 0.12, math.pi + 0.35, -0.38, 0.25)[n[0]]      # витринд гудамж руу харна, зарим нь заал руу
        ca, sa = math.cos(a), math.sin(a)
        W.dressed(lambda u, v, z: T(c + u * ca - v * sa, d + u * sa + v * ca, z + 0.012), 0.0, -0.09, m, n[1])
        return
    body = [(1.52, c, d, 0.05, 0.052), (1.47, c, d, 0.055, 0.056), (1.435, c, d, 0.15, 0.07), (1.39, c, d, 0.195, 0.085), (1.27, c, d + 0.012, 0.16, 0.112), (1.17, c, d + 0.005, 0.135, 0.095), (1.07, c, d, 0.118, 0.085),
            (0.96, c, d, 0.155, 0.1), (0.86, c, d - 0.01, 0.168, 0.112), (0.78, c, d, 0.15, 0.1)]
    _loop(m, T, body, 36)
    _loop(m, T, [(1.785, c + k * 0.2, d, 0.012, 0.012), (1.77, c + k * 0.2, d, 0.05, 0.06), (1.7, c + k * 0.2, d + 0.005, 0.072, 0.092), (1.63, c + k * 0.2, d + 0.01, 0.062, 0.08), (1.57, c, d + 0.012, 0.045, 0.055), (1.5, c, d, 0.05, 0.05)], 28)
    for s in (-1, 1):
        x = c + s * 0.08
        _loop(m, T, [(0.84, x, d, 0.08, 0.095), (0.6, x + s * 0.005, d + 0.01, 0.06, 0.068), (0.47, x + s * 0.01, d + 0.012, 0.045, 0.05), (0.36, x + s * 0.012, d - 0.005, 0.047, 0.055), (0.12, x + s * 0.015, d, 0.027, 0.032), (0.05, x + s * 0.015, d + 0.03, 0.032, 0.07), (0.012, x + s * 0.015, d + 0.045, 0.036, 0.1)], 22)
        a = c + s * 0.2
        _loop(m, T, [(1.42, a - s * 0.02, d, 0.04, 0.045), (1.3, a + s * 0.015, d, 0.04, 0.042), (1.12, a + s * 0.04, d + 0.01, 0.031, 0.034), (0.92, a + s * 0.05, d + 0.05, 0.022, 0.025), (0.8, a + s * 0.045, d + 0.075, 0.018, 0.035), (0.74, a + s * 0.045, d + 0.08, 0.008, 0.012)], 18)
    tone, kind = rnd.choice(("D9CCB8", "BFA588", "EFE9DF", "3A3734", "8C7A66", G["P"]["fabric"])), rnd.randrange(3)
    f = ("fabric:", "linen:", "fabric:")[kind] + tone
    if kind == 0:                                         # цув
        _loop(f, T, [(1.47, c, d, 0.075, 0.075), (1.445, c, d, 0.17, 0.09), (1.39, c, d, 0.222, 0.105), (1.25, c, d + 0.01, 0.195, 0.135), (1.07, c, d, 0.16, 0.115), (0.86, c, d, 0.2, 0.15), (0.5, c, d, 0.25, 0.2)], 60, 0.07, 9, 1.3)
        G["path"]("leather:2A2320", [(c + 0.166 * math.cos(6.2832 * i / 32), d + 0.122 * math.sin(6.2832 * i / 32), 1.07) for i in range(33)], 0.012, T)
    elif kind == 1:                                       # даашинз
        _loop(f, T, [(1.42, c, d, 0.13, 0.085), (1.38, c, d, 0.198, 0.093), (1.27, c, d + 0.012, 0.168, 0.12), (1.07, c, d, 0.126, 0.093), (0.86, c, d, 0.19, 0.14), (0.4, c, d, 0.29, 0.24)], 72, 0.12, 12, 1.4)
    else:                                                 # цамц, өмд
        _loop(f, T, [(1.46, c, d, 0.07, 0.07), (1.44, c, d, 0.165, 0.085), (1.385, c, d, 0.212, 0.1), (1.25, c, d + 0.01, 0.18, 0.128), (1.05, c, d, 0.158, 0.115), (0.86, c, d, 0.182, 0.13)], 56, 0.05, 9, 1.2)
        for s in (-1, 1):
            x = c + s * 0.088
            _loop("fabric:2E2D2F" if tone > "60" else "fabric:CFC3B2", T, [(0.95, x - s * 0.01, d, 0.092, 0.118), (0.6, x, d + 0.008, 0.08, 0.09), (0.1, x + s * 0.012, d, 0.07, 0.075)], 36, 0.05, 6, 0.5)
    if kind != 1:
        for s in (-1, 1):
            a = c + s * 0.2
            _loop(f, T, [(1.425, a - s * 0.03, d, 0.05, 0.062), (1.3, a + s * 0.018, d, 0.056, 0.06), (1.12, a + s * 0.043, d + 0.01, 0.05, 0.052), (0.93, a + s * 0.052, d + 0.047, 0.044, 0.046)], 28, 0.08, 5, 0.4)


def podium(T, L, D, H):
    G["box"](G["top"](), 0, 0, 0.02, L, D, H, T, 0.004)
    G["box"]("glow:3000-5", 0.03, D - 0.016, 0.005, L - 0.03, D - 0.01, 0.018, T)


def fitting(T, L, D, H, wide):
    """Хувцас өмсөж үзэх өрөө: гурван хана, толь, суудал, хөшиг, дотроо гэрэлтэй."""
    box, w = G["box"], G["wood"]()
    for u in (0, L - 0.04):
        box(w, u, 0, 0, u + 0.04, D, H, T, 0.002, along="z")
    box(w, 0.04, 0, 0, L - 0.04, 0.03, H, T, 0, along="z")
    box(w, 0.04, D - 0.09, H - 0.12, L - 0.04, D, H, T, 0.002, along="u")
    box("mirror", L * 0.28, 0.03, 0.25, L * 0.72, 0.036, 2.05, T)
    G["led"](T, 0.05, L - 0.05, 0.06, H - 0.02, 6.0, 3000)
    box(w, L - 0.5 if wide else L - 0.44, 0.04, 0.42, L - 0.04, min(D - 0.3, 1.1) if wide else 0.4, 0.46, T, 0.003, along="v")
    G["path"](G["metal"](), [(0.04, D - 0.05, H - 0.16), (L - 0.04, D - 0.05, H - 0.16)], 0.01, T)
    a, b = 0.045, L * (0.42 if wide else 0.5)                                     # хөшиг тал нээлттэй
    n = max(24, int((b - a) / 0.007))
    pts = [(a + (b - a) * i / n, D - 0.05 + 0.032 * math.sin((b - a) * i / n * 2 * math.pi / 0.095) * (0.85 + 0.15 * math.sin(i * 0.31))) for i in range(n + 1)]
    for p, q in zip(pts, pts[1:]):
        G["poly"]("velvet:" + G["P"]["fabric"], [T(*p, 0.03), T(*q, 0.03), T(*q, H - 0.17), T(*p, H - 0.17)], [(p[0], 0), (q[0], 0), (q[0], 2), (p[0], 2)])


# ---------------------------------------------------------------- тавцан, хүлээлэг
def desk(T, L, D, H, flip):
    """Касс, хүлээн авах тавцан: өндөр хэсэг босоо ховилтой, доороо далд гэрэлтэй; тэргэнцэртэй зочны намхан хэсэг (0.92 м)."""
    box, w, low = G["box"], G["wood2"](), 0.92 if L >= 1.6 else 0.0
    f = lambda a, b: (L - b, L - a) if flip else (a, b)
    a, b = f(low, L)
    box("plastic:2A2A2A", 0.05, 0.06, 0, L - 0.05, D - 0.06, 0.1, T)
    G["led"](T, 0.06, L - 0.06, D - 0.05, 0.098, 4.0, 2700)
    n = max(4, round((b - a) / 0.045))
    for i in range(n):                                    # нуман ховил
        u = a + (b - a) * (i + 0.5) / n
        r = (b - a) / n / 2
        G["prism"](w, [(u + r * math.cos(math.pi * k / 8), D - 0.022 + r * math.sin(math.pi * k / 8)) for k in range(9)], 0.1, H - 0.04, T, caps=False)
    box(w, a, D - 0.045, 0.1, b, D - 0.022, H - 0.04, T, 0, along="z")
    box(G["top"](), a - 0.01, D - 0.32, H - 0.04, b + 0.01, D + 0.03, H, T, 0.005)
    box(G["wood"](), a, D - 0.32, 0.75, b, D - 0.3, H - 0.04, T, 0, along="u")
    box(G["wood"](), a, 0, 0.71, b, D - 0.03, 0.75, T, 0.003, along="u")
    for u in (a, b - 0.02):
        box(G["wood"](), u, 0.0, 0.0, u + 0.02, D - 0.03, H - 0.04, T, 0.001, along="z")
    if low:
        p, q = f(0.0, low)
        box(w, p, D - 0.04, 0.1, q, D - 0.02, 0.82, T, 0.002, along="z")
        box(G["top"](), p - 0.01, 0, 0.82, q + 0.01, D + 0.03, 0.86, T, 0.005)
        for u in (p, q - 0.02):
            box(G["wood"](), u, 0.02, 0, u + 0.02, D - 0.03, 0.82, T, 0.001, along="z")
    if G["S"].get("dress"):
        u = b - 0.24 if not flip else a + 0.24
        G["turned"]("satin:" + G["tone_of"](G["P"]["plaster"], 0.9), [(0.035, H), (0.07, H + 0.07), (0.05, H + 0.17), (0.028, H + 0.21), (0.034, H + 0.23)], (u, D - 0.14), T, 36, cap=False)
        for k in range(7):
            an = 0.9 * k
            G["path"]("wood:8A6A48", [(u, D - 0.14, H + 0.2), (u + 0.05 * math.cos(an), D - 0.14 + 0.05 * math.sin(an), H + 0.38), (u + 0.11 * math.cos(an), D - 0.14 + 0.1 * math.sin(an), H + 0.5 + 0.02 * k)], 0.0016, T)


def till(T, L, D, z):
    box = G["box"]
    box("plastic:1B1C1E", 0.06, 0.1, z, L - 0.06, 0.3, z + 0.015, T, 0.004)
    G["path"]("plastic:1B1C1E", [(L / 2, 0.2, z + 0.01), (L / 2, 0.23, z + 0.13)], 0.016, T)
    tilt = lambda u, v, h: T(u, v + 0.35 * (h - z - 0.2), h)
    box("plastic:1B1C1E", 0.05, 0.21, z + 0.09, L - 0.05, 0.235, z + 0.31, tilt, 0.004)
    box("display:AFC4CC", 0.062, 0.2085, z + 0.103, L - 0.062, 0.2098, z + 0.297, tilt)


# ---------------------------------------------------------------- салон
def station(T, L, D, H):
    """Үсчний байр: гэрэлт хүрээтэй босоо толь, тавиур, шургуулга, фен."""
    box, m = G["box"], G["metal"]()
    a, b, z0, r = 0.18, L - 0.18, 0.86, 0.16
    q = lambda u, h, v: T(u, v, h)
    pts, inner = G["outline"](a, z0, b, H, r, 16), G["outline"](a + 0.02, z0 + 0.02, b - 0.02, H - 0.02, r - 0.02, 16)
    G["prism"](m, pts, 0.03, 0.045, q)
    G["prism"]("mirror", inner, 0.045, 0.049, q)
    halo = G["outline"](a - 0.015, z0 - 0.015, b + 0.015, H + 0.015, r, 16)
    for p, e in zip(halo, halo[1:] + halo[:1]):
        G["path"]("glow:3500-6", [(p[0], 0.022, p[1]), (e[0], 0.022, e[1])], 0.006, T)
    for u in (a - 0.03, b + 0.03):                        # нүүрийг хоёр талаас нь жигд гэрэлтүүлнэ
        o = G["lamp"]("AREA", T(u, 0.1, (z0 + H) / 2), 6.0, 3500, shape="RECTANGLE", size=0.04, size_y=H - z0, aim=[x - y for x, y in zip(T(u, 1, 1), T(u, 0, 1))])
        o.visible_glossy = False
    box(G["top"](), 0, 0, 0.75, L, D, 0.785, T, 0.004)
    G["cabinet"](T, 0.1, L - 0.1, 0.01, D - 0.03, 0.5, 0.75, 2, G["wood"](), False)
    G["path"](m, [(0.1, D - 0.03, 0.63), (L - 0.1, D - 0.03, 0.63)], 0.003, T)
    bottles(T, 0.03, 0.3, D * 0.5, 0.785, 0.9)
    G["turned"]("ceramic", [(0.035, 0.785), (0.037, 0.9)], (L - 0.3, D * 0.5), T, 24)
    for k in range(4):
        G["path"]("plastic:2A2624", [(L - 0.3 + 0.01 * k, D * 0.5, 0.8), (L - 0.33 + 0.022 * k, D * 0.5 + 0.01, 0.97)], 0.005, T)
    hair = lambda u, v, z: T(L - 0.12 + u, D * 0.55 + v, z)
    G["tube"]("plastic:1D1D1F", hair(0, -0.08, 0.83), hair(0, 0.1, 0.83), 0.036, 20)
    G["tube"]("plastic:1D1D1F", hair(0, -0.03, 0.83), hair(0.02, -0.05, 0.96), 0.016, 14)


def salonchair(T, L, D, H):
    """Толь руу (v=0 тал) харсан гидравлик сандал."""
    f, m, c, d = "leather:" + G["P"]["seat"], "steel", L / 2, D / 2 + 0.02
    G["turned"](m, [(0.27, 0), (0.27, 0.012), (0.24, 0.024), (0.045, 0.036), (0.04, 0.33)], (c, d), T, 56)
    P = G["F"].pad
    P(f, c - 0.25, d - 0.25, 0.4, c + 0.25, d + 0.22, 0.52, T, 0.045, 0.012, welt=("z1",))
    back = lambda u, v, z: T(u, v + 0.16 * (z - 0.5) + 0.5 * (u - c) ** 2 * -1 + 0.03, z)
    P(f, c - 0.26, d + 0.16, 0.5, c + 0.26, d + 0.25, 0.93, back, 0.045, 0.012, welt=("v0",))
    for s in (-1, 1):
        P(f, c + s * 0.29 - 0.035, d - 0.2, 0.62, c + s * 0.29 + 0.035, d + 0.18, 0.67, T, 0.022, 0.004)
        G["path"](m, [(c + s * 0.27, d + 0.12, 0.42), (c + s * 0.29, d + 0.12, 0.63)], 0.011, T)
        G["path"](m, [(c + s * 0.27, d - 0.14, 0.42), (c + s * 0.29, d - 0.14, 0.63)], 0.011, T)
        G["path"](m, [(c + s * 0.16, d - 0.2, 0.4), (c + s * 0.16, d - 0.42, 0.2)], 0.01, T)
    G["path"](m, [(c - 0.18, d - 0.43, 0.2), (c + 0.18, d - 0.43, 0.2)], 0.013, T)


def washunit(T, L, D, H):
    """Толгой угаах суудал: хар шаазан тосгуур хана талд, хэвтээ суудал."""
    f, c, P = "leather:" + G["P"]["seat"], L / 2, G["F"].pad
    G["box"]("satin:" + G["P"]["top"], 0.1, 0.05, 0, L - 0.1, 0.42, 0.8, T, 0.02)
    G["turned"]("gloss:1B1B1D", [(0.09, 0.8), (0.2, 0.84), (0.255, 0.95), (0.235, 0.95), (0.18, 0.86), (0.03, 0.83)], (c, 0.26), T, 48)
    G["faucet"](T, c, 0.05, 0.86, 0.01)
    P(f, 0.08, 0.6, 0.3, L - 0.08, 1.12, 0.48, T, 0.05, 0.015, welt=("z1",))
    back = lambda u, v, z: T(u, v - 0.42 * (z - 0.45), z)
    P(f, 0.08, 0.56, 0.45, L - 0.08, 0.69, 0.92, back, 0.05, 0.015)
    leg = lambda u, v, z: T(u, v + 0.25 * (0.45 - z), z)
    P(f, 0.1, 1.1, 0.14, L - 0.1, 1.2, 0.45, leg, 0.035, 0.01)
    G["box"]("powder:1E1E20", 0.14, 0.62, 0, L - 0.14, 1.05, 0.3, T, 0.01)
    for u in (0.05, L - 0.05):
        P(f, u - 0.035, 0.62, 0.6, u + 0.035, 1.05, 0.66, T, 0.022, 0.004)
        G["path"]("steel", [(u, 0.7, 0.3), (u, 0.7, 0.62)], 0.012, T)


def climazone(T, L, D, H):
    c, d = L / 2, D * 0.42
    for k in range(5):
        a = 2 * math.pi * k / 5
        G["path"]("steel", [(c, d, 0.1), (c + 0.27 * math.cos(a), d + 0.27 * math.sin(a), 0.06)], 0.014, T)
        G["cyl"]("plastic:1A1A1C", (c + 0.27 * math.cos(a), d + 0.27 * math.sin(a)), 0.025, 0, 0.05, T, 14)
    G["path"]("steel", [(c, d, 0.08), (c, d, 1.45), (c, d + 0.12, 1.5)], 0.017, T)
    q = lambda u, v, z: T(c + u, d + 0.2 + v, z)
    G["turned"]("satin:EDEBE7", [(0.15, 1.26), (0.2, 1.3), (0.215, 1.42), (0.18, 1.55), (0.09, 1.62), (0.005, 1.64)], (0, 0), q, 48, cap=False)


def nail(T, L, D, H):
    """Маникюрийн ширээ: үзүүрээрээ хана руу, хоёр талд сандалтай (сандлыг things зурна)."""
    box = G["box"]
    box(G["top"](), 0, 0, H - 0.03, L, D, H, T, 0.004)
    G["cabinet"](T, 0.03, L - 0.03, 0.02, 0.38, 0.06, H - 0.03, 1, G["wood"](), False)
    for u in (0.04, L - 0.04):
        G["path"](G["metal"](), [(u, D - 0.05, 0), (u, D - 0.05, H - 0.03)], 0.012, T)
    G["F"].pad("leather:" + G["P"]["fabric"], L / 2 - 0.13, D * 0.55, H, L / 2 + 0.13, D * 0.66, H + 0.06, T, 0.028, 0.008)
    G["path"](G["metal"](), [(0.07, 0.1, H), (0.07, 0.1, H + 0.34), (L / 2, 0.42, H + 0.42)], 0.007, T)
    G["tube"]("satin:F2EFEA", T(L / 2, 0.36, H + 0.42), T(L / 2, 0.62, H + 0.4), 0.014, 14)
    G["lamp"]("AREA", T(L / 2, 0.5, H + 0.39), 2.5, 4000, shape="RECTANGLE", size=0.2, size_y=0.03)
    for i in range(6):                                    # лакны шил
        u = 0.1 + 0.05 * i
        c = ("B5313C", "D98A8A", "E9C6BE", "7C2E4A", "F3EDE7", "A5745C")[i]
        G["cyl"]("gloss:" + c, (u, 0.2), 0.013, H, H + 0.035, T, 16)
        G["cyl"]("plastic:1A1A1A", (u, 0.2), 0.008, H + 0.035, H + 0.07, T, 12)


def pedi(T, L, D, H):
    f, P = uphol(), G["F"].pad
    G["box"]("satin:" + G["P"]["top"], 0.06, 0.15, 0, L - 0.06, 0.95, 0.3, T, 0.02)
    P(f, 0.12, 0.25, 0.3, L - 0.12, 0.92, 0.5, T, 0.055, 0.018, welt=("z1",))
    back = lambda u, v, z: T(u, v - 0.22 * (z - 0.5) - 0.35 * (u - L / 2) ** 2 + 0.03, z)
    P(f, 0.11, 0.17, 0.46, L - 0.11, 0.32, H, back, 0.055, 0.018)
    for u in (0.03, L - 0.17):
        P(f, u, 0.2, 0.28, u + 0.14, 0.88, 0.66, T, 0.05, 0.008)
    c = L / 2
    G["turned"](G["metal"]() if G["P"]["metal"] > "80" else "ceramic", [(0.2, 0), (0.25, 0.12), (0.26, 0.24), (0.24, 0.24), (0.2, 0.1), (0.01, 0.08)], (c, D - 0.3), T, 48)
    G["cyl"]("gloss:BFD5D8", (c, D - 0.3), 0.232, 0.17, 0.176, T, 48)
    G["faucet"](T, c, D - 0.6, 0.18, 0.009)


def uphol():
    return G["uph"](G["P"]["fabric"])


# ---------------------------------------------------------------- массаж, спа
def bed(T, L, D, H, facial):
    """Массажны ор: толгойн тал ханаас эхэлнэ (v=0), нүүрний нүхтэй дэр, цайвар бүтээлэг, өнхрүүлсэн алчуур."""
    P, w, q = G["F"].pad, G["wood"](), G["P"]
    sheet_ = "linen:" + q.get("linen", "F1EBDF")
    if facial:
        G["box"]("satin:F1EFEB", 0.16, 0.55, 0, L - 0.16, 1.4, 0.45, T, 0.02)
    else:
        for u in (0.07, L - 0.07):
            for v in (0.25, D - 0.2):
                G["box"](w, u - 0.03, v - 0.03, 0, u + 0.03, v + 0.03, H - 0.16, T, 0.003, along="z")
        G["box"](w, 0.04, 0.22, 0.2, L - 0.04, D - 0.17, 0.225, T, 0.003, along="v")
        G["box"](w, 0.03, 0.2, H - 0.18, L - 0.03, D - 0.15, H - 0.11, T, 0.004, along="v")
        towels(T, L / 2, 0.55, 0.225, 3, 0.44, 0.32)
        towels(T, L / 2, 1.25, 0.225, 2, 0.44, 0.32, "C9B79C")
    P("leather:" + q["seat"] if facial else "leather:D9CBB6", 0, 0.32, H - 0.11, L, D, H - 0.01, T, 0.045, 0.006)
    P(sheet_, -0.004, 0.42, H - 0.09, L + 0.004, D + 0.004, H + 0.004, T, 0.045, 0.008)
    ring_ = [(L / 2 + 0.11 * math.cos(2 * math.pi * k / 40), 0.17 + 0.125 * math.sin(2 * math.pi * k / 40), H - 0.03) for k in range(41)]
    G["path"]("leather:D9CBB6", ring_, 0.042, T)
    G["path"]("steel", [(L / 2, 0.3, H - 0.06), (L / 2, 0.36, H - 0.07)], 0.014, T)
    P("fabric:" + q["fabric"], -0.012, D - 0.62, H - 0.16, L + 0.012, D - 0.16, H + 0.02, T, 0.03, 0.01)      # хөлийн тал дээрх хөндлөн бүтээлэг
    for k, u in enumerate((L * 0.32, L * 0.68)):
        roll(T, u, 0.62, H + 0.004, 0.22, 0.045)
    if G["S"].get("dress"):
        for a in (0.0, 0.9, 1.9):                         # цагаан цэцэг
            G["soft"]("matt:F7F2EA", T, (L / 2 + 0.03 * math.cos(a), 0.62 + 0.03 * math.sin(a), H + 0.105), (0.05, 0.05, 0.018), sq=1.0)


def spacab(T, L, D, H, sink):
    G["cabinet"](T, 0, L, 0, D, 0.08, H - 0.03, max(1, round(L / 0.5)), G["wood"](), False)
    G["box"]("plastic:2A2A2A", 0.02, 0, 0, L - 0.02, D - 0.05, 0.08, T)
    G["box"](G["top"](), 0, 0, H - 0.03, L, D + 0.01, H, T, 0.004)
    if sink:
        G["bowl"](T, L / 2, D * 0.55, H, 0.17, 0.11, "stone:" + G["tone_of"](G["P"]["plaster"], 0.95))
        G["faucet"](T, L / 2, 0.05, H, 0.01)
        return
    towels(T, 0.24, D * 0.5, H, 3, 0.3, 0.26)
    G["candle"](T, L * 0.5, D * 0.45, H)
    G["candle"](T, L * 0.5 + 0.09, D * 0.6, H)
    bottles(T, L * 0.62, L - 0.08, D * 0.5, H, 1.0)


def lockers(T, L, D, H):
    n = max(1, round(L / 0.45))
    for z0, z1 in ((0.08, H / 2), (H / 2 + 0.004, H)):
        G["cabinet"](T, 0, L, 0, D, z0, z1, n, G["wood"](), False)
        for k in range(n):
            G["cyl"](G["metal"](), (0, 0), 0.016, 0, 0.012, lambda x, y, h, k=k, z=(z0 + z1) / 2: T(L * (k + 1) / n - 0.05 + x, D + h, z + y), 20)
    G["box"]("plastic:2A2A2A", 0.02, 0, 0, L - 0.02, D - 0.05, 0.08, T)


def shower(T, L, D, H):
    box, m = G["box"], G["metal"]()
    box("stone:" + G["P"]["top"], 0, 0, 0, L, D, 0.045, T, 0.004)
    box("steel", L / 2 - 0.3, 0.04, 0.045, L / 2 + 0.3, 0.09, 0.048, T)
    box("glass", 0, 0.0, 0.05, 0.008, D, H, T)
    box("glass", L - 0.008, 0, 0.05, L, D, H, T)
    box("glass", 0.01, D - 0.008, 0.05, L * 0.45, D, H, T)
    G["path"](m, [(0, D - 0.004, H), (L, D - 0.004, H)], 0.009, T)
    c = L / 2
    G["path"](m, [(c, 0.02, 1.05), (c, 0.05, 1.05), (c, 0.05, 2.05), (c, 0.32, 2.1)], 0.01, T)
    G["cyl"](m, (c, 0.34), 0.125, 2.07, 2.082, T, 40)
    box(m, c - 0.13, 0.02, 1.02, c + 0.13, 0.06, 1.06, T, 0.008)


def sauna(T, L, D, H, room):
    """Хоёр түвшин сандал, хана таазны модон доторлогоо, доороо далд гэрэл."""
    box, w = G["box"], "wood:C9A06C"
    for z, a, b in ((H / 2, D / 2, D), (H, 0.03, D / 2 + 0.03)):
        n = max(3, round((b - a) / 0.105))
        for i in range(n):
            box(w, 0.02, a + (b - a) * i / n + 0.005, z - 0.03, L - 0.02, a + (b - a) * (i + 1) / n - 0.005, z, T, 0.004, rnd.uniform(0.93, 1.06), "u")
        box(w, 0.02, b - 0.03, z - 0.09, L - 0.02, b - 0.005, z - 0.03, T, 0.002, along="u")
        for u in (0.06, L / 2, L - 0.1):
            box(w, u, a + 0.03, 0, u + 0.045, b - 0.05, z - 0.03, T, 0.002, 0.9, "z")
        G["led"](T, 0.05, L - 0.05, b - 0.06, z - 0.095, 5.0, 2700)
    for u in (0.12, L - 0.42):
        box(w, u, 0.12, H, u + 0.3, 0.42, H + 0.05, T, 0.006, along="u")
    bucket = lambda u, v, z: T(L * 0.55 + u, D * 0.75 + v, z)
    G["turned"]("wood:B98A58", [(0.1, H / 2), (0.12, H / 2 + 0.2)], (0, 0), bucket, 30)
    G["cyl"]("wood:8D6338", (0, 0), 0.112, H / 2 + 0.17, H / 2 + 0.175, bucket, 30)
    planks(room, w, G["S"]["ceil"])


def planks(room, w, ceil):
    """Саунын хана, таазны хэвтээ банз; хаалга, цонхны нүхийг тойрно."""
    for wl in room["walls"]:
        T, step = G["wall_frame"](room["rect"], wl["side"]), 0.12
        gaps = [q for q in wl["holes"]] + [[a, z0, b, z1] for a, z0, b, z1 in wl.get("win") or []]
        z = 0.0
        while z < ceil - 0.02:
            e = min(z + step, ceil)
            busy = sorted((q[0] - 0.06, q[2] + 0.06) for q in gaps if q[1] < e and q[3] + 0.06 > z)
            u = 0.0
            for a, b in busy + [(wl["L"], wl["L"])]:
                if a - u > 0.03:
                    G["box"](w, u, 0.004, z + 0.003, a, 0.02, e - 0.003, T, 0.002, rnd.uniform(0.92, 1.07), "u")
                u = max(u, b)
            z = e
    x0, y0, x1, y1 = room["rect"]
    n = max(1, round((x1 - x0) / 0.12))
    for i in range(n):
        G["box"](w, x0 + (x1 - x0) * i / n + 0.003, y0, ceil - 0.02, x0 + (x1 - x0) * (i + 1) / n - 0.003, y1, ceil - 0.004, G["ID"], 0.002, rnd.uniform(0.92, 1.06), "v")


def heater(T, L, D, H):
    box, m = G["box"], "powder:1C1C1E"
    box(m, 0.09, 0.09, 0.1, L - 0.09, D - 0.09, H - 0.12, T, 0.006)
    for _ in range(46):
        r = rnd.uniform(0.035, 0.055)
        G["soft"]("stone:" + rnd.choice(("5B5854", "76716A", "464441")), T, (rnd.uniform(0.13, L - 0.13), rnd.uniform(0.13, D - 0.13), H - rnd.uniform(0.02, 0.12)), (r * 2, r * 1.7, r * 1.5), rnd.uniform(0, 3), sq=0.8)
    w = "wood:C9A06C"
    for z in (0.35, H - 0.02):
        for q in ((0, 0, L, 0.03), (0, D - 0.03, L, D), (0, 0, 0.03, D), (L - 0.03, 0, L, D)):
            box(w, q[0], q[1], z, q[2], q[3], z + 0.05, T, 0.003)
    for u in (0.015, L - 0.015):
        for v in (0.015, D - 0.015):
            box(w, u - 0.015, v - 0.015, 0, u + 0.015, v + 0.015, H + 0.03, T, 0.002, along="z")


def jacuzzi(T, L, D, H):
    """Дугуй усан ванн: ногоон мозайк бүрээстэй тавцан, доторх гэрэл, шат."""
    c, d, R = L / 2, D / 2, min(L, D) / 2 - 0.02
    r, n = R - 0.3, 72
    out = [(c + R * math.cos(2 * math.pi * i / n), d + R * math.sin(2 * math.pi * i / n)) for i in range(n)]
    G["prism"](mosaic(), out, 0, H - 0.05, T, caps=False)
    G["turned"](G["top"](), [(r, H - 0.05), (r, H), (R + 0.02, H), (R + 0.02, H - 0.05), (r, H - 0.05)], (c, d), T, n, cap=False)
    G["turned"](mosaic(), [(r, H), (r, 0.45), (r - 0.35, 0.42), (r - 0.37, 0.12), (0.01, 0.1)], (c, d), T, n, cap=False)
    G["cyl"]("glass", (c, d), r - 0.002, H - 0.13, H - 0.128, T, n)
    G["cyl"]("gloss:7FB3B0", (c, d), r - 0.004, H - 0.19, H - 0.186, T, n)
    G["lamp"]("POINT", T(c, d, H + 0.25), 10.0, 3000, shadow_soft_size=0.4)
    for k in range(14):                                   # усны бөмбөлөг, хөөс
        a, q = rnd.uniform(0, 6.28), r * math.sqrt(rnd.random()) * 0.8
        G["turned"]("satin:F4F8F7", [(0.05, H - 0.129), (0.035, H - 0.122), (0.005, H - 0.119)], (c + q * math.cos(a), d + q * math.sin(a)), T, 18, cap=False)
    G["box"]("wood:A9784C", c - 0.4, D - 0.02, 0, c + 0.4, D + 0.28, 0.2, T, 0.006, along="u")
    G["path"]("glow:2700-6", [(c + (R + 0.012) * math.cos(2 * math.pi * i / 60), d + (R + 0.012) * math.sin(2 * math.pi * i / 60), 0.03) for i in range(61)], 0.006, T)


def mosaic():
    wet = G["P"]["wet"] if isinstance(G["P"]["wet"], str) else G["P"]["wet"][1]          # ("tile", "RRGGBB")
    return "mosaic:" + (wet if G["S"].get("style") == "clay_spa" else G["tone_of"](wet, 0.85))


def lounger(T, L, D, H):
    """Амралтын сандал: ханаас өрөө рүү хөл нь, дэр, хөнжил."""
    w, P = G["wood"](), G["F"].pad
    for u in (0.03, L - 0.07):
        G["box"](w, u, 0.1, 0.24, u + 0.04, D - 0.05, 0.3, T, 0.004, along="v")
        for v in (0.2, D - 0.2):
            G["box"](w, u, v - 0.02, 0, u + 0.04, v + 0.02, 0.24, T, 0.003, along="z")
    f = "boucle:" + G["P"].get("linen", "EAE2D3")
    P(f, 0.02, 0.62, 0.3, L - 0.02, D, 0.42, T, 0.05, 0.02, welt=("z1",))
    back = lambda u, v, z: T(u, 0.66 - (v * 0.86) + (z - 0.3) * 0.5, z + v * 0.62)
    P(f, 0.02, 0.0, 0.3, L - 0.02, 0.62, 0.42, back, 0.05, 0.02, welt=("z1",))
    P("fabric:" + G["P"]["fabric"], 0.0, D - 0.6, 0.33, L, D - 0.2, 0.436, T, 0.02, 0.006)
    roll(T, L / 2, 0.36, 0.72, 0.4, 0.06)


def towelrack(T, L, D, H):
    w = G["wood"]()
    for u in (0, L - 0.025):
        G["box"](w, u, 0, 0, u + 0.025, D, H, T, 0.002, along="z")
    for i, z in enumerate((0.15, 0.55, 0.95, 1.35, H - 0.02)):
        G["box"](w, 0.025, 0, z - 0.02, L - 0.025, D, z, T, 0.002, along="u")
        if z < H - 0.1:
            for k in range(max(1, int((L - 0.06) / 0.36))):
                u = 0.22 + 0.36 * k
                if i % 2:
                    for j in range(3):
                        roll(T, u, 0.07 + 0.1 * j, z, 0.3, 0.048)
                else:
                    towels(T, u, D / 2, z, 4, 0.31, 0.26, ("EFE8DB", "D3C2A6")[k % 2])


# ---------------------------------------------------------------- амьтны арчилгаа, туслах
def groomtub(T, L, D, H):
    box = G["box"]
    for q in ((0, 0, 0.45, L, D, 0.5), (0, 0, 0.5, L, 0.03, H), (0, D - 0.03, 0.5, L, D, 0.85), (0, 0, 0.5, 0.03, D, 0.9), (L - 0.03, 0, 0.5, L, D, 0.9)):
        box("steel", *q, T, 0.004)
    for u in (0.05, L - 0.05):
        for v in (0.05, D - 0.05):
            G["path"]("steel", [(u, v, 0), (u, v, 0.46)], 0.018, T)
    G["path"]("steel", [(L * 0.25, 0.03, 1.0), (L * 0.25, 0.12, 1.0), (L * 0.25, 0.14, 1.2)], 0.011, T)


def groomtable(T, L, D, H):
    G["F"].pad("plastic:2B2C2E", 0, 0, H - 0.05, L, D, H, T, 0.015, 0.0)
    G["box"]("steel", 0.15, 0.1, 0, L - 0.15, D - 0.1, 0.06, T, 0.006)
    G["box"]("steel", L / 2 - 0.09, D / 2 - 0.09, 0.06, L / 2 + 0.09, D / 2 + 0.09, H - 0.05, T, 0.006)
    G["path"]("steel", [(0.06, D / 2, H - 0.02), (0.06, D / 2, H + 0.75), (0.45, D / 2, H + 0.75)], 0.011, T)
    puppy(T, L * 0.55, D / 2, H)


def machine(T, L, D, H):
    G["box"]("satin:F2F2F0", 0.01, 0.02, 0.01, L - 0.01, D - 0.01, H, T, 0.008)
    c, z, r = L / 2, H * 0.47, min(L, H) * 0.33
    q = lambda x, y, h: T(c + x, D - 0.01 + h, z + y)
    G["turned"]("steel", [(r * 0.8, 0), (r * 0.8, 0.02), (r, 0.02), (r, 0)], (0, 0), q, 48, cap=False)
    G["cyl"]("gloss:101215", (0, 0), r * 0.8, 0, 0.012, q, 48)
    G["box"]("display:BFD2DC", L * 0.62, D - 0.01, H - 0.08, L * 0.9, D - 0.007, H - 0.04, T)


def labsink(T, L, D, H):
    G["cabinet"](T, 0, L, 0, D - 0.02, 0.08, H - 0.04, max(1, round(L / 0.6)), G["wood"](), False)
    G["box"]("plastic:2A2A2A", 0.02, 0, 0, L - 0.02, D - 0.07, 0.08, T)
    G["box"](G["top"](), 0, 0, H - 0.04, L, D, H, T, 0.004)
    G["sink"](T, L * 0.25, D * 0.52, 0.42, 0.36, H)
    G["faucet"](T, L * 0.25, 0.07, H, 0.011)


def pouf(T, L, D, H):
    G["F"].pad(uphol(), 0, 0, 0.05, L, D, H, T, 0.09, 0.02, welt=("z1",))
    G["box"]("plastic:1C1A18", 0.06, 0.06, 0, L - 0.06, D - 0.06, 0.05, T)


# ---------------------------------------------------------------- гарц
def item(it, room, T, L, D):
    """Энэ модулийн тавилга бол зурж True буцаана."""
    k = it["name"]
    if k not in KEYS or not it.get("z"):
        return False
    z0, H = it["z"]
    kind, w = G["S"].get("shop") or "", G["wood"]()
    flip = it["side"] in ("back", "right")               # зурагт дагуу тэнхлэг нь баруун, дээш; frame нь эдгээрт эсрэг
    if k == "rail":
        rail(T, L, D, H)
    elif k == "litshelf":
        if kind == "boutique":
            fill = lambda a, b, z, h: ([fold(T, u, D * 0.5, z, 3) for u in (a + 0.17, b - 0.17)] if rnd.random() < 0.6 else [bag(T, u, D * 0.5, z, room=h - 0.02) for u in (a + 0.2, b - 0.2)])
        else:
            fill = lambda a, b, z, h: bottles(T, a, b, D * 0.6, z, 1.15)
        case(T, L, D, H, (0.45, 0.8, 1.15, 1.5, 1.85), w, fill, 0.45)
    elif k == "petshelf":
        case(T, L, D, H, (0.15, 0.6, 1.05, 1.45, 1.85), w, lambda a, b, z, h: petgoods(T, a, b, D * 0.62, z, h))
    elif k == "deskback":
        def fill(a, b, z, h):
            n = max(2, round((b - a) / 0.55))
            for i in range(n):
                u = a + (b - a) * (i + 0.5) / n
                r = rnd.random()
                if kind in ("massage", "spa") and r < 0.6:
                    towels(T, u, D * 0.5, z, 3, 0.3, 0.24)
                elif kind == "boutique" and r < 0.6:
                    bag(T, u, D * 0.5, z, room=h - 0.02)
                elif r < 0.8:
                    bottles(T, u - 0.2, u + 0.2, D * 0.55, z, 1.1)
                else:
                    G["herb"](T, u, D * 0.5, z, 0.9)
        case(T, L, D, H, (0.9, 1.3, 1.65, 2.0), w, fill, 0.9)
        SIGN.behind_desk(T, L, D, H)
    elif k == "lightbox":
        SIGN.lightbox(T, L, D, H)
    elif k == "podium":
        podium(T, L, D, H)
    elif k == "mannequin":
        lift = lambda u, v, z: T(u, v, z + z0)
        mannequin(lift, L, D, H)
    elif k == "freerail":
        freerail(T, L, D, H)
    elif k == "shoptable":
        table(T, L, D, H, kind)
    elif k == "gondola":
        gondola(T, L, D, H)
    elif k == "glasscase":
        glasscase(T, L, D, H)
    elif k == "testbar":
        testbar(T, L, D, H)
    elif k == "aquarium":
        aquarium(T, L, D, H)
    elif k == "cages":
        cages(T, L, D, H)
    elif k in ("fitting", "fitting_a"):
        fitting(T, L, D, H, k == "fitting_a")
    elif k in ("cashdesk", "recdesk"):
        desk(T, L, D, H, flip)
    elif k == "till":
        till(T, L, D, z0)
    elif k == "waitsofa":
        G["sofa"](T, L, D)
    elif k == "pouf":
        pouf(T, L, D, H)
    elif k == "station":
        station(T, L, D, H)
    elif k == "salonchair":
        salonchair(T, L, D, H)
    elif k == "washunit":
        washunit(T, L, D, H)
    elif k == "climazone":
        climazone(T, L, D, H)
    elif k == "nail":
        nail(T, L, D, H)
    elif k == "pedi":
        pedi(T, L, D, H)
    elif k in ("massbed", "facialbed"):
        bed(T, L, D, H, k == "facialbed")
    elif k in ("spacab", "spasink"):
        spacab(T, L, D, H, k == "spasink")
    elif k == "lockers":
        lockers(T, L, D, H)
    elif k == "showercab":
        shower(T, L, D, H)
    elif k == "saunabench":
        sauna(T, L, D, H, room)
    elif k == "saunaheater":
        heater(T, L, D, H)
    elif k == "jacuzzi":
        jacuzzi(T, L, D, H)
    elif k == "lounger":
        lounger(T, L, D, H)
    elif k == "towelrack":
        towelrack(T, L, D, H)
    elif k == "groomtub":
        groomtub(T, L, D, H)
    elif k == "groomtable":
        groomtable(T, L, D, H)
    elif k == "labsink":
        labsink(T, L, D, H)
    elif k in ("laundry", "petdryer"):
        machine(T, L, D, H)
    elif k == "steril":
        G["box"]("steel", 0.01, 0.02, z0, L - 0.01, D, z0 + H, T, 0.01)
        G["box"]("gloss:101215", 0.05, D, z0 + 0.05, L - 0.12, D + 0.003, z0 + H - 0.05, T, 0.001)
    return True
