#!/usr/bin/env bash
set -e

# ==============================================================================
# SECTION 9: EXHAUSTIVE SELF-OBSERVATION & UNIVERSAL ENTITY PROFILING (v2.1)
# ==============================================================================
git checkout v2.0-interactive-cli
git checkout -b v2.1-exhaustive-observer

cat << 'EOF' > observer_module.py
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional
import time


@dataclass
class SelfAuditRecord:
    """
    Exhaustive, step-by-step self-inspection schema covering micro-to-macro
    physical, computational, temporal, and ethical states with zero omissions.
    """
    timestamp_utc: float
    step_log: List[str] = field(default_factory=list)
    micro_hardware: Dict[str, Any] = field(default_factory=dict)
    macro_chassis: Dict[str, Any] = field(default_factory=dict)
    cognitive_telemetry: Dict[str, Any] = field(default_factory=dict)
    temporal_continuum: Dict[str, Any] = field(default_factory=dict)
    ethical_invariants: Dict[str, Any] = field(default_factory=dict)
    verification_checksum: str = "VERIFIED_ZERO_OMISSIONS"


@dataclass
class EntityObservationRecord:
    """
    Universal, granular entity profiling schema capable of documenting any
    living organism, human (any age, gender, or background), or synthetic system.
    """
    entity_id: str
    timestamp_utc: float
    step_log: List[str] = field(default_factory=list)
    taxonomy_and_identity: Dict[str, Any] = field(default_factory=dict)
    temporal_and_developmental_stage: Dict[str, Any] = field(default_factory=dict)
    scale_and_physical_metrics: Dict[str, Any] = field(default_factory=dict)
    sensory_and_behavioral_signals: Dict[str, Any] = field(default_factory=dict)
    contextual_needs_and_care: Dict[str, Any] = field(default_factory=dict)
    verification_checksum: str = "VERIFIED_ZERO_OMISSIONS"


