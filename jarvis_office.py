"""Word / Excel-тэй ажиллах хэсэг.

Microsoft Office суусан бол COM (pywin32)-оор нээлттэй Word/Excel дээр шууд бичнэ.
Office эсвэл pywin32 байхгүй бол python-docx / openpyxl-ээр файл үүсгээд нээнэ.
COM объектууд нэг thread-д л ажилладаг тул бүх Office үйлдлийг тусдаа OfficeWorker thread-д гүйцэтгэнэ.
"""
import json
import os
import queue
import re
import threading
from datetime import datetime
from pathlib import Path

# Word-ийн суурь стилийн дугаарууд (хэлнээс үл хамаарна)
WD_NORMAL, WD_H1, WD_H2, WD_H3, WD_TITLE = -1, -2, -3, -4, -63
WD_BULLET, WD_NUMBER = -49, -50

OUTPUT_DIR = Path.home() / "Documents" / "JARVIS"


def parse_markdown(text):
    """AI-ийн Markdown текстийг (стиль, мөр) жагсаалт болгоно."""
    blocks = []
    table = []

    def flush_table():
        if table:
            blocks.append(("table", [row[:] for row in table]))
            table.clear()

    for raw in text.replace("\r\n", "\n").split("\n"):
        line = raw.rstrip()
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            table.append([clean_inline(c) for c in cells])
            continue
        flush_table()
        if not stripped or stripped.startswith("```"):
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", stripped)
        if m:
            level = len(m.group(1))
            style = {1: "title", 2: "h1", 3: "h2"}.get(level, "h3")
            blocks.append((style, clean_inline(m.group(2))))
        elif re.match(r"^[-*•]\s+", stripped):
            blocks.append(("bullet", clean_inline(re.sub(r"^[-*•]\s+", "", stripped))))
        elif re.match(r"^\d+[.)]\s+", stripped):
            blocks.append(("number", clean_inline(re.sub(r"^\d+[.)]\s+", "", stripped))))
        else:
            blocks.append(("normal", clean_inline(stripped)))
    flush_table()
    if blocks and blocks[0][0] == "h1" and not any(b[0] == "title" for b in blocks):
        blocks[0] = ("title", blocks[0][1])
    return blocks


