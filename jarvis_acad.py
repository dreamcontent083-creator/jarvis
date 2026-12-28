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
DIAG_WORDS = ["шалга", "shalga", "check", "test!", "onosh", "оношл"]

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
# pywin32-ийн "dynamic" давхаргыг огт ашиглахгүй: AutoCAD завгүй үед тэр нь COM-ийн жинхэнэ алдааг
# "AttributeError: <unknown>.Layers" болгож нуудаг. Оронд нь IDispatch-ийг шууд (GetIDsOfNames + Invoke)
# дуудаж, завгүй/танигдаагүй нэр гэсэн хариуд хүлээж дахин оролдоно, бүтэлгүйтвэл AutoCAD-ийн өөрийн алдааг хэлнэ.
_METHOD, _GET, _PUT, _PUTREF = 1, 2, 4, 8
_BUSY = (-2147418111, -2147417846)  # RPC_E_CALL_REJECTED, RPC_E_SERVERCALL_RETRYLATER
_UNKNOWN_NAME = -2147352570  # DISP_E_UNKNOWNNAME
_BUSY_TEXT = ("rejected", "busy", "retrylater", "татгалз")
RETRY_SECONDS = 30.0
UNKNOWN_SECONDS = 8.0


def err_text(e):
    """COM алдааны жинхэнэ тайлбар (AutoCAD-ийн өөрийн бичвэр)."""
    try:
        args = getattr(e, "args", ()) or ()
        if len(args) >= 3 and isinstance(args[2], tuple) and len(args[2]) > 2 and args[2][2]:
            return f"{args[2][2]} ({args[1]}, {args[0]})"
        if len(args) >= 2 and isinstance(args[0], int) and isinstance(args[1], str):
            return f"{args[1]} ({args[0]})"
    except Exception:
        pass
    return f"{type(e).__name__}: {e}"


def _hr(e):
    code = getattr(e, "hresult", None)
    if code is None and getattr(e, "args", None) and isinstance(e.args[0], int):
        code = e.args[0]
    return code


def _busy(e):
    return _hr(e) in _BUSY or any(w in str(e).lower() for w in _BUSY_TEXT)


def _retry(fn, *a, seconds=None):
    """Завгүй гэсэн хариуд seconds хүртэл, танигдаагүй нэр гэсэн хариуд UNKNOWN_SECONDS хүртэл дахин оролдоно."""
    start = time.time()
    limit = RETRY_SECONDS if seconds is None else seconds
    while True:
        try:
            return fn(*a)
        except Exception as e:
            waited = time.time() - start
            if (_busy(e) and waited < limit) or (_hr(e) == _UNKNOWN_NAME and waited < min(limit, UNKNOWN_SECONDS)):
                time.sleep(0.25)
                continue
            raise


ISSUES = []  # сүүлийн зурлагад гарсан жижиг алдаанууд (тайланд)


def _issue(text):
    if len(ISSUES) < 200:
        ISSUES.append(text)


class Obj:
    """AutoCAD-ийн COM объект (IDispatch) -ийн нимгэн бүрхүүл."""
    __slots__ = ("_ole", "_name", "_ids")

    def __init__(self, ole, name="AutoCAD"):
        self._ole = ole
        self._name = name
        self._ids = {}

    def _dispid(self, name):
        if name not in self._ids:
            self._ids[name] = self._ole.GetIDsOfNames(name)
        return self._ids[name]

    def __repr__(self):
        return self._name

    def _invoke(self, name, flags, want, args):
        return self._ole.Invoke(self._dispid(name), 0, flags, want, *args)


def _wrap(r, name):
    if r is not None and hasattr(r, "GetIDsOfNames") and hasattr(r, "Invoke"):
        return Obj(r, name)
    return r


def _arg(a):
    return a._ole if isinstance(a, Obj) else a


def call(obj, name, *args):
    """obj.name(*args) (арга эсвэл параметртэй шинж чанар)."""
    try:
        r = _retry(lambda: obj._invoke(name, _METHOD | _GET, 1, [_arg(a) for a in args]))
    except Exception as e:
        raise AcadError(f"AutoCAD {obj._name}.{name} гүйцэтгэсэнгүй: {err_text(e)}")
    return _wrap(r, name)


def get(obj, name):
    try:
        r = _retry(lambda: obj._invoke(name, _GET | _METHOD, 1, []))
    except Exception as e:
        raise AcadError(f"AutoCAD {obj._name}.{name} уншиж чадсангүй: {err_text(e)}")
    return _wrap(r, name)


def put(obj, name, value, quiet=False):
    try:
        _retry(lambda: obj._invoke(name, _PUT, 0, [_arg(value)]))
        return True
    except Exception as e:
        if quiet:
            _issue(f"{obj._name}.{name}: {err_text(e)}")
            return False
        raise AcadError(f"AutoCAD {obj._name}.{name} тохируулж чадсангүй: {err_text(e)}")


def put_ref(obj, name, value):
    """Объект төрлийн шинж чанар (ActiveLayout, ActivePViewport)."""
    if put(obj, name, value, quiet=True):
        return True
    try:
        _retry(lambda: obj._invoke(name, _PUTREF, 0, [_arg(value)]))
        return True
    except Exception as e:
        raise AcadError(f"AutoCAD {obj._name}.{name} тохируулж чадсангүй: {err_text(e)}")


def wait_idle(app, seconds=30):
    """AutoCAD завгүй (файл нээж, команд гүйцэтгэж, цонх нээлттэй) байх үед хүлээнэ. Чөлөөлөгдвөл True."""
    end = time.time() + seconds
    while time.time() < end:
        try:
            st = call(app, "GetAcadState")
            if get(st, "IsQuiescent"):
                return True
        except AcadError:
            pass
        time.sleep(0.3)
    return False


def _dispatch(progid, active):
    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    o = win32com.client.GetActiveObject(progid) if active else win32com.client.Dispatch(progid)
    ole = getattr(o, "_oleobj_", o)
    try:
        ole = ole.QueryInterface(pythoncom.IID_IDispatch)
    except Exception:
        pass
    return Obj(ole, "Application")


def connect(start=True):
    """Нээлттэй AutoCAD-д холбогдоно, байхгүй бол асаана. (app, шинээр асаасан эсэх)."""
    try:
        import pythoncom  # noqa: F401
        import win32com.client  # noqa: F401
    except ImportError:
        raise AcadError("pywin32 сан алга. JARVIS-ийн суулгацыг шинэчилнэ үү (pip install pywin32).")
    started = False
    try:
        app = _dispatch("AutoCAD.Application", True)
    except Exception:
        if lt_only():
            raise AcadError(LT_MSG)
        if not start:
            raise AcadError("AutoCAD нээлттэй биш байна.")
        try:
            app = _dispatch("AutoCAD.Application", False)
        except Exception as e:
            if lt_only():
                raise AcadError(LT_MSG)
            raise AcadError(f"AutoCAD-ийг асааж чадсангүй ({err_text(e)}). Бүтэн AutoCAD суусан эсэхийг шалгана уу.")
        started = True
    end = time.time() + (120 if started else 20)
    last = None
    while time.time() < end:  # асаж дуустал хүлээнэ
        try:
            put(app, "Visible", True, quiet=True)
            get(get(app, "Documents"), "Count")
            last = None
            break
        except AcadError as e:
            last = e
            time.sleep(0.5)
    if last:
        raise last
    if not wait_idle(app, 30):
        raise AcadError("AutoCAD завгүй байна (команд ажиллаж эсвэл цонх нээлттэй байж магадгүй). "
                        "AutoCAD дээр Esc дараад дахин оролдоорой.")
    return app, started


def _variant(vals):
    import pythoncom
    import win32com.client
    return win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in vals])


def _objects(objs):
    import pythoncom
    import win32com.client
    return win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [_arg(o) for o in objs])


