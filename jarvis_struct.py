"""JARVIS: төмөр бетон багана, арматурын зураг (план дээрх багана, огтлол, арматурын хүснэгт).

ЧУХАЛ: JARVIS конструкцийн тооцоо хийхгүй. Хэрэглэгчийн өгсөн хэмжээ, арматурыг л зурна.
Өгөөгүй утгыг "ЖИШЭЭ" гэж тэмдэглэсэн орлуулах утгаар бөглөж, хуудсан дээр конструктор инженер
тооцоолж батлах ёстой гэж бичнэ. Арматурын урт, жинг зурсан арматураас нь тооцно.
"""
import math
import re

COLUMN_WORDS = ["багана", "bagana", "column", "колонн", "арматур", "armatur", "armotur", "төмөр бетон", "tomor beton",
                "төмөрбетон", "tumur beton", "ж/б", "rc!"]

EXAMPLE = {"b": 400, "h": 400, "n": 4, "d": 16, "steel": "A-III", "ds": 8, "s": 200, "stirrup_steel": "A-I",
           "cover": 30, "concrete": "B25", "height": 3000}
NAMES = {"b": "өргөн", "h": "гүн", "n": "үндсэн арматурын тоо", "d": "үндсэн арматурын диаметр",
         "steel": "үндсэн арматурын анги", "ds": "хамутын диаметр", "s": "хамутын алхам",
         "stirrup_steel": "хамутын анги", "cover": "хамгаалах үе", "concrete": "бетоны анги", "height": "баганын өндөр"}
ENGINEER_NOTE = ("АНХААР: Энэ зураг конструкцийн тооцоогүй. Баганын хэмжээ, арматур, бетоны ангийг "
                 "конструктор инженер тооцоолж, баталсны дараа л ашиглана.")
STEEL_DENSITY = 7850.0  # кг/м³


def kg_per_m(d):
    """Арматурын 1 м-ийн жин (кг): π·d²/4 · 7850."""
    return math.pi * (d / 1000.0) ** 2 / 4 * STEEL_DENSITY


def wants_columns(text, has):
    return has(text, COLUMN_WORDS)


def parse(text, storey_mm=None):
    """Командаас баганын өгөгдөл. {'spec': {...}, 'example': [өгөөгүй түлхүүрүүд]}"""
    t = text.lower().replace("×", "x").replace("х", "x").replace("*", "x")
    t = t.replace("ф", "d").replace("ø", "d").replace("⌀", "d")
    spec, given = {}, set()
    # хэмжээ: 400x400 (мм), 40x40 см
    for m in re.finditer(r"(\d{2,4})\s*(мм|mm|см|cm|sm)?\s*x\s*(\d{2,4})\s*(мм|mm|см|cm|sm)?", t):
        a, b = int(m.group(1)), int(m.group(3))
        unit = m.group(2) or m.group(4) or ""
        if unit in ("см", "cm", "sm") and a < 150 and b < 150:
            a, b = a * 10, b * 10
        if 150 <= a <= 1500 and 150 <= b <= 1500:
            spec["b"], spec["h"] = a, b
            given |= {"b", "h"}
            break
    # үндсэн арматур: 8d16
    m = re.search(r"\b(\d{1,2})\s*d\s*(\d{1,2})\b", t)
    if m and 4 <= int(m.group(1)) <= 40 and 10 <= int(m.group(2)) <= 40:
        spec["n"], spec["d"] = int(m.group(1)), int(m.group(2))
        given |= {"n", "d"}
    # хамут: d8/200, d8@200, хамут 8 200, d8 алхам 200
    m = re.search(r"(?:хамут|hamut|хомут|homut|stirrup)\D{0,8}?d?\s*(\d{1,2})\D{1,12}?(\d{2,3})\b", t) or \
        re.search(r"\bd\s*(\d{1,2})\s*(?:@|/|шаг|shag|алхам|alham|ш\.?)\s*(\d{2,3})\b", t)
    if m and 6 <= int(m.group(1)) <= 16 and 50 <= int(m.group(2)) <= 600:
        spec["ds"], spec["s"] = int(m.group(1)), int(m.group(2))
        given |= {"ds", "s"}
    m = re.search(r"(?:хамгаалах|hamgaalah|hamgaalalt|хамгаалалт|cover|защит)\D{0,10}(\d{2})", t)
    if m and 15 <= int(m.group(1)) <= 80:
        spec["cover"] = int(m.group(1))
        given.add("cover")
    m = re.search(r"\b([bв]\s?\d{2}(?:[.,]5)?|c\d{2}/\d{2})\b", t)
    if m:
        spec["concrete"] = m.group(1).upper().replace(" ", "").replace("В", "B")
        given.add("concrete")
    m = re.search(r"\ba[-\s]?(iii|ii|i|240|300|400|500c?)\b", t)
    if m:
        spec["steel"] = "A-" + m.group(1).upper() if m.group(1).startswith("i") else "A" + m.group(1).upper()
        given.add("steel")
    m = re.search(r"(?:өндөр|undur|ondor|height)\D{0,6}(\d+(?:[.,]\d+)?)\s*(m|м|мм|mm)?", t)
    if m:
        v = float(m.group(1).replace(",", "."))
        unit = m.group(2) or ""
        v = v * 1000 if (unit in ("m", "м") or v < 20) else v
        if 1500 <= v <= 12000:
            spec["height"] = int(v)
            given.add("height")
    if "height" not in given and storey_mm:
        spec["height"] = int(storey_mm)
        given.add("height")
    example = [k for k in EXAMPLE if k not in given and k != "stirrup_steel"]
    for k, v in EXAMPLE.items():
        spec.setdefault(k, v)
    return {"spec": spec, "example": example}


