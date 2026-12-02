from core.persistent_self_model import PersistentSelfModel
from core.self_code_study import SelfCodeStudy


def test_study_parses_without_executing_and_persists_file_fingerprints(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    sentinel = tmp_path / "executed"
    source = root / "example.py"
    source.write_text(
        "from pathlib import Path\n"
        f"Path({str(sentinel)!r}).write_text('ran')\n"
        "class Example:\n"
        "    pass\n"
        "def answer():\n"
        "    return 42\n",
        encoding="utf-8",
    )
    (root / ".venv").mkdir()
    (root / ".venv" / "ignored.py").write_text("raise RuntimeError()", encoding="utf-8")

    report = SelfCodeStudy().study(root)

    assert sentinel.exists() is False
    assert report["files_scanned"] == 1
    assert report["files"][0]["path"] == "example.py"
    assert report["files"][0]["symbols"] == ["Example", "answer"]
    assert len(report["files"][0]["sha256"]) == 64

    database = tmp_path / "self-model.db"
    model = PersistentSelfModel(database)
    model.record_code_study(report)
    model.close()

    reopened = PersistentSelfModel(database)
    saved_report = reopened.get_latest_code_study()
    assert saved_report["files"][0]["sha256"] == report["files"][0]["sha256"]
    assert "example.py" in reopened.render_context("Example")
    reopened.close()


def test_study_reports_invalid_python_without_running_it(tmp_path):
    (tmp_path / "broken.py").write_text("def unfinished(:\n", encoding="utf-8")

    report = SelfCodeStudy().study(tmp_path)

    assert report["files_scanned"] == 0
    assert report["issues"][0]["path"] == "broken.py"
    assert report["issues"][0]["error"].startswith("SyntaxError:")


def test_study_bounds_files_examined(tmp_path):
    (tmp_path / "a.py").write_text("value = 1\n", encoding="utf-8")
    (tmp_path / "b.py").write_text("value = 2\n", encoding="utf-8")

    report = SelfCodeStudy(max_files=1).study(tmp_path)

    assert report["files_examined"] == 1
    assert report["files_scanned"] == 1
    assert report["truncated"] is True


def test_inspect_source_reads_bounded_repository_file_without_execution(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    sentinel = tmp_path / "executed"
    source = root / "example.py"
    source.write_text(
        f"from pathlib import Path\nPath({str(sentinel)!r}).write_text('ran')\n",
        encoding="utf-8",
    )
    study = SelfCodeStudy()

    result = study.inspect_source(root, "example.py")

    assert "write_text('ran')" in result["source"]
    assert len(result["sha256"]) == 64
    assert result["truncated"] is False
    assert sentinel.exists() is False


def test_inspect_source_rejects_paths_outside_repository(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    (tmp_path / "outside.py").write_text("value = 1\n", encoding="utf-8")

    try:
        SelfCodeStudy().inspect_source(root, "../outside.py")
    except ValueError as exc:
        assert "inside the repository" in str(exc)
    else:
        raise AssertionError("Out-of-repository source must not be readable")
