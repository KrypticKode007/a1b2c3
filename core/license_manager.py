import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Union

TIER_FEATURES = {
    "community": {"chat", "avatar_3d", "temporal_memory"},
    "pro": {"chat", "avatar_3d", "temporal_memory", "document_parser", "code_verifier", "mlx_lora"},
    "studio": {"chat", "avatar_3d", "temporal_memory", "document_parser", "code_verifier", "mlx_lora", "robotics_bridge"},
    "enterprise": {"chat", "avatar_3d", "temporal_memory", "document_parser", "code_verifier", "mlx_lora", "robotics_bridge"},
}

class LicenseManager:
    """Validates Lemon Squeezy & Gumroad license keys with offline local cache."""

    def __init__(self, cache_path: Union[str, Path] = "~/.auren/license.json"):
        self.path = Path(os.path.expanduser(str(cache_path)))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.state: Dict[str, Any] = self._load()

    def _load(self) -> Dict[str, Any]:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return {"ok": False, "valid": False, "tier": "community", "key_masked": "", "activated_at": 0}

    def _save(self) -> None:
        try:
            self.path.write_text(json.dumps(self.state, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _tier_from_variant(self, variant: str) -> str:
        low = variant.lower()
        if "studio" in low or "agency" in low:
            return "studio"
        if "robotics" in low or "enterprise" in low:
            return "enterprise"
        return "pro"

    def activate_key(self, license_key: str, provider: str = "lemonsqueezy", instance_name: str = "Auren-Workstation") -> Dict[str, Any]:
        key = license_key.strip()
        if not key:
            return {"ok": False, "valid": False, "error": "Empty license key."}

        if provider.lower() == "gumroad":
            url = "https://gumroad.com"
            payload = urllib.parse.urlencode({"product_id": "auren-workstation", "license_key": key}).encode("utf-8")
        else:
            url = "https://lemonsqueezy.com"
            payload = urllib.parse.urlencode({"license_key": key, "instance_name": instance_name}).encode("utf-8")

        try:
            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"},
            )
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("success") or data.get("valid") or data.get("activated"):
                    variant = (
                        data.get("purchase", {}).get("variants")
                        or data.get("meta", {}).get("variant_name")
                        or "Pro"
                    )
                    tier = self._tier_from_variant(str(variant))
                    self.state = {
                        "ok": True,
                        "valid": True,
                        "tier": tier,
                        "provider": provider.lower(),
                        "key_masked": f"{key[:4]}...{key[-4:]}" if len(key) >= 8 else "****",
                        "activated_at": int(time.time()),
                    }
                    self._save()
                    return self.state
                return {"ok": False, "valid": False, "error": data.get("error", "Invalid license key.")}
        except Exception as exc:
            return {"ok": False, "valid": False, "error": f"License server unreachable: {exc}"}

    def activate(self, license_key: str, instance_name: str = "Auren-Workstation") -> Dict[str, Any]:
        return self.activate_key(license_key, provider="lemonsqueezy", instance_name=instance_name)

    def get_status(self) -> Dict[str, Any]:
        return self.state

    def status(self) -> Dict[str, Any]:
        return self.state

    def has_feature(self, feature_name: str) -> bool:
        tier = str(self.state.get("tier", "community")).lower()
        return feature_name in TIER_FEATURES.get(tier, TIER_FEATURES["community"])
