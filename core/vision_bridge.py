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


# --- AUREN v6.0.0 LIVE CAMERAX + MOONDREAM + TTS CORTEX ---
import asyncio as _v6_asyncio
import json as _v6_json
import urllib.request as _v6_urllib


class LiveVisionCortex:
    def __init__(
        self,
        runtime=None,
        ollama_url: str = "http://127.0.0",
        vision_model: str = "moondream",
    ):
        self.runtime = runtime
        self.ollama_url = ollama_url
        self.vision_model = vision_model

    def _query_moondream(self, image_b64: str, prompt: str) -> str:
        payload = _v6_json.dumps({
            "model": self.vision_model,
            "prompt": prompt,
            "images": [image_b64],
            "stream": False,
        }).encode("utf-8")

        req = _v6_urllib.Request(
            self.ollama_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with _v6_urllib.urlopen(req, timeout=12.0) as resp:
                data = _v6_json.loads(resp.read().decode("utf-8"))
                return data.get("response", "").strip() or "I captured a frame, but saw no details."
        except Exception as exc:
            return f"Vision model offline ({exc})."

    async def see_and_speak(
        self,
        prompt: str = "Describe what you see concisely in one sentence.",
        speak_aloud: bool = True,
    ) -> str:
        if self.runtime is None:
            return "AurenV6Runtime is not initialized."
        frame_b64 = await self.runtime.overlay.capture_frame_b64(timeout_s=0.8)
        if not frame_b64:
            msg = "No camera frame available yet."
            if speak_aloud:
                await self.runtime.overlay.speak(msg)
            return msg
        description = await _v6_asyncio.to_thread(self._query_moondream, frame_b64, prompt)
        self.runtime.record_episode(f"[Vision] {description}", [0.42] * 64, role="vision")
        if speak_aloud:
            await self.runtime.overlay.speak(description)
        return description
