import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path, PurePosixPath
from typing import Any, Dict, Iterable, List


_EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    "build",
    "dist",
    ".auren",
}
_EXCLUDED_SUFFIXES = {".db", ".sqlite", ".sqlite3", ".pem", ".key", ".p12", ".pfx"}
_MAX_SNAPSHOT_BYTES = 512 * 1024 * 1024
_TEST_TIMEOUT_SECONDS = 300


class SelfPatchReview:
    """Stores candidate patches and only applies them after explicit test and approval commands."""

    def __init__(self, repository_root: str | Path, review_dir: str | Path | None = None):
        self.root = Path(repository_root).expanduser().resolve(strict=True)
        if not self.root.is_dir():
            raise NotADirectoryError(str(self.root))
        default_dir = Path.home() / ".auren" / "self_patch_reviews"
        self.review_dir = Path(review_dir or default_dir).expanduser().resolve()
        try:
            self.review_dir.relative_to(self.root)
        except ValueError:
            pass
        else:
            raise ValueError("The self-patch review directory must be outside the repository.")
        self.review_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(self.review_dir, 0o700)
        self.run_dir = self.review_dir / "runs"
        self.run_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(self.run_dir, 0o700)

    def propose(self, description: str, patch: str, tests: Iterable[str]) -> Dict[str, Any]:
        if not isinstance(description, str):
            raise ValueError("Description must be text.")
        description = description.strip()
        if not description:
            raise ValueError("Description must not be empty.")
        if not isinstance(patch, str) or not patch.strip():
            raise ValueError("A unified diff is required.")

        paths = self._patch_paths(patch)
        self._validate_git_paths(self.root, patch, paths)
        base_state = self._capture_base_state(paths)
        test_paths = self._test_paths(tests)
        if not test_paths:
            raise ValueError("At least one repository test path is required.")
        self._run_git_apply_check(self.root, patch)

        proposal_id = uuid.uuid4().hex[:12]
        proposal = {
            "id": proposal_id,
            "description": description,
            "patch": patch,
            "files": paths,
            "base_state": base_state,
            "tests": test_paths,
            "status": "draft",
            "workspace_path": None,
            "created_at": time.time(),
            "test_result": None,
        }
        self._save(proposal)
        return self._summary(proposal)

    def list_proposals(self) -> List[Dict[str, Any]]:
        proposals = []
        for path in sorted(self.review_dir.glob("*.json")):
            proposal = self._load(path.stem)
            proposals.append(self._summary(proposal))
        return sorted(proposals, key=lambda item: item["created_at"], reverse=True)

    def show(self, proposal_id: str) -> Dict[str, Any]:
        proposal = self._load(proposal_id)
        return {**self._summary(proposal), "patch": proposal["patch"]}

    def run_tests(self, proposal_id: str) -> Dict[str, Any]:
        proposal = self._load(proposal_id)
        if proposal["status"] == "applied":
            raise ValueError("This proposal has already been applied.")
        self._assert_base_state(proposal)

        started = time.perf_counter()
        run_workspace = Path(tempfile.mkdtemp(prefix=f"{proposal_id}-", dir=self.run_dir))
        os.chmod(run_workspace, 0o700)
        proposal["workspace_path"] = str(run_workspace)
        self._save(proposal)

        worktree = run_workspace / "repo"
        worktree.mkdir()
        copied_bytes = self._copy_workspace(self.root, worktree)
        self._run_git_apply_check(worktree, proposal["patch"])
        self._run_git_apply(worktree, proposal["patch"])
        for test_path in proposal["tests"]:
            candidate = worktree / test_path
            if not candidate.is_file():
                raise ValueError(f"Test file does not exist in the retained workspace: {test_path}")

        home = run_workspace / "home"
        home.mkdir(mode=0o700)
        env = {
            "HOME": str(home),
            "PATH": os.environ.get("PATH", ""),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "CI": "1",
        }
        for key in ("SYSTEMROOT", "WINDIR", "TMP", "TEMP"):
            if key in os.environ:
                env[key] = os.environ[key]

        try:
            result = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", *proposal["tests"]],
                cwd=worktree,
                env=env,
                capture_output=True,
                text=True,
                timeout=_TEST_TIMEOUT_SECONDS,
                check=False,
            )
            passed = result.returncode == 0
            output = (result.stdout + result.stderr).strip()[-8000:]
            returncode = result.returncode
        except subprocess.TimeoutExpired as exc:
            passed = False
            returncode = -1
            output = "Tests timed out after 300 seconds."
            if exc.stdout or exc.stderr:
                output += "\n" + str(exc.stdout or "")[-3000:] + str(exc.stderr or "")[-3000:]

        proposal["status"] = "tested" if passed else "failed"
        proposal["test_result"] = {
            "passed": passed,
            "returncode": returncode,
            "elapsed_seconds": round(time.perf_counter() - started, 3),
            "snapshot_bytes": copied_bytes,
            "workspace_path": str(run_workspace),
            "output": output,
            "isolation_note": (
                "Tests ran against a retained workspace copy with a temporary HOME and without inherited "
                "credentials. The workspace remains until manually deleted. This is workspace isolation, "
                "not an operating-system security sandbox."
            ),
        }
        self._save(proposal)
        return self._summary(proposal)

    def apply(self, proposal_id: str) -> Dict[str, Any]:
        proposal = self._load(proposal_id)
        result = proposal.get("test_result") or {}
        if proposal["status"] != "tested" or not result.get("passed"):
            raise ValueError("Only a successfully tested proposal can be applied.")
        self._assert_base_state(proposal)
        self._run_git_apply_check(self.root, proposal["patch"])
        self._run_git_apply(self.root, proposal["patch"])
        proposal["status"] = "applied"
        proposal["applied_at"] = time.time()
        self._save(proposal)
        return self._summary(proposal)

    def _load(self, proposal_id: str) -> Dict[str, Any]:
        if not re.fullmatch(r"[0-9a-f]{12}", proposal_id):
            raise ValueError("Invalid proposal id.")
        path = self.review_dir / f"{proposal_id}.json"
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise ValueError(f"Unknown proposal id: {proposal_id}") from exc

    def _save(self, proposal: Dict[str, Any]) -> None:
        path = self.review_dir / f"{proposal['id']}.json"
        temporary_path = path.with_suffix(".tmp")
        temporary_path.write_text(json.dumps(proposal, indent=2, sort_keys=True), encoding="utf-8")
        os.chmod(temporary_path, 0o600)
        temporary_path.replace(path)

    @staticmethod
    def _summary(proposal: Dict[str, Any]) -> Dict[str, Any]:
        return {
            key: proposal[key]
            for key in (
                "id", "description", "files", "tests", "status", "workspace_path",
                "created_at", "test_result",
            )
            if key in proposal
        }

    @classmethod
    def _patch_paths(cls, patch: str) -> List[str]:
        if (
            "GIT binary patch" in patch
            or "Binary files " in patch
            or "\x00" in patch
            or any(
                line.startswith(("old mode ", "new mode ", "new file mode ", "deleted file mode "))
                and line.rsplit(" ", 1)[-1] != "100644"
                for line in patch.splitlines()
            )
        ):
            raise ValueError("Binary patches are not supported.")
        paths = []
        for line in patch.splitlines():
            if not line.startswith("diff --git "):
                continue
            match = re.fullmatch(r"diff --git a/(.+) b/(.+)", line)
            if not match:
                raise ValueError("Patch paths must use simple repository-relative git diff headers.")
            old_path, new_path = match.groups()
            if old_path != new_path:
                raise ValueError("Renames are not supported in review patches.")
            cls._validate_relative_path(old_path)
            paths.append(old_path)
        if not paths:
            raise ValueError("Patch must contain at least one 'diff --git a/path b/path' section.")
        if len(set(paths)) != len(paths):
            raise ValueError("Patch must not contain duplicate file sections.")
        return paths

    @classmethod
    def _test_paths(cls, tests: Iterable[str]) -> List[str]:
        if isinstance(tests, (str, bytes)):
            raise ValueError("Tests must be a list of repository-relative test file paths.")
        try:
            paths = list(tests)
        except TypeError as exc:
            raise ValueError("Tests must be a list of repository-relative test file paths.") from exc
        normalized = []
        for test_path in paths:
            if not isinstance(test_path, str):
                raise ValueError("Each test path must be a string.")
            cls._validate_relative_path(test_path)
            if not test_path.startswith("tests/") or not test_path.endswith(".py"):
                raise ValueError("Tests must be Python files under the repository's tests/ directory.")
            normalized.append(test_path)
        if len(set(normalized)) != len(normalized):
            raise ValueError("Test paths must be unique.")
        return normalized

    @staticmethod
    def _validate_relative_path(path: str) -> None:
        candidate = PurePosixPath(path)
        filename = candidate.name.casefold()
        if (
            not path
            or "\\" in path
            or candidate.is_absolute()
            or any(part in {"", ".", "..", ".git"} for part in candidate.parts)
            or re.match(r"^[A-Za-z]:", path)
            or any(char.isspace() for char in path)
            or filename == ".env"
            or filename.startswith(".env.")
            or candidate.suffix.casefold() in _EXCLUDED_SUFFIXES
        ):
            raise ValueError(f"Unsafe or unsupported repository-relative path: {path!r}")

    @staticmethod
    def _run_git_apply_check(root: Path, patch: str) -> None:
        try:
            result = subprocess.run(
                ["git", "-C", str(root), "apply", "--check"],
                input=patch,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Patch validation timed out.") from exc
        if result.returncode:
            raise ValueError(f"Patch does not apply cleanly: {(result.stderr or result.stdout).strip()}")

    @staticmethod
    def _run_git_apply(root: Path, patch: str) -> None:
        try:
            result = subprocess.run(
                ["git", "-C", str(root), "apply"],
                input=patch,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Patch application timed out.") from exc
        if result.returncode:
            raise RuntimeError(f"Failed to apply reviewed patch: {(result.stderr or result.stdout).strip()}")

    @classmethod
    def _validate_git_paths(cls, root: Path, patch: str, header_paths: List[str]) -> None:
        result = subprocess.run(
            ["git", "-C", str(root), "apply", "--numstat"],
            input=patch,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if result.returncode:
            raise ValueError(f"Patch paths could not be validated: {(result.stderr or result.stdout).strip()}")
        parsed_paths = []
        for line in result.stdout.splitlines():
            fields = line.split("\t", 2)
            if len(fields) != 3 or fields[0] == "-" or fields[1] == "-":
                raise ValueError("Only text patches are supported.")
            path = fields[2]
            cls._validate_relative_path(path)
            parsed_paths.append(path)
        if sorted(parsed_paths) != sorted(header_paths):
            raise ValueError("Patch file headers do not match the paths Git would change.")

    def _capture_base_state(self, paths: List[str]) -> Dict[str, str | None]:
        state = {}
        for relative_path in paths:
            candidate = self.root
            for part in PurePosixPath(relative_path).parts:
                candidate = candidate / part
                if candidate.is_symlink():
                    raise ValueError(f"Patch paths cannot pass through symlinks: {relative_path}")
            if candidate.exists():
                if not candidate.is_file():
                    raise ValueError(f"Patch target is not a regular file: {relative_path}")
                state[relative_path] = hashlib.sha256(candidate.read_bytes()).hexdigest()
            else:
                state[relative_path] = None
        return state

    def _assert_base_state(self, proposal: Dict[str, Any]) -> None:
        if proposal.get("base_state") != self._capture_base_state(proposal["files"]):
            raise ValueError(
                "A target file changed since this proposal was created. Review and propose the change again."
            )

    @staticmethod
    def _copy_workspace(source_root: Path, destination: Path) -> int:
        total_bytes = 0
        source_root = source_root.resolve(strict=True)
        for current, dirnames, filenames in os.walk(source_root, followlinks=False):
            source_dir = Path(current)
            relative_dir = source_dir.relative_to(source_root)
            dirnames[:] = sorted(
                name for name in dirnames
                if name not in _EXCLUDED_DIRS
                and not (source_dir / name).is_symlink()
            )
            for filename in sorted(filenames):
                source = source_dir / filename
                if source.is_symlink() or filename.casefold() == ".env" or filename.casefold().startswith(".env."):
                    continue
                if source.suffix.lower() in _EXCLUDED_SUFFIXES:
                    continue
                size = source.stat().st_size
                total_bytes += size
                if total_bytes > _MAX_SNAPSHOT_BYTES:
                    raise ValueError("Workspace snapshot exceeds the 512 MiB limit.")
                target_dir = destination / relative_dir
                target_dir.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target_dir / filename)
        return total_bytes
