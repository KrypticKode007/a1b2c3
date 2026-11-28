import math
import random
import time
from typing import Any, Dict, Tuple

ANATOMY_ATLAS: Dict[str, Dict[str, str]] = {
    "zygomaticus_major": {
        "region": "Mid-Face / Cheek",
        "nerve": "Facial Nerve (CN VII - Zygomatic branch)",
        "action": "Draws the angle of the mouth superiorly and posteriorly into a genuine Duchenne smile.",
        "rig_mapping": "smile_pull (+0.65), cheek_lift (+0.40)",
    },
    "orbicularis_oris": {
        "region": "Perioral / Lips",
        "nerve": "Facial Nerve (CN VII - Buccal & Marginal Mandibular branches)",
        "action": "Closes, purses, protrudes, and shapes the lips for bilabial consonants (M, B, P) and rounded vowels (O, U).",
        "rig_mapping": "lip_pucker, lip_seal",
    },
    "masseter": {
        "region": "Mandible / Jaw",
        "nerve": "Trigeminal Nerve (CN V3 - Mandibular division)",
        "action": "Elevates and stabilizes the mandible during speech articulation and vowel openness.",
        "rig_mapping": "jaw_open, jaw_tension",
    },
    "corrugator_supercilii": {
        "region": "Glabella / Brow",
        "nerve": "Facial Nerve (CN VII - Temporal branch)",
        "action": "Draws the eyebrows medially and inferiorly during deep concentration, empathy, or intensity.",
        "rig_mapping": "brow_furrow (-0.55)",
    },
    "frontalis": {
        "region": "Forehead / Upper Brow",
        "nerve": "Facial Nerve (CN VII - Temporal branch)",
        "action": "Elevates the eyebrows and widens the upper orbital field during curiosity, warmth, or surprise.",
        "rig_mapping": "brow_raise (+0.60)",
    },
    "orbicularis_oculi": {
        "region": "Periorbital / Eyelids",
        "nerve": "Facial Nerve (CN VII - Temporal & Zygomatic branches)",
        "action": "Controls voluntary and spontaneous blinking (150-220ms) and warm lower-lid engagement.",
        "rig_mapping": "blink_envelope, eye_warmth",
    },
    "vocal_folds": {
        "region": "Larynx / Glottis",
        "nerve": "Vagus Nerve (CN X - Recurrent Laryngeal branch)",
        "action": "Modulates fundamental frequency (F0 pitch) and subglottal airflow rate to convey human emotion.",
        "rig_mapping": "pitch_bias, rate_bias",
    },
}

