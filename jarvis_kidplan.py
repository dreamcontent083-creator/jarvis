"""Кити багш: хүүхдийн өдрийн төлөвлөгөө, даалгавар өгөх, хариуг нь буцааж авч шалгах, түвшинг тааруулах,
тоглох цагийг хязгаарлах. Эцэг эх цагийн хуваарийг тохируулна. Математикийн бодлогыг AI-гүйгээр (хариу нь заавал зөв)
үүсгэнэ; монгол, англи хэлний даалгаврыг AI бэлтгэж болно (хариуны түлхүүртэй), AI байхгүй бол бэлэн жагсаалт."""
import json
import random
import re
from datetime import datetime, timedelta

DEFAULTS = {"enabled": False, "name": "", "grade": 2, "school_return": "13:30", "bedtime": "21:00",
            "study_min": 25, "break_min": 10, "play_limit_min": 60, "weekend_study": "10:00"}

SUBJECT_MN = {"math": "Математик", "mongol": "Монгол хэл", "english": "Англи хэл"}
SUBJECT_GEN = {"math": "Математикийн", "mongol": "Монгол хэлний", "english": "Англи хэлний"}
READY_WORDS = ["бэлэн", "belen", "бэлэнболсон", "болсон", "bolson", "boljee", "дууссан", "duussan", "дуусгасан",
               "duusgasan", "хийчихсэн", "hiichihsen", "hiisen", "хийсэн", "шалга", "shalga"]
LESSON_WORDS = ["хичээл", "hicheel", "даалгавар", "daalgavar", "бодлого", "bodlogo", "сурах", "surah", "surya", "суръя"]
PLAN_WORDS = ["төлөвлөгөө", "tuluvluguu", "tolovlogoo", "хуваарь", "huvaari", "юу хийх вэ", "yu hiih ve", "yu hiih we",
              "одоо юу", "odoo yu"]
SKIP_WORDS = ["алгас", "algas", "мэдэхгүй", "medehgui", "medku", "medehgv", "дараагийн", "daraagiin", "pass"]

EN_WORDS = [("нохой", "dog"), ("муур", "cat"), ("шувуу", "bird"), ("загас", "fish"), ("морь", "horse"), ("үхэр", "cow"),
            ("улаан", "red"), ("цэнхэр", "blue"), ("ногоон", "green"), ("шар", "yellow"), ("цагаан", "white"),
            ("хар", "black"), ("нэг", "one"), ("хоёр", "two"), ("гурав", "three"), ("ном", "book"), ("үзэг", "pen"),
            ("ширээ", "table"), ("сандал", "chair"), ("гэр", "home"), ("ээж", "mother"), ("аав", "father"),
            ("ус", "water"), ("алим", "apple"), ("нар", "sun"), ("сар", "moon"), ("од", "star"), ("мод", "tree"),
            ("цэцэг", "flower"), ("сургууль", "school"), ("найз", "friend"), ("том", "big"), ("жижиг", "small")]
MN_SPELL = [("Монгол улсын нийслэл хот аль вэ?", "улаанбаатар"), ("Долоо хоногт хэдэн өдөр байдаг вэ? (тоогоор)", "7"),
            ("\"Нохой\" гэдэг үгэнд хэдэн үсэг байна? (тоогоор)", "5"), ("\"Ээж\" гэдэг үгийн эхний үсэг юу вэ?", "э"),
            ("Жилд хэдэн улирал байдаг вэ? (тоогоор)", "4"), ("Хамгийн хүйтэн улирал аль вэ?", "өвөл"),
            ("\"Ном\" гэдэг үгийн олон тоо: ном...?", "номууд"), ("Солонгын хэдэн өнгө байдаг вэ? (тоогоор)", "7")]

AI_TASK_PROMPT = """You make ONE short homework set for a Mongolian child in school grade {grade}, difficulty level {level}
of 5, subject: {subject}. 5 questions, each with ONE short, unambiguous answer (a number or a single word). For English:
ask the English word for a Mongolian word, or the Mongolian meaning of an English word. For Mongolian language: spelling,
letters, word meaning, simple grammar suited to the grade. All instructions in simple Mongolian Cyrillic.
Return ONLY JSON: {{"title": "...", "questions": [{{"q": "...", "a": "..."}}]}}"""


