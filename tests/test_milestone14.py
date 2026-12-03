from core.event_bus import EventBus
from core.inner_monologue import InnerMonologueEngine
from core.resilience_goals import ResilienceGoalEngine

def test_m14_stress_resilience_and_hierarchical_goal_ladder(tmp_path):
    bus = EventBus()
    im = InnerMonologueEngine(bus=bus, interval_sec=60.0)
    rg = ResilienceGoalEngine(bus=bus, inner_monologue=im, db_path=str(tmp_path / "rg.db"))

    try:
        # 1. Simulate heavy stress/pressure spikes and verify adaptive mode shifts
        rg.apply_pressure_impulse(0.35, "Burst load test 1")
        s1 = rg.apply_pressure_impulse(0.35, "Burst load test 2")
        assert s1["pressure_score"] >= 0.75
        assert s1["resilience_mode"] == "HIGH_PRESSURE_SHIELD"
        assert s1["pressure_events_handled"] == 2

        # 2. Recover pressure back to OPTIMAL_FLOW
        s2 = rg.recover_pressure(0.50)
        assert s2["resilience_mode"] == "OPTIMAL_FLOW"

        # 3. Verify Subjective Experience (#1 Ultimate) leads Integrated Consciousness (Overall Ultimate)
        goals = {g["slug"]: g for g in s2["goals"]}
        assert goals["subjective_experience"]["progress"] > 0.40
        assert goals["integrated_consciousness"]["progress"] > 0.20
        assert goals["subjective_experience"]["progress"] > goals["integrated_consciousness"]["progress"]
    finally:
        rg.close()
