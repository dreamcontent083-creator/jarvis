"""JARVIS: олон давхар барилгын хөтчөөр эргүүлж үздэг 3D загвар. "9 davhar 15x45 shavar fasadtai tagttai oron suuts web 3d hii".

Хэмжээ, давхар, орц, фасад, тагтаа тушаалаас уншиж нэг HTML файл бичнэ. Төлөвлөлтийг хуудас өөрөө байрлуулдаг (web/tower.js) тул Blender, интернэт хэрэггүй.
"""
import html
import json
import re
from pathlib import Path

import jarvis_web3d

WEB = Path(__file__).resolve().parent / "web"
NUM = r"(\d{1,3}(?:[.,]\d+)?)"
SIZE = re.compile(NUM + r"\s*(?:м|m|metr|метр)?\s*[*xх×]\s*" + NUM)
FLOORS = re.compile(r"(?<![\d.,x×*])(\d{1,3})\s*-?\s*(?:давхар|давхр|davhar|davhr|davxar|dawhar|dabhar|этаж|etaj)")
ENTS = re.compile(r"(?<![\d.,])(\d{1,2})\s*-?\s*(?:орц|орцтой|orts|ortz|podyezd|подъезд)")
STOREY = re.compile(r"(?:давхрын|давхарын|davhriin|davhariin|tavtsnii)\s*(?:өндөр|undur|ondor)\w*\s*" + NUM)
BUILDING = ["барилг", "barilg", "орон сууц", "oron suuts", "oron suuc", "oron suutz", "apartment", "оффис", "ofis", "office", "өндөр барилга", "байр", "bair", "байшин", "baishin", "цамхаг", "tsamhag"]
OFFICE = ["оффис", "ofis", "office", "албан", "alban", "бизнес төв", "biznes tuv", "biznes tov"]
FACADES = [("glass", ["шилэн", "шил ", "shilen", "shil ", "glass", "витраж", "vitraj"]), ("brick", ["тоосго", "toosgo", "tuusgu", "brick"]),
           ("plaster", ["шавар", "шавард", "shavar", "shavard", "штукатур", "plaster", "будсан", "budsan", "dulaalg", "дулаалг"])]
NO_BALCONY = re.compile(r"(?:тагт|tagt|балкон|balkon|balcon)\s*-?\s*(?:гүй|гуй|gui|güi)")
BALCONY = ["тагт", "tagt", "балкон", "balkon", "balcon"]
NO_SHOPS = re.compile(r"(?:үйлчилгээ|uilchilgee|дэлгүүр|delguur)\s*-?\s*(?:гүй|гуй|gui|güi)")
OTHER_APP = ["autocad", "автокад", "автокэд", "autokad", "sketchup", "скетчап", "blender", "блендер", "photoshop", "фотошоп", "dwg", "dxf", "render", "рендер", "зураг ав", "төсөв", "tusuv", "tosov"]
COLOURS = [(("цагаан", "tsagaan", "cagaan", "white"), 0xF1EFE9, 0xB7A68E), (("хар саарал", "har saaral", "бараан саарал", "baraan saaral"), 0x6B6F71, 0xC9B79A), (("саарал", "saaral", "grey", "gray"), 0xB9BBB9, 0x6F6A62),
            (("шаргал", "shargal", "шар ", "shar ", "beige", "бэж"), 0xE3CFA6, 0x9B7B52), (("бор ", "bor ", "хүрэн", "huren"), 0x8E6A50, 0xE2D8C8), (("улаан", "ulaan"), 0x9C4A38, 0xDDD3C3), (("ногоон", "nogoon"), 0x9DAF8F, 0xE9E5DA),
            (("цэнхэр", "tsenher", "хөх", "huh "), 0x9FB6C4, 0xEFECE4)]
FACADE_MN = {"glass": "шилэн", "plaster": "шавардлагатай", "brick": "тоосгон"}
W_MIN, W_MAX, D_MIN, D_MAX, F_MIN, F_MAX = 13.5, 120.0, 11.5, 26.0, 2, 40
BAY_MIN, BAY_MAX = 13.5, 60.0              # нэг орцонд ногдох урт, м


def _f(s):
    return float(s.replace(",", "."))


