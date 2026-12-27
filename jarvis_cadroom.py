"""JARVIS: AutoCAD планаас таньсан өрөө бүрийг тавилгатай, өнгөлгөөтэй болгоно (jarvis_cad3d → web/rooms.js).

Зурагт тавилга зурсан бол яг тэр байранд нь, зураагүй бол өрөөний нэр, хэмжээнд тааруулж байрлуулна: хаалганы өмнөх зай, цонх,
хүн явах зам чөлөөтэй үлдэнэ. Хэмжээ метрээр, зургийн координатаар. Тавилгын ар тал нь дотоод +y, урт нь дотоод x тэнхлэгт.
"""
import math
import re
from collections import defaultdict

import jarvis_render3d as R3

CELL = 0.1
WALK = 2                                    # явах замын хагас өргөн, нүдээр
KINDS = [                                   # өрөөний нэр → төрөл. Дараалал чухал: "зочны өрөө, гал тогоо" нь эхнийхэд таарна
    ("stairs", r"шат(?!ах)|\bshat|stair|лестн|лифт|lift|elev|шахт|shaft"),
    ("balcony", r"тагт|balcon|балкон|лоджи|веранд|террас|terrace"),
    ("garage", r"гараж|garag|garaj|паркинг|parking|зогсоол"),
    ("wardrobe", r"хувцас.*(?:өрөө|солих)|гардероб|closet|wardrobe|huvtsasn"),
    ("wc", r"ариун|ariun|\bwc\b|туалет|toilet|жорлон|00|сан\.?\s?уз"),
    ("bath", r"угаал|ugaal|bath|ванн|душ|shower|шүршүүр|сауна|sauna"),
    ("laundry", r"угаалга|laundry|постироч|зуух|boiler|котел|техник|электр|щит|сервер|server|узел|агааржуул"),
    ("studio", r"(?:зочн|zochn|living|гостин|том өрөө|студи|studio).*(?:гал тог|gal tog|кухн|kitch)|(?:кухн|kitch).*(?:гостин|living)"),
    ("kids", r"хүүхэд|хүүхд|huuhd|huuhed|kid|child|детск"),
    ("bed", r"унтлаг|untlag|\bbed|спальн|мастер|master|зочид буудл"),
    ("kitchen", r"гал тог|gal tog|кухн|kitch|цайны|tsain|(?:кофе|coffee|цай).{0,6}(?:цэг|point|буланд?)"),
    ("dining", r"хоол|hool|столов|dining"),
    ("meeting", r"хурл|hurl|уулзал|meeting|conference|переговор|совещ"),
    ("boss", r"захирл|zahirl|director|директор|ceo|кабинет|менежер|manager|нягтлан"),
    ("reception", r"ресепш|recep|хүлээн авах|приемн|үүдний танхим.*оффис|лобби|lobby"),
    ("office", r"ажлын|ajl|оффис|office|open ?space|рабоч"),
    ("cafe", r"кафе|cafe|кофе|coffee|ресторан|restaur|зоог|баар|\bbar\b|лаунж|lounge"),
    ("shop", r"дэлгүүр|delguur|shop|store\b|худалд|магазин|бутик|үзүүлэн|showroom|үйлчилгээ|торгов"),
    ("living", r"зочн|zochn|living|гостин|амрал|гэр бүл|family|hall room|guest|зал\b|zal\b"),
    ("hall", r"коридор|corr|hall|хонгил|танхим|холл|тамбур|tambur|үүд|uud|прихож|вестиб|entr|орц"),
    ("storage", r"агуулах|aguulah|склад|storage|stor|хадгал|hadgal|кладов|нөөц"),
]
KINDS = [(k, re.compile(r, re.I)) for k, r in KINDS]
KIND_MN = {"living": "Зочны өрөө", "studio": "Зочны өрөө, гал тогоо", "kitchen": "Гал тогоо", "dining": "Хоолны өрөө", "bed": "Унтлагын өрөө", "kids": "Хүүхдийн өрөө", "bath": "Угаалгын өрөө",
           "wc": "Ариун цэврийн өрөө", "hall": "Коридор", "storage": "Агуулах", "wardrobe": "Хувцасны өрөө", "office": "Ажлын өрөө", "meeting": "Хурлын өрөө", "boss": "Захирлын өрөө", "reception": "Ресепшн",
           "cafe": "Зоогийн танхим", "shop": "Худалдааны танхим", "laundry": "Техникийн өрөө", "garage": "Гараж", "stairs": "Шат", "balcony": "Тагт"}
WET = {"bath", "wc", "laundry"}
ITEM_MN = {"sofa": "Буйдан", "corner": "Булангийн буйдан", "armchair": "Зөөлөн сандал", "coffee": "Журналын ширээ", "tv": "Зурагт, тумба", "bed": "Ор", "night": "Орны тумба", "wardrobe": "Хувцасны шүүгээ",
           "dresser": "Шургуулгатай шүүгээ", "desk": "Ажлын ширээ", "chair": "Сандал", "ochair": "Ажлын сандал", "table": "Хоолны ширээ", "kitchen": "Гал тогооны тавилга", "island": "Арал тавцан", "fridge": "Хөргөгч",
           "toilet": "Суултуур", "stall": "Ариун цэврийн кабин", "basin": "Угаалтуур", "bath": "Ванн", "shower": "Шүршүүр", "washer": "Угаалгын машин", "shelf": "Тавиур", "console": "Гутлын шүүгээ, толь", "plant": "Ургамал",
           "lamp": "Босоо гэрэл", "meeting": "Хурлын ширээ", "reception": "Ресепшний ширээ", "counter": "Бар тавцан", "rack": "Хувцасны өлгүүр", "gondola": "Дэлгүүрийн тавиур", "car": "Автомашин", "boiler": "Зуух, тоног төхөөрөмж",
           "stool": "Бар сандал", "cabinet": "Шүүгээ", "rug": "Хивс"}
FURN_L = re.compile(r"furn|тавилг|tavilg|мебел|mebel|sant|sanit|сантех|equip|plumb|kitchen|тоног|appl", re.I)
SYMB_L = re.compile(r"dim|axis|axes|grid|тэнхлэг|ось|оси|hatch|хэмжээс|text|anno|symb|note|level|title|tabl|part-type|column|cols|wall|хана|door|хаалга|wind|glaz|цонх|elec|lite|light|гэрэл|ceil|тааз|flor-(?!sant)|power", re.I)
NAMED = [(k, re.compile(r, re.I)) for k, r in (
    ("corner", r"corner.?sofa|sofa.?l\b"), ("sofa", r"sofa|couch|буйдан|buidan|диван|divan"), ("armchair", r"arm.?chair|кресл|fauteuil"), ("ochair", r"office.?chair|task.?chair"),
    ("chair", r"chair|сандал|sandal|стул|stul|seat"), ("bed", r"\bbed|_bed|bed_|ор\b|крова|krovat"), ("night", r"night|тумб|tumb"), ("wardrobe", r"wardrobe|closet|шүүгээ|shuugee|шкаф|shkaf"),
    ("toilet", r"toilet|\bwc|унитаз|unitaz|суултуур|suultuur"), ("bath", r"bath|ванн|vann"), ("shower", r"shower|душ|dush|шүршүүр"), ("basin", r"basin|lavat|sink|раковин|умывал|угаалтуур|ugaaltuur|мойк"),
    ("fridge", r"fridge|refrig|хөргөгч|холодильн"), ("kitchen", r"kitchen|кухн|плит|stove|cook|hob"), ("washer", r"wash|стирал"), ("car", r"\bcar\b|auto|машин"), ("tv", r"\btv\b|телевиз|зурагт"),
    ("plant", r"plant|tree|цветок|ургамал"), ("desk", r"desk|ажлын ширээ"), ("table", r"table|стол|ширээ|shiree"))]


# ---------- Дүрс ----------
def _pts(cx, cy, r, w, d, inset=0.0, step=0.09):
    """Эргүүлсэн тэгш өнцөгтийн дотор талын цэгүүд."""
    a, b = max(w / 2 - inset, 0.01), max(d / 2 - inset, 0.01)
    n, m = max(1, math.ceil(2 * a / step)), max(1, math.ceil(2 * b / step))
    co, si = math.cos(r), math.sin(r)
    for i in range(n + 1):
        u = -a + 2 * a * i / n
        for j in range(m + 1):
            v = -b + 2 * b * j / m
            yield cx + u * co - v * si, cy + u * si + v * co


class Side:
    """Өрөөний нэг хана: a чиг, v тэнхлэг, s өрөөний тал, p..q дотор талын урт, holes [төрөл, p, q, гадна]."""

    def __init__(self, a, v, s, p, q):
        self.a, self.v, self.s, self.p, self.q, self.holes, self.fin = a, v, s, p, q, [], None
        self.co, self.si = math.cos(a), math.sin(a)
        self.n = (-self.si * s, self.co * s)
        self.r = a + math.pi if s > 0 else a             # ханад нааж тавьсан тавилгын эргэлт

    L = property(lambda self: self.q - self.p)

    def at(self, u, off):
        v = self.v + self.s * off
        return u * self.co - v * self.si, u * self.si + v * self.co

    def uv(self, x, y):
        return x * self.co + y * self.si, (-x * self.si + y * self.co - self.v) * self.s

    def clear(self, a, b, kinds=("door", "pass"), pad=0.0):
        return all(h[0] not in kinds or b <= h[1] - pad or a >= h[2] + pad for h in self.holes)

    def solid(self):
        """Нүхгүй хамгийн урт хэсэг."""
        best, p = 0.0, self.p
        for h in sorted(self.holes, key=lambda h: h[1]) + [["", self.q, self.q, 0]]:
            best, p = max(best, h[1] - p), max(p, h[2])
        return best


