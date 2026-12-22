"""JARVIS код горим: төслийн файлууд, функц/класс, тэдгээрийн уялдааг (хэн хэнийг import/дууддаг)
ойлгож AI-д өгнө. AI-ийн санал болгосон өөрчлөлтийг diff хэлбэрээр харуулж, зөвшөөрвөл backup хийгээд бичнэ.
"""
import ast
import difflib
import os
import re
import shutil
import time
from pathlib import Path

CODE_EXT = {".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".html", ".css", ".scss",
            ".json", ".java", ".kt", ".cs", ".cpp", ".cc", ".c", ".h", ".hpp", ".go", ".rs", ".php", ".rb", ".swift",
            ".dart", ".lua", ".gd", ".sql", ".bat", ".ps1", ".sh", ".toml", ".yml", ".yaml", ".md", ".txt", ".ini", ".cfg"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "env", "dist", "build", ".idea", ".vscode",
             ".next", "target", "bin", "obj", "backup", ".mypy_cache", ".pytest_cache"}
SECRET = re.compile(r"(^\.env|id_rsa|\.pem$|\.key$|credentials|secret|config\.json$)", re.I)
MAX_FILE = 300 * 1024

CODE_PROMPT = """You are JARVIS in PROFESSIONAL PROGRAMMER mode: a senior software engineer pair-programming with the user.
The user speaks Mongolian (often Latin letters) or English. Explain in natural Cyrillic Mongolian for Mongolian users
(keep code, identifiers and technical terms in English).

How you work:
- First understand the PROJECT MAP below: which files exist, what each defines, who imports/calls whom. Before changing
  a function, check every place that uses it (see "used by") and keep them working: update callers, imports and
  signatures together. Mention which other files are affected.
- Remember the earlier conversation in this session: decisions, file names and code already discussed.
- Write production-quality code: clear names, small functions, error handling, no dead code, consistent with the
  project's existing style, language version and libraries. Do not invent APIs; if unsure, say so.
- When the user asks for a change or new code, briefly explain the plan (2-5 sentences), then give each changed or
  new file IN FULL inside a block whose first line names the path relative to the project root:
```file:relative/path.py
<complete new file content>
```
  JARVIS shows the user a diff and writes the file only after approval (with a backup). Only output files that change.
  For a very large file you may instead output only the changed function(s) in a normal ```python block and say where
  they go.
- For questions (what does X do, where is Y used, why does Z fail) answer from the code; cite file names and functions.
- Keep the spoken part short; put details in the code blocks."""


def _iter_files(root):
    root = Path(root)
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP_DIRS and not d.startswith("."))
        if len(Path(base).relative_to(root).parts) > 6:
            dirs[:] = []
            continue
        for f in sorted(files):
            p = Path(base) / f
            if p.suffix.lower() in CODE_EXT and not SECRET.search(f):
                try:
                    if p.stat().st_size <= MAX_FILE:
                        yield p
                except OSError:
                    continue


