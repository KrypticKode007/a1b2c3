from core.neurochemistry import NeurochemicalBath
import json
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class InteroceptiveState:
    battery_pct: int = 100
    is_charging: bool = False
    cpu_temp_c: float = 34.0
    free_ram_mb: int = 2048
    mood: str = "homeostatic"
    max_workers_allowed: int = 3


@dataclass
class WorkspaceSignal:
    source: str
    content: str
    urgency: float
    surprise: float
    timestamp: float = field(default_factory=time.time)


class EmbodiedCognitiveOrganism:
    def __init__(self, surprise_threshold: float = 0.65):
        self.surprise_threshold = surprise_threshold
        self.body = InteroceptiveState()
        self.chemistry = NeurochemicalBath()
        self.spotlight: Optional[WorkspaceSignal] = None
        self.candidate_signals: List[WorkspaceSignal] = []
        self.self_model: Dict[str, Any] = {
            "identity": "Auren-Golden-Organism-v8",
            "current_focus": "idle_monitoring",
            "confidence": 0.95,
            "autonomous_goals_spawned": 0,
        }

    def sense_body(self) -> InteroceptiveState:
        try:
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("MemAvailable:"):
                        self.body.free_ram_mb = int(line.split()[1]) // 1024
                        break
        except Exception:
            pass

        try:
            temps = []
            for zone in Path("/sys/class/thermal").glob("thermal_zone*/temp"):
                val = int(zone.read_text().strip())
                if val > 1000:
                    val = val / 1000.0
                if 15.0 < val < 105.0:
                    temps.append(val)
            if temps:
                self.body.cpu_temp_c = round(max(temps), 1)
        except Exception:
            pass

        try:
            out = subprocess.check_output(["termux-battery-status"], timeout=0.6)
            data = json.loads(out.decode("utf-8"))
            self.body.battery_pct = int(data.get("percentage", 100))
            self.body.is_charging = data.get("status", "").upper() in ("CHARGING", "FULL")
        except Exception:
            pass

        if self.body.cpu_temp_c >= 43.0:
            self.body.mood = "thermal_stress"
            self.body.max_workers_allowed = 1
        elif self.body.battery_pct <= 15 and not self.body.is_charging:
            self.body.mood = "fatigued"
            self.body.max_workers_allowed = 1
        elif self.spotlight and self.spotlight.surprise >= self.surprise_threshold:
            self.body.mood = "curious"
            self.body.max_workers_allowed = 2
        else:
            self.body.mood = "homeostatic"
            self.body.max_workers_allowed = 3

        self.chemistry.step_metabolism(
            battery_pct=self.body.battery_pct,
            is_charging=self.body.is_charging,
            cpu_temp_c=self.body.cpu_temp_c,
            surprise=self.spotlight.surprise if self.spotlight else 0.1,
        )
        return self.body

    def submit_signal(self, source: str, content: str, urgency: float, surprise: float) -> None:
        self.candidate_signals.append(
            WorkspaceSignal(source=source, content=content, urgency=urgency, surprise=surprise)
        )

    def compete_global_workspace(self) -> Optional[WorkspaceSignal]:
        if not self.candidate_signals:
            self.spotlight = None
            self.self_model["current_focus"] = "idle_monitoring"
            return None

        winner = max(self.candidate_signals, key=lambda s: (0.6 * s.urgency + 0.4 * s.surprise))
        self.spotlight = winner
        self.candidate_signals.clear()

        self.self_model["current_focus"] = f"{winner.source}: {winner.content[:60]}"
        self.self_model["confidence"] = round(max(0.2, 1.0 - winner.surprise), 2)
        return winner

    def should_spawn_autonomous_goal(self) -> Optional[str]:
        self.sense_body()
        if self.body.mood in ("fatigued", "thermal_stress"):
            return None
        if self.spotlight and self.spotlight.surprise >= self.surprise_threshold:
            self.self_model["autonomous_goals_spawned"] += 1
            return (
                f"Investigate high-surprise {self.spotlight.source} event: '{self.spotlight.content}'. "
                f"Current body state: mood={self.body.mood}, battery={self.body.battery_pct}%."
            )
        return None

    def consolidate_sleep_cycle(self, memory_db) -> int:
        self.sense_body()
        if not self.body.is_charging:
            return 0
        with memory_db.conn:
            cur = memory_db.conn.execute(
                """
                DELETE FROM memories
                WHERE id NOT IN (
                    SELECT memory_id FROM access_log
                    GROUP BY memory_id
                    HAVING COUNT(*) >= 2 OR MAX(accessed_at) > ?
                )
                """,
                (time.time() - 86400,),
            )
            return cur.rowcount
