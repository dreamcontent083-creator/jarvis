"""JARVIS: AutoCAD-ийг (бүтэн хувилбар, 2022 ба түүнээс хойш) COM-оор удирдаж план зурна.

AutoCAD LT нь гаднаас удирдах (COM/ActiveX) боломжгүй тул LT байвал тодорхой хэлнэ.
Зурах бүх зүйл миллиметрээр, нэг "Undo mark" дотор орно: AutoCAD-д нэг удаа Ctrl+Z (эсвэл U) дарвал бүгд буцна.

Геометр (shapes) нь цэвэр Python тул Windows-гүйгээр шалгаж болно. COM хэсэг нь зөвхөн draw/add_dims/move_layer.
"""
import glob
import math
import os
import re
import time

import jarvis_plan

WORDS = ["autocad", "автокад", "avtokad", "acad!", "автокэд", "autocad-"]
DRAW_WORDS = ["зур", "zur", "draw", "өрөө", "uruu", "urou", "oroo", "байшин", "baishin", "байр!", "bair!", "план",
              "plan", "унтлагын", "untlag", "давхар", "davhar"]
DIM_WORDS = ["хэмжээс", "hemjees", "hemjes", "dimension", "dim!"]
LAYER_WORDS = ["layer", "лайер", "давхарга", "davharga", "leyer"]
DREAM_WORDS = ["dream", "дрийм", "дрим"]
HOUSE_WORDS = ["байшин", "baishin", "байр!", "bair!", "орон сууц", "oron suuts", "унтлагын", "untlag", "давхар",
               "davhar", "план", "plan", "зочны", "zochn", "гал тогоо", "gal togoo"]
WALL_WORDS = ["хана", "hana", "wall"]

LAYERS = {  # нэр: (өнгө, тайлбар)
    "A-WALL": (7, "Хана"),
    "A-DOOR": (30, "Хаалга"),
    "A-GLAZ": (4, "Цонх"),
    "A-ANNO-TEXT": (2, "Өрөөний нэр"),
    "A-ANNO-DIMS": (1, "Хэмжээс"),
}
WALL_LAYER_HINTS = ("wall", "hana", "хана", "стен", "a-wall")

MM = 1000.0
INNER_WALL = 0.12
TEXT_H = 250.0      # мм
DIM_SCALE = 100.0   # 2.5 мм бичиг → 250 мм


class AcadError(Exception):
    pass


# ---------- Командыг задлах ----------
def parse_room(text):
    """'6x4 uruu', '6 x 4.5 m', '6000x4000' → (w, d) метрээр, эсвэл None."""
    t = text.lower().replace("×", "x").replace("х", "x").replace("*", "x")
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(mm|мм|cm|см|m|м)?\s*x\s*(\d+(?:[.,]\d+)?)\s*(mm|мм|cm|см|m|м)?", t)
    if not m:
        return None
    a, b = float(m.group(1).replace(",", ".")), float(m.group(3).replace(",", "."))
    unit = m.group(2) or m.group(4) or ""
    if unit in ("mm", "мм") or (not unit and min(a, b) >= 500):
        a, b = a / 1000, b / 1000
    elif unit in ("cm", "см"):
        a, b = a / 100, b / 100
    if not (1 <= a <= 200 and 1 <= b <= 200):
        return None
    return round(a, 3), round(b, 3)


def target_layer(text, default="A-WALL"):
    """'... X layer bolgo' / 'layer X' → давхаргын нэр."""
    m = re.search(r"([A-Za-z0-9_\-\u0400-\u04FF]+)\s+(?:layer|лайер|давхарга|davharga)", text, re.I)
    if m and m.group(1).lower() not in ("neg", "нэг", "ene", "энэ", "buh", "бүх", "хана", "hana", "hanig", "ханыг"):
        return m.group(1)[:60]
    m = re.search(r"(?:layer|лайер)\s+([A-Za-z0-9_\-]+)", text, re.I)
    if m and m.group(1).lower() not in ("bolgo", "болго", "ruu", "руу", "ru"):
        return m.group(1)[:60]
    return default


