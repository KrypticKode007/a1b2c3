import math
import struct
import threading
import time
from typing import Optional

try:
    import serial
except ImportError:
    serial = None


def cobs_encode(data: bytes) -> bytes:
    out = bytearray([0])
    code_idx = 0
    code = 1
    for byte in data:
        if byte == 0:
            out[code_idx] = code
            code_idx = len(out)
            out.append(0)
            code = 1
        else:
            out.append(byte)
            code += 1
            if code == 0xFF:
                out[code_idx] = code
                code_idx = len(out)
                out.append(0)
                code = 1
    out[code_idx] = code
    out.append(0x00)
    return bytes(out)


class RoboticsWatchdog:
    def __init__(self, port: str = "/dev/ttyUSB0", baudrate: int = 921600, max_tilt_deg: float = 35.0, heartbeat_timeout_s: float = 0.05):
        self.port = port
        self.baudrate = baudrate
        self.max_tilt_deg = max_tilt_deg
        self.heartbeat_timeout_s = heartbeat_timeout_s
        self._lock = threading.Lock()
        self._last_heartbeat = time.monotonic()
        self._tilt_deg = 0.0
        self._cmd_linear = 0.0
        self._cmd_angular = 0.0
        self._estop_active = False
        self._running = False
        self._ser: Optional["serial.Serial"] = None

    def feed_imu(self, ax: float, ay: float, az: float) -> float:
        g_norm = math.sqrt(ax * ax + ay * ay + az * az) or 9.81
        cos_theta = max(-1.0, min(1.0, abs(az) / g_norm))
        tilt = math.degrees(math.acos(cos_theta))
        with self._lock:
            self._tilt_deg = tilt
            if tilt > self.max_tilt_deg:
                self._estop_active = True
        return tilt

    def set_velocity(self, linear: float, angular: float) -> None:
        with self._lock:
            self._last_heartbeat = time.monotonic()
            if self._tilt_deg <= self.max_tilt_deg:
                self._estop_active = False
                self._cmd_linear = linear
                self._cmd_angular = angular

    def trigger_manual_estop(self) -> None:
        with self._lock:
            self._estop_active = True
            self._cmd_linear = 0.0
            self._cmd_angular = 0.0

    def _build_packet(self, estop: bool, lin: float, ang: float) -> bytes:
        flags = 0x01 if estop else 0x00
        raw = struct.pack("<BBff", 0xAA, flags, 0.0 if estop else lin, 0.0 if estop else ang)
        return cobs_encode(raw)

    def _loop(self) -> None:
        while self._running:
            now = time.monotonic()
            with self._lock:
                stale = (now - self._last_heartbeat) > self.heartbeat_timeout_s
                if stale or self._tilt_deg > self.max_tilt_deg:
                    self._estop_active = True
                packet = self._build_packet(self._estop_active, self._cmd_linear, self._cmd_angular)
            if self._ser and self._ser.is_open:
                try:
                    self._ser.write(packet)
                except Exception:
                    pass
            time.sleep(0.02)

    def start(self) -> None:
        if serial is not None:
            try:
                self._ser = serial.Serial(self.port, self.baudrate, timeout=0.01)
            except Exception as exc:
                print(f"[UART Watchdog] Dry-run mode ({exc})")
        self._running = True
        threading.Thread(target=self._loop, daemon=True, name="AurenUARTWatchdog").start()

    def stop(self) -> None:
        self.trigger_manual_estop()
        time.sleep(0.03)
        self._running = False
        if self._ser and self._ser.is_open:
            self._ser.close()
