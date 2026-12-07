import os
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

class FaultRecoveryEngine:
    """Provides circuit-breaker load shedding, atomic SQLite checkpoints/rollback, and fail-closed watchdogs."""

    def __init__(
        self,
        bus,
        m4=None,
        thermal_guard=None,
        auren_dir: Optional[str] = None,
        failure_threshold: int = 3,
        recovery_timeout_sec: float = 30.0,
        heartbeat_timeout_sec: float = 15.0,
    ):
        self.bus = bus
        self.m4 = m4
        self.thermal_guard = thermal_guard

        self.auren_dir = Path(auren_dir or os.path.expanduser("~/.auren"))
        self.auren_dir.mkdir(parents=True, exist_ok=True)
        self.checkpoint_dir = self.auren_dir / "fault_checkpoints"
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

        self.failure_threshold = max(1, int(failure_threshold))
        self.recovery_timeout_sec = float(recovery_timeout_sec)
        self.heartbeat_timeout_sec = float(heartbeat_timeout_sec)

        self._lock = threading.RLock()
        self.circuit_state = "CLOSED"  # CLOSED (normal), OPEN (shedding load), HALF_OPEN (testing recovery)
        self.consecutive_failures = 0
        self.last_failure_time = 0.0
        self.load_shedding_active = False
        self.safe_mode_engaged = False
        self.last_event_note = "All subsystems nominal; circuit CLOSED."

        self.heartbeats: Dict[str, float] = {}
        self.checkpoints: List[Dict[str, Any]] = []
        self._subscribe_events()

    def _subscribe_events(self) -> None:
        def _on_event(evt) -> None:
            topic = getattr(evt, "topic", "")
            source = getattr(evt, "source", "")
            if source:
                self.record_heartbeat(source)
            if topic in ("system.thermal_throttle", "robotics.safety_trip"):
                self.record_failure(f"Event trigger: {topic}")

        if self.bus is not None:
            self.bus.subscribe("*", _on_event)

    # 1. Circuit Breaker & Automatic Load Shedding
    def record_failure(self, reason: str = "Subsystem fault") -> Dict[str, Any]:
        with self._lock:
            self.consecutive_failures += 1
            self.last_failure_time = time.time()
            if self.consecutive_failures >= self.failure_threshold:
                self.circuit_state = "OPEN"
                self.load_shedding_active = True
                self.last_event_note = f"Circuit OPEN (load shedding active): {reason}"
                self._engage_fail_closed_safe_mode(reason)
            else:
                self.last_event_note = (
                    f"Fault {self.consecutive_failures}/{self.failure_threshold}: {reason}"
                )
        if self.bus is not None:
            self.bus.publish(
                "fault_recovery.circuit_update",
                "milestone22",
                {"circuit_state": self.circuit_state, "reason": reason},
            )
        return self.get_snapshot()

    def record_success(self, note: str = "Operation succeeded") -> Dict[str, Any]:
        with self._lock:
            self.consecutive_failures = 0
            if self.circuit_state in ("OPEN", "HALF_OPEN"):
                self.circuit_state = "CLOSED"
                self.load_shedding_active = False
                self.last_event_note = f"Circuit restored to CLOSED: {note}"
        return self.get_snapshot()

    def allow_non_critical_work(self) -> bool:
        """Returns False while circuit is OPEN so background polling sheds load."""
        with self._lock:
            if self.circuit_state == "CLOSED":
                return True
            if self.circuit_state == "OPEN":
                if (time.time() - self.last_failure_time) >= self.recovery_timeout_sec:
                    self.circuit_state = "HALF_OPEN"
                    self.last_event_note = "Circuit HALF_OPEN: probing recovery..."
                    return True
                return False
            return True

    # 2. Atomic Pre-Transition Checkpoints & Rollback
    def create_atomic_checkpoint(self, label: str = "pre_transition") -> Dict[str, Any]:
        """Creates an atomic SQLite backup of all active .db files and verifies integrity."""
        safe_label = "".join(c if c.isalnum() or c in "-_" else "_" for c in str(label))[:40]
        cp_id = f"cp_{int(time.time() * 1000)}_{safe_label}"
        dest_dir = self.checkpoint_dir / cp_id
        dest_dir.mkdir(parents=True, exist_ok=True)

        backed_up: List[str] = []
        with self._lock:
            for db_path in sorted(self.auren_dir.glob("*.db")):
                target_file = dest_dir / db_path.name
                src_conn = sqlite3.connect(str(db_path), timeout=10.0)
                dst_conn = sqlite3.connect(str(target_file), timeout=10.0)
                try:
                    src_conn.backup(dst_conn)
                    check = dst_conn.execute("PRAGMA integrity_check;").fetchone()
                    if check and check[0] == "ok":
                        backed_up.append(db_path.name)
                finally:
                    dst_conn.close()
                    src_conn.close()

            record = {
                "checkpoint_id": cp_id,
                "label": label,
                "timestamp": time.time(),
                "path": str(dest_dir),
                "databases": backed_up,
            }
            self.checkpoints.append(record)
            self.checkpoints = self.checkpoints[-10:]
            self.last_event_note = f"Atomic checkpoint saved ({len(backed_up)} DBs): {cp_id}"

        if self.bus is not None:
            self.bus.publish("fault_recovery.checkpoint_created", "milestone22", record)
        return record

    def rollback_to_checkpoint(self, checkpoint_id: Optional[str] = None) -> Dict[str, Any]:
        """Restores SQLite databases atomically from the specified (or latest) verified checkpoint."""
        with self._lock:
            if not self.checkpoints:
                return {"rolled_back": False, "error": "no_checkpoints_available"}
            target_cp = None
            if checkpoint_id:
                target_cp = next((c for c in self.checkpoints if c["checkpoint_id"] == checkpoint_id), None)
            else:
                target_cp = self.checkpoints[-1]

            if target_cp is None:
                return {"rolled_back": False, "error": "checkpoint_not_found"}

            cp_dir = Path(target_cp["path"])
            if not cp_dir.is_dir():
                return {"rolled_back": False, "error": "checkpoint_directory_missing"}

            restored: List[str] = []
            for snap_db in sorted(cp_dir.glob("*.db")):
                live_db = self.auren_dir / snap_db.name
                src_conn = sqlite3.connect(str(snap_db), timeout=10.0)
                dst_conn = sqlite3.connect(str(live_db), timeout=10.0)
                try:
                    src_conn.backup(dst_conn)
                    restored.append(snap_db.name)
                finally:
                    dst_conn.close()
                    src_conn.close()

            self.last_event_note = f"Rolled back {len(restored)} DBs to {target_cp['checkpoint_id']}"

        if self.bus is not None:
            self.bus.publish(
                "fault_recovery.rollback_complete",
                "milestone22",
                {"checkpoint_id": target_cp["checkpoint_id"], "restored": restored},
            )
        return {"rolled_back": True, "checkpoint_id": target_cp["checkpoint_id"], "restored": restored}

    # 3. Subsystem Watchdog & Fail-Closed Safe Mode
    def record_heartbeat(self, component: str) -> None:
        with self._lock:
            self.heartbeats[str(component)] = time.time()

    def audit_watchdogs(self) -> Dict[str, Any]:
        now = time.time()
        stalled: List[str] = []
        with self._lock:
            for comp, last_ts in self.heartbeats.items():
                if (now - last_ts) > self.heartbeat_timeout_sec:
                    stalled.append(comp)
            if stalled:
                self._engage_fail_closed_safe_mode(f"Watchdog timeout: {', '.join(stalled)}")
        return {"stalled_components": stalled, "safe_mode_engaged": self.safe_mode_engaged}

    def _engage_fail_closed_safe_mode(self, reason: str) -> None:
        self.safe_mode_engaged = True
        if self.m4 is not None and hasattr(self.m4, "robotics"):
            lock = getattr(self.m4, "_lock", None)
            if lock:
                lock.acquire()
            try:
                self.m4.robotics.estop_active = True
                self.m4.robotics.mode = "INHIBITED"
            finally:
                if lock:
                    lock.release()

    def clear_safe_mode(self) -> Dict[str, Any]:
        with self._lock:
            self.safe_mode_engaged = False
            self.consecutive_failures = 0
            self.circuit_state = "CLOSED"
            self.load_shedding_active = False
            self.last_event_note = "Safe mode cleared; circuit CLOSED."
        return self.get_snapshot()

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "circuit_state": self.circuit_state,
                "consecutive_failures": self.consecutive_failures,
                "failure_threshold": self.failure_threshold,
                "load_shedding_active": self.load_shedding_active,
                "safe_mode_engaged": self.safe_mode_engaged,
                "last_event_note": self.last_event_note,
                "checkpoint_count": len(self.checkpoints),
                "latest_checkpoint": self.checkpoints[-1]["checkpoint_id"] if self.checkpoints else None,
                "tracked_heartbeats": len(self.heartbeats),
            }
