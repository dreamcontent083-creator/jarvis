"""JARVIS: өрөө бүрийн захиалгат тавилгын хэмжээст зураг, тавилгачинд. "buh oroonii tavilgiin hemjeest zurag garga".

Зурсан планы тавилга бүрийг (гал тогоо, хувцасны шүүгээ, тумба, тавиур, ширээ, ор) 18 мм хавтангийн корпус болгож, jarvis_cutlist-ээр деталь, ирмэг
наалт, нугасыг бодно. Гаднах хэмжээ нь планы тавилга, ханын дэлгээс, гал тогооны зурагтай ижил. Буйдан, техник, сантехник зэрэг нь худалдаж авах жагсаалтад.
"""
import math
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_catalog as CT
import jarvis_cutlist as CL
import jarvis_elev as EL
import jarvis_fronts as FR
import jarvis_house as H
import jarvis_interior as JI
import jarvis_kitchen as KT
import jarvis_kitchen3d as K3
import jarvis_tvwall as TW
import jarvis_modern as MD
import jarvis_wardrobe as WR

HEALTH = [("draw", "Бүх өрөөний тавилгын хэмжээст зураг, хавтан эсгэлт", "buh oroonii tavilgiin hemjeest zurag garga, 18mm havtan 1mm irmeg naalt",
           {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "files": "pdf xlsx", "count": 2})]
FILL = 40                                  # таазанд тулсан шүүгээний дээд хаалт: таазны тэгш бусыг нөхнө
TX = "A-ANNO-TEXT"
LEGEND = "Ирмэг: У1, У2 нь эхний хэмжээний дагуух 1 эсвэл 2 тал, Ө1, Ө2 нь хоёр дахь хэмжээний дагуух тал. ЭСГЭХ хэмжээнээс 1 мм ирмэгийг хассан."

# ---------- Хүсэлт ----------
ITEM = ["тавилга", "тавилгын", "тавилгачин", "tavilga", "tavilgiin", "tavilgin", "tavilgyn", "tawilga", "tawilgiin", "tavilgachin", "шүүгээ", "shuugee", "shvvgee", "shugee", "shuugeenii", "мебель", "mebel"]
CUTS = ["эсгэлт", "эсгэх", "esgelt", "esgeh", "esgej", "esgeltiin", "зүсэлт", "зүсэх", "zuselt", "zuseh", "деталь", "detali", "нугас", "nugas", "nugasnii", "ирмэг", "irmeg", "irmeq", "18mm", "18 mm", "18мм", "18 мм"]
DRAW = K3.PICTURE + ["гарга", "garga", "бод", "bod!", "bodoj", "тооцо", "tootso", "жагсаалт", "jagsaalt"]
OTHER = ["рендер", "render", "blender", "блендер", "санаа", "sanaa", "өнгө", "ongo", "ungu", "соль", "soli", "сольж", "web", "sketchup", "скетчап", "facade", "фасад", "fasad", "хөдөлгө", "hodolgo", "устга", "ustga"]
ZONES = {"kitchen": (K3.KITCHEN, ("тогоо",)), "bed": (["унтлаг", "untlag", "мастер", "master"], ("унтлаг", "мастер")), "kid": (["хүүхд", "huuhd", "huuhed"], ("хүүхд",)),
         "living": (["зочн", "zochn", "zochin"], ("зочн",)), "hall": (["үүд", "uudnii", "vvdnii", "коридор", "koridor"], ("үүд", "коридор")), "study": (["ажлын өрөө", "ajliin oroo", "ajliin uruu"], ("ажлын",)),
         "store": (["агуулах", "aguulah", "хадгалах", "hadgalah"], ("агуулах", "хадгалах"))}


def request(c, has):
    """"buh oroonii tavilgiin hemjeest zurag garga", "untlagiin oroonii shuugeenii esgelt garga" → {'zones': ['bed'], 'cad': False} эсвэл None."""
    cut = has(CUTS)
    if has(OTHER) or not has(ITEM) or not has(DRAW) or not (cut or has(K3.SIZED)) or re.search(r"(?<![\d.])\d+(?:\.\d+)?\s*[*xх×]\s*\d", c):
        return None
    zones = [k for k, (words, _) in ZONES.items() if has(words)]
    if zones == ["kitchen"] and not cut:
        return None                                    # гал тогооны 3D хэмжээст зураг (jarvis_kitchen3d)
    return {"zones": zones, "cad": has(["autocad", "автокад", "autokad", "dwg"])}


def _in(zones, room):
    return not zones or any(w.replace("ө", "о").replace("ү", "у") in PR._fold(room) for z in zones for w in ZONES[z][1])


