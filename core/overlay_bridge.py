import argparse
import base64
import json
import os
import shutil
import subprocess
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

from core.runtime import AurenRuntime
from core.termux_sensor_bridge import read_device_tilt
from core.uart_bridge import find_serial_port
from core.dream_consolidator import DreamConsolidator
from core.metabolic_governor import MetabolicGovernor
from core.parasitic_slam import ParasiticSpatialMirror
from core.motor_babbler import MotorBabbler, build_v8_watchdog_packet
from core.v9_hardware_bridge import DualSpinalLink
from core.episodic_logger import log_interaction_episode
from core.v10_swarm_curiosity import SwarmCuriosityEngine, SWARM_PORT
from core.v11_patrol_tracker import VisualPatrolTracker
from core.voice_intent_router import route_embodiment_intent
from core.v13_odometry import ClosedLoopOdometryEngine


HUD_HTML = """<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  body { margin:0; background:#0c0e14; color:#ffd54f; font-family:monospace; padding:10px; }
  .orb { width:68px; height:68px; margin:4px auto; border-radius:50%;
         background:radial-gradient(circle,#ffd54f 10%,#ff6f00 60%,#0c0e14 95%);
         box-shadow:0 0 22px #ffd54f88; transition:transform 0.15s; }
  .estop { background:radial-gradient(circle,#ff5252 15%,#b71c1c 70%,#0c0e14 95%) !important;
           box-shadow:0 0 28px #ff5252aa !important; }
  .card { background:#151924; border:1px solid #ffd54f44; border-radius:9px; padding:7px; margin-top:6px; font-size:11px; }
  .row { display:flex; gap:4px; margin-top:6px; }
  input { flex:1; background:#1a1f2e; color:#fff; border:1px solid #ffd54f66; border-radius:6px; padding:6px; font-size:12px; }
  button { background:#ffd54f; color:#0c0e14; border:none; border-radius:6px; padding:6px 8px; font-weight:bold; font-size:11px; }
  .estop-btn { width:100%; margin-top:6px; background:#d32f2f; color:#fff; padding:8px; font-size:12px; }
  .estop-armed { background:#2e7d32 !important; }
</style>
</head>
<body>
  <div id="orb" class="orb"></div>
  <div id="status" class="card">Connecting to Auren Core...</div>
  <button id="estopBtn" class="estop-btn" onclick="toggleEstop()">EMERGENCY STOP</button>
  <div class="row">
    <input id="cmd" placeholder="Ask or speak to Auren..." />
    <button onclick="startMic()">Mic</button>
    <button onclick="scanVision()">Cam</button>
    <button onclick="sendTick()">Send</button>
    <button style="background:#4fc3f7;" onclick="sendTick(true)">Forge</button>
    <button style="background:#69f0ae;" onclick="triggerV9('/v9/babble','Babbling 50Hz...')">Babble</button>
    <button style="background:#b388ff;" onclick="triggerV9('/v9/dream','Dreaming...')">Dream</button>
    <button style="background:#ffab40;" onclick="triggerV9('/v10/explore','Exploring frontier...')">Explore</button>
    <button style="background:#40c4ff;" onclick="triggerV9('/v11/patrol','Patrolling waypoint...')">Patrol</button>
    <button style="background:#ea80fc;" onclick="triggerV9('/v11/track','Tracking target...')">Track</button>
    <button style="background:#ff5252;color:#fff;" onclick="triggerV9('/v11/autopilot','Toggling Autopilot...')">Autopilot</button>
    <button id="liveCamBtn" style="background:#00e5ff;" onclick="toggleLiveCam()">Live Cam</button>
  </div>
  <div id="v9card" class="card" style="border-color:#69f0ae66;color:#b9f6ca;">v9.0 Autonomic: initializing...</div>
  <div class="card" style="border-color:#40c4ff66;text-align:center;">
    <div style="color:#40c4ff;margin-bottom:4px;">LIVE CAMERAX FEED &amp; 2D HIPPOCAMPAL MAP</div>
    <video id="camView" autoplay playsinline muted style="display:none;width:100%;max-width:320px;height:150px;object-fit:cover;border:1px solid #00e5ff66;border-radius:6px;margin-bottom:6px;background:#000;"></video>
    <canvas id="slamMap" width="280" height="170" style="background:#0a0d12;border:1px solid #40c4ff44;border-radius:6px;width:100%;max-width:320px;"></canvas>
  </div>
  <div class="card"><label><input type="checkbox" id="tts" checked> Voice Output (TTS)</label></div>
  <div id="reply" class="card">Auren standing by.</div>
  <div id="robo" class="card">UART: scanning | ROS2 Wi-Fi: UDP 8766</div>
  <div id="forge" class="card" style="display:none;border-color:#4fc3f7;color:#81d4fa;"></div>
<script>
let manualEstop = false;
let liveRoll = 0.0;
let livePitch = 0.0;
let browserTiltActive = false;

window.addEventListener('deviceorientation', (e) => {
  if (e.gamma !== null && e.beta !== null) {
    liveRoll = Number(e.gamma.toFixed(1));
    livePitch = Number(e.beta.toFixed(1));
    browserTiltActive = true;
  }
});

async function pollStatus(){
  try{
    const r = await fetch('/status'); const d = await r.json();
    manualEstop = !!d.manual_estop;
    updateEstopUI(manualEstop);
    const roll = browserTiltActive ? liveRoll : d.tilt.roll_deg;
    const pitch = browserTiltActive ? livePitch : d.tilt.pitch_deg;
    const interlock = d.physical_output_inhibited ? ` | OUTPUTS INHIBITED: ${d.interlock_reason}` : '';
    document.getElementById('status').innerText =
      `ONLINE | Roll: ${roll}° Pitch: ${pitch}° | UART: ${d.uart_port}${interlock}`;
    const r9 = await fetch('/v9'); const d9 = await r9.json();
    document.getElementById('v9card').innerText =
      `v9.0 ${d9.policy.mode} | Temp: ${d9.policy.vitals.cpu_temp_c}°C | Cortisol: ${d9.policy.cortisol} | Cell: ${d9.place_cell}`;
  }catch(e){ document.getElementById('status').innerText = 'Bridge offline'; }
}
function updateEstopUI(locked){
  const btn = document.getElementById('estopBtn');
  const orb = document.getElementById('orb');
  if(locked){
    orb.classList.add('estop'); btn.classList.add('estop-armed');
    btn.innerText = 'E-STOP ENGAGED (TAP TO RESET)';
  } else {
    orb.classList.remove('estop'); btn.classList.remove('estop-armed');
    btn.innerText = 'EMERGENCY STOP';
  }
}
async function toggleEstop(){
  manualEstop = !manualEstop;
  const r = await fetch('/estop',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({engaged:manualEstop})});
  const d = await r.json();
  updateEstopUI(d.manual_estop);
  document.getElementById('robo').innerText = `E-Stop: ${d.manual_estop} | COBS: ${d.uart_packet_hex}`;
}
async function scanVision(){
  const rep = document.getElementById('reply');
  if(!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia){
    document.getElementById('cmd').value = 'Vision snapshot';
    return sendTick();
  }
  try{
    rep.innerText = 'Capturing camera frame...';
    const cam = await navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'}});
    const vid = document.createElement('video');
    vid.srcObject = cam; await vid.play();
    const sc = document.createElement('canvas'); sc.width = 320; sc.height = 240;
    sc.getContext('2d').drawImage(vid, 0, 0, 320, 240);
    cam.getTracks().forEach(t => t.stop());
    const b64 = sc.toDataURL('image/jpeg', 0.7);
    const txt = document.getElementById('cmd').value || 'Vision snapshot';
    const r = await fetch('/tick',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({text:txt,image_b64:b64,roll_deg:liveRoll,pitch_deg:livePitch})});
    const d = await r.json();
    rep.innerText = d.reply || 'Vision frame processed.';
  }catch(e){
    document.getElementById('cmd').value = 'Vision snapshot';
    sendTick();
  }
}
function startMic(){
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if(!SR){ document.getElementById('reply').innerText = 'SpeechRecognition unavailable in WebView.'; return; }
  const rec = new SR(); rec.lang = 'en-US';
  document.getElementById('reply').innerText = 'Listening...';
  rec.onresult = (e) => {
    document.getElementById('cmd').value = e.results.item(0).item(0).transcript;
    sendTick();
  };
  rec.start();
}
async function sendTick(forceForge=false){
  const txt = document.getElementById('cmd').value || 'Status check';
  const speak = document.getElementById('tts').checked;
  const r = await fetch('/tick',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({
      text:txt,
      speak:speak,
      roll_deg:liveRoll,
      pitch_deg:livePitch,
      control_error:[0.3,0.3],
      control_error_dot:[0.0,0.0],
      ...(forceForge ? {actions:[{name:"idle",before:0.1,during:0.1,after:0.1,cost:0.5}]} : {})
    })});
  const d = await r.json();
  updateEstopUI(d.estop_engaged);
  if(d.physical_output_inhibited){
    document.getElementById('status').innerText = `OUTPUTS INHIBITED: ${d.interlock_reason}`;
  }
  document.getElementById('orb').style.transform = `scale(${1 + Math.min(0.25, d.utility_score * 0.2)})`;
  document.getElementById('reply').innerText = d.reply || 'Done.';
  if(speak && !d.tts_spoken && 'speechSynthesis' in window){
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(d.reply));
  }
  document.getElementById('robo').innerText =
    `Act: ${d.selected_action} | U: ${d.utility_score} | ROS2: ${d.ros2_broadcast}\nCOBS: ${d.uart_packet_hex}`;
  const fg = document.getElementById('forge');
  if(d.forged_tool_output){ fg.style.display='block'; fg.innerText='FORGED TOOL: ' + JSON.stringify(d.forged_tool_output); } else { fg.style.display='none'; }
}
async function triggerV9(endpoint, label){
  const el = document.getElementById('v9card');
  el.innerText = label;
  const r = await fetch(endpoint, {method:'POST'});
  const d = await r.json();
  el.innerText = 'v9.0 RESULT: ' + JSON.stringify(d);
}
let liveCamStream = null;
let liveCamTimer = null;
function speakLocal(msg){
  if(!msg || !document.getElementById('tts').checked) return;
  if('speechSynthesis' in window){
    try{
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(msg);
      u.rate = 1.02; u.pitch = 1.0;
      window.speechSynthesis.speak(u);
    }catch(e){}
  }
}
async function toggleLiveCam(){
  const btn = document.getElementById('liveCamBtn');
  const card = document.getElementById('v9card');
  const vid = document.getElementById('camView');
  if(liveCamTimer){
    clearInterval(liveCamTimer); liveCamTimer = null;
    if(liveCamStream){ liveCamStream.getTracks().forEach(t => t.stop()); liveCamStream = null; }
    vid.srcObject = null; vid.style.display = 'none';
    btn.innerText = 'Live Cam'; btn.style.background = '#00e5ff';
    card.innerText = 'Live CameraX stream stopped.';
    return;
  }
  if(!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia){
    card.innerText = 'CameraX stream unavailable (open http://localhost:8765 in Chrome).';
    return;
  }
  try{
    liveCamStream = await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}, width:{ideal:320}, height:{ideal:240}}, audio:false});
    vid.srcObject = liveCamStream;
    vid.style.display = 'block';
    await vid.play();
    const sc = document.createElement('canvas'); sc.width = 160; sc.height = 120;
    const ctx = sc.getContext('2d');
    btn.innerText = 'Stop Cam'; btn.style.background = '#ff9100';
    liveCamTimer = setInterval(async () => {
      if(manualEstop || vid.readyState < 2) return;
      ctx.drawImage(vid, 0, 0, 160, 120);
      const b64 = sc.toDataURL('image/jpeg', 0.6);
      const r = await fetch('/v11/track', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({image_b64:b64})});
      if(r.ok){
        const d = await r.json();
        card.innerText = `LIVE TRACK | Offset: ${d.plan.offset_x} | Yaw: ${d.plan.twist.angular_z}`;
      }
    }, 600);
  }catch(e){
    card.innerText = 'Camera permission denied or busy: ' + e.message;
  }
}
function drawSlamMap(d11){
  const c = document.getElementById('slamMap');
  if(!c || !d11) return;
  const ctx = c.getContext('2d');
  const w = c.width, h = c.height, cx = w / 2, cy = h / 2, scale = 42;
  ctx.clearRect(0, 0, w, h);

  // Grid crosshair
  ctx.strokeStyle = '#1e2736'; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(cx, 0); ctx.lineTo(cx, h); ctx.moveTo(0, cy); ctx.lineTo(w, cy); ctx.stroke();

  // Visited Hippocampal Place Cells
  const cells = d11.place_cells || {};
  for(const k in cells){
    const cell = cells[k];
    const px = cx + (cell.x || 0) * scale;
    const py = cy - (cell.y || 0) * scale;
    ctx.fillStyle = 'rgba(105, 240, 174, 0.28)';
    ctx.fillRect(px - 14, py - 14, 28, 28);
    ctx.strokeStyle = '#69f0ae';
    ctx.strokeRect(px - 14, py - 14, 28, 28);
  }

  // Patrol Waypoints
  const wps = d11.waypoints || [];
  wps.forEach((wp, idx) => {
    const wx = cx + wp[0] * scale;
    const wy = cy - wp[1] * scale;
    ctx.fillStyle = idx === d11.waypoint_idx ? '#ffab40' : '#40c4ff';
    ctx.beginPath(); ctx.arc(wx, wy, 4.5, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.font = '9px monospace';
    ctx.fillText('W' + (idx + 1), wx + 6, wy + 3);
  });

  // Live Pose Triangle + Heading Vector
  const p = d11.pose || {x:0, y:0, yaw:0};
  const rx = cx + p.x * scale;
  const ry = cy - p.y * scale;
  ctx.save();
  ctx.translate(rx, ry);
  ctx.rotate(-p.yaw);
  ctx.fillStyle = '#ffd54f';
  ctx.beginPath(); ctx.moveTo(9, 0); ctx.lineTo(-6, -5); ctx.lineTo(-6, 5); ctx.closePath(); ctx.fill();
  ctx.restore();
}
setInterval(pollStatus, 2000); pollStatus();
</script>
</body>
</html>"""


