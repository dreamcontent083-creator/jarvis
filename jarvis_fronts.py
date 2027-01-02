"""JARVIS: гал тогооны нүүр, айлын болон оффисын тавилгын нүүрэнд дэлгүүрийн (эхлээд b2b-f.mn) бодит хавтан сонгох.

plan["products"]["front"] = гал тогооны нүүр (ТХ-1), ["cab"] = хувцасны шүүгээ, тавиур, орны шүүгээ (ТХ-2),
["deco"] = айлын ханын загварын хавтан (ТХ-3, jarvis_walls-ийн "wood" хэсгүүд). Мод нь онцлох хэсэг: нэг айлд тавилга, ханын загварын аль нэг нь л модон хээтэй,
нөгөө нь нэг өнгийн, чулуун эсвэл даавуун хээтэй (decors). Сонголт нь JARVIS-ийн зохиосон өнгөтэй
(jarvis_harmony, хэв маягийн мод) хамгийн ойр бараа. Дэлгээс, материалын түүвэр, үнийн дүн, 3D зураг, рендер бүгд эндээс авна.
Өнгийг барааны нэрээс ойролцоогоор авдаг: зөвхөн сонгох, рендерлэхэд хэрэглэнэ, зурагт өнгөний код гэж бичихгүй. Хэмжээ мм.
"""
import math
import re

import jarvis_harmony as HM
import jarvis_kitchen as KT

SITE = "b2b-f.mn"                    # хэрэглэгчийн сонгосон дэлгүүр: хавтанг эхлээд эндээс
ROLES = ("front", "cab", "deco")
CODE = {"front": "ТХ-1", "cab": "ТХ-2", "deco": "ТХ-3"}
NAME = {"front": "Гал тогооны нүүр", "cab": "Тавилгын нүүр", "deco": "Ханын загварын хавтан"}
KITCHEN = ("_kitchen", "_counter")
CASES = {"_wardrobe": (80, 2100), "_shelf": (100, 800), "_nightstand": (80, 500), "_tv": (0, 450)}      # хаалгатай хэсгийн доод, дээд түвшин
NEAR = 0.13                          # OKLab зай: үүнээс хол өнгийг "таарсан" гэж үзэхгүй
# Барааны нэрэнд байх үг → ойролцоо өнгө. Дараалал чухал: тодорхой нь түрүүнд
TINTS = (("white carrara", "E6E5E1"), ("pietra grigia", "3B3835"), ("crystal marble", "DAD7D0"), ("beige textile", "C6B8A3"), ("grey textile", "A19C94"), ("grey linen", "A8A59E"), ("white chromix", "D9D7D2"),
         ("chromix silver", "A09E9A"), ("platinum white", "ECECE8"), ("premium white", "F2F1ED"), ("white casella", "D8CDBD"), ("beige grey", "B5A48E"), ("sand beige", "CDBFA9"), ("carat beige", "D3C3A6"), ("soft beige", "D9CDB9"),
         ("sand yellow", "E2CF9C"), ("caramel", "C9A687"), ("cashmere", "CFC5B7"), ("dark taupe", "6E6359"), ("taupe", "9A8B7D"), ("angora", "C9C1B5"), ("pebble", "B4ADA3"), ("light grey", "CFCFCB"),
         ("stone grey", "A9A59D"), ("fog grey", "B9B9B6"), ("dust grey", "77777A"), ("monument", "8C8C89"), ("diamond grey", "55565A"), ("onyx", "4B4C4E"), ("graphite", "3F4144"), ("kiwi", "A3B565"),
         ("stone green", "8A9080"), ("sage", "8E9A86"), ("green", "7F8D72"), ("misty blue", "8FA3B0"), ("denim", "5B7186"), ("indigo", "35465C"), ("blue", "5F7890"), ("rusty red", "8E4334"), ("antique rose", "C9A79C"),
         ("rose", "C9A79C"), ("orange", "D9763A"), ("dark hunton", "5E4736"), ("lincoln walnut", "6A4B37"), ("parona walnut", "7A5A41"), ("walnut", "6E4E39"), ("abano", "6B5D50"), ("sevilla", "C9B08E"),
         ("tonsberg", "BFA27C"), ("hamilton", "C2A075"), ("vicenza", "B99C74"), ("kaisersberg", "BC9A6C"), ("natural casella", "C6A67E"), ("brown casella", "93704F"), ("santa fe", "A88560"), ("belmont", "8F6B4A"),
         ("sheffeld", "BE9767"), ("warm drift", "A08A72"), ("willow", "C9AB84"), ("dark grey fineline", "5E5A55"), ("medium grey fineline", "8E8880"), ("wenge", "33241C"), ("espresso", "33241C"), ("smoked", "4F3B2C"),
         ("ash", "CDB995"), ("beech", "C9A27C"), ("maple", "D9B98C"), ("pine", "D0AA74"), ("oak", "BD9A6C"), ("black", "262527"), ("хар", "262527"), ("beige", "D3C5AE"), ("white", "EFEDE7"), ("цагаан", "EFEDE7"),
         ("grey", "9D9B96"), ("gray", "9D9B96"), ("саарал", "9D9B96"), ("brown", "6B4A33"), ("бор", "6B4A33"), ("царс", "BD9A6C"), ("хушга", "6E4E39"))
