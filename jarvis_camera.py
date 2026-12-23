"""Вэбкамераар нэг зураг аваад ЗӨВХӨН ЭНЭ КОМПЬЮТЕР ДЭЭР (Ollama + жижиг зураг ойлгодог загвар) тайлбарлана.
Зураг интернэт рүү гарахгүй, дискэнд хадгалагдахгүй."""
import base64
import json
import urllib.error
import urllib.request

OLLAMA = "http://127.0.0.1:11434"
MODEL = "qwen3.5:4b"          # ~4 ГБ, зураг ойлгодог; RTX 2060 (6 ГБ)-д багтана
FALLBACK_MODELS = ["qwen3.5:4b", "gemma3:4b", "qwen2.5vl:3b"]

WORDS_CAM = ["камер", "kamer", "camer", "camera", "вэбкам", "webcam", "vebkam"]
WORDS_LOOK = ["хар!", "har!", "хараад", "haraad", "харж", "harj", "хараач", "haraach", "харна", "harna", "үз!", "uz!",
              "юу", "yu!", "ymar", "ямар", "тайлбарла", "tailbarla", "look", "see", "таа", "taa!", "taaj", "хэл!", "hel!"]

PROMPT = ("You see ONE photo from the user's webcam. Answer the user's question about it. If there is no question, "
          "briefly describe what you see (people, what they hold or do, objects, the room). Be honest: if something is "
          "unclear, say so; never guess a person's identity, age, ethnicity or health. Answer in {lang}, 2-5 short "
          "sentences.")


def _req(path, data=None, timeout=10):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(OLLAMA + path, data=body, headers={"Content-Type": "application/json"},
                                 method="POST" if body else "GET")
    return urllib.request.urlopen(req, timeout=timeout)


def ollama_running():
    try:
        with _req("/api/tags", timeout=3) as r:
            return [m.get("name", "") for m in json.loads(r.read().decode()).get("models", [])]
    except Exception:
        return None


def pick_model(installed):
    for m in FALLBACK_MODELS:
        if any(x == m or x.startswith(m + "-") or x == m + ":latest" for x in installed):
            return m
    return None


def pull(model, progress=None):
    """Загварыг татна (нэг удаа, ~4 ГБ). progress(percent)."""
    with _req("/api/pull", {"model": model, "stream": True}, timeout=3600) as r:
        last = -1
        for line in r:
            try:
                d = json.loads(line.decode())
            except ValueError:
                continue
            if d.get("error"):
                raise RuntimeError(d["error"])
            if d.get("total") and d.get("completed") is not None and progress:
                pct = int(d["completed"] * 100 / d["total"])
                if pct != last and pct % 5 == 0:
                    last = pct
                    progress(pct)
            if d.get("status") == "success":
                return True
    return False


def capture(index=0, width=1280):
    """Камераас нэг зураг (JPEG bytes). Камерыг шууд хаана."""
    import cv2
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW) if hasattr(cv2, "CAP_DSHOW") else cv2.VideoCapture(index)
    try:
        if not cap.isOpened():
            return None
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        frame = None
        for _ in range(12):  # эхний кадрууд харанхуй байдаг тул гэрэл тохируулахыг хүлээнэ
            ok, f = cap.read()
            if ok:
                frame = f
        if frame is None:
            return None
        ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        return buf.tobytes() if ok else None
    finally:
        cap.release()


def describe(jpeg, question, model, lang="Mongolian (Cyrillic script)", timeout=180):
    msg = {"role": "user", "content": (question or "Юу харагдаж байна?"),
           "images": [base64.b64encode(jpeg).decode()]}
    data = {"model": model, "stream": False, "think": False, "keep_alive": "5m",
            "options": {"temperature": 0.2, "num_ctx": 4096},
            "messages": [{"role": "system", "content": PROMPT.format(lang=lang)}, msg]}
    try:
        with _req("/api/chat", data, timeout=timeout) as r:
            out = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        if e.code == 400:  # хуучин Ollama "think"-ийг мэдэхгүй
            data.pop("think", None)
            with _req("/api/chat", data, timeout=timeout) as r:
                out = json.loads(r.read().decode())
        else:
            raise
    return (out.get("message") or {}).get("content", "").strip()
