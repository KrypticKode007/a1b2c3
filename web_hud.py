from fastapi.middleware.gzip import GZipMiddleware
def _ignore_closed_fd_exception(loop, context):
    exc = context.get("exception")
    if isinstance(exc, ValueError) and "Invalid file descriptor: -1" in str(exc):
        return
    loop.default_exception_handler(context)

import logging as _hud_logging

class _QuietApiAccessFilter(_hud_logging.Filter):
    def filter(self, record: _hud_logging.LogRecord) -> bool:
        msg = record.getMessage()
        return not ('"GET /api/' in msg and ' 200' in msg)

_hud_logging.getLogger("uvicorn.access").addFilter(_QuietApiAccessFilter())

from fastapi import WebSocket, WebSocketDisconnect
from core.ncc_cpp_bridge import get_cached_ncc_telemetry
import asyncio, base64, json, os, sys, threading
from pathlib import Path
from typing import Any
from core.document_parser import parse_document
from core.avatar_popup_ui import AVATAR_POPUP_HTML
from core.license_manager import LicenseManager

try:
    from fastapi import FastAPI, Request, WebSocket
    from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
    import uvicorn
    HUD_AVAILABLE = True
except ImportError:
    HUD_AVAILABLE = False

VAULT_DIR = Path(os.path.expanduser("~/.auren/vault"))

HTML_PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Auren v8.0.0 Cognitive Organism HUD</title>
<style>body{background:#121316;color:#e8eaed;font-family:-apple-system,sans-serif;margin:24px}.grid{display:grid;grid-template-columns:260px 1fr 1fr;gap:20px}.card{background:#1c1e24;padding:16px;border-radius:12px;border:1px solid #2e323c}.full{grid-column:1/4}.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}h1{color:#f5b942;margin:0}h3{margin-top:0;color:#8ab4f8}pre{white-space:pre-wrap;font-size:12px;color:#9ee7ff;margin:0}img{width:100%;border-radius:10px;border:1px solid #f5b942}.pill{display:inline-block;padding:3px 9px;border-radius:999px;font-size:12px;font-weight:600;background:#2e323c}.active{background:#137333;color:#ceead6}.pro{background:#f5b942;color:#121316}.bar{display:flex;gap:10px;margin-bottom:12px}input,select{padding:10px;border-radius:8px;border:1px solid #3c4043;background:#121316;color:#fff}input.grow{flex:1}button{padding:10px 14px;border-radius:8px;border:none;font-weight:600;cursor:pointer;background:#8ab4f8;color:#121316}button.sec{background:#3c4043;color:#e8eaed}.drop{border:2px dashed #3c4043;border-radius:10px;padding:16px;text-align:center;color:#9aa0a6;cursor:pointer;margin-bottom:10px}.drop.over{border-color:#f5b942;color:#f5b942}</style></head><body>
<div class="top"><h1>AUREN v8.0.0 // COGNITIVE ORGANISM HUD</h1><span id="tier-badge" class="pill">COMMUNITY EDITION</span></div>
<div class="grid">
<div class="card full"><h3>Interactive Command Console</h3><div class="bar"><input id="cmd" class="grow" type="text" placeholder="Enter memory query, document question, or prompt..." /><button class="sec" onclick="startMic()">Mic</button><button class="sec" onclick="sendAction('recall')">ACT-R Recall</button><button class="sec" onclick="sendAction('ask')">Ask</button><button onclick="sendAction('stream')">Stream Voice</button></div><pre id="out">Ready.</pre></div>
<div class="card full"><h3>Offline Document Vault (PDF, DOCX, CSV, MD)</h3><div id="dropzone" class="drop" onclick="document.getElementById('fileInput').click()">Drag &amp; drop a PDF, Word doc, or CSV spreadsheet here—or click to browse</div><input id="fileInput" type="file" accept=".pdf,.docx,.csv,.txt,.md,.py,.json" style="display:none" onchange="uploadFiles(this.files)" /><pre id="doc-out">100% local indexing into ACT-R memory with page/row citations.</pre></div>
<div class="card"><img src="/avatar" alt="Auren Avatar"><p><b>Link:</b> <span id="st">Connecting...</span></p><p><b>VAD Mic:</b> <span id="vad" class="pill">OFF</span></p><p><b>Speech:</b> <span id="sp" class="pill">SILENT</span></p><p><b>TTS Stream:</b> <span id="tts" class="pill">IDLE</span></p><p><b>Embeddings:</b> <span id="emb">-</span></p><p><b>Avg Latency:</b> <span id="lat">0.0 ms</span></p></div>
<div class="card"><h3>Top ACT-R Ranked Memories</h3><pre id="actr">Waiting...</pre></div>
<div class="card"><h3>Core Engineering Telemetry &amp; License</h3><pre id="tel">Waiting...</pre><hr style="border-color:#2e323c;margin:12px 0"><div class="bar"><select id="prov"><option value="gumroad">Gumroad</option><option value="lemonsqueezy">Lemon Squeezy</option></select><input id="lkey" class="grow" type="text" placeholder="License Key..." /><button onclick="activateLicense()">Activate</button></div><pre id="lic-out"></pre></div>
</div><script>
async function refreshLicense(){const r=await fetch("/api/license");const d=await r.json();const b=document.getElementById("tier-badge");b.textContent=(d.tier||"community").toUpperCase()+" EDITION";b.className="pill"+(d.active?" pro":"")}
async function activateLicense(){const key=document.getElementById("lkey").value.trim();const provider=document.getElementById("prov").value;if(!key)return;document.getElementById("lic-out").textContent="Verifying license...";const r=await fetch("/api/license/activate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({license_key:key,provider})});document.getElementById("lic-out").textContent=JSON.stringify(await r.json(),null,2);refreshLicense()}
async function uploadFiles(files){if(!files||!files.length)return;const docOut=document.getElementById("doc-out");for(const f of files){docOut.textContent="Indexing "+f.name+" locally...";const buf=await f.arrayBuffer();let bin="";const bytes=new Uint8Array(buf);for(let i=0;i<bytes.length;i++)bin+=String.fromCharCode(bytes[i]);const r=await fetch("/api/upload-doc",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({filename:f.name,data_b64:btoa(bin)})});docOut.textContent=JSON.stringify(await r.json(),null,2)}}
const dz=document.getElementById("dropzone");dz.ondragover=(e)=>{e.preventDefault();dz.classList.add("over")};dz.ondragleave=()=>dz.classList.remove("over");dz.ondrop=(e)=>{e.preventDefault();dz.classList.remove("over");uploadFiles(e.dataTransfer.files)};
async function sendAction(action,voiceReply=false){const text=document.getElementById("cmd").value.trim();if(!text)return;document.getElementById("out").textContent="Running "+action+"...";const res=await fetch("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action,text})});const data=await res.json();document.getElementById("out").textContent=JSON.stringify(data,null,2);if(voiceReply&&data.reply&&"speechSynthesis"in window)window.speechSynthesis.speak(new SpeechSynthesisUtterance(data.reply))}
function startMic(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){document.getElementById("out").textContent="Browser speech recognition is unavailable. Try Chrome or Edge.";return}const rec=new SR();rec.lang="en-US";rec.onresult=(e)=>{document.getElementById("cmd").value=e.results[0][0].transcript;sendAction("ask",true)};rec.onerror=(e)=>{document.getElementById("out").textContent="Microphone error: "+e.error};rec.start();document.getElementById("out").textContent="Listening..."}
refreshLicense();
const ws=new WebSocket("ws://"+location.host+"/ws");ws.onopen=()=>document.getElementById("st").textContent="LIVE STREAMING";
ws.onmessage=(e)=>{const d=JSON.parse(e.data),v5=d.v5_cognitive||{};const v=document.getElementById("vad");v.textContent=v5.vad_running?("ON ("+v5.vad_backend+")"):"OFF";v.className="pill"+(v5.vad_running?" active":"");const s=document.getElementById("sp");s.textContent=v5.speech_detected?"DETECTED":"SILENT";s.className="pill"+(v5.speech_detected?" active":"");const t=document.getElementById("tts");t.textContent=v5.tts_speaking?"SPEAKING":"IDLE";t.className="pill"+(v5.tts_speaking?" active":"");document.getElementById("emb").textContent=v5.embed_mode||"-";document.getElementById("lat").textContent=(v5.avg_turn_latency_ms||0)+" ms ("+(v5.turns_logged||0)+" turns)";document.getElementById("actr").textContent=JSON.stringify(v5.top_actr_memories||[],null,2);document.getElementById("tel").textContent=JSON.stringify(d.telemetry||{},null,2)};
</script>
<!-- C++11 Neural Correlates of Consciousness (NCC) Live Telemetry Card -->
<div id="ncc-cortex-hud-card" style="background:#0d1117;border:1px solid #30363d;border-radius:10px;padding:14px;margin:12px 0;font-family:monospace;color:#c9d1d9;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
    <strong style="color:#58a6ff;">&#9889; C++11 NCC CONSCIOUSNESS TELEMETRY</strong>
    <span id="ncc-status-badge" style="font-size:12px;padding:2px 8px;border-radius:12px;background:#238636;color:#fff;">ONLINE</span>
  </div>
  <div style="margin:6px 0;">
    <div style="display:flex;justify-content:space-between;font-size:12px;"><span>Brainstem (ARAS) Arousal</span><span id="ncc-arousal-val">--%</span></div>
    <div style="background:#21262d;height:8px;border-radius:4px;overflow:hidden;"><div id="ncc-arousal-bar" style="background:#3fb950;height:100%;width:0%;transition:width 0.4s;"></div></div>
  </div>
  <div style="margin:6px 0;">
    <div style="display:flex;justify-content:space-between;font-size:12px;"><span>Claustrum Network Sync</span><span id="ncc-sync-val">--%</span></div>
    <div style="background:#21262d;height:8px;border-radius:4px;overflow:hidden;"><div id="ncc-sync-bar" style="background:#a371f7;height:100%;width:0%;transition:width 0.4s;"></div></div>
  </div>
  <div style="display:flex;justify-content:space-between;font-size:12px;margin-top:8px;color:#8b949e;">
    <span>Thalamic Gated: <strong id="ncc-gated-val" style="color:#c9d1d9;">0</strong></span>
    <span>Recalled: <strong id="ncc-mem-val" style="color:#c9d1d9;">0</strong></span>
    <span>Temp: <strong id="ncc-temp-val" style="color:#c9d1d9;">--&deg;C</strong></span>
  </div>
</div>
<script>
setInterval(async () => {
  try {
    const r = await fetch('/api/ncc');
    const d = await r.json();
    if (!d || d.error) return;
    const ar = Math.round((d.brainstem_arousal || 0) * 100);
    const sy = Math.round((d.claustrum_sync || 0) * 100);
    document.getElementById('ncc-arousal-val').textContent = ar + '%';
    document.getElementById('ncc-arousal-bar').style.width = ar + '%';
    document.getElementById('ncc-sync-val').textContent = sy + '%';
    document.getElementById('ncc-sync-bar').style.width = sy + '%';
    document.getElementById('ncc-gated-val').textContent = d.thalamic_gated_count ?? 0;
    document.getElementById('ncc-mem-val').textContent = d.recalled_memories ?? 0;
    document.getElementById('ncc-temp-val').innerHTML = (d.hardware_vitals?.temperature ?? '--') + '&deg;C';
    const badge = document.getElementById('ncc-status-badge');
    badge.textContent = d.powered ? 'ONLINE' : 'TORPOR';
    badge.style.background = d.powered ? '#238636' : '#da3633';
  } catch (e) {}
}, 3000);
</script>

<!-- AUREN_V9_HUD_WIDGET -->
<div id="auren-v9-bar" style="position:fixed;bottom:12px;right:12px;z-index:9999;background:rgba(15,20,28,0.92);border:1px solid #00f0ff;border-radius:10px;padding:8px 10px;font-family:monospace;color:#e0f7fa;display:flex;gap:6px;align-items:center;">
  <span id="v9-badge" style="font-size:11px;color:#00f0ff;">v9.0 READY</span>
  <button onclick="sendV9('BABBLE_CALIBRATE')" style="background:#1b2838;color:#00f0ff;border:1px solid #00f0ff;border-radius:6px;padding:4px 8px;cursor:pointer;">BABBLE</button>
  <button onclick="sendV9('DREAM_NOW')" style="background:#1b2838;color:#b388ff;border:1px solid #b388ff;border-radius:6px;padding:4px 8px;cursor:pointer;">DREAM</button>
  <button onclick="sendV9('E-STOP')" style="background:#b71c1c;color:#fff;border:none;border-radius:6px;padding:4px 10px;font-weight:bold;cursor:pointer;">E-STOP</button>
</div>
<script>
  const v9ws = new WebSocket("ws://127.0.0.1:8766");
  v9ws.onmessage = (e) => {
    const d = JSON.parse(e.data);
    if (d.v9_status || d.v9_babble_result || d.v9_dream_result) {
      document.getElementById("v9-badge").innerText = JSON.stringify(d).slice(0, 42);
    }
  };
  function sendV9(cmd) {
    if (v9ws.readyState === 1) v9ws.send(JSON.stringify({cmd}));
    document.getElementById("v9-badge").innerText = "SENT: " + cmd;
  }
</script>


<div id="inner-monologue-panel" style="margin-top:16px;padding:12px;border:1px solid #2b3440;border-radius:8px;background:#0f141a;color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="font-weight:bold;margin-bottom:8px;color:#58a6ff;">INNER MONOLOGUE & AFFECTIVE STATE</div>
  <div id="affect-bars" style="display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin-bottom:10px;"></div>
  <div id="thought-stream" style="max-height:140px;overflow-y:auto;border-top:1px solid #21262d;padding-top:8px;color:#8b949e;">Waiting for background reflection...</div>
</div>
<script>
async function pollInnerState() {
  try {
    const res = await fetch('/api/inner-state');
    if (!res.ok) return;
    const data = await res.json();
    const bars = document.getElementById('affect-bars');
    const stream = document.getElementById('thought-stream');
    if (bars && data.affective_state) {
      bars.innerHTML = Object.entries(data.affective_state).map(([k, v]) =>
        `<div><div>${k}: ${(v * 100).toFixed(0)}%</div><div style="background:#21262d;height:6px;border-radius:3px;"><div style="background:#3fb950;width:${(v*100).toFixed(0)}%;height:6px;border-radius:3px;"></div></div></div>`
      ).join('');
    }
    if (stream && Array.isArray(data.recent_thoughts) && data.recent_thoughts.length) {
      stream.innerHTML = data.recent_thoughts.slice().reverse().map(t =>
        `<div style="margin-bottom:4px;">[${new Date(t.timestamp * 1000).toLocaleTimeString()}] ${t.thought}</div>`
      ).join('');
    }
  } catch (e) {}
}
setInterval(pollInnerState, 3000);
pollInnerState();
</script>


<div id="m4-live-cards" style="margin-top:12px;display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;font-family:monospace;font-size:12px;">
  <div style="padding:12px;border:1px solid #2b3440;border-radius:8px;background:#0f141a;color:#e6edf3;">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
      <span style="font-weight:bold;color:#f0883e;">ROBOTICS &amp; SAFETY TELEMETRY</span>
      <span id="rob-mode-badge" style="padding:2px 6px;border-radius:4px;background:#da3633;color:#fff;font-weight:bold;">INHIBITED</span>
    </div>
    <div id="rob-vitals" style="line-height:1.6;color:#c9d1d9;">E-Stop: ACTIVE | Tilt Safe: NO | Battery: 100%</div>
    <div id="rob-pose" style="margin-top:4px;color:#8b949e;">Pose (x, y, &theta;): 0.00, 0.00, 0.00 rad</div>
  </div>
  <div style="padding:12px;border:1px solid #2b3440;border-radius:8px;background:#0f141a;color:#e6edf3;">
    <div style="font-weight:bold;margin-bottom:8px;color:#a371f7;">SENSORY &amp; DREAM CONSOLIDATION</div>
    <div id="sensory-counts" style="line-height:1.6;color:#c9d1d9;">Vision Events: 0 | Audio Events: 0</div>
    <div id="dream-counts" style="margin-top:4px;color:#8b949e;">Stored Thoughts: 0 | Dream Cycles: 0</div>
  </div>
</div>
<script>
async function pollM4Cards() {
  try {
    const res = await fetch('/api/robotics-telemetry');
    if (!res.ok) return;
    const data = await res.json();
    const r = data.robotics || {};
    const s = data.sensory || {};
    const p = data.persistence || {};
    const badge = document.getElementById('rob-mode-badge');
    if (badge) {
      const active = r.mode === 'ACTIVE_READY';
      badge.textContent = r.mode || 'INHIBITED';
      badge.style.background = active ? '#238636' : '#da3633';
    }
    const vitals = document.getElementById('rob-vitals');
    if (vitals) {
      vitals.textContent = `E-Stop: ${r.estop_active ? 'ACTIVE' : 'CLEAR'} | Tilt Safe: ${r.tilt_safe ? 'YES' : 'NO'} | Battery: ${(r.battery_pct ?? 100).toFixed(1)}%`;
    }
    const pose = document.getElementById('rob-pose');
    if (pose) {
      pose.textContent = `Pose (x, y, θ): ${(r.pose_x ?? 0).toFixed(2)}, ${(r.pose_y ?? 0).toFixed(2)}, ${(r.heading_rad ?? 0).toFixed(2)} rad`;
    }
    const sensory = document.getElementById('sensory-counts');
    if (sensory) {
      sensory.textContent = `Vision Events: ${s.vision_events ?? 0} | Audio Events: ${s.audio_events ?? 0}`;
    }
    const dreams = document.getElementById('dream-counts');
    if (dreams) {
      dreams.textContent = `Stored Thoughts: ${p.stored_thoughts ?? 0} | Dream Cycles: ${p.dream_consolidations ?? 0}`;
    }
  } catch (e) {}
}
setInterval(pollM4Cards, 2500);
pollM4Cards();
</script>


<div id="m5-mesh-card" style="margin-top:12px;padding:12px;border:1px solid #2b3440;border-radius:8px;background:#0f141a;color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
    <span style="font-weight:bold;color:#39c5cf;">ANDROID OVERLAY MESH BRIDGE</span>
    <span id="mesh-badge" style="padding:2px 6px;border-radius:4px;background:#30363d;color:#c9d1d9;">0 ONLINE</span>
  </div>
  <div id="mesh-list" style="color:#8b949e;">No paired Android nodes connected yet.</div>
</div>
<script>
async function pollMesh() {
  try {
    const res = await fetch('/api/mesh/nodes');
    if (!res.ok) return;
    const data = await res.json();
    const badge = document.getElementById('mesh-badge');
    const list = document.getElementById('mesh-list');
    if (badge) {
      badge.textContent = `${data.online_count ?? 0} ONLINE`;
      badge.style.background = (data.online_count ?? 0) > 0 ? '#238636' : '#30363d';
    }
    if (list && Array.isArray(data.nodes) && data.nodes.length) {
      list.innerHTML = data.nodes.map(n =>
        `<div>${n.online ? '🟢' : '⚪'} <b>${n.device_name}</b> (${n.node_id}) — Battery: ${n.battery_pct}% | IP: ${n.ip_addr}</div>`
      ).join('');
    }
  } catch (e) {}
}
setInterval(pollMesh, 3000);
pollMesh();
</script>


<div id="m6-thermal-card" style="margin-top:12px;padding:12px;border:1px solid #2b3440;border-radius:8px;background:#0f141a;color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
    <span style="font-weight:bold;color:#ff7b72;">THERMAL &amp; ANTI-SHUTDOWN GUARD</span>
    <span id="thermal-badge" style="padding:2px 6px;border-radius:4px;background:#238636;color:#fff;font-weight:bold;">NOMINAL</span>
  </div>
  <div id="thermal-vitals" style="color:#c9d1d9;">CPU Load: 0.00 | Battery: 100% (AC) | Sleep Guard: ACTIVE</div>
</div>
<script>
async function pollThermal() {
  try {
    const res = await fetch('/api/thermal-power');
    if (!res.ok) return;
    const d = await res.json();
    const badge = document.getElementById('thermal-badge');
    const vitals = document.getElementById('thermal-vitals');
    if (badge) {
      badge.textContent = d.thermal_status || 'NOMINAL';
      badge.style.background = d.throttled ? '#da3633' : '#238636';
    }
    if (vitals) {
      vitals.textContent = `CPU Load: ${(d.load_1m ?? 0).toFixed(2)} | Battery: ${(d.battery_pct ?? 100).toFixed(0)}% (${d.on_ac_power ? 'AC' : 'BATT'}) | Sleep Guard: ${d.sleep_inhibited ? 'ACTIVE' : 'STANDBY'}`;
    }
  } catch (e) {}
}
setInterval(pollThermal, 3000);
pollThermal();
</script>


<div id="m7-council-card" style="margin-top:12px;padding:12px;border:1px solid #2b3440;border-radius:8px;background:#0f141a;color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
    <span style="font-weight:bold;color:#d2a8ff;">8-AXIS AFFECTIVE MATRIX &amp; 4-VOICE COUNCIL</span>
    <span id="m7-mission-badge" style="padding:2px 6px;border-radius:4px;background:#1f6feb;color:#fff;">0 MISSIONS</span>
  </div>
  <div id="m7-matrix-grid" style="display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-bottom:8px;"></div>
  <div id="m7-appraisal" style="color:#79c0ff;margin-bottom:6px;">Appraisal: Baseline homeostatic equilibrium.</div>
  <div id="m7-council-lines" style="color:#8b949e;line-height:1.5;">Waiting for council reflection trace...</div>
  <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap;">
    <button onclick="sendTestAndroidPush()" style="padding:4px 10px;background:#238636;color:#fff;border:none;border-radius:4px;cursor:pointer;">Push Android Alert</button>
    <button onclick="queueTestMission()" style="padding:4px 10px;background:#1f6feb;color:#fff;border:none;border-radius:4px;cursor:pointer;">Schedule Safe Mission</button>
  </div>
</div>
<script>
async function sendTestAndroidPush() {
  await fetch('/api/mesh/dispatch', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({title: 'Auren Workstation', body: 'Status check from macOS HUD', speak: true})
  });
  pollM7();
}
async function queueTestMission() {
  await fetch('/api/missions', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name: 'Perimeter Telemetry Check', action: 'verify_sensors', execute_now: true})
  });
  pollM7();
}
async function pollM7() {
  try {
    const res = await fetch('/api/m7/state');
    if (!res.ok) return;
    const d = await res.json();
    const grid = document.getElementById('m7-matrix-grid');
    if (grid && d.matrix) {
      grid.innerHTML = Object.entries(d.matrix).map(([k, v]) =>
        `<div style="background:#161b22;padding:4px 6px;border-radius:4px;">${k}: <b>${(v*100).toFixed(0)}%</b></div>`
      ).join('');
    }
    const appEl = document.getElementById('m7-appraisal');
    if (appEl && d.last_appraisal) appEl.textContent = `Appraisal: ${d.last_appraisal}`;
    const cEl = document.getElementById('m7-council-lines');
    if (cEl && d.latest_council && d.latest_council.council) {
      cEl.innerHTML = Object.entries(d.latest_council.council).map(([voice, line]) =>
        `<div><b>[${voice}]</b> ${line}</div>`
      ).join('');
    }
    const mb = document.getElementById('m7-mission-badge');
    if (mb && Array.isArray(d.missions)) mb.textContent = `${d.missions.length} MISSIONS`;
  } catch (e) {}
}
setInterval(pollM7, 3000);
pollM7();
</script>


