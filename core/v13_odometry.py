import os, glob, time, struct, socket, threading
from core.motor_babbler import cobs_encode
from core.parasitic_slam import ParasiticSpatialMirror

ODOM_UDP_PORT = int(os.getenv("AUREN_ODOM_UDP_PORT", "8889"))
BAUD = int(os.getenv("AUREN_UART_BAUD", "921600"))


def cobs_decode(enc: bytes) -> bytes:
    if enc.endswith(b"\x00"):
        enc = enc[:-1]
    dec = bytearray()
    i = 0
    while i < len(enc):
        code = enc[i]
        i += 1
        if code == 0:
            break
        for _ in range(1, code):
            if i < len(enc):
                dec.append(enc[i])
                i += 1
        if code < 0xFF and i < len(enc):
            dec.append(0)
    return bytes(dec)


def build_odometry_packet(estop: bool, linear_x: float, angular_z: float, uptime_s: int = 1) -> bytes:
    flags = 0x01 if estop else 0x00
    raw = struct.pack("<BBffH", 0xAB, flags, float(linear_x), float(angular_z), int(uptime_s) & 0xFFFF)
    return cobs_encode(raw)


def parse_odometry_packet(enc: bytes) -> dict | None:
    raw = cobs_decode(enc)
    if len(raw) < 12 or raw[0] != 0xAB:
        return None
    magic, flags, lin_x, ang_z, uptime_s = struct.unpack("<BBffH", raw[:12])
    return {
        "estop_hardware": bool(flags & 0x01),
        "measured_linear_x": round(lin_x, 5),
        "measured_angular_z": round(ang_z, 5),
        "esp32_uptime_s": uptime_s,
    }


class ClosedLoopOdometryEngine:
    """v13.1: Fuses real ESP32 encoder odometry packets (UDP 8889 + USB-OTG Serial) into SLAM."""

    def __init__(self):
        self.packets_received = 0
        self.last_telemetry: dict | None = None
        self.last_rx_ts = 0.0
        self.serial_port: str | None = None
        self._running = False

    def mode_label(self) -> str:
        return "CLOSED_LOOP_ENCODER" if (time.time() - self.last_rx_ts) < 3.0 else "OPEN_LOOP_DEAD_RECKONING"

    def ingest_packet(self, enc: bytes, slam: ParasiticSpatialMirror, dt: float = 0.05) -> dict | None:
        parsed = parse_odometry_packet(enc)
        if not parsed:
            return None
        self.packets_received += 1
        self.last_telemetry = parsed
        self.last_rx_ts = time.time()
        cell = slam.step_dead_reckoning(parsed["measured_linear_x"], parsed["measured_angular_z"], dt)
        if self.packets_received % 20 == 0:
            slam.save_map()
        return {"active_cell": cell, "pose": slam.pose, "telemetry": parsed}

    def start_udp_listener(self, slam: ParasiticSpatialMirror, port: int = ODOM_UDP_PORT) -> None:
        if self._running:
            return
        self._running = True

        def _udp_rx():
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("0.0.0.0", port))
            except Exception:
                return
            last_t = time.monotonic()
            while self._running:
                try:
                    data, _ = sock.recvfrom(128)
                    now = time.monotonic()
                    dt = max(0.01, min(0.25, now - last_t))
                    last_t = now
                    self.ingest_packet(data, slam, dt)
                except Exception:
                    time.sleep(0.05)

        def _serial_rx():
            try:
                import serial
            except ImportError:
                return
            while self._running:
                ports = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))
                if not ports:
                    self.serial_port = None
                    time.sleep(2.0)
                    continue
                self.serial_port = ports[0]
                try:
                    with serial.Serial(self.serial_port, BAUD, timeout=0.05) as ser:
                        buf = bytearray()
                        last_t = time.monotonic()
                        while self._running:
                            chunk = ser.read(64)
                            if not chunk:
                                continue
                            for b in chunk:
                                if b == 0x00:
                                    if buf:
                                        now = time.monotonic()
                                        dt = max(0.01, min(0.25, now - last_t))
                                        last_t = now
                                        self.ingest_packet(bytes(buf) + b"\x00", slam, dt)
                                        buf.clear()
                                elif len(buf) < 64:
                                    buf.append(b)
                                else:
                                    buf.clear()
                except Exception:
                    self.serial_port = None
                    time.sleep(1.5)

        threading.Thread(target=_udp_rx, name="auren-v13-odom-udp", daemon=True).start()
        threading.Thread(target=_serial_rx, name="auren-v13-odom-ser", daemon=True).start()
