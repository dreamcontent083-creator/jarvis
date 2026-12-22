"""Хэрэглэгчийн заасан хэллэгийн засварууд ("алтын биш алтны гэж хэлдэг").
Засварыг data/corrections.json-д хадгалж, %APPDATA%\\JARVIS-д нөөцөлнө. JARVIS-ийн бичсэн хариу болон уншдаг
дуунд бүтэн үгээр нь сольж хэрэглэнэ, мөн AI-д "ингэж хэл" гэж дамжуулна.
"""
import json
import os
import re
from pathlib import Path

DEFAULTS = {"алтын": "алтны"}

_W = r"[\w\-]+(?:\s+[\w\-]+){0,3}?"  # 1-4 үг (аль болох цөөн)
_Q = r"[\"'«»“”„]?"
_SAY = (r"(?:гэж|gej|gj)\s+(?:хэлдэг|хэлнэ|хэлэх|хэлээрэй|бичдэг|бичнэ|бичээрэй|гэдэг|гэнэ|уншина|уншдаг|heldeg|helne|"
        r"heleerei|helne|bichdeg|bichne|gedeg|gene|unshina|unshdag|hel)")
_WRONG = r"(?:буруу|биш|bish|buruu)"
PATTERNS = [
    # "алтын үнэ гэж байна энэ буруу алтны үнэ гэж хэлдэг", "алтын биш алтны гэж хэлдэг"
    re.compile(_Q + r"(?P<x>" + _W + r")" + _Q + r"\s+(?:гэж\s+байна|гэдэг\s+нь|гэдэг|гэсэн|гэж|gej\s+baina|gedeg|gej|gsn|gj)?"
               r"[\s,.]*(?:энэ\s+|ene\s+|нь\s+)?" + _WRONG + r"[\s,.!]+(?:зөв\s+нь\s+|zov\s+n\s+)?" + _Q +
               r"(?P<y>" + _W + r")" + _Q + r"\s+" + _SAY, re.IGNORECASE),
    # "алтын гэдгийг алтны гэж засаарай", "алтыныг алтны болгож засаарай"
    re.compile(_Q + r"(?P<x>" + _W + r")" + _Q + r"\s+(?:гэдгийг|гэснийг|gedgiig|gesniig)\s+" + _Q + r"(?P<y>" + _W + r")" + _Q +
               r"\s+(?:гэж|болгож|gej|bolgoj)\s+(?:зас|zas|хэл|hel|бич|bich)", re.IGNORECASE),
]
LIST_WORDS = ["засваруудаа харуул", "засварууд", "zasvaruudaa haruul", "zasvaruud", "хэллэгийн засвар", "zasvar haruul",
              "засвар харуул", "zasvaraa haruul", "засвараа харуул"]
DELETE_RE = re.compile(r"(?:^|\s)(?P<x>[\w\-]+(?:\s+[\w\-]+){0,3})\s+(?:гэсэн\s+|gesen\s+|gsn\s+)?(?:засварыг|засвараа|zasvariig|zasvaraa)\s+"
                       r"(?:устга|болиул|ustga|boliul)", re.IGNORECASE)


def _is_cyr(text):
    return bool(re.search(r"[а-яёөү]", text.lower()))


def parse_correction(text, latin_to_cyr=None):
    """(буруу, зөв) эсвэл None. Олон үгтэй бол зөвхөн ялгаатай үгийг үлдээнэ."""
    t = text.strip().rstrip(".!? ")
    for pat in PATTERNS:
        m = pat.search(t)
        if not m:
            continue
        x, y = m.group("x").strip().lower(), m.group("y").strip().lower()
        if latin_to_cyr:
            if not _is_cyr(x):
                x = latin_to_cyr(x)
            if not _is_cyr(y):
                y = latin_to_cyr(y)
        xs, ys = x.split(), y.split()
        if len(xs) > len(ys):  # "би хэлье алтын биш алтны" -> зөвхөн сүүлийн үгс
            xs = xs[-len(ys):]
        # "алтын үнэ" -> "алтны үнэ": ижил үгсийг хасаад ялгаатай хэсгийг л хадгална
        while len(xs) > 1 and len(ys) > 1 and xs[-1] == ys[-1]:
            xs, ys = xs[:-1], ys[:-1]
        while len(xs) > 1 and len(ys) > 1 and xs[0] == ys[0]:
            xs, ys = xs[1:], ys[1:]
        x, y = " ".join(xs), " ".join(ys)
        if x and y and x != y:
            return x, y
    return None


class Corrections:
    def __init__(self, data_dir):
        self.path = Path(data_dir) / "corrections.json"
        self.backup = Path(os.environ.get("APPDATA") or Path.home()) / "JARVIS" / "corrections.backup.json"
        self.items = {}
        self.load()

    def load(self):
        for p in (self.path, self.backup):
            try:
                if p.exists():
                    data = json.loads(p.read_text(encoding="utf-8-sig"))
                    if isinstance(data, dict):
                        self.items = {str(k).lower(): str(v) for k, v in data.get("items", {}).items()}
                        self.removed = set(data.get("removed", []))
                        break
            except Exception:
                continue
        else:
            self.removed = set()
        if not hasattr(self, "removed"):
            self.removed = set()
        for k, v in DEFAULTS.items():  # анхнаасаа орсон засварууд (хэрэглэгч устгаагүй бол)
            if k not in self.items and k not in self.removed:
                self.items[k] = v

    def save(self):
        text = json.dumps({"items": self.items, "removed": sorted(self.removed)}, ensure_ascii=False, indent=2)
        for p in (self.path, self.backup):
            try:
                p.parent.mkdir(parents=True, exist_ok=True)
                tmp = p.with_name(p.name + ".tmp")
                tmp.write_text(text, encoding="utf-8")
                os.replace(tmp, p)
            except OSError:
                pass

    def add(self, wrong, right):
        self.items[wrong.lower()] = right
        self.removed.discard(wrong.lower())
        self.save()

    def remove(self, word):
        w = word.lower().strip()
        key = w if w in self.items else next((k for k, v in self.items.items() if v.lower() == w), None)
        if not key:
            return None
        val = self.items.pop(key)
        self.removed.add(key)
        self.save()
        return key, val

    def apply(self, text):
        """Бүтэн үгээр нь солино (том үсгийг хадгална)."""
        if not text or not self.items:
            return text
        for wrong, right in sorted(self.items.items(), key=lambda kv: -len(kv[0])):
            def sub(m, right=right):
                w = m.group(0)
                return right[:1].upper() + right[1:] if w[:1].isupper() else right
            text = re.sub(r"(?<![\w\-])" + re.escape(wrong) + r"(?![\w\-])", sub, text, flags=re.IGNORECASE)
        return text

    def prompt(self):
        if not self.items:
            return ""
        pairs = "; ".join(f"'{v}' (not '{k}')" for k, v in list(self.items.items())[:40])
        return "\nThe user corrected your Mongolian; always use these forms: " + pairs + "."
