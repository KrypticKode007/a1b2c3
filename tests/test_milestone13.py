from core.event_bus import EventBus
from core.ncc_bridge import NCCEngineBridge
from core.bug_shield import BugShieldGatekeeper
from core.code_suite import CodeWithAurenSuite

class DummyMemory:
    def recall(self, query: str, top_k: int = 5):
        return [
            {"content": "Auren runs local-first on macOS."},
            {"content": "Safety gates fail closed when E-Stop is active."},
        ]

def test_m13_thalamic_gates_recalled_memories_and_claustrum_sync():
    bus = EventBus()
    bs = BugShieldGatekeeper(bus=bus)
    mem = DummyMemory()
    ncc = NCCEngineBridge(bus=bus, binary_path="/nonexistent/ncc", memory=mem, bug_shield=bs)

    bus.publish("dialogue.user_voice", "hud", {"text": "Check memory sync"})
    bus.publish("mesh.heartbeat", "android", {"node_id": "pixel-1"})

    res = ncc.query_stimulus("Verify thalamic gates and memory recall")
    assert res["recalled_memories"] == 2
    assert res["thalamic_gated_count"] >= 3
    assert "semantic_memory(2)" in res["gated_channels"]
    assert 0.50 <= res["claustrum_sync"] <= 1.0

def test_m13_unified_diff_patch_from_terminal(tmp_path):
    bus = EventBus()
    bs = BugShieldGatekeeper(bus=bus)
    suite = CodeWithAurenSuite(bus=bus, bug_shield=bs, db_path=str(tmp_path / "cs13.db"))
    try:
        res = suite.run_terminal_command("formulas.py :: Add docstring note for Milestone 13", mode="diff", model="ncc-cpp11-local")
        assert res["status"] == "ok"
        assert "--- a/formulas.py" in res["output"]
        assert "+++ b/formulas.py" in res["output"]
        assert "[Auren Patch Proposal]: Add docstring note for Milestone 13" in res["output"]
    finally:
        suite.close()
