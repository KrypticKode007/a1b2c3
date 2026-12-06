from core.event_bus import EventBus
from core.inner_monologue import InnerMonologueEngine
from core.milestone7_engine import Milestone7Engine
from core.workflow_tasks import TaskWorkflowEngine
from core.code_suite import CodeWithAurenSuite
from core.bug_shield import BugShieldGatekeeper
from core.autonomous_coder import AutonomousCoderComposureEngine

def test_m19_autonomous_task_execution_and_composure_recovery(tmp_path):
    bus = EventBus()
    im = InnerMonologueEngine(bus=bus, interval_sec=60.0)
    m7 = Milestone7Engine(bus=bus, inner_monologue=im)
    bs = BugShieldGatekeeper(bus=bus)
    wf = TaskWorkflowEngine(bus=bus, bug_shield=bs, db_path=str(tmp_path / "wf.db"))
    cs = CodeWithAurenSuite(bus=bus, bug_shield=bs, db_path=str(tmp_path / "cs.db"))
    m19 = AutonomousCoderComposureEngine(
        bus=bus, inner_monologue=im, m7=m7, workflows=wf, code_suite=cs
    )

    try:
        box = m19._get_m7_container()
        if isinstance(box, dict):
            box["confidence"] = 0.02
            box["serenity"] = 0.0
        elif box is not None:
            box.confidence = 0.02
            box.serenity = 0.0
        im.state.confidence = 0.05
        im.state.urgency = 1.0

        snap = m19.execute_next_autonomous_task()
        assert snap["autonomous_runs"] == 1
        assert snap["confidence"] >= 0.80
        assert snap["serenity"] >= 0.85

        tasks = wf.get_snapshot()["tasks"]
        assert any(t["status"] == "DONE" for t in tasks)
    finally:
        cs.close()
