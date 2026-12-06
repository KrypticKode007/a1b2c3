import os
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

class Milestone24CoreSyncEngine:
    """Eliminates HUD polling lag via TTL-cached unified state aggregation and manages repo/GitHub sync hygiene."""

    RUNTIME_IGNORE_ENTRIES = [
        "*.log",
        "*.db",
        "*.db-wal",
        "*.db-shm",
        "__pycache__/",
        ".pytest_cache/",
        "nano",
        "auren_ncc_engine",
        "tests/test_ncc_engine",
    ]

    def __init__(self, system_ref: Any, repo_root: Optional[str] = None):
        self.system = system_ref
        self.repo_root = Path(repo_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).resolve()
        self._lock = threading.RLock()
        self._cache_ttl_sec = 1.5
        self._last_pulse_ts = 0.0
        self._cached_pulse: Dict[str, Any] = {}
        self.cleanups_run = 0
        self._git_cache_ts = 0.0
        self._git_cache: Dict[str, Any] = {'branch': 'main', 'dirty_files': 0, 'ahead': 0, 'behind': 0, 'in_sync': True}

    def get_unified_pulse(self, force_refresh: bool = False) -> Dict[str, Any]:
        """Returns a single consolidated, TTL-cached state snapshot across all active subsystems."""
        now = time.time()
        with self._lock:
            if not force_refresh and self._cached_pulse and (now - self._last_pulse_ts) < self._cache_ttl_sec:
                out = dict(self._cached_pulse)
                out["cache_hit"] = True
                return out

            sys_obj = self.system
            pulse: Dict[str, Any] = {
                "timestamp": now,
                "cache_hit": False,
                "git": self.get_git_sync_status(),
            }

            for key, attr in (
                ("m16", "m16"),
                ("workflows", "workflows"),
                ("m19", "m19"),
                ("m20", "m20"),
                ("m23", "m23"),
                ("code_suite", "code_suite"),
                ("resilience", "resilience"),
                ("accolade", "accolade"),
            ):
                sub = getattr(sys_obj, attr, None)
                if sub is not None and hasattr(sub, "get_snapshot"):
                    try:
                        pulse[key] = sub.get_snapshot()
                    except Exception as exc:
                        pulse[key] = {"error": str(exc)}

            self._cached_pulse = pulse
            self._last_pulse_ts = now
            return dict(pulse)

    def get_git_sync_status(self) -> Dict[str, Any]:
        """Checks current branch, uncommitted file count, and ahead/behind commits vs origin/main (15s cached)."""
        now = time.time()
        if (now - self._git_cache_ts) < 15.0 and self._git_cache_ts > 0.0:
            return dict(self._git_cache)
        if not (self.repo_root / ".git").exists():
            return {"branch": "unknown", "dirty_files": 0, "ahead": 0, "behind": 0, "in_sync": True}

        def _git(*args: str) -> str:
            res = subprocess.run(
                ["git", *args],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                timeout=3.0,
            )
            return res.stdout.strip() if res.returncode == 0 else ""

        branch = _git("rev-parse", "--abbrev-ref", "HEAD") or "main"
        status_lines = [ln for ln in _git("status", "--porcelain").splitlines() if ln.strip()]
        counts = _git("rev-list", "--left-right", "--count", "origin/main...HEAD")
        behind, ahead = 0, 0
        if counts and len(counts.split()) == 2:
            parts = counts.split()
            behind, ahead = int(parts[0]), int(parts[1])

        self._git_cache = {
            "branch": branch,
            "dirty_files": len(status_lines),
            "ahead": ahead,
            "behind": behind,
            "in_sync": (len(status_lines) == 0 and ahead == 0 and behind == 0),
        }
        self._git_cache_ts = now
        return dict(self._git_cache)

    def run_workspace_hygiene(self) -> Dict[str, Any]:
        """Hardens .gitignore and removes stale __pycache__ / temporary artifacts without touching user data."""
        gitignore = self.repo_root / ".gitignore"
        existing = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
        lines = existing.splitlines()
        added = 0
        for entry in self.RUNTIME_IGNORE_ENTRIES:
            if entry not in lines:
                lines.append(entry)
                added += 1
        if added > 0:
            gitignore.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

        removed_caches = 0
        for cache_dir in self.repo_root.rglob("__pycache__"):
            if ".venv" in cache_dir.parts or ".git" in cache_dir.parts:
                continue
            shutil.rmtree(cache_dir, ignore_errors=True)
            removed_caches += 1

        with self._lock:
            self.cleanups_run += 1
            self._last_pulse_ts = 0.0

        return {
            "status": "CLEAN",
            "gitignore_rules_added": added,
            "caches_purged": removed_caches,
            "git": self.get_git_sync_status(),
        }
