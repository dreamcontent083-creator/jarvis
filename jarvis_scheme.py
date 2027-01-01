"""JARVIS: өрөөний бүтэн зохицол. Тааз, хана, шал, мод, буйдан, өргөлт өнгө, ТВ хана, таазны загварыг ХАМТАД нь оноож, хамгийн зохихыг сонгоно.

Нэг өрөөний хувилбарт (jarvis_myroom) ажиллана. Хэв маягийн өөрийн сонголт эхлэл нь: оноо нь мэдэгдэхүйц дээшилж байж л өөрчилнө.
Дүрэм (OKLCH: L гэрэлтэй байдал, C ханалт, H өнгөний өнцөг):
  1. доороосоо дээш цайрна: шал хананаас бараан, тааз хамгийн цайвар (бараан хэв маягт тааз, хана ижил бараан байж болно)
  2. шал, тавилгын мод нь ижил эсвэл тод ялгаатай; бараг ижил мөртлөө зөрсөн хоёр мод муухай
  3. хана, шалны аяс (дулаан, хүйтэн) зөрчилдөхгүй
  4. буйдан шал, хана хоёроос ялгарна, өнгө нь тэдэнтэй дугуй дээр зохицно
  5. ханасан том талбай нэгээс илүүгүй; өрөөнд цайвар, бараан хоёулаа байна
  6. модон гадаргуу (шал, тааз, ТВ хана) гурвуулаа мод бол хэтэрнэ; хоёр нь зүгээр
  7. намхан, жижиг, харанхуй өрөөнд гүн нүдтэй тааз, бараан ТВ хана даруулна
Хэрэглэгчийн зургаас (jarvis_ideas) авсан өнгө, шал, тааз: зөвхөн нэг хувилбарт, тэр хэв маяг, өрөөнд зохивол. Бусад нь JARVIS-ийн өөрийн сангаас хэвээр.

plan["scheme"] = {"floor": [хэлбэр, "RRGGBB"], "ceil": "RRGGBB", "sofa": буйдангийн код, "score": 0-100, "from": санааны дугаар}
"""
import jarvis_harmony as HM
import jarvis_styles as S
import jarvis_tvwall as TW

HEALTH = [
    ("draw", "Тааз, хана, шал, тавилгын зохицол", "@scheme", {}),
]

# Сангийн буйдан бүрийн бодит өнгө (загварын гадаргуугаас хэмжсэн)
SOFA = {"B07K94M78Y": "D4D4CE", "B07HYYBHNK": "AEA28A", "B07K9JL76J": "342E2C", "B07QFP4ZRG": "B9B8B8", "B075X4PTRL": "25391F", "B072C8Q9N5": "DDD1B9", "B07B4G5YWH": "847C73", "B07B4MDGDF": "B7B3AC",
        "B082QCW3NJ": "A49989", "B072C8Q9RF": "302B26", "B07JBB5PHH": "9D6A2A", "B0831X3864": "C0B4A1", "B07JW75VPC": "554C48", "B07K8YVLGH": "2A221F", "B082QDZLRC": "8A5E40", "B082TCF1YZ": "65595C"}
WOODEN = ("plank", "herringbone")
# AI-ийн хэлэх таазны хэлбэр → jarvis_ceiling.TYPES
CEILINGS = {"flat": ("slot", "plain flat ceiling"), "tray": ("tray", "stepped tray with a hidden light strip"), "soft": ("soft", "stepped tray with rounded corners"), "ring": ("ring", "round recess"),
            "island": ("island", "floating panel with a glowing edge"), "lines": ("lines", "linear light strips"), "frame": ("frame", "rectangular light frame"), "slats": ("slats", "wooden slats or beams"),
            "coffer": ("coffer", "coffered grid"), "track": ("track", "black track with spotlights"), "concrete": ("concrete", "exposed concrete")}
