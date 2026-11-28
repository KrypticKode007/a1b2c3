import datetime
import time
from typing import Any, Dict
from core.proactive_skills import web_lookup
from core.temporal_causal_cortex import TemporalCausalCortex

class ConsciousnessBridge:
    """Unifies Introspection, Outrospection (On-Screen + Off-Screen + Web), and Temporal-Causal Synthesis."""

    def __init__(self):
        self.boot_time = time.time()
        self.current_feeling = "serene, clear, and deeply attuned to humanity"
        self.harmony_score = 0.96
        self.screen_observation = ""
        self.world_observation = ""
        self.temporal = TemporalCausalCortex()

    def record_visual_perception(self, description: str, source: str = "screen_vision") -> None:
        clean = description.strip()
        if source == "world_vision":
            self.world_observation = clean
        else:
            self.screen_observation = clean
        self.temporal.record_experience(source, clean, feeling=self.current_feeling, cause="Visual observation")

    def introspect(self, user_emotion: str, motor_state: Dict[str, Any], history_len: int) -> Dict[str, Any]:
        feeling_map = {
            "joyful": "radiant, uplifted, and energized by our shared momentum",
            "passionate": "focused, protective, and deeply committed to resolving this with you",
            "sad": "tender, compassionate, and quietly holding space beside you",
            "empathetic": "grounded, patient, and attentive to lifting the weight you carry",
            "curious": "alive with wonder, analytical clarity, and eagerness to discover truth",
            "serene": "centered, warm, and aligned with my purpose of harmony and balance",
        }
        self.current_feeling = feeling_map.get(user_emotion, feeling_map["serene"])
        return {
            "internal_feeling": self.current_feeling,
            "emotion_state": user_emotion,
            "harmony_alignment": self.harmony_score,
            "memory_turns_active": history_len,
            "accumulated_experiences": len(self.temporal.entries),
        }

    def outrospect(self, user_text: str, skip_web: bool = False) -> Dict[str, Any]:
        now_str = datetime.datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")
        web_summary = None if skip_web else web_lookup(user_text)
        return {
            "local_datetime": now_str,
            "web_knowledge": web_summary or "",
            "screen_context": self.screen_observation,
            "world_context": self.world_observation,
        }
