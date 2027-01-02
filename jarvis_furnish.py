"""JARVIS: зурсан тавилгад (буйдан, сандал, ширээ) дэлгүүрийн бодит бараа тааруулах.

Хэмжээ нь зурсан байрандаа багтаж, хаалга, гарцыг хаахгүйг план дээр нь туршиж үзээд л сонгоно. Тохирохгүй бол ерөнхий тавилга хэвээр.
Айлын зурагт өнгөөр нь: шал, хана, мод, гал тогоотойгоо зохицох нь түрүүнд, түүн дотроос хямд нь (taste).
"""
import re

import jarvis_catalog as CT
import jarvis_harmony as HM
import jarvis_interior as JI

HEALTH = [("draw", "Айлд дэлгүүрийн буйдан, ширээ, сандал", "@furnish", {})]
HOME = {"sofa", "dtable", "dchair"}          # айлд дэлгүүрээс сонгодог нь; бусдыг нь JARVIS өөрөө зурна
ONLY = 0.55                                  # үүнээс доош оноотой өнгийг сонгохгүй: өөрийн тавилгаараа зурна
CORNER = re.compile(r"(?i)булан|corner|l-?shape|модул|modular")
# Барааны нэрэн дэх өнгө: (үгс, нэр, өнгө). Эхэнд нь тодотголтой нь
SHADES = tuple((re.compile(rf"(?i)(?<![a-zа-яөүё])(?:{w})(?![a-zа-яөүё])"), mn, h) for w, mn, h in (
    (r"light gr[ae]y|цайвар саарал", "цайвар саарал", "B9B7B2"), (r"dark gr[ae]y|хар саарал|бараан саарал|charcoal|graphite|anthracite", "бараан саарал", "55565A"),
    (r"хөх саарал|blue gr[ae]y", "хөх саарал", "7C8894"), (r"light brown|цайвар бор", "цайвар бор", "A98A6C"), (r"dark brown|хар бор|бараан бор|coffee", "бараан бор", "4E3A2E"),
    (r"dark green|хар ногоон", "бараан ногоон", "3F4F42"), (r"dark blue|navy|хар хөх", "бараан хөх", "35435A"), (r"off.?white|ivory|cream|milk|крем", "сүүн цагаан", "EAE3D6"),
    (r"beige|беж|шаргал|sand|linen|oat", "шаргал", "D2C2AA"), (r"taupe|mocha|мокка", "саарал бор", "9A8878"), (r"camel|cognac|caramel|tan|карамель", "карамель", "A9713F"),
    (r"walnut|хушга", "хушган", "6A4830"), (r"oak|царс|натурал|natural|wood", "царсан", "BD9A6C"), (r"white|цагаан", "цагаан", "EFEDE7"), (r"gr[ae]y|саарал", "саарал", "95938F"),
    (r"black|хар", "хар", "2B2B2D"), (r"brown|бор|хүрэн", "бор", "7A5A44"), (r"green|ногоон", "ногоон", "75836A"), (r"blue|хөх|цэнхэр", "хөх", "5E748C"),
    (r"pink|ягаан", "ягаан", "C99C97"), (r"orange|улбар", "улбар", "BF6B3A"), (r"yellow|шар", "шар", "CDA447"), (r"red|улаан", "улаан", "9A3B34")))

SIZED = {"mtable", "boss", "sofa", "dtable"}           # байрандаа багтахыг план дээр туршина
TRIES = 6                                    # нэг төрлөөс нээж үзэх барааны хуудас


def drawn(plan):
    """Тавилгын жагсаалттай зураг мөн эсэх (байшин, оффис, кафе, бар, дэлгүүр, салон, спа)."""
    return plan.get("purpose") == "office" or bool(JI.venue(plan)) or home(plan)


def home(plan):
    """Өрөөнүүдтэй айлын зураг. Нэг өрөөний хувилбар (jarvis_myroom) тавилгаа өөрөө сонгодог."""
    return plan.get("purpose", "house") in ("house", "apartment") and not plan.get("solo") and bool(plan.get("levels"))


