from core.event_bus import EventBus
from core.inner_monologue import InnerMonologueEngine
from core.milestone4_engine import Milestone4Coordinator

def test_m4_sensory_robotics_and_persistence(tmp_path):
    db_file = str(tmp_path / "m4.db")
    bus = EventBus()
    im = InnerMonologueEngine(bus=bus, interval_sec=60.0)
    m4 = Milestone4Coordinator(bus=bus, inner_monologue=im, db_path=db_file)
    try:
        bus.publish("third_eye.observation", "camera", {"faces": 1, "pixel_change": 0.12})
        bus.publish("vad.speech", "mic", {"speech_detected": True})
        assert m4.robotics.mode == "INHIBITED"
        bus.publish("robotics.telemetry", "uart", {"estop": False, "tilt_safe": True, "x": 1.5, "battery_pct": 91.0})
        assert m4.robotics.mode == "ACTIVE_READY"
        im.step_once()
        im.step_once()
        res = m4.consolidate_dreams(min_entries=2)
        assert res["status"] == "consolidated"
    finally:
        m4.close()
