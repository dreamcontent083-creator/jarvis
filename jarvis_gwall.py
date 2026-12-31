"""JARVIS: ган каркас байшингийн гадна ханын давхарга. Гаднаас дотогш: чулуу ба шавардлага, хөөсөн дулаалга, чийгийн хамгаалалт, OSB, каркас (хооронд нь хөвөн), уурын хаалт, OSB, гипс, замаск, обой.

"dulaalgiig huvun bolgo", "dulaalga 200 mm bolgo", "gadnaa shavardlaga bolgo", "facade chuluu bolgo", "modon ongolgoo bolgo", "dotor budag bolgo", "-40 gradust dulaan hana bolgo"
Зураг, зангилаа, рендер, материалын тоо бүгд rows()-аас. jarvis_lgs ашигладаг; каркасын өндөр (h), алхам (step) өгөхөд өөр ган каркаст ч хэрэглэнэ.

Тооцоо: R нь БНбД 25-01-20-ийн 3.85-тай жишинэ. Каркасын хоорондох хөвөнг гангийн дулааны гүүрээр бууруулна (Fc, ASHRAE 90.1 аргачлал). Конденсац нь -40/+20 °C-ийн тогтонги Глазерын арга, босоо хоорондын
хэсгээр: цаг уурын жилийн тооцоо, агаарын нэвчилт ороогүй.
"""
import math
import re

import jarvis_acadpro as PR
import jarvis_iso as I
import jarvis_metal as M

HEALTH = [
    ("draw", "Ган каркасын ханын давхарга", ["12x9 lgs baishin zur", "dulaalgiig huvun bolgo", "facadiig modon ongolgoo bolgo"], {"sheets": 9, "names": ["Ханын давхарга"]}),
]

R_NEED, R_WARM, R_SURF = 3.85, 7.0, 0.158
INSIDE, OUTSIDE, RH_IN, RH_OUT = 20.0, -40.0, 0.40, 0.80
# материал: (нэр, λ Вт/(м·К) эсвэл 0, уур нэвтрүүлэлтийн эсэргүүцэл μ (мембранд sd, м), өнгө). λ нь jarvis_buildtech-тэй ижил, μ нь EN ISO 10456-ийн ердийн утгууд
MATS = {
    "stone": ("Фасадын нимгэн чулуу, цавуугаар", 1.5, 50, (176, 160, 138)), "render": ("Тортой шавардлага", 0.93, 10, (226, 218, 204)), "wood": ("Модон зурвас", 0, 1, (164, 106, 58)), "dark": ("Бараан модон зурвас", 0, 1, (74, 56, 44)),
    "metal": ("Метал фасадын хавтан", 0, 1, (120, 128, 138)), "vent": ("Агаарын зай, рейк", 0, 1, (206, 176, 128)), "wind": ("Салхины мембран", 0, 0.05, (120, 176, 206)),
    "eps": ("Хөөсөн дулаалга, EPS, тасралтгүй", 0.044, 60, (240, 240, 232)), "wool": ("Эрдэс хөвөн, тасралтгүй", 0.045, 1, (222, 196, 116)), "wrb": ("Чийг тусгаарлагч, уур нэвтрүүлдэг", 0, 0.1, (96, 150, 190)),
    "osb": ("OSB-3 хавтан", 0.13, 50, (204, 160, 96)), "stud": ("Ган каркас, хооронд нь эрдэс хөвөн", 0.045, 1, (150, 164, 182)), "vap": ("Уурын хаалт, заадсыг наасан", 0, 50, (90, 110, 190)), "osb2": ("OSB-3 хавтан, дотор", 0.13, 50, (204, 160, 96)),
    "gyps": ("Гипсэн хавтан", 0.21, 10, (238, 238, 234)), "putty": ("Замаск", 0.5, 10, (246, 246, 244)), "paper": ("Обой", 0, 0.1, (196, 176, 190)), "paint": ("Дотор будаг", 0, 0.1, (214, 220, 210)),
}
SKIN = 0.10                              # кг/м² сард: гадна үед зөвшөөрөх чийг. Нийт хязгаар нь ердийн практикт 0.5 кг/м²
FILMS = ("wind", "wrb", "vap", "paper", "paint")
FINS = {"stone": "чулуу", "render": "шавардлага", "wood": "модон зурвас", "dark": "бараан модон зурвас", "metal": "метал хавтан"}
THICKS = (50, 80, 100, 120, 150, 180, 200, 250, 300)
FINW = [("dark", ["хар мод", "har mod", "бараан", "baraan"]), ("wood", ["модон", "modon", "мод!", "mod!"]), ("metal", ["метал хавтан", "metal havtan", "метал фасад", "metal fasad", "саарал", "saaral"]), ("stone", ["чулуу", "chuluu", "chuluun"]),
        ("render", ["шавардлага", "shavardlaga", "shawardlaga", "shavar", "шавар", "цагаан", "tsagaan"])]