class Room:
    def __init__(self, L, i):
        self.L, self.i, self.r = L, i, L.rooms[i]
        self.cells, self.area = self.r["cells"], self.r["area"]
        self.x0, self.y0 = L.box[:2]
        self.sides, self.items, self.used, self.keep, self.zones = [], [], set(), set(), []
        xs, ys = [c[0] for c in self.cells], [c[1] for c in self.cells]
        self.mid = self.xy(sum(xs) / len(xs), sum(ys) / len(ys))
        self.span = ((max(xs) - min(xs) + 1) * CELL, (max(ys) - min(ys) + 1) * CELL)
        self.open_ = None

    def c(self, x, y):
        return int((x - self.x0) / CELL + 1), int((y - self.y0) / CELL + 1)

    def xy(self, i, j):
        return self.x0 + (i - 0.5) * CELL, self.y0 + (j - 0.5) * CELL

    def doors(self):
        """Хаалганы өмнөх чөлөөт зай."""
        for s in self.sides:
            for k, p, q, *_ in s.holes:
                if k == "window":
                    continue
                w, d = q - p, max(0.8, min(1.0, q - p))
                x, y = s.at((p + q) / 2, d / 2)
                self.keep.update(self.c(*t) for t in _pts(x, y, s.r, w + 0.1, d))
                self.zones.append(self.c(*s.at((p + q) / 2, 0.45)))
        n = WALK
        self.open_ = {(i, j) for i, j in self.cells if all((i + a, j + b) in self.cells for a, b in ((n, 0), (-n, 0), (0, n), (0, -n), (n, n), (-n, n), (n, -n), (-n, -n)))}

    def fits(self, x, y, r, w, d, front=0.0, wall=0.14, step=0.09):
        for t in _pts(x, y, r, w, d, wall, step):
            t = self.c(*t)
            if t not in self.cells:
                return False
        for t in _pts(x, y, r, w, d, 0.05, step):
            t = self.c(*t)
            if t in self.used or t in self.keep:
                return False
        if front:
            fx, fy = x + math.sin(r) * (d + front) / 2, y - math.cos(r) * (d + front) / 2
            for t in _pts(fx, fy, r, w, front, 0.1):
                t = self.c(*t)
                if t not in self.cells or t in self.used:
                    return False
        return True

    def walk(self, x, y, r, w, d):
        """Тавилга тавьсны дараа бүх хаалга хоорондоо холбоотой, өрөөний ихэнх нь хүрэх боломжтой эсэх."""
        bad = {self.c(*t) for t in _pts(x, y, r, w + 0.4, d + 0.4)} | self.fat
        free = self.open_ - bad
        if not free:
            return False
        goal = [min(free, key=lambda c: abs(c[0] - z[0]) + abs(c[1] - z[1])) for z in self.zones] or [next(iter(free))]
        if any(abs(g[0] - z[0]) + abs(g[1] - z[1]) > 9 for g, z in zip(goal, self.zones)):
            return False
        todo, seen = [goal[0]], {goal[0]}
        while todo:
            i, j = todo.pop()
            for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if q in free and q not in seen:
                    seen.add(q)
                    todo.append(q)
        return all(g in seen for g in goal) and len(seen) > 0.6 * len(free)

    fat = frozenset()

    def add(self, k, x, y, r, w, d, h, z=0.0, solid=True, front=0.0, **o):
        it = {"k": k, "x": x, "y": y, "r": r, "w": w, "d": d, "h": h, "z": z, **o}
        self.items.append(it)
        if solid:
            self.used.update(self.c(*t) for t in _pts(x, y, r, w, d, 0.05))
            self.fat = self.fat | {self.c(*t) for t in _pts(x, y, r, w + 0.4, d + 0.4)}
            if front:
                self.keep.update(self.c(*t) for t in _pts(x + math.sin(r) * (d + front) / 2, y - math.cos(r) * (d + front) / 2, r, w, front, 0.12))
        return it

    # ---------- байрлал хайх ----------
    def along(self, w, d, h, front=0.5, score=lambda s, u: 0.0, sides=None, gap=0.02, step=0.1, tries=10, walk=True):
        """Ханын дагуух хамгийн сайн байрлал: (тал, u, x, y) эсвэл None. h > 0.85 бол цонх хаахгүй."""
        got = []
        for s in sides or self.sides:
            n = int((s.L - w - 0.04) / step + 1e-6)
            if s.L < w + 0.02:
                continue
            for k in range(n + 2):
                u = min(s.p + w / 2 + 0.02 + k * step, s.q - w / 2 - 0.02)
                if not s.clear(u - w / 2, u + w / 2, ("door", "pass"), 0.06) or h > 0.85 and not s.clear(u - w / 2, u + w / 2, ("window",)):
                    continue
                x, y = s.at(u, d / 2 + gap)
                if self.fits(x, y, s.r, w, d, front):
                    e = min(u - w / 2 - s.p, s.q - u - w / 2)
                    got.append((score(s, u) + (0.02 if e < 0.05 else 0), -len(got), s, u, x, y))
        got.sort(key=lambda g: g[:2], reverse=True)
        while got and tries:
            g = got[0]
            if not walk or self.walk(g[4], g[5], g[2].r, w, d):
                return g[2:]
            tries -= 1
            got = [q for q in got[1:] if q[2] is not g[2] or abs(q[3] - g[3]) > 0.25]
        return None

    def put(self, k, w, d, h, front=0.5, score=lambda s, u: 0.0, sides=None, **o):
        """Хэмжээнүүдээс (w: жагсаалт байж болно) эхний багтсаныг нь ханад нааж тавина."""
        for v in w if isinstance(w, (list, tuple)) else [w]:
            g = self.along(v, d, h, front, score, sides)
            if g:
                return self.add(k, g[2], g[3], g[0].r, v, d, h, front=min(front, 0.6), side=g[0], u=g[1], **o)
        return None

    def float_(self, w, d, score, turn=True, step=0.25, tries=8, pad=0.0):
        got = []
        base = self.sides[0].a if self.sides else 0.0
        cs = [self.xy(*c) for c in self.cells if c[0] % 2 == 0 and c[1] % 2 == 0]
        for x, y in cs:
            for r in ((base, base + math.pi / 2) if turn else (base,)):
                if self.fits(x, y, r, w + 2 * pad, d + 2 * pad, wall=0.05, step=0.6):      # эхлээд сийрэг, сонгосныг нь нягт шалгана
                    got.append((score(x, y, r), -len(got), x, y, r))
        got.sort(reverse=True)
        while got and tries:
            g = got[0]
            if not self.fits(*g[2:], w + 2 * pad, d + 2 * pad, wall=0.05):
                got = got[1:]
                continue
            if self.walk(g[2], g[3], g[4], w, d):
                return g[2:]
            tries -= 1
            got = [q for q in got[1:] if math.hypot(q[2] - g[2], q[3] - g[3]) > 0.4]
        return None

    def reach(self, x, y, n, far=14.0):
        """(x, y)-ээс n чигт өрөөний зах хүртэлх зай."""
        t = 0.2
        while t < far and self.c(x + n[0] * t, y + n[1] * t) in self.cells:
            t += CELL
        return t


# ---------- Хана ----------
def rooms_of(L):
    """Level → [Room], хана бүрийн дотор гадаргуутай."""
    out = [Room(L, i) for i in range(len(L.rooms))]
    lab = {c: r for r in out for c in r.cells}
    bars = [("wall", *w, None) for w in L.walls] + [(o[0], *o[1:6], o) for o in L.ops]
    box = []
    for k, a, p, q, v0, v1, _ in bars:
        t = math.radians(a)
        box.append((math.cos(t), math.sin(t), p, q, v0, v1))

    def solid(x, y):
        for co, si, p, q, v0, v1 in box:
            if p - 1e-6 <= x * co + y * si <= q + 1e-6 and v0 - 1e-6 <= -x * si + y * co <= v1 + 1e-6:
                return True
        return False
    runs = defaultdict(list)
    for k, a, p, q, v0, v1, op in bars:
        t = math.radians(a)
        for s, v in ((-1, v0), (1, v1)):
            side = Side(t, v, s, p, q)
            n = max(1, round((q - p) / CELL))
            cur, last = None, None
            for j in range(n + 1):
                u = p + (q - p) * (j + 0.5) / n if j < n else None
                rm = None
                if u is not None:
                    for off in (0.08, 0.16, 0.24):
                        x, y = side.at(u, off)
                        rm = lab.get(out[0].c(x, y)) if out else None
                        if rm:
                            break
                        if off < 0.1 and solid(x, y):
                            break
                if rm is not cur:
                    if cur:
                        runs[id(cur), round(a, 2) % 180, s].append([v, start, last, k, op, cur])
                    cur, start = rm, (u if j else p)
                last = q if j >= n - 1 else u
    for key, rs in runs.items():
        rs.sort(key=lambda r: r[1])
        lanes = []
        for v, p, q, k, op, rm in rs:
            for s in lanes:
                if abs(s.v - v) < 0.06 and -0.2 < p - s.q < (0.12 if k == "wall" else 0.2):
                    s.q = max(s.q, q)
                    break
            else:
                s = Side(math.radians(key[1]), v, key[2], p, q)
                lanes.append(s)
                rm.sides.append(s)
            if op:
                s.holes.append([k, p, q, op])
    for r in out:
        for s in r.sides:                                # төгсгөлийг булан хүртэл яг тааруулна
            for e in (0, 1):
                u, d = (s.q, 1) if e else (s.p, -1)
                if solid(*s.at(u, 0.05)):
                    while solid(*s.at(u, 0.05)) and (u - s.p > 0.1 if e else s.q - u > 0.1):
                        u -= d * 0.01
                else:
                    t = 0
                    while not solid(*s.at(u, 0.05)) and t < 0.3:
                        u += d * 0.01
                        t += 0.01
                    if t >= 0.3:
                        u = s.q if e else s.p
                if e:
                    s.q = u
                else:
                    s.p = u
        r.sides = [s for s in r.sides if s.L > 0.12]
        r.sides.sort(key=lambda s: -s.L)
        r.doors()
    return out


