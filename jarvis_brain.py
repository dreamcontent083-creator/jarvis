"""JARVIS-ийн "тархи": чадвар бүр нэг гэрлийн цэг. Суурь чадварууд ногоон цэнхэр, сурсан чадварууд алтан шар,
JARVIS-тай холбогддог программууд (Word, Blender...) тархины гадна талд цайвар цэнхэр цэгүүд.
Холбоотой чадварууд мэдрэлийн утас шиг шугамаар холбогдоно. Шинэ чадвар сурахад цэг гэрэлтэж гарч ирнэ,
чадвар ажиллах үед тэр цэг асна. Tk Canvas дээр, бүх зүйлийг нэг удаа зураад зөвхөн хэдэн цэгийг хөдөлгөнө.
"""
import hashlib
import math
import random
import tkinter as tk

BG = "#04101a"
CORE = "#33e6bf"
CORE_DIM = "#18705e"
PROGRAM = "#9bd7ff"
PROGRAM_DIM = "#3d6f91"
LEARNED = "#ffc94d"
LEARNED_DIM = "#8a6a20"
LINE = "#0f3a4f"
LINE_HOT = "#2a8fb8"
GLOW = "#2bb8ff"
SULCUS = "#0e3247"
OUTLINE = "#1d5c78"

# Суурь чадварууд: (түлхүүр, нэр, тайлбар, тархины хэсэг)
CORE_SKILLS = [
    ("chat", "Ярилцах", "Монголоор найз шиг ярилцана, яриагаа санана", "frontal"),
    ("mongolian", "Монгол хэл", "Латин, кирилл, хар яриа, товчлолыг ойлгоно", "frontal"),
    ("tutor", "Англи хэлний багш", "Анхан шатны англи хэл заана", "frontal"),
    ("homework", "Хүүхдийн багш", "Хариуг биш, бодох аргыг заана", "frontal"),
    ("plan", "Ухаалаг шийдвэр", "Асуулт, команд хоёрыг ялгана", "frontal"),
    ("voice", "Дуу таних", "\"Жарвис\" гэж дуудахад сонсоно", "temporal"),
    ("speech", "Дуугаар хариулах", "Монгол, англи хоолойгоор уншина", "temporal"),
    ("numbers", "Тоо унших", "Бутархай, нэгж, нөхцөлтэй тоог зөв уншина", "temporal"),
    ("files", "Файл хайх", "Компьютерээс файл, хавтас олно", "parietal"),
    ("read", "Файл унших", "Код, Word, Excel, PDF уншиж тайлбарлана", "parietal"),
    ("office", "Word / Excel", "Баримт, хүснэгт бичнэ, дуугаар бичүүлнэ", "parietal"),
    ("calendar", "Хуваарь", "Google Calendar, хуваарь гаргана", "parietal"),
    ("web", "Интернэт", "Хайлт, вэб сайт нээнэ", "parietal"),
    ("apps", "Програм удирдах", "Програм нээх, нээлттэйг нь олох", "parietal"),
    ("blender", "Blender 3D", "Дүрс, аниме сцен, рендер", "occipital"),
    ("sketchup", "SketchUp", "Планаас эхэлж байшин зурна", "occipital"),
    ("code", "Код горим", "Төслийн уялдааг ойлгож код бичнэ", "occipital"),
    ("test", "Тест хийх", "Програмыг ажиллуулж алдааг тайлбарлана", "occipital"),
    ("learn", "Шинэ чадвар сурах", "Өөрөө код бичиж шинэ чадвар нэмнэ", "center"),
    ("growth", "Өөрийгөө хөгжүүлэх", "Алдаа, дутуугаа тэмдэглэнэ", "center"),
    ("update", "Шинэчлэлт", "GitHub-аас шинэ хувилбар татна", "cerebellum"),
]
# Холбогддог программууд: (түлхүүр, нэр, тайлбар, өнцөг (градус), холбогдох чадварууд)
PROGRAMS = [
    ("prog:word", "Microsoft Word", "Баримт бичнэ, нээлттэй Word-д дуугаар бичүүлнэ", 200, ["office", "read"]),
    ("prog:excel", "Microsoft Excel", "Хүснэгт үүсгэж, уншиж тайлбарлана", 222, ["office", "read"]),
    ("prog:chrome", "Chrome / хөтөч", "Хайлт хийж, вэб сайт нээнэ", 250, ["web", "apps"]),
    ("prog:explorer", "File Explorer", "Файл, хавтас олж нээнэ", 285, ["files", "apps"]),
    ("prog:calendar", "Google Calendar", "Хуваарь, сануулга", 315, ["calendar"]),
    ("prog:github", "GitHub", "Шинэ хувилбар эндээс татна", 25, ["update"]),
    ("prog:blender", "Blender", "3D дүрс, аниме сцен зурна", 345, ["blender"]),
    ("prog:sketchup", "SketchUp", "Байшингийн план, 3D загвар", 5, ["sketchup"]),
    ("prog:vscode", "Python / код", "Код бичиж, тест ажиллуулна", 60, ["code", "test"]),
    ("prog:ai", "Gemini / NVIDIA AI", "JARVIS-ийн бодох хөдөлгүүр", 160, ["chat", "plan", "learn"]),
    ("prog:mic", "Микрофон / чанга яригч", "Сонсож, дуугаар хариулна", 120, ["voice", "speech"]),
]
REGIONS = {"frontal": (0.27, 0.38), "temporal": (0.42, 0.66), "parietal": (0.58, 0.28), "occipital": (0.76, 0.45),
           "center": (0.50, 0.46), "cerebellum": (0.74, 0.76)}
