"""JARVIS: зурагт жижиг засвар хийхэд зөвхөн өөрчлөгдсөн хуудсыг олох (бүх иж бүрдлийг дахин зурахгүйн тулд).

Загварын объект бүр яг нэг хуудсанд харьяалагдана (res["model"] = хуудсуудын "ops"-ийн нийлбэр). Зурах бүрт хуудас тус бүрийн
хээ (sig), загвар дахь байрлал, AutoCAD-ийн Handle-уудыг хадгална:
state = {"dimsc": хэмжээсийн масштаб, "sheets": {гарчиг: {"name", "num", "sig", "center", "bbox", "model": [Handle], "paper": [Handle], "old": [Handle]}}}
Дараагийн засвар шинэ res-ийг үүнтэй тулгаж, хээ нь өөрчлөгдсөн хуудсыг л солино. AutoCAD хэрэггүй, цэвэр тооцоо.
"""
import hashlib
import re

import jarvis_acadpro as PR

NUM = re.compile(r"\d+/\d+")
DATE = re.compile(r"\d{4}\.\d{2}\.\d{2}")
ROOM = 6000             # өөрчлөгдсөн хуудас хуучин байрандаа хэдэн мм хүртэл томорч болох (хуудсуудын зай 15 м)


def title(sh):
    """Хуудасны дугааргүй нэр: дугаар нь шилжсэн ч ижил хуудас гэж танина."""
    return re.sub(r"^\d+ ", "", sh["name"])


def number(sh):
    return next((str(o[2]) for o in sh["paper"] if o[0] == "text" and NUM.fullmatch(str(o[2]))), "")


def _flat(v, dx, dy, point=False):
    if isinstance(v, (list, tuple)):
        if len(v) == 2 and all(isinstance(n, (int, float)) and not isinstance(n, bool) for n in v):
            return f"({round(v[0] - dx, 1) + 0.0},{round(v[1] - dy, 1) + 0.0})"
        return "[" + ";".join(_flat(n, dx, dy) for n in v) + "]"
    return repr(round(v, 3) + 0.0) if isinstance(v, float) else repr(v)


def sig(sh, rgb=None):
    """Хуудасны хээ: голоосоо хэмжсэн зураг, масштаб, штамп, хэрэглэсэн давхаргын жинхэнэ өнгө. Огноо, хуудасны дугаар орохгүй."""
    h, (cx, cy) = hashlib.sha1(), sh["center"]
    for o in sh["ops"]:
        if o[0] == "ellipse":           # тэнхлэгийн вектор байрлал биш
            h.update((repr(o[:2]) + _flat(o[2], cx, cy) + repr(o[3:])).encode())
        else:
            h.update(_flat(o, cx, cy).encode())
    for o in sh["paper"]:
        if not (o[0] == "text" and (NUM.fullmatch(str(o[2])) or DATE.fullmatch(str(o[2])))):
            h.update(_flat(o, 0, 0).encode())
    h.update(repr(sh["sc"]).encode())
    if rgb:
        used = {o[1] for o in sh["ops"]} | {o[4][0] for o in sh["ops"] if o[0] == "pline" and len(o) > 4 and o[4]}
        h.update(repr([(k, tuple(rgb[k])) for k in sorted(used) if k in rgb]).encode())
    return h.hexdigest()[:16]


def splittable(res):
    """Хуудас бүр өөрийн объекттой, гарчиг давхардаагүй: объектыг хуудсаар нь тэмдэглэж болно."""
    names = [title(s) for s in res["sheets"]]
    return len(set(names)) == len(names) and all(s.get("ops") for s in res["sheets"]) and sum(len(s["ops"]) for s in res["sheets"]) == len(res["model"])


def usable(state, res):
    """Энэ зураг дээр хэсэгчлэн засаж болох эсэх."""
    return bool(state and state.get("sheets")) and splittable(res)


def place(state, res):
    """Хуудсуудыг загвар дахь өмнөх байранд нь үлдээнэ: нэг хуудас өргөсөхөд араас нь бүгд шилжиж, дахин зурагдахаас
    сэргийлнэ. Шинэ хуудас, хуучин зайндаа багтахаа больсон хуудас бүх зургийн баруун талд очно."""
    left = []
    end = max(max(o["bbox"][2], o["center"][0] + (PR.VIEW[2] - PR.VIEW[0]) / 2 * o["sc"]) for o in state["sheets"].values())
    for sh in res["sheets"]:
        old = state["sheets"].get(title(sh))
        if old:
            (cx, cy), (ox, oy), b, q = sh["center"], old["center"], sh["bbox"], old["bbox"]
            if sh["sc"] <= old["sc"] and b[2] - cx <= q[2] - ox + ROOM and cx - b[0] <= ox - q[0] + ROOM:
                _move(sh, ox - cx, oy - cy)
                sh["slot"] = q              # зай нь анхныхаараа: олон засварын дараа ч хөршөө дарахгүй
                continue
        left.append(sh)
    for sh in left:
        x = end + 15000
        _move(sh, x - min(sh["bbox"][0], sh["center"][0] - _half(sh)), 0)
        end = max(sh["bbox"][2], sh["center"][0] + _half(sh))
    res["model"] = [o for sh in res["sheets"] for o in sh["ops"]]


