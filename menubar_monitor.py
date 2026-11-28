#!/usr/bin/env python3
import subprocess, sys, time

def run_menubar():
    if sys.platform != "darwin":
        print("macOS Menu Bar Monitor runs only on darwin.")
        return
    try:
        import rumps
        class AurenStatusBar(rumps.App):
            def __init__(self):
                super().__init__("Auren", title="◈ Auren v3.2")
            @rumps.clicked("Launch Auren Terminal")
            def launch(self, _):
                subprocess.Popen(["open", "-a", "Auren"])
        AurenStatusBar().run()
    except ImportError:
        subprocess.run(["osascript", "-e", "display notification \"Auren v3.2 Engineering Daemon Active\" with title \"Auren macOS\""])

if __name__ == "__main__":
    run_menubar()
