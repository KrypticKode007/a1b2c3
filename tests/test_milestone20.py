import os
from core.event_bus import EventBus
from core.milestone16_spatial_graph import Milestone16SpatialGraphEngine
from core.workflow_tasks import TaskWorkflowEngine
from core.code_suite import CodeWithAurenSuite
from core.bug_shield import BugShieldGatekeeper
from core.autonomous_coder import AutonomousCoderComposureEngine
from core.milestone20_nexus_ops import Milestone20NexusOpsEngine

def test_m20_unified_explorer_scheduler_backup_and_vision(tmp_path, monkeypatch):
    monkeypatch.setenv("AUREN_HEADLESS_VISION", "1")
    bus = EventBus()
    bs = BugShieldGatekeeper(bus=bus)
    m16 = Milestone16SpatialGraphEngine(bus=bus, bug_shield=bs, db_path=str(tmp_path / "kg.db"))
    wf = TaskWorkflowEngine(bus=bus, bug_shield=bs, db_path=str(tmp_path / "wf.db"))
    cs = CodeWithAurenSuite(bus=bus, bug_shield=bs, db_path=str(tmp_path / "cs.db"))
    m19 = AutonomousCoderComposureEngine(bus=bus, workflows=wf, code_suite=cs)

    m20 = Milestone20NexusOpsEngine(
        bus=bus, m16=m16, m19=m19, workflows=wf, auren_dir=str(tmp_path)
    )
    try:
        # 1. Unified Knowledge Graph ingest & search
        ing = m20.ingest_quick_note("Milestone 20 Architecture", "Unified knowledge graph and vision bridge")
        assert ing["status"] == "INGESTED"
        srch = m20.search_unified_knowledge("vision")
        assert srch["total_hits"] >= 1

        # 2. Power-aware scheduler tick
        tick = m20.run_scheduled_tick()
        assert tick["executed"] is True
        assert m20.scheduler_runs == 1

        # 3. Database Time-Machine snapshot
        snap = m20.create_database_snapshot()
        assert snap["status"] == "BACKUP_CREATED"
        assert snap["db_count"] >= 3

        # 4. Local Vision Bridge capture
        vis = m20.capture_local_vision_snapshot(mode="screen")
        assert vis["status"] == "CAPTURED"
        assert vis["captures"] == 1
    finally:
        m20.stop()
        cs.close()
