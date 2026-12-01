import urllib.request, json, threading
from core.v13_odometry import build_odometry_packet, parse_odometry_packet, ClosedLoopOdometryEngine
from core.parasitic_slam import ParasiticSpatialMirror
from core.runtime import AurenRuntime
from core.overlay_bridge import create_server


def test_cobs_0xAB_odometry_roundtrip():
    pkt = build_odometry_packet(estop=False, linear_x=0.32, angular_z=-0.15, uptime_s=42)
    parsed = parse_odometry_packet(pkt)
    assert parsed is not None
    assert parsed["estop_hardware"] is False
    assert abs(parsed["measured_linear_x"] - 0.32) < 1e-4
    assert abs(parsed["measured_angular_z"] - (-0.15)) < 1e-4
    assert parsed["esp32_uptime_s"] == 42


def test_closed_loop_slam_pose_update_and_http_route():
    rt = AurenRuntime(use_live_sensors=False)
    srv = create_server(rt, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        pkt = build_odometry_packet(estop=False, linear_x=0.50, angular_z=0.0, uptime_s=10)
        req = urllib.request.Request(f"http://127.0.0.1:{port}/v13/odometry", data=pkt, method="POST")
        with urllib.request.urlopen(req, timeout=5) as r:
            res = json.loads(r.read().decode())
            assert res["telemetry"]["esp32_uptime_s"] == 10

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/v11", timeout=5) as r:
            d11 = json.loads(r.read().decode())
            assert d11["odometry_source"] == "CLOSED_LOOP_ENCODER"
            assert d11["encoder_packets"] >= 1
    finally:
        srv.shutdown()


def test_udp_8889_closed_loop_listener():
    import time, socket
    from core.v13_odometry import ClosedLoopOdometryEngine, build_odometry_packet
    from core.parasitic_slam import ParasiticSpatialMirror

    slam = ParasiticSpatialMirror()
    slam.place_cells = {}
    slam.save_map = lambda: None

    # Bind ephemeral UDP port to avoid colliding with live background daemon
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    probe.bind(("127.0.0.1", 0))
    test_port = probe.getsockname()[1]
    probe.close()

    eng = ClosedLoopOdometryEngine()
    eng.start_udp_listener(slam, port=test_port)
    time.sleep(0.1)

    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    tx.sendto(build_odometry_packet(False, 0.4, 0.2, uptime_s=7), ("127.0.0.1", test_port))
    tx.close()

    time.sleep(0.15)
    eng._running = False
    assert eng.packets_received >= 1
    assert eng.mode_label() == "CLOSED_LOOP_ENCODER"
