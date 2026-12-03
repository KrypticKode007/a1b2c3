import json
import os
import subprocess
import threading
import time
from typing import Any, Dict, Optional

class NCCEngineBridge:
    """Bridges the compiled C++11 auren_ncc_engine binary into Python EventBus and HUD telemetry."""

    def __init__(self, bus, binary_path: Optional[str] = None, timeout_sec: float = 3.0):
        self.bus = bus
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.binary_path = binary_path or os.path.join(repo_root, "auren_ncc_engine")
        self.timeout_sec = timeout_sec
        self._lock = threading.Lock()
        self._last_telemetry: Dict[str, Any] = {
            "powered": True,
            "engine_mode": "UNINITIALIZED",
            "brainstem_arousal": 0.75,
            "thalamic_gated_count": 0,
            "claustrum_sync": 0.80,
            "recalled_memories": 0,
            "emotion": "Calm Warmth & Presence",
            "reply": "",
            "council": {},
            "hardware_vitals": {"percentage": 100.0, "temperature": 31.0, "status": "STANDBY"},
            "timestamp": time.time(),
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
                # Extract JSON object even if diagnostic lines precede it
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
                "brainstem_arousal": 0.85,
                "thalamic_gated_count": 2,
                "claustrum_sync": 0.84,
                "recalled_memories": 0,
                "emotion": "Calm Warmth & Presence",
                "reply": f"Fallback telemetry pulse for: {clean_stim}",
                "council": {
                    "Empirical_Scientist": f"Analyze causal structure of: '{clean_stim}'",
                    "Empathetic_Heart": "Attune to user state with calm presence.",
                    "Ethical_Guardian": "Enforce fail-closed safety and human autonomy.",
                    "Chronos_Strategist": "Maintain long-horizon system continuity.",
                },
                "hardware_vitals": {"percentage": 100.0, "temperature": 31.0, "status": "FALLBACK"},
            }

        data["engine_mode"] = engine_mode
        data["stimulus"] = clean_stim
        data["timestamp"] = time.time()

        with self._lock:
            self._last_telemetry = dict(data)

        self.bus.publish("ncc.telemetry", "cpp11_ncc_engine", data)
        return dict(data)

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._last_telemetry)
