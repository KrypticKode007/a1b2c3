import asyncio
import json
import urllib.request
from typing import Optional

from core.v6_runtime_adapter import AurenV6Runtime


class LiveVisionCortex:
    """Grabs frames from the native CameraX WebSocket bridge, analyzes them with
    local Ollama (moondream), stores the scene in SQLite ACT-R memory, and speaks."""

    def __init__(
        self,
        runtime: Optional[AurenV6Runtime] = None,
        ollama_url: str = "http://127.0.0",
        vision_model: str = "moondream",
    ):
        self.runtime = runtime
        self.ollama_url = ollama_url
        self.vision_model = vision_model

    def _query_moondream(self, image_b64: str, prompt: str) -> str:
        payload = json.dumps({
            "model": self.vision_model,
            "prompt": prompt,
            "images": [image_b64],
            "stream": False,
        }).encode("utf-8")

        req = urllib.request.Request(
            self.ollama_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=12.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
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

        description = await asyncio.to_thread(self._query_moondream, frame_b64, prompt)
        self.runtime.record_episode(f"[Vision] {description}", [0.42] * 64, role="vision")

        if speak_aloud:
            await self.runtime.overlay.speak(description)

        return description
