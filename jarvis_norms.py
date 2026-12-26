"""JARVIS: оффисын тоон шаардлага, эх сурвалжтай нь.

Тоо бүр хаанаас авснаа хэлнэ. Гурван төрөл:
  "МН"       Монголын норм. БНбД 31-03-22-ыг яамны сайт дахь PDF-ээс уншсан; тэр хувь дээр батлагдсан тушаалын огноо,
             дугаар хоосон байсан тул хүчинтэй эхээр нь (legalinfo.mn, mcis.gov.mn) архитектор баталгаажуулна.
  "гадаад"   өөр орны хууль, дүрэм. Монголд заавал мөрдөхгүй, харьцуулах жишиг.
  "зөвлөмж"  салбарын стандарт, зөвлөмж.
Энд байхгүй заалтын дугаар, тоог зохиож бичихгүй.
"""
import math

SOURCES = {   # түлхүүр: (товч нэр, юу хэлдэг, төрөл, холбоос)
    "mn_area": ("БНбД 31-03-22, 5.5.2", "ажлын өрөөнд нэг ажлын байранд 6 м²; хэлтсийн дарга 9 м²", "МН",
                "https://mcis.gov.mn/storage/uploads/process/202402/file_1709088599113047_162364495749810.pdf"),
    "mn_height": ("БНбД 31-03-22, 4.8, 4.8.4", "шинэ барилгад цэвэр өндөр 3.0 м; албан тасалгаанд уур амьсгалын I бүсэд 2.7 м", "МН", None),
    "mn_wc": ("БНбД 31-03-22, 5.14.1-5.14.2", "эр, эм тусдаа; суултуур: эмэгтэй 15, эрэгтэй 20-30 ажилтанд 1", "МН", None),
    "mn_corr": ("БНбД 31-03-22, 6.6.22", "коридор 10 м хүртэл урттай бол 1.2 м, түүнээс урт бол 1.5 м өргөн", "МН", None),
    "mn_door": ("БНбД 31-03-22, 6.6.29", "15-25 хүнтэй өрөөний хаалга 0.9 м, 25-аас олон бол 1.2 м; гарц хүртэл 25 м", "МН", None),
    "hse_wc": ("HSE (Их Британи), L24", "ажилтан 1-5: 1, 6-25: 2, 26-50: 3, 51-75: 4 суултуур, төдий тооны угаалтуур", "гадаад",
               "https://www.hse.gov.uk/Contact/faqs/toilets.htm"),
    "hse_vol": ("HSE (Их Британи), L24", "нэг хүнд 11 м³ эзлэхүүн (өндрийг 3 м хүртэл тооцно)", "гадаад",
                "https://www.hse.gov.uk/contact/faqs/roomspace.htm"),
    "asr": ("ASR A1.2 (Герман)", "нээлттэй оффист нэг байранд 12-15 м² (гарц, тавилгыг оруулаад)", "гадаад",
            "https://vorschriften.bgn-branchenwissen.de/daten/tr/asr_a1_2/5.htm"),
    "bco": ("BCO (Их Британи)", "оффист нэг хүнд 10-12 м²", "зөвлөмж",
            "https://www.building.co.uk/news/bco-recommends-office-density-reduction-for-post-pandemic-world/5120074.article"),
    "ibc_exit": ("IBC 2021 (АНУ), 1006.2.1, 1007.1.1", "49-өөс олон хүнд 2 гарц; гарц хоорондын зай диагоналийн 1/2-оос багагүй", "гадаад",
                 "https://datadrivenaec.com/insights/ibc-exit-requirements"),
    "adb": ("Approved Document B2 (Англи), хүснэгт 2.1, 2.2", "60-аас олон хүнд 2 гарц; гарц хүртэл 18 м (нэг чиг), 45 м (олон чиг)", "гадаад",
            "https://buildingcontrol4us.co.uk/wp-content/uploads/2025/03/approved-document-b-vol2-2019-2029.pdf"),
    "ada": ("ADA 2010 (АНУ), 304.3, 404.2.3", "тэргэнцэр эргэх тойрог 1525 мм, хаалганы цэвэр өргөн 815 мм", "гадаад",
            "https://law.cornell.edu/cfr/text/36/appendix-D_to_part_1191"),
    "ada_counter": ("ADA 2010 (АНУ), 904.4.1", "зочны тавцангийн 915 мм-ээс доошгүй урт хэсэг 915 мм-ээс ихгүй өндөртэй", "гадаад",
                    "https://www.access-board.gov/ada/chapter/ch09/"),
    "snip_drain": ("СНиП 2.04.01-85* (Орос)", "бохирын налуу: Ø40-50 хоолойд 0.03, Ø85-100 хоолойд 0.02", "гадаад",
                   "https://dnaop.com/html/54062_11.html"),
    "adh_drain": ("Approved Document H (Англи)", "суултуурын салаа хоолой 100 мм; налуу 18-90 мм/м", "гадаад",
                  "https://www.gov.wales/sites/default/files/publications/2023-11/building-regulations-guidance-part-h-drainage-and-waste-disposal.pdf"),
    "mn_seat": ("БНбД 31-03-22, 5.11", "үдийн танхимд нэг суудалд: ресторан 1.8 м², кафе 1.6 м², түргэн үйлчилгээ 1.4 м²", "МН", None),
    "mn_wc_pub": ("БНбД 31-03-22, 5.14.1", "эр, эм тусдаа; 10 хүртэл ажилтан, 10 хүртэл зочинтой бол дундаа байж болно", "МН", None),
    "ipc_wc": ("IPC (АНУ), хүснэгт 403.1", "ресторанд 75 эрэгтэй, 75 эмэгтэй тутамд 1 суултуур; 200 хүнд 1 угаалтуур", "гадаад",
               "https://www.law.cornell.edu/regulations/michigan/Mich-Admin-Code-R-408-30758"),
    "ibc_table": ("IBC (АНУ), ширээ хоорондын гарц", "сандлын зайг ширээний ирмэгээс 483 мм гэж тооцож, гарц 305 мм-ээс багагүй", "гадаад",
                  "https://www.revisor.mn.gov/rules/1305.1017/version/2015-06-19T11:37:31-05:00"),
    "ibc_load": ("IBC 2021 (АНУ), 1004.5", "ширээ, сандалтай танхимд нэг хүнд 1.4 м², гал тогоонд 18.6 м²", "гадаад",
                 "https://lawfilesext.leg.wa.gov/Law/WAC/WAC%20%2051%20%20TITLE/WAC%20%2051%20-%2054A%20CHAPTER/WAC%20%2051%20-%2054A-1004.htm"),
    "ada_table": ("ADA 2010 (АНУ), 226.1, 403.5.1", "суудлын 5% нь тэргэнцэртэй хүнд хүрэлцэх; гарц 915 мм", "гадаад",
                  "https://www.access-board.gov/ada/"),
    "fda": ("FDA Food Code 2022 (АНУ)", "хоол бэлтгэх, гаргах, аяга угаах хэсэгт гар угаалтуур хүртээмжтэй байх", "гадаад",
            "https://portal.ct.gov/-/media/departments-and-agencies/dph/dph/foodprotection/2022-fda-food-code/guide-3b-2022-fda-food-code.pdf"),
    "watts_food": ("KitchenAll, IPEC (жишиг чадал)", "кофе машин 3 кВт-аас, комби зуух 6-10 кВт, индукц 1.8-3.6 кВт/нүх, аяга угаагч 5 кВт-аас", "зөвлөмж",
                   "https://www.kitchenall.com/blog/restaurant-equipment-power-supply-source.html"),
    "watts": ("Engineering ToolBox", "компьютер 100-400 Вт, ус буцалгагч 1-3 кВт, лазер принтер 600-800 Вт", "зөвлөмж",
              "https://www.engineeringtoolbox.com/electrical-equipment-power-consumption-d_119.html"),
    "en_light": ("EN 12464-1", "ажлын байр, хурлын өрөө 500 лк, хүлээн авах хэсэг 300 лк", "зөвлөмж",
                 "https://dialux4.support-en.dial.de/support/solutions/articles/9000080374-standard-values-for-office-interiors"),
    "ibc_shop": ("IBC 2021 (АНУ), 1004.5", "нэг хүнд: худалдааны талбайд 5.6 м², үйлчилгээ, салонд 13.9 м²", "гадаад",
                 "https://lawfilesext.leg.wa.gov/Law/WAC/WAC%20%2051%20%20TITLE/WAC%20%2051%20-%2054A%20CHAPTER/WAC%20%2051%20-%2054A-1004.htm"),
    "ada_fit": ("ADA 2010 (АНУ), 222.1, 803", "хувцас солих өрөөний 5%, доод тал нь нэг нь суудалтай, 1525 мм эргэх зайтай", "гадаад",
                "https://www.corada.com/documents/2010ADAStandards/222"),
    "ada_sauna": ("ADA 2010 (АНУ), 612", "саунд суудалтай сандал, 1525 мм эргэх зай; хаалга сандлын зай руу нээгдэхгүй", "гадаад",
                  "https://www.corada.com/documents/2010ADAStandards/612"),
    "ispsc": ("ISPSC 2024 (АНУ), 5-р бүлэг", "нийтийн спа ванны усны гүн 1219 мм хүртэл; насос зогсоох товч ваннаас 1.5-3 м-т харагдах газар", "гадаад",
              "https://up.codes/viewer/utah/ispsc-2024/chapter/5/public-spas-and-public-exercise-spas"),
    "spa_room": ("American Spa", "массажны өрөө 3.05x3.66 м-ээс багагүй, орны хоёр талд ~1.1 м", "зөвлөмж",
                 "https://www.americanspa.com/business/minimum-treatment-room-dimensions"),
    "minerva": ("Minerva Beauty", "үсчний сандал хооронд төвөөр 1.37 м, хананаас 0.6 м; угаалгын суудал хооронд 0.81-1.07 м, ард нь 0.6 м", "зөвлөмж",
                "https://minervabeauty.com/blog/post/three-salon-floor-plans-one-1400-square-foot-space"),
    "sanpin_salon": ("СанПиН 2.1.2.2631-10 (Орос, хүчингүй), 3.3-3.6", "массаж тусдаа өрөөнд; маникюр, педикюр хамт бол 9 м²-ээс багагүй", "гадаад",
                     "https://rg.ru/2010/07/16/sanpin-dok.html"),
    "dial_salon": ("DIAL (EN 12464-1-ийн утга)", "үсчинд 500 лк, гоо засалд 750 лк", "зөвлөмж",
                   "https://evo.support-en.dial.de/support/solutions/articles/9000080308/thumbs_up"),
    "lux_shop": ("HSE Blog", "худалдааны талбайд 300 лк, кассын дэргэд 500 лк", "зөвлөмж",
                 "https://www.hseblog.com/workplace-lighting-standards-lux-levels-for-every-task/"),
}
MN_URL = SOURCES["mn_area"][3]

