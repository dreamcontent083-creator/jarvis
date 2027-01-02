"""JARVIS: Claude (Anthropic) AI. Зөвхөн хэрэглэгч Тохиргоонд түлхүүрээ оруулж, зөвшөөрсөн үед ажиллана.

Түлхүүргүй бол энэ модуль юу ч хийхгүй: JARVIS Gemini, NVIDIA-аараа хэвээр, сануулга ч гарахгүй. Ажил бүр нэг л AI-д очно: "draw" горимд Claude зөвхөн
план, интерьерийн санаа, рендерийн хяналтыг хийж, бусдыг Gemini; "all" горимд захиалагчийн хариу, зөвлөгөө, урт асуултыг ч Claude хийнэ.
Хариулахгүй, сарын хязгаар дуусвал тэр ажлыг Gemini үргэлжлүүлнэ. Файл, код, хүүхдийн яриа, хуулсан болон захиалагчийн зураг Claude руу явахгүй.
Төлбөртэй тул дуудлага бүрийн зардлыг data/claude_usage.json-д сараар нь тоолно. Түлхүүр лог, алдааны бичвэрт орохгүй.
"""
import base64
import importlib
import json
import os
import re
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path

HEALTH = [("draw", "Claude холболт, зардлын тооцоо", "@claude_ready", {})]
URL = "https://api.anthropic.com"
CONSOLE = "https://platform.claude.com/settings/keys"
PACKAGE = "anthropic>=2.25,<3"
# Загвар: (нэр, оролтын $, гаралтын $ сая токен тутамд). platform.claude.com/docs/en/about-claude/pricing, 2027-01-01
MODELS = {
    "claude-sonnet-5-6": ("Sonnet 5.6", 2.0, 10.0),
    "claude-opus-5-6": ("Opus 5.6", 4.0, 20.0),
    "claude-haiku-5-5": ("Haiku 5.5", 0.10, 0.50),
}
DEFAULT_MODEL = "claude-sonnet-5-6"
MONTH_USD = 5.0
MAX_TOKENS = 6000               # бодолт, хариулт хоёул үүнд багтана
TIMEOUT = 90
PLAN_TOKENS = 16000             # план нь урт JSON
IMAGE_TOKENS = 4784             # нэг зургийн дээд токен (platform.claude.com/docs/en/build-with-claude/vision)
SCOPES = {"draw": "Зөвхөн зураг: план, интерьерийн санаа, рендерийн хяналт", "all": "Зураг + захиалагчийн хариу, зөвлөгөө, урт асуулт"}
CONSENT = ("Claude (Anthropic компани) руу таны дизайны асуулт, түүний өмнөх яриа явна. \"Зураг + захиалагчийн хариу...\" гэж сонгосон бол зөвлөгөө, урт асуулт, пэйжийн захиалагчийн "
           "мессеж (утас, имэйлийг нь нууна, зургийг нь Gemini юу гэж тайлбарласан бичвэртэй), \"Пэйжийн тухай\" мэдээлэл ч явна. "
           "Anthropic үүнийг 30 хүртэл хоног хадгалж болно. Файл, код, хүүхдийн яриа, захиалагчийн зураг явахгүй. Төлбөртэй.")
DRAW_CONSENT = ("Claude (Anthropic компани) руу JARVIS-ийн гаргасан рендерийн зураг, планы өрөө, хэмжээ, таны зурах хүсэлт явна. Anthropic үүнийг 30 хүртэл хоног хадгалж болно. "
                "Хүсэлтдээ \"нууц\" гэж бичсэн ажил, таны хуулсан болон захиалагчийн зураг явахгүй. Төлбөртэй, сарын хязгаарт тооцогдоно.")


class Error(Exception):
    """reason: key, credit, limit, rate, busy, net, sdk, model, empty. Бичвэр нь хэрэглэгчид шууд харуулах монгол өгүүлбэр."""

    def __init__(self, reason, text):
        super().__init__(text)
        self.reason = reason


def model_of(name):
    return name if name in MODELS else DEFAULT_MODEL


def label(model):
    n, i, o = MODELS[model]
    return f"{n}  (1 сая токен: оролт ${i:g}, гаралт ${o:g})"


def by_label(text):
    return next((m for m in MODELS if label(m) == text), DEFAULT_MODEL)


def key_problem(key):
    """Түлхүүрийн хэлбэр буруу бол шалтгаан, зөв бол ''."""
    if key.startswith("sk-ant-admin"):
        return "Энэ нь удирдлагын (Admin) түлхүүр байна. Claude Console-ын API keys хэсгээс энгийн түлхүүр авна уу."
    if not re.fullmatch(r"sk-ant-[A-Za-z0-9_\-]{20,}", key):
        return "Claude түлхүүр sk-ant- гэж эхэлдэг. Бүтнээр нь хуулсан эсэхээ шалгана уу."
    return ""


