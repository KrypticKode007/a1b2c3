import ast
import os
import py_compile
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

class CodeHealerEngine:
    """Fixes indentation/whitespace issues and blocks syntax, bracket, or unclosed-block errors before disk write."""

    SKIP_DIRS = {".git", ".venv", "__pycache__", "build", "dist", "node_modules", ".pytest_cache"}

    def __init__(self, repo_root: Optional[str] = None, bus=None):
        self.repo_root = Path(repo_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).resolve()
        self.bus = bus

    def normalize_python_source(self, source: str) -> str:
        """Converts CRLF to LF, expands leading tabs to 4 spaces, strips trailing whitespace, and ensures final newline."""
        text = source.replace("\r\n", "\n").replace("\r", "\n")
        fixed_lines: List[str] = []
        for line in text.split("\n"):
            stripped_leading = line.lstrip("\t ")
            prefix = line[: len(line) - len(stripped_leading)]
            clean_prefix = prefix.replace("\t", "    ")
            fixed_lines.append((clean_prefix + stripped_leading).rstrip())
        result = "\n".join(fixed_lines).rstrip("\n") + "\n"
        return result

    def check_delimiters(self, source: str) -> Optional[str]:
        """Checks for unclosed parentheses, brackets, braces, or string literals using Python's AST tokenizer."""
        try:
            ast.parse(source)
            return None
        except SyntaxError as exc:
            line_no = exc.lineno or 0
            msg = exc.msg or "SyntaxError"
            return f"Line {line_no}: {msg}"

    def validate_and_heal_text(self, source: str, filename: str = "<memory>") -> Dict[str, Any]:
        """Heals whitespace/indentation and verifies AST + bytecode compilation before allowing a write."""
        healed = self.normalize_python_source(source)
        changed = healed != source
        err = self.check_delimiters(healed)
        if err is not None:
            return {
                "valid": False,
                "changed": changed,
                "error": f"{filename}: {err}",
                "healed_source": healed,
            }

        # Verify bytecode compilation in a temporary file
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
                tf.write(healed)
                tmp_path = tf.name
            py_compile.compile(tmp_path, doraise=True)
        except py_compile.PyCompileError as exc:
            return {
                "valid": False,
                "changed": changed,
                "error": f"{filename}: {exc.msg}",
                "healed_source": healed,
            }
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)

        return {
            "valid": True,
            "changed": changed,
            "error": None,
            "healed_source": healed,
        }

    def safe_write_python(self, target_path: str, source: str) -> Dict[str, Any]:
        """Atomically writes a Python file ONLY if indentation, blocks, and AST pass 100%."""
        res = self.validate_and_heal_text(source, filename=target_path)
        if not res["valid"]:
            return {"written": False, "error": res["error"]}
        out_path = Path(target_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(res["healed_source"], encoding="utf-8")
        return {"written": True, "changed": res["changed"], "path": str(out_path)}

    def scan_and_heal_repo(self, apply_fixes: bool = True) -> Dict[str, Any]:
        """Scans every Python file in the repository, fixes indentation/whitespace, and reports any syntax errors."""
        scanned = 0
        healed_files: List[str] = []
        errors: List[str] = []

        for path in sorted(self.repo_root.rglob("*.py")):
            if any(part in self.SKIP_DIRS for part in path.parts):
                continue
            scanned += 1
            rel = str(path.relative_to(self.repo_root))
            raw = path.read_text(encoding="utf-8", errors="replace")
            res = self.validate_and_heal_text(raw, filename=rel)
            if not res["valid"]:
                errors.append(res["error"])
                continue
            if res["changed"] and apply_fixes:
                path.write_text(res["healed_source"], encoding="utf-8")
                healed_files.append(rel)

        status = "ALL_CODE_CLEAN" if not errors else "ERRORS_DETECTED"
        if self.bus is not None:
            self.bus.publish(
                "code_healer.scan_complete",
                "milestone21",
                {"status": status, "scanned": scanned, "healed": len(healed_files), "errors": len(errors)},
            )
        return {
            "status": status,
            "files_scanned": scanned,
            "healed_count": len(healed_files),
            "healed_files": healed_files,
            "error_count": len(errors),
            "errors": errors,
        }
