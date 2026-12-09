"""A single unmirrored square crop for capture, preview and inference."""
import threading
import time
import numpy as np

BROWSER_SOURCE = 'browser'
MAX_PUSHED_JPEG = 2_000_000

def square_bgr(frame):
    if frame is None or frame.ndim != 3 or frame.shape[2] != 3 or min(frame.shape[:2]) == 0:
        raise ValueError('Camera did not provide a color image.')
    height, width = frame.shape[:2]
    size = min(height, width)
    top, left = (height-size)//2, (width-size)//2
    return frame[top:top+size, left:left+size].copy()

def model_input_rgb(square):
    return np.ascontiguousarray(square[:, :, ::-1])

class Camera:
    def __init__(self, source):
        self.source = source
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.frame, self.timestamp, self.sequence = None, 0, 0
        self.error = 'Camera has not started.'
        self.thread = None

    @property
    def from_browser(self):
        return self.source == BROWSER_SOURCE

    def start(self):
        if self.from_browser:
            self.error = 'Open this page on the laptop with the webcam and press "Use this laptop\'s camera".'
            return # Frames arrive through push() from the dashboard page.
        self.thread = threading.Thread(target=self._capture, daemon=True, name='tree-camera')
        self.thread.start()

    def push(self, jpeg):
        """Accept one JPEG frame sent by the dashboard page (browser camera mode)."""
        if not self.from_browser:
            raise RuntimeError('This app is configured for a camera attached to UNO Q.')
        if not jpeg or len(jpeg) > MAX_PUSHED_JPEG:
            raise ValueError('Camera image is empty or too large.')
        import cv2
        frame = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
        crop = square_bgr(frame)
        with self.lock:
            self.frame, self.timestamp = crop, time.monotonic()
            self.sequence += 1
            self.error = None

    def _capture(self):
        import cv2
        while not self.stop_event.is_set():
            cap = None
            try:
                # Use the explicit, discovered capture device; do not select video0 by guess.
                if not self.source:
                    raise RuntimeError('Set camera_device in settings.json after running discovery.')
                cap = cv2.VideoCapture(self.source, cv2.CAP_V4L2)
                if not cap.isOpened():
                    raise RuntimeError(f'Cannot open camera {self.source}.')
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                cap.set(cv2.CAP_PROP_FPS, 15)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                while not self.stop_event.is_set():
                    ok, frame = cap.read()
                    if not ok:
                        raise RuntimeError('Camera stopped delivering frames.')
                    crop = square_bgr(frame)
                    with self.lock:
                        self.frame, self.timestamp = crop, time.monotonic()
                        self.sequence += 1
                        self.error = None
            except Exception as exc:
                with self.lock:
                    self.frame, self.error = None, str(exc)
            finally:
                if cap is not None:
                    cap.release()
            self.stop_event.wait(2)

    def latest(self):
        with self.lock:
            if self.frame is None or time.monotonic()-self.timestamp > 1:
                raise RuntimeError(self.error or 'Camera frame is stale.')
            return self.frame.copy(), self.timestamp, self.sequence

    def status(self):
        with self.lock:
            age = time.monotonic()-self.timestamp if self.timestamp else None
            ready = self.frame is not None and age is not None and age <= 1
            return {'ready': ready, 'device': self.source, 'frame_age_ms':
                    round(age*1000) if age is not None else None,
                    'error': self.error if not ready else None}

    def stop(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=2)