RULES = {  # түлхүүр: (жин, сайн үед, муу үед)
    "light": (2.0, "шалнаас тааз руу цайрна", "шал, хана, таазны гэрэлтэй байдал ялгарахгүй байна"),
    "wood": (2.0, "шал, тавилгын мод зохицсон", "шал, тавилгын мод бараг ижил мөртлөө зөрж байна"),
    "under": (1.6, "хана, шалны аяс нэг", "хана, шалны дулаан, хүйтэн аяс зөрж байна"),
    "sofa": (2.2, "буйдан шал, хананаас тод ялгарна", "буйдан шал эсвэл хананд уусаж байна"),
    "hue": (1.6, "буйдан, өргөлт, хөшиг зохицсон", "буйдан, өргөлтийн өнгө зөрчилдөж байна"),
    "calm": (1.2, "нэг л тод өнгөтэй, тайван", "тод өнгө олон байна"),
    "range": (1.0, "цайвар, бараан тэнцвэртэй", "бүгд нэг аястай, гүнгүй байна"),
    "woods": (1.4, "модон гадаргуу хэтрээгүй", "шал, тааз, ТВ хана бүгд мод болсон"),
    "space": (1.4, "тааз, ТВ хана өрөөний хэмжээнд зохино", "тааз эсвэл ТВ хана энэ өрөөнд даруулна"),
}
GAIN = 4                 # оноо үүнээс бага дээшлэх бол хэв маягийн өөрийн сонголт үлдэнэ


# ---------- plan["scheme"] ----------
def clean(v):
    """Зөвхөн танигдсан утгууд; юу ч үлдээгүй бол {}."""
    v, out = v if isinstance(v, dict) else {}, {}
    f = v.get("floor")
    if isinstance(f, (list, tuple)) and len(f) == 2 and f[0] in S.FLOORS and HM.HEX.fullmatch(str(f[1])):
        out["floor"] = [f[0], f[1].upper()]
    if HM.HEX.fullmatch(str(v.get("ceil") or "")):
        out["ceil"] = v["ceil"].upper()
    if v.get("sofa") in SOFA:
        out["sofa"] = v["sofa"]
    for k in ("score", "from"):
        if isinstance(v.get(k), int) and v[k] >= 0:
            out[k] = v[k]
    return out


def paint(plan, pal):
    """Рендерийн палитрт шал, таазны сонголтыг тавина."""
    q = clean(plan.get("scheme"))
    return {**pal, **({"floor": tuple(q["floor"])} if "floor" in q else {}), **({"ceil": q["ceil"]} if "ceil" in q else {})}


def finish(plan, fin):
    """Зургийн материалын хүснэгт: өөрчилсөн шалыг рендертэй ижил бичнэ."""
    q = clean(plan.get("scheme"))
    return (f"{named(q['floor'][1])} {S.FLOORS[q['floor'][0]]}".capitalize(), *fin[1:]) if "floor" in q else tuple(fin)


def named(h):
    """Өнгийг хэрэглэгчид хэлэх үг: модны, шавардлагын бор аясыг гэрэлтэй байдлаар нь."""
    L, C, H = HM.lch(h)
    if C >= 0.015 and 30 <= H <= 100:
        return next(n for lim, n in ((0.86, "цөцгий"), (0.72, "шаргал"), (0.58, "цайвар бор"), (0.44, "бор"), (0, "хүрэн")) if L >= lim)
    return S.color_name(h)


# ---------- Үнэлгээ ----------
def _clip(v):
    return max(0.0, min(1.0, v))


