"""JARVIS: утаснаас Telegram ботоор команд авах (бичгээр, монгол дуугаар), хариу, зураг, PDF-ийг утас руу буцаах.

Урсгал: утас → Telegram → loop() (компьютер өөрөө асууж татдаг тул гаднаас порт нээхгүй) → app.handle_command → Job → утас.
  Job      нэг командын ажил. Түүнээс эхэлсэн thread, цонхны үйлдэл бүр (install, carry) ажлаа "авч явдаг" тул _append-ийн хариу,
           os.startfile-аар нээсэн файл, асуултын цонх бүгд команд өгсөн утас руу очно. Компьютер дээр бичсэн командад нөлөөлөхгүй.
  Ask      утсан дээр товчтой асуулт: "Зөв үү?", "Зурах уу?". Хариу ирэхгүй бол ҮГҮЙ гэж үзнэ.

Аюулгүй байдал: зөвхөн компьютерийн дэлгэц дээрх нэг удаагийн кодоор холбосон НЭГ Telegram бүртгэлээс, хувийн чатаар команд авна. Бусдад хариулахгүй.
Ботын түлхүүр зөвхөн data/config.json-д байна, лог, алдааны бичвэрт орохгүй (хаягт нь түлхүүр байдаг тул алдааг зөвхөн төрлөөр нь бичнэ).
"""
import io
import json
import mimetypes
import os
import queue
import re
import secrets
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
from email.utils import parsedate_to_datetime
from pathlib import Path

import jarvis_files

HEALTH = [("draw", "Утаснаас команд өгөх (Telegram)", "@phone", {})]
API = "https://api.telegram.org"
TEXT, CAPTION = 4000, 1000                  # Telegram: мессеж 4096, зургийн тайлбар 1024 тэмдэгт
PHOTO_MB, FILE_MB = 10, 50                  # ботын илгээх дээд хэмжээ
LONG = 25                                   # getUpdates шинэ мессеж хүлээх хугацаа, сек
STALE = 180                                 # сек: компьютер унтраалттай байхад ирсэн командыг шууд биелүүлэхгүй, асууна
WAIT, WAIT_PLAN = 15 * 60, 60 * 60          # асуултын хариу хүлээх хугацаа
PAIR, TRIES = 15 * 60, 5                    # холбох кодын хүчинтэй хугацаа, буруу оролдлогын тоо
VOICE = 60                                  # дуут мессежийн дээд урт, сек
MOST = 12                                   # нэг хавтаснаас явуулах файлын дээд тоо
PHOTO = {".png", ".jpg", ".jpeg", ".webp"}
SEND = PHOTO | {".pdf", ".xlsx", ".docx", ".pptx", ".csv", ".txt", ".dwg", ".dxf", ".svg", ".gif", ".html", ".mp4", ".mp3", ".zip", ".skp", ".glb"}
FOLDER = [".pdf", ".png", ".jpg", ".xlsx", ".dwg", ".dxf", ".html"]      # хавтас нээхэд явуулах төрлүүд, дарааллаараа
TOKEN = re.compile(r"\d{5,}:[\w-]{30,}")
YES = re.compile(r"(?i)\s*(?:за+|za+|тийм\w*|tiim\w*|зөв|zov|zuv|zob|болно|bolno|ok|okey|yes|✅)\s*[.!]*\s*")
NO = re.compile(r"(?i)\s*(?:үгүй|ugui|ugvi|vgvi|болих?|boli[hk]?|больё|буруу|buruu|битгий|bitgii|цуцал|tsutsal|no|❌)\s*[.!]*\s*")
SERVICE = {"_loop", "_worker", "_voice_loop", "_page_loop", "_phone_loop", "listen_instances", "_render_loop", "serve_forever"}      # нэг асаад байнга ажилладаг thread: ажилд тооцохгүй
STEPS = ("1. Утсандаа Telegram суулгаж бүртгүүлнэ. Компьютер дээрээ web.telegram.org-оор нэвтрээд @BotFather гэж хайж (цэнхэр баталгаатай), Start дарна.\n"
         "2. /newbot гэж явуулна. Нэр асуухад JARVIS, хаяг асуухад bot гэж төгссөн нэр бичнэ, жишээ нь minii_jarvis_2027_bot.\n"
         "3. BotFather урт түлхүүр (123456:ABC...) өгнө. Түүнийг доор буулгаад \"Холбох\" дарна. Чатад, хэнд ч бүү явуул.\n"
         "4. Энд гарах 6 оронтой кодыг утаснаасаа шинэ бот руугаа явуулна.")
