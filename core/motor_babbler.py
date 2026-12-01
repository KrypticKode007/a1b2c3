import time
import json
import math
import struct
from pathlib import Path
from typing import Callable, Optional

KINEMATICS_PATH = Path.home() / ".auren" / "cerebellum_kinematics.json"


def cobs_encode(payload: bytes) -> bytes:
    """Consistent Overhead Byte Stuffing (COBS) with 0x00 packet delimiter."""
    out = bytearray()
    code_idx = 0
    out.append(0)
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

    def _send_pwm(self, left_pwm: int, right_pwm: int) -> None:
        left_clamped = max(-255, min(255, int(left_pwm)))
        right_clamped = max(-255, min(255, int(right_pwm)))
        raw = struct.pack("<Bhh", 0x01, left_clamped, right_clamped)
        self.uart_write(cobs_encode(raw))

    def _tilt_deg(self, imu: dict) -> float:
        ax, ay, az = imu.get("ax", 0.0), imu.get("ay", 0.0), imu.get("az", 9.81)
        g = math.sqrt(ax * ax + ay * ay + az * az) or 9.81
        cos_theta = max(-1.0, min(1.0, abs(az) / g))
        return math.degrees(math.acos(cos_theta))

    def run_babble_sequence(self) -> dict:
        """5-second morphological self-calibration at 50Hz."""
        samples = []
        # Micro-pulse schedule: (pwm_left, pwm_right, duration_sec)
        pulses = [
            (0, 0, 0.5),       # Bias baseline
            (45, 45, 0.6),     # Forward surge
            (-45, -45, 0.6),   # Reverse surge
            (50, -50, 0.6),    # Yaw right
            (-50, 50, 0.6),    # Yaw left
            (0, 0, 0.4),       # Settle
        ]

        try:
            for l_pwm, r_pwm, dur in pulses:
                t_end = time.monotonic() + dur
                while time.monotonic() < t_end:
                    imu = self.imu_read()
                    tilt = self._tilt_deg(imu)
                    if tilt > self.max_safe_tilt_deg:
                        self._send_pwm(0, 0)
                        return {"status": "estop_tilt", "tilt_deg": round(tilt, 2)}

                    self._send_pwm(l_pwm, r_pwm)
                    samples.append((l_pwm, r_pwm, imu.get("ax", 0.0), imu.get("gz", 0.0)))
                    time.sleep(0.02)  # 50Hz control loop
        finally:
            self._send_pwm(0, 0)

        # Estimate linear & angular forward-dynamics gains
        surge_samples = [s for s in samples if s[0] == s[1] and s[0] != 0]
        yaw_samples = [s for s in samples if s[0] == -s[1] and s[0] != 0]

        lin_gain = (
            sum(abs(s[2]) / abs(s[0]) for s in surge_samples) / len(surge_samples)
            if surge_samples else 0.015
        )
        ang_gain = (
            sum(abs(s[3]) / abs(s[0]) for s in yaw_samples) / len(yaw_samples)
            if yaw_samples else 0.025
        )

        profile = {
            "linear_accel_per_pwm": round(lin_gain, 6),
            "angular_vel_per_pwm": round(ang_gain, 6),
            "deadzone_pwm": 28,
            "calibrated_at": time.time(),
        }
        KINEMATICS_PATH.parent.mkdir(parents=True, exist_ok=True)
        KINEMATICS_PATH.write_text(json.dumps(profile, indent=2))
        return {"status": "calibrated", "profile": profile}


if __name__ == "__main__":
    # Dry-run test with simulated stationary IMU
    babbler = MotorBabbler(
        uart_write_fn=lambda pkt: None,
        imu_read_fn=lambda: {"ax": 0.1, "ay": 0.0, "az": 9.81, "gz": 0.05},
    )
    print(json.dumps(babbler.run_babble_sequence(), indent=2))
