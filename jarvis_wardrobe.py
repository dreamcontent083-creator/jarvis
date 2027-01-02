"""JARVIS: таазанд тулсан хувцасны шүүгээ: хэсэгчлэл, дэлгээс, тавилгачинд өгөх хэмжээст зураг, рендерийн өгөгдөл.

plan["closet"] = True бол айлын хувцасны шүүгээ бүр таазанд тулна; түүнгүй зурагт өмнөх h=2100 шүүгээ хэвээр.
Хэсэгчлэл нэг л газар, kit()-д: дэлгээс, хэмжээст зураг, рендер гурвуулаа үүнээс. Доороос дээш: цоколь, хаалгатай доод шүүгээ,
модон шургуулганы зурвас, таазанд тулсан өндөр хаалгатай дээд шүүгээ (хоёр шат өлгүүр, дээд нь доош татдаг), таазны зурвас.
u: тавилгын өөрийнх нь уртын дагуу, v: ханаас өрөө рүү, z: шалнаас. Бүх хэмжээ мм.
"""
import math
import re

T, KICK, FILL, BAND, GAP = 18, 80, 40, 200, 3      # хавтан, цоколь, таазны зурвас, шургуулганы нүүр, нүүр хоорондын завсар
WIDE = 940                                         # хэсгийн хамгийн их өргөн: 18 мм тавиур 900 мм-ээс урт бол хотойно
DOOR = 20                                          # хаалганы зузаан (18) + 2 мм зай: их биеийн гүн = D - 20
BASE, LOW = (300, 520), 2300                       # доод хаалганы өндрийн хязгаар; үүнээс нам өрөөнд h=2100 шүүгээ хэвээр
SPLIT, LOFT = 2700, 260                            # үүнээс дээш үлдсэн зай LOFT-оос их бол тусдаа антресоль
RAIL_TOP, DROP, LONG = 2600, 780, 1450             # татдаг саваа хамгийн ихдээ; богино, урт хувцсанд хэрэгтэй өндөр
DEEP = 550                                         # үүнээс нарийн шүүгээнд хувцас хөндлөн өлгөгдөхгүй: тавиуртай

HEALTH = [
    ("draw", "Таазанд тулсан шүүгээний хэмжээст зураг", "huvtsasnii shuugeenii hemjeest zurag zur", {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "files": "pdf"}),
    ("draw", "Хувцасны шүүгээг нам болгох", "shuugeeg namhan bolgo", {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "changed": "closet", "sheets": 15}),
    ("blender", "Таазанд тулсан шүүгээ, хаалттай ба нээлттэй", "huvtsasnii shuugeeg neelttei haalttai render hii turgen",
     {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "files": "png"}),
]

OWN = ["хувцасны шүүг", "хувцасны шкаф", "хувцасны өлгүүр", "гардероб", "huvtsasnii shuug", "huvtsasni shuug", "huvcasnii shuug", "huvtsasnii shkaf", "garderob", "wardrobe", "closet"]
CASE = ["шүүгээ", "shuugee", "shuuge", "шкаф", "shkaf", "shkap"]
OTHER = ["гал тогоо", "галтогоо", "gal togoo", "galtogoo", "gal togo", "kitchen", "орны шүүг", "ornii shuug", "номын", "nomiin", "угаалтуур", "ugaaltuur", "цахилгаан", "tsahilgaan",
         "дэлгүүр", "delguur", "оффис", "office", "ofis"]
REACH = ["таазанд", "таазтай", "тааз хүртэл", "таазны", "тааз руу", "taazand", "taaz hurtel", "taaztai", "taaz ruu", "taaz hurt", "дээш хүртэл", "deesh hurtel"]
BACK = ["намхан", "namhan", "namuuhan", "2100", "2.1", "өмнөх шиг", "umnuh shig", "omnoh shig", "хуучнаар", "huuchnaar"]
OPEN = ["нээлттэй", "neelttei", "neeltei", "нээгээд", "neegeed", "онгорхой", "ongorhoi", "дотор талыг", "dotor taliig", "доторх", "dotorh"]
SHUT = ["хаалттай", "haalttai", "haaltai", "битүү", "bituu"]
RENDER = ["рендер", "render", "blender", "блендер"]
DRAW = ["зураг", "зургийг", "zurag", "zurgiig", "zurgaa"]
SIZED = ["хэмжээс", "хэмжэс", "hemjees", "hemjes", "хэмжээтэй", "hemjeetei", "hemjetei", "огтлол", "ogtlol", "тавилгачин", "tavilgachin", "дотор хуваа", "dotor huvaa"]

