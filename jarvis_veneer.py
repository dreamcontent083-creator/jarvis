"""JARVIS: модон өнгөлгөөний (veneer) өнгө ба хулсан хавтан (2800x1200, металл залгаастай).

plan["veneer"] = {"wood": түлхүүр, "bamboo": түлхүүр, "rooms": {"wood:living": түлхүүр, "bamboo:manager": ...}, "trim": металл, "gap": мм, "lay": "v" | "h"}.
"wood" нь өрөөний бүх модонд (ханын хавтан, рейк, шүүгээ, хаалга) хүчинтэй. Байхгүй бол хэв маягийнхаа өнгөөр.
Хулсан хавтан ханын уртад таарч тэнцүү хуваагдана (бүтэн хавтан байх албагүй), хооронд нь 5-30 мм металл залгаастай. Дэлгээс, материалын
хүснэгт, SketchUp, рендер бүгд layout()-аас нэг хуваалтыг авна. Хэмжээ мм.
"""
import math
import random
import re

SHEET_W, SHEET_H, SHEET_T = 1200, 2800, 8          # хавтангийн формат (хэрэглэгчийн өгсөн), нийтлэг зузаан
SKIRT = 80
GAP, GAP_MIN, GAP_MAX = 8, 5, 30                   # залгаасны өргөн

# түлхүүр: (нэр, дундаж өнгө, үгс). Цайвараас бараан руу: "цайвар болго" гэхэд энэ дарааллаар шилжинэ
WOODS = {
    "bleached": ("цайруулсан царс", "E2D6C2", ["цайруулсан царс", "tsairuulsan tsars", "bleached"]),
    "white_oak": ("цагаан царс", "DAC6A6", ["цагаан царс", "tsagaan tsars", "цайвар царс", "tsaivar tsars", "white oak"]),
    "ash": ("үнс мод", "D6C3A1", ["үнс мод", "uns mod", "яшил", "yashil", "ash!"]),
    "birch": ("хус", "DFC59D", ["хус!", "хусан", "hus!", "husan", "birch"]),
    "maple": ("агч", "D9B98C", ["агч", "agch", "maple"]),
    "pine": ("нарс", "D0AA74", ["нарс", "nars!", "narsan", "pine"]),
    "beech": ("бук", "CBA07A", ["бук!", "buk!", "beech"]),
    "silver_oak": ("мөнгөлөг саарал мод", "BDB6AA", ["мөнгөлөг мод", "mongolog mod", "мөнгөлөг саарал", "mongolog saaral"]),
    "oak": ("байгалийн царс", "C39C6B", ["байгалийн царс", "baigaliin tsars", "царс", "tsars", "oak"]),
    "greige_oak": ("саарал шаргал царс", "B3A28A", ["саарал шаргал", "saaral shargal", "greige"]),
    "larch": ("шинэс", "BD8957", ["шинэс", "shines!", "shinesen", "larch"]),
    "honey": ("зөгийн бал царс", "B98549", ["зөгийн бал", "zogiin bal", "zugiin bal", "honey"]),
    "elm": ("хайлаас", "B08B65", ["хайлаас", "hailaas", "elm!"]),
    "grey_oak": ("саарал царс", "9B9389", ["саарал царс", "saaral tsars", "саарал мод", "saaral mod", "grey oak", "gray oak"]),
    "teak": ("тик", "A67243", ["тик!", "tik!", "teak"]),
    "walnut_l": ("цайвар хушга", "99724F", ["цайвар хушга", "tsaivar hushga", "tsaivar khushga", "light walnut"]),
    "olive": ("чидун ногоон царс", "7F7F62", ["чидун", "chidun", "ногоон мод", "nogoon mod", "olive"]),
    "cherry": ("интоор", "A3643C", ["интоор", "intoor", "cherry"]),
    "walnut": ("хушга", "77533A", ["хушга", "hushga", "khushga", "walnut", "орех", "oreh"]),
    "mahogany": ("улаан мод", "7B4029", ["улаан мод", "ulaan mod", "махагон", "mahagon", "mahogany"]),
    "smoked": ("утсан царс", "5E4636", ["утсан царс", "utsan tsars", "smoked"]),
    "walnut_d": ("бараан хушга", "4A3226", ["бараан хушга", "baraan hushga", "baraan khushga", "dark walnut"]),
    "wenge": ("венге", "35271F", ["венге", "wenge", "венгэ"]),
    "black_oak": ("хар царс", "282523", ["хар царс", "har tsars", "хар мод", "har mod!", "black oak"]),
}
# Модны бүлэг (jarvis_harmony.WOODS): "хушгатай бол ..." гэсэн дүрэмд. Бүлэггүй нь аль ч нэрлэсэн модонд тооцогдохгүй
FAMILY = {"walnut_l": "walnut", "walnut": "walnut", "walnut_d": "walnut", "smoked": "smoked", "wenge": "smoked", "black_oak": "smoked", "ash": "ash", "birch": "ash", "maple": "ash",
          **{k: "oak" for k in ("bleached", "white_oak", "silver_oak", "oak", "greige_oak", "honey", "grey_oak", "olive")}}
