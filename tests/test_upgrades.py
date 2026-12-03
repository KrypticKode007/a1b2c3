import pathlib
from core.capability_forge import CapabilityForge
from core.runtime import AurenRuntime
from core.termux_sensor_bridge import read_device_tilt


def test_termux_sensor_bridge_safe_fallback(monkeypatch):
    monkeypatch.setattr("core.termux_sensor_bridge.shutil.which", lambda _: None)
    tilt = read_device_tilt()
    assert tilt == {"roll_deg": 0.0, "pitch_deg": 0.0, "sensor_live": 0.0}


def test_ollama_forge_mocked_generation(tmp_path: pathlib.Path, monkeypatch):
    forge = CapabilityForge(output_dir=tmp_path)
    monkeypatch.setattr(
        forge,
        "_query_ollama",
        lambda goal: "def run_tool(context: dict) -> dict:\n    return {'result': 42, 'goal': 'calc'}\n",
    )
    fn = forge.forge_and_load("compute answer", use_ollama=True)
    assert fn is not None
    assert fn({})["result"] == 42


def test_runtime_live_tilt_triggers_estop(tmp_path: pathlib.Path, monkeypatch):
    monkeypatch.setattr("core.runtime.LEDGER_PATH", tmp_path / "ledger.json")
    monkeypatch.setattr("core.runtime.ask_local_ollama", lambda p, m: "Mocked ok")
    monkeypatch.setattr("core.runtime.ask_local_ollama", lambda p, m: "Mocked ok")
    monkeypatch.setattr("core.runtime.read_device_tilt", lambda: {"roll_deg": 48.0, "pitch_deg": 2.0, "sensor_live": 1.0})
    rt = AurenRuntime(enable_voice=False, enable_vision=False, use_live_sensors=True)
    res = rt.process_cycle({"text": "Move forward", "control_error": [1.0, 1.0], "control_error_dot": [0.0, 0.0]})
    assert res["estop_engaged"] is True
    assert res["actuator_command"] == [0.0, 0.0]


def test_missing_live_tilt_inhibits_outputs_but_preserves_dialogue(tmp_path, monkeypatch):
    sent_packets = []
    sent_ros = []
    monkeypatch.setattr("core.runtime.LEDGER_PATH", tmp_path / "ledger.json")
    monkeypatch.setattr("core.runtime.ask_local_ollama", lambda prompt, memories: "Assistant remains available.")
    monkeypatch.setattr("core.runtime.read_device_tilt", lambda: {
        "roll_deg": 0.0,
        "pitch_deg": 0.0,
        "sensor_live": 0.0,
    })
    monkeypatch.setattr("core.runtime.send_uart_frame", lambda packet, port=None: sent_packets.append(packet) or True)
    monkeypatch.setattr("core.runtime.broadcast_ros2_udp", lambda envelope: sent_ros.append(envelope) or True)

    rt = AurenRuntime(enable_voice=False, enable_vision=False, use_live_sensors=True)
    result = rt.process_cycle({
        "text": "Status check",
        "speak": False,
        "roll_deg": 0.0,
        "pitch_deg": 0.0,
        "control_error": [1.0, 1.0],
        "control_error_dot": [0.0, 0.0],
    })

    assert result["sensor_fault"] is True
    assert result["physical_output_inhibited"] is True
    assert result["interlock_reason"] == "tilt_sensor_unavailable"
    assert result["actuator_command"] == [0.0, 0.0]
    assert "Assistant remains available." in result["reply"]
    assert "physical outputs inhibited" in result["reply"]
    assert sent_packets
    assert sent_ros[0]["estop_engaged"] is True


def test_mock_runtime_does_not_probe_or_send_hardware(tmp_path, monkeypatch):
    sent_packets = []
    sent_ros = []
    monkeypatch.setattr("core.runtime.LEDGER_PATH", tmp_path / "ledger.json")
    monkeypatch.setattr("core.runtime.ask_local_ollama", lambda prompt, memories: "Mock response.")
    monkeypatch.setattr(
        "core.runtime.find_serial_port",
        lambda: (_ for _ in ()).throw(AssertionError("Mock mode must not probe UART")),
    )
    monkeypatch.setattr("core.runtime.send_uart_frame", lambda *args, **kwargs: sent_packets.append(args) or True)
    monkeypatch.setattr("core.runtime.broadcast_ros2_udp", lambda envelope: sent_ros.append(envelope) or True)
    rt = AurenRuntime(enable_voice=False, enable_vision=False, use_live_sensors=False)

    result = rt.process_cycle({"text": "Status check", "speak": False})
    rt.set_manual_estop(True)

    assert result["physical_output_inhibited"] is True
    assert result["interlock_reason"] == "live_sensors_disabled"
    assert result["uart_transmitted"] is False
    assert result["ros2_broadcast"] is False
    assert sent_packets == []
    assert sent_ros == []


def test_voice_motor_intent_blocks_when_live_tilt_is_unavailable():
    from types import SimpleNamespace
    from core.voice_intent_router import route_embodiment_intent

    runtime = SimpleNamespace(
        manual_estop=False,
        use_live_sensors=True,
        hardware_safety_status=lambda: {
            "ready": False,
            "reason": "tilt_sensor_unavailable",
        },
    )
    result = route_embodiment_intent(
        "patrol",
        runtime,
        slam=None,
        swarm=None,
        tracker=None,
        spinal_link_cls=lambda: (_ for _ in ()).throw(AssertionError("Must not actuate")),
        tilt_fn=lambda: {"roll_deg": 0.0, "pitch_deg": 0.0, "sensor_live": 0.0},
    )

    assert result["intent"] == "HARDWARE_INTERLOCK"
    assert result["data"]["reason"] == "tilt_sensor_unavailable"


def test_overlay_bridge_endpoints(tmp_path, monkeypatch, server_runner):
    import json, threading, urllib.request
    from core.overlay_bridge import create_server

    monkeypatch.setattr("core.runtime.LEDGER_PATH", tmp_path / "ledger.json")
    monkeypatch.setattr("core.runtime.ask_local_ollama", lambda p, m: "Mocked ok")
    monkeypatch.setattr("core.runtime.ask_local_ollama", lambda p, m: "Mocked ok")
    rt = AurenRuntime(enable_voice=False, enable_vision=False, use_live_sensors=False)
    srv = create_server(rt, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    server_runner.start(srv)

    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/status", timeout=2) as r:
            assert json.loads(r.read().decode())["status"] == "online"

        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/tick",
            data=json.dumps({"text": "Overlay ping"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=2) as r:
            out = json.loads(r.read().decode())
            assert out["health_ok"] is True
    finally:
        server_runner.stop(srv)
