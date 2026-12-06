from types import SimpleNamespace
from core.milestone24_core_sync import Milestone24CoreSyncEngine

def test_m24_unified_pulse_cache_and_workspace_hygiene(tmp_path):
    dummy_sub = SimpleNamespace(get_snapshot=lambda: {"ok": True})
    dummy_sys = SimpleNamespace(m16=dummy_sub, workflows=dummy_sub, m23=dummy_sub)

    eng = Milestone24CoreSyncEngine(system_ref=dummy_sys, repo_root=str(tmp_path))

    p1 = eng.get_unified_pulse()
    assert p1["cache_hit"] is False
    assert p1["m16"] == {"ok": True}

    p2 = eng.get_unified_pulse()
    assert p2["cache_hit"] is True

    cache_dir = tmp_path / "pkg" / "__pycache__"
    cache_dir.mkdir(parents=True)
    (cache_dir / "mod.cpython-315.pyc").write_bytes(b"00")

    hyg = eng.run_workspace_hygiene()
    assert hyg["status"] == "CLEAN"
    assert hyg["caches_purged"] >= 1
    assert (tmp_path / ".gitignore").is_file()
