from core.event_bus import EventBus
from core.inner_monologue import InnerMonologueEngine
from core.milestone4_engine import Milestone4Coordinator
from core.android_mesh import AndroidMeshBridge
from core.thermal_guard import ThermalPowerGuard
from core.milestone7_engine import Milestone7Engine

def test_m7_council_android_push_and_fail_closed_missions(tmp_path):
    bus = EventBus()
    im = InnerMonologueEngine(bus=bus, interval_sec=60.0)
    mesh = AndroidMeshBridge(bus=bus, token="m7-token")
    m4 = Milestone4Coordinator(bus=bus, inner_monologue=im, db_path=str(tmp_path / "m4.db"))
    tg = ThermalPowerGuard(bus=bus, inner_monologue=im)
    m7 = Milestone7Engine(bus=bus, inner_monologue=im, mesh=mesh, m4=m4, thermal_guard=tg)

    try:
        entry = im.step_once()
        assert entry is not None
        snap = m7.get_snapshot()
        assert snap["latest_council"] is not None
        assert len(snap["matrix"]) == 8

        m7.queue_android_push("Test Alert", "Battery optimal", node_id="pixel-1", speak=True)
        pulled = m7.pull_android_pushes("pixel-1")
        assert len(pulled) == 1
        assert pulled[0]["title"] == "Test Alert"
        assert m7.pull_android_pushes("pixel-1") == []

        m7.schedule_mission("Patrol Alpha", "scan_perimeter")
        blocked = m7.run_next_mission()
        assert blocked["status"] == "BLOCKED_SAFETY"

        bus.publish("robotics.telemetry", "uart", {"estop": False, "tilt_safe": True})
        completed = m7.run_next_mission()
        assert completed["status"] == "COMPLETED"
    finally:
        m4.close()
