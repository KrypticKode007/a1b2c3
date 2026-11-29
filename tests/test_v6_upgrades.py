import pytest
from core.semantic_memory import HolonomicSQLiteMemory
from core.capability_forge import execute_forged_tool, SecurityError
from core.uart_watchdog import RoboticsWatchdog


def test_sqlite_actr_memory(tmp_path):
    db_file = tmp_path / "test_ledger.db"
    mem = HolonomicSQLiteMemory(db_path=str(db_file), legacy_json_path=str(tmp_path / "none.json"))
    mem.store("Motor calibration nominal", [1.0, 0.0, 0.0, 0.0])
    mem.store("Unrelated audio event", [0.0, 1.0, 0.0, 0.0])

    hits = mem.retrieve_actr([1.0, 0.0, 0.0, 0.0], top_k=1)
    assert len(hits) == 1
    assert hits[0]["content"] == "Motor calibration nominal"
    assert hits[0]["similarity"] == pytest.approx(1.0, rel=1e-3)


def test_jit_forge_sandbox_blocks_imports():
    with pytest.raises(SecurityError):
        execute_forged_tool("import os\ndef run(): return os.getcwd()")


def test_jit_forge_sandbox_executes_safe_code():
    res = execute_forged_tool("def run(a, b): return a + b", payload={"a": 19, "b": 23})
    assert res == {"ok": True, "result": 42}


def test_uart_watchdog_tilt_estop():
    wd = RoboticsWatchdog(max_tilt_deg=35.0)
    wd.set_velocity(0.5, 0.1)
    assert wd._estop_active is False

    # Simulate > 35 degree tilt
    tilt = wd.feed_imu(8.0, 0.0, 5.5)
    assert tilt > 35.0
    assert wd._estop_active is True
