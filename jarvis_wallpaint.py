"""JARVIS: айлын ханын будаг. Байшин бүрд өөр үндсэн өнгө, унтлагын өрөө, гал тогоо бүрд өөрийнх нь даавуу, тавилгатай зохицсон өнгө.

Өнгө бүр Samhwa-гийн жинхэнэ код, нэр: доорх хүснэгтийг spsamhwa.com/en/color/search хуудаснаас 2026-12-25-нд уншсан (цайвар нь, 950-аас).
Сонголт планд хадгалагдана: plan["products"]["paint"]["color"] үндсэн, plan["paints"] = {"v": хувилбар, "rooms": {"давхар|нэр|дэс": код}}; ганц ханын
өнгө нь "давхар|нэр|дэс|тал" (back, right, front, left) түлхүүрээр, өрөөнийхөөс давуу. Хүснэгт,
дэлгээс (ХӨ-1, ХӨ-1а, ХӨ-1б ...), SketchUp, рендер бүгд эндээс нэг өнгийг авна.
"""
import copy
import math
import random
import re

import jarvis_catalog as CT
import jarvis_harmony as HM
import jarvis_kitchen as KT

_TABLE = (
    'F0EDE9 0500-N Snow White|E1DFDD 1000-N Pure Gray|D4D1CD 1500-N Soothing Gray|C8C6C4 2000-N Ash Gray|F6F0E4 0502-Y Whipping Cream|'
    'E1DCD2 1002-Y Vanilla Gray|D4D2C7 1502-Y Turtledove Gray|C7C3BB 2002-Y Soothing Yellow|F4EDE3 0502-Y50R Powdery White|E5DED7 1002-Y50R Ceramic Fluid|'
    'D4CEC6 1502-Y50R Pebble Gray|C9C2BB 2002-Y50R Sand Beige|F1E9E6 0502-R Pink Essence|E3DBDA 1002-R Silver Satin|D4CDCC 1502-R Cold Stone|'
    'C7BFBE 2002-R Soothing Red|EEEAEC 0502-R50B Lavender Pearl|DFDCDE 1002-R50B Blizzard White|D1CED0 1502-R50B Windstar|C6C3C5 2002-R50B Gentle Gray|'
    'EAEFEF 0502-B Winter White|DBDDE0 1002-B Fog|CBD0D0 1502-B Moon Stone|BEC2C2 2002-B Judge Gray|EAEFEF 0502-B50G Diamond|DADEDC 1002-B50G Gray Shower|'
    'CFD2D0 1502-B50G Gray Wind|C0C4C4 2002-B50G Silver Shiner|E9ECE8 0502-G Clean White|DBDEDA 1002-G Mild Green|CDCFCC 1502-G Paper White|'
    'BFC2BE 2002-G Titan Silver|EEEEE5 0502-G50Y Morning Dew|DFE0D9 1002-G50Y London Fog|D1D2CB 1502-G50Y Dew Mist|C4C4BF 2002-G50Y Harbor Gray|'
    'F7F0DA 0505-Y Lemon Ice|F6EDD2 0507-Y Lemon souffle|E6DCB9 1010-Y Nomadic Ivory|DACEAE 1510-Y Linen|CDC6B5 2005-Y Granite Yellow|'
    'F6EDD7 0505-Y10R Chiffon White|EFE7D6 0804-Y10R Ecru|ECE1C7 0907-Y10R Vanilla Wafer|DCCDAC 1510-Y10R Old Lace|CBC3B0 2005-Y10R Oyster|'
    'F1EADA 0603-Y20R Eggshell White|EEE4D3 0804-Y30R Bone White|E7DBC5 1005-Y20R Buffalo Horn|E0CCAC 1510-Y20R Sherbet|CEBB9E 2010-Y20R Beige Lope|'
    'F3EADC 0603-Y40R Shinny Cream|FCEBD8 0505-Y40R Sahara Cream|EFDDC4 0907-Y30R Baby Cotton|DEC8AB 1510-Y30R Mellow|CDBEAD 2005-Y40R Driftwood|'
    'F3E9E0 0603-Y60R Ivory Soap|ECE0D2 0804-Y50R Warm Light|EDD2B6 1010-Y40R Coconut Milk|E1C3AE 1510-Y50R Coral Beige|ECE0DA 0804-Y70R Irish Linen|'
    'F7E8DB 0505-Y60R Peach Cooler|FDE3CC 0510-Y50R Romantic Morn|E6D7CA 1005-Y60R Dune Cream|CCBEB3 2005-Y60R Mushroom|F1E9E6 0603-Y80R Cream Bubble|'
    'F9E4DC 0507-Y80R Soft Glow|E6D7D0 1005-Y80R Rainy Daylight|E9CEC5 1010-Y80R Rosebud|D9CCC4 1505-Y70R Pink Alabaster|ECDFE0 0804-R10B Rose Tears|'
    'F7E4E2 0507-R Pink Sangria|EDD8D3 0907-Y90R Pink Bliss|D7C9C6 1505-Y90R Soft Mist|DBC1B7 1510-Y80R Pinky Sand|E9E0E3 0804-R30B Sedum Flower|'
    'F8E0DF 0510-R10B Ceramic Pink|E4D7D7 1005-R10B Fog Mist|E2CCC9 1010-R Milk Foam Pink|CABEBE 2005-R10B Mystic Rose Gray|EDE6E9 0603-R40B Bubble|'
    'F1DEE4 0510-R30B Power Pink|E3DADE 1005-R40B First Light|D7C1C6 1510-R20B Cradle Pink|ECE7EB 0505-R50B White Lilac|EFE2E8 0510-R40B Soft Whisper|'
    'E1DBE3 0907-R50B Misty Violet|D1C2CB 1510-R40B Pale Thistle|C7BFC4 2005-R40B Soft Ballad|DBD9DF 1005-R60B Light Perfume|DBDDE5 0907-R70B Light Showers|'
    'D6D3DD 1010-R60B Lavender Ice|CAC8D3 1510-R60B Cold Light|E0E3E5 0804-R90B Clean Vapor|DBE4ED 0510-R80B Polar Ice|CEDCEC 0515-R80B Goddess|'
    'BFC8D2 1510-R80B Hampshire Gray|E6E8EB 0603-R80B Paper Blue|E5E8ED 0505-R80B Morning Mist|D6DEE1 1005-B Ocean Air|B7CACD 1510-B20G Champagne Blue|'
    'EBEFE7 0505-G10Y Rain Shimmer|E1EEE8 0507-B80G Glimmer|DAECEB 0510-B50G Fairy Tear|BBDBD1 1015-B80G Aqua Pura|B9CEC6 1510-B80G Green Haze|'
    'E7EDE2 0505-G20Y Aloe Gel|E0E4DC 0804-G20Y Spearmint|DAE2D5 0907-G20Y Jade Glow|C2D0BD 1510-G20Y Aegea Pearl|EBECE2 0603-G40Y Palm Oyster|'
    'F1F2E0 0505-G50Y Apple Puree|EBF1D5 0510-G40Y Limeade|C8CFB8 1510-G40Y Venetian Green|C0C2AD 2010-G50Y Mung Bean Paste|F1F2E0 0505-G60Y Raddish Root|'
    'EAEDD1 0510-G60Y Pear Juice|E6E6D9 0804-G60Y Foam Bubble|D6D2B4 1510-G80Y Little Sprout|C9C7B4 2005-G80Y Desert Sage|F1EEDB 0505-G80Y Cauliflower|'
    'F1EFCC 0510-G80Y Lily Shimmer|E4E3D4 1005-G70Y Ceramic Glaze|E2DEBD 1010-G80Y Vegetable Oil|D5CFAF 1510-G90Y Pear Puree|EEEBDE 0603-G80Y Sour Cream|'
    'EAE5D5 0804-G90Y Spring Onion|E8E3C8 0907-G90Y Banana Mousse|D6D1BF 1505-G90Y Gray Yeast|C8C1A0 2010-G90Y Celery Salt|D7D1BE 1505-Y Burlap|'
    'CBC0A2 2010-Y Beige Bamboo|E8D8B5 1010-Y10R Desert Lily|D9D1BE 1505-Y10R Warm Porcelain|DBD0BE 1505-Y20R Eraser|CCC2B2 2005-Y20R Light Elm|'
    'DCCFBE 1505-Y30R Soft Feather|CEC2B2 2005-Y30R Lightening Gray|E8DBC9 1005-Y40R Latte Cream|DACCBF 1505-Y50R Tusk|D5B8A4 2010-Y50R Nude|'
    'E6D7C8 1005-Y50R Vanilla Icecream|CBBFB1 2005-Y50R Feather Gray|E7D7CE 1005-Y70R Sandy Lane|DCC1B3 1510-Y70R Bubble Tea|D7C9C4 1505-Y80R Fresco|'
    'E5D7D2 1005-Y90R Rose Line|EBD1CB 1010-Y90R Rose Mine|E1D4D3 1005-R Thin Pink|D9C1BE 1510-R Pale Berry|D8C1C2 1510-R10B Cottage Garden|'
    'E0D4D6 1005-R20B Siesta Sands|C7BBBD 2005-R20B Rose Gray|E2D7DB 1005-R30B Tiara|DED8DD 1005-R50B Silver Bell|C1BDC3 2005-R50B Glamour Gray|'
    'D6DAE0 1005-R80B Snow Ballet|BEC1C5 2005-R80B Drizzle|D5DBDF 1005-R90B Winter Scape|BBC2C7 2005-R90B Cloudy Blue|C7D8DB 1010-B10G Coastal Mist|'
    'DDEBED 0507-B20G Watery Pure|CFD9DA 1005-B20G Glass Blue|B9C3C3 2005-B20G Dove Gray|B9CECC 1510-B50G Silk Whisper|C7DCD8 1010-B70G Aqua Breeze|'
    'E8F0EB 0505-B80G Arctic Ice|D4DFDC 1005-B80G Heaven Scent|BAC3C0 2005-B80G Cloudy Green|D8EDE3 0510-B90G Aqua Bay|CADFD5 1010-B90G Ice Cavern|'
    'D8DFD6 1005-G10Y Mint Fizz|BCC3BA 2005-G10Y Seahawk|D9DFD4 1005-G20Y Green Glacier|BFC6BD 2005-G20Y Windy Coast|D9DFD2 1005-G30Y Northern Mist|'
    'D4DDC6 1010-G30Y Light Pistachio|DDDECC 1005-G50Y Green Vapor|C0C2B5 2005-G50Y Peace Green|DFE1D1 1005-G60Y Palm Breeze|'
    'CED1B5 1510-G60Y Stockholm Breeze|C5C4B7 2005-G60Y Winter Plain|DFDEC1 1010-G70Y Spring Celery|C3C2A6 2010-G70Y Cozy Green|'
    'E2E0CF 1005-G80Y November Mist|D4D2C1 1505-G80Y Barefoot Gray|C8C4A6 2010-G80Y Nature Whisper|E3E0CB 1005-G90Y Mother Breath|'
    'CBC6B6 2005-G90Y Thames Side|F2E8C4 0510-Y Scotch Butter|E3D8C6 1005-Y30R Cozy Cotton|E1C7AD 1510-Y40R Milk Tea|F0D1BA 1010-Y50R Mild Cream|'
    'EBCEBD 1010-Y60R Peach Candle|DEC4B2 1510-Y60R Organic Cotton|EED8CD 0907-Y70R Light Peach|F5E5DC 0505-Y70R Irish Lace|'
    'EDCEBD 1010-Y70R Light Peach Beige|EEC5BA 1015-Y80R Sand Art|D7BEB8 1510-Y90R Spice Beige|E9C3C0 1015-R Vintage Pink|E5C4C6 1015-R10B Marry Me|'
    'DFD0D9 1010-R40B Pink Light|DABFD1 1020-R40B Pink Peony|D2CCDF 1015-R60B Spring Iris|C3BED3 1515-R60B Pale Manchurian|CFD1DC 1010-R70B Airland Blue|'
    'C4D7EC 0520-R80B Silk Blue|B7C9DC 1020-R80B Wedgewood Blue|DAE8F0 0510-R90B Ice Blue|BDC8D2 1510-R90B Winter Sky|C8E2EB 0515-B Powder Blue|'
    'ADCFDC 1020-B Melt Water|D2E6EB 0510-B10G Spring Rain|A2CED8 1020-B10G Aqua Blue|D1E7E7 0510-B30G Ionic Sky|C5DCDD 1010-B30G Lakeside|'
    'D5DFDD 1005-B50G Ice Cube|B8D8D6 1015-B50G Aqua Pure|A8D5D2 1020-B50G Spa|D7DFD8 1005-G Garden Light|C9DCCE 1010-G Pastel Jade|'
    'BED1C3 1510-G Rainforest Dew|CCDBCA 1010-G10Y Spring Hill|E3EFDC 0510-G20Y Ice Green|D0DECB 1010-G20Y Calming Aloe|DBDED2 1005-G40Y Healing Mist|'
    'C3CDAD 1515-G40Y Pavilion Green|E9EDD4 0510-G50Y Fizzy Cider|F2F3CE 0510-G70Y Apple Soda|F1EFD5 0507-G80Y Lemon Pudding|'
    'E4DDBB 1010-G90Y Soothing Cream|F7EDD4 0505-Y20R Fresh Cream|FAECD0 0507-Y20R Lightening White|FBE4C5 0510-Y30R Twinkle|'
    'F7E5CE 0507-Y40R White Cream Yellow|F7E5D4 0505-Y50R Tangelo Cream|F9E4D4 0507-Y60R Peach Sherbet|FADFD7 0510-Y90R Himalayan Salt|'
    'F8D4D1 0515-R Creamy Berry|F4DDE0 0510-R20B Candy Mix|F5CDD5 0520-R20B Pastel Pink|E5D2D8 1010-R30B Sweet Sugar|E2BCCA 1020-R30B Rosebud Pink|'
    'EFDAE9 0515-R40B Hyacinth Pink|EBCFE2 0520-R40B Pink Candle|E1CFE5 0520-R50B Pretty Purple|D3C1D7 1020-R50B Violet Petal|'
    'D6D2E8 0520-R60B Lavender Dust|CCC6DF 1020-R60B Frost Violet|CCD5EC 0520-R70B Misty Lavender|BDC7E0 1020-R70B Lavender Star|'
    'CDD5DF 1010-R80B Pale Candy Blue|C3D1E0 1015-R80B Baby Blue|CADDEC 0515-R90B Blue Paper|B2CEE0 1020-R90B Mist Blue|D2E3EA 0510-B Snowdrop|'
    'BBDDEB 0520-B Clear Day|C3E3E7 0515-B20G Fresh Water|B5D5D9 1015-B20G Lissom Blue|B3E0E3 0520-B30G Timid Sky|B4E0E1 0520-B40G Ice Teal|'
    'C8E9E7 0515-B50G Soft Sky|B7E6E1 0520-B60G Intricate Aqua|D7EDE7 0510-B70G Spring Crystal|DDF0E0 0510-G Mint Hint|E0EFDE 0510-G10Y Green Shimmer|'
    'D7EBD0 0515-G20Y Jade Gleam|E5EED6 0510-G30Y Melon Ice|D6DDC4 1010-G40Y Green Veil|F0EEDD 0505-G70Y Sparkling Bubble|F9F3DF 0505-G90Y Lemon Tint White|'
    'F5EECC 0510-G90Y Banana Milk'
)
PAINTS = {f"SH S {r.split(' ', 2)[1]} {r.split(' ', 2)[2]}": r[:6] for r in _TABLE.split("|")}      # "SH S 1005-G Garden Light": өнгө
_BY_NCS = {re.search(r"S (\d{4}-\S+)", k).group(1): k for k in PAINTS}
_LAB = {k: (L, C * math.cos(math.radians(h)), C * math.sin(math.radians(h))) for k, v in PAINTS.items() for L, C, h in [HM.lch(v)]}
LETTERS = "абвгдежзиклмнпрст"
SIDES = ("back", "right", "front", "left")
OWN = ("bedroom", "manager", "kitchen")                       # өөрийн өнгөтэй өрөө; бусад нь (зочны өрөө, танхим, коридор, угаалгын өрөө) байшингийн үндсэн өнгө
MAX = 5                                                       # нэг байшинд үндсэнээс гадна хамгийн олон өнгө


