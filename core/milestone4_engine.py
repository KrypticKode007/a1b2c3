import json, os, sqlite3, threading, time, weakref
from dataclasses import dataclass, asdict
from typing import Any, Dict, Optional

@dataclass
class RoboticsTelemetryState:
    estop_active: bool = True
    tilt_safe: bool = False
    battery_pct: float = 100.0
    pose_x: float = 0.0
    pose_y: float = 0.0
    heading_rad: float = 0.0
    last_heartbeat: float = 0.0
    mode: str = "INHIBITED"

class Milestone4Coordinator:
    """Coordinates (#2) Voice/Vision Loop, (#3) Robotics Telemetry, and (#1) Persistent Monologue."""

    def __init__(self, bus, inner_monologue=None, db_path: Optional[str] = None):
        self.bus = bus
        self.inner_monologue = inner_monologue
        self.db_path = db_path or os.path.expanduser("~/.auren/milestone4_state.db")
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._lock = threading.Lock()
        self.robotics = RoboticsTelemetryState()
        self.sensory_counts = {"vision_events": 0, "audio_events": 0}
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        weakref.finalize(self, self.conn.close)
        self._init_db()
        self._restore_recent_monologue()
        self._subscribe_all()

    def _init_db(self) -> None:
        with self._lock, self.conn:
            self.conn.execute("PRAGMA journal_mode=WAL;")
            self.conn.execute("PRAGMA synchronous=NORMAL;")
            self.conn.execute("CREATE TABLE IF NOT EXISTS persistent_monologue (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp REAL NOT NULL, thought TEXT NOT NULL, affective_json TEXT NOT NULL, consolidated INTEGER DEFAULT 0)")
            self.conn.execute("CREATE TABLE IF NOT EXISTS dream_consolidations (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at REAL NOT NULL, entry_count INTEGER NOT NULL, summary TEXT NOT NULL)")

    def _restore_recent_monologue(self) -> None:
        if self.inner_monologue is None:
            return
        with self._lock:
            rows = self.conn.execute("SELECT timestamp, thought, affective_json FROM persistent_monologue ORDER BY id DESC LIMIT 10").fetchall()
        if not rows:
            return
        restored = [{"timestamp": ts, "thought": th, "affective_state": json.loads(aff or "{}"), "source": "persistent_monologue_db"} for ts, th, aff in reversed(rows)]
        with self.inner_monologue._lock:
            self.inner_monologue.history = restored

    def _subscribe_all(self) -> None:
        def _on_event(evt) -> None:
            topic = getattr(evt, "topic", "")
            payload = getattr(evt, "payload", {}) or {}
            if topic.startswith(("vision.", "third_eye.")):
                with self._lock:
                    self.sensory_counts["vision_events"] += 1
                if self.inner_monologue is not None:
                    faces = int(payload.get("faces", 0) or 0)
                    motion = float(payload.get("pixel_change", payload.get("motion", 0.0)) or 0.0)
                    with self.inner_monologue._lock:
                        if faces > 0 or motion > 0.05:
                            self.inner_monologue.state.curiosity += 0.12
                            self.inner_monologue.state.focus += 0.08
                        self.inner_monologue.state.clamp()
            elif topic.startswith(("audio.", "vad.", "voice.")):
                with self._lock:
                    self.sensory_counts["audio_events"] += 1
                if self.inner_monologue is not None and bool(payload.get("speech_detected", True)):
                    with self.inner_monologue._lock:
                        self.inner_monologue.state.focus += 0.15
                        self.inner_monologue.state.cognitive_load += 0.05
                        self.inner_monologue.state.clamp()
            elif topic.startswith(("robotics.", "uart.", "estop.", "odometry.")):
                with self._lock:
                    self.robotics.last_heartbeat = time.time()
                    for k, attr in (("estop", "estop_active"), ("tilt_safe", "tilt_safe")):
                        if k in payload:
                            setattr(self.robotics, attr, bool(payload[k]))
                    for k, attr in (("battery_pct", "battery_pct"), ("x", "pose_x"), ("y", "pose_y"), ("heading_rad", "heading_rad")):
                        if k in payload:
                            setattr(self.robotics, attr, float(payload[k]))
                    self.robotics.mode = "INHIBITED" if (self.robotics.estop_active or not self.robotics.tilt_safe) else "ACTIVE_READY"
                if self.inner_monologue is not None and self.robotics.estop_active:
                    with self.inner_monologue._lock:
                        self.inner_monologue.state.urgency += 0.25
                        self.inner_monologue.state.clamp()
            elif topic == "inner.monologue":
                thought = str(payload.get("thought", "")).strip()
                if thought:
                    with self._lock, self.conn:
                        self.conn.execute("INSERT INTO persistent_monologue (timestamp, thought, affective_json) VALUES (?, ?, ?)", (float(payload.get("timestamp", time.time())), thought, json.dumps(payload.get("affective_state", {}))))
        self.bus.subscribe("*", _on_event)

    def consolidate_dreams(self, min_entries: int = 2) -> Dict[str, Any]:
        with self._lock:
            rows = self.conn.execute("SELECT id, thought FROM persistent_monologue WHERE consolidated = 0 ORDER BY id ASC LIMIT 25").fetchall()
            if len(rows) < min_entries:
                return {"status": "skipped", "consolidated_count": 0}
            ids = [r[0] for r in rows]
            summary = " | ".join(r[1] for r in rows[:5])
            with self.conn:
                self.conn.execute(f"UPDATE persistent_monologue SET consolidated = 1 WHERE id IN ({','.join('?' for _ in ids)})", ids)
                self.conn.execute("INSERT INTO dream_consolidations (created_at, entry_count, summary) VALUES (?, ?, ?)", (time.time(), len(ids), summary))
        self.bus.publish("monologue.dream_consolidated", "milestone4", {"count": len(ids), "summary": summary})
        return {"status": "consolidated", "consolidated_count": len(ids), "summary": summary}

    def get_telemetry_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "robotics": asdict(self.robotics),
                "sensory": dict(self.sensory_counts),
                "persistence": {
                    "stored_thoughts": self.conn.execute("SELECT COUNT(*) FROM persistent_monologue").fetchone()[0],
                    "dream_consolidations": self.conn.execute("SELECT COUNT(*) FROM dream_consolidations").fetchone()[0],
                },
            }

    def close(self) -> None:
        with self._lock:
            try:
                self.conn.close()
            except Exception:
                pass
