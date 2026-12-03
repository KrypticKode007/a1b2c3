from core.event_bus import EventBus
from core.inner_monologue import InnerMonologueEngine

def test_affective_state_reacts_and_decays():
    bus = EventBus()
    engine = InnerMonologueEngine(bus=bus, interval_sec=60.0)
    base_urgency = engine.state.urgency

    bus.publish("system.error", "test", {"detail": "test error"})
    assert engine.state.urgency > base_urgency

    entry = engine.step_once()
    assert entry is not None
    assert "thought" in entry
    assert len(engine.get_snapshot()["recent_thoughts"]) == 1

def test_foreground_busy_yields_background_step():
    bus = EventBus()
    engine = InnerMonologueEngine(bus=bus, interval_sec=60.0)
    engine.set_foreground_busy(True)
    assert engine.step_once() is None

    engine.set_foreground_busy(False)
    assert engine.step_once() is not None

def test_llm_reflection_callback():
    bus = EventBus()
    engine = InnerMonologueEngine(
        bus=bus,
        llm_fn=lambda prompt: "Synthesizing workspace goals while idle.",
        context_fn=lambda: "Goal: ship Milestone 3",
        interval_sec=60.0,
    )
    entry = engine.step_once()
    assert entry is not None
    assert entry["thought"] == "Synthesizing workspace goals while idle."
