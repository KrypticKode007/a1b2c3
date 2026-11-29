#!/data/data/com.termux/files/usr/bin/bash
set -e

echo "=== Installing LifeBook Gen-1: Auren (v5.4.0) for Android Termux ==="
pkg update -y
pkg install -y python git gh termux-api ollama

pip install --upgrade pip
pip install pytest numpy pyserial

mkdir -p "$HOME/.termux/boot" "$HOME/storage/downloads"
cp -f scripts/termux_boot_auren.sh "$HOME/.termux/boot/start_auren.sh" 2>/dev/null || true
chmod +x "$HOME/.termux/boot/start_auren.sh" 2>/dev/null || true

echo "=== Starting Local Ollama & Pulling qwen2.5:1.5b ==="
pgrep -x ollama >/dev/null || nohup ollama serve > ollama.log 2>&1 &
sleep 2
ollama pull qwen2.5:1.5b

echo "=== Starting Auren Overlay Bridge on http://127.0.0.1:8765 ==="
pkill -9 -f overlay_bridge || true
nohup python3 -u -m core.overlay_bridge > auren_bridge.log 2>&1 &
sleep 1

echo "=== Downloading Latest Android Overlay APK ==="
gh release download v5.4.0 --pattern "*.apk" --dir "$HOME/storage/downloads/" --clobber || true

echo "Done! Install auren-overlay-v5.4.0.apk from your Android Downloads folder."

pip install --upgrade websockets pyserial
