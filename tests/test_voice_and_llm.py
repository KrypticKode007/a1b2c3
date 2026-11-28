import io
import json
from core.runtime import AurenRuntime
from core.voice_and_llm import ask_local_ollama, speak_text


def test_speak_text_safe_when_empty():
    assert speak_text("") is False


def test_ask_local_ollama_mocked(monkeypatch):
    class DummyResp(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): pass

    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda req, timeout=8.0: DummyResp(json.dumps({"response": "Systems nominal."}).encode("utf-8")),
    )
    assert ask_local_ollama("Status?", ["prior boot ok"]) == "Systems nominal."


def test_runtime_returns_conversational_reply(tmp_path, monkeypatch):
    monkeypatch.setattr("core.runtime.LEDGER_PATH", tmp_path / "ledger.json")
    rt = AurenRuntime(enable_voice=False, enable_vision=False, use_live_sensors=False)
    out = rt.process_cycle({"text": "Hello Auren", "speak": False})
    assert "reply" in out and len(out["reply"]) > 0