def _hm(s):
    h, m = (int(x) for x in re.findall(r"\d+", s)[:2])
    return h, m


def _at(day, s):
    h, m = _hm(s)
    return day.replace(hour=h, minute=m, second=0, microsecond=0)


def day_plan(settings, now=None):
    """[(эхлэх, дуусах, төрөл, тайлбар, хичээл)] — өнөөдрийн хуваарь."""
    s = dict(DEFAULTS, **(settings or {}))
    now = now or datetime.now()
    weekend = now.weekday() >= 5
    study, brk = int(s["study_min"]), int(s["break_min"])
    t = _at(now, s["weekend_study"] if weekend else s["school_return"])
    bed = _at(now, s["bedtime"])
    subj2 = "english" if now.toordinal() % 2 else "mongol"
    items = []

    def add(minutes, kind, label, subject=None):
        nonlocal t
        end = t + timedelta(minutes=minutes)
        items.append((t, end, kind, label, subject))
        t = end
    if not weekend:
        add(30, "rest", "Амрах, хооллох")
    add(study, "study", f"{SUBJECT_GEN['math']} даалгавар", "math")
    add(brk, "break", "Завсарлага: ус уух, сунгалт хийх")
    add(study, "study", f"{SUBJECT_GEN[subj2]} даалгавар", subj2)
    add(min(int(s["play_limit_min"]), 60), "play", "Тоглох цаг")
    add(15, "read", "Ном унших")
    prep = bed - timedelta(minutes=30)
    if t < prep:
        items.append((t, prep, "free", "Чөлөөт цаг (гэр бүлтэйгээ)", None))
    items.append((prep, bed, "bed", "Унтахад бэлдэх: шүдээ угаах, цүнхээ бэлдэх", None))
    return items


def plan_text(settings, now=None):
    now = now or datetime.now()
    lines = []
    for a, b, kind, label, _s in day_plan(settings, now):
        mark = "👉 " if a <= now < b else ""
        lines.append(f"{mark}{a:%H:%M}–{b:%H:%M}  {label}")
    return "Өнөөдрийн хуваарь:\n" + "\n".join(lines)


def current_block(settings, now=None):
    now = now or datetime.now()
    for blk in day_plan(settings, now):
        if blk[0] <= now < blk[1]:
            return blk
    return None


# ---------------------------------------------------------------- даалгавар
def math_task(grade, level, rnd=None):
    rnd = rnd or random.Random()
    g = max(1, min(int(grade), 6))
    lv = max(1, min(int(level), 5))
    qs = []
    for i in range(5):
        if g == 1:
            top = 10 if lv <= 2 else 20
            a, b = rnd.randint(1, top), rnd.randint(1, top)
            if rnd.random() < 0.5 and a != b:
                a, b = max(a, b), min(a, b)
                qs.append((f"{a} − {b} = ?", a - b))
            else:
                b = min(b, top - a) if a < top else 0
                qs.append((f"{a} + {b} = ?", a + b))
        elif g == 2:
            top = 20 * lv
            a, b = rnd.randint(5, top), rnd.randint(1, top)
            if rnd.random() < 0.5:
                a, b = max(a, b), min(a, b)
                qs.append((f"{a} − {b} = ?", a - b))
            else:
                qs.append((f"{a} + {b} = ?", a + b))
        elif g == 3:
            if i % 2 == 0:
                a, b = rnd.randint(2, 4 + lv), rnd.randint(2, 10)
                qs.append((f"{a} × {b} = ?", a * b))
            else:
                a, b = rnd.randint(50, 200 * lv), rnd.randint(10, 100 * lv)
                qs.append((f"{a} + {b} = ?", a + b))
        else:
            kind = i % 3
            if kind == 0:
                a, b = rnd.randint(11, 10 + 15 * lv), rnd.randint(2, 9)
                qs.append((f"{a} × {b} = ?", a * b))
            elif kind == 1:
                b, q = rnd.randint(2, 9), rnd.randint(3, 10 + 5 * lv)
                qs.append((f"{b * q} ÷ {b} = ?", q))
            else:
                a, b, c = rnd.randint(10, 99), rnd.randint(2, 9), rnd.randint(1, 50)
                qs.append((f"{a} + {b} × {c} = ?", a + b * c))
    if lv >= 4 and g >= 2:  # бодлоготой бодлого
        a, b = rnd.randint(3, 9 * g), rnd.randint(2, 9 * g)
        qs[-1] = (f"Батад {a} алим байсан. Ээж нь дахиад {b} алим өгчээ. Бат хэдэн алимтай болсон бэ?", a + b)
    return {"subject": "math", "title": "Математикийн 5 бодлого",
            "questions": [{"q": q, "a": str(a)} for q, a in qs]}