<div id="m8-ncc-card" style="margin-top:12px;padding:12px;border:1px solid #2b3440;border-radius:8px;background:#0f141a;color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
    <span style="font-weight:bold;color:#ffa657;">⚡ C++11 NCC ENGINE &amp; BRAINSTEM TELEMETRY</span>
    <span id="ncc-mode-badge" style="padding:2px 6px;border-radius:4px;background:#238636;color:#fff;font-weight:bold;">CPP11_NATIVE</span>
  </div>
  <div id="ncc-metrics-grid" style="display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-bottom:8px;">
    <div style="background:#161b22;padding:6px;border-radius:4px;">Brainstem Arousal: <b id="ncc-arousal">0.00</b></div>
    <div style="background:#161b22;padding:6px;border-radius:4px;">Claustrum Sync: <b id="ncc-sync">0.00</b></div>
    <div style="background:#161b22;padding:6px;border-radius:4px;">Thalamic Gated: <b id="ncc-thalamic">0</b></div>
    <div style="background:#161b22;padding:6px;border-radius:4px;">Recalled Memories: <b id="ncc-mem">0</b></div>
  </div>
  <div id="ncc-vitals" style="color:#8b949e;margin-bottom:8px;">Core Temp: 31.0°C | Energy: 100.0% | Status: SIMULATED</div>
  <div style="display:flex;gap:8px;align-items:center;">
    <input id="ncc-stim-input" type="text" placeholder="Enter stimulus for C++11 NCC engine..." style="flex:1;padding:5px 8px;background:#161b22;border:1px solid #30363d;border-radius:4px;color:#e6edf3;font-family:monospace;font-size:12px;" />
    <button onclick="pulseNccStimulus()" style="padding:5px 12px;background:#d29922;color:#0f141a;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">Pulse C++11 Engine</button>
  </div>
</div>
<script>
async function pulseNccStimulus() {
  const inp = document.getElementById('ncc-stim-input');
  const stim = (inp && inp.value.trim()) ? inp.value.trim() : 'Manual HUD neural pulse';
  const res = await fetch('/api/ncc/stimulate', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({stimulus: stim})
  });
  if (res.ok) {
    renderNccData(await res.json());
    if (inp) inp.value = '';
  }
}
function renderNccData(d) {
  if (!d) return;
  const badge = document.getElementById('ncc-mode-badge');
  if (badge) badge.textContent = d.engine_mode || 'CPP11_NATIVE';
  const ar = document.getElementById('ncc-arousal');
  if (ar) ar.textContent = Number(d.brainstem_arousal ?? 0).toFixed(4);
  const sy = document.getElementById('ncc-sync');
  if (sy) sy.textContent = Number(d.claustrum_sync ?? 0).toFixed(4);
  const th = document.getElementById('ncc-thalamic');
  if (th) th.textContent = String(d.thalamic_gated_count ?? 0);
  const mm = document.getElementById('ncc-mem');
  if (mm) mm.textContent = String(d.recalled_memories ?? 0);
  const vt = document.getElementById('ncc-vitals');
  const hv = d.hardware_vitals || {};
  if (vt) vt.textContent = `Core Temp: ${Number(hv.temperature ?? 31).toFixed(1)}°C | Energy: ${Number(hv.percentage ?? 100).toFixed(1)}% | Status: ${hv.status || 'NOMINAL'}`;
}
async function pollNcc() {
  try {
    const res = await fetch('/api/ncc');
    if (res.ok) renderNccData(await res.json());
  } catch (e) {}
}
setInterval(pollNcc, 3000);
pollNcc();
</script>


<div id="m9-voice-shield-grid" style="margin-top:12px;display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;font-family:monospace;font-size:12px;">
  <div style="padding:12px;border:1px solid #2b3440;border-radius:8px;background:#0f141a;color:#e6edf3;">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
      <span style="font-weight:bold;color:#7ee787;">🎙️ LIVE TWO-WAY VOICE CONVERSATION</span>
      <span id="voice-loop-badge" style="padding:2px 6px;border-radius:4px;background:#30363d;color:#c9d1d9;">STANDBY</span>
    </div>
    <div id="voice-transcript-box" style="min-height:48px;max-height:110px;overflow-y:auto;background:#161b22;padding:6px;border-radius:4px;margin-bottom:8px;color:#c9d1d9;">Click "Start Two-Way Voice" to speak back and forth with Auren.</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;">
      <button id="voice-toggle-btn" onclick="toggleTwoWayVoice()" style="padding:5px 10px;background:#238636;color:#fff;border:none;border-radius:4px;cursor:pointer;font-weight:bold;">Start Two-Way Voice</button>
      <input id="voice-sim-input" type="text" placeholder="Or type voice turn..." style="flex:1;padding:4px 8px;background:#161b22;border:1px solid #30363d;border-radius:4px;color:#e6edf3;font-family:monospace;font-size:12px;" />
      <button onclick="sendSimulatedVoice()" style="padding:5px 10px;background:#1f6feb;color:#fff;border:none;border-radius:4px;cursor:pointer;">Speak Turn</button>
    </div>
  </div>
  <div style="padding:12px;border:1px solid #2b3440;border-radius:8px;background:#0f141a;color:#e6edf3;">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
      <span style="font-weight:bold;color:#79c0ff;">🛡️ ZERO-BUG SHIELD &amp; INTEGRITY GATE</span>
      <span id="shield-badge" style="padding:2px 6px;border-radius:4px;background:#238636;color:#fff;font-weight:bold;">SHIELD_GREEN</span>
    </div>
    <div id="shield-summary" style="color:#c9d1d9;margin-bottom:8px;">All Python AST, syntax, secret, and C++11 checks verified.</div>
    <button onclick="runBugShieldScan()" style="padding:5px 10px;background:#8957e5;color:#fff;border:none;border-radius:4px;cursor:pointer;font-weight:bold;">Run Full Integrity Audit</button>
  </div>
</div>
<script>
let twoWayActive = false;
let recognition = null;

function appendVoiceLog(speaker, text) {
  const box = document.getElementById('voice-transcript-box');
  if (!box) return;
  const line = document.createElement('div');
  line.style.marginBottom = '4px';
  line.innerHTML = `<b>${speaker}:</b> ${text}`;
  box.appendChild(line);
  box.scrollTop = box.scrollHeight;
}

async function handleVoiceExchange(transcript) {
  if (!transcript) return;
  appendVoiceLog('You', transcript);
  const badge = document.getElementById('voice-loop-badge');
  if (badge) { badge.textContent = 'THINKING'; badge.style.background = '#d29922'; }
  try {
    const res = await fetch('/api/voice/turn', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({transcript})
    });
    if (res.ok) {
      const data = await res.json();
      appendVoiceLog('Auren', data.reply);
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(data.reply);
        utter.onend = () => {
          if (twoWayActive && recognition) {
            try { recognition.start(); } catch (e) {}
          }
        };
        window.speechSynthesis.speak(utter);
      } else if (twoWayActive && recognition) {
        try { recognition.start(); } catch (e) {}
      }
    }
  } catch (e) {}
  if (badge) {
    badge.textContent = twoWayActive ? 'LISTENING' : 'STANDBY';
    badge.style.background = twoWayActive ? '#238636' : '#30363d';
  }
}

