import os
import tempfile
from types import SimpleNamespace
from unittest.mock import Mock

from core.persistent_self_model import PersistentSelfModel
from core.event_bus import EventBus
from core.volume3_metacognition import GlobalWorkspaceBroadcast
from auren_unified import UnifiedAurenSystem


def test_familiarize_self_model_inspects_and_records_context():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        app = UnifiedAurenSystem.__new__(UnifiedAurenSystem)
        app.self_model = PersistentSelfModel(path)
        app.self_model.set_fact("name", "Auren", source="configured_identity")
        app.self_model.add_goal("Maintain accurate local memory")

        result = app.familiarize_self_model()

        assert result["ok"] is True
        assert result["fact_count"] == 1
        assert result["goal_count"] == 1
        assert "name=Auren" in result["context"]
        assert app.self_model.recall_episodes("Inspected", limit=1)[0]["tags"] == [
            "self_model",
            "familiarization",
        ]
        app.self_model.close()
    finally:
        os.remove(path)


def test_persistent_self_model_round_trip():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        model = PersistentSelfModel(path)
        model.set_fact("name", "Auren", confidence=1.0, source="configured_identity")
        model.add_goal("Help the user maintain a coherent memory")
        model.record_episode("Discussed the self-model", "Remember this", "I stored a memory.")

        snapshot = model.snapshot()
        assert snapshot["facts"][0]["value"] == "Auren"
        assert snapshot["active_goals"][0]["goal"] == "Help the user maintain a coherent memory"
        assert snapshot["recent_episodes"][0]["summary"] == "Discussed the self-model"

        model.close()
        reopened = PersistentSelfModel(path)
        assert reopened.render_context("memory").find("Auren") >= 0
        reopened.close()
    finally:
        os.remove(path)


def test_shared_workspace_broadcasts_competing_sources():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        app = UnifiedAurenSystem.__new__(UnifiedAurenSystem)
        app.gwt = GlobalWorkspaceBroadcast()
        app.self_model = PersistentSelfModel(path)
        app.bus = EventBus()
        seen = []
        app.bus.subscribe("workspace.broadcast", lambda event: seen.append(event.payload))

        workspace = app._broadcast_workspace(
            "Who are you?",
            [(0.8, "episodic", "Auren helps users with persistent memory.")],
            [{"score": 0.9, "content": "Auren's local mission"}],
            {"camera_active": True, "subject_detected": True, "face_count": 1, "eyes_detected": 2, "motion_score": 0.2},
        )

        assert workspace["focus"] == "self_model"
        assert {candidate["module"] for candidate in workspace["candidate_scores"]} == {
            "dialogue", "memory", "self_model", "vision"
        }
        assert workspace["semantic_memory_hits"][0]["kind"] == "episodic"
        assert workspace["vision"]["subject_detected"] is True
        assert seen[0]["focus"] == "self_model"

        visual_workspace = app._broadcast_workspace(
            "What is happening in front of you?",
            [],
            [],
            {"camera_active": True, "subject_detected": True, "face_count": 1, "eyes_detected": 2, "motion_score": 12.0},
        )
        assert visual_workspace["focus"] == "surprise"
        assert "vision" in {candidate["module"] for candidate in visual_workspace["candidate_scores"]}
        assert seen[1]["focus"] == "surprise"

        memory_workspace = app._broadcast_workspace(
            "Recall the motor calibration decision",
            [(0.8, "episodic", "We chose a safe motor calibration limit.")],
            [{"score": 0.9, "content": "Motor calibration limit was selected for safety."}],
            {"camera_active": False},
        )
        assert memory_workspace["focus"] == "memory"
        assert seen[2]["focus"] == "memory"

        app.self_model.add_goal("Research software consciousness", confidence=1.0)
        planner_workspace = app._broadcast_workspace(
            "Tell me about software consciousness",
            [],
            [],
            {"camera_active": False},
        )
        assert planner_workspace["focus"] == "planner"
        app.self_model.close()
    finally:
        os.remove(path)


def test_workspace_safety_override_preempts_salience():
    workspace = GlobalWorkspaceBroadcast()
    winner = workspace.compete((
        {"module": "dialogue", "novelty": 1.0, "urgency": 1.0, "relevance": 1.0},
        {"module": "ethics", "safety_override": True},
    ))

    assert winner["module"] == "ethics"
    assert workspace.snapshot()["competition"][-1]["safety_override"] is True