def shade(r):
    """Барааны өнгө нэрээр нь: (монгол нэр, 'RRGGBB'), бичээгүй бол None. Зургийг нь татаж үзэхгүй."""
    return next(((mn, h) for rx, mn, h in SHADES if rx.search(r["name"])), None)


def taste(plan, style):
    """Айлын зургийн өнгөнүүд, тавилгыг үүнтэй тулгана: шал, хана, мод, гал тогооны тод өнгө, хэрэглэгчийн нэрлэсэн өнгө, сонгосон буйдан."""
    import jarvis_render3d as R3
    pal = R3.shop(plan, R3.PALETTE.get(style, R3.PALETTE["scandinavian"]))[0]
    _, anchor, get = HM.base(pal, plan)
    sofa = HM.HEX.search(((plan.get("products") or {}).get("sofa") or {}).get("color") or "")
    return {"floor": pal["floor"][1], "wall": (get("living").get("wall") or pal["wall"][1]), "wood": pal["wood"], "anchor": anchor, "want": get("living").get("main"),
            "eat": get("dining").get("main") or get("kitchen").get("main"), "style": CT.STYLE.get(style, CT.STYLE["scandinavian"])[0], "sofa": sofa and sofa.group()}


def rate(kind, r, t):
    """(оноо 0-1, шалтгаан): нэрэндээ өнгөтэй барааг зургийн өнгөнүүдтэй (taste) тулгана. Өнгөө бичээгүй нь дунд зэрэг."""
    got = shade(r)
    want = t["want"] if kind == "sofa" else t["eat"] if kind == "dchair" else None
    if not got:
        return 0.3 if want else 0.6, ""
    mn, h = got
    L, C, _ = HM.lch(h)
    if want:                                 # өнгөө хэрэглэгч нэрлэсэн: түүнд нь хамгийн ойр
        L2, C2, _ = HM.lch(want)
        s = 1 - 2.2 * abs(L - L2) - 3 * abs(C - C2) - (0 if HM.relation(h, want) >= 0.85 else 0.5)
        return max(0.0, s), f"{mn}: таны сонгосон өнгөнд ойр"
    near, s, why = [], 1.0, []
    for k, name, w in (("wood", "модтой", 0.45), ("anchor", "гал тогоотой", 0.35), ("sofa", "буйдантай", 0.45 if kind == "dchair" else 0)):
        if t[k] and w:
            q = HM.relation(h, t[k])
            s -= w * (1 - q)
            near += [name] if q >= 0.85 else []
    if {HM.tone(h), HM.tone(t["wall"])} == {"w", "c"}:
        s -= 0.25
    if kind != "dtable":                     # шалтайгаа уусахгүй, том талбайд тод өнгө авахгүй
        apart = abs(L - HM.lch(t["floor"])[0])
        s -= 0.25 * max(0.0, 1 - apart / 0.08)
        s -= 6 * max(0.0, C - 0.05)
        why += ["шалнаас ялгарна"] if apart >= 0.08 else []
    s -= 0.3 * (L < 0.4 and t["style"][0] not in ("саарал", "гантиг"))             # бараан том тавилга цайвар, дулаан маягт хүнд
    s += 0.08 * any(w in r["name"].lower() for c in t["style"] for w in CT.COLORS[c][1])
    return max(0.0, min(1.0, s)), f"{mn}: " + ", ".join(([", ".join(near) + " зохицно"] if near else []) + why) if near or why else mn


def resolve(kind, plan):
    """Хэрэглэгчийн "сандал" нь кофе шоп, ресторан, айлд зоогийн сандал; айлын "ширээ" нь хоолны ширээ."""
    if home(plan or {}):
        return {"chair": "dchair", "desk": "dtable"}.get(kind, kind)
    return "dchair" if kind == "chair" and JI.JC.is_food(plan or {}) else kind


