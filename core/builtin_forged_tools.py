import json
import pathlib
import shutil
import subprocess
from typing import Any, Dict, List


def read_device_battery() -> Dict[str, Any]:
    """Reads Android battery percentage & temperature via Termux:API if available."""
    if shutil.which("termux-battery-status") is None:
        return {"source": "simulated", "percentage": 100, "status": "CHARGING", "temperature_c": 28.0}
    try:
        proc = subprocess.run(
            ["termux-battery-status"], capture_output=True, text=True, timeout=1.5, check=False
        )
        data = json.loads(proc.stdout or "{}")
        if data:
            return {
                "source": "termux-api",
                "percentage": data.get("percentage", 100),
                "status": data.get("status", "UNKNOWN"),
                "temperature_c": data.get("temperature", 0.0),
            }
    except Exception:
        pass
    return {"source": "fallback", "percentage": 100, "status": "OK", "temperature_c": 28.0}


def search_workspace_files(query: str, root_dir: str = ".") -> List[str]:
    """Finds matching Python/Markdown files in the workspace by filename or snippet."""
    term = query.strip().lower()
    if not term:
        return []
    matches: List[str] = []
    base = pathlib.Path(root_dir)
    for path in sorted(base.rglob("*")):
        if not path.is_file() or any(part.startswith(".") or part == "modules" for part in path.parts):
            continue
        if path.suffix not in {".py", ".md", ".sh", ".kt", ".ino"}:
            continue
        if term in path.name.lower():
            matches.append(str(path))
        elif len(matches) < 8:
            try:
                if term in path.read_text(encoding="utf-8", errors="ignore").lower():
                    matches.append(str(path))
            except OSError:
                pass
        if len(matches) >= 8:
            break
    return matches


def dispatch_builtin_skill(text: str) -> Dict[str, Any]:
    """Routes battery/system or file-search intents to verified built-in tools."""
    low = text.lower()
    if any(k in low for k in ("battery", "power", "temperature", "system health")):
        return {"tool": "device_battery", "data": read_device_battery()}
    if any(k in low for k in ("find file", "search file", "locate ", "where is ")):
        for prefix in ("find file ", "search file ", "locate ", "where is "):
            if prefix in low:
                q = low.split(prefix, 1)[1].strip(" ?.")
                return {"tool": "workspace_search", "query": q, "matches": search_workspace_files(q)}
    return {}
