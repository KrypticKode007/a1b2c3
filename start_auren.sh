#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock || true

if ! curl -s http://127.0.0 >/dev/null 2>&1; then
  nohup ollama serve > ollama.log 2>&1 &
  sleep 2
fi

pkill -f core.overlay_bridge 2>/dev/null || true
nohup python3 -u -m core.overlay_bridge --host 0.0.0.0 --mock > auren_bridge.log 2>&1 &
sleep 1

echo "=== Ollama Models ==="
ollama list
echo "=== Bridge Status ==="
curl -s http://localhost:8765/status && echo ""

# --- v9.0 Spinal Bridge, Autonomic Loop & Shade Controls ---
pkill -f core.v9_hardware_bridge 2>/dev/null || true
pkill -f core.v9_autonomic_loop 2>/dev/null || true
nohup python3 -u -m core.v9_hardware_bridge > auren_v9_hw.log 2>&1 &
nohup python3 -u -m core.v9_autonomic_loop > auren_v9_autonomic.log 2>&1 &
bash scripts/v9_shade_controls.sh || true
