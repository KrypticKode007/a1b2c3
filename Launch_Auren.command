#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON="$REPO_DIR/.venv/bin/python"

if [[ ! -x "$PYTHON" ]]; then
  echo "Auren's environment is not installed. Run ./setup_macos_app.sh first." >&2
  exit 1
fi

cd "$REPO_DIR"
exec "$PYTHON" "$REPO_DIR/auren_unified.py"
