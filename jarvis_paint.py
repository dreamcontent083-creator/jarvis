"""Paint дээр зураг зурах: AI зөвхөн ХЭЛБЭР, ӨНГӨ-ийг JSON өгөгдлөөр өгнө (код биш), JARVIS шалгаад PNG болгон
зурж, ШИНЭ файл болгон хадгалаад Paint-д нээнэ. Paint-д нээлттэй байгаа (хадгалаагүй) зурагт хүрэхгүй."""
import json
import os
import re
import subprocess
import time
from pathlib import Path

W, H = 1200, 800
MAX_SHAPES = 250

PROMPT = (
    "You are a friendly illustrator. Draw what the user asks as a simple, colourful flat picture made of basic shapes "
    f"on a {W}x{H} canvas (x to the right, y down). If the request is vague, such as 'a children's picture', draw a "
    "cheerful scene for children (sun, house, tree, grass, a child, flowers). Make it look good: big shapes first "
    "(sky, ground), then objects, then small details; use soft, pleasant colours; give people and animals simple "
    "faces. Reply with ONLY JSON:\n"
    '{"title": "short Mongolian title", "background": "#cfe9ff", "shapes": [\n'
    ' {"type": "rect", "x": 0, "y": 500, "w": 1200, "h": 300, "fill": "#7cc46b", "radius": 0},\n'
    ' {"type": "ellipse", "x": 100, "y": 80, "w": 120, "h": 120, "fill": "#ffd23f", "outline": "#e0a800", "width": 4},\n'
    ' {"type": "polygon", "points": [[300,300],[420,200],[540,300]], "fill": "#d9534f"},\n'
    ' {"type": "line", "points": [[0,0],[50,50]], "color": "#333333", "width": 6},\n'
    ' {"type": "arc", "x": 0, "y": 0, "w": 40, "h": 20, "start": 0, "end": 180, "color": "#333333", "width": 4},\n'
    ' {"type": "text", "x": 600, "y": 40, "text": "...", "size": 48, "color": "#333333", "anchor": "center"}\n'
    f"]}}\nAt most {MAX_SHAPES} shapes. Colours as #rrggbb. Text only if the user asks for words; Mongolian text in "
    "Cyrillic. No code, only JSON."
)

PAINT_WORDS = ["paint", "пэйнт", "пейнт", "мспэйнт", "mspaint"]
DRAW_WORDS = ["зур", "zur", "draw", "зураад", "zuraad", "зурж", "zurj", "зураач", "zuraach"]


def _num(v, lo=-2000, hi=4000, default=0):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return default


def _isnum(v):
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def _color(v, default=None):
    if not v:
        return default
    try:
        from PIL import ImageColor
        return ImageColor.getrgb(str(v).strip())
    except (ValueError, ImportError):
        return default


def _points(v):
    pts = []
    for p in (v or [])[:200]:
        if isinstance(p, (list, tuple)) and len(p) == 2:
            pts.append((_num(p[0]), _num(p[1])))
    return pts


