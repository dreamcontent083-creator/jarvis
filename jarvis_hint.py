"""JARVIS: үсэг андуурсан командыг таних, чаддаг зүйлээ "чадахгүй" гэж хэлэхээс сэргийлэх.

spell: "delgest har", "pinterst har" → зөв бичлэг. Зөвхөн эдгээр хоёр үгийг засна: файл, өрөөний нэрийг хэзээ ч өөрчлөхгүй.
near:  чат руу унасан богино команд мэдэгдэж буй командтай үсгийн зөрүүтэй төстэй бол тэр командыг санал болгоно.
known: AI татгалзсан хариу өгсөн ч JARVIS-т тийм команд байвал түүнийг олно.
"""
import re

_FOLD = str.maketrans({"ө": "о", "ү": "у", "ё": "е", "ö": "o", "ü": "u"})
# үг: (таньдаг хэлбэр, заавал байх үсэг). "delgees" (ханын дэлгээс), "delgerengui" нь дэлгэц биш тул t, ц шаардана
WORDS = {"delgets": (("delgets", "delgec", "delgetz"), "t"), "дэлгэц": (("дэлгэц",), "ц"), "pinterest": (("pinterest",), "p"), "пинтерест": (("пинтерест",), "п")}
SUFFIX = re.compile(r"(?:iig|ийг|ees|ээс|es|iin|ийн|een|ээн|en|эн|end|энд|nd|deer|дээр|t|т|d|д|e|э)\w{0,4}")


def distance(a, b):
    """Үсэг дутуу, илүү, буруу, хоёр зэрэгцээ үсэг солигдсоныг тус бүр 1 алдаа гэж тооцно."""
    prev2, prev = None, list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            v = min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                v = min(v, prev2[j - 2] + 1)
            cur.append(v)
        prev2, prev = prev, cur
    return prev[-1]


def spell(text):
    """Буруу бичсэн "delgets", "pinterest"-ийг засна, залгавар нь хэвээр ("delgestiig" → "delgetsiig")."""
    def fix(m):
        w = m.group(0)
        low = w.lower()
        if any(low.startswith(f) for forms, _ in WORDS.values() for f in forms):
            return w
        for right, (_, must) in WORDS.items():
            for n in (len(right), len(right) - 1, len(right) + 1):
                if 5 <= n <= len(low) and low[0] == right[0] and must in low[:n] and distance(low[:n], right) <= (2 if len(right) > 7 else 1) \
                        and (n == len(low) or SUFFIX.fullmatch(low[n:])):
                    return right + low[n:]
        return w
    return re.sub(r"\w{5,}", fix, text)


def _tokens(s):
    return re.findall(r"\w+", s.lower().translate(_FOLD))


def _close(a, b):
    return a == b or len(a) > 3 and a[0] == b[0] and distance(a, b) <= (1 if len(a) < 8 else 2)


def examples(prompt):
    """Чадварын жагсаалтаас ('...' хашилттай) бодит командын жишээнүүд."""
    found = re.findall(r"(?<!\w)'([^'\n]{5,60})'(?!\w)", prompt)
    return list(dict.fromkeys(e.strip() for e in found if "..." not in e and 2 <= len(_tokens(e)) <= 6))


def near(command, known):
    """Үсгийн зөрүүтэй ижил команд, эсвэл None. Яг таарсан бол None (аль хэдийн таниагүй гэсэн үг тул дахин санал болгохгүй)."""
    t = _tokens(command)
    if not 2 <= len(t) <= 6 or command.rstrip().endswith("?"):
        return None
    for e in known:
        k = _tokens(e)
        if len(k) == len(t) and t != k and all(_close(a, b) for a, b in zip(t, k)):
            return e
    return None


def closest(command, known):
    """Татгалзсан хариуны дараа: гол үг нь таарах командын жишээ, эсвэл None."""
    t = [w for w in _tokens(command) if len(w) > 4]
    best = max(known, key=lambda e: sum(any(_close(a, b) for b in _tokens(e)) for a in t), default=None)
    hits = sum(any(_close(a, b) for b in _tokens(best)) for a in t) if best else 0
    return best if hits >= 2 or hits == 1 and len(_tokens(command)) <= 3 else None
