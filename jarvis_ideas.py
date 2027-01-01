"""JARVIS: дизайны санааны сан. Хэрэглэгчийн үзүүлсэн зургаас өрөө бүрийн санааг дугаартай хадгалж, "5-r gal togoog hii" гэхэд хэрэглэнэ.

Зураг ирэх зам (бүгд хэрэглэгчийн командаар, нэг команд = нэг удаа):
  look: хэрэглэгчийн нээсэн Pinterest цонхны нэг зураг. JARVIS өөрөө гүйлгэхгүй, дарахгүй, хуудас татахгүй: Pinterest-ийн дүрэм автоматаар
        мэдээлэл цуглуулахыг, API-ийн мэдээллийг хадгалах, гуравдагч этгээдэд дамжуулахыг хориглодог (policy.pinterest.com/en/developer-guidelines).
  clip: хуулсан (Copy image) зураг.   folder: Pictures\\JARVIS\\design (main._learn_styles).
  find: Openverse, Wikimedia Commons-ийн нээлттэй лицензтэй (CC0, CC BY, CC BY-SA) зургийн хайлт, эх сурвалжийн холбоостой.
Зургийг хадгалахгүй: зөвхөн өнгө, материал, гэрэл, арлын хэлбэрийг ТОГТСОН утгаар авна. Нэг зохиогчийн ажлыг хуулбарлахгүй, өрөөний
байрлалыг JARVIS өөрөө зохионо. Гал тогоо, өрөөний сонголт нь plan["tones"] (jarvis_harmony), бусад нь хэв маяг (jarvis_styles.register) болно.
"""
import hashlib
import html
import json
import re
import urllib.parse
from pathlib import Path

import jarvis_harmony as HM
import jarvis_styles as S

# өрөө: (нэр, барилгын төрөл, танигдах үг). Дараалал чухал: "гал тогоо" нь "зочны"-оос түрүүнд
ROOMS = {
    "kitchen": ("гал тогоо", "house", r"гал\s*тогоо|gal\s*togoo|gal\s*togo|kitchen"),
    "bedroom": ("унтлагын өрөө", "house", r"унтлаг|untlag|bedroom"),
    "living": ("зочны өрөө", "house", r"зочны|zochn|zochin|living"),
    "dining": ("хоолны өрөө", "house", r"хоолны|hoolni|hooliin|dining"),
    "manager": ("ажлын өрөө", "house", r"ажлын\s*өрөө|ajliin\s*(?:o|u)r(?:o|u)|home\s*office"),
    "bathroom": ("угаалгын өрөө", "house", r"угаалг|ugaalg|bathroom"),
    "hall": ("үүд", "house", r"үүдний|uudnii|hallway"),
    "office": ("оффис", "office", r"оффис|офис|offis|ofis|office"),
    "cafe": ("кофе шоп", "cafe", r"кофе|kofe|кафе|kafe|cafe|coffee|ресторан|restoran|restaurant"),
    "lounge": ("лаунж", "lounge", r"лаунж|launj|lounge"),
    "bar": ("бар", "bar", r"(?:бар|bar)(?!\w)"),
}
SAY = {"kitchen": "gal togoo", "bedroom": "untlagiin oroo", "living": "zochnii oroo", "dining": "hoolnii oroo", "manager": "ajliin oroo", "bathroom": "ugaalgiin oroo",
       "hall": "uudnii oroo", "office": "offis", "cafe": "kofe shop", "lounge": "lounge", "bar": "bar"}       # командын жишээнд бичих хэлбэр
TONED = ("kitchen", "bedroom", "living", "dining", "manager")       # plan["tones"]-оор тусдаа тохируулж болдог өрөө
KITCHEN = ("skin", "top", "splash", "metal", "wood", "island")
MN = {"satin": "хагас гялгар", "gloss": "гялгар", "matt": "матт", "calacatta": "калакатта гантиг", "carrara": "каррара гантиг", "travertine": "травертин", "quartz": "кварц",
      "slate": "занар", "nero": "хар гантиг", "concrete": "бетон", "emperador": "хүрэн гантиг", "brass": "гууль", "bronze": "хүрэл", "copper": "зэс", "black": "хар металл",
      "steel": "ган", "oak": "царс", "walnut": "хушга", "ash": "үнс мод", "smoked": "утсан царс", "round": "бөөрөнхий арал", "square": "дөрвөлжин арал",
      "warm": "дулаан", "cool": "хүйтэн"}
