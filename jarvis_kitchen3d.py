"""JARVIS: гал тогооны хэмжээст 3D зураг. Хуудас 1: аксонометр (3D) харагдац, шүүгээний жагсаалт; хуудас 2: нүүр, огтлол, дээрээс.

Юуг ч шинээр зохиохгүй: шүүгээний хэсэгчлэл нь jarvis_elev.kit (ханын дэлгээс, рендертэй ижил), байрлал, гүн нь тавилгын планаас.
u: ханын дагуу, дэлгээс шиг зүүнээс баруун тийш; v: ханаас өрөө рүү; z: шалнаас дээш. Бүх хэмжээ мм.
"""
import math
import re
from datetime import date

import jarvis_acadpro as PR
import jarvis_catalog as CT
import jarvis_elev as EL
import jarvis_fronts as FR
import jarvis_house as H
import jarvis_kitchen as KT
import jarvis_light as LT
import jarvis_window as WN

F, FT, DM, TX = "I-FURN", "A-WALL-INT", "A-ANNO-DIMS", "A-ANNO-TEXT"
BASE_D, WALL_D, HOOD_D, KICK, TOP = 600, 350, 460, 70, 20        # доод, дээд шүүгээ, сорогчны гүн; цоколийн ухаалт; тавцангийн зузаан
NEAR = 150                                                      # хөргөгч үүнээс ойр бол нэг эгнээ
AZ, TILT = math.radians(32), math.radians(24)

KITCHEN = ["гал тогоо", "галтогоо", "gal togoo", "galtogoo", "gal togo", "kitchen", "кухн"]
THREE_D = ["3d", "3д", "3-d", "3 d!", "гурван хэмжээс", "gurvan hemjees", "изометр", "izometr", "isometr", "аксонометр", "aksonometr", "axonometr"]
SIZED = ["хэмжээс", "хэмжэс", "hemjees", "hemjes", "хэмжээтэй", "hemjeetei", "hemjetei", "dimension"]
PICTURE = ["зураг", "зургийг", "zurag", "zurgiig", "зур", "zur"]
OTHER = ["рендер", "render", "blender", "блендер", "сангаас", "sangaas", "санаа", "sanaa", "өнгө", "ongo", "ungu", "ongiig", "ungiig", "өнгийг",
         "соль", "soli", "photoshop", "фотошоп"]
_LETTER = dict(zip("abvgd", "абвгд"))
_TAG = re.compile(r"(?<!\w)[хxh][өoоuүу]\s*[-–]?\s*(\d{1,2})([a-zа-я])?(?![a-zа-яөү0-9])")

NAMES = {"sink": "Угаалтуурын доод шүүгээ", "oven": "Зуухны доод шүүгээ", "drawers": "Доод шүүгээ, 3 шургуулга", "door": "Доод шүүгээ, хаалгатай",
         "tall_oven": "Өндөр шүүгээ, суулгадаг зуух", "tall_glass": "Өндөр шилэн шүүгээ", "up_door": "Дээд шүүгээ, хаалгатай",
         "up_niche": "Гэрэлтэй задгай тавиур", "up_glass": "Дээд шилэн шүүгээ", "up_hood": "Утаа сорогчийн шүүгээ", "up_top": "Дээд эгнээний антресоль",
         "fridge_in": "Хөргөгчийн өндөр шүүгээ", "fridge": "Хөргөгч, чөлөөтэй зогсох", "island": "Арал (дунд тавцан)"}


# ---------- Хүсэлт ----------
def request(c, has):
    """"ХӨ-1а гийн гал тогоог хэмжээст 3d зураг зур", "delgees 4 hemjeest 3d zur" → {'walls': [4], 'tag': 'ХӨ-1а', 'level': 1, 'cad': False}, үгүй бол None."""
    if has(OTHER) or re.search(r"\d\s*[*xх×]\s*\d", c):
        return None
    m, kitchen, solid = _TAG.search(c), has(KITCHEN), has(THREE_D)
    walls = EL.numbers(re.sub(r"(?<!\w)3\s*-?\s*[dд]\w*", " ", c))
    if not (solid and (kitchen or walls or m) or kitchen and has(SIZED) and has(PICTURE)):
        return None
    tag = None
    if m:
        s = m.group(2) or ""
        tag = f"ХӨ-{m.group(1)}{_LETTER.get(s, s)}"
    lv = re.search(r"(\d)\s*-?\s*(?:р|r)?\s*(?:давхар|давхр|davhar|davhr)", c)
    return {"walls": walls, "tag": tag, "level": int(lv.group(1)) if lv else None, "cad": has(["autocad", "автокад", "autokad", "dwg"])}


def find(plan):
    """Планы гал тогоо бүр: {'n', 'room', 'side', 'tag', 'level', 'wall', 'a', 'b', 'D', 'fridge': (a, b, D, суулгасан)|None, 'island': (L, D, ханын u, хананаас, сандалтай)|None}."""
    out, floors, ceil = [], H._floors(plan), EL.ceiling_z(plan)
    for t in EL.collect(plan, LT.furniture_fn(plan)):
        w = t["wall"]
        q = next((i for i in w["items"] if i[0] == "_kitchen" and i[3]), None)
        if not q:
            continue
        B = floors[t["level"]]
        rect = B.room_rects[t["idx"]][0]
        inside = [i for i in B.items if PR._overlap(i[1], rect)]
        deep = {i[0]: i[3] for i in inside if B.sides.get(i[1]) == t["side"]}
        f = next((i for i in w["items"] if i[0] == "_fridge" and i[3] and (abs(i[1] - q[2]) < NEAR or abs(i[2] - q[1]) < NEAR)), None)
        if f:
            lit = any(o[0] == "window" and f[1] < o[2] and f[2] > o[1] for o in w["open"])
            f = (f[1], f[2], deep.get("_fridge", 700), not lit)
        isle = next((i for i in inside if i[0] == "_island"), None)
        out.append({"n": t["n"], "idx": t["idx"], "room": t["room"], "side": t["side"], "tag": t["tag"], "level": t["level"], "wall": w, "a": q[1], "b": q[2],
                    "D": deep.get("_kitchen", BASE_D), "fridge": f, "ceil": ceil, "island": isle and _isle(rect, t["side"], isle),
                    "round": ((plan.get("tones") or {}).get("kitchen") or {}).get("island") != "square", "apart": f is None and any(i[0] == "_fridge" for i in inside)})
    return out


