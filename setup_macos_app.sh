#!/usr/bin/env bash
set -e
if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Error: setup_macos_app.sh must be run on macOS."
  exit 1
fi
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
pip3 install --user opencv-python openai SpeechRecognition openai-whisper pyaudio rumps fastapi uvicorn websockets aiohttp numpy sounddevice torch pytest pypdf python-docx pywebview >/dev/null 2>&1 || true
APP_DIR="/Applications/Auren.app"
[ ! -w "/Applications" ] && APP_DIR="$HOME/Applications/Auren.app"
mkdir -p "$APP_DIR/Contents/MacOS"
printf "%s\n" "<?xml version=\"1.0\" encoding=\"UTF-8\"?>" "<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">" "<plist version=\"1.0\"><dict>" "<key>CFBundleExecutable</key><string>AurenLauncher</string>" "<key>CFBundleIdentifier</key><string>com.kryptickode007.auren</string>" "<key>CFBundleName</key><string>Auren</string>" "<key>CFBundleVersion</key><string>5.3</string>" "<key>CFBundlePackageType</key><string>APPL</string>" "</dict></plist>" > "$APP_DIR/Contents/Info.plist"
printf "#!/usr/bin/env bash\nosascript -e \"tell application \\\"Terminal\\\" to do script \\\"cd '$REPO_DIR' && git pull origin main --rebase --autostash >/dev/null 2>&1 || true; python3 auren_unified.py\\\"\"\nosascript -e \"tell application \\\"Terminal\\\" to activate\"\n" > "$APP_DIR/Contents/MacOS/AurenLauncher"
chmod +x "$APP_DIR/Contents/MacOS/AurenLauncher"
PLIST="$HOME/Library/LaunchAgents/com.kryptickode007.auren.sync.plist"
mkdir -p "$HOME/Library/LaunchAgents"
printf "%s\n" "<?xml version=\"1.0\" encoding=\"UTF-8\"?>" "<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">" "<plist version=\"1.0\"><dict>" "<key>Label</key><string>com.kryptickode007.auren.sync</string>" "<key>ProgramArguments</key><array><string>/usr/bin/git</string><string>-C</string><string>$REPO_DIR</string><string>pull</string><string>origin</string><string>main</string></array>" "<key>StartInterval</key><integer>300</integer>" "<key>RunAtLoad</key><true/>" "</dict></plist>" > "$PLIST"
launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
echo "Installed Spotlight app: $APP_DIR"
echo "Installed 5-min GitHub auto-sync daemon: $PLIST"
