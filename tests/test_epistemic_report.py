from core.epistemic_report import build_epistemic_report


def test_report_lists_only_context_that_passed_retrieval_filters():
    report = build_epistemic_report(
        response="The answer.",
        response_kind="language_model",
        provider="ollama",
        model="local-model",
        workspace={
            "focus": "memory",
            "candidate_scores": [{
                "module": "memory",
                "producer": "memory",
                "provenance": "registered_adapter",
                "source_ref": "episodic_memory_adapter",
                "evidence_status": "provided",
            }],
        },
        semantic_hits=[
            (0.2, "episodic", "Relevant fact"),
            (0.1, "episodic", "Below threshold"),
            (0.9, "dialogue", "User: private prompt"),
        ],
        cognitive_hits=[
            {"score": 0.5, "content": "Relevant memory"},
            {"score": 0.3, "content": "Below threshold"},
        ],
    )

    assert report["status"] == "available"
    assert [item["excerpt"] for item in report["sources"]["semantic_memory"]] == ["Relevant fact"]
    assert report["sources"]["semantic_memory"][0]["kind"] == "episodic"
    assert [item["excerpt"] for item in report["sources"]["cognitive_memory"]] == ["Relevant memory"]
    assert report["sources"]["attention_focus"]["signal"]["source_ref"] == "episodic_memory_adapter"
    assert "not truth probability" in report["sources"]["semantic_memory"][0]["score_meaning"]
    assert report["limitations"][:2] == [
        "The response was not independently fact-checked.",
        "No calibrated truth-confidence estimate was computed.",
    ]


def test_report_marks_missing_sources_and_absent_response():
    report = build_epistemic_report(
        response=None,
        response_kind="not_started",
        provider="unknown",
        model="unknown",
        workspace={},
        semantic_hits=[],
        cognitive_hits=[],
    )

    assert report["status"] == "no_response"
    assert report["sources"]["attention_focus"]["name"] == "none"
    assert any("No retrieved memory" in item for item in report["limitations"])
