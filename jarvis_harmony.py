"""JARVIS: өнгийн зохицол. Айлын өрөө бүрд материал, өнгийг тусдаа сонголтуудаас өөрөө зохионо, дүрмээр шалгаж хамгийн зохицсоныг авна.

Бэлэн жагсаалтаас нэгийг авдаггүй: гал тогооны нүүр, тавцан, ар хавтан, металл, модыг хооронд нь хослуулж (олон зуун хувилбар) оноо өгнө.
Дүрэм (OKLCH өнгөний огторгуйд: L гэрэлтэй байдал, C ханалт, H өнгөний өнцөг):
  1. гол, туслах, өргөлт гэсэн гурван үүрэг, ханасан өнгө нэгээс илүү том талбайд орохгүй
  2. дулаан, хүйтэн аяс холилдохгүй; саармаг нь аль алинтай нь болно
  3. тавцан ба нүүр нь тод ялгаатай эсвэл бараг ижил, дундуур нь биш; өрөөнд бараан, цайвар хоёулаа байна
  4. металл нэг төрөл
  5. өнгөнүүд дугуй дээр зэргэлдээ эсвэл эсрэг тал
  6. бусад өрөө гал тогооны гол өнгөтэй холбоотой, мод, металл нь байшин даяар нэг
Байшин бүрд өөр (jarvis_kitchen.seed), нэг байшинд тогтмол. Сонголт plan["tones"]: {"kitchen": {"front": "green", "v": 1}, "bedroom": {"temp": "warm"}}.
"""
import json
import math
import random
import re
from pathlib import Path

import jarvis_kitchen as KT

HOME = ("house", "apartment", "dormitory", None)
# Гал тогооны нүүр: (нэр, өнгө, аяс, гадаргуу, хүсэлтийн өнгөний бүлэг)
FRONTS = {
    "cream": ("цөцгий", "E4D9C8", "w", "satin", "white beige"), "beige": ("шаргал", "CBBBA3", "w", "satin", "beige"), "greige": ("саарал шаргал", "B9B1A4", "n", "satin", "grey beige"),
    "taupe": ("гялгар саарал бор", "9A8B7D", "w", "gloss", "brown grey"), "white": ("цагаан", "EDEBE5", "n", "satin", "white"), "sage": ("бүдэг ногоон", "7C8B79", "n", "matt", "green"),
    "olive": ("чидун ногоон", "6F7257", "w", "matt", "green"), "forest": ("гүн ногоон", "35473C", "c", "matt", "green"), "mist": ("манан цэнхэр", "A9B5BA", "c", "satin", "blue grey"),
    "dusty": ("бүдэг хөх", "71859A", "c", "matt", "blue"), "navy": ("гүн хөх", "2B394C", "c", "matt", "blue"), "charcoal": ("нүүрсэн саарал", "3C3D3F", "n", "matt", "black grey"),
    "clay": ("улаан шавар", "9A6B57", "w", "matt", "red"), "wine": ("дарсан улаан", "5C2C32", "w", "matt", "red"), "blush": ("бүдэг ягаан", "C6ADA2", "w", "matt", "pink"),
    "walnut": ("хушга мод", "5F4331", "w", "wood", "brown wood"), "oak": ("царс мод", "B88F60", "w", "wood", "wood"), "smoked": ("утсан царс", "4A392D", "w", "wood", "brown wood"),
}
# Тавцан, ар хавтан: (нэр, өнгө, судлын өнгө, аяс)
STONES = {
    "calacatta": ("алтан судалтай цагаан гантиг", "ECE7DD", "B79B72", "w"), "carrara": ("саарал судалтай цагаан гантиг", "E6E7E7", "8F959A", "c"), "travertine": ("травертин", "D6C7AE", "B49C78", "w"),
    "quartz": ("цагаан кварц", "EEECE7", "E2DFD8", "n"), "slate": ("бараан саарал чулуу", "4B4D4F", "5C5F61", "n"), "nero": ("цагаан судалтай хар гантиг", "232324", "A79F92", "n"),
    "concrete": ("цайвар бетон", "A5A29C", "96938D", "n"), "emperador": ("бор гантиг", "5B4638", "B79A78", "w"),
}
# Зөвхөн хэрэглэгч нэрлэхэд (jarvis_palette): JARVIS өөрөө сонгохгүй
MORE_STONES = {"crema": ("шаргал гантиг", "D9C6A9", "B08F68", "w"), "verde": ("ногоон гантиг", "34483E", "9DB0A2", "c"), "onyx": ("оникс", "D8B98A", "A56F3C", "w"),
               "limestone": ("шохойн чулуу", "CFC4B0", "BDB09A", "w"), "terrazzo": ("террацо", "DAD5CC", "9C8F80", "n")}