REGION_WORDS = {
    "frontal": ["хэл", "hel", "яри", "yari", "англи", "angli", "багш", "bagsh", "үг", "ug!", "орчуул", "orchuul", "joke", "онигоо"],
    "temporal": ["дуу", "duu", "хөгжим", "music", "радио", "radio", "сонс", "sons", "volume"],
    "parietal": ["файл", "fail", "file", "word", "excel", "цаг", "tsag", "weather", "агаар", "agaar", "ханш", "hansh",
                 "мэдээ", "medee", "news", "хуваарь", "huvaari", "сануул", "sanuul", "web", "интернэт"],
    "occipital": ["зураг", "zurag", "3d", "blender", "sketchup", "код", "kod", "code", "дэлгэц", "screen", "photo", "видео"],
}


def _seed(text):
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16)


def _region_for(meta):
    text = " ".join([meta.get("slug", ""), meta.get("title", ""), meta.get("description", "")] + meta.get("triggers", [])).lower()
    for region, words in REGION_WORDS.items():
        if any(w.rstrip("!") in text for w in words):
            return region
    return "center"


def _mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(x + (y - x) * t):02x}" for x, y in zip(a, b))


class BrainView:
    def __init__(self, master, skills=(), width=900, height=640, on_close=None):
        self.win = tk.Toplevel(master)
        self.win.title("JARVIS - Тархи")
        self.win.configure(bg=BG)
        self.win.resizable(False, False)
        self.W, self.H = width, height
        self.cv = tk.Canvas(self.win, width=width, height=height, bg=BG, highlightthickness=0)
        self.cv.pack()
        self.on_close = on_close
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.nodes = {}  # key -> dict
        self.edges = []  # (k1, k2, line_id)
        self.pulses = []
        self.fading = {}  # шугам -> гэрэл (1..0), аажмаар унтарна
        self.lit_sulci = {}
        self.effects = []
        self.alive = True
        self.t = 0
        self._shape()
        for key, title, desc, region in CORE_SKILLS:
            self._add(key, title, desc, region, learned=False, animate=False)
        for key, title, desc, angle, links in PROGRAMS:
            self._add_program(key, title, desc, angle, links)
        for meta in skills:
            self.add_skill(meta, animate=False)
        self._header()
        self.tip = self.cv.create_text(0, 0, text="", fill="#e8fbff", font=("Segoe UI", 10, "bold"), anchor="w", state="hidden")
        self.tip_bg = self.cv.create_rectangle(0, 0, 0, 0, fill="#0a2535", outline=CORE_DIM, state="hidden")
        self.cv.tag_raise(self.tip)
        self.detail = self.cv.create_text(width / 2, height - 22, text="Цэг дээр хулганаа аваачвал чадварын нэр гарна",
                                          fill="#7fb6c9", font=("Segoe UI", 9))
        self._tick()

    # ---------- тархины хэлбэр ----------
    def _inside(self, x, y):
        # Тархи цонхны дунд хэсэгт багтана, гадна талд нь программууд байрлана
        nx = 0.5 + (x / self.W - 0.5) / 0.74
        ny = 0.5 + (y / self.H - 0.5) / 0.74
        lobes = ((0.50, 0.42, 0.36, 0.27), (0.30, 0.50, 0.20, 0.24), (0.48, 0.60, 0.25, 0.13),
                 (0.72, 0.47, 0.15, 0.21), (0.68, 0.66, 0.13, 0.09))
        return any(((nx - cx) / rx) ** 2 + ((ny - cy) / ry) ** 2 <= 1 for cx, cy, rx, ry in lobes)

    def _outline(self):
        cx, cy = self.W * 0.5, self.H * 0.48
        pts = []
        for i in range(140):
            a = 2 * math.pi * i / 140
            r = 5
            while r < max(self.W, self.H) and self._inside(cx + r * math.cos(a), cy + r * math.sin(a)):
                r += 3
            pts += [cx + (r - 2) * math.cos(a), cy + (r - 2) * math.sin(a)]
        return pts

    def _shape(self):
        pts = self._outline()
        sx = lambda v: (0.5 + (v - 0.5) * 0.74)
        self.cv.create_line(sx(0.60) * self.W, sx(0.62) * self.H, sx(0.63) * self.W, sx(0.86) * self.H,
                            fill="#0b3346", width=16, capstyle="round", tags="stem")
        # Од шиг жижиг гэрлүүд (анивчина)
        rs = random.Random(11)
        self.stars = []
        for _ in range(70):
            x, y = rs.uniform(0, self.W), rs.uniform(60, self.H - 40)
            r = rs.choice((0.8, 1.0, 1.4))
            self.stars.append(self.cv.create_oval(x - r, y - r, x + r, y + r, fill="#14384a", outline="", tags="stars"))
        # Тархины гадна гэрэлтэх хүрээ (давхар зураас, амьсгалах мэт гэрэлтэнэ)
        self.glow = []
        for w, k in ((22, 0.9), (14, 0.8), (8, 0.62), (4, 0.4)):
            self.glow.append((self.cv.create_polygon(pts, fill="", outline=_mix(GLOW, BG, k), width=w, smooth=True,
                                                     tags="glow"), k))
        self.shape_id = self.cv.create_polygon(pts, fill="#061a26", outline=OUTLINE, width=2, smooth=True)
        # HUD маягийн эргэлддэг нумууд
        cx, cy = self.W * 0.5, self.H * 0.47
        rx, ry = self.W * 0.36, self.H * 0.40
        self.arcs = [
            (self.cv.create_arc(cx - rx, cy - ry, cx + rx, cy + ry, start=0, extent=70, style="arc", outline="#145a78",
                                width=2, tags="glow"), 0.9),
            (self.cv.create_arc(cx - rx - 10, cy - ry - 10, cx + rx + 10, cy + ry + 10, start=180, extent=40, style="arc",
                                outline="#0f4660", width=1, tags="glow"), -1.4),
            (self.cv.create_arc(cx - rx + 8, cy - ry + 8, cx + rx - 8, cy + ry - 8, start=90, extent=25, style="arc",
                                outline="#1f7fa6", width=3, tags="glow"), 2.1),
        ]
        self.arc_angles = [0, 180, 90]
        # Нугалаас (sulci) — сул зураасууд
        rnd = random.Random(7)
        self.sulci = []
        for _ in range(48):
            x, y = rnd.uniform(0.18, 0.84) * self.W, rnd.uniform(0.16, 0.8) * self.H
            if not self._inside(x, y):
                continue
            line = [x, y]
            ang = rnd.uniform(0, 2 * math.pi)
            for _ in range(5):
                ang += rnd.uniform(-1.0, 1.0)
                x2, y2 = x + 26 * math.cos(ang), y + 26 * math.sin(ang)
                if not self._inside(x2, y2):
                    break
                line += [x2, y2]
                x, y = x2, y2
            if len(line) >= 6:
                self.sulci.append(self.cv.create_line(line, fill=SULCUS, width=2, smooth=True, tags="sulci"))

    def _restack(self):
        for lid in [e[2] for e in self.edges]:
            self.cv.tag_lower(lid)
        for tag in ("sulci",):
            self.cv.tag_lower(tag)
        self.cv.tag_lower(self.shape_id)
        for tag in ("glow", "stem", "stars"):
            self.cv.tag_lower(tag)

    def _place(self, key, region):
        rnd = random.Random(_seed(key))
        rx, ry = REGIONS.get(region, REGIONS["center"])
        rx, ry = 0.5 + (rx - 0.5) * 0.74, 0.5 + (ry - 0.5) * 0.74
        for spread in (0.07, 0.1, 0.14, 0.2, 0.3):
            for _ in range(40):
                x = (rx + rnd.uniform(-spread, spread)) * self.W
                y = (ry + rnd.uniform(-spread, spread) * 0.8) * self.H
                if self._inside(x, y) and all(math.hypot(x - n["x"], y - n["y"]) > 26 for n in self.nodes.values()):
                    return x, y
        return rx * self.W, ry * self.H

    # ---------- цэг нэмэх ----------
    def _add(self, key, title, desc, region, learned, animate):
        x, y = self._place(key, region)
        color = LEARNED if learned else CORE
        r = 6 if learned else 5
        # Ойрын 2 цэг болон ижил хэсгийн цэгтэй холбоно
        others = sorted((n for n in self.nodes.values() if not n.get("program")),
                        key=lambda n: math.hypot(n["x"] - x, n["y"] - y))
        targets = others[:2] + [n for n in others[2:8] if n["region"] == region][:1]
        for n in targets:
            lid = self.cv.create_line(x, y, n["x"], n["y"], fill=LINE, width=1)
            self.cv.tag_lower(lid)
            self.edges.append((key, n["key"], lid))
        aura = self.cv.create_oval(x - r * 3.4, y - r * 3.4, x + r * 3.4, y + r * 3.4, outline="", fill=_mix(color, BG, 0.9))
        halo = self.cv.create_oval(x - r * 2.2, y - r * 2.2, x + r * 2.2, y + r * 2.2, outline="", fill=_mix(color, BG, 0.72))
        dot = self.cv.create_oval(x - r, y - r, x + r, y + r, fill=color, outline="")
        node = {"key": key, "title": title, "desc": desc, "region": region, "x": x, "y": y, "r": r, "dot": dot,
                "halo": halo, "aura": aura, "color": color, "learned": learned, "phase": random.random() * 6.28}
        self.nodes[key] = node
        for item in (dot, halo):
            self.cv.tag_bind(item, "<Enter>", lambda e, k=key: self._hover(k))
            self.cv.tag_bind(item, "<Leave>", lambda e: self._unhover())
            self.cv.tag_bind(item, "<Button-1>", lambda e, k=key: self._click(k))
        self._restack()
        if animate:
            self.effects.append({"type": "birth", "key": key, "t": 0,
                                 "ring": self.cv.create_oval(x, y, x, y, outline=LEARNED, width=2)})
        return node

    def _add_program(self, key, title, desc, angle, links):
        cx, cy = self.W * 0.5, self.H * 0.48
        a = math.radians(angle)
        r = 5
        while r < max(self.W, self.H) and self._inside(cx + r * math.cos(a), cy + r * math.sin(a)):
            r += 3
        r += 34
        x = min(self.W - 70, max(70, cx + r * math.cos(a)))
        y = min(self.H - 60, max(70, cy + r * math.sin(a)))
        for link in links:
            n = self.nodes.get(link)
            if n:
                lid = self.cv.create_line(x, y, n["x"], n["y"], fill=LINE, width=1, dash=(3, 3))
                self.edges.append((key, link, lid))
        ring = self.cv.create_oval(x - 11, y - 11, x + 11, y + 11, outline=PROGRAM_DIM, width=1)
        aura = self.cv.create_oval(x - 16, y - 16, x + 16, y + 16, outline="", fill=_mix(PROGRAM, BG, 0.9))
        halo = self.cv.create_oval(x - 9, y - 9, x + 9, y + 9, outline="", fill=_mix(PROGRAM, BG, 0.72))
        dot = self.cv.create_oval(x - 5, y - 5, x + 5, y + 5, fill=PROGRAM, outline="")
        anchor = "e" if x < cx else "w"
        self.cv.create_text(x + (-16 if x < cx else 16), y, text=title, anchor=anchor, fill="#a9cfe4", font=("Segoe UI", 8))
        self.nodes[key] = {"key": key, "title": title, "desc": desc, "region": "program", "x": x, "y": y, "r": 5,
                           "dot": dot, "halo": halo, "aura": aura, "ring": ring, "color": PROGRAM, "learned": False, "program": True,
                           "phase": random.random() * 6.28}
        for item in (dot, halo, ring):
            self.cv.tag_bind(item, "<Enter>", lambda e, k=key: self._hover(k))
            self.cv.tag_bind(item, "<Leave>", lambda e: self._unhover())
            self.cv.tag_bind(item, "<Button-1>", lambda e, k=key: self._click(k))
        self._restack()

    def add_skill(self, meta, animate=True):
        key = "skill:" + meta.get("slug", meta.get("name", "x"))
        if key in self.nodes:
            return
        self._add(key, meta.get("title") or meta.get("slug"), meta.get("description", ""), _region_for(meta),
                  learned=True, animate=animate)
        self._header()

    def remove_skill(self, slug):
        key = "skill:" + slug
        node = self.nodes.pop(key, None)
        if not node:
            return
        for item in (node["dot"], node["halo"], node["aura"]):
            self.cv.delete(item)
        for e in [e for e in self.edges if key in e[:2]]:
            self.cv.delete(e[2])
            self.edges.remove(e)
        self._header()

    def _header(self):
        self.cv.delete("header")
        learned = sum(1 for n in self.nodes.values() if n["learned"])
        self.cv.create_text(20, 20, anchor="w", text="JARVIS ТАРХИ", fill="#e8fbff", font=("Consolas", 14, "bold"), tags="header")
        progs = sum(1 for n in self.nodes.values() if n.get("program"))
        self.cv.create_text(20, 42, anchor="w", text=f"{len(self.nodes) - progs} чадвар ({learned} нь сурсан)  ·  {progs} программ",
                            fill="#7fb6c9", font=("Segoe UI", 10), tags="header")
        for i, (color, label, fg) in enumerate([(CORE, "суурь чадвар", "#a6eedc"), (LEARNED, "сурсан чадвар", "#f3dfa8"),
                                                 (PROGRAM, "холбогдсон программ", "#bfe3fa")]):
            y = 16 + i * 18
            self.cv.create_oval(self.W - 190, y - 5, self.W - 180, y + 5, fill=color, outline="", tags="header")
            self.cv.create_text(self.W - 174, y, anchor="w", text=label, fill=fg, font=("Segoe UI", 9), tags="header")

    # ---------- харилцаа ----------
    def _hover(self, key):
        n = self.nodes.get(key)
        if not n:
            return
        right = n["x"] < self.W - 220
        self.cv.itemconfigure(self.tip, text=n["title"], state="normal", anchor="w" if right else "e")
        self.cv.coords(self.tip, n["x"] + (20 if right else -20), n["y"] - 16)
        bx = self.cv.bbox(self.tip)
        self.cv.coords(self.tip_bg, bx[0] - 6, bx[1] - 3, bx[2] + 6, bx[3] + 3)
        self.cv.itemconfigure(self.tip_bg, state="normal")
        self.cv.tag_raise(self.tip_bg)
        self.cv.tag_raise(self.tip)
        self.cv.itemconfigure(self.detail, text=f"{n['title']}: {n['desc']}")

    def _unhover(self):
        self.cv.itemconfigure(self.tip, state="hidden")
        self.cv.itemconfigure(self.tip_bg, state="hidden")

    def _click(self, key):
        self.flash(key)
        self._hover(key)

    def flash(self, key):
        """Чадвар ажиллахад тэр цэг асаж, холбоосоор нь импульс гүйнэ."""
        if key not in self.nodes:
            key = next((k for k in ("skill:" + key, "prog:" + key) if k in self.nodes), None)
        if not key or not self.alive:
            return
        n = self.nodes[key]
        self.effects.append({"type": "flash", "key": key, "t": 0,
                             "ring": self.cv.create_oval(n["x"], n["y"], n["x"], n["y"], outline=n["color"], width=2)})
        for a, b, lid in self.edges:
            if key in (a, b):
                self._pulse(a if b == key else b, key, lid, hot=True, reverse=True)

    # ---------- хөдөлгөөн ----------
    def _pulse(self, a, b, lid, hot=False, reverse=False):
        na, nb = self.nodes.get(a), self.nodes.get(b)
        if not na or not nb:
            return
        if reverse:
            na, nb = nb, na
        col = nb["color"] if hot else "#7fe3ff"
        glow = self.cv.create_oval(0, 0, 0, 0, fill=_mix(col, BG, 0.65), outline="")
        dot = self.cv.create_oval(0, 0, 0, 0, fill="#ffffff" if hot else "#bff3ff", outline="")
        self.pulses.append({"from": na, "to": nb, "t": 0.0, "dot": dot, "glow": glow, "lid": lid, "hot": hot,
                            "speed": 0.07 if hot else 0.03})
        self.cv.itemconfigure(lid, fill=LINE_HOT, width=2 if hot else 1)

    def _tick(self):
        if not self.alive:
            return
        self.t += 1
        # Шинэ импульс (CPU хэмнэхийн тулд нэг зэрэг 6-аас ихгүй)
        if self.edges and len(self.pulses) < 9 and self.t % 4 == 0:
            a, b, lid = random.choice(self.edges)
            self._pulse(a, b, lid)
        for p in self.pulses[:]:
            p["t"] += p["speed"]
            if p["t"] >= 1:
                self.cv.delete(p["dot"])
                self.cv.delete(p["glow"])
                self.fading[p["lid"]] = 1.0
                self.pulses.remove(p)
                n = p["to"]  # хүрсэн цэг нь түр гялсхийнэ
                self.cv.itemconfigure(n["dot"], fill="#ffffff")
                continue
            x = p["from"]["x"] + (p["to"]["x"] - p["from"]["x"]) * p["t"]
            y = p["from"]["y"] + (p["to"]["y"] - p["from"]["y"]) * p["t"]
            self.cv.coords(p["dot"], x - 2.2, y - 2.2, x + 2.2, y + 2.2)
            g = 7 if p["hot"] else 5
            self.cv.coords(p["glow"], x - g, y - g, x + g, y + g)
        # Шугамууд аажмаар унтарна
        for lid, k in list(self.fading.items()):
            k -= 0.12
            if k <= 0 or any(p["lid"] == lid for p in self.pulses):
                del self.fading[lid]
                if not any(p["lid"] == lid for p in self.pulses):
                    self.cv.itemconfigure(lid, fill=LINE, width=1)
            else:
                self.fading[lid] = k
                self.cv.itemconfigure(lid, fill=_mix(LINE, LINE_HOT, k))
        # Цэг бүрийн гэрэл амьсгалах мэт томорч жижгэрнэ
        for n in self.nodes.values():
            s = 0.5 + 0.5 * math.sin(self.t * 0.12 + n["phase"])
            ar = n["r"] * (2.6 + 1.4 * s) if not n.get("program") else 12 + 6 * s
            self.cv.coords(n["aura"], n["x"] - ar, n["y"] - ar, n["x"] + ar, n["y"] + ar)
            if self.t % 2 == 0:
                self.cv.itemconfigure(n["aura"], fill=_mix(n["color"], BG, 0.93 - 0.1 * s))
        # Тархины хүрээ гэрэлтэнэ
        b = 0.5 + 0.5 * math.sin(self.t * 0.07)
        if self.t % 2 == 0:
            for gid, k in self.glow:
                self.cv.itemconfigure(gid, outline=_mix(GLOW, BG, min(0.97, k + 0.08 - 0.16 * b)))
        # Эргэлддэг нумууд
        for i, (aid, speed) in enumerate(self.arcs):
            self.arc_angles[i] = (self.arc_angles[i] + speed) % 360
            self.cv.itemconfigure(aid, start=self.arc_angles[i])
        # Од анивчих, нугалаас гялалзах
        if self.t % 2 == 0 and self.stars:
            st = random.choice(self.stars)
            self.cv.itemconfigure(st, fill=random.choice(("#14384a", "#2b6f8f", "#7fd8ff", "#0d2633")))
        if self.t % 9 == 0 and self.sulci:
            self.lit_sulci[random.choice(self.sulci)] = 1.0
        for sid, k in list(self.lit_sulci.items()):
            k -= 0.06
            if k <= 0:
                del self.lit_sulci[sid]
                self.cv.itemconfigure(sid, fill=SULCUS)
            else:
                self.lit_sulci[sid] = k
                self.cv.itemconfigure(sid, fill=_mix(SULCUS, "#1f86b3", math.sin(k * math.pi)))
        # Цэгүүд аажуухан анивчина
        if self.t % 3 == 0 and self.nodes:
            n = random.choice(list(self.nodes.values()))
            dim = PROGRAM_DIM if n.get("program") else LEARNED_DIM if n["learned"] else CORE_DIM
            self.cv.itemconfigure(n["dot"], fill=_mix(n["color"], dim, random.uniform(0, 0.6)))
        for fx in self.effects[:]:
            fx["t"] += 1
            n = self.nodes.get(fx["key"])
            if not n:
                self.cv.delete(fx["ring"])
                self.effects.remove(fx)
                continue
            life = 30 if fx["type"] == "birth" else 22
            k = fx["t"] / life
            rad = n["r"] + (40 if fx["type"] == "birth" else 26) * k
            self.cv.coords(fx["ring"], n["x"] - rad, n["y"] - rad, n["x"] + rad, n["y"] + rad)
            self.cv.itemconfigure(fx["ring"], outline=_mix(n["color"], BG, k))
            if fx["type"] == "birth":
                s = min(1.0, k * 2)
                r = n["r"] * s
                self.cv.coords(n["dot"], n["x"] - r, n["y"] - r, n["x"] + r, n["y"] + r)
            else:
                self.cv.itemconfigure(n["dot"], fill="#ffffff" if k < 0.5 else n["color"])
            if fx["t"] >= life:
                self.cv.delete(fx["ring"])
                self.effects.remove(fx)
        self.win.after(50, self._tick)

    def close(self):
        self.alive = False
        try:
            self.win.destroy()
        finally:
            if self.on_close:
                self.on_close()
