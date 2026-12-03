#!/usr/bin/env python3
"""Bidirectional Android/Termux mesh client: sends heartbeats and pulls Mac push notifications."""
import json
import os
import subprocess
import time
import urllib.request

DEFAULT_HOST = "127.0.0.1:8765"
HUB_URL = os.getenv("AUREN_HUB_URL", f"http://{DEFAULT_HOST}").rstrip("/")
MESH_TOKEN = os.getenv("AUREN_MESH_TOKEN", "")
NODE_ID = os.getenv("AUREN_NODE_ID", "android-termux-1")
DEVICE_NAME = os.getenv("AUREN_DEVICE_NAME", "Android-Overlay")
INTERVAL_SEC = float(os.getenv("AUREN_MESH_INTERVAL", "10.0"))

def read_termux_battery() -> float:
    try:
        out = subprocess.check_output(["termux-battery-status"], timeout=2.0, stderr=subprocess.DEVNULL)
        return float(json.loads(out.decode("utf-8")).get("percentage", 100.0))
    except Exception:
        return 100.0

def notify_android(title: str, body: str, speak: bool = False) -> None:
    try:
        subprocess.run(
            ["termux-notification", "--title", title, "--content", body],
            timeout=2.0,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass
    if speak:
        try:
            subprocess.run(
                ["termux-tts-speak", f"{title}. {body}"],
                timeout=4.0,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

def sync_cycle() -> dict:
    if not MESH_TOKEN:
        raise RuntimeError("AUREN_MESH_TOKEN is required.")
    headers = {"Content-Type": "application/json", "X-Auren-Mesh-Token": MESH_TOKEN}
    hb_req = urllib.request.Request(
        f"{HUB_URL}/api/mesh/heartbeat",
        data=json.dumps({
            "node_id": NODE_ID,
            "device_name": DEVICE_NAME,
            "battery_pct": read_termux_battery(),
            "capabilities": ["overlay", "mic", "notifications", "tts", "battery"],
        }).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(hb_req, timeout=5.0) as r:
        hb = json.loads(r.read().decode("utf-8"))

    pull_req = urllib.request.Request(f"{HUB_URL}/api/mesh/pull/{NODE_ID}", headers=headers, method="GET")
    with urllib.request.urlopen(pull_req, timeout=5.0) as r:
        pulled = json.loads(r.read().decode("utf-8"))

    messages = pulled.get("messages") or []
    for msg in messages:
        notify_android(msg.get("title", "Auren"), msg.get("body", ""), speak=bool(msg.get("speak", False)))
    return {"heartbeat": hb, "pulled": len(messages)}

if __name__ == "__main__":
    print(f"[Auren Mesh Client] Bidirectional sync active for {NODE_ID} -> {HUB_URL}")
    while True:
        try:
            res = sync_cycle()
            if res["pulled"]:
                print(f"[Auren Mesh Client] Delivered {res['pulled']} push notification(s)")
        except Exception as exc:
            print(f"[Auren Mesh Client] Retry in {INTERVAL_SEC}s ({exc})")
        time.sleep(INTERVAL_SEC)
