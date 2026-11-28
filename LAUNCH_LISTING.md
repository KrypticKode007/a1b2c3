# Auren Workstation (v5.3) — Product Listing & Release Notes

## Gumroad / Lemon Squeezy Product Title
**Auren Workstation v5.3 — Private Offline Compound AI & Document Engine for Mac (8GB+ RAM)**

## Short Tagline
Chat with PDFs, Word contracts, and CSV spreadsheets 100% offline on Apple Silicon—with voice barge-in, verified Python math, and zero monthly fees.

## Product Description (Copy & Paste)
Stop paying $20–$60/month to upload sensitive client contracts, financial spreadsheets, and private notes to cloud AI servers.

**Auren Workstation** turns any **8GB+ Apple Silicon Mac (M1/M2/M3/M4)** into a self-contained, voice-enabled research and coding workstation that runs 100% locally.

### What Makes Auren Different
* **Offline Document Intelligence with Citations:** Drop `.pdf`, `.docx`, `.csv`, and `.md` files into your workspace (`index-dir`). Auren indexes your documents into ACT-R cognitive memory and Hybrid Neural Graph-RAG, citing exact page and row numbers.
* **Verified Python Math (No Hallucinated Numbers):** Ask questions about CSV revenue tables or financial reports—Auren writes and executes Python in an isolated sandbox (`code_verifier.py`) to verify calculations before answering.
* **Engineered for 8GB Unified Memory:** Automatically routes fast voice turns to `llama3.2:1b` (~1.1 GB) and heavy coding or document synthesis to `qwen2.5-coder:3b` (~2.2 GB) without thermal throttling.
* **Hands-Free Voice & Vision:** Built-in Silero VAD real-time speech interruption (`vad-on`), streaming TTS, and optional camera episodic memory.
* **Custom MLX 4-Bit QLoRA Fine-Tuning (Studio Edition):** Export your highest-frequency local knowledge into `train.jsonl` and train a private specialist adapter directly on your Mac.

### Editions
* **Pro Workstation ($79 One-Time):** Full macOS Spotlight app (`Auren.app`), PDF/DOCX/CSV parser, Web HUD, streaming voice + VAD barge-in, 1 commercial seat, and 1 year of automatic GitHub updates.
* **Studio / Agency ($299 One-Time):** Everything in Pro + MLX 4-bit QLoRA custom domain fine-tuning, multi-folder workspaces, and up to 5 commercial seats.

### Requirements
* Apple Silicon Mac (M1, M2, M3, or M4) with 8GB+ RAM
* macOS 13.0+ and Ollama (free)

---

## GitHub Release Notes (`v5.3.0`)
### What's New in v5.3.0
* **Multi-Format Document Parser (`core/document_parser.py`):** Added native extraction and chunking with `[filename | Page X / Row Y]` citations for `.pdf`, `.docx`, and `.csv` files.
* **Upgraded `LocalWorkspaceIndexer` (`core/workspace_indexer.py`):** Integrated multi-chunk document ingestion directly into `index-dir` with 8GB-safe memory caps (`max_chunks_per_file=8`).
* **Automated macOS Dependency Setup (`setup_macos_app.sh`):** Added `pypdf` and `python-docx` to one-click Spotlight installer.
* **Commercial Documentation Suite:** Added `ONBOARDING.md`, `SECURITY_WHITEPAPER.md`, `PRICING.md`, and v5.3+ dual-licensing terms.
