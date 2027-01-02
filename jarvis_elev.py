"""JARVIS: ханын дэлгээс (дотор ханын нүүр зураг). Өрөө бүрийн 4 ханыг дотроос нь харсан байдлаар дэлгэж зурна.

Тавилга, хаалга, цонх, залгуурын байрлалыг планаас шууд авдаг тул тавилгын план, залгуурын плантай таарна.
u: ханын дагуух координат (дотроос харахад зүүнээс баруун тийш), z: шалнаас дээш өндөр. Бүх хэмжээ мм.
"""
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_catalog as CT
import jarvis_finish as FN
import jarvis_fronts as FR
import jarvis_walls as WD
import jarvis_kitchen as KT
import jarvis_modern as MD
import jarvis_light as LT
import jarvis_plan
import jarvis_tvwall as TW
import jarvis_wallpaint as WP
import jarvis_wallpaper as PP
import jarvis_wardrobe as WR
import jarvis_window as WN

WORDS = ["дэлгээс", "delgees", "ханын зураг", "haniin zurag", "elevation", "развертка"]
SIDE_MN = {"back": "А", "right": "Б", "front": "В", "left": "Г"}   # планы тэмдэгтэй ижил: дээд, баруун, доод, зүүн хана
ORDER = ("back", "right", "front", "left")
SILL = 900                       # цонхны тавцангийн өндөр
SOCKET_Z, COUNTER_Z, SWITCH_Z = 300, 1100, 900
BED_Z = 650                      # орны хажуугийн залгуур
SCREEN_Z = 1400                  # хурлын өрөөний дэлгэцийн төв ба ардах залгуур
TILE_Z = 2100                    # нойтон өрөөний хавтангийн өндөр
POINTS = {"_washer": COUNTER_Z, "_tv": 1150, "_tank": 1650, "_boiler": 1500, "_fridge": SOCKET_Z, "_pantry": 1150}      # айлын тусдаа залгууртай хэрэгсэл
F, E_, T_ = "I-FURN", "I-ELEC", "A-ANNO-TEXT"
TALL = {"_shelf", "_rack", "_fridge", "_wardrobe", "_stall", "_fridge2", "_freezer", "_combi", "_oven", "_dishwasher", "_boiler", "_tank", "_pantry"}


_WORD = r"(?:дэлгээс|дэлгэс|delgees|delges|dlgees|elevation)\w*"
_NUMS = r"\d{1,3}(?:\s*(?:,|-|ба|болон|ba|bolon)\s*\d{1,3})*"
PAINT = ["өнг", "ong", "ung", "будаг", "budag", "будг", "budg", "будаж", "budaj", "буд!", "bud!", "будаа", "budaa", "эмульс", "emuls"]
MAKE = ["гарга", "garga", "gargaj", "зур!", "зураад", "зурж", "зураач", "zur!", "zuraad", "zurj", "zuraach", "хийж", "хийгээд", "хий!", "hii!", "hiij",
        "hiigeed", "нэм", "nem!", "nemj", "nemeed", "нэмж", "дахин", "dahin", "шинээр", "shineer"]


def numbers(c):
    """"delgees 10", "10-r delgees", "delgees 9, 10", "delgees 10-12" → дэлгээсний дугаарууд, үгүй бол []."""
    m = re.search(_WORD + r"\s*(?:№|no\.?|#)?\s*(" + _NUMS + r")(?!\s*(?:mm|мм|м\b|m\b|[*xх]\s*\d))", c) or \
        re.search(r"(?<![\d.])(" + _NUMS + r")\s*-?\s*(?:р|r|дугаар|dugaar|дахь|dahi|dah)?\w*\s+" + _WORD, c)
    if not m:
        return []
    out = []
    for part in re.split(r"\s*(?:,|ба|болон|ba|bolon)\s*", m.group(1)):
        a, _, b = part.partition("-")
        a, b = int(a), int(b or a)
        out += range(a, b + 1) if a <= b <= a + 60 else [a, b]
    return list(dict.fromkeys(out))


def paint_request(c, has):
    """"delgees 10 ongiig soli", "10-r delgeesiin haniig nogoon bolgo": {'walls': [10], 'colors': [...], 'code': ''}, үгүй бол None."""
    nums = numbers(c)
    code = CT.color_code(c)
    colors = [k for k, (words, _) in CT.COLORS.items() if k not in ("модон", "гантиг", "чулуун") and has(words)]
    if not nums or not (has(FN.VERBS + PAINT[8:14]) or code) or not (has(PAINT) or colors or code) or has(["рендер", "render"]):
        return None
    return {"walls": nums, "colors": colors, "code": code}


def _kind(name):
    import jarvis_interior
    return jarvis_interior._kind(name)


def ceiling_z(plan):
    return int(round(plan["storey"] * 1000 - 300))