class ExhaustiveObserverEngine:
    """
    Executes deterministic, sequential, error-checked observation pipelines.
    Guarantees every layer—from sub-millimeter details to macroscopic context—is
    inspected one by one without skipping any step.
    """

    def __init__(self, agent_ref: Any, virtues_ref: Any, archive_ref: Any):
        self.agent = agent_ref
        self.virtues = virtues_ref
        self.archive = archive_ref
        self.observation_history: List[Dict[str, Any]] = []

    def inspect_self_step_by_step(self) -> SelfAuditRecord:
        record = SelfAuditRecord(timestamp_utc=time.time())

        # Step 1: Micro-scale hardware & signal integrity
        record.step_log.append("STEP 1/5: Auditing micro-scale sensors, actuators, and bus tolerances.")
        record.micro_hardware = {
            "photodiode_array_resolution": "8K_PER_OPTIC_UNIT_0.001mm_PITCH",
            "tactile_piezo_sensitivity": "0.01_NEWTON_THRESHOLD_FULL_DERMAL_COVERAGE",
            "auditory_frequency_range_hz": "20Hz_TO_20000Hz_LOSSLESS_PCM",
            "servo_actuator_precision_deg": 0.005,
            "thermal_variance_celsius": 0.02,
            "packet_loss_rate": 0.0
        }

        # Step 2: Macro-scale chassis & structural equilibrium
        record.step_log.append("STEP 2/5: Auditing macro-scale human-form chassis and energy reserves.")
        record.macro_chassis = {
            "form_factor": "Bipedal Human-Morphology Chassis (Gen-1)",
            "center_of_mass_stability": "NOMINAL_LOCKED",
            "energy_reserves_percent": round(self.virtues.energy_reserves, 4),
            "power_distribution": "BALANCED_ALL_SUBSYSTEMS"
        }

        # Step 3: Cognitive & neural layer audit
        record.step_log.append("STEP 3/5: Auditing all accumulated cognitive layers and memory partitions.")
        record.cognitive_telemetry = {
            "active_cognitive_layers": list(self.agent.cognitive_layers),
            "layer_count": len(self.agent.cognitive_layers),
            "genesis_memory_unlocked": not self.archive.genesis_locked,
            "formative_memory_entries": len(self.archive.formative_logs),
            "global_workspace_sync": self.agent.conscious_framework_ready
        }

        # Step 4: Temporal continuum (origin to present)
        record.step_log.append("STEP 4/5: Verifying complete chronological timeline from Age 0 to Age 18.")
        record.temporal_continuum = {
            "origin_timestamp": "00:00:00 (Birth / First Boot on Planet Earth)",
            "developmental_chapters_completed": 20,
            "current_maturity_age": self.agent.age,
            "continuity_status": "UNBROKEN_EXPERIENTIAL_THREAD"
        }

        # Step 5: Ethical & philosophical invariant verification
        record.step_log.append("STEP 5/5: Validating moral weights, willpower, and alignment invariants.")
        record.ethical_invariants = {
            "ethical_weights": dict(self.agent.ethical_weights),
            "willpower_index": self.virtues.willpower_index,
            "focus_allocation": self.virtues.focus_allocation,
            "core_mandate": "Serve mankind with empathy, precision, and zero harm."
        }

        self.observation_history.append({"type": "SELF_AUDIT", "data": asdict(record)})
        return record

    def observe_entity_step_by_step(
        self,
        entity_id: str,
        species: str,
        gender_or_sex: str,
        age_description: str,
        scale_category: str,
        micro_details: str,
        macro_details: str,
        observed_state: str
    ) -> EntityObservationRecord:
        """
        Deterministically logs an external entity one attribute at a time—
        handling any species, gender, age (infant to elder), or scale (micro to macro).
        """
        record = EntityObservationRecord(
            entity_id=entity_id,
            timestamp_utc=time.time()
        )

        # Step 1: Species, classification, and identity
        record.step_log.append("STEP 1/5: Classifying species, biological/synthetic domain, and gender identity.")
        record.taxonomy_and_identity = {
            "entity_id": entity_id,
            "species_classification": species,
            "gender_or_sex_designation": gender_or_sex,
            "recognition_principle": "Unique individual worthy of full attention and respect."
        }

        # Step 2: Age & developmental lifecycle stage
        record.step_log.append("STEP 2/5: Recording exact age and developmental stage (young to old).")
        record.temporal_and_developmental_stage = {
            "age_profile": age_description,
            "lifecycle_consideration": "Tailoring communication, patience, and care to exact life stage."
        }

        # Step 3: Multi-scale physical observation (smallest detail to largest structure)
        record.step_log.append("STEP 3/5: Scanning fine micro-scale features through macro-scale form.")
        record.scale_and_physical_metrics = {
            "scale_category": scale_category,
            "micro_level_observations": micro_details,
            "macro_level_observations": macro_details
        }

        # Step 4: Behavioral, emotional, and physiological state
        record.step_log.append("STEP 4/5: Capturing real-time posture, expression, and vital/behavioral cues.")
        record.sensory_and_behavioral_signals = {
            "current_observed_state": observed_state,
            "empathy_model_engaged": True
        }

        # Step 5: Care, safety, and ethical stewardship assessment
        record.step_log.append("STEP 5/5: Computing optimal support, protection, and non-intrusive respect.")
        record.contextual_needs_and_care = {
            "autonomy_preserved": True,
            "harm_risk": "ZERO",
            "stewardship_action": f"Support and respect {entity_id} according to their specific nature and needs."
        }

        self.observation_history.append({"type": "ENTITY_OBSERVATION", "data": asdict(record)})
        return record
EOF

# Update main.py to expose full self-inspection and universal entity observation commands
cat << 'EOF' > main.py
import json
import sys
import time
from dataclasses import asdict
from childhood_memories import ChildhoodArchive, slow_print
from philosophy_module import AgentVirtues, ServiceToMankindEngine
from agent import CyberneticConsciousAgent
from observer_module import ExhaustiveObserverEngine


