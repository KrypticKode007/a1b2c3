import math, time
from typing import Any, Dict, List, Tuple

class TemporalKnowledgeGraph:
    def __init__(self):
        self.edges: List[Dict[str, Any]] = list()

    def add_fact(self, subj: str, pred: str, obj: str, strength: float = 10.0, pinned: bool = False):
        self.edges.append(dict(subj=subj, pred=pred, obj=obj, ts=time.time(), strength=strength, pinned=pinned))

    def retention(self, edge: Dict[str, Any], now: float = None) -> float:
        if edge.get("pinned"):
            return 1.0
        elapsed_days = max((now or time.time()) - edge.get("ts", 0.0), 0.0) / 86400.0
        return round(math.exp(-elapsed_days / max(edge.get("strength", 1.0), 1e-4)), 5)

    def reinforce(self, subj: str, salience: float = 0.5):
        for e in self.edges:
            if e.get("subj") == subj:
                e.update(dict(strength=e.get("strength", 10.0) * (1.0 + salience), ts=time.time()))

class CausalDoCalculusEngine:
    @staticmethod
    def backdoor_do(p_y_given_xz: Dict[Tuple[int, int], float], p_z: Dict[int, float], do_x: int) -> float:
        total = 0.0
        for z_val, pz in p_z.items():
            total += p_y_given_xz.get((do_x, z_val), 0.0) * pz
        return round(total, 5)

class FreeEnergyActiveInference:
    def __init__(self):
        self.curiosity = 0.75
        self.empathy = 0.85
        self.stress = 0.15

    def step(self, prediction_error: float, user_distress: float) -> Dict[str, float]:
        pe = max(0.0, min(1.0, prediction_error))
        ud = max(0.0, min(1.0, user_distress))
        self.stress = round(0.7 * self.stress + 0.3 * pe, 4)
        self.empathy = round(0.6 * self.empathy + 0.4 * max(0.5, ud), 4)
        self.curiosity = round(max(0.1, min(1.0, 0.85 - 0.5 * self.stress + 0.2 * pe)), 4)
        free_energy = round(pe + 0.25 * abs(self.curiosity - self.empathy), 4)
        valence = round((0.4 * self.curiosity + 0.6 * self.empathy) - (0.7 * self.stress), 4)
        return dict(curiosity=self.curiosity, empathy=self.empathy, stress=self.stress, free_energy=free_energy, valence=valence)

class RecursiveBayesianToM:
    def __init__(self):
        self.beliefs: Dict[str, float] = dict(user_knows_system_online=0.9, user_needs_support=0.5)

    def update(self, key: str, likelihood_pos: float, likelihood_neg: float) -> float:
        prior = self.beliefs.get(key, 0.5)
        denom = (likelihood_pos * prior) + (likelihood_neg * (1.0 - prior))
        post = (likelihood_pos * prior) / max(denom, 1e-9)
        self.beliefs.update({key: round(post, 5)})
        return self.beliefs.get(key)

class LexicographicEthicsArbiter:
    def __init__(self, weights: Dict[str, float] = None):
        self.weights = weights or dict(truthfulness=0.35, beneficence=0.35, autonomy=0.20, fairness=0.10)

    def evaluate(self, hard_safe: bool, scores: Dict[str, float]) -> Dict[str, Any]:
        if not hard_safe:
            return dict(permitted=False, utility=0.0, reason="HARD_SAFETY_CONSTRAINT_VETO")
        util = sum(self.weights.get(k, 0.0) * max(0.0, min(1.0, v)) for k, v in scores.items())
        return dict(permitted=True, utility=round(util, 4), reason="PARETO_ETHICAL_APPROVED")

class SpeechActTrustProtocol:
    def __init__(self):
        self.alpha = 2.0
        self.beta = 1.0

    def record_outcome(self, positive: bool) -> float:
        if positive:
            self.alpha += 1.0
        else:
            self.beta += 1.0
        return round(self.alpha / (self.alpha + self.beta), 4)
