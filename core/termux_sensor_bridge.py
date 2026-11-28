import json
import math
import shutil
import subprocess
from typing import Dict


def read_device_tilt(timeout_sec: float = 1.5) -> Dict[str, float]:
    """
    Reads real Android accelerometer pitch & roll via Termux:API (`termux-sensor`).
    Returns 0.0 tilt safely if running on desktop, CI, or without Termux:API.
    """
    if shutil.which("termux-sensor") is None:
        return {"roll_deg": 0.0, "pitch_deg": 0.0, "sensor_live": 0.0}

    try:
        proc = subprocess.run(
            ["termux-sensor", "-s", "Accelerometer", "-n", "1"],
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        data = json.loads(proc.stdout or "{}")
        for key, val in data.items():
            if "accel" in key.lower() and isinstance(val, dict):
                values = val.get("values", [])
                if len(values) >= 3:
                    ax, ay, az = float(values[0]), float(values[1]), float(values[2])
                    roll = math.degrees(math.atan2(ay, max(abs(az), 1e-3)))
                    pitch = math.degrees(math.atan2(-ax, math.sqrt(ay * ay + az * az)))
                    return {
                        "roll_deg": round(roll, 2),
                        "pitch_deg": round(pitch, 2),
                        "sensor_live": 1.0,
                    }
    except Exception:
        pass

    return {"roll_deg": 0.0, "pitch_deg": 0.0, "sensor_live": 0.0}