# Хулсан хавтангийн гадаргуу: (нэр, рендерийн материал, дундаж өнгө, үгс)
SKINS = {
    "natural": ("байгалийн хулсны хээ", "bamboo:C9A468", "C9A468", ["байгалийн хулс", "baigaliin huls", "хулсны хээ", "hulsnii hee"]),
    **{k: (WOODS[k][0] + " хээтэй", "wood:" + WOODS[k][1], WOODS[k][1], WOODS[k][2]) for k in ("white_oak", "ash", "oak", "greige_oak", "grey_oak", "walnut_l", "walnut", "smoked", "black_oak")},
    "linen": ("цөцгий даавуун гадаргуу", "fabric:E3DACA", "E3DACA", ["цөцгий даавуу", "tsotsgii daavuu", "даавуу", "daavuu", "linen", "fabric"]),
    "beige_cloth": ("шаргал даавуун гадаргуу", "fabric:CDBBA0", "CDBBA0", ["шаргал даавуу", "shargal daavuu"]),
    "grey_cloth": ("саарал даавуун гадаргуу", "fabric:AFACA5", "AFACA5", ["саарал даавуу", "saaral daavuu"]),
    "travertine": ("травертин чулуун хээ", "stone:D6C8AF", "D6C8AF", ["травертин", "travertin"]),
    "calacatta": ("цагаан гантиг хээ", "slab:ECE8E0_8F877B", "ECE8E0", ["цагаан гантиг", "tsagaan gantig", "гантиг", "gantig", "marble"]),
    "marquina": ("хар гантиг хээ", "slab:232222_C9C2B4", "232222", ["хар гантиг", "har gantig"]),
    "concrete": ("саарал бетон хээ", "cement:A5A29C", "A5A29C", ["бетон", "beton", "цемент", "tsement"]),
    "cream_leather": ("цөцгий арьсан гадаргуу", "leather:D8C7AE", "D8C7AE", ["цөцгий арьс", "tsotsgii aris", "арьс", "aris", "leather"]),
    "white": ("цагаан, матт", "matt:ECE8DF", "ECE8DF", ["цагаан", "tsagaan", "white"]),
    "sage": ("бүдэг ногоон, матт", "matt:A3AD96", "A3AD96", ["ногоон", "nogoon", "sage"]),
}
TRIMS = {   # металл залгаас
    "gold": ("алтлаг", "C9A050", ["алт!", "алтан", "алтлаг", "алтны", "alt!", "altan", "altlag", "altnii", "gold", "гууль", "guuli", "gouli"]),
    "copper": ("зэс", "B87046", ["зэс", "zes", "copper"]),
    "silver": ("мөнгөлөг", "C3C5C7", ["мөнгө", "mongo", "mungu", "mungo", "mongon", "silver", "никель", "nikel", "хром", "hrom", "зэвэрдэггүй", "zeverdeggui"]),
    "black": ("хар", "1E1E20", ["хар!", "har!", "black"]),
    "rose": ("rose gold", "C68D7A", ["rose", "роуз", "ягаан алт", "yagaan alt"]),
    "bronze": ("хүрэл", "7B5B3E", ["хүрэл", "hurel", "huurel", "bronze", "бронз"]),
}
ALL = [("wood", k) for k in WOODS] + [("bamboo", k) for k in SKINS]      # каталогийн дугаар: 1-24 модон, 25-44 хулсан хавтан

# Шинэ зурагт хэв маягаар ээлжлэх нь: (модны өнгө, хулсан хавтангийн гадаргуу, залгаас). Хэт бараан өнгийг зөвхөн хэрэглэгч нэрлэхэд тавина
_LIGHT = (("white_oak", "ash", "birch", "maple", "oak", "beech"), ("white_oak", "linen", "oak", "ash", "natural"), ("black", "silver", "gold"))
_WARM = (("oak", "white_oak", "greige_oak", "elm", "larch", "maple"), ("oak", "travertine", "beige_cloth", "white_oak", "cream_leather"), ("gold", "copper", "bronze"))
_RICH = (("walnut_l", "teak", "elm", "cherry", "walnut", "greige_oak"), ("walnut_l", "calacatta", "travertine", "walnut", "cream_leather"), ("gold", "rose", "copper", "black"))
_DARK = (("walnut", "walnut_l"), ("walnut", "walnut_l", "marquina", "cream_leather"), ("gold", "copper", "bronze"))      # бар, лаунж: бараавтар хушга
_LOFT = (("honey", "elm", "grey_oak", "walnut_l", "teak", "larch"), ("concrete", "grey_oak", "walnut_l", "grey_cloth", "oak"), ("black", "copper", "silver"))
POOL = {"scandinavian": _LIGHT, "japandi": _LIGHT, "japanese": _LIGHT, "green_office": _LIGHT, "blush_beauty": _LIGHT, "warm_minimal": _WARM, "organic_modern": _WARM,
        "earthy_cafe": _WARM, "beige_boutique": _WARM, "clay_spa": _WARM, "luxury_modern": _RICH, "modern_classic": _RICH, "trend_2026": _RICH, "mid_century": _RICH,
        "mongolian": _RICH, "hanok": _RICH, "speakeasy": _DARK, "velvet_lounge": _DARK, "soft_loft": _LOFT, "neo_bar": _LOFT, "concrete": _WARM, "concrete_bar": _DARK, "olive_salon": _WARM,
        "tech_gaming": (("grey_oak", "silver_oak", "black_oak"), ("concrete", "grey_oak", "marquina"), ("black", "silver"))}


