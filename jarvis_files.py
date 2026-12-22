"""JARVIS: компьютер дээрх файл, хавтсыг уншиж AI-д өгөх текст болгоно.

Дэмжих төрөл: код/текст (py, js, html, txt, md, json, csv ...), Word (.docx), Excel (.xlsx),
PowerPoint (.pptx), PDF (.pdf), Jupyter (.ipynb). Хавтас бол доторх файлуудын жагсаалт,
жижиг текст/код файлуудын агуулгыг нийлүүлж өгнө.
"""
import json
import os
import re
import zipfile
from pathlib import Path

TEXT_EXT = {
    ".txt", ".md", ".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".html", ".htm", ".css", ".scss",
    ".json", ".xml", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".csv", ".tsv", ".log", ".sql", ".bat",
    ".cmd", ".ps1", ".sh", ".c", ".h", ".cpp", ".hpp", ".cc", ".cs", ".java", ".kt", ".go", ".rs", ".php", ".rb",
    ".swift", ".dart", ".lua", ".r", ".m", ".vb", ".vbs", ".gd", ".glsl", ".shader", ".vue", ".svelte", ".srt",
    ".env.example", ".gitignore", ".rst", ".tex",
}
DOC_EXT = {".docx", ".xlsx", ".xlsm", ".pptx", ".pdf", ".ipynb"}
READABLE_EXT = TEXT_EXT | DOC_EXT
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "env", "dist", "build", ".idea", ".vscode",
             "$recycle.bin", "system volume information"}
# Нууц мэдээлэл байж болох файлуудыг AI руу илгээхгүй
SECRET_NAMES = re.compile(r"(^\.env$|^\.env\.|id_rsa|id_ed25519|\.pem$|\.key$|\.pfx$|\.p12$|credentials|secret|"
                          r"password|нууц үг|config\.json$)", re.I)
MAX_TEXT_BYTES = 20 * 1024 * 1024


class ReadError(Exception):
    pass


def is_readable(path):
    p = Path(path)
    return p.suffix.lower() in READABLE_EXT or p.name.lower() in {"dockerfile", "makefile", "readme", "license"}


def is_secret(path):
    return bool(SECRET_NAMES.search(Path(path).name))


def _decode(data):
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    if b"\x00" in data[:4096]:
        raise ReadError("Энэ бол текст биш (binary) файл байна.")
    for enc in ("utf-8-sig", "cp1251"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _read_text(p):
    if p.stat().st_size > MAX_TEXT_BYTES:
        raise ReadError("Файл хэт том байна (20 MB-аас их).")
    return _decode(p.read_bytes())


def _read_docx(p):
    try:
        import docx
    except ImportError:
        raise ReadError("Word файл уншихад python-docx сан хэрэгтэй (run_jarvis.bat автоматаар суулгана).")
    d = docx.Document(str(p))
    parts = []
    for para in d.paragraphs:
        if para.text.strip():
            style = (para.style.name or "").lower() if para.style is not None else ""
            parts.append(("# " if style.startswith("heading") or style.startswith("title") else "") + para.text)
    for ti, table in enumerate(d.tables, 1):
        parts.append(f"\n[Хүснэгт {ti}]")
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(parts)


def _read_xlsx(p, max_rows=300):
    try:
        import openpyxl
    except ImportError:
        raise ReadError("Excel файл уншихад openpyxl сан хэрэгтэй.")
    wb = openpyxl.load_workbook(str(p), read_only=True, data_only=True)
    parts = []
    try:
        for ws in wb.worksheets:
            parts.append(f"[Хуудас: {ws.title}]")
            for i, row in enumerate(ws.iter_rows(values_only=True)):
                if i >= max_rows:
                    parts.append(f"... (эхний {max_rows} мөрийг харууллаа)")
                    break
                if any(v is not None for v in row):
                    parts.append(" | ".join("" if v is None else str(v) for v in row))
    finally:
        wb.close()
    return "\n".join(parts)


def _read_pptx(p):
    parts = []
    with zipfile.ZipFile(str(p)) as z:
        slides = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)),
                        key=lambda n: int(re.search(r"(\d+)", n.rsplit("/", 1)[1]).group(1)))
        for n in slides:
            xml = z.read(n).decode("utf-8", errors="replace")
            texts = re.findall(r"<a:t>([^<]*)</a:t>", xml)
            num = re.search(r"(\d+)", n.rsplit("/", 1)[1]).group(1)
            parts.append(f"[Слайд {num}] " + " ".join(texts))
    return "\n".join(parts)


