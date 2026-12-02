#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_DIR"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Error: this setup script is for a Mac host." >&2
  exit 1
fi

for command in adb ollama python3 curl; do
  if ! command -v "$command" >/dev/null 2>&1; then
    echo "Missing required command: $command" >&2
    exit 1
  fi
done

PULL_MODELS=1
for arg in "$@"; do
  case "$arg" in
    --no-pull) PULL_MODELS=0 ;;
    --pull) PULL_MODELS=1 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

if ! curl -fsS --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  nohup env \
    OLLAMA_HOST=127.0.0.1:11434 \
    OLLAMA_NO_CLOUD=1 \
    OLLAMA_MAX_LOADED_MODELS=2 \
    OLLAMA_NUM_PARALLEL=1 \
    OLLAMA_KEEP_ALIVE=2m \
    ollama serve >"$HOME/.auren-ollama.log" 2>&1 &
  echo $! >"$HOME/.auren-ollama.pid"
  for attempt in {1..30}; do
    if curl -fsS --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
fi

if [[ "$PULL_MODELS" == "1" ]]; then
  ollama pull llama3.2:1b
  ollama pull qwen2.5-coder:3b
  ollama pull nomic-embed-text
fi

adb start-server
if ! adb devices | awk 'NR > 1 && $2 == "device" { found=1 } END { exit !found }'; then
  echo "No authorized ADB device found. Unlock the phone and accept USB debugging." >&2
  exit 1
fi

adb reverse tcp:8765 tcp:8765
adb reverse tcp:8766 tcp:8766

APK_PATH="${HOME}/Downloads/auren-overlay-v13.2.0.apk"
curl -fL \
  "https://github.com/KrypticKode007/a1b2c3/releases/download/v13.2.0/auren-overlay-v13.2.0.apk" \
  -o "$APK_PATH"
adb install -r "$APK_PATH"

nohup env \
  FAST_MODEL=llama3.2:1b \
  LLM_MODEL=llama3.2:1b \
  EMBED_MODEL=nomic-embed-text \
  LLM_PROVIDER=ollama \
  AUREN_ENABLE_VOICE_INTENTS=0 \
  .venv/bin/python -u auren_unified.py --server --no-voice --no-vision \
  >"$HOME/.auren-server.log" 2>&1 &
echo $! >"$HOME/.auren-server.pid"

echo "Auren server started on http://127.0.0.1:8765"
echo "ADB reverse ports: 8765 (HUD), 8766 (overlay WebSocket)"
echo "APK installed: $APK_PATH"
echo "Logs: ~/.auren-server.log, ~/.auren-ollama.log"
