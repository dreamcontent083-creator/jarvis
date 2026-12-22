"""JARVIS-ийг цонхгүй асаана (Windows асахад) эсвэл шинэчлэлтийн дараа дахин асаана. VBScript, консол шаардлагагүй.
  jarvis_start.pyw                         – Windows асахад: нуугдмал (tray) асна
  jarvis_start.pyw --wait-pid N [--visible] – шинэчлэлтийн дараа: хуучин JARVIS (PID N) хаагдтал хүлээгээд асна
run_jarvis.bat-ийн адил: шинэ сан суулгах, шинэчлэлтийн хамгаалалт (guard), унавал дахин оролдоно.
Бүх алхмыг data/startup.log-д бичнэ."""
import hashlib
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW


def log(msg):
    try:
        DATA.mkdir(exist_ok=True)
        with open(DATA / "startup.log", "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] launcher: {msg}\n")
    except OSError:
        pass


CONSOLE = "--console" in sys.argv  # run_jarvis.bat-аас: гаралт консолд харагдана


def run(args, wait=True):
    if CONSOLE:
        p = subprocess.Popen(args, cwd=str(BASE))
        return p.wait() if wait else p
    kw = {"cwd": str(BASE), "creationflags": NO_WINDOW} if os.name == "nt" else {"cwd": str(BASE)}
    err = open(DATA / "startup_err.log", "a", encoding="utf-8")
    p = subprocess.Popen(args, stdout=err, stderr=err, **kw)
    return p.wait() if wait else p


def pid_alive(pid):
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000 | 0x00100000, False, pid)  # QUERY_LIMITED_INFORMATION | SYNCHRONIZE
        if not h:
            return False
        try:
            return k.WaitForSingleObject(h, 0) == 0x102  # WAIT_TIMEOUT: ажилласаар
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def wait_pid(pid, limit=30):
    t0 = time.time()
    while pid_alive(pid) and time.time() - t0 < limit:
        time.sleep(0.3)
    log(f"old JARVIS {pid} {'still running' if pid_alive(pid) else 'exited'} after {time.time() - t0:.1f}s")


def requirements_changed():
    req, stamp = BASE / "requirements.txt", BASE / ".venv" / "req.stamp"
    try:
        h = hashlib.md5(req.read_bytes()).hexdigest()
        return h, (stamp.read_text().strip() if stamp.exists() else "") != h
    except OSError:
        return "", False


def install_requirements(py, show):
    """Шинэчлэлт requirements.txt-ийг өөрчилсөн бол сангуудыг суулгана; дэлгэцэнд жижиг цонх харуулна."""
    h, changed = requirements_changed()
    if not changed:
        return
    log("requirements changed; installing")
    win = None
    if show:
        try:
            import tkinter as tk
            win = tk.Tk()
            win.title("JARVIS")
            win.configure(bg="#0a1420")
            win.attributes("-topmost", True)
            tk.Label(win, text="JARVIS шинэчлэгдэж байна.\nШинэ сангуудыг суулгаж байна, түр хүлээгээрэй...",
                     fg="#7cc8ff", bg="#0a1420", font=("Segoe UI", 12), padx=30, pady=24).pack()
            win.update_idletasks()
            w, hgt = win.winfo_reqwidth(), win.winfo_reqheight()
            win.geometry(f"+{(win.winfo_screenwidth() - w) // 2}+{(win.winfo_screenheight() - hgt) // 2}")
            win.update()
        except Exception as e:
            log(f"progress window failed: {e}")
            win = None
    p = run([str(py), "-m", "pip", "install", "--disable-pip-version-check", "-r", "requirements.txt"], wait=False)
    t0 = time.time()
    while p.poll() is None and time.time() - t0 < 600:
        if win is not None:
            try:
                win.update()
            except Exception:
                win = None
        time.sleep(0.1)
    if p.poll() is None:
        p.kill()
    code = p.returncode
    log(f"pip install -> {code} after {int(time.time() - t0)}s")
    if code == 0 and h:
        try:
            (BASE / ".venv" / "req.stamp").write_text(h)
        except OSError:
            pass
    if win is not None:
        try:
            win.destroy()
        except Exception:
            pass


def main():
    os.chdir(BASE)
    args = sys.argv[1:]
    visible = "--visible" in args
    py = Path(sys.executable)
    if py.name.lower() == "pythonw.exe" and py.with_name("python.exe").exists():
        py = py.with_name("python.exe")  # pip, guard-д консол хувилбар (цонхгүй ажиллуулна)
    pyw = py.with_name("pythonw.exe") if py.name.lower() == "python.exe" else py
    if not pyw.exists() or CONSOLE:
        pyw = py  # консолоос асаасан бол алдаа нь харагдахаар python.exe
    if CONSOLE:
        print("JARVIS asaj baina...")
    log(f"start ({('restart ' if '--wait-pid' in args else '') + ('visible' if visible else 'hidden')}{' console' if CONSOLE else ''}, {pyw})")
    if "--wait-pid" in args:
        try:
            wait_pid(int(args[args.index("--wait-pid") + 1]))
        except (ValueError, IndexError):
            pass
    try:
        install_requirements(py, show=visible)
    except Exception as e:
        log(f"requirements step failed: {e!r}")
    try:
        g = run([str(py), "jarvis_update.py", "--guard"])
        log(f"guard -> {g}")
    except Exception as e:
        log(f"guard failed: {e}")
    main_args = [str(pyw), "main.py"] + ([] if visible else ["--hidden"])
    for attempt in range(1, 4):
        t0 = time.time()
        code = run(main_args)
        log(f"main.py exited with {code} after {int(time.time() - t0)}s (attempt {attempt})")
        if code == 0:
            return 0
        try:
            g = run([str(py), "jarvis_update.py", "--guard"])
            log(f"guard after crash -> {g}")
        except Exception as e:
            log(f"guard failed: {e}")
        time.sleep(3 if visible else 15 * attempt)
    return 1


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    try:
        sys.exit(main() or 0)
    except SystemExit:
        raise
    except Exception as e:
        log(f"launcher crashed: {e!r}")
        sys.exit(1)
