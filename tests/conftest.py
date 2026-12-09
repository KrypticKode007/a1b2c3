import os
import sys
import threading

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


class ServerRunner:
    def __init__(self):
        self._running = {}

    def start(self, server):
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self._running[server] = thread
        return thread

    def stop(self, server):
        thread = self._running.pop(server, None)
        if thread is None:
            server.server_close()
            return
        if thread.is_alive():
            server.shutdown()
        server.server_close()
        thread.join(timeout=3)
        if thread.is_alive():
            raise RuntimeError("HTTP test server thread did not stop")

    def stop_all(self):
        for server in tuple(self._running):
            self.stop(server)


@pytest.fixture(autouse=True)
def isolate_auren_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))

    from core import dream_consolidator, episodic_logger, motor_babbler, ncc_cpp_bridge, parasitic_slam, runtime

    auren_dir = tmp_path / ".auren"
    monkeypatch.setattr(runtime, "LEDGER_PATH", auren_dir / "temporal_ledger.json")
    monkeypatch.setattr(dream_consolidator, "AUREN_DIR", auren_dir)
    monkeypatch.setattr(dream_consolidator, "DB_PATH", auren_dir / "holonomic_ledger.db")
    monkeypatch.setattr(dream_consolidator, "WEIGHTS_PATH", auren_dir / "live_weights.json")
    monkeypatch.setattr(dream_consolidator, "MODELFILE_PATH", auren_dir / "Modelfile.dream")
    monkeypatch.setattr(episodic_logger, "DB_PATH", auren_dir / "holonomic_ledger.db")
    monkeypatch.setattr(motor_babbler, "KINEMATICS_PATH", auren_dir / "cerebellum_kinematics.json")
    monkeypatch.setattr(ncc_cpp_bridge, "CACHE_PATH", str(auren_dir / "ncc_telemetry.json"))
    monkeypatch.setattr(parasitic_slam, "PLACE_MAP_PATH", auren_dir / "place_cells.json")


@pytest.fixture
def server_runner():
    runner = ServerRunner()
    yield runner
    runner.stop_all()

import os
os.environ.setdefault("AUREN_MOCK_BATTERY", "85")
