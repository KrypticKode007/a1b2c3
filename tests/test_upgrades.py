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
    monkeypatch.setattr("core.runtime.read_device_tilt", lambda: {"roll_deg": 48.0, "pitch_deg": 2.0})
    rt = AurenRuntime(enable_voice=False, enable_vision=False, use_live_sensors=True)
    res = rt.process_cycle({"text": "Move forward", "control_error": [1.0, 1.0], "control_error_dot": [0.0, 0.0]})
    assert res["estop_engaged"] is True
    assert res["actuator_command"] == [0.0, 0.0]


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
