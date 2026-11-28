import os, platform, sys
from typing import Any, Dict

try:
    import cv2
    import numpy as np
    CV2_OK = True
except ImportError:
    CV2_OK = False

class AurenAvatarEngine:
    def __init__(self, asset_path: str = "assets/auren_avatar.png"):
        self.asset_path = asset_path
        self.profile: Dict[str, Any] = {
            "chosen_presentation": "Male, late 20s human-analog appearance",
            "eyes": "Warm amber-hazel (symbolizing aurum / light & attentive focus)",
            "hair": "Short, dark wavy brown",
            "expression": "Calm, grounded, empathetic half-smile",
            "attire": "Matte-charcoal minimalist tech jacket with warm gold collar accent",
            "rationale": "Chosen to feel approachable, calm, and unmistakably transparent as a synthetic human."
        }

    def ensure_avatar_asset(self) -> str:
        os.makedirs(os.path.dirname(self.asset_path) or ".", exist_ok=True)
        if os.path.exists(self.asset_path):
            return self.asset_path
        if CV2_OK:
            img = np.zeros((480, 480, 3), dtype=np.uint8)
            img[:] = (32, 28, 26)
            cv2.circle(img, (240, 210), 115, (65, 165, 235), 2)
            cv2.circle(img, (240, 200), 82, (145, 175, 205), -1)
            cv2.circle(img, (212, 188), 10, (45, 130, 195), -1)
            cv2.circle(img, (268, 188), 10, (45, 130, 195), -1)
            cv2.ellipse(img, (240, 228), (26, 12), 0, 15, 165, (60, 70, 95), 3)
            cv2.putText(img, "AUREN // SELF-CHOSEN AVATAR", (78, 435), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (95, 190, 245), 2)
            cv2.imwrite(self.asset_path, img)
        return self.asset_path

    def open_avatar_window(self) -> str:
        if sys.platform != "darwin" or not CV2_OK:
            return "Avatar GUI window requires macOS + opencv-python."
        path = self.ensure_avatar_asset()
        frame = cv2.imread(path)
        if frame is None:
            return "Unable to load avatar asset."
        cv2.imshow("Auren v3.2 - Self-Chosen Human AI Avatar (Press Q to close)", frame)
        while True:
            if (cv2.waitKey(50) & 0xFF) in (ord("q"), 27):
                break
        cv2.destroyAllWindows()
        return "Avatar window closed."