CUT = ["эсгэ", "esge", "нугас", "nugas", "ирмэг", "irmeg", "18мм", "18mm", "18 мм", "18 mm"]      # хавтангийн эсгэлт: jarvis_joinery-ийн ажил


def request(c, has):
    """{'do': 'draw' | 'render' | 'tall' | 'low', ...}, хувцасны шүүгээний тухай биш бол None."""
    if re.search(r"\d\s*[*xх×]\s*\d", c) or has(OTHER + CUT) or not (has(OWN) or has(CASE) and has(REACH + OPEN + SHUT + BACK)):
        return None
    if has(RENDER):
        return {"do": "render", "open": [v for v, w in ((False, SHUT), (True, OPEN)) if has(w)] or [False, True]}
    if has(SIZED) and has(DRAW):
        return {"do": "draw", "cad": has(["autocad", "автокад", "autokad", "dwg"])}
    if has(["болго", "bolgo", "хий", "hii", "соль", "soli", "сунга", "sunga"]):
        if has(BACK):
            return {"do": "low"}
        if has(REACH):
            return {"do": "tall"}
    return None


# ---------- Хэсэгчлэл ----------
def bays(L, D=600):
    """Тэнцүү хэсгүүд, 470-940 мм."""
    n = max(1, math.ceil((L - 1) / WIDE))
    return [(round(L * i / n), round(L * (i + 1) / n)) for i in range(n)]


def kit(L, H, D=600):
    """H: таазны цэвэр өндөр. None: өрөө нам тул таазанд тулсан шүүгээ тохирохгүй."""
    if H < LOW or L < 450:
        return None
    top = H - FILL
    loft = SPLIT if top - SPLIT >= LOFT else None
    end = loft or top
    low = max(BASE[0], min(BASE[1], int(round((end - KICK - BAND - 1860) / 10.0)) * 10))
    base = KICK + low
    band = base + BAND
    lo, hi = band + T, end - T
    up = min(hi - 60, RAIL_TOP)
    out, spans = [], bays(L, D)
    for i, (a, b) in enumerate(spans):
        q = {"a": a, "b": b, "doors": 2 if b - a >= 650 else 1, "rails": [], "shelves": [], "lift": None}
        half = (up - lo) / 2
        if D < DEEP:
            n = max(2, round((hi - lo) / 350))
            q.update(kind="shelf", shelves=[lo + (hi - lo) * k / n for k in range(1, n)])
        elif len(spans) > 1 and i == len(spans) - 1 and hi - lo >= LONG + 60:
            r = lo + LONG
            q.update(kind="long", rails=[r], shelves=[r + 80] if hi - r - 80 >= 200 else [])
        elif half >= DROP:
            q.update(kind="double", rails=[round(lo + half - 10), up], lift=up)
        else:
            q.update(kind="single", rails=[min(up, lo + 1150)], shelves=[min(up, lo + 1150) + 80] if hi - lo - 1230 >= 200 else [])
        out.append(q)
    return {"L": L, "H": H, "D": D, "kick": KICK, "base": base, "band": band, "loft": loft, "end": end, "top": top, "bays": out}


def flip(q):
    """Толин дүрс: дэлгээсэнд эсрэг чиглэлд зурагддаг (дээд, доод) хананы шүүгээг өрөөнөөс харсан шигээр."""
    return dict(q, bays=[dict(s, a=q["L"] - s["b"], b=q["L"] - s["a"]) for s in q["bays"][::-1]])


def height(plan):
    """Энэ зургийн таазанд тулсан шүүгээний өндөр (тааз хүртэл), үгүй бол None."""
    import jarvis_elev as EL
    import jarvis_harmony as HM
    if not plan.get("closet") or plan.get("purpose", "house") not in HM.HOME:
        return None
    H = EL.ceiling_z(plan)
    return H if H >= LOW else None


def label(plan, name, L=None, D=None):
    """Түүвэр, жагсаалтад бичих нэр; өөрчлөх шаардлагагүй бол None."""
    import jarvis_modern
    H = height(plan) if name == "_wardrobe" and plan else None
    return f"Хувцасны шүүгээ, таазанд, h={H}" if H else jarvis_modern.label(plan, name, L, D)


def of_wall(w, a, b, ceil):
    """Дэлгээсний хананд байгаа шүүгээний хэсэгчлэл. Налуу таазтай хана, таазанд тулаагүй зурагт None."""
    if not w.get("closet") or w.get("lean"):
        return None
    return kit(b - a, ceil, next((d for p, q, d in w.get("closets") or () if abs(p - a) < 2 and abs(q - b) < 2), 600))


