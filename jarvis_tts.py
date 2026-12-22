"""JARVIS-ийн дуу хоолой.

Windows-д монгол хоолой (SAPI) байдаггүй тул англи хоолой кирилл үсгийг огт уншдаггүй (чимээгүй болдог).
Тиймээс Microsoft Edge-ийн онлайн мэдрэлийн хоолой (edge-tts) ашиглана:
  mn-MN-YesuiNeural (эмэгтэй), mn-MN-BataaNeural (эрэгтэй), англи үгсэд en-US хоолой.
Монгол, англи холилдсон текстийг хэсэглэж, тус бүрийг өөрийн хэлний хоолойгоор уншина.
Интернетгүй эсвэл edge-tts байхгүй бол pyttsx3 (Windows хоолой) руу шилжиж, кириллийг латин болгож уншуулна.
"""
import asyncio
import os
import re
import tempfile
import threading
import time

MN_VOICES = {"Yesui (эмэгтэй)": "mn-MN-YesuiNeural", "Bataa (эрэгтэй)": "mn-MN-BataaNeural"}
EN_VOICES = {"mn-MN-YesuiNeural": "en-US-AvaNeural", "mn-MN-BataaNeural": "en-US-AndrewNeural"}

_CYR2LAT = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "ye", "ё": "yo", "ж": "j", "з": "z", "и": "i",
            "й": "i", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "ө": "u", "п": "p", "р": "r", "с": "s",
            "т": "t", "у": "u", "ү": "u", "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "",
            "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya"}

LATIN_RUN = re.compile(r"[A-Za-z][A-Za-z'’\-]*(?:[\s,!?.:;]+[A-Za-z][A-Za-z'’\-]*)*[.!?]?")

# ---------- Монгол тоо: 19.4 → "арван ес аравны дөрөв" ----------
_UNIT = ["тэг", "нэг", "хоёр", "гурав", "дөрөв", "тав", "зургаа", "долоо", "найм", "ес"]
_UNIT_A = ["", "нэгэн", "хоёр", "гурван", "дөрвөн", "таван", "зургаан", "долоон", "найман", "есөн"]
_TEN = ["", "арав", "хорь", "гуч", "дөч", "тавь", "жар", "дал", "ная", "ер"]
_TEN_A = ["", "арван", "хорин", "гучин", "дөчин", "тавин", "жаран", "далан", "наян", "ерэн"]
_SCALES = [(10 ** 9, "тэрбум", "тэрбум"), (10 ** 6, "сая", "сая"), (1000, "мянга", "мянган"), (100, "зуу", "зуун")]


def mn_number(n, attributive=False):
    """Бүхэл тоог монгол үгээр. attributive=True бол араас нь үг орох хэлбэр (гурван, арван, зуун)."""
    n = int(n)
    if n == 0:
        return _UNIT[0]
    words = []
    for value, final, attr in _SCALES:
        if n >= value:
            count, n = divmod(n, value)
            last = n == 0
            if count > 1 or value >= 10 ** 6:
                words.append(mn_number(count, attributive=True))
            words.append(attr if (not last or attributive) else final)
    if n >= 10:
        tens, n = divmod(n, 10)
        words.append(_TEN_A[tens] if (n or attributive) else _TEN[tens])
    if n:
        words.append(_UNIT_A[n] if attributive and n != 1 else _UNIT[n])
    return " ".join(words)


_FRACTION = {1: "аравны", 2: "зууны", 3: "мянганы"}
# Тоо + нэгж: 27.4°C → "хорин долоо аравны дөрвөн цельсийн градус" (нэгжийн өмнө тоо "дөрвөн" хэлбэртэй)
_UNITS = [
    (r"°\s?C|℃|º\s?C", "цельсийн градус"), (r"°\s?F|℉", "фаренгейтийн градус"), (r"°|º", "градус"),
    (r"km/h|км/ц(?:аг)?|км/h", "километр цагт"), (r"m/s|м/с(?:ек)?", "метр секундэд"),
    (r"мм\.?\s?м\.?у\.?б\.?|mmHg", "мөнгөн усны баганын миллиметр"), (r"hPa|гПа", "гектопаскаль"),
    (r"%", "хувь"), (r"mm|мм", "миллиметр"), (r"cm|см", "сантиметр"), (r"km|км", "километр"),
    (r"kg|кг", "килограмм"), (r"ml|мл", "миллилитр"), (r"гр|g", "грамм"), (r"м|m", "метр"),
    (r"₮|төг\.?", "төгрөг"), (r"\$|USD", "доллар"), (r"€|EUR", "евро"),
]
_UNIT_RE = re.compile(r"(?<![\w.,:/])([-−–]|минус\s|хасах\s|\+)?(\d{1,12})(?:[.,](\d{1,3}))?\s?(" +
                      "|".join(f"(?:{u})" for u, _ in _UNITS) + r")(?![\wа-яёөү])", re.I)
