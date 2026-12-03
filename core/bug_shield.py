import ast
import os
import py_compile
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]

class BugShieldGatekeeper:
    """Blocks syntax errors, dangerous runtime constructs, leaked secrets, and failing builds."""

    def __init__(self, bus=None, repo_root: Optional[str] = None):
        self.bus = bus
        self.repo_root = Path(repo_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).resolve()
        self._lock = threading.Lock()
        self._last_report: Dict[str, Any] = {
            "status": "ARMED",
            "passed": True,
            "files_scanned": 0,
            "issues": [],
            "timestamp": time.time(),
        }

    def inspect_source_text(self, filename: str, source: str) -> List[Dict[str, str]]:
        issues: List[Dict[str, str]] = []
        for pat in SECRET_PATTERNS:
            if pat.search(source):
                issues.append({"file": filename, "rule": "SECRET_LEAK", "detail": f"Matched restricted credential pattern {pat.pattern}"})

        try:
            tree = ast.parse(source, filename=filename)
        except SyntaxError as exc:
            issues.append({"file": filename, "rule": "SYNTAX_ERROR", "detail": f"Line {exc.lineno}: {exc.msg}"})
            return issues

        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                issues.append({"file": filename, "rule": "BARE_EXCEPT", "detail": f"Line {node.lineno}: bare 'except:' is blocked; catch Exception explicitly"})
            if filename != "core/jit_sandbox_worker.py" and isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
                issues.append({"file": filename, "rule": "UNSAFE_DYNAMIC_EXEC", "detail": f"Line {node.lineno}: {node.func.id}() is blocked by BugShield"})
        return issues

    def run_full_audit(self, verify_cpp: bool = False) -> Dict[str, Any]:
        py_files = sorted(
            [p for p in self.repo_root.glob("*.py")]
            + [p for p in self.repo_root.glob("core/*.py")]
            + [p for p in self.repo_root.glob("scripts/*.py")]
            + [p for p in self.repo_root.glob("tests/*.py")]
        )
        all_issues: List[Dict[str, str]] = []
        for p in py_files:
            rel = str(p.relative_to(self.repo_root))
            try:
                src = p.read_text(encoding="utf-8")
                py_compile.compile(str(p), doraise=True)
                all_issues.extend(self.inspect_source_text(rel, src))
            except py_compile.PyCompileError as exc:
                all_issues.append({"file": rel, "rule": "COMPILE_ERROR", "detail": str(exc)})
            except Exception as exc:
                all_issues.append({"file": rel, "rule": "READ_ERROR", "detail": str(exc)})

        if verify_cpp and (self.repo_root / "auren_ncc_engine.cpp").exists():
            try:
                subprocess.check_output(
                    ["g++", "-std=c++11", "-O2", "-Wall", "-Werror", "-fsyntax-only", str(self.repo_root / "auren_ncc_engine.cpp")],
                    stderr=subprocess.STDOUT,
                    timeout=10.0,
                )
            except Exception as exc:
                out = getattr(exc, "output", b"").decode("utf-8", errors="replace")
                all_issues.append({"file": "auren_ncc_engine.cpp", "rule": "CPP_COMPILE_ERROR", "detail": out or str(exc)})

        passed = len(all_issues) == 0
        report = {
            "status": "SHIELD_GREEN" if passed else "BLOCKED_BUGS_DETECTED",
            "passed": passed,
            "files_scanned": len(py_files),
            "issue_count": len(all_issues),
            "issues": all_issues[:25],
            "timestamp": time.time(),
        }
        with self._lock:
            self._last_report = dict(report)

        if self.bus is not None:
            self.bus.publish("system.bug_shield", "bug_shield", report)
        return report

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._last_report)