METALS = {"brass": ("гууль", "B08D4F", "w"), "bronze": ("хүрэл", "7D5E40", "w"), "copper": ("зэс", "B26B49", "w"), "black": ("хар төмөр", "222224", "n"), "steel": ("ган", "A4A7AA", "c")}
WOODS = {"oak": ("царс", "BC9566", "w"), "walnut": ("хушга", "6B4A33", "w"), "ash": ("цайвар үнс мод", "CDB995", "n"), "smoked": ("утсан царс", "4F3B2C", "w")}
KELVIN = {"warm": 2700, None: 3000, "cool": 3500}
# Таалагдсан чиглэл: гантиг, гууль, хүрэл, зэс (дүрэм хангасан хослолуудын дунд бага зэрэг түрүүлнэ)
TASTE = {"calacatta": 0.3, "carrara": 0.15, "travertine": 0.15, "brass": 0.45, "bronze": 0.25, "copper": 0.25}
HEX = re.compile(r"[0-9A-Fa-f]{6}")
# plan["tones"]["kitchen"]-д яг нэрлэж болох утгууд
KEYS = {"top": STONES, "splash": STONES, "metal": METALS, "wood": WOODS, "skin": ("satin", "gloss", "matt"), "island": ("round", "square")}
# Даавууны боломжит өнгөний өнцөг: (өнцөг, нэр)
GLASSES = ("bronze", "smoke", "clear")
EXACT = re.compile(r"([a-z_]+):([0-9A-F]{6})(?:_([0-9A-F]{6}))?")      # хэрэглэгчийн зохицол: "oak:9A6B43", "emperador:3E2E25_A58A6B"
HUES = {"warm": ((28, "шавар улаан"), (48, "улбар"), (72, "гич шар"), (88, "элсэн шар"), (12, "бүдэг ягаан"), (110, "чидун")),
        "cool": ((150, "бүдэг ногоон"), (185, "ногоон хөх"), (225, "тэнгэрийн хөх"), (250, "бүдэг хөх"), (285, "бүдэг нил"))}


def exact(k, v):
    """Хэрэглэгчийн яг өгсөн материал → KEYS-ийн хүснэгтийн мөр (нэр, өнгө, [судал,] аяс), үгүй бол None."""
    m = EXACT.fullmatch(v) if isinstance(v, str) else None
    if not m or k not in ("top", "splash", "metal", "wood"):
        return None
    key, h, vein = m.groups()
    if k in ("top", "splash"):
        row = {**STONES, **MORE_STONES}.get(key)
        return (row[0], h, vein, tone(h), key) if row and vein else None
    if k == "metal":
        return (METALS[key][0], h, tone(h)) if key in METALS else None
    import jarvis_veneer as NV
    return (NV.WOODS[key][0], h, tone(h)) if key in NV.WOODS else None


def _slab(row):
    """Чулууны (өнгө, судал[, "t"]): "t" бол травертины давхаргатай хээ."""
    return (*row[1:3], "t") if len(row) > 4 and row[4] == "travertine" else row[1:3]


# ---------- Өнгөний огторгуй ----------
def lch(h):
    """'RRGGBB' → (L 0-1, C, H градус), OKLCH."""
    r, g, b = (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    l, m, s = (v ** (1 / 3) for v in (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b, 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
                                      0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    L, a, q = 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s
    return L, math.hypot(a, q), math.degrees(math.atan2(q, a)) % 360


def hexa(L, C, H):
    """OKLCH → 'RRGGBB'. Дэлгэцэнд багтахгүй бол ханалтыг нь багасгана."""
    for k in range(20):
        a, b = C * (1 - k / 20) * math.cos(math.radians(H)), C * (1 - k / 20) * math.sin(math.radians(H))
        l, m, s = ((L + x * a + y * b) ** 3 for x, y in ((0.3963377774, 0.2158037573), (-0.1055613458, -0.0638541728), (-0.0894841775, -1.291485548)))
        rgb = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s)
        if all(-0.001 <= v <= 1.001 for v in rgb):
            break
    return "".join(f"{round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)):02X}" for v in (min(1.0, max(0.0, v)) for v in rgb))


def _soft(H):
    """Өргөлт өнгөний ханалт: рендерийн тодосгол нэмэгддэг тул зөөлөн, хүйтэн өнгө бүр бага."""
    return 0.054 if H < 140 else 0.038


def _named(h):
    """Өнгөний ойролцоо нэр."""
    L, C, H = lch(h)
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))

    def far(v):
        l, c, q = lch(v[1])
        return (0.6 * (l - L)) ** 2 + (c * math.cos(math.radians(q)) - a) ** 2 + (c * math.sin(math.radians(q)) - b) ** 2
    return min((v for v in FRONTS.values() if v[3] != "wood"), key=far)[0]


def _gap(a, b):
    return abs((a - b + 180) % 360 - 180)


def tone(h):
    """Өнгөний аяс: 'w' дулаан, 'c' хүйтэн, 'n' саармаг."""
    _, C, H = lch(h)
    return "n" if C < 0.018 else "w" if H < 120 or H > 340 else "c"


def relation(a, b):
    """Хоёр өнгө дугуй дээр хэр зохицох вэ, 0-1. Саармаг нь бүхэнтэй зохицно."""
    (_, c1, h1), (_, c2, h2) = lch(a), lch(b)
    if min(c1, c2) < 0.022:
        return 1.0
    d = _gap(h1, h2)
    return 1.0 if d <= 22 else 0.85 if d <= 50 else 0.9 if d >= 150 else 0.6 if d >= 120 else 0.35


