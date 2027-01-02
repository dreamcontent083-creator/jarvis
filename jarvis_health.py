"""JARVIS: AutoCAD, Blender-ийн бүх хэсгээ өөрөө шалгана ("autocad blender shalga", шинэчлэлт бүрийн дараа өөрөө).

Шалгалт нь хэрэглэгчийн бичдэг ЖИНХЭНЭ командыг цонхгүй JARVIS-ээр ажиллуулж, гарсан зургийг шалгана. Тусдаа процесс (main.py --health), өөрийн түр
хавтастай: хэрэглэгчийн план, тохиргоо, зохицол, түүх өөрчлөгдөхгүй. Гурван хэсэгтэй:
  draw     – AutoCAD-д зурах иж бүрдлүүд. AutoCAD руу хүрэхгүй, зурах үйлдлүүдийг нь шалгана.
  blender  – Blender-ийг цонхгүй асааж жижиг рендер бүрийг гаргана (JARVIS_CHECK=1).
  autocad  – AutoCAD-д ТУСДАА шинэ зураг нээж зураад, засаад, PDF, DXF гаргаад, хадгалалгүй хаана. Зөвхөн хэрэглэгч хүссэн үед.

ШИНЭ БОЛОМЖ НЭМЭХДЭЭ шалгалтыг нь хамт нэмнэ: доорх CHECKS-д, эсвэл өөрийн модульд (зэрэгцээ салбартай зөрчилдөхгүй):
  HEALTH = [("draw", "Зигзаг шал", "autocad deer 9x8 baishin zur, zig zag shaltai", {"plan": "parquet"})]
Дөрөв дэх нь юу гарах ёстой вэ (EXPECT). Аль ч шалгалтад ороогүй шинэ файлыг uncovered() олж тайланд бичнэ.
"""
import copy
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = {"draw": "AutoCAD-ийн зургийн иж бүрдэл", "blender": "Blender", "autocad": "Жинхэнэ AutoCAD"}
STUCK = 15 * 60                  # нэг шалгалт үүнээс удвал гацсан гэж үзнэ, сек
OK, WARN, FAIL = "ok", "warn", "fail"

# EXPECT (дөрөв дэх талбар):
#   after    эхлээд ажилласан байх команд: түүний планаас үргэлжилнэ
#   plan     планд орсон байх түлхүүрүүд          changed  after-ын планаас өөрчлөгдсөн байх түлхүүр
#   names    байх ёстой хуудсуудын нэр (хэсэгчилсэн)    rooms  планд байх ёстой өрөөнүүд
#   style    планы хэв маягийн түлхүүр
#   sheets   AutoCAD-ийн хуудасны доод тоо        files    гарах файлын төрлүүд ("png pdf html"); зураг нь хоосон биш байх ёстой
HOUSE = "autocad deer 1 davhar 12x10 baishin zur, 3 untlagiin oroo"
OFFICE = "autocad deer 18x8 office interior zur 12 hun"
BAR = "autocad deer 16x8 bar interior zur 30 suudal"
SHOP = "autocad deer 12x8 huvtsasnii delguur interior zur"
CHECKS = [
    ("draw", "Өрөөний план", "autocad deer 6x4 uruu zur", {"sheets": 1}),
    ("draw", "1 давхар байшин, бүрэн иж бүрдэл", HOUSE, {"sheets": 15, "plan": "facade light lamps wallart ceilings windows veneer papers paints sconces"}),
    ("draw", "2 давхар байшин, гараж", "autocad deer 2 davhar 15x11 garajtai baishin zur", {"sheets": 20}),
    ("draw", "Зөвхөн план", "autocad deer 10x9 baishin zur, zuvhun plan", {"sheets": 1}),
    ("draw", "Баганатай план", "autocad deer 10x9 baishin zur, zuvhun plan, baganatai 400x400 8d16 hamut d8 200 hamgaalalt 30 B25", {"sheets": 2}),
    ("draw", "Баганын огтлол, арматур", "autocad bagana zur 400x400 8d16 d8/200 hamgaalalt 30 B25", {"sheets": 1}),
    ("draw", "Кондо байр", "autocad deer 3 oroo condo zur", {"sheets": 10}),
    ("draw", "Оффис", OFFICE, {"sheets": 8, "plan": "light ceilings wallart"}),
    ("draw", "Бар", BAR, {"sheets": 8, "plan": "light ceilings wallart"}),
    ("draw", "Кофе шоп", "autocad deer 16x8 kofe shop interior zur 35 suudal", {"sheets": 8}),
    ("draw", "Лаунж", "autocad deer 20x15 launj interior zur", {"sheets": 8}),
    ("draw", "Ресторан", "autocad deer 18x10 restoran interior zur 40 suudal", {"sheets": 8}),
    ("draw", "Хувцасны дэлгүүр", SHOP, {"sheets": 8}),
    ("draw", "Үсчин салон", "autocad deer 12x8 uschnii salon interior zur", {"sheets": 8}),
    ("draw", "Спа, массаж", "autocad deer 16x10 spa interior zur", {"sheets": 8}),
    ("draw", "Зигзаг шал", "zochnii oroond hushga shevron shal tavi", {"after": HOUSE, "changed": "parquet", "sheets": 15}),
    ("draw", "Хивсэнцэр", "50x50 saaral droj devs", {"after": OFFICE, "changed": "carpets", "sheets": 8}),
    ("draw", "Ханын обой", "untlagiin oroond tsetsegtei oboi naa", {"after": HOUSE, "changed": "papers", "sheets": 15}),
    ("draw", "Ханын загвар", "untlagiin oroonii haniig numan bolgo", {"after": HOUSE, "changed": "wallart", "sheets": 15}),
    ("draw", "Таазны загвар", "zochnii oroonii taaziig kesson bolgo", {"after": HOUSE, "changed": "ceilings", "sheets": 15}),
    ("draw", "Ханын гэрэл", "untlagiin haniin gerliig oor bolgo", {"after": HOUSE, "changed": "sconces", "sheets": 15}),
    ("draw", "Модон өнгөлгөө", "modon haniig tsaivar bolgo", {"after": HOUSE, "changed": "veneer", "sheets": 15}),
    ("draw", "Цонхны загвар", "tsonhnuudiig har metall ramtai bolgo", {"after": HOUSE, "changed": "windows", "sheets": 15}),
    ("draw", "Фасад", "fasadiig toosgon bolgo", {"after": HOUSE, "changed": "facade", "sheets": 15}),
    ("draw", "Ил бетон тааз, хана", "beton taaz hanatai offis 18x10 zur", {"sheets": 8}),
    ("draw", "Каталогийн зургууд", ["hanii zagvar haruul", "haniin gerliin zagvar haruul", "oboinii songolt haruul", "drojiin songolt haruul", "zig zag shalnii songolt haruul",
                                      "veneer-iin ongo haruul", "gerliin san haruul", "tsonhnii zagvar haruul"], {"after": HOUSE, "files": "png", "count": 6}),
    ("draw", "Өнгөт танилцуулгын план", "ongotoi plan gargaa", {"after": HOUSE, "files": "png"}),
    ("draw", "Гал тогооны хэмжээст 3D зураг", "gal togoog hemjeest 3d zurag zur", {"after": HOUSE, "files": "pdf"}),
    ("draw", "Өнгө, материалын зохицол", "gal togoog travertin, tsars mod, mat shargal lak, huren gantig, hurel shil zohitsoloor hii", {"after": HOUSE, "keep": True}),
    ("draw", "Олон давхар барилгын 3D", "9 davhar 15x45 shavar fasadtai tagttai oron suuts web 3d hii", {"files": "html"}),
    ("draw", "AutoCAD план → 3D", "@cad3d", {"after": HOUSE}),
    ("blender", "Blender асах, видео карт", "@blender", {}),
    ("blender", "Энгийн дүрс, рендер", "blender deer ulaan kub render hii", {"files": "png"}),
    ("blender", "Айлын өрөөний рендер", "zochnii oroonii render hii turgen", {"after": HOUSE, "files": "png"}),
    ("blender", "Гал тогооны рендер", "gal togoonii render hii turgen", {"after": HOUSE, "files": "png"}),
    ("blender", "Ханын дэлгээсийн рендер", "zochnii oroonii haniin delgees render hii turgen", {"after": HOUSE, "files": "png"}),
    ("blender", "Гадна талын рендер", "gadna talaas render hii", {"after": HOUSE, "files": "png"}),
    ("blender", "Гадна талын оройн рендер: үүл, мод, фасадын гэрэл", "gadna talaas oroin render hii", {"after": HOUSE, "files": "png"}),
    ("blender", "Гадна талын өвлийн рендер, ар тал", "gadna talaas ardaas uvliin render hii", {"after": HOUSE, "files": "png"}),
    ("blender", "Оффисын рендер", "ajliin talbai render hii turgen", {"after": OFFICE, "files": "png"}),
    ("blender", "Барын рендер", "bariin render hii turgen", {"after": BAR, "files": "png"}),
    ("blender", "Дэлгүүрийн рендер", "zaaliin render hii turgen", {"after": SHOP, "files": "png"}),
    ("blender", "Кофе шопын рендер", "zaaliin render hii turgen", {"after": "autocad deer 16x8 kofe shop interior zur 35 suudal", "files": "png"}),
    ("blender", "Рестораны рендер: хөшиг, ургамал", "zaaliin render hii turgen", {"after": "autocad deer 18x10 restoran interior zur 40 suudal", "files": "png"}),
    ("blender", "Каркас байшингийн рендер", "14x10 3 davhar metal karkas baishin render hii", {"files": "png"}),
    ("blender", "SketchUp загварын рендер", "@su_model", {}),
    ("blender", "Дэлгүүрийн гудамж тал: оройн тэнгэр, мод, гэрэлт хаяг", "gadna talaas render hii turgen", {"after": SHOP, "files": "png"}),
    ("blender", "Хөтчөөр үздэг 3D план", "web 3d plan gargaj ug", {"after": HOUSE, "files": "html"}),
    ("blender", "Өрөөний 360° зураг", "zochnii oroonii 360 render hii turgen", {"after": HOUSE, "files": "html"}),
    ("autocad", "Холбогдох, тусдаа шинэ зураг нээх", "@acad_open", {}),
    ("autocad", "Зурах, хуудас, DWG хадгалах", "@acad_draw", {}),
    ("autocad", "Зурсан планаа буцааж таних", "@acad_info", {}),
    ("autocad", "Зурсан дээрээ засах", "@acad_edit", {}),
    ("autocad", "PDF гаргах", "@acad_pdf", {}),
    ("autocad", "Нээлттэй зургийг 3D болгох", "@acad_3d", {}),
]
# Шалгалтын жагсаалтыг зохиох үед (v24.9) байсан файлууд. Үүнээс хойш нэмэгдсэн файл өөрийн HEALTH-гүй бол uncovered() тайланд гаргана.
KNOWN = set("""acad acadpro arch brain cad3d cadroom cafe carpet catalog ceiling check code condo cost delta detail dream dxf elev facade fileops files finish fronts
    furnish games gold harmony health hint house housepic ideas image interior keys kidplan kitchen kitchen3d lamps lang layout light mep models norms
    office officeedit paint palette palettewin parquet plan planner planview render3d rules sconce screen screens shop shopsign sketchup skills story
    struct styles su3d sumat system tales tower trend tts update veneer venue wallpaint wallpaper walls web3d window""".split())