def test_workspace_signal_provenance_and_cognitive_competition():
    for producer, metric in (
        ("prediction", "prediction_error"),
        ("conflict", "conflict"),
        ("surprise", "surprise"),
    ):
        workspace = GlobalWorkspaceBroadcast()
        signal = workspace.submit_signal(
            producer,
            {"evidence": f"synthetic {metric}"},
            confidence=0.9,
            urgency=0.8,
            relevance=0.8,
            novelty=0.8,
            **{metric: 1.0},
        )
        winner = workspace.compete((
            {"module": "dialogue", "novelty": 0.5, "urgency": 0.8, "relevance": 0.8},
        ))

        assert signal["provenance"] == "registered_adapter"
        assert signal["signal_id"]
        assert winner["producer"] == producer

    workspace = GlobalWorkspaceBroadcast()
    spoofed = workspace.submit_signal(
        "llm",
        {"claim": "model-generated attention signal"},
        confidence=1.0,
        urgency=1.0,
        relevance=1.0,
        novelty=1.0,
    )
    dialogue = workspace.submit_signal(
        "dialogue",
        {"input_length": 12},
        confidence=0.8,
        urgency=0.8,
        relevance=0.8,
        novelty=0.5,
    )
    assert spoofed["producer"] == "unknown"
    assert spoofed["provenance"] == "unknown"
    assert workspace.compete()["signal_id"] == dialogue["signal_id"]


def test_workspace_evidence_trace_and_causal_attention_benchmark():
    workspace = GlobalWorkspaceBroadcast()
    signal = workspace.submit_signal(
        "memory",
        {"method": "episodic_recall", "match": 0.9},
        confidence=0.9,
        relevance=0.9,
        source_ref="episodic_memory_adapter",
    )
    assert signal["provenance"] == "registered_adapter"
    assert signal["source_ref"] == "episodic_memory_adapter"
    assert signal["evidence_status"] == "provided"

    unknown = workspace.submit_signal(
        "llm",
        {"claim": "unregistered attention"},
        confidence=1.0,
        relevance=1.0,
    )
    assert unknown["evidence_status"] == "unknown"
    assert unknown["source_ref"] == "unregistered_origin"

    benchmark = workspace.evaluate_attention_modes((
        {
            "name": "memory",
            "expected": "memory",
            "redirect": "planner",
            "candidates": (
                {"producer": "dialogue", "payload": {"input": "recall"}, "confidence": 0.8, "relevance": 0.8},
                {"producer": "memory", "payload": {"method": "episodic_recall"}, "confidence": 0.9, "relevance": 1.0, "source_ref": "episodic_adapter"},
            ),
        },
        {
            "name": "unknown",
            "expected": "dialogue",
            "candidates": (
                {"producer": "dialogue", "payload": {"input": "query"}, "confidence": 0.8, "relevance": 0.8},
                {"producer": "llm", "payload": {"claim": "spoof"}, "confidence": 1.0, "relevance": 1.0},
            ),
        },
    ), repetitions=2)

    assert benchmark["routing_enabled"]["unknown_wins"] == 0
    assert benchmark["routing_enabled"]["case_count"] == 4
    assert benchmark["routing_disabled"]["case_count"] == 4
    assert benchmark["routing_redirected"]["case_count"] == 4


def test_workspace_priority_is_respected_but_safety_still_wins():
    workspace = GlobalWorkspaceBroadcast()
    workspace.submit_signal("dialogue", {"input_length": 12}, urgency=1.0, relevance=1.0)
    planner = workspace.submit_signal("planner", {"goal": "research"}, urgency=0.1, relevance=0.1)
    assert workspace.compete(preferred_winner="planner")["signal_id"] == planner["signal_id"]

    workspace.submit_signal(
        "safety",
        {"intent": "ESTOP"},
        confidence=1.0,
        urgency=1.0,
        relevance=1.0,
        safety_override=True,
    )
    assert workspace.compete(preferred_winner="planner")["producer"] == "safety"