def fits(plan, kind, r, sl=None):
    """'' = болно, үгүй бол шалтгаан."""
    sl = sl or JI.plan_slots(plan)
    if kind not in sl:
        return f"энэ зурагт {CT.FURN[kind]} алга"
    L, D = CT.furn_size(r.get("size"))
    if home(plan) and kind in SIZED:
        if not L or not D:
            return "хэмжээг нь дэлгүүр бичээгүй"
        (a, b), (c, d) = ((1700, 3200), (750, 1150)) if kind == "sofa" else ((1200, 2400), (700, 950)) if plan.get("eat") else ((1500, 2400), (700, 1100))
        if kind == "sofa" and CORNER.search(r["name"]):
            return "булангийн буйданг планд тавьдаггүй, шулуун буйдан сонгоно"
        if not (a <= L <= b and c <= D <= d):
            return f"{L}x{D} мм нь тохирохгүй: урт {a}-{b}, өргөн {c}-{d} мм байх ёстой"
        new = JI.plan_slots(dict(plan, products={**(plan.get("products") or {}), kind: r}))
        if not JI.bought({"products": {kind: r}}, new).get(kind):
            return f"{L}x{D} мм нь өрөөндөө багтахгүй (хаалга, гарц хаагдана)"
        lost = [k for k in ("_sofa_set", "_tv", "_dining", "_round_table", "_island", "_armchair") if new["all"].get(k, 0) < sl["all"].get(k, 0)]
        return "үүнийг тавибал бусад тавилга багтахгүй болно" if lost else ""
    if kind == "dtable":
        return "хоолны ширээг зөвхөн айлын зурагт оруулдаг, эндэхэд үнэ, холбоосыг нь л харуулна"
    if kind == "desk":
        if not L or not D:
            return "хэмжээг нь дэлгүүр бичээгүй"
        cell = sl[kind]["cell"]
        return "" if 1000 <= L <= cell and 500 <= D <= JI.DESK_D else f"{L}x{D} нь {cell:.0f}x{JI.DESK_D} мм байранд тохирохгүй"
    if kind in SIZED:
        if not L or (kind == "sofa" and not D):
            return "хэмжээг нь дэлгүүр бичээгүй"
        if kind == "mtable" and L < 1300 or kind == "boss" and L < 1200:
            return f"{L} мм урт нь хэт богино"
        test = dict(plan, products={**(plan.get("products") or {}), kind: r})
        return "" if JI.bought(test, JI.plan_slots(test)).get(kind) else f"{L} мм урттай нь өрөөндөө багтахгүй (хаалга, гарц хаагдана)"
    big = (min(600, sl[kind]["wide"]), 650) if "wide" in sl[kind] else (500, 560) if kind == "dchair" else (750, 750)
    return "" if not L or not D or (L <= big[0] and D <= big[1]) else f"{L}x{D} мм нь зурсан сандлаас том"


def note(kind, r, n):
    """Захиалахын өмнө лавлах зүйл."""
    L, D = CT.furn_size(r.get("size"))
    out = [] if L and D else ["өргөнийг нь дэлгүүр бичээгүй"] if L else ["хэмжээг нь дэлгүүр бичээгүй"]
    if CT._host(r["url"]) == "shinesongolt.mn":
        out.append("үлдэгдлийг лавлах")
    elif r.get("stock") is not None and r["stock"] < n:
        out.append(f"{n} ш хэрэгтэй, үлдэгдэл {r['stock']}")
    if kind in HOME and not shade(r):
        out.append("өнгийг нь зургаар нь шалгах")
    return ", ".join(out)


