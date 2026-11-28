import re, shutil, subprocess, sys
from typing import Optional

try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    SR_AVAILABLE = False


class MacOSMaleVoiceSynthesizer:
    PREFERRED_MALE_VOICES = ("Alex", "Evan", "Tom", "Nathan", "Daniel")

    def __init__(self, enabled: bool = True):
        self.say_bin = shutil.which("say")
        self.enabled = enabled and (sys.platform == "darwin") and bool(self.say_bin)
        self.voice_name = self._select_natural_male_voice()

    def _select_natural_male_voice(self) -> str:
        if not self.enabled or not self.say_bin:
            return "Alex"
        try:
            out = subprocess.check_output([self.say_bin, "-v", "?"], text=True, timeout=2.0)
            installed = {line.split()[0] for line in out.splitlines() if line.strip()}
            for candidate in self.PREFERRED_MALE_VOICES:
                if candidate in installed:
                    return candidate
        except Exception:
            pass
        return "Alex"

    def speak(self, text: str, rate: int = 178, blocking: bool = False):
        if not self.enabled or not self.say_bin:
            return
        clean = re.sub(r"\([^\)]+\)", "", text).strip()
        if not clean:
            return
        cmd = [self.say_bin, "-v", self.voice_name, "-r", str(rate), clean]
        try:
            if blocking:
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass


class ContinuousAudioListener:
    def __init__(self):
        self.available = (sys.platform == "darwin") and SR_AVAILABLE
        self.recognizer = sr.Recognizer() if self.available else None
        if self.recognizer:
            self.recognizer.dynamic_energy_threshold = True
            self.recognizer.pause_threshold = 0.8

    def listen_once(self, timeout: float = 6.0, phrase_limit: float = 15.0) -> Optional[str]:
        if not self.available or not self.recognizer:
            return None
        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.4)
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
            return self.recognizer.recognize_google(audio).strip()
        except Exception:
            return None