KNOWN_3D = set("""bake_body bake_garments bake_goods bake_posters bake_soft jarvis_archviz jarvis_bpy_helpers jarvis_bridge jarvis_garment jarvis_interior3d
    jarvis_models3d jarvis_nature jarvis_shop3d jarvis_shopsign3d jarvis_soft jarvis_web3d""".split())


class Skip(Exception):
    """Энэ компьютерт шалгах боломжгүй (жишээ нь программ суугаагүй)."""


class Bad(Exception):
    pass


# ---------- Цонхгүй JARVIS ----------
class _Any:
    """tk цонхны орлуулагч: ямар ч дуудлагыг хүлээж аваад юу ч хийхгүй."""

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return _Any()

    def __call__(self, *a, **k):
        return _Any()

    def __bool__(self):
        return False


class _Now:
    """threading.Thread-ийн орлуулагч: ажлыг шууд, дарааллаар нь хийнэ."""

    def __init__(self, target=None, args=(), kwargs=None, daemon=None, name=None):
        self.job = (target, args, kwargs or {})

    def start(self):
        f, a, k = self.job
        if f:
            f(*a, **k)

    def join(self, *a):
        pass


ERROR = re.compile(r"\b[A-Z]\w*(?:Error|Exception)\b|failed|Traceback")
# Интернэт, татаагүй 3D загвартай холбоотой мөр: JARVIS өөрөө нөөц замаар үргэлжилдэг, эвдрэл биш
NET = re.compile(r"URLError|HTTPError|ConnectionError|[Tt]imeout|timed out|^catalog:|^3d library \w+:|^sheet:")


def app(M, tmp):
    """Жинхэнэ JarvisApp, гэхдээ цонх, дуу, AI, интернэтгүй, өөрийн түр хавтастай. M = main модуль. Зөвхөн тусдаа процесст дуудна: main-ийг өөрчилнө."""
    import threading
    tmp = Path(tmp)
    real, conf = M.DATA_DIR, dict(M.CONFIG)
    data = tmp / "data"
    data.mkdir(parents=True, exist_ok=True)
    M.DATA_DIR, M.JarvisApp.SAVED_PLAN, M.JarvisApp.BLENDER_INBOX = data, data / "last_plan.json", tmp / "inbox"
    M.LOG_FILE = data / "jarvis.log"
    M.save_config = lambda: None
    M.CONFIG.clear()
    M.CONFIG.update(M.DEFAULT_CONFIG, speak_replies=False, wake_word_enabled=False, auto_update_check=False, check_ai=False, brain_hud_v2=False,
                    start_minimized=False, **{k: v for k, v in conf.items() if k.endswith("_path")})
    Path.home = classmethod(lambda cls: tmp)                       # Pictures\JARVIS, Documents\JARVIS руу хуудас, рендер үлдээхгүй
    now = types.ModuleType("threading")
    now.__dict__.update(threading.__dict__)
    now.Thread = type("Never", (_Now,), {"start": lambda s: None})
    M.threading = now
    opened, logs = [], []
    M.log = lambda m: logs.append(str(m))
    os.startfile = lambda p, *a: opened.append(str(p))
    M.webbrowser.open = lambda *a, **k: True
    M.jarvis_system.focus_program = lambda *a, **k: False
    M.jarvis_system.is_running = lambda *a, **k: False             # draw, blender хэсэг нээлттэй программд хүрэхгүй
    live = M.jarvis_acad.connect

    def off(start=True):
        raise M.jarvis_acad.AcadError("шалгалтын үед AutoCAD руу холбогдохгүй")
    M.jarvis_acad.connect = off

    def offline(*a, **k):
        raise M.jarvis_catalog.CatalogError("шалгалтын үед сайт уншихгүй")
    M.jarvis_catalog.Web.get = offline
    if os.name == "nt":
        M.jarvis_screen.Screen = lambda *a: None

    class Headless(M.JarvisApp):
        def __init__(self):
            self.said, self.gaps, self.opened, self.logs, self.res, self.connect, self.draws = [], [], opened, logs, None, live, False
            super().__init__(_Any(), hidden=True)

        def _library(self):                                        # компьютерт татсан 3D загваруудаар; шинээр татахгүй
            lib = M.jarvis_models.Library(real / "3d_library", M.log)
            lib.save = lambda: None

            def fetch(k):
                p = lib.have(k)
                if not p:
                    raise FileNotFoundError("татаагүй")
                return p
            lib.fetch = fetch
            return lib

        def _acad_run(self, res, what, edit=None):
            self.res = res
            return super()._acad_run(res, what, edit) if self.draws else True

        def _acad_dxf_fallback(self, res, out_dir, what, error, checks):
            raise Bad(f"AutoCAD зурсангүй: {error}")

    quiet = {n: (lambda self, *a, **k: None) for n in ("_build_ui", "_poll_ui_queue", "ui", "_speak", "set_hud", "_wire_brain", "brain_flash", "set_status")}
    for n, f in quiet.items():
        setattr(Headless, n, f)
    Headless._append = lambda self, t: self.said.append(str(t))
    Headless._ai_attempts = lambda self, mongolian=False: []
    Headless._claude_ready = lambda self, use: False                 # шалгалт төлбөртэй AI дуудахгүй
    Headless.ask_yes_no = lambda self, *a: True
    Headless.plan_review = lambda self, *a, **k: ("draw", None)
    Headless.note_gap = lambda self, kind, detail, request="": self.gaps.append(f"{kind}: {detail}")
    a = Headless()
    now.Thread = _Now
    return a


def _picture(path):
    """Зураг хоосон (нэг өнгө, хар, цагаан) эсвэл материал нь алга (ягаан) бол шалтгаан, үгүй бол ''."""
    from PIL import Image, ImageStat
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((240, 240))
        st = ImageStat.Stat(im.convert("L"))
        data = im.tobytes()
    if st.stddev[0] < 3:
        return "зураг хоосон, нэг өнгөтэй"
    if not 4 < st.mean[0] < 252:
        return "зураг бараг бүхэлдээ " + ("хар" if st.mean[0] < 100 else "цагаан")
    n = len(data) // 3
    pink = sum(data[i] > 220 and data[i + 1] < 60 and data[i + 2] > 220 for i in range(0, n * 3, 3))
    return "зарим материалын зураг олдсонгүй (ягаан өнгөтэй)" if pink > n * 0.02 else ""


def _hide(text):
    """Тайланд хэрэглэгчийн нэртэй зам, түлхүүр оруулахгүй."""
    text = re.sub(r"(?i)([a-z]:[\\/]+users[\\/]+|/home/|/Users/)[^\\/\s\"']+", r"\1~", str(text))
    return re.sub(r"\b(?:(?:AIza|nvapi-|sk-|ghp_|EAA)[\w\-]{8,}|\d{5,}:[\w\-]{30,})", "***", text)


class Box:
    """Нэг процессын шалгалтууд: цонхгүй JARVIS, түүний суурь планууд, Blender, AutoCAD-ийн холбоо."""

    def __init__(self, M, tmp):
        self.M, self.tmp, self.app, self.base = M, Path(tmp), app(M, tmp), {}
        self.facts = {}                 # тайлангийн толгойд: AutoCAD, Blender-ийн хувилбар, видео карт
        self.cad = self.doc = self.back = None

    # ----- команд -----
    def say(self, cmd):
        """Командыг хэрэглэгч бичсэн мэт ажиллуулна. Дотор нь баригдсан алдааг ч Bad болгож гаргана."""
        import random
        a = self.app
        for x in (a.said, a.gaps, a.opened, a.logs):
            x.clear()
        a.res, a.mode, a._acad_job, a._rendering = None, "chat", None, False
        random.seed(cmd)                # хэв маяг, загвар нь санамсаргүй: дахин шалгахад ижил байх ёстой
        a._handle_command(cmd)
        bad = list(a.gaps) + [x for x in a.logs if ERROR.search(x) and not NET.search(x)]
        if bad:
            raise Bad(bad[0][-500:])

    def start(self, cmd):
        """after: суурь планыг нэг л удаа зуруулж, дараагийн шалгалт бүрд хуулбарыг нь өгнө."""
        a = self.app
        a.last_app = a._metal = None       # өмнөх шалгалтын хавтан, дээврийн зураг үргэлжлэхгүй
        if cmd not in self.base:
            a._last_plan = None
            self.say(cmd)
            if not a._last_plan:
                raise Bad(f"суурь план гарсангүй ({cmd})")
            self.base[cmd] = a._last_plan
        a._last_plan = copy.deepcopy(self.base[cmd])
        a.last_app = "autocad"

    def command(self, cmds, want):
        a = self.app
        a._last_plan = a.last_app = None
        a._plan_variants = []
        if want.get("after"):
            self.start(want["after"])
        before = copy.deepcopy((a._last_plan or {}).get("plan") or {})
        files = []
        for cmd in [cmds] if isinstance(cmds, str) else cmds:
            since = time.time() - 2
            self.say(cmd)
            files += a.opened or [str(p) for d in ("Pictures", "data") for p in (self.tmp / d).rglob("*.*") if p.stat().st_mtime > since and p.suffix in (".png", ".pdf", ".html")]
        plan = (a._last_plan or {}).get("plan") or {}
        if want.get("sheets") or want.get("plan") or want.get("changed"):
            if not a.res:
                raise Bad("зураг гарсангүй. " + " / ".join(a.said[-2:])[-300:])
            n = len(a.res["sheets"])
            if n < want.get("sheets", 1):
                raise Bad(f"{n} хуудас гарлаа, дор хаяж {want['sheets']} байх ёстой")
            empty = [sh["name"] for sh in a.res["sheets"] if not sh.get("ops") and not sh.get("paper")]
            if empty:
                raise Bad("хоосон хуудас: " + ", ".join(empty[:4]))
            if want.get("style", plan.get("style")) != plan.get("style"):
                raise Bad(f"хэв маяг нь {plan.get('style')}, {want['style']} байх ёстой")
            gone = [k for k in want.get("plan", "").split() if not plan.get(k)]
            if gone:
                raise Bad("планд ороогүй: " + ", ".join(gone))
            names = " | ".join(sh["name"] for sh in a.res["sheets"])
            gone = [k for k in want.get("names", ()) if k not in names] + [k for k in want.get("rooms", ()) if not any(r["name"] == k for lv in plan["levels"] for r in lv["rooms"])]
            if gone:
                raise Bad("хуудас, өрөө алга: " + ", ".join(gone))
            k = want.get("changed")
            if k and json.dumps(plan.get(k), sort_keys=True) == json.dumps(before.get(k), sort_keys=True):
                raise Bad(f"команд ажилласан ч планд өөрчлөлт ороогүй ({k})")
            if self.M.jarvis_dxf.write(a.res, str(self.tmp / "t.dxf")) is None and (self.tmp / "t.dxf").stat().st_size < 1000:
                raise Bad("DXF файл хоосон")
            # Зургийн хянагч (jarvis_check): зураг гарсан ч нормын, тулгалтын зөрчил байвал анхааруулна
            wrong = [f"{c[1]}: {c[2]}" for c in a.res["checks"] if c[0] == "fail"]
            if wrong:
                return WARN, f"{n} хуудас гарсан, хянагч: " + "; ".join(wrong[:2])
            return OK, f"{n} хуудас"
        if want.get("files"):
            kinds = ["." + k for k in want["files"].split()]
            got = [f for f in dict.fromkeys(files) if Path(f).suffix.lower() in kinds and Path(f).is_file()]
            if len(got) < want.get("count", 1):
                raise Bad(f"файл гарсангүй ({len(got)}/{want.get('count', 1)}). " + " / ".join(a.said[-2:])[-300:])
            for f in got:
                if Path(f).stat().st_size < 2000:
                    raise Bad(f"{Path(f).name} файл хоосон")
                why = _picture(f) if f.lower().endswith(".png") else ""
                if why:
                    raise Bad(f"{Path(f).name}: {why}")
            return OK, f"{len(got)} файл"
        text = " / ".join(a.said)
        if re.search(r"ойлгосонгүй|чадсангүй|амжилтгүй", text):
            raise Bad(text[-300:])
        return OK, ""

    def bundle(self, want):
        """Захиалагчид өгөх багц (jarvis_bundle): файл бүр хавтсанд гарч, нээгддэг эсэх. mine: AutoCAD-ийн туршилтын зургаас."""
        B, a = self.M.jarvis_bundle, self.app
        if want.get("mine"):
            self._mine()
            if not (a._last_plan or {}).get("dwg"):
                raise Skip("туршилтын зураг хадгалагдаагүй тул шалгаагүй")
            a.last_app = "autocad"
        else:
            self.start(HOUSE)
        self.say(want["cmd"])
        out = Path(next((p for p in a.opened if "zahialagch" in p), ""))
        kinds = {Path(n).suffix[1:]: n for n in B.NAMES.values()}
        gone = [k for k in want["files"].split() if not (out / kinds[k]).is_file() or (out / kinds[k]).stat().st_size < 1000]
        if not a.opened or gone:
            raise Bad("багцад ороогүй: " + ", ".join(gone) + ". " + " / ".join(a.said[-1:])[-300:])
        from openpyxl import load_workbook
        rows = load_workbook(out / kinds["xlsx"])["Өнгөлгөө"].max_row
        if rows < 6:
            raise Bad("материалын тооцоо хоосон")
        if "pdf" in want["files"]:
            from pypdf import PdfReader
            if not PdfReader(str(out / kinds["pdf"])).pages:
                raise Bad("PDF хоосон")
        return OK, f"{len(list(out.iterdir()))} файл"

    # ----- Blender -----
    def need_blender(self):
        exe = self.app._find_program("blender")
        if not exe:
            raise Skip("Blender олдсонгүй. Суулгасан бол Тохиргоонд blender.exe-ийн замыг оруулна")
        return exe

    def blender(self, want):
        exe = self.need_blender()
        code = ("import sys, bpy; sys.path.insert(0, %r); import jarvis_interior3d, jarvis_archviz, jarvis_web3d; "
                "print('JARVIS_HEALTH', bpy.app.version_string, jarvis_interior3d.device(), "
                "';'.join(x.name for x in getattr(getattr(bpy.context.preferences.addons.get('cycles'), 'preferences', None), 'devices', []) if x.use), sep='|')" % str(HERE / "blender"))
        p = subprocess.run([exe, "-b", "--factory-startup", "--python-exit-code", "1", "--python-expr", code], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=300, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        m = re.search(r"JARVIS_HEALTH\|(.*?)\|(.*?)\|(.*)", p.stdout or "")
        if not m:
            raise Bad("Blender цонхгүй асахгүй байна: " + ((p.stderr or p.stdout or "").strip()[-400:] or f"код {p.returncode}"))
        ver, dev, names = m.groups()
        self.facts["Blender"] = f"{ver}, {names or dev}"
        if dev != "GPU":
            return WARN, f"Blender {ver}. Видео картыг ашиглаж чадахгүй байгаа тул рендер процессороор, удаан явна"
        return OK, f"{ver}, {names}"

    def su_model(self, want):
        """SketchUp-гүйгээр: жижиг OBJ хайрцгийг загварын оронд рендерлэнэ."""
        exe = self.need_blender()
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            v = [(x, y, z) for z in (0, 3) for x, y in ((0, 0), (8, 0), (8, 6), (0, 6))]
            f = ((1, 4, 3, 2), (5, 6, 7, 8), (1, 2, 6, 5), (2, 3, 7, 6), (3, 4, 8, 7), (4, 1, 5, 8))
            (d / "model.obj").write_text("".join("v %s %s %s\n" % p for p in v) + "".join("f %s %s %s %s\n" % q for q in f), encoding="utf-8")
            (d / "view.json").write_text(json.dumps({"eye": [-8, -12, 1.7], "target": [4, 3, 1.5], "perspective": True, "fov": 40, "faces": 6}), encoding="utf-8")
            p = subprocess.run([exe, "-b", "--factory-startup", "-P", str(HERE / "blender" / "jarvis_archviz.py"), "--", str(d / "view.json"), str(d / "out.png"), "evening", "preview", "sketchup"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=600, env=dict(os.environ, JARVIS_CHECK="1"), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if "JARVIS_ARCHVIZ_DONE" not in (p.stdout or "") or not (d / "out.png").exists():
                raise Bad("SketchUp загварын рендер гарсангүй: " + (p.stderr or p.stdout or "").strip()[-300:])
            return OK, f"{(d / 'out.png').stat().st_size // 1024} KB"

    # ----- Дэлгүүрийн буйдангийн өөрийнх нь 3D файл (интернэт, хэрэглэгчийн сангүй) -----
    @staticmethod
    def _sofa_glb(path):
        """Сайтаас гардаг шиг 1 нэгжид багтсан, урт тал нь буруу тэнхлэгт, түшлэг нь урд талдаа байгаа жижиг буйдан."""
        import struct
        pts, tri = [], []
        for x0, x1, y0, y1, z0, z1 in ((-0.2, 0.2, 0, 0.2, -0.5, 0.5), (0.12, 0.2, 0.2, 0.4, -0.5, 0.5)):      # суудал, түшлэг; glTF: Y дээш
            n = len(pts)
            pts += [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
            tri += [n + i for i in (0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3)]
        v, f = b"".join(struct.pack("<3f", *p) for p in pts), struct.pack(f"<{len(tri)}H", *tri)
        doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}], "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
               "buffers": [{"byteLength": len(v + f)}], "bufferViews": [{"buffer": 0, "byteLength": len(v)}, {"buffer": 0, "byteOffset": len(v), "byteLength": len(f)}],
               "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(pts), "type": "VEC3", "min": [min(p[i] for p in pts) for i in range(3)], "max": [max(p[i] for p in pts) for i in range(3)]},
                             {"bufferView": 1, "componentType": 5123, "count": len(tri), "type": "SCALAR"}]}
        j, b = json.dumps(doc).encode(), v + f
        j, b = j + b" " * (-len(j) % 4), b + bytes(-len(b) % 4)
        Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(b)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(b), b"BIN\0") + b)

    def shopmodel(self, want):
        """Зураг татах, татсан файлыг тухайн бараанд л холбох, эргүүлэх, салгах: командаар нь."""
        a, S, D = self.app, self.M.jarvis_shopmodel, self.M.jarvis_models
        self.start(HOUSE)
        row = {"name": "Буйдан Beige", "size": "2200x950x800 мм", "url": "https://next.mn/mn/product/test", "price": 900000, "brand": "", "code": "", "date": "2027-01-02"}
        plan = a._last_plan["plan"]
        plan["products"] = {"sofa": row}
        page = '<meta property="og:image" content="https://cdn.next.mn/a.png?1&amp;b=2"/><meta property="og:image:width" content="553"/>'
        if S.photos(page, row["url"]) != ["https://cdn.next.mn/a.png?1&b=2"]:
            raise Bad("барааны зургийн хаяг уншигдсангүй")
        root = self.tmp / "shopmodel"
        lib, real = D.Library(root), a._library
        web = types.SimpleNamespace(get=lambda u: page, allowed=lambda u: True)
        pic, why = S.photo(lib, types.SimpleNamespace(web=web), row, lambda u: b"\x89PNG\r\n\x1a\n" + bytes(50))
        if not pic:
            raise Bad("барааны зураг хадгалагдсангүй: " + why)
        down = self.tmp / "Downloads"
        down.mkdir(exist_ok=True)
        a._library = lambda: lib
        try:
            self.M.threading.Thread, never = _Now, self.M.threading.Thread
            try:
                self.say("songoson buidang 3d bolgo")
                if not any(str(pic.parent) == p for p in a.opened) or not lib.data.get("asked"):
                    raise Bad("зургийн хавтас нээгдсэнгүй: " + " / ".join(a.said)[-300:])
                self._sofa_glb(down / "sample.glb")
                os.utime(down / "sample.glb", (time.time() + 5,) * 2)
                self.say("3d file belen")
                sc = {"bought_sofa": S.bought(plan)}
                got = S.models(lib, sc).get("sofa")
                if not got or got[0]["size"] != [2.2, 0.95, 0.8]:
                    raise Bad("3D файл бараанд холбогдсонгүй: " + " / ".join(a.said)[-300:])
                if S.models(lib, {"bought_sofa": {"url": row["url"] + "2", "size": [None] * 3}}):
                    raise Bad("өөр буйданд энэ файл орж байна")
                self.say("buidangiin 3d zagvariig erguul")
                if S.models(lib, sc)["sofa"][0]["turn"] != 180:
                    raise Bad("загвар эргэсэнгүй: " + " / ".join(a.said)[-300:])
                self.say("buidangiin 3d zagvariig has")
                if S.models(lib, sc):
                    raise Bad("загвар салсангүй")
            finally:
                self.M.threading.Thread = never
        finally:
            a._library = real
        (down / "bad.glb").write_bytes((down / "sample.glb").read_bytes()[:300])
        if not S.check(down / "bad.glb"):
            raise Bad("дутуу татагдсан файлыг таньсангүй")
        wrong = [t for t, w in (("songoson buidang 3d bolgo", "make"), ("сонгосон буйданг 3д болго", "make"), ("3d failaa tatsan", "file"), ("3д файл бэлэн", "file"), ("3d sangaas buidan hai", None),
                                ("buidantai zochnii oroog 3d bolgo", None), ("web 3d plan gargaj ug", None), ("buidang tsonh ruu erguul", None), ("pdf plang 3d bolgo", None)) if S.request(t) != w]
        if wrong:
            raise Bad("команд буруу танигдлаа: " + ", ".join(wrong))
        return OK, "зураг, файл, эргүүлэх, салгах"

    def shopmodel_3d(self, want):
        """Буруу тал руугаа харсан загвар зөв эргэж, барааны бичсэн хэмжээгээр тавигдана."""
        exe, f = self.need_blender(), self.tmp / "sofa_test.glb"
        self._sofa_glb(f)
        code = ("import sys, bpy; sys.path.insert(0, %r); import jarvis_interior3d as I; I.M.MODELS['sofa'] = [{'key': 'shop:test', 'file': %r, 'size': [2.2, 0.95, 0.8], 'turn': 0}]; "
                "old = set(bpy.data.objects); I.sofa(lambda u, v, z: (u, v, z), 2.2, 0.95); bpy.context.view_layer.update(); o = [o for o in bpy.context.scene.objects if o not in old][0]; "
                "p = [o.matrix_world @ v.co for v in o.data.vertices]; t = [q.y for q in p if q.z > 0.7]; "
                "print('JARVIS_SOFA', *[round(max(q[i] for q in p) - min(q[i] for q in p), 2) for i in range(3)], round(sum(t) / len(t), 2), sep='|')") % (str(HERE / "blender"), str(f))
        p = subprocess.run([exe, "-b", "--factory-startup", "--python-exit-code", "1", "--python-expr", code], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=300, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        m = re.search(r"JARVIS_SOFA\|(.*?)\|(.*?)\|(.*?)\|(\S+)", p.stdout or "")
        if not m:
            raise Bad("загвар тавигдсангүй: " + (p.stderr or p.stdout or "").strip()[-300:])
        L, D, H, back = map(float, m.groups())
        if (L, D, H) != (2.2, 0.95, 0.8) or back > 0.3:          # T: v=0 нь хана, түшлэг тэр талдаа
            raise Bad(f"хэмжээ эсвэл харах зүг буруу: {L}x{D}x{H}, түшлэг {back}")
        return OK, "хэмжээ, харах зүг зөв"

    # ----- Пэйжийн чатын хариу (интернэт, AI-гүй) -----
    def page_reply(self, want):
        text, _ = self.app._page_draft("5*8 baishin barina")
        gone = [k for k in ("5x8", "Унтлагын өрөө", "Угаалгын өрөө", "Хана:", "инженер") if k not in text]
        if gone or self.M.jarvis_page.warnings(text):
            raise Bad("хариу дутуу: " + ", ".join(gone or self.M.jarvis_page.warnings(text)))
        job = self.M.jarvis_page.picture_job("4*6 zochnii oroo", self.app._has)
        if len(job.get("styles") or []) != 3 or not self.M.jarvis_page.picture_job("oroogoo goyo bolgoh", self.app._has).get("ask"):
            raise Bad("төлсөн захиалагчийн зургийн санаа буруу")
        return OK, f"{len(text)} тэмдэгт, 3 зургийн санаа"

    # ----- Утас: дуураймал Telegram-аар. Интернэт, хэрэглэгчийн бот руу хүрэхгүй -----
    def phone(self, want):
        P, sent = self.M.jarvis_phone, []
        me = {"telegram_token": "123456789:" + "x" * 35, "telegram_owner": {"bot": "123456789", "user": 7}}
        with tempfile.TemporaryDirectory() as d:
            ph = P.Phone(self.app, lambda: me, lambda: None, d, lambda t: None)
            ph.run, ph.say = lambda text, voice=False: sent.append(text), lambda text: None
            msg = lambda user, text, date=1000, **k: {"update_id": 1, "message": {"from": {"id": user}, "chat": {"id": user, "type": "private"}, "date": date, "text": text, **k}}
            ph.take(msg(8, "untraa"), 1000)                                   # танихгүй хүн
            ph.take(msg(7, "untraa", date=1), 1000)                           # хуучин команд: эхлээд асууна
            if sent or len(ph._waiting("say")) != 1:
                raise Bad("танихгүй хүний эсвэл хуучин командыг биелүүлж байна")
            ph.take(msg(7, "render hii"), 1000)
            if sent != ["render hii"] or ph._waiting("say"):
                raise Bad("командыг хүлээж авсангүй")
        try:
            import numpy
            import soundfile
            f = io.BytesIO()
            soundfile.write(f, numpy.sin(numpy.arange(48000) / 20).astype("float32"), 48000, format="OGG", subtype="OPUS")
            data, rate = P.pcm(f.getvalue())
        except ImportError:
            return WARN, "дуут мессеж таних сан (soundfile) суугаагүй, install.bat ажиллуулна уу. Бичгэн команд ажиллана"
        if rate != 16000 or abs(len(data) / 32000 - 1) > 0.1:
            raise Bad("дуут мессежийг хөрвүүлсэнгүй")
        return OK, "зөвхөн холбосон хүнээс команд авна, дуут мессеж уншина"

    # ----- Claude: сүлжээ, төлбөргүй. Түлхүүргүй бол оролцохгүй, зардлыг зөв тоолдог эсэх -----
    def claude_ready(self, want):
        C = self.M.jarvis_claude
        with tempfile.TemporaryDirectory() as d:
            m = C.Meter(d)
            m.add("claude-sonnet-5-6", 1_000_000, 100_000)
            if abs(m.month()["usd"] - 3.0) > 1e-6 or not C.key_problem("AIza123"):
                raise Bad("зардлын тооцоо буруу")
            try:
                C.ask("x", C.DEFAULT_MODEL, [{"role": "user", "content": "a"}], m, 3.0)
                raise Bad("сарын хязгаар ажиллахгүй байна")
            except C.Error as e:
                if e.reason != "limit":
                    raise Bad(str(e))
        # Ажил бүр нэг л AI-д очно; түлхүүр, зөвшөөрөлгүй бол Claude огт оролцохгүй
        app, conf = self.M.JarvisApp, self.M.CONFIG
        keep = {k: conf.get(k) for k in ("claude_api_key", "claude_ok", "claude_draw_ok", "claude_scope", "claude_page")}
        who = types.SimpleNamespace(mode="chat", persona="jarvis", file_context=None)
        gets = lambda **c: conf.update(c) or [u for u in ("page", "draw", "draw?") if app._claude_ready(who, u)]
        try:
            key = "sk-ant-" + "a" * 40
            got = [gets(claude_api_key="", claude_ok=True, claude_draw_ok=True, claude_scope="draw", claude_page=True), gets(claude_api_key=key),
                   gets(claude_draw_ok=None), gets(claude_draw_ok=False), gets(claude_scope="all"), gets(claude_ok=False)]
        finally:
            conf.update(keep)
        if got != [[], ["draw"], ["draw?"], [], ["page"], []]:
            raise Bad(f"Claude, Gemini-ийн хуваарь буруу: {got}")
        return OK, "сарын хязгаар, зардлын тооцоо, Gemini-тэй хуваарилалт зөв"

    def claude_balance(self, want):
        """Хэлж өгсөн үлдэгдлээс зардлыг хасаж, цэнэглэх цагийг мэдэж, дууссан, сэргэснийг ялгадаг эсэх."""
        C = self.M.jarvis_claude
        with tempfile.TemporaryDirectory() as d:
            m, seen = C.Meter(d), []
            m.add("claude-sonnet-5-6", 0, 0, 7.0)               # хэлэхээс өмнөх зардал үлдэгдлээс хасагдахгүй
            look = lambda: seen.append((m.state(), None if m.left() is None else round(m.left(), 2)))
            look(); m.set_left(5); look(); m.add("claude-sonnet-5-6", 0, 0, 4.5); look(); m.set_left(10, add=True); look()
            m.mark(out=True); look(); m.revive(); look()
            if seen != [("", None), ("ok", 5.0), ("low", 0.5), ("ok", 10.5), ("out", 0.0), ("", None)] or abs(m.month()["usd"] - 11.5) > 1e-6:
                raise Bad(f"үлдэгдлийн тооцоо буруу: {seen}")
        asks = {"claude uldegdel": "left", "claude uldegdel 4,5": "set", "claude 10$ tseneglelee": "paid", "Claude цэнэглэсэн 10": "paid", "claude tsenegleh": "topup",
                "cluade tsenegleh heregtei yu": "left", "claude zardal": "cost"}
        bad = [t for t, do in asks.items() if (C.request(t) or {}).get("do") != do] + [t for t in ("utsaa tsenegleh", "claude gej yu ve") if C.request(t)]
        if bad or C.request("claude uldegdel 4,5")["usd"] != 4.5 or C.request("claude 10$ tseneglelee")["usd"] != 10:
            raise Bad(f"команд таниагүй: {bad}")
        return OK, "үлдэгдэл багасах, дуусах, сэргэхийг зөв хэлнэ"

    def furnish(self, want):
        """Айлын зурагт дэлгүүрийн буйдан, ширээ, сандал: зохицох өнгө, багтах хэмжээ сонгогдож, таарахгүй нь JARVIS-ийн өөрийн зургаар үлдэнэ."""
        import jarvis_furnish as F
        import jarvis_house as JH
        import jarvis_interior as JI
        import jarvis_render3d as R3
        self.start("autocad deer 2 davhar 15x11 garajtai baishin zur")
        plan = copy.deepcopy(self.app._last_plan["plan"])
        plan.update(products={}, tones={})
        style = plan.get("style") or "scandinavian"
        row = lambda kind, name, size, price: {"kind": kind, "name": name, "size": size, "price": price, "old": False, "brand": "", "code": "", "url": "https://next.mn/mn/product/" + str(price), "date": "2027-01-02", "unit": ""}
        rows = [row("sofa", "Буйдан Red", "2200x950x800 мм", 500000), row("sofa", "Булантай буйдан Beige", "2200x950x800 мм", 400000), row("sofa", "Буйдан Beige", "2300x950x800 мм", 900000),
                row("sofa", "Буйдан Beige том", "3900x950x800 мм", 300000), row("dtable", "Хоолны ширээ", "1600x900x760 мм", 700000), row("dtable", "Жижиг ширээ", "900x760 мм", 100000), row("dchair", "Сандал Beige", "", 90000)]
        shops = types.SimpleNamespace(rows=lambda kinds, *a: ([r for r in rows if r["kind"] in kinds], [], []), detail=lambda r: (dict(r), ""))
        got, _, lost = F.auto(shops, plan, None, style)
        names = {k: r["name"] for k, r in got.items()}
        if names != {"sofa": "Буйдан Beige", "dtable": "Хоолны ширээ", "dchair": "Сандал Beige"} or lost:
            raise Bad(f"айлын тавилга буруу сонгогдлоо: {names}, {lost}")
        plan["products"] = got
        rows_, src = JI._furn_rows(plan, [(B, None) for B in JH._floors(plan)])
        if not any("2300x950" in s and n.startswith("Т-") for n, s, _ in rows_) or not any("1600x900" in s and n.startswith("Т-") for n, s, _ in rows_) or len(src) != 6:
            raise Bad("сонгосон тавилга түүвэрт ороогүй")
        scenes = [R3.scene(plan, i, style) for i in range(len(plan["levels"]))]
        if not any(r.get("pal", {}).get("fabric") == got["sofa"]["color"][1:] for s in scenes for r in s["rooms"]):
            raise Bad("буйдангийн өнгө рендерт ороогүй")
        rows[:] = [r for r in rows if r["name"] == "Буйдан Red"]
        if F.auto(shops, dict(plan, products={}), None, style)[0]:
            raise Bad("зохицохгүй бараа сонгогдлоо")
        return OK, "буйдан, ширээ, сандал зохицож багтсан, таарахгүйг нь өөрөө зурсан"

    def agent(self, want):
        """AI-ийн бичсэн алхмууд зөвшөөрлөөр, дарааллаар ажиллаж, бүтээгүй алхам дээр зогсоно. Файл уншиж байхад биелэхгүй. Санамж хадгалагдана."""
        a, real, asked = self.app, {n: getattr(self.app, n) for n in ("ask_ai", "ask_yes_no", "_ai_attempts", "_check_look")}, []
        say = lambda text: setattr(a, "ask_ai", lambda *x, **k: text)
        ran = lambda: [x for x in a.said if x.startswith("▶")]
        try:
            a.ask_yes_no = lambda t, m: asked.append(m) or True
            a.mode, a._last_plan, a.last_app, a.file_context = "chat", None, None, None
            say("Өрөөний план зурна.\n[[do: autocad deer 6x4 uruu zur]]\n[[do: sanamjaa haruul]]\n[[remember: Цагаан өнгөнд дуртай.]]")
            self.say("neg jijig oroo bodood ogooch")
            if len(ran()) != 2 or not a.res or not asked or a.memory.items != ["Цагаан өнгөнд дуртай."]:
                raise Bad(f"алхмууд бүрэн ажилласангүй: {ran()}")
            a.said.clear()
            say("[[do: zzqq xxyy]]\n[[do: sanamjaa haruul]]")
            a._handle_command("neg yum hiigeed ogooch")
            if len(ran()) != 1:
                raise Bad("бүтээгүй алхмын дараа зогссонгүй")
            a.said.clear()
            a.file_context = {"path": "x.txt", "text": "x", "truncated": False}
            a._handle_command("ene yu gesen ug ve")
            if ran():
                raise Bad("уншсан файлын доторх командыг биелүүлж байна")
            a.file_context = None
            a.said.clear()
            a.ask_yes_no = lambda t, m: False
            a._handle_command("neg yum hiigeed ogooch")
            if ran():
                raise Bad("зөвшөөрөөгүй алхмыг ажиллуулж байна")
            if not self.M.jarvis_agent.Talk(self.tmp / "data").load():
                raise Bad("яриа хадгалагдсангүй")
            # Бүтээгүй алхмын үр дүнг хараад өөр арга санал болгож, дахин асууж ажиллуулна; зургаа мэднэ; рендерээ харна
            self.start(HOUSE)
            a.said.clear(), asked.clear()
            a.ask_yes_no = lambda t, m: asked.append(m) or True
            a._ai_attempts = lambda mongolian=False: [("gemini", "", "x", "x")]
            heard, answers = [], ["[[do: zzqq xxyy]]", "Өөрөөр хийе.\n[[do: zzqq xxyy]]\n[[do: untlagiin oroonii haniig numan bolgo]]", "OK", "[[do: zochnii oroonii haniig nogoon bolgo]]", "OK"]
            a.ask_ai = lambda p, system="", **k: heard.append((p, system)) or answers.pop(0)
            a._handle_command("ene neg l bish ee")
            if len(ran()) != 2 or len(asked) != 2 or "RESULT" not in heard[1][0] or "zzqq" in ran()[1] or "WHAT IS ON THE TABLE" not in heard[1][1]:
                raise Bad(f"бүтээгүй алхмын дараа өөр арга олсонгүй: {ran()}")
            if a._ai_state().count("Зочны өрөө") < 1 or "[[" in self.M.jarvis_agent.quote("x [[do: format c]] [[ y"):
                raise Bad("одоогийн зургаа AI-д зөв мэдүүлсэнгүй")
            a._last_plan["command"] += " nuuts"
            if a._ai_state() or not a._secret_job("render hii"):
                raise Bad("нууц төслийн мэдээлэл AI руу явж байна")
            a._last_plan["command"] = HOUSE
            from PIL import Image
            pic = self.tmp / "look.png"
            Image.new("RGB", (64, 40), "gray").save(pic)
            a._check_look = lambda *x: '{"good": "Өнгө зохицсон.", "problems": ["Зочны өрөө харанхуй."]}'
            self.M.CONFIG.update(check_ai=True, render_look=True)
            a._render_look([str(pic)], "render hii", a._last_plan["plan"], "x")
            if len(ran()) != 3 or not any("👁" in s and "харанхуй" in s for s in a.said):
                raise Bad(f"рендерээ хараад засах санал гаргасангүй: {ran()}")
        finally:
            a.file_context = None
            self.M.CONFIG.update(check_ai=False, render_look=None)
            a.gaps.clear()
            for n, f in real.items():
                setattr(a, n, f)
        return OK, "алхам, зөвшөөрөл, санамж, яриа, өөрийгөө засах нь зөв"

    # ----- Захиалагчийн нэг өрөө (jarvis_myroom) -----
    def myroom(self, want):
        """Бичсэн хэмжээ план, сцен хоёрт яг тэр хэвээрээ орсон, хувилбарууд нэг өнцөгтэй эсэх."""
        R, a = self.M.jarvis_myroom, self.app
        for cmd, size, win in (("minii zochnii uruu 5.2x3.8, undur 2.7, haalga urd, tsonh ard 1.8x1.5", (5.2, 3.8), (1.8, 1.5)),
                               ("Миний унтлагын өрөө 4,2х3,5 м, өндөр 2,6, хаалга зүүн хананд 0.9 урд булангаас 0.3, цонх баруун хананд 1.8х1.4", (4.2, 3.5), (1.8, 1.4)),
                               ("minii huuhdiin oroo 300x280 sm, tsonh ni haalganii esreg hanand 1200x1400 shalnaas 0.8", (3.0, 2.8), (1.2, 1.4))):
            if R.request(cmd) != {"do": "new"}:
                raise Bad(f"командыг танихгүй байна: {cmd}")
            spec = R.parse(cmd)
            if spec.get("bad"):
                raise Bad(spec["bad"])
            plan = R.build(spec)
            plans = [a._office_finish("saitgui duremgui", R.variant(plan, k)) for k in R.choose(cmd, spec["w"] * spec["d"])]
            scenes = R.scenes(plans)
            if len(scenes) != 3 or any([v["pos"] for v in s["views"]] != [v["pos"] for v in scenes[0]["views"]] for s in scenes):
                raise Bad("3 хувилбар ижил өнцөгтэй гарсангүй")
            x0, y0, x1, y1 = scenes[0]["rooms"][0]["rect"]
            b = scenes[0]["windows"][0]["box"]
            got = (x1 - x0, y1 - y0, max(b[3] - b[0], 0) if scenes[0]["windows"][0]["side"] in ("front", "back") else b[4] - b[1], b[5] - b[2])
            if any(abs(p - q) > 0.011 for p, q in zip(got, size + win)):
                raise Bad(f"бичсэн хэмжээ {size + win}, зурагт {tuple(round(v, 2) for v in got)}")
            if not scenes[0]["items"]:
                raise Bad("тавилга байрласангүй")
        return OK, "3 өрөө, хэмжээ тохирсон"

    # ----- ТВ ханын жор, зургийн сан (jarvis_tvwall, jarvis_gallery) -----
    def tvwall(self, want):
        """Жор бүр ханандаа багтаж зурагдана; сонголт хэв маяг, өргөнөөс хамаарна; жижиг хананд санал болгохгүй."""
        R, TW, WD = self.M.jarvis_myroom, self.M.jarvis_tvwall, self.M.jarvis_walls
        import jarvis_elev as EL
        import jarvis_light as LT
        plan = R.build(R.parse("minii zochnii uruu 5.2x3.8, undur 2.7, haalga urd, tsonh ard 1.8x1.5"))
        c = next(c for _, c in WD.targets(plan, EL.collect(plan, LT.furniture_fn(plan)), EL.ceiling_z(plan)) if c["at"] == WD.TV)
        for k in TW.RECIPES:
            d = WD.shape(k, c)
            if not d["parts"] or not WD.bill(d) or not WD.scene(d):
                raise Bad(f"{k}: зурагдсангүй")
        picked = {s: R.tv_wall(plan, s) for s in ("japandi", "mid_century", "modern_classic", "trend_2026")}
        if len(set(picked.values())) < 3 or R.tv_wall(plan, "japandi", 1) == picked["japandi"]:
            raise Bad(f"хэв маяг бүрт ижил загвар сонгогдлоо: {picked}")
        if R.tv_wall(R.build(R.parse("minii zochnii uruu 2.2x2.4, undur 2.6, haalga urd, tsonh ard 1.2x1.4")), "japandi"):
            raise Bad("багтахгүй хананд ТВ ханын иж бүрдэл сонгогдлоо")
        return OK, f"{len(TW.RECIPES)} загвар, сонголт: " + ", ".join(picked.values())

    def scheme(self, want):
        """Тааз, хана, шал, буйдан хамтдаа зохино: тааруулсан нь муудахгүй, рендерт яг орно; хэрэглэгчийн санаа зөвхөн нэг хувилбарт, өөр өрөөнийх орохгүй."""
        R, SC, a = self.M.jarvis_myroom, self.M.jarvis_scheme, self.app
        bad = {"ceil": "D8D2C6", "wall": "9A6B45", "floor": "9C6A42", "floor_kind": "plank", "wood": "A87850", "sofa": "9A6A44", "accent": "2F7FB0", "ceiling": "slats", "tv": self.M.jarvis_tvwall.RECIPES["tv_walnut"],
               "area": 12.0, "h": 2.5, "glass": 0.05, "dark": False}
        good = dict(bad, ceil="F5F2EA", wall="E8DFCF", floor="B8946A", wood="6B4A33", sofa="D4D4CE", accent="8A9A78", ceiling="slot", tv=None)
        if SC.judge(good)[0] - SC.judge(bad)[0] < 25:
            raise Bad(f"зохисон {SC.judge(good)[0]}, зохиогүй {SC.judge(bad)[0]} оноо ялгарахгүй байна")
        colors = {"floor": "B08A5E", "wall": "E4DACA", "ceil": "F4F0E8", "wood": "A9805A", "plaster": "D9CBB4", "metal": "2A2724", "fabric": "8C9482", "seat": "6B5D4E", "top": "E0D8CA", "wet": "C8C0B2"}
        idea = {"id": 7, "room": "living", "ceiling": "slats", "tones": {"main": "8C9482", "accent": "B5785A"}, "row": {"type": "house", "floor": "herringbone", "wall": "plaster", "feature": [], "dark": False, "colors": colors}}
        plan, styles = R.build(R.parse("minii zochnii uruu 5.2x3.8, undur 2.7, haalga urd, tsonh ard 1.8x1.5")), ("japandi", "mid_century", "modern_classic")
        plans = [self.M.jarvis_plan.normalize(a._office_finish("saitgui duremgui", R.variant(plan, k))) for k in styles]
        before = [SC.judge(SC.parts(p))[0] for p in plans]
        for rows, n in (([], 0), ([idea], 1), ([dict(idea, room="kitchen")], 0)):
            done = [self.M.jarvis_plan.normalize(p) for p, _ in SC.suit(plans, rows)]
            if sum("from" in p["scheme"] for p in done) != n:
                raise Bad(f"таны санаа {n} хувилбарт орох ёстой: {[p['scheme'] for p in done]}")
            if any(p["scheme"]["score"] < b - 8 or p["scheme"]["score"] < 70 for p, b in zip(done, before)):
                raise Bad(f"зохицол муудлаа: {before} → {[p['scheme']['score'] for p in done]}")
            for p, sc in zip(done, R.scenes(done)):
                q, r = p["scheme"], sc["rooms"][0]
                if "floor" in q and list(sc["palette"]["floor"]) != q["floor"] or sc.get("sofa") != q.get("sofa") or "ceil" in q and sc["palette"]["ceil"] != q["ceil"] \
                        or (r.get("ceiling") or {"key": "slot"})["key"] != p["ceilings"]["rooms"]["living"]:      # slot нь тэгш тааз: 3D-д тусдаа хэлбэргүй
                    raise Bad(f"сонгосон шал, тааз, буйдан рендерт орсонгүй: {q}")
        return OK, f"{len(styles)} хувилбар, оноо {before} → {[p['scheme']['score'] for p in done]}"

    def gallery(self, want):
        """Холимог зурагтай хавтас: хуудсыг хуваана, гадна тал дотор засалд орохгүй, нэг зургийг хоёр удаа илгээхгүй. AI-ийн оронд бэлэн хариу."""
        import random
        from PIL import Image
        G, WD, MD = self.M.jarvis_gallery, self.M.jarvis_walls, self.M.jarvis_models
        home = self.tmp / "gallery"
        (home / "idea" / "gadna").mkdir(parents=True)
        rng = random.Random(1)
        pic = lambda w, h: Image.frombytes("RGB", (w, h), rng.randbytes(w * h * 3))
        page = Image.new("RGB", (1500, 900), "white")
        for i in range(6):
            page.paste(pic(440, 300), (30 + i % 3 * 490, 120 + i // 3 * 380))
            page.paste(Image.new("RGB", (120, 12), "#222222"), (40 + i % 3 * 490, 430 + i // 3 * 380))
        page.save(home / "idea" / "huudas.png")
        pic(500, 400).save(home / "idea" / "gadna" / "baishin.png")
        tv = {"left": [["slat", 0.2]], "right": [["shelf", 0.15]], "mid": "marble", "panel": "none", "cove": True, "cab": {"front": "cream", "body": "wood", "top": "wood", "base": "float"}}
        sent = []

        def ask(system, prompt, shots):
            out = []
            for i, s in enumerate(shots, 1):
                with Image.open(io.BytesIO(s)) as im:
                    outside = abs(im.size[0] / im.size[1] - 1.25) < 0.02
                sent.append(outside)
                out.append({"i": i, "kind": "exterior" if outside else "tvwall" if len(sent) < 3 else "sofa", "tv": tv, "sofa": "curved", "styles": ["japandi", "buruu"]})
            return json.dumps(out)
        types, sets, liked, codes = set(WD.TYPES), set(WD.SETS), dict(MD.LIKED), dict(WD.CODE)
        old, G.folders = G.folders, lambda d: [Path(d) / "idea", Path(d) / "alga"]
        try:
            g = G.Gallery(home)
            r = g.learn(ask)
            if len(sent) != 7 or sent.count(True) != 1 or r["kinds"].get("exterior") != 1:
                raise Bad(f"хуудаснаас {len(sent) - 1} зураг ялгалаа, 6 байх ёстой: {r['kinds']}")
            if len(g.walls) != 1 or g.walls[0]["pic"] != ("huudas.png") or g.sofas.get(G.SOFAS["curved"][0]) != 6 or g.outside() != ["baishin.png"]:
                raise Bad(f"жор, буйдан буруу бүртгэгдлээ: {g.walls} {g.sofas}")
            bad = G.Gallery(home)
            bad.again()
            r = bad.learn(lambda *a: "Уучлаарай")
            if bad.seen or r["pics"] or not r["errors"]:
                raise Bad("уншигдаагүй хариутай зургийг үзсэн гэж тэмдэглэлээ")
            if [q["i"] for q in G.objects('[{"i": 1, "kind": "sofa"}, {"i": 2, "kind": "tvwall", "tv": {"left": [["slat"', 2)] != [1]:
                raise Bad("тасарсан хариунаас бүтэн мөрийг нь аваагүй")
            n = len(sent)
            again = G.Gallery(home)
            again.learn(ask)
            if len(sent) != n or len(again.walls) != 1:
                raise Bad("үзсэн зургийг дахин илгээлээ")
            R = self.M.jarvis_myroom
            got = R.tv_wall(R.build(R.parse("minii zochnii uruu 5.2x3.8, undur 2.7, haalga urd, tsonh ard 1.8x1.5")), "japandi")
            if got != f"tv_mine{again.walls[0]['id']}":
                raise Bad(f"таны зургийн загварын оронд {got} сонгогдлоо")
        finally:
            G.folders = old
            for k in set(WD.TYPES) - types:
                self.M.jarvis_finish.MATS.pop(k, None)
                self.M.jarvis_finish.CODES.pop(WD.CODE.get(k), None)
                WD.TYPES.pop(k)
            for k in set(WD.SETS) - sets:
                WD.SETS.pop(k)
            WD.CODE.clear()
            WD.CODE.update(codes)
            MD.LIKED.clear()
            MD.LIKED.update(liked)
        return OK, "хуудаснаас 6 зураг, 1 гадна тал, 1 шинэ ТВ хана"

    # ----- AutoCAD план → 3D (AutoCAD-гүй) -----
    def cad3d(self, want):
        self.start(want["after"])
        if not self.app.res or len(self.app.res["sheets"]) < 2:
            self.say(want["after"])
        dxf = self.tmp / "plan.dxf"
        self.M.jarvis_dxf.write(self.app.res, str(dxf))
        return self._raise(dxf)

    def _raise(self, dxf):
        C = self.M.jarvis_cad3d
        want = C.request("plan.dxf-iig 3d bosgo", lambda ws: self.app._has("plan.dxf-iig 3d bosgo", ws))
        b = C.build(str(dxf), want, "shalgalt")
        out = self.tmp / "cad3d.html"
        C.pack(b, out)
        if out.stat().st_size < 100000:
            raise Bad("3D файл дутуу гарлаа")
        return OK, C.report(b)[:160]

    # ----- Жинхэнэ AutoCAD: зөвхөн өөрийн нээсэн зурагт -----
    def _mine(self):
        if self.doc is None:
            raise Skip("AutoCAD-д туршилтын зураг нээгдээгүй")
        return self.doc

    def acad_open(self, want):
        A = self.M.jarvis_acad
        if A.lt_only():
            raise Skip("зөвхөн AutoCAD LT суусан, LT-г гаднаас удирдах боломжгүй")
        try:
            app_, started = self.app.connect(start=bool(A.installs()["full"]))
        except A.AcadError:
            if A.installs()["full"]:
                raise
            raise Skip("бүтэн AutoCAD олдсонгүй. Өөр хавтаст суусан бол AutoCAD-аа нээгээд дахин шалгуулна уу")
        self.cad = app_
        self.facts["AutoCAD"] = str(A.get(app_, "Version"))
        docs = A.get(app_, "Documents")
        n = int(A.get(docs, "Count"))
        names = {str(A.get(A.call(docs, "Item", i), "Name")) for i in range(n)}
        if n:
            self.back = A.get(app_, "ActiveDocument")
        make, box = A.new_document, self

        def fresh(app=None):
            """Туршилтын зураг. Шинээр нээгдсэн нь баттай биш бол хэрэглэгчийн зурагт хүрэхгүйн тулд зогсоно."""
            if box.doc is not None:
                return box.doc
            doc = make(app_)
            if int(A.get(docs, "Count")) <= n or str(A.get(doc, "Name")) in names:
                raise Bad("шинэ зураг нээгдсэнгүй, таны зурагт хүрэхгүйн тулд зогслоо")
            box.doc = doc
            return doc
        fresh()
        A.new_document = fresh
        A.connect = lambda start=True: (app_, False)
        return OK, f"AutoCAD {self.facts['AutoCAD']}" + (", JARVIS асаасан" if started else "")

    def _few(self, plan):
        """Хуудас, загвар нь цөөхөн иж бүрдэл: AutoCAD-ийг удаан эзлэхгүй."""
        res = self.M.jarvis_acadpro.build(plan, project="JARVIS шалгалт", elevations=True)
        res["sheets"] = res["sheets"][:3]
        res["model"] = [o for sh in res["sheets"] for o in sh["ops"]]
        return res

    def _draw(self, plan, edit=None):
        a, A = self.app, self.M.jarvis_acad
        for x in (a.said, a.logs, a.gaps):
            x.clear()
        res = self._few(plan)
        a.draws = True
        try:
            done = a._acad_run(res, "шалгалтын зураг", edit=edit)
        finally:
            a.draws = False
        bad = [c for c in res["checks"] if c[0] != "pass" and c[1] in ("Төлөвлөсөн хуудас бүгд AutoCAD-д үүссэн", "Төлөвлөсөн объект бүр AutoCAD-д зурагдсан", "Хуудас бүр хүрээ, штамп, зурагтай")]
        if not done:
            raise Bad(" / ".join(a.said[-2:])[-400:])
        if bad:
            raise Bad("; ".join(f"{c[1]}: {c[2]}" for c in bad) + (f". {A.ISSUES[0][:200]}" if A.ISSUES else ""))
        if not a._last_plan.get("dwg") or not os.path.exists(a._last_plan["dwg"]):
            raise Bad("DWG хадгалагдсангүй. " + " / ".join(t for t in "\n".join(a.said).split("\n") if "⚠️" in t)[:300])
        norms = a._acad_checks(res)      # хянагчийн мөрүүд: draw хэсэгт шалгадаг
        minor = [t.strip() for t in "\n".join(a.said).replace(norms, "").split("\n") if "⚠️" in t]
        return (WARN, minor[0][:250]) if minor else (OK, f"{len(res['sheets'])} хуудас, {len(res['model'])} объект")

    def acad_draw(self, want):
        self._mine()
        plan = self.M.jarvis_plan.normalize(self.M.jarvis_plan.default_plan(1, 9, 8))
        self.app._last_plan = {"plan": plan, "command": "shalgalt", "time": time.time()}
        return self._draw(plan)

    def acad_info(self, want):
        info = self.M.jarvis_acad.load_plan_info(self._mine())
        if not info or not info.get("plan"):
            raise Bad("зурсан планаа зургаас нь буцааж уншиж чадсангүй")
        return OK, ""

    def acad_edit(self, want):
        self._mine()
        last = self.app._last_plan
        if not (last or {}).get("dwg"):
            raise Skip("өмнөх зураг хадгалагдаагүй тул засварыг шалгаагүй")
        plan = copy.deepcopy(last["plan"])
        plan["levels"][0]["rooms"][0]["name"] = "Шалгалтын өрөө"
        self.app._last_plan = dict(last, plan=plan)
        return self._draw(plan, edit=dict(last, direct=True))

    def acad_pdf(self, want):
        A = self.M.jarvis_acad
        doc = self._mine()
        names = A.layout_names(doc)[:1]
        if not names:
            raise Skip("хуудас үүсээгүй тул шалгаагүй")
        files, errs = A.export_pdfs(self.cad, doc, str(self.tmp / "pdf"), names)
        if errs or not files or not os.path.exists(files[0]) or os.path.getsize(files[0]) < 1000:
            raise Bad(errs[0] if errs else "PDF файл гарсангүй")
        return OK, ""

    def acad_3d(self, want):
        return self._raise(self.M.jarvis_acad.export_dxf(self.cad, self._mine(), str(self.tmp / "open.dxf")))

    def close(self):
        """Туршилтын зургийг хадгалалгүй хааж, хэрэглэгчийн байсан зургийг урд нь гаргана. Хааж чадаагүй бол тайлбар."""
        A, left = self.M.jarvis_acad, ""
        if self.doc is not None:
            try:
                A.wait_idle(self.cad, 20)
                A.call(self.doc, "Close", False)
            except Exception as e:
                left = f"Туршилтын зургийг хааж чадсангүй ({str(e)[:100]}). AutoCAD дээр хадгалалгүй хаагаарай."
            self.doc = None
        if self.back is not None:
            try:
                A.call(self.back, "Activate")
            except Exception:
                pass
        return left


# ---------- Жагсаалт ----------
def extra():
    """Модулиудын өөрийн HEALTH жагсаалт: импортлохгүйгээр эх кодоос нь уншина. ([шалгалт], {HEALTH-тэй модулиуд})."""
    import ast
    rows, have = [], set()
    for p in sorted(HERE.glob("jarvis_*.py")):
        if p.name == Path(__file__).name:
            continue
        text = p.read_text(encoding="utf-8")
        if not re.search(r"^HEALTH = ", text, re.M):
            continue
        try:
            for node in ast.parse(text).body:
                if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "HEALTH":
                    rows += [tuple(r) for r in ast.literal_eval(node.value)]
                    have.add(p.stem[7:])
        except (SyntaxError, ValueError):
            pass                        # uncovered() энэ файлыг шалгалтгүй гэж гаргана
    return rows, have


def checks(parts):
    rows = CHECKS + extra()[0]
    only = os.environ.get("JARVIS_HEALTH_ONLY")
    return [r for part in PARTS if part in parts for r in rows if r[0] == part and (not only or re.search(only, r[1]))]


def uncovered():
    """Энэ жагсаалтаас хойш нэмэгдсэн, шалгалтгүй файлууд."""
    have = extra()[1]
    return [f"jarvis_{p.stem[7:]}.py" for p in sorted(HERE.glob("jarvis_*.py")) if p.stem[7:] not in KNOWN | have] + \
           [f"blender/{p.name}" for p in sorted((HERE / "blender").glob("*.py")) if p.stem not in KNOWN_3D and p.stem.replace("jarvis_", "") not in have]


# ---------- Тусдаа процесс: main.py --health <хэсгүүд> <гаралт.jsonl> [эхлэх дугаар] ----------
def child(M, argv):
    parts, out, first = argv[0].split(","), Path(argv[1]), int(argv[2]) if len(argv) > 2 else 0
    os.environ["JARVIS_CHECK"] = "1"                 # blender/*.py: жижиг хэмжээ, цөөн түүвэр
    tmp = tempfile.mkdtemp(prefix="jarvis_health_")

    def put(**row):
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    box = None
    try:
        box = Box(M, tmp)
        for i, (part, name, cmd, want) in enumerate(checks(parts)):
            if i < first:
                continue
            put(at=i)
            t = time.time()
            try:
                if part == "blender" and cmd != "@blender":
                    box.need_blender()
                state, note = getattr(box, cmd[1:])(want) if isinstance(cmd, str) and cmd.startswith("@") else box.command(cmd, want)
            except Skip as e:
                state, note = "skip", str(e)
            except Exception as e:
                state, note = FAIL, str(e) if isinstance(e, (Bad, M.jarvis_acad.AcadError, M.jarvis_cad3d.CadError)) else f"{type(e).__name__}: {e} ({_where(e)})"
            put(i=i, part=part, name=name, state=state, note=_hide(note)[:600], sec=round(time.time() - t, 1), cmd=cmd if isinstance(cmd, str) else cmd[0], facts=box.facts)
    finally:
        left = box.close() if box else ""
        put(end=True, left=_hide(left))
        os.chdir(HERE)
        shutil.rmtree(tmp, ignore_errors=True)


def _where(e):
    import traceback
    tb = [f for f in traceback.extract_tb(e.__traceback__) if Path(f.filename).name != Path(__file__).name] or traceback.extract_tb(e.__traceback__)
    return f"{Path(tb[-1].filename).name}:{tb[-1].lineno}"


# ---------- JARVIS-ийн талаас ----------
def kill(p):
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=0x08000000)
    else:
        p.kill()


def run(parts, folder, step=lambda i, n, part, name: None, keep=lambda p: None, stop=lambda: False):
    """Шалгалтыг тусдаа процесст явуулна: унасан, гацсан шалгалтыг алдаа гэж тэмдэглээд дараагийнхаас нь үргэлжлүүлнэ. ([мөр], баримт, үлдэгдлийн тайлбар)."""
    todo = checks(parts)
    out = Path(folder) / "health.jsonl"
    out.unlink(missing_ok=True)
    frozen = getattr(sys, "frozen", False)
    first, rows, facts, left = 0, {}, {}, ""
    while first < len(todo):
        flags = 0x08000000 | 0x4000 if os.name == "nt" else 0      # цонхгүй, BELOW_NORMAL: таны ажлыг удаашруулахгүй
        cmd = [sys.executable] + ([] if frozen else [str(HERE / "main.py")]) + ["--health", ",".join(parts), str(out), str(first)]
        err = Path(folder) / "health_err.log"
        with open(err, "wb") as f:
            p = subprocess.Popen(cmd, cwd=str(HERE), stdout=f, stderr=f, stdin=subprocess.DEVNULL, creationflags=flags,
                                 env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        keep(p)
        hung, at, moved, size = False, first, time.time(), out.stat().st_size if out.exists() else 0
        while True:
            alive = p.poll() is None
            now = out.stat().st_size if out.exists() else 0
            if now != size or not alive:
                size, moved = now, time.time()
                for line in out.read_text(encoding="utf-8", errors="replace").splitlines() if out.exists() else ():
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    if "at" in r:
                        at = max(at, r["at"])
                    elif "i" in r:
                        rows[r["i"]] = r
                        facts.update(r.pop("facts", {}))
                    else:
                        left = r.get("left") or left
                step(min(at + 1, len(todo)), len(todo), *todo[min(at, len(todo) - 1)][:2])
            if not alive:
                break
            if stop():
                kill(p)
                return None, facts, left
            if time.time() - moved > STUCK:
                hung = True
                kill(p)
                p.wait()
                break
            time.sleep(0.5)
        keep(None)
        if len(rows) >= len(todo):
            break
        # Процесс дундаа унасан эсвэл гацсан: тэр шалгалт нь алдаа
        part, name, c, _ = todo[at]
        why = "гацсан, 15 минут хүлээгээд зогсоолоо" if hung else f"JARVIS-ийн шалгалтын процесс унасан (код {p.returncode}): " + _hide(err.read_text(encoding="utf-8", errors="replace").strip()[-400:])
        rows[at] = {"i": at, "part": part, "name": name, "state": FAIL, "note": why, "sec": 0, "cmd": c if isinstance(c, str) else c[0]}
        first = at + 1
        if part == "autocad":           # холбоо тасарсан: туршилтын зураг нээлттэй үлдсэн байж магадгүй
            left = "Туршилтын зураг (JARVIS шалгалт) AutoCAD-д нээлттэй үлдсэн бол хадгалалгүй хаагаарай."
            break
    return [rows[i] for i in sorted(rows)], facts, left


class Memory:
    """data/health.json: өмнөх дүн. Шинэ, эвдэрсэн, зассан шалгалтыг үүгээр ялгана."""

    def __init__(self, folder):
        self.file = Path(folder) / "health.json"
        try:
            d = json.loads(self.file.read_text(encoding="utf-8"))
            self.data = d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            self.data = {}

    def compare(self, rows):
        old = self.data.get("rows") or {}
        known = {r["name"] for r in rows if r["name"] in old}
        return {"new": [r["name"] for r in rows if r["name"] not in old] if known else [],
                "broken": [r["name"] for r in rows if r["state"] == FAIL and (old.get(r["name"]) or {}).get("state") in (OK, WARN)],
                "fixed": [r["name"] for r in rows if r["state"] in (OK, WARN) and (old.get(r["name"]) or {}).get("state") == FAIL]}

    def save(self, rows, version):
        old = dict(self.data.get("rows") or {})
        old.update({r["name"]: {"state": r["state"], "version": version} for r in rows if r["state"] != "skip"})
        self.data = {"version": version, "rows": old}
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.file)


MARK = {OK: "✅", WARN: "⚠️", FAIL: "❌", "skip": "➖"}


def report(rows, facts, left, version, diff):
    """(чатад гарах дүн, дуугаар хэлэх, хуулж явуулах бүтэн тайлан)."""
    did = [r for r in rows if r["state"] != "skip"]
    bad, warn, skip = ([r for r in rows if r["state"] == s] for s in (FAIL, WARN, "skip"))
    head = f"Шалгалт дууслаа: {len(did)} зүйлээс {len(did) - len(bad)} нь ажиллаж байна" + (f", {len(bad)} нь ажиллахгүй байна." if bad else ".")
    lines = [head]
    for part, title in PARTS.items():
        here = [r for r in rows if r["part"] == part]
        if here:
            done = [r for r in here if r["state"] != "skip"]
            lines.append(f"{'❌' if any(r['state'] == FAIL for r in here) else '✅' if done else '➖'} {title}: " + (f"{sum(r['state'] != FAIL for r in done)}/{len(done)}" if done else "шалгаагүй"))
    tag = lambda r: " (өмнө нь ажиллаж байсан)" if r["name"] in diff["broken"] else " (шинэ)" if r["name"] in diff["new"] else ""
    if bad:
        lines.append("Ажиллахгүй байгаа нь:")
        lines += [f"• {r['name']}{tag(r)}: {r['note'].strip().splitlines()[-1][:220]}" for r in bad[:10]]      # Blender-ийн traceback-ийн сүүлийн мөр нь шалтгаан
    if warn:
        lines.append("Ажилласан ч анхаарах зүйлтэй:")
        lines += [f"• {r['name']}: {r['note'][:220]}" for r in warn[:6]]
    if skip:
        lines.append("Шалгаагүй: " + "; ".join(f"{n} ({', '.join(r['name'] for r in skip if r['note'] == n)})" for n in dict.fromkeys(r["note"] for r in skip)))
    if diff["new"]:
        lines.append("Шинээр нэмэгдсэн, анх удаа шалгасан: " + ", ".join(diff["new"][:12]) + ".")
    if diff["fixed"]:
        lines.append("Өмнө ажиллахгүй байгаад зассан: " + ", ".join(diff["fixed"][:12]) + ".")
    if left:
        lines.append("⚠️ " + left)
    miss = uncovered()
    full = [f"# JARVIS AutoCAD, Blender шалгалт v{version}, {time.strftime('%Y-%m-%d %H:%M')}",
            f"{platform.system()} {platform.release()}, Python {platform.python_version()}" + "".join(f", {k} {v}" for k, v in facts.items()), ""] + lines + ["", "Бүгд:"]
    full += [f"{MARK[r['state']]} [{r['part']}] {r['name']} ({r['sec']} сек){': ' + r['note'] if r['note'] else ''}" + (f"  команд: {r['cmd']}" if r["state"] in (FAIL, WARN) else "") for r in rows]
    if miss:
        full += ["", "Шалгалтгүй шинэ файл (HEALTH нэмэх): " + ", ".join(miss)]
    speak = f"Шалгалт дууслаа. {len(bad)} зүйл ажиллахгүй байна." if bad else "Шалгалт дууслаа. Бүгд ажиллаж байна."
    return "\n".join(lines), speak, "\n".join(full)


# ---------- Хүсэлт ----------
_ASK = re.compile(r"(?<!\w)(?:шалга|shalga|shalgaj|тест|test|турш|tursh)\w*")
_OFF = re.compile(r"(?<!\w)(?:болиул|boliul|унтраа|untraa|битгий|bitgii|зогсоо|zogsoo|боль|boli)\w*")
_ON = re.compile(r"(?<!\w)(?:(?:асаа|asaa)\w*|(?:бай|bai)(?!\w))")
_SELF = re.compile(r"(?<!\w)(?:өөрийгөө|ооройгоо|ooriigoo|uuriiguu|oorigoo|jarvis|жарвис|бүх зүйл|бух зуйл|buh zuil|buh yum|бүгдийг|bugdiig|bukh zuil)\w*")
_WORK = re.compile(r"(?<!\w)(?:бүх|бух|buh|bukh|bvh)\s+(?:зүйл|зуйл|zuil|zuyl|zvil|юм|yum)\w*\s+.*(?:болж|ажилла|bolj|ajilla)\w*.*(?:уу|үү|uu|vv)(?!\w)")
_UPDATE = re.compile(r"(?<!\w)(?:шинэчлэлт|shinechlelt)\w*")
_THING = re.compile(r"зураг|зургаа|зургийг|zurag|zurga|zurgiig|план|plan|өрөө|oroo|uruu|хаалга|haalg|цонх|tsonh|рендер|render|файл|fail|file|код|kod|dream|дрим|алт|alt|үнэ|une|\d|\"|хар!|excel|word|pdf|project|төсөл|tusul|tosol|gsn|гэсэн|gesen|хавтас|havtas|folder", re.I)


def request(c):
    """"autocad blender shalga", "blender shalga", "jarvis ooriigoo shalga", "buh zuil bolj bain uu" → {"do": "run", "parts": [...]};
    "shineclelt buriin daraa shalgahaa boli" → {"do": "off"}; биш бол None. "autocad shalga" нь холболтын шалгалт хэвээр (main)."""
    c = c.strip().rstrip("?!. ")
    ask = _ASK.search(c)
    if len(c.split()) <= 4 and re.search(r"(?:шалгалт|shalgalt)\w*\s+(?:тайлан|tailan)", c):
        return {"do": "report"}
    if ask and _UPDATE.search(c) and (_OFF.search(c) or _ON.search(c)):
        return {"do": "off" if _OFF.search(c) else "on"}
    if len(c.split()) > 7 or _THING.search(c):
        return None
    cad, bl = re.search(r"autocad|автокад|autokad|автоcad", c), re.search(r"blender|блендер|blendr", c)
    if (cad and bl) and (ask or _WORK.search(c) or re.search(r"(?:бол|ажилла|bol|ajilla)\w*\s+(?:байна|bain|bn)\w*", c)):
        return {"do": "run", "parts": list(PARTS)}
    if bl and ask and len(c.split()) <= 4:
        return {"do": "run", "parts": ["blender"]}
    if cad and ask and re.search(r"бүх|бух|buh|bukh|бүгд|bugd|бүрэн|buren", c):
        return {"do": "run", "parts": ["draw", "autocad"]}
    if _WORK.search(c) or ask and _SELF.search(c) and len(c.split()) <= 5:
        return {"do": "run", "parts": list(PARTS)}
    return None
