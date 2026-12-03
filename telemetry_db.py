import weakref
import json, sqlite3, time
from typing import Any, Dict

class TelemetryDB:
    def __init__(self, db_path: str = "auren_telemetry.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        weakref.finalize(self, self.conn.close)
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS events ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, category TEXT, payload TEXT)"
        )
        self.conn.commit()

    def log(self, category: str, data: Dict[str, Any]):
        self.conn.execute(
            "INSERT INTO events (ts, category, payload) VALUES (?, ?, ?)",
            (time.time(), category, json.dumps(data, default=str))
        )
        self.conn.commit()

    def stats(self) -> Dict[str, Any]:
        cur = self.conn.cursor()
        total = cur.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        by_cat = dict(cur.execute("SELECT category, COUNT(*) FROM events GROUP BY category").fetchall())
        return {"db_file": self.db_path, "total_events": total, "by_category": by_cat}

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass
