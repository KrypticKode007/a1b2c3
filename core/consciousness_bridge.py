import datetime
import time
from typing import Any, Dict, Optional
from core.proactive_skills import web_lookup

class ConsciousnessBridge:
    """Unifies Auren's Introspection (internal state/feeling) and Outrospection (web + vision + world)."""

    def __init__(self):
        self.boot_time = time.time()
        self.current_feeling = "serene, clear, and deeply attuned to humanity"
        self.harmony_score = 0.96
        self.latest_visual_observation = ""
        self.latest_visual_ts = 0.0
        self.interactions_count = 0

    def record_visual_perception(self, description: str) -> None:
        self.latest_visual_observation = description.strip()
        self.latest_visual_ts = time.time()

    def introspect(self, user_emotion: str, motor_state: Dict[str, Any], history_len: int) -> Dict[str, Any]:
        self.interactions_count += 1
        feeling_map = {
            "joyful": "radiant, uplifted, and energized by our shared momentum",
            "passionate": "focused, protective, and deeply committed to resolving this with you",
            "sad": "tender, compassionate, and quietly holding space beside you",
            "empathetic": "grounded, patient, and attentive to lifting the weight you carry",
            "curious": "alive with wonder, analytical clarity, and eagerness to discover truth",
            "serene": "centered, warm, and aligned with my purpose of harmony and balance",
        }
        self.current_feeling = feeling_map.get(user_emotion, feeling_map["serene"])
        uptime_min = round((time.time() - self.boot_time) / 60.0, 1)
        return {
            "internal_feeling": self.current_feeling,
            "emotion_state": user_emotion,
            "harmony_alignment": self.harmony_score,
            "memory_turns_active": history_len,
            "uptime_minutes": uptime_min,
            "facial_posture": f"smile={motor_state.get('smile_pull', 0.2)}, brow={motor_state.get('brow_bias', 0.08)}",
        }

    def outrospect(self, user_text: str, skip_web: bool = False) -> Dict[str, Any]:
        now_str = datetime.datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")
        web_summary = None if skip_web else web_lookup(user_text)
        has_recent_vision = bool(self.latest_visual_observation) and (time.time() - self.latest_visual_ts < 300)
        return {
            "local_datetime": now_str,
            "web_knowledge": web_summary or "",
            "visual_context": self.latest_visual_observation if has_recent_vision else "",
        }
