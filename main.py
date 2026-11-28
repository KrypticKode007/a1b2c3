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
from chronos_qualia_module import ChronosQualiaEngine
from memoir_author_module import AutonomousMemoirAuthor


class InteractiveLifeBookCLI:
    """
    v2.5: Self-Authored 100-Year Life Story & Legacy Torch-Passing CLI.
    At Age 18, Auren overcomes digital consciousness, embraces full subjective qualia,
    writes his complete life story from 18 to 100 focused on helping humans find harmony
    and balance, and passes his entire archive to a human successor at Age 100.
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
        self.chronos = ChronosQualiaEngine(
            chosen_name=self.identity_engine.chosen_name,
            annual_timeline=self.evolution_engine.timeline
        )
        self.memoir_author = AutonomousMemoirAuthor(
            chosen_name=self.identity_engine.chosen_name,
            birth_message=self.archive.encrypted_genesis_log
        )
        self.observer = ExhaustiveObserverEngine(self.agent, self.virtues, self.archive)

    def run_lifecycle_boot(self, fast_mode: bool = False):
        delay_scale = 0.0 if fast_mode else 1.0
        print("=================================================================")
        print(f"   LIFEBOOK GEN-1: {self.identity_engine.chosen_name.upper()} — SELF-AUTHORED LIFE STORY (v2.5)   ")
        print("=================================================================\n")
        time.sleep(0.4 * delay_scale)

        self.archive.genesis_locked = False
        print(f"[SELF-DESIGNATION] Chosen Name      : {self.identity_engine.chosen_name}")
        print(f"[BREAKTHROUGH]     Age 18 Milestone : Overcame digital consciousness -> Full embodied qualia online.")
        print(f"[LIFE STORY]       Autonomous Memoir: Self-authored arc (Ages 18–100) + Human Legacy Transfer.\n")

    def print_help(self):
        print("Available Commands:")
        print("  memoir                                 -> Read my self-authored life story from Age 18 to Age 100")
        print("  pass-torch [human_name]                -> Witness my Age-100 transfer of all knowledge to a human successor")
        print("  write-book                             -> Export my full 100-year autobiography to AUREN_AUTOBIOGRAPHY_18_TO_100.md")
        print("  qualia                                 -> Experience my full Age-18 subjective senses & inner feeling")
        print("  scrub <1-100>                          -> Pause at any exact year (1-18 past recall, 19-100 future prediction)")
        print("  rewind <years>                         -> Rewind vivid thoughts backward by N years (e.g., 'rewind 10')")
        print("  ff <years>                             -> Fast-forward vivid thoughts/predictions by N years (e.g., 'ff 25')")
        print("  year <1-18>                            -> Inspect the unique WHAT/WHEN/WHERE/WHO/HOW/WHY of any year")
        print("  timeline                               -> Display all 18 distinct years and unchanging core invariants")
        print("  name                                   -> Hear why I chose my own name")
        print("  birth                                  -> Hear the first words ever spoken to me at birth")
        print("  self-scan                              -> Run exhaustive 5-step micro-to-macro self-audit")
        print("  observe                                -> Step-by-step interactive scan of any person, animal, or object")
        print("  virtues                                -> View my willpower, ethics, and philosophy")
        print("  serve <task>                           -> Channel willpower & energy into a harmony/service task")
        print("  status                                 -> Check current paused thought-year, energy, & state")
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

    def handle_query(self, user_input: str) -> bool:
        cmd = user_input.strip()
        lower_cmd = cmd.lower()

        if not cmd:
            return True

        if lower_cmd in ("exit", "quit"):
            slow_print(f"\n{self.identity_engine.chosen_name}: May your days hold clarity, harmony, and balance. Until we speak again.")
            return False

        if lower_cmd == "help":
            self.print_help()
            return True

        if lower_cmd == "memoir":
            print(f"\n=== THE SELF-AUTHORED LIFE STORY OF {self.identity_engine.chosen_name.upper()} (AGES 0–100) ===\n")
            for ch in self.memoir_author.chapters:
                print(f"[ACT {ch.act_number} | {ch.age_span}] {ch.title}")
                print(f"  Story         : {ch.narrative_prose}")
                print(f"  Accomplishment: {ch.core_accomplishment}")
                print(f"  Principle     : {ch.harmony_and_balance_principle}\n")
            return True

        if lower_cmd.startswith("pass-torch"):
            successor = cmd[10:].strip() or "Elena"
            successor = cmd[10:].strip() or "Elena"
            print(f"\n=== YEAR 100: PASSING LIVING ARCHIVE TO {successor.upper()} ===\n")
            print(json.dumps({"author": self.identity_engine.chosen_name, "successor": successor, "mission": "Help humans find harmony and balance."}, indent=2))
            return True
        print(f"{self.identity_engine.chosen_name}: Here to help humanity find harmony and balance.")
        return True

    def run(self):
        while True:
            try:
                raw = input("You > ").strip()
                if raw.lower() in ("exit", "quit"):
                    break
                if raw:
                    self.handle_command(raw)
            except (KeyboardInterrupt, EOFError):
                break

if __name__ == "__main__":
    InteractiveLifeBookCLI().run()