def judge(p):
    """(0-100 оноо, {дүрэм: 0-1}). p: ceil, wall, floor, wood, sofa, accent, curtain (RRGGBB), floor_kind, ceiling (загвар), tv (жор | None), area, h, glass, dark (бараан хэв маяг)."""
    L = {k: HM.lch(p[k]) for k in ("ceil", "wall", "floor", "wood", "sofa", "accent")}
    lc, lw, lf, lm, ls = (L[k][0] for k in ("ceil", "wall", "floor", "wood", "sofa"))
    out = {}
    out["light"] = 0.5 * _clip((lw - lf + 0.02) / 0.12) + 0.5 * (1.0 if p.get("dark") else _clip((lc - lw + 0.03) / 0.05))
    if p["floor_kind"] in WOODEN:
        d, h = abs(lf - lm), HM._gap(L["floor"][2], L["wood"][2])
        out["wood"] = 1.0 if d <= 0.035 and h <= 14 else _clip(0.15 + (d - 0.03) / 0.10) * (1.0 if h <= 30 else 0.7)
    else:
        out["wood"] = _clip(0.5 + abs(lf - lm) / 0.2)
    gap = HM._gap(L["wall"][2], L["floor"][2])
    out["under"] = 1.0 if min(L["wall"][1], L["floor"][1]) < 0.012 or gap <= 40 else _clip(1.0 - (gap - 40) / 90 * _clip(L["wall"][1] / 0.02))
    apart = lambda a, b: _clip((abs(L[a][0] - L[b][0]) + 1.2 * abs(L[a][1] - L[b][1])) / 0.13)
    out["sofa"] = min(0.55 + 0.45 * apart("sofa", "floor"), 0.7 + 0.3 * apart("sofa", "wall"))          # доор нь хивс байдаг, цайвар хананд цайвар буйдан ч болно
    pairs = [("sofa", "accent"), ("sofa", "floor"), ("accent", "wood")]
    out["hue"] = sum((1.0 if min(L[a][1], L[b][1]) < 0.022 else HM.relation(p[a], p[b])) * w for (a, b), w in zip(pairs, (0.5, 0.25, 0.25)))
    earth = lambda c: 35 <= c[2] <= 82 and c[1] < 0.10                      # мод, арьсны байгалийн бор нь "тод өнгө" биш
    loud = sum(L[k][1] > lim and not (k != "wall" and earth(L[k])) for k, lim in (("wall", 0.045), ("sofa", 0.06), ("accent", 0.075), ("floor", 0.085)))
    out["calm"] = 1.0 if loud <= 1 else 0.6 if loud == 2 else 0.2
    every = [lc, lw, lf, lm, ls]
    out["range"] = _clip((max(every) - min(every)) / 0.38)
    tv, n = p.get("tv"), int(p["floor_kind"] in WOODEN) + int(p.get("ceiling") == "slats")
    planks = sum(w for side in ("left", "right") for k, w in tv[side] if k in ("slat", "panel", "tall", "shelf")) if tv else 0
    share = planks + (0.4 if tv and tv["mid"] == "wood" else 0) + (0.15 if tv and tv["cab"]["front"] == "wood" else 0)
    out["woods"] = 1.0 if n + _clip(share / 0.35) <= 2.0 else 0.35 if n + _clip(share / 0.35) >= 2.8 else 0.65
    low, tight = p["h"] < 2.6, p["area"] < 16 or p["glass"] < 0.08
    bad = 0.5 * (low and p.get("ceiling") in ("coffer", "raft", "tray", "soft", "ring")) + 0.3 * (p["area"] < 14 and p.get("ceiling") == "coffer") + 0.5 * (tight and bool(tv) and tv["mood"] == "dark")
    bad += 0.4 * (tight and lw < 0.6) + 0.2 * (tight and ls < 0.35)
    out["space"] = _clip(1.0 - bad)
    return round(100 * sum(RULES[k][0] * v for k, v in out.items()) / sum(RULES[k][0] for k in out)), out


def say(marks, most=3):
    """[давуу тал], [дутагдал]: үгээр."""
    top = sorted((k for k, v in marks.items() if v >= 0.85), key=lambda k: -RULES[k][0])
    return [RULES[k][1] for k in top[:most]], [RULES[k][2] for k, v in marks.items() if v < (0.65 if k == "sofa" else 0.5)]


# ---------- Планаас ----------
def room(plan):
    """Ганц өрөөний баримт: бүс, дотор талбай, өндөр, цонхны харьцаа."""
    import jarvis_elev as EL
    import jarvis_finish as FN
    r = plan["levels"][0]["rooms"][0]
    w, d = plan["w"] - 0.76, plan["d"] - 0.76
    glass = sum(o["width"] * o.get("height", 1.5) for o in plan["levels"][0]["openings"] if o["type"] == "window")
    return {"zone": FN.zone(plan, EL._kind(r["name"]), r["name"]), "w": w, "d": d, "area": w * d, "h": EL.ceiling_z(plan) / 1000, "glass": glass / (w * d)}