def parse(answer):
    """AI-ийн хариунаас шалгагдсан зураг. Буруу хэлбэрүүдийг алгасна."""
    m = re.search(r"\{.*\}", answer or "", re.S)
    if not m:
        raise ValueError("AI-ийн хариунд зургийн өгөгдөл алга.")
    data = json.loads(m.group(0))
    out = {"title": str(data.get("title") or "Зураг")[:60], "background": _color(data.get("background"), (255, 255, 255)),
           "shapes": []}
    for s in (data.get("shapes") or [])[:MAX_SHAPES]:
        if not isinstance(s, dict):
            continue
        t = s.get("type")
        width = int(_num(s.get("width", 3), 0, 60, 3))
        if t in ("rect", "ellipse", "circle", "arc"):
            if t == "circle":
                r = _num(s.get("r", 20), 1, 2000, 20)
                x, y, w, h = _num(s.get("cx")) - r, _num(s.get("cy")) - r, 2 * r, 2 * r
                t = "ellipse"
            else:
                if not all(_isnum(s.get(k)) for k in ("x", "y", "w", "h")):
                    continue
                x, y = _num(s.get("x")), _num(s.get("y"))
                w, h = _num(s.get("w", 10), 1, 4000, 10), _num(s.get("h", 10), 1, 4000, 10)
            item = {"type": t, "box": (x, y, x + w, y + h), "fill": _color(s.get("fill")),
                    "outline": _color(s.get("outline") or (s.get("color") if t == "arc" else None)), "width": width,
                    "radius": _num(s.get("radius", 0), 0, 500, 0), "start": _num(s.get("start", 0), -360, 720),
                    "end": _num(s.get("end", 180), -360, 720)}
            if t == "arc" and item["outline"] is None:
                item["outline"] = (40, 40, 40)
            if item["fill"] is None and item["outline"] is None:
                item["fill"] = (120, 120, 120)
            out["shapes"].append(item)
        elif t in ("polygon", "line"):
            pts = _points(s.get("points"))
            if len(pts) < 2 or (t == "polygon" and len(pts) < 3):
                continue
            out["shapes"].append({"type": t, "points": pts, "fill": _color(s.get("fill")),
                                  "outline": _color(s.get("outline")), "color": _color(s.get("color"), (40, 40, 40)),
                                  "width": width})
        elif t == "text" and str(s.get("text", "")).strip():
            out["shapes"].append({"type": "text", "x": _num(s.get("x")), "y": _num(s.get("y")),
                                  "text": str(s["text"])[:80], "size": int(_num(s.get("size", 40), 8, 200, 40)),
                                  "color": _color(s.get("color"), (40, 40, 40)),
                                  "anchor": "center" if s.get("anchor") == "center" else "left"})
    if not out["shapes"]:
        raise ValueError("AI зурах хэлбэр өгсөнгүй.")
    return out


def _font(size):
    from PIL import ImageFont
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render(pic, path, scale=2):
    """2 дахин томоор зураад багасгана (ирмэг гөлгөр)."""
    from PIL import Image, ImageDraw
    k = scale
    img = Image.new("RGB", (W * k, H * k), pic["background"])
    d = ImageDraw.Draw(img)
    sc = lambda pts: [(x * k, y * k) for x, y in pts]
    for s in pic["shapes"]:
        t = s["type"]
        if t in ("rect", "ellipse", "arc"):
            box = [v * k for v in s["box"]]
            if box[2] <= box[0] or box[3] <= box[1]:
                continue
            w = s["width"] * k if s["outline"] else 0
            if t == "rect":
                if s["radius"]:
                    d.rounded_rectangle(box, radius=s["radius"] * k, fill=s["fill"], outline=s["outline"], width=w)
                else:
                    d.rectangle(box, fill=s["fill"], outline=s["outline"], width=w)
            elif t == "ellipse":
                d.ellipse(box, fill=s["fill"], outline=s["outline"], width=w)
            else:
                d.arc(box, s["start"], s["end"], fill=s["outline"], width=max(1, s["width"] * k))
        elif t == "polygon":
            d.polygon(sc(s["points"]), fill=s["fill"] or s["color"], outline=s["outline"])
            if s["outline"] and s["width"] > 1:
                pts = sc(s["points"])
                d.line(pts + [pts[0]], fill=s["outline"], width=s["width"] * k, joint="curve")
        elif t == "line":
            d.line(sc(s["points"]), fill=s["color"], width=max(1, s["width"] * k), joint="curve")
        elif t == "text":
            f = _font(s["size"] * k)
            d.text((s["x"] * k, s["y"] * k), s["text"], fill=s["color"], font=f,
                   anchor="mm" if s["anchor"] == "center" else "la")
    img = img.resize((W, H), Image.LANCZOS)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


def new_path(title):
    folder = Path.home() / "Pictures" / "JARVIS"
    safe = re.sub(r"[^\w\- ]+", "", title, flags=re.U).strip()[:40] or "zurag"
    p = folder / f"{safe}_{time.strftime('%Y%m%d_%H%M%S')}.png"
    n = 2
    while p.exists():
        p = p.with_name(f"{safe}_{time.strftime('%Y%m%d_%H%M%S')}_{n}.png")
        n += 1
    return p


def open_in_paint(path):
    """Шинэ Paint цонхонд нээнэ (нээлттэй байгаа зурагт хүрэхгүй)."""
    if os.name == "nt":
        subprocess.Popen(["mspaint.exe", str(path)])
    else:
        print("would open in Paint:", path)