def _isle(rect, side, it):
    """Арал ханын координатад: (урт, тавцангийн гүн, u эхлэл, хананаас ойрын ирмэг, сандалтай эсэх)."""
    _, (x0, y0, x1, y1), L, D = it
    u, v = {"back": (x0 - rect[0], rect[3] - y1), "front": (rect[2] - x1, y0 - rect[1]), "left": (y0 - rect[1], x0 - rect[0]), "right": (rect[3] - y1, rect[2] - x1)}[side]
    top = KT.island_top(D)
    return L, top, u, v, D > top


def pick(kitchens, want):
    """(зурах гал тогоонууд, хэрэглэгчид хэлэх тайлбар). Нэрлэсэн хана, тэмдэг таарахгүй бол байгаа гал тогоог нь зурж, учрыг нь хэлнэ."""
    got, notes = kitchens, []
    if want["level"]:
        got = [k for k in got if k["level"] == want["level"] - 1]
        if not got:
            return [], [f"{want['level']}-р давхарт гал тогоо алга."]
    if want["walls"]:
        hit = [k for k in got if k["n"] in want["walls"]]
        if not hit:
            notes.append("Дэлгээс " + ", ".join(f"{n:02d}" for n in want["walls"]) + " дээр гал тогооны тавилга алга, " +
                         "гал тогоо нь " + ", ".join(f"{k['n']:02d}" for k in got) + " дээр байгаа тул түүнийг зурлаа.")
        got = hit or got
    if want["tag"]:
        same = lambda k: want["tag"] in re.split(r"[,/ ]+", k["tag"])
        hit = [k for k in got if same(k)]
        if hit:
            notes.append(f"{want['tag']} бол ханын будгийн тэмдэг. Тэр ханан дээрх гал тогоог зурлаа.")
        else:
            notes.append(f"{want['tag']} бол ханын будгийн тэмдэг, энэ планы гал тогооны хана {' ба '.join(dict.fromkeys(k['tag'] for k in got))} гэж "
                         "тэмдэглэгдсэн. Гал тогоог нь зурлаа.")
        got = hit or got
    return got, notes


# ---------- Загвар ----------
def _faces(k):
    """Нүүрний хуваалтын функц: гал тогооны өөрийн координат → дэлгээсний u."""
    a, b, w = k["a"], k["b"], k["wall"]
    return lambda u, v: tuple(sorted((EL.along(w, a, b, u / (b - a)), EL.along(w, a, b, v / (b - a)))))


def model(k):
    """{'boxes': [(u0, u1, v0, v1, z0, z1, өнгөний үүрэг)], 'lines': [[(u, v, z), ...]], 'units': [{'kind', 'box'}], 'top', 'span': (u0, u1)}"""
    q, at, D = EL.kit(k["wall"], k["a"], k["b"], k["ceil"]), _faces(k), k["D"]
    boxes, lines, units = [], [], []
    BH, top = KT.BASE_H, q["top"]
    rc = lambda a, z0, b, z1, v: lines.append([(a, v, z0), (b, v, z0), (b, v, z1), (a, v, z1), (a, v, z0)])
    ln = lambda a, z0, b, z1, v: lines.append([(a, v, z0), (b, v, z1)])

    def unit(kind, a, b, d, z0, z1):
        units.append({"kind": kind, "box": (a, b, 0, d, z0, z1)})
    s0 = q["tall"][0][1] if q["tall"] else 0.0
    p, r = at(s0, k["b"] - k["a"])
    boxes += [(p, r, 0, D - KICK, 0, 100, "kick"), (p, r, 0, D, BH - TOP, BH, "top")]
    for u, v, kind in q["base"]:
        a, b = at(u, v)
        boxes.append((a, b, 0, D, 100, BH - TOP, "front"))
        unit(kind, a, b, D, 0, BH)
        if kind == "drawers":
            for z in (360, 620):
                ln(a, z, b, z, D)
        elif kind == "oven":
            rc(a + 20, 160, b - 20, 740, D)
            ln(a + 70, 670, b - 70, 670, D)
        elif b - a > 620:
            ln((a + b) / 2, 100, (a + b) / 2, BH - TOP, D)
    for u, v, kind in q["tall"]:
        a, b = at(u, v)
        boxes += [(a, b, 0, D - KICK, 0, 100, "kick"), (a, b, 0, D, 100, top, "front" if kind == "oven" else "glass")]
        unit("tall_" + kind, a, b, D, 0, top)
        for z in (700, 1300, 1700) if kind == "oven" else (500, 900, 1300, 1700, 2100):
            ln(a, z, b, z, D)
        if kind == "oven":
            rc(a + 60, 780, b - 60, 1150, D)
    for u, v, z0, z1, kind in q["wall"]:
        a, b = at(u, v)
        over = z0 >= KT.WALL_TOP
        unit("up_top" if over else "up_" + kind, a, b, WALL_D, z0, z1)
        if kind == "hood":
            boxes += [(a, b, 0, HOOD_D, z0, KT.HOOD_Z, "dark"), (a, b, 0, WALL_D, KT.HOOD_Z, z1, "front")]
        elif kind == "niche":                                   # задгай: ар, хажуу, тавиур тусдаа хавтан
            t = 18
            boxes += [(a, a + t, 0, WALL_D, z0, z1, "wood"), (b - t, b, 0, WALL_D, z0, z1, "wood"), (a + t, b - t, 0, 12, z0, z1, "wood")]
            boxes += [(a + t, b - t, 12, WALL_D, z, z + t, "wood") for z in [z0, z1 - t] + [z for z in (1800, 2150) if z0 + 50 < z < z1 - 50]]
        else:
            boxes.append((a, b, 0, WALL_D, z0, z1, "glass" if kind == "glass" else "front"))
            if kind == "glass":
                rc(a + 30, z0 + 30, b - 30, z1 - 30, WALL_D)
    sx = EL.along(k["wall"], k["a"], k["b"], 0.3)
    flat = lambda a, v0, b, v1, z: lines.append([(a, v0, z), (b, v0, z), (b, v1, z), (a, v1, z), (a, v0, z)])
    flat(sx - 260, 100, sx + 260, 500, BH)                                                                # угаалтуур
    lines.append([(sx, 60, BH), (sx, 60, BH + 300), (sx, 230, BH + 300), (sx, 230, BH + 240)])                # холигч
    if q["hob"]:
        a, b = at(*q["hob"])
        flat(a + 10, 60, b - 10, 560, BH)
        for du, v, r_ in ((160, 190, 75), (440, 190, 95), (160, 430, 95), (440, 430, 75)):
            lines.append([(a + du + r_ * math.cos(math.pi * i / 12), v + r_ * math.sin(math.pi * i / 12), BH) for i in range(25)])
    lo, hi = k["a"], k["b"]
    if k["fridge"]:
        a, b, d, built = k["fridge"]
        z1 = top if built else 1850
        boxes.append((a, b, 0, d, 0, z1, "front" if built else "steel"))
        unit("fridge_in" if built else "fridge", a, b, d, 0, z1)
        for z in ((100, 700, 2150) if built else (1200,)):
            if z < z1:
                ln(a, z, b, z, d)
        lo, hi = min(lo, a), max(hi, b)
    for t, a, b in k["wall"]["open"]:                            # цонх: ханан дээрх хүрээ
        if t == "window" and a < hi and b > lo:
            _window(k, a, b, lambda pts: lines.append([(u, 0, z) for u, z in [*pts, pts[0]]]))
    return {"boxes": boxes, "lines": lines, "units": units, "top": top, "span": (lo, hi)}


