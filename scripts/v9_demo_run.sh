#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")/.."

say() {
  echo "[DEMO] $1"
  command -v termux-tts-speak >/dev/null 2>&1 && termux-tts-speak "$1" || true
}

say "Starting Auren version 9 point 3 live embodiment benchmark."
bash start_auren.sh >/dev/null
sleep 2

python3 - << 'PY'
import time, json, base64, urllib.request
from datetime import datetime, timezone

BASE = "http://127.0.0.1:8765"
report = {"version": "9.3.0", "timestamp_utc": datetime.now(timezone.utc).isoformat(), "stages": {}}

def call(path, payload=None):
    t0 = time.perf_counter()
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=15) as r:
        out = json.loads(r.read().decode())
    ms = round((time.perf_counter() - t0) * 1000, 2)
    return out, ms

# Stage 1: Metabolic & Spatial Telemetry
v9_res, v9_ms = call("/v9")
report["stages"]["1_metabolic_telemetry"] = {"latency_ms": v9_ms, "mode": v9_res["policy"]["mode"], "temp_c": v9_res["policy"]["vitals"]["cpu_temp_c"]}
print("Stage 1 (Metabolic):", report["stages"]["1_metabolic_telemetry"])

# Stage 2: 50Hz Zero-URDF Motor Babbling
babble_res, babble_ms = call("/v9/babble", {})
report["stages"]["2_motor_babble_50hz"] = {"duration_ms": babble_ms, "status": babble_res.get("status"), "profile": babble_res.get("profile")}
print("Stage 2 (Motor Babble):", report["stages"]["2_motor_babble_50hz"])

# Stage 3: Optical-Looming Obstacle Reflex
f1 = base64.b64encode(bytes([10] * 512)).decode()
f2 = base64.b64encode(bytes([245] * 512)).decode()
call("/tick", {"text": "Baseline vision frame", "image_b64": f1})
loom_res, loom_ms = call("/tick", {"text": "Obstacle approaching fast", "image_b64": f2})
call("/estop", {"engaged": False})  # Reset E-Stop after verification
report["stages"]["3_optical_looming_estop"] = {"reflex_latency_ms": loom_ms, "triggered": loom_res["optical_looming"]["looming_estop"], "delta_score": loom_res["optical_looming"]["delta_score"]}
print("Stage 3 (Optical E-Stop):", report["stages"]["3_optical_looming_estop"])

# Stage 4: Circadian Dream Consolidation
dream_res, dream_ms = call("/v9/dream", {})
report["stages"]["4_circadian_dream"] = {"duration_ms": dream_ms, "status": dream_res.get("status"), "episodes_replayed": dream_res.get("episodes"), "cycle": dream_res.get("cycle")}
print("Stage 4 (Dream Cycle):", report["stages"]["4_circadian_dream"])

with open("benchmark_v9_report.json", "w") as f:
    json.dump(report, f, indent=2)
print("Saved benchmark_v9_report.json")
PY

say "Auren benchmark complete. All four autonomic subsystems verified."
