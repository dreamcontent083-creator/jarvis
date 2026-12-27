"""JARVIS: олон нийтийн газрын төлөвлөгч (кофе шоп, ресторан, бар, лаунж; том оффисын байрлал).

Хэд хэдэн өөр байрлал гаргаж, тавилгатай нь зурж үзээд, мэргэжлийн шалгуураар оноо өгч, хамгийн сайныг нь сонгоно.
Зочны зам (гудамж → заал → ариун цэвэр), ажилтны зам (ачааны хаалга → агуулах → гал тогоо → бар) хоёр огтлолцохгүй:
дотор хаалга бүрийг энд заана (level["doors"]). Оноог AI-ийн гаргасан планд ч бодно: score(plan).
"""
import math

import jarvis_cafe as JC
import jarvis_norms as NM
import jarvis_plan as P

MEN, WOMEN, STORE, STAFF, TECH, KITCHEN = "Ариун цэврийн өрөө (эр)", "Ариун цэврийн өрөө (эм)", "Агуулах", "Ажилтны өрөө", "Техникийн өрөө", "Гал тогоо"
GUEST, SERVICE, HALL = "Коридор", "Ажилтны коридор", JC.HALL
SPAN, DEPTH = (15.0, 36.0), (11.0, 19.0)         # урт, богино тал, м
OFFICE_SPAN, OFFICE_DEPTH = (15.0, 36.0), (11.0, 19.0)
SOFA_M2 = 2.4                                    # лаунжид нэг суудалд ногдох зочны талбай, тоо хэлээгүй үед

SOURCES = {
    "route": ("ариун цэвэр заалнаас шууд, ойр хүрэх; хаалга, багана, хоолны ба зочны зам тусдаа", "WebstaurantStore; Toast", "https://www.webstaurantstore.com/foodservice-layout-design/"),
    "aisle": ("лаунжийн гол гарц 0.9-1.2 м, буйдангийн бүлэг хооронд 0.9-1.2 м, буйдан ба намхан ширээ 0.40-0.45 м", "Arcedior",
              "https://arcedior.com/blog/minimum-circulation-width-lounge"),
    "store": ("75-150 суудалд хуурай агуулах 19-28 м²; 75 хүртэл суудалд 9-14 м²", "Restaurant Design (LibreTexts), 7.05",
              "https://workforce.libretexts.org/Bookshelves/Food_Production_Service_and_Culinary_Arts/Restaurant_Design%3A_Concept_to_Customer_(Thibodeaux)/07%3A_Materializing_the_Concept_-_The_Facility/7.05%3A_Spatial_Aspects_of_Restaurant"),
}
# (түлхүүр, нэр, жин). Жин, туслах хэсгийн хувь, суудлын холимгийн босго нь JARVIS-ийн сонголт, норм биш.
CRITERIA = (("guest", "Зочин заал, ариун цэвэрт саадгүй хүрнэ", 18), ("staff", "Ажилтан, ачааны зам зочноос тусдаа", 12), ("exits", "Гарц, норм", 14),
            ("seats", "Суудлын тоо, нягт", 16), ("mix", "Суудлын төрөл", 12), ("share", "Заал, туслах хэсгийн харьцаа", 10),
            ("rooms", "Өрөөний хэмжээ", 8), ("wc", "Ариун цэврийн тоноглол", 6), ("light", "Заалын цонх", 4))
FOOT = "Оноо нь JARVIS-ийн дүрмээр бодсон харьцуулалт, архитекторын дүгнэлт биш. Дүрмийн эх сурвалж: \"zaalnii tolovloltiin durem haruul\"."


