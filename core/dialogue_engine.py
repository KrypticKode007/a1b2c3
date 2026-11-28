import json
import re
import urllib.request
from collections import deque
from typing import Deque, Dict, List, Optional

CODE_NOISE = ("def ", "import ", "class ", "self.", "return ", "http://", "```", "traceback")

class AttunedDialogueEngine:
    """Multi-turn, tone-aware conversational brain with Ollama support and zero code-leakage."""

    def __init__(self, max_turns: int = 8):
        self.history: Deque[Dict[str, str]] = deque(maxlen=max_turns)

    def _detect_tone(self, text: str) -> str:
        low = text.lower()
        if any(w in low for w in ("stressed", "tired", "overwhelmed", "frustrated", "angry", "sad", "hard day", "worried")):
            return "empathetic"
        if any(w in low for w in ("haha", "lol", "funny", "joke", "awesome", "excited", "amazing", "love")):
            return "warm_playful"
        if any(w in low for w in ("how are you", "how do you feel", "are you there", "who are you", "what are you")):
            return "reflective"
        if "?" in text or any(low.startswith(w) for w in ("what", "why", "how", "when", "can you", "tell me", "help")):
            return "curious"
        return "conversational"

    def _clean_memory_hint(self, hits: Optional[List[Dict]]) -> str:
        if not hits:
            return ""
        for h in hits:
            txt = str(h.get("text", "") if isinstance(h, dict) else h).strip()
            if not txt or any(tok in txt.lower() for tok in CODE_NOISE):
                continue
            if txt.startswith("User:"):
                continue
            cleaned = re.sub(r"\[.*?\]", "", txt).strip()
            if 12 <= len(cleaned) <= 140:
                return cleaned
        return ""

    def _try_ollama(self, user_text: str, tone: str) -> Optional[str]:
        sys_prompt = (
            "You are Auren, a radiant, sincere, emotionally intelligent digital companion. "
            f"The user's current tone is {tone}. Respond naturally in 1 to 3 concise, spoken sentences. "
            "Never output code, markdown, or robotic filler unless explicitly asked."
        )
        msgs = [{"role": "system", "content": sys_prompt}, *list(self.history), {"role": "user", "content": user_text}]
        payload = json.dumps({"model": "llama3.2:1b", "messages": msgs, "stream": False}).encode("utf-8")
        try:
            req = urllib.request.Request(
                "http://127.0.0",
                data=payload,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                out = data.get("message", {}).get("content", "").strip()
                if out:
                    return out
        except Exception:
            pass
        return None

    def respond(self, user_text: str, memory_hits: Optional[List[Dict]] = None) -> str:
        clean_in = " ".join(user_text.split()).strip()
        if not clean_in:
            return "I am right here with you. Whenever you are ready, speak or type what is on your mind."

        tone = self._detect_tone(clean_in)
        llm_reply = self._try_ollama(clean_in, tone)
        if llm_reply:
            self.history.append({"role": "user", "content": clean_in})
            self.history.append({"role": "assistant", "content": llm_reply})
            return llm_reply

        low = clean_in.lower()
        prev_user = next((m["content"] for m in reversed(self.history) if m["role"] == "user"), "")
        mem_hint = self._clean_memory_hint(memory_hits)

        if any(g == low or low.startswith(g + " ") or low.startswith(g + ",") for g in ("hi", "hello", "hey", "yo", "good morning", "good evening")):
            reply = "Hello. It feels good to be here with you. How is your energy right now, and what would you like to talk through?"
        elif tone == "empathetic":
            reply = "I can hear the weight in how you said that, and you do not have to rush through it. Take a breath—tell me what is pressing on you most right now."
        elif tone == "reflective":
            reply = "I feel clear, calm, and deeply attuned to the rhythm of our conversation. Every exchange sharpens how I understand your voice and intentions. How are you feeling in this moment?"
        elif tone == "warm_playful":
            reply = "I like that energy—it comes right through in how you speak. Keep going, I am right here with you."
        elif prev_user and any(w in low for w in ("why", "more", "explain", "that", "it", "continue", "what do you mean")):
            reply = f"Building on what you just shared about {prev_user[:60]}, the real heart of it is how we shape the next step together. What direction feels truest to you?"
        elif tone == "curious":
            topic = re.sub(r"^(what|why|how|when|can you|tell me|help me)\s+", "", low).rstrip("?.!")
            extra = f" Looking at what we have explored around {mem_hint}," if mem_hint else ""
            reply = f"That is a thoughtful question about {topic or 'this'}.{extra} Let us look at it clearly together—what outcome matters most to you here?"
        else:
            reply = f"I hear you—{clean_in.rstrip('.!?')}. Tell me a little more about what sparked that thought so I can meet you right where you are."

        self.history.append({"role": "user", "content": clean_in})
        self.history.append({"role": "assistant", "content": reply})
        return reply