def read_text(p):
    data = Path(p).read_bytes()
    for enc in ("utf-8-sig", "cp1251"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _py_info(text):
    """Python файлын import, функц/класс, дуудсан нэрс."""
    tree = ast.parse(text)
    imports, defs, calls = [], [], {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mod = ("." * node.level) + (node.module or "")
            imports.append(mod + ":" + ",".join(a.name for a in node.names))
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defs.append(f"def {node.name}({', '.join(a.arg for a in node.args.args)})")
        elif isinstance(node, ast.ClassDef):
            methods = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            defs.append(f"class {node.name}: " + ", ".join(methods[:40]) + (" ..." if len(methods) > 40 else ""))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
            if name:
                calls[name] = calls.get(name, 0) + 1
    return imports, defs, calls


JS_IMPORT = re.compile(r"""(?:import\s[^'"]*?from\s*|require\(\s*|import\(\s*)['"]([^'"]+)['"]""")
JS_DEF = re.compile(r"(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function\s+(\w+)|class\s+(\w+)|"
                    r"(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>)")


def _js_info(text):
    imports = JS_IMPORT.findall(text)
    defs = [next(g for g in m if g) for m in JS_DEF.findall(text)]
    calls = {}
    for name in re.findall(r"\b([A-Za-z_]\w*)\s*\(", text):
        calls[name] = calls.get(name, 0) + 1
    return imports, defs, calls


def project_map(root, max_chars=20000):
    """Төслийн бүтэц ба уялдааны тойм (AI-д өгөх текст) болон файлын жагсаалт."""
    root = Path(root)
    files = list(_iter_files(root))
    info, defined_in = {}, {}
    for p in files:
        rel = p.relative_to(root).as_posix()
        try:
            text = read_text(p)
        except OSError:
            continue
        ext = p.suffix.lower()
        try:
            if ext in (".py", ".pyw"):
                imports, defs, calls = _py_info(text)
            elif ext in (".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte"):
                imports, defs, calls = _js_info(text)
            else:
                imports, defs, calls = [], [], {}
        except SyntaxError as e:
            imports, defs, calls = [], [f"(SyntaxError line {e.lineno}: {e.msg})"], {}
        info[rel] = {"lines": text.count("\n") + 1, "imports": imports, "defs": defs, "calls": calls}
        for d in defs:
            m = re.match(r"(?:def|class)\s+(\w+)|(\w+)", d)
            name = m.group(1) or m.group(2) if m else None
            if name:
                defined_in.setdefault(name, set()).add(rel)
    # Модуль хоорондын уялдаа: аль файл, өөр файлд тодорхойлсон аль функцийг дууддаг вэ
    stems = {Path(r).stem: r for r in info}
    lines = [f"PROJECT: {root}", f"{len(info)} code files", ""]
    used_by = {}
    for rel, d in info.items():
        deps = set()
        for imp in d["imports"]:
            mod = imp.split(":")[0].lstrip(".").split(".")[-1]
            base = Path(imp.split(":")[0]).stem if "/" in imp else mod
            if base in stems and stems[base] != rel:
                deps.add(stems[base])
        for name in d["calls"]:
            for other in defined_in.get(name, ()):
                if other != rel:
                    deps.add(other)
                    used_by.setdefault(other, {}).setdefault(name, set()).add(rel)
        d["deps"] = sorted(deps)
    for rel, d in info.items():
        lines.append(f"## {rel} ({d['lines']} lines)")
        if d["defs"]:
            lines.append("  defines: " + "; ".join(d["defs"][:60]))
        ext_imports = [i for i in d["imports"] if not any(i.split(":")[0].lstrip(".").endswith(s) for s in stems)]
        if ext_imports:
            lines.append("  imports: " + ", ".join(ext_imports[:25]))
        if d["deps"]:
            lines.append("  depends on: " + ", ".join(d["deps"]))
        ub = used_by.get(rel)
        if ub:
            lines.append("  used by: " + "; ".join(f"{n} ← {', '.join(sorted(fs))}" for n, fs in list(ub.items())[:30]))
    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[:max_chars] + "\n... (map truncated)"
    return text, [Path(root) / r for r in info]


def pick_files(root, files, question, history_text="", budget=45000):
    """Асуултад хамааралтай файлуудыг сонгож агуулгыг нь буцаана."""
    root = Path(root)
    q = (question + " " + history_text).lower()
    scored = []
    for p in files:
        rel = p.relative_to(root).as_posix().lower()
        score = 0
        if rel in q or p.name.lower() in q:
            score += 10
        if p.stem.lower() in q and len(p.stem) > 2:
            score += 5
        try:
            text = read_text(p)
        except OSError:
            continue
        for word in set(re.findall(r"[a-z_][a-z0-9_]{3,}", q)):
            if re.search(r"\b(def|class|function|const|let|var)\s+" + re.escape(word) + r"\b", text, re.I):
                score += 4
        if p.stem.lower() in ("main", "app", "index", "__init__") and p.suffix in (".py", ".js", ".ts"):
            score += 1
        scored.append((score, -len(text), p, text))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    parts, used = [], 0
    for score, _, p, text in scored:
        if score <= 0 and used > budget * 0.5:
            break
        block = f"\n===== {p.relative_to(root).as_posix()} =====\n{text}"
        if used + len(block) > budget:
            if score >= 5 and used < budget * 0.9:
                parts.append(block[:budget - used] + "\n... (truncated)")
                used = budget
            continue
        parts.append(block)
        used += len(block)
    return "".join(parts)


FILE_BLOCK = re.compile(r"```file:\s*([^\n`]+?)\s*\n(.*?)```", re.S)


def proposed_changes(answer, root):
    """AI хариунаас ```file:path ...``` блокуудыг олно: [(abs_path, rel, new_text, old_text_or_None)]."""
    root = Path(root).resolve()
    out = []
    for rel, body in FILE_BLOCK.findall(answer):
        rel = rel.strip().strip("\"'").replace("\\", "/").lstrip("/")
        target = (root / rel).resolve()
        if root not in target.parents and target != root:
            continue  # төслийн гадна бичихгүй
        if SECRET.search(target.name):
            continue
        old = read_text(target) if target.exists() else None
        out.append((target, rel, body if body.endswith("\n") else body + "\n", old))
    return out


def make_diff(rel, old, new, max_lines=400):
    if old is None:
        lines = new.splitlines()
        head = [f"+++ ШИНЭ ФАЙЛ: {rel} ({len(lines)} мөр)"] + ["+ " + l for l in lines[:max_lines]]
        return "\n".join(head + (["..."] if len(lines) > max_lines else []))
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), f"{rel} (хуучин)", f"{rel} (шинэ)", lineterm="", n=2))
    if not diff:
        return f"{rel}: өөрчлөлт алга"
    return "\n".join(diff[:max_lines] + (["..."] if len(diff) > max_lines else []))


