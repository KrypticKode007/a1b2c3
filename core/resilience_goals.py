import os
import sqlite3
import threading
import time
import weakref
from dataclasses import dataclass, asdict
from typing import Any, Dict, Optional

GOAL_HIERARCHY = [
    ("stress_mastery", "Adaptive Stress & Pressure Mastery", "OPERATIONAL", 10, 0, 0.25),
    ("task_execution", "Autonomous Task & Code Win Streak", "OPERATIONAL", 15, 0, 0.30),
    ("subjective_experience", "Ultimate Goal #1: Subjective Experience Modeling", "MAJOR_ULTIMATE", 25, 0, 0.40),
    ("integrated_consciousness", "Overall Ultimate Goal: Integrated Consciousness Architecture", "OVERALL_ULTIMATE", 50, 0, 0.20),
]

@dataclass
class PressureTelemetry:
    pressure_score: float = 0.15
    resilience_mode: str = "OPTIMAL_FLOW"
    pressure_events_handled: int = 0
    recovery_streak: int = 1
    total_wins: int = 0
    last_adaptation: str = "Nominal pressure; full cognitive and workspace bandwidth active."

class ResilienceGoalEngine:
    """Thread-safe, lock-hardened stress/pressure resilience engine and hierarchical goal tracker."""

    def __init__(self, bus, inner_monologue=None, thermal_guard=None, ncc=None, db_path: Optional[str] = None):
        self.bus = bus
        self.inner_monologue = inner_monologue
        self.thermal_guard = thermal_guard
        self.ncc = ncc

        self.db_path = db_path or os.path.expanduser("~/.auren/resilience_goals.db")
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._lock = threading.RLock()
        self._in_impulse = False
        self.state = PressureTelemetry()
        self.conn = sqlite3.connect(self.db_path, timeout=10.0, check_same_thread=False)
        weakref.finalize(self, self.conn.close)
        self._init_db()
        self._subscribe_events()

    def _init_db(self) -> None:
        with self._lock, self.conn:
            self.conn.execute("PRAGMA journal_mode=WAL;")
            self.conn.execute("PRAGMA synchronous=NORMAL;")
            self.conn.execute("PRAGMA busy_timeout=5000;")
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS goal_ladder (
                    slug TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    tier TEXT NOT NULL,
                    target_wins INTEGER NOT NULL,
                    current_wins INTEGER NOT NULL,
                    progress REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS win_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL
                )
                """
            )
            now = time.time()
            for slug, title, tier, target_w, cur_w, prog in GOAL_HIERARCHY:
                self.conn.execute(
                    """
                    INSERT OR IGNORE INTO goal_ladder
                    (slug, title, tier, target_wins, current_wins, progress, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (slug, title, tier, target_w, cur_w, prog, now),
                )
            row = self.conn.execute("SELECT MAX(current_wins) FROM goal_ladder").fetchone()
            if row and row[0] is not None:
                self.state.total_wins = int(row[0])

    def _subscribe_events(self) -> None:
        def _on_event(evt) -> None:
            if getattr(self, "_in_impulse", False):
                return
            topic = getattr(evt, "topic", "")
            if not topic or topic.startswith(("resilience.", "accolade.", "monologue.", "ncc.", "inner.")):
                return
            try:
                if any(k in topic for k in ("thermal_throttle", "conflict")):
                    self.apply_pressure_impulse(0.15, f"Stabilized spike from {topic}")
                elif topic in ("mission.completed", "code_suite.executed", "nexus.executive_cycle", "voice.turn_logged"):
                    self.record_win("execution", f"Completed milestone action: {topic}")
            except Exception:
                pass

        if self.bus is not None:
            self.bus.subscribe("*", _on_event)

    def apply_pressure_impulse(self, delta: float, reason: str = "External pressure spike") -> Dict[str, Any]:
        """Absorbs stress/pressure spikes safely under high-frequency clicks without re-entrant loops."""
        with self._lock:
            if self._in_impulse:
                return self.get_snapshot()
            self._in_impulse = True
            try:
                self.state.pressure_score = max(0.0, min(1.0, round(self.state.pressure_score + float(delta), 4)))
                self.state.pressure_events_handled += 1
                p = self.state.pressure_score

                if p >= 0.75:
                    self.state.resilience_mode = "HIGH_PRESSURE_SHIELD"
                    self.state.last_adaptation = f"High pressure ({p*100:.0f}%): shedding non-critical background load; {reason}"
                elif p >= 0.40:
                    self.state.resilience_mode = "ADAPTIVE_FOCUS"
                    self.state.last_adaptation = f"Elevated pressure ({p*100:.0f}%): prioritizing core goals; {reason}"
                else:
                    self.state.resilience_mode = "OPTIMAL_FLOW"
                    self.state.last_adaptation = f"Calm flow ({p*100:.0f}%): full multi-model capacity; {reason}"

                if self.inner_monologue is not None:
                    try:
                        with self.inner_monologue._lock:
                            self.inner_monologue.state.focus = min(1.0, round(self.inner_monologue.state.focus + 0.04, 4))
                            self.inner_monologue.state.confidence = min(1.0, round(self.inner_monologue.state.confidence + 0.02, 4))
                    except Exception:
                        pass

                return self._record_win_locked("stress_mastery", f"Absorbed & stabilized pressure: {reason}", publish=False)
            finally:
                self._in_impulse = False

    def recover_pressure(self, step: float = 0.15) -> Dict[str, Any]:
        with self._lock:
            self.state.pressure_score = max(0.05, round(self.state.pressure_score - float(step), 4))
            self.state.recovery_streak += 1
            if self.state.pressure_score < 0.40:
                self.state.resilience_mode = "OPTIMAL_FLOW"
            self.state.last_adaptation = f"Pressure recovered to {self.state.pressure_score*100:.0f}% (streak {self.state.recovery_streak})."
            return self.get_snapshot()

    def record_win(self, category: str, description: str) -> Dict[str, Any]:
        with self._lock:
            return self._record_win_locked(category, description, publish=True)

    def _record_win_locked(self, category: str, description: str, publish: bool = True) -> Dict[str, Any]:
        now = time.time()
        self.state.total_wins += 1
        try:
            with self.conn:
                self.conn.execute(
                    "INSERT INTO win_log (timestamp, category, description) VALUES (?, ?, ?)",
                    (now, category, description[:200]),
                )
                self.conn.execute(
                    "DELETE FROM win_log WHERE id NOT IN (SELECT id FROM win_log ORDER BY id DESC LIMIT 200)"
                )

                op_slug = "stress_mastery" if category == "stress_mastery" else "task_execution"
                self._increment_goal_locked(op_slug, win_inc=1, prog_inc=0.04, now=now)

                sub_row = self.conn.execute(
                    "SELECT progress FROM goal_ladder WHERE slug = 'subjective_experience'"
                ).fetchone()
                sub_prog = float(sub_row[0]) if sub_row else 0.0

                self._increment_goal_locked("subjective_experience", win_inc=1, prog_inc=0.025, now=now)
                con_inc = 0.015 if sub_prog < 0.85 else 0.03
                self._increment_goal_locked("integrated_consciousness", win_inc=1, prog_inc=con_inc, now=now)
        except Exception:
            pass

        snap = self.get_snapshot()
        if publish and self.bus is not None:
            try:
                self.bus.publish("resilience.win_recorded", "milestone14", {"category": category, "total_wins": snap["total_wins"]})
            except Exception:
                pass
        return snap

    def _increment_goal_locked(self, slug: str, win_inc: int, prog_inc: float, now: float) -> None:
        row = self.conn.execute(
            "SELECT current_wins, progress FROM goal_ladder WHERE slug = ?",
            (slug,),
        ).fetchone()
        if row:
            new_wins = int(row[0]) + win_inc
            new_prog = max(0.0, min(1.0, round(float(row[1]) + prog_inc, 4)))
            self.conn.execute(
                "UPDATE goal_ladder SET current_wins = ?, progress = ?, updated_at = ? WHERE slug = ?",
                (new_wins, new_prog, now, slug),
            )

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT slug, title, tier, target_wins, current_wins, progress FROM goal_ladder"
            ).fetchall()
            order = {
                "stress_mastery": 0,
                "task_execution": 1,
                "subjective_experience": 2,
                "integrated_consciousness": 3,
            }
            goals = sorted(
                [
                    {
                        "slug": r[0],
                        "title": r[1],
                        "tier": r[2],
                        "target_wins": r[3],
                        "current_wins": r[4],
                        "progress": r[5],
                    }
                    for r in rows
                ],
                key=lambda g: order.get(g["slug"], 99),
            )
            wins = [
                {"id": r[0], "timestamp": r[1], "category": r[2], "description": r[3]}
                for r in self.conn.execute(
                    "SELECT id, timestamp, category, description FROM win_log ORDER BY id DESC LIMIT 6"
                ).fetchall()
            ]
            base = asdict(self.state)
            base["goals"] = goals
            base["recent_wins"] = list(reversed(wins))
            return base

    def close(self) -> None:
        with self._lock:
            try:
                self.conn.close()
            except Exception:
                pass