INSW = ["дулаалга", "dulaalg", "дулаалг"]
FOAMW, WOOLW = ["хөөс", "hoos", "huus", "пенопласт", "penoplast", "eps!"], ["хөвөн", "хөвөнг", "huvun", "hovon", "huwun", "эрдэс", "erdes", "минват", "minvat"]
WORDS = INSW + FOAMW + WOOLW + ["чулуу", "chuluu", "шавардлаг", "shavardlag", "shawardlag", "обой", "oboi", "будаг", "budag", "гипс", "gips", "давхарлаг", "davharlag"]


def clean(spec=None):
    s = dict({"fin": "stone", "ins": "eps", "t": None, "warm": False, "inn": "paper"}, **(spec or {}))
    if s["fin"] not in ("stone", "render"):            # агаарын зайтай фасадад шатамхай хөөс хэрэглэхгүй
        s["ins"] = "wool"
    return s


def changes(t, has):
    """Хэлсэн сонголт: {"fin", "ins", "t", "warm", "inn"}. t нь жижиг үсгээр."""
    out = {}
    k = next((k for k, w in FINW if has(t, w)), None)
    if k:
        out["fin"] = k
    if has(t, WOOLW):
        out["ins"] = "wool"
    elif has(t, FOAMW):
        out["ins"] = "eps"
    m = re.search(r"(?:дулаалг|dulaalg|хөөс|hoos|huus|хөвөн|huvun|hovon)\w*\s*(?:нь|ni)?\s*(\d{2,3})\s*(?:мм|mm)?(?!\d)", t) or re.search(r"(?<!\d)(\d{2,3})\s*(?:мм|mm)\s*(?:дулаалг|dulaalg|хөөс|hoos|huus|хөвөн|huvun|hovon)", t)
    if m and 30 <= int(m.group(1)) <= 300:
        out["t"] = min(THICKS, key=lambda v: abs(v - int(m.group(1))))
    if has(t, ["обой", "oboi"]):
        out["inn"] = "paper"
    elif has(t, ["дотор будаг", "dotor budag", "дотроо будаг", "dotroo budag", "budagtai", "будагтай"]):
        out["inn"] = "paint"
    if re.search(r"(?:[-−–]|хасах\s*|hasah\s*)\s*(?:3[5-9]|4\d|50)(?![\dx.,])", t) or has(t, ["хэт дулаан", "het dulaan", "дулаан хана", "dulaan hana"]):
        out["warm"] = True
    return out


def bridge(h, step):
    """Fc: ган босоогийн хоорондох хөвөнгийн үр ашиг. ASHRAE 90.1 / IECC хүснэгт: 89, 152, 203 мм-ийн профиль, 406, 610 мм алхам."""
    def at(row):
        for (a, p), (b, q) in zip(row, row[1:]):
            if h <= b:
                return p + (q - p) * (max(h, a) - a) / (b - a)
        return row[-1][1]
    a, b = at([(89, 0.46), (152, 0.37), (203, 0.31)]), at([(89, 0.55), (152, 0.45), (203, 0.38)])
    return a + (b - a) * min(1.0, max(0.0, (step - 406) / 204))


