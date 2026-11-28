from typing import Dict

CODE_KEYWORDS = ("python", "code", "script", "debug", "error", "math", "calculate", "algorithm", "sql", "function", "bug")

class SpecialistModelRouter:
    """Routes tasks across lightweight 4-bit models tuned for an 8GB unified-memory MacBook Neo."""
    def __init__(self, fast_model: str = "llama3.2:1b", logic_model: str = "qwen2.5-coder:3b"):
        self.fast_model = fast_model
        self.logic_model = logic_model

    def route(self, prompt: str) -> Dict[str, str]:
        low = (prompt or "").lower()
        if any(k in low for k in CODE_KEYWORDS) or len(low) > 180:
            return {
                "route": "logic_specialist",
                "model": self.logic_model,
                "reason": "Coding/math/deep reasoning detected (4-bit ~2.2GB footprint)",
            }
        return {
            "route": "fast_sensory",
            "model": self.fast_model,
            "reason": "Low-latency conversational turn (4-bit ~1.1GB footprint)",
        }
