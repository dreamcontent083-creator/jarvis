"""JARVIS: захиалагчид өгөх багц. "zahialagchid ogoh bagts garga" → 3D (HTML), бүх хуудас нэг PDF, материалын тооцоо (Excel), DWG нэг хавтсанд.

Энд хүсэлт таних, файлуудыг бэлдэх хэсэг. AutoCAD, Blender-ийг main.bundle_command ажиллуулна. Захиалагч руу өөрөө юу ч явуулдаггүй.
"""
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

HEALTH = [
    ("draw", "Захиалагчид өгөх багц: материалын тооцоо", "@bundle", {"cmd": "zahialagchid ogoh bagts garga 3dgui", "files": "xlsx"}),
    ("blender", "Захиалагчид өгөх багц: 3D", "@bundle", {"cmd": "zahialagchid ogoh bagts garga 360gui", "files": "html xlsx"}),
    ("autocad", "Захиалагчид өгөх багц: PDF, DWG", "@bundle", {"cmd": "zahialagchid ogoh bagts garga 3dgui", "files": "pdf dwg xlsx", "mine": True}),
]
NAMES = {"3d": "1_3D_zagvar.html", "pdf": "2_Zurag.pdf", "xlsx": "3_Materialiin_tootsoo.xlsx", "dwg": "4_AutoCAD_zurag.dwg"}
WHAT = {"3d": "3D загвар, хөтчөөр нээнэ", "pdf": "зургийн хуудсууд", "xlsx": "материалын тооцоо", "dwg": "AutoCAD зураг, засаж болно"}

# ---------- Хүсэлт ----------
WHO = ["захиалагч", "zahialagch", "zahialgch", "zahalagch", "хэрэглэгч", "hereglegch", "үйлчлүүлэгч", "uilchluulegch", "vilchlvvlegch", "клиент", "client", "klient"]
PACK = ["багц", "bagts", "bagtz", "bagc"]
GIVE = ["өгөх", "ugoh", "uguh", "ogoh", "явуулах", "yavuulah", "илгээх", "ilgeeh"]
FILES = ["файл", "file", "fail", "fayl", "pdf", "пдф", "dwg", "3d", "3д", "материал", "material"]
MAKE = ["гарга", "garga", "бэлд", "beld", "бэлтгэ", "beltge", "хийж", "hiij", "хийгээд", "hiigeed", "хий!", "hii!", "hiigeech", "нэгтгэ", "negtge", "цуглуул", "tsugluul", "багцал", "bagtsal", "bagtslaa"]
OTHER = ["унш", "unsh", "word", "ворд", "messenger", "мессеж", "messej", "message", "chat", "чат", "хариу", "hariu", "zip", "sketchup", "скетчап", "зур!", "zur!", "зураад", "zuraad"]
_GUI = r"\S{0,3}[\s-]*(?:гүй|гуй|gui|güi|guy|оруулахгүй|оруулахгуй|oruulahgui|хэрэггүй|hereggui|битгий|bitgii)"
_PART = {"3d": r"(?<!\w)(?:3d|3д|html|web|вэб|веб)", "pdf": r"(?<!\w)(?:pdf|пдф)", "dwg": r"(?<!\w)(?:dwg|autocad|автокад)", "xlsx": r"(?<!\w)(?:материал\w*|material\w*|тооцоо\w*|tootsoo\w*|excel|эксел|xlsx)"}
_ONLY = re.compile(r"(?<!\w)(?:зөвхөн|зовхон|zuvhun|zovhon|zowhon|zuwhun)(?!\w)")
_LOCK = re.compile(r"(?:засуулах|засах|zasuulah|zasah|zasagdah|засагдах)\s*(?:гүй|гуй|gui)")
_PRICE = re.compile(r"(?<!\w)(?:үнэтэй|унэтэй|unetei|vnetei|үнийн|унийн|uniin|vniin)")