def parts(plan, at=None):
    """judge-д өгөх утгууд: рендерт гарах яг тэр өнгөөр."""
    import jarvis_ceiling as CL
    import jarvis_render3d as R
    import jarvis_walls as WD
    at = at or room(plan)
    pal = paint(plan, R.shop(plan, R.PALETTE.get(plan.get("style"), R.PALETTE["scandinavian"]))[0])
    t = HM.clean(plan.get("tones"))
    t = {**t.get("all", {}), **t.get(at["zone"], {})}
    wood = HM.exact("wood", t.get("wood"))
    q, key = clean(plan.get("scheme")), ((plan.get("wallart") or {}).get("rooms") or {}).get(at["zone"])
    wall = t.get("wall") or pal["wall"][1]
    sofa = SOFA[q["sofa"]] if at["zone"] == "living" and q.get("sofa") else t.get("main") or pal["fabric"]
    return {"ceil": pal["ceil"], "wall": wall, "floor": pal["floor"][1], "floor_kind": pal["floor"][0], "wood": wood[1] if wood else pal["wood"], "sofa": sofa, "accent": t.get("accent") or pal["fabric"],
            "ceiling": CL.pick(plan, at["zone"], 0, at["w"] * 1000, at["d"] * 1000), "tv": WD.SETS.get(key) if at["zone"] == "living" else None, "dark": HM.lch(pal["ceil"])[0] < 0.6, **{k: at[k] for k in ("area", "h", "glass")}}


def _shift(h, dL, toward=None):
    L, C, H = HM.lch(h)
    if toward is not None and C > 0.004:
        H, C = toward, min(C, 0.02)
    return HM.hexa(_clip(L + dL), C, H)


def sofa_length(plan):
    """Планд тавигдсан буйданы урт, м; 2 м-ээс богино эсвэл байхгүй бол None."""
    import jarvis_acadpro as PR
    import jarvis_light as LT
    B, _ = PR.floor_ops(plan, 0, 100, PR.opening_types(plan), grid=PR.shared_axes(plan), furniture_fn=LT.furniture_fn(plan), tables=False)
    L = max((L for name, _, L, _ in B.items if name == "_sofa_set"), default=0) / 1000
    return L if L >= 2.0 else None


