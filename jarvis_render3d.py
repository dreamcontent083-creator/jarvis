"""JARVIS: өрөөний дотор 3D рендерийн сцен (Blender-ийн blender/jarvis_interior3d.py-д өгөх JSON).

Зурагтай ижил байхын тулд юуг ч шинээр сонгохгүй: хана, материал, чимэглэл нь jarvis_elev.collect (jarvis_finish), гэрэл нь
jarvis_light.design, тавилга нь jarvis_acadpro.floor_ops-ийн яг тавьсан байрлал, шал, тааз нь jarvis_interior.FINISH.
Энд нэмэгддэг нь зөвхөн камер ба хэв маягийн өнгө. Хэмжээ: оролт мм, гаралт метр.
"""
import math
import re

import jarvis_acadpro as PR
import jarvis_cafe as JC
import jarvis_carpet as CP
import jarvis_catalog as CT
import jarvis_elev as EL
import jarvis_finish as FN
import jarvis_form as FM
import jarvis_walls as WD
import jarvis_fronts as FR
import jarvis_harmony as HM
import jarvis_interior as JI
import jarvis_kitchen as KT
import jarvis_modern as MD
import jarvis_lamps as LP
import jarvis_sconce as SC
import jarvis_shop as SH
import jarvis_shopsign as SG
import jarvis_ceiling as CL
import jarvis_light as LT
import jarvis_parquet as PQ
import jarvis_plan
import jarvis_veneer as NV
import jarvis_wardrobe as WR
import jarvis_window as WN

# Хэв маяг → өнгө. Төрлүүд нь jarvis_interior.FINISH-ийн тайлбартай таарна (LVT, паркет, гантиг, хивс, задгай тааз ...).
PALETTE = {
    "scandinavian": {"floor": ("plank", "C4A277"), "wet": ("tile", "B9B8B3"), "wall": ("paint", "F1ECE2"), "ceil": "F6F5F2",
                     "wood": "CDAA7D", "plaster": "D9CBB4", "metal": "2A2A2C", "fabric": "7F8C86", "seat": "3E4447", "top": "EDEBE6"},
    "warm_minimal": {"floor": ("plank", "BE9E7B"), "wet": ("tile", "CDBCA2"), "wall": ("plaster", "E2D3BB"), "ceil": "F6F3EE",
                     "wood": "BF9A6E", "plaster": "D8C4A6", "metal": "4A4038", "fabric": "B7A68E", "seat": "6B5D4E", "top": "E9E1D3"},
    "japandi": {"floor": ("plank", "CBAE87"), "wet": ("tile", "ACA69B"), "wall": ("plaster", "E0D4C1"), "ceil": "F3EFE8",
                "wood": "B78E60", "plaster": "D5C5AB", "metal": "2B2724", "fabric": "9A9484", "seat": "4B463E", "top": "D9CDBA"},
    "organic_modern": {"floor": ("plank", "B58C60"), "wet": ("tile", "C3B7A3"), "wall": ("plaster", "D3BFA5"), "ceil": "F4F0E8",
                       "wood": "A97F54", "plaster": "C8AF90", "metal": "5A4A38", "fabric": "7D8062", "seat": "5E6048", "top": "DDD2C0"},
    "luxury_modern": {"floor": ("marble", "E9E4DA"), "wet": ("marble", "E4DED3"), "wall": ("panel", "71503A"), "wall0": ("panel", "4A3527"), "ceil": "F3F0EA",
                      "wood": "71503A", "wood0": "4E3626", "plaster": "CDBFA9", "metal": "B08D4F", "fabric": "8C7B66", "seat": "2F3A3A", "top": "EFEAE2"},
    "modern_classic": {"floor": ("herringbone", "A97E53"), "wet": ("marble", "E7E2D8"), "wall": ("molding", "EFEAE0"), "ceil": "F7F5F0",
                       "wood": "7D5A41", "wood0": "5B3E2B", "plaster": "DDD0BB", "metal": "B08D4F", "fabric": "8E99A3", "seat": "3C4A58", "top": "F0ECE4"},
    "soft_loft": {"floor": ("cement", "97938C"), "wet": ("tile", "8D8B87"), "wall": ("brick", "B98A72"), "ceil": "1D1D1F",
                  "wood": "9C744B", "plaster": "B5AEA3", "metal": "1E1E20", "fabric": "6C5B4B", "seat": "3B2F28", "top": "7B756C"},
    "mongolian": {"floor": ("plank", "B07C4C"), "wet": ("tile", "CDBCA2"), "wall": ("plaster", "EFE8DA"), "ceil": "F5F1E9",
                  "wood": "7A4B2B", "plaster": "DCCBB0", "metal": "A9854A", "fabric": "8C2F2A", "seat": "2F4E6E", "top": "E6DCC9"},
    "japanese": {"floor": ("plank", "D2B68C"), "wet": ("tile", "9D9A94"), "wall": ("plaster", "DCCDB2"), "ceil": "F1ECE2",
                 "wood": "C29A68", "plaster": "CDB994", "metal": "2B2724", "fabric": "8F8B76", "seat": "3F4238", "top": "D5C9B4"},
    "hanok": {"floor": ("plank", "B98F5E"), "wet": ("tile", "A9A7A2"), "wall": ("plaster", "F1EDE4"), "ceil": "F5F2EA",
              "wood": "6B4429", "plaster": "DDD3C1", "metal": "2C2622", "fabric": "A3A88F", "seat": "5A5347", "top": "D9D2C4"},
    "trend_2026": {"floor": ("plank", "B39574"), "wet": ("tile", "CFC6B8"), "wall": ("plaster", "E6DDD0"), "ceil": "F6F4EF",
                   "wood": "80593F", "wood0": "6A4A35", "plaster": "D6CAB8", "metal": "8C7050", "fabric": "B7A48D", "seat": "7A6958", "top": "E3DACB"},
    "tech_gaming": {"floor": ("carpet", "31343A"), "wet": ("tile", "3F4247"), "wall": ("paint", "34373E"), "ceil": "18191C",
                    "wood": "4A4C52", "plaster": "4B4E57", "metal": "15161A", "fabric": "3B4A6B", "seat": "202227", "top": "2B2D33"},
}
# Барааны нэрэн дэх өнгө → рендерийн өнгө (дэлгүүр яг өнгийг нь тоогоор бичдэггүй тул ойролцоо)
TONES = {"board": ((("travertin", "milk"), "DCD2C2"), (("walnut", "хушга"), "6A4830"), (("espresso", "wenge", "венге"), "33241C"), (("black", "хар "), "262527"), (("white", "цагаан"), "EFEDE7"),
                   (("grey", "gray", "саарал"), "9D9B96"), (("dark", "smoked", "бараан"), "4B3526"), (("oak", "царс"), "BD9A6C"), (("pine", "нарс"), "D3B282")),
         "stone": ((("black", "nero", "хар "), "2C2B2B"), (("white", "calacatta", "carrara", "statuario", "цагаан"), "E8E5DF"), (("grey", "gray", "саарал", "cement"), "A3A09A"),
                   (("brown", "emperador", "бор"), "6E5542"), (("beige", "cream", "travertin", "шаргал", "ivory"), "CDBDA2"))}
EYE = 1.3                                   # камерын өндөр, м
# Газрын төрөл → уур амьсгал: key: нар, fill: ерөнхий гэрлийн жигд байдал, contrast (0-1), kelvin: гэрлийн дулаан. main үүнийг jarvis_styles.mood-оор солино
MOOD = {"office": {"key": 0.7, "fill": 0.55, "contrast": 0.5, "kelvin": 4300}, "cafe": {"key": 0.8, "fill": 0.35, "contrast": 0.6, "kelvin": 3300},
        "restaurant": {"key": 0.5, "fill": 0.25, "contrast": 0.7, "kelvin": 3000}, None: {"key": 0.8, "fill": 0.4, "contrast": 0.5, "kelvin": 3400}}
# Нэрлээгүй үед эхэлж рендерлэх өрөөнүүд
FIRST = ("dining", "reception", "open", "meeting", "manager", "living", "game", "bedroom", "pool", "treat", "sauna", "relax", "kitchen", "groom", "change", "lab", "other", "corridor", "wc")
WORDS = ["дотор", "dotor", "dotood", "дотоод", "интерьер", "interior", "interier", "интериор", "өрөө", "uruu", "oroo", "uruunii", "өрөөний"]
OUTSIDE = ["гадна", "gadna", "гадаа", "gadaa", "фасад", "fasad", "facade", "exterior", "барилгын", "barilgiin", "урдаас", "urdaas",
           "нүүр тал", "nuur tal", "өвөл", "өвлий", "uvul", "uvlii", "ovol", "ovlii", "winter", "цас", "tsas", "snow"]