def faces(q):
    """Нүүрнүүд: [(u0, z0, u1, z1, 'base' | 'band' | 'door' | 'loft')], завсаргүй хэмжээгээр."""
    out = []
    for s in q["bays"]:
        a, b, n = s["a"], s["b"], s["doors"]
        cols = [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]
        out += [(p, q["kick"], r, q["base"], "base") for p, r in cols] + [(a, q["base"], b, q["band"], "band")]
        out += [(p, q["band"], r, q["end"], "door") for p, r in cols]
        out += [(p, q["loft"], r, q["top"], "loft") for p, r in cols] if q["loft"] else []
    return out


def handles(q):
    """Бариул: [(u, z, u, z)], босоо нь хаалганых, хэвтээ нь шургуулганых."""
    out = []
    for a, z0, b, z1, kind in faces(q):
        s = next(s for s in q["bays"] if s["a"] - 1 <= a and b <= s["b"] + 1)
        u = b - 45 if a < s["a"] + 1 else a + 45                  # хос хаалганых голдоо
        if kind == "band":
            out.append(((a + b) / 2 - 100, (z0 + z1) / 2, (a + b) / 2 + 100, (z0 + z1) / 2))
        elif kind == "door":
            out.append((u, 1000, u, 1400))
        else:
            out.append((u, z1 - 190, u, z1 - 60) if kind == "base" else (u, z0 + 50, u, z0 + 150))
    return out


def cases(q):
    """Тусдаа хийгдэх их биеүүд: [{'kind', 'a', 'b', 'z0', 'z1', 'bay', 'shelves': [доод гадаргын z], 'split'}]. Өндөр шүүгээг нэг биеэр өрөөнд босгож болохгүй тул давхарлана."""
    out = []
    for s in q["bays"]:
        out.append({"kind": "low", "a": s["a"], "b": s["b"], "z0": q["kick"], "z1": q["band"], "bay": s, "shelves": [(q["kick"] + q["base"]) / 2], "split": q["base"] - T / 2})
        out.append({"kind": s["kind"], "a": s["a"], "b": s["b"], "z0": q["band"], "z1": q["end"], "bay": s, "shelves": s["shelves"], "split": None})
        if q["loft"]:
            out.append({"kind": "loft", "a": s["a"], "b": s["b"], "z0": q["loft"], "z1": q["top"], "bay": s, "shelves": [], "split": None})
    return out


def panels(q):
    """Их биеийн хавтангууд (хаалгагүй): [(u0, u1, v0, v1, z0, z1, үүрэг)]. Дотоод хуваалт, огтлол, 3D зураг, рендерт нэг эх."""
    d, out = q["D"] - DOOR, [(0, q["L"], 0, q["D"] - 70, 0, q["kick"], "kick"), (0, q["L"], 0, q["D"], q["top"], q["H"], "fill")]
    for c in cases(q):
        a, b, z0, z1 = c["a"], c["b"], c["z0"], c["z1"]
        out += [(a, a + T, 0, d, z0, z1, "case"), (b - T, b, 0, d, z0, z1, "case"), (a + T, b - T, 0, 4, z0, z1, "back"),
                (a + T, b - T, 4, d, z0, z0 + T, "case"), (a + T, b - T, 4, d, z1 - T, z1, "case")]
        out += [(a + T, b - T, 4, d, c["split"], c["split"] + T, "case")] if c["split"] else []
        out += [(a + T, b - T, 4, d - 20, z, z + T, "shelf") for z in c["shelves"]]
    return out


def cabs(q):
    """Их бие бүрийг 18 мм хавтангийн эсгэлтийн тооцоонд (jarvis_cutlist.cab) өгөх утгууд. Цоколь, таазны зурвасыг доод, дээд биед тооцно."""
    out = []
    for c in cases(q):
        s, low, last = c["bay"], c["kind"] == "low", c["z1"] == q["top"]
        row = {"name": NAMES[c["kind"]], "W": c["b"] - c["a"], "H": c["z1"] - c["z0"] + (q["kick"] if low else 0), "D": q["D"], "kick": q["kick"] if low else 0,
               "fronts": [("doors", s["doors"], None)] + ([("drawer", BAND)] if low else []), "shelves": [z - c["z0"] + (q["kick"] if low else 0) for z in c["shelves"]],
               "rods": [z - c["z0"] for z in s["rails"]] if c["kind"] == s["kind"] else [], "filler": FILL if last else 0}
        if s["lift"] and c["kind"] == s["kind"]:
            row["notes"] = ("Дээд саваа нь доош татдаг механизм: загвараа сонгоод бэхлэх өндрийг зааврыг нь үзэж тогтооно.",)
        out.append(row)
    return out


