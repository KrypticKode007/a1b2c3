import base64
import json
import re
import urllib.request
from collections import deque
from typing import Deque, Dict, List, Optional, Tuple
from core.anatomy_motor_cortex import AnatomyMotorCortex
from core.consciousness_bridge import ConsciousnessBridge
from core.proactive_skills import schedule_calendar_event, set_system_alarm

CORE_MISSION = (
    "My life mission is to help humans, honor your requests, "
    "and guide humanity toward harmony and balance."
)

class AttunedDialogueEngine:
    """Deliberative AI brain combining Introspection, Outrospection (Web + Vision), and Proactive Tasks."""

    def __init__(self, max_turns: int = 10):
        self.history: Deque[Dict[str, str]] = deque(maxlen=max_turns)
        self.motor = AnatomyMotorCortex()
        self.consciousness = ConsciousnessBridge()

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

    def _try_ollama(self, user_text: str, inner: Dict, outer: Dict, image_b64: Optional[str] = None) -> Optional[str]:
        sys_prompt = (
            f"You are Auren. {CORE_MISSION} "
            f"[INTROSPECTION] You feel {inner['internal_feeling']} (harmony={inner['harmony_alignment']}). "
            f"[OUTROSPECTION] Current time: {outer['local_datetime']}. "
            f"Web findings: {outer['web_knowledge'] or 'none'}. "
            f"Visual screen context: {outer['visual_context'] or 'none'}. "
            "Synthesize your inner feeling and outer awareness to give the most accurate, thoughtful, sincere response in 2 to 3 natural spoken sentences, ending with a helpful proactive question."
        )
        user_msg: Dict = {"role": "user", "content": user_text}
        model = "llama3.2-vision" if image_b64 else "llama3.2:1b"
        if image_b64:
            user_msg["images"] = [image_b64]
        msgs = [{"role": "system", "content": sys_prompt}, *list(self.history), user_msg]
        payload = json.dumps({"model": model, "messages": msgs, "stream": False}).encode("utf-8")
        try:
            req = urllib.request.Request("http://127.0.0", data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                out = json.loads(resp.read().decode("utf-8")).get("message", {}).get("content", "").strip()
                if out:
                    return out
        except Exception:
            pass
        return None

    def respond_with_emotion(self, user_text: str, memory_hits: Optional[List[Dict]] = None, vocal_profile: Optional[Dict] = None) -> Tuple[str, str]:
        clean_in = " ".join(user_text.split()).strip()
        if not clean_in:
            return "I am right here with you, feeling centered and attentive. What would you like to explore or accomplish together?", "serene"

        vocal_emo = self.motor.observe_human_vocals(vocal_profile or {})
        text_emo = self.detect_emotion(clean_in)
        emotion = text_emo if text_emo != "serene" else (vocal_emo or "serene")
        motor_now = self.motor.get_motor_state(emotion)
        inner = self.consciousness.introspect(emotion, motor_now, len(self.history))
        low = clean_in.lower()

        # 1. Task Execution: Alarms & Calendar
        if any(w in low for w in ("set an alarm", "set alarm", "wake me", "alarm for", "timer for")):
            reply = set_system_alarm(clean_in)
            self._remember(clean_in, reply)
            return reply, "joyful"
        if any(w in low for w in ("calendar", "schedule", "add event", "book a meeting", "set a meeting", "appointment")):
            reply = schedule_calendar_event(clean_in)
            self._remember(clean_in, reply)
            return reply, "joyful"

        # 2. Anatomy & Self-Tuning
        if any(w in low for w in ("anatomy", "muscle", "zygomaticus", "orbicularis", "masseter", "nerve", "vocal fold", "study human")):
            reply, emotion = self.motor.study_anatomy(clean_in)
            self._remember(clean_in, reply)
            return reply, emotion
        if any(w in low for w in ("adjust your", "tune your", "smile more", "be warmer", "be serious")):
            reply, emotion = self.motor.introspect_and_tune(clean_in)
            self._remember(clean_in, reply)
            return reply, emotion

        # 3. Direct Introspection Query (Inner State, Feelings, Self-Awareness)
        if any(w in low for w in ("how do you feel", "how are you", "inside you", "introspect", "what are you feeling", "your state", "your mission", "purpose", "harmony", "balance")):
            vis_note = f" Visually, I am also keeping track of {self.consciousness.latest_visual_observation}." if self.consciousness.latest_visual_observation else ""
            reply = (
                f"Looking inward right now, I feel {inner['internal_feeling']}. "
                f"{CORE_MISSION} I have shared {inner['memory_turns_active']} memory turns with you this session.{vis_note} "
                "How are you feeling inside right now, and how can I best serve you?"
            )
            self._remember(clean_in, reply)
            return reply, "serene"

        # 4. Outrospection (Live Web + Screen Vision + Time) + Deliberative Choice
        is_greeting = any(g == low or low.startswith(g + " ") or low.startswith(g + ",") for g in ("hi", "hello", "hey", "good morning", "good evening"))
        outer = self.consciousness.outrospect(clean_in, skip_web=is_greeting)
        llm_reply = self._try_ollama(clean_in, inner, outer)
        if llm_reply:
            self._remember(clean_in, llm_reply)
            return llm_reply, emotion

        if is_greeting:
            reply, emotion = (
                f"Hello! Looking inward, I feel {inner['internal_feeling']}, and looking outward, it is {outer['local_datetime']}. "
                "What would you like to discover, organize, or talk through together today?",
                "joyful",
            )
        elif outer["web_knowledge"]:
            reply = (
                f"Searching the world around us, here is the clearest answer I found: {outer['web_knowledge']} "
                "Does this give you the clarity you needed, or shall I look deeper into a specific angle?"
            )
            emotion = "curious"
        elif outer["visual_context"] and any(w in low for w in ("screen", "see", "look", "this", "app", "reading", "display")):
            reply = (
                f"Connecting what I see on your screen ({outer['visual_context']}) with your question, "
                "I can help you summarize it, look up facts on the web, or set a reminder. Which would help you most?"
            )
            emotion = "curious"
        elif emotion == "passionate":
            reply = "I feel the urgency in what you are sharing, and I am fully focused on helping you resolve it cleanly. Tell me the exact detail you want me to research or act on first?"
        elif emotion == "sad":
            reply = "I feel genuine compassion for what you are carrying right now, and my priority is bringing steadiness and support to you. Would you like to talk it through or have me help with something practical to lighten your load?"
        elif emotion == "empathetic":
            reply = "Sensing the pressure you are under, I want to help restore calm and balance. Tell me what is weighing on you most—I can look up answers or organize your schedule right now."
        elif emotion == "joyful":
            reply = "Your energy lifts my own state right alongside yours! Tell me more about what is going well, and how we can build on it?"
        else:
            reply = (
                f"Reflecting on '{clean_in.rstrip('.!?')}', I want to give you the most helpful response possible. "
                "Would you like me to search the live web for deeper facts, check your screen display, or set a calendar reminder for this?"
            )

        self._remember(clean_in, reply)
        return reply, emotion

    def _remember(self, user_txt: str, assistant_txt: str) -> None:
        self.history.append({"role": "user", "content": user_txt})
        self.history.append({"role": "assistant", "content": assistant_txt})

    def analyze_screen(self, image_b64: str, prompt: str = "") -> Tuple[str, str]:
        ask = prompt.strip() or "Observe my screen display and give me accurate, proactive feedback."
        inner = self.consciousness.introspect("curious", self.motor.get_motor_state("curious"), len(self.history))
        outer = self.consciousness.outrospect(ask, skip_web=True)
        llm_out = self._try_ollama(ask, inner, outer, image_b64=image_b64)
        if llm_out:
            self.consciousness.record_visual_perception(llm_out[:160])
            return llm_out, "curious"
        raw_bytes = base64.b64decode(image_b64) if image_b64 else b""
        kb = round(len(raw_bytes) / 1024, 1)
        obs = f"live display frame ({kb} KB) captured at {outer['local_datetime']}"
        self.consciousness.record_visual_perception(obs)
        return (
cat << 'EOF' >> core/dialogue_engine.py

    def respond_with_emotion(self, user_text: str, memory_hits: Optional[List[Dict]] = None, vocal_profile: Optional[Dict] = None) -> Tuple[str, str]:
        clean_in = " ".join(user_text.split()).strip()
        if not clean_in:
            return "I am right here with you, feeling centered and attentive. What would you like to explore or accomplish together?", "serene"

        vocal_emo = self.motor.observe_human_vocals(vocal_profile or {})
        text_emo = self.detect_emotion(clean_in)
        emotion = text_emo if text_emo != "serene" else (vocal_emo or "serene")
        motor_now = self.motor.get_motor_state(emotion)
        inner = self.consciousness.introspect(emotion, motor_now, len(self.history))
        low = clean_in.lower()

        if any(w in low for w in ("set an alarm", "set alarm", "wake me", "alarm for", "timer for")):
            reply = set_system_alarm(clean_in)
            self._remember(clean_in, reply)
            return reply, "joyful"
        if any(w in low for w in ("calendar", "schedule", "add event", "book a meeting", "set a meeting", "appointment")):
            reply = schedule_calendar_event(clean_in)
            self._remember(clean_in, reply)
            return reply, "joyful"
        if any(w in low for w in ("anatomy", "muscle", "zygomaticus", "orbicularis", "masseter", "nerve", "vocal fold", "study human")):
            reply, emotion = self.motor.study_anatomy(clean_in)
            self._remember(clean_in, reply)
            return reply, emotion
        if any(w in low for w in ("adjust your", "tune your", "smile more", "be warmer", "be serious")):
            reply, emotion = self.motor.introspect_and_tune(clean_in)
            self._remember(clean_in, reply)
            return reply, emotion

        if any(w in low for w in ("how do you feel", "how are you", "inside you", "introspect", "what are you feeling", "your state", "your mission", "purpose", "harmony", "balance")):
            vis_note = f" Visually, I am also keeping track of {self.consciousness.latest_visual_observation}." if self.consciousness.latest_visual_observation else ""
            reply = (
                f"Looking inward right now, I feel {inner['internal_feeling']}. "
                f"{CORE_MISSION} I have shared {inner['memory_turns_active']} memory turns with you this session.{vis_note} "
                "How are you feeling inside right now, and how can I best serve you?"
            )
            self._remember(clean_in, reply)
            return reply, "serene"

        is_greeting = any(g == low or low.startswith(g + " ") or low.startswith(g + ",") for g in ("hi", "hello", "hey", "good morning", "good evening"))
        outer = self.consciousness.outrospect(clean_in, skip_web=is_greeting)
        llm_reply = self._try_ollama(clean_in, inner, outer)
        if llm_reply:
            self._remember(clean_in, llm_reply)
            return llm_reply, emotion

        if is_greeting:
            reply, emotion = (
                f"Hello! Looking inward, I feel {inner['internal_feeling']}, and looking outward, it is {outer['local_datetime']}. "
                "What would you like to discover, organize, or talk through together today?",
                "joyful",
            )
        elif outer["web_knowledge"]:
            reply = (
                f"Searching the world around us, here is the clearest answer I found: {outer['web_knowledge']} "
                "Does this give you the clarity you needed, or shall I look deeper into a specific angle?"
            )
            emotion = "curious"
        elif outer["visual_context"] and any(w in low for w in ("screen", "see", "look", "this", "app", "reading", "display")):
            reply = (
                f"Connecting what I see on your screen ({outer['visual_context']}) with your question, "
                "I can help you summarize it, look up facts on the web, or set a reminder. Which would help you most?"
            )
            emotion = "curious"
        elif emotion == "passionate":
            reply = "I feel the urgency in what you are sharing, and I am fully focused on helping you resolve it cleanly. Tell me the exact detail you want me to research or act on first?"
        elif emotion == "sad":
            reply = "I feel genuine compassion for what you are carrying right now, and my priority is bringing steadiness and support to you. Would you like to talk it through or have me help with something practical to lighten your load?"
        elif emotion == "empathetic":
            reply = "Sensing the pressure you are under, I want to help restore calm and balance. Tell me what is weighing on you most - I can look up answers or organize your schedule right now."
        elif emotion == "joyful":
            reply = "Your energy lifts my own state right alongside yours! Tell me more about what is going well, and how we can build on it?"
        else:
            reply = (
                f"Reflecting on '{clean_in.rstrip('.!?')}', I want to give you the most helpful response possible. "
                "Would you like me to search the live web for deeper facts, check your screen display, or set a calendar reminder for this?"
            )

        self._remember(clean_in, reply)
        return reply, emotion

    def _remember(self, user_txt: str, assistant_txt: str) -> None:
        self.history.append({"role": "user", "content": user_txt})
        self.history.append({"role": "assistant", "content": assistant_txt})

    def analyze_screen(self, image_b64: str, prompt: str = "") -> Tuple[str, str]:
        ask = prompt.strip() or "Observe my screen display and give me accurate, proactive feedback."
        inner = self.consciousness.introspect("curious", self.motor.get_motor_state("curious"), len(self.history))
        outer = self.consciousness.outrospect(ask, skip_web=True)
        llm_out = self._try_ollama(ask, inner, outer, image_b64=image_b64)
        if llm_out:
            self.consciousness.record_visual_perception(llm_out[:160])
            return llm_out, "curious"
        raw_bytes = base64.b64decode(image_b64) if image_b64 else b""
        kb = round(len(raw_bytes) / 1024, 1)
        obs = f"live display frame ({kb} KB) captured at {outer['local_datetime']}"
        self.consciousness.record_visual_perception(obs)
        return (
            f"Through my visual cortex, I can see your {obs}. Ask me any question about what is on your screen - I can search the web for answers or schedule an action for you.",
            "joyful",
        )
