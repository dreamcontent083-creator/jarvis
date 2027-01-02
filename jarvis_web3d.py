"""JARVIS: зурсан барилгыг хөтчөөр эргүүлж үздэг нэг HTML файл болгоно. Захиалагчид програм, интернэт хэрэггүй.

Гадна тал нь фасадын зураг (jarvis_facade), дотор тал нь рендертэй ижил сцен (jarvis_render3d), 360° зургийг өрөө бүрт Blender рендерлэнэ
(blender/jarvis_web3d.py). Хуудас нь web/viewer.html: загвар, фонт, three.js бүгд файл дотроо.
"""
import base64
import gzip
import html
import json
import math
import re
from pathlib import Path

import jarvis_acadpro as PR
import jarvis_facade as FC
import jarvis_form as FM
import jarvis_house as JH
import jarvis_interior as JI
import jarvis_cafe as JC
import jarvis_plan
import jarvis_render3d as R3
import jarvis_wardrobe as WR

WEB = Path(__file__).resolve().parent / "web"
EYE = 1.5                                   # 360° камерын өндөр, м
BASE = 0.3                                  # суурийн өндөр (jarvis_archviz.BASE)
SIZES = {"preview": (2048, "түргэн"), "good": (4096, ""), "final": (4096, "эцсийн чанарын")}
KIND = {"house": "байшин", "apartment": "орон сууц", "dormitory": "байр", "office": "оффис", "cafe": "кофе шоп", "restaurant": "ресторан", "bar": "баар", "lounge": "лаунж",
        "boutique": "бутик", "petshop": "амьтны дэлгүүр", "cosmetics": "гоо сайхны дэлгүүр", "salon": "үсчин", "beauty": "гоо сайхны салон", "massage": "массажны газар", "spa": "спа"}

# ---------- Хүсэлт ----------
WEB_WORDS = ["web", "вэб", "веб", "html", "browser", "браузер", "хөтөч", "хөтч", "hutuch", "hotoch", "hutch"]
THREE_D = ["3d", "3д", "гурван хэмжээс", "gurvan hemjees"]
TURN = ["render", "rendr", "рендер", "рэндэр", "gradus", "градус", "хэм", "hem", "эргүүл", "erguul", "эргэ", "erge", "харагд", "haragd", "харах", "harah", "харуул", "haruul", "дотор", "dotor",
        "зураг", "zurag", "үзүүл", "uzuul", "өрөө", "oroo", "uruu", "tour", "тур", "vr"]
OTHER = ["цонх", "tsonh", "сайт", "sait", "site", "sketchup", "скетчап", "enscape", "энскейп", "vray", "v-ray", "хайж", "haij", "хайлт", "hailt", "google", "youtube", "pinterest", "код", "kod", "game", "тоглоом", "togloom"]
NO_PANO = re.compile(r"360\s*°?\s*(?:-?\s*)?(?:гүй|гуй|gui|güi|хэрэггүй|hereggui)|(?:render|рендер)\s*-?(?:гүй|гуй|gui)|zugeer zagvar|зөвхөн загвар|zuvhun zagvar|zovhon zagvar")
GLASS = ["шилэн", "shilen", "shilin", "glass", "витраж", "vitraj"]
NO_GLASS = re.compile(r"(?:шилэн|shilen|glass)[\w -]{0,12}?(?:гүй|гуй|gui|биш|bish)")
_360 = re.compile(r"(?<![\d.,*xх×])360(?!\s*(?:[*xх×]\s*\d|[.,]?\d|м2|m2|мм|mm|см|cm|кв|kv|мян|myan|төг|tug|tog|сая|say|₮))|панорам|panoram")


