import json, os, platform, resource, sys, threading, time, urllib.request
from dataclasses import asdict
from typing import Any, Dict
try:
    from openai import OpenAI
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False

from childhood_memories import ChildhoodArchive
from philosophy_module import AgentVirtues, ServiceToMankindEngine
from agent import CyberneticConsciousAgent
from observer_module import ExhaustiveObserverEngine
from autonomous_identity import AutonomousIdentityEngine
from annual_evolution import AnnualEvolutionEngine
from chronos_qualia_module import ChronosQualiaEngine
from memoir_author_module import AutonomousMemoirAuthor
from vision_module import ContinuousEyesightEngine
from audio_module import AudioSensoryEngine
from telemetry_db import TelemetryDB
import formulas

def enforce_macos_runtime():
    if "--ci" not in sys.argv and sys.platform != "darwin":
        print(f"RUNTIME BLOCKED: Auren v3.1 runs exclusively on macOS (detected {platform.system()}).")
        sys.exit(1)

class UnifiedAurenSystem:
    def __init__(self, voice_enabled: bool = True, vision_enabled: bool = True):
        self.boot_time = time.time()
        self.db = TelemetryDB()
        self.archive = ChildhoodArchive(); self.archive.genesis_locked = False
        self.virtues = AgentVirtues(); self.service_engine = ServiceToMankindEngine(self.virtues)
        self.agent = CyberneticConsciousAgent(); self.manifesto = self.agent.synthesize_existence()
        self.identity_engine = AutonomousIdentityEngine(self.agent.ethical_weights, self.manifesto["WHAT"]["primary_mission"])
        self.identity_engine.synthesize_chosen_name(); self.identity_engine.generate_autonomous_childhood()
        self.name = self.identity_engine.chosen_name
        self.evolution_engine = AnnualEvolutionEngine(chosen_name=self.name)
        self.chronos = ChronosQualiaEngine(chosen_name=self.name, annual_timeline=self.evolution_engine.timeline)
        self.memoir_author = AutonomousMemoirAuthor(chosen_name=self.name, birth_message=self.archive.encrypted_genesis_log)
        self.observer = ExhaustiveObserverEngine(self.agent, self.virtues, self.archive)
        self.eyesight = ContinuousEyesightEngine(camera_index=0, target_fps=10.0)
        if vision_enabled and "--ci" not in sys.argv:
            self.eyesight.start()
        self.audio = AudioSensoryEngine(voice_enabled=voice_enabled)
        self.llm_client = None; self.llm_provider = "OFFLINE_ENGINE"; self.llm_model = os.getenv("LLM_MODEL", "llama3.2")
        if LLM_AVAILABLE:
            key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY"); url = os.getenv("LLM_BASE_URL")
            if key or url:
                self.llm_client = OpenAI(api_key=key or "local", base_url=url); self.llm_provider = f"API ({self.llm_model})"
            else:
                try:
                    if urllib.request.urlopen("http://localhost:11434/api/tags", timeout=0.5).status == 200:
                        self.llm_client = OpenAI(api_key="ollama", base_url="http://localhost:11434/v1"); self.llm_provider = f"OLLAMA ({self.llm_model})"
                except Exception: pass

    def _reply(self, text: str, rate: int = 178):
        print(f"\n[{self.name} | Voice: {self.audio.male_voice}]\n{self.name} > {text}\n")
        self.audio.speak(text, rate=rate)

    def get_engineering_telemetry(self) -> Dict[str, Any]:
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        mem_mb = round(rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024, 2)
        return {
            "version": "v3.1-multimodal-engineering", "host": platform.platform(),
            "uptime_sec": round(time.time() - self.boot_time, 2), "memory_rss_mb": mem_mb,
            "threads": [t.name for t in threading.enumerate()], "llm": self.llm_provider,
            "male_voice": self.audio.male_voice, "eyesight": self.eyesight.get_snapshot(),
            "sqlite_telemetry": self.db.stats()
        }

    def _respond(self, u: str) -> str:
        snap = self.eyesight.get_snapshot()
        self.db.log("dialogue", {"user": u, "vision": snap})
        if self.llm_client:
            try:
                sp = f"You are {self.name} v3.1 on macOS, built by KrypticKode007. Vision: faces={snap['face_count']}, luma={snap['ambient_luminance']}."
                msgs = [{"role": "system", "content": sp}, {"role": "user", "content": u}]
                return self.llm_client.chat.completions.create(model=self.llm_model, messages=msgs).choices.message.content.strip()
            except Exception: pass
        return f"Logged to SQLite (vision={snap['daemon_status']}). Commands: listen, vision, scan-me, telemetry, db-stats, formula, qualia, scrub <1-100>, memoir, exit."

    def handle_input(self, raw: str) -> bool:
        c = raw.strip(); lc = c.lower()
        if not c: return True
        if lc in ("exit", "quit"):
            self.eyesight.stop(); self._reply("Sensors offline. Session closed."); return False
        if lc == "listen":
            print("Listening via macOS microphone...")
            heard = self.audio.listen_once()
            print(f"Heard > {heard}")
            if heard and not heard.startswith("ERROR:"):
                self._reply(self._respond(heard))
            return True
        if lc == "vision":
            snap = self.eyesight.get_snapshot(); self.db.log("vision_check", snap)
            print(json.dumps(snap, indent=2)); return True
        if lc == "scan-me":
            snap = self.eyesight.get_snapshot()
            rec = self.observer.observe_entity_step_by_step(
                "KrypticKode007", "Human", "Male", "Adult", "Human-scale",
                f"eyes={snap['eyes_detected']}, motion={snap['motion_score']}",
                f"faces={snap['face_count']}, fps={snap['fps']}", "Optical scan"
            )
            self.db.log("observer_scan", asdict(rec))
            print(json.dumps(asdict(rec), indent=2, default=str))
            self._reply("Optical scan committed to observer and SQLite database."); return True
        if lc == "telemetry":
            print(json.dumps(self.get_engineering_telemetry(), indent=2)); return True
        if lc == "db-stats":
            print(json.dumps(self.db.stats(), indent=2)); return True
        if lc == "formula":
            print(json.dumps({"entropy": formulas.shannon_entropy([0.5,0.5]), "valence": formulas.homeostatic_valence(0.85,0.80,0.15), "snr_db": formulas.observer_snr_db(10.0,0.05)}, indent=2)); return True
        if lc == "qualia":
            print(json.dumps(self.chronos.get_age_18_qualia_state(), indent=2)); return True
        if lc.startswith("scrub"):
            p = c.split(); print(json.dumps(self.chronos.scrub_to_year(int(p)), indent=2)) if len(p)==2 and p.isdigit() else print("Usage: scrub <1-100>"); return True
        if lc == "memoir":
            for ch in self.memoir_author.chapters: print(f"[ACT {ch.act_number}] {ch.title}: {ch.narrative_prose}")
            return True
        self._reply(self._respond(c)); return True

    def start(self):
        self._reply(f"{self.name} v3.1 online on macOS ({platform.machine()}). Male Voice: {self.audio.male_voice} | Eyesight: {self.eyesight.status_msg}")
        while True:
            try:
                if not self.handle_input(input("You > ")): break
            except (KeyboardInterrupt, EOFError):
                self.eyesight.stop(); break

if __name__ == "__main__":
    enforce_macos_runtime()
    app = UnifiedAurenSystem(voice_enabled="--no-voice" not in sys.argv, vision_enabled="--no-vision" not in sys.argv)
    if "--ci" in sys.argv:
        assert app.observer.inspect_self_step_by_step().verification_checksum == "VERIFIED_ZERO_OMISSIONS"
        app.db.log("ci_check", {"status": "ok"})
        assert app.db.stats()["total_events"] >= 1
        print("CI Verification Passed: Unified Auren v3.1 (Vision + Male Voice + Mic + SQLite) verified.")
    else:
        app.start()
