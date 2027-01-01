"""JARVIS: хэрэглэгчийн зургийн сан, data\\idea хавтас. Таалагдсан зураг, бүтэн хуудасны дэлгэцийн зургийг хольж хийхэд JARVIS өөрөө ялгана.

1. files: хавтас, дэд хавтас, zip доторх зургууд; хуучин Pictures\\JARVIS\\design мөн уншигдана. Юуг ч устгахгүй, зөөхгүй.
2. split: бүтэн хуудасны дэлгэцийн зургийг дотор нь байгаа зургууд болгож хуваана (дэвсгэр өнгийн завсраар, интернэт, AI хэрэггүй).
3. look: зураг бүрийн төрөл (ТВ хана, буйдан, өрөө, байшингийн гадна тал), ТВ ханын жор (jarvis_tvwall), буйдангийн хэлбэрийг Gemini-ээр таниулна.
4. Gallery: data\\idea_index.json. Үзсэн зургийг дахин үзэхгүй. Зурагны хуулбар хадгалахгүй: зөвхөн жор, төрөл.
Гадна талын зураг дотор засалд хэзээ ч орохгүй: зөвхөн төрлийг нь тэмдэглэж, байшингийн хэв шинж уншихад зааж өгнө.
"""
import hashlib
import io
import json
import re
from pathlib import Path

import jarvis_ideas as I
import jarvis_models as MD
import jarvis_scheme as SC
import jarvis_styles as S
import jarvis_tvwall as TW

HEALTH = [
    ("draw", "data\\idea хавтас: хуудас хуваах, жор, ялгалт", "@gallery", {}),
]

KINDS = {"tvwall": "ТВ хана", "sofa": "буйдан", "living": "зочны өрөө", "kitchen": "гал тогоо", "bedroom": "унтлагын өрөө", "interior": "бусад дотор засал", "exterior": "байшингийн гадна тал",
         "plan": "план зураг", "other": "хамаарахгүй"}
BATCH, MAX_RUN, MAX_ALL = 5, 36, 400   # нэг асуултад, дизайн сонгохын өмнө өөрөө, хүссэн үед нэг удаад үзэх зургийн дээд тоо
PAGE_IDEAS = 6                         # нэг хуудаснаас дугаартай санаа болгох хамгийн сайн зургийн тоо
KEEP = 60                              # сангийн ТВ ханын дээд тоо
# Буйдангийн хэлбэр → jarvis_models.SOFAS-ийн код
SOFAS = {"rounded": ("B07K94M78Y", "bulky soft rounded light sofa"), "slim": ("B07HYYBHNK", "slim straight arms, loose cushions"), "curved": ("B07K9JL76J", "curved wrap-around shell"),
         "channel": ("B07QFP4ZRG", "vertical channel tufting"), "tufted": ("B075X4PTRL", "button tufted tuxedo, velvet"), "classic": ("B072C8Q9N5", "two-seat cushions, sloped arms, metal legs"),
         "pillow": ("B07B4G5YWH", "thin shell with loose soft pillows"), "straight": ("B07B4MDGDF", "three boxy cushions, thin black legs"), "midcentury": ("B082QCW3NJ", "button back, wooden base"),
         "deep": ("B072C8Q9RF", "deep dark sofa with bolsters"), "block": ("B07JBB5PHH", "very low leather block sofa on the floor"), "leather": ("B082QDZLRC", "brown leather, slanted legs")}


# ---------- Хавтас ----------
def folders(data_dir):
    return [Path(data_dir) / "idea", Path.home() / "Pictures" / "JARVIS" / "design"]


def files(data_dir):
    """Бүх зураг, шинэ нь түрүүнд: ([(нэр, зам, zip доторх нэр)], уншиж чадахгүй файлын тоо). Үндсэн хавтсыг байхгүй бол үүсгэнэ."""
    main, old = folders(data_dir)
    main.mkdir(parents=True, exist_ok=True)
    out, bad = [], 0
    for d in (main, old):
        if d.is_dir():
            got, _, other = S.pictures(d, None)
            out, bad = out + got, bad + other
    return out, bad


