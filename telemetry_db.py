import json, sqlite3, threading, time
from typing import Any, Dict, List


class TelemetrySQLiteStore:
    def __init__(self, db_path: str = "auren_telemetry.db"):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self):
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def _init_schema(self):
        with self._lock, self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS telemetry_events ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, event_type TEXT, "
                "memory_mb REAL, threads INTEGER, payload TEXT)"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS vision_scans ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, subject_detected INTEGER, "
                "face_count INTEGER, eyes_detected INTEGER, motion_score REAL, "
                "luminance REAL, fps REAL)"
            )

    def log_event(self, event_type: str, memory_mb: float, threads: int, payload: Dict[str, Any]):
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO telemetry_events (ts, event_type, memory_mb, threads, payload) VALUES (?, ?, ?, ?, ?)",
                (time.time(), event_type, memory_mb, threads, json.dumps(payload, default=str))
            )

    def log_vision(self, snap: Dict[str, Any]):
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO vision_scans (ts, subject_detected, face_count, eyes_detected, motion_score, luminance, fps) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    snap.get("timestamp", time.time()),
                    1 if snap.get("subject_detected") else 0,
                    snap.get("face_count", 0),
                    snap.get("eyes_detected", 0),
                    snap.get("motion_score", 0.0),
                    snap.get("ambient_luminance", 0.0),
                    snap.get("fps", 0.0),
                )
            )

    def query_summary(self) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            ev_count = conn.execute("SELECT COUNT(*) FROM telemetry_events").fetchone()[0]
            vis_count = conn.execute("SELECT COUNT(*) FROM vision_scans").fetchone()[0]
            avg_row = conn.execute(
                "SELECT ROUND(AVG(luminance), 2), ROUND(AVG(motion_score), 3), ROUND(AVG(fps), 1) FROM vision_scans"
            ).fetchone()
            recent = conn.execute(
                "SELECT event_type, ROUND(memory_mb, 2), ts FROM telemetry_events ORDER BY id DESC LIMIT 5"
            ).fetchall()
        return {
            "database": self.db_path,
            "total_events": ev_count,
            "total_vision_scans": vis_count,
            "avg_luminance": avg_row[0] or 0.0,
            "avg_motion": avg_row[1] or 0.0,
            "avg_fps": avg_row[2] or 0.0,
            "recent_events": [{"type": r[0], "mem_mb": r[1], "ts": r[2]} for r in recent],
        }
