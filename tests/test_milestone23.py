from types import SimpleNamespace
from core.event_bus import EventBus
from core.milestone23_evolution import Milestone23EvolutionEngine

def test_m23_sync_hybrid_rag_router_and_sandbox(tmp_path, monkeypatch):
    monkeypatch.setenv("AUREN_OFFLINE_EMBED", "1")
    bus = EventBus()

    # Simulate low battery on thermal_guard
    fake_tg = SimpleNamespace(state=SimpleNamespace(throttled=False, ac_connected=False, battery_pct=15))
    eng = Milestone23EvolutionEngine(bus=bus, thermal_guard=fake_tg, auren_dir=str(tmp_path))

    # 1. Verify Thermal/Battery-Aware Model Router picks fast 1b model on low battery
    r_low = eng.router.route("Write a python parser", task_type="code")
    assert r_low["selected_model"] == eng.router.fast_model

    # Switch to AC power -> picks coder model for code tasks
    fake_tg.state.ac_connected = True
    fake_tg.state.battery_pct = 95
    r_ac = eng.router.route("Write a python parser", task_type="code")
    assert r_ac["selected_model"] == eng.router.coder_model

    # 2. Verify Hybrid RAG indexing & retrieval
    eng.rag.index_text("esp32_doc", "ESP32 serial bridge 115200 baud telemetry")
    hits = eng.rag.hybrid_search("serial baud telemetry", top_k=2)
    assert hits and hits[0]["source"] == "esp32_doc"

    # 3. Verify Mac <-> Android Sync Bundle export & ingest
    bundle = eng.build_sync_bundle()
    peer = Milestone23EvolutionEngine(bus=bus, auren_dir=str(tmp_path / "peer"))
    sync_res = peer.ingest_sync_bundle(bundle)
    assert sync_res["status"] == "SYNCED"
    assert sync_res["imported_chunks"] >= 2

    # 4. Verify Isolated Sandbox Self-Repair runs pytest and saves verified patch
    with open("formulas.py", "r", encoding="utf-8") as f:
        orig_formulas = f.read()
    patched_formulas = "# Sandbox verified header\n" + orig_formulas
    sb_res = eng.sandbox.test_and_verify_patch(
        "formulas.py",
        patched_formulas,
        test_rel_path="tests/test_local_first.py",
    )
    assert sb_res["verified"] is True
    assert sb_res["passed"] is True