def full(code):
    """"SH S 1005-G", "S 1005-G" → "SH S 1005-G Garden Light". Энэ хүснэгтэд байхгүй бол хэвээр."""
    m = re.search(r"\bS? ?(\d{4}-[A-Z]\w*)", code or "")
    return _BY_NCS.get(m.group(1), code) if m else code


def hex_of(code):
    """Будгийн кодын жинхэнэ өнгө "RRGGBB", танихгүй бол None."""
    return PAINTS.get(full(code))


def _loud(k):
    """Өөрөө сонгоход авахгүй: чихэрлэг ягаан, том хананд хурц өнгө."""
    _, C, h = HM.lch(PAINTS[k])
    return C > 0.034 or C > 0.005 and (h < 44 or h > 318)


def near(L, C, h, skip=(), space=0.0, loud=True):
    """Зорилтот өнгөнд (OKLCH) хамгийн ойр будаг. skip: аль хэдийн хэрэглэсэн, тэдгээрээс space-ээс ойрыг авахгүй. loud=False: ягаан, хурцыг алгасна."""
    p = (L, C * math.cos(math.radians(h)), C * math.sin(math.radians(h)))
    ok = [k for k in PAINTS if (loud or not _loud(k)) and all(math.dist(_LAB[k], _LAB[s]) > space for s in skip if s in _LAB)] or list(PAINTS)
    return min(ok, key=lambda k: (math.dist(_LAB[k], p), k))


