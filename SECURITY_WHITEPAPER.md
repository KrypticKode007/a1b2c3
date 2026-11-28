# Auren Security & Data Privacy Architecture

## Executive Summary
Auren Workstation is engineered for air-gapped and privacy-sensitive environments (legal, healthcare, finance, and proprietary R&D). **Zero user documents, voice recordings, camera frames, or prompts ever leave the local machine.**

## Core Security Guarantees
1. **100% Local Inference & Embeddings:** All LLM routing (`llama3.2:1b`, `qwen2.5-coder:3b`) and vector embeddings (`nomic-embed-text`) execute locally via Ollama and Apple MLX/MPS.
2. **Local-Only SQLite WAL Storage:** Episodic ACT-R memories and Graph-RAG indexes are stored in a local SQLite database (`telemetry_db.py`) encrypted at rest by macOS FileVault.
3. **Isolated Code Execution Sandbox:** Quantitative queries verified via `core/code_verifier.py` run in a restricted subprocess with timeout guards to prevent runaway execution.
4. **Zero Outbound Telemetry:** No third-party analytics SDKs, crash reporters, or cloud API keys are required or bundled.
