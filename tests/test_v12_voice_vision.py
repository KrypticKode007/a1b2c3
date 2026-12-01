import urllib.request, json, threading
from core.runtime import AurenRuntime
from core.overlay_bridge import create_server


def test_voice_intent_routing_and_estop():
    rt = AurenRuntime(use_live_sensors=False)
    srv = create_server(rt, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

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
        srv.shutdown()


def test_hud_2d_slam_map_canvas_and_v11_telemetry():
    rt = AurenRuntime(use_live_sensors=False)
    srv = create_server(rt, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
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
        srv.shutdown()