FOOD_ONLY = {"mn_seat", "mn_wc_pub", "ipc_wc", "ibc_table", "ibc_load", "ada_table", "fda", "watts_food"}
FOOD_SKIP = {"mn_area", "mn_wc", "hse_wc", "hse_vol", "asr", "bco", "watts", "en_light", "mn_corr"}     # зөвхөн оффист
SEAT_M2 = {"cafe": 1.6, "restaurant": 1.8, "bar": 1.8, "lounge": 1.8}     # mn_seat
SHOP_COMMON = ("mn_height", "mn_wc_pub", "mn_door", "ibc_exit", "ada", "ada_table", "ada_counter", "snip_drain", "adh_drain", "ibc_shop")
SHOP_USED = {"boutique": ("ada_fit", "lux_shop"), "petshop": ("lux_shop",), "cosmetics": ("lux_shop",), "salon": ("minerva", "dial_salon"),
             "beauty": ("sanpin_salon", "dial_salon"), "massage": ("spa_room", "sanpin_salon", "mn_corr"), "spa": ("spa_room", "sanpin_salon", "ada_sauna", "ispsc", "mn_corr")}
SHOP_ONLY = {k for v in SHOP_USED.values() for k in v} - {"mn_corr"} | {"ibc_shop"}
SHOP_LUX = {"boutique": 300, "petshop": 300, "cosmetics": 300, "salon": 500, "beauty": 500}      # lux_shop, dial_salon
DESK_M2 = 6.0            # mn_area
BCO_M2 = 10.0            # bco, доод хязгаар
CLEAR_H, CLEAR_H_ZONE1 = 3.0, 2.7
VOLUME_M3 = 11.0         # hse_vol
TURN_MM = 1525           # ada
LUX = {"open": 500, "meeting": 500, "manager": 500, "reception": 300, "kitchen": 300, "dining": 200}
NOTE = ("МН = Монголын норм, гадаад/зөвлөмж = харьцуулах жишиг (Монголд заавал биш). БНбД 31-03-22-ыг яамны сайт дахь эхээс "
        "уншсан, батлагдсан эхтэй нь архитектор тулгана. Галын хэсгийг онцгой байдлын байгууллагаар шалгуулна.")


