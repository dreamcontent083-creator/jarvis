"""JARVIS-ийн "тархи". Чадвар, программ бүр нэртэй гэрлийн цэг: суурь чадварууд ягаан (тархины ар тал),
сурсан чадварууд улбар шар (орой), холбогдсон программууд цайвар цэнхэр (урд тал). Шинэ чадвар сурах бүрт нэг цэг
гэрэлтэн нэмэгдэнэ, чадвар ажиллахад цэг нь асна. Хоёр харагдацтай: неон (хажуу тал) ба 3D эргэлддэг цэгэн тархи.
"""
import hashlib
import math
import random
import time
import tkinter as tk

BG = "#04101a"
CORE = "#ff4fae"
CORE_DIM = "#7a2453"
PROGRAM = "#7cc8ff"
PROGRAM_DIM = "#3d6f91"
LEARNED = "#ffb13b"
LEARNED_DIM = "#87561a"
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


# Тархины хэсгүүдийн 3D төв (x: урд(+)/хойд(-), y: дээш(+), z: зүүн/баруун)
REGIONS3D = {"frontal": (0.75, 0.15), "temporal": (0.05, -0.35), "parietal": (-0.1, 0.5), "occipital": (-0.8, 0.1),
             "center": (0.0, 0.1), "cerebellum": (-0.7, -0.55)}


def _brain_surface(n, rnd):
    """Тархины гадаргуу дээрх цэгүүд: хоёр тархины хагас, дундаа ховилтой, доор нь бага тархи, иш."""
    pts = []
    while len(pts) < n:
        u, v = rnd.uniform(-1, 1), rnd.uniform(0, 2 * math.pi)
        s = math.sqrt(1 - u * u)
        x, y, z = s * math.cos(v), u, s * math.sin(v)
        kind = rnd.random()
        if kind < 0.84:  # их тархи
            X, Y, Z = 1.25 * x, 0.82 * y, 0.95 * z
            if Y < -0.35:  # ёроол хавтгай
                Y = -0.35 + (Y + 0.35) * 0.35
            if X > 0.6 and Y < 0:  # духны дэлбэн доошоо бага зэрэг
                Y -= 0.08
            if -0.2 < X < 0.6 and Y < -0.25:  # чамархайн дэлбэн
                Y -= 0.12
            Z += 0.07 if Z >= 0 else -0.07  # хоёр хагасын хооронд ховил
            if abs(Z) < 0.2 and Y > 0.3:
                continue
        elif kind < 0.95:  # бага тархи
            X, Y, Z = -0.75 + 0.38 * x, -0.62 + 0.22 * y, 0.6 * z
        else:  # иш
            t = rnd.random()
            X, Y, Z = -0.25 + 0.1 * x - 0.1 * t, -0.45 - 0.55 * t, 0.12 * z
        pts.append([X, Y, Z])
    return pts


def _compact_header(cv, W, H, state):
    label, col = NeonBrain.STATE_TEXT.get(state, NeonBrain.STATE_TEXT["idle"])
    cv.create_text(14, 12, anchor="nw", text="JARVIS", fill="#e8f6ff", font=("Segoe UI", 13, "bold"), tags="header")
    cv.create_text(14, 36, anchor="nw", text="● " + label, fill=col, font=("Consolas", 9, "bold"), tags="header")
    clock = cv.create_text(14, 56, anchor="nw", text=time.strftime("%H:%M:%S\n%Y-%m-%d"), fill="#6fb6cf",
                           font=("Consolas", 9), tags="header")
    cv.create_text(W - 12, H - 10, anchor="se", fill="#3f7f99", font=("Consolas", 8),
                   text="давхар дарж томруулна  •  VOICE • AI • PC CONTROL", tags="header")
    return clock


