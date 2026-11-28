"""
LifeBook Gen-1: Auren Cyber-Physical Workstation (v5.4.0)
Omni Nervous System (core/omni_nervous_system.py)
Executes the unified closed-loop state equation across all 6 branches.
"""

import time
from typing import Any, Callable, Dict, List, Optional

from formulas import AurenUnifiedFormula, SystemState


class OmniNervousSystem:
    """
    Master orchestrator executing:
      Sanitize (-nkryptd) -> Remember (Holonomic/Chronos) ->
      Predict & Blend (a1b2c3) -> Forge (AI-Research-Lab) ->
      Actuate (Hidden-Robotics) -> Heal (Silent-failure-hunter-)
    """

    def __init__(self, formula: Optional[AurenUnifiedFormula] = None):
        self.formula = formula or AurenUnifiedFormula()
        self.state = SystemState()
        self.action_registry: Dict[str, Callable[[Dict[str, Any]], Any]] = {}

    def register_action(self, name: str, fn: Callable[[Dict[str, Any]], Any]) -> None:
        self.action_registry[name] = fn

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
                last_observation={"blocked": True, "reason": "threat_threshold_exceeded"},
                active_memories=[],
                selected_action="security_refusal",
                utility_score=0.0,
                actuator_command=[0.0 for _ in observation.get("control_error", [])],
                viseme_blend=self.formula.compute_viseme_blend(
                    observation.get("phoneme_probs", {}),
                    observation.get("viseme_basis", {}),
                    observation.get("affect_vector"),
                ),
                estop_engaged=True,
                health_ok=True,
            )

        # 2. [Holonomic-Sentience-Core & Chronos] ACT-R Activation & Qualia Time
        ranked_memories = []
        total_activation = 0.0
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

        qualia_dt = self.formula.compute_qualia_dilation(
            wall_dt=wall_dt,
            sensory_entropy=float(observation.get("sensory_entropy", 0.0)),
            state_delta_norm=float(observation.get("state_delta_norm", 0.0)),
        )

        # 3. [a1b2c3 Core] Causal Utility Scoring & Action Selection
        best_action = "idle"
        best_utility = -1e9

        for candidate in candidate_actions:
            u_causal = self.formula.evaluate_causal_utility(
                before_similarity=float(candidate.get("before", 0.5)),
                during_relevance=float(candidate.get("during", 0.5)),
                after_expected_value=float(candidate.get("after", 0.5)),
                action_cost=float(candidate.get("cost", 0.05)),
            )
            total_score = u_causal + (self.formula.lam * total_activation)
            if total_score > best_utility:
                best_utility = total_score
                best_action = str(candidate.get("name", "idle"))

        if not candidate_actions:
            best_utility = 0.0

        # 4. [AI-Research-Lab] JIT Capability Forge Trigger
        if self.formula.requires_jit_forge(best_utility) and jit_forge_callback is not None:
            forged_source = jit_forge_callback(clean_text)
            if forged_source:
                best_action = "jit_forged_tool"
                best_utility = max(best_utility, self.formula.theta_gap)

        # 5. [Hidden-Robotics] E-Stop Interlock & Saturated PD Actuator Output
        gate = self.formula.robotics_safety_gate(
            hw_estop_triggered=bool(observation.get("hw_estop", False)),
            roll_deg=float(observation.get("roll_deg", 0.0)),
            pitch_deg=float(observation.get("pitch_deg", 0.0)),
        )
        actuator_cmd = self.formula.compute_actuator_command(
            safety_gate=gate,
            error=observation.get("control_error", []),
            error_dot=observation.get("control_error_dot", []),
        )

        # 6. [anatomy_motor_cortex.py] Phoneme-Locked Lip-Sync Blend
        visemes = self.formula.compute_viseme_blend(
            phoneme_probs=observation.get("phoneme_probs", {}),
            viseme_basis=observation.get("viseme_basis", {}),
            affect_vector=observation.get("affect_vector"),
        )

        return SystemState(
            timestamp=now,
            qualia_time=prev_state.qualia_time + qualia_dt,
            last_observation={"text": clean_text},
            active_memories=top_memories,
            selected_action=best_action,
            utility_score=best_utility,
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
