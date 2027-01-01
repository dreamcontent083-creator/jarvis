"""JARVIS: байшингийн план (давхар бүрийн өрөө, хана, хаалга, цонх) → зураг → SketchUp-д үе шаттай зурах.

План (JSON, метрээр):
{"w": 10, "d": 8, "floors": 2, "storey": 3.0, "wall": 0.25, "roof": "gable|hip|flat",
 "levels": [{"rooms": [{"name": "Зочны өрөө", "x": 0, "y": 0, "w": 6, "d": 5}, ...],
             "openings": [{"type": "window|door", "side": "front|back|left|right", "pos": 2.0, "width": 1.2}]}]}
x, y нь байшингийн гадна булангаас (урд-зүүн) эхэлнэ. front = y=0 тал (орох хаалга), back = y=d тал.
"""
import functools
import json
import re

import jarvis_form

PLAN_PROMPT = """You are an architect. Design a FLOOR PLAN for a house and output ONLY JSON (no text), in METERS.
Schema:
{"w": width_x, "d": depth_y, "floors": N, "storey": 3.0, "wall": 0.25, "roof": "gable" | "hip" | "flat",
 "purpose": "house" | "apartment" | "dormitory" | "office" | "gaming" | "cafe" | "restaurant" | "bar" | "lounge" | "boutique" | "petshop" | "cosmetics" | "salon" | "beauty" | "massage" | "spa", "structure": "masonry" | "steel_sandwich", "occupants": 0,
 "door_h": 2.1 (height of all doors, change only when the user asks),
 "notes": ["Mongolian: any part of the request this JSON cannot show"],
 "levels": [  // one entry per floor, ground floor first
   {"rooms": [{"name": "Mongolian Cyrillic room name", "x": 0, "y": 0, "w": 4, "d": 3, "beds": 0}, ...],
    "openings": [{"type": "window" | "door" | "garage", "side": "front" | "back" | "left" | "right", "pos": 1.5, "width": 1.2}, ...]}
 ]}
Rules:
- x,y = room corner measured from the house's outer front-left corner; front side is y=0, back is y=d, left x=0, right x=w.
- Rooms are rectangles that together fill the whole footprint without overlaps or gaps (exact tiling).
- Minimum room side 1.5 m (bathroom 1.8x2), bedrooms ~3x3.5+, living room 15-25 m2, kitchen 6-12 m2.
- Multi-storey: a room named "Шат" (stairs, about 2.4 x 3.2 m) at the SAME place on every floor.
- Ground floor has a hall/entrance ("Үүдний танхим") at the front with ONE "door" on side "front".
- Every habitable room gets at least one window on an outer wall it touches; pos = distance along that wall from its
  left end (front/back walls: measured along x; left/right walls: measured along y); window width 1.0-1.8.
- Use Mongolian names: Зочны өрөө, Гал тогоо, Унтлагын өрөө, Хүүхдийн өрөө, Угаалгын өрөө, Ариун цэврийн өрөө,
  Үүдний танхим, Коридор, Шат, Хадгалах өрөө, Ажлын өрөө, Хоолны өрөө, Гараж.
- Doors between rooms are added automatically: EVERY room gets exactly ONE door, to a corridor/hall/stairs it touches.
  So every non-circulation room MUST share a wall (>=1.2 m) with a corridor ("Коридор"), hall ("Үүдний танхим")
  or another room it is entered from. Do not put bedrooms in a row without a corridor along them.
- ACCESS (check it before answering): from the entrance hall a person must reach EVERY room, and the stairs, by walking only through
  hall, corridor, living or dining room; never through a toilet, bedroom, workroom, storage, technical room or kitchen. So the entrance hall
  shares a wall >= 1.2 m with the corridor or the living room, and "Шат" shares a wall >= 1.2 m with that same hall, corridor or living room,
  best at the short side of the stairs. Touching only at a corner is not a connection. On upper floors the corridor touches "Шат" and
  every bedroom and bathroom.
- structure "steel_sandwich" when the user asks for a metal/steel frame (метал рам, каркас) or sandwich panels (сэндвич).
- Worker dormitory / camp (ажилчдын байр, кэмп, N ажилтан): purpose "dormitory", occupants = N. Bedrooms 2-4 beds,
  at least 6 m2 per bed, put "beds" on each bedroom and the bed count in its name, e.g. "Унтлагын өрөө (2 ор)";
  total beds >= occupants. Sanitary per floor: showers ("Шүршүүр") 1 per 8-10 people and toilets ("Ариун цэврийн өрөө")
  1 per 10 people, as separate rooms; plus kitchen/dining ("Гал тогоо, хоолны танхим") sized ~1 m2 per person,
  and any rooms the user listed (meeting room "Хурлын өрөө", laundry "Угаалга", etc.).
- Design like a senior architect for Mongolia's cold climate: living room and bedrooms on the sunny front/south side
  (front = y=0 = south), kitchen/bathrooms/stairs/storage toward the north/back; a vestibule/entrance hall at the front
  door; group wet rooms together and put upper-floor bathrooms directly above lower-floor bathrooms or the kitchen;
  habitable rooms with proportions no longer than 1:2; corridors >= 1.2 m (>= 1.4 m in dormitories/public buildings);
  window width roughly 1/8-1/6 of the room floor area; stairs room about 2.4-2.7 x 5 m for a 3 m storey; short, efficient
  circulation; day zone (living, kitchen) on the ground floor, night zone (bedrooms) upstairs in houses; dormitories with
  many people need exits/stairs at both corridor ends.
- Condo / apartment (condo, кондо, орон сууц, байрны айл, N өрөө байр): purpose "apartment", floors 1, NO stairs room,
  the entry door on one side opens into an entrance hall ("Үүдний хэсэг") with wardrobe; rooms reached from the hall or
  a short corridor; windows only on the outer walls that face outside (usually front and back).
- Office / office interior (оффис): purpose "office", occupants = the headcount the client gives, usually floors 1, roof flat;
  rooms named "Ресепшн" (at the entrance), "Нээлттэй ажлын талбай" (one compact open space with windows, never longer than
  2:1, at least 6 m2 per desk (Mongolian norm BNbD 31-03-22 5.5.2); it must be by far the largest room), "Хурлын өрөө" (~2 m2 per seat,
  12-25 m2), "Захирлын өрөө" (10-16 m2, always smaller than the meeting room), "Кофе цэг", "Сервер, агуулах" (4-8 m2) and
  toilets: one "Ариун цэврийн өрөө" up to 5 people, otherwise separate "Ариун цэврийн өрөө (эр)" and "(эм)" (one WC per 15
  women / 30 men; more than 25 people: "(эм)" at least 3.3 x 2.2 m). Corridors at least 1.35 m wide. "storey" 3.3 (3.0 m clear). Toilets
  open to a corridor, not to the open space. More than 15 people: a second outside "door" (width 1.0) from the open space,
  far from the main entrance. Every small room at least 1.8 m wide.
- ACCESS in public places (cafe, restaurant, bar, lounge, shop, office): the guest entrance on the street opens straight into the customer hall / reception, or
  into an "Үүдний танхим" that shares a wall >= 1.5 m with that hall. Guests reach the toilets from the hall through a short corridor, never through the entrance
  hall only, the kitchen, storage or technical room. Staff have their own outside door to the storage/kitchen side. Technical room 4-10 m2, never more than 6% of the floor.
- Coffee shop / restaurant / bar / lounge (кофе шоп, кафе, ресторан, хоолны газар, бар, лаунж): purpose "cafe", "restaurant", "bar" or "lounge", occupants = customer SEATS the
  client gives, usually floors 1, roof flat, "storey" 3.3. One big rectangular customer hall named exactly "Зочны заал" with the
  main entrance (street side) and most windows; at least 1.6 m2 per seat in a cafe, 1.8 m2 in a restaurant (Mongolian norm BNbD
  31-03-22 5.11) plus a 2.4 m deep service bar. "Гал тогоо" (kitchen) MUST share a wall of at least 3 m with the hall: the bar is
  drawn along that wall. "Агуулах" (storage) next to the kitchen with a service door outside. Toilets "Ариун цэврийн өрөө (эр)"
  and "(эм)", each at least 2.0 x 2.0 m, reached from a short "Коридор" off the hall, never from the kitchen. More than 49 people:
  a second outside door from the hall, far from the main one. Do not draw the bar as a room.
- Shop (дэлгүүр): purpose "boutique" (clothes, shoes), "petshop" or "cosmetics"; salon (салон): "salon" (hair) or "beauty" (nails, face care);
  floors 1, roof flat, "storey" 3.3. One big hall with the street entrance and shop windows on the front, by far the largest room, named exactly
  "Худалдааны заал" (shops), "Үсчний заал" (salon) or "Гоо сайхны заал" (beauty); "Агуулах" with a service door outside, "Ариун цэврийн өрөө" (at least
  1.8 x 2.2 m). Pet shop: also "Арчилгааны өрөө" (grooming); salon: "Будаг, ариутгалын өрөө"; beauty: "Гоо заслын өрөө" (3.1 x 3.7 m). Furniture, fitting
  rooms and the cash desk are drawn by the program: do not draw them as rooms.
- Massage place or spa (массаж, спа): purpose "massage" or "spa", occupants = number of massage beds, floors 1, roof flat. "Хүлээн авах" (reception, at least
  4 x 4 m) at the street entrance, then a "Коридор" at least 1.4 m wide; every room opens to the corridor: "Массажны өрөө 1", "Массажны өрөө 2" ... (each at least
  3.1 x 3.7 m clear), "Хувцас солих өрөө", "Шүршүүрийн өрөө", "Ариун цэврийн өрөө", "Агуулах"; spa also "Саунын өрөө" (~2.5 x 3 m), "Жакузитай өрөө" (~4 x 4 m)
  and "Тайвшрах өрөө". Wet rooms side by side.
- PC game center (гейм төв, game center, PC bang): purpose "gaming"; one big hall ("Тоглоомын заал (N PC)") with
  stations at 1.2-1.4 m pitch and aisles >= 1.2 m, a VIP/stream room, cashier/lobby ("Касс, лобби") at the entrance,
  a server/technical room, WC, small snack bar; few windows on the screen walls (glare). The number of PCs is NOT
  fixed: use exactly the count the client asked for; if none was given, fit what the space allows at that pitch and
  write that count in the hall name and in notes as "захиалагчтай тохирох".
- Family house: a boiler/technical room ("Техникийн өрөө"), storage, a guest WC near the day zone when 3+ bedrooms.
  Garage (only when asked): a room named "Гараж", at least 4 x 6.2 m for one car, 6.5 x 6.2 m for two, on an outer wall, with one opening
  of type "garage" (width 2.6 for one car, 5.0 for two, "height" 2.2) on the driveway side; it touches the corridor or hall.
  Luxury house (тансаг, lux, премиум): set "luxury": true; master suite (bedroom + own bathroom + walk-in wardrobe
  "Хувцасны өрөө"), open kitchen-dining-living, guest WC, garage or mudroom, terrace, generous sizes (living 30-50 m2).
- notes: list (in Mongolian) ONLY things the user explicitly asked for that the plan cannot show (e.g. foundation, heating,
  roof details). Never describe what you did or improved. Empty list if nothing.
- structure is "masonry" unless the user explicitly asked for metal/steel or sandwich panels.
Respect every size and room the user asked for."""

MODIFY_PROMPT = """Here is the current floor plan JSON:
{plan}
The user wants this change: {change}
Return the WHOLE updated plan JSON only, following the same schema and rules (rooms must still tile each floor exactly)."""

SIDES = ("front", "back", "left", "right")
SIDE_MN = {"front": "урд", "back": "ар", "left": "зүүн", "right": "баруун"}
GARAGE_H = 2.2      # гаражийн хаалганы өндөр, м
DOORS = ("door", "garage")


def parse_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("План JSON олдсонгүй")
    return json.loads(m.group(0))


def _num(v, default, lo, hi):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(v, hi))


SHOPS = ("boutique", "petshop", "cosmetics", "salon", "beauty", "massage", "spa")        # jarvis_shop.MN-ийн түлхүүрүүд