def local_task(subject, rnd=None):
    rnd = rnd or random.Random()
    if subject == "english":
        pairs = rnd.sample(EN_WORDS, 5)
        qs = []
        for mn, en in pairs:
            if rnd.random() < 0.5:
                qs.append({"q": f"\"{mn}\" гэдгийг англиар яаж хэлэх вэ?", "a": en})
            else:
                qs.append({"q": f"\"{en}\" гэдэг англи үг монголоор юу гэсэн үг вэ?", "a": mn})
        return {"subject": "english", "title": "Англи үгийн 5 асуулт", "questions": qs}
    qs = [{"q": q, "a": a} for q, a in rnd.sample(MN_SPELL, 5)]
    return {"subject": "mongol", "title": "Монгол хэлний 5 асуулт", "questions": qs}


def parse_ai_task(answer, subject):
    m = re.search(r"\{.*\}", answer or "", re.S)
    data = json.loads(m.group(0))
    qs = [{"q": str(x["q"]).strip(), "a": str(x["a"]).strip()} for x in data.get("questions", [])
          if isinstance(x, dict) and str(x.get("q", "")).strip() and str(x.get("a", "")).strip()
          and len(str(x["a"]).split()) <= 3]
    if len(qs) < 3:
        raise ValueError("too few questions")
    return {"subject": subject, "title": str(data.get("title") or f"{SUBJECT_GEN[subject]} даалгавар"),
            "questions": qs[:6]}


_FOLD = str.maketrans({"ө": "о", "ү": "у", "ё": "е", "Ө": "О", "Ү": "У", "Ё": "Е", "ö": "о", "ü": "у"})
MN_NUM = {"тэг": 0, "нэг": 1, "хоёр": 2, "гурав": 3, "дөрөв": 4, "тав": 5, "зургаа": 6, "долоо": 7, "найм": 8, "ес": 9,
          "арав": 10, "neg": 1, "hoyor": 2, "gurav": 3, "durvu": 4, "dorov": 4, "tav": 5, "zurgaa": 6, "doloo": 7,
          "naim": 8, "yes": 9, "arav": 10}


