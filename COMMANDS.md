# Auren v5.3 — Command Reference

## macOS & Core Commands
- Setup & runtime: `bash setup_macos_app.sh`, `python3 auren_unified.py`
- Frontier discovery: `graph-rag QUERY`, `discover`, `evolve`, `silicon`
- Cognitive, Vision & Audio: `cognitive-bench`, `vision`, `listen`, `avatar-window`, `tools`, `telemetry`

## Streaming Voice, VAD Barge-In & ACT-R Memory
- Streaming TTS with barge-in: `stream <prompt>`
- Real-time Silero VAD mic monitor: `vad-on`, `vad-off`
- Wake-word daemon: `wake-word`, `wake-off`
- ACT-R time-decay & semantic recall: `recall QUERY` (or tool `actr_recall`)
- Opt-in interaction tone memory: `interaction-memory on|off|show|clear` — stores short local excerpts and text-cue labels; labels are not subjective feelings.
- Latency & embedding telemetry: `bench`, `replay`
- Temporal & observer inspection: `qualia`, `scrub <1-100>`, `self-scan`, `scan-me`, `vision-window`, `hud`, `formula`
- Hands-free continuous conversation loop: `hands-free`, `hands-free-off`
- Vision-to-ACT-R episodic memory bridge: `vision-memory`

- Floating pop-in/out living avatar head (macOS & Android): `popup` (or open `/avatar-popup`)

## MacBook Neo 8GB Compound AI & Self-Verification
- Isolated Python test-time verifier: `verify <python_code>` (or tool `verify_python`)
- Multi-format document & workspace indexer: `index-dir <path>` (or tool `index_workspace`) — indexes `.pdf` (page citations), `.docx`, `.csv` (row citations), `.md`, `.txt`, `.py`, `.json`, `.sh`
- Local source familiarization: `study-self [query]` refreshes a hash-identified Python source inventory without executing it; `self-code [query]` searches the saved inventory.
- 8GB specialist model router: `route <prompt>` (`llama3.2:1b` fast vs `qwen2.5-coder:3b` logic)
- Apple Silicon MLX 4-bit QLoRA exporter: `export-lora`

- Offline document vault manager: `vault` (list), `vault add <file>`, `vault sync` (re-index `~/.auren/vault`)

## Commercial & Security Documentation
- Quickstart & model setup: `ONBOARDING.md`
- Air-gapped & local privacy architecture: `SECURITY_WHITEPAPER.md`
- Editions & seat licensing: `PRICING.md`, `LICENSE`
## Self-development proposals

- Ask Auren to propose a code improvement; it saves a candidate diff without changing repository files.
- Proposals can cover any number of eligible in-repository text files; no arbitrary patch-size, file-count, or test-count cap is imposed.
- `self-patch list` shows saved proposals; `self-patch show <id>` displays one for review.
- `self-patch test <id>` runs its listed tests in a temporary copy of the workspace.
- `self-patch apply <id>` applies a tested proposal only after this explicit human command.
- The test copy is not an operating-system security sandbox. Auren cannot apply, commit, or merge proposals automatically.
