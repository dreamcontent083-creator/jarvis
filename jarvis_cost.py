"""JARVIS: зурагт сонгосон барааны урьдчилсан дүн: зургийн хэмжээгээр бодох, багасгах, өгсөн дүнд багтаах.

Нэгж үнийг талбай руу зөвхөн дэлгүүрийн бичсэн хэмжээ, хүрэх талбайгаар хөрвүүлнэ. Мэдэгдэхгүй бол таамаглахгүй, дүнд оруулахгүй гэж хэлнэ.
"""
import itertools
import math
import re

import jarvis_acadpro
import jarvis_catalog as CT
import jarvis_elev
import jarvis_fronts
import jarvis_furnish
import jarvis_house
import jarvis_interior
import jarvis_light

MONEY = ["үнэ!", "үнийг", "үнийн", "үнээ", "une!", "uniig", "unig!", "uniin", "unee!", "нийт дүн", "niit dun", "дүнг", "dung!", "зардал", "zardal",
         "zardl", "төсөв", "төсв", "tusuv", "tosov", "tusv"]
TOTAL = ["үнийн дүн", "uniin dun", "нийт дүн", "niit dun", "нийт үнэ", "niit une", "зардал", "zardal", "zardl", "төсөв", "төсв", "tusuv", "tosov", "tusv"]
CHEAP = ["хямд", "hyamd", "himd", "hymd", "khyamd"]
CUT = CHEAP + ["багас", "bagas", "бууруул", "buuruul", "хэмнэ", "hemne", "дооголуул"]
FIT = ["багт", "bagt", "хэтр", "hetr", "хүртэл", "hurtel", "дотор", "dotor"]
ASK = ["хэд", "hed", "бод", "bod", "гарга", "garga", "тооц", "toots", "tootso", "ямар", "yamar", "хэл", "hel", "харуул", "haruul", "нийт", "niit"]
SET = ["болго", "bolgo", "гэж", "gej", "gj!", "байгаа", "baigaa", "засаад", "зас", "zas", "тавь", "tavi", "оруул", "oruul"]
FOREIGN = ["excel", "эксел", "xlsx", "word", "pdf", "файл", "file", "fail", "хүснэгт", "husnegt", "алт!", "alt!", "алтны", "altnii", "валют", "valyut", "доллар", "dollar"]
NEW = ["зур!", "zur!", "зураад", "zuraad", "зурж", "zurj", "зураарай", "zuraarai"]
MAX_PAGES = 6             # нэг төрлөөс нээж үзэх барааны хуудас
HINT = "Багасгах бол: \"үнийн дүнг багасга\", \"5 саяд багтаа\". Өөр үнэ авсан бол: \"хавтангийн үнийг 60000 болго\"."


