"""JARVIS ↔ DREAM AI (хэрэглэгчийн дизайны AI, http://127.0.0.1:8000) холбоос.
DREAM AI-г асаах, өрөөний хүрээ (space model) үүсгэх, ресторан layout гаргах (SVG + DXF), Layout Studio-д хадгалах,
DREAM-ийн өөрийн автомат шалгалтыг ажиллуулж шалгалт бүрийн нэр, үр дүнг хэлэх. DREAM AI-ийн өгөгдөлд зөвхөн
API-гаар хандана; файлыг нь өөрчлөхгүй."""
import io
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
import uuid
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
STUDIO_WORDS = ["studio", "студио", "студи"]
PLAN_WORDS = ["план", "plan", "байшин", "baishin", "оффис", "офис", "offis", "ofis", "offic", "ofic", "орон сууц", "oron suuts"]


class DreamError(Exception):
    pass


def api(path, data=None, timeout=30, form=None):
    """data: JSON бие. form: multipart талбарууд {нэр: утга эсвэл (файлын нэр, bytes, төрөл)}."""
    ctype = "application/json"
    body = json.dumps(data).encode() if data is not None else None
    if form is not None:
        mark = uuid.uuid4().hex
        ctype = f"multipart/form-data; boundary={mark}"
        out = []
        for key, v in form.items():
            head = f'--{mark}\r\nContent-Disposition: form-data; name="{key}"'
            if isinstance(v, tuple):
                out += [f'{head}; filename="{v[0]}"\r\nContent-Type: {v[2]}\r\n\r\n'.encode(), v[1], b"\r\n"]
            else:
                out.append(f"{head}\r\n\r\n{v}\r\n".encode())
        body = b"".join(out) + f"--{mark}--\r\n".encode()
    req = urllib.request.Request(URL + path, data=body, method="POST" if body is not None else "GET",
                                 headers={"Content-Type": ctype})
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


# ---------------------------------------------------------------- JARVIS план → Layout Studio
MAX_FLOORS = 8  # Studio-ийн хязгаар
ROOM_KINDS = [  # DREAM-ийн өрөөний төрөл: нэрэнд орсон үг (дээрээс доош, эхэнд таарсан нь)
    ("bath", ["угаалг", "ариун цэвр", "ванн", "00 ", "wc", "шүршүүр"]),
    ("kitchen", ["гал тогоо"]),
    ("dining", ["хоол"]),
    ("bedroom", ["унтлаг", "хүүхд", "мастер"]),
    ("hall", ["коридор", "корридор", "үүдн", "хонгил", "тамбур", "холл", "лобби", "шат", "ресепшн"]),
    ("living", ["зочн", "амралт"]),
    ("office", ["ажл", "оффис", "хурл", "захир", "кабинет"]),
    ("storage", ["агуулах", "хадгал", "сервер", "хувцас", "техник", "гараж"]),
]


def room_kind(name):
    n = f"{name} ".lower()
    for kind, words in ROOM_KINDS:
        if any(w in n for w in words):
            return kind
    return "other"


def is_plan_request(has):
    """JARVIS-ийн планыг Studio-д нээх хүсэлт мөн эсэх. has(үгс) → bool."""
    if not has(PLAN_WORDS) or has(LAYOUT_WORDS[:7] + ["суши", "sushi"]) or has(CHECK_WORDS):
        return False
    return has(WORDS) or (has(STUDIO_WORDS) and not has(["visual", "android", "вижуал"]))


