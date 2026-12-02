import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List

@dataclass
class ToolSpec:
    name: str
    description: str
    fn: Callable[..., Any]
    parameters: Dict[str, Any]
    calls: int = 0
    failures: int = 0
    avg_ms: float = 0.0

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, ToolSpec] = dict()

    def register(self, name: str, description: str, fn: Callable[..., Any], parameters: Dict[str, Any] = None):
        schema = dict(parameters or dict(type="object", properties=dict()))
        if schema.get("type") == "object":
            schema.setdefault("additionalProperties", False)
        self._tools.update({name: ToolSpec(name=name, description=description, fn=fn, parameters=schema)})

    def invoke(self, name: str, **kwargs) -> Dict[str, Any]:
        if name not in self._tools:
            return dict(ok=False, error=f"Unknown tool: {name}")
        spec = self._tools.get(name)
        if not spec.parameters.get("additionalProperties", True):
            unexpected = sorted(set(kwargs) - set(spec.parameters.get("properties", {})))
            if unexpected:
                spec.failures += 1
                return dict(ok=False, tool=name, error=f"Unexpected argument(s): {', '.join(unexpected)}")
        t0 = time.perf_counter()
        try:
            res = spec.fn(**kwargs)
            ms = (time.perf_counter() - t0) * 1000.0
            spec.calls += 1
            spec.avg_ms = round(((spec.avg_ms * (spec.calls - 1)) + ms) / spec.calls, 3)
            return dict(ok=True, tool=name, latency_ms=round(ms, 3), result=res)
        except Exception as exc:
            spec.failures += 1
            return dict(ok=False, tool=name, error=str(exc))

    def openai_schemas(self) -> List[Dict[str, Any]]:
        return list(
            dict(type="function", function=dict(name=t.name, description=t.description, parameters=t.parameters))
            for t in self._tools.values()
        )

    def catalog(self) -> List[Dict[str, Any]]:
        return list(
            dict(name=t.name, description=t.description, calls=t.calls, failures=t.failures, avg_ms=t.avg_ms)
            for t in self._tools.values()
        )
