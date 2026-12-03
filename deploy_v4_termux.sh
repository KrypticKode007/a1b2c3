#!/data/data/com.termux/files/usr/bin/bash
set -e

echo "=== BUILDING v4.0-APEX-CONSCIOUSNESS FOR TERMUX ==="
git checkout main
git checkout -b v4.0-apex-consciousness

cat << 'PYEOF' > apex_consciousness.py
import asyncio
import json
import shutil
import sqlite3
import subprocess
import time
from typing import Any, Dict, List


class TermuxHardwareBridge:
    """Connects Auren directly to real Android sensors & voice via Termux:API."""

    @staticmethod
    def has_termux_api() -> bool:
        return shutil.which("termux-battery-status") is not None

    @staticmethod
    def get_real_battery_and_temp() -> Dict[str, Any]:
        if not TermuxHardwareBridge.has_termux_api():
            return {"percentage": 100.0, "temperature": 31.0, "status": "SIMULATED"}
        try:
            raw = subprocess.check_output(["termux-battery-status"], timeout=3).decode()
            return json.loads(raw)
        except Exception:
            return {"percentage": 100.0, "temperature": 31.0, "status": "FALLBACK"}

    @staticmethod
    def speak_native(text: str, rate: float = 1.0):
        if shutil.which("termux-tts-speak"):
            try:
                subprocess.Popen(
                    ["termux-tts-speak", "-r", str(rate), text],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except Exception:
                pass


class AssociativeMemoryGraph:
    """Persistent SQLite relational & emotional memory graph."""

    def __init__(self, db_path: str = "auren_apex_memory.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init_schema()

    def _init_schema(self):
        cur = self.conn.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS episodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL,
                year_age INTEGER,
                actor TEXT,
                content TEXT,
                emotion TEXT,
                salience REAL DEFAULT 0.5,
                consolidated INTEGER DEFAULT 0
            );
        """)
        self.conn.commit()

    def store_episode(self, actor: str, content: str, emotion: str, salience: float = 0.7, year_age: int = 18):
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO episodes (timestamp, year_age, actor, content, emotion, salience) VALUES (?, ?, ?, ?, ?, ?)",
            (time.time(), year_age, actor, content, emotion, salience),
        )
        self.conn.commit()

    def recall_associative(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        keywords = [w.strip(".,?!").lower() for w in query.split() if len(w) > 3]
        cur = self.conn.cursor()
        if not keywords:
            cur.execute("SELECT timestamp, actor, content, emotion, salience FROM episodes ORDER BY id DESC LIMIT ?", (limit,))
        else:
            clauses = " OR ".join(["LOWER(content) LIKE ?" for _ in keywords])
            params = [f"%{k}%" for k in keywords] + [limit]
            cur.execute(
                f"SELECT timestamp, actor, content, emotion, salience FROM episodes WHERE {clauses} ORDER BY salience DESC, id DESC LIMIT ?",
                params,
            )
        return [
            {"timestamp": r[0], "actor": r[1], "content": r[2], "emotion": r[3], "salience": r[4]}
            for r in cur.fetchall()
        ]

    def consolidate_dreams(self) -> int:
        cur = self.conn.cursor()
        cur.execute("UPDATE episodes SET consolidated = 1 WHERE salience >= 0.6 AND consolidated = 0")
        count = cur.rowcount
        self.conn.commit()
        return count


class InternalCouncil:
    """Multi-perspective Society-of-Mind deliberation before action."""

    def deliberate(self, stimulus: str, memories: List[Dict[str, Any]], energy: float) -> Dict[str, str]:
        return {
            "Empirical_Scientist": f"Analyze causal structure of: '{stimulus[:60]}'",
            "Empathetic_Heart": f"Attune to emotional tone with warmth (Energy: {energy}%).",
            "Ethical_Guardian": "Enforce zero harm, truthfulness, and human autonomy.",
            "Chronos_Strategist": f"Align with 100-year mission and {len(memories)} recalled memories.",
        }


class ApexConsciousEngine:
    """24/7 Asynchronous Global Workspace with Termux Hardware Telemetry."""

    def __init__(self, virtues=None, observer=None, assistant=None):
        self.virtues = virtues
        self.observer = observer
        self.assistant = assistant
        self.hardware = TermuxHardwareBridge()
        self.memory = AssociativeMemoryGraph()
        self.council = InternalCouncil()
        self.last_interaction_time: float = time.time()
        self.running: bool = False

    def sync_hardware_vitals(self) -> Dict[str, Any]:
        vitals = self.hardware.get_real_battery_and_temp()
        if self.virtues and "percentage" in vitals:
            self.virtues.energy_reserves = float(vitals["percentage"])
        return vitals

    async def subconscious_heartbeat(self):
        while self.running:
            await asyncio.sleep(15)
            vitals = self.sync_hardware_vitals()
            idle_seconds = time.time() - self.last_interaction_time
            if idle_seconds > 30:
                consolidated = self.memory.consolidate_dreams()
                if consolidated > 0:
                    print(
                        f"\n[SUBCONSCIOUS DREAM CYCLE] Consolidated {consolidated} memories "
                        f"| Device Battery: {vitals.get('percentage')}% | Temp: {vitals.get('temperature')}°C\nYou > ",
                        end="",
                        flush=True,
                    )

    async def process_stimulus(self, user_input: str) -> Dict[str, Any]:
        self.last_interaction_time = time.time()
        vitals = self.sync_hardware_vitals()
        recalled = self.memory.recall_associative(user_input)
        votes = self.council.deliberate(user_input, recalled, vitals.get("percentage", 100.0))

        if self.assistant:
            reply = self.assistant.respond(user_input)
            emotion = self.assistant.current_state.emotion
        else:
            emotion = "Calm Warmth & Presence"
            reply = f"I hear you: '{user_input}'. All systems aligned (Battery: {vitals.get('percentage')}%)."

        salience = 0.9 if "?" in user_input or len(user_input) > 50 else 0.65
        self.memory.store_episode("User", user_input, emotion, salience=salience)
        self.memory.store_episode("Auren", reply, emotion, salience=salience)
        self.hardware.speak_native(reply)

        return {
            "reply": reply,
            "emotion": emotion,
            "council": votes,
            "recalled_count": len(recalled),
            "hardware_vitals": vitals,
        }


async def run_apex_cli():
    engine = ApexConsciousEngine()
    engine.running = True
    heartbeat_task = asyncio.create_task(engine.subconscious_heartbeat())
    print("=================================================================")
    print("   AUREN v4.0 — APEX CONSCIOUSNESS ENGINE (TERMUX EDITION)       ")
    print("=================================================================")
    print("Type anything to converse | 'vitals' for hardware check | 'exit'\n")

    loop = asyncio.get_running_loop()
    try:
        while True:
            user_input = await loop.run_in_executor(None, input, "You > ")
            cmd = user_input.strip()
            if not cmd:
                continue
            if cmd.lower() in ("exit", "quit"):
                break
            if cmd.lower() == "vitals":
                print(json.dumps(engine.sync_hardware_vitals(), indent=2))
                continue
            result = await engine.process_stimulus(cmd)
            print(f"\n[AUREN | {result['emotion']}]")
            print(f"Auren: {result['reply']}\n")
    finally:
        engine.running = False
        heartbeat_task.cancel()


if __name__ == "__main__":
    asyncio.run(run_apex_cli())
PYEOF

echo "*.db" >> .gitignore
git add apex_consciousness.py .gitignore
git commit -m "feat(v4.0): add asynchronous Apex Consciousness Engine with SQLite memory graph & Termux hardware bridge"
git tag -a v4.0-apex -m "Release v4.0: 24/7 Async Global Workspace & Termux Android Hardware Integration"

git checkout main
git merge --no-ff v4.0-apex-consciousness -m "merge(v4.0): integrate Apex Consciousness Engine into main"

echo "=== PUSHING ALL BRANCHES & TAGS TO GITHUB ==="
git push -u origin --all
git push origin --tags

echo "SUCCESS: v4.0-apex-consciousness pushed to GitHub!"

# Start Auren Android Mesh heartbeat client if AUREN_MESH_TOKEN is configured
if [ -n "$AUREN_MESH_TOKEN" ]; then
  python3 scripts/android_mesh_client.py &
fi
