import random
from typing import Dict
from core.volume1_dsp_control import KalmanPIDController

class EvolutionaryTuningSandbox:
    def __init__(self):
        self.best_gains = dict(kp=0.85, ki=0.05, kd=0.12)
        self.best_loss = self._evaluate_pid(0.85, 0.05, 0.12)

    @staticmethod
    def _evaluate_pid(kp: float, ki: float, kd: float) -> float:
        pid = KalmanPIDController(kp=kp, ki=ki, kd=kd)
        pos = 0.0
        total_err = 0.0
        for _ in range(120):
            u = pid.step(1.0, pos, dt=0.05)
            pos += u * 0.05
            total_err += abs(1.0 - pos)
        return round(total_err / 120.0, 5)

    def evolve_generation(self, trials: int = 12) -> Dict[str, float]:
        rng = random.Random(42)
        for _ in range(trials):
            cand_kp = max(0.1, min(3.0, self.best_gains.get("kp") + rng.uniform(-0.25, 0.25)))
            cand_ki = max(0.0, min(1.0, self.best_gains.get("ki") + rng.uniform(-0.03, 0.03)))
            cand_kd = max(0.0, min(1.0, self.best_gains.get("kd") + rng.uniform(-0.08, 0.08)))
            loss = self._evaluate_pid(cand_kp, cand_ki, cand_kd)
            if loss < self.best_loss:
                self.best_loss = loss
                self.best_gains = dict(kp=round(cand_kp, 4), ki=round(cand_ki, 4), kd=round(cand_kd, 4))
        return dict(optimized_gains=self.best_gains, tracking_mae=self.best_loss)