MAX = 300

# ---------- Хүсэлт ----------
PIN = r"(?:pinterest|pintrest|pinterst|пинтерест|пинтэрест)"
_ROOM = "(?:" + "|".join(v[2] for v in ROOMS.values()) + ")"
_NUM = r"(?<![\dx*х.])(\d{1,3})\s*-?\s*(?:р|r|дугаар|dugaar)\s+"
_IDEA = r"(?:санаа|sanaa)"
_DO = r"(?:хий|hii|хийгээд|hiigeed|хийгээрэй|hiigeerei|хийгээч|hiigeech|шиг|shig|маягаар|mayagaar|зохио|zohio)"
# "5-r gal togoog hii", "5-r untlagiin oroo shig". "2-r untlagiin oroond tsonh hii" (2 дахь өрөөний засвар) таарахгүй: үйл үг нь шууд залгаа байх ёстой
USE_ROOM = re.compile(_NUM + _ROOM + r"\w*(?:\s*(?:өрөө|oroo|uruu|шоп|shop)\w*)?\s+" + _DO + r"(?!\w)")
# Шинэ зурагт: "12x10 baishin zur, 5-r gal togootoi"
WITH_ROOM = re.compile(_NUM + _ROOM + r"\w*?(?:\s*(?:өрөө|oroo|uruu)\w*?)?(?:той|toi|тай|tai|тэй|tei|шиг|\s+shig|\s+шиг)(?!\w)")
USE_IDEA = re.compile(_NUM + _IDEA)
SIZED = re.compile(r"\d+\s*(?:m|м|metr|метр)?\s*[*xх×]\s*\d+")
LOOK = ["хар!", "har!", "хараад", "haraad", "харж", "harj", "хараач", "haraach", "хараарай", "haraarai", "үз!", "uz!", "үзээд", "uzeed", "үзээрэй", "uzeerei", "look"]
TAKE = ["ав!", "av!", "аваад", "avaad", "авч", "avch", "аваарай", "avaarai", "аваач", "avaach", "авчих", "avchih", "хадгал", "hadgal", "тогтоо", "togtoo", "сур!", "sur!", "нэм", "nem"]
SCREEN = ["дэлгэц", "delgets", "delgec", "screen", "десктоп", "desktop"]
COPIED = ["хуулсан", "huulsan", "copy", "clipboard"]
SHOW = ["харуул", "haruul", "жагсаа", "jagsaa", "ямар", "yamar", "list"]
DROP = ["устга", "ustga", "хас!", "has!", "мартаа", "martaa", "март!", "mart!", "хэрэггүй", "hereggui"]
FIND = ["хай!", "hai!", "хайгаад", "haigaad", "хайж", "haij", "хайгаарай", "haigaarai", "ол!", "ol!", "олоод", "olood", "олж", "olj", "олоорой", "oloorei"]
COLOR = {"цагаан": ("white", ["цагаан", "tsagaan"]), "шаргал": ("beige", ["шаргал", "shargal"]), "саарал": ("grey", ["саарал", "saaral"]), "хар": ("black", ["хар өнгө", "har ongo", "har ung", "хар гал", "har gal"]),
         "хүрэн": ("brown", ["хүрэн", "huren"]), "ногоон": ("green", ["ногоон", "nogoon"]), "хөх": ("blue", ["хөх", "huh!", "hoh!", "цэнхэр", "tsenher"]), "модон": ("wooden", ["модон", "modon"])}


def room_of(c):
    return next((k for k, v in ROOMS.items() if re.search(r"(?<!\w)(?:" + v[2] + ")", c)), None)


def color_of(c, has):
    return next((k for k, v in COLOR.items() if has(v[1])), None)


def numbers(c):
    """Командад дурдсан санааны дугаарууд. "7, 8-r sanaa" ч болно."""
    m = re.search(r"((?:\d{1,3}\s*(?:-?\s*[рr])?\s*(?:,|ба|ba|болон|bolon)?\s*)+)(?:-?\s*(?:р|r|дугаар|dugaar))\s+(?:" + _IDEA + "|" + _ROOM + ")", c)
    return [int(n) for n in re.findall(r"\d{1,3}", m.group(1))] if m else []


