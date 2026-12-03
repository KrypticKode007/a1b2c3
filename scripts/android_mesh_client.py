#!/usr/bin/env python3
"""Lightweight Android/Termux mesh heartbeat & telemetry sender for Auren."""
import json
import os
import subprocess
import time
import urllib.request

HUB_URL = os.getenv("AUREN_HUB_URL", "http://127.0.0.1:8765").rstrip("/")
MESH_TOKEN = os.getenv("AUREN_MESH_TOKEN", "")
NODE_ID = os.getenv("AUREN_NODE_ID", "android-termux-1")
DEVICE_NAME = os.getenv("AUREN_DEVICE_NAME", "Android-Overlay")
INTERVAL_SEC = float(os.getenv("AUREN_MESH_INTERVAL", "15.0"))

def read_termux_battery() -> float:
    try:
        out = subprocess.check_output(["termux-battery-status"], timeout=2.0, stderr=subprocess.DEVNULL)
        data = json.loads(out.decode("utf-8"))
        return float(data.get("percentage", 100.0))
    except Exception:
        return 100.0

def send_heartbeat() -> dict:
    if not MESH_TOKEN:
        raise RuntimeError("AUREN_MESH_TOKEN is required to authenticate with the Mac HUD.")
    payload = json.dumps({
        "node_id": NODE_ID,
        "device_name": DEVICE_NAME,
        "battery_pct": read_termux_battery(),
        "capabilities": ["overlay", "mic", "notifications", "battery"],
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{HUB_URL}/api/mesh/heartbeat",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-Auren-Mesh-Token": MESH_TOKEN,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5.0) as resp:
        return json.loads(resp.read().decode("utf-8"))

if __name__ == "__main__":
    print(f"[Auren Mesh Client] Connecting {NODE_ID} -> {HUB_URL}")
    while True:
        try:
            res = send_heartbeat()
            print(f"[Auren Mesh Client] Heartbeat OK: {res.get('status')}")
        except Exception as exc:
            print(f"[Auren Mesh Client] Retry in {INTERVAL_SEC}s ({exc})")
        time.sleep(INTERVAL_SEC)
