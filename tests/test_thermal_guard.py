from core.event_bus import EventBus
from core.inner_monologue import InnerMonologueEngine
from core.thermal_guard import ThermalPowerGuard

def test_thermal_guard_throttles_on_heat_or_low_battery():
    bus = EventBus()
    im = InnerMonologueEngine(bus=bus, interval_sec=20.0)
    tg = ThermalPowerGuard(bus=bus, inner_monologue=im, load_warn_threshold=4.0, battery_floor_pct=15.0)

    s1 = tg.evaluate_once({"load_1m": 1.2, "thermal_level": 0, "battery_pct": 85.0, "on_ac_power": True})
    assert s1["throttled"] is False
    assert im.interval_sec == 20.0

    s2 = tg.evaluate_once({"load_1m": 5.5, "thermal_level": 1, "battery_pct": 85.0, "on_ac_power": True})
    assert s2["throttled"] is True
    assert s2["thermal_status"] == "ELEVATED_THROTTLE"
    assert im.interval_sec == 60.0

    s3 = tg.evaluate_once({"load_1m": 6.0, "thermal_level": 2, "battery_pct": 12.0, "on_ac_power": False})
    assert s3["thermal_status"] == "CRITICAL_THROTTLE"
    assert im.step_once() is None
