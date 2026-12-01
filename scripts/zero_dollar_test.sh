#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")/.."

say() {
  echo "[FIELD-TEST] $1"
  command -v termux-tts-speak >/dev/null 2>&1 && termux-tts-speak "$1" || true
}

pkill -f core.overlay_bridge 2>/dev/null || true
nohup python3 -u -m core.overlay_bridge --host 0.0.0.0 > auren_bridge.log 2>&1 &
sleep 2

say "Auren live sensor mode active. Open http://127.0.0.1:8765 in your phone browser now."
echo ""
echo "=========================================================="
echo "  AUREN \$0 PHYSICAL FIELD TEST CHECKLIST"
echo "  Open in Chrome/Browser: http://127.0.0.1:8765"
echo "=========================================================="
echo "1. TILT SAFETY TEST:"
echo "   Hold your phone flat, then tilt it sideways past 35 degrees."
echo "   -> Verify Roll/Pitch updates live and E-Stop locks automatically."
echo ""
echo "2. OPTICAL OBSTACLE E-STOP TEST:"
echo "   Tap 'EMERGENCY STOP' to reset, then tap 'Live Cam'."
echo "   Wave your hand quickly across the rear camera lens."
echo "   -> Verify Auren detects optical looming and triggers E-Stop."
echo ""
echo "3. 2D SLAM ROOM WALK / ROLLING CHAIR TEST:"
echo "   Reset E-Stop, tap 'Patrol' or 'Autopilot', and walk or roll"
echo "   around your room holding the phone flat at waist height."
echo "   -> Watch green Place Cells appear on the 2D SLAM Map canvas."
echo ""
echo "4. CHARGING DREAM CONSOLIDATION TEST:"
echo "   Plug your phone into a wall charger and tap 'Dream' (or say"
echo "   'Auren, dream now') to consolidate your run into Ollama."
echo "=========================================================="
