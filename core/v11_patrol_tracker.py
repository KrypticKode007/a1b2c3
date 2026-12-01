import math
from core.parasitic_slam import ParasiticSpatialMirror

DEFAULT_WAYPOINTS = [
    (0.75, 0.0),
    (0.75, 0.75),
    (0.0, 0.75),
    (0.0, 0.0),
]


class VisualPatrolTracker:
    """v11.0: Multi-waypoint SLAM patrol loop + CameraX visual target tracking."""

    def __init__(self, waypoints: list[tuple[float, float]] | None = None, arrival_radius_m: float = 0.18):
        self.waypoints = list(waypoints) if waypoints else list(DEFAULT_WAYPOINTS)
        self.arrival_radius = arrival_radius_m
        self.wp_idx = 0
        self.laps_completed = 0

    def set_waypoints(self, waypoints: list[tuple[float, float]]) -> None:
        if waypoints:
            self.waypoints = [(float(x), float(y)) for x, y in waypoints]
            self.wp_idx = 0

    def step_patrol(self, slam: ParasiticSpatialMirror) -> dict:
        """Computes proportional Twist velocity toward the active patrol waypoint."""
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
        """Steers toward a visual target using explicit centroid hint or frame-sector energy."""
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
