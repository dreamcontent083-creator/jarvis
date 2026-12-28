"""JARVIS: метал (сэндвич) хавтангийн зураг. 4 талын хавтангийн хуваалт, дээврийн хавтан, огтлол, бэхэлгээний дэталь, зүсэлтийн карт, тоо ба м².

"24x12x6 aguulahiin sendvich havtangiin zurag zur, 2 haalga 4x4, 6 tsonh 3x1" эсвэл зурсан планаас "metal havtangiin zurag gargaa".
Хавтан бүр жинхэнэ хэсэг: нүх, налуу ирмэгээр зүсэгдсэн хэлбэрийг нь тооцож, ижлийг нь нэг маркт нэгтгэнэ. Марк, тоо, м², жин, захиалгын урт
бүгд зурсан хэсгүүдээс л гарна. Даац, салхи, цасны тооцоо ХИЙХГҮЙ: зузаан, баганын алхам, шургийн тоог инженер батална.

Координат мм. x: 0..L, y: 0..B нь хавтангийн ДОТОР гадаргуу (урд, ар хана булангаа бүрхэнэ), z: ±0.000 = шал = цоколийн дээд ирмэг.
u нь тухайн талыг гаднаас харсан хэвтээ координат (jarvis_facade-тэй адил).

Хэмжээсийн эх сурвалж (үйлдвэрлэгчийн каталог): ажлын өргөн 1000/1190, урт 2000-14000, хананд хавтан бүрт эгнээ тутам 3 шураг, төгсгөлийн завсар
20 мм, цоколийн завсар ≥10 мм, дээврийн налуу ≥5° (уртаараа залгаатай бол ≥8°), залгаасын давхцал 300 мм, жин 105 кг/м³ хөвөнгөөр: Металл Профиль ТСП;
λ 0.041: ПрофХолод; нурууны завсар 40 мм: Europanels PolDeck TD.
"""
import math
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_facade as F
import jarvis_form as FM

HEALTH = [
    ("draw", "Метал хавтан, агуулах", "24x12x6 aguulahiin sendvich havtangiin zurag zur, 2 haalga 4x4, 6 tsonh 3x1", {"sheets": 7}),
    ("draw", "Метал хавтан, босоо угсралт", "metal havtangiin zurag zur 30x15x7 bosoo, 100 mm, havtangiin 1190 urgun", {"sheets": 7}),
    ("draw", "Метал хавтан, зурсан планаас", "ene barilgiin sendvich havtangiin zurag gargaa", {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "sheets": 6}),
]

SIDES = F.ORDER
THICK = (50, 60, 80, 100, 120, 150, 170, 180, 200, 250, 300)
WIDTHS = (1000, 1150, 1160, 1190, 1200)
CORES = {  # нэр, үгс, нягт кг/м³, λ Вт/(м·К), шатамхай
    "mw": ("эрдэс хөвөн", ["эрдэс", "erdes", "хөвөн", "hovon", "huvun", "hoovon", "rockwool", "минват", "minvat", "базальт", "bazalt"], 105, 0.041, False),
    "pir": ("PIR хөөс", ["pir!", "пир!", "pur!", "ppu!", "ппу!", "пур!", "полиуретан", "poliuretan"], 40, 0.024, True),
    "eps": ("EPS хөөсөнцөр", ["eps!", "хөөсөнцөр", "hoosontsor", "huusuntsur", "пенопласт", "penoplast", "пенополистирол"], 18, 0.040, True),
}
SKIN = {"wall": 8.28, "roof": 10.01}      # 2 талын 0.5 мм ган хуудасны жин, кг/м² (каталогийн жингээс утеплительгүй хэсэг)
GAP, FOOT, LAP, SAW = 20.0, 10.0, 300.0, 5.0
MIN_LEN, ROOF_W = 2000.0, 1000.0
GIRT = 1500.0            # хөндлөвч, дам нурууны БҮДҮҮВЧ алхам
THIN = 200.0             # үүнээс нарийн зүсэм тээвэр, угсралтад хугардаг: анхааруулна
SCALES = (50, 75, 100, 150, 200, 250, 300, 400, 500)
ENGINEER = "Даац, салхи, цасны ачаалал, хавтангийн зузаан, тулгуурын алхам, шургийн тоог инженер тооцоолж батална. JARVIS тооцоо хийгээгүй."

LAYERS = {
    "M-PANL": (7, 30, "Continuous", "Сэндвич хавтан"), "M-CORE": (8, 9, "Continuous", "Хавтангийн дүүргэгч"),
    "M-RIBS": (8, 9, "Continuous", "Дээврийн хавтангийн долгио"), "M-MARK": (5, 18, "Continuous", "Хавтангийн марк"),
    "M-OPNG": (4, 35, "Continuous", "Хавтангийн зураг: цонх, хаалга"), "M-TRIM": (30, 35, "Continuous", "Метал тууз, хүрээлэл"),
    "M-STEL": (5, 35, "Continuous", "Метал хийц (бүдүүвч)"), "M-FAST": (1, 25, "Continuous", "Шураг, бэхэлгээ"), "M-SEAL": (6, 25, "Continuous", "Битүүмжлэл, чигжээс"),
}
COLORS = {"M-CORE": (150, 150, 150), "M-RIBS": (170, 170, 170), "M-MARK": (0, 70, 190), "M-OPNG": (0, 120, 200), "M-TRIM": (215, 105, 0), "M-STEL": (40, 70, 160),
          "M-FAST": (200, 30, 30), "M-SEAL": (170, 40, 170)}


# ---------- Хүсэлт ----------
SAND = ["сэндвич", "sendvich", "sendwich", "sandwich", "sandvich", "sendvic", "сендвич", "метал", "metal", "төмөр", "tomor", "tumur"]
PANEL = ["хавтан", "havtan", "hawtan", "khavtan", "havtn", "панел", "panel"]
TASK = ["зур", "zur", "гарга", "garga", "хуваалт", "huvaalt", "хийж", "hiij", "хийгээд", "hiigeed", "hii!", "хий!", "тооцоо", "tootsoo", "хэдэн", "heden", "draw", "өг!", "ug!", "ugooch"]
EDIT = ["болго", "bolgo", "болгоод", "өөрчил", "oorchil", "uurchil", "соль", "soli", "нэм", "nem", "хас!", "has!", "хасаад", "hasaad"]
OTHER = ["blender", "блендер", "sketchup", "скетчап", "рендер", "render", "word!", "excel", "photoshop", "google", "үнэ!", "une!", "үнэтэй", "unetei", "хай!", "hai!", "dream"]
CABINET = ["арьсан", "arisan", "даавуу", "daavuu", "зөөлөн", "zoolon", "гал тогоо", "gal togoo", "тавилг", "tavilg", "шүүгээ", "shuugee", "нүүр", "nuur!", "nuuriin", "ханын хавтан", "hanin havtan", "hanii havtan", "шал!", "shal!", "дэлгээс", "delgees"]
PLAIN = ["байшин", "baishin", "оффис", "offis", "ofis", "office", "өрөө", "oroo", "uruu", "план!", "plan!", "interior", "интерьер", "дэлгүүр", "delguur", "кофе", "kofe", "ресторан", "restoran", "бар!", "bar!"]
SHEET = ["хавтангийн", "havtangiin", "havtangin", "hawtangiin", "hawtangin", "khavtangiin", "панелийн", "paneliin", "panelin", "хуваалт", "huvaalt"]
ROOFW = ["дээвэр", "дээвр", "deever", "deevr", "devr", "дээвэрт"]
DOORW, WINW = ["хаалга", "haalga", "haalg", "ворот", "vorot"], ["цонх", "tsonh", "conh", "tsonkh"]
SIDEW = [("back", ["ар!", "ar!", "арын", "ariin", "ард", "ard!", "хойд", "hoid", "hoit"]), ("left", ["зүүн", "zuun", "zvvn"]), ("right", ["баруун", "baruun"]), ("sides", ["хажуу", "hajuu"]),
         ("front", ["урд", "urd", "өмнө", "omno", "umnu", "нүүрэн", "nuuren"])]
NUM = r"(\d+(?:[.,]\d+)?)"


def _n(s):
    return float(str(s).replace(",", "."))


def _mm(v, top=60):
    """Метр эсвэл мм-ээр хэлсэн урт → мм. top: үүнээс бага тоог метр гэж үзнэ."""
    v = _n(v)
    return v * 1000 if v < top else v


def _tidy(text):
    t = text.lower().replace("×", "x").replace("*", "x")
    return re.sub(r"(?<=\d)\s*(?:м|m)?\s*[xх]\s*(?=\d)", "x", t)


def request(text, has, live=False):
    """Метал хавтангийн хүсэлт: {"do": "draw" | "edit"} эсвэл None. live: сүүлд нь хавтангийн зураг гаргасан (засварыг товч хэлж болно)."""
    t = _tidy(text).replace("зураас", " ").replace("zuraas", " ")
    if has(t, OTHER) or has(t, CABINET):
        return None
    sand, panel = has(t, SAND), has(t, PANEL)
    if live and panel and has(t, EDIT) and not re.search(r"\d+x\d+x\d+", t) and changes(t, has):
        return {"do": "edit"}
    if not (sand and panel) or not has(t, TASK):
        return None
    if has(t, EDIT) and not has(t, SHEET):                  # "fasadiig metal havtan bolgo": фасадын өнгөлгөө
        return None
    if re.search(r"\d+x\d+", t) and has(t, PLAIN) and not has(t, SHEET):      # "sendvich havtan hanatai 12x10 baishin zur": план
        return None
    return {"do": "draw"}


def changes(text, has):
    """Хавтангийн сонголтууд: зузаан, дүүргэгч, өргөн, чиглэл, налуу, алхам, өнгө, өндөр. Зөвхөн хэлснийг нь."""
    t, out = _tidy(text), {}
    for s in re.split(r"[;]|,(?!\d)| ба | ba | болон | bolon ", t):
        roof = has(s, ROOFW)
        for m in re.finditer(r"(?<![x\d.,])(\d{2,3})\s*(?:мм|mm)(?!\w*\s*x)", s):
            if int(m.group(1)) in THICK:
                out["tr" if roof else "t"] = int(m.group(1))
        if roof:
            m = re.search(NUM + r"\s*(%|хувь|huvi)", s) or re.search(NUM + r"\s*(градус|gradus|°)", s)
            if m and 1 <= _n(m.group(1)) <= 60:
                out["slope"] = _n(m.group(1)) / 100 if m.group(2) in ("%", "хувь", "huvi") else math.tan(math.radians(_n(m.group(1))))
            if has(s, ["нэг нал", "neg nal", "1 нал", "1 nal"]):
                out["roof"] = "shed"
            elif has(s, ["хоёр нал", "hoyor nal", "2 нал", "2 nal"]):
                out["roof"] = "gable"
            elif has(s, ["дээвэргүй", "deevergui", "дээвэр хэрэггүй", "deever hereggui"]):
                out["roof"] = "none"
        m = re.search(NUM + r"\s*(?:м|m|метр|metr)?\s*(?:алхам|alham|alkham)|(?:алхам|alham|alkham)\w*\s*" + NUM, s)
        if m and 2000 <= _mm(m.group(1) or m.group(2)) <= 12000:
            out["step"] = _mm(m.group(1) or m.group(2))
        if not has(s, DOORW + WINW):
            m = re.search(r"(?:өндөр|ондор|undur|ondor|undriin|өндрийг|undriig|ondriig)\w*\s*" + NUM, s)
            if m and 2000 <= _mm(m.group(1)) <= 20000:
                out["H"] = _mm(m.group(1))
    m = re.search(r"\b(1000|1150|1160|1190|1200)\b", t)
    if m:
        out["cw"] = int(m.group(1))
    for k, v in CORES.items():
        if has(t, v[1]):
            out["core"] = k
    if has(t, ["босоо", "bosoo"]):
        out["dir"] = "v"
    elif has(t, ["хэвтээ", "hevtee", "хөндлөн", "hondlon", "hundlun"]):
        out["dir"] = "h"
    color = next((k for k in ("graphite", "white", "beige", "grey", "black", "red", "brown", "green", "blue", "yellow") if has(t, F.COLORS[k][2])), None)
    if color:
        out["color"] = color
    m = re.search(r"\bral\s*(\d{4})\b", t)
    if m:
        out["color"] = "RAL " + m.group(1)
    return out


def _openings(text, has):
    """[{type, w, h, n, side, sill}] командад нэрлэсэн нүхнүүд. type: gate, door, window."""
    out = []
    for s in re.split(r"[;]|,(?!\d)| ба | ba | болон | bolon ", _tidy(text)):
        win = has(s, WINW)
        if not win and not has(s, DOORW):
            continue
        q = s
        size = re.search(NUM + "x" + NUM, s)
        if re.search(NUM + "x" + NUM + "x" + NUM, s):         # барилгын хэмжээ, нүх нэг хэсэгт: "24x12x6 havtan haalga 4x4"
            s = re.sub(r"\d+(?:[.,]\d+)?x\d+(?:[.,]\d+)?x\d+(?:[.,]\d+)?", " ", s)
            size = re.search(NUM + "x" + NUM, s)
        sill = re.search(r"(?:тавцан|tavtsan|шалнаас|shalnaas)\w*\s*" + NUM, s)
        q = re.sub(NUM + "x" + NUM + r"\s*(?:мм|mm|м|m)?", " ", s)
        if sill:
            q = q.replace(sill.group(0), " ")
        n = re.search(r"(?<![\d.,])(\d{1,2})(?![\d.,]|\s*(?:мм|mm|%))", q)
        man = not win and has(s, ["хүний", "hunii", "hunii", "орох", "oroh", "жижиг", "jijig", "явган", "yavgan"])
        kind = "window" if win else "door" if man else "gate"
        w, h = (_mm(size.group(1)), _mm(size.group(2))) if size else {"window": (3000.0, 1000.0), "door": (1000.0, 2100.0), "gate": (4000.0, 4000.0)}[kind]
        if kind == "gate" and w < 2000:
            kind = "door"
        side = next((k for k, ws in SIDEW if has(s, ws)), None)
        out.append({"type": kind, "w": w, "h": h, "n": max(1, min(60, int(n.group(1)))) if n else 1, "side": side, "sill": _mm(sill.group(1)) if sill else None})
    return out