# ---------- Дэлгээс ----------
def elev(pl, ln, q, at, face):
    """Ханын дэлгээсэнд: at(u) → дэлгээсний u."""
    a, b = sorted((at(0), at(q["L"])))
    pl(a, 0, b, q["H"])
    if not face:
        return
    ln((a, q["kick"]), (b, q["kick"]))
    ln((a, q["top"]), (b, q["top"]))
    for u0, z0, u1, z1, _ in faces(q):
        p, r = sorted((at(u0), at(u1)))
        pl(p, z0, r, z1)
    for u0, z0, u1, z1 in handles(q):
        ln((at(u0), z0), (at(u1), z1))


def scene(q):
    """Рендерт: метрээр."""
    m = lambda v: round(v / 1000.0, 4)
    return {"kick": m(q["kick"]), "base": m(q["base"]), "band": m(q["band"]), "end": m(q["end"]), "top": m(q["top"]), "loft": q["loft"] and m(q["loft"]), "H": m(q["H"]),
            "panels": [[m(v) for v in p[:6]] + [p[6]] for p in panels(q)], "faces": [[m(v) for v in f[:4]] + [f[4]] for f in faces(q)], "handles": [[m(v) for v in h] for h in handles(q)],
            "bays": [{"a": m(s["a"]), "b": m(s["b"]), "kind": s["kind"], "doors": s["doors"], "rails": [m(z) for z in s["rails"]], "lift": s["lift"] and m(s["lift"]),
                      "shelves": [m(z) for z in s["shelves"]]} for s in q["bays"]]}


# ---------- Планаас олох ----------
def find(plan):
    """[{'n', 'room', 'side', 'level', 'idx', 'wall', 'a', 'b', 'D', 'ceil', 'kit'}]; таазанд тулаагүй зурагт ч тулсан хувилбараар. Тохирохгүй бол kit=None."""
    import jarvis_elev as EL
    import jarvis_light as LT
    plan, out = dict(plan, closet=True), []
    ceil = EL.ceiling_z(plan)
    for t in EL.collect(plan, LT.furniture_fn(plan)):
        for name, a, b, face in t["wall"]["items"]:
            if name == "_wardrobe" and face:
                q = of_wall(t["wall"], a, b, ceil)
                out.append({"n": t["n"], "room": t["room"], "side": t["side"], "level": t["level"], "idx": t["idx"], "wall": t["wall"], "a": a, "b": b, "D": q["D"] if q else 600, "ceil": ceil, "kit": q})
    return out


def pick(got, c="", kinds=()):
    """Нэрлэсэн дэлгээс, өрөөний төрлийн (jarvis_render3d.wanted) шүүгээ; нэрлээгүй бол бүгд. Ижил хэмжээтэйг нэг удаа: 'same' нь өрөөнүүд."""
    import jarvis_elev as EL
    nums, out = EL.numbers(c), {}
    rows = [w for w in got if w["n"] in nums] or [w for w in got if any(has_zone(w["room"], k) for k in kinds)] or got
    for w in rows:
        if w["kit"]:
            out.setdefault((round(w["b"] - w["a"]), w["D"], w["ceil"]), dict(w, same=[]))["same"].append(w["room"])
    return list(out.values())


def has_zone(room, zone):
    import jarvis_elev as EL
    import jarvis_finish as FN
    name = re.sub(r"^\d+\s*", "", room)
    return FN.zone({"purpose": "house"}, EL._kind(name), name) == zone


# ---------- Хэмжээст зураг ----------
NAMES = {"low": "Доод шүүгээ, хаалга + шургуулга", "double": "Дээд шүүгээ, хоёр шат өлгүүр", "long": "Дээд шүүгээ, урт хувцасны", "single": "Дээд шүүгээ, нэг шат өлгүүр",
         "shelf": "Дээд шүүгээ, тавиуртай", "loft": "Антресоль"}
RAIL = 25                                         # хувцасны савааны диаметр


def units(q):
    """(нэгжүүд, жагсаалтын мөрүүд): их бие бүр, ижлийг нэг дугаараар."""
    got, seen, rows = [], {}, []
    for c in cases(q):
        key = (c["kind"], round(c["b"] - c["a"]), round(c["z1"] - c["z0"]))
        if key not in seen:
            seen[key] = len(seen) + 1
            rows.append([seen[key], NAMES[c["kind"]], key[1], q["D"], key[2], 0])
        rows[seen[key] - 1][-1] += 1
        got.append({"kind": c["kind"], "no": seen[key], "box": (c["a"], c["b"], 0, q["D"] - DOOR, c["z0"], c["z1"])})
    return got, [tuple(r) for r in rows]


def _rails(q):
    return [(s["a"] + T, s["b"] - T, z, z == s["lift"]) for s in q["bays"] for z in s["rails"]]


