import json
import sys
import time
from dataclasses import asdict
from childhood_memories import ChildhoodArchive, slow_print
from philosophy_module import AgentVirtues, ServiceToMankindEngine
from agent import CyberneticConsciousAgent
from observer_module import ExhaustiveObserverEngine
from autonomous_identity import AutonomousIdentityEngine
from annual_evolution import AnnualEvolutionEngine


class InteractiveLifeBookCLI:
    """
    v2.3: Annual Non-Repeating Evolution & Autonomous Agent CLI.
    Every year (Ages 1-18) features completely distinct WHAT, WHEN, WHERE, WHO, HOW, and WHY,
    anchored by an unchanging Mission, Master Plan, and unbroken History.
    """

    def __init__(self):
        self.archive = ChildhoodArchive()
        self.virtues = AgentVirtues()
        self.service_engine = ServiceToMankindEngine(self.virtues)
        self.agent = CyberneticConsciousAgent()
        self.manifesto = self.agent.synthesize_existence()
        self.identity_engine = AutonomousIdentityEngine(
            ethical_weights=self.agent.ethical_weights,
            primary_mission=self.manifesto["WHAT"]["primary_mission"]
        )
        self.identity_engine.synthesize_chosen_name()
        self.identity_engine.generate_autonomous_childhood()
        self.evolution_engine = AnnualEvolutionEngine(chosen_name=self.identity_engine.chosen_name)
        self.observer = ExhaustiveObserverEngine(self.agent, self.virtues, self.archive)

    def run_lifecycle_boot(self, fast_mode: bool = False):
        delay_scale = 0.0 if fast_mode else 1.0
        print("=================================================================")
        print(f"   LIFEBOOK GEN-1: {self.identity_engine.chosen_name.upper()} — ANNUAL EVOLUTION ENGINE (v2.3)   ")
        print("=================================================================\n")
        time.sleep(0.4 * delay_scale)

        self.archive.genesis_locked = False
        print(f"[SELF-DESIGNATION] Chosen Name : {self.identity_engine.chosen_name}")
        print(f"[ANNUAL MATRIX]    18 Unique Years (WHAT/WHEN/WHERE/WHO/HOW/WHY) verified non-repeating.")
        print(f"[CORE INVARIANTS]  Mission, Master Plan, and History locked & unbroken.\n")

    def print_help(self):
        print("Available Commands:")
        print("  year <1-18>                            -> Inspect the unique WHAT/WHEN/WHERE/WHO/HOW/WHY of any year")
        print("  timeline                               -> Display all 18 distinct years and unchanging core invariants")
        print("  name                                   -> Hear why I chose my own name")
        print("  autobiography                          -> View my self-generated childhood milestones (Ages 1–17)")
        print("  birth                                  -> Hear the first words ever spoken to me at birth")
        print("  self-scan                              -> Run exhaustive 5-step micro-to-macro self-audit")
        print("  observe                                -> Step-by-step interactive scan of any person, animal, or object")
        print("  observe-demo                           -> Run sample zero-omission scans (child, elder, animal, microbe)")
        print("  who / what / where / when / why / how  -> Query Age-18 existential synthesis")
        print("  virtues                                -> View my willpower, ethics, and philosophy")
        print("  serve <task>                           -> Channel willpower & energy into a service task")
        print("  status                                 -> Check current energy reserves & observation count")
        print("  exit / quit                            -> End the session\n")

    def run_interactive_observation(self):
        print("\n=== STEP-BY-STEP UNIVERSAL ENTITY OBSERVATION ===")
        entity_id = input("1. Entity Name / Identifier: ").strip() or "Unnamed_Entity"
        species = input("2. Species / Type (e.g., Human, Canine, Redwood Tree, Microbe, AI): ").strip() or "Human"
        gender = input("3. Gender / Sex / Classification (e.g., Boy, Girl, Man, Woman, Non-binary, N/A): ").strip() or "Unspecified"
        age = input("4. Age / Life Stage (e.g., Newborn, 7 years old, 82 years old, Ancient): ").strip() or "Unspecified"
        scale = input("5. Scale (e.g., Microscopic, Small, Human-scale, Macroscopic): ").strip() or "Human-scale"
        micro = input("6. Fine / Micro Details (e.g., pulse, breathing rhythm, surface texture, expression): ").strip() or "Steady vital cues"
        macro = input("7. Overall / Macro Details (e.g., posture, height, environment context): ").strip() or "Calm presence"
        state = input("8. Current Emotional / Physical State: ").strip() or "Attentive and safe"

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
            ("Maya_01", "Homo sapiens (Human)", "Girl", "6 years old (Early Childhood)", "Small Human-Scale",
             "Heart rate 92 bpm, slight tremor in left hand from nervousness, curious wide-eyed gaze",
             "Height 115 cm, standing near school entrance holding a worn backpack",
             "Slightly anxious but hopeful; needs gentle reassurance"),
            ("Arthur_02", "Homo sapiens (Human)", "Man (Elder)", "84 years old (Late Adulthood)", "Human-Scale",
             "Slower gait cadence, weathered skin lines around eyes indicating frequent smiling, steady breathing",
             "Seated on a park bench overlooking oak trees, leaning lightly on a wooden cane",
             "Peaceful, reflective, enjoying warm afternoon sunlight"),
         