# ---------- Планаас унших ----------
def keys(plan, li):
    """Нэг давхрын өрөө бүрийн түлхүүр, дарааллаар нь: "0|Унтлагын өрөө|1"."""
    n, out = {}, []
    for r in plan["levels"][li]["rooms"]:
        n[r["name"]] = n.get(r["name"], 0) + 1
        out.append(f"{li}|{r['name']}|{n[r['name']]}")
    return out


def clean(p):
    rooms = p.get("rooms") if isinstance(p, dict) else None
    if not isinstance(rooms, dict):
        return {}
    v = p.get("v")
    return {"v": v if isinstance(v, int) and 0 <= v < 1000 else 0, "rooms": {str(k)[:80]: full(c) for k, c in rooms.items() if full(c) in PAINTS}}


def main_color(plan):
    return ((CT.clean(plan.get("products")).get("paint") or {}).get("color") or "")


def rooms(plan):
    """({(давхар, өрөөний дэс): "ХӨ-1а", (давхар, дэс, тал): ...}, {"ХӨ-1а": будгийн код}). Үндсэн өнгөтэй өрөө орохгүй; будгийн бараагүй зурагт хоосон."""
    p, main = clean(plan.get("paints")).get("rooms") or {}, main_color(plan)
    tags, colors = {}, {}
    if not main or plan.get("purpose") not in HM.HOME:
        return tags, colors
    by = {full(main): "ХӨ-1"}
    for li in range(len(plan["levels"])):
        for idx, k in enumerate(keys(plan, li)):
            for at, c in [((li, idx), p.get(k))] + [((li, idx, s), p.get(f"{k}|{s}")) for s in SIDES]:
                if c and c not in by and len(colors) < len(LETTERS):
                    by[c] = "ХӨ-1" + LETTERS[len(colors)]
                    colors[by[c]] = c
                if c in by and (by[c] != "ХӨ-1" or len(at) == 3):
                    tags[at] = by[c]
    return tags, colors


