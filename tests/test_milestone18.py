from core.event_bus import EventBus
from core.bug_shield import BugShieldGatekeeper
from core.code_suite import CodeWithAurenSuite

def test_m18_three_pillar_verification_sweep(tmp_path):
    bus = EventBus()
    bs = BugShieldGatekeeper(bus=bus)
    suite = CodeWithAurenSuite(bus=bus, bug_shield=bs, db_path=str(tmp_path / "cs18.db"))
    try:
        before = {g["slug"]: g["progress"] for g in suite.get_snapshot()["goals"]}
        after_snap = suite.run_pillar_verification_sweep()
        after = {g["slug"]: g["progress"] for g in after_snap["goals"]}

        assert after["craft"] > before["craft"]
        assert after["harmony"] > before["harmony"]
        assert after["service"] > before["service"]
        assert len(after_snap["evidence"]) == 3
    finally:
        suite.close()
