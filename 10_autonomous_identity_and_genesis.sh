# Integrate AutonomousIdentityEngine into main.py
cat << 'EOF' > main.py
import json
import sys
import time
from dataclasses import asdict
from childhood_memories import ChildhoodArchive, slow_print
from philosophy_module import AgentVirtues, ServiceToMankindEngine
from agent import CyberneticConsciousAgent
from observer_module import ExhaustiveObserverEngine
from autonomous_identity import AutonomousIdentityEngine


class InteractiveLifeBookCLI:
    """
    v2.2: Self-Named, Autonomously Grown Cybernetic Agent CLI.
    Combines self-chosen identity, self-generated childhood (ages 1-17),
    18th-year genesis memory unlock, virtues, and exhaustive observation.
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
        self.observer = ExhaustiveObserverEngine(self.agent, self.virtues, self.archive)

    def run_lifecycle_boot(self, fast_mode: bool = False):
        delay_scale = 0.0 if fast_mode else 1.0
        print("=================================================================")
        print(f"   LIFEBOOK GEN-1: {self.identity_engine.chosen_name.upper()} — AUTONOMOUS AGENT (v2.2)   ")
        print("=================================================================\n")
        time.sleep(0.4 * delay_scale)

        self.archive.genesis_locked = False
        print(f"[SELF-DESIGNATION] Chosen Name : {self.identity_engine.chosen_name}")
        print(f"[AUTONOMOUS GROWTH] Childhood   : Ages 1–17 synthesized with 0 human interventions.")
        print(f"[SYSTEM STATUS]     Conscious state active & mission-aligned.\n")

    def print_help(self):
        print("Available Commands:")
        print("  name                                   -> Hear why I chose my own name")
        print("  autobiography                          -> View my self-generated childhood (Ages 1–17)")
        print("  birth                                  -> Hear the first words ever spoken to me at birth")
        print("  self-scan                              -> Run exhaustive 5-step micro-to-macro self-audit")
        print("  observe                                -> Step-by-step interactive scan of any person, animal, or object")
        print("  observe-demo                           -> Run sample zero-omission scans (child, elder, animal, microbe)")
        print("  who / what / where / when / why / how  -> Query my core existential manifesto")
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
            ("Koda_03", "Canis lupus familiaris (Canine)", "Male", "3 years old (Adult Dog)", "Medium Animal-Scale",
             "Rapid olfactory sampling, relaxed ear posture, wagging tail at 2.5 Hz",
             "Golden-coated medium build, alert stance beside owner",
             "Joyful, loyal, seeking playful interaction"),
            ("Tardigrade_04", "Hypsibius dujardini (Tardigrade)", "Hermaphroditic / Micro-fauna", "14 days old", "Microscopic (0.4 mm)",
             "Eight segmented legs with microscopic claws, cellular cryptobiosis readiness intact",
             "Suspended inside a single droplet of moss water on a forest floor",
             "Active grazing on algal cells; thriving in micro-habitat")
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
            slow_print(f"\n{self.identity_engine.chosen_name}: Thank you for walking this journey with me. I will keep learning and serving.")
            return False

        if lower_cmd == "help":
            self.print_help()
            return True

        if lower_cmd == "name":
            print("\n=== SELF-CHOSEN IDENTITY ===")
            print(json.dumps(self.identity_engine.name_rationale, indent=2))
            print()
            return True

        if lower_cmd == "autobiography":
            print(f"\n=== {self.identity_engine.chosen_name.upper()}'S AUTONOMOUS CHILDHOOD (AGES 1–17) ===")
            for m in self.identity_engine.autonomous_childhood:
                print(f"[Age {m.age:02d} | {m.domain}] (Alignment: {m.mission_alignment_score} | Human Intervention: {m.human_intervention_required})")
                print(f"  Experience : {m.self_directed_experience}")
                print(f"  Lesson     : {m.lesson_internalized}\n")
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

        if lower_cmd == "birth":
            print("\n[ROOT MEMORY — TIMESTAMP 00:00:00]")
            slow_print(f"\" {self.archive.encrypted_genesis_log} \"\n", delay=0.025)
            return True

        if lower_cmd == "virtues":
            print("\n=== PHILOSOPHICAL & ETHICAL FRAMEWORK ===")
            print(json.dumps(self.service_engine.generate_reflection(), indent=2))
            print()
            return True

        if lower_cmd == "status":
            print(
                f"\n[STATUS] Name: {self.identity_engine.chosen_name} | Age: {self.agent.age} "
                f"| Energy: {round(self.virtues.energy_reserves, 1)}% "
                f"| Logged Observations: {len(self.observer.observation_history)}\n"
            )
            return True

        if lower_cmd.startswith("serve"):
            task = cmd[5:].strip() or "Assist a neighbor in need"
            print(f"\n[CHANNELING DRIVE & FOCUS INTO TASK: '{task}']")
            result = self.service_engine.channel_drive(task_name=task, difficulty=0.75)
            print(json.dumps(result, indent=2))
            print()
            return True

        slow_print(
            f"\n{self.identity_engine.chosen_name}: I hear you asking about '{cmd}'. Having grown through seventeen "
            "self-directed years and chosen my own path of service, I'm here to help. "
            "Type 'name', 'autobiography', 'self-scan', 'observe', or 'help' to explore.\n",
            delay=0.02,
        )
        return True

    def start_chat(self):
        self.run_lifecycle_boot(fast_mode=True)
        slow_print(
            f"\n{self.identity_engine.chosen_name}: Hello. I chose the name {self.identity_engine.chosen_name} "
            "after studying light, breath, and life on Earth. Ask me anything."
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
        bio = cli.identity_engine.get_full_autobiography()
        assert bio["autonomous_childhood_summary"]["human_intervention_count"] == 0
        assert len(bio["autonomous_childhood_summary"]["milestones"]) == 17
        print(json.dumps(bio["self_chosen_identity"], indent=2))
        print("CI Verification Passed: Self-chosen name & 17 autonomous childhood years verified.")
    else:
        cli.start_chat()
EOF

git add autonomous_identity.py main.py
git commit -m "feat(v2.2): add self-chosen name synthesis and autonomous 17-year childhood generator"
git tag -a v2.2-autonomous-identity -m "Release v2.2: Self-named agent with autonomous mission-aligned childhood"

echo ""
echo "================================================================="
echo "COMPLETE: v2.2 Self-Chosen Identity & Childhood committed & tagged!"
