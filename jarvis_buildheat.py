"""JARVIS: байшингийн дулаан алдагдал, -40 °C-д хэдэн кВт халаалт хэрэгтэй, аль хийц хамгийн бага алдах.

"-40 gradust heden kvt halaalt heregtei", "dulaan aldagdal bod", "hiitsuudiin dulaaniig haritsuul" (зурсан планаас эсвэл "12x10 2 davhar" гэж хэлсэн хэмжээгээр).
Тогтонги (өдөр шөнөгүй, наргүй) энгийн тооцоо: Q = (сум(A / R) + дулааны гүүр + агаар солилцоо) x (20 - (-40)). Дулааны төсөл биш.

Хоёр түвшин:
  norm: хана нь тухайн хийцийн ердийн үе давхарга, бусад нь БНбД 25-01-20, хүснэгт 5 (7000 °C·хоног): дээвэр 5.70, шал 2.20, цонх 0.65, хаалга 0.90; n50 = 2 (10.2)
  warm: -40 °C-ийн горим. Цонх U 0.60, дулаан буцаалт 80%, n50 0.6: Passive House Institute, 10c хувилбарын хүйтэн, арктик бүсийн шаардлага. Дээвэр R 12, шал R 8: JARVIS-ийн сонголт
Агаар солилцоо 0.30 1/ц (PHI-ийн доод хэмжээ). Доорх GAIN, BRIDGE, SOIL, LEAK, MASS, SEASON нь JARVIS-ийн жишиг таамаглал.
"""
import html
import math

import jarvis_buildtech as T
import jarvis_metal as M

HEALTH = [("draw", "Дулаан алдагдал, -40 °C", "dulaan aldagdal bod, -40 gradust heden kvt halaalt heregtei", {"after": "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo", "files": "html"}),
          ("draw", "-40 °C-ийн горимтой байшин", "autocad deer 2 davhar 12x10 sip baishin zur -40 gradust", {"plan": "tech", "sheets": 16})]

INSIDE, OUTSIDE, DEGDAYS = 20.0, -40.0, 7000.0
LEVEL = {"norm": dict(roof=5.70, floor=2.20, window=0.65, door=0.90, n50=2.0, hrv=0.0, bridge=0.05), "warm": dict(roof=12.0, floor=8.0, window=1 / 0.60, door=1 / 0.80, n50=0.6, hrv=0.80, bridge=0.01)}
NAMES = {"norm": "Нормын түвшин", "warm": "-40 °C-ийн горим"}
VENT, LEAK, SOIL = 0.30, 0.07, 0.6           # агаар солилцоо 1/ц; n50 → байгалийн нэвчилт; хөрсөн дээрх шалны температурын зөрүүний хувь
GAIN, SEASON = 2.5, 235.0                    # хүн, гэр ахуйн цахилгаан Вт/м²; халаалтын улирал, хоног
MASS = {"conc": 200.0, "block": 110.0, "lego": 110.0, "rcblock": 130.0, "icf": 110.0, "concframe": 130.0}      # дулаан багтаамж Вт·ц/(м²·K); бусад хөнгөн хийц 50
LIGHT = 50.0
WARMW = ["пассив", "passiv", "хэт дулаан", "het dulaan", "зузаан дулаалга", "zuzaan dulaalga", "халаалтгүй", "halaaltgui", "galgui", "галгүй", "дулаан байшин", "dulaan baishin"]
KWW = ["квт", "kvt", "kwt", "kw!", "киловатт", "kilovatt"]
HEATW = KWW + ["дулаан алдагдал", "dulaan aldagdal", "дулааны алдагдал", "dulaanii aldagdal", "дулаан алдах", "dulaan aldah", "дулааны тооцоо", "dulaanii tootsoo", "dulaan tootsoo",
         "халаалт хэр", "halaalt her", "heden kvt", "дулааныг харьцуул", "dulaaniig haritsuul", "dulaanaar haritsuul"]
NOTE = ("Энгийн тогтонги тооцоо: нар ороогүй, хүн ба гэр ахуйн цахилгаанаас 2.5 Вт/м² дулаан гарна гэж тооцсон. Дулаан багтаамж, дулааны гүүр, хөрсний нөлөө нь жишиг. "
        "Халаагуурын чадал, агааржуулалт, хөлдөлтөөс хамгаалалтыг дулааны инженер тооцож батална.")


def cold(text, has):
    """Хэрэглэгч -40 °C-ийн (хэт дулаан) горим хүссэн эсэх."""
    import re
    return bool(re.search(r"(?<!\d)(?<!\d )(?:[-−–]|хасах\s*|hasah\s*|минус\s*|minus\s*)\s*(?:3[5-9]|4\d|50)(?![\dx.,])(?!\s*(?:мм|mm|см|cm))", str(text).lower())) or has(str(text).lower(), WARMW)