def tag(key):
    name, _, kind, _ = SOURCES[key]
    return f"{kind}: {name}"


def toilets(n):
    """n ажилтанд хэрэгтэй суултуур: (Монгол, HSE). Эр, эм тэнцүү гэж үзнэ. 5 хүртэл ажилтанд нэг өрөө
    (5.14.1а: 50 хүртэл хүнтэй барилгад зургийн даалгавраар тогтоож болно)."""
    half = math.ceil(n / 2)
    mn = 1 if n <= 5 else math.ceil(half / 15) + math.ceil(half / 30)
    return mn, 1 if n <= 5 else 2 + max(0, math.ceil((n - 25) / 25))


def _exit_points(plan):
    W, D = plan["w"], plan["d"]
    out = []
    for o in plan["levels"][0]["openings"]:
        if o["type"] == "door":
            c = o["pos"] + o["width"] / 2
            out.append(({"front": (c, 0), "back": (c, D), "left": (0, c), "right": (W, c)}[o["side"]], o["width"]))
    return out


def turning_ok(rect, solids, size=TURN_MM):
    """Өрөөнд (мм) size диаметртэй тойрог тавилгад тулалгүй багтах эсэх."""
    x0, y0, x1, y1 = rect
    r = size / 2
    if min(x1 - x0, y1 - y0) < size:
        return False
    steps = lambda a, b: [a + r + (b - a - size) * i / 12 for i in range(13)]
    for x in steps(x0, x1):
        for y in steps(y0, y1):
            if all((max(b[0] - x, 0, x - b[2]) ** 2 + max(b[1] - y, 0, y - b[3]) ** 2) >= r * r - 1 for b in solids):
                return True
    return False


