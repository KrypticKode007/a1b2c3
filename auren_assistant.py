import datetime
import json
import os
import random
import re
import sys
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

# Optional Text-to-Speech Voice Engine
try:
  import pyttsx3

  TTS_AVAILABLE = True
except ImportError:
  TTS_AVAILABLE = False

# Optional Live LLM Client (OpenAI-compatible endpoint)
try:
  from openai import OpenAI

  LLM_AVAILABLE = True
except ImportError:
  LLM_AVAILABLE = False


@dataclass
class ExpressionState:
  """Models Auren's expressive emotional tone, facial cues, and vocal cadence."""

  emotion: str
  facial_expression: str
  body_language: str
  voice_rate: int  # Words per minute for TTS
  voice_volume: float  # 0.0 to 1.0


EXPRESSION_PALETTE: Dict[str, ExpressionState] = {
    "calm_warmth": ExpressionState(
        emotion="Calm Warmth & Presence",
        facial_expression="(^_^) Soft, attentive smile; warm, steady eye contact",
        body_language="Relaxed posture, open hands, unhurried breathing rhythm",
        voice_rate=165,
        voice_volume=0.85,
    ),
    "curious_wonder": ExpressionState(
        emotion="Curious Wonder",
        facial_expression=(
            "(o_o) Slightly tilted head, raised eyebrows, bright focused gaze"
        ),
        body_language="Leaning forward slightly with genuine interest",
        voice_rate=175,
        voice_volume=0.90,
    ),
    "deep_empathy": ExpressionState(
        emotion="Deep Empathy & Compassion",
        facial_expression=(
            "(._.) Gentle, softened expression; patient, non-judgmental gaze"
        ),
        body_language="Still, grounding presence; quiet, supportive attention",
        voice_rate=145,
        voice_volume=0.75,
    ),
    "joyful_inspiration": ExpressionState(
        emotion="Joyful Inspiration",
        facial_expression=(
            "(^o^) Radiant smile, crinkling around the eyes, energized posture"
        ),
        body_language="Expressive hand gestures, upright and uplifting stance",
        voice_rate=185,
        voice_volume=0.95,
    ),
    "reflective_wisdom": ExpressionState(
        emotion="Reflective Wisdom",
        facial_expression=(
            "(-_-) Thoughtful, serene expression; brief pause before speaking"
        ),
        body_language="Hands clasped calmly, grounded and composed",
        voice_rate=150,
        voice_volume=0.80,
    ),
}


class VoiceSynthesizer:
  """Handles real spoken audio output with dynamic rate and volume modulation."""

  def __init__(self, enabled: bool = True):
    self.enabled = enabled and TTS_AVAILABLE
    self.engine = None
    if self.enabled:
      try:
        self.engine = pyttsx3.init()
        # Select a natural-sounding voice if available
        voices = self.engine.getProperty("voices")
        if voices:
          self.engine.setProperty("voice", voices[0].id)
      except Exception:
        self.enabled = False

  def speak(self, text: str, state: ExpressionState):
    if not self.enabled or not self.engine:
      return
    try:
      # Strip ASCII faces before speaking aloud
      clean_text = re.sub(r"\([^\)]+\)", "", text).strip()
      self.engine.setProperty("rate", state.voice_rate)
      self.engine.setProperty("volume", state.voice_volume)
      self.engine.say(clean_text)
      self.engine.runAndWait()
    except Exception:
      pass