HELP = ("Командаа бичээд эсвэл 🎤 дарж монголоор хэлээд явуулаарай. Жишээ нь:\n"
        "• autocad deer 12x10 baishin zur\n• pdf garga\n• render hii\n• web 3d plan gargaj ug\n• zochnii oroond yamar ongo zohih ve\n\n"
        "Дуугаар хэлбэл би ойлгосноо бичээд \"Зөв үү?\" гэж асууна. Буруу бол зөвийг нь бичээд явуулахад болно.\n"
        "Компьютер, JARVIS хоёр асаалттай, интернэттэй байх ёстой.\n\n"
        "/status: одоо юу хийж байгаа\n/duu: дуут командад дуугаар хариулахыг асаах, унтраах\n/boli: хүлээж буй асуултуудыг цуцлах")
_REQ = re.compile(r"(?i)(?:telegram|телеграм|телеграмм)\w*\s+(?:\w+\s+)?(?:holbo|холбо|tohir|тохир|nee|нээ|asaa|асаа)\w*|"
                  r"(?:utasnaas|utsaar|утаснаас|утсаар)\w*\s+(?:\w+\s+){0,2}(?:komand|command|команд|комманд|udird|удирд)\w*")


def request(c):
    """"telegram holboh", "utasnaas komand ogoh": холбох заавар, тохиргоо."""
    return bool(_REQ.search(c))


# ---------- Ажлаа авч явах ----------
_here = threading.local()
_lock = threading.Lock()
_real = {}


def current():
    return getattr(_here, "job", None)


class _On:
    def __init__(self, job):
        self.job = job

    def __enter__(self):
        self.old, _here.job = current(), self.job

    def __exit__(self, *a):
        _here.job = self.old


def task():
    """AI-ийн төлөвлөгөөний явж буй алхам (jarvis_agent.Task). Утаснаас хамааралгүй, асуулт, хариуны замыг өөрчлөхгүй."""
    return getattr(_here, "task", None)


class doing:
    def __init__(self, step):
        self.step = step

    def __enter__(self):
        self.old, _here.task = task(), self.step

    def __exit__(self, *a):
        _here.task = self.old


def carry(fn):
    """Цонхны thread-д хийлгэх үйлдэлд одоогийн ажил, алхмыг дагуулна."""
    job, step = current(), task()
    mine = [x for x in (job, step) if x is not None]
    if not mine:
        return fn
    for x in mine:
        x.enter()

    def run():
        try:
            with _On(job), doing(step):
                return fn()
        finally:
            for x in mine:
                x.leave()
    run.cancel = lambda: [x.leave() for x in mine]
    return run


def _start(self):
    if current() is None and task() is None or getattr(getattr(self, "_target", None), "__name__", "") in SERVICE:
        return _real["start"](self)
    self.run = carry(self.run)
    try:
        return _real["start"](self)
    except BaseException:
        self.run.cancel()
        raise


def install():
    """Thread, файл нээх, вэб нээх, файл сонгох цонхыг ажилтай холбоно. Ажилгүй үед бүгд хуучнаараа."""
    with _lock:
        if _real:
            return
        import webbrowser
        from tkinter import filedialog, simpledialog
        _real.update(start=threading.Thread.start, open=getattr(os, "startfile", None), web=webbrowser.open)
        threading.Thread.start = _start

        def startfile(path, *a, **k):
            job = current()
            if job is not None:
                job.opened(path)
            if _real["open"] is not None:
                return _real["open"](path, *a, **k)
        if _real["open"] is not None:
            os.startfile = startfile

        def web(url, *a, **k):
            job = current()
            if job is not None and re.match(r"https?://(?!localhost|127\.)", str(url)):
                job.say(str(url))
            return _real["web"](url, *a, **k)
        webbrowser.open = web

        def local(mod, name, empty):
            real = getattr(mod, name)

            def f(*a, **k):
                job = current()
                if job is None:
                    return real(*a, **k)
                job.say(f"Энэ алхамд компьютер дээрээ сонголт хийх хэрэгтэй ({k.get('title') or (a[0] if a else 'цонх')}) тул утаснаас үргэлжлүүлж чадсангүй. "
                        "Файл, хавтасныхаа нэрийг командандаа хамт бичээд үзээрэй.")
                return empty
            setattr(mod, name, f)
        for n in ("askopenfilename", "askdirectory", "asksaveasfilename"):
            local(filedialog, n, "")
        local(simpledialog, "askstring", None)


# ---------- Telegram ----------
class PhoneError(Exception):
    def __init__(self, text, code=0, wait=0):
        super().__init__(text)
        self.code, self.wait = code, wait


