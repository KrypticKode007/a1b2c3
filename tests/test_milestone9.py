from core.event_bus import EventBus
from core.inner_monologue import InnerMonologueEngine
from core.bug_shield import BugShieldGatekeeper

def test_m9_cognitive_load_and_urgency_progress():
    bus = EventBus()
    im = InnerMonologueEngine(bus=bus, interval_sec=60.0)
    base_load = im.state.cognitive_load
    base_urg = im.state.urgency

    bus.publish("dialogue.user_voice", "hud_voice", {"text": "Status report"})
    bus.publish("ncc.telemetry", "cpp11_ncc_engine", {"brainstem_arousal": 1.0})

    assert im.state.cognitive_load > base_load
    assert im.state.urgency > base_urg

def test_m9_bug_shield_blocks_syntax_and_secret_bugs():
    shield = BugShieldGatekeeper()
    bad_syntax = shield.inspect_source_text("broken.py", "def oops(:\n    pass\n")
    assert any(i["rule"] == "SYNTAX_ERROR" for i in bad_syntax)

    bad_secret = shield.inspect_source_text("leak.py", f'API_KEY = "sk-{"a" * 24}"\n')
    assert any(i["rule"] == "SECRET_LEAK" for i in bad_secret)

    bad_except = shield.inspect_source_text("bare.py", "try:\n    x = 1\nexcept:\n    pass\n")
    assert any(i["rule"] == "BARE_EXCEPT" for i in bad_except)
