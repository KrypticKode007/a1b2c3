import base64
import json
import pathlib
import shutil
import subprocess
import urllib.request
from typing import Any, Dict


def capture_android_frame(
    out_path: str = "/data/data/com.termux/files/usr/tmp/auren_cam.jpg",
    camera_id: int = 0,
) -> Dict[str, Any]:
    """Captures a camera frame via Termux:API (`termux-camera-photo`) if available."""
    if shutil.which("termux-camera-photo") is None:
        return {"ok": False, "reason": "termux-camera-photo_unavailable", "image_b64": ""}

    target = pathlib.Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.unlink()

    try:
        subprocess.run(
            ["termux-camera-photo", "-c", str(camera_id), str(target)],
            capture_output=True,
            text=True,
            timeout=5.0,
            check=False,
        )
        if target.exists() and target.stat().st_size > 0:
            b64 = base64.b64encode(target.read_bytes()).decode("ascii")
            return {"ok": True, "path": str(target), "bytes": target.stat().st_size, "image_b64": b64}
    except Exception:
        pass
    return {"ok": False, "reason": "capture_failed", "image_b64": ""}


def describe_image_with_ollama(
    image_b64: str,
    prompt: str = "Describe what you see in 1 short sentence.",
    model: str = "moondream",
    url: str = "http://localhost:11434/api/generate",
) -> str:
    """Sends a base64 frame to a local multimodal Ollama model, falling back cleanly."""
    if not image_b64:
        return "Camera sensor offline or permission pending in Termux:API."

    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "images": [image_b64],
        "stream": False,
        "options": {"num_predict": 60},
    }).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            text = str(data.get("response", "")).strip()
            if text:
                return text
    except Exception:
        pass
    return f"Frame captured ({len(image_b64)} b64 chars); install `ollama pull moondream` for live scene captions."


def run_vision_scan(prompt: str = "Describe what you see in 1 short sentence.") -> Dict[str, Any]:
    frame = capture_android_frame()
    caption = describe_image_with_ollama(frame.get("image_b64", ""), prompt=prompt)
    return {"camera_ok": bool(frame.get("ok")), "bytes": frame.get("bytes", 0), "caption": caption}
