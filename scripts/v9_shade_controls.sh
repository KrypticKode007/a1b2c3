#!/data/data/com.termux/files/usr/bin/bash
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
if command -v termux-notification >/dev/null 2>&1; then
  termux-notification --id 9090 --ongoing \
    --title "Auren v9.0 Organism" \
    --content "Autonomic Spinal & Dream Controls" \
    --button1 "BABBLE" --button1-action "bash $REPO_DIR/scripts/v9_control.sh babble" \
    --button2 "DREAM"  --button2-action "bash $REPO_DIR/scripts/v9_control.sh dream" \
    --button3 "VITALS" --button3-action "bash $REPO_DIR/scripts/v9_control.sh vitals"
  echo "Posted Auren v9.0 persistent controls to Android notification shade."
else
  echo "Install Termux:API app + 'pkg install termux-api' for shade buttons."
fi