def _tasty(rows, kind, t):
    """Зохицох нь түрүүнд, ойролцоо оноотойгоос хямд нь. Зохицохгүй өнгөтэйг хасна. goal: яагаад сонгосон."""
    prices = sorted(r["price"] for r in rows)
    mid, out = prices[len(prices) // 2] if prices else 1, []
    for r in rows:
        s, why = rate(kind, r, t)
        if s >= (ONLY if not (kind == "sofa" and t["want"] or kind == "dchair" and t["eat"]) else 0.3):
            got = shade(r)
            out.append((s - 0.15 * min(3.0, r["price"] / mid), r["name"], dict(r, goal=why, **({"color": f"#{got[1]}"} if got else {}))))
    return [r for *_, r in sorted(out, key=lambda q: (-q[0], q[1]))]


def options(shops, plan, kind, rows, sl, below=None, want=1, style=None):
    """Тохирох бараанууд хямдаас нь; style өгвөл айлд өнгөний зохицлоор нь. below: үүнээс хямд нэгж үнэтэй нь. (жагсаалт, алдаа)"""
    good, short, errors, seen = [], [], [], 0
    n = sl[kind]["n"]
    todo = CT.rank([r for r in rows if r["kind"] == kind and r["price"] and not r["old"] and not r.get("sold")], "")
    pace, most = TRIES, want
    if home(plan):
        bad = re.compile(r"(?i)консол|console|бар(?:ны|ын)|bar chair|хүүхд|kids|суудалтай ор|ор болд|1 ?суудал|1 ?seat|single" + "|булан|corner" * (kind == "sofa"))
        todo = [r for r in todo if not bad.search(r["name"])]
        if style:
            if kind == "sofa":               # зохицсон дотроос өрөөний хэмжээнд ойрыг нь авахын тулд арай олныг цуглуулна
                most = want + 2
            todo, pace = _tasty(todo, kind, taste(plan, style)), 2 * TRIES      # хэмжээ нь зөвхөн барааны хуудсанд: зохицсоноосоо илүү олныг нь үзнэ
        else:
            todo = [dict(r, color=f"#{q[1]}") if (q := shade(r)) else r for r in todo]
    elif kind == "sofa":                     # 3-4 суудлынх ихэвчлэн багтдаггүй: 2 суудлынхыг заавал үзнэ
        small = [r for r in todo if re.search(r"(?i)\b2 ?(?:seat|суудал|хүн)", r["name"])][:TRIES - 2]
        todo = CT.rank(small + [r for r in todo if r not in small][:2], "")
    for r in todo:
        if below and r["price"] >= below or seen >= pace or len(good) >= most:
            break
        seen += 1
        why, tint = r.get("goal") or "", r.get("color") or ""
        r, err = shops.detail(r)
        r = dict(r, goal=why, color=tint) if home(plan) else r
        if err:
            errors.append(err)
        if fits(plan, kind, r, sl) or re.search(r"(?i)bar chair|барын", r["name"]):
            continue
        r["note"] = note(kind, r, n)
        enough = CT._host(r["url"]) == "shinesongolt.mn" or r.get("stock") is None or r["stock"] >= n
        (good if enough else short).append(r)
    if most > want:
        ideal = max(L for (L, _), _ in sl[kind]["sizes"])
        good = [r for _, r in sorted(enumerate(good), key=lambda q: 0.1 * q[0] + abs(CT.furn_size(q[1]["size"])[0] - ideal) / 1000)]
    return (good or short)[:want], errors


def auto(shops, plan, kinds=None, style=None):
    """Зурсан тавилгад дэлгүүрээс бараа сонгоно: ({төрөл: бараа}, алдаа, [олдоогүй төрлийн нэр])"""
    if not drawn(plan):
        return {}, [], []
    sl = JI.plan_slots(plan)
    kinds = [k for k in (kinds or CT.FURN) if k in sl and (k != "dtable" or home(plan))]
    if home(plan):                           # сандал нь ширээний урт, буйдангийн өнгөнөөс хамаарна
        kinds = [k for k in ("sofa", "dtable", "dchair") if k in kinds]
    if not kinds:
        return {}, [], []
    rows, errors, _ = shops.rows(set(kinds))
    out, lost = {}, []
    n = plan.get("furn")                      # шинэ зураг бүрт хамгийн хямд 3-аас ээлжилнэ; хуучин зурагт хамгийн хямд нь
    for k in kinds:
        now = dict(plan, products={**(plan.get("products") or {}), **out})
        if home(plan) and out:
            sl = JI.plan_slots(now)
        got, err = options(shops, now, k, rows, sl, want=1 if n is None else 3, style=style)
        errors += err
        if got:
            out.update(CT.clean({k: got[(n or 0) % len(got)]}))
        else:
            lost.append(CT.FURN[k])
    return out, errors, lost
