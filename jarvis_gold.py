"""Алтны ханш (суурь чадвар). Түлхүүргүй, шалгагдсан хоёр эх сурвалж:
  1) xaus.com/api/v1/spot  – дэлхийн спот ханш ($/унц) ба төгрөг/грамм (xaus.com-ийн валютын ханшаар)
  2) api.gold-api.com/price/XAU – нөөц эх сурвалж ($/унц)
Татаж чадаагүй бол тоо зохиохгүй: None буцаана."""
import json
import urllib.request
from datetime import datetime, timezone

SOURCES = (
    ("xaus.com", "https://xaus.com/api/v1/spot?currency=MNT&unit=gram&compact=1"),
    ("gold-api.com", "https://api.gold-api.com/price/XAU"),
)
TRIGGERS = ["алтны ханш", "алтны үнэ", "алт ханш", "алтны зах зээл", "altnii hansh", "altnii une", "altni hansh",
            "altnii han", "alt hansh", "altnii zah zeel", "gold price", "gold rate", "xau"]
GOLD_WORDS = ("gold", "алт", "alt", "xau")


def _get(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent": "JARVIS-desktop", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _when(iso):
    try:
        t = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        return t.astimezone()  # компьютерийн цагийн бүсээр
    except (ValueError, TypeError):
        return None


def parse_xaus(d):
    state = d.get("data_state") or {}
    if state.get("status") == "unavailable" or not d.get("spot_usd_oz"):
        raise ValueError("xaus.com: data unavailable")
    xau = d.get("xau") or {}
    mnt = xau.get("price") if xau.get("currency") == "MNT" and xau.get("unit") == "gram" else None
    return {"usd_oz": float(d["spot_usd_oz"]), "mnt_g": float(mnt) if mnt else None,
            "when": _when(d.get("price_as_of") or state.get("as_of") or d.get("updated_at")),
            "stale": bool(d.get("stale")) or state.get("status") == "stale", "source": "xaus.com"}


def parse_goldapi(d):
    if d.get("symbol") != "XAU" or d.get("currency", "USD") != "USD" or not d.get("price"):
        raise ValueError("gold-api.com: unexpected answer")
    return {"usd_oz": float(d["price"]), "mnt_g": None, "when": _when(d.get("updatedAt")), "stale": False,
            "source": "gold-api.com"}


def fetch(log=print):
    """{"usd_oz", "mnt_g" (эсвэл None), "when", "stale", "source"} эсвэл бүх эх сурвалж амжилтгүй бол None."""
    for (name, url), parse in zip(SOURCES, (parse_xaus, parse_goldapi)):
        try:
            q = parse(_get(url))
            if 100 < q["usd_oz"] < 100000:
                return q
            log(f"gold: {name} price out of range: {q['usd_oz']}")
        except Exception as e:
            log(f"gold: {name} failed: {e}")
    return None


def _n(x):
    return str(round(x))  # тусгаарлагчгүй: дуу хоолой бүтэн тоо болгож уншина


def describe(q):
    """Монгол хариу (кирилл)."""
    if not q:
        return ("Уучлаарай, алтны ханшийг одоо татаж чадсангүй (интернэт эсвэл эх сурвалж ажиллахгүй байна). "
                "Тоо таамаглаж хэлэхгүй. \"altnii hansh google-ees hai\" гэвэл хайлт нээнэ.")
    parts = [f"Алтны дэлхийн зах зээлийн ханш нэг унц нь {_n(q['usd_oz'])} ам.доллар"]
    if q.get("mnt_g"):
        parts.append(f"нэг грамм нь ойролцоогоор {_n(q['mnt_g'])} төгрөг")
    text = ", ".join(parts) + "."
    when = q.get("when")
    if when:
        text += f" {when:%m}-р сарын {when.day}-ны {when:%H:%M} цагийн байдлаар, эх сурвалж {q['source']}."
    else:
        text += f" Эх сурвалж {q['source']}."
    if q.get("stale"):
        text += " Анхаар: эх сурвалж хамгийн сүүлийн шинэчлэлтээ өгөөгүй тул бага зэрэг хоцорсон байж болно."
    if q.get("mnt_g"):
        text += " Төгрөгийн дүн нь валютын ханшаар хөрвүүлсэн тул банкны худалдан авах үнээс зөрнө."
    return text


def is_gold_skill(meta):
    """Сурсан чадвар алтны ханштай холбоотой юу (суурь чадвар орлоно; сурсныг устгахгүй)."""
    text = " ".join(str(meta.get(k, "")) for k in ("name", "title", "description")).lower()
    text += " " + " ".join(str(t).lower() for t in meta.get("triggers", []))
    return any(w in text for w in GOLD_WORDS) and any(
        w in text for w in ("price", "ханш", "hansh", "үнэ", "une", "market", "зах зээл", "trad", "analy"))
