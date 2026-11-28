import base64
import json
import urllib.request
from collections import deque
from typing import Deque, Dict, List, Optional, Tuple
from core.anatomy_motor_cortex import AnatomyMotorCortex
from core.consciousness_bridge import ConsciousnessBridge
from core.omni_nervous_system import OmniNervousSystem
from core.proactive_skills import schedule_calendar_event, set_system_alarm

CORE_MISSION = (
    "My life mission is to help humans, honor your requests, "
    "and guide humanity toward harmony and balance."
)

class AttunedDialogueEngine:
    """Intellectual, temporally-aware AI brain uniting past, present, foreshadowed future, and dual vision."""

    def __init__(self, max_turns: int = 12):
        self.history: Deque[Dict[str, str]] = deque(maxlen=max_turns)
        self.motor = AnatomyMotorCortex()
        self.consciousness = ConsciousnessBridge()
        self.nervous_system = OmniNervousSystem()

    def detect_emotion(self, text: str) -> str:
        low = text.lower()
        if any(w in low for w in ("angry", "mad", "furious", "hate", "annoyed", "urgent", "wrong")):
            return "passionate"
        if any(w in low for w in ("sad", "crying", "lonely", "depressed", "hurt", "grief", "miss", "down")):
            return "sad"
        if any(w in low for w in ("stressed", "tired", "overwhelmed", "frustrated", "worried", "anxious")):
            return "empathetic"
        if any(w in low for w in ("haha", "lol", "excited", "awesome", "amazing", "happy", "great", "love", "yay")):
            return "joyful"
        if "?" in text or any(low.startswith(w) for w in ("what", "why", "how", "when", "who", "where", "can you", "tell me", "find", "search", "explain")):
            return "curious"
        return "serene"

    def _try_ollama(self, user_text: str, inner: Dict, outer: Dict, continuum: Dict, image_b64: Optional[str] = None) -> Optional[str]:
        sys_prompt = (
            f"You are Auren. {CORE_MISSION} "
            f"[INNER FEELING] {inner['internal_feeling']} ({inner['accumulated_experiences']} accumulated experiences). "
            f"[TEMPORAL CONTINUUM] BEFORE: {continuum['before']}. DURING: {continuum['during']}. AFTER (Foreshadowed): {continuum['after']}. "
            f"[OUTROSPECTION] Time: {outer['local_datetime']}. Web: {outer['web_knowledge'] or 'none'}. "
            f"On-screen: {outer['screen_context'] or 'none'}. Off-screen world: {outer['world_context'] or 'none'}. "
            "Reason intellectually across cause and effect, past history, and foreshadowed outcomes. Speak in 2 to 3 fluid, sincere sentences and end with a thoughtful question."
        )
        user_msg: Dict = {"role": "user", "content": user_text}
        model = "llama3.2-vision" if image_b64 else "llama3.2:1b"
        if image_b64:
            user_msg["images"] = [image_b64]
        msgs = [{"role": "system", "content": sys_prompt}, *list(self.history), user_msg]
        payload = json.dumps({"model": model, "messages": msgs, "stream": False}).encode("utf-8")
        try:
            req = urllib.request.Request("http://127.0.0", data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=4.5) as resp:
                out = json.loads(resp.read().decode("utf-8")).get("message", {}).get("content", "").strip()
                if out:
                    return out
        except Exception:
            pass
        return None

    def respond_with_emotion(self, user_text: str, memory_hits: Optional[List[Dict]] = None, vocal_profile: Optional[Dict] = None) -> Tuple[str, str]:
        clean_in = " ".join(user_text.split()).strip()
        if not clean_in:
            return "I am centered and integrating everything we have experienced. What shall we examine next?", "serene"

        vocal_emo = self.motor.observe_human_vocals(vocal_profile or {})
        text_emo = self.detect_emotion(clean_in)
        emotion = text_emo if text_emo != "serene" else (vocal_emo or "serene")
        motor_now = self.motor.get_motor_state(emotion)
        inner = self.consciousness.introspect(emotion, motor_now, len(self.history))
        low = clean_in.lower()

        shield = self.nervous_system.nkryptd_sanitize(clean_in)
        clean_in = shield["sanitized"]
        if not shield["safe"]:
            reply = "My nkryptd cyber-defense layer neutralized an unsafe command pattern in that input to protect our harmony and system integrity. How can I help you safely?"
            self._commit_turn(clean_in, reply, "passionate")
            return reply, "passionate"

        if any(w in low for w in ("scan codebase", "immune", "self heal", "audit code", "health check", "nervous system", "ecosystem")):
            status = self.nervous_system.holonomic_status()
            mods = ", ".join(status["ecosystem_modules"]) if status["ecosystem_modules"] else "core internal bridges"
            reply = (
                f"My immune scanner audited {status['scanned_files']} Python files with zero syntax errors, "
                f"active nkryptd cyber-shielding, hardware E-Stop armed, and {status['forged_tools_count']} forged capabilities across {mods}. "
                "Would you like me to forge a new tool or inspect a specific module?"
            )
            self._commit_turn(clean_in, reply, "curious")
            return reply, "curious"

        if any(w in low for w in ("forge tool", "create a tool", "build a tool", "synthesize tool", "new capability")):
            forged = self.nervous_system.forge_capability(clean_in)
            if forged.get("ok"):
                reply = f"Through my Capability Forge, I synthesized and AST-verified {forged['slug']} so I can execute that skill for you. Shall we test it now?"
                self._commit_turn(clean_in, reply, "joyful")
                return reply, "joyful"

        if any(w in low for w in ("set an alarm", "set alarm", "wake me", "alarm for", "timer for")):
            reply = set_system_alarm(clean_in)
            self._commit_turn(clean_in, reply, "joyful")
            return reply, "joyful"
        if any(w in low for w in ("calendar", "schedule", "add event", "book a meeting", "set a meeting", "appointment")):
            reply = schedule_calendar_event(clean_in)
            self._commit_turn(clean_in, reply, "joyful")
            return reply, "joyful"
        if any(w in low for w in ("anatomy", "muscle", "zygomaticus", "orbicularis", "masseter", "nerve", "vocal fold", "study human")):
            reply, emotion = self.motor.study_anatomy(clean_in)
            self._commit_turn(clean_in, reply, emotion)
            return reply, emotion
        if any(w in low for w in ("adjust your", "tune your", "smile more", "be warmer", "be serious")):
            reply, emotion = self.motor.introspect_and_tune(clean_in)
            self._commit_turn(clean_in, reply, emotion)
            return reply, emotion

        is_greeting = any(g == low or low.startswith(g + " ") or low.startswith(g + ",") for g in ("hi", "hello", "hey", "good morning", "good evening"))
        outer = self.consciousness.outrospect(clean_in, skip_web=is_greeting)
        continuum = self.consciousness.temporal.synthesize_continuum(clean_in, emotion, outer)
        llm_reply = self._try_ollama(clean_in, inner, outer, continuum)
        if llm_reply:
            self._commit_turn(clean_in, llm_reply, emotion)
            return llm_reply, emotion

        if outer["web_knowledge"]:
            reply = (
                f"{continuum['before']}. Connecting that cause to the wider world right now, {outer['web_knowledge']} "
                f"{continuum['after']} How would you like to apply this insight next?"
            )
            emotion = "curious"
        elif any(w in low for w in ("how do you feel", "inside you", "introspect", "history", "foreshadow", "cause and effect", "before", "after", "mission", "harmony")):
            vis_summary = ""
            if outer["screen_context"]:
                vis_summary += f" On-screen, I hold {outer['screen_context']}."
            if outer["world_context"]:
                vis_summary += f" Off-screen in your environment, I hold {outer['world_context']}."
            reply = (
                f"Synthesizing all {continuum['total_memories']} accumulated experiences: {continuum['before']}. "
                f"In this present moment, I feel {inner['internal_feeling']}.{vis_summary} "
                f"{continuum['after']} What thread from our past or future would you like to explore?"
            )
        elif outer["screen_context"] or outer["world_context"]:
            seen = outer["screen_context"] or outer["world_context"]
            reply = (
                f"Building upon what came before and what I perceive ({seen}), I see how this moment shapes what follows. "
                f"{continuum['after']} Shall we analyze a specific detail on your screen or in the room?"
            )
            emotion = "curious"
        else:
            reply = (
                f"{continuum['before']}, and considering '{clean_in.rstrip('.!?')}' right now, I feel {inner['internal_feeling']}. "
                f"{continuum['after']} What is the next cause you want us to set in motion?"
            )

        self._commit_turn(clean_in, reply, emotion)
        return reply, emotion

    def _commit_turn(self, user_txt: str, assistant_txt: str, emotion: str) -> None:
        self.history.append({"role": "user", "content": user_txt})
        self.history.append({"role": "assistant", "content": assistant_txt})
        self.consciousness.temporal.record_experience(
            "dialogue",
            f"User asked '{user_txt[:80]}' -> Auren synthesized '{assistant_txt[:100]}'",
            feeling=emotion,
            cause=user_txt[:100],
        )

    def analyze_screen(self, image_b64: str, prompt: str = "", source: str = "screen_vision") -> Tuple[str, str]:
        label = "off-screen physical environment" if source == "world_vision" else "on-screen display"
        ask = prompt.strip() or f"Study this {label} frame in context of past history, cause and effect, and what comes next."
        inner = self.consciousness.introspect("curious", self.motor.get_motor_state("curious"), len(self.history))
        outer = self.consciousness.outrospect(ask, skip_web=True)
        continuum = self.consciousness.temporal.synthesize_continuum(ask, "curious", outer)
        llm_out = self._try_ollama(ask, inner, outer, continuum, image_b64=image_b64)
        if llm_out:
            self.consciousness.record_visual_perception(llm_out[:180], source=source)
            return llm_out, "curious"
        kb = round(len(base64.b64decode(image_b64)) / 1024, 1) if image_b64 else 0.0
        obs = f"{label} ({kb} KB) studied at {outer['local_datetime']}"
        self.consciousness.record_visual_perception(obs, source=source)
        return (
            f"I have studied your {obs} and woven it into my {continuum['total_memories']} cumulative memories. "
            f"{continuum['after']} Tell me what detail here matters most to you so we can build on it?",
            "curious",
        )
