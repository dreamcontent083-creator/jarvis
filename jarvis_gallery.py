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
import jarvis_styles as S
import jarvis_tvwall as TW

HEALTH = [
    ("draw", "data\\idea хавтас: хуудас хуваах, жор, ялгалт", "@gallery", {}),
]

KINDS = {"tvwall": "ТВ хана", "sofa": "буйдан", "living": "зочны өрөө", "kitchen": "гал тогоо", "bedroom": "унтлагын өрөө", "interior": "бусад дотор засал", "exterior": "байшингийн гадна тал",
         "plan": "план зураг", "other": "хамаарахгүй"}
BATCH, MAX_RUN = 6, 36                 # нэг асуултад, нэг удаад үзэх зургийн дээд тоо (Gemini-ийн үнэгүй хязгаар)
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


def open_request(c, has):
    """"idea havtas nee", "sanaanii havtsaa neegeerei"."""
    return bool(has(["idea", "санааны", "sanaanii", "санаа", "sanaa", "зургийн", "zurgiin"]) and has(["хавтас", "хавтс", "havtas", "havts", "folder", "фолдер", "сан!", "san!", "санг", "sangaa", "sang!"])
                and has(["нээ", "nee!", "neeg", "neej", "neech", "neegeed", "хаана", "haana"]))


def read_request(c, has):
    """"idea havtasaa uz", "idea dahi shine zurguudiig unsh"."""
    return bool(has(["idea", "санааны", "sanaanii"]) and has(["хавтас", "хавтс", "havtas", "havts", "folder", "фолдер", "зураг", "зург", "zurag", "zurg"])
                and has(["үз!", "uz!", "vz!", "үзээд", "uzeed", "үзээрэй", "uzeerei", "хар!", "har!", "хараад", "haraad", "унш", "unsh", "шинэчл", "shinechl", "ялга", "yalga", "сур!", "sur!"]))


