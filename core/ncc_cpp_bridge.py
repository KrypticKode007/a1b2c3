import json
import os
import subprocess
import time
from typing import Any, Dict, Optional

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_PATH = os.path.join(ROOT_DIR, "auren_ncc_engine.cpp")
BINARY_PATH = os.path.join(ROOT_DIR, "auren_ncc_engine")
CACHE_PATH = os.path.expanduser("~/.auren/ncc_telemetry.json")


def ensure_ncc_binary() -> bool:
    """Auto-compiles auren_ncc_engine.cpp if the binary is missing or outdated."""
    if not os.path.isfile(SOURCE_PATH):
        return False
    needs_build = (
        not os.path.isfile(BINARY_PATH)
        or os.path.getmtime(SOURCE_PATH) > os.path.getmtime(BINARY_PATH)
    )
    if needs_build:
        try:
            subprocess.run(["make"], cwd=ROOT_DIR, check=True, timeout=30)
        except Exception:
            return os.path.isfile(BINARY_PATH)
    return os.path.isfile(BINARY_PATH) and os.access(BINARY_PATH, os.X_OK)


def query_ncc_engine(stimulus: str = "heartbeat") -> Optional[Dict[str, Any]]:
    """Queries the compiled C++11 NCC engine in --json mode and caches state for Web HUD."""
    if not ensure_ncc_binary():
        return None
    try:
        raw = subprocess.check_output(
            [BINARY_PATH, "--json", stimulus],
            cwd=ROOT_DIR,
            timeout=3,
        ).decode("utf-8").strip()
        data = json.loads(raw)
        data["updated_at"] = time.time()
        os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return data
    except Exception:
        return None


def get_cached_ncc_telemetry() -> Dict[str, Any]:
    """Returns latest cached NCC telemetry, or queries C++11 engine if stale (>5s)."""
    if os.path.isfile(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                cached = json.load(f)
            if time.time() - cached.get("updated_at", 0) < 5.0:
                return cached
        except Exception:
            pass
    fresh = query_ncc_engine("hud_poll")
    return fresh if fresh else {"powered": False, "error": "auren_ncc_engine build failed"}