def request(c, has):
    """None | {"do": "use"|"look"|"clip"|"list"|"forget"|"find", "room", "color", "ids", "screen"}. has(үгс): main-ийн _has; c жижиг үсгээр."""
    if SIZED.search(c):
        return None                                     # шинэ зураг: named() тэндээс нь дугаарыг авна
    pin, idea = bool(re.search(PIN, c)), bool(re.search(r"(?<!\w)" + _IDEA, c))
    out = {"room": room_of(c), "color": color_of(c, has), "ids": numbers(c), "screen": not pin and has(SCREEN)}
    if out["ids"]:
        if has(DROP) and idea:
            return dict(out, do="forget")
        if USE_ROOM.search(c) or USE_IDEA.search(c) and re.search(r"(?<!\w)(?:" + _DO[3:-1] + r"|болго|bolgo|ашигла|ashigla|хэрэглэ|heregle)", c):
            return dict(out, do="use")
    if has(COPIED) and (idea or has(["зураг", "зург", "zurag", "zurg"])) and has(TAKE + LOOK) and not has(["файл", "file", "fail"]):
        return dict(out, do="clip")
    if pin and has(LOOK + TAKE) or idea and out["screen"] and has(LOOK + TAKE):
        return dict(out, do="look")
    if idea and has(FIND) and not has(["чиг хандлаг", "chig handlag", "тренд", "trend", "уламжлал", "ulamjlal"]):
        return dict(out, do="find")
    if idea and has(["зургийн", "zurgiin", "зургаас", "zurgaas"]) and has(TAKE):
        return dict(out, do="clip")
    if idea and has(SHOW) and (has(["сан!", "san!", "санаанууд", "sanaanuud", "миний", "minii", "хадгалсан", "hadgalsan"])):
        return dict(out, do="list")
    return None


def named(c):
    """Шинэ зургийн хүсэлтэд нэрлэсэн санааны дугаарууд: "12x10 baishin zur 5-r gal togootoi, 7-r sanaagaar"."""
    return list(dict.fromkeys(int(m.group(1)) for r in (WITH_ROOM, USE_ROOM, USE_IDEA) for m in r.finditer(c)))


# ---------- Зургаас таних ----------
SYSTEM = S.LOOK_SYSTEM
_FIELDS = ('{{"i": 1, "room": "' + "|".join(ROOMS) + '|other", "good": 1-5, "main": "RRGGBB", "accent": "RRGGBB", "temp": "warm|cool", "front": "RRGGBB", "skin": "satin|gloss|matt", '
           '"top": "' + "|".join(HM.STONES) + '", "splash": "' + "|".join(HM.STONES) + '", "metal": "' + "|".join(HM.METALS) + '", "woodkind": "' + "|".join(HM.WOODS) + '", "island": "round|square|none", '
           + '"colors"' + S.LOOK_PROMPT.split('"colors"', 1)[1].split("}}. ", 1)[0] + "}}")
_RULES = (". main = the dominant furniture or textile colour, accent = the one standout colour, front = kitchen cabinet fronts, top = kitchen worktop, splash = kitchen backsplash; "
          'use null for a kitchen field you cannot see. good = how clear, well lit and well designed the interior is (5 = magazine quality). In "colors" top = table and counter tops, wet = bathroom or '
          'kitchen tile; give the best matching colour when a part is not visible. room "other" when it is not a finished building interior.')
PHOTOS = "For each of the {n} pictures, in order, return one object in a JSON array (i = picture number): " + _FIELDS + _RULES
SHOT = ("The picture is one screenshot of a web page the user is browsing. If one interior photo is opened large, return a JSON array with one object for that photo only. Otherwise return one object for "
        "each clearly visible interior photo, at most {n}, row by row (i = 1, 2, ...): " + _FIELDS + _RULES + " Ignore adverts, logos, page text and people.")
MAX_SHOT = 6


def _hex(v):
    v = str(v or "").lstrip("#").upper()
    return v if re.fullmatch(r"[0-9A-F]{6}", v) else None


