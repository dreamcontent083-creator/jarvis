"""JARVIS: хэний ч зурсан AutoCAD планыг (DXF) уншиж хана, цонх, хаалга, өрөөг таниад хөтчөөр үздэг 3D барилга болгож босгоно.

"ene plang 3d bolgoj bosgo", "plan.dxf-iig 9 davhar bolgoj 3d bosgo". DWG, нээлттэй зургийг AutoCAD өөрөө DXF болгож өгнө (main.py).
Ханыг давхаргын нэрээр, нэр нь хэлэхгүй бол зэрэгцээ хос шугамаар таньдаг. Бүх хэмжээ метрээр.
"""
import json
import math
import re
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import jarvis_arch
import jarvis_cadroom
import jarvis_tower
import jarvis_web3d

CELL = 0.1                                  # өрөө, хүрээг олох торны нүд
T_MIN, T_MAX = 0.07, 0.72                   # ханын зузаан
UNITS = {1: 0.0254, 2: 0.3048, 4: 0.001, 5: 0.01, 6: 1.0, 14: 0.1}
WALL_L = re.compile(r"wall|hana|хана|стен|sten[ay]|қабырға|tuurga|туурга|partition|хамар|перегород|brick|тоосго|несущ|бетон|concrete", re.I)
WIN_L = re.compile(r"wind|glaz|tsonh|conh|цонх|окн|okn|vitraj|витраж", re.I)
DOOR_L = re.compile(r"door|haalga|хаалга|двер|dver", re.I)
SKIP_L = re.compile(r"dim|axis|axes|grid|тэнхлэг|tenhleg|ось|оси|разм|хэмжээс|hemjees|hatch|штрих|text|бичиг|title|frame|viewport|defpoints|furn|тавилг|tavilg|мебел|mebel|sanit|sant|strs|stair|сантех|equip|plumb|elec|цахилг|hvac|kitchen|tree|car|"
                    r"annot|anno|symb|level|roof|дээв|кровл|center|leader|sheet|stamp|штамп|hidden", re.I)
HATCH_L = re.compile(r"hatch|patt|штрих|fill", re.I)
AXIS_LT = re.compile(r"cent|dashdot|chain|осев|штрихпунк|axis|тэнхлэг|hidden|dash|пунктир|тасархай", re.I)
SKIP_BLOCK = re.compile(r"door|haalga|хаалга|двер|dver|wind|tsonh|цонх|окн|axis|title|frame|north|section|level|tag|mark|тэмдэг", re.I)
TAG = re.compile(r"[A-ZА-ЯЁӨҮ]{1,3}\s?-\s?\d{1,3}[a-zа-я]?")     # ханын, цонхны төрлийн тэмдэг: ХХ-1, Ц-2
CODE = re.compile(r"\d{1,3}(?:[.\-]\d{1,3})?")
FLOOR_T = re.compile(r"(?:(\d{1,2})\s*(?:-|–|…|\.\.)\s*)?(\d{1,2})\s*-?\s*(?:р|r|й|ый|ой|го|st|nd|rd|th)?\.?\s*(?:давх|davh|этаж|floor|flr)|(?:этаж|floor|давхар|level)\s*(\d{1,2})", re.I)
NOT_PLAN = re.compile(r"дээвр|deevr|кровл|roof|суурийн|фундамент|foundation|огтлол|ogtlol|разрез|section|фасад|facade|elevation|зангилаа|detail|узел|тааз|ceiling|потол", re.I)
ROOM_T = re.compile(r"өрөө|uruu|oroo|room|унтлаг|untlag|зочны|зал|гал тог|gal tog|кухн|kitch|коридор|corr|hall|хонгил|танхим|холл|вестиб|wc|ариун|ariun|угаал|ugaal|bath|ванн|сан\.?\s?уз|туалет|toilet|спальн|bed|гостин|living|столов|dining|"
                    r"оффис|office|кабинет|агуулах|склад|storage|stor|шат|stair|лестн|лифт|lift|elev|тагт|balcon|балкон|террас|тамбур|tambur|хувцас|гардероб|closet|ward|гараж|garage|паркинг|дэлгүүр|shop|үйлчилгээ|техник|электр|щит|прихож|үүд", re.I)
UPPER = 40


class CadError(Exception):
    """Хэрэглэгчид шууд хэлэх алдаа."""


# ---------- DXF ----------
def _pairs(path):
    raw = Path(path).read_bytes()
    if raw[:22] == b"AutoCAD Binary DXF\r\n\x1a\x00":
        raise CadError("Энэ нь binary DXF байна. AutoCAD-аас Save As хийхдээ энгийн \"DXF\" төрлийг сонгоорой.")
    head = raw[:20000].decode("latin-1")
    ver, page = re.search(r"\$ACADVER\s+1\s+AC(\d+)", head), re.search(r"\$DWGCODEPAGE\s+3\s+(\S+)", head)
    enc = "utf-8" if ver and int(ver.group(1)) >= 1021 else "cp" + page.group(1).lower().replace("ansi_", "") if page and page.group(1).upper().startswith("ANSI_") else "cp1251"
    try:
        lines = raw.decode(enc, "replace").splitlines()
    except LookupError:
        lines = raw.decode("cp1251", "replace").splitlines()
    out = []
    for i in range(0, len(lines) - 1, 2):
        try:
            out.append((int(lines[i]), lines[i + 1].strip()))
        except ValueError:
            continue
    if not any(c == 0 and v == "SECTION" for c, v in out[:20]):
        raise CadError("Энэ файл DXF биш эсвэл эвдэрсэн байна.")
    return out


