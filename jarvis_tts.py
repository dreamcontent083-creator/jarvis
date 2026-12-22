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


def clean_for_speech(text, teacher=False):
    """Markdown, emoji болон багшийн горимд англи үгийн араас бичсэн кирилл дуудлагыг (хэлоу) хасна."""
    t = re.sub(r"[*_`#>|]", " ", text)
    t = re.sub(r"https?://\S+", " ", t)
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
