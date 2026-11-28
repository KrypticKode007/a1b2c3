from core.vision_bridge import describe_image_with_ollama, run_vision_scan


def test_describe_image_fallback_when_empty():
    msg = describe_image_with_ollama("")
    assert "offline" in msg.lower() or "pending" in msg.lower()


def test_run_vision_scan_mocked_camera(monkeypatch):
    monkeypatch.setattr(
        "core.vision_bridge.capture_android_frame",
        lambda *a, **kw: {"ok": True, "bytes": 128, "image_b64": "YWJj"},
    )
    monkeypatch.setattr(
        "core.vision_bridge.describe_image_with_ollama",
        lambda b64, prompt="": "A workbench with an ESP32 microcontroller.",
    )
    out = run_vision_scan("What is on the desk?")
    assert out["camera_ok"] is True
    assert "ESP32" in out["caption"]
