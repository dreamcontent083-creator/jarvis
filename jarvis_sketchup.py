"""JARVIS → SketchUp: байшин болон энгийн 3D загварыг Ruby API-аар зурна.

Ажиллах зарчим (Blender bridge-тэй адил):
- SketchUp-ын Plugins хавтсанд jarvis_bridge.rb суулгана. SketchUp асахдаа үүнийг ачаалж,
  data/sketchup_bridge/inbox доторх .rb скриптийг секунд тутам шалгаж ажиллуулна.
- Скрипт бүр нэг undo үйлдэл (Ctrl+Z-ээр бүхэлд нь буцаана), шинэ group дотор, байгаа загварын
  хажууд зурна. Хэрэглэгчийн загварын юуг ч устгахгүй, хадгалахгүй, шинэ файл нээхгүй.
"""
import glob
import json
import os
import re
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
HELPERS = HERE / "sketchup" / "jarvis_su_helpers.rb"
BRIDGE_TEMPLATE = HERE / "sketchup" / "jarvis_su_bridge.rb"

SU_PROMPT = """You write a Ruby script for SketchUp (Ruby 2.7, SketchUp 2017-2024 API) that JARVIS runs inside the
user's open SketchUp. ALL sizes are in METERS. Available variables: `model` (Sketchup.active_model) and `ents`
(the entities of a new empty group made for this drawing). Use ONLY these helpers (module JarvisSU):
  JarvisSU.mat(model, "name", [r,g,b], alpha=nil)                → material
  JarvisSU.box(ents, x,y,z, w,d,h, material=nil, name=nil)        → box group, corner (x,y,z), size w(X) d(Y) h(Z)
  JarvisSU.cylinder(ents, cx,cy,z, r,h, material=nil, segments=24)
  JarvisSU.disk(ents, cx,cy,z, r, material=nil)
  JarvisSU.gable_roof(ents, x,y,z, w,d, ridge_h, material=nil, overhang=0.4, :x or :y, gable_wall_material=nil)  → two-slope roof + gable walls
  JarvisSU.hip_roof(ents, x,y,z, w,d, ridge_h, material=nil, overhang=0.4)
  JarvisSU.flat_roof(ents, x,y,z, w,d, material=nil, parapet=0.6)
  JarvisSU.opening(ents, :front/:back/:left/:right, wall_x,wall_y,wall_w,wall_d, pos_along_wall, z, width, height, glass_mat, frame_mat)
        → window or door on the OUTSIDE face of the building footprint (wall_x, wall_y, wall_w, wall_d)
  JarvisSU.label(ents, "text", x,y,z)
Plain Ruby (loops, arithmetic, arrays) is fine. Build a believable model: walls 0.25 m thick, storey height about 3 m,
windows about 1.2 x 1.4 m at sill 0.9 m, door 1.0 x 2.1 m, sensible colours.
FORBIDDEN: erase/delete anything, Sketchup.file_new, save, File/Dir/IO, system, backticks, eval, require, load, UI,
Kernel, Process, network. Do not change the camera. Output ONLY the code in one ```ruby block, at most ~200 lines."""

BLOCKED = re.compile(r"(\berase|\bclear!|file_new|\bsave\b|save_as|send_action|\bFile\b|\bDir\b|\bIO\b|\bsystem\b|"
                     r"`|%x|\beval\b|instance_eval|class_eval|module_eval|\brequire\b|\bload\b|\bKernel\b|\bopen\(|"
                     r"Net::|\bURI\b|ObjectSpace|\bProcess\b|\bexit\b|\babort\b|\bUI\b|\bENV\b|\bspawn\b|\bsyscall\b|"
                     r"Sketchup\.(?!active_model|Color)|\.delete|instance_variable_set|define_method|\bsend\(|__send__)")


def find_sketchup():
    """SketchUp.exe-ийн замыг шинээс нь хайна (2025 ... 2017)."""
    roots = [os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")]
    found = []
    for root in roots:
        found += glob.glob(os.path.join(root, "SketchUp", "SketchUp 20*", "SketchUp.exe"))
    found.sort(key=lambda p: re.findall(r"20\d\d", p)[-1] if re.findall(r"20\d\d", p) else "0", reverse=True)
    return found[0] if found else None


def version_of(exe):
    m = re.findall(r"20\d\d", exe or "")
    return m[-1] if m else None


def plugins_dir(version):
    appdata = os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))
    return Path(appdata) / "SketchUp" / f"SketchUp {version}" / "SketchUp" / "Plugins"


