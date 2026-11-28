import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List

@dataclass
class ToolSpec:
    name: str
    description: str
    fn: Callable[..., Any]
    calls: int = 0
    failures: int = 0
    avg_ms: float = 0.0

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, ToolSpec] = {}

    def register(self, name: str, description: str, fn: Callable[..., Any]):
        self._tools[name] = ToolSpec(name=name, description=description, fn=fn)

    def invoke(self, name: str, **kwargs) -> Dict[str, Any]:
        if name not in self._tools:
            return {"ok": False, "error": f"Unknown tool: {name}"}
        spec = self._tools[name]
        t0 = time.perf_counter()
        try:
            res = spec.fn(**kwargs)
            ms = (time.perf_counter() - t0) * 1000.0
            spec.calls += 1
            spec.avg_ms = round(((spec.avg_ms * (spec.calls - 1)) + ms) / spec.calls, 3)
            return {"ok": True, "tool": name, "latency_ms": round(ms, 3), "result": res}
        except Exception as exc:
            spec.failures += 1
            return {"ok": False, "tool": name, "error": str(exc)}

    def catalog(self) -> List[Dict[str, Any]]:
        return [
            {"name": t.name, "description": t.description, "calls": t.calls, "failures": t.failures, "avg_ms": t.avg_ms}
            for t in self._tools.values()
        ]