def _p3(p):
    return _variant((p[0], p[1], 0.0))


def diagnose():
    """'autocad shalga': холболтын алхам бүрийг шалгаж [(ok, алхам, тайлбар)] буцаана. Юу ч өөрчлөхгүй."""
    out = []

    def step(name, fn):
        try:
            v = fn()
            out.append((True, name, "" if v is None else str(v)[:150]))
            return v
        except Exception as e:
            out.append((False, name, str(e) if isinstance(e, AcadError) else err_text(e)))
            return None
    inst = installs()
    out.append((bool(inst["full"]), "Бүтэн AutoCAD суусан",
                ", ".join(inst["full"]) or ("зөвхөн LT: " + ", ".join(inst["lt"]) if inst["lt"] else "олдсонгүй")))

    def libs():
        import pythoncom  # noqa: F401
        import win32com.client  # noqa: F401
        return "pywin32 бэлэн"
    if not step("pywin32 сан", libs):
        return out
    app = step("Нээлттэй AutoCAD-д холбогдох", lambda: _dispatch("AutoCAD.Application", True))
    if not app:
        return out
    out[-1] = (True, out[-1][1], "холбогдлоо")
    step("AutoCAD хувилбар", lambda: get(app, "Version"))
    step("AutoCAD чөлөөтэй (команд, цонх нээлттэй биш)",
         lambda: "чөлөөтэй" if wait_idle(app, 5) else (_ for _ in ()).throw(AcadError("завгүй, Esc дарна уу")))
    docs = step("Зургийн жагсаалт", lambda: get(app, "Documents"))
    if docs:
        step("Нээлттэй зургийн тоо", lambda: get(docs, "Count"))
    doc = step("Идэвхтэй зураг", lambda: get(app, "ActiveDocument"))
    if doc:
        out.pop()
        step("Идэвхтэй зураг", lambda: get(doc, "Name"))
        step("Давхаргууд (Layers)", lambda: f"{get(get(doc, 'Layers'), 'Count')} давхарга")
        step("Загварын орон зай (ModelSpace)", lambda: f"{get(get(doc, 'ModelSpace'), 'Count')} объект")
        step("Хэмжих нэгж (INSUNITS)", lambda: call(doc, "GetVariable", "INSUNITS"))
        step("Одоогийн орон зай (CVPORT, 1 = цаас)", lambda: call(doc, "GetVariable", "CVPORT"))
        try:
            lays = get(doc, "Layouts")
            for i in range(get(lays, "Count")):
                lay = call(lays, "Item", i)
                lname = get(lay, "Name")
                if lname == "Model":
                    continue
                step(f"Хуудас \"{lname}\"", lambda lay=lay: (
                    f"хэвлэгч {get(lay, 'ConfigName')}, цаас {get(lay, 'CanonicalMediaName')}, "
                    f"нэгж {get(lay, 'PaperUnits')} (1 = мм)"))
                blk = get(lay, "Block")
                for j in range(get(blk, "Count")):
                    ent = call(blk, "Item", j)
                    if get(ent, "ObjectName") == "AcDbViewport":
                        step(f"  харах цонх {j}", lambda ent=ent: (
                            f"төв {tuple(round(v) for v in get(ent, 'Center'))[:2]}, "
                            f"{get(ent, 'Width'):.0f}x{get(ent, 'Height'):.0f}, масштаб {get(ent, 'CustomScale'):.5f}"))
        except AcadError as e:
            out.append((False, "Хуудаснууд", str(e)))
    return out


def diagnose_text(rows):
    return "\n".join(f"{'✅' if ok else '❌'} {name}" + (f": {d}" if d else "") for ok, name, d in rows)


def _add_layer(doc, name, color=None, desc=None, lineweight=None, linetype=None):
    layers = get(doc, "Layers")
    try:
        lay = call(layers, "Item", name)
    except AcadError:
        lay = call(layers, "Add", name)
    if color is not None:
        put(lay, "color", color, quiet=True)
    if desc:
        put(lay, "Description", desc, quiet=True)
    if lineweight is not None:
        put(lay, "Lineweight", lineweight, quiet=True)
    if linetype and linetype != "Continuous":
        lts = get(doc, "Linetypes")
        try:
            call(lts, "Item", linetype)
        except AcadError:
            for f in ("acadiso.lin", "acad.lin"):
                try:
                    call(lts, "Load", linetype, f)
                    break
                except AcadError:
                    continue
        put(lay, "Linetype", linetype, quiet=True)
    return lay


def _has_layer(doc, name):
    try:
        call(get(doc, "Layers"), "Item", name)
        return True
    except AcadError:
        return False


def _setup(doc, layers=None):
    for name, spec in (layers or LAYERS).items():
        if len(spec) == 2:
            _add_layer(doc, name, spec[0], spec[1])
        else:
            _add_layer(doc, name, spec[0], spec[3], spec[1], spec[2])
    _text_styles(doc)


def true_colors(doc, colors):
    """Давхаргын жинхэнэ (RGB) өнгө: {нэр: (r, g, b)}. Болохгүй бол давхаргын ойролцоо индекс өнгө хэвээр үлдэнэ."""
    done = 0
    for name, c in colors.items():
        try:
            lay = call(get(doc, "Layers"), "Item", name)
            tc = get(lay, "TrueColor")
            call(tc, "SetRGB", *[int(v) for v in c])
            if not put(lay, "TrueColor", tc, quiet=True):
                put_ref(lay, "TrueColor", tc)
            done += 1
        except Exception:       # өнгө бол чимэг: зураг үүнээс болж зогсохгүй
            continue
    return done


def _text_styles(doc):
    """JARVIS ба Standard хэв маягийг Arial (TrueType) болгоно: ө, ү, м² зөв харагдана."""
    try:
        styles = get(doc, "TextStyles")
    except AcadError as e:
        _issue(str(e))
        return
    for name in ("JARVIS", "Standard"):
        try:
            try:
                st = call(styles, "Item", name)
            except AcadError:
                st = call(styles, "Add", name)
            ok = False
            try:
                call(st, "SetFont", "Arial", False, False, 0, 34)
                ok = True
            except AcadError as e:
                _issue(str(e))
            if not ok:
                ok = put(st, "fontFile", "arial.ttf", quiet=True) or \
                    put(st, "fontFile", r"C:\Windows\Fonts\arial.ttf", quiet=True)
            put(st, "Height", 0.0, quiet=True)
            if name == "JARVIS":
                try:
                    put_ref(doc, "ActiveTextStyle", st)
                except AcadError as e:
                    _issue(str(e))
        except AcadError as e:
            _issue(str(e))


def new_document(app):
    """Шинэ зураг нээгээд, AutoCAD чөлөөлөгдтөл хүлээж, ActiveDocument-ийг дахин авна."""
    docs = get(app, "Documents")
    before = get(docs, "Count")
    was = set()
    for i in range(int(before)):
        try:
            was.add(str(get(call(docs, "Item", i), "Name")))
        except AcadError:
            continue
    call(docs, "Add")
    wait_idle(app, 60)
    doc, last = None, None
    end = time.time() + 30
    while time.time() < end:
        try:
            doc = get(app, "ActiveDocument")
            get(doc, "Name")
            get(doc, "Layers")
            if get(docs, "Count") > before:
                break
        except AcadError as e:
            last = e
        time.sleep(0.5)
    if doc is None:
        raise last or AcadError("Шинэ зураг нээгдсэнгүй.")
    if get(docs, "Count") <= before and str(get(doc, "Name")) in was:      # хэрэглэгчийн нээлттэй зураг: дээр нь зурж болохгүй
        raise AcadError("AutoCAD шинэ зураг нээсэнгүй. Таны нээлттэй зурагт хүрээгүй.")
    try:
        call(doc, "SetVariable", "INSUNITS", 4)  # мм
    except AcadError:
        pass
    return doc