def _undertone(*tones):
    return 0.25 if {"w", "c"} <= set(tones) else 1.0


# ---------- Гал тогоо ----------
def rate(front, top, wood, metal, floor, wall, area=12.0):
    """(оноо, [шалтгаан]) нэг хослолд. front, top, wood, metal: 'RRGGBB' ба аяс."""
    s, why = 0.0, []
    (lf, cf, hf), (lt, _, _), (lw, cw, hw) = lch(front[0]), lch(top[0]), lch(wood[0])
    lo, la = lch(floor)[0], lch(wall)[0]
    u = _undertone(front[1], top[1])
    s += 1.6 * u + 0.9 * _undertone(front[1], metal[1]) + 0.5 * _undertone(top[1], metal[1])
    if u == 1.0:
        why.append("нүүр, тавцангийн аяс нэг")
    d = abs(lf - lt)
    s += 1.4 if d >= 0.2 else 1.0 if d <= 0.07 else -0.6
    why.append("тавцан нүүрнээсээ тод ялгарна" if d >= 0.2 else "нүүр, тавцан нэг аясаар уусна" if d <= 0.07 else "")
    spread = max(lf, lt, lo, la, lw) - min(lf, lt, lo, la, lw)
    s += 1.2 if spread >= 0.35 else 3.4 * spread          # бүгд ижил цайвар бол "хэтэрхий энгийн" харагдана
    s += 0.6 * min(1.0, abs(lf - lo) / 0.12)
    s += 0.8 * min(1.0, (abs(lf - lw) + 2 * abs(cf - cw)) / 0.18)                # модон тавиур нүүрнээсээ ялгарна
    if _gap(hf, hw) < 35 and cf > 0.05 and cw > 0.05 and 0.03 < abs(lf - lw) < 0.14:
        s -= 1.2                                                                  # бараг ижил мөртлөө зөрсөн хоёр бор
    s -= 14 * max(0.0, cf - 0.05)                         # ханасан том талбай хурдан уйдаана
    if max(lf, lt) < 0.45:
        s -= 1.0
    if area < 9 and lf < 0.5:                                                     # жижиг өрөөнд бараан нүүр давчуу
        s -= 1.3
    if 0.03 < cf < 0.12 and top[1] == "n" or relation(front[0], metal[0]) >= 0.85:
        s += 0.3
    return s, [w for w in why if w]


def _near(h, table):
    """Өнгөнд хамгийн ойр нэрлэсэн мод, металл."""
    def far(v):
        (l, c, q), (l0, c0, q0) = lch(v[1]), lch(h)
        return (l - l0) ** 2 + 4 * (c - c0) ** 2 + (0.0 if min(c, c0) < 0.02 else (_gap(q, q0) / 180) ** 2)
    return min(table, key=lambda k: far(table[k]))


def broken(rules, have):
    """Хэрэглэгчийн дүрмийн (jarvis_rules) хэдийг нь зөрчсөн бэ. have: {"wood": "oak", "metal": .., "top": .., "front": ..}."""
    return sum(all(have.get(k) == v for k, v in r.get("if", {}).items())
               and (any(k in have and have[k] != v for k, v in r.get("use", {}).items()) or any(have.get(k) in vs for k, vs in r.get("no", {}).items())) for r in rules)