def parse(text, has):
    """Хэмжээ хэлсэн хүсэлт → spec, хэлээгүй бол None."""
    t = _tidy(text)
    three = re.search(NUM + "x" + NUM + "x" + NUM, t)
    two = None
    if not three:
        for s in re.split(r"[;]|,(?!\d)| ба | ba | болон | bolon ", t):
            m = re.search(NUM + "x" + NUM, s)
            if m and not has(s, DOORW + WINW):
                two = m
                break
    m = three or two
    if not m:
        return None
    a, b = _mm(m.group(1), 500), _mm(m.group(2), 500)
    got, assumed = changes(text, has), []
    wall = not three and has(t, ["хана", "hana", "ханын", "haniin", "hanand"]) and not has(t, ["агуулах", "aguulah", "ангар", "angar", "барилга", "barilg", "цех", "tseh", "үйлдвэр", "uildver", "гараж", "garaj"])
    spec = {"t": 150, "tr": 200, "core": "mw", "cw": 1000, "dir": "h", "roof": "gable", "slope": None, "step": 6000.0, "color": None, "over": 300.0, "verge": 200.0,
            "ground": 150.0, "src": "size", "max": 12000.0}
    if wall:
        spec.update(L=a, B=0.0, H=got.get("H") or b, roof="none", sides=["front"])
    else:
        H = _mm(three.group(3)) if three else got.get("H")
        if not H:
            H = 6000.0
            assumed.append("өндөр 6 м")
        spec.update(L=a, B=b, H=H, sides=list(SIDES))
    spec.update({k: v for k, v in got.items() if k != "H"})
    for k, s in (("t", f"ханын хавтан {spec['t']} мм"), ("tr", f"дээврийн хавтан {spec['tr']} мм"), ("core", f"дүүргэгч {CORES[spec['core']][0]}"), ("step", f"баганын алхам ≤{spec['step'] / 1000:g} м")):
        if k not in got and not (k == "tr" and spec["roof"] == "none"):
            assumed.append(s)
    asked = _openings(text, has)
    if not asked and not wall:
        asked = [{"type": "gate", "w": 4000.0, "h": 4000.0, "n": 1, "side": None, "sill": None}, {"type": "door", "w": 1000.0, "h": 2100.0, "n": 1, "side": None, "sill": None},
                 {"type": "window", "w": 3000.0, "h": 1000.0, "n": max(2, 2 * int(a // 12000)), "side": None, "sill": None}]
        if has(t, ["хаалгагүй", "haalgagui", "цонхгүй", "tsonhgui", "нүхгүй", "nuhgui"]):
            asked = []
        else:
            assumed.append("хаалга, цонхны тоо ба хэмжээ")
    spec.update(asked=asked, assumed=assumed)
    return finish(spec)


def limits(S):
    """Зурах боломжгүй хэмжээ бол шалтгаан."""
    if S.get("no"):
        return S["no"]
    for v, lo, hi, name in ((S["L"], 2000, 200000, "урт"), (S["B"] or 3000, 2000, 100000, "өргөн"), (S["H"], 2000, 20000, "өндөр")):
        if not lo <= v <= hi:
            return f"Барилгын {name} {v / 1000:g} м байна. {lo // 1000}-{hi // 1000} м байх ёстой."
    return ""


def finish(S):
    """Тэнхлэг, дээврийн чиглэл, налуу, нүхний байрлалыг тогтооно. Дахин дуудахад ижил үр дүнтэй."""
    S = dict(S)
    if S["src"] == "size":
        def even(v):
            n = max(1, math.ceil(v / S["step"] - 1e-6))
            return [v * k / n for k in range(n + 1)]
        S["xs"], S["ys"] = even(S["L"]), even(S["B"]) if S["B"] else []
        S["along"] = "x" if S["L"] >= S["B"] else "y"
    if S["roof"] != "none" and not S.get("slope"):
        S["slope"] = 0.10
        if roof_len(S) > S["max"]:           # уртаараа залгаатай хавтанд ≥8°
            S["slope"] = 0.15
    if S["src"] == "size":
        place(S)
    return S


def from_plan(plan):
    """JARVIS-ийн зурсан планаас: гадна хэмжээ, нүх, дээврийн хэлбэр нь фасадын зурагтай ижил."""
    steel = PR.is_steel(plan)
    t = 150 if steel else 100
    W, D = plan["w"] * 1000, plan["d"] * 1000
    g = F.roof_geo(plan)
    c = PR.wall_t(plan)[0] + PR.STEEL_COL / 2 if steel else 0.0

    def even(v):
        n = max(1, math.ceil((v - 2 * c) / PR.STEEL_SPAN - 1e-6))
        return [c + (v - 2 * c) * k / n - t for k in range(n + 1)]
    S = {"t": t, "tr": 200, "core": "mw", "cw": 1000, "dir": "h", "step": PR.STEEL_SPAN, "color": None, "over": g["over"] or 300.0, "verge": g["over"] or 200.0, "ground": F.BASE,
         "src": "plan", "max": 12000.0, "L": W - 2 * t, "B": D - 2 * t, "W0": W, "D0": D, "xs": even(W), "ys": even(D), "along": g["along"], "sides": list(SIDES),
         "roof": "gable" if g["kind"] == "gable" else "none", "slope": g["slope"] if g["kind"] == "gable" else None,
         "H": F.top_z(plan) + (F.PARAPET if g["kind"] == "flat" and not g["over"] else 0.0), "floors": [k * plan["storey"] * 1000 for k in range(1, len(plan["levels"]))],
         "assumed": [f"ханын хавтан {t} мм", f"дүүргэгч {CORES['mw'][0]}"], "dropped": [], "steel": steel, "plan_roof": g["kind"]}
    S["raw"] = {s: [{"type": "gate" if o["type"] == "garage" else o["type"], "u0": o["u0"], "u1": o["u1"], "z0": o["z0"], "z1": o["z1"]} for o in F.openings(plan, s)] for s in SIDES}
    if FM.custom(plan) or plan.get("yards"):
        S["no"] = f"{FM.MN.get(plan.get('form'), 'Ийм хэлбэртэй байшин')}гийн сэндвич хавтангийн хуваалтыг хараахан зурдаггүй. Энгийн 1, 2 налуу дээвэртэй байшинд зурна."
    return _shift_openings(S)


def _shift_openings(S):
    """Планы нүхний координат гадна гадаргуугаас: хавтангийн зузаан өөрчлөгдөхөд дахин тооцно."""
    t = S["t"]
    old = (S["W0"] - S["L"]) / 2          # тэнхлэг нь барилгын гадна хэмжээнд тогтмол
    S["xs"], S["ys"] = [x + old - t for x in S["xs"]], [y + old - t for y in S["ys"]]
    S["L"], S["B"] = S["W0"] - 2 * t, S["D0"] - 2 * t
    S["ops"] = {s: [dict(o, u0=o["u0"] - t, u1=o["u1"] - t) for o in S["raw"][s]] for s in SIDES}
    return S


def change(S, got):
    """Сонголтыг өөрчилсөн шинэ spec."""
    S = dict(S)
    got = dict(got)
    if S["src"] == "plan":
        for k in ("H", "step", "roof", "slope"):       # эдгээр нь планаас тогтдог
            got.pop(k, None)
    if S["roof"] == "none" and got.get("roof") in ("gable", "shed") and not S["B"]:
        got.pop("roof")
    S["assumed"] = [a for a in S["assumed"] if not any(k in got and a.startswith(w) for k, w in (("t", "ханын хавтан"), ("tr", "дээврийн хавтан"), ("core", "дүүргэгч"), ("step", "баганын алхам"), ("H", "өндөр")))]
    if "H" in got or "roof" in got:
        S["slope"] = got.get("slope")
    S.update(got)
    return _shift_openings(S) if S["src"] == "plan" else finish(S)


# ---------- Геометр ----------
def length(S, side):
    return S["L"] if side in ("front", "back") else S["B"]


def span_of(S, side):
    """Хавтангаар бүрэх зай (u0, u1): урд, ар хана булангаа бүрхэнэ, хажуу хана хооронд нь GAP/2 завсартай."""
    if side in ("front", "back"):
        return (-S["t"], S["L"] + S["t"]) if S["B"] else (0.0, S["L"])
    return (GAP / 2, S["B"] - GAP / 2)


def axes(S, side):
    """[(u, тэмдэг)] гаднаас харсан дарааллаар."""
    if side in ("front", "back"):
        got = [(x, str(k + 1)) for k, x in enumerate(S["xs"])]
    else:
        got = [(y, PR.AXIS_LETTERS[k % len(PR.AXIS_LETTERS)]) for k, y in enumerate(S["ys"])]
    n = length(S, side)
    return sorted((n - u if F._flip(side) else u, t) for u, t in got)


def is_end(S, side):
    """Дээврийн налуу харагддаг (фронтон) тал уу."""
    return S["roof"] != "none" and (side in ("left", "right")) == (S["along"] == "x")


def profile(S, side):
    """Ханын хавтангийн дээд ирмэг: [(u, z)] зүүнээс баруун."""
    a, b = span_of(S, side)
    if S["roof"] == "none":
        return [(a, S["H"]), (b, S["H"])]
    t, k, n = S["t"], S["slope"], length(S, side)
    if S["roof"] == "gable":
        if not is_end(S, side):
            return [(a, S["H"]), (b, S["H"])]
        return [(a, S["H"] + k * (a + t)), (n / 2, S["H"] + k * (n / 2 + t)), (b, S["H"] + k * (n + t - b))]
    # нэг налуу: нам тал нь урд (along x) эсвэл зүүн (along y)
    low, high = ("front", "back") if S["along"] == "x" else ("left", "right")
    if side == low:
        return [(a, S["H"]), (b, S["H"])]
    if side == high:
        z = S["H"] + k * ((S["B"] if S["along"] == "x" else S["L"]) + t)
        return [(a, z), (b, z)]
    up = side in ("right", "front")          # u өсөхөд өндөрсөнө
    return [(u, S["H"] + k * ((u if up else n - u) + t)) for u in (a, b)]


def top_at(S, side, u):
    pts = profile(S, side)
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if u <= b + 1e-6:
            return p + (q - p) * (u - a) / (b - a)
    return pts[-1][1]


def peak(S):
    return max(z for s in S["sides"] for _, z in profile(S, s))


def place(S):
    """Хэлсэн тооны нүхийг алхам (багана хоорондын зай) бүрийн голд, багана огтлохгүйгээр байрлуулна."""
    S["ops"], S["dropped"] = {s: [] for s in SIDES}, []
    ends = [s for s in S["sides"] if s in (("right", "left") if S["along"] == "x" else ("front", "back"))]
    longs = [s for s in S["sides"] if s not in ends]
    order = {"gate": ends + longs, "door": longs + ends, "window": longs + ends}
    for q in sorted(S["asked"], key=lambda q: ("gate", "door", "window").index(q["type"])):
        sides = [q["side"]] if q["side"] in S["sides"] else ends if q["side"] == "sides" and ends else order[q["type"]]
        first = [s for s in sides if s in (ends if q["type"] == "gate" else longs)] or sides
        turn, left = 0, q["n"]
        for group in (first, [s for s in sides if s not in first]):
            fails = 0
            while left and group and fails < len(group):
                side = group[turn % len(group)]
                share = math.ceil(q["n"] / len(first))
                turn += 1
                spot = _spot(S, side, q, sum(o.get("q") is q for o in S["ops"][side]), share)
                if spot is None:
                    fails += 1
                    continue
                fails = 0
                left -= 1
                S["ops"][side].append(dict(spot, type=q["type"], q=q))
        if left:
            S["dropped"].append(f"{ {'gate': 'том хаалга', 'door': 'хүний хаалга', 'window': 'цонх'}[q['type']]} {q['w']:.0f}x{q['h']:.0f}: {q['n']}-аас {left} нь багтсангүй")
    for s in SIDES:
        S["ops"][s] = sorted(({k: v for k, v in o.items() if k != "q"} for o in S["ops"][s]), key=lambda o: o["u0"])


def _spot(S, side, q, k, share):
    n, w, h, cw = length(S, side), q["w"], q["h"], S["cw"]
    ax = [u for u, _ in axes(S, side)] or [0.0, n]
    bays = [(a + b) / 2 for a, b in zip(ax, ax[1:])]
    if q["type"] == "window":
        room = min(z for _, z in profile(S, side)) - 500 - h
        z0 = q["sill"] if q["sill"] is not None else max(0, min(2 if S["H"] >= 4500 else 1, int(room // cw))) * cw if S["dir"] == "h" else 1000.0
        want = [bays[min(len(bays) - 1, int((j + 0.5) * len(bays) / share))] for j in range(k, share)] + bays
    else:
        z0 = 0.0
        want = sorted(bays, key=lambda u: abs(u - (bays[-1] if q["type"] == "door" else n / 2)))
    want += [a + (b - a) * f for a, b in zip(ax, ax[1:]) for f in (0.25, 0.75)] + ([n / 2] if w > min(b - a for a, b in zip(ax, ax[1:])) - 600 else [])
    big = w > max(b - a for a, b in zip(ax, ax[1:])) - 300
    snap = S["dir"] == "v" and not 0 < cw - w % cw < THIN
    joints = sorted({t for r in rows_of(S, side) for t in r[2:]}) if snap else []
    want = [min((t + w / 2 for t in joints), key=lambda v: abs(v - u)) for u in want] + [min((t - w / 2 for t in joints), key=lambda v: abs(v - u)) for u in want] + want if joints else want      # босоо хавтангийн заадаст тааруулна
    for u in want:
        a, b = u - w / 2, u + w / 2
        if a < 300 or b > n - 300 or z0 + h > min(top_at(S, side, a), top_at(S, side, b)) - 200:
            continue
        if not big and any(a - 150 < x < b + 150 for x in ax):
            continue
        if any(a < o["u1"] + 400 and b > o["u0"] - 400 and z0 < o["z1"] + 300 and z0 + h > o["z0"] - 300 for o in S["ops"][side]):
            continue
        return {"u0": a, "u1": b, "z0": z0, "z1": z0 + h}
    return None


def _clip_half(poly, f):
    """Гүдгэр олон өнцөгтийн f(p) >= 0 хэсэг."""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        a, b = f(p), f(q)
        if a >= 0:
            out.append(p)
        if (a > 0 > b) or (a < 0 < b):
            k = a / (a - b)
            out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
    return out


def _between(poly, s):
    """Гүдгэр олон өнцөгтийн s дээрх (доод, дээд) t."""
    ts = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        if min(p[0], q[0]) <= s <= max(p[0], q[0]) and abs(p[0] - q[0]) > 1e-9:
            ts.append(p[1] + (q[1] - p[1]) * (s - p[0]) / (q[0] - p[0]))
    return (min(ts), max(ts)) if ts else (0.0, 0.0)


def split(poly, holes):
    """Гүдгэр олон өнцөгт (s, t) хавтангаас нүхнүүдийг хасаад салангид хэсгүүд болгоно: [{"cells": [(s0, s1, a0, b0, a1, b1)], "loops": [[(s, t)]]}]."""
    lo, hi = min(p[0] for p in poly), max(p[0] for p in poly)
    cuts = sorted({round(v, 3) for v in [p[0] for p in poly] + [v for h in holes for v in (h[0], h[2]) if lo < v < hi]})
    cols = []
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 0.5:
            continue
        e = max((b - a) * 1e-6, 0.002)          # cuts нь 0.001 хүртэл бөөрөнхийлсөн: ирмэгээс гадагш гарахгүй
        (l0, h0), (l1, h1), mid = _between(poly, a + e), _between(poly, b - e), (a + b) / 2
        free = [((l0, l1), (h0, h1))]
        for h in sorted((h for h in holes if h[0] < mid < h[2]), key=lambda h: h[1]):
            new = []
            for (p0, p1), (q0, q1) in free:
                if h[3] <= (p0 + p1) / 2 or h[1] >= (q0 + q1) / 2:
                    new.append(((p0, p1), (q0, q1)))
                    continue
                if h[1] > (p0 + p1) / 2:
                    new.append(((p0, p1), (h[1], h[1])))
                if h[3] < (q0 + q1) / 2:
                    new.append(((h[3], h[3]), (q0, q1)))
            free = new
        cols.append((a, b, [(p0, q0, p1, q1) for (p0, p1), (q0, q1) in free if (q0 - p0) + (q1 - p1) > 1.0]))
    cells = [(a, b, *c) for a, b, cs in cols for c in cs]
    boss = list(range(len(cells)))

    def root(i):
        while boss[i] != i:
            i = boss[i]
        return i
    for i, c in enumerate(cells):
        for j, d in enumerate(cells):
            if abs(c[1] - d[0]) < 0.6 and min(c[5], d[3]) - max(c[4], d[2]) > 1.0:
                boss[root(j)] = root(i)
    out = []
    for r in sorted({root(i) for i in range(len(cells))}):
        mine = [c for i, c in enumerate(cells) if root(i) == r]
        out.append({"cells": mine, "loops": _loops(mine)})
    return out


def _loops(cells):
    """Зэргэлдээ нүднүүдийн нийлмэл хүрээ (гадна хүрээ, дотор нүх) битүү олон өнцөгтөөр."""
    edges = []
    for s in sorted({v for c in cells for v in (c[0], c[1])}):
        left = [(c[4], c[5]) for c in cells if abs(c[1] - s) < 0.6]          # материал зүүн талд
        right = [(c[2], c[3]) for c in cells if abs(c[0] - s) < 0.6]
        ts = sorted({round(v, 3) for i in left + right for v in i})
        for a, b in zip(ts, ts[1:]):
            m = (a + b) / 2
            i, j = any(p < m < q for p, q in left), any(p < m < q for p, q in right)
            if i and not j:
                edges.append(((s, a), (s, b)))
            elif j and not i:
                edges.append(((s, b), (s, a)))
    for a, b, l0, h0, l1, h1 in cells:
        edges += [((a, l0), (b, l1)), ((b, h1), (a, h0))]

    def key(p):
        return (round(p[0]), round(p[1]))
    nxt = {}
    for p, q in edges:
        if key(p) != key(q):
            nxt.setdefault(key(p), []).append((p, q))
    loops = []
    while nxt:
        k = next(iter(nxt))
        loop, at = [], k
        while nxt.get(at):
            p, q = nxt[at].pop()
            if not nxt[at]:
                del nxt[at]
            loop.append(p)
            at = key(q)
            if at == k:
                break
        clean = [p for i, p in enumerate(loop) if abs((p[0] - loop[i - 1][0]) * (loop[(i + 1) % len(loop)][1] - p[1]) - (p[1] - loop[i - 1][1]) * (loop[(i + 1) % len(loop)][0] - p[0])) > 5.0]
        if len(clean) > 2:
            loops.append(clean)
    return loops


def _area(pts):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) / 2


def cuts_v(S):
    """Босоо хавтангийн өндрийн залгаасууд: нэг хавтан S["max"]-аас урт байх ёсгүй."""
    n = math.ceil(peak(S) / S["max"] - 1e-6)
    return [peak(S) * k / n for k in range(1, n)]


def rows_of(S, side):
    """Хавтангийн эгнээнүүд (зүсэхээс өмнө): [(s0, s1, t0, t1)]. Хэвтээ бол s = u, t = z; босоо бол s = z, t = u."""
    a, b = span_of(S, side)
    cw, z1 = float(S["cw"]), max(z for _, z in profile(S, side))
    if S["dir"] == "h":
        ax = [u for u, _ in axes(S, side) if a + 500 < u < b - 500]
        lim = [a] + ax + [b]
        bays = [(p + (GAP / 2 if i else 0), q - (GAP / 2 if i < len(lim) - 2 else 0)) for i, (p, q) in enumerate(zip(lim, lim[1:]))]
        n = math.ceil(z1 / cw - 1e-3)
        return [(p, q, k * cw, min(z1, (k + 1) * cw)) for k in range(n) for p, q in bays]
    lim = [0.0] + cuts_v(S) + [z1]
    tiers = [(p + (GAP / 2 if i else 0), q - (GAP / 2 if i < len(lim) - 2 else 0)) for i, (p, q) in enumerate(zip(lim, lim[1:])) if q > p]
    n = math.ceil((b - a) / cw - 1e-3)
    rest = (b - a) - (n - 1) * cw
    ts = [a + k * cw for k in range(n)] + [b]
    if n > 1 and rest < 500:            # хоёр захад тэнцүү зүсэм: нарийн зурвас үлдээхгүй
        e = (rest + cw) / 2
        ts = [a, a + e] + [a + e + k * cw for k in range(1, n - 1)] + [b]
    return [(p, q, ts[k], ts[k + 1]) for p, q in tiers for k in range(n)]


def pieces(S):
    """Бүх ханын хавтан: [{"side", "kind", "len", "wid", "area", "cells", "loops", "cut", "sig", "mark", "at"}]."""
    out = []
    for side in S["sides"]:
        a, b = span_of(S, side)
        prof = profile(S, side)
        for s0, s1, t0, t1 in rows_of(S, side):
            poly = [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]
            for (u0, z0), (u1, z1) in zip(prof, prof[1:]):       # гүдгэр орой: хагас хавтгай бүрээр таслана
                k = (z1 - z0) / (u1 - u0)
                poly = _clip_half(poly, (lambda p: z0 + k * (p[0] - u0) - p[1] + 1e-6) if S["dir"] == "h" else (lambda p: z0 + k * (p[1] - u0) - p[0] + 1e-6))
                if len(poly) < 3:
                    break
            if len(poly) < 3 or abs(_area(poly)) < 2000:
                continue
            holes = [(o["u0"], o["z0"], o["u1"], o["z1"]) if S["dir"] == "h" else (o["z0"], o["u0"], o["z1"], o["u1"]) for o in S["ops"].get(side, [])]
            for p in split(poly, [h for h in holes if h[0] < s1 and h[2] > s0 and h[1] < t1 and h[3] > t0]):
                pts = [q for lp in p["loops"] for q in lp]
                if not pts:
                    continue
                sa, sb = min(q[0] for q in pts), max(q[0] for q in pts)
                ta, tb = min(q[1] for q in pts), max(q[1] for q in pts)
                area = sum((c[1] - c[0]) * ((c[3] - c[2]) + (c[5] - c[4])) / 2 for c in p["cells"])
                if area < 2000:
                    continue
                sig = tuple(sorted(tuple(_turn([(round(x - sa), round(y - ta)) for x, y in lp])) for lp in p["loops"]))
                out.append(dict(p, side=side, kind="wall", len=sb - sa, wid=tb - ta, area=area / 1e6, cut=len(p["loops"]) > 1 or len(p["loops"][0]) != 4 or area < 0.999 * (sb - sa) * (tb - ta),
                                sig=sig, at=(sa, ta), dir=S["dir"]))
    names = {}
    for p in sorted(out, key=lambda p: (p["cut"], -round(p["wid"]), -round(p["len"]), p["sig"])):
        k = (round(p["wid"]), round(p["len"]), p["sig"])
        p["mark"] = names.setdefault(k, f"С{len(names) + 1}")
    return out


def _turn(lp):
    i = min(range(len(lp)), key=lambda k: lp[k])
    return lp[i:] + lp[:i]


def roof_len(S):
    """Нэг налуугийн хавтангийн нийт урт (налуугийн дагуу), мм."""
    if S["roof"] == "none":
        return 0.0
    short = S["B"] if S["along"] == "x" else S["L"]
    run = short / 2 + S["t"] + S["over"] - GAP if S["roof"] == "gable" else short + 2 * S["t"] + 2 * S["over"]
    return run * math.hypot(1, S["slope"])


def roof(S):
    """Дээврийн хавтан: {"n": налуугийн тоо, "R": нурууны дагуух урт, "wids": [...], "lens": [...], "pieces": [...]} эсвэл None."""
    if S["roof"] == "none":
        return None
    R = (S["L"] if S["along"] == "x" else S["B"]) + 2 * S["t"] + 2 * S["verge"]
    n = math.ceil(R / ROOF_W - 1e-3)
    wids = [ROOF_W] * (n - 1) + [R - (n - 1) * ROOF_W]
    full = roof_len(S)
    k = max(1, math.ceil((full - LAP) / (S["max"] - LAP) - 1e-6))
    one = math.ceil((full + (k - 1) * LAP) / k / 10) * 10.0
    slopes = 2 if S["roof"] == "gable" else 1
    names, out = {}, []
    for s in range(slopes):
        for w in wids:
            for j in range(k):
                out.append({"kind": "roof", "len": one, "wid": w, "area": one * w / 1e6, "cut": False, "mark": names.setdefault(round(w), f"Д{len(names) + 1}"), "tier": j, "slope": s})
    return {"n": slopes, "R": R, "wids": wids, "len": one, "tiers": k, "full": full, "pieces": out}


# ---------- Тоо хэмжээ ----------
def weight(S, kind):
    """1 м² хавтангийн жин, кг: ган хуудас + дүүргэгч."""
    return SKIN[kind] + CORES[S["core"]][2] * (S["t"] if kind == "wall" else S["tr"]) / 1000


def schedule(S, ps):
    """[(марк, урт, ажлын өргөн, захиалах өргөн, тоо, цэвэр м², жин кг, тайлбар)]. Захиалга нь бүтэн өргөнөөр."""
    rows = {}
    for p in ps:
        rows.setdefault(p["mark"], []).append(p)
    out = []
    for m, q in sorted(rows.items(), key=lambda r: (r[1][0]["kind"] != "wall", int(r[0][1:]))):
        p, full = q[0], S["cw"] if q[0]["kind"] == "wall" else ROOF_W
        note = "зүсэлттэй" if p["cut"] else "өргөнөөр зүснэ" if p["wid"] < full - 1 else "бүтэн өргөн"
        out.append({"mark": m, "len": p["len"], "wid": p["wid"], "full": full, "n": len(q), "area": sum(x["area"] for x in q), "order": sum(up(x["len"]) * full / 1e6 for x in q),
                    "kg": sum(x["area"] for x in q) * weight(S, p["kind"]), "note": note, "kind": p["kind"], "cut": p["cut"], "p": p})
    return out


def up(v):
    """Захиалгын урт: үйлдвэрлэгчийн 10 мм алхмаар дээш."""
    return math.ceil(round(v, 1) / 10) * 10


def order(S, ps, kind):
    """Үйлдвэрт захиалах урт: [(урт, тоо)]. 2 м-ээс богино хэсгүүдийг нэг хавтангаас зүсэхээр нийлүүлнэ."""
    long_, short = [], []
    for p in ps:
        if p["kind"] == kind:
            (long_ if p["len"] >= MIN_LEN else short).append(up(p["len"]))
    room, bins = min(S["max"], 6000.0), []
    for v in sorted(short, reverse=True):
        b = next((b for b in bins if b + SAW + v <= room), None)
        if b is None:
            bins.append(v)
        else:
            bins[bins.index(b)] = b + SAW + v
    long_ += [max(MIN_LEN, up(b)) for b in bins]
    return sorted(((v, long_.count(v)) for v in set(long_)), reverse=True), len(short), len(bins)


def supports(S, p):
    if p["kind"] == "roof" or S["dir"] == "v":
        return math.ceil(p["len"] / GIRT - 1e-6) + 1
    return max(2, math.ceil(p["len"] / S["step"] - 0.05) + 1)


def extras(S, ps, rf):
    """Дагалдах материал: [(нэр, нэгж, цэвэр хэмжээ, нөөцтэй)]. Тууз +10% (давхцал), шураг +5%."""
    walls = [p for p in ps if p["kind"] == "wall"]
    ops = [(s, o) for s in S["sides"] for o in S["ops"].get(s, [])]
    base = sum(span_of(S, s)[1] - span_of(S, s)[0] for s in S["sides"]) - sum(o["u1"] - o["u0"] for _, o in ops if o["z0"] < 1)
    corner = 2 * (profile(S, "front")[0][1] + profile(S, "back")[0][1]) if S["B"] else 0
    if S["dir"] == "h":
        joints = sum(top_at(S, s, u) for s in S["sides"] for u, _ in axes(S, s) if span_of(S, s)[0] + 500 < u < span_of(S, s)[1] - 500)
        joints -= sum(o["z1"] - o["z0"] for s, o in ops for u, _ in axes(S, s) if o["u0"] < u < o["u1"])
    else:
        joints = len(cuts_v(S)) * sum(span_of(S, s)[1] - span_of(S, s)[0] for s in S["sides"])
    frame = sum(2 * (o["z1"] - o["z0"]) + (o["u1"] - o["u0"]) * (1 if o["z0"] < 1 else 2) for _, o in ops)
    screws = sum(supports(S, p) * max(2, round(3 * p["wid"] / S["cw"])) for p in walls)
    seam = sum(p["len"] for p in walls)
    out = [("Цоколийн тууз", "м", base / 1000), ("Гадна булангийн тууз", "м", corner / 1000), ("Хавтангийн төгсгөлийн завсрын тууз", "м", joints / 1000), ("Цонх, хаалганы хүрээ тууз", "м", frame / 1000)]
    if rf:
        eave = rf["R"] * (2 if S["roof"] == "gable" else 1)
        out += [("Карнизын тууз, ус зайлуулах ховил", "м", eave / 1000)]
        out += [("Нурууны тууз, гадна ба дотор", "м", 2 * rf["R"] / 1000)] if S["roof"] == "gable" else [("Өндөр талын карнизын тууз", "м", rf["R"] / 1000)]
        out += [("Дээврийн хажуу ирмэгийн тууз", "м", 2 * rf["n"] * rf["full"] / 1000)]
        rs = sum(supports(S, p) * max(2, round(3 * p["wid"] / ROOF_W)) for p in rf["pieces"])
    out = [(n, u, v, math.ceil(v * 1.1)) for n, u, v in out if v > 0.05]
    out.append((f"Шураг, ханын хавтанд (L ≥ {S['t'] + 40})", "ш", screws, math.ceil(screws * 1.05 / 10) * 10))
    if rf:
        out.append((f"Шураг, дээврийн хавтанд (L ≥ {S['tr'] + 80})", "ш", rs, math.ceil(rs * 1.05 / 10) * 10))
        seam += sum(p["len"] for p in rf["pieces"])
    out.append(("Түгжээний битүүмжлэх тууз", "м", seam / 1000, math.ceil(seam / 1000 * 1.1)))
    return out


# ---------- Зураг ----------
def _title(B, s, x, y, h=4.0):
    F._title(B, s, x, y, h)


def _world(p, q):
    return (q[0], q[1]) if p["dir"] == "h" else (q[1], q[0])


def _label(B, S, p, P, lost):
    """Маркийг хавтангийн хамгийн зайтай хэсэгт бичнэ. Багтахгүй бол lost-д."""
    best = None
    parts = []
    for s0, s1, a0, b0, a1, b1 in p["cells"]:
        for f, g in ((0, 1),) if abs(a0 - a1) + abs(b0 - b1) < 1 else ((0, 1), (0, 0.5), (0.5, 1), (0, 0.25), (0.75, 1)):      # налуу ирмэгтэй бол өндөр талд нь
            parts.append((s0 + (s1 - s0) * f, s0 + (s1 - s0) * g, max(a0 + (a1 - a0) * f, a0 + (a1 - a0) * g), min(b0 + (b1 - b0) * f, b0 + (b1 - b0) * g)))
    for s0, s1, lo, hi in parts:
        w, h = (s1 - s0, hi - lo) if p["dir"] == "h" else (hi - lo, s1 - s0)
        for size in (2.5, 2.0, 1.6):
            if w >= B.h(size * 0.66 * len(p["mark"]) + 0.4) and h >= B.h(size * 1.15):
                if best is None or (size, w * h) > best[:2]:
                    best = (size, w * h, _world(p, ((s0 + s1) / 2, (lo + hi) / 2)))
                break
    if best:
        B.text("M-MARK", p["mark"], P(*best[2]), best[0])
    else:
        lost.append(p["mark"])


def draw_side(B, S, side, ps, lost):
    """Нэг талын хавтангийн хуваалт, (0, 0) = дотор зүүн булан, ±0.000."""
    def P(u, z):
        return (u, z)
    a, b = span_of(S, side)
    prof, n = profile(S, side), length(S, side)
    out0, out1 = (-S["t"], n + S["t"]) if S["B"] else (0.0, n)
    for p in ps:
        if p["side"] != side:
            continue
        for lp in p["loops"]:
            B.pl("M-PANL", [_world(p, q) for q in lp])
        _label(B, S, p, P, lost)
    if side in ("left", "right"):                     # урд, ар ханын хавтангийн төгсгөл
        for u0, u1, z in ((-S["t"], 0.0, profile(S, "front")[0][1]), (n, n + S["t"], profile(S, "back")[0][1])) if side == "right" else (
                (-S["t"], 0.0, profile(S, "back")[0][1]), (n, n + S["t"], profile(S, "front")[0][1])):
            B.pl("M-TRIM", PR._rect(u0, 0, u1, z))
    for o in S["ops"].get(side, []):
        u0, u1, z0, z1 = o["u0"], o["u1"], o["z0"], o["z1"]
        B.pl("M-OPNG", PR._rect(u0, z0, u1, z1))
        if o["type"] == "window":
            k = max(1, round((u1 - u0) / 1200))
            for j in range(k):
                B.pl("M-OPNG", PR._rect(u0 + (u1 - u0) * j / k + 50, z0 + 50, u0 + (u1 - u0) * (j + 1) / k - 50, z1 - 50))
            tag = "Ц"
        else:
            B.line("M-OPNG", (u0, z0), ((u0 + u1) / 2, z1)), B.line("M-OPNG", ((u0 + u1) / 2, z1), (u1, z0))
            tag = "Х"
        s = f"{tag} {u1 - u0:.0f}x{z1 - z0:.0f}"
        size = next((h for h in (2.5, 2.0, 1.6) if u1 - u0 >= B.h(len(s) * h * 0.72)), None)
        if size:
            B.text("A-ANNO-TEXT", s, ((u0 + u1) / 2, z0 + (z1 - z0) * (0.5 if o["type"] == "window" else 0.3)), size)
    # Дээвэр, газар
    ov = S["verge"] if is_end(S, side) else S["over"]
    ends = []
    if S["roof"] != "none":
        tv = S["tr"] * math.hypot(1, S["slope"])
        if is_end(S, side):
            k0 = (prof[1][1] - prof[0][1]) / (prof[1][0] - prof[0][0])
            k1 = (prof[-1][1] - prof[-2][1]) / (prof[-1][0] - prof[-2][0])
            e0, e1 = out0 - S["over"], out1 + S["over"]
            under = [(e0, prof[0][1] + k0 * (e0 - prof[0][0]))] + ([prof[1]] if len(prof) > 2 else []) + [(e1, prof[-1][1] + k1 * (e1 - prof[-1][0]))]
        else:
            z = prof[0][1]
            e0, e1 = out0 - S["verge"], out1 + S["verge"]
            under = [(e0, z), (e1, z)]
        B.pl("M-TRIM", under + [(u, z + tv) for u, z in reversed(under)])
        ends = [z + tv for _, z in under]
        ov = max(out0 - e0, 0)
    else:
        ov = 0.0
    B.pl("F-OUTL", PR._rect(out0 + 20, -S["ground"], out1 - 20, 0))
    B.line("F-GRND", (out0 - ov - B.h(3), -S["ground"]), (out1 + ov + B.h(3), -S["ground"]))
    # Хэмжээс
    ax = axes(S, side)
    zb = -S["ground"] - B.h(3)
    k = 0
    for pts in ([out0] + [v for o in S["ops"].get(side, []) for v in (o["u0"], o["u1"])] + [out1] if S["ops"].get(side) else None, [out0] + [u for u, _ in ax] + [out1], [out0, out1]):
        if pts:
            F._chain(B, pts, True, zb, zb - B.h(5 + 7 * k), P)
            k += 1
    end = zb - B.h(5 + 7 * (k - 1) + 3)
    for u, t in ax:
        B.line("A-GRID", (u, -S["ground"] - B.h(1)), (u, end))
        PR._bubble(B, (u, end - B.h(4)), t)
    x = out0 - ov - B.h(2)
    cw = S["cw"]
    zt = max(z for _, z in prof)
    zh = S["H"] if is_end(S, side) else prof[0][1]
    if S["dir"] == "h" and cw < B.h(7):
        pass                                        # багтахгүй: өргөнийг нэрийн доор бичнэ
    elif S["dir"] == "h":
        F._chain(B, [min(j * cw, zh) for j in range(int(math.ceil(zh / cw - 1e-3)) + 1)], False, x, x - B.h(5), P)
    else:
        F._chain(B, [0.0] + [v for v in cuts_v(S) if v < zh] + [zh], False, x, x - B.h(5), P)
    zs = [0.0]
    for v in sorted({v for o in S["ops"].get(side, []) for v in (o["z0"], o["z1"])}):
        if v - zs[-1] >= B.h(5) and zh - v >= B.h(5):
            zs.append(v)
    F._chain(B, [-S["ground"]] + zs + [zh], False, x, x - B.h(12), P)
    xr, last = out1 + ov + B.h(4), -1e9
    top = max(ends or [zt])
    for z in sorted({0.0, zh, zt, top}):
        if z - last >= B.h(5.5) and (z == top or top - z >= B.h(5.5)):
            last = z
            B.line("A-ANNO-SYMB", (out1 + ov, z), (xr + B.h(1.5), z))
            PR._level(B, (xr, z), F._fmt(z))


def name_of(S, side):
    ax = axes(S, side)
    return f"Фасад {ax[0][1]}-{ax[-1][1]} ({F.SIDE_MN[side]} тал)" if S["B"] else "Ханын хавтан"


def side_sheet(S, sides, ps, sc, x0):
    B, x, lost = PR.Builder(sc), x0, []
    for side in sides:
        C = PR.Builder(sc)
        draw_side(C, S, side, ps, lost)
        bb = PR._bbox(C.ops)
        dx = x - bb[0]
        B.ops += PR._shift(C.ops, dx)
        mine = [p for p in ps if p["side"] == side]
        _title(B, f"{name_of(S, side)}  М 1:{sc}", dx + length(S, side) / 2, bb[1] - B.h(6))
        B.text("A-ANNO-TEXT", f"{len(mine)} хавтан, {sum(p['area'] for p in mine):.1f} м², ажлын өргөн {S['cw']} мм", (dx + length(S, side) / 2, bb[1] - B.h(13)), 2.5)
        x = dx + bb[2] + B.h(9)
    B.lost = lost
    return B


def roof_sheet(S, rf, sc, x0):
    """Дээврийн хавтан дээрээс: марк, нуруу, налуугийн чиглэл, хэмжээс."""
    B, t = PR.Builder(sc), S["t"]
    flat = S["along"] == "x"
    short = S["B"] if flat else S["L"]
    c = 1 / math.hypot(1, S["slope"])

    def P(r, v):                        # r: нурууны дагуу, v: хөндлөн (0 = дотор ирмэг)
        return (x0 + r, v) if flat else (x0 + v, r)
    r0 = -t - S["verge"]
    lo, hi = -t - S["over"], short + t + S["over"]
    tiers = rf["tiers"]
    slopes = [(lo, short / 2, 1), (hi, short / 2, -1)] if rf["n"] == 2 else [(lo, hi, 1)]
    lost = []
    for s, (e, ridge, way) in enumerate(slopes):
        step = (rf["len"] - LAP) * c
        for j in range(tiers):
            v0 = e + way * j * step
            v1 = ridge if j == tiers - 1 else v0 + way * rf["len"] * c
            r = r0
            for i, w in enumerate(rf["wids"]):
                a, b = sorted((v0, v1))
                B.pl("M-PANL", [P(*q) for q in PR._rect(r, a, r + w, b)])
                for k in (1, 2):
                    if w > ROOF_W * k / 3 + 60:
                        B.line("M-RIBS", P(r + ROOF_W * k / 3, a), P(r + ROOF_W * k / 3, b))
                m = next(p["mark"] for p in rf["pieces"] if abs(p["wid"] - w) < 1)
                room = w if flat else B.h(99)
                high = B.h(99) if flat else w
                size = next((h for h in (2.5, 2.0, 1.6) if room >= B.h(h * 0.66 * len(m) + 0.4) and high >= B.h(h * 1.15)), None)
                if size and ROOF_W / sc < 8 and i % 5 and i < len(rf["wids"]) - 1:
                    pass                                    # нягт бол 5 хавтан тутамд, сүүлийнхийг заавал
                elif size:
                    B.text("M-MARK", m, P(r + w / 2, v0 + (v1 - v0) * 0.3), size)
                else:
                    lost.append(m)
                r += w
        at, mid = e + (ridge - e) * (0.62 if tiers == 1 else 0.42), r0 + rf["R"] / 2 + ROOF_W * 0.05
        q, tip = P(mid, at + way * B.h(6)), P(mid, at - way * B.h(6))
        B.line("A-ANNO-SYMB", q, tip)
        for d in (-1, 1):
            B.line("A-ANNO-SYMB", tip, P(mid + d * B.h(1.2), at - way * B.h(3.5)))
        B.text("A-ANNO-TEXT", f"i = {S['slope'] * 100:.0f}%", P(mid + B.h(9 if flat else 4), at), 2.5)
    if rf["n"] == 2:
        B.pl("M-TRIM", [P(*q) for q in PR._rect(r0, short / 2 - 150, r0 + rf["R"], short / 2 + 150)])
    n = S["L"] if flat else S["B"]
    dash = B.h(3)
    for a, b in (((0 - t, -t), (n + t, -t)), ((n + t, -t), (n + t, short + t)), ((n + t, short + t), (-t, short + t)), ((-t, short + t), (-t, -t))):      # ханын гадна ирмэг доор нь
        L = math.dist(a, b)
        for k in range(int(L // (dash * 1.6)) + 1):
            p, q = k * dash * 1.6 / L, min(1.0, (k * dash * 1.6 + dash) / L)
            if p < 1:
                B.line("F-PATT", P(a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p), P(a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q))
    # Хэмжээс, тэнхлэг
    X0, X1 = (x0 + r0, x0 + r0 + rf["R"]) if flat else (x0 + lo, x0 + hi)
    Y0, Y1 = (lo, hi) if flat else (r0, r0 + rf["R"])

    def Q(u, v):
        return (u, v)
    zb = Y0 - B.h(2)
    F._chain(B, [X0] + [x0 + x for x in S["xs"]] + [X1], True, zb, zb - B.h(5), Q)
    F._chain(B, [X0, X1], True, zb, zb - B.h(12), Q)
    xb = X0 - B.h(2)
    F._chain(B, [Y0] + S["ys"] + [Y1], False, xb, xb - B.h(5), Q)
    F._chain(B, [Y0, Y1], False, xb, xb - B.h(12), Q)
    for k, x in enumerate(S["xs"]):
        B.line("A-GRID", (x0 + x, Y0 - B.h(1)), (x0 + x, zb - B.h(15)))
        PR._bubble(B, (x0 + x, zb - B.h(19)), str(k + 1))
    for k, y in enumerate(S["ys"]):
        B.line("A-GRID", (X0 - B.h(1), y), (xb - B.h(17), y))
        PR._bubble(B, (xb - B.h(21), y), PR.AXIS_LETTERS[k % len(PR.AXIS_LETTERS)])
    _title(B, f"Дээврийн хавтангийн байршил  М 1:{sc}", (X0 + X1) / 2, zb - B.h(29))
    y = PR._table(B, X1 + B.h(8), Y1 - B.h(8), "Дээврийн хавтан", [("Үзүүлэлт", 40), ("Утга", 44)], [
        ("Зузаан", f"{S['tr']} мм, {CORES[S['core']][0]}"), ("Налуу", f"{S['slope'] * 100:.0f}% ({math.degrees(math.atan(S['slope'])):.1f}°)"), ("Хавтангийн урт", f"{rf['len']:.0f} мм"),
        ("Уртын залгаас", f"{tiers - 1}, давхцал {LAP:.0f} мм" if tiers > 1 else "залгаасгүй"), ("Тоо", f"{len(rf['pieces'])} ш"), ("Талбай", f"{sum(p['area'] for p in rf['pieces']):.1f} м²"),
        ("Цухуйлт, карниз / хажуу", f"{S['over']:.0f} / {S['verge']:.0f} мм")])
    for i, s in enumerate(["Тасархай шугам: доорх ханын гадна ирмэг.", "Сум: ус урсах чиглэл.", "Дээврийн нүх, салхивч, цасны", "хаалтыг тусад нь зааж өгнө."]):
        B.text("A-ANNO-TABL", s, (X1 + B.h(8), y - B.h(6 + 5 * i)), 2.5, align="l")
    B.lost = lost
    return B


def section_sheet(S, sc, x0):
    """Огтлол 1-1: нуруунд хөндлөн. Метал рам нь бүдүүвч."""
    B, t = PR.Builder(sc), S["t"]
    flat = S["along"] == "x"
    n, H = (S["B"], S["H"]) if flat else (S["L"], S["H"])
    ax = [(v, PR.AXIS_LETTERS[k % len(PR.AXIS_LETTERS)]) for k, v in enumerate(S["ys"])] if flat else [(v, str(k + 1)) for k, v in enumerate(S["xs"])]
    k, tv = S.get("slope") or 0.0, S["tr"] * math.hypot(1, S.get("slope") or 0.0)
    low, high = ("front", "back") if flat else ("left", "right")
    base = ax[0][0]

    def z_at(v):
        if S["roof"] == "none":
            return H
        return H + k * (min(v + t, n + t - v) if S["roof"] == "gable" else v + t)

    def pl(layer, pts, hatch=None):
        B.pl(layer, [(x0 + x, z) for x, z in pts], True, hatch)
    core = ("M-CORE", "ANSI31", 0.45 * sc)
    # огтлох хавтгай: хамгийн эхний цонхоор
    cut = None
    for s in (low, high):
        for o in S["ops"].get(s, []):
            if o["type"] == "window" and cut is None:
                m = (o["u0"] + o["u1"]) / 2
                cut = length(S, s) - m if F._flip(s) else m
    win = None
    for s, a, b, top in ((low, -t, 0.0, H), (high, n, n + t, profile(S, high)[0][1])):
        zs = [0.0]
        for o in sorted(S["ops"].get(s, []), key=lambda o: o["z0"]):
            m = length(S, s) - cut if cut is not None and F._flip(s) else cut
            if cut is not None and o["u0"] < m < o["u1"] and o["z0"] >= zs[-1]:
                zs += [o["z0"], o["z1"]]
                pl("M-OPNG", PR._rect(a + (b - a) * 0.35, o["z0"], a + (b - a) * 0.65, o["z1"]))
                win = win or ((a + b) / 2, o["z0"])
        zs.append(top)
        for z0, z1 in zip(zs[0::2], zs[1::2]):
            if z1 - z0 > 1:
                pl("M-PANL", PR._rect(a, z0, b, z1), core)
    if S["roof"] != "none":
        e0, e1 = -t - S["over"], n + t + S["over"]
        halves = [(e0, n / 2 - GAP), (e1, n / 2 + GAP)] if S["roof"] == "gable" else [(e0, e1)]

        def under(v):
            return H + k * ((v + t) if S["roof"] == "shed" or v <= n / 2 else (n + t - v))
        for a, b in halves:
            pl("M-PANL", [(a, under(a)), (b, under(b)), (b, under(b) + tv), (a, under(a) + tv)], core)
            run = abs(b - a) - S["over"] - t
            m = max(1, math.ceil(run / GIRT))
            way = 1 if b > a else -1
            for j in range(m + 1):              # дам нуруу
                v = a + way * (S["over"] + t + 60 + (run - 180) * j / m)
                pl("M-STEL", PR._rect(v - 35, under(v) - 170, v + 35, under(v) - 6))
            p0, p1 = a + way * (S["over"] + t), b
            pl("M-STEL", [(p0, under(p0) - 180), (p1, under(p1) - 180), (p1, under(p1) - 480), (p0, under(p0) - 480)])
    for v in (ax[0][0], ax[-1][0]):             # захын багана
        a = v - 100 if S.get("steel") else (v if v < n / 2 else v - 200)
        pl("M-STEL", PR._rect(a, 0, a + 200, z_at(v) - (480 if S["roof"] != "none" else 200)))
    if S["dir"] == "v":
        for a in (0.0, n - 80):
            for j in range(int(H // GIRT) + 1):
                pl("M-STEL", PR._rect(a, j * GIRT + 20, a + 80, j * GIRT + 100))
    for z in S.get("floors") or []:
        pl("F-OUTL", PR._rect(0, z - 200, n, z))
    # шал, цоколь, газар
    pl("F-OUTL", PR._rect(0, -120, n, 0), ("A-WALL-HATCH", "ANSI31", 0.6 * sc))
    for a, b in ((-t + 20, 280), (n - 280, n + t - 20)):
        pl("F-OUTL", PR._rect(a, -max(600, S["ground"] + 400), b, -FOOT))
    for a, b in ((-t - S["over"] - B.h(4), -t + 20), (n + t - 20, n + t + S["over"] + B.h(4))):
        B.line("F-GRND", (x0 + a, -S["ground"]), (x0 + b, -S["ground"]))

    def Q(u, z):
        return (x0 + u, z)
    zb = -max(600, S["ground"] + 400) - B.h(2)
    F._chain(B, [-t] + [v for v, _ in ax] + [n + t], True, zb, zb - B.h(5), Q)
    F._chain(B, [-t, n + t], True, zb, zb - B.h(12), Q)
    for v, s in ax:
        B.line("A-GRID", Q(v, z_at(v) + tv + B.h(2)), Q(v, zb - B.h(15)))
        PR._bubble(B, Q(v, zb - B.h(19)), s)
    xl = -t - (S["over"] if S["roof"] != "none" else 0) - B.h(18)
    F._chain(B, [-S["ground"], 0.0, H], False, xl, xl - B.h(5), Q)
    xr, last = n + t + (S["over"] if S["roof"] != "none" else 0) + B.h(6), -1e9
    top = max(z_at(v) for v in (0, n / 2, n)) + (tv if S["roof"] != "none" else 0)
    for z in sorted({-S["ground"], 0.0, H, top} | set(S.get("floors") or [])):
        if z - last >= B.h(5.5) or z == 0:
            last = z
            if z == -S["ground"] and S["ground"] < B.h(5.5):
                last = -1e9
                continue
            B.line("A-ANNO-SYMB", Q(xr - B.h(3), z), Q(xr + B.h(1.5), z))
            PR._level(B, Q(xr, z), F._fmt(z))
    # дэталийн дуудлага
    names = dict((k_, nm) for k_, nm, _ in details(S))
    spots = {"base": (-t / 2, 0.0, -9, 5), "joint": (n + t / 2, float(S["cw"]) if S["dir"] == "h" else min(1000.0, H * 0.3), 9, 4), "eave": (-t / 2, H, -9, 12), "ridge": (n / 2, z_at(n / 2) + tv / 2, 12, 10)}
    if win:
        spots["window"] = (win[0], win[1], -9 if win[0] < n / 2 else 9, 5)
    for key, (v, z, dx, dz) in spots.items():
        if key not in names:
            continue
        r, no = max(B.h(2.5), 260), f"{list(names).index(key) + 1}"
        c = (v + B.h(dx) + (B.h(3) if dx > 0 else -B.h(3)), z + B.h(dz))
        B.circle("A-ANNO-SYMB", Q(v, z), r)
        d = math.hypot(c[0] - v, c[1] - z)
        B.line("A-ANNO-SYMB", Q(v + (c[0] - v) * r / d, z + (c[1] - z) * r / d), Q(c[0] - (c[0] - v) * B.h(3) / d, c[1] - (c[1] - z) * B.h(3) / d))
        B.circle("A-ANNO-SYMB", Q(*c), B.h(3))
        B.text("A-ANNO-SYMB", no, Q(*c), 2.5)
    zt = S["floors"][0] * 0.55 if S.get("floors") else H * 0.45
    B.text("A-ANNO-TEXT", "Метал рам: бүдүүвч", Q(n / 2, zt), 3.0)
    B.text("A-ANNO-TEXT", "огтлолын хэмжээг инженер тогтооно", Q(n / 2, zt - B.h(5)), 2.5)
    _title(B, f"Огтлол 1-1  М 1:{sc}", x0 + n / 2, zb - B.h(29))
    PR._table(B, x0 + xr + B.h(20), top - B.h(2), "Дэталийн жагсаалт", [("№", 10), ("Дэталь, М 1:10", 74)], [(str(i + 1), nm) for i, (_, nm, _) in enumerate(details(S))])
    return B


# ---------- Дэталь, М 1:10 ----------
LEGEND = {1: "Ханын сэндвич хавтан", 2: "Метал багана, хөндлөвч (инженерийн зургаар)", 3: "Өөрөө өрөмддөг шураг, EPDM зайлагчтай", 4: "Битүүмжлэх тууз", 5: "Эрдэс хөвөн чигжээс эсвэл угсралтын хөөс",
          6: "Өнгөт ган тууз 0.5 мм", 7: "Тулгуур булан, анкертай", 8: "Бетон цоколь, ус тусгаарлагчтай", 9: "Цонх, хаалганы хүрээ", 10: "Дээврийн сэндвич хавтан", 11: "Дээврийн дам нуруу (инженерийн зургаар)",
          12: "Ус зайлуулах ховил, тогтоогчтой", 13: "Нүхний тулгуур хөндлөвч"}


class _Det:
    """Дэталийн зурагч: жинхэнэ мм, (ox, oy)-оор шилжинэ."""

    def __init__(self, B, S, ox=0.0, oy=0.0):
        self.B, self.S, self.ox, self.oy, self.used = B, S, ox, oy, set()

    def p(self, q):
        return (self.ox + q[0], self.oy + q[1])

    def poly(self, layer, pts, hatch=None, closed=True):
        self.B.pl(layer, [self.p(q) for q in pts], closed, hatch)

    def rect(self, layer, a, b, c, d, hatch=None):
        self.poly(layer, PR._rect(a, b, c, d), hatch)

    def line(self, layer, a, b):
        self.B.line(layer, self.p(a), self.p(b))

    def panel(self, *pts):
        self.poly("M-PANL", list(pts) if len(pts) > 1 else pts[0], ("M-CORE", "ANSI31", 5.0))

    def steel(self, a, b, c, d):
        self.rect("M-STEL", a, b, c, d, ("M-STEL", "SOLID", 1))

    def concrete(self, a, b, c, d):
        self.rect("F-OUTL", a, b, c, d, ("A-WALL-HATCH", "_USER_X", 9.0))

    def fill(self, a, b, c, d):
        self.rect("M-SEAL", a, b, c, d, ("M-SEAL", "_USER_X", 1.6))

    def tape(self, a, b, c, d):
        self.rect("M-SEAL", a, b, c, d, ("M-SEAL", "SOLID", 1))

    def trim(self, *pts):
        self.poly("M-TRIM", list(pts), None, False)

    def screw(self, a, b):
        """a: толгой, b: үзүүр."""
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        self.line("M-FAST", a, b)
        self.poly("M-FAST", [(a[0] - uy * 11, a[1] + ux * 11), (a[0] + uy * 11, a[1] - ux * 11), (a[0] + uy * 11 - ux * 6, a[1] - ux * 11 - uy * 6), (a[0] - uy * 11 - ux * 6, a[1] + ux * 11 - uy * 6)], ("M-FAST", "SOLID", 1))

    def call(self, n, at, to):
        r = self.B.h(2.8)
        d = max(1.0, math.dist(at, to))
        self.used.add(n)
        self.B.circle("A-ANNO-TEXT", self.p(to), r)
        self.B.text("A-ANNO-TEXT", str(n), self.p(to), 2.5)
        self.line("A-ANNO-TEXT", (to[0] + (at[0] - to[0]) / d * r, to[1] + (at[1] - to[1]) / d * r), at)
        self.B.circle("A-ANNO-TEXT", self.p(at), self.B.h(0.5))

    def dim(self, a, b, off, vert=False):
        """Хэвтээ: a, b нь x, off = (хэмжих z, шугамын z). Босоо: a, b нь z, off = (хэмжих x, шугамын x)."""
        small = b - a < self.B.h(8)
        if vert:
            self.B.dim(self.p((off[0], a)), self.p((off[0], b)), self.p((off[1], (a + b) / 2)), self.p((off[1] - self.B.h(2.3), b + self.B.h(4))) if small else None)
        else:
            self.B.dim(self.p((a, off[0])), self.p((b, off[0])), self.p(((a + b) / 2, off[1])), self.p((b + self.B.h(4.5), off[1] + self.B.h(2.3))) if small else None)

    def note(self, s, at, size=2.5):
        self.B.text("A-ANNO-TEXT", s, self.p(at), size)


def _d_base(D):
    t = D.S["t"]
    D.concrete(-t + 20, -330, 280, -FOOT)
    D.panel(PR._rect(-t, 0, 0, 430))
    D.rect("M-STEL", 8, 0, 208, 430)
    D.steel(0, 0, 8, 110), D.steel(8, -FOOT, 95, -FOOT + 8)
    D.line("M-FAST", (55, 6), (55, -110))
    D.tape(-t + 30, -FOOT, -10, 0)
    D.screw((-t - 2, 70), (45, 70))
    D.trim((-t - 2, 55), (-t - 2, -14), (-t - 32, -26), (-t - 32, -46))
    D.line("F-GRND", (-t - 190, -10 - D.S["ground"]), (-t + 20, -10 - D.S["ground"]))
    D.dim(-t, 0, (430, 480))
    D.call(1, (-t / 2, 330), (-t - 130, 360)), D.call(3, (-t - 6, 70), (-t - 130, 130)), D.call(6, (-t - 32, -36), (-t - 130, 20)), D.call(2, (110, 300), (330, 330))
    D.call(7, (70, -4), (330, 90)), D.call(4, (-t * 0.4, -5), (330, 180)), D.call(8, (180, -230), (380, -180))
    PR._level(D.B, D.p((340, 0)), "±0.000")


def _tongue(D, x0, x1, y):
    """Хоёр хавтангийн түгжээ y дээр: хоёр иштэй."""
    w = x1 - x0
    D.poly("M-PANL", [(x0, y - 14), (x0 + w * 0.12, y - 14), (x0 + w * 0.16, y + 18), (x0 + w * 0.26, y + 18), (x0 + w * 0.3, y - 8), (x1 - w * 0.3, y - 8), (x1 - w * 0.26, y + 18),
                      (x1 - w * 0.16, y + 18), (x1 - w * 0.12, y - 14), (x1, y - 14)], None, False)


def _d_joint(D):
    t, h = D.S["t"], D.S["dir"] == "h"
    D.panel(PR._rect(-t, -330, 0, 330))
    _tongue(D, -t, 0, 0)
    D.tape(-t * 0.26, 14, -t * 0.16, 20)
    if h:
        D.steel(0, -330, 10, 330), D.rect("M-STEL", 10, -330, 190, 330), D.steel(190, -330, 200, 330)
        zs = (-100, 100)
    else:
        D.steel(0, -330, 6, 330), D.rect("M-STEL", 6, -330, 100, 330)
        zs = (-100, 100)
    for z in zs:
        D.screw((-t - 2, z), (45, z))
    D.dim(-100, 100, (-t - 4, -t - 90), True)
    D.dim(-t, 0, (-330, -380))
    D.call(1, (-t / 2, 240), (-t - 130, 270)), D.call(4, (-t * 0.2, 17), (330, 40)), D.call(3, (30, 100), (330, 160)), D.call(2, (60, -240), (330, -220))
    D.note("1 хавтанд эгнээ бүрт 3 шураг, алхам 400", (60, 400))


def _d_end(D):
    """Хэвтээ хавтангийн төгсгөлийн завсар баганын дээр (хэвтээ огтлол, доод тал нь гадна)."""
    t, g = D.S["t"], GAP / 2
    D.panel(PR._rect(-420, -t, -g, 0)), D.panel(PR._rect(g, -t, 420, 0))
    D.tape(-95, 0, -40, 5), D.tape(40, 0, 95, 5)
    D.steel(-100, 5, 100, 15), D.steel(-4, 15, 4, 185), D.steel(-100, 185, 100, 195)
    D.fill(-g, -t, g, 0)
    for x in (-60, 60):
        D.screw((x, -t - 2), (x, 40))
    D.trim((-105, -t - 14), (-95, -t - 3), (-75, -t - 3), (-65, -t - 16), (65, -t - 16), (75, -t - 3), (95, -t - 3), (105, -t - 14))
    D.dim(-g, g, (-t - 20, -t - 90))
    D.dim(-t, 0, (-420, -470), True)
    D.call(1, (-300, -t / 2), (-330, 90)), D.call(2, (60, 190), (230, 200)), D.call(4, (80, 3), (230, 90)), D.call(5, (0, -t * 0.6), (-200, 130)), D.call(6, (-65, -t - 12), (-230, -t - 90)), D.call(3, (60, -t - 6), (260, -t - 90))
    D.note("гадна тал", (330, -t - 40))


def _d_girt(D):
    """Босоо хавтан хөндлөвчид (босоо огтлол)."""
    t = D.S["t"]
    D.panel(PR._rect(-t, -300, 0, 300))
    D.tape(0, -60, 5, 60)
    D.steel(5, -70, 11, 70), D.steel(11, 64, 90, 70), D.steel(11, -70, 90, -64)
    D.rect("M-STEL", 90, -300, 290, 300)
    D.screw((-t - 2, 0), (45, 0))
    D.dim(-t, 0, (-300, -350))
    D.call(1, (-t / 2, 200), (-t - 120, 230)), D.call(3, (-t - 6, 0), (-t - 120, 60)), D.call(4, (3, 45), (380, 130)), D.call(2, (60, -67), (380, -120))
    D.note("хөндлөвчийн алхмыг инженер тогтооно", (60, 360))


def _d_corner(D):
    t = D.S["t"]
    D.panel(PR._rect(-t, -t, 430, 0)), D.panel(PR._rect(-t, GAP / 2, 0, 400))
    D.fill(-t, 0, 0, GAP / 2)
    D.steel(5, 5, 205, 15), D.steel(101, 15, 109, 195), D.steel(5, 195, 205, 205)
    D.tape(20, 0, 190, 5)
    D.screw((60, -t - 2), (60, 45)), D.screw((160, -t - 2), (160, 45))
    D.screw((-t - 2, 100), (25, 100))
    D.steel(0, 60, 5, 205)
    D.trim((-t - 3, 140), (-t - 3, -t - 3), (130, -t - 3))
    D.dim(-t, 0, (400, 450))
    D.dim(-t, 0, (430, 500), True)
    D.call(1, (330, -t / 2), (330, 90)), D.call(2, (180, 200), (330, 240)), D.call(5, (-t / 2, 5), (-t - 130, 40)), D.call(6, (-t - 3, -t / 2), (-t - 130, -t / 2 - 40)), D.call(3, (60, -t - 6), (60, -t - 100))
    D.note("гадна тал", (300, -t - 50))


def _d_window(D):
    t = D.S["t"]
    m = -t / 2
    D.panel(PR._rect(-t, -300, 0, -14)), D.panel(PR._rect(-t, 364, 0, 600))
    D.steel(4, -100, 84, -94), D.steel(4, -20, 84, -14), D.steel(4, -94, 10, -20), D.steel(78, -94, 84, -20)
    D.steel(4, 364, 84, 370), D.steel(4, 444, 84, 450), D.steel(4, 370, 10, 444), D.steel(78, 370, 84, 444)
    D.rect("M-OPNG", m - 35, 0, m + 35, 65), D.rect("M-OPNG", m - 35, 285, m + 35, 350)
    D.line("M-OPNG", (m - 12, 65), (m - 12, 285)), D.line("M-OPNG", (m + 12, 65), (m + 12, 285))
    D.fill(m - 30, -12, m + 30, 0), D.fill(m - 30, 350, m + 30, 362)
    D.trim((m - 35, 4), (-t - 40, -8), (-t - 40, -30)), D.trim((-t - 3, 430), (-t - 3, 356), (-t - 28, 350)), D.trim((-t - 3, 356), (m - 35, 356))
    D.trim((m + 35, -3), (95, -3), (95, -110)), D.trim((m + 35, 353), (95, 353), (95, 460))
    D.screw((-t - 2, -60), (35, -60)), D.screw((-t - 2, 405), (35, 405))
    D.dim(-t, 0, (-300, -350))
    D.call(9, (m + 20, 320), (230, 280)), D.call(13, (60, 447), (230, 480)), D.call(6, (95, 380), (230, 380)), D.call(5, (m + 10, -6), (230, 60)), D.call(1, (-t / 2, 540), (-t - 120, 560))
    D.call(3, (-t - 6, -60), (-t - 120, -110)), D.call(6, (-t - 40, -20), (-t - 120, 60))


def _d_jamb(D):
    """Хаалганы хажуу (хэвтээ огтлол, доод тал нь гадна)."""
    t = D.S["t"]
    D.panel(PR._rect(-420, -t, -14, 0))
    D.steel(-114, 4, -108, 104), D.steel(-20, 4, -14, 104), D.steel(-108, 4, -20, 10), D.steel(-108, 98, -20, 104)
    m = -t / 2
    D.rect("M-OPNG", 0, m - 40, 70, m + 40), D.rect("M-OPNG", 74, m - 22, 400, m + 22)
    D.fill(-12, m - 35, 0, m + 35)
    D.trim((-90, -t - 3), (-5, -t - 3), (-5, m - 40)), D.trim((-5, m + 40), (-5, 110), (-60, 110))
    D.screw((-65, -t - 2), (-65, 45))
    D.tape(-105, 0, -30, 4)
    D.dim(-t, 0, (-420, -470), True)
    D.call(1, (-300, -t / 2), (-320, 100)), D.call(13, (-60, 101), (-190, 190)), D.call(9, (40, m + 20), (140, 110)), D.call(5, (-6, m + 20), (50, 190)), D.call(6, (-70, -t - 3), (-170, -t - 90)), D.call(3, (-65, -t - 6), (30, -t - 100))
    D.note("гадна тал", (300, -t - 40))


def _slab(D, a, b, z):
    """Дээврийн хавтан a..b, доод ирмэг нь z(v)."""
    tv = D.S["tr"] * math.hypot(1, D.S["slope"])
    D.panel([(a, z(a)), (b, z(b)), (b, z(b) + tv), (a, z(a) + tv)])
    return tv


def _purlin(D, v, z):
    """C хэлбэрийн дам нуруу, дээд тавцан нь z(v)."""
    top = z(v) - 5
    D.steel(v - 35, top - 160, v - 29, top), D.steel(v - 29, top - 6, v + 35, top), D.steel(v - 29, top - 160, v + 35, top - 154)


def _d_eave(D):
    S, t = D.S, D.S["t"]
    k, over = S["slope"], min(S["over"], 350.0)

    def z(v):
        return k * (v + t)
    steep = k > 0.3
    a, b, low = -t - over, 220.0 if steep else 330.0, -270.0 if steep else -360.0
    tv = _slab(D, a, b, z)
    D.panel(PR._rect(-t, low, 0, -12))
    D.poly("M-SEAL", [(-t, -12), (0, -12), (0, z(0)), (-t, 0)], ("M-SEAL", "_USER_X", 1.6))
    _purlin(D, 90, z)
    D.poly("M-STEL", [(20, z(20) - 172), (b, z(b) - 172), (b, z(b) - 182), (20, z(20) - 182)], ("M-STEL", "SOLID", 1))
    D.rect("M-STEL", 5, low, 205, z(20) - 185)
    D.screw((90, z(90) + tv + 2), (90, z(90) - 45))
    D.trim((a + 40, z(a) + tv + 3), (a - 4, z(a) + tv), (a - 4, z(a) - 12), (a + 30, z(a) - 12))
    zg = z(a) + tv * 0.55
    D.trim((a - 8, zg), (a - 8, zg - 95), (a - 118, zg - 95), (a - 118, zg - 5), (a - 108, zg - 5))
    D.screw((-t - 2, -200), (40, -200))
    D.dim(-t, 0, (low, low - 50))
    D.B.dim(D.p((a, z(a))), D.p((-t, z(a))), D.p(((a - t) / 2, -110)))
    D.call(10, (190, z(190) + tv / 2), (200, z(200) + tv + 110)), D.call(3, (90, z(90) + tv + 6), (60, z(60) + tv + 110)), D.call(6, (a - 4, z(a) + tv - 10), (a + 20, z(a) + tv + 110)), D.call(12, (a - 60, zg - 95), (a - 90, zg - 200))
    D.call(11, (120, z(120) - 8), (420, -60)), D.call(5, (-t * 0.4, -5), (420, 30)), D.call(1, (-t / 2, low + 40), (-t - 130, low + 30)), D.call(2, (150, low + 30), (330, low + 30))


def _d_ridge(D):
    S = D.S
    k = S["slope"]

    def z(v):
        return -k * abs(v)
    tv = _slab(D, -430, -GAP, z)
    _slab(D, GAP, 430, z)
    D.poly("M-SEAL", [(-GAP, z(GAP)), (GAP, z(GAP)), (GAP, z(GAP) + tv), (-GAP, z(GAP) + tv)], ("M-SEAL", "_USER_X", 1.6))
    for v in (-150, 150):
        _purlin(D, v, z)
        D.screw((v, z(v) + tv + 2), (v, z(v) - 45))
    D.trim((-270, z(270) + tv + 28), (-262, z(262) + tv + 45), (0, tv + 48), (262, z(262) + tv + 45), (270, z(270) + tv + 28))
    D.trim((-110, z(110) - 3), (0, -3), (110, z(110) - 3))
    D.dim(-GAP, GAP, (z(GAP), -110))
    D.call(6, (120, tv + 48 + (z(262) - 3) * 120 / 262), (130, tv + 150)), D.call(5, (0, tv * 0.6), (-90, tv + 150)), D.call(10, (330, z(330) + tv / 2), (380, tv + 110)), D.call(3, (-150, z(150) + tv + 6), (-260, tv + 130)), D.call(11, (150, z(150) - 160), (330, z(150) - 230)), D.call(6, (-90, z(90) - 3), (-60, -230))


def _d_verge(D):
    S, t = D.S, D.S["t"]
    v, tr = min(S["verge"], 300.0), S["tr"]
    a = -t - v
    D.panel(PR._rect(-t, -330, 0, -12)), D.panel(PR._rect(a, 0, 400, tr))
    for x in (a + 40, a + 373, a + 706):
        if x < 360:
            D.poly("M-PANL", [(x - 30, tr), (x - 14, tr + 38), (x + 14, tr + 38), (x + 30, tr)], ("M-CORE", "ANSI31", 5.0))
    D.fill(-t, -12, 0, 0)
    D.rect("M-STEL", 5, -165, 400, -5)
    D.steel(0, -110, 5, -6)
    D.screw((-t - 2, -70), (30, -70))
    D.trim((a + 95, tr + 45), (a - 4, tr + 45), (a - 4, -14), (a + 30, -14))
    D.screw((a + 40, tr + 46), (a + 40, tr - 25))
    D.dim(-t, 0, (-330, -380))
    D.B.dim(D.p((a, 0)), D.p((-t, 0)), D.p(((a - t) / 2, -110)))
    D.call(10, (150, tr / 2), (200, tr + 130)), D.call(6, (a - 4, tr / 2), (a - 110, tr / 2 + 60)), D.call(3, (a + 40, tr + 50), (a + 70, tr + 140)), D.call(5, (-t / 2, -6), (480, 40)), D.call(11, (250, -150), (480, -110)), D.call(1, (-t / 2, -270), (-t - 130, -280))


def _d_seam(D):
    """Дээврийн хавтангийн хажуугийн уулзвар, дам нуруунд бэхлэх (дам нурууны дагуух огтлол)."""
    tr = D.S["tr"]
    D.panel(PR._rect(-450, 0, 0, tr)), D.panel(PR._rect(0, 0, 450, tr))
    _tr = [(-30, 0), (-14, 38), (14, 38), (30, 0)]
    for x in (-333, 0, 333):
        D.poly("M-PANL", [(x + p, tr + q) for p, q in _tr], ("M-CORE", "ANSI31", 5.0))
        D.screw((x, tr + 41), (x, -45))
    D.trim((-44, tr + 3), (-32, tr + 3), (-16, tr + 42), (16, tr + 42), (32, tr + 3))
    D.tape(-6, tr * 0.3, 0, tr * 0.7)
    D.rect("M-STEL", -450, -165, 450, -5), D.line("M-STEL", (-450, -11), (450, -11)), D.line("M-STEL", (-450, -159), (450, -159))
    D.dim(-333, 0, (tr + 45, tr + 90)), D.dim(0, 333, (tr + 45, tr + 90))
    D.dim(0, tr, (-450, -500), True)
    D.call(10, (200, tr / 2), (560, tr / 2)), D.call(4, (-3, tr / 2), (-170, -260)), D.call(3, (333, -30), (420, -260)), D.call(11, (100, -90), (150, -260))


def _d_lap(D):
    """Дээврийн хавтангийн уртын залгаас, налуугийн дагуу. Зүүн тал нь карниз."""
    tr = D.S["tr"]
    D.panel(PR._rect(-480, 0, 0, tr)), D.panel([(0, 0), (430, 0), (430, tr + 6), (-LAP, tr + 6), (-LAP, tr + 1), (0, tr + 1)])
    D.tape(-LAP + 30, tr, -LAP + 60, tr + 6), D.tape(-60, tr, -30, tr + 6)
    D.steel(-60, -10, 100, -5), D.rect("M-STEL", -60, -165, 100, -10)
    D.screw((-30, tr + 9), (-30, -45)), D.screw((60, tr + 9), (60, -45))
    D.dim(-LAP, 0, (tr + 8, tr + 70))
    D.call(10, (250, tr / 2), (300, tr + 110)), D.call(4, (-LAP + 45, tr + 3), (-LAP - 60, tr + 110)), D.call(3, (60, -30), (260, -80)), D.call(11, (20, -150), (260, -180))
    D.note("доод хавтангийн 300 мм-т дээд хуудас үлдээж дүүргэгчийг зүснэ", (-20, -240))


def details(S):
    """[(түлхүүр, нэр, зурагч)] энэ барилгад хэрэгтэй дэталиуд."""
    h, ops = S["dir"] == "h", [o["type"] for s in S["sides"] for o in S["ops"].get(s, [])]
    out = [("base", "Цоколийн зангилаа", _d_base), ("joint", "Хавтангийн түгжээ" + (" (босоо огтлол)" if h else " (хэвтээ огтлол)"), _d_joint)]
    out.append(("end", "Төгсгөлийн завсар, баганад", _d_end) if h else ("girt", "Хөндлөвчид бэхлэх", _d_girt))
    if S["B"]:
        out.append(("corner", "Гадна булан", _d_corner))
    if "window" in ops:
        out.append(("window", "Цонхны дээд, доод", _d_window))
    if "door" in ops or "gate" in ops:
        out.append(("jamb", "Хаалганы хажуу", _d_jamb))
    if S["roof"] != "none":
        out.append(("eave", "Карниз", _d_eave))
        if S["roof"] == "gable":
            out.append(("ridge", "Нуруу", _d_ridge))
        out += [("verge", "Дээврийн хажуу ирмэг", _d_verge), ("seam", "Дээврийн хавтангийн уулзвар", _d_seam)]
        if roof(S)["tiers"] > 1:
            out.append(("lap", "Дээврийн уртын залгаас", _d_lap))
    return out


def detail_sheets(S, x0):
    """М 1:10 дэталь, хуудсанд 6 (3 x 2). Сүүлийн хуудсанд материалын жагсаалт."""
    sc, ds, out = 10, details(S), []
    cw, ch = 1270.0, 1080.0
    groups = [ds[i:i + 6] for i in range(0, len(ds), 6)]
    used = set()
    if len(groups[-1]) > 5:
        groups.append([])
    for g, group in enumerate(groups):
        B = PR.Builder(sc)
        for i, (_, name, fn) in enumerate(group):
            C = PR.Builder(sc)
            fn(_Det(C, S))
            bb = PR._bbox(C.ops)
            cx, cy = x0 + (i % 3 + 0.5) * cw, -(i // 3) * ch - 0.5 * ch
            D = _Det(B, S, cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2 + 45)
            fn(D)
            used |= D.used
            _title(B, f"{ds.index(group[i]) + 1}. {name}  М 1:{sc}", cx, cy - ch / 2 + 50, 3.0)
        if g == len(groups) - 1:
            k = len(group)
            col = max(0, k - 3)
            tx, ty = (x0 + col * cw + 60, -ch - 130) if k > 0 else (x0, -100)
            PR._table(B, tx, ty, "Дэталийн материал", [("№", 10), ("Материал", 100)], [(str(n), s) for n, s in LEGEND.items() if n in used], row_mm=6)
        out.append(B)
        x0 += 3 * cw + 15000
    return out


def cut_sheets(S, rows, x0):
    """Зүсэлтийн карт: зүсэлттэй марк бүр хэмжээстэй. Гадна талаас харсан, босоо хавтанг хэвтүүлж зурна (зүүн тал = доод ирмэг)."""
    cut = [r for r in rows if r["cut"]]
    if not cut:
        return []
    far = max(r["len"] for r in cut)
    sc = next((s for s in (25, 50, 75, 100, 125, 150) if far / s <= 98), 150)
    rh = S["cw"] / sc + 27
    per = max(1, int(212 // rh)) * 3
    per = math.ceil(len(cut) / math.ceil(len(cut) / per))       # хуудсуудад тэнцүү: сүүлд ганц зураг үлдэхгүй
    out = []
    for g in range(0, len(cut), per):
        B = PR.Builder(sc)
        for i, r in enumerate(cut[g:g + per]):
            p = r["p"]
            ox, oy = x0 + B.h(20 + 128 * (i % 3)), -B.h(rh * (i // 3 + 1) - 14)

            def P(s, t):
                return (ox + s, oy + t)
            loops = [[(s - p["at"][0], t - p["at"][1]) for s, t in lp] for lp in p["loops"]]
            for lp in loops:
                B.pl("M-PANL", [P(*q) for q in lp])
            pts = [q for lp in loops for q in lp]
            F._chain(B, _apart([q[0] for q in pts]), True, 0.0, -B.h(5), P)
            F._chain(B, _apart([q[1] for q in pts]), False, 0.0, -B.h(5), P)
            B.text("A-ANNO-TEXT", f"{r['mark']}: {r['len']:.0f}x{r['wid']:.0f}, {r['n']} ш", P(r["len"] / 2, r["wid"] + B.h(4)), 3.0)
        out.append((B, sc))
        x0 += B.h(400) + 15000
    return out


def _apart(vals):
    out = []
    for v in sorted(vals):
        if not out or v - out[-1] >= 10:
            out.append(v)
    return out


def table_sheets(S, rows, ps, rf, x0):
    """Хавтангийн түүвэр, захиалгын урт, дагалдах материал, тэмдэглэл."""
    B = PR.Builder(1)
    out, x, y = [], x0, 0.0
    cols = [("Марк", 13), ("Урт", 15), ("Өргөн", 14), ("Тоо", 11), ("м²", 16), ("Жин, кг", 17), ("Тайлбар", 32)]
    lines = [(r["mark"], f"{r['len']:.0f}", f"{r['wid']:.0f}", str(r["n"]), f"{r['area']:.2f}", f"{r['kg']:.0f}", r["note"]) for r in rows]
    walls, roofs = [r for r in rows if r["kind"] == "wall"], [r for r in rows if r["kind"] == "roof"]
    for name, q in (("Хана", walls), ("Дээвэр", roofs), ("Нийт", rows)):
        if q and (name != "Нийт" or roofs):
            lines.append((name, "", "", str(sum(r["n"] for r in q)), f"{sum(r['area'] for r in q):.1f}", f"{sum(r['kg'] for r in q):.0f}", ""))
    per, col = 37, 0

    def flush():
        nonlocal B, col, x, x0
        out.append(B)
        x0 += 385 + 15000
        B, col, x = PR.Builder(1), 0, x0
    chunks = [lines[i:i + per] for i in range(0, len(lines), per)]
    for i, chunk in enumerate(chunks):
        if col == 3:
            flush()
        PR._table(B, x, y, "Хавтангийн түүвэр" + (f" ({i + 1}/{len(chunks)})" if len(chunks) > 1 else ""), cols, chunk, row_mm=5.6)
        x += 126
        col += 1
    if col == 3:
        flush()
    y = 0.0
    for kind, name in (("wall", "Захиалах урт, ханын хавтан"), ("roof", "Захиалах урт, дээврийн хавтан")):
        got, short, bins = order(S, ps, kind)
        if not got:
            continue
        full = S["cw"] if kind == "wall" else ROOF_W
        area = sum(v * n for v, n in got) * full / 1e6
        shown = got if len(got) <= 12 else got[:11] + [(None, sum(n for _, n in got[11:]))]
        y = PR._table(B, x, y, name, [("Урт, мм", 24), ("Өргөн, мм", 24), ("Тоо, ш", 20), ("м²", 24)], [
            (f"{v:.0f}" if v else "бусад", f"{full:.0f}", str(n), f"{(v * n if v else sum(a * c for a, c in got[11:])) * full / 1e6:.1f}") for v, n in shown] + [("Нийт", "", str(sum(n for _, n in got)), f"{area:.1f}")], row_mm=6)
        y -= 14
    if col == 2:                     # баруун талд дагалдах материал багтахгүй бол дараагийн хуудас
        flush()
        y = 0.0
    else:
        x += 100
        y = 0.0
    y = PR._table(B, x, y, "Дагалдах материал", [("Нэр", 78), ("Нэгж", 14), ("Цэвэр", 18), ("Захиалах", 20)], [(n, u, f"{v:.0f}", f"{w:.0f}") for n, u, v, w in extras(S, ps, rf)], row_mm=6)
    core = CORES[S["core"]]
    notes = [f"Ханын хавтан: {S['t']} мм, {core[0]}, ажлын өргөн {S['cw']} мм, {'хэвтээ' if S['dir'] == 'h' else 'босоо'} угсралт, 0.5 мм ган хуудас."]
    notes += [f"Дулаалгын эсэргүүцэл (зөвхөн дүүргэгч): хана R≈{S['t'] / 1000 / core[3]:.1f}" + (f", дээвэр R≈{S['tr'] / 1000 / core[3]:.1f}" if rf else "") + f" м²·К/Вт, λ={core[3]}."]
    if S["color"]:
        notes.append("Гадна өнгө: " + (S["color"] if S["color"].startswith("RAL") else F.COLORS[S["color"]][0].lower() + ", RAL кодыг дээжээр сонгоно") + ".")
    notes += ["м², жин нь нүх, налуу зүсэлт хассан цэвэр хэмжээ. Захиалгын м² нь бүтэн өргөнөөр.", "2 м-ээс богино хэсгүүдийг нэг хавтангаас зүсэхээр нийлүүлсэн.",
              f"Хөндлөвч, дам нурууны алхмыг {GIRT:.0f} мм гэж авч шургийг тоолсон.", "Захиалахын өмнө барилгын хэмжээг газар дээр нь шалгана."]
    if S["assumed"]:
        notes.append("Хэлээгүй тул JARVIS сонгосон: " + ", ".join(S["assumed"]) + ".")
    if core[4]:
        notes.append(f"{core[0]} шатамхай дүүргэгч: галын шаардлагыг мэргэжлийн байгууллагаар шалгуулна.")
    notes.append(ENGINEER)
    y -= 8
    for s in notes:
        for line in PR._wrap(s, 78):
            B.text("A-ANNO-TABL", line, (x, y), 2.5, align="l")
            y -= 4.5
        y -= 1.5
    out.append(B)
    return out


# ---------- Иж бүрдэл ----------
def _box(B):
    """Зургийн хүрээ, хэмжээсийн бичгийг оруулаад."""
    boxes = [PR._bbox(B.ops)] + [b for _, b in PR.text_boxes(B.ops)]
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def _fit(make, x0):
    for sc in SCALES:
        B = make(sc, x0)
        b = _box(B)
        if (b[2] - b[0]) / sc <= PR.VIEW[2] - PR.VIEW[0] - 4 and (b[3] - b[1]) / sc <= PR.VIEW[3] - PR.VIEW[1] - 4:
            break
    return B, sc


def build(S, project="", author="JARVIS"):
    """jarvis_acadpro.build-тэй ижил бүтэцтэй иж бүрдэл + "metal": түүвэр."""
    PR.LAYERS.update(LAYERS)
    PR._COLORS.update(COLORS)
    ps, rf = pieces(S), roof(S)
    everything = ps + (rf["pieces"] if rf else [])
    rows = schedule(S, everything)
    made, x0, lost = [], 0.0, []

    def add(title, B, sc):
        nonlocal x0
        made.append((title, B, sc))
        x0 = max(PR._bbox(B.ops)[2], x0 + (PR.VIEW[2] - PR.VIEW[0]) * sc) + 15000 + (PR.VIEW[2] - PR.VIEW[0]) * sc / 2
    todo = list(S["sides"])
    short = {s: name_of(S, s).split(" (")[0].replace("Фасад ", "") for s in todo}
    while todo:
        take = todo[:2]
        B, sc = _fit(lambda c, x: side_sheet(S, take, ps, c, x), x0)
        one, sc1 = _fit(lambda c, x: side_sheet(S, take[:1], ps, c, x), x0)
        if len(take) == 1 or (sc > 100 and sc1 < sc):          # хоёулаа жижигхэн гарвал тус тусад нь
            take, B, sc = take[:1], one, sc1
        lost += B.lost
        add("Хавтангийн хуваалт" + (" " + ", ".join(short[s] for s in take) if S["B"] else ""), B, sc)
        todo = todo[len(take):]
    if rf:
        B, sc = _fit(lambda c, x: roof_sheet(S, rf, c, x), x0)
        lost += B.lost
        add("Дээврийн хавтан", B, sc)
    if S["B"]:
        add("Огтлол 1-1", *_fit(lambda c, x: section_sheet(S, c, x), x0))
    ds = detail_sheets(S, x0)
    for i, B in enumerate(ds):
        add("Бэхэлгээний дэталь" + (f" {i + 1}" if len(ds) > 1 else ""), B, 10)
    cs = cut_sheets(S, rows, x0)
    for i, (B, sc) in enumerate(cs):
        add("Зүсэлтийн карт" + (f" {i + 1}" if len(cs) > 1 else ""), B, sc)
    ts = table_sheets(S, rows, everything, rf, x0)
    for i, B in enumerate(ts):
        add("Хавтангийн тоо, материал" + (f" {i + 1}" if len(ts) > 1 else ""), B, 1)
    sheets, model, bad = [], [], []
    for k, (title, B, sc) in enumerate(made):
        bb = _box(B)
        info = {"project": project or title_of(S), "sheet_title": title, "scale": f"1:{sc}" if sc > 1 else "-", "sheet": f"{k + 1}/{len(made)}", "date": date.today().strftime("%Y.%m.%d"), "author": author}
        sheets.append({"name": f"{k + 1:02d} {title}"[:31], "center": ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2), "sc": sc, "paper": PR.title_block(info), "bbox": bb, "ops": B.ops, "scale": info["scale"]})
        model += B.ops
        bad += PR.text_overlaps([o for o in B.ops])
    res = {"model": model, "sheets": sheets, "sc": made[0][2], "types": {}, "rgb": dict(COLORS), "describe": f"{len(sheets)} хуудас, {total(S, rows)}"}
    res["checks"] = checks(S, ps, rf, rows, lost)
    res["checks"].append(("warn" if bad else "pass", "Бичиг давхцаагүй", f"{len(bad)} бичиг ойрхон ({', '.join(bad[:3])})" if bad else "зөв"))
    res["metal"] = {"rows": rows, "pieces": everything, "roof": rf}
    return res


def title_of(S):
    size = f"{S['L'] / 1000:g}x{S['B'] / 1000:g}x{S['H'] / 1000:g}" if S["src"] == "size" and S["B"] else f"{S['W0'] / 1000:g}x{S['D0'] / 1000:g}" if S["src"] == "plan" else f"{S['L'] / 1000:g}x{S['H'] / 1000:g}"
    return f"Сэндвич хавтан, {size} м"


def total(S, rows):
    out = []
    for kind, name in (("wall", "ханын"), ("roof", "дээврийн")):
        q = [r for r in rows if r["kind"] == kind]
        if q:
            out.append(f"{name} {sum(r['n'] for r in q)} хавтан {sum(r['area'] for r in q):.1f} м²")
    return ", ".join(out) + f", {sum(r['kg'] for r in rows) / 1000:.1f} т"


def wall_area(S, side):
    """Бүрэх талбай (нүх хассан), мм²: хавтангуудын нийлбэрийг үүнтэй тулгана."""
    prof = profile(S, side)
    a = sum((u1 - u0) * (z0 + z1) / 2 for (u0, z0), (u1, z1) in zip(prof, prof[1:]))
    return a - sum((o["u1"] - o["u0"]) * (o["z1"] - o["z0"]) for o in S["ops"].get(side, []))


def checks(S, ps, rf, rows, lost=()):
    out = [("warn", "Конструкцийн тооцоо", "хийгээгүй: зузаан, алхам, шургийн тоог инженер батална")]
    need, have = sum(wall_area(S, s) for s in S["sides"]) / 1e6, sum(p["area"] for p in ps)
    gaps = 0.0
    if S["dir"] == "h":
        for s in S["sides"]:
            for u, _ in axes(S, s):
                if span_of(S, s)[0] + 500 < u < span_of(S, s)[1] - 500:
                    gaps += GAP * (top_at(S, s, u) - sum(o["z1"] - o["z0"] for o in S["ops"].get(s, []) if o["u0"] < u < o["u1"]))
    else:
        for z in cuts_v(S):
            for s in S["sides"]:
                a, b = span_of(S, s)
                gaps += GAP * sum(1 for i in range(200) if top_at(S, s, a + (b - a) * (i + 0.5) / 200) > z) * (b - a) / 200
    off = abs(need - gaps / 1e6 - have)
    out.append(("fail" if off > max(0.3, need * 0.004) else "pass", "Хавтан ханыг бүрэн бүрхсэн", f"хана {need:.1f} м², хавтан {have:.1f} м², завсар {gaps / 1e6:.1f} м²"))
    bad = [o for s in S["sides"] for o in S["ops"].get(s, []) if o["u0"] < span_of(S, s)[0] or o["u1"] > span_of(S, s)[1] or o["z1"] > min(top_at(S, s, o["u0"]), top_at(S, s, o["u1"]))]
    out.append(("fail" if bad else "pass", "Цонх, хаалга хананд багтсан", f"{len(bad)} нүх хананаас гарсан" if bad else "багтсан"))
    if S.get("dropped"):
        out.append(("fail", "Хэлсэн цонх, хаалга бүгд орсон", "; ".join(S["dropped"])))
    hit = [f"{t} ({F.SIDE_MN[s]})" for s in S["sides"] for o in S["ops"].get(s, []) for u, t in axes(S, s) if o["u0"] - 50 < u < o["u1"] + 50 and span_of(S, s)[0] + 500 < u < span_of(S, s)[1] - 500]
    if hit:
        out.append(("warn", "Нүх баганын тэнхлэгтэй давхцаагүй", "багана огтолсон: тэнхлэг " + ", ".join(dict.fromkeys(hit)) + ". Баганыг инженер шилжүүлнэ"))
    far = max((p["len"] for p in ps + (rf["pieces"] if rf else [])), default=0)
    out.append(("fail" if far > 14000 else "warn" if far > 12000 + GAP else "pass", "Хавтангийн урт ≤ 12 м (тээвэр)", f"хамгийн урт {far:.0f} мм"))
    thin = sorted({p["mark"] for p in ps if p["wid"] < THIN or any(min(c[3] - c[2], c[5] - c[4]) < THIN and max(c[3] - c[2], c[5] - c[4]) < THIN and c[1] - c[0] > 400 for c in p["cells"])}, key=lambda m: int(m[1:]))
    out.append(("warn" if thin else "pass", f"{THIN:.0f} мм-ээс нарийн зүсэм алга", ", ".join(thin[:8]) + ": тээвэр, угсралтад хугарч болзошгүй" if thin else "зөв"))
    if rf:
        deg, lim = math.degrees(math.atan(S["slope"])), 8 if rf["tiers"] > 1 else 5
        out.append(("pass" if deg >= lim - 0.01 else "warn", f"Дээврийн налуу ≥ {lim}° (үйлдвэрлэгчийн заавар)", f"{deg:.1f}°" + (", уртын залгаастай" if rf["tiers"] > 1 else "")))
    elif S["B"]:
        out.append(("warn", "Дээврийн хавтан", {"flat": "хавтгай дээвэр тул хавтангаар зураагүй", "hip": "дөрвөн налуу дээвэр тул хавтангаар зураагүй"}.get(S.get("plan_roof"), "ороогүй")))
    if lost:
        out.append(("warn", "Хавтан бүр дээр марк бичигдсэн", f"{len(lost)} жижиг хэсэгт багтаагүй: {', '.join(dict.fromkeys(lost))} (зүсэлтийн картад бий)"))
    if S["src"] == "plan" and not S.get("steel"):
        out.append(("warn", "Планы хана", "энэ план тоосгон ханатай; гадна ханыг сэндвич хавтангаар солиод зурсан, планыг өөрчлөөгүй"))
    return out


def describe(S, rows):
    """Урьдчилж харуулах цонхны тайлбар."""
    core = CORES[S["core"]]
    n = {k: sum(o["type"] == k for s in S["sides"] for o in S["ops"].get(s, [])) for k in ("gate", "door", "window")}
    lines = [f"{title_of(S)}: {total(S, rows)}.", f"Хана {S['t']} мм {core[0]}, өргөн {S['cw']} мм, {'хэвтээ' if S['dir'] == 'h' else 'босоо'} угсралт."]
    if S["roof"] != "none":
        lines.append(f"Дээвэр {S['tr']} мм, {'хоёр' if S['roof'] == 'gable' else 'нэг'} налуу, {S['slope'] * 100:.0f}%.")
    ops = ", ".join(f"{n[k]} {name}" for k, name in (("gate", "том хаалга"), ("door", "хүний хаалга"), ("window", "цонх")) if n[k])
    lines.append(f"Нүх: {ops or 'байхгүй'}." + (" Багтаагүй: " + "; ".join(S["dropped"]) + "." if S.get("dropped") else ""))
    if S["assumed"]:
        lines.append("Та хэлээгүй тул миний сонгосон: " + ", ".join(S["assumed"]) + ".")
    return "\n".join(lines + [ENGINEER])


NAME = "Сэндвич хавтан"
XLSX = "havtan_tuuver.xlsx"
HELP = ("Өөрчлөх бол: \"havtangiig bosoo bolgo\", \"havtangiin zuzaaniig 100 mm bolgo\", \"havtangiig PIR bolgo\", \"havtangiin urgun 1190 bolgo\", \"deeveriin havtangiin naluug 15% bolgo\".")
ASK = ("Барилгын хэмжээг хэлээрэй: урт x өргөн x өндөр, метрээр. Жишээ: \"24x12x6 aguulahiin sendvich havtangiin zurag zur, 2 haalga 4x4, 6 tsonh 3x1\". "
       "Эсвэл JARVIS-ийн зурсан планаа AutoCAD-д нээгээд \"sendvich havtangiin zurag gargaa\" гэж бичээрэй.")


def write_xlsx(S, res, path):
    """Үйлдвэрт, нийлүүлэгчид явуулах жагсаалт."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb, rows = Workbook(), res["metal"]["rows"]
    ws = wb.active
    ws.title = "Түүвэр"

    def table(ws, head, lines):
        ws.append(head)
        for c in ws[ws.max_row]:
            c.font = Font(bold=True)
        for r in lines:
            ws.append(r)
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(10, min(48, max(len(str(c.value or "")) for c in col) + 2))
    table(ws, ["Марк", "Хаана", "Урт, мм", "Өргөн, мм", "Тоо, ш", "Цэвэр м²", "Жин, кг", "Тайлбар"],
          [[r["mark"], "Хана" if r["kind"] == "wall" else "Дээвэр", round(r["len"]), round(r["wid"]), r["n"], round(r["area"], 2), round(r["kg"], 1), r["note"]] for r in rows])
    n = ws.max_row
    ws.append(["Нийт", "", "", "", f"=SUM(E2:E{n})", f"=SUM(F2:F{n})", f"=SUM(G2:G{n})", ""])
    lines = []
    for kind, name, t in (("wall", "Ханын хавтан", S["t"]), ("roof", "Дээврийн хавтан", S["tr"])):
        full = S["cw"] if kind == "wall" else int(ROOF_W)
        lines += [[name, f"{t} мм, {CORES[S['core']][0]}", v, full, k, round(v * k * full / 1e6, 2)] for v, k in order(S, res["metal"]["pieces"], kind)[0]]
    table(wb.create_sheet("Захиалах урт"), ["Хавтан", "Төрөл", "Урт, мм", "Өргөн, мм", "Тоо, ш", "м²"], lines)
    table(wb.create_sheet("Дагалдах"), ["Нэр", "Нэгж", "Цэвэр", "Захиалах"], [[a, b, round(c, 1), d] for a, b, c, d in extras(S, res["metal"]["pieces"], res["metal"]["roof"])])
    wb.save(str(path))
    return path