def clean(v):
    """Зөвхөн танигдсан утгууд; юу ч үлдээгүй бол {}."""
    v = v if isinstance(v, dict) else {}
    out = {k: v[k] for k, ok in (("wood", WOODS), ("bamboo", SKINS), ("trim", TRIMS), ("lay", ("v", "h"))) if isinstance(v.get(k), str) and v[k] in ok}
    if isinstance(v.get("gap"), (int, float)) and GAP_MIN <= v["gap"] <= GAP_MAX:
        out["gap"] = int(v["gap"])
    rooms = {}
    for k, c in (v.get("rooms") if isinstance(v.get("rooms"), dict) else {}).items():
        mat = str(k).partition(":")[0]
        if ":" in str(k) and c in {"wood": WOODS, "bamboo": SKINS}.get(mat, ()):
            rooms[str(k)[:30]] = c
    if rooms:
        out["rooms"] = rooms
    if v.get("named") and "wood" in out:                   # модны өнгийг хэрэглэгч өөрөө нэрлэсэн: тавилга, ханын хавтан модоороо үлдэнэ (jarvis_fronts)
        out["named"] = 1
    return out


REDDISH = ("walnut_l", "teak", "cherry", "mahogany", "honey", "beech", "larch")


def auto(style, purpose=None, old=None):
    """Шинэ зурагт хэв маягт нь тохирох, зураг бүрт өөр сонголт. Хэрэглэгчийн нэрлэсэн (old) нь давуу. Зургаас сурсан маягт өнгийг нь өөрчлөхгүй."""
    out = {}
    if style in POOL:
        a, b, c = POOL[style]
        if purpose in (None, "house", "apartment", "dormitory") and style not in ("mid_century", "mongolian"):      # айлд улбар шар, улаан туяатай мод нэрлэсэн үед л
            a, b = (tuple(k for k in q if k not in REDDISH) for q in (a, b))
            a += ("greige_oak", "white_oak") if POOL[style] is _RICH else ()
        out = {"wood": random.choice(a), "bamboo": random.choice(b), "trim": random.choice(c), "gap": random.choice((5, 8, 10))}
        if purpose == "office":                            # оффист хэвтээ хуваалт ч болно
            out["lay"] = random.choice("vh")
    return clean({**out, **clean(old)})


# ---------- Планаас унших ----------
def wood_hex(plan, zone=None):
    """Модны өнгө "RRGGBB"; сонгоогүй бол None (хэв маягийнхаа өнгө)."""
    v = clean(plan.get("veneer"))
    k = (v.get("rooms") or {}).get(f"wood:{zone}") if zone else v.get("wood")
    return WOODS[k][1] if k else None


def lit(h):
    """Рендерт өгөх өнгө: шаргал гэрэл, зургийн тодосгол модыг улбар шар болгодог тул бага зэрэг зөөлрүүлнэ (үлдсэнийг материал өөрөө хийнэ)."""
    import jarvis_harmony as HM
    L, C, H = HM.lch(h)
    return HM.hexa(L, C * (0.72 + 0.1 * min(1.0, max(0.0, (L - 0.55) / 0.25))), H + 8)


def skin(plan, zone=None):
    v = clean(plan.get("veneer"))
    return (v.get("rooms") or {}).get(f"bamboo:{zone}") or v.get("bamboo") or "natural"


def trim(plan):
    """(түлхүүр, өргөн мм)."""
    v = clean(plan.get("veneer"))
    return v.get("trim", "gold"), v.get("gap", GAP)


def lay(plan):
    return clean(plan.get("veneer")).get("lay", "v")


def _both(plan, mat, table, first):
    rooms = clean(plan.get("veneer")).get("rooms") or {}
    import jarvis_finish as FN
    return "; ".join([table[first][0]] * bool(first) + [f"{FN.ROOM_MN.get(k.partition(':')[2], '')}: {table[c][0]}" for k, c in rooms.items() if k.startswith(mat + ":")])


def short(k):
    """Хулсан хавтангийн гадаргуугийн богино нэр: "цайвар хушга", "цагаан гантиг"."""
    return "байгалийн хулс" if k == "natural" else re.sub(r" (?:хээтэй|хээ|гадаргуу)$", "", SKINS[k][0])


def labels(plan):
    """{'ХӨ-4': ..., 'ХӨ-7': ...}: дэлгээс, материалын хүснэгтийн нэр. Нүдэндээ багтахаар богино; өрөө бүрд өөр өнгө нь дэлгээс дээрээ бичигдэнэ."""
    plan = plan or {}
    out, v = {}, clean(plan.get("veneer"))
    rooms = v.get("rooms") or {}
    wood = {c for k, c in rooms.items() if k.startswith("wood:")} | {v.get("wood")} - {None}
    if wood:
        name = WOODS[wood.pop()][0] if len(wood) == 1 else "өнгө өрөөгөөр өөр"
        out["ХӨ-4"] = f"Модон хавтан, босоо ховилтой, {name}, галд тэсвэртэй"
        out["ХӨ-8"] = f"Акустик модон рейк, {name}, эсгий дэвсгэртэй"
    k, g = trim(plan)
    skins = {c for r, c in rooms.items() if r.startswith("bamboo:")} | {skin(plan)}
    out["ХӨ-7"] = f"Хулсан хавтан {SHEET_H}x{SHEET_W}, {short(skins.pop()) if len(skins) == 1 else 'дэлгээс дэх өнгөөр'}, {TRIMS[k][0]} залгаас {g} мм"
    return out


