"""JARVIS: ТВ ханын иж бүрдлийн сан. Загвар бүр нэг "жор": аль талд рейк, гантиг, гэрэлтэй тавиур, шилэн шүүгээ байх, ТВ-ийн ард ямар хавтан, тумба нь ямар.

clean: жорыг (гараар бичсэн эсвэл зургаас AI-ийн уншсан) зөвхөн таньдаг утгаар үлдээнэ.
shape: жорыг ханын өргөнд багтааж хэсгүүдэд задална (jarvis_walls._Make): дэлгээс, материалын тоо, рендер гурвуулаа үүнийг хэрэглэнэ.
rank: өрөөний хэмжээ, ханын урт, цонх, хэв маягт зохихоор нь эрэмбэлж, шалтгааныг хэлнэ.
jarvis_walls.TYPES-д бусад ханын загвартай нэг дугаарлалтаар орно. Тумба, ТВ нь тавилга (_tv), иж бүрдлийн өргөн нь тумбаных.
"""
import json
import re
from pathlib import Path

HEALTH = [
    ("draw", "ТВ ханын жор, сонголт", "@tvwall", {}),
]

# Хажуугийн хэсэг: нэр, хамгийн бага ба их өргөн (мм), гүн (шүүгээ тул ТВ-ийн ард орж болохгүй)
ZONES = {"slat": ("модон рейк", 200, 900, False), "slat_dark": ("бараан рейк", 200, 900, False), "flute": ("гофр хавтан", 200, 900, False), "stone": ("чулуун хавтан", 200, 900, False),
         "panel": ("модон хавтан", 200, 900, False), "tall": ("өндөр модон шүүгээ", 300, 700, True), "flute_tall": ("бөөрөнхий булантай гофр шүүгээ", 300, 700, True),
         "shelf": ("гэрэлтэй модон тавиур", 320, 750, True), "shelf_dark": ("гэрэлтэй хар тавиур", 300, 700, True), "glass": ("гэрэлтэй шилэн шүүгээ", 400, 750, True)}
MIDS = {"plain": "шавардлага", "marble": "гантиг", "marble_dark": "хар судалтай цагаан гантиг", "stone": "чулуу", "wood": "модон хавтан", "dark": "бараан хавтан", "tint": "өнгөт хавтан"}
PANELS = ("none", "cream", "marble", "stone", "wood", "dark")
CAB = {"front": ("cream", "wood", "dark", "tint"), "body": ("wood", "cream", "dark"), "top": ("wood", "marble", "cream", "dark"), "base": ("floor", "float", "plinth")}
TV_W, TV_Z = 1450, (790, 1610)       # 65 инч
CAB_H, DEEP = 450, 320
WIDE = (3600, 3400, 3200, 3000, 2800, 2600, 2400)      # тумбын урт: багтах хамгийн том нь
MIN = WIDE[-1]

