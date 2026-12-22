"""Windows дээр ажиллаж буй програмыг шалгах, цонхыг нь урд гаргах."""
import csv
import io
import os
import subprocess

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# Командын нэр -> процессын .exe нэр
PROCESS_NAMES = {
    "chrome": "chrome.exe",
    "blender": "blender.exe",
    "notepad": "notepad.exe",
    "calculator": "CalculatorApp.exe",
    "paint": "mspaint.exe",
    "word": "WINWORD.EXE",
    "excel": "EXCEL.EXE",
    "powerpoint": "POWERPNT.EXE",
    "sketchup": "SketchUp.exe",
    "autocad": "acad.exe",
    "photoshop": "Photoshop.exe",
}


def running_pids(exe_name):
    """Тухайн нэртэй процессуудын PID жагсаалт (tasklist ашиглана)."""
    if os.name != "nt":
        return []
    try:
        out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {exe_name}", "/FO", "CSV", "/NH"],
                             capture_output=True, text=True, errors="replace", timeout=10,
                             creationflags=NO_WINDOW).stdout
    except Exception:
        return []
    pids = []
    for row in csv.reader(io.StringIO(out)):
        if len(row) >= 2 and row[0].lower() == exe_name.lower():
            try:
                pids.append(int(row[1]))
            except ValueError:
                pass
    return pids


def is_running(name):
    exe = PROCESS_NAMES.get(name, name if name.lower().endswith(".exe") else name + ".exe")
    return bool(running_pids(exe))


def focus_program(name):
    """Ажиллаж буй програмын үндсэн цонхыг сэргээж урд гаргана. Амжилттай бол True."""
    exe = PROCESS_NAMES.get(name, name + ".exe")
    pids = set(running_pids(exe))
    if not pids:
        return False
    try:
        import win32con
        import win32gui
        import win32process
    except ImportError:
        return True  # pywin32 байхгүй ч програм нээлттэй байна
    found = []

    def callback(hwnd, _):
        if win32gui.IsWindowVisible(hwnd) and win32gui.GetWindowText(hwnd):
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if pid in pids:
                found.append(hwnd)
        return True

    win32gui.EnumWindows(callback, None)
    if not found:
        return True
    hwnd = found[0]
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        # Windows зөвхөн идэвхтэй програмд урд гаргахыг зөвшөөрдөг тул Alt товчийг дарж тойрно
        try:
            import win32api
            win32api.keybd_event(0x12, 0, 0, 0)
            win32api.keybd_event(0x12, 0, 2, 0)
        except Exception:
            pass
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        pass
    return True