def _window(k, a, b, put):
    """Цонхыг ханын дэлгээстэй ижил хэлбэрээр put([(u, z), ...])-ээр зурж, (тавцан, дээд ирмэг)-ийг буцаана."""
    s = k["wall"]["win"].get((a, b))
    if s:
        WN.draw(put, None, s["geom"], a, s["sill"])
        return s["sill"], s["top"]
    top = min(EL.SILL + PR.WIN_H, k["ceil"] - 50)
    put(EL._rc(a, EL.SILL, b, top))
    put(EL._rc(a + 60, EL.SILL + 60, b - 60, top - 60))
    return EL.SILL, top


def island(k):
    L, D = k["island"][:2]
    n = max(1, round(L / 600))
    lines = [[(L * i / n, 600, 100), (L * i / n, 600, KT.BASE_H - TOP)] for i in range(1, n)]
    return {"boxes": [(0, L, 40, 600 - KICK, 0, 100, "kick"), (0, L, 0, 600, 100, KT.BASE_H - TOP, "front"), (0, L, 0, D, KT.BASE_H - TOP, KT.BASE_H, "top")],
            "lines": lines, "units": [{"kind": "island", "box": (0, L, 0, D, 0, KT.BASE_H)}], "top": KT.BASE_H, "span": (0, L)}


def number(units):
    """Ижил төрөл, хэмжээтэй шүүгээнд нэг дугаар өгч, жагсаалтын мөрүүдийг буцаана: [(№, нэр, өргөн, гүн, өндөр, тоо)]."""
    order = lambda u: (3 if u["kind"] == "island" else 0 if u["box"][4] < 1000 else 1 if u["kind"] != "up_top" else 2, u["box"][0])
    seen, rows = {}, []
    for u in sorted(units, key=order):
        a, b, _, d, z0, z1 = u["box"]
        key = (u["kind"], round(b - a), round(d), round(z1 - z0))
        if key not in seen:
            seen[key] = len(seen) + 1
            rows.append([seen[key], NAMES[u["kind"]], *key[1:], 0])
        u["no"] = seen[key]
        rows[seen[key] - 1][-1] += 1
    return [tuple(r) for r in rows]


