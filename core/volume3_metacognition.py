from typing import Any, Dict, List, Tuple

class ConfidenceCalibrator:
    @staticmethod
    def expected_calibration_error(bins: Tuple[Tuple[float, float, int], ...]) -> float:
        total = sum(b.__getitem__(2) for b in bins) or 1
        ece = sum((b.__getitem__(2) / total) * abs(b.__getitem__(0) - b.__getitem__(1)) for b in bins)
        return round(ece, 5)

class HierarchicalTaskPlanner:
    def __init__(self):
        self.plans: Dict[str, Tuple[str, ...]] = dict(
            full_system_check=("vision_snapshot", "self_audit", "eval_formulas"),
            temporal_review=("qualia_state", "chronos_scrub"),
        )

    def decompose(self, goal: str) -> Tuple[str, ...]:
        return self.plans.get(goal, ("self_audit",))

class GlobalWorkspaceBroadcast:
    def __init__(self):
        self.last_winner: Dict[str, Any] = dict()

    def compete(self, coalitions: Tuple[Dict[str, Any], ...]) -> Dict[str, Any]:
        best = dict(module="none", salience=-1.0, payload=dict())
        for c in coalitions:
            if c.get("safety_override"):
                self.last_winner = c
                return c
            score = 0.4 * c.get("novelty", 0.0) + 0.4 * c.get("urgency", 0.0) + 0.2 * c.get("relevance", 0.0)
            if score > best.get("salience", -1.0):
                best = dict(module=c.get("module"), salience=round(score, 4), payload=c.get("payload", dict()))
        self.last_winner = best
        return best