def _text(s):
    s = re.sub(r"\\U\+([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), s)
    s = re.sub(r"\\P", " ", s)
    s = re.sub(r"\\[ACcFfHhQTWp][^;]*;|\\[LlOoKk]|%%[uoUO]|[{}]", "", s)
    s = re.sub(r"\\S([^;]*);", lambda m: m.group(1).replace("^", "/"), s)
    return re.sub(r"\s+", " ", s.replace("\\~", " ").replace("%%d", "°").replace("%%c", "Ø")).strip()


def _entities(rows):
    """[(төрөл, [(код, утга)])]. POLYLINE-ийн орой, төгсгөлийг өөрт нь нэгтгэнэ."""
    out, cur = [], None
    for c, v in rows:
        if c == 0:
            if v == "VERTEX" and out and out[-1][0] == "POLYLINE":
                cur = out[-1][1]
                cur.append((-1, ""))
                continue
            if v == "SEQEND":
                cur = []
                continue
            cur = []
            out.append((v, cur))
        elif cur is not None:
            cur.append((c, v))
    return out


def _num(v):
    try:
        return float(v)
    except ValueError:
        return 0.0


class Drawing:
    """segs: [x0, y0, x1, y1, давхарга], arcs: [cx, cy, r, эхлэл, төгсгөл, давхарга], texts: [x, y, бичвэр, өндөр], marks: блокийн [нэр, x, y]."""

    def __init__(self, path):
        rows = _pairs(path)
        self.inserts = []                                 # гол зургийн блок: [нэр, (4 булан)]
        self.segs, self.arcs, self.texts, self.marks, self.unit, self.off, self._table = [], [], [], [], 0, set(), None
        self.rings, self.thin = [], set()                 # тойрог (тэнхлэгийн дугаар байж болно), тасархай шугамтай давхарга
        self.blocks, sec, i, n = {}, None, 0, len(rows)
        parts = defaultdict(list)
        while i < n:
            if rows[i] == (0, "SECTION") and i + 1 < n:
                sec = rows[i + 1][1]
                i += 2
                continue
            if rows[i] == (0, "ENDSEC"):
                sec = None
            elif sec:
                parts[sec].append(rows[i])
            i += 1
        h = parts["HEADER"]
        for k, (c, v) in enumerate(h[:-1]):
            if v == "$INSUNITS":
                self.unit = int(_num(h[k + 1][1]))
        for t, d in _entities(parts["TABLES"]):
            if t == "LAYER":
                g = dict(d)
                if int(_num(g.get(70, "0"))) & 1 or _num(g.get(62, "7")) < 0:
                    self.off.add(g.get(2, ""))
                if AXIS_LT.search(g.get(6, "")) and not any(w.search(g.get(2, "")) for w in (WALL_L, WIN_L, DOOR_L)):
                    self.thin.add(g.get(2, ""))
        name, base, body = None, (0, 0), []
        for t, d in _entities(parts["BLOCKS"]):
            if t == "BLOCK":
                g = dict(d)
                name, base, body = g.get(2, ""), (_num(g.get(10, "0")), _num(g.get(20, "0"))), []
            elif t == "ENDBLK":
                self.blocks[name] = (base, body)
            else:
                body.append((t, d))
        self._add(_entities(parts["ENTITIES"]), (1, 0, 0, 1, 0, 0), None, 0)
        self._axes()
        if not self.segs:
            raise CadError("Зурагт шугам олдсонгүй. План нь Model хэсэгт байгаа эсэхийг шалгаарай.")

    def _add(self, ents, m, outer, depth):
        a, b, c, d, e, f = m
        P = lambda x, y: (a * x + c * y + e, b * x + d * y + f)
        k = math.sqrt(abs(a * d - b * c)) or 1e-9
        for t, rows in ents:
            g = {}
            for code, v in rows:
                g.setdefault(code, v)
            lay = g.get(8, "0")
            lay = outer if lay == "0" and outer else lay
            if lay in self.off or g.get(67) == "1" or g.get(60) == "1":
                continue
            lt = g.get(6, "ByLayer")
            if t in ("LINE", "LWPOLYLINE", "POLYLINE") and (lay in self.thin if lt.lower() == "bylayer" else AXIS_LT.search(lt)):
                continue                                  # тэнхлэг, далд шугам
            N = lambda code, d0=0.0: _num(g[code]) if code in g else d0
            s = -1 if N(230, 1) < 0 else 1
            if t == "LINE":
                self._seg(P(N(10), N(20)), P(N(11), N(21)), lay)
            elif t in ("LWPOLYLINE", "POLYLINE"):
                pts, bul, start = [], [], t == "LWPOLYLINE"
                for code, v in rows:
                    if code == -1:
                        start = True
                    elif not start:
                        continue
                    elif code == 10:
                        pts.append([s * _num(v), 0.0])
                        bul.append(0.0)
                    elif code == 20 and pts:
                        pts[-1][1] = _num(v)
                    elif code == 42 and bul:
                        bul[-1] = _num(v) * s
                if int(N(70)) & 1 and len(pts) > 2:
                    pts.append(pts[0])
                w = N(43) * k
                for p, q, u in zip(pts, pts[1:], bul):
                    if abs(u) < 1e-4:
                        self._seg(P(*p), P(*q), lay, w)
                    else:
                        self._bulge(P, p, q, u, lay, k)
            elif t in ("ARC", "CIRCLE"):
                x, y = P(s * N(10), N(20))
                if t == "CIRCLE":
                    self.rings.append((x, y, N(40) * k))
                else:
                    a0, a1 = math.radians(N(50)), math.radians(N(51))
                    p0, p1 = [P(s * (N(10) + N(40) * math.cos(q) * s), N(20) + N(40) * math.sin(q)) if s > 0 else P(-(N(10) + N(40) * math.cos(q)), N(20) + N(40) * math.sin(q)) for q in (a0, a1)]
                    self.arcs.append([x, y, N(40) * k, (a1 - a0) % (2 * math.pi), p0, p1, lay])
            elif t in ("TEXT", "MTEXT", "ATTRIB"):
                raw = "".join(v for code, v in rows if code in ((3, 1) if t == "MTEXT" else (1,)))
                just = t != "MTEXT" and 11 in g and (N(72) or N(73))
                x, y = P(N(11), N(21)) if just else P(N(10), N(20))
                if _text(raw):
                    self.texts.append([x, y, _text(raw), N(40) * k])
            elif t == "INSERT" and depth < 6:
                nm = g.get(2, "")
                if nm not in self.blocks or nm.startswith("*D"):
                    continue
                base, body = self.blocks[nm]
                sx, sy, r = N(41, 1) or 1, N(42, 1) or 1, math.radians(N(50))
                co, si = math.cos(r), math.sin(r)
                for i in range(max(1, int(N(70, 1)))):
                    for j in range(max(1, int(N(71, 1)))):
                        ox, oy = N(10) + (i * N(44)) * co - (j * N(45)) * si, N(20) + (i * N(44)) * si + (j * N(45)) * co
                        q = (sx * co, sx * si, -sy * si, sy * co, ox - base[0] * sx * co + base[1] * sy * si, oy - base[0] * sx * si - base[1] * sy * co)
                        if s < 0:
                            q = (-q[0], q[1], -q[2], q[3], -q[4], q[5])
                        mm = (a * q[0] + c * q[1], b * q[0] + d * q[1], a * q[2] + c * q[3], b * q[2] + d * q[3], a * q[4] + c * q[5] + e, b * q[4] + d * q[5] + f)
                        self.marks.append([nm + " " + lay, *P(ox * s, oy)])
                        n0, a0 = len(self.segs), len(self.arcs)
                        self._add(body, mm, lay, depth + 1)
                        box = [(x, y) for g_ in self.segs[n0:] for x, y in (g_[:2], g_[2:4])] + [p_ for g_ in self.arcs[a0:] for p_ in g_[4:6]]
                        if box and depth < 2:
                            xs, ys = [q_[0] for q_ in box], [q_[1] for q_ in box]
                            self.inserts.append([nm + " " + lay, [(min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys))]])
                        if len(self.segs) > 400000:
                            raise CadError("Зураг хэт том байна. Зөвхөн планаа тусад нь файл болгоод дахин оролдоорой.")

    def _axes(self):
        """Үргэлжилсэн шугамаар зурсан тэнхлэг: үзүүрт нь дугаарын тойрогтой урт шугам. Ханыг хоёр хуваадаг тул хасна."""
        ends = defaultdict(list)
        for i, q in enumerate(self.segs):
            for x, y in (q[:2], q[2:4]):
                ends[round(x, 6), round(y, 6)].append(i)
        size, drop = max((max(q[0], q[2]) for q in self.segs), default=0) - min((min(q[0], q[2]) for q in self.segs), default=0), set()
        tips = sorted((q[2 * e], i, e) for i, q in enumerate(self.segs) for e in (0, 1))
        for x, y, r in self.rings:
            if not 0 < r < size / 15:
                continue
            for _, i, e in tips[bisect_left(tips, (x - 1.15 * r,)):bisect_left(tips, (x + 1.15 * r,))]:
                q = self.segs[i]
                for a, b in ((q[2:4], q[:2]) if e else (q[:2], q[2:4]),):
                    L, d = math.hypot(b[0] - a[0], b[1] - a[1]), math.hypot(a[0] - x, a[1] - y)
                    if L > r and 0.9 * r < d < 1.15 * r and math.hypot(b[0] - x, b[1] - y) > d and abs((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) < 0.05 * r * L:
                        chain, at = [i], b                # богино сэтэрхий нь тэнхлэг рүү үргэлжилж болно
                        while True:
                            more = next((j for j in ends[round(at[0], 6), round(at[1], 6)] if j not in chain and self._along(self.segs[j], a, b)), None)
                            if more is None:
                                break
                            chain.append(more)
                            s = self.segs[more]
                            at = s[2:4] if math.hypot(s[0] - at[0], s[1] - at[1]) < 1e-5 else s[:2]
                        if sum(math.hypot(self.segs[j][2] - self.segs[j][0], self.segs[j][3] - self.segs[j][1]) for j in chain) > 6 * r:
                            drop.update(chain)
        if len(drop) >= 2:
            self.segs = [q for i, q in enumerate(self.segs) if i not in drop]

    @staticmethod
    def _along(q, a, b):
        L, M = math.hypot(b[0] - a[0], b[1] - a[1]), math.hypot(q[2] - q[0], q[3] - q[1])
        return M > 0 and abs((q[2] - q[0]) * (b[1] - a[1]) - (q[3] - q[1]) * (b[0] - a[0])) < 0.002 * L * M

    def _seg(self, p, q, lay, w=0.0):
        if abs(p[0] - q[0]) + abs(p[1] - q[1]) < 1e-9:
            return
        if w > 0:                                         # зузаантай полилиниэр зурсан хана: хоёр ирмэгээр
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            nx, ny = -(q[1] - p[1]) / L * w / 2, (q[0] - p[0]) / L * w / 2
            for s in (1, -1):
                self.segs.append([p[0] + s * nx, p[1] + s * ny, q[0] + s * nx, q[1] + s * ny, lay])
            return
        self.segs.append([p[0], p[1], q[0], q[1], lay])

    def _bulge(self, P, p, q, u, lay, k):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 1e-9:
            return
        ang, r = 4 * math.atan(abs(u)), L * (1 + u * u) / (4 * abs(u))
        mx, my, h = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (1 - u * u) / (4 * u)
        cx, cy = mx - (q[1] - p[1]) * h, my + (q[0] - p[0]) * h
        self.arcs.append([*P(cx, cy), r * k, ang, P(*p), P(*q), lay])

    def table(self):
        """Өрөөний жагсаалт (экспликаци): {дугаар: нэр}. Дугаарын баруун талд нэг мөрөнд байгаа нэр."""
        if self._table is None:
            self._table, rows = {}, defaultdict(list)
            for x, y, s, h in self.texts:
                rows[round(y / 0.25)].append((x, y, s, h))
            cols = defaultdict(list)
            for x, y, s, h in self.texts:
                if CODE.fullmatch(s):
                    near = [(q[0] - x, q[2]) for k in (-1, 0, 1) for q in rows.get(round(y / 0.25) + k, ()) if 0 < q[0] - x < 40 * max(h, 0.05) and abs(q[1] - y) < max(h, 0.05) * 0.7 and re.search(r"[^\W\d_]{2,}", q[2])]
                    if near:
                        cols[round(x / 0.4)].append((y, s, re.sub(r"[<>&]", "", min(near)[1]), max(h, 0.05)))
            groups = []                                   # нэг баганад дараалсан мөрүүд = нэг хүснэгт
            for q in cols.values():
                q.sort(reverse=True)
                for r in q:
                    if groups and groups[-1][-1] in q and groups[-1][-1][0] - r[0] < 6 * r[3]:
                        groups[-1].append(r)
                    else:
                        groups.append([r])
            hits = lambda g: len({r[1] for r in g if ROOM_T.search(r[2])}) - 2 * (len(g) - len({r[1] for r in g}))
            for g in sorted(groups, key=hits, reverse=True):
                for _, s, name, _ in g:
                    if g is max(groups, key=hits) and hits(g) > 0.45 * len(g) or ROOM_T.search(name):
                        self._table.setdefault(s, name)
        return self._table

    # ---------- нэгж, чиг ----------
    def metres(self):
        """Нэгж, эргэлтийг засаж бүгдийг метр болгоно. Нэгж буруу заасан зураг олон тул хаалганы нумаар шалгана."""
        xs, ys = [q[0] for q in self.segs], [q[1] for q in self.segs]
        ext = sorted(xs)[-1 - len(xs) // 50] - sorted(xs)[len(xs) // 50], sorted(ys)[-1 - len(ys) // 50] - sorted(ys)[len(ys) // 50]
        doors = [q[2] for q in self.arcs if 1.3 < q[3] < 1.85]
        best = None
        for u in (0.001, 1.0, 0.01, 0.1, 0.0254):
            hits = sum(0.55 <= r * u <= 1.3 for r in doors) / max(3, len(doors))
            size = max(ext) * u
            score = 3 * hits + (1.0 if UNITS.get(self.unit) == u else 0) + (1.5 if 6 <= size <= 400 else 0.4 if 3 <= size <= 1500 else -3)
            if best is None or score > best[0] + 1e-9:
                best = (score, u)
        u = best[1]
        turn = defaultdict(float)
        for x0, y0, x1, y1, lay in self.segs:
            turn[round(math.degrees(math.atan2(y1 - y0, x1 - x0)) % 90 * 2) % 180 / 2] += math.hypot(x1 - x0, y1 - y0) * (3 if WALL_L.search(lay) else 1)
        r = max(turn, key=turn.get)
        r = r - 90 if r > 45 else r
        near = [(math.degrees(math.atan2(y1 - y0, x1 - x0)) + 45) % 90 - 45 for x0, y0, x1, y1, _ in self.segs if math.hypot(x1 - x0, y1 - y0) * u > 1.5]
        near = [v for v in near if abs(v - r) < 0.4]
        r = -math.radians(sum(near) / len(near) if near else r)
        co, si = math.cos(r), math.sin(r)
        ox, oy = sorted(xs)[len(xs) // 2], sorted(ys)[len(ys) // 2]
        F = lambda x, y: (((x - ox) * co - (y - oy) * si) * u, ((x - ox) * si + (y - oy) * co) * u)
        self.segs = [[*F(q[0], q[1]), *F(q[2], q[3]), q[4]] for q in self.segs]
        self.arcs = [[*F(q[0], q[1]), q[2] * u, q[3], F(*q[4]), F(*q[5]), q[6]] for q in self.arcs]
        self.texts = [[*F(q[0], q[1]), q[2], q[3] * u] for q in self.texts]
        self.marks = [[q[0], *F(q[1], q[2])] for q in self.marks]
        self.inserts = [(n, [F(*p) for p in q]) for n, q in self.inserts]
        self.inserts = [(n, (min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q))) for n, q in self.inserts]
        self.scale = u
        return self


# ---------- Хана ----------
def _merge(iv, gap=0.0):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1] + gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _cut(iv, a, b):
    return [[p, q] for x, y in iv for p, q in ((x, min(y, a)), (max(x, b), y)) if q - p > 1e-6]


def _bundles(segs):
    """{(өнцөг°): {v: [[u0, u1], …]}} : ижил чигтэй, нэг шулуун дээрх шугамууд."""
    dirs = defaultdict(list)
    for x0, y0, x1, y1, *_ in segs:
        a = math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180
        a = round(a * 2) / 2 % 180
        r = math.radians(a)
        co, si = math.cos(r), math.sin(r)
        u0, u1, v = x0 * co + y0 * si, x1 * co + y1 * si, (-(x0 + x1) * si + (y0 + y1) * co) / 2
        dirs[a].append((v, min(u0, u1), max(u0, u1)))
    out = {}
    for a, q in dirs.items():
        q.sort()
        rows, key = {}, None
        for v, u0, u1 in q:
            if key is None or v - key > 0.004:
                key = v
                rows[key] = []
            rows[key].append((u0, u1))
        out[a] = {v: _merge(iv, 0.003) for v, iv in rows.items()}
    return out


def _windows(segs):
    """Ханын хоёр нүүрний хооронд ижил урттай шугамууд: цонхны тэмдэг. [(өнцөг, u0, u1, v0, v1)]"""
    out, faces = [], _bundles(segs)
    ends = defaultdict(list)
    for x0, y0, x1, y1, lay in segs:
        a = round(math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180 * 2) / 2 % 180
        r = math.radians(a)
        co, si = math.cos(r), math.sin(r)
        u0, u1 = sorted((x0 * co + y0 * si, x1 * co + y1 * si))
        if 0.35 <= u1 - u0 <= 7:
            ends[a, round(u0 / 0.05), round(u1 / 0.05)].append(((-(x0 + x1) * si + (y0 + y1) * co) / 2, u0, u1, bool(WIN_L.search(lay))))
    for (a, p, q), one in ends.items():
        u0, u1 = one[0][1:3]
        near = sorted({x for i in (-1, 0, 1) for j in (-1, 0, 1) for x in ends.get((a, p + i, q + j), ()) if abs(x[1] - u0) < 0.045 and abs(x[2] - u1) < 0.045})
        cover = sorted(v for v, iv in faces[a].items() if any(c <= u0 + 0.05 and d >= u1 - 0.05 for c, d in iv))
        i = 0
        while i < len(near):
            j = i
            while j + 1 < len(near) and near[j + 1][0] - near[i][0] <= 0.62 and near[j + 1][0] - near[j][0] < 0.42:
                j += 1
            lo, hi, lines = near[i][0], near[j][0], {round(x[0], 3) for x in near[i:j + 1]}
            low, high = [v for v in cover if lo - 0.45 < v < lo - 0.02], [v for v in cover if hi + 0.02 < v < hi + 0.45]
            if hi - lo < 0.3 and low and high and high[0] - low[-1] <= 0.62 and (hi - lo < 0.15 or len(lines) > 2):       # нүүрний шугам нь тасраагүй
                lo, hi = low[-1], high[0]
                lines |= {lo, hi}
            vs = sorted(lines)
            steps = [y - x for x, y in zip(vs, vs[1:])]
            sure = len(lines) >= 4 or len(lines) == 3 and any(x[3] for x in near[i:j + 1])
            if (sure or len(lines) == 3 and u1 - u0 <= 3.6) and 0.07 <= hi - lo and not (min(steps) > 0.215 and max(steps) - min(steps) < 0.02):       # жигд гишгүүр биш
                out.append((a, u0, u1, lo, hi))
            i = j + 1
    got = []
    for w in sorted(set(out), key=lambda w: (w[0], w[3] - w[4], w[1])):          # давхардсаныг хасна
        if not any(w[0] == g[0] and w[1] > g[1] - 0.06 and w[2] < g[2] + 0.06 and w[3] > g[3] - 0.06 and w[4] < g[4] + 0.06 for g in got):
            got.append(w)
    return got


def _pairup(rows, bans):
    """Нэг чигийн шугамуудыг ойр хосоор нь хана болгоно. Шугамын хэсэг бүр нэг л ханад орно."""
    left = {}
    for v, iv in rows.items():
        for p, q, v0, v1 in bans:
            if v0 - 0.004 <= v <= v1 + 0.004:
                iv = _cut(iv, p + 0.01, q - 0.01)
        if iv:
            left[v] = [list(x) for x in iv]
    vs = sorted(left)
    cand = [(w - v, v, w) for i, v in enumerate(vs) for w in vs[i + 1:i + 60] if T_MIN <= w - v <= T_MAX]
    out = []
    for t, v, w in sorted(cand):
        for a, b in list(left[v]):
            for c, d in list(left[w]):
                p, q = max(a, c), min(b, d)
                if q - p < max(0.12, 0.35 * t):
                    continue
                left[v], left[w] = _cut(left[v], p, q), _cut(left[w], p, q)
                out.append([p, q, v, w])
    return out


def _stairs(rows):
    """Гишгүүрийн шугам: жигд 0.22-0.36 м алхамтай 4+ зэрэгцээ."""
    vs, bad = sorted(rows), set()
    for i, v in enumerate(vs):
        run = [v]
        for w in vs[i + 1:]:
            s = w - run[-1]
            if s > 0.37:
                break
            if s >= 0.22 and (len(run) < 2 or abs(s - (run[1] - run[0])) < 0.012):
                run.append(w)
        if len(run) >= 5:
            bad.update(run)
    return bad


def _is_leaf(w, arcs):
    """Ханатай зэрэгцээ онгойсон хаалганы хавтас цонхны тэмдэг шиг харагддаг."""
    r = math.radians(w[0])
    co, si = math.cos(r), math.sin(r)
    for x, y, rad, ang, *_ in arcs:
        u, v = x * co + y * si, -x * si + y * co
        if 1.3 < ang < 1.85 and abs(rad - (w[2] - w[1])) < 0.12 and w[3] - 0.1 < v < w[4] + 0.1 and min(abs(u - w[1]), abs(u - w[2])) < 0.15:
            return True
    return False


def walls(dr):
    """[(өнцөг, u0, u1, v0, v1)], цонхны тэмдгүүд."""
    use = [q for q in dr.segs if not SKIP_L.search(q[4]) or WALL_L.search(q[4]) and not HATCH_L.search(q[4])]
    named = [q for q in use if WALL_L.search(q[4]) and not HATCH_L.search(q[4]) and not WIN_L.search(q[4]) and not DOOR_L.search(q[4])]
    wins = [w for w in _windows(use) if not _is_leaf(w, dr.arcs)]

    def find(segs, strict):
        out = []
        for a, rows in _bundles(segs).items():
            bad = _stairs(rows) if not strict else ()
            bans = [(w[1], w[2], w[3], w[4]) for w in wins if w[0] == a]
            out += [(a, *q) for q in _pairup({v: iv for v, iv in rows.items() if v not in bad}, bans)]
        return out
    got = find(named, True) if named else []
    if sum(q[2] - q[1] for q in got) < 12:
        by = defaultdict(list)
        for q in use:
            if not WIN_L.search(q[4]) and not DOOR_L.search(q[4]):
                by[q[4]].append(q)
        score = {}
        for lay, segs in by.items():
            w = find(segs, False)
            total = sum(math.hypot(q[2] - q[0], q[3] - q[1]) for q in segs)
            good = sum(q[2] - q[1] for q in w if 0.08 <= q[4] - q[3] <= 0.66)
            score[lay] = good * min(1.0, 2 * good / max(total, 1e-6) + 0.25)
        if not score or max(score.values()) < 4:
            raise CadError("Энэ зургаас хана таньж чадсангүй. Хана нь хоёр зэрэгцээ шугамаар зурагдсан, план нь Model хэсэгт байх хэрэгтэй.")
        top = max(score.values())
        got = find([q for lay, segs in by.items() if score[lay] >= 0.25 * top for q in segs], False)
    return got, wins


def _box(w):
    a, u0, u1, v0, v1 = w
    r = math.radians(a)
    co, si = math.cos(r), math.sin(r)
    return [(u * co - v * si, u * si + v * co) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]


def _bbox(ws):
    p = [q for w in ws for q in _box(w)]
    return [min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)]


