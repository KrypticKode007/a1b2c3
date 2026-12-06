#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

PORT="${AUREN_HUD_PORT:-8765}"
ulimit -n 8192 2>/dev/null || true

pkill -f "auren_unified.py" 2>/dev/null || true
sleep 0.5

if command -v adb >/dev/null 2>&1; then
  if adb get-state >/dev/null 2>&1; then
    adb reverse "tcp:${PORT}" "tcp:${PORT}" && echo "[OK] Bridged Android USB -> http://127.0.0.1:${PORT}/phone-pad"
  else
    echo "[INFO] No USB Android device detected (running Mac HUD standalone)."
  fi
fi

(sleep 3 && open "http://127.0.0.1:${PORT}/" && open "http://127.0.0.1:${PORT}/phone-pad") &

export AUREN_HUD_PORT="$PORT"
export OLLAMA_HOST="${OLLAMA_HOST:-127.0.0.1:11434}"
export OLLAMA_MAX_LOADED_MODELS="${OLLAMA_MAX_LOADED_MODELS:-2}"
export OLLAMA_NUM_PARALLEL="${OLLAMA_NUM_PARALLEL:-1}"
export OLLAMA_KEEP_ALIVE="${OLLAMA_KEEP_ALIVE:-2m}"

exec .venv/bin/python -u auren_unified.py --server --no-voice --no-vision
