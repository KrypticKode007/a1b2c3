import shutil
import subprocess
import threading
import time
from dataclasses import dataclass, asdict
from typing import Any, Dict, List

@dataclass
class NexusTelemetry:
    synergy_score: float = 0.92
    last_cycle_ms: float = 0.0
    cycles_completed: int = 0
    adb_connected_devices: List[str] = None
    adb_tunnel_active: bool = False
    phone_battery_pct: float = 100.0
    last_clipboard_sync: str = ""
    last_gesture_command: str = "STOP (0.00)"
    last_executive_summary: str = "Omni-Nexus standing by for closed-loop execution."

    def __post_init__(self):
        if self.adb_connected_devices is None:
            self.adb_connected_devices = []

class Milestone11OmniNexus:
    """Fuses USB/ADB Phone Auto-Linking, Touch-Gesture Robotics Control, Daily Briefings, and Synergy Profiling."""

    def __init__(
        self,
        bus,
        inner_monologue=None,
        m4=None,
        mesh=None,
        thermal_guard=None,
        m7=None,
        ncc=None,
        bug_shield=None,
        voice_history=None,
    ):
        self.bus = bus
        self.inner_monologue = inner_monologue
        self.m4 = m4
        self.mesh = mesh
        self.thermal_guard = thermal_guard
        self.m7 = m7
        self.ncc = ncc
        self.bug_shield = bug_shield
        self.voice_history = voice_history

        self._lock = threading.Lock()
        self.state = NexusTelemetry()

    def auto_link_adb_phone(self, hud_port: int = 8765) -> Dict[str, Any]:
        adb_bin = shutil.which("adb")
        devices: List[str] = []
        tunnel_ok = False
        batt_pct = 100.0

        if adb_bin:
            try:
                out = subprocess.check_output([adb_bin, "devices"], timeout=2.5, stderr=subprocess.DEVNULL).decode("utf-8")
                for line in out.splitlines()[1:]:
                    parts = line.strip().split()
                    if len(parts) >= 2 and parts[1] == "device":
                        devices.append(parts[0])
            except Exception:
                devices = []

            if devices:
                serial = devices[0]
                try:
                    subprocess.run(
                        [adb_bin, "-s", serial, "reverse", f"tcp:{hud_port}", f"tcp:{hud_port}"],
                        timeout=2.5,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=True,
                    )
                    tunnel_ok = True
                except Exception:
                    tunnel_ok = False

                try:
                    batt_out = subprocess.check_output(
                        [adb_bin, "-s", serial, "shell", "dumpsys", "battery"],
                        timeout=2.5,
                        stderr=subprocess.DEVNULL,
                    ).decode("utf-8")
                    for b_line in batt_out.splitlines():
                        if "level:" in b_line:
                            batt_pct = float(b_line.split(":", 1)[1].strip())
                            break
                except Exception:
                    batt_pct = 100.0

                if self.mesh is not None:
                    self.mesh.register_heartbeat(
                        node_id=f"adb-{serial}",
                        device_name=f"Android-USB ({serial[:10]})",
                        battery_pct=batt_pct,
                        ip_addr="127.0.0.1-adb",
                        capabilities=["adb_reverse", "touch_pad", "clipboard", "notifications", "battery"],
                    )

                if batt_pct <= 20.0 and self.m7 is not None:
                    self.m7.queue_android_push(
                        title="Low Phone Battery Alert",
                        body=f"Connected Android battery is at {batt_pct:.0f}%.",
                        priority="high",
                    )

        with self._lock:
            self.state.adb_connected_devices = devices
            self.state.adb_tunnel_active = tunnel_ok
            self.state.phone_battery_pct = batt_pct
            snap = asdict(self.state)

        self.bus.publish("nexus.adb_linked", "milestone11", snap)
        return {
            "adb_available": bool(adb_bin),
            "devices": devices,
            "tunnel_active": tunnel_ok,
            "phone_battery_pct": batt_pct,
            "mesh_token": self.mesh.token if self.mesh is not None else "",
        }

    def sync_clipboard_note(self, text: str) -> Dict[str, Any]:
        clean = str(text or "").strip()[:500]
        with self._lock:
            self.state.last_clipboard_sync = clean
        if self.m7 is not None and clean:
            self.m7.queue_android_push(title="Mac Clipboard Handoff", body=clean, speak=False)
        self.bus.publish("nexus.clipboard_synced", "milestone11", {"text": clean})
        return {"status": "synced", "text": clean}

    def handle_touch_gesture(self, gesture: str, magnitude: float = 0.5) -> Dict[str, Any]:
        g = str(gesture or "").strip().lower()
        mag = max(0.0, min(1.0, float(magnitude)))

        if g in ("estop", "emergency_stop", "two_finger_tap"):
            if self.m4 is not None:
                with self.m4._lock:
                    self.m4.robotics.estop_active = True
                    self.m4.robotics.mode = "INHIBITED"
            with self._lock:
                self.state.last_gesture_command = "EMERGENCY_STOP (HALTED)"
            self.bus.publish("robotics.telemetry", "phone_touch", {"estop": True})
            return {"status": "ESTOP_ENGAGED", "command": "HALT", "velocity": 0.0, "turn_deg": 0.0}

        if g in ("release", "stop", "lift"):
            with self._lock:
                self.state.last_gesture_command = "DEADMAN_RELEASE (STOP 0.00)"
            self.bus.publish("robotics.gesture_cmd", "phone_touch", {"command": "STOP", "velocity": 0.0, "turn_deg": 0.0})
            return {"status": "STOPPED", "command": "STOP", "velocity": 0.0, "turn_deg": 0.0}

        rob_mode = self.m4.robotics.mode if self.m4 is not None else "INHIBITED"
        if rob_mode != "ACTIVE_READY":
            with self._lock:
                self.state.last_gesture_command = f"BLOCKED ({rob_mode})"
            return {
                "status": "BLOCKED_SAFETY",
                "reason": f"Robotics safety gate is {rob_mode} (clear E-Stop and confirm tilt_safe first)",
                "command": "INHIBITED",
            }

        if g == "slide_up":
            cmd_desc = f"DRIVE_FORWARD ({mag * 100:.0f}%)"
            out = {"status": "EXECUTED", "command": "DRIVE_FORWARD", "velocity": round(mag, 3), "turn_deg": 0.0}
        elif g == "slide_down":
            cmd_desc = f"DRIVE_REVERSE ({mag * 100:.0f}%)"
            out = {"status": "EXECUTED", "command": "DRIVE_REVERSE", "velocity": round(-mag, 3), "turn_deg": 0.0}
        elif g == "tap_once":
            cmd_desc = "TURN_LEFT (-15 deg)"
            out = {"status": "EXECUTED", "command": "TURN_LEFT", "velocity": 0.0, "turn_deg": -15.0}
        elif g == "tap_twice":
            cmd_desc = "TURN_RIGHT (+15 deg)"
            out = {"status": "EXECUTED", "command": "TURN_RIGHT", "velocity": 0.0, "turn_deg": 15.0}
        else:
            return {"status": "UNKNOWN_GESTURE", "gesture": g}

        with self._lock:
            self.state.last_gesture_command = cmd_desc
        self.bus.publish("robotics.gesture_cmd", "phone_touch", out)
        return out

    def generate_daily_briefing(self) -> Dict[str, Any]:
        turns = self.voice_history.recent_turns(limit=5) if self.voice_history is not None else []
        t_snap = self.thermal_guard.get_snapshot() if self.thermal_guard is not None else {}
        rob_mode = self.m4.robotics.mode if self.m4 is not None else "INHIBITED"
        briefing = (
            f"Daily Briefing: Mac thermal={t_snap.get('thermal_status', 'NOMINAL')}, "
            f"Mac battery={t_snap.get('battery_pct', 100):.0f}%, "
            f"Phone battery={self.state.phone_battery_pct:.0f}%, "
            f"Robotics={rob_mode}, Recent voice turns={len(turns)}."
        )
        if self.m7 is not None:
            self.m7.queue_android_push(title="Auren Daily Briefing", body=briefing, speak=False)
        self.bus.publish("nexus.daily_briefing", "milestone11", {"briefing": briefing})
        return {"briefing": briefing, "recent_turns_count": len(turns)}

    def run_executive_cycle(self, objective: str = "Full symbiotic status & alignment sweep") -> Dict[str, Any]:
        t0 = time.perf_counter()

        thermal_ok = True
        if self.thermal_guard is not None:
            t_snap = self.thermal_guard.evaluate_once()
            thermal_ok = not bool(t_snap.get("throttled", False))

        shield_ok = True
        if self.bug_shield is not None:
            shield_ok = bool(self.bug_shield.get_snapshot().get("passed", True))

        ncc_res = self.ncc.query_stimulus(objective) if self.ncc is not None else {}
        thought_entry = self.inner_monologue.step_once() if self.inner_monologue is not None else None
        mission_res = self.m7.run_next_mission() if self.m7 is not None else None

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        arousal = float(ncc_res.get("brainstem_arousal", 0.85))
        sync = float(ncc_res.get("claustrum_sync", 0.85))
        bonus = 0.05 if (thermal_ok and shield_ok) else -0.15
        synergy = max(0.0, min(1.0, round((arousal * 0.45) + (sync * 0.50) + bonus, 4)))

        summary = (
            f"Full Checkup in {elapsed_ms}ms | Synergy: {synergy * 100:.1f}% | "
            f"NCC Sync: {sync * 100:.1f}% | BugShield: {'GREEN' if shield_ok else 'ALERT'}"
        )

        with self._lock:
            self.state.synergy_score = synergy
            self.state.last_cycle_ms = elapsed_ms
            self.state.cycles_completed += 1
            self.state.last_executive_summary = summary
            snap = asdict(self.state)

        if self.m7 is not None and self.mesh is not None and self.mesh.get_snapshot().get("online_count", 0) > 0:
            self.m7.queue_android_push(title="Auren Full Checkup", body=summary, speak=False)

        self.bus.publish("nexus.executive_cycle", "milestone11", snap)
        return {
            "nexus": snap,
            "ncc": ncc_res,
            "thought": thought_entry,
            "mission": mission_res,
        }

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return asdict(self.state)