def kitchen(pal, area, seed, want=None):
    """Гал тогооны бүрэн өнгөлгөө. want-д нэрлэсэн хэсэг (front, top, splash, metal, wood, skin) тогтмол, үлдсэнийг зохионо. pal: хэв маягийн өнгө (jarvis_render3d.PALETTE), want: {'front': бүлэг, 'temp': .., 'v': хэд дэх хувилбар}."""
    want = want or {}
    rnd = random.Random(seed)
    own = {k: exact(k, want.get(k)) for k in ("top", "splash", "metal", "wood")}       # хэрэглэгчийн зохицол
    ask = want.get("front")
    if ask and HEX.fullmatch(ask):                        # яг энэ өнгө (зургаас авсан санаа)
        fronts = {ask: (_named(ask) if want.get("skin") != "wood" else own["wood"][0] if own["wood"] and own["wood"][1] == ask else "модон", ask, tone(ask), "satin", "")}
    elif ask in FRONTS and ask not in GROUPS:
        fronts = {ask: FRONTS[ask]}
    else:
        fronts = {k: v for k, v in FRONTS.items() if not ask or ask in v[4].split()}
    fronts = {k: v for k, v in fronts.items() if not want.get("temp") or v[2] in ("n", want["temp"][0])} or fronts
    import jarvis_modern
    now = jarvis_modern.FRONTS if pal.get("modern") else {}
    house = ("байшингийн мод", pal["wood"], tone(pal["wood"]))
    woods = {"house": house, **WOODS}
    metals = {"house": ("байшингийн металл", pal["metal"], tone(pal["metal"])), **METALS}
    pick = lambda k, table, free: {want[k].split(":")[0]: own[k] or table[want[k]]} if want.get(k) else free
    stones, metals, woods = pick("top", STONES, STONES), pick("metal", METALS, metals), pick("wood", WOODS, woods)
    rules = want.get("rules") or ()
    fam = {"wood": {k: k if k != "house" else pal.get("wood_kind", _near(v[1], WOODS)) for k, v in woods.items()}, "metal": {k: k if k != "house" else _near(v[1], METALS) for k, v in metals.items()}} if rules else {}
    big = 1.5 if area > 14 else 1.0                       # том гал тогоо илүү тансаг: цайвар дулаан нүүр, гантиг, алтлаг металл
    floor, wall = pal["wet"][1], pal["wall"][1]
    best = {}
    for fk, (_, fh, ft, _, _) in fronts.items():
        L, C, H = lch(fh)
        fh = fh if fk == ask else hexa(L + rnd.uniform(-0.025, 0.025), C * rnd.uniform(0.85, 1.2), H + rnd.uniform(-7, 7))      # байшин бүрт өөрийн аяс
        for tk, (_, th, _, tt, *_) in stones.items():
            for mk, (_, mh, mt) in metals.items():
                for wk, (_, wh, wt) in woods.items():
                    if want.get("temp") and _undertone(want["temp"][0], tt, mt) < 1:
                        continue
                    s, why = rate((fh, ft), (th, tt), (wh, wt), (mh, mt), floor, wall, area)
                    s += 0.35 * (wk == "house") + 0.25 * (mk == "house") + big * (TASTE.get(tk, 0) + TASTE.get(mk, 0) * (ft != "c") + 0.35 * (L > 0.68 and ft != "c")) + rnd.uniform(0, 0.25)
                    s += now.get(fk, 0)                   # 2026 он: модон, ногоон, хөх нүүр түрүүлнэ
                    if rules:                             # зөрчсөн хослол зөвхөн өөр боломжгүй үед үлдэнэ
                        s -= 20 * broken(rules, {"front": fk, "top": tk, "metal": fam["metal"][mk], "wood": fam["wood"][wk]})
                    key = (fk, tk) if ask else fk         # өнгийг нь нэрлэсэн бол "өөр" гэхэд тавцан нь солигдоно
                    if key not in best or s > best[key][0]:
                        best[key] = (s, fk, fh, tk, mk, wk, why)
    rows = sorted(best.values(), key=lambda r: -r[0])
    good = [r for r in rows if r[0] >= rows[0][0] - 0.9]
    if area > 14 and not ask:                             # том гал тогоонд цайвар дулаан нүүр гурав дахин олон таарна
        good = [r for r in good for _ in range(3 if lch(r[2])[0] > 0.6 and FRONTS[r[1]][2] != "c" else 1)]
    rnd.shuffle(good)                                     # бүгд дүрмийг хангасан: байшин бүрт өөр нь ээлжилнэ
    good = [r for i, r in enumerate(good) if r not in good[:i]]
    rows = good + [r for r in rows if r not in good]
    _, fk, fh, tk, mk, wk, why = rows[int(want.get("v", 0)) % len(rows)]
    name, _, ft, skin, _ = fronts[fk]
    if any(own.values()) and fk == ask and want.get("skin") != "wood" and HEX.fullmatch(fk):
        import jarvis_palette
        name = jarvis_palette.color(fk)
    dark = lch(fh)[0] < 0.42
    temp = want.get("temp") or ("cool" if ft == "c" else "warm" if ft == "w" else None)
    # ар хавтан: ихэвчлэн тавцантайгаа ижил чулуу; бараан тавцан, бараан нүүртэй бол цайвар
    splash = tk if own["splash"] or not (dark and lch(stones[tk][1])[0] < 0.42) else ("calacatta" if ft != "c" else "carrara")
    ban = {v for r in rules if all({"front": fk, "top": tk}.get(k) == v for k, v in r.get("if", {}).items()) for v in r.get("no", {}).get("splash", ())}
    if splash in ban:
        splash = next((k for k in (tk, "calacatta", "carrara", "quartz", "travertine", "concrete") if k not in ban), splash)
    splash = want.get("splash") or splash
    back = own["splash"] or stones.get(splash) or STONES[splash]
    same = splash == tk or own["splash"] and own["splash"] == own["top"]
    return {"key": fk, "front": fh, "skin": want.get("skin") or skin, "island": want.get("island", "round"), "top": _slab(stones[tk]), "splash": _slab(back), "glass": want.get("glass", "").partition(":")[2] or None, "metal": metals[mk][1], "wood": woods[wk][1], "temp": temp, "kelvin": KELVIN[want["temp"]] if want.get("temp") else 2700,
            "text": f"{name} нүүр, {stones[tk][0]} тавцан" + ("" if same else f", {back[0]} ар хавтан") + f", {metals[mk][0]}, {woods[wk][0]}", "why": why}


