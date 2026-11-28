import sys
from typing import Optional

try:
    import webview
    WEBVIEW_AVAILABLE = True
except ImportError:
    WEBVIEW_AVAILABLE = False

class PopupController:
    """Manages an always-on-top, frameless floating avatar window on macOS."""

    def __init__(self, url: str = "http://127.0.0"):
        self.url = url
        self.visible = True
        self.window = None

    def toggle(self) -> str:
        if not self.window:
            return "Popup window not initialized."
        if self.visible:
            self.window.hide()
            self.visible = False
            return "Avatar popped out (hidden)."
        self.window.show()
        self.visible = True
        return "Avatar popped in (visible)."

def launch_floating_avatar(url: str = "http://127.0.0") -> Optional[PopupController]:
    if sys.platform != "darwin":
        print("Floating native window runs on macOS. On Android/Termux, open /avatar-popup in Chrome or Termux:Float.")
        return None
    if not WEBVIEW_AVAILABLE:
        print("Install pywebview (`pip3 install --user pywebview`) to launch the floating macOS popup.")
        return None
    ctrl = PopupController(url=url)
    win = webview.create_window(
        "Auren",
        ctrl.url,
        width=320,
        height=410,
        frameless=True,
        transparent=True,
        on_top=True,
        easy_drag=True,
    )
    ctrl.window = win
    webview.start()
    return ctrl

if __name__ == "__main__":
    launch_floating_avatar()