def normalize(plan):
    """Утгуудыг хязгаарт оруулж, дутууг нөхнө. Засварласан план буцаана."""
    solo = bool(plan.get("solo"))              # захиалагчийн байгаа ганц өрөө (jarvis_myroom): жижиг байж болно, цонх бүр өөрийн хэмжээтэй
    p = {"w": _num(plan.get("w"), 10, 2 if solo else 4, 120), "d": _num(plan.get("d"), 8, 2 if solo else 4, 120)}
    if solo:
        p["solo"] = True
    p["floors"] = int(_num(plan.get("floors"), 1, 1, 30))
    p["storey"] = _num(plan.get("storey"), 3.0, 2.4, 6.0)
    p["wall"] = _num(plan.get("wall"), 0.25, 0.15, 0.6)
    p["roof"] = plan.get("roof") if plan.get("roof") in ("gable", "hip", "flat") else "gable"
    p["structure"] = plan.get("structure") if plan.get("structure") in ("masonry", "steel_sandwich") else "masonry"
    p["purpose"] = plan.get("purpose") if plan.get("purpose") in ("house", "dormitory", "office", "apartment", "gaming", "cafe", "restaurant", "bar", "lounge", *SHOPS) else "house"
    p["occupants"] = int(_num(plan.get("occupants"), 0, 0, 2000))
    p["notes"] = [str(n)[:200] for n in (plan.get("notes") or []) if str(n).strip()][:6]
    p["luxury"] = bool(plan.get("luxury"))
    jarvis_form.clean(plan, p)                 # мансард, A-frame, хашаа, дундын хана
    if plan.get("door_h"):                     # хаалганы өндөр, м (байхгүй бол стандарт 2.1)
        p["door_h"] = round(_num(plan["door_h"], 2.1, 1.8, min(2.8, p["storey"] - 0.4)), 3)
    if isinstance(plan.get("accent"), list):    # онцлох ханын материал (jarvis_finish): байвал л хадгална
        p["accent"] = [str(a)[:30] for a in plan["accent"]][:20]
    if plan.get("style"):                      # дараа нь сольсон хэв маяг (jarvis_arch.STYLES-ийн түлхүүр)
        p["style"] = str(plan["style"])[:30]
    if p["purpose"] in SHOPS and str(plan.get("brand") or "").strip():      # дэлгүүр, салоны нэр: рендерийн гэрэлт хаяг (jarvis_shopsign)
        p["brand"] = str(plan["brand"]).strip()[:24]
    mine = [str(k)[:20] for k in plan.get("mine") or [] if isinstance(k, str)] if isinstance(plan.get("mine"), (list, tuple)) else []
    if mine:                                   # хэрэглэгч өөрөө сонгосон зүйлс ("style", барааны төрөл): рендерт солихгүй
        p["mine"] = list(dict.fromkeys(mine))[:20]
    if plan.get("furn"):                       # рендерийн тавилгын иж бүрдлийн дугаар (jarvis_models.SETS); хуучин зурагт байхгүй
        p["furn"] = int(_num(plan["furn"], 0, 0, 999))
    for k in ("decor", "light", "deskled", "barseat", "isle", "zones", "closet"):               # ханын чимэглэл, давхаргат гэрэлтүүлэг; isle: том гал тогооны арал (байхгүй бол хуучин зураг, өмнөх дүрмээр)
        if isinstance(plan.get(k), bool):
            p[k] = plan[k]
    if isinstance(plan.get("facade"), dict):    # гадна талын хэв маяг, өнгө (jarvis_facade)
        import jarvis_facade
        if jarvis_facade.clean(plan["facade"]):
            p["facade"] = jarvis_facade.clean(plan["facade"])
    if isinstance(plan.get("windows"), dict):   # цонхны загвар, рам (jarvis_window)
        import jarvis_window
        if jarvis_window.clean(plan["windows"]):
            p["windows"] = jarvis_window.clean(plan["windows"])
    blind = [s for s in SIDES if s in (plan.get("blind") or [])] if isinstance(plan.get("blind"), (list, tuple)) else []
    if blind and len(blind) < 4:               # хөрш айл, нийтийн коридорын талын битүү хана: цонхгүй (jarvis_condo)
        p["blind"] = blind
    decks = clean_decks(plan.get("decks"), p["w"], p["d"], p["floors"], p["purpose"] == "apartment")
    if decks:
        p["decks"] = decks
    if isinstance(plan.get("tones"), dict):     # өрөөний өнгөний сонголт (jarvis_harmony)
        import jarvis_harmony
        if jarvis_harmony.clean(plan["tones"]):
            p["tones"] = jarvis_harmony.clean(plan["tones"])
    if isinstance(plan.get("lamps"), dict):     # гэрлийн сангаас сонгосон төрлүүд (jarvis_lamps)
        import jarvis_lamps
        p["lamps"] = jarvis_lamps.clean(plan["lamps"])
    if isinstance(plan.get("ceilings"), dict):  # өрөөнүүдийн таазны загвар (jarvis_ceiling)
        import jarvis_ceiling
        p["ceilings"] = jarvis_ceiling.clean(plan["ceilings"])
    if isinstance(plan.get("sconces"), dict):   # ханын гэрлийн төрөл (jarvis_sconce)
        import jarvis_sconce
        p["sconces"] = jarvis_sconce.clean(plan["sconces"])
    if isinstance(plan.get("wallart"), dict):   # онцлох ханын загварууд (jarvis_walls)
        import jarvis_walls
        p["wallart"] = jarvis_walls.clean(plan["wallart"])
    if isinstance(plan.get("products"), dict):  # хэрэглэгчийн сонгосон бодит бараа (jarvis_catalog)
        import jarvis_catalog
        if jarvis_catalog.clean(plan["products"]):
            p["products"] = jarvis_catalog.clean(plan["products"])
    if isinstance(plan.get("paints"), dict):   # өрөө бүрийн будгийн өнгө (jarvis_wallpaint)
        import jarvis_wallpaint
        if jarvis_wallpaint.clean(plan["paints"]):
            p["paints"] = jarvis_wallpaint.clean(plan["paints"])
    if isinstance(plan.get("papers"), dict):   # ханын обой (jarvis_wallpaper)
        import jarvis_wallpaper
        if jarvis_wallpaper.clean(plan["papers"]):
            p["papers"] = jarvis_wallpaper.clean(plan["papers"])
    if isinstance(plan.get("veneer"), dict):   # модон өнгөлгөө, хулсан хавтангийн өнгө, залгаас (jarvis_veneer)
        import jarvis_veneer
        if jarvis_veneer.clean(plan["veneer"]):
            p["veneer"] = jarvis_veneer.clean(plan["veneer"])
    if plan.get("solo") and isinstance(plan.get("scheme"), dict):      # нэг өрөөний тааз, шал, буйдангийн зохицол
        import jarvis_scheme
        if jarvis_scheme.clean(plan["scheme"]):
            p["scheme"] = jarvis_scheme.clean(plan["scheme"])
    if isinstance(plan.get("parquet"), dict):  # зигзаг шал (jarvis_parquet)
        import jarvis_parquet
        if jarvis_parquet.clean(plan["parquet"]):
            p["parquet"] = jarvis_parquet.clean(plan["parquet"])
    if isinstance(plan.get("carpets"), dict):  # хивсэнцэр, дорож (jarvis_carpet)
        import jarvis_carpet
        if jarvis_carpet.clean(plan["carpets"]):
            p["carpets"] = jarvis_carpet.clean(plan["carpets"])
    if plan.get("furnedit"):                   # хэрэглэгчийн хассан, зөөсөн тавилга (jarvis_furnedit)
        import jarvis_furnedit
        if jarvis_furnedit.clean(plan["furnedit"]):
            p["furnedit"] = jarvis_furnedit.clean(plan["furnedit"])
    if isinstance(plan.get("bare"), list) and plan["bare"]:      # шавардлагын оронд будахаар сонгосон ханууд (jarvis_finish.wall_key)
        p["bare"] = sorted({str(v)[:120] for v in plan["bare"]})
    levels = list(plan.get("levels") or [])
    out = []
    for i in range(p["floors"]):
        lv = levels[i] if i < len(levels) else (levels[-1] if levels else {})
        rooms = []
        for r in lv.get("rooms") or []:
            x = _num(r.get("x"), 0, 0, p["w"])
            y = _num(r.get("y"), 0, 0, p["d"])
            w = _num(r.get("w"), 1, 0.5, p["w"] - x)
            d = _num(r.get("d"), 1, 0.5, p["d"] - y)
            if w >= 0.5 and d >= 0.5:
                room = {"name": str(r.get("name") or "Өрөө")[:30], "x": round(x, 2), "y": round(y, 2),
                        "w": round(w, 2), "d": round(d, 2)}
                beds = int(_num(r.get("beds"), 0, 0, 20))
                if not beds:
                    m = re.search(r"(\d+)\s*ор\b", room["name"])
                    beds = int(m.group(1)) if m else 0
                if beds:
                    room["beds"] = beds
                rooms.append(room)
        if not rooms:
            rooms = [{"name": "Өрөө", "x": 0, "y": 0, "w": p["w"], "d": p["d"]}]
        ops = []
        for o in lv.get("openings") or []:
            side = o.get("side") if o.get("side") in SIDES else "front"
            length = p["w"] if side in ("front", "back") else p["d"]
            typ = o.get("type") if o.get("type") in ("door", "garage") else "window"
            if typ == "window" and side in p.get("blind", ()):
                continue
            width = _num(o.get("width"), {"door": 1.0, "garage": 2.6}.get(typ, 1.2), 0.4 if solo else 0.6, min(14.5 if solo else 6.0 if typ == "garage" else 4.0, length - 0.6))
            pos = _num(o.get("pos"), 1.0, 0.3, length - width - 0.3)
            ops.append({"type": typ, "side": side, "pos": round(pos, 2), "width": round(width, 2)})
            if solo and typ == "window" and o.get("sill") is not None:      # хэмжсэн цонх: шалнаас, өндөр (м)
                ops[-1]["sill"] = round(_num(o["sill"], 0.9, 0, p["storey"] - 0.7), 3)
                ops[-1]["height"] = round(_num(o.get("height"), 1.5, 0.3, p["storey"] - 0.35 - ops[-1]["sill"]), 3)
            if typ == "garage":
                ops[-1]["height"] = round(_num(o.get("height"), GARAGE_H, 1.9, min(3.0, p["storey"] - 0.4)), 2)
        out.append({"rooms": rooms, "openings": ops})
        names = [r["name"] for r in rooms]
        ps = [{"rooms": [str(q)[:30] for q in x["rooms"]], "kind": "open" if x.get("kind") == "open" else "arch"} for x in lv.get("passes") or []
              if isinstance(x, dict) and isinstance(x.get("rooms"), list) and len(x["rooms"]) == 2 and all(str(q)[:30] in names for q in x["rooms"])]
        if ps:                                  # арк, задгай холболт: хоёр өрөөний нэрээр
            out[-1]["passes"] = ps[:6]
        ds = [[str(q)[:30] for q in x] for x in lv.get("doors") or [] if isinstance(x, (list, tuple)) and len(x) == 2 and all(str(q)[:30] in names for q in x)]
        if ds:                                  # төлөвлөгчийн заасан дотор хаалга (jarvis_layout): хоёр өрөөний нэрээр
            out[-1]["doors"] = ds[:40]
    p["levels"] = out
    if isinstance(plan.get("tech"), dict):     # барилгын хийц: СИП, ICF, модон каркас ... (jarvis_buildtech). Ханын зузаан нь хийцээс
        import jarvis_buildtech
        p["tech"] = plan["tech"]
        jarvis_buildtech.fit(p)
    b = plan.get("basement")                   # зоорь: levels-д орохгүй, 1-р давхар хэвээр levels[0]
    if isinstance(b, dict) and b.get("rooms") and p["purpose"] == "house":
        q = normalize({"w": p["w"], "d": p["d"], "floors": 1, "yards": p.get("yards"), "party": p.get("party"), "wall": p["wall"],
                       "levels": [{"rooms": b["rooms"], "openings": [dict(o, type="window") for o in b.get("windows") or [] if isinstance(o, dict)]}]})["levels"][0]
        p["basement"] = {"h": round(_num(b.get("h"), 2.7, 2.2, 3.6), 2), "rooms": q["rooms"], "windows": q["openings"]}
    return jarvis_form.mark(p)


def default_plan(floors=1, w=10.0, d=8.0, roof="gable"):
    """AI-гүй үед энгийн план."""
    floors = max(1, int(floors))
    stair = floors > 1
    levels = []
    sw = 2.4 if stair else 0
    for i in range(floors):
        rooms, ops = [], []
        if i == 0:
            hall_w = 2.4
            hx = round(w / 2 - hall_w / 2, 2)
            front_d = round(min(d * 0.45, 4.0), 2)
            if not stair:       # танхим угаалгын өрөө хүртэл сунана: гал тогоогоор дамжихгүй
                front_d = round(d * 0.6 + 1.4, 2)
                front_d = front_d if d - front_d >= 1.5 else d
            rooms.append({"name": "Үүдний танхим", "x": hx, "y": 0, "w": hall_w, "d": front_d})
            rooms.append({"name": "Зочны өрөө", "x": 0, "y": 0, "w": hx, "d": d})
            rest_w = round(w - hx - hall_w, 2)
            rooms.append({"name": "Гал тогоо", "x": hx + hall_w, "y": 0, "w": rest_w, "d": round(d * 0.6, 2)})
            rooms.append({"name": "Угаалгын өрөө", "x": hx + hall_w, "y": round(d * 0.6, 2), "w": rest_w, "d": round(d * 0.4, 2)})
            if d - front_d > 0.01:
                rooms.append({"name": "Шат" if stair else "Хадгалах өрөө", "x": hx, "y": front_d, "w": hall_w, "d": round(d - front_d, 2)})
            ops.append({"type": "door", "side": "front", "pos": round(hx + hall_w / 2 - 0.5, 2), "width": 1.0})
            ops += [{"type": "window", "side": "front", "pos": round(hx / 2 - 0.75, 2), "width": 1.5},
                    {"type": "window", "side": "back", "pos": round(hx / 2 - 0.75, 2), "width": 1.5},
                    {"type": "window", "side": "left", "pos": round(d / 2 - 0.75, 2), "width": 1.5},
                    {"type": "window", "side": "front", "pos": round(hx + hall_w + rest_w / 2 - 0.6, 2), "width": 1.2},
                    {"type": "window", "side": "right", "pos": round(d * 0.8 - 0.4, 2), "width": 0.8}]
        else:
            hx = round(w / 2 - 1.2, 2)
            rooms.append({"name": "Унтлагын өрөө", "x": 0, "y": 0, "w": hx, "d": d})
            rooms.append({"name": "Шат", "x": hx, "y": round(d * 0.45, 2) if d * 0.45 < 4.0 else 4.0, "w": 2.4,
                          "d": round(d - (d * 0.45 if d * 0.45 < 4.0 else 4.0), 2)})
            rooms.append({"name": "Коридор", "x": hx, "y": 0, "w": 2.4, "d": rooms[-1]["y"]})
            rest_w = round(w - hx - 2.4, 2)
            rooms.append({"name": "Хүүхдийн өрөө", "x": hx + 2.4, "y": 0, "w": rest_w, "d": round(d * 0.6, 2)})
            rooms.append({"name": "Угаалгын өрөө", "x": hx + 2.4, "y": round(d * 0.6, 2), "w": rest_w, "d": round(d * 0.4, 2)})
            ops += [{"type": "window", "side": "front", "pos": round(hx / 2 - 0.75, 2), "width": 1.5},
                    {"type": "window", "side": "left", "pos": round(d / 2 - 0.75, 2), "width": 1.5},
                    {"type": "window", "side": "front", "pos": round(hx + 2.4 + rest_w / 2 - 0.6, 2), "width": 1.2},
                    {"type": "window", "side": "right", "pos": round(d * 0.8 - 0.4, 2), "width": 0.8}]
        levels.append({"rooms": rooms, "openings": ops})
    return normalize({"w": w, "d": d, "floors": floors, "roof": roof, "levels": levels})


