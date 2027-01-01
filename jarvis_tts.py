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


# ---------- Тооны нөхцөл: 78-ийг → "далан наймыг", 9-өөр → "есөөр", 5-р → "тавдугаар" ----------
# Сүүлчийн үгийн тийн ялгалын хэлбэр (эгшиг зохицол, гээгдэх эгшиг, далд н-ийг харгалзсан)
#            acc          gen          dat        abl          ins          com          dir           ord
_CASES = {
    "тэг":    ("тэгийг",   "тэгийн",    "тэгт",    "тэгээс",    "тэгээр",    "тэгтэй",    "тэг рүү",    "тэгдүгээр"),
    "нэг":    ("нэгийг",   "нэгийн",    "нэгд",    "нэгээс",    "нэгээр",    "нэгтэй",    "нэг рүү",    "нэгдүгээр"),
    "хоёр":   ("хоёрыг",   "хоёрын",    "хоёрт",   "хоёроос",   "хоёроор",   "хоёртой",   "хоёр руу",   "хоёрдугаар"),
    "гурав":  ("гурвыг",   "гурвын",    "гуравт",  "гурваас",   "гурваар",   "гуравтай",  "гурав руу",  "гуравдугаар"),
    "дөрөв":  ("дөрвийг",  "дөрвийн",   "дөрөвт",  "дөрвөөс",   "дөрвөөр",   "дөрөвтэй",  "дөрөв рүү",  "дөрөвдүгээр"),
    "тав":    ("тавыг",    "тавын",     "тавд",    "таваас",    "таваар",    "тавтай",    "тав руу",    "тавдугаар"),
    "зургаа": ("зургааг",  "зургаагийн", "зургаад", "зургаагаас", "зургаагаар", "зургаатай", "зургаа руу", "зургаадугаар"),
    "долоо":  ("долоог",   "долоогийн", "долоод",  "долоогоос", "долоогоор", "долоотой",  "долоо руу",  "долоодугаар"),
    "найм":   ("наймыг",   "наймын",    "наймд",   "наймаас",   "наймаар",   "наймтай",   "найм руу",   "наймдугаар"),
    "ес":     ("есийг",    "есийн",     "есөд",    "есөөс",     "есөөр",     "естэй",     "ес рүү",     "есдүгээр"),
    "арав":   ("арвыг",    "арвын",     "аравт",   "арваас",    "арваар",    "аравтай",   "арав руу",   "аравдугаар"),
    "хорь":   ("хорийг",   "хорины",    "хорьд",   "хориос",    "хориор",    "хорьтой",   "хорь руу",   "хорьдугаар"),
    "гуч":    ("гучийг",   "гучны",     "гучид",   "гучаас",    "гучаар",    "гучтай",    "гуч руу",    "гучдугаар"),
    "дөч":    ("дөчийг",   "дөчний",    "дөчид",   "дөчөөс",    "дөчөөр",    "дөчтэй",    "дөч рүү",    "дөчдүгээр"),
    "тавь":   ("тавийг",   "тавины",    "тавьд",   "тавиас",    "тавиар",    "тавьтай",   "тавь руу",   "тавьдугаар"),
    "жар":    ("жарыг",    "жарны",     "жард",    "жараас",    "жараар",    "жартай",    "жар руу",    "жардугаар"),
    "дал":    ("далыг",    "далны",     "далд",    "далаас",    "далаар",    "далтай",    "дал руу",    "далдугаар"),
    "ная":    ("наяг",     "наяны",     "наяд",    "наяас",     "наяар",     "наятай",    "ная руу",    "наядугаар"),
    "ер":     ("ерийг",    "ерний",     "ерд",     "ерөөс",     "ерөөр",     "ертэй",     "ер рүү",     "ердүгээр"),
    "зуу":    ("зууг",     "зуугийн",   "зууд",    "зуугаас",   "зуугаар",   "зуутай",    "зуу руу",    "зуудугаар"),
    "мянга":  ("мянгыг",   "мянганы",   "мянгад",  "мянгаас",   "мянгаар",   "мянгатай",  "мянга руу",  "мянгадугаар"),
    "сая":    ("саяыг",    "саяын",     "саяд",    "саяас",     "саяар",     "саятай",    "сая руу",    "саядугаар"),
    "тэрбум": ("тэрбумыг", "тэрбумын",  "тэрбумд", "тэрбумаас", "тэрбумаар", "тэрбумтай", "тэрбум руу", "тэрбумдугаар"),
}
_CASE_INDEX = {"acc": 0, "gen": 1, "dat": 2, "abl": 3, "ins": 4, "com": 5, "dir": 6, "ord": 7}
_SUFFIX_CASE = [
    (r"дугаар|дүгээр|р", "ord"), (r"ийг|ыг|г", "acc"), (r"гийн|ийн|ын|ны|ний|н", "gen"),
    (r"аас|ээс|оос|өөс|иас|иос|нээс|наас|гаас|гээс|гоос|гөөс", "abl"), (r"аар|ээр|оор|өөр|иар|иор|гаар|гээр", "ins"),
    (r"тай|тэй|той", "com"), (r"руу|рүү", "dir"), (r"ад|эд|од|өд|ид|нд|д|т", "dat"),
]
_SUFFIX_RE = "|".join(f"(?:{p})" for p, _ in _SUFFIX_CASE)
_NUM_SUFFIX = re.compile(r"(?<![\w.,:/])([-−–](?=\d))?(\d{1,12})(?:[.,](\d{1,3}))?(?:\s*-\s*|\s+(?=руу|рүү))"
                         r"(" + _SUFFIX_RE + r")(?![а-яёөүА-ЯЁӨҮ\w])")