def tag(tags, li, idx, side):
    """Нэг ханын будгийн тэмдэглэгээ: ганц ханынх, үгүй бол өрөөнийх, үгүй бол үндсэн."""
    return tags.get((li, idx, side)) or tags.get((li, idx), "ХӨ-1")


def wall(plan, li, idx, side):
    """Нэг ханын будаг: ("ХӨ-1а", "SH S 1005-G Garden Light")."""
    tags, colors = rooms(plan)
    t = tag(tags, li, idx, side)
    return t, colors.get(t) or main_color(plan)


def labels(plan):
    """{"ХӨ-1а": "Эмульс Samhwa 18л /дотор/, SH S 1005-G Garden Light"}"""
    r = CT.clean(plan.get("products")).get("paint")
    own = lambda c: c if r["brand"] in ("Samhwa", "") else CT.color_code(c) or c       # өөр брэндийн будагт NCS кодоор нь найруулна
    return {k: CT.label("paint", dict(r, color=own(c))) for k, c in rooms(plan)[1].items()} if r else {}


def text(plan):
    """Хэрэглэгчид: ["ХӨ-1 SH S ... (үндсэн)", "ХӨ-1а SH S ... (Гал тогоо)"]"""
    tags, colors = rooms(plan)
    if not colors:
        return []
    many = len(plan["levels"]) > 1
    call = lambda li, i: plan["levels"][li]["rooms"][i]["name"] + (f" ({li + 1} давхар)" if many else "")
    names = lambda t: ", ".join(dict.fromkeys(call(li, i) + (" (нэг хана)" if side else "") for (li, i, *side), q in tags.items() if q == t))
    rest = list(dict.fromkeys(r["name"] for li, lv in enumerate(plan["levels"]) for i, r in enumerate(lv["rooms"]) if (li, i) not in tags and "шат" not in r["name"].lower()))
    return [f"ХӨ-1 {main_color(plan)}: {', '.join(rest[:4]) or 'үндсэн хана'}" + (" зэрэг" if len(rest) > 4 else "")] + [f"{t} {c}: {names(t)}" for t, c in colors.items()]