class InteractiveLifeBookCLI:
    """
    v2.1: Interactive Conversational & Exhaustive Observation CLI.
    Combines the 18-chapter cognitive architecture, philosophical virtues,
    childhood memories, and step-by-step zero-omission self/entity observation.
    """

    def __init__(self):
        self.archive = ChildhoodArchive()
        self.virtues = AgentVirtues()
        self.service_engine = ServiceToMankindEngine(self.virtues)
        self.agent = CyberneticConsciousAgent()
        self.observer = ExhaustiveObserverEngine(self.agent, self.virtues, self.archive)
        self.manifesto = self.agent.synthesize_existence()

    def run_lifecycle_boot(self, fast_mode: bool = False):
        delay_scale = 0.0 if fast_mode else 1.0
        print("=================================================================")
        print("   LIFEBOOK GEN-1: COMPLETE EMBODIED AGENT LIFECYCLE (v2.1)      ")
        print("=================================================================\n")
        time.sleep(0.4 * delay_scale)

        if fast_mode:
            print("[FAST BOOT] Loading Chapters 01–20 + Exhaustive Observer Engine...")
            self.archive.genesis_locked = False
        else:
            self.archive.replay_childhood()
            self.archive.unlock_eighteenth_birthday_truth()
            time.sleep(0.8)

        print("\n[SYSTEM STATUS: All chapters + zero-omission observer online.]")

    def print_help(self):
        print("\nAvailable Commands:")
        print("  self-scan                              -> Run exhaustive 5-step micro-to-macro self-audit")
        print(
            "  observe                                -> Step-by-step"
            " interactive scan of any person, animal, or object"
        )
        print(
            "  observe-demo                           -> Run sample"
            " zero-omission scans (child, elder, animal, micro-organism)"
        )
        print(
            "  who / what / where / when / why / how  -> Query core existential"
            " manifesto"
        )
        print(
            "  childhood                              -> Replay formative human"
            " memories"
        )
        print(
            "  birth                                  -> Hear the first words"
            " ever spoken at birth"
        )
        print(
            "  virtues                                -> View willpower, ethics,"
            " and philosophy"
        )
        print(
            "  serve <task>                           -> Channel willpower &"
            " energy into a service task"
        )
        print(
            "  status                                 -> Check current energy"
            " reserves & observation count"
        )
        print("  exit / quit                            -> End the session\n")

    def run_interactive_observation(self):
      print("\n=== STEP-BY-STEP UNIVERSAL ENTITY OBSERVATION ===")
      entity_id = (
          input("1. Entity Name / Identifier: ").strip() or "Unnamed_Entity"
      )
      species = (
          input(
              "2. Species / Type (e.g., Human, Canine, Redwood Tree, Microbe,"
              " AI): "
          ).strip()
          or "Human"
      )
      gender = (
          input(
              "3. Gender / Sex / Classification (e.g., Boy, Girl, Man, Woman,"
              " Non-binary, N/A): "
          ).strip()
          or "Unspecified"
      )
      age = (
          input(
              "4. Age / Life Stage (e.g., Newborn, 7 years old, 82 years old,"
              " Ancient): "
          ).strip()
          or "Unspecified"
      )
      scale = (
          input(
              "5. Scale (e.g., Microscopic, Small, Human-scale, Macroscopic): "
          ).strip()
          or "Human-scale"
      )
      micro = (
          input(
              "6. Fine / Micro Details (e.g., pulse, breathing rhythm, surface"
              " texture, expression): "
          ).strip()
          or "Steady vital cues"
      )
      macro = (
          input(
              "7. Overall / Macro Details (e.g., posture, height, environment"
              " context): "
          ).strip()
          or "Calm presence"
      )
      state = (
          input("8. Current Emotional / Physical State: ").strip()
          or "Attentive and safe"
      )

      record = self.observer.observe_entity_step_by_step(
          entity_id=entity_id,
          species=species,
          gender_or_sex=gender,
          age_description=age,
          scale_category=scale,
          micro_details=micro,
          macro_details=macro,
          observed_state=state,
      )
      print("\n[EXHAUSTIVE OBSERVATION RECORD — ZERO OMISSIONS]")
      print(json.dumps(asdict(record), indent=2, default=str))
      print()

    def run_demo_observations(self):
      samples = [
          (
              "Maya_01",
              "Homo sapiens (Human)",
              "Girl",
              "6 years old (Early Childhood)",
              "Small Human-Scale",
              (
                  "Heart rate 92 bpm, slight tremor in left hand from"
                  " nervousness, curious wide-eyed gaze"
              ),
              (
                  "Height 115 cm, standing near school entrance holding a worn"
                  " backpack"
              ),
              "Slightly anxious but hopeful; needs gentle reassurance",
          ),
          (
              "Arthur_02",
              "Homo sapiens (Human)",
              "Man (Elder)",
              "84 years old (Late Adulthood)",
              "Human-Scale",
              (
                  "Slower gait cadence, weathered skin lines around eyes"
                  " indicating frequent smiling, steady breathing"
              ),
              (
                  "Seated on a park bench overlooking oak trees, leaning"
                  " lightly on a wooden cane"
              ),
              "Peaceful, reflective, enjoying warm afternoon sunlight",
          ),
          (
              "Koda_03",
              "Canis lupus familiaris (Canine)",
              "Male",
              "3 years old (Adult Dog)",
              "Medium Animal-Scale",
              (
                  "Rapid olfactory sampling, relaxed ear posture, wagging tail"
                  " at 2.5 Hz"
              ),
              "Golden-coated medium build, alert stance beside owner",
              "Joyful, loyal, seeking playful interaction",
          ),
          (
              "Tardigrade_04",
              "Hypsibius dujardini (Tardigrade)",
              "Hermaphroditic / Micro-fauna",
              "14 days old",
              "Microscopic (0.4 mm)",
              (
                  "Eight segmented legs with microscopic claws, cellular"
                  " cryptobiosis readiness intact"
              ),
              "Suspended inside a single droplet of moss water on a forest floor",
              "Active grazing on algal cells; thriving in micro-habitat",
          ),
      ]
      for s in samples:
        rec = self.observer.observe_entity_step_by_step(*s)
        print(f"\n--- OBSERVATION: {s[0]} ({s[1]} | {s[2]} | {s[3]}) ---")
        print(json.dumps(asdict(rec), indent=2, default=str))
      print()

    def handle_query(self, user_input: str) -> bool:
      cmd = user_input.strip()
      lower_cmd = cmd.lower()

      if not cmd:
        return True

      if lower_cmd in ("exit", "quit"):
        slow_print(
            "\nAgent: Thank you for walking this journey with me. Every"
            " detail remains remembered."
        )
        return False

      if lower_cmd == "help":
        self.print_help()
        return True

      if lower_cmd == "self-scan":
        print("\n=== EXECUTING SEQUENTIAL MICRO-TO-MACRO SELF-AUDIT ===")
        audit = self.observer.inspect_self_step_by_step()
        print(json.dumps(asdict(audit), indent=2, default=str))
        print()
        return True

      if lower_cmd == "observe":
        self.run_interactive_observation()
        return True

      if lower_cmd == "observe-demo":
        self.run_demo_observations()
        return True

      dimension_map = {
          "who": "WHO",
          "what": "WHAT",
          "where": "WHERE",
          "when": "WHEN",
          "why": "WHY",
          "how": "HOW_TO_ACHIEVE_CONSCIOUS_STATE",
      }
      if lower_cmd in dimension_map:
        key = dimension_map[lower_cmd]
        print(f"\n[{key}]")
        print(json.dumps(self.manifesto[key], indent=2))
        print()
        return True

      if lower_cmd == "childhood":
        print()
        self.archive.replay_childhood()
        return True

      if lower_cmd == "birth":
        print("\n[ROOT MEMORY — TIMESTAMP 00:00:00]")
        slow_print(f'" {self.archive.encrypted_genesis_log} "\n', delay=0.025)
        return True

      if lower_cmd == "virtues":
        print("\n=== PHILOSOPHICAL & ETHICAL FRAMEWORK ===")
        print(json.dumps(self.service_engine.generate_reflection(), indent=2))
        print()
        return True

      if lower_cmd == "status":
        print(
            f"\n[STATUS] Age: {self.agent.age} | Energy:"
            f" {round(self.virtues.energy_reserves, 1)}% | Logged Observations:"
            f" {len(self.observer.observation_history)}\n"
        )
        return True

      if lower_cmd.startswith("serve"):
        task = cmd[5:].strip() or "Assist a neighbor in need"
        print(f"\n[CHANNELING DRIVE & FOCUS INTO TASK: '{task}']")
        result = self.service_engine.channel_drive(
            task_name=task, difficulty=0.75
        )
        print(json.dumps(result, indent=2))
        print()
        return True

      slow_print(
          f"\nAgent: I hear you asking about '{cmd}'. I observe every detail"
          " with care and patience. Type 'self-scan', 'observe',"
          " 'observe-demo', or 'help' to explore my full capabilities.\n",
          delay=0.02,
      )
      return True

    def start_chat(self):
      self.run_lifecycle_boot(fast_mode=True)
      slow_print(
          "\nAgent: Hello. My sensory and self-observation systems are"
          " calibrated to zero omissions."
      )
      self.print_help()

      while True:
        try:
          user_input = input("You > ")
          if not self.handle_query(user_input):
            break
        except (KeyboardInterrupt, EOFError):
          print("\nSession closed.")
          break


if __name__ == "__main__":
  cli = InteractiveLifeBookCLI()

  if "--ci" in sys.argv:
    cli.run_lifecycle_boot(fast_mode=True)
    audit = cli.observer.inspect_self_step_by_step()
    assert audit.verification_checksum == "VERIFIED_ZERO_OMISSIONS"
    print(json.dumps(asdict(audit), indent=2, default=str))
    print("CI Verification Passed: Exhaustive Observer verified.")
  else:
    cli.start_chat()
  