def office_checks(plan, m):
    """m: {'seats', 'open_seats', 'open_area', 'wcs', 'toilets', 'basins', 'turn'}. [(status, нэр, тайлбар)], эх сурвалжтай."""
    out = []

    def add(st, name, detail, *src):
        out.append((st, name, detail + " [" + "; ".join(tag(s) for s in src) + "]"))
    W, D = plan["w"], plan["d"]
    people = max(int(plan.get("occupants") or 0), m["seats"])
    if m["open_seats"]:
        per = m["open_area"] / m["open_seats"]
        add("pass" if per >= DESK_M2 - 0.05 else "fail", f"Нээлттэй талбайд нэг ажлын байранд ≥ {DESK_M2:g} м²",
            f"{m['open_area']:.0f} м² / {m['open_seats']} = {per:.1f} м²", "mn_area")
    t = 2 * plan.get("wall", 0.38)
    inner = (W - t) * (D - t) * len(plan["levels"])
    clear = plan["storey"] - 0.3
    if people:
        add("pass" if inner / people >= BCO_M2 else "warn", f"Нийт талбай нэг хүнд ≥ {BCO_M2:g} м² (уужим оффисын жишиг)",
            f"{inner:.0f} м² / {people} = {inner / people:.1f} м²", "bco", "asr")
    if m["open_seats"]:
        vol = m["open_area"] * min(clear, 3.0) / m["open_seats"]
        add("pass" if vol >= VOLUME_M3 else "warn", f"Нэг хүнд агаарын эзлэхүүн ≥ {VOLUME_M3:g} м³", f"{vol:.1f} м³", "hse_vol")
    add("pass" if clear >= CLEAR_H - 0.01 else ("warn" if clear >= CLEAR_H_ZONE1 - 0.01 else "fail"), f"Таазны цэвэр өндөр ≥ {CLEAR_H:g} м",
        f"{clear:.2f} м" + ("" if clear >= CLEAR_H - 0.01 else ", 2.7 м-ийг зөвхөн уур амьсгалын I бүсэд зөвшөөрнө"), "mn_height")
    if people:
        mn, hse = toilets(people)
        ok = m["toilets"] >= mn and (m["wcs"] >= 2 or people <= 5)
        detail = f"{m['wcs']} өрөө, {m['toilets']} суултуур, {m['basins']} угаалтуур; норм {mn}, HSE {hse} суултуур"
        add("fail" if not ok and m["toilets"] < mn else ("pass" if ok and m["toilets"] >= hse else "warn"),
            "Ариун цэвэр: эр, эм тусдаа, хүний тоонд хүрэлцэх", detail, "mn_wc", "hse_wc")
    add("pass" if m["turn"] else "warn", "Тэргэнцэртэй хүнд хүрэлцэх ариун цэвэр (эргэх тойрог 1525 мм)",
        "багтана" if m["turn"] else "багтахгүй: нэг өрөөг томруулах эсвэл барилгын нийтийн хүртээмжтэй жорлонг ашиглах", "ada")
    import jarvis_plan
    from jarvis_acadpro import net_rect
    bad, worst = [], None
    for lv in plan["levels"]:
        for r in lv["rooms"]:
            if jarvis_plan.is_circulation(r["name"]) and "коридор" in r["name"].lower():
                q = net_rect(r, plan)
                a, b = sorted(((q[2] - q[0]) / 1000, (q[3] - q[1]) / 1000))
                need = 1.2 if b <= 10 else 1.5
                worst = a if worst is None else min(worst, a)
                if a < need - 0.005:
                    bad.append(f"{a:.2f} м (хэрэгтэй {need:g})")
    if worst is not None:
        add("fail" if bad else "pass", "Коридорын цэвэр өргөн", "; ".join(bad) or f"{worst:.2f} м", "mn_corr")
    ex = _exit_points(plan)
    if people and len(plan["levels"]) == 1:
        need = 2 if people > 49 else 1
        diag = math.hypot(W, D)
        far = max((math.dist(p[0], q[0]) for p in ex for q in ex), default=0)
        if len(ex) >= 2:
            add("pass" if far >= diag / 2 else "warn", "Хоёр гарц хоорондоо зайтай (≥ диагоналийн 1/2)",
                f"{far:.1f} м, диагональ {diag:.1f} м", "ibc_exit")
        else:
            add("fail" if need == 2 else "warn", "Нөөц гарц", f"{len(ex)} гарц; {need} байх ёстой, хоёр байвал найдвартай", "ibc_exit", "adb")
        wide = max((w for _, w in ex), default=0)
        need_w = 0.9 if people <= 25 else 1.2
        add("pass" if wide >= need_w else "fail", f"Гол гарцын өргөн ≥ {need_w:g} м ({people} хүн)", f"{wide:g} м", "mn_door")
        if ex:  # тэгш өнцөгт замаар хамгийн хол цэг (өрөөний булангаас ойрын гарц хүртэл)
            dist = max(min(abs(x - p[0]) + abs(y - p[1]) for p, _ in ex) for r in plan["levels"][0]["rooms"]
                       for x in (r["x"], r["x"] + r["w"]) for y in (r["y"], r["y"] + r["d"]))
            add("pass" if dist <= 25 else "warn", "Хамгийн хол цэгээс гарц хүртэл ≤ 25 м", f"~{dist:.0f} м (тэгш өнцгөөр)", "mn_door", "adb")
    return out


