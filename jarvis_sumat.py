"""SketchUp загварт бодит материал онооход туслах: материалын сан, PIL-ээр давтагддаг (seamless) бэлтгэл зураг,
AI-ийн санал (JSON) шалгах, AI-гүй үед нэр/чиглэлээр таах. Enscape SketchUp-ын материалыг шууд уншдаг."""
import json
import math
import random
import re
from pathlib import Path

# kind: (монгол нэр, өнгө RGB, alpha, бэлтгэл зураг, зургийн хэмжээ м)
LIB = {
    "plaster_white": ("Цагаан шавардлага", (232, 228, 220), 1.0, "plaster", 1.5),
    "plaster_beige": ("Шаргал шавардлага", (214, 196, 168), 1.0, "plaster", 1.5),
    "plaster_grey": ("Саарал шавардлага", (160, 160, 156), 1.0, "plaster", 1.5),
    "concrete": ("Бетон", (150, 148, 142), 1.0, "concrete", 2.0),
    "brick_red": ("Улаан тоосго", (150, 70, 50), 1.0, "brick", 1.2),
    "brick_light": ("Цайвар тоосго", (205, 185, 160), 1.0, "brick", 1.2),
    "stone": ("Чулуун өнгөлгөө", (120, 112, 104), 1.0, "stone", 1.6),
    "wood_floor": ("Модон шал", (150, 104, 66), 1.0, "planks", 1.8),
    "wood_cladding": ("Модон өнгөлгөө", (120, 80, 50), 1.0, "planks_v", 1.8),
    "wood_dark": ("Бараан мод (хаалга, тавилга)", (78, 50, 32), 1.0, "grain", 1.0),
    "wood_light": ("Цайвар царс мод (Скандинав)", (205, 172, 128), 1.0, "planks", 1.8),
    "plaster_clay": ("Шавар өнгийн шавардлага", (190, 150, 120), 1.0, "plaster", 1.5),
    "brass": ("Гуулин", (181, 148, 80), 1.0, None, 1.0),
    "tile_floor": ("Шалны хавтан", (200, 196, 188), 1.0, "tiles", 1.2),
    "marble": ("Гантиг", (232, 230, 226), 1.0, "marble", 1.5),
    "roof_dark": ("Бараан төмөр дээвэр", (45, 46, 50), 1.0, "seams", 2.0),
    "roof_red": ("Улаан дээврийн вааран", (140, 55, 40), 1.0, "rooftiles", 1.2),
    "glass": ("Шил", (190, 215, 225), 0.25, None, 1.0),
    "metal_dark": ("Бараан металл (хүрээ)", (40, 40, 44), 1.0, None, 1.0),
    "metal_steel": ("Ган", (170, 172, 176), 1.0, None, 1.0),
    "grass": ("Зүлэг", (70, 110, 45), 1.0, "grass", 2.0),
    "paving": ("Явган замын хавтан", (165, 160, 150), 1.0, "tiles", 1.6),
    "asphalt": ("Асфальт", (55, 55, 58), 1.0, "concrete", 3.0),
    "water": ("Ус", (40, 90, 120), 0.6, None, 1.0),
    "fabric": ("Даавуу (буйдан, хөшиг)", (110, 115, 125), 1.0, "plaster", 0.6),
    "white_paint": ("Цагаан будаг (тааз, дотор хана)", (240, 240, 236), 1.0, None, 1.0),
    "keep": ("Өөрчлөхгүй", None, 1.0, None, 1.0),
}

# Enscape материалын НЭРЭН дэх эдгээр англи үгээр гялбаа, тусгалыг нь тохируулдаг, V-Ray 6 ч мөн адил уншдаг. Хоёуланд нь шалгасан.
KEYWORD = {"glass": "Glass", "metal_dark": "Metal", "metal_steel": "Steel", "brass": "Metal", "water": "Water", "grass": "Short Grass",
           "marble": "Marble", "tile_floor": "Ceramic", "fabric": "Fabric"}

PROMPT = """You assign realistic architectural materials to the parts of a user's SketchUp model so it renders well in
Enscape. You get a JSON list of parts ("units"): each has key, label (the user's material / group / tag name, in any
language), current colour, number of faces, area in m2 and how many faces face up / down / sideways.
Pick ONE kind for each unit from this list:
""" + ", ".join(LIB) + """
Guidance: big sideways areas are walls (plaster or brick or stone or wood_cladding); large upward faces high up or
sloped are roofs; upward faces at ground level are floor, paving, grass; names like glass, window, шил, цонх -> glass;
frame, рам, хүрээ -> metal_dark; door, хаалга -> wood_dark; use "keep" for parts that already have a texture and look
intentional, or that you cannot identify. Follow the user's wish if they describe a style (e.g. modern, wooden, brick).
Return ONLY JSON: {"items": [{"key": "...", "kind": "..."}]}"""

