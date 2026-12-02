import os
import stat
import subprocess
from pathlib import Path

import pytest

from core.self_patch_review import SelfPatchReview


def _repository(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    (root / "value.py").write_text("value = 1\n", encoding="utf-8")
    tests = root / "tests"
    tests.mkdir()
    (tests / "test_value.py").write_text(
        "from value import value\n\n"
        "def test_value():\n"
        "    assert value == 1\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.invalid"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
    subprocess.run(["git", "-C", str(root), "add", "value.py", "tests/test_value.py"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "initial"], check=True)
    return root


def _patch():
    return (
        "diff --git a/value.py b/value.py\n"
        "--- a/value.py\n"
        "+++ b/value.py\n"
        "@@ -1 +1 @@\n"
        "-value = 1\n"
        "+value = 2\n"
        "diff --git a/tests/test_value.py b/tests/test_value.py\n"
        "--- a/tests/test_value.py\n"
        "+++ b/tests/test_value.py\n"
        "@@ -1,4 +1,4 @@\n"
        " from value import value\n"
        " \n"
        " def test_value():\n"
        "-    assert value == 1\n"
        "+    assert value == 2\n"
    )


def test_candidate_patch_requires_explicit_apply_after_isolated_tests(tmp_path):
    root = _repository(tmp_path)
    review = SelfPatchReview(root, tmp_path / "reviews")

    proposal = review.propose("Change the value", _patch(), ["tests/test_value.py"])

    assert proposal["status"] == "draft"
    assert (root / "value.py").read_text(encoding="utf-8") == "value = 1\n"

    tested = review.run_tests(proposal["id"])

    assert tested["status"] == "tested"
    assert tested["test_result"]["passed"] is True
    assert "not an operating-system security sandbox" in tested["test_result"]["isolation_note"]
    workspace = Path(tested["workspace_path"])
    assert workspace.is_dir()
    assert workspace == Path(tested["test_result"]["workspace_path"])
    assert (workspace / "repo" / "value.py").read_text(encoding="utf-8") == "value = 2\n"
    if os.name == "posix":
        assert stat.S_IMODE(workspace.stat().st_mode) == 0o700
    assert (root / "value.py").read_text(encoding="utf-8") == "value = 1\n"

    applied = review.apply(proposal["id"])

    assert applied["status"] == "applied"
    assert (root / "value.py").read_text(encoding="utf-8") == "value = 2\n"


def test_patch_cannot_escape_repository(tmp_path):
    root = _repository(tmp_path)
    review = SelfPatchReview(root, tmp_path / "reviews")
    patch = _patch().replace("a/value.py b/value.py", "a/../outside.py b/../outside.py", 1)

    with pytest.raises(ValueError, match="Unsafe"):
        review.propose("Unsafe path", patch, ["tests/test_value.py"])


def test_review_directory_must_be_outside_repository(tmp_path):
    root = _repository(tmp_path)

    with pytest.raises(ValueError, match="outside the repository"):
        SelfPatchReview(root, root / "reviews")


def test_failed_tests_prevent_application(tmp_path):
    root = _repository(tmp_path)
    review = SelfPatchReview(root, tmp_path / "reviews")
    patch = _patch().replace("+value = 2", "+value = 3", 1)
    proposal = review.propose("Fail the test", patch, ["tests/test_value.py"])

    result = review.run_tests(proposal["id"])

    assert result["status"] == "failed"
    assert result["test_result"]["passed"] is False
    workspace = Path(result["workspace_path"])
    assert workspace.is_dir()
    assert (workspace / "repo" / "value.py").read_text(encoding="utf-8") == "value = 3\n"
    with pytest.raises(ValueError, match="successfully tested"):
        review.apply(proposal["id"])
    assert (root / "value.py").read_text(encoding="utf-8") == "value = 1\n"


def test_changed_target_requires_a_new_review(tmp_path):
    root = _repository(tmp_path)
    review = SelfPatchReview(root, tmp_path / "reviews")
    proposal = review.propose("Change the value", _patch(), ["tests/test_value.py"])

    (root / "value.py").write_text("value = 4\n", encoding="utf-8")

    with pytest.raises(ValueError, match="changed since this proposal"):
        review.run_tests(proposal["id"])


def test_proposals_accept_more_than_previous_file_and_test_caps(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    test_paths = []
    for index in range(21):
        (root / f"module_{index}.py").write_text(f"value = {index}\n", encoding="utf-8")
    tests_dir = root / "tests"
    tests_dir.mkdir()
    for index in range(11):
        test_path = tests_dir / f"test_{index}.py"
        test_path.write_text("def test_placeholder():\n    assert True\n", encoding="utf-8")
        test_paths.append(f"tests/test_{index}.py")

    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.invalid"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "initial"], check=True)

    for index in range(21):
        (root / f"module_{index}.py").write_text(f"value = {index + 1}\n", encoding="utf-8")
    patch = subprocess.run(
        ["git", "-C", str(root), "diff"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    for index in range(21):
        (root / f"module_{index}.py").write_text(f"value = {index}\n", encoding="utf-8")
    review = SelfPatchReview(root, tmp_path / "reviews")

    proposal = review.propose("Update many modules", patch, test_paths)

    assert len(proposal["files"]) == 21
    assert len(proposal["tests"]) == 11
