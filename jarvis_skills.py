"""JARVIS: шинэ чадвар (skill) сурах, хадгалах, ажиллуулах.

Чадвар бүр data/skills/<slug>/ хавтсанд хадгалагдана:
  skill.json  – нэр, тайлбар, дуудах үгс, хувилбар, зөвшөөрсөн кодын hash
  skill.py    – AI-ийн бичсэн код: def run(jarvis, command): ...
  (бусад файлууд – чадварын өөрийн өгөгдөл, jarvis.data_dir)
JARVIS-ийн үндсэн код (main.py ...) өөрчлөгдөхгүй. Шинэ эсвэл өөрчлөгдсөн кодыг
хэрэглэгч харж зөвшөөрсний дараа л ажиллуулна.
"""
import hashlib
import importlib.util
import json
import re
import shutil
import time
import traceback
from pathlib import Path

SKILL_PROMPT = """You write a new SKILL (plugin) for JARVIS, a Python 3.9+ desktop assistant on the user's Windows 10/11 PC.
The user speaks Mongolian (often in Latin letters) or English.

Write ONE Python module that defines:
    def run(jarvis, command):
        ...
`command` is what the user said (text). `jarvis` gives you these helpers:
    jarvis.say(text)                 – show and speak a reply (Mongolian Cyrillic for Mongolian users)
    jarvis.ask_ai(prompt)            – ask the AI (Gemini/NVIDIA) and get text back
    jarvis.ask_yes_no(title, text)   – confirmation dialog, returns True/False
    jarvis.ask_text(title, text)     – ask the user to type something, returns str or None
    jarvis.open_url(url)             – open a web page in the browser
    jarvis.open_path(path)           – open a file/folder with its default program
    jarvis.find_files(name)          – search the PC for files/folders by name, returns a list of paths
    jarvis.read_file(path)           – read text from txt/code/docx/xlsx/pptx/pdf, returns str
    jarvis.http_get(url)             – GET a web URL, returns text (use free, key-less APIs such as open-meteo.com)
    jarvis.data_dir                  – pathlib.Path of a folder where this skill may store its own files
    jarvis.log(text)
Rules:
- Use only the Python standard library plus: win32api/win32gui/win32con/win32com.client (pywin32), PIL, docx,
  openpyxl, ctypes. Do not pip install anything.
- NEVER delete, overwrite or move the user's files (no os.remove, unlink, rmtree, rename of user files),
  never touch JARVIS's own files or config/API keys, no registry edits, no shutdown/format, no eval/exec,
  no network uploads of user files. Write only inside jarvis.data_dir (or create NEW files the user asked for
  in Documents with a new name).
- Handle errors with try/except and tell the user in Mongolian with jarvis.say(...).
- For live data (prices, rates, weather, news) ALWAYS fetch it with jarvis.http_get from a real source. If the fetch
  fails, say in Mongolian that the live data could not be fetched right now and STOP. NEVER fall back to
  jarvis.ask_ai for prices, rates or numbers, and never invent or estimate figures.
- Keep it short and practical (at most about 150 lines). Talk to the user only through jarvis.say.

First output a JSON block with metadata, then the code:
```json
{"name": "short English snake_case id", "title": "Монгол нэр", "description": "Нэг өгүүлбэр монголоор: юу хийдэг",
 "triggers": ["5-12 short phrases that should start this skill, in Mongolian Cyrillic AND Latin-letter Mongolian AND English, e.g. \\"цаг агаар\\", \\"tsag agaar\\", \\"weather\\""]}
```
```python
def run(jarvis, command):
    ...
```"""

FIX_PROMPT = """Here is an existing JARVIS skill. {why}
Rewrite the WHOLE skill following the same rules and output format (JSON metadata block, then the python block).
Keep the same "name".

Current metadata:
```json
{meta}
```
Current code:
```python
{code}
```
{extra}"""

BLOCKED = re.compile(
    r"(shutil\.rmtree|os\.remove|os\.unlink|\.unlink\(|os\.rmdir|\.rmdir\(|shutil\.move|os\.rename|os\.replace|"
    r"\beval\(|\bexec\(|__import__|compile\(|winreg|reg\s+(add|delete)|shutdown|format\s+[a-z]:|del\s+/|rd\s+/s|"
    r"rmdir\s+/s|cipher\s+/w|vssadmin|bcdedit|diskpart|takeown|icacls|net\s+user|Set-ExecutionPolicy|"
    r"Remove-Item|config\.json|api_key|gemini_api_key|nvidia_api_key|main\.py|jarvis_\w+\.py|"
    r"pip\s+install|ensurepip|keylog|GetAsyncKeyState|SetWindowsHookEx)", re.I)


GENERIC = {"open", "search", "find", "file", "folder", "jarvis", "help", "start", "show", "write", "read", "сайн уу",
           "sain uu", "hello", "нээгээд", "neegeed", "haigaad", "хайгаад"}


class SkillError(Exception):
    pass


def slugify(name):
    s = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_")
    return s[:40] or "skill"


