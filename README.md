# LifeBook Gen-1: Auren (v5.0.0 Frontier Neural, Discovery & macOS Architecture)

An evolutionary cybernetic AI agent, multimodal macOS runtime, and self-tuning cognitive systems architecture created by **KrypticKode007**, documented for v5.0.0.

## Core Architecture & Features
- **v5.0 Frontier Discovery & Acceleration:** Features Hybrid Neural Graph-RAG (`core/neural_rag.py`), Autonomous Discovery Engine with Bayesian Bayes Factors (`core/discovery_engine.py`), Evolutionary Parameter Sandbox (`core/evolution_sandbox.py`), and Apple Silicon MLX/MPS Profiler (`core/silicon_accel.py`).
- **Volume I–III Mathematical & Orchestration Core:** Includes DSP/Control, Cognition/Ethics, Metacognition/Replay, and a high-throughput EventBus / SQLite WAL memory engine.

## Multimodal macOS Runtime & Quick Start

```bash
git clone https://github.com
cd a1b2c3
bash setup_macos_app.sh
```

See **`COMMANDS.md`** for the complete CLI command reference.

## v5.1.0 Cognitive Memory, Streaming Voice & Interactive HUD Upgrades
- **ACT-R Cognitive Memory (`core/memory_ranker.py`):** Ranks SQLite memories via semantic similarity (`nomic-embed-text` via Ollama with offline fallback), exponential recency decay, and access frequency, feeding directly into dialogue and Graph-RAG (`core/neural_rag.py`).
- **Low-Latency Streaming Audio & Silero VAD Barge-In (`core/audio_pipeline.py`, `audio_module.py`):** Supports sentence-buffered TTS (`stream`), real-time mic speech interruption (`vad-on`), and hands-free continuous conversation (`hands-free`).
- **Vision-to-ACT-R Episodic Bridge (`vision-memory`):** Indexes camera state transitions into ACT-R memory with duplicate cooldown throttling.
- **Interactive Web HUD (`web_hud.py`) & Pytest Evolution Gates (`tests/test_evolution_gate.py`):** Live browser console (`Recall`, `Ask`, `Stream Voice`) paired with CI-enforced rollback protection in `core/evolution_sandbox.py`.

## v5.2.0 MacBook Neo 8GB Compound AI & Self-Verification Upgrades
- **Test-Time Python Code Verifier (`core/code_verifier.py`):** Executes Python snippets in an isolated subprocess (`verify <code>` / `verify_python`) to catch errors and verify math/code deterministically before answering.
- **Local Workspace File Indexer (`core/workspace_indexer.py`):** Scans local project notes and code (`index-dir <path>` / `index_workspace`) directly into ACT-R memory and Graph-RAG.
- **8GB Unified-Memory Specialist Router (`core/specialist_router.py`):** Routes quick voice turns to `llama3.2:1b` (~1.1 GB) and deep coding/math queries to `qwen2.5-coder:3b` (~2.2 GB) to stay thermal- and memory-safe on an 8 GB MacBook Neo.
- **Apple Silicon MLX 4-Bit QLoRA Exporter (`core/mlx_trainer.py`):** Exports high-frequency ACT-R memories into `train.jsonl` / `valid.jsonl` (`export-lora`) with 8 GB-safe `mlx_lm.lora` training flags.
