import time
from typing import Any
from core.motor_babbler import MotorBabbler, build_v8_watchdog_packet
from core.dream_consolidator import DreamConsolidator
from core.metabolic_governor import MetabolicGovernor


def is_embodiment_intent_candidate(text: str) -> bool:
    lowered = (text or "").strip().lower()
    phrases = (
        "emergency stop", "e-stop", "estop", "halt", "freeze", "stop moving", "abort",
        "clear estop", "clear stop", "disengage stop", "reset stop", "resume drive",
        "dream now", "go to sleep", "consolidate memory", "sleep cycle", "autopilot",
        "babble", "calibrate motor", "self calibrate", "explore", "curiosity", "scout",
        "patrol", "waypoint", "track target", "follow me", "visual track",
    )
    return any(phrase in lowered for phrase in phrases)


def route_embodiment_intent(
    text: str,
    runtime: Any,
    slam: Any,
    swarm: Any,
    tracker: Any,
    spinal_link_cls: Any,
    tilt_fn: Any,
    allow_voice_intents: bool = True,
) -> dict | None:
    """Detects explicit embodiment commands and executes them when enabled."""
    t = (text or "").strip().lower()
    if not t:
        return None

    # 1. Immediate Safety E-Stop (highest priority)
    if any(k in t for k in ("emergency stop", "e-stop", "estop", "halt", "freeze", "stop moving", "abort")):
        spinal_link_cls().trigger_estop()
        tracker.stop_autopilot()
        res = runtime.set_manual_estop(True)
        return {"intent": "ESTOP", "spoken_ack": "Emergency stop engaged. Motors locked.", "data": res}

    if not allow_voice_intents and is_embodiment_intent_candidate(t):
        return {
            "intent": "INTENT_DISABLED",
            "spoken_ack": "Voice actions are disabled. Set AUREN_ENABLE_VOICE_INTENTS=1 to enable them.",
            "data": {"status": "disabled"},
        }

    # 2. Clear E-Stop / Resume
    if any(k in t for k in ("clear estop", "clear stop", "disengage stop", "reset stop", "resume drive")):
        res = runtime.set_manual_estop(False)
        return {"intent": "CLEAR_ESTOP", "spoken_ack": "Emergency stop cleared. Drive systems armed.", "data": res}

    # 3. Circadian Dream Consolidation
    if any(k in t for k in ("dream now", "go to sleep", "consolidate memory", "sleep cycle")):
        res = DreamConsolidator().run_sleep_cycle()
        return {"intent": "DREAM", "spoken_ack": f"Dream consolidation complete. Cycle {res.get('cycle')}.", "data": res}

    # Block motor actions if E-Stop is active
    if runtime.manual_estop:
        if any(k in t for k in ("patrol", "autopilot", "explore", "babble", "track", "follow")):
            return {"intent": "BLOCKED_ESTOP", "spoken_ack": "Cannot move while emergency stop is engaged.", "data": {"status": "blocked_by_estop"}}
        return None

    autopilot_shutdown = "autopilot" in t and any(
        phrase in t for phrase in ("stop", "off", "disable", "cancel")
    )
    motion_requested = not autopilot_shutdown and any(
        phrase in t
        for phrase in ("autopilot", "babble", "calibrate motor", "self calibrate", "explore", "curiosity", "scout", "patrol", "waypoint", "track target", "follow me", "visual track")
    )
    if motion_requested:
        if not getattr(runtime, "use_live_sensors", False):
            status = {"ready": False, "reason": "live_sensors_disabled"}
        else:
            safety_check = getattr(runtime, "hardware_safety_status", None)
            status = safety_check() if callable(safety_check) else {"ready": False, "reason": "sensor_status_unavailable"}
        if not status["ready"]:
            return {
                "intent": "HARDWARE_INTERLOCK",
                "spoken_ack": "Movement blocked: live tilt sensing is unavailable or unsafe.",
                "data": status,
            }

    # 4. Autopilot Engage / Disengage
    if "autopilot" in t:
        if any(k in t for k in ("stop", "off", "disable", "cancel")):
            res = tracker.stop_autopilot()
            return {"intent": "AUTOPILOT_OFF", "spoken_ack": "Autopilot disengaged.", "data": res}
        link = spinal_link_cls()
        res = tracker.start_autopilot(
            slam=slam,
            send_cobs_fn=link.send_cobs,
            is_estopped_fn=lambda: runtime.manual_estop,
            policy_fn=lambda: MetabolicGovernor().evaluate_policy(),
            dream_fn=lambda: DreamConsolidator().run_sleep_cycle(),
        )
        return {"intent": "AUTOPILOT_ON", "spoken_ack": "Hands-free autopilot engaged.", "data": res}

    # 5. Zero-URDF Motor Babble Calibration
    if any(k in t for k in ("babble", "calibrate motor", "self calibrate")):
        link = spinal_link_cls()
        tilt = tilt_fn()
        res = MotorBabbler(
            link.send_cobs,
            lambda: {"ax": tilt.get("pitch_deg", 0.0) * 0.17, "ay": tilt.get("roll_deg", 0.0) * 0.17, "az": 9.81, "gz": 0.0},
        ).run_babble_sequence()
        return {"intent": "BABBLE", "spoken_ack": f"Motor calibration {res.get('status')}.", "data": res}

    # 6. Curiosity Frontier Exploration
    if any(k in t for k in ("explore", "curiosity", "scout")):
        frontier = swarm.plan_curiosity_frontier(slam)
        tw = frontier["suggested_twist"]
        link = spinal_link_cls()
        pkt = build_v8_watchdog_packet(False, tw["linear_x"], tw["angular_z"])
        for _ in range(10):
            link.send_cobs(pkt)
            time.sleep(0.02)
        link.send_cobs(build_v8_watchdog_packet(False, 0.0, 0.0))
        cell = slam.step_dead_reckoning(tw["linear_x"], tw["angular_z"], 0.20)
        slam.save_map()
        return {"intent": "EXPLORE", "spoken_ack": f"Exploring frontier {frontier['target_cell']}.", "data": {"active_cell": cell, "frontier": frontier}}

    # 7. Waypoint Patrol Step
    if any(k in t for k in ("patrol", "waypoint")):
        plan = tracker.step_patrol(slam)
        tw = plan["twist"]
        link = spinal_link_cls()
        pkt = build_v8_watchdog_packet(False, tw["linear_x"], tw["angular_z"])
        for _ in range(10):
            link.send_cobs(pkt)
            time.sleep(0.02)
        link.send_cobs(build_v8_watchdog_packet(False, 0.0, 0.0))
        cell = slam.step_dead_reckoning(tw["linear_x"], tw["angular_z"], 0.20)
        slam.save_map()
        return {"intent": "PATROL", "spoken_ack": f"Advancing to waypoint {plan['waypoint_idx'] + 1}.", "data": {"active_cell": cell, "plan": plan}}

    # 8. Visual Target Tracking
    if any(k in t for k in ("track target", "follow me", "visual track")):
        plan = tracker.compute_visual_tracking(b"voice_triggered_visual_tracking_buffer_0123456789abcdef")
        tw = plan["twist"]
        link = spinal_link_cls()
        pkt = build_v8_watchdog_packet(False, tw["linear_x"], tw["angular_z"])
        for _ in range(10):
            link.send_cobs(pkt)
            time.sleep(0.02)
        link.send_cobs(build_v8_watchdog_packet(False, 0.0, 0.0))
        return {"intent": "TRACK", "spoken_ack": "Visual target tracking pulse executed.", "data": plan}

    return None