def _front(D, q, x, title):
    import jarvis_kitchen3d as K
    import jarvis_elev as EL
    h, L = D.B.h, q["L"]
    pl = lambda *r: D.pl(K.F, EL._rc(*r))
    D.line(K.FT, (x - h(3), 0), (x + L + h(3), 0))
    D.line(K.FT, (x - h(3), q["H"]), (x + L + h(3), q["H"]))
    elev(pl, lambda a, b: D.line(K.F, a, b), q, lambda u: x + u, True)
    K._chain(D, [x] + [x + f[2] for f in faces(q) if f[4] == "door"], 0, -h(8), total=-h(15))
    K._chain(D, [0, q["kick"], q["base"], q["band"]] + ([q["loft"]] if q["loft"] else []) + [q["top"], q["H"]], x, x - h(9), True, x - h(17))
    K._title(D, title, x, q["H"] + h(6))


def _inside(D, q, x):
    """Хаалгагүй, дотоод хуваалт: өлгүүр, тавиур, хувцас өлгөх цэвэр өндөр."""
    import jarvis_kitchen3d as K
    import jarvis_elev as EL
    h, L = D.B.h, q["L"]
    D.line(K.FT, (x - h(3), 0), (x + L + h(3), 0))
    D.line(K.FT, (x - h(3), q["H"]), (x + L + h(3), q["H"]))
    for a, b, _, _, z0, z1, role in panels(q):
        if role != "back":
            D.pl(K.F, EL._rc(x + a, z0, x + b, z1))
    for s in q["bays"]:
        c, lo, line = x + (s["a"] + s["b"]) / 2, q["band"] + T, x + s["b"] - T - h(3)
        D.text(K.TX, "Шургуулга", (c, (q["base"] + q["band"]) / 2), 2.0)
        D.text(K.TX, "Гутал, цүнх", (c, q["kick"] + 50 + h(1)), 2.0)
        below = lo
        for z in s["rails"]:
            D.pl(K.F, EL._rc(x + s["a"] + T, z - RAIL / 2, x + s["b"] - T, z + RAIL / 2))
            D.text(K.TX, "Татдаг өлгүүр" if z == s["lift"] else "Урт хувцас" if s["kind"] == "long" else "Богино хувцас", (c - h(3.5), (below + z) / 2), 2.0)
            D.dim((line, below), (line, z), (line, (below + z) / 2), None)
            below = z
        if s["kind"] in ("long", "single") and s["shelves"]:
            D.text(K.TX, "Хайрцаг, цүнх", (c, (s["shelves"][-1] + T + q["end"] - T) / 2), 2.0)
        if q["loft"]:
            D.text(K.TX, "Улирлын", (c, (q["loft"] + q["top"]) / 2), 2.0)
    K._chain(D, [x] + [x + s["b"] for s in q["bays"]], 0, -h(8), total=-h(15))
    K._title(D, "Дотоод хуваалт (хаалгагүй)", x, q["H"] + h(6))


def _cut_bay(q):
    return next((s for s in q["bays"] if s["lift"]), q["bays"][0])


def _section(D, q, x):
    """Татдаг өлгүүртэй (байхгүй бол эхний) хэсгийн голоор: x нь ханын нүүр, өрөө зүүн тийш."""
    import jarvis_kitchen3d as K
    import jarvis_elev as EL
    h, d, s = D.B.h, q["D"], _cut_bay(q)
    rc = lambda v0, z0, v1, z1, cut=True: D.pl(K.FT if cut else K.F, EL._rc(x - v1, z0, x - v0, z1))
    D.line(K.FT, (x, 0), (x, q["H"]))
    D.line(K.FT, (x - d - h(6), 0), (x + h(3), 0))
    D.line(K.FT, (x - d - h(6), q["H"]), (x + h(3), q["H"]))
    mid = (s["a"] + s["b"]) / 2 - 1
    for a, b, v0, v1, z0, z1, _ in panels(q):
        if a < mid < b:
            rc(v0, z0, v1, z1)
    for z0, z1 in [(q["kick"], q["base"]), (q["base"], q["band"]), (q["band"], q["end"])] + ([(q["loft"], q["top"])] if q["loft"] else []):
        rc(d - T, z0 + GAP / 2, d, z1 - GAP / 2)
    rc(60, q["base"] + 30, d - DOOR, q["band"] - 40, False)                      # шургуулганы хайрцаг
    rail = (d - DOOR) / 2
    for z in s["rails"]:
        D.circle(K.F, (x - rail, z), RAIL / 2)
        if z == s["lift"]:                                                       # доош татах зам
            r, n = 850, 8
            pts = [(x - rail - r * math.sin(t), z - r + r * math.cos(t)) for t in (math.pi / 2 * i / n for i in range(n + 1))]
            for p, e in zip(pts, pts[1:]):
                K._dash(D, p, e)
            D.text(K.TX, "доош татах", (pts[-1][0] - h(1), pts[-1][1] - h(3)), 2.0)
    D.text(K.TX, "LED", (x - d + DOOR + 60 + h(2), q["end"] - T - h(2.5)), 2.0)
    D.circle(K.F, (x - d + DOOR + 30, q["end"] - T - 5), 8)
    K._chain(D, [x - d, x - d + DOOR, x], 0, -h(8), total=-h(15))
    zs = [0, q["kick"], q["base"], q["band"]] + s["rails"] + [q["end"], q["top"], q["H"]]
    K._chain(D, zs, x, x + h(10), True)
    K._title(D, f"Огтлол ({q['bays'].index(s) + 1}-р хэсэг)", x - d, q["H"] + h(6))