def _floor(plan, level, name, wall):
    """Нэг давхрын (space_model, layout). Studio-ийн хүрээ нь гадна ханын ДОТОР тал тул координатыг ханаар шилжүүлнэ."""
    from jarvis_plan import interior_walls
    W, H = plan["w"], plan["d"]
    iw, ih = round(W - 2 * wall, 3), round(H - 2 * wall, 3)
    fx = lambda v: round(min(max(v - wall, 0.0), iw), 3)
    fy = lambda v: round(min(max(v - wall, 0.0), ih), 3)
    space = make_space(iw, ih, name=name[:120], glazing_front=False)["space_model"]

    # тал бүрийн ирмэг: (тэнхлэг, утга) дээр бүтнээрээ хэвтэх ирмэгийг олно
    edges = {}
    for side, (ax, val) in {"front": (1, 0), "back": (1, ih), "left": (0, 0), "right": (0, iw)}.items():
        for e in space["edges"]:
            if abs(e["start"][ax] - val) < 0.002 and abs(e["end"][ax] - val) < 0.002:
                edges[side] = e
    openings, count = [], {"door": 0, "window": 0}
    for o in level["openings"]:
        o = dict(o, type="door") if o["type"] == "garage" else o      # Studio гаражийн хаалгыг ялгадаггүй
        e = edges[o["side"]]
        ax = 0 if o["side"] in ("front", "back") else 1
        f = fx if ax == 0 else fy
        a, b = f(o["pos"]), f(o["pos"] + o["width"])
        if b - a < 0.3:
            continue
        s, t = e["start"][ax], e["end"][ax]
        count[o["type"]] += 1
        openings.append({"id": ("D" if o["type"] == "door" else "W") + str(count[o["type"]]), "kind": o["type"],
                         "edge_index": e["index"], "offset_m": round(a - s if t > s else s - b, 3),
                         "width_m": round(b - a, 3)})

    walls, gaps = interior_walls(level, W, H)
    parts = []
    for o, c, a, b in walls:
        f, g = (fx, fy) if o == "h" else (fy, fx)
        doors = sorted((x[2], x[3]) for x in gaps
                       if x[0] == o and abs(x[1] - c) < 0.03 and x[2] >= a - 0.01 and x[3] <= b + 0.01)
        # Studio-ийн нэг таславчид нэг л хаалга багтдаг тул хоёр хаалганы дундуур хуваана
        cuts = [a] + [(doors[i][1] + doors[i + 1][0]) / 2 for i in range(len(doors) - 1)] + [b]
        for i in range(len(cuts) - 1):
            p, q = f(cuts[i]), f(cuts[i + 1])
            if q - p < 0.5:  # Studio 0.5 м-ээс богино таславч авдаггүй
                continue
            at = (lambda v: [v, g(c)]) if o == "h" else (lambda v: [g(c), v])
            part = {"id": f"P{len(parts) + 1}", "start": at(p), "end": at(q), "thickness_m": 0.12, "source": "generated"}
            if doors:
                part.update(door_offset_m=round(max(f(doors[i][0]) - p, 0), 3),
                            door_width_m=round(doors[i][1] - doors[i][0], 3))
            parts.append(part)

    rooms = []
    for i, r in enumerate(level["rooms"], 1):
        x0, y0, x1, y1 = fx(r["x"]), fy(r["y"]), fx(r["x"] + r["w"]), fy(r["y"] + r["d"])
        if x1 - x0 > 0.05 and y1 - y0 > 0.05:
            rooms.append({"id": f"R{i}", "name": r["name"], "kind": room_kind(r["name"]),
                          "polygon": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]],
                          "area_m2": round((x1 - x0) * (y1 - y0), 2)})
    layout = {"brief": {"bar_seats": 0, "window_booths": 0, "four_tops": 0}, "openings": openings,
              "partitions": parts, "rooms": rooms, "shell_area_m2": space["area_m2"], "shell_confirmed": True,
              "scene": {"wall_height_m": round(min(max(plan["storey"] - 0.25, 2.0), 8.0), 2)},
              "items": [], "seats": {"bar": 0, "booths": 0, "tables": 0, "total": 0}, "checks": [],
              "assumptions": ["JARVIS-ийн планаас автоматаар оруулсан. Тавилга ороогүй."]}
    # шалгалтыг DREAM өөрөө тооцоолно
    layout = api("/api/layout/recheck", {"space_model": space, "layout": layout}, timeout=60)["layout"]
    return space, layout


def send_plan(plan, name, wall=None):
    """JARVIS-ийн планыг Layout Studio-д ШИНЭ төсөл болгож хадгална (хуучин төсөлд хүрэхгүй).
    → {id, floors, skipped, rooms, problems}"""
    wall = plan.get("wall", 0.25) if wall is None else wall
    levels = plan["levels"]
    floors = [(f"{i} давхар",) + _floor(plan, lv, f"{name} {i} давхар", wall)
              for i, lv in enumerate(levels[:MAX_FLOORS], 1)]
    r = api("/api/studio/projects", {
        "name": name[:200], "space_model": floors[0][1], "layout": floors[0][2],
        "floors": [{"name": n, "space_model": s, "layout": la} for n, s, la in floors[1:]],
        "note": "JARVIS-ийн планаас үүсгэсэн ноорог"}, timeout=60)
    problems = [(f"{n}: " if len(floors) > 1 else "") + f"{c['name']}: {c['detail']}"
                for i, (n, _, la) in enumerate(floors) for c in la["checks"]
                # дээд давхарт гаднаас орох хаалга байхгүй нь хэвийн
                if c["status"] != "pass" and not (i and c["name"] == "Орох хаалга")]
    return {"id": r.get("id"), "floors": len(floors), "skipped": len(levels) - len(floors),
            "rooms": sum(len(la["rooms"]) for _, _, la in floors), "problems": problems}


