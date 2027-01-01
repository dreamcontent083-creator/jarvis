"""JARVIS шинэчлэгч.

Тохиргооны "update_repo" (жишээ нь "owner/jarvis") GitHub репозиторийн хамгийн сүүлийн Release-ийг шалгана.
Шинэ хувилбар байвал .zip-ийг татаж, програмын хавтсанд хуулна. Автомат горимд (AutoUpdate) ажил, нээлттэй цонх, бичиж буй
текстийг хүлээгээд асуухгүй суулгана; автомат горим унтраалттай бол хэрэглэгчээс зөвшөөрөл авна.
data\\ (тохиргоо, түлхүүр) болон .venv\\ хавтсанд хүрэхгүй. Хуучин файлуудыг backup\\ хавтсанд хадгална.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

PROTECTED = {"data", ".venv", "backup", "__pycache__", ".git"}
MARKER = "update_pending.json"
RESUME = "update_resume.json"  # дахин асаад хэлэх, сэргээх зүйл: хувилбар, юу нэмэгдсэн, бичиж байсан текст
STATE = "update_state.json"    # {"failed": асаж чадаагүй хувилбар, "held": гараар зассан файлаас болж хүлээсэн хувилбар}


def parse_version(text):
    nums = re.findall(r"\d+", str(text))
    return tuple(int(n) for n in nums[:3]) or (0,)


def _get(url, timeout):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "JARVIS-updater"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def latest_release(repo, timeout=15, branch="main"):
    """{'version': '12.1', 'zip_url': ..., 'notes': ..., 'page': ...} эсвэл None.
    GitHub Release байвал түүнийг, үгүй бол main салбарын main.py доторх APP_VERSION-ийг шалгана."""
    if not re.fullmatch(r"[\w.\-]+/[\w.\-]+", repo or ""):
        raise ValueError("update_repo нь 'owner/name' хэлбэртэй байх ёстой")
    try:
        data = json.loads(_get(f"https://api.github.com/repos/{repo}/releases/latest", timeout))
        zip_url = None
        for asset in data.get("assets") or []:
            if str(asset.get("name", "")).lower().endswith(".zip"):
                zip_url = asset.get("browser_download_url")
                break
        return {"version": str(data.get("tag_name") or "").lstrip("vV"), "zip_url": zip_url or data.get("zipball_url"),
                "notes": str(data.get("body") or "")[:800], "page": data.get("html_url")}
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    # Release алга: main салбарын хамгийн сүүлийн commit-ийг SHA-аар нь уншина.
    # (raw.githubusercontent.com салбарын нэрээр ~5 минут cache хийдэг тул SHA ашиглавал шууд шинэ хувилбар харагдана)
    sha, notes = branch, ""
    try:
        commit = json.loads(_get(f"https://api.github.com/repos/{repo}/commits/{branch}", timeout))
        sha = commit.get("sha") or branch
        notes = _title(commit.get("commit", {}).get("message", ""))
    except Exception:
        pass
    src = _get(f"https://raw.githubusercontent.com/{repo}/{sha}/main.py", timeout)
    m = re.search(r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']', src, re.M)
    if not m:
        return None
    return {"version": m.group(1), "zip_url": f"https://codeload.github.com/{repo}/zip/{sha}",
            "notes": notes, "page": f"https://github.com/{repo}"}


def _title(message):
    """Commit-ийн гарчиг. Merge commit-ийн эхний мөр нь салбарын нэр тул дараагийн догол мөр дэх PR-ийн гарчгийг авна."""
    parts = [x.strip().split("\n")[0] for x in str(message).split("\n\n") if x.strip()]
    return (parts[1] if len(parts) > 1 and parts[0].startswith("Merge pull request") else parts[0] if parts else "")[:300]


def titles_between(messages, old, new):
    """Merge commit-уудаас old-оос хойш new хүртэлх хувилбаруудад юу нэмэгдсэнийг авна, шинэ нь эхэндээ."""
    out = []
    for msg in messages:
        t = _title(msg)
        m = re.search(r"\(?\bv(\d+(?:\.\d+)+)\)?:?", t)
        if m and str(msg).startswith("Merge pull request") and parse_version(old) < parse_version(m.group(1)) <= parse_version(new):
            text = " ".join((t[:m.start()] + t[m.end():]).split())
            if text and text not in out:
                out.append(text)
    return out


def whats_new(repo, info, old, branch="main"):
    """Шинэчлэлтийн тайлбар: алгассан хувилбаруудынхыг ч оруулна. Авч чадахгүй бол info-гийн тайлбар."""
    try:
        data = json.loads(_get(f"https://api.github.com/repos/{repo}/commits?sha={branch}&per_page=50", 15))
        got = titles_between([c["commit"]["message"] for c in data], old, info["version"])
    except Exception:
        got = []
    return "\n".join("• " + t for t in got[:8]) or info.get("notes") or ""


def is_newer(remote, local):
    return parse_version(remote) > parse_version(local)


def _find_app_root(extract_dir):
    """Задалсан zip дотроос main.py байгаа хавтсыг олно."""
    for path in Path(extract_dir).rglob("main.py"):
        if path.parent.name != "__pycache__":
            return path.parent
    return None


def fix_crlf(path):
    """Windows-ийн .bat/.vbs файл CRLF мөр төгсгөлгүй бол cmd.exe буруу уншдаг: үргэлж CRLF болгоно."""
    path = Path(path)
    if path.suffix.lower() not in (".bat", ".cmd", ".vbs"):
        return
    try:
        raw = path.read_bytes()
        fixed = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        if fixed != raw:
            path.write_bytes(fixed)
    except OSError:
        pass


def _hash(raw):
    import hashlib
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()[:20]


def _fhash(path):
    return _hash(Path(path).read_bytes())


def load_known(root):
    try:
        return json.loads((Path(root) / "known_files.json").read_text(encoding="utf-8"))
    except Exception:
        return None


def user_changed(files, base, known):
    """base доторх files-аас аль ч албан хувилбартай таарахгүй (хэрэглэгч өөрчилсөн) файлууд."""
    out = []
    if not known:
        return out
    for rel in files:
        p = Path(base) / rel
        if rel in known and p.is_file():
            try:
                if _fhash(p) not in known[rel]:
                    out.append(rel)
            except OSError:
                pass
    return out


def save_local_changes(app_dir, base, files):
    """Хэрэглэгчийн өөрчилсөн файлуудыг data/local_changes/<цаг>/ руу хуулна. Хавтсыг буцаана."""
    dest = Path(app_dir) / "data" / "local_changes" / datetime.now().strftime("%Y%m%d_%H%M%S")
    for rel in files:
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(Path(base) / rel, dest / rel)
    return dest


class UpdateCancelled(Exception):
    pass


class NotReady(Exception):
    """Татаж дуусах хооронд хэрэглэгч ажил эхлүүлсэн: юу ч солиогүй."""


class BadVersion(RuntimeError):
    """Шинэ хувилбар өөрийн шалгалтад унасан: хуучин нь сэргээгдсэн."""


def install_zip(zip_url, app_dir, log=print, timeout=120, python=None, confirm=None, ready=None):
    """ready() худал бол файл солихоос өмнө NotReady. Татаж, шалгаж, хуулна. Шинэ хувилбар --selftest-ээ давахгүй бол шууд буцаана.
    Буцаах: (файлын тоо, backup хавтас). Амжилтгүй бол Exception (хуучин хувилбар сэргээгдсэн)."""
    app_dir = Path(app_dir)
    tmp = Path(tempfile.mkdtemp(prefix="jarvis_update_"))
    try:
        zpath = tmp / "update.zip"
        req = urllib.request.Request(zip_url, headers={"User-Agent": "JARVIS-updater"})
        with urllib.request.urlopen(req, timeout=timeout) as resp, open(zpath, "wb") as f:
            shutil.copyfileobj(resp, f)
        extract = tmp / "x"
        with zipfile.ZipFile(zpath) as zf:
            for info in zf.infolist():
                name = info.filename.replace("\\", "/")
                if name.startswith("/") or ".." in name.split("/") or re.match(r"^[a-zA-Z]:", name):
                    raise ValueError(f"Аюултай зам: {name}")
            zf.extractall(extract)
        root = _find_app_root(extract)
        if root is None:
            raise ValueError("Шинэ хувилбарын zip дотор main.py олдсонгүй")
        # Хэрэглэгч JARVIS-ийн файлыг өөрөө өөрчилсөн бол: хуулбарыг хадгалаад, солихоос өмнө асууна
        incoming = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
        changed = user_changed(incoming, app_dir, load_known(root))
        if changed:
            saved = save_local_changes(app_dir, app_dir, changed)
            log(f"User-modified files before update: {changed} (copied to {saved})")
            if confirm is not None and not confirm(changed, saved):
                raise UpdateCancelled("Хэрэглэгч өөрчилсөн файлтай тул шинэчлэлтийг цуцаллаа")
        if ready is not None and not ready():
            raise NotReady()
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup, n = app_dir / "backup" / stamp, 1
        while backup.exists():  # нэг секундэд хоёр удаа шинэчилсэн ч backup дарагдахгүй
            n += 1
            backup = app_dir / "backup" / f"{stamp}_{n}"
        backup.mkdir(parents=True)
        count, added = 0, []
        try:
            for src in root.rglob("*"):
                rel = src.relative_to(root)
                if rel.parts and rel.parts[0] in PROTECTED or src.is_dir():
                    continue
                dst = app_dir / rel
                if dst.exists():
                    (backup / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(dst, backup / rel)
                else:
                    added.append(rel.as_posix())
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                fix_crlf(dst)
                count += 1
        except OSError:  # файл түгжээтэй, диск дүүрсэн: хагас солигдсон JARVIS үлдээхгүй
            (backup / "added_files.json").write_text(json.dumps(added), encoding="utf-8")
            rollback(app_dir, backup, log)
            raise
        (backup / "added_files.json").write_text(json.dumps(added), encoding="utf-8")
        log(f"Update installed: {count} files, backup at {backup}")
        # Шинэ хувилбар импорт хийгдэж чадах эсэхийг шалгана (цонх нээхгүй)
        ok, out = selftest(app_dir, python)
        if not ok:
            rollback(app_dir, backup, log)
            raise BadVersion("Шинэ хувилбар шалгалтад унасан тул хуучин хувилбарыг сэргээлээ:\n" + out[-600:])
        return count, backup
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def selftest(app_dir, python=None, timeout=90):
    py = python or (sys.executable if not getattr(sys, "frozen", False) else None)
    if not py:
        return True, "frozen exe: selftest skipped"
    try:
        proc = subprocess.run([py, "main.py", "--selftest"], cwd=str(app_dir), capture_output=True, timeout=timeout,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"
    out = (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    return proc.returncode == 0 and "SELFTEST OK" in out, out


def rollback(app_dir, backup, log=print):
    """backup хавтаснаас хуучин файлуудыг сэргээж, шинээр нэмэгдсэн файлуудыг устгана."""
    app_dir, backup = Path(app_dir), Path(backup)
    for src in backup.rglob("*"):
        if src.is_file() and src.name != "added_files.json":
            dst = app_dir / src.relative_to(backup)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    try:
        added = json.loads((backup / "added_files.json").read_text(encoding="utf-8"))
    except Exception:
        added = []
    for rel in added:
        p = (app_dir / rel)
        if p.is_file() and app_dir in p.resolve().parents:
            p.unlink()
    log(f"Rolled back from {backup}")


# ---------- Асахгүй бол буцаах хамгаалалт (run_jarvis.bat дуудна) ----------
def mark_pending(app_dir, backup, old_version, new_version):
    data = Path(app_dir) / "data"
    data.mkdir(exist_ok=True)
    (data / MARKER).write_text(json.dumps({"backup": str(backup), "from": old_version, "to": new_version,
                                           "starts": 0}), encoding="utf-8")


def confirm_started(app_dir):
    """JARVIS амжилттай ассаны дараа дуудна: шинэчлэлт баталгаажлаа."""
    m = Path(app_dir) / "data" / MARKER
    if m.exists():
        m.unlink()


def guard(app_dir):
    """Шинэчлэлтийн дараа JARVIS нэг удаа асаад унасан бол хуучин хувилбарыг сэргээнэ.
    Буцаах: 'rolled_back', 'pending' эсвэл 'none'."""
    app_dir = Path(app_dir)
    m = app_dir / "data" / MARKER
    if not m.exists():
        return "none"
    try:
        info = json.loads(m.read_text(encoding="utf-8"))
    except Exception:
        m.unlink()
        return "none"
    if info.get("starts", 0) >= 1 and Path(info.get("backup", "")).is_dir():
        rollback(app_dir, info["backup"])
        m.unlink()
        save_state(app_dir, failed=info.get("to"))  # автомат шинэчлэлт энэ хувилбарыг дахин суулгаж тойрохгүй
        note = app_dir / "data" / "growth_log.jsonl"
        with open(note, "a", encoding="utf-8") as f:
            f.write(json.dumps({"time": datetime.now().strftime("%Y-%m-%d %H:%M"), "kind": "crash",
                                "request": f"update {info.get('from')} -> {info.get('to')}",
                                "detail": f"v{info.get('to')} асаж чадаагүй тул v{info.get('from')} руу буцаалаа.",
                                "version": info.get("from")}, ensure_ascii=False) + "\n")
        print(f"JARVIS: v{info.get('to')} асаж чадсангүй. v{info.get('from')} хувилбарыг сэргээлээ.")
        return "rolled_back"
    info["starts"] = info.get("starts", 0) + 1
    m.write_text(json.dumps(info), encoding="utf-8")
    return "pending"


# ---------- Төлөв ба дахин асаад үргэлжлүүлэх зүйл ----------
def _read_json(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def load_state(app_dir):
    return _read_json(Path(app_dir) / "data" / STATE)


def save_state(app_dir, **values):
    (Path(app_dir) / "data" / STATE).write_text(json.dumps({**load_state(app_dir), **values}), encoding="utf-8")


def load_resume(app_dir):
    return _read_json(Path(app_dir) / "data" / RESUME)


def save_resume(app_dir, **values):
    (Path(app_dir) / "data" / RESUME).write_text(json.dumps({**load_resume(app_dir), **values}, ensure_ascii=False), encoding="utf-8")


def drop_resume(app_dir):
    (Path(app_dir) / "data" / RESUME).unlink(missing_ok=True)


# ---------- Автомат шинэчлэлт ----------
_UP = re.compile(r"(?<!\w)(?:шинэчл|shinechl|shinechil|shinchl|update)\w*")
_AUTO = re.compile(r"(?<!\w)(?:автомат|avtomat|auto|өөрөө|оороо|ooroo|uuruu|өөрийгөө|ooriigoo|uuriiguu)\w*")
_OFF = re.compile(r"(?<!\w)(?:болиул|boliul|унтраа|untraa|битгий|bitgii|зогсоо|zogsoo|боль|boli)\w*")
_ON = re.compile(r"(?<!\w)(?:асаа|asaa|болго|bolgo)\w*")


def request(c):
    """"avtomat shinechleltiig boli" → "off", "avtomat shinechleltiig asaa" → "on", бусад нь None."""
    if len(c.split()) > 6 or not (_UP.search(c) and _AUTO.search(c)):
        return None
    return "off" if _OFF.search(c) else "on" if _ON.search(c) else None


def input_idle():
    """Гар, хулганад хүрээгүй секунд. Windows биш бол маш их."""
    if os.name != "nt":
        return 1e9
    import ctypes

    class Info(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint), ("tick", ctypes.c_uint)]
    info = Info(ctypes.sizeof(Info), 0)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return 0
    return ((ctypes.windll.kernel32.GetTickCount() - info.tick) & 0xFFFFFFFF) / 1000


class AutoUpdate:
    """Асахдаа болон CHECK тутам шалгаж, JARVIS сул үед асуухгүй суулгаад дахин асаана.
    app: JarvisApp. on(): тохиргоо асаалттай эсэх. latest(): latest_release-ийн хариу."""
    CHECK, RETRY, POLL = 4 * 3600, 600, 30
    QUIET, LONG = 600, 3600      # сүүлийн команд, ажлаас хойш; багшийн хичээл, тоглоом, код горим дунд бол LONG
    INPUT = 180                  # цонх нээлттэй үед гар, хулгана ийм секунд сул байх
    FRESH = 120                  # дөнгөж ассан: хэрэглэгч ажил эхлүүлээгүй бол шууд
    TELL = 24 * 3600             # ийм удаан хүлээвэл юунаас болсныг нэг удаа хэлнэ
    # Байнга ажилладаг арын давталтууд. Өөр нэртэй thread ажиллаж байвал ажил гэж үзнэ: шинэ команд нэмэхэд энд юу ч бичихгүй.
    SERVICE = {"_coach_loop", "_news_loop", "_page_loop", "_phone_loop", "sender", "_voice_loop", "_health_after_update", "_check_overwritten", "_render_loop",
               "_loop", "_worker", "loop", "_reclaim", "notify", "run"}

    def __init__(self, app, base, main_file, version, on, latest, log):
        self.app, self.base, self.version, self.on, self.latest, self.log = app, Path(base), version, on, latest, log
        self.main_file = main_file
        self.root = os.path.normcase(os.path.abspath(base)) + os.sep
        self.lock = threading.Lock()         # нэг удаад нэг л суулгалт (гараар эсвэл өөрөө)
        self.installed = None                # суусан, дахин асахыг хүлээж буй хувилбар
        self.info, self.next, self.since, self.told = None, 0.0, 0.0, None
        self.started, self.worked = time.time(), 0.0

    # ----- сул эсэх -----
    def _names(self, frame):
        out = []
        while frame:
            f = frame.f_code.co_filename
            path = os.path.normcase(os.path.abspath(f))
            if f == self.main_file or path.startswith(self.root) and ".venv" not in path:
                out.append(frame.f_code.co_name)
            frame = frame.f_back
        return out

    def _working(self):
        """JARVIS-ийн код ажиллуулж буй thread (команд, зураг, рендер, AI-ийн хариу) байвал нэрийг нь."""
        skip = {threading.get_ident(), threading.main_thread().ident, getattr(self, "ident", None)}
        for tid, frame in sys._current_frames().items():
            names = self._names(frame) if tid not in skip else []
            if names and names[-1] not in self.SERVICE:
                return names[-1]
        return None

    def _window(self):
        a = self.app
        calm = {str(x.win) for x in (a.overlay, a.brain) if x is not None}
        for w in a.root.winfo_children():
            if w.winfo_class() == "Toplevel" and str(w) not in calm and w.state() != "withdrawn":
                return w.title()
        return None

    def _check(self, quiet):
        """Зөвхөн цонхны thread-ээс. Одоо дахин асааж болохгүй шалтгаан эсвэл None."""
        a, now = self.app, time.time()
        names = self._names(sys._getframe())
        if "_poll_ui_queue" in names and set(names[names.index("_poll_ui_queue") + 1:]) - {"<module>"}:
            self.worked = now
            return "асуултын цонх нээлттэй"
        window = self._window()
        if window is not None:
            self.worked = now
            return f"\"{window}\" цонх нээлттэй"
        work = self._working()
        if a.phone.busy():
            self.worked = now
            return "утаснаас өгсөн ажил явж байгаа"
        if work or a._acad_job or a._rendering or a._both_busy or a._vray_busy or a._health_busy or a.dictating or a.command_pending:
            self.worked = now
            self.work = work
            return "JARVIS дээр ажил явж байгаа"
        if a.speaking:
            return "JARVIS ярьж байгаа"
        text, idle = a.command_entry.get().strip(), input_idle()
        if text and idle < 60:
            return "та JARVIS-д бичиж байгаа"
        if not quiet:
            return None
        last = max(self.worked, a.last_cmd_time)
        long = a.mode != "chat" or a.persona == "kiti" or a.game or a.awaiting_topic
        if last and now - last < (self.LONG if long else self.QUIET):
            return "JARVIS-ийг саяхан ашигласан"
        if (text or last or now - self.started > self.FRESH) and not a.main_hidden() and idle < self.INPUT:
            return "та компьютер дээрээ ажиллаж байгаа"
        return None

    def blocked(self, quiet=True, then=None):
        """_check-ийг цонхны thread-д ажиллуулна; сул бол then()-ийг тэр дор нь дуудна."""
        box, done = {}, threading.Event()

        def ask():
            if box.get("late"):
                return
            try:
                box["why"] = self._check(quiet)
                if box["why"] is None and then is not None:
                    then()
            except Exception as e:
                self.log(f"auto update check: {e!r}")
                box["why"] = "JARVIS-ийн төлөвийг уншиж чадсангүй"
            done.set()
        self.app.ui(ask)
        if not done.wait(15):
            box["late"] = True
            self.worked = time.time()
            return "асуултын цонх нээлттэй"
        return box["why"]

    # ----- давталт -----
    def loop(self):
        self.ident = threading.get_ident()
        time.sleep(10)
        if not self.on():
            self.app.check_update(False)     # автомат горим унтраалттай: хуучин ёсоор асахдаа нэг удаа асууна
        while not self.app._closing:
            try:
                wait = self.step()
            except Exception as e:
                self.log(f"auto update: {e!r}")
                wait = self.RETRY
            time.sleep(wait)

    def step(self):
        """Нэг алхам. Буцаах: дараагийн алхам хүртэлх секунд."""
        now = time.time()
        if not self.on():
            self.info, self.next = None, 0.0
            return 60
        if now >= self.next:
            try:
                info = self.latest()
            except Exception as e:           # интернэтгүй
                self.log(f"Update check failed: {e}")
                return self.RETRY
            self.next = now + self.CHECK
            if info and not (info["version"] and info["zip_url"] and is_newer(info["version"], self.version)):
                info = None
            if info and info["version"] in load_state(self.base).values():
                self.log(f"auto update: v{info['version']} skipped ({load_state(self.base)})")
                info = None
            if info and (not self.info or self.info["version"] != info["version"]):
                self.since = now
            self.info = info
        if not self.info:
            return 60
        why = self.blocked()
        if why is None:
            return self.install()
        if now - self.since > self.TELL and self.told != self.info["version"]:
            self.told = self.info["version"]
            self.log(f"auto update waiting: {why} {getattr(self, 'work', None)}")
            self.app.update_notice(f"v{self.told} бэлэн боловч {why} тул хүлээж байна. \"shinechle\" гэвэл одоо суулгана.")
        return 3 if now - self.started < self.FRESH else self.POLL

    def install(self):
        if not self.lock.acquire(blocking=False):
            return self.POLL
        info, v, held = self.info, self.info["version"], []
        try:
            fresh = time.time() - self.started < self.FRESH
            self.log(f"auto update: v{self.version} -> v{v}")
            _, backup = install_zip(info["zip_url"], self.base, self.log, confirm=lambda files, saved: held.extend(files),
                                    ready=lambda: self.blocked() is None)
            self.app.update_installed(info, backup, quiet=not fresh)
            self.installed = v
        except NotReady:
            return self.POLL
        except UpdateCancelled:
            self.info = None
            save_state(self.base, held=v)
            self.app.update_notice(f"v{v} гарсан боловч та JARVIS-ийн {', '.join(held[:6])} файлыг өөрөө өөрчилсөн тул дарж суулгасангүй. "
                                   "\"shinechle\" гэвэл асуугаад суулгана, таны хувилбарын хуулбар үлдэнэ.")
            return 60
        except BadVersion as e:
            self.info = None
            save_state(self.base, failed=v)
            self.app.note_gap("crash", f"update v{v}: {e}", "auto update")
            self.app.update_notice(f"v{v} алдаатай байсан тул суулгасангүй, v{self.version} хэвээр ажиллаж байна. Дараагийн хувилбарыг өөрөө суулгана.")
            return 60
        except Exception as e:               # татаж чадсангүй, файл түгжээтэй: дараагийн шалгалтаар дахин оролдоно
            self.info = None
            self.log(f"auto update failed: {e!r}")
            return 60
        finally:
            if self.installed is None:
                self.lock.release()
        while not self.app._closing and self.blocked(quiet=False, then=self.app.restart_updated) is not None:
            time.sleep(5)
        return 60


# ---------- Хөгжүүлэлтэд: known_files.json-ийг шинэчлэх (python jarvis_update.py --known) ----------
def update_known(root):
    """Одоогийн болон main дээр аль хэдийн гарсан файл бүрийн hash-ийг known_files.json-д нэмнэ (хуучныг хасахгүй).
    Өмнөх хувилбарт орхигдсон hash, мөн merge зөрчилтэй known_files.json ч ингэж нөхөгдөнө. Буцаах: нэмсэн (файл, hash)."""
    root = Path(root)
    name = "known_files.json"

    def git(*args):
        return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(root), capture_output=True, check=True).stdout

    known = {}

    def merge(raw):
        for rel, hashes in json.loads(raw).items():
            known.setdefault(rel, set()).update(hashes)

    for ref in ("origin/main", "HEAD"):
        merge(git("show", f"{ref}:{name}"))
    try:
        merge((root / name).read_text(encoding="utf-8"))
    except ValueError:
        pass  # merge зөрчилтэй: хоёр талынх нь дээр уншигдсан
    before = {(rel, h) for rel, hashes in known.items() for h in hashes}
    for rel in git("ls-files", "-z", "--cached", "--others", "--exclude-standard").decode("utf-8").split("\0"):
        if rel and rel != name and (root / rel).is_file():
            known.setdefault(rel, set()).add(_fhash(root / rel))
    for rel in git("ls-tree", "-r", "-z", "--name-only", "origin/main").decode("utf-8").split("\0"):
        if rel and rel != name:
            known.setdefault(rel, set()).add(_hash(git("show", f"origin/main:{rel}")))
    (root / name).write_text(json.dumps({k: sorted(known[k]) for k in sorted(known)}, ensure_ascii=False,
                                        separators=(",", ":")), encoding="utf-8", newline="\n")
    return sorted({(rel, h) for rel, hashes in known.items() for h in hashes} - before)


if __name__ == "__main__":
    if "--known" in sys.argv:
        for item in update_known(Path(__file__).resolve().parent):
            print("+", *item)
    if "--guard" in sys.argv:
        result = guard(Path(__file__).resolve().parent)
        sys.exit(3 if result == "rolled_back" else 0)
