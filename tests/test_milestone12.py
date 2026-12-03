from core.event_bus import EventBus
from core.ncc_bridge import NCCEngineBridge
from core.bug_shield import BugShieldGatekeeper
from core.code_suite import CodeWithAurenSuite

def test_m12_code_suite_multi_model_and_goals(tmp_path):
    bus = EventBus()
    ncc = NCCEngineBridge(bus=bus, binary_path="/nonexistent/ncc_bin")
    bs = BugShieldGatekeeper(bus=bus)
    suite = CodeWithAurenSuite(bus=bus, ncc=ncc, bug_shield=bs, db_path=str(tmp_path / "cs.db"))

    try:
        # 1. Switch models and execute prompt with local fallback
        r1 = suite.run_terminal_command("Summarize system alignment", mode="ask", model="ncc-cpp11-local")
        assert r1["status"] == "ok"
        assert r1["model"] == "ncc-cpp11-local"
        assert "NCC Local" in r1["output"]

        # 2. Execute bounded Python snippet
        r2 = suite.run_terminal_command("print(6 * 7)", mode="python")
        assert r2["status"] == "ok"
        assert "42" in r2["output"]

        # 3. Verify persistent goal progress advanced and history saved
        snap = suite.get_snapshot()
        assert len(snap["history"]) == 2
        service_goal = next(g for g in snap["goals"] if g["slug"] == "service")
        assert service_goal["progress"] > 0.80
    finally:
        suite.close()