# ---------------------------------------------------------------- PDF план → Layout Studio
PDF_WORDS = ["pdf", "пдф"]
PDF_VERBS = ["унш", "unsh", "оруул", "oruul", "нээ", "nee!", "neeg", "neej", "хөрвүүл", "hurvuul", "import", "импорт", "таниул",
             "taniul"]
PDF_NOT = ["гарга", "garga", "хадгал", "hadgal", "тайлбар", "tailbar", "хураангуй", "huraangui", "юу бичсэн", "yu bichsen",
           "хэвл", "hevl"]
SCALES = (10, 20, 25, 30, 40, 50, 60, 75, 80, 100, 125, 150, 200, 250, 300, 400, 500)
PLAN_TITLES = ("план", "байгуулалт", "floor plan", "layout plan")
NOT_PLAN_TITLES = ("нүүр тал", "огтлол", "дэлгээс", "elevation", "section", "ceiling plan", "таазны", "жагсаалт")
MAX_TRY = 6  # автоматаар сонгохдоо оролдох хуудасны тоо
MAX_SCAN = 120


def is_pdf_plan_request(has, named_file=False):
    """PDF планыг геометрээр нь Studio-д оруулах хүсэлт мөн эсэх. named_file: файлын нэр хэлсэн (энгийн уншуулалт байж болно)."""
    if not has(PDF_WORDS) or has(PDF_NOT):
        return False
    if has(WORDS + STUDIO_WORDS):
        return has(PDF_VERBS + PLAN_WORDS[:2])
    return has(PLAN_WORDS[:2]) and has(PDF_VERBS) and not named_file


def parse_page(text):
    m = re.search(r"(\d{1,3})\s*-?\s*(?:р|r|dugaar|дугаар|dahi|дахь)?\s*(?:хуудас|huudas|huudsiig|хуудсыг|page)", text, re.I) or \
        re.search(r"(?:хуудас|huudas|page)\s*(\d{1,3})", text, re.I)
    return int(m.group(1)) if m else None


def parse_scale(text):
    """'1:50', 'A3 : 1/50', 'M1:100' → 50. Стандарт бус тоо (1:1, 1/3 гэх мэт) тоохгүй. Хэд хэд бол хамгийн олон давтагдсан нь."""
    found = [int(x) for x in re.findall(r"(?<![\d.,])1\s*[:/]\s*(\d{2,3})(?!\d)", text)]
    found = [x for x in found if x in SCALES]
    return max(found, key=found.count) if found else None


def _page_score(text):
    t = text.lower()
    score = 100 * any(k in t for k in PLAN_TITLES) - 150 * any(k in t for k in NOT_PLAN_TITLES)
    return score + min(len(re.findall(r"(?<!\d)\d{1,2}[ ,]?\d{3}(?!\d)", text)), 90)  # хэмжээсийн тоо олон бол план байх магадлалтай


def doubtful(space, rooms):
    """Зөвхөн хүрээ гарсан, тэр нь найдваргүй эсэх: зурагт бичсэн талбайтай таарахгүй, эсвэл олон ирмэг таамаг (фасад, огтлол байж болно)."""
    if rooms > 1:
        return False
    said = space.get("declared_area_m2")
    if said:
        return abs(space["area_m2"] - said) / said > 0.1
    total = sum(e["length_m"] for e in space["edges"]) or 1
    return sum(e["length_m"] for e in space["edges"] if e["kind"] == "inferred_closure") / total > 0.35


