import math, time
from typing import Any, Dict, List

class AutonomousDiscoveryEngine:
    def __init__(self):
        self.discoveries: List[Dict[str, Any]] = list()

    @staticmethod
    def bayes_factor(likelihood_h1: float, likelihood_h0: float) -> float:
        return round(max(likelihood_h1, 1e-9) / max(likelihood_h0, 1e-9), 4)

    def run_scientific_cycle(self, observations: List[float]) -> Dict[str, Any]:
        if len(observations) < 3:
            return dict(status="INSUFFICIENT_DATA")
        n = len(observations)
        mean_val = sum(observations) / n
        var_val = sum((x - mean_val) ** 2 for x in observations) / max(n - 1, 1)
        std_val = math.sqrt(var_val)
        drift = abs(observations.__getitem__(-1) - mean_val)
        bf10 = self.bayes_factor(math.exp(-0.5 * ((drift / max(std_val, 1e-3)) ** 2)), 0.15)
        finding = dict(
            ts=time.time(),
            sample_size=n,
            mean=round(mean_val, 4),
            std_dev=round(std_val, 4),
            bayes_factor_10=bf10,
            conclusion="STATIONARY_EQUILIBRIUM_CONFIRMED" if bf10 >= 1.0 else "ANOMALY_SHIFT_DETECTED"
        )
        self.discoveries.append(finding)
        return finding