def _half(sh):
    return (PR.VIEW[2] - PR.VIEW[0]) / 2 * sh["sc"]


def _move(sh, dx, dy):
    if abs(dx) < 0.05 and abs(dy) < 0.05:
        return
    mv = lambda p: (p[0] + dx, p[1] + dy)
    out = []
    for o in sh["ops"]:
        k = o[0]
        if k == "pline":
            out.append(o[:2] + ([mv(p) for p in o[2]],) + o[3:])
        elif k == "line":
            out.append(o[:2] + (mv(o[2]), mv(o[3])) + o[4:])
        elif k in ("arc", "circle", "ellipse"):
            out.append(o[:2] + (mv(o[2]),) + o[3:])
        elif k == "text":
            out.append(o[:3] + (mv(o[3]),) + o[4:])
        elif k == "dim":
            out.append(o[:2] + (mv(o[2]), mv(o[3]), mv(o[4])) + o[5:6] + ((mv(o[6]) if o[6] else o[6],) + o[7:] if len(o) > 6 else ()))
        else:
            out.append(o)
    b = sh["bbox"]
    sh["ops"], sh["center"], sh["bbox"] = out, mv(sh["center"]), (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)


def changed(state, res):
    """(өөрчлөгдсөн эсвэл шинэ хуудасны индексүүд, зөвхөн дугаар нь шилжсэн индексүүд, алга болсон гарчгууд)."""
    old, redo, renum = state["sheets"], [], []
    for i, sh in enumerate(res["sheets"]):
        o = old.get(title(sh))
        if not o or o["sig"] != sig(sh, res.get("rgb")):
            redo.append(i)
        elif o["name"] != sh["name"] or o["num"] != number(sh):
            renum.append(i)
    have = {title(s) for s in res["sheets"]}
    return redo, renum, [t for t in old if t not in have]


def entry(sh, model, paper, old=(), rgb=None):
    return {"name": sh["name"], "num": number(sh), "sig": sig(sh, rgb), "center": [round(v, 2) for v in sh["center"]],
            "bbox": [round(v, 2) for v in sh.get("slot") or sh["bbox"]], "sc": sh["sc"], "model": list(model), "paper": list(paper), "old": list(old)}


def handles(state):
    """Загвар дахь JARVIS-ийн бүх объектын Handle."""
    return [h for s in (state or {}).get("sheets", {}).values() for h in s["model"]]


# ---------- Хадгалах ----------
def _ranges(hs):
    """Handle нь дараалсан 16-тын тоо: ["2A","2B","2C"] → "2A-2C". DWG доторх тэмдэглэл богино болно."""
    out, run = [], None
    for h in hs:
        n = int(h, 16)
        if run and n == run[1] + 1:
            run[1] = n
        else:
            run = [n, n]
            out.append(run)
    return ",".join(f"{a:X}" if a == b else f"{a:X}-{b:X}" for a, b in out)


def _expand(text):
    out = []
    for part in filter(None, str(text).split(",")):
        a, _, b = part.partition("-")
        out += [f"{n:X}" for n in range(int(a, 16), int(b or a, 16) + 1)]
    return out


KEYS = ("model", "paper", "old")


def pack(state):
    return dict(state, sheets={t: {k: _ranges(v) if k in KEYS else v for k, v in s.items()} for t, s in state["sheets"].items()})


def unpack(state):
    """Хадгалсан тэмдэглэлийг буцаана. Эвдэрсэн бол None (тэр үед бүтнээр нь дахин зурна)."""
    try:
        out = dict(state, sheets={t: {k: _expand(v) if k in KEYS else v for k, v in s.items()} for t, s in state["sheets"].items()})
        return out if all({"name", "num", "sig", "center", "bbox", "sc", *KEYS} <= set(s) for s in out["sheets"].values()) else None
    except (AttributeError, KeyError, TypeError, ValueError):
        return None