def import_pdf(path, page=None, scale=None, progress=None):
    """Вектор PDF-ийн нэг хуудсыг DREAM-ээр (энэ компьютер дээр, AI-гүй) уншуулна.
    → {page, pages, scale, space, layout, report}. Зөвхөн тэр хуудсыг таслаж илгээдэг тул том файл ч болно."""
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        raise DreamError("PDF уншихад pypdf сан хэрэгтэй (run_jarvis.bat автоматаар суулгана).")
    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted and not reader.decrypt(""):
            raise DreamError("PDF нууц үгээр хамгаалагдсан байна.")
        count = len(reader.pages)
    except DreamError:
        raise
    except Exception as e:
        raise DreamError(f"PDF нээж чадсангүй: {e}")
    if page is not None and not 1 <= page <= count:
        raise DreamError(f"Энэ PDF {count} хуудастай, {page}-р хуудас алга.")

    def text_of(n):
        try:
            return reader.pages[n - 1].extract_text() or ""
        except Exception:
            return ""
    if page or count == 1:
        order = [page or 1]
    else:
        scores = {n: _page_score(text_of(n)) for n in range(1, min(count, MAX_SCAN) + 1)}
        order = sorted(scores, key=lambda n: (-scores[n], n))[:MAX_TRY]
    best, errors, need_scale = None, [], []
    for n in order:
        if progress:
            progress(n, count)
        sc = scale or parse_scale(text_of(n))
        w = PdfWriter()
        w.add_page(reader.pages[n - 1])
        buf = io.BytesIO()
        w.write(buf)
        form = {"file": ("plan.pdf", buf.getvalue(), "application/pdf"), "page": 1, "name": Path(path).stem[:100]}
        if sc:
            form["scale_denominator"] = sc
        try:
            r = api("/api/plan/import-pdf", form=form, timeout=180)
        except DreamError as e:
            if "холбогдсонгүй" in str(e):
                raise
            (need_scale if "Масштаб" in str(e) and not sc else errors).append((n, str(e)))
            continue
        rep, sm = r["report"], r["space_model"]
        if sm["area_m2"] < 4:
            errors.append((n, "өрөөний хүрээ танигдсангүй"))
            continue
        if page is None and count > 1 and doubtful(sm, len(rep["rooms"])):
            errors.append((n, "хүрээ нь тодорхойгүй"))
            continue
        # масштабыг DREAM зургаас өөрөө олсон бол түүнийг, үгүй бол илгээснийг
        got = {"page": n, "pages": count, "scale": sc or parse_scale(str(sm.get("metadata", {}).get("scale", ""))),
               "space": sm, "layout": r["layout"], "report": rep}
        rank = (len(rep["rooms"]), rep["doors_found"] + rep["windows_found"])
        if best is None or rank > best[0]:
            best = (rank, got)
        if rank[0] >= 3:  # өрөөнүүд нь бүрэн танигдсан
            break
    if best:
        return best[1]
    if need_scale:
        n = need_scale[0][0]
        raise DreamError(f"{n}-р хуудсанд масштаб бичээгүй байна. Зураг дээрх масштабыг мэддэг бол хамт хэлээрэй, "
                         f"жишээ нь 1:50 бол \"pdf plan unsh {n}-r huudas 1:50\". Буруу масштаб бүх хэмжээг буруу болгоно.")
    raise DreamError(f"{', '.join(str(n) for n, _ in errors)}-р хуудаснаас план таньсангүй ({errors[0][1]}). Скан зураг, эсвэл "
                     "хана нь шугамаар биш зурагдсан байж магадгүй. Өөр хуудас бол \"pdf plan unsh 4-r huudas\" гэж хэлээрэй.")


def pdf_summary(r, pid):
    rep, sm = r["report"], r["space"]
    lines = [f"{r['page']}/{r['pages']}-р хуудсыг уншлаа, масштаб 1:{r['scale']}, дотор талбай {sm['area_m2']:.1f} м²."]
    if len(rep["rooms"]) > 1:
        lines.append(f"{len(rep['rooms'])} өрөө, {rep['doors_found']} хаалга, {rep['windows_found']} цонх: " +
                     ", ".join(f"{x['name']} {x['area_m2']:g} м²" for x in rep["rooms"][:12]) + ".")
    else:
        lines.append("Зөвхөн гадна хүрээг таньсан. Дотор хана, хаалга, цонхыг Studio-д гараар нэмнэ.")
    lines.append(f"Энэ нь НООРОГ. Studio-д #{pid}-г нээгээд нэг хананы уртыг зурагтай тулгаж, \"Масштабыг шалгаж баталгаажуулав\"-ыг "
                 "тэмдэглээд \"Shell-ийг батлах\" дарна.")
    said = sm.get("declared_area_m2")
    if said and len(rep["rooms"]) <= 1:
        lines.append(f"Зурагт бичсэн талбай {said:g} м², зөрүү {abs(sm['area_m2'] - said) / said * 100:.1f}%.")
    if doubtful(sm, len(rep["rooms"])):
        lines.append("❗ Энэ хүрээ НАЙДВАРГҮЙ: олон ирмэг таамаг, эсвэл талбай нь таарахгүй байна. Өөр хуудас, эсвэл зөв масштабаар оролдоорой.")
    guessed = sum(1 for e in sm["edges"] if e["kind"] == "inferred_closure")
    if guessed:
        lines.append(f"⚠️ {guessed} ирмэг зурагт тодорхойгүй тул таамгаар хаасан (Studio-д улаан тасархай).")
    lines += ["⚠️ " + n for n in rep["notes"][:4]] if len(rep["rooms"]) > 1 else []
    return lines