_IDEA = re.compile(r"(?<!\w)(?:idea|ideya|idee|айдиа|санааны|sanaanii|sanaanii?|санаа|sanaa|зургийн|zurgiin|zurgiinhaa)")
_FOLDER = re.compile(r"(?<!\w)(?:ха[вб]т[аы]?с|ha[vwb]+t[aiu]?s|folder|foldr|фолдер|papk|папк|сангаа|sangaa)|(?<!\w)(?:сан|san|санг|sang)(?!\w)")
_LOOK = re.compile(r"(?<!\w)(?:үз|уз|uz|vz|хар(?!д)|har(?!d)|унш|unsh|шинэчл|shinechl|ялга|yalga|сур(?!г)|sur(?!g)|scan|read)")
_OPEN = re.compile(r"(?<!\w)(?:нээ|nee|ne(?!\w)|open|хаана|haana|харуул|haruul)")
_OTHER = re.compile(r"(?<!\w)(?:устга|ustga|хуул|huul|зөө|zuu|zoo|нэрлэ|nerle|нэрий|neriig|үүсгэ|uusge|код|kod|төсөл|tusul|project|санаануу|sanaanuu)")


def open_request(c, has=None):
    """"idea havtas nee", "idea hawtas neeh", "idea folder open", "idea nee": нээхээс өөр зүйл хэлээгүй бол хавтас гэсэн үг дангаараа ч хангалттай."""
    if _OTHER.search(c) or not _IDEA.search(c):
        return False
    strict = re.search(r"(?<!\w)(?:idea|ideya)(?![\w.])", c)
    return bool(_FOLDER.search(c) and (_OPEN.search(c) or strict and not read_request(c)) or strict and _OPEN.search(c) and len(c.split()) <= 3)


def read_request(c, has=None):
    """"idea havtasaa uz", "idea dahi shine zurguudiig unsh"."""
    return bool(not _OTHER.search(c) and _IDEA.search(c) and re.search(r"(?<!\w)(?:idea|ideya|санааны|sanaanii)", c)
                and (_FOLDER.search(c) or re.search(r"(?<!\w)(?:зур[аг]|zur[ag])", c)) and _LOOK.search(re.sub(r"харуул\w*|haruul\w*", "", c)))


def again_request(c):
    """"idea havtasaa dahin uz": үзсэн зургуудыг ч дахин үзнэ."""
    return bool(re.search(r"(?<!\w)(?:дахин|dahin|дахиад|dahiad|бүгдийг|bugdiig|шинээр|shineer)", c))