def room_plan(w, d):
    """Нэг өрөө: урд талд хаалга, ар талд цонх."""
    door = min(0.9, max(0.6, w - 0.8))
    win = min(1.5, max(0.6, w - 1.0))
    return jarvis_plan.normalize({
        "w": w, "d": d, "floors": 1, "wall": 0.25,
        "levels": [{"rooms": [{"name": "Өрөө", "x": 0, "y": 0, "w": w, "d": d}],
                    "openings": [{"type": "door", "side": "front", "pos": round(min(0.5, w - door - 0.3), 2),
                                  "width": door},
                                 {"type": "window", "side": "back", "pos": round((w - win) / 2, 2), "width": win}]}]})


# ---------- Геометр (метр → мм) ----------
def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _m(pts):
    return [(round(x * MM, 1), round(y * MM, 1)) for x, y in pts]


def _side_line(side, w, d, t):
    """Гадна ханын тал бүрийн (эхлэх цэг, чиглэл, урт, дотогш чиглэл)."""
    return {"front": ((0, 0), (1, 0), w, (0, 1)),
            "back": ((0, d), (1, 0), w, (0, -1)),
            "left": ((0, 0), (0, 1), d, (1, 0)),
            "right": ((w, 0), (0, 1), d, (-1, 0))}[side]


def level_shapes(plan, li, ox=0.0, title=None):
    """Нэг давхрын зурах үйлдлүүд (мм). Үйлдэл бүр: (төрөл, давхарга, өгөгдөл...)."""
    w, d, t = plan["w"], plan["d"], plan["wall"]
    lv = plan["levels"][li]
    ops = []

    def P(x, y):
        return (ox + x, y)

    # Гадна хана: тал бүрийг нүхнүүдээр тасална
    for side in jarvis_plan.SIDES:
        (sx, sy), (dx, dy), length, (nx, ny) = _side_line(side, w, d, t)
        holes = sorted((o["pos"], o["pos"] + o["width"]) for o in lv["openings"] if o["side"] == side)
        a0, a1 = (t, length - t) if side in ("left", "right") else (0.0, length)  # булангууд давхцахгүй
        for a, b in jarvis_plan._subtract(a0, a1, holes):
            p0 = (sx + dx * a, sy + dy * a)
            p1 = (sx + dx * b, sy + dy * b)
            q1 = (p1[0] + nx * t, p1[1] + ny * t)
            q0 = (p0[0] + nx * t, p0[1] + ny * t)
            ops.append(("pline", "A-WALL", _m([P(*p0), P(*p1), P(*q1), P(*q0)]), True))
        for o in lv["openings"]:
            if o["side"] != side:
                continue
            a, b = o["pos"], o["pos"] + o["width"]
            p0, p1 = (sx + dx * a, sy + dy * a), (sx + dx * b, sy + dy * b)
            if o["type"] == "window":
                for k in (0.0, 0.4, 0.6, 1.0):  # хүрээ + хоёр шил
                    q0 = (p0[0] + nx * t * k, p0[1] + ny * t * k)
                    q1 = (p1[0] + nx * t * k, p1[1] + ny * t * k)
                    ops.append(("line", "A-GLAZ", _m([P(*q0)])[0], _m([P(*q1)])[0]))
            else:
                ops += _door(P(*p0), (dx, dy), (nx, ny), o["width"], t, inward=True)
    # Дотор хана, хаалга
    walls, gaps = jarvis_plan.interior_walls(lv, w, d)
    h = INNER_WALL / 2
    for o, c, a, b in walls:
        a, b = max(a, t), min(b, (w if o == "h" else d) - t)
        holes = [(ga, gb) for go, gc, ga, gb in gaps if go == o and abs(gc - c) < 0.02]
        for pa, pb in jarvis_plan._subtract(a, b, holes):
            r = _rect(pa, c - h, pb, c + h) if o == "h" else _rect(c - h, pa, c + h, pb)
            ops.append(("pline", "A-WALL", _m([P(x, y) for x, y in r]), True))
    for o, c, a, b in gaps:
        if o == "h":
            ops += _door(P(a, c - h), (1, 0), (0, 1), b - a, INNER_WALL, inward=True)
        else:
            ops += _door(P(c - h, a), (0, 1), (1, 0), b - a, INNER_WALL, inward=True)
    # Өрөөний нэр, талбай
    for r in lv["rooms"]:
        cx, cy = r["x"] + r["w"] / 2, r["y"] + r["d"] / 2
        hgt = TEXT_H if min(r["w"], r["d"]) >= 2 else TEXT_H * 0.7
        ops.append(("text", "A-ANNO-TEXT", r["name"], _m([P(cx, cy + 0.2)])[0], hgt))
        ops.append(("text", "A-ANNO-TEXT", f"{r['w'] * r['d']:.1f} м²", _m([P(cx, cy - 0.25)])[0], hgt * 0.8))
    # Хэмжээс: урд талд өрөөнүүдийн хуваалт + нийт өргөн, зүүн талд нийт гүн
    xs = sorted({0.0, w} | {round(r["x"], 2) for r in lv["rooms"]} | {round(r["x"] + r["w"], 2) for r in lv["rooms"]})
    xs = [x for x in xs if 0 <= x <= w]
    for a, b in zip(xs, xs[1:]):
        if b - a > 0.3:
            ops.append(("dim", "A-ANNO-DIMS", _m([P(a, 0)])[0], _m([P(b, 0)])[0], _m([P((a + b) / 2, -0.8)])[0]))
    ops.append(("dim", "A-ANNO-DIMS", _m([P(0, 0)])[0], _m([P(w, 0)])[0], _m([P(w / 2, -1.6)])[0]))
    ys = sorted({0.0, d} | {round(r["y"], 2) for r in lv["rooms"] if r["x"] < 0.01} |
                {round(r["y"] + r["d"], 2) for r in lv["rooms"] if r["x"] < 0.01})
    for a, b in zip(ys, ys[1:]):
        if b - a > 0.3 and len(ys) > 2:
            ops.append(("dim", "A-ANNO-DIMS", _m([P(0, a)])[0], _m([P(0, b)])[0], _m([P(-0.8, (a + b) / 2)])[0]))
    ops.append(("dim", "A-ANNO-DIMS", _m([P(0, 0)])[0], _m([P(0, d)])[0], _m([P(-1.6, d / 2)])[0]))
    if title:
        ops.append(("text", "A-ANNO-TEXT", title, _m([P(w / 2, d + 1.0)])[0], TEXT_H * 1.6))
    return ops


