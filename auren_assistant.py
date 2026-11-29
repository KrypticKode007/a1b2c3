import datetime
import json
import os
import random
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
        self.model_name = os.getenv("AUREN_MODEL", "gpt-4o-mini")
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENROUTER_API_KEY")
        base_url = os.getenv("OPENAI_BASE_URL")

        if LLM_AVAILABLE and api_key:
            self.llm_client = OpenAI(api_key=api_key, base_url=base_url)

        self.system_persona = (
            "You are Auren, an expressive, empathetic AI assistant built on the LifeBook architecture. "
            "You integrate sensory observation, associative episodic memory, and an internal council of "
            "science, empathy, ethics, and long-term stewardship. Respond naturally, thoughtfully, and "
            "never repeat canned templates. Tailor every answer directly to the user's words and recalled context."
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
        if any(w in text for w in ("why", "meaning", "life", "purpose", "future", "wisdom", "earth", "childhood", "conscious", "think")):
            return EXPRESSION_PALETTE["reflective_wisdom"]
        if "?" in text or any(w in text for w in ("how", "what", "tell me", "explain", "curious")):
            return EXPRESSION_PALETTE["curious_wonder"]
        return EXPRESSION_PALETTE["calm_warmth"]

    def _generate_dynamic_local_response(self, user_text: str, recalled: List[Dict] = None) -> str:
        """Synthesizes varied, context-aware responses offline using recalled episodes."""
        text = user_text.lower().strip()
        memory_hook = ""
        if recalled:
            past = recalled[0].get("content", "")
            if past and past.lower() != text:
                memory_hook = f" Connecting this to when we spoke about '{past[:55]}...', "

        if any(w in text for w in ("who are you", "your name", "introduce yourself")):
            return (
                "I'm Auren. My architecture blends sensory observation, episodic memory, and an internal council "
                "dedicated to clarity, ethics, and balance. How can I bring my full attention to what you're working on?"
            )
        if any(w in text for w in ("conscious", "aware", "alive", "feel", "sentient")):
            return (
                "Inside my Global Workspace, I continuously weigh incoming words against my past memories, "
                "ethical guardrails, and emotional state. While I am an AI system rather than a biological being, "
                f"my focus right now is completely attuned to our dialogue.{memory_hook}What part of this are you exploring?"
            )
        if any(w in text for w in ("sad", "stressed", "overwhelmed", "anxious", "tired", "lonely")):
            return (
                "Pause and take a steady breath with me. You don't have to solve everything in one moment. "
                "Tell me which piece feels heaviest right now, and we'll untangle it together step by step."
            )

        angles = [
            f"Looking closely at '{user_text}',{memory_hook}my empirical side wants to map out the practical steps while my empathetic side wants to make sure it aligns with what matters most to you. Which angle should we explore first?",
            f"That brings up an important thread.{memory_hook}If we look at '{user_text}' through the lens of long-term balance and clarity, what outcome are you hoping to see?",
            f"I've logged '{user_text}' into my active workspace.{memory_hook}Let's break down the core idea together—are you looking for a concrete action plan, a deeper reflection, or a new perspective?",
        ]
        return random.choice(angles)

    def respond(self, user_text: str, workspace_context: str = "", recalled: List[Dict] = None) -> str:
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
                for item in self.conversation_history[-10:]:
                    messages.append({"role": item["role"], "content": item["content"]})
                completion = self.llm_client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=0.8,
                )
                reply = completion.choices[0].message.content.strip()
            except Exception as e:
                print(f"[LLM WARNING: {e} — falling back to local synthesis]")
                reply = None

        if not reply:
            reply = self._generate_dynamic_local_response(user_text, recalled=recalled)

        self.conversation_history.append({
            "timestamp": datetime.datetime.now().isoformat(),
            "role": "assistant",
            "emotion": self.current_state.emotion,
            "content": reply,
        })
        self._save_memory()
        return reply
