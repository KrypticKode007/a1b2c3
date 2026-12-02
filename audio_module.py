import re, shutil, subprocess, sys
from typing import Optional

try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    sr = None
    SR_AVAILABLE = False

class AudioSensoryEngine:
    def __init__(self, voice_enabled: bool = True):
        self.say_bin = shutil.which("say")
        self.enabled = voice_enabled and (sys.platform == "darwin") and bool(self.say_bin)
        self.male_voice = self._pick_male_voice()

    def _pick_male_voice(self) -> str:
        if not self.enabled or not self.say_bin:
            return "Alex"
        try:
            out = subprocess.check_output([self.say_bin, "-v", "?"], text=True)
            for candidate in ("Alex", "Daniel", "Aaron", "Evan", "Tom"):
                if candidate in out:
                    return candidate
        except Exception:
            pass
        return "Alex"

    def speak(self, text: str, rate: int = 178):
        if not self.enabled or not self.say_bin:
            return
        clean = re.sub(r"\([^\)]+\)", "", text).strip()
        subprocess.Popen(
            [self.say_bin, "-v", self.male_voice, "-r", str(rate), clean],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

    def listen_once(self, timeout: int = 6) -> Optional[str]:
        if not SR_AVAILABLE:
            return "ERROR: Install SpeechRecognition and PyAudio to enable microphone input."
        rec = sr.Recognizer()
        with sr.Microphone() as src:
            rec.adjust_for_ambient_noise(src, duration=0.4)
            audio = rec.listen(src, timeout=timeout, phrase_time_limit=15)
        return rec.recognize_whisper(audio, model="base")

    def start_wake_word(self, on_trigger, wake_phrase: str = "hey auren") -> str:
        if not SR_AVAILABLE:
            return "Install SpeechRecognition and PyAudio to enable microphone input."
        if getattr(self, "_wake_running", False):
            return "Wake-word daemon already active."
        import threading
        self._wake_running = True
        def _loop():
            rec = sr.Recognizer()
            while getattr(self, "_wake_running", False):
                try:
                    with sr.Microphone() as src:
                        audio = rec.listen(src, timeout=3, phrase_time_limit=6)
                    heard = rec.recognize_whisper(audio, model="base").lower()
                    if wake_phrase in heard:
                        cmd = heard.split(wake_phrase, 1).pop().strip()
                        on_trigger(cmd)
                except Exception:
                    pass
        threading.Thread(target=_loop, name="AurenWakeWordDaemon", daemon=True).start()
        return f"Listening for wake phrase: {wake_phrase}"

    def stop_wake_word(self):
        self._wake_running = False


class StreamingBargeInController:
    """Bridges AudioSensoryEngine mic detection with StreamingVoicePipeline barge-in."""
    def __init__(self, sensory_engine, voice_pipeline):
        self.sensory = sensory_engine
        self.voice = voice_pipeline

    async def speak_with_barge_in(self, prompt: str):
        import asyncio
        worker = asyncio.create_task(self.voice.tts_worker())
        stream_task = asyncio.create_task(self.voice.stream_llm_to_tts(prompt))
        try:
            while not stream_task.done() or not self.voice.tts_queue.empty() or self.voice.is_speaking:
                # Poll microphone energy/speech flag if available on sensory engine
                if getattr(self.sensory, "speech_detected", False) and self.voice.is_speaking:
                    await self.voice.interrupt_barge_in()
                    break
                await asyncio.sleep(0.08)
        finally:
            if not stream_task.done():
                stream_task.cancel()
            worker.cancel()


class SileroVADMonitor:
    """Real-time Voice Activity Detector using Silero VAD (or RMS energy fallback)."""
    def __init__(self, sensory_engine, threshold: float = 0.5, sample_rate: int = 16000):
        self.sensory = sensory_engine
        self.threshold = threshold
        self.sample_rate = sample_rate
        self.running = False
        self._thread = None
        self.model = None
        self.backend = "rms_energy_fallback"

        try:
            import torch
            self.torch = torch
            self.model, _ = torch.hub.load(
                repo_or_dir="snakers4/silero-vad",
                model="silero_vad",
                force_reload=False,
                trust_repo=True
            )
            self.backend = "silero_vad"
        except Exception:
            self.torch = None

    def score_chunk(self, pcm_float32) -> float:
        """Returns speech probability (0.0 to 1.0) for a 512-sample audio frame."""
        import numpy as np
        arr = np.asarray(pcm_float32, dtype=np.float32).flatten()
        if self.model is not None and self.torch is not None:
            tensor = self.torch.from_numpy(arr)
            with self.torch.no_grad():
                return float(self.model(tensor, self.sample_rate).item())
        rms = float(np.sqrt(np.mean(np.square(arr)) + 1e-12))
        return min(1.0, rms * 10.0)

    def start_background_mic(self):
        """Continuously monitors macOS mic frames and flips sensory.speech_detected."""
        import threading
        try:
            import sounddevice as sd
        except ImportError:
            return "sounddevice not installed; VAD passive."

        if self.running:
            return f"VAD already running ({self.backend})"
        self.running = True

        def _mic_loop():
            def _callback(indata, frames, time_info, status):
                prob = self.score_chunk(indata[:, 0])
                self.sensory.speech_detected = prob >= self.threshold

            with sd.InputStream(samplerate=self.sample_rate, channels=1, blocksize=512, callback=_callback):
                while self.running:
                    sd.sleep(50)

        self._thread = threading.Thread(target=_mic_loop, daemon=True)
        self._thread.start()
        return f"VAD started ({self.backend})"

    def stop(self):
        self.running = False
        self.sensory.speech_detected = False


class HandsFreeConversationLoop:
    """Continuous hands-free loop: VAD speech -> transcribe -> respond -> streaming TTS with barge-in."""
    def __init__(self, sensory_engine, vad_monitor, barge_in_controller, respond_fn):
        self.sensory = sensory_engine
        self.vad = vad_monitor
        self.barge_in = barge_in_controller
        self.respond_fn = respond_fn
        self.running = False
        self._thread = None
        self.turns_completed = 0

    def process_utterance(self, transcript: str) -> str:
        """Processes a single transcribed utterance and returns the generated reply."""
        text = (transcript or "").strip()
        if not text or text.startswith("ERROR:"):
            return ""
        reply = self.respond_fn(text)
        self.turns_completed += 1
        return reply

    def start(self):
        import asyncio
        import threading
        import time

        if self.running:
            return "Hands-free loop already active."
        if not SR_AVAILABLE:
            return "ERROR: Install SpeechRecognition and PyAudio to enable microphone input."
        vad_status = self.vad.start_background_mic()
        if vad_status.startswith("sounddevice not installed"):
            return vad_status
        self.running = True

        def _loop():
            while self.running:
                if getattr(self.sensory, "speech_detected", False):
                    heard = self.sensory.listen_once()
                    reply = self.process_utterance(heard)
                    if reply:
                        try:
                            asyncio.run(self.barge_in.speak_with_barge_in(reply))
                        except Exception:
                            pass
                time.sleep(0.1)

        self._thread = threading.Thread(target=_loop, daemon=True)
        self._thread.start()
        return "Hands-free VAD -> Transcribe -> Streaming TTS loop started."

    def stop(self):
        self.running = False
        self.vad.stop()
        return "Hands-free conversation loop stopped."