def request(c, has):
    """"web 3d plan gargaj ug", "360 render hii", "zochnii uruug 360 render hii" → {"pano": 360° зураг хийх эсэх, "only": вэб гэж хэлээгүй, "glass": шилэн фасадтай}, биш бол None. has(үгс): main-ийн _has."""
    if has(OTHER):
        return None
    turn = bool(_360.search(c)) and has(TURN)
    if not (turn or has(WEB_WORDS) and has(THREE_D)):
        return None
    return {"pano": not NO_PANO.search(c), "only": turn and not has(WEB_WORDS), "glass": has(GLASS) and not NO_GLASS.search(c)}


# ---------- Сцен ----------
def _flight(plan, r, rect):
    """Хоёр марштай шатны хэмжээ, зурагтай ижил (jarvis_acadpro._stairs). Нэг марштай бол None."""
    x0, y0, x1, y1 = rect
    along = y1 - y0 >= x1 - x0
    L, S = (y1 - y0, x1 - x0) if along else (x1 - x0, y1 - y0)
    n = math.ceil(max(4, math.ceil(plan["storey"] * 1000 / 170.0)) / 2) - 1
    land = 900.0
    run = min(280.0, max(250.0, (L - land - 900.0) / n))
    if S < 1900 or L - n * run - land < 200:
        return None
    doors = PR._stair_doors(plan, r)
    near = [(p[1] - y0) if along else (p[0] - x0) for p in doors]
    across = [(p[0] - x0) if along else (p[1] - y0) for p in doors]
    land = min(max(land, L - n * run - 1100.0), 1300.0)
    return {"along_y": along, "flip": bool(near) and sum(near) / len(near) > L / 2, "mirror": bool(across) and sum(across) / len(across) > S / 2,
            "treads": n, "run": run / 1000, "start": (L - land - n * run) / 1000}


def scenes(plan, style, evening=False):
    """Давхар бүрийн сцен, шатны хэмжээтэй."""
    out = []
    for li, lv in enumerate(plan["levels"]):
        sc = R3.scene(plan, li, style, evening)
        sc["top"], sc["views"] = len(plan["levels"]) - 1, []
        for r in sc["rooms"]:
            if r["zone"] == "stairs" and len(plan["levels"]) > 1:
                r["flight"] = _flight(plan, lv["rooms"][r["idx"]], [v * 1000 for v in r["rect"]])
        out.append(sc)
    return out


def stand(sc, room):
    """360° камерын цэг: тавилга, хананаас хамгийн хол, голд ойр. (x, y)"""
    x0, y0, x1, y1 = room["rect"]
    boxes, cx, cy = R3._spots_in(sc, room), (x0 + x1) / 2, (y0 + y1) / 2
    best = None
    n = 24
    for i in range(1, n):
        for j in range(1, n):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n
            d = min(x - x0, x1 - x, y - y0, y1 - y)
            for b in boxes:
                if b[4] > 0.6:
                    q = math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3]))
                    d = min(d, q * (1.0 if b[4] > EYE - 0.1 else 1.5) if q > 0 else (-1 if b[4] > EYE - 0.3 else 0.15))
            s = min(d, 1.1) - 0.12 * math.hypot(x - cx, y - cy)
            if best is None or s > best[0]:
                best = (s, x, y)
    return round(best[1], 3), round(best[2], 3)


def panos(sc, kinds=()):
    """Өрөө бүрийн 360° өнцөг. Шат, агуулах, техникийн өрөөг нэрлээгүй бол алгасна."""
    out = []
    for r in R3._pick(sc, kinds, not kinds):
        if not kinds and (r["area"] < 1.4 or r["zone"] in ("storage", "stairs") or r["kind"] in ("server", "storage")):
            continue
        x, y = stand(sc, r)
        x0, y0, x1, y1 = r["rect"]
        yaw = max((x1 - x, 0.0), (y1 - y, math.pi / 2), (x - x0, math.pi), (y - y0, -math.pi / 2))[1]      # хамгийн алсын хана руу харж эхэлнэ
        out.append({"room": r["idx"], "name": r["name"], "pos": [x, y, EYE], "yaw": round(yaw, 3), "fov": 1.6})
    return out