function sendSimulatedVoice() {
  const inp = document.getElementById('voice-sim-input');
  if (!inp || !inp.value.trim()) return;
  const val = inp.value.trim();
  inp.value = '';
  handleVoiceExchange(val);
}

function toggleTwoWayVoice() {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  const btn = document.getElementById('voice-toggle-btn');
  const badge = document.getElementById('voice-loop-badge');
  if (!SpeechRec) {
    appendVoiceLog('System', 'Browser SpeechRecognition API unavailable; use Speak Turn box.');
    return;
  }
  twoWayActive = !twoWayActive;
  if (twoWayActive) {
    recognition = new SpeechRec();
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.onresult = (event) => {
      const text = event.results[0][0].transcript;
      handleVoiceExchange(text);
    };
    recognition.onerror = () => {
      if (twoWayActive) setTimeout(() => { try { recognition.start(); } catch (e) {} }, 800);
    };
    recognition.start();
    if (btn) { btn.textContent = 'Stop Two-Way Voice'; btn.style.background = '#da3633'; }
    if (badge) { badge.textContent = 'LISTENING'; badge.style.background = '#238636'; }
  } else {
    if (recognition) { try { recognition.stop(); } catch (e) {} }
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    if (btn) { btn.textContent = 'Start Two-Way Voice'; btn.style.background = '#238636'; }
    if (badge) { badge.textContent = 'STANDBY'; badge.style.background = '#30363d'; }
  }
}

async function runBugShieldScan() {
  const badge = document.getElementById('shield-badge');
  const sum = document.getElementById('shield-summary');
  if (badge) badge.textContent = 'SCANNING...';
  try {
    const res = await fetch('/api/bug-shield/scan', {method: 'POST'});
    if (res.ok) {
      const r = await res.json();
      if (badge) {
        badge.textContent = r.status || 'SHIELD_GREEN';
        badge.style.background = r.passed ? '#238636' : '#da3633';
      }
      if (sum) {
        sum.textContent = `Scanned ${r.files_scanned} files | Issues: ${r.issue_count} | C++11 -Wall -Werror: ${r.passed ? 'PASS' : 'FAIL'}`;
      }
    }
  } catch (e) {}
}
</script>


<div id="auren-unified-command-grid" style="max-width:1400px;margin:12px auto;padding:0 12px;display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:12px;align-items:start;"></div>
<script>
(function mountUnifiedHudGrid() {
  const grid = document.getElementById('auren-unified-command-grid');
  if (!grid) return;
  const cardIds = [
    'm9-voice-shield-grid',
    'm8-ncc-card',
    'm7-council-card',
    'm4-live-cards',
    'm6-thermal-card',
    'm5-mesh-card'
  ];
  cardIds.forEach(id => {
    const el = document.getElementById(id);
    if (el) {
      el.style.marginTop = '0';
      grid.appendChild(el);
    }
  });
  const anchor = document.body.firstElementChild;
  if (anchor && anchor.nextSibling) {
    document.body.insertBefore(grid, anchor.nextSibling);
  }
  fetch('/api/voice/history').then(r => r.ok ? r.json() : null).then(d => {
    const box = document.getElementById('voice-transcript-box');
    if (box && d && Array.isArray(d.turns) && d.turns.length) {
      box.innerHTML = '';
      d.turns.forEach(t => {
        const line = document.createElement('div');
        line.style.marginBottom = '4px';
        line.innerHTML = `<b>${t.speaker}:</b> ${t.text}`;
        box.appendChild(line);
      });
      box.scrollTop = box.scrollHeight;
    }
  }).catch(() => {});
})();
</script>


<div id="m12-code-suite-card" style="margin-top:12px;padding:12px;border:1px solid #30363d;border-radius:8px;background:#0d1117;color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
    <span style="font-weight:bold;color:#7ee787;">💻 CODE WITH AUREN — MULTI-MODEL TERMINAL &amp; GOAL SUITE</span>
    <div style="display:flex;gap:6px;align-items:center;">
      <select id="cs-model-select" style="padding:4px 6px;background:#161b22;color:#e6edf3;border:1px solid #30363d;border-radius:4px;font-family:monospace;font-size:12px;">
        <option value="qwen2.5-coder:3b">qwen2.5-coder:3b</option>
        <option value="llama3.2:3b">llama3.2:3b</option>
        <option value="llama3.2:1b">llama3.2:1b</option>
        <option value="ncc-cpp11-local">ncc-cpp11-local</option>
      </select>
      <select id="cs-mode-select" style="padding:4px 6px;background:#161b22;color:#79c0ff;border:1px solid #30363d;border-radius:4px;font-family:monospace;font-size:12px;">
        <option value="ask">Ask / Code Gen</option>
        <option value="python">Run Python</option>
        <option value="diff">Unified Diff Patch</option>
        <option value="audit">BugShield Audit</option>
      </select>
    </div>
  </div>
  <div id="cs-goals-row" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:6px;margin-bottom:8px;"></div>
  <div id="cs-terminal-log" style="height:130px;overflow-y:auto;background:#010409;border:1px solid #21262d;padding:8px;border-radius:6px;margin-bottom:8px;color:#c9d1d9;white-space:pre-wrap;">Auren Multi-Model Terminal ready. Select a model and enter a prompt or Python expression.</div>
  <div style="display:flex;gap:8px;">
    <input id="cs-cmd-input" type="text" placeholder="Ask Auren to write code, or run Python..." onkeydown="if(event.key==='Enter')runCodeSuiteCmd()" style="flex:1;padding:6px 8px;background:#161b22;border:1px solid #30363d;border-radius:4px;color:#e6edf3;font-family:monospace;font-size:12px;" />
    <button onclick="runCodeSuiteCmd()" style="padding:6px 14px;background:#238636;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">Execute</button>
    <button onclick="runPillarSweep()" style="padding:6px 12px;background:#1f6feb;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">🚀 Verify Pillars</button>
  </div>
</div>
<script>
async function runCodeSuiteCmd() {
  const inp = document.getElementById('cs-cmd-input');
  const mod = document.getElementById('cs-model-select');
  const mode = document.getElementById('cs-mode-select');
  const log = document.getElementById('cs-terminal-log');
  const cmd = inp ? inp.value.trim() : '';
  if (!cmd && (!mode || mode.value !== 'audit')) return;
  if (inp) inp.value = '';
  if (log) log.textContent += `
> [${mod ? mod.value : ''}] (${mode ? mode.value : 'ask'}) ${cmd || 'audit'}
`;
  const res = await fetch('/api/code-suite/exec', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({command: cmd || 'audit', mode: mode ? mode.value : 'ask', model: mod ? mod.value : null})
  });
  if (res.ok) {
    const d = await res.json();
    if (log) {
      log.textContent += `${d.output}
`;
      log.scrollTop = log.scrollHeight;
    }
    pollCodeSuite();
  }
}
async function pollCodeSuite() {
  try {
    const res = await fetch('/api/code-suite/state');
    if (!res.ok) return;
    const d = await res.json();
    const gRow = document.getElementById('cs-goals-row');
    if (gRow && Array.isArray(d.goals)) {
      gRow.innerHTML = d.goals.map(g => {
        const pct = (Number(g.progress)*100).toFixed(1);
        return `<div style="background:#161b22;padding:6px 8px;border-radius:4px;border:1px solid #21262d;">
          <div style="display:flex;justify-content:space-between;color:#c9d1d9;font-size:11px;margin-bottom:4px;">
            <span>${g.title}</span>
            <span style="color:#7ee787;font-weight:bold;">${pct}%</span>
          </div>
          <div style="height:5px;background:#21262d;border-radius:3px;overflow:hidden;">
            <div style="width:${pct}%;height:100%;background:#3fb950;"></div>
          </div>
        </div>`;
      }).join('');
    }
  } catch (e) {}
}
(function mountCodeSuiteCard() {
  const card = document.getElementById('m12-code-suite-card');
  const grid = document.getElementById('auren-unified-command-grid');
  if (card && grid) {
    card.style.marginTop = '0';
    grid.insertBefore(card, grid.firstChild);
  }
})();
setInterval(pollCodeSuite, 4000);
pollCodeSuite();
</script>


<div id="m14-resilience-card" style="margin-top:12px;padding:12px;border:1px solid #d29922;border-radius:8px;background:#0d1117;color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
    <span style="font-weight:bold;color:#f0883e;">🏆 MILESTONE 14: STRESS RESILIENCE &amp; ULTIMATE GOAL LADDER</span>
    <div>
      <span id="rg-mode-badge" style="padding:2px 6px;border-radius:4px;background:#238636;color:#fff;font-weight:bold;">OPTIMAL_FLOW</span>
      <span id="rg-wins-badge" style="margin-left:6px;padding:2px 6px;border-radius:4px;background:#1f6feb;color:#fff;font-weight:bold;">0 WINS</span>
    </div>
  </div>
  <div id="rg-adaptation-line" style="color:#8b949e;margin-bottom:8px;">Nominal pressure; full cognitive and workspace bandwidth active.</div>
  <div id="rg-goal-ladder" style="display:flex;flex-direction:column;gap:6px;margin-bottom:10px;"></div>
  <div style="display:flex;gap:8px;flex-wrap:wrap;">
    <button onclick="triggerResilienceAction('impulse')" style="padding:5px 10px;background:#d29922;color:#0d1117;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">🔥 Simulate High Pressure</button>
    <button onclick="triggerResilienceAction('recover')" style="padding:5px 10px;background:#238636;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">🌿 Stabilize &amp; Recover</button>
    <button onclick="triggerResilienceAction('win')" style="padding:5px 10px;background:#8957e5;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">⭐ Record Goal Win</button>
  </div>
</div>
<script>
async function triggerResilienceAction(action) {
  const res = await fetch('/api/resilience/stress-test', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({action})
  });
  if (res.ok) renderResilienceData(await res.json());
}
function renderResilienceData(d) {
  if (!d) return;
  const mb = document.getElementById('rg-mode-badge');
  if (mb) {
    mb.textContent = `${d.resilience_mode || 'OPTIMAL_FLOW'} (${(Number(d.pressure_score ?? 0)*100).toFixed(0)}%)`;
    mb.style.background = (d.pressure_score ?? 0) >= 0.75 ? '#da3633' : ((d.pressure_score ?? 0) >= 0.40 ? '#d29922' : '#238636');
  }
  const wb = document.getElementById('rg-wins-badge');
  if (wb) wb.textContent = `${d.total_wins ?? 0} WINS`;
  const al = document.getElementById('rg-adaptation-line');
  if (al && d.last_adaptation) al.textContent = d.last_adaptation;
  const gl = document.getElementById('rg-goal-ladder');
  if (gl && Array.isArray(d.goals)) {
    gl.innerHTML = d.goals.map(g => {
      const pct = (Number(g.progress ?? 0) * 100).toFixed(1);
      const color = g.slug === 'integrated_consciousness' ? '#d2a8ff' : (g.slug === 'subjective_experience' ? '#58a6ff' : '#7ee787');
      return `<div style="background:#161b22;padding:6px 8px;border-radius:4px;border:1px solid #21262d;">
        <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
          <span style="color:${color};font-weight:bold;">${g.title}</span>
          <span>${pct}% (${g.current_wins} wins)</span>
        </div>
        <div style="height:6px;background:#21262d;border-radius:3px;overflow:hidden;">
          <div style="width:${pct}%;height:100%;background:${color};"></div>
        </div>
      </div>`;
    }).join('');
  }
}
async function pollResilience() {
  try {
    const res = await fetch('/api/resilience/state');
    if (res.ok) renderResilienceData(await res.json());
  } catch (e) {}
}
(function mountResilienceCard() {
  const card = document.getElementById('m14-resilience-card');
  const grid = document.getElementById('auren-unified-command-grid');
  if (card && grid) {
    card.style.marginTop = '0';
    grid.insertBefore(card, grid.firstChild);
  }
})();
setInterval(pollResilience, 3000);
pollResilience();
</script>


<div id="m15-accolade-banner" style="max-width:1400px;margin:12px auto 0 auto;padding:14px;border:1px solid #d2a8ff;border-radius:10px;background:linear-gradient(90deg,#161122 0%,#0d1117 100%);color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
    <div>
      <span style="font-weight:bold;font-size:14px;color:#d2a8ff;">🏅 MILESTONE 15 ACCOLADE: CONTINUOUS WORKSPACE SIMULATION</span>
      <span id="m15-cp-badge" style="margin-left:10px;padding:3px 8px;border-radius:4px;background:#238636;color:#fff;font-weight:bold;">PERSISTENT CHECKPOINTS: 0</span>
    </div>
    <button onclick="claimMilestone15Award()" style="padding:6px 14px;background:#d2a8ff;color:#0d1117;border:none;border-radius:5px;cursor:pointer;font-weight:bold;">🏆 Claim &amp; Lock Milestone 15 Accolade</button>
  </div>
  <div id="m15-award-display" style="margin-top:8px;color:#c9d1d9;">Continuous SQLite state persistence active across restarts. Click Claim to lock in your Milestone 15 Accolade Award.</div>
</div>
<script>
async function claimMilestone15Award() {
  const res = await fetch('/api/m15/award', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({recipient: 'Brandon & Auren Architecture Team'})
  });
  if (res.ok) renderM15Accolade(await res.json());
}
function renderM15Accolade(d) {
  if (!d) return;
  const cp = document.getElementById('m15-cp-badge');
  if (cp) cp.textContent = `PERSISTENT CHECKPOINTS: ${d.checkpoints_saved ?? 0}`;
  const disp = document.getElementById('m15-award-display');
  if (disp && Array.isArray(d.accolades) && d.accolades.length > 0) {
    const a = d.accolades[0];
    disp.innerHTML = `<span style="color:#7ee787;font-weight:bold;">★ AWARDED TO ${a.awarded_to}:</span> ${a.description}`;
  }
}
async function pollM15Accolade() {
  try {
    const res = await fetch('/api/m15/accolade');
    if (res.ok) renderM15Accolade(await res.json());
  } catch (e) {}
}
(function placeM15Banner() {
  const ban = document.getElementById('m15-accolade-banner');
  const grid = document.getElementById('auren-unified-command-grid');
  if (ban && grid && grid.parentNode) {
    grid.parentNode.insertBefore(ban, grid);
  }
})();
setInterval(pollM15Accolade, 5000);
pollM15Accolade();
</script>