def _read_pdf(p, max_pages=60):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ReadError("PDF уншихад pypdf сан хэрэгтэй (run_jarvis.bat автоматаар суулгана).")
    reader = PdfReader(str(p))
    parts = []
    for i, page in enumerate(reader.pages):
        if i >= max_pages:
            parts.append(f"... (эхний {max_pages} хуудсыг уншлаа)")
            break
        parts.append(f"[Хуудас {i + 1}]\n" + (page.extract_text() or ""))
    text = "\n".join(parts)
    if len(text.strip()) < 20:
        raise ReadError("PDF доторх бичвэрийг уншиж чадсангүй (зураг/скан хэлбэртэй байж магадгүй).")
    return text


def _read_ipynb(p):
    nb = json.loads(_read_text(p))
    parts = []
    for cell in nb.get("cells", []):
        src = "".join(cell.get("source", []))
        parts.append(f"[{cell.get('cell_type', 'cell')}]\n{src}")
    return "\n\n".join(parts)


def read_file(path, max_chars=60000):
    """Файлын агуулгыг текст болгож буцаана: (text, truncated)."""
    p = Path(path)
    if not p.is_file():
        raise ReadError("Файл олдсонгүй.")
    if is_secret(p):
        raise ReadError("Энэ файлд нууц үг, түлхүүр байж болзошгүй тул AI руу илгээхгүй.")
    ext = p.suffix.lower()
    if ext == ".docx":
        text = _read_docx(p)
    elif ext in (".xlsx", ".xlsm"):
        text = _read_xlsx(p)
    elif ext == ".pptx":
        text = _read_pptx(p)
    elif ext == ".pdf":
        text = _read_pdf(p)
    elif ext == ".ipynb":
        text = _read_ipynb(p)
    elif ext in (".doc", ".xls", ".ppt"):
        raise ReadError("Хуучин .doc/.xls/.ppt форматыг уншиж чадахгүй. Word/Excel дээр нээгээд .docx/.xlsx болгон хадгална уу.")
    elif ext in (".exe", ".dll", ".zip", ".rar", ".7z", ".png", ".jpg", ".jpeg", ".gif", ".mp3", ".mp4", ".mkv",
                 ".avi", ".iso", ".msi", ".blend", ".psd", ".dwg", ".skp"):
        raise ReadError(f"{ext} төрлийн файлыг текст болгож уншиж чадахгүй.")
    else:
        text = _read_text(p)
    truncated = len(text) > max_chars
    return (text[:max_chars], truncated)


def read_folder(path, max_chars=60000, max_entries=300):
    """Хавтасны бүтэц + жижиг текст/код файлуудын агуулга."""
    root = Path(path)
    listing, readable = [], []
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP_DIRS and not d.startswith("."))
        rel = Path(base).relative_to(root)
        depth = len(rel.parts)
        if depth > 4:
            dirs[:] = []
            continue
        for f in sorted(files):
            fp = Path(base) / f
            try:
                size = fp.stat().st_size
            except OSError:
                continue
            if len(listing) < max_entries:
                listing.append(f"{(rel / f).as_posix()}  ({size // 1024 + 1} KB)")
            if is_readable(fp) and not is_secret(fp) and size < 400 * 1024:
                readable.append(fp)
    parts = [f"[Хавтас: {root}]", "Файлууд:"] + listing
    if len(listing) >= max_entries:
        parts.append(f"... (эхний {max_entries} файлыг жагсаалаа)")
    budget = max_chars - sum(len(x) + 1 for x in parts)
    truncated = False
    # Код/текст файлуудыг эхлээд, дараа нь баримт бичгүүд
    readable.sort(key=lambda fp: (fp.suffix.lower() in DOC_EXT, len(fp.relative_to(root).parts), fp.name.lower()))
    for fp in readable:
        if budget <= 500:
            truncated = True
            break
        try:
            text, _ = read_file(fp, max_chars=budget - 200)
        except Exception:
            continue
        block = f"\n===== {fp.relative_to(root).as_posix()} =====\n{text}"
        parts.append(block[:budget])
        budget -= len(block)
    return ("\n".join(parts)[:max_chars], truncated)