# ---------- Сонгох ----------
def _zone(plan, r):
    import jarvis_elev as EL
    import jarvis_finish as FN
    kind = EL._kind(r["name"])
    z = FN.zone(plan, kind, r["name"])
    return ("kitchen" if re.search(r"гал.?тогоо", r["name"].lower()) else "dining") if z == "kitchen" else z


def pick_main(style, seed, v=0, kit=None):
    """Байшингийн үндсэн цайвар өнгө: хэв маягийн тодтой ойр, гал тогооны аястай зөрөхгүй. Бараан хэв маягт None."""
    L0, _, h0 = HM.lch(CT.STYLE.get(style, CT.STYLE["scandinavian"])[1][1:])
    if L0 < 0.8:
        return None
    rnd, rows = random.Random(seed), []
    temp = (kit or {}).get("temp")
    for k, hx in PAINTS.items():
        L, C, h = HM.lch(hx)
        if not (abs(L - L0) < 0.055 and (C < 0.031 and 55 <= h <= 125 or C < 0.012 and 125 < h < 250)):          # ягаан, цэнхэр нь үндсэн хананд биш
            continue
        s = 1 - abs(L - L0) * 4 - (0.35 if temp == "cool" and C > 0.02 else 0.0) - (0.25 if temp == "warm" and C < 0.008 else 0.0)
        if "Ivory Soap" not in k:                             # өмнөх хувилбаруудад бүх байшинд ордог байсан; нэрлэвэл авна
            rows.append((s + rnd.uniform(0, 0.5), k))
    rows = [k for _, k in sorted(rows, reverse=True)][:16]
    return rows[v % len(rows)] if rows else None