def parse(text, n):
    """AI-ийн хариунаас зөвхөн тогтсон утгуудыг авна: [{"i", "good", "room", "row" (jarvis_styles-ийн мөр), "tones"}]."""
    m = re.search(r"\[.*\]", text or "", re.S)
    out = []
    for r in json.loads(m.group(0)) if m else []:
        if not isinstance(r, dict) or r.get("room") not in ROOMS or not isinstance(r.get("i"), int) or not 1 <= r["i"] <= n or len(out) >= n:
            continue
        row = S.parse_look(json.dumps([dict(r, type=ROOMS[r["room"]][1])]), 1)
        if not row:
            continue
        t = {"temp": r.get("temp") if r.get("temp") in ("warm", "cool") else None}
        if r["room"] == "kitchen":
            t.update({k: r.get("woodkind" if k == "wood" else k) for k in KITCHEN}, front=_hex(r.get("front")))
        else:
            t.update(main=_hex(r.get("main")), accent=_hex(r.get("accent")), wall=row[0]["colors"]["wall"])
        t = {k: v for k, v in t.items() if isinstance(v, str)}
        if r["room"] in TONED:
            t = HM.clean({r["room"]: t}).get(r["room"], {})
        good = r.get("good")
        out.append({"i": r["i"], "good": good if isinstance(good, int) else 3, "room": r["room"], "row": row[0], "tones": t})
    return out


def look(shots, ask, screen=False):
    """ask(system, prompt, [png]) → санаанууд. shots: jarvis_styles.shrink-ээр жижигрүүлсэн PNG-үүд; screen: нэг дэлгэцийн зураг, олон санаатай."""
    n = MAX_SHOT if screen else len(shots)
    return parse(ask(SYSTEM, (SHOT if screen else PHOTOS).format(n=n), shots), n)


def describe(r):
    """Санааг нэг мөрөөр: "ногоон, матт нүүр, кварц тавцан, гууль, бөөрөнхий арал, дулаан"."""
    t, c = r["tones"], r["row"]["colors"]
    if r["room"] == "kitchen":
        bits = [S.color_name(t["front"]) + (f", {MN[t['skin']]}" if t.get("skin") else "") + " нүүр" if t.get("front") else "",
                f"{MN[t['top']]} тавцан" if t.get("top") else "", MN.get(t.get("metal"), ""), MN.get(t.get("wood"), ""), MN.get(t.get("island"), "")]
    else:
        bits = [S.color_name(c["wall"]) + " хана", (S.color_name(t["main"]) if t.get("main") else S.color_name(c["fabric"])) + " тавилга",
                S.color_name(t["accent"]) + " өргөлт" if t.get("accent") else "", S.color_name(c["floor"]) + " " + S.FLOORS[r["row"]["floor"]]]
    return ", ".join(b for b in bits + [MN.get(t.get("temp"), "")] if b)


def digest(raw):
    return hashlib.sha1(raw).hexdigest()[:16]


