"""JARVIS: дэлгүүр, салон, спагийн гэрэлт самбар: нэрийн хаяг, зурагт гэрэлт хайрцаг, гудамжны хаяг.

brand() нэрийг хүсэлтээс авна ("BELLA" нэртэй бутик), хэлээгүй бол төрлийнхөө ерөнхий нэр. scene() рендерийн сценд мэдээлэл өгч,
posters() гэрэлт хайрцагны зургийг (blender/posters-ийн өөрийн рендер + бичвэр) гаргана. 3D хэлбэр нь blender/jarvis_shopsign3d.py-д.
"""
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parent / "blender" / "posters"
NAMES = {"boutique": "BOUTIQUE", "petshop": "PET SHOP", "cosmetics": "BEAUTY", "salon": "HAIR SALON", "beauty": "BEAUTY SALON", "massage": "MASSAGE", "spa": "SPA"}
# төрөл: [(зураг, гарчиг, дэд бичвэр, бичвэрийн өнгө)]
POSTERS = {
    "boutique": (("coat", "ШИНЭ\nЦУГЛУУЛГА", "Намар · Өвөл", "#2B2622"), ("dress", "ЗӨӨЛӨН\nХЭЛБЭР", "Шинэ загварууд ирлээ", "#FFF6EC"), ("blazer", "ӨДӨР БҮРИЙН\nСОНГОДОГ", "Ноосон пиджак", "#F4EEE4")),
    "cosmetics": (("care", "АРЬСНЫ\nАРЧИЛГАА", "Байгалийн найрлага", "#3A2C26"), ("care2", "ӨДӨР БҮРИЙН\nГЭРЭЛТЭЛТ", "Шинэ бүтээгдэхүүн", "#FFF6EC")),
    "salon": (("care2", "ҮСНИЙ\nАРЧИЛГАА", "Мэргэжлийн бүтээгдэхүүн", "#FFF6EC"), ("care", "ШИНЭ\nТӨРХ", "Засалт · Будаг · Арчилгаа", "#3A2C26")),
    "beauty": (("care", "ГОО ЗАСАЛ", "Арьс · Хумс · Нүүр", "#3A2C26"), ("care2", "ГЭРЭЛТЭХ\nАРЬС", "Нүүрний арчилгаа", "#FFF6EC")),
    "massage": (("calm", "ТАЙВШРАЛ", "Тосон иллэг · Халуун чулуу", "#F6EEE2"),),
    "spa": (("calm", "АМАР\nАМГАЛАН", "Саун · Жакузи · Массаж", "#F6EEE2"),),
    "petshop": (("pet", "НАЙЗДАА\nХАЙРТАЙ", "Тэжээл · Тоглоом · Арчилгаа", "#3A2C26"),),
}
WORDS = ["хаяг", "hayag", "haygiin", "haygiig", "самбар", "sambar", "витрин", "vitrin", "гудамж", "gudamj"]
_Q = re.compile(r"[\"“”«»„']\s*([^\"“”«»„'\n]{2,24}?)\s*[\"“”«»„']")
_SAID = re.compile(r"(?<![\w])([\w&.\-]{2,20}(?:\s+[\w&.\-]{2,14})?)\s+(?:гэсэн\s+нэртэй|гэдэг\s+нэртэй|gesen\s+nertei|gedeg\s+nertei|нэртэй|nertei|nertey|гэдэг|gedeg)(?![\w])", re.I)
_SKIP = re.compile(r"\d|^(?:дэлгүүр|delguur|бутик|butik|салон|salon|спа|spa|шинэ|shine|нэг|neg|гэдэг|гэсэн|gedeg|gesen|нэр|ner|миний|minii|манай|manai|м|m)$", re.I)
_LAT = re.compile(r"^(?:https?|autocad|sketchup|blender|word|excel)", re.I)


def brand(text):
    """Хүсэлтэд хэлсэн дэлгүүрийн нэр (том үсгээр) эсвэл ""."""
    t = " ".join((text or "").split())
    m = _Q.search(t)
    got = m.group(1) if m and re.search(r"[^\W\d_]", m.group(1)) else ""
    if not got:
        m = _SAID.search(t)
        words = [w for w in (m.group(1).split() if m else []) if not _SKIP.search(w)]
        got = " ".join(words)
    if not got or _LAT.match(got) or len(got) > 24:
        return ""
    return got.upper()


def name_of(plan):
    return str(plan.get("brand") or NAMES.get(plan.get("purpose"), "SHOP"))[:24]


FONTS = {"thin": ("segoeuisl.ttf", "bahnschrift.ttf", "arial.ttf", "Inter-Light.otf", "DejaVuSans.ttf"),
         "bold": ("seguisb.ttf", "segoeuib.ttf", "arialbd.ttf", "Inter-SemiBold.otf", "DejaVuSans-Bold.ttf")}


