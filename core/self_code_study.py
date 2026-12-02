import ast
import hashlib
import os
import time
from pathlib import Path
from typing import Any, Dict, List


EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
    "build",
    "dist",
}


class SelfCodeStudy:
    """Builds a bounded, non-executing inventory of Python source files."""

    def __init__(self, max_files: int = 500, max_file_bytes: int = 256_000):
        self.max_files = max(1, int(max_files))
        self.max_file_bytes = max(1, int(max_file_bytes))

    def study(self, root_path: str | Path) -> Dict[str, Any]:
        root = Path(root_path).expanduser().resolve(strict=True)
        if not root.is_dir():
            raise NotADirectoryError(str(root))

        files: List[Dict[str, Any]] = []
        issues: List[Dict[str, str]] = []
        examined = 0
        truncated = False

        def report_walk_error(exc: OSError) -> None:
            issues.append({
                "path": str(exc.filename or root),
                "error": f"{type(exc).__name__}: {exc}",
            })

        for dirpath, dirnames, filenames in os.walk(root, onerror=report_walk_error):
            dirnames[:] = sorted(
                name for name in dirnames
                if name not in EXCLUDED_DIRS and not name.startswith(".")
            )
            for filename in sorted(filenames):
                if not filename.endswith(".py"):
                    continue
                if examined >= self.max_files:
                    truncated = True
                    break

                examined += 1
                path = Path(dirpath, filename)
                relative_path = path.relative_to(root).as_posix()
                try:
                    if path.stat().st_size > self.max_file_bytes:
                        issues.append({"path": relative_path, "error": "file exceeds size limit"})
                        continue
                    source_bytes = path.read_bytes()
                    source = source_bytes.decode("utf-8")
                    tree = ast.parse(source, filename=relative_path)
                except (OSError, UnicodeDecodeError, SyntaxError) as exc:
                    issues.append({"path": relative_path, "error": f"{type(exc).__name__}: {exc}"})
                    continue

                files.append({
                    "path": relative_path,
                    "sha256": hashlib.sha256(source_bytes).hexdigest(),
                    "symbols": [
                        node.name for node in tree.body
                        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                    ],
                    "imports": sorted({
                        alias.name.split(".", 1)[0]
                        for node in tree.body
                        if isinstance(node, ast.Import)
                        for alias in node.names
                    } | {
                        node.module.split(".", 1)[0]
                        for node in tree.body
                        if isinstance(node, ast.ImportFrom) and node.module
                    }),
                })
            if truncated:
                break

        return {
            "root": str(root),
            "studied_at": time.time(),
            "files_scanned": len(files),
            "files_examined": examined,
            "file_limit": self.max_files,
            "truncated": truncated,
            "files": files,
            "issues": issues,
            "method": "Python AST parsing; source files are not executed",
            "limitations": "Inventory and symbols can become stale when source files change; hashes identify the inspected versions.",
        }

    def inspect_source(self, root_path: str | Path, relative_path: str) -> Dict[str, Any]:
        root = Path(root_path).expanduser().resolve(strict=True)
        if not relative_path.strip():
            raise ValueError("A repository-relative Python path is required.")

        requested = Path(relative_path)
        if requested.is_absolute():
            raise ValueError("Absolute paths are not allowed.")
        path = (root / requested).resolve(strict=True)
        try:
            path.relative_to(root)
        except ValueError as exc:
            raise ValueError("The requested file must be inside the repository.") from exc
        if not path.is_file() or path.suffix.lower() != ".py":
            raise ValueError("Only Python source files inside the repository can be inspected.")
        if path.stat().st_size > self.max_file_bytes:
            raise ValueError(f"Source file exceeds the {self.max_file_bytes}-byte inspection limit.")

        source_bytes = path.read_bytes()
        source = source_bytes.decode("utf-8")
        max_chars = 12_000
        return {
            "path": path.relative_to(root).as_posix(),
            "sha256": hashlib.sha256(source_bytes).hexdigest(),
            "line_count": source.count("\n") + bool(source and not source.endswith("\n")),
            "source": source[:max_chars],
            "truncated": len(source) > max_chars,
            "method": "Read-only UTF-8 source inspection; file was not executed or modified.",
        }
