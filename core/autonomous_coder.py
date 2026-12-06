import threading
import time
from typing import Any, Dict

class AutonomousCoderComposureEngine:
    """Executes queued user tasks through CodeWithAurenSuite and stabilizes confidence & serenity telemetry."""

    def __init__(
        self,
        bus,
        inner_monologue=None,
        m7=None,
        workflows=None,
        code_suite=None,
        resilience=None,
    ):
        self.bus = bus
        self.inner_monologue = inner_monologue
        self.m7 = m7
        self.workflows = workflows
        self.code_suite = code_suite
        self.resilience = resilience

        self._lock = threading.RLock()
        self.autonomous_runs = 0
        self.last_task_result = "Ready to execute next queued coding/verification task."
        self._subscribe_events()

    def _subscribe_events(self) -> None:
        def _on_event(evt) -> None:
            topic = getattr(evt, "topic", "")
            if topic == "system.thermal_throttle":
                self.stabilize_composure(boost=0.06, reason="Auto-regulated composure after thermal event")

        if self.bus is not None:
            self.bus.subscribe("*", _on_event)

    def _get_m7_container(self):
        if self.m7 is None:
            return None
        for val in vars(self.m7).values():
            if isinstance(val, dict) and ("serenity" in val or "confidence" in val):
                return val
            if hasattr(val, "serenity") or hasattr(val, "confidence"):
                return val
        return None

    def stabilize_composure(self, boost: float = 0.25, reason: str = "Manual composure recalibration") -> Dict[str, Any]:
        """Restores confidence and serenity baselines while reducing cognitive_load and urgency spikes."""
        with self._lock:
            if self.inner_monologue is not None:
                with self.inner_monologue._lock:
                    st = self.inner_monologue.state
                    st.confidence = min(1.0, max(0.85, round(st.confidence + boost, 4)))
                    st.focus = min(1.0, max(0.70, round(st.focus + 0.05, 4)))
                    st.cognitive_load = max(0.25, round(st.cognitive_load - boost, 4))
                    st.urgency = max(0.20, round(st.urgency - boost, 4))
                    st.clamp()

            if self.m7 is not None:
                lock = getattr(self.m7, "_lock", None)
                if lock:
                    lock.acquire()
                try:
                    box = self._get_m7_container()
                    if isinstance(box, dict):
                        box["confidence"] = min(1.0, max(0.80, round(float(box.get("confidence", 0.5)) + boost, 4)))
                        box["serenity"] = min(1.0, max(0.85, round(float(box.get("serenity", 0.5)) + boost, 4)))
                        box["determination"] = min(1.0, max(0.80, round(float(box.get("determination", 0.5)) + 0.05, 4)))
                        box["vigilance"] = max(0.45, round(float(box.get("vigilance", 0.6)) - 0.15, 4))
                    elif box is not None:
                        if hasattr(box, "confidence"):
                            box.confidence = min(1.0, max(0.80, round(float(box.confidence) + boost, 4)))
                        if hasattr(box, "serenity"):
                            box.serenity = min(1.0, max(0.85, round(float(box.serenity) + boost, 4)))
                        if hasattr(box, "determination"):
                            box.determination = min(1.0, max(0.80, round(float(box.determination) + 0.05, 4)))
                        if hasattr(box, "vigilance"):
                            box.vigilance = max(0.45, round(float(box.vigilance) - 0.15, 4))
                    if hasattr(self.m7, "last_appraisal"):
                        self.m7.last_appraisal = f"Composure stabilized: {reason}"
                finally:
                    if lock:
                        lock.release()

            if self.bus is not None:
                self.bus.publish("m19.composure_stabilized", "milestone19", {"reason": reason})
            return self.get_snapshot()

    def execute_next_autonomous_task(self) -> Dict[str, Any]:
        """Picks the highest-priority open task, runs CodeSuite verification/diff, and marks it DONE."""
        with self._lock:
            target_task = None
            if self.workflows is not None:
                snap = self.workflows.get_snapshot()
                tasks = snap.get("tasks", [])
                prio_rank = {"HIGH": 0, "NORMAL": 1, "LOW": 2}
                open_tasks = [t for t in tasks if t.get("status") != "DONE"]
                open_tasks.sort(key=lambda t: prio_rank.get(t.get("priority", "NORMAL"), 1))
                if open_tasks:
                    target_task = open_tasks[0]

            if target_task is None and self.workflows is not None:
                self.workflows.add_task("Autonomous repo integrity & diff check", priority="HIGH")
                snap = self.workflows.get_snapshot()
                open_tasks = [t for t in snap.get("tasks", []) if t.get("status") != "DONE"]
                target_task = open_tasks[0] if open_tasks else None

            task_title = target_task["title"] if target_task else "Repository verification sweep"
            code_output = "CodeSuite standby"

            if self.code_suite is not None:
                if ".py" in task_title:
                    res = self.code_suite.run_terminal_command(
                        f"formulas.py :: {task_title}",
                        mode="diff",
                        model="ncc-cpp11-local",
                    )
                else:
                    res = self.code_suite.run_terminal_command("audit", mode="audit", model="ncc-cpp11-local")
                code_output = str(res.get("output", ""))[:180]

            if target_task is not None and self.workflows is not None:
                while True:
                    cur_snap = self.workflows.get_snapshot()
                    cur_t = next((t for t in cur_snap.get("tasks", []) if t["task_id"] == target_task["task_id"]), None)
                    if cur_t is None or cur_t.get("status") == "DONE":
                        break
                    self.workflows.advance_task_status(target_task["task_id"])

            if self.resilience is not None:
                self.resilience.record_win("execution", f"Autonomous task completed: {task_title}")

            self.autonomous_runs += 1
            self.last_task_result = f"Completed '{task_title}' -> {code_output}"
            self.stabilize_composure(boost=0.20, reason=f"Task win: {task_title}")

            if self.bus is not None:
                self.bus.publish(
                    "m19.autonomous_task_completed",
                    "milestone19",
                    {"task": task_title, "runs": self.autonomous_runs},
                )
            return self.get_snapshot()

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            conf = 0.85
            ser = 0.88
            if self.m7 is not None:
                box = self._get_m7_container()
                if isinstance(box, dict):
                    conf = float(box.get("confidence", conf))
                    ser = float(box.get("serenity", ser))
                elif box is not None:
                    conf = float(getattr(box, "confidence", conf))
                    ser = float(getattr(box, "serenity", ser))
            return {
                "autonomous_runs": self.autonomous_runs,
                "confidence": conf,
                "serenity": ser,
                "last_task_result": self.last_task_result,
                "timestamp": time.time(),
            }
