#!/usr/bin/env python3
import argparse
import json
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from core.code_healer import CodeHealerEngine

def main() -> int:
    parser = argparse.ArgumentParser(description="Auren Syntax, Indentation & Block Error Auto-Healer")
    parser.add_argument("--fix", action="store_true", help="Automatically heal indentation and whitespace across repo")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args()

    healer = CodeHealerEngine(repo_root=REPO_ROOT)
    report = healer.scan_and_heal_repo(apply_fixes=args.fix)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(
            f"[CodeHealer] Status={report['status']} | Scanned={report['files_scanned']} | "
            f"Healed={report['healed_count']} | Errors={report['error_count']}"
        )
        for f in report["healed_files"]:
            print(f"  [HEALED] {f}")
        for err in report["errors"]:
            print(f"  [ERROR]  {err}")

    return 0 if report["error_count"] == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
