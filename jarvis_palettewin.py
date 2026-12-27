"""JARVIS: өнгө, материалын зохицлыг гараар оруулах цонх (jarvis_palette). Хэсэг бүрд материалаа сонгож, өнгийг нь кодоор, өнгөний самбараас, эсвэл зураг дээр дарж авна."""
import tkinter as tk
from tkinter import colorchooser, filedialog, ttk

import jarvis_harmony as HM
import jarvis_palette as P

BG, DARK, FG, DIM = "#0b2030", "#0d2638", "#e4f6fc", "#9ab7c5"
NONE = "сонгоогүй"
VIEW = (440, 470)


def _light(hx):
    return HM.lch(hx)[0] > 0.6


class Window:
    """done(parts, нэр, өрөө | None, хэрэглэх эсэх). clip() → PIL зураг | None. look(PIL зураг, cb(parts, алдаа)): AI-аар таниулна, None бол товч гарахгүй."""

    def __init__(self, root, done, clip, look=None, parts=None, room=None, image=None, name="", home=True, plan=True):
        from PIL import Image, ImageTk
        self.Image, self.ImageTk = Image, ImageTk
        self.done, self.clip, self.look, self.rows, self.pic, self.photo, self.active = done, clip, look, {}, None, None, None
        w = self.win = tk.Toplevel(root)
        w.title("JARVIS - өнгө, материалын зохицол")
        w.configure(bg=BG)
        tk.Label(w, text="Хэсэг бүрд материалаа сонгоно, хэрэггүйг нь хоосон үлдээнэ. Өнгийг нь авах бол хэсгээ дараад зураг дээр дарна.", fg="#c6e8f3", bg=BG).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 8))
        left = tk.Frame(w, bg=BG)
        left.grid(row=1, column=0, sticky="n", padx=(16, 8))
        self.canvas = tk.Canvas(left, width=VIEW[0], height=VIEW[1], bg=DARK, highlightthickness=0, cursor="tcross")
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.drop)
        bar = tk.Frame(left, bg=BG)
        bar.pack(fill="x", pady=8)
        ttk.Button(bar, text="Хуулсан зураг", command=self.paste).pack(side="left")
        ttk.Button(bar, text="Зураг нээх", command=self.open).pack(side="left", padx=6)
        if look:
            self.ai = ttk.Button(bar, text="Материалыг таниул", command=self.read)
            self.ai.pack(side="left")
        right = tk.Frame(w, bg=BG)
        right.grid(row=1, column=1, sticky="n", padx=(8, 16))
        for i, part in enumerate(P.PARTS):
            self._row(right, i, part)
        form = tk.Frame(right, bg=BG)
        form.grid(row=len(P.PARTS), column=0, columnspan=4, sticky="we", pady=(12, 0))
        tk.Label(form, text="Нэр:", fg="#c6e8f3", bg=BG).grid(row=0, column=0, sticky="w")
        self.name = tk.StringVar(value=name)
        ttk.Entry(form, textvariable=self.name, width=38).grid(row=0, column=1, sticky="we", padx=8, pady=3)
        self.rooms = {HM.ROOM_MN[z].capitalize(): z for z in (("kitchen", "living", "bedroom", "dining", "manager", "all") if home else ("all",))}
        self.room = tk.StringVar(value=next((n for n, z in self.rooms.items() if z == room), next(iter(self.rooms))))
        tk.Label(form, text="Хаана:", fg="#c6e8f3", bg=BG).grid(row=1, column=0, sticky="w")
        ttk.Combobox(form, textvariable=self.room, values=list(self.rooms), state="readonly", width=24).grid(row=1, column=1, sticky="w", padx=8, pady=3)
        self.info = tk.StringVar()
        tk.Label(w, textvariable=self.info, fg="#ffb37a", bg=BG, wraplength=900, justify="left").grid(row=2, column=0, columnspan=2, sticky="w", padx=16)
        foot = tk.Frame(w, bg=BG)
        foot.grid(row=3, column=0, columnspan=2, sticky="e", padx=16, pady=(6, 14))
        ttk.Button(foot, text="Болих", command=w.destroy).pack(side="right")
        ttk.Button(foot, text="Зөвхөн хадгалах", command=lambda: self.finish(False)).pack(side="right", padx=6)
        if plan:
            ttk.Button(foot, text="Хадгалаад зурагт хэрэглэх", command=lambda: self.finish(True)).pack(side="right")
        self.fill(parts or {})
        self.select("front")
        if image is not None:
            self.show(image)
        else:
            self._hint()
        w.lift()

    def _hint(self):
        self.canvas.create_text(VIEW[0] / 2, VIEW[1] / 2, text="Зураг заавал биш.\n\nТаалагдсан зураг дээрээ баруун товч,\n\"Copy image\" дараад \"Хуулсан зураг\" дарна.", fill=DIM, justify="center", font=("Segoe UI", 11))

    def _row(self, box, i, part):
        names = {n.capitalize(): (k, m) for k, m, n in P.choices(part)}
        mark = tk.Label(box, text="  ", bg=BG, width=1)
        mark.grid(row=i, column=0, sticky="ns", pady=4)
        lab = tk.Label(box, text=P.PARTS[part].capitalize(), fg=FG, bg=BG, font=("Segoe UI", 10), width=17, anchor="w", cursor="hand2")
        lab.grid(row=i, column=1, sticky="w", pady=4)
        var = tk.StringVar(value=NONE)
        cb = ttk.Combobox(box, textvariable=var, values=[NONE, *names], state="readonly", width=25)
        cb.grid(row=i, column=2, padx=6)
        chip = tk.Button(box, text="", width=10, relief="flat", bg=DARK, activebackground=DARK, font=("Consolas", 10), command=lambda: self.choose(part))
        chip.grid(row=i, column=3, ipady=3)
        self.rows[part] = {"names": names, "var": var, "chip": chip, "mark": mark, "p": None}
        lab.bind("<Button-1>", lambda e: self.select(part))
        cb.bind("<<ComboboxSelected>>", lambda e: self.pick(part))
        cb.bind("<Button-1>", lambda e: self.select(part), add="+")

    def select(self, part):
        self.active = part
        for k, r in self.rows.items():
            r["mark"].configure(bg="#54d8ff" if k == part else BG)

    def pick(self, part):
        """Жагсаалтаас материал сонгосон: үндсэн өнгөөрөө. Лак, даавууны төрлийг солиход өнгө нь үлдэнэ."""
        r = self.rows[part]
        got, old = r["names"].get(r["var"].get()), r["p"]
        self.put(part, P.item(*got, old["c"] if old and old["k"] == got[0] and got[0] in ("lacquer", "cloth", "paint") else None) if got else None)
        self.select(part)

    def put(self, part, p):
        r = self.rows[part]
        r["p"] = p
        r["var"].set(next((n for n, km in r["names"].items() if p and km == (p["k"], p["m"])), NONE))
        bg = "#" + p["c"] if p else DARK
        fg = "#1a1a1a" if p and _light(p["c"]) else FG
        r["chip"].configure(bg=bg, activebackground=bg, fg=fg, activeforeground=fg, text="#" + p["c"] if p else "өнгө")

    def tint(self, part, hx):
        """Хэсгийн өнгийг солино. Материалаа сонгоогүй бол хамгийн түгээмлийг нь авна."""
        old = self.rows[part]["p"]
        k, m = (old["k"], old["m"]) if old else next(iter(self.rows[part]["names"].values()))
        self.put(part, P.item(k, m, hx))

    def choose(self, part):
        self.select(part)
        old = self.rows[part]["p"]
        hx = colorchooser.askcolor("#" + (old["c"] if old else "C2AB92"), parent=self.win, title=P.PARTS[part].capitalize())[1]
        if hx:
            self.tint(part, hx)

    def fill(self, parts):
        for part in self.rows:
            self.put(part, parts.get(part))

    def show(self, im):
        im = im.convert("RGB")
        im.thumbnail(VIEW, self.Image.LANCZOS)
        self.pic, self.photo = im, self.ImageTk.PhotoImage(im, master=self.win)
        self.canvas.delete("all")
        self.canvas.create_image(VIEW[0] // 2, VIEW[1] // 2, image=self.photo)
        self.info.set("")

    def drop(self, e):
        """Дарсан цэгийн орчмын дундаж өнгө (судал, бичвэрт хууртахгүй)."""
        if self.pic is None:
            return
        x, y = e.x - (VIEW[0] - self.pic.width) // 2, e.y - (VIEW[1] - self.pic.height) // 2
        if not (0 <= x < self.pic.width and 0 <= y < self.pic.height):
            return
        spot = self.pic.crop((max(0, x - 6), max(0, y - 6), min(self.pic.width, x + 7), min(self.pic.height, y + 7))).resize((1, 1), self.Image.BOX).getpixel((0, 0))
        self.tint(self.active, "%02X%02X%02X" % spot)
        ks = list(self.rows)
        self.select(ks[min(len(ks) - 1, ks.index(self.active) + 1)])

    def paste(self):
        im = self.clip()
        if im is None:
            self.info.set("Хуулсан зураг алга. Зураг дээрээ баруун товч дараад \"Copy image\" гэж сонгоорой.")
        else:
            self.show(im)

    def open(self):
        path = filedialog.askopenfilename(parent=self.win, title="Зургаа сонгоно уу", filetypes=[("Зураг", "*.png *.jpg *.jpeg *.webp *.bmp")])
        if path:
            try:
                with self.Image.open(path) as im:
                    self.show(im)
            except OSError:
                self.info.set("Энэ зургийг нээж чадсангүй.")

    def read(self):
        if self.pic is None:
            self.info.set("Эхлээд зургаа оруулаарай.")
            return
        self.ai.configure(state="disabled")
        self.info.set("Зургийг уншиж байна...")

        def got(parts, why=""):
            if not self.win.winfo_exists():
                return
            self.ai.configure(state="normal")
            if parts:
                self.fill(parts)
            self.info.set("Таньсан нь дээр. Буруу бол засаад хадгална." if parts else why or "Материалыг таньж чадсангүй. Хэсгээ сонгоод зураг дээр дарж өнгийг нь авч болно.")
        self.look(self.pic, got)

    def finish(self, use):
        parts = {k: r["p"] for k, r in self.rows.items() if r["p"]}
        if not parts:
            self.info.set("Ядаж нэг материал сонгоорой.")
            return
        self.win.destroy()
        self.done(parts, self.name.get().strip(), self.rooms[self.room.get()], use)