def choose(plan, style, only=None, v=0, keep_main=False):
    """Планд будгийн өнгөнүүдийг сонгож бичнэ (paint бараатай айлын планд). only: зөвхөн эдгээр төрлийн өрөө. v: "өөр" гэх бүрт нэмэгдэнэ.
    Өрөөний өнгө нь рендерт гарах даавууных нь өнгөний цайвар хувилбар: хана, ор, хөшиг хоорондоо зохицно."""
    import jarvis_render3d as R3
    if not CT.clean(plan.get("products")).get("paint") or plan.get("purpose") not in HM.HOME:
        return plan
    pal = R3.PALETTE.get(style, R3.PALETTE["scandinavian"])
    kit, anchor, get = HM.base(pal, plan)
    sd = KT.seed(plan)
    main = None if only or keep_main else pick_main(style, sd + 7, v, kit) or (pick_main("scandinavian", sd + 7, v, kit) if v else None)      # бараан хэв маягт зөвхөн "өөр болго" гэвэл цайруулна
    if main:
        plan["products"] = {**plan["products"], "paint": dict(plan["products"]["paint"], color=main)}
    main = full(main_color(plan))
    if main not in PAINTS and not v:                      # бараан хэв маяг: өөрөө сонгоход бүх өрөө нэг өнгө
        return plan
    pal = R3.shop(plan, pal)[0]
    was = clean(plan.get("paints")).get("rooms") or {}
    got = dict(was) if only else {}
    for li, lv in enumerate(plan["levels"]):
        for idx, (k, r) in enumerate(zip(keys(plan, li), lv["rooms"])):
            z = _zone(plan, r)
            w = get(z)
            if only and z not in only or z not in HM.TEXTILE:
                continue
            for q in (k, *(f"{k}|{s}" for s in SIDES)):
                got.pop(q, None)
            named = z in only if only else False
            if z not in OWN and not (named or w.get("temp") or w.get("wall")):
                continue
            used = [main, *got.values()] + ([was[k]] if v and k in was else [])       # "өөр болго": одоогийнхыг дахин санал болгохгүй
            if w.get("wall"):
                got[k] = near(*HM.lch(w["wall"]))
                continue
            if len(set(got.values())) >= MAX:
                got[k] = sorted(set(got.values()))[idx % MAX]
                continue
            rnd = random.Random(sd + 101 * idx + 977 * li + 31 * v)
            tx = HM.textiles(pal, w.get("temp"), sd + 101 * idx, anchor, w.get("v", 0), w)
            if z == "kitchen":                            # тавилга нь гол дүр: хана тавилгын өнгөний маш цайвар, зөөлөн хувилбар
                _, c, h = HM.lch(kit["front"] if HM.lch(kit["front"])[1] > 0.02 else kit["wood"])
                L, C, hs = rnd.uniform(0.885, 0.925), 0.013, [h, HM.lch(kit["wood"])[2], h + 25, h - 25]
            else:
                h, a = HM.lch(tx["fabric"])[2], HM.lch(tx["accent"])[2]
                L, C = rnd.uniform(0.855, 0.885) if r["w"] * r["d"] > 11 else rnd.uniform(0.88, 0.905), 0.023
                near_h = [x for x in (a, h + 24, h - 24) if not w.get("temp") or (x % 360 < 120 or x % 360 > 340) == (w["temp"] == "warm")]
                hs = [h, *near_h]
            h = hs[v % len(hs)] % 360
            if w.get("temp") == "warm":                   # дулаан: элсэрхэгээс шаргал хүртэл, ногоон руу орохгүй
                h = min(92, max(58, h if h < 200 else 58))
            if h < 42 or h > 325:                         # ханан дээр цайвар ягаан нь чихэрлэг харагдана: элсэрхэг болгож зөөлрүүлнэ
                h, C = 58, min(C, 0.021)
            elif h > 262:
                C = min(C, 0.013)
            got[k] = near(L, C, h, used, 0.017, loud=False)
    plan["paints"] = {"v": v, "rooms": got}
    return plan