def active_document(app):
    doc = get(app, "ActiveDocument")
    if doc is None:
        raise AcadError("AutoCAD-д нээлттэй зураг алга.")
    return doc


def _make(ms, op, ctx=None):
    """ctx: {"layer": идэвхтэй давхарга, "dimstyle": bool}. Объект идэвхтэй давхаргад үүснэ."""
    ctx = ctx or {}
    kind = op[0]
    if kind == "pline":
        flat = [c for pt in op[2] for c in pt]
        ent = call(ms, "AddLightWeightPolyline", _variant(flat))
        put(ent, "Closed", bool(op[3]))
    elif kind == "line":
        ent = call(ms, "AddLine", _p3(op[2]), _p3(op[3]))
    elif kind == "arc":
        ent = call(ms, "AddArc", _p3(op[2]), float(op[3]), op[4] % (2 * math.pi), op[5] % (2 * math.pi))
    elif kind == "circle":
        ent = call(ms, "AddCircle", _p3(op[2]), float(op[3]))
    elif kind == "ellipse":
        ent = call(ms, "AddEllipse", _p3(op[2]), _p3(op[3]), float(op[4]))
    elif kind == "text":
        ent = call(ms, "AddText", op[2], _p3(op[3]), float(op[4]))
        put(ent, "StyleName", "JARVIS", quiet=True)
        align = op[5] if len(op) > 5 else "c"
        if put(ent, "Alignment", 9 if align == "l" else 10, quiet=True):  # MiddleLeft / MiddleCenter
            put(ent, "TextAlignmentPoint", _p3(op[3]), quiet=True)
    elif kind == "dim":
        ent = call(ms, "AddDimAligned", _p3(op[2]), _p3(op[3]), _p3(op[4]))
        if not ctx.get("dimstyle"):
            _dim_overrides(ent, op)
        elif len(op) > 5 and ctx.get("dimsc") and float(op[5]) != ctx["dimsc"]:  # өөр масштабтай хуудас (ханын дэлгээс 1:50)
            put(ent, "ScaleFactor", float(op[5]), quiet=True)
        if len(op) > 7 and op[7]:  # хуудсан дээр 1:N-ээр зурсан: бодит урт = хэмжсэн x N
            put(ent, "ScaleFactor", 1.0, quiet=True)
            put(ent, "LinearScaleFactor", float(op[7]), quiet=True)
        if len(op) > 6 and op[6]:  # давхцахгүйн тулд бичгийг тусад нь байрлуулна
            put(ent, "TextMovement", 2, quiet=True)  # acMoveTextNoLeader
            put(ent, "TextPosition", _p3(op[6]), quiet=True)
    else:
        return None
    if ctx.get("layer") != op[1]:
        put(ent, "Layer", op[1])
    if ctx.get("track"):
        try:
            CREATED.append(str(get(ent, "Handle")))
        except AcadError:
            pass
    return _after(ms, ent, kind, op, ctx)


def _dim_overrides(ent, op):
    """Хэмжээсийн хэв маяг үүсээгүй үед объект бүр дээр тохируулна."""
    put(ent, "ScaleFactor", float(op[5]) if len(op) > 5 else DIM_SCALE, quiet=True)
    put(ent, "Arrowhead1Type", 4, quiet=True)  # архитектурын зураас
    put(ent, "Arrowhead2Type", 4, quiet=True)
    put(ent, "PrimaryUnitsPrecision", 0, quiet=True)
    put(ent, "TextStyle", "JARVIS", quiet=True)


def _after(ms, ent, kind, op, ctx=None):
    if kind == "line" and len(op) > 4 and op[4]:
        put(ent, "LinetypeScale", float(op[4]), quiet=True)
    if kind == "pline" and len(op) > 4 and op[4]:
        hl, pattern, scale = op[4]
        try:
            if pattern == "SOLID":
                h = call(ms, "AddHatch", 1, "SOLID", True)  # acHatchPatternTypePreDefined
                call(h, "AppendOuterLoop", _objects([ent]))
            else:
                # Хэрэглэгчийн тодорхойлсон (User defined) ташуу штрих: алхмыг мм-ээр шууд өгнө,
                # ANSI31-ийн масштаб/ISO тохиргооноос хамаарахгүй.
                h = call(ms, "AddHatch", 0, "_USER", True)  # acHatchPatternTypeUserDefined
                put(h, "PatternAngle", math.pi / 4, quiet=True)
                if pattern == "_USER_X":
                    put(h, "PatternDouble", True, quiet=True)  # торон (хоёр чиглэлтэй) штрих
                put(h, "PatternSpace", 3.175 * float(scale), quiet=True)
                call(h, "AppendOuterLoop", _objects([ent]))
                put(h, "PatternAngle", math.pi / 4, quiet=True)
                put(h, "PatternSpace", 3.175 * float(scale), quiet=True)
            call(h, "Evaluate")
            put(h, "Layer", hl, quiet=True)
            if ctx and ctx.get("track"):
                try:
                    CREATED.append(str(get(h, "Handle")))
                except AcadError:
                    pass
        except AcadError as e:
            _issue(f"штрих: {e}")  # штрихгүй үлдэнэ
    return ent


def _dimstyle(doc, scale):
    """JARVIS хэмжээсийн хэв маяг: архитектурын зураас, бүхэл мм, Arial, масштаб. Амжилттай бол True."""
    _setvars(doc, {"DIMSCALE": float(scale), "DIMBLK": "_ARCHTICK", "DIMDEC": 0, "DIMTXSTY": "JARVIS",
                   "DIMTXT": 2.5, "DIMTMOVE": 2, "DIMTSZ": 1.5, "DIMDLE": 1.5, "DIMEXE": 2.0, "DIMEXO": 2.0, "DIMGAP": 1.0, "DIMTAD": 1, "DIMTIH": 0, "DIMTOH": 0,
                   "DIMZIN": 8, "DIMLUNIT": 2})
    try:
        styles = get(doc, "DimStyles")
        try:
            ds = call(styles, "Item", "JARVIS")
        except AcadError:
            ds = call(styles, "Add", "JARVIS")
        call(ds, "CopyFrom", doc)
        put_ref(doc, "ActiveDimStyle", ds)
        return True
    except AcadError as e:
        _issue(f"хэмжээсийн хэв маяг: {e}")
        return False


SWEPT = [0]     # сүүлийн draw, make_sheets хэдэн үлдэгдэл объект арилгасан
REPLACED = [0]  # сүүлийн draw(replace=...) хэдэн объект устгасан
MADE = {}     # draw(groups=...): {хуудас: [Handle]}
CREATED = []  # draw(track=True) үед JARVIS-ийн үүсгэсэн объектуудын Handle (дараа нь засахад)