class Brain3D:
    """3D цэгэн тархи: хулганаар чирж эргүүлнэ, дугуйгаар томруулна, өөрөө аажуухан эргэлдэнэ."""

    def __init__(self, win, skills=(), width=940, height=680, on_toggle=None, compact=False):
        self.win = win
        self.on_toggle = on_toggle
        self.compact = compact  # True: гол цонхны HUD-д багтсан хөнгөн хувилбар
        self.state = "idle"
        self.W, self.H = width, height
        self.cv = tk.Canvas(self.win, width=width, height=height, bg=BG, highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.alive = True
        self.t = 0
        self.yaw, self.pitch, self.zoom = math.pi - 0.25, -0.12, (1.35 if compact else 1.0)
        self.auto = 0.006
        self._drag = None
        self._idle_until = 0
        self.nodes, self.edges, self.pulses, self.effects = {}, [], [], []
        self.fading = {}
        rnd = random.Random(5)
        # Од
        self.stars = []
        for _ in range(90):
            x, y, r = rnd.uniform(0, width), rnd.uniform(0, height), rnd.choice((0.7, 1.0, 1.4))
            self.stars.append(self.cv.create_oval(x - r, y - r, x + r, y + r, fill="#12334a", outline=""))
        # HUD нумууд
        self.arcs = []
        for k, (ext, w, col, sp) in enumerate(((70, 2, "#145a78", 0.6), (40, 1, "#0f4660", -1.0), (25, 3, "#1f7fa6", 1.5))):
            self.arcs.append([self.cv.create_arc(0, 0, 1, 1, start=k * 90, extent=ext, style="arc", outline=col, width=w),
                              k * 90.0, sp, 1.0 + k * 0.04])
        # Тархины гадаргуу (цэгэн үүл)
        self.cloud = _brain_surface(300 if compact else 520, rnd)
        self.cloud_ids = [self.cv.create_oval(0, 0, 0, 0, fill="#1a5a78", outline="") for _ in self.cloud]
        self.cloud_tw = {}
        self.cloud_col = {cid: region_color(0.05 + (1.25 - p[0]) / 2.5 * 0.9, 0.08 + (0.82 - p[1]) / 1.9 * 0.9)
                          for p, cid in zip(self.cloud, self.cloud_ids)}
        for key, title, desc, region in CORE_SKILLS:
            self._add(key, title, desc, region, learned=False, animate=False)
        for key, title, desc, angle, links in PROGRAMS:
            self._add_program(key, title, desc, angle, links)
        for meta in skills:
            self.add_skill(meta, animate=False)
        self.tip_bg = self.cv.create_rectangle(0, 0, 0, 0, fill="#0a2535", outline=CORE_DIM, state="hidden")
        self.tip = self.cv.create_text(0, 0, text="", fill="#e8fbff", font=("Segoe UI", 10, "bold"), state="hidden")
        self.hover = None
        self.detail = self.cv.create_text(width / 2, height - 20, fill="#7fb6c9", font=("Segoe UI", 9),
                                          text="Чирж эргүүлнэ · дугуйгаар томруулна · цэг дээр дарвал тайлбар гарна",
                                          state="hidden" if compact else "normal")
        self._header()
        if compact:
            self.cv.bind("<Double-Button-1>", lambda e: self.on_toggle and self.on_toggle())
            self.cv.bind("<ButtonPress-1>", self._press)
            self.cv.bind("<B1-Motion>", self._move)
            self.cv.bind("<ButtonRelease-1>", lambda e: setattr(self, "_drag", None))
            self._tick()
            return
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<B1-Motion>", self._move)
        self.cv.bind("<ButtonRelease-1>", lambda e: setattr(self, "_drag", None))
        self.cv.bind("<MouseWheel>", lambda e: self._zoom(1 if e.delta > 0 else -1))
        self.cv.bind("<Button-4>", lambda e: self._zoom(1))
        self.cv.bind("<Button-5>", lambda e: self._zoom(-1))
        self.cv.bind("<Configure>", self._resize)
        self._tick()

    # ---------- 3D ----------
    def _project(self, p):
        x, y, z = p
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        x, z = x * cy - z * sy, x * sy + z * cy
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        y, z = y * cp - z * sp, y * sp + z * cp
        f = 4.0 / (4.0 + z)
        s = min(self.W, self.H) * 0.3 * self.zoom * f
        return self.W / 2 + x * s, self.H / 2 + 10 - y * s, z, f

    def _resize(self, e):
        if e.width > 50 and e.height > 50:
            self.W, self.H = e.width, e.height
            self.cv.coords(self.detail, self.W / 2, self.H - 20)
            self._header()

    def _press(self, e):
        self._drag = (e.x, e.y)
        self._idle_until = self.t + 80

    def _move(self, e):
        if self._drag:
            dx, dy = e.x - self._drag[0], e.y - self._drag[1]
            self.yaw += dx * 0.01
            self.pitch = max(-1.3, min(1.3, self.pitch + dy * 0.01))
            self._drag = (e.x, e.y)
            self._idle_until = self.t + 80

    def _zoom(self, d):
        self.zoom = max(0.5, min(2.6, self.zoom * (1.1 if d > 0 else 1 / 1.1)))

    # ---------- цэгүүд ----------
    def _place(self, key, region):
        rnd = random.Random(_seed(key))
        rx, ry = REGIONS3D.get(region, REGIONS3D["center"])
        for spread in (0.25, 0.35, 0.5, 0.7):
            for _ in range(40):
                p = (rx + rnd.uniform(-spread, spread), ry + rnd.uniform(-spread, spread) * 0.7,
                     rnd.choice((-1, 1)) * rnd.uniform(0.15, 0.7))
                inside = (p[0] / 1.15) ** 2 + (p[1] / 0.72) ** 2 + (p[2] / 0.85) ** 2 <= 1
                if inside and all(math.dist(p, n["p"]) > 0.22 for n in self.nodes.values()):
                    return list(p)
        return [rx, ry, 0.3]

    def _make(self, key, title, desc, region, p, color, r, learned=False, program=False):
        aura = self.cv.create_oval(0, 0, 0, 0, outline=_mix(color, BG, 0.4), fill="")
        halo = self.cv.create_oval(0, 0, 0, 0, outline="", fill=_mix(color, BG, 0.3))
        dot = self.cv.create_oval(0, 0, 0, 0, fill=_mix(color, "#ffffff", 0.6), outline="")
        label = self.cv.create_text(0, 0, text=title, fill="#a9cfe4", font=("Segoe UI", 7 if self.compact else 8)) \
            if program else None
        n = {"key": key, "title": title, "desc": desc, "region": region, "p": p, "r": r, "dot": dot, "halo": halo,
             "aura": aura, "label": label, "color": color, "learned": learned, "program": program,
             "phase": random.random() * 6.28, "scale": 1.0, "sx": 0, "sy": 0, "z": 0}
        self.nodes[key] = n
        for item in (dot, halo, aura):
            self.cv.tag_bind(item, "<Enter>", lambda e, k=key: self._hover(k))
            self.cv.tag_bind(item, "<Leave>", lambda e: self._unhover())
            self.cv.tag_bind(item, "<Button-1>", lambda e, k=key: self._click(k))
        return n

    def _link(self, a, b, dashed=False):
        lid = self.cv.create_line(0, 0, 0, 0, fill=LINE, width=1, dash=(3, 3) if dashed else ())
        self.edges.append((a, b, lid))

    def _add(self, key, title, desc, region, learned, animate):
        p = self._place(key, region)
        others = sorted((n for n in self.nodes.values() if not n["program"]), key=lambda n: math.dist(n["p"], p))
        targets = others[:2] + [n for n in others[2:8] if n["region"] == region][:1]
        n = self._make(key, title, desc, region, p, LEARNED if learned else CORE, 6 if learned else 5, learned=learned)
        for o in targets:
            self._link(key, o["key"])
        if animate:
            n["scale"] = 0.0
            self.effects.append({"type": "birth", "key": key, "t": 0,
                                 "ring": self.cv.create_oval(0, 0, 0, 0, outline=LEARNED, width=2)})
        return n

    def _add_program(self, key, title, desc, angle, links):
        a = math.radians(angle)
        elev = 0.35 * math.sin(a * 3)
        p = [1.55 * math.cos(a), elev + 0.1, 1.4 * math.sin(a)]
        self._make(key, title, desc, "program", p, PROGRAM, 5, program=True)
        for link in links:
            if link in self.nodes:
                self._link(key, link, dashed=True)

    def add_skill(self, meta, animate=True):
        key = "skill:" + meta.get("slug", meta.get("name", "x"))
        if key in self.nodes:
            return
        self._add(key, meta.get("title") or meta.get("slug"), meta.get("description", ""), _region_for(meta),
                  learned=True, animate=animate)
        self._header()

    def remove_skill(self, slug):
        key = "skill:" + slug
        n = self.nodes.pop(key, None)
        if not n:
            return
        for item in (n["dot"], n["halo"], n["aura"]):
            self.cv.delete(item)
        for e in [e for e in self.edges if key in e[:2]]:
            self.cv.delete(e[2])
            self.edges.remove(e)
        self._header()

    def set_state(self, state):
        self.state = state
        if self.compact:
            self._header()

    def _header(self):
        self.cv.delete("header")
        if self.compact:
            self.clock = _compact_header(self.cv, self.W, self.H, self.state)
            return
        learned = sum(1 for n in self.nodes.values() if n["learned"])
        progs = sum(1 for n in self.nodes.values() if n["program"])
        self.cv.create_text(20, 20, anchor="w", text="JARVIS ТАРХИ  3D", fill="#e8fbff", font=("Consolas", 14, "bold"), tags="header")
        _toggle_button(self.cv, self.W, "◐ Неон харагдац", self.on_toggle)
        self.cv.create_text(20, 42, anchor="w", fill="#7fb6c9", font=("Segoe UI", 10), tags="header",
                            text=f"{len(self.nodes) - progs} чадвар ({learned} нь сурсан)  ·  {progs} программ")
        for i, (color, label, fg) in enumerate([(CORE, "суурь чадвар", "#a6eedc"), (LEARNED, "сурсан чадвар", "#f3dfa8"),
                                                 (PROGRAM, "холбогдсон программ", "#bfe3fa")]):
            y = 16 + i * 18
            self.cv.create_oval(self.W - 190, y - 5, self.W - 180, y + 5, fill=color, outline="", tags="header")
            self.cv.create_text(self.W - 174, y, anchor="w", text=label, fill=fg, font=("Segoe UI", 9), tags="header")

    # ---------- харилцаа ----------
    def _hover(self, key):
        if key in self.nodes:
            self.hover = key
            n = self.nodes[key]
            self.cv.itemconfigure(self.detail, text=f"{n['title']}: {n['desc']}")

    def _unhover(self):
        self.hover = None

    def _click(self, key):
        self._idle_until = self.t + 60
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
                             "ring": self.cv.create_oval(0, 0, 0, 0, outline=n["color"], width=2)})
        for a, b, lid in self.edges:
            if key in (a, b):
                self._pulse(key, b if a == key else a, lid, hot=True)

    def _pulse(self, a, b, lid, hot=False):
        if a not in self.nodes or b not in self.nodes:
            return
        col = self.nodes[b]["color"] if hot else "#7fe3ff"
        glow = self.cv.create_oval(0, 0, 0, 0, fill=_mix(col, BG, 0.6), outline="")
        dot = self.cv.create_oval(0, 0, 0, 0, fill="#ffffff" if hot else "#bff3ff", outline="")
        self.pulses.append({"a": a, "b": b, "t": 0.0, "dot": dot, "glow": glow, "lid": lid, "hot": hot,
                            "speed": 0.07 if hot else 0.028})

    # ---------- хөдөлгөөн ----------
    def _schedule(self):
        """Кадрын хурдыг компьютерт тааруулна: хоцорвол аажмаар удаашруулж, хэт удаан бол зогсоно."""
        now = time.perf_counter()
        last = getattr(self, "_last_tick", None)
        base = 80 if (self.compact or self.state == "idle") else 50
        interval = getattr(self, "_interval", base)
        if last is not None:
            lag = (now - last) * 1000 - interval  # зурах, бусад ажил хэр удсан
            if lag > interval * 0.5:
                interval = min(400, interval * 1.5)
            elif lag < interval * 0.15:
                interval = max(base, interval * 0.95)
        self._interval = interval
        self._last_tick = now
        if interval >= 400:
            self._slow = getattr(self, "_slow", 0) + 1
            if self._slow > 8:  # компьютер даахгүй байна: хөдөлгөөнийг зогсоож, хөдөлгөөнгүй зураг үлдээнэ
                self.alive = False
                return
        else:
            self._slow = 0
        self.win.after(int(interval), self._tick)

    def _tick(self):
        if not self.alive:
            return
        try:
            if not self.cv.winfo_viewable():  # цонх нуугдсан/жижигрүүлсэн үед зурахгүй
                self._last_tick = None
                self.win.after(500, self._tick)
                return
        except tk.TclError:
            return
        self.t += 1
        if self.t > self._idle_until and not self._drag:
            self.yaw += self.auto
        cx, cy = self.W / 2, self.H / 2 + 10
        # Нумууд
        R = min(self.W, self.H) * 0.44 * self.zoom
        for arc in self.arcs:
            arc[1] = (arc[1] + arc[2]) % 360
            r = R * arc[3]
            self.cv.coords(arc[0], cx - r, cy - r * 0.8, cx + r, cy + r * 0.8)
            self.cv.itemconfigure(arc[0], start=arc[1])
        # Гадаргуугийн цэгүүд: ойрх нь тод, хол нь бүдэг
        for p, cid in zip(self.cloud, self.cloud_ids):
            x, y, z, f = self._project(p)
            r = (2.3 if self.compact else 2.0) * f * self.zoom ** 0.5
            self.cv.coords(cid, x - r, y - r, x + r, y + r)
        if self.t % 3 == 1:
            for p, cid in zip(self.cloud, self.cloud_ids):
                z = self._project(p)[2]
                k = min(1, max(0, (z + 1.2) / 2.4))
                if cid not in self.cloud_tw:
                    self.cv.itemconfigure(cid, fill=_mix(self.cloud_col[cid], BG, 0.05 + 0.6 * k))
        if self.t % 2 == 0:
            cid = random.choice(self.cloud_ids)
            self.cloud_tw[cid] = 1.0
        for cid, k in list(self.cloud_tw.items()):
            k -= 0.08
            if k <= 0:
                del self.cloud_tw[cid]
            else:
                self.cloud_tw[cid] = k
                self.cv.itemconfigure(cid, fill=_mix(self.cloud_col[cid], "#ffffff", math.sin(k * math.pi) * 0.8))
        # Цэгүүд
        for n in self.nodes.values():
            n["sx"], n["sy"], n["z"], f = self._project(n["p"])
            s = 0.5 + 0.5 * math.sin(self.t * 0.12 + n["phase"])
            r = n["r"] * f * self.zoom ** 0.6 * n["scale"] * (0.6 if self.compact else 1)
            x, y = n["sx"], n["sy"]
            self.cv.coords(n["dot"], x - r, y - r, x + r, y + r)
            hr, ar = r * 1.7, r * (2.4 + 1.0 * s)
            self.cv.coords(n["halo"], x - hr, y - hr, x + hr, y + hr)
            self.cv.coords(n["aura"], x - ar, y - ar, x + ar, y + ar)
            if n["label"]:
                self.cv.coords(n["label"], x, y + r + 12)
        if self.t % 4 == 0:  # ойрх цэгүүд урд талд
            for n in sorted(self.nodes.values(), key=lambda n: -n["z"]):
                k = min(0.75, max(0, (n["z"] + 0.6) / 2.6))
                self.cv.itemconfigure(n["halo"], fill=_mix(n["color"], BG, 0.2 + k * 0.6))
                self.cv.itemconfigure(n["aura"], outline=_mix(n["color"], BG, 0.35 + k * 0.5))
                for item in (n["aura"], n["halo"], n["dot"]) + ((n["label"],) if n["label"] else ()):
                    self.cv.tag_raise(item)
        # Шугамууд
        for a, b, lid in self.edges:
            na, nb = self.nodes.get(a), self.nodes.get(b)
            if na and nb:
                self.cv.coords(lid, na["sx"], na["sy"], nb["sx"], nb["sy"])
        for lid, k in list(self.fading.items()):
            k -= 0.1
            if k <= 0:
                del self.fading[lid]
                self.cv.itemconfigure(lid, fill=LINE, width=1)
            else:
                self.fading[lid] = k
                self.cv.itemconfigure(lid, fill=_mix(LINE, LINE_HOT, k))
        # Импульсууд
        if self.compact and self.t % 20 == 0:
            self.cv.itemconfigure(self.clock, text=time.strftime("%H:%M:%S\n%Y-%m-%d"))
        if self.state == "speaking" and self.t % 8 == 0 and self.nodes:
            self.flash(random.choice(list(self.nodes)))
        busy = {"idle": 4, "listening": 2, "thinking": 1, "speaking": 2, "dictating": 2}.get(self.state, 4)
        if self.edges and len(self.pulses) < (10 if busy == 4 else 24) and self.t % busy == 0:
            a, b, lid = random.choice(self.edges)
            self._pulse(a, b, lid) if random.random() < 0.5 else self._pulse(b, a, lid)
        for p in self.pulses[:]:
            p["t"] += p["speed"]
            na, nb = self.nodes.get(p["a"]), self.nodes.get(p["b"])
            if p["t"] >= 1 or not na or not nb:
                self.cv.delete(p["dot"])
                self.cv.delete(p["glow"])
                self.fading[p["lid"]] = 1.0
                self.pulses.remove(p)
                if nb:
                    self.cv.itemconfigure(nb["dot"], fill="#ffffff")
                continue
            self.cv.itemconfigure(p["lid"], fill=LINE_HOT, width=2 if p["hot"] else 1)
            x = na["sx"] + (nb["sx"] - na["sx"]) * p["t"]
            y = na["sy"] + (nb["sy"] - na["sy"]) * p["t"]
            g = 7 if p["hot"] else 4.5
            self.cv.coords(p["glow"], x - g, y - g, x + g, y + g)
            self.cv.coords(p["dot"], x - 2, y - 2, x + 2, y + 2)
            self.cv.tag_raise(p["glow"])
            self.cv.tag_raise(p["dot"])
        # Цэгийн өнгө аажуухан анивчина
        if self.nodes:
            n = random.choice(list(self.nodes.values()))
            dim = PROGRAM_DIM if n["program"] else LEARNED_DIM if n["learned"] else CORE_DIM
            self.cv.itemconfigure(n["dot"], fill=_mix(n["color"], dim, random.uniform(0, 0.5)))
            if self.t % 5 == 0:
                for m in self.nodes.values():
                    if self.cv.itemcget(m["dot"], "fill") == "#ffffff":
                        self.cv.itemconfigure(m["dot"], fill=m["color"])
        # Төрөх, гялсхийх
        for fx in self.effects[:]:
            fx["t"] += 1
            n = self.nodes.get(fx["key"])
            life = 34 if fx["type"] == "birth" else 22
            if not n or fx["t"] >= life:
                self.cv.delete(fx["ring"])
                self.effects.remove(fx)
                if n:
                    n["scale"] = 1.0
                    self.cv.itemconfigure(n["dot"], fill=n["color"])
                continue
            k = fx["t"] / life
            rad = n["r"] + (46 if fx["type"] == "birth" else 28) * k
            self.cv.coords(fx["ring"], n["sx"] - rad, n["sy"] - rad, n["sx"] + rad, n["sy"] + rad)
            self.cv.itemconfigure(fx["ring"], outline=_mix(n["color"], BG, k))
            self.cv.tag_raise(fx["ring"])
            if fx["type"] == "birth":
                n["scale"] = min(1.0, k * 2) * (1 + 0.5 * math.sin(min(1.0, k * 2) * math.pi))
            else:
                self.cv.itemconfigure(n["dot"], fill="#ffffff" if k < 0.5 else n["color"])
        # Ганц нэг од анивчина
        if self.t % 2 == 0:
            self.cv.itemconfigure(random.choice(self.stars), fill=random.choice(("#12334a", "#2b6f8f", "#7fd8ff", "#0d2633")))
        # Хулгана дээрх цэгийн нэр
        if self.hover and self.hover in self.nodes:
            n = self.nodes[self.hover]
            right = n["sx"] < self.W - 220
            self.cv.itemconfigure(self.tip, text=n["title"], state="normal", anchor="w" if right else "e")
            self.cv.coords(self.tip, n["sx"] + (18 if right else -18), n["sy"] - 16)
            bx = self.cv.bbox(self.tip)
            self.cv.coords(self.tip_bg, bx[0] - 6, bx[1] - 3, bx[2] + 6, bx[3] + 3)
            self.cv.itemconfigure(self.tip_bg, state="normal")
            self.cv.tag_raise(self.tip_bg)
            self.cv.tag_raise(self.tip)
        else:
            self.cv.itemconfigure(self.tip, state="hidden")
            self.cv.itemconfigure(self.tip_bg, state="hidden")
        self.cv.tag_raise("header")
        # Гол цонхонд хүлээж байх үед кадр цөөн (CPU хэмнэнэ)
        self._schedule()

    def stop(self):
        self.alive = False
        self.cv.destroy()


