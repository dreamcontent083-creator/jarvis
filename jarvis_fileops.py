"""Файл, хавтас зөөх, хуулах, нэр солих — командаар.

Дүрэм:
  * юу хийхийн жагсаалтыг эхлээд харуулж, зөвшөөрөл авна;
  * ижил нэртэй файл байвал хэзээ ч дарж бичихгүй: "нэр (2).ext" болгоно;
  * сүүлийн үйлдлийг "буцаа" гэвэл буцаана (data/file_undo.json);
  * Windows, Program Files, AppData, JARVIS-ийн өөрийн файлууд, дискний үндсэн хавтсанд хүрэхгүй;
  * устгах үйлдэл байхгүй (хуулбарыг буцаахад зөвхөн Хогийн сав руу хийнэ).
"""
import json
import os
import re
import shutil
import time
from pathlib import Path

HOME = Path.home()
KNOWN = {
    "desktop": HOME / "Desktop", "ширээ": HOME / "Desktop", "shiree": HOME / "Desktop", "ширээний": HOME / "Desktop",
    "documents": HOME / "Documents", "баримт": HOME / "Documents", "barimt": HOME / "Documents",
    "downloads": HOME / "Downloads", "download": HOME / "Downloads", "татсан": HOME / "Downloads",
    "tatsan": HOME / "Downloads", "pictures": HOME / "Pictures", "зураг": HOME / "Pictures", "zurag": HOME / "Pictures",
    "music": HOME / "Music", "дуу": HOME / "Music", "videos": HOME / "Videos", "видео": HOME / "Videos",
    "video": HOME / "Videos",
}
EXT_WORDS = {
    "pdf": [".pdf"], "word": [".docx", ".doc"], "ворд": [".docx", ".doc"], "excel": [".xlsx", ".xls", ".csv"],
    "эксел": [".xlsx", ".xls", ".csv"], "зураг": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic"],
    "zurag": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic"], "photo": [".jpg", ".jpeg", ".png", ".heic"],
    "видео": [".mp4", ".mkv", ".avi", ".mov"], "video": [".mp4", ".mkv", ".avi", ".mov"],
    "бичлэг": [".mp4", ".mkv", ".avi", ".mov"], "bichleg": [".mp4", ".mkv", ".avi", ".mov"],
    "дуу": [".mp3", ".wav", ".m4a", ".flac"], "duu": [".mp3", ".wav", ".m4a", ".flac"], "mp3": [".mp3"],
    "zip": [".zip", ".rar", ".7z"], "архив": [".zip", ".rar", ".7z"], "python": [".py"], "py": [".py"],
    "txt": [".txt"], "powerpoint": [".pptx", ".ppt"], "dwg": [".dwg"], "skp": [".skp"], "sketchup": [".skp"],
    "blend": [".blend"], "blender": [".blend"], "exe": [".exe", ".msi"], "суулгац": [".exe", ".msi"],
}

_ACC = (r"(?:\s+(?:гэсэн|gsn|gesen))?(?:\s*-?(?:файл|хавтас|fail|file|havts|havtas|hawtas|folder)\w*|"
        r"-(?:ийг|ыг|г|iig|ig|g)|\s*(?<=\S)(?:ийг|ыг)\b)")
_FROM = r"(?:\s+(?P<from>.+?)(?:-?(?:аас|ээс|оос|өөс|наас|нээс)|-(?:aas|ees|oos|naas|nees)|\s+(?:аас|ээс|aas|ees|oos|from)))?"
_TO = r"(?:\s+(?:хавтас|havtas|folder)\w*)?(?:-?(?:руу|рүү|луу|лүү|руугаа|рүүгээ)|-?(?:ruu|luu|ruugaa)|\s+(?:ruu|luu|to|into))"
MOVE_V = r"(?:зөө|zoo|zuu|шилжүүл|shiljuul|move)\w*"
COPY_V = r"(?:хуул|huul|copy)\w*"
MOVE_RE = re.compile(r"^(?P<src>.+?)" + _ACC + _FROM + r"\s+(?P<dst>.+?)" + _TO + r"\s+(?P<verb>" + MOVE_V + "|" + COPY_V +
                     r")\s*$", re.I)
MOVE_RE2 = re.compile(r"^(?P<src>.+?)" + _FROM + r"\s+(?P<dst>\S+?)" + _TO + r"\s+(?P<verb>" + MOVE_V + "|" + COPY_V +
                      r")\s*$", re.I)