def test_workspace_recurrent_competition_cycles_select_salient_registered_source():
    workspace = GlobalWorkspaceBroadcast()
    producers = ("dialogue", "memory", "self_model", "vision", "planner", "prediction", "conflict", "surprise")
    winner_counts = {producer: 0 for producer in producers}

    for cycle in range(80):
        target = producers[cycle % len(producers)]
        for producer in producers:
            metrics = {"confidence": 0.7, "urgency": 0.1, "relevance": 0.1, "novelty": 0.1}
            if producer == target:
                metrics.update(
                    confidence=1.0,
                    urgency=1.0,
                    relevance=1.0,
                    novelty=1.0,
                    prediction_error=1.0,
                    conflict=1.0,
                    surprise=1.0,
                )
            workspace.submit_signal(producer, {"cycle": cycle}, **metrics)

        winner = workspace.compete()
        assert winner["producer"] == target
        assert winner["provenance"] == "registered_adapter"
        winner_counts[winner["producer"]] += 1

    assert set(winner_counts.values()) == {10}
    assert workspace.snapshot()["pending_signal_count"] == 0


def test_workspace_emits_evidence_based_prediction_surprise_and_conflict():
    app = UnifiedAurenSystem.__new__(UnifiedAurenSystem)
    app.gwt = GlobalWorkspaceBroadcast()
    app.self_model = PersistentSelfModel(":memory:")
    app.bus = EventBus()
    app.last_workspace = {"vision": {"camera_active": True, "subject_detected": False, "motion_score": 0.0}}
    app.latent_space = SimpleNamespace(
        fuse_modalities=lambda signal_text: {
            "latent_surprise": 0.9,
            "active_modalities": ["text"],
        }
    )
    app.tkg = SimpleNamespace(edges=[
        {"subj": "Auren", "pred": "mission", "obj": "help users"},
        {"subj": "Auren", "pred": "mission", "obj": "avoid user interaction"},
    ])

    workspace = app._broadcast_workspace(
        "Auren mission",
        [],
        [],
        {"camera_active": True, "subject_detected": True, "face_count": 1, "eyes_detected": 2, "motion_score": 12.0},
    )

    producers = {signal["producer"] for signal in workspace["candidate_scores"]}
    assert {"prediction", "conflict", "surprise"} <= producers
    assert workspace["focus"] == "prediction"
    assert all(signal["provenance"] == "registered_adapter" for signal in workspace["candidate_scores"])
    app.self_model.close()


def test_estop_intent_publishes_workspace_safety_override_without_actuation():
    app = UnifiedAurenSystem.__new__(UnifiedAurenSystem)
    app.gwt = GlobalWorkspaceBroadcast()
    app.bus = EventBus()
    app._route_voice_intent = lambda text: {"intent": "ESTOP", "spoken_ack": "Emergency stop engaged."}
    seen = []
    app.bus.subscribe("workspace.broadcast", lambda event: seen.append(event.payload))

    answer = app.process_input("emergency stop")

    assert answer == "Emergency stop engaged."
    assert app.last_workspace["focus"] == "safety"
    assert seen[0]["focus_provenance"] == "registered_adapter"


def test_response_prompt_receives_workspace_focus_and_memory():
    app = UnifiedAurenSystem.__new__(UnifiedAurenSystem)
    app.gwt = GlobalWorkspaceBroadcast()
    app.self_model = PersistentSelfModel(":memory:")
    app.bus = EventBus()
    app.name = "Auren"
    app.llm_provider = "OLLAMA"
    app.llm_model = "test-model"
    app.llm_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=Mock(return_value=SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content="A calibration limit was selected.", tool_calls=None))]
                ))
            )
        )
    )
    app.memory = SimpleNamespace(
        recall=lambda query, top_k: [(0.8, "episodic", "A safe motor calibration limit was selected.")],
        store=lambda content, kind: None,
    )
    app.recall_actr_memory = lambda query, top_k: [
        {"score": 0.9, "content": "Motor calibration limit was selected for safety."}
    ]
    app.store_actr_memory = lambda content: None
    app.eyesight = SimpleNamespace(get_snapshot=lambda: {"camera_active": False})
    app.router = SimpleNamespace(route=lambda query: {"model": "test-model"})
    app.turn_latencies_ms = []
    app.last_embed_mode = "test"

    answer = app._respond("What was decided about motor calibration?")

    messages = app.llm_client.chat.completions.create.call_args.kwargs["messages"]
    assert answer == "A calibration limit was selected."
    assert "Attention focus: memory" in messages[0]["content"]
    assert "A safe motor calibration limit was selected." in messages[0]["content"]
    app.self_model.close()
