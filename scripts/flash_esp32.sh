#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")/.."

SKETCH="firmware/auren_uart_receiver.ino"
FQBN="esp32:esp32:esp32"
PORT="$(ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null | head -n 1 || true)"

echo "=== Auren v11.0 ESP32-WROOM-32 Spinal Flasher ==="
echo "Sketch : $SKETCH"
echo "Board  : $FQBN"
echo "Port   : ${PORT:-NONE DETECTED}"

if command -v arduino-cli >/dev/null 2>&1 && [ -n "$PORT" ]; then
  arduino-cli compile --fqbn "$FQBN" "$SKETCH"
  arduino-cli upload -p "$PORT" --fqbn "$FQBN" "$SKETCH"
  echo "Flash complete! Reset ESP32 and connect Wi-Fi to Auren-Spinal-AP."
else
  echo ""
  echo "To flash from Laptop/Desktop Arduino IDE (or after installing arduino-cli):"
  echo "  1. Select Board: 'ESP32 Dev Module' (Upload Speed: 921600)"
  echo "  2. Open: $SKETCH"
  echo "  3. Click Upload (hold BOOT button on ESP32 if 'Connecting...' stalls)"
fi
