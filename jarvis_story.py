"""Үлгэр, өгүүллэг, шүлгийг интернетээс хайж олоод ЭХ ТЕКСТИЙГ НЬ ҮГ ӨӨРЧЛӨХГҮЙ авна.
AI ашиглахгүй: хайлт (DuckDuckGo, Bing) → хуудас татах → үндсэн текстийг нь таслан авах → хүүхдэд тохирох эсэх шалгах.
Буцаах: {"title", "text", "url", "site"} эсвэл None."""
import html
import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

STORY_WORDS = ["үлгэр", "ulger", "ülger", "өгүүллэг", "uguulleg", "oguulleg", "ugulleg", "шүлэг", "shuleg", "sulag",
               "домог", "domog"]
READ_WORDS = ["унш", "unsh", "ярь", "yari", "yarij", "ярьж", "ярьж өг", "хэлж өг", "helj", "уншиж", "unshij", "сонсго",
              "sonsgo", "хай", "hai!", "haij", "ол!", "ol!", "олоод", "olood"]
CONTINUE_WORDS = ["үргэлжлүүл", "urgeljluul", "цааш нь", "tsaash n", "tsaashn", "tsaash ni", "цаашаа", "tsaashaa",
                  "дараагийнх", "daraagiinh"]

# Хүүхдэд тохирохгүй хуудсыг алгасна
UNSAFE = re.compile(r"секс|sex|porn|порно|18\+|xxx|казино|casino|бооцоо|эротик|erotic|нүцгэн|хүчирх|мансууруулах|"
                    r"amphetamine|наркотик|dating|болзоо", re.I)
SKIP_HOSTS = ("youtube.", "facebook.", "instagram.", "tiktok.", "twitter.", "x.com", "pinterest.", "vk.com",
              "duckduckgo.", "bing.", "google.", "wikipedia.org/wiki/Special", "shop", "amazon.")
# Хуудасны цэс, зар, сэтгэгдлийн түгээмэл мөрүүд
JUNK_LINE = re.compile(r"^(нүүр|home|бүртгүүлэх|нэвтрэх|login|share|хуваалцах|сэтгэгдэл|comments?|зар|advert|"
                       r"холбоо барих|contact|copyright|©|бүх эрх|all rights|цааш унших|read more|"
                       r"өмнөх|дараах|previous|next|tags?|шошго|ангилал|category)\b", re.I)

CYR = re.compile(r"[а-яёөүА-ЯЁӨҮ]")


def _get(url, timeout=15, context=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "mn,en;q=0.7"})
    with urllib.request.urlopen(req, timeout=timeout, context=context) as r:
        raw = r.read(2_000_000)
        charset = r.headers.get_content_charset() or "utf-8"
    try:
        return raw.decode(charset, "replace")
    except LookupError:
        return raw.decode("utf-8", "replace")


def search(query, context=None, limit=8):
    """Хайлтын үр дүнгийн URL-ууд (DuckDuckGo, эс бөгөөс Bing)."""
    urls = []
    try:
        page = _get("https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query), context=context)
        for m in re.finditer(r'class="result__a"[^>]*href="([^"]+)"', page):
            href = html.unescape(m.group(1))
            q = urllib.parse.urlparse(href)
            if "uddg=" in (q.query or ""):
                href = urllib.parse.parse_qs(q.query).get("uddg", [href])[0]
            if href.startswith("//"):
                href = "https:" + href
            urls.append(href)
    except Exception:
        pass
    if not urls:
        try:
            page = _get("https://www.bing.com/search?setlang=mn&q=" + urllib.parse.quote(query), context=context)
            for m in re.finditer(r'<li class="b_algo".*?<a[^>]+href="(https?://[^"]+)"', page, re.S):
                urls.append(html.unescape(m.group(1)))
        except Exception:
            pass
    out = []
    for u in urls:
        if u.startswith("http") and not any(s in u.lower() for s in SKIP_HOSTS) and u not in out:
            out.append(u)
    return out[:limit]


class _Text(HTMLParser):
    """Хуудсыг догол мөр (block) бүрээр нь текст болгоно. script, цэс, хөл зэргийг алгасна."""
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "td", "tr", "article", "section", "blockquote", "pre"}
    SKIP = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "button", "select", "svg",
            "iframe", "template"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.cur, self.skip, self.title, self.in_title, self.h1 = [], [], 0, "", False, ""
        self.in_h1 = False

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag == "title":
            self.in_title = True
        if tag in self.BLOCK:
            self._flush()
        if tag == "h1":
            self.in_h1 = True

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        elif tag == "title":
            self.in_title = False
        if tag in self.BLOCK:
            self._flush()
        if tag == "h1":
            self.in_h1 = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data
            return
        if self.skip:
            return
        if self.in_h1:
            self.h1 += data
        self.cur.append(data)

    def _flush(self):
        t = re.sub(r"[ \t\r\n\u00a0]+", " ", "".join(self.cur)).strip()
        if t:
            self.blocks.append(t)
        self.cur = []


