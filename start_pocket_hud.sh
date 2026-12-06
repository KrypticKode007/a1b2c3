#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_DIR"

pkill -f "termux_hud.py" 2>/dev/null || true
sleep 0.4

PORT="${AUREN_HUD_PORT:-8765}"

# Check if port 8765 is already forwarded from Mac via ADB reverse
if python3 -c "import socket; s=socket.socket(); res=s.connect_ex(('127.0.0.1', int('$PORT'))); s.close(); exit(0 if res==0 else 1)" 2>/dev/null; then
  echo "[OK] Port ${PORT} is already active (bridged to Mac HUD)!"
  echo "[OPEN] Opening http://127.0.0.1:${PORT}/phone-pad in Android Chrome..."
  command -v termux-open-url >/dev/null 2>&1 && termux-open-url "http://127.0.0.1:${PORT}/phone-pad" || true
  exit 0
fi

export AUREN_HUD_PORT="$PORT"
(sleep 2 && command -v termux-open-url >/dev/null 2>&1 && termux-open-url "http://127.0.0.1:${PORT}/") &
exec python3 termux_hud.py
