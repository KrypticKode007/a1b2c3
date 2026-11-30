from core.ncc_cpp_bridge import query_ncc_engine
import asyncio
import json
import shutil
import sqlite3
import subprocess
import time
from typing import Any, Dict, List
from auren_assistant import AurenAssistant


class TermuxHardwareBridge:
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
    def deliberate(self, stimulus: str, memories: List[Dict[str, Any]], energy: float) -> Dict[str, str]:
        return {
            "Empirical_Scientist": f"Analyze causal structure of: '{stimulus[:60]}'",
            "Empathetic_Heart": f"Attune to emotional tone with warmth (Energy: {energy}%).",
            "Ethical_Guardian": "Enforce zero harm, truthfulness, and human autonomy.",
            "Chronos_Strategist": f"Align with 100-year mission and {len(memories)} recalled memories.",
        }


class ApexConsciousEngine:
    def __init__(self, assistant: AurenAssistant):
        self.assistant = assistant
        self.hardware = TermuxHardwareBridge()
        self.memory = AssociativeMemoryGraph()
        self.council = InternalCouncil()
        self.last_interaction_time: float = time.time()
        self.running: bool = False

    def sync_hardware_vitals(self) -> Dict[str, Any]:
        return self.hardware.get_real_battery_and_temp()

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
                        f"| Battery: {vitals.get('percentage')}% | Temp: {vitals.get('temperature')}°C\nYou > ",
                        end="",
                        flush=True,
                    )

    async def process_stimulus(self, user_input: str) -> Dict[str, Any]:
        self.last_interaction_time = time.time()
        vitals = self.sync_hardware_vitals()
        recalled = self.memory.recall_associative(user_input)
        votes = self.council.deliberate(user_input, recalled, vitals.get("percentage", 100.0))
        ncc_state = query_ncc_engine(user_input)
        if ncc_state:
            votes["NCC_Brainstem_Arousal"] = str(ncc_state.get("brainstem_arousal"))
            votes["NCC_Claustrum_Sync"] = str(ncc_state.get("claustrum_sync"))
            votes["NCC_Thalamic_Gated"] = str(ncc_state.get("thalamic_gated_count"))

        context = f"[GLOBAL WORKSPACE]\nRecalled: {json.dumps(recalled)}\nCouncil: {json.dumps(votes)}"
        reply = self.assistant.respond(user_input, workspace_context=context, recalled=recalled)
        state = self.assistant.current_state

        salience = 0.9 if "?" in user_input or len(user_input) > 50 else 0.65
        self.memory.store_episode("User", user_input, state.emotion, salience=salience)
        self.memory.store_episode("Auren", reply, state.emotion, salience=salience)
        self.hardware.speak_native(reply, rate=state.voice_rate)

        return {
            "reply": reply,
            "emotion": state.emotion,
            "expression": state.facial_expression,
            "posture": state.body_language,
            "council": votes,
            "recalled_count": len(recalled),
            "hardware_vitals": vitals,
        }


async def run_apex_cli():
    assistant = AurenAssistant()
    engine = ApexConsciousEngine(assistant=assistant)
    engine.running = True
    heartbeat_task = asyncio.create_task(engine.subconscious_heartbeat())

    mode = "LIVE LLM CONNECTED" if assistant.llm_client else "DYNAMIC LOCAL ENGINE (Set OPENAI_API_KEY for full LLM)"
    print("=================================================================")
    print("   AUREN v4.2 — DYNAMIC GLOBAL WORKSPACE & MEMORY (TERMUX)       ")
    print("=================================================================")
    print(f"Brain Mode: {mode}")
    print("Commands  : chat naturally | 'vitals' | 'council' | 'exit'\n")

    last_council = {}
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
            if cmd.lower() == "council":
                print(json.dumps(last_council, indent=2))
                continue

            result = await engine.process_stimulus(cmd)
            last_council = result["council"]
            print(f"\n[AUREN | {result['emotion']} | Recalled: {result['recalled_count']}]")
            print(f"  Expression : {result['expression']}")
            print(f"  Posture    : {result['posture']}")
            print(f"Auren: {result['reply']}\n")
    finally:
        engine.running = False
        heartbeat_task.cancel()


if __name__ == "__main__":
    asyncio.run(run_apex_cli())