def _build(s, h, t):
    out = [("stone", 20.0), ("render", 10.0)] if s["fin"] == "stone" else [("render", 10.0)] if s["fin"] == "render" else [(s["fin"], 20.0), ("vent", 40.0), ("wind", 0.0)]
    return out + [(s["ins"], float(t)), ("wrb", 0.0), ("osb", 12.0), ("stud", float(h)), ("vap", 0.0), ("osb2", 12.0), ("gyps", 12.5), ("putty", 2.0), (s["inn"], 0.0)]


def rows(spec, h, step):
    """Гаднаас дотогш [(материал, зузаан мм)]. Зузаан хэлээгүй бол R хүрэх хамгийн нимгэнийг."""
    s = clean(spec)
    if s["t"]:
        return _build(s, h, s["t"])
    need = R_WARM if s["warm"] else R_NEED
    return next((q for q in (_build(s, h, t) for t in THICKS[2:]) if resist(q, h, step) >= need and not wet(q)[0]), _build(s, h, THICKS[-1]))


def resist(q, h, step, full=False):
    """R, м²·К/Вт. full: босоо хоорондын хэсэг, гүүрийн бууралтгүй."""
    return R_SURF + sum(t / 1000 / MATS[m][1] * (bridge(h, step) if m == "stud" and not full else 1.0) for m, t in q if MATS[m][1])


def psat(T):
    return 610.5 * math.exp(17.269 * T / (237.3 + T) if T >= 0 else 21.875 * T / (265.5 + T))


def wet(q, skip=()):
    """Глазер, босоо хоорондын хэсгээр: (аюултай конденсацтай эсэх, [(x мм гаднаас, T, уурын даралт, ханасан даралт)], хамгийн чийгтэй үе (материал), кг/м² 30 хоногт).
    Аюултай: чийг тусгаарлагчаас дотогш (OSB, каркас) бий болсон, эсвэл гадна шавардлага, дулаалгад сард SKIN-ээс их. Түүнээс бага нь гадагшаа хатна."""
    q = [(m, t) for m, t in q if m not in skip]
    i = max([k for k, (m, _) in enumerate(q) if m == "vent"], default=-1)      # агаарын зайн гадна тал тооцоонд орохгүй
    R = [1 / 23] + [t / 1000 / MATS[m][1] if MATS[m][1] and k > i else 0.0 for k, (m, t) in enumerate(q)] + [1 / 8.7]
    Z = [0.0] + [0.0 if k <= i else MATS[m][2] if m in FILMS else t / 1000 * MATS[m][2] for k, (m, t) in enumerate(q)] + [0.0]
    sR, sZ, pi, pe = sum(R), sum(Z), RH_IN * psat(INSIDE), RH_OUT * psat(OUTSIDE)
    pts, r, z, x, best = [], R[0], 0.0, 0.0, {}
    deep = next(k for k, (m, _) in enumerate(q) if m == "wrb")
    for k, (m, t) in enumerate(q):
        for j in range(9 if t > 30 else 2):
            f = j / (8 if t > 30 else 1)
            T = OUTSIDE + (INSIDE - OUTSIDE) * (r + R[k + 1] * f) / sR
            p = pe + (pi - pe) * (z + Z[k + 1] * f) / sZ
            pts.append((x + t * f, T, p, psat(T)))
            if k > i and p - psat(T) > 1:
                g = max(0.0, (pi - psat(T)) / max(1e-6, sZ - z - Z[k + 1] * f) - (psat(T) - pe) / max(1e-6, z + Z[k + 1] * f)) * 2e-10 * 86400 * 30
                at = k > deep or k == deep and f == 1
                if g > best.get(at, (0, None))[0]:
                    best[at] = (g, m)
        r, z, x = r + R[k + 1], z + Z[k + 1], x + t
    g, m = best.get(True) or best.get(False) or (0.0, None)
    return bool(best.get(True)) or g > SKIN, pts, m, g