def coverage_problems(plan):
    """Өрөөнүүд талбайг бүрэн хучиж байгаа эсэх (давхцал/цоорхой) — 0.5 м торон шалгалт."""
    problems = []
    w, d = plan["w"], plan["d"]
    for i, lv in enumerate(plan["levels"]):
        step = 0.5
        nx, ny = int(w / step), int(d / step)
        gaps = overlaps = 0
        for a in range(nx):
            for b in range(ny):
                cx, cy = (a + 0.5) * step, (b + 0.5) * step
                n = sum(1 for r in list(lv["rooms"]) + (plan.get("yards") or []) if r["x"] <= cx <= r["x"] + r["w"] and r["y"] <= cy <= r["y"] + r["d"])
                gaps += n == 0
                overlaps += n > 1
        if gaps > nx * ny * 0.05:
            problems.append(f"{i + 1}-р давхарт өрөөгүй хэсэг байна")
        if overlaps > nx * ny * 0.05:
            problems.append(f"{i + 1}-р давхарт өрөөнүүд давхцаж байна")
    return problems


# ---------- Хаалганы өндөр (AI-гүй ойлгоно) ----------
_DOOR = r"(?:хаалг|haalg|xaalg)[а-яёөүa-z]*"
_HEIGHT = r"(?:[өоуү]нд[өоуүр][а-яёөү]*|[ouöü]nd[ouöür][a-zöü]*)"


def clean_decks(decks, w, d, floors, flat=False):
    """Террас (1-р давхар, хучлагатай), тагт (дээд давхар, шилэн хашлагатай): гадна хананы гадна тал. Багтахгүйг нь хаяна.
    flat: олон айлын байрны нэг айл, "1-р давхар" нь газар дээр биш тул тагттай байж болно.
    [{"kind": "terrace" | "balcony", "li", "side", "pos", "width", "depth"}]"""
    out = []
    for q in decks if isinstance(decks, list) else []:
        if not isinstance(q, dict) or q.get("side") not in SIDES or q.get("kind") not in ("terrace", "balcony"):
            continue
        li, length = int(_num(q.get("li"), 0, 0, 30)), w if q["side"] in ("front", "back") else d
        width = min(_num(q.get("width"), 3, 1.5, 12), length)
        if li < floors and ((li == 0) == (q["kind"] == "terrace") or flat):
            out.append({"kind": q["kind"], "li": li, "side": q["side"], "pos": round(_num(q.get("pos"), 0, 0, length - width), 2),
                        "width": round(width, 2), "depth": round(_num(q.get("depth"), 1.5, 1.0, 5.0), 2)})
    return out[:6]


DECK_MN = {"terrace": "Террас", "balcony": "Тагт"}


def door_height(text):
    """"haalganii ondoriig 2000 bolgoj zas", "хаалганы өндөр 2.1м" → метр. Хаалганы өндрийн тухай биш бол None."""
    t = str(text).lower()
    m = re.search(_DOOR + r"\W+(?:\w+\W+){0,2}?" + _HEIGHT, t)
    if m:
        nums = re.findall(r"\d+(?:[.,]\d+)?", t[m.end():]) or re.findall(r"\d+(?:[.,]\d+)?", t[:m.end()])
    else:                                       # "haalga 2000 ondortoi bolgo"
        m = re.search(_DOOR + r"\W+(?:\w+\W+)?(\d+(?:[.,]\d+)?)\s*(?:мм|см|м|mm|cm|sm|m|metr|метр)?\s*" + _HEIGHT, t)
        nums = [m.group(1)] if m else []
    for v in nums:
        v = float(v.replace(",", "."))
        v = v / 1000 if v >= 1000 else v / 100 if v >= 100 else v
        if 1.8 <= v <= 2.8:
            return round(v, 3)
    return None


def only_door_height(text):
    """Хүсэлтэд хаалганы өндрөөс өөр өөрчлөлт байхгүй эсэх (AI хэрэггүй)."""
    if door_height(text) is None:
        return False
    rest = re.sub(_DOOR + "|" + _HEIGHT, " ", str(text).lower())
    rest = re.sub(r"\d+(?:[.,]\d+)?\s*(?:мм|см|миллиметр|метр|м|mm|cm|sm|metr|m)?(?:-?(?:аар|ээр|оор|өөр|aar|eer|oor|руу|ruu|т[а-яөү]+|t[a-z]+))?(?!\w)", " ", rest)
    ok = r"(?:бүх|бух|buh|bvh|bugd\w*|бүгд\w*|болго\w*|bolgo\w*|зас\w*|zas\w*|өөрч\w*|оорч\w*|[ou]+rch\w*|соль\w*|soli?\w*|хий\w*|hii\w*|autocad\w*|автокад\w*|" \
         r"дээр|deer|зураг\w*|zurag\w*|план\w*|plan\w*|нь|ni|n|г|iig|ийг|ыг|yg|jarvis|жарвис|за|za|өг\w*|ug\w*|og\w*|энэ|ene|байшин\w*|baishin\w*)"
    return not [w for w in re.findall(r"\w+", rest) if not re.fullmatch(ok, w)]


# ---------- Дотоод хана ба хаалганы нүх ----------
def interior_walls(level, w, d, door=0.9):
    """[(orient, c, a, b)] хана (orient 'h' нь y=c дээр x∈[a,b], 'v' нь x=c дээр y∈[a,b]) ба хаалганы нүхнүүд."""
    eps = 0.05
    segs = {}
    rooms = level["rooms"]
    for r in rooms:
        edges = [("h", r["y"], r["x"], r["x"] + r["w"]), ("h", r["y"] + r["d"], r["x"], r["x"] + r["w"]),
                 ("v", r["x"], r["y"], r["y"] + r["d"]), ("v", r["x"] + r["w"], r["y"], r["y"] + r["d"])]
        for o, c, a, b in edges:
            if (o == "h" and (c < eps or c > d - eps)) or (o == "v" and (c < eps or c > w - eps)):
                continue  # гадна хана
            segs.setdefault((o, round(c, 2)), []).append((a, b))
    walls = []
    opened = [g for _, _, g in open_links(level)]
    for (o, c), iv in segs.items():
        iv.sort()
        merged = []
        for a, b in iv:
            if merged and a <= merged[-1][1] + eps:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        cut = [(ga, gb) for go, gc, ga, gb in opened if go == o and abs(gc - c) < eps]
        for q in level.get("void") or ():       # хашааны ирмэг нь гадна хана: дотор хананд орохгүй
            if min(abs(c - v) for v in ((q["y"], q["y"] + q["d"]) if o == "h" else (q["x"], q["x"] + q["w"]))) < eps:
                cut.append((q["x"], q["x"] + q["w"]) if o == "h" else (q["y"], q["y"] + q["d"]))
        for a, b in merged:
            for pa, pb in _subtract(a, b, sorted(cut)):
                walls.append([o, c, pa, pb])
    gaps = [g for _, _, g in door_links(level, w, d, door)]
    return walls, gaps


CIRCULATION = ("коридор", "корридор", "үүдний", "хонгил", "шат", "холл", "hall", "corridor", "koridor", "uudnii", "shat",
               "лобби", "фойе", "тамбур", "ресепшн", "нээлттэй ажлын", "open space", "заал")


@functools.lru_cache(maxsize=4096)
def is_circulation(name):
    n = str(name).lower().replace("ө", "о").replace("ү", "у")
    return any(k.replace("ө", "о").replace("ү", "у") in n for k in CIRCULATION)


def _open_space(name):
    return "нээлттэй ажлын" in _f(name) or "open space" in _f(name)


def _public_level(rooms):
    """Оффис, кофе шоп, ресторан: тавилгаараа шалгагдсан өөрийн схемтэй тул айлын дүрэм хамаарахгүй."""
    return any(_open_space(r["name"]) or "зочны заал" in r["name"].lower() for r in rooms)


@functools.lru_cache(maxsize=4096)
def is_stair(name):
    n = _f(name)
    return "шат" in n or "shat" in n


ARCH_W, ARCH_Z, ARCH_TOP = 1.8, 1.9, 2.4      # аркын өргөн (хамгийн их), нуман хэсэг эхлэх ба оройн өндөр, м


def passes(level):
    """Хэрэглэгчийн хүссэн арк, задгай холболт: [(i, j, (orient, c, a, b), "arch" | "open")]. Хана нь хаалгагүй нээлттэй."""
    rooms, out = level["rooms"], []
    for x in level.get("passes") or []:
        best = None
        for i, r in enumerate(rooms):
            for j, q in enumerate(rooms):
                if i < j and sorted((r["name"], q["name"])) == sorted(x["rooms"]):
                    for o, c, a, b in _shared(r, q, 0.05):
                        if b - a >= 1.2 and (best is None or b - a > best[2][3] - best[2][2]):
                            best = (i, j, (o, round(c, 2), a, b))
        if best:
            i, j, (o, c, a, b) = best
            if x.get("kind") != "open":
                half = min(ARCH_W, b - a - 0.3) / 2
                a, b = round((a + b) / 2 - half, 3), round((a + b) / 2 + half, 3)
            out.append((i, j, (o, c, a, b), "open" if x.get("kind") == "open" else "arch"))
    return out


def arch_boxes(w, top, step=0.03):
    """Аркын дээд хэсэг (зууван нуман) нарийн босоо зурвасаар: [(u0, u1, доод z)], top: хананы дээд ирмэг."""
    n = max(8, int(round(w / step)))
    crown = min(ARCH_TOP, top - 0.1)
    out = []
    for k in range(n):
        u = (k + 0.5) / n * 2 - 1
        out.append((w * k / n, w * (k + 1) / n, ARCH_Z + (crown - ARCH_Z) * (1 - u * u) ** 0.5))
    return out


def open_links(level):
    """Хана, хаалгагүй задгай холболт: залгаа коридорын хэсгүүд, арк, нээлттэй болгосон өрөөнүүд. [(i, j, (orient, c, a, b))]"""
    rooms = level["rooms"]
    asked = [x[:3] for x in passes(level)] if level.get("passes") else []
    if _public_level(rooms):
        return asked
    cor = [i for i, r in enumerate(rooms) if any(k in _f(r["name"]) for k in ("коридор", "корридор", "koridor", "corridor"))]
    out = []
    for k, i in enumerate(cor):
        for j in cor[k + 1:]:
            for o, c, a, b in _shared(rooms[i], rooms[j], 0.05):
                if b - a >= 0.9:
                    out.append((i, j, (o, round(c, 2), a, b)))
    return out + asked


# Өрөөг дамжин өнгөрөхөд хэр тохиромжгүй: 0 коридор/танхим, 1 зочны/хоолны, 2 гал тогоо, 3+ хувийн өрөө
@functools.lru_cache(maxsize=4096)
def pass_cost(name):
    n = _f(name)
    if is_stair(n):
        return 0.5
    if is_circulation(name):
        return 0
    if any(k in n for k in ("угаал", "ариун цэвр", "шуршуур", "душ", "жорлон", "ванн", "санузел")):
        return 9
    if any(k in n for k in ("унтлаг", "хуухд", "мастер")):
        return 7
    if any(k in n for k in ("зочн", "хоолн", "амрал", "гэр бул")):
        return 1
    if "гал тогоо" in n or "тогоо" in n:
        return 2
    return 5


def _entry_room(level, w, d):
    """Гадна орох хаалгатай өрөөний дугаар (танхим руу нээгдсэнийг түрүүлж). Хаалгагүй бол None."""
    found = []
    for o in level.get("openings", []):
        if o["type"] == "door":
            for i, r in enumerate(level["rooms"]):
                if any(s == o["side"] and a <= o["pos"] + o["width"] / 2 <= b for s, a, b in _outer_sides(r, w, d)):
                    found.append(i)
    return min(found, key=lambda i: pass_cost(level["rooms"][i]["name"]) + ("ажилтн" in _f(level["rooms"][i]["name"]))) if found else None


_LINKS = {}


def door_links(level, w, d, door=0.9):
    """Өрөө хоорондын хаалганууд: [(i, j, (orient, c, a, b))]. Өрөө бүр НЭГ хаалгатай: коридор/танхимтай
    хиллэдэг бол түүн рүү, үгүй бол аль хэдийн холбогдсон хөрш рүү (модон бүтэц). Коридор, танхим, шат
    хоорондоо холбогдоно; хоорондоо хиллээгүй бол хамгийн тохиромжтой өрөөгөөр (зочны, гал тогоо ...) дамжуулж холбоно.
    Ингэснээр унтлагын өрөө хооронд хаалга гарахгүй, орох хаалганаас тасарсан хэсэг үлдэхгүй."""
    key = repr((level["rooms"], level.get("openings"), level.get("passes"), level.get("doors"), level.get("party"), level.get("lean"), w, d, door))       # нэг планыг олон газраас асуудаг тул хариуг санана
    if key not in _LINKS:
        if len(_LINKS) > 2000:
            _LINKS.clear()
        _LINKS[key] = _door_links(level, w, d, door)
    return list(_LINKS[key])


