import json
import os
import subprocess
from typing import Any, Dict, Optional

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BINARY_PATH = os.path.join(ROOT_DIR, "auren_ncc_engine")


def query_ncc_engine(stimulus: str) -> Optional[Dict[str, Any]]:
    """Queries the compiled C++11 NCC engine in --json mode."""
    if not os.path.isfile(BINARY_PATH) or not os.access(BINARY_PATH, os.X_OK):
        return None
    try:
        raw = subprocess.check_output(
            [BINARY_PATH, "--json", stimulus],
            cwd=ROOT_DIR,
            timeout=3,
        ).decode("utf-8").strip()
        return json.loads(raw)
    except Exception:
        return None
