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
STUDIO_WORDS = ["studio", "студио", "студи"]
PLAN_WORDS = ["план", "plan", "байшин", "baishin", "оффис", "offis", "ofis", "office", "орон сууц", "oron suuts"]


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