def note(plan, L, ceil, zone=None):
    """Дэлгээс дээрх тэмдэглэл: "цайвар хушга, 8x1111, зэс 10 мм"."""
    p, (k, g) = layout(L, ceil, trim(plan)[1], lay(plan))["panels"], trim(plan)
    r = p[0]
    size = f"{len(p)}ш {r[2] - r[0]:.0f}x{r[3] - r[1]:.0f}" if lay(plan) == "h" else f"{sum(q[1] == r[1] for q in p)}x{r[2] - r[0]:.0f}"
    return f"{short(skin(plan, zone))}, {size}" + (f", {TRIMS[k][0]} {g} мм" if len(p) > 1 else "")


# ---------- Хуваалт ----------
def _split(total, size, gap):
    """total уртыг size-аас том биш тэнцүү хэсгүүдэд: [(a, b)], хооронд нь gap."""
    n = max(1, math.ceil((total + gap) / (size + gap) - 1e-9))
    w = (total - (n - 1) * gap) / n
    return [(k * (w + gap), k * (w + gap) + w) for k in range(n)]


def layout(L, ceil, gap=GAP, way="v"):
    """Нэг ханын хуваалт: {'panels': [(u0, z0, u1, z1)], 'strips': [(u0, z0, u1, z1)]}. Босоо: ханын уртыг 1200-аас ихгүй тэнцүү
    хэсэгт, 2800-аас дээш бол хэвтээ залгаастай. Хэвтээ: өндрийг 1200-аас ихгүй тэнцүү эгнээнд, уртыг нь 2800-аас ихгүй хэсэгт."""
    H = ceil - SKIRT
    if way == "h":
        cols, rows = _split(L, SHEET_H, gap), _split(H, SHEET_W, gap)
    else:
        cols, rows = _split(L, SHEET_W, gap), [(0, H)]
        if H > SHEET_H + gap + 20:
            rows = [(0, SHEET_H), (SHEET_H + gap, H)]
    strips = [(a[1], SKIRT, b[0], ceil) for a, b in zip(cols, cols[1:])]
    strips += [(c[0], SKIRT + a[1], c[1], SKIRT + b[0]) for a, b in zip(rows, rows[1:]) for c in cols]
    return {"panels": [(a, SKIRT + p, b, SKIRT + q) for p, q in rows for a, b in cols], "strips": strips}


def holes(plan, w, ceil):
    """Дэлгээсний нээлхийнүүд: [(u0, z0, u1, z1)] мм."""
    import jarvis_acadpro as PR
    import jarvis_elev as EL
    import jarvis_plan
    top, out = min(EL.SILL + PR.WIN_H, ceil - 50), []
    for k, a, b in w["open"]:
        s = w["win"].get((a, b))
        if s:
            out += [(a + u, s["sill"], a + v, s["sill"] + h) for u, v, h in s["geom"]["cuts"]]
        elif k == "pass":
            out.append((a, 0, b, ceil))
        else:
            out.append((a, 0, b, PR.opening_h(plan, (k, 0))) if k in jarvis_plan.DOORS else (a, EL.SILL, b, top))
    return out + [(a, 0, b, ceil) for a, b in w["glass"]]


def pieces(plan, w, ceil):
    """layout-ыг нээлхийгээр таслав: (хавтангийн хэсгүүд, залгаасны хэсгүүд)."""
    import jarvis_render3d as R3
    g = layout(w["L"], ceil, trim(plan)[1], lay(plan))
    cut = holes(plan, w, ceil)
    return tuple([q for r in g[k] for q in R3._solids(*r, cut)] for k in ("panels", "strips"))


