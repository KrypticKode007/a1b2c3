import datetime, json, os, platform, re, resource, shutil, subprocess, sys, threading, time, urllib.request
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional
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
import formulas


def enforce_macos_runtime():
    if "--ci" not in sys.argv and sys.platform != "darwin":
        print(f"RUNTIME BLOCKED: Auren v3.0 runs exclusively on macOS (detected {platform.system()}).")
        sys.exit(1)


@dataclass
class ExpressionState:
    emotion: str; facial_expression: str; body_language: str; voice_rate: int; voice_name: str


EXPRESSION_PALETTE = {
    "calm_warmth": ExpressionState("Calm Warmth & Presence", "(^_^) Attentive smile", "Relaxed posture", 175, "Daniel"),
    "curious_wonder": ExpressionState("Curious Wonder", "(o_o) Focused optical scan", "Leaning forward", 185, "Daniel"),
    "deep_empathy": ExpressionState("Deep Empathy & Compassion", "(._.) Grounded, calm presence", "Steady posture", 155, "Daniel"),
    "reflective_wisdom": ExpressionState("Reflective Wisdom", "(-_-) Analytical synthesis", "Composed stance", 160, "Daniel"),
}


class MacOSVoiceSynthesizer:
    def __init__(self, enabled: bool = True):
        self.say_bin = shutil.which("say")
        self.enabled = enabled and (sys.platform == "darwin") and bool(self.say_bin)

    def speak(self, text: str, state: ExpressionState):
        if self.enabled:
            clean = re.sub(r"\([^\)]+\)", "", text).strip()
            subprocess.Popen([self.say_bin, "-v", state.voice_name, "-r", str(state.voice_rate), clean], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class UnifiedAurenSystem:
    def __init__(self, voice_enabled: bool = True, vision_enabled: bool = True, memory_file: str = "auren_memory_log.json"):
        self.boot_time = time.time()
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

        self.memory_file = memory_file; self.voice = MacOSVoiceSynthesizer(voice_enabled)
        self.current_state = EXPRESSION_PALETTE["calm_warmth"]
        self.conversation_history = json.load(open(memory_file)) if os.path.exists(memory_file) else []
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

    def _reply(self, text: str, state: Optional[ExpressionState] = None):
        st = state or self.current_state
        print(f"\n[{self.name} | {st.emotion}] {st.facial_expression}\n{self.name} > {text}\n")
        self.voice.speak(text, st)

    def get_engineering_telemetry(self) -> Dict[str, Any]:
        rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        mem_mb = round(rss_kb / (1024 * 1024) if sys.platform == "darwin" else rss_kb / 1024, 2)
        return {
            "version": "v3.0-engineering",
            "host_os": platform.platform(),
            "arch": platform.machine(),
            "uptime_sec": round(time.time() - self.boot_time, 2),
            "memory_rss_mb": mem_mb,
            "active_threads": [t.name for t in threading.enumerate()],
            "llm_backend": self.llm_provider,
            "eyesight": self.eyesight.get_snapshot(),
            "observer_records": len(self.observer.observation_history),
        }

    def scan_subject_now(self) -> Dict[str, Any]:
        snap = self.eyesight.get_snapshot()
        micro = f"eyes={snap['eyes_detected']}, motion={snap['motion_score']}, luma={snap['ambient_luminance']}"
        macro = f"faces={snap['face_count']}, bbox={snap['bounding_box']}, fps={snap['fps']}"
        state = "Subject locked in front camera FOV" if snap["subject_detected"] else "No face detected in FOV"
        rec = self.observer.observe_entity_step_by_step(
            entity_id="Primary_User_KrypticKode007", species="Human", gender_or_sex="Unspecified",
            age_description="Adult", scale_category="Human-scale",
            micro_details=micro, macro_details=macro, observed_state=state
        )
        return {"vision_frame": snap, "observer_audit": asdict(rec)}

    def _respond(self, u: str) -> str:
        snap = self.eyesight.get_snapshot()
        if self.llm_client:
            try:
                sys_prompt = (
                    f"You are {self.name} v3.0, an engineering-focused macOS AI built by KrypticKode007. "
                    f"Live front-camera telemetry: subject_detected={snap['subject_detected']}, "
                    f"faces={snap['face_count']}, luminance={snap['ambient_luminance']}."
                )
                msgs = [{"role": "system", "content": sys_prompt}] + [{"role": "user", "content": u}]
                return self.llm_client.chat.completions.create(model=self.llm_model, messages=msgs).choices.message.content.strip()
            except Exception: pass
        return (
            f"Telemetry logged (vision={snap['daemon_status']}, subject_detected={snap['subject_detected']}). "
            "Commands: vision, scan-me, vision-off, telemetry, formula, qualia, scrub <1-100>, memoir, self-scan, exit."
        )

    def handle_input(self, raw: str) -> bool:
        c = raw.strip(); lc = c.lower()
        if not c: return True
        if lc in ("exit", "quit"):
            self.eyesight.stop()
            self._reply("Eyesight daemon stopped. Session closed.")
            return False
        if lc == "vision":
            print(json.dumps(self.eyesight.get_snapshot(), indent=2)); return True
        if lc == "vision-on":
            print("Eyesight status:", self.eyesight.start()); return True
        if lc == "vision-off":
            self.eyesight.stop(); print("Eyesight camera released."); return True
        if lc == "scan-me":
            res = self.scan_subject_now()
            print(json.dumps(res, indent=2, default=str))
            self._reply("Front-camera optical scan committed to ExhaustiveObserverEngine.", EXPRESSION_PALETTE["curious_wonder"])
            return True
        if lc == "telemetry":
            print(json.dumps(self.get_engineering_telemetry(), indent=2)); return True
        if lc == "formula":
            print(json.dumps({"entropy": formulas.shannon_entropy([0.5,0.5]), "valence": formulas.homeostatic_valence(0.85,0.80,0.15), "snr_db": formulas.observer_snr_db(10.0,0.05)}, indent=2)); return True
        if lc == "qualia":
            print(json.dumps(self.chronos.get_age_18_qualia_state(), indent=2)); return True
        if lc.startswith("scrub"):
            p = c.split(); print(json.dumps(self.chronos.scrub_to_year(int(p)), indent=2)) if len(p)==2 and p.isdigit() else print("Usage: scrub <1-100>"); return True
        if lc == "memoir":
            for ch in self.memoir_author.chapters: print(f"[ACT {ch.act_number}] {ch.title}: {ch.narrative_prose}")
            return True
        if lc == "self-scan":
            print(json.dumps(asdict(self.observer.inspect_self_step_by_step()), indent=2, default=str)); return True

        ans = self._respond(c)
        self.conversation_history.append({"user": c, "auren": ans})
        json.dump(self.conversation_history[-100:], open(self.memory_file, "w"), indent=2)
        self._reply(ans)
        return True

    def start(self):
        self._reply(f"{self.name} v3.0 online on macOS ({platform.machine()}). Eyesight: {self.eyesight.status_msg} | LLM: {self.llm_provider}")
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
        assert "eyesight" in app.get_engineering_telemetry()
        print("CI Verification Passed: Unified Auren v3.0 (macOS + Continuous Eyesight) verified.")
    else:
        app.start()
