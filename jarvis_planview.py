"""JARVIS: планыг батлах цонх. Дэлгэцэнд үргэлж багтана: товч, бичих талбар доод талд тогтмол, зураг цонхондоо
тохирч жижгэрнэ, шалгалтын урт жагсаалт дотроо гүйлгэгдэнэ (scroll). AutoCAD, SketchUp-ийн бүх план хэрэглэнэ.
"""
import tkinter as tk
from tkinter import ttk

BG, FG = "#04101a", "#c6e8f3"
MARGIN = 100            # цонхны гарчиг, Windows-ийн taskbar-т үлдээх зай (px, 100% томруулалтад)
IMAGE_SHARE = 0.62      # зураг, бичгийн хуваах өндрөөс зурагт ногдох дээд хэсэг


def window_size(screen_w, screen_h, scale, img_w, img_h):
    """Цонхны (өргөн, өндөр): дэлгэцээс хэтрэхгүй, том дэлгэцэнд зургаа бүрэн харуулна."""
    h = max(300, screen_h - int(MARGIN * min(scale, 1.5)))
    w = min(screen_w - 40, max(int(760 * scale), int(h * 0.55 * img_w / max(1, img_h)) + 40))
    return max(400, w), h


def open_window(root, title, image_path, text, hint, draw_label, on_close):
    """Цонхыг нээнэ. Хаагдахад on_close(('draw'|'change'|'cancel'|'noop', текст эсвэл None)) дуудна."""
    from PIL import Image, ImageTk
    with Image.open(image_path) as im:
        img = im.convert("RGB")
    win = tk.Toplevel(root)
    win.title(title)
    win.configure(bg=BG)
    scale = max(1.0, float(win.tk.call("tk", "scaling")) / (96 / 72))
    w, h = window_size(win.winfo_screenwidth(), win.winfo_screenheight(), scale, img.width, img.height)
    win.geometry(f"{w}x{h}+{max(0, (win.winfo_screenwidth() - w) // 2)}+10")

    def close(v):
        win.destroy()
        on_close(v)
    # доод хэсгийг эхэлж байрлуулна: цонх хичнээн намхан ч товч харагдана
    bottom = tk.Frame(win, bg=BG)
    bottom.pack(side="bottom", fill="x", padx=12, pady=(6, 10))
    row = tk.Frame(bottom, bg=BG)
    row.pack(side="bottom", fill="x", pady=(6, 0))
    entry = ttk.Entry(bottom, font=("Segoe UI", 11))
    entry.pack(side="bottom", fill="x")
    tip = tk.Label(bottom, text=hint, bg=BG, fg="#8fb8c8", font=("Segoe UI", 9), justify="left", wraplength=w - 30)
    tip.pack(side="bottom", anchor="w", pady=(0, 4))

    def change():
        s = entry.get().strip()
        close(("change", s) if s else ("noop", None))
    draw = ttk.Button(row, text=draw_label, command=lambda: close(("draw", None)))
    draw.pack(side="right", padx=(6, 0))
    edit = ttk.Button(row, text="✏ Өөрчлөх", command=change)
    edit.pack(side="right", padx=6)
    cancel = ttk.Button(row, text="✖ Цуцлах", command=lambda: close(("cancel", None)))
    cancel.pack(side="right")
    entry.bind("<Return>", lambda e: entry.get().strip() and change())

    body = tk.Frame(win, bg=BG)
    body.pack(side="top", fill="both", expand=True, padx=12, pady=(10, 0))
    body.pack_propagate(False)
    pic = tk.Label(body, bg=BG, bd=0)
    pic.pack(side="top")
    box = tk.Frame(body, bg=BG)
    box.pack(side="top", fill="both", expand=True, pady=(8, 0))
    bar = ttk.Scrollbar(box, orient="vertical")
    bar.pack(side="right", fill="y")
    txt = tk.Text(box, wrap="word", height=1, bg="#071826", fg=FG, font=("Segoe UI", 10), relief="flat", padx=8, pady=6,
                  highlightthickness=0, yscrollcommand=bar.set, cursor="arrow")
    txt.pack(side="left", fill="both", expand=True)
    bar.configure(command=txt.yview)
    txt.insert("1.0", text)
    txt.configure(state="disabled")
    state = {"size": None}

    def fit(event=None):
        """Зургийг цонхны одоогийн хэмжээнд тааруулна."""
        bw, bh = body.winfo_width(), body.winfo_height()
        if bw < 50 or bh < 50:
            return
        r = min(1.0, bw / img.width, bh * IMAGE_SHARE / img.height)
        size = (max(1, int(img.width * r)), max(1, int(img.height * r)))
        if size != state["size"]:
            state["size"] = size
            photo = ImageTk.PhotoImage(img.resize(size, Image.LANCZOS), master=win)
            pic.configure(image=photo)
            pic.image = photo
        tip.configure(wraplength=max(200, bw - 10))
    body.bind("<Configure>", fit)

    def wheel(e):
        if e.widget is not txt:                 # бичиг дээр Tk өөрөө гүйлгэдэг; зураг дээр хулганы дугуй мөн бичгийг гүйлгэнэ
            txt.yview_scroll(-3 if e.delta > 0 else 3, "units")
    win.bind("<MouseWheel>", wheel)
    for key, n in (("<Prior>", -1), ("<Next>", 1)):
        win.bind(key, lambda e, n=n: txt.yview_scroll(n, "pages"))
    win.protocol("WM_DELETE_WINDOW", lambda: close(("cancel", None)))
    win.lift()
    win.focus_force()
    win.parts = {"draw": draw, "edit": edit, "cancel": cancel, "entry": entry, "text": txt, "pic": pic}
    return win
