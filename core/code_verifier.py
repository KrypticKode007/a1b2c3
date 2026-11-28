import subprocess
import sys
import tempfile
import time
from typing import Any, Dict

class SelfVerifyingCodeRunner:
    """Executes Python snippets in an isolated temp file with strict timeout for test-time verification."""
    def __init__(self, timeout_sec: float = 5.0):
        self.timeout_sec = timeout_sec

    def run_and_verify(self, code: str) -> Dict[str, Any]:
        t0 = time.perf_counter()
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=True, encoding="utf-8") as tmp:
            tmp.write(code)
            tmp.flush()
            try:
                proc = subprocess.run(
                    [sys.executable, "-I", tmp.name],
                    capture_output=True,
                    text=True,
                    timeout=self.timeout_sec,
                )
                elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                return {
                    "verified": proc.returncode == 0,
                    "returncode": proc.returncode,
                    "stdout": proc.stdout.strip()[:1000],
                    "stderr": proc.stderr.strip()[:1000],
                    "elapsed_ms": elapsed_ms,
                }
            except subprocess.TimeoutExpired:
                return {
                    "verified": False,
                    "returncode": -1,
                    "stdout": "",
                    "stderr": f"Execution timed out after {self.timeout_sec}s",
                    "elapsed_ms": round(self.timeout_sec * 1000.0, 2),
                }
