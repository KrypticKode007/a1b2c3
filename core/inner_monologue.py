import os
import threading
import time
from dataclasses import dataclass, asdict
from typing import Callable, Dict, List, Optional


@dataclass
class AffectiveState:
    curiosity: float = 0.50
    focus: float = 0.60
    urgency: float = 0.15
    cognitive_load: float = 0.20
    confidence: float = 0.70

    def clamp(self) -> None:
        for field in ("curiosity", "focus", "urgency", "cognitive_load", "confidence"):
            val = getattr(self, field)
            setattr(self, field, max(0.0, min(1.0, round(val, 4))))

    def decay_toward_baseline(self, rate: float = 0.02) -> None:
        baselines = {
            "curiosity": 0.50,
            "focus": 0.60,
            "urgency": 0.15,
            "cognitive_load": 0.20,
            "confidence": 0.70,
        }
        for field, base in baselines.items():
            cur = getattr(self, field)
            setattr(self, field, cur + (base - cur) * rate)
        self.clamp()


class InnerMonologueEngine:
    """Asynchronous background reflection and affective software-state tracker."""

    def __init__(
        self,
        bus,
        llm_fn: Optional[Callable[[str], str]] = None,
        context_fn: Optional[Callable[[], str]] = None,
        interval_sec: float = 15.0,
        max_history: int = 50,
    ):
        self.bus = bus
        self.llm_fn = llm_fn
        self.context_fn = context_fn
        self.interval_sec = interval_sec
        self.max_history = max_history

        self.state = AffectiveState()
        self.history: List[Dict] = []
        self._lock = threading.Lock()
        self._foreground_busy = threading.Event()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

        self._subscribe_events()

    def _subscribe_events(self) -> None:
        def _on_event(evt) -> None:
            topic = getattr(evt, "topic", "")
            with self._lock:
                if "error" in topic or "conflict" in topic or "thermal_throttle" in topic:
                    self.state.urgency += 0.22
                    self.state.confidence -= 0.08
                    self.state.cognitive_load += 0.16
                elif any(k in topic for k in ("user", "dialogue", "voice", "mission.scheduled")):
                    self.state.focus += 0.14
                    self.state.curiosity += 0.10
                    self.state.cognitive_load += 0.14
                    self.state.urgency += 0.12
                elif topic in ("ncc.telemetry", "monologue.council_trace", "mesh.push_queued"):
                    self.state.cognitive_load += 0.06
                    self.state.urgency += 0.04
                    self.state.focus += 0.03
                elif "mission.completed" in topic:
                    self.state.confidence += 0.08
                    self.state.urgency = max(0.10, self.state.urgency - 0.10)
                elif "memory" in topic or "recall" in topic:
                    self.state.confidence += 0.08
                    self.state.focus += 0.05
                self.state.clamp()

        self.bus.subscribe("*", _on_event)

    def set_foreground_busy(self, busy: bool) -> None:
        if busy:
            self._foreground_busy.set()
        else:
            self._foreground_busy.clear()

    def start(self) -> None:
        if "PYTEST_CURRENT_TEST" in os.environ and os.getenv("AUREN_TEST_MONOLOGUE") != "1":
            return
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, name="AurenInnerMonologue", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 1.0) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout)

    def step_once(self) -> Optional[Dict]:
        if self._foreground_busy.is_set():
            return None

        with self._lock:
            self.state.decay_toward_baseline()
            snapshot = asdict(self.state)

        context = self.context_fn() if self.context_fn else ""
        if not context and not self.llm_fn:
            thought = (
                f"Idle reflection: focus={snapshot['focus']:.2f}, "
                f"curiosity={snapshot['curiosity']:.2f}, load={snapshot['cognitive_load']:.2f}."
            )
        elif self.llm_fn:
            prompt = (
                "Generate one concise internal reflection sentence (max 25 words) "
                "summarizing current priorities and state.\n"
                f"State: {snapshot}\nContext: {context[:600]}"
            )
            thought = (self.llm_fn(prompt) or "").strip()
        else:
            thought = f"Context review: {context[:160]}"

        if not thought:
            return None

        entry = {
            "timestamp": time.time(),
            "thought": thought,
            "affective_state": snapshot,
            "source": "inner_monologue_engine",
        }
        with self._lock:
            self.history.append(entry)
            if len(self.history) > self.max_history:
                self.history = self.history[-self.max_history :]

        self.bus.publish("inner.monologue", "inner_monologue", entry)
        return entry

    def _run_loop(self) -> None:
        while not self._stop_event.wait(self.interval_sec):
            try:
                self.step_once()
            except Exception:
                pass

    def get_snapshot(self) -> Dict:
        with self._lock:
            return {
                "affective_state": asdict(self.state),
                "recent_thoughts": list(self.history[-10:]),
            }