# ---------- Тавилга → корпус ----------
def _bays(L, most=CL.MAX_SHELF):
    n = max(1, math.ceil(L / most - 1e-6))
    return [math.floor(L / n)] * n                      # бүхэл мм: үлдсэн 1-2 мм нь суурилуулах зай


def _doors(w):
    return 1 if w <= CL.MAX_DOOR else 2


def _leaf(i, n):
    return "R" if i == n - 1 and n > 1 else "L"


def _levels(a, b, n):
    """a, b хоёрын хооронд n тавиур жигд."""
    return [round(a + (b - a) * k / (n + 1) - CL.T / 2) for k in range(1, n + 1)]


def wardrobe(L, D):
    out, bays = [], _bays(L)
    for i, w in enumerate(bays):
        top, one = 2100 - 380, len(bays) == 1
        if D < 550:
            name, shelves, rods = "тавиуртай", _levels(98, 2082, 5), ()                      # өлгүүрт 550 мм гүн хэрэгтэй
        elif i % 2 == 0:
            name, shelves, rods = "өлгүүртэй", [350, top] if one else [top], (top - 60,)
        else:
            name, shelves, rods = "тавиуртай", _levels(98, 2082, 5), ()
        out.append(dict(name=f"Хувцасны шүүгээ, {name}", W=w, H=2100, D=D, fronts=[("doors", _doors(w), None)], shelves=shelves, rods=rods, kick=80, leaf=_leaf(i, len(bays))))
    return out


def nightstand(L, D):
    return [dict(name="Орны шүүгээ", W=L, H=550, D=D, fronts=[("drawer", 235), ("drawer", None)], kick=80)]