def inflect_number(words, case):
    """'далан найм' + acc → 'далан наймыг'."""
    parts = words.split(" ")
    last = parts[-1]
    forms = _CASES.get(last)
    if not forms:
        return words
    parts[-1] = forms[_CASE_INDEX[case]]
    return " ".join(parts)


def _suffix_case(sfx):
    for pattern, case in _SUFFIX_CASE:
        if re.fullmatch(pattern, sfx):
            return case
    return None


_OP_WORDS = {"×": "үржих", "*": "үржих", "x": "үржих", "х": "үржих", "÷": "хуваах", "/": "хуваах", ":": "хуваах",
             "+": "нэмэх", "−": "хасах", "–": "хасах", "-": "хасах"}
_MATH_EXPR = re.compile(r"(?<![\w.,/])(\d+(?:[.,]\d+)?)((?:\s*(?:×|\*|÷|/|:|\+|−|–|-|x|х)\s*\d+(?:[.,]\d+)?)+)"
                        r"(\s*=\s*(?:(\d+(?:[.,]\d+)?)|\?|_+|…|\.{3})?)?(?![\w])")


def _op_phrase(words, op):
    """Тооны үг + үйлдэл: 'дөрөв','үржих' → 'дөрвийг үржих нь'."""
    if op in ("үржих", "хуваах"):
        return inflect_number(words, "acc") + f" {op} нь"
    if op == "хасах":
        return inflect_number(words, "abl") + " хасах нь"
    return words + " дээр нэмэх нь"


def _math_ops(t):
    """'11 − 5 = ?' → 'арван нэг хасах тав хэд вэ', '78 × 9 = 702' → '... үржих есөн тэнцүү ...'.
    '=' байхгүй бол зөвхөн ×, ÷, +, − тэмдэгтэйг уншина (10-20 муж, 10x8 метр, 19:40 цагт хүрэхгүй)."""
    def num(n):
        if re.fullmatch(r"\d+", n):
            return mn_number(n)
        whole, frac = re.split(r"[.,]", n)
        return _say_number("", whole, frac, False)

    def fix(m):
        first, rest, eq, result = m.group(1), m.group(2), m.group(3), m.group(4)
        ops = re.findall(r"(×|\*|÷|/|:|\+|−|–|-|x|х)\s*(\d+(?:[.,]\d+)?)", rest)
        if not eq and any(op in ("-", "–", "x", "х", "/", ":") for op, _ in ops):
            return m.group(0)
        nums = [first] + [n for _op, n in ops]
        words = []
        for i, n in enumerate(nums):
            w = num(n)
            nxt = _OP_WORDS[ops[i][0]] if i < len(ops) else None
            if nxt:
                w = _op_phrase(w, nxt)  # дөрвийг үржих нь, хорийг хуваах нь, дөрвөөс хасах нь, дөрөв дээр нэмэх нь
            words.append(w)
        tail = ""
        if eq:
            tail = f" тэнцүү {num(result)}" if result else " тэнцүү хэд вэ"
        return " ".join(words) + tail
    return _MATH_EXPR.sub(fix, t)

def _num_words():
    out = {}
    for n in range(0, 1001):
        out.setdefault(mn_number(n), n)
    return out


_WORD2NUM = None


_OP_RX = None
_Q_RX = None