def dew(p):
    """Уурын даралтын шүүдрийн цэг, °C."""
    lo, hi = -80.0, 40.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if psat(mid) < p else (lo, mid)
    return lo


def label(spec, m):
    return MATS[m][0]


def text(spec, h, step):
    s, q = clean(spec), rows(spec, h, step)
    R, bad = resist(q, h, step), wet(q)
    t = next(t for m, t in q if m == s["ins"])
    names = {"eps": "хөөсөн дулаалга", "wool": "эрдэс хөвөн"}
    return (f"Гадна хана {sum(v for _, v in q):.0f} мм: {FINS[s['fin']]}, {names[s['ins']]} {t:.0f} мм, чийг тусгаарлагч, OSB, каркас ба хөвөн, уурын хаалт, OSB, гипс, замаск, {'обой' if s['inn'] == 'paper' else 'будаг'}. "
            f"R = {R:.1f} (норм {R_NEED})" + (", -40 °C-д OSB, каркаст чийг хуримтлахгүй." if not bad[0] else f", -40 °C-д чийг хуримтлах эрсдэлтэй ({MATS[bad[2]][0]})."))


def notes(spec, h, step):
    s, q = clean(spec), rows(spec, h, step)
    R, (bad, _, where, g) = resist(q, h, step), wet(q)
    no = wet(q, ("vap",))
    out = [f"R = {R:.2f} м²·К/Вт, БНбД 25-01-20-ийн {R_NEED}-аас {'их' if R >= R_NEED else 'БАГА'}. Каркасын хоорондох хөвөн гангийн дулааны гүүрээс болж {bridge(h, step) * 100:.0f}% л үр ашигтай тул гаднах дулаалга тасралтгүй байна.",
           f"-40/+20 °C, дотор чийгшил 40%: OSB, каркаст чийг {'хуримтлахгүй' + (f', гадна шавардлагын ард сард {max(g, 0.001):.3f} кг/м² л хуримтлаад буцаж хатна' if g else '') if not bad else f'хуримтлана ({MATS[where][0]}, сард {g:.2f} кг/м²)'}. Уурын хаалтгүй бол " + (f"{MATS[no[2]][0]} дээр сард {no[3]:.2f} кг/м² чийг хөлдөнө." if no[0] else "ч тооцоогоор хуурай, гэхдээ агаарын нэвчилтээс хамгаалж заавал тавина."),
           "Уурын хаалт зөвхөн дулаан (дотор) талд. Гаднах чийг тусгаарлагч нь ус оруулахгүй, уур гаргадаг байх ёстой: хоёр талаас нь битүүлбэл хана хатахгүй."]
    if s["ins"] == "eps":
        out.append("Хөөс шатдаг, ган халуунд даацаа алддаг. Цонх, хаалга тойрсон, давхар хоорондын 200 мм зурваст эрдэс хөвөн тавина. Галын шаардлагыг мэргэжлийн хүн батална. Шатахгүй болгох бол: \"dulaalgiig huvun bolgo\".")
    elif s["fin"] not in ("stone", "render"):
        out.append("Агаарын зайтай фасадад хөөс галыг дээш татдаг тул дулаалга нь шатдаггүй эрдэс хөвөн.")
    if s["fin"] == "stone":
        out.append("Чулууг цавуугаар нааж, үйлдвэрлэгчийн жингийн хязгаарт барина. Зузаан, хүнд чулуунд тусгай ган тогтоогч, агаарын зай хэрэгтэй.")
    return out


# ---------- Зураг ----------
def _key(m):
    return "GW" + m.upper()


