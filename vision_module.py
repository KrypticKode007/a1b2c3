import platform, sys, threading, time
from collections import deque
from dataclasses import dataclass, asdict
from typing import Any, Deque, Dict, Optional
try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

@dataclass
class VisionFrameTelemetry:
    timestamp: float; camera_active: bool; subject_detected: bool
    face_count: int; eyes_detected: int; motion_score: float
    ambient_luminance: float; fps: float; inference_ms: float
    bounding_box: Optional[tuple] = None

class ContinuousEyesightEngine:
    def __init__(self, camera_index: int = 0, target_fps: float = 10.0, buffer_size: int = 60):
        self.camera_index = camera_index
        self.frame_interval = 1.0 / max(target_fps, 1.0)
        self.running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self.telemetry_ring: Deque[VisionFrameTelemetry] = deque(maxlen=buffer_size)
        self.latest = VisionFrameTelemetry(time.time(), False, False, 0, 0, 0.0, 0.0, 0.0, 0.0)
        self.status_msg = "STANDBY"

    def start(self) -> str:
        if sys.platform != "darwin":
            self.status_msg = f"BLOCKED_NON_MACOS ({platform.system()})"
            return self.status_msg
        if not CV2_AVAILABLE:
            self.status_msg = "MISSING_OPENCV (run: pip3 install opencv-python)"
            return self.status_msg
        if self.running:
            return "ALREADY_RUNNING"
        self.running = True
        self._thread = threading.Thread(target=self._capture_loop, name="AurenEyesightDaemon", daemon=True)
        self._thread.start()
        self.status_msg = "ACTIVE_CONTINUOUS_SCAN"
        return self.status_msg

    def stop(self):
        self.running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        self.status_msg = "STOPPED"

    def _capture_loop(self):
        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            self.status_msg = "CAMERA_UNAVAILABLE"; self.running = False; return
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")
        prev_gray = None; last_tick = time.time()
        try:
            while self.running:
                t0 = time.perf_counter()
                ok, frame = cap.read()
                if not ok or frame is None:
                    time.sleep(0.1); continue
                small = cv2.resize(frame, (320, 240))
                gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
                luminance = round(float(gray.mean()), 2)
                motion = round(float(cv2.absdiff(prev_gray, gray).mean()), 3) if prev_gray is not None else 0.0
                prev_gray = gray
                faces = face_cascade.detectMultiScale(gray, 1.15, 5, minSize=(40, 40))
                eyes_total = 0; primary_box = None
                if len(faces) > 0:
                    x, y, w, h = (int(v) for v in faces[0].reshape(-1)[:4])
                    primary_box = (x, y, w, h)
                    eyes_total = len(eye_cascade.detectMultiScale(gray[y:y+h, x:x+w], 1.1, 4))
                now = time.time()
                fps = round(1.0 / max(now - last_tick, 1e-4), 1); last_tick = now
                inf_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                snap = VisionFrameTelemetry(now, True, len(faces) > 0, int(len(faces)), int(eyes_total), motion, luminance, fps, inf_ms, primary_box)
                with self._lock:
                    self.latest = snap; self.telemetry_ring.append(snap)
                elapsed = time.perf_counter() - t0
                if elapsed < self.frame_interval:
                    time.sleep(self.frame_interval - elapsed)
        finally:
            cap.release()

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            data = asdict(self.latest)
        data["daemon_status"] = self.status_msg
        data["buffer_frames"] = len(self.telemetry_ring)
        return data

    def open_preview_window(self) -> str:
        if sys.platform != "darwin" or not CV2_AVAILABLE:
            return "Live camera window requires macOS + opencv-python."
        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            return "Camera unavailable."
        fc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        try:
            while True:
                ok, frame = cap.read()
                if not ok: break
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = fc.detectMultiScale(gray, 1.15, 5, minSize=(60, 60))
                for (x, y, w, h) in faces:
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (65, 200, 255), 2)
                cv2.putText(frame, f"AUREN OPTICS | Faces:{len(faces)} | Luma:{gray.mean():.1f} | Press Q", (16, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (65, 200, 255), 2)
                cv2.imshow("Auren Continuous Eyesight HUD", frame)
                if (cv2.waitKey(15) & 0xFF) in (ord("q"), 27): break
        finally:
            cap.release(); cv2.destroyAllWindows()
        return "Eyesight HUD window closed."
