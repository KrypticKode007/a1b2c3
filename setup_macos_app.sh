#!/usr/bin/env bash
set -euo pipefail

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Error: setup_macos_app.sh must be run on macOS." >&2
  exit 1
fi

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON="${PYTHON:-python3}"

if [[ -x "$REPO_DIR/scripts/install_git_hooks.sh" ]]; then
  "$REPO_DIR/scripts/install_git_hooks.sh"
else
  echo "Error: Git approval hook installer is missing or not executable." >&2
  exit 1
fi

if ! "$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
  echo "Error: Python 3.10 or newer is required." >&2
  exit 1
fi

"$PYTHON" -m venv "$REPO_DIR/.venv"
"$REPO_DIR/.venv/bin/python" -m pip install --upgrade pip
"$REPO_DIR/.venv/bin/python" -m pip install -r "$REPO_DIR/requirements.txt"

if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama is not installed. Install it from https://ollama.com, then run:"
  echo "  ollama pull llama3.2:1b"
  echo "  ollama pull qwen2.5-coder:3b"
else
  echo "Ensure these local models are available:"
  echo "  ollama pull llama3.2:1b"
  echo "  ollama pull qwen2.5-coder:3b"
fi

APP_DIR="/Applications/Auren.app"
if [[ ! -w "/Applications" ]]; then
  APP_DIR="$HOME/Applications/Auren.app"
fi
mkdir -p "$APP_DIR/Contents/MacOS"
cat > "$APP_DIR/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>AurenLauncher</string>
<key>CFBundleIdentifier</key><string>com.kryptickode007.auren</string>
<key>CFBundleName</key><string>Auren</string>
<key>CFBundleVersion</key><string>0.1.0</string>
<key>CFBundlePackageType</key><string>APPL</string>
</dict></plist>
PLIST
{
  printf '#!/usr/bin/env bash\n'
  printf 'REPO_DIR=%q\n' "$REPO_DIR"
  cat <<'LAUNCHER'
if [[ ! -x "$REPO_DIR/Launch_Auren.command" ]]; then
  osascript -e 'display alert "Auren launcher was not found in the repository."'
  exit 1
fi
open "$REPO_DIR/Launch_Auren.command"
LAUNCHER
} > "$APP_DIR/Contents/MacOS/AurenLauncher"
chmod +x "$APP_DIR/Contents/MacOS/AurenLauncher"

echo "Installed Auren app at: $APP_DIR"
echo "The app no longer auto-pulls code or installs a background sync job."
