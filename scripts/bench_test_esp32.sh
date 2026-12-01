#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")/.."

echo "=========================================================="
echo "  Auren v12.1 ESP32-WROOM-32 + TB6612FNG Bench Wizard"
echo "=========================================================="

USB_PORT="$(ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null | head -n 1 || true)"
if [ -n "$USB_PORT" ]; then
  echo "[1/3] USB-OTG ESP32 detected at: $USB_PORT"
  bash scripts/flash_esp32.sh
else
  echo "[1/3] No USB-OTG serial device detected (checking Wireless SoftAP 192.168.4.1)..."
  bash scripts/flash_esp32.sh
fi

echo ""
echo "[2/3] Checking Spinal Link Transport (USB-OTG + Wi-Fi UDP 192.168.4.1:8888)..."
python3 - << 'PY'
import time
from core.v9_hardware_bridge import DualSpinalLink
from core.motor_babbler import build_v8_watchdog_packet

link = DualSpinalLink()
print(f"      Active Serial Port : {link.port or 'NONE (using Wi-Fi UDP 192.168.4.1:8888)'}")
print("      Sending 50Hz COBS forward test pulse (0.5s) -> watch ESP32 GPIO 2 LED & wheels...")
pkt = build_v8_watchdog_packet(False, 0.25, 0.0)
for _ in range(25):
    link.send_cobs(pkt)
    time.sleep(0.02)

print("      Triggering hardware E-Stop -> TB6612FNG STBY (GPIO 13) must drop to 0V...")
link.trigger_estop()
print("[3/3] Bench pulse & E-Stop interlock sequence complete!")
PY
