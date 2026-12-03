from core.event_bus import EventBus
from core.inner_monologue import InnerMonologueEngine
from core.milestone4_engine import Milestone4Coordinator
from core.android_mesh import AndroidMeshBridge
from core.thermal_guard import ThermalPowerGuard
from core.milestone7_engine import Milestone7Engine
from core.ncc_bridge import NCCEngineBridge
from core.bug_shield import BugShieldGatekeeper
from core.voice_history import PersistentVoiceHistory
from core.milestone11_nexus import Milestone11OmniNexus

def test_m11_nexus_gestures_briefing_and_checkup(tmp_path):
    bus = EventBus()
    im = InnerMonologueEngine(bus=bus, interval_sec=60.0)
    m4 = Milestone4Coordinator(bus=bus, inner_monologue=im, db_path=str(tmp_path / "m4.db"))
    mesh = AndroidMeshBridge(bus=bus, token="m11-token")
    tg = ThermalPowerGuard(bus=bus, inner_monologue=im)
    m7 = Milestone7Engine(bus=bus, inner_monologue=im, mesh=mesh, m4=m4, thermal_guard=tg)
    ncc = NCCEngineBridge(bus=bus, binary_path="/nonexistent/ncc_bin")
    bs = BugShieldGatekeeper(bus=bus)
    vh = PersistentVoiceHistory(bus=bus, db_path=str(tmp_path / "vh.db"))

    nexus = Milestone11OmniNexus(
        bus=bus,
        inner_monologue=im,
        m4=m4,
        mesh=mesh,
        thermal_guard=tg,
        m7=m7,
        ncc=ncc,
        bug_shield=bs,
        voice_history=vh,
    )
    try:
        blocked = nexus.handle_touch_gesture("slide_up", 0.8)
        assert blocked["status"] == "BLOCKED_SAFETY"

        bus.publish("robotics.telemetry", "uart", {"estop": False, "tilt_safe": True})
        fwd = nexus.handle_touch_gesture("slide_up", 0.75)
        assert fwd["status"] == "EXECUTED" and fwd["velocity"] == 0.75

        left = nexus.handle_touch_gesture("tap_once")
        assert left["command"] == "TURN_LEFT" and left["turn_deg"] == -15.0

        right = nexus.handle_touch_gesture("tap_twice")
        assert right["command"] == "TURN_RIGHT" and right["turn_deg"] == 15.0

        rel = nexus.handle_touch_gesture("release")
        assert rel["status"] == "STOPPED" and rel["velocity"] == 0.0

        estop = nexus.handle_touch_gesture("estop")
        assert estop["status"] == "ESTOP_ENGAGED"
        assert m4.robotics.mode == "INHIBITED"

        brief = nexus.generate_daily_briefing()
        assert "Daily Briefing:" in brief["briefing"]

        cycle = nexus.run_executive_cycle("Verify M11 closed-loop synergy")
        assert cycle["nexus"]["cycles_completed"] == 1
        assert 0.0 <= cycle["nexus"]["synergy_score"] <= 1.0
    finally:
        m4.close()
        vh.close()
