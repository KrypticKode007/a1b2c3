import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

from core.runtime import AurenRuntime
from core.termux_sensor_bridge import read_device_tilt


def create_server(runtime: AurenRuntime, host: str = "127.0.0.1", port: int = 8765) -> HTTPServer:
    class OverlayHandler(BaseHTTPRequestHandler):
        def _send_json(self, code: int, data: dict) -> None:
            body = json.dumps(data).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/status":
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

    rt = AurenRuntime(enable_voice=False, enable_vision=False, use_live_sensors=True)
    srv = create_server(rt, host=args.host, port=args.port)
    print(f"Auren Overlay Bridge listening on http://{args.host}:{args.port}")
    srv.serve_forever()
