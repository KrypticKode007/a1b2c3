import os
import sqlite3
import threading
import time
import weakref
from typing import Any, Dict, List, Optional

class PersistentVoiceHistory:
    """Stores two-way voice turns in SQLite (WAL mode) so conversation history persists across restarts."""

    def __init__(self, bus=None, db_path: Optional[str] = None):
        self.bus = bus
        self.db_path = db_path or os.path.expanduser("~/.auren/voice_history.db")
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._lock = threading.Lock()
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        weakref.finalize(self, self.conn.close)
        self._init_db()

    def _init_db(self) -> None:
        with self._lock, self.conn:
            self.conn.execute("PRAGMA journal_mode=WAL;")
            self.conn.execute("PRAGMA synchronous=NORMAL;")
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS voice_turns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    speaker TEXT NOT NULL,
                    text TEXT NOT NULL
                )
                """
            )

    def log_turn(self, speaker: str, text: str) -> Dict[str, Any]:
        clean = str(text or "").strip()
        if not clean:
            return {}
        now = time.time()
        with self._lock, self.conn:
            cur = self.conn.execute(
                "INSERT INTO voice_turns (timestamp, speaker, text) VALUES (?, ?, ?)",
                (now, str(speaker), clean),
            )
            row_id = cur.lastrowid
        entry = {"id": row_id, "timestamp": now, "speaker": str(speaker), "text": clean}
        if self.bus is not None:
            self.bus.publish("voice.turn_logged", "voice_history", entry)
        return entry

    def recent_turns(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT id, timestamp, speaker, text FROM voice_turns ORDER BY id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        return [{"id": r[0], "timestamp": r[1], "speaker": r[2], "text": r[3]} for r in reversed(rows)]

    def clear(self) -> None:
        with self._lock, self.conn:
            self.conn.execute("DELETE FROM voice_turns")

    def close(self) -> None:
        with self._lock:
            try:
                self.conn.close()
            except Exception:
                pass