def request(text, has):
    t = M._tidy(text)
    if has(t, T.NOT) or not has(t, HEATW):
        return None
    if has(t, KWW) and not (cold(text, has) or has(t, ["хэдэн", "heden", "хичнээн", "hichneen", "хэрэгтэй", "heregtei", "байшин", "baishin"])):      # "4 kvt halaaguur" гэх мэт бараа
        return None
    return {"do": "heat"}


def loss(S, mode=None):
    """Нэг байшингийн дулаан алдагдал. mode: None = S["warm"]-аар."""
    warm = S["warm"] if mode is None else mode == "warm"
    S = S if warm == S["warm"] else T.change(S, {"warm": warm})
    q, plan = LEVEL["warm" if warm else "norm"], S["plan"]
    A = {"wall": 0.0, "window": 0.0, "door": 0.0}
    uw = 0.0
    for li, w in enumerate(S["walls"]):
        net = T.net_area(S, li)
        A["wall"] += net
        uw += net / T.resistance(w)[0]
    for o in [o for side in S["ops"].values() for o in side]:
        A["window" if o["type"] == "window" else "door"] += (o["u1"] - o["u0"]) * (o["z1"] - o["z0"]) / 1e6
    foot = S["W"] * S["D"] / 1e6
    use = (S["W"] - 2 * S["t"]) * (S["D"] - 2 * S["t"]) / 1e6 * S["n"]
    vol = use * (S["H"] / 1000 - 0.3)
    env = A["wall"] + A["window"] + A["door"] + 2 * foot
    parts = {"Хана": uw, "Цонх": A["window"] / q["window"], "Хаалга": A["door"] / q["door"], "Дээвэр": foot / q["roof"], "Шал": SOIL * foot / q["floor"], "Дулааны гүүр": q["bridge"] * env,
             "Агааржуулалт": 0.33 * vol * VENT * (1 - q["hrv"]), "Нэвчилт": 0.33 * vol * q["n50"] * LEAK}
    H, dT = sum(parts.values()), INSIDE - OUTSIDE
    gain = GAIN * use
    mass = MASS.get(S["kind"], LIGHT) * use
    free = OUTSIDE + gain / H
    hours = mass / H * math.log((INSIDE - free) / (10.0 - free)) if free < 10 else float("inf")
    return {"parts": {k: v * dT / 1000 for k, v in parts.items()}, "H": H, "kw": H * dT / 1000, "need": max(0.0, H * dT - gain) / 1000, "use": use, "w_m2": max(0.0, H * dT - gain) / use,
            "year": max(0.0, H * DEGDAYS * 24 - gain * 24 * SEASON) / 1000, "free": free, "hours": hours, "R": min(T.resistance(w)[0] for w in S["walls"]), "t": S["t"], "warm": warm, "kind": S["kind"], "gain": gain / 1000}


def kinds(S):
    return [k for k in list(T.TECH) + list(T.hybrid().TECH) if not T.why_not(k, S["n"])]


def compare(S):
    """[(хийц, нормын түвшин, -40 горим)] -40 горимын хэрэгцээгээр өсөхөөр."""
    rows = []
    for k in kinds(S):
        s = T.change(S, {"kind": k, "warm": False})
        rows.append((k, loss(s, "norm"), loss(s, "warm")))
    return sorted(rows, key=lambda r: r[2]["need"])


def _span(v):
    return "олон хоног" if v > 24 * 14 else f"{v / 24:.1f} хоног" if v >= 48 else f"{v:.0f} цаг"


def text(S, rows=None):
    rows = rows or compare(S)
    mine = next((r for r in rows if r[0] == S["kind"]), rows[0])
    a, b = mine[1], mine[2]
    best = rows[0]
    return "\n".join([
        f"{T.tech(mine[0])[0]}, {S['W'] / 1000:g}x{S['D'] / 1000:g} м, {S['n']} давхар ({a['use']:.0f} м²). Гадаа -40, дотор +20 үед:",
        f"• Нормын түвшинд: {a['need']:.1f} кВт халаалт хэрэгтэй, жилд {a['year'] / 1000:.1f} мянган кВт·ц орчим.",
        f"• -40 °C-ийн горимд (хана {b['t']:.0f} мм, 3 давхар шилтэй цонх, дулаан буцаадаг агааржуулалт): {b['need']:.1f} кВт, жилд {b['year'] / 1000:.1f} мянган кВт·ц орчим.",
        f"• Огт халаахгүй бол -40 үргэлжлэхэд дотор {b['free']:+.0f} °C хүртэл хөрнө. Цахилгаан тасарвал 20-оос 10 °C хүртэл {_span(b['hours'])}. Тиймээс нөөц халаалт заавал хэрэгтэй.",
        f"• Хамгийн бага алдах нь: {T.tech(best[0])[0]} ({best[2]['need']:.1f} кВт). Хийцүүдийн зөрүү бага, гол нь дулаалгын зузаан, битүү байдал, агааржуулалт.",
        NOTE])