def install_bridge(bridge_dir, version):
    """Bridge-ийг Plugins хавтсанд суулгана. Шинээр суусан бол True (SketchUp-ыг дахин асаах хэрэгтэй)."""
    bridge_dir = Path(bridge_dir)
    (bridge_dir / "inbox").mkdir(parents=True, exist_ok=True)
    (bridge_dir / "outbox").mkdir(parents=True, exist_ok=True)
    code = BRIDGE_TEMPLATE.read_text(encoding="utf-8").replace("__BRIDGE_DIR__", bridge_dir.as_posix())
    target = plugins_dir(version) / "jarvis_bridge.rb"
    target.parent.mkdir(parents=True, exist_ok=True)
    old = target.read_text(encoding="utf-8") if target.exists() else None
    if old != code:
        target.write_text(code, encoding="utf-8")
    return old is None


def bridge_alive(bridge_dir, max_age=6):
    hb = Path(bridge_dir) / "heartbeat.txt"
    try:
        return time.time() - int(hb.read_text().strip() or 0) < max_age
    except (OSError, ValueError):
        return False


def check_code(code):
    bad = BLOCKED.search(code)
    return f"Хориотой код: {bad.group(0)}" if bad else None


def assemble(body, title, job=None, first=True):
    """Скриптийг undo-д нэг үйлдэл болгож боож өгнө. job өгвөл олон үе шаттай нэг group дотор зурна."""
    helpers = HELPERS.as_posix()
    safe_title = re.sub(r"[^\w\s\-.]", "", title.replace("×", "x"), flags=re.U)[:48] or "JARVIS"
    job = re.sub(r"[^\w]", "", job or "") or None
    if job and not first:
        head = (f"  __jg = JarvisSU.find_job(model, '{job}')\n"
                "  raise 'JARVIS-ийн өмнөх шатны group олдсонгүй (устгасан эсвэл Ctrl+Z хийсэн байж магадгүй)' if __jg.nil?\n"
                "  JarvisSU.set_offset(__jg.get_attribute('jarvis', 'ox').to_f)\n")
    else:
        head = ("  JarvisSU.prepare(model)\n"
                f"  __jg = JarvisSU.new_group(model, 'JARVIS {safe_title}')\n")
        if job:
            head += (f"  __jg.set_attribute('jarvis', 'id', '{job}')\n"
                     "  __jg.set_attribute('jarvis', 'ox', JarvisSU.offset)\n")
    return (f"load '{helpers}'\n"
            "model = Sketchup.active_model\n"
            f"model.start_operation('JARVIS: {safe_title}', true)\n"
            "begin\n"
            + head +
            "  ents = __jg.entities\n"
            "# ==== body ====\n"
            f"{body}\n"
            "# ==== end ====\n"
            "  model.commit_operation\n"
            + (("  JarvisSU.look(model, __jg)\n" if first else "  model.active_view.zoom(__jg)\n") if job else "  model.active_view.zoom_extents\n") +
            "rescue Exception => e\n"
            "  model.abort_operation\n"
            "  raise e\n"
            "end\n")


def send(bridge_dir, script, timeout=60):
    """Скриптийг inbox-д тавьж, үр дүнг хүлээнэ: {'ok': bool, 'error': str} эсвэл None (хугацаа хэтэрсэн)."""
    bridge_dir = Path(bridge_dir)
    name = time.strftime("job_%Y%m%d_%H%M%S_") + str(int(time.time() * 1000) % 1000)
    tmp = bridge_dir / "inbox" / (name + ".tmp")
    tmp.write_text(script, encoding="utf-8")
    tmp.rename(bridge_dir / "inbox" / (name + ".rb"))
    out = bridge_dir / "outbox" / (name + ".json")
    end = time.time() + timeout
    while time.time() < end:
        if out.exists():
            try:
                result = json.loads(out.read_text(encoding="utf-8"))
                out.unlink()
                return result
            except (OSError, json.JSONDecodeError):
                pass
        time.sleep(0.5)
    return None