# ---------- Видеон дээрх шиг неон тархи (хажуу тал) ----------
# Тархины хэлбэр 0..1 координатаар (урд тал нь зүүн гар талд)
CEREBRUM = [(0.05, 0.56), (0.035, 0.44), (0.07, 0.30), (0.15, 0.18), (0.27, 0.09), (0.41, 0.045), (0.56, 0.05),
            (0.70, 0.10), (0.82, 0.19), (0.91, 0.31), (0.955, 0.44), (0.94, 0.56), (0.88, 0.635), (0.79, 0.655),
            (0.70, 0.655), (0.62, 0.69), (0.53, 0.76), (0.42, 0.80), (0.33, 0.785), (0.27, 0.73), (0.25, 0.665),
            (0.17, 0.655), (0.10, 0.625)]
CEREBELLUM = (0.775, 0.745, 0.135, 0.085)  # төв x, y, радиус x, y
STEM = [(0.59, 0.72), (0.645, 0.72), (0.65, 0.82), (0.665, 0.92), (0.625, 0.94), (0.605, 0.83)]
SULCI = [[(0.27, 0.64), (0.38, 0.57), (0.50, 0.52), (0.62, 0.50)],          # хажуугийн ховил
         [(0.52, 0.06), (0.49, 0.20), (0.45, 0.33), (0.42, 0.47)],          # төвийн ховил
         [(0.80, 0.18), (0.78, 0.30), (0.82, 0.42)],
         [(0.20, 0.25), (0.30, 0.22), (0.38, 0.28)],
         [(0.62, 0.20), (0.68, 0.32), (0.66, 0.42)]]
