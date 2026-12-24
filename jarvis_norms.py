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
    "watts": ("Engineering ToolBox", "компьютер 100-400 Вт, ус буцалгагч 1-3 кВт, лазер принтер 600-800 Вт", "зөвлөмж",
              "https://www.engineeringtoolbox.com/electrical-equipment-power-consumption-d_119.html"),
    "en_light": ("EN 12464-1", "ажлын байр, хурлын өрөө 500 лк, хүлээн авах хэсэг 300 лк", "зөвлөмж",
                 "https://dialux4.support-en.dial.de/support/solutions/articles/9000080374-standard-values-for-office-interiors"),
}
MN_URL = SOURCES["mn_area"][3]

DESK_M2 = 6.0            # mn_area
BCO_M2 = 10.0            # bco, доод хязгаар
CLEAR_H, CLEAR_H_ZONE1 = 3.0, 2.7
VOLUME_M3 = 11.0         # hse_vol
TURN_MM = 1525           # ada
LUX = {"open": 500, "meeting": 500, "manager": 500, "reception": 300, "kitchen": 300}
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


def rows():
    """Зургийн тайлбар хуудасны хүснэгт: [(төрөл, эх сурвалж, агуулга)]."""
    return [(k, n, t) for n, t, k, _ in SOURCES.values()]


def sources_text():
    seen, out = set(), []
    for n, _, k, u in SOURCES.values():
        if u and u not in seen:
            seen.add(u)
            out.append(f"• {n.split(',')[0]} ({k}): {u}")
    return "Эх сурвалж:\n" + "\n".join(out) + "\n" + NOTE