def _door_links(level, w, d, door):
    eps = 0.05
    rooms = level["rooms"]
    n = len(rooms)
    office = any(_open_space(r["name"]) for r in rooms)
    food = any("зочны заал" in r["name"].lower() for r in rooms)     # кофе шоп, ресторан
    shop = any(k in r["name"].lower() for r in rooms for k in ("худалдааны заал", "үсчний заал", "гоо сайхны заал", "массажны өрөө", "саунын өрөө"))
    aux = [k for k in range(n) if not is_circulation(rooms[k]["name"])]
    shared = {}
    for i in range(n):
        for j in range(i + 1, n):
            best = None
            for o, c, a, b in _shared(rooms[i], rooms[j], eps):
                if o == "v" and any(abs(c - v) < eps for v in level.get("party") or ()):
                    continue            # айл хоорондын дундын хананд хаалга гарахгүй
                if b - a >= door + 0.3 and (best is None or b - a > best[3] - best[2]):
                    best = (o, c, a, b)
            if best:
                shared[(i, j)] = shared[(j, i)] = best

    def gap(i, j):
        o, c, a, b = shared[(i, j)]
        mid = (a + b) / 2
        if office and b - a >= 2.4 and any(k in _f(rooms[q]["name"]) for q in (i, j) for k in ("хурл", "захир", "ариун цэвр")):
            # хурал, захирлын өрөөний хаалгыг хананы төв рүү ойр үзүүрт: голд нь ширээ бүтэн багтана
            mid = a + 0.25 + door / 2 if mid > (w if o == "h" else d) / 2 else b - 0.25 - door / 2
        if food and b - a >= 2 * door and any("зочны заал" in rooms[q]["name"].lower() for q in (i, j)):
            # барыг тасалдуулахгүй: гал тогооны хаалга заалын төв рүү ойр, ариун цэврийн коридорынх гадна хана руу ойр үзүүрт
            kitchen = any("гал тогоо" in rooms[q]["name"].lower() for q in (i, j))
            inner = (a + b) / 2 > (w if o == "h" else d) / 2      # хана нь төвөөс цааш хэсэгт
            mid = a + 0.25 + door / 2 if inner == kitchen else b - 0.25 - door / 2
            if not kitchen:
                mid = min(max(mid, 0.45 + door / 2), (w if o == "h" else d) - 0.45 - door / 2)
        if not (office or food) and b - a >= 1.9 and any(_kind(rooms[q]["name"]) == "wet" for q in (i, j)):
            mid = a + 0.2 + door / 2        # жижиг ариун цэврийн өрөөнд суултуур, угаалтуур багтахаар хаалгыг ханын үзүүрт
        if shop and b - a >= 1.9:               # дэлгүүр, салон, спа: хаалгууд хөрш хоёроороо зэрэгцэж, урт хана нь тавилгад үлдэнэ
            q = min((i, j), key=lambda k: (is_circulation(rooms[k]["name"]), rooms[k]["w"] * rooms[k]["d"]))
            mid = b - 0.2 - door / 2 if sum(rooms[k]["x"] + rooms[k]["y"] < rooms[q]["x"] + rooms[q]["y"] - 0.01 for k in aux) % 2 == 0 else a + 0.2 + door / 2
            mid = min(max(mid, 0.5 + door / 2), (w if o == "h" else d) - 0.5 - door / 2)        # гадна хананд тулахгүй
        for q in (i, j):       # шатны урт талын хаалга гишгүүрийн голд биш, маршийн үзүүрт
            r = rooms[q]
            if not (office or food) and is_stair(r["name"]) and (o == "h") == (r["w"] > r["d"]):
                lo, hi = (r["x"], r["x"] + r["w"]) if o == "h" else (r["y"], r["y"] + r["d"])
                mid = a + 0.25 + door / 2 if a - lo <= hi - b else b - 0.25 - door / 2
        if level.get("lean") and level["lean"][0] == o:       # мансард, A-frame: хаалга налуугийн доор орохгүй, өндөр хэсэгт
            u = level["lean"][1] + door / 2
            mid = min(max(mid, u), (w if o == "h" else d) - u)
            mid = min(max(mid, a + 0.1 + door / 2), b - 0.1 - door / 2)
        return (o, round(c, 2), mid - door / 2, mid + door / 2)
    circ = [i for i in range(n) if is_circulation(rooms[i]["name"])]
    links, done = [], set()
    opened = {(i, j) for i, j, _ in open_links(level)}
    for a, b in level.get("doors") or []:       # төлөвлөгч хаалга бүрийг заасан: зочин, ажилтны зам холилдохгүй
        for i, j in ((i, j) for i in range(n) for j in range(n) if i != j and rooms[i]["name"] == a and rooms[j]["name"] == b):
            if (i, j) in shared and not {(i, j), (j, i)} & {q[:2] for q in links}:
                i, j = min(i, j), max(i, j)
                links.append((i, j, gap(i, j)))
                done |= {i, j}
                break
    if done:                                    # заагаагүй үлдсэн өрөөг (засварын дараа) доор ердийн дүрмээр холбоно
        pass
    elif circ:
        group = {i: {i} for i in circ}      # холбогдсон хэсгүүд

        def join(i, j):
            both = group.setdefault(i, {i}) | group.setdefault(j, {j})
            for q in both:
                group[q] = both
        for k, i in enumerate(circ):
            for j in circ[k + 1:]:
                if (i, j) in opened:
                    join(i, j)
        for k, i in enumerate(circ):
            for j in circ[k + 1:]:
                if (i, j) in shared and (i, j) not in opened:
                    if group[i] is group[j] and not (office or food):
                        continue                # аль хэдийн холбогдсон: илүү хаалга хэрэггүй
                    links.append((i, j, gap(i, j)))
                    join(i, j)
        entry = _entry_room(level, w, d)
        if entry is None or entry not in group:
            entry = next((i for i in circ if is_stair(rooms[i]["name"])), circ[0]) if entry is None else entry
        group.setdefault(entry, {entry})
        while not (office or food):             # тасарсан коридор, танхим, шатыг орох хэсэгтэй холбоно
            here = group[entry]
            if all(i in here for i in circ):
                break
            dist, prev, todo = {i: 0.0 for i in here}, {}, set(range(n))
            goal = None
            while todo:
                i = min(todo, key=lambda q: (dist.get(q, 1e9), q))
                if i not in dist:
                    break
                todo.discard(i)
                if i in circ and i not in here:
                    goal = i
                    break
                step = 0 if i in here else pass_cost(rooms[i]["name"]) ** 2 + 0.1
                for j in todo:
                    if (i, j) in shared and dist[i] + step < dist.get(j, 1e9):
                        dist[j], prev[j] = dist[i] + step, i
            if goal is None:
                break
            while goal in prev:
                i, j = sorted((prev[goal], goal))
                if (i, j) not in opened:
                    links.append((i, j, gap(i, j)))
                step_from = prev[goal]
                join(i, j)
                goal = step_from
        done.update(circ)
        done.update(group[entry])
    else:
        root = None
        for o in level.get("openings", []):
            if o["type"] == "door":
                for i, r in enumerate(rooms):
                    if o["side"] in [s for s, a, b in _outer_sides(r, w, d) if a <= o["pos"] + o["width"] / 2 <= b]:
                        root = i
        if root is None and rooms:
            root = max(range(n), key=lambda i: rooms[i]["w"] * rooms[i]["d"])
        if root is not None:
            done.add(root)
    def rank(j):  # оффис: туслах өрөө коридороос орно, нээлттэй ажлын талбай руу шууд нээгдэхгүй (өөр зам байвал)
        if not office:
            return 0 if food else pass_cost(rooms[j]["name"])
        return 0 if "коридор" in _f(rooms[j]["name"]) else (2 if _open_space(rooms[j]["name"]) else 1)
    # Өрөөнүүдийг нэг нэгээр холбоно: эхлээд коридор/танхимтай хиллэдэг, дараа нь бусад
    while True:
        cand = []
        for i in range(n):
            if i in done:
                continue
            own = next((j for j in range(n) if "хувийн угаал" in rooms[i]["name"].lower() and "мастер" in rooms[j]["name"].lower() and (i, j) in shared), None)
            for j in done if own is None else [own] if own in done else []:       # хувийн угаалгын өрөөнд зөвхөн мастер өрөөнөөс орно
                if (i, j) in shared:
                    if not (office or food) and is_stair(rooms[j]["name"]) and _kind(rooms[i]["name"]) == "aux":
                        cand.append(((1, 7.5, 0), i, j))       # агуулах, хувцасны өрөө шатны өрөөнөөс биш, хажуугийн өрөөнөөс орно
                        continue
                    sc = (-1 if (min(i, j), max(i, j)) in opened else 0 if j in circ else 1, rank(j), -(rooms[j]["w"] * rooms[j]["d"]))
                    cand.append((sc, i, j))
        if not cand:
            break
        cand.sort()
        _, i, j = cand[0]
        if (min(i, j), max(i, j)) not in opened:       # аркаар орж байгаа бол хаалга хэрэггүй
            links.append((i, j, gap(i, j)))
        done.add(i)
    return links


def _shared(r1, r2, eps):
    out = []
    for A, B in ((r1, r2), (r2, r1)):
        if abs(A["y"] + A["d"] - B["y"]) < eps:
            a, b = max(A["x"], B["x"]), min(A["x"] + A["w"], B["x"] + B["w"])
            if b > a:
                out.append(("h", B["y"], a, b))
        if abs(A["x"] + A["w"] - B["x"]) < eps:
            a, b = max(A["y"], B["y"]), min(A["y"] + A["d"], B["y"] + B["d"])
            if b > a:
                out.append(("v", B["x"], a, b))
    return out


def _subtract(a, b, holes):
    parts = [(a, b)]
    for ha, hb in holes:
        nxt = []
        for pa, pb in parts:
            if hb <= pa or ha >= pb:
                nxt.append((pa, pb))
            else:
                if ha > pa:
                    nxt.append((pa, ha))
                if hb < pb:
                    nxt.append((hb, pb))
        parts = nxt
    return [(pa, pb) for pa, pb in parts if pb - pa > 0.05]


