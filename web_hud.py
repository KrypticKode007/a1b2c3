import asyncio, json, os, sys
from typing import Any

try:
    from fastapi import FastAPI, WebSocket
    from fastapi.responses import FileResponse, HTMLResponse
    import uvicorn
    HUD_AVAILABLE = True
except ImportError:
    HUD_AVAILABLE = False

HTML_PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Auren v4.1 HUD</title>
<style>body{background:#121316;color:#e8eaed;font-family:-apple-system,sans-serif;margin:24px}
.grid{display:grid;grid-template-columns:260px 1fr;gap:20px}.card{background:#1c1e24;padding:16px;border-radius:12px;border:1px solid #2e323c}
h1{color:#f5b942;margin-top:0}pre{white-space:pre-wrap;font-size:13px;color:#9ee7ff}img{width:100%;border-radius:10px;border:1px solid #f5b942}</style>
</head><body><h1>AUREN v4.1 // MACOS SYSTEMS HUD</h1><div class="grid">
<div class="card"><img src="/avatar" alt="Auren Avatar"><p><b>Status:</b> <span id="st">Connecting...</span></p></div>
<div class="card"><h3>Live Telemetry &amp; EventBus Stream</h3><pre id="tel">Waiting for WebSocket...</pre></div>
</div><script>
const ws = new WebSocket("ws://" + location.host + "/ws");
ws.onopen = () => document.getElementById("st").textContent = "LIVE STREAMING";
ws.onmessage = (e) => document.getElementById("tel").textContent = JSON.stringify(JSON.parse(e.data), null, 2);
</script></body></html>"""

def create_hud_app(auren_system: Any):
    app = FastAPI(title="Auren v4.1 HUD")
    @app.get("/")
    def index():
        return HTMLResponse(HTML_PAGE)
    @app.get("/avatar")
    def avatar():
        path = auren_system.avatar.ensure_avatar_asset()
        return FileResponse(path) if os.path.exists(path) else HTMLResponse("No avatar", status_code=404)
    @app.get("/api/telemetry")
    def telemetry():
        return auren_system.get_engineering_telemetry()
    @app.websocket("/ws")
    async def ws_stream(ws: WebSocket):
        await ws.accept()
        try:
            while True:
                await ws.send_text(json.dumps(auren_system.get_engineering_telemetry(), default=str))
                await asyncio.sleep(1.0)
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