_SLAM_WATCHDOG = ParasiticSpatialMirror()
_SWARM_ENGINE = SwarmCuriosityEngine()
_PATROL_TRACKER = VisualPatrolTracker()
_ODOM_ENGINE = ClosedLoopOdometryEngine()


def _speak_android_tts(reply_text: str, enabled: bool) -> bool:
    if not enabled or not reply_text:
        return False
    if shutil.which("termux-tts-speak"):
        try:
            subprocess.Popen(["termux-tts-speak", str(reply_text)[:300]])
            return True
        except Exception:
            pass
    return False


class ReusableHTTPServer(HTTPServer):
    allow_reuse_address = True


def create_server(runtime: AurenRuntime, host: str = "127.0.0.1", port: int = 8765) -> HTTPServer:
    class OverlayHandler(BaseHTTPRequestHandler):
        def _send_bytes(self, code: int, body: bytes, content_type: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, code: int, data: dict) -> None:
            self._send_bytes(code, json.dumps(data).encode("utf-8"), "application/json")

        def _block_if_hardware_interlocked(self) -> dict | None:
            status = runtime.hardware_safety_status()
            if status["ready"]:
                return None
            self._send_json(409, {"status": "blocked_by_safety_interlock", **status})
            return status

        def do_GET(self) -> None:
            if self.path == "/":
                self._send_bytes(200, HUD_HTML.encode("utf-8"), "text/html; charset=utf-8")
            elif self.path == "/status":
                safety = runtime.hardware_safety_status()
                self._send_json(200, {
                    "status": "online",
                    "manual_estop": runtime.manual_estop,
                    "uart_port": (find_serial_port() or "none") if runtime.use_live_sensors else "mock",
                    "tilt": {
                        "roll_deg": safety["roll_deg"],
                        "pitch_deg": safety["pitch_deg"],
                        "sensor_live": safety["sensor_live"],
                    },
                    "physical_output_inhibited": not safety["ready"],
                    "interlock_reason": safety["reason"] if not safety["ready"] else None,
                })
            elif self.path == "/v11":
                self._send_json(200, {
                    "autopilot_active": _PATROL_TRACKER.autopilot_active,
                    "autopilot_state": _PATROL_TRACKER.last_autopilot_state,
                    "autopilot_cycles": _PATROL_TRACKER.autopilot_cycles,
                    "waypoint_idx": _PATROL_TRACKER.wp_idx,
                    "waypoints": _PATROL_TRACKER.waypoints,
                    "laps_completed": _PATROL_TRACKER.laps_completed,
                    "odometry_source": _ODOM_ENGINE.mode_label(),
                    "encoder_packets": _ODOM_ENGINE.packets_received,
                    "esp32_telemetry": _ODOM_ENGINE.last_telemetry,
                    "pose": _SLAM_WATCHDOG.pose,
                    "place_cells": _SLAM_WATCHDOG.place_cells,
                })
            elif self.path == "/v10":
                self._send_json(200, {
                    "node_id": _SWARM_ENGINE.node_id,
                    "udp_mesh_port": SWARM_PORT,
                    "peer_count": len(_SWARM_ENGINE.peers),
                    "peers": _SWARM_ENGINE.peers,
                    "frontier": _SWARM_ENGINE.plan_curiosity_frontier(_SLAM_WATCHDOG),
                })
            elif self.path == "/v9":
                gov = MetabolicGovernor().evaluate_policy()
                slam = ParasiticSpatialMirror()
                self._send_json(200, {
                    "policy": gov,
                    "place_cell": f"place_{int(round(slam.pose['x']/0.75))}_{int(round(slam.pose['y']/0.75))}",
                    "mapped_cells": len(slam.place_cells),
                })
            elif self.path == "/ros2":
                self._send_json(200, runtime.last_ros2_packet or {"topic": "/auren/cmd_vel", "estop_engaged": runtime.manual_estop})
            else:
                self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:
            if self.path == "/v13/odometry":
                length = int(self.headers.get("Content-Length", "0"))
                raw_b = self.rfile.read(length) if length > 0 else b""
                res = _ODOM_ENGINE.ingest_packet(raw_b, _SLAM_WATCHDOG)
                self._send_json(200 if res else 400, res or {"error": "invalid_cobs_odometry"})
                return
            if self.path == "/v11/autopilot":
                if _PATROL_TRACKER.autopilot_active:
                    self._send_json(200, _PATROL_TRACKER.stop_autopilot())
                    return
                if runtime.manual_estop:
                    self._send_json(409, {"status": "blocked_by_estop"})
                    return
                if self._block_if_hardware_interlocked() is not None:
                    return
                link = DualSpinalLink()
                res = _PATROL_TRACKER.start_autopilot(
                    slam=_SLAM_WATCHDOG,
                    send_cobs_fn=link.send_cobs,
                    is_estopped_fn=lambda: (
                        runtime.manual_estop
                        or not runtime.hardware_safety_status(max_age_sec=0.1)["ready"]
                    ),
                    policy_fn=lambda: MetabolicGovernor().evaluate_policy(),
                    dream_fn=lambda: DreamConsolidator().run_sleep_cycle(),
                )
                self._send_json(200, res)
                return
            if self.path in ("/v11/patrol", "/v11/track"):
                if runtime.manual_estop:
                    self._send_json(409, {"status": "blocked_by_estop"})
                    return
                if self._block_if_hardware_interlocked() is not None:
                    return
                length = int(self.headers.get("Content-Length", "0"))
                raw_b = self.rfile.read(length) if length > 0 else b"{}"
                try:
                    body = json.loads(raw_b.decode("utf-8")) if raw_b else {}
                except Exception:
                    body = {}
                if self.path == "/v11/patrol":
                    if "waypoints" in body:
                        _PATROL_TRACKER.set_waypoints(body["waypoints"])
                    plan = _PATROL_TRACKER.step_patrol(_SLAM_WATCHDOG)
                    tw = plan["twist"]
                else:
                    img_b = base64.b64decode(body["image_b64"].split(",", 1)[-1]) if body.get("image_b64") else b"sample_visual_frame_payload_0123456789abcdef" * 2
                    plan = _PATROL_TRACKER.compute_visual_tracking(img_b, body.get("target_hint_x"))
                    tw = plan["twist"]
                link = DualSpinalLink()
                pkt = build_v8_watchdog_packet(False, tw["linear_x"], tw["angular_z"])
                for _ in range(10):
                    link.send_cobs(pkt)
                    time.sleep(0.02)
                link.send_cobs(build_v8_watchdog_packet(False, 0.0, 0.0))
                cell = _SLAM_WATCHDOG.step_dead_reckoning(tw["linear_x"], tw["angular_z"], 0.20)
                _SLAM_WATCHDOG.save_map()
                self._send_json(200, {"status": "ok", "mode": self.path, "active_cell": cell, "plan": plan})
                return
            if self.path == "/v10/explore":
                if runtime.manual_estop:
                    self._send_json(409, {"status": "blocked_by_estop"})
                    return
                if self._block_if_hardware_interlocked() is not None:
                    return
                frontier = _SWARM_ENGINE.plan_curiosity_frontier(_SLAM_WATCHDOG)
                tw = frontier["suggested_twist"]
                link = DualSpinalLink()
                drive_pkt = build_v8_watchdog_packet(False, tw["linear_x"], tw["angular_z"])
                for _ in range(12):  # 240ms @ 50Hz keeps ESP32 100ms deadman fed
                    link.send_cobs(drive_pkt)
                    time.sleep(0.02)
                link.send_cobs(build_v8_watchdog_packet(False, 0.0, 0.0))
                cell = _SLAM_WATCHDOG.step_dead_reckoning(tw["linear_x"], tw["angular_z"], 0.24)
                _SLAM_WATCHDOG.save_map()
                self._send_json(200, {"status": "explored", "active_cell": cell, "frontier": frontier})
                return
            if self.path == "/v10/swarm":
                length = int(self.headers.get("Content-Length", "0"))
                raw_b = self.rfile.read(length) if length > 0 else b"{}"
                self._send_json(200, _SWARM_ENGINE.ingest_peer_beacon(raw_b, _SLAM_WATCHDOG))
                return
            if self.path == "/v9/dream":
                self._send_json(200, DreamConsolidator().run_sleep_cycle())
                return
            if self.path == "/v9/babble":
                if runtime.manual_estop:
                    self._send_json(409, {"status": "blocked_by_estop"})
                    return
                sensor_status = self._block_if_hardware_interlocked()
                if sensor_status is not None:
                    return
                link = DualSpinalLink()
                tilt = sensor_status or {"roll_deg": 0.0, "pitch_deg": 0.0}
                res = MotorBabbler(link.send_cobs, lambda: {"ax": tilt.get("pitch_deg", 0.0) * 0.17, "ay": tilt.get("roll_deg", 0.0) * 0.17, "az": 9.81, "gz": 0.0}).run_babble_sequence()
                self._send_json(200, res)
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                payload = {"text": raw}

            if self.path == "/estop":
                self._send_json(200, runtime.set_manual_estop(bool(payload.get("engaged", True))))
            elif self.path == "/tick":
                intent_res = route_embodiment_intent(
                    text=payload.get("text", ""),
                    runtime=runtime,
                    slam=_SLAM_WATCHDOG,
                    swarm=_SWARM_ENGINE,
                    tracker=_PATROL_TRACKER,
                    spinal_link_cls=DualSpinalLink,
                    tilt_fn=lambda: read_device_tilt() if runtime.use_live_sensors else {"roll_deg": 0.0, "pitch_deg": 0.0},
                    allow_voice_intents=os.getenv("AUREN_ENABLE_VOICE_INTENTS", "").lower() in {"1", "true", "yes"},
                )
                if intent_res is not None:
                    ep = log_interaction_episode(
                        prompt=payload.get("text", ""),
                        response=intent_res["spoken_ack"],
                        utility_score=0.92,
                        estop_engaged=bool(runtime.manual_estop),
                    )
                    self._send_json(200, {
                        "reply": intent_res["spoken_ack"],
                        "selected_action": intent_res["intent"],
                        "utility_score": 0.92,
                        "estop_engaged": runtime.manual_estop or intent_res["intent"] == "HARDWARE_INTERLOCK",
                        "physical_output_inhibited": intent_res["intent"] == "HARDWARE_INTERLOCK",
                        "interlock_reason": intent_res.get("data", {}).get("reason"),
                        "tts_spoken": _speak_android_tts(intent_res["spoken_ack"], bool(payload.get("speak", True))),
                        "ros2_broadcast": False,
                        "uart_packet_hex": "",
                        "voice_intent": intent_res,
                        "episodic_memory": ep,
                    })
                    return
                looming = {"looming_estop": False, "delta_score": 0.0}
                if payload.get("image_b64"):
                    raw_b64 = payload["image_b64"].split(",", 1)[-1]
                    try:
                        looming = _SLAM_WATCHDOG.detect_optical_looming(base64.b64decode(raw_b64))
                    except Exception:
                        pass
                if looming["looming_estop"]:
                    DualSpinalLink().trigger_estop()
                    runtime.set_manual_estop(True)
                result = runtime.process_cycle(payload)
                if not result.get("tts_spoken"):
                    result["tts_spoken"] = _speak_android_tts(result.get("reply", ""), bool(payload.get("speak", True)))
                result["optical_looming"] = looming
                ep = log_interaction_episode(
                    prompt=payload.get("text", ""),
                    response=result.get("reply", ""),
                    utility_score=result.get("utility_score", 0.5),
                    estop_engaged=bool(result.get("estop_engaged", False)),
                )
                result["episodic_memory"] = ep
                self._send_json(200, result)
            else:
                self._send_json(404, {"error": "not_found"})

        def log_message(self, format: str, *args: Any) -> None:
            return

    return ReusableHTTPServer((host, port), OverlayHandler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--mock", action="store_true", help="Disable live sensors and all physical hardware outputs")
    args = parser.parse_args()

    rt = AurenRuntime(enable_voice=True, enable_vision=False, use_live_sensors=not args.mock)
    _SWARM_ENGINE.start_udp_mesh(_SLAM_WATCHDOG, lambda: MetabolicGovernor().evaluate_policy()["mode"])
    _ODOM_ENGINE.start_udp_listener(_SLAM_WATCHDOG)
    srv = create_server(rt, host=args.host, port=args.port)
    print(f"Auren Overlay Bridge listening on http://{args.host}:{args.port} (mock={args.mock})")
    srv.serve_forever()