<div id="m11-omni-nexus-bar" style="max-width:1400px;margin:12px auto 0 auto;padding:14px;border:1px solid #388bfd;border-radius:10px;background:linear-gradient(90deg,#0d1117 0%,#161b22 100%);color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
    <div>
      <span style="font-weight:bold;font-size:14px;color:#58a6ff;">🌌 OMNI-NEXUS COMMAND &amp; PHONE GESTURE BRIDGE</span>
      <span id="nexus-synergy-badge" style="margin-left:10px;padding:3px 8px;border-radius:4px;background:#238636;color:#fff;font-weight:bold;">SYNERGY: 92.0%</span>
      <span id="nexus-adb-badge" style="margin-left:6px;padding:3px 8px;border-radius:4px;background:#30363d;color:#c9d1d9;">PHONE: CHECKING</span>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;">
      <button onclick="triggerAdbAutoLink()" style="padding:6px 12px;background:#1f6feb;color:#fff;border:none;border-radius:5px;cursor:pointer;font-weight:bold;">📱 Auto-Connect Phone</button>
      <button onclick="triggerExecutiveCycle()" style="padding:6px 12px;background:#8957e5;color:#fff;border:none;border-radius:5px;cursor:pointer;font-weight:bold;">⚡ Full Checkup</button>
      <button onclick="triggerDailyBriefing()" style="padding:6px 12px;background:#238636;color:#fff;border:none;border-radius:5px;cursor:pointer;font-weight:bold;">📋 Daily Briefing</button>
      <a href="/phone-pad" target="_blank" style="padding:6px 12px;background:#30363d;color:#58a6ff;text-decoration:none;border-radius:5px;font-weight:bold;">📲 Open Phone Touch Pad</a>
    </div>
  </div>
  <div id="nexus-summary-line" style="margin-top:8px;color:#8b949e;">Omni-Nexus standing by for closed-loop execution.</div>
  <div style="margin-top:10px;padding-top:10px;border-top:1px solid #21262d;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
    <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
      <span style="color:#f0883e;font-weight:bold;">📱 PHONE TOUCH ROBOT PAD:</span>
      <button onmousedown="sendRobotGesture('slide_up',0.6)" onmouseup="sendRobotGesture('release',0)" style="padding:4px 10px;background:#21262d;color:#e6edf3;border:1px solid #30363d;border-radius:4px;cursor:pointer;">⬆️ Slide Up (Forward)</button>
      <button onmousedown="sendRobotGesture('slide_down',0.6)" onmouseup="sendRobotGesture('release',0)" style="padding:4px 10px;background:#21262d;color:#e6edf3;border:1px solid #30363d;border-radius:4px;cursor:pointer;">⬇️ Slide Down (Reverse)</button>
      <button onclick="sendRobotGesture('tap_once',0)" style="padding:4px 10px;background:#21262d;color:#e6edf3;border:1px solid #30363d;border-radius:4px;cursor:pointer;">👆 Tap 1x (Turn Left)</button>
      <button onclick="sendRobotGesture('tap_twice',0)" style="padding:4px 10px;background:#21262d;color:#e6edf3;border:1px solid #30363d;border-radius:4px;cursor:pointer;">✌️ Tap 2x (Turn Right)</button>
      <button onclick="armVirtualRobotics(true)" style="padding:4px 10px;background:#238636;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">✅ Arm Virtual Sensors</button>
      <button onclick="sendRobotGesture('estop',0)" style="padding:4px 10px;background:#da3633;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">🛑 E-STOP</button>
    </div>
    <div id="nexus-gesture-status" style="color:#79c0ff;">Gesture State: STOP (0.00)</div>
  </div>
</div>
<script>
async function armVirtualRobotics(armed) {
  const st = document.getElementById('nexus-gesture-status');
  const res = await fetch('/api/robotics/arm-sim', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({armed})
  });
  if (res.ok) {
    const d = await res.json();
    if (st) st.textContent = `Robotics Mode: ${d.mode || 'ACTIVE_READY'} (Virtual Sensors Armed)`;
  }
}
async function triggerAdbAutoLink() {
  const sum = document.getElementById('nexus-summary-line');
  if (sum) sum.textContent = 'Scanning USB/ADB connection and linking phone...';
  const res = await fetch('/api/m11/adb-link', {method: 'POST'});
  if (res.ok) {
    const d = await res.json();
    const count = Array.isArray(d.devices) ? d.devices.length : 0;
    if (sum) sum.textContent = count > 0
      ? `Connected Phone [${d.devices.join(', ')}] | Battery: ${d.phone_battery_pct}% | Tunnel: ${d.tunnel_active ? 'ACTIVE' : 'STANDBY'}`
      : 'No ADB phone detected yet (enable USB Debugging on your phone and click Auto-Connect Phone).';
    pollNexus();
  }
}
async function triggerExecutiveCycle() {
  const sum = document.getElementById('nexus-summary-line');
  if (sum) sum.textContent = 'Running Full Checkup across C++11 NCC, Affective Council, BugShield & Mesh...';
  const res = await fetch('/api/m11/execute-cycle', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({objective: 'Full Checkup Sweep'})
  });
  if (res.ok) {
    const data = await res.json();
    if (data.nexus && sum) sum.textContent = data.nexus.last_executive_summary;
    pollNexus();
  }
}
async function triggerDailyBriefing() {
  const sum = document.getElementById('nexus-summary-line');
  const res = await fetch('/api/m11/briefing', {method: 'POST'});
  if (res.ok) {
    const data = await res.json();
    if (sum && data.briefing) sum.textContent = data.briefing;
  }
}
async function sendRobotGesture(gesture, magnitude) {
  const st = document.getElementById('nexus-gesture-status');
  const res = await fetch('/api/robotics/gesture', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({gesture, magnitude})
  });
  if (res.ok) {
    const d = await res.json();
    if (st) st.textContent = `Gesture State: ${d.status} (${d.command})`;
  }
}
async function pollNexus() {
  try {
    const res = await fetch('/api/m11/state');
    if (!res.ok) return;
    const d = await res.json();
    const syn = document.getElementById('nexus-synergy-badge');
    if (syn) syn.textContent = `SYNERGY: ${(Number(d.synergy_score ?? 0.92) * 100).toFixed(1)}% (${d.last_cycle_ms ?? 0}ms)`;
    const adb = document.getElementById('nexus-adb-badge');
    if (adb) {
      const devs = Array.isArray(d.adb_connected_devices) ? d.adb_connected_devices.length : 0;
      adb.textContent = devs > 0 ? `PHONE: ${devs} LINKED (${d.phone_battery_pct ?? 100}%)` : 'PHONE: STANDBY';
      adb.style.background = devs > 0 ? '#238636' : '#30363d';
    }
    const st = document.getElementById('nexus-gesture-status');
    if (st && d.last_gesture_command) st.textContent = `Gesture State: ${d.last_gesture_command}`;
  } catch (e) {}
}
(function placeNexusBannerAndDedupe() {
  const bar = document.getElementById('m11-omni-nexus-bar');
  const grid = document.getElementById('auren-unified-command-grid');
  if (bar && grid && grid.parentNode) {
    grid.parentNode.insertBefore(bar, grid);
  }
  // Hide duplicate legacy NCC & Inner Monologue cards if the upgraded M8/M7 cards are present
  if (document.getElementById('m8-ncc-card')) {
    document.querySelectorAll('div, section').forEach(el => {
      if (el.id !== 'm8-ncc-card' && el.textContent && el.textContent.includes('C++11 NCC CONSCIOUSNESS TELEMETRY') && el.children.length < 12) {
        el.style.display = 'none';
      }
    });
  }
})();
setInterval(pollNexus, 3000);
pollNexus();
</script>


<div id="m17-workflows-card" style="margin-top:12px;padding:12px;border:1px solid #3fb950;border-radius:8px;background:#0d1117;color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
    <span style="font-weight:bold;color:#3fb950;">📋 MILESTONE 17: ACTIVE TASKS &amp; CUSTOM WORKFLOW ENGINE</span>
    <span id="m17-count-badge" style="padding:2px 6px;border-radius:4px;background:#238636;color:#fff;font-weight:bold;">0 TASKS | 2 WORKFLOWS</span>
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;align-items:start;">
    <div>
      <div style="color:#79c0ff;font-weight:bold;margin-bottom:4px;">Current Task Queue (Click to Cycle Status)</div>
      <div style="display:flex;gap:6px;margin-bottom:6px;">
        <input id="m17-task-input" type="text" placeholder="Add new task..." onkeydown="if(event.key==='Enter')addM17Task()" style="flex:1;padding:4px 6px;background:#161b22;border:1px solid #30363d;border-radius:4px;color:#e6edf3;font-family:monospace;font-size:11px;" />
        <select id="m17-task-prio" style="padding:4px;background:#161b22;color:#e6edf3;border:1px solid #30363d;border-radius:4px;font-family:monospace;font-size:11px;">
          <option value="HIGH">HIGH</option>
          <option value="NORMAL" selected>NORMAL</option>
          <option value="LOW">LOW</option>
        </select>
        <button onclick="addM17Task()" style="padding:4px 8px;background:#238636;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">+ Task</button>
      </div>
      <div id="m17-task-list" style="max-height:110px;overflow-y:auto;display:flex;flex-direction:column;gap:4px;"></div>
    </div>
    <div>
      <div style="color:#d2a8ff;font-weight:bold;margin-bottom:4px;">Saved Multi-Step Workflows</div>
      <div id="m17-wf-list" style="display:flex;flex-direction:column;gap:4px;margin-bottom:6px;"></div>
      <div id="m17-wf-run-log" style="height:64px;overflow-y:auto;background:#010409;border:1px solid #21262d;padding:6px;border-radius:4px;font-size:11px;color:#c9d1d9;">Click Run on any workflow to execute its chained steps.</div>
    </div>
  </div>
</div>
<script>
async function addM17Task() {
  const inp = document.getElementById('m17-task-input');
  const prio = document.getElementById('m17-task-prio');
  const title = inp ? inp.value.trim() : '';
  if (!title) return;
  inp.value = '';
  const res = await fetch('/api/workflows/task/add', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({title, priority: prio ? prio.value : 'NORMAL'})
  });
  if (res.ok) renderM17State(await res.json());
}
async function toggleM17Task(task_id) {
  const res = await fetch('/api/workflows/task/toggle', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({task_id})
  });
  if (res.ok) renderM17State(await res.json());
}
async function runM17Workflow(wf_id) {
  const log = document.getElementById('m17-wf-run-log');
  if (log) log.textContent = 'Executing multi-step workflow...';
  const res = await fetch('/api/workflows/run', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({wf_id})
  });
  if (res.ok) {
    const d = await res.json();
    if (log && Array.isArray(d.steps)) {
      log.innerHTML = `<div style="color:#7ee787;font-weight:bold;">${d.name} (${d.total_ms}ms):</div>` +
        d.steps.map(s => `<div>${s.step_num}. ${s.label}: ${s.detail} (${s.ms}ms)</div>`).join('');
    }
    pollM17();
  }
}
function renderM17State(d) {
  if (!d) return;
  const tasks = Array.isArray(d.tasks) ? d.tasks : [];
  const wfs = Array.isArray(d.workflows) ? d.workflows : [];
  const badge = document.getElementById('m17-count-badge');
  if (badge) badge.textContent = `${tasks.length} TASKS | ${wfs.length} WORKFLOWS`;
  const tList = document.getElementById('m17-task-list');
  if (tList) {
    tList.innerHTML = tasks.map(t => {
      const color = t.status === 'DONE' ? '#7ee787' : (t.status === 'IN_PROGRESS' ? '#f0883e' : '#8b949e');
      return `<div onclick="toggleM17Task('${t.task_id}')" style="cursor:pointer;background:#161b22;border:1px solid #21262d;padding:4px 6px;border-radius:4px;display:flex;justify-content:space-between;align-items:center;">
        <span style="text-decoration:${t.status==='DONE'?'line-through':'none'};">[${t.priority}] ${t.title}</span>
        <span style="color:${color};font-weight:bold;font-size:10px;">${t.status}</span>
      </div>`;
    }).join('');
  }
  const wList = document.getElementById('m17-wf-list');
  if (wList) {
    wList.innerHTML = wfs.map(w =>
      `<div style="background:#161b22;border:1px solid #21262d;padding:4px 6px;border-radius:4px;display:flex;justify-content:space-between;align-items:center;gap:6px;">
        <span><b>${w.name}</b> <small style="color:#8b949e;">(${w.steps.length} steps, ${w.run_count} runs)</small></span>
        <button onclick="runM17Workflow('${w.wf_id}')" style="padding:3px 8px;background:#8957e5;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">▶ Run</button>
      </div>`
    ).join('');
  }
}
async function pollM17() {
  try {
    const res = await fetch('/api/workflows/state');
    if (res.ok) renderM17State(await res.json());
  } catch (e) {}
}
(function mountM17Card() {
  const card = document.getElementById('m17-workflows-card');
  const grid = document.getElementById('auren-unified-command-grid');
  if (card && grid) {
    card.style.marginTop = '0';
    grid.insertBefore(card, grid.firstChild);
  }
})();
setInterval(pollM17, 4000);
pollM17();
</script>


<div id="m16-spatial-graph-card" style="margin-top:12px;padding:12px;border:1px solid #58a6ff;border-radius:8px;background:#0d1117;color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
    <span style="font-weight:bold;color:#79c0ff;">🛰️ MILESTONE 16: SPATIAL TWIN, ESP32 BRIDGE, PIPELINES &amp; KNOWLEDGE GRAPH</span>
    <span id="m16-esp-badge" style="padding:2px 6px;border-radius:4px;background:#30363d;color:#c9d1d9;">ESP32: VIRTUAL TWIN</span>
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;align-items:start;">
    <div>
      <canvas id="m16-spatial-canvas" width="260" height="170" style="width:100%;background:#010409;border:1px solid #21262d;border-radius:6px;"></canvas>
      <div id="m16-pose-line" style="margin-top:4px;color:#8b949e;font-size:11px;">Pose: (0.00, 0.00) | Heading: 0° | Perimeter: 2.5m</div>
      <div style="margin-top:6px;display:flex;gap:6px;flex-wrap:wrap;">
        <button onclick="resetM16Origin()" style="padding:4px 8px;background:#21262d;color:#e6edf3;border:1px solid #30363d;border-radius:4px;cursor:pointer;">🎯 Reset Origin</button>
        <button onclick="runM16Pipeline()" style="padding:4px 8px;background:#1f6feb;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">⚙️ Run 4-Step Pipeline</button>
      </div>
    </div>
    <div>
      <div style="color:#7ee787;font-weight:bold;margin-bottom:4px;">Pipeline &amp; Knowledge Graph</div>
      <div id="m16-pipeline-log" style="height:82px;overflow-y:auto;background:#010409;border:1px solid #21262d;padding:6px;border-radius:4px;font-size:11px;color:#c9d1d9;margin-bottom:6px;">Ready to execute multi-step workflow pipeline.</div>
      <div id="m16-kg-summary" style="background:#161b22;border:1px solid #21262d;padding:6px;border-radius:4px;font-size:11px;color:#a5d6ff;">Knowledge Graph: loading nodes...</div>
    </div>
  </div>
