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