def _door(p0, along, normal, width, t, inward=True):
    """Хаалга: нээгдэх далбаа (шугам) + нумын хэсэг. p0 нь нүхний эхлэл ханын гадна/доод талд."""
    ax, ay = along
    nx, ny = normal
    hinge = (p0[0] + nx * t, p0[1] + ny * t) if inward else p0
    tip = (hinge[0] + nx * width, hinge[1] + ny * width)
    closed = (hinge[0] + ax * width, hinge[1] + ay * width)
    a_open = math.atan2(ny, nx)
    a_closed = math.atan2(ay, ax)
    a0, a1 = sorted((a_open, a_closed))
    if a1 - a0 > math.pi:
        a0, a1 = a1, a0 + 2 * math.pi
    return [("line", "A-DOOR", _m([hinge])[0], _m([tip])[0]),
            ("arc", "A-DOOR", _m([hinge])[0], round(width * MM, 1), a0, a1),
            ("_closed", "A-DOOR", _m([closed])[0])]


def plan_shapes(plan):
    """Бүх давхрыг хажуу хажууд нь зурна."""
    ops = []
    gap = plan["w"] + 5.0
    many = len(plan["levels"]) > 1
    for i in range(len(plan["levels"])):
        ops += level_shapes(plan, i, ox=i * gap, title=f"{i + 1}-р давхар" if many else None)
    return [o for o in ops if o[0] != "_closed"]


def describe(ops):
    n = {"pline": 0, "line": 0, "arc": 0, "text": 0, "dim": 0}
    for o in ops:
        n[o[0]] = n.get(o[0], 0) + 1
    return (f"{n['pline']} ханын хэсэг, {n['arc']} хаалга, {n['line'] - n['arc']} цонхны шугам, "
            f"{n['text'] // 2} өрөөний нэр, {n['dim']} хэмжээс")


