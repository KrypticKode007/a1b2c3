import argparse, glob, json, time, urllib.request
import serial

def auto_detect_port() -> str:
    candidates = sorted(
        glob.glob("/dev/cu.usbserial*")
        + glob.glob("/dev/cu.usbmodem*")
        + glob.glob("/dev/cu.SLAB*")
        + glob.glob("/dev/cu.wchusbserial*")
    )
    if not candidates:
        raise RuntimeError("No ESP32 USB serial port found under /dev/cu.*")
    return candidates[0]

def post_telemetry(hud_url: str, payload: dict) -> None:
    armed = (not bool(payload.get("estop", True))) and bool(payload.get("tilt_safe", False))
    req = urllib.request.Request(
        f"{hud_url.rstrip('/')}/api/robotics/arm-sim",
        data=json.dumps({
            "armed": armed,
            "source": "esp32_usb_serial",
            "telemetry": payload,
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=2.0) as resp:
        resp.read()

def main() -> None:
    parser = argparse.ArgumentParser(description="Auren ESP32 USB Serial Telemetry Bridge")
    parser.add_argument("--port", default="", help="Serial device path (auto-detected if omitted)")
    parser.add_argument("--baud", type=int, default=115200, help="UART baud rate (default: 115200)")
    parser.add_argument("--hud", default="http://127.0.0.1:8765", help="Auren HUD base URL")
    args = parser.parse_args()

    port = args.port or auto_detect_port()
    print(f"[ESP32 Bridge] Connecting to {port} @ {args.baud} baud -> {args.hud}")

    with serial.Serial(port, args.baud, timeout=1.0) as ser:
        time.sleep(1.5)  # Allow ESP32 auto-reset on serial open to settle
        print("[ESP32 Bridge] Listening for JSON telemetry lines (Ctrl+C to stop)...")
        while True:
            raw = ser.readline().decode("utf-8", errors="replace").strip()
            if not raw:
                continue
            if raw.startswith("{") and raw.endswith("}"):
                try:
                    pkt = json.loads(raw)
                    post_telemetry(args.hud, pkt)
                    print(f"[TELEMETRY] {pkt}")
                except Exception as exc:
                    print(f"[WARN] Packet skipped ({exc}): {raw}")
            else:
                print(f"[ESP32 LOG] {raw}")

if __name__ == "__main__":
    main()
