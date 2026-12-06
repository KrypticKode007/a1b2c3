from contextlib import closing
import json
import os
import sqlite3
import threading
import time
import uuid
from typing import Any, Dict, List, Optional

AVAILABLE_STEP_ACTIONS = {
    "scan_hardware": "Scan USB/ADB & ESP32 Serial Ports",
    "bug_shield_audit": "Run Zero-Bug Shield AST & Syntax Audit",
    "ingest_docs": "Index Core Docs into Knowledge Graph",
    "save_checkpoint": "Save Continuous SQLite State Checkpoint",
    "ncc_pulse": "Pulse C++11 NCC Telemetry & Memory Recall",
    "resilience_win": "Log Verified Workflow Win in Goal Ladder",
}

DEFAULT_WORKFLOWS = [
    (
        "wf_morning_sync",
        "Daily Workstation & Hardware Sync",
        ["scan_hardware", "ncc_pulse", "save_checkpoint", "resilience_win"],
    ),
    (
        "wf_code_ship_check",
        "Pre-Commit Code Integrity & Graph Update",
        ["bug_shield_audit", "ingest_docs", "save_checkpoint"],
    ),
]

class TaskWorkflowEngine:
    """SQLite-backed task board and custom multi-step workflow builder/executor."""

    def __init__(
        self,
        bus,
        m16=None,
        bug_shield=None,
        accolade=None,
        ncc=None,
        resilience=None,
        nexus=None,
        db_path: Optional[str] = None,
    ):
        self.bus = bus
        self.m16 = m16
        self.bug_shield = bug_shield
        self.accolade = accolade
        self.ncc = ncc
        self.resilience = resilience
        self.nexus = nexus

        self.db_path = db_path or os.path.expanduser("~/.auren/task_workflows.db")
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._lock = threading.RLock()
        self.recent_runs: List[Dict[str, Any]] = []
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        with self._lock, closing(self._connect()) as conn, conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_tasks (
                    task_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS custom_workflows (
                    wf_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    steps_json TEXT NOT NULL,
                    run_count INTEGER NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            now = time.time()
            for wf_id, name, steps in DEFAULT_WORKFLOWS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO custom_workflows (wf_id, name, steps_json, run_count, updated_at)
                    VALUES (?, ?, ?, 0, ?)
                    """,
                    (wf_id, name, json.dumps(steps), now),
                )
            existing_tasks = conn.execute("SELECT COUNT(*) FROM user_tasks").fetchone()[0]
            if existing_tasks == 0:
                conn.execute(
                    """
                    INSERT INTO user_tasks (task_id, title, priority, status, created_at, updated_at)
                    VALUES (?, ?, 'HIGH', 'IN_PROGRESS', ?, ?)
                    """,
                    ("task_initial_1", "Verify custom multi-step workflows in live HUD", now, now),
                )

    def add_task(self, title: str, priority: str = "NORMAL") -> Dict[str, Any]:
        clean = str(title or "").strip()[:180]
        if not clean:
            return {"error": "empty_title"}
        prio = str(priority or "NORMAL").upper()
        if prio not in ("HIGH", "NORMAL", "LOW"):
            prio = "NORMAL"
        tid = f"task_{uuid.uuid4().hex[:8]}"
        now = time.time()
        with self._lock, closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT INTO user_tasks (task_id, title, priority, status, created_at, updated_at) VALUES (?, ?, ?, 'TODO', ?, ?)",
                (tid, clean, prio, now, now),
            )
        if self.bus is not None:
            self.bus.publish("workflows.task_added", "milestone17", {"task_id": tid, "title": clean})
        return self.get_snapshot()

    def advance_task_status(self, task_id: str) -> Dict[str, Any]:
        cycle = {"TODO": "IN_PROGRESS", "IN_PROGRESS": "DONE", "DONE": "TODO"}
        now = time.time()
        completed_title = ""
        with self._lock, closing(self._connect()) as conn, conn:
            row = conn.execute("SELECT title, status FROM user_tasks WHERE task_id = ?", (task_id,)).fetchone()
            if row:
                next_st = cycle.get(row[1], "TODO")
                conn.execute(
                    "UPDATE user_tasks SET status = ?, updated_at = ? WHERE task_id = ?",
                    (next_st, now, task_id),
                )
                if next_st == "DONE":
                    completed_title = row[0]
        if completed_title and self.resilience is not None:
            self.resilience.record_win("execution", f"Completed task: {completed_title}")
        return self.get_snapshot()

    def delete_task(self, task_id: str) -> Dict[str, Any]:
        with self._lock, closing(self._connect()) as conn, conn:
            conn.execute("DELETE FROM user_tasks WHERE task_id = ?", (task_id,))
        return self.get_snapshot()

    def create_workflow(self, name: str, steps: List[str]) -> Dict[str, Any]:
        clean_name = str(name or "").strip()[:100]
        valid_steps = [s for s in (steps or []) if s in AVAILABLE_STEP_ACTIONS]
        if not clean_name or not valid_steps:
            return {"error": "invalid_workflow_spec"}
        wf_id = f"wf_{uuid.uuid4().hex[:8]}"
        now = time.time()
        with self._lock, closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT INTO custom_workflows (wf_id, name, steps_json, run_count, updated_at) VALUES (?, ?, ?, 0, ?)",
                (wf_id, clean_name, json.dumps(valid_steps), now),
            )
        return self.get_snapshot()

    def _execute_single_step(self, action: str) -> str:
        if action == "scan_hardware":
            esp = self.m16.scan_esp32_ports() if self.m16 is not None else {"ports": []}
            adb = self.nexus.auto_link_adb_phone() if self.nexus is not None else {"devices": []}
            return f"ESP32 ports={len(esp.get('ports', []))}, ADB phones={len(adb.get('devices', []))}"
        if action == "bug_shield_audit":
            if self.bug_shield is None:
                return "BugShield unavailable"
            rep = self.bug_shield.run_full_audit(verify_cpp=False)
            return f"{rep['status']} ({rep['files_scanned']} files, {rep['issue_count']} issues)"
        if action == "ingest_docs":
            if self.m16 is None:
                return "Knowledge graph unavailable"
            repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            count = 0
            for fn in ("README.md", "COMMANDS.md", "core/workflow_tasks.py"):
                fp = os.path.join(repo_root, fn)
                if os.path.isfile(fp):
                    with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                        self.m16.kg.ingest_document(fn, f.read(1800))
                    count += 1
            return f"Linked {count} documents into Knowledge Graph"
        if action == "save_checkpoint":
            if self.accolade is None:
                return "Checkpoint engine unavailable"
            self.accolade.save_checkpoint()
            return "Saved continuous SQLite checkpoint"
        if action == "ncc_pulse":
            if self.ncc is None:
                return "NCC engine unavailable"
            res = self.ncc.query_stimulus("Workflow telemetry pulse")
            return f"Sync={float(res.get('claustrum_sync', 0))*100:.1f}%, Memories={res.get('recalled_memories', 0)}"
        if action == "resilience_win":
            if self.resilience is None:
                return "Resilience engine unavailable"
            snap = self.resilience.record_win("execution", "Custom workflow completed")
            return f"Total Wins={snap.get('total_wins', 0)}"
        return f"Unknown action: {action}"

    def run_workflow(self, wf_id: str) -> Dict[str, Any]:
        with self._lock, closing(self._connect()) as conn, conn:
            row = conn.execute(
                "SELECT name, steps_json FROM custom_workflows WHERE wf_id = ?",
                (wf_id,),
            ).fetchone()
            if not row:
                return {"error": "workflow_not_found", "wf_id": wf_id}
            wf_name, steps_raw = row[0], row[1]
            steps = json.loads(steps_raw)

        t0 = time.perf_counter()
        step_results: List[Dict[str, Any]] = []
        for idx, act in enumerate(steps, start=1):
            st_start = time.perf_counter()
            detail = self._execute_single_step(act)
            ms = round((time.perf_counter() - st_start) * 1000.0, 1)
            step_results.append({
                "step_num": idx,
                "action": act,
                "label": AVAILABLE_STEP_ACTIONS.get(act, act),
                "detail": detail,
                "ms": ms,
            })

        total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        now = time.time()
        with self._lock, closing(self._connect()) as conn, conn:
            conn.execute(
                "UPDATE custom_workflows SET run_count = run_count + 1, updated_at = ? WHERE wf_id = ?",
                (now, wf_id),
            )

        run_record = {
            "wf_id": wf_id,
            "name": wf_name,
            "status": "COMPLETED",
            "total_ms": total_ms,
            "timestamp": now,
            "steps": step_results,
        }
        with self._lock:
            self.recent_runs.append(run_record)
            self.recent_runs = self.recent_runs[-8:]
        if self.bus is not None:
            self.bus.publish("workflows.executed", "milestone17", {"wf_id": wf_id, "name": wf_name})
        return run_record

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock, closing(self._connect()) as conn, conn:
            t_rows = conn.execute(
                "SELECT task_id, title, priority, status, updated_at FROM user_tasks ORDER BY updated_at DESC LIMIT 20"
            ).fetchall()
            w_rows = conn.execute(
                "SELECT wf_id, name, steps_json, run_count FROM custom_workflows ORDER BY updated_at DESC LIMIT 12"
            ).fetchall()
            return {
                "available_actions": dict(AVAILABLE_STEP_ACTIONS),
                "tasks": [
                    {"task_id": r[0], "title": r[1], "priority": r[2], "status": r[3], "updated_at": r[4]}
                    for r in t_rows
                ],
                "workflows": [
                    {"wf_id": r[0], "name": r[1], "steps": json.loads(r[2]), "run_count": r[3]}
                    for r in w_rows
                ],
                "recent_runs": list(reversed(self.recent_runs[-3:])),
            }