def count(plan, w, ceil):
    """(хуваалтын бичиг, 2800x1200 хавтангийн тоо, залгаасны урт м). Тоо нь хуваалтаар, эвдрэлийн нөөцгүй."""
    g, cut, way = layout(w["L"], ceil, trim(plan)[1], lay(plan)), holes(plan, w, ceil), lay(plan)
    import jarvis_render3d as R3
    left = [r for r in g["panels"] if R3._solids(*r, cut)]
    sizes = {}
    for u0, z0, u1, z1 in left:
        a, b = (z1 - z0, u1 - u0) if way == "h" else (u1 - u0, z1 - z0)      # a: хавтангийн 1200 талд, b: 2800 талд
        sizes[(round(a), round(b))] = sizes.get((round(a), round(b)), 0) + 1
    n = sum(math.ceil(k / max(1, int(SHEET_W // a) * int(SHEET_H // b))) for (a, b), k in sizes.items())
    strips = [q for r in g["strips"] for q in R3._solids(*r, cut)]
    run = sum(max(r[2] - r[0], r[3] - r[1]) for r in strips) / 1000
    text = " + ".join(f"{k} ш {b}x{a}" if way == "h" else f"{k} ш {a}x{b}" for (a, b), k in sizes.items())
    return text, n, run


def surprise(plan):
    """Шинэ зурагт хулсан хавтанг өөрөө санал болгох өрөө (заримдаа): ["bamboo:meeting"] эсвэл []. Гарах замд тавихгүй."""
    if random.random() > 0.4:
        return []
    kind = plan.get("purpose", "house")
    return [random.choice({"office": ("bamboo:meeting", "bamboo:manager"), "house": ("bamboo:living", "bamboo:bedroom"), "apartment": ("bamboo:living", "bamboo:bedroom")}.get(kind, ("bamboo",)))]


def report(plan, walls, ceil):
    """Хэрэглэгчид хэлэх мөрүүд: модны өнгө, хулсан хавтангийн хуваалт, залгаас."""
    v, out = clean(plan.get("veneer")), []
    if v.get("wood") or any(k.startswith("wood:") for k in v.get("rooms") or {}):
        out.append("Модны өнгө: " + _both(plan, "wood", WOODS, v.get("wood")))
    rows = [t for t in walls if t.get("mat") == "bamboo"]
    if rows:
        k, g = trim(plan)
        out.append(f"Хулсан хавтан {SHEET_H}x{SHEET_W}: {_both(plan, 'bamboo', SKINS, skin(plan))}, {'хэвтээ' if lay(plan) == 'h' else 'босоо'} хуваалт, {TRIMS[k][0]} металл залгаас {g} мм")
        for t in rows:
            text, n, run = count(plan, t["wall"], ceil)
            out.append(f"Дэлгээс {t['n']:02d}, {t['room']}: {text}, бүтэн хавтан {n} ш" + (f", залгаас {run:.1f} м" if run else ", залгаасгүй"))
    return out


def bill(plan, walls, ceil):
    """Түүврийн мөрүүд: [(нэр, хэмжээ, тоо)]."""
    rows = [count(plan, t["wall"], ceil) for t in walls if t.get("mat") == "bamboo"]
    if not rows:
        return []
    k, g = trim(plan)
    run = sum(r[2] for r in rows)
    return [("ХӨ-7 Хулсан хавтан", f"{SHEET_H}x{SHEET_W}x{SHEET_T}", str(sum(r[1] for r in rows)))] + ([(f"ХӨ-7 {TRIMS[k][0]} металл залгаас, м", f"{g} мм", f"{run:.1f}")] if run else [])


def scene(plan, t, ceil):
    """Рендерт: нэг ханын хуваалт метрээр."""
    g, m = layout(t["wall"]["L"], ceil, trim(plan)[1], lay(plan)), lambda r: [round(v / 1000, 4) for v in r]
    mat = SKINS[skin(plan, t["zone"])][1]
    return {"m": "wood:" + lit(mat[5:]) if mat.startswith("wood:") else mat, "trim": TRIMS[trim(plan)[0]][1], "along": "u" if lay(plan) == "h" else "z",
            "panels": [m(r) for r in g["panels"]], "strips": [m(r) for r in g["strips"]]}


# ---------- SketchUp ----------
def su_panels(plan, base):
    """SketchUp-ийн Ruby мөрүүд: хулсан хавтан ба металл залгаас, хаалга цонхны нүхтэй."""
    import jarvis_elev as EL
    import jarvis_light as LT
    import jarvis_su3d as SU
    if not (plan.get("accent") or plan.get("wallart")):
        return []
    ceil = EL.ceiling_z(plan)
    walls = [t for t in EL.collect(plan, LT.furniture_fn(plan)) if t.get("mat") == "bamboo"]
    if not walls:
        return []
    rgb = lambda h: [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    k = trim(plan)[0]
    skins = list(dict.fromkeys(skin(plan, t["zone"]) for t in walls))
    ruby = lambda var, name, h: f"{var} = model.materials[{SU._q(name)}] || JarvisSU.mat(model, {SU._q(name)}, {rgb(h)})"      # хэрэглэгчийн сольсон материал хэвээр
    out = [ruby(f"bamb{i}", f"JARVIS Хулсан хавтан - {SKINS[s][0].replace(',', '')}", SKINS[s][2]) for i, s in enumerate(skins)]
    out.append(ruby("bambt", f"JARVIS Залгаас - {TRIMS[k][0]} (Metal)", TRIMS[k][1]))
    out.append("bg = ents.add_group\nbg.name = 'Хулсан хавтан'\nbg = bg.entities")
    for t in walls:
        z = base + t["level"] * plan["storey"]
        for rows, var, d in zip(pieces(plan, t["wall"], ceil), (f"bamb{skins.index(skin(plan, t['zone']))}", "bambt"), (SHEET_T, SHEET_T + 1)):
            for a, p, b, q in rows:
                (x0, y0), (x1, y1) = EL.world(t["rect"], t["side"], a, 0), EL.world(t["rect"], t["side"], b, d)
                x0, x1, y0, y1 = min(x0, x1) / 1000, max(x0, x1) / 1000, min(y0, y1) / 1000, max(y0, y1) / 1000
                out.append(f"JarvisSU.box(bg, {x0:.3f}, {y0:.3f}, {z + p / 1000:.3f}, {x1 - x0:.3f}, {y1 - y0:.3f}, {(q - p) / 1000:.3f}, {var})")
    return out


# ---------- Хүсэлт ----------
VENEER = ["veneer", "venir", "венир", "виниир", "шпон", "shpon"]
WOOD = ["модон өнг", "modon ong", "modon ung", "модны өнг", "modnii ong", "modnii ung", "modny ong", "модон хан", "modon han", "modon hana", "модон өнгөл", "modon ongol", "modon ungul",
        "модон хавтан", "modon havtan", "модны хээ", "modnii hee"]
BAMBOO = ["хулсан хавтан", "hulsan havtan", "husan havtan", "khulsan havtan", "hulsan hawtan", "хулс!", "хулсан", "хулсны", "huls!", "hulsan", "hulsnii", "bamboo", "бамбук", "bambuk"]
JOINT = ["залгаас", "zalgaas", "залга", "zalga", "заадас", "zaadas", "заадс", "zaads", "завсар", "zavsar", "завср", "zavsr", "профиль", "profil", "зурвас", "zurvas", "төмөр", "tomor", "tumur"]
COLOR = ["өнг", "ongo", "ongii", "ungu", "ungo", "ungii", "ongot", "ongoor"]
SET = ["болго", "bolgo", "bolgooroi", "сонго", "songo", "соль", "soli", "солиод", "тавь", "tavi", "авъя", "avya", "хий", "hii", "оруул", "oruul", "нэм", "nem", "наа", "naa", "хуваа", "huvaa", "өөрчил", "uurchil", "oorchil"]
ADD = ["оруул", "oruul", "нэм", "nem", "наа!", "naa!", "тавь", "tavi", "хий", "hii"]
ALWAYS_SHOW = ["мэдэх", "medeh", "medne", "олон өнг", "olon ong", "olon ung"]
SHOW = ["харуул", "haruul", "үзүүл", "uzuul", "vzvvl", "жагсаалт", "jagsaalt", "каталог", "katalog", "сан!", "san!", "ямар", "yamar", "юу байна", "yu baina", "yu bn"]
OTHER = ["өөр!", "oor!", "uur!", "өөрөөр", "uuruur", "дараагийн", "daraagiin", "солиод өг", "өөрчил", "uurchil", "oorchil"]
LIGHTER, DARKER = ["цайвар", "tsaivar", "цайруул", "tsairuul", "гэгээтэй", "gegeetei"], ["бараан", "baraan", "гүн", "gun!", "харлуул"]
LAY_H, LAY_V = ["хэвтээ", "hevtee", "хөндлөн", "hondlon", "hundlun", "khondlon"], ["босоо", "bosoo", "босгоо"]
NOT = ["шал!", "шалны", "шалыг", "shal!", "shalnii", "shaliig", "паркет", "parket", "тааз", "taaz", "хаалг", "haalg", "цонх", "tsonh", "фасад", "fasad", "гадна", "gadna", "гэрэл", "gerel", "гэрл", "gerl",
       "led", "сайт", "sait", ".mn", "egger", "эггер", "hansol", "хансол", "cleaf", "үнэ", "une!", "uniig", "uniin", "ширээ", "shiree", "сандал", "sandal"]


def _pick(table, i, has):
    """Хүсэлтэд нэрлэсэн хамгийн урт таарсан нэрээр нь."""
    hit = [(len(w), k) for k, v in table.items() for w in v[i] if has([w])]
    return max(hit)[1] if hit else None


def request(c, has, shown=False, new=False):
    """{'do': 'show'} | {'do': 'set', 'mat': 'wood'|'bamboo', ...: key, step, next, trim, gap, lay, rooms, add} | None. shown: каталогоо дөнгөж харуулсан.
    new: шинэ зургийн хүсэлтээс зөвхөн нэрлэсэн өнгө, залгаасыг авна (үйл үг шаардахгүй)."""
    import jarvis_finish as FN
    t = re.sub(r"\b(?:2800|1200|1220|2440|3000)\s*[*xх×]\s*(?:2800|1200|1220|2440|3000)\b", " ", c)      # хавтангийн формат
    if re.search(r"\d\s*[*xх×]\s*\d", t) and not new:
        return None
    m = re.search(r"\b(\d{1,2})\s*-?\s*(?:р|r|ыг|ийг|iig|yg|дугаар|dugaar)\b(?!\s*(?:давхар|давхр|davhar|davhr|өрөө|uruu|oroo))", t)
    rooms = [k for k, words in FN.ROOMS.items() if has(words)]
    nouns = has(VENEER + WOOD) or has(BAMBOO)
    if not nouns:
        if shown and m and has(SET) and 1 <= int(m.group(1)) <= len(ALL) and len(c.split()) <= 6 and not has(NOT):
            mat, key = ALL[int(m.group(1)) - 1]
            return {"do": "set", "mat": mat, "key": key, "rooms": rooms, "add": mat == "bamboo"}
        return None
    if has(NOT) and not new or has(["хас", "has!", "hasaj", "hasaad", "арилга", "arilga"]) and not new:
        return None
    mat = "bamboo" if has(BAMBOO) else "wood"
    if not new and has(ALWAYS_SHOW) or not new and has(SHOW) and not has(["болго", "bolgo", "оруул", "oruul", "тавь", "tavi"]):
        return {"do": "show", "mat": mat}
    out = {"do": "set", "mat": mat, "rooms": rooms, "add": mat == "bamboo" or has(ADD) and has(["хавтан", "havtan", "хана", "hana"])}
    joint = has(JOINT)
    if mat == "bamboo":
        k = _pick(TRIMS, 2, has)
        if k and (joint or k in ("gold", "copper", "rose", "bronze")):       # "хар", "мөнгөлөг" нь залгаас гэж хэлээгүй бол гадаргуугийн өнгө
            out["trim"] = k
        g = re.search(r"\b(\d{1,2})\s*(?:мм|mm|миллиметр|millimetr)", t)
        if g:
            out["gap"] = min(GAP_MAX, max(GAP_MIN, int(g.group(1))))
        if has(LAY_H) or has(LAY_V):
            out["lay"] = "h" if has(LAY_H) else "v"
        key = _pick(SKINS, 3, has)
        if key in ("white", "sage") and out.get("trim") and joint and not has(COLOR):
            key = None
    else:
        key = _pick(WOODS, 2, has)
    if m and not key and not new and 1 <= int(m.group(1)) <= len(ALL) and ALL[int(m.group(1)) - 1][0] == mat:
        key = ALL[int(m.group(1)) - 1][1]
    if key:
        out["key"] = key
    elif has(LIGHTER) or has(DARKER):
        dark = re.search(r"(?:бараан|гүн|baraan|gun)\b[^,.]*\b(?:байна|baina|bn|bna)\b", t)          # "арай гүн байна" = цайвар болгох хүсэлт
        out["step"] = -1 if has(LIGHTER) or dark else 1
    elif has(OTHER):
        out["next"] = True
    got = any(k in out for k in ("key", "step", "next", "trim", "gap", "lay"))
    return out if got and (new or has(SET) or has(OTHER) or out.get("step")) else None


def _lum(h):
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.299 * r + 0.587 * g + 0.114 * b


def assign(plan, want, base="8A6446"):
    """Хүсэлтийг тусгасан шинэ plan["veneer"]. base: өнгө сонгоогүй үеийн хэв маягийн мод (алхам үүнээс эхэлнэ)."""
    v = clean(plan.get("veneer"))
    mat, table, hx = want["mat"], WOODS if want["mat"] == "wood" else SKINS, (lambda k: WOODS[k][1]) if want["mat"] == "wood" else (lambda k: SKINS[k][2])
    rooms = dict(v.get("rooms") or {})
    now = rooms.get(f"{mat}:{want['rooms'][0]}") if want.get("rooms") else None
    now = now or v.get(mat) or (None if mat == "wood" else "natural")
    key = want.get("key")
    if want.get("step"):                                   # нэг мэдэгдэхүйц шат цайвар, бараан; бүлэг дотроо (модон хээ модон хээгээрээ)
        lum = _lum(hx(now) if now else base)
        same = [k for k in table if k != now and (mat == "wood" or SKINS[k][1].split(":")[0] == SKINS[now][1].split(":")[0] or SKINS[now][1].startswith("bamboo") and SKINS[k][1].startswith("wood"))]
        side = [k for k in same if (_lum(hx(k)) - lum) * -want["step"] > 14]
        tone = lambda h: (int(h[:2], 16) - int(h[4:], 16)) / max(1.0, _lum(h))               # шаргал, саарал аяс нь хадгалагдана
        key = min(side, key=lambda k: abs(abs(_lum(hx(k)) - lum) - 32) + 60 * abs(tone(hx(k)) - tone(hx(now) if now else base))) if side else None
        if not key:
            return None, "Үүнээс " + ("цайвар" if want["step"] < 0 else "бараан") + " өнгө санд алга. \"" + ("veneer" if mat == "wood" else "hulsan havtan") + "iin ongo haruul\" гэж бүгдийг нь харж болно."
    elif want.get("next"):
        keys = list(table)
        key = keys[(keys.index(now) + 1) % len(keys)] if now else "oak"
    if key:
        if want.get("rooms"):
            rooms.update({f"{mat}:{r}": key for r in want["rooms"]})
        else:
            v[mat] = key
            if mat == "wood":
                v["named"] = 1
            rooms = {k: c for k, c in rooms.items() if not k.startswith(mat + ":")}
    v["rooms"] = rooms
    v.update({k: want[k] for k in ("trim", "gap", "lay") if want.get(k)})
    return clean(v), ""


# ---------- Каталог ----------
def listing(plan=None, mat=None):
    v, out = clean((plan or {}).get("veneer")), []
    for m, title, table in (("wood", "Модон өнгөлгөө (veneer)", WOODS), ("bamboo", f"Хулсан хавтан {SHEET_H}x{SHEET_W}", SKINS)):
        if mat in (None, m):
            out.append(title + ": " + ", ".join(f"{i}. {table[k][0]}" + (" (одоо)" if v.get(m) == k else "") for i, (g, k) in enumerate(ALL, 1) if g == m))
    if mat != "wood":
        out.append("Залгаас: " + ", ".join(t[0] for t in TRIMS.values()) + f"; өргөн {GAP_MIN}-{GAP_MAX} мм")
    return "\n".join(out)


def figure(w, h, seed=0):
    """Модны тод судал (уулан хээ, нарийн нүх сүв) саарал зургаар: L горим, 255 цайвар."""
    from PIL import Image
    rnd = random.Random(seed)
    k = [(rnd.uniform(0.4, 2.2), rnd.uniform(0.8, 4.0), rnd.uniform(0, 6.3), rnd.uniform(0.04, 0.13)) for _ in range(7)]
    mid, bend, rise = rnd.uniform(0.36, 0.64), rnd.uniform(9, 13), rnd.uniform(1.6, 2.4)
    lines = [rnd.uniform(-7, 7) for _ in range(w)]
    px = bytearray(w * h)
    for y in range(h):
        v = y / h
        mx = mid + 0.03 * math.sin(v * 4 + seed)
        for x in range(w):
            u = x / w - mx
            f = -v * rise + bend * u * u / (0.09 + abs(u)) + sum(a * math.sin(p * 6.3 * x / w + q * v + s) for p, q, s, a in k)
            r = f * 3.0 % 1.0
            px[y * w + x] = max(0, min(255, int(196 - 58 * r * r + 44 * max(0.0, 1 - r * 7) * -1 + lines[x])))
    d = Image.frombytes("L", (w, h), bytes(px))
    from PIL import ImageDraw
    pen = ImageDraw.Draw(d)
    for _ in range(w * h // 260):                          # нүх сүвийн богино босоо зураас
        x, y = rnd.randrange(w), rnd.randrange(h)
        pen.line((x, y, x, y + rnd.randint(4, 14)), fill=max(0, d.getpixel((x, y)) - rnd.randint(8, 26)))
    return d


def swatch(mat, w, h, seed=0):
    """Нэг материалын жижиг дээж. mat: 'wood:HEX', 'fabric:HEX', 'slab:HEX_HEX' ..."""
    from PIL import Image, ImageDraw, ImageFilter, ImageOps
    kind, _, arg = mat.partition(":")
    c = tuple(int(arg[i:i + 2], 16) for i in (0, 2, 4))
    mul = lambda f: tuple(max(0, min(255, int(v * f))) for v in c)
    if kind == "wood":
        return ImageOps.colorize(figure(w, h, seed), mul(0.25), mul(1.1), mid=mul(1.0), midpoint=172)
    im = Image.new("RGB", (w, h), c)
    d, rnd = ImageDraw.Draw(im), random.Random(seed)
    if kind == "bamboo":
        for x in range(0, w, 14):
            d.rectangle((x, 0, x + 13, h), fill=mul(rnd.uniform(0.9, 1.08)))
            for _ in range(2):
                y = rnd.randrange(h)
                d.line((x, y, x + 13, y), fill=mul(0.7), width=2)
    elif kind == "fabric":
        for y in range(0, h, 4):
            d.line((0, y, w, y), fill=mul(rnd.uniform(0.9, 0.97)))
        for x in range(0, w, 4):
            d.line((x, 0, x, h), fill=mul(rnd.uniform(0.95, 1.05)))
    elif kind == "slab":
        v = tuple(int(arg[7:][i:i + 2], 16) for i in (0, 2, 4))
        for _ in range(4):
            x, y, pts = rnd.uniform(-w * 0.3, w), 0, []
            while y < h + 20:
                pts.append((x, y))
                x, y = x + rnd.uniform(-6, 22), y + rnd.uniform(8, 20)
            d.line(pts, fill=v, width=rnd.choice((1, 2, 3)))
        im = im.filter(ImageFilter.GaussianBlur(0.8))
    elif kind in ("stone", "cement", "leather"):
        n = Image.effect_noise((w // 6, h // (24 if kind == "stone" else 6)), 60).resize((w, h), Image.BICUBIC)
        im = ImageOps.colorize(n, mul(0.88), mul(1.08))
    return im


def picture(path, width=2000):
    """Каталог: дугаартай бүх өнгө, доор нь залгаасны металл."""
    from PIL import Image, ImageDraw, ImageFont

    def font(size, bold=False):
        for f in ("arialbd.ttf" if bold else "arial.ttf", "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(f, size)
            except OSError:
                continue
        return ImageFont.load_default()
    cols, sh = 8, 250
    cw, ch, head = (width - 40) // cols, sh + 62, 96
    n1, n2 = len(WOODS), len(SKINS)
    r1, r2 = math.ceil(n1 / cols), math.ceil(n2 / cols)
    H = 2 * head + (r1 + r2) * ch + head + 190
    im = Image.new("RGB", (width, H), "#f7f5f1")
    d = ImageDraw.Draw(im)

    def block(y, title, rows, first):
        d.text((30, y + 28), title, font=font(38, True), fill="#222222")
        for i, (name, mat) in enumerate(rows):
            x, z = 20 + (i % cols) * cw, y + head + (i // cols) * ch
            im.paste(swatch(mat, cw - 20, sh, first + i), (x + 10, z))
            d.ellipse((x + 20, z + 10, x + 62, z + 52), fill="#222222")
            d.text((x + 41, z + 31), str(first + i), font=font(20, True), fill="#ffffff", anchor="mm")
            words, line = name.split(), ""
            lines = []
            for q in words:
                if d.textlength((line + " " + q).strip(), font=font(19)) > cw - 22:
                    lines.append(line)
                    line = q
                else:
                    line = (line + " " + q).strip()
            for j, s in enumerate((lines + [line])[:2]):
                d.text((x + 12, z + sh + 6 + 24 * j), s, font=font(19), fill="#333333")
        return y + head + math.ceil(len(rows) / cols) * ch
    y = block(0, "Модон өнгөлгөө (veneer)", [(v[0], "wood:" + v[1]) for v in WOODS.values()], 1)
    y = block(y, f"Хулсан хавтан {SHEET_H}x{SHEET_W} мм", [(v[0], v[1]) for v in SKINS.values()], n1 + 1)
    d.text((30, y + 28), f"Металл залгаас, {GAP_MIN}-{GAP_MAX} мм", font=font(38, True), fill="#222222")
    tw = (width - 40) // len(TRIMS)
    for i, (name, hx, _) in enumerate(TRIMS.values()):
        x, z = 20 + i * tw, y + head
        c = tuple(int(hx[j:j + 2], 16) for j in (0, 2, 4))
        for k in range(tw - 20):                            # металлын гялбаа
            f = 0.82 + 0.38 * math.exp(-((k / (tw - 20) - 0.35) / 0.14) ** 2)
            d.line((x + 10 + k, z, x + 10 + k, z + 90), fill=tuple(min(255, int(v * f)) for v in c))
        d.text((x + 12, z + 98), name, font=font(22), fill="#333333")
    im.save(path)
    return path
