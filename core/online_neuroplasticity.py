import json
import math
import os
import time
from pathlib import Path
from typing import Dict, List


class LiveNeuroplasticityEngine:
    """Real-time rank-4 LoRA-style fast-weight adapter that rewires Auren's
    sensory-to-action projection matrix continuously from live interactions."""

    def __init__(
        self,
        weights_path: str = "~/.auren/live_weights.json",
        modelfile_out: str = "~/.auren/AurenAdaptive.Modelfile",
        dim: int = 64,
        rank: int = 4,
        learning_rate: float = 0.015,
    ):
        self.weights_path = Path(os.path.expanduser(weights_path))
        self.modelfile_out = Path(os.path.expanduser(modelfile_out))
        self.weights_path.parent.mkdir(parents=True, exist_ok=True)

        self.dim = dim
        self.rank = rank
        self.lr = learning_rate
        self.total_updates = 0
        self.cumulative_drift = 0.0

        # Rank-4 factor matrices: A (dim x rank), B (rank x dim)
        self.A: List[List[float]] = [
            [((i + r) % 7 - 3) * 0.02 for r in range(rank)] for i in range(dim)
        ]
        self.B: List[List[float]] = [
            [((r + j) % 5 - 2) * 0.02 for j in range(dim)] for r in range(rank)
        ]
        self._load()

    def _load(self) -> None:
        if not self.weights_path.exists():
            return
        try:
            data = json.loads(self.weights_path.read_text(encoding="utf-8"))
            if len(data.get("A", [])) == self.dim and len(data.get("B", [])) == self.rank:
                self.A = data["A"]
                self.B = data["B"]
                self.total_updates = int(data.get("total_updates", 0))
                self.cumulative_drift = float(data.get("cumulative_drift", 0.0))
        except Exception:
            pass

    def save(self) -> None:
        payload = {
            "dim": self.dim,
            "rank": self.rank,
            "total_updates": self.total_updates,
            "cumulative_drift": round(self.cumulative_drift, 6),
            "updated_at": time.time(),
            "A": self.A,
            "B": self.B,
        }
        self.weights_path.write_text(json.dumps(payload), encoding="utf-8")

    def forward_adapt(self, latent_vec: List[float]) -> List[float]:
        """Applies W_adapted(x) = x + A(B(x)) in shared 64D latent space."""
        # h = B @ x  (length = rank)
        h = [
            sum(self.B[r][j] * latent_vec[j] for j in range(self.dim))
            for r in range(self.rank)
        ]
        # delta = A @ h (length = dim)
        out = [
            latent_vec[i] + sum(self.A[i][r] * h[r] for r in range(self.rank))
            for i in range(self.dim)
        ]
        norm = math.sqrt(sum(x * x for x in out)) or 1.0
        return [x / norm for x in out]

    def hebbian_step(self, latent_vec: List[float], reward: float = 0.5) -> Dict[str, float]:
        """Performs live Oja-stabilized Hebbian weight update on A and B."""
        eff_lr = self.lr * max(-1.0, min(1.0, reward))
        h = [
            sum(self.B[r][j] * latent_vec[j] for j in range(self.dim))
            for r in range(self.rank)
        ]
        y = self.forward_adapt(latent_vec)

        step_delta = 0.0
        for r in range(self.rank):
            hr = h[r]
            for j in range(self.dim):
                # Oja's rule prevents weight explosion while reinforcing co-active features
                dw = eff_lr * hr * (latent_vec[j] - hr * self.B[r][j])
                self.B[r][j] += dw
                step_delta += abs(dw)

        for i in range(self.dim):
            yi = y[i]
            for r in range(self.rank):
                dw = eff_lr * yi * (h[r] - yi * self.A[i][r])
                self.A[i][r] += dw
                step_delta += abs(dw)

        self.total_updates += 1
        self.cumulative_drift += step_delta

        if self.total_updates % 10 == 0:
            self.save()
        if self.cumulative_drift >= 1.5:
            self.export_ollama_adapter()

        return {
            "total_updates": self.total_updates,
            "step_delta": round(step_delta, 6),
            "cumulative_drift": round(self.cumulative_drift, 6),
        }

    def synaptic_density(self) -> float:
        total = self.dim * self.rank * 2
        active = sum(1 for row in self.A for w in row if w != 0.0) + sum(
            1 for row in self.B for w in row if w != 0.0
        )
        return round(active / max(1, total), 4)

    def prune_synapses(self, threshold: float = 0.008) -> Dict[str, object]:
        """Trims weak, near-zero LoRA weights during sleep to prevent overfitting & save compute."""
        pruned = 0
        for i in range(self.dim):
            for r in range(self.rank):
                if 0.0 < abs(self.A[i][r]) < threshold:
                    self.A[i][r] = 0.0
                    pruned += 1
        for r in range(self.rank):
            for j in range(self.dim):
                if 0.0 < abs(self.B[r][j]) < threshold:
                    self.B[r][j] = 0.0
                    pruned += 1
        if pruned > 0:
            self.save()
        return {"pruned_synapses": pruned, "synaptic_density": self.synaptic_density()}

    def export_ollama_adapter(self, base_model: str = "qwen2.5:1.5b") -> Path:
        """Synthesizes an updated local Ollama Modelfile encoding learned synaptic biases."""
        dominant_axes = sorted(
            range(self.dim),
            key=lambda i: sum(abs(self.A[i][r]) for r in range(self.rank)),
            reverse=True,
        )[:5]
        modelfile = (
            f"FROM {base_model}\n"
            f"PARAMETER temperature 0.65\n"
            f'SYSTEM """You are Auren (v8.0.0 Self-Adapting Organism). '
            f"Synaptic updates applied: {self.total_updates}. "
            f'Dominant learned latent axes: {dominant_axes}. Respond concisely and adaptively."""\n'
        )
        self.modelfile_out.write_text(modelfile, encoding="utf-8")
        return self.modelfile_out