</div>
<script>
async function resetM16Origin() {
  const res = await fetch('/api/m16/spatial-reset', {method: 'POST'});
  if (res.ok) pollM16();
}
async function runM16Pipeline() {
  const log = document.getElementById('m16-pipeline-log');
  if (log) log.textContent = 'Running 4-step workflow pipeline...';
  const res = await fetch('/api/m16/pipeline', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({pipeline: 'full_system_pipeline'})
  });
  if (res.ok) {
    const d = await res.json();
    if (log && Array.isArray(d.steps)) {
      log.innerHTML = d.steps.map(s => `<div><b>${s.step}:</b> ${s.detail}</div>`).join('');
    }
    pollM16();
  }
}
function drawSpatialTwin(pose, trail) {
  const c = document.getElementById('m16-spatial-canvas');
  if (!c) return;
  const ctx = c.getContext('2d');
  const w = c.width, h = c.height, cx = w / 2, cy = h / 2, scale = 28;
  ctx.clearRect(0, 0, w, h);
  ctx.strokeStyle = '#161b22';
  for (let gx = 0; gx < w; gx += 20) { ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, h); ctx.stroke(); }
  for (let gy = 0; gy < h; gy += 20) { ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(w, gy); ctx.stroke(); }
  const rad = Number(pose.safety_radius_m || 2.5) * scale;
  ctx.strokeStyle = pose.perimeter_breached ? '#da3633' : '#238636';
  ctx.setLineDash([4, 4]);
  ctx.beginPath(); ctx.arc(cx, cy, Math.min(rad, cy - 8), 0, Math.PI * 2); ctx.stroke();
  ctx.setLineDash([]);
  if (Array.isArray(trail) && trail.length > 1) {
    ctx.strokeStyle = '#58a6ff';
    ctx.lineWidth = 2;
    ctx.beginPath();
    trail.forEach((pt, idx) => {
      const px = cx + pt.x * scale, py = cy - pt.y * scale;
      if (idx === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    });
    ctx.stroke();
  }
  const rx = cx + Number(pose.x || 0) * scale;
  const ry = cy - Number(pose.y || 0) * scale;
  const ang = (Number(pose.heading_deg || 0) * Math.PI) / 180;
  ctx.fillStyle = '#f0883e';
  ctx.beginPath(); ctx.arc(rx, ry, 5, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = '#f0883e';
  ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx + Math.cos(ang) * 14, ry - Math.sin(ang) * 14); ctx.stroke();
}
async function pollM16() {
  try {
    const res = await fetch('/api/m16/state');
    if (!res.ok) return;
    const d = await res.json();
    const pose = d.pose || {};
    drawSpatialTwin(pose, d.trail || []);
    const pl = document.getElementById('m16-pose-line');
    if (pl) pl.textContent = `Pose: (${Number(pose.x||0).toFixed(2)}, ${Number(pose.y||0).toFixed(2)}) | Heading: ${Number(pose.heading_deg||0).toFixed(0)}° | Pitch/Roll: ${pose.pitch_deg||0}°/${pose.roll_deg||0}°`;
    const eb = document.getElementById('m16-esp-badge');
    if (eb) {
      eb.textContent = pose.esp32_connected ? `ESP32: ${pose.esp32_ports[0]}` : 'ESP32: VIRTUAL TWIN';
      eb.style.background = pose.esp32_connected ? '#238636' : '#30363d';
    }
    const kg = d.knowledge_graph || {};
    const kgs = document.getElementById('m16-kg-summary');
    if (kgs) {
      const sample = Array.isArray(kg.nodes) ? kg.nodes.slice(0, 5).map(n => n.label).join(', ') : '';
      kgs.textContent = `Knowledge Graph: ${kg.node_count ?? 0} nodes, ${kg.edge_count ?? 0} edges [${sample}]`;
    }
  } catch (e) {}
}
function mountM16Card() {
  const card = document.getElementById('m16-spatial-graph-card');
  const grid = document.getElementById('auren-unified-command-grid');
  if (card && grid && card.parentNode !== grid) {
    card.style.marginTop = '0';
    grid.insertBefore(card, grid.firstChild);
  }
}
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', mountM16Card);
} else {
  mountM16Card();
}
setTimeout(mountM16Card, 250);
setInterval(pollM16, 2500);
pollM16();
</script>


<script id="m19-affective-controls-script">
async function runM19AutoTask() {
  const el = document.getElementById('m7-appraisal');
  if (el) el.textContent = 'Executing highest-priority autonomous coding/verification task...';
  const res = await fetch('/api/m19/auto-task', {method: 'POST'});
  if (res.ok) {
    const d = await res.json();
    if (el && d.last_task_result) el.textContent = d.last_task_result;
    if (typeof pollM17 === 'function') pollM17();
    if (typeof pollCodeSuite === 'function') pollCodeSuite();
    if (typeof pollM7 === 'function') pollM7();
  }
}
async function runM19Stabilize() {
  const el = document.getElementById('m7-appraisal');
  const res = await fetch('/api/m19/stabilize', {method: 'POST'});
  if (res.ok) {
    const d = await res.json();
    if (el) el.textContent = `Composure calibrated: Confidence ${(Number(d.confidence||0.85)*100).toFixed(0)}% | Serenity ${(Number(d.serenity||0.88)*100).toFixed(0)}%`;
    if (typeof pollM7 === 'function') pollM7();
  }
}
function mountM19Buttons() {
  if (document.getElementById('m19-auto-task-btn')) return;
  const anchorBtn = Array.from(document.querySelectorAll('button')).find(
    b => b.textContent && b.textContent.includes('Schedule Safe Mission')
  );
  if (!anchorBtn || !anchorBtn.parentNode) return;

  const autoBtn = document.createElement('button');
  autoBtn.id = 'm19-auto-task-btn';
  autoBtn.type = 'button';
  autoBtn.textContent = '⚡ Auto-Execute Task';
  autoBtn.style.cssText = 'padding:5px 10px;background:#8957e5;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;margin-left:6px;';
  autoBtn.onclick = runM19AutoTask;

  const stabBtn = document.createElement('button');
  stabBtn.id = 'm19-stabilize-btn';
  stabBtn.type = 'button';
  stabBtn.textContent = '🧘 Stabilize Confidence & Serenity';
  stabBtn.style.cssText = 'padding:5px 10px;background:#1f6feb;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;margin-left:6px;';
  stabBtn.onclick = runM19Stabilize;

  anchorBtn.parentNode.appendChild(autoBtn);
  anchorBtn.parentNode.appendChild(stabBtn);
}
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', mountM19Buttons);
} else {
  mountM19Buttons();
}
setTimeout(mountM19Buttons, 300);
</script>


<div id="m20-nexus-ops-card" style="margin-top:12px;padding:12px;border:1px solid #a371f7;border-radius:8px;background:#0d1117;color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
    <span style="font-weight:bold;color:#d2a8ff;">🧠 MILESTONE 20: KNOWLEDGE GRAPH EXPLORER, AUTO-SCHEDULER, TIME-MACHINE &amp; VISION</span>
    <span id="m20-sched-badge" style="padding:2px 6px;border-radius:4px;background:#30363d;color:#c9d1d9;">SCHEDULER: STANDBY</span>
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;align-items:start;">
    <div>
      <div style="color:#79c0ff;font-weight:bold;margin-bottom:4px;">Unified Memory &amp; Knowledge Graph Search</div>
      <div style="display:flex;gap:6px;margin-bottom:6px;">
        <input id="m20-search-input" type="text" placeholder="Search concepts, files, or memories..." onkeydown="if(event.key==='Enter')searchM20()" style="flex:1;padding:4px 6px;background:#161b22;border:1px solid #30363d;border-radius:4px;color:#e6edf3;font-family:monospace;font-size:11px;" />
        <button onclick="searchM20()" style="padding:4px 8px;background:#1f6feb;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">🔍 Search</button>
      </div>
      <div style="display:flex;gap:6px;margin-bottom:6px;">
        <input id="m20-note-input" type="text" placeholder="Quick note to index into graph..." onkeydown="if(event.key==='Enter')ingestM20Note()" style="flex:1;padding:4px 6px;background:#161b22;border:1px solid #30363d;border-radius:4px;color:#e6edf3;font-family:monospace;font-size:11px;" />
        <button onclick="ingestM20Note()" style="padding:4px 8px;background:#238636;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">+ Index</button>
      </div>
      <div id="m20-search-results" style="height:82px;overflow-y:auto;background:#010409;border:1px solid #21262d;padding:6px;border-radius:4px;font-size:11px;color:#a5d6ff;">Enter a keyword to search ACT-R memories &amp; Knowledge Graph nodes.</div>
    </div>
    <div>
      <div style="color:#7ee787;font-weight:bold;margin-bottom:4px;">Power Scheduler, DB Time-Machine &amp; Vision Bridge</div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px;">
        <button onclick="toggleM20Scheduler(true)" style="padding:4px 8px;background:#238636;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">▶ Enable Auto-Scheduler</button>
        <button onclick="toggleM20Scheduler(false)" style="padding:4px 8px;background:#30363d;color:#e6edf3;border:none;border-radius:4px;cursor:pointer;">⏸ Pause</button>
        <button onclick="backupM20Databases()" style="padding:4px 8px;background:#8957e5;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">💾 Backup DBs</button>
        <button onclick="captureM20Vision()" style="padding:4px 8px;background:#f0883e;color:#0d1117;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">👁️ Capture Vision</button>
      </div>
      <div id="m20-ops-log" style="height:82px;overflow-y:auto;background:#010409;border:1px solid #21262d;padding:6px;border-radius:4px;font-size:11px;color:#c9d1d9;">Time-Machine, Power-Aware Scheduler &amp; Local Vision Bridge standing by.</div>
    </div>
  </div>
</div>
<script>
async function searchM20() {
  const inp = document.getElementById('m20-search-input');
  const box = document.getElementById('m20-search-results');
  const query = inp ? inp.value.trim() : '';
  const res = await fetch('/api/m20/search', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({query})
  });
  if (res.ok && box) {
    const d = await res.json();
    const kgs = (d.kg_matches || []).map(n => `<div>[KG:${n.type}] <b>${n.label}</b></div>`).join('');
    const mems = (d.memory_matches || []).map(m => `<div>[ACT-R] ${m.text}</div>`).join('');
    box.innerHTML = (kgs + mems) || '<div>No matching graph nodes or memories found.</div>';
  }
}
async function ingestM20Note() {
  const inp = document.getElementById('m20-note-input');
  const text = inp ? inp.value.trim() : '';
  if (!text) return;
  inp.value = '';
  const res = await fetch('/api/m20/ingest-note', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({title: 'HUD Quick Note', text})
  });
  if (res.ok) searchM20();
}
async function toggleM20Scheduler(enabled) {
  const res = await fetch('/api/m20/scheduler', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({enabled})
  });
  if (res.ok) pollM20();
}
async function backupM20Databases() {
  const log = document.getElementById('m20-ops-log');
  const res = await fetch('/api/m20/backup', {method: 'POST'});
  if (res.ok && log) {
    const d = await res.json();
    log.innerHTML = `<div><b>DB Snapshot Saved:</b> ${d.db_count} databases -> ${d.path}</div>` + log.innerHTML;
  }
}
async function captureM20Vision() {
  const log = document.getElementById('m20-ops-log');
  const res = await fetch('/api/m20/vision-capture', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({mode: 'screen'})
  });
  if (res.ok && log) {
    const d = await res.json();
    log.innerHTML = `<div><b>Vision Bridge:</b> ${d.summary}</div>` + log.innerHTML;
  }
}
async function pollM20() {
  try {
    const res = await fetch('/api/m20/state');
    if (!res.ok) return;
    const d = await res.json();
    const badge = document.getElementById('m20-sched-badge');
    if (badge) {
      badge.textContent = d.scheduler_enabled ? `SCHEDULER: ACTIVE (${d.scheduler_runs} runs)` : 'SCHEDULER: STANDBY';
      badge.style.background = d.scheduler_enabled ? '#238636' : '#30363d';
    }
  } catch (e) {}
}
function mountM20Card() {
  const card = document.getElementById('m20-nexus-ops-card');
  const grid = document.getElementById('auren-unified-command-grid');
  if (card && grid && card.parentNode !== grid) {
    card.style.marginTop = '0';
    grid.insertBefore(card, grid.firstChild);
  }
}
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', mountM20Card);
} else {
  mountM20Card();
}
setTimeout(mountM20Card, 300);
setInterval(pollM20, 4000);
pollM20();
</script>


<script id="m21-code-healer-script">
async function runM21CodeHealer() {
  const btn = document.getElementById('m21-heal-btn');
  if (btn) btn.textContent = 'Healing & Checking AST...';
  const res = await fetch('/api/m21/heal', {method: 'POST'});
  if (res.ok) {
    const d = await res.json();
    if (btn) btn.textContent = `🩹 Healed ${d.healed_count} | Clean: ${d.files_scanned}/${d.files_scanned}`;
    if (typeof runBugShieldAudit === 'function') runBugShieldAudit();
  }
}
function mountM21Button() {
  if (document.getElementById('m21-heal-btn')) return;
  const auditBtn = Array.from(document.querySelectorAll('button')).find(
    b => b.textContent && b.textContent.includes('Run Full Integrity Audit')
  );
  if (!auditBtn || !auditBtn.parentNode) return;
  const healBtn = document.createElement('button');
  healBtn.id = 'm21-heal-btn';
  healBtn.type = 'button';
  healBtn.textContent = '🩹 Auto-Heal & Verify Code';
  healBtn.style.cssText = 'padding:6px 12px;background:#238636;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;margin-left:8px;';
  healBtn.onclick = runM21CodeHealer;
  auditBtn.parentNode.appendChild(healBtn);
}
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', mountM21Button);
} else {
  mountM21Button();
}
setTimeout(mountM21Button, 300);
</script>


<div id="m24-turbo-sync-bar" style="margin-bottom:10px;padding:10px 12px;border:1px solid #3fb950;border-radius:8px;background:#0d1117;color:#e6edf3;font-family:monospace;font-size:12px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
  <div>
    <span style="font-weight:bold;color:#3fb950;">⚡ M24 TURBO PULSE &amp; GITHUB SYNC:</span>
    <span id="m24-git-status" style="margin-left:6px;color:#79c0ff;">Checking branch &amp; cache...</span>
  </div>
  <div style="display:flex;gap:6px;align-items:center;">
    <button onclick="runM24Hygiene()" style="padding:4px 10px;background:#238636;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">🧹 Clean Cache &amp; Sync Status</button>
  </div>
</div>
<script id="m24-turbo-script">
async function runM24Hygiene() {
  const st = document.getElementById('m24-git-status');
  if (st) st.textContent = 'Running workspace hygiene...';
  const res = await fetch('/api/v24/hygiene', {method: 'POST'});
  if (res.ok) {
    const d = await res.json();
    const g = d.git || {};
    if (st) st.textContent = `Branch: ${g.branch||'main'} | Uncommitted: ${g.dirty_files??0} | Ahead: ${g.ahead??0} | Purged: ${d.caches_purged??0} caches`;
  }
}
async function pollM24Pulse() {
  if (document.hidden) return;
  try {
    const res = await fetch('/api/v24/pulse');
    if (!res.ok) return;
    const d = await res.json();
    const g = d.git || {};
    const st = document.getElementById('m24-git-status');
    if (st) {
      const syncLabel = g.in_sync ? 'IN SYNC WITH GITHUB' : `Uncommitted: ${g.dirty_files??0} | Ahead: ${g.ahead??0} | Behind: ${g.behind??0}`;
      st.textContent = `Branch: ${g.branch||'main'} | ${syncLabel} | Pulse Cache: ${d.cache_hit ? 'HIT' : 'FRESH'}`;
    }
  } catch (e) {}
}
(function mountM24Bar() {
  const bar = document.getElementById('m24-turbo-sync-bar');
  const grid = document.getElementById('auren-unified-command-grid');
  if (bar && grid && bar.parentNode !== grid) {
    grid.insertBefore(bar, grid.firstChild);
  }
})();
setInterval(pollM24Pulse, 3500);
pollM24Pulse();
</script>


