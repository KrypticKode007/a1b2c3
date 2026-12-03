#!/usr/bin/env python3
"""Zero-Bug Gatekeeper CLI: blocks commits or runs if syntax, AST, secret, C++, or test errors exist."""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.bug_shield import BugShieldGatekeeper

def main() -> int:
    parser = argparse.ArgumentParser(description="Auren Zero-Bug Gatekeeper")
    parser.add_argument("--with-tests", action="store_true", help="Also execute full pytest suite")
    parser.add_argument("--with-cpp", action="store_true", help="Also verify C++11 engine with -Wall -Werror")
    args = parser.parse_args()

    shield = BugShieldGatekeeper()
    report = shield.run_full_audit(verify_cpp=args.with_cpp)
    print(f"[BugShield] Status={report['status']} | Scanned={report['files_scanned']} files | Issues={report['issue_count']}")
    for item in report["issues"]:
        print(f"  [BLOCKED] {item['file']} [{item['rule']}]: {item['detail']}")

    if not report["passed"]:
        return 1

    if args.with_tests:
        py_bin = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".venv", "bin", "python")
        if not os.path.exists(py_bin):
            py_bin = sys.executable
        rc = subprocess.call([py_bin, "-m", "pytest", "-q"])
        if rc != 0:
            print("[BugShield] BLOCKED: Pytest suite reported failures.")
            return rc

    print("[BugShield] ALL CLEAR: Zero bugs detected.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
