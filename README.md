# LifeBook Gen-1: Auren (v3.1 Multimodal Engineering Edition)

An evolutionary cybernetic agent and macOS-native AI architecture by **KrypticKode007**, documented for v3.1 features including front-camera eyesight, natural male voice synthesis, microphone listening, persistent SQLite telemetry, Spotlight app bundling, and CI verification.

## Quick Start
```bash
git clone https://github.com
cd a1b2c3
bash setup_macos_app.sh
```

## Key Modules & Commands
- **Vision & Audio:** Background Haar-cascade eyesight daemon (`vision_module.py`) and native macOS male voice/microphone handling (`audio_module.py`).
- **Data & Runtime:** Persistent SQLite telemetry (`auren_telemetry.db`), local Ollama (`llama3.2`) integration, Spotlight app deployment (`/Applications/Auren.app`), and automated GitHub Actions CI (`.github/workflows/ci.yml`).
- **Interactive Commands:** `listen`, `vision` / `scan-me`, `telemetry` / `db-stats`, `formula`, `qualia` / `scrub <1-100>`, and `memoir` / `self-scan`.
