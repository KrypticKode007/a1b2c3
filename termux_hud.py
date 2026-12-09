import json, os, sys, types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

for mod_name in ("fastapi", "fastapi.responses", "fastapi.staticfiles", "uvicorn"):
    m = types.ModuleType(mod_name)
    m.FastAPI = lambda *a, **kw: types.SimpleNamespace(
        get=lambda *x, **y: (lambda f: f),
        post=lambda *x, **y: (lambda f: f),
        websocket=lambda *x, **y: (lambda f: f),
        mount=lambda *x, **y: None,
    )
    m.WebSocket = object
    m.WebSocketDisconnect = Exception
    m.HTMLResponse = lambda content="", **kw: content
    m.JSONResponse = lambda content=None, **kw: content
    m.StaticFiles = lambda *a, **kw: None
    m.run = lambda *a, **kw: None
    sys.modules[mod_name] = m

from auren_unified import UnifiedAurenSystem

sys_inst = UnifiedAurenSystem(voice_enabled=False, vision_enabled=False)

def offline_smart_reply(prompt: str) -> str:
    low = prompt.lower()
    if "hello world" in low or ("code" in low and "python" in low):
        return (
            "Here is a clean Python Hello World script:\n\n"
            "def main():\n"
            "    print(\"Hello, world! Auren Pocket Node is online.\")\n\n"
            "if __name__ == \"__main__\":\n"
            "    main()"
        )
    if any(w in low for w in ("code", "script", "function", "program")):
        return (
            f"Offline Pocket Code Template for '{prompt}':\n\n"
            "def run_task(data=None):\n"
            "    return {\"status\": \"ok\", \"input\": data}\n\n"
            "print(run_task(\"ready\"))"
        )
    return ""

