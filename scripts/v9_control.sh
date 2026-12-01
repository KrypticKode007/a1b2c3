#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")/.."

case "${1:-status}" in
  dream)
    python3 -m core.dream_consolidator
    ;;
  babble)
    python3 -m core.motor_babbler
    ;;
  vitals)
    python3 -m core.metabolic_governor
    ;;
  slam)
    python3 -m core.parasitic_slam
    ;;
  status|*)
    echo "=== METABOLIC VITALS ==="
    python3 -m core.metabolic_governor
    echo "=== SPATIAL & MIRROR STATE ==="
    python3 -m core.parasitic_slam
    ;;
esac
