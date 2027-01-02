"""JARVIS: дэлгүүрээс сонгосон буйданг рендерт ӨӨРИЙГ НЬ тавих (үнэгүй, хагас автомат).

1. "songoson buidang 3d bolgo": барааны зургийг дэлгүүрийн хуудаснаас татаж, зургаас 3D хийдэг үнэгүй сайтыг (SITE) нээнэ. Зургийг хэрэглэгч өөрөө оруулна.
2. "3d file belen": татаж авсан .glb-г Downloads-оос олж ТУХАЙН бараанд холбоно. Өөр буйдан сонговол энэ файл орохгүй, буцааж сонговол дахин орно.
3. Рендерт дэлгүүрийн бичсэн урт, гүн, өндрөөр нь тавина (blender/jarvis_interior3d.sofa). Урд талыг нь өөрөө олно, буруу бол "buidangiin 3d zagvariig erguul".
Файлууд: data/3d_library/shop/<барааны код>/. Бүртгэл нь library.json-ийн models дотор, түлхүүр нь "shop:<код>".
"""
import hashlib
import html
import json
import re
import shutil
import struct
import time
import urllib.parse
import urllib.request
from pathlib import Path

import jarvis_catalog as CT
import jarvis_models as MD

HEALTH = [("draw", "Дэлгүүрийн буйдангийн 3D файл", "@shopmodel", {}), ("blender", "Дэлгүүрийн буйданг рендерт хэмжээгээр нь", "@shopmodel_3d", {})]
SITE = "https://huggingface.co/spaces/microsoft/TRELLIS.2"
TYPES = (".glb", ".blend")
PHOTO = 20 * 1024 * 1024
_SOFA = r"(?:буйдан|диван|buidan|buydan|divan)(?:г|гийг|ийг|аа|гаа|гийгаа|гийн|ы|ны|g|giig|iig|aa|gaa|giigaa|giin|ii|nii)?(?!\w)"
_3D = r"3\s*-?\s*[dд](?!\w)"
_MODEL = r"(?:\s+(?:загвар|zagvar)\w*)?"
_MAKE = re.compile(rf"(?<!\w){_SOFA}\s+(?:\w+\s+)?{_3D}{_MODEL}\s+(?:болго|bolgo|хий|hii|үүсгэ|uusge|vvsge)")
_FILE = re.compile(rf"(?:{_3D}\s*-?\s*(?:файл|file|fail)|(?<!\w)glb)\w*(?:\s*-\s*\w+)?\s+(?:\w+\s+)?(?:бэлэн|belen|бэлдсэн|beldsen|татсан|tatsan|татлаа|tatlaa|татчихлаа|tatchihlaa|оруул|oruul|холбо|holbo)")
_MINE = re.compile(rf"(?<!\w){_SOFA}\s+{_3D}{_MODEL}")
_TURN = re.compile(r"эргүүл|erguul|ergvvl|ergüül|урвуу|urvuu")
_DROP = re.compile(r"(?<!\w)(?:хас|has|болиул|boliul|устга|ustga)(?!\w*[тt]ай)")
HINT = "Рендерт яг энэ буйданг оруулах бол \"songoson buidang 3d bolgo\" гэж бичээрэй."


def request(c):
    """None | 'make' | 'file' | 'turn' | 'drop'."""
    if MD.TRIGGER.search(c):                                  # "3d sangaas buidan hai"
        return None
    if _MINE.search(c):
        if _TURN.search(c):
            return "turn"
        if _DROP.search(c):
            return "drop"
    return "make" if _MAKE.search(c) else "file" if _FILE.search(c) else None


def key(url):
    return "shop:" + hashlib.sha1(url.strip().encode()).hexdigest()[:12]


def folder(lib, url):
    return lib.root / "shop" / key(url)[5:]


