"""JARVIS шинэчлэгч.

Тохиргооны "update_repo" (жишээ нь "owner/jarvis") GitHub репозиторийн хамгийн сүүлийн Release-ийг шалгана.
Шинэ хувилбар байвал хэрэглэгчээс зөвшөөрөл аваад .zip-ийг татаж, програмын хавтсанд хуулна.
data\\ (тохиргоо, түлхүүр) болон .venv\\ хавтсанд хүрэхгүй. Хуучин файлуудыг backup\\ хавтсанд хадгална.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

PROTECTED = {"data", ".venv", "backup", "__pycache__", ".git"}
MARKER = "update_pending.json"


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
        notes = str(commit.get("commit", {}).get("message", "")).split("\n\n")[0][:800]
    except Exception:
        pass
    src = _get(f"https://raw.githubusercontent.com/{repo}/{sha}/main.py", timeout)
    m = re.search(r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']', src, re.M)
    if not m:
        return None
    return {"version": m.group(1), "zip_url": f"https://codeload.github.com/{repo}/zip/{sha}",
            "notes": notes, "page": f"https://github.com/{repo}"}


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


def _fhash(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:20]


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


def install_zip(zip_url, app_dir, log=print, timeout=120, python=None, confirm=None):
    """Татаж, шалгаж, хуулна. Шинэ хувилбар --selftest-ээ давахгүй бол шууд буцаана.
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
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup, n = app_dir / "backup" / stamp, 1
        while backup.exists():  # нэг секундэд хоёр удаа шинэчилсэн ч backup дарагдахгүй
            n += 1
            backup = app_dir / "backup" / f"{stamp}_{n}"
        backup.mkdir(parents=True)
        count, added = 0, []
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
        (backup / "added_files.json").write_text(json.dumps(added), encoding="utf-8")
        log(f"Update installed: {count} files, backup at {backup}")
        # Шинэ хувилбар импорт хийгдэж чадах эсэхийг шалгана (цонх нээхгүй)
        ok, out = selftest(app_dir, python)
        if not ok:
            rollback(app_dir, backup, log)
            raise RuntimeError("Шинэ хувилбар шалгалтад унасан тул хуучин хувилбарыг сэргээлээ:\n" + out[-600:])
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


if __name__ == "__main__":
    if "--guard" in sys.argv:
        result = guard(Path(__file__).resolve().parent)
        sys.exit(3 if result == "rolled_back" else 0)