def _page_2d(q, sc, x0):
    import jarvis_elev as EL
    import jarvis_acadpro as PR
    B = EL._Elev(sc)
    D, h = B.sub(x0, 0), B.h
    _front(D, q, 0, "Нүүр (хаалттай)")
    _inside(D, q, q["L"] + h(14))
    reach = 850 - q["D"] / 2 if _cut_bay(q)["lift"] else 0
    _section(D, q, 2 * q["L"] + h(14) + h(16) + q["D"] + max(0, reach))
    return B.ops, PR._bbox(B.ops)


def model(q):
    role = {"kick": "kick", "fill": "front", "case": "inner", "back": "inner", "shelf": "inner"}
    boxes = [(*p[:6], role[p[6]]) for p in panels(q)]
    boxes += [(a + 2, b - 2, q["D"] - DOOR, q["D"], z0 + 2, z1 - 2, "wood") for a, z0, b, z1, kind in faces(q) if kind == "band"]
    c = (q["D"] - DOOR) / 2
    boxes += [(a, b, c - RAIL / 2, c + RAIL / 2, z - RAIL / 2, z + RAIL / 2, "steel") for a, b, z, _ in _rails(q)]
    return {"boxes": boxes, "lines": [], "units": units(q)[0], "top": q["H"], "span": (0, q["L"])}


def _page_3d(q, M, V, rows, notes, sc, x0):
    import jarvis_acadpro as PR
    import jarvis_kitchen3d as K
    B = PR.Builder(sc)
    A = K._Axo(B, V, x0, 0)
    A.draw(M)
    near, s = (q["L"], 1) if V.right else (0, -1)
    A.dims([0] + [b["b"] for b in q["bays"]], lambda u: (u, q["D"], 0), (0, 1, 0))
    A.dims([0, q["kick"], q["base"], q["band"]] + ([q["loft"]] if q["loft"] else []) + [q["top"], q["H"]], lambda z: (near, 0, z), (s, 0, 0))
    A.dims([0, q["D"]], lambda v: (near, v, 0), (0, 0, -1), total=False, first=7.0)
    A.marks(M["units"], M["lines"])
    faces_ = [(r, k, [(x + x0, y) for x, y in pts]) for r, k, pts in V.faces()]
    bb = PR._bbox(B.ops)
    B.text(K.TX, "3D харагдац, хаалгагүй (шургуулганы нүүртэй)", (bb[0], bb[3] + B.h(6)), 3.5, "l")
    x = bb[2] + B.h(10)
    end = PR._table(B, x, bb[3], "Их биеийн жагсаалт, гадна хэмжээ, мм", [("№", 8), ("Нэр", 66), ("Өргөн", 14), ("Гүн", 12), ("Өндөр", 14), ("Тоо", 10)], rows, row_mm=6)
    for i, t in enumerate(notes):
        B.text(K.TX, t, (x, end - B.h(7 + 4.8 * i)), 2.3, "l")
    return B.ops, PR._bbox(B.ops), faces_


def notes(w):
    """Тавилгачинд хэлэх зүйлс: зөвхөн энэ шүүгээнд хамаатай нь."""
    q, out = w["kit"], []
    out.append("Өрөө: " + ", ".join(w.get("same") or [w["room"]]))
    out.append("Их бие, хаалга 18 мм хавтан, ар тал 4 мм. Гүнд хаалга орсон.")
    out.append("Нэг биеэр хийвэл өрөөнд босгож болохгүй: доод, дээд хэсгийг тусад нь угсарна.")
    out.append("Хаалга, таазны зурвас цайвар; шургуулганы нүүр модон өнгөтэй.")
    if any(s["lift"] for s in q["bays"]):
        n = sum(bool(s["lift"]) for s in q["bays"])
        out += [f"Доош татдаг өлгүүр {n} ш, дотор өргөн {min(s['b'] - s['a'] for s in q['bays'] if s['lift']) - 2 * T:.0f} мм-т тохирохыг нь авна.",
                "Даац, бэхлэх өндрийг механизмынх нь зааврыг үзэж баталгаажуулна."]
    if any(s["rails"] for s in q["bays"]):
        out.append("Хажуу хавтанд саваа бэхлэх нүхийг 32 мм алхамтай гаргана: өндрийг нь дараа сольж болно.")
    out.append("LED: дээд шүүгээ бүрийн дээд урд ирмэгт, хаалга нээхэд асна.")
    out.append("Захиалахын өмнө ханын өргөн, таазны өндрийг 3 цэгт хэмжиж баталгаажуулна.")
    return out


