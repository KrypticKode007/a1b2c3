import os, glob, json, time, base64, asyncio
from pathlib import Path
from core.motor_babbler import MotorBabbler
from core.parasitic_slam import ParasiticSpatialMirror

WS_URL = os.getenv("AUREN_BRIDGE_WS", "ws://127.0.0.1:8766")
BAUD = int(os.getenv("AUREN_UART_BAUD", "115200"))


class UartSpinalLink:
    def __init__(self):
        self.port = self._detect_port()
        self.ser = None
        if self.port:
            try:
                import serial
                self.ser = serial.Serial(self.port, BAUD, timeout=0.02)
            except Exception:
                self.ser = None

    def _detect_port(self) -> str | None:
        candidates = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))
        return candidates[0] if candidates else None

    def write_cobs(self, pkt: bytes) -> None:
        if self.ser and self.ser.is_open:
            self.ser.write(pkt)


async def stream_bridge_loop():
    try:
        import websockets
    except ImportError:
        print("[V9-HW] Install websockets (`pip install websockets`) to bind ws://127.0.0.1:8766")
        return

    uart = UartSpinalLink()
    slam = ParasiticSpatialMirror()
    latest_imu = {"ax": 0.0, "ay": 0.0, "az": 9.81, "gz": 0.0}
    last_ts = time.monotonic()

    print(f"[V9-HW] Connecting to {WS_URL} | UART: {uart.port or 'SIMULATED'}")
    async with websockets.connect(WS_URL) as ws:
        async for raw in ws:
            now = time.monotonic()
            dt = max(0.005, min(0.2, now - last_ts))
            last_ts = now

            msg = json.loads(raw) if isinstance(raw, str) else {}
            if "imu" in msg:
                latest_imu.update(msg["imu"])
                lin_v = latest_imu.get("ax", 0.0) * dt
                yaw_r = latest_imu.get("gz", 0.0)
                frame_b = base64.b64decode(msg["jpeg_b64"]) if "jpeg_b64" in msg else b""
                cell = slam.step_dead_reckoning(lin_v, yaw_r, dt, frame_b)
                if slam.place_cells[cell]["visits"] % 25 == 0:
                    slam.save_map()

            if msg.get("cmd") == "BABBLE_CALIBRATE":
                babbler = MotorBabbler(uart.write_cobs, lambda: dict(latest_imu))
                res = babbler.run_babble_sequence()
                await ws.send(json.dumps({"v9_babble_result": res}))

            if "utterance" in msg:
                vec = slam.mirror_project_64d(msg["utterance"])
                await ws.send(json.dumps({"v9_mirror_64d": vec}))


if __name__ == "__main__":
    asyncio.run(stream_bridge_loop())