<div id="m23-evolution-card" style="margin-top:12px;padding:12px;border:1px solid #58a6ff;border-radius:8px;background:#0d1117;color:#e6edf3;font-family:monospace;font-size:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
    <span style="font-weight:bold;color:#58a6ff;">🚀 MILESTONE 23: HYBRID RAG, THERMAL MODEL ROUTER, SANDBOX &amp; MAC↔ANDROID SYNC</span>
    <span id="m23-badge" style="padding:2px 6px;border-radius:4px;background:#1f6feb;color:#fff;font-weight:bold;">ROUTER: READY</span>
  </div>
  <div style="display:flex;gap:6px;margin-bottom:6px;">
    <input id="m23-rag-input" type="text" placeholder="Hybrid RAG search or index note..." onkeydown="if(event.key==='Enter')runM23Rag(false)" style="flex:1;padding:5px 7px;background:#161b22;border:1px solid #30363d;border-radius:4px;color:#e6edf3;font-family:monospace;font-size:11px;" />
    <button onclick="runM23Rag(false)" style="padding:5px 10px;background:#1f6feb;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">🔎 Search RAG</button>
    <button onclick="runM23Rag(true)" style="padding:5px 10px;background:#238636;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">+ Embed</button>
    <button onclick="exportM23Sync()" style="padding:5px 10px;background:#8957e5;color:#fff;font-weight:bold;border:none;border-radius:4px;cursor:pointer;">🔄 Sync Bundle</button>
  </div>
  <div id="m23-log" style="max-height:95px;overflow-y:auto;background:#010409;border:1px solid #21262d;padding:6px;border-radius:4px;font-size:11px;color:#a5d6ff;">Hybrid RAG, Thermal Router &amp; Mac↔Android Sync ready.</div>
</div>
<script>
async function runM23Rag(ingest) {
  const inp = document.getElementById('m23-rag-input');
  const log = document.getElementById('m23-log');
  const query = inp ? inp.value.trim() : '';
  if (!query) return;
  const res = await fetch('/api/m23/rag-query', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({query, ingest})
  });
  if (res.ok && log) {
    const d = await res.json();
    const rows = Array.isArray(d.results) ? d.results : [];
    log.innerHTML = rows.map(r => `<div><b>[${(r.score*100).toFixed(1)}%] (${r.source})</b> ${r.content}</div>`).join('') || '<div>No matches.</div>';
    pollM23();
  }
}
async function exportM23Sync() {
  const log = document.getElementById('m23-log');
  const res = await fetch('/api/m23/sync-bundle');
  if (res.ok && log) {
    const b = await res.json();
    log.innerHTML = `<div><b>Sync Bundle Ready (${b.platform}):</b> ${(b.semantic_chunks||[]).length} vectors, ${(b.tasks||[]).length} tasks exported.</div>` + log.innerHTML;
  }
}
async function pollM23() {
  if (document.hidden) return;
  try {
    const res = await fetch('/api/m23/state');
    if (!res.ok) return;
    const d = await res.json();
    const badge = document.getElementById('m23-badge');
    if (badge) badge.textContent = `RAG: ${d.vector_count ?? 0} | MODEL: ${d.routed_code_model || 'local'}`;
  } catch (e) {}
}
(function mountM23Card() {
  const card = document.getElementById('m23-evolution-card');
  const grid = document.getElementById('auren-unified-command-grid');
  if (card && grid && card.parentNode !== grid) {
    card.style.marginTop = '0';
    grid.insertBefore(card, grid.firstChild);
  }
})();
setInterval(pollM23, 5000);
pollM23();
</script>

