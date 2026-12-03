import json
import os
import subprocess
import threading
import time
from typing import Any, Dict, List, Optional

class NCCEngineBridge:
    """Bridges C++11 auren_ncc_engine with live SemanticMemory, Thalamic Gating, and Claustrum Network Sync."""

    def __init__(
        self,
        bus,
        binary_path: Optional[str] = None,
        timeout_sec: float = 3.0,
        memory=None,
        mesh=None,
        thermal_guard=None,
        bug_shield=None,
        inner_monologue=None,
    ):
        self.bus = bus
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.binary_path = binary_path or os.path.join(repo_root, "auren_ncc_engine")
        self.timeout_sec = timeout_sec
        self.memory = memory
        self.mesh = mesh
        self.thermal_guard = thermal_guard
        self.bug_shield = bug_shield
        self.inner_monologue = inner_monologue

        self._lock = threading.Lock()
        self._recent_topics: List[str] = []
        self._last_telemetry: Dict[str, Any] = {
            "powered": True,
            "engine_mode": "UNINITIALIZED",
            "brainstem_arousal": 0.75,
            "thalamic_gated_count": 0,
            "gated_channels": [],
            "claustrum_sync": 0.80,
            "recalled_memories": 0,
            "recalled_snippets": [],
            "emotion": "Calm Warmth & Presence",
            "reply": "",
            "council": {},
            "hardware_vitals": {"percentage": 100.0, "temperature": 31.0, "status": "STANDBY"},
            "timestamp": time.time(),
        }
        if self.bus is not None:
            self.bus.subscribe("*", self._on_bus_signal)

    def _on_bus_signal(self, evt) -> None:
        topic = getattr(evt, "topic", "")
        if not topic or topic == "ncc.telemetry":
            return
        with self._lock:
            self._recent_topics.append(topic)
            if len(self._recent_topics) > 30:
                self._recent_topics = self._recent_topics[-30:]

    def _compute_thalamic_and_claustrum(self, stimulus: str, base_arousal: float, recalled_count: int) -> Dict[str, Any]:
        # 1. Thalamic Gating: filter high-salience active channels passing into executive workspace
        gated_channels: List[str] = ["stimulus_input"]
        if recalled_count > 0:
            gated_channels.append(f"semantic_memory({recalled_count})")

        with self._lock:
            recent = list(self._recent_topics[-12:])

        high_priority_prefixes = ("dialogue.", "voice.", "robotics.", "system.thermal", "mesh.", "code_suite.", "nexus.")
        for t in recent:
            if t.startswith(high_priority_prefixes) and t not in gated_channels:
                gated_channels.append(t)

        if self.thermal_guard is not None and getattr(self.thermal_guard.state, "throttled", False):
            gated_channels.append("thermal_priority_override")

        gated_channels = gated_channels[:8]
        thalamic_count = len(gated_channels)

        # 2. Claustrum Network Sync: real cross-module coherence across active subsystems
        linked_nodes = 0
        total_nodes = 5

        if self.memory is not None:
            linked_nodes += 1
        if self.inner_monologue is not None:
            linked_nodes += 1
        if self.bug_shield is not None and self.bug_shield.get_snapshot().get("passed", True):
            linked_nodes += 1
        if self.thermal_guard is not None and not getattr(self.thermal_guard.state, "throttled", False):
            linked_nodes += 1
        if self.mesh is not None and self.mesh.get_snapshot().get("online_count", 0) > 0:
            linked_nodes += 1

        node_ratio = linked_nodes / float(total_nodes)
        mem_boost = min(0.08, recalled_count * 0.015)
        gate_boost = min(0.07, thalamic_count * 0.01)
        claustrum_sync = max(0.10, min(0.9999, round((base_arousal * 0.35) + (node_ratio * 0.50) + mem_boost + gate_boost, 4)))

        return {
            "thalamic_gated_count": thalamic_count,
            "gated_channels": gated_channels,
            "claustrum_sync": claustrum_sync,
            "network_nodes_synced": f"{linked_nodes}/{total_nodes}",
        }

    def query_stimulus(self, stimulus: str = "Homeostatic telemetry pulse") -> Dict[str, Any]:
        clean_stim = (stimulus or "Homeostatic telemetry pulse").strip()[:240]
        data: Optional[Dict[str, Any]] = None
        engine_mode = "CPP11_NATIVE"

        if os.path.isfile(self.binary_path) and os.access(self.binary_path, os.X_OK):
            try:
                raw = subprocess.check_output(
                    [self.binary_path, "--json", clean_stim],
                    timeout=self.timeout_sec,
                    stderr=subprocess.DEVNULL,
                ).decode("utf-8", errors="replace").strip()
                start = raw.find("{")
                end = raw.rfind("}")
                if start != -1 and end != -1 and end > start:
                    data = json.loads(raw[start : end + 1])
            except Exception:
                data = None

        if data is None:
            engine_mode = "PYTHON_FALLBACK"
            data = {
                "powered": True,
                "brainstem_arousal": 0.88,
                "thalamic_gated_count": 2,
                "claustrum_sync": 0.85,
                "recalled_memories": 0,
                "emotion": "Calm Warmth & Presence",
                "reply": f"Local synthesis for: {clean_stim}",
                "council": {
                    "Empirical_Scientist": f"Analyze causal structure of: '{clean_stim}'",
                    "Empathetic_Heart": "Attune to user state with calm presence.",
                    "Ethical_Guardian": "Enforce fail-closed safety and human autonomy.",
                    "Chronos_Strategist": "Maintain long-horizon system continuity.",
                },
                "hardware_vitals": {"percentage": 100.0, "temperature": 31.0, "status": "FALLBACK"},
            }

        # Live SemanticMemory recall integration
        recalled_snippets: List[str] = []
        recalled_count = int(data.get("recalled_memories", 0))
        if self.memory is not None:
            try:
                hits = self.memory.recall(clean_stim, top_k=5) or []
                recalled_count = len(hits)
                for h in hits[:3]:
                    txt = h.get("content", str(h)) if isinstance(h, dict) else str(h)
                    recalled_snippets.append(txt[:100])
            except Exception:
                pass

        base_arousal = float(data.get("brainstem_arousal", 0.88))
        sync_metrics = self._compute_thalamic_and_claustrum(clean_stim, base_arousal, recalled_count)

        data["recalled_memories"] = recalled_count
        data["recalled_snippets"] = recalled_snippets
        data["thalamic_gated_count"] = sync_metrics["thalamic_gated_count"]
        data["gated_channels"] = sync_metrics["gated_channels"]
        data["claustrum_sync"] = sync_metrics["claustrum_sync"]
        data["network_nodes_synced"] = sync_metrics["network_nodes_synced"]
        data["engine_mode"] = engine_mode
        data["stimulus"] = clean_stim
        data["timestamp"] = time.time()

        with self._lock:
            self._last_telemetry = dict(data)

        if self.bus is not None:
            self.bus.publish("ncc.telemetry", "cpp11_ncc_engine", data)
        return dict(data)

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._last_telemetry)
