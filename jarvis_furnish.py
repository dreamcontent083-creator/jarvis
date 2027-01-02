"""JARVIS: зурсан тавилгад (буйдан, сандал, ширээ) дэлгүүрийн бодит бараа тааруулах.

Хэмжээ нь зурсан байрандаа багтаж, хаалга, гарцыг хаахгүйг план дээр нь туршиж үзээд л сонгоно. Тохирохгүй бол ерөнхий тавилга хэвээр.
"""
import re

import jarvis_catalog as CT
import jarvis_interior as JI

SIZED = {"mtable", "boss", "sofa"}           # байрандаа багтахыг план дээр туршина
TRIES = 6                                    # нэг төрлөөс нээж үзэх барааны хуудас


def drawn(plan):
    """Тавилгын жагсаалттай зураг мөн эсэх (оффис, кафе, бар, дэлгүүр, салон, спа)."""
    return plan.get("purpose") == "office" or bool(JI.venue(plan))


def resolve(kind, plan):
    """Хэрэглэгчийн "сандал" нь кофе шоп, ресторанд зоогийн сандал."""
    return "dchair" if kind == "chair" and JI.JC.is_food(plan or {}) else kind


def fits(plan, kind, r, sl=None):
    """'' = болно, үгүй бол шалтгаан."""
    sl = sl or JI.plan_slots(plan)
    if kind == "dtable":
        return "хоолны ширээг зурагт хараахан оруулдаггүй, үнэ, холбоосыг нь л харуулна"
    if kind not in sl:
        return f"энэ зурагт {CT.FURN[kind]} алга"
    L, D = CT.furn_size(r.get("size"))
    if kind == "desk":
        if not L or not D:
            return "хэмжээг нь дэлгүүр бичээгүй"
        cell = sl[kind]["cell"]
        return "" if 1000 <= L <= cell and 500 <= D <= JI.DESK_D else f"{L}x{D} нь {cell:.0f}x{JI.DESK_D} мм байранд тохирохгүй"
    if kind in SIZED:
        if not L or (kind == "sofa" and not D):
            return "хэмжээг нь дэлгүүр бичээгүй"
        if kind == "mtable" and L < 1300 or kind == "boss" and L < 1200:
            return f"{L} мм урт нь хэт богино"
        test = dict(plan, products={**(plan.get("products") or {}), kind: r})
        return "" if JI.bought(test, JI.plan_slots(test)).get(kind) else f"{L} мм урттай нь өрөөндөө багтахгүй (хаалга, гарц хаагдана)"
    big = (500, 560) if kind == "dchair" else (750, 750)
    return "" if not L or not D or (L <= big[0] and D <= big[1]) else f"{L}x{D} мм нь зурсан сандлаас том"


def note(kind, r, n):
    """Захиалахын өмнө лавлах зүйл."""
    L, D = CT.furn_size(r.get("size"))
    out = [] if L and D else ["өргөнийг нь дэлгүүр бичээгүй"] if L else ["хэмжээг нь дэлгүүр бичээгүй"]
    if CT._host(r["url"]) == "shinesongolt.mn":
        out.append("үлдэгдлийг лавлах")
    elif r.get("stock") is not None and r["stock"] < n:
        out.append(f"{n} ш хэрэгтэй, үлдэгдэл {r['stock']}")
    return ", ".join(out)


def options(shops, plan, kind, rows, sl, below=None, want=1):
    """Тохирох бараанууд хямдаас нь. below: үүнээс хямд нэгж үнэтэй нь. (жагсаалт, алдаа)"""
    good, short, errors, seen = [], [], [], 0
    n = sl[kind]["n"]
    todo = CT.rank([r for r in rows if r["kind"] == kind and r["price"] and not r["old"] and not r.get("sold")], "")
    if kind == "sofa":                       # 3-4 суудлынх ихэвчлэн багтдаггүй: 2 суудлынхыг заавал үзнэ
        small = [r for r in todo if re.search(r"(?i)\b2 ?(?:seat|суудал|хүн)", r["name"])][:TRIES - 2]
        todo = CT.rank(small + [r for r in todo if r not in small][:2], "")
    for r in todo:
        if below and r["price"] >= below or seen >= TRIES or len(good) >= want:
            break
        seen += 1
        r, err = shops.detail(r)
        if err:
            errors.append(err)
        if fits(plan, kind, r, sl) or re.search(r"(?i)bar chair|барын", r["name"]):
            continue
        r["note"] = note(kind, r, n)
        enough = CT._host(r["url"]) == "shinesongolt.mn" or r.get("stock") is None or r["stock"] >= n
        (good if enough else short).append(r)
    return (good or short)[:want], errors


def auto(shops, plan, kinds=None):
    """Зурсан тавилгад дэлгүүрээс бараа сонгоно: ({төрөл: бараа}, алдаа, [олдоогүй төрлийн нэр])"""
    if not drawn(plan):
        return {}, [], []
    sl = JI.plan_slots(plan)
    kinds = [k for k in (kinds or CT.FURN) if k in sl]
    if not kinds:
        return {}, [], []
    rows, errors, _ = shops.rows(set(kinds))
    out, lost = {}, []
    n = plan.get("furn")                      # шинэ зураг бүрт хамгийн хямд 3-аас ээлжилнэ; хуучин зурагт хамгийн хямд нь
    for k in kinds:
        got, err = options(shops, dict(plan, products={**(plan.get("products") or {}), **out}), k, rows, sl, want=1 if n is None else 3)
        errors += err
        if got:
            out.update(CT.clean({k: got[(n or 0) % len(got)]}))
        else:
            lost.append(CT.FURN[k])
    return out, errors, lost