# ---------- Төрөл ----------
def kind_of(name):
    return next((k for k, rx in KINDS if rx.search(name)), None) if name else None


def kinds(rooms, use="apartment"):
    """Нэргүй өрөөг хэмжээ, цонх, хаалгаар нь таамаглана. Нэрлэснийг өөрчлөхгүй."""
    win = lambda r: sum(h[2] - h[1] for s in r.sides for h in s.holes if h[0] == "window")
    named = {kind_of(r.r["name"]) for r in rooms}
    office = use == "office" or bool(named & {"office", "meeting", "boss", "reception"})
    venue = "cafe" if "cafe" in named else "shop" if "shop" in named else None
    for r in rooms:
        r.kind, r.guess = kind_of(r.r["name"]), False
        if r.kind == "living" and not named & {"kitchen", "studio"} and r.area > 16 and not office and not venue:
            r.kind = "studio"                            # гал тогоогүй айл: зочны өрөөнд нь
        if r.kind == "hall" and r.area > 28 and win(r) > 2 and not office:
            r.kind = venue or "living"
    todo = [r for r in rooms if r.kind is None]
    have = lambda k: any(r.kind == k for r in rooms)
    for r in sorted(todo, key=lambda r: r.area):
        r.guess = True
        w, thin = win(r), min(r.span) < 1.7 and max(r.span) > 2.2 * min(r.span)
        n = len(r.zones)
        if r.area < 1.6:
            r.kind = "storage"
        elif n >= 3 and not w or thin and n >= 2:
            r.kind = "hall"
        elif r.area <= 9 and not w:
            r.kind = "bath" if not office and sum(q.kind in ("bath", "wc") for q in rooms) < 2 else "wc" if office and not have("wc") else "storage"
        elif office:
            r.kind = "office" if r.area > 14 else "boss"
        elif venue:
            r.kind = venue if r.area > 25 else "storage"
    rest = sorted((r for r in todo if r.kind is None), key=lambda r: -r.area)
    for r in rest:
        if not (have("living") or have("studio")):
            r.kind = "living" if have("kitchen") else "studio"
        else:
            r.kind = "bed" if r.area < 45 else "living"
    return rooms


# ---------- Зурагт байгаа тавилга ----------
def drawn(room, segs, marks):
    """Зурсан шугамыг бөөгнөрлөөр нь таньж тавилга болгоно. [(төрөл, x, y, r, w, d)] эсвэл [] (танихгүй бол)."""
    inside = [q for q in segs if room.c((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) in room.cells]
    par, bb = list(range(len(inside))), [(min(q[0], q[2]), min(q[1], q[3]), max(q[0], q[2]), max(q[1], q[3])) for q in inside]

    def top(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    order = sorted(range(len(bb)), key=lambda i: bb[i][0])
    e = 0.012
    for n, i in enumerate(order):
        for j in order[n + 1:n + 400]:
            if bb[j][0] > bb[i][2] + e:
                break
            if bb[j][1] < bb[i][3] + e and bb[i][1] < bb[j][3] + e:
                par[top(i)] = top(j)
    box = {}
    for i, b in enumerate(bb):
        t = top(i)
        o = box.get(t, b)
        box[t] = (min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3]))
    bs = [b for b in box.values() if max(b[2] - b[0], b[3] - b[1]) > 0.28]
    bs = [b for b in bs if not any(o is not b and o[0] - e <= b[0] and o[1] - e <= b[1] and o[2] + e >= b[2] and o[3] + e >= b[3] and o != b for o in bs)]
    out, lost = [], 0.0
    for b in sorted(bs, key=lambda b: -(b[2] - b[0]) * (b[3] - b[1])):
        x, y, X, Y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0], b[3] - b[1]
        hint = next((n for n, mb in marks if abs((mb[0] + mb[2]) / 2 - x) < 0.2 and abs((mb[1] + mb[3]) / 2 - y) < 0.2 and abs(mb[2] - mb[0] - X) < 0.4 and abs(mb[3] - mb[1] - Y) < 0.4), "")
        hint = next((k for k, rx in NAMED if rx.search(hint)), None)
        near = []                                        # (ханын хүртэлх зай, тал, урт, гүн)
        for s in room.sides:
            if abs(math.sin(2 * s.a)) > 0.02 or s.L < 0.3:
                continue
            u, v = s.uv(x, y)
            w, d = (X, Y) if abs(s.co) > 0.7 else (Y, X)
            if s.p - 0.1 < u < s.q + 0.1 and v - d / 2 < 0.2:
                near.append((round(v - d / 2, 2), s, w, d))
        got = _classify(room, X, Y, near, hint)
        if got and got[0] == "desk" and not got[1] and min(X, Y) > 1.15:     # нийлүүлсэн ажлын ширээнүүд
            r, w, d = (0.0, X, Y) if X >= Y else (math.pi / 2, Y, X)
            n = max(1, round(w / 1.4))
            for i in range(n):
                for e in (1, -1):
                    u, v = (i + 0.5) * w / n - w / 2, e * d / 4
                    out.append(("desk", x + u * math.cos(r) - v * math.sin(r), y + u * math.sin(r) + v * math.cos(r), r + (math.pi if e > 0 else 0), w / n - 0.02, d / 2 - 0.02))
        elif got:
            k, s, w, d = got
            out.append((k, x, y, s.r if s else (0.0 if X >= Y else math.pi / 2), w, d))
        elif X * Y > 0.09:
            lost += X * Y
    if not out or lost > 0.6 * sum(o[4] * o[5] for o in out) + 0.4:
        return []
    fix = [i for i, o in enumerate(out) if o[0] == "fridge"]
    kit = [o for o in out if o[0] == "kitchen"]
    for i in sorted(fix, key=lambda i: min([_gap(out[i], t) for t in kit] or [0]))[1:]:
        out[i] = ("armchair",) + out[i][1:]
    seat = next((o for o in out if o[0] in ("sofa", "corner")), None)
    tvs = [i for i, o in enumerate(out) if o[0] == "tv"]
    if seat and len(tvs) > 1:                              # буйдангийн өөд өөдөөс харсан нь зурагт
        best = min(tvs, key=lambda i: math.cos(out[i][3] - seat[3]) + 0.2 * math.hypot(out[i][1] - seat[1], out[i][2] - seat[2]))
        for i in tvs:
            if i != best:
                out[i] = ("shelf",) + out[i][1:]
    for i, o in enumerate(out):                            # сандалгүй урт ширээ гал тогоонд: арал тавцан
        if o[0] == "table" and room.kind in ("kitchen", "studio") and o[4] > 1.2 and not any(q[0] in ("chair", "stool") and _gap(q, o) < 0.45 for q in out):
            out[i] = ("island",) + o[1:]
    tabs = [o for o in out if o[0] in ("table", "desk", "meeting", "island", "counter")]
    for i, o in enumerate(out):                          # сандал ширээ рүүгээ харна
        if o[0] in ("chair", "stool", "ochair") and tabs:
            t = min(tabs, key=lambda t: _gap(o, t))
            c, s = math.cos(t[3]), math.sin(t[3])
            u, v = (o[1] - t[1]) * c + (o[2] - t[2]) * s, -(o[1] - t[1]) * s + (o[2] - t[2]) * c
            r = t[3] + ((0 if v > 0 else math.pi) if abs(v) - t[5] / 2 > abs(u) - t[4] / 2 else (-math.pi / 2 if u > 0 else math.pi / 2))
            out[i] = ("ochair" if t[0] == "desk" else o[0], *o[1:3], r, *o[4:])
    return out


def _gap(o, t):
    return math.hypot(o[1] - t[1], o[2] - t[2]) - max(t[4], t[5]) / 2