NAME_HINTS = [
    (r"glass|glaz|window|шил|цонх|tsonh|shil", "glass"),
    (r"frame|mullion|рам|хүрээ|hvree|huree", "metal_dark"),
    (r"door|хаалга|haalga", "wood_dark"),
    (r"stair|\bшат\b|\bshat\b", "wood_dark"),
    (r"roof|дээвэр|deever", "roof_dark"),
    (r"brick|тоосго|toosgo", "brick_red"),
    (r"floor|шал|shal", "wood_floor"),
    (r"grass|lawn|зүлэг|zuleg|ground|газар", "grass"),
    (r"water|pool|ус|усан сан", "water"),
    (r"concrete|бетон|beton", "concrete"),
    (r"stone|чулуу|chuluu", "stone"),
    (r"wood|мод|timber", "wood_cladding"),
    (r"metal|steel|төмөр|ган", "metal_steel"),
    (r"ceiling|тааз", "white_paint"),
    (r"wall|хана|hana", "plaster_white"),
]


def guess(unit, mats=None):
    """AI-гүй таамаг: нэрээр, эс бөгөөс гадаргуугийн чиглэлээр. mats: хэв маягийн (хана, шал, мод, онцлох) материал."""
    if unit.get("library"):
        return "keep"           # V-Ray, Enscape-ийн материалыг хэзээ ч дарж бичихгүй
    name = (unit.get("label") or "") + " " + unit.get("key", "")
    for rx, kind in NAME_HINTS:
        if re.search(rx, name, re.I):
            if mats:
                kind = {"plaster_white": mats[0], "wood_floor": mats[1], "wood_cladding": mats[2],
                        "metal_steel": mats[3] if mats[3] in ("metal_steel", "brass") else kind}.get(kind, kind)
            return kind
    if unit.get("textured"):
        return "keep"
    if unit.get("kind") == "material" and unit.get("area_m2", 9) < 0.5:
        return "keep"           # хүний дүрс, жижиг эд анги: танихгүй бол будахгүй
    up, side, down = unit.get("up", 0), unit.get("side", 0), unit.get("down", 0)
    total = max(1, up + side + down)
    if side / total > 0.6:
        return mats[0] if mats else "plaster_white"
    if up / total > 0.6:
        return "paving"
    return "plaster_grey"


def parse_ai(answer, units):
    keys = {u["key"] for u in units if not u.get("library")}
    m = re.search(r"\{.*\}", answer or "", re.S)
    if not m:
        raise ValueError("AI JSON буцаасангүй")
    data = json.loads(m.group(0))
    out = {}
    for it in data.get("items", []):
        if isinstance(it, dict) and it.get("key") in keys and it.get("kind") in LIB:
            out[it["key"]] = it["kind"]
    if not out:
        raise ValueError("AI-ийн санал хоосон")
    return out


def describe(units, mapping):
    lines = []
    for u in units:
        kind = mapping.get(u["key"], "keep")
        if kind == "keep":
            continue
        lines.append(f"• {u['label'][:40]} ({u['area_m2']} м²) → {LIB[kind][0]}")
    return lines


