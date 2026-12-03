import urllib.request, json, threading
from core.runtime import AurenRuntime
from core.overlay_bridge import create_server


def test_voice_intent_routing_and_estop(monkeypatch, tmp_path, server_runner):
    class FakeSpinalLink:
        def send_cobs(self, packet):
            pass

        def trigger_estop(self):
            pass

    monkeypatch.setattr(
        "core.voice_intent_router.DreamConsolidator.run_sleep_cycle",
        lambda self: {"cycle": 1},
    )
    monkeypatch.setattr("core.episodic_logger.DB_PATH", tmp_path / "holonomic_ledger.db")
    monkeypatch.setenv("AUREN_ENABLE_VOICE_INTENTS", "1")
    monkeypatch.setattr("core.overlay_bridge.DualSpinalLink", FakeSpinalLink)
    monkeypatch.setattr(
        "core.overlay_bridge._PATROL_TRACKER.step_patrol",
        lambda slam: {"waypoint_idx": 0, "twist": {"linear_x": 0.1, "angular_z": 0.0}},
    )
    monkeypatch.setattr(
        "core.overlay_bridge._SLAM_WATCHDOG.step_dead_reckoning",
        lambda *args: "place_test",
    )
    monkeypatch.setattr("core.overlay_bridge._SLAM_WATCHDOG.save_map", lambda: None)
    monkeypatch.setattr("core.runtime.read_device_tilt", lambda: {
        "roll_deg": 0.0,
        "pitch_deg": 0.0,
        "sensor_live": 1.0,
    })
    monkeypatch.setattr("core.runtime.send_uart_frame", lambda packet, port=None: True)
    rt = AurenRuntime(use_live_sensors=True)
    srv = create_server(rt, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    server_runner.start(srv)

    def post_tick(msg: str) -> dict:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/tick",
            data=json.dumps({"text": msg}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read().decode())

    try:
        r_patrol = post_tick("Auren, start patrol now")
        assert r_patrol["selected_action"] == "PATROL"
        assert r_patrol["episodic_memory"]["logged"] is True

        r_stop = post_tick("Emergency stop immediately")
        assert r_stop["selected_action"] == "ESTOP"
        assert r_stop["estop_engaged"] is True

        r_blocked = post_tick("Explore the hallway")
        assert r_blocked["selected_action"] == "BLOCKED_ESTOP"

        r_clear = post_tick("Clear stop")
        assert r_clear["selected_action"] == "CLEAR_ESTOP"
        assert r_clear["estop_engaged"] is False

        r_dream = post_tick("Dream now")
        assert r_dream["selected_action"] == "DREAM"
    finally:
        server_runner.stop(srv)


def test_hud_2d_slam_map_canvas_and_v11_telemetry(server_runner):
    rt = AurenRuntime(use_live_sensors=False)
    srv = create_server(rt, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    server_runner.start(srv)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as r:
            html = r.read().decode("utf-8")
            assert 'id="slamMap"' in html
            assert "drawSlamMap" in html

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/v11", timeout=5) as r:
            d11 = json.loads(r.read().decode("utf-8"))
            assert "place_cells" in d11
            assert "waypoints" in d11
            assert "pose" in d11
    finally:
        server_runner.stop(srv)