# ---------- AutoCAD суулгалт ----------
def installs():
    """{'full': [acad.exe...], 'lt': [acadlt.exe...]}"""
    roots = {os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramW6432", r"C:\Program Files")}
    full, lt = [], []
    for r in roots:
        full += [p for p in glob.glob(os.path.join(r, "Autodesk", "AutoCAD *", "acad.exe")) if " LT " not in p + " "]
        lt += glob.glob(os.path.join(r, "Autodesk", "AutoCAD LT*", "acadlt.exe"))
    return {"full": sorted(set(full)), "lt": sorted(set(lt))}


def lt_only():
    i = installs()
    return bool(i["lt"]) and not i["full"]


LT_MSG = ("Таны компьютерт AutoCAD LT л байна. LT хувилбарыг гаднаас (JARVIS-ээс) удирдах боломжийг Autodesk хаасан тул "
          "шууд зурж чадахгүй. Оронд нь DXF файл гаргаад LT-ээр нээж болно.")


# ---------- COM ----------
_REJECTED = (-2147418111, -2147417846)  # RPC_E_CALL_REJECTED, RPC_E_SERVERCALL_RETRYLATER


def _retry(fn, *a, tries=40):
    for k in range(tries):
        try:
            return fn(*a)
        except Exception as e:
            code = getattr(e, "hresult", None) or (e.args[0] if getattr(e, "args", None) else None)
            if code in _REJECTED and k < tries - 1:
                time.sleep(0.25)
                continue
            raise


def connect(start=True):
    """Нээлттэй AutoCAD-д холбогдоно, байхгүй бол асаана. (app, шинээр асаасан эсэх)."""
    try:
        import pythoncom
        import win32com.client
    except ImportError:
        raise AcadError("pywin32 сан алга. JARVIS-ийн суулгацыг шинэчилнэ үү (pip install pywin32).")
    pythoncom.CoInitialize()
    try:
        return win32com.client.GetActiveObject("AutoCAD.Application"), False
    except Exception:
        pass
    if lt_only():
        raise AcadError(LT_MSG)
    if not start:
        raise AcadError("AutoCAD нээлттэй биш байна.")
    try:
        app = win32com.client.Dispatch("AutoCAD.Application")
    except Exception as e:
        if lt_only():
            raise AcadError(LT_MSG)
        raise AcadError(f"AutoCAD-ийг асааж чадсангүй ({e}). Бүтэн AutoCAD суусан эсэхийг шалгана уу.")
    for _ in range(120):  # асаж дуустал хүлээнэ
        try:
            app.Visible = True
            _ = app.Documents.Count
            break
        except Exception:
            time.sleep(0.5)
    return app, True


def _variant(vals):
    import pythoncom
    import win32com.client
    return win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in vals])


def _p3(p):
    return _variant((p[0], p[1], 0.0))


def _setup(doc):
    for name, (color, desc) in LAYERS.items():
        lay = _retry(doc.Layers.Add, name)
        try:
            lay.color = color
            lay.Description = desc
        except Exception:
            pass
    try:
        st = _retry(doc.TextStyles.Add, "JARVIS")
        st.fontFile = "arial.ttf"  # кирилл үсэг зөв гарна
    except Exception:
        pass


def new_document(app):
    doc = _retry(app.Documents.Add)
    try:
        doc.SetVariable("INSUNITS", 4)  # мм
    except Exception:
        pass
    return doc


def draw(doc, ops, zoom=True):
    """Үйлдлүүдийг нэг Undo mark дотор зурна. Зурсан объектын тоо буцаана."""
    _setup(doc)
    ms = doc.ModelSpace
    count = 0
    _retry(doc.StartUndoMark)
    try:
        for op in ops:
            kind, layer = op[0], op[1]
            if kind == "pline":
                flat = [c for pt in op[2] for c in pt]
                ent = _retry(ms.AddLightWeightPolyline, _variant(flat))
                ent.Closed = bool(op[3])
            elif kind == "line":
                ent = _retry(ms.AddLine, _p3(op[2]), _p3(op[3]))
            elif kind == "arc":
                ent = _retry(ms.AddArc, _p3(op[2]), op[3], op[4] % (2 * math.pi), op[5] % (2 * math.pi))
            elif kind == "text":
                ent = _retry(ms.AddText, op[2], _p3(op[3]), op[4])
                try:
                    ent.StyleName = "JARVIS"
                    ent.Alignment = 10  # acAlignmentMiddleCenter
                    ent.TextAlignmentPoint = _p3(op[3])
                except Exception:
                    pass
            elif kind == "dim":
                ent = _retry(ms.AddDimAligned, _p3(op[2]), _p3(op[3]), _p3(op[4]))
                try:
                    ent.ScaleFactor = DIM_SCALE
                except Exception:
                    pass
            else:
                continue
            ent.Layer = layer
            count += 1
    finally:
        _retry(doc.EndUndoMark)
    if zoom:
        try:
            doc.Application.ZoomExtents()
        except Exception:
            pass
    return count


