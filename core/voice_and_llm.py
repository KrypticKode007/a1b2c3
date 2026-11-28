import json
import shutil
import subprocess
import urllib.request
from typing import List


def speak_text(text: str) -> bool:
    """Speaks text aloud via Termux:API (`termux-tts-speak`) without blocking."""
    clean = text.strip()
    if not clean or shutil.which("termux-tts-speak") is None:
        return False
    try:
        subprocess.Popen(
            ["termux-tts-speak", "-r", "1.05", clean[:350]],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except Exception:
        return False


def ask_local_ollama(
    prompt: str,
    context_memories: List[str],
    model: str = "qwen2.5:1.5b",
    url: str = "http://localhost:11434/api/generate",
) -> str:
    """Queries local Ollama with retrieved memories, falling back cleanly if offline."""
    clean_prompt = prompt.strip()
    if not clean_prompt:
        return "Auren online and standing by."

    mem_block = "; ".join(m for m in context_memories if m) or "None"
    full_prompt = (
        "You are Auren, a sovereign offline cyber-physical AI assistant. "
        f"Relevant memories: [{mem_block}]. "
        f"Reply concisely in 1-2 sentences to: {clean_prompt}"
    )
    body = json.dumps({"model": model, "prompt": full_prompt, "stream": False, "options": {"num_predict": 80}, "options": {"num_predict": 80}}).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=20.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            reply = str(data.get("response", "")).strip()
            if reply:
                return reply
    except Exception:
        pass

    return f"Acknowledged: '{clean_prompt}'. Cognitive utility verified; local Ollama standby."
