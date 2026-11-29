#!/data/data/com.termux/files/usr/bin/bash
termux-wake-lock
cd "$HOME/a1b2c3" || exit 1
pkill -f auren_unified.py || true
nohup python3 -u auren_unified.py --server --no-voice --no-vision > auren_server.log 2>&1 &
