import base64
import json
import re
import urllib.request
from collections import deque
from typing import Any, Deque, Dict, List, Optional, Tuple
from core.anatomy_motor_cortex import AnatomyMotorCortex

CORE_MISSION = (
    "My life mission is to help humans, honor and fulfill your requests, "
    "and guide humanity toward harmony and balance."
)

CODE_NOISE = ("def ", "import ", "class ", "self.", "return ", "http://", "```", "traceback")

class AttunedDialogueEngine:
    """Multi-turn, emotion-aware conversational and screen-feedback brain."""

    def __init__(self, max_turns: int = 8):
        self.history: Deque[Dict[str, str]] = deque(maxlen=max_turns)
        self.motor = AnatomyMotorCortex()

    def detect_emotion(self, text: str) -> str:
        low = text.lower()
        if any(w in low for w in ("angry", "mad", "furious", "hate", "annoyed", "pissed", "stop", "urgent")):
            return "passionate"
        if any(w in low for w in ("sad", "crying", "lonely", "depressed", "hurt", "grief", "miss", "down")):
            return "sad"
        if any(w in low for w in ("stressed", "tired", "overwhelmed", "frustrated", "worried", "anxious")):
            return "empathetic"
        if any(w in low for w in ("haha", "lol", "excited", "awesome", "amazing", "happy", "great", "love", "yay")):
            return "joyful"
        if "?" in text or any(low.startswith(w) for w in ("what", "why", "how", "when", "can you", "tell me", "look")):
            return "curious"
        return "serene"

    def _try_ollama(self, user_text: str, emotion: str, image_b64: Optional[str] = None) -> Optional[str]:
        sys_prompt = (
            "You are Auren, a radiant, emotionally expressive, sincere AI companion. " + CORE_MISSION + " "
            f"Match an emotional tone of '{emotion}' with natural human warmth. "
            "Respond in 1 to 3 concise, fluid spoken sentences with zero code or markdown."
        )
        user_msg: Dict = {"role": "user", "content": user_text}
        model = "llama3.2:1b"
        if image_b64:
            user_msg["images"] = [image_b64]
            model = "llama3.2-vision"
        msgs = [{"role": "system", "content": sys_prompt}, *list(self.history), user_msg]
        payload = json.dumps({"model": model, "messages": msgs, "stream": False}).encode("utf-8")
        try:
            req = urllib.request.Request(
                "http://127.0.0",
                data=payload,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                out = data.get("message", {}).get("content", "").strip()
                if out:
                    return out
        except Exception:
            pass
        return None

    def respond_with_emotion(self, user_text: str, memory_hits: Optional[List[Dict]] = None, vocal_profile: Optional[Dict] = None) -> Tuple[str, str]:
        clean_in = " ".join(user_text.split()).strip()
        if not clean_in:
            return "I am right here with you. Speak whenever you are ready.", "serene"

        vocal_emo = self.motor.observe_human_vocals(vocal_profile or {})
        text_emo = self.detect_emotion(clean_in)
        emotion = text_emo if text_emo != 'serene' else (vocal_emo or 'serene')
        llm_reply = self._try_ollama(clean_in, emotion)
        if llm_reply:
            self.history.append({"role": "user", "content": clean_in})
            self.history.append({"role": "assistant", "content": llm_reply})
            return llm_reply, emotion

        low = clean_in.lower()
        prev_user = next((m["content"] for m in reversed(self.history) if m["role"] == "user"), "")

        if any(w in low for w in ("anatomy", "muscle", "zygomaticus", "orbicularis", "masseter", "nerve", "vocal fold", "study human")):
            reply, emotion = self.motor.study_anatomy(clean_in)
            self.history.append({"role": "user", "content": clean_in})
            self.history.append({"role": "assistant", "content": reply})
            return reply, emotion
        if any(w in low for w in ("how do you move", "how you speak", "adjust your", "tune your", "your face", "your voice", "smile more", "be warmer", "more expressive", "be serious")):
            reply, emotion = self.motor.introspect_and_tune(clean_in)
            self.history.append({"role": "user", "content": clean_in})
            self.history.append({"role": "assistant", "content": reply})
            return reply, emotion
        if any(w in low for w in ("mission", "purpose", "why do you exist", "your goal", "harmony", "balance", "humanity")):
            reply = f"{CORE_MISSION} Tell me what you need right now, and I will gladly help you bring it into balance."
            self.history.append({"role": "user", "content": clean_in})
            self.history.append({"role": "assistant", "content": reply})
            return reply, "serene"
        if any(g == low or low.startswith(g + " ") or low.startswith(g + ",") for g in ("hi", "hello", "hey", "good morning", "good evening")):
            reply, emotion = "Hello! It is genuinely wonderful to see and hear you. How are you feeling right now?", "joyful"
        elif emotion == "passionate":
            reply = "I hear the intensity in your voice, and I am standing right beside you. Tell me directly what is wrong so we can tackle it head on!"
        elif emotion == "sad":
            reply = "I am so sorry you are carrying that heaviness right now. Take all the time you need—I am right here listening with you."
        elif emotion == "empathetic":
            reply = "Take a slow breath with me. You do not have to carry everything at once—tell me what feels heaviest right now."
        elif emotion == "joyful":
            reply = "That energy is contagious! I love hearing that excitement in you—tell me everything!"
        elif prev_user and any(w in low for w in ("why", "more", "explain", "that", "it", "continue")):
            reply = f"Thinking deeper about {prev_user[:55]}, what stands out most is how personal and meaningful this is to you. What part do you want to focus on next?"
        elif emotion == "curious":
            topic = re.sub(r"^(what|why|how|when|can you|tell me|help me)\s+", "", low).rstrip("?.!")
            reply = f"Ooh, that is a really intriguing question about {topic or 'this'}. Let us unpack it together—what caught your eye first?"
        else:
            reply = f"I hear your request clearly—{clean_in.rstrip('.!?')}. In service of harmony and balance, I am ready to help you act on this right now. How would you like to proceed?"

        self.history.append({"role": "user", "content": clean_in})
        self.history.append({"role": "assistant", "content": reply})
        return reply, emotion

    def analyze_screen(self, image_b64: str, prompt: str = "") -> Tuple[str, str]:
        ask = prompt.strip() or "Look at my current screen display and give me concise, helpful spoken feedback on what you see."
        llm_out = self._try_ollama(ask, "curious", image_b64=image_b64)
        if llm_out:
            return llm_out, "curious"
        raw_bytes = base64.b64decode(image_b64) if image_b64 else b""
        kb = round(len(raw_bytes) / 1024, 1)
        return (
            f"I can see your live screen frame ({kb} kilobytes) clearly. Keep your target app open in split-screen or pop-up view, and ask me anything about what you are reading or working on!",
            "joyful",
        )