# ---------- Хуудас хуваах ----------
def split(im, least=(150, 110)):
    """Хуудасны дэлгэцийн зураг → доторх зургууд [PIL], том нь түрүүнд. Ганц зураг бол өөрийг нь. Дэвсгэр өнгийн босоо, хэвтээ завсраар ээлжлэн хуваана."""
    from PIL import Image, ImageChops, ImageStat              # numpy хэрэглэхгүй: хэрэглэгчийн компьютерт суудаггүй
    im = im.convert("RGB")
    W, H = im.size
    k = max(1, round(max(W, H) / 1000))
    a = im.resize((max(1, W // k), max(1, H // k)), Image.BOX)
    many, tone = max(a.point([v // 6 for v in range(256)] * 3).getcolors(a.size[0] * a.size[1]))
    if many < 0.12 * a.size[0] * a.size[1]:                   # нэг өнгийн дэвсгэр алга: ганц зураг
        return [im]
    r, g, b = ImageChops.difference(a, Image.new("RGB", a.size, tuple(v * 6 + 3 for v in tone))).split()
    ink = ImageChops.lighter(ImageChops.lighter(r, g), b).point([255 if v > 10 else 0 for v in range(256)])
    found = []

    def share(part, ax):
        """Мөр (ax=0), багана (ax=1) бүрийн дүүргэлт 0-1."""
        w, h = part.size
        return [v / 255 for v in part.resize((w, 1) if ax else (1, h), Image.BOX).tobytes()]

    def cut(x0, y0, x1, y1, turn):
        if x1 <= x0 or y1 <= y0:
            return
        part = ink.crop((x0, y0, x1, y1))
        ys, xs = ([n for n, v in enumerate(share(part, ax)) if v > 0.02] for ax in (0, 1))
        if not ys or not xs:
            return
        x0, x1, y0, y1 = x0 + xs[0], x0 + xs[-1] + 1, y0 + ys[0], y0 + ys[-1] + 1
        if (x1 - x0) * k < least[0] or (y1 - y0) * k < least[1]:
            return
        part = ink.crop((x0, y0, x1, y1))
        for ax in (1, 0) if turn % 2 == 0 else (0, 1):
            empty, gaps, i = [v < 0.03 for v in share(part, ax)], [], 0
            while i < len(empty):
                j = i
                while j < len(empty) and empty[j]:
                    j += 1
                if j - i >= 3:
                    gaps.append((i, j))
                i = max(j, i + 1)
            if gaps:
                edge = [0] + [v for g in gaps for v in g] + [len(empty)]
                for p, q in zip(edge[::2], edge[1::2]):
                    if ax:
                        cut(x0 + p, y0, x0 + q, y1, turn + 1)
                    else:
                        cut(x0, y0 + p, x1, y0 + q, turn + 1)
                return
        w, h = x1 - x0, y1 - y0
        if ImageStat.Stat(part).mean[0] > 204 and max(ImageStat.Stat(a.crop((x0, y0, x1, y1))).stddev) > 18 and 0.35 < w / h < 3.2:      # бичиг, товч, хоосон талбай биш
            found.append((w * h, (x0 * k, y0 * k, min(W, x1 * k), min(H, y1 * k))))
    cut(0, 0, *a.size, 0)
    if len(found) < 3:                                        # цагаан хүрээтэй ганц зураг, 2 зурагтай самбар
        return [im]
    return [im.crop(r) for _, r in sorted(found, key=lambda f: -f[0])]


def pieces(raw):
    """Файлын агуулга → Gemini-д өгөх PNG-үүд (EXIF-гүй)."""
    from PIL import Image, ImageOps
    with Image.open(io.BytesIO(raw)) as im:
        rows = split(ImageOps.exif_transpose(im))
    out = []
    for p in rows:
        buf = io.BytesIO()
        p.save(buf, "PNG")
        out.append(S.shrink(buf.getvalue(), 900))
    return out


# ---------- Таних ----------
ZONE_EN = {"slat": "warm wood slats", "slat_dark": "dark or black slats", "flute": "cream fluted panel", "stone": "flat stone panel", "panel": "flat wood panel", "tall": "full-height closed wood cabinet",
           "flute_tall": "fluted cabinet with a rounded corner", "shelf": "open lit wood shelves", "shelf_dark": "open lit shelves with a black frame", "glass": "lit cabinet with glass doors"}
EXTRA = ('. Also add to every object: "kind": "' + "|".join(KINDS) + '" (tvwall = the wall with the television is the main subject, exterior = a building from outside). '
         'When a television wall is visible add "tv": {"left": [[zone, width], ...], "right": [[zone, width], ...], "mid": "' + "|".join(TW.MIDS) + '", "panel": "' + "|".join(TW.PANELS)
         + '", "cove": true if a light strip runs along the ceiling, "cab": {"front": "cream|wood|dark|tint", "body": "wood|cream|dark", "top": "wood|marble|cream|dark", "base": "floor|float|plinth", '
         '"open": true if it has an open compartment, "round": true if one end is rounded}, "mood": "light|dark"}. left and right list the vertical zones beside the television FROM THE OUTER EDGE TOWARD the '
         'television, width = share of the whole unit (0.06-0.35), zone = ' + ", ".join(f"{k} ({v})" for k, v in ZONE_EN.items()) + '. mid = the surface directly behind the television, panel = a separate '
         'floating panel with a glowing edge in front of it ("none" if there is none). "styles": up to 3 fitting styles of ' + "|".join(sorted(MD.PICK["sofa"].keys() - {"*", "hanok", "japanese", "tech_gaming"}) + ["scandinavian", "organic_modern", "mid_century"])
         + '. When a sofa is clearly visible add "sofa": "' + "|".join(SOFAS) + '" = the closest shape (' + ", ".join(f"{k}: {v[1]}" for k, v in SOFAS.items()) + '). For an interior with a visible ceiling add "ceiling": "' + "|".join(SC.CEILINGS) + '" (' + ", ".join(f"{k}: {v[1]}" for k, v in SC.CEILINGS.items()) + "). Omit what you cannot see.")


def objects(text, n):
    """AI-ийн хариуны бүтэн мөр бүр. Хариу дундаа тасарсан, код хүрээтэй, нэг мөр нь эвдэрсэн ч бусдыг нь авна; дугаарыг 1-ээс болгоно."""
    text, out, k = text or "", [], 0
    dec = json.JSONDecoder()
    while (k := text.find("{", k)) >= 0:
        try:
            r, k = dec.raw_decode(text, k)
        except ValueError:
            k += 1
            continue
        for q in r["items"] if isinstance(r.get("items"), list) else [r]:
            if isinstance(q, dict) and {"kind", "room", "tv", "i"} & q.keys():
                out.append(q)
    for r in out:
        try:
            r["i"] = int(r.get("i"))
        except (TypeError, ValueError):
            r["i"] = None
    nums = [r["i"] for r in out]
    if 0 in nums and n not in nums:
        for r in out:
            r["i"] = None if r["i"] is None else r["i"] + 1
    elif None in nums and len(out) == n:
        for j, r in enumerate(out, 1):
            r["i"] = j
    return [r for r in out if r["i"]]


def _recipe(tv):
    """AI {"zone", "width"} хэлбэрээр эсвэл хувиар (20) бичсэн ч жор болгоно."""
    if not isinstance(tv, dict):
        return None
    tv = dict(tv)
    for side in ("left", "right"):
        rows = []
        for z in tv.get(side) if isinstance(tv.get(side), list) else []:
            z = [z.get("zone"), z.get("width")] if isinstance(z, dict) else [z, 0.15] if isinstance(z, str) else z
            if isinstance(z, list) and len(z) == 2 and isinstance(z[0], str):
                rows.append([z[0].strip().lower(), z[1] / 100 if isinstance(z[1], (int, float)) and z[1] > 1 else z[1]])
        tv[side] = rows
    return TW.clean(tv)


def parse(rows, n):
    """objects-оос: [{"i", "kind", "tv" (цэвэрлэсэн жор | None), "sofa" (код | None), "styles"}]. Танихгүй утгыг хаяна."""
    out = []
    for r in rows:
        kind = str(r.get("kind") or "").strip().lower()
        if kind not in KINDS:
            kind = "tvwall" if isinstance(r.get("tv"), dict) else {"living": "living", "kitchen": "kitchen", "bedroom": "bedroom"}.get(r.get("room"), "interior" if r.get("room") in I.ROOMS else None)
        if not kind or not 1 <= r["i"] <= n or any(o["i"] == r["i"] for o in out):
            continue
        inside = kind not in ("exterior", "plan", "other")
        styles = [s for s in r.get("styles") if isinstance(s, str) and s in S.AR.STYLES][:3] if isinstance(r.get("styles"), list) else []
        out.append({"i": r["i"], "kind": kind, "tv": _recipe(r.get("tv")) if inside else None, "sofa": SOFAS[r["sofa"]][0] if inside and isinstance(r.get("sofa"), str) and r["sofa"] in SOFAS else None,
                    "styles": styles})
    return out


def look(shots, ask, page=False):
    """(зураг бүрийн төрөл, жор; jarvis_ideas-ийн санаанууд). Нэг асуултаар хоёуланг нь. page: хуваагдаагүй нэг хуудасны зураг. Хариу огт уншигдахгүй бол ValueError."""
    n = I.MAX_SHOT if page else len(shots)
    text = ask(I.SYSTEM, (I.SHOT if page else I.PHOTOS).format(n=n) + EXTRA, shots)
    rows = objects(text, n)
    got = parse(rows, n)
    if not got and not page:
        raise ValueError("Gemini-ийн хариуг уншиж чадсангүй" + (f": {' '.join(text.split())[:80]}" if text else " (хоосон)"))
    outside = {r["i"] for r in got if r["kind"] in ("exterior", "plan", "other")}
    ideas = []
    for r in rows:                                            # нэг мөр нь буруу бол бусад нь үлдэнэ
        try:
            ideas += [dict(q, **({"ceiling": r["ceiling"]} if r.get("ceiling") in SC.CEILINGS else {})) for q in I.parse(json.dumps([r]), n) if q["i"] not in outside]
        except (ValueError, TypeError, KeyError, AttributeError):
            pass
    return got, ideas


# ---------- Сан ----------
class Gallery:
    """data\\idea_index.json: {"seen": {зургийн хээ: төрөл}, "walls": [{"id", "recipe", "pic"}], "sofas": {код: тоо}, "rows": [хэв маягийн мөр], "next"}."""

    def __init__(self, data_dir):
        self.dir, self.path = Path(data_dir), Path(data_dir) / "idea_index.json"
        self.seen, self.walls, self.sofas, self.rows, self.next = {}, [], {}, [], 1
        self.now, self.bad = {}, []
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            self.seen = {str(k): v for k, v in d["seen"].items() if isinstance(v, dict)}
            for w in d["walls"]:
                r = TW.clean(w["recipe"])
                if r:
                    self.walls.append({"id": int(w["id"]), "recipe": dict(r, styles=[s for s in w["recipe"].get("styles") or [] if s in S.AR.STYLES]), "pic": str(w.get("pic") or "")})
            known = {v[0] for v in SOFAS.values()}
            self.sofas = {k: int(v) for k, v in d["sofas"].items() if k in known}
            self.rows = [r for r in d.get("rows") or [] if isinstance(r, dict) and S.parse_look(json.dumps([r]), 1)][-200:]
            self.next = max([int(d["next"])] + [w["id"] + 1 for w in self.walls])
            if d.get("v") != 2:                               # v26.2: уншигдаагүй хариуг ч "үзсэн" гэж тэмдэглэдэг байсан тул бүгдийг нэг удаа дахин үзнэ
                self.seen, self.sofas, self.rows = {}, {}, []
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            try:                                              # эвдэрсэн индексийг дарж бичихгүй; зургууд хавтсандаа хэвээр тул дахин уншина
                self.path.replace(self.path.with_suffix(".broken.json"))
            except OSError:
                pass
        for w in self.walls:
            self._register(w)
        MD.LIKED.clear()
        MD.LIKED.update(self.sofas)

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"v": 2, "seen": self.seen, "walls": self.walls, "sofas": self.sofas, "rows": self.rows[-200:], "next": self.next}, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    @staticmethod
    def _register(w):
        import jarvis_walls as WD
        WD.add_set(f"tv_mine{w['id']}", f"ТВ хана, таны зургаас №{w['id']}", dict(w["recipe"], left=[list(z) for z in w["recipe"]["left"]], right=[list(z) for z in w["recipe"]["right"]], mine=True))

    def _keep(self, r, name):
        """Нэг зургийн буйдан, ТВ ханын жорыг санд нэмнэ: (ханын дугаар | None, шинэ эсэх)."""
        if r["sofa"]:
            self.sofas[r["sofa"]] = self.sofas.get(r["sofa"], 0) + 1
            MD.LIKED[r["sofa"]] = self.sofas[r["sofa"]]
        twin = next((w["id"] for w in self.walls if {k: v for k, v in w["recipe"].items() if k != "styles"} == r["tv"]), None) if r["tv"] else None
        if not r["tv"] or twin or len(self.walls) >= KEEP:
            return twin, False
        w = {"id": self.next, "recipe": dict(r["tv"], styles=r["styles"]), "pic": name}
        self.next += 1
        self.walls.append(w)
        self._register(w)
        return w["id"], True

    def glance(self, raw, ask, src, page=False):
        """Хуулсан зураг, нээлттэй хуудсыг НЭГ асуултаар үзнэ: (санаанууд, таньсан ТВ ханууд, шинэ дугаарууд). Томруулж нээсэн зураг байвал зөвхөн түүнийг."""
        from PIL import Image
        shots = [S.shrink(raw, 1600)]
        if page:
            with Image.open(io.BytesIO(raw)) as im:
                parts = split(im)
            size = [p.size[0] * p.size[1] for p in parts]
            if len(parts) > 1:
                parts = parts[:1] if size[0] > 2.5 * size[1] else parts[:I.MAX_SHOT]
                shots, page = [], False
                for p in parts:
                    buf = io.BytesIO()
                    p.save(buf, "PNG")
                    shots.append(S.shrink(buf.getvalue(), 1100))
        found, ideas = look(shots, ask, page)
        got = [k for k in (self._keep(r, src) for r in found) if k[0]]
        if any(k[1] for k in got) or any(r["sofa"] for r in found):
            self.save()
        return ideas, [w for w in self.walls if w["id"] in {k[0] for k in got}], [k[0] for k in got if k[1]]

    def fresh(self):
        """Үзээгүй зургууд: [(нэр, хээ, агуулга)]. self.now: хавтсанд одоо байгаа бүх зургийн {хээ: нэр}; self.bad: уншигдаагүй файлууд."""
        out, self.now, self.bad = [], {}, []
        rows, _ = files(self.dir)
        for p in rows:
            try:
                raw = S.read(p)
            except Exception as e:                            # эвдэрсэн, хуулж дуусаагүй файл
                self.bad.append(f"{p[0]}: {type(e).__name__}")
                continue
            d = hashlib.sha1(raw).hexdigest()[:16]
            if d not in self.now:
                self.now[d] = p[0]
                if d not in self.seen:
                    out.append((p[0], d, raw))
        return out

    def again(self):
        """Хавтсанд байгаа бүх зургийг дахин үзүүлэхээр болгоно. Гаргасан загварууд үлдэнэ."""
        self.seen, self.sofas, self.rows = {}, {}, []
        MD.LIKED.clear()

    def learn(self, ask, stage=None, most=MAX_RUN, wait=None):
        """Шинэ зургуудыг үзэж санд нэмнэ: {"pics", "parts", "kinds": {төрөл: тоо}, "walls": [дугаар], "plain", "ideas": [...], "left", "errors", "files": [(нэр, мөр)]}.
        AI хариулаагүй, дутуу хариулсан, нээгдээгүй зургийг "үзсэн" гэж тэмдэглэхгүй: дараа дахин оролдоно. Файл бүр дуусмагц хадгална.
        wait(сек): үнэгүй хязгаар (429) хүрэхэд хүлээгээд үргэлжлүүлэх функц."""
        out = {"pics": 0, "parts": 0, "kinds": {}, "walls": [], "plain": 0, "ideas": [], "left": 0, "errors": [], "files": []}
        ready = []
        for name, d, raw in self.fresh():
            try:
                ready.append((name, d, pieces(raw)))
            except Exception as e:
                out["errors"].append(f"{name}: зургийг нээж чадсангүй ({type(e).__name__})")
                if type(e).__name__ == "UnidentifiedImageError":      # зураг биш файл: дахин оролдоод нэмэргүй
                    self.seen[d] = {"name": name, "kinds": [], "walls": []}
                    self.save()
        ready.sort(key=lambda r: len(r[2]) > 1)               # томоор нь хийсэн ганц зургууд түрүүнд, дараа нь хуудсууд
        queue, todo = [], {}
        for name, d, got in ready:
            if queue and len(queue) + len(got) > most:        # хуудсыг дундуур нь таслахгүй
                out["left"] += 1
                continue
            todo[d] = {"name": name, "kinds": [], "walls": [], "need": len(got), "ideas": []}
            queue += [(d, name, s) for s in got]
        total, waits, stop = len(queue), 0, False
        for size in (BATCH, 1):                               # дутуу хариулсан зургийг ганцаарчлан дахин асууна
            missed, i = [], 0
            while i < len(queue):
                part = queue[i:i + size]
                if stage:
                    stage(f"Зургийн сан: {out['parts']}/{total}")
                try:
                    found, ideas = look([s for _, _, s in part], ask)
                except ValueError as e:                       # хариу ирсэн ч уншигдсангүй
                    missed += part
                    i += size
                    if size == 1:
                        out["errors"].append(f"{part[0][1]}: {e}")
                    continue
                except Exception as e:
                    if wait and "429" in str(e) and waits < 6:
                        waits += 1
                        wait(40)
                        continue
                    out["errors"].append(str(e)[:120] or type(e).__name__)
                    stop = True                               # хязгаар хэтэрсэн, интернэтгүй: үлдсэнийг дараа үзнэ
                    break
                i += size
                by = {r["i"]: r for r in found}
                for r in ideas:
                    if r["i"] in by:
                        todo[part[r["i"] - 1][0]]["ideas"].append(r)
                for j, (d, name, shot) in enumerate(part, 1):
                    r, t = by.get(j), todo[d]
                    if not r:
                        missed.append((d, name, shot))
                        continue
                    out["parts"] += 1
                    out["kinds"][r["kind"]] = out["kinds"].get(r["kind"], 0) + 1
                    t["kinds"].append(r["kind"])
                    wall, new = self._keep(r, name)
                    if wall and wall not in t["walls"]:
                        t["walls"].append(wall)
                    out["plain"] += r["kind"] == "tvwall" and not wall
                    if new:
                        out["walls"].append(wall)
                    if len(t["kinds"]) == t["need"]:
                        self.seen[d] = {"name": name, "kinds": t["kinds"], "walls": t["walls"]}
                        self.rows += [q["row"] for q in t["ideas"]]
                        out["pics"] += 1
                        out["ideas"] += [dict(q, pic=d) for q in sorted(t["ideas"], key=lambda q: -q["good"])[:PAGE_IDEAS]]
                        self.save()
            queue = missed
            if stop or not queue:
                break
        for d, t in todo.items():
            if d in self.seen:
                out["files"].append((t["name"], brief(t)))
            elif t["kinds"]:
                out["files"].append((t["name"], brief(t) + f" ({len(t['kinds'])}/{t['need']} зураг, дараа үргэлжлүүлнэ)"))
            else:
                out["files"].append((t["name"], "үзэж амжаагүй, дараа үзнэ"))
        if out["walls"]:
            self.save()
        return out

    def state(self):
        """Хавтсанд одоо байгаа зургууд юу болсон: [(нэр, мөр)]. fresh()-ийн дараа."""
        return [(name, brief(self.seen[d]) if d in self.seen else "үзээгүй") for d, name in self.now.items()]

    def outside(self):
        """Гадна талын зургуудын нэр."""
        return [v["name"] for v in self.seen.values() if "exterior" in (v.get("kinds") or [])]


def brief(t):
    """Нэг файлын дүн: "ТВ хана 2, буйдан 1 → №3, №4"."""
    kinds = {k: t["kinds"].count(k) for k in dict.fromkeys(t.get("kinds") or [])}
    text = ", ".join(KINDS.get(k, k) + (f" {n}" if n > 1 else "") for k, n in sorted(kinds.items(), key=lambda v: -v[1])) or "нээгдэхгүй, эвдэрсэн файл"
    return text + (" → загвар " + ", ".join(f"№{w}" for w in t["walls"]) if t.get("walls") else "")


def table(rows, most=30):
    return "\n".join([f"• {name}: {text}" for name, text in rows[:most]] + ([f"• ... мөн {len(rows) - most} файл"] if len(rows) > most else []))


def report(r, walls):
    """Үзсэний тайлан. walls: Gallery.walls."""
    if not r["pics"] and not r["errors"] and not r["files"]:
        return "Шинэ зураг алга."
    out = [f"{r['pics']} файлаас {r['parts']} зураг ялгаж үзлээ:" if r["pics"] else "Зургуудыг үзэж чадсангүй:", table(r["files"])]
    new = [w for w in walls if w["id"] in r["walls"]]
    if new:
        out.append(f"ТВ ханын {len(new)} шинэ загвар сандаа нэмлээ:")
        out += [f"• №{w['id']}: {TW.info(w['recipe'])}" for w in new[:6]] + ([f"• ... мөн {len(new) - 6}"] if len(new) > 6 else [])
    elif r["pics"]:
        out.append("ТВ ханын шинэ загвар гарсангүй: " + (f"{r['plain']} ТВ хана нь энгийн, рейк, тавиур, хавтан нь танигдсангүй." if r["plain"] else
                   "санд аль хэдийн байгаатай ижил." if any("№" in t for _, t in r["files"]) else "эдгээр зурагт ТВ хана таниагүй.") + " Өнгө, материал, буйдангийн хэлбэрийг нь авсан.")
    if r["kinds"].get("exterior"):
        out.append(f"Гадна талын {r['kinds']['exterior']} зургийг дотор засалд хэрэглэхгүй. Байшин зуруулах бол зургаа хуулаад \"huulsan zurag shig baishin zur\" гээрэй.")
    if r["left"]:
        out.append(f"Үлдсэн {r['left']} файлыг дараагийн удаа үзнэ: \"idea havtasaa uz\".")
    if r["errors"]:
        out.append("⚠️ Алдаа: " + "; ".join(dict.fromkeys(r["errors"]))[:300])
    return "\n".join(out)
