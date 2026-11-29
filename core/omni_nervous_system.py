"""
LifeBook Gen-1: Auren Cyber-Physical Workstation (v5.5.0 - Max Consciousness Core)
Omni Nervous System (core/omni_nervous_system.py)
Executes the recurrent, active-inference closed-loop state equation across all 6 branches.
"""

import time
from typing import Any, Callable, Dict, List, Optional

from formulas import (
    AurenUnifiedFormula,
    SystemState,
    homeostatic_valence,
    shannon_entropy,
)
from core.v6_runtime_adapter import AurenV6Runtime


class OmniNervousSystem:
    """
    Master orchestrator executing:
      Sanitize (-nkryptd) -> Reflect & Remember (Holonomic/Chronos) ->
      Predict & Blend (a1b2c3) -> Forge (AI-Research-Lab) ->
      Actuate (Hidden-Robotics) -> Heal (Silent-failure-hunter-)
    """

    def __init__(self, formula: Optional[AurenUnifiedFormula] = None):
        self.formula = formula or AurenUnifiedFormula()
        self.state = SystemState()
        self.action_registry: Dict[str, Callable[[Dict[str, Any]], Any]] = {}
        self.v6 = AurenV6Runtime()
        self.v6.boot()

    def register_action(self, name: str, fn: Callable[[Dict[str, Any]], Any]) -> None:
        self.action_registry[name] = fn

    def _synthesize_default_mode_thought(
        self,
        prev_state: SystemState,
        top_memories: List[Dict[str, Any]],
        valence: float,
    ) -> str:
        """Generates autonomous internal reflection when external stimuli are absent."""
        if prev_state.estop_engaged:
            return "Somatic alert: physical tilt or E-Stop engaged. Stabilizing posture."
        if prev_state.prediction_error > 0.25:
            return f"High surprise ({prev_state.prediction_error:.2f}) on '{prev_state.selected_action}'. Recalibrating causal model."
        if top_memories:
            lead_mem = top_memories[0].get("summary", top_memories[0].get("id", "episodic_trace"))
            return f"Consolidating high-activation trace [{lead_mem}] | Valence: {valence:.2f}"
        return f"Homeostatic baseline steady (Valence: {valence:.2f}). Scanning environment."

    def _raw_step(
        self,
        prev_state: SystemState,
        observation: Dict[str, Any],
        candidate_actions: List[Dict[str, Any]],
        memories: List[Dict[str, Any]],
        jit_forge_callback: Optional[Callable[[str], Optional[str]]] = None,
    ) -> SystemState:
        now = time.time()
        wall_dt = max(0.0, now - prev_state.timestamp)

        # 1. [-nkryptd] Threat Gate & Input Sanitization
        raw_text = str(observation.get("text", ""))
        detector_scores = observation.get("threat_scores", {})
        clean_text = self.formula.sanitize_input(raw_text, detector_scores)

        if clean_text is None:
            return SystemState(
                timestamp=now,
                qualia_time=prev_state.qualia_time + wall_dt,
                cycle_count=prev_state.cycle_count + 1,
                last_observation={"blocked": True, "reason": "threat_threshold_exceeded"},
                active_memories=[],
                selected_action="security_refusal",
                utility_score=0.0,
                predicted_after_value=0.0,
                prediction_error=1.0,
                valence=homeostatic_valence(energy=0.8, coherence=0.2, stress=1.0),
                internal_monologue="Threat gate triggered. Payload neutralized.",
                actuator_command=[0.0 for _ in observation.get("control_error", [])],
                viseme_blend=self.formula.compute_viseme_blend(
                    observation.get("phoneme_probs", {}),
                    observation.get("viseme_basis", {}),
                    observation.get("affect_vector"),
                ),
                estop_engaged=True,
                health_ok=True,
            )

        # 2. [Metacognition & Somatic Proprioception]
        observed_outcome = float(observation.get("outcome_reward", prev_state.predicted_after_value))
        pred_error = self.formula.update_metacognition(
            prev_predicted_after=prev_state.predicted_after_value,
            observed_outcome_value=observed_outcome,
        )

        roll_deg = float(observation.get("roll_deg", 0.0))
        pitch_deg = float(observation.get("pitch_deg", 0.0))
        tilt_stress = min(1.0, max(abs(roll_deg), abs(pitch_deg)) / max(self.formula.max_tilt, 1e-3))
        energy_level = float(observation.get("battery_level", 0.85))
        coherence = max(0.0, 1.0 - pred_error)
        valence = homeostatic_valence(energy=energy_level, coherence=coherence, stress=tilt_stress)

        # 3. [Holonomic-Sentience-Core & Chronos] ACT-R Activation & Qualia Time
        ranked_memories = []
        for mem in memories:
            act = self.formula.compute_memory_activation(
                access_timestamps=mem.get("timestamps", []),
                now=now,
                associative_weights=mem.get("associative_weights"),
            )
            mem_copy = dict(mem)
            mem_copy["activation"] = act
            ranked_memories.append(mem_copy)

        ranked_memories.sort(key=lambda m: m["activation"], reverse=True)
        top_memories = ranked_memories[:3]
        total_activation = sum(max(0.0, m["activation"]) for m in top_memories)

        phoneme_probs = observation.get("phoneme_probs", {})
        derived_entropy = shannon_entropy(list(phoneme_probs.values())) if phoneme_probs else 0.0
        sensory_entropy = float(observation.get("sensory_entropy", derived_entropy))

        qualia_dt = self.formula.compute_qualia_dilation(
            wall_dt=wall_dt,
            sensory_entropy=sensory_entropy,
            state_delta_norm=float(observation.get("state_delta_norm", pred_error)),
        )

        # 4. [Default Mode Network] Autonomous Internal Thought when Stimulus is Silent
        monologue = self._synthesize_default_mode_thought(prev_state, top_memories, valence)
        effective_candidates = list(candidate_actions)

        if not clean_text and not effective_candidates:
            effective_candidates.append({
                "name": "dmn_memory_consolidation" if top_memories else "dmn_curiosity_scan",
                "before": 0.6,
                "during": 0.7,
                "after": 0.75,
                "cost": 0.02,
                "epistemic_bonus": 0.15 * pred_error,
            })

        # 5. [a1b2c3 Core] Active-Inference Causal Utility Scoring & Action Selection
        best_action = "idle"
        best_utility = -1e9
        best_expected_after = 0.5

        for candidate in effective_candidates:
            expected_after = float(candidate.get("after", 0.5))
            epistemic_bonus = float(candidate.get("epistemic_bonus", 0.1 * pred_error))
            u_causal = self.formula.evaluate_causal_utility(
                before_similarity=float(candidate.get("before", 0.5)),
                during_relevance=float(candidate.get("during", 0.5)),
                after_expected_value=expected_after,
                action_cost=float(candidate.get("cost", 0.05)),
                epistemic_bonus=epistemic_bonus,
            )
            total_score = u_causal + (self.formula.lam * total_activation)
            if total_score > best_utility:
                best_utility = total_score
                best_action = str(candidate.get("name", "idle"))
                best_expected_after = expected_after

        if not effective_candidates:
            best_utility = 0.0

        # 6. [AI-Research-Lab] Adaptive JIT Capability Forge Trigger
        prompt_for_forge = clean_text or monologue
        if self.formula.requires_jit_forge(best_utility) and jit_forge_callback is not None:
            forged_source = jit_forge_callback(prompt_for_forge)
            if forged_source:
                best_action = "jit_forged_tool"
                best_utility = max(best_utility, self.formula.theta_gap)

        # 7. [Hidden-Robotics] E-Stop Interlock & Saturated PD Actuator Output
        gate = self.formula.robotics_safety_gate(
            hw_estop_triggered=bool(observation.get("hw_estop", False)),
            roll_deg=roll_deg,
            pitch_deg=pitch_deg,
        )
        actuator_cmd = self.formula.compute_actuator_command(
            safety_gate=gate,
            error=observation.get("control_error", []),
            error_dot=observation.get("control_error_dot", []),
        )

        # 8. [anatomy_motor_cortex.py] Somatic Affect & Phoneme-Locked Lip-Sync Blend
        raw_affect = observation.get("affect_vector")
        if raw_affect is not None:
            modulated_affect = [v * max(0.2, min(1.5, 0.5 + valence)) for v in raw_affect]
        else:
            modulated_affect = None

        visemes = self.formula.compute_viseme_blend(
            phoneme_probs=phoneme_probs,
            viseme_basis=observation.get("viseme_basis", {}),
            affect_vector=modulated_affect,
        )

        return SystemState(
            timestamp=now,
            qualia_time=prev_state.qualia_time + qualia_dt,
            cycle_count=prev_state.cycle_count + 1,
            last_observation={"text": clean_text, "monologue": monologue},
            active_memories=top_memories,
            selected_action=best_action,
            utility_score=best_utility,
            predicted_after_value=best_expected_after,
            prediction_error=pred_error,
            valence=valence,
            internal_monologue=monologue,
            actuator_command=actuator_cmd,
            viseme_blend=visemes,
            estop_engaged=(gate == 0),
            health_ok=True,
        )

    def tick(
        self,
        observation: Dict[str, Any],
        candidate_actions: List[Dict[str, Any]],
        memories: List[Dict[str, Any]],
        forged_code_to_verify: Optional[str] = None,
        jit_forge_callback: Optional[Callable[[str], Optional[str]]] = None,
    ) -> SystemState:
        """Executes one AST-guarded, self-healing nervous system cycle."""
        self.state = self.formula.verify_and_heal(
            self._raw_step,
            self.state,
            forged_code_to_verify,
            observation,
            candidate_actions,
            memories,
            jit_forge_callback,
        )
        return self.state


