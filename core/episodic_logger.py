import contextlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path.home() / ".auren" / "holonomic_ledger.db"


def log_interaction_episode(prompt: str, response: str, utility_score: float = 0.5, estop_engaged: bool = False) -> dict:
    """Writes live /tick conversations into episodic_ledger for DreamConsolidator."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    dopamine = round(max(-1.0, min(1.0, (float(utility_score) - 0.35) * 1.5)), 3)
    cortisol = 0.85 if estop_engaged else round(max(0.0, 0.4 - float(utility_score)), 3)
    ts = datetime.now(timezone.utc).isoformat()

    with contextlib.closing(sqlite3.connect(DB_PATH)) as conn, conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS episodic_ledger (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT, prompt TEXT, response TEXT,
                dopamine REAL DEFAULT 0.0, cortisol REAL DEFAULT 0.0,
                consolidated INTEGER DEFAULT 0
            )
        """)
        conn.execute(
            "INSERT INTO episodic_ledger (ts, prompt, response, dopamine, cortisol, consolidated) VALUES (?, ?, ?, ?, ?, 0)",
            (ts, str(prompt)[:1000], str(response)[:1000], dopamine, cortisol),
        )
    return {"logged": True, "dopamine": dopamine, "cortisol": cortisol}