# ---------- Барааны зураг ----------
def photos(page, url):
    """Барааны хуудасны үндсэн зургууд: og:image, дараа нь Product-ийн image."""
    out = []
    for tag in re.findall(r"<meta\b[^>]*>", page):
        a = {k.lower(): html.unescape(v) for k, _, v in re.findall(r"""([\w:-]+)\s*=\s*(["'])(.*?)\2""", tag, re.S)}
        if (a.get("property") or a.get("name")) in ("og:image", "og:image:secure_url", "twitter:image"):
            out.append(a.get("content") or "")
    for block in re.findall(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", page, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for d in data if isinstance(data, list) else [data]:
            if isinstance(d, dict) and d.get("@type") == "Product":
                im = d.get("image") or []
                out += [i.get("url") or "" if isinstance(i, dict) else str(i) for i in (im if isinstance(im, list) else [im])]
    full = [urllib.parse.urljoin(url, u) for u in out if u]
    return [u for u in dict.fromkeys(full) if CT._public(u)][:3]


def _get(url):
    """Зураг: өөр сайт руу шилжүүлбэл, хамгаалалтгүй хаяг бол CatalogError."""
    req = urllib.request.Request(url, headers={"User-Agent": CT.AGENT})
    with urllib.request.build_opener(CT._Redirect()).open(req, timeout=25) as r:
        return r.read(PHOTO + 1)


def _kind(b):
    return ".jpg" if b[:3] == b"\xff\xd8\xff" else ".png" if b[:8] == b"\x89PNG\r\n\x1a\n" else ".webp" if b[:4] == b"RIFF" and b[8:12] == b"WEBP" else ""


def photo(lib, shops, row, get=_get):
    """Барааны зургийг татаж хадгална: (файл эсвэл None, шалтгаан)."""
    url, d = row["url"], folder(lib, row["url"])
    old = sorted(d.glob("zurag.*")) if d.is_dir() else []
    if old:
        return old[0], ""
    if "#" in url:
        return None, "энэ барааны тусдаа хуудас алга"
    why = "хуудсанд нь барааны зураг олдсонгүй"
    try:
        for u in photos(shops.web.get(url), url):
            if not shops.web.allowed(u):
                why = "дэлгүүр зургаа автоматаар татуулдаггүй"
                continue
            body = get(u)
            if len(body) <= PHOTO and _kind(body):
                d.mkdir(parents=True, exist_ok=True)
                p = d / ("zurag" + _kind(body))
                lib._write(p, body)
                return p, ""
    except CT.CatalogError as e:
        why = str(e)
    except (OSError, ValueError) as e:
        why = f"зураг татагдсангүй ({type(e).__name__})"
    return None, why


# ---------- 3D файл ----------
def newest(d, since):
    """Downloads дахь since-ээс хойш татсан хамгийн шинэ .glb."""
    try:
        got = [(p.stat().st_mtime, p) for p in Path(d).iterdir() if p.suffix.lower() == ".glb" and p.is_file()]
    except OSError:
        return None
    got = [g for g in got if g[0] >= since]
    return max(got)[1] if got else None


def check(path):
    """Алдаа, эсвэл ''. Дутуу татагдсан glb-г рендерээс өмнө барина."""
    p = Path(path)
    if p.suffix.lower() not in TYPES:
        return "glb эсвэл blend файл хэрэгтэй"
    n = p.stat().st_size
    if n > MD.LIMIT:
        return f"файл хэт том байна ({n / 1e6:.0f} МБ, дээд тал нь {MD.LIMIT // 1048576} МБ)"
    if p.suffix.lower() == ".glb":
        with open(p, "rb") as f:
            head = f.read(12)
        if len(head) < 12 or head[:4] != b"glTF" or struct.unpack("<I", head[8:12])[0] > n:
            return "файл дутуу татагдсан эсвэл glb биш байна"
    return ""


def attach(lib, row, path):
    """3D файлыг бараанд холбоно. Буруу файл бол ValueError."""
    why = check(path)
    if why:
        raise ValueError(why)
    src, d = Path(path), folder(lib, row["url"])
    d.mkdir(parents=True, exist_ok=True)
    p = d / ("model" + src.suffix.lower())
    if src.resolve() != p.resolve():
        tmp = d / "model.part"
        shutil.copyfile(src, tmp)
        tmp.replace(p)
    for q in d.glob("model.*"):
        if q != p:
            q.unlink()
    with MD._lock:
        lib.data["models"][key(row["url"])] = {"file": p.relative_to(lib.root).as_posix(), "name": row["name"], "added": time.strftime("%Y-%m-%d"), "size": p.stat().st_size, "turn": 0}
        lib.data.pop("asked", None)
        lib.save()
    return p


def turn(lib, url):
    """Дараагийн тал руу: эхлээд урвуулна (ихэвчлэн ар, урд нь андуурагддаг), дараа нь хажуу талууд. Холбосон файл алга бол None."""
    m = lib.data["models"].get(key(url))
    if not m:
        return None
    m["turn"] = {0: 180, 180: 90, 90: 270}.get(m.get("turn", 0), 0)
    lib.save()
    return m["turn"]


def drop(lib, url):
    """Холбоосыг салгана; файл нь хавтсандаа үлдэнэ."""
    got = lib.data["models"].pop(key(url), None)
    if got:
        lib.save()
    return bool(got)


# ---------- Рендер ----------
def bought(plan):
    """Сценд өгөх нь: {'url', 'size': [урт, гүн, өндөр] м, мэдэгдэхгүй нь None} эсвэл None."""
    r = CT.clean(plan.get("products")).get("sofa")
    if not r or not r["url"]:
        return None
    n = [int(x) / 1000 for x in re.findall(r"\d+", r["size"])[:3]] if re.match(r"\d{3,4}x\d{3,4}", r["size"]) else []
    L, D, H = (n + [None] * 3)[:3]
    return {"url": r["url"], "size": [L, D, H if H and 0.4 <= H <= 1.4 else None]}


def models(lib, sc):
    """Сонгосон буйдангийн холбосон файл: {'sofa': [...]} эсвэл {}."""
    b = sc.get("bought_sofa")
    k = b and key(b["url"])
    p = lib.have(k) if k else None
    return {"sofa": [{"key": k, "file": str(p), "size": b["size"], "turn": lib.data["models"][k].get("turn", 0)}]} if p else {}
