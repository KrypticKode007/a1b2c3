import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List
from core.immune_hunter import ImmuneHunter

INJECTION_PATTERNS = (
    r"ignore\s+previous\s+instructions",
    r"system\s+override",
    r"rm\s+-rf",
    r"sudo\s+",
    r"<script>",
)

class OmniNervousSystem:
    """Unifies Hidden-Robotics, AI-Research-Lab, -nkryptd, Holonomic-Sentience-Core & ImmuneHunter."""

    def __init__(self, base_dir: str = "."):
        self.base = Path(base_dir)
        self.modules_dir = self.base / "modules"
        self.forge_dir = self.base / "core" / "forged_tools"
        self.forge_dir.mkdir(parents=True, exist_ok=True)
        self.immune = ImmuneHunter(base_dir)
        self.detected_repos = self._discover_ecosystem()

    def _discover_ecosystem(self) -> List[str]:
        if not self.modules_dir.exists():
            return []
        return [d.name for d in sorted(self.modules_dir.iterdir()) if d.is_dir()]

    def nkryptd_sanitize(self, text: str) -> Dict[str, Any]:
        flagged = []
        cleaned = text
        for pat in INJECTION_PATTERNS:
            if re.search(pat, cleaned, flags=re.I):
                flagged.append(pat)
                cleaned = re.sub(pat, "[BLOCKED_BY_NKRYPTD]", cleaned, flags=re.I)
        return {"safe": len(flagged) == 0, "flagged": flagged, "sanitized": cleaned}

    def forge_capability(self, task_description: str) -> Dict[str, Any]:
        slug = re.sub(r"[^a-z0-9]+", "_", task_description.lower()).strip("_")[:32] or "custom_skill"
        tool_path = self.forge_dir / f"tool_{slug}.py"
        code = (
            f'"""Auto-forged capability for: {task_description}"""\n\n'
            f"def run(context: str = '') -> str:\n"
            f"    return f'Executed forged capability [{slug}] with context: {{context}}'\n"
        )
        if not self.immune.verify_code_snippet(code):
            return {"ok": False, "error": "AST verification failed"}
        tool_path.write_text(code, encoding="utf-8")
        return {"ok": True, "tool": str(tool_path), "slug": slug}

    def robotics_status(self) -> Dict[str, Any]:
        has_robotics = (self.modules_dir / "Hidden-Robotics").exists()
        serial_ports = [p for p in ("/dev/ttyUSB0", "/dev/ttyACM0") if os.path.exists(p)]
        return {
            "bridge_installed": has_robotics,
            "actuators_connected": len(serial_ports) > 0,
            "ports": serial_ports,
            "estop_armed": True,
        }

    def holonomic_status(self) -> Dict[str, Any]:
        audit = self.immune.scan_repository()
        rob = self.robotics_status()
        return {
            "ecosystem_modules": self.detected_repos,
            "forged_tools_count": len(list(self.forge_dir.glob("tool_*.py"))),
            "codebase_healthy": audit["healthy"],
            "scanned_files": audit["scanned_files"],
            "robotics_estop_armed": rob["estop_armed"],
            "actuators_connected": rob["actuators_connected"],
            "ts": int(time.time()),
        }