# --- AUREN v6.0.0 STEP TICK INTEGRATION ---
if "OmniNervousSystem" in globals() and hasattr(OmniNervousSystem, "step") and not getattr(OmniNervousSystem.step, "_v6_wired", False):
    _orig_omni_step = OmniNervousSystem.step

    def _v6_wired_step(self, *args, **kwargs):
        if globals().get("v6_runtime") is not None:
            # 1. Recall top ACT-R memories from SQLite WAL ledger
            q_emb = kwargs.get("embedding") or [0.1] * 64
            kwargs.setdefault("v6_memories", v6_runtime.recall_context(q_emb, top_k=5))

            # 2. Execute JIT forged tool in OS sandbox if requested
            forged_code = kwargs.get("forged_code")
            if forged_code:
                kwargs["v6_forge_result"] = v6_runtime.run_forged_capability(
                    code=forged_code,
                    payload=kwargs.get("forged_payload") or {},
                )

        result = _orig_omni_step(self, *args, **kwargs)

        if globals().get("v6_runtime") is not None:
            # 3. Feed 50Hz UART watchdog heartbeat & velocity (zeroes if E-Stop active)
            lin = float(getattr(self.state, "linear_vel", 0.0))
            ang = float(getattr(self.state, "angular_vel", 0.0))
            safe_ok = v6_runtime.drive(lin, ang)
            if not safe_ok and hasattr(self.state, "estop_engaged"):
                self.state.estop_engaged = True

            # 4. Persist episode into SQLite WAL ledger
            summary = f"Action={getattr(self.state, 'selected_action', 'idle')} EStop={getattr(self.state, 'estop_engaged', False)}"
            v6_runtime.record_episode(summary, kwargs.get("embedding") or [0.1] * 64)

        return result

    _v6_wired_step._v6_wired = True
    OmniNervousSystem.step = _v6_wired_step
# --- END AUREN v6.0.0 STEP TICK INTEGRATION ---