def _classify(room, X, Y, near, hint):
    """(төрөл, ар талын хана эсвэл None, урт, гүн)"""
    k, lo, hi = room.kind, min(X, Y), max(X, Y)
    near.sort(key=lambda q: q[0])
    deep = [q for q in near if q[3] >= q[2] - 0.02]        # богино талаараа ханад тулсан
    flat = [q for q in near if q[2] >= q[3] - 0.02]        # урт талаараа ханад тулсан
    B = lambda k, q: (k, q[1], q[2], q[3])
    side = near[0] if near else None
    if k == "office" and 1.15 < lo <= 1.75 and hi >= 1.25 and not hint:
        return "desk", None, hi, lo                        # өөд өөдөөсөө харсан ширээний эгнээ
    if hint:
        q = (deep if hint in ("bed", "toilet", "car") else flat) or near
        return B(hint, q[0]) if q else (hint, None, hi, lo)
    if k in ("bath", "wc", "laundry"):
        if 1.35 <= hi <= 2.0 and 0.62 <= lo <= 0.95 and flat:
            return B("bath", flat[0])
        if side and 0.72 <= lo and hi <= 1.35 and hi - lo < 0.35:
            return B("shower", side)
        if deep and 0.3 <= lo <= 0.5 and 0.62 <= hi <= 0.85:
            return B("toilet", deep[0])
        if flat and 0.35 <= lo <= 0.66 and 0.4 <= hi <= 2.6:
            return B("washer" if lo > 0.54 and hi < 0.68 else "basin", flat[0])
    if k in ("bed", "kids") or k == "studio" and room.area < 35 and lo > 1.3:
        if deep and 1.8 <= deep[0][3] <= 2.4 and 0.75 <= deep[0][2] <= 2.15:
            return B("bed", deep[0])
        if side and 1.8 <= side[3] <= 2.4 and 1.9 <= side[2] <= 3.3 and k == "bed":
            return B("bed", side)
        if side and hi <= 0.62 and lo >= 0.3:
            return B("night", side)
    if side and lo >= 0.33 and hi <= 0.62 and k not in ("kitchen", "studio") or not side and 0.32 <= lo and hi <= 0.66:
        return ("chair", None, lo, hi) if not side or k in ("dining", "meeting", "cafe", "office", "boss", "living") else B("night" if hi < 0.5 else "cabinet", side)
    if k in ("kitchen", "studio", "dining", "cafe") and flat and 0.5 <= flat[0][3] <= 0.75 and flat[0][2] >= 1.1:
        return B("kitchen", flat[0])
    if k in ("kitchen", "studio") and side and 0.5 <= lo and hi <= 0.85:
        return B("fridge", side)
    if k in ("living", "studio", "reception", "boss", "cafe", "hall"):
        if flat and 0.72 <= flat[0][3] <= 1.2 and 1.35 <= flat[0][2] <= 3.8:
            return B("sofa", flat[0])
        if side and 0.6 <= lo and hi <= 1.05:
            return B("armchair", side)
        if flat and 0.28 <= flat[0][3] <= 0.52 and flat[0][2] >= 1.0:
            return B("tv", flat[0]) if k in ("living", "studio") else B("cabinet", flat[0])
        if side and 1.3 <= lo and hi <= 3.8:
            return B("corner", side)
    if k == "garage" and 1.6 <= lo <= 2.3 and 3.6 <= hi <= 5.6:
        return ("car", None, lo, hi) if X <= Y else ("car", None, hi, lo)
    if flat and 0.25 <= flat[0][3] <= 0.72 and flat[0][2] >= 0.5:
        w = flat[0]
        return B("wardrobe" if w[3] > 0.45 and k in ("bed", "kids", "hall", "wardrobe") else "shelf" if k in ("storage", "wardrobe", "shop") else "cabinet", w)
    if k == "reception" and 0.45 <= lo <= 1.0 and 1.2 <= hi <= 3.6:
        return "reception", None, hi, lo
    if not side:
        if k in ("living", "studio") and lo <= 0.85 and hi <= 1.45 and room.area > 9:
            return ("coffee" if lo < 0.72 else "table", None, hi, lo)
        if k in ("office", "boss") and (0.55 <= lo <= 0.95 and hi <= 2.4 or k == "office" and 1.15 < lo <= 1.75):
            return ("desk", None, hi, lo)
        if k == "meeting" and hi >= 1.3 and lo >= 0.7:
            return ("meeting", None, hi, lo)
        if 0.55 <= lo <= 1.5 and hi <= 4.5:
            return ("table", None, hi, lo)
    elif k in ("office", "boss", "kids", "bed") and flat and 0.5 <= flat[0][3] <= 0.95 and 0.9 <= flat[0][2] <= 2.4:
        return B("desk", flat[0])
    return None


HEIGHT = {"sofa": 0.8, "corner": 0.8, "armchair": 0.8, "coffee": 0.38, "tv": 0.45, "bed": 1.1, "night": 0.48, "wardrobe": 2.4, "dresser": 0.8, "desk": 0.74, "chair": 0.82, "ochair": 1.0, "table": 0.75, "kitchen": 2.3, "island": 0.92,
          "fridge": 2.0, "toilet": 0.8, "stall": 2.0, "basin": 0.85, "bath": 0.58, "shower": 2.0, "washer": 0.86, "shelf": 2.0, "console": 0.9, "plant": 1.5, "lamp": 1.6, "meeting": 0.75, "reception": 1.1, "counter": 1.1, "rack": 1.5,
          "gondola": 1.5, "car": 1.5, "boiler": 1.7, "stool": 0.75, "cabinet": 0.9}


# ---------- Байрлуулах ----------
def _far_door(R, s, u, w=0.0):
    x, y = s.at(u, 0.3)
    return min([math.hypot(x - R.xy(*z)[0], y - R.xy(*z)[1]) for z in R.zones] or [3.0])


def _corner(s, u, w):
    return 1.0 if min(u - w / 2 - s.p, s.q - u - w / 2) < 0.08 else 0.0


def _kit_data(it, sinks=True):
    """Гал тогооны модуль: угаалтуур, плита, дээд шүүгээний хэсгүүд. Дотоод u тэнхлэгээр."""
    s, w = it["side"], it["w"]
    f = -1 if s.s > 0 else 1
    win = [sorted(((h[1] - it["u"]) * f, (h[2] - it["u"]) * f)) for h in s.holes if h[0] == "window"]
    a, b = -w / 2, w / 2
    it["fr"] = 0
    if sinks and w >= 2.3 and not it.get("nofr"):          # хөргөгч цонхгүй, буланд ойр үзүүрт
        near = [(-1, it["u"] * f - w / 2 - min(s.p * f, s.q * f)), (1, max(s.p * f, s.q * f) - it["u"] * f - w / 2)]
        for e, _ in sorted(near, key=lambda q: q[1]):
            c, d = (a, a + 0.62) if e < 0 else (b - 0.62, b)
            if all(q <= c or p >= d for p, q in win):
                it["fr"] = e
                a, b = (d, b) if e < 0 else (a, c)
                break
    run = b - a
    if sinks and run >= 1.1:
        lit = [max(a + 0.35, min(b - 0.35, (p + q) / 2)) for p, q in win if q > a and p < b]
        sink = lit[0] if lit else a + run * (0.28 if it["fr"] <= 0 else 0.72)
        spots = [u for u in (a + 0.35, b - 0.35, a + run * 0.72, a + run * 0.28) if abs(u - sink) >= 0.65 and all(q <= u - 0.3 or p >= u + 0.3 for p, q in win)]
        it["sink"] = round(sink, 2)
        it["stove"] = round(max(spots, key=lambda u: min(abs(u - sink), 1.3) - 0.2 * (min(u - a, b - u) < 0.36)), 2) if spots else None
    up, p = [], a
    for x, y in sorted(win) + [[b, b]]:
        if min(x, b) - 0.05 - p > 0.3:
            up.append([round(p, 2), round(min(x, b) - (0.05 if x < b else 0), 2)])
        p = max(p, y + 0.05)
    it["up"] = up


def _kitchen(R, lengths, corner=True):
    main = max(R.sides, key=lambda s: s.L, default=None)
    away = lambda s, u, w: 0.35 * _corner(s, u, w) + 0.1 * min(_far_door(R, s, u), 3) + (0.15 if s is main else 0) + 0.15 * any(h[0] == "window" for h in s.holes)
    it = None
    for w in lengths:
        g = R.along(w, 0.6, 0.8, 0.9, lambda s, u: away(s, u, w))
        if g:
            it = R.add("kitchen", g[2], g[3], g[0].r, w, 0.6, 2.3, front=0.8, side=g[0], u=g[1])
            break
    if not it:
        return None
    _kit_data(it)
    if corner and R.area >= 8 and it["w"] >= 1.8:          # Г хэлбэр: буланд нь залгана
        s, e = it["side"], None
        for t in R.sides:
            if t is s or abs(math.sin(t.a - s.a)) < 0.9:
                continue
            for u, d in ((s.p, -1), (s.q, 1)):
                if abs(it["u"] + d * it["w"] / 2 - u) < 0.08:
                    x, y = s.at(u, 0.0)
                    tu, tv = t.uv(x, y)
                    if abs(tv) < 0.12 and min(abs(tu - t.p), abs(tu - t.q)) < 0.15:
                        e = (t, 1 if abs(tu - t.p) < abs(tu - t.q) else -1, d)
        f = 1 if s.s < 0 else -1
        if e and it["fr"] != e[2] * f:
            t, z, _ = e
            for w in (2.4, 1.8, 1.2):
                u = t.p + 0.62 + w / 2 if z > 0 else t.q - 0.62 - w / 2
                x, y = t.at(u, 0.32)
                if t.p < u - w / 2 and u + w / 2 < t.q and t.clear(u - w / 2, u + w / 2, pad=0.06) and R.fits(x, y, t.r, w, 0.6, 0) and R.walk(x, y, t.r, w, 0.6):
                    k = R.add("kitchen", x, y, t.r, w, 0.6, 2.3, front=0.7, side=t, u=u, nofr=True)
                    _kit_data(k, False)
                    k["join"] = (-1 if z > 0 else 1) * (-1 if t.s > 0 else 1)
                    break
    return it