LAYERS, COLORS = {"GW-T": (1, 50, "Continuous", "Хана: температур"), "GW-DEW": (5, 35, "DASHED", "Хана: шүүдрийн цэг")}, {"GW-T": (205, 50, 40), "GW-DEW": (30, 100, 190)}
for _m, _v in dict({k: v[3] for k, v in MATS.items()}, steel=(110, 132, 158), cavity=(222, 196, 116), batten=(150, 158, 168)).items():
    LAYERS["GW-2D-" + _m.upper()] = (8, 13, "Continuous", "Ханын үе")
    COLORS["GW-2D-" + _m.upper()] = _v
    for _f, _k in I.SHADE.items():
        LAYERS[I._layer(_key(_m), _f)] = (8, 0, "Continuous", "Ханын үе 3D")
        COLORS[I._layer(_key(_m), _f)] = I._tone(_v, _k)


def scene(q, step):
    """Үе бүр зүүн, дээд талаасаа шаталж задарсан хана."""
    s, W, H, pts = I.Scene(35.0, 25.0), 1900.0, 1350.0, []
    T, seq, x = sum(max(t, 0) for _, t in q), [], 0.0
    for m, t in q:
        seq.append((m, x, x + t))
        x += t
    seq = seq[::-1]
    n = len(seq)
    dx, dz = 1500.0 / n, 620.0 / n
    for i, (m, a, b) in enumerate(seq):
        x0, h, y0, y1 = i * dx, H - i * dz, T - b, T - a
        if m in ("stud", "vent"):
            core = _key("cavity" if m == "stud" else "vent")
            xs = [x0] + [v for v in (step * k for k in range(8)) if x0 + 150 < v < W - 60]
            for k in range(len(xs) - 1, -1, -1):
                to = xs[k + 1] if k + 1 < len(xs) else W
                if m == "stud":
                    s.box(core, xs[k] + 50, to, y0 + 4, y1 - 4, 40, h - 130)
                s.box(_key("steel" if m == "stud" else "batten"), xs[k], xs[k] + 50, y0, y1, 0, h)
            if m == "stud":
                s.box(_key("steel"), x0, W, y1 - 3, y1 + 1, 0, 40)
        else:
            s.box(_key(m), x0, W, y0, max(y1, y0 + 2), 0, h)
            if m == "stone":
                z, r = 0.0, 0
                while z < h - 5:
                    s.stroke((x0, y1, z), (W, y1, z))
                    u = x0 + (150 if r % 2 else 300)
                    while u < W:
                        s.stroke((u, y1, z), (u, y1, min(h, z + 150)))
                        u += 300
                    z, r = z + 150, r + 1
            elif m in ("wood", "dark", "metal"):
                u = x0 + 120
                while u < W:
                    s.stroke((u, y1, 0), (u, y1, h))
                    u += 120 if m != "metal" else 600
        pts.append((n - i, (x0 + dx * 0.5, max(y1, y0 + 2), h * 0.9 if i == n - 1 else h - 70)))
    return s, pts


