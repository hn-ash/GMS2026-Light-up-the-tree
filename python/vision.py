"""Camera discovery and a single unmirrored square crop for inference."""
import glob
import os
import struct
import threading
import time
import numpy as np

BROWSER_SOURCE = 'browser'
MAX_PUSHED_JPEG = 2_000_000
V4L2_IOCTL_QUERYCAP = 0x80685600
V4L2_CAP_DEVICE_CAPS = 0x80000000
V4L2_CAP_VIDEO_CAPTURE = 0x00000001
V4L2_CAP_VIDEO_CAPTURE_MPLANE = 0x00001000


def has_v4l2_capture_capability(capabilities, device_caps):
    effective_caps = device_caps if capabilities & V4L2_CAP_DEVICE_CAPS else capabilities
    capture_caps = V4L2_CAP_VIDEO_CAPTURE | V4L2_CAP_VIDEO_CAPTURE_MPLANE
    return bool(effective_caps & capture_caps)


def is_v4l2_capture_device(path):
    try:
        import fcntl
    except ImportError:
        # Non-Linux development hosts cannot query V4L2; the frame probe remains authoritative.
        return True

    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        return False
    try:
        capability_info = bytearray(104)  # struct v4l2_capability
        fcntl.ioctl(descriptor, V4L2_IOCTL_QUERYCAP, capability_info, True)
        capabilities, = struct.unpack_from('=I', capability_info, 84)
        device_caps, = struct.unpack_from('=I', capability_info, 88)
        return has_v4l2_capture_capability(capabilities, device_caps)
    except OSError:
        return False
    finally:
        os.close(descriptor)


def camera_candidates():
    """Return stable V4L2 camera links first, then numbered video nodes."""
    by_id = sorted(glob.glob('/dev/v4l/by-id/*-video-index*'))

    def video_order(path):
        suffix = os.path.basename(path).removeprefix('video')
        return (0, int(suffix)) if suffix.isdigit() else (1, suffix)

    video_nodes = sorted(glob.glob('/dev/video[0-9]*'), key=video_order)
    candidates = []
    seen = set()
    for path in by_id + video_nodes:
        target = os.path.realpath(path)
        if target not in seen:
            seen.add(target)
            if is_v4l2_capture_device(path):
                candidates.append(path)
    return candidates


def probe_camera_candidates(candidates, capture_factory):
    """Return the first capture device that opens and delivers a valid frame.

    The returned capture remains open for the caller. Every rejected capture is
    released, including nodes that open but cannot provide an image.
    """
    for source in candidates:
        capture = None
        usable = False
        try:
            capture = capture_factory(source)
            if capture is None or not capture.isOpened():
                continue
            ok, frame = capture.read()
            if not ok:
                continue
            square_bgr(frame)
            usable = True
            return source, capture, frame
        except Exception:
            # Codec and metadata nodes can exist under /dev/video* but do not
            # provide frames. Continue until a real webcam is found.
            continue
        finally:
            if capture is not None and not usable:
                try:
                    capture.release()
                except Exception:
                    pass
    return None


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
        self.auto_detect = not source
        self.source = source or ''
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

    def _make_capture(self, cv2, source):
        capture = cv2.VideoCapture(source, cv2.CAP_V4L2)
        if capture.isOpened():
            capture.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            capture.set(cv2.CAP_PROP_FPS, 15)
            capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return capture

    def _publish_frame(self, frame):
        crop = square_bgr(frame)
        with self.lock:
            self.frame, self.timestamp = crop, time.monotonic()
            self.sequence += 1
            self.error = None

    def _capture(self):
        import cv2
        while not self.stop_event.is_set():
            capture = None
            try:
                if self.auto_detect and not self.source:
                    selected = probe_camera_candidates(
                        camera_candidates(),
                        lambda source: self._make_capture(cv2, source),
                    )
                    if selected is None:
                        raise RuntimeError(
                            'No usable webcam found. Connect a webcam that provides a V4L2 capture device.'
                        )
                    source, capture, first_frame = selected
                    with self.lock:
                        self.source = source
                    self._publish_frame(first_frame)
                else:
                    capture = self._make_capture(cv2, self.source)
                    if not capture.isOpened():
                        raise RuntimeError(f'Cannot open camera {self.source}.')

                while not self.stop_event.is_set():
                    ok, frame = capture.read()
                    if not ok:
                        raise RuntimeError('Camera stopped delivering frames.')
                    self._publish_frame(frame)
            except Exception as exc:
                with self.lock:
                    self.frame, self.error = None, str(exc)
                    if self.auto_detect:
                        self.source = ''
            finally:
                if capture is not None:
                    capture.release()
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