def missing_text(example):
    return ", ".join(NAMES[k] for k in example)


# ---------- Арматурын байрлал ----------
def bar_positions(sp):
    """Үндсэн арматурын төвүүд (баганын төвөөс, мм). Булан 4 + үлдсэнийг тал бүрт жигд."""
    b, h, n, d, ds, c = sp["b"], sp["h"], sp["n"], sp["d"], sp["ds"], sp["cover"]
    e = c + ds + d / 2
    x0, x1, y0, y1 = -b / 2 + e, b / 2 - e, -h / 2 + e, h / 2 - e
    extra = max(0, n - 4)
    per = [0, 0, 0, 0]  # доод, дээд, зүүн, баруун
    order = [0, 1, 2, 3] if b >= h else [2, 3, 0, 1]
    for k in range(extra):
        per[order[k % 4]] += 1
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for side, m in enumerate(per):
        for j in range(1, m + 1):
            f = j / (m + 1)
            if side == 0:
                pts.append((x0 + (x1 - x0) * f, y0))
            elif side == 1:
                pts.append((x0 + (x1 - x0) * f, y1))
            elif side == 2:
                pts.append((x0, y0 + (y1 - y0) * f))
            else:
                pts.append((x1, y0 + (y1 - y0) * f))
    return pts


def schedule(sp, count=1):
    """Зурсан арматураас: [(поз, тэмдэглэгээ, урт мм, ширхэг/багана, нийт м, жин кг)] ба нийт жин.
    Үндсэн арматур = баганын өндөр (нийлэлт/анкер ороогүй). Хамут = төв шугамын периметр + 2 дэгээ (2×10d)."""
    b, h, H = sp["b"], sp["h"], sp["height"]
    c, ds, d, s = sp["cover"], sp["ds"], sp["d"], sp["s"]
    main_len = H
    sw, sh = b - 2 * c - ds, h - 2 * c - ds  # хамутын төв шугам
    stir_len = 2 * (sw + sh) + 2 * 10 * ds
    stir_n = int((H - 2 * 50) // s) + 1
    rows = []
    for pos, label, L, n, dia in ((1, f"Ø{d} {sp['steel']}", main_len, sp["n"], d),
                                  (2, f"Ø{ds} {sp['stirrup_steel']}", stir_len, stir_n, ds)):
        total_m = L * n * count / 1000
        rows.append((pos, label, int(round(L)), n, round(total_m, 1), round(total_m * kg_per_m(dia), 1)))
    return rows, round(sum(r[5] for r in rows), 1)


def detail_checks(sp):
    """Зурлагын (геометрийн) шалгалт: тооцоо биш. [(status, нэр, тайлбар)]"""
    out = []
    pts = bar_positions(sp)
    d = sp["d"]
    clear = min((math.dist(p, q) - d for i, p in enumerate(pts) for q in pts[i + 1:]), default=999)
    need = max(25, d)
    out.append(("pass" if clear >= need else "fail", "Арматур хоорондын цэвэр зай",
                f"{clear:.0f} мм (≥ {need} мм)"))
    out.append(("pass" if sp["cover"] >= max(20, d) else "warn", "Хамгаалах үе", f"{sp['cover']} мм"))
    out.append(("pass" if sp["ds"] >= d / 4 else "warn", "Хамутын диаметр ≥ үндсэн/4", f"Ø{sp['ds']} ба Ø{d}"))
    out.append(("pass" if sp["s"] <= 15 * d and sp["s"] <= min(sp["b"], sp["h"]) else "warn",
                "Хамутын алхам ≤ 15d ба багана хэмжээ", f"{sp['s']} мм"))
    out.append(("pass" if sp["n"] >= 4 else "fail", "Үндсэн арматур ≥ 4", f"{sp['n']} ширхэг"))
    return out


def label(sp):
    return f"К-1 {sp['b']}x{sp['h']}, {sp['n']}Ø{sp['d']} {sp['steel']}, Ø{sp['ds']}/{sp['s']}"