# ---------- Аль асуултыг Claude-аас асуух ----------
_ASK = re.compile(r"(?is)^\s*(?:jarvis[,\s]+)?(?:claude|клауд|клод|клаудэ)(?:-?\s?(?:aas|ees|аас|ээс|оос))?\s+(?:asuu|асуу)\w*(?:\s*[:,\n]\s*|\s+)(\S.*)$")
_COST = re.compile(r"(?i)^\s*(?:claude|клауд|клод)\S*\s+(?:(?:ene|энэ)\s+(?:sar|сар)\S*\s+)?(?:zardal|зардал|tulbur|tolbor|төлбөр|хэрэглээ|hereglee)\S*(?:\s+\S+){0,3}\s*\??\s*$")
DEEP = ["дизайн", "dizain", "dizayn", "design", "интерьер", "interior", "санаа!", "sanaa!", "санал болго", "sanal bolgo", "зөвлө", "zuvlu", "zovlo", "zuwlu", "zowlo",
        "харьцуул", "haritsuul", "hartsuul", "давуу тал", "davuu tal", "сул тал", "sul tal", "стратеги", "strategi", "дүгнэ", "dugne"]


def request(said):
    """"claude zardal" → {"do": "cost"}; "claude-aas asuu: ..." → {"do": "ask", "text": ...}; биш бол None."""
    if _COST.match(said):
        return {"do": "cost"}
    m = _ASK.match(said)
    return {"do": "ask", "text": m.group(1).strip()} if m else None


DESIGN = ["дизайн", "dizain", "dizayn", "design", "интерьер", "interior"]


def scope_of(name):
    return name if name in SCOPES else "draw"


def hard(text, has, scope="all"):
    """Энгийн яриаг Gemini-д үлдээж, дизайн, зөвлөгөө, урт асуултыг л Claude-д өгнө. "draw" горимд зөвхөн дизайны асуултыг."""
    words = len(text.split())
    if scope == "draw":
        return words >= 4 and has(text.lower(), DESIGN)
    return words >= 25 or words >= 4 and has(text.lower(), DEEP)


# ---------- Зардал ----------
class Meter:
    """Сар бүрийн дуудлага, токен, доллар."""

    def __init__(self, folder):
        self.path, self.lock = Path(folder) / "claude_usage.json", threading.Lock()

    def _all(self):
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def month(self):
        d = self._all().get(f"{datetime.now():%Y-%m}")
        return {"calls": 0, "in": 0, "out": 0, "usd": 0.0, **(d if isinstance(d, dict) else {})}

    def add(self, model, tokens_in, tokens_out, usd=None):
        _, i, o = MODELS[model]
        usd = (tokens_in * i + tokens_out * o) / 1e6 if usd is None else usd
        with self.lock:
            d, m = self._all(), self.month()
            m = {"calls": m["calls"] + 1, "in": m["in"] + tokens_in, "out": m["out"] + tokens_out, "usd": round(m["usd"] + usd, 6)}
            d[f"{datetime.now():%Y-%m}"] = m
            tmp = self.path.with_name(self.path.name + ".tmp")
            tmp.write_text(json.dumps(d, indent=1), encoding="utf-8")
            os.replace(tmp, self.path)
        return usd

    def text(self, limit):
        m = self.month()
        each = f", нэг хариу дунджаар ${m['usd'] / m['calls']:.3f}" if m["calls"] else ""
        return f"Claude энэ сард: {m['calls']} хариу, ${m['usd']:.2f}{each}. Сарын хязгаар ${limit:g}."


def month_limit(value):
    try:
        v = float(str(value).replace(",", ".").replace("$", "").strip())
        return v if 0 <= v <= 1000 else MONTH_USD
    except ValueError:
        return MONTH_USD


# ---------- SDK ----------
_installing = threading.Lock()


def sdk():
    """anthropic сан, суугаагүй бол None."""
    try:
        return importlib.import_module("anthropic")
    except Exception:
        return None


def install():
    """Санг зөвхөн Claude ашиглах хүнд суулгана. Амжилттай бол ''; удаан тул ажлын thread-ээс дуудна."""
    with _installing:
        if sdk():
            return ""
        if getattr(sys, "frozen", False):
            return "Энэ EXE-д Claude-ийн сан ороогүй байна. build_exe.bat-аар дахин үүсгэнэ үү."
        if sys.version_info < (3, 10):
            return "Claude-д Python 3.10 ба түүнээс шинэ хувилбар хэрэгтэй (3.11, 3.12 тохиромжтой)."
        try:
            p = subprocess.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", PACKAGE], capture_output=True, timeout=600,
                               stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError):
            p = None
        if p is None or p.returncode:
            return "Claude-ийн санг суулгаж чадсангүй. Интернетээ шалгаад дахин оролдоно уу."
        importlib.invalidate_caches()
        return "" if sdk() else "Claude-ийн сан суулаа. JARVIS-ийг нэг удаа хаагаад нээнэ үү."


def _client(key, ssl_context=None, url=URL, timeout=TIMEOUT):
    A = sdk()
    if not A:
        raise Error("sdk", "Claude-ийн сан суугаагүй байна. Тохиргоонд \"Түлхүүр шалгах\" дарвал суулгана.")
    http = A.DefaultHttpxClient(verify=ssl_context) if ssl_context is not None else None
    # Дахин оролдохгүй: Gemini бэлэн байгаа тул шууд түүн рүү шилжинэ, давхар төлбөр гарахгүй
    return A, A.Anthropic(api_key=key, base_url=url, timeout=timeout, max_retries=0, http_client=http)