# ---------- Аксонометр ----------
class View:
    """Зэрэгцээ проекц: урдаас, дээрээс, right бол баруун талаас. Далд шугамыг хайрцагнуудаар яг тооцож хасна."""

    def __init__(self, boxes, right=True):
        az = AZ if right else -AZ
        self.boxes, self.right = boxes, right
        self.ca, self.sa, self.ct, self.st = math.cos(az), math.sin(az), math.cos(TILT), math.sin(TILT)
        self.d = (self.sa * self.ct, self.ca * self.ct, self.st)             # ажиглагч руу

    def p(self, q):
        u, v, z = q
        return u * self.ca - v * self.sa, z * self.ct - (u * self.sa + v * self.ca) * self.st

    def _hidden(self, A, B, box):
        """AB хэрчмийн box-оор халхлагдсан хэсэг (s0, s1): туяаны параметр t-г хасаж, s-ийн шугаман тэнцэтгэл бишийг шийднэ."""
        low, high = [(0.5, 0.0)], []                                          # t > 0.5 мм; хос: тогтмол + налалт * s
        for i in range(3):
            lo, hi, d, g = box[2 * i] + 0.5, box[2 * i + 1] - 0.5, self.d[i], B[i] - A[i]
            if hi <= lo:
                return None
            x, y = ((lo - A[i]) / d, -g / d), ((hi - A[i]) / d, -g / d)
            low.append(x if d > 0 else y)
            high.append(y if d > 0 else x)
        s0, s1 = 0.0, 1.0
        for a, m in low:
            for b, n in high:                                                 # a + m*s < b + n*s
                c, e = b - a, m - n
                if abs(e) < 1e-12:
                    if c <= 1e-9:
                        return None
                elif e > 0:
                    s1 = min(s1, c / e)
                else:
                    s0 = max(s0, c / e)
        return (s0, s1) if s1 - s0 > 1e-6 else None

    def seen(self, A, B):
        """Хэрчмийн харагдах хэсгүүд: [(цэг, цэг)]."""
        at, out, parts = lambda s: tuple(A[i] + (B[i] - A[i]) * s for i in range(3)), [], 0.0
        for a, b in sorted(h for h in (self._hidden(A, B, x) for x in self.boxes) if h) + [(1.0, 1.0)]:
            if a - parts > 1e-4:
                out.append((at(parts), at(a)))
            parts = max(parts, b)
        return out

    def edges(self):
        out = []
        for a, b, c, d, e, f, _ in self.boxes:
            for v in (c, d):
                for z in (e, f):
                    out.append(((a, v, z), (b, v, z)))
            for u in (a, b):
                for z in (e, f):
                    out.append(((u, c, z), (u, d, z)))
                for v in (c, d):
                    out.append(((u, v, e), (u, v, f)))
        return out

    def order(self):
        """Хайрцгуудыг холоос ойр руу (будах дараалал)."""
        ahead = lambda a, b: any((a[2 * i] >= b[2 * i + 1] - 0.01) if self.d[i] > 0 else (a[2 * i + 1] <= b[2 * i] + 0.01) for i in range(3))
        left, out = list(self.boxes), []
        while left:
            far = next((x for x in left if all(y is x or ahead(y, x) or not ahead(x, y) for y in left)), left[0])
            left.remove(far)
            out.append(far)
        return out

    def faces(self):
        """[(өнгөний үүрэг, гэрэл, [цэгүүд])] холоос ойр руу."""
        out = []
        for a, b, c, d, e, f, role in self.order():
            u = b if self.right else a
            out += [(role, 0.90, [(u, c, e), (u, d, e), (u, d, f), (u, c, f)]), (role, 1.0, [(a, d, e), (b, d, e), (b, d, f), (a, d, f)]),
                    (role, 1.06, [(a, c, f), (b, c, f), (b, d, f), (a, d, f)])]
        return [(r, s, [self.p(q) for q in pts]) for r, s, pts in out]


def _len(a, b):
    return math.dist(a, b)


def best_view(M):
    """Аль талаас нь харвал нүүр илүү харагдах вэ."""
    score = []
    for right in (True, False):
        V, total = View(M["boxes"], right), 0.0
        for u in M["units"]:
            a, b, _, d, z0, z1 = u["box"]
            for i in range(1, 6):
                s = a + (b - a) * i / 6
                total += (b - a) * sum(_len(p, q) for p, q in V.seen((s, d + 1, z0 + 20), (s, d + 1, z1 - 20)))
        score.append((total, right, V))
    return max(score, key=lambda t: (round(t[0]), t[1]))[2]


class _Axo:
    """Аксонометр харагдацыг Builder дээр (ox, oy)-д зурна: загвар, хэмжээс, дугаар."""

    def __init__(self, B, V, ox=0.0, oy=0.0):
        self.B, self.V, self.o, self.taken = B, V, (ox, oy), []

    def P(self, q):
        x, y = self.V.p(q)
        return x + self.o[0], y + self.o[1]

    def draw(self, M):
        segs = [(FT, a, b) for a, b in self.V.edges()] + [(F, a, b) for l in M["lines"] for a, b in zip(l, l[1:])]
        done = set()
        for layer, a, b in segs:
            for p, q in self.V.seen(a, b):
                p, q = PR._r(self.P(p)), PR._r(self.P(q))
                if _len(p, q) > 2 and (p, q) not in done:
                    done |= {(p, q), (q, p)}
                    self.B.line(layer, p, q)

    def dims(self, pts, at, out, total=True, first=9.0, step=8.0):
        """Гинж хэмжээс. at(s) → ирмэг дээрх цэг, out: гаргах чиглэл (u, v, z), нэгж вектор. Хоёр дахь эгнээнд нийт урт."""
        pts = sorted({round(p, 1) for p in pts})
        pts = [p for i, p in enumerate(pts) if not i or p - pts[i - 1] > 1]
        h, ex = self.B.h, self.P(out)
        ex = (ex[0] - self.P((0, 0, 0))[0], ex[1] - self.P((0, 0, 0))[1])
        k = math.hypot(*ex)                                                  # гаргах чиглэлийн богиносолт
        off = lambda s, mm: tuple(c + o * h(mm) / k for c, o in zip(at(s), out))
        rows = [(first, list(zip(pts, pts[1:])))] + ([(first + step, [(pts[0], pts[-1])])] if total and len(pts) > 2 else [])
        far = rows[-1][0]
        for i, s in enumerate(pts):
            self.B.line(DM, self.P(off(s, 1.5)), self.P(off(s, (far if i in (0, len(pts) - 1) else first) + 1.5)))
        nx, ny = ex[0] / k, ex[1] / k
        for mm, spans in rows:
            for a, b in spans:
                p, q = self.P(off(a, mm)), self.P(off(b, mm))
                self.B.line(DM, p, q)
                for x, y in (p, q):
                    self.B.line(DM, (x - h(0.9), y - h(0.9)), (x + h(0.9), y + h(0.9)))
                s = f"{b - a:.0f}"
                hw, hh = h(len(s) * 2.5 * 0.62) / 2, h(1.5)
                dx, dy = q[0] - p[0], q[1] - p[1]
                l = math.hypot(dx, dy) or 1
                px, py = -dy / l, dx / l                                       # шугамд перпендикуляр, гадагш
                if px * nx + py * ny < 0:
                    px, py = -px, -py
                gap = abs(px) * hw + abs(py) * hh + h(0.7)
                for n in range(9):                                            # богино хэсэгт бичгийг цааш гаргана
                    c = ((p[0] + q[0]) / 2 + px * (gap + n * h(2.2)), (p[1] + q[1]) / 2 + py * (gap + n * h(2.2)))
                    box = (c[0] - hw, c[1] - hh, c[0] + hw, c[1] + hh)
                    if not any(PR._overlap(box, t) for t in self.taken):
                        break
                self.taken.append(box)
                self.B.text(DM, s, c, 2.5)

    def marks(self, units, lines):
        """Дугаарууд: нүүрний зураасгүй, бүтэн харагдах цэгт."""
        r = self.B.h(2.7)
        flat = [(self.P(a), self.P(b)) for l in lines for a, b in zip(l, l[1:])] + [(self.P(a), self.P(b)) for a, b in self.V.edges()]
        for u in units:
            a, b, _, d, z0, z1 = u["box"]
            best = None
            for fz in (0.5, 0.62, 0.38, 0.75, 0.25, 0.85, 0.15):
                for fu in (0.5, 0.35, 0.65, 0.25, 0.75, 0.82, 0.18):
                    q = (a + (b - a) * fu, d + 1, z0 + (z1 - z0) * fz)
                    c = self.P(q)
                    w = r / self.V.ca
                    clear = all(self.V.seen((q[0] + x, q[1], q[2] + z), (q[0] + x, q[1], q[2] + z + 1)) for x, z in ((0, 0), (w, 0), (-w, 0), (0, r), (0, -r)))
                    near = min((_dist(c, s) for s in flat), default=9e9)
                    v = (not clear, -min(near, r * 1.25), abs(fz - 0.5) + abs(fu - 0.5))
                    if best is None or v < best[0]:
                        best = (v, c)
            self.B.circle("A-ANNO-SYMB", best[1], r)
            self.B.text(TX, str(u["no"]), best[1], 2.5)


