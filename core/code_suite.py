import json
import os
import socket
import sqlite3
import subprocess
import threading
import time
import urllib.request
import weakref
from typing import Any, Dict, List, Optional

DEFAULT_MODELS = [
    "qwen2.5-coder:3b",
    "llama3.2:3b",
    "llama3.2:1b",
    "ncc-cpp11-local",
]

DEFAULT_GOALS = [
    ("service", "Human Assistance & Reliable Service", 0.80),
    ("harmony", "Safe & Respectful System Harmony", 0.90),
    ("craft", "Continuous Code Quality & Verification", 0.85),
]

class CodeWithAurenSuite:
    """Multi-model coding terminal, bounded command runner, and persistent goal tracker."""

    def __init__(self, bus=None, ncc=None, bug_shield=None, inner_monologue=None, db_path: Optional[str] = None):
        self.bus = bus
        self.ncc = ncc
        self.bug_shield = bug_shield
        self.inner_monologue = inner_monologue

        self.db_path = db_path or os.path.expanduser("~/.auren/code_suite.db")
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._lock = threading.Lock()
        self.active_model = os.getenv("LLM_MODEL", "qwen2.5-coder:3b")
        self.available_models = list(DEFAULT_MODELS)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        weakref.finalize(self, self.conn.close)
        self._init_db()

    def _init_db(self) -> None:
        with self._lock, self.conn:
            self.conn.execute("PRAGMA journal_mode=WAL;")
            self.conn.execute("PRAGMA synchronous=NORMAL;")
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS persistent_goals (
                    slug TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    progress REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS terminal_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    model TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    output TEXT NOT NULL
                )
                """
            )
            now = time.time()
            for slug, title, prog in DEFAULT_GOALS:
                self.conn.execute(
                    "INSERT OR IGNORE INTO persistent_goals (slug, title, progress, updated_at) VALUES (?, ?, ?, ?)",
                    (slug, title, prog, now),
                )

    def set_model(self, model_name: str) -> str:
        clean = str(model_name or "").strip()
        if not clean:
            return self.active_model
        with self._lock:
            if clean not in self.available_models:
                self.available_models.append(clean)
            self.active_model = clean
        return self.active_model

    def advance_goal(self, slug: str, delta: float = 0.02) -> None:
        now = time.time()
        with self._lock, self.conn:
            row = self.conn.execute("SELECT progress FROM persistent_goals WHERE slug = ?", (slug,)).fetchone()
            if row:
                new_val = max(0.0, min(1.0, round(float(row[0]) + delta, 4)))
                self.conn.execute(
                    "UPDATE persistent_goals SET progress = ?, updated_at = ? WHERE slug = ?",
                    (new_val, now, slug),
                )

    def _query_ollama(self, model: str, prompt: str) -> Optional[str]:
        host = os.getenv("OLLAMA_HOST", "127.0.0.1:11434")
        parts = host.split(":")
        h_name = parts[0]
        h_port = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 11434
        try:
            with socket.create_connection((h_name, h_port), timeout=0.25):
                pass
        except Exception:
            return None

        try:
            payload = json.dumps({
                "model": model,
                "prompt": f"You are Auren, a helpful local coding assistant. Be concise and accurate.\nUser: {prompt}",
                "stream": False,
            }).encode("utf-8")
            req = urllib.request.Request(
                f"http://{h_name}:{h_port}/api/generate",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return str(data.get("response", "")).strip() or None
        except Exception:
            return None

    def run_terminal_command(self, command: str, mode: str = "ask", model: Optional[str] = None) -> Dict[str, Any]:
        clean = str(command or "").strip()
        if not clean:
            return {"status": "empty", "output": ""}

        chosen_model = self.set_model(model) if model else self.active_model
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        py_bin = os.path.join(repo_root, ".venv", "bin", "python")
        if not os.path.exists(py_bin):
            py_bin = "python3"

        output = ""
        if mode == "python":
            # Run bounded Python snippet in a separate subprocess without eval/exec in host
            if self.bug_shield is not None:
                issues = self.bug_shield.inspect_source_text("terminal_snippet.py", clean)
                if issues:
                    return {"status": "BLOCKED_BUG_SHIELD", "output": f"Blocked by BugShield: {issues[0]['detail']}"}
            try:
                proc = subprocess.run(
                    [py_bin, "-c", clean],
                    cwd=repo_root,
                    capture_output=True,
                    text=True,
                    timeout=5.0,
                )
                output = (proc.stdout + proc.stderr).strip() or "(Executed cleanly with no stdout)"
                self.advance_goal("craft", 0.02)
            except Exception as exc:
                output = f"Execution error: {exc}"
        elif mode == "audit":
            if self.bug_shield is not None:
                rep = self.bug_shield.run_full_audit(verify_cpp=True)
                output = f"BugShield: {rep['status']} | Files: {rep['files_scanned']} | Issues: {rep['issue_count']}"
                self.advance_goal("harmony", 0.02)
            else:
                output = "BugShield unavailable."
        else:
            # Multi-model coding/assistant prompt
            if chosen_model != "ncc-cpp11-local":
                output = self._query_ollama(chosen_model, clean) or ""
            if not output and self.ncc is not None:
                ncc_res = self.ncc.query_stimulus(clean)
                output = f"[{chosen_model} -> NCC Local] {ncc_res.get('reply', '')}"
            if not output:
                output = f"[{chosen_model}] Ready. Local task logged: {clean}"
            self.advance_goal("service", 0.02)

        if self.inner_monologue is not None:
            with self.inner_monologue._lock:
                self.inner_monologue.state.focus += 0.05
                self.inner_monologue.state.cognitive_load += 0.04
                self.inner_monologue.state.clamp()

        now = time.time()
        with self._lock, self.conn:
            self.conn.execute(
                "INSERT INTO terminal_history (timestamp, model, mode, prompt, output) VALUES (?, ?, ?, ?, ?)",
                (now, chosen_model, mode, clean, output),
            )

        if self.bus is not None:
            self.bus.publish("code_suite.executed", "code_suite", {"model": chosen_model, "mode": mode, "prompt": clean})

        return {"status": "ok", "model": chosen_model, "mode": mode, "prompt": clean, "output": output}

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            goals = [
                {"slug": r[0], "title": r[1], "progress": r[2]}
                for r in self.conn.execute("SELECT slug, title, progress FROM persistent_goals ORDER BY slug ASC").fetchall()
            ]
            history = [
                {"id": r[0], "timestamp": r[1], "model": r[2], "mode": r[3], "prompt": r[4], "output": r[5]}
                for r in self.conn.execute(
                    "SELECT id, timestamp, model, mode, prompt, output FROM terminal_history ORDER BY id DESC LIMIT 12"
                ).fetchall()
            ]
            return {
                "active_model": self.active_model,
                "available_models": list(self.available_models),
                "goals": goals,
                "history": list(reversed(history)),
                "subjective_frame": {
                    "mode": "simulated_internal_telemetry",
                    "note": "Programmed software telemetry and human-aligned goal tracking.",
                },
            }

    def close(self) -> None:
        with self._lock:
            try:
                self.conn.close()
            except Exception:
                pass