def links(plan, scs):
    """360° зургаас зураг руу шилжих цэгүүд: {(давхар, өрөө): [[давхар, өрөө, x, y]]}. Зураггүй өрөө, шатаар дамжуулна."""
    ways = {}

    def way(a, b, x, y):
        ways.setdefault(a, []).append((b, x, y))
        ways.setdefault(b, []).append((a, x, y))
    for li, lv in enumerate(plan["levels"]):
        seen = set()
        for i, j, (o, c, a, b), *_ in list(jarvis_plan.passes(lv)) + list(jarvis_plan.open_links(lv)) + list(jarvis_plan.door_links(lv, plan["w"], plan["d"])):
            if (min(i, j), max(i, j)) not in seen:
                seen.add((min(i, j), max(i, j)))
                m = (a + b) / 2
                way((li, i), (li, j), m if o == "h" else c, c if o == "h" else m)
        if li:
            for i, r in enumerate(lv["rooms"]):
                for j, q in enumerate(plan["levels"][li - 1]["rooms"]):
                    if jarvis_plan.is_stair(r["name"]) and jarvis_plan.is_stair(q["name"]) and abs(r["x"] - q["x"]) + abs(r["y"] - q["y"]) < 0.6:
                        way((li, i), (li - 1, j), r["x"] + r["w"] / 2, r["y"] + r["d"] / 2)
    have = {(li, v["room"]) for li, sc in enumerate(scs) for v in sc["views"]}
    out = {}
    for a in have:
        done, todo, out[a] = {a}, [(b, x, y, 1) for b, x, y in ways.get(a, [])], []
        while todo:
            b, x, y, n = todo.pop(0)
            if b in done:
                continue
            done.add(b)
            if b in have:
                out[a].append([*b, round(x, 2), round(y, 2)])
            elif n < 5:                                   # эхний хаалганы байрлал хэвээр
                todo += [(c, x, y, n + 1) for c, _, _ in ways.get(b, [])]
    return out


# ---------- Хуудасны мэдээлэл ----------
def title(plan):
    n, kind = len(plan["levels"]), KIND.get(plan.get("purpose") or "house", "барилга")
    num = lambda v: f"{v:g}".replace(".", ",")
    return (f"{n} давхар {kind}" if n > 1 else kind.capitalize()) + f", {num(plan['w'])} × {num(plan['d'])} м"