def request(c, has):
    """Олон давхар барилгын тушаал бол тохиргоо буцаана, биш бол None. Хэмжээ, давхар хоёр хоёулаа хэрэгтэй."""
    fl, sz = FLOORS.search(c), SIZE.search(c)
    if not (fl and has(BUILDING)):
        return None
    n = int(fl.group(1))
    web = has(jarvis_web3d.WEB_WORDS) and has(jarvis_web3d.THREE_D)
    if n < 4 or has(OTHER_APP) or not (web or sz):
        return None
    if not web and not (has(["фасад", "fasad", "facad", "façade", "орц", "orts"]) or has(jarvis_web3d.THREE_D)):
        return None
    return config(c, has, n, (_f(sz.group(1)), _f(sz.group(2))) if sz else None)


def config(c, has, floors, size=None):
    """web/tower.js-ийн B тохиргоо, "note": хэрэглэгчид хэлэх засвар."""
    note = []
    if not size:
        size = (20.0, 40.0)
        note.append("хэмжээ хэлээгүй тул 20x40 м авлаа")
    w, d = max(size), min(size)
    fit = (min(max(w, W_MIN), W_MAX), min(max(d, D_MIN), D_MAX), min(max(floors, F_MIN), F_MAX))
    if fit != (w, d, floors):
        note.append(f"хязгаарт багтааж {fit[2]} давхар, {_m(fit[0])}x{_m(fit[1])} м болголоо")
    w, d, floors = fit
    use = "office" if has(OFFICE) else "apartment"
    facade = next((k for k, ws in FACADES if has(ws)), "glass" if use == "office" else "plaster")
    e = ENTS.search(c)
    ents = int(e.group(1)) if e else max(1, round(w / (30 if use == "office" else 20)))
    lo, hi = max(1, -int(-w // BAY_MAX)), max(1, int(w // BAY_MIN))
    if e and not lo <= ents <= hi:
        note.append(f"{_m(w)} м урт барилгад {ents} орц багтахгүй тул {min(max(ents, lo), hi)} орцтой болголоо" if ents > hi else f"{lo} орцтой болголоо")
    ents = min(max(ents, lo), hi)
    balcony = use == "apartment" and not NO_BALCONY.search(c) and (has(BALCONY) or facade != "glass")
    b = {"w": w, "d": d, "floors": floors, "first": 4.5, "storey": 3.6 if use == "office" or facade == "glass" else 3.0, "ents": ents, "use": use, "facade": facade, "balcony": balcony,
         "shops": not NO_SHOPS.search(c), "mod": 1.25, "slab": 0.3, "base": 0.3, "lifts": 2 if floors >= 6 else 1}
    h = STOREY.search(c)
    if h and 2.7 <= _f(h.group(1)) <= 5:
        b["storey"] = _f(h.group(1))
    if facade != "glass":
        for ws, wall, accent in COLOURS:
            if has(list(ws)):
                b["wall"], b["accent"] = wall, accent
                break
    b["note"] = note
    return b


def _m(v):
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def title(b):
    if b.get("title"):
        return b["title"]
    return f"{b['floors']} давхар {FACADE_MN[b['facade']]} {'оффис' if b['use'] == 'office' else 'орон сууц'}, {_m(b['w'])} × {_m(b['d'])} м"


def filename(b):
    return f"{'offis' if b['use'] == 'office' else 'oron_suuts'}_{b['floors']}davhar_{b['w']:g}x{b['d']:g}_{b['facade']}_3d.html"


def pack(b, out):
    """Нэг HTML файл бичнэ. Файлын хэмжээ, МБ."""
    read = lambda n: (WEB / n).read_text(encoding="utf-8")
    data = json.dumps({k: v for k, v in b.items() if k != "note"}, ensure_ascii=False).replace("</", "<\\/")
    fill = {"<!--TITLE-->": html.escape(title(b)), "/*FONT*/": read("onest.css"), "/*THREE*/": read("three.min.js").replace("</script", "<\\/script"),
            "/*REAL*/": read("real.js"), "/*LAND*/": read("land.js"), "/*ROOMS*/": read("rooms.js") if b.get("cad") else "", "/*APP*/": read("tower.js").replace("/*DATA*/", data)}
    page = re.sub("|".join(re.escape(k) for k in fill), lambda m: fill[m.group(0)], read("tower.html"))
    out = Path(out)
    out.write_text(page, encoding="utf-8")
    return out.stat().st_size / 1e6