def _table(head, rows, first=1):
    e = lambda v: html.escape(str(v))
    return "<table><tr>" + "".join(f"<th{'' if i < first else ' class=n'}>{e(h)}</th>" for i, h in enumerate(head)) + "</tr>" + "".join("<tr>" + "".join(f"<td{'' if i < first else ' class=n'}>{e(c)}</td>" for i, c in enumerate(r)) + "</tr>" for r in rows) + "</table>"


STYLE = ("body{font:16px/1.5 'Segoe UI',Arial,sans-serif;max-width:980px;margin:32px auto;padding:0 20px;color:#1d2430;background:#fbfaf7}h1{font-size:28px;line-height:1.2}h2{font-size:20px;margin-top:32px}"
         "table{border-collapse:collapse;width:100%;margin:12px 0}th,td{border-bottom:1px solid #dcd8ce;padding:7px 10px;text-align:left}th{font-weight:600;background:#f0ede5}th,.n{vertical-align:top}.n,th.n{text-align:right;font-variant-numeric:tabular-nums}"
         "li{margin:7px 0}.w{background:#fff3df;padding:12px 16px;border-radius:6px}a{color:#12608c}@media print{body{margin:0;background:#fff}}")


def page(S, rows=None):
    """Хэвлэж болох HTML тайлан."""
    rows = rows or compare(S)
    mine = next((r for r in rows if r[0] == S["kind"]), rows[0])
    a, b = mine[1], mine[2]
    name = lambda k: T.tech(k)[0]
    out = [f"<h1>Дулааны тооцоо: {html.escape(name(mine[0]))}, {S['W'] / 1000:g}x{S['D'] / 1000:g} м, {S['n']} давхар</h1>",
           f"<p>Гадаа -40 °C, дотор +20 °C, ашигтай талбай {a['use']:.0f} м².</p><h2>Хаагуур хэдэн кВт алдах вэ</h2>",
           _table(["Хэсэг", NAMES["norm"] + ", кВт", NAMES["warm"] + ", кВт"], [(k, f"{v:.2f}", f"{b['parts'][k]:.2f}") for k, v in a["parts"].items()] + [
               ("Нийт алдагдал", f"{a['kw']:.2f}", f"{b['kw']:.2f}"), ("Хүн, гэр ахуйн цахилгаанаас", f"-{a['gain']:.2f}", f"-{b['gain']:.2f}"), ("Халаагуураас хэрэгтэй", f"{a['need']:.2f}", f"{b['need']:.2f}"),
               ("1 м²-д, Вт", f"{a['w_m2']:.0f}", f"{b['w_m2']:.0f}"), ("Жилд, кВт·ц (барагцаа)", f"{a['year']:.0f}", f"{b['year']:.0f}"),
               ("Огт халаахгүй бол дотор, °C", f"{a['free']:+.0f}", f"{b['free']:+.0f}"), ("20-оос 10 °C хүртэл хөрөх", _span(a["hours"]), _span(b["hours"]))]),
           "<h2>Хийцүүдийн харьцуулалт</h2>",
           _table(["Хийц", "Хана, мм", "R", "Норм, кВт", "-40 горимд хана, мм", "R", "-40 горимд, кВт", "10 °C хүртэл хөрөх"],
                  [(name(k), f"{p['t']:.0f}", f"{p['R']:.1f}", f"{p['need']:.1f}", f"{q['t']:.0f}", f"{q['R']:.1f}", f"{q['need']:.1f}", _span(q["hours"])) for k, p, q in rows]),
           "<h2>-40 °C-ийн горимд юу орсон бэ</h2><ul><li>Гадна дулаалга зузаан, тасралтгүй: ханын R 3.85-ын оронд 8-10, дээвэр R 12, шал R 8.</li><li>Цонх 3 давхар шилтэй, U 0.60; ихэнхийг нь урагш харуулна.</li>"
           "<li>Дулааны 80%-ийг буцаадаг агааржуулалт. -40-д хөлдөхөөс урьдчилан халаагч эсвэл газрын хоолойгоор хамгаална.</li><li>Битүү байдал n50 ≤ 0.6 1/ц: барьж дуусаад даралтын шалгалт хийнэ.</li>"
           "<li>Зуны +40-д: урд цонхонд саравч, гадна хаалт, шөнө агаар сэлгэх. Дотор талдаа бетон, шавардлагатай байшин удаан халж, удаан хөрнө.</li><li>Бага чадлын нөөц халаалт заавал.</li></ul>",
           f"<p class=w>{html.escape(NOTE)}</p><p>Эх сурвалж: БНбД 25-01-20 (хүснэгт 5, хавсралт Л), Passive House Institute-ийн шалгуур 10c.</p>"]
    return f"<!DOCTYPE html><html lang=mn><meta charset=utf-8><title>Дулааны тооцоо</title><style>{STYLE}</style><body>{''.join(out)}</body></html>"