# left, right: хажуугийн хэсгүүд ЗАХААС ТВ рүү дарааллаараа [төрөл, ханын өргөнд эзлэх хувь]. styles: зохих хэв маяг, зохих дарааллаар. mood: light | dark. Эхний 4 нь хэрэглэгчийн сонгосон зургуудаар
RECIPES = {
    "tv_oak": {"name": "ТВ хана: царс рейк, хөвдөг хавтан, шилэн шүүгээ", "words": ["шилэн шүүгээтэй", "shilen shuugeetei", "царс рейк", "tsars reik"],
               "left": [["slat", 0.22]], "right": [["glass", 0.19]], "mid": "plain", "panel": "cream", "cove": False, "cab": {"front": "cream", "body": "wood", "top": "wood", "base": "floor"},
               "styles": ("japandi", "scandinavian", "mongolian", "hanok", "japanese", "warm_minimal"), "mood": "light"},
    "tv_soft": {"name": "ТВ хана: бөөрөнхий гофр шүүгээ, хөвдөг тумба", "words": ["бөөрөнхий шүүгээтэй", "buurunhii shuugeetei", "booronhii shuugeetei", "хөвдөг тумба", "huvdug tumba", "hovdog tumba"],
                "left": [["flute_tall", 0.13], ["shelf", 0.13]], "right": [["slat", 0.1]], "mid": "marble", "panel": "cream", "cove": True,
                "cab": {"front": "cream", "body": "cream", "top": "marble", "base": "float", "round": True},
                "styles": ("trend_2026", "organic_modern", "warm_minimal", "beige_boutique", "blush_beauty", "luxury_modern"), "mood": "light"},
    "tv_symmetry": {"name": "ТВ хана: тэгш хэмт гантиг, гофр, хоёр тавиур", "words": ["тэгш хэмт", "tegsh hemt", "хоёр тавиуртай", "hoyor taviurtai"],
                    "left": [["shelf_dark", 0.12], ["flute", 0.13]], "right": [["shelf_dark", 0.12], ["flute", 0.13]], "mid": "marble", "panel": "none", "cove": True,
                    "cab": {"front": "cream", "body": "wood", "top": "cream", "base": "floor"}, "styles": ("modern_classic", "luxury_modern", "velvet_lounge", "trend_2026"), "mood": "light"},
    "tv_walnut": {"name": "ТВ хана: цагаан гантиг, бараан рейк, хушга", "words": ["хушга хана", "hushga hana", "бараан рейк", "baraan reik", "хушгатай", "hushgatai"],
                  "left": [], "right": [["shelf_dark", 0.12], ["tall", 0.12], ["slat_dark", 0.14]], "mid": "marble_dark", "panel": "none", "cove": True,
                  "cab": {"front": "wood", "body": "wood", "top": "dark", "base": "plinth", "open": True}, "styles": ("mid_century", "luxury_modern", "soft_loft", "tech_gaming"), "mood": "dark"},
    "tv_graphite": {"name": "ТВ хана: бараан хавтан, модон тавиур", "words": ["бараан хана", "baraan hana", "графит", "grafit"],
                    "left": [["shelf", 0.17]], "right": [["slat", 0.2]], "mid": "dark", "panel": "none", "cove": True,
                    "cab": {"front": "dark", "body": "dark", "top": "dark", "base": "float", "open": True}, "styles": ("soft_loft", "tech_gaming", "neo_bar", "luxury_modern"), "mood": "dark"},
    "tv_stone": {"name": "ТВ хана: чулуун дэвсгэр, модон хөвдөг хавтан", "words": ["чулуун тв", "chuluun tv", "чулуун дэвсгэр", "chuluun devsger"],
                 "left": [["panel", 0.2]], "right": [["shelf", 0.18]], "mid": "stone", "panel": "cream", "cove": False,
                 "cab": {"front": "dark", "body": "wood", "top": "wood", "base": "float"}, "styles": ("organic_modern", "soft_loft", "clay_spa", "mongolian", "mid_century"), "mood": "dark"},
    "tv_twin": {"name": "ТВ хана: хоёр талдаа модон рейк, дан хөвдөг хавтан", "words": ["хоёр талдаа рейк", "hoyor taldaa reik"],
                "left": [["slat", 0.2]], "right": [["slat", 0.2]], "mid": "plain", "panel": "stone", "cove": False,
                "cab": {"front": "wood", "body": "wood", "top": "wood", "base": "float"}, "styles": ("scandinavian", "japandi", "warm_minimal", "mid_century", "mongolian"), "mood": "light"},
    "tv_green": {"name": "ТВ хана: өнгөт хавтан, хушган тавиур", "words": ["өнгөт тв", "ungut tv", "ongot tv"],
                 "left": [["shelf", 0.17]], "right": [["stone", 0.18]], "mid": "tint", "panel": "none", "cove": False,
                 "cab": {"front": "tint", "body": "wood", "top": "wood", "base": "float"}, "styles": ("organic_modern", "trend_2026", "mid_century", "olive_salon"), "mood": "light"},
    "tv_gallery": {"name": "ТВ хана: гантиг хавтан, нэг талын шилэн шүүгээ", "words": ["гантиг шилэн", "gantig shilen"],
                   "left": [["glass", 0.2]], "right": [["slat_dark", 0.2]], "mid": "plain", "panel": "marble", "cove": True,
                   "cab": {"front": "cream", "body": "dark", "top": "marble", "base": "float", "open": True}, "styles": ("luxury_modern", "modern_classic", "velvet_lounge", "speakeasy"), "mood": "light"},
    "tv_calm": {"name": "ТВ хана: гофр дэвсгэр, нимгэн хөвдөг тумба", "words": ["тайван хана", "taivan hana", "нимгэн тумба", "nimgen tumba"],
                "left": [["flute", 0.24]], "right": [], "mid": "plain", "panel": "cream", "cove": False,
                "cab": {"front": "cream", "body": "cream", "top": "wood", "base": "float"}, "styles": ("warm_minimal", "scandinavian", "modern_classic", "organic_modern", "japandi"), "mood": "light"},
}


