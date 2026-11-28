import os, platform, sys
from typing import Any, Dict

class AppleSiliconProfiler:
    @staticmethod
    def hardware_profile() -> Dict[str, Any]:
        is_macos = sys.platform == "darwin"
        arch = platform.machine()
        is_apple_silicon = is_macos and (arch == "arm64")
        mlx_ok = False
        mps_ok = False
        try:
            import mlx.core
            mlx_ok = True
        except Exception:
            pass
        try:
            import torch
            mps_ok = bool(getattr(torch.backends, "mps", None) and torch.backends.mps.is_available())
        except Exception:
            pass
        backend = "MLX_UNIFIED_MEMORY" if mlx_ok else ("PYTORCH_METAL_MPS" if mps_ok else ("APPLE_ARM64_CPU" if is_apple_silicon else "PORTABLE_CPU"))
        return dict(
            os=platform.system(),
            arch=arch,
            apple_silicon=is_apple_silicon,
            cpu_cores=os.cpu_count() or 1,
            accel_backend=backend,
            recommended_vision_fps=30.0 if is_apple_silicon else 10.0
        )
