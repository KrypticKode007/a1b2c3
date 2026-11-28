import json
import pathlib
import time
from typing import Any, Dict, List

from core.builtin_forged_tools import dispatch_builtin_skill
from core.capability_forge import CapabilityForge
from core.omni_nervous_system import OmniNervousSystem
from core.ros2_wifi_bridge import broadcast_ros2_udp, format_ros2_twist_envelope
from core.semantic_memory import enrich_memories_with_semantics
from core.termux_sensor_bridge import read_device_tilt
from core.uart_bridge import build_motor_packet, find_serial_port, send_uart_frame
from core.vision_bridge import run_vision_scan
from core.voice_and_llm import ask_local_ollama, speak_text

LEDGER_PATH = pathlib.Path.home() / ".auren" / "temporal_ledger.json"


def load_temporal_ledger() -> List[Dict[str, Any]]:
    if not LEDGER_PATH.exists():
        return []
    try:
        data = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_temporal_ledger(memories: List[Dict[str, Any]]) -> None:
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    LEDGER_PATH.write_text(json.dumps(memories[-250:], indent=2), encoding="utf-8")


class AurenRuntime:
    def __init__(self, enable_voice: bool = True, enable_vision: bool = True, use_live_sensors: bool = True):
        self.enable_voice = enable_voice
        self.enable_vision = enable_vision
        self.use_live_sensors = use_live_sensors
        self.manual_estop = False
        self.nervous_system = OmniNervousSystem()
        self.forge = CapabilityForge()
        self.memories = load_temporal_ledger()
        self.last_ros2_packet: Dict[str, Any] = {}

    def set_manual_estop(self, engaged: bool) -> Dict[str, Any]:
        self.manual_estop = bool(engaged)
        pkt = build_motor_packet([], True) if self.manual_estop else build_motor_packet([], False)
        if self.manual_estop:
            send_uart_frame(pkt)
        return {"manual_estop": self.manual_estop, "uart_packet_hex": pkt.hex()}

    def process_cycle(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        obs = dict(payload)
        if self.use_live_sensors and "roll_deg" not in obs and "pitch_deg" not in obs:
            obs.update(read_device_tilt())

        text = str(obs.get("text", "")).strip()
        actions = obs.get("actions", [
            {"name": "conversational_reply", "before": 0.7, "during": 0.8, "after": 0.75, "cost": 0.05},
            {"name": "robotics_actuate", "before": 0.6, "during": 0.7, "after": 0.70, "cost": 0.10},
        ])
        forged: Dict[str, Any] = {"fn": None}
        skill_out = dispatch_builtin_skill(text)

        def jit_cb(goal: str) -> str:
            src = self.forge.synthesize_tool_source(goal)
            fn = self.forge.forge_and_load(goal, custom_source=src)
            if fn:
                forged["fn"] = fn
                return src
            return ""

        ranked_memories = enrich_memories_with_semantics(text, self.memories)
        state = self.nervous_system.tick(obs, actions, ranked_memories, jit_forge_callback=jit_cb)
        top_mem_texts = [m.get("text", "") for m in state.active_memories]

        estop_active = bool(state.estop_engaged or self.manual_estop)
        safe_cmd = list(0.0 for _ in state.actuator_command) if estop_active else state.actuator_command

        uart_port = find_serial_port()
        uart_pkt = build_motor_packet(safe_cmd, estop_active)
        uart_sent = send_uart_frame(uart_pkt, port=uart_port) if (safe_cmd or estop_active) else False

        ros2_env = format_ros2_twist_envelope(
            safe_cmd, estop_active, float(obs.get("roll_deg", 0.0)), float(obs.get("pitch_deg", 0.0))
        )
        self.last_ros2_packet = ros2_env
        ros2_sent = broadcast_ros2_udp(ros2_env)

        if estop_active:
            reply = "Safety interlock engaged. Actuators locked."
        elif any(k in text.lower() for k in ("look", "camera", "see", "vision snapshot")):
            vis = run_vision_scan(text or "Describe what you see.")
            reply = vis["caption"]
        elif skill_out:
            reply = f"[{skill_out.get('tool')}] {skill_out}"
        else:
            reply = ask_local_ollama(text, top_mem_texts)
            if text:
                self.memories.append({"text": text, "timestamps": [time.time()], "associative_weights": [0.35]})
                save_temporal_ledger(self.memories)

        speak_flag = bool(obs.get("speak", self.enable_voice))
        tts_spoken = speak_text(reply) if speak_flag else False

        return {
            "health_ok": state.health_ok,
            "estop_engaged": estop_active,
            "manual_estop": self.manual_estop,
            "selected_action": state.selected_action,
            "utility_score": round(state.utility_score, 4),
            "roll_deg": obs.get("roll_deg", 0.0),
            "pitch_deg": obs.get("pitch_deg", 0.0),
            "actuator_command": safe_cmd,
            "uart_port": uart_port or "none",
            "uart_packet_hex": uart_pkt.hex(),
            "uart_transmitted": uart_sent,
            "ros2_broadcast": ros2_sent,
            "top_memories": top_mem_texts,
            "reply": reply,
            "tts_spoken": tts_spoken,
            "forged_tool_output": (forged["fn"]({"text": text}) if forged["fn"] else None) or (skill_out or None),
        }
