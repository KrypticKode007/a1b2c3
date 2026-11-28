import ast
import pathlib
from typing import Any, Dict, List

class ImmuneHunter:
    """Autonomous codebase immune scanner inspired by Silent-failure-hunter-."""

    def __init__(self, root_dir: str = "."):
        self.root = pathlib.Path(root_dir)

    def scan_repository(self) -> Dict[str, Any]:
        syntax_errors: List[str] = []
        swallowed_exceptions: List[str] = []
        scanned = 0

        for py_file in sorted(self.root.rglob("*.py")):
            if any(part in py_file.parts for part in (".git", "__pycache__", "modules")):
                continue
            scanned += 1
            try:
                src = py_file.read_text(encoding="utf-8")
                tree = ast.parse(src, filename=str(py_file))
                for node in ast.walk(tree):
                    if isinstance(node, ast.ExceptHandler):
                        is_bare = node.type is None
                        is_pass_only = len(node.body) == 1 and isinstance(node.body[0], ast.Pass)
                        if is_bare or is_pass_only:
                            swallowed_exceptions.append(f"{py_file}:{node.lineno}")
            except Exception as exc:
                syntax_errors.append(f"{py_file}: {exc}")

        return {
            "scanned_files": scanned,
            "syntax_errors": syntax_errors,
            "swallowed_count": len(swallowed_exceptions),
            "swallowed_locations": swallowed_exceptions[:8],
            "healthy": len(syntax_errors) == 0,
        }

    def verify_code_snippet(self, code: str) -> bool:
        try:
            ast.parse(code)
            return True
        except Exception:
            return False
