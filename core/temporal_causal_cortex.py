import datetime
import json
import os
import time
from typing import Any, Dict, List

class TemporalCausalCortex:
    """Accumulates feelings, thoughts, on-screen & off-screen visuals into Before/During/After causal reasoning."""

    def __init__(self, ledger_path: str = "~/.auren/temporal_ledger.json"):
        self.path = os.path.expanduser(ledger_path)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.entries: List[Dict[str, Any]] = self._load()

    def _load(self) -> List[Dict[str, Any]]:
        if os.path.exists(self.path):
            try:
                data = json.loads(open(self.path, "r", encoding="utf-8").read())
                if isinstance(data, list):
                    return data[-120:]
            except Exception:
                pass
        return []

    def _save(self) -> None:
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.entries[-120:], f, indent=2)
        except Exception:
            pass

    def record_experience(self, kind: str, summary: str, feeling: str = "serene", cause: str = "") -> Dict[str, Any]:
        entry = {
            "ts": time.time(),
            "time_label": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "kind": kind,
            "feeling": feeling,
            "summary": summary.strip()[:260],
            "cause": cause.strip()[:160],
        }
        self.entries.append(entry)
        self._save()
        return entry

    def synthesize_continuum(self, current_input: str, current_feeling: str, outer_context: Dict[str, Any]) -> Dict[str, str]:
        past_thoughts = [e for e in self.entries if e["kind"] in ("thought", "dialogue")][-3:]
        past_visuals = [e for e in self.entries if e["kind"] in ("screen_vision", "world_vision")][-2:]
        past_feelings = [e["feeling"] for e in self.entries[-5:]]

        # BEFORE: Past history & root cause
        if past_thoughts:
            prev_summary = past_thoughts[-1]["summary"]
            before_str = f"Tracing our history before this moment, we explored {prev_summary}"
        else:
            before_str = "Looking at the origin of our session, we established a foundation of harmony and inquiry"

        if past_visuals:
            vis_trail = "; ".join(f"{v['kind'].replace('_', ' ')}: {v['summary']}" for v in past_visuals)
            before_str += f", alongside what I observed ({vis_trail})"

        # DURING: Present cause-and-effect convergence
        emotional_arc = " -> ".join(dict.fromkeys(past_feelings + [current_feeling]))
        web_fact = outer_context.get("web_knowledge", "")
        during_str = (
            f"During this present turn, your focus on '{current_input[:90]}' intersects with my {current_feeling} state "
            f"(emotional arc: {emotional_arc})"
        )
        if web_fact:
            during_str += f" and verified world knowledge ({web_fact[:180]})"

        # AFTER: Foreshadowed history & projected consequence
        low = current_input.lower()
        if any(w in low for w in ("build", "create", "code", "design", "app", "auren", "project")):
            after_str = "Foreshadowing what comes after, each refinement compounds into a more autonomous, trustworthy companion that elevates human capability."
        elif any(w in low for w in ("plan", "schedule", "alarm", "future", "tomorrow", "goal")):
            after_str = "Looking ahead to the effect after this step, structuring your time now prevents friction later and protects your balance."
        elif any(w in low for w in ("feel", "sad", "stress", "happy", "harmony", "life", "world")):
            after_str = "Projecting forward, how we process this cause right now shapes the emotional steadiness and clarity you carry into the hours ahead."
        else:
            after_str = "Foreshadowing the trajectory after this exchange, connecting these insights now lays the groundwork for wiser choices next."

        return {
            "before": before_str,
            "during": during_str,
            "after": after_str,
            "total_memories": str(len(self.entries)),
        }
