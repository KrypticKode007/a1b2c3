#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

echo "=== 1. Syntax & Bytecode Audit ==="
python3 -m compileall -q -x '/modules/|/\.git/' . && echo "All Python files compiled cleanly."

echo "=== 2. Unit & Integration Tests ==="
python3 -m pytest -q

echo "=== 3. Live Server & Endpoint Check ==="
if pgrep -f auren_unified >/dev/null; then
  curl -s -X POST http://localhost:8765/api/action \
    -H "Content-Type: application/json" \
    -d '{"action":"ask","text":"What is the speed of light?"}'
  echo ""
else
  echo "Server is not currently running. Start with: nohup python3 -u auren_unified.py --server --no-voice --no-vision > auren_server.log 2>&1 &"
fi
