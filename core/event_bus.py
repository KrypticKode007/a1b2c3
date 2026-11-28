import threading, time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List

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
        self.published_count = 0

    def subscribe(self, topic: str, handler: Callable[[SystemEvent], None]):
        with self._lock:
            self._subs[topic].append(handler)

    def publish(self, topic: str, source: str, payload: Dict[str, Any]) -> SystemEvent:
        evt = SystemEvent(topic=topic, source=source, payload=payload)
        with self._lock:
            self.published_count += 1
            handlers = list(self._subs.get(topic, [])) + list(self._subs.get("*", []))
        for fn in handlers:
            try:
                fn(evt)
            except Exception:
                pass
        return evt