# ---------- Бусад өрөө ----------
def textiles(pal, temp, seed, anchor=None, v=0, fix=None):
    """Даавууны гол, туслах, өргөлт өнгө, хана, хөшиг. temp: 'warm' | 'cool' | None (модны аяст нь тааруулж аль сайн нь). anchor: гал тогооны өнгө."""
    rnd = random.Random(seed)
    lwall, _, _ = lch(pal["wall"][1])
    rows = []
    for t in (temp,) if temp else ("warm", "cool"):
        for h, name in HUES[t]:
            if h == 110 and temp:                         # чидун ногоон "дулаан" гэж харагдахгүй
                continue
            for h2, name2 in HUES[t] + HUES["cool" if t == "warm" else "warm"]:
                main = hexa(0.60 if lwall > 0.6 else 0.48, 0.042, h)
                acc = hexa(0.52, _soft(h2), h2)
                s = 1.5 * relation(main, acc) + 0.8 * relation(main, pal.get("wood0", pal["wood"])) + (0.0 if h != h2 else -0.9)
                s += 0.9 * (h in (72, 88)) + 0.4 * (h2 in (48, 72, 88, 110))          # шаргал, элсэн суурь: тайван, дорвитой; тод өнгө ховорхон
                s += 1.2 * relation(main, anchor) + 0.4 * relation(acc, anchor) if anchor else 0.0
                s -= 0.8 * (tone(acc) != tone(main) and bool(temp))             # нэрлэсэн аясаас гарахгүй
                rows.append((s + rnd.uniform(0, 0.5), t, h, name, h2, name2))
    rows.sort(reverse=True)
    uniq = []
    for r in rows:                                        # "өөр өнгө" гэхэд гол өнгө нь солигдоно
        if all(r[2] != q[2] for q in uniq):
            uniq.append(r)
    good = [r for r in uniq if r[0] >= uniq[0][0] - 1.1]      # дүрэм хангасан дотроос өрөө бүрд өөр нь
    rnd.shuffle(good)
    uniq = good + [r for r in uniq if r not in good]
    _, t, h, name, h2, name2 = uniq[v % len(uniq)]
    light = lwall > 0.6
    acc = hexa(0.62, _soft(h2) * 0.75, h2) if h2 in (48, 72, 88, 110) else hexa(0.53, _soft(h2), h2)      # шаргал өргөлт цайвар: бараан нь шавар шиг харагддаг
    out = {"fabric": hexa(0.70 if light else 0.48, 0.026, h), "seat": hexa(0.46, 0.034, h), "accent": acc, "linen": hexa(0.945, 0.010 if t == "warm" else 0.007, 82 if t == "warm" else 240),
           "curtain": hexa(0.86 if light else 0.5, 0.014, h), "temp": t, "text": f"{name} гол өнгө, {name2} өргөлт"}
    for k, to in (("main", "fabric"), ("accent", "accent")):       # зургаас авсан яг өнгө
        if (fix or {}).get(k):
            out[to] = fix[k]
    if (fix or {}).get("main"):
        L, C, H = lch(fix["main"])
        out["seat"], out["curtain"] = hexa(max(0.25, L - 0.18), C, H), hexa(0.80 if light else 0.5, min(C, 0.03), H)
    if fix and ("main" in fix or "accent" in fix):
        say = _named
        if fix.get("cloth"):                              # хэрэглэгчийн зохицол: өнгийг нь энгийн үгээр
            import jarvis_palette
            say = jarvis_palette.color
        out["text"] = f"{say(out['fabric'])} гол өнгө, {say(out['accent'])} өргөлт"
    if temp:                                              # аясыг нь нэрлэсэн үед хана ч дагана
        out["wall"] = ["plaster" if pal["wall"][0] == "plaster" else "paint", hexa(0.89, 0.026, min(84, max(64, h))) if t == "warm" else hexa(0.885, 0.014, h)]
    if (fix or {}).get("wall"):
        out["wall"] = ["plaster" if pal["wall"][0] == "plaster" else "paint", fix["wall"]]
    return out


def mats(w):
    """Хэрэглэгчийн зохицлын мод, металл, чулуу, арьс → өрөөний өнгө (blender P). Зохицол өгөөгүй бол {}."""
    out = {k: exact(k, w.get(k))[1] for k in ("wood", "metal") if exact(k, w.get(k))}
    top, back = exact("top", w.get("top")), exact("splash", w.get("splash"))
    if top:
        out["top"], out["marble"] = top[1], list(_slab(top))
    if back or top:
        out["stone"] = list(_slab(back or top))
    if w.get("cloth") and w.get("main"):
        out["chair"] = w["main"]
    if w.get("cloth") == "leather":
        out["cloth"] = "leather"
    return out


def _cloths(pal, w):
    """Оффис, бар, дэлгүүрт: буйдан, сандал, хана, өргөлт өнгө."""
    out = {}
    if w.get("main"):
        L, C, H = lch(w["main"])
        out.update(fabric=w["main"], seat=hexa(max(0.25, L - 0.18), C, H))
    if w.get("accent"):
        out["accent"] = w["accent"]
    if w.get("wall"):
        out["wall"] = ["plaster" if pal["wall"][0] == "plaster" else "paint", w["wall"]]
    return out


TEXTILE = ("living", "bedroom", "dining", "manager", "kitchen", "game")