def data(plan, scs, credits=""):
    """Хуудасны бүх бичвэр, хэмжээ."""
    floors, levels, near = JH._floors(plan), [], links(plan, scs)
    for li, sc in enumerate(scs):
        fin, p, rooms = sc["finish"], sc["palette"], []
        view = {v["room"]: v for v in sc["views"]}
        for r in sc["rooms"]:
            x0, y0, x1, y1 = r["rect"]
            q, stairs, items = dict(p, **(r.get("pal") or {})), r["zone"] == "stairs", {}
            for n, box, L, D in floors[li].items:
                cx, cy = (box[0] + box[2]) / 2000, (box[1] + box[3]) / 2000
                if x0 <= cx <= x1 and y0 <= cy <= y1:
                    name = WR.label(plan, n, L, D) or JI.FURN_MN.get(n) or JC.EQUIP.get(n[1:], (n.strip("_"),))[0]
                    k = (name, JH.size(n, L, D) if n in JI.FURN_MN else f"{L:.0f}x{D:.0f}")
                    items[k] = items.get(k, 0) + 1
            walls = {}
            for w in r["walls"]:
                s = w["label"].split(" ", 1)[-1]
                walls[s] = walls.get(s, 0) + w["L"]
            main = max(walls, key=walls.get) if walls else fin[2]
            hexa = lambda v: "#" + (v[1] if isinstance(v, (list, tuple)) else v)[:6]
            zig = r.get("parquet")
            e = {"i": r["idx"], "num": r["num"], "name": r["name"], "area": r["area"], "rect": r["rect"], "stairs": stairs,
                 "floor": None if stairs else ["Зигзаг " + ("модон паркет" if zig["mat"] == "wood" else "керамогранит"), "#" + zig["hex"]] if zig else [fin[1] if r["wet"] else fin[0], hexa(q["wet"] if r["wet"] else q["floor"])] if not r.get("carpet") else ["Хивсэнцэр" + (", бүтнээр" if r["carpet"]["roll"] else ""), "#" + r["carpet"]["hex"][0]],
                 "wall": [main, hexa(q["wet"] if main.startswith("Керамик") else q["wall"])],
                 "tone": next((t.split(": ", 1)[1] for t in sc.get("tones") or [] if t.split(":")[0] == r["name"] and sum(o["name"] == r["name"] for o in sc["rooms"]) == 1), None),
                 "items": [[a, b, n] for (a, b), n in items.items()]}
            v = view.get(r["idx"])
            if v:
                e["pano"] = {"pos": v["pos"], "yaw": v["yaw"], "to": near.get((li, r["idx"]), [])}
            rooms.append(e)
        levels.append({"rooms": rooms, "area": round(sum(r["area"] for r in rooms), 1)})
    home = (plan.get("purpose") or "house") in ("house", "apartment", "dormitory")
    doors = [[o["side"], round(o["pos"] + o["width"] / 2 - (plan["w"] if o["side"] in ("front", "back") else plan["d"]) / 2, 2), o["type"]]
             for o in plan["levels"][0]["openings"] if o["type"] in jarvis_plan.DOORS]
    return {"title": title(plan), "kind": KIND.get(plan.get("purpose") or "house", "барилга"), "w": plan["w"], "d": plan["d"], "gross": round(FM.area(plan), 2), "storey": plan["storey"], "wall": plan["wall"],
            "ceil": scs[0]["ceil"], "ext": not plan.get("blind"), "base": 0 if plan.get("blind") else BASE, "doors": doors,
            "beds": sum("унтлаг" in r["name"].lower() for lv in levels for r in lv["rooms"]) if home else 0, "credits": credits, "levels": levels,
            "outline": [] if plan.get("blind") else [[round(v, 3) for v in p] for p in FM.outline(plan)], "glass": bool(plan.get("glass")),
            "skin": {} if plan.get("blind") else {k: v["tex"] for k, v in FC.scene3d(plan)["mats"].items() if v["tex"]}}


def pack(plan, scs, parts, out, credits=""):
    """Нэг HTML файл бичнэ. parts: {"EXT": .j3d, "L0": .j3d, "aoL0": .jpg, "p0_3": 360° зураг ..}. Файлын хэмжээ, МБ."""
    page = (WEB / "viewer.html").read_text(encoding="utf-8")
    blobs = []
    for k, p in parts.items():
        raw = Path(p).read_bytes()
        if Path(p).suffix == ".j3d":
            raw = gzip.compress(raw, 9)
        blobs.append(f'<script type="text/plain" id="{k}">{base64.b64encode(raw).decode("ascii")}</script>\n')
    d = data(plan, scs, credits)
    fill = {"<!--TITLE-->": html.escape(d["title"]), "/*FONT*/": (WEB / "onest.css").read_text(encoding="utf-8"), "<!--ASSETS-->": "".join(blobs),
            "/*DATA*/": json.dumps(d, ensure_ascii=False).replace("</", "<\\/"), "/*THREE*/": (WEB / "three.min.js").read_text(encoding="utf-8").replace("</script", "<\\/script"),
            "/*LAND*/": (WEB / "land.js").read_text(encoding="utf-8"), "/*REAL*/": (WEB / "real.js").read_text(encoding="utf-8")}
    page = re.sub("|".join(re.escape(k) for k in fill), lambda m: fill[m.group(0)], page)
    out, tmp = Path(out), Path(str(out) + ".tmp")
    tmp.write_text(page, encoding="utf-8")
    tmp.replace(out)
    return out.stat().st_size / 1e6


