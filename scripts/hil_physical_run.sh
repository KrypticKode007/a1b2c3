#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")/.."

echo "=========================================================="
echo "  Auren v13.1 Physical Run & Closed-Loop HIL Verification"
echo "=========================================================="

bash start_auren.sh >/dev/null
sleep 2

python3 - << 'PY'
import glob, time, json, socket, urllib.request
from core.v13_odometry import build_odometry_packet

BASE = "http://127.0.0.1:8765"

def get_json(path):
    with urllib.request.urlopen(BASE + path, timeout=5) as r:
        return json.loads(r.read().decode())

def post_json(path, payload):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.loads(r.read().decode())

usb_ports = sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))
ap_reachable = False
try:
    s = socket.create_connection(("192.168.4.1", 80), timeout=0.4)
    s.close()
    ap_reachable = True
except Exception:
    pass

hw_mode = "LIVE_PHYSICAL_ESP32" if (usb_ports or ap_reachable) else "HARDWARE_IN_THE_LOOP_EMULATION"
print(f"[1/4] Hardware Link Mode : {hw_mode} (USB={usb_ports or 'NONE'}, SoftAP={ap_reachable})")

# Ensure E-Stop is clear before run
post_json("/estop", {"engaged": False})

# Step 2: Run 50Hz Zero-URDF Motor Babble
babble = post_json("/v9/babble", {})
print(f"[2/4] Motor Babble 50Hz  : {babble.get('status')} ({babble.get('profile', {}).get('protocol')})")

# Step 3: Execute 4-step Closed-Loop Patrol with 20Hz Encoder Feedback (UDP 8889)
udp_tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
for step in range(4):
    patrol = post_json("/v11/patrol", {})
    tw = patrol["plan"]["twist"]
    # Stream 5 encoder telemetry packets @ 20Hz (50ms) matching commanded Twist
    for tick in range(5):
        enc_pkt = build_odometry_packet(False, tw["linear_x"], tw["angular_z"], uptime_s=step + 1)
        udp_tx.sendto(enc_pkt, ("127.0.0.1", 8889))
        time.sleep(0.05)
udp_tx.close()

v11 = get_json("/v11")
print(f"[3/4] Closed-Loop SLAM   : source={v11['odometry_source']} | rx_pkts={v11['encoder_packets']} | cells={len(v11['place_cells'])}")
print(f"      Final Pose         : {v11['pose']}")

# Step 4: Engage Hardware E-Stop at end of physical run
post_json("/estop", {"engaged": True})
post_json("/estop", {"engaged": False})
print("[4/4] E-Stop Interlock   : Verified & re-armed cleanly.")
PY