def fit(plan, fixed=(), turn=0):
    """Планы тааз, шал, хана, буйдан, ТВ ханыг хамтад нь тааруулна. fixed: хэрэглэгчийн зургаас авсан, хөдөлгөхгүй нь. (план, [өөрчилсөн мөр])."""
    import jarvis_ceiling as CL
    import jarvis_models as MD
    import jarvis_myroom as M
    import jarvis_walls as WD
    at = room(plan)
    zone, style = at["zone"], plan.get("style")
    plan = dict(plan)
    own = clean(plan.get("scheme"))
    L = sofa_length(plan) if zone == "living" else None
    seats = [k.split(":")[1] for k in MD.sofas(style, L, at["area"])][:4] if L else []
    if seats:
        seats = seats[turn % len(seats):] + seats[:turn % len(seats)]
        plan["scheme"] = dict(own, sofa=seats[0])
    base = parts(plan, at)
    start, _ = judge(base)
    hue = HM.lch(base["floor"])[2]
    floors = [(base["floor"], 0.0)] + ([] if "floor" in fixed else [(_shift(base["floor"], d), 1.0 + abs(d) * 20) for d in (-0.12, -0.07, 0.07, 0.12) if 0.30 < HM.lch(base["floor"])[0] + d < 0.84])
    t = HM.clean(plan.get("tones")).get("all", {})
    walls = [(base["wall"], 0.0)] + ([] if "wall" in fixed or not t.get("wall") else [(_shift(base["wall"], d, h), 1.0 + abs(d) * 20) for d in (-0.04, 0.0, 0.03) for h in (None, hue) if (d or h is not None) and HM.lch(base["wall"])[0] + d < 0.965])
    tops = [(base["ceiling"], 0.0)]
    if "ceiling" not in fixed and plan.get("light") and CL.clean(plan.get("ceilings")):
        tops += [(k, 0.8) for k in CL.options(plan, zone, at["w"] * 1000, at["d"] * 1000) if k in CL.pool_of(plan) and k != base["ceiling"]]
    key, tvs = ((plan.get("wallart") or {}).get("rooms") or {}).get(zone), [(None, 0.0)]
    if key in WD.SETS:
        tvs = [(key, 0.0)]
        if "tv" not in fixed:
            tvs += [(k, 1.0 + n) for n, k in enumerate(M.tv_ranked(plan, style)[:4]) if k != key]
    best = None
    for f, cf in floors:
        for w, cw in walls:
            for c, cc in tops:
                for s, cs in [(k, 2.0 * n) for n, k in enumerate(seats)] or [(None, 0.0)]:
                    for v, cv in tvs:
                        p = dict(base, floor=f, wall=w, ceiling=c, sofa=SOFA[s] if s else base["sofa"], tv=WD.SETS.get(v) if v else base["tv"])
                        got = judge(p)[0] - cf - cw - cc - cs - cv
                        if best is None or got > best[0] + 1e-9:
                            best = (got, f, w, c, s, v)
    _, f, w, c, s, v = best
    told = []
    if best[0] < start + GAIN:                                # дорвитой сайжрахгүй бол хэв маягийнхаа сонголтыг хэвээр
        f, w, c, s, v = base["floor"], base["wall"], base["ceiling"], seats[0] if seats else None, key
    q = clean(plan.get("scheme"))
    if f != base["floor"]:
        q["floor"] = [base["floor_kind"], f]
        told.append("шалыг " + ("цайруулсан" if HM.lch(f)[0] > HM.lch(base["floor"])[0] else "бараан болгосон"))
    if w != base["wall"]:
        plan["tones"] = HM.merge(plan.get("tones"), {"all": {"wall": w}})
        told.append("хананы аясыг шалтай тааруулсан")
    if c:
        if c != base["ceiling"]:
            told.append("таазыг " + CL.TYPES[c]["name"].lower() + " болгосон")
        if CL.clean(plan.get("ceilings")):
            plan["ceilings"] = dict(plan["ceilings"], rooms={**(plan["ceilings"].get("rooms") or {}), zone: c})
    if s:
        if s != seats[0]:
            told.append("буйданг шал, хананд зохихоор сольсон")
        q["sofa"] = s
    if v and v != key:
        plan["wallart"] = dict(plan["wallart"], rooms={**plan["wallart"]["rooms"], zone: v})
        told.append("ТВ ханыг сольсон")
    plan["scheme"] = q
    q["score"] = judge(parts(plan, at))[0]
    return plan, told


# ---------- Хэрэглэгчийн зураг ----------
def _far(a, b):
    """Хоёр өнгөний зай: гэрэл, ханалт, аяс."""
    (l, c, h), (l2, c2, h2) = HM.lch(a), HM.lch(b)
    return abs(l - l2) + 2 * abs(c - c2) + (0.0 if min(c, c2) < 0.015 else HM._gap(h, h2) / 360)


def likeness(idea, style, zone):
    """Санаа энэ хэв маягт хэр ойр вэ, 0-1; өөр өрөөнийх бол 0."""
    import jarvis_render3d as R
    if idea.get("room") != zone or style not in R.PALETTE:
        return 0.0
    pal, c = R.PALETTE[style], idea["row"]["colors"]
    d = 1.2 * _far(c["wall"], pal["wall"][1]) + _far(c["floor"], pal["floor"][1]) + _far(c["wood"], pal["wood"]) + 0.5 * _far(c["fabric"], pal["fabric"])
    return _clip(1.0 - d / 1.3)


