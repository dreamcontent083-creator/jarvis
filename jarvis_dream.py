"""JARVIS ↔ DREAM AI (хэрэглэгчийн дизайны AI, http://127.0.0.1:8000) холбоос.
DREAM AI-г асаах, өрөөний хүрээ (space model) үүсгэх, ресторан layout гаргах (SVG + DXF), Layout Studio-д хадгалах,
DREAM-ийн өөрийн автомат шалгалтыг ажиллуулж шалгалт бүрийн нэр, үр дүнг хэлэх. DREAM AI-ийн өгөгдөлд зөвхөн
API-гаар хандана; файлыг нь өөрчлөхгүй."""
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "http://127.0.0.1:8000"
DEFAULT_DIR = r"D:\design ai\New folder\undsen file\DREAM_AI_v4.10_BETA\DREAM_AI"

WORDS = ["dream", "дрийм", "дрим", "дреам", "design ai", "дизайн ai", "dizain ai"]
CHECK_WORDS = ["шалга", "shalga", "check", "туршилт", "turshilt", "тест", "test"]
START_WORDS = ["асаа", "asaa", "start", "нээ!", "nee!", "studio", "студио"]
ROOM_WORDS = ["өрөө", "uruu", "oroo", "room", "хүрээ", "huree", "танхим", "tanhim"]
LAYOUT_WORDS = ["layout", "лэйаут", "leiaut", "ресторан", "restoran", "restaurant", "суудал", "suudal", "тавилга",
                "tavilga", "байрлал", "bairlal", "суши", "sushi"]
SAVE_WORDS = ["хадгал", "hadgal", "save"]


class DreamError(Exception):
    pass


def api(path, data=None, timeout=30):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(URL + path, data=body, method="POST" if body is not None else "GET",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode("utf-8")).get("detail")
        except Exception:
            detail = e.reason
        raise DreamError(f"DREAM AI алдаа ({e.code}): {str(detail)[:300]}")
    except (urllib.error.URLError, OSError) as e:
        raise DreamError(f"DREAM AI-тэй холбогдсонгүй: {e}")


def is_up():
    try:
        return "version" in api("/api/version", timeout=3)
    except DreamError:
        return False


def start(dream_dir, wait=90):
    """run_dashboard.bat-ийг шинэ цонхонд асааж, хариу өгтөл хүлээнэ."""
    bat = Path(dream_dir) / "run_dashboard.bat"
    if not bat.exists():
        raise DreamError(f"run_dashboard.bat олдсонгүй: {dream_dir}")
    subprocess.Popen([str(bat)], cwd=str(dream_dir), creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
    end = time.time() + wait
    while time.time() < end:
        time.sleep(2)
        if is_up():
            return True
    return False


def run_check(dream_dir, timeout=900):
    """auto_check.bat → (гарах код, [(ok, нэр, тайлбар)], тайлангийн зам)."""
    d = Path(dream_dir)
    bat = d / "auto_check.bat"
    if not bat.exists():
        raise DreamError(f"auto_check.bat олдсонгүй: {dream_dir}")
    done = subprocess.run([str(bat)], cwd=str(d), capture_output=True, timeout=timeout,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    report = d / "reports" / "latest.md"
    if done.returncode == 2:
        raise DreamError("DREAM AI-ийн .venv олдсонгүй. Эхлээд \"dream asaa\" гэж нэг удаа асаагаарай.")
    if not report.exists():
        raise DreamError(f"Шалгалт дууссан ч тайлан үүссэнгүй (код {done.returncode}).")
    return done.returncode, parse_report(report.read_text(encoding="utf-8", errors="replace")), report


def parse_report(text):
    """auto_check-ийн latest.md → [(ok, нэр, тайлбар)]."""
    out, cur = [], None
    in_code = False
    for ln in text.splitlines():
        m = re.match(r"^- (✅|❌) (.+)$", ln)
        if m:
            cur = [m.group(1) == "✅", m.group(2).strip(), ""]
            out.append(cur)
            in_code = False
            continue
        if cur is None:
            continue
        s = ln.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if s and not cur[2]:
            cur[2] = s[:200]
        elif s and in_code and not cur[0]:
            cur[2] = s[:200]  # алдааны сүүлийн мөр
    return [tuple(x) for x in out]


def describe_checks(results):
    lines = []
    for ok, name, detail in results:
        lines.append(f"{'✅' if ok else '❌'} {name}" + (f" — {detail}" if detail else ""))
    return "\n".join(lines)


# ---------------------------------------------------------------- өрөө, layout
def parse_size(text):
    """'12x8', '12 х 8 метр', '12*8', '12 by 8', '12000x8000 мм' → (урт_м, өргөн_м) эсвэл None."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:x|х|\*|×|by|на)\s*(\d+(?:[.,]\d+)?)\s*(мм|mm|см|cm|м|m)?", text, re.I)
    if not m:
        return None
    a, b = (float(x.replace(",", ".")) for x in m.group(1, 2))
    unit = (m.group(3) or "").lower()
    k = 0.001 if unit in ("мм", "mm") or max(a, b) >= 300 else 0.01 if unit in ("см", "cm") else 1.0
    a, b = a * k, b * k
    if not (1.0 <= a <= 200 and 1.0 <= b <= 200):
        return None
    return a, b


def parse_brief(text):
    t = text.lower()

    def num(words):
        m = re.search(r"(\d+)\s*(?:" + "|".join(words) + r")", t)
        return int(m.group(1)) if m else None
    brief = {}
    v = num(["бар", "bar", "суши", "sushi", "стул", "stul", "stool"])
    if v is not None:
        brief["bar_seats"] = max(0, min(40, v))
    v = num(["booth", "бүүс", "буус", "buus", "цонхны", "tsonhnii", "буйдан", "buidan"])
    if v is not None:
        brief["window_booths"] = max(0, min(20, v))
    v = num(["ширээ", "shiree", "table", "дөрвийн", "4-ийн"])
    if v is not None:
        brief["four_tops"] = max(0, min(20, v))
    return brief


def make_space(length_m, width_m, name="JARVIS өрөө", glazing_front=True):
    edges = [{"length_mm": round(length_m * 1000), "turn_deg": 90, "kind": "glazing" if glazing_front else "wall"},
             {"length_mm": round(width_m * 1000), "turn_deg": 90, "kind": "wall"},
             {"length_mm": round(length_m * 1000), "turn_deg": 90, "kind": "wall"},
             {"length_mm": round(width_m * 1000), "turn_deg": 90, "kind": "wall"}]
    return api("/api/space/manual", {"name": name, "edges": edges, "confirm": True})


def make_layout(space_model, brief):
    return api("/api/layout/generate", {"space_model": space_model, "brief": brief, "include_dxf": True}, timeout=60)


def save_studio(name, space_model, layout, note="JARVIS-ээс үүсгэсэн ноорог"):
    return api("/api/studio/projects", {"name": name[:200], "space_model": space_model, "layout": layout,
                                        "note": note})


def layout_summary(layout):
    seats = layout.get("seats", {})
    lines = [f"Талбай {layout.get('shell_area_m2')} м², нийт {seats.get('total', 0)} суудал "
             f"(бар {seats.get('bar', 0)}, booth {seats.get('booths', 0)}, ширээ {seats.get('tables', 0)})."]
    mark = {"pass": "✅", "warn": "⚠️", "fail": "❌"}
    for c in layout.get("checks", []):
        lines.append(f"{mark.get(c.get('status'), '•')} {c.get('name')}: {c.get('detail')}")
    for w in layout.get("warnings", [])[:3]:
        lines.append("⚠️ " + w)
    return "\n".join(lines)
