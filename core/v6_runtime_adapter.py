import asyncio
import threading
from typing import Any, Dict, List, Optional

from core.semantic_memory import HolonomicSQLiteMemory
from core.capability_forge import execute_forged_tool
from core.uart_watchdog import RoboticsWatchdog
from core.multimodal_ws_bridge import NativeOverlayBridge


class AurenV6Runtime:
    """Drop-in coordinator uniting v6.0.0 SQLite ACT-R memory, rlimit JIT Forge,
    50Hz COBS UART Watchdog, and zero-spawn WebSocket overlay bridge."""

    def __init__(self, uart_port: str = "/dev/ttyUSB0", ws_port: int = 8766):
        self.memory = HolonomicSQLiteMemory()
        self.watchdog = RoboticsWatchdog(port=uart_port)
        self.overlay = NativeOverlayBridge(
            port=ws_port,
            on_imu=self.watchdog.feed_imu,
            on_estop=self.watchdog.trigger_manual_estop,
        )
        self._ws_started = False

    def boot(self) -> None:
        self.watchdog.start()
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