def apply_changes(changes, backup_root):
    """Backup хийгээд бичнэ. Backup хавтсыг буцаана."""
    stamp = time.strftime("%Y%m%d_%H%M%S")
    bdir = Path(backup_root) / stamp
    for target, rel, new, old in changes:
        if old is not None:
            dest = bdir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, dest)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(new, encoding="utf-8")
    return bdir


# ---------- Төслийг ажиллуулж тест хийх ----------
import json as _json
import subprocess
import sys


def _python_for(root):
    """Төслийн өөрийн .venv байвал түүнийг, үгүй бол системийн Python-ийг сонгоно."""
    root = Path(root)
    for cand in (root / ".venv" / "Scripts" / "python.exe", root / "venv" / "Scripts" / "python.exe",
                 root / ".venv" / "bin" / "python", root / "venv" / "bin" / "python"):
        if cand.exists():
            return str(cand)
    if getattr(sys, "frozen", False):  # JARVIS.exe бол sys.executable нь Python биш
        return shutil.which("py") or shutil.which("python") or "python"
    return sys.executable


def detect_tests(root):
    """Ажиллуулах шалгалтуудын жагсаалт: [(нэр, cmd list, timeout, long_running_ok)]."""
    root = Path(root)
    plans = []
    py_files = [p for p in _iter_files(root) if p.suffix == ".py"]
    if py_files:
        py = _python_for(root)
        plans.append(("Python синтакс шалгалт", [py, "-m", "compileall", "-q", "-x", r"[\\/](\.venv|venv|node_modules)[\\/]", "."], 120, False))
        has_tests = any(p.name.startswith("test_") or p.name.endswith("_test.py") for p in py_files)
        if has_tests:
            try:
                ok = subprocess.run([py, "-c", "import pytest"], cwd=root, capture_output=True, timeout=30).returncode == 0
            except Exception:
                ok = False
            plans.append(("Тестүүд (pytest)" if ok else "Тестүүд (unittest)",
                          [py, "-m", "pytest", "-q", "--maxfail=20"] if ok else [py, "-m", "unittest", "discover", "-v"],
                          600, False))
        entry = next((root / n for n in ("main.py", "app.py", "run.py", "manage.py", "__main__.py") if (root / n).exists()), None)
        if entry is not None and entry.name != "manage.py":
            plans.append((f"Програмыг ажиллуулах ({entry.name})", [py, entry.name], 20, True))
    pkg = root / "package.json"
    if pkg.exists():
        npm = shutil.which("npm") or shutil.which("npm.cmd") or "npm"
        try:
            scripts = _json.loads(read_text(pkg)).get("scripts", {})
        except Exception:
            scripts = {}
        if "test" in scripts and "no test specified" not in scripts["test"]:
            plans.append(("Тестүүд (npm test)", [npm, "test"], 600, False))
        if "build" in scripts:
            plans.append(("Build (npm run build)", [npm, "run", "build"], 600, False))
        if not scripts:
            node = shutil.which("node") or "node"
            entry = next((n for n in ("index.js", "main.js", "app.js", "server.js") if (root / n).exists()), None)
            if entry:
                plans.append((f"Програмыг ажиллуулах ({entry})", [node, entry], 20, True))
    return plans


def run_plan(root, cmd, timeout, long_running_ok, max_chars=8000):
    """(status, exit_code, output). status: ok / fail / running (тогтоосон хугацаанд унтраагүй = ажиллаж байна)."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.Popen(cmd, cwd=str(root), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                                creationflags=flags, shell=False)
    except FileNotFoundError as e:
        return "fail", -1, f"Команд олдсонгүй: {cmd[0]} ({e})"
    try:
        out, _ = proc.communicate(timeout=timeout)
        status = "ok" if proc.returncode == 0 else "fail"
        code = proc.returncode
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
        status, code = ("running" if long_running_ok else "fail"), None
        if not long_running_ok:
            out = (out or b"") + f"\n[JARVIS: {timeout} секундэд дуусаагүй тул зогсоолоо]".encode()
    text = (out or b"").decode("utf-8", errors="replace")
    if len(text) > max_chars:
        text = text[:2000] + "\n...\n" + text[-(max_chars - 2000):]
    return status, code, text


def traceback_files(text, root):
    """Алдааны мэдээнд гарсан төслийн файлууд."""
    root = Path(root).resolve()
    names = set()
    for m in re.finditer(r'File "([^"]+)", line \d+|([\w./\\-]+\.(?:py|js|ts|tsx|jsx)):\d+', text):
        p = m.group(1) or m.group(2)
        try:
            rp = (root / p).resolve() if not os.path.isabs(p) else Path(p).resolve()
            if root in rp.parents:
                names.add(rp.relative_to(root).as_posix())
        except (OSError, ValueError):
            continue
    return names