MOVE_EN = re.compile(r"^(?P<verb>move|copy)\s+(?P<src>.+?)\s+(?:from\s+(?P<from>.+?)\s+)?to\s+(?P<dst>.+?)\s*$", re.I)
RENAME_RE = re.compile(
    r"^(?P<src>.+?)(?:\s+(?:гэсэн|gsn|gesen))?(?:\s*-?(?:файл|хавтас|fail|file|havtas|folder)\w*)?"
    r"(?:-?(?:ийн|ын|н)|-(?:iin|in|n)|\s+(?:iin|in))?\s+(?:нэрийг|neriig|нэр|ner)\s+(?P<new>.+?)\s+"
    r"(?:болго|bolgo|гэж\s+соль|gej\s+soli|болгож\s+соль|bolgoj\s+soli)\w*\s*$", re.I)
RENAME_EN = re.compile(r"^rename\s+(?P<src>.+?)\s+to\s+(?P<new>.+?)\s*$", re.I)
UNDO_RE = re.compile(r"^(?:сүүлийн\s+|suuliin\s+)?(?:файл\w*\s+|fail\w*\s+)?(?:үйлдл\w*\s+|uildl\w*\s+|зөөсн\w*\s+|"
                     r"zoosn\w*\s+|хуулсн\w*\s+|huulsn\w*\s+)?(?:буцаа|butsaa|undo)\w*\s*$", re.I)
ALL_RE = re.compile(r"^(?:бүх|buh|бүгд|bugd|all)\s+(?P<kind>\S+?)(?:\s+(?:файл|fail|file)\w*)?$", re.I)


def _clean(s):
    s = s.strip().strip("\"«»“”'").strip()
    return re.sub(r"\s+(?:гэсэн|gsn|gesen)$", "", s).strip()


def parse(command):
    c = " ".join(command.strip().rstrip(".!?").split())
    if UNDO_RE.match(c):
        return {"op": "undo"}
    m = MOVE_EN.match(c) or MOVE_RE.match(c) or MOVE_RE2.match(c)
    if m:
        verb = m.group("verb").lower()
        op = "copy" if re.match(COPY_V, verb, re.I) else "move"
        src, dst = _clean(m.group("src")), _clean(m.group("dst"))
        if src and dst:
            return {"op": op, "src": src, "from": _clean(m.group("from") or "") or None, "dst": dst}
    m = RENAME_EN.match(c) or RENAME_RE.match(c)
    if m:
        src, new = _clean(m.group("src")), _clean(m.group("new"))
        if src and new:
            return {"op": "rename", "src": src, "new": new}
    return None


# ---------------------------------------------------------------- хамгаалалт
def _protected_roots(app_dir):
    env = os.environ
    roots = [env.get("SystemRoot", r"C:\Windows"), env.get("ProgramFiles", r"C:\Program Files"),
             env.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), env.get("ProgramData", r"C:\ProgramData"),
             env.get("APPDATA", ""), env.get("LOCALAPPDATA", ""), str(app_dir)]
    return [os.path.normcase(os.path.abspath(r)) for r in roots if r]


def check_path(path, app_dir):
    """Хүрч болохгүй зам бол шалтгаан, болох бол None."""
    p = os.path.normcase(os.path.abspath(path))
    if os.path.dirname(p) == p or p == os.path.normcase(str(HOME)):
        return "Дискний үндсэн хавтас эсвэл хэрэглэгчийн үндсэн хавтсыг бүхэлд нь зөөхгүй."
    for r in _protected_roots(app_dir):
        if p == r or p.startswith(r + os.sep):
            return f"\"{path}\" нь систем эсвэл JARVIS-ийн хамгаалагдсан хавтас тул хүрэхгүй."
    if os.path.basename(p) in ("config.json", ".env") or p.endswith(".key"):
        return "Түлхүүр, тохиргооны файлд хүрэхгүй."
    return None


def free_name(dst):
    """Дарж бичихгүй: байвал 'нэр (2).ext', 'нэр (3).ext'..."""
    dst = Path(dst)
    if not dst.exists():
        return dst
    stem, suf = (dst.stem, dst.suffix) if dst.is_file() or dst.suffix else (dst.name, "")
    n = 2
    while True:
        cand = dst.with_name(f"{stem} ({n}){suf}")
        if not cand.exists():
            return cand
        n += 1


def known_folder(word):
    w = word.lower().strip()
    w = re.sub(r"(?:-?(?:ийн|ын|ний|iin|nii))$", "", w)
    for k, v in KNOWN.items():
        if w == k or w.startswith(k + " ") or w == k + "s":
            return v
    p = Path(word)
    if p.is_absolute() and p.is_dir():
        return p
    return None