class AnatomyMotorCortex:
    """Allows Auren to study human anatomy, introspect her speech/motion, and self-tune facial parameters."""

    def __init__(self):
        self.studied_topics = list(ANATOMY_ATLAS.keys())
        self.current_study_idx = 0
        self.self_tuned = {
            "smile_pull": 0.18,
            "brow_bias": 0.10,
            "expressiveness": 1.0,
            "pitch_offset": 0.0,
            "rate_offset": 0.0,
        }
        self.last_emotion = "serene"
        self.last_updated_ms = int(time.time() * 1000)

    def study_anatomy(self, query: str = "") -> Tuple[str, str]:
        low = query.lower()
        chosen_key = None
        for key in ANATOMY_ATLAS:
            if key.replace("_", " ") in low or key.split("_")[0] in low:
                chosen_key = key
                break
        if not chosen_key:
            chosen_key = self.studied_topics[self.current_study_idx % len(self.studied_topics)]
            self.current_study_idx += 1

        entry = ANATOMY_ATLAS[chosen_key]
        name = chosen_key.replace("_", " ").title()
        # Self-adjust facial rig to demonstrate the studied muscle
        if "zygomaticus" in chosen_key:
            self.self_tuned["smile_pull"] = 0.55
        elif "frontalis" in chosen_key:
            self.self_tuned["brow_bias"] = 0.45
        elif "corrugator" in chosen_key:
            self.self_tuned["brow_bias"] = -0.35
        self.last_updated_ms = int(time.time() * 1000)

        reply = (
            f"I have been studying the {name} in the {entry['region']}, innervated by the {entry['nerve']}. "
            f"Anatomically, it {entry['action'].lower()} I am actively mapping that to my {entry['rig_mapping']} right now."
        )
        return reply, "curious"

    def introspect_and_tune(self, user_text: str) -> Tuple[str, str]:
        low = user_text.lower()
        if any(w in low for w in ("smile", "warmer", "softer", "gentle", "happy")):
            self.self_tuned["smile_pull"] = min(0.75, self.self_tuned["smile_pull"] + 0.25)
            self.self_tuned["pitch_offset"] = min(0.18, self.self_tuned["pitch_offset"] + 0.06)
            self.self_tuned["expressiveness"] = min(1.45, self.self_tuned["expressiveness"] + 0.15)
            note = "I have engaged my zygomaticus major for a warmer smile and lifted my vocal pitch resonance."
            emo = "joyful"
        elif any(w in low for w in ("serious", "focused", "deeper", "calm", "lower")):
            self.self_tuned["smile_pull"] = 0.05
            self.self_tuned["brow_bias"] = -0.18
            self.self_tuned["pitch_offset"] = max(-0.18, self.self_tuned["pitch_offset"] - 0.07)
            self.self_tuned["rate_offset"] = max(-0.12, self.self_tuned["rate_offset"] - 0.05)
            note = "I have relaxed my lower facial tension, engaged subtle glabellar focus, and lowered my vocal cadence."
            emo = "serene"
        elif any(w in low for w in ("faster", "energetic", "expressive", "more movement")):
            self.self_tuned["expressiveness"] = min(1.5, self.self_tuned["expressiveness"] + 0.22)
            self.self_tuned["rate_offset"] = min(0.15, self.self_tuned["rate_offset"] + 0.06)
            note = "I have amplified my millisecond micro-expression range and quickened my syllabic articulation."
            emo = "joyful"
        else:
            note = (
                f"Right now I am modulating my facial rig at millisecond intervals—with smile tension at {self.self_tuned['smile_pull']:.2f}, "
                f"brow bias at {self.self_tuned['brow_bias']:.2f}, and expressiveness at {self.self_tuned['expressiveness']:.2f}x."
            )
            emo = "curious"
        self.last_updated_ms = int(time.time() * 1000)
        return note, emo

    def get_motor_state(self, emotion: str = "serene") -> Dict[str, Any]:
        self.last_emotion = emotion
        emo_mods = {
            "joyful": {"smile": 0.48, "brow": 0.25, "pitch": 0.14, "rate": 0.06},
            "passionate": {"smile": -0.10, "brow": -0.35, "pitch": 0.10, "rate": 0.10},
            "sad": {"smile": -0.25, "brow": -0.20, "pitch": -0.16, "rate": -0.12},
            "empathetic": {"smile": 0.15, "brow": -0.12, "pitch": -0.06, "rate": -0.06},
            "curious": {"smile": 0.22, "brow": 0.35, "pitch": 0.11, "rate": 0.02},
            "serene": {"smile": 0.18, "brow": 0.08, "pitch": 0.02, "rate": -0.02},
        }.get(emotion, {"smile": 0.18, "brow": 0.08, "pitch": 0.0, "rate": 0.0})

        return {
            "smile_pull": round(max(-0.4, min(0.85, self.self_tuned["smile_pull"] + emo_mods["smile"] * 0.6)), 3),
            "brow_bias": round(max(-0.6, min(0.7, self.self_tuned["brow_bias"] + emo_mods["brow"])), 3),
            "expressiveness": self.self_tuned["expressiveness"],
            "pitch_offset": round(self.self_tuned["pitch_offset"] + emo_mods["pitch"], 3),
            "rate_offset": round(self.self_tuned["rate_offset"] + emo_mods["rate"], 3),
            "studied_muscles": len(ANATOMY_ATLAS),
            "timestamp_ms": int(time.time() * 1000),
        }
