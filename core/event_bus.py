import threading, time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List

MAX_EVENT_DEPTH = 4

@dataclass
class SystemEvent:
    topic: str
    source: str
    payload: Dict[str, Any]
    timestamp: float = field(default_factory=time.time)

class EventBus:
    def __init__(self):
        self._subs: Dict[str, List[Callable[[SystemEvent], None]]] = defaultdict(list)
        self._lock = threading.RLock()
        self._local = threading.local()
        self.published_count = 0

    def subscribe(self, topic: str, handler: Callable[[SystemEvent], None]):
        with self._lock:
            self._subs[topic].append(handler)

    def publish(self, topic: str, source: str, payload: Dict[str, Any]) -> SystemEvent:
        evt = SystemEvent(topic=topic, source=source, payload=payload)
        depth = getattr(self._local, "depth", 0)
        if depth >= MAX_EVENT_DEPTH:
            return evt
        with self._lock:
            self.published_count += 1
            handlers = list(self._subs.get(topic, [])) + list(self._subs.get("*", []))
        self._local.depth = depth + 1
        try:
            for fn in handlers:
                try:
                    fn(evt)
                except Exception:
                    pass
        finally:
            self._local.depth = depth
        return evt