def draw(doc, ops, zoom=True, space=None, layers=None, track=False, replace=(), groups=None, dimsc=None, sweep=None):
    """Үйлдлүүдийг нэг Undo mark дотор зурна. Зурсан объектын тоо буцаана. Жижиг алдаанууд ISSUES-д.
    track: үүсгэсэн объектын Handle-ийг CREATED-д хадгална. replace: эхлээд эдгээр Handle-тэй (JARVIS-ийн өмнө
    зурсан) объектуудыг устгана — хэрэглэгчийн өөрөө зурсан зүйлд хүрэхгүй, бүгд нэг Undo.
    groups: үйлдэл бүрийн хуудасны нэр; өгвөл хуудас тус бүрийн Handle MADE-д орно. dimsc: зурагт байгаа хэмжээсийн
    хэв маягийн масштаб (хэсэгчлэн зурахад үлдсэн хэмжээсүүдийн хэмжээг өөрчлөхгүйн тулд).
    sweep: (үлдэх Handle-ууд, бүх хуудасны үйлдэл): өмнөх засвараас тэмдэглэлгүй үлдсэн объектыг leftovers-оор олж арилгана."""
    del ISSUES[:]
    SWEPT[0] = 0
    del CREATED[:]
    MADE.clear()
    if dimsc:                       # хэсэгчилсэн засвар: байгаа давхаргын өнгө, тохиргоог хэвээр үлдээнэ
        layers = {k: v for k, v in (layers or LAYERS).items() if not _has_layer(doc, k)}
        for name, spec in layers.items():
            _add_layer(doc, name, spec[0], spec[-1], *(spec[1:3] if len(spec) > 2 else ()))
    else:
        _setup(doc, layers)
    ms = space if space is not None else get(doc, "ModelSpace")
    count = 0
    ctx = {"layer": None, "dimstyle": False}
    dims = [o for o in ops if o[0] == "dim"]
    if dims:
        ctx["dimsc"] = float(dimsc) if dimsc else float(dims[0][5]) if len(dims[0]) > 5 else DIM_SCALE
        ctx["dimstyle"] = _dimstyle(doc, ctx["dimsc"])
    lay_objs = {}
    # давхаргаар нь бүлэглэвэл "идэвхтэй давхарга" -г цөөн удаа солино (COM дуудлага цөөрнө)
    order = {}
    for o in ops:
        order.setdefault(o[1], len(order))
    ops = sorted(zip(ops, groups or [None] * len(ops)), key=lambda o: order[o[0][1]])
    call(doc, "StartUndoMark")
    failed = 0
    try:
        gone = erase(doc, replace)
        REPLACED[0] = gone
        if sweep:
            SWEPT[0] += erase(doc, leftovers(ms, *sweep))
        ctx["track"] = track
        for op, group in ops:
            before = len(CREATED)
            if op[1] != ctx["layer"] and space is None:
                try:
                    if op[1] not in lay_objs:
                        lay_objs[op[1]] = call(get(doc, "Layers"), "Item", op[1])
                    put_ref(doc, "ActiveLayer", lay_objs[op[1]])
                    ctx["layer"] = op[1]
                except AcadError as e:
                    _issue(f"ActiveLayer {op[1]}: {e}")
                    ctx["layer"] = None
            try:
                if _make(ms, op, ctx) is not None:
                    count += 1
            except AcadError as e:
                failed += 1
                _issue(f"{op[0]} ({op[1]}): {e}")
                if failed > 25 and failed > count:  # бараг бүгд бүтэлгүйтвэл зогсооно
                    raise
            finally:
                if groups:
                    MADE.setdefault(group, []).extend(CREATED[before:])
    finally:
        try:
            call(doc, "EndUndoMark")
        except AcadError:
            pass
    if zoom:
        try:
            call(get(doc, "Application"), "ZoomExtents")
        except AcadError:
            pass
    return count


def _selection(doc):
    try:
        ss = get(doc, "PickfirstSelectionSet")
        return [call(ss, "Item", i) for i in range(get(ss, "Count"))]
    except Exception:
        return []


def _segments(ent):
    """Шугам / полилинийн хэрчмүүд [(p0, p1)]."""
    name = get(ent, "ObjectName")
    if name == "AcDbLine":
        s, e = get(ent, "StartPoint"), get(ent, "EndPoint")
        return [((s[0], s[1]), (e[0], e[1]))]
    if name == "AcDbPolyline":
        c = list(get(ent, "Coordinates"))
        pts = list(zip(c[0::2], c[1::2]))
        segs = list(zip(pts, pts[1:]))
        if get(ent, "Closed") and len(pts) > 2:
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
    lo, hi = call(doc, "GetVariable", "EXTMIN"), call(doc, "GetVariable", "EXTMAX")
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
    ms = get(doc, "ModelSpace")
    for i in range(get(ms, "Count")):
        ent = call(ms, "Item", i)
        lay = str(get(ent, "Layer"))
        if any(h in lay.lower() for h in WALL_LAYER_HINTS):
            found.append(ent)
            layers.add(lay)
    return found, (f"{', '.join(sorted(layers))} давхарга дээрх {len(found)} объект" if found
                   else "ханын нэртэй давхарга олдсонгүй")


def move_layer(doc, ents, layer):
    _setup(doc)
    _add_layer(doc, layer)
    call(doc, "StartUndoMark")
    try:
        n = 0
        for ent in ents:
            put(ent, "Layer", layer)
            n += 1
    finally:
        try:
            call(doc, "EndUndoMark")
        except AcadError:
            pass
    return n


def _setvars(doc, values):
    for k, v in values.items():
        try:
            call(doc, "SetVariable", k, v)
        except AcadError:
            pass


def _pick_media(lay):
    try:
        names = list(call(lay, "GetCanonicalMediaNames"))
    except AcadError:
        return None
    for want in (("A3", "full_bleed", "420"), ("A3", "420"), ("A3",)):
        for n in names:
            if all(w.lower() in n.lower() for w in want):
                return n
    return None


def _zoom_window(app, lo, hi):
    call(app, "ZoomWindow", _p3(lo), _p3(hi))


def _view_state(doc):
    """Идэвхтэй харах цонхны төв (VIEWCTR) ба өндөр (VIEWSIZE), загварын нэгжээр."""
    c = call(doc, "GetVariable", "VIEWCTR")
    h = call(doc, "GetVariable", "VIEWSIZE")
    return (float(c[0]), float(c[1])), float(h)


def _cvport(doc):
    try:
        return int(call(doc, "GetVariable", "CVPORT"))
    except Exception:
        return -1


def _cmd(app, doc, text):
    """AutoCAD-ийн командын мөр рүү команд илгээгээд дуустал хүлээнэ."""
    wait_idle(app, 15)
    call(doc, "SendCommand", text + "\n")
    wait_idle(app, 15)


def _find_viewport(doc, w, h):
    """Цаасан орон зай дахь w x h хэмжээтэй харах цонх (сүүлийнх)."""
    ps = get(doc, "PaperSpace")
    found = None
    for i in range(get(ps, "Count")):
        ent = call(ps, "Item", i)
        if get(ent, "ObjectName") == "AcDbViewport":
            try:
                if abs(float(get(ent, "Width")) - w) < 1 and abs(float(get(ent, "Height")) - h) < 1:
                    found = ent
            except AcadError:
                pass
    return found


def _vp_view(app, doc, vp):
    """Харах цонхны жинхэнэ байдал, цонх руу орохгүйгээр: ((төв x, y), өндөр, төлөв) загварын нэгжээр.
    DXF 12 (төв), 17 (чиглэсэн цэг), 45 (өндөр), 68 (төлөв: 0 унтраалттай, -1 харагдахгүй байгаа, 1+ зурагдаж байгаа)."""
    handle = str(get(vp, "Handle"))
    call(doc, "SetVariable", "USERS5", "")
    _cmd(app, doc, '(progn (setq jv_e (entget (handent "%s"))) (setvar "USERS5" (strcat (rtos (+ (cadr (assoc 12 jv_e)) (cadr (assoc 17 jv_e))) 2 3) " " '
                   '(rtos (+ (caddr (assoc 12 jv_e)) (caddr (assoc 17 jv_e))) 2 3) " " (rtos (cdr (assoc 45 jv_e)) 2 3) " " (itoa (cdr (assoc 68 jv_e))))) (setq jv_e nil) (princ))' % handle)
    x, y, vh, on = (float(v) for v in str(call(doc, "GetVariable", "USERS5")).split())
    return (x, y), vh, int(on)