# ---------- Хуудас хуваах ----------
def split(im, least=(150, 110)):
    """Хуудасны дэлгэцийн зураг → доторх зургууд [PIL], том нь түрүүнд. Ганц зураг бол өөрийг нь. Дэвсгэр өнгийн босоо, хэвтээ завсраар ээлжлэн хуваана."""
    import numpy as np
    from PIL import Image
    im = im.convert("RGB")
    W, H = im.size
    k = max(1, round(max(W, H) / 1000))
    a = np.asarray(im.resize((max(1, W // k), max(1, H // k)), Image.BOX)).astype(int)
    tones, n = np.unique((a // 6).reshape(-1, 3), axis=0, return_counts=True)
    back = tones[n.argmax()] * 6 + 3
    if n.max() < 0.12 * n.sum():                              # нэг өнгийн дэвсгэр алга: ганц зураг
        return [im]
    ink = np.abs(a - back).max(2) > 10
    found = []

    def cut(x0, y0, x1, y1, turn):
        part = ink[y0:y1, x0:x1]
        ys, xs = np.where(part.mean(1) > 0.02)[0] if part.size else [], np.where(part.mean(0) > 0.02)[0] if part.size else []
        if not len(ys) or not len(xs):
            return
        x0, x1, y0, y1 = x0 + xs[0], x0 + xs[-1] + 1, y0 + ys[0], y0 + ys[-1] + 1
        if (x1 - x0) * k < least[0] or (y1 - y0) * k < least[1]:
            return
        part = ink[y0:y1, x0:x1]
        for ax in (1, 0) if turn % 2 == 0 else (0, 1):
            empty, gaps, i = part.mean(1 - ax) < 0.03, [], 0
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
        if part.mean() > 0.8 and a[y0:y1, x0:x1].std() > 18 and 0.35 < w / h < 3.2:      # бичиг, товч, хоосон талбай биш
            found.append((w * h, (x0 * k, y0 * k, min(W, x1 * k), min(H, y1 * k))))
    cut(0, 0, a.shape[1], a.shape[0], 0)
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
         + '. When a sofa is clearly visible add "sofa": "' + "|".join(SOFAS) + '" = the closest shape (' + ", ".join(f"{k}: {v[1]}" for k, v in SOFAS.items()) + "). Omit what you cannot see.")


def parse(text, n):
    """AI-ийн хариунаас: [{"i", "kind", "tv" (цэвэрлэсэн жор | None), "sofa" (код | None), "styles"}]. Танихгүй утгыг хаяна."""
    m = re.search(r"\[.*\]", text or "", re.S)
    out = []
    try:
        rows = json.loads(m.group(0)) if m else []
    except ValueError:
        rows = []
    for r in rows:
        if not isinstance(r, dict) or not isinstance(r.get("i"), int) or not 1 <= r["i"] <= n or r.get("kind") not in KINDS or any(o["i"] == r["i"] for o in out):
            continue
        inside = r["kind"] not in ("exterior", "plan", "other")
        styles = [s for s in r.get("styles") if isinstance(s, str) and s in S.AR.STYLES][:3] if isinstance(r.get("styles"), list) else []
        out.append({"i": r["i"], "kind": r["kind"], "tv": TW.clean(r.get("tv")) if inside else None, "sofa": SOFAS[r["sofa"]][0] if inside and isinstance(r.get("sofa"), str) and r["sofa"] in SOFAS else None,
                    "styles": styles})
    return out


def look(shots, ask, page=False):
    """(зураг бүрийн төрөл, жор; jarvis_ideas-ийн санаанууд). Нэг асуултаар хоёуланг нь. page: хуваагдаагүй нэг хуудасны зураг."""
    n = I.MAX_SHOT if page else len(shots)
    text = ask(I.SYSTEM, (I.SHOT if page else I.PHOTOS).format(n=n) + EXTRA, shots)
    got = parse(text, n)
    outside = {r["i"] for r in got if r["kind"] in ("exterior", "plan", "other")}
    try:
        ideas = [r for r in I.parse(text, n) if r["i"] not in outside]
    except ValueError:
        ideas = []
    return got, ideas


# ---------- Сан ----------
class Gallery:
    """data\\idea_index.json: {"seen": {зургийн хээ: төрөл}, "walls": [{"id", "recipe", "pic"}], "sofas": {код: тоо}, "rows": [хэв маягийн мөр], "next"}."""

    def __init__(self, data_dir):
        self.dir, self.path = Path(data_dir), Path(data_dir) / "idea_index.json"
        self.seen, self.walls, self.sofas, self.rows, self.next = {}, [], {}, [], 1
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
        tmp.write_text(json.dumps({"seen": self.seen, "walls": self.walls, "sofas": self.sofas, "rows": self.rows[-200:], "next": self.next}, ensure_ascii=False, indent=1), encoding="utf-8")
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
        """Үзээгүй зургууд: [(нэр, хээ, агуулга)]. Уншигдахгүй файлыг алгасна."""
        out = []
        rows, _ = files(self.dir)
        for p in rows:
            try:
                raw = S.read(p)
            except Exception:                                 # эвдэрсэн, хуулж дуусаагүй файл
                continue
            d = hashlib.sha1(raw).hexdigest()[:16]
            if d not in self.seen and all(d != o[1] for o in out):
                out.append((p[0], d, raw))
        return out

    def learn(self, ask, stage=None, rows=None):
        """Шинэ зургуудыг үзэж санд нэмнэ: {"pics", "parts", "kinds": {төрөл: тоо}, "walls": [дугаар], "ideas": [...], "left", "errors"}."""
        rows = self.fresh() if rows is None else rows
        out = {"pics": 0, "parts": 0, "kinds": {}, "walls": [], "ideas": [], "left": 0, "errors": []}
        queue, todo = [], {}
        for n, (name, d, raw) in enumerate(rows):
            if len(queue) >= MAX_RUN:
                out["left"] = len(rows) - n
                break
            try:
                got = pieces(raw)
            except Exception as e:
                out["errors"].append(f"{name}: {type(e).__name__}")
                self.seen[d] = {"name": name, "kinds": ["other"]}
                continue
            got = got[:max(1, MAX_RUN - len(queue))]
            todo[d] = {"name": name, "need": len(got), "kinds": []}
            queue += [(d, name, s) for s in got]
        for i in range(0, len(queue), BATCH):
            part = queue[i:i + BATCH]
            if stage:
                stage(f"Зургийн сан: {i}/{len(queue)}")
            try:
                found, ideas = look([s for _, _, s in part], ask)
            except Exception as e:                            # энэ багцын зургууд "үзсэн" болохгүй: дараа дахин оролдоно
                out["errors"].append(str(e)[:120] or type(e).__name__)
                for d, _, _ in part:
                    todo[d]["fail"] = True
                continue
            by = {r["i"]: r for r in found}
            for j, (d, name, _) in enumerate(part, 1):
                r = by.get(j) or {"kind": "other", "tv": None, "sofa": None, "styles": []}
                out["parts"] += 1
                out["kinds"][r["kind"]] = out["kinds"].get(r["kind"], 0) + 1
                todo[d]["kinds"].append(r["kind"])
                wall, new = self._keep(r, name)
                if new:
                    out["walls"].append(wall)
            out["ideas"] += [dict(r, pic=part[r["i"] - 1][0]) for r in ideas]
            self.rows += [r["row"] for r in ideas]
        for d, t in todo.items():
            if not t.get("fail"):
                self.seen[d] = {"name": t["name"], "kinds": t["kinds"]}
                out["pics"] += 1
        if out["pics"] or out["walls"]:
            self.save()
        return out

    def outside(self):
        """Гадна талын зургуудын нэр."""
        return [v["name"] for v in self.seen.values() if "exterior" in (v.get("kinds") or [])]


def report(r, walls):
    """Үзсэний тайлан. walls: Gallery.walls."""
    if not r["pics"] and not r["errors"]:
        return "Шинэ зураг алга."
    kinds = ", ".join(f"{KINDS[k]} {n}" for k, n in sorted(r["kinds"].items(), key=lambda v: -v[1]) if k != "other")
    out = [f"{r['pics']} файлаас {r['parts']} зураг ялгаж үзлээ" + (f": {kinds}." if kinds else ".")]
    new = [w for w in walls if w["id"] in r["walls"]]
    if new:
        out.append(f"ТВ ханын {len(new)} шинэ загвар сандаа нэмлээ:")
        out += [f"• №{w['id']}: {TW.info(w['recipe'])}" for w in new[:6]] + ([f"• ... мөн {len(new) - 6}"] if len(new) > 6 else [])
    if r["kinds"].get("exterior"):
        out.append(f"Гадна талын {r['kinds']['exterior']} зургийг дотор засалд хэрэглэхгүй. Байшин зуруулах бол зургаа хуулаад \"huulsan zurag shig baishin zur\" гээрэй.")
    if r["left"]:
        out.append(f"Үлдсэн {r['left']} файлыг дараагийн удаа үзнэ: \"idea havtasaa uz\".")
    if r["errors"]:
        out.append(f"⚠️ Зарим зургийг үзэж чадсангүй: {r['errors'][0]}")
    return "\n".join(out)