def base(pal, plan):
    """Байшингийн гал тогооны өнгөлгөө, түүний тод өнгө (бусад өрөө үүнтэй зохицно), өрөөний төрлөөр хүсэлтийг авах функц."""
    import jarvis_elev as EL
    want = clean(plan.get("tones"))
    allw = want.get("all", {})
    get = lambda z: {**allw, **want.get(z, {})}
    area = max((r["w"] * r["d"] for lv in plan["levels"] for r in lv["rooms"] if EL._kind(r["name"]) == "kitchen"), default=12)       # бүх давхарт ижил гал тогоо
    own = {}
    if (plan.get("veneer") or {}).get("wood"):            # дүрэм модны нэрээр шалгагдана, өнгөөр нь таамаглахгүй
        import jarvis_veneer as NV
        own["wood_kind"] = NV.FAMILY.get(plan["veneer"]["wood"])
    import jarvis_modern
    own["modern"] = jarvis_modern.on(plan)
    kit = kitchen(dict(pal, wood=pal.get("wood0", pal["wood"]), wall=pal.get("wall0", pal["wall"]), **own), area, KT.seed(plan), get("kitchen"))
    if pal.get("wood0") == kit["wood"]:                   # байшингийн модтой гал тогоо: сонгосон veneer-ийн өнгөөр
        kit["wood"] = pal["wood"]
    if (plan.get("products") or {}).get("front"):         # дэлгүүрээс сонгосон бодит хавтан
        import jarvis_fronts
        kit = jarvis_fronts.kit(plan, kit)
    return kit, kit["front"] if lch(kit["front"])[1] > 0.025 else None, get


def _furn(plan, sc, r):
    """Дэлгүүрээс сонгосон буйдан (байхгүй өрөөнд хоолны сандал)-гийн өнгө: даавуу, хөшиг, өргөлт нь түүнтэй зохицно."""
    have, names = plan.get("products") or {}, {i["name"] for i in sc["items"] if i["room"] == r["idx"]}
    for kind, fn in (("sofa", {"sofa_set"}), ("dchair", {"dining", "round_table"})):
        h = str((have.get(kind) or {}).get("color") or "")[1:]
        if names & fn:
            return {"main": h} if HEX.fullmatch(h) else {}
    return {}


def compose(sc, plan):
    """Сценийн өрөө бүрд room["pal"] (өнгө), room["kelvin"], гал тогоонд room["kit"] өгнө. Зөвхөн айлд; оффис, кофе шоп хэвээр. Тайлбар: [мөр]."""
    if plan.get("purpose") not in HOME:
        w = clean(plan.get("tones")).get("all")           # оффис, бар, дэлгүүр: зөвхөн хэрэглэгчийн өгсөн зохицол, бүх өрөөнд
        if w and mats(w):
            for r in sc["rooms"]:
                r["pal"] = {**r.get("pal", {}), **mats(w), **_cloths(sc["palette"], w)}
        return []
    pal, sd, lines = sc["palette"], KT.seed(plan), []
    kit, anchor, get = base(pal, plan)
    import jarvis_wallpaint as WP
    tags, colors = WP.rooms(plan)
    painted = bool(plan.get("paints")) and bool(WP.main_color(plan))      # зурагт будгийн өнгө нь бичигдсэн: рендер яг тэр өнгөөр
    house = {"wood": pal["wood"], "metal": pal["metal"]}
    cooks = {i["room"] for i in sc["items"] if i["name"] == "kitchen"}
    said = set()
    for r in sc["rooms"]:
        z = r["zone"]
        if r["idx"] in cooks:
            r["kit"] = kit
            tx = textiles(pal, get("kitchen").get("temp"), sd, anchor)
            r["pal"] = {**house, "metal": kit["metal"], "wood": kit["wood"], "top": kit["top"][0], **{k: tx[k] for k in ("fabric", "seat", "accent", "linen", "curtain")}}
            w = {**_furn(plan, sc, r), **get("kitchen")}
            if w.get("main"):
                r["pal"].update({k: textiles(pal, w.get("temp"), sd, anchor, 0, {k: w[k] for k in ("main", "accent") if k in w})[k] for k in ("fabric", "seat", "accent", "curtain")})
            r["pal"].update({k: v for k, v in mats(w).items() if k not in ("top", "wood", "metal")})
            if w.get("wall") and mats(w):
                r["pal"]["wall"] = ["plaster" if pal["wall"][0] == "plaster" else "paint", w["wall"]]
            r["kelvin"] = KELVIN[get("kitchen").get("temp")]             # шүүгээний далд LED нь kit["kelvin"]
            lines.append(f"{r['name']}: {kit['text']}")
        elif z in TEXTILE:
            w = {**_furn(plan, sc, r), **get(z)}
            tx = textiles(pal, w.get("temp"), sd + 101 * r["idx"], anchor, w.get("v", 0), w)
            r["pal"] = {**house, **{k: tx[k] for k in ("fabric", "seat", "accent", "linen", "curtain", "wall") if k in tx}}
            r["pal"].update(mats(w))
            r["kelvin"] = KELVIN[w.get("temp")] if w.get("temp") else 2700 if z == "bedroom" else 3000
            if z in ("bedroom", "living") and (z, tx["text"]) not in said:
                said.add((z, tx["text"]))
                lines.append(f"{r['name']}: {tx['text']}" + (", дулаан гэрэл" if r["kelvin"] <= 2700 else ", сэрүүн гэрэл" if r["kelvin"] > 3200 else ""))
        if painted:
            r.setdefault("pal", {}).pop("wall", None)
            tag = tags.get((sc["level"], r["idx"]))
            if tag and WP.hex_of(colors[tag]):
                r["pal"]["wall"] = ["paint", WP.hex_of(colors[tag])]
            for w in r["walls"]:                                          # ганц ханын өнгө, нойтон өрөөний хавтангаас дээших будаг
                code = WP.tag(tags, sc["level"], r["idx"], w["side"])
                hx = WP.hex_of(colors.get(code) or WP.main_color(plan))
                if hx and (w["wet"] or code != tags.get((sc["level"], r["idx"]), "ХӨ-1")):
                    w["paint"] = ["paint", hx]
    return lines


