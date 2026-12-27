"""JARVIS: рендер дэх компьютер, зурагт, кассын дэлгэцийн зураг (PIL). Дэлгэц хоосон биш, ажиллаж байгаа мэт харагдана.

"cad" дэлгэц дээр хэрэглэгчийн өөрийнх нь план гарна. Гаднын програмын лого, зураг ашиглахгүй.
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import jarvis_shopsign

W, H = 1600, 900


def _font(size, bold=False):
    for f in ("segoeuib.ttf" if bold else "segoeui.ttf", "arialbd.ttf" if bold else "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _new(bg):
    im = Image.new("RGB", (W, H), bg)
    return im, ImageDraw.Draw(im)


def _bar(d, title, bg, fg):
    d.rectangle((0, 0, W, 34), fill=bg)
    d.text((14, 6), title, font=_font(17), fill=fg)
    for i, c in enumerate(("#7a7f87", "#7a7f87", "#c4554d")):
        d.ellipse((W - 90 + i * 28, 11, W - 78 + i * 28, 23), fill=c)
    d.rectangle((0, H - 40, W, H), fill="#15181d")                    # доод самбар
    for i, c in enumerate(("#4d8fd6", "#e0a83c", "#53a977", "#b9626b", "#8a7cc4", "#d9dde2")):
        d.rounded_rectangle((W / 2 - 120 + i * 40, H - 33, W / 2 - 94 + i * 40, H - 7), 6, fill=c)


def cad(sc):
    im, d = _new("#20262e")
    d.rectangle((0, 34, W, 120), fill="#343b45")
    rnd = random.Random(1)
    for i in range(26):
        x = 16 + i * 58
        c = rnd.choice(("#8fb7e0", "#d8dce1", "#e3b45c", "#9ad0a4"))
        if i % 3:
            d.rectangle((x, 48, x + 24, 72), outline=c, width=3)
        else:
            d.line((x, 72, x + 26, 48), fill=c, width=4)
        d.line((x, 86, x + 30, 86), fill="#8b939e", width=3)
    d.rectangle((0, 120, 210, H - 40), fill="#2a313a")
    for i in range(17):
        d.rectangle((16, 142 + i * 40, 30, 156 + i * 40), fill=("#ff5c5c", "#ffd84d", "#5ce07a", "#53d8e8", "#6f8cff", "#e06fe0", "#e8e8e8")[i % 7])
        d.line((42, 149 + i * 40, 110 + (i * 37) % 80, 149 + i * 40), fill="#a9b1bb", width=5)
    w, h = sc["size"]
    k = min((W - 210 - 260) / w, (H - 160 - 230) / h)
    ox, oy = 210 + (W - 210 - w * k) / 2, 120 + (H - 160 - h * k) / 2
    P = lambda x, y: (ox + x * k, oy + (h - y) * k)

    def rect(b, **kw):
        (x0, y0), (x1, y1) = P(b[0], b[1]), P(b[2], b[3])
        if x1 - x0 >= 1 and y0 - y1 >= 1:
            d.rectangle((x0, y1, x1, y0), **kw)
    for i in range(0, W, 40):
        d.line((210 + i, 120, 210 + i, H - 40), fill="#262d36")
        d.line((210, 120 + i, W, 120 + i), fill="#262d36")
    for it in sc["items"]:
        rect(it["box"], outline="#53d8e8", width=2)
    for t in sc["things"]:
        if t[0] in ("chair", "stool"):
            x, y = P(t[1], t[2])
            d.ellipse((x - 0.22 * k, y - 0.22 * k, x + 0.22 * k, y + 0.22 * k), outline="#e06fe0", width=2)
        else:
            rect(t[1:5], outline="#5ce07a", width=2)
    for b in sc["walls"]:
        rect((b[0], b[1], b[3], b[4]), fill="#f2f2f2")
    for o in sc["windows"]:
        b = o["box"]
        rect((b[0], b[1], b[3], b[4]), fill="#6f8cff")
    f = _font(20)
    for r in sc["rooms"]:
        x, y = P((r["rect"][0] + r["rect"][2]) / 2, (r["rect"][1] + r["rect"][3]) / 2)
        if (r["rect"][2] - r["rect"][0]) * k > 110:
            d.text((x, y), f"{r['area']:.1f} м²", font=f, fill="#ffd84d", anchor="mm")
    for off, a, b, txt in ((-46, P(0, 0), P(w, 0), f"{w * 1000:.0f}"),):
        d.line((a[0], a[1] - off, b[0], b[1] - off), fill="#ff5c5c", width=2)
        d.text(((a[0] + b[0]) / 2, a[1] - off - 14), txt, font=f, fill="#ff5c5c", anchor="mm")
    _bar(d, "JARVIS  план", "#1b2027", "#cfd5dc")
    return im


def table(sc):
    im, d = _new("#ffffff")
    d.rectangle((0, 34, W, 110), fill="#e9efe9")
    for i in range(22):
        d.rounded_rectangle((18 + i * 62, 50, 58 + i * 62, 92), 5, outline="#8fa596", width=2)
    rnd, f = random.Random(5), _font(17)
    xs = [0, 60, 420, 600, 780, 960, 1160, 1360, W]
    for j in range(24):
        y = 110 + j * 32
        if j == 0:
            d.rectangle((0, y, W, y + 32), fill="#2f7d57")
        elif j % 2 == 0:
            d.rectangle((0, y, W, y + 32), fill="#f3f8f4")
        for i, x in enumerate(xs[:-1]):
            if j and i == 1:
                d.line((x + 12, y + 16, x + 12 + rnd.randint(120, 310), y + 16), fill="#59636b", width=6)
            elif j and i == 0:
                d.text((x + 20, y + 5), str(j), font=f, fill="#6b757d")
            elif j:
                d.text((xs[i + 1] - 14, y + 5), f"{rnd.randint(12, 980)},{rnd.randint(100, 999)}", font=f, fill="#38424a", anchor="ra")
            else:
                d.line((x + 12, y + 16, x + 12 + min(100, xs[i + 1] - x - 24), y + 16), fill="#dff0e6", width=6)
        d.line((0, y, W, y), fill="#d5ddd7")
    for x in xs[1:-1]:
        d.line((x, 110, x, H - 40), fill="#d5ddd7")
    _bar(d, "Төсөв", "#245e42", "#e8f3ec")
    return im


def chart(sc):
    im, d = _new("#f4f5f7")
    d.rectangle((0, 34, 230, H), fill="#22304a")
    for i in range(9):
        d.rounded_rectangle((26, 80 + i * 58, 46, 100 + i * 58), 4, fill="#7f93b8")
        d.line((62, 90 + i * 58, 110 + (i * 53) % 90, 90 + i * 58), fill="#c5d0e4", width=6)
    for i, c in enumerate(("#3c7de0", "#37a873", "#e29a3b", "#c95a68")):
        x = 262 + i * 330
        d.rounded_rectangle((x, 66, x + 300, 190), 14, fill="#ffffff")
        d.line((x + 22, 96, x + 140, 96), fill="#aab2bf", width=7)
        d.text((x + 22, 112), f"{(i * 37 + 41) % 97},{(i * 271 + 114) % 900 + 100}", font=_font(44, True), fill=c)
    d.rounded_rectangle((262, 216, 1190, 830), 14, fill="#ffffff")
    d.rounded_rectangle((1220, 216, 1552, 830), 14, fill="#ffffff")
    for i in range(6):
        d.line((300, 300 + i * 92, 1150, 300 + i * 92), fill="#e5e8ee", width=2)
    for i in range(12):
        v = 150 + 130 * math.sin(i * 0.7) + 14 * i
        d.rounded_rectangle((318 + i * 70, 760 - v, 354 + i * 70, 760), 5, fill="#3c7de0" if i % 4 != 3 else "#8fb4f0")
    pts = [(336 + i * 70, 520 - 90 * math.sin(i * 0.55 + 1) - 8 * i) for i in range(12)]
    d.line(pts, fill="#e29a3b", width=6, joint="curve")
    a = -90
    for share, c in ((0.42, "#3c7de0"), (0.27, "#37a873"), (0.19, "#e29a3b"), (0.12, "#c95a68")):
        d.pieslice((1266, 280, 1506, 520), a, a + 360 * share, fill=c)
        a += 360 * share
    d.ellipse((1326, 340, 1446, 460), fill="#ffffff")
    for i in range(5):
        d.line((1256, 590 + i * 44, 1400 + (i * 47) % 110, 590 + i * 44), fill="#b9c1cd", width=8)
    _bar(d, "Тайлан", "#1a2539", "#d9e1ef")
    return im


def design(sc):
    """Амралтын дэлгэц: зөөлөн өнгийн долгион (хэв маягийн өнгөөр)."""
    P = sc["palette"]
    hx = lambda c: tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    a, b, c = hx(P["seat"]), hx(P["fabric"]), hx(P["wood"])
    im = Image.new("RGB", (W // 4, H // 4))
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            u, v = x / im.width, y / im.height
            t = 0.5 + 0.5 * math.sin(4 * u + 3 * math.sin(2.4 * v + u) + 1)
            q = 0.5 + 0.5 * math.sin(5 * v - 3 * u)
            px[x, y] = tuple(int((a[i] * (1 - t) + b[i] * t) * (1 - 0.45 * q) + c[i] * 0.45 * q) for i in range(3))
    im = im.resize((W, H), Image.BICUBIC)
    d = ImageDraw.Draw(im)
    d.text((W / 2, H * 0.36), "10:10", font=_font(150, True), fill="#ffffff", anchor="mm")
    return im


def menu(sc):
    im, d = _new("#1d1a17")
    d.text((W / 2, 90), "КОФЕ", font=_font(70, True), fill="#efe3cf", anchor="mm")
    d.line((W / 2 - 90, 145, W / 2 + 90, 145), fill="#c79a5b", width=4)
    cols = (("Эспрессо", "Американо", "Капучино", "Латте", "Флэт уайт", "Мокко"), ("Ногоон цай", "Сүүтэй цай", "Какао", "Лимонад", "Смүүти", "Мөстэй латте"),
            ("Круассан", "Чизкейк", "Лууван бялуу", "Сэндвич", "Брауни", "Печень"))
    for i, col in enumerate(cols):
        x = 150 + i * 470
        d.text((x, 200), ("Кофе", "Ундаа", "Амттан")[i], font=_font(44, True), fill="#c79a5b")
        for j, t in enumerate(col):
            d.text((x, 290 + j * 88), t, font=_font(38), fill="#e9e2d6")
            d.line((x, 345 + j * 88, x + 370, 345 + j * 88), fill="#3a342d", width=2)
    return im


def pos(sc):
    im, d = _new("#eceef1")
    d.rectangle((0, 0, 520, H), fill="#ffffff")
    for i in range(6):
        d.line((40, 90 + i * 80, 260 + (i * 61) % 120, 90 + i * 80), fill="#6b7480", width=12)
        d.line((420, 90 + i * 80, 480, 90 + i * 80), fill="#aab2bc", width=12)
    d.rounded_rectangle((40, 760, 480, 850), 14, fill="#2f9e68")
    for i in range(20):
        x, y = 550 + i % 5 * 208, 40 + i // 5 * 214
        d.rounded_rectangle((x, y, x + 190, y + 194), 16, fill=("#c98f5b", "#7d9b76", "#d8b25c", "#8c6b52", "#b8655a")[(i * 7 + i // 5) % 5])
        d.line((x + 24, y + 160, x + 130, y + 160), fill="#ffffff", width=9)
    return im


def keys(sc):
    """Зөөврийн компьютерын гарын хэсэг."""
    im, d = _new("#c6c8ca")
    d.rounded_rectangle((90, 60, 1510, 520), 18, fill="#b4b6b9")
    y = 72
    for row, h in ((15, 48), (14, 74), (14, 74), (13, 74), (12, 74)):
        w = 1396 / row
        for i in range(row):
            d.rounded_rectangle((104 + i * w, y, 104 + (i + 1) * w - 9, y + h - 9), 8, fill="#1d1e20")
        y += h
    for a, b in ((104, 390), (398, 1080), (1088, 1490)):
        d.rounded_rectangle((a, y, b, y + 66), 8, fill="#1d1e20")
    d.rounded_rectangle((530, 580, 1070, 860), 18, fill="#bbbdc0", outline="#a6a8ab", width=3)
    return im


ALL = {"cad": cad, "table": table, "chart": chart, "design": design, "menu": menu, "pos": pos, "keys": keys}


def make(sc, folder):
    """Бүх дэлгэцийн зургийг хадгална: {нэр: зам}."""
    out = {}
    for k, f in ALL.items():
        p = Path(folder) / f"screen_{k}.png"
        f(sc).save(p)
        out[k] = str(p)
    out.update(jarvis_shopsign.posters(sc, folder))                     # дэлгүүрийн гэрэлт хайрцагны зураг
    return out