def fix_mult_wording(text):
    """Бичсэн текстэд үйлдлийг хэлэх хэлбэрт оруулна:
    "4 удаа 5", "дөрөв үржих тав" → "4-ийг үржих нь 5", "дөрвийг үржих нь тав";
    "хорь хуваах дөрөв" → "хорийг хуваах нь дөрөв"; "4 хасах 3" → "4-өөс хасах нь 3"; "дөрөв нэмэх гурав" →
    "дөрөв дээр нэмэх нь гурав"."""
    global _WORD2NUM, _OP_RX, _Q_RX
    if _WORD2NUM is None:
        _WORD2NUM = _num_words()
        vocab = sorted({w for k in _WORD2NUM for w in k.split()} |
                       {mn_number(n, True).split()[-1] for n in range(1, 1001)}, key=len, reverse=True)
        word = "(?:" + "|".join(map(re.escape, vocab)) + ")"
        _OP_RX = re.compile(r"(?i)(?<![\w-])(\d+|" + word + r"(?:\s+" + word + r")*)\s+(?:дээр\s+)?"
                            r"(удаа|үржих|хуваах|хасах|нэмэх)(?:\s+нь)?(?=\s+(?:\d|" + word + r"))")
        # "... хасах нь тав хэд вэ" → "... хасах нь тав тэнцүү хэд вэ"
        _Q_RX = re.compile(r"(?i)((?:үржих|хуваах|хасах|нэмэх)\s+нь\s+(?:\d+|" + word + r"(?:\s+" + word +
                           r")*))\s+(хэд)(?=\s|$|[?!.,])")

    def repl(m):
        tok, op = m.group(1), m.group(2).lower()
        op = "үржих" if op == "удаа" else op
        if tok.isdigit():
            if op == "нэмэх":
                return f"{tok} дээр нэмэх нь"
            form = inflect_number(mn_number(tok), "acc" if op in ("үржих", "хуваах") else "abl")
            if op == "хасах":
                sfx = form[-3:]
            else:
                sfx = "ийг" if form.endswith("ийг") else "ыг" if form.endswith("ыг") else "г"
            return f"{tok}-{sfx} {op} нь"
        low = tok.lower()
        if low not in _WORD2NUM and low.split()[-1] not in _CASES:
            return m.group(0)
        out = _op_phrase(low, op)
        return out[0].upper() + out[1:] if tok[0].isupper() else out
    return _Q_RX.sub(r"\1 тэнцүү \2", _OP_RX.sub(repl, text))


_FRACTION = {1: "аравны", 2: "зууны", 3: "мянганы"}
# Тоо + нэгж: 27.4°C → "хорин долоо аравны дөрвөн цельсийн градус" (нэгжийн өмнө тоо "дөрвөн" хэлбэртэй)
_UNITS = [
    (r"°\s?C|℃|º\s?C", "цельсийн градус"), (r"°\s?F|℉", "фаренгейтийн градус"), (r"°|º", "градус"),
    (r"km/h|км/ц(?:аг)?|км/h", "километр цаг"), (r"m/s|м/с(?:ек)?", "метр секунд"),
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
               "орно", "гарна", "буюу", "нь", "л", "ч", "биш", "хүрэхгүй", "хүртлээ", "үржих", "хуваах", "нэмэх", "хасах",
               "тэнцүү", "гэвэл", "бол"}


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
    t = text

    def case_repl(m):
        sign, whole, frac, sfx = m.groups()
        case = _suffix_case(sfx)
        words = _say_number(sign, whole, frac, False)
        if sfx in ("ны", "ний"):  # бутархай: 3-ны 1 → гуравны нэг, 4-ний 3 → дөрөвний гурав
            front = re.search(r"[аоуя]", words.split(" ")[-1]) is None
            return words + ("ний" if front else "ны")
        return inflect_number(words, case) if case else m.group(0)
    t = _NUM_SUFFIX.sub(case_repl, t)
    t = _PREFIX_MONEY.sub(lambda m: _say_number("", m.group(2), m.group(3), True) + " " + _unit_word(m.group(1)), t)
    t = _UNIT_RE.sub(lambda m: _say_number(m.group(1), m.group(2), m.group(3), True) + " " + _unit_word(m.group(4)), t)

    def repl(m):
        sign, whole, sep, frac = m.groups()
        if sep == "," and len(frac) == 3:
            return m.group(0).replace(",", "")  # 1,000 = мянганы тусгаарлагч
        nxt = re.match(r"\s+([а-яёөүА-ЯЁӨҮ]+)", t[m.end():])
        attributive = bool(nxt) and nxt.group(1).lower() not in _FINAL_NEXT
        return _say_number(sign, whole, frac, attributive)
    return _DECIMAL.sub(repl, t)

