import asyncio
import base64
import json
import subprocess
from typing import Callable, Optional, Set

try:
    import websockets
except ImportError:
    websockets = None


class NativeOverlayBridge:
    def __init__(self, host: str = "127.0.0.1", port: int = 8766, on_imu: Optional[Callable] = None, on_stt: Optional[Callable] = None, on_estop: Optional[Callable] = None):
        self.host = host
        self.port = port
        self.on_imu = on_imu
        self.on_stt = on_stt
        self.on_estop = on_estop
        self.clients: Set = set()
        self.latest_jpeg_b64: Optional[str] = None
        self._frame_event = asyncio.Event()

    async def _handler(self, ws) -> None:
        self.clients.add(ws)
        try:
            async for message in ws:
                if isinstance(message, bytes):
                    self.latest_jpeg_b64 = base64.b64encode(message).decode("ascii")
                    self._frame_event.set()
                    continue
                data = json.loads(message)
                msg_type = data.get("type")
                if msg_type == "imu" and self.on_imu:
                    self.on_imu(float(data["ax"]), float(data["ay"]), float(data["az"]))
                elif msg_type == "stt" and self.on_stt:
                    self.on_stt(str(data["text"]))
                elif msg_type == "estop" and self.on_estop:
                    self.on_estop()
                elif msg_type == "frame_b64":
                    self.latest_jpeg_b64 = data["jpeg"]
                    self._frame_event.set()
        finally:
            self.clients.discard(ws)

    async def start_server(self) -> None:
        if websockets is None:
            print("[OverlayBridge] 'websockets' not installed; using Termux-API fallback.")
            return
        try:
            async with websockets.serve(self._handler, self.host, self.port, max_size=4_000_000):
                await asyncio.Future()
        except OSError:
            return

    async def capture_frame_b64(self, timeout_s: float = 0.4) -> Optional[str]:
        if self.clients:
            self._frame_event.clear()
            await self._broadcast({"cmd": "grab_frame"})
            try:
                await asyncio.wait_for(self._frame_event.wait(), timeout=timeout_s)
                return self.latest_jpeg_b64
            except asyncio.TimeoutError:
                return self.latest_jpeg_b64
        tmp_path = "/data/data/com.termux/files/usr/tmp/auren_snap.jpg"
        subprocess.run(["termux-camera-photo", "-c", "0", tmp_path], check=False)
        try:
            with open(tmp_path, "rb") as f:
                return base64.b64encode(f.read()).decode("ascii")
        except FileNotFoundError:
            return None

    async def speak(self, text: str, visemes: Optional[list] = None) -> None:
        if self.clients:
            await self._broadcast({"cmd": "tts_speak", "text": text, "visemes": visemes or []})
            return
        subprocess.Popen(["termux-tts-speak", text])

    async def _broadcast(self, payload: dict) -> None:
        if not self.clients:
            return
        msg = json.dumps(payload)
        await asyncio.gather(*(c.send(msg) for c in list(self.clients)), return_exceptions=True)