def key_problem(k):
    return "" if TOKEN.fullmatch(k or "") else "Энэ ботын түлхүүр биш байна. BotFather-ийн өгсөн 123456:ABC... хэлбэртэй мөрийг бүтнээр нь буулгана уу."


def _multipart(fields, files):
    b, out = uuid.uuid4().hex, io.BytesIO()
    for k, v in fields.items():
        out.write(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, path in files.items():
        name = re.sub(r'["\r\n\\]', "_", Path(path).name)
        kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
        out.write(f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{name}"\r\nContent-Type: {kind}\r\n\r\n'.encode())
        out.write(Path(path).read_bytes())
        out.write(b"\r\n")
    out.write(f"--{b}--\r\n".encode())
    return out.getvalue(), f"multipart/form-data; boundary={b}"


class Bot:
    def __init__(self, token):
        self.token, self.date = token, None

    def _open(self, url, data=None, kind=None, timeout=30):
        """Хаягт түлхүүр байгаа тул эх алдааг (from None) цааш дамжуулахгүй."""
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, {"Content-Type": kind} if kind else {}), timeout=timeout) as r:
                date = r.headers.get("Date")
                self.date = parsedate_to_datetime(date).timestamp() if date else None
                return r.read()
        except urllib.error.HTTPError as e:
            try:
                d = json.loads(e.read())
            except Exception:
                d = {}
            raise PhoneError(str(d.get("description") or f"HTTP {e.code}")[:200], e.code, int((d.get("parameters") or {}).get("retry_after") or 0)) from None
        except Exception as e:
            raise PhoneError(f"холбогдсонгүй ({type(e).__name__})") from None

    def call(self, method, files=None, timeout=30, poll=None, **fields):
        """timeout: сүлжээнд хүлээх хугацаа. poll: getUpdates-ийн серверт хүлээлгэх хугацаа."""
        if poll is not None:
            fields["timeout"] = poll
        fields = {k: json.dumps(v, ensure_ascii=False) if files and isinstance(v, (dict, list)) else v for k, v in fields.items() if v is not None}
        data, kind = _multipart(fields, files) if files else (json.dumps(fields).encode(), "application/json")
        return json.loads(self._open(f"{API}/bot{self.token}/{method}", data, kind, timeout))["result"]

    def fetch(self, file_id):
        return self._open(f"{API}/file/bot{self.token}/{self.call('getFile', file_id=file_id)['file_path']}", timeout=60)