def ext_filter(text):
    m = ALL_RE.match(text.strip())
    if not m:
        return None
    kind = m.group("kind").lower().lstrip(".")
    if kind in EXT_WORDS:
        return EXT_WORDS[kind]
    if re.fullmatch(r"[a-z0-9]{1,5}", kind):
        return ["." + kind]
    return None


# ---------------------------------------------------------------- төлөвлөх, гүйцэтгэх, буцаах
def make_plan(op, sources, dst_dir=None, new_name=None):
    """[(src, dst)] — dst нь дарж бичихгүй нэр."""
    plan, taken = [], set()
    for s in sources:
        s = Path(s)
        if op == "rename":
            target = s.with_name(new_name if Path(new_name).suffix or s.is_dir() else new_name + s.suffix)
        else:
            target = Path(dst_dir) / s.name
        if os.path.normcase(str(target)) == os.path.normcase(str(s)):
            continue
        t = free_name(target)
        while os.path.normcase(str(t)) in taken:
            t = free_name(t.with_name(t.stem + "_" + t.suffix))
        taken.add(os.path.normcase(str(t)))
        plan.append((str(s), str(t)))
    return plan


def describe(op, plan, limit=15):
    verb = {"move": "зөөх", "copy": "хуулах", "rename": "нэр солих"}[op]
    lines = []
    for s, d in plan[:limit]:
        note = "  (ижил нэртэй байсан тул шинэ нэр)" if Path(d).name != Path(s).name and op != "rename" else ""
        lines.append(f"• {s}\n   → {d}{note}")
    more = f"\n... бас {len(plan) - limit} зүйл" if len(plan) > limit else ""
    return f"{len(plan)} зүйл {verb}:\n\n" + "\n".join(lines) + more


class FileOps:
    def __init__(self, data_dir):
        self.journal = Path(data_dir) / "file_undo.json"

    def run(self, op, plan):
        done = []
        for s, d in plan:
            if Path(d).exists():  # гүйцэтгэх агшинд ч дарж бичихгүй
                d = str(free_name(d))
            Path(d).parent.mkdir(parents=True, exist_ok=True)
            if op == "copy":
                if Path(s).is_dir():
                    shutil.copytree(s, d)
                else:
                    shutil.copy2(s, d)
            else:
                shutil.move(s, d)
            done.append({"src": s, "dst": d})
        self._save({"op": op, "time": time.time(), "items": done})
        return done

    def _save(self, entry):
        try:
            hist = json.loads(self.journal.read_text(encoding="utf-8")) if self.journal.exists() else []
        except (OSError, ValueError):
            hist = []
        hist = (hist + [entry])[-20:]
        self.journal.parent.mkdir(parents=True, exist_ok=True)
        self.journal.write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")

    def last(self):
        try:
            hist = json.loads(self.journal.read_text(encoding="utf-8"))
            return hist[-1] if hist else None
        except (OSError, ValueError):
            return None

    def undo(self, trash):
        """Сүүлийн үйлдлийг буцаана. trash(path) — хуулбарыг Хогийн сав руу хийх функц."""
        try:
            hist = json.loads(self.journal.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            hist = []
        if not hist:
            return 0, ["Буцаах үйлдэл алга."]
        entry = hist.pop()
        ok, problems = 0, []
        for it in reversed(entry["items"]):
            s, d = it["src"], it["dst"]
            if not Path(d).exists():
                problems.append(f"{d} олдсонгүй")
                continue
            if entry["op"] == "copy":
                trash(d)
                ok += 1
            elif Path(s).exists():
                problems.append(f"{s} аль хэдийн байгаа тул дарж бичсэнгүй")
            else:
                Path(s).parent.mkdir(parents=True, exist_ok=True)
                shutil.move(d, s)
                ok += 1
        self.journal.write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")
        return ok, problems


def to_recycle_bin(path):
    """Windows-ийн Хогийн сав руу (буцааж сэргээх боломжтой). Бусад системд .jarvis_trash руу зөөнө."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class SHFILEOPSTRUCTW(ctypes.Structure):
            _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                        ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                        ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
        op = SHFILEOPSTRUCTW(None, 3, str(path) + "\0", None, 0x0040 | 0x0010 | 0x0004 | 0x0400, False, None, None)
        if ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op)) != 0:
            raise OSError(f"Хогийн сав руу хийж чадсангүй: {path}")
        return
    trash = HOME / ".jarvis_trash"
    trash.mkdir(exist_ok=True)
    shutil.move(str(path), str(free_name(trash / Path(path).name)))
