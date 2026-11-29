"""
LifeBook Gen-1: Auren Cyber-Physical Workstation (v5.5.0 - Max Consciousness Core)
Unified Mathematical Backbone (formulas.py)
Governs all 6 ecosystem branches under one recurrent, active-inference transition.
"""

import ast
import math
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass
class SystemState:
    timestamp: float = field(default_factory=time.time)
    qualia_time: float = 0.0
    cycle_count: int = 0
    last_observation: Dict[str, Any] = field(default_factory=dict)
    active_memories: List[Dict[str, Any]] = field(default_factory=list)
    selected_action: Optional[str] = None
    utility_score: float = 0.0
    predicted_after_value: float = 0.5
    prediction_error: float = 0.0
    valence: float = 0.5
    internal_monologue: str = ""
    actuator_command: List[float] = field(default_factory=list)
    viseme_blend: List[float] = field(default_factory=list)
    estop_engaged: bool = False
    health_ok: bool = True


class AurenUnifiedFormula:
    """
    Master mathematical engine binding:
      1. -nkryptd (Security & Threat Gate)
      2. Holonomic-Sentience-Core & Chronos Qualia (ACT-R Memory + Subjective Time)
      3. a1b2c3 Core (Active-Inference Causal Utility + Somatic Affect Lip-Sync)
      4. AI-Research-Lab (Adaptive JIT Capability Forge Trigger)
      5. Hidden-Robotics (StrongBox E-Stop Interlock + Saturated PD UART Control)
      6. Silent-failure-hunter- (AST & Invariant Self-Healing Rollback)
    """

    def __init__(
        self,
        decay_rate: float = 0.5,
        memory_weight: float = 0.35,
        security_threshold: float = 0.75,
        capability_gap_threshold: float = 0.60,
        max_safe_tilt_deg: float = 35.0,
    ):
        self.d = decay_rate
        self.lam = memory_weight
        self.tau_sec = security_threshold
        self.theta_gap = capability_gap_threshold
        self.max_tilt = max_safe_tilt_deg

    # 1. [-nkryptd] Threat Gate & Input Sanitization: Phi_sec(r_t)
    def sanitize_input(
        self,
        raw_input: str,
        detector_scores: Dict[str, float],
        detector_weights: Optional[Dict[str, float]] = None,
    ) -> Optional[str]:
        if not detector_scores:
            return raw_input.strip()

        if detector_weights:
            weighted_risk = sum(
                detector_weights.get(k, 1.0) * v for k, v in detector_scores.items()
            ) / max(sum(detector_weights.values()), 1e-6)
        else:
            weighted_risk = sum(detector_scores.values()) / len(detector_scores)

        if weighted_risk >= self.tau_sec:
            return None
        return raw_input.strip()

    # 2A. [Holonomic-Sentience-Core] ACT-R Memory Activation: A_i(t)
    def compute_memory_activation(
        self,
        access_timestamps: List[float],
        now: float,
        associative_weights: Optional[List[float]] = None,
        noise: float = 0.0,
    ) -> float:
        if not access_timestamps:
            return 0.0
        recency_sum = sum(
            max(now - ts, 1e-3) ** (-self.d) for ts in access_timestamps
        )
        base_activation = math.log(recency_sum)
        context_boost = sum(associative_weights) if associative_weights else 0.0
        return base_activation + context_boost + noise

    # 2B. [chronos_qualia_module.py] Subjective Time Dilation: Delta_tau_qualia
    def compute_qualia_dilation(
        self,
        wall_dt: float,
        sensory_entropy: float,
        state_delta_norm: float,
        alpha: float = 0.25,
        beta: float = 0.15,
    ) -> float:
        dilation_factor = 1.0 + (alpha * max(0.0, sensory_entropy)) + (beta * max(0.0, state_delta_norm))
        return max(0.0, wall_dt) * dilation_factor

    # 2C. [Metacognition] Active Inference Prediction Error & Hyperparameter Tuning
    def update_metacognition(
        self,
        prev_predicted_after: float,
        observed_outcome_value: float,
        learning_rate: float = 0.05,
    ) -> float:
        error = abs(observed_outcome_value - prev_predicted_after)
        if error > 0.25:
            self.theta_gap = min(0.85, self.theta_gap + (learning_rate * error))
            self.lam = max(0.15, self.lam - (learning_rate * 0.5 * error))
        else:
            self.theta_gap = max(0.45, self.theta_gap - (learning_rate * 0.25))
            self.lam = min(0.60, self.lam + (learning_rate * 0.25))
        return round(error, 4)

    # 3A. [temporal_causal_cortex.py] Before -> During -> After Causal Utility: U_causal(a)
    def evaluate_causal_utility(
        self,
        before_similarity: float,
        during_relevance: float,
        after_expected_value: float,
        action_cost: float = 0.05,
        weights: Tuple[float, float, float] = (0.25, 0.35, 0.40),
        epistemic_bonus: float = 0.0,
    ) -> float:
        w1, w2, w3 = weights
        causal_gain = (
            (w1 * before_similarity)
            + (w2 * during_relevance)
            + (w3 * after_expected_value)
            + epistemic_bonus
        )
        return causal_gain - action_cost

    # 3B. [anatomy_motor_cortex.py] Phoneme-Locked Lip-Sync & Somatic Affect Blend: b(t)
    def compute_viseme_blend(
        self,
        phoneme_probs: Dict[str, float],
        viseme_basis: Dict[str, List[float]],
        affect_vector: Optional[List[float]] = None,
        gamma: float = 0.30,
    ) -> List[float]:
        if not viseme_basis:
            return affect_vector or []

        dim = len(next(iter(viseme_basis.values())))
        blended = [0.0] * dim

        for phoneme, prob in phoneme_probs.items():
            basis = viseme_basis.get(phoneme)
            if basis and len(basis) == dim:
                for i in range(dim):
                    blended[i] += prob * basis[i]

        if affect_vector and len(affect_vector) == dim:
            for i in range(dim):
                blended[i] += gamma * affect_vector[i]

        return blended

    # 4. [AI-Research-Lab] JIT Capability Forge Trigger: F_JIT
    def requires_jit_forge(self, best_utility: float) -> bool:
        return best_utility < self.theta_gap

    # 5A. [Hidden-Robotics] StrongBox Hardware E-Stop & Tilt Interlock: G_E-Stop
    def robotics_safety_gate(
        self,
        hw_estop_triggered: bool,
        roll_deg: float,
        pitch_deg: float,
    ) -> int:
        if hw_estop_triggered:
            return 0
        if abs(roll_deg) > self.max_tilt or abs(pitch_deg) > self.max_tilt:
            return 0
        return 1

    # 5B. [Hidden-Robotics] Saturated PD COBS UART / ROS 2 Actuator Command: u_t
    def compute_actuator_command(
        self,
        safety_gate: int,
        error: List[float],
        error_dot: List[float],
        kp: float = 1.2,
        kd: float = 0.15,
        u_max: float = 1.0,
    ) -> List[float]:
        if safety_gate == 0:
            return [0.0 for _ in error]

        commands = []
        for e, ed in zip(error, error_dot):
            raw_u = (kp * e) + (kd * ed)
            saturated_u = max(-u_max, min(u_max, raw_u))
            commands.append(saturated_u)
        return commands

    # 6. [Silent-failure-hunter-] AST & State Invariant Self-Healing Guard: I_AST
    def verify_and_heal(
        self,
        transition_fn: Callable[..., SystemState],
        prev_state: SystemState,
        forged_code: Optional[str] = None,
        *args: Any,
        **kwargs: Any,
    ) -> SystemState:
        try:
            if forged_code is not None:
                tree = ast.parse(forged_code)
                for node in ast.walk(tree):
                    if isinstance(node, ast.ExceptHandler):
                        if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                            raise SyntaxError("Swallowed exception (except: pass) blocked by AST guard.")

            next_state = transition_fn(prev_state, *args, **kwargs)

            if math.isnan(next_state.utility_score) or math.isinf(next_state.utility_score):
                raise ValueError("Invalid utility_score invariant detected.")

            next_state.health_ok = True
            return next_state

        except Exception:
            prev_state.estop_engaged = True
            prev_state.actuator_command = [0.0 for _ in prev_state.actuator_command]
            prev_state.health_ok = False
            return prev_state


def shannon_entropy(probs: List[float]) -> float:
    total = sum(p for p in probs if p > 0)
    if total <= 0:
        return 0.0
    norm = [p / total for p in probs if p > 0]
    return -sum(p * math.log2(p) for p in norm)


def homeostatic_valence(energy: float, coherence: float, stress: float) -> float:
    return round((0.5 * energy) + (0.5 * coherence) - (0.4 * stress), 4)


def observer_snr_db(signal_power: float, noise_power: float) -> float:
    ratio = max(signal_power, 1e-12) / max(noise_power, 1e-12)
    return round(10.0 * math.log10(ratio), 4)
