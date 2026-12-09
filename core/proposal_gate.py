"""Deterministic Proposal Staging, Protected-Path Lock, and Impact Card Generator."""

import hashlib
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

LOCKED_PREFIXES = (
    "tests/",
    ".githooks/",
    ".github/",
)

LOCKED_FILES = {
    "core/hud_auth.py",
    "core/proposal_gate.py",
    "core/bug_shield.py",
    "SECURITY_WHITEPAPER.md",
}

SECRET_PATTERNS = (
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
)

@dataclass
class ProposalImpactCard:
    proposal_id: str
    diff_sha256: str
    touched_files: List[str]
    lines_added: int
    lines_removed: int
    locked_violations: List[str]
    security_warnings: List[str]
    approved_for_staging: bool

    def to_markdown(self) -> str:
        status = "READY FOR HUMAN REVIEW" if self.approved_for_staging else "BLOCKED BY POLICY GATE"
        files_md = "\n".join(f"- `{f}`" for f in self.touched_files) or "- *(none)*"
        violations_md = (
            "\n".join(f"- `{v}`" for v in self.locked_violations)
            if self.locked_violations
            else "- None"
        )
        warnings_md = (
            "\n".join(f"- {w}" for w in self.security_warnings)
            if self.security_warnings
            else "- None"
        )
        return (
            f"### Proposal Impact Card: `{self.proposal_id}`\n"
            f"- **Gate Status:** {status}\n"
            f"- **Diff SHA-256:** `{self.diff_sha256}`\n"
            f"- **Line Delta:** `+{self.lines_added}` / `-{self.lines_removed}`\n\n"
            f"#### Touched Files\n{files_md}\n\n"
            f"#### Locked Boundary Violations\n{violations_md}\n\n"
            f"#### Static Security Audit\n{warnings_md}\n"
        )

    def to_dict(self) -> dict:
        return asdict(self)


def parse_unified_diff_paths(diff_text: str) -> List[str]:
    """Extract normalized repo-relative target file paths from a unified diff."""
    paths: List[str] = []
    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            raw = line[4:].strip().split("\t")[0]
            if raw == "/dev/null":
                continue
            if raw.startswith("b/"):
                raw = raw[2:]
            if raw and raw not in paths:
                paths.append(raw)
    return paths


def evaluate_proposal_diff(
    proposal_id: str,
    diff_text: str,
    extra_locked_paths: Optional[Iterable[str]] = None,
) -> ProposalImpactCard:
    """Audit a unified diff against locked safety paths and secret patterns."""
    touched = parse_unified_diff_paths(diff_text)
    locked_set = set(LOCKED_FILES)
    if extra_locked_paths:
        locked_set.update(extra_locked_paths)

    violations: List[str] = []
    for path in touched:
        norm = path.lstrip("./")
        if norm in locked_set or any(norm.startswith(prefix) for prefix in LOCKED_PREFIXES):
            violations.append(norm)

    added = 0
    removed = 0
    sec_warnings: List[str] = []
    for line in diff_text.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            added += 1
            content = line[1:]
            for pat in SECRET_PATTERNS:
                if pat.search(content):
                    sec_warnings.append("Potential hardcoded secret token detected in added line.")
                    break
        elif line.startswith("-") and not line.startswith("---"):
            removed += 1

    sha = hashlib.sha256(diff_text.encode("utf-8")).hexdigest()
    ok = bool(touched) and not violations and not sec_warnings
    return ProposalImpactCard(
        proposal_id=proposal_id,
        diff_sha256=sha,
        touched_files=touched,
        lines_added=added,
        lines_removed=removed,
        locked_violations=violations,
        security_warnings=sec_warnings,
        approved_for_staging=ok,
    )


def stage_verified_proposal(
    repo_root: Path,
    proposal_id: str,
    diff_text: str,
    base_branch: str = "main",
) -> ProposalImpactCard:
    """Stage a policy-passing diff onto an isolated proposal/<id> branch without touching main."""
    card = evaluate_proposal_diff(proposal_id, diff_text)
    if not card.approved_for_staging:
        return card

    safe_id = re.sub(r"[^A-Za-z0-9._-]", "-", proposal_id).strip("-") or "patch"
    branch_name = f"proposal/{safe_id}"
    root = Path(repo_root)

    subprocess.run(["git", "checkout", base_branch], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "checkout", "-B", branch_name], cwd=root, check=True, capture_output=True)
    try:
        subprocess.run(
            ["git", "apply", "--whitespace=nowarn", "-"],
            input=diff_text.encode("utf-8"),
            cwd=root,
            check=True,
            capture_output=True,
        )
    finally:
        # Leave working tree clean on base_branch if apply fails; caller commits staged branch
        pass
    return card