def _aim_viewport(app, doc, vp, center, sc, h):
    """Цонхыг идэвхжүүлэхгүйгээр зөвхөн шинж чанараар нь (CustomScale, Target) чиглүүлж, зурагт хадгалагдсан утгаар нь шалгана. (зөв эсэх, баримт)"""
    put(vp, "CustomScale", 1.0 / sc)
    put(vp, "Target", _p3((0.0, 0.0)))
    (x, y), _, _ = _vp_view(app, doc, vp)
    put(vp, "Target", _p3((center[0] - x, center[1] - y)))
    put(vp, "CustomScale", 1.0 / sc)
    try:
        call(doc, "Regen", 0)
    except AcadError:
        pass
    (x, y), vh, on = _vp_view(app, doc, vp)
    want = h * sc
    good = on > 0 and abs(x - center[0]) < want * 0.02 and abs(y - center[1]) < want * 0.02 and abs(vh - want) < want * 0.03
    return good, f"төв ({x:.0f}, {y:.0f}) / хүссэн ({center[0]:.0f}, {center[1]:.0f}), өндөр {vh:.0f} / {want:.0f}, төлөв {on}"


def _frame_viewport(app, doc, vp, center, sc, w, h):
    """Харах цонхыг загварын center цэг дээр 1:sc болгоно. (асуудал эсвэл None, баримт текст).
    Эхлээд цонхны шинж чанараар (цонх руу орох шаардлагагүй), болохгүй бол AutoCAD-ийн командуудаар (MSPACE, ZOOM W, ZOOM XP, PSPACE),
    эцэст нь COM-оор. Аль нь ч уншиж шалгасан байж л зөвд тооцогдоно."""
    try:
        good, f = _aim_viewport(app, doc, vp, center, sc, h)
    except (AcadError, ValueError, TypeError) as e:
        good, f = False, str(e)
    if good:
        return None, "шинж чанараар: " + f
    aimed = "шинж чанараар: " + f
    want_h = h * sc
    lo = (center[0] - w * sc / 2, center[1] - want_h / 2)
    hi = (center[0] + w * sc / 2, center[1] + want_h / 2)

    def state():
        cv = _cvport(doc)
        try:
            (cx, cy), vh = _view_state(doc)
            scale = float(get(vp, "CustomScale"))
        except Exception as e:
            return False, f"CVPORT {cv}, уншиж чадсангүй: {e}"
        good = (cv > 1 and abs(cx - center[0]) < want_h * 0.02 and abs(cy - center[1]) < want_h * 0.02
                and abs(vh - want_h) < want_h * 0.03 and abs(scale * sc - 1) < 0.02)
        return good, (f"CVPORT {cv}, төв ({cx:.0f}, {cy:.0f}) / хүссэн ({center[0]:.0f}, {center[1]:.0f}), "
                      f"өндөр {vh:.0f} / {want_h:.0f}, масштаб 1:{(1 / scale) if scale else 0:.0f}")
    facts = [aimed]
    good = False
    osmode = None
    try:  # бичсэн координат объект руу "наалдахгүй"
        osmode = call(doc, "GetVariable", "OSMODE")
        _setvars(doc, {"OSMODE": 0, "OSNAPCOORD": 1})
    except AcadError:
        pass
    try:
        _cmd(app, doc, "_.MSPACE")
        # ZOOM Center: төв цэг ба масштабыг (nXP) нэг командаар
        _cmd(app, doc, f"_.ZOOM _C {center[0]:.2f},{center[1]:.2f} {1.0 / sc:.6f}XP")
        good, f = state()
        facts.append("ZOOM C: " + f)
        if not good:
            _cmd(app, doc, f"_.ZOOM _W {lo[0]:.2f},{lo[1]:.2f} {hi[0]:.2f},{hi[1]:.2f}")
            _cmd(app, doc, f"_.ZOOM {1.0 / sc:.6f}XP")
            good, f = state()
            facts.append("ZOOM W: " + f)
    except AcadError as e:
        facts.append("Команд: " + str(e))
    if not good:
        try:  # нөөц: COM
            call(vp, "Display", True)
            put(doc, "MSpace", True, quiet=True)        # Autodesk-ийн заавар: цонхыг идэвхжүүлэхээс ӨМНӨ MSpace = True
            put_ref(doc, "ActivePViewport", vp)
            _zoom_window(app, lo, hi)
            put(vp, "CustomScale", 1.0 / sc)
            good, f = state()
        except AcadError as e:
            f = str(e)
        facts.append("COM: " + f)
    try:
        _cmd(app, doc, "_.PSPACE")
    except AcadError:
        pass
    if osmode is not None:
        _setvars(doc, {"OSMODE": osmode})
    return (None if good else "харах цонхыг тааруулж чадсангүй"), "; ".join(facts)


def _page_setup(app, doc, lay):
    """A3, мм, DWG To PDF, 1:1, monochrome. Дараа нь уншиж шалгана. (асуудлын жагсаалт, баримт текст)."""
    probs = []
    put(lay, "ConfigName", "DWG To PDF.pc3", quiet=True)
    try:
        call(lay, "RefreshPlotDeviceInfo")
    except AcadError as e:
        probs.append(str(e))
    media = _pick_media(lay)
    if media:
        put(lay, "CanonicalMediaName", media, quiet=True)
    else:
        probs.append("A3 цаасны нэр олдсонгүй")
    put(lay, "PaperUnits", 1, quiet=True)        # acMillimeters
    put(lay, "PlotRotation", 0, quiet=True)
    put(lay, "PlotType", 5, quiet=True)          # acLayout
    put(lay, "UseStandardScale", True, quiet=True)
    put(lay, "StandardScale", 16, quiet=True)    # ac1_1
    put(lay, "StyleSheet", "monochrome.ctb", quiet=True)
    put(lay, "ShowPlotStyles", True, quiet=True)
    try:
        call(doc, "Regen", 1)
    except AcadError:
        pass
    got = {}
    for k in ("ConfigName", "CanonicalMediaName", "PaperUnits"):
        try:
            got[k] = get(lay, k)
        except AcadError as e:
            got[k] = f"? ({e})"
    if "pdf" not in str(got["ConfigName"]).lower():
        probs.append(f"хэвлэгч {got['ConfigName']}")
    if "a3" not in str(got["CanonicalMediaName"]).lower():
        probs.append(f"цаас {got['CanonicalMediaName']}")
    if got["PaperUnits"] != 1:
        probs.append(f"цаасны нэгж {got['PaperUnits']} (1 = мм)")
    facts = f"хэвлэгч {got['ConfigName']}, цаас {got['CanonicalMediaName']}, нэгж {got['PaperUnits']}"
    return probs, facts


def layout_name(name):
    """AutoCAD-ийн хуудасны (layout) нэр: < > / \\ " : ; ? * | , = ` тэмдэгт орж болохгүй (Layouts.Add "Invalid input" өгдөг),
    командын мөрөнд хоосон зай асуудалгүй байхаар доогуур зураас."""
    return re.sub(r"\s+", "_", re.sub(r'[<>/\\":;?*|,=`]+', " ", str(name)).strip())[:200]


def _clear_layout(lay):
    """Ижил нэртэй хуудас үлдсэн бол хуучин агуулгыг нь арилгана (шинэ зураг дээр нь давхарлахгүй)."""
    try:
        block = get(lay, "Block")
        for i in range(int(get(block, "Count")) - 1, -1, -1):
            ent = call(block, "Item", i)
            if i > 0 or get(ent, "ObjectName") != "AcDbViewport":
                call(ent, "Delete")
    except AcadError as e:
        _issue(f"хуучин хуудас цэвэрлэх: {e}")


