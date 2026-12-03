import struct
from core.motor_babbler import MotorBabbler, build_v8_watchdog_packet
from core.dream_consolidator import DreamConsolidator
from core.metabolic_governor import MetabolicGovernor
from core.parasitic_slam import ParasiticSpatialMirror


def _esp32_cobs_decode(enc: bytes) -> bytes:
    """Exact Python mirror of firmware/auren_uart_receiver.ino decodeAndApply()."""
    if enc.endswith(b"\x00"):
        enc = enc[:-1]
    dec = bytearray()
    i = 0
    while i < len(enc):
        code = enc[i]
        i += 1
        if code == 0:
            break
        for _ in range(1, code):
            if i < len(enc):
                dec.append(enc[i])
                i += 1
        if code < 0xFF and i < len(enc):
            dec.append(0)
    return bytes(dec)


def test_cobs_esp32_packet_roundtrip():
    pkt = build_v8_watchdog_packet(estop=False, linear_x=0.25, angular_z=-0.5)
    assert pkt.endswith(b"\x00")
    raw = _esp32_cobs_decode(pkt)
    magic, flags, lin, ang = struct.unpack("<BBff", raw[:10])
    assert magic == 0xAA
    assert flags == 0x00
    assert abs(lin - 0.25) < 1e-5
    assert abs(ang - (-0.5)) < 1e-5


def test_motor_babbler_tilt_estop():
    sent = []
    # Tilt > 25 deg (az=5.0, ax=8.5 -> ~59.5 deg) must immediately trigger E-Stop
    babbler = MotorBabbler(sent.append, lambda: {"ax": 8.5, "ay": 0.0, "az": 5.0, "gz": 0.0})
    res = babbler.run_babble_sequence()
    assert res["status"] == "estop_tilt"
    assert len(sent) >= 1


def test_metabolic_ast_sandbox_blocks_danger():
    gov = MetabolicGovernor()
    bad = gov.gate_and_verify_patch("import os\nos.system('rm -rf /')")
    assert bad["approved"] is False


def test_parasitic_slam_and_mirror():
    psm = ParasiticSpatialMirror()
    cell = psm.step_dead_reckoning(0.5, 0.0, 1.0, b"frame_1")
    assert cell.startswith("place_")
    vec = psm.mirror_project_64d("move forward now")
    assert len(vec) == 64


def test_dream_consolidator_cycle():
    res = DreamConsolidator().run_sleep_cycle()
    assert res["status"] == "consolidated"


def test_overlay_bridge_v9_routes(server_runner):
    import urllib.request, json, threading
    from core.runtime import AurenRuntime
    from core.overlay_bridge import create_server

    rt = AurenRuntime(use_live_sensors=False)
    srv = create_server(rt, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    server_runner.start(srv)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/v9", timeout=3) as r:
            data = json.loads(r.read().decode())
            assert "policy" in data and "place_cell" in data
        req = urllib.request.Request(f"http://127.0.0.1:{port}/v9/dream", method="POST")
        with urllib.request.urlopen(req, timeout=5) as r:
            dream = json.loads(r.read().decode())
            assert dream["status"] == "consolidated"
    finally:
        server_runner.stop(srv)


def test_tick_logs_and_dreams_episode(tmp_path, monkeypatch, server_runner):
    import urllib.request, json, threading
    from pathlib import Path
    from core.runtime import AurenRuntime
    from core.overlay_bridge import create_server

    rt = AurenRuntime(use_live_sensors=False)
    srv = create_server(rt, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    server_runner.start(srv)
    try:
        body = json.dumps({"text": "Calibrate forward drive", "utility_score": 0.9}).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{port}/tick", data=body, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=15) as r:
            tick_res = json.loads(r.read().decode())
            assert tick_res["episodic_memory"]["logged"] is True

        dreq = urllib.request.Request(f"http://127.0.0.1:{port}/v9/dream", method="POST")
        with urllib.request.urlopen(dreq, timeout=5) as r:
            dream_res = json.loads(r.read().decode())
            assert dream_res["status"] == "consolidated"
            assert dream_res["episodes"] >= 1
            assert (tmp_path / ".auren" / "Modelfile.dream").exists()
    finally:
        server_runner.stop(srv)


def test_dual_spinal_link_udp_broadcast(monkeypatch):
    import socket
    from core.v9_hardware_bridge import DualSpinalLink
    from core.motor_babbler import build_v8_watchdog_packet

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    sock.settimeout(1.0)
    port = sock.getsockname()[1]

    monkeypatch.setattr("core.v9_hardware_bridge.UDP_HOST", "127.0.0.1")
    monkeypatch.setattr("core.v9_hardware_bridge.UDP_PORT", port)

    link = DualSpinalLink()
    pkt = build_v8_watchdog_packet(False, 0.3, 0.1)
    link.send_cobs(pkt)
    received, _ = sock.recvfrom(64)
    sock.close()
    assert received == pkt


def test_optical_looming_estop_reflex():
    from core.parasitic_slam import ParasiticSpatialMirror
    psm = ParasiticSpatialMirror(looming_threshold=0.40)
    r1 = psm.detect_optical_looming(bytes([16] * 512))
    assert r1["looming_estop"] is False
    r2 = psm.detect_optical_looming(bytes([240] * 512))
    assert r2["looming_estop"] is True
    assert r2["delta_score"] >= 0.40


def test_v10_swarm_sync_and_curiosity():
    from core.parasitic_slam import ParasiticSpatialMirror
    from core.v10_swarm_curiosity import SwarmCuriosityEngine

    slam_a = ParasiticSpatialMirror()
    slam_b = ParasiticSpatialMirror()
    slam_a.place_cells = {}
    slam_b.place_cells = {}
    slam_b.save_map = lambda: None
    node_a = SwarmCuriosityEngine(node_id="node_alpha")
    node_b = SwarmCuriosityEngine(node_id="node_beta")

    slam_a.step_dead_reckoning(1.5, 0.0, 1.0, b"hallway_landmark")
    beacon = node_a.build_beacon(slam_a, "HOMEOSTATIC_OPTIMAL")
    sync_res = node_b.ingest_peer_beacon(beacon, slam_b)
    assert sync_res["peer_id"] == "node_alpha"
    assert sync_res["merged"] >= 1

    frontier = node_b.plan_curiosity_frontier(slam_b)
    assert "target_cell" in frontier and frontier["novelty_score"] > 0.0


def test_v10_explore_endpoint_and_estop_guard(server_runner, monkeypatch):
    import urllib.request, urllib.error, json, threading
    from core.runtime import AurenRuntime
    from core.overlay_bridge import create_server

    class FakeSpinalLink:
        def send_cobs(self, packet):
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
        req = urllib.request.Request(f"http://127.0.0.1:{port}/v10/explore", method="POST")
        with urllib.request.urlopen(req, timeout=5) as r:
            res = json.loads(r.read().decode())
            assert res["status"] == "explored"
            assert res["active_cell"].startswith("place_")

        rt.set_manual_estop(True)
        try:
            urllib.request.urlopen(req, timeout=5)
            assert False, "Expected HTTP 409 when E-Stop is engaged"
        except urllib.error.HTTPError as err:
            assert err.code == 409
    finally:
        server_runner.stop(srv)