# ---------- AI-гүй байшин бүтээгч ----------
def parse_house(text):
    """'2 davhar 10x8 metr naluu deevertei baishin' → параметрүүд."""
    t = text.lower()
    p = {"floors": 1, "w": 10.0, "d": 8.0, "roof": "gable", "storey": 3.0}
    m = re.search(r"(\d+)\s*(?:-?н\s*)?(?:давхар|davhar|dawhar|floor|storey|story)", t)
    if m:
        p["floors"] = max(1, min(int(m.group(1)), 30))
    words = {"нэг": 1, "neg": 1, "хоёр": 2, "hoyor": 2, "hoer": 2, "гурван": 3, "gurvan": 3, "дөрвөн": 4, "durvun": 4}
    for w, n in words.items():
        if re.search(rf"\b{w}\s*(?:давхар|davhar)", t):
            p["floors"] = n
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:m|м|metr|метр)?\s*[xх×*]\s*(\d+(?:[.,]\d+)?)", t)
    if m:
        p["w"] = max(3.0, min(float(m.group(1).replace(",", ".")), 200.0))
        p["d"] = max(3.0, min(float(m.group(2).replace(",", ".")), 200.0))
    if re.search(r"хавтгай|havtgai|havtgai|flat", t):
        p["roof"] = "flat"
    elif re.search(r"майхан|maihan|дөрвөн тал|durvun tal|hip", t):
        p["roof"] = "hip"
    return p


def house_body(p):
    """Байшин зурах Ruby код (JarvisSU helpers ашиглана)."""
    n, w, d, sh = p["floors"], p["w"], p["d"], p["storey"]
    lines = [
        "wall = JarvisSU.mat(model, 'JARVIS хана', [236, 226, 208])",
        "slab = JarvisSU.mat(model, 'JARVIS шал', [170, 170, 170])",
        "roofm = JarvisSU.mat(model, 'JARVIS дээвэр', [150, 60, 45])",
        "glass = JarvisSU.mat(model, 'JARVIS шил', [120, 180, 220], 0.55)",
        "frame = JarvisSU.mat(model, 'JARVIS хүрээ', [250, 250, 250])",
        "doorm = JarvisSU.mat(model, 'JARVIS хаалга', [110, 70, 40])",
        f"w, d, sh, t = {w}, {d}, {sh}, 0.25",
        f"floors = {n}",
        "JarvisSU.box(ents, -0.3, -0.3, 0, w + 0.6, d + 0.6, 0.3, slab, 'Суурь')",
        "floors.times do |i|",
        "  z = 0.3 + i * sh",
        "  fl = ents.add_group",
        "  fl.name = \"#{i + 1}-р давхар\"",
        "  e = fl.entities",
        "  JarvisSU.box(e, 0, 0, z, w, t, sh, wall)",
        "  JarvisSU.box(e, 0, d - t, z, w, t, sh, wall)",
        "  JarvisSU.box(e, 0, t, z, t, d - 2 * t, sh, wall)",
        "  JarvisSU.box(e, w - t, t, z, t, d - 2 * t, sh, wall)",
        "  JarvisSU.box(e, t, t, z + sh - 0.2, w - 2 * t, d - 2 * t, 0.2, slab)",
        "  count = [(w / 3.0).floor, 1].max",
        "  count.times do |k|",
        "    pos = (k + 0.5) * w / count - 0.6",
        "    next if i == 0 && (pos - (w / 2.0 - 0.5)).abs < 1.3",
        "    JarvisSU.opening(e, :front, 0, 0, w, d, pos, z + 0.9, 1.2, 1.4, glass, frame)",
        "    JarvisSU.opening(e, :back, 0, 0, w, d, pos, z + 0.9, 1.2, 1.4, glass, frame)",
        "  end",
        "  sc = [(d / 4.0).floor, 1].max",
        "  sc.times do |k|",
        "    pos = (k + 0.5) * d / sc - 0.6",
        "    JarvisSU.opening(e, :left, 0, 0, w, d, pos, z + 0.9, 1.2, 1.4, glass, frame)",
        "    JarvisSU.opening(e, :right, 0, 0, w, d, pos, z + 0.9, 1.2, 1.4, glass, frame)",
        "  end",
        "end",
        "JarvisSU.opening(ents, :front, 0, 0, w, d, w / 2.0 - 0.5, 0.3, 1.0, 2.1, doorm, frame)",
        "top = 0.3 + floors * sh",
    ]
    if p["roof"] == "flat":
        lines.append("JarvisSU.flat_roof(ents, 0, 0, top, w, d, slab)")
    elif p["roof"] == "hip":
        lines.append("JarvisSU.hip_roof(ents, 0, 0, top, w, d, [d * 0.3, 3.5].min, roofm)")
    else:
        lines.append("JarvisSU.gable_roof(ents, 0, 0, top, w, d, [[w, d].min * 0.35, 4.0].min, roofm, 0.5, w >= d ? :x : :y, wall)")
    return "\n".join(lines)


def describe_house(p):
    roof = {"gable": "хоёр талдаа налуу", "hip": "дөрвөн талдаа налуу", "flat": "хавтгай"}[p["roof"]]
    return f"{p['floors']} давхар, {p['w']:g}×{p['d']:g} метр, {roof} дээвэртэй байшин"