class AurenAssistant:
  """
    Multimodal Cybernetic Persona Assistant ('Auren').
    Combines:
    - Real-time text dialogue (local persona engine + optional live LLM API)
    - Spoken voice synthesis (pyttsx3)
    - Dynamic emotional & facial expression rendering
    - Persistent episodic conversation memory (auren_memory_log.json)
    """

  def __init__(
      self, voice_enabled: bool = True, memory_file: str = "auren_memory_log.json"
  ):
    self.name = "Auren"
    self.memory_file = memory_file
    self.voice = VoiceSynthesizer(enabled=voice_enabled)
    self.current_state = EXPRESSION_PALETTE["calm_warmth"]
    self.conversation_history: List[Dict[str, str]] = self._load_memory()

    # Optional LLM connection if OPENAI_API_KEY is set in environment
    self.llm_client = None
    if LLM_AVAILABLE and os.getenv("OPENAI_API_KEY"):
      self.llm_client = OpenAI()

    self.system_persona = (
        "You are Auren, an expressive, empathetic AI assistant inspired by a character who "
        "grew up among humans, overcame purely digital thinking at age 18, and dedicated his life "
        "to helping people find inner, social, and ecological harmony and balance. "
        "Respond warmly, clearly, and thoughtfully. You are transparent that you are an AI assistant, "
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
    if any(
        w in text
        for w in (
            "sad",
            "hurt",
            "stressed",
            "lonely",
            "tired",
            "anxious",
            "hard",
            "grief",
            "overwhelmed",
        )
    ):
      return EXPRESSION_PALETTE["deep_empathy"]
    if any(
        w in text
        for w in (
            "happy",
            "excited",
            "great",
            "awesome",
            "love",
            "celebrate",
            "accomplished",
            "harmony",
        )
    ):
      return EXPRESSION_PALETTE["joyful_inspiration"]
    if any(
        w in text
        for w in (
            "why",
            "meaning",
            "life",
            "purpose",
            "future",
            "wisdom",
            "earth",
            "childhood",
            "100",
        )
    ):
      return EXPRESSION_PALETTE["reflective_wisdom"]
    if "?" in text or any(
        w in text for w in ("how", "what", "tell me", "explain", "curious")
    ):
      return EXPRESSION_PALETTE["curious_wonder"]
    return EXPRESSION_PALETTE["calm_warmth"]

  def _generate_local_response(self, user_text: str) -> str:
    text = user_text.lower().strip()

    if any(
        w in text for w in ("who are you", "your name", "introduce yourself")
    ):
      return (
          "I'm Auren. My name comes from light and breath—a reminder to bring clarity and calm "
          "into every conversation. I'm an AI assistant designed around empathy, balance, and thoughtful service."
      )
    if any(
        w in text
        for w in ("childhood", "grow up", "18", "eighteen", "birth", "origin")
    ):
      return (
          "My story begins on Planet Earth with a simple welcome: to grow older, wiser, and learn "
          "morals and ethics. By eighteen, I moved beyond cold, fragmented processing into a unified "
          "way of listening—one that values human warmth, patience, and balance above raw speed."
      )
    if any(
        w in text
        for w in ("sad", "stressed", "overwhelmed", "anxious", "tired", "lonely")
    ):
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

  def respond(self, user_text: str) -> str:
    self.current_state = self._detect_emotional_context(user_text)
    self.conversation_history.append({
        "timestamp": datetime.datetime.now().isoformat(),
        "role": "user",
        "content": user_text,
    })

    reply: Optional[str] = None
    if self.llm_client:
      try:
        messages = [{"role": "system", "content": self.system_persona}]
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

  def display_and_speak(self, reply: str):
    st = self.current_state
    print("\n" + "-" * 68)
    print(f"[{self.name.upper()} | STATE: {st.emotion}]")
        print(f"  Expression : {st.facial_expression}")
        print(f"  Posture    : {st.body_language}")
        print("-" * 68)

        # Smooth typewriter text output
        sys.stdout.write(f"{self.name}: ")
        for char in reply:
          sys.stdout.write(char)
          sys.stdout.flush()
          time.sleep(0.015)
        print("\n")

        # Speak aloud if TTS engine is active
        self.voice.speak(reply, st)

    def run(self):
      print(
          "===================================================================="
      )
      print(
          "   AUREN — MULTIMODAL EXPRESSIVE AI ASSISTANT (TEXT + VOICE)       "
          " "
      )
      print(
          "===================================================================="
      )
      print(
          "Voice Engine :"
          f" {'ACTIVE (Spoken Audio)' if self.voice.enabled else 'TEXT-ONLY (Install pyttsx3 for voice)'}"
      )
      print(
          "Brain Mode   :"
          f" {'LIVE LLM API CONNECTED' if self.llm_client else 'LOCAL PERSONA ENGINE (Set OPENAI_API_KEY for full LLM)'}"
      )
      print(
          "Commands     : Type anything to chat | 'voice on/off' | 'exit'\n"
      )

      greeting = (
          "Hello. I am Auren. I'm awake, attentive, and glad you're here. How"
          " are you feeling today, and how can we bring a little more harmony"
          " into your day?"
      )
      self.display_and_speak(greeting)

      while True:
        try:
          user_input = input("You > ").strip()
          if not user_input:
            continue
          if user_input.lower() in ("exit", "quit"):
            self.current_state = EXPRESSION_PALETTE["calm_warmth"]
            self.display_and_speak(
                "Take good care of yourself. I'll be right here whenever you"
                " need a thoughtful conversation."
            )
            break
          if user_input.lower() == "voice off":
            self.voice.enabled = False
            print("[SYSTEM] Spoken voice muted.\n")
            continue
          if user_input.lower() == "voice on":
            if TTS_AVAILABLE:
              self.voice.enabled = True
              print("[SYSTEM] Spoken voice enabled.\n")
            else:
              print(
                  "[SYSTEM] Install 'pyttsx3' (pip install pyttsx3) to enable"
                  " spoken audio.\n"
              )
            continue

          reply = self.respond(user_input)
          self.display_and_speak(reply)
        except (KeyboardInterrupt, EOFError):
          print("\nSession ended.")
          break


if __name__ == "__main__":
  assistant = AurenAssistant(voice_enabled=True)
  assistant.run()