ODD = re.compile(r"(?i)metallic|brushed|inox|chromix|bronze|marble|pietra|carrara|textile|linen|cobra|acapulco|гантиг")      # нүүрэнд өөрөө сонгохгүй хээ
GROUP = re.compile(r"(?i)дсп|mdf|мдф|chipboard|гялгар болон матт")                                                        # бүтэн хавтан; нимгэн хуулга, компакт биш

# Модгүй сонголтын загварын код, дэлгүүрт байгаагаас нь зураг бүрд өөр нэг нь. Тавилга тайван, хана нь тод эсвэл хээтэй
CAB = ("U156", "U702", "U705", "U220", "U665", "U727", "U740", "U708")
DECO = ("F416", "U740", "F204", "U665", "F426", "U830", "F206", "U638", "F637", "F417", "F800")
SLABS = (("carrara", "E9E8E5_8E9096"), ("pietra", "383531_857D72"), ("crystal marble", "DEDBD4_A9A39A"))      # гантиган хээ: өнгө, судал


# ---------- Бараа ----------
def tint(r):
    """Барааны ойролцоо өнгө "RRGGBB"; нэрээс нь мэдэгдэхгүй бол None."""
    low = f" {r['name'].lower()} "
    return next((h for w, h in TINTS if re.search(rf"(?<![a-zа-яөү]){w}(?![a-zа-яөү])", low)), None)


def is_wood(r):
    return bool(re.search(r"\bH\d{3,4}\b", r["name"]) or re.search(r"(?i)\b(?:oak|walnut|ash|beech|pine|maple|wood|acacia)\b|царс|хушга|модны хээ", r["name"]))


def far(a, b):
    """Хоёр өнгөний зай (OKLab)."""
    (l, c, h), (l2, c2, h2) = HM.lch(a), HM.lch(b)
    p = lambda c, h: (c * math.cos(math.radians(h)), c * math.sin(math.radians(h)))
    (x, y), (x2, y2) = p(c, h), p(c2, h2)
    return math.sqrt((l - l2) ** 2 + 4 * ((x - x2) ** 2 + (y - y2) ** 2))


def same_hue(goal, h):
    """Тод өнгөтэй нүүрт саарал хавтан "таарсан"-д тооцохгүй. Саармаг зорилтот өнгөд үргэлж үнэн."""
    (_, c, a), (_, c2, a2) = HM.lch(goal), HM.lch(h)
    return c < 0.025 or c2 > 0.012 and abs((a - a2 + 180) % 360 - 180) < 50


def material(r, h=None):
    """Хавтангийн рендерийн материал: мод, гантиг, даавуу, цементэн хээ эсвэл нэг өнгийн. Өнгө нь мэдэгдэхгүй бол None."""
    h, low = h or tint(r), r["name"].lower()
    if not h:
        return None
    slab = next((v for w, v in SLABS if w in low), None)
    if slab or re.search("marble|гантиг", low):
        return "slab:" + (slab or f"{h}_8F8A82")
    return f"{'wood' if is_wood(r) else 'weave' if re.search('textile|linen', low) else 'cement' if 'chromix' in low else 'matt'}:{h}"


