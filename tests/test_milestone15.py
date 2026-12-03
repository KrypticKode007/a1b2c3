from core.event_bus import EventBus
from core.inner_monologue import InnerMonologueEngine
from core.accolade_state import AccoladePersistenceEngine

def test_m15_continuous_checkpoint_and_accolade_award(tmp_path):
    db_file = str(tmp_path / "accolade.db")
    bus = EventBus()

    im1 = InnerMonologueEngine(bus=bus, interval_sec=60.0)
    im1.state.focus = 0.91
    im1.state.confidence = 0.94

    acc1 = AccoladePersistenceEngine(bus=bus, inner_monologue=im1, db_path=db_file)
    snap = acc1.claim_milestone15_accolade("Brandon")
    assert snap["checkpoints_saved"] >= 1
    assert len(snap["accolades"]) == 1
    assert snap["accolades"][0]["awarded_to"] == "Brandon"
    acc1.close()

    # Reopen in a fresh instance and verify continuous state restoration
    im2 = InnerMonologueEngine(bus=bus, interval_sec=60.0)
    acc2 = AccoladePersistenceEngine(bus=bus, inner_monologue=im2, db_path=db_file)
    try:
        assert im2.state.focus == 0.91
        assert im2.state.confidence == 0.94
        assert len(acc2.get_snapshot()["accolades"]) == 1
    finally:
        acc2.close()
