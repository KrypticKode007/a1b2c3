import hashlib, json, math, time, uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

class MerkleStateMachine:
    VALID = dict(UNINITIALIZED=("CALIBRATING",), CALIBRATING=("ACTIVE", "SAFE_HALT"), ACTIVE=("SAFE_HALT", "CALIBRATING"), SAFE_HALT=("CALIBRATING",))
    def __init__(self):
        self.state = "UNINITIALIZED"
        self.chain: List[str] = list(("0" * 64,))

    def transition(self, target: str, meta: Dict[str, Any] = None) -> str:
        allowed = self.VALID.get(self.state, ())
        if target not in allowed:
            raise ValueError(f"Invalid FSM transition: {self.state} -> {target}")
        prev = self.chain.__getitem__(-1)
        raw = json.dumps(dict(prev=prev, frm=self.state, to=target, ts=time.time(), meta=meta or dict()), sort_keys=True)
        digest = hashlib.sha256(raw.encode()).hexdigest()
        self.state = target
        self.chain.append(digest)
        return digest

    @staticmethod
    def shannon_entropy(probs: Tuple[float, ...]) -> float:
        return round(-sum(p * math.log2(p) for p in probs if p > 0.0), 6)

    @staticmethod
    def landauer_joules(temp_k: float = 300.0) -> float:
        return 1.380649e-23 * temp_k * math.log(2.0)

class SpectralDSPEngine:
    @staticmethod
    def hann_fft_peak(samples: Tuple[float, ...], sample_rate_hz: float) -> Dict[str, float]:
        n = len(samples)
        if n < 2:
            return dict(peak_hz=0.0, magnitude=0.0, nyquist_limit=sample_rate_hz / 2.0)
        windowed = tuple(samples.__getitem__(i) * (0.5 - 0.5 * math.cos(2.0 * math.pi * i / (n - 1))) for i in range(n))
        best_k, best_mag = 0, -1.0
        for k in range(n // 2):
            re_s = sum(windowed.__getitem__(t) * math.cos(2.0 * math.pi * k * t / n) for t in range(n))
            im_s = -sum(windowed.__getitem__(t) * math.sin(2.0 * math.pi * k * t / n) for t in range(n))
            mag = math.hypot(re_s, im_s)
            if mag > best_mag:
                best_mag, best_k = mag, k
        return dict(peak_hz=round(best_k * sample_rate_hz / n, 2), magnitude=round(best_mag, 4), nyquist_limit=sample_rate_hz / 2.0)

class KalmanPIDController:
    def __init__(self, kp: float = 0.85, ki: float = 0.05, kd: float = 0.12, limit: float = 10.0):
        self.kp, self.ki, self.kd, self.limit = kp, ki, kd, limit
        self.integral = 0.0
        self.prev_err = 0.0
        self.x_est = 0.0
        self.p_est = 1.0

    def filter_measurement(self, z: float, q: float = 0.02, r: float = 0.15) -> float:
        p_pred = self.p_est + q
        k_gain = p_pred / (p_pred + r)
        self.x_est = self.x_est + k_gain * (z - self.x_est)
        self.p_est = (1.0 - k_gain) * p_pred
        return self.x_est

    def step(self, setpoint: float, measurement: float, dt: float = 0.05) -> float:
        dt = max(dt, 1e-4)
        est = self.filter_measurement(measurement)
        err = setpoint - est
        self.integral = max(-self.limit, min(self.limit, self.integral + err * dt))
        deriv = (err - self.prev_err) / dt
        self.prev_err = err
        out = (self.kp * err) + (self.ki * self.integral) + (self.kd * deriv)
        return round(max(-self.limit, min(self.limit, out)), 4)

class ObjectPermanenceTracker:
    def __init__(self, max_occlusion_frames: int = 10):
        self.max_occ = max_occlusion_frames
        self.tracks: Dict[str, Dict[str, Any]] = dict()

    @staticmethod
    def iou(box_a: Tuple[float, ...], box_b: Tuple[float, ...]) -> float:
        ax, ay, aw, ah = box_a
        bx, by, bw, bh = box_b
        ix1, iy1 = max(ax, bx), max(ay, by)
        ix2, iy2 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
        inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
        union = (aw * ah) + (bw * bh) - inter
        return round(inter / union, 4) if union > 0.0 else 0.0

    def update(self, detections: Tuple[Tuple[float, ...], ...]) -> Dict[str, Any]:
        matched = set()
        for box in detections:
            best_id, best_score = None, 0.25
            for tid, tr in self.tracks.items():
                if tid in matched:
                    continue
                score = self.iou(tr.get("box"), box)
                if score > best_score:
                    best_score, best_id = score, tid
            if best_id:
                self.tracks.get(best_id).update(dict(box=box, missed=0, status="VISIBLE"))
                matched.add(best_id)
            else:
                new_id = str(uuid.uuid4())[:8]
                self.tracks.update({new_id: dict(box=box, missed=0, status="VISIBLE")})
                matched.add(new_id)
        stale = list()
        for tid, tr in self.tracks.items():
            if tid not in matched:
                tr.update(dict(missed=tr.get("missed", 0) + 1, status="OBJECT_PERMANENCE_ACTIVE"))
                if tr.get("missed") > self.max_occ:
                    stale.append(tid)
        for tid in stale:
            self.tracks.pop(tid, None)
        return self.tracks

class CrossModalAttention:
    @staticmethod
    def attend(query: Tuple[float, ...], keys: Tuple[Tuple[float, ...], ...], values: Tuple[Tuple[float, ...], ...]) -> Tuple[float, ...]:
        dk = max(len(query), 1)
        scores = tuple(sum(q * k for q, k in zip(query, key)) / math.sqrt(dk) for key in keys)
        m = max(scores) if scores else 0.0
        exps = tuple(math.exp(s - m) for s in scores)
        denom = sum(exps) or 1.0
        weights = tuple(e / denom for e in exps)
        dim = len(values.__getitem__(0)) if values else 0
        return tuple(round(sum(weights.__getitem__(i) * values.__getitem__(i).__getitem__(d) for i in range(len(values))), 5) for d in range(dim))