def _dining(R, near=None, seats=None, k="table"):
    n = seats or (8 if R.area > 32 else 6 if R.area > 16 else 4 if R.area > 9 else 2)
    for n in [v for v in (10, 8, 6, 4, 2) if v <= n]:
        w, d = {10: (2.8, 1.0), 8: (2.2, 0.95), 6: (1.7, 0.85), 4: (1.25, 0.8), 2: (0.75, 0.75)}[n]
        lit = [s.at((h[1] + h[2]) / 2, 1.4) for s in R.sides for h in s.holes if h[0] == "window"]

        def score(x, y, r):
            v = -0.12 * min([math.hypot(x - a, y - b) for a, b in lit] or [0])
            if near:
                g = math.hypot(x - near["x"], y - near["y"])
                v -= 0.35 * abs(g - 2.3)
            else:
                v -= 0.3 * math.hypot(x - R.mid[0], y - R.mid[1])
            return v
        for pad in (0.3, 0.0):
            g = R.float_(w, d + 1.15, score, pad=pad)
            if g:
                return _table(R, *g, w, d, n, k)
    return None


def _table(R, x, y, r, w, d, n, k="table", ch="chair"):
    t = R.add(k, x, y, r, w, d + 1.0, 0.75)
    t["d"] = d
    m = n // 2
    for i in range(m):
        u = (i + 0.5) * w / m - w / 2
        for e in (1, -1):
            v = e * (d / 2 + 0.14)
            R.add(ch, x + u * math.cos(r) - v * math.sin(r), y + u * math.sin(r) + v * math.cos(r), r + (0 if e > 0 else math.pi), 0.46, 0.5, 0.82, solid=False)
    if k == "table":
        R.add("pendant", x, y, r, w * 0.6, 0.3, 0.3, z=1.75, solid=False)
    return t


def _living(R, rest=True):
    """Буйдан, зурагт хоёрыг өөд өөдөөс нь харуулна."""
    best = None
    for tw, sw in ((2.2, 2.7), (1.8, 2.3), (1.5, 1.9)):
        if R.area < 14 and sw > 2.3:
            continue
        for s in R.sides:
            if s.L < tw + 0.1:
                continue
            for i in range(int((s.L - tw) / 0.2) + 1):
                u = min(s.p + tw / 2 + 0.02 + 0.2 * i, s.q - tw / 2 - 0.02)
                if not s.clear(u - tw / 2, u + tw / 2, pad=0.08) or not s.clear(u - 0.6, u + 0.6, ("window",)):
                    continue
                x, y = s.at(u, 0.22)
                if not R.fits(x, y, s.r, tw, 0.4, 0.3):
                    continue
                far = R.reach(*s.at(u, 0.0), s.n)
                for back, gap in ((True, far), (False, 4.2), (False, 3.7)):
                    if gap < 2.6 or back and gap > 5.4 or not back and far < gap + 0.9:
                        continue
                    sx, sy = s.at(u, gap - 0.47)
                    if not R.fits(sx, sy, s.r + math.pi, sw, 0.92, 0.3):
                        continue
                    v = (1.0 if back else 0.35) - 0.25 * abs(gap - 4.0) - 0.4 * abs(u - (s.p + s.q) / 2) / s.L + 0.12 * min(2.5, _far_door(R, s, u)) + (0 if s.clear(s.p, s.q, ("window",)) else -0.3) + 0.2 * sw
                    if R.kits:
                        v += 0.1 * min(4, min(math.hypot(sx - k["x"], sy - k["y"]) for k in R.kits))
                    if best is None or v > best[0]:
                        if R.walk(sx, sy, s.r, sw, 0.92):
                            best = (v, s, u, x, y, sx, sy, sw, tw, gap, back)
        if best:
            break
    if not best:                                          # зурагтгүй: ганц буйдан
        it = R.put("sofa", [2.3, 1.9, 1.5], 0.92, 0.8, 0.6, lambda s, u: s.solid() * 0.1 + 0.1 * _far_door(R, s, u))
        if it:
            _art(R, it)
        return it
    _, s, u, x, y, sx, sy, sw, tw, gap, back = best
    R.tvside = s
    R.add("tv", x, y, s.r, tw, 0.4, 0.45, side=s, u=u)
    n = s.n
    cor = 0
    if R.area > 20 and sw > 2.5:                          # булангийн буйдан: аль талд нь зай байна
        for e in (1, -1):
            cx, cy = sx - n[0] * 0.75 + s.co * e * (sw / 2 - 0.45), sy - n[1] * 0.75 + s.si * e * (sw / 2 - 0.45)
            if R.fits(cx, cy, s.r, 0.9, 0.75) and _free_mid(R, cx, cy, s, u) and R.walk(cx, cy, s.r, 0.95, 0.8):
                cor = -e if s.s < 0 else e                # дотоод x тэнхлэг дээрх тал
                R.used.update(R.c(*t) for t in _pts(cx, cy, s.r, 0.9, 0.75, 0.05))
                break
    sofa = R.add("corner" if cor else "sofa", sx, sy, s.r + math.pi, sw, 0.92, 0.8, e=cor, **({} if not back else {"backed": True}))
    fx, fy = s.at(u, gap - 0.94 - 0.75)
    room = gap - 0.94 - 0.42
    if room > 1.5:
        R.add("coffee", fx, fy, s.r, 1.1 if sw > 2 else 0.8, 0.6, 0.36)
    R.add("rug", fx, fy, s.r, min(sw + 0.7, 3.4), min(2.3, room + 0.3), 0.012, solid=False)
    if R.area > 17:
        for e in (1, -1):
            ax, ay = fx + s.co * e * (sw / 2 + 0.35), fy + s.si * e * (sw / 2 + 0.35)
            r = s.r + math.pi / 2 * (1 if (e > 0) == (s.s < 0) else -1) + math.pi
            r = min((r, r + math.pi), key=lambda q: (math.sin(q) * (fx - ax) - math.cos(q) * (fy - ay)) * -1)
            if R.fits(ax, ay, r, 0.78, 0.8) and R.walk(ax, ay, r, 0.78, 0.8):
                R.add("armchair", ax, ay, r, 0.78, 0.8, 0.8)
                break
    for e in (1, -1):
        lx, ly = sx + s.co * e * (sw / 2 + 0.28), sy + s.si * e * (sw / 2 + 0.28)
        if R.fits(lx, ly, s.r, 0.36, 0.36):
            R.add("lamp", lx, ly, s.r, 0.36, 0.36, 1.6)
            break
    if back:
        _art(R, sofa)
    if rest and R.area > 22:
        R.put("shelf", [2.4, 1.8, 1.2], 0.35, 2.0, 0.6, lambda q, v: 0.2 * _corner(q, v, 1.8) + 0.05 * _far_door(R, q, v) - (0.4 if q is s else 0), k2="book")
    return sofa


def _free_mid(R, x, y, s, u):
    return all(abs(s.uv(*R.xy(*z))[0] - s.uv(x, y)[0]) > 0.9 for z in R.zones) or not R.zones


def _art(R, it, n=None):
    """Тавилгын дээр ханын зураг."""
    x, y, r = it["x"], it["y"], it["r"]
    bx, by = x - math.sin(r) * it["d"] / 2, y + math.cos(r) * it["d"] / 2
    for s in R.sides:
        u, v = s.uv(bx, by)
        if v < 0.2 and s.p < u < s.q and abs(math.cos(s.r - r) - 1) < 0.01 and s.clear(u - 0.75, u + 0.75, ("window", "door", "pass")):
            ax, ay = s.at(u, 0.02)
            R.add("art", ax, ay, s.r, min(1.5, it["w"] * 0.6), 0.03, 0.75, z=1.25, solid=False, n=n or (2 if it["w"] > 1.8 else 1))
            return True
    return False


def _bed(R, sizes, h=1.1):
    for w in sizes:
        for night in ((0.98, 0.0) if w > 1.0 else (0.0,)):
            g = R.along(w + night, 2.08, 0.8, 0.45, lambda s, u: -0.8 * abs(u - (s.p + s.q) / 2) / s.L * (1 if w > 1 else -1) + 0.22 * min(3, _far_door(R, s, u)) - (0 if s.clear(u - w / 2, u + w / 2, ("window",)) else 0.45) + 0.05 * min(s.L, 4))
            if g:
                s, u, x, y = g
                it = R.add("bed", x, y, s.r, w, 2.08, h, front=0.45, side=s, u=u)
                R.bedside = s
                if night:
                    for e in (1, -1):
                        nx, ny = s.at(u + e * (w / 2 + 0.25), 0.22)
                        R.add("night", nx, ny, s.r, 0.45, 0.4, 0.48)
                R.add("rug", x + s.n[0] * 0.45, y + s.n[1] * 0.45, s.r, w + 1.1 if night else w + 0.5, 1.7, 0.012, solid=False)
                _art(R, it)
                return it
    return None