def build(plan, rows, project="Хувцасны шүүгээ", author="JARVIS"):
    """pick()-ийн шүүгээ бүрт 2 хуудас: нүүр, дотоод хуваалт, огтлол; 3D харагдац, жагсаалт."""
    from datetime import date

    import jarvis_acadpro as PR
    import jarvis_elev as EL
    import jarvis_kitchen3d as K
    info = {"project": project, "date": date.today().strftime("%Y.%m.%d"), "author": author}
    sheets, chk, x0, tight = [], [], 0.0, []
    for w in rows:
        q = flip(w["kit"]) if w["wall"].get("mirror") else w["kit"]
        M = model(q)
        V, table, text = K.View(M["boxes"], True), units(q)[1], notes(w)
        where = f"дэлгээс {w['n']:02d}"
        for make, name, scales in ((lambda sc: _page_2d(q, sc, x0), "Шүүгээ", (15, 20, 25, 30, 40, 50)),
                                   (lambda sc: _page_3d(q, M, V, table, text, sc, x0), "Шүүгээ 3D", (15, 20, 25, 30, 40, 50))):
            for sc in scales:
                ops, box, *fill = make(sc)
                sh = K._sheet(f"{len(sheets) + 1:02d} {name} {w['n']:02d}", f"{name}, {where}", ops, box, sc, info, "1/1", "б/м" if fill else f"1:{sc}")
                if sh.pop("fits"):
                    break
            else:
                tight.append(sh["name"])
            sheets.append(dict(sh, faces=fill[0] if fill else []))
            x0 = box[2] + 5000
        total = sum(r[2] * r[5] for r in table if r[1] == NAMES["low"])
        chk.append(("pass" if abs(total - q["L"]) < 2 else "fail", f"Дэлгээс {w['n']:02d}: хэсгүүдийн нийлбэр нийт урттай таарна", f"{total:.0f} = {q['L']:.0f} мм"))
        tall = [z for z in [q["kick"], q["base"] - q["kick"], BAND, q["end"] - q["band"], (q["top"] - q["loft"]) if q["loft"] else 0, FILL]]
        chk.append(("pass" if sum(tall) == w["ceil"] else "fail", f"Дэлгээс {w['n']:02d}: өндрийн нийлбэр таазтай таарна", f"{sum(tall):.0f} = {w['ceil']} мм"))
    EL.renumber({"sheets": sheets})
    bad = [t for sh in sheets for t in PR.text_overlaps(sh["ops"])]
    chk.append(("warn" if tight or bad else "pass", "Зураг, бичиг хуудсандаа багтсан", ", ".join(tight + bad[:3]) or f"{len(sheets)} хуудас"))
    return {"model": [o for sh in sheets for o in sh["ops"]], "sheets": sheets, "sc": sheets[0]["sc"], "types": {}, "checks": chk,
            "describe": f"{len(sheets)} хуудас: нүүр, дотоод хуваалт, огтлол, 3D харагдац, жагсаалт"}


def tint(plan, style):
    import jarvis_kitchen3d as K
    import jarvis_render3d as R3
    out = K.colors(plan, style)
    pal = R3.PALETTE.get(style, R3.PALETTE["scandinavian"])
    soft = lambda h, k=0.42: tuple(round(int(h[i:i + 2], 16) + (255 - int(h[i:i + 2], 16)) * k) for i in (0, 2, 4))
    first = lambda v: str(v[0] if isinstance(v, (list, tuple)) else v).lstrip("#")
    return dict(out, front=soft(first(pal.get("linen", "EFE8DB"))), wood=soft(first(pal["wood"])), inner=(247, 242, 233))


def summary(w):
    q = w["kit"]
    n = lambda k: sum(s["kind"] == k for s in q["bays"])
    parts = [f"{n(k)} {t}" for k, t in (("double", "хоёр шат өлгүүртэй"), ("long", "урт хувцасны"), ("single", "нэг шат өлгүүртэй"), ("shelf", "тавиуртай")) if n(k)]
    return f"{', '.join(w.get('same') or [w['room']])}: {q['L']:.0f} x {q['D']:.0f} x {q['H']} мм, " + ", ".join(parts) + " хэсэг."


