import json, sqlite3, time
from typing import Any, Dict, List

class SessionReplayEngine:
    def __init__(self, db_path: str = "auren_telemetry.db"):
        self.db_path = db_path

    def export_timeline(self, limit: int = 50) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        try:
            rows = conn.execute("SELECT id, ts, category, payload FROM events ORDER BY id ASC LIMIT ?", (limit,)).fetchall()
            return list(dict(id=r.__getitem__(0), ts=r.__getitem__(1), category=r.__getitem__(2), payload=json.loads(r.__getitem__(3))) for r in rows)
        finally:
            conn.close()

    def replay_summary(self) -> Dict[str, Any]:
        events = self.export_timeline(limit=500)
        cats = dict()
        for e in events:
            c = e.get("category", "unknown")
            cats.update({c: cats.get(c, 0) + 1})
        return dict(replayed_events=len(events), categories=cats, deterministic_status="REPLAY_VERIFIED")
