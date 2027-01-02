"""JARVIS: асуулт уу, тушаал уу. "render hiij baigaa yu" гэж асуухад хариулна, ажил эхлүүлэхгүй.

  kind(c)     "ask"     асуулт: зурах, рендерлэх, өөрчлөх ямар ч ажил эхлэхгүй (main._is_capability_question-оор бүх командад үйлчилнэ)
              "polite"  асуулт хэлбэртэй хүсэлт ("render hiij ogoh uu"): урт ажил бол нэг удаа лавлана
              None      асуулт биш
  only(c)     зөвхөн асуулт (команд болгохгүй); тоо, мэдээлэл асуусныг тооцдог командууд нь авна
  progress(c) ажил явж байгаа, дууссан эсэх, хэзээ дуусахыг асуусан эсэх
  order(c)    эелдэг хүсэлтийг тушаал хэлбэрт оруулна
  Job         явж буй рендер: хэдийг нь дуусгасан, хэдий хугацаа өнгөрсөн, зогсоох
"""
import re
import time

HEALTH = [("draw", "Асуултыг тушаалаас ялгах, рендер зогсоох", "@ask", {})]

_TAIL = re.compile(r"(?i)[\s?!.,…]+$|[\s,]+(?:jarvis|жарвис|даа|daa|дээ|dee|шүү|shuu)[\s?!.,…]*$")
# Өгүүлбэрийн төгсгөлийн асуух бөөм: "baigaa yu", "hiisen uu", "duusah ve", наалдсан нь "bgaayu", "bnuu"
_END = re.compile(r"(?i)(?:^|\s)(?:yu|yuu|yuo|uu|ve|vee|we|wee|be|bee|biluu?|bilee|юу|юү|уу|үү|вэ|бэ|билүү|билээ)$|(?:^|\s)(?:baigaa|bgaa|bga|baina|bain|bn|bna|байгаа|бгаа|байна|бна)(?:yu|yuu|uu|u|юу|уу)$")
_WH = re.compile(r"(?i)(?<!\w)(?:yagaad|yaagaad|yagad|яагаад|hezee|хэзээ|hed|heden|хэд|хэдэн|hediid|hedii|хэдий|haana|хаана|hen|хэн|yamar|ямар|ali|аль|yu|юу|yaaj|yaj|яаж|hervee|hir|хир|her|хэр)(?!\w)")
_STATE = re.compile(r"(?i)(?:^|\s)(?:bn|bna|baina|bain|bga|bgaa|baigaa|bolson|boljiin?|boloo|бна|байна|байгаа|бгаа|болсон|болж)$")
# Хүсэлт: "hiij ogoh uu", "zurj ogch chadah uu", "hiih uu", "hiichih uu"
_GIVE = re.compile(r"(?i)\s+(?:(?:өгч|ogch|ugch|uguch)\s+)?(?:(?:өгөх|ogoh|uguh|ogooh)|(?:өгч|ogch|ugch|uguch)\s+(?:чадах|chadah|chadna|чадна|болох|boloh))\s+(?:uu|yu|уу|үү|юу|юү)$")
_SHALL = re.compile(r"(?i)(?<!\w)(?:hii|zura|garga|hiichi|render(?:le)?|хий|зура|гарга|рендерлэ)(?:h|х)\s+(?:uu|yu|уу|үү)$")
_CAN = re.compile(r"(?i)(?<!\w)\w+(?:j|ж|ч)\s+(?:chadah|chadna|boloh|chadahgui|bolohgui|чадах|чадна|болох|чадахгүй|болохгүй)\s+(?:uu|yu|уу|үү|юу)$")
_RENDER = re.compile(r"(?i)(?<!\w)(?:render|рендер|web ?3d|вэб 3d|360)")
_DRAWS = re.compile(r"(?i)(?<!\w)(?:zurag|зураг|zurgaa|зургаа|plan|план|delgees|дэлгээс|zurj|зурж|bagts|багц)")
_PROGRESS = re.compile(r"(?i)(?<!\w)(?:(?:\w+(?:j|ж|ч|eed|ээд|aad|аад|ood|оод))\s+(?:baigaa|bgaa|bga|baina|bain|bn|bna|байгаа|бгаа|байна|бна)|hiigd\w*|хийгд\w*|duus\w*|дуус\w*|yavts\w*|явц\w*|hurs[eo]n|хүрсэн|ehel\w+|эхэл\w+|uda(?:j|an)|уда(?:ж|ан)|удаан|belen|бэлэн|bolson|болсон|garsan|гарсан|hiisen|хийсэн|hiichihsen|хийчихсэн|zogsson|зогссон|uld\w+|үлд\w+|huvi?\w*|хув\w*)")
# Тоо, мэдээлэл асуусан: "heden rulon oboi heregtei ve" → тооцдог командууд өөрсдөө хариулна
_COUNT = re.compile(r"(?i)(?<!\w)(?:hed|heden|хэд|хэдэн|hediid|hedii|хэдий)(?!\w)")
_WHAT = re.compile(r"(?i)(?<!\w)(?:yamar|ямар|ali|аль|yu|юу|haana|хаана|hen|хэн)(?!\w)")
_PAST = re.compile(r"(?i)\w(?:san|son|sen|сан|сон|сэн|сөн)$")