def tv(L, D):
    n = TW.doors(L) if L >= TW.MIN else max(2, round(L / 600))
    u, two = L / n, L / n < 400
    bays = [2] * (n // 2) + [1] * (n % 2) if two else [1] * n
    return [dict(name="ТВ тумба", W=math.floor(u * k), H=450, D=D, fronts=[("doors", k, None)], kick=60, leaf=_leaf(i, len(bays)), notes=["Кабелийн нүхийг ар хавтанд Ø60-аар гаргана."])
            for i, k in enumerate(bays)]


def shelf(L, D):
    bays = _bays(L, 750)
    return [dict(name="Тавиур, доороо хаалгатай", W=w, H=2000, D=D, fronts=[("doors", _doors(w), 700), ("open", None)], shelves=[441, 1200, 1600], kick=100, leaf=_leaf(i, len(bays)),
                 notes=["Унахаас сэргийлж хананд бэхэлнэ."]) for i, w in enumerate(bays)]


def bench(L, D):
    return [dict(name="Гутлын суудал", W=w, H=450, D=D, fronts=[("open", None)], shelves=[220], top="cover") for w in _bays(L, 600)]


def _table(name, L, D, inset, note):
    t, leg = 2 * CL.T, 750 - 2 * CL.T
    span, apron = L - 2 * inset - 2 * CL.T, 350
    v = 60 if inset < 80 else D / 2 - CL.T / 2
    parts = [("Тавцан, 2 давхар наана", "body", L, D, 2, (2, 2)), ("Хөл хавтан", "body", leg, D - 40, 2, (2, 2)), ("Хөндлөвч", "body", span, apron, 1, (2, 0))]
    a, b = inset, L - inset
    front = [(0, leg, L, 750), (a, 0, a + CL.T, leg), (b - CL.T, 0, b, leg), (a + CL.T, leg - apron, b - CL.T, leg)]
    side = [(0, leg, D, 750), (20, 0, D - 20, leg), (v, leg - apron, v + CL.T, leg)]
    return CL.piece(name, L, 750, D, parts, front, side, hw=[("Конфирмат 7x50", "", 10, "ш"), ("Булангийн төмөр", "", 8, "ш")], notes=[note, f"Тавцан {t} мм: хоёр 18 мм хавтанг нааж ирмэглэнэ."],
                    cuts={"front": ([a, b], [leg - apron, leg]), "side": ([20, D - 20], [leg])})


def bed(L, D):
    h, r = 300, 300 - CL.T
    mid = L > 1000
    parts = [("Хажуу", "body", D, r, 2, (1, 0)), ("Толгой, хөлийн хөндлөвч", "body", L - 36, r, 2, (1, 0)), ("Дэвсгэр хавтан", "body", D, L / (2 if mid else 1), 2 if mid else 1, (2, 2)),
             ("Толгойн хавтан", "front", L, 1000, 1, (2, 2))] + ([("Голын тулгуур", "body", D - 36, r, 1, (1, 0))] if mid else [])
    front = [(0, 0, CL.T, r), (L - CL.T, 0, L, r), (0, r, L, h), (0, h, L, 1000)] + ([(L / 2 - 9, 0, L / 2 + 9, r)] if mid else [])
    side = [(0, 0, D, r), (0, r, D, h), (D, 0, D + CL.T, 1000), (0, h, D, h + 200)]
    return CL.piece(f"Ор, матрас {L:.0f}x{D:.0f}", L, 1000, D + CL.T, parts, front, side, hw=[("Конфирмат 7x50", "", 14 if mid else 8, "ш"), ("Булангийн төмөр", "", 8, "ш")],
                    notes=["Матрасны зузааныг 200 мм гэж авав.", "Толгойн хавтан орны уртад 18 мм нэмнэ.", "Дэвсгэр хавтанд агаар солилцох Ø30 нүх гаргана."],
                    cuts={"front": ((), [r, h]), "side": ([D], [r, h, h + 200])})


def counter(L, D, ups):
    n = max(1, round(L / 600))
    out = [dict(name="Кофе цэг, доод шүүгээ", W=math.floor(L / n), H=810, D=D, fronts=[("doors", _doors(L / n), None)], shelves=[441], kick=100, top="rails", leaf=_leaf(i, n)) for i in range(n)]
    return out + [dict(name="Кофе цэг, дээд шүүгээ", W=math.floor(b - a), H=700, D=350, fronts=[("doors", _doors(b - a), None)], shelves=[341], notes=["Доод ирмэг шалнаас 1450 мм."]) for a, b in ups]


def kitchen(k):
    """Гал тогооны шүүгээнүүд: jarvis_kitchen3d.model-ийн нэгж бүр."""
    M, out, base = K3.model(k), [], KT.BASE_H - K3.TOP
    low = sorted(u["box"][0] for u in M["units"] if u["kind"] in ("sink", "oven", "drawers", "door"))
    for u in M["units"]:
        a, b, _, d, z0, z1 = u["box"]
        w, kind, n = math.floor(b - a + 0.01), u["kind"], _doors(b - a)
        side = "L" if a == low[0] else "R"
        fill = FILL if z1 >= k["ceil"] - 1 else 0
        up = lambda name, z, fronts, shelves=(), **q: dict(name=name, W=w, H=z1 - z - fill, D=d, fronts=fronts, shelves=shelves, filler=fill, notes=[f"Доод ирмэг шалнаас {z:.0f} мм."] + q.pop("notes", []), **q)
        low_ = lambda fronts, **q: dict(name=K3.NAMES[kind], W=w, H=base, D=d, fronts=fronts, kick=100, top="rails", leaf=side, **q)
        if kind == "door":
            out.append(low_([("doors", n, None)], shelves=[461]))
        elif kind == "sink":
            out.append(low_([("doors", n, None)], back=False, notes=["Угаалтуур, хоолойн нүхийг загварынх нь хэмжээгээр гаргана."]))
        elif kind == "drawers":
            out.append(low_([("drawer", 260), ("drawer", 260), ("drawer", None)]))
        elif kind == "oven":
            out.append(low_([("panel", 140), ("void", None)], back=False, notes=["Зуухны нүхийг худалдаж авсан загвартай тулгана."]))
        elif kind == "tall_oven":
            out.append(dict(name="Зуухны өндөр шүүгээ, доод хэсэг", W=w, H=1700, D=d, fronts=[("doors", n, 600), ("void", 600), ("doors", n, None)], shelves=[391], kick=100, back=False,
                            notes=["Зуухны нүхийг худалдаж авсан загвартай тулгана."]))
            out.append(up("Зуухны өндөр шүүгээ, дээд хэсэг", 1700, [("doors", n, None)], _levels(0, z1 - 1700 - fill, 1)))
        elif kind == "tall_glass":
            out.append(dict(name="Өндөр шилэн шүүгээ, доод хэсэг", W=w, H=1700, D=d, fronts=[("glass", n, None)], shelves=[500, 900, 1300], kick=100))
            out.append(up("Өндөр шилэн шүүгээ, дээд хэсэг", 1700, [("glass", n, None)], _levels(0, z1 - 1700 - fill, 1)))
        elif kind == "fridge_in":
            out.append(dict(name="Хөргөгчийн шүүгээ, доод хэсэг", W=w, H=2150, D=d, fronts=[("panel", 600), ("panel", None)], kick=100, back=False,
                            notes=["Суулгадаг хөргөгчийн загвар, нүүр холбох аргыг", "сонгосны дараа дотор хэмжээг батална."]))
            if z1 - 2150 - fill >= 200:
                out.append(up("Хөргөгчийн шүүгээ, дээд хэсэг", 2150, [("doors", n, None)]))
        elif kind == "up_niche":
            out.append(up(K3.NAMES[kind], z0, [("open", None)], [z - z0 for z in (1800, 2150) if z0 + 60 < z < z1 - fill - 100]))
        elif kind == "up_hood":
            out.append(up(K3.NAMES[kind], KT.HOOD_Z, [("doors", n, None)], notes=["Сорогчны хоолойн нүхийг загвараар нь гаргана."]))
        elif kind in ("up_door", "up_glass", "up_top"):
            out.append(up(K3.NAMES[kind], z0, [("glass" if kind == "up_glass" else "doors", n, None)], [341] if z1 - z0 - fill > 600 else ()))
    if k["island"]:
        L = k["island"][0]
        n = max(1, round(L / 600))
        out += [dict(name="Арал, доод шүүгээ", W=math.floor(L / n), H=base, D=600 - CL.T, fronts=[("doors", _doors(L / n), None)], shelves=[461], kick=100, top="rails", leaf=_leaf(i, n)) for i in range(n)]
        cover = [("Арлын ар талын өнгөлгөө", "kitchen", base - 100, L / n, n, (2, 2))]
        out.append(CL.piece("Арал, ар талын өнгөлгөө", L, base - 100, CL.T, cover, [(L * i / n, 0, L * (i + 1) / n, base - 100) for i in range(n)], [(0, 0, CL.T, base - 100)],
                            notes=["Корпусуудын ард, доод ирмэг нь шалнаас 100 мм."], cuts={"front": ([L * i / n for i in range(1, n)], ())}))
    return [q if "parts" in q else dict(q, face="kitchen") for q in out]


def pantry(L, D, ceil):
    """Агуулахын өндөр шүүгээ: голдоо кофены нүхтэй доод хэсэг, таазанд хүрэх дээд хэсэг (jarvis_modern.elev-тэй ижил түвшин)."""
    _, mid, z0, z1 = MD.PANTRY
    n = MD.doors(L)
    top = KT.top_z(ceil)
    fill = FILL if top >= ceil - 1 else 0
    w = math.floor(L / n)
    out = [dict(name="Агуулах, кофены шүүгээ, доод хэсэг", W=w, H=mid, D=D, fronts=[("doors", _doors(w), z0 - 100), ("open", z1 - z0), ("doors", _doors(w), None)], shelves=[461, z0, z1, 1750], kick=100,
                leaf=_leaf(i, n), notes=["Кофены нүхэнд гэрэл, залгуурын нүхийг ар хавтанд гаргана."], face="kitchen") for i in range(n)]
    if top - mid - fill >= 200:
        out += [dict(name="Агуулах, кофены шүүгээ, дээд хэсэг", W=w, H=top - mid - fill, D=D, fronts=[("doors", _doors(w), None)], filler=fill, leaf=_leaf(i, n), face="kitchen",
                     notes=[f"Доод ирмэг шалнаас {mid} мм."]) for i in range(n)]
    return out


MAKE = {"_wardrobe": wardrobe, "_nightstand": nightstand, "_tv": tv, "_shelf": shelf, "_bench": bench,
        "_desk": lambda L, D: [_table("Ажлын ширээ", L, D, 40, "Шургуулга ороогүй.")], "_bed": lambda L, D: [bed(L, D)],
        "_dining": lambda L, D: [_table("Хоолны ширээ", *H.SIZE["_dining"](L, D), 100, "Сандал ороогүй.")]}
DONE = {"_kitchen", "_island", "_car"}                      # гал тогооны мөрд ордог эсвэл тавилга биш
OWN = {"_front_desk", "_boss_set"}                          # оффисын иж бүрдэлд өөрийн дэталь зурагтай


def _tall(plan, L, D):
    """Таазанд тулсан шүүгээний хэсэгчлэл (jarvis_wardrobe), энэ зурагт хэрэглэдэггүй бол None."""
    H_ = WR.height(plan)
    return WR.kit(L, H_, D) if H_ else None


def collect(plan, zones=()):
    """({корпусууд}, {худалдаж авах тавилга: тоо}, [багтаагүй]). Ижил корпус нэг удаа, тоотойгоо."""
    group, buy, lost, many = {}, {}, [], len(plan["levels"]) > 1
    floors = [(f"{i + 1}д " if many else "", B) for i, B in enumerate(H._floors(plan))] + [("Зоорь ", B) for B in H._under(plan)]

    def add(rows, room):
        for q in rows:
            try:
                c = q if "parts" in q else CL.cab(**q)
            except ValueError as e:
                lost.append(f"{room}: {e}")
                continue
            key = repr([(k, c[k]) for k in ("name", "W", "H", "D", "parts", "filler", "notes")] + [c.get("shelves")])
            g = group.setdefault(key, dict(c, qty=0, rooms={}, hand={}))       # зөвхөн нугасны тал нь өөр бол нэг хуудсанд
            g["qty"] += 1
            if len(c.get("leaves") or ()) and all(f["hinge"] == c["leaves"][0]["hinge"] for f in c["leaves"]) and c["leaves"][0]["box"][2] > c["W"] / 2:
                side = c["leaves"][0]["hinge"]
                g["hand"][side] = g["hand"].get(side, 0) + 1
            g["rooms"][room] = g["rooms"].get(room, 0) + 1
    kits = K3.find(plan) if plan.get("purpose", "house") in FR.HM.HOME else []
    built = {(k["level"], k["room"].split(" ", 1)[1]) for k in kits if k["fridge"] and k["fridge"][3]}
    ups, sloped = {}, set()
    for t in EL.collect(plan, K3.LT.furniture_fn(plan)):
        if t["wall"].get("lean"):
            sloped.add((t["level"], t["idx"], t["side"]))
        for name, a, b, face in t["wall"]["items"]:
            if name == "_counter" and face:
                ups.setdefault((t["level"], t["idx"]), [(p, r) for p, z, r, _ in FR.faces(t["wall"], name, a, b, EL.ceiling_z(plan)) if z == 1450])
    for li, (pre, B) in enumerate(floors):
        for idx, (rect, r, *_) in enumerate(B.room_rects):
            if not _in(zones, r["name"]):
                continue
            room = pre + r["name"]
            for k in kits if li < len(plan["levels"]) else ():
                if k["level"] == li and k["idx"] == idx:
                    add(kitchen(k), room)
            for name, box, L, D in B.items:
                cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
                if not (rect[0] <= cx <= rect[2] and rect[1] <= cy <= rect[3]) or name in DONE or name == "_fridge" and (li, r["name"]) in built:
                    continue
                if name == "_counter":
                    add(counter(L, D, ups.get((li, idx), [])), room)
                elif name == "_wardrobe" and li < len(plan["levels"]) and (li, idx, B.sides.get(box)) not in sloped and _tall(plan, L, D):
                    add(WR.cabs(_tall(plan, L, D)), room)
                elif name == "_pantry":
                    add(pantry(L, D, EL.ceiling_z(plan)), room)
                elif name in MAKE and not (name == "_dining" and MD.on(plan)):      # зууван тавцангийн эсгэлтийг тэгш өнцөгтөөр гаргахгүй
                    add(MAKE[name](L, D), room)
                else:
                    what = MD.label(plan, name) or H.NAMES.get(name) or JI.FURN_MN.get(name) or PLAIN.get(name) or name.strip("_")
                    what += " (оффисын дэталь зурагт)" if name in OWN else ""
                    buy[what] = buy.get(what, 0) + 1
    cabs = list(group.values())
    for i, c in enumerate(cabs, 1):
        if c["hand"]:
            c["notes"] = c["notes"] + ["Нугасны тал: " + ", ".join(f"{'зүүн' if k == 'L' else 'баруун'} {n} ш" for k, n in sorted(c["hand"].items())) + "."]
        c["no"], c["where"] = i, ", ".join(f"{r}" + (f" ({n})" if n > 1 else "") for r, n in c["rooms"].items())
    return cabs, buy, lost


PLAIN = {"_toilet": "Суултуур", "_basin": "Угаалтуур", "_fridge": "Хөргөгч"}


# ---------- Хуудас ----------
SCALES = (5, 10, 15, 20, 25, 30, 40, 50)


def _notes(B, x, y, rows):
    for s in [t for r in rows for t in PR._wrap(r, 72)]:
        B.text(TX, s, (x, y), 2.3, "l")
        y -= B.h(4.8)
    return y


def _page_cab(c, sc, x0):
    B = EL._Elev(sc)
    w, top = CL.view(B.sub(x0, 0), c)
    bb = PR._bbox(B.ops)
    B.text(TX, f"№{c['no']}  {_short(c['name'], 44)}, {c['W']:.0f}x{c['H'] + c['filler']:.0f}x{c['D']:.0f}, {c['qty']} ш", (bb[0], bb[3] + B.h(7)), 4, "l")
    top, x = PR._bbox(B.ops)[3] - B.h(8), bb[2] + B.h(7)
    rows = [(f"{c['no']}.{i}", p["name"], CL.dims((p["L"], p["W"])), CL.dims(p["cut"]), CL.edge_text(p), p["n"]) for i, p in enumerate(c["parts"], 1)]
    y = PR._table(B, x, top, "Деталь (нэг ширхэгт), мм", [("№", 10), ("Нэр", 60), ("Бэлэн", 25), ("ЭСГЭХ", 25), ("Ирмэг", 16), ("Тоо", 10)], rows, row_mm=5.4)
    y = PR._table(B, x, y - B.h(11), "Тоноглол (нэг ширхэгт)", [("№", 10), ("Нэр", 78), ("Хэмжээ", 34), ("Тоо", 24)], [(i, a, b or "-", f"{n} {u}") for i, (a, b, n, u) in enumerate(c["hw"], 1)], row_mm=5.4)
    hinge = [f"Нугасны нүх Ø{CL.CUP['d']}, гүн {CL.CUP['deep']}, төв нь хаалганы ирмэгээс {CL.CUP['in']}. Суурь нь корпусын урд ирмэгээс {CL.CUP['plate']}."] if c.get("leaves") else []
    _notes(B, x, y - B.h(6), [f"Өрөө: {c['where']}.", LEGEND] + hinge + c["notes"])
    return B.ops, PR._bbox(B.ops)


def _short(s, n):
    return s if len(s) <= n else s[:n - 1] + "…"


def _sheet(name, title, ops, box, sc, info, scale):
    return K3._sheet(name, title, ops, box, sc, info, "1/1", scale)


def _lists(cabs, nest, buy, x0):
    """Ерөнхий хуудсууд: тавилгын жагсаалт, хавтан, ирмэг, тоноглолын нийлбэр."""
    rows = [(c["no"], _short(c["name"], 44), f"{c['W']:.0f}x{c['H'] + c['filler']:.0f}x{c['D']:.0f}", _short(c["where"], 42), c["qty"]) for c in cabs]
    edge, out = CL.edging(cabs), []
    sums = [(CL.MN[m], "x".join(map(str, q["sheet"])), f"{len(q['sheets'])} ш") for m, q in nest.items()]
    sums += [(f"Ирмэг 1 мм: {CL.MN[m][:-7].lower()}", "22-23 мм", f"{math.ceil(v * 1.1)} м") for m, v in edge.items()]
    hw = [(a, b or "-", f"{n} {u}") for a, b, n, u in CL.hardware(cabs)]
    tables = [("Захиалгат тавилга, өргөн x өндөр x гүн, мм", [("№", 9), ("Нэр", 72), ("Хэмжээ", 30), ("Өрөө", 74), ("Тоо", 10)], rows[i:i + 36]) for i in range(0, len(rows), 36)]
    num = lambda rows: [(i, *r) for i, r in enumerate(rows, 1)]
    cols = [("№", 8), ("Нэр", 78), ("Хэмжээ", 30), ("Тоо", 22)]
    right = [("Хавтан, ирмэг наалт", cols, num(sums)), ("Тоноглол", cols, num(hw))]
    B = EL._Elev(1)
    for i, t in enumerate(tables):
        B = EL._Elev(1)
        PR._table(B, x0, 0, *t, row_mm=5.6)
        if i == 0:
            y = 0
            for t in right:
                y = PR._table(B, x0 + 205, y, *t, row_mm=5.6) - 11
            bought = ["Худалдаж авах, энэ зурагт ороогүй: " + ", ".join(f"{a} {n} ш" for a, n in buy.items()) + "."] if buy else []
            _notes(B, x0 + 205, y + 5, ["Ирмэг наалтын уртад 10% нөөц орсон. Хавтангийн тоо нь эсгэлтийн хуудсуудын байрлуулалтаар."] + (["1д, 2д: 1, 2-р давхар."] if any(c["where"][1:3] == "д " for c in cabs) else []) + bought)
        out.append((B.ops, PR._bbox(B.ops)))
        x0 += 5000
    return out


def _nest_pages(nest, sc=15):
    """Хуудас бүрт 2 хавтан."""
    todo = [(m, i, q, s) for m, q in nest.items() for i, s in enumerate(q["sheets"], 1)]
    for j in range(0, len(todo), 2):
        yield todo[j:j + 2], sc


def _draw_nest(pair, sc, x0):
    B = EL._Elev(sc)
    for k, (mat, i, q, s) in enumerate(pair):
        L, W = q["sheet"]
        D = B.sub(x0 + k * (L + B.h(5)), 0)
        D.pl("A-WALL-INT", CL._rc(0, 0, L, W))
        D.text(TX, f"{CL.MN[mat]}: {L}x{W}, {i}/{len(q['sheets'])}", (0, W + B.h(5)), 3.5, "l")
        for x, y, l, w, c, p in s:
            D.pl("I-FURN", CL._rc(x, y, x + l, y + w))
            tag, full = f"{c['no']}.{c['parts'].index(p) + 1}", f"{c['no']}.{c['parts'].index(p) + 1}  {CL.dims(p['cut'])}"
            for t in (full, tag):
                hh = next((h for h in (2.5, 2.0, 1.6) if len(t) * h * 0.64 * sc < l and h * 1.15 * sc < w), None)
                if hh:
                    D.text(TX, t, (x + l / 2, y + w / 2), hh)
                    break
    _notes(B, x0, -B.h(6), [f"Хавтангийн захаас {CL.TRIM} мм тайрч, хөрөөний зузааныг {CL.KERF} мм-ээр бодсон. Деталийн №: тавилгын № . деталийн №.",
                            "Бичсэн нь ЭСГЭХ хэмжээ. Деталийг эргүүлээгүй, модны хээ хавтангийн уртын дагуу."])
    return B.ops, PR._bbox(B.ops)


def boards(plan):
    """Дэлгүүрээс сонгосон хавтангийн хэмжээгээр байрлуулна: ({материал: (урт, өргөн)}, тайлбар). Зузаан нь 18 биш бол стандарт хэмжээгээр."""
    have, out, notes = CT.clean(plan.get("products")), {}, []
    for k in ("front", "cab"):
        r = have.get(k)
        m = re.match(r"(\d{4})x(\d{4})x(\d+)", str((r or {}).get("size") or ""))
        if r and k not in FR.stale(plan):
            notes.append(f"{'Гал тогооны' if k == 'front' else 'Тавилгын'} нүүр: {CT.label(k, r, 60)}.")
            if m and m.group(3) == "18":
                out["kitchen" if k == "front" else "front"] = (int(m.group(1)), int(m.group(2)))
    return out, notes


def build(plan, zones=(), project="Тавилга", author="JARVIS"):
    """AutoCAD, DXF, PNG-д адил иж бүрдэл. Захиалгат тавилга алга бол None."""
    cabs, buy, lost = collect(plan, zones)
    if not cabs:
        return None
    sizes, notes = boards(plan)
    nest = CL.nest(cabs, sizes)
    info = {"project": project, "date": date.today().strftime("%Y.%m.%d"), "author": author, "stage": "Ажлын"}
    sheets, tight, x0 = [], [], 0.0

    def put(name, ops, box, sc, scale, title=None):
        nonlocal x0
        sh = _sheet(f"{len(sheets) + 1:02d} {name}", title or name, ops, box, sc, info, scale)
        if not sh.pop("fits"):
            tight.append(sh["name"])
        sheets.append(dict(sh, faces=[]))
        x0 = box[2] + 5000
    for ops, box in _lists(cabs, nest, buy, x0):
        put("Тавилгын жагсаалт", ops, box, 1, "б/м")
    for c in cabs:
        for sc in SCALES:
            ops, box = _page_cab(c, sc, x0)
            if box[2] - box[0] <= (PR.VIEW[2] - PR.VIEW[0]) * sc and box[3] - box[1] <= (PR.VIEW[3] - PR.VIEW[1]) * sc:
                break
        put(f"Тавилга {c['no']}", ops, box, sc, f"1:{sc}", f"№{c['no']} {_short(c['name'].split(',')[0], 24)}")
    for pair, sc in _nest_pages(nest):
        ops, box = _draw_nest(pair, sc, x0)
        put("Хавтан эсгэлт", ops, box, sc, f"1:{sc}")
    EL.renumber({"sheets": sheets})
    chk = CL.verify(cabs, nest)
    ceil = EL.ceiling_z(plan)
    lean = [c["name"] for c in cabs if c["shape"] == "cab" and c["kick"] and math.hypot(c["H"], c["D"]) > ceil]
    chk.append(("warn" if lean else "pass", "Өндөр корпусыг хэвтээгээс босгоход таазанд тулахгүй", ", ".join(dict.fromkeys(lean)) or f"тааз {ceil} мм"))
    bad = [f"{sh['name']}: {t}" for sh in sheets for t in PR.text_overlaps(sh["ops"])]
    chk.append(("warn" if tight or bad else "pass", "Зураг, бичиг хуудсандаа багтсан", ", ".join(tight + bad[:3]) or f"{len(sheets)} хуудас"))
    if lost:
        chk.append(("warn", "Зарим тавилгыг 18 мм хавтангаар гаргаж чадсангүй", "; ".join(lost[:3])))
    return {"model": [o for sh in sheets for o in sh["ops"]], "sheets": sheets, "sc": sheets[0]["sc"], "types": {}, "checks": chk, "cabs": cabs, "nest": nest, "buy": buy, "notes": notes,
            "describe": f"{len(sheets)} хуудас: {len(cabs)} төрлийн {sum(c['qty'] for c in cabs)} тавилга, хавтан эсгэлт"}


# ---------- Файл ----------
def write_xlsx(res, out):
    """Эсгэх жагсаалт, тоноглолыг Excel болгоно: хавтан зүсдэг газарт өгөхөд."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    wb.remove(wb.active)

    def table(title, head, rows, widths):
        ws = wb.create_sheet(title)
        for r in [head, *rows]:
            ws.append(r)
        for cell, w in zip(ws[1], widths):
            cell.font = Font(bold=True)
            ws.column_dimensions[cell.column_letter].width = w
        ws.freeze_panes = "A2"
        ws.page_setup.orientation, ws.page_setup.paperSize, ws.page_setup.fitToHeight = "landscape", 9, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    rows = [[f"{c['no']}.{c['parts'].index(p) + 1}", c["name"], p["name"], CL.MN[p["mat"]], *p["cut"], n, *p["edge"], p["L"], p["W"]] for c, p, n in CL.parts_table(res["cabs"])]
    table("Эсгэх жагсаалт", ["№", "Тавилга", "Деталь", "Материал", "Эсгэх урт", "Эсгэх өргөн", "Тоо", "Ирмэг, урт тал", "Ирмэг, өргөн тал", "Бэлэн урт", "Бэлэн өргөн"],
          sorted(rows, key=lambda r: (r[3], -r[4], -r[5])), (8, 40, 28, 18, 12, 13, 8, 16, 18, 12, 13))
    edge = [[f"Ирмэг наалт 1 мм, {CL.MN[m]}", "22-23 мм", math.ceil(v * 1.1), "м (10% нөөцтэй)"] for m, v in CL.edging(res["cabs"]).items()]
    sheets = [[CL.MN[m], "x".join(map(str, q["sheet"])), len(q["sheets"]), "хавтан"] for m, q in res["nest"].items()]
    table("Материал, тоноглол", ["Нэр", "Хэмжээ", "Тоо", "Нэгж"], sheets + edge + [[a, b, n, u] for a, b, n, u in CL.hardware(res["cabs"])], (46, 18, 10, 18))
    wb.save(str(out))


def save(res, folder, px=6):
    """(PDF, Excel) зам. Хуудсыг нэг нэгээр нь зурж, санах ой хэмнэнэ."""
    import os
    import tempfile
    from pathlib import Path

    from PIL import Image
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    pdf, xlsx, ims = folder / "tavilga_hemjeest_zurag.pdf", folder / "havtan_esgelt.xlsx", []
    fd, tmp = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        for sh in res["sheets"]:
            PR.preview({"model": sh["ops"], "sheets": [sh]}, tmp, px=px * 2)
            with Image.open(tmp) as im:
                ims.append(im.convert("L").reduce(2))
    finally:
        os.unlink(tmp)
    ims[0].save(pdf, save_all=True, append_images=ims[1:], resolution=px * 25.4)
    write_xlsx(res, xlsx)
    return str(pdf), str(xlsx)


def summary(res):
    """Чатад хэлэх мөрүүд."""
    edge = sum(CL.edging(res["cabs"]).values())
    n = sum(k for a, _, k, _ in CL.hardware(res["cabs"]) if "угас" in a)
    out = ["• Хавтан: " + ", ".join(f"{CL.MN[m].lower()} {'x'.join(map(str, q['sheet']))} {len(q['sheets'])} ш" for m, q in res["nest"].items()),
           f"• 1 мм ирмэг наалт: {math.ceil(edge * 1.1)} м (10% нөөцтэй), эсгэх хэмжээнээс хассан", f"• Нугас: {n} ш, тоо нь хаалганы өндөр, жингээр"]
    out += ["• " + t for t in res["notes"]]
    if res["buy"]:
        out.append("• Худалдаж авах тул ороогүй: " + ", ".join(res["buy"]))
    return out + ["Тавцан, техникийн нүхийг худалдаж авсан загвараар нь, ханын хэмжээг газар дээр нь шалгасны дараа хавтангаа эсгүүлээрэй."]
