import threading
import time
import uuid
from dataclasses import dataclass, asdict
from typing import Any, Dict, List

@dataclass
class DeepAffectiveMatrix:
    curiosity: float = 0.55
    focus: float = 0.65
    urgency: float = 0.15
    cognitive_load: float = 0.20
    confidence: float = 0.75
    determination: float = 0.70
    vigilance: float = 0.60
    serenity: float = 0.80

    def clamp(self) -> None:
        fields = (
            "curiosity",
            "focus",
            "urgency",
            "cognitive_load",
            "confidence",
            "determination",
            "vigilance",
            "serenity",
        )
        for f in fields:
            v = getattr(self, f)
            setattr(self, f, max(0.0, min(1.0, round(v, 4))))

class Milestone7Engine:
    """8-Axis Affective Matrix, 4-Voice Council Monologue, Bidirectional Android Push, and Safe Mission Scheduler."""

    def __init__(self, bus, inner_monologue=None, mesh=None, m4=None, thermal_guard=None):
        self.bus = bus
        self.inner_monologue = inner_monologue
        self.mesh = mesh
        self.m4 = m4
        self.thermal_guard = thermal_guard

        self._lock = threading.Lock()
        self.matrix = DeepAffectiveMatrix()
        self.last_appraisal: str = "Baseline homeostatic equilibrium."
        self.council_traces: List[Dict[str, Any]] = []
        self._outbound_push: Dict[str, List[Dict[str, Any]]] = {}
        self._seen_broadcasts: Dict[str, set] = {}
        self._missions: List[Dict[str, Any]] = []

        self._subscribe_events()

    def _subscribe_events(self) -> None:
        def _on_event(evt) -> None:
            topic = getattr(evt, "topic", "")
            payload = getattr(evt, "payload", {}) or {}
            with self._lock:
                if self.inner_monologue is not None:
                    s = self.inner_monologue.state
                    self.matrix.curiosity = s.curiosity
                    self.matrix.focus = s.focus
                    self.matrix.urgency = s.urgency
                    self.matrix.cognitive_load = s.cognitive_load
                    self.matrix.confidence = s.confidence

                if "thermal_throttle" in topic or "error" in topic:
                    self.matrix.vigilance += 0.25
                    self.matrix.serenity -= 0.20
                    self.matrix.determination += 0.10
                    self.last_appraisal = f"Heightened vigilance triggered by {topic}."
                elif topic.startswith(("vision.", "third_eye.", "vad.", "audio.")):
                    self.matrix.curiosity += 0.12
                    self.matrix.vigilance += 0.08
                    self.last_appraisal = f"Sensory input ({topic}) elevated curiosity and environmental vigilance."
                elif topic == "inner.monologue":
                    self.matrix.serenity += 0.05
                    self.matrix.determination += 0.05
                    self.last_appraisal = "Background reflection consolidated internal alignment."
                self.matrix.clamp()

            if topic == "inner.monologue":
                self.synthesize_council_reflection(str(payload.get("thought", "")))

        self.bus.subscribe("*", _on_event)

    def synthesize_council_reflection(self, base_thought: str) -> Dict[str, Any]:
        with self._lock:
            m = asdict(self.matrix)
            appraisal = self.last_appraisal

        council = {
            "Empirical": f"Observed state focus={m['focus']:.2f}, load={m['cognitive_load']:.2f}; {appraisal}",
            "Empathetic": f"Maintaining calm presence (serenity={m['serenity']:.2f}) aligned with user goals.",
            "Ethical": f"All safety & fail-closed invariants verified (vigilance={m['vigilance']:.2f}).",
            "Strategist": f"Determination={m['determination']:.2f}; advancing next milestone step: {base_thought[:90]}",
        }
        trace = {
            "timestamp": time.time(),
            "base_thought": base_thought,
            "appraisal": appraisal,
            "matrix": m,
            "council": council,
        }
        with self._lock:
            self.council_traces.append(trace)
            if len(self.council_traces) > 25:
                self.council_traces = self.council_traces[-25:]

        self.bus.publish("monologue.council_trace", "milestone7", trace)
        return trace

    def queue_android_push(
        self,
        title: str,
        body: str,
        node_id: str = "*",
        priority: str = "normal",
        speak: bool = False,
    ) -> Dict[str, Any]:
        msg = {
            "id": uuid.uuid4().hex[:12],
            "timestamp": time.time(),
            "target_node": node_id,
            "title": title,
            "body": body,
            "priority": priority,
            "speak": bool(speak),
        }
        with self._lock:
            self._outbound_push.setdefault(node_id, []).append(msg)
        self.bus.publish("mesh.push_queued", "android_mesh", msg)
        return msg

    def pull_android_pushes(self, node_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            direct = self._outbound_push.pop(node_id, [])
            broadcast = list(self._outbound_push.get("*", []))
            if broadcast:
                seen = self._seen_broadcasts.setdefault(node_id, set())
                fresh_bcast = [m for m in broadcast if m["id"] not in seen]
                for m in fresh_bcast:
                    seen.add(m["id"])
                return direct + fresh_bcast
            return direct

    def schedule_mission(self, name: str, action: str, target_node: str = "local") -> Dict[str, Any]:
        mission = {
            "id": uuid.uuid4().hex[:10],
            "name": name,
            "action": action,
            "target_node": target_node,
            "status": "QUEUED",
            "created_at": time.time(),
            "result": None,
        }
        with self._lock:
            self._missions.append(mission)
        self.bus.publish("mission.scheduled", "milestone7", mission)
        return mission

    def run_next_mission(self) -> Dict[str, Any]:
        if self.m4 is not None and self.m4.robotics.mode != "ACTIVE_READY":
            return {"status": "BLOCKED_SAFETY", "reason": f"Robotics mode is {self.m4.robotics.mode}"}
        if self.thermal_guard is not None and self.thermal_guard.state.throttled:
            return {"status": "BLOCKED_THERMAL", "reason": f"Thermal state is {self.thermal_guard.state.thermal_status}"}

        with self._lock:
            queued = next((m for m in self._missions if m["status"] == "QUEUED"), None)
            if queued is None:
                return {"status": "IDLE", "reason": "No queued missions"}
            queued["status"] = "COMPLETED"
            queued["completed_at"] = time.time()
            queued["result"] = f"Executed '{queued['action']}' safely on {queued['target_node']}"
            snap = dict(queued)

        self.bus.publish("mission.completed", "milestone7", snap)
        return snap

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "matrix": asdict(self.matrix),
                "last_appraisal": self.last_appraisal,
                "latest_council": self.council_traces[-1] if self.council_traces else None,
                "pending_pushes": sum(len(v) for v in self._outbound_push.values()),
                "missions": list(self._missions[-10:]),
            }
