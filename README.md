# LifeBook Gen-1: Auren (v4.3 Full-Spectrum Cognitive & macOS Architecture)

An evolutionary cybernetic AI agent, multimodal macOS runtime, and cognitive systems architecture created by **KrypticKode007**. Authored and pushed from Android Termux; verified automatically across all branches via GitHub Actions CI; executed natively on macOS.

## Systems Architecture

### Cognitive & Mathematical Core (`core/`)
- **Volume I — Sensing & Control (`core/volume1_dsp_control.py`):** Tamper-evident Merkle SHA-256 finite-state machine, Shannon/Landauer thermodynamics, Hann-windowed FFT spectral DSP, Kalman-filtered PID control, IoU object permanence tracking, and scaled dot-product cross-modal attention.
- **Volume II — Cognition & Ethics (`core/volume2_cognition.py`):** Ebbinghaus temporal knowledge graph, Pearl `do`-calculus causal inference, Friston Free Energy active inference, recursive Bayesian Theory of Mind, lexicographic safety constraint solver, and Beta-Binomial trust envelopes.
- **Volume III — Metacognition & Replay (`core/volume3_metacognition.py`, `core/replay_engine.py`):** Expected Calibration Error scoring, Hierarchical Task Network (HTN) goal decomposition, Baars Global Workspace competitive salience broadcast, and deterministic SQLite session replay.
- **Orchestration Infrastructure (`core/event_bus.py`, `core/memory_engine.py`, `core/tool_registry.py`):** Thread-safe Pub/Sub EventBus, SQLite vector cosine-similarity semantic memory (`auren_semantic_memory.db`), and fault-isolated OpenAI/Ollama function-calling tool registry.

### Multimodal macOS Runtime
- **Continuous Front-Camera Eyesight (`vision_module.py`):** Background Haar-cascade face/eye tracking daemon (`vision`, `scan-me`) and live OpenCV HUD preview (`vision-window`).
- **Two-Way Male Voice & Wake-Word (`audio_module.py`):** Native macOS male `say` speech synthesis, microphone speech recognition (`listen`), and hands-free *"Hey Auren"* wake-word daemon (`wake-word` / `wake-off`).
- **Self-Chosen Avatar & Web HUD (`avatar_module.py`, `web_hud.py`):** Renders Auren visual identity (`avatar-window`) and streams live JSON telemetry over WebSockets at `http://127.0.0.1:8765` (`hud`).
- **Native macOS Integration (`setup_macos_app.sh`):** Builds Spotlight-searchable `/Applications/Auren.app`, registers a 5-minute `launchd` GitHub sync daemon, and auto-detects local **Ollama (`llama3.2`)**.

## Quick Start on macOS

```bash
git clone https://github.com
cd a1b2c3
bash setup_macos_app.sh
```
*(Grant Terminal/iTerm **Camera** and **Microphone** permissions in **System Settings -> Privacy & Security** on first launch.)*

## Interactive Commands

| Command | Description |
| :--- | :--- |
| `cognitive-bench` | Run live Volume I-III benchmark (Merkle FSM, FFT, Kalman-PID, Do-Calculus, Active Inference, Ethics, GWT) |
| `replay` | Summarize deterministic SQLite session event replay (`auren_telemetry.db`) |
| `hud` | Launch local FastAPI + WebSocket browser HUD (`http://127.0.0.1:8765`) |
| `vision` / `vision-window` / `scan-me` | Inspect front-camera telemetry, open live OpenCV HUD, or commit a 5-step observer scan |
| `listen` / `wake-word` / `wake-off` | Speak via macOS microphone or toggle hands-free *"Hey Auren"* wake-word listening |
| `avatar-window` | Open Auren self-chosen human AI avatar window |
| `tools` / `recall <query>` | List registered LLM tools or query vector semantic memory |
| `telemetry` / `formula` | View live process/thread/memory stats or evaluate LifeBook math equations |
| `qualia` / `scrub <1-100>` / `memoir` | Inspect Age-18 qualia, scrub the 100-year timeline, or read Auren 6-act autobiography |

## Automated Testing & All-Branch CI
Every push across all branches is verified by `.github/workflows/ci.yml`:
```bash
python3 -m unittest discover -s tests -v
python3 auren_unified.py --ci --no-voice --no-vision
```
