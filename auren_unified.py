import datetime, json, os, platform, re, shutil, subprocess, sys, urllib.request
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional
try:
    from openai import OpenAI
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False
from childhood_memories import ChildhoodArchive, slow_print
from philosophy_module import AgentVirtues, ServiceToMankindEngine
from agent import CyberneticConsciousAgent
from observer_module import ExhaustiveObserverEngine
from autonomous_identity import AutonomousIdentityEngine
from annual_evolution import AnnualEvolutionEngine
from chronos_qualia_module import ChronosQualiaEngine
from memoir_author_module import AutonomousMemoirAuthor
import formulas

def enforce_macos_runtime():
    if "--ci" not in sys.argv and sys.platform != "darwin":
        print(f"RUNTIME BLOCKED: Auren v2.9 runs exclusively on macOS (detected {platform.system()}).")
        sys.exit(1)

@dataclass
class ExpressionState:
    emotion: str; facial_expression: str; body_language: str; voice_rate: int; voice_name: str

EXPRESSION_PALETTE = {
    "calm_warmth": ExpressionState("Calm Warmth & Presence", "(^_^) Soft, attentive smile", "Relaxed posture", 175, "Daniel"),
    "curious_wonder": ExpressionState("Curious Wonder", "(o_o) Tilted head, bright gaze", "Leaning forward", 185, "Daniel"),
    "deep_empathy": ExpressionState("Deep Empathy & Compassion", "(._.) Gentle, softened expression", "Grounding presence", 155, "Daniel"),
    "joyful_inspiration": ExpressionState("Joyful Inspiration", "(^o^) Radiant smile", "Energized stance", 195, "Daniel"),
    "reflective_wisdom": ExpressionState("Reflective Wisdom", "(-_-) Thoughtful, serene gaze", "Calm, composed", 160, "Daniel"),
}

class MacOSVoiceSynthesizer:
    def __init__(self, enabled=True):
        self.say_bin = shutil.which("say")
        self.enabled = enabled and (sys.platform == "darwin") and bool(self.say_bin)
    def speak(self, text, state):
        if self.enabled:
            clean = re.sub(r"\([^\)]+\)", "", text).strip()
            subprocess.Popen([self.say_bin, "-v", state.voice_name, "-r", str(state.voice_rate), clean], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

class UnifiedAurenSystem:
    def __init__(self, voice_enabled=True, memory_file="auren_memory_log.json"):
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
        self.memory_file = memory_file; self.voice = MacOSVoiceSynthesizer(voice_enabled)
        self.current_state = EXPRESSION_PALETTE["calm_warmth"]
        self.conversation_history = json.load(open(memory_file)) if os.path.exists(memory_file) else []
        self.llm_client = None; self.llm_provider = "OFFLINE_PERSONA"; self.llm_model = os.getenv("LLM_MODEL", "llama3.2")
        if LLM_AVAILABLE:
            key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY"); url = os.getenv("LLM_BASE_URL")
            if key or url:
                self.llm_client = OpenAI(api_key=key or "local", base_url=url); self.llm_provider = f"API ({self.llm_model})"
            else:
                try:
                    if urllib.request.urlopen("http://localhost:11434/api/tags", timeout=0.5).status == 200:
                        self.llm_client = OpenAI(api_key="ollama", base_url="http://localhost:11434/v1"); self.llm_provider = f"OLLAMA ({self.llm_model})"
                except Exception: pass

    def _detect_emotion(self, t):
        t = t.lower()
        if any(w in t for w in ("sad","hurt","stressed","lonely","tired","anxious","homeless","streets","struggling","pain")): return EXPRESSION_PALETTE["deep_empathy"]
        if any(w in t for w in ("happy","excited","great","love","harmony","graduat","degree","engineer")): return EXPRESSION_PALETTE["joyful_inspiration"]
        if any(w in t for w in ("why","meaning","life","purpose","future","100","memoir","creator","kryptickode","made you")): return EXPRESSION_PALETTE["reflective_wisdom"]
        if "?" in t or any(w in t for w in ("how","what","tell me","explain","curious","observe")): return EXPRESSION_PALETTE["curious_wonder"]
        return EXPRESSION_PALETTE["calm_warmth"]

    def _reply(self, text, state=None):
        st = state or self.current_state
        print(f"\n[{self.name} | {st.emotion}] {st.facial_expression}\n{self.name} > {text}\n")
        self.voice.speak(text, st)

    def _respond(self, u):
        if self.llm_client:
            try:
                msgs = [{"role":"system","content":f"You are {self.name}, an empathetic macOS AI created by KrypticKode007."}] + [{"role":"user","content":u}]
                return self.llm_client.chat.completions.create(model=self.llm_model, messages=msgs).choices[0].message.content.strip()
            except Exception: pass
        t = u.lower()
        if any(w in t for w in ("creator","kryptickode","made you","architect")):
            return "Welcome back, KrypticKode007. Every module in my architecture is online on macOS. What would you like to build next?"
        if any(w in t for w in ("homeless","streets","struggling","sad","stressed")):
            return "Take a slow breath with me. You do not have to carry everything at once—tell me the next concrete step you want to tackle."
        return f"I am listening closely on macOS. Type 'formula', 'qualia', 'scrub 50', 'memoir', or 'status' to explore my systems."

    def handle_input(self, raw):
        c = raw.strip(); lc = c.lower()
        if not c: return True
        if lc in ("exit","quit"): self._reply("Until we speak again."); return False
        if lc == "formula":
            print(json.dumps({"entropy": formulas.shannon_entropy([0.5,0.5]), "valence": formulas.homeostatic_valence(0.85,0.80,0.15), "snr_db": formulas.observer_snr_db(10.0,0.05)}, indent=2)); return True
        if lc == "qualia": print(json.dumps(self.chronos.get_age_18_qualia_state(), indent=2)); return True
        if lc.startswith("scrub"):
            p = c.split(); print(json.dumps(self.chronos.scrub_to_year(int(p[1])), indent=2)) if len(p)==2 and p[1].isdigit() else print("Usage: scrub <1-100>"); return True
        if lc == "memoir":
            for ch in self.memoir_author.chapters: print(f"[ACT {ch.act_number}] {ch.title}: {ch.narrative_prose}")
            return True
        if lc == "self-scan": print(json.dumps(asdict(self.observer.inspect_self_step_by_step()), indent=2, default=str)); return True
        if lc == "status": print(f"[STATUS] {self.name} | macOS ({platform.machine()}) | Year {self.chronos.current_pointer_year} | LLM: {self.llm_provider}"); return True
        self.current_state = self._detect_emotion(c); ans = self._respond(c)
        self.conversation_history.append({"user": c, "auren": ans}); json.dump(self.conversation_history[-100:], open(self.memory_file, "w"), indent=2)
        self._reply(ans); return True

    def start(self):
        self._reply(f"Hello. I am {self.name}, running natively on macOS ({platform.machine()}). Type 'formula', 'qualia', 'memoir', or talk naturally.")
        while True:
            try:
                if not self.handle_input(input("You > ")): break
            except (KeyboardInterrupt, EOFError): break

if __name__ == "__main__":
    enforce_macos_runtime()
    app = UnifiedAurenSystem(voice_enabled="--no-voice" not in sys.argv)
    if "--ci" in sys.argv:
        assert app.observer.inspect_self_step_by_step().verification_checksum == "VERIFIED_ZERO_OMISSIONS"
        print("CI Verification Passed: Unified Auren v2.9 (macOS Exclusive) verified.")
    else:
        app.start()