def room_walls(B, plan, lv, idx, rect):
    """Өрөөний 4 хана: {тал: {'L', 'open': [(төрөл, u0, u1)], 'glass': [(u0, u1)], 'items': [(нэр, u0, u1, нүүрээрээ эсэх)]}}."""
    r, li = lv["rooms"][idx], next((k for k, q in enumerate(plan["levels"]) if q is lv), 0)
    nx0, ny0, nx1, ny1 = PR.net_rect(r, plan)
    ox, oy = rect[0] - nx0, rect[1] - ny0
    L = {"back": nx1 - nx0, "front": nx1 - nx0, "left": ny1 - ny0, "right": ny1 - ny0}
    # mirror: тавилгын зурагчийн u дэлгээсний u-тай эсрэг (дээд, доод хана)
    out = {s: {"L": L[s], "door_h": PR.door_h(plan), "garage_h": PR.garage_h(plan), "open": [], "win": {}, "glass": [], "items": [], "mirror": s in ("back", "front"), "seed": KT.seed(plan), "modern": MD.on(plan), "closet": bool(WR.height(plan))} for s in ORDER}

    def span(side, a, b):  # барилгын координат (мм) → u
        lo, hi = {"back": (a - nx0, b - nx0), "right": (ny1 - b, ny1 - a),
                  "front": (nx1 - b, nx1 - a), "left": (a - ny0, b - ny0)}[side]
        return max(0.0, lo), min(L[side], hi)

    for s in ORDER:                                    # мансард, A-frame: налуу таазны шугам (u, z), мм
        top = jarvis_plan.jarvis_form.wall_top(plan, li, r, s, *(t / 1000 for t in PR.wall_t(plan)))
        if top:
            lean = [(span(s, p * 1000, p * 1000), z * 1000) for p, z in top]
            out[s]["lean"] = [(min(max(q[0], 0.0), L[s]), z) for q, z in (lean if s in ("back", "left") else lean[::-1])]
            out[s]["eave"] = s in jarvis_plan.jarvis_form.slope_sides(plan, li)

    def wall_of(o, c):
        if o == "v":
            return "left" if abs(c - r["x"]) < 0.06 else "right"
        return "front" if abs(c - r["y"]) < 0.06 else "back"
    for s, a, b in jarvis_plan._outer_sides(r, plan["w"], plan["d"]):
        for o in lv["openings"]:
            if o["side"] == s and a <= o["pos"] + o["width"] / 2 <= b:
                u0, u1 = span(s, o["pos"] * 1000, (o["pos"] + o["width"]) * 1000)
                if u1 - u0 > 100:
                    out[s]["open"].append((o["type"], u0, u1))
                    look = WN.at(plan, li, o)
                    if look:                    # дотроос харахад урд, баруун талд зүүн баруун нь солигдоно
                        out[s]["win"][(u0, u1)] = dict(look, geom=WN.mirror(look["geom"], o["width"] * 1000)) if s in ("front", "right") else look
    for i, j, (o, c, a, b) in jarvis_plan.door_links(lv, plan["w"], plan["d"]):
        if idx in (i, j):
            s = wall_of(o, c)
            out[s]["open"].append(("door",) + span(s, a * 1000, b * 1000))
            out[s]["door_h"] = min(out[s]["door_h"], round(1000 * jarvis_plan.jarvis_form.hatch(plan, li, o, c, PR.door_h(plan) / 1000, PR.wall_t(plan)[0] / 1000)))
    for i, j, (o, c, a, b) in jarvis_plan.open_links(lv):      # залгаа коридор: ханагүй задгай
        if idx in (i, j):
            s = wall_of(o, c)
            out[s]["open"].append(("pass",) + span(s, a * 1000, b * 1000))
    for i, j, (o, c, a, b), kind in jarvis_plan.passes(lv):
        if idx in (i, j) and kind == "arch":
            out[wall_of(o, c)].setdefault("arch", []).append(span(wall_of(o, c), a * 1000, b * 1000))
    for j, q in enumerate(lv["rooms"]):
        if j != idx and is_glass(plan, r, q):
            for o, c, a, b in jarvis_plan._shared(r, q, 0.05):
                s = wall_of(o, c)
                out[s]["glass"].append(span(s, a * 1000, b * 1000))
    for name, box, wl, wd in getattr(B, "items", []):
        if not (box[0] >= rect[0] - 1 and box[1] >= rect[1] - 1 and box[2] <= rect[2] + 1 and box[3] <= rect[3] + 1):
            continue
        near = {"left": box[0] - rect[0], "right": rect[2] - box[2], "front": box[1] - rect[1], "back": rect[3] - box[3]}
        for s in ORDER:
            if near[s] > 60:
                continue
            a, b = (box[0] - ox, box[2] - ox) if s in ("back", "front") else (box[1] - oy, box[3] - oy)
            depth = (box[3] - box[1]) if s in ("back", "front") else (box[2] - box[0])
            face = abs((b - a) - wl) < 2 and abs(depth - wd) < 2
            out[s]["items"].append((name,) + span(s, a, b) + (face,))
            if name == "_wardrobe" and face:                # таазанд тулсан шүүгээний хэсэгчлэлд гүн нь хэрэгтэй
                out[s].setdefault("closets", []).append((*span(s, a, b), wd))
    for w in out.values():
        for k in ("open", "glass", "items"):
            w[k].sort(key=lambda t: t[-2] if k == "glass" else t[1])
    return out


def is_glass(plan, r, q):
    """Шилэн хаалт: оффисын хурлын өрөө ба нээлттэй талбай/коридорын хооронд."""
    if plan.get("purpose") != "office":
        return False
    k = {_kind(r["name"]), _kind(q["name"])}
    return "meeting" in k and bool(k & {"open", "corridor", "reception"})


def _sill(w, a, b):
    s = w["win"].get((a, b))
    return s["sill"] if s else SILL


def _hit(a, b, spans, pad=0):
    return any(a < e + pad and b > s - pad for s, e in spans)


