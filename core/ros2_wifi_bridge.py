import json
import socket
import time
from typing import Any, Dict, List


def format_ros2_twist_envelope(
    actuator_cmd: List[float],
    estop_engaged: bool,
    roll_deg: float,
    pitch_deg: float,
) -> Dict[str, Any]:
    it = iter(actuator_cmd or ())
    linear_x = 0.0 if estop_engaged else float(next(it, 0.0))
    angular_z = 0.0 if estop_engaged else float(next(it, 0.0))
    return {
        "topic": "/auren/cmd_vel",
        "msg_type": "geometry_msgs/msg/Twist",
        "timestamp": round(time.time(), 3),
        "estop_engaged": estop_engaged,
        "imu": {"roll_deg": roll_deg, "pitch_deg": pitch_deg},
        "twist": {
            "linear": {"x": round(linear_x, 4), "y": 0.0, "z": 0.0},
            "angular": {"x": 0.0, "y": 0.0, "z": round(angular_z, 4)},
        },
    }


def broadcast_ros2_udp(envelope: Dict[str, Any], host: str = "255.255.255.255", port: int = 8766) -> bool:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(0.05)
        sock.sendto(json.dumps(envelope).encode("utf-8"), (host, port))
        sock.close()
        return True
    except Exception:
        return False
