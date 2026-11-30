import sys
from pathlib import Path
_HSC_PATH = Path.cwd() / "modules" / "KrypticKode007-Holonomic-Sentience-Core"
if _HSC_PATH.exists() and str(_HSC_PATH) not in sys.path:
    sys.path.insert(0, str(_HSC_PATH))
try:
    from branch_10_kalman_filter import BayesianKalmanFilter
except ImportError:
    class BayesianKalmanFilter:
        def __init__(self): self.estimate = 0.0
        def filter_step(self, m: float) -> float:
            self.estimate = 0.8 * self.estimate + 0.2 * m
            return self.estimate

import hashlib
import math
import struct
from typing import Dict, List, Optional


class UnifiedLatentSpace:
    """Projects raw vision bytes, IMU kinematics, and audio/signal streams into a
    shared L2-normalized 64D latent space without text-translation bottlenecks."""

    def __init__(self, dim: int = 64):
        self.dim = dim
        self.predicted_state: List[float] = [0.0] * dim
        self.last_latent: List[float] = [0.0] * dim
        self.imu_kalman = (BayesianKalmanFilter(), BayesianKalmanFilter(), BayesianKalmanFilter())
        self.imu_kalman[2].estimate = 9.81

    @staticmethod
    def normalize(vec: List[float]) -> List[float]:
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / norm for x in vec]

    @staticmethod
    def cosine_similarity(a: List[float], b: List[float]) -> float:
        return sum(x * y for x, y in zip(a, b))

    def encode_vision_bytes(self, jpeg_bytes: bytes) -> List[float]:
        """Encodes raw JPEG byte-frequency & spatial stride energy directly into 64D."""
        vec = [0.0] * self.dim
        if not jpeg_bytes:
            return vec
        step = max(1, len(jpeg_bytes) // 512)
        for idx, b in enumerate(jpeg_bytes[::step]):
            bucket = (b + (idx % 17)) % self.dim
            vec[bucket] += (b / 255.0) * math.cos(idx * 0.13)
        return self.normalize(vec)

    def filter_imu(self, ax: float, ay: float, az: float) -> tuple:
        return (
            self.imu_kalman[0].filter_step(ax),
            self.imu_kalman[1].filter_step(ay),
            self.imu_kalman[2].filter_step(az),
        )

    def encode_imu(self, ax: float, ay: float, az: float) -> List[float]:
        ax, ay, az = self.filter_imu(ax, ay, az)
        """Encodes 3-axis accelerometer kinematics into harmonic basis functions in 64D."""
        vec = [0.0] * self.dim
        mag = math.sqrt(ax * ax + ay * ay + az * az) or 9.81
        nx, ny, nz = ax / mag, ay / mag, az / mag
        for i in range(self.dim):
            freq = (i + 1) * 0.25
            vec[i] = (
                nx * math.sin(freq)
                + ny * math.cos(freq)
                + nz * math.sin(freq * 0.5)
            )
        return self.normalize(vec)

    def encode_signal(self, raw_text_or_audio: str) -> List[float]:
        """Projects raw utterance/audio tokens into the shared 64D manifold via signed hashing."""
        vec = [0.0] * self.dim
        tokens = raw_text_or_audio.lower().split()
        if not tokens:
            return vec
        for tok in tokens:
            digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=16).digest()
            h1, h2 = struct.unpack("<QQ", digest)
            idx = h1 % self.dim
            sign = 1.0 if (h2 & 1) else -1.0
            vec[idx] += sign * (1.0 + (len(tok) * 0.1))
        return self.normalize(vec)

    def fuse_modalities(
        self,
        vision_bytes: Optional[bytes] = None,
        imu_xyz: Optional[tuple] = None,
        signal_text: Optional[str] = None,
    ) -> Dict[str, object]:
        """Fuses active senses into one unified latent vector and computes Active Inference surprise."""
        fused = [0.0] * self.dim
        active_modes = []

        if vision_bytes:
            v_vec = self.encode_vision_bytes(vision_bytes)
            fused = [f + 0.45 * v for f, v in zip(fused, v_vec)]
            active_modes.append("vision")

        if imu_xyz is not None:
            i_vec = self.encode_imu(*imu_xyz)
            fused = [f + 0.30 * i for f, i in zip(fused, i_vec)]
            active_modes.append("imu")

        if signal_text:
            s_vec = self.encode_signal(signal_text)
            fused = [f + 0.45 * s for f, s in zip(fused, s_vec)]
            active_modes.append("signal")

        latent = self.normalize(fused) if active_modes else list(self.last_latent)

        # Prediction error (surprise) = 1 - cosine similarity with predicted latent state
        if any(self.predicted_state):
            alignment = max(-1.0, min(1.0, self.cosine_similarity(latent, self.predicted_state)))
            surprise = round((1.0 - alignment) / 2.0, 4)
        else:
            surprise = 0.15

        # Exponential moving update of internal world prediction
        self.predicted_state = self.normalize(
            [0.75 * p + 0.25 * cur for p, cur in zip(self.predicted_state, latent)]
        )
        self.last_latent = latent

        return {
            "latent_vector": latent,
            "active_modalities": active_modes,
            "latent_surprise": surprise,
        }
