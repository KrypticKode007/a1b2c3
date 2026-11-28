# Auren Workstation — 5-Minute macOS Quickstart

## 1. System Requirements
* **Hardware:** Apple Silicon Mac (M1 / M2 / M3 / M4) with **8GB+ Unified Memory**
* **OS:** macOS 13.0 (Ventura) or newer
* **Runtime:** Python 3.10+ and Ollama

## 2. Install Local Models
Install Ollama from [ollama.com](https://ollama.com) and pull the 8GB-optimized model stack:
```bash
ollama pull llama3.2:1b
ollama pull qwen2.5-coder:3b
ollama pull nomic-embed-text
```

## 3. Launch Auren
```bash
bash setup_macos_app.sh
./Launch_Auren.command
```
Grant **Microphone** and **Camera** permissions when prompted by macOS to enable Silero VAD voice barge-in and vision memory.

## 4. First Document Test
1. Place any `.pdf`, `.docx`, `.csv`, or `.md` file inside your workspace folder.
2. Run `index-dir ./your_folder` in the CLI or Web HUD (`web_hud.py`).
3. Ask a question about your document—Auren will cite the exact file and page/row number offline.