def _r(name, x, y, w, d):
    return {"name": name, "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "d": round(d, 2)}


def _split(total, parts):
    """parts: [(доод, дээд)]. Нийлбэр нь total байх хэмжээнүүд; багтахгүй бол None."""
    low = sum(a for a, _ in parts)
    if low > total + 1e-6:
        return None
    k = min(1.0, (total - low) / max(sum(b - a for a, b in parts), 1e-6))
    out = [a + (b - a) * k for a, b in parts]
    more = total - sum(out)
    out = [round(v + more * v / sum(out), 2) for v in out]
    out[-1] = round(total - sum(out[:-1]), 2)
    return out


def _windows(*a, **k):
    from jarvis_interior import _windows as w
    return w(*a, **k)


def _finish(L, S, kind, n, rooms, ops, doors):
    return P.normalize({"w": L, "d": S, "floors": 1, "storey": 3.6 if L * S >= 200 else 3.3, "wall": 0.38, "roof": "flat", "purpose": kind, "occupants": n,
                        "zones": True, "levels": [{"rooms": rooms, "openings": ops, "doors": doors}]})


def _hall_openings(L, y1, x0, frac, street, back_wall, bar_x, S):
    """Заалын гол хаалга, хоёр дахь гарц, цонхнууд. Заал: x0..L, 0..y1. back_wall: заалын ар тал гадна хана эсэх."""
    dw = 1.5
    ops = []
    if street == "front":
        lo = max(x0 + 0.8, bar_x)
        pos = round(lo + (L - 1.0 - dw - lo) * frac, 2)
        ops.append({"type": "door", "side": "front", "pos": pos, "width": dw})
        for a, b in ((x0 + 0.3, pos - 0.5), (pos + dw + 0.5, L - 0.5)):
            if b - a >= 1.8:
                ops += _windows("front", a, b, 3.4, 2.4)
        if back_wall:
            far = x0 + 0.9 if frac > 0.6 and bar_x <= x0 + 1 else L - 2.1
            ops.append({"type": "door", "side": "back", "pos": round(far, 2), "width": 1.2})
            ops += _windows("back", max(x0 + 0.3, bar_x), far - 0.5, 3.4, 2.0) + _windows("right", 0.6, y1 - 0.6, 3.4, 2.0)
        else:                       # ар талд туслах хэсэг: хоёр дахь гарц хажуу хананд, гол хаалганаас холдуулна
            side = "right" if frac < 0.6 else "left"
            ops.append({"type": "door", "side": side, "pos": round(y1 - 2.0, 2), "width": 1.2})
            ops += _windows(side, 0.6, y1 - 2.5, 3.4, 2.0) + _windows("left" if side == "right" else "right", 0.6, y1 - 0.5, 3.4, 2.0)
    else:
        pos = round(0.9 + (y1 - 1.8 - dw) * frac, 2)
        ops.append({"type": "door", "side": "right", "pos": pos, "width": dw})
        for a, b in ((0.6, pos - 0.5), (pos + dw + 0.5, y1 - 0.5)):
            if b - a >= 1.8:
                ops += _windows("right", a, b, 3.4, 2.4)
        ops.append({"type": "door", "side": "front", "pos": round(bar_x + 0.4, 2), "width": 1.2})
        ops += _windows("front", bar_x + 2.2, L - 0.5, 3.4, 2.0)
        if back_wall:
            ops += _windows("back", bar_x, L - 0.5, 3.4, 2.0)
    return ops


def _wing(L, S, kind, n, a, frac, street="front"):
    """Туслах хэсэг зүүн талд: урдаас ариун цэвэр, зочны коридор, гал тогоо, ажилтны коридор, агуулахууд. Заал баруун талд бүтэн."""
    got = _split(S, [(3.5, 4.0), (1.45, 1.5), (3.9, 6.6), (1.4, 1.5), (2.4, 3.4)])
    if not got or L - a < 8:
        return None
    y = [0.0]
    for v in got:
        y.append(round(y[-1] + v, 2))
    half = round(a / 2 + 0.13, 2)
    rooms = [_r(MEN, 0, 0, half, got[0]), _r(WOMEN, half, 0, a - half, got[0]), _r(GUEST, 0, y[1], a, got[1]), _r(KITCHEN, 0, y[2], a, got[2]),
             _r(SERVICE, 0, y[3], a, got[3])]
    back = [(STORE, 2.7, 3.8), (STAFF, 1.9, 2.2), (TECH, 1.7, 2.0)] if a >= 6.4 else [(STORE, 2.8, 3.4), (STAFF, 2.2, 2.8)]
    x = 0.0
    for (name, *_), w in zip(back, _split(a, [q[1:] for q in back])):
        rooms.append(_r(name, x, y[4], w, S - y[4]))
        x = round(x + w, 2)
    rooms.append(_r(HALL, a, 0, L - a, S))
    ops = [{"type": "door", "side": "left", "pos": round(y[3] + 0.22, 2), "width": 1.0}]
    ops += _hall_openings(L, S, a, frac, street, True, a + (JC.BAR_D + 1200) / 1000, S)
    ops += _windows("left", y[2] + 0.4, y[3] - 0.4, 3.0, 1.6)
    s = next(r for r in rooms if r["name"] == STAFF)
    ops.append({"type": "window", "side": "back", "pos": round(s["x"] + s["w"] / 2 - 0.45, 2), "width": 0.9})
    doors = [[HALL, GUEST], [GUEST, MEN], [GUEST, WOMEN], [HALL, KITCHEN], [SERVICE, KITCHEN]] + [[SERVICE, q[0]] for q in back]
    return _finish(L, S, kind, n, rooms, _apart(ops), doors)


def _band(L, S, kind, n, b, frac, vip=0):
    """Туслах хэсэг ар талд: зүүнээс агуулахууд, ажилтны коридор, гал тогоо, (VIP), ариун цэвэр. Заал урд талд бүх уртаар."""
    if S - b < 7.4:
        return None
    parts = [(3.2, 4.4), (1.4, 1.5), (5.0, 8.4)] + [(3.7, 5.0)] * vip + [(5.6, 6.8)]
    got = _split(L, parts)
    if not got or got[0] > 5.6 or got[2] > 11 or got[-1] > 9:
        return None
    y0, x = round(S - b, 2), [0.0]
    for v in got:
        x.append(round(x[-1] + v, 2))
    st = [(STORE, 2.4, 3.4), (STAFF, 1.7, 2.0)] + ([(TECH, 1.5, 1.8)] if b >= 5.6 else [])
    rooms, y = [], y0
    for (name, *_), d in zip(st, _split(b, [q[1:] for q in st])):
        rooms.append(_r(name, 0, y, got[0], d))
        y = round(y + d, 2)
    rooms += [_r(SERVICE, x[1], y0, got[1], b), _r(KITCHEN, x[2], y0, got[2], b)]
    vips = [f"VIP тасалга {i + 1}" if vip > 1 else "VIP тасалга" for i in range(vip)]
    rooms += [_r(name, x[3 + i], y0, got[3 + i], b) for i, name in enumerate(vips)]
    x0, wc = x[-2], got[-1]
    half = round(wc / 2 - 0.13, 2)
    rooms += [_r(GUEST, x0, y0, wc, 1.45), _r(MEN, x0, y0 + 1.45, half, b - 1.45), _r(WOMEN, x0 + half, y0 + 1.45, wc - half, b - 1.45), _r(HALL, 0, 0, L, y0)]
    ops = [{"type": "door", "side": "back", "pos": round(x[1] + 0.2, 2), "width": 1.0}]
    ops += _hall_openings(L, y0, 0.0, frac, "front", False, 0.8, S)
    ops += _windows("back", x[2] + 0.4, x[3] - 0.4, 3.0, 1.6)
    for i in range(vip):
        ops += _windows("back", x[3 + i] + 0.4, x[4 + i] - 0.4, 6.0, 1.8)
    doors = [[HALL, GUEST], [GUEST, MEN], [GUEST, WOMEN], [HALL, KITCHEN], [SERVICE, KITCHEN]] + [[SERVICE, q[0]] for q in st] + [[HALL, v] for v in vips]
    return _finish(L, S, kind, n, rooms, _apart(ops), doors)


def _apart(ops):
    """Нэг хананд хаалгатай давхцсан цонхыг авна."""
    out = [o for o in ops if o["type"] == "door"]
    for o in ops:
        if o["type"] != "door" and not any(q["side"] == o["side"] and o["pos"] < q["pos"] + q["width"] + 0.35 and o["pos"] + o["width"] > q["pos"] - 0.35 for q in out):
            out.append(o)
    return out


def in_range(w, d):
    return SPAN[0] <= max(w, d) <= SPAN[1] and DEPTH[0] <= min(w, d) <= DEPTH[1]


def candidates(w, d, kind, seats=0):
    """Энэ хэмжээнд боломжтой бүх байрлал (тавилгагүй)."""
    if not in_range(w, d):
        return []
    L, S = max(w, d), min(w, d)
    street = "front" if w >= d else "right"
    n = seats
    out = []
    for a in (5.8, 6.6) if L < 24 else (6.6, 7.4):
        out += [_wing(L, S, kind, n, a, f, street) for f in (0.15, 0.5)]
    if street == "front":
        for b in (5.0, 5.8):
            for vip in (0, 1, 2) if kind in ("lounge", "bar", "restaurant") else (0,):
                out += [_band(L, S, kind, n, b, f, vip) for f in (0.3, 0.7)]
    return [p if street == "front" else JC._turn(p) for p in out if p]


def mirror(plan):
    """Зүүн, баруун талыг нь сольсон план: гудамжны тал хэвээр."""
    W, side = plan["w"], {"left": "right", "right": "left"}
    return dict(plan, levels=[dict(lv, rooms=[dict(r, x=round(W - r["x"] - r["w"], 2)) for r in lv["rooms"]],
                                   openings=[dict(o, side=side.get(o["side"], o["side"]), pos=round(W - o["pos"] - o["width"], 2) if o["side"] in ("front", "back") else o["pos"])
                                             for o in lv["openings"]]) for lv in plan["levels"]])


# ---------- Том оффис ----------
def _office(L, S, n, left, front, flip):
    """Урд эгнээ: ресепшн, хурал, захирал, уулзалт; голд коридор; ар талд зүүнд ариун цэвэр, кофе, сервер, баруунд нээлттэй ажлын талбай."""
    cor = 1.65                                    # цэвэр 1.53 м: БНбД 31-03-22, 6.6.22 (10 м-ээс урт коридор)
    y1, y2 = front, round(front + cor, 2)
    if S - y2 < 5.6:
        return None
    small = L >= 24
    wc = round(min(3.4, S - y2 - 2.4), 2)
    rest = round(S - y2 - wc, 2)
    apart = rest < 4.6                            # кофе цэгийн ард серверт зай хүрэхгүй: урд эгнээнд, коридороос орно
    parts = [(5.2, 7.0), (4.6 if apart else 5.0, 7.2)] + ([(3.6, 4.6)] if small else []) + ([(2.0, 2.8)] if apart else []) + [(3.2 if apart else 3.6, 5.0)]
    got = _split(L, parts)
    if not got or max(got) > 10:
        return None
    names = ["Ресепшн", "Хурлын өрөө"] + (["Уулзалтын өрөө"] if small else []) + (["Сервер, агуулах"] if apart else []) + ["Захирлын өрөө"]
    rooms, x = [], 0.0
    for name, w in zip(names, got):
        rooms.append(_r(name, x, 0, w, front))
        x = round(x + w, 2)
    rooms.append(_r(GUEST, 0, y1, L, cor))
    half = round(left / 2 + 0.13, 2)
    rooms += [_r(MEN, 0, y2, half, wc), _r(WOMEN, half, y2, left - half, wc)]
    open_ = "Нээлттэй ажлын талбай"
    if not apart:                               # кофе цэг, сервер дээр дээрээ: хоёулаа нээлттэй талбайгаас орно
        k = round(rest * 0.58, 2)
        rooms += [_r("Кофе цэг", 0, y2 + wc, left, k), _r("Сервер, агуулах", 0, y2 + wc + k, left, rest - k)]
        doors = [["Кофе цэг", open_], ["Сервер, агуулах", open_]]
    else:
        rooms.append(_r("Кофе цэг", 0, y2 + wc, left, rest))
        doors = [["Кофе цэг", open_]]
    rooms.append(_r(open_, left, y2, L - left, S - y2))
    doors += [["Ресепшн", GUEST], [GUEST, open_], [GUEST, MEN], [GUEST, WOMEN]] + [[GUEST, q] for q in names[1:]]
    ops = [{"type": "door", "side": "front", "pos": 0.7, "width": 1.2 if n > 15 else 1.0}, {"type": "door", "side": "right", "pos": round(S - 1.9, 2), "width": 1.2 if n > 25 else 1.0}]
    x = got[0]
    ops += _windows("front", 2.3, x - 0.2, 6, 1.8)
    for w in got[1:]:
        ops += _windows("front", x + 0.2, x + w - 0.2, 3.6, 2.0)
        x = round(x + w, 2)
    ops += _windows("back", left + 0.2, L - 0.6, 3.6, 2.2) + _windows("right", y2 + 0.4, S - 2.3, 3.6, 2.0) + _windows("back", 0.6, left - 0.3, 6, 1.4)
    ops += _windows("right", 0.6, y1 - 0.4, 6, 1.6)
    p = P.normalize({"w": L, "d": S, "floors": 1, "storey": 3.6 if L * S > 250 else 3.3, "wall": 0.38, "roof": "flat", "purpose": "office", "occupants": n,
                     "levels": [{"rooms": rooms, "openings": _apart(ops), "doors": doors}]})
    return mirror(p) if flip else p


def office_in_range(w, d):
    return OFFICE_SPAN[0] <= max(w, d) <= OFFICE_SPAN[1] and OFFICE_DEPTH[0] < min(w, d) <= OFFICE_DEPTH[1]


def office_choices(w, d, n=0, top=3):
    """[(план, ажлын байр, нэг ширээнд м²)]: гүн (11-19 м) оффис. Эхнийх нь норм зөрчөөгүй, хэлсэн хүн багтсанаас хамгийн уужим."""
    import jarvis_interior as I
    if not office_in_range(w, d):
        return []
    L, S = max(w, d), min(w, d)
    out = []
    for left in (5.6, 6.4):
        for front in (4.4, 5.2):
            guess = n or 2 + int((L - left) * (S - front - 1.55) * 0.95 / I.GOOD_DESK_M2)
            p = _office(L, S, guess, left, front, False)
            if not p:
                continue
            p = p if w >= d else I._turn(p)
            chk, seats, openn, area = I.measure(p)
            if not n and openn and area / openn < I.MIN_DESK_M2:        # тоо хэлээгүй: нормын талбайд таарах тоогоор
                guess = max(3, seats - openn + int(area // I.MIN_DESK_M2))
                p["occupants"] = guess
                chk, seats, openn, area = I.measure(p)
            bad = sum({"fail": 10, "warn": 2}.get(c[0], 0) for c in chk) + 10 * len(P.access_problems(p))
            out.append((-bad + 30 * min(1.0, seats / guess) - 0.05 * front, len(out), p, seats, area / openn if openn else 0))
    out.sort(key=lambda t: (-t[0], t[1]))
    return [t[2:] for t in out[:top]]


# ---------- Оноо ----------
def _ramp(v, lo, hi):
    return max(0.0, min(1.0, (v - lo) / (hi - lo)))


def _hump(v, a, b, c, e):
    """b..c-д 1, a ба e-д 0."""
    return min(_ramp(v, a, b), 1 - _ramp(v, c, e))


def score(plan, got=None):
    """{'total', 'parts', 'facts'}: зурсан тавилга, өрөөний хэмжээ, хаалганаас. got: jarvis_cafe.measure-ийн хариу."""
    chk, seats, Bs = got or JC.measure(plan)
    lv, B = plan["levels"][0], Bs[0]
    rooms = lv["rooms"]
    names = [r["name"] for r in rooms]
    area = lambda *ks: sum(r["w"] * r["d"] for r in rooms if any(k in r["name"].lower() for k in ks))
    gross = plan["w"] * plan["d"]
    q, facts = {}, {}
    # зочны зам
    bad = P.access_problems(plan)
    links = P.door_links(lv, plan["w"], plan["d"])
    pairs = {frozenset((names[i], names[j])) for i, j, _ in links}
    hall = [i for i, r in enumerate(rooms) if JC._is_hall(r["name"])]
    wet = [i for i, r in enumerate(rooms) if P._kind(r["name"]) == "wet"]
    near = lambda i: {b if a == i else a for a, b, _ in links if i in (a, b)}
    direct = [i for i in wet if near(i) & set(hall)]
    via = [i for i in wet if i not in direct and any(near(j) & set(hall) and P.is_circulation(names[j]) for j in near(i))]
    entry = P._entry_room(lv, plan["w"], plan["d"])
    walk = next((c for c in chk if c[1].startswith("Оролтоос 915")), None)
    enter = entry in hall or (entry is not None and bool(near(entry) & set(hall)))
    q["guest"] = 0.0 if bad or not enter else 0.35 + 0.35 * (len(via) + 0.6 * len(direct)) / max(1, len(wet)) + 0.3 * {"pass": 1, "warn": 0.6}.get(walk and walk[0], 0)
    facts["guest"] = "; ".join(bad[:2]) if bad else ("гудамжнаас заал, коридороор ариун цэвэр" if enter and len(via) == len(wet) else "ариун цэврийн хаалга заал руу харсан" if enter else "орцноос заал руу шууд хаалга алга")
    # ажилтны зам
    outer = {i for o in lv["openings"] if o["type"] == "door" for i, r in enumerate(rooms) if any(
        s == o["side"] and a <= o["pos"] + o["width"] / 2 <= b for s, a, b in P._outer_sides(r, plan["w"], plan["d"]))}
    kit = [i for i, m in enumerate(names) if "гал тогоо" in m.lower()]
    own = any(i in outer or near(i) & outer - set(hall) for i in kit)
    serve = any(near(i) & set(hall) for i in kit)
    stock = any("агуулах" in names[j].lower() for i in kit for k in near(i) - set(hall) for j in near(k) | {k})
    q["staff"] = 0.4 * own + 0.35 * serve + 0.25 * stock
    facts["staff"] = ", ".join(t for ok, t in ((own, "ачааны тусдаа хаалга"), (serve, "гал тогооноос заал руу шууд"), (stock, "агуулах гал тогооны дэргэд")) if ok) or "тусдаа зам алга"
    # гарц, норм
    fails, warns = [c[1] for c in chk if c[0] == "fail"], [c[1] for c in chk if c[0] == "warn"]
    q["exits"] = max(0.0, 1 - 0.5 * len(fails) - 0.15 * len(warns))
    facts["exits"] = ("зөрчил: " + "; ".join(fails[:2])) if fails else (f"{len(warns)} анхааруулга" if warns else "бүх шалгуур хангасан")
    # суудал
    want = int(plan.get("occupants") or 0)
    use = sum(getattr(b, "open_area", 0) for b in Bs)
    per = use / seats if seats else 99
    soft_kind = plan["purpose"] == "lounge"
    q["seats"] = min(1.0, seats / want) ** 2 if want else _hump(per, NM.SEAT_M2[plan["purpose"]] - 0.15, NM.SEAT_M2[plan["purpose"]] - 0.01, 3.0 if soft_kind else 2.4, 4.5)
    facts["seats"] = f"{seats}" + (f"/{want} суудал" if want else " суудал") + f", нэг суудалд {per:.1f} м²"
    # төрөл
    t = {k: sum(getattr(b, "tables", {}).get(k, 0) for b in Bs) for k in ("four", "banq", "stool", "set")}
    soft = (5 * t["set"] + (2 if soft_kind else 1) * t["banq"]) / seats if seats else 0
    kinds = sum(v > 0 for v in t.values())
    q["mix"] = (_hump(soft, 0.1, 0.5, 0.85, 1.4) if soft_kind else 0.5 + 0.5 * _ramp(soft, 0.0, 0.12)) * 0.75 + 0.25 * _ramp(kinds, 1, 3)
    vip = sum(getattr(b, "vip", 0) for b in Bs)
    if soft_kind and gross >= 220:                  # том лаунжид тусгаарлагдсан тасалга
        q["mix"] = 0.8 * q["mix"] + 0.2 * (vip > 0)
    facts["mix"] = f"буйдантай {soft * 100:.0f}%, " + ", ".join(f"{n} {v}" for n, v in (("4 суудлын ширээ", t["four"]), ("буйдантай булан", t["set"]), ("2 суудлын", t["banq"]), ("барын сандал", t["stool"]), ("VIP суудал", vip)) if v)
    # харьцаа, хэмжээ
    share = (sum(rooms[i]["w"] * rooms[i]["d"] for i in hall) + area("vip")) / gross
    q["share"] = _hump(share, 0.42, 0.6, 0.76, 0.9)
    facts["share"] = f"зочны хэсэг {share * 100:.0f}%, гал тогоо {area('гал тогоо') / gross * 100:.0f}%"
    tech, store, need = area("техник"), area("агуулах"), 8 if seats <= 75 else 12
    slim = [r["name"] for r in rooms if max(r["w"], r["d"]) > 3.2 * min(r["w"], r["d"]) and not P.is_circulation(r["name"])]
    q["rooms"] = max(0.0, 1 - 0.5 * _ramp(tech / gross, 0.05, 0.12) - 0.3 * (1 - _ramp(store, 0, need)) - 0.2 * len(slim))
    facts["rooms"] = f"агуулах {store:.0f} м²" + (f", техникийн өрөө {tech:.0f} м²" if tech else "")
    wc = next((c for c in chk if c[1].startswith("Зочны ариун")), None)
    big = area("ариун цэвр") / gross
    q["wc"] = {"pass": 1.0, "warn": 0.5}.get(wc and wc[0], 0) * (1 - 0.6 * _ramp(big, 0.1, 0.16))
    facts["wc"] = wc[2].split(";")[0] if wc else "алга"
    glass = sum(o["width"] * 1.8 for o in lv["openings"] if o["type"] == "window" for i in hall
                if any(s == o["side"] and a <= o["pos"] + o["width"] / 2 <= b for s, a, b in P._outer_sides(rooms[i], plan["w"], plan["d"])))
    floor = sum(rooms[i]["w"] * rooms[i]["d"] for i in hall) or 1
    q["light"] = _ramp(glass / floor, 0.04, 0.13)
    facts["light"] = f"цонх шалны 1/{floor / glass:.0f}" if glass else "цонхгүй"
    return {"total": round(sum(q[k] * w for k, _, w in CRITERIA) / sum(w for *_, w in CRITERIA) * 100, 1), "parts": q, "facts": facts}


def _key(plan):
    """Хоёр план үндсэндээ адилхан эсэхийг ялгах түлхүүр: гал тогоо, ариун цэвэр, гол хаалга хаана, VIP хэд."""
    lv, W, D = plan["levels"][0], plan["w"], plan["d"]
    at = lambda k: next(((round((r["x"] + r["w"] / 2) / W * 3), round((r["y"] + r["d"] / 2) / D * 3)) for r in lv["rooms"] if k in r["name"].lower()), None)
    o = next(o for o in lv["openings"] if o["type"] == "door" and any(s == o["side"] and a <= o["pos"] <= b for r in lv["rooms"] if JC._is_hall(r["name"]) for s, a, b in P._outer_sides(r, W, D)))
    return at("гал тогоо"), at("ариун"), o["side"], round(o["pos"] / (W if o["side"] in ("front", "back") else D) * 2), sum("vip" in r["name"].lower() for r in lv["rooms"])


def ranked(plans, top=3):
    """[(план, оноо)] сайнаас нь, хоорондоо ялгаатай top хувилбар. Эхнийх нь хамгийн өндөр оноотой."""
    done = []
    for p in plans:
        got = JC.measure(p)
        done.append((p, score(p, got)))
    done.sort(key=lambda t: -t[1]["total"])
    out, seen = [], set()
    for p, q in done:
        k = _key(p)
        if k not in seen and (not out or q["total"] >= out[0][1]["total"] - 25 and q["parts"]["guest"] >= 0.75):
            seen.add(k)
            out.append((p, q))
        if len(out) == top:
            break
    return out


def report(items, pick=0):
    import jarvis_planner
    return jarvis_planner.report(items, pick, CRITERIA, FOOT)


RULE_WORDS = ["заалны төлөвлөлт", "заалын төлөвлөлт", "zaalnii tolovlolt", "zaaliin tolovlolt", "zaalnii tuluvlult", "кафе төлөвлөлтийн дүр", "лаунж төлөвлөлтийн дүр",
              "launj tolovloltiin dur", "bar tolovloltiin dur", "kafe tolovloltiin dur", "restoran tolovloltiin dur"]


def rules_text():
    out = ["Кофе шоп, ресторан, бар, лаунжийг төлөвлөх шалгуур (жин):"] + [f"- {n}: {w}" for _, n, w in CRITERIA] + ["Эх сурвалж:"]
    out += [f"- {what}. {src}\n  {url}" for what, src, url in SOURCES.values()]
    out.append(NM.sources_text(food=True))
    out.append("Жин, туслах хэсгийн хувь, суудлын холимгийн босго нь JARVIS-ийн сонголт. Зургийг эрх бүхий архитектор, инженер батална.")
    return "\n".join(out)