def sheet(spec, h, step, sc, x0, frame="C профиль"):
    """Нэг хуудас: задаргаа, температурын график, үеийн хүснэгт, тайлбар."""
    B, q = PR.Builder(sc), rows(spec, h, step)
    s, pts = scene(q, step)
    s.draw(B, x0, 0.0)
    bb = PR._bbox(B.ops)
    M._title(B, "Гадна ханын давхарга, задаргаа", (bb[0] + bb[2]) / 2, bb[3] + B.h(18), 4.0)
    for no, p in pts:
        a = s.at(*p)
        at = (x0 + a[0], a[1])
        to = (at[0] - B.h(9), at[1] + B.h(9))
        r = B.h(2.6)
        k = math.dist(at, to)
        B.circle("A-ANNO-TEXT", to, r), B.text("A-ANNO-TEXT", str(no), to, 2.3)
        B.line("A-ANNO-TEXT", (to[0] + (at[0] - to[0]) / k * r, to[1] + (at[1] - to[1]) / k * r), at)
        B.circle("A-ANNO-TEXT", at, B.h(0.5))
    x, y = bb[2] + B.h(14), bb[3] + B.h(14)
    lines = []
    for i, (m, t) in enumerate(q, 1):
        lam = MATS[m][1]
        r = t / 1000 / lam * (bridge(h, step) if m == "stud" else 1.0) if lam and t else 0
        lines.append((str(i), MATS[m][0], f"{t:g}" if t else "мембран" if m in ("wind", "wrb", "vap") else "нимгэн", f"{r:.2f}" if r else "-"))
    lines.append(("", "Нийт (гадаргуугийн эсэргүүцэлтэй)", f"{sum(t for _, t in q):g}", f"{resist(q, h, step):.2f}"))
    y = PR._table(B, x, y, "Гаднаас дотогш", [("№", 9), ("Үе", 72), ("мм", 20), ("R", 14)], lines, row_mm=5.6) - B.h(14)
    # температур, шүүдрийн цэг
    bad, prof, _, _ = wet(q)
    kx, tall, T0 = B.h(100) / max(1.0, prof[-1][0]), B.h(46), OUTSIDE - 5
    ky = tall / (INSIDE + 5 - T0)
    P = lambda u, T: (x + B.h(12) + u * kx, y - tall + (T - T0) * ky)
    u = 0.0
    for m, t in q:
        if t:
            B.pl("GW-2D-" + m.upper(), [P(u, T0), P(u + t, T0), P(u + t, INSIDE + 5), P(u, INSIDE + 5)], True, ("GW-2D-" + m.upper(), "SOLID", 1))
        u += t
    B.pl("GW-T", [P(a, T) for a, T, _, _ in prof], False), B.pl("GW-DEW", [P(a, max(T0, dew(p))) for a, _, p, _ in prof], False)
    for T in (-40, -20, 0, 20):
        B.line("A-ANNO-TEXT", (P(0, T)[0] - B.h(1.5), P(0, T)[1]), P(0, T)), B.text("A-ANNO-TEXT", f"{T:+d}°" if T else "0°", (P(0, T)[0] - B.h(5.5), P(0, T)[1]), 2.2)
    B.text("A-ANNO-TEXT", "гадна", (P(0, 0)[0] + B.h(5), y - tall - B.h(3)), 2.3), B.text("A-ANNO-TEXT", "дотор", (P(prof[-1][0], 0)[0] - B.h(5), y - tall - B.h(3)), 2.3)
    B.text("A-ANNO-TABL", "Улаан: температур. Цэнхэр: шүүдрийн цэг. Цэнхэр нь доогуур бол хуурай.", (x, y + B.h(4)), 2.3, align="l")
    lo = min(bb[1], PR._bbox(B.ops)[1])
    yy = bb[1] - B.h(8)
    for i, t in enumerate(notes(spec, h, step), 1):
        for j, line in enumerate(PR._wrap(f"{i}. {t}", 100)):
            B.text("A-ANNO-TABL", line, (bb[0] - B.h(8), yy), 2.4, align="l")
            yy -= B.h(4.1)
        yy -= B.h(0.8)
    return B


def materials(spec, h, step, area, gable=0.0):
    """[(нэр, хэмжээ, нэгж)]: area = гадна ханын цэвэр талбай м², gable = фронтон. 10% нөөцтэй."""
    out, a = [], area * 1.1
    for m, t in rows(spec, h, step):
        n, f = MATS[m][0], a + (gable * 1.1 if m in ("stone", "render", "wood", "dark", "metal", "osb", "wrb") else 0.0)
        if m in ("osb", "osb2"):
            out.append((f"{n} {t:g} мм, 2500x1250", f"{math.ceil(f / 3.125)}", "хуудас"))
        elif m == "gyps":
            out.append((f"{n} {t:g} мм, 2500x1200", f"{math.ceil(f / 3)}", "хуудас"))
        elif m in ("eps", "wool"):
            out.append((f"{n} {t:g} мм", f"{f * t / 1000:.1f}", "м³"))
        elif m == "stud":
            out.append((f"Эрдэс хөвөн, каркас хооронд {t:g} мм", f"{f * t / 1000:.1f}", "м³"))
        elif m != "vent":
            out.append((n, f"{f:.0f}", "м²"))
    return out
