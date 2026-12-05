#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
PORT="${AUREN_HUD_PORT:-8777}"

pkill -f "termux_hud.py" 2>/dev/null || true

(
  sleep 2
  if command -v termux-open-url >/dev/null 2>&1; then
    termux-open-url "http://127.0.0.1:${PORT}/"
  elif command -v am >/dev/null 2>&1; then
    am start -a android.intent.action.VIEW -d "http://127.0.0.1:${PORT}/" >/dev/null 2>&1 || true
  fi
) &

exec .venv/bin/python -u termux_hud.py