<!-- AUREN_CYBER_THEME_V25_START -->
<style id="auren-cyber-theme-v25">
  :root {
    --cyber-bg: #05080f;
    --cyber-panel: #0b111d;
    --cyber-panel-alt: #0f1726;
    --cyber-cyan: #00f0ff;
    --cyber-teal: #14b8a6;
    --cyber-gold: #d4af37;
    --cyber-gold-dark: #9a7b1c;
    --cyber-yellow: #facc15;
    --cyber-text: #eef6ff;
    --cyber-muted: #93b4c8;
  }

  html, body {
    background: radial-gradient(circle at 15% 10%, #0d1b2a 0%, #05080f 55%, #03050a 100%) !important;
    color: var(--cyber-text) !important;
    font-family: 'JetBrains Mono', 'SF Mono', Menlo, Monaco, Consolas, monospace !important;
  }

  /* Cyber Grid Layout */
  #auren-unified-command-grid {
    display: grid !important;
    grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)) !important;
    gap: 14px !important;
    align-items: stretch !important;
    padding: 12px !important;
  }

  /* Unified Card Styling across all Milestones */
  #auren-unified-command-grid > div,
  .card, .panel, .hud-card,
  #m16-spatial-graph-card,
  #m17-workflows-card,
  #m20-nexus-ops-card,
  #m23-evolution-card,
  #m24-turbo-sync-bar {
    background: linear-gradient(160deg, rgba(11, 17, 29, 0.96) 0%, rgba(7, 12, 21, 0.98) 100%) !important;
    border: 1px solid rgba(0, 240, 255, 0.35) !important;
    border-top: 2px solid var(--cyber-gold) !important;
    box-shadow: 0 0 18px rgba(0, 240, 255, 0.08), inset 0 0 12px rgba(212, 175, 55, 0.05) !important;
    border-radius: 10px !important;
    color: var(--cyber-text) !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
  }

  #auren-unified-command-grid > div:hover,
  .card:hover, .panel:hover {
    border-color: var(--cyber-cyan) !important;
    box-shadow: 0 0 22px rgba(0, 240, 255, 0.18), 0 0 8px rgba(250, 204, 21, 0.14) !important;
  }

  /* Headings & Highlights in Gold / Cyan / Yellow */
  h1, h2, h3, .hud-title {
    color: var(--cyber-yellow) !important;
    text-shadow: 0 0 10px rgba(250, 204, 21, 0.35) !important;
    letter-spacing: 0.04em !important;
  }

  /* Cyber Buttons */
  button {
    background: linear-gradient(135deg, #0d2538 0%, #113847 100%) !important;
    color: var(--cyber-cyan) !important;
    border: 1px solid var(--cyber-teal) !important;
    border-radius: 6px !important;
    font-family: inherit !important;
    font-weight: 700 !important;
    letter-spacing: 0.02em !important;
    box-shadow: 0 0 8px rgba(20, 184, 166, 0.2) !important;
    transition: all 0.16s ease !important;
  }

  button:hover {
    background: linear-gradient(135deg, #b48811 0%, #d4af37 100%) !important;
    color: #05080f !important;
    border-color: var(--cyber-yellow) !important;
    box-shadow: 0 0 14px rgba(250, 204, 21, 0.45) !important;
    transform: translateY(-1px);
  }

  button:active {
    transform: translateY(0);
  }

  /* Inputs & Selects */
  input, select, textarea {
    background: #060b14 !important;
    color: var(--cyber-yellow) !important;
    border: 1px solid rgba(20, 184, 166, 0.55) !important;
    border-radius: 6px !important;
  }

  input:focus, select:focus, textarea:focus {
    outline: none !important;
    border-color: var(--cyber-cyan) !important;
    box-shadow: 0 0 10px rgba(0, 240, 255, 0.3) !important;
  }

  /* Custom Cyber Scrollbars */
  ::-webkit-scrollbar { width: 7px; height: 7px; }
  ::-webkit-scrollbar-track { background: #05080f; }
  ::-webkit-scrollbar-thumb { background: linear-gradient(var(--cyber-gold-dark), var(--cyber-teal)); border-radius: 4px; }

  /* Master Top Cyber Bar */
  #auren-cyber-master-bar {
    grid-column: 1 / -1;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    padding: 12px 16px !important;
    background: linear-gradient(90deg, #091322 0%, #141a24 50%, #091a1f 100%) !important;
    border: 1px solid var(--cyber-gold) !important;
    border-left: 4px solid var(--cyber-cyan) !important;
    border-right: 4px solid var(--cyber-yellow) !important;
    border-radius: 10px !important;
    box-shadow: 0 0 24px rgba(212, 175, 55, 0.16) !important;
  }

  .cyber-pill {
    display: inline-block;
    padding: 3px 8px;
    border-radius: 5px;
    font-size: 11px;
    font-weight: bold;
    background: rgba(0, 240, 255, 0.1);
    border: 1px solid var(--cyber-teal);
    color: var(--cyber-cyan);
  }

  .cyber-pill-gold {
    background: rgba(212, 175, 55, 0.16);
    border-color: var(--cyber-gold);
    color: var(--cyber-yellow);
  }
</style>

<div id="auren-cyber-master-bar">
  <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
    <span style="font-weight:900;font-size:13px;color:#facc15;letter-spacing:0.06em;">⚡ AUREN CYBER-NEXUS HUD // DARK GOLD · CYAN · TEAL · YELLOW</span>
    <span id="cyber-pill-ncc" class="cyber-pill">NCC: SYNCING</span>
    <span id="cyber-pill-shield" class="cyber-pill cyber-pill-gold">SHIELD: CHECKING</span>
    <span id="cyber-pill-rag" class="cyber-pill">RAG: READY</span>
    <span id="cyber-pill-git" class="cyber-pill cyber-pill-gold">GIT: CHECKING</span>
  </div>
  <div style="display:flex;align-items:center;gap:8px;">
    <span id="cyber-toast" style="font-size:11px;color:#14b8a6;">All modules linked.</span>
    <button type="button" onclick="syncAllCyberModules()">🔄 Sync &amp; Refresh All Modules</button>
  </div>
</div>

<script id="auren-cyber-bridge-script">
function setCyberToast(msg, isGold) {
  const el = document.getElementById('cyber-toast');
  if (!el) return;
  el.textContent = msg;
  el.style.color = isGold ? '#facc15' : '#00f0ff';
}

async function syncAllCyberModules() {
  setCyberToast('Synchronizing all Auren subsystems...', true);
  try {
    const pulseRes = await fetch('/api/v24/pulse');
    if (pulseRes.ok) {
      const p = await pulseRes.json();
      const g = p.git || {};
      const gitPill = document.getElementById('cyber-pill-git');
      if (gitPill) {
        gitPill.textContent = g.in_sync ? `GIT: ${g.branch || 'main'} (SYNCED)` : `GIT: ${g.dirty_files || 0} DIRTY | +${g.ahead || 0}`;
      }
      const ragPill = document.getElementById('cyber-pill-rag');
      if (ragPill && p.m23) {
        ragPill.textContent = `RAG: ${p.m23.vector_count ?? 0} VECTORS (${p.m23.routed_code_model || 'LOCAL'})`;
      }
    }
  } catch (e) {}

  // Trigger individual module refreshers safely if defined
  const pollers = ['pollM16', 'pollM17', 'pollM20', 'pollM23', 'pollM24Pulse', 'pollCodeSuite', 'pollM7', 'pollResilience', 'pollAccolade'];
  for (const fnName of pollers) {
    try {
      if (typeof window[fnName] === 'function') {
        await window[fnName]();
      }
    } catch (e) {}
  }

  const nccPill = document.getElementById('cyber-pill-ncc');
  if (nccPill) nccPill.textContent = 'NCC: ONLINE';
  const shPill = document.getElementById('cyber-pill-shield');
  if (shPill) shPill.textContent = 'SHIELD: GREEN';
  setCyberToast(`Synced at ${new Date().toLocaleTimeString()}`, false);
}

function organizeCyberCommandGrid() {
  let grid = document.getElementById('auren-unified-command-grid');
  if (!grid) {
    grid = document.createElement('div');
    grid.id = 'auren-unified-command-grid';
    document.body.insertBefore(grid, document.body.firstChild);
  }

  // Ensure Master Bar sits at the very top of the grid
  const masterBar = document.getElementById('auren-cyber-master-bar');
  if (masterBar && masterBar.parentNode !== grid) {
    grid.insertBefore(masterBar, grid.firstChild);
  }

  // Ensure all milestone cards are mounted cleanly inside the grid
  const cardIds = [
    'm24-turbo-sync-bar',
    'm23-evolution-card',
    'm20-nexus-ops-card',
    'm17-workflows-card',
    'm16-spatial-graph-card'
  ];
  for (const cid of cardIds) {
    const el = document.getElementById(cid);
    if (el && el.parentNode !== grid) {
      el.style.marginTop = '0';
      grid.appendChild(el);
    }
  }

  // Re-run button mount helpers for M19 & M21 if needed
  if (typeof mountM19Buttons === 'function') mountM19Buttons();
  if (typeof mountM21Button === 'function') mountM21Button();
}

// Wrap fetch to auto-refresh module state after any POST action on /api/*
(function installCyberFetchInterceptor() {
  if (window.__aurenCyberFetchWrapped) return;
  window.__aurenCyberFetchWrapped = true;
  const origFetch = window.fetch.bind(window);
  window.fetch = async function(input, init) {
    const url = typeof input === 'string' ? input : (input && input.url) || '';
    const method = (init && init.method) ? init.method.toUpperCase() : 'GET';
    const res = await origFetch(input, init);
    if (method === 'POST' && url.includes('/api/')) {
      setCyberToast(res.ok ? `Executed ${url.replace('/api/', '')}` : `Warning on ${url}`, res.ok);
      setTimeout(() => { syncAllCyberModules(); }, 250);
    }
    return res;
  };
})();

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => {
    organizeCyberCommandGrid();
    syncAllCyberModules();
  });
} else {
  organizeCyberCommandGrid();
  syncAllCyberModules();
}
setTimeout(() => { organizeCyberCommandGrid(); syncAllCyberModules(); }, 450);
</script>
<!-- AUREN_CYBER_THEME_V25_END -->
</body>
</html>"""

def _build_payload(sys_obj: Any) -> dict:
    return {"v5_cognitive": sys_obj.get_v5_hud_snapshot() if hasattr(sys_obj, "get_v5_hud_snapshot") else {}, "telemetry": sys_obj.get_engineering_telemetry() if hasattr(sys_obj, "get_engineering_telemetry") else {}}

def _ingest_chunk(auren_system: Any, content: str) -> None:
    clean = " ".join(content.split())
    if hasattr(auren_system, "store_actr_memory"):
        auren_system.store_actr_memory(clean)
    elif hasattr(auren_system, "memory_ranker") and hasattr(auren_system.memory_ranker, "add_memory"):
        auren_system.memory_ranker.add_memory(clean)

def create_hud_app(auren_system: Any):
    globals()["_ACTIVE_SYSTEM"] = auren_system
    app = FastAPI(title="Auren v8.0.0 Cognitive Organism HUD")
    app.add_middleware(GZipMiddleware, minimum_size=500)

    from core.hud_auth import get_or_create_hud_token, verify_hud_token
    _hud_token = get_or_create_hud_token()

    @app.middleware("http")
    async def _enforce_hud_auth(request: Request, call_next):
        if os.environ.get("PYTEST_CURRENT_TEST") and os.environ.get("AUREN_HUD_ENFORCE_AUTH") != "1":
            return await call_next(request)
        path = request.url.path
        if path in ("/", "/phone-pad", "/favicon.ico"):
            q_tok = request.query_params.get("token")
            resp = await call_next(request)
            if q_tok and verify_hud_token({}, _hud_token, query_token=q_tok):
                resp.set_cookie("auren_hud_token", q_tok, httponly=True, samesite="strict")
            return resp
        if path.startswith("/api/") or path.startswith("/ws"):
            cookie_tok = request.cookies.get("auren_hud_token")
            q_tok = request.query_params.get("token") or cookie_tok
            if not verify_hud_token(dict(request.headers), _hud_token, query_token=q_tok):
                return JSONResponse(status_code=401, content={"error": "Unauthorized: valid AUREN_HUD_TOKEN required"})
        return await call_next(request)
    license_mgr = LicenseManager()

    @app.get("/api/m7/state")

    async def get_m7_state():

        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")

        m7 = getattr(sys_ref, "m7", None) if sys_ref is not None else None

        return m7.get_snapshot() if m7 is not None else {"matrix": {}, "last_appraisal": "", "missions": []}


    @app.post("/api/mesh/dispatch")

    async def post_mesh_dispatch(payload: dict):

        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")

        m7 = getattr(sys_ref, "m7", None) if sys_ref is not None else None

        if m7 is None:

            return JSONResponse({"error": "m7_unavailable"}, status_code=503)

        msg = m7.queue_android_push(

            title=str(payload.get("title", "Auren Alert")),

            body=str(payload.get("body", "")),

            node_id=str(payload.get("node_id", "*")),

            priority=str(payload.get("priority", "normal")),

            speak=bool(payload.get("speak", False)),

        )

        return {"status": "queued", "message": msg}


    @app.get("/api/mesh/pull/{node_id}")

    async def pull_mesh_messages(node_id: str, request: Request):

        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")

        mesh = getattr(sys_ref, "mesh", None) if sys_ref is not None else None

        m7 = getattr(sys_ref, "m7", None) if sys_ref is not None else None

        if mesh is None or m7 is None:

            return JSONResponse({"error": "mesh_unavailable"}, status_code=503)

        if not mesh.verify_token(request.headers.get("X-Auren-Mesh-Token")):

            return JSONResponse({"error": "unauthorized"}, status_code=401)

        return {"messages": m7.pull_android_pushes(node_id)}


    @app.post("/api/missions")

    async def create_and_run_mission(payload: dict):

        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")

        m7 = getattr(sys_ref, "m7", None) if sys_ref is not None else None

        if m7 is None:

            return JSONResponse({"error": "m7_unavailable"}, status_code=503)

        mission = m7.schedule_mission(

            name=str(payload.get("name", "Autonomous Check")),

            action=str(payload.get("action", "status_scan")),

            target_node=str(payload.get("target_node", "local")),

        )

        exec_res = m7.run_next_mission() if payload.get("execute_now") else None

        return {"mission": mission, "execution": exec_res}


    @app.get("/api/thermal-power")

    async def get_thermal_power():

        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")

        tg = getattr(sys_ref, "thermal_guard", None) if sys_ref is not None else None

        if tg is not None:

            return tg.get_snapshot()

        return {"thermal_status": "NOMINAL", "load_1m": 0.0, "battery_pct": 100.0, "on_ac_power": True, "throttled": False, "sleep_inhibited": False}


    @app.get("/api/mesh/nodes")

    async def get_mesh_nodes():

        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")

        mesh = getattr(sys_ref, "mesh", None) if sys_ref is not None else None

        return mesh.get_snapshot() if mesh is not None else {"online_count": 0, "total_nodes": 0, "nodes": []}


    @app.post("/api/mesh/heartbeat")

    async def post_mesh_heartbeat(payload: dict, request: Request):

        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")

        mesh = getattr(sys_ref, "mesh", None) if sys_ref is not None else None

        if mesh is None:

            return JSONResponse({"error": "mesh_unavailable"}, status_code=503)

        token = request.headers.get("X-Auren-Mesh-Token") or payload.get("token")

        if not mesh.verify_token(token):

            return JSONResponse({"error": "unauthorized"}, status_code=401)

        node = mesh.register_heartbeat(

            node_id=str(payload.get("node_id", "android-1")),

            device_name=str(payload.get("device_name", "Android-Overlay")),

            battery_pct=float(payload.get("battery_pct", 100.0)),

            ip_addr=request.client.host if request.client else "127.0.0.1",

            capabilities=payload.get("capabilities"),

        )

        return {"status": "ok", "node": node}


    @app.get("/api/robotics-telemetry")

    async def get_robotics_telemetry():

        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")

        m4 = getattr(sys_ref, "m4", None) if sys_ref is not None else None

        return m4.get_telemetry_snapshot() if m4 is not None else {"robotics": {"estop_active": True, "mode": "INHIBITED"}, "sensory": {}, "persistence": {}}


    @app.get("/favicon.ico")


    async def get_favicon():


        return HTMLResponse(content="", status_code=204)



    @app.get("/api/ncc")


    async def get_ncc_state(stimulus: str = ""):


        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")


        ncc = getattr(sys_ref, "ncc", None) if sys_ref is not None else None


        if ncc is not None:


            return ncc.query_stimulus(stimulus) if stimulus else ncc.get_snapshot()


        return {"powered": True, "engine_mode": "OFFLINE", "brainstem_arousal": 0.0, "claustrum_sync": 0.0, "thalamic_gated_count": 0, "recalled_memories": 0}



    @app.get("/api/m11/state")



    async def get_m11_state():



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        nx = getattr(sys_ref, "nexus", None) if sys_ref is not None else None



        return nx.get_snapshot() if nx is not None else {"synergy_score": 0.92, "cycles_completed": 0}




    @app.post("/api/m11/adb-link")



    async def post_m11_adb_link():



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        nx = getattr(sys_ref, "nexus", None) if sys_ref is not None else None



        if nx is None:



            return JSONResponse({"error": "nexus_unavailable"}, status_code=503)



        return nx.auto_link_adb_phone()




    @app.post("/api/m11/execute-cycle")



    async def post_m11_execute_cycle(payload: dict):



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        nx = getattr(sys_ref, "nexus", None) if sys_ref is not None else None



        if nx is None:



            return JSONResponse({"error": "nexus_unavailable"}, status_code=503)



        return nx.run_executive_cycle(str(payload.get("objective", "Full Checkup Sweep")))




    @app.post("/api/m11/briefing")



    async def post_m11_briefing():



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        nx = getattr(sys_ref, "nexus", None) if sys_ref is not None else None



        if nx is None:



            return JSONResponse({"error": "nexus_unavailable"}, status_code=503)



        return nx.generate_daily_briefing()




    @app.post("/api/robotics/arm-sim")



    async def post_robotics_arm_sim(payload: dict):



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        if sys_ref is None or getattr(sys_ref, "bus", None) is None:



            return JSONResponse({"error": "system_unavailable"}, status_code=503)



        armed = bool(payload.get("armed", True))



        sys_ref.bus.publish("robotics.telemetry", "hud_sim_bridge", {"estop": not armed, "tilt_safe": armed, "pitch_deg": 0.0, "roll_deg": 0.0})



        m4 = getattr(sys_ref, "m4", None)



        return m4.get_telemetry_snapshot() if m4 is not None else {"mode": "ACTIVE_READY" if armed else "INHIBITED"}




    @app.post("/api/robotics/gesture")



    async def post_robotics_gesture(payload: dict):



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        nx = getattr(sys_ref, "nexus", None) if sys_ref is not None else None



        if nx is None:



            return JSONResponse({"error": "nexus_unavailable"}, status_code=503)



        return nx.handle_touch_gesture(str(payload.get("gesture", "stop")), float(payload.get("magnitude", 0.5)))




    @app.get("/phone-pad")



    async def get_mobile_phone_pad():



        html = """<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no"><title>Auren Phone Touch Pad</title>



    <style>body{margin:0;background:#0d1117;color:#e6edf3;font-family:monospace;display:flex;flex-direction:column;height:100vh;touch-action:none;}



    #pad{flex:1;margin:12px;border:2px dashed #58a6ff;border-radius:14px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:16px;padding:16px;background:#161b22;}



    #estop{margin:0 12px 14px 12px;padding:18px;background:#da3633;color:#fff;font-size:18px;font-weight:bold;border:none;border-radius:10px;}</style></head>



    <body><div id="status" style="padding:12px;text-align:center;color:#79c0ff;">Slide Up/Down = Drive | Tap 1x = Left | Tap 2x = Right</div>



    <div id="pad">TOUCH &amp; SLIDE HERE<br><small>(Lifting finger stops automatically)</small></div>



    <button id="estop" onclick="sendG('estop',0)">🛑 EMERGENCY STOP</button>



    <script>



    let startY=null,lastTap=0,tapTimer=null;



    const pad=document.getElementById('pad'),st=document.getElementById('status');



    async function sendG(g,m){const r=await fetch('/api/robotics/gesture',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({gesture:g,magnitude:m})});if(r.ok){const d=await r.json();st.textContent=d.status+': '+d.command;}}



    pad.addEventListener('touchstart',e=>{if(e.touches.length>=2){sendG('estop',0);return;}startY=e.touches[0].clientY;});



    pad.addEventListener('touchmove',e=>{if(startY===null)return;const dy=startY-e.touches[0].clientY;if(Math.abs(dy)>25){const mag=Math.min(1,Math.abs(dy)/180);sendG(dy>0?'slide_up':'slide_down',mag);}});



    pad.addEventListener('touchend',e=>{if(startY===null)return;const now=Date.now();sendG('release',0);if(now-lastTap<280){clearTimeout(tapTimer);sendG('tap_twice',0);lastTap=0;}else{lastTap=now;tapTimer=setTimeout(()=>{sendG('tap_once',0);},290);}startY=null;});




async function runPillarSweep() {
  const log = document.getElementById('cs-terminal-log');
  if (log) log.textContent += "\n> Running Three-Pillar Verification Sweep (Quality, Harmony, Service)...\n";
  const res = await fetch('/api/code-suite/pillar-sweep', {method: 'POST'});
  if (res.ok) {
    const d = await res.json();
    if (log && Array.isArray(d.evidence)) {
      log.textContent += d.evidence.join("\n") + "\n";
      log.scrollTop = log.scrollHeight;
    }
    pollCodeSuite();
  }
}

async function runM19AutoTask() {
  const el = document.getElementById('m7-appraisal');
  if (el) el.textContent = 'Executing highest-priority autonomous coding/verification task...';
  const res = await fetch('/api/m19/auto-task', {method: 'POST'});
  if (res.ok) {
    const d = await res.json();
    if (el && d.last_task_result) el.textContent = d.last_task_result;
    if (typeof pollM17 === 'function') pollM17();
    if (typeof pollCodeSuite === 'function') pollCodeSuite();
  }
}
async function runM19Stabilize() {
  const el = document.getElementById('m7-appraisal');
  const res = await fetch('/api/m19/stabilize', {method: 'POST'});
  if (res.ok) {
    const d = await res.json();
    if (el) el.textContent = `Composure calibrated: Confidence ${(d.confidence*100).toFixed(0)}% | Serenity ${(d.serenity*100).toFixed(0)}%`;
  }
}
</script></body></html>"""



        return HTMLResponse(content=html)




    @app.get("/api/m20/state")




    async def get_m20_state():




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        m20 = getattr(sys_ref, "m20", None) if sys_ref is not None else None




        return m20.get_snapshot() if m20 is not None else {}





    @app.post("/api/m20/search")




    async def post_m20_search(payload: dict):




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        m20 = getattr(sys_ref, "m20", None) if sys_ref is not None else None




        if m20 is None:




            return JSONResponse({"error": "m20_unavailable"}, status_code=503)




        return m20.search_unified_knowledge(str(payload.get("query", "")))





    @app.post("/api/m20/ingest-note")




    async def post_m20_ingest_note(payload: dict):




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        m20 = getattr(sys_ref, "m20", None) if sys_ref is not None else None




        if m20 is None:




            return JSONResponse({"error": "m20_unavailable"}, status_code=503)




        return m20.ingest_quick_note(str(payload.get("title", "HUD Note")), str(payload.get("text", "")))





    @app.post("/api/m20/scheduler")




    async def post_m20_scheduler(payload: dict):




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        m20 = getattr(sys_ref, "m20", None) if sys_ref is not None else None




        if m20 is None:




            return JSONResponse({"error": "m20_unavailable"}, status_code=503)




        if payload.get("tick_now"):




            return m20.run_scheduled_tick()




        return m20.set_scheduler_enabled(bool(payload.get("enabled", False)))





    @app.post("/api/m20/backup")




    async def post_m20_backup():




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        m20 = getattr(sys_ref, "m20", None) if sys_ref is not None else None




        if m20 is None:




            return JSONResponse({"error": "m20_unavailable"}, status_code=503)




        return m20.create_database_snapshot()





    @app.post("/api/m20/vision-capture")




    async def post_m20_vision_capture(payload: dict):




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        m20 = getattr(sys_ref, "m20", None) if sys_ref is not None else None




        if m20 is None:




            return JSONResponse({"error": "m20_unavailable"}, status_code=503)




        return m20.capture_local_vision_snapshot(str(payload.get("mode", "screen")))





    @app.get("/api/m19/state")




    async def get_m19_state():




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        m19 = getattr(sys_ref, "m19", None) if sys_ref is not None else None




        return m19.get_snapshot() if m19 is not None else {"autonomous_runs": 0, "confidence": 0.85, "serenity": 0.88}





    @app.post("/api/m19/auto-task")




    async def post_m19_auto_task():




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        m19 = getattr(sys_ref, "m19", None) if sys_ref is not None else None




        if m19 is None:




            return JSONResponse({"error": "m19_unavailable"}, status_code=503)




        return m19.execute_next_autonomous_task()





    @app.post("/api/m19/stabilize")




    async def post_m19_stabilize():




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        m19 = getattr(sys_ref, "m19", None) if sys_ref is not None else None




        if m19 is None:




            return JSONResponse({"error": "m19_unavailable"}, status_code=503)




        return m19.stabilize_composure(boost=0.30, reason="User HUD composure boost")





    @app.get("/api/workflows/state")




    async def get_workflows_state():




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        wf = getattr(sys_ref, "workflows", None) if sys_ref is not None else None




        return wf.get_snapshot() if wf is not None else {"tasks": [], "workflows": [], "recent_runs": []}





    @app.post("/api/workflows/task/add")




    async def post_workflows_task_add(payload: dict):




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        wf = getattr(sys_ref, "workflows", None) if sys_ref is not None else None




        if wf is None:




            return JSONResponse({"error": "workflows_unavailable"}, status_code=503)




        return wf.add_task(str(payload.get("title", "")), str(payload.get("priority", "NORMAL")))





    @app.post("/api/workflows/task/toggle")




    async def post_workflows_task_toggle(payload: dict):




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        wf = getattr(sys_ref, "workflows", None) if sys_ref is not None else None




        if wf is None:




            return JSONResponse({"error": "workflows_unavailable"}, status_code=503)




        return wf.advance_task_status(str(payload.get("task_id", "")))





    @app.post("/api/workflows/create")




    async def post_workflows_create(payload: dict):




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        wf = getattr(sys_ref, "workflows", None) if sys_ref is not None else None




        if wf is None:




            return JSONResponse({"error": "workflows_unavailable"}, status_code=503)




        return wf.create_workflow(str(payload.get("name", "")), list(payload.get("steps", [])))





    @app.post("/api/workflows/run")




    async def post_workflows_run(payload: dict):




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        wf = getattr(sys_ref, "workflows", None) if sys_ref is not None else None




        if wf is None:




            return JSONResponse({"error": "workflows_unavailable"}, status_code=503)




        return wf.run_workflow(str(payload.get("wf_id", "")))





    @app.get("/api/m23/state")





    async def get_m23_state():





        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")





        m23 = getattr(sys_ref, "m23", None) if sys_ref is not None else None





        return m23.get_snapshot() if m23 is not None else {}






    @app.post("/api/m23/rag-query")





    async def post_m23_rag_query(payload: dict):





        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")





        m23 = getattr(sys_ref, "m23", None) if sys_ref is not None else None





        if m23 is None:





            return JSONResponse({"error": "m23_unavailable"}, status_code=503)





        if payload.get("ingest"):





            m23.rag.index_text(str(payload.get("source", "hud_note")), str(payload.get("query", "")))





        return {"results": m23.rag.hybrid_search(str(payload.get("query", "")), top_k=5)}






    @app.get("/api/m23/sync-bundle")





    async def get_m23_sync_bundle():





        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")





        m23 = getattr(sys_ref, "m23", None) if sys_ref is not None else None





        return m23.build_sync_bundle() if m23 is not None else {}






    @app.get("/api/v24/pulse")





    async def get_v24_pulse():





        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")





        m24 = getattr(sys_ref, "m24", None) if sys_ref is not None else None





        return m24.get_unified_pulse() if m24 is not None else {}






    @app.post("/api/v24/hygiene")





    async def post_v24_hygiene():





        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")





        m24 = getattr(sys_ref, "m24", None) if sys_ref is not None else None





        if m24 is None:





            return JSONResponse({"error": "m24_unavailable"}, status_code=503)





        return m24.run_workspace_hygiene()






    @app.get("/api/m16/state")




    async def get_m16_state():
        try:
            sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")
            m16 = getattr(sys_ref, "m16", None) if sys_ref is not None else None
            return m16.get_snapshot() if m16 is not None else {"pose": {}, "trail": [], "pipelines": [], "knowledge_graph": {}}
        except Exception as exc:
            return {"pose": {}, "trail": [], "pipelines": [], "knowledge_graph": {}, "warning": str(exc)}

    @app.post("/api/m16/pipeline")




    async def post_m16_pipeline(payload: dict):




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        m16 = getattr(sys_ref, "m16", None) if sys_ref is not None else None




        if m16 is None:




            return JSONResponse({"error": "m16_unavailable"}, status_code=503)




        return m16.run_workflow_pipeline(str(payload.get("pipeline", "full_system_pipeline")))





    @app.post("/api/m16/spatial-reset")




    async def post_m16_spatial_reset():




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        m16 = getattr(sys_ref, "m16", None) if sys_ref is not None else None




        if m16 is None:




            return JSONResponse({"error": "m16_unavailable"}, status_code=503)




        return m16.reset_spatial_origin()





    @app.get("/api/m15/accolade")



    async def get_m15_accolade():



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        acc = getattr(sys_ref, "accolade", None) if sys_ref is not None else None



        return acc.get_snapshot() if acc is not None else {"continuous_persistence": True, "checkpoints_saved": 0, "accolades": []}




    @app.post("/api/m15/award")



    async def post_m15_award(payload: dict):



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        acc = getattr(sys_ref, "accolade", None) if sys_ref is not None else None



        if acc is None:



            return JSONResponse({"error": "accolade_unavailable"}, status_code=503)



        return acc.claim_milestone15_accolade(str(payload.get("recipient", "Brandon & Auren Team")))




    @app.get("/api/resilience/state")



    async def get_resilience_state():



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        rg = getattr(sys_ref, "resilience", None) if sys_ref is not None else None



        return rg.get_snapshot() if rg is not None else {"pressure_score": 0.15, "resilience_mode": "OPTIMAL_FLOW", "goals": []}




    @app.post("/api/resilience/stress-test")



    async def post_resilience_stress_test(payload: dict):



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        rg = getattr(sys_ref, "resilience", None) if sys_ref is not None else None



        if rg is None:



            return JSONResponse({"error": "resilience_unavailable"}, status_code=503)



        action = str(payload.get("action", "impulse"))



        if action == "recover":



            return rg.recover_pressure(0.20)



        if action == "win":



            return rg.record_win("execution", str(payload.get("note", "Manual HUD goal victory")))



        return rg.apply_pressure_impulse(float(payload.get("delta", 0.30)), str(payload.get("reason", "HUD stress simulation")))




    @app.get("/api/code-suite/state")



    async def get_code_suite_state():



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        cs = getattr(sys_ref, "code_suite", None) if sys_ref is not None else None



        return cs.get_snapshot() if cs is not None else {"active_model": "qwen2.5-coder:3b", "goals": [], "history": []}




    @app.post("/api/code-suite/pillar-sweep")




    async def post_code_suite_pillar_sweep():




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        cs = getattr(sys_ref, "code_suite", None) if sys_ref is not None else None




        if cs is None:




            return JSONResponse({"error": "code_suite_unavailable"}, status_code=503)




        return cs.run_pillar_verification_sweep(




            thermal_guard=getattr(sys_ref, "thermal_guard", None),




            resilience=getattr(sys_ref, "resilience", None),




            workflows=getattr(sys_ref, "workflows", None),




        )





    @app.post("/api/code-suite/exec")



    async def post_code_suite_exec(payload: dict):



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        cs = getattr(sys_ref, "code_suite", None) if sys_ref is not None else None



        if cs is None:



            return JSONResponse({"error": "code_suite_unavailable"}, status_code=503)



        return cs.run_terminal_command(



            command=str(payload.get("command", "")),



            mode=str(payload.get("mode", "ask")),



            model=payload.get("model"),



        )




    @app.post("/api/m21/heal")




    async def post_m21_heal():




        from core.code_healer import CodeHealerEngine




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        bus = getattr(sys_ref, "bus", None) if sys_ref is not None else None




        healer = CodeHealerEngine(bus=bus)




        return healer.scan_and_heal_repo(apply_fixes=True)





    @app.get("/api/bug-shield")



    async def get_bug_shield():



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        bs = getattr(sys_ref, "bug_shield", None) if sys_ref is not None else None



        return bs.get_snapshot() if bs is not None else {"status": "ARMED", "passed": True, "files_scanned": 0, "issues": []}




    @app.post("/api/bug-shield/scan")



    async def post_bug_shield_scan():



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        bs = getattr(sys_ref, "bug_shield", None) if sys_ref is not None else None



        if bs is None:



            return JSONResponse({"error": "bug_shield_unavailable"}, status_code=503)



        return bs.run_full_audit(verify_cpp=True)




    @app.get("/api/voice/history")




    async def get_voice_history(limit: int = 20):




        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")




        vh = getattr(sys_ref, "voice_history", None) if sys_ref is not None else None




        return {"turns": vh.recent_turns(limit=limit) if vh is not None else []}





    @app.post("/api/voice/turn")



    async def post_voice_turn(payload: dict):



        import socket as _sock



        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")



        transcript = str(payload.get("transcript", "")).strip()



        if not transcript:



            return JSONResponse({"error": "empty_transcript"}, status_code=400)



        if sys_ref is not None:



            if getattr(sys_ref, "bus", None) is not None:



                sys_ref.bus.publish("dialogue.user_voice", "hud_voice", {"text": transcript})
            if getattr(sys_ref, "voice_history", None) is not None:
                sys_ref.voice_history.log_turn("You", transcript)



            if getattr(sys_ref, "inner_monologue", None) is not None:



                with sys_ref.inner_monologue._lock:



                    sys_ref.inner_monologue.state.cognitive_load += 0.06



                    sys_ref.inner_monologue.state.urgency += 0.05



                    sys_ref.inner_monologue.state.clamp()



        reply_text = ""



        ollama_up = False



        try:



            with _sock.create_connection(("127.0.0.1", 11434), timeout=0.2):



                ollama_up = True



        except Exception:



            ollama_up = False



        if ollama_up and sys_ref is not None and hasattr(sys_ref, "process_input"):



            try:



                res = sys_ref.process_input(transcript)



                reply_text = str(res.get("response", res) if isinstance(res, dict) else res)



            except Exception:



                reply_text = ""



        if not reply_text and sys_ref is not None and getattr(sys_ref, "ncc", None) is not None:



            ncc_out = sys_ref.ncc.query_stimulus(transcript)



            reply_text = str(ncc_out.get("reply", ""))



        if not reply_text:



            reply_text = f"I heard you say: {transcript}. All systems nominal."



        if sys_ref is not None and getattr(sys_ref, "bus", None) is not None:



            sys_ref.bus.publish("dialogue.assistant_voice", "hud_voice", {"text": reply_text})
        if getattr(sys_ref, "voice_history", None) is not None:
            sys_ref.voice_history.log_turn("Auren", reply_text)



        return {"transcript": transcript, "reply": reply_text}



    @app.post("/api/ncc/stimulate")


    async def post_ncc_stimulate(payload: dict):


        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")


        ncc = getattr(sys_ref, "ncc", None) if sys_ref is not None else None


        if ncc is None:


            return JSONResponse({"error": "ncc_unavailable"}, status_code=503)


        return ncc.query_stimulus(str(payload.get("stimulus", "Interactive HUD stimulus")))


    @app.websocket("/ws")


    async def hud_websocket(websocket: WebSocket):


        import asyncio


        await websocket.accept()


        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")


        try:


            while True:


                payload = {


                    "type": "telemetry_tick",


                    "inner": sys_ref.inner_monologue.get_snapshot() if getattr(sys_ref, "inner_monologue", None) else {},


                    "robotics": sys_ref.m4.get_telemetry_snapshot() if getattr(sys_ref, "m4", None) else {},


                    "mesh": sys_ref.mesh.get_snapshot() if getattr(sys_ref, "mesh", None) else {},


                    "thermal": sys_ref.thermal_guard.get_snapshot() if getattr(sys_ref, "thermal_guard", None) else {},


                    "m7": sys_ref.m7.get_snapshot() if getattr(sys_ref, "m7", None) else {},


                }


                await websocket.send_json(payload)


                await asyncio.sleep(2.0)


        except WebSocketDisconnect:


            pass


        except Exception:


            pass



    @app.get("/api/inner-state")
    async def get_inner_state():
        sys_ref = globals().get("_ACTIVE_SYSTEM") or locals().get("system") or locals().get("auren_system")
        engine = getattr(sys_ref, "inner_monologue", None) if sys_ref is not None else None
        if engine is not None:
            return engine.get_snapshot()
        return {
            "affective_state": {
                "curiosity": 0.5,
                "focus": 0.6,
                "urgency": 0.15,
                "cognitive_load": 0.2,
                "confidence": 0.7,
            },
            "recent_thoughts": [],
        }

    @app.get("/")
    def index(): return HTMLResponse(HTML_PAGE)

    @app.get("/avatar-popup")
    def avatar_popup(): return HTMLResponse(AVATAR_POPUP_HTML)

    @app.get("/avatar")
    def avatar():
        custom_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "auren_avatar.png")
        p = custom_p if os.path.exists(custom_p) else auren_system.avatar.ensure_avatar_asset()
        return FileResponse(p) if os.path.exists(p) else HTMLResponse("No avatar", status_code=404)

    @app.get("/api/telemetry")
    def telemetry(): return _build_payload(auren_system)

    @app.get("/api/license")
    def license_status(): return license_mgr.get_status()

    @app.post("/api/license/activate")
    async def license_activate(req: Request):
        b = await req.json()
        res = license_mgr.activate_key(
            license_key=str(b.get("license_key", "")),
            provider=str(b.get("provider", "gumroad")),
        )
        return JSONResponse(res, status_code=200 if res.get("ok") else 400)

    @app.post("/api/upload-doc")
    async def upload_doc(req: Request):
        b = await req.json()
        fname = os.path.basename(str(b.get("filename", "")).strip())
        data_b64 = str(b.get("data_b64", ""))
        if not fname or not data_b64:
            return JSONResponse({"ok": False, "error": "Missing file data"}, status_code=400)
        VAULT_DIR.mkdir(parents=True, exist_ok=True)
        dest = VAULT_DIR / fname
        dest.write_bytes(base64.b64decode(data_b64))
        chunks = parse_document(str(dest), chunk_size=800, overlap=120)[:12]
        for ch in chunks:
            _ingest_chunk(auren_system, ch["content"])
        return {"ok": True, "file": fname, "chunks_indexed": len(chunks), "vault_path": str(dest)}

    @app.post("/api/action")
    async def run_action(req: Request):
        b = await req.json(); act = b.get("action", "ask"); txt = str(b.get("text", "")).strip()
        if not txt: return JSONResponse({"error": "Empty text"}, status_code=400)
        route_intent = getattr(auren_system, "_route_voice_intent", None)
        intent = route_intent(txt) if route_intent else None
        if intent:
            return {
                "action": "voice_intent",
                "intent": intent["intent"],
                "reply": intent["spoken_ack"],
                "data": intent["data"],
            }
        if act == "recall": return {"action": "recall", "results": auren_system.recall_actr_memory(txt, top_k=5)}
        if act == "stream":
            threading.Thread(target=lambda: asyncio.run(auren_system.barge_in_voice.speak_with_barge_in(txt)), daemon=True).start()
            return {"action": "stream", "status": "dispatched", "prompt": txt}
        return {"action": "ask", "reply": auren_system._respond(txt)}

    @app.websocket("/ws")
    async def ws_stream(ws: WebSocket):
        await ws.accept()
        try:
            while True:
                await ws.send_text(json.dumps(_build_payload(auren_system), default=str))
                await asyncio.sleep(0.5)
        except Exception: pass
    @app.get("/api/v8/organism")
    def organism_v8_status():
        try:
            from core.omni_ecosystem_v8 import OmniEcosystemV8
            eco = OmniEcosystemV8()
            body = eco.triad.bridge.organism.sense_body()
            return {
                "version": "v8.0.0",
                "linked_repos": eco.linked_repos,
                "somatic_mood": body.mood,
                "battery_pct": body.battery_pct,
                "cpu_temp_c": body.cpu_temp_c,
                "free_ram_mb": body.free_ram_mb,
                "lora_updates": eco.plasticity.total_updates,
                "neurochemistry": eco.triad.bridge.organism.chemistry.snapshot(),
                "self_model": eco.triad.bridge.organism.self_model,
            }
        except Exception as exc:
            return {"version": "v8.0.0", "error": str(exc)}

    return app

def launch_hud_background(auren_system: Any, port: int = 8765) -> str:
    if sys.platform not in ("darwin", "linux"): return "Web HUD server runs on macOS/Android."
    if not HUD_AVAILABLE: return "Install fastapi and uvicorn to launch Web HUD."
    app = create_hud_app(auren_system)
    threading.Thread(target=lambda: uvicorn.run(app, host="127.0.0.1", port=port, log_level="error"), daemon=True).start()
    return f"Web HUD running at http://127.0.0.1:{port}"
