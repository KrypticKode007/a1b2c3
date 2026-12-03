import weakref
import json
import socket
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

_HR_PATH = Path.cwd() / "modules" / "Hidden-Robotics" if (Path.cwd() / "modules" / "Hidden-Robotics").exists() else Path.home() / "Hidden-Robotics"
if _HR_PATH.exists() and str(_HR_PATH) not in sys.path:
    sys.path.insert(0, str(_HR_PATH))

from core.golden_bridge import AurenGoldenOrganismBridge


class HiddenRoboticsTriad:
    """Fuses Hidden-Robotics (COBS UART, ROS 2 UDP Twist, GPS/IMU, StrongBox E-Stop)
    with Auren's EmbodiedCognitiveOrganism and Golden-Agent's DAG planner."""

    def __init__(
        self,
        bridge: Optional[AurenGoldenOrganismBridge] = None,
        ros2_udp_host: str = "127.0.0.1",
        ros2_udp_port: int = 9090,
    ):
        self.bridge = bridge or AurenGoldenOrganismBridge()
        self.ros2_udp_host = ros2_udp_host
        self.ros2_udp_port = ros2_udp_port
        self._udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        weakref.finalize(self, self._udp_sock.close)
        self.gps_state: Dict[str, float] = {"lat": 0.0, "lon": 0.0, "speed_mps": 0.0}
        self.strongbox_armed: bool = True
        self._bind_robotics_ops()

    def _emit_ros2_twist(self, linear_x: float, angular_z: float, estop: bool) -> None:
        envelope = json.dumps({
            "topic": "/cmd_vel",
            "msg_type": "geometry_msgs/msg/Twist",
            "estop": estop,
            "strongbox_verified": self.strongbox_armed,
            "linear": {"x": 0.0 if estop else linear_x, "y": 0.0, "z": 0.0},
            "angular": {"x": 0.0, "y": 0.0, "z": 0.0 if estop else angular_z},
            "timestamp": time.time(),
        }).encode("utf-8")
        try:
            self._udp_sock.sendto(envelope, (self.ros2_udp_host, self.ros2_udp_port))
        except Exception:
            pass

    def actuate_safe(self, linear_x: float, angular_z: float) -> Dict[str, Any]:
        body = self.bridge.organism.sense_body()
        scale = 0.35 if body.mood in ("fatigued", "thermal_stress") else 1.0
        scaled_lin = round(linear_x * scale, 3)
        scaled_ang = round(angular_z * scale, 3)

        if not self.strongbox_armed:
            self.bridge.runtime.watchdog.trigger_manual_estop()
            self._emit_ros2_twist(0.0, 0.0, estop=True)
            return {"ok": False, "estop": True, "reason": "StrongBox interlock disarmed"}

        safe_ok = self.bridge.runtime.drive(scaled_lin, scaled_ang)
        self._emit_ros2_twist(scaled_lin, scaled_ang, estop=not safe_ok)
        return {
            "ok": safe_ok,
            "estop": not safe_ok,
            "mood": body.mood,
            "speed_scale": scale,
            "linear_x": scaled_lin if safe_ok else 0.0,
            "angular_z": scaled_ang if safe_ok else 0.0,
        }

    def ingest_gps_imu(self, lat: float, lon: float, ax: float, ay: float, az: float) -> float:
        self.gps_state["lat"] = lat
        self.gps_state["lon"] = lon
        tilt = self.bridge.runtime.watchdog.feed_imu(ax, ay, az)
        if tilt > 35.0:
            self._emit_ros2_twist(0.0, 0.0, estop=True)
            self.bridge.organism.submit_signal(
                source="imu",
                content=f"Critical tilt {tilt:.1f}° triggered E-Stop at ({lat:.5f}, {lon:.5f})",
                urgency=1.0,
                surprise=0.95,
            )
        return tilt

    def _bind_robotics_ops(self) -> None:
        if self.bridge.orchestrator is None:
            return

        async def physical_robotics_ops_worker(task: Any, state: Any, context_block: str) -> str:
            desc = f"{task.title} {task.description}".lower()
            if "stop" in desc or "halt" in desc or "estop" in desc:
                res = self.actuate_safe(0.0, 0.0)
                self.bridge.runtime.watchdog.trigger_manual_estop()
                return f"[HiddenRobotics E-Stop] Halted all actuators: {res}"
            if any(k in desc for k in ("move", "drive", "forward", "patrol", "navigate")):
                res = self.actuate_safe(0.25, 0.0)
                return f"[HiddenRobotics Drive] Commanded forward motion: {res}"
            if any(k in desc for k in ("turn", "rotate", "scan_room")):
                res = self.actuate_safe(0.0, 0.4)
                return f"[HiddenRobotics Turn] Commanded rotation: {res}"
            if any(k in desc for k in ("look", "see", "camera", "vision")):
                frame = await self.bridge.runtime.overlay.capture_frame_b64(timeout_s=0.6)
                return f"[HiddenRobotics Vision] Frame={'OK' if frame else 'Offline'} GPS={self.gps_state}"
            body = self.bridge.organism.sense_body()
            return f"[HiddenRobotics Telemetry] GPS={self.gps_state} Mood={body.mood} Battery={body.battery_pct}%"

        self.bridge.orchestrator.register_worker("ops", physical_robotics_ops_worker)
