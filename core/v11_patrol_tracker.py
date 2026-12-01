import math
import time
import threading
from typing import Callable
from core.parasitic_slam import ParasiticSpatialMirror
from core.motor_babbler import build_v8_watchdog_packet

DEFAULT_WAYPOINTS = [
    (0.75, 0.0),
    (0.75, 0.75),
    (0.0, 0.75),
    (0.0, 0.0),
]


class VisualPatrolTracker:
    """v11.1: Multi-waypoint SLAM patrol, visual target tracking, and continuous Autopilot."""

    def __init__(self, waypoints: list[tuple[float, float]] | None = None, arrival_radius_m: float = 0.18):
        self.waypoints = list(waypoints) if waypoints else list(DEFAULT_WAYPOINTS)
        self.arrival_radius = arrival_radius_m
        self.wp_idx = 0
        self.laps_completed = 0
        self.autopilot_active = False
        self.autopilot_cycles = 0
        self.last_autopilot_state = "IDLE"
        self._thread: threading.Thread | None = None

    def set_waypoints(self, waypoints: list[tuple[float, float]]) -> None:
        if waypoints:
            self.waypoints = [(float(x), float(y)) for x, y in waypoints]
            self.wp_idx = 0

    def step_patrol(self, slam: ParasiticSpatialMirror) -> dict:
        tx, ty = self.waypoints[self.wp_idx]
        dx = tx - slam.pose["x"]
        dy = ty - slam.pose["y"]
        dist = math.hypot(dx, dy)

        if dist <= self.arrival_radius:
            next_idx = (self.wp_idx + 1) % len(self.waypoints)
            if next_idx == 0:
                self.laps_completed += 1
            self.wp_idx = next_idx
            tx, ty = self.waypoints[self.wp_idx]
            dx = tx - slam.pose["x"]
            dy = ty - slam.pose["y"]
            dist = math.hypot(dx, dy)

        desired_yaw = math.atan2(dy, dx)
        yaw_err = (desired_yaw - slam.pose["yaw"] + math.pi) % (2 * math.pi) - math.pi

        lin_x = round(min(0.22, max(0.08, dist * 0.30)), 3)
        ang_z = round(max(-0.60, min(0.60, yaw_err)), 3)

        return {
            "waypoint_idx": self.wp_idx,
            "total_waypoints": len(self.waypoints),
            "laps_completed": self.laps_completed,
            "target_xy": [round(tx, 3), round(ty, 3)],
            "distance_m": round(dist, 3),
            "twist": {"linear_x": lin_x, "angular_z": ang_z},
        }

    def compute_visual_tracking(self, visual_bytes: bytes, target_hint_x: float | None = None) -> dict:
        if target_hint_x is not None:
            offset_x = max(-1.0, min(1.0, float(target_hint_x)))
            locked = True
        elif visual_bytes and len(visual_bytes) >= 48:
            mid = visual_bytes[len(visual_bytes) // 4 : (3 * len(visual_bytes)) // 4]
            third = max(1, len(mid) // 3)
            left_e = sum(mid[:third]) / third
            center_e = sum(mid[third : 2 * third]) / third
            right_e = sum(mid[2 * third :]) / max(1, len(mid) - 2 * third)
            denom = (left_e + center_e + right_e) or 1.0
            offset_x = max(-1.0, min(1.0, ((right_e - left_e) / denom) * 2.5))
            locked = True
        else:
            return {"target_locked": False, "offset_x": 0.0, "twist": {"linear_x": 0.0, "angular_z": 0.0}}

        ang_z = round(max(-0.60, min(0.60, -0.55 * offset_x)), 3)
        lin_x = 0.16 if abs(offset_x) < 0.45 else 0.06
        return {
            "target_locked": locked,
            "offset_x": round(offset_x, 4),
            "twist": {"linear_x": lin_x, "angular_z": ang_z},
        }

    def start_autopilot(
        self,
        slam: ParasiticSpatialMirror,
        send_cobs_fn: Callable[[bytes], None],
        is_estopped_fn: Callable[[], bool],
        policy_fn: Callable[[], dict],
        dream_fn: Callable[[], dict],
        tick_interval: float = 0.5,
    ) -> dict:
        if self.autopilot_active:
            return {"autopilot_active": True, "state": self.last_autopilot_state}
        self.autopilot_active = True
        self.last_autopilot_state = "ENGAGED"

        def _loop():
            while self.autopilot_active:
                self.autopilot_cycles += 1
                if is_estopped_fn():
                    self.last_autopilot_state = "PAUSED_ESTOP"
                    send_cobs_fn(build_v8_watchdog_packet(True, 0.0, 0.0))
                    time.sleep(tick_interval)
                    continue

                policy = policy_fn()
                vitals = policy.get("vitals", {})
                if vitals.get("charging"):
                    self.last_autopilot_state = "CHARGING_DREAM_CYCLE"
                    send_cobs_fn(build_v8_watchdog_packet(False, 0.0, 0.0))
                    dream_fn()
                    time.sleep(max(1.0, tick_interval * 4))
                    continue

                if policy.get("mode") == "SURVIVAL_REFLEX":
                    self.last_autopilot_state = "THERMAL_COOLDOWN"
                    send_cobs_fn(build_v8_watchdog_packet(False, 0.0, 0.0))
                    time.sleep(tick_interval)
                    continue

                self.last_autopilot_state = "PATROLLING"
                plan = self.step_patrol(slam)
                tw = plan["twist"]
                pkt = build_v8_watchdog_packet(False, tw["linear_x"], tw["angular_z"])
                for _ in range(5):
                    if not self.autopilot_active or is_estopped_fn():
                        break
                    send_cobs_fn(pkt)
                    time.sleep(0.02)
                send_cobs_fn(build_v8_watchdog_packet(False, 0.0, 0.0))
                slam.step_dead_reckoning(tw["linear_x"], tw["angular_z"], 0.10)
                if self.autopilot_cycles % 10 == 0:
                    slam.save_map()
                time.sleep(tick_interval)

            send_cobs_fn(build_v8_watchdog_packet(False, 0.0, 0.0))
            self.last_autopilot_state = "STOPPED"

        self._thread = threading.Thread(target=_loop, name="auren-v11-autopilot", daemon=True)
        self._thread.start()
        return {"autopilot_active": True, "state": self.last_autopilot_state}

    def stop_autopilot(self) -> dict:
        self.autopilot_active = False
        self.last_autopilot_state = "STOPPED"
        return {"autopilot_active": False, "state": self.last_autopilot_state}
