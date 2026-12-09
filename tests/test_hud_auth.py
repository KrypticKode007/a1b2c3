"""Unit tests for core/hud_auth.py."""

import os
from pathlib import Path
from core.hud_auth import (
    extract_request_token,
    get_or_create_hud_token,
    verify_hud_token,
)


def test_token_generation_and_persistence(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("AUREN_HUD_TOKEN", raising=False)
    token_file = tmp_path / "hud.token"

    t1 = get_or_create_hud_token(token_file)
    assert len(t1) >= 32
    assert token_file.exists()

    # Subsequent calls must return the exact persisted token
    t2 = get_or_create_hud_token(token_file)
    assert t1 == t2


def test_env_token_overrides_file(tmp_path: Path, monkeypatch):
    token_file = tmp_path / "hud.token"
    token_file.write_text("file_token_123456789012345678901234567890\n", encoding="utf-8")

    monkeypatch.setenv("AUREN_HUD_TOKEN", "env_override_secret_token_9876543210")
    assert get_or_create_hud_token(token_file) == "env_override_secret_token_9876543210"


def test_verify_hud_token_headers_and_query():
    secret = "super_secret_auren_token_1234567890"

    assert verify_hud_token({"Authorization": f"Bearer {secret}"}, secret) is True
    assert verify_hud_token({"X-Auren-Token": secret}, secret) is True
    assert verify_hud_token({}, secret, query_token=secret) is True

    assert verify_hud_token({"Authorization": "Bearer wrong_token"}, secret) is False
    assert verify_hud_token({}, secret) is False
    assert verify_hud_token({"Authorization": f"Bearer {secret}"}, "") is False
    assert extract_request_token({"x-auren-token": " abc "}) == "abc"


def test_web_hud_middleware_enforces_token(monkeypatch):
    from fastapi.testclient import TestClient
    from web_hud import create_hud_app

    secret = "test_enforced_hud_secret_token_123456"
    monkeypatch.setenv("AUREN_HUD_TOKEN", secret)
    monkeypatch.setenv("AUREN_HUD_ENFORCE_AUTH", "1")

    class DummySys:
        pass

    app = create_hud_app(DummySys())
    client = TestClient(app)

    # Unauthenticated API call must be rejected with 401
    r_unauth = client.get("/api/m7/state")
    assert r_unauth.status_code == 401

    # Authenticated API call via Bearer header must pass auth (200)
    r_auth = client.get("/api/m7/state", headers={"Authorization": f"Bearer {secret}"})
    assert r_auth.status_code == 200