def request(c, has):
    """{"parts": {"3d", "pdf", "xlsx", "dwg"}-ийн сонгосон нь, "price": үнийг Excel-д оруулах эсэх} эсвэл None. has(үгс): main-ийн _has."""
    if has(OTHER) or not has(MAKE) or re.search(r"\d\s*[*xх×]\s*\d", c):
        return None
    alone = has(PACK) and len(c.split()) <= 3
    if not (has(WHO) and (has(PACK) or has(GIVE) and has(FILES)) or alone):
        return None
    off = {k for k, p in _PART.items() if re.search(p + _GUI, c)} | ({"dwg"} if _LOCK.search(c) else set())
    named = {k for k, p in _PART.items() if re.search(p, c)} - off
    return {"parts": (named if _ONLY.search(c) and named else set(NAMES)) - off, "price": bool(_PRICE.search(c))}


# ---------- Хавтас, файл ----------
def folder(home, plan=None, name=""):
    """Documents\\JARVIS\\zahialagch\\<огноо>_<төрөл хэмжээ>: шинэ хавтас."""
    tag = f"{plan.get('purpose') or 'house'}_{plan['w']:g}x{plan['d']:g}" if plan else re.sub(r"[^\w\-.]", "_", name)[:40]
    d = Path(home) / "Documents" / "JARVIS" / "zahialagch" / f"{datetime.now():%Y%m%d_%H%M%S}_{tag}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def merge_pdfs(files, out):
    """Хуудсуудыг дарааллаар нь нэг PDF болгоно. Хуудасны тоо."""
    from pypdf import PdfWriter
    w = PdfWriter()
    for f in files:
        w.append(str(f))
    with open(out, "wb") as f:
        w.write(f)
    n = len(w.pages)
    w.close()
    return n


def find_dwg(home, plan):
    """Энэ планаар зурсан хамгийн сүүлийн DWG (JARVIS дахин асаж, AutoCAD хаалттай байсан ч), эсвэл None."""
    same = lambda p: json.dumps(p, sort_keys=True, ensure_ascii=False)
    want = same(plan)
    for f in sorted((Path(home) / "Documents" / "JARVIS" / "autocad").glob("*/*.jarvis.json"), reverse=True)[:40]:
        dwg = f.with_name(f.name[:-len(".jarvis.json")] + ".dwg")
        try:
            if dwg.is_file() and same(json.loads(f.read_text(encoding="utf-8")).get("plan")) == want:
                return str(dwg)
        except (OSError, ValueError, AttributeError):
            continue
    return None


def key(plan, *more):
    """Өмнө гаргасан 3D энэ планых мөн эсэхийг таних түлхүүр."""
    return json.dumps([plan, *more], sort_keys=True, ensure_ascii=False, default=str)


# ---------- Материалын тооцоо ----------
def takeoff(plan):
    """{"finish": [(тэмдэг, нэр, хэмжээ)], "openings": [(тэмдэг, нэр, тоо)], "furniture": [(нэр, хэмжээ, тоо)]}: зургийн түүврийн хуудастай ижил тоо."""
    import jarvis_acadpro as PR
    import jarvis_elev as EL
    import jarvis_house
    import jarvis_interior as JI
    import jarvis_light
    res = JI.build_office(plan) if plan.get("purpose") == "office" or JI.venue(plan) else PR.build(plan, elevations=True) if jarvis_house.is_full(plan) else {}
    if res.get("takeoff"):
        return res["takeoff"]
    total, names = EL.wall_totals(plan, jarvis_light.furniture_fn(plan)), EL.finish_names("", (), plan)
    return {"finish": [(k, names.get(k, ""), f"{v:.1f} " + ("м" if k == "ПЛ-1" else "м²")) for k, v in total.items()], "openings": [], "furniture": []}


