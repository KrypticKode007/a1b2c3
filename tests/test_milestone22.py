import sqlite3
import time
from core.event_bus import EventBus
from core.milestone4_engine import Milestone4Coordinator
from core.fault_recovery import FaultRecoveryEngine

def test_m22_circuit_breaker_atomic_rollback_and_watchdog(tmp_path):
    bus = EventBus()
    m4 = Milestone4Coordinator(bus=bus, db_path=str(tmp_path / "m4.db"))
    fr = FaultRecoveryEngine(
        bus=bus,
        m4=m4,
        auren_dir=str(tmp_path),
        failure_threshold=2,
        recovery_timeout_sec=0.05,
        heartbeat_timeout_sec=0.05,
    )

    try:
        # 1. Seed a SQLite table and take an atomic checkpoint
        sample_db = tmp_path / "state.db"
        conn = sqlite3.connect(str(sample_db))
        conn.execute("CREATE TABLE kv (k TEXT PRIMARY KEY, v TEXT)")
        conn.execute("INSERT INTO kv VALUES ('mode', 'stable')")
        conn.commit()
        conn.close()

        cp = fr.create_atomic_checkpoint(label="before_mutation")
        assert "state.db" in cp["databases"]

        # Mutate database, then verify atomic rollback restores 'stable'
        conn = sqlite3.connect(str(sample_db))
        conn.execute("UPDATE kv SET v = 'corrupted' WHERE k = 'mode'")
        conn.commit()
        conn.close()

        rb = fr.rollback_to_checkpoint(cp["checkpoint_id"])
        assert rb["rolled_back"] is True

        conn = sqlite3.connect(str(sample_db))
        val = conn.execute("SELECT v FROM kv WHERE k = 'mode'").fetchone()[0]
        conn.close()
        assert val == "stable"

        # 2. Verify circuit breaker trips to OPEN, sheds load, and recovers via HALF_OPEN -> CLOSED
        assert fr.allow_non_critical_work() is True
        fr.record_failure("Simulated spike 1")
        fr.record_failure("Simulated spike 2")
        assert fr.circuit_state == "OPEN"
        assert fr.load_shedding_active is True
        assert fr.allow_non_critical_work() is False

        time.sleep(0.06)
        assert fr.allow_non_critical_work() is True
        assert fr.circuit_state == "HALF_OPEN"
        fr.record_success("Recovered cleanly")
        assert fr.circuit_state == "CLOSED"

        # 3. Verify watchdog timeout engages fail-closed safe mode (E-Stop ACTIVE)
        fr.clear_safe_mode()
        m4.robotics.estop_active = False
        fr.record_heartbeat("sensor_bridge")
        time.sleep(0.06)
        wd = fr.audit_watchdogs()
        assert "sensor_bridge" in wd["stalled_components"]
        assert wd["safe_mode_engaged"] is True
        assert m4.robotics.estop_active is True
    finally:
        m4.close()
