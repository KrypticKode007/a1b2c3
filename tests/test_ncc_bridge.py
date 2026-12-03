from core.event_bus import EventBus
from core.ncc_bridge import NCCEngineBridge

def test_ncc_bridge_native_and_fallback():
    bus = EventBus()
    events = []
    bus.subscribe("ncc.telemetry", lambda evt: events.append(evt.payload))

    bridge = NCCEngineBridge(bus=bus)
    res = bridge.query_stimulus("Verify brainstem arousal and claustrum sync")

    assert res["powered"] is True
    assert 0.0 <= float(res["brainstem_arousal"]) <= 1.0
    assert 0.0 <= float(res["claustrum_sync"]) <= 1.0
    assert int(res["thalamic_gated_count"]) >= 0
    assert "hardware_vitals" in res
    assert len(events) == 1

    # Also test graceful fallback if binary path does not exist
    fb_bridge = NCCEngineBridge(bus=bus, binary_path="/nonexistent/auren_ncc_engine")
    fb_res = fb_bridge.query_stimulus("Fallback test")
    assert fb_res["engine_mode"] == "PYTHON_FALLBACK"
    assert fb_res["powered"] is True
