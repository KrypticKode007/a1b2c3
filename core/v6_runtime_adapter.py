import asyncio
import threading
from typing import Any, Dict, List, Optional

from core.semantic_memory import HolonomicSQLiteMemory
from core.capability_forge import execute_forged_tool
from core.uart_watchdog import RoboticsWatchdog
from core.multimodal_ws_bridge import NativeOverlayBridge


class AurenV6Runtime:
    """Unified coordinator uniting v6.0.2 core services with v8.0.0
    OmniEcosystemV8 (64D Latent Space, Live Hebbian LoRA, Golden-Agent, Hidden-Robotics)."""

    def __init__(self, uart_port: str = "/dev/ttyUSB0", ws_port: int = 8766):
        self.auren_system = None
        self.memory = HolonomicSQLiteMemory()
        self.watchdog = RoboticsWatchdog(port=uart_port)
        self.overlay = NativeOverlayBridge(
            port=ws_port,
            on_imu=self._handle_live_imu,
            on_stt=self._handle_live_stt,
            on_estop=self.watchdog.trigger_manual_estop,
        )
        self._ws_started = False
        self._eco_v8 = None

    def _get_ecosystem(self):
        if self._eco_v8 is None:
            try:
                from core.omni_ecosystem_v8 import get_global_ecosystem
                self._eco_v8 = get_global_ecosystem()
            except Exception:
                self._eco_v8 = False
        return self._eco_v8 if self._eco_v8 is not False else None

    def _handle_live_imu(self, ax: float, ay: float, az: float) -> None:
        self.watchdog.feed_imu(ax, ay, az)
        eco = self._get_ecosystem()
        if eco is not None:
            eco.latent.fuse_modalities(imu_xyz=(ax, ay, az))

    def _handle_live_stt(self, transcript: str) -> None:
        if self.auren_system is not None:
            threading.Thread(
                target=lambda: self.auren_system._reply(self.auren_system.process_input(transcript)),
                daemon=True,
                name="AurenVoiceIntent",
            ).start()
            return
        eco = self._get_ecosystem()
        if eco is not None:
            threading.Thread(
                target=lambda: asyncio.run(eco.unified_tick(signal_text=transcript, reward=0.75, speak_result=True)),
                daemon=True,
                name="AurenV8CognitiveTick",
            ).start()

    def boot(self) -> None:
        self.watchdog.start()
        self._get_ecosystem()
        if not self._ws_started:
            self._ws_started = True
            threading.Thread(
                target=lambda: asyncio.run(self.overlay.start_server()),
                daemon=True,
                name="AurenOverlayWS",
            ).start()

    def run_forged_capability(
        self, code: str, func_name: str = "run", payload: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        return execute_forged_tool(code=code, func_name=func_name, payload=payload or {})

    def recall_context(self, query_embedding: List[float], top_k: int = 5) -> List[Dict]:
        return self.memory.retrieve_actr(query_embedding=query_embedding, top_k=top_k)

    def record_episode(self, content: str, embedding: List[float], role: str = "episodic") -> int:
        return self.memory.store(content=content, embedding=embedding, role=role)

    def drive(self, linear: float, angular: float) -> bool:
        self.watchdog.set_velocity(linear, angular)
        return not self.watchdog._estop_active

    def shutdown(self) -> None:
        self.watchdog.stop()