# ---------- Хүсэлт ----------
PAINT = ["будаг", "будгийн", "будгийг", "budag", "budgiin", "budgiig", "budgiiin", "эмульс", "emuls", "ivory soap"]
WALL = ["хана!", "ханын", "ханыг", "ханаа", "ханануу", "hana!", "haniin", "haniig", "hanaa", "hananuu", "hanyn", "hanaig", "hanag", "hanan ", "ханан ", "hananii", "hanani"]
COLOR = [*HM.COLOR, "ongonii", "ungunii", "өнгөний", "зохиц", "zohits", "zohic", "zohis"]
VERB = ["болго", "bolgo", "bolog", "боломж", "bolomj", "болох", "boloh", "гарга", "garga", "соль", "soli", "хий", "hii", "санал", "sanal", "сонго", "songo", "өөрчил", "uurchil", "oorchil"]
NOT = ["гадна", "gadna", "фасад", "fasad", "дээвэр", "deever", "шал!", "shal!", "тааз", "taaz", "хаалга", "haalga", "тавилга", "tavilga", "хавтан", "havtan", "чулуу", "chuluu", "гантиг", "gantig",
       "модон", "modon", "рейк", "reik", "плита", "plita", "сайт", "sait", "зураг оруул"]


def request(c, has):
    """{"rooms": [төрөл], "color": бүлэг|"", "code": NCS|"", "temp": ..|None} эсвэл None. "budgiin ongiig oor bolgo", "untlagiin oroonii haniig nogoon bolgo"."""
    if not has(PAINT + WALL) or has(NOT) or not has(VERB) or re.search(r"\d\s*[*xх]\s*\d", c) or CT.link_in(c):
        return None
    color = next((k for k, (words, _) in CT.COLORS.items() if k in CT.PAINT_GOAL and has(words)), "")
    where = [z for z, words in HM.ROOM_WORDS.items() if has(words)]
    code = CT.color_code(c)
    temp = "warm" if has(HM.WARM) else "cool" if has(HM.COOL) else None
    if code and not where:                                # бүх байшинд нэг код: барааны хүсэлт (jarvis_catalog) сайтаас нь шалгаж тавина
        return None
    if color or code or temp or (has(HM.OTHER) and has(COLOR)):
        return {"rooms": where or ["all"], "color": color, "code": code, "temp": temp}
    return None


def apply(plan, want, style):
    """Хүсэлтийг планд оруулна. Өрөө нь олдоогүй бол хоосон, үгүй бол өөрчлөгдсөн өрөөний нэрс."""
    all_ = "all" in want["rooms"]
    hit = [(li, i, k, r) for li, lv in enumerate(plan["levels"]) for i, (k, r) in enumerate(zip(keys(plan, li), lv["rooms"])) if all_ or _zone(plan, r) in want["rooms"]]
    if not hit:
        return []
    old = clean(plan.get("paints"))
    v = old.get("v", 0) + 1
    if want["color"] or want["code"]:
        goal = CT.PAINT_GOAL.get(want["color"], "#EEEEEE")
        L, C, h = HM.lch(goal[1:])
        c = full(want["code"]) if want["code"] else near(max(L, 0.83), min(C, 0.045), h)
        if all_:
            plan["products"] = {**plan["products"], "paint": dict(plan["products"]["paint"], color=c)}
            plan["paints"] = {"v": v, "rooms": {}}
        elif c in PAINTS:
            plan["paints"] = {"v": v, "rooms": {**(old.get("rooms") or {}), **{k: c for _, _, k, _ in hit}}}
            for _, _, k, _ in hit:
                for s in SIDES:
                    plan["paints"]["rooms"].pop(f"{k}|{s}", None)
        else:
            return []
    elif want["temp"]:
        plan["tones"] = HM.merge(plan.get("tones"), {"all" if all_ else z: {"temp": want["temp"]} for z in want["rooms"]})
        choose(plan, style, None if all_ else want["rooms"], v)
    else:
        choose(plan, style, None if all_ else want["rooms"], v)
        plan["paints"]["v"] = v
    return list(dict.fromkeys(r["name"] for *_, r in hit if "шат" not in r["name"].lower()))


