import time, json, math, struct
from pathlib import Path
from typing import Callable

KINEMATICS_PATH = Path.home() / ".auren" / "cerebellum_kinematics.json"


def cobs_encode(payload: bytes) -> bytes:
    """COBS encoder matching firmware/auren_uart_receiver.ino decodeAndApply()."""
    out = bytearray([0])
    code_idx = 0
    code = 1
    for b in payload:
        if b == 0:
            out[code_idx] = code
            code_idx = len(out)
            out.append(0)
            code = 1
        else:
            out.append(b)
            code += 1
            if code == 0xFF:
                out[code_idx] = code
                code_idx = len(out)
                out.append(0)
                code = 1
    out[code_idx] = code
    out.append(0x00)
    return bytes(out)


def build_v8_watchdog_packet(estop: bool, linear_x: float, angular_z: float) -> bytes:
    """Builds 10-byte <BBff (0xAA) COBS packet for 921600 bps ESP32/Arduino receiver."""
    flags = 0x01 if estop else 0x00
    raw = struct.pack("<BBff", 0xAA, flags, 0.0 if estop else float(linear_x), 0.0 if estop else float(angular_z))
    return cobs_encode(raw)


class MotorBabbler:
    def __init__(
        self,
        uart_write_fn: Callable[[bytes], None],
        imu_read_fn: Callable[[], dict],
        max_safe_tilt_deg: float = 25.0,
    ):
        self.uart_write = uart_write_fn
        self.imu_read = imu_read_fn
        self.max_safe_tilt_deg = max_safe_tilt_deg

    def _send_twist(self, linear_x: float, angular_z: float, estop: bool = False) -> None:
        lin = max(-1.0, min(1.0, float(linear_x)))
        ang = max(-2.0, min(2.0, float(angular_z)))
        self.uart_write(build_v8_watchdog_packet(estop, lin, ang))

    def _tilt_deg(self, imu: dict) -> float:
        ax, ay, az = imu.get("ax", 0.0), imu.get("ay", 0.0), imu.get("az", 9.81)
        g = math.sqrt(ax * ax + ay * ay + az * az) or 9.81
        return math.degrees(math.acos(max(-1.0, min(1.0, abs(az) / g))))

    def run_babble_sequence(self) -> dict:
        """5-second morphological self-calibration at 50Hz (<100ms deadman safe)."""
        samples = []
        # (linear_x m/s, angular_z rad/s, duration_sec)
        pulses = [
            (0.0, 0.0, 0.4),
            (0.18, 0.0, 0.6),
            (-0.18, 0.0, 0.6),
            (0.0, 0.45, 0.6),
            (0.0, -0.45, 0.6),
            (0.0, 0.0, 0.4),
        ]

        try:
            for lin_cmd, ang_cmd, dur in pulses:
                t_end = time.monotonic() + dur
                while time.monotonic() < t_end:
                    imu = self.imu_read()
                    tilt = self._tilt_deg(imu)
                    if tilt > self.max_safe_tilt_deg:
                        self._send_twist(0.0, 0.0, estop=True)
                        return {"status": "estop_tilt", "tilt_deg": round(tilt, 2)}

                    self._send_twist(lin_cmd, ang_cmd, estop=False)
                    samples.append((lin_cmd, ang_cmd, imu.get("ax", 0.0), imu.get("gz", 0.0)))
                    time.sleep(0.02)  # 50Hz keeps ESP32 100ms deadman watchdog alive
        finally:
            self._send_twist(0.0, 0.0, estop=True)

        surge = [s for s in samples if s != 0.0 and s == 0.0]
        yaw = [s for s in samples if s != 0.0 and s == 0.0]
        lin_gain = sum(abs(s) / abs(s) for s in surge) / len(surge) if surge else 0.85
        ang_gain = sum(abs(s) / abs(s) for s in yaw) / len(yaw) if yaw else 0.90

        profile = {
            "linear_response_gain": round(lin_gain, 5),
            "angular_response_gain": round(ang_gain, 5),
            "protocol": "COBS_0xAA_BBff_921600",
            "calibrated_at": time.time(),
        }
        KINEMATICS_PATH.parent.mkdir(parents=True, exist_ok=True)
        KINEMATICS_PATH.write_text(json.dumps(profile, indent=2))
        return {"status": "calibrated", "profile": profile}


if __name__ == "__main__":
    babbler = MotorBabbler(
        uart_write_fn=lambda pkt: None,
        imu_read_fn=lambda: {"ax": 0.12, "ay": 0.0, "az": 9.81, "gz": 0.38},
    )
    print(json.dumps(babbler.run_babble_sequence(), indent=2))