ALL = ["бүх", "buh", "bugd", "бүгд", "all!"]
MORE_ROOMS = {"wc": ["ариун цэвр", "ariun tsevr", "жорлон", "jorlon", "угаалг", "ugaalg"], "other": []}


# ---------- Хүсэлт ----------
def wanted(c, has):
    """Командад нэрлэсэн өрөөний төрлүүд. Кофе шоп гэдгийг "кофе цэг"-тэй андуурахгүй. has(үгс): main-ийн _has."""
    for w in sorted(JC.WORDS, key=len, reverse=True):
        if w in c:
            return []
    return [k for k, words in {**FN.ROOMS, **MORE_ROOMS}.items() if words and has(words)]


def is_inside(plan, c, has):
    """Дотор рендер хийх үү: оффис, кофе шоп, ресторанд үндсэн нь дотор тал; айлд нэрлэсэн үед эсвэл өнгөлгөө сонгосон бол."""
    if has(OUTSIDE):
        return False
    if plan.get("purpose") in PR.PUBLIC or plan.get("blind"):
        return True
    return has(WORDS) or bool(wanted(c, has)) or any(plan.get(k) for k in ("accent", "decor", "light"))


def paint_hex(text):
    """Будгийн NCS код ("S 0603-Y60R") → ойролцоо өнгө "RRGGBB"; "#RRGGBB" бол тэр нь. Танихгүй бол None."""
    m = re.search(r"#([0-9A-Fa-f]{6})\b", text or "")
    if m:
        return m.group(1).upper()
    import jarvis_wallpaint as WP
    if WP.hex_of(text):                                   # Samhwa-гийн хуудасны жинхэнэ өнгө
        return WP.hex_of(text)
    m = re.search(r"\bS? ?(\d\d)(\d\d)-(N|[YRBG](?:(\d\d)[YRBG])?)", text or "")
    if not m:
        return None
    s, c, hue = 0.8 * int(m.group(1)) / 100, min(1.8 * int(m.group(2)), 14 + int(m.group(2))) / 100, m.group(3)
    s = min(s, 1 - c)
    pure = {"Y": (255, 211, 0), "R": (196, 2, 51), "B": (0, 135, 189), "G": (0, 159, 107), "N": (255, 255, 255)}
    f = int(m.group(4) or 0) / 100
    h = [a + (b - a) * f for a, b in zip(pure[hue[0]], pure[hue[-1]])]
    return "".join(f"{round((255 * (1 - s - c) + v * c)):02X}" for v in h)


def shop(plan, pal):
    """Дэлгүүрээс сонгосон бараа рендерт: будгийн өнгө, хавтан, чулууны өнгө ба хэмжээ. (палитр, {'panel': .., 'stone': ..})"""
    have, pal, out = CT.clean(plan.get("products")), dict(pal), {}
    if NV.wood_hex(plan):                                 # сонгосон модны өнгө; гал тогоо, даавууны хослол хэвээр үлдэнэ (wood0)
        pal["wood0"], pal["wood"] = pal.get("wood0", pal["wood"]), NV.lit(NV.wood_hex(plan))
        if pal["wall"][0] == "panel":                     # модон хавтантай хана
            pal["wall0"], pal["wall"] = pal.get("wall0", pal["wall"]), ("panel", pal["wood"])
    steel = ((plan.get("tones") or {}).get("all") or {}).get("metal")
    if HM.exact("metal", steel):
        pal["metal"] = HM.exact("metal", steel)[1]
    elif steel in HM.METALS:                                # хэрэглэгчийн дүрмээр (jarvis_rules) байшин даяарх металл
        pal["metal"] = HM.METALS[steel][1]
    tint = paint_hex((have.get("paint") or {}).get("color"))
    if tint and (pal["wall"][0] != "concrete" or "paint" in (plan.get("mine") or [])):      # ил бетоныг зөвхөн хэрэглэгчийн нэрлэсэн будаг дарна
        pal["wall"] = (pal["wall"][0] if pal["wall"][0] == "molding" else "paint", tint)
    tone = lambda kind, name, base: next((h for words, h in TONES[kind] if any(w in name for w in words)), base)
    if have.get("floor"):
        name = have["floor"]["name"].lower()
        stone = re.search(r"плита|керамо|чулуу|гранит|tile|marble|гантиг", name)
        pal["floor"] = ("tile", tone("stone", name, pal["wet"][1])) if stone else ("plank", tone("board", name, pal["floor"][1]))
    for kind, mat, base in (("board", "panel", pal["wood"]), ("stone", "stone", "B9AE9C")):
        r = have.get(kind) or {}
        name = r.get("name", "").lower()
        out[mat] = {"c": r["color"][1:] if kind == "board" and HM.HEX.fullmatch(r.get("color", "")[1:]) else tone(kind, name, base), "wood": kind == "board" and not re.search(r"travertin|marble|stone|concrete|гантиг|чулуу|цагаан|white|саарал|gr[ea]y|[^a-z]u\d{3}", " " + name), "size": [v / 1000 for v in CT.dims(plan, kind) or ()]}
    return pal, out


# ---------- Геометр ----------
m = lambda v: round(v / 1000.0, 4)


def _side(B, rect, name, box, L):
    """Тавилга аль хананд наалдсан бэ."""
    if box in B.sides and B.sides[box] != "center":
        return B.sides[box]
    if name == "_frontbar":
        return B.bar["side"]
    near = {"back": rect[3] - box[3], "left": box[0] - rect[0], "right": rect[2] - box[2], "front": box[1] - rect[1]}
    fit = lambda s: abs(((box[2] - box[0]) if s in ("back", "front") else (box[3] - box[1])) - L) < 3
    return min(near, key=lambda s: (not fit(s), near[s]))


def _solids(a0, b0, a1, b1, holes):
    """Тэгш өнцөгтөөс нүхнүүдийг хассан хэсгүүд: [(a0, b0, a1, b1)]."""
    out = [(a0, b0, a1, b1)]
    for h in holes:
        nxt = []
        for x0, y0, x1, y1 in out:
            if h[2] <= x0 or h[0] >= x1 or h[3] <= y0 or h[1] >= y1:
                nxt.append((x0, y0, x1, y1))
                continue
            p, q, r, s = max(x0, h[0]), max(y0, h[1]), min(x1, h[2]), min(y1, h[3])
            nxt += [t for t in ((x0, y0, p, y1), (r, y0, x1, y1), (p, y0, r, q), (p, s, r, y1)) if t[2] - t[0] > 0.5 and t[3] - t[1] > 0.5]
        out = nxt
    return out


