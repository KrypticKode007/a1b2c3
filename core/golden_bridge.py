try:
    import pydantic
except ImportError:
    import sys, types
    _pyd = types.ModuleType("pydantic")
    class BaseModel:
        def __init__(self, **kw):
            for k, v in kw.items():
                setattr(self, k, v)
        @classmethod
        def model_validate(cls, data):
            return cls(**data) if isinstance(data, dict) else data
        @classmethod
        def parse_obj(cls, data):
            return cls.model_validate(data)
    def Field(default=None, **kw):
        return kw["default_factory"]() if callable(kw.get("default_factory")) else default
    _pyd.BaseModel = BaseModel
    _pyd.Field = Field
    sys.modules["pydantic"] = _pyd
import sys
from pathlib import Path
for _ga_p in (Path.cwd() / "modules" / "Golden-Agent" / "src", Path.cwd() / "modules" / "Golden-Agent"):
    if _ga_p.exists() and str(_ga_p) not in sys.path:
        sys.path.insert(0, str(_ga_p))
import json
from typing import Any, Dict, Optional

from core.cognitive_organism import EmbodiedCognitiveOrganism
from core.v6_runtime_adapter import AurenV6Runtime

try:
    from golden_agent.core.orchestrator import MultiAgentOrchestrator
    from golden_agent.core.state import AgentState, SubTask
    GOLDEN_AGENT_AVAILABLE = True
except ImportError:
    MultiAgentOrchestrator = None
    AgentState = None
    SubTask = None
    GOLDEN_AGENT_AVAILABLE = False


class AurenGoldenOrganismBridge:
    def __init__(
        self,
        runtime: Optional[AurenV6Runtime] = None,
        organism: Optional[EmbodiedCognitiveOrganism] = None,
        orchestrator: Optional[Any] = None,
    ):
        self.runtime = runtime or AurenV6Runtime()
        self.organism = organism or EmbodiedCognitiveOrganism()
        self.orchestrator = orchestrator

        if self.orchestrator is None and GOLDEN_AGENT_AVAILABLE:
            self.orchestrator = MultiAgentOrchestrator()

        if self.orchestrator is not None:
            self._register_embodied_workers()

    def _register_embodied_workers(self) -> None:
        async def embodied_ops_worker(task: Any, state: Any, context_block: str) -> str:
            desc = f"{task.title} {task.description}".lower()
            if any(k in desc for k in ("look", "see", "camera", "vision", "frame", "scan")):
                frame = await self.runtime.overlay.capture_frame_b64(timeout_s=0.6)
                status = "Frame captured via CameraX WS bridge." if frame else "Camera offline."
                return f"[Auren Ops Vision] {status} Context: {context_block[:160]}"

            if "stop" in desc or "halt" in desc:
                self.runtime.watchdog.trigger_manual_estop()
                return "[Auren Ops Robotics] Hardware E-Stop engaged immediately."

            body = self.organism.sense_body()
            return (
                f"[Auren Ops Somatic] Mood={body.mood}, Battery={body.battery_pct}%, "
                f"Temp={body.cpu_temp_c}C, FreeRAM={body.free_ram_mb}MB"
            )

        async def sandboxed_coder_worker(task: Any, state: Any, context_block: str) -> str:
            probe_code = "def run(x=1): return {'verified_by': 'AurenRlimitSandbox', 'val': x * 2}"
            res = self.runtime.run_forged_capability(probe_code, payload={"x": 21})
            return f"[Auren Sandboxed Coder] Task='{task.title}' | Sandbox={json.dumps(res)}"

        self.orchestrator.register_worker("ops", embodied_ops_worker)
        self.orchestrator.register_worker("coder", sandboxed_coder_worker)

    async def process_sensory_tick(
        self,
        source: str,
        content: str,
        urgency: float = 0.5,
        surprise: float = 0.2,
        speak_result: bool = True,
    ) -> Dict[str, Any]:
        body = self.organism.sense_body()
        self.organism.submit_signal(source=source, content=content, urgency=urgency, surprise=surprise)
        winner = self.organism.compete_global_workspace()

        if winner is None:
            return {"status": "idle", "mood": body.mood}

        auto_goal = self.organism.should_spawn_autonomous_goal()
        if not auto_goal:
            return {
                "status": "conscious_focus",
                "spotlight": winner.content,
                "mood": body.mood,
                "self_model": self.organism.self_model,
            }

        if self.orchestrator is None or AgentState is None:
            return {"status": "surprise_logged_no_orchestrator", "goal": auto_goal, "mood": body.mood}

        self.orchestrator.settings.max_parallel_workers = body.max_workers_allowed

        state = AgentState(goal=auto_goal)
        final_state = await self.orchestrator.run(state)

        summary = (final_state.final_output or "Investigation complete.")[:350]
        self.runtime.record_episode(f"[GoldenOrganism] {auto_goal} -> {summary}", [0.77] * 64, role="cognition")

        if speak_result:
            await self.runtime.overlay.speak(summary[:180])

        return {
            "status": "dag_completed",
            "goal": auto_goal,
            "mood": body.mood,
            "workers_used": body.max_workers_allowed,
            "output": summary,
        }