def write_xlsx(plan, out, price=False):
    """Материалын тооцоог Excel болгоно. price: дэлгүүрээс сонгосон барааны үнэ, дүнг оруулна. Мөрийн тоо."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    import jarvis_web3d
    T, wb, count = takeoff(plan), Workbook(), 0

    def table(title, head, rows, widths, foot=()):
        nonlocal count
        ws = wb.create_sheet(title)
        ws.append([jarvis_web3d.title(plan)])
        ws["A1"].font = Font(bold=True, size=13)
        ws.append([])
        ws.append(head)
        for cell in ws[3]:
            cell.font = Font(bold=True)
        for r in rows:
            ws.append(r)
            count += 1
        for i, w in enumerate(widths):
            ws.column_dimensions["ABCDEFGH"[i]].width = w
        for row in ws.iter_rows(min_row=4, min_col=2, max_col=2):
            row[0].alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "A4"
        ws.page_setup.orientation, ws.page_setup.paperSize, ws.page_setup.fitToHeight = "portrait", 9, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        if foot:
            ws.append([])
            for t in foot:
                ws.append([t])
        return ws
    wb.remove(wb.active)
    finish = []
    for code, name, size in T["finish"]:
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(.*)", str(size).strip())
        if code:                                         # тэмдэггүй мөр нь тайлбар, барааны үнэ
            finish.append([code, name, float(m.group(1)) if m else size, m.group(2) if m else ""])
    table("Өнгөлгөө", ["Тэмдэг", "Материал", "Хэмжээ", "Нэгж"], finish, (10, 70, 12, 12),
          ("Цэвэр хэмжээ: хаягдал, нөөц ороогүй.", "Захиалахын өмнө газар дээр нь хэмжиж баталгаажуулна."))
    if T["openings"]:
        table("Цонх, хаалга", ["Тэмдэг", "Нэр, хэмжээ", "Тоо, ш"], [[a, b, int(n)] for a, b, n in T["openings"]], (10, 70, 12))
    if T["furniture"]:
        table("Тавилга", ["№", "Нэр", "Хэмжээ, мм", "Тоо"], [[i, a, b, int(n) if str(n).isdigit() else n] for i, (a, b, n) in enumerate(T["furniture"], 1)], (6, 60, 24, 10))
    if price:
        _prices(plan, table)
    wb.save(str(out))
    return count


def _prices(plan, table):
    import jarvis_catalog as CT
    import jarvis_cost as K
    have = CT.clean(plan.get("products"))
    rows, lines = [], K.lines(have, K.areas(plan))
    for k, x in lines.items():                          # томьёо биш тоо: утсаар урьдчилж харахад ч дүн нь гарна
        ok = x["sum"] is not None
        rows.append([CT.CODE[k], CT.label(k, have[k], 90), x["qty"] if ok else None, x["unit"], have[k]["price"] or None, x["sum"] if ok else "дүнд ороогүй: " + x["why"]])
    if not rows:
        return
    ws = table("Үнэ", ["Тэмдэг", "Бараа", "Тоо", "Нэгж", "Нэгж үнэ, ₮", "Дүн, ₮"], rows + [["", "Нийт", None, None, None, K.total(lines)]], (10, 60, 10, 8, 14, 16),
               ("Дэлгүүрийн урьдчилсан үнэ. Хаягдал, хүргэлт, ажлын хөлс ороогүй. Захиалахын өмнө үнийг лавлана.",))
    for row in ws.iter_rows(min_row=4, min_col=5, max_col=6):
        for cell in row:
            cell.number_format = "#,##0"


def copy(src, dst):
    shutil.copy2(src, dst)
    return Path(dst).stat().st_size > 0


def report(out, done, missing):
    """Эцсийн хариу. done: {хэсэг: нэмэлт тайлбар}, missing: [шалтгаан]."""
    lines = [f"Захиалагчид өгөх багц бэлэн: {out}"] if done else ["Багцад оруулах файл гарсангүй."]
    for k in NAMES:
        if k in done:
            f = next(Path(out).glob(Path(NAMES[k]).stem + ".*"))           # DWG нь DXF байж болно
            lines.append(f"• {f.name}: {WHAT[k]}" + (f", {done[k]}" if done[k] else "") + f", {max(0.1, f.stat().st_size / 1e6):.1f} МБ")
    lines += ["⚠️ " + t for t in missing]
    if done:
        lines.append("Өөрөө нээж шалгаад явуулаарай: хавтсаа Google Drive-д оруулаад линкийг нь Messenger-ээр өгөхөд амар.")
        if "dwg" in done:
            lines.append("DWG-г захиалагч засаж чадна. Өгөхгүй бол \"zahialagchid ogoh bagts garga dwg-gui\" гэнэ, эсвэл тэр файлыг хасаарай.")
    return "\n".join(lines)