def _structure(plan, li, H):
    """Хана, шил, хаалга, цонх: {'walls': [6 тоо], 'glass': [...], 'doors': [...], 'windows': [...]} метрээр."""
    lv = plan["levels"][li]
    W, D = plan["w"] * 1000, plan["d"] * 1000
    T, TI = PR.wall_t(plan)
    out = {"walls": [], "glass": [], "doors": [], "windows": []}
    top = min(EL.SILL + PR.WIN_H, EL.ceiling_z(plan) - 50)
    k = 0           # хонхор хашаатай (Г, П хэлбэр) хэсгийн хана хүрээнээсээ хэдэн мм дотогш
    geo = {"front": lambda a, z0, b, z1: (a, k, z0, b, k + T, z1), "back": lambda a, z0, b, z1: (a, D - k - T, z0, b, D - k, z1),
           "left": lambda a, z0, b, z1: (k, a, z0, k + T, b, z1), "right": lambda a, z0, b, z1: (W - k - T, a, z0, W - k, b, z1)}
    for side, box in geo.items():
        holes, T = [], PR.side_t(plan, side)
        for o in lv["openings"]:
            if o["side"] == side:
                a, b = o["pos"] * 1000, (o["pos"] + o["width"]) * 1000
                k = FM.wall_at(plan, side, o["pos"] + o["width"] / 2) * 1000
                door = o["type"] in jarvis_plan.DOORS
                look = WN.at(plan, li, o)
                if look:
                    holes += [(a + u, look["sill"], a + v, look["sill"] + h) for u, v, h in look["geom"]["cuts"]]
                    out["windows"].append({"box": [m(v) for v in box(a, look["sill"], b, look["top"])], "side": side, "ext": True, "look": WN.scene(look)})
                    continue
                holes.append((a, 0 if door else EL.SILL, b, PR.opening_h(plan, (o["type"], 0)) if door else top))
                out["doors" if door else "windows"].append({"box": [m(v) for v in box(*holes[-1])], "side": side, "ext": not (door and plan.get("solo"))})         # ганц өрөөний хаалга коридор руу: модон
        L = W if side in ("front", "back") else D
        for a, b, deep in FM.segments(plan, side):
            k, (a, b) = deep * 1000, (a * 1000, b * 1000)
            if side in ("left", "right"):
                a, b = max(a, PR.side_t(plan, "front")), min(b, L - PR.side_t(plan, "back"))
            out["walls"] += [[m(v) for v in box(*q)] for q in _solids(a, 0, b, H, [h for h in holes if h[2] > a and h[0] < b])]
    T = PR.wall_t(plan)[0]
    for y in plan.get("yards") or []:           # П хэлбэрийн хашааны хоёр хажуугийн хана
        if y["x"] > 0.02 and y["x"] + y["w"] < plan["w"] - 0.02:
            out["walls"] += [[m(v) for v in (c, y["y"] * 1000, 0, c + T, (y["y"] + y["d"]) * 1000, H)] for c in (y["x"] * 1000 - T, (y["x"] + y["w"]) * 1000)]
    out["slopes"] = [[[round(v, 4) for v in p] for p in q] for q in FM.slopes(plan, li, T / 1000)]        # мансард, A-frame-ийн налуу тааз
    walls, gaps = jarvis_plan.interior_walls(lv, plan["w"], plan["d"])
    rooms, glass = lv["rooms"], []
    for i, r in enumerate(rooms):
        for q in rooms[i + 1:]:
            if EL.is_glass(plan, r, q):
                glass += [(o, c * 1000, a * 1000, b * 1000) for o, c, a, b in jarvis_plan._shared(r, q, 0.05)]
    for o, c, a, b in walls:
        lo, hi = ("left", "right") if o == "h" else ("front", "back")
        c, a, b = c * 1000, max(a * 1000, PR.side_t(plan, lo)), min(b * 1000, (W if o == "h" else D) - PR.side_t(plan, hi))
        box = (lambda p, z0, q, z1, c=c: (p, c - TI / 2, z0, q, c + TI / 2, z1)) if o == "h" else \
              (lambda p, z0, q, z1, c=c: (c - TI / 2, p, z0, c + TI / 2, q, z1))
        gl = [(ga, gb) for go, gc, ga, gb in glass if go == o and abs(gc - c) < 20 and gb > a and ga < b]
        holes = []
        for go, gc, ga, gb in gaps:
            if go == o and abs(gc * 1000 - c) < 20:
                p, q = ga * 1000, gb * 1000
                holes.append((p, 0, q, 1000 * FM.hatch(plan, li, go, gc, PR.door_h(plan) / 1000, T / 1000)))
                g = any(x <= (p + q) / 2 <= y for x, y in gl)
                out["doors"].append({"box": [m(v) for v in box(*holes[-1])], "side": "front" if o == "h" else "left", "ext": False, "glass": g})
        for p, q in gl:
            p, q = max(p, a), min(q, b)
            for s in _solids(p, 0, q, EL.ceiling_z(plan), holes):
                out["glass"].append({"box": [m(v) for v in box(*s)], "along": "x" if o == "h" else "y"})
            holes.append((p, 0, q, EL.ceiling_z(plan)))
        out["walls"] += [[m(v) for v in box(*s)] for s in _solids(a, 0, b, H, holes)]
    for _, _, (o, c, a, b), kind in jarvis_plan.passes(lv):        # аркын дээд нуман хэсэг
        for p, q, z in jarvis_plan.arch_boxes(b - a, H / 1000) if kind == "arch" else []:
            p, q = a + p, a + q
            out["walls"].append([p, c - TI / 2000, z, q, c + TI / 2000, H / 1000] if o == "h" else [c - TI / 2000, p, z, c + TI / 2000, q, H / 1000])
    if PR.is_steel(plan):
        xs, ys = PR.shared_axes(plan)
        h = PR.STEEL_COL / 2
        out["columns"] = [[m(x - h), m(y - h), 0, m(x + h), m(y + h), m(H)] for x in xs for y in ys]
    return out


