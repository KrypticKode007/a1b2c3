import pytest

from core.interaction_tone import classify_text_tone
from core.persistent_self_model import PersistentSelfModel
from auren_unified import UnifiedAurenSystem


def test_tone_classifier_reports_observable_cues_not_inner_state():
    assert classify_text_tone("I'm frustrated; this isn't working") == {
        "label": "frustrated",
        "cue": "frustrated",
    }
    assert classify_text_tone("The status is fine") == {
        "label": "neutral",
        "cue": "no configured cue matched",
    }


def test_interaction_memories_require_opt_in_and_can_be_recalled_cleared(tmp_path):
    database = tmp_path / "self-model.db"
    model = PersistentSelfModel(database)
    assert model.interaction_memory_status() == {"enabled": False, "stored_interactions": 0}
    with pytest.raises(PermissionError):
        model.record_interaction_memory("curious", "neutral", "why does", "Why does it do that?", "Here's why.")

    model.set_interaction_memory_enabled(True)
    model.record_interaction_memory(
        "curious",
        "neutral",
        "user text: why does; assistant text: no configured cue matched",
        "Why does the memory persist?",
        "The local database stores it.",
    )
    assert len(model.get_interaction_memories("database")) == 1
    assert "user=curious" in model.render_context("database")

    model.close()
    reopened = PersistentSelfModel(database)
    assert reopened.interaction_memory_enabled() is True
    assert reopened.interaction_memory_status()["stored_interactions"] == 1
    assert reopened.clear_interaction_memories() == 1
    assert reopened.interaction_memory_status()["stored_interactions"] == 0
    reopened.set_interaction_memory_enabled(False)
    assert "User-opted-in interaction tone labels" not in reopened.render_context()
    reopened.close()


def test_assistant_records_interaction_tones_only_after_opt_in(tmp_path):
    app = UnifiedAurenSystem.__new__(UnifiedAurenSystem)
    app.self_model = PersistentSelfModel(tmp_path / "self-model.db")

    app._remember_interaction_tone("I'm excited, thanks!", "That's awesome.")
    assert app.self_model.interaction_memory_status()["stored_interactions"] == 0

    app.self_model.set_interaction_memory_enabled(True)
    app._remember_interaction_tone("I'm excited, thanks!", "That's awesome.")
    memory = app.self_model.get_interaction_memories(limit=1)[0]
    assert memory["user_tone"] == "excited"
    assert memory["assistant_tone"] == "excited"
    app.self_model.close()