class Ideas:
    """data/ideas.json: [{"id", "room", "row", "tones", "src", "link", "by", "pic"}]. Дугаар дахин ашиглагдахгүй."""

    def __init__(self, data_dir):
        self.path, self.items, self.next = Path(data_dir) / "ideas.json", [], 1
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
            for r in saved["items"]:
                self._register(r)
                self.items.append(r)
            self.next = max([int(saved["next"])] + [r["id"] + 1 for r in self.items])
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError):       # эвдэрсэн файлыг дарж бичихгүй, хажууд нь үлдээнэ
            self.items = []
            try:
                self.path.replace(self.path.with_suffix(".broken.json"))
            except OSError:
                pass

    @staticmethod
    def _register(r):
        rec = S.merge([r["row"]])
        rec["name"] = f"{r['id']}-р санаа, {ROOMS[r['room']][0]}"
        S.register(style_key(r["id"]), rec)

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"next": self.next, "items": self.items}, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    def _twin(self, r):
        far = lambda a, b: sum((x - y) ** 2 for x, y in zip(S._rgb(a), S._rgb(b))) ** 0.5
        for o in self.items:
            if o["room"] == r["room"] and {k: v for k, v in o["tones"].items() if not _hex(v)} == {k: v for k, v in r["tones"].items() if not _hex(v)} \
                    and max(far(o["row"]["colors"][k], r["row"]["colors"][k]) for k in ("wall", "wood", "fabric", "floor")) < 24 \
                    and all(far(v, o["tones"][k]) < 24 for k, v in r["tones"].items() if _hex(v) and _hex(o["tones"].get(k))):
                return o
        return None

    def add(self, found, src, link="", by="", pic=""):
        """(шинээр нэмсэн, өмнө нь байсан ижил санаанууд)."""
        new, old = [], []
        for r in found:
            twin = self._twin(r)
            if twin:
                if twin not in new + old:
                    old.append(twin)
                continue
            if len(self.items) >= MAX:
                break
            it = {"id": self.next, "room": r["room"], "row": r["row"], "tones": r["tones"], "src": src, "link": r.get("link") or link, "by": r.get("by") or by, "pic": r.get("pic") or pic}
            if r.get("ceiling"):
                it["ceiling"] = r["ceiling"]                   # таазны хэлбэр (jarvis_scheme.CEILINGS)
            self.next += 1
            self._register(it)
            self.items.append(it)
            new.append(it)
        if new:
            self.save()
        return new, old

    def get(self, i):
        return next((r for r in self.items if r["id"] == i), None)

    def has_pic(self, pic):
        return any(r.get("pic") == pic for r in self.items)

    def forget(self, ids):
        gone = [r["id"] for r in self.items if r["id"] in ids]
        self.items = [r for r in self.items if r["id"] not in ids]      # хэв маяг нь энэ удаагийн ажиллагаанд үлдэнэ: хуучин зураг хэвээр нээгдэнэ
        if gone:
            self.save()
        return gone

    def pick(self, room=None, color=None):
        return [r for r in self.items if (not room or r["room"] == room) and (not color or color in describe(r))]


def style_key(i):
    return f"idea_{i}"


def line(r):
    return f"{r['id']}. {ROOMS[r['room']][0].capitalize()}: {describe(r)}"


def tones_for(r):
    """Санааг plan["tones"] болгоно. Өрөө нь тусдаа тохируулагддаггүй бол {}."""
    return {r["room"]: dict(r["tones"])} if r["room"] in TONED and r["tones"] else {}


def apply(plan, ideas, whole=False):
    """Санаануудыг планд өгнө: айлын өрөөнд tones, бусад төрөл эсвэл whole үед хэв маяг. (хэрэглэсэн, тохироогүй) дугаарууд."""
    used, unfit = [], []
    kind = S.OF.get(plan.get("purpose", "house"))
    for r in ideas:
        t = tones_for(r)
        same = ROOMS[r["room"]][1] == kind
        if kind == "house" and same and t:
            base = {"all": {"temp": r["tones"].get("temp")}} if whole else plan.get("tones") or {}       # бүх байшин: хуучин өрөөний сонголт үлдэхгүй
            plan["tones"] = HM.clean({**base, **t})
        if same and (whole or kind != "house" or not t):
            plan["style"] = style_key(r["id"])
            plan["mine"] = [*(plan.get("mine") or []), "style"]
        (used if same else unfit).append(r["id"])
    return used, unfit


