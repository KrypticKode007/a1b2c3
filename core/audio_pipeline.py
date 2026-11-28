import asyncio
import json
import re

try:
    import aiohttp
except ImportError:
    aiohttp = None

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3.2"

class StreamingVoicePipeline:
    def __init__(self):
        self.tts_queue = asyncio.Queue()
        self.is_speaking = False
        self.current_audio_proc = None

    async def stream_llm_to_tts(self, prompt: str):
        """Streams tokens from Ollama and pushes complete sentences to TTS."""
        if aiohttp is None:
            raise RuntimeError("aiohttp is required for streaming Ollama requests")
        buffer = ""
        sentence_end = re.compile(r'(?<=[.!?])\s+')

        async with aiohttp.ClientSession() as session:
            payload = {"model": MODEL_NAME, "prompt": prompt, "stream": True}
            async with session.post(OLLAMA_URL, json=payload) as resp:
                async for line in resp.content:
                    if not line:
                        continue
                    data = json.loads(line.decode("utf-8"))
                    token = data.get("response", "")
                    buffer += token

                    parts = sentence_end.split(buffer)
                    if len(parts) > 1:
                        for sentence in parts[:-1]:
                            if sentence.strip():
                                await self.tts_queue.put(sentence.strip())
                        buffer = parts[-1]

                if buffer.strip():
                    await self.tts_queue.put(buffer.strip())

    async def tts_worker(self):
        """Plays sentences sequentially using macOS native 'say'."""
        while True:
            sentence = await self.tts_queue.get()
            self.is_speaking = True
            self.current_audio_proc = await asyncio.create_subprocess_exec(
                "say", "-v", "Daniel", sentence
            )
            await self.current_audio_proc.wait()
            self.is_speaking = False
            self.tts_queue.task_done()

    async def interrupt_barge_in(self):
        """Stops current audio and clears queue immediately when user speaks."""
        if self.is_speaking and self.current_audio_proc:
            self.current_audio_proc.terminate()
        while not self.tts_queue.empty():
            self.tts_queue.get_nowait()
            self.tts_queue.task_done()
        self.is_speaking = False