def code_hash(code):
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def parse_answer(answer):
    mj = re.search(r"```json\s*\n(.*?)```", answer, re.S)
    mp = re.search(r"```(?:python|py)\s*\n(.*?)```", answer, re.S)
    if not mj or not mp:
        raise SkillError("AI-ийн хариунд JSON эсвэл python хэсэг алга.")
    try:
        meta = json.loads(mj.group(1))
    except json.JSONDecodeError as e:
        raise SkillError(f"Metadata JSON буруу: {e}")
    code = mp.group(1).strip() + "\n"
    if not isinstance(meta, dict) or not meta.get("name"):
        raise SkillError("Metadata-д name алга.")
    # Хэт ерөнхий богино үгс ("нээ", "open") бусад командыг булаахгүйн тулд 5+ тэмдэгт эсвэл хоёр үг байх ёстой
    meta["triggers"] = [t for t in (str(x).strip().lower() for x in meta.get("triggers", []))
                        if t and (len(t) >= 5 or " " in t) and t not in GENERIC][:20]
    meta.setdefault("title", meta["name"])
    meta.setdefault("description", "")
    return meta, code


def check_code(code):
    """Асуудал байвал тайлбар буцаана, үгүй бол None."""
    try:
        compile(code, "skill.py", "exec")
    except SyntaxError as e:
        return f"SyntaxError: {e.msg} (мөр {e.lineno})"
    if not re.search(r"^def run\(\s*jarvis\s*,\s*command\s*\)", code, re.M):
        return "run(jarvis, command) функц алга."
    bad = BLOCKED.search(code)
    if bad:
        return f"Хориотой код: {bad.group(0)}"
    return None


class SkillManager:
    def __init__(self, data_dir):
        self.dir = Path(data_dir) / "skills"
        self.dir.mkdir(parents=True, exist_ok=True)

    # ---- хадгалах / унших ----
    def all(self):
        skills = []
        for mf in sorted(self.dir.glob("*/skill.json")):
            try:
                meta = json.loads(mf.read_text(encoding="utf-8"))
                meta["slug"] = mf.parent.name
                skills.append(meta)
            except Exception:
                continue
        return skills

    def get(self, slug):
        mf = self.dir / slug / "skill.json"
        if not mf.exists():
            return None
        meta = json.loads(mf.read_text(encoding="utf-8"))
        meta["slug"] = slug
        return meta

    def code(self, slug):
        return (self.dir / slug / "skill.py").read_text(encoding="utf-8")

    def save(self, meta, code, approved=True):
        slug = meta.get("slug") or slugify(meta["name"])
        folder = self.dir / slug
        folder.mkdir(parents=True, exist_ok=True)
        old = self.get(slug)
        if old and (folder / "skill.py").exists():
            # Өмнөх хувилбарыг хадгална ("skill-ээ буцаа" хийхэд хэрэгтэй)
            shutil.copy2(folder / "skill.py", folder / f"skill_v{old.get('version', 1)}.py.bak")
        meta = dict(meta)
        meta["slug"] = slug
        meta["version"] = (old or {}).get("version", 0) + 1
        meta["created"] = (old or {}).get("created") or time.strftime("%Y-%m-%d %H:%M")
        meta["updated"] = time.strftime("%Y-%m-%d %H:%M")
        meta["uses"] = (old or {}).get("uses", 0)
        meta["approved_hash"] = code_hash(code) if approved else ""
        (folder / "skill.py").write_text(code, encoding="utf-8")
        (folder / "skill.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        return meta

    def delete(self, slug):
        folder = self.dir / slug
        if folder.is_dir() and folder.parent == self.dir:
            shutil.rmtree(folder)
            return True
        return False

    def bump(self, slug):
        meta = self.get(slug)
        if meta:
            meta["uses"] = meta.get("uses", 0) + 1
            meta.pop("slug", None)
            (self.dir / slug / "skill.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- хайх ----
    def match(self, text, has):
        """Командад тохирох чадварыг олно. has(text, keywords) нь main.py-ийн үг тааруулагч."""
        best, best_len = None, 0
        for s in self.all():
            for t in s.get("triggers", []):
                if len(t) >= 3 and has(text, [t]) and len(t) > best_len:
                    best, best_len = s, len(t)
        return best

    def find_by_name(self, text):
        """'tsag agaariin skill', 'weather' → чадварыг нэр, гарчиг, дуудах үгээр олно."""
        t = text.lower()
        best, score = None, 0
        for s in self.all():
            for cand in [s["slug"], s.get("name", ""), s.get("title", "")] + s.get("triggers", []):
                c = str(cand).lower().replace("_", " ")
                if len(c) >= 3 and c in t.replace("_", " ") and len(c) > score:
                    best, score = s, len(c)
        return best

    # ---- ажиллуулах ----
    def is_approved(self, slug):
        meta = self.get(slug)
        return bool(meta) and meta.get("approved_hash") == code_hash(self.code(slug))

    def run(self, slug, api, command):
        """Чадварыг ажиллуулна. Алдаа гарвал traceback текстийг буцаана, амжилттай бол None."""
        if not self.is_approved(slug):
            return "Энэ чадварын код зөвшөөрөгдөөгүй эсвэл гараар өөрчлөгдсөн байна."
        path = self.dir / slug / "skill.py"
        try:
            spec = importlib.util.spec_from_file_location(f"jarvis_skill_{slug}", str(path))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            module.run(api, command)
        except Exception:
            return traceback.format_exc(limit=6)
        self.bump(slug)
        return None
