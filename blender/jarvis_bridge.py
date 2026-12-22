# JARVIS ↔ Blender холбоос.
# Blender нээлттэй үед JARVIS шинэ цонх нээхгүй, скриптээ "inbox" хавтас руу хийнэ.
# Энэ скрипт тэр хавтсыг 1 секунд тутам шалгаж, шинэ скриптийг одоогийн сцен дээр ажиллуулна.
import os
import time
import traceback

import bpy

INBOX = os.environ.get("JARVIS_INBOX") or os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "JARVIS", "blender_inbox")
os.makedirs(INBOX, exist_ok=True)
HEARTBEAT = os.path.join(INBOX, "heartbeat.txt")


def _run_in_ui_context(code, name):
    """Timer дотроос bpy.ops ажиллахын тулд 3D цонхны context-ийг тохируулна."""
    wm = bpy.context.window_manager
    win = wm.windows[0] if wm and wm.windows else None
    if win is not None and "JARVIS_NEW_SCENE = True" in code:
        # Хэрэглэгчийн одоогийн ажлыг хадгалахын тулд шинэ сцен үүсгэнэ
        win.scene = bpy.data.scenes.new("JARVIS_" + time.strftime("%H%M%S"))
    glb = {"__name__": "__main__"}
    if win is None:
        exec(compile(code, name, "exec"), glb)
        return
    area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), None)
    region = next((r for r in area.regions if r.type == "WINDOW"), None) if area else None
    kwargs = {"window": win, "screen": win.screen, "scene": win.scene}
    if area is not None:
        kwargs.update(area=area, region=region)
    with bpy.context.temp_override(**kwargs):
        exec(compile(code, name, "exec"), glb)


def _jarvis_poll():
    try:
        with open(HEARTBEAT, "w", encoding="utf-8") as f:
            f.write(str(time.time()))
        for name in sorted(os.listdir(INBOX)):
            if not name.endswith(".py"):
                continue
            path = os.path.join(INBOX, name)
            done = path[:-3] + ".done"
            try:
                with open(path, encoding="utf-8") as f:
                    code = f.read()
                os.remove(path)
                _run_in_ui_context(code, name)
                with open(done, "w", encoding="utf-8") as f:
                    f.write("ok")
            except Exception:
                with open(done, "w", encoding="utf-8") as f:
                    f.write(traceback.format_exc())
    except Exception:
        pass
    return 1.0


def register():
    if not bpy.app.timers.is_registered(_jarvis_poll):
        bpy.app.timers.register(_jarvis_poll, first_interval=1.0, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(_jarvis_poll):
        bpy.app.timers.unregister(_jarvis_poll)


if __name__ == "__main__":
    register()