# ---------- Планы зураг (Pillow) ----------
def _font(size):
    from PIL import ImageFont
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_plan(plan, path, px_per_m=None):
    from PIL import Image, ImageDraw
    under = jarvis_form.basement(plan)
    w, d, n = plan["w"], plan["d"], plan["floors"] + bool(under)
    scale = px_per_m or max(18, min(60, int(520 / max(w, d))))
    pad, gap, head = 60, 50, 40
    out = int(scale * max([q["depth"] for q in plan.get("decks") or []] or [0]))      # террас, тагтны зай
    pad, gap = pad + out, gap + out
    pw, ph = int(w * scale), int(d * scale)
    img = Image.new("RGB", (pad * 2 + n * pw + (n - 1) * gap, pad * 2 + ph + head + 30), "white")
    dr = ImageDraw.Draw(img)
    f_t, f_r, f_s = _font(18), _font(max(11, min(15, scale // 3))), _font(12)
    t = plan["wall"]
    for i, lv in enumerate(plan["levels"] + (under["levels"] if under else [])):
        ox, oy = pad + i * (pw + gap), pad + head

        def P(x, y):  # y=0 (урд тал) зургийн доод талд
            return ox + x * scale, oy + (d - y) * scale
        dr.text((ox, pad - 10), "Зоорийн давхар" if i == plan["floors"] else "Нэг айлын байр" if plan.get("blind") and n == 1 else f"{i + 1}-р давхар", fill="black", font=f_t)
        for r in lv["rooms"]:
            x0, y0 = P(r["x"], r["y"] + r["d"])
            x1, y1 = P(r["x"] + r["w"], r["y"])
            fill = (232, 240, 248) if "Шат" not in r["name"] else (240, 232, 220)
            dr.rectangle([x0, y0, x1, y1], fill=fill, outline=(120, 120, 120))
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            label = f"{r['name']}\n{r['w']:g}×{r['d']:g} м\n{r['w'] * r['d']:.1f} м²"
            dr.multiline_text((cx, cy), label, fill=(20, 20, 20), font=f_r, anchor="mm", align="center")
            if "Шат" in r["name"]:
                steps = 8
                for k in range(1, steps):
                    yy = y0 + (y1 - y0) * k / steps
                    dr.line([x0 + 4, yy, x1 - 4, yy], fill=(160, 140, 120))
        walls, gaps = interior_walls(lv, w, d)
        for o, c, a, b in walls:
            holes = [(ga, gb) for go, gc, ga, gb in gaps if go == o and abs(gc - c) < 0.05]
            for pa, pb in _subtract(a, b, holes):
                if o == "h":
                    dr.line([P(pa, c), P(pb, c)], fill="black", width=max(3, int(0.12 * scale)))
                else:
                    dr.line([P(c, pa), P(c, pb)], fill="black", width=max(3, int(0.12 * scale)))
        for q in plan.get("decks") or []:
            if q["li"] == i:
                a, b, e = q["pos"], q["pos"] + q["width"], q["depth"]
                k = jarvis_form.wall_at(plan, q["side"], (a + b) / 2)
                qx0, qy0, qx1, qy1 = {"front": (a, k - e, b, k), "back": (a, d - k, b, d - k + e), "left": (k - e, a, k, b), "right": (w - k, a, w - k + e, b)}[q["side"]]
                dr.rectangle([P(qx0, qy1), P(qx1, qy0)], fill=(238, 234, 224), outline=(120, 120, 120), width=2)
                dr.text(P((qx0 + qx1) / 2, (qy0 + qy1) / 2), DECK_MN[q["kind"]], fill=(20, 20, 20), font=f_r, anchor="mm")
        tw = max(4, int(t * scale))
        x0, y0 = P(0, d)
        x1, y1 = P(w, 0)
        for v in plan.get("party") or []:       # айл хоорондын дундын хана
            dr.line([P(v, 0), P(v, d)], fill="black", width=tw)
        for q in plan.get("yards") or [] if plan.get("form") != "villa" else []:
            dr.text(P(q["x"] + q["w"] / 2, q["y"] + q["d"] / 2), "Хашаа", fill=(110, 110, 110), font=f_r, anchor="mm")
        if plan.get("yards"):
            ps = [P(*q) for q in jarvis_form.outline(plan)]
            dr.line(ps + ps[:2], fill="black", width=tw)
        else:
            dr.rectangle([x0, y0, x1, y1], outline="black", width=tw)
        for op in lv["openings"]:
            col = (40, 140, 220) if op["type"] == "window" else (150, 90, 40)
            a, b = op["pos"], op["pos"] + op["width"]
            k = jarvis_form.wall_at(plan, op["side"], (a + b) / 2)
            seg = {"front": (P(a, k), P(b, k)), "back": (P(a, d - k), P(b, d - k)),
                   "left": (P(k, a), P(k, b)), "right": (P(w - k, a), P(w - k, b))}[op["side"]]
            dr.line(seg, fill=col, width=tw + 2)
        # Хэмжээ
        dr.text(((x0 + x1) / 2, y1 + 16), f"{w:g} м", fill="black", font=f_s, anchor="mm")
        dr.text((x0 - 22, (y0 + y1) / 2), f"{d:g} м", fill="black", font=f_s, anchor="mm")
        dr.text(((x0 + x1) / 2, y1 + 30), "цонхтой тал" if plan.get("blind") else "урд тал (орох хаалга)" if i == 0 else "урд тал", fill=(110, 110, 110),
                font=f_s, anchor="mm")
    img.save(path)
    return path


def summary(plan):
    roof = {"gable": "хоёр талдаа налуу", "hip": "дөрвөн талдаа налуу", "flat": "хавтгай", "mansard": "мансард", "aframe": "A-frame"}[plan["roof"]]
    unit = plan.get("purpose") == "apartment" and plan["floors"] == 1
    if unit:
        import jarvis_condo
    lines = [jarvis_condo.describe(plan) if unit else f"{plan['floors']} давхар, {plan['w']:g}×{plan['d']:g} м ({jarvis_form.area(plan):.0f} м²/давхар), {roof} дээвэр"]
    if plan.get("structure") == "steel_sandwich":
        lines[0] += ", метал рам + сэндвич хавтан хана"
    if plan.get("door_h"):
        lines[0] += f", хаалганы өндөр {plan['door_h'] * 1000:.0f} мм"
    beds = sum(r.get("beds", 0) for lv in plan["levels"] for r in lv["rooms"])
    if plan.get("purpose") == "office":
        lines[0] = "Оффис, " + lines[0] + (f", {plan['occupants']} ажилтанд" if plan.get("occupants") else "")
    elif plan.get("purpose") in ("cafe", "restaurant", "bar", "lounge"):
        lines[0] = {"cafe": "Кофе шоп, ", "bar": "Бар, ", "lounge": "Лаунж, "}.get(plan["purpose"], "Ресторан, ") + lines[0] + \
            (f", {plan['occupants']} суудалд" if plan.get("occupants") else "")
    elif plan.get("purpose") in SHOPS:
        import jarvis_shop
        lines[0] = f"{jarvis_shop.MN[plan['purpose']]}, " + lines[0] + (f", {plan['occupants']} {jarvis_shop.UNIT[plan['purpose']]}" if plan.get("occupants") and plan["purpose"] in jarvis_shop.UNIT else "")
    elif beds or plan.get("occupants"):
        need = plan.get("occupants") or 0
        lines[0] += f", нийт {beds} ор" + (f" ({need} хүнд)" if need else "")
    if plan.get("form"):
        lines[0] = f"{jarvis_form.MN[plan['form']]}: {lines[0]}"
    for li in range(len(plan["levels"])):       # налуу таазан доорх өндөр
        hs = jarvis_form.headroom(plan, li)
        if hs:
            net, full, low = (sum(q[k] for q in hs) for k in ("net", "full", "low"))
            lines.append(f"{li + 1}-р давхар налуу таазтай: цэвэр {net:.0f} м²-ийн {full:.0f} м² нь бүтэн өндөртэй, {low:.0f} м² нь 1.5 м-ээс нам")
    if plan.get("basement"):
        lines.append(f"Зоорь (өндөр {plan['basement']['h']:g} м): " + ", ".join(f"{r['name']} {r['w'] * r['d']:.0f}м²" for r in plan["basement"]["rooms"]) + ".")
    for i, lv in enumerate(plan["levels"]):
        rooms = ", ".join(f"{r['name']} {r['w'] * r['d']:.0f}м²" for r in lv["rooms"])
        wins = sum(1 for o in lv["openings"] if o["type"] == "window")
        doors = sum(1 for o in lv["openings"] if o["type"] == "door")
        rooms += "".join(f", {DECK_MN[q['kind']].lower()} {q['width']:g}×{q['depth']:g} м" for q in plan.get("decks") or [] if q["li"] == i)
        lines.append(("Өрөөнүүд" if unit else f"{i + 1}-р давхар") + f": {rooms}. Цонх {wins}" + (f", гадна хаалга {doors}" if doors else ""))
    if plan.get("notes"):
        lines.append("Планд тусгаагүй: " + "; ".join(plan["notes"]))
    return "\n".join(lines)


# ---------- SketchUp үе шатууд (Ruby) ----------
def _rb(s):
    return "'" + str(s).replace("\\", "\\\\").replace("'", "\\'") + "'"


MATS = ("wall = JarvisSU.mat(model, 'JARVIS хана', [236, 226, 208])\n"
        "iwall = JarvisSU.mat(model, 'JARVIS дотор хана', [245, 240, 230])\n"
        "slab = JarvisSU.mat(model, 'JARVIS шал', [170, 170, 170])\n"
        "roofm = JarvisSU.mat(model, 'JARVIS дээвэр', [150, 60, 45])\n"
        "glass = JarvisSU.mat(model, 'JARVIS шил (Glass)', [120, 180, 220], 0.55)\n"
        "frame = JarvisSU.mat(model, 'JARVIS хүрээ', [250, 250, 250])\n"
        "doorm = JarvisSU.mat(model, 'JARVIS хаалга', [110, 70, 40])\n"
        "stairm = JarvisSU.mat(model, 'JARVIS шат', [160, 120, 80])\n")
BASE = 0.3  # суурийн өндөр


def stage_bodies(plan, by_floor=False):
    """[(нэр, ruby body)] — суурь+план → хана → цонх/хаалга → шал/шат → дээвэр. by_floor: давхар бүрийн хана тусдаа шат."""
    w, d, sh, t = plan["w"], plan["d"], plan["storey"], plan["wall"]
    dh = plan.get("door_h") or 2.1
    import jarvis_shop as SH
    shop = SH.is_shop(plan) and plan["floors"] == 1
    flat = shop or bool(plan.get("blind")) and plan["floors"] == 1      # олон айлын байрны нэг айл, дэлгүүр, салон: дээвэр, таазгүй, дотор нь дээрээс харагдана
    stages = []
    su = None
    form = jarvis_form.custom(plan) or bool(plan.get("yards"))
    if plan.get("facade") or plan.get("decks") or plan.get("windows") or plan.get("basement") or flat or form:      # гадна талыг сонгосон: фасадын зурагтай ижил материал, жинхэнэ нүхтэй хана
        import jarvis_su3d as su
    MATS = globals()["MATS"] + (su.materials(plan) if su else "")
    import jarvis_wallpaint as WP
    main = WP.hex_of(WP.main_color(plan))            # дотор хана: зургийн материалын хүснэгттэй ижил будаг
    if main:
        MATS = MATS.replace("[245, 240, 230]", str([int(main[i:i + 2], 16) for i in (0, 2, 4)]))
    # 1. Суурь + план шугам + өрөөний нэр
    if flat:      # тагтны ирмэг хүртэл л гарна: дээд гадаргуу нь тагттай давхцахгүй
        b = [MATS, f"JarvisSU.box(ents, -0.06, -0.06, 0, {w + 0.12:.3f}, {d + 0.12:.3f}, {BASE}, slab, 'Хучилт')"]
        pal = {}
        if shop:                    # шал нь рендер, зурагтай ижил өнгөтэй
            import jarvis_render3d as R3
            pal = R3.PALETTE.get(plan.get("style")) or R3.PALETTE["warm_minimal"]
        rgb = lambda k, old: [int(pal[k][1][i:i + 2], 16) for i in (0, 2, 4)] if pal else old
        b.append(f"parquet = JarvisSU.mat(model, {_rb('JARVIS шал' if shop else 'JARVIS паркет')}, {rgb('floor', [200, 168, 128])})\n"
                 f"tilem = JarvisSU.mat(model, 'JARVIS плита', {rgb('wet', [206, 208, 206])})")
        for r in plan["levels"][0]["rooms"]:
            x0, y0, x1, y1 = max(r["x"], t), max(r["y"], t), min(r["x"] + r["w"], w - t), min(r["y"] + r["d"], d - t)
            m = "tilem" if _kind(r["name"]) == "wet" or shop and any(w in r["name"].lower() for w in ("жакузи", "шүршүүр", "арчилгааны", "будаг", "ариун цэвр")) else "parquet"
            b.append(f"JarvisSU.box(ents, {x0:.3f}, {y0:.3f}, {BASE}, {x1 - x0:.3f}, {y1 - y0:.3f}, 0.008, {m}, 'Шал')")
    else:
        b = [MATS] + [f"JarvisSU.box(ents, {x - 0.3:.3f}, {y - 0.3:.3f}, 0, {bw + 0.6:.3f}, {bd + 0.6:.3f}, {BASE}, {'f_plinth' if su else 'slab'}, 'Суурь')" for x, y, bw, bd in jarvis_form.blocks(plan)]
    b.append("pl = ents.add_group\npl.name = 'План (1-р давхар)'\npe = pl.entities")
    for r in plan["levels"][0]["rooms"]:
        x, y, rw, rd = r["x"], r["y"], r["w"], r["d"]
        b.append(f"pe.add_line(JarvisSU.pt({x}, {y}, {BASE + 0.01}), JarvisSU.pt({x + rw}, {y}, {BASE + 0.01}))")
        b.append(f"pe.add_line(JarvisSU.pt({x + rw}, {y}, {BASE + 0.01}), JarvisSU.pt({x + rw}, {y + rd}, {BASE + 0.01}))")
        b.append(f"pe.add_line(JarvisSU.pt({x + rw}, {y + rd}, {BASE + 0.01}), JarvisSU.pt({x}, {y + rd}, {BASE + 0.01}))")
        b.append(f"pe.add_line(JarvisSU.pt({x}, {y + rd}, {BASE + 0.01}), JarvisSU.pt({x}, {y}, {BASE + 0.01}))")
        b.append(f"JarvisSU.label(pe, {_rb(r['name'] + ' ' + format(rw * rd, '.1f') + ' м²')}, {x + rw / 2}, {y + rd / 2}, {BASE + 0.02})")
    stages.append(("Шал ба план" if flat else "Суурь ба план", "\n".join(b)))
    # 2. Хана (гадна + дотор, хаалганы нүхтэй)
    b = [MATS]
    for i, lv in enumerate(plan["levels"]):
        z = BASE + i * sh
        if by_floor and i:
            stages.append((f"{i}-р давхрын хана", "\n".join(b)))
            b = [MATS]
        b.append(f"fl = ents.add_group\nfl.name = '{i + 1}-р давхарын хана'\ne = fl.entities")
        b += [su.walls(plan, i, side) for side in SIDES] if su else [f"JarvisSU.box(e, 0, 0, {z}, {w}, {t}, {sh}, wall)",
              f"JarvisSU.box(e, 0, {d - t}, {z}, {w}, {t}, {sh}, wall)",
              f"JarvisSU.box(e, 0, {t}, {z}, {t}, {d - 2 * t}, {sh}, wall)",
              f"JarvisSU.box(e, {w - t}, {t}, {z}, {t}, {d - 2 * t}, {sh}, wall)"]
        walls, gaps = interior_walls(lv, w, d)
        low = jarvis_form.slope_sides(plan, i)
        for o, c, a, bb in walls:
            it = jarvis_form.PARTY if o == "v" and any(abs(c - v) < 0.02 for v in plan.get("party") or []) else 0.12
            holes = [(ga, gb) for go, gc, ga, gb in gaps if go == o and abs(gc - c) < 0.05]
            a, bb = max(a, t), min(bb, (w if o == "h" else d) - t)
            a, bb = jarvis_form.trim(plan, o, c, a, bb, t)
            for pa, pb in _subtract(a, bb, holes):
                if low:
                    b += su.low_wall(plan, i, o, c, pa, pb, it, z, sh - 0.3)
                elif o == "h":
                    b.append(f"JarvisSU.box(e, {pa:.3f}, {c - it / 2:.3f}, {z}, {pb - pa:.3f}, {it}, {sh - 0.2}, iwall)")
                else:
                    b.append(f"JarvisSU.box(e, {c - it / 2:.3f}, {pa:.3f}, {z}, {it}, {pb - pa:.3f}, {sh - 0.2}, iwall)")
            arcs = [(ga, gb) for _, _, (go, gc, ga, gb), kind in passes(lv) if kind == "arch" and go == o and abs(gc - c) < 0.05]
            holes += [q for q in arcs if abs(q[0] - bb) < 0.02]
            for ga, gb in holes if not low else ():  # хаалга, аркын дээд хэсэг (налуу таазтай давхарт хаалга таазанд хүрнэ)
                if any(abs(ga - p) < 0.02 and abs(gb - q) < 0.02 for p, q in arcs):         # нуман доод ирмэгтэй
                    line = [((u0 + u1) / 2, low) for u0, u1, low in arch_boxes(gb - ga, sh - 0.2, 0.06)]
                    line = [(ga, sh - 0.2), (ga, ARCH_Z)] + [(ga + u, low) for u, low in line] + [(gb, ARCH_Z), (gb, sh - 0.2)]
                    pts = ", ".join(f"[{u:.3f}, {c - it / 2:.3f}, {z + h:.3f}]" if o == "h" else f"[{c - it / 2:.3f}, {u:.3f}, {z + h:.3f}]" for u, h in line)
                    b.append(f"JarvisSU.sheet(e, [{pts}], [], {'0, 1' if o == 'h' else '1, 0'}, {it}, iwall)")
                elif o == "h":
                    b.append(f"JarvisSU.box(e, {ga:.3f}, {c - it / 2:.3f}, {z + dh:.3f}, {gb - ga:.3f}, {it}, {sh - 0.2 - dh:.2f}, iwall)")
                else:
                    b.append(f"JarvisSU.box(e, {c - it / 2:.3f}, {ga:.3f}, {z + dh:.3f}, {it}, {gb - ga:.3f}, {sh - 0.2 - dh:.2f}, iwall)")
    import jarvis_veneer
    import jarvis_carpet
    import jarvis_parquet
    if plan["roof"] not in jarvis_form.SPECIAL:         # налуу таазтай хананд будаг, хавтангийн давхарга дээврээс цухуйна: зурахгүй
        b += WP.su_paint(plan, BASE) + jarvis_veneer.su_panels(plan, BASE)
    if plan["roof"] != "aframe":
        b += jarvis_carpet.su_floor(plan, BASE) + jarvis_parquet.su_floor(plan, BASE)
    stages.append((f"{len(plan['levels'])}-р давхрын хана" if by_floor and len(plan["levels"]) > 1 else "Хана", "\n".join(b)))
    # 3. Цонх, хаалга
    b = [MATS] + (su.openings(plan) if su else [])
    for i, lv in enumerate([] if su else plan["levels"]):
        z = BASE + i * sh
        for op in lv["openings"]:
            if op["type"] == "door":
                b.append(f"JarvisSU.opening(ents, :{op['side']}, 0, 0, {w}, {d}, {op['pos']}, {z}, {op['width']}, {dh}, doorm, frame)")
            elif op["type"] == "garage":
                b.append(f"JarvisSU.opening(ents, :{op['side']}, 0, 0, {w}, {d}, {op['pos']}, {z}, {op['width']}, {op.get('height') or GARAGE_H}, doorm, frame)")
            else:
                b.append(f"JarvisSU.opening(ents, :{op['side']}, 0, 0, {w}, {d}, {op['pos']}, {z + 0.9}, {op['width']}, 1.4, glass, frame)")
    stages.append(("Цонх, хаалга", "\n".join(b)))
    if flat:
        if su and not shop:
            stages.append(("Тагт", "\n".join([MATS] + su.outside(dict(plan, levels=[dict(lv, openings=[]) for lv in plan["levels"]])))))
        import jarvis_condo
        stages.append(("Тавилга", "\n".join([MATS] + jarvis_condo.su_furniture(plan, BASE))))
        return stages
    # 4. Давхар хоорондын шал (шатны нүхтэй), шат
    b = [MATS]
    for i in range(plan["floors"]):
        z = BASE + (i + 1) * sh - 0.2
        top = i == plan["floors"] - 1
        for r in plan["levels"][i]["rooms"]:
            above = plan["levels"][i + 1]["rooms"] if not top else []
            stair_hole = "Шат" in r["name"] and any("Шат" in a["name"] for a in above)
            if stair_hole:
                continue
            # Гадна хананы дотор талаас эхэлнэ (хананы гадаргуутай давхцахгүй)
            own = {k for k, v in (r.get("edge") or {}).items() if v is None}      # хонхор хашаан дахь гадна хана
            k = t + jarvis_form.floor_inset(plan, i, (i + 1) * sh)                # налуу дээврийн дотор
            kx, ky = (k, t) if "left" in jarvis_form.slope_sides(plan, i) else (t, k)
            x0, y0 = max(r["x"] + (t if "left" in own else 0), kx), max(r["y"] + (t if "front" in own else 0), ky)
            x1, y1 = min(r["x"] + r["w"] - (t if "right" in own else 0), w - kx), min(r["y"] + r["d"] - (t if "back" in own else 0), d - ky)
            if x1 - x0 > 0.05 and y1 - y0 > 0.05:
                b.append(f"JarvisSU.box(ents, {x0:.3f}, {y0:.3f}, {z}, {x1 - x0:.3f}, {y1 - y0:.3f}, 0.2, slab)")
        if not top:
            for r in plan["levels"][i]["rooms"]:
                if "Шат" in r["name"]:
                    steps = int(sh / 0.18)
                    run = max(0.22, (max(r["w"], r["d"]) - 0.4) / steps)
                    along_y = r["d"] >= r["w"]
                    for k in range(steps):
                        zz = BASE + i * sh + k * sh / steps
                        if along_y:
                            b.append(f"JarvisSU.box(ents, {r['x'] + 0.1}, {r['y'] + 0.2 + k * run:.3f}, {zz:.3f}, {min(1.1, r['w'] - 0.2)}, {run:.3f}, {sh / steps:.3f}, stairm)")
                        else:
                            b.append(f"JarvisSU.box(ents, {r['x'] + 0.2 + k * run:.3f}, {r['y'] + 0.1}, {zz:.3f}, {run:.3f}, {min(1.1, r['d'] - 0.2)}, {sh / steps:.3f}, stairm)")
    stages.append(("Шал, тааз, шат", "\n".join(b)))
    if plan.get("basement"):
        stages.append(("Зоорь", MATS + su.basement(plan)))
    # 5. Дээвэр
    top = BASE + plan["floors"] * sh
    if su:
        stages.append(("Гадна өнгөлгөө, террас, тагт", "\n".join([MATS] + su.cladding(plan) + su.outside(plan))))
        roofm, gable = "f_roof", "f_wall"
    else:
        roofm, gable = "roofm", "wall"
    if su and plan["roof"] == "flat" and "eaves" in ((plan.get("facade") or {}).get("extra") or []):
        body = su.eaves(plan)
    elif form and jarvis_form.custom(plan):
        body = su.form_roof(plan)
    elif plan["roof"] == "flat":
        body = f"JarvisSU.flat_roof(ents, 0, 0, {top}, {w}, {d}, {roofm if su else 'slab'})"
    elif plan["roof"] == "hip":
        body = f"JarvisSU.hip_roof(ents, 0, 0, {top}, {w}, {d}, {min(d * 0.3, 3.5):.2f}, {roofm})"
    else:
        body = (f"JarvisSU.gable_roof(ents, 0, 0, {top}, {w}, {d}, {min(min(w, d) * 0.35, 4.0):.2f}, {roofm}, 0.5, "
                f"{':x' if w >= d else ':y'}, {gable})")
    stages.append(("Дээвэр", MATS + body))
    return stages


# ---------- Зурахаас өмнө планыг автоматаар засах ----------
_HABITABLE = ("зочн", "унтлаг", "хүүхд", "гал тогоо", "ажлын", "хоолн")


@functools.lru_cache(maxsize=4096)
def _f(s):
    return str(s).lower().replace("ө", "о").replace("ү", "у").replace("ё", "е")


def _ov(a, b, eps=0.01):
    return (min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]) > eps and
            min(a["y"] + a["d"], b["y"] + b["d"]) - max(a["y"], b["y"]) > eps)


def _cut(r, s):
    """r тэгш өнцөгтөөс s-г хасна → үлдсэн тэгш өнцөгтүүд (1 м-ээс нарийныг хаяна)."""
    if not _ov(r, s):
        return [r]
    x0, y0, x1, y1 = r["x"], r["y"], r["x"] + r["w"], r["y"] + r["d"]
    sx0, sy0, sx1, sy1 = max(x0, s["x"]), max(y0, s["y"]), min(x1, s["x"] + s["w"]), min(y1, s["y"] + s["d"])
    parts = [(x0, y0, sx0, y1), (sx1, y0, x1, y1), (sx0, y0, sx1, sy0), (sx0, sy1, sx1, y1)]
    out = []
    for a, b, c, d in parts:
        if c - a >= 1.0 and d - b >= 1.0:
            out.append({"name": r["name"], "x": round(a, 2), "y": round(b, 2), "w": round(c - a, 2), "d": round(d - b, 2)})
    return out


def _free_extend(rooms, i, W, D):
    """i-р өрөөг сул (өрөөгүй) зай руу тал бүрээр нь сунгана. Сунгасан эсэх."""
    r = rooms[i]
    others = [o for k, o in enumerate(rooms) if k != i]
    grown = False
    for side in ("left", "right", "down", "up"):
        if side == "left":
            limit = max([0.0] + [o["x"] + o["w"] for o in others
                                 if o["x"] + o["w"] <= r["x"] + 0.01 and
                                 min(o["y"] + o["d"], r["y"] + r["d"]) - max(o["y"], r["y"]) > 0.01])
            if r["x"] - limit > 0.04:
                r["w"] = round(r["w"] + r["x"] - limit, 2)
                r["x"] = round(limit, 2)
                grown = True
        elif side == "right":
            limit = min([W] + [o["x"] for o in others
                               if o["x"] >= r["x"] + r["w"] - 0.01 and
                               min(o["y"] + o["d"], r["y"] + r["d"]) - max(o["y"], r["y"]) > 0.01])
            if limit - (r["x"] + r["w"]) > 0.04:
                r["w"] = round(limit - r["x"], 2)
                grown = True
        elif side == "down":
            limit = max([0.0] + [o["y"] + o["d"] for o in others
                                 if o["y"] + o["d"] <= r["y"] + 0.01 and
                                 min(o["x"] + o["w"], r["x"] + r["w"]) - max(o["x"], r["x"]) > 0.01])
            if r["y"] - limit > 0.04:
                r["d"] = round(r["d"] + r["y"] - limit, 2)
                r["y"] = round(limit, 2)
                grown = True
        else:
            limit = min([D] + [o["y"] for o in others
                               if o["y"] >= r["y"] + r["d"] - 0.01 and
                               min(o["x"] + o["w"], r["x"] + r["w"]) - max(o["x"], r["x"]) > 0.01])
            if limit - (r["y"] + r["d"]) > 0.04:
                r["d"] = round(limit - r["y"], 2)
                grown = True
    return grown


def _gap_area(lv, W, D):
    total = sum(r["w"] * r["d"] for r in lv["rooms"])
    over = 0.0
    rs = lv["rooms"]
    for k, a in enumerate(rs):
        for b in rs[k + 1:]:
            ox = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            oy = min(a["y"] + a["d"], b["y"] + b["d"]) - max(a["y"], b["y"])
            if ox > 0 and oy > 0:
                over += ox * oy
    return W * D - sum(q["w"] * q["d"] for q in lv.get("void") or []) - (total - over), over


def _outer_sides(r, W, D):
    """Өрөөний гадна ханатай хүрэлцэх талууд: [(тал, эхлэл, төгсгөл)] (тухайн хананы дагуух координатаар)."""
    out = []
    if r["y"] < 0.01:
        out.append(("front", r["x"], r["x"] + r["w"]))
    if r["y"] + r["d"] > D - 0.01:
        out.append(("back", r["x"], r["x"] + r["w"]))
    if r["x"] < 0.01:
        out.append(("left", r["y"], r["y"] + r["d"]))
    if r["x"] + r["w"] > W - 0.01:
        out.append(("right", r["y"], r["y"] + r["d"]))
    return out + [tuple(q) for q in r.get("out") or []]          # Г, П хэлбэрийн хашаа руу харсан хана


# ---------- Орох хаалганаас бүх өрөөнд хүрэх зам ----------
ACCESS_PURPOSES = ("house", "apartment", "dormitory")
PUBLIC_PURPOSES = ("office", "cafe", "restaurant", "bar", "lounge", *SHOPS)     # зочин, ажилтны зам: зөвхөн хүрэх замгүй, хувийн өрөөгөөр дамжсаныг алдаа гэнэ
HALL_W = 1.3        # шинэ коридорын тэнхлэг хоорондын өргөн (цэвэр ~1.2 м)


def _kind(name):
    n = _f(name)
    if any(k in n for k in ("угаал", "ариун цэвр", "шуршуур", "душ", "жорлон", "ванн", "санузел")):
        return "wet"
    if any(k in n for k in ("унтлаг", "хуухд", "мастер")):
        return "bed"
    if any(k in n for k in ("хувцас", "гардероб", "хадгал", "агуулах", "тагт", "террас", "веранда", "техник", "бойлер", "котел", "гараж")):
        return "aux"
    return ""


def _level_access(lv, w, d, ground=True):
    """[(хүндрэл 1-2, хүрэх өрөөний дугаар, асуудал)]. 2: хүрэх замгүй эсвэл хувийн өрөөгөөр дамжина, 1: зөвхөн гал тогоогоор."""
    rooms = lv["rooms"]
    if len(rooms) < 2:
        return []
    if ground and lv.get("party"):              # хос айл, таунхаус: айл бүр өөрийн орох хаалганаас
        xs, roots = [0.0] + list(lv["party"]) + [w], []
        for a, b in zip(xs, xs[1:]):
            part = [i for i, r in enumerate(rooms) if a - 0.05 <= r["x"] and r["x"] + r["w"] <= b + 0.05]
            got = [i for i in part for o in lv.get("openings", []) if o["type"] == "door" and any(
                s == o["side"] and p <= o["pos"] + o["width"] / 2 <= q for s, p, q in _outer_sides(rooms[i], w, d))]
            roots += sorted(got, key=lambda i: pass_cost(rooms[i]["name"]))[:1]
    elif ground:
        roots = [_entry_room(lv, w, d)]
    else:
        roots = [i for i, r in enumerate(rooms) if is_stair(r["name"])][:None if lv.get("party") else 1]
    if not roots or roots[0] is None:
        return []
    near = {}
    for i, j, _ in door_links(lv, w, d) + open_links(lv):
        near.setdefault(i, []).append(j)
        near.setdefault(j, []).append(i)
    via, queue = {q: [] for q in roots}, list(roots)
    for i in queue:
        for j in near.get(i, []):
            if j not in via:
                via[j] = via[i] + ([i] if i not in roots else [])
                queue.append(j)
    out = []
    for i, r in enumerate(rooms):
        if i not in via:
            out.append((2, i, f"{r['name']} руу орох зам алга"))
            continue
        k = _kind(r["name"])
        for q in via[i]:
            name, cost, kq = rooms[q]["name"], 1 if "хулээн авах" in _f(rooms[q]["name"]) else pass_cost(rooms[q]["name"]), _kind(rooms[q]["name"])
            if cost < 2 or ("гараж" in _f(name) and k == "aux") or (kq == "bed" and k in ("wet", "aux")) or (cost == 2 and k == "aux"):
                continue
            out.append((1 if cost == 2 else 2, i, f"{r['name']} руу зөвхөн {name}-өөр дамжин орно"))
            break
    return out


def access_problems(plan, soft=False):
    """Айл, байрны планд орох хаалга/шатнаас өрөө бүрд хүрэх замын асуудлууд (текст). soft: гал тогоогоор дамжихыг ч оруулна."""
    if plan.get("purpose", "house") not in ACCESS_PURPOSES + PUBLIC_PURPOSES:
        return []
    many = len(plan["levels"]) > 1
    return [(f"{li + 1}-р давхарт " if many else "") + text for li, lv in enumerate(plan["levels"])
            for hard, _, text in _level_access(lv, plan["w"], plan["d"], li == 0) if hard == 2 or soft]


_ACCESS_ASK = re.compile(r"холбо[лс]т|holbol?t|holbos|нэвт[эр]|nevt[er]|(?:орж|орох|очиж|хүрч|хурч|orj|oroh|ochij|hurch|xurch)\s+(?:чад|болох|chad|boloh|zam|зам)|"
                         r"(?:zam|зам)\s*(?:garga|гарга|alga|алга|bai|бай)")


_OPEN_ASK = re.compile(r"(?:задгай|zadgai|нээлттэй|neelttei|neeltei|open\s*(?:plan|kitchen)|ханагүй|hanagui|hanagvi|(?:ханы[а-я]*|хана|haniig|hana)\s+(?:нь\s+|ni\s+)?(?:авч хая|avch hay|устга|ustga|арилга|arilga))")
_ARCH_ASK = re.compile(r"\b(?:арк|арка|ark|arka|arc|arch|арк[а-я]+|arkaar|arcaar|arktai|arctai|нуман|numan)\b")


_JOIN_ASK = re.compile(r"нэгдс|нэгдм|negds|negdm|нийлс|niils|нэгтгэ|нэгтэг|negtge|negteg|нийлүүл|нийлүл|niiluul|niilvvl|niilul|хамт|hamt|(?:нэг|neg)\s+(?:том\s+|tom\s+)?(?:өрөө|oroo|uruu|болго|bolgo|зай|zai)")


def join_request(text):
    """"gal togoo zochnii oroog negtge": гал тогоо, зочны өрөөг нэг болгох хүсэлт эсэх."""
    t = str(text).lower()
    f = _f(t)
    return bool(_JOIN_ASK.search(t)) and any(k in f for k in ("гал тогоо", "gal togo", "kitchen")) and any(k in f for k in ("зочн", "zochn", "living"))


_IN_ROOM = re.compile(r"(?<!\w)(?:өрөөнд|ороонд|oroond|uruund|uroond|oruund)(?!\w)")
_NOT_ROOM = re.compile(r"байшин|baishin|bayshin|house|хаус|haus|давхар|davhar|байр(?!л)|bair(?!l)|кондо|kondo|condo|вилл|vill|сууц|suuts|унтла|untla|угаал|ugaal|жорлон|jorlon|ариун|ariun|гараж|garaj|коридор|koridor|"
                       r"үүдний|uudnii|студи|studi|хүүхд|huuhd|ажлын өр|ajliin (?:or|ur)|оффис|offi|агуулах|aguulah|саун|saun")


def open_room_request(text):
    """"8x6 hemjeetei oroond gal togoo zochnii oroo 2 negdsen baidlaar zur": байшин биш, гал тогоо ба зочны өрөө хоёул байх НЭГ өрөө эсэх."""
    t = str(text).lower()
    f = _f(t)
    both = any(k in f for k in ("гал тогоо", "gal togo", "kitchen")) and any(k in f for k in ("зочн", "zochn", "living"))
    return both and not _NOT_ROOM.search(t) and bool(re.search(r"\d\s*(?:мм|mm|см|cm|м|m)?\s*[xх×*]\s*\d", t)) and bool(_JOIN_ASK.search(t) or _OPEN_ASK.search(t) or _IN_ROOM.search(t))


def open_room(w, d):
    """Гал тогоо, зочны өрөө хоёр нь хоорондоо ханагүй нэг өрөө: урд талд хаалга, урд хойд талд цонх. Хэт жижиг, том бол None."""
    if min(w, d) < 4 or not 20 <= w * d <= 90:
        return None
    wide = w >= 6.5
    door = {"type": "door", "side": "front", "pos": round(w / 2 - 0.5, 2) if wide else 0.6, "width": 1.0}
    win = round(min(2.4, max(1.2, w * d / 8 / 1.5 / (4 if wide else 2))), 1)
    spots = [("front", w / 4 - 0.25), ("front", 3 * w / 4 + 0.25), ("back", w / 4), ("back", 3 * w / 4)] if wide else [("front", (w + 1.6) / 2), ("back", w / 2)]
    return normalize({"w": w, "d": d, "floors": 1, "levels": [{"rooms": [{"name": "Зочны өрөө, гал тогоо", "x": 0, "y": 0, "w": w, "d": d}],
                      "openings": [door] + [{"type": "window", "side": s, "pos": round(c - win / 2, 2), "width": win} for s, c in spots]}]})


def pass_request(text, plan):
    """"1.05 s 1.04 luu arc", "gal togoo zochnii oroog neelttei bolgo" → (давхар, i, j, "arch" | "open"). Хүсэлт биш бол None,
    хүссэн боловч болохгүй бол шалтгаан (str)."""
    t = str(text).lower()
    kind = "arch" if _ARCH_ASK.search(t) else "open" if _OPEN_ASK.search(t) else None
    if not kind and _JOIN_ASK.search(t):        # "gal togoo zochnii oroog negtge": зөвхөн энэ хоёрт; хажуугийн өрөөг жижигрүүлэхгүй, хоорондын ханыг л авна
        f = _f(t)
        both = any(k in f for k in ("гал тогоо", "gal togo", "kitchen")) and any(k in f for k in ("зочн", "zochn", "living", "хоолн", "hooln"))
        got = pass_request(t + " neelttei", plan) if both or re.search(r"\d", t) else None
        if not isinstance(got, tuple):
            return None
        pair = [_f(plan["levels"][got[0]]["rooms"][k]["name"]) for k in got[1:3]]
        day = [any(w in n for w in ("гал тогоо", "зочны ор", "хоолн")) for n in pair]
        return got if all(day) else None
    if not kind:
        return None
    levels = plan["levels"]
    nums = [(int(a) - 1, int(b) - 1) for a, b in re.findall(r"\b(\d)\.(\d{2})\b", t)]
    if not nums and len(levels) == 1:
        nums = [(0, int(a) - 1) for a in re.findall(r"(?<![\d.,xх*])\b(\d{1,2})\b(?!\s*(?:м|m|давхар|davhar|[xх*]))", t)]
    f = _f(t)
    kit, liv = any(k in f for k in ("гал тогоо", "gal togo", "kitchen")), any(k in f for k in ("зочн", "zochn", "living", "хоолн", "hooln"))
    if len(nums) >= 2:
        (l1, i), (l2, j) = nums[:2]
        if l1 != l2 or i == j:
            return "хоёр өрөө нэг давхарт байх ёстой"
        if l1 >= len(levels) or max(i, j) >= len(levels[l1]["rooms"]):
            return "ийм дугаартай өрөө алга"
        pairs = [(l1, i, j)]
    elif kit or liv:
        other = ("зочны ор", "гэр бул", "zochnii", "living") if "хоолн" not in f and "hooln" not in f or "зочн" in f or "zochn" in f else ("хоолн",)
        pairs = [(li, i, j) for li, lv in enumerate(levels) for i, r in enumerate(lv["rooms"]) for j, q in enumerate(lv["rooms"])
                 if "гал тогоо" in _f(r["name"]) and any(k in _f(q["name"]) for k in other) and i != j]
        if not pairs:
            return "гал тогоо, зочны өрөө хоёр энэ планд тусдаа алга"
    else:
        return None
    for li, i, j in pairs:
        r, q = levels[li]["rooms"][i], levels[li]["rooms"][j]
        if is_stair(r["name"]) or is_stair(q["name"]) or "wet" in (_kind(r["name"]), _kind(q["name"])):
            return f"{r['name']}, {q['name']} хоёрын хооронд задгай нүх тохиромжгүй"
        if any(b - a >= 1.2 for _, _, a, b in _shared(r, q, 0.05)):
            return li, min(i, j), max(i, j), kind
    return f"{r['name']}, {q['name']} хоёр 1.2 м-ээс урт нийтлэг ханагүй"


def keep_kitchen(new, old, change):
    """Хана аваад өрөө нэгтгэхэд гал тогоо нэрнээсээ алга болсон бол ({(давхар, хуучин нэр): шинэ нэр}, план), үгүй бол ({}, new).
    Гал тогооны тухай хүсэлтэд ("gal togoog has") хүрэхгүй."""
    kit = lambda r: "гал тогоо" in _f(r["name"])
    f = _f(change)
    if any(k in f for k in ("гал тогоо", "gal togo", "kitchen")) or any(kit(r) for lv in new["levels"] for r in lv["rooms"]):
        return {}, new
    for li, lv in enumerate(old["levels"][:len(new["levels"])]):
        for r in filter(kit, lv["rooms"]):
            over = lambda q: max(0, min(r["x"] + r["w"], q["x"] + q["w"]) - max(r["x"], q["x"])) * max(0, min(r["y"] + r["d"], q["y"] + q["d"]) - max(r["y"], q["y"]))
            rooms = new["levels"][li]["rooms"]
            q = max(rooms, key=over)
            if over(q) < 0.6 * r["w"] * r["d"] or _kind(q["name"]) or is_stair(q["name"]) or not any(k in _f(q["name"]) for k in ("зочн", "хоолн", "гэр бул", "өрөө", "ороо")):
                continue
            name = "Зочны өрөө, гал тогоо" if "зочн" in _f(q["name"]) else (q["name"] + ", гал тогоо")[:30]
            levels = [dict(v, rooms=[dict(x, name=name) if x is q else x for x in v["rooms"]]) for v in new["levels"]]
            return {(li, q["name"]): name}, dict(new, levels=levels)
    return {}, new


def add_pass(plan, req):
    """pass_request-ийн хариуг планд нэмнэ (нэг хос өрөөнд нэг холболт)."""
    li, i, j, kind = req
    levels = [dict(lv) for lv in plan["levels"]]
    pair = [levels[li]["rooms"][k]["name"] for k in (i, j)]
    levels[li]["passes"] = [x for x in levels[li].get("passes") or [] if sorted(x["rooms"]) != sorted(pair)] + [{"rooms": pair, "kind": kind}]
    return normalize(dict(plan, levels=levels))


def access_request(text):
    """"oroonuudiin holboltiig zas", "shat ruu ochij chadahgui bna": өрөөнүүдийн холболтын тухай хүсэлт эсэх."""
    return bool(_ACCESS_ASK.search(str(text).lower()))


def _min_side(name):
    n = _f(name)
    if any(_f(h) in n for h in _HABITABLE) or _kind(name) == "bed":
        return 2.4
    return 1.2 if is_circulation(name) else 1.5


def _min_area(name):
    n = _f(name)
    for k, a in (("зочн", 14.5), ("унтлаг", 9.6), ("хуухд", 8.6), ("гал тогоо", 6.6), ("угаал", 3.0), ("ажлын", 7.0)):
        if k in n:
            return a
    return 2.0


def _carve(lv, w, d, strip):
    """Өрөөнүүдээс strip (коридор) тэгш өнцөгтийг огтолж авсан давхар. Аль нэг өрөө тэгш өнцөгт биш болох эсвэл хэт
    жижгэрэх бол None. Шат хөндөхгүй."""
    rooms, cost = [], 0.0
    for r in lv["rooms"]:
        if not _ov(r, strip):
            rooms.append(dict(r))
            continue
        if is_stair(r["name"]):
            return None
        x0, y0, x1, y1 = r["x"], r["y"], r["x"] + r["w"], r["y"] + r["d"]
        sx0, sy0, sx1, sy1 = strip["x"], strip["y"], strip["x"] + strip["w"], strip["y"] + strip["d"]
        e = 0.02
        if sx0 <= x0 + e and sx1 >= x1 - e:
            if sy0 <= y0 + e:
                y0 = sy1
            elif sy1 >= y1 - e:
                y1 = sy0
            else:
                return None
        elif sy0 <= y0 + e and sy1 >= y1 - e:
            if sx0 <= x0 + e:
                x0 = sx1
            elif sx1 >= x1 - e:
                x1 = sx0
            else:
                return None
        else:
            return None
        n = dict(r, x=round(x0, 2), y=round(y0, 2), w=round(x1 - x0, 2), d=round(y1 - y0, 2))
        if min(n["w"], n["d"]) < min(_min_side(r["name"]), min(r["w"], r["d"])) - 0.01 or n["w"] * n["d"] < _min_area(r["name"]):
            return None
        hab = any(_f(h) in _f(r["name"]) for h in _HABITABLE)
        if hab and not _outer_sides(n, w, d):
            return None
        cost += (r["w"] * r["d"] - n["w"] * n["d"]) * (1.5 if hab else 1.0)
        rooms.append(n)
    # Одоо байгаа коридортой нийлээд нэг тэгш өнцөгт болох бол нэгтгэнэ
    for r in rooms:
        if "коридор" in _f(r["name"]):
            for o, c, a, b in _shared(r, strip, 0.02):
                p, q = ("x", "w") if o == "h" else ("y", "d")
                u, v = ("y", "d") if o == "h" else ("x", "w")
                if abs(r[p] - strip[p]) < 0.02 and abs(r[q] - strip[q]) < 0.02:
                    r[u], r[v] = round(min(r[u], strip[u]), 2), round(r[v] + strip[v], 2)
                    return dict(lv, rooms=rooms), cost
    near = any(is_circulation(r["name"]) and not is_stair(r["name"]) and b - a >= 1.2
               for r in rooms for _, _, a, b in _shared(r, strip, 0.02))
    rooms.append(dict(strip, name="Коридор"))
    return dict(lv, rooms=rooms), cost + (1.0 if near else 5.0)       # танхим, коридороос тасархай коридор муу


def _access_score(lv, w, d, ground):
    """Бага нь сайн: (хүнд асуудал, хөнгөн асуудал, шатны хаалга урт талд)."""
    bad = _level_access(lv, w, d, ground)
    side = 0
    for i, j, (o, c, a, b) in door_links(lv, w, d):
        for q in (i, j):
            r = lv["rooms"][q]
            side += is_stair(r["name"]) and (o == "h") == (r["w"] > r["d"])
    return sum(h == 2 for h, *_ in bad), sum(h == 1 for h, *_ in bad), side


def _strips(lv, w, d):
    """Коридор байж болох зурвасууд: өрөөнүүдийн ирмэгийн дагуу, HALL_W өргөн."""
    xs = sorted({round(v, 2) for r in lv["rooms"] for v in (r["x"], r["x"] + r["w"])})
    ys = sorted({round(v, 2) for r in lv["rooms"] for v in (r["y"], r["y"] + r["d"])})
    seen = set()
    for along, across, top, flip in ((xs, ys, d, False), (ys, xs, w, True)):
        for k, a in enumerate(along):
            for b in along[k + 1:]:
                if b - a < 1.2:
                    continue
                for c in across:
                    for lo in (c, round(c - HALL_W, 2)):
                        if lo < 0 or lo + HALL_W > top or (flip, a, b, lo) in seen:
                            continue
                        seen.add((flip, a, b, lo))
                        L = round(b - a, 2)
                        yield {"x": lo, "y": a, "w": HALL_W, "d": L} if flip else {"x": a, "y": lo, "w": L, "d": HALL_W}


def _fix_access(lv, w, d, ground):
    """Орох хаалга/шатнаас хүрэхгүй өрөөтэй давхарт коридор нэмж, шаардлагатай бол хоёр өрөөний байрыг солино.
    (шинэ давхар, тэмдэглэл) эсвэл None."""
    def entry_ok(new):
        """Гадна хаалга анхны өрөөндөө бүтнээрээ үлдсэн эсэх."""
        if not ground:
            return True
        was, now = _entry_room(lv, w, d), _entry_room(new, w, d)
        if was is None or now is None or lv["rooms"][was]["name"] != new["rooms"][now]["name"]:
            return False
        for o in new["openings"]:
            if o["type"] == "door":
                if not any(s == o["side"] and a + 0.15 <= o["pos"] + 1e-6 and o["pos"] + o["width"] <= b - 0.15 + 1e-6 or
                           s == o["side"] and a < 0.01 and o["pos"] >= 0.5 and o["pos"] + o["width"] <= b - 0.15 + 1e-6
                           for r in new["rooms"] for s, a, b in _outer_sides(r, w, d)):
                    return False
        return True

    def carved(base):
        for s in _strips(base, w, d):
            got = _carve(base, w, d, s)
            if got and entry_ok(got[0]):
                yield got

    def swapped(base):
        rs = base["rooms"]
        fixed = {_entry_room(base, w, d)} | {i for i, r in enumerate(rs) if is_stair(r["name"])}
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                a, b = rs[i], rs[j]
                if i in fixed or j in fixed or a["name"] == b["name"]:
                    continue
                ok = True
                for r, to in ((a, b), (b, a)):
                    if min(to["w"], to["d"]) < _min_side(r["name"]) or to["w"] * to["d"] < max(_min_area(r["name"]), 0.7 * min(r["w"] * r["d"], 20)):
                        ok = False
                    if any(_f(h) in _f(r["name"]) for h in _HABITABLE) and not _outer_sides(to, w, d):
                        ok = False
                if not ok:
                    continue
                box = ("x", "y", "w", "d")
                rooms = [dict(r) for r in rs]
                rooms[i].update({k: b[k] for k in box})
                rooms[j].update({k: a[k] for k in box})
                yield dict(base, rooms=rooms), 4.0
    start = _access_score(lv, w, d, ground)
    best = (start, 0.0, lv, "")

    def better(gen, note, base_cost=0.0):
        nonlocal best
        for new, cost in gen:
            key = _access_score(new, w, d, ground)
            if (key[:2], key[2] * 2 + cost + base_cost) < (best[0][:2], best[0][2] * 2 + best[1]):
                best = (key, cost + base_cost, new, note)
    better(carved(lv), "коридор нэмж")
    if best[0][:2] != (0, 0):
        better(swapped(lv), "өрөөнүүдийн байрыг сольж")
    if best[0][:2] != (0, 0):           # нэг алхмаар болоогүй: хамгийн ойртсон хувилбараас дахин
        for _ in range(2):
            was = best
            better(carved(was[2]), "коридор нэмж", was[1])
            if best[0][:2] == (0, 0) or best is was:
                break
    return None if best[0][:2] >= start[:2] else (best[2], best[3])


def repair(plan, access=False):
    """Шат, сул зай, цонхгүй өрөөг засна. (засварласан план, засварын тэмдэглэл, үлдсэн асуудал).
    access: JARVIS-ийн шинээр гаргаж буй планд өрөө бүрд хүрэх зам гаргаж коридор нэмнэ (бэлэн зургийн өрөөг хөдөлгөхгүй)."""
    import copy
    p = copy.deepcopy(plan)
    if p.get("solo"):                          # хэмжсэн бодит өрөө: хаалга, цонхыг нь зөөж засахгүй
        return p, [], []
    W, D = p["w"], p["d"]
    notes, left = [], []
    # 1) Шат: бүх давхарт 1-р давхрынхтай ижил байрлал
    if len(p["levels"]) > 1:
        st0 = next((r for r in p["levels"][0]["rooms"] if "шат" in _f(r["name"])), None)
        if st0:
            S = {k: st0[k] for k in ("x", "y", "w", "d")}
            for li, lv in enumerate(p["levels"][1:], start=2):
                cur = next((r for r in lv["rooms"] if "шат" in _f(r["name"])), None)
                if cur and all(abs(cur[k] - S[k]) < 0.05 for k in S):
                    continue
                rooms = []
                for r in lv["rooms"]:
                    if r is cur:
                        r = dict(r, name="Хадгалах өрөө")
                    rooms += _cut(r, S)
                rooms.append(dict(S, name="Шат"))
                lv["rooms"] = rooms
                notes.append(f"{li}-р давхрын шатыг 1-р давхрынхтай нэг байрлалд шилжүүллээ")
    # 2) Сул зай: хөрш өрөөнүүдийг сунгаж хаана
    for li, lv in enumerate(p["levels"], start=1):
        gap, _ = _gap_area(lv, W, D)
        if gap > 0.05:
            for _ in range(4):
                changed = False
                for i in sorted(range(len(lv["rooms"])), key=lambda k: lv["rooms"][k]["w"] * lv["rooms"][k]["d"]):
                    if "шат" in _f(lv["rooms"][i]["name"]):
                        continue
                    changed |= _free_extend(lv["rooms"], i, W, D)
                if not changed:
                    break
            new_gap, over = _gap_area(lv, W, D)
            if new_gap < gap - 0.01:
                notes.append(f"{li}-р давхрын {gap:.1f} м² сул зайг хөрш өрөөнүүдэд нэмлээ")
            if new_gap > 0.05:
                left.append(f"{li}-р давхарт {new_gap:.1f} м² өрөөгүй хэсэг үлдлээ")
            if over > 0.05:
                left.append(f"{li}-р давхарт өрөөнүүд {over:.1f} м² давхцсан")
    # 2б) Орох хаалга, шатнаас өрөө бүрд хувийн өрөөгөөр дамжихгүй хүрэх
    public = p.get("purpose") in PUBLIC_PURPOSES
    if p.get("purpose", "house") in ACCESS_PURPOSES or public:
        for li, lv in enumerate(p["levels"], start=1):
            if access and any(hard == 2 or not public for hard, *_ in _level_access(lv, W, D, li == 1)):
                got = _fix_access(lv, W, D, li == 1)
                if got:
                    p["levels"][li - 1] = got[0]
                    notes.append(f"{li}-р давхарт {got[1]} өрөөнүүдийн холболтыг заслаа")
        left += access_problems(p)
        for li, lv in enumerate(p["levels"], start=1):      # гараж машины хаалгатай байна
            for r in lv["rooms"]:
                sides = sorted(_outer_sides(r, W, D), key=lambda t: SIDES.index(t[0]))
                if "гараж" not in _f(r["name"]) or not access or li > 1 or any(
                        o["type"] == "garage" and o["side"] == s and a <= o["pos"] + o["width"] / 2 <= b for o in lv["openings"] for s, a, b in sides):
                    continue
                spot = next(((s, a, b) for s, a, b in sides if b - a >= 3.4), None)
                if not spot:
                    left.append("гаражид машины хаалга багтах гадна хана алга")
                    continue
                s, a, b = spot
                wdt = 5.0 if b - a >= 6.2 else 2.6
                pos = round((a + b - wdt) / 2, 2)
                lv["openings"] = [o for o in lv["openings"] if o["side"] != s or o["pos"] + o["width"] < a or o["pos"] > b]
                lv["openings"].append({"type": "garage", "side": s, "pos": pos, "width": wdt, "height": GARAGE_H})
                notes.append(f"гаражид {wdt:g} м өргөн хаалга нэмлээ")
    # 2в) Цонх хаалгатай давхцвал өөрийн өрөөний сул хана руу шилжүүлнэ, багтахгүй бол авна
    for li, lv in enumerate(p["levels"], start=1):
        for o in [q for q in lv["openings"] if q["type"] == "window"]:
            s, a, b = o["side"], o["pos"], o["pos"] + o["width"]
            busy = [(q["pos"], q["pos"] + q["width"]) for q in lv["openings"] if q is not o and q["side"] == s]
            hard = [(q["pos"], q["pos"] + q["width"]) for q in lv["openings"] if q["side"] == s and q["type"] in DOORS]
            if not any(a < e and b > q for q, e in hard):
                continue
            length = W if s in ("front", "back") else D
            room = next(((x, y) for r in lv["rooms"] for s2, x, y in _outer_sides(r, W, D) if s2 == s and x <= (a + b) / 2 <= y), (0, length))
            free = [(x, y) for x, y in _subtract(max(room[0] + 0.15, 0.6), min(room[1] - 0.15, length - 0.6), [(q - 0.3, e + 0.3) for q, e in busy]) if y - x >= 0.8]
            if free:
                x, y = max(free, key=lambda t: (min(t[1] - t[0], o["width"]), -abs(sum(t) - a - b)))
                wdt = min(o["width"], y - x)
                o["pos"], o["width"] = round(min(max(a, x), y - wdt), 2), round(wdt - 0.004, 2)
                notes.append(f"{li}-р давхрын хаалгатай давхцсан цонхыг холдууллаа")
            else:
                lv["openings"].remove(o)
                notes.append(f"{li}-р давхрын хаалгатай давхцсан цонхыг авлаа")
    # 3) Амьдрах өрөө бүрт цонх
    for li, lv in enumerate(p["levels"], start=1):
        for r in lv["rooms"]:
            if not any(_f(h) in _f(r["name"]) for h in _HABITABLE):
                continue
            sides = [q for q in _outer_sides(r, W, D) if q[0] not in p.get("blind", ())]
            lit = any(o["type"] == "window" and o["side"] == s and o["pos"] < b and o["pos"] + o["width"] > a
                      for o in lv["openings"] for s, a, b in sides)
            if lit:
                continue
            placed = False
            for s, a, b in sorted(sides, key=lambda t: -(t[2] - t[1])):
                length = W if s in ("front", "back") else D
                a2, b2 = max(a, 0.5 + 0.1), min(b, length - 0.6)
                wdt = min(1.5, b2 - a2 - 0.4)
                if wdt < 0.8:
                    continue
                pos = round((a2 + b2) / 2 - wdt / 2, 2)
                busy = [(o["pos"], o["pos"] + o["width"]) for o in lv["openings"] if o["side"] == s]
                if any(pos < e + 0.3 and pos + wdt > q - 0.3 for q, e in busy):
                    continue
                lv["openings"].append({"type": "window", "side": s, "pos": pos, "width": round(wdt, 2)})
                notes.append(f"{li}-р давхрын {r['name']}-д цонх нэмлээ")
                placed = True
                break
            if not placed:
                left.append(f"{li}-р давхрын {r['name']} гадна ханагүй эсвэл цонх багтахгүй")
    # 4) Цонх, хаалгыг булангаас (≥0.6 м) ба дотор хананаас (≥0.15 м) зайтай болгож, өөрийн өрөөний дотор шилжүүлнэ
    for li, lv in enumerate(p["levels"], start=1):
        for o in lv["openings"]:
            s = o["side"]
            length = W if s in ("front", "back") else D
            mid = o["pos"] + o["width"] / 2
            lo, hi = 0.6, length - 0.6
            for r in lv["rooms"]:
                for s2, a, b in _outer_sides(r, W, D):
                    if s2 == s and a <= mid <= b:
                        lo, hi = max(lo, a + (0.15 if a > 0.01 else 0)), min(hi, b - (0.15 if b < length - 0.01 else 0))
            if o["pos"] >= lo - 1e-6 and o["pos"] + o["width"] <= hi + 1e-6:
                continue
            old = dict(o)
            wdt = min(o["width"], max(hi - lo, 0))
            if wdt < ({"door": 0.8, "garage": 2.3}.get(o["type"], 0.6)):
                left.append(f"{li}-р давхрын {SIDE_MN[s]} талын {'хаалга' if o['type'] in DOORS else 'цонх'} булангийн ойролцоо, багтахгүй")
                continue
            pos = min(max(o["pos"], lo), hi - wdt)
            others = [(q["pos"], q["pos"] + q["width"]) for q in lv["openings"] if q is not o and q["side"] == s]
            if any(pos < e + 0.3 and pos + wdt > b0 - 0.3 for b0, e in others):
                left.append(f"{li}-р давхрын {SIDE_MN[s]} талын нүхийг булангаас холдуулах зай алга")
                continue
            o["pos"], o["width"] = round(pos, 2), round(wdt, 2)
            what = "хаалга" if o["type"] in DOORS else "цонх"
            notes.append(f"{li}-р давхрын {SIDE_MN[s]} талын {what}-ыг булан/хананаас холдуулж {old['pos']:.2f}→{o['pos']:.2f} м болголоо"
                         + (f", өргөн {old['width']:.2f}→{o['width']:.2f}" if abs(wdt - old['width']) > 0.005 else ""))
    return normalize(p), notes, left
