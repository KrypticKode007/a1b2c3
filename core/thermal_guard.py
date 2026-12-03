import os
import re
import subprocess
import threading
import time
from dataclasses import dataclass, asdict
from typing import Any, Dict, Optional

@dataclass
class ThermalPowerState:
    thermal_level: int = 0
    thermal_status: str = "NOMINAL"
    load_1m: float = 0.0
    battery_pct: float = 100.0
    on_ac_power: bool = True
    throttled: bool = False
    sleep_inhibited: bool = False
    last_checked: float = 0.0

class ThermalPowerGuard:
    """Monitors macOS thermal pressure, CPU load, and battery to prevent overheating and unexpected shutdowns."""

    def __init__(
        self,
        bus,
        inner_monologue=None,
        check_interval_sec: float = 10.0,
        load_warn_threshold: float = 4.5,
        battery_floor_pct: float = 15.0,
        prevent_idle_sleep: bool = True,
    ):
        self.bus = bus
        self.inner_monologue = inner_monologue
        self.check_interval_sec = check_interval_sec
        self.load_warn_threshold = load_warn_threshold
        self.battery_floor_pct = battery_floor_pct
        self.prevent_idle_sleep = prevent_idle_sleep

        self.state = ThermalPowerState()
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._caffeinate_proc: Optional[subprocess.Popen] = None

    def _probe_macos_sensors(self) -> Dict[str, Any]:
        try:
            load_1m = os.getloadavg()[0]
        except OSError:
            load_1m = 0.0

        thermal_level = 0
        try:
            out = subprocess.check_output(
                ["sysctl", "-n", "machdep.xcpm.cpu_thermal_level"],
                timeout=1.0,
                stderr=subprocess.DEVNULL,
            ).decode().strip()
            thermal_level = int(out)
        except Exception:
            thermal_level = 0

        battery_pct = 100.0
        on_ac_power = True
        try:
            pm = subprocess.check_output(["pmset", "-g", "batt"], timeout=1.0, stderr=subprocess.DEVNULL).decode()
            on_ac_power = "AC Power" in pm
            m = re.search(r"(\d+)%", pm)
            if m:
                battery_pct = float(m.group(1))
        except Exception:
            pass

        return {
            "load_1m": round(load_1m, 2),
            "thermal_level": thermal_level,
            "battery_pct": battery_pct,
            "on_ac_power": on_ac_power,
        }

    def evaluate_once(self, override_metrics: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        metrics = override_metrics if override_metrics is not None else self._probe_macos_sensors()
        load_1m = float(metrics.get("load_1m", 0.0))
        thermal_level = int(metrics.get("thermal_level", 0))
        battery_pct = float(metrics.get("battery_pct", 100.0))
        on_ac_power = bool(metrics.get("on_ac_power", True))

        low_battery = (not on_ac_power) and (battery_pct <= self.battery_floor_pct)
        hot_or_heavy = (thermal_level >= 1) or (load_1m >= self.load_warn_threshold)
        should_throttle = low_battery or hot_or_heavy

        if thermal_level >= 2 or low_battery:
            status = "CRITICAL_THROTTLE"
        elif should_throttle:
            status = "ELEVATED_THROTTLE"
        else:
            status = "NOMINAL"

        with self._lock:
            self.state.thermal_level = thermal_level
            self.state.thermal_status = status
            self.state.load_1m = load_1m
            self.state.battery_pct = battery_pct
            self.state.on_ac_power = on_ac_power
            self.state.throttled = should_throttle
            self.state.last_checked = time.time()
            snap = asdict(self.state)

        if self.inner_monologue is not None:
            if status == "CRITICAL_THROTTLE":
                self.inner_monologue.set_foreground_busy(True)
            elif status == "ELEVATED_THROTTLE":
                self.inner_monologue.interval_sec = 60.0
                self.inner_monologue.set_foreground_busy(False)
            else:
                self.inner_monologue.interval_sec = 20.0
                self.inner_monologue.set_foreground_busy(False)

        if should_throttle:
            self.bus.publish("system.thermal_throttle", "thermal_guard", snap)
        return snap

    def start(self) -> None:
        if "PYTEST_CURRENT_TEST" in os.environ and os.getenv("AUREN_TEST_THERMAL") != "1":
            return
        if self._thread and self._thread.is_alive():
            return
        if self.prevent_idle_sleep and self._caffeinate_proc is None:
            try:
                self._caffeinate_proc = subprocess.Popen(
                    ["caffeinate", "-i", "-w", str(os.getpid())],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                with self._lock:
                    self.state.sleep_inhibited = True
            except Exception:
                pass
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, name="AurenThermalGuard", daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        while not self._stop_event.wait(self.check_interval_sec):
            try:
                self.evaluate_once()
            except Exception:
                pass

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        if self._caffeinate_proc is not None:
            try:
                self._caffeinate_proc.terminate()
                self._caffeinate_proc.wait(timeout=1.0)
            except Exception:
                pass
            self._caffeinate_proc = None
            with self._lock:
                self.state.sleep_inhibited = False

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return asdict(self.state)
