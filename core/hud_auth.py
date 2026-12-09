"""Deterministic Bearer Token Authentication for Auren Web & Termux HUDs."""

import hmac
import os
import secrets
from pathlib import Path
from typing import Mapping, Optional

DEFAULT_TOKEN_PATH = Path.home() / ".auren" / "hud.token"


def get_or_create_hud_token(token_path: Optional[Path] = None) -> str:
    """Return AUREN_HUD_TOKEN from env, or load/create a 256-bit local token file."""
    env_token = os.environ.get("AUREN_HUD_TOKEN", "").strip()
    if env_token:
        return env_token

    path = Path(token_path) if token_path else DEFAULT_TOKEN_PATH
    if path.exists():
        stored = path.read_text(encoding="utf-8").strip()
        if len(stored) >= 32:
            return stored

    path.parent.mkdir(parents=True, exist_ok=True)
    generated = secrets.token_urlsafe(32)
    path.write_text(generated + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return generated


def extract_request_token(
    headers: Mapping[str, str],
    query_token: Optional[str] = None,
) -> str:
    """Extract bearer token from Authorization header, X-Auren-Token, or query param."""
    norm_headers = {k.lower(): v.strip() for k, v in headers.items()}
    auth_header = norm_headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()

    custom_header = norm_headers.get("x-auren-token", "")
    if custom_header:
        return custom_header

    if query_token:
        return str(query_token).strip()

    return ""


def verify_hud_token(
    headers: Mapping[str, str],
    expected_token: str,
    query_token: Optional[str] = None,
) -> bool:
    """Constant-time token check to prevent timing side-channels."""
    if not expected_token:
        return False
    provided = extract_request_token(headers, query_token=query_token)
    if not provided:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), expected_token.encode("utf-8"))
