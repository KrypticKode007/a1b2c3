import json
import os
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

LICENSE_CACHE_PATH = Path(os.path.expanduser("~/.auren/license.json"))

TIER_FEATURES = {
    "community": {"cli", "actr_memory", "specialist_router"},
    "pro": {"cli", "actr_memory", "specialist_router", "document_parser", "web_hud", "voice_vad"},
    "studio": {"cli", "actr_memory", "specialist_router", "document_parser", "web_hud", "voice_vad", "mlx_lora"},
}

class LicenseManager:
    """Validates and caches Gumroad / Lemon Squeezy commercial licenses with offline support."""

    def __init__(self, cache_path: Path = LICENSE_CACHE_PATH):
        self.cache_path = cache_path

    def get_status(self) -> Dict[str, Any]:
        if self.cache_path.exists():
            try:
                data = json.loads(self.cache_path.read_text(encoding="utf-8"))
                tier = data.get("tier", "community")
                if tier in TIER_FEATURES:
                    return {"active": tier != "community", "tier": tier, "email": data.get("email", "")}
            except Exception:
                pass
        return {"active": False, "tier": "community", "email": ""}

    def has_feature(self, feature: str) -> bool:
        tier = self.get_status()["tier"]
        return feature in TIER_FEATURES.get(tier, TIER_FEATURES["community"])

    def activate_key(
        self,
        license_key: str,
        provider: str = "gumroad",
        product_id: Optional[str] = None,
        tier: str = "pro",
    ) -> Dict[str, Any]:
        key = license_key.strip()
        if not key:
            return {"ok": False, "error": "License key cannot be empty."}
        tier_norm = "studio" if tier.lower().strip() == "studio" else "pro"
        try:
            if provider.lower() == "lemonsqueezy":
                payload = urllib.parse.urlencode({
                    "license_key": key,
                    "instance_name": os.uname().nodename if hasattr(os, "uname") else "macOS",
                }).encode("utf-8")
                req = urllib.request.Request(
                    "https://lemonsqueezy.com",
                    data=payload,
                    headers={"Accept": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                if not body.get("activated") and body.get("license_key", {}).get("status") != "active":
                    return {"ok": False, "error": body.get("error", "Invalid Lemon Squeezy license key.")}
                email = body.get("meta", {}).get("customer_email", "")
            else:
                form = {"license_key": key, "increment_uses_count": "true"}
                if product_id:
                    form["product_id"] = product_id
                payload = urllib.parse.urlencode(form).encode("utf-8")
                req = urllib.request.Request("https://gumroad.com", data=payload)
                with urllib.request.urlopen(req, timeout=10) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                if not body.get("success"):
                    return {"ok": False, "error": body.get("message", "Invalid Gumroad license key.")}
                purchase = body.get("purchase", {})
                if purchase.get("refunded") or purchase.get("chargebacked"):
                    return {"ok": False, "error": "License key has been refunded or revoked."}
                email = purchase.get("email", "")
                variant = str(purchase.get("variants", "")).lower()
                if "studio" in variant or "agency" in variant:
                    tier_norm = "studio"

            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(
                json.dumps({"tier": tier_norm, "email": email, "key_prefix": key[:6]}, indent=2),
                encoding="utf-8",
            )
            return {"ok": True, "tier": tier_norm, "email": email}
        except Exception as exc:
            return {"ok": False, "error": f"Activation failed: {exc}"}
