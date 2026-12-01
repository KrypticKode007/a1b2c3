import json, math, hashlib
from pathlib import Path

PLACE_MAP_PATH = Path.home() / ".auren" / "place_cells.json"


class ParasiticSpatialMirror:
    def __init__(self, cell_radius_m: float = 0.75, looming_threshold: float = 0.42):
        self.cell_radius = cell_radius_m
        self.looming_threshold = looming_threshold
        self.pose = {"x": 0.0, "y": 0.0, "yaw": 0.0}
        self.place_cells = self._load_map()
        self._prev_frame_profile: list[float] | None = None

    def _load_map(self) -> dict:
        if PLACE_MAP_PATH.exists():
            return json.loads(PLACE_MAP_PATH.read_text())
        return {}

    def save_map(self) -> None:
        PLACE_MAP_PATH.parent.mkdir(parents=True, exist_ok=True)
        PLACE_MAP_PATH.write_text(json.dumps(self.place_cells, indent=2))

    def detect_optical_looming(self, visual_bytes: bytes) -> dict:
        """Fast 16-bin byte-energy delta to detect sudden looming obstacles without OpenCV."""
        if not visual_bytes or len(visual_bytes) < 64:
            return {"looming_estop": False, "delta_score": 0.0}

        # Focus on the middle 50% of the payload where center-frame image data sits
        mid_start = len(visual_bytes) // 4
        mid_end = mid_start + (len(visual_bytes) // 2)
        chunk = visual_bytes[mid_start:mid_end]

        bins = [0.0] * 16
        for b in chunk:
            bins[b >> 4] += 1.0
        total = float(len(chunk)) or 1.0
        profile = [c / total for c in bins]

        if self._prev_frame_profile is None:
            self._prev_frame_profile = profile
            return {"looming_estop": False, "delta_score": 0.0}

        # L1 histogram shift + size surge proxy
        delta = sum(abs(a - b) for a, b in zip(profile, self._prev_frame_profile)) * 0.5
        self._prev_frame_profile = profile
        triggered = delta >= self.looming_threshold
        return {"looming_estop": triggered, "delta_score": round(delta, 4)}

    def step_dead_reckoning(self, linear_vel: float, yaw_rate: float, dt: float, visual_bytes: bytes = b"") -> str:
        self.pose["yaw"] = (self.pose["yaw"] + yaw_rate * dt) % (2 * math.pi)
        self.pose["x"] += linear_vel * math.cos(self.pose["yaw"]) * dt
        self.pose["y"] += linear_vel * math.sin(self.pose["yaw"]) * dt

        gx = int(round(self.pose["x"] / self.cell_radius))
        gy = int(round(self.pose["y"] / self.cell_radius))
        cell_id = f"place_{gx}_{gy}"
        vis_sig = hashlib.blake2b(visual_bytes, digest_size=8).hexdigest() if visual_bytes else "blind"

        entry = self.place_cells.get(cell_id, {"x": gx * self.cell_radius, "y": gy * self.cell_radius, "visits": 0, "signatures": []})
        entry["visits"] += 1
        if vis_sig not in entry["signatures"]:
            entry["signatures"] = (entry["signatures"] + [vis_sig])[-8:]
        self.place_cells[cell_id] = entry
        return cell_id

    def mirror_project_64d(self, utterance: str, optical_motion: tuple[float, float] = (0.0, 0.0)) -> list[float]:
        vec = [0.0] * 64
        for tok in utterance.lower().split():
            digest = hashlib.sha256(tok.encode()).digest()
            for i in range(32):
                idx = digest[i] % 64
                sign = 1.0 if (digest[i] & 1) else -1.0
                vec[idx] += sign * 0.25

        vec[0] += optical_motion[0]
        vec[1] += optical_motion[1]
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [round(v / norm, 5) for v in vec]


if __name__ == "__main__":
    psm = ParasiticSpatialMirror()
    cid = psm.step_dead_reckoning(0.4, 0.1, 0.5, b"sample_frame")
    psm.save_map()
    print({"active_place_cell": cid, "mirror_64d_head": psm.mirror_project_64d("follow me forward")[:8]})
