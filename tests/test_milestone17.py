from core.event_bus import EventBus
from core.bug_shield import BugShieldGatekeeper
from core.workflow_tasks import TaskWorkflowEngine

def test_m17_task_board_and_custom_workflow_execution(tmp_path):
    bus = EventBus()
    bs = BugShieldGatekeeper(bus=bus)
    eng = TaskWorkflowEngine(bus=bus, bug_shield=bs, db_path=str(tmp_path / "wf.db"))

    s1 = eng.add_task("Ship Milestone 17 workflows", priority="HIGH")
    added = next(t for t in s1["tasks"] if t["title"] == "Ship Milestone 17 workflows")
    assert added["status"] == "TODO"

    s2 = eng.advance_task_status(added["task_id"])
    toggled = next(t for t in s2["tasks"] if t["task_id"] == added["task_id"])
    assert toggled["status"] == "IN_PROGRESS"

    s3 = eng.advance_task_status(added["task_id"])
    done_t = next(t for t in s3["tasks"] if t["task_id"] == added["task_id"])
    assert done_t["status"] == "DONE"

    s4 = eng.create_workflow("Custom Audit & Scan", ["scan_hardware", "bug_shield_audit"])
    custom = next(w for w in s4["workflows"] if w["name"] == "Custom Audit & Scan")
    run_res = eng.run_workflow(custom["wf_id"])
    assert run_res["status"] == "COMPLETED"
    assert len(run_res["steps"]) == 2
    assert "SHIELD_GREEN" in run_res["steps"][1]["detail"]