def suggest(plan, li, idx, side, style):
    """Нэг ханад одоогийнхоос нь өөр, өрөөтэйгөө зохицох жинхэнэ код. Дахин дуудахад дараагийнх нь."""
    k, r, now = keys(plan, li)[idx], plan["levels"][li]["rooms"][idx], full(wall(plan, li, idx, side)[1])
    z, v = _zone(plan, r), clean(plan.get("paints")).get("v", 0)
    for n in range(1, 13):
        if z in HM.TEXTILE:
            c = choose(copy.deepcopy(plan), style, [z], v + n)["paints"]["rooms"].get(k) if now in PAINTS else None
        else:
            c = pick_main(style, KT.seed(plan) + 13 * idx, v + n)
        if c and c != now:
            return c
    L, C, h = HM.lch(PAINTS.get(now, "EEEEEE"))
    return near(max(L - 0.05, 0.84), max(C, 0.015), h + 40, [now], 0.02, loud=False)


def repaint(plan, li, idx, side, style, code=None):
    """Ганц ханыг будна (code өгөөгүй бол suggest) → ("ХӨ-1б", код). Танихгүй код бол None, план хэвээр."""
    c = full(code) if code else suggest(plan, li, idx, side, style)
    if c not in PAINTS:
        return None
    p = clean(plan.get("paints"))
    plan["paints"] = {"v": p.get("v", 0) + 1, "rooms": {**(p.get("rooms") or {}), f"{keys(plan, li)[idx]}|{side}": c}}
    return wall(plan, li, idx, side)


# ---------- SketchUp ----------
def su_material(code):
    return f"JARVIS будаг {CT.color_code(code) or code} {code.split(' ', 3)[-1]}".strip()


def su_paint(plan, base):
    """SketchUp-ийн Ruby мөрүүд: будсан ханын дотор гадаргуу дээр 4 мм нимгэн будгийн давхарга, хаалга цонхны нүхтэй."""
    import jarvis_elev as EL
    import jarvis_light as LT
    import jarvis_plan
    import jarvis_su3d as SU
    import jarvis_wallpaper as PP
    colors, papers = rooms(plan)[1], PP.rooms(plan)[1]
    if not colors and not papers:
        return []
    colors = {"ХӨ-1": main_color(plan), **colors} if hex_of(main_color(plan)) else colors       # гадна ханын дотор тал ч будгийнхаа өнгөтэй
    rgb = lambda h: [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    out = [f"paint{i} = JarvisSU.mat(model, {SU._q(su_material(c))}, {rgb(hex_of(c))})" for i, c in enumerate(colors.values())]
    out += [PP.su_material(v, f"paint{len(colors) + i}") for i, v in enumerate(papers.values())]
    colors = {**colors, **papers}
    out.append("pg = ents.add_group\npg.name = 'Өрөөний будаг'\npg = pg.entities")
    top = min(plan["storey"] - 0.2, EL.ceiling_z(plan) / 1000)
    sill, dh = EL.SILL / 1000, (plan.get("door_h") or 2.1)
    for t in EL.collect(plan, LT.furniture_fn(plan)):
        code = t["paint"]
        if code not in colors or t.get("mat") or t["wall"]["glass"]:
            continue
        z, L = base + t["level"] * plan["storey"], t["wall"]["L"] / 1000
        holes = [(a / 1000, b / 1000, *((0.0, 9.0) if k == "pass" else (0.0, dh) if k in jarvis_plan.DOORS else (sill, sill + 1.5))) for k, a, b in t["wall"]["open"] if k != "window" or not t["wall"]["win"].get((a, b))]
        holes += [((a + u) / 1000, (a + v) / 1000, s["sill"] / 1000, (s["sill"] + h) / 1000) for (a, _), s in t["wall"]["win"].items() if s for u, v, h in s["geom"]["cuts"]]
        for a, b, p, q in SU._free(0.0, L, EL.TILE_Z / 1000 if t["wet"] else 0.0, top, holes):
            (x0, y0), (x1, y1) = EL.world(t["rect"], t["side"], a * 1000, 0), EL.world(t["rect"], t["side"], b * 1000, 4)
            x0, x1, y0, y1 = min(x0, x1) / 1000, max(x0, x1) / 1000, min(y0, y1) / 1000, max(y0, y1) / 1000
            out.append(f"JarvisSU.box(pg, {x0:.3f}, {y0:.3f}, {z + p:.3f}, {x1 - x0:.3f}, {y1 - y0:.3f}, {q - p:.3f}, paint{list(colors).index(code)})")
    return out