def amount(c):
    """'5 saya', '1.5 сая', '800 мянга', '3,500,000' → төгрөг. Нэгжгүй жижиг тоог үнэ гэж үзэхгүй."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(сая|сай|say|sai|мянг|мянган|myang|myng)", c)
    if m:
        return int(float(m.group(1).replace(",", ".")) * (1_000_000 if m.group(2)[0] in "сs" else 1000))
    for m in re.finditer(r"(?<![\w#.])\d{1,3}(?:[ ,.']\d{3})+(?!\d)|(?<![\w#.])\d{4,9}(?!\d)", c):
        v = int(re.sub(r"\D", "", m.group(0)))
        if v >= 10000 or re.match(r"\s*(?:₮|төг|tug|tog)", c[m.end():]):
            return v
    return None


def request(c, has, active):
    """{'do': 'cost'|'cheaper'|'price', 'kind', 'limit' | 'amount', 'unit'} эсвэл None. active: AutoCAD-ийн ажил яригдаж байгаа эсэх."""
    kind = next((k for k in CT.KIND_ORDER if has(CT.KIND_WORDS[k] + (["чулуу", "chuluu"] if k == "stone" else []))), None)
    if has(FOREIGN) or has(NEW) or re.search(r"\d\s*[*xх]\s*\d", c) or not (active or kind or has(CT.MATERIAL)):
        return None
    if has(CT.FIND) and not has(CT.OTHER + CT.PICK + ["нийт", "niit"]):
        return None                                 # "hyamd havtan hai": жагсаалтаар хайна
    money, v = has(MONEY), amount(c)
    if v and kind and money and has(SET) and not has(CUT + FIT):
        return {"do": "price", "kind": kind, "amount": v, "unit": "м²" if re.search(r"м2|м²|m2|мкв|mkv|метр кв|metr kv", c) else ""}
    if v and (has(FIT) or (money and has(CUT + ["болго", "bolgo"]))):
        return {"do": "cheaper", "kind": kind, "limit": v}
    if (money and has(CUT)) or (has(CHEAP) and (kind or has(CT.MATERIAL)) and has(CT.OTHER + CT.PICK)):
        return {"do": "cheaper", "kind": kind, "limit": None}
    if has(ASK) and (has(TOTAL) or (money and (kind or has(CT.MATERIAL)))):
        return {"do": "cost", "kind": None}
    return None


# ---------- Тооцоо ----------
def areas(plan):
    """{'ХӨ-1': м², ..., 'Ш-1': м²}: материалын түүврийн хүснэгтэд гардаг яг тэр хэмжээ."""
    if plan.get("purpose") == "office" or jarvis_interior.venue(plan):
        return jarvis_interior.build_office(plan)["areas"]
    if jarvis_house.is_full(plan):
        return jarvis_acadpro.build(plan, elevations=True)["areas"]
    return jarvis_elev.wall_totals(plan, jarvis_light.furniture_fn(plan))


def match(kind, k):
    """kind: None = бүгд, "furn" = бүх тавилга."""
    return kind in (None, k) or (kind == "furn" and k in CT.FURN)


def line(kind, r, area):
    """Нэг барааны тоо, дүн; бодох боломжгүй бол sum=None, why = шалтгаан."""
    out = {"kind": kind, "area": area, "qty": None, "unit": "", "sum": None, "why": ""}
    if not r.get("price"):
        return dict(out, why="үнэ нь бичигдээгүй")
    if kind in CT.FURN:
        return dict(out, qty=int(area), unit="ш", sum=int(area) * r["price"])
    if r.get("unit") == "м²":
        return dict(out, qty=round(area, 1), unit="м²", sum=int(round(round(area, 1) * r["price"])))
    if kind == "paint":
        if not r.get("cover"):
            return dict(out, why="1 сав хэдэн м² хүрэхийг дэлгүүр бичээгүй")
        per, unit = r["cover"], "сав"
    else:
        m = re.match(r"(\d{2,4})x(\d{2,4})", r.get("size") or "")
        if r.get("unit") != "ш" or not m:
            return dict(out, why="нэг ширхгийн хэмжээ, эсвэл үнийн нэгж нь дэлгүүрийн хуудсанд алга")
        per, unit = int(m.group(1)) * int(m.group(2)) / 1e6, "ш"
    n = sum(max(1, math.ceil(v / per - 1e-6)) for v in getattr(area, "parts", ()) or (area,))
    return dict(out, qty=n, unit=unit, sum=n * r["price"])


class _Colors(float):
    """Будах нийт м², өнгө бүрийн талбайтай нь (parts): сав будаг өнгө тус бүрд бүхлээр авагдана."""
    parts = ()


def _need(kind, need):
    if kind != "paint":
        return need.get(CT.CODE[kind])
    parts = [v for c, v in need.items() if re.fullmatch(r"ХӨ-1[а-я]?", c) and v]
    out = _Colors(sum(parts))
    out.parts = tuple(parts)
    return out


def lines(products, need):
    return {k: line(k, r, _need(k, need)) for k, r in products.items() if _need(k, need)}


def total(rows, kind=None):
    return sum(x["sum"] or 0 for k, x in rows.items() if match(kind, k))


def fill(shops, products):
    """Хуучин зурагт дутуу хадгалсан нэгж, хэмжээг барааны хуудаснаас нөхнө. Зурагт бичсэн үнийг өөрчлөхгүй. (бараа, алдаа)"""
    out, errors = {}, []
    for k, r in products.items():
        if line(k, r, 1)["sum"] is None and not r["own"]:
            r, err = shops.detail(dict(r, kind=k))
            errors += [err] if err else []
        out[k] = r
    return CT.clean(out), errors


def _suits(kind, r):
    """Ханын өнгөлгөөг шууд орлож чадах бараа: нимгэн хуулга суурь хавтан шаарддаг тул хямд харагдаж хуурна."""
    low = f"{r['name']} {r.get('group', '')}".lower()
    if kind == "paint":
        return r["brand"] in ("Samhwa", "Noroo") and "эмульс" in low and not re.search(r"(?<!\w)хар(?!\w)", low)
    return "хуулга" not in low


def options(shops, kind, need, style, now):
    """Дүн нь бодогдох, одоогийнхоос хямд бараанууд: [(хэв маягт таарахгүй, дүн, бараа)]. (жагсаалт, алдаа)"""
    rows, errors, _ = shops.rows({kind})
    want = CT.STYLE.get(style, CT.STYLE["scandinavian"])[0]
    dark = style not in ("luxury_modern", "tech_gaming")

    def off(r):
        return kind != "paint" and (not any(CT._hits(r, w) for w in want) or (dark and bool(CT.DARK.search(r["name"]))))
    rows = [r for r in rows if r["price"] and not r["old"] and not r.get("sold") and _suits(kind, r)]
    known, ask, out, seen = [], [], [], {}
    for r in rows:
        (known if line(kind, r, need)["sum"] is not None else ask).append(r)
    for r in sorted(ask, key=lambda r: (off(r), r["price"], r["name"]))[:MAX_PAGES]:
        host = CT._host(r["url"])
        if seen.get(host):
            continue                                # энэ сайт хуудсаа уншуулахгүй байна, дахин оролдохгүй
        r, err = shops.detail(r)
        seen[host] = err
        errors += [err] if err else []
        known.append(r)
    for r in known:
        x = line(kind, r, need)
        if x["sum"] is not None and x["sum"] < now and not (r.get("stock") is not None and x["unit"] == "ш" and r["stock"] < x["qty"]):
            out.append((off(r), x["sum"], r))
    return sorted(out, key=lambda o: (o[0], o[1], o[2]["name"])), errors


def cheaper(shops, plan, products, need, style, kind=None, limit=None):
    """Солих бараанууд {төрөл: бараа}. Хязгааргүй бол төрөл бүрийн хамгийн хямд, хэв маягтаа таарахыг; хязгаартай бол
    хамгийн цөөн солилтоор багтах хослолыг, багтахгүй бол боломжит хамгийн бага дүнг."""
    now, errors, pool = lines(products, need), [], {}
    if limit and total(now, kind) <= limit:
        return {}, []
    for k, x in now.items():
        if match(kind, k) and x["sum"]:
            if k in CT.FURN:
                rows, err, _ = shops.rows({k})
                got, more = jarvis_furnish.options(shops, plan, k, rows, jarvis_interior.plan_slots(plan), products[k]["price"], 3)
                found, err = [(False, line(k, r, x["area"])["sum"], r) for r in got], err + more
            elif k in jarvis_fronts.ROLES:
                got, err = jarvis_fronts.cheaper(shops, products[k], k, plan)
                found = [(False, line(k, r, x["area"])["sum"], r) for r in got]
                found = sorted((o for o in found if o[1] is not None and o[1] < x["sum"]), key=lambda o: (o[1], o[2]["name"]))
            else:
                found, err = options(shops, k, x["area"], style, x["sum"])
            errors += err
            if found:
                near = [o for o in found if not o[0]] or found
                low = min(found, key=lambda o: o[1])
                pool[k] = near[:1] if not limit else [low] + [o for o in (near[:1] + near[-3:]) if o is not low]
    if not limit:
        best = {k: o[0] for k, o in pool.items()}
    else:
        if len(pool) > 5:                           # хослолын тоог барина: хамгийн хямд, хамгийн ойр үнэтэй хоёр
            pool = {k: v[:1] + v[-1:] for k, v in pool.items()}
        sets = [dict(zip(pool, c)) for c in itertools.product(*[[None] + v for v in pool.values()])]

        def score(s):
            used = {k: o for k, o in s.items() if o}
            left = total(now, kind) - sum(now[k]["sum"] - o[1] for k, o in used.items())
            return (left > limit, left if left > limit else 0, len(used), sum(o[0] for o in used.values()), -left)
        best = {k: o for k, o in min(sets, key=score).items() if o}
    out = {}
    for k, o in best.items():
        r = dict(o[2])
        if k == "paint":                            # брэнд солигдсон ч ханын өнгө хэвээр: NCS код
            r["color"] = products[k]["color"] if r["brand"] == products[k]["brand"] else CT.color_code(products[k]["color"])
        out[k] = r
    return CT.clean(out), errors


# ---------- Хариу ----------
def won(n):
    return f"{n:,}₮"


def text(plan, need):
    have = CT.clean(plan.get("products"))
    rows, good, out = lines(have, need), [], []
    for k, x in rows.items():
        name = f"{CT.CODE[k]} {CT.label(k, have[k], 60)}"
        if x["sum"] is None:
            out.append(f"• {name}, {x['area']:.1f}{'' if k in CT.FURN else ' м²'}: {x['why']}")
        else:
            tones = [c for c, v in need.items() if k == "paint" and v and re.fullmatch(r"ХӨ-1[а-я]", c)]
            name += f" (бусад өнгө {', '.join(tones)}-г оруулсан, өнгө бүрд тусдаа сав)" if tones else ""
            good.append(f"• {name}\n  {'' if k in CT.FURN else format(x['area'], '.1f') + ' м²: '}{x['qty']:g} {x['unit']} x {won(have[k]['price'])} = {won(x['sum'])}")
    rest = [f"{c} ({v:.1f} м²)" for c, v in need.items() if c not in [CT.CODE[k] for k in rows] and c != "ПЛ-1" and v > 0 and not ("paint" in rows and re.fullmatch(r"ХӨ-1[а-я]", c))]
    s = f"Сонгосон барааны урьдчилсан дүн: {won(total(rows))}\n" + "\n".join(good) if good else "Сонгосон барааны дүнг бодох мэдээлэл хүрэлцэхгүй байна."
    if out:
        s += "\nДүнд ОРООГҮЙ:\n" + "\n".join(out)
    if rest:
        s += "\nДэлгүүрээс бараа сонгоогүй тул ороогүй: " + ", ".join(rest) + "."
    if (have.get("paint") or {}).get("cover") and "paint" in rows and rows["paint"]["unit"] == "сав":
        s += f"\nБудаг: дэлгүүрийн бичсэнээр 1 сав {have['paint']['cover']} м²-аас хүрнэ, хэдэн үе гэдгийг бичээгүй."
    if any(k in rows for k in jarvis_fronts.ROLES):
        s += "\nТХ хавтанг дэлгээсэнд харагдах нүүрний талбайгаар бодсон: тавилгын их бие, арал, ирмэгийн наалт ороогүй."
    return s + "\nХаягдал, цавуу, туслах материал, хүргэлт, ажлын хөлс, " + ("бусад тавилга" if any(k in CT.FURN for k in rows) else "тавилга") + ", гэрэлтүүлэг ороогүй."


def verdict(before, after, kind, limit):
    a, b = total(before, kind), total(after, kind)
    what = f"{CT.KIND_MN[kind].capitalize()}: " if kind else ""
    if not a:
        return what + "одоогийн барааных нь дүнг бодох мэдээлэл дэлгүүрийн хуудсанд алга тул багасгаж чадсангүй. Үнийг нь өөрөө хэлж болно."
    s = what + (f"{won(a)} байсныг {won(b)} болголоо ({won(a - b)} хэмнэв)." if b < a else f"Одоо {won(a)}.")
    if limit:
        big = max((k for k in after if match(kind, k)), key=lambda k: after[k]["sum"] or 0)
        return s + (f" {won(limit)}-д багтаж байна" + (", гэхдээ доорх дүнд ороогүй барааг тооцоогүй." if any(x["sum"] is None for x in after.values()) else ".") if b <= limit else
                    f" ⚠️ {won(limit)}-д багтсангүй: дэлгүүрүүдээс олдсон хамгийн бага нь энэ. "
                    f"Хамгийн үнэтэй нь {CT.KIND_MN[big]}: {won(after[big]['sum'])}.")
    return s if b < a else s + " Дүн нь бодогдох, үүнээс хямд тохирох бараа олдсонгүй. Зураг өөрчлөгдөөгүй."


def swaps(old, new):
    return "Сольсон:\n" + "\n".join(f"• {CT.CODE[k]}: {CT.label(k, old[k], 50)} → {CT.label(k, new[k], 60)} ({CT._site(new[k]['url'])})\n  {new[k]['url'].split('#')[0]}"
                                    for k in new if k in old and new[k]["url"] != old[k]["url"])
