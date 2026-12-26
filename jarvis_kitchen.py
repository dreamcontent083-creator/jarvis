"""JARVIS: айлын гал тогооны хэсэгчлэл. Ханын дэлгээс (jarvis_elev), рендер (jarvis_render3d → Blender) хоёр эндээс яг ижил шүүгээ,
зуух, сорогч, тавиурыг авна. Хэмжээ мм; u: тавилгын зурагчийн чиглэлээр (угаалтуур 0.3L, плита 0.72L нь план, ус, цахилгаантай ижил).
"""
import hashlib

BASE_H, WALL_Z, WALL_TOP, HOOD_Z = 880, 1450, 2150, 1560      # тавцан, дээд шүүгээний доод ба дээд ирмэг, сорогчны биеийн дээд
TALL_L = 3300                                                 # үүнээс урт тавцанд 600-гийн өндөр шүүгээ (зуух эсвэл шилэн) багтана


def island_top(D):
    """Аралын чулуун тавцангийн гүн. D: тавилгын хүрээний гүн, 1300 бол ард нь 400 мм барын сандлын зай."""
    return min(D, 900)


def seed(plan):
    """Байшин бүрт тогтмол, өөр байшинд өөр тоо: ижил план дахин зурахад ижил гал тогоо гарна."""
    text = f"{plan.get('w')}x{plan.get('d')}" + "|".join(f"{r['name']}{r['w']:.1f}{r['d']:.1f}" for lv in plan.get("levels") or [] for r in lv["rooms"])
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16)


def top_z(ceil):
    """Дээд шүүгээний хамгийн дээд ирмэг: нам таазанд тулна, өндөр таазанд 2.5 м-т зогсоно."""
    return ceil if ceil <= 2800 else 2500


def _split(a, b, size=600):
    n = max(1, round((b - a) / size))
    return [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]


def layout(L, windows=(), ceil=2700, seed=0):
    """{'tall': [(u0, u1, 'oven'|'glass')], 'base': [(u0, u1, 'sink'|'oven'|'drawers'|'door')], 'wall': [(u0, u1, z0, z1, 'door'|'niche'|'glass'|'hood')], 'hob': (u0, u1)|None, 'top': z}"""
    hit = lambda a, b: any(p < b - 1 and q > a + 1 for p, q in windows)
    sink, hob, top = L * 0.3, L * 0.72 if L >= 1800 else None, top_z(ceil)
    out = {"tall": [], "base": [], "wall": [], "hob": (hob - 300, hob + 300) if hob else None, "top": top}
    s0 = 0.0
    if L >= TALL_L and not hit(0, 600):
        out["tall"].append((0.0, 600.0, "glass" if seed % 3 == 0 else "oven"))
        s0 = 600.0
    cells = [[max(s0, sink - 400), min(L, sink + 400), "sink"]]
    if hob:
        cells[0][1] = min(cells[0][1], hob - 300)
        cells.append([hob - 300, hob + 300, "drawers" if any(k == "oven" for *_, k in out["tall"]) else "oven"])
    if cells[0][0] - s0 < 250:                          # нарийн завсрыг угаалтуурын шүүгээнд нийлүүлнэ
        cells[0][0] = s0
    if L - cells[-1][1] < 250:
        cells[-1][1] = L
    if hob and cells[1][0] - cells[0][1] < 250:
        cells[0][1] = cells[1][0]
    at = s0
    for a, b, kind in cells + [[L, L, None]]:
        if a - at > 1:
            out["base"] += [(p, q, "door" if at == s0 and kind == "sink" else "drawers") for p, q in _split(at, a, 700)]
        if kind:
            out["base"].append((a, b, kind))
        at = b
    row = []
    for a, b in ([(s0, hob - 300), (hob - 300, hob + 300), (hob + 300, L)] if hob else [(s0, L)]):
        if b - a < 1:
            continue
        hood = hob and abs(a - hob + 300) < 1
        for p, q in [(a, b)] if hood else _split(a, b):
            if not hit(p, q):
                row.append([p, q, "hood" if hood else "door"])
    doors = [r for r in row if r[2] == "door"]
    if len(doors) == 1:
        doors[0][2] = "glass"
    if len(doors) >= 2:                                 # нэг гэрэлтэй задгай тавиур; урт тавцанд нэг шилэн хаалга
        k = 0 if seed % 2 else max(i for i, r in enumerate(doors) if not hob or r[0] < hob)
        doors[k][2] = "niche"
        if len(doors) >= 4 and not any(t[2] == "glass" for t in out["tall"]):
            doors[-1 if k == 0 or doors[-1][2] == "door" else 0][2] = "glass"
    for p, q, kind in row:
        full = kind == "niche" or top - WALL_TOP <= 150        # задгай тавиур дээшээ бүтэн
        out["wall"].append((p, q, WALL_Z, top if full else WALL_TOP, kind))
        if not full:
            out["wall"].append((p, q, WALL_TOP, top, "door"))
    return out