def _is_story_line(t):
    if JUNK_LINE.match(t) or len(t) < 2:
        return False
    letters = re.findall(r"[^\W\d_]", t)
    return bool(letters) and len(CYR.findall(t)) / len(letters) > 0.6


def main_text(page):
    """Хуудасны хамгийн урт, тасралтгүй кирилл догол мөрүүдийн бүлгийг ЯГ байгаагаар нь буцаана."""
    p = _Text()
    try:
        p.feed(page)
        p.close()
    except Exception:
        pass
    p._flush()
    best, cur = [], []
    for b in p.blocks:
        if _is_story_line(b) and (len(b) >= 25 or (cur and len(b) >= 2)):
            cur.append(b)
            continue
        if sum(map(len, cur)) > sum(map(len, best)):
            best = cur
        cur = []
    if sum(map(len, cur)) > sum(map(len, best)):
        best = cur
    # давхардсан мөрийг хасна (зарим сайт гарчгийг хоёр бичдэг)
    seen, out = set(), []
    for b in best:
        if b not in seen:
            seen.add(b)
            out.append(b)
    return (p.h1.strip() or p.title.strip()), "\n\n".join(out)


def _stems(text):
    return [w[:4].lower() for w in re.findall(r"[а-яёөүА-ЯЁӨҮ]{3,}", text)]


def matches_title(title_words, page_title, text):
    """Нэрлэсэн үлгэрийн гол үгсийн талаас дээш нь хуудасны гарчиг эсвэл текстийн эхэнд байх ёстой."""
    if not title_words:
        return True
    hay = (page_title + " " + text[:2500]).lower()
    hits = sum(1 for w in title_words if w in hay)
    need = len(title_words) if len(title_words) <= 2 else (len(title_words) + 1) // 2
    return hits >= need


def find_story(title_cyr, kind="үлгэр", context=None, min_len=350, max_len=20000, log=None):
    generic = {"үлг", "үлгэ", "өгүү", "шүлэ", "хүүх", "монг", "ярьж", "унши"}
    words = [w for w in dict.fromkeys(_stems(title_cyr)) if w not in generic]
    query = f"{title_cyr} {kind}".strip()
    for url in search(query, context=context):
        try:
            page = _get(url, context=context)
        except Exception as e:
            if log:
                log(f"story fetch {url}: {e!r}")
            continue
        page_title, text = main_text(page)
        if len(text) < min_len or len(text) > max_len:
            if log:
                log(f"story skip {url}: len {len(text)}")
            continue
        if UNSAFE.search(text) or UNSAFE.search(page_title):
            if log:
                log(f"story unsafe {url}")
            continue
        if not matches_title(words, page_title, text):
            if log:
                log(f"story title mismatch {url}: {page_title[:60]}")
            continue
        site = urllib.parse.urlparse(url).netloc.replace("www.", "")
        return {"title": page_title, "text": text, "url": url, "site": site}
    return None


def chunks(text, size=1800):
    """Урт текстийг догол мөрийн зааг дээр хэсэглэнэ (үгийг өөрчлөхгүй)."""
    parts, cur = [], ""
    for para in text.split("\n\n"):
        if cur and len(cur) + len(para) > size:
            parts.append(cur)
            cur = para
        else:
            cur = (cur + "\n\n" + para) if cur else para
    if cur:
        parts.append(cur)
    return parts


def title_from_command(text):
    """Командаас үлгэрийн нэрийг ялгана: "kiti, galuu nuur ulger unshij og" → "galuu nuur"."""
    t = re.sub(r"(?i)\b(kiti|кити|jarvis|жарвис|надад|nadad|nadaa|чи|chi|нэг|neg|над|nad|bi|би|ner|нэр)\b", " ", text)
    t = re.sub(r"(?i)\b(үлгэр\w*|ulger\w*|ülger\w*|өгүүллэг\w*|uguulleg\w*|oguulleg\w*|ugulleg\w*|шүлэг\w*|shuleg\w*|"
               r"шүлг\w*|shulg\w*|домог\w*|domog\w*|унш\w*|unsh\w*|ярь\w*|yari\w*|yarij\w*|хэлж\w*|helj\w*|"
               r"өг|өгөөч|өгнө|өгөөрэй|og|ogooch|ogno|ugnu|ugooch|сонсго\w*|sonsgo\w*|хай|хайж|хайгаад|хайгаач|hai|"
               r"haij|haigaad|haigaach|ол|олж|олоод|ol|olj|olood|интернэт\w*|internet\w*|"
               r"интернет\w*|internetees|гэдэг|gdg|gedeg|гэх|geh|uu|үү|юм|yum|уу|ээ|ее|ш дээ|sh dee|daa|даа|zaa|за|please)\b", " ", t)
    return re.sub(r"[\s,.!?:;\-]+", " ", t).strip()
