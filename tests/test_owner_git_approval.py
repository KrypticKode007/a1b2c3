import os
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_git_hooks_path_is_configured():
    result = subprocess.run(
        ["git", "-C", str(ROOT), "config", "--get", "core.hooksPath"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout.strip() == ".githooks"


def test_commit_hook_requires_exact_live_approval_phrase():
    hook = (ROOT / ".githooks" / "pre-commit").read_text(encoding="utf-8")
    assert 'read -r answer </dev/tty' in hook
    assert 'answer" != "APPROVE COMMIT"' in hook
    assert "interactive approval" in hook
    assert "[[ ! -r /dev/tty ]]" in hook
    assert "-t 0" not in hook


def test_push_hook_requires_exact_live_approval_phrase():
    hook = (ROOT / ".githooks" / "pre-push").read_text(encoding="utf-8")
    assert 'read -r answer </dev/tty' in hook
    assert 'answer" != "APPROVE PUSH"' in hook
    assert "while read -r local_ref local_sha remote_ref remote_sha" in hook
    assert "Ref updates:" in hook
    assert "updates=%s" in hook
    assert "remote_name" in hook
    assert "push_fingerprint" in hook
    assert "[[ ! -r /dev/tty ]]" in hook
    assert "-t 0" not in hook


def test_push_scripts_explicitly_block_noninteractive_execution():
    for relative in ("push_auren.sh", "publish_auren.sh"):
        script = (ROOT / relative).read_text(encoding="utf-8")
        assert "interactive owner terminal" in script
        assert "git push" in script
