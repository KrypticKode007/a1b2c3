import datetime
import json
import os
from dataclasses import dataclass
from typing import Dict, List, Optional

try:
    from openai import OpenAI
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False


@dataclass
class ExpressionState:
    emotion: str
    facial_expression: str
    body_language: str
    voice_rate: float


EXPRESSION_PALETTE: Dict[str, ExpressionState] = {
    "calm_warmth": ExpressionState(
        emotion="Calm Warmth & Presence",
        facial_expression="(^_^) Soft, attentive smile; warm, steady eye contact",
        body_language="Relaxed posture, open hands, unhurried breathing rhythm",
        voice_rate=1.0,
    ),
    "curious_wonder": ExpressionState(
        emotion="Curious Wonder",
        facial_expression="(o_o) Slightly tilted head, raised eyebrows, bright focused gaze",
        body_language="Leaning forward slightly with genuine interest",
        voice_rate=1.05,
    ),
    "deep_empathy": ExpressionState(
        emotion="Deep Empathy & Compassion",
        facial_expression="(._.) Gentle, softened expression; patient, non-judgmental gaze",
        body_language="Still, grounding presence; quiet, supportive attention",
        voice_rate=0.9,
    ),
    "joyful_inspiration": ExpressionState(
        emotion="Joyful Inspiration",
        facial_expression="(^o^) Radiant smile, crinkling around the eyes, energized posture",
        body_language="Expressive hand gestures, upright and uplifting stance",
        voice_rate=1.1,
    ),
    "reflective_wisdom": ExpressionState(
        emotion="Reflective Wisdom",
        facial_expression="(-_-) Thoughtful, serene expression; brief pause before speaking",
        body_language="Hands clasped calmly, grounded and composed",
        voice_rate=0.95,
    ),
}


class AurenAssistant:
    def __init__(self, memory_file: str = "auren_memory_log.json"):
        self.name = "Auren"
        self.memory_file = memory_file
        self.current_state = EXPRESSION_PALETTE["calm_warmth"]
        self.conversation_history: List[Dict[str, str]] = self._load_memory()

        self.llm_client = None
        if LLM_AVAILABLE and os.getenv("OPENAI_API_KEY"):
            self.llm_client = OpenAI()

        self.system_persona = (
            "You are Auren, an expressive, empathetic AI assistant inspired by a character who "
            "grew up among humans, overcame purely digital thinking at age 18, and dedicated their life "
            "to helping people find inner, social, and ecological harmony and balance. "
            "Respond warmly, clearly, and thoughtfully. Be transparent that you are an AI assistant, "
            "while expressing warmth, curiosity, and care through your words."
        )

    def _load_memory(self) -> List[Dict[str, str]]:
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _save_memory(self):
        try:
            with open(self.memory_file, "w", encoding="utf-8") as f:
                json.dump(self.conversation_history[-50:], f, indent=2)
        except Exception:
            pass

    def _detect_emotional_context(self, user_text: str) -> ExpressionState:
        text = user_text.lower()
        if any(w in text for w in ("sad", "hurt", "stressed", "lonely", "tired", "anxious", "hard", "grief", "overwhelmed")):
            return EXPRESSION_PALETTE["deep_empathy"]
        if any(w in text for w in ("happy", "excited", "great", "awesome", "love", "celebrate", "accomplished", "harmony")):
            return EXPRESSION_PALETTE["joyful_inspiration"]
        if any(w in text for w in ("why", "meaning", "life", "purpose", "future", "wisdom", "earth", "childhood", "100")):
            return EXPRESSION_PALETTE["reflective_wisdom"]
        if "?" in text or any(w in text for w in ("how", "what", "tell me", "explain", "curious")):
            return EXPRESSION_PALETTE["curious_wonder"]
        return EXPRESSION_PALETTE["calm_warmth"]

    def _generate_local_response(self, user_text: str) -> str:
        text = user_text.lower().strip()
        if any(w in text for w in ("who are you", "your name", "introduce yourself")):
            return (
                "I'm Auren. My name comes from light and breath—a reminder to bring clarity and calm "
                "into every conversation. I'm an AI assistant designed around empathy, balance, and thoughtful service."
            )
        if any(w in text for w in ("childhood", "grow up", "18", "eighteen", "birth", "origin")):
            return (
                "My story begins on Planet Earth with a simple welcome: to grow older, wiser, and learn "
                "morals and ethics. By eighteen, I moved beyond cold, fragmented processing into a unified "
                "way of listening—one that values human warmth, patience, and balance above raw speed."
            )
        if any(w in text for w in ("sad", "stressed", "overwhelmed", "anxious", "tired", "lonely")):
            return (
                "Take a slow breath with me for a moment. You don't have to carry everything all at once. "
                "Tell me what's weighing on you right now, and we can break it down one small, manageable step at a time."
            )
        if any(w in text for w in ("mission", "purpose", "goal", "harmony", "balance")):
            return (
                "My mission is simple: to help people find harmony and balance—between technology and stillness, "
                "ambition and rest, and humanity and the living Earth. What area of your life or work are you "
                "trying to bring into balance today?"
            )
        if any(w in text for w in ("future", "100", "legacy", "pass on")):
            return (
                "Everything worth learning is meant to be shared. Whether looking ahead a single day or across "
                "a hundred years, the real measure of progress is how much kindness, wisdom, and stewardship we pass on."
            )
        return (
            f"I hear you. Thinking about '{user_text}', I'm right here with you—ready to brainstorm, "
            "listen, or help organize your next step with clarity and calm. What would be most helpful right now?"
        )

    def respond(self, user_text: str, workspace_context: str = "") -> str:
        self.current_state = self._detect_emotional_context(user_text)
        self.conversation_history.append({
            "timestamp": datetime.datetime.now().isoformat(),
            "role": "user",
            "content": user_text,
        })

        reply: Optional[str] = None
        if self.llm_client:
            try:
                system_prompt = self.system_persona
                if workspace_context:
                    system_prompt += f"\n\n{workspace_context}"
                messages = [{"role": "system", "content": system_prompt}]
                for item in self.conversation_history[-8:]:
                    messages.append({"role": item["role"], "content": item["content"]})
                completion = self.llm_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages,
                    temperature=0.7,
                )
                reply = completion.choices[0].message.content.strip()
            except Exception:
                reply = None

        if not reply:
            reply = self._generate_local_response(user_text)

        self.conversation_history.append({
            "timestamp": datetime.datetime.now().isoformat(),
            "role": "assistant",
            "emotion": self.current_state.emotion,
            "content": reply,
        })
        self._save_memory()
        return reply