def font_file(kind="bold"):
    """Кирилл үсэгтэй системийн фонтын зам эсвэл None."""
    for f in FONTS[kind]:
        try:
            return ImageFont.truetype(f, 20).path
        except OSError:
            continue
    return None


def _font(kind, size):
    p = font_file(kind)
    return ImageFont.truetype(p, size) if p else ImageFont.load_default()


def _fit(kind, text, width, size):
    """Өргөнд багтах фонт."""
    f = _font(kind, size)
    w = max(f.getlength(s) for s in text.split("\n"))
    return f if w <= width else _font(kind, max(12, int(size * width / w)))


def poster(art, title, sub, color, name):
    """Босоо гэрэлт хайрцагны зураг (1000x2160 мм-ийн харьцаа)."""
    im = Image.open(ART / f"{art}.jpg").convert("RGB")
    W, H = im.size
    d = ImageDraw.Draw(im)
    pad = int(W * 0.09)
    f = _fit("thin", title, W - 2 * pad, int(W * 0.13))
    d.multiline_text((pad, int(H * 0.04)), title, font=f, fill=color, spacing=int(W * 0.02))
    box = d.multiline_textbbox((pad, int(H * 0.04)), title, font=f, spacing=int(W * 0.02))
    d.line((pad, box[3] + W * 0.05, pad + W * 0.12, box[3] + W * 0.05), fill=color, width=max(2, W // 220))
    d.text((pad, box[3] + W * 0.075), sub, font=_fit("thin", sub, W - 2 * pad, int(W * 0.052)), fill=color)
    b = _fit("bold", name, W - 2 * pad, int(W * 0.075))
    d.text((pad, H - pad), name, font=b, fill=color, anchor="ls")
    return im


def posters(sc, folder):
    """Сценд хэрэгтэй гэрэлт хайрцагны зургууд: {"poster0": зам}. Зураг байхгүй бол хоосон (хайрцаг нь цагаан гэрэлтэй үлдэнэ)."""
    out = {}
    if not sc.get("sign"):
        return out
    for i, (art, title, sub, color) in enumerate(POSTERS.get(sc.get("shop"), ())):
        try:
            p = Path(folder) / f"screen_poster{i}.png"
            poster(art, title, sub, color, sc["sign"]["name"]).save(p)
            out[f"poster{i}"] = str(p)
        except OSError:
            continue
    return out


def street_side(sc):
    """Гудамжны тал: үйлчилгээний заалны цонх, гадна хаалга хамгийн ихтэй тал. Байхгүй бол None."""
    n = {}
    for q, k in [(w, 1.0) for w in sc["windows"]] + [(d, 1.5) for d in sc["doors"] if d.get("ext")]:
        b = q["box"]
        ax = q["side"] in ("front", "back")
        cx, cy = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2
        hall = any(r["kind"] == "dining" and r["rect"][0] - 0.8 < cx < r["rect"][2] + 0.8 and r["rect"][1] - 0.8 < cy < r["rect"][3] + 0.8 for r in sc["rooms"])
        n[q["side"]] = n.get(q["side"], 0) + k * ((b[3] - b[0]) if ax else (b[4] - b[1])) * (3 if hall else 1)
    return max(n, key=n.get) if n else None


def scene(plan, sc):
    """Рендерийн сценд өгөх мэдээлэл. Хаяг нь гудамж талтай, нэг давхрын дэлгүүр, салонд."""
    side = street_side(sc)
    return {"name": name_of(plan), "font": font_file("bold"), "side": side} if sc.get("shop") else None


def street_view(sc):
    """Гудамжнаас, оройн бүрэнхийд харсан зураг эсвэл None."""
    import math
    s = sc.get("sign") or {}
    if not s.get("side") or sc.get("level"):
        return None
    W, D = sc["size"]
    L = W if s["side"] in ("front", "back") else D
    hall = next((r for r in sc["rooms"] if r["kind"] == "dining"), sc["rooms"][0])
    fov = math.radians(68)
    far = max(5.5, min(L, 16.0) / 2 / math.tan(fov / 2) * 1.04)
    a, b = L * 0.5 - min(L, 16) * 0.14, L * 0.5                  # бага зэрэг хажуугаас
    at = {"front": lambda u, v: (u, -v), "back": lambda u, v: (W - u, D + v), "left": lambda u, v: (-v, D - u), "right": lambda u, v: (W + v, u)}[s["side"]]
    p, q = at(a, far), at(b, 0)
    return {"room": hall["idx"], "name": "Гудамжны хаяг", "view": 8, "rank": 8, "pos": [round(p[0], 3), round(p[1], 3), 1.5],
            "yaw": round(math.atan2(q[1] - p[1], q[0] - p[0]), 4), "fov": round(fov, 4), "street": True}
