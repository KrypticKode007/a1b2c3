import math
from typing import Dict, List


class MirrorNeuronSystem:
    """Simulates mirror neurons: maps observed user actions/speech into Auren's own
    64D latent motor-intent space to infer goals and build imitation traces."""

    INTENT_PROTOTYPES = {
        "explore_and_scan": ("look", "see", "scan", "camera", "check", "inspect", "find"),
        "move_or_navigate": ("move", "drive", "go", "turn", "forward", "stop", "navigate"),
        "learn_and_build": ("code", "build", "train", "learn", "fix", "test", "create"),
        "rest_and_conserve": ("sleep", "rest", "charge", "save", "battery", "quiet", "calm"),
    }

    def __init__(self):
        self.imitation_buffer: List[Dict[str, object]] = []
        self.last_inferred_intent: str = "observe_standby"
        self.mirror_resonance: float = 0.0

    def observe_and_mirror(self, signal_text: str, latent_vec: List[float]) -> Dict[str, object]:
        """Simulates the user's action internally and computes mirror resonance."""
        tokens = set(signal_text.lower().replace(",", " ").replace(".", " ").split())
        best_intent = "social_dialogue"
        best_hits = 0

        for intent, keywords in self.INTENT_PROTOTYPES.items():
            hits = sum(1 for kw in keywords if kw in tokens)
            if hits > best_hits:
                best_hits = hits
                best_intent = intent

        # Resonance scales with keyword match + L2 energy of shared latent vector
        energy = math.sqrt(sum(v * v for v in latent_vec)) if latent_vec else 0.0
        resonance = min(1.0, round(0.25 + (0.20 * best_hits) + (0.35 * energy), 3))

        self.last_inferred_intent = best_intent
        self.mirror_resonance = resonance
        self.imitation_buffer.append({"intent": best_intent, "resonance": resonance})
        if len(self.imitation_buffer) > 32:
            self.imitation_buffer.pop(0)

        return {
            "inferred_intent": best_intent,
            "mirror_resonance": resonance,
            "imitation_traces": len(self.imitation_buffer),
        }
