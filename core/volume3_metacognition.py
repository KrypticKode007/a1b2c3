import math
import threading
import time
import uuid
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
    PRODUCERS = frozenset({
        "dialogue", "memory", "self_model", "vision", "planner", "safety",
        "prediction", "conflict", "surprise",
    })

    def __init__(self):
        self.last_winner: Dict[str, Any] = dict()
        self.last_competition: List[Dict[str, Any]] = []
        self._pending_signals: List[Dict[str, Any]] = []
        self._max_pending_signals = 128
        self._lock = threading.Lock()
        self._competition_lock = threading.Lock()

    @staticmethod
    def _unit(value: Any, name: str) -> float:
        numeric = float(value)
        if not math.isfinite(numeric):
            raise ValueError(f"{name} must be finite")
        return min(1.0, max(0.0, numeric))

    def submit_signal(
        self,
        producer: str,
        payload: Dict[str, Any],
        *,
        confidence: float = 0.5,
        urgency: float = 0.0,
        relevance: float = 0.0,
        novelty: float = 0.0,
        prediction_error: float = 0.0,
        conflict: float = 0.0,
        surprise: float = 0.0,
        safety_override: bool = False,
        evidence: Any = None,
        source_ref: str | None = None,
    ) -> Dict[str, Any]:
        if not isinstance(producer, str):
            raise TypeError("Workspace signal producer must be a string")
        registered = producer in self.PRODUCERS
        if not isinstance(payload, dict):
            raise TypeError("Workspace signal payload must be a dictionary")
        if safety_override and producer != "safety":
            raise ValueError("Only the registered safety producer may request an override")
        evidence_payload = evidence if evidence is not None else payload.get("evidence")
        evidence_status = "provided" if evidence_payload is not None or payload.get("method") is not None else "unavailable"
        signal_source_ref = str(source_ref).strip() if source_ref and str(source_ref).strip() else "direct_adapter_call"
        signal = {
            "signal_id": uuid.uuid4().hex,
            "module": producer if registered else "unknown",
            "producer": producer if registered else "unknown",
            "signal_type": producer if registered else "unknown",
            "provenance": "registered_adapter" if registered else "unknown",
            "source_ref": signal_source_ref if registered else "unregistered_origin",
            "evidence_status": evidence_status if registered else "unknown",
            "evidence": dict(evidence_payload) if isinstance(evidence_payload, dict) else (
                evidence_payload if evidence_payload is not None else None
            ),
            "timestamp": time.time(),
            "confidence": self._unit(confidence, "confidence") if registered else 0.0,
            "urgency": self._unit(urgency, "urgency"),
            "relevance": self._unit(relevance, "relevance"),
            "novelty": self._unit(novelty, "novelty"),
            "prediction_error": self._unit(prediction_error, "prediction_error"),
            "conflict": self._unit(conflict, "conflict"),
            "surprise": self._unit(surprise, "surprise"),
            "payload": dict(payload),
            "safety_override": bool(safety_override and registered),
        }
        with self._lock:
            if len(self._pending_signals) >= self._max_pending_signals and not signal["safety_override"]:
                raise RuntimeError("Workspace signal queue is full; run a competition cycle before submitting more")
            self._pending_signals.append(signal)
        return dict(signal)

    @staticmethod
    def _salience(signal: Dict[str, Any]) -> float:
        if signal.get("provenance") == "unknown":
            return 0.0
        return round(
            0.18 * signal["urgency"]
            + 0.18 * signal["relevance"]
            + 0.10 * signal["novelty"]
            + 0.14 * signal["confidence"]
            + 0.20 * signal["prediction_error"]
            + 0.10 * signal["conflict"]
            + 0.10 * signal["surprise"],
            4,
        )

    @staticmethod
    def _legacy_signal(candidate: Dict[str, Any]) -> Dict[str, Any]:
        module = candidate.get("module", "unknown")
        registered = isinstance(module, str) and (
            module in GlobalWorkspaceBroadcast.PRODUCERS or module == "ethics"
        )
        return {
            "signal_id": f"legacy-{uuid.uuid4().hex}",
            "module": module if registered else "unknown",
            "producer": module if registered else "unknown",
            "signal_type": candidate.get("signal_type", module) if registered else "unknown",
            "provenance": "legacy_call" if registered else "unknown",
            "source_ref": candidate.get("source_ref", "legacy_call"),
            "evidence_status": candidate.get("evidence_status", "provided" if registered else "unknown"),
            "evidence": candidate.get("evidence"),
            "timestamp": time.time(),
            "confidence": 0.5,
            "urgency": min(1.0, max(0.0, float(candidate.get("urgency", 0.0)))),
            "relevance": min(1.0, max(0.0, float(candidate.get("relevance", 0.0)))),
            "novelty": min(1.0, max(0.0, float(candidate.get("novelty", 0.0)))),
            "prediction_error": 0.0,
            "conflict": 0.0,
            "surprise": 0.0,
            "payload": candidate.get("payload", dict()),
            "safety_override": bool(candidate.get("safety_override") and module == "ethics"),
        }

    def compete(
        self,
        coalitions: Tuple[Dict[str, Any], ...] = (),
        preferred_winner: str | None = None,
    ) -> Dict[str, Any]:
        with self._competition_lock:
            return self._compete_once(coalitions, preferred_winner)

    def _compete_once(
        self,
        coalitions: Tuple[Dict[str, Any], ...],
        preferred_winner: str | None,
    ) -> Dict[str, Any]:
        with self._lock:
            candidates = self._pending_signals + [self._legacy_signal(c) for c in coalitions]
            self._pending_signals = []

        if not candidates:
            winner = dict(module="none", salience=0.0, payload=dict(), provenance="none")
            with self._lock:
                self.last_winner = winner
                self.last_competition = []
            return dict(winner)

        for candidate in candidates:
            candidate["salience"] = 1.0 if candidate["safety_override"] else self._salience(candidate)
            candidate["eligible"] = candidate["provenance"] != "unknown" or candidate["safety_override"]

        safety = next((c for c in candidates if c["safety_override"]), None)
        pinned = next((
            c for c in candidates
            if preferred_winner and preferred_winner in (c["module"], c["producer"])
            and c["eligible"] and not c["safety_override"]
        ), None)
        eligible = [c for c in candidates if c["eligible"] and not c["safety_override"]]
        winner = safety or pinned or max(eligible, key=lambda c: c["salience"], default=None)
        if winner is None:
            winner = dict(module="none", salience=0.0, payload=dict(), provenance="none")
        scored = [dict(candidate) for candidate in candidates]
        with self._lock:
            self.last_competition = scored
            self.last_winner = dict(winner)
        return dict(winner)

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            pending_count = len(self._pending_signals)
            return {
                "focus": dict(self.last_winner),
                "competition": [dict(item) for item in self.last_competition],
                "pending_signal_count": pending_count,
            }

    def evaluate_attention_modes(
        self,
        scenarios: Tuple[Dict[str, Any], ...],
        *,
        repetitions: int = 1,
    ) -> Dict[str, Any]:
        """Compare normal routing against a baseline and a deliberately redirected focus.

        This is an offline software benchmark, not evidence of consciousness or real-world
        decision quality. Results describe how routing changes candidate selection.
        """
        if repetitions < 1:
            raise ValueError("repetitions must be at least 1")

        mode_results: Dict[str, List[Dict[str, Any]]] = {
            "routing_enabled": [],
            "routing_disabled": [],
            "routing_redirected": [],
        }

        for scenario in scenarios:
            if not isinstance(scenario, dict):
                raise TypeError("Each attention benchmark scenario must be a dictionary")
            expected = scenario.get("expected")
            redirect = scenario.get("redirect")
            baseline = scenario.get("baseline", "dialogue")
            candidates = scenario.get("candidates", ())
            if not isinstance(candidates, (tuple, list)):
                raise TypeError("Scenario candidates must be a tuple or list")

            for _ in range(repetitions):
                for mode in mode_results:
                    with self._lock:
                        self._pending_signals = []

                    if mode != "routing_disabled":
                        for candidate in candidates:
                            if not isinstance(candidate, dict):
                                raise TypeError("Each candidate must be a dictionary")
                            producer = candidate["producer"]
                            payload = candidate.get("payload", {})
                            metrics = {
                                key: candidate[key]
                                for key in (
                                    "confidence", "urgency", "relevance", "novelty",
                                    "prediction_error", "conflict", "surprise",
                                    "safety_override", "evidence", "source_ref",
                                )
                                if key in candidate
                            }
                            self.submit_signal(producer, payload, **metrics)
                        preferred = redirect if mode == "routing_redirected" and redirect else None
                        winner = self.compete(preferred_winner=preferred)
                        selected = winner.get("producer", winner.get("module", "none"))
                        unknown_won = selected == "unknown"
                    else:
                        selected = baseline
                        unknown_won = False

                    mode_results[mode].append({
                        "scenario": scenario.get("name", "unnamed"),
                        "expected": expected,
                        "selected": selected,
                        "correct": bool(expected is not None and selected == expected),
                        "unknown_won": unknown_won,
                    })

        def summarize(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
            total = len(rows) or 1
            selected_per_scenario: Dict[str, set[str]] = {}
            for row in rows:
                selected_per_scenario.setdefault(row["scenario"], set()).add(row["selected"])
            accuracy = sum(1 for row in rows if row["correct"]) / total
            consistency = sum(
                1.0 if len(selected) == 1 else 0.0
                for selected in selected_per_scenario.values()
            ) / (len(selected_per_scenario) or 1)
            unknown_count = sum(1 for row in rows if row["unknown_won"])
            return {
                "accuracy": round(accuracy, 4),
                "consistency": round(consistency, 4),
                "unknown_wins": unknown_count,
                "case_count": len(rows),
            }

        routing = summarize(mode_results["routing_enabled"])
        disabled = summarize(mode_results["routing_disabled"])
        redirected = summarize(mode_results["routing_redirected"])
        return {
            "routing_enabled": routing,
            "routing_disabled": disabled,
            "routing_redirected": redirected,
            "causal_routing_lift": round(routing["accuracy"] - disabled["accuracy"], 4),
            "redirect_effect": round(redirected["accuracy"] - routing["accuracy"], 4),
            "disclaimer": (
                "Offline selection metrics only; they do not establish consciousness, "
                "subjective experience, or real-world decision safety."
            ),
            "case_results": mode_results,
        }
