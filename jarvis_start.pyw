"""JARVIS-ийг цонхгүй (нуугдмал) асаана — Windows асахад ашиглана. VBScript, консол шаардлагагүй (pythonw).
run_jarvis.bat-ийн адил: шинэчлэлтийн хамгаалалт (guard), унавал хуучин хувилбараар дахин асаана.
Бүх алхмыг data/startup.log-д бичнэ."""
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


def run(args, wait=True):
    kw = {"cwd": str(BASE), "creationflags": NO_WINDOW} if os.name == "nt" else {"cwd": str(BASE)}
    err = open(DATA / "startup_err.log", "a", encoding="utf-8")
    p = subprocess.Popen(args, stdout=err, stderr=err, **kw)
    return p.wait() if wait else p


def main():
    os.chdir(BASE)
    py = Path(sys.executable)
    pyw = py.with_name("pythonw.exe") if py.name.lower() == "python.exe" else py
    if not pyw.exists():
        pyw = py
    log(f"start ({pyw})")
    try:
        g = run([str(py), "jarvis_update.py", "--guard"])
        log(f"guard -> {g}")
    except Exception as e:
        log(f"guard failed: {e}")
    for attempt in range(1, 4):
        t0 = time.time()
        code = run([str(pyw), "main.py", "--hidden"])
        log(f"main.py exited with {code} after {int(time.time() - t0)}s (attempt {attempt})")
        if code == 0:
            return
        try:
            g = run([str(py), "jarvis_update.py", "--guard"])
            log(f"guard after crash -> {g}")
        except Exception as e:
            log(f"guard failed: {e}")
        time.sleep(15 * attempt)  # нэвтэрсний дараа сүлжээ/дуу бэлэн болтол хүлээгээд дахин оролдоно


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    try:
        main()
    except Exception as e:
        log(f"launcher crashed: {e!r}")