def _bare(c):
    c = " ".join((c or "").lower().split())
    while (t := _TAIL.sub("", c)) != c:
        c = t
    return c


def kind(c):
    t = _bare(c)
    if not t:
        return None
    if _END.search(t):
        ask = _WHAT.search(_body(t)) or _COUNT.search(t)
        return "polite" if _GIVE.search(t) or not ask and (_SHALL.search(t) or _CAN.search(t) and _RENDER.search(t)) else "ask"
    return "ask" if _WH.search(t) and _STATE.search(t) else None      # "yagaad render hiigeed bn"


def _body(t):
    """Төгсгөлийн асуух бөөмгүй нь: "haniig nogoon bolgoson uu" → "haniig nogoon bolgoson"."""
    return re.sub(r"(?i)\s+(?:yu|yuu|yuo|uu|ve|vee|we|wee|be|bee|biluu?|bilee|юу|юү|уу|үү|вэ|бэ|билүү|билээ)$", "", t)


def only(c):
    """Зөвхөн асуулт: зурах, засах, рендерлэх команд болгож болохгүй. Тоо, мэдээлэл асуусныг тооцдог командууд нь авна."""
    if kind(c) != "ask":
        return False
    t = _bare(c)
    b = _body(t)
    if _RENDER.search(t):
        return True
    return not _COUNT.search(t) and (not _WHAT.search(b) or bool(_PAST.search(b)))


def progress(c, busy=False):
    """Рендер, зургийн ажлын явцыг асуусан уу. busy: ажил явж байхад "duussan uu" гэхэд ч явцыг хэлнэ."""
    t = _bare(c)
    if kind(c) != "ask" or not _PROGRESS.search(t) or re.search(r"(?i)chada|чада|boloh|болох", t):
        return False
    return bool(_RENDER.search(t) or busy and re.search(r"shalgalt|шалгалт", t) or busy and len(t.split()) <= 3
                or _DRAWS.search(t) and re.search(r"(?i)(?<!\w)(?:zurj|зурж|hiij|хийж|garg?aj|гарга?ж|duus|дуус|belen|бэлэн)", t) and (busy or not _WHAT.search(_body(t))))


def order(c):
    """Эелдэг хүсэлтийг командууд аль хэдийн ойлгодог хэлбэрт: "render hiij ogch chadah uu" → "render hiij ogooch", "render hiih uu" → "render hii"."""
    t = _bare(c)
    t, n = _GIVE.subn(" ogooch", t)
    if not n:
        t, n = _CAN.subn(lambda m: m.group(0).split()[0] + " ogooch", t)
    return t if n else re.sub(r"(?i)(?:h|х)\s+(?:uu|yu|уу|үү)$", "", t)


def long(c):
    """Урт ажил (рендер): асуулт хэлбэртэй хүсэлт бол эхлэхээсээ өмнө лавлана. Бусдыг нь буцааж болох тул шууд хийнэ."""
    return bool(_RENDER.search(c))


_STOP = re.compile(r"(?i)\s*(?:(?:jarvis|жарвис)[,\s]+)?(?:(?:odoo|одоо|buh|бүх|bugdiig|бүгдийг|ene|энэ|haniin|ханын|delgees\w*|дэлгээс\w*|blender\w*|render\w*|рендер\w*|ajl\w*|ажл\w*|zurj|зурж|hiij|хийж|baigaa\w*|байгаа\w*)\s+)*"
                   r"(?:zogso|zogsoo|zogsooroi|zogsoogooroi|zogsooch|зогс|зогсоо|зогсоорой|зогсоогоорой|зогсооч|boli|bolio|bolioch|bolioroi|боль|болио|болиоч|болиорой|tsutsal|цуцал|stop)\s*[.!]*\s*")


def stops(c):
    """ "zogsoo", "renderee zogsoo", "buh renderiig boli"."""
    return bool(_STOP.fullmatch(c or ""))


class Stopped(Exception):
    """Хэрэглэгч рендерийг зогсоосон: алдаа биш."""
    def __str__(self):
        return "та рендерийг зогсоосон"


class Job:
    def __init__(self, what=""):
        self.what, self.start, self.end, self.done, self.todo, self.proc, self.stop, self.note = what, time.time(), None, 0, 0, None, False, ""

    def watch(self, proc):
        """Ажиллаж эхэлсэн Blender. Түүнээс өмнө зогсоосон бол шууд хаана."""
        self.proc = proc
        if self.stop:
            self.halt()
        return proc

    def halt(self):
        self.stop = True
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()

    def check(self):
        if self.stop:
            raise Stopped()

    def text(self, now=None):
        """Явц: хэд дууссан, хэдий хугацаа өнгөрсөн, дундаж хурдаар хэдий үлдсэн."""
        spent = (self.end or now or time.time()) - self.start
        out = (self.note if self.note and not self.done else f"{self.todo}-аас {self.done} зураг дууссан" if self.todo else "зураг хараахан гараагүй") + f", {span(spent)} өнгөрлөө"
        if 0 < self.done < self.todo:
            out += f". Энэ хурдаар ойролцоогоор {span(spent / self.done * (self.todo - self.done))} үлдсэн"
        return out


def span(s):
    m = round(s / 60)
    return "1 минут хүрэхгүй" if m < 1 else f"{m} минут" if m < 90 else f"{m // 60} цаг {m % 60} минут"