def _groups(ws, reach=1.6):
    """Ойролцоо ханануудыг бүлэглэнэ: зураг бүр (давхар, огтлол) тусдаа бүлэг болно."""
    par = list(range(len(ws)))

    def top(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    bb, grid = [_bbox([w]) for w in ws], defaultdict(list)
    for i, b in enumerate(bb):
        for gx in range(int((b[0] - reach) // 4), int((b[2] + reach) // 4) + 1):
            for gy in range(int((b[1] - reach) // 4), int((b[3] + reach) // 4) + 1):
                grid[gx, gy].append(i)
    for v in grid.values():
        for x, i in enumerate(v):
            for j in v[x + 1:]:
                if top(i) != top(j) and bb[i][0] - reach < bb[j][2] and bb[j][0] - reach < bb[i][2] and bb[i][1] - reach < bb[j][3] and bb[j][1] - reach < bb[i][3]:
                    par[top(i)] = top(j)
    out = defaultdict(list)
    for i, w in enumerate(ws):
        out[top(i)].append(w)
    return list(out.values())


# ---------- Нэг давхар ----------
class Level:
    def __init__(self, ws, dr, wins):
        b = _bbox(ws)
        pad = 1.0
        self.box = (b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad)
        x0, y0, x1, y1 = self.box
        inside = lambda x, y, m=0.0: x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m
        self.segs = [q for q in dr.segs if inside(q[0], q[1]) and inside(q[2], q[3])]
        self.arcs = [q for q in dr.arcs if inside(q[0], q[1])]
        self.texts = [q for q in dr.texts if inside(q[0], q[1])]
        self.marks = [q for q in dr.marks if inside(q[1], q[2]) and (DOOR_L.search(q[0]) or WIN_L.search(q[0]))]
        self.wins = [w for w in wins if inside(*_box(w)[0]) and inside(*_box(w)[2])]
        self.blocks = [q for q in dr.inserts if inside(q[1][0], q[1][1]) and inside(q[1][2], q[1][3]) and not SKIP_BLOCK.search(q[0])]
        self.table = dr.table()
        self.walls, self.ops = self._openings(self._join(ws))
        self._corners()
        self._cells()

    def _join(self, ws):
        """Нэг шулуун дээрх, ижил зузаантай хэсгүүдийг жижиг завсраар нь залгана (хөндлөн хана залгасан газар)."""
        rows = defaultdict(list)
        for a, u0, u1, v0, v1 in ws:
            rows[a].append([u0, u1, v0, v1])
        out = []
        for a, q in rows.items():
            q.sort(key=lambda w: (w[2], w[0]))
            lanes = []
            for w in q:
                lane = next((x for x in lanes if abs(x[2] - w[2]) < 0.025 and abs(x[3] - w[3]) < 0.025), None)
                if lane is None:
                    lanes.append([a, [], w[2], w[3]])
                    lane = lanes[-1]
                lane[1].append((w[0], w[1]))
            out += [[a, _merge(iv, 0.02), v0, v1] for a, iv, v0, v1 in lanes]
        return out

    def _filled(self, a, p, q, v0, v1):
        """Завсарт ханын дагуу шугам (цонхны тэмдэг) байгаа эсэх."""
        r = math.radians(a)
        co, si = math.cos(r), math.sin(r)
        iv = []
        for x0, y0, x1, y1, lay in self.segs:
            vv = (-x0 * si + y0 * co, -x1 * si + y1 * co)
            if abs(vv[0] - vv[1]) < 0.01 and v0 - 0.12 <= vv[0] <= v1 + 0.12 and not SKIP_L.search(lay):
                u = sorted((x0 * co + y0 * si, x1 * co + y1 * si))
                if u[1] > p and u[0] < q:
                    iv.append((max(p, u[0]), min(q, u[1])))
        return sum(d - c for c, d in _merge(iv, 0.03)) / max(q - p, 1e-6) > 0.65

    def _arc(self, mid, w):
        for cx, cy, r, ang, p, q, _ in self.arcs:
            if 0.5 <= r <= 1.5 and 0.9 < ang < 1.9 and min(math.hypot(x - mid[0], y - mid[1]) for x, y in ((cx, cy), p, q)) < w / 2 + 0.22 and math.hypot(cx - mid[0], cy - mid[1]) < w / 2 + 0.5:
                return True
        return False

    def _mark(self, rx, mid, w):
        return any(rx.search(n) and math.hypot(x - mid[0], y - mid[1]) < w / 2 + 0.4 for n, x, y in self.marks)

    def _openings(self, lanes):
        out, ops = [], []
        for a, iv, v0, v1 in lanes:
            r = math.radians(a)
            co, si = math.cos(r), math.sin(r)
            t, v = v1 - v0, (v0 + v1) / 2
            keep = [list(iv[0])]
            for p, q in iv[1:]:
                g0, g1 = keep[-1][1], p
                w, mid = g1 - g0, (((g0 + g1) / 2) * co - v * si, ((g0 + g1) / 2) * si + v * co)
                door = w <= 3.2 and (self._arc(mid, w) or self._mark(DOOR_L, mid, w))
                sym = any(x[0] == a and x[1] < g1 - 0.1 and x[2] > g0 + 0.1 and x[3] < v1 + 0.1 and x[4] > v0 - 0.1 for x in self.wins)
                kind = "door" if door else "window" if w >= 0.35 and w <= 8 and (sym or self._mark(WIN_L, mid, w) or self._filled(a, g0, g1, v0, v1) and t > 0.15) else \
                    "wall" if w < 0.75 and self._crossed(a, g0, g1, v0, v1, lanes) or w < 0.3 else "door" if 0.6 <= w <= 1.15 else "pass" if w <= 2.6 else None
                if kind == "wall":
                    keep[-1][1] = q
                    continue
                if kind:
                    ops.append([kind, a, g0, g1, v0, v1])
                keep.append([p, q])
            out += [[a, p, q, v0, v1] for p, q in keep]
        # ханын төгсгөлгүй газар таарсан цонх: булангаас булан хүртэл
        for w in self.wins:
            a, p, q, v0, v1 = w
            if not any(o[0] == "window" and o[1] == a and o[2] < q - 0.1 and o[3] > p + 0.1 and o[4] < v1 + 0.15 and o[5] > v0 - 0.15 for o in ops):
                ends = [x for x in out if x[0] == a and x[3] < v1 + 0.05 and x[4] > v0 - 0.05 and (abs(x[2] - p) < 0.12 or abs(x[1] - q) < 0.12)]
                if ends:
                    ops.append(["window", a, p, q, min(ends[0][3], v0), max(ends[0][4], v1)])
        self._corner_doors(out, ops)
        return [w for w in out if w[2] - w[1] > 0.04], ops

    def _corner_doors(self, out, ops):
        """Буланд тулсан хаалга: нэг талд нь ханын үлдэгдэлгүй тул завсар болж харагддаггүй. Нумаар нь олно."""
        for x, y, rad, ang, e0, e1, _ in self.arcs:
            if not (0.55 <= rad <= 1.3 and 1.3 < ang < 1.85):
                continue
            for a, w0, w1, v0, v1 in list(out):
                r = math.radians(a)
                co, si = math.cos(r), math.sin(r)
                uv = lambda q: (q[0] * co + q[1] * si, -q[0] * si + q[1] * co)
                h, tips = uv((x, y)), [uv(e0), uv(e1)]
                t = next((t for t in tips if abs(t[1] - h[1]) < 0.06), None)
                if t is None or not v0 - 0.12 <= h[1] <= v1 + 0.12:
                    continue
                p, q = sorted((h[0], t[0]))
                if min(abs(w1 - p), abs(w0 - q)) > 0.1 or any(b[0] == a and b[3] < v1 and b[4] > v0 and min(b[2], q) - max(b[1], p) > 0.15 for b in out) or any(
                        o[1] == a and o[4] < v1 + 0.1 and o[5] > v0 - 0.1 and min(o[3], q) - max(o[2], p) > 0.15 for o in ops):
                    continue
                away = tips[0] if tips[1] is t else tips[1]     # хаалтай үеийн үзүүр нь өөр нүхэнд таарч байвал энэ нь зүгээр онгорхой хавтас
                shut = (away[0] * co - away[1] * si, away[0] * si + away[1] * co)
                if any(all(min(math.hypot(z[0] - b[0], z[1] - b[1]) for b in _box(o[1:])) < 0.25 for z in ((x, y), shut)) for o in ops):
                    continue
                cross = lambda u: any(b[0] != a and b[1] <= (u * co - (v0 + v1) / 2 * si) * math.cos(math.radians(b[0])) + (u * si + (v0 + v1) / 2 * co) * math.sin(math.radians(b[0])) <= b[2]
                                      and b[3] <= -(u * co - (v0 + v1) / 2 * si) * math.sin(math.radians(b[0])) + (u * si + (v0 + v1) / 2 * co) * math.cos(math.radians(b[0])) <= b[4] for b in out)
                while q - p > 0.5 and cross(p + 0.02):
                    p += 0.02
                while q - p > 0.5 and cross(q - 0.02):
                    q -= 0.02
                ops.append(["door", a, p, q, v0, v1])
                break

    def _crossed(self, a, p, q, v0, v1, lanes):
        """Завсарт өөр чигийн хана ирж тулсан эсэх."""
        r = math.radians(a)
        co, si = math.cos(r), math.sin(r)
        c = ((p + q) / 2 * co - (v0 + v1) / 2 * si, (p + q) / 2 * si + (v0 + v1) / 2 * co)
        for b, iv, w0, w1 in lanes:
            if b == a:
                continue
            s = math.radians(b)
            v, u = -c[0] * math.sin(s) + c[1] * math.cos(s), c[0] * math.cos(s) + c[1] * math.sin(s)
            if w0 - 0.1 <= v <= w1 + 0.1 and any(x - 0.8 <= u <= y + 0.8 for x, y in iv):
                return True
        return False

    def _corners(self):
        """Булан: хоёр ханын төгсгөлийг огтлолцол хүртэл нь сунгана."""
        ext = {}
        for i, A in enumerate(self.walls):
            ra = math.radians(A[0])
            da, na = (math.cos(ra), math.sin(ra)), (-math.sin(ra), math.cos(ra))
            for j, B in enumerate(self.walls):
                s = math.sin(math.radians(B[0] - A[0]))
                if i == j or abs(s) < 0.3:
                    continue
                rb = math.radians(B[0])
                nb = (-math.sin(rb), math.cos(rb))
                va, vb = (A[3] + A[4]) / 2, (B[3] + B[4]) / 2
                k = da[0] * nb[0] + da[1] * nb[1]
                u = (vb - va * (na[0] * nb[0] + na[1] * nb[1])) / k                  # А-гийн тэнхлэг дээрх огтлолцол
                x, y = u * da[0] + va * na[0], u * da[1] + va * na[1]
                w = x * math.cos(rb) + y * math.sin(rb)
                ta, tb = (A[4] - A[3]) / 2, (B[4] - B[3]) / 2
                if not B[1] - ta - 0.15 <= w <= B[2] + ta + 0.15:
                    continue
                if 0 < A[1] - u <= tb + 0.15:
                    ext[i, 0] = min(ext.get((i, 0), 1e9), u - tb)
                if 0 < u - A[2] <= tb + 0.15:
                    ext[i, 1] = max(ext.get((i, 1), -1e9), u + tb)
        for (i, e), u in ext.items():
            self.walls[i][1 + e] = u

    def _cells(self):
        """Тор: гадна хүрээ, өрөөнүүд."""
        x0, y0, x1, y1 = self.box
        W, H = int((x1 - x0) / CELL) + 3, int((y1 - y0) / CELL) + 3
        self.size = W, H
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        to = lambda p: ((p[0] - x0) / CELL + 1, (p[1] - y0) / CELL + 1)
        for w in self.walls:
            d.polygon([to(p) for p in _box(w)], fill=255, outline=255)
        solid = im.copy()
        for o in self.ops:
            d.polygon([to(p) for p in _box(o[1:])], fill=255, outline=255)
        need = sum((w[2] - w[1]) for w in self.walls)
        for r in (1, 7, 13, 25):                          # битүү биш бол завсрыг томруулж хаана
            big = im.filter(ImageFilter.MaxFilter(r)) if r > 1 else im
            big = big.copy()
            pad = Image.new("L", (W + 2 * r, H + 2 * r), 0)
            pad.paste(big, (r, r))
            ImageDraw.floodfill(pad, (0, 0), 128)
            foot = pad.point(lambda v: 0 if v == 128 else 255)
            foot = (foot.filter(ImageFilter.MinFilter(r)) if r > 1 else foot).crop((r, r, r + W, r + H))
            area = sum(foot.histogram()[255:]) * CELL * CELL
            if area > max(12.0, need * 0.45):
                break
        self.foot, self.area = foot, area
        fp, sp = foot.load(), im.load()
        lab, rooms, table = {}, [], self.table
        for sy in range(H):
            for sx in range(W):
                if fp[sx, sy] and not sp[sx, sy] and (sx, sy) not in lab:
                    todo, got = [(sx, sy)], []
                    lab[sx, sy] = 1
                    while todo:
                        x, y = todo.pop()
                        got.append((x, y))
                        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                            if 0 <= q[0] < W and 0 <= q[1] < H and q not in lab and fp[q] and not sp[q]:
                                lab[q] = 1
                                todo.append(q)
                    if len(got) * CELL * CELL >= 0.9:
                        rooms.append(set(got))
        self.rooms, want = [], {}
        for c in rooms:
            names, codes = [], []
            for x, y, s, h in self.texts:
                p = (int((x - x0) / CELL + 1), int((y - y0) / CELL + 1))
                if any((p[0] + i, p[1] + j) in c for i, j in ((0, 0), (3, 2), (6, 2), (0, -4))) and re.search(r"[^\W\d_]{2,}", s) and len(s) < 60 and not TAG.fullmatch(s) and not re.fullmatch(r"[\d.,]+\s*(?:м2|м²|m2|m²|кв\.?\s?м)?", s):
                    names.append((bool(ROOM_T.search(s)), h, re.sub(r"\s*[,;:(-]?\s*\d+(?:[.,]\d+)?\s*(?:м2|м²|m2|m²|кв\.?\s?м).*$", "", s) or s))
                elif p in c and CODE.fullmatch(s):
                    codes.append(("." in s or "-" in s, h, s))
            if codes and not any(n[0] for n in names) and table:
                want[len(self.rooms)] = [q[2] for q in sorted(codes, reverse=True) if q[2] in table]
            name = re.sub(r"[<>&]", "", max(names)[2]) if names else ""
            self.rooms.append({"name": name[:1].upper() + name[1:], "cells": c, "area": len(c) * CELL * CELL * 1.0})
        used = set()                                      # дугаар бүр нэг өрөөнд: сонголт цөөтэй өрөөнөөс эхэлнэ
        for i, q in sorted(want.items(), key=lambda q: len(set(q[1]))):
            k = next((k for k in q if k not in used), None)
            if k:
                used.add(k)
                self.rooms[i]["name"] = table[k]
        self.rooms.sort(key=lambda r: -r["area"])

    def runs(self, inside):
        """Нүднүүдийг цөөн тэгш өнцөгт болгоно: [x0, y0, x1, y1] метрээр."""
        x0, y0 = self.box[:2]
        rows = defaultdict(list)
        for x, y in inside:
            rows[y].append(x)
        open_, out = {}, []
        for y in range(min(rows, default=0), max(rows, default=-1) + 2):
            cur, xs = set(), sorted(rows.get(y, ()))
            i = 0
            while i < len(xs):
                j = i
                while j + 1 < len(xs) and xs[j + 1] == xs[j] + 1:
                    j += 1
                cur.add((xs[i], xs[j] + 1))
                i = j + 1
            for k in [k for k in open_ if k not in cur]:
                out.append((k[0], open_.pop(k), k[1], y))
            for k in cur:
                open_.setdefault(k, y)
        return [[round(x0 + (a - 1) * CELL, 2), round(y0 + (b - 1) * CELL, 2), round(x0 + (c - 1) * CELL, 2), round(y0 + (d - 1) * CELL, 2)] for a, b, c, d in out]

    def edges(self):
        """Гадна хүрээний шулуун хэсгүүд."""
        fp, (W, H), out = self.foot.load(), self.size, []
        for flip in (False, True):
            at = (lambda a, b: fp[b, a]) if flip else (lambda a, b: fp[a, b])
            for b in range(1, W if flip else H):
                start = None
                for a in range((H if flip else W) + 1):
                    on = a < (H if flip else W) and bool(at(a, b)) != bool(at(a, b - 1))
                    if on and start is None:
                        start = a
                    elif not on and start is not None:
                        if a - start > 1:
                            q = [(start, b), (a, b)]
                            out.append([(self.box[0] + (x - 1) * CELL, self.box[1] + (y - 1) * CELL) for x, y in ([(v, u) for u, v in q] if flip else q)])
                        start = None
        return out

    def leaf(self, o):
        """Онгорхой хаалганы хавтас: [(нугас, үзүүр)]. Зурсан нумаас уншина."""
        if o[0] != "door":
            return []
        a, p, q, v0, v1 = o[1:]
        t = math.radians(a)
        co, si, w, out = math.cos(t), math.sin(t), q - p, []
        uv = lambda x, y: (x * co + y * si, -x * si + y * co)
        for cx, cy, r, ang, e0, e1, _ in self.arcs:
            u, v = uv(cx, cy)
            if 0.35 <= r <= 1.5 and 0.9 < ang < 1.9 and v0 - 0.25 < v < v1 + 0.25 and min(abs(u - p), abs(u - q)) < 0.2 and r < w + 0.25:
                far = max((e0, e1), key=lambda e: abs(uv(*e)[1] - v))
                if abs(uv(*far)[1] - v) > 0.6 * r and not any(math.hypot(cx - h[0], cy - h[1]) < 0.15 for h, _ in out):
                    out.append(((cx, cy), far))
        return out[:2]

    def outside(self, o):
        """Гадна хаалга бол аль тал руу харсан нь, биш бол None."""
        a, p, q, v0, v1 = o[1:]
        r = math.radians(a)
        co, si, fp = math.cos(r), math.sin(r), self.foot.load()
        for v, s in ((v0 - 0.45, -1), (v1 + 0.45, 1)):
            u = (p + q) / 2
            x, y = u * co - v * si, u * si + v * co
            i, j = int((x - self.box[0]) / CELL + 1), int((y - self.box[1]) / CELL + 1)
            if not (0 <= i < self.size[0] and 0 <= j < self.size[1]) or not fp[i, j]:
                return (-si * s, co * s), (u * co - (v0 + v1) / 2 * si, u * si + (v0 + v1) / 2 * co)
        return None


# ---------- Бүх зураг ----------
def _title(dr, box):
    """Планы гарчиг: дээр, доор нь байгаа хамгийн ойрын "… давхар" бичиг. → (давхрууд, план биш эсэх, гарчиг)"""
    x0, y0, x1, y1 = box
    m, seen = max(3.0, 0.9 * (y1 - y0)), []
    for x, y, s, h in dr.texts:
        far = max(y0 - y, y - y1)
        if x0 - 3 <= x <= x1 + 3 and 0 <= far <= m and re.search(r"[^\W\d_]{3,}", s) and len(s) < 90:
            g, no = FLOOR_T.search(s), NOT_PLAN.search(s)
            if g or no:
                seen.append((far - 12 * h, bool(no), g, s))
    if not seen:
        return [], False, ""
    _, no, g, s = min(seen, key=lambda q: q[0])
    if no:
        return [], True, s
    a, b = g.group(1), g.group(2) or g.group(3)
    return list(range(int(a or b), int(b) + 1)), False, s


def read(path):
    """DXF файл → [(давхрын дугаарууд, Level)], доод давхраас нь."""
    dr = Drawing(path).metres()
    ws, wins = walls(dr)
    got = []
    for g in _groups(ws + wins, 1.8):                    # цонх нь салангид ханыг холбоно
        g = [w for w in g if w not in wins]
        if not g:
            continue
        b = _bbox(g)
        if (b[2] - b[0]) * (b[3] - b[1]) < 14 or sum(w[2] - w[1] for w in g) < 9:
            continue
        nums, no, _ = _title(dr, b)
        if not no:
            got.append((nums, g, b))
    inside = lambda a, b: b[0] < a[0] and b[1] < a[1] and b[2] > a[2] and b[3] > a[3]
    got = [q for q in got if not any(inside(p[2], q[2]) and len(p[1]) > 1.5 * len(q[1]) for p in got)]       # хуудасны хүрээ
    if not got:
        raise CadError("Энэ зургаас битүү ханатай план олдсонгүй. План нь Model хэсэгт, хана нь хоёр зэрэгцээ шугамаар зурагдсан байх хэрэгтэй.")
    got.sort(key=lambda q: -(q[2][2] - q[2][0]) * (q[2][3] - q[2][1]))
    lv = [(nums, Level(g, dr, wins)) for nums, g, _ in got[:24]]
    lv = [q for q in lv if q[1].area >= 12] or lv[:1]
    top = lv[0][1]
    dims = lambda L: (L.box[2] - L.box[0], L.box[3] - L.box[1])
    same = [q for q in lv if all(0.72 < a / b < 1.3 for a, b in zip(dims(q[1]), dims(top)))]
    named, used = [], set()
    rich = lambda L: (sum(bool(r["name"]) for r in L.rooms), sum(o[0] == "window" for o in L.ops), len(furniture(L)))
    for nums, L in sorted(same, key=lambda q: (q[0] or [99], [-v for v in rich(q[1])])):       # нэг давхрын хэд хэдэн хуудаснаас хамгийн дэлгэрэнгүйг нь
        nums = [n for n in nums if n not in used]
        if nums:
            used.update(nums)
            named.append((nums, L))
    out = named if named else [([], max((q[1] for q in same), key=rich))]
    for nums, L in out:
        _borrow(L, [q[1] for q in same if q[1] is not L and (not q[0] or not nums or set(q[0]) & set(nums))])
    return out, dr


def furniture(L):
    """Зурагт байгаа тавилга, сантехникийн шугам. Давхаргын нэр нь хэлэхгүй бол тэмдэг, хана, хаалганаас бусад нь."""
    q = [s for s in L.segs if jarvis_cadroom.FURN_L.search(s[4])]
    return q or [s for s in L.segs if not jarvis_cadroom.SYMB_L.search(s[4]) and not re.search(r"strs|stair|шат", s[4], re.I)]


def _borrow(L, others):
    """Нэг давхрыг тавилга, шал, тааз гэж олон хуудсанд зурдаг: дутуу тавилга, өрөөний нэрийг ижил ханатай хуудаснаас нь авна."""
    L.furn, best = furniture(L), len(furniture(L))
    area = lambda Q: sorted((round(r["area"], 1) for r in Q.rooms), reverse=True)
    for Q in others:
        a, b = area(L), area(Q)
        if len(a) != len(b) or any(abs(x - y) > 0.06 * x + 0.3 for x, y in zip(a, b)):
            continue
        dx, dy = L.box[0] - Q.box[0], L.box[1] - Q.box[1]
        for r in L.rooms:
            if not r["name"]:
                i, j = next(iter(r["cells"]))
                r["name"] = next((q["name"] for q in Q.rooms if (i, j) in q["cells"]), "")
        f = furniture(Q)
        if len(f) > best * 1.3 + 8:
            best, L.furn = len(f), [[s[0] + dx, s[1] + dy, s[2] + dx, s[3] + dy, s[4]] for s in f]
            L.blocks = [(n, (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)) for n, b in Q.blocks]


def data(levels, floors=None, use="apartment", style="scandinavian", tavilga=True):
    """web/tower.js-ийн "cad" өгөгдөл. floors: хэрэглэгчийн хэлсэн давхрын тоо, хэлээгүй бол зурагт байгаагаараа."""
    order = sorted(levels, key=lambda q: q[0] or [0])
    seq = [k for k, (nums, _) in enumerate(order) for _ in (nums or [0])]
    if floors:
        seq = (seq + [seq[-1]] * floors)[:floors]
    seq = seq[:UPPER]
    first = order[seq[0]][1]
    doors = [(d, p) for o in first.ops if o[0] in ("door", "pass") for q in [first.outside(o)] if q for d, p in [q]]
    x0, y0, x1, y1 = first.box
    side = lambda d: 0 if abs(d[1]) >= abs(d[0]) and d[1] < 0 else 2 if abs(d[1]) >= abs(d[0]) else 1 if d[0] > 0 else 3
    turn = 0
    if doors and not any(side(d) == 0 for d, _ in doors):
        s = [side(d) for d, _ in doors]
        turn = max(set(s), key=s.count)                   # гол орцыг урагш харуулна
    out = []
    for nums, L in order:
        bx = L.box
        cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
        ang = [0, -math.pi / 2, math.pi, math.pi / 2][turn]
        co, si = round(math.cos(ang)), round(math.sin(ang))
        F = lambda x, y: ((x - cx) * co - (y - cy) * si, -((x - cx) * si + (y - cy) * co))         # зургийн y дээшээ, хуудасны z урагшаа

        def bar(w):
            p = _box(w)
            x, z = F((p[0][0] + p[2][0]) / 2, (p[0][1] + p[2][1]) / 2)
            return [round(x, 3), round(z, 3), round(w[2] - w[1], 3), round(w[4] - w[3], 3), round(math.radians(w[0]) + ang, 5)]

        def rect(q):
            a, b = F(q[0], q[1]), F(q[2], q[3])
            return [round(v, 2) for v in (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))]
        rms, pal = jarvis_cadroom.build(L, use, style, tavilga, getattr(L, "furn", ()), L.blocks)
        fp = L.foot.load()
        cells = [(x, y) for y in range(L.size[1]) for x in range(L.size[0]) if fp[x, y]]
        lines = []
        for q in sorted(L.segs, key=lambda q: -math.hypot(q[2] - q[0], q[3] - q[1])):
            i, j = int(((q[0] + q[2]) / 2 - L.box[0]) / CELL + 1), int(((q[1] + q[3]) / 2 - L.box[1]) / CELL + 1)
            if 0 <= i < L.size[0] and 0 <= j < L.size[1] and fp[i, j] and math.hypot(q[2] - q[0], q[3] - q[1]) < 5 and not WALL_L.search(q[4]) and not DOOR_L.search(q[4]) and not WIN_L.search(q[4]) and not re.search(r"dim|axis|axes|grid|тэнхлэг|ось|hatch|хэмжээс|text|anno|symb|part-type", q[4], re.I):
                lines.append([round(v, 2) for v in (*F(q[0], q[1]), *F(q[2], q[3]))])
            if len(lines) >= 5000:
                break
        ops = []
        for o in L.ops:
            out_ = L.outside(o)
            ops.append([{"window": 1, "door": 2, "pass": 3}[o[0]], *bar(o[1:]), int(bool(out_)), [[round(v, 2) for p in q for v in F(*p)] for q in L.leaf(o)]])
        inner = jarvis_cadroom.export(rms, pal, F, ang, lambda c: [rect(q) for q in L.runs(c)])
        for r, q in zip(L.rooms, inner):                      # нэргүй өрөөг зориулалтаар нь нэрлэнэ
            r.setdefault("label", r["name"] or jarvis_cadroom.KIND_MN.get(q["kind"], ""))
        same = [r["label"] for r in L.rooms]
        for i, r in enumerate(L.rooms):
            if not r["name"] and same.count(same[i]) > 1:
                r["label"] = f"{same[i]} {same[:i + 1].count(same[i])}"
        out.append({"inner": inner, "walls": [bar(w) + [int(self_out(L, w))] for w in L.walls], "ops": ops, "slab": [rect(q) for q in L.runs(cells)], "edge": [[round(v, 2) for v in (*F(*a), *F(*b))] for a, b in L.edges()], "area": round(L.area, 1),
                    "rooms": [{"name": r["label"], "area": round(r["area"], 1), "rects": [rect(q) for q in L.runs(r["cells"])]} for r in L.rooms], "lines": lines})
    odd = turn % 2
    w, d = x1 - x0 - 2, y1 - y0 - 2
    mids = []
    c0, c1 = (x0 + x1) / 2, (y0 + y1) / 2
    ang = [0, -math.pi / 2, math.pi, math.pi / 2][turn]
    for dd, p in doors:
        if side(dd) == turn:
            mids.append([round((p[0] - c0) * math.cos(ang) - (p[1] - c1) * math.sin(ang), 2), round(-((p[0] - c0) * math.sin(ang) + (p[1] - c1) * math.cos(ang)), 2)])
    p = {k: pal.get(k, pal["wood"]) if isinstance(pal.get(k, pal["wood"]), str) else pal[k][1] for k in ("wood", "wood0", "plaster", "metal", "fabric", "seat", "top", "wall", "ceil")}
    return {"pal": p, "levels": out, "seq": seq, "doors": sorted(mids)}, (d if odd else w), (w if odd else d)


def self_out(L, w):
    """Гадна хана эсэх: аль нэг тал нь барилгаас гадуур."""
    return L.outside(["", *w]) is not None


# ---------- Хүсэлт ----------
RAISE = ["босго", "bosgo", "босож", "bosoj", "3d бол", "3d bol", "3д бол", "3d hii", "3d хий", "3д хий", "3d garga", "3d гарга", "3д гарга", "3d загвар", "3d zagvar"]
CAD = ["autocad", "автокад", "автокэд", "autokad", "акад", "acad", "dwg", "dxf", "чертёж", "чертеж"]
PLAN = ["план", "plan", "зураг", "zurag", "зургийг", "zurgiig", "zurgig"]
OPEN = ["нээлттэй", "neelttei", "neeltei", "одоо", "odoo", "энэ", "ene", "дээрх", "deerh", "миний", "minii", "manai"]
NOT = ["sketchup", "скетчап", "blender", "блендер", "render", "рендер", "зур!", "zur!", "төсөв", "tusuv", "материал", "material"]
STAND = ["босго", "bosgo", "bosgodog", "босгож", "bosgoj"]
FILE = re.compile(r"[\"'«“]([^\"'«»“”]+\.(?:dxf|dwg))|([a-z]:[\\/][^\"<>|?*]+?\.(?:dxf|dwg))|([^\s\"'«»]+\.(?:dxf|dwg))", re.I)


NO_FURN = re.compile(r"(?:тавилга|tavilga|мебель|mebeli?)\s*-?\s*(?:гүй|гуй|gui|güi)")


def file_of(text):
    """Бичвэрт нэрлэсэн .dxf, .dwg файл (замтай, хашилттай байж болно) эсвэл None."""
    m = FILE.search(text)
    return next(g for g in m.groups() if g).strip() if m else None


def request(c, has, said=None, cad=False):
    """"ene autocad plang 3d bosgo", "plan.dxf iig 9 davhar bolgoj 3d bosgo" → {"file", "floors", "facade" …}, биш бол None.

    said: үг засахаас өмнөх бичвэр (файлын нэр), cad: яриа одоо AutoCAD-ийн зургийн тухай явж байгаа эсэх."""
    f = file_of(said or c)
    three = has(jarvis_web3d.THREE_D)
    if has(NOT) or not (has(RAISE) and three or has(STAND) or has(jarvis_web3d.WEB_WORDS) and three):
        return None
    if not f and not (has(PLAN) and (has(CAD) or cad and has(STAND + OPEN))):
        return None
    c = c.replace(f.lower(), " ") if f else c
    if not f and jarvis_tower.SIZE.search(c):             # хэмжээтэй бол шинэ барилга зурах хүсэлт
        return None
    n = jarvis_tower.FLOORS.search(c)
    b = jarvis_tower.config(c, has, max(4, int(n.group(1)) if n else 4), (40, 20))
    h = jarvis_tower.STOREY.search(c)
    return {"file": f, "floors": min(UPPER, max(1, int(n.group(1)))) if n else None, "storey": b["storey"] if h else 3.0, "use": b["use"],
            "facade": b["facade"] if b["facade"] == "brick" else "plaster", "wall": b.get("wall"), "accent": b.get("accent"), "style": jarvis_arch.detect_style(c), "furniture": not NO_FURN.search(c)}


def build(path, opt, title):
    """DXF → tower.js-ийн тохиргоо."""
    levels, dr = read(path)
    cad, w, d = data(levels, opt.get("floors"), opt["use"], opt.get("style", "scandinavian"), opt.get("furniture", True))
    n = len(cad["seq"])
    b = {"w": round(w, 2), "d": round(d, 2), "floors": n, "first": opt["storey"], "storey": opt["storey"], "ents": 1, "use": opt["use"], "facade": opt["facade"], "balcony": False, "shops": False,
         "mod": 1.25, "slab": 0.25, "base": 0.3, "lifts": 1, "cad": cad, "title": f"{title}, {n} давхар" if n > 1 else title, "note": []}
    for k in ("wall", "accent"):
        if opt.get(k):
            b[k] = opt[k]
    b["found"] = {"plans": len(levels), "walls": sum(len(q["walls"]) for q in cad["levels"]), "windows": sum(o[0] == 1 for q in cad["levels"] for o in q["ops"]),
                  "doors": sum(o[0] == 2 for q in cad["levels"] for o in q["ops"]), "rooms": len(cad["levels"][cad["seq"][0]]["rooms"]), "named": sum(bool(r["name"]) for r in cad["levels"][cad["seq"][0]]["rooms"]),
                  "size": [round(w, 1), round(d, 1)], "area": round(levels[0][1].area)}
    return b


def report(b):
    """Зургаас юу таньсныг хэлнэ: буруу уншсан бол хэрэглэгч шууд харна."""
    f = b["found"]
    num = lambda v: f"{v:g}".replace(".", ",")
    out = f"Зургаас {f['plans']} давхрын план, {f['walls']} хана, {f['windows']} цонх, {f['doors']} хаалга, {f['rooms']} өрөө таньлаа. Гадна хэмжээ {num(f['size'][0])} x {num(f['size'][1])} м, нэг давхар {f['area']} м²."
    if b["floors"] > f["plans"]:
        out += f" Нийт {b['floors']} давхар болгож давтлаа."
    if f["named"] < f["rooms"]:
        out += f" {f['rooms'] - f['named']} өрөөний нэр зурагт олдсонгүй."
    inner = [q for q in b["cad"]["levels"] for q in q["inner"]]
    furn = [q for q in inner if q["items"]]
    if furn:
        n = sum(q["drawn"] for q in furn)
        out += "\n" + (f"{n} өрөөний тавилгыг зурган дээрх байрлалаар нь тавилаа" + (f", үлдсэн {len(furn) - n} өрөөнд тохирохыг нь өөрөө санал болгож тавилаа." if n < len(furn) else ".") if n else "Зурагт тавилга олдоогүй тул өрөө бүрт тохирохыг нь өөрөө санал болгож тавилаа.")
        out += " Давхраа сонгоод өрөөн дээр дарвал шал, ханын өнгөлгөө, тавилгын хэмжээ, ханын дэлгээс гарна, \"Дотор нь орж харах\" дарвал дотор нь явж үзнэ."
    return out + (f"\nДавхрын өндрийг {num(b['storey'])} м-ээр авсан. Цонхны өндөр, гадна өнгө нь таамаг. Хэмжээ буруу гарсан бол зургийн нэгжийг (мм, см, м) шалгаарай. "
                  "Өөрчлөх бол жишээ нь: \"ene autocad plang 9 davhar bolgoj 3d bosgo, davhriin undur 3.3, tsagaan\".")


def pack(b, out):
    return jarvis_tower.pack(b, out)