# ---------- Рендерийн өнцөг ----------
def camera(sc, it, room):
    """Шүүгээний урдаас, шалнаас тааз хүртэл бүтэн харагдах өнцөг: {'pos', 'yaw', 'fov'}."""
    import jarvis_render3d as R3
    x0, y0, x1, y1 = room["rect"]
    b, L, H = it["box"], it["L"], sc["ceil"]
    out = {"back": (0, -1), "front": (0, 1), "left": (1, 0), "right": (-1, 0)}[it["side"]]
    face = {"back": ((b[0] + b[2]) / 2, b[1]), "front": ((b[0] + b[2]) / 2, b[3]), "left": (b[2], (b[1] + b[3]) / 2), "right": (b[0], (b[1] + b[3]) / 2)}[it["side"]]
    wide = (-out[1], out[0])
    others = [q for q in R3._spots_in(sc, room) if not (q[0] >= b[0] - 0.01 and q[1] >= b[1] - 0.01 and q[2] <= b[2] + 0.01 and q[3] <= b[3] + 0.01)]
    best = None
    for i in range(6, 46):
        for s in (-1.4, -1.1, -0.8, -0.5, -0.25, 0.0, 0.25, 0.5, 0.8, 1.1, 1.4):
            d = i * 0.1
            p = (face[0] + out[0] * d + wide[0] * s, face[1] + out[1] * d + wide[1] * s)
            if not (x0 + 0.15 < p[0] < x1 - 0.15 and y0 + 0.15 < p[1] < y1 - 0.15) or any(q[4] > 1.15 and q[0] - 0.2 < p[0] < q[2] + 0.2 and q[1] - 0.2 < p[1] < q[3] + 0.2 for q in others):
                continue
            ends = [(face[0] + wide[0] * k * L * 0.48 + out[0] * 0.05, face[1] + wide[1] * k * L * 0.48 + out[1] * 0.05) for k in (-1, 0, 1)]
            if any(R3._hit(p, e, [q[:4] for q in others if q[4] > 1.0]) for e in ends):
                continue
            yaws = [math.atan2(e[1] - p[1], e[0] - p[0]) for e in ends]
            mid = math.atan2(face[1] - p[1], face[0] - p[0])
            side = max(abs((y - mid + math.pi) % (2 * math.pi) - math.pi) for y in yaws)
            # онгорхой хаалганы ирмэг (урагш 0.4 м) ч дээд, доод талдаа багтана
            near = min((e[0] + out[0] * 0.35 - p[0]) * math.cos(mid) + (e[1] + out[1] * 0.35 - p[1]) * math.sin(mid) for e in ends)
            if near < 0.6:
                continue
            tall = math.atan(H / 2 * 1.04 / near)
            fov = 2 * max(side * 1.12, math.atan(math.tan(tall) * 16 / 9))
            score = -max(0.0, math.degrees(fov) - 62) + 6 * min(abs(s) / max(d, 0.1), 0.45)
            if best is None or score > best[0]:
                best = (score, p, mid, min(fov, math.radians(112)))
    if not best:
        return None
    _, p, yaw, fov = best
    return {"room": room["idx"], "name": room["name"], "pos": [round(p[0], 3), round(p[1], 3), round(H / 2, 3)], "yaw": round(yaw, 4), "fov": round(fov, 4), "view": 1, "rank": 0}


def views(scenes, kinds, states):
    """Давхруудын сценээс нэг шүүгээ сонгож, төлөв бүрт (хаалттай, нээлттэй) нэг сцен буцаана. Шүүгээ: нэрлэсэн өрөөнийх, үгүй бол унтлагын хамгийн том нь."""
    import copy
    got = []
    for sc in scenes:
        rooms = {r["idx"]: r for r in sc["rooms"]}
        got += [(sc, k, it, rooms[it["room"]]) for k, it in enumerate(sc["items"]) if it.get("closet")]
    if kinds:
        got = [g for g in got if g[3]["zone"] in kinds or g[3]["kind"] in kinds]
    for sc, k, it, room in sorted(got, key=lambda g: (g[3]["zone"] != "bedroom", -g[2]["L"])):
        cam = camera(sc, it, room)
        if cam:
            out = []
            for state in states:
                s = copy.deepcopy(sc)
                s["items"][k]["open"] = bool(state)
                s["views"] = [dict(cam, name=f"{cam['name']}, шүүгээ {'нээлттэй' if state else 'хаалттай'}")]
                out.append(s)
            return out
    return []