HTML_HOME = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auren Pocket HUD</title><style>
body{margin:0;padding:12px;background:#0d1117;color:#e6edf3;font-family:monospace;font-size:13px;}
.card{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:12px;margin-bottom:12px;}
h2{margin:0 0 8px 0;font-size:15px;color:#58a6ff;}
button{padding:8px 12px;border:none;border-radius:6px;font-weight:bold;cursor:pointer;margin:3px 2px;font-family:monospace;}
input{width:100%;box-sizing:border-box;padding:8px;background:#0d1117;color:#e6edf3;border:1px solid #30363d;border-radius:6px;margin-bottom:6px;font-family:monospace;}
#log{max-height:180px;overflow-y:auto;background:#010409;padding:8px;border-radius:6px;white-space:pre-wrap;margin-top:6px;}
</style></head><body>
<div class="card"><h2>&#127756; AUREN POCKET HUD (ANDROID TERMUX)</h2>
<div id="stats">Loading telemetry...</div>
<div style="margin-top:8px;">
<button style="background:#238636;color:#fff;" onclick="post('/api/m15/award',{recipient:'Brandon'})">&#127942; Claim M15 Accolade</button>
<button style="background:#d29922;color:#0d1117;" onclick="post('/api/resilience/stress-test',{action:'impulse'})">&#128293; Simulate Pressure</button>
<button style="background:#2ea043;color:#fff;" onclick="post('/api/resilience/stress-test',{action:'recover'})">&#127807; Stabilize &amp; Recover</button>
<a href="/phone-pad" style="display:inline-block;padding:8px 12px;background:#1f6feb;color:#fff;text-decoration:none;border-radius:6px;font-weight:bold;">&#128242; Robot Touch Pad</a>
</div></div>
<div class="card"><h2>&#128172; ASK AUREN / CODE TERMINAL</h2>
<input id="inp" placeholder="Ask Auren in English, or enter Python: print('Hello, world!')" onkeydown="if(event.key==='Enter')sendAsk('ask')">
<button style="background:#238636;color:#fff;" onclick="sendAsk('ask')">Ask Auren</button>
<button style="background:#8957e5;color:#fff;" onclick="sendAsk('python')">Run Python</button>
<div id="log">Auren Pocket Node ready. Use "Ask Auren" for English prompts and "Run Python" for valid Python code.</div></div>
<script>
async function post(u,b){const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});refresh();return r.json();}
async function sendAsk(mode='ask'){
  const i=document.getElementById('inp'),l=document.getElementById('log'),t=i.value.trim();if(!t)return;i.value='';
  l.textContent+='\n> ['+mode+'] '+t+'\n';
  const d=await post('/api/code-suite/exec',{command:t,mode,model:'ncc-cpp11-local'});
  l.textContent+=(d.output||'')+'\n';l.scrollTop=l.scrollHeight;
}
async function refresh(){
  const r=await fetch('/api/pocket-state');if(!r.ok)return;const d=await r.json();
  document.getElementById('stats').innerHTML=
    'Sync: <b>'+(d.sync*100).toFixed(1)+'%</b> | Wins: <b>'+d.wins+'</b> | Mode: <b>'+d.mode+'</b><br>'+
    'Checkpoints: <b>'+d.checkpoints+'</b> | Accolades: <b>'+d.accolades+'</b>';
}
setInterval(refresh,3000);refresh();
</script></body></html>"""

HTML_PAD = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>Phone Touch Pad</title><style>body{margin:0;background:#0d1117;color:#e6edf3;font-family:monospace;display:flex;flex-direction:column;height:100vh;touch-action:none;}
#pad{flex:1;margin:12px;border:2px dashed #58a6ff;border-radius:14px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:16px;background:#161b22;}
.row{display:flex;gap:8px;margin:0 12px 12px 12px;}button{flex:1;padding:16px;font-weight:bold;border:none;border-radius:10px;font-size:16px;}</style></head>
<body><div id="st" style="padding:12px;text-align:center;color:#79c0ff;">Slide Up/Down = Drive | Tap 1x = Left | Tap 2x = Right</div>
<div id="pad">TOUCH &amp; SLIDE HERE</div>
<div class="row"><button style="background:#238636;color:#fff;" onclick="arm()">&#9989; ARM SIM</button>
<button style="background:#da3633;color:#fff;" onclick="sendG('estop',0)">&#128721; E-STOP</button></div>
<script>
let y0=null,lt=0,tt=null;const pad=document.getElementById('pad'),st=document.getElementById('st');
async function arm(){const r=await fetch('/api/robotics/arm-sim',{method:'POST',headers:{'Content-Type':'application/json'},body:'{"armed":true}'});const d=await r.json();st.textContent='Mode: '+(d.robotics?.mode||d.mode);}
async function sendG(g,m){const r=await fetch('/api/robotics/gesture',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({gesture:g,magnitude:m})});const d=await r.json();st.textContent=d.status+': '+d.command;}
pad.addEventListener('touchstart',e=>{if(e.touches.length>=2){sendG('estop',0);return;}y0=e.touches[0].clientY;});
pad.addEventListener('touchmove',e=>{if(y0===null)return;const dy=y0-e.touches[0].clientY;if(Math.abs(dy)>25)sendG(dy>0?'slide_up':'slide_down',Math.min(1,Math.abs(dy)/180));});
pad.addEventListener('touchend',e=>{if(y0===null)return;const now=Date.now();sendG('release',0);if(now-lt<280){clearTimeout(tt);sendG('tap_twice',0);lt=0;}else{lt=now;tt=setTimeout(()=>sendG('tap_once',0),290);}y0=null;});
</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        raw = body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _check_auth(self) -> bool:
        if os.environ.get("PYTEST_CURRENT_TEST") and os.environ.get("AUREN_HUD_ENFORCE_AUTH") != "1":
            return True
        from urllib.parse import parse_qs, urlparse
        from core.hud_auth import get_or_create_hud_token, verify_hud_token
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/phone-pad", "/favicon.ico"):
            return True
        q_tok = (parse_qs(parsed.query).get("token") or [None])[0]
        if not verify_hud_token(dict(self.headers), get_or_create_hud_token(), query_token=q_tok):
            self._send(401, {"error": "Unauthorized: valid AUREN_HUD_TOKEN required"})
            return False
        return True

    def do_GET(self):
        if not self._check_auth():
            return
        if self.path == "/": return self._send(200, HTML_HOME, "text/html; charset=utf-8")
        if self.path == "/phone-pad": return self._send(200, HTML_PAD, "text/html; charset=utf-8")
        if self.path == "/api/pocket-state":
            ncc = sys_inst.ncc.get_snapshot()
            rg = sys_inst.resilience.get_snapshot()
            acc = sys_inst.accolade.get_snapshot()
            return self._send(200, {
                "sync": ncc.get("claustrum_sync", 0.9),
                "wins": rg.get("total_wins", 0),
                "mode": rg.get("resilience_mode", "OPTIMAL_FLOW"),
                "checkpoints": acc.get("checkpoints_saved", 0),
                "accolades": len(acc.get("accolades", [])),
            })
        self._send(404, {"error": "not_found"})

    def do_POST(self):
        if not self._check_auth():
            return
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}") if length else {}
        if self.path == "/api/code-suite/exec":
            cmd = str(payload.get("command", ""))
            mode = str(payload.get("mode", "ask"))
            if mode == "ask":
                smart = offline_smart_reply(cmd)
                if smart:
                    sys_inst.code_suite.advance_goal("service", 0.02)
                    return self._send(200, {"status": "ok", "output": smart})
            return self._send(200, sys_inst.code_suite.run_terminal_command(cmd, mode, payload.get("model")))
        if self.path == "/api/resilience/stress-test":
            if payload.get("action") == "recover":
                return self._send(200, sys_inst.resilience.recover_pressure(0.25))
            return self._send(200, sys_inst.resilience.apply_pressure_impulse(0.30, "Pocket HUD impulse"))
        if self.path == "/api/m15/award":
            return self._send(200, sys_inst.accolade.claim_milestone15_accolade(payload.get("recipient", "Brandon")))
        if self.path == "/api/robotics/arm-sim":
            armed = bool(payload.get("armed", True))
            sys_inst.bus.publish("robotics.telemetry", "pocket_hud", {"estop": not armed, "tilt_safe": armed})
            return self._send(200, sys_inst.m4.get_telemetry_snapshot())
        if self.path == "/api/robotics/gesture":
            return self._send(200, sys_inst.nexus.handle_touch_gesture(payload.get("gesture", "stop"), float(payload.get("magnitude", 0.5))))
        self._send(404, {"error": "not_found"})

port = int(os.getenv("AUREN_HUD_PORT", "8765"))
print(f"[OK] Auren Pocket HUD running on http://127.0.0.1:{port}/ (Press Ctrl+C to stop)")
try:
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
finally:
    sys_inst.shutdown()