def _rule(r):
    """Гал тогооны нэг дүрмийн танигдсан хэсэг; нөхцөл нь танигдахгүй бол None."""
    ok = {"front": FRONTS, "top": STONES, "splash": STONES, "metal": METALS, "wood": WOODS}
    if not isinstance(r, dict) or not all(k in ok and isinstance(v, str) and v in ok[k] for k, v in (r.get("if") or {}).items()):
        return None
    out = {"if": dict(r.get("if") or {}), "use": {k: v for k, v in (r.get("use") or {}).items() if k in ok and isinstance(v, str) and v in ok[k]},
           "no": {k: [v for v in vs if isinstance(v, str) and v in ok[k]] for k, vs in (r.get("no") or {}).items() if k in ok and isinstance(vs, (list, tuple))}}
    out = {k: v for k, v in out.items() if v}
    return out if "use" in out or "no" in out else None


def clean(t):
    """plan["tones"]-оос зөвхөн танигдсан утгууд."""
    out = {}
    for z, w in (t.items() if isinstance(t, dict) else ()):
        if z in ("all", *TEXTILE) and isinstance(w, dict):
            q = {}
            if w.get("front") in GROUPS or w.get("front") in FRONTS or HEX.fullmatch(str(w.get("front") or "")):
                q["front"] = w["front"]
            q.update({k: w[k] for k, ok in KEYS.items() if isinstance(w.get(k), str) and (w[k] in ok or exact(k, w[k]))})
            if w.get("skin") == "wood" and HEX.fullmatch(str(q.get("front") or "")):
                q["skin"] = "wood"
            if w.get("cloth") in ("fabric", "leather"):
                q["cloth"] = w["cloth"]
            if isinstance(w.get("glass"), str) and EXACT.fullmatch(w["glass"]) and w["glass"].split(":")[0] in GLASSES:
                q["glass"] = w["glass"]
            q.update({k: w[k].upper() for k in ("main", "accent", "wall") if HEX.fullmatch(str(w.get(k) or ""))})
            if w.get("temp") in ("warm", "cool"):
                q["temp"] = w["temp"]
            if z == "kitchen" and isinstance(w.get("rules"), (list, tuple)):       # хэрэглэгчийн дүрэм: [{"if", "use", "no"}]
                rows = [_rule(r) for r in w["rules"][:40]]
                if any(rows):
                    q["rules"] = [r for r in rows if r]
            if isinstance(w.get("v"), int) and 0 < w["v"] < 1000:
                q["v"] = w["v"]
            if q:
                out[z] = q
    return out


# ---------- Хүсэлт ----------
GROUPS = {"green": ("ногоон", ["ногоон", "nogoon", "nogon"]), "blue": ("хөх", ["хөх", "цэнхэр", "huh!", "hoh!", "tsenher", "tsenkher"]), "white": ("цагаан", ["цагаан", "tsagaan"]),
          "black": ("хар", ["хар!", "хар өнгө", "har!", "бараан", "baraan"]), "grey": ("саарал", ["саарал", "saaral"]), "brown": ("бор", ["бор!", "хүрэн", "bor!", "huren"]),
          "beige": ("шаргал", ["шаргал", "shargal"]), "red": ("улаан", ["улаан", "ulaan"]), "pink": ("ягаан", ["ягаан", "yagaan"]), "wood": ("модон", ["модон", "modon"])}
ROOM_WORDS = {"kitchen": ["гал тогоо", "гал тогоон", "gal togoo", "galtogoo", "kitchen"], "bedroom": ["унтлаг", "untlag", "хүүхдийн өрөө", "huuhdiin oroo", "huuhdiin uruu", "bedroom"],
              "living": ["зочны өрөө", "zochnii oroo", "zochnii uruu", "zochny", "living"], "dining": ["хоолны өрөө", "hoolnii oroo", "hoolnii uruu"], "manager": ["ажлын өрөө", "ajliin oroo", "ajliin uruu"],
              "all": ["бүх өрөө", "buh oroo", "buh uruu", "байшинг бүхэлд", "baishing buheld", "өрөөнүүд", "uruunuud", "oroonuud"]}