# Хэсэг бүрийн өнгө (видеон дээрх шиг): урд цэнхэр, орой улбар шар, ар ягаан, бага тархи нил, иш улаан шар
REGION_ANCHORS = [((0.10, 0.45), "#2a7bff"), ((0.24, 0.20), "#35a4ff"), ((0.22, 0.60), "#2f8cff"),
                  ((0.46, 0.14), "#ff9a2e"), ((0.46, 0.42), "#ffb03a"), ((0.42, 0.70), "#ff7a3a"),
                  ((0.74, 0.22), "#ff3f8e"), ((0.86, 0.46), "#e43fe0"), ((0.66, 0.55), "#ff4fae"),
                  ((0.78, 0.75), "#8a52ff"), ((0.63, 0.90), "#ff5a36")]


def region_color(nx, ny):
    """Тархины 0..1 байрлалын өнгө (ойрын өнгөнүүдийг зөөлөн холино)."""
    tot, acc = 0.0, [0.0, 0.0, 0.0]
    for (ax, ay), col in REGION_ANCHORS:
        w = 1.0 / ((nx - ax) ** 2 + (ny - ay) ** 2 + 0.002) ** 2
        tot += w
        for i, k in enumerate((1, 3, 5)):
            acc[i] += w * int(col[k:k + 2], 16)
    return "#" + "".join(f"{int(v / tot):02x}" for v in acc)


def _catmull(points, closed=True, steps=10):
    pts = points[:]
    out = []
    n = len(pts)
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0, p1 = pts[(i - 1) % n] if closed or i > 0 else pts[0], pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else pts[-1]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1)))
    if not closed:
        out.append(pts[-1])
    return out


def _toggle_button(cv, W, text, cmd):
    if not cmd:
        return
    x1, y1 = W - 200, 66
    cv.create_rectangle(x1, y1, x1 + 180, y1 + 26, fill="#0c1a2c", outline="#2a5f8f", tags=("header", "toggle"))
    cv.create_text(x1 + 90, y1 + 13, text=text, fill="#cfe9ff", font=("Segoe UI", 9, "bold"), tags=("header", "toggle"))
    cv.tag_bind("toggle", "<Button-1>", lambda e: cmd())


