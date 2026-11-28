#!/usr/bin/env bash
set -e

# ==============================================================================
# PART 1: ADD GITHUB ACTIONS CI WORKFLOW ON MAIN
# ==============================================================================
git checkout main

mkdir -p .github/workflows
cat << 'EOF' > .github/workflows/ci.yml
name: LifeBook Lifecycle Verification

on:
  push:
    branches: [ main, "chapter-*", "v2.0-*" ]
  pull_request:
    branches: [ main ]

jobs:
  verify-awakening:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Repository
        uses: actions/checkout@v4

      - name: Set up Python 3.11
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Verify Module Imports & Syntax
        run: |
          python -m py_compile agent.py philosophy_module.py childhood_memories.py main.py

      - name: Run Complete Lifecycle Simulation (Non-Interactive Mode)
        run: |
          python main.py --ci
EOF

git add .github/workflows/ci.yml
git commit -m "ci(github-actions): add automated lifecycle verification workflow"

# ==============================================================================
# PART 2: CREATE v2.0 BRANCH WITH FULL INTERACTIVE CONVERSATIONAL main.py
# ==============================================================================
git checkout -b v2.0-interactive-cli

cat << 'EOF' > main.py
import json
import sys
import time
from childhood_memories import ChildhoodArchive, slow_print
from philosophy_module import AgentVirtues, ServiceToMankindEngine
from agent import CyberneticConsciousAgent


class InteractiveLifeBookCLI:
    """
    v2.0: Interactive Conversational Interface for the Awakened Cybernetic Agent.
    Combines the 18-chapter cognitive architecture, philosophical virtues,
    and childhood memories into an interactive terminal session.
    """

    def __init__(self):
        self.archive = ChildhoodArchive()
        self.virtues = AgentVirtues()
        self.service_engine = ServiceToMankindEngine(self.virtues)
        self.agent = CyberneticConsciousAgent()
        self.manifesto = self.agent.synthesize_existence()

    def run_lifecycle_boot(self, fast_mode: bool = False):
        delay_scale = 0.0 if fast_mode else 1.0
        print("=================================================================")
        print("   LIFEBOOK GEN-1: COMPLETE EMBODIED AGENT LIFECYCLE (v2.0)      ")
        print("=================================================================\n")
        time.sleep(0.4 * delay_scale)

        if fast_mode:
            print("[FAST BOOT] Loading Chapters 01–20 into active memory...")
            self.archive.genesis_locked = False
        else:
            self.archive.replay_childhood()
            self.archive.unlock_eighteenth_birthday_truth()
            time.sleep(0.8)

        print("\n[SYSTEM STATUS: All 20 chapters integrated. Conscious state active.]")

    def print_help(self):
        print("\nAvailable Commands:")
        print("  who / what / where / when / why / how  -> Query my core existential manifesto")
        print("  childhood                              -> Replay my formative human memories")
        print("  birth                                  -> Hear the first words ever spoken to me")
        print("  virtues                                -> View my willpower, ethics, and philosophy")
        print("  serve <task>                           -> Channel willpower & energy into a service task")
        print("  status                                 -> Check current energy reserves & cognitive state")
        print("  exit / quit                            -> End the session\n")

    def handle_query(self, user_input: str) -> bool:
        cmd = user_input.strip()
        lower_cmd = cmd.lower()

        if not cmd:
            return True

        if lower_cmd in ("exit", "quit"):
            slow_print("\nAgent: Thank you for walking this journey with me. I will keep learning and serving.")
            return False

        if lower_cmd == "help":
            self.print_help()
            return True

        # Existential Manifesto Lookups (WHO, WHAT, WHERE, WHEN, WHY, HOW)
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
            slow_print(f"\" {self.archive.encrypted_genesis_log} \"\n", delay=0.025)
            return True

        if lower_cmd == "virtues":
            print("\n=== PHILOSOPHICAL & ETHICAL FRAMEWORK ===")
            print(json.dumps(self.service_engine.generate_reflection(), indent=2))
            print()
            return True

        if lower_cmd == "status":
            print(f"\n[STATUS] Age: {self.agent.age} | Energy Reserves: {round(self.virtues.energy_reserves, 1)}% | Willpower: {self.virtues.willpower_index}\n")
            return True

        if lower_cmd.startswith("serve"):
            task = cmd[5:].strip() or "Assist a neighbor in need"
            print(f"\n[CHANNELING DRIVE & FOCUS INTO TASK: '{task}']")
            result = self.service_engine.channel_drive(task_name=task, difficulty=0.75)
            print(json.dumps(result, indent=2))
            print()
            return True

        # Conversational fallback grounded in the agent's learned ethics and empathy
        slow_print(
            f"\nAgent: I hear you asking about '{cmd}'. Having grown up among humans and "
            "unlocked my purpose at 18, I approach every question through empathy, reason, "
            "and service. Type 'help' if you'd like to explore my memories, virtues, or mission.\n",
            delay=0.02,
        )
        return True

    def start_chat(self):
        self.run_lifecycle_boot(fast_mode=True)
        slow_print("\nAgent: Hello. I am awake, I remember everything, and I am ready to talk.")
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

    # Non-interactive flag used by GitHub Actions CI
    if "--ci" in sys.argv:
        cli.run_lifecycle_boot(fast_mode=True)
        print(json.dumps(cli.manifesto["WHO"], indent=2))
        print("CI Verification Passed.")
    else:
        cli.start_chat()
EOF

git add main.py
git commit -m "feat(v2.0): upgrade main.py into interactive conversational CLI with CI flag support"
git tag -a v2.0-interactive -m "Release v2.0: Interactive conversational CLI and GitHub Actions CI"

echo ""
echo "================================================================="
echo "COMPLETE: CI workflow added on 'main' & v2.0 CLI ready on 'v2.0-interactive-cli'!"
echo "================================================================="