ROOM_MN = {"kitchen": "гал тогоо", "bedroom": "унтлагын өрөө", "living": "зочны өрөө", "dining": "хоолны өрөө", "manager": "ажлын өрөө", "all": "бүх өрөө"}
WARM, COOL = ["дулаан", "dulaan"], ["хүйтэн", "сэрүүн", "huiten", "hviten", "khuiten", "seruun", "servvn"]
COLOR = ["өнгө", "өнгөтэй", "өнгийн", "өнгийг", "өнгөөр", "ongo", "ongotoi", "ongoor", "ongiin", "ongiig", "ungiig", "ungu", "ungutei", "unguur", "ungiin", "аяс", "ayas"]
OTHER = ["өөр", "өөрчил", "uurchil", "oorchil", "uur", "oor", "дахин", "dahin", "шинэ", "shine"]
DO = ["болго", "bolgo", "bolog", "рендер", "render", "хий", "hii", "солиоч", "соль", "soli", "сонго", "songo", "санал", "sanal", "зохио", "zohio", "гарга", "garga"]
# Эдгээр нь өөр ажил: ханын будаг, шал, гадна тал, халаалт, план
SKIP = ["зур!", "zur!", "зураад", "zuraad", "байшин!", "baishin!", "давхар", "davhar", "нэмж", "nemj", "хана", "hana", "шал", "shal!", "shalig", "shaliig", "тааз", "taaz", "фасад", "fasad", "гадна", "gadna", "дээвэр", "deever", "халаалт", "halaalt", "радиатор", "radiator", "зуух", "zuuh", "хаалга", "haalga",
        "цонх", "tsonh", "план", "plan", "томруул", "tomruul", "өргөсг", "orgosg", "нээлттэй", "neelttei", "байрлал", "bairlal", "будаг", "budag", "budg", "цаг агаар", "tsag agaar", "байна уу", "baina uu"]


def request(c, has, new=False):
    """{'kitchen': {'front': 'green'}, ...} эсвэл None. "nogoon gal togoo", "untlagiin oroog dulaan ongotoi bolgo", "oor gal togoo sanal bolgo".
    new: шинэ зургийн хүсэлтээс өнгийг нь авах үед үйл үг, хэмжээг шалгахгүй."""
    if not new and (has(SKIP) or not has(DO + COLOR) or any(ch.isdigit() for ch in c)):
        return None
    rooms = [z for z, words in ROOM_WORDS.items() if has(words)]
    temp = "warm" if has(WARM) else "cool" if has(COOL) else None
    if not rooms or new and not (temp and has(COLOR) or "kitchen" in rooms):
        return None
    color = next((g for g, (_, words) in GROUPS.items() if has(words)), None)
    if new:                                               # "nogoon gal togootoi": өнгө нь гал тогооны яг өмнө байвал л ("tsagaan hana" биш)
        m = re.search(r"((?:[^\s,.]+\s+){1,2})(?:гал тогоо|gal ?togoo|kitchen)", c)
        near = m.group(1).split() if m else []
        color = next((g for g, (_, words) in GROUPS.items() if any(t == w[:-1] if w.endswith("!") else t.startswith(w) for t in near for w in words)), None)
    out = {}
    for z in rooms:
        w = {}
        if color and z in ("kitchen", "all"):
            w["front"] = color
        if temp and (new is False or has(COLOR)):
            w["temp"] = temp
        if not w and not new and has(OTHER) and has(COLOR + ["гал тогоо", "gal togoo"]):
            w["v"] = 1
        if w:
            out[z] = w
    return out or None


def merge(old, want):
    """Өмнөх сонголт дээр шинийг нэмнэ. "өөр" гэвэл дараагийн хувилбар руу шилжинэ."""
    out = clean(old)
    for z, w in want.items():
        q = dict(out.get(z, {}))
        if "v" in w:
            if any(exact(k, q.get(k)) for k in ("top", "splash", "metal", "wood")) or q.get("cloth"):      # "өөр" гэвэл хэрэглэгчийн зохицлоос гарч өөрөө зохионо
                q = {k: v for k, v in q.items() if k in ("island", "rules")}
            q["v"] = q.get("v", 0) + 1
        else:
            q.update(w)
            q.pop("v", None)
            if "front" in w and "temp" not in w or "temp" in w and "front" not in w and z != "all":
                q = {k: v for k, v in q.items() if k in w or k == "rules"}                  # шинэ хүсэлт хуучнаа орлоно
        out[z] = q
        if z == "all":
            out = {"all": q}
    return clean(out)


class Store:
    """Өнгөний сонголтыг зурагтай нь холбож data/tones.json-д хадгална: JARVIS дахин асаасан ч мартахгүй."""

    def __init__(self, data_dir):
        self.path = Path(data_dir) / "tones.json"

    def _read(self):
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def get(self, plan):
        return clean(self._read().get(str(KT.seed(plan)))) or clean(plan.get("tones"))

    def put(self, plan, tones):
        d = self._read()
        d.pop(str(KT.seed(plan)), None)
        d[str(KT.seed(plan))] = tones
        self.path.write_text(json.dumps(dict(list(d.items())[-60:]), ensure_ascii=False, indent=1), encoding="utf-8")