def _dist(c, s):
    """Цэгээс хэрчим хүртэлх зай."""
    (x0, y0), (x1, y1) = s
    dx, dy = x1 - x0, y1 - y0
    t = max(0.0, min(1.0, ((c[0] - x0) * dx + (c[1] - y0) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(c[0] - x0 - t * dx, c[1] - y0 - t * dy)


def _axon(B, M, V, ox, oy, sides=True):
    """Харагдац, түүний хэмжээс, дугаарыг зурна."""
    A = _Axo(B, V, ox, oy)
    A.draw(M)
    lo, hi = M["span"]
    near, far = (hi, lo) if V.right else (lo, hi)
    s = 1 if V.right else -1
    low = [u["box"] for u in M["units"] if u["box"][4] < 1000]
    high = [u["box"] for u in M["units"] if u["box"][5] >= M["top"] - 1]
    front = max(b[3] for b in low)
    cuts = lambda bs: [x for b in bs for x in b[:2]]
    A.dims(cuts(low), lambda u: (u, front, 0), (0, 1, 0))
    end = max((b for b in M["units"] if abs(b["box"][1 if V.right else 0] - near) < 1), key=lambda b: b["box"][3])["box"]
    zs = [0, M["top"]] + [z for u in M["units"] for z in u["box"][4:]] + ([100] if sides else []) + ([KT.HOOD_Z] if any(u["kind"] == "up_hood" for u in M["units"]) else [])
    A.dims(zs, lambda z: (near, 0, z), (s, 0, 0))
    A.dims([0, end[3]], lambda v: (near, v, 0), (0, 0, -1), total=False, first=7.0)
    if sides:
        A.dims(cuts(high), lambda u: (u, 0, M["top"]), (0, 0, 1))
        edge = [b for b in high if abs(b[0 if V.right else 1] - far) < 1]
        if edge and max(b[3] for b in edge) != end[3]:
            A.dims([0, max(b[3] for b in edge)], lambda v: (far, v, M["top"]), (-s, 0, 0), total=False, first=7.0)
    A.marks(M["units"], M["lines"])
    return A


# ---------- Нүүр, огтлол, дээрээс ----------
def _chain(D, pts, base, off, vert=False, total=None):
    """Гинж хэмжээс; богино хэсгийн бичгийг ээлжлэн гадагш гаргана."""
    pts = sorted({round(p, 1) for p in pts})
    h, k = D.B.h, 0
    for a, b in [(a, b) for a, b in zip(pts, pts[1:]) if b - a > 1]:
        mid, small = (a + b) / 2, b - a < h(6.5)
        k = k + 1 if small else 0
        t = off + math.copysign(h(2.6 + 3.2 * ((k - 1) % 2)), off - base) if small else None
        if vert:
            D.dim((base, a), (base, b), (off, mid), (t, mid) if small else None)
        else:
            D.dim((a, base), (b, base), (mid, off), (mid, t) if small else None)
    if total is not None and len(pts) > 2:
        if vert:
            D.dim((base, pts[0]), (base, pts[-1]), (total, (pts[0] + pts[-1]) / 2))
        else:
            D.dim((pts[0], base), (pts[-1], base), ((pts[0] + pts[-1]) / 2, total))


def _dash(D, a, b):
    n = max(1, int(math.dist(a, b) / D.B.h(3)))
    for i in range(n):
        at = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        D.line(F, at(i / n), at((i + 0.6) / n))


def _title(D, s, x, y):
    D.text(TX, s, (x, y), 3.5, "l")


def _front(D, k, M):
    w, h = k["wall"], D.B.h
    lo, hi = M["span"]
    EL._kitchen(D, k["a"], k["b"], True, w, k["ceil"])
    if k["fridge"]:
        EL._item(D, "_fridge", k["fridge"][0], k["fridge"][1], True, w, k["ceil"])
    for t, a, b in w["open"]:
        if t == "window" and a < hi and b > lo:
            _window(k, a, b, lambda pts: D.pl("A-GLAZ", pts))
    D.line(FT, (lo - h(4), 0), (hi + h(4), 0))
    D.line(FT, (lo - h(4), k["ceil"]), (hi + h(4), k["ceil"]))
    cuts = lambda bs: [x for b in bs for x in b[:2]]
    low = cuts(u["box"] for u in M["units"] if u["box"][4] < 1000)
    high = cuts(u["box"] for u in M["units"] if u["box"][5] >= M["top"] - 1)
    _chain(D, low, 0, -h(8), total=-h(15))
    if set(map(round, high)) != set(map(round, low)):
        _chain(D, high, k["ceil"], k["ceil"] + h(8))
    zs = [0, 100, KT.BASE_H, KT.WALL_Z, KT.WALL_TOP, M["top"], k["ceil"]]
    _chain(D, zs, lo, lo - h(8), True, lo - h(15))
    _title(D, f"Нүүр (дэлгээс {k['n']:02d}, {EL.SIDE_MN[k['side']]} хана)", lo, k["ceil"] + h(17))


def _section(D, k, M, x):
    """Угаалтуурын тэнхлэгээр: x нь ханын нүүр, өрөө зүүн тийш."""
    h, d, BH = D.B.h, k["D"], KT.BASE_H
    rc = lambda v0, z0, v1, z1, cut=False: D.B.pl(FT if cut else F, [D.m(p) for p in EL._rc(x - v1, z0, x - v0, z1)], True)
    D.line(FT, (x, 0), (x, k["ceil"]))
    D.line(FT, (x - 1300, 0), (x + h(3), 0))
    D.line(FT, (x - 1300, k["ceil"]), (x + h(3), k["ceil"]))
    rc(0, 0, d - KICK, 100)
    rc(0, 100, d, BH - TOP, True)
    rc(0, BH - TOP, d, BH, True)
    D.pl(F, [(x - 100, BH), (x - 100, BH - 200), (x - 500, BH - 200), (x - 500, BH)], closed=False)
    D.pl(F, [(x - 60, BH), (x - 60, BH + 300), (x - 230, BH + 300), (x - 230, BH + 240)], closed=False)
    sx = EL.along(k["wall"], k["a"], k["b"], 0.3)
    ups = [u for u in M["units"] if u["kind"].startswith("up_") and u["box"][0] <= sx <= u["box"][1]]
    if ups:
        rc(0, KT.WALL_Z, WALL_D, KT.WALL_TOP, True)
        if M["top"] > KT.WALL_TOP:
            rc(0, KT.WALL_TOP, WALL_D, M["top"], True)
        _chain(D, [x - WALL_D, x], M["top"], k["ceil"] + h(8))
        if any(u["kind"] == "up_hood" for u in M["units"]):               # цаана нь байгаа сорогч
            _dash(D, (x - HOOD_D, KT.WALL_Z), (x - WALL_D, KT.WALL_Z))
            _dash(D, (x - HOOD_D, KT.WALL_Z), (x - HOOD_D, KT.HOOD_Z))
            _dash(D, (x - HOOD_D, KT.HOOD_Z), (x - WALL_D, KT.HOOD_Z))
    zs = [KT.WALL_Z, KT.WALL_TOP, M["top"]] if ups else []
    glazed = next(((a, b) for t, a, b in k["wall"]["open"] if t == "window" and a < sx < b), None)
    if glazed:                                                              # угаалтуур цонхны өмнө
        zs = [*_window(k, *glazed, lambda pts: None), k["ceil"]]
        D.pl("A-GLAZ", EL._rc(x, zs[0], x + 60, zs[1]))
    _chain(D, [x - d, x], 0, -h(8))
    _chain(D, [0, 100, BH] + zs, x, x + h(10), True)
    _title(D, "Огтлол, угаалтуураар", x - 1300, k["ceil"] + h(17))


def _top(D, k, M, y):
    """Дээрээс: хана дээд талд (y), өрөө доошоо."""
    h, d = D.B.h, k["D"]
    lo, hi = M["span"]
    q, at = EL.kit(k["wall"], k["a"], k["b"], k["ceil"]), _faces(k)
    rc = lambda a, v0, b, v1: D.pl(F, EL._rc(a, y - v1, b, y - v0))
    D.line(FT, (lo - h(4), y), (hi + h(4), y))
    s0 = q["tall"][0][1] if q["tall"] else 0.0
    p, r = at(s0, k["b"] - k["a"])
    rc(p, 0, r, d)
    for u, v, _ in q["tall"]:
        a, b = at(u, v)
        rc(a, 0, b, d)
        D.line(F, (a, y - d), (b, y))
        D.line(F, (a, y), (b, y - d))
    sx = EL.along(k["wall"], k["a"], k["b"], 0.3)
    rc(sx - 260, 100, sx + 260, 500)
    D.circle(F, (sx, y - 300), 40)
    if q["hob"]:
        a, b = at(*q["hob"])
        rc(a + 10, 60, b - 10, 560)
        for du, v, r_ in ((160, 190, 75), (440, 190, 95), (160, 430, 95), (440, 430, 75)):
            D.circle(F, (a + du, y - v), r_)
    for a, b in sorted({u["box"][:2] for u in M["units"] if u["kind"].startswith("up_") and u["kind"] != "up_top"}):
        _dash(D, (a, y - WALL_D), (b, y - WALL_D))
    cuts, deep = [k["a"], k["b"]], [d]
    cuts += [x for u, v, _ in q["tall"] for x in at(u, v)] + ([sx] + ([sum(at(*q["hob"])) / 2] if q["hob"] else []))
    if k["fridge"]:
        a, b, fd, _ = k["fridge"]
        rc(a, 0, b, fd)
        D.line(F, (a, y - fd + 60), (b, y - fd + 60))
        cuts += [a, b]
        deep.append(fd)
    _chain(D, cuts, y - max(deep), y - max(deep) - h(8), total=y - max(deep) - h(15))
    left = (k["fridge"] and k["fridge"][0] < k["a"]) and k["fridge"][2] or d
    right = (k["fridge"] and k["fridge"][0] > k["a"]) and k["fridge"][2] or d
    _chain(D, [y - left, y], lo, lo - h(8), True)
    if right != left:
        _chain(D, [y - right, y], hi, hi + h(8), True)
    if k["island"]:
        L, top, u, v, seats = k["island"]
        r = min(300, top / 2)
        D.pl(F, [(cx + r * math.cos(math.radians(a + 15 * i)), cy + r * math.sin(math.radians(a + 15 * i)))
                 for cx, cy, a in ((u + L - r, y - v - r, 0), (u + r, y - v - r, 90), (u + r, y - v - top + r, 180), (u + L - r, y - v - top + r, 270)) for i in range(7)]
             if k["round"] else EL._rc(u, y - v - top, u + L, y - v))
        _dash(D, (u, y - v - 600), (u + L, y - v - 600))
        n = max(2, int(L // 600))
        for i in range(n if seats else 0):
            D.circle(F, (u + L * (i + 0.5) / n, y - v - 1080), 180)
        far = y - v - (1260 if seats else top)
        _chain(D, [u, u + L], far, far - h(8))
        side, out = (max(hi, u + L), 1) if right == d else (min(lo, u), -1)                       # хөргөгчгүй талын гинжийн үргэлжлэл
        _chain(D, [y - d, y - v, y - v - top], side, side + out * h(8), True)
    _title(D, "Дээрээс (тасархай: дээд шүүгээ" + (", арлын доод шүүгээ)" if k["island"] else ")"), lo, y + h(4))


# ---------- Хуудас ----------
def _sheet(name, title, ops, box, sc, info, no, scale):
    vw, vh = PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1]
    paper = PR.title_block(dict(info, sheet_title=title, scale=scale, sheet=no))
    return {"name": name, "center": ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), "sc": sc, "paper": paper, "bbox": box, "ops": ops,
            "fits": (box[2] - box[0]) / sc <= vw and (box[3] - box[1]) / sc <= vh}


def _grow(box, other):
    return min(box[0], other[0]), min(box[1], other[1]), max(box[2], other[2]), max(box[3], other[3])


def _page_3d(k, M, V, rows, sc, x0):
    B = PR.Builder(sc)
    A = _axon(B, M, V, x0, 0)
    faces = [(r, s, [(x + x0, y) for x, y in pts]) for r, s, pts in V.faces()]
    bb = PR._bbox(B.ops)
    B.text(TX, "3D харагдац (хэмжээг бичсэнээр нь баримтална)", (bb[0], bb[3] + B.h(6)), 3.5, "l")
    x, y = bb[2] + B.h(8), bb[3]
    cols = [("№", 8), ("Нэр", 62), ("Өргөн", 14), ("Гүн", 12), ("Өндөр", 14), ("Тоо", 10)]
    end = PR._table(B, x, y, "Шүүгээний жагсаалт, мм", cols, rows, row_mm=5.6)
    notes = [f"Тавцан h={KT.BASE_H}, цоколь h=100, дээд шүүгээ h={KT.WALL_Z}-аас.", f"Сорогчны гүн {HOOD_D}. Өндөрт хөл, цоколь, тавцан орсон.",
             "Хэмжээ нь тавилгын гадна хэмжээ, завсар ороогүй.", "Захиалахын өмнө газар дээр нь хэмжиж баталгаажуулна."]
    if k.get("board"):
        notes += k["board"]
    if k["apart"]:
        notes.append("Хөргөгч өөр хананд байгаа тул энд ороогүй.")
    for i, s in enumerate(notes):
        B.text(TX, s, (x, end - B.h(5 + 4.6 * i)), 2.2, "l")
    end -= B.h(5 + 4.6 * len(notes))
    if k["island"]:
        I = island(k)
        I["units"][0]["no"] = next(r[0] for r in rows if r[1] == NAMES["island"])
        W = View(I["boxes"], V.right)
        T = PR.Builder(sc)
        _axon(T, I, W, 0, 0, sides=False)
        q = PR._bbox(T.ops)
        dx, dy = x - q[0], end - B.h(9) - q[3]
        _axon(B, I, W, dx, dy, sides=False)
        faces += [(r, s, [(a + dx, b + dy) for a, b in pts]) for r, s, pts in W.faces()]
        B.text(TX, "Арал", (x, end - B.h(5)), 3.5, "l")
    return B.ops, PR._bbox(B.ops), faces


def _page_2d(k, M, sc, x0):
    B = EL._Elev(sc)
    lo, hi = M["span"]
    D = B.sub(x0 - lo, 0)
    _front(D, k, M)
    _section(D, k, M, hi + B.h(24) + 1300)
    _top(D, k, M, -B.h(28))
    return B.ops, PR._bbox(B.ops)


def build(plan, kitchens, project="Гал тогоо", author="JARVIS"):
    """AutoCAD, DXF, урьдчилсан зурагт адил хэрэглэх иж бүрдэл: гал тогоо бүрт 2 хуудас. sheet['faces']: PNG, PDF-ийн өнгө."""
    info = {"project": project, "date": date.today().strftime("%Y.%m.%d"), "author": author}
    sheets, chk, x0, tight = [], [], 0.0, []
    real = CT.clean(plan.get("products")).get("front")
    if real and "front" not in FR.stale(plan):               # дэлгүүрээс сонгосон нүүрний хавтан
        kitchens = [dict(k, board=[f"Нүүр {CT.CODE['front']}: {CT.label('front', real, 46)}", f"{CT._site(real['url'])}, {CT.money(real).replace('₮', ' төг')}"]) for k in kitchens]
    for k in kitchens:
        M = model(k)
        V = best_view(M)
        rows = number(M["units"] + (island(k)["units"] if k["island"] else []))
        where = f"дэлгээс {k['n']:02d}"
        for make, name, scales in ((lambda sc: _page_3d(k, M, V, rows, sc, x0), "Гал тогоо 3D", (15, 20, 25, 30, 40, 50, 75)),
                                   (lambda sc: _page_2d(k, M, sc, x0), "Нүүр, огтлол", (20, 25, 30, 40, 50, 100))):
            for sc in scales:
                ops, box, *faces = make(sc)
                sh = _sheet(f"{len(sheets) + 1:02d} {name} {k['n']:02d}", f"{name}, {where}", ops, box, sc, info, "1/1", "б/м" if faces else f"1:{sc}")
                if sh.pop("fits"):
                    break
            else:
                tight.append(sh["name"])
            sheets.append(dict(sh, faces=faces[0] if faces else []))
            x0 = box[2] + 5000
        lo, hi = M["span"]
        low = sorted(u["box"][:2] for u in M["units"] if u["box"][4] < 1000)
        gap = sum(b[0] - a[1] for a, b in zip(low, low[1:]))
        chk.append(("pass" if abs(sum(b - a for a, b in low) + gap - (hi - lo)) < 1 else "fail", f"Дэлгээс {k['n']:02d}: шүүгээний өргөний нийлбэр нийт урттай таарна",
                    f"{sum(b - a for a, b in low):.0f}" + (f" + завсар {gap:.0f}" if gap > 1 else "") + f" = {hi - lo:.0f} мм"))
        chk.append(("pass" if hi <= k["wall"]["L"] + 1 and lo >= -1 and M["top"] <= k["ceil"] + 1 else "fail", f"Дэлгээс {k['n']:02d}: гал тогоо ханандаа, таазандаа багтана",
                    f"хана {k['wall']['L']:.0f} x {k['ceil']} мм"))
    EL.renumber({"sheets": sheets})
    bad = [t for sh in sheets for t in PR.text_overlaps(sh["ops"])]
    chk.append(("warn" if tight or bad else "pass", "Зураг, бичиг хуудсандаа багтсан", ", ".join(tight + bad[:3]) or f"{len(sheets)} хуудас"))
    return {"model": [o for sh in sheets for o in sh["ops"]], "sheets": sheets, "sc": sheets[0]["sc"], "types": {}, "checks": chk,
            "describe": f"{len(sheets)} хуудас: 3D харагдац, нүүр, огтлол, дээрээс, шүүгээний жагсаалт"}


def colors(plan, style="scandinavian"):
    """Тавилгын өнгө рендертэй ижил, зураас тод харагдахаар цайруулсан."""
    import jarvis_harmony as HM
    import jarvis_render3d as R3
    got = {"front": "CFC8BC", "top": "E8E4DC", "wood": "CDAA7D"}
    try:
        kit = HM.base(R3.shop(plan, R3.PALETTE.get(style, R3.PALETTE["scandinavian"]))[0], plan)[0]
        first = lambda v: v[0] if isinstance(v, (list, tuple)) else v
        got = {"front": first(kit["front"]), "top": first(kit["top"]), "wood": first(kit["wood"])}
    except Exception:                                       # өнгө нь чимэг: хэмжээст зураг түүнгүйгээр ч гарна
        pass
    got.update(kick="55524E", dark="3A3A3C", steel="C9CCCE", glass="BFD6DC")
    out = {}
    for k, v in got.items():
        rgb = [int(str(v).lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
        out[k] = tuple(round(c + (255 - c) * 0.42) for c in rgb)
    return out


def pages(res, tint, px=7):
    """Хуудас бүрийн A3 зураг: шугам нь AutoCAD-д очихтой яг ижил, доор нь тавилгын өнгө."""
    import os
    import tempfile

    from PIL import Image, ImageChops, ImageDraw
    out, k = [], px * 2
    fd, tmp = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        for sh in res["sheets"]:
            PR.preview({"model": sh["ops"], "sheets": [sh]}, tmp, px=k)
            with Image.open(tmp) as im:
                im = im.convert("RGB")
            if sh["faces"]:
                fill = Image.new("RGB", im.size, "white")
                d = ImageDraw.Draw(fill)
                cx, cy = sh["center"]
                vx, vy = (PR.VIEW[0] + PR.VIEW[2]) / 2, (PR.VIEW[1] + PR.VIEW[3]) / 2
                for role, light, pts in sh["faces"]:
                    d.polygon([(((x - cx) / sh["sc"] + vx) * k, (PR.A3[1] - ((y - cy) / sh["sc"] + vy)) * k) for x, y in pts],
                              fill=tuple(min(255, round(c * light)) for c in tint[role]))
                im = ImageChops.multiply(im, fill)
            out.append(im.reduce(2))
    finally:
        os.unlink(tmp)
    return out


def save(res, tint, folder, px=7, name="gal_togoo_hemjeest_3d"):
    """[PNG замууд], PDF зам."""
    from pathlib import Path
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    ims, files = pages(res, tint, px), []
    for sh, im in zip(res["sheets"], ims):
        f = folder / (re.sub(r"[^\w ]", "", sh["name"]).replace(" ", "_") + ".png")
        im.save(f, dpi=(px * 25.4, px * 25.4))
        files.append(str(f))
    pdf = folder / f"{name}.pdf"
    ims[0].save(pdf, save_all=True, append_images=ims[1:], resolution=px * 25.4)
    return files, str(pdf)


def summary(k):
    """Нэг мөр тайлбар: "Дэлгээс 04 (1 Зочны өрөө, гал тогоо, Г хана): 3600 мм + хөргөгч 700 мм, ..."."""
    M = model(k)
    lo, hi = M["span"]
    n = lambda a: sum(u["kind"].startswith(a) for u in M["units"])
    low = sum(u["box"][4] < 1000 and u["kind"] in ("sink", "oven", "drawers", "door") for u in M["units"])
    parts = [f"нийт урт {hi - lo:.0f} мм", f"өндөр {M['top']:.0f} мм", f"доод {low}, дээд {n('up_')}, өндөр {n('tall_') + n('fridge_in')} шүүгээ"]
    if k["island"]:
        parts.append(f"арал {k['island'][0]:.0f}x{k['island'][1]:.0f}" + (", барын сандалтай" if k["island"][4] else ""))
    return f"Дэлгээс {k['n']:02d} ({k['room']}, {EL.SIDE_MN[k['side']]} хана): " + ", ".join(parts) + "."
