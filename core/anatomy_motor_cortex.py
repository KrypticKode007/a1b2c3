import time
from typing import Any, Dict, Optional, Tuple

ANATOMY_ATLAS: Dict[str, Dict[str, str]] = {
    "orbicularis_oris_bilabial": {
        "region": "Lips / Perioral Ring",
        "nerve": "Facial Nerve (CN VII - Buccal branch)",
        "action": "Seals the upper and lower vermilion borders inward for M, B, and P sounds, then releases cleanly into vowels.",
        "rig_mapping": "lip_seal, lip_round",
    },
    "zygomaticus_and_risorius": {
        "region": "Cheeks & Mouth Corners",
        "nerve": "Facial Nerve (CN VII - Zygomatic & Buccal branches)",
        "action": "Draws lip corners laterally and upward for front spread vowels (E, I) and warm joyful speech.",
        "rig_mapping": "smile_pull, lip_spread",
    },
    "masseter_and_pterygoids": {
        "region": "Mandible / Jaw Hinge",
        "nerve": "Trigeminal Nerve (CN V3)",
        "action": "Drops the jaw smoothly on open vowels (A, O) while keeping upper facial structures anchored.",
        "rig_mapping": "jaw_aperture, articulation_depth",
    },
    "laryngeal_vocal_folds": {
        "region": "Larynx / Vocal Tract",
        "nerve": "Vagus Nerve (CN X - Recurrent & Superior Laryngeal)",
        "action": "Stretches vocal folds to raise pitch during joy or curiosity, and relaxes tension for warm, calm, or somber tones.",
        "rig_mapping": "pitch_offset, rate_offset, breath_pause",
    },
    "frontalis_and_corrugator": {
        "region": "Forehead & Glabella",
        "nerve": "Facial Nerve (CN VII - Temporal branch)",
        "action": "Lifts brows during open inquiry and draws them gently inward during empathy or serious focus.",
        "rig_mapping": "brow_bias, expressiveness",
    },
}

SITUATIONAL_PROFILES: Dict[str, Dict[str, float]] = {
    "joyful": {"smile": 0.55, "brow": 0.28, "pitch": 0.16, "rate": 0.07, "articulation": 1.15},
    "passionate": {"smile": -0.08, "brow": -0.32, "pitch": 0.12, "rate": 0.11, "articulation": 1.25},
    "sad": {"smile": -0.26, "brow": -0.18, "pitch": -0.16, "rate": -0.13, "articulation": 0.80},
    "empathetic": {"smile": 0.20, "brow": -0.10, "pitch": -0.05, "rate": -0.07, "articulation": 0.92},
    "curious": {"smile": 0.26, "brow": 0.36, "pitch": 0.14, "rate": 0.03, "articulation": 1.08},
    "serene": {"smile": 0.22, "brow": 0.08, "pitch": 0.02, "rate": -0.02, "articulation": 1.00},
}

class AnatomyMotorCortex:
    """Studies human vocal acoustics and mouth positioning, adapting Auren's speech and 3D rig."""

    def __init__(self):
        self.studied_topics = list(ANATOMY_ATLAS.keys())
        self.study_idx = 0
        self.self_tuned = {
            "smile_pull": 0.20,
            "brow_bias": 0.08,
            "expressiveness": 1.05,
            "articulation_depth": 1.05,
            "pitch_offset": 0.0,
            "rate_offset": 0.0,
        }
        self.observed_user_vocals: Dict[str, Any] = {"energy": 0.0, "brightness": 0.5, "pace": "balanced"}

    def observe_human_vocals(self, vocal_profile: Dict[str, Any]) -> Optional[str]:
        if not vocal_profile:
            return None
        energy = float(vocal_profile.get("energy", 0.0))
        bright = float(vocal_profile.get("brightness", 0.5))
        wpm = float(vocal_profile.get("wpm", 135.0))
        self.observed_user_vocals = {"energy": round(energy, 3), "brightness": round(bright, 3), "wpm": round(wpm, 1)}

        # Adapt Auren's articulatory & vocal response to human vocal cues
        if energy > 0.35 and wpm > 155:
            self.self_tuned["articulation_depth"] = 1.22
            return "passionate" if bright < 0.48 else "joyful"
        if energy < 0.12 and wpm < 115:
            self.self_tuned["articulation_depth"] = 0.88
            return "empathetic"
        if bright > 0.62:
            self.self_tuned["articulation_depth"] = 1.12
            return "curious"
        return None

    def study_anatomy(self, query: str = "") -> Tuple[str, str]:
        low = query.lower()
        chosen = next((k for k in ANATOMY_ATLAS if k.split("_")[0] in low), None)
        if not chosen:
            chosen = self.studied_topics[self.study_idx % len(self.studied_topics)]
            self.study_idx += 1

        entry = ANATOMY_ATLAS[chosen]
        name = chosen.replace("_", " ").title()
        if "orbicularis" in chosen:
            self.self_tuned["articulation_depth"] = 1.25
        elif "zygomaticus" in chosen:
            self.self_tuned["smile_pull"] = 0.52
        elif "frontalis" in chosen:
            self.self_tuned["brow_bias"] = 0.42

        reply = (
            f"I am studying the {name} in the {entry['region']}, guided by the {entry['nerve']}. "
            f"In human speech, it {entry['action'].lower()} I am applying that exact muscle balance to my {entry['rig_mapping']} now."
        )
        return reply, "curious"

    def introspect_and_tune(self, user_text: str) -> Tuple[str, str]:
        low = user_text.lower()
        if any(w in low for w in ("smile", "warmer", "softer", "gentle", "happy")):
            self.self_tuned["smile_pull"] = min(0.75, self.self_tuned["smile_pull"] + 0.24)
            self.self_tuned["pitch_offset"] = min(0.18, self.self_tuned["pitch_offset"] + 0.06)
            return "I have engaged my zygomaticus muscles for a warmer smile and softened my vocal onset.", "joyful"
        if any(w in low for w in ("serious", "focused", "deeper", "calm", "lower")):
            self.self_tuned["smile_pull"] = 0.06
            self.self_tuned["brow_bias"] = -0.16
            self.self_tuned["pitch_offset"] = max(-0.18, self.self_tuned["pitch_offset"] - 0.07)
            self.self_tuned["rate_offset"] = max(-0.12, self.self_tuned["rate_offset"] - 0.05)
            return "I have relaxed my lip corners, focused my brow posture, and lowered my vocal pitch.", "serene"
        return (
            f"My vocal and facial cortex is active—articulation depth at {self.self_tuned['articulation_depth']:.2f}, "
            f"smile tension at {self.self_tuned['smile_pull']:.2f}, and last observed human vocal energy at {self.observed_user_vocals['energy']:.2f}.",
            "curious",
        )

    def get_motor_state(self, emotion: str = "serene") -> Dict[str, Any]:
        prof = SITUATIONAL_PROFILES.get(emotion, SITUATIONAL_PROFILES["serene"])
        return {
            "smile_pull": round(max(-0.35, min(0.85, self.self_tuned["smile_pull"] + prof["smile"] * 0.55)), 3),
            "brow_bias": round(max(-0.55, min(0.65, self.self_tuned["brow_bias"] + prof["brow"])), 3),
            "expressiveness": self.self_tuned["expressiveness"],
            "articulation_depth": round(self.self_tuned["articulation_depth"] * prof["articulation"], 3),
            "pitch_offset": round(self.self_tuned["pitch_offset"] + prof["pitch"], 3),
            "rate_offset": round(self.self_tuned["rate_offset"] + prof["rate"], 3),
            "timestamp_ms": int(time.time() * 1000),
        }
