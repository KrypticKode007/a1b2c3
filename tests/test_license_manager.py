import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
from core.license_manager import LicenseManager

def test_license_activation_and_offline_cache():
    with tempfile.TemporaryDirectory() as tmpdir:
        lm = LicenseManager(cache_path=Path(tmpdir) / "license.json")
        assert lm.get_status()["tier"] == "community"
        assert lm.has_feature("document_parser") is False

        fake_resp = MagicMock()
        fake_resp.read.return_value = json.dumps({
            "success": True,
            "purchase": {"email": "buyer@agency.com", "variants": "(Studio / Agency)"},
        }).encode("utf-8")
        fake_resp.__enter__.return_value = fake_resp

        with patch("urllib.request.urlopen", return_value=fake_resp):
            res = lm.activate_key("TEST-STUDIO-KEY-1234", provider="gumroad")

        assert res["ok"] is True
        assert res["tier"] == "studio"
        assert lm.has_feature("document_parser") is True
        assert lm.has_feature("mlx_lora") is True