def norm(s):
    s = s.lower().strip()
    s = re.sub(r"[\"'«».,!?:;()\-]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.translate(_FOLD)  # ө=о, ү=у, ё=е (орос гартай үед)


def number_in(s):
    m = re.search(r"-?\d+", s.replace(" ", ""))
    if m:
        return int(m.group(0))
    w = norm(s)
    return MN_NUM.get(w)


def check(answer, correct, subject):
    """True/False/None (None = AI-аар шалгах хэрэгтэй)."""
    if re.fullmatch(r"-?\d+", correct.strip()):
        n = number_in(answer)
        return n is not None and n == int(correct)
    a, c = norm(answer), norm(correct)
    if not a:
        return False
    if a == c or a.split()[-1] == c or c in a.split():
        return True
    return None


class Coach:
    def __init__(self, settings, progress_path):
        self.settings = dict(DEFAULTS, **(settings or {}))
        self.path = progress_path
        try:
            self.progress = json.loads(progress_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.progress = {}
        self.progress.setdefault("levels", {})
        self.progress.setdefault("days", {})
        self.task = None          # {"subject","title","questions","given","due","idx","answers","checking"}
        self.fired = set()        # өнөөдөр сануулсан блокууд
        self.last_game = None

    # ---- хадгалах
    def save(self):
        try:
            self.path.write_text(json.dumps(self.progress, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:
            pass

    def today(self, now=None):
        key = (now or datetime.now()).strftime("%Y-%m-%d")
        return self.progress["days"].setdefault(key, {"tasks": [], "play_min": 0.0})

    def level(self, subject):
        return int(self.progress["levels"].get(subject, 2))

    # ---- даалгавар
    def new_task(self, subject, ai=None, now=None):
        now = now or datetime.now()
        grade = int(self.settings.get("grade") or 2)
        task = None
        if subject == "math":
            task = math_task(grade, self.level("math"))
        elif ai is not None:
            try:
                task = parse_ai_task(ai(AI_TASK_PROMPT.format(grade=grade, level=self.level(subject),
                                                              subject=SUBJECT_MN[subject])), subject)
            except Exception:
                task = None
        task = task or local_task(subject)
        task.update(given=now.isoformat(timespec="minutes"),
                    due=(now + timedelta(minutes=int(self.settings["study_min"]))).isoformat(timespec="minutes"),
                    idx=0, answers=[], checking=False)
        self.task = task
        return self.task_text()

    def task_text(self):
        t = self.task
        lines = [f"{i}. {q['q']}" for i, q in enumerate(t["questions"], 1)]
        return (f"📚 {t['title']}:\n" + "\n".join(lines) +
                f"\n\nДэвтэртээ хийгээрэй. Бэлэн болмогц \"бэлэн\" гэж хэлээрэй. {t['due'][11:16]} цагт би өөрөө шалгана.")

    def start_check(self):
        self.task["checking"] = True
        self.task["idx"] = len(self.task["answers"])  # завсарласан бол үлдсэнээс нь үргэлжлүүлнэ
        return ("Даалгавраа шалгая! " if not self.task["answers"] else "Үргэлжлүүлье! ") + self.ask_current()

    def ask_current(self):
        t = self.task
        i = t["idx"]
        return f"{i + 1}-р асуулт: {t['questions'][i]['q']} Хариу чинь юу вэ?"

    def answer(self, text, judge=None, translit=None):
        """Хүүхдийн хариуг шалгана. Буцаах: хариу текст. translit: латин → кирилл хөрвүүлэгч."""
        t = self.task
        q = t["questions"][t["idx"]]
        skip = any(re.search(r"(?<!\w)" + re.escape(w), text.lower()) for w in SKIP_WORDS)
        ok = False if skip else check(text, q["a"], t["subject"])
        if ok is None and translit is not None and re.search(r"[a-z]", text.lower()):
            try:
                ok = check(translit(text), q["a"], t["subject"]) or None
            except Exception:
                pass
        if ok is None and judge is not None:
            try:
                ok = judge(q["q"], q["a"], text)
            except Exception:
                ok = False
        ok = bool(ok)
        t["answers"].append({"q": q["q"], "given": text.strip()[:60], "correct": q["a"], "ok": ok})
        msg = rnd_praise() if ok else (f"Бараг л! Зөв хариу нь: {q['a']}." if not skip else
                                       f"Зүгээр дээ. Зөв хариу нь: {q['a']}.")
        t["idx"] += 1
        if t["idx"] < len(t["questions"]):
            return msg + " " + self.ask_current()
        return msg + "\n\n" + self.finish()

    def finish(self, now=None):
        t = self.task
        right = sum(1 for a in t["answers"] if a["ok"])
        total = len(t["questions"])
        pct = right * 100 // max(1, total)
        lv = self.level(t["subject"])
        if pct >= 80:
            lv2, note = min(5, lv + 1), "Маш сайн! Дараагийн удаа арай хэцүү даалгавар өгнө."
        elif pct < 50:
            lv2, note = max(1, lv - 1), "Зүгээр дээ, дараагийн удаа арай хялбараас эхэлж дасгалжуулъя."
        else:
            lv2, note = lv, "Сайн байна! Ийм түвшинд үргэлжлүүлье."
        self.progress["levels"][t["subject"]] = lv2
        self.today(now)["tasks"].append({"subject": t["subject"], "title": t["title"], "right": right, "total": total,
                                         "time": (now or datetime.now()).strftime("%H:%M"), "level": lv,
                                         "wrong": [a for a in t["answers"] if not a["ok"]][:6]})
        self.save()
        self.task = None
        stars = "⭐" * max(1, round(right * 5 / max(1, total)))
        return f"{total}-аас {right} зөв! {stars} {note}"

    # ---- тоглоом
    def play_allowed(self, now=None):
        now = now or datetime.now()
        blk = current_block(self.settings, now)
        if self.settings.get("enabled") and blk and blk[2] == "study":
            return False, "Одоо хичээлийн цаг шүү. Даалгавраа хийчихээд тоглоё!"
        used = self.today(now)["play_min"]
        if self.settings.get("enabled") and used >= int(self.settings["play_limit_min"]):
            return False, "Өнөөдрийн тоглох цаг дууслаа. Маргааш дахиад тоглоё! Одоо ном уншвал ямар вэ?"
        return True, ""

    def count_play(self, now=None):
        now = now or datetime.now()
        if self.last_game:
            gap = (now - self.last_game).total_seconds() / 60
            if gap < 3:
                self.today(now)["play_min"] = round(self.today(now)["play_min"] + gap, 1)
                self.save()
        self.last_game = now

    # ---- цагийн сануулга
    def due_events(self, now=None):
        """Одоо хэлэх ёстой зүйлс: [(төрөл, текст, хичээл)]."""
        now = now or datetime.now()
        out = []
        if not self.settings.get("enabled"):
            return out
        day = now.strftime("%Y-%m-%d")
        for a, b, kind, label, subject in day_plan(self.settings, now):
            key = f"{day} {a:%H:%M} {kind}"
            if key in self.fired or not (a <= now < a + timedelta(minutes=3)):
                continue
            self.fired.add(key)
            name = self.settings.get("name") or "найз минь"
            text = {
                "rest": f"Сайн уу, {name}! Сургуулиасаа ирлээ юу? Эхлээд хоолоо идээд амраарай. "
                        f"{b:%H:%M} цагт хичээлээ эхэлнэ шүү.",
                "study": f"{SUBJECT_GEN.get(subject, '')} цаг боллоо!",
                "break": "Сайн ажиллалаа! Одоо завсарлага: ус уугаад, жаахан сунгалт хий.",
                "play": "Тоглох цаг боллоо! Хамт тоглох уу? \"тоглоё\" гэж хэлээрэй.",
                "read": "Одоо 15 минут ном уншицгаая. Дуусаад юуны тухай уншсанаа надад ярьж өгөөрэй.",
                "free": "Чөлөөт цаг! Гэр бүлтэйгээ хамт байгаарай.",
                "bed": "Унтах цаг ойртлоо. Шүдээ угааж, маргаашийн цүнхээ бэлдээрэй. Сайхан амраарай!",
            }[kind]
            out.append((kind, text, subject))
        if self.task and not self.task["checking"] and now >= datetime.fromisoformat(self.task["due"]):
            key = f"due {self.task['given']}"
            if key not in self.fired:
                self.fired.add(key)
                out.append(("check", "Цаг боллоо!", None))
        return out

    def report(self, now=None):
        now = now or datetime.now()
        d = self.today(now)
        lines = [f"Өнөөдөр ({now:%Y-%m-%d}) {self.settings.get('name') or 'хүүхэд'}:"]
        if not d["tasks"]:
            lines.append("• Даалгавар хийгээгүй байна.")
        for t in d["tasks"]:
            wrong = "; ".join(f"{w['q']} → {w['given'] or '—'} (зөв нь {w['correct']})" for w in t["wrong"])
            lines.append(f"• {t['time']} {t['title']}: {t['total']}-аас {t['right']} зөв" + (f". Алдаа: {wrong}" if wrong
                                                                                             else ""))
        lines.append(f"• Тоглосон: ~{int(d['play_min'])} минут (хязгаар {self.settings['play_limit_min']})")
        lines.append("• Түвшин (1-5): " + ", ".join(f"{SUBJECT_MN[k]} {v}" for k, v in self.progress["levels"].items())
                     if self.progress["levels"] else "• Түвшин: одоохондоо тодорхойгүй")
        return "\n".join(lines)


def rnd_praise():
    return random.choice(["Зөв! Гоё байна!", "Яг зөв! Сайн байна!", "Зөв шүү! Ухаантай юм аа!", "Зөв! Ингээд үргэлжлүүлье!"])
