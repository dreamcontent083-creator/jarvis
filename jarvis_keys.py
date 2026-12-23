"""Windows дээр Tk-ийн бичих талбарт монгол гарын ө, ү (Ө, Ү) үсэг "?" болж ирдэг алдааг засна.
Tk товчлуурын тэмдэгтийг системийн ANSI кодын хуудсаар (cp1251-д ө, ү байхгүй) хөрвүүлдэг тул "?" гарна.
Энд товчлуурын кодоос идэвхтэй гарын байрлалаар (ToUnicodeEx) жинхэнэ үсгийг гаргаж оруулна."""
import sys
import tkinter as tk
from tkinter import ttk

TAG = "JarvisMnKeys"
_installed = False


def _real_char(keycode):
    import ctypes
    from ctypes import wintypes
    u32 = ctypes.windll.user32
    state = (ctypes.c_ubyte * 256)()
    if not u32.GetKeyboardState(ctypes.byref(state)):
        return None
    hkl = u32.GetKeyboardLayout(u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), None))
    buf = ctypes.create_unicode_buffer(8)
    scan = u32.MapVirtualKeyExW(keycode, 0, hkl)
    n = u32.ToUnicodeEx(wintypes.UINT(keycode), wintypes.UINT(scan), state, buf, 8, 4, hkl)  # 4: dead-key төлвийг бүү өөрчил
    return buf.value[:n] if n > 0 else None


def _on_key(event):
    ch = event.char
    if ch not in ("?", "") or event.keysym in ("Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L",
                                                 "Alt_R", "BackSpace", "Return", "Tab", "Escape", "Delete"):
        return None
    if event.state & 0x4:  # Ctrl хослол
        return None
    try:
        real = _real_char(event.keycode)
    except Exception:
        return None
    if not real or real == "?" or real.isascii() or not real.isprintable():
        return None
    w = event.widget
    try:
        if isinstance(w, tk.Text):
            if w.tag_ranges("sel"):
                w.delete("sel.first", "sel.last")
            w.insert("insert", real)
            w.see("insert")
        else:
            if w.selection_present():
                w.delete("sel.first", "sel.last")
            w.insert("insert", real)
    except tk.TclError:
        return None
    return "break"


def install(root):
    """Бүх шинэ Entry, ttk.Entry, Text, Combobox талбарт засварыг хэрэглэнэ (root үүссэний дараа, цонх бүтээхээс өмнө)."""
    global _installed
    if sys.platform != "win32" or _installed:
        return
    _installed = True
    root.bind_class(TAG, "<KeyPress>", _on_key)
    for cls in (tk.Entry, ttk.Entry, tk.Text, ttk.Combobox, tk.Spinbox):
        orig = cls.__init__

        def init(self, *a, _orig=orig, **kw):
            _orig(self, *a, **kw)
            try:
                self.bindtags((TAG,) + tuple(self.bindtags()))
            except tk.TclError:
                pass
        cls.__init__ = init
