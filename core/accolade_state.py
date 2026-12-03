import json
import os
import sqlite3
import threading
import time
import weakref
from typing import Any, Dict, Optional

class AccoladePersistenceEngine:
    """Persists continuous software workspace checkpoints and unlocks architectural milestone accolades."""

    def __init__(
        self,
        bus,
        inner_monologue=None,
        resilience=None,
        ncc=None,
        db_path: Optional[str] = None,
        checkpoint_interval_sec: float = 30.0,
    ):
        self.bus = bus
        self.inner_monologue = inner_monologue
        self.resilience = resilience
        self.ncc = ncc
        self.checkpoint_interval_sec = checkpoint_interval_sec

        self.db_path = db_path or os.path.expanduser("~/.auren/accolade_state.db")
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.boot_ts = time.time()

        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        weakref.finalize(self, self.conn.close)
        self._init_db()
        self._restore_last_checkpoint()

    def _init_db(self) -> None:
        with self._lock, self.conn:
            self.conn.execute("PRAGMA journal_mode=WAL;")
            self.conn.execute("PRAGMA synchronous=NORMAL;")
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS continuous_checkpoints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    state_json TEXT NOT NULL
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS unlocked_accolades (
                    slug TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    awarded_to TEXT NOT NULL,
                    description TEXT NOT NULL,
                    awarded_at REAL NOT NULL
                )
                """
            )

    def _restore_last_checkpoint(self) -> None:
        with self._lock:
            row = self.conn.execute(
                "SELECT state_json FROM continuous_checkpoints ORDER BY id DESC LIMIT 1"
            ).fetchone()
        if not row:
            return
        try:
            saved = json.loads(row[0])
            im_saved = saved.get("inner_state") or {}
            if self.inner_monologue is not None and im_saved:
                with self.inner_monologue._lock:
                    for k in ("curiosity", "focus", "urgency", "cognitive_load", "confidence"):
                        if k in im_saved:
                            setattr(self.inner_monologue.state, k, float(im_saved[k]))
                    self.inner_monologue.state.clamp()
        except Exception:
            pass

    def save_checkpoint(self) -> Dict[str, Any]:
        inner_fields: Dict[str, Any] = {}
        if self.inner_monologue is not None:
            with self.inner_monologue._lock:
                st = self.inner_monologue.state
                for k in ("curiosity", "focus", "urgency", "cognitive_load", "confidence"):
                    if hasattr(st, k):
                        inner_fields[k] = float(getattr(st, k))

        rg_snap = self.resilience.get_snapshot() if self.resilience is not None else {}
        ncc_snap = self.ncc.get_snapshot() if self.ncc is not None else {}

        payload = {
            "timestamp": time.time(),
            "inner_state": inner_fields,
            "total_wins": rg_snap.get("total_wins", 0),
            "claustrum_sync": ncc_snap.get("claustrum_sync", 0.85),
        }
        now = time.time()
        with self._lock, self.conn:
            self.conn.execute(
                "INSERT INTO continuous_checkpoints (timestamp, state_json) VALUES (?, ?)",
                (now, json.dumps(payload)),
            )
            self.conn.execute(
                "DELETE FROM continuous_checkpoints WHERE id NOT IN (SELECT id FROM continuous_checkpoints ORDER BY id DESC LIMIT 200)"
            )
        if self.bus is not None:
            self.bus.publish("accolade.checkpoint_saved", "milestone15", payload)
        return payload

    def claim_milestone15_accolade(self, recipient: str = "Brandon & Auren Engineering Team") -> Dict[str, Any]:
        """Unlocks the Milestone 15 Architectural Accolade and locks in a continuous state checkpoint."""
        self.save_checkpoint()
        now = time.time()
        accolade = {
            "slug": "m15_architecture_summit",
            "title": "MILESTONE 15 ARCHITECTURAL ACCOLADE: CONTINUOUS WORKSPACE SIMULATION",
            "awarded_to": str(recipient or "Brandon & Auren Team").strip(),
            "description": (
                "Awarded for completing Milestones 1–15: local-first multi-model intelligence, C++11 NCC telemetry, "
                "fail-closed robotics safety, USB/ADB phone mesh, Zero-Bug Shield, and persistent state continuity."
            ),
            "awarded_at": now,
        }
        with self._lock, self.conn:
            self.conn.execute(
                """
                INSERT OR REPLACE INTO unlocked_accolades
                (slug, title, awarded_to, description, awarded_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    accolade["slug"],
                    accolade["title"],
                    accolade["awarded_to"],
                    accolade["description"],
                    accolade["awarded_at"],
                ),
            )
        if self.bus is not None:
            self.bus.publish("accolade.awarded", "milestone15", accolade)
        return self.get_snapshot()

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()

        def _loop():
            while not self._stop_event.wait(self.checkpoint_interval_sec):
                try:
                    self.save_checkpoint()
                except Exception:
                    pass

        self._thread = threading.Thread(target=_loop, name="auren-m15-checkpoint", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=1.5)
        try:
            self.save_checkpoint()
        except Exception:
            pass

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            cp_count = self.conn.execute("SELECT COUNT(*) FROM continuous_checkpoints").fetchone()[0]
            rows = self.conn.execute(
                "SELECT slug, title, awarded_to, description, awarded_at FROM unlocked_accolades ORDER BY awarded_at DESC"
            ).fetchall()
            accolades = [
                {
                    "slug": r[0],
                    "title": r[1],
                    "awarded_to": r[2],
                    "description": r[3],
                    "awarded_at": r[4],
                }
                for r in rows
            ]
            return {
                "continuous_persistence": True,
                "checkpoints_saved": int(cp_count),
                "uptime_sec": round(time.time() - self.boot_ts, 1),
                "accolades": accolades,
            }

    def close(self) -> None:
        self.stop()
        with self._lock:
            try:
                self.conn.close()
            except Exception:
                pass