class NeonBrain:
    """Хажуугаас харсан неон тархи: олон жижиг цэг, нягт тор, гэрэлтсэн хүрээ, ард нь гэрлийн урсгал.
    Чадвар, программ бүр нэртэй том "төв" цэг. Чирж хөдөлгөнө, дугуйгаар томруулна."""

    BG_RGB = (3, 6, 16)

    def __init__(self, win, skills=(), width=940, height=680, on_toggle=None, compact=False):
        self.win, self.W, self.H, self.on_toggle = win, width, height, on_toggle
        self.compact = compact  # True: гол цонхны HUD-д багтсан жижиг хувилбар
        self.state = "idle"
        self.cv = tk.Canvas(win, width=width, height=height, bg="#030610", highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.alive, self.t = True, 0
        # Тархины хайрцаг (дэлгэцийн пиксел, томруулаагүй үед)
        if compact:
            self.bh = (height - 12) / 0.9
            self.bw = self.bh * 600 / 520
            self.by = 6 - 0.045 * self.bh
            self.bx = width * 0.40 - self.bw / 2
        else:
            self.bx, self.by, self.bw, self.bh = 40, 78, 600, 520
        self.f = self.bh / 520
        self.zoom, self.ox, self.oy = 1.0, 0.0, 0.0
        self.nodes, self.edges, self.pulses, self.effects, self.sparks = {}, [], [], [], []
        self.fans = {}
        self.hover = None
        self.label_cycle = []
        self._drag = None
        rnd = random.Random(21)
        self._mask_poly = [self._to_px(p) for p in _catmull(CEREBRUM)]
        self.points = self._sample_points(rnd)
        self.streams = self._make_streams(rnd)
        self._render_background()
        self.bg_item = self.cv.create_image(0, 0, anchor="nw", image=self.bg_photo, tags="bgimg")
        # Гэрлийн урсгалын хөдөлгөөнт цэгүүд
        self.flow = []
        for _ in range(34):
            g = self.cv.create_oval(0, 0, 0, 0, fill="#1f5fb0", outline="")
            d = self.cv.create_oval(0, 0, 0, 0, fill="#bfe6ff", outline="")
            self.flow.append({"s": rnd.randrange(len(self.streams)), "t": rnd.random(), "v": rnd.uniform(0.006, 0.014),
                              "g": g, "d": d})
        for _ in range(26):
            self.sparks.append({"id": self.cv.create_oval(0, 0, 0, 0, fill="", outline=""), "k": 0, "p": None})
        for key, title, desc, region in CORE_SKILLS:
            self._add_hub(key, title, desc, "core")
        for key, title, desc, angle, links in PROGRAMS:
            self._add_hub(key, title, desc, "program", links=links)
        for meta in skills:
            self.add_skill(meta, animate=False)
        self.tip_bg = self.cv.create_polygon(0, 0, 0, 0, fill="#0b1324", outline="#3a5b8a", smooth=True, state="hidden")
        self.tip = self.cv.create_text(0, 0, text="", fill="#ffffff", font=("Segoe UI", 10, "bold"), state="hidden")
        self.detail = self.cv.create_text(width / 2, height - 18, fill="#8fb3d9", font=("Segoe UI", 9),
                                          text="Чирж хөдөлгөнө · дугуйгаар томруулна · цэг дээр дарвал тайлбар гарна",
                                          state="hidden" if compact else "normal")
        self._header()
        if compact:
            self.cv.bind("<Double-Button-1>", lambda e: self.on_toggle and self.on_toggle())
            self._tick()
            return
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<B1-Motion>", self._move)
        self.cv.bind("<ButtonRelease-1>", lambda e: setattr(self, "_drag", None))
        self.cv.bind("<MouseWheel>", lambda e: self._zoom_at(e.x, e.y, 1 if e.delta > 0 else -1))
        self.cv.bind("<Button-4>", lambda e: self._zoom_at(e.x, e.y, 1))
        self.cv.bind("<Button-5>", lambda e: self._zoom_at(e.x, e.y, -1))
        self._tick()

    # ---------- геометр ----------
    def _to_px(self, p):
        return (self.bx + p[0] * self.bw, self.by + p[1] * self.bh)

    def _norm(self, x, y):
        return ((x - self.bx) / self.bw, (y - self.by) / self.bh)

    def _inside(self, x, y):
        nx, ny = self._norm(x, y)
        cx, cy, rx, ry = CEREBELLUM
        if ((nx - cx) / rx) ** 2 + ((ny - cy) / ry) ** 2 <= 1:
            return "cerebellum"
        if self._in_poly(x, y, self._mask_poly):
            return "cerebrum"
        if self._in_poly(nx, ny, STEM):
            return "stem"
        return None

    @staticmethod
    def _in_poly(x, y, poly):
        inside = False
        j = len(poly) - 1
        for i in range(len(poly)):
            xi, yi = poly[i]
            xj, yj = poly[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi:
                inside = not inside
            j = i
        return inside

    def _sample_points(self, rnd):
        pts = []
        step = max(10, int(17 * self.f))
        for gy in range(int(self.by), int(self.by + self.bh), step):
            for gx in range(int(self.bx), int(self.bx + self.bw), step):
                x, y = gx + rnd.uniform(-6, 6), gy + rnd.uniform(-6, 6)
                part = self._inside(x, y)
                if part:
                    nx, ny = self._norm(x, y)
                    pts.append({"x": x, "y": y, "c": region_color(nx, ny), "r": rnd.choice((1.2, 1.6, 2.0, 2.6))})
        return pts

    def _neighbors(self, max_d=None, k=3):
        max_d = max_d or 30 * self.f
        grid = {}
        for i, p in enumerate(self.points):
            grid.setdefault((int(p["x"] // max_d), int(p["y"] // max_d)), []).append(i)
        pairs = set()
        for i, p in enumerate(self.points):
            gx, gy = int(p["x"] // max_d), int(p["y"] // max_d)
            cand = []
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for j in grid.get((gx + dx, gy + dy), ()):
                        if j != i:
                            d = math.hypot(self.points[j]["x"] - p["x"], self.points[j]["y"] - p["y"])
                            if d <= max_d:
                                cand.append((d, j))
            for d, j in sorted(cand)[:k]:
                pairs.add((min(i, j), max(i, j)))
        return pairs

    def _make_streams(self, rnd):
        streams = []
        for _ in range(30):
            sx, sy = self._to_px((rnd.uniform(0.78, 0.93), rnd.uniform(0.50, 0.66)))
            ex, ey = self.W + rnd.uniform(0, 120), self.H * rnd.uniform(0.80, 1.05)
            c1 = (sx + rnd.uniform(40, 120), sy + rnd.uniform(-10, 40))
            c2 = (ex - rnd.uniform(120, 260), ey - rnd.uniform(60, 160))
            pts = []
            for i in range(41):
                t = i / 40
                a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
                pts.append((a * sx + b * c1[0] + c * c2[0] + d * ex, a * sy + b * c1[1] + c * c2[1] + d * ey))
            streams.append(pts)
        return streams

    # ---------- арын зураг (Pillow, нэг удаа) ----------
    def _render_background(self):
        from PIL import Image, ImageDraw, ImageFilter, ImageChops
        S = 1.5
        W, H = int(self.W * S), int(self.H * S)
        rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
        dim = lambda c, k: tuple(int(v * k) for v in rgb(c))
        glow = Image.new("RGB", (W, H), (0, 0, 0))
        sharp = Image.new("RGB", (W, H), (0, 0, 0))
        g, s = ImageDraw.Draw(glow), ImageDraw.Draw(sharp)
        # Гэрлийн урсгал
        for st in self.streams:
            for i in range(len(st) - 1):
                k = 0.85 * (1 - i / len(st)) ** 1.3
                a, b = (st[i][0] * S, st[i][1] * S), (st[i + 1][0] * S, st[i + 1][1] * S)
                g.line([a, b], fill=dim("#2f7dff", k), width=4)
                s.line([a, b], fill=dim("#7cc4ff", k * 0.7), width=1)
        # Тор
        for i, j in self._neighbors():
            p, q = self.points[i], self.points[j]
            col = dim(p["c"], 0.42)
            s.line([(p["x"] * S, p["y"] * S), (q["x"] * S, q["y"] * S)], fill=col, width=1)
        # Ховилууд
        for line in SULCI:
            pts = [(x * S, y * S) for x, y in (self._to_px(p) for p in _catmull(line, closed=False, steps=8))]
            g.line(pts, fill=dim("#5a6cff", 0.5), width=6)
            s.line(pts, fill=dim("#9fb4ff", 0.35), width=2)
        # Цэгүүд
        for p in self.points:
            x, y, r = p["x"] * S, p["y"] * S, p["r"] * S
            g.ellipse([x - r * 2.6, y - r * 2.6, x + r * 2.6, y + r * 2.6], fill=dim(p["c"], 0.8))
            s.ellipse([x - r, y - r, x + r, y + r], fill=tuple(min(255, int(v * 0.75 + 70)) for v in rgb(p["c"])))
        # Гэрэлтсэн хүрээ: их тархи, бага тархи, иш
        outlines = [self._mask_poly + [self._mask_poly[0]]]
        cx, cy, rx, ry = CEREBELLUM
        outlines.append([self._to_px((cx + rx * math.cos(a / 40 * 6.283), cy + ry * math.sin(a / 40 * 6.283)))
                         for a in range(41)])
        outlines.append([self._to_px(p) for p in _catmull(STEM, steps=6)] + [self._to_px(STEM[0])])
        for idx, poly in enumerate(outlines):
            for i in range(len(poly) - 1):
                (x1, y1), (x2, y2) = poly[i], poly[i + 1]
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                if idx > 0 and self._in_poly(mx, my, self._mask_poly):
                    continue  # бага тархи, ишний хүрээ их тархины дотор зурагдахгүй
                if idx == 2 and self._inside(mx, my) == "cerebellum":
                    continue
                col = region_color(*self._norm((x1 + x2) / 2, (y1 + y2) / 2))
                a, b = (x1 * S, y1 * S), (x2 * S, y2 * S)
                g.line([a, b], fill=rgb(col), width=int(16 * S))
                s.line([a, b], fill=tuple(min(255, v + 90) for v in rgb(col)), width=int(2.4 * S))
        glow_big = glow.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(5)).resize((W, H))
        glow_small = glow.filter(ImageFilter.GaussianBlur(3))
        base = Image.new("RGB", (W, H), self.BG_RGB)
        # Хойд талын бүдэг гэрэл (виньетка)
        halo = Image.new("RGB", (W // 8, H // 8), (0, 0, 0))
        ImageDraw.Draw(halo).ellipse([W // 8 * 0.05, H // 8 * 0.1, W // 8 * 0.72, H // 8 * 0.95], fill=(10, 22, 52))
        halo = halo.filter(ImageFilter.GaussianBlur(6)).resize((W, H))
        img = ImageChops.add(base, halo)
        img = ImageChops.add(img, ImageChops.multiply(glow_big, Image.new("RGB", (W, H), (150, 150, 150))))
        img = ImageChops.add(img, ImageChops.multiply(glow_small, Image.new("RGB", (W, H), (110, 110, 110))))
        img = ImageChops.lighter(img, sharp)
        # Од
        d = ImageDraw.Draw(img)
        rs = random.Random(4)
        for _ in range(160):
            x, y = rs.uniform(0, W), rs.uniform(0, H)
            if not self._inside(x / S, y / S):
                v = rs.randint(25, 70)
                d.point((x, y), fill=(v, v + 10, v + 35))
        self.bg_full = img
        self._apply_zoom_image()

    def _apply_zoom_image(self):
        from PIL import Image, ImageTk
        w, h = max(1, int(self.W * self.zoom)), max(1, int(self.H * self.zoom))
        self.bg_photo = ImageTk.PhotoImage(self.bg_full.resize((w, h), Image.BILINEAR))
        if hasattr(self, "bg_item"):
            self.cv.itemconfigure(self.bg_item, image=self.bg_photo)
            self.cv.coords(self.bg_item, self.ox, self.oy)

    # ---------- харах цонх (чирэх, томруулах) ----------
    def S(self, x, y):
        return self.ox + x * self.zoom, self.oy + y * self.zoom

    def _press(self, e):
        self._drag = (e.x, e.y)

    def _move(self, e):
        if self._drag:
            dx, dy = e.x - self._drag[0], e.y - self._drag[1]
            self._drag = (e.x, e.y)
            self.ox += dx
            self.oy += dy
            self.cv.move("world", dx, dy)
            self.cv.move(self.bg_item, dx, dy)

    def _zoom_at(self, x, y, d):
        f = 1.15 if d > 0 else 1 / 1.15
        nz = max(0.6, min(2.8, self.zoom * f))
        f = nz / self.zoom
        if abs(f - 1) < 1e-3:
            return
        self.zoom = nz
        self.ox = x + (self.ox - x) * f
        self.oy = y + (self.oy - y) * f
        self.cv.scale("world", x, y, f, f)
        self._apply_zoom_image()
        self.cv.tag_lower(self.bg_item)

    # ---------- төв цэгүүд ----------
    def _zone(self, kind, nx, ny):
        if kind == "program":
            return nx < 0.30 and 0.16 < ny < 0.66
        if kind == "learned":
            return 0.33 < nx < 0.62 and 0.10 < ny < 0.50
        return (nx > 0.60 and 0.12 < ny < 0.62) or (0.34 < nx < 0.62 and 0.50 < ny < 0.74)

    def _spot(self, key, kind):
        rnd = random.Random(_seed(key))
        for min_d in [d * self.f for d in (58, 50, 42, 34, 26, 20)]:
            for _ in range(300):
                x = rnd.uniform(self.bx + 25, self.bx + self.bw - 25)
                y = rnd.uniform(self.by + 25, self.by + self.bh * 0.8)
                nx, ny = self._norm(x, y)
                if (self._zone(kind, nx, ny) and self._inside(x, y) == "cerebrum" and
                        all(math.hypot(x - n["x"], y - n["y"]) > min_d for n in self.nodes.values())):
                    return x, y
        return self.bx + self.bw * 0.5, self.by + self.bh * 0.4

    def _add_hub(self, key, title, desc, kind, links=(), animate=False):
        x, y = self._spot(key, kind)
        color = {"program": PROGRAM, "learned": LEARNED}.get(kind, CORE)
        n = {"key": key, "title": title, "desc": desc, "kind": kind, "x": x, "y": y, "color": color,
             "phase": random.random() * 6.28, "scale": 0.0 if animate else 1.0}
        # Цацраг шугамууд: ойрын жижиг цэгүүд рүү
        near = sorted(self.points, key=lambda p: (p["x"] - x) ** 2 + (p["y"] - y) ** 2)[1:40]
        rnd = random.Random(_seed(key) + 1)
        fan = []
        for p in near[:8] + rnd.sample(near[8:], min(8, len(near) - 8)):
            sx, sy = self.S(x, y)
            ex, ey = self.S(p["x"], p["y"])
            lid = self.cv.create_line(sx, sy, ex, ey, fill=_mix(color, "#030610", 0.45), width=1, tags="world")
            fan.append((lid, p))
        self.fans[key] = fan
        sx, sy = self.S(x, y)
        n["aura"] = self.cv.create_oval(sx, sy, sx, sy, fill="", outline=_mix(color, "#030610", 0.35), width=1,
                                        tags="world")
        n["halo"] = self.cv.create_oval(sx, sy, sx, sy, fill=_mix(color, "#030610", 0.25), outline="", tags="world")
        n["dot"] = self.cv.create_oval(sx, sy, sx, sy, fill=_mix(color, "#ffffff", 0.7), outline="", tags="world")
        n["label"] = None
        self.nodes[key] = n
        for item in (n["aura"], n["halo"], n["dot"]):
            self.cv.tag_bind(item, "<Enter>", lambda e, k=key: self._hover(k))
            self.cv.tag_bind(item, "<Leave>", lambda e: self._unhover())
            self.cv.tag_bind(item, "<Button-1>", lambda e, k=key: self._click(k))
        # Төв цэгүүдийн хоорондын холбоос
        others = sorted((o for o in self.nodes.values() if o is not n), key=lambda o: math.hypot(o["x"] - x, o["y"] - y))
        targets = [o["key"] for o in others[:2]] + [l for l in links if l in self.nodes]
        for t in targets:
            o = self.nodes[t]
            a, b = self.S(x, y), self.S(o["x"], o["y"])
            lid = self.cv.create_line(*a, *b, fill=_mix(color, "#030610", 0.62), width=1, tags="world")
            self.edges.append((key, t, lid))
        if kind == "learned":
            self._show_label(n)
        if animate:
            self.effects.append({"type": "birth", "key": key, "t": 0,
                                 "ring": self.cv.create_oval(0, 0, 0, 0, outline=color, width=2, tags="world")})
            for lid, _ in fan:
                self.cv.itemconfigure(lid, fill=color)
        self._restack()
        return n

    def _restack(self):
        self.cv.tag_lower(self.bg_item)
        for n in self.nodes.values():
            for item in (n["aura"], n["halo"], n["dot"]):
                self.cv.tag_raise(item)
        for n in self.nodes.values():
            if n["label"]:
                for item in n["label"]:
                    self.cv.tag_raise(item)
        self.cv.tag_raise("header")

    def _show_label(self, n):
        if n["label"]:
            return
        sx, sy = self.S(n["x"], n["y"])
        right = sx < self.W - 230
        tx = sx + (16 if right else -16)
        text = self.cv.create_text(tx, sy - 16 * self.f ** 0.5, text=n["title"], anchor="w" if right else "e",
                                   fill="#ffffff", font=("Segoe UI", 8 if self.compact else 9, "bold"), tags="world")
        x1, y1, x2, y2 = self.cv.bbox(text)
        x1, y1, x2, y2 = x1 - 8, y1 - 4, x2 + 8, y2 + 4
        r = 6
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r,
               x1, y1 + r, x1, y1]
        box = self.cv.create_polygon(pts, smooth=True, fill="#0a1222", outline=_mix(n["color"], "#030610", 0.35),
                                     tags="world")
        self.cv.tag_raise(text)
        n["label"] = (box, text)

    def _hide_label(self, n):
        if n["label"] and n["kind"] != "learned":
            for item in n["label"]:
                self.cv.delete(item)
            n["label"] = None

    def add_skill(self, meta, animate=True):
        key = "skill:" + meta.get("slug", meta.get("name", "x"))
        if key not in self.nodes:
            self._add_hub(key, meta.get("title") or meta.get("slug"), meta.get("description", ""), "learned",
                          animate=animate)
            self._header()

    def remove_skill(self, slug):
        key = "skill:" + slug
        n = self.nodes.pop(key, None)
        if not n:
            return
        for item in (n["aura"], n["halo"], n["dot"]) + (n["label"] or ()):
            self.cv.delete(item)
        for lid, _ in self.fans.pop(key, []):
            self.cv.delete(lid)
        for e in [e for e in self.edges if key in e[:2]]:
            self.cv.delete(e[2])
            self.edges.remove(e)
        self._header()

    STATE_TEXT = {"idle": ("ONLINE", "#54d8ff"), "listening": ("LISTENING", "#ffd166"),
                  "thinking": ("THINKING", "#b48cff"), "speaking": ("SPEAKING", "#5df2b0"),
                  "dictating": ("DICTATING", "#ff9f43")}

    def set_state(self, state):
        self.state = state
        if self.compact:
            self._header()

    def _header(self):
        self.cv.delete("header")
        if self.compact:
            self.clock = _compact_header(self.cv, self.W, self.H, self.state)
            return
        learned = sum(1 for n in self.nodes.values() if n["kind"] == "learned")
        progs = sum(1 for n in self.nodes.values() if n["kind"] == "program")
        self.cv.create_text(22, 24, anchor="w", text="JARVIS ТАРХИ", fill="#ffffff", font=("Consolas", 15, "bold"),
                            tags="header")
        self.cv.create_text(22, 48, anchor="w", fill="#8fb3d9", font=("Segoe UI", 10), tags="header",
                            text=f"{len(self.nodes) - progs} чадвар ({learned} нь сурсан)  ·  {progs} программ")
        for i, (color, label) in enumerate([(PROGRAM, "холбогдсон программ"), (LEARNED, "сурсан чадвар"),
                                            (CORE, "суурь чадвар")]):
            y = 18 + i * 18
            self.cv.create_oval(self.W - 200, y - 5, self.W - 190, y + 5, fill=color, outline="", tags="header")
            self.cv.create_text(self.W - 184, y, anchor="w", text=label, fill="#dbe8f7", font=("Segoe UI", 9),
                                tags="header")
        _toggle_button(self.cv, self.W, "⟳ 3D эргэлддэг", self.on_toggle)

    # ---------- харилцаа ----------
    def _hover(self, key):
        if key in self.nodes:
            self.hover = key
            n = self.nodes[key]
            self.cv.itemconfigure(self.detail, text=f"{n['title']}: {n['desc']}")
            self._show_label(n)
            self._restack()

    def _unhover(self):
        if self.hover and self.hover in self.nodes and self.hover not in self.label_cycle:
            self._hide_label(self.nodes[self.hover])
        self.hover = None

    def _click(self, key):
        self.flash(key)
        self._hover(key)

    def flash(self, key):
        if key not in self.nodes:
            key = next((k for k in ("skill:" + key, "prog:" + key) if k in self.nodes), None)
        if not key or not self.alive:
            return
        n = self.nodes[key]
        self.effects.append({"type": "flash", "key": key, "t": 0,
                             "ring": self.cv.create_oval(0, 0, 0, 0, outline=n["color"], width=2, tags="world")})
        for lid, p in self.fans.get(key, []):
            self._pulse_fan(key, lid, p, hot=True)
        for a, b, lid in self.edges:
            if key in (a, b):
                self._pulse_edge(key, b if a == key else a, lid)

    def _pulse_fan(self, key, lid, p, hot=False):
        n = self.nodes[key]
        col = n["color"]
        glow = self.cv.create_oval(0, 0, 0, 0, fill=_mix(col, "#030610", 0.45), outline="", tags="world")
        dot = self.cv.create_oval(0, 0, 0, 0, fill="#ffffff", outline="", tags="world")
        self.pulses.append({"from": (n["x"], n["y"]), "to": (p["x"], p["y"]), "t": 0.0, "lid": lid, "glow": glow,
                            "dot": dot, "speed": 0.09 if hot else 0.05, "col": col, "end": None})

    def _pulse_edge(self, a, b, lid):
        na, nb = self.nodes[a], self.nodes[b]
        glow = self.cv.create_oval(0, 0, 0, 0, fill=_mix(nb["color"], "#030610", 0.4), outline="", tags="world")
        dot = self.cv.create_oval(0, 0, 0, 0, fill="#ffffff", outline="", tags="world")
        self.pulses.append({"from": (na["x"], na["y"]), "to": (nb["x"], nb["y"]), "t": 0.0, "lid": lid, "glow": glow,
                            "dot": dot, "speed": 0.045, "col": na["color"], "end": b})

    # ---------- хөдөлгөөн ----------
    def _schedule(self):
        """Кадрын хурдыг компьютерт тааруулна: хоцорвол аажмаар удаашруулж, хэт удаан бол зогсоно."""
        now = time.perf_counter()
        last = getattr(self, "_last_tick", None)
        base = 80 if (self.compact or self.state == "idle") else 50
        interval = getattr(self, "_interval", base)
        if last is not None:
            lag = (now - last) * 1000 - interval  # зурах, бусад ажил хэр удсан
            if lag > interval * 0.5:
                interval = min(400, interval * 1.5)
            elif lag < interval * 0.15:
                interval = max(base, interval * 0.95)
        self._interval = interval
        self._last_tick = now
        if interval >= 400:
            self._slow = getattr(self, "_slow", 0) + 1
            if self._slow > 8:  # компьютер даахгүй байна: хөдөлгөөнийг зогсоож, хөдөлгөөнгүй зураг үлдээнэ
                self.alive = False
                return
        else:
            self._slow = 0
        self.win.after(int(interval), self._tick)

    def _tick(self):
        if not self.alive:
            return
        try:
            if not self.cv.winfo_viewable():  # цонх нуугдсан/жижигрүүлсэн үед зурахгүй
                self._last_tick = None
                self.win.after(500, self._tick)
                return
        except tk.TclError:
            return
        self.t += 1
        z = self.zoom
        # Төв цэгүүд амьсгална
        for n in self.nodes.values():
            s = 0.5 + 0.5 * math.sin(self.t * 0.1 + n["phase"])
            x, y = self.S(n["x"], n["y"])
            k = n["scale"] * z ** 0.5 * self.f ** 0.6
            for item, r in ((n["aura"], (11 + 6 * s) * k), (n["halo"], (6.5 + 1.2 * s) * k), (n["dot"], 3.2 * k)):
                self.cv.coords(item, x - r, y - r, x + r, y + r)
        # Гэрлийн урсгал
        for f in self.flow:
            f["t"] += f["v"]
            if f["t"] >= 1:
                f["t"], f["s"] = 0.0, random.randrange(len(self.streams))
            st = self.streams[f["s"]]
            i = min(len(st) - 2, int(f["t"] * (len(st) - 1)))
            u = f["t"] * (len(st) - 1) - i
            x = st[i][0] + (st[i + 1][0] - st[i][0]) * u
            y = st[i][1] + (st[i + 1][1] - st[i][1]) * u
            x, y = self.S(x, y)
            fade = 1 - f["t"]
            g, r = 5 * fade * z ** 0.5 + 1, 1.6 * fade * z ** 0.5 + 0.4
            self.cv.coords(f["g"], x - g, y - g, x + g, y + g)
            self.cv.coords(f["d"], x - r, y - r, x + r, y + r)
        # Жижиг цэгүүд гялалзана
        if self.t % 2 == 0:
            sp = min(self.sparks, key=lambda s: s["k"])
            sp["p"], sp["k"] = random.choice(self.points), 1.0
        for sp in self.sparks:
            if sp["k"] > 0 and sp["p"]:
                sp["k"] -= 0.07
                x, y = self.S(sp["p"]["x"], sp["p"]["y"])
                r = (1.5 + 3.5 * math.sin(max(0, sp["k"]) * math.pi)) * z ** 0.5
                self.cv.coords(sp["id"], x - r, y - r, x + r, y + r)
                self.cv.itemconfigure(sp["id"], fill=_mix(sp["p"]["c"], "#ffffff", 0.6 * max(0, sp["k"])))
            elif sp["k"] <= 0:
                self.cv.coords(sp["id"], 0, 0, 0, 0)
        # Цацрагаар гүйх импульс
        if self.compact and self.t % 25 == 0:
            self.cv.itemconfigure(self.clock, text=time.strftime("%H:%M:%S\n%Y-%m-%d"))
        busy = {"idle": 3, "listening": 2, "thinking": 1, "speaking": 2, "dictating": 2}.get(self.state, 3)
        if self.state == "speaking" and self.t % 10 == 0 and self.nodes:
            self.flash(random.choice(list(self.nodes)))
        if self.state == "thinking" and self.t % 4 == 0 and self.edges:
            a, b, lid = random.choice(self.edges)
            if a in self.nodes and b in self.nodes:
                self._pulse_edge(a, b, lid)
        if self.t % busy == 0 and len(self.pulses) < (14 if busy == 3 else 30) and self.fans:
            key = random.choice(list(self.fans))
            if self.fans[key]:
                lid, p = random.choice(self.fans[key])
                self._pulse_fan(key, lid, p)
        if self.t % 11 == 0 and self.edges:
            a, b, lid = random.choice(self.edges)
            if a in self.nodes and b in self.nodes:
                self._pulse_edge(a, b, lid)
        for p in self.pulses[:]:
            p["t"] += p["speed"]
            if p["t"] >= 1:
                self.cv.delete(p["glow"])
                self.cv.delete(p["dot"])
                self.pulses.remove(p)
                if p["end"] in self.nodes:
                    self.cv.itemconfigure(self.nodes[p["end"]]["dot"], fill="#ffffff")
                continue
            x = p["from"][0] + (p["to"][0] - p["from"][0]) * p["t"]
            y = p["from"][1] + (p["to"][1] - p["from"][1]) * p["t"]
            x, y = self.S(x, y)
            g = 5 * z ** 0.5
            self.cv.coords(p["glow"], x - g, y - g, x + g, y + g)
            self.cv.coords(p["dot"], x - 1.8, y - 1.8, x + 1.8, y + 1.8)
        if self.t % 6 == 0:
            for n in self.nodes.values():
                if self.cv.itemcget(n["dot"], "fill") == "#ffffff":
                    self.cv.itemconfigure(n["dot"], fill=_mix(n["color"], "#ffffff", 0.55))
        # Нэрийн шошго ээлжлэн гарна (видеон дээрх шиг цөөн хэдэн шошго)
        if self.t % 60 == 1:
            for key in self.label_cycle:
                if key in self.nodes and key != self.hover:
                    self._hide_label(self.nodes[key])
            pool = [k for k, n in self.nodes.items() if n["kind"] != "learned"]
            self.label_cycle = random.sample(pool, min(2 if self.compact else 4, len(pool)))
            for key in self.label_cycle:
                self._show_label(self.nodes[key])
            self._restack()
        # Төрөх, гялсхийх
        for fx in self.effects[:]:
            fx["t"] += 1
            n = self.nodes.get(fx["key"])
            life = 40 if fx["type"] == "birth" else 24
            if not n or fx["t"] >= life:
                self.cv.delete(fx["ring"])
                self.effects.remove(fx)
                if n:
                    n["scale"] = 1.0
                    for lid, _ in self.fans.get(n["key"], []):
                        self.cv.itemconfigure(lid, fill=_mix(n["color"], "#030610", 0.45))
                continue
            k = fx["t"] / life
            x, y = self.S(n["x"], n["y"])
            rad = (8 + (60 if fx["type"] == "birth" else 34) * k) * z ** 0.5
            self.cv.coords(fx["ring"], x - rad, y - rad, x + rad, y + rad)
            self.cv.itemconfigure(fx["ring"], outline=_mix(n["color"], "#030610", k))
            if fx["type"] == "birth":
                q = min(1.0, k * 2.2)
                n["scale"] = q * (1 + 0.6 * math.sin(q * math.pi))
            else:
                self.cv.itemconfigure(n["dot"], fill="#ffffff")
        # Хулгана дээрх цэгийн нэр
        # Гол цонхонд хүлээж байх үед кадр цөөн (CPU хэмнэнэ)
        self._schedule()

    def stop(self):
        self.alive = False
        self.cv.destroy()


class BrainView:
    """Тархины цонх: видеон дээрх шиг неон харагдац, товч дарахад 3D эргэлддэг цэгэн тархи руу шилжинэ."""

    def __init__(self, master, skills=(), width=940, height=680, on_close=None, mode="3d"):
        self.win = tk.Toplevel(master)
        self.win.title("JARVIS - Тархи")
        self.win.configure(bg="#030610")
        self.win.resizable(False, False)
        self.on_close = on_close
        self.size = (width, height)
        self.skills = list(skills)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.view = None
        self.mode = None
        self.show(mode)

    def show(self, mode):
        if self.view is not None:
            self.view.stop()
        self.mode = mode
        cls = Brain3D if mode == "3d" else NeonBrain
        self.view = cls(self.win, self.skills, *self.size, on_toggle=lambda: self.show("neon" if mode == "3d" else "3d"))

    @property
    def nodes(self):
        return self.view.nodes

    def add_skill(self, meta, animate=True):
        if not any(m.get("slug") == meta.get("slug") for m in self.skills):
            self.skills.append(meta)
        self.view.add_skill(meta, animate)

    def remove_skill(self, slug):
        self.skills = [m for m in self.skills if m.get("slug") != slug]
        self.view.remove_skill(slug)

    def flash(self, key):
        self.view.flash(key)

    def close(self):
        try:
            self.view.stop()
            self.win.destroy()
        finally:
            if self.on_close:
                self.on_close()


class BrainHud(tk.Frame):
    """Гол цонхны HUD-ын оронд: жижиг неон тархи. set_state() нь HudCanvas-тай адил."""

    def __init__(self, master, skills=(), height=330, on_open=None, mode="3d", **kw):
        super().__init__(master, bg="#030610", height=height, **kw)
        self.pack_propagate(False)
        self.height = height
        self.skills = list(skills)
        self.on_open = on_open
        self.view = None
        self.mode = mode
        self.state = "idle"
        self._width = 0
        self._pending = None
        self.bind("<Configure>", self._configure)

    def _configure(self, e):
        if abs(e.width - self._width) > 30 and e.width > 200:
            if self._pending:
                self.after_cancel(self._pending)
            self._pending = self.after(250, lambda w=e.width: self._build(w))

    def _build(self, width):
        self._pending = None
        self._width = width
        if self.view is not None:
            self.view.stop()
        cls = NeonBrain if self.mode == "neon" else Brain3D
        self.view = cls(self, self.skills, width, self.height, on_toggle=self.on_open, compact=True)
        self.view.set_state(self.state)

    def set_state(self, state):
        self.state = state
        if self.view is not None:
            self.view.set_state(state)

    def flash(self, key):
        if self.view is not None:
            self.view.flash(key)

    def add_skill(self, meta, animate=True):
        if not any(m.get("slug") == meta.get("slug") for m in self.skills):
            self.skills.append(meta)
        if self.view is not None:
            self.view.add_skill(meta, animate)

    def remove_skill(self, slug):
        self.skills = [m for m in self.skills if m.get("slug") != slug]
        if self.view is not None:
            self.view.remove_skill(slug)