# ---------- Дуу ----------
def pcm(ogg):
    """Telegram-ын дуут мессеж (OGG/Opus) → (16 битийн моно PCM, давтамж)."""
    import soundfile
    x, rate = soundfile.read(io.BytesIO(ogg), dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    if rate == 48000:                       # 3 дээж тутмыг дундажлаад 16 кГц: таних үйлчилгээнд хангалттай, 3 дахин хөнгөн
        x = x[:len(x) // 3 * 3].reshape(-1, 3).mean(axis=1)
        rate = 16000
    return (x.clip(-1, 1) * 32767).astype("<i2").tobytes(), rate


def hear(ogg):
    """Монгол ярианы бичвэр. Ойлгоогүй бол ''."""
    import speech_recognition as sr
    data, rate = pcm(ogg)
    try:
        return (sr.Recognizer().recognize_google(sr.AudioData(data, rate, 2), language="mn-MN") or "").strip()
    except sr.UnknownValueError:
        return ""


# ---------- Ажил, асуулт ----------
class Ask:
    """Утсан дээрх товчтой асуулт. then(хариу) нэг л удаа дуудагдана. kind: yesno, plan (бичсэн текст нь засвар), say (бичсэн текст түүнийг орлоно)."""

    def __init__(self, phone, kind, buttons, then, wait=WAIT):
        self.phone, self.kind, self.buttons, self.then = phone, kind, buttons, then
        self.id, self.until, self.msg, self.closed = secrets.token_hex(6), time.time() + wait, None, False

    def keyboard(self):
        return {"inline_keyboard": [[{"text": t, "callback_data": f"{self.id}:{i}"} for i, (t, _) in enumerate(self.buttons)]]}

    def close(self, value, label):
        with self.phone.guard:
            if self.closed:
                return False
            self.closed = True
            self.phone.asks.pop(self.id, None)
        if self.msg:
            self.phone.put(lambda b, to: b.call("editMessageReplyMarkup", chat_id=to, message_id=self.msg,
                                                reply_markup={"inline_keyboard": [[{"text": label, "callback_data": "-"}]]}))
        self.then(value)
        return True


class Job:
    """Утаснаас ирсэн нэг команд."""

    def __init__(self, phone, text, voice=False):
        self.phone, self.text, self.voice = phone, text, voice
        self.start, self.n, self.sent, self.files, self.said, self.spoken = time.time(), 1, 0, set(), set(), []

    def on(self):
        return _On(self)

    def enter(self):
        with self.phone.guard:
            self.n += 1

    def leave(self):
        with self.phone.guard:
            self.n -= 1
            if self.n:
                return
            self.phone.jobs.discard(self)
        if not self.sent:
            self.phone.say("Дууслаа ✓")
        if self.voice and self.spoken and self.phone.conf().get("telegram_voice"):
            self.phone.speak(" ".join(self.spoken))

    # ----- гаралт -----
    def say(self, text):
        text = re.sub(r"^(?:JARVIS|KITI): ", "", str(text))
        if re.match(r"YOU\b|План бэлэн боллоо\. Цонхонд", text):          # өөрийнх нь бичсэн, компьютерийн цонхны тухай мөр
            return
        self.sent += 1
        self.said.add(self._plain(text))
        self.phone.say(text)

    @staticmethod
    def _plain(text):
        return re.sub(r"[\W_]+", " ", text).strip().lower()

    def opened(self, path):
        """Компьютер дээр нээсэн файл, хавтас. Энэ ажлаар гарсныг шууд, хуучин файлыг зөвхөн товч дарвал явуулна."""
        try:
            p = Path(str(path))
            if p.is_dir():
                new = [f for f in list(p.glob("*")) + list(p.glob("*/*")) if f.suffix.lower() in FOLDER and f.is_file() and self._new(f)]
                new.sort(key=lambda f: (FOLDER.index(f.suffix.lower()), f.name))
                for f in new[:MOST]:
                    self.file(f)
                if len(new) > MOST:
                    self.say(f"Бусад {len(new) - MOST} файл компьютер дээр: {p}")
            elif p.is_file() and p.suffix.lower() in SEND:
                if jarvis_files.is_secret(p):
                    self.say(f"{p.name} нууц мэдээлэлтэй байж магадгүй тул утас руу явуулахгүй.")
                elif self._new(p) or self.phone.own(p):
                    more = sorted(f for f in p.parent.glob("[0-9][0-9]_*" + p.suffix) if self._new(f)) if re.match(r"\d\d_", p.name) else []      # өрөө бүрийн рендер
                    for f in ([p] + [f for f in more if f != p])[:MOST]:
                        self.file(f)
                else:
                    self.sent += 1
                    self.phone.offer(p)
        except OSError as e:
            self.phone.log(f"phone file: {type(e).__name__}")

    def _new(self, p):
        return p.stat().st_mtime >= self.start - 2

    def file(self, p):
        key = os.path.normcase(os.path.abspath(p))
        if key in self.files or jarvis_files.is_secret(p):
            return
        self.files.add(key)
        self.sent += 1
        self.phone.file(p)

    # ----- асуулт. Ажлын thread-ээс, хариу иртэл хүлээнэ -----
    def _wait(self, kind, text, buttons, default, wait=WAIT, picture=None):
        if threading.current_thread() is threading.main_thread():          # цонхны thread-ийг хүлээлгэвэл JARVIS гацна
            self.say("Энэ асуултад компьютер дээрээ хариулах хэрэгтэй тул хийсэнгүй:\n" + text)
            return default
        done, box = threading.Event(), {"v": default}

        def then(v):
            box["v"] = v
            done.set()
        self.sent += 1
        ask = self.phone.ask(kind, text, buttons, then, wait, picture, lambda: then(default))
        if not done.wait(wait):
            ask.close(default, "⌛ Хугацаа дууссан")
        return box["v"]

    def ask(self, title, text):
        title = re.sub(r"^JARVIS(?: - )?", "", str(title))
        return self._wait("yesno", "❓ " + (title + "\n\n" if title else "") + str(text), [("✅ Тийм", True), ("❌ Үгүй", False)], False)

    def review(self, title, intro, code):
        """Код, өөрчлөлтийг бүтнээр нь файлаар явуулаад зөвшөөрөл авна."""
        f = Path(tempfile.mkdtemp(prefix="jarvis_phone_")) / "uurchlult.txt"
        f.write_text(str(code), encoding="utf-8-sig")
        self.phone.file(f, drop=True)
        return self.ask(title, intro)

    def plan(self, image, text, label, hint=""):
        label = re.sub(r"^[^\wа-яөүё]+", "", label, flags=re.I)
        if self._plain(text) not in self.said:
            self.say(text)
        return self._wait("plan", "Ингэж зурах уу? Өөрчлөх зүйл байвал шууд бичээд явуулаарай, жишээ нь \"унтлагын өрөөг томруул\".",
                          [("✅ " + label, ("draw", None)), ("❌ Болих", ("cancel", None))], ("cancel", None), WAIT_PLAN, image)


class Phone:
    """app: JarvisApp. conf(): CONFIG. save(): тохиргоог хадгална."""

    def __init__(self, app, conf, save, data_dir, log, base=None):
        self.app, self.conf, self.save, self.log = app, conf, save, log
        self.state, self.base = Path(data_dir) / "phone.json", Path(base or data_dir)
        self.guard, self.out = threading.RLock(), queue.Queue()
        self.jobs, self.asks, self.offers = set(), {}, {}
        self.code, self.code_until, self.tries, self.status = "", 0.0, 0, ""
        self.hinted, self.sending, self._bot = set(), False, None

    # ----- холболт -----
    def bot(self):
        t = str(self.conf().get("telegram_token") or "").strip()
        if not TOKEN.fullmatch(t):
            self._bot = None
        elif self._bot is None or self._bot.token != t:
            self._bot = Bot(t)
        return self._bot

    def owner(self):
        """Холбосон хүний Telegram дугаар. Өөр бот болсон бол дахин холбоно."""
        o, b = self.conf().get("telegram_owner"), self.bot()
        return o.get("user") if b and isinstance(o, dict) and o.get("bot") == b.token.split(":")[0] else None

    def pair(self, token):
        """Түлхүүрийг шалгаж хадгалаад шинэ код гаргана. Буцаах: (ботын хаяг, код)."""
        problem = key_problem(token)
        if problem:
            raise PhoneError(problem)
        try:
            me = Bot(token).call("getMe")
        except PhoneError as e:
            raise PhoneError("Telegram энэ түлхүүрийг танихгүй байна. BotFather-аас дахин хуулаарай." if e.code in (401, 404) else f"Telegram руу {e}. Интернетээ шалгана уу.") from None
        self.conf()["telegram_token"] = token
        self.save()
        with self.guard:
            self.code, self.code_until, self.tries = f"{secrets.randbelow(10 ** 6):06d}", time.time() + PAIR, TRIES
            self.hinted.clear()
        return me.get("username", ""), self.code

    def unpair(self):
        self.conf()["telegram_token"], self.conf()["telegram_owner"], self.code = "", None, ""
        self.save()

    def _paired(self, user, chat, text):
        """Холбоогүй хүний мессеж. Код таарвал холбоно."""
        with self.guard:
            live = self.code and time.time() < self.code_until and self.tries > 0
            m = re.fullmatch(r"(?:/start\s+)?(\d{6})", text.strip())
            good = bool(live and m and secrets.compare_digest(m.group(1), self.code))
            if live and m and not good:
                self.tries -= 1
            if good:
                self.code = ""
        b = self.bot()
        if good:
            self.conf()["telegram_owner"] = {"bot": b.token.split(":")[0], "user": user["id"], "name": str(user.get("first_name") or "")[:40]}
            self.save()
            self.app._append(f"📱 Утас холбогдлоо: {user.get('first_name') or 'Telegram'}. Одоо утаснаасаа команд өгч болно.")
            try:
                b.call("setMyCommands", commands=[{"command": c, "description": d} for c, d in
                                                  (("status", "Одоо юу хийж байгаа"), ("duu", "Дуугаар хариулах"), ("boli", "Асуултыг цуцлах"), ("help", "Тусламж"))])
            except PhoneError as e:
                self.log(f"phone commands: {e}")
            self.say("Холбогдлоо ✓ Би таны компьютер дээрх JARVIS. Одооноос зөвхөн танаас команд авна.\n\n" + HELP)
        elif live and chat not in self.hinted and len(self.hinted) < 50:          # холбогдсоны дараа танихгүй хүнд юу ч хариулахгүй
            self.hinted.add(chat)
            b.call("sendMessage", chat_id=chat, text="JARVIS-ийн Тохиргоонд гарсан 6 оронтой кодыг явуулна уу.")

    # ----- илгээх. Нэг дараалал: бичвэр, зураг эмхтэй очно -----
    def put(self, fn, fail=None):
        self.out.put((fn, fail))

    def busy(self):
        return bool(self.jobs or self.sending or not self.out.empty())

    def sender(self):
        while True:
            fn, fail = self.out.get()
            self.sending = True
            try:
                self._deliver(fn)
            except Exception as e:
                self.log(f"phone send: {e if isinstance(e, PhoneError) else type(e).__name__}")
                if fail:
                    fail()
            finally:
                self.sending = False

    def _deliver(self, fn):
        for i in range(4):
            b, to = self.bot(), self.owner()
            if not b or not to:
                raise PhoneError("утас холбогдоогүй")
            try:
                return fn(b, to)
            except PhoneError as e:
                if i == 3 or e.code and e.code != 429 and e.code < 500:
                    raise
                time.sleep(min(e.wait, 60) or 2 ** i)

    def say(self, text):
        text = str(text).strip()
        while text:
            cut = len(text) if len(text) <= TEXT else max(text.rfind("\n", 1, TEXT), text.rfind(" ", 1, TEXT), TEXT // 2)
            part, text = text[:cut], text[cut:].strip()
            self.put(lambda b, to, part=part: b.call("sendMessage", chat_id=to, text=part, link_preview_options={"is_disabled": True}))

    def own(self, p):
        """JARVIS-ийн өөрийн гаргасан зураг, каталог эсэх."""
        home = Path.home()
        return any(Path(r).resolve() in p.resolve().parents for r in (self.base, home / "Pictures" / "JARVIS", home / "Documents" / "JARVIS"))

    def file(self, p, drop=False):
        p = Path(p)

        def go(b, to):
            mb = p.stat().st_size / 1e6
            if mb > FILE_MB:
                return b.call("sendMessage", chat_id=to, text=f"{p.name} ({mb:.0f} MB) Telegram-аар явуулахад хэтэрхий том. Компьютер дээр: {p}")
            if p.suffix.lower() in PHOTO and mb < PHOTO_MB:
                try:
                    return b.call("sendPhoto", {"photo": p}, 300, chat_id=to, caption=p.name[:CAPTION])
                except PhoneError as e:
                    if e.code != 400:
                        raise                   # хэт том, хэт урт зураг бол файлаар нь явуулна
            b.call("sendDocument", {"document": p}, 300, chat_id=to)
            if drop:
                p.unlink(missing_ok=True)
        self.put(go, lambda: self.say(f"{p.name} файлыг явуулж чадсангүй. Компьютер дээр: {p}"))

    def offer(self, p):
        def then(v):
            if v:
                self.file(p)
        self.ask("offer", f"{p.name} файлыг компьютер дээр нээлээ. Утас руу тань явуулах уу?", [("📎 Явуул", True), ("Хэрэггүй", False)], then)

    def speak(self, text):
        def go(b, to):
            f = Path(tempfile.gettempdir()) / f"jarvis_phone_{secrets.token_hex(4)}.mp3"
            try:
                if self.app.speaker.save(text[:600], str(f), self.conf().get("tts_voice")):
                    b.call("sendVoice", {"voice": f}, 120, chat_id=to)
            finally:
                f.unlink(missing_ok=True)
        self.put(go)

    def ask(self, kind, text, buttons, then, wait=WAIT, picture=None, fail=None):
        ask = Ask(self, kind, buttons, then, wait)
        with self.guard:
            self.asks[ask.id] = ask
        most = CAPTION if picture else TEXT
        if len(text) > most:
            self.say(text[:-most // 2])
            text = text[-most // 2:]

        def go(b, to):
            if ask.closed:
                return
            if picture and os.path.exists(str(picture)):
                try:
                    ask.msg = b.call("sendPhoto", {"photo": picture}, 300, chat_id=to, caption=text, reply_markup=ask.keyboard())["message_id"]
                    return
                except PhoneError as e:
                    if e.code != 400:
                        raise
            ask.msg = b.call("sendMessage", chat_id=to, text=text, reply_markup=ask.keyboard())["message_id"]
        self.put(go, lambda: (self.asks.pop(ask.id, None), fail and fail()))
        return ask

    # ----- хүлээж авах -----
    def _load(self, bot):
        try:
            d = json.loads(self.state.read_text(encoding="utf-8"))
            return int(d["offset"]) if d.get("bot") == bot.token.split(":")[0] else 0
        except (OSError, ValueError, KeyError, TypeError):
            return 0

    def _keep(self, bot, offset):
        tmp = self.state.with_suffix(".tmp")
        tmp.write_text(json.dumps({"bot": bot.token.split(":")[0], "offset": offset}), encoding="utf-8")
        os.replace(tmp, self.state)

    def loop(self, sleep=time.sleep):
        bot, offset, last, wait = None, 0, "", 5
        while not getattr(self.app, "_closing", False):
            b = self.bot()
            if b is None:
                self.status = ""
                sleep(2)
                continue
            if b is not bot:
                install()
                bot, offset, last = b, self._load(b), ""
            try:
                got = bot.call("getUpdates", timeout=LONG + 15, poll=LONG, offset=offset, allowed_updates=["message", "callback_query"])
                self.status, last, wait = "ok", "", 5
            except PhoneError as e:
                text = ("Telegram ботын түлхүүр хүчингүй болсон байна. Тохиргоонд шинээр оруулна уу." if e.code in (401, 404) else
                        "Энэ ботыг өөр компьютер эсвэл программ ашиглаж байна. Нэг ботыг нэг л JARVIS ашиглана." if e.code == 409 else "")
                self.status = text or str(e)
                self.log(f"phone: {e}") if str(e) != last else None
                if text and str(e) != last:
                    self.app._append("📱 " + text)
                last = str(e)
                sleep(wait)
                wait = min(wait * 2, 300 if text else 60)
                continue
            for u in got:
                offset = max(offset, u["update_id"] + 1)
                try:
                    self._keep(bot, offset)         # биелүүлэхээс ӨМНӨ: дахин асахад "унтраа" гэх мэт команд давтагдахгүй
                    self.take(u, bot.date or time.time())
                except Exception as e:
                    self.log(f"phone update: {type(e).__name__}: {e if isinstance(e, PhoneError) else ''}")

    def take(self, u, now):
        q = u.get("callback_query")
        if q:
            if q["from"]["id"] == self.owner():
                self._press(q)
            return
        m = u.get("message") or {}
        user, chat = m.get("from") or {}, m.get("chat") or {}
        if chat.get("type") != "private" or not user.get("id") or user.get("is_bot"):
            return
        text = str(m.get("text") or "").strip()
        if user["id"] != self.owner():
            self._paired(user, chat["id"], text)
            return
        doubt = "Дамжуулсан мессеж байна." if m.get("forward_origin") else ""
        if now - m.get("date", now) > STALE:
            doubt = "Компьютер унтраалттай эсвэл интернэтгүй байхад ирсэн команд байна."
        if m.get("voice"):
            threading.Thread(target=self._voice, args=(m["voice"], doubt), daemon=True).start()
        elif text:
            self.text(text, doubt)
        else:
            self.say("Одоогоор бичвэр, дуут мессеж (🎤) хоёрыг л ойлгоно.")

    def _press(self, q):
        ident, _, i = str(q.get("data") or "").partition(":")
        ask = self.asks.get(ident)
        ok = ask and i.isdigit() and int(i) < len(ask.buttons) and time.time() < ask.until
        if ok:
            label, value = ask.buttons[int(i)]
            ask.close(value, label)
        elif ident != "-":
            self.put(lambda b, to: b.call("editMessageReplyMarkup", chat_id=to, message_id=(q.get("message") or {}).get("message_id"), reply_markup={"inline_keyboard": []}))
        self.put(lambda b, to: b.call("answerCallbackQuery", callback_query_id=q["id"], text=None if ok or ident == "-" else "Энэ асуултын хугацаа дууссан."))

    def _voice(self, v, doubt=""):
        if v.get("duration", 0) > VOICE:
            self.say(f"Дуут мессеж {VOICE} секундээс богино байх хэрэгтэй. Хэсэг хэсгээр нь явуулаарай.")
            return
        try:
            self.put(lambda b, to: b.call("sendChatAction", chat_id=to, action="typing"))
            text = hear(self.bot().fetch(v["file_id"]))
        except ImportError as e:
            self.log(f"phone voice: {e}")
            self.say("Дуу таних сан дутуу байна. Компьютер дээрээ install.bat-ийг ажиллуулаад дахин оролдоно уу. Бичгээр команд өгч болно.")
            return
        except Exception as e:
            self.log(f"phone voice: {e if isinstance(e, PhoneError) else type(e).__name__}")
            self.say("Дууг бичвэр болгож чадсангүй. Дахин явуулах эсвэл бичээд үзээрэй.")
            return
        if not text:
            self.say("Уучлаарай, ойлгосонгүй. Ойроос, тод хэлээд дахин явуулаарай.")
            return
        if not doubt and (YES.fullmatch(text) or NO.fullmatch(text)) and self._waiting("yesno", "plan", "say"):
            self.say(f"🎤 «{text}»")
            self.text(text, voice=True)
            return
        a, c = self.app, text.lower()
        if not doubt and not self._waiting("plan") and a._is_question(c) and not a._has(c, a.CHANGE_VERBS + a.WRITE_VERBS + a.RENDER_WORDS):      # зөвхөн асуулт: юу ч зурж, өөрчлөхгүй
            self.say(f"🎤 «{text}»")
            self.run(text, True)
            return
        self._sure(text, f"🎤 Би ингэж ойлголоо:\n«{text}»\n\n{doubt + ' ' if doubt else ''}Зөв үү? Буруу бол зөвийг нь бичээд явуулаарай.", True)

    def _sure(self, text, question, voice=False):
        def then(v):
            if v:
                self.text(text, voice=voice, sure=True)
        self.ask("say", question, [("✅ Зөв, хий", True), ("❌ Болих", False)], then)

    def _waiting(self, *kinds):
        with self.guard:
            self.asks = {k: x for k, x in self.asks.items() if time.time() < x.until + 60}
            return [x for x in self.asks.values() if x.kind in kinds and not x.closed and time.time() < x.until]

    def text(self, text, doubt="", voice=False, sure=False):
        """Баталгаажсан эзний бичсэн (эсвэл хэлсэн) мөр: асуултын хариу, планы засвар эсвэл шинэ команд."""
        word = text.split()[0].lower().split("@")[0]
        if word.startswith("/"):
            self._slash(word)
            return
        if doubt:
            self._sure(text, f"{doubt} Одоо хийх үү?\n«{text}»")
            return
        yes, no = YES.fullmatch(text), NO.fullmatch(text)
        asks = self._waiting("yesno", "plan", "say")
        if (yes or no) and asks and not sure:
            if len(asks) > 1:
                self.say("Хэд хэдэн асуулт хүлээж байна. Аль нь болохыг товчоор нь дарж сонгоно уу.")
                return
            label, value = asks[0].buttons[0 if yes else 1]
            asks[0].close(value, label)
            return
        for x in self._waiting("say"):
            x.close(False, "✏️ Өөрөөр бичсэн")
        plans = self._waiting("plan")
        if plans:
            plans[-1].close(("change", text), "✏️ Засвар: " + text[:40])
            return
        self.run(text, voice)

    def _slash(self, word):
        if word in ("/boli", "/cancel", "/stop"):
            asks = self._waiting("yesno", "plan", "say", "offer")
            for x in asks:
                x.close(x.buttons[1][1], "❌ Цуцалсан")
            self.say(f"{len(asks)} асуултыг цуцаллаа." if asks else "Хүлээж буй асуулт алга. Эхэлсэн зураг, рендерийг утаснаас зогсоохгүй, дуусахыг нь хүлээнэ.")
        elif word in ("/duu", "/voice"):
            on = self.conf()["telegram_voice"] = not self.conf().get("telegram_voice")
            self.save()
            self.say("За, дуут командад дуугаар бас хариулна." if on else "За, зөвхөн бичгээр хариулна.")
        elif word == "/status":
            now, a = time.time(), self.app
            lines = [f"• {j.text[:80]} ({int(now - j.start)} сек)" for j in list(self.jobs)]
            stage = (getattr(a, "_acad_job", None) or {}).get("stage") or ("рендер хийж байна" if getattr(a, "_rendering", False) else "")
            self.say("JARVIS асаалттай. " + ("Одоо хийж байгаа:\n" + "\n".join(lines) if lines else "Таны өгсөн ажил одоо алга.") + (f"\nЯвц: {stage}" if stage else ""))
        else:
            self.say(HELP)

    def run(self, text, voice=False):
        a = self.app
        if getattr(a, "persona", "") == "kiti" and not a.JARVIS_NAME_RE.search(text):      # хүүхэд тоглож байхад горимыг нь чимээгүй солихгүй
            self.say("Компьютер дээр хүүхдийн (Кити) горим асаалттай байна. Томчуудын горимд шилжүүлж ажиллуулах бол командынхаа өмнө \"Jarvis\" гэж бичнэ үү.")
            return None
        job = Job(self, text, voice)
        with self.guard:
            self.jobs.add(job)

        def work():
            try:
                with job.on():
                    a.handle_command(text)
            finally:
                job.leave()

        def typing():
            for _ in range(12):
                if job not in self.jobs:
                    return
                self.put(lambda b, to: b.call("sendChatAction", chat_id=to, action="typing"))
                time.sleep(4.5)
        a._append("📱 УТАС: " + text)
        for fn in (work, typing):
            threading.Thread(target=fn, daemon=True).start()
        return job