# ---------- давтагддаг бэлтгэл зураг (PIL) ----------
def _noise(img_size, scale, rnd):
    """Давтагддаг утаа шиг шуугиан (0..1) - бага нягтын торыг тойруулан bilinear-аар томруулна."""
    from PIL import Image
    n = max(2, img_size // scale)
    small = Image.new("L", (n, n))
    small.putdata([rnd.randint(0, 255) for _ in range(n * n)])
    tiled = Image.new("L", (n * 3, n * 3))
    for i in range(3):
        for j in range(3):
            tiled.paste(small, (i * n, j * n))
    big = tiled.resize((img_size * 3, img_size * 3), Image.BICUBIC)
    return big.crop((img_size, img_size, img_size * 2, img_size * 2))


def _mix(base, noise, amount):
    from PIL import Image, ImageChops
    r, g, b = base.split()
    out = []
    for ch in (r, g, b):
        out.append(Image.blend(ch, ImageChops.multiply(ch, noise.point(lambda v: 128 + v // 2)), amount))
    return Image.merge("RGB", out)


def make_texture(kind, path, size=512, seed=3):
    from PIL import Image, ImageDraw, ImageFilter
    name, color, _a, pattern, _m = LIB[kind]
    rnd = random.Random(seed + sum(map(ord, kind)))
    img = Image.new("RGB", (size, size), color)
    d = ImageDraw.Draw(img)
    dark = tuple(max(0, int(c * 0.72)) for c in color)
    if pattern in ("plaster", "concrete", "grass", "marble", "stone"):
        img = _mix(img, _noise(size, 8 if pattern != "grass" else 4, rnd), 0.12 if pattern == "plaster" else 0.35)
        img = _mix(img, _noise(size, 64, rnd), 0.45 if pattern in ("concrete", "stone") else 0.08 if pattern == "plaster" else 0.25)
        if pattern == "marble":
            d = ImageDraw.Draw(img)
            for _ in range(6):
                x, y = rnd.randint(0, size), rnd.randint(0, size)
                pts = [(x + k * 30 + rnd.randint(-10, 10), y + k * 22 + rnd.randint(-14, 14)) for k in range(12)]
                for dx in (-size, 0, size):
                    for dy in (-size, 0, size):
                        d.line([(px + dx, py + dy) for px, py in pts], fill=(190, 188, 184), width=2)
            img = img.filter(ImageFilter.GaussianBlur(1))
        if pattern == "stone":
            d = ImageDraw.Draw(img)
            rows = 4
            for r in range(rows):
                y = r * size // rows
                d.line([(0, y), (size, y)], fill=dark, width=4)
                x = rnd.randint(0, size // 3)
                while x < size:
                    d.line([(x, y), (x, y + size // rows)], fill=dark, width=4)
                    x += rnd.randint(size // 5, size // 2)
    elif pattern == "brick":
        rows, cols, mortar = 8, 4, (200, 196, 188)
        img = Image.new("RGB", (size, size), mortar)
        d = ImageDraw.Draw(img)
        bh, bw = size // rows, size // cols
        for r in range(rows):
            off = (bw // 2) if r % 2 else 0
            for c in range(-1, cols + 1):
                x = c * bw + off
                tone = rnd.uniform(0.82, 1.12)
                col = tuple(min(255, int(v * tone)) for v in color)
                d.rectangle([x + 3, r * bh + 3, x + bw - 3, r * bh + bh - 3], fill=col)
        img = _mix(img, _noise(size, 6, rnd), 0.3)
    elif pattern in ("planks", "planks_v", "grain"):
        img = Image.new("RGB", (size, size), color)
        d = ImageDraw.Draw(img)
        boards = 1 if pattern == "grain" else 6
        bw = size // boards
        for b in range(boards):
            tone = rnd.uniform(0.85, 1.12)
            col = tuple(min(255, int(v * tone)) for v in color)
            d.rectangle([b * bw, 0, (b + 1) * bw, size], fill=col)
            for k in range(26):
                x = b * bw + rnd.randint(2, bw - 2)
                ph = rnd.uniform(0, 6.28)
                pts = [(x + 3 * math.sin(ph + y / 40.0), y) for y in range(0, size + 1, 8)]
                d.line(pts, fill=tuple(int(v * 0.8) for v in col), width=1)
            if boards > 1:
                d.line([(b * bw, 0), (b * bw, size)], fill=dark, width=3)
                cut = rnd.randint(0, size)
                d.line([(b * bw, cut), ((b + 1) * bw, cut)], fill=dark, width=2)
        if pattern == "planks":
            img = img.rotate(90)
    elif pattern == "tiles":
        n, grout = 4, (215, 212, 205) if sum(color) < 600 else (170, 168, 162)
        img = Image.new("RGB", (size, size), grout)
        d = ImageDraw.Draw(img)
        s = size // n
        for i in range(n):
            for j in range(n):
                tone = rnd.uniform(0.94, 1.05)
                d.rectangle([i * s + 2, j * s + 2, i * s + s - 2, j * s + s - 2],
                            fill=tuple(min(255, int(v * tone)) for v in color))
        img = _mix(img, _noise(size, 16, rnd), 0.15)
    elif pattern == "seams":
        n = 6
        for i in range(n):
            x = i * size // n
            d.rectangle([x, 0, x + 5, size], fill=tuple(min(255, int(v * 1.5)) for v in color))
        img = _mix(img, _noise(size, 32, rnd), 0.15)
    elif pattern == "rooftiles":
        rows = 8
        img = Image.new("RGB", (size, size), dark)
        d = ImageDraw.Draw(img)
        h = size // rows
        for r in range(rows):
            for c in range(-1, 9):
                x = c * size // 8 + ((size // 16) if r % 2 else 0)
                tone = rnd.uniform(0.85, 1.1)
                d.ellipse([x + 2, r * h - h // 2, x + size // 8 - 2, r * h + h],
                          fill=tuple(min(255, int(v * tone)) for v in color))
    img.save(path)
    return path


def build_items(units, mapping, tex_dir):
    """apply-д өгөх жагсаалт: нэг төрлийн материалыг нэг удаа үүсгэнэ."""
    tex_dir = Path(tex_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for u in units:
        kind = mapping.get(u["key"], "keep")
        if kind == "keep":
            continue
        name, color, alpha, pattern, size_m = LIB[kind]
        tex = None
        if pattern:
            tex = tex_dir / f"jarvis_{kind}.png"
            if not tex.exists():
                make_texture(kind, tex)
        items.append({"key": u["key"], "name": f"{name} ({KEYWORD[kind]})" if kind in KEYWORD else name, "color": list(color), "alpha": alpha,
                      "texture": tex.as_posix() if tex else None, "tex_w_m": size_m, "tex_h_m": size_m})
    return items
