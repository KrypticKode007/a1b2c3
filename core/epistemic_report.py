import time
from typing import Any, Dict, Iterable


_SEMANTIC_SCORE_THRESHOLD = 0.15
_COGNITIVE_SCORE_THRESHOLD = 0.45
_MAX_EXCERPT_LENGTH = 240


def _excerpt(text: Any) -> str:
    value = str(text)
    if len(value) <= _MAX_EXCERPT_LENGTH:
        return value
    return value[:_MAX_EXCERPT_LENGTH - 3] + "..."


def build_epistemic_report(
    *,
    response: str | None,
    response_kind: str,
    provider: str,
    model: str,
    workspace: Dict[str, Any],
    semantic_hits: Iterable,
    cognitive_hits: Iterable[Dict[str, Any]],
    tools_used: Iterable[Dict[str, Any]] = (),
) -> Dict[str, Any]:
    """Build an auditable source summary without assigning uncalibrated truth confidence."""
    semantic_sources = [
        {
            "type": "semantic_memory",
            "kind": _kind,
            "score": float(score),
            "score_meaning": "retrieval relevance, not truth probability",
            "excerpt": _excerpt(content),
        }
        for score, _kind, content in semantic_hits
        if score >= _SEMANTIC_SCORE_THRESHOLD and not content.startswith("User: ")
    ]
    cognitive_sources = [
        {
            "type": "cognitive_memory",
            "score": float(hit["score"]),
            "score_meaning": "retrieval relevance, not truth probability",
            "excerpt": _excerpt(hit["content"]),
        }
        for hit in cognitive_hits
        if hit["score"] >= _COGNITIVE_SCORE_THRESHOLD
        and not hit["content"].startswith("User: ")
    ]
    focus = workspace.get("focus", "none")
    focus_signal = next(
        (
            {
                "producer": signal.get("producer", signal.get("module", "unknown")),
                "provenance": signal.get("provenance", "unknown"),
                "source_ref": signal.get("source_ref", "unknown"),
                "evidence_status": signal.get("evidence_status", "unknown"),
            }
            for signal in workspace.get("candidate_scores", [])
            if signal.get("module") == focus
        ),
        None,
    )
    sources = {
        "semantic_memory": semantic_sources,
        "cognitive_memory": cognitive_sources,
        "attention_focus": {"name": focus, "signal": focus_signal},
        "tools": list(tools_used),
    }
    limitations = [
        "The response was not independently fact-checked.",
        "No calibrated truth-confidence estimate was computed.",
        "Retrieved records may be incomplete, stale, or incorrect.",
    ]
    if not semantic_sources and not cognitive_sources:
        limitations.append("No retrieved memory passed the configured relevance filters.")

    return {
        "recorded_at": time.time(),
        "status": "available" if response is not None else "no_response",
        "response": response,
        "response_kind": response_kind,
        "provider": provider,
        "model": model,
        "sources": sources,
        "limitations": limitations,
    }
