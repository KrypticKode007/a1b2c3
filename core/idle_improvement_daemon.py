import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict
from core.immune_hunter import ImmuneHunter
from core.proactive_skills import web_lookup

class IdleImprovementDaemon:
    """Runs lightweight memory consolidation, topic pre-warming, and health audits during idle periods."""

    def __init__(self, interval_sec: float = 1800.0):
        self.interval_sec = interval_sec
        self.auren_dir = Path(os.path.expanduser("~/.auren"))
        self.auren_dir.mkdir(parents=True, exist_ok=True)
        self.profile_path = self.auren_dir / "user_profile.json"
        self.cache_path = self.auren_dir / "knowledge_cache.json"
        self.last_user_activity = time.time()
        self._started = False

    def mark_active(self) -> None:
        self.last_user_activity = time.time()

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        t = threading.Thread(target=self._loop, daemon=True, name="auren-idle-improver")
        t.start()

    def run_cycle(self) -> Dict[str, Any]:
        # 1. Consolidate & deduplicate user profile memory
        interests = []
        if self.profile_path.exists():
            try:
                prof = json.loads(self.profile_path.read_text(encoding="utf-8"))
                interests = list(dict.fromkeys(prof.get("interests", [])))[-15:]
                topics = list(dict.fromkeys(prof.get("recent_topics", [])))[-10:]
                prof["interests"] = interests
                prof["recent_topics"] = topics
                self.profile_path.write_text(json.dumps(prof, indent=2), encoding="utf-8")
            except Exception:
                pass

        # 2. Pre-warm knowledge cache for one saved interest
        cached = {}
        if self.cache_path.exists():
            try:
                cached = json.loads(self.cache_path.read_text(encoding="utf-8"))
            except Exception:
                cached = {}
        for topic in interests:
            if topic not in cached:
                fact = web_lookup(topic)
                if fact:
                    cached[topic] = {"summary": fact, "updated_at": int(time.time())}
                    self.cache_path.write_text(json.dumps(cached, indent=2), encoding="utf-8")
                break

        # 3. Trim oversized server log & verify codebase health
        log_file = Path("auren_server.log")
        if log_file.exists() and log_file.stat().st_size > 512_000:
            lines = log_file.read_text(encoding="utf-8", errors="ignore").splitlines()[-200:]
            log_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        audit = ImmuneHunter(".").scan_repository()
        return {"healthy": audit["healthy"], "cached_topics": len(cached)}

    def _loop(self) -> None:
        while True:
            time.sleep(self.interval_sec)
            # Only run when user has been idle for at least 5 minutes
            if time.time() - self.last_user_activity >= 300:
                try:
                    self.run_cycle()
                except Exception:
                    pass
