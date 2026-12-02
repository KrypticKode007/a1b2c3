# Auren macOS Workstation — Experimental Local Assistant

## 1. System Requirements
* macOS 13 or newer
* Python 3.10 or newer
* Ollama installed locally for generated answers
* Apple Silicon is recommended for local model performance; 8GB+ memory is recommended.

## 2. Install Ollama and Models
Install Ollama from [ollama.com](https://ollama.com), start it, then pull the models used by the local router:
```bash
ollama pull llama3.2:1b
ollama pull qwen2.5-coder:3b
```

## 3. Install and Launch Auren
```bash
./setup_macos_app.sh
./Launch_Auren.command
```

The setup script also configures the repository's commit and push approval hooks. In other clones, run `bash scripts/install_git_hooks.sh`.

The default provider is loopback Ollama. Having `OPENAI_API_KEY` set does not enable a hosted provider. To explicitly use an OpenAI-compatible endpoint, set `LLM_PROVIDER=openai-compatible`, then configure `LLM_API_KEY` (or `OPENAI_API_KEY`) and optionally `LLM_BASE_URL`.

## 4. Try the Assistant
At the `You >` prompt:
* Ask a question to get a response from the selected local model.
* Use `hud` to open the local web interface.
* Use `index-dir ./your_folder` to index supported local documents.
* Use `recall <query>` to inspect retrieved memories.
* Use `exit` to stop.

The assistant can fall back to retrieval-only operation if Ollama is unavailable; it will say so rather than pretend to generate an answer. PDF and DOCX parsing is included in the base install. Voice input is optional and uses local Whisper transcription; the model may need to be downloaded before first use. Camera analysis is basic OpenCV face/motion telemetry, not general-purpose object recognition.

## 5. Run Tests
```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

The robotics, autonomy, and bio-inspired modules are experimental. Their unit tests do not certify physical robot safety; do not connect motors without an independent hardware emergency stop and supervised testing.