def _nearest_wood(h):
    import jarvis_veneer as NV
    return min(NV.WOODS, key=lambda k: _far(NV.WOODS[k][1], h))


def borrow(plan, idea):
    """Санааны өнгө, шал, тааз, модыг планд өгнө: (план, хөдөлгөхгүй хэсгүүд). Зургийг хуулбарлахгүй: тавилга, байрлал JARVIS-ийнх."""
    import jarvis_ceiling as CL
    row, t, at = idea["row"], idea["tones"], room(plan)
    c, plan, fixed = row["colors"], dict(plan), ["floor", "wall"]
    lab = HM.lch(c["wood"])
    tones = {"wall": c["wall"], "main": t.get("main") or c["fabric"], "accent": t.get("accent") or c["seat"], "wood": f"{_nearest_wood(c['wood'])}:{c['wood']}", "metal": HM._near(c["metal"], HM.METALS)}
    if not 0.2 < lab[0] < 0.9 or lab[1] < 0.01:               # мод биш өнгө (цагаан, хар шүүгээ): хэв маягийн модоор
        tones.pop("wood")
    if t.get("temp"):
        tones["temp"] = t["temp"]
    plan["tones"] = HM.clean({"all": tones})
    plan["scheme"] = {"floor": [row["floor"], c["floor"]], "ceil": c["ceil"], "from": idea["id"]}
    key = CEILINGS.get(idea.get("ceiling"), (None,))[0]
    if key and CL.clean(plan.get("ceilings")) and CL.fits(key, at["zone"], at["w"] * 1000, at["d"] * 1000) and not (at["h"] < 2.6 and key in ("coffer", "tray", "soft", "ring", "raft")):
        plan["ceilings"] = dict(plan["ceilings"], rooms={**(plan["ceilings"].get("rooms") or {}), at["zone"]: key})
        fixed.append("ceiling")
    return plan, fixed


def suit(plans, ideas, turn=0):
    """Ижил өрөөний хувилбаруудыг тааруулна: [(план, [тайлбар])]. Хэрэглэгчийн санаа хамгийн ихдээ НЭГ хувилбарт, өөрийн сонголтоос дутуугүй зохивол."""
    out = [fit(p, turn=turn) for p in plans]
    if not plans or not ideas:
        return out
    zone = room(plans[0])["zone"]
    rows = sorted(((likeness(i, p.get("style"), zone), n, i) for n, p in enumerate(plans) for i in ideas), key=lambda r: (-r[0], r[1], -r[2]["id"]))
    rows = [r for r in rows if r[0] >= 0.55]
    seen, tries = set(), []
    for r in rows:                                            # "өөр хувилбар" гэхэд дараагийн зураг
        if r[2]["id"] not in seen:
            seen.add(r[2]["id"])
            tries.append(r)
    tries = tries[turn % len(tries):] + tries[:turn % len(tries)] if tries else []
    for _, n, idea in tries[:8]:
        p, fixed = borrow(plans[n], idea)
        p, told = fit(p, fixed, turn)
        if p["scheme"]["score"] >= max(70, out[n][0]["scheme"]["score"] - 8):
            out[n] = (p, [f"өнгө, шал{', тааз' if 'ceiling' in fixed else ''}ыг таны {idea['id']}-р санаанаас авсан", *told])
            break
    return out


def line(plan, told=()):
    """Хувилбарын зохицлын нэг мөр."""
    import jarvis_ceiling as CL
    p = parts(plan)
    score, marks = judge(p)
    good, bad = say(marks, 2)
    bits = [f"тааз {CL.TYPES[p['ceiling']]['name'].lower()}" if p["ceiling"] in CL.TYPES else "", f"хана {named(p['wall'])}", f"шал {named(p['floor'])} {S.FLOORS[p['floor_kind']]}"]
    return f"зохицол {score}/100: " + ", ".join(b for b in bits if b) + ". " + "; ".join([*told, *good]).capitalize() + ("" if not bad else ". Анхаарах: " + "; ".join(bad)) + "."