def _lamps(plan, rooms_l, food, B):
    """[(өрөөний idx, код, x, y, тал)], [(idx, код, тал, x0, y0, x1, y1)]: таазны хуудастай ижил."""
    fix, strips = [], []
    if plan.get("light") or plan.get("purpose") not in PR.PUBLIC:
        for r in rooms_l:
            fix += [(r["idx"], code, x, y, side) for code, x, y, side in r["fix"]]
            strips += [(r["idx"], code, side) + tuple(q) for code, side, *q in r["strips"]]
        return fix, strips
    for idx, (rect, r, _, _) in enumerate(B.room_rects):          # давхаргат гэрэлгүй хуучин хэлбэр (jarvis_interior._ceiling)
        k = EL._kind(r["name"])
        if k in ("wc", "server"):
            fix.append((idx, "ЦГ-2", (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2, None))
        elif k == "dining" and food:
            pend = [p for p in getattr(B, "lights", []) if rect[0] <= p[0] <= rect[2] and rect[1] <= p[1] <= rect[3]]
            fix += [(idx, "УГ", x, y, None) for x, y in pend]
            nx, ny = max(1, round((rect[2] - rect[0]) / 2000)), max(1, round((rect[3] - rect[1]) / 2000))
            for i in range(nx):
                for j in range(ny):
                    c = (rect[0] + (rect[2] - rect[0]) * (i + 0.5) / nx, rect[1] + (rect[3] - rect[1]) * (j + 0.5) / ny)
                    if all(math.dist(c, t) > 700 for t in pend):
                        fix.append((idx, "ЦГ-1", *c, None))
        else:
            fix += [(idx, "ГЛ", x, y, None) for x, y in LT.panel_spots(rect, k)]
    return fix, strips


def scene(plan, li=0, style="scandinavian", evening=False):
    """Нэг давхрын бүрэн сцен (JSON болох dict)."""
    import jarvis_scheme as SE
    fn = LT.furniture_fn(plan)
    walls = [t for t in EL.collect(plan, fn) if t["level"] == li]
    B, _ = PR.floor_ops(plan, li, 100, PR.opening_types(plan), grid=PR.shared_axes(plan), furniture_fn=fn, tables=False)
    ceil, H, food = EL.ceiling_z(plan), plan["storey"] * 1000, JC.is_food(plan)
    names = EL.finish_names(JI.FINISH.get(style, JI.FINISH["scandinavian"])[2], [t for t in walls if t.get("mat")], plan)
    design = [r for r in LT.design(plan) if r["level"] == li]
    fix, strips = _lamps(plan, design, food, B)
    fin = SE.finish(plan, JI.FINISH.get(style, JI.FINISH["scandinavian"]))
    sc = LT.SCENES[LT.EVENING if evening else 1]
    out = {"kind": "jarvis_interior", "modern": MD.on(plan), "style": style, "furn": plan.get("furn") or 0, "palette": PALETTE.get(style, PALETTE["scandinavian"]), "finish": list(fin),
           "boards": {}, "mood": dict(MOOD.get(plan.get("purpose"), MOOD[None])),
           "evening": bool(evening), "ceil": m(ceil), "hang": m(LT.hang_z(plan)), "h": m(H), "size": [plan["w"], plan["d"]], "purpose": "restaurant" if plan.get("purpose") in ("bar", "lounge") else "shop" if SH.is_shop(plan) else plan.get("purpose"), "shop": plan.get("purpose") if SH.is_shop(plan) else None,
           "level": li, "groups": dict(zip(LT.GROUPS, sc[1:])), "rooms": [], "items": [], "things": []}
    out["palette"], out["boards"] = shop(plan, out["palette"])
    if plan.get("scheme"):                                # нэг өрөөний зохицол: шал, таазны өнгө, буйдангийн загвар
        out["palette"], out["sofa"] = SE.paint(plan, out["palette"]), SE.clean(plan["scheme"]).get("sofa")
    out.update(_structure(plan, li, H))
    by = {r["idx"]: r for r in design}
    soft = {t["idx"]: CP.scene(t) for t in CP.rooms(plan) if t["level"] == li}      # хивсэнцэр
    zig = {t["idx"]: PQ.scene(t) for t in PQ.rooms(plan) if t["level"] == li}
    out["sconce_types"] = SC.scene({f[1] for f in fix if f[1] in SC.KEY})
    out["lamp_types"] = LP.scene({LP.KEY[f[1]] for f in fix if f[1] in LP.KEY})

    def hung(idx, code, x, y):
        """Унжсан гэрлийн доод ирмэг: зурагтай ижил."""
        return LP.pick(plan, LT.place_of(by[idx], x, y), ceil)[1]
    for idx, (rect, r, num, area) in enumerate(B.room_rects):
        kind = EL._kind(r["name"])
        zone = FN.zone(plan, kind, r["name"])
        stairs = "шат" in PR._fold(r["name"]) or "shat" in PR._fold(r["name"])
        wet = kind in ("wc", "kitchen")
        if plan.get("purpose") not in PR.PUBLIC and kind == "kitchen":
            wet = True
        grid = LT.panel_room(plan, zone) if plan.get("light") else (plan.get("purpose") in PR.PUBLIC and kind not in ("wc", "server", "dining"))
        room = {"idx": idx, "num": num, "name": r["name"], "kind": kind, "zone": "stairs" if stairs else zone, "area": round(area, 1),
                "rect": [m(v) for v in rect], "wet": wet, "grid": bool(grid), "walls": [],
                "fix": [[{LP.RAIL: "ЦГ-1"}.get(c, "УГ" if c in LP.KEY else SC.OLD if c in SC.KEY else c), m(x), m(y), s] for i, c, x, y, s in fix if i == idx],
                "lamps": [[LP.KEY[c], m(x), m(y), m(hung(idx, c, x, y))] for i, c, x, y, s in fix if i == idx and c in LP.KEY],
                "track": [[m(x), m(y)] for i, c, x, y, s in fix if i == idx and c == LP.RAIL],
                "strips": [[c, s] + [m(v) for v in q] for i, c, s, *q in strips if i == idx]}
        if idx in soft:
            room["carpet"] = soft[idx]
        if idx in zig:
            room["parquet"] = zig[idx]
        shape = by[idx].get("ceil") if idx in by else None
        if shape:                                    # таазны загвар: түвшин, рейк, зам; унжсан гэрэл, чиглүүлэгч тэр түвшнээсээ
            room["ceiling"] = CL.scene(shape)
            up = lambda q: m(CL.rise_at(shape, q[2], q[3]))
            room["fix_up"] = [up(q) for q in fix if q[0] == idx]
            room["lamps_up"] = [up(q) for q in fix if q[0] == idx and q[1] in LP.KEY]
        if food and kind == "dining" and getattr(B, "bar", None):
            room["bar"] = [m(v) for v in B.bar["box"]]
            room["bar_side"], room["bar_low"] = B.bar["side"], bool(B.bar["open_low"])
        for t in walls:
            if t["idx"] != idx:
                continue
            w = t["wall"]
            top = min(EL.SILL + PR.WIN_H, ceil - 50)
            holes = [[m(a), 0, m(b), m(w["door_h"] if k == "door" else PR.opening_h(plan, (k, 0)))] if k in jarvis_plan.DOORS else [m(a), m(EL.SILL), m(b), m(top)] for k, a, b in w["open"] if (a, b) not in w["win"]]
            cuts = [[m(a + u), m(s["sill"]), m(a + v), m(s["sill"] + h)] for (a, _), s in w["win"].items() for u, v, h in s["geom"]["cuts"]]
            code = FN.MATS[t["mat"]]["code"] if t.get("mat") else "ХӨ-2" if t["wet"] else t["paint"]
            room["walls"].append({"label": code + " " + re.sub(r" \(дэлгээс [^)]*\)", "", names.get(code, "")), "n": t["n"], "side": t["side"], "L": m(w["L"]), "mat": t.get("mat"), "wet": t["wet"], "holes": holes + cuts,
                                  "design": WD.scene(w["design"]) if w.get("design") else None, "paper": w.get("paper"),
                                  "sheets": NV.scene(plan, t, ceil) if t.get("mat") == "bamboo" else None,
                                  "win": [[m(a), m(s["sill"]), m(b), m(s["top"])] for (a, b), s in w["win"].items()],
                                  "doors": [[m(a), m(b)] for k, a, b in w["open"] if k in jarvis_plan.DOORS or (a, b) in w["win"] and w["win"][(a, b)]["sill"] < 100],
                                  "glass": [[m(a), m(b)] for a, b in w["glass"]],
                                  "art": [[c] + [m(v) for v in q] for c, *q in t.get("art", [])],
                                  "dev": [[m(u), m(z), k] for u, z, k in t["dev"]]})
        out["rooms"].append(room)
        for name, box, L, D in B.items:
            c = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
            if rect[0] <= c[0] <= rect[2] and rect[1] <= c[1] <= rect[3]:
                eq = JC.EQUIP.get(name[1:])
                out["items"].append({"name": name[1:], "box": [m(v) for v in box], "L": m(L), "D": m(D), "side": _side(B, rect, name, box, L),
                                     "room": idx, "z": [m(eq[4]), m(eq[3])] if eq else None})
                if name == "_wardrobe" and shape:    # таазны өндөр хэсэгт зогссон шүүгээний дээд зурвас түүнд хүрнэ
                    out["items"][-1]["up"] = m(max(CL.rise_at(shape, x, y) for x in (box[0] + 20, c[0], box[2] - 20) for y in (box[1] + 20, c[1], box[3] - 20)))
        for t in walls:                               # дэлгэц ханын загварын гадаргуу дээр сууна
            if t["idx"] == idx and t["wall"].get("design"):
                for it in out["items"]:
                    if it["room"] == idx and it["side"] == t["side"] and it["name"] in ("tv", "screen"):
                        it["back"] = m(t["wall"]["design"]["back"])
    turn = [LP.shades(plan, style, k) for k in range(len(LP.SHADES))]      # абажур: өрөө бүрт ээлжилнэ, ижил хэлбэр давхардахгүй
    out["shades"] = {k: list(LP.scene(list(dict.fromkeys(q[k] for q in turn))).values()) for k in LP.SHADE_KINDS}
    n = {"chair": 2, "stool": 2}                     # эхний хэдэн утга нь мм координат
    out["things"] = [[t[0]] + [m(v) for v in t[1:1 + n.get(t[0], 4)]] + list(t[1 + n.get(t[0], 4):]) for t in B.things]
    _kits(plan, out, walls)
    skin = FR.skin(plan)                             # тавилгын нүүрэнд дэлгүүрээс сонгосон хавтан
    for it in out["items"] if skin else ():
        if FR.role(plan, "_" + it["name"]) == "cab":
            it["skin"] = skin
    panel = FR.skin(plan, "deco")                    # ханын загварын хавтан; тавилга нь модгүй айлд дотор хаалга ч тавилгынхаа хавтангаар
    for t in walls if panel else ():
        if FR.deco(plan, t):
            next(w for r in out["rooms"] if r["idx"] == t["idx"] for w in r["walls"] if w["n"] == t["n"])["design"]["deco"] = panel
    out["tones"] = HM.compose(out, plan)
    out["sofa_pick"] = bool((plan.get("products") or {}).get("sofa")) and plan.get("purpose", "house") in ("house", "apartment")
    if plan.get("solo") and (HM.clean(plan.get("tones")).get("all") or {}).get("wall"):      # нэг өрөөний хувилбар: шавардлагатай хана ч сонгосон өнгөөрөө
        for r in out["rooms"]:
            r.setdefault("pal", {})["plaster"] = HM.clean(plan["tones"])["all"]["wall"]
    asked = HM.clean(plan.get("tones"))                  # хэрэглэгчийн зохицолд нэрлэсэн мод: тэр өрөөнд дэлгүүрийн хавтан, veneer дарахгүй
    mine = {r["idx"] for r in out["rooms"] if HM.exact("wood", {**asked.get("all", {}), **asked.get(r["zone"], {})}.get("wood"))}
    if skin and FR.home(plan) and not mine and skin.startswith("matt"):
        out["leaf"] = skin
    if FR.home(plan) and not mine and style not in WOODEN:
        out.setdefault("leaf", "satin:E9E4DA")       # тавилга нь модон бол дотор хаалга будмал: нэг өрөөнд бүх зүйл мод болохгүй
    if FR.home(plan):
        out["calm"] = "wood" if style in WOODEN else "plain"      # жижиг зүйлс (хүрээ, ширээ, орны суурь) модыг давтахгүй
    for it in out["items"]:
        if it["room"] in mine:
            it.pop("skin", None)
    for r in out["rooms"]:                               # модон хээтэй хулсан хавтан ч нэрлэсэн мод, металлаар
        for w in r["walls"] if r["idx"] in mine else ():
            if w["sheets"] and w["sheets"]["m"].split(":")[0] in ("wood", "bamboo"):
                w["sheets"] = dict(w["sheets"], m="wood:" + r["pal"]["wood"], trim=r["pal"]["metal"])
    if out["shop"]:                                  # нэрийн гэрэлт үсэг, гудамжны хаяг
        out["sign"] = SG.scene(plan, out)
    for r in out["rooms"]:                                # ганц өрөөнд нэрлэсэн модны өнгө
        own = None if r["idx"] in mine else NV.wood_hex(plan, r["zone"])
        if own:
            own = NV.lit(own)
            r.setdefault("pal", {})["wood"] = own
            if r["pal"].get("wall", out["palette"]["wall"])[0] == "panel":
                r["pal"]["wall"] = ["panel", own]
            if r.get("kit"):
                r["kit"] = dict(r["kit"], wood=own)
    return out


def _kits(plan, sc, walls):
    """Гал тогооны тавилгад ханын дэлгээстэй яг ижил хэсэгчлэл (метрээр) өгнө; зэрэгцээ хөргөгч шүүгээнд суулгасан болно."""
    ceil = EL.ceiling_z(plan)
    for it in sc["items"]:
        if it["name"] == "wardrobe":                # таазанд тулсан шүүгээ: хэсэгчлэл нь дэлгээстэй ижил, дээд зурвас нь жинхэнэ тааз хүртэл
            t = next((t for t in walls if t["idx"] == it["room"] and t["side"] == it["side"]), None)
            q = WR.kit(it["L"] * 1000, ceil, it["D"] * 1000) if t and t["wall"].get("closet") and not t["wall"].get("lean") else None
            if q:
                it["closet"] = WR.scene(q)
        if it["name"] == "pantry":
            it["top"], it["doors"] = m(KT.top_z(ceil)), MD.doors(it["L"] * 1000)
        if it["name"] != "kitchen":
            continue
        t = next((t for t in walls if t["idx"] == it["room"] and t["side"] == it["side"]), None)
        q = next((q for q in (t["wall"]["items"] if t else []) if q[0] == "_kitchen" and q[3]), None)
        k = EL.kit(t["wall"], q[1], q[2], EL.ceiling_z(plan)) if q else KT.layout(it["L"] * 1000, (), EL.ceiling_z(plan), KT.seed(plan))
        it["kit"] = {"top": m(k["top"]), "hob": k["hob"] and [m(v) for v in k["hob"]],
                     **{g: [[m(v) if not isinstance(v, str) else v for v in u] for u in k[g]] for g in ("tall", "base", "wall")}}
        for f in sc["items"]:
            if f["name"] == "fridge" and f["room"] == it["room"] and f["side"] == it["side"] and t and not any(
                    o[0] == "window" and any(n == "_fridge" and a < o[2] and b > o[1] for n, a, b, _ in t["wall"]["items"]) for o in t["wall"]["open"]):
                f["built"] = m(k["top"])


# ---------- Камер ----------
def _spots_in(sc, room):
    """Камераас халхалж болох тавилга: [(x0, y0, x1, y1, өндөр)]."""
    tall = {"shelf": 2.0, "rack": 2.0, "wardrobe": 2.1, "pantry": 2.5, "fridge": 1.85, "stall": 2.0, "vestibule": 2.4, "shower": 2.0, "highbar": 1.05, "frontbar": 1.3,
            "backbar": 0.9, "front_desk": 1.1, "counter": 0.9, "kitchen": 0.9, "banquette": 1.1, "bed": 1.0, "sofa_set": 0.85, "couch": 0.85,
            "nightstand": 0.5, "island": 0.95, "armchair": 0.82, "bench": 0.46, "washer": 0.85, "boiler": 1.4, "tank": 1.5}
    out = []
    for it in sc["items"]:
        if it["room"] == room["idx"] and it["name"] not in ("screen", "hood"):
            h = it["closet"]["H"] if it.get("closet") else it["z"][0] + it["z"][1] if it["z"] else tall.get(it["name"], 0.9)
            out.append((*it["box"], h))
    x0, y0, x1, y1 = room["rect"]
    for t in sc["things"]:
        if t[0] in ("chair", "stool"):
            q = (t[1] - 0.26, t[2] - 0.26, t[1] + 0.26, t[2] + 0.26, 0.95)
        else:
            q = (t[1], t[2], t[3], t[4], 1.15 if t[0] == "desk" else 0.75)
        if x0 <= (q[0] + q[2]) / 2 <= x1 and y0 <= (q[1] + q[3]) / 2 <= y1:
            out.append(q)
    return out


def _hit(p, q, boxes):
    """p→q шугамыг (план дээр) хаасан хайрцаг байгаа эсэх."""
    for x0, y0, x1, y1 in boxes:
        t0, t1 = 0.0, 1.0
        ok = True
        for a, d, lo, hi in ((p[0], q[0] - p[0], x0, x1), (p[1], q[1] - p[1], y0, y1)):
            if abs(d) < 1e-9:
                if not lo < a < hi:
                    ok = False
                    break
                continue
            u, v = sorted(((lo - a) / d, (hi - a) / d))
            t0, t1 = max(t0, u), min(t1, v)
        if ok and t1 - t0 > 0.01:
            return True
    return False


def _on(room, side, u):
    x0, y0, x1, y1 = room["rect"]
    return {"back": (x0 + u, y1), "right": (x1, y1 - u), "front": (x1 - u, y0), "left": (x0, y0 + u)}[side]


def _headroom(sc, room):
    """(x, y) цэг дээрх цэвэр өндөр, м: налуу таазтай өрөөнд камер налуугийн цаагуур орохгүй."""
    if not sc.get("slopes"):
        return lambda p: sc["ceil"]
    lean = []                                        # налуу бүр (люкарны хацар, хавтгай таазнаас бусад): хэвтээ зай, өндөр
    for q in sc["slopes"]:
        zs = [v[2] for v in q]
        if len(q) == 4 and max(zs) - min(zs) > 0.01:
            k = 0 if abs(q[0][0] - q[2][0]) > 0 and abs(q[0][0] - q[1][0]) < 1e-6 else 1
            lean.append((k, q[0][k], q[0][2], q[2][k], q[2][2], min(v[1 - k] for v in q), max(v[1 - k] for v in q)))

    def at(p):
        h = sc["ceil"]
        for k, a, za, b, zb, lo, hi in lean:
            if lo <= p[1 - k] <= hi and (p[k] - b) * (b - a) < 0:
                h = min(h, za + (p[k] - a) / (b - a) * (zb - za))
        return h
    return at


def cameras(sc, room, n=1):
    """Өрөөний хамгийн сайн n өнцөг: [{'pos', 'yaw', 'fov'}]. Онцлох хана, зураг, тавилга хамгийн их харагдах, урдаа том саадгүй цэг."""
    x0, y0, x1, y1 = room["rect"]
    W, D = x1 - x0, y1 - y0
    boxes = _spots_in(sc, room)
    fov = math.radians(74 if min(W, D) > 5 else 84 if min(W, D) > 2.6 else 98)
    low = _headroom(sc, room)
    behind = lambda p: low(p) < EYE + 0.2
    if room.get("bar"):                              # барны ард, тэр шугамаас цааш биш, зочны талаас харна
        bar, bs = room["bar"], room["bar_side"]
        behind = lambda p: low(p) < EYE + 0.2 or {"left": p[0] < bar[2] + 0.5, "right": p[0] > bar[0] - 0.5, "back": p[1] > bar[1] - 0.5, "front": p[1] < bar[3] + 0.5}[bs]
    desk = next((i for i in sc["items"] if i["room"] == room["idx"] and i["name"] in ("recdesk", "cashdesk")), None)
    if desk:                                         # тавцангийн ажилтны талаас биш
        dx0, dy0, dx1, dy1 = desk["box"]
        zone = {"back": (dx0 - 2, dy0 - 0.3, dx1 + 2, dy1 + 2), "front": (dx0 - 2, dy0 - 2, dx1 + 2, dy1 + 0.3),
                "right": (dx0 - 0.3, dy0 - 2, dx1 + 2, dy1 + 2), "left": (dx0 - 2, dy0 - 2, dx1 + 0.3, dy1 + 2)}[desk["side"]]
        behind = lambda p: low(p) < EYE + 0.2 or zone[0] < p[0] < zone[2] and zone[1] < p[1] < zone[3]
    goals, faced = [], []                            # (x, y, жин), загвартай ханын (x, y, жин, тал)
    for w in room["walls"]:
        base = {None: 1.0, "plaster": 1.2}.get(w["mat"], 6.0)
        k = max(2, int(w["L"] / 0.8))
        for i in range(k):
            u = w["L"] * (i + 0.5) / k
            if w.get("design"):                      # загвартай хана: хажуугаас нь биш, нүүрнээс нь харна
                if w["design"]["x0"] < u < w["design"]["x1"]:
                    faced.append((*_on(room, w["side"], u), 14.0 * w["L"] / k, w["side"]))
                continue
            goals.append((*_on(room, w["side"], u), base * w["L"] / k))
        goals += [(*_on(room, w["side"], (a[1] + a[3]) / 2), 2.5) for a in w["art"]]
        goals += [(*_on(room, w["side"], (h[0] + h[2]) / 2), 1.0) for h in w["win"] + [q for q in w["holes"] if q[1] > 0 and q[2] - q[0] > 0.25]]
    goals += [((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 0.5) for b in boxes]
    goals += [((i["box"][0] + i["box"][2]) / 2, (i["box"][1] + i["box"][3]) / 2, 3.0) for i in sc["items"]
              if i["room"] == room["idx"] and i["name"] in ("front_desk", "boss_set", "frontbar", "sofa_set", "bed", "screen", "kitchen", "island", "cashdesk", "recdesk", "station", "rail", "jacuzzi", "massbed", "saunabench", "testbar", "aquarium", "lightbox", "deskback")]
    if sc.get("sofa_pick"):                          # айлд дэлгүүрээс сонгосон буйдан зураг дээр заавал харагдана
        goals += [((i["box"][0] + i["box"][2]) / 2, (i["box"][1] + i["box"][3]) / 2, 45.0) for i in sc["items"] if i["room"] == room["idx"] and i["name"] == "sofa_set"]
    for w in room["walls"] if sc["purpose"] in HM.HOME else ():      # цонхны хоёр талын хөшиг: камерын дэргэд таарвал зургийг халхална
        for a, _, b, _ in w["win"]:
            for u in (a - 0.1, b + 0.1):
                x, y = _on(room, w["side"], min(max(u, 0), w["L"]))
                boxes.append((x - 0.2, y - 0.2, x + 0.2, y + 0.2, 0.85))
    block = [b[:4] for b in boxes if b[4] > 1.5]
    cand = []
    nx, ny = max(2, int(W / 0.45)), max(2, int(D / 0.45))
    mx, my = (max(0.22, min(0.7, 0.11 * v)) for v in (W, D))          # ханын дэргэдээс биш: цонхны хүрээ, хана зургийн талыг эзлэхгүй
    for i in range(nx + 1):
        for j in range(ny + 1):
            p = (x0 + mx + (W - 2 * mx) * i / nx, y0 + my + (D - 2 * my) * j / ny)
            if behind(p):
                continue
            if any(b[0] - 0.25 < p[0] < b[2] + 0.25 and b[1] - 0.25 < p[1] < b[3] + 0.25 and b[4] > 0.8 for b in boxes):
                continue
            if any(b[0] < p[0] < b[2] and b[1] < p[1] < b[3] for b in boxes):
                continue
            seen = [(math.atan2(gy - p[1], gx - p[0]), math.dist(p, (gx, gy)), w) for gx, gy, w in goals
                    if not _hit(p, (gx + (p[0] - gx) * 0.03, gy + (p[1] - gy) * 0.03), block)]
            for gx, gy, w, side in faced:
                if not _hit(p, (gx + (p[0] - gx) * 0.03, gy + (p[1] - gy) * 0.03), block):
                    d = math.dist(p, (gx, gy))
                    turn = (abs(p[1] - gy) if side in ("back", "front") else abs(p[0] - gx)) / max(d, 0.01)
                    seen.append((math.atan2(gy - p[1], gx - p[0]), d, w * min(1.0, 1.5 * turn) ** 2))
            for k in range(24):
                yaw = math.pi * 2 * k / 24
                s = 0.0
                for a, dist, w in seen:
                    da = abs((a - yaw + math.pi) % (2 * math.pi) - math.pi)
                    if da < fov / 2 and dist > 0.8:
                        s += w * (1 - 0.5 * da / (fov / 2)) * min(1.0, dist / 2.5)
                for b in boxes:                       # урд талд хэт ойр тавилга
                    c = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
                    near = math.hypot(max(b[0] - p[0], 0, p[0] - b[2]), max(b[1] - p[1], 0, p[1] - b[3]))
                    da = abs((math.atan2(c[1] - p[1], c[0] - p[0]) - yaw + math.pi) % (2 * math.pi) - math.pi)
                    if near < 1.2 and da < fov / 2 + 0.2:
                        s -= (1.2 - near) * (14 if b[4] > 0.8 else 6)
                depth = min(((x1 - p[0]) / math.cos(yaw) if math.cos(yaw) > 1e-6 else (x0 - p[0]) / math.cos(yaw) if math.cos(yaw) < -1e-6 else 99),
                            ((y1 - p[1]) / math.sin(yaw) if math.sin(yaw) > 1e-6 else (y0 - p[1]) / math.sin(yaw) if math.sin(yaw) < -1e-6 else 99))
                cand.append((s + 1.6 * min(depth, 7.0), p, yaw))
    if not cand:
        return cameras(dict(sc, items=[i for i in sc["items"] if i is not desk]), room, n) if desk else []
    cand.sort(key=lambda t: -t[0])
    out = [cand[0]]
    for c in cand:                                   # дараагийн өнцөг: эсрэг тал руу
        if len(out) >= n:
            break
        if all(abs((c[2] - o[2] + math.pi) % (2 * math.pi) - math.pi) > math.radians(80) for o in out):
            out.append(c)
    eye = EYE + 0.35 if room.get("zone") == "open" and sc.get("purpose") == "office" else EYE      # оффис: ширээний хаалт кадрыг халхлахгүй
    return [{"pos": [round(p[0], 3), round(p[1], 3), eye], "yaw": round(yaw, 4), "fov": round(fov, 4)} for _, p, yaw in out[:n]]


WOODEN = ("japandi", "japanese", "hanok", "mongolian", "mid_century", "scandinavian")      # мод нь өөрөө хэв маягийн гол материал
HERO = {"bed": 10, "kitchen": 9, "sofa_set": 8.6, "tv": 8, "wardrobe": 4, "shelf": 3, "bench": 3}      # айлд урдаас нь харах гол тавилга


def heroes(sc, room):
    """Өрөөний гол ханууд, чухлаас нь: [(жин, тал, төв u)]. Ор, гал тогоо, ТВ, загвартай хана."""
    x0, y0, x1, y1 = room["rect"]
    along = lambda b, s: {"back": (b[0] + b[2]) / 2 - x0, "right": y1 - (b[1] + b[3]) / 2, "front": x1 - (b[0] + b[2]) / 2, "left": (b[1] + b[3]) / 2 - y0}[s]
    got = {}
    for i in sc["items"]:
        if i["room"] == room["idx"] and i["name"] in HERO and i["side"] != "center":
            got.setdefault(i["side"], []).append((HERO[i["name"]], along(i["box"], i["side"]), i["name"] in ("sofa_set", "bed", "tv")))
    for w in room["walls"]:
        d = w.get("design")
        if d:
            got.setdefault(w["side"], []).append((7.5 if got.get(w["side"]) else 3.5, (d["x0"] + d["x1"]) / 2, False))      # тавилгагүй хоосон хана ганцаараа зураг болохгүй
        elif w["art"]:
            got.setdefault(w["side"], []).append((2, w["L"] / 2, False))
    return sorted(((max(v)[0] + 0.1 * len(v), s, max(v)[1], max(v)[2]) for s, v in got.items()), key=lambda t: (-t[0], t[1]))


def front(sc, room, side, u, low=False):
    """Гол ханыг эгц урдаас нь, сэтгүүлийн зураг шиг 50 градусын дуран: камер өрөөний гадна зогсож, өмнөх хана нь зүсэгдэнэ (clip). Ингэснээр жижиг өрөө ч гажихгүй.
    Өмнөх талын тавилга ар талаараа зураг халхлахгүй. low: гол тавилга нь намхан (буйдан, ор), тиймээс урдуур нь ширээ, сандал бүү ор. Багтахгүй бол None."""
    x0, y0, x1, y1 = room["rect"]
    L, deep = ((x1 - x0), (y1 - y0)) if side in ("back", "front") else ((y1 - y0), (x1 - x0))
    if sc.get("slopes") or deep < 1.3 or L < 1.3:
        return None
    side_on = {"back": lambda b: (b[0] - x0, b[2] - x0), "right": lambda b: (y1 - b[3], y1 - b[1]), "front": lambda b: (x1 - b[2], x1 - b[0]), "left": lambda b: (b[1] - y0, b[3] - y0)}[side]
    span = lambda b: {"back": (y1 - b[3], y1 - b[1]), "front": (b[1] - y0, b[3] - y0), "left": (b[0] - x0, b[2] - x0), "right": (x1 - b[2], x1 - b[0])}[side]
    wide = max(sc["ceil"] * 1.95, min(L, 5.6) * 1.06)            # зурагт багтах өргөн, гол ханан дээр: шалнаас тааз хүртэл бас багтана
    fov = math.radians(50)
    dist = wide / 2 / math.tan(fov / 2)
    u = L / 2 if L <= wide else min(max(u, wide / 2), L - wide / 2)
    boxes = [(*span(b), b[4], 0.0 if side_on(b)[0] < u < side_on(b)[1] else min(abs(u - q) for q in side_on(b))) for b in _spots_in(sc, room) if b[0] < x1 and b[2] > x0 and b[1] < y1 and b[3] > y0]
    see = EYE / (math.tan(fov / 2) * 9 / 16 * 1.14)              # камераас үүнээс ойр шал зурагт орохгүй: зүслэг нь харагдахгүй
    best = None
    for k in range(200):
        c = deep - 0.14 - 0.05 * k                               # 0.14: өмнөх ханын хөшиг, хавтан зүслэгт үлдэхгүй
        if c < 0.9:
            break
        cost = 0.5 * k * 0.05 + 0.8 * max(0.0, dist - see - c)  # гүехэн өрөөнд камер ойртож, хана захаараа тайрагдана
        for a, b, h, off in boxes:
            if a < 0.3:                                          # гол ханын тавилга бүтэн
                cost += 9 if b + 0.1 > c else 0
            elif a - (0.08 if h > 1.3 else 0.2) < c < b + 0.03:      # сандлын түшлэг хөлийнхөө хэмжээнээс гадагш гардаг
                cost += 6 if h > 1.3 else 3.5 if off < 0.5 else min(1.2, max(0.05, 8 * (1 - off / ((min(dist, c + see) - c) * math.tan(fov / 2)))))      # зурагны голд тасарсан тавилга бүү байг; захад нь намхан зүйл зүсэгдэж болно
            elif b <= c:                                         # урд талд үлдсэн өндөр зүйл ар талаараа халхална
                cost += max(0.0, h - 0.45) * ((6 if h > 1.3 else 5 if low else 0.25) if off < 0.45 else 0.1)
        if best is None or cost < best[0] - 1e-6:
            best = (cost, c)
    if not best or best[0] > 8:
        return None
    c = best[1]
    dist = min(dist, c + see, c + L * 0.49 / math.tan(fov / 2))      # зүслэгийн хавтгай дээр зураг өрөөнөөс өргөн бол хөрш өрөө харагдана
    px, py = _on(room, side, u)
    nx, ny = {"back": (0, -1), "front": (0, 1), "left": (1, 0), "right": (-1, 0)}[side]
    at = lambda v: (px + nx * v, py + ny * v)
    yaw = math.atan2(-ny, -nx)
    q = [(x + nx * v, y + ny * v) for x, y in (_on(room, side, 0), _on(room, side, L)) for v in (c - 1.5, c + 1.2)]
    clear = [min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q)]      # энэ зурваст мод, шалны гэрэл тавихгүй (dress)
    p = at(dist)
    return {"pos": [round(p[0], 3), round(p[1], 3), EYE], "yaw": round(yaw, 4), "fov": round(fov, 4), "clip": round(dist - c, 3), "clear": [round(v, 3) for v in clear]}


def _pick(sc, kinds, everything):
    """Рендерлэх өрөөнүүд, чухлаас нь. Нэрлэсэн өрөө олдохгүй бол хоосон."""
    rooms = [r for r in sc["rooms"] if r["zone"] != "stairs"]
    if sc.get("shop") and not kinds and not everything:       # дэлгүүр, салон, спад ажилтны өрөө, агуулахыг өөрөө сонгохгүй
        rooms = [r for r in rooms if r["zone"] not in ("open", "other", "storage", "manager")] or rooms
    if kinds:
        pick = [r for r in rooms if r["zone"] in kinds or r["kind"] in kinds or "living" in kinds and "зочн" in r["name"].lower()]      # "Зочны өрөө, гал тогоо" нэг өрөө
        if any(r.get("kit") for r in pick):              # "gal togoo": айлд тавцантай өрөө, хоолны өрөө биш
            pick = [r for r in pick if r.get("kit") or r["kind"] != "kitchen" or "dining" in kinds]
    elif everything:
        pick = rooms
    else:
        good = [r for r in rooms if r["zone"] in FIRST[:FIRST.index("kitchen")] and r["area"] >= 6]
        pick = sorted(good, key=lambda r: (FIRST.index(r["zone"]), -r["area"]))
        seen, one = set(), []
        for r in pick:                               # төрөл бүрээс нэг, дараа нь үлдсэн нь
            if r["zone"] not in seen:
                seen.add(r["zone"])
                one.append(r)
        one[1:1] = [r for r in rooms if r.get("kit") and r not in pick]          # айлд гал тогоо заавал орно
        pick = (one + [r for r in pick if r not in one]) or sorted(rooms, key=lambda r: -r["area"])[:2]
    return pick


def views(sc, kinds=(), everything=False, limit=4):
    """Рендерлэх өнцгүүд: [{'room', 'name', 'pos', 'yaw', 'fov'}]."""
    pick = _pick(sc, kinds, everything)
    out = []
    few = not everything and len(pick) <= 2
    for r in pick:
        big = r["area"] > 35 or few and r["area"] > 12
        best = heroes(sc, r) if sc["purpose"] in HM.HOME and r["kind"] != "wc" else []
        pair = {i["name"] for i in sc["items"] if i["room"] == r["idx"]} >= {"sofa_set", "tv"}      # зочны өрөө: буйдангийн хана, ТВ-ийн хана хоёулаа
        if max(r["rect"][2] - r["rect"][0], r["rect"][3] - r["rect"][1]) > 4 * min(r["rect"][2] - r["rect"][0], r["rect"][3] - r["rect"][1]):
            best = []                                             # урт коридор: уртааш нь харна
        shots = [q for q in (front(sc, r, s, u, lo) for w, s, u, lo in best[:2 if big or pair or r.get("kit") else 1] if w >= 2) if q]      # айлд: гол ханаа эгц урдаас, дараа нь булангаас
        shots += cameras(sc, r, 2 if big else 1)[:1 if shots and not big else 2]
        for k, c in enumerate(shots if big or few else shots[:max(1, sum("clip" in q for q in shots)) if r.get("kit") or pair and best else 1]):
            out.append(dict(c, room=r["idx"], name=r["name"], view=k + 1, rank=0 if "clip" in c else k))
    if not everything:
        out = sorted(out, key=lambda v: v["rank"])[:limit]
        shots = [q for r in pick if r["idx"] in {v["room"] for v in out} for q in [closeup(sc, r)] if q]
        out += shots[:1 if len(out) < 3 else 2]
        if sc.get("sign") and not kinds:                # гудамжнаас: гэрэлт хаягтайгаа
            out += [v for v in [SG.street_view(sc)] if v]
    return out


def closeup(sc, room):
    """Ойрын зураг: ширээ, буйдан, хүлээн авах хэсгийн дэлгэрэнгүй, ард тал нь бүдэг. Тохирох зүйлгүй бол None."""
    x0, y0, x1, y1 = room["rect"]
    boxes = _spots_in(sc, room)
    low = _headroom(sc, room)
    aim = []                                         # (жин, хайрцаг, харах өндөр, тал)
    for i in sc["items"]:
        w = {"boss_set": 5, "sofa_set": 5, "couch": 3, "round_table": 3, "dining": 4, "kitchen": 6, "island": 5, "bed": 4.5, "station": 5, "massbed": 5, "facialbed": 4, "jacuzzi": 4, "mannequin": 4, "shoptable": 3, "testbar": 4.5, "recdesk": 3.5, "cages": 4}.get(i["name"])
        if i["room"] == room["idx"] and w:
            front = {"back": (0, -1), "front": (0, 1), "left": (1, 0), "right": (-1, 0)}[i["side"]]
            aim.append((w, i["box"], {"sofa_set": 0.5, "couch": 0.5, "kitchen": 1.15, "bed": 0.6, "station": 1.2, "mannequin": 1.2, "testbar": 1.05}.get(i["name"], 0.8), front if i["name"] in ("sofa_set", "couch", "kitchen", "bed", "station", "recdesk", "cages") else None))
    for t in sc["things"]:
        w = {"meeting": 3, "desk": 2, "table4": 2, "table2": 2}.get(t[0])
        if w and x0 <= (t[1] + t[3]) / 2 <= x1 and y0 <= (t[2] + t[4]) / 2 <= y1:
            aim.append((w, t[1:5], 0.85, None))
    best = None
    rich = [_on(room, w["side"], w["L"] / 2) for w in room["walls"] if w["mat"] or w["art"]]
    for w, b, z, front in aim:
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        half = max(b[2] - b[0], b[3] - b[1]) / 2
        for k in range(32):
            a = math.pi * 2 * k / 32
            if front and math.cos(a) * front[0] + math.sin(a) * front[1] < 0.3:      # зөвхөн урд талаас нь
                continue
            for dist in (half + 0.9, half + 1.3, half + 1.8):
                p = (cx + dist * math.cos(a), cy + dist * math.sin(a))
                if not (x0 + 0.2 < p[0] < x1 - 0.2 and y0 + 0.2 < p[1] < y1 - 0.2):
                    continue
                if low(p) < z + 0.6 or any(q[0] - 0.15 < p[0] < q[2] + 0.15 and q[1] - 0.15 < p[1] < q[3] + 0.15 for q in boxes):
                    continue
                if _hit(p, (cx, cy), [q[:4] for q in boxes if q[4] > 0.9 and not (q[0] < cx < q[2] and q[1] < cy < q[3])]):
                    continue
                yaw = a + math.pi
                s = w - 0.25 * abs(dist - half - 1.1)
                s += sum(1.2 for g in rich if abs((math.atan2(g[1] - p[1], g[0] - p[0]) - yaw + math.pi) % (2 * math.pi) - math.pi) < 0.5)
                s += 0.6 * abs(math.sin(2 * a))      # эгц урдаас биш, өнцгөөс
                if best is None or s > best[0]:
                    best = (s, p, yaw, dist, z)
    if not best:
        return None
    _, p, yaw, dist, z = best
    eye = z + 0.42
    return {"room": room["idx"], "name": room["name"], "view": 9, "rank": 9, "pos": [round(p[0], 3), round(p[1], 3), round(eye, 3)], "yaw": round(yaw, 4),
            "pitch": round(-math.atan2(eye - z, dist), 4), "fov": round(math.radians(52), 4), "focus": round(dist, 3), "fstop": 1.4}


# ---------- Ханын дэлгээс ----------
def _cut(sc, room, side):
    """Дэлгээсний зүсэх хавтгай ханаас хэдэн метрт: ханын дагуух тавилгыг дундуур нь огтлохгүй, өрөөний голын тавилгаар халхлуулахгүй."""
    x0, y0, x1, y1 = room["rect"]
    depth = (y1 - y0) if side in ("back", "front") else (x1 - x0)
    span = lambda b: {"back": (y1 - b[3], y1 - b[1]), "front": (b[1] - y0, b[3] - y0), "left": (b[0] - x0, b[2] - x0), "right": (x1 - b[2], x1 - b[0])}[side]
    inside = lambda b: x0 <= (b[0] + b[2]) / 2 <= x1 and y0 <= (b[1] + b[3]) / 2 <= y1
    items = [span(i["box"]) for i in sc["items"] if i["room"] == room["idx"]]
    free = [span((t[1] - 0.3, t[2] - 0.3, t[1] + 0.3, t[2] + 0.3) if t[0] in ("chair", "stool") else t[1:5]) for t in sc["things"]
            if inside((t[1], t[2], t[1], t[2]) if t[0] in ("chair", "stool") else t[1:5])]
    free += [span((f[1] - 0.17, f[2] - 0.17, f[1] + 0.17, f[2] + 0.17)) for f in room["fix"] if f[0] == "УГ"]      # унжсан гэрлийг дундуур нь огтлохгүй
    free += [span((min(q[0], q[2]) - 0.05, min(q[1], q[3]) - 0.05, max(q[0], q[2]) + 0.05, max(q[1], q[3]) + 0.05)) for c, _, *q in room["strips"] if c == "ШГ"]
    best = None
    for k in range(80):
        d = 0.9 + 0.04 * k
        if d > depth - 0.06:
            break
        own = 6 * sum(a < 0.07 and b + 0.06 > d for a, b in items)                       # энэ ханын тавилга бүтэн харагдана
        cost = own + sum(3 for a, b in items if a >= 0.07 and a - 0.12 < d < b + 0.05) + sum(1 if a < d < b else 0.6 if b <= d else 0 for a, b in free)
        if best is None or cost < best[0] - 1e-6:
            best = (cost, d)
    return best[1] if best else max(0.3, depth - 0.1)


def elevations(sc, kinds=(), everything=False, limit=4):
    """Ханын дэлгээсүүд (эгц урдаас, хэтийн төлөвгүй): [{'room', 'wall', 'n', 'pos', 'yaw', 'ortho': (өргөн, өндөр)}]. Дугаар нь зурагтай ижил."""
    pick = _pick(sc, kinds, everything)
    out = []
    for r in pick if everything or kinds else pick[:limit]:
        x0, y0, x1, y1 = r["rect"]
        for w in r["walls"]:
            d, (px, py) = _cut(sc, r, w["side"]), _on(r, w["side"], w["L"] / 2)
            nx, ny, yaw = {"back": (0, -1, math.pi / 2), "front": (0, 1, -math.pi / 2), "left": (1, 0, math.pi), "right": (-1, 0, 0.0)}[w["side"]]
            out.append({"room": r["idx"], "name": r["name"], "num": r["num"], "n": w["n"], "side": w["side"], "label": w["label"],
                        "pos": [round(px + nx * d, 3), round(py + ny * d, 3), round(sc["ceil"] / 2, 3)], "yaw": yaw, "L": w["L"], "ortho": [round(w["L"] - 0.05, 3), sc["ceil"]]})      # захын 25 мм: хажуу ханын плинтус
    return out


def board(shots, out, title="", width=3000):
    """Нэг өрөөний дэлгээсүүдийг нэг масштабаар нэг зурагт байрлуулна. shots: elevations-ийн мөрүүд, "out" файлтай. Зургийн зам."""
    from PIL import Image, ImageDraw, ImageFont

    def font(size, bold=False):
        for f in ("arialbd.ttf" if bold else "arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(f, size)
            except OSError:
                continue
        return ImageFont.load_default()
    pad, gap, head, foot = 90, 80, 70, 120
    longest = max(v["ortho"][0] for v in shots)
    k = min(330.0, (width - 2 * pad) / longest)                                  # 1 метр хэдэн цэг
    rows, x = [[]], pad
    for v in shots:
        w = int(v["ortho"][0] * k)
        need = max(w, 640)
        if rows[-1] and x + need > width - pad:
            rows.append([])
            x = pad
        rows[-1].append((x, w, v))
        x += need + gap
    h = int(shots[0]["ortho"][1] * k)
    used = max(x + max(w, 640) for r in rows for x, w, _ in r) + pad
    im = Image.new("RGB", (used, 150 + len(rows) * (head + h + foot)), "white")
    d = ImageDraw.Draw(im)
    d.text((pad, 50), title, font=font(46, True), fill="#1c1c1c")
    y = 150
    for r in rows:
        for x, w, v in r:
            d.text((x, y + 10), f"Дэлгээс {v['n']:02d}  ({EL.SIDE_MN[v['side']]} хана)", font=font(32, True), fill="#1c1c1c")
            with Image.open(v["out"]) as p:
                im.paste(p.convert("RGB").resize((w, h), Image.LANCZOS), (x, y + head))
            d.rectangle((x, y + head, x + w - 1, y + head + h - 1), outline="#8a8a8a")
            ty, f = y + head + h + 12, font(24)
            d.text((x, ty), f"{v['L'] * 1000:.0f} x {v['ortho'][1] * 1000:.0f} мм", font=f, fill="#1c1c1c")
            text, room_w = v["label"], max(w, 640)
            while d.textlength(text, font=f) > room_w and len(text) > 8:
                text = text[:-2].rstrip("… ,") + "…"
            d.text((x, ty + 32), text, font=f, fill="#555555")
        y += head + h + foot
    im.save(out)
    return out
