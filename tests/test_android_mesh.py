from core.event_bus import EventBus
from core.android_mesh import AndroidMeshBridge

def test_android_mesh_token_and_heartbeat():
    bus = EventBus()
    mesh = AndroidMeshBridge(bus=bus, token="secret-mesh-token", stale_after_sec=30.0)

    assert mesh.verify_token("wrong") is False
    assert mesh.verify_token("secret-mesh-token") is True

    node = mesh.register_heartbeat("pixel-9", device_name="Pixel 9 Pro", battery_pct=84.0, ip_addr="192.168.1.42")
    assert node["node_id"] == "pixel-9"

    snap = mesh.get_snapshot()
    assert snap["online_count"] == 1
    assert snap["nodes"][0]["battery_pct"] == 84.0

def test_android_mesh_client_battery_fallback():
    from scripts.android_mesh_client import read_termux_battery
    pct = read_termux_battery()
    assert 0.0 <= pct <= 100.0
