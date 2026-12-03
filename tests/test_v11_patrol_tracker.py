import urllib.request, urllib.error, json, threading
from core.parasitic_slam import ParasiticSpatialMirror
from core.v11_patrol_tracker import VisualPatrolTracker
from core.runtime import AurenRuntime
from core.overlay_bridge import create_server


def test_patrol_waypoint_progression():
    slam = ParasiticSpatialMirror()
    slam.pose = {"x": 0.0, "y": 0.0, "yaw": 0.0}
    tracker = VisualPatrolTracker(waypoints=[(0.5, 0.0), (0.5, 0.5)], arrival_radius_m=0.2)

    p1 = tracker.step_patrol(slam)
    assert p1["waypoint_idx"] == 0
    assert p1["twist"]["linear_x"] > 0.0

    # Simulate arrival at waypoint 0
    slam.pose = {"x": 0.48, "y": 0.0, "yaw": 0.0}
    p2 = tracker.step_patrol(slam)
    assert p2["waypoint_idx"] == 1


def test_visual_target_tracking_steering():
    tracker = VisualPatrolTracker()
    right_target = tracker.compute_visual_tracking(b"", target_hint_x=0.8)
    assert right_target["target_locked"] is True
    assert right_target["twist"]["angular_z"] < 0.0  # Turn right (negative yaw)

    left_target = tracker.compute_visual_tracking(b"", target_hint_x=-0.8)
    assert left_target["twist"]["angular_z"] > 0.0  # Turn left (positive yaw)


def test_v11_http_endpoints_and_estop(server_runner, monkeypatch):
    class FakeSpinalLink:
        def send_cobs(self, packet):
            pass

        def trigger_estop(self):
            pass

    monkeypatch.setattr("core.runtime.read_device_tilt", lambda: {
        "roll_deg": 0.0,
        "pitch_deg": 0.0,
        "sensor_live": 1.0,
    })
    monkeypatch.setattr("core.runtime.send_uart_frame", lambda packet, port=None: True)
    monkeypatch.setattr("core.overlay_bridge.DualSpinalLink", FakeSpinalLink)
    rt = AurenRuntime(use_live_sensors=True)
    srv = create_server(rt, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    server_runner.start(srv)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/v11", timeout=5) as r:
            info = json.loads(r.read().decode())
            assert "waypoints" in info

        req_p = urllib.request.Request(f"http://127.0.0.1:{port}/v11/patrol", data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req_p, timeout=5) as r:
            res_p = json.loads(r.read().decode())
            assert res_p["status"] == "ok"

        req_t = urllib.request.Request(f"http://127.0.0.1:{port}/v11/track", data=json.dumps({"target_hint_x": 0.3}).encode(), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req_t, timeout=5) as r:
            res_t = json.loads(r.read().decode())
            assert res_t["plan"]["target_locked"] is True

        rt.set_manual_estop(True)
        try:
            urllib.request.urlopen(req_p, timeout=5)
            assert False, "Expected HTTP 409 when E-Stop engaged"
        except urllib.error.HTTPError as err:
            assert err.code == 409
    finally:
        server_runner.stop(srv)


def test_v11_patrol_blocks_when_live_tilt_is_unavailable(server_runner, monkeypatch):
    import urllib.error

    monkeypatch.setattr("core.runtime.read_device_tilt", lambda: {
        "roll_deg": 0.0,
        "pitch_deg": 0.0,
        "sensor_live": 0.0,
    })
    rt = AurenRuntime(use_live_sensors=True)
    srv = create_server(rt, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    server_runner.start(srv)
    try:
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/v11/patrol",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(request, timeout=5)
            assert False, "Expected missing live sensor to block patrol"
        except urllib.error.HTTPError as error:
            assert error.code == 409
            body = json.loads(error.read().decode())
            assert body["status"] == "blocked_by_safety_interlock"
            assert body["reason"] == "tilt_sensor_unavailable"
    finally:
        server_runner.stop(srv)


def test_v11_autopilot_toggle_and_cycle(server_runner, monkeypatch):
    import time

    class FakeSpinalLink:
        def send_cobs(self, packet):
            pass

    monkeypatch.setattr("core.runtime.read_device_tilt", lambda: {
        "roll_deg": 0.0,
        "pitch_deg": 0.0,
        "sensor_live": 1.0,
    })
    monkeypatch.setattr("core.overlay_bridge.DualSpinalLink", FakeSpinalLink)
    rt = AurenRuntime(use_live_sensors=True)
    srv = create_server(rt, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    server_runner.start(srv)
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/v11/autopilot", data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=5) as r:
            res = json.loads(r.read().decode())
            assert res["autopilot_active"] is True

        time.sleep(0.35)
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/v11", timeout=5) as r:
            status = json.loads(r.read().decode())
            assert status["autopilot_cycles"] >= 1

        with urllib.request.urlopen(req, timeout=5) as r:
            stop_res = json.loads(r.read().decode())
            assert stop_res["autopilot_active"] is False
    finally:
        server_runner.stop(srv)