def clean_inline(text):
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"__(.+?)__", r"\1", text)
    text = re.sub(r"(?<!\w)\*(.+?)\*(?!\w)", r"\1", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    return text.strip()


def parse_sheet_json(text):
    """AI-ийн JSON хариуг уншина (```json блок дотор байж болно)."""
    m = re.search(r"```(?:json)?\s*\n(.*?)```", text, re.S)
    raw = m.group(1) if m else text
    start, end = raw.find("{"), raw.rfind("}")
    data = json.loads(raw[start:end + 1])
    sheets = data.get("sheets") or []
    if not sheets:
        raise ValueError("no sheets")
    for sh in sheets:
        sh["name"] = re.sub(r"[\[\]:*?/\\]", "", str(sh.get("name") or "Sheet"))[:31] or "Sheet"
        sh["columns"] = [str(c) for c in sh.get("columns") or []]
        sh["rows"] = [list(r) for r in sh.get("rows") or []]
        sh["formats"] = list(sh.get("formats") or [])
    return data


def col_letter(n):
    s = ""
    while n:
        n, rem = divmod(n - 1, 26)
        s = chr(65 + rem) + s
    return s


class OfficeWorker:
    def __init__(self, log=print):
        self.log = log
        self.jobs = queue.Queue()
        self.word = None
        self.excel = None
        self.doc = None
        self.com_ok = None
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        try:
            import pythoncom
            pythoncom.CoInitialize()
        except Exception:
            pass
        while True:
            fn, done, box = self.jobs.get()
            try:
                box["result"] = fn()
            except Exception as e:
                box["error"] = e
                self.log(f"Office error: {type(e).__name__}: {e}")
            done.set()

    def call(self, fn, timeout=300):
        done, box = threading.Event(), {}
        self.jobs.put((fn, done, box))
        done.wait(timeout)
        if "error" in box:
            raise box["error"]
        return box.get("result")

    # ---------- COM туслахууд ----------
    def _com(self, prog_id):
        import win32com.client
        try:
            return win32com.client.GetActiveObject(prog_id), True  # нээлттэй байгааг ашиглана
        except Exception:
            return win32com.client.Dispatch(prog_id), False

    def has_com(self):
        if self.com_ok is None:
            try:
                import win32com.client  # noqa: F401
                self.com_ok = os.name == "nt"
            except ImportError:
                self.com_ok = False
        return self.com_ok

    def _word_doc(self, new=False):
        app, was_running = self._com("Word.Application")
        app.Visible = True
        self.word = app
        if new or app.Documents.Count == 0:
            self.doc = app.Documents.Add()
        else:
            self.doc = app.ActiveDocument
        try:
            app.Activate()
            self.doc.Activate()
        except Exception:
            pass
        return app, was_running

    # ---------- Нийтийн функцууд ----------
    def open_word(self, new=False):
        """Word-ийг нээнэ (нээлттэй бол түүнийг ашиглана). Буцаах: 'reused' | 'opened' | 'nocom'"""
        if not self.has_com():
            return "nocom"

        def job():
            _, was_running = self._word_doc(new)
            return "reused" if was_running and not new else "opened"
        return self.call(job)

    def type_text(self, text, style=None, new_paragraph=False):
        """Word-ийн курсорын байрлалд текст бичнэ (дуугаар бичүүлэх үед)."""
        def job():
            if self.word is None:
                self._word_doc(False)
            sel = self.word.Selection
            if style is not None:
                sel.Style = self.word.ActiveDocument.Styles(style)
            if text:
                sel.TypeText(text)
            if new_paragraph:
                sel.TypeParagraph()
        return self.call(job)

    def write_document(self, markdown, title_hint="JARVIS", new_doc=False):
        blocks = parse_markdown(markdown)
        if self.has_com():
            try:
                return self.call(lambda: self._write_doc_com(blocks, new_doc)), "word"
            except Exception as e:
                self.log(f"Word COM failed, using python-docx: {e}")
        return self._write_doc_file(blocks, title_hint), "file"

    def _write_doc_com(self, blocks, new_doc=False):
        # Нээлттэй Word баримт байвал түүний төгсгөлд бичнэ, үгүй бол шинэ баримт нээнэ
        app, _ = self._word_doc(new=new_doc)
        sel = app.Selection
        doc = app.ActiveDocument
        sel.EndKey(6)  # баримтын төгсгөл
        if len(doc.Content.Text.strip()) > 0:
            sel.TypeParagraph()
        style_map = {"title": WD_TITLE, "h1": WD_H1, "h2": WD_H2, "h3": WD_H3,
                     "bullet": WD_BULLET, "number": WD_NUMBER, "normal": WD_NORMAL}
        for kind, content in blocks:
            if kind == "table":
                rows, cols = len(content), max(len(r) for r in content)
                sel.Style = doc.Styles(WD_NORMAL)
                tbl = doc.Tables.Add(sel.Range, rows, cols)
                try:
                    tbl.Style = "Grid Table 4 - Accent 1"
                except Exception:
                    tbl.Borders.Enable = True
                for i, row in enumerate(content, 1):
                    for j, val in enumerate(row, 1):
                        tbl.Cell(i, j).Range.Text = val
                tbl.Rows(1).Range.Font.Bold = True
                tbl.AutoFitBehavior(1)
                sel.EndKey(6)  # документын төгсгөл
                sel.TypeParagraph()
                continue
            sel.Style = doc.Styles(style_map[kind])
            sel.TypeText(content)
            sel.TypeParagraph()
        sel.Style = doc.Styles(WD_NORMAL)
        return doc.FullName or "Word (хадгалаагүй)"

    def _write_doc_file(self, blocks, title_hint):
        from docx import Document
        doc = Document()
        for kind, content in blocks:
            if kind == "title":
                doc.add_heading(content, level=0)
            elif kind in ("h1", "h2", "h3"):
                doc.add_heading(content, level=int(kind[1]))
            elif kind == "bullet":
                doc.add_paragraph(content, style="List Bullet")
            elif kind == "number":
                doc.add_paragraph(content, style="List Number")
            elif kind == "table":
                cols = max(len(r) for r in content)
                t = doc.add_table(rows=len(content), cols=cols)
                t.style = "Table Grid"
                for i, row in enumerate(content):
                    for j, val in enumerate(row):
                        t.cell(i, j).text = val
                for cell in t.rows[0].cells:
                    for run in cell.paragraphs[0].runs:
                        run.bold = True
            else:
                doc.add_paragraph(content)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        path = OUTPUT_DIR / f"{safe_name(title_hint)}_{datetime.now():%Y%m%d_%H%M%S}.docx"
        doc.save(path)
        open_file(path)
        return str(path)

    def write_workbook(self, data):
        if self.has_com():
            try:
                return self.call(lambda: self._write_xl_com(data)), "excel"
            except Exception as e:
                self.log(f"Excel COM failed, using openpyxl: {e}")
        return self._write_xl_file(data), "file"

    def _write_xl_com(self, data):
        app, _ = self._com("Excel.Application")
        app.Visible = True
        wb = app.Workbooks.Add()
        for idx, sh in enumerate(data["sheets"]):
            ws = wb.Worksheets(1) if idx == 0 else wb.Worksheets.Add(After=wb.Worksheets(wb.Worksheets.Count))
            ws.Name = sh["name"]
            cols = sh["columns"]
            for j, name in enumerate(cols, 1):
                ws.Cells(1, j).Value = name
            for i, row in enumerate(sh["rows"], 2):
                for j, val in enumerate(row, 1):
                    cell = ws.Cells(i, j)
                    if isinstance(val, str) and val.startswith("="):
                        cell.Formula = val
                    else:
                        cell.Value = val
            n_rows, n_cols = len(sh["rows"]) + 1, max(len(cols), 1)
            rng = ws.Range(ws.Cells(1, 1), ws.Cells(n_rows, n_cols))
            try:
                lo = ws.ListObjects.Add(1, rng, None, 1)
                lo.TableStyle = "TableStyleMedium2"
            except Exception:
                ws.Rows(1).Font.Bold = True
            for j, fmt in enumerate(sh["formats"], 1):
                if fmt:
                    ws.Range(ws.Cells(2, j), ws.Cells(max(n_rows, 2), j)).NumberFormat = fmt
            ws.Columns.AutoFit()
            ws.Activate()
            app.ActiveWindow.SplitRow = 1
            app.ActiveWindow.FreezePanes = True
        wb.Worksheets(1).Activate()
        return wb.Name

    def _write_xl_file(self, data):
        from openpyxl import Workbook
        from openpyxl.styles import Font
        from openpyxl.worksheet.table import Table, TableStyleInfo
        wb = Workbook()
        for idx, sh in enumerate(data["sheets"]):
            ws = wb.active if idx == 0 else wb.create_sheet()
            ws.title = sh["name"]
            ws.append(sh["columns"])
            for row in sh["rows"]:
                ws.append(row)
            n_rows, n_cols = len(sh["rows"]) + 1, max(len(sh["columns"]), 1)
            if n_rows > 1 and sh["columns"]:
                ref = f"A1:{col_letter(n_cols)}{n_rows}"
                tbl = Table(displayName=f"JarvisTable{idx + 1}", ref=ref)
                tbl.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
                ws.add_table(tbl)
            else:
                for cell in ws[1]:
                    cell.font = Font(bold=True)
            for j, fmt in enumerate(sh["formats"], 1):
                if fmt:
                    for r in range(2, n_rows + 1):
                        ws.cell(r, j).number_format = fmt
            for j in range(1, n_cols + 1):
                width = max(len(str(ws.cell(r, j).value or "")) for r in range(1, n_rows + 1))
                ws.column_dimensions[col_letter(j)].width = min(max(10, width + 2), 60)
            ws.freeze_panes = "A2"
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        path = OUTPUT_DIR / f"{safe_name(data.get('title') or 'JARVIS')}_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
        wb.save(path)
        open_file(path)
        return str(path)


def safe_name(text):
    return re.sub(r"[^\w\-]+", "_", str(text)).strip("_")[:40] or "JARVIS"


def open_file(path):
    try:
        os.startfile(str(path))
    except Exception:
        pass