def alive(doc, handles):
    """Эдгээр объект зурагт байгаа эсэхийг цөөн түүврээр шалгана (Ctrl+Z, гараар устгасныг мэдэхийн тулд)."""
    hs = list(handles)
    for h in dict.fromkeys(hs[:1] + hs[len(hs) // 2:len(hs) // 2 + 1] + hs[-1:]):
        try:
            get(call(doc, "HandleToObject", h), "ObjectName")
        except AcadError:
            return False
    return bool(hs)


def erase(doc, handles):
    n = 0
    for h in handles:
        try:
            ent = call(doc, "HandleToObject", h)
        except AcadError:
            continue        # аль хэдийн устсан
        try:
            call(ent, "Delete")
            n += 1
        except AcadError as e:              # түгжээтэй давхарга: тайлж устгаад буцааж түгжинэ
            try:
                lay = call(get(doc, "Layers"), "Item", get(ent, "Layer"))
                if not get(lay, "Lock"):
                    raise e
                put(lay, "Lock", False)
                try:
                    call(ent, "Delete")
                    n += 1
                finally:
                    put(lay, "Lock", True, quiet=True)
            except AcadError as e2:
                _issue(f"хуучин объект {h} устгах: {e2}")
    return n


def _spot(kind, pts, tol, r=0.0):
    return (kind, round(r / tol)) + tuple(round(c / tol) for p in pts for c in p[:2])


def _op_spots(op, tol):
    """Үйлдлийн байрлалын хээ. Бичвэрийг агуулгаар нь биш, зөвхөн байраар нь: нэг цэгт хоёр бичиг байж болохгүй."""
    k = op[0]
    if k == "text":                         # торны зах дээр буусан цэгийг хөрш нүдээр нь ч олно
        x, y = op[3][0] / tol, op[3][1] / tol
        return [("text", 0, a, b) for a in {round(x - 0.4), round(x + 0.4)} for b in {round(y - 0.4), round(y + 0.4)}]
    if k == "pline":
        return [_spot(k, op[2], tol)]
    if k in ("line", "dim"):
        return [_spot(k, op[2:4], tol)]
    return [_spot(k, [op[2]], tol, op[3])] if k in ("arc", "circle") else []


def _ent_spot(ent, name, tol):
    if name == "AcDbText":
        p = get(ent, "InsertionPoint" if get(ent, "Alignment") == 0 else "TextAlignmentPoint")
        return _spot("text", [p], tol)
    if name == "AcDbPolyline":
        c = list(get(ent, "Coordinates"))
        return _spot("pline", list(zip(c[0::2], c[1::2])), tol)
    if name == "AcDbLine":
        return _spot("line", [get(ent, "StartPoint"), get(ent, "EndPoint")], tol)
    if name == "AcDbAlignedDimension":
        return _spot("dim", [get(ent, "ExtLine1Point"), get(ent, "ExtLine2Point")], tol)
    if name in ("AcDbArc", "AcDbCircle"):
        return _spot(name[4:].lower(), [get(ent, "Center")], tol, get(ent, "Radius"))
    return None


def leftovers(block, keep, ops, tol=1.0, view=None):
    """Өмнөх засвараас үлдсэн, тэмдэглэлд байхгүй JARVIS-ийн объектын Handle-ууд. Хэрэглэгчийн зурсныг дараахаар ялгана:
    1) JARVIS-ийн давхаргад байгаа бөгөөд одоогийн зургийн объекттой яг нэг байранд давхарласан нь үлдэгдэл;
    2) JARVIS нэг зурлагыг тасралтгүй зурдаг тул Handle нь тийм давхарласан объектуудын дунд орсон нь ч мөн тэр зурлагынх.
    view: (өргөн, өндөр) өгвөл ийм хэмжээтэй хуучин харах цонхыг ч оруулна."""
    import jarvis_acadpro as PR
    keep, mine, rows, out = set(keep), {*LAYERS, *PR.LAYERS, *(o[1] for o in ops)}, [], []
    count = int(get(block, "Count"))
    if count <= len(keep):                      # илүү объект алга: том зургийг нэг бүрчлэн уншихгүй
        return []
    for i in range(count):
        try:
            ent = call(block, "Item", i)
            h = str(get(ent, "Handle"))
            if h in keep:
                continue
            name, layer = str(get(ent, "ObjectName")), str(get(ent, "Layer"))
            if name == "AcDbViewport":
                if view and i and layer == "A-ANNO-VPRT" and abs(get(ent, "Width") - view[0]) < 0.5 and abs(get(ent, "Height") - view[1]) < 0.5:
                    out.append(h)
            elif layer in mine:
                rows.append((int(h, 16), h, _ent_spot(ent, name, tol)))
        except (AcadError, TypeError, ValueError):
            continue
    if not rows:
        return out
    want = {}
    for o in ops:
        for q in _op_spots(o, tol):
            want[q] = want.get(q, 0) + 1
    rows.sort()
    runs, seen = [], {}
    for k, (_, _, q) in enumerate(rows):            # нэг зурлагад нэг байр давтагдахгүй: давтагдвал дараагийн зурлага эхэлсэн
        if q in want:
            if not runs or seen.get(q, 0) >= want[q]:
                runs.append([])
                seen = {}
            seen[q] = seen.get(q, 0) + 1
            runs[-1].append(k)
    gone = {k for r in runs for k in r}
    for r in runs:
        if len(r) >= 3:
            gone.update(range(r[0], r[-1] + 1))
    return out + [rows[k][1] for k in sorted(gone)]


def rename_sheet(doc, old, new, num, paper):
    """Агуулга нь хэвээр, зөвхөн дарааллын дугаар нь шилжсэн хуудас: нэр, штампын "k/n"-ийг сольно. Болоогүй бол False."""
    try:
        lay = call(get(doc, "Layouts"), "Item", layout_name(old))
        done = False
        for h in paper:
            try:
                ent = call(doc, "HandleToObject", h)
                if get(ent, "ObjectName") == "AcDbText" and re.fullmatch(r"\d+/\d+", str(get(ent, "TextString"))):
                    put(ent, "TextString", num)
                    done = True
                    break
            except AcadError:
                continue
        if done and layout_name(old) != layout_name(new):
            put(lay, "Name", layout_name(new))
        return done
    except AcadError as e:
        _issue(f"{old} дугаар солих: {e}")
        return False


def sweep_sheet(doc, lay, sh, keep=()):
    """Хуудас (layout) дээр өмнөх засвараас үлдсэн хүрээ, штамп, харах цонх, шууд зурсан зургийг арилгана."""
    import jarvis_acadpro as PR
    try:
        return erase(doc, leftovers(get(lay, "Block"), keep, list(sh["paper"]) + PR.to_paper(sh["ops"], sh["center"], sh["sc"]), 0.1,
                                    (PR.VIEW[2] - PR.VIEW[0], PR.VIEW[3] - PR.VIEW[1])))
    except AcadError as e:
        _issue(f"хуудасны үлдэгдэл: {e}")
        return 0


def make_sheets(app, doc, res, out_dir=None, pdf=False, only=None, was=None, before_save=None):
    """Хуудас бүрт A3 layout: хүрээ, штамп, 1:N харах цонх. out_dir өгвөл DWG ба PDF хадгална.
    only: зөвхөн эдгээр дугаартай хуудсыг зурна, бусад нь зурагт байгаагаараа үлдэнэ.
    was: {дугаар: (өмнөх нэр, JARVIS-ийн хуудсан дээр зурсан Handle-ууд)}: тэр хуудсыг хэвээр нь ашиглаж, зөвхөн эдгээрийг солино.
    before_save(out): DWG хадгалахын өмнө дуудна (хуудас бүрийн Handle-ийг зурагт тэмдэглэхэд).
    {'layouts': [...], 'pdf': [...], 'dwg': path, 'errors': [...], 'handles': {хуудас: [хуудсан дээрх объектын Handle]}}"""
    import jarvis_acadpro as PR
    out = {"layouts": [], "pdf": [], "dwg": None, "errors": [], "facts": [], "handles": {}}
    looking = None
    if only is not None:
        try:
            looking = str(get(get(doc, "ActiveLayout"), "Name"))        # засварын дараа хэрэглэгчийг байсан хуудсанд нь буцаана
        except AcadError:
            pass
    _setvars(doc, {"DIMTXSTY": "JARVIS", "LWDISPLAY": 1, "PSLTSCALE": 0, "LTSCALE": 1.0, "MSLTSCALE": 0, "BACKGROUNDPLOT": 0,
                   "LAYOUTCREATEVIEWPORT": 0})
    _add_layer(doc, "A-ANNO-VPRT", 8, "Харах цонхны хүрээ (хэвлэгдэхгүй)")
    try:
        put(call(get(doc, "Layers"), "Item", "A-ANNO-VPRT"), "Plottable", False, quiet=True)
    except AcadError:
        pass
    layouts = get(doc, "Layouts")
    vx0, vy0, vx1, vy1 = PR.VIEW
    for i, sh in enumerate(res["sheets"]):
        name = layout_name(sh["name"])
        if only is not None and i not in only:
            out["layouts"].append(name)
            continue
        start, kept = len(CREATED), False
        try:
            try:
                if was and i in was:            # хэрэглэгчийн хуудсан дээр нэмсэн зүйлд хүрэхгүй
                    lay = call(layouts, "Item", layout_name(was[i][0]))
                    erase(doc, was[i][1])
                    SWEPT[0] += sweep_sheet(doc, lay, sh)
                    if layout_name(was[i][0]) != name:
                        put(lay, "Name", name)
                    kept = True
                else:
                    lay = call(layouts, "Item", name)
                    _clear_layout(lay)
            except AcadError:
                lay, kept = call(layouts, "Add", name), False
            # Layout-ыг командаар идэвхжүүлбэл AutoCAD түүнийг бүрэн эхлүүлнэ (харах цонх асах боломжтой болно)
            try:
                _cmd(app, doc, "\x03\x03_.LAYOUT _S " + name)
            except AcadError:
                pass
            try:
                if get(get(doc, "ActiveLayout"), "Name") != name:
                    put_ref(doc, "ActiveLayout", lay)
            except AcadError:
                put_ref(doc, "ActiveLayout", lay)
            wait_idle(app)
            try:
                _cmd(app, doc, "_.PSPACE")
            except AcadError:
                pass
            probs, pfacts = _page_setup(app, doc, lay)   # эхлээд цаас (A3, мм), дараа нь зураг
            out["facts"].append(f"{name}: {pfacts}")
            for pr in probs:
                out["errors"].append(f"{name}: {pr}")
            ps = get(doc, "PaperSpace")
            # шинэ layout-д автоматаар үүссэн харах цонхыг устгана (хуудасны өөрийнхийг биш)
            try:
                for k in range(get(ps, "Count") - 1, 0, -1) if not kept else ():
                    ent = call(ps, "Item", k)
                    if get(ent, "ObjectName") == "AcDbViewport":
                        call(ent, "Delete")
            except AcadError:
                pass
            for op in sh["paper"]:
                _make(ps, op, {"track": True})
            # Харах цонхыг MVIEW командаар үүсгэвэл AutoCAD өөрөө асаана
            vp = None
            try:
                _cmd(app, doc, f"_.MVIEW {vx0:.1f},{vy0:.1f} {vx1:.1f},{vy1:.1f}")
                vp = _find_viewport(doc, vx1 - vx0, vy1 - vy0)
            except AcadError as e:
                _issue(f"MVIEW: {e}")
            if vp is None:
                vp = call(ps, "AddPViewport", _p3(((vx0 + vx1) / 2, (vy0 + vy1) / 2)), vx1 - vx0, vy1 - vy0)
                call(vp, "Display", True)
            put(vp, "Layer", "A-ANNO-VPRT", quiet=True)
            put(vp, "ViewportOn", True, quiet=True)
            # Хуудас дэлгэцэнд бүтнээрээ харагдаж байх ёстой: дэлгэцийн гаднах харах цонхыг AutoCAD идэвхгүй болгодог
            _zoom_window(app, (-5, -5), (PR.A3[0] + 5, PR.A3[1] + 5))
            problem, vfacts = _frame_viewport(app, doc, vp, sh["center"], sh["sc"], vx1 - vx0, vy1 - vy0)
            out["facts"].append(f"{name}: {vfacts}")
            if problem and sh.get("ops"):
                # Харах цонх баталгаажаагүй: буруу масштабтай PDF гаргахгүйн тулд цонхыг устгаж,
                # тухайн давхрын зургийг хуудсан дээр яг 1:N-ээр шууд зурна (масштаб тооцоогоор баталгаатай).
                try:
                    call(vp, "Delete")
                except AcadError:
                    pass
                vp = None
                paper_ops = PR.to_paper(sh["ops"], sh["center"], sh["sc"])
                errs = []
                for op in paper_ops:  # хэмжээсийн хэв маягийг (загварынх) өөрчлөхгүй, объект бүр дээр тохируулна
                    try:
                        _make(ps, op, {"layer": None, "dimstyle": False, "track": True})
                    except AcadError as e:
                        errs.append(str(e))
                out["facts"].append(f"{name}: харах цонх баталгаажаагүй тул зургийг хуудсан дээр 1:{sh['sc']}-ээр "
                                    f"шууд зурлаа ({len(paper_ops)} объект, {len(errs)} алдаа). Масштаб зөв.")
                out.setdefault("paper_direct", []).append(name)
            elif problem:
                out["errors"].append(f"{name}: {problem}. Энэ хуудасны масштаб штампныхаас зөрж магадгүй, PDF-ийг бүү ашигла.")
                out.setdefault("bad_scale", []).append(name)
            if vp is not None:
                put(vp, "DisplayLocked", True, quiet=True)
                try:
                    CREATED.append(str(get(vp, "Handle")))
                except AcadError:
                    pass
            if only is not None:
                put(lay, "TabOrder", i + 1, quiet=True)
            _zoom_window(app, (-5, -5), (PR.A3[0] + 5, PR.A3[1] + 5))  # хуудас бүтнээрээ харагдана
            out["layouts"].append(name)
            if out_dir and pdf:
                f = os.path.join(str(out_dir), re.sub(r"[^\w\-. ]", "_", name) + ".pdf")
                try:
                    call(get(doc, "Plot"), "PlotToFile", f)
                    wait_idle(app, 60)
                    out["pdf"].append(f)
                except AcadError as e:
                    out["errors"].append(f"{name} PDF: {e}")
        except Exception as e:
            out["errors"].append(f"{name}: {err_text(e) if not isinstance(e, AcadError) else e}")
        out["handles"][name] = CREATED[start:]
    # Үнэхээр үүссэн хуудсыг AutoCAD-аас нь дахин шалгана: зөвхөн түүнийг "зурсан" гэж хэлнэ
    there = []
    for name in out["layouts"]:
        try:
            call(layouts, "Item", name)
            there.append(name)
        except AcadError:
            pass
    out["layouts"] = there
    out["missing"] = [n for n in (layout_name(sh["name"]) for sh in res["sheets"]) if n not in there]
    out["thin"] = []        # хуудас байгаа ч хүрээ, штамп, харах цонх нь дутуу
    for sh in res["sheets"]:
        name = layout_name(sh["name"])
        if name in there:
            try:
                if int(get(get(call(layouts, "Item", name), "Block"), "Count")) <= 0.9 * len(sh["paper"]):
                    out["thin"].append(name)
            except AcadError as e:
                _issue(f"{name} агуулга шалгах: {e}")
    # AutoCAD-ийн хоосон Layout1, Layout2-ыг устгана (буруу хуудас нээхгүйн тулд)
    if out["layouts"]:
        for name in ("Layout1", "Layout2"):
            try:
                call(call(layouts, "Item", name), "Delete")
            except AcadError:
                pass
    # Эцэст нь Model таб руу буцаж бүх зургийг харуулна
    try:
        put(doc, "ActiveSpace", 1)  # acModelSpace
        call(app, "ZoomExtents")
    except AcadError as e:
        _issue(f"Model таб: {e}")
    if only is not None:
        try:
            call(doc, "Regen", 1)           # acAllViewports: устсан бичиг дэлгэцэнд үлдэж харагдахгүй
        except AcadError as e:
            _issue(f"Regen: {e}")
    if looking and looking != "Model":
        try:
            put_ref(doc, "ActiveLayout", call(layouts, "Item", looking))
        except AcadError:
            pass                    # тэр хуудас нь нэрээ сольсон эсвэл хасагдсан
    if before_save:
        before_save(out)
    if out_dir:
        try:
            dwg = os.path.join(str(out_dir), "plan.dwg")
            try:
                same = os.path.normcase(str(get(doc, "FullName"))) == os.path.normcase(dwg)
            except AcadError:
                same = False
            call(doc, "Save") if same else call(doc, "SaveAs", dwg)
            out["dwg"] = dwg
        except AcadError as e:
            out["errors"].append(f"DWG хадгалах: {e}")
    return out


def layout_names(doc):
    """Зургийн хуудсуудын нэр (Model-оос бусад)."""
    layouts = get(doc, "Layouts")
    return [n for n in (str(get(call(layouts, "Item", i), "Name")) for i in range(int(get(layouts, "Count")))) if n != "Model"]


def export_pdfs(app, doc, out_dir, names=None):
    """Зургийн хуудсуудыг (names эсвэл Model-оос бусад бүгд) PDF болгоно. (файлууд, алдаа)."""
    files, errs = [], []
    layouts = get(doc, "Layouts")
    if not names:
        names = []
        for i in range(int(get(layouts, "Count"))):
            lay = call(layouts, "Item", i)
            n = str(get(lay, "Name"))
            if n != "Model":
                names.append((int(get(lay, "TabOrder")), n))
        names = [n for _, n in sorted(names)]
    os.makedirs(str(out_dir), exist_ok=True)
    for name in names:
        try:
            put_ref(doc, "ActiveLayout", call(layouts, "Item", name))
            wait_idle(app)
            f = os.path.join(str(out_dir), re.sub(r"[^\w\-. ]", "_", name) + ".pdf")
            call(get(doc, "Plot"), "PlotToFile", f)
            wait_idle(app, 60)
            files.append(f)
        except AcadError as e:
            errs.append(f"{name}: {e}")
    return files, errs


def find_document(app, path):
    """Нээлттэй зургуудаас path-тай тохирохыг олно (эсвэл None)."""
    want = os.path.normcase(os.path.abspath(str(path)))
    try:
        docs = get(app, "Documents")
        for i in range(int(get(docs, "Count"))):
            d = call(docs, "Item", i)
            try:
                if os.path.normcase(os.path.abspath(str(get(d, "FullName")))) == want:
                    return d
            except AcadError:
                continue
    except AcadError:
        pass
    return None


def save_plan_info(doc, info, dwg_path=None):
    """Планыг зургийн дотор (Drawing Properties → Custom: JARVIS_PLAN) ба DWG-ийн хажууд .jarvis.json-д хадгална.
    Дараа нь JARVIS дахин асаасан ч энэ зургийг таньж засна."""
    import base64
    import json
    import zlib
    import jarvis_delta
    if info.get("state"):           # хуудас бүрийн Handle-ийг шахаж хадгална, нийт жагсаалт нь тэндээс гарна
        info = {k: v for k, v in dict(info, state=jarvis_delta.pack(info["state"])).items() if k != "handles"}
    raw = json.dumps(info, ensure_ascii=False).encode("utf-8")
    if dwg_path:
        try:
            with open(os.path.splitext(str(dwg_path))[0] + ".jarvis.json", "wb") as f:
                f.write(raw)
        except OSError:
            pass
    if doc is None:
        return True
    blob = base64.b64encode(zlib.compress(raw, 9)).decode("ascii")
    try:
        si = get(doc, "SummaryInfo")
        try:
            call(si, "SetCustomByKey", "JARVIS_PLAN", blob)
        except AcadError:
            call(si, "AddCustomInfo", "JARVIS_PLAN", blob)
        return True
    except AcadError as e:
        _issue(f"план хадгалах: {e}")
        return False


def load_plan_info(doc):
    """Зурагт хадгалсан план, хуудас бүрийн тэмдэглэл (эсвэл None)."""
    import jarvis_delta
    info = _load_info(doc)
    if isinstance(info, dict) and info.get("state"):
        info["state"] = jarvis_delta.unpack(info["state"])
        if info["state"]:
            info["handles"] = jarvis_delta.handles(info["state"])
    return info


def _load_info(doc):
    """save_plan_info-оор хадгалсан мэдээлэл (эсвэл None)."""
    import base64
    import json
    import zlib
    try:
        blob = call(get(doc, "SummaryInfo"), "GetCustomByKey", "JARVIS_PLAN")
        if isinstance(blob, (tuple, list)):
            blob = blob[-1]
        if blob:
            return json.loads(zlib.decompress(base64.b64decode(str(blob))).decode("utf-8"))
    except Exception:
        pass
    try:
        path = os.path.splitext(str(get(doc, "FullName")))[0] + ".jarvis.json"
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def remove_layouts(doc, names):
    """JARVIS-ийн өмнө үүсгэсэн хуудсуудыг устгана (шинээр гаргахын өмнө)."""
    try:
        put(doc, "ActiveSpace", 1)
    except AcadError:
        pass
    layouts = get(doc, "Layouts")
    try:  # идэвхтэй layout-ыг устгаж болохгүй тул Model руу шилжүүлнэ
        put_ref(doc, "ActiveLayout", call(layouts, "Item", "Model"))
    except AcadError:
        pass
    for n in names:
        try:
            call(call(layouts, "Item", n), "Delete")
        except AcadError:
            pass


def export_dxf(app, doc, path):
    """Нээлттэй зургийг DXF болгож тусад нь хадгална. Зургийн нэр, агуулга хэвээр (SaveAs хэрэглэхгүй)."""
    path = str(path)
    if os.path.exists(path):
        os.remove(path)
    sets, err = get(doc, "SelectionSets"), None
    try:
        try:
            call(call(sets, "Item", "JARVIS_DXF"), "Delete")
        except AcadError:
            pass
        ss = call(sets, "Add", "JARVIS_DXF")
        try:
            call(doc, "Export", os.path.splitext(path)[0], "DXF", ss)      # DXF-д сонголт үл тооцогдож бүх зураг гарна
        finally:
            call(ss, "Delete")
        wait_idle(app, 120)
    except AcadError as e:
        err = e
    if not os.path.exists(path):
        try:
            old = int(call(doc, "GetVariable", "FILEDIA"))
            call(doc, "Activate")
            _setvars(doc, {"FILEDIA": 0})
            try:
                _cmd(app, doc, f'_.DXFOUT\n"{path}"\n16')
                wait_idle(app, 120)
            finally:
                _setvars(doc, {"FILEDIA": old})
        except AcadError as e:
            err = err or e
    if not os.path.exists(path):
        raise AcadError(f"AutoCAD зургийг DXF болгож чадсангүй ({err or 'файл үүссэнгүй'}). AutoCAD дээр Save As → DXF гэж хадгалаад файлынх нь нэрийг хэлээрэй.")
    return path


def open_file(app, path, readonly=False):
    doc = call(get(app, "Documents"), "Open", str(path), True) if readonly else call(get(app, "Documents"), "Open", str(path))
    wait_idle(app)
    return doc
