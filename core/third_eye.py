import math
from typing import Any, Dict, List


def _finite_number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def summarize_observation(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    """Summarize available vision telemetry without inferring identity, intent, or hidden state."""
    if not isinstance(snapshot, dict):
        raise TypeError("Vision snapshot must be a dictionary")

    evidence = {
        key: snapshot.get(key)
        for key in ("timestamp", "camera_active", "face_count", "eyes_detected", "motion_score", "ambient_luminance")
        if snapshot.get(key) is not None
    }
    if not snapshot.get("camera_active"):
        return {
            "status": "unavailable",
            "observations": ["Camera telemetry is unavailable; no scene inference was made."],
            "evidence": evidence,
            "limitations": "This observer only summarizes supplied camera telemetry.",
        }

    observations: List[str] = []
    face_count = _finite_number(snapshot.get("face_count"))
    if face_count is not None:
        count = max(0, int(face_count))
        observations.append(
            f"The face detector reported {count} face{'s' if count != 1 else ''}."
            if count
            else "The face detector reported no faces; this does not establish that no person is present."
        )

    motion = _finite_number(snapshot.get("motion_score"))
    if motion is not None:
        if motion >= 8.0:
            observations.append("The frame-difference telemetry indicates substantial pixel change.")
        elif motion >= 2.0:
            observations.append("The frame-difference telemetry indicates some pixel change.")
        else:
            observations.append("The frame-difference telemetry indicates little pixel change.")

    luminance = _finite_number(snapshot.get("ambient_luminance"))
    if luminance is not None:
        if luminance < 40.0:
            observations.append("The measured frame luminance is low.")
        elif luminance > 180.0:
            observations.append("The measured frame luminance is high.")

    return {
        "status": "observed",
        "observations": observations or ["No supported observations are available in this snapshot."],
        "evidence": evidence,
        "limitations": (
            "Telemetry summaries only: no identity, emotion, intent, danger, or off-camera state is inferred. "
            "This is not a safety monitor."
        ),
    }
