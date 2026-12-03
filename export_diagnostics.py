import json
import platform
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

STATE_DIR = Path.home() / ".auren" / "state_logs"
EXPORT_PATH = Path.home() / "Desktop" / "auren_pilot_diagnostics.json"

def get_mac_hardware_info() -> dict:
    try:
        chip = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
        mem_bytes = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip())
        mem_gb = round(mem_bytes / (1024 ** 3), 1)
    except Exception:
        chip, mem_gb = "Unknown", 0
    return {
        "os": platform.platform(),
        "chip": chip,
        "ram_gb": mem_gb
    }

def check_ollama_status() -> dict:
    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m["name"] for m in data.get("models", [])]
            return {"reachable": True, "installed_models": models}
    except Exception as e:
        return {"reachable": False, "error": str(e)}

def generate_scrubbed_bundle():
    """Exports performance and environment metrics while stripping all user prompts and file text."""
    scrubbed_traces = []
    if STATE_DIR.exists():
        for log_file in sorted(STATE_DIR.glob("trace_*.json")):
            data = json.loads(log_file.read_text())
            scrubbed_traces.append({
                "trace_id": data.get("trace_id"),
                "model": data.get("model"),
                "latency_ms": data.get("latency_ms"),
                "sources_count": len(data.get("evidence_sources", [])),
                "tokens_generated": data.get("eval_count")
                # Intentionally excludes user_query, full_constructed_prompt, and response
            })

    bundle = {
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "hardware": get_mac_hardware_info(),
        "ollama_environment": check_ollama_status(),
        "session_metrics": {
            "total_queries_run": len(scrubbed_traces),
            "traces": scrubbed_traces
        }
    }

    EXPORT_PATH.write_text(json.dumps(bundle, indent=2))
    print(f"Privacy-scrubbed diagnostic bundle written to: {EXPORT_PATH}")

if __name__ == "__main__":
    generate_scrubbed_bundle()