def info(r):
    """Жорын тайлбар, нэг мөр."""
    side = lambda rows: ", ".join(ZONES[k][0] for k, _ in rows)
    bits = [f"зүүн талд {side(r['left'])}" if r["left"] else "", f"баруун талд {side(r['right'])}" if r["right"] else "", f"ТВ-ийн ард {MIDS[r['mid']]}",
            "гэрэлт ирмэгтэй хөвдөг хавтан" if r["panel"] != "none" else "", {"floor": "шалан дээрх тумба", "float": "хананд өлгөсөн тумба", "plinth": "бараан суурьтай тумба"}[r["cab"]["base"]]]
    return ", ".join(b for b in bits if b)


def clean(r):
    """Жороос зөвхөн таньдаг хэсэг; утгагүй бол None. Зургаас AI-ийн уншсаныг ч үүгээр шүүнэ."""
    if not isinstance(r, dict):
        return None
    out = {"left": [], "right": []}
    for side in ("left", "right"):
        for z in r.get(side) if isinstance(r.get(side), (list, tuple)) else []:
            try:
                k, w = z
                if k in ZONES and len(out[side]) < 3:
                    out[side].append([k, round(min(0.35, max(0.06, float(w))), 3)])
            except (TypeError, ValueError):
                continue
    for side in ("left", "right"):                            # хамгийн ихдээ 0.45: ТВ-д зай үлдэнэ
        n = sum(w for _, w in out[side])
        if n > 0.45:
            out[side] = [[k, round(w * 0.45 / n, 3)] for k, w in out[side]]
    out["mid"] = r.get("mid") if r.get("mid") in MIDS else "plain"
    out["panel"] = r.get("panel") if r.get("panel") in PANELS else "none"
    out["cove"] = r.get("cove") is True
    cab = r.get("cab") if isinstance(r.get("cab"), dict) else {}
    out["cab"] = {k: cab.get(k) if cab.get(k) in v else v[0] for k, v in CAB.items()}
    out["cab"].update({k: True for k in ("open", "round") if cab.get(k) is True})
    out["mood"] = r.get("mood") if r.get("mood") in ("light", "dark") else "light"
    if not out["left"] and not out["right"] and out["panel"] == "none" and out["mid"] == "plain":
        return None                                          # зүгээр хана
    return out


def types():
    """jarvis_walls.TYPES-д орох мөрүүд."""
    return {k: wall_type(r["name"], r, r["words"]) for k, r in RECIPES.items()}


def wall_type(name, r, words=()):
    kinds = [k for k, _ in r["left"] + r["right"]]
    has = {"led"} | ({"wood"} if "slat" in kinds or "wood" in r["cab"].values() else set()) | ({"slat"} if {"slat", "slat_dark"} & set(kinds) else set()) | ({"marble"} if "marble" in r["mid"] + r["panel"] else set())
    return {"name": name, "info": info(r), "at": ("tv",), "min": MIN, "light": "led", "has": tuple(sorted(has)), "words": list(words)}


# ---------- Хэлбэр ----------
def sizes(r, W):
    """Хажуугийн хэсгүүдийн өргөн, мм: ([зүүн], [баруун]). Шүүгээ, тавиур ТВ-тэй давхцахгүй; багтахгүй бол тэгш хавтан нь эхэлж хасагдана."""
    room = (W - TV_W) / 2 - (140 if r["panel"] != "none" else 40)
    out = []
    for side in ("left", "right"):
        rows = [[k, min(ZONES[k][2], max(ZONES[k][1], w * W))] for k, w in r[side]]
        deep = lambda: sum(w for k, w in rows if ZONES[k][3])
        while deep() > room:                                 # гүн шүүгээнүүдийг багасгана, болохгүй бол нэгийг нь хасна
            big = [q for q in rows if ZONES[q[0]][3]]
            low = sum(ZONES[k][1] for k, _ in big)
            if low <= room:
                f = (room - low) / (deep() - low)
                for q in big:
                    q[1] = ZONES[q[0]][1] + (q[1] - ZONES[q[0]][1]) * f - 0.01
            else:
                rows.remove(big[0])
        if r["panel"] != "none":                             # хөвдөг хавтан ТВ-ээс өргөн үлдэнэ
            rows = [[k, w if ZONES[k][3] else min(w, max(ZONES[k][1], W * 0.3))] for k, w in rows]
        out.append([(k, round(w)) for k, w in rows])
    return out