def _opposite(R, it, k, w, d, h, **o):
    """it-ийн өөд өөдөөс харсан ханад тавина."""
    a = it["side"]
    x, y = a.at(it["u"], 0.1)
    for s in R.sides:
        if abs(math.cos(s.r - a.r) + 1) < 0.01:
            u, _ = s.uv(x, y)
            for v in w:
                g = R.along(v, d, h, 0.35, lambda t, q: -abs(q - u), [s])
                if g and abs(g[1] - u) < 1.2:
                    return R.add(k, g[2], g[3], s.r, v, d, h, side=s, u=g[1], **o)
    return None


def _plant(R, n=1):
    for _ in range(n):
        lit = [s.at((h[1] + h[2]) / 2, 0.5) for s in R.sides for h in s.holes if h[0] == "window"]
        R.put("plant", [0.5], 0.5, 0.8, 0.0, lambda s, u: 1.0 * _corner(s, u, 0.5) - 0.12 * min([math.hypot(s.at(u, 0.3)[0] - a, s.at(u, 0.3)[1] - b) for a, b in lit] or [0]))


def _grid(R, w, d, make, gx, gy, limit=80, edge=0.9):
    """Ижил бүлгүүдийг эгнүүлж тавина. make(x, y, r). Илүү олон багтах чиглэлийг сонгоно."""
    if not R.sides:
        return 0
    base, best = R.sides[0].a, []
    us, vs = zip(*[(x * math.cos(base) + y * math.sin(base), -x * math.sin(base) + y * math.cos(base)) for x, y in (R.xy(*c) for c in list(R.cells)[::7])])
    for t in (0, 1):
        W, D = (w, d) if not t else (d, w)
        px, py = (gx, gy) if not t else (gy, gx)
        for off in ((0.0, 0.0), (0.5, 0.0), (0.0, 0.5), (0.5, 0.5)):
            got = []
            u = min(us) + edge * 0.6 + W / 2 + off[0] * px
            while u + W / 2 < max(us):
                v = min(vs) + edge * 0.6 + D / 2 + off[1] * py
                while v + D / 2 < max(vs):
                    x, y = u * math.cos(base) - v * math.sin(base), u * math.sin(base) + v * math.cos(base)
                    if R.fits(x, y, base + t * math.pi / 2, w + 0.4, d + 0.2, wall=0.05):
                        got.append((x, y, base + t * math.pi / 2))
                    v += D + py
                u += W + px
            if len(got) > len(best):
                best = got
    n = 0
    for x, y, r in best[:limit]:
        if R.walk(x, y, r, w, d):
            make(x, y, r)
            n += 1
    return n


def _pod(R, n=4):
    """Өөд өөдөөсөө харсан ажлын ширээ."""
    m = n // 2

    def make(x, y, r):
        c, s = math.cos(r), math.sin(r)
        R.used.update(R.c(*t) for t in _pts(x, y, r, 1.4 * m, 2.9, 0.05))
        R.fat = R.fat | {R.c(*t) for t in _pts(x, y, r, 1.4 * m + 0.4, 3.1)}
        for i in range(m):
            for e in (1, -1):
                u, v = (i - (m - 1) / 2) * 1.4, e * 0.37
                R.add("desk", x + u * c - v * s, y + u * s + v * c, r + (math.pi if e > 0 else 0), 1.38, 0.7, 0.74, solid=False, pc=True)
                v = e * 0.98
                R.add("ochair", x + u * c - v * s, y + u * s + v * c, r + (0 if e > 0 else math.pi), 0.6, 0.6, 1.0, solid=False)
    return make


def furnish(R, home=True):
    """Нэг өрөөний тавилга."""
    k, A = R.kind, R.area
    R.kits = []
    far = lambda s, u: 0.1 * _far_door(R, s, u)
    if k in ("living", "studio"):
        if k == "studio":
            it = _kitchen(R, [3.6, 3.0, 2.4, 1.8] if A > 24 else [3.0, 2.4, 1.8, 1.5])
            R.kits = [q for q in R.items if q["k"] == "kitchen"]
            if it and A > 38:
                s = it["side"]
                x, y = s.at(it["u"], 0.6 + 1.1 + 0.45)
                w = min(2.4, it["w"] - 0.6)
                if R.fits(x, y, s.r, w, 0.9 + 0.5) and R.walk(x, y, s.r, w, 1.3):
                    R.add("island", x, y, s.r, w, 0.9, 0.92)
                    R.kits.append(R.items[-1])
                    for i in range(int(w / 0.6)):
                        u = (i + 0.5) * w / int(w / 0.6) - w / 2
                        R.add("stool", x + s.co * u + s.n[0] * 0.6, y + s.si * u + s.n[1] * 0.6, s.r + math.pi, 0.4, 0.4, 0.75, solid=False)
        _living(R)
        if A > 17 and (k == "studio" or A > 30):
            _dining(R, R.kits[0] if R.kits else None)
        if A > 60:
            _lounge(R)
        _plant(R, 3 if A > 40 else 2 if A > 18 else 1)
    elif k == "kitchen":
        it = _kitchen(R, [4.2, 3.6, 3.0, 2.4, 1.8, 1.5] if A > 12 else [3.0, 2.4, 1.8, 1.5, 1.2])
        if A > 7:
            _dining(R, None, 4 if A < 14 else 6)
        if A > 14:
            _plant(R)
    elif k == "dining":
        _dining(R, None, 10 if A > 26 else None)
        R.put("dresser", [1.8, 1.4], 0.45, 0.8, 0.5, far)
        _plant(R)
    elif k == "bed":
        bed = _bed(R, [1.8, 1.6, 1.4, 0.9] if A > 13 else [1.6, 1.4, 0.9] if A > 8.5 else [1.2, 0.9])
        R.put("wardrobe", [3.0, 2.4, 1.8, 1.5, 1.2, 0.9] if A > 13 else [2.1, 1.8, 1.5, 1.2, 0.9], 0.6, 2.4, 0.6, lambda s, u: 0.4 * _corner(s, u, 1.8) - 0.3 * any(h[0] == "window" for h in s.holes))
        if bed and A > 11:
            _opposite(R, bed, "tv", [1.6, 1.2], 0.36, 0.45)
        if A > 16:
            R.put("armchair", 0.78, 0.8, 0.8, 0.3, lambda s, u: 0.5 * _corner(s, u, 0.78) + (0.4 if not s.clear(s.p, s.q, ("window",)) else 0))
        if A > 10:
            _plant(R)
    elif k == "kids":
        _bed(R, [0.9])
        if A > 15:
            _bed(R, [0.9])
        g = R.put("desk", [1.4, 1.2, 1.0], 0.6, 0.74, 0.7, lambda s, u: 0.5 * any(h[0] == "window" and h[1] < u < h[2] for h in s.holes) + far(s, u), pc=True)
        if g:
            s = g["side"]
            R.add("ochair", *s.at(g["u"], 0.95), s.r + math.pi, 0.55, 0.55, 1.0, solid=False)
        R.put("wardrobe", [1.8, 1.5, 1.2, 0.9], 0.6, 2.4, 0.6, lambda s, u: 0.4 * _corner(s, u, 1.5))
        R.put("shelf", [1.2, 0.8], 0.35, 1.2, 0.4, far, k2="book")
    elif k in ("bath", "wc"):
        if A > 8 and k == "wc" and not home:
            g = R.put("stall", [3.6, 2.7, 1.8, 0.9], 1.4, 2.0, 0.7, far)
            R.put("basin", [2.4, 1.8, 1.2, 0.8], 0.5, 0.85, 0.7, lambda s, u: -far(s, u))
        else:
            if k == "bath" and A > 2.6 or A > 4.5 and home:
                (A > 3.9 and R.put("bath", [1.7, 1.5], 0.75, 0.58, 0.45, lambda s, u: _corner(s, u, 1.7) + far(s, u) + (0.2 if s.L < 2.2 else 0))) or R.put("shower", [1.0, 0.9, 0.8], 0.9, 2.0, 0.4, lambda s, u: _corner(s, u, 0.9) + far(s, u))
            R.put("toilet", 0.4, 0.68, 0.8, 0.45, lambda s, u: 0.6 * min(1, _far_door(R, s, u) / 2) - 0.2 * (min(u - 0.2 - s.p, s.q - u - 0.2) < 0.15) - 0.2 * max(0, min(u - s.p, s.q - u) - 0.6)) if (home or k == "wc") else None
            R.put("basin", [1.2, 0.8, 0.6, 0.45] if A > 5 else [0.8, 0.6, 0.45, 0.4], 0.46 if A > 2.2 else 0.36, 1.0, 0.5, lambda s, u: -0.1 * _far_door(R, s, u))
            if home and A > 4.4:
                R.put("washer", 0.6, 0.6, 0.8, 0.5, lambda s, u: _corner(s, u, 0.6))
    elif k == "hall":
        if A > 2.6 and home:
            g = R.put("console", [1.2, 0.9, 0.7], 0.34, 1.0, 0.6, lambda s, u: -far(s, u) + 0.05 * s.solid())
            if A > 6:
                R.put("wardrobe", [2.1, 1.8, 1.5, 1.2], 0.6, 2.4, 0.7, lambda s, u: 0.4 * _corner(s, u, 1.8))
        elif not home and A > 8:
            R.put("sofa", [1.8], 0.8, 0.8, 0.7, far)
        _plant(R, 1 if A > 5 else 0)
    elif k in ("storage", "wardrobe"):
        for _ in range(4 if A > 7 else 2):
            if not R.put("wardrobe" if k == "wardrobe" else "shelf", [3.0, 2.4, 1.8, 1.5, 1.2, 0.9, 0.6], 0.55 if k == "wardrobe" else 0.4, 2.2, 0.6, lambda s, u: 0.3 * s.solid() + 0.3 * _corner(s, u, 1), **({"open": True} if k == "wardrobe" else {"k2": "box"})):
                break
    elif k == "laundry":
        R.put("boiler", 0.6, 0.6, 1.7, 0.6, lambda s, u: _corner(s, u, 0.6) + far(s, u))
        if home:
            R.put("washer", 0.6, 0.6, 0.86, 0.6, far)
        R.put("shelf", [1.5, 1.0, 0.7], 0.4, 2.0, 0.5, far, k2="box")
    elif k == "garage":
        cars = 0
        for n in range(3):
            g = R.float_(1.85, 4.5, lambda x, y, r: -math.hypot(x - R.mid[0], y - R.mid[1]) if not n else 0, step=0.4, pad=0.15)
            if not g:
                break
            R.add("car", *g, 1.85, 4.5, 1.45)
        R.put("shelf", [2.4, 1.8, 1.2], 0.4, 2.0, 0.3, far, k2="box")
    elif k == "office":
        R.put("shelf", [2.4, 1.6, 1.2], 0.4, 1.2, 0.6, far, k2="file")
        n = _grid(R, 2.8, 2.9, _pod(R, 4), 0.9, 0.5) if A > 26 else 0
        if not n:
            n = _grid(R, 1.4, 2.9, _pod(R, 2), 1.0, 0.9)
        if not n:
            _boss(R, small=True)
        _plant(R, 1 + (A > 30) + (A > 60))
    elif k == "boss":
        _boss(R)
        _plant(R)
    elif k == "meeting":
        long_, short = max(R.span), min(R.span)
        w, d = min(long_ - 2.2, 5.0), 1.3 if short > 3.6 else 1.0
        w = max(1.4, w)
        while w >= 1.2:
            g = R.float_(w, d + 1.2, lambda x, y, r: -math.hypot(x - R.mid[0], y - R.mid[1]) - 0.01 * r)
            if g:
                _table(R, *g, w, d, 2 * max(1, int(w / 0.75)), "meeting", "ochair")
                break
            w -= 0.4
        R.put("tv", [1.8, 1.4], 0.3, 0.45, 0.3, lambda s, u: -abs(u - (s.p + s.q) / 2) - 0.3 * s.L * (s.L > short + 0.5))
        _plant(R)
    elif k == "reception":
        _desk(R)
        R.put("sofa", [2.3, 1.8], 0.85, 0.8, 0.7, far)
        R.put("sofa", [1.8], 0.85, 0.8, 0.7, far)
        _plant(R, 2)
    elif k == "cafe":
        _bar(R)

        def make(x, y, r):
            _table(R, x, y, r, 0.75 if A < 40 else 1.25, 0.75, 2 if A < 40 else 4)
        _grid(R, 0.75 if A < 40 else 1.25, 1.75, make, 0.8, 0.8)
        _plant(R, 2 + (A > 50))
    elif k == "shop":
        _desk(R)
        for _ in range(int(A / 8) + 1):
            if not R.put("rack" if _ % 2 else "shelf", [2.4, 1.8, 1.2], 0.45, 2.0, 0.8, lambda s, u: 0.1 * s.solid(), k2="shop"):
                break
        _grid(R, 1.6, 0.9, lambda x, y, r: R.add("gondola", x, y, r, 1.6, 0.9, 1.3), 1.0, 1.1, 16)
        _plant(R)
    elif k == "balcony" and A > 2.5:
        R.put("armchair", 0.7, 0.7, 0.8, 0.2, far)
        _plant(R)


