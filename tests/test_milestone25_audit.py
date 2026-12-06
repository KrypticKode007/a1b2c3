import re
from pathlib import Path

def test_m25_hud_has_zero_broken_routes_or_buttons():
    hud = Path("web_hud.py").read_text(encoding="utf-8")
    routes = set(re.findall(r'@\w+\.(?:get|post|put|delete|api_route)\("([^"]+)"\)', hud))
    fetches = set(re.findall(r"fetch\(['\"](/api/[^'\"]+)['\"]", hud))
    assert not (fetches - routes), f"Broken fetch URLs found: {sorted(fetches - routes)}"

    onclicks = set(re.findall(r'onclick="([a-zA-Z0-9_]+)\(', hud))
    defined_fns = set(re.findall(r'(?:function\s+|window\.)([a-zA-Z0-9_]+)\s*(?:\(|=)', hud))
    assert not (onclicks - defined_fns), f"Broken onclick buttons found: {sorted(onclicks - defined_fns)}"