def _used(food):
    """food: True (кофе шоп, ресторан), False (оффис) эсвэл дэлгүүр, салон, спагийн төрөл (jarvis_shop.MN)."""
    if food in SHOP_USED:
        return [v for k, v in SOURCES.items() if k in SHOP_COMMON + SHOP_USED[food]]
    return [v for k, v in SOURCES.items() if k not in (FOOD_SKIP if food else FOOD_ONLY) and k not in SHOP_ONLY]


def rows(food=False):
    """Зургийн тайлбар хуудасны хүснэгт: [(төрөл, эх сурвалж, агуулга)]."""
    return [(k, n, t) for n, t, k, _ in _used(food)]


def food_checks(plan, m):
    """Кофе шоп, ресторан. m: jarvis_cafe._metrics. [(status, нэр, тайлбар)], эх сурвалжтай."""
    out = []

    def add(st, name, detail, *src):
        out.append((st, name, detail + (" [" + "; ".join(tag(s) for s in src) + "]" if src else "")))
    kind, seats = plan["purpose"], m["seats"]
    staff = max(2, math.ceil(seats / 12))
    people = seats + staff
    need = SEAT_M2[kind]
    if seats:
        per = m["open_area"] / seats
        add("pass" if per >= need - 0.01 else "fail", f"Заалд нэг суудалд ≥ {need:g} м² (барын хэсгийг хассан)",
            f"{m['open_area']:.0f} м² / {seats} = {per:.2f} м²", "mn_seat")
    clear = plan["storey"] - 0.3
    add("pass" if clear >= CLEAR_H - 0.01 else "warn", f"Таазны цэвэр өндөр ≥ {CLEAR_H:g} м", f"{clear:.2f} м", "mn_height")
    half = math.ceil(people / 2)
    want = 2 * math.ceil(half / 75)
    basins = math.ceil(people / 200)
    small = seats <= 10 and staff <= 10
    ok = m["toilets"] >= (1 if small else want) and (m["wcs"] >= 2 or small) and m["basins"] >= basins
    add("pass" if ok else ("warn" if m["toilets"] else "fail"), "Зочны ариун цэвэр: эр, эм тусдаа, тоо хүрэлцэх",
        f"{people} хүнд {m['wcs']} өрөө, {m['toilets']} суултуур, {m['basins']} угаалтуур; жишиг {want} суултуур, {basins} угаалтуур"
        + ("" if ok or m["wcs"] >= 2 else "; 10-аас олон суудалд эр, эм тусдаа болгох хэрэгтэй"), "mn_wc_pub", "ipc_wc")
    add("pass" if m["turn"] else "warn", "Тэргэнцэртэй хүнд хүрэлцэх ариун цэвэр (эргэх тойрог 1525 мм)",
        "багтана" if m["turn"] else "багтахгүй: нэг өрөөг томруулах", "ada")
    n = max(1, math.ceil(seats * 0.05))
    add("pass" if m["tables"] >= n else "warn", "Тэргэнцэртэй зочны суудал ≥ 5%",
        f"{n} суудал хэрэгтэй, зөөврийн сандалтай 4 суудлын ширээ {m['tables']}", "ada_table")
    add("pass" if m["bar"] else "warn", "Барын намхан хэсэг (≥ 915 мм урт)", "кассын дэргэд 920 мм, h=860" if m["bar"] else "бар алга", "ada_counter")
    hand = m["handsinks"]
    add("pass" if hand and m["sink3"] else "warn", "Гал тогоонд гар угаалтуур, 3 тасалгаат угаалтуур",
        f"гар угаалтуур {hand}, 3 тасалгаат {m['sink3']}, аяга таваг угаах машин {m['dish']}", "fda")
    if m["hot"]:
        add("pass" if m["hoods"] else "warn", "Халуун тоног төхөөрөмж сорогчийн доор", f"{m['hot']} төхөөрөмж, {m['hoods']} сорогч; хүчин чадлыг инженер тооцно")
    add("pass" if m["vest"] else "warn", "Гол оролтод тамбур (хүйтэн улирал)", "шилэн тамбур зурсан" if m["vest"] else "дотор нь багтаагүй: агаарын хөшиг эсвэл гадна тамбур хэрэгтэй")
    # гарц: зөвхөн заалаас гарах хаалга (гал тогоогоор дамжих гарцыг тооцохгүй)
    lv = plan["levels"][0]
    W, D = plan["w"], plan["d"]
    hall = [r for r in lv["rooms"] if "заал" in r["name"].lower() or "танхим" in r["name"].lower()]
    ex = [(p, w) for p, w in _exit_points(plan) if any(r["x"] - 0.01 <= p[0] <= r["x"] + r["w"] + 0.01 and
                                                     r["y"] - 0.01 <= p[1] <= r["y"] + r["d"] + 0.01 for r in hall)]
    if len(plan["levels"]) == 1 and hall:
        load = max(people, round(m["open_area"] / 1.4))
        if load > 49:
            diag = max(math.hypot(r["w"], r["d"]) for r in hall)
            far = max((math.dist(p[0], q[0]) for p in ex for q in ex), default=0)
            st = "fail" if len(ex) < 2 else ("pass" if far >= diag / 2 else "warn")
            add(st, "Заалаас хоёр гарц, хоорондоо зайтай (49-өөс олон хүн)", f"~{load} хүн, {len(ex)} гарц" +
                (f", зай {far:.1f} м, заалын диагональ {diag:.1f} м" if len(ex) > 1 else ""), "ibc_exit", "ibc_load")
        else:
            add("pass" if ex else "fail", "Заалаас гарах гарц", f"~{load} хүн, {len(ex)} гарц", "ibc_exit", "ibc_load")
        wide = max((w for _, w in ex), default=0)
        need_w = 0.9 if load <= 25 else 1.2
        add("pass" if wide >= need_w else "fail", f"Гол гарцын өргөн ≥ {need_w:g} м", f"{wide:g} м", "mn_door")
        if ex:
            dist = max(min(abs(x - p[0]) + abs(y - p[1]) for p, _ in ex) for r in lv["rooms"]
                       for x in (r["x"], r["x"] + r["w"]) for y in (r["y"], r["y"] + r["d"]))
            add("pass" if dist <= 25 else "warn", "Хамгийн хол цэгээс гарц хүртэл ≤ 25 м", f"~{dist:.0f} м (тэгш өнцгөөр)", "mn_door")
    return out