def _desk(R):
    s = R.along(2.0, 1.75, 0.8, 0.8, lambda s, u: 0.3 * s.solid() - abs(u - (s.p + s.q) / 2) / s.L)
    if s:
        s, u, x, y = s
        R.add("reception", *s.at(u, 1.35), s.r, 2.0, 0.7, 1.1, front=0.8)
        R.used.update(R.c(*t) for t in _pts(x, y, s.r, 2.0, 1.75, 0.05))
        R.add("ochair", *s.at(u, 0.75), s.r, 0.55, 0.55, 1.0, solid=False)
        R.add("art", *s.at(u, 0.02), s.r, 1.4, 0.03, 0.7, z=1.3, solid=False, n=1)


def _bar(R):
    for w in (5.0, 4.0, 3.0, 2.2):
        g = R.along(w, 2.2, 0.8, 0.9, lambda s, u: 0.2 * s.solid() + 0.05 * _far_door(R, s, u) - (0 if s.clear(u - w / 2, u + w / 2, ("window",)) else 0.8))
        if g:
            s, u, x, y = g
            R.used.update(R.c(*t) for t in _pts(x, y, s.r, w, 1.75, 0.05))
            R.add("shelf", *s.at(u, 0.2), s.r, w, 0.36, 2.0, k2="bottle", solid=False)
            R.add("counter", *s.at(u, 1.45), s.r, w, 0.65, 1.1)
            for i in range(int(w / 0.75)):
                q = (i + 0.5) * w / int(w / 0.75) - w / 2
                R.add("stool", *s.at(u + q, 2.05), s.r + math.pi, 0.4, 0.4, 0.75, solid=False)
            return


def _boss(R, small=False):
    w, d = (1.8, 0.85) if not small and R.area > 11 else (1.4, 0.7)
    g = R.along(w + 0.2, 2.0, 0.8, 0.8 if not small else 0.3, lambda s, u: -0.5 * abs(u - (s.p + s.q) / 2) / s.L + 0.2 * _far_door(R, s, u) - (0 if s.clear(u - w / 2, u + w / 2, ("window",)) else 0.15))
    if g:
        s, u, x, y = g
        R.used.update(R.c(*t) for t in _pts(x, y, s.r, w, 2.0, 0.05))
        R.add("desk", *s.at(u, 1.1 + d / 2), s.r + math.pi, w, d, 0.74, pc=True)
        R.add("ochair", *s.at(u, 0.75), s.r, 0.62, 0.62, 1.1, solid=False)
        if not small and R.area > 9:
            for e in (-0.45, 0.45):
                q = s.at(u + e, 1.1 + d + 0.35)
                if R.c(*q) in R.cells and R.c(*q) not in R.used:
                    R.add("chair", *q, s.r + math.pi, 0.5, 0.52, 0.82, solid=False)
    R.put("shelf", [2.0, 1.5, 1.0], 0.4, 1.9, 0.5, lambda s, u: 0.1 * _far_door(R, s, u), k2="file")
    if R.area > 16:
        R.put("sofa", [1.9, 1.5], 0.85, 0.8, 0.5, lambda s, u: 0.1 * s.solid())


def _lounge(R):
    """Том өрөөний үлдсэн хэсэгт хоёр дахь суудлын бүлэг."""
    for _ in range(2 if R.area > 90 else 1):
        g = R.float_(3.0, 2.8, lambda x, y, r: 0.0, pad=0.4)
        if not g:
            return
        x, y, r = g
        c, s = math.cos(r), math.sin(r)
        R.used.update(R.c(*t) for t in _pts(x, y, r, 3.0, 2.8, 0.05))
        R.fat = R.fat | {R.c(*t) for t in _pts(x, y, r, 3.2, 3.0)}
        P = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
        R.add("sofa", *P(0, 0.93), r, 2.3, 0.92, 0.8, solid=False)
        R.add("coffee", *P(0, -0.1), r, 1.1, 0.6, 0.36, solid=False)
        R.add("rug", *P(0, -0.1), r, 2.9, 2.2, 0.012, solid=False)
        for u in (-0.55, 0.55):
            R.add("armchair", *P(u, -1.0), r + math.pi, 0.78, 0.8, 0.8, solid=False)


