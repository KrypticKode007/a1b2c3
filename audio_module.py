import re, shutil, subprocess, sys
from typing import Optional

try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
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
        if sys.platform != "darwin":
            return "ERROR: Microphone listening requires macOS."
        if not SR_AVAILABLE:
            return "ERROR: Install SpeechRecognition & pyaudio on macOS."
        rec = sr.Recognizer()
        with sr.Microphone() as src:
            rec.adjust_for_ambient_noise(src, duration=0.4)
            audio = rec.listen(src, timeout=timeout, phrase_time_limit=15)
        try:
            return rec.recognize_whisper(audio, model="base")
        except Exception:
            return rec.recognize_google(audio)

    def start_wake_word(self, on_trigger, wake_phrase: str = "hey auren") -> str:
        if sys.platform != "darwin":
            return "Wake-word daemon runs on macOS."
        if not SR_AVAILABLE:
            return "Install SpeechRecognition and pyaudio on macOS."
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
                    heard = rec.recognize_google(audio).lower()
                    if wake_phrase in heard:
                        cmd = heard.split(wake_phrase, 1).pop().strip()
                        on_trigger(cmd)
                except Exception:
                    pass
        threading.Thread(target=_loop, name="AurenWakeWordDaemon", daemon=True).start()
        return f"Listening for wake phrase: {wake_phrase}"

    def stop_wake_word(self):
        self._wake_running = False