def ext_plan(plan):
    """Гадна талыг барих план (jarvis_archviz.building)."""
    return dict(plan, ext=FC.scene3d(plan))


# ---------- Бүтэн ажил ----------
def make(plan, style, evening, quality, want, kinds, dress, run, folder, on_ready=None):
    """Загвар, 360° зургуудыг гаргаж нэг файл болгоно.
    dress(сцен): 3D сангийн загвар, дэлгэцийн зураг нэмж, эх сурвалжийн бичвэр буцаана. run(ажил, өрнөл): Blender-ийг ажиллуулж, мөр бүрийг өрнөл рүү өгнө.
    on_ready(зам, МБ, 360° зургийн тоо): эхний, 360° зураггүй файл бэлэн болоход.  → {"file", "mb", "panos", "want", "device"}"""
    folder = Path(folder)
    tmp = folder / "_tur"
    tmp.mkdir(parents=True, exist_ok=True)
    scs, credits, jobs, parts = scenes(plan, style, evening), [], [], {}
    for sc in scs:
        if want["pano"]:
            sc["views"] = panos(sc, kinds)
        text = dress(sc)
        if text:
            credits += [s for s in text if s not in credits]
    if want["pano"] and not any(sc["views"] for sc in scs):
        return {"file": None, "panos": 0, "want": 0, "device": "?"}
    if not plan.get("blind"):
        (tmp / "ext.json").write_text(json.dumps(ext_plan(plan), ensure_ascii=False), encoding="utf-8")
        jobs.append(({"mode": "ext", "plan": str(tmp / "ext.json"), "out": str(tmp / "ext.j3d")}, {"mEXT": tmp / "ext.j3d"}))
    for li, sc in enumerate(scs):
        (tmp / f"s{li}.json").write_text(json.dumps(sc, ensure_ascii=False), encoding="utf-8")
        jobs.append(({"mode": "level", "scene": str(tmp / f"s{li}.json"), "out": str(tmp / f"l{li}.j3d")}, {f"mL{li}": tmp / f"l{li}.j3d", f"aoL{li}": tmp / f"l{li}_ao.jpg"}))
    device = ["?"]

    def note(line):
        if line.startswith("JARVIS_WEB device="):
            device[0] = line.split("device=")[1].split()[0]
    for job, files in jobs:
        run(job, note)
        if not all(p.exists() for p in files.values()):
            if job["mode"] == "ext":                      # гадна талгүй ч дотор тал нь үзэгдэнэ
                plan = dict(plan, blind=True)
                continue
            raise RuntimeError("загварын файл гарсангүй")
        parts.update(files)
    out = folder / f"{plan.get('purpose') or 'house'}_{plan['w']:g}x{plan['d']:g}_3d.html"
    empty = [dict(sc, views=[]) for sc in scs]
    todo = sum(len(sc["views"]) for sc in scs)
    mb = pack(plan, empty, parts, out, credits)
    if todo and on_ready:
        on_ready(out, mb, todo)
    done = 0
    for li, sc in enumerate(scs):
        if not sc["views"]:
            continue
        for v in sc["views"]:
            v["out"] = str(tmp / f"p{li}_{v['room']}.jpg")
        (tmp / f"s{li}.json").write_text(json.dumps(sc, ensure_ascii=False), encoding="utf-8")
        run({"mode": "pano", "scene": str(tmp / f"s{li}.json"), "quality": quality}, note)
        sc["views"] = [v for v in sc["views"] if Path(v["out"]).exists()]
        done += len(sc["views"])
        parts.update({f"p{li}_{v['room']}": v["out"] for v in sc["views"]})
    if done:
        mb = pack(plan, scs, parts, out, credits)
    return {"file": out, "mb": mb, "panos": done, "want": todo, "device": device[0]}
