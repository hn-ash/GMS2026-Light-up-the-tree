import collections
import io
import threading
import time
import uuid
import zipfile
from pathlib import Path
import cv2
from control import Control
from dataset import Dataset
from inference import ModelProcess
from vision import Camera

class Runtime:
    def __init__(self, root, settings, bridge_call):
        self.root = Path(root)
        # A recognised gesture keeps its effect for effect_seconds unless another gesture replaces it.
        self.control = Control(confidence=settings.get('min_confidence', .6),
                               margin=settings.get('margin', .15),
                               frames=settings.get('min_frames', 1),
                               hold=settings.get('hold_seconds', .35),
                               idle=settings.get('effect_seconds', 10))
        self.camera = Camera(settings['camera_device'])
        self.dataset = Dataset(self.root / 'data' / 'dataset')
        model_file = settings.get('model_file')
        model_path = self.root / model_file if model_file else None
        self.model = ModelProcess(model_path, settings.get('model_source', 'eim'),
                                  settings.get('model_project_id'))
        self.bridge_call = bridge_call
        self.stop_event = threading.Event()
        self.lock = threading.RLock()
        self.threads = []
        self.model_info = None
        self.model_error = 'Model has not started.'
        self.bridge_error = 'Hardware has not been checked.'
        self.bridge_seen = False
        self.prediction = None
        self.log = collections.deque(maxlen=200)  # temporary debug log
        self.log_id = 0
        self.session = uuid.uuid4().hex[:8]  # changes on every app start so pages reset their log
        self.last_capture_seq = -1
        self.last_capture_time = 0

    def start(self):
        self.camera.start()
        for name, target in [('inference', self._inference), ('lights', self._lights)]:
            thread = threading.Thread(target=target, daemon=True, name='tree-'+name)
            self.threads.append(thread)
            thread.start()

    def _lights(self):
        while not self.stop_event.is_set():
            try:
                ack = self.bridge_call('tree_set_pattern', self.control.pattern(time.monotonic()), timeout=.8)
                if ack != 1:
                    raise RuntimeError('MCU responds, but Modulino Pixels was not detected. Check the Qwiic connection.'
                                       if ack == -2 else f'Unexpected MCU response: {ack}')
                with self.lock:
                    self.bridge_seen, self.bridge_error = True, None
            except Exception as exc:
                with self.lock:
                    self.bridge_error = str(exc)
            self.stop_event.wait(.4)
        try:
            self.bridge_call('tree_set_pattern', 0, timeout=.8)
        except Exception:
            pass # The MCU watchdog also returns to idle after three seconds.

    def _inference(self):
        try:
            info = self.model.start()
            with self.lock:
                self.model_info, self.model_error = info, None
            last_seq = -1
            while not self.stop_event.wait(.08):
                control_state = self.control.state(time.monotonic())
                live = control_state['mode'] == 'live'
                if not live or control_state['sequence_active']:
                    continue
                try:
                    frame, captured_at, seq = self.camera.latest()
                except RuntimeError as exc:
                    self._note(f'No fresh camera frame: {exc}')
                    continue # Gesture expiry and MCU watchdog run independently.
                if seq == last_seq:
                    continue
                last_seq = seq
                started = time.monotonic()
                result = self.model.classify(frame)
                now = time.monotonic()
                if now-captured_at <= 1:
                    self.control.observe(result['scores'], now, control_state['revision'])
                latency = round((now-started)*1000)
                self._note(None, scores=result['scores'], raw=result.get('raw', []), latency=latency,
                           live=live, size=list(frame.shape[:2]))
                with self.lock:
                    self.prediction = {'scores': result['scores'], 'latency_ms': latency,
                                       'captured_at': captured_at}
        except Exception as exc:
            with self.lock:
                self.model_error = str(exc)
                self.model_info = None
            self.control.live(False)
        finally:
            self.model.stop()

    def _note(self, message, **reading):
        """Temporary debug log of what the model reads. Repeated identical messages are collapsed."""
        with self.lock:
            if message is not None and self.log and self.log[-1].get('message') == message:
                return
            self.log_id += 1
            entry = {'id': self.log_id, 'ts': time.time(), 'message': message}
            entry.update(reading)
            self.log.append(entry)

    def debug_log(self):
        with self.lock:
            return {'session': self.session, 'entries': list(self.log)[-60:]}

    def set_manual(self, pattern):
        self.control.manual(pattern, time.monotonic())
        return self.control.state(time.monotonic())

    def set_live(self, enabled):
        if enabled:
            with self.lock:
                if self.model_info is None:
                    raise RuntimeError(self.model_error)
                if self.bridge_error:
                    raise RuntimeError(self.bridge_error)
            self.camera.latest()
        self.control.live(enabled)
        return self.control.state(time.monotonic())

    def jpeg(self):
        frame, _, _ = self.camera.latest()
        ok, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if not ok:
            raise RuntimeError('Could not encode camera image.')
        return jpeg.tobytes()

    def capture(self, label, split, session):
        with self.lock:
            frame, _, seq = self.camera.latest()
            now = time.monotonic()
            if seq == self.last_capture_seq or now-self.last_capture_time < .4:
                raise RuntimeError('Wait for a fresh camera frame before capturing again.')
            ok, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
            if not ok:
                raise RuntimeError('Could not encode training image.')
            path = self.dataset.save(jpeg.tobytes(), label, split, session)
            self.last_capture_seq, self.last_capture_time = seq, now
            return {'saved': str(path.relative_to(self.dataset.root)), 'counts': self.dataset.counts()}

    def dataset_zip(self):
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w', zipfile.ZIP_STORED) as z:
            for path, label, split, session in self.dataset.images():
                z.write(path, f'{split}/{label}/{session}/{path.name}')
        return output.getvalue()

    def status(self):
        now = time.monotonic()
        with self.lock:
            prediction = dict(self.prediction) if self.prediction else None
            if prediction:
                prediction['age_ms'] = round((now-prediction.pop('captured_at'))*1000)
            return {'control': self.control.state(now), 'camera': self.camera.status(),
                    'model': {'ready': self.model_info is not None, 'error': self.model_error,
                              'project': self.model_info.get('project') if self.model_info else None},
                    'hardware': {'ready': self.bridge_error is None, 'error': self.bridge_error},
                    'prediction': prediction, 'counts': self.dataset.counts()}

    def stop(self):
        self.control.live(False)
        self.stop_event.set()
        self.camera.stop()
        for thread in self.threads:
            thread.join(timeout=2)
        self.model.stop() # Also terminate a worker that is still initializing.
