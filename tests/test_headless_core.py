"""Unit tests for --no-ai / AUREN_NO_AI=1 Deterministic Core Mode."""

from auren_unified import UnifiedAurenSystem


def test_headless_no_ai_mode_runs_all_deterministic_subsystems(tmp_path, monkeypatch):
    monkeypatch.setenv("AUREN_NO_AI", "1")
    monkeypatch.chdir(tmp_path)

    app = UnifiedAurenSystem(
        voice_enabled=False,
        vision_enabled=False,
        db_path=str(tmp_path / "tel.db"),
        mem_path=str(tmp_path / "mem.db"),
        self_model_path=str(tmp_path / "self.db"),
    )

    assert app.llm_client is None
    assert app.llm_provider == "disabled-headless"
    assert app.llm_model == "none"

    # Deterministic memory, tools, and embedding fallback must work offline
    assert app.tools.invoke("self_audit").get("ok") is True
    assert len(app.memory.recall("Planet Earth", top_k=2)) >= 1
    vec = app._embed_text("deterministic offline test")
    assert vec.shape == (384,)