_PREFIX_MONEY = re.compile(r"(?<![\w])([$€₮])\s?(\d{1,12})(?:[.,](\d{1,2}))?(?![\w.,]*\d)")
# 19.4 / 19,45 / -3.5 гэх мэт. Хувилбар (v12.2, 1.2.3), огноо (2026.12.22), IP, цаг (19:40)-д хүрэхгүй.
_DECIMAL = re.compile(r"(?<![\w.,:/\-])(-?)(\d{1,12})([.,])(\d{1,3})(?![\w.,:/]*\d)(?![\w])")
# Тооны араас эдгээр үг орвол эцсийн хэлбэр (дөрөв байна), бусад нэр үгийн өмнө холбох хэлбэр (дөрвөн оноо)
_FINAL_NEXT = {"байна", "байв", "байсан", "байгаа", "болно", "болсон", "болох", "болж", "болов", "юм", "вэ", "бэ", "гэж",
               "гэсэн", "гэдэг", "ба", "болон", "хүртэл", "хүрсэн", "хүрнэ", "орчим", "гаруй", "шахам", "дээр", "доор",
               "орно", "гарна", "буюу", "нь", "л", "ч", "биш", "хүрэхгүй", "хүртлээ"}


def _unit_word(sym):
    for pattern, word in _UNITS:
        if re.fullmatch(pattern, sym, re.I):
            return word
    return sym


def _say_number(sign, whole, frac, attributive):
    neg = "хасах " if sign and sign.strip() in ("-", "−", "–", "минус", "хасах") else ""
    if frac is not None and int(frac) != 0:
        words = mn_number(whole) + " " + _FRACTION[len(frac)] + " " + mn_number(int(frac), attributive)
    else:
        words = mn_number(whole, attributive)  # 27.0 → хорин долоон
    return neg + words


def speak_numbers_mn(text):
    """Тоо, нэгжийг монголоор уншигдах үг болгоно (зөвхөн дуунд)."""
    t = _PREFIX_MONEY.sub(lambda m: _say_number("", m.group(2), m.group(3), True) + " " + _unit_word(m.group(1)), text)
    t = _UNIT_RE.sub(lambda m: _say_number(m.group(1), m.group(2), m.group(3), True) + " " + _unit_word(m.group(4)), t)

    def repl(m):
        sign, whole, sep, frac = m.groups()
        if sep == "," and len(frac) == 3:
            return m.group(0).replace(",", "")  # 1,000 = мянганы тусгаарлагч
        nxt = re.match(r"\s+([а-яёөүА-ЯЁӨҮ]+)", t[m.end():])
        attributive = bool(nxt) and nxt.group(1).lower() not in _FINAL_NEXT
        return _say_number(sign, whole, frac, attributive)
    return _DECIMAL.sub(repl, t)

