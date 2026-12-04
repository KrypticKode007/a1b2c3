#!/usr/bin/env python3
"""
Cross-Platform Verification & Smoke Test Runner for Auren (macOS & Android/Termux)
"""
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def detect_environment() -> dict:
    is_android = "ANDROID_ROOT" in os.environ or "com.termux" in os.environ.get("PREFIX", "")
    return {
        "os": "Android (Termux)" if is_android else platform.system(),
        "is_android": is_android,
        "machine": platform.machine(),
        "python_version": platform.python_version(),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


def check_optional_deps() -> dict:
    deps = {}
    for mod in ["fastapi", "uvicorn", "pydantic", "pytest", "hypothesis"]:
        try:
            __import__(mod)
            deps[mod] = True
        except ImportError:
            deps[mod] = False
    return deps


def run_pytest_smoke(env_info: dict, deps: dict) -> dict:
    cmd = [sys.executable, "-m", "pytest", "-v", "--tb=short"]

    # Skip FastAPI/WebHUD tests if FastAPI is not installed on mobile
    if not deps.get("fastapi"):
        cmd.extend([
            "--ignore=tests/stress_test.py",
            "--ignore=tests/test_architecture.py",
            "--ignore=tests/test_interaction_tone_memory.py",
            "--ignore=tests/test_local_first.py",
            "--ignore=tests/test_persistent_self_model.py",
            "-k", "not (test_unified_embed_and_benchmark_telemetry or test_hands_free_and_vision_episode_bridge)",
        ])

    # On Android without desktop native bridge or local hooks configured, isolate desktop-only checks
    if env_info["is_android"]:
        cmd.extend([
            "--ignore=tests/test_ncc_bridge.py",
        ])

    print(f"Running verification suite on {env_info['os']} ({env_info['machine']})...")
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    return {
        "command": " ".join(cmd),
        "returncode": proc.returncode,
        "passed": proc.returncode == 0,
        "summary_tail": "\n".join(proc.stdout.splitlines()[-15:]),
    }


def main():
    env_info = detect_environment()
    deps = check_optional_deps()
    test_result = run_pytest_smoke(env_info, deps)

    report = {
        "project": "KrypticKode007/a1b2c3 (Unified Auren System)",
        "milestone": "Cross-Platform Mobile & Desktop Verification",
        "environment": env_info,
        "dependencies": deps,
        "verification": test_result,
    }

    report_path = ROOT / "docs" / "verification_report.json"
    report_path.write_text(json.dumps(report, indent=2))

    print("\n=== VERIFICATION SUMMARY ===")
    print(f"Platform : {env_info['os']} ({env_info['machine']})")
    print(f"Python   : {env_info['python_version']}")
    print(f"Status   : {'PASS' if test_result['passed'] else 'FAIL (check summary below)'}")
    print(test_result["summary_tail"])
    print(f"\nSaved full JSON proof to: {report_path}")


if __name__ == "__main__":
    main()
