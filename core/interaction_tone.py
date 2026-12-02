from typing import Dict, Tuple


_TONE_CUES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("frustrated", ("frustrated", "annoyed", "angry", "this isn't working", "this is broken")),
    ("sad", ("sad", "hurt", "lonely", "grieving", "feeling down")),
    ("excited", ("excited", "awesome", "can't wait", "looking forward to", "love this")),
    ("curious", ("curious", "wondering", "how does", "why does", "what if")),
    ("appreciative", ("thank you", "thanks", "appreciate it", "grateful")),
)


def classify_text_tone(text: str) -> Dict[str, str]:
    """Return a literal text-cue label, not a claim about anyone's inner state."""
    normalized = text.casefold()
    for label, cues in _TONE_CUES:
        for cue in cues:
            if cue in normalized:
                return {"label": label, "cue": cue}
    return {"label": "neutral", "cue": "no configured cue matched"}
