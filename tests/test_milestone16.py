from core.event_bus import EventBus
from core.milestone4_engine import Milestone4Coordinator
from core.bug_shield import BugShieldGatekeeper
from core.milestone16_spatial_graph import Milestone16SpatialGraphEngine

def test_m16_spatial_twin_pipeline_and_knowledge_graph(tmp_path):
    bus = EventBus()
    m4 = Milestone4Coordinator(bus=bus, db_path=str(tmp_path / "m4.db"))
    bs = BugShieldGatekeeper(bus=bus)
    m16 = Milestone16SpatialGraphEngine(bus=bus, m4=m4, bug_shield=bs, db_path=str(tmp_path / "kg.db"))

    try:
        s1 = m16.apply_motion_step(velocity=1.0, turn_deg=0.0)
        assert s1["x"] > 0.0 and s1["perimeter_breached"] is False

        for _ in range(15):
            s2 = m16.apply_motion_step(velocity=1.0, turn_deg=0.0)
        assert s2["perimeter_breached"] is True
        assert m4.robotics.estop_active is True

        m16.reset_spatial_origin()
        assert m16.pose.x == 0.0 and m16.pose.perimeter_breached is False

        pipe = m16.run_workflow_pipeline("unit_test_pipeline")
        assert pipe["status"] == "COMPLETED"
        assert len(pipe["steps"]) == 4

        kg_snap = m16.kg.get_snapshot()
        assert kg_snap["node_count"] >= 4
        assert kg_snap["edge_count"] >= 4
    finally:
        m4.close()
