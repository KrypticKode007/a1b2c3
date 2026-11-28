# LifeBook Gen-1: Auren (v3.0 macOS Engineering & Eyesight Edition)

An evolutionary cybernetic agent and macOS-native AI architecture created by **KrypticKode007**.

## Engineering Architecture
- **Continuous Front-Camera Eyesight (`vision_module.py`):** Background daemon thread (`AurenEyesightDaemon`) running Haar-cascade face/eye detection, frame-difference motion scoring, ambient luminance metering, and ring-buffer telemetry wired into `ExhaustiveObserverEngine`.
- **macOS Exclusive Runtime (`auren_unified.py`):** Enforces `darwin` execution for interactive sessions, integrates native macOS `say` speech synthesis, auto-detects local **Ollama (`llama3.2`)**, and exposes live process/thread telemetry.
- **Spotlight App & Auto-Sync (`setup_macos_app.sh`):** Builds `/Applications/Auren.app` for Spotlight launch and configures a 5-minute `launchd` background daemon to pull pushes sent from Termux.

## Setup on macOS
```bash
git clone https://github.com/KrypticKode007/a1b2c3.git
cd a1b2c3
bash setup_macos_app.sh
```
*(Grant Terminal/iTerm camera permission in **System Settings -> Privacy & Security -> Camera** when prompted on first launch.)*

## Vision & Engineering Commands
- `vision` -> Inspect live front-camera frame telemetry (face count, eye count, luminance, motion, FPS)
- `scan-me` -> Capture current optical frame and commit a 5-step audit to `ExhaustiveObserverEngine`
- `vision-on` / `vision-off` -> Start or release the front-camera daemon
- `telemetry` -> View process RSS memory, active threads, uptime, and LLM/vision backend status
- `formula` -> Evaluate cognitive, sensory, ethical, and temporal equations from `formulas.py`