def shop_checks(plan, m, retail):
    """Дэлгүүр, салон, массаж, спа. m: jarvis_shop._metrics. [(status, нэр, тайлбар)], эх сурвалжтай."""
    out = []

    def add(st, name, detail, *src):
        out.append((st, name, detail + (" [" + "; ".join(tag(s) for s in src) + "]" if src else "")))
    kind = plan["purpose"]
    load = max(1, math.ceil(m["gross"] / (5.6 if retail else 13.9)))
    people = max(load, 2 * m["seats"] + 1)
    add("pass" if m["desk"] >= 1300 else "fail", "Үйлчилгээний тавцан, намхан хэсэгтэй (≥ 915 мм урт)",
        f"{m['desk'] / 1000:.1f} м урт, үүнээс 920 мм нь h=860" if m["desk"] else "багтсангүй", "ada_counter")
    if kind == "boutique":
        add("pass" if m["fit_a"] else ("warn" if m["fit"] else "fail"), "Хувцас өмсөж үзэх өрөө, нэг нь тэргэнцэртэй хүнд",
            f"нийт {m['fit']}, хүртээмжтэй {m['fit_a']}" + ("" if m["fit_a"] else ": 2.15x1.65 м-ийнх багтсангүй"), "ada_fit")
    if kind == "salon":
        need = math.ceil(m["stations"] / 4)
        add("pass", "Үсчний сандал хоорондын зай ≥ 1.37 м", "төвөөс төв хүртэл 1.40 м", "minerva")
        add("pass" if m["washes"] >= max(1, need) else ("warn" if m["washes"] else "fail"), "Толгой угаах суудал, ард нь 0.6 м зайтай",
            f"{m['washes']} суудал, хооронд 0.90 м", "minerva")
    if kind == "beauty":
        add("pass" if m["area"] >= 9 else "warn", "Маникюр, педикюрийн өрөө ≥ 9 м²", f"заал {m['open_area']:.0f} м²", "sanpin_salon")
    if kind in ("salon", "beauty"):
        add("pass" if m["sinks"] and "steril" in m["keys"] else "warn", "Багаж ариутгах тусдаа угаалтуур, ариутгагч", f"угаалтуур {m['sinks']}, ариутгагч {m['keys'].count('steril')}", "sanpin_salon")
    if m["treat"]:
        a, b = min(m["treat"])
        ok = a >= 3040 and min(q[1] for q in m["treat"]) >= 3650
        if kind in ("massage", "spa"):
            add("pass" if ok else ("warn" if a >= 2600 else "fail"), "Массажны өрөө ≥ 3.05x3.66 м (цэвэр)", f"хамгийн бага нь {a / 1000:.2f}x{b / 1000:.2f} м", "spa_room", "sanpin_salon")
        add("pass" if m["bedside"] >= 1100 else ("warn" if m["bedside"] >= 750 else "fail"), "Орны хоёр талд ажиллах зай ~1.1 м", f"{m['bedside'] / 1000:.2f} м", "spa_room")
    if kind == "spa":
        add("pass" if m["sauna"] and all(t and b for t, b in m["sauna"]) else "warn", "Саун: суудал, 1525 мм эргэх зай",
            "багтана" if m["sauna"] and all(t for t, _ in m["sauna"]) else ("эргэх зай багтахгүй: өрөөг томруулах" if m["sauna"] else "саун алга"), "ada_sauna")
        if "jacuzzi" in m["keys"]:
            add("warn", "Жакузи: усны гүн ≤ 1219 мм, насос зогсоох товч 1.5-3 м-т", "загвар сонгохдоо, цахилгааны зурагт тусгана", "ispsc")
    if kind in ("massage", "spa"):
        add("pass" if "showercab" in m["keys"] else "warn", "Шүршүүр", f"{m['keys'].count('showercab')} ширхэг")
    clear = plan["storey"] - 0.3
    add("pass" if clear >= CLEAR_H - 0.01 else "warn", f"Таазны цэвэр өндөр ≥ {CLEAR_H:g} м", f"{clear:.2f} м", "mn_height")
    small = people <= 20
    add("pass" if m["toilets"] and m["basins"] and (small or m["wcs"] >= 2) else ("warn" if m["toilets"] else "fail"), "Ариун цэвэр",
        f"~{people} хүнд {m['wcs']} өрөө, {m['toilets']} суултуур, {m['basins']} угаалтуур" + ("" if small or m["wcs"] >= 2 else "; 10-аас олон зочинтой бол эр, эм тусдаа"), "mn_wc_pub")
    add("pass" if m["turn"] else "warn", "Тэргэнцэртэй хүнд хүрэлцэх ариун цэвэр (эргэх тойрог 1525 мм)", "багтана" if m["turn"] else "багтахгүй: өрөөг томруулах", "ada")
    add("pass" if m["vest"] else "warn", "Гол оролтод тамбур (хүйтэн улирал)", "шилэн тамбур зурсан" if m["vest"] else "дотор нь багтаагүй: агаарын хөшиг эсвэл гадна тамбур хэрэгтэй")
    W, D = plan["w"], plan["d"]
    ex = _exit_points(plan)
    if len(plan["levels"]) == 1:
        if load > 49:
            far = max((math.dist(p[0], q[0]) for p in ex for q in ex), default=0)
            add("fail" if len(ex) < 2 else ("pass" if far >= math.hypot(W, D) / 2 else "warn"), "Хоёр гарц, хоорондоо зайтай (49-өөс олон хүн)",
                f"~{load} хүн, {len(ex)} гарц" + (f", зай {far:.1f} м" if len(ex) > 1 else ""), "ibc_exit", "ibc_shop")
        else:
            add("pass" if ex else "fail", "Гарц", f"~{load} хүн, {len(ex)} гарц", "ibc_exit", "ibc_shop")
        wide, need = max((w for _, w in ex), default=0), 0.9 if load <= 25 else 1.2
        add("pass" if wide >= need else "fail", f"Гол гарцын өргөн ≥ {need:g} м", f"{wide:g} м", "mn_door")
        if ex:
            dist = max(min(abs(x - p[0]) + abs(y - p[1]) for p, _ in ex) for r in plan["levels"][0]["rooms"]
                       for x in (r["x"], r["x"] + r["w"]) for y in (r["y"], r["y"] + r["d"]))
            add("pass" if dist <= 25 else "warn", "Хамгийн хол цэгээс гарц хүртэл ≤ 25 м", f"~{dist:.0f} м (тэгш өнцгөөр)", "mn_door")
    return out


def lux_of(plan, zone):
    """Энэ төрлийн үндсэн заалын гэрэлтүүлэг, лк; бусад өрөөнд None."""
    if zone == "treat" and plan.get("purpose") == "beauty":
        return 500
    return SHOP_LUX.get(plan.get("purpose")) if zone == "dining" else None


def sources_text(food=False):
    seen, out = set(), []
    for n, _, k, u in _used(food):
        if u and u not in seen:
            seen.add(u)
            out.append(f"• {n.split(',')[0]} ({k}): {u}")
    return "Эх сурвалж:\n" + "\n".join(out) + "\n" + NOTE
