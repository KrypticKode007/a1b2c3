# Auren v5.0 — Command Reference

## macOS & Core Commands
- Setup & runtime: `bash setup_macos_app.sh`, `python3 auren_unified.py`
- Frontier discovery: `graph-rag <query>`, `discover`, `evolve`, `silicon`
- Cognitive, Vision & Audio: `cognitive-bench`, `vision`, `listen`, `avatar-window`, `tools`, `telemetry`

## Streaming Voice, VAD Barge-In & ACT-R Memory
- Streaming TTS with barge-in: `stream <prompt>`
- Real-time Silero VAD mic monitor: `vad-on`, `vad-off`
- Wake-word daemon: `wake-word`, `wake-off`
- ACT-R time-decay & semantic recall: `recall <query>` (or tool `actr_recall`)
- Latency & embedding telemetry: `bench`, `replay`
- Temporal & observer inspection: `qualia`, `scrub <1-100>`, `self-scan`, `scan-me`, `vision-window`, `hud`, `formula`
- Hands-free continuous conversation loop: `hands-free`, `hands-free-off`
- Vision-to-ACT-R episodic memory bridge: `vision-memory`