def board(items, path):
    """Санаануудын өнгөний самбар (PNG). Эх зургийг харуулахгүй: JARVIS-ийн өөрийн зурсан өнгө, тайлбар."""
    import textwrap
    from PIL import Image, ImageDraw
    import jarvis_acadpro as PR
    W, H, cols = 460, 230, 3
    rows = -(-len(items) // cols)
    im = Image.new("RGB", (cols * W + 20, rows * H + 20), "#F4F1EC")
    d = ImageDraw.Draw(im)
    for n, r in enumerate(items):
        x, y = 20 + n % cols * W, 20 + n // cols * H
        d.rectangle((x, y, x + W - 20, y + H - 20), fill="white")
        c, t = r["row"]["colors"], r["tones"]
        chips = [c["wall"], t.get("front") or t.get("main") or c["fabric"], t.get("accent") or c["metal"], c["wood"], c["floor"]]
        w = (W - 20) / len(chips)
        for k, h in enumerate(chips):
            d.rectangle((round(x + k * w), y, round(x + (k + 1) * w), y + 100), fill="#" + h)
        d.text((x + 12, y + 108), f"{r['id']}. {ROOMS[r['room']][0].capitalize()}", font=PR._font(22), fill="#222222")
        d.multiline_text((x + 12, y + 140), "\n".join(textwrap.wrap(describe(r), 42)[:3]), font=PR._font(17), fill="#555555", spacing=3)
    im.save(path)
    return path


# ---------- Нээлттэй сангийн хайлт (Openverse, болохгүй бол Wikimedia Commons) ----------
API = "https://api.openverse.org/v1/images/"
COMMONS = "https://commons.wikimedia.org/w/api.php"
OPEN = "cc0,pdm,by,by-sa"
FREE = re.compile(r"^(?:CC0|Public domain|CC BY(?:-SA)?(?: \d.*)?)$", re.I)
ROOM_EN = {"kitchen": "kitchen", "bedroom": "bedroom", "living": "living room", "dining": "dining room", "manager": "home office", "bathroom": "bathroom", "hall": "hallway",
           "office": "office", "cafe": "cafe", "lounge": "lounge", "bar": "bar"}
NOTE = {"Openverse": "Openverse-ийн хайлтаар олов (Openverse энэ програмыг баталгаажуулаагүй).", "Wikimedia Commons": "Wikimedia Commons-ийн хайлтаар олов."}


def _openverse(q, count, fetch):
    url = API + "?" + urllib.parse.urlencode({"q": q, "license": OPEN, "page_size": 20, "mature": "false"})
    for r in json.loads(fetch(url, 4 * 2 ** 20)).get("results") or []:
        if str(r.get("thumbnail") or "").startswith(API) and r.get("license") in OPEN.split(","):
            lic = {"cc0": "CC0", "pdm": "нийтийн өмч"}.get(r["license"]) or f"CC {r['license'].upper()} {r.get('license_version') or ''}".strip()
            yield r["thumbnail"], str(r.get("foreign_landing_url") or ""), str(r.get("creator") or ""), lic


def _commons(q, count, fetch):
    url = COMMONS + "?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 20, "gsrsearch": q + " filetype:bitmap",
        "prop": "imageinfo", "iiprop": "url|mime|extmetadata", "iiurlwidth": 960, "iiextmetadatafilter": "LicenseShortName|Artist"})
    pages = (json.loads(fetch(url, 4 * 2 ** 20)).get("query") or {}).get("pages") or {}
    for p in sorted(pages.values(), key=lambda p: p.get("index", 0)):
        r = (p.get("imageinfo") or [{}])[0]
        meta = r.get("extmetadata") or {}
        lic = str((meta.get("LicenseShortName") or {}).get("value") or "")
        if r.get("mime") in ("image/jpeg", "image/png", "image/webp") and FREE.match(lic) and str(r.get("thumburl") or "").startswith("https://upload.wikimedia.org/"):
            who = html.unescape(re.sub(r"<[^>]+>", "", str((meta.get("Artist") or {}).get("value") or "")))
            yield r["thumburl"], str(r.get("descriptionurl") or ""), " ".join(who.split())[:80], lic


def search(room, color=None, extra="", count=8, fetch=None):
    """Нээлттэй лицензтэй зургууд: ([{"raw", "link", "by"}], сангийн нэр). fetch(url, хязгаар) → bytes. Зөвхөн ерөнхий үг илгээнэ.
    Openverse хязгаартаа хүрсэн, зураг олоогүй бол Wikimedia Commons-оос. Хоёулаа болохгүй бол сүүлчийн OSError."""
    q = " ".join(x for x in ("modern", COLOR[color][0] if color else "", extra, ROOM_EN[room or "living"], "interior") if x)
    err = None
    for name, source in (("Openverse", _openverse), ("Wikimedia Commons", _commons)):
        out = []
        try:
            for thumb, link, who, lic in source(q, count, fetch):
                if not link.startswith("https://"):
                    continue
                try:
                    raw = fetch(thumb, 10 * 2 ** 20)
                except OSError as e:
                    err = e
                    if getattr(e, "code", 0) == 429:
                        break
                    continue
                out.append({"raw": raw, "link": link, "by": f"{who or 'зохиогч тодорхойгүй'}, {lic}"})
                if len(out) == count:
                    break
        except (OSError, ValueError) as e:
            err = e
        if out:
            return out, name
    if isinstance(err, OSError):
        raise err
    return [], ""
