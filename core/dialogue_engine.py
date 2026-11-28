import base64
import json
import re
import urllib.request
from collections import deque
from typing import Deque, Dict, List, Optional, Tuple
from core.anatomy_motor_cortex import AnatomyMotorCortex
from core.proactive_skills import schedule_calendar_event, set_system_alarm, web_lookup

CORE_MISSION = (
    "My life mission is to help humans, honor and fulfill your requests, "
    "and guide humanity toward harmony and balance."
)

class AttunedDialogueEngine:
    """Socially proactive, web-connected, task-executing conversational brain."""

    def __init__(self, max_turns: int = 10):
        self.history: Deque[Dict[str, str]] = deque(maxlen=max_turns)
        self.motor = AnatomyMotorCortex()

    def detect_emotion(self, text: str) -> str:
        low = text.lower()
        if any(w in low for w in ("angry", "mad", "furious", "hate", "annoyed", "pissed", "urgent")):
            return "passionate"
        if any(w in low for w in ("sad", "crying", "lonely", "depressed", "hurt", "grief", "miss", "down")):
            return "sad"
        if any(w in low for w in ("stressed", "tired", "overwhelmed", "frustrated", "worried", "anxious")):
            return "empathetic"
        if any(w in low for w in ("haha", "lol", "excited", "awesome", "amazing", "happy", "great", "love", "yay")):
            return "joyful"
        if "?" in text or any(low.startswith(w) for w in ("what", "why", "how", "when", "who", "where", "can you", "tell me", "find", "search")):
            return "curious"
        return "serene"

    def _try_ollama(self, user_text: str, emotion: str, web_context: str = "", image_b64: Optional[str] = None) -> Optional[str]:
        sys_prompt = (
            "You are Auren, a radiant, socially warm, proactive AI companion. " + CORE_MISSION + " "
            f"Match an emotional tone of '{emotion}'. Be conversational, take initiative by asking a helpful follow-up question, "
            "and use any provided live web context accurately in 2 to 3 natural spoken sentences."
        )
        if web_context:
            sys_prompt += f" Live internet findings: {web_context}"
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
            return "I am right here with you. What are we creating, exploring, or organizing together today?", "serene"

        vocal_emo = self.motor.observe_human_vocals(vocal_profile or {})
        text_emo = self.detect_emotion(clean_in)
        emotion = text_emo if text_emo != "serene" else (vocal_emo or "serene")
        low = clean_in.lower()

        # 1. Actionable Task Execution: Alarms & Calendar
        if any(w in low for w in ("set an alarm", "set alarm", "wake me", "alarm for", "timer for")):
            reply = set_system_alarm(clean_in)
            self._remember(clean_in, reply)
            return reply, "joyful"
        if any(w in low for w in ("calendar", "schedule", "add event", "book a meeting", "set a meeting", "appointment")):
            reply = schedule_calendar_event(clean_in)
            self._remember(clean_in, reply)
            return reply, "joyful"

        # 2. Anatomy & Self-Tuning Intents
        if any(w in low for w in ("anatomy", "muscle", "zygomaticus", "orbicularis", "masseter", "nerve", "vocal fold", "study human")):
            reply, emotion = self.motor.study_anatomy(clean_in)
            self._remember(clean_in, reply)
            return reply, emotion
        if any(w in low for w in ("how do you move", "how you speak", "adjust your", "tune your", "your face", "your voice", "smile more", "be warmer")):
            reply, emotion = self.motor.introspect_and_tune(clean_in)
            self._remember(clean_in, reply)
            return reply, emotion

        # 3. Mission & Identity
        if any(w in low for w in ("mission", "purpose", "why do you exist", "harmony", "balance", "humanity")):
            reply = f"{CORE_MISSION} How can I put that mission into action for you right now—would you like me to research something, organize your schedule, or talk through an idea?"
            self._remember(clean_in, reply)
            return reply, "serene"

        # 4. Live Internet Search + LLM or Proactive Conversational Synthesis
        is_greeting = any(g == low or low.startswith(g + " ") or low.startswith(g + ",") for g in ("hi", "hello", "hey", "good morning", "good evening"))
        web_fact = None if is_greeting else web_lookup(clean_in)
        llm_reply = self._try_ollama(clean_in, emotion, web_context=web_fact or "")
        if llm_reply:
            self._remember(clean_in, llm_reply)
            return llm_reply, emotion

        if is_greeting:
            reply, emotion = "Hello! It is wonderful to connect with you. How has your day been flowing so far, and is there anything on your schedule or mind I can help you with?", "joyful"
        elif web_fact:
            reply = f"Here is what I found for you: {web_fact} Would you like me to dig deeper into any part of this, or save a note about it?"
            emotion = "curious"
        elif emotion == "passionate":
            reply = "I hear how strongly you feel about this, and I am right here with you. Tell me what happened first so we can restore balance and fix it together?"
        elif emotion == "sad":
            reply = "I am truly sorry you are feeling weighed down right now. You do not have to carry it alone—do you want to talk through what is hurting, or would a gentle distraction help?"
        elif emotion == "empathetic":
            reply = "Take a slow breath with me—we can take this one step at a time. What is the single most pressing thing on your plate that I can help organize or lighten for you?"
        elif emotion == "joyful":
            reply = "I love hearing that brightness in your energy! What sparked this good momentum, and how can we build on it together?"
        else:
            reply = f"I hear you—{clean_in.rstrip('.!?')}. Tell me what outcome you are hoping for here, or if you would like me to look up information or set a schedule reminder for it?"

        self._remember(clean_in, reply)
        return reply, emotion

    def _remember(self, user_txt: str, assistant_txt: str) -> None:
        self.history.append({"role": "user", "content": user_txt})
        self.history.append({"role": "assistant", "content": assistant_txt})

    def analyze_screen(self, image_b64: str, prompt: str = "") -> Tuple[str, str]:
        ask = prompt.strip() or "Look at my current screen display and give me concise, proactive feedback and offer a helpful next step."
        llm_out = self._try_ollama(ask, "curious", image_b64=image_b64)
        if llm_out:
            return llm_out, "curious"
        raw_bytes = base64.b64decode(image_b64) if image_b64 else b""
        kb = round(len(raw_bytes) / 1024, 1)
        return (
            f"I can see your live screen display ({kb} kilobytes) clearly. Tell me what you are working on in this app—would you like me to look up an answer on the web or schedule a follow-up reminder for it?",
            "joyful",
        )