def _explain(A, e, model):
    """SDK-ийн алдааг Error болгоно. Алдааны эх бичвэрийг дамжуулахгүй."""
    if isinstance(e, (A.AuthenticationError, A.PermissionDeniedError)):
        return Error("key", "Claude түлхүүр буруу эсвэл хүчингүй болсон байна. Тохиргоонд шинээр оруулна уу.")
    if isinstance(e, A.NotFoundError):
        return Error("model", f"{MODELS[model][0]} загвар энэ түлхүүрт нээлттэй биш байна. Тохиргооноос өөр загвар сонгоно уу.")
    if isinstance(e, A.RateLimitError):
        return Error("rate", "Claude-ийн хүсэлтийн хязгаарт хүрлээ.")
    if isinstance(e, A.APIStatusError):
        low = str(e).lower()
        if "credit balance" in low or "billing" in low or e.status_code == 402:
            return Error("credit", "Claude Console дахь үлдэгдэл дууссан байна. Plans & Billing хэсэгт цэнэглэнэ үү.")
        return Error("busy", f"Claude одоогоор хариулахгүй байна (код {e.status_code}).")
    if isinstance(e, A.APIConnectionError):
        return Error("net", "Claude руу холбогдож чадсангүй. Интернетээ шалгана уу.")
    return Error("busy", f"Claude-ийн алдаа: {type(e).__name__}.")


def check(key, model, ssl_context=None, url=URL):
    """Түлхүүр ажиллаж байгаа эсэх. Бичвэр илгээхгүй, үнэгүй. Болохгүй бол Error."""
    bad = key_problem(key)
    if bad:
        raise Error("key", bad)
    A, client = _client(key, ssl_context, url, 20)
    with client:
        try:
            client.models.retrieve(model)
        except A.APIError as e:
            raise _explain(A, e, model) from None


def _size(content):
    """Кирилл бичвэрийг тэмдэгт тутамд нэг токен, зургийг дээд хэмжээгээр нь гэж өндрөөр тооцно."""
    return len(content) if isinstance(content, str) else sum(len(b["text"]) if b["type"] == "text" else IMAGE_TOKENS for b in content)


def worst(model, messages, tokens=MAX_TOKENS):
    """Нэг дуудлагын дээд зардал."""
    _, i, o = MODELS[model]
    return (sum(_size(m["content"]) for m in messages) * i + tokens * o) / 1e6


def picture(prompt, images):
    """Бичвэр, PNG зургуудтай нэг мессежийн агуулга."""
    return [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": base64.b64encode(b).decode()}} for b in images] + [{"type": "text", "text": prompt}]


def ask(key, model, messages, meter, limit, effort="medium", ssl_context=None, url=URL, tokens=MAX_TOKENS):
    """messages: system, user, assistant бичвэрүүд (user нь picture() байж болно). Хариуны бичвэр, эсвэл Error. Хязгаараас хэтрэх боломжтой бол дуудахгүй."""
    if meter.month()["usd"] + worst(model, messages, tokens) > limit:
        raise Error("limit", f"Claude-ийн сарын хязгаар (${limit:g}) дуусаж байна. Тохиргооноос нэмж болно.")
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    block = {"type": "text", "text": system or "Answer in Mongolian."}
    if len(system) > 8000:                          # урт заавар: 5 минутын дотор дахин асуувал уншилт нь хэд дахин хямд
        block["cache_control"] = {"type": "ephemeral"}
    talk = [{"role": m["role"], "content": m["content"]} for m in messages if m["role"] != "system" and (not isinstance(m["content"], str) or m["content"].strip())]
    while talk and talk[0]["role"] != "user":
        talk.pop(0)
    A, client = _client(key, ssl_context, url, TIMEOUT if tokens <= MAX_TOKENS else 3 * TIMEOUT)
    with client:
        try:
            r = client.messages.create(model=model, max_tokens=tokens, system=[block], messages=talk, output_config={"effort": effort})
        except A.APITimeoutError as e:
            if "Connect" not in type(e.__cause__).__name__:         # хүсэлт очсон бол хариу ирээгүй ч төлбөр гарсан байж болно
                meter.add(model, 0, 0, worst(model, messages, tokens))
            raise Error("net", "Claude хугацаандаа хариулсангүй.") from None
        except A.APIError as e:
            raise _explain(A, e, model) from None
    u, (_, i, o) = r.usage, MODELS[model]
    new, old = u.cache_creation_input_tokens or 0, u.cache_read_input_tokens or 0
    meter.add(model, u.input_tokens + new + old, u.output_tokens, ((u.input_tokens + 1.25 * new + 0.1 * old) * i + u.output_tokens * o) / 1e6)
    text = "".join(b.text for b in r.content if b.type == "text").strip()
    if not text or r.stop_reason in ("refusal", "max_tokens"):
        raise Error("empty", "Claude бүрэн хариу өгсөнгүй.")
    return text
