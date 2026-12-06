import os
import shutil
import sqlite3
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

class Milestone20NexusOpsEngine:
    """Combines Unified Knowledge Explorer, Power-Aware Scheduler, Patch/Backup Time-Machine, and Vision Bridge."""

    def __init__(
        self,
        bus,
        memory=None,
        m16=None,
        m19=None,
        workflows=None,
        thermal_guard=None,
        auren_dir: Optional[str] = None,
    ):
        self.bus = bus
        self.memory = memory
        self.m16 = m16
        self.m19 = m19
        self.workflows = workflows
        self.thermal_guard = thermal_guard

        self.auren_dir = Path(auren_dir or os.path.expanduser("~/.auren"))
        self.auren_dir.mkdir(parents=True, exist_ok=True)
        self.patch_dir = self.auren_dir / "patches"
        self.patch_dir.mkdir(parents=True, exist_ok=True)
        self.backup_root = self.auren_dir / "backups"
        self.backup_root.mkdir(parents=True, exist_ok=True)

        self._lock = threading.RLock()
        self.scheduler_enabled = False
        self.scheduler_interval_sec = 45.0
        self.scheduler_runs = 0
        self.scheduler_status = "STANDBY (Toggle ON for AC/Battery-Safe Auto-Run)"
        self.vision_captures = 0
        self.last_vision_summary = "Vision bridge ready (on-demand local capture)."
        self._stop_evt = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_evt.clear()
        self._thread = threading.Thread(target=self._scheduler_loop, name="m20-power-scheduler", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_evt.set()
        if self._thread is not None:
            self._thread.join(timeout=1.5)

    def _is_power_safe(self) -> tuple[bool, str]:
        if self.thermal_guard is None:
            return True, "Nominal power"
        st = getattr(self.thermal_guard, "state", None)
        if st is None:
            return True, "Nominal power"
        if getattr(st, "throttled", False):
            return False, f"Paused: Thermal throttle active ({getattr(st, 'mode', 'THROTTLED')})"
        ac = bool(getattr(st, "ac_connected", True))
        batt = int(getattr(st, "battery_pct", 100))
        if not ac and batt < 25:
            return False, f"Paused: Low battery ({batt}% BATT < 25%)"
        return True, f"Power OK ({'AC' if ac else f'{batt}% BATT'})"

    def _scheduler_loop(self) -> None:
        while not self._stop_evt.wait(self.scheduler_interval_sec):
            if not self.scheduler_enabled:
                continue
            self.run_scheduled_tick()

    def set_scheduler_enabled(self, enabled: bool) -> Dict[str, Any]:
        with self._lock:
            self.scheduler_enabled = bool(enabled)
            if self.scheduler_enabled:
                ok, reason = self._is_power_safe()
                self.scheduler_status = f"ACTIVE — {reason}" if ok else reason
            else:
                self.scheduler_status = "STANDBY (Paused by user)"
        return self.get_snapshot()

    def run_scheduled_tick(self) -> Dict[str, Any]:
        with self._lock:
            ok, reason = self._is_power_safe()
            if not ok:
                self.scheduler_status = reason
                return {"executed": False, "reason": reason, "snapshot": self.get_snapshot()}

            detail = "Heartbeat check complete"
            if self.m19 is not None:
                res = self.m19.execute_next_autonomous_task()
                detail = str(res.get("last_task_result", detail))[:140]
            self.scheduler_runs += 1
            self.scheduler_status = f"ACTIVE ({reason}) | Run #{self.scheduler_runs}: {detail}"

        if self.bus is not None:
            self.bus.publish("m20.scheduler_tick", "milestone20", {"runs": self.scheduler_runs, "detail": detail})
        return {"executed": True, "reason": reason, "detail": detail, "snapshot": self.get_snapshot()}

    def search_unified_knowledge(self, query: str, limit: int = 12) -> Dict[str, Any]:
        q = str(query or "").strip().lower()
        kg_matches: List[Dict[str, Any]] = []
        mem_matches: List[Dict[str, Any]] = []

        if self.m16 is not None and getattr(self.m16, "kg", None) is not None:
            snap = self.m16.kg.get_snapshot(limit=40)
            for node in snap.get("nodes", []):
                if not q or q in node.get("label", "").lower() or q in node.get("id", "").lower():
                    kg_matches.append(node)
                if len(kg_matches) >= limit:
                    break

        if self.memory is not None:
            try:
                if hasattr(self.memory, "recall"):
                    recalled = self.memory.recall(q or "auren", limit=limit)
                    for item in recalled or []:
                        text = item.get("content", str(item)) if isinstance(item, dict) else str(item)
                        mem_matches.append({"source": "ACT-R", "text": text[:200]})
            except Exception:
                pass

        return {
            "query": q,
            "kg_matches": kg_matches[:limit],
            "memory_matches": mem_matches[:limit],
            "total_hits": len(kg_matches) + len(mem_matches),
        }

    def ingest_quick_note(self, title: str, text: str) -> Dict[str, Any]:
        clean_title = str(title or "HUD Note").strip()[:100]
        clean_text = str(text or "").strip()[:2000]
        if not clean_text:
            return {"error": "empty_note"}
        kg_res = {}
        if self.m16 is not None and getattr(self.m16, "kg", None) is not None:
            kg_res = self.m16.kg.ingest_document(clean_title, clean_text)
        if self.bus is not None:
            self.bus.publish("memory.store", "milestone20", {"content": f"[{clean_title}] {clean_text}"})
        return {"status": "INGESTED", "title": clean_title, "kg": kg_res}

    def list_patches_and_backups(self) -> Dict[str, Any]:
        patches = sorted(self.patch_dir.glob("*.diff"), key=lambda p: p.stat().st_mtime, reverse=True)
        patch_list = [
            {
                "name": p.name,
                "path": str(p),
                "size_bytes": p.stat().st_size,
                "preview": p.read_text(encoding="utf-8", errors="ignore")[:600],
            }
            for p in patches[:8]
        ]
        backups = sorted([d for d in self.backup_root.iterdir() if d.is_dir()], key=lambda d: d.stat().st_mtime, reverse=True)
        backup_list = [
            {
                "name": d.name,
                "path": str(d),
                "db_count": len(list(d.glob("*.db"))),
            }
            for d in backups[:6]
        ]
        return {"patches": patch_list, "backups": backup_list}

    def create_database_snapshot(self) -> Dict[str, Any]:
        ts = time.strftime("%Y%m%d_%H%M%S")
        dest = self.backup_root / f"snapshot_{ts}_{int(time.time() * 1000) % 1000:03d}"
        dest.mkdir(parents=True, exist_ok=True)
        copied = 0
        for db_file in self.auren_dir.glob("*.db"):
            shutil.copy2(db_file, dest / db_file.name)
            copied += 1
        if self.bus is not None:
            self.bus.publish("m20.backup_created", "milestone20", {"path": str(dest), "db_count": copied})
        return {"status": "BACKUP_CREATED", "path": str(dest), "db_count": copied}

    def capture_local_vision_snapshot(self, mode: str = "screen") -> Dict[str, Any]:
        """Captures a bounded local screen preview on macOS or falls back cleanly in headless/CI mode."""
        out_path = self.auren_dir / "latest_vision_capture.png"
        captured_real = False
        if mode == "screen" and shutil.which("screencapture") and os.environ.get("AUREN_HEADLESS_VISION") != "1":
            try:
                res = subprocess.run(
                    ["screencapture", "-x", "-t", "png", str(out_path)],
                    timeout=3.0,
                    capture_output=True,
                )
                captured_real = res.returncode == 0 and out_path.is_file()
            except Exception:
                captured_real = False

        with self._lock:
            self.vision_captures += 1
            src_label = "macOS Display Capture" if captured_real else "Simulated Local Vision Frame"
            self.last_vision_summary = (
                f"[{src_label}] Capture #{self.vision_captures} verified at {time.strftime('%H:%M:%S')}."
            )
            summary = self.last_vision_summary

        if self.m16 is not None and getattr(self.m16, "kg", None) is not None:
            self.m16.kg.ingest_document(f"vision_capture_{self.vision_captures}", summary)
        if self.bus is not None:
            self.bus.publish("vision.frame_analyzed", "milestone20", {"summary": summary, "real": captured_real})
        return {"status": "CAPTURED", "real_capture": captured_real, "summary": summary, "captures": self.vision_captures}

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            kg_data = self.m16.kg.get_snapshot(limit=20) if (self.m16 is not None and getattr(self.m16, "kg", None) is not None) else {"nodes": [], "edges": []}
            pb = self.list_patches_and_backups()
            return {
                "scheduler_enabled": self.scheduler_enabled,
                "scheduler_runs": self.scheduler_runs,
                "scheduler_status": self.scheduler_status,
                "vision_captures": self.vision_captures,
                "last_vision_summary": self.last_vision_summary,
                "kg": kg_data,
                "patches": pb["patches"],
                "backups": pb["backups"],
            }