def _selection(doc):
    try:
        ss = doc.PickfirstSelectionSet
        return [ss.Item(i) for i in range(ss.Count)]
    except Exception:
        return []


def _segments(ent):
    """Шугам / полилинийн хэрчмүүд [(p0, p1)]."""
    name = getattr(ent, "ObjectName", "")
    if name == "AcDbLine":
        s, e = ent.StartPoint, ent.EndPoint
        return [((s[0], s[1]), (e[0], e[1]))]
    if name == "AcDbPolyline":
        c = list(ent.Coordinates)
        pts = list(zip(c[0::2], c[1::2]))
        segs = list(zip(pts, pts[1:]))
        if ent.Closed and len(pts) > 2:
            segs.append((pts[-1], pts[0]))
        return segs
    return []


def dims_plan(doc):
    """Хэмжээс тавих төлөвлөгөө: сонгосон шугам/полилин байвал хэрчим бүрт, үгүй бол зургийн нийт хэмжээ."""
    sel = _selection(doc)
    ops = []
    if sel:
        for ent in sel:
            for p0, p1 in _segments(ent):
                L = math.dist(p0, p1)
                if L < 1:
                    continue
                nx, ny = -(p1[1] - p0[1]) / L, (p1[0] - p0[0]) / L
                off = max(300.0, L * 0.08)
                mid = ((p0[0] + p1[0]) / 2 + nx * off, (p0[1] + p1[1]) / 2 + ny * off)
                ops.append(("dim", "A-ANNO-DIMS", p0, p1, mid))
        return ops, f"сонгосон {len(sel)} объектын {len(ops)} хэрчимд"
    lo, hi = doc.GetVariable("EXTMIN"), doc.GetVariable("EXTMAX")
    x0, y0, x1, y1 = lo[0], lo[1], hi[0], hi[1]
    if x1 <= x0 or y1 <= y0 or abs(x1) > 1e19:
        return [], "зураг хоосон байна"
    off = max(x1 - x0, y1 - y0) * 0.08
    ops = [("dim", "A-ANNO-DIMS", (x0, y0), (x1, y0), ((x0 + x1) / 2, y0 - off)),
           ("dim", "A-ANNO-DIMS", (x0, y0), (x0, y1), (x0 - off, (y0 + y1) / 2))]
    return ops, f"зургийн нийт өргөн ({x1 - x0:.0f}) ба өндөрт ({y1 - y0:.0f})"


def layer_targets(doc, walls_only):
    """Давхарга солих объектууд: сонгосон байвал тэдгээр, 'хана' гэвэл ханын нэртэй давхаргууд дээрх бүх объект."""
    sel = _selection(doc)
    if sel:
        return sel, f"сонгосон {len(sel)} объект"
    if not walls_only:
        return [], "юу ч сонгоогүй байна"
    found, layers = [], set()
    ms = doc.ModelSpace
    for i in range(ms.Count):
        ent = ms.Item(i)
        lay = str(ent.Layer)
        if any(h in lay.lower() for h in WALL_LAYER_HINTS):
            found.append(ent)
            layers.add(lay)
    return found, (f"{', '.join(sorted(layers))} давхарга дээрх {len(found)} объект" if found
                   else "ханын нэртэй давхарга олдсонгүй")


def move_layer(doc, ents, layer):
    _setup(doc)
    try:
        _retry(doc.Layers.Add, layer)
    except Exception:
        pass
    _retry(doc.StartUndoMark)
    try:
        n = 0
        for ent in ents:
            ent.Layer = layer
            n += 1
    finally:
        _retry(doc.EndUndoMark)
    return n


def open_file(app, path):
    return _retry(app.Documents.Open, str(path))