# Ганц үсгийг (жишээ нь «а» үсгээр эхэлдэг) хүүхэд сонсож амжихаар удаан, нэрээр нь уншина
LETTER_NAMES = {
    "а": "аа", "э": "ээ", "и": "ии", "о": "оо", "у": "уу", "ө": "өө", "ү": "үү", "е": "йэ", "ё": "йо", "ю": "йү",
    "я": "яа", "ы": "ы", "б": "бэ", "в": "вэ", "г": "гэ", "д": "дэ", "ж": "жэ", "з": "зэ", "й": "хагас и", "к": "ка",
    "л": "эл", "м": "эм", "н": "эн", "п": "пэ", "р": "эр", "с": "эс", "т": "тэ", "ф": "фэ", "х": "хэ", "ц": "цэ",
    "ч": "чэ", "ш": "шэ", "щ": "щэ", "ъ": "хатуугийн тэмдэг", "ь": "зөөлний тэмдэг",
}
_VOWEL_LONG = {"а": "ааа", "э": "эээ", "и": "иии", "о": "ооо", "у": "ууу", "ө": "өөө", "ү": "үүү"}
_LETTER = r"[а-яёөүА-ЯЁӨҮ]"
_QUOTED_LETTER = re.compile(r"[«\"“”„'‘’]\s*(" + _LETTER + r")\s*[»\"“”'‘’](?:-[а-яөү]+)?")
_BARE_LETTER = re.compile(r"(?<![\w-])(" + _LETTER + r")(?:-[а-яөү]+)?(?=\s+(?:үсэг|үсг|эгшиг|гийгүүлэгч))")

_SUFFIX_LETTER = re.compile(r"(?<![\w-])(" + _LETTER + r")-[а-яөү]+(?=\s+(?:эхэл|төгс|дуус))")


def _letter_name(ch):
    ch = ch.lower()
    return _VOWEL_LONG.get(ch) or LETTER_NAMES.get(ch, ch)


def speak_letters_mn(text):
    """«а» үсгээр -> ", ааа, үсгээр": ганц үсгийг сунгаж, богино зогсолттой уншина."""
    rep = lambda m: " ... " + _letter_name(m.group(1)) + ", "
    text = _QUOTED_LETTER.sub(rep, text)
    text = _BARE_LETTER.sub(rep, text)
    text = _SUFFIX_LETTER.sub(lambda m: " ... " + _letter_name(m.group(1)) + ", үсгээр", text)
    return re.sub(r",\s*,", ",", text)


def clean_for_speech(text, teacher=False):
    """Markdown, emoji болон багшийн горимд англи үгийн араас бичсэн кирилл дуудлагыг (хэлоу) хасна."""
    t = _math_ops(text)  # бодлогын тэмдгийг (−, +, ×, *, ÷, = ?) үргэлж монголоор (* тэмдэг арилахаас өмнө)
    t = re.sub(r"[*_`#>|]", " ", t)
    t = re.sub(r"https?://\S+", " ", t)
    if re.search(r"[а-яёөүА-ЯЁӨҮ]", t):
        t = speak_numbers_mn(speak_letters_mn(t))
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

    def speak(self, text, mn_voice="mn-MN-YesuiNeural", rate=0, teacher=False, engine="edge", pitch=0):
        """Блоклох функц: уншиж дуустал хүлээнэ."""
        text = clean_for_speech(text, teacher)
        if not text:
            return
        with self.lock:
            if engine == "edge" and self._has_edge():
                try:
                    self._speak_edge(text, mn_voice, rate, teacher, pitch)
                    return
                except Exception as e:
                    self.log(f"edge-tts error, fallback to Windows voice: {type(e).__name__}: {e}")
            self._speak_sapi(text, rate)

    def save(self, text, path, mn_voice="mn-MN-YesuiNeural"):
        """Нэг хоолойгоор mp3 файл болгоно (утас руу явуулах дуут хариу). Боломжгүй бол False."""
        text = clean_for_speech(text)
        if not text or not self._has_edge():
            return False
        import edge_tts
        voice = mn_voice if str(mn_voice or "").startswith("mn-MN-") else "mn-MN-YesuiNeural"
        asyncio.run(edge_tts.Communicate(text, voice).save(path))
        return True

    # ---------- Edge онлайн хоолой ----------
    def _speak_edge(self, text, mn_voice, rate, teacher, pitch=0):
        import edge_tts
        en_voice = EN_VOICES.get(mn_voice, "en-US-AvaNeural")
        files = []
        for lang, seg in split_languages(text, teacher):
            voice = mn_voice if lang == "mn" else en_voice
            r = rate - (15 if (teacher and lang == "en") else 0)  # багш англи үгийг удаан, тод хэлнэ
            self._n += 1
            path = os.path.join(tempfile.gettempdir(), f"jarvis_tts_{os.getpid()}_{self._n}.mp3")
            comm = edge_tts.Communicate(seg, voice, rate=f"{r:+d}%", pitch=f"{int(pitch):+d}Hz")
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
