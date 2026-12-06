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
- `self-patch test <id>` runs its listed tests in a retained workspace copy using Linux bubblewrap isolation; it requires `bwrap` and `prlimit` and fails closed when unsupported.
- `self-patch apply <id>` applies a tested proposal only after this explicit human command.
- The sandbox isolates network access, mounts host paths read-only or unmounted, and applies resource limits. It does not protect against kernel vulnerabilities. Auren cannot apply, commit, or merge proposals automatically.

## Git approval hooks

- Install commit and push approval hooks in each clone with `bash scripts/install_git_hooks.sh`.
- The macOS setup script installs them automatically.
- The hooks require an interactive owner approval phrase and reject non-interactive Git operations.

## Workstation, Mobile & Hardware Bridge Commands

* **Start MacBook Workstation HUD (`http://127.0.0`):**
  ```bash
  AUREN_HUD_PORT=8765 OLLAMA_HOST="127.0.0.1:11434" .venv/bin/python -u auren_unified.py --server --no-voice --no-vision
  ```
* **Start Android Termux Pocket HUD (`http://127.0.0`):**
  ```bash
  ./start_pocket_hud.sh
  ```
* **Start ESP32 USB Serial Telemetry Bridge:**
  ```bash
  .venv/bin/python scripts/esp32_serial_bridge.py --hud http://127.0.0.1:8765
  ```
* **Run Full Zero-Bug Shield & Release Gate:**
  ```bash
  .venv/bin/python scripts/bug_shield.py --with-cpp --with-tests && make verify-release
  ```

## Delivered Architecture Milestones (M16–M25)

- **Spatial Digital Twin & Knowledge Graph (`core/milestone16_spatial_graph.py`):** Real-time 2D pose & 2.5 m geofence perimeter canvas, ESP32 serial scanner, and SQLite document knowledge graph.
- **Active Task Board & Custom Workflow Engine (`core/workflow_tasks.py`):** Persistent SQLite task queue (`TODO` -> `IN_PROGRESS` -> `DONE`) and customizable multi-step automation pipelines.
- **Three-Pillar Verification Sweep (`core/code_suite.py`):** Evidence-driven `Craft`, `Harmony`, and `Service` quality gates backed by `BugShield` AST + C++11 verification.
- **Autonomous Task-to-Code Executor & Composure Stabilizer (`core/autonomous_coder.py`):** Executes top-priority coding/audit tasks and calibrates `confidence` and `serenity` baselines.
- **Unified Knowledge Explorer, Power Scheduler & DB Time-Machine (`core/milestone20_nexus_ops.py`):** Cross-memory search, AC/battery-aware background scheduler, 1-click `~/.auren/*.db` snapshots, and local vision capture bridge.
- **Automated Code Healer (`core/code_healer.py`, `scripts/code_healer.py`):** Pre-write AST/syntax validator and automatic tab/CRLF/indentation fixer.
- **Hybrid RAG, Thermal Model Router & Mac-Android Sync (`core/milestone23_evolution.py`):** `nomic-embed-text` + lexical hybrid retrieval, isolated pytest patch sandbox, thermal/battery model selection, and LAN/ADB sync bundles.
- **Turbo Pulse Cache & GZip Cyber-Nexus HUD (`core/milestone24_core_sync.py`, `web_hud.py`):** GZip-compressed, TTL-cached `/api/v24/pulse` telemetry, quiet access logging, automated route/button regression gate, and Dark Gold/Cyan/Teal/Yellow cyber interface.
