# LifeBook Gen-1: Auren Workstation (v5.3)
**Turn any 8GB+ Apple Silicon Mac into an offline, voice-enabled document, research, and coding workstation—with zero cloud fees and zero data leaks.**

Created by **KrypticKode007**.

## Why Professionals Choose Auren
* **Chat With Sensitive Documents Offline (`core/document_parser.py`):** Drop PDFs, Word contracts (`.docx`), and CSV spreadsheets into your local vault. Every answer includes page- or row-level citations powered by Hybrid Neural Graph-RAG (`core/neural_rag.py`) and ACT-R cognitive memory (`core/memory_ranker.py`).
* **Deterministic Math & Data Verification (`core/code_verifier.py`):** Auren writes and executes Python in an isolated subprocess to verify calculations and spreadsheet totals before answering.
* **Engineered for 8GB Unified Memory (`core/specialist_router.py`):** Routes fast voice turns to `llama3.2:1b` (~1.1 GB) and deep coding or document analysis to `qwen2.5-coder:3b` (~2.2 GB) without thermal throttling.
* **Custom Domain Fine-Tuning (`core/mlx_trainer.py`):** Exports high-frequency local memory traces into `train.jsonl` / `valid.jsonl` for 8GB-safe Apple MLX 4-bit QLoRA training.
* **Low-Latency Streaming Voice & Vision (`core/audio_pipeline.py`, `vision_module.py`):** Supports Silero VAD real-time speech barge-in, hands-free conversation, and camera episodic indexing.

## Quick Start & Documentation
* **Setup Guide:** See [ONBOARDING.md](ONBOARDING.md)
* **Security & Privacy Architecture:** See [SECURITY_WHITEPAPER.md](SECURITY_WHITEPAPER.md)
* **Editions & Commercial Licensing:** See [PRICING.md](PRICING.md) and [LICENSE](LICENSE)
* **CLI Reference:** See [COMMANDS.md](COMMANDS.md)

```bash
git clone https://github.com
cd a1b2c3
bash setup_macos_app.sh
```
