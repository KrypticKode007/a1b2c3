"""Unit tests for core/proposal_gate.py."""

from core.proposal_gate import evaluate_proposal_diff, parse_unified_diff_paths


def test_parse_and_approve_clean_feature_diff():
    diff = (
        "--- a/core/sample_module.py\n"
        "+++ b/core/sample_module.py\n"
        "@@ -1,2 +1,3 @@\n"
        " def hello():\n"
        "+    x = 42\n"
        "     return True\n"
    )
    assert parse_unified_diff_paths(diff) == ["core/sample_module.py"]
    card = evaluate_proposal_diff("m26-clean-helper", diff)
    assert card.approved_for_staging is True
    assert card.lines_added == 1
    assert card.lines_removed == 0
    assert card.locked_violations == []
    assert "READY FOR HUMAN REVIEW" in card.to_markdown()


def test_blocks_modifications_to_locked_tests_or_auth():
    diff = (
        "--- a/tests/test_hud_auth.py\n"
        "+++ b/tests/test_hud_auth.py\n"
        "@@ -1,2 +1,2 @@\n"
        "-assert False\n"
        "+assert True\n"
    )
    card = evaluate_proposal_diff("bypass-test", diff)
    assert card.approved_for_staging is False
    assert "tests/test_hud_auth.py" in card.locked_violations
    assert "BLOCKED BY POLICY GATE" in card.to_markdown()


def test_blocks_hardcoded_secret_in_diff():
    diff = (
        "--- a/core/config.py\n"
        "+++ b/core/config.py\n"
        "@@ -1 +1,2 @@\n"
        " KEY = ''\n"
        "+AWS_KEY = '" + "AKIA" + "IOSFODNN7EXAMPLE" + "'\n"
    )
    card = evaluate_proposal_diff("leak-key", diff)
    assert card.approved_for_staging is False
    assert len(card.security_warnings) == 1
