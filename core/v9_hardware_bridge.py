import weakref
import os, glob, json, time, base64, socket, asyncio
from core.motor_babbler import MotorBabbler, build_v8_watchdog_packet
from core.dream_consolidator import DreamConsolidator
from core.metabolic_governor import MetabolicGovernor
from core.parasitic_slam import ParasiticSpatialMirror

WS_URL = os.getenv("AUREN_BRIDGE_WS", "ws://127.0.0.1:8766")
BAUD = int(os.getenv("AUREN_UART_BAUD", "921600"))
UDP_HOST = os.getenv("AUREN_UDP_HOST", "192.168.4.1")
UDP_PORT = int(os.getenv("AUREN_UDP_PORT", "8888"))


class DualSpinalLink:
    def __init__(self):
        self.port = self._detect_port()
        self.ser = None
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        weakref.finalize(self, self.udp.close)
        self.estopped = False
        if self.port:
            try:
                import serial
                self.ser = serial.Serial(self.port, BAUD, timeout=0.01)
            except Exception:
                self.ser = None

    def _detect_port(self) -> str | None:
        ports = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))
        return ports if ports else None

    def send_cobs(self, pkt: bytes) -> None:
        if self.estopped:
            pkt = build_v8_watchdog_packet(True, 0.0, 0.0)
        if self.ser and self.ser.is_open:
            try:
                self.ser.write(pkt)
            except Exception:
                pass
        try:
            self.udp.sendto(pkt, (UDP_HOST, UDP_PORT))
        except Exception:
            pass

    def trigger_estop(self) -> None:
        self.estopped = True
        zero_pkt = build_v8_watchdog_packet(True, 0.0, 0.0)
        for _ in range(3):
            self.send_cobs(zero_pkt)


async def stream_bridge_loop():
    import websockets
    link = DualSpinalLink()
    slam = ParasiticSpatialMirror()
    gov = MetabolicGovernor()
    latest_imu = {"ax": 0.0, "ay": 0.0, "az": 9.81, "gz": 0.0}
    last_ts = time.monotonic()

    print(f"[V9-HW] WS={WS_URL} | Serial={link.port or 'NONE'}@{BAUD} | UDP={UDP_HOST}:{UDP_PORT}")
    async with websockets.connect(WS_URL) as ws:
        async for raw in ws:
            now = time.monotonic()
            dt = max(0.005, min(0.2, now - last_ts))
            last_ts = now
            msg = json.loads(raw) if isinstance(raw, str) else {}
            cmd = msg.get("cmd", "")

            if cmd in ("E-STOP", "ESTOP", "STOP"):
                link.trigger_estop()
                await ws.send(json.dumps({"v9_status": "ESTOP_LOCKED"}))
                continue
            elif cmd == "CLEAR_ESTOP":
                link.estopped = False

            if "imu" in msg:
                latest_imu.update(msg["imu"])
                frame_b = base64.b64decode(msg["jpeg_b64"]) if "jpeg_b64" in msg else b""
                cell = slam.step_dead_reckoning(latest_imu.get("ax", 0.0) * dt, latest_imu.get("gz", 0.0), dt, frame_b)
                if slam.place_cells[cell]["visits"] % 25 == 0:
                    slam.save_map()

            if cmd == "BABBLE_CALIBRATE" and not link.estopped:
                res = MotorBabbler(link.send_cobs, lambda: dict(latest_imu)).run_babble_sequence()
                await ws.send(json.dumps({"v9_babble_result": res}))

            if cmd == "DREAM_NOW":
                res = DreamConsolidator().run_sleep_cycle()
                await ws.send(json.dumps({"v9_dream_result": res}))

            if cmd == "V9_TELEMETRY":
                await ws.send(json.dumps({
                    "v9_policy": gov.evaluate_policy(),
                    "place_cell": f"place_{int(round(slam.pose['x']/0.75))}_{int(round(slam.pose['y']/0.75))}"
                }))

            if "utterance" in msg:
                await ws.send(json.dumps({"v9_mirror_64d": slam.mirror_project_64d(msg["utterance"])}))


if __name__ == "__main__":
    asyncio.run(stream_bridge_loop())