def usable(rows):
    return [r for r in rows if r["kind"] == "board" and r["price"] and not r.get("sold") and GROUP.search(r.get("group") or "") and tint(r)]


def order(rows, goal, wood=None):
    """Нүүрэнд тохирох хавтангууд, хамгийн тохирохоос нь. goal: "RRGGBB", wood: модон хээтэй эсэх (None: хамаагүй)."""
    rows = [r for r in usable(rows) if not ODD.search(r["name"])]
    prices = sorted(r["price"] for r in rows)
    mid = prices[len(prices) // 2] if prices else 1
    key = lambda r: far(tint(r), goal) + 0.1 * (not same_hue(goal, tint(r))) + (0.12 if wood is not None and is_wood(r) != wood else 0) + 0.08 * max(0.0, r["price"] / mid - 1) + 0.03 * bool(r.get("order")) + 0.02 * bool(r["old"])
    return sorted(rows, key=lambda r: (key(r), r["name"]))


def boards(shops):
    """Хавтангууд: b2b-f.mn-ээс, тэр сайт жагсаалтад алга эсвэл хавтан нь уншигдаагүй бол бусад дэлгүүрээс. (мөрүүд, алдаа)"""
    errors = []
    if SITE in {r["site"] for r in shops.links()}:
        rows, errors, _ = shops.rows({"board"}, SITE)
        if usable(rows):
            return rows, errors
    rows, more, _ = shops.rows({"board"})
    return rows, list(dict.fromkeys(errors + more))


# ---------- План ----------
def home(plan):
    return plan.get("purpose", "house") in HM.HOME


def role(plan, name):
    """Тавилгын нүүр аль хавтангаар: 'front' | 'cab' | None."""
    if plan.get("purpose", "house") != "office" and not home(plan):
        return None                                    # кофе шоп, дэлгүүрийн тоног өөрийн хийцтэй
    if name == "_pantry":
        return "front"
    if name in KITCHEN:
        return "front" if home(plan) else "cab"
    return "cab" if name in CASES else None


def faces(w, name, a, b, ceil):
    """Нэг тавилгын хавтан ордог нүүрнүүд: [(u0, z0, u1, z1)]. Шил, зуух, задгай тавиур орохгүй."""
    import jarvis_elev as EL
    if name == "_kitchen":
        k, at = EL.kit(w, a, b, ceil), lambda u, v: sorted((EL.along(w, a, b, u / (b - a)), EL.along(w, a, b, v / (b - a))))
        out = []
        for u, v, kind in k["base"]:
            p, q = at(u, v)
            out += [(p, 100, q, KT.BASE_H - 20)] if kind != "oven" else [(p, 740, q, KT.BASE_H - 20)]
        for u, v, kind in k["tall"]:
            p, q = at(u, v)
            out += [(p, 100, q, 700), (p, 1300, q, k["top"])] if kind == "oven" else []      # шилэн өндөр шүүгээ
        for u, v, z0, z1, kind in k["wall"]:
            p, q = at(u, v)
            out += [(p, z0, q, z1)] if kind in ("door", "hood") else []
        return out
    if name == "_counter":
        n, busy = max(1, int(round((b - a) / 600))), [(p, q) for _, p, q in w["open"]]
        cells = [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]
        return [(a, 100, b, 810)] + [(p, 1450, q, 2150) for p, q in cells if not EL._hit(p, q, busy)]
    if name == "_fridge":
        return [(a, 100, b, KT.top_z(ceil))]
    if name == "_pantry":                              # голын кофены нүх задгай
        import jarvis_modern as MD
        return [(a, 100, b, MD.PANTRY[2]), (a, MD.PANTRY[3], b, KT.top_z(ceil))]
    import jarvis_wardrobe as WR
    q = WR.of_wall(w, a, b, ceil) if name == "_wardrobe" else None
    if q:                                              # таазанд тулсан шүүгээ: модон хавтан нь шургуулганы зурвас, хаалга нь цайвар
        at = lambda u: EL.along(w, a, b, u / (b - a))
        return [(min(at(p), at(r)), z0, max(at(p), at(r)), z1) for p, z0, r, z1, kind in WR.faces(q) if kind == "band"]
    lo, hi = CASES[name]
    return [(a, lo, b, hi)]


def panels(d):
    """Загварын тавилгын хавтангаар хийх хэсгүүд."""
    return [s for s in d["parts"] if s["m"] in ("wood", "wood2")]


def deco(plan, t):
    """Энэ ханын загвар дэлгүүрийн хавтангаар (ТХ-3) хийгдэх үү. Хэрэглэгч энэ өрөөний модыг өөрөө нэрлэсэн бол үгүй."""
    import jarvis_veneer as NV
    import jarvis_walls as WD
    d, z = t["wall"].get("design"), WD.zone_of(t)
    if not d or not home(plan) or not panels(d) or NV.wood_hex(plan, z):
        return False
    asked = HM.clean(plan.get("tones"))
    return not HM.exact("wood", {**asked.get("all", {}), **asked.get(z, {})}.get("wood"))


def mark(plan, walls, ceil):
    """Дэлгээс бүрт t["wall"]["fronts"] = [(код, [нүүр])]: зөвхөн бараа сонгосон үүрэгт. Сонгоогүй зураг өмнөх шигээ."""
    have = plan.get("products") or {}
    if not any(k in have for k in ROLES):
        return
    for t in walls:
        w, out = t["wall"], []
        cooks = any(n == "_kitchen" and f for n, _, _, f in w["items"])
        for name, a, b, face in w["items"]:
            r = role(plan, name)
            if name == "_fridge" and cooks and home(plan) and not any(k == "window" and p < b and q > a for k, p, q in w["open"]):
                r = "front"                            # шүүгээнд суулгасан хөргөгч (jarvis_elev-тэй ижил нөхцөл)
            if face and r in have and b - a > 100:
                out.append((CODE[r], faces(w, name, a, b, ceil)))
        if "deco" in have and deco(plan, t):
            import jarvis_walls as WD
            w["design"]["deco"] = names(plan)[CODE["deco"]].split(": ", 1)[1]
            out.append((CODE["deco"], [WD._bounds(s) for s in panels(w["design"])]))
            w["deco"] = WD.area(dict(w["design"], parts=panels(w["design"])))
        if out:
            w["fronts"] = out


def names(plan):
    """{'ТХ-1': 'Гал тогооны нүүр: Egger ...'}: дэлгээс, материалын түүврийн хүснэгтэд."""
    import jarvis_catalog as CT
    have = CT.clean((plan or {}).get("products"))
    return {CODE[k]: NAME[k] + ": " + CT.label(k, have[k], 56) for k in ROLES if k in have}


def area(w):
    """{'ТХ-1': мм²}: дэлгээсэнд харагдах нүүрний талбай."""
    out = {}
    for code, boxes in w.get("fronts") or ():
        out[code] = out.get(code, 0) + (w["deco"] if code == CODE["deco"] else sum((c - a) * (d - b) for a, b, c, d in boxes))
    return out


def draw(D, w):
    """Дэлгээсний нүүрэн дээрх хавтангийн тэмдэг: тавилга бүрийн хамгийн том нүүрний голд. Ханын загварынх (ТХ-3) ханын тэмдэгт нь бичигдэнэ (jarvis_elev.draw_wall)."""
    for code, boxes in w.get("fronts") or ():
        if code == CODE["deco"]:
            continue
        a, b, c, d = max(boxes, key=lambda q: (min(q[2] - q[0], 3 * (q[3] - q[1])) * (q[3] - q[1]), -q[0]))
        x = (a + c) / 2 - ((c - a) / 4 if c - a > 620 else 0)      # хоёр хаалганы заагаас зүүн тийш
        D.text("A-ANNO-TEXT", code, (x, b + (d - b) * 0.42), 1.8)


def needs(plan, walls):
    """Энэ зурагт ямар үүрэгт хавтан хэрэгтэй вэ."""
    got = {role(plan, n) for t in walls for n, _, _, f in t["wall"]["items"] if f}
    got |= {"deco"} if any(deco(plan, t) for t in walls) else set()
    return [k for k in ROLES if k in got]


def decors(plan, walls=()):
    """{'cab' | 'deco': загварын кодууд, эхнийхээс нь}: модгүй хавтан авах үүргүүд. Дутуу үүрэг нь модон хээтэй. Хэрэглэгч модны өнгөө нэрлэсэн бол хоосон."""
    if not home(plan) or (plan.get("veneer") or {}).get("named"):
        return {}
    import jarvis_walls as WD
    n, now = (KT.seed(plan) + int((plan.get("wallart") or {}).get("v") or 0) * 2654435761) % 2 ** 32 >> 7, (plan.get("products") or {}).get("deco")
    wood = any(deco(plan, t) and WD.woody(t.get("mat")) for t in walls) or not walls and now and is_wood(now)
    way = 1 if wood else n % 3                             # 0: тавилга нь мод, 1: ханын загвар нь мод, 2: аль нь ч биш
    turn = lambda codes, k: codes[k % len(codes):] + codes[:k % len(codes)]
    return {k: turn(codes, n // 3) for k, codes, no in (("cab", CAB, 0), ("deco", DECO, 1)) if way != no}


def by_code(rows, codes):
    """Кодын дарааллаар дэлгүүрт байгаа эхний хавтан, ижил загвараас хямд нь. Алга бол None."""
    for c in codes:
        got = [r for r in usable(rows) if r["name"].upper().startswith(c + " ") and not r["old"]]
        if got:
            return min(got, key=lambda r: (bool(r.get("order")), r["price"], r["name"]))
    return None


def goals(plan, style):
    """{'front': (өнгө, мод эсэх, хэрэглэгч өнгөө нэрлэсэн эсэх), 'cab': ...}: зохиосон өнгө, түүнд ойр хавтан хайна."""
    import jarvis_render3d as R3
    bare = dict(plan, products={k: v for k, v in (plan.get("products") or {}).items() if k not in ROLES})
    pal = R3.shop(bare, R3.PALETTE.get(style, R3.PALETTE["scandinavian"]))[0]
    out = {"cab": (pal["wood"], True, False), "deco": (pal["wood"], True, False)}
    if home(plan):
        kit, _, get = HM.base(pal, bare)
        out["front"] = (kit["front"], kit["skin"] == "wood", bool(get("kitchen").get("front")))
    return out


def fill(shops, plan, style, walls, only=None, skip=()):
    """Сонгосон хавтангууд: ({үүрэг: бараа}, анхааруулга). only: зөвхөн эдгээр үүрэг, skip: санал болгохгүй барааны хаягууд ("өөр болго")."""
    import jarvis_catalog as CT
    want = [k for k in needs(plan, walls) if (k in only if only else k not in (plan.get("products") or {}))]
    if not want:
        return {}, []
    rows, errors = boards(shops)
    rows, goal, out, plain = [r for r in rows if r["url"] not in skip], goals(plan, style), {}, decors(plan, walls)
    for k in want:
        hexa, wood, asked = goal[k]
        best = by_code(rows, plain.get(k, ())) or next(iter(order(rows, hexa, wood)), None)
        if not best or asked and (far(tint(best), hexa) > NEAR or not same_hue(hexa, tint(best))):
            errors.append(f"{CT.KIND_MN[k]}: " + ("сонгосон өнгөнд тань ойр хавтан дэлгүүрт алга, ерөнхий өнгөөр зурлаа" if best else "тохирох хавтан олдсонгүй"))
            continue
        out[k], err = own(shops, best, k, plan)
        errors += [err] if err else []
    return CT.clean(out), errors


def own(shops, r, k, plan):
    """Барааны хуудаснаас код, хэмжээг нөхөж, тухайн үүргийн бараа болгоно. (бараа, алдаа)"""
    r, err = (r, "") if r["old"] else shops.detail(dict(r, kind="board"))
    return dict(r, kind=k, color="#" + tint(r) if tint(r) else "", goal=sign(plan, k)), err


def sign(plan, k):
    """Хавтанг ямар өнгөний хүсэлтэд сонгосны тэмдэг: хэрэглэгч гал тогоо, модныхоо өнгийг дараа нь солибол зөрнө."""
    if k != "front":
        return f"mod {(plan.get('veneer') or {}).get('wood') or ''}".strip()
    t = plan.get("tones") or {}
    w = {**(t.get("all") or {}), **(t.get("kitchen") or {})}
    return "ongo " + " ".join(f"{f}={w[f]}" for f in ("front", "temp", "v") if w.get(f))


def stale(plan):
    """Өнгө нь солигдсон тул дахин сонгох үүргүүд."""
    have = plan.get("products") or {}
    return [k for k in ROLES if k in have and (have[k].get("goal") or "").strip() != sign(plan, k).strip()]


def kit(plan, k):
    """jarvis_harmony-ийн гал тогоонд сонгосон хавтангийн өнгө, хээг өгнө. Хэрэглэгч дараа нь өөр өнгө хүссэн бол хүрэхгүй."""
    r = (plan.get("products") or {}).get("front")
    h = str((r or {}).get("color") or "")[1:]
    if not HM.HEX.fullmatch(h) or "front" in stale(plan):
        return k
    skin = "wood" if is_wood(r) else "matt" if k["skin"] == "wood" else k["skin"]
    return dict(k, front=h, skin=skin, text=f"{r['name']} хавтан нүүр," + k["text"].split(" нүүр,", 1)[-1])


def skin(plan, role="cab"):
    """Рендерт тавилгын нүүрний (role="deco": ханын загварын) материал, жишээ нь "wood:RRGGBB", эсвэл None."""
    r = (plan.get("products") or {}).get(role)
    h = str((r or {}).get("color") or "")[1:]
    return material(r, h) if HM.HEX.fullmatch(h) and role not in stale(plan) else None


def cheaper(shops, now, k, plan, most=5):
    """Одоогийн хавтантай ойролцоо өнгөтэй, хямд хавтангууд, хэмжээ нь тодорхой. (бараанууд, алдаа)"""
    if not tint(now):
        return [], []
    rows, errors = boards(shops)
    near = [r for r in order(rows, tint(now), is_wood(now)) if r["price"] < (now["price"] or 0) and far(tint(r), tint(now)) <= NEAR and is_wood(r) == is_wood(now)]
    out = []
    for r in sorted(near, key=lambda r: (r["price"], r["name"]))[:most]:
        r, err = own(shops, r, k, plan)
        errors = errors + [err] if err and err not in errors else errors
        out.append(r)
    return out, errors


def choices(shops, plan, style, k, req, limit=6):
    """Чатад санал болгох хавтангууд: нэрлэсэн өнгө, код, брэндээр, эс бол зохиосон өнгөтэй ойроос нь. search()-ийн бүтцээр."""
    import jarvis_catalog as CT
    rows, errors = _rows_for(shops, req)
    rows, loose = CT.narrow(usable(rows), req)
    goal = goals(plan, style)[k] if plan and k in goals(plan, style) else ("DCD2C2", None, False)
    now = ((plan or {}).get("products") or {}).get(k) or {}
    named = req.get("colors") or req.get("codes")
    rows = [r for r in (rows if named and not loose else order(rows, goal[0], goal[1])) if r["url"] != now.get("url") or req.get("codes")]
    if named and not loose:
        rows = sorted(rows, key=lambda r: (bool(ODD.search(r["name"])), bool(r.get("order")), r["price"], r["name"]))
    return {"rows": [dict(r, kind=k) for r in rows[:limit]], "errors": errors, "loose": loose, "total": len(rows)}


def _rows_for(shops, req):
    if req.get("site"):
        rows, errors, _ = shops.rows({"board"}, req["site"])
        return rows, errors
    return boards(shops)
