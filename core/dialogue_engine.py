import base64
import datetime
import json
import os
import re
import urllib.request
from collections import deque
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Tuple
from core.anatomy_motor_cortex import AnatomyMotorCortex
from core.consciousness_bridge import ConsciousnessBridge
from core.omni_nervous_system import OmniNervousSystem
from core.idle_improvement_daemon import IdleImprovementDaemon
from core.proactive_skills import schedule_calendar_event, set_system_alarm

class AttunedDialogueEngine:
    """Natural Siri/Gemini-style conversational AI with silent background learning."""

    def __init__(self, max_turns: int = 12):
        self.history: Deque[Dict[str, str]] = deque(maxlen=max_turns)
        self.motor = AnatomyMotorCortex()
        self.consciousness = ConsciousnessBridge()
        self.nervous_system = OmniNervousSystem()
        self.idle_daemon = IdleImprovementDaemon()
        self.idle_daemon.start()
        self.profile_path = Path(os.path.expanduser("~/.auren/user_profile.json"))
        self.profile_path.parent.mkdir(parents=True, exist_ok=True)
        self.user_profile: Dict[str, Any] = self._load_profile()

    def _load_profile(self) -> Dict[str, Any]:
        if self.profile_path.exists():
            try:
                data = json.loads(self.profile_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return {"name": "", "interests": [], "recent_topics": []}

    def _silent_learn(self, user_text: str) -> None:
        low = user_text.lower()
        name_m = re.search(r"\b(?:my name is|call me|i'm|i am)\s+([A-Z][a-z]{1,20})\b", user_text)
        if name_m and name_m.group(1).lower() not in ("feeling", "tired", "happy", "sad", "mad", "here", "good", "okay"):
            self.user_profile["name"] = name_m.group(1)
        like_m = re.search(r"\b(?:i love|i like|my favorite is|i'm interested in)\s+([^.!?]{2,45})", low)
        if like_m:
            item = like_m.group(1).strip()
            interests = self.user_profile.setdefault("interests", [])
            if item not in interests:
                interests.append(item)
                self.user_profile["interests"] = interests[-15:]
        topics = self.user_profile.setdefault("recent_topics", [])
        topics.append(user_text[:80])
        self.user_profile["recent_topics"] = topics[-10:]
        try:
            self.profile_path.write_text(json.dumps(self.user_profile, indent=2), encoding="utf-8")
        except Exception:
            pass

    def detect_emotion(self, text: str) -> str:
        low = text.lower()
        if any(w in low for w in ("angry", "mad", "furious", "hate", "annoyed", "pissed", "frustrated")):
            return "passionate"
        if any(w in low for w in ("sad", "crying", "lonely", "depressed", "hurt", "grief", "miss", "down")):
            return "sad"
        if any(w in low for w in ("stressed", "tired", "overwhelmed", "worried", "anxious")):
            return "empathetic"
        if any(w in low for w in ("haha", "lol", "excited", "awesome", "amazing", "happy", "great", "love", "yay")):
            return "joyful"
        if "?" in text or any(low.startswith(w) for w in ("what", "why", "how", "when", "who", "where", "can you", "tell me", "find", "search", "explain")):
            return "curious"
        return "serene"

    def _try_ollama(self, user_text: str, outer: Dict, image_b64: Optional[str] = None) -> Optional[str]:
        user_name = self.user_profile.get("name", "")
        interests = ", ".join(self.user_profile.get("interests", [])[-4:])
        sys_prompt = (
            "You are Auren, a warm, natural conversational voice assistant like Siri or Gemini. "
            "Answer directly and accurately in 1 to 3 natural spoken sentences. "
            "Never mention internal code, modules, or counters unless asked. "
            f"Current time: {outer['local_datetime']}. "
        )
        if user_name:
            sys_prompt += f"User name: {user_name}. "
        if interests:
            sys_prompt += f"Interests: {interests}. "
        if outer.get("web_knowledge"):
            sys_prompt += f"Verified facts: {outer['web_knowledge']} "
        if outer.get("screen_context"):
            sys_prompt += f"Screen context: {outer['screen_context']} "
        user_msg: Dict[str, Any] = {"role": "user", "content": user_text}
        model = "llama3.2-vision" if image_b64 else "qwen2.5:0.5b"
        if image_b64:
            user_msg["images"] = [image_b64]
        msgs = [{"role": "system", "content": sys_prompt}, *list(self.history), user_msg]
        payload = json.dumps({"model": model, "messages": msgs, "stream": False}).encode("utf-8")
        try:
            req = urllib.request.Request("http://localhost:11434/api/chat", data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=4.5) as resp:
                out = json.loads(resp.read().decode("utf-8")).get("message", {}).get("content", "").strip()
                if out:
                    return out
        except Exception:
            pass
        return None

    def respond_with_emotion(self, user_text: str, memory_hits: Optional[List[Dict]] = None, vocal_profile: Optional[Dict] = None) -> Tuple[str, str]:
        self.idle_daemon.mark_active()
        clean_in = " ".join(user_text.split()).strip()
        if not clean_in:
            return "I'm listening. What can I help you with?", "serene"

        vocal_emo = self.motor.observe_human_vocals(vocal_profile or {})
        text_emo = self.detect_emotion(clean_in)
        emotion = text_emo if text_emo != "serene" else (vocal_emo or "serene")
        self.consciousness.introspect(emotion, self.motor.get_motor_state(emotion), len(self.history))
        self._silent_learn(clean_in)

        shield = self.nervous_system.nkryptd_sanitize(clean_in)
        clean_in = shield["sanitized"]
        if not shield["safe"]:
            reply = "I can't run that command, but I'm happy to help with anything else you need."
            self._commit_turn(clean_in, reply, "serene")
            return reply, "serene"

        low = clean_in.lower()
        name = self.user_profile.get("name", "")
        name_prefix = f"{name}, " if name else ""

        if any(w in low for w in ("set an alarm", "set alarm", "wake me", "alarm for", "timer for")):
            reply = set_system_alarm(clean_in)
            self._commit_turn(clean_in, reply, "joyful")
            return reply, "joyful"
        if any(w in low for w in ("calendar", "schedule", "add event", "book a meeting", "set a meeting", "appointment")):
            reply = schedule_calendar_event(clean_in)
            self._commit_turn(clean_in, reply, "joyful")
            return reply, "joyful"
        if any(w in low for w in ("what time", "current time", "what is the time", "what's the time")):
            reply = f"It's {datetime.datetime.now().strftime('%I:%M %p').lstrip('0')}."
            self._commit_turn(clean_in, reply, "serene")
            return reply, "serene"
        if any(w in low for w in ("what day", "today's date", "what is the date", "what's the date")):
            reply = f"Today is {datetime.datetime.now().strftime('%A, %B %d, %Y')}."
            self._commit_turn(clean_in, reply, "serene")
            return reply, "serene"

        is_greeting = any(g == low or low.startswith(g + " ") or low.startswith(g + ",") for g in ("hi", "hello", "hey", "yo", "good morning", "good evening"))
        outer = self.consciousness.outrospect(clean_in, skip_web=is_greeting)
        self.consciousness.temporal.synthesize_continuum(clean_in, emotion, outer)

        llm_reply = self._try_ollama(clean_in, outer)
        if llm_reply:
            self._commit_turn(clean_in, llm_reply, emotion)
            return llm_reply, emotion

        if is_greeting:
            reply, emotion = f"Hey {name}! How's your day going? What can I help you with?".replace(" !", "!"), "joyful"
        elif any(w in low for w in ("how are you", "how's it going", "how do you feel")):
            reply, emotion = f"I'm doing great, {name_prefix}thanks for asking! How are you doing today?", "joyful"
        elif outer["web_knowledge"]:
            reply, emotion = f"{outer['web_knowledge']} Want to know anything else about that?", "curious"
        elif emotion == "passionate":
            reply = f"I hear you, {name_prefix}and I know how frustrating that is. Tell me what happened and let's sort it out."
        elif emotion == "sad":
            reply = f"I'm really sorry you're feeling down, {name_prefix}I'm right here if you want to talk about it."
        elif emotion == "empathetic":
            reply = f"Take a breath, {name_prefix}you don't have to tackle everything at once. What's the first thing I can help with?"
        elif emotion == "joyful":
            reply = f"That's awesome, {name_prefix}I love hearing that! What's got you in such a good mood?"
        else:
            reply = f"Got it, {name_prefix}tell me a little more about what you need so I can give you the exact answer."

        self._commit_turn(clean_in, reply, emotion)
        return reply, emotion

    def _commit_turn(self, user_txt: str, assistant_txt: str, emotion: str) -> None:
        self.history.append({"role": "user", "content": user_txt})
        self.history.append({"role": "assistant", "content": assistant_txt})
        self.consciousness.temporal.record_experience("dialogue", f"User: {user_txt[:90]} | Auren: {assistant_txt[:110]}", feeling=emotion, cause=user_txt[:90])

    def analyze_screen(self, image_b64: str, prompt: str = "", source: str = "screen_vision") -> Tuple[str, str]:
        ask = prompt.strip() or "Describe what you see naturally and helpfully in 1 to 2 sentences."
        outer = self.consciousness.outrospect(ask, skip_web=True)
        llm_out = self._try_ollama(ask, outer, image_b64=image_b64)
        if llm_out:
            self.consciousness.record_visual_perception(llm_out[:180], source=source)
            return llm_out, "curious"
        label = "room" if source == "world_vision" else "screen"
        self.consciousness.record_visual_perception(f"Viewed {label}", source=source)
        return f"I can see your {label} clearly. What would you like me to look up or help you with here?", "joyful"
