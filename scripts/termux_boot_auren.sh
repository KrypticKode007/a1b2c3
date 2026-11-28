#!/data/data/com.termux/files/usr/bin/bash
termux-wake-lock || true
cd "$HOME/a1b2c3" || exit 1
pgrep -x ollama >/dev/null || nohup ollama serve > ollama.log 2>&1 &
sleep 2
pgrep -f "core.overlay_bridge" >/dev/null || nohup python3 -u -m core.overlay_bridge > auren_bridge.log 2>&1 &