PART = {"cream": "lacquer", "marble": "marble", "marble_dark": "marble2", "stone": "stone", "wood": "wood", "dark": "graphite", "tint": "tint", "plain": "plaster"}


def shape(M, r, door=None):
    """Жорыг M (jarvis_walls._Make)-д зурна. door: хаалга ойр тал ("left" | "right"), өндөр шүүгээ нөгөө талд нь. Буцаах: рендерт хэрэгтэй нэмэлт: {"cab", "show"}."""
    x0, x1, z1 = M.c["x0"], M.c["x1"], M.c["z1"]
    tall = {s: sum(w for k, w in r[s] if ZONES[k][3]) for s in ("left", "right")}
    if door and tall[door] > tall["left" if door == "right" else "right"]:
        r = dict(r, left=r["right"], right=r["left"])
    left, right = sizes(r, x1 - x0)
    low = CAB_H + 2
    top = z1 - 90 if r["cove"] else z1                       # далд гэрлийн ховил
    show = []
    M.box("plaster", x0, 80, x1, z1, 5, bev=0)
    a, b = x0 + sum(w for _, w in left), x1 - sum(w for _, w in right)
    spots = []                                               # [(төрөл, u0, u1, гадна тал)]
    u = x0
    for k, w in left:
        spots.append((k, u, u + w, -1))
        u += w
    u = x1
    for k, w in right:
        spots.append((k, u - w, u, 1))
        u -= w
    inner = [s for s in spots if not ZONES[s[0]][3]]
    m = PART[r["mid"]]
    if m != "plaster":
        n = max(2, round((b - a) / 750))
        big = m in ("marble", "stone")
        rows = [(low, 1040), (1040, 1880), (1880, top)] if big and top > 2200 else [(low, top)]
        for z, t in rows:
            for i in range(n):
                M.box(m, a + (b - a) * i / n + (2 if i else 0), z + 2, a + (b - a) * (i + 1) / n - (2 if i < n - 1 else 0), t - 2, 22, 6, "z", 1)
        if m == "marble2":                                   # гантигийн гэрэлт ирмэг
            M.led(a + 20, top - 12, b - 20, top - 12, (0, 1), 12)
            M.led(a if not left else a + 6, low + 60, a if not left else a + 6, top - 40, (-1, 0), 12)
    for k, e, f, sg in spots:
        if k in ("slat", "slat_dark"):
            M.box("black", e, low, f, top, 6, bev=0)
            n = max(2, round((f - e) / 62))
            for i in range(n):
                c = e + (f - e) * (i + 0.5) / n
                M.box("wood" if k == "slat" else "graphite", c - 17, low, c + 17, top, 26, 6, "z", 2, var=0.1)
        elif k == "flute":
            M.relief("lacquer", e, low, f, top, "flute", 22, 55)
        elif k in ("stone", "panel"):
            M.box("stone" if k == "stone" else "wood", e + 1, low, f - 1, top, 24, 4, "z", 1, var=0.05)
        elif k == "tall":
            M.box("wood", e, low, f, top, DEEP, along="z")
        elif k == "flute_tall":
            M.relief("lacquer", e, low, f, top, "flute", 8, 30)
            M.parts[-1]["wrap"] = {"d": DEEP, "round": sg}
        else:
            dark = k == "shelf_dark"
            out, back, d = "black" if dark else "wood", "black" if dark and m == "marble2" else "wood", DEEP - 20
            M.box(back, e, low, f, top, 12, along="z", bev=0)
            for p in (e, f - 20):
                M.box(out, p, low, p + 20, top, d, along="z")
            n = max(3, round((top - low) / 360))
            zs = [low + (top - low) * i / n for i in range(n + 1)]
            for i, z in enumerate(zs):
                t = 20 if z + 20 <= top else 0
                M.box("black" if k != "shelf" else "wood", e + 20, z - (0 if t else 20), f - 20, z + t, d - 4, along="u")
                if i:
                    M.led(e + 40, z - (4 if t else 24), f - 40, z - (4 if t else 24), (0, -1), 26)
            show.append({"u": [e + 20, f - 20], "z": [z + 20 for z in zs[:-1]], "h": (top - low) / n - 30, "v": d * 0.5})
            if k == "glass":
                M.box("glass", e + 22, low + 22, f - 22, top - 22, 5, d - 6, bev=0)
                for q in ((e, low, e + 22, top), (f - 22, low, f, top), (e, low, f, low + 22), (e, top - 22, f, top), ((e + f) / 2 - 11, low, (e + f) / 2 + 11, top)):
                    M.box("black", *q, 22, d - 4, bev=1)
    if r["panel"] != "none":
        # хавтан: гадна талын хамгийн эхний шүүгээнээс нөгөө талынх хүртэл, тэгш хавтангуудаа хагас дарна
        e = max([f for k, _, f, sg in spots if sg < 0 and ZONES[k][3]] + [a - (a - x0) * 0.45 if left and not ZONES[left[-1][0]][3] else a + 120])
        f = min([e_ for k, e_, _, sg in spots if sg > 0 and ZONES[k][3]] + [b + (x1 - b) * 0.45 if right and not ZONES[right[-1][0]][3] else b - 120])
        c = (x0 + x1) / 2
        e, f = min(e, c - TV_W / 2 - 110), max(f, c + TV_W / 2 + 110)
        s, t = 620, min(z1 - 380, 2050)
        M.box(PART[r["panel"]], e, s, f, t, 24, 60, "u", 3)
        M.led(e + 30, t - 22, f - 30, t - 22, (0, 1), 50)
        M.led(e + 30, s + 22, f - 30, s + 22, (0, -1), 50)
        for u, sg in ((e, -1), (f, 1)):
            if not any(ZONES[k][3] and min(abs(u - p), abs(u - q)) < 30 for k, p, q, _ in spots):
                M.led(u - sg * 22, s + 40, u - sg * 22, t - 40, (sg, 0), 50)
        if m == "marble":                                    # гантиг дээрх гуулин зураас
            for u in (e + (f - e) * 0.12, f - (f - e) * 0.12):
                M.box("metal", u - 3, t + 60, u + 3, top, 26, 4, "z", 0)
    if r["cove"]:
        M.led(x0 + 30, top + 30, x1 - 30, top + 30, (0, -1), 60)
        M.box("plaster", x0, z1 - 45, x1, z1, 110, bev=0)
    cab = dict(r["cab"], x0=x0, x1=x1, h=CAB_H, top=r["cab"]["top"])
    if cab.get("round"):
        cab["round"] = next((sg for k, _, _, sg in spots if k == "flute_tall"), -1)
    cab["free"] = [(p, q) for p, q in [(x0 + sum(w for k, w in left if ZONES[k][3]), x1 - sum(w for k, w in right if ZONES[k][3]))]][0]      # дээр нь юм тавьж болох хэсэг
    return {"cab": cab, "show": show}