def clean_for_speech(text, teacher=False):
    """Markdown, emoji болон багшийн горимд англи үгийн араас бичсэн кирилл дуудлагыг (хэлоу) хасна."""
    t = re.sub(r"[*_`#>|]", " ", text)
    t = re.sub(r"https?://\S+", " ", t)
    if re.search(r"[а-яёөүА-ЯЁӨҮ]", t):
        t = speak_numbers_mn(t)
    if teacher:
        t = re.sub(r"([A-Za-z][A-Za-z'’\- ]*)\s*\(([^()A-Za-z]*[а-яёөүА-ЯЁӨҮ][^()A-Za-z]*)\)", r"\1", t)
    t = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def split_languages(text, teacher=False):
    """[('mn', '...'), ('en', 'Hello'), ...] — кирилл болон латин хэсгүүдийг ялгана."""
    parts, pos = [], 0
    has_cyr = bool(re.search(r"[а-яёөүА-ЯЁӨҮ]", text))
    if not has_cyr:
        return [("en", text)] if text.strip() else []
    for m in LATIN_RUN.finditer(text):
        word_count = len(re.findall(r"[A-Za-z]+", m.group(0)))
        # Монгол өгүүлбэр доторх ганц нэр (JARVIS, Word, Excel) монгол хоолойгоор уншигдвал ч болно,
        # харин англи үг/өгүүлбэрийг англи хоолойгоор уншина
        if word_count == 0 or (not teacher and word_count <= 2):
            continue
        before = text[pos:m.start()]
        if before.strip(" ,-–—:;"):
            parts.append(("mn", before))
        parts.append(("en", m.group(0)))
        pos = m.end()
    rest = text[pos:]
    if rest.strip(" ,-–—:;"):
        parts.append(("mn", rest))
    # Хоосон/зөвхөн тэмдэгт хэсгүүдийг хасаж, дараалсан ижил хэлийг нэгтгэнэ
    merged = []
    for lang, seg in parts:
        seg = seg.strip(" -–—")
        if not re.search(r"\w", seg):
            continue
        if merged and merged[-1][0] == lang:
            merged[-1] = (lang, merged[-1][1] + " " + seg)
        else:
            merged.append((lang, seg))
    return merged


def to_latin(text):
    return "".join(_CYR2LAT.get(ch.lower(), ch) for ch in text)


class Speaker:
    def __init__(self, log=print):
        self.log = log
        self.lock = threading.Lock()
        self.edge_ok = None
        self._n = 0

    def _has_edge(self):
        if self.edge_ok is None:
            try:
                import edge_tts  # noqa: F401
                self.edge_ok = True
            except ImportError:
                self.edge_ok = False
        return self.edge_ok

    def speak(self, text, mn_voice="mn-MN-YesuiNeural", rate=0, teacher=False, engine="edge"):
        """Блоклох функц: уншиж дуустал хүлээнэ."""
        text = clean_for_speech(text, teacher)
        if not text:
            return
        with self.lock:
            if engine == "edge" and self._has_edge():
                try:
                    self._speak_edge(text, mn_voice, rate, teacher)
                    return
                except Exception as e:
                    self.log(f"edge-tts error, fallback to Windows voice: {type(e).__name__}: {e}")
            self._speak_sapi(text, rate)

    # ---------- Edge онлайн хоолой ----------
    def _speak_edge(self, text, mn_voice, rate, teacher):
        import edge_tts
        en_voice = EN_VOICES.get(mn_voice, "en-US-AvaNeural")
        files = []
        for lang, seg in split_languages(text, teacher):
            voice = mn_voice if lang == "mn" else en_voice
            r = rate - (15 if (teacher and lang == "en") else 0)  # багш англи үгийг удаан, тод хэлнэ
            self._n += 1
            path = os.path.join(tempfile.gettempdir(), f"jarvis_tts_{os.getpid()}_{self._n}.mp3")
            comm = edge_tts.Communicate(seg, voice, rate=f"{r:+d}%")
            asyncio.run(comm.save(path))
            files.append(path)
        for path in files:
            try:
                play_mp3(path)
            finally:
                try:
                    os.remove(path)
                except OSError:
                    pass

    # ---------- Windows SAPI (нөөц) ----------
    def _speak_sapi(self, text, rate):
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty("rate", 165 + int(rate * 1.6))
        mn_voice = None
        for v in engine.getProperty("voices"):
            if "mongol" in (v.name or "").lower() or "mn" in str(getattr(v, "languages", "")).lower():
                mn_voice = v.id
        if mn_voice:
            engine.setProperty("voice", mn_voice)
        else:
            text = to_latin(text)  # англи хоолой кириллийг уншдаггүй тул латин болгоно
        engine.say(text)
        engine.runAndWait()
        engine.stop()


def play_mp3(path):
    """Windows-ийн winmm (MCI) ашиглан mp3 тоглуулна — нэмэлт сан шаардахгүй."""
    if os.name != "nt":
        time.sleep(0.1)
        return
    import ctypes
    mci = ctypes.windll.winmm.mciSendStringW
    alias = f"jarvis{int(time.time() * 1000) % 100000}"
    if mci(f'open "{path}" type mpegvideo alias {alias}', None, 0, None) != 0:
        raise RuntimeError("MCI open failed")
    try:
        mci(f"play {alias} wait", None, 0, None)
    finally:
        mci(f"close {alias}", None, 0, None)