def _free_u(w, u, tall_only=False, step=100):
    """u-д хамгийн ойр, хаалга, шилэн хаалт, өндөр тавилгад таарахгүй цэг. Байхгүй бол None."""
    bad = [(a, b) for t, a, b in w["open"] if t != "window" or _sill(w, a, b) < 450] + list(w["glass"]) + \
          [(a, b) for n, a, b, _ in w["items"] if n in TALL]
    for k in range(0, int(w["L"] // step) + 1):
        for v in (u + k * step, u - k * step):
            if 150 <= v <= w["L"] - 150 and not _hit(v - 60, v + 60, bad, 60):
                return v
    return None


def devices(walls, kind, first_door=True):
    """Залгуур, унтраалга: [(тал, u, z, 'socket'|'switch')]. Ойролцоогоор 4 м тутамд, хаалга, шил, өндөр тавилгыг тойрно."""
    out = []
    if kind == "wc":     # нойтон өрөө: зөвхөн угаалтуурын хажууд, өндөрт (хамгаалалтын ангиллыг цахилгааны инженер)
        for s in ORDER:
            for n, a, b, face in walls[s]["items"]:
                if n == "_basin" and face and not out:
                    for u in (b + 200, a - 200):
                        busy = [(p, q) for _, p, q in walls[s]["open"]] + [(p, q) for _, p, q, _ in walls[s]["items"]]
                        if not out and 100 <= u <= walls[s]["L"] - 100 and not _hit(u - 60, u + 60, busy):
                            out.append((s, u, COUNTER_Z, "socket"))
                            break
    elif kind not in ("corridor", "sauna", "pool"):       # саун, жакузитай өрөөнд чөлөөт залгуур байхгүй
        for s in ORDER:
            w = walls[s]
            if w["L"] < 1500:
                continue
            if any(n in ("_backbar", "_hood", "_sink3") for n, *_ in w["items"]) or (kind == "kitchen" and any(
                    n[1:] in FOOD_EQUIP() for n, *_ in w["items"])):
                continue       # кофе шоп, рестораны бар, гал тогоо: доорх төхөөрөмжийн залгуурууд
            counter = [(a, b) for n, a, b, face in w["items"] if n in ("_counter", "_kitchen") and face]
            if counter:
                a, b = counter[0]
                spots = (0.55, 0.85) if not any(n == "_kitchen" for n, *_ in w["items"]) else (0.5, 0.96)       # плитын хоёр талд
                out += [(s, along(w, a, b, k), COUNTER_Z, "socket") for k in spots
                        if not _hit(along(w, a, b, k) - 60, along(w, a, b, k) + 60,
                                    [(p, q) for t, p, q in w["open"]])]
                continue
            seen = [(a + b) / 2 for n, a, b, face in w["items"] if n == "_nightstand" and face]       # орны хоёр талд
            out += [(s, u, BED_Z, "socket") for u in seen]
            if any(n in ("_bed", "_nightstand") and face for n, _, _, face in w["items"]) and seen:
                continue
            n = max(1, int(round(w["L"] / 4000)))
            for i in range(n):
                u = _free_u(w, w["L"] * (i + 0.5) / n)
                if u is not None and all(abs(u - v) > 500 for v in seen):
                    seen.append(u)
                    out.append((s, u, SOCKET_Z, "socket"))
    for s in ORDER:      # хурлын дэлгэцийн ард; шалны залгуурын тэмдэгтэй план дээр давхцуулахгүй зайтай
        out += [(s, (a + b) / 2 + 300, SCREEN_Z, "socket") for n, a, b, face in walls[s]["items"] if n == "_screen" and face]
    cooks = any(n == "_kitchen" for s in ORDER for n, *_ in walls[s]["items"])
    for s in ORDER:
        for n, a, b, face in walls[s]["items"]:
            if n in POINTS and face and (n != "_fridge" or cooks):
                lit = _hit(a, b, [(p, q) for t, p, q in walls[s]["open"] if t == "window"])
                out = [d for d in out if d[0] != s or d[2] != SOCKET_Z or abs(d[1] - (a + b) / 2) > 500]
                out.append((s, (a + b) / 2, SOCKET_Z if lit else POINTS[n], "socket"))
    import jarvis_cafe
    out += jarvis_cafe.devices(walls, ORDER)
    for s in ORDER:  # унтраалга: эхний хаалганы хажууд
        w = walls[s]
        for t, a, b in w["open"]:
            if t != "door":
                continue
            others = [(p, q) for tt, p, q in w["open"] if (p, q) != (a, b)] + list(w["glass"]) + \
                     [(p, q) for n, p, q, _ in w["items"] if n in TALL]
            for u in (b + 150, a - 150):
                if 60 <= u <= w["L"] - 60 and not _hit(u - 50, u + 50, others):
                    away = 350 if u > b else -350          # унтраалгын яг доорх залгуурыг хаалганаас цааш: план дээр давхцахгүй
                    for i, (q, v, z, what) in enumerate(out):
                        if q == s and z == SOCKET_Z and abs(v - u) < 250 and _free_u(w, u + away) == u + away:
                            out[i] = (q, u + away, z, what)
                    return out + [(s, u, SWITCH_Z, "switch")]
    return out


def along(w, a, b, k):
    """Тавилгын уртын k хувь дахь цэг, планы зурагчийн чиглэлээр (дээд, доод хананд дэлгээс нь эсрэг талаас эхэлнэ)."""
    return b - (b - a) * k if w.get("mirror") else a + (b - a) * k


def FOOD_EQUIP():
    import jarvis_cafe
    return jarvis_cafe.EQUIP


def is_wet(plan, kind):
    """Ханын хавтан хэрэгтэй өрөө: ариун цэвэр, кофе шоп, рестораны гал тогоо."""
    return kind == "wc" or (kind == "kitchen" and plan.get("purpose") in ("cafe", "restaurant", "bar", "lounge")) or kind in ("pool", "groom")


def world(rect, side, u, off=120):
    """Ханын u цэг → план дээрх цэг (хананаас off мм дотогш)."""
    x0, y0, x1, y1 = rect
    return {"back": (x0 + u, y1 - off), "right": (x1 - off, y1 - u), "front": (x1 - u, y0 + off),
            "left": (x0 + off, y0 + u)}[side]


# ---------- Нэг ханын зураг ----------
def _rc(a, z0, b, z1):
    return [(a, z0), (b, z0), (b, z1), (a, z1)]


def kit(w, a, b, ceil):
    """Энэ ханын гал тогооны хэсэгчлэл, тавилгын өөрийн координатаар (рендертэй ижил)."""
    loc = lambda u: b - u if w.get("mirror") else u - a
    return KT.layout(b - a, [tuple(sorted((loc(p), loc(q)))) for t, p, q in w["open"]], ceil, w.get("seed", 0))


def _kitchen(D, a, b, face, w, ceil):
    """Гал тогооны нүүр: шүүгээ, зуух, сорогч, гэрэлтэй тавиур (jarvis_kitchen.layout)."""
    pl = lambda *r: D.pl(F, _rc(*r))
    ln = lambda p, q: D.line(F, p, q)
    if not face:
        pl(a, 0, b, KT.BASE_H)
        return
    k = kit(w, a, b, ceil)
    at = lambda u, v: sorted((along(w, a, b, u / (b - a)), along(w, a, b, v / (b - a))))
    s0 = k["tall"][0][1] if k["tall"] else 0.0
    p, q = at(s0, b - a)
    pl(p, 0, q, KT.BASE_H)
    ln((p, KT.BASE_H - 20), (q, KT.BASE_H - 20))
    ln((p, 100), (q, 100))
    for u, v, kind in k["base"]:
        p, q = at(u, v)
        ln((p, 100), (p, KT.BASE_H - 20))
        ln((q, 100), (q, KT.BASE_H - 20))
        if kind == "drawers":
            for z in (360, 620):
                ln((p, z), (q, z))
        elif kind == "oven":
            pl(p + 20, 160, q - 20, 740)
            ln((p + 70, 670), (q - 70, 670))
        elif q - p > 620:
            ln(((p + q) / 2, 100), ((p + q) / 2, KT.BASE_H - 20))
    for u, v, kind in k["tall"]:
        p, q = at(u, v)
        pl(p, 0, q, k["top"])
        for z in (100, 700, 1300, 1700) if kind == "oven" else (100, 500, 900, 1300, 1700, 2100):
            ln((p, z), (q, z))
        if kind == "oven":
            pl(p + 60, 780, q - 60, 1150)
    sx = along(w, a, b, 0.3)
    D.pl(F, [(sx - 30, KT.BASE_H), (sx - 30, 1180), (sx + 120, 1180)], closed=False)   # холигч
    if k["hob"]:
        p, q = at(*k["hob"])
        pl(p + 10, KT.BASE_H, q - 10, KT.BASE_H + 10)
    for u, v, z0, z1, kind in k["wall"]:
        p, q = at(u, v)
        pl(p, z0, q, z1)
        if kind == "hood":
            ln((p, KT.HOOD_Z), (q, KT.HOOD_Z))
        elif kind == "niche":
            for z in (1800, 2150):
                ln((p, z), (q, z))
        elif kind == "glass":
            pl(p + 30, z0 + 30, q - 30, z1 - 30)


def _item(D, name, a, b, face, w, ceil):
    """Тавилгын нүүр (face) эсвэл хажуугийн дүрс."""
    L = b - a
    pl = lambda *r, layer=F: D.pl(layer, _rc(*r))
    ln = lambda p, q, layer=F: D.line(layer, p, q)
    import jarvis_cafe
    if jarvis_cafe.elev_item(D, name, a, b, face, w, ceil):
        return
    q = WR.of_wall(w, a, b, ceil) if name == "_wardrobe" else None
    if q:
        WR.elev(pl, ln, q, lambda u: along(w, a, b, u / (b - a)), face)
    elif name in ("_shelf", "_rack", "_wardrobe"):
        top = 2100 if name == "_wardrobe" else 2000
        pl(a, 0, b, top)
        if face:
            if name == "_wardrobe":
                ln((a + L / 2, 80), (a + L / 2, top))
                ln((a, 80), (b, 80))
            else:
                for z in (100, 800, 1200, 1600) if name == "_shelf" else [top * k / 9 for k in range(1, 9)]:
                    ln((a, z), (b, z))      # шүүгээ: дэталь зурагтай (jarvis_detail) ижил түвшин
                if name == "_shelf":
                    n = max(1, round(L / 600))
                    for k in range(1, n):
                        ln((a + L * k / n, 100), (a + L * k / n, top))
    elif name == "_fridge" and any(n == "_kitchen" and f for n, _, _, f in w["items"]) and not _hit(a, b, [(p, q) for t, p, q in w["open"] if t == "window"]):
        pl(a, 0, b, KT.top_z(ceil))                       # тавилгын нүүртэй, шүүгээнд суулгасан хөргөгч
        if face:
            for z in (100, 700, 2150):
                ln((a, z), (b, z))
    elif name == "_fridge":
        pl(a, 0, b, 1850)
        if face:
            ln((a, 1200), (b, 1200))
    elif name == "_kitchen":
        _kitchen(D, a, b, face, w, ceil)
    elif name == "_pantry":
        MD.elev(pl, ln, a, b, face, KT.top_z(ceil))
    elif name == "_counter":
        pl(a, 0, b, 850)
        ln((a, 810), (b, 810))
        if face:
            n = max(1, int(round(L / 600)))
            for k in range(1, n):
                ln((a + L * k / n, 100), (a + L * k / n, 810))
            ln((a, 100), (b, 100))
            sx = along(w, a, b, 0.3)
            D.pl(F, [(sx - 30, 850), (sx - 30, 1100), (sx + 120, 1100)], closed=False)   # холигч
            busy = [(p, q) for _, p, q in w["open"]]
            for k in range(n):   # дээд шүүгээ: цонхгүй хэсэгт
                p, q = a + L * k / n, a + L * (k + 1) / n
                if not _hit(p, q, busy):
                    pl(p, 1450, q, 2150)
    elif name == "_screen":
        if face:
            hh = L * 0.57 / 2
            pl(a, SCREEN_Z - hh, b, SCREEN_Z + hh)
            pl(a + 25, SCREEN_Z - hh + 25, b - 25, SCREEN_Z + hh - 25)
        else:
            pl(a, SCREEN_Z - 410, b, SCREEN_Z + 410)
    elif name == "_nightstand":
        pl(a, 0, b, 550)
        if face:
            ln((a, 290), (b, 290))
    elif name == "_bench":
        pl(a, 0, b, 450)
        if face:
            ln((a, 220), (b, 220))
    elif name == "_boiler":
        pl(a, 0, b, 1400)
        if face:
            pl(a + 100, 900, b - 100, 1200)
    elif name == "_tank":
        pl(a + 30, 150, b - 30, 1500)
        ln((a + 100, 0), (a + 100, 150))
        ln((b - 100, 0), (b - 100, 150))
    elif name == "_washer":
        pl(a, 0, b, 850)
        if face:
            ln((a, 740), (b, 740))
            D.circle(F, ((a + b) / 2, 400), 180)
    elif name in ("_couch", "_sofa_set", "_armchair"):
        if w.get("modern"):           # намхан, дугуйрсан
            D.pl(F, MD.rounded(a, 60, b, 780, 60, 60, 220, 220))
        else:
            pl(a, 100, b, 800)
        if face:
            ln((a, 420), (b, 420))
    elif name == "_stall":      # ариун цэврийн тасалгаа: хаалт h=2000, доороо 150 зайтай
        pl(a, 150, b, 2000)
        n = max(1, int(L // 950)) if face else 0
        for k in range(n):
            p, q = a + L * k / n, a + L * (k + 1) / n
            pl(p + 140, 150, q - 140, 1950)
            D.circle(F, (q - 220, 1000), 20)
            if k:
                ln((p, 0), (p, 2000))
    elif name == "_toilet":
        if face:
            c = (a + b) / 2
            pl(c - 190, 400, c + 190, 800)
            D.pl(F, [(c - 180, 400), (c + 180, 400), (c + 120, 0), (c - 120, 0)])
        else:
            pl(a, 0, b, 400)
    elif name == "_basin":
        pl(a, 700, b, 850)
        if face:
            c = (a + b) / 2
            pl(c - 60, 0, c + 60, 700)
            if not _hit(a, b, [(p, q) for _, p, q in w["open"]]):
                pl(a, 1050, b, 1850)      # толь
                ln((a + L * 0.2, 1250), (a + L * 0.5, 1600))
    elif name == "_shower":
        pl(a, 0, b, 2000)
        ln((a, 150), (b, 150))
    elif name == "_bath":
        pl(a, 0, b, 580)
    elif name == "_bed":
        pl(a, 0, b, 500)
        if face and w.get("modern"):  # босоо зүймэлтэй зөөлөн түшлэг
            D.pl(F, MD.rounded(a, 500, b, 1000, 0, 0, 90, 90))
            n = max(4, round(L / 200))
            for k in range(1, n):
                ln((a + L * k / n, 500), (a + L * k / n, 1000))
        elif face:
            pl(a, 500, b, 1000)
    elif name == "_tv":
        pl(a, 0, b, 450)
        if face:
            tw, (t0, t1) = (TW.TV_W, TW.TV_Z) if L >= TW.MIN else (L * 0.7, (800, 1500))
            pl((a + b - tw) / 2, t0, (a + b + tw) / 2, t1)
            for k in range(1, TW.doors(L)) if L >= TW.MIN else ():
                ln((a + L * k / TW.doors(L), 60), (a + L * k / TW.doors(L), 420))
    elif name == "_front_desk" and face:
        low = a + 920 if L >= 1600 else a      # тэргэнцэртэй зочны намхан хэсэг, дэталь зурагтай ижил
        pl(low, 0, b, 1100)
        ln((low, 1062), (b, 1062))
        if low > a:
            pl(a, 0, low, 860)
            ln((a, 822), (low, 822))
    elif name == "_treadmill":
        pl(a, 0, b, 220), pl(a, 1050, b, 1350)
        ln((a + 60, 220), (a + 60, 1050)), ln((b - 60, 220), (b - 60, 1050))
    elif name == "_weights":
        pl(a, 0, b, 900)
        for z in (300, 600):
            ln((a, z), (b, z))
    elif name == "_mat":
        pl(a, 0, b, 30)
    elif name in ("_boss_set", "_desk") and face:
        pl(a, 710, b, 750)
        pl(a + 40, 0, a + 80, 710)
        pl(b - 80, 0, b - 40, 710)


def over(w, L, ceil):
    """Налуу таазнаас дээш, ханын хээ, чимэглэл орохгүй хэсэг: 100 мм алхамтай нарийн хүрээнүүд."""
    lean, out = w.get("lean"), []
    if not lean:
        return out
    n = max(1, round(L / 100))
    for k in range(n):
        a, b = L * k / n, L * (k + 1) / n
        z = min(lean_at(lean, a + 1), lean_at(lean, b - 1))
        if z < ceil - 5:
            out.append((a, z, b, ceil))
    return out


def lean_at(lean, u):
    """Налуу таазны өндөр ханын u цэгт, мм."""
    for (a, p), (b, q) in zip(lean, lean[1:]):
        if a <= u <= b and b - a > 0.01:
            return p + (q - p) * (u - a) / (b - a)
    return min(z for _, z in lean)


def draw_wall(D, w, dev, title, tag, wet, ceil, x, y, mat=None, art=(), lamps=(), dims=None, hung=(), plan=None):
    """Нэг ханын дэлгээс: (x, y) = шалны зүүн доод цэг. mat: онцлох ханын материал, art: чимэглэл (jarvis_finish),
    lamps: хананд тусах гэрэл (jarvis_light.on_wall), hung: өрөөнд унжсан гэрлүүд (jarvis_light.hung_on)."""
    S = D.sub(x, y)
    L = w["L"]
    lean = w.get("lean")
    if lean and not w.get("eave"):                    # налуугаар тайрагдсан хана
        S.pl("A-WALL-EXT", [(0, 0), (L, 0)] + lean[::-1])
    else:
        S.pl("A-WALL-EXT", _rc(0, 0, L, ceil))
        for p, q in zip(lean or [], (lean or [])[1:]):
            S.line("A-WALL-EXT", p, q)
    doors = [(a, b) for t, a, b in w["open"] if t in jarvis_plan.DOORS]
    holes = [(a, b) for t, a, b in w["open"] if t == "pass"]
    # шалны хөвөө (плинтус): хаалга, шил, хана дагуух хавтангаас бусад хэсэгт
    if not wet:
        for a, b in jarvis_plan._subtract(0, L, doors + holes + list(w["glass"]) + [q for q, s in w["win"].items() if s["sill"] < 100]):
            S.line("I-FLOR-PATT", (a, 80), (b, 80))
    for a, b in w["glass"]:
        S.pl("A-GLAZ", _rc(a, 0, b, ceil))
        for p, q in jarvis_plan._subtract(a, b, doors):
            S.pl("A-GLAZ", _rc(p + 40, 80, q - 40, ceil - 60)) if q - p > 200 else None
            n = max(1, int(round((q - p) / 1200)))
            for k in range(1, n):
                S.line("A-GLAZ", (p + (q - p) * k / n, 80), (p + (q - p) * k / n, ceil - 60))
    zs, door_h = {0, ceil} | ({min(z for _, z in lean)} if lean and w.get("eave") else set()), w.get("door_h", PR.DOOR_H)
    for t, a, b in w["open"]:
        if t == "window" and w["win"].get((a, b)):
            s = w["win"][(a, b)]
            zs |= {s["sill"], s["top"]}
            WN.draw(lambda pts: S.pl("A-GLAZ", pts), None, s["geom"], a, s["sill"])
            if s["sill"] > 100:
                S.line("A-GLAZ", (a - 50, s["sill"] - 30), (b + 50, s["sill"] - 30))
        elif t == "window":
            top = min(SILL + PR.WIN_H, ceil - 50)
            zs |= {SILL, top}
            S.pl("A-GLAZ", _rc(a, SILL, b, top))
            S.pl("A-GLAZ", _rc(a + 60, SILL + 60, b - 60, top - 60))
            if b - a > 1100:
                S.line("A-GLAZ", ((a + b) / 2, SILL + 60), ((a + b) / 2, top - 60))
            S.line("A-GLAZ", (a - 50, SILL - 30), (b + 50, SILL - 30))   # цонхны тавцан
        elif t == "garage":
            gh = min(w.get("garage_h", 2200), ceil - 50)
            zs.add(gh)
            S.pl("A-DOOR", _rc(a, 0, b, gh))
            for k in range(1, 4):       # хэвтээ хавтангууд
                S.line("A-DOOR", (a, gh * k / 4), (b, gh * k / 4))
        elif t == "pass" and (a, b) in w.get("arch", []):         # арк: босоо тал, нуман орой
            pts = [((p + q) / 2000, z) for p, q, z in [(x * 1000, y * 1000, z * 1000) for x, y, z in jarvis_plan.arch_boxes((b - a) / 1000, ceil / 1000, 0.1)]]
            S.pl("A-DOOR", [(a, 0), (a, jarvis_plan.ARCH_Z * 1000)] + [(a + u * 1000, z) for u, z in pts] + [(b, jarvis_plan.ARCH_Z * 1000), (b, 0)])
            S.text(T_, "Арк", ((a + b) / 2, 1200), 2.0)
            zs.add(max(z for _, z in pts))
        elif t == "pass":
            S.line("A-WALL-INT", (a, 0), (a, ceil))
            S.line("A-WALL-INT", (b, 0), (b, ceil))
            S.text(T_, "Задгай", ((a + b) / 2, ceil / 2), 2.0)
        else:
            S.pl("A-DOOR", _rc(a, 0, b, door_h))
            S.pl("A-DOOR", _rc(a + 50, 0, b - 50, door_h - 50))
            S.circle("A-DOOR", (b - 130, 1000), 25)
    if not any(t == "window" for t, _, _ in w["open"]) and doors:
        zs.add(door_h)
        if door_h < 1900:                              # налуу доорх агуулахын нам хаалга
            S.text(T_, "Люк", ((doors[0][0] + doors[0][1]) / 2, door_h / 2), 2.0)
    if w.get("deco"):                                              # загварын дэлгүүрээс сонгосон хавтан (jarvis_fronts)
        tag += f" / {FR.CODE['deco']}"
    solid = [(a, 0, b, ceil if t == "pass" else w.get("garage_h", 2200) if t == "garage" else door_h) if t != "window" else (a - 50, max(0, _sill(w, a, b) - 30), b + 50, w["win"][(a, b)]["top"] if (a, b) in w["win"] else min(SILL + PR.WIN_H, ceil - 50))
             for t, a, b in w["open"]]          # онцлох ханын хээ эдгээрийн цаагуур орохгүй
    for name, a, b, face in w["items"]:
        k = len(D.ops)
        _item(S, name, a, b, face, w, ceil)
        if (mat or w.get("paper")) and len(D.ops) > k:
            q = PR._bbox(D.ops[k:])
            solid.append((q[0] - x, q[1] - y, q[2] - x, q[3] - y))
    FR.draw(S, w)
    if wet:
        for a, b in jarvis_plan._subtract(0, L, [(p, q) for _, p, q in w["open"]] + ([] if w.get("eave") else [(p, q) for p, z, q, _ in over(w, L, ceil) if z < TILE_Z])):
            S.line("I-FLOR-PATT", (a, TILE_Z), (b, TILE_Z))
        zs.add(TILE_Z)
    for u, z, what in dev:
        if what == "socket":
            S.circle(E_, (u, z), 60)
            S.line(E_, (u - 60, z), (u + 60, z))
        else:
            S.pl(E_, _rc(u - 40, z - 40, u + 40, z + 40))
    h = D.h
    solid += over(w, L, ceil)
    if art:
        FN.draw_art(S, art)
        solid += [(a, z0 - h(2.8), b, z1) for _, a, z0, b, z1 in art]
    if lamps:
        LT.draw_on_wall(S, lamps, ceil)
    if hung:
        solid += LT.draw_hung(S, hung, ceil)
    if mat or w.get("paper"):
        solid += [(u - 70, z - 70, u + 70, z + 70) for u, z, _ in dev] + [(h(0.7), ceil - h(4.4), h(2.3 + 1.5 * len(tag)), ceil - h(0.8))]
    if mat:
        FN.pattern(S, mat, L, ceil, solid, D.sc, dims, w.get("design"), plan)
    if w.get("paper") and (not mat or w.get("design")):   # обой: хээ, рулоны заадас; загвартай хананд хажуугийн үлдсэн хэсэгт
        PP.draw(S, w["paper"], L, ceil, solid + [(a, 0, b, ceil) for a, b in list(w["glass"]) + (WD.spans(w["design"]) if mat else [])], D.sc)
    S.text(T_, tag, (h(1.5) + (0 if not lean or w.get("eave") else next((u for u in range(0, int(L), 50) if lean_at(lean, u) > ceil - 5), 0)), ceil - h(2.6)), 2.0, "l")
    S.text(T_, title[0], (0, ceil + h(7.5)), 3.0, "l")
    S.text(T_, title[1], (0, ceil + h(3)), 2.2, "l")
    # түвшний тэмдэг: шал, тааз
    for z, lab in ((0, "±0.000"), (ceil, f"+{ceil / 1000:.3f}")):
        S.pl("A-ANNO-SYMB", [(-h(2.5), z), (-h(3.7), z + h(2)), (-h(1.3), z + h(2))])
        S.text("A-ANNO-SYMB", lab, (-h(6.5), z + h(3.6)), 2.0)
    pts = sorted({0.0, L} | {v for _, a, b in w["open"] for v in (a, b)})
    segs = [(a, b) for a, b in zip(pts, pts[1:]) if b - a >= 30]
    for (a, b), u in zip(segs, PR._dim_text_slots(D, segs)):
        S.dim((a, 0), (b, 0), ((a + b) / 2, -h(6)), (u, -h(6) + h(2.3)) if abs(u - (a + b) / 2) > 1 else None)
    if len(segs) > 1:
        S.dim((0, 0), (L, 0), (L / 2, -h(12)))
    z = sorted(zs)
    segs = [(a, b) for a, b in zip(z, z[1:]) if b - a >= 30]
    wide = max(len(title[0]) * 3.0, len(title[1]) * 2.2) * 0.72 > L / D.sc + 3        # нарийн ханын нэр баруун талын хэмжээс дээгүүр гарна
    for (a, b), v in zip(segs, PR._dim_text_slots(D, segs, ceil + h(1.5) if wide else None)):
        S.dim((L, a), (L, b), (L + h(6), (a + b) / 2), (L + h(6) - h(2.3), v) if abs(v - (a + b) / 2) > 1 else None)
    if len(segs) > 1:
        S.dim((L, 0), (L, ceil), (L + h(12), ceil / 2))


def quantities(w, wet, ceil, mat=None, paint="ХӨ-1"):
    """Ханын өнгөлгөөний цэвэр хэмжээ: {'ХӨ-1': м², 'ХӨ-2': м², 'ХӨ-3': м², 'ПЛ-1': м}. Нээлхийг хассан, хаягдалгүй."""
    L, door_h = w["L"] - sum(b - a for t, a, b in w["open"] if t == "pass"), w.get("door_h", PR.DOOR_H)
    doors = [(a, b) for t, a, b in w["open"] if t in jarvis_plan.DOORS]
    top = min(SILL + PR.WIN_H, ceil - 50)

    def holes(z0, z1):
        n = sum((b - a) * max(0, min(z1, w.get("garage_h", 2200) if t == "garage" else door_h) - z0) for t, a, b in w["open"] if t in jarvis_plan.DOORS)
        return n + sum((b - a) * max(0, min(z1, top) - max(z0, SILL)) for t, a, b in w["open"] if t == "window" and (a, b) not in w["win"]) + sum(WN.hole(s, z0, z1) for s in w["win"].values())
    cut = lambda z0, z1: sum((b - a) * max(0, z1 - max(z, z0)) for a, z, b, _ in over(w, L, ceil)) if not w.get("eave") else 0       # налуугаар тайрагдсан хэсэг; карнизын талд налуу нь өөрөө будагдана
    glass = sum(b - a for a, b in w["glass"])
    in_glass = sum(max(0, min(b, q) - max(a, p)) for a, b in doors for p, q in w["glass"])
    out = {}
    if glass:
        out["ХӨ-3"] = glass * ceil - in_glass * door_h
    if wet:
        out["ХӨ-2"] = L * TILE_Z - holes(0, TILE_Z) - cut(0, TILE_Z)
        out["ХӨ-1"] = L * (ceil - TILE_Z) - holes(TILE_Z, ceil) - cut(TILE_Z, ceil)
    else:
        out["ХӨ-1"] = (L - glass) * ceil - holes(0, ceil) - cut(0, ceil) + in_glass * door_h
        out["ПЛ-1"] = sum(b - a for a, b in jarvis_plan._subtract(0, w["L"], doors + [(a, b) for t, a, b in w["open"] if t == "pass"] + [q for q, s in w["win"].items() if s["sill"] < 100] + list(w["glass"]))) * 1000
    if mat and "ХӨ-1" in out:      # онцлох хана: будгийн оронд хавтан
        whole, part = out.pop("ХӨ-1"), WD.area(w["design"]) if w.get("design") else None
        out[FN.MATS[mat]["code"]] = whole if part is None else min(whole, part)
        if part is not None and whole - part > 1000:              # загварын гадна үлдсэн хэсэг будагтай
            out[paint] = whole - part
    elif paint != "ХӨ-1" and "ХӨ-1" in out:                       # өөр өнгийн будагтай өрөө (jarvis_wallpaint)
        out[paint] = out.pop("ХӨ-1")
    out.update(FR.area(w))                                        # дэлгүүрийн хавтан сонгосон тавилгын нүүр
    return {k: v / 1e6 for k, v in out.items() if v > 1000}


class _Sub:
    """Builder-ийн зурах үйлдлүүдийг (dx, dy)-ээр шилжүүлсэн харагдац."""

    def __init__(self, B, dx, dy):
        self.B, self.h, self.at, self.m = B, B.h, (dx, dy), (lambda p: (p[0] + dx, p[1] + dy))

    def sub(self, dx, dy):
        return _Sub(self.B, self.at[0] + dx, self.at[1] + dy)

    def pl(self, layer, pts, closed=True):
        self.B.pl(layer, [self.m(p) for p in pts], closed)

    def line(self, layer, a, b):
        self.B.line(layer, self.m(a), self.m(b))

    def circle(self, layer, c, r):
        self.B.circle(layer, self.m(c), r)

    def text(self, layer, s, p, hmm, align="c"):
        self.B.text(layer, s, self.m(p), hmm, align)

    def dim(self, a, b, tp, txt=None):
        self.B.dim(self.m(a), self.m(b), self.m(tp), self.m(txt) if txt else None)


class _Elev(PR.Builder):
    def sub(self, dx, dy):
        return _Sub(self, dx, dy)


# ---------- Хуудаслалт ----------
LEFT, RIGHT, BELOW, ABOVE = 13.0, 17.0, 15.0, 11.0   # нэг дэлгээсийн эргэн тойрны зай, хуудасны мм
STRIP = 48.0                                        # доод зурвас: байршлын схем, өнгөлгөөний хэмжээ


def collect(plan, furniture_fn=None):
    """Бүх өрөөний ханууд, өрөө өрөөгөөр: дэс дугаар нь "Дэлгээс 01, 02..."."""
    types, grid = PR.opening_types(plan), PR.shared_axes(plan)
    out, own, papers = [], WP.rooms(plan)[0], PP.rooms(plan)[0]
    for li, lv in enumerate(plan["levels"]):
        B, _ = PR.floor_ops(plan, li, 100, types, grid=grid, furniture_fn=furniture_fn, tables=False)
        for idx, (rect, r, num, area) in enumerate(B.room_rects):
            if "шат" in PR._fold(r["name"]):
                continue
            kind = _kind(r["name"])
            walls = room_walls(B, plan, lv, idx, rect)
            dev = devices(walls, kind)
            for s in ORDER:
                w = walls[s]
                wet = is_wet(plan, kind)
                full = w["glass"] and sum(b - a for a, b in w["glass"]) > 0.9 * w["L"]
                tag = "ХӨ-2 / ХӨ-1" if wet else ("ХӨ-3" if full else ("ХӨ-1, ХӨ-3" if w["glass"] else "ХӨ-1"))
                paint = WP.tag(own, li, idx, s)
                if (li, idx, s) in papers and not wet and not full:
                    paint, w["paper"], w["paper_own"] = papers[(li, idx, s)]
                tag = tag.replace("ХӨ-1", paint)
                out.append({"n": len(out) + 1, "idx": idx, "kind": kind, "room": f"{num} {r['name']}", "side": s, "level": li, "rect": PR.net_rect(r, plan),
                            "wall": w, "dev": [(u, z, t) for q, u, z, t in dev if q == s], "wet": wet, "tag": tag, "paint": paint})
    FN.choose(plan, out)
    FN.hang(plan, out, ceiling_z(plan))
    for t in out:                                      # налууд багтахгүй зураг, унтраалга, залгуур
        lean = t["wall"].get("lean")
        if lean:
            fits = lambda a, b, z: min(lean_at(lean, u) for u in (a, (a + b) / 2, b)) > z + 40
            t["art"] = [q for q in t.get("art", []) if fits(q[1], q[3], q[4])]
            t["dev"] = [(u, z, k) for u, z, k in t["dev"] if fits(u - 45, u + 45, z + 45)]
    FR.mark(plan, out, ceiling_z(plan))
    return out


def sheets(plan, furniture_fn=None, finish=None, x0=0.0):
    """Дэлгээсийн хуудсууд: [(Builder, төв, масштаб, [дэлгээс])]. x0: загварт эхлэх x."""
    walls = collect(plan, furniture_fn)
    ceil = ceiling_z(plan)
    rooms = LT.design(plan) if plan.get("light") and (plan.get("deskled") or plan.get("lamps")) else []
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    longest = max(t["wall"]["L"] for t in walls)
    sc = next((s for s in (50, 100, 200) if longest / s + LEFT + RIGHT <= vw - 4 and ceil / s + BELOW + ABOVE <= vh - STRIP), 200)
    pitch = ceil / sc + BELOW + ABOVE
    per = max(1, int((vh - STRIP) // pitch))
    pages, rows, cur, used = [], [], [], 0.0
    sheet = lambda t: ". " + FN.NV.note(plan, t["wall"]["L"], ceil, t["zone"]) if t.get("mat") == "bamboo" else ""      # хулсан хавтан: гадаргуу, хуваалт, залгаас

    def flush(page=False):
        nonlocal rows, cur, used
        if cur:
            rows.append(cur)
        cur, used = [], 0.0
        if rows and (page or len(rows) == per):
            pages.append(rows)
            rows = []
    for i, t in enumerate(walls):
        need = LEFT + max(t["wall"]["L"] / sc + RIGHT, len(t["room"] + sheet(t)) * 1.5 + 8)
        if i and walls[i - 1]["level"] != t["level"]:
            flush(True)
        elif cur and used + need > vw - 2:
            flush()
        cur.append((used, t))
        used += need
    flush(True)
    out = []
    for rows in pages:
        D = _Elev(sc)
        for i, row in enumerate(rows):
            floor = (vh - ABOVE - i * pitch) * sc - ceil
            for u, t in row:
                draw_wall(D, t["wall"], t["dev"], (f"Дэлгээс {t['n']:02d}", f"{t['room']} ({SIDE_MN[t['side']]})" + sheet(t)), t["tag"], t["wet"],
                          ceil, x0 + (u + LEFT) * sc, floor, t.get("mat"), t.get("art", ()), LT.on_wall(plan, t, ceil),
                          CT.dims(plan, {"panel": "board", "stone": "stone"}.get(t.get("mat"), "")), LT.hung_on(plan, rooms, t, ceil), plan)
        shown = [t for row in rows for _, t in row]
        _key_plan(D, x0 + 4 * sc, (STRIP - 6) * sc, plan, shown)
        _legend(D, x0 + 128 * sc, (STRIP - 9) * sc, finish or "Будаг, цайвар өнгө", plan, shown, ceil)
        out.append((D, (x0 + vw * sc / 2, vh * sc / 2), sc, shown))
        x0 += vw * sc + 5000
    return out


def _key_plan(D, x, y, plan, shown):
    """Байршлын схем: энэ хуудсанд байгаа ханууд тод шугам, дугаартай. (x, y): зүүн дээд булан."""
    W, H = plan["w"] * 1000, plan["d"] * 1000
    k = min(D.h(112) / W, D.h(STRIP - 12) / H)
    lv = plan["levels"][shown[0]["level"]]
    P = lambda a, b: (x + a * k, y - H * k + b * k)
    D.text(T_, "Байршлын схем", (x, y + D.h(3)), 2.2, "l")
    for r in lv["rooms"]:
        a, b, c, d = PR.net_rect(r, plan)
        D.pl("A-WALL-INT", [P(a, b), P(c, b), P(c, d), P(a, d)])
    D.pl("A-WALL-INT", [P(0, 0), P(W, 0), P(W, H), P(0, H)])
    q, taken = D.h(0.35), []
    for t in shown:
        a, b, c, d = t["rect"]
        e = {"back": (a, d, c, d), "front": (a, b, c, b), "left": (a, b, a, d), "right": (c, b, c, d)}[t["side"]]
        (p0, p1), nx, ny = (P(*e[:2]), P(*e[2:])), *{"back": (0, -1), "front": (0, 1), "left": (1, 0), "right": (-1, 0)}[t["side"]]
        box = [(p0[0], p0[1]), (p1[0], p1[1]), (p1[0] + nx * 2 * q, p1[1] + ny * 2 * q), (p0[0] + nx * 2 * q, p0[1] + ny * 2 * q)]
        D.pl("A-ANNO-SYMB", box, hatch=("A-ANNO-SYMB", "SOLID", 1))
        same = [q_["n"] for q_ in shown if q_["rect"] == t["rect"]]
        if len(same) > 1 and min((c - a) * k, (d - b) * k) < D.h(13):   # жижиг өрөө: голд нь нэг бичиг (А, Б, В, Г дарааллаар)
            if t["n"] == same[0]:
                D.text(T_, f"{same[0]:02d}-{same[-1]:02d}", P((a + c) / 2, (b + d) / 2), 1.7)
            continue
        hw, hh = D.h(1.7), D.h(1.5)
        best = None
        for f, e in [(f, e) for e in (0, 3.4) for f in (0.5, 0.3, 0.7, 0.15, 0.85)]:   # давхцахгүй цэг
            m = (p0[0] + (p1[0] - p0[0]) * f + nx * D.h(2.4 + e), p0[1] + (p1[1] - p0[1]) * f + ny * D.h(2.1 + e * 0.9))
            bx = (m[0] - hw, m[1] - hh, m[0] + hw, m[1] + hh)
            n = sum(PR._overlap(bx, o) for o in taken)
            if best is None or n < best[0]:
                best = (n, m, bx)
        taken.append(best[2])
        D.text(T_, f"{t['n']:02d}", best[1], 1.7)


def _legend(D, x, y, finish, plan, shown, ceil):
    """Зөвхөн энэ хуудсанд байгаа өнгөлгөө, цэвэр хэмжээтэй нь."""
    total = {}
    for t in shown:
        for k, v in quantities(t["wall"], t["wet"], ceil, t.get("mat"), t["paint"]).items():
            total[k] = total.get(k, 0) + v
    names = finish_names(finish, plan=plan)
    rows = [(k, names[k], f"{total[k]:.1f} " + ("м" if k == "ПЛ-1" else "м²")) for k in names if k in total]
    b = PR._table(D, x, y, "Ханын өнгөлгөө, энэ хуудсанд", [("Тэмдэг", 16), ("Материал", 112), ("Хэмжээ", 22)], rows,
                  row_mm=min(7, (STRIP - 10) / (len(rows) + 1)))     # олон мөртэй бол зурвасандаа багтаана
    nx = x + D.h(156)
    tv = any(n == "_screen" for t in shown for n, *_ in t["wall"]["items"])
    for i, s in enumerate((f"○ залгуур h={SOCKET_Z} (тавцан {COUNTER_Z}" + (f", дэлгэц {SCREEN_Z})" if tv else f", ор {BED_Z})" if any(z == BED_Z for t in shown for _, z, _ in t["dev"]) else ")"), f"□ унтраалга h={SWITCH_Z}",
                           "А дээд, Б баруун, В доод, Г зүүн хана", "Хэмжээ цэвэр, хаягдал ороогүй.", "Бүх хэмжээг газар дээр нь",
                           "хэмжиж баталгаажуулна.") + (("ЗР, ТЛ, НХ, ХЦ: чимэглэлийн тэмдэг" + (", ХБ: ханын гэрэл." if any(a[0].startswith("ХБ-") for t in shown for a in t.get("art") or ()) else "."),) if any(t.get("art") for t in shown) else ())):
        D.text(T_, s, (nx, y - D.h(2 + 4.6 * i)), 2.0, "l")
    return b


def finish_names(finish, walls=(), plan=None):
    """{код: нэр}. Хэрэглэгч бодит бараа сонгосон бол (plan["products"]) ерөнхий нэрийн оронд тэр нь."""
    real = {**CT.labels(plan or {}), **FR.names(plan)}
    if "ХӨ-2" in real:
        real["ХӨ-2"] = f"{real['ХӨ-2']}, h={TILE_Z} мм"
    if FN.NV.wood_hex(plan or {}) and (finish or "").startswith("Бараан модон хавтан"):      # модон ханатай хэв маяг: сонгосон veneer-ийн нэрээр
        finish = f"Модон хавтан, {FN.NV.WOODS[FN.NV.clean(plan['veneer'])['wood']][0]}" + finish[len("Бараан модон хавтан"):]
    out = {**{"ХӨ-1": finish or "Будаг, цайвар өнгө", **WP.labels(plan or {}), **(PP.labels(plan) if plan else {}), "ХӨ-2": f"Керамик хавтан h={TILE_Z} мм, дээш нь чийгэнд тэсвэртэй будаг",
            "ХӨ-3": "Шилэн хаалт, 10 мм хатууруулсан шил"}, **FN.names(walls, plan), "ПЛ-1": "Плинтус h=80 мм", **{c: "" for c in FR.CODE.values() if c in real}}
    return {k: real.get(k, v) for k, v in out.items()}


def wall_totals(plan, furniture_fn=None):
    """Бүх ханын өнгөлгөөний нийлбэр."""
    ceil, total = ceiling_z(plan), {}
    for t in collect(plan, furniture_fn):
        for k, v in quantities(t["wall"], t["wet"], ceil, t.get("mat"), t["paint"]).items():
            total[k] = total.get(k, 0) + v
    return total


def renumber(res):
    """Хуудасны дугаар (1/9), нэрийн урд талын дугаарыг дарааллаар нь шинэчилнэ."""
    n = len(res["sheets"])
    for k, sh in enumerate(res["sheets"]):
        sh["name"] = f"{k + 1:02d} " + re.sub(r"^\d+ ", "", sh["name"])
        sh["paper"] = [op[:2] + (f"{k + 1}/{n}",) + op[3:] if op[0] == "text" and re.fullmatch(r"\d+/\d+", str(op[2])) else op
                       for op in sh["paper"]]


def marker(B, rect):
    """План дээрх дэлгээсний тэмдэг: А, Б, В, Г үсэг тухайн ханынхаа зүг. Чөлөөт байрлал хайна."""
    x0, y0, x1, y1 = rect
    r = B.h(5)
    best = None
    for i in range(13):
        for j in range(13):
            if x1 - x0 < 2 * r or y1 - y0 < 2 * r:
                return False
            c = (x0 + r + (x1 - x0 - 2 * r) * i / 12, y0 + r + (y1 - y0 - 2 * r) * j / 12)
            box = (c[0] - r, c[1] - r, c[0] + r, c[1] + r)
            hits = sum(PR._overlap(box, b) for b in list(B.boxes) + list(B.doorz))
            key = (hits, abs(i - 6) + abs(j - 6))
            if best is None or key < best[0]:
                best = (key, c, box)
    (hits, _), (x, y), box = best
    if hits:
        return False
    B.boxes.append(box)
    s = B.h(2)
    B.pl("A-ANNO-SYMB", [(x, y + s), (x + s, y), (x, y - s), (x - s, y)])
    for side, dx, dy in (("back", 0, 1), ("right", 1, 0), ("front", 0, -1), ("left", -1, 0)):
        B.text("A-ANNO-SYMB", SIDE_MN[side], (x + dx * B.h(3.6), y + dy * B.h(3.6)), 2.0)
    return True


def right_edge(res):
    """Загвар дахь бүх хуудасны (зураг ба харах цонх) баруун ирмэг."""
    w = (PR.VIEW[2] - PR.VIEW[0]) / 2
    return max(max(sh["bbox"][2], sh["center"][0] + w * sh["sc"]) for sh in res["sheets"])


def append(res, plan, furniture_fn=None, finish=None, project="", author="JARVIS"):
    """Бэлэн иж бүрдэлд ханын дэлгээсийн хуудсуудыг нэмж, хуудасны дугаарыг шинэчилнэ."""
    x0 = right_edge(res) + 15000
    made = sheets(plan, furniture_fn, finish, x0)
    bad = []
    for k, (D, center, sc, shown) in enumerate(made):
        title = f"Дэлгээс {shown[0]['n']:02d}" + (f"-{shown[-1]['n']:02d}" if len(shown) > 1 else "")
        info = {"project": project, "sheet_title": title, "scale": f"1:{sc}", "sheet": "1/1",
                "date": date.today().strftime("%Y.%m.%d"), "author": author}
        res["sheets"].append({"name": f"{len(res['sheets']) + 1:02d} {title}", "center": center, "sc": sc,
                              "paper": PR.title_block(info), "bbox": PR._bbox(D.ops), "ops": D.ops, "elev": True})
        res["model"] = res["model"] + D.ops
        bad += PR.text_overlaps(D.ops)
    renumber(res)
    count = made[-1][3][-1]["n"]
    res["checks"].append(("warn" if bad else "pass", "Ханын дэлгээс (өрөө бүрийн 4 хана)",
                          f"{count} хана, {len(made)} хуудас" + (f", {len(bad)} бичиг ойрхон ({', '.join(bad[:2])})" if bad else "")))
    res["elevations"] = len(made)
    res["walls"] = count
    return res