# ---------- Өнгөлгөө ----------
def finish(R, pal):
    """Шал, хана бүрийн материал: [төрөл, өнгө]."""
    fl, wet, wall, k = list(pal["floor"][:2]), list(pal["wet"][:2]), list(pal["wall"][:2]), R.kind
    R.floor = {"garage": ["cement", "9A9892"], "balcony": wet, "laundry": wet, "storage": fl, "bath": wet, "wc": wet, "stairs": ["cement", "B9B4AA"]}.get(k, fl)
    if k in ("office", "meeting") and fl[0] == "plank":
        R.floor = ["carpet", "7C8287"]
    base = ["paint", wall[1]] if wall[0] in ("panel", "brick", "molding", "concrete") else wall
    for s in R.sides:
        s.fin = list(wet) if k in ("bath", "wc") else base
    if k in ("garage", "storage", "laundry", "stairs", "balcony", "bath", "wc"):
        return
    acc = getattr(R, "tvside", None) or getattr(R, "bedside", None)
    kit = next((i["side"] for i in R.items if i["k"] == "kitchen" and i.get("side")), None)
    if not acc and k in ("reception", "boss", "meeting", "cafe", "dining", "office", "living", "studio", "bed", "kids"):
        free = [s for s in R.sides if s is not kit and s.clear(s.p, s.q, ("window",))] or [s for s in R.sides if s is not kit]
        acc = max(free, key=lambda s: s.solid(), default=None)
    if acc and acc.L > 1.2:
        acc.fin = {"bed": ["wallpaper", _mix(pal["plaster"], pal["fabric"], 0.25)], "kids": ["wallpaper", _mix(pal["wall"][1], "8FB0BF", 0.35)], "cafe": ["brick", "A8745A"], "office": ["paint", _mix(pal["wall"][1], pal["fabric"], 0.5)]}.get(k, ["slat", pal["wood"]])
        if wall[0] in ("brick", "molding") and k != "kids":
            acc.fin = wall


def _mix(a, b, t):
    f = lambda h: [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(f(a), f(b)))


FIN_MN = {"plank": "Модон паркет", "herringbone": "Гацуур хээтэй паркет", "tile": "Керамогранит плита", "marble": "Гантиг хээтэй плита", "cement": "Өнгөлсөн цемент", "concrete": "Ил бетон", "carpet": "Хивсэнцэр", "paint": "Будаг", "plaster": "Гоёлын шавардлага",
          "slat": "Модон зурвас хавтан", "wallpaper": "Обой", "brick": "Чимэглэлийн тоосго", "molding": "Молдинг, будаг", "panel": "Модон хавтан"}


def build(L, use="apartment", style="scandinavian", furniture=True, segs=(), marks=()):
    """Level → [Room] тавилга, өнгөлгөөтэй. segs, marks: зурагт байгаа тавилгын шугам, блок."""
    pal = R3.PALETTE.get(style) or R3.PALETTE["scandinavian"]
    rooms = kinds(rooms_of(L), use)
    home = use != "office" and not any(r.kind in ("office", "meeting", "reception", "cafe", "shop") for r in rooms)
    for r in rooms:
        r.kits, r.drawn, r.shelf = [], False, "file" if r.kind in ("office", "boss", "meeting") else "box" if r.kind in ("storage", "laundry", "garage") else "shop" if r.kind == "shop" else "book"
        if furniture and r.sides:
            for k, x, y, a, w, d in sorted(drawn(r, segs, marks), key=lambda q: q[0] != "fridge") if r.kind != "stairs" else ():      # хөргөгч эхэлж: гал тогоонд хоёр дахийг нэмэхгүй
                r.drawn = True
                it = r.add(k, x, y, a, w, d, HEIGHT.get(k, 0.8))
                a = it["r"]
                s = next((s for s in r.sides if abs(math.cos(s.r - a) - 1) < 0.01 and s.uv(x, y)[1] - d / 2 < 0.2 and s.p - 0.05 < s.uv(x, y)[0] < s.q + 0.05), None)
                if s:
                    it["side"], it["u"] = s, s.uv(x, y)[0]
                if k == "kitchen":
                    if s:
                        it["nofr"] = any(q["k"] == "fridge" for q in r.items)
                        _kit_data(it, not any(q.get("sink") is not None for q in r.items[:-1]))
                    else:
                        it["k"] = "island"
                elif k == "shelf":
                    it["k2"] = r.shelf
                elif k == "tv" and s:
                    r.tvside = s
                elif k == "bed" and s:
                    r.bedside = s
                    _art(r, it)
                    if w > 2.2:                          # тумбатайгаа хамт бөөгнөрсөн
                        it["w"] = 1.8 if w > 2.6 else 1.6
                        for e in (1, -1):
                            r.add("night", *s.at(it["u"] + e * (it["w"] / 2 + 0.25), 0.22), s.r, 0.45, 0.4, 0.48)
                elif k in ("sofa", "corner"):
                    it["e"] = 1
                    _art(r, it)
                elif k == "table":
                    r.add("pendant", x, y, a, w * 0.6, 0.3, 0.3, z=1.75, solid=False)
                elif k == "desk":
                    it["pc"] = True
            _turn_desks(r)
            if r.drawn:
                _soften(r)
            if not r.drawn:
                furnish(r, home)
        finish(r, pal)
    return rooms, pal


def _soften(r):
    """Зурсан тавилгад хивс, ургамал нэмнэ. Байрлал өөрчлөхгүй."""
    if r.kind in ("living", "studio"):
        c, s = (next((q for q in r.items if q["k"] == k), None) for k in ("coffee", "sofa"))
        s = s or next((q for q in r.items if q["k"] == "corner"), None)
        if s and s["k"] == "sofa":
            x, y = (c["x"], c["y"]) if c else (s["x"] + math.sin(s["r"]) * 1.2, s["y"] - math.cos(s["r"]) * 1.2)
            r.add("rug", x, y, s["r"], min(s["w"] + 0.4, 3.0), 1.7, 0.012, solid=False)
    if r.kind == "bed":
        b = next((q for q in r.items if q["k"] == "bed"), None)
        if b:
            r.add("rug", b["x"] + math.sin(b["r"]) * 0.45, b["y"] - math.cos(b["r"]) * 0.45, b["r"], b["w"] + 1.0, 1.6, 0.012, solid=False)
    if r.kind in ("living", "studio", "bed", "office", "boss", "meeting", "cafe", "dining", "reception") and r.area > 10:
        _plant(r, 1 + (r.area > 40))


def _turn_desks(r):
    """Ширээний урд тал (дэлгэцийн эсрэг) сандал руугаа харна."""
    ch = [(q["x"], q["y"]) for q in r.items if q["k"] in ("chair", "ochair")]
    for q in r.items:
        if q["k"] == "desk" and ch and not q.get("side") and r.drawn:
            c = min(ch, key=lambda c: math.hypot(c[0] - q["x"], c[1] - q["y"]))
            if math.sin(q["r"]) * (c[0] - q["x"]) - math.cos(q["r"]) * (c[1] - q["y"]) < 0:
                q["r"] += math.pi


def export(rooms, pal, F, ang, rects):
    """web/rooms.js-ийн өгөгдөл. F: зураг → хуудасны (x, z), ang: эргэлт, rects(нүднүүд): тэгш өнцөгтүүд."""
    out, taken = [], set()
    cells = {c for r in rooms for c in r.cells}
    num = lambda v: round(v, 3)
    for r in rooms:
        big = set(r.cells)
        for _ in range(2):                                # шалыг ханын доогуур оруулна
            for i, j in list(big):
                for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if q not in cells and q not in taken:
                        big.add(q)
                        taken.add(q)
        items = []
        for it in r.items:
            x, z = F(it["x"], it["y"])
            o = {k: it[k] for k in ("e", "n", "fr", "sink", "stove", "up", "join", "pc", "open", "k2") if it.get(k) is not None}
            items.append([it["k"], num(x), num(z), num((it["r"] + ang) % (2 * math.pi)), num(it["w"]), num(it["d"]), num(it["h"]), num(it["z"])] + ([o] if o else []))
        sides, n = [], 0
        for s in sorted(r.sides, key=lambda s: round(math.degrees(math.atan2(-s.n[1], -s.n[0]) + ang) - 90) % 360 * -1 % 360):
            f = -1 if s.s > 0 else 1                      # өрөөний дотроос харахад зүүнээс баруун тийш
            a, b = (s.p, s.q) if f > 0 else (s.q, s.p)
            (x0, z0), (x1, z1) = F(*s.at(a, 0)), F(*s.at(b, 0))
            hs = [[{"window": 1, "door": 2, "pass": 3}[h[0]], *map(num, sorted(((h[1] - a) * f, (h[2] - a) * f))), num(h[3][3] - h[3][2]), int(r.L.outside(h[3]) is not None)] for h in s.holes]
            tag = ""
            if s.L >= 0.6:
                tag, n = "АБВГДЕЖИКЛМНПРСТУФ"[n % 18], n + 1
            sides.append({"p": [num(x0), num(z0), num(x1), num(z1)], "holes": hs, "fin": [*s.fin[:2], FIN_MN.get(s.fin[0], "Будаг")], "tag": tag})
        names = defaultdict(list)
        for it in r.items:
            if it["k"] in ITEM_MN and it["k"] != "rug":
                names[ITEM_MN[it["k"]]].append(tuple(round(it[k] * 100) * 10 for k in "wdh"))
        rows = []
        for nm, v in names.items():
            for q in sorted(set(v), reverse=True):
                rows.append([nm, " × ".join(map(str, q)), v.count(q)])
        out.append({"kind": r.kind, "floor": [*r.floor[:2], FIN_MN.get(r.floor[0], "Шал")], "rects": rects(big), "sides": sides, "items": items, "rows": rows, "drawn": int(r.drawn), "guess": int(r.guess)})
    return out