def doors(W):
    """Тумбын хаалганы тоо."""
    return max(4, round(W / 650))


# ---------- Сонголт ----------
def rank(style, width, area=20.0, depth=4.0, glass=0.1, recipes=None):
    """Өрөөнд зохихоор нь эрэмбэлсэн [(түлхүүр, оноо, [шалтгаан])]. width: тумбын урт, мм; depth: ТВ-ээс эсрэг хана хүртэл, м; glass: цонх/шалны талбай."""
    out = []
    for i, (k, r) in enumerate((recipes or RECIPES).items()):
        s, why = 0.0, []
        st = list(r.get("styles") or ())
        if style in st:
            s += 6 - st.index(style)
            why.append("хэв маягт тань зохино")
        if r.get("mine"):                                    # хэрэглэгчийн өөрийн зургаас: хэв маяг нь таарвал түрүүнд
            s += 2.0 if style in st else 1.5 if not st else 0.5
            why.append("таны зургийн сангаас")
        lost = len(r["left"]) + len(r["right"]) - sum(len(q) for q in sizes(r, width))
        s -= 3 * lost
        deep = sum(w for q in sizes(r, width) for n, w in q if ZONES[n][3])
        if width < 2900 and deep > width * 0.3:
            s -= 1.5
        elif width >= 2900 and deep:
            s += 0.5
            why.append(f"{width / 1000:.1f} м хананд тавиур нь багтана")
        if r["mood"] == "dark" and (area < 16 or glass < 0.08):
            s -= 2.5                                         # жижиг, гэрэл багатай өрөөнд бараан хана даруулна
        elif r["mood"] == "light" and (area < 16 or glass < 0.08):
            s += 1
            why.append("цайвар тул өрөөг томруулж харагдуулна")
        if r["cab"]["base"] == "float" and (area < 16 or depth < 3.4):
            s += 1
            why.append("хөвдөг тумба шалыг чөлөөтэй харагдуулна")
        out.append((k, round(s - i * 0.001, 3), why))
    return sorted(out, key=lambda v: -v[1])
