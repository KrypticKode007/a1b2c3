import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

from core.runtime import AurenRuntime
from core.termux_sensor_bridge import read_device_tilt

HUD_HTML = """<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  body { margin:0; background:#0c0e14; color:#ffd54f; font-family:monospace; padding:10px; }
  .orb { width:76px; height:76px; margin:6px auto; border-radius:50%;
         background:radial-gradient(circle,#ffd54f 10%,#ff6f00 60%,#0c0e14 95%);
         box-shadow:0 0 24px #ffd54f88; transition:transform 0.15s; }
  .estop { background:radial-gradient(circle,#ff5252 15%,#b71c1c 70%,#0c0e14 95%) !important;
           box-shadow:0 0 28px #ff5252aa !important; }
  .card { background:#151924; border:1px solid #ffd54f44; border-radius:10px; padding:8px; margin-top:7px; font-size:12px; }
  .row { display:flex; gap:4px; margin-top:7px; }
  input { flex:1; background:#1a1f2e; color:#fff; border:1px solid #ffd54f66; border-radius:6px; padding:6px; }
  button { background:#ffd54f; color:#0c0e14; border:none; border-radius:6px; padding:6px 9px; font-weight:bold; }
</style>
</head>
<body>
  <div id="orb" class="orb"></div>
  <div id="status" class="card">Connecting to Auren Core...</div>
  <div class="row">
    <input id="cmd" placeholder="Ask or speak to Auren..." />
    <button onclick="startMic()">Mic</button>
    <button onclick="sendTick()">Send</button>
  </div>
  <div class="card"><label><input type="checkbox" id="tts" checked> Voice Output (TTS)</label></div>
  <div id="reply" class="card">Auren standing by.</div>
  <div id="out" class="card">Telemetry ready.</div>
<script>
async function pollStatus(){
  try{
    const r = await fetch('/status'); const d = await r.json();
    document.getElementById('status').innerText =
      `ONLINE | Roll: ${d.tilt.roll_deg}° Pitch: ${d.tilt.pitch_deg}°`;
  }catch(e){ document.getElementById('status').innerText = 'Bridge offline'; }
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
async function sendTick(){
  const txt = document.getElementById('cmd').value || 'Status check';
  const speak = document.getElementById('tts').checked;
  const r = await fetch('/tick',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({text:txt,speak:speak,control_error:[0.3,0.3],control_error_dot:[0.0,0.0]})});
  const d = await r.json();
  const orb = document.getElementById('orb');
  if(d.estop_engaged){ orb.classList.add('estop'); } else { orb.classList.remove('estop'); }
  orb.style.transform = `scale(${1 + Math.min(0.25, d.utility_score * 0.2)})`;
  document.getElementById('reply').innerText = d.reply || 'Done.';
  if(speak && !d.tts_spoken && 'speechSynthesis' in window){
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(d.reply));
  }
  document.getElementById('out').innerText =
    `Action: ${d.selected_action} | Utility: ${d.utility_score} | E-Stop: ${d.estop_engaged}`;
}
setInterval(pollStatus, 2000); pollStatus();
</script>
</body>
</html>"""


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

        def do_GET(self) -> None:
            if self.path == "/":
                self._send_bytes(200, HUD_HTML.encode("utf-8"), "text/html; charset=utf-8")
            elif self.path == "/status":
                self._send_json(200, {"status": "online", "tilt": read_device_tilt()})
            else:
                self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:
            if self.path != "/tick":
                self._send_json(404, {"error": "not_found"})
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                payload = {"text": raw}
            self._send_json(200, runtime.process_cycle(payload))

        def log_message(self, format: str, *args: Any) -> None:
            return

    return HTTPServer((host, port), OverlayHandler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    rt = AurenRuntime(enable_voice=True, enable_vision=False, use_live_sensors=True)
    srv = create_server(rt, host=args.host, port=args.port)
    print(f"Auren Overlay Bridge listening on http://{args.host}:{args.port}")
    srv.serve_forever()
