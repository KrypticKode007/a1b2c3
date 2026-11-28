import asyncio, json, os, sys
from typing import Any

try:
    from fastapi import FastAPI, WebSocket
    from fastapi.responses import FileResponse, HTMLResponse
    import uvicorn
    HUD_AVAILABLE = True
except ImportError:
    HUD_AVAILABLE = False

HTML_PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Auren v5.0 HUD</title>
<style>
body{background:#121316;color:#e8eaed;font-family:-apple-system,sans-serif;margin:24px}
.grid{display:grid;grid-template-columns:260px 1fr 1fr;gap:20px}
.card{background:#1c1e24;padding:16px;border-radius:12px;border:1px solid #2e323c}
.full{grid-column:2 / 4}
h1{color:#f5b942;margin-top:0}h3{margin-top:0;color:#8ab4f8}
pre{white-space:pre-wrap;font-size:12px;color:#9ee7ff;margin:0}
img{width:100%;border-radius:10px;border:1px solid #f5b942}
.pill{display:inline-block;padding:3px 9px;border-radius:999px;font-size:12px;font-weight:600;background:#2e323c}
.active{background:#137333;color:#ceead6}
</style></head><body>
<h1>AUREN v5.0 // FRONTIER COGNITIVE &amp; MACOS HUD</h1>
<div class="grid">
  <div class="card">
    <img src="/avatar" alt="Auren Avatar">
    <p><b>Link:</b> <span id="st">Connecting...</span></p>
    <p><b>VAD Mic:</b> <span id="vad" class="pill">OFF</span></p>
    <p><b>Speech:</b> <span id="sp" class="pill">SILENT</span></p>
    <p><b>TTS Stream:</b> <span id="tts" class="pill">IDLE</span></p>
    <p><b>Embeddings:</b> <span id="emb">-</span></p>
    <p><b>Avg Latency:</b> <span id="lat">0.0 ms</span></p>
  </div>
  <div class="card">
    <h3>Top ACT-R Ranked Memories</h3>
    <pre id="actr">Waiting for memory recall...</pre>
  </div>
  <div class="card">
    <h3>Core Engineering Telemetry</h3>
    <pre id="tel">Waiting for WebSocket...</pre>
  </div>
</div>
<script>
const ws = new WebSocket("ws://" + location.host + "/ws");
ws.onopen = () => document.getElementById("st").textContent = "LIVE STREAMING";
ws.onmessage = (e) => {
  const data = JSON.parse(e.data);
  const v5 = data.v5_cognitive || {};
  const vadEl = document.getElementById("vad");
  vadEl.textContent = v5.vad_running ? ("ON (" + v5.vad_backend + ")") : "OFF";
  vadEl.className = "pill" + (v5.vad_running ? " active" : "");

  const spEl = document.getElementById("sp");
  spEl.textContent = v5.speech_detected ? "DETECTED" : "SILENT";
  spEl.className = "pill" + (v5.speech_detected ? " active" : "");

  const ttsEl = document.getElementById("tts");
  ttsEl.textContent = v5.tts_speaking ? "SPEAKING" : "IDLE";
  ttsEl.className = "pill" + (v5.tts_speaking ? " active" : "");

  document.getElementById("emb").textContent = v5.embed_mode || "-";
  document.getElementById("lat").textContent = (v5.avg_turn_latency_ms || 0) + " ms (" + (v5.turns_logged || 0) + " turns)";
  document.getElementById("actr").textContent = JSON.stringify(v5.top_actr_memories || [], null, 2);
  document.getElementById("tel").textContent = JSON.stringify(data.telemetry || {}, null, 2);
};
</script></body></html>"""

def _build_payload(auren_system: Any) -> dict:
    base = auren_system.get_engineering_telemetry() if hasattr(auren_system, "get_engineering_telemetry") else {}
    v5 = auren_system.get_v5_hud_snapshot() if hasattr(auren_system, "get_v5_hud_snapshot") else {}
    return {"v5_cognitive": v5, "telemetry": base}

def create_hud_app(auren_system: Any):
    app = FastAPI(title="Auren v5.0 HUD")
    @app.get("/")
    def index():
        return HTMLResponse(HTML_PAGE)
    @app.get("/avatar")
    def avatar():
        path = auren_system.avatar.ensure_avatar_asset()
        return FileResponse(path) if os.path.exists(path) else HTMLResponse("No avatar", status_code=404)
    @app.get("/api/telemetry")
    def telemetry():
        return _build_payload(auren_system)
    @app.websocket("/ws")
    async def ws_stream(ws: WebSocket):
        await ws.accept()
        try:
            while True:
                await ws.send_text(json.dumps(_build_payload(auren_system), default=str))
                await asyncio.sleep(0.5)
        except Exception:
            pass
    return app

def launch_hud_background(auren_system: Any, port: int = 8765) -> str:
    if sys.platform != "darwin":
        return "Web HUD server runs on macOS."
    if not HUD_AVAILABLE:
        return "Install fastapi and uvicorn on macOS (pip3 install fastapi uvicorn websockets)."
    import threading
    app = create_hud_app(auren_system)
    t = threading.Thread(target=lambda: uvicorn.run(app, host="127.0.0.1", port=port, log_level="error"), daemon=True)
    t.start()
    return f"http://127.0.0.1:{port}"
