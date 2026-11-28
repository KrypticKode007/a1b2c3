from core.ros2_wifi_bridge import format_ros2_twist_envelope
from core.runtime import AurenRuntime


def test_ros2_twist_envelope_zeroes_on_estop():
    active = format_ros2_twist_envelope([0.75, -0.4], estop_engaged=False, roll_deg=1.0, pitch_deg=0.0)
    assert active["twist"]["linear"]["x"] == 0.75
    locked = format_ros2_twist_envelope([0.75, -0.4], estop_engaged=True, roll_deg=42.0, pitch_deg=0.0)
    assert locked["twist"]["linear"]["x"] == 0.0
    assert locked["twist"]["angular"]["z"] == 0.0


def test_runtime_manual_estop_override(tmp_path, monkeypatch):
    monkeypatch.setattr("core.runtime.LEDGER_PATH", tmp_path / "ledger.json")
    monkeypatch.setattr("core.runtime.ask_local_ollama", lambda p, m: "Ready")
    rt = AurenRuntime(enable_voice=False, enable_vision=False, use_live_sensors=False)
    rt.set_manual_estop(True)
    res = rt.process_cycle({"text": "Drive forward", "speak": False, "control_error": [0.8, 0.8], "control_error_dot": [0.0, 0.0]})
    assert res["estop_engaged"] is True
    assert all(v == 0.0 for v in res["actuator_command"])
    rt.set_manual_estop(False)
    res2 = rt.process_cycle({"text": "Drive forward", "speak": False, "control_error": [0.8, 0.8], "control_error_dot": [0.0, 0.0]})
    assert res2["estop_engaged"] is False
