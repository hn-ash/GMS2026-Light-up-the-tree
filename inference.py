"""Supervised Edge Impulse SDK worker; a hung model cannot freeze light control."""
import multiprocessing as mp
import math
import os
import queue
import signal
import threading
from pathlib import Path
from gestures import validate_labels
from vision import model_input_rgb

# Models trained with effect names (e.g. the FOMO "Light Up The Tree" project) map onto gestures.
LABEL_ALIASES = {'christmas classic': 'open_palm', 'let it snow': 'peace', 'holiday party': 'thumbs_up',
                 'oh oh ohhh!!': 'fist', 'unknown': 'background'}
DETECTION_TYPES = ('constrained_object_detection', 'object_detection', 'object-detection')

def canonical_label(label):
    return LABEL_ALIASES.get(str(label).strip().lower(), label)

def is_detection(model_type):
    return str(model_type or '').lower() in DETECTION_TYPES

def scores_from_app_brick_detections(items, labels):
    boxes = []
    for item in items or []:
        try:
            value = float(item.get('confidence', 0)) / 100.0
        except (TypeError, ValueError):
            continue
        boxes.append({'label': item.get('class_name'), 'value': value})
    return scores_from_detections(boxes, labels), boxes

def scores_from_detections(boxes, labels):
    """Turn object-detection boxes into per-gesture scores: best box per label, background gets the rest."""
    scores = {canonical_label(label): 0.0 for label in labels}
    for box in boxes or []:
        label = canonical_label(box.get('label'))
        if label in scores:
            scores[label] = max(scores[label], float(box.get('value', 0)))
    best = max((v for k, v in scores.items() if k != 'background'), default=0.0)
    scores['background'] = min(1.0, max(scores['background'], 1.0-best))
    return scores

def validate_classification(scores):
    if not isinstance(scores, dict):
        raise ValueError('EIM must return image classification scores.')
    scores = {canonical_label(label): value for label, value in scores.items()}
    validate_labels(list(scores))
    try:
        clean = {label: float(value) for label, value in scores.items()}
    except (ValueError, TypeError) as exc:
        raise ValueError('Model returned nonnumeric probabilities.') from exc
    if any(not math.isfinite(value) or not 0 <= value <= 1 for value in clean.values()):
        raise ValueError('Model returned invalid probabilities.')
    return clean

def validate_model_info(info):
    params = info['model_parameters']
    validate_labels([canonical_label(label) for label in params['labels']])
    if params.get('image_channel_count') != 3:
        raise ValueError('Train an RGB image model in Edge Impulse.')
    if params.get('image_input_width', 0) <= 0 or params.get('image_input_height', 0) <= 0:
        raise ValueError('Model has no image input.')
    return params

def _serve(path, requests, responses):
    # The EIM subprocess belongs only to this dedicated process group.
    if os.name == 'posix':
        os.setsid()
    runner = None
    try:
        from edge_impulse_linux.image import ImageImpulseRunner
        runner = ImageImpulseRunner(path)
        info = runner.init()
        params = validate_model_info(info)
        detection = is_detection(params.get('model_type'))
        responses.put(('ready', info))
        while True:
            frame = requests.get()
            if frame is None:
                break
            features, _ = runner.get_features_from_image_auto_studio_settings(model_input_rgb(frame))
            result = runner.classify(features)
            output = result.get('result', {})
            if detection:
                boxes = output.get('bounding_boxes') or []
                scores = validate_classification(scores_from_detections(boxes, params['labels']))
                raw = [{'label': b.get('label'), 'gesture': canonical_label(b.get('label')),
                        'value': round(float(b.get('value', 0)), 4), 'x': b.get('x'), 'y': b.get('y'),
                        'w': b.get('width'), 'h': b.get('height')} for b in boxes]
            else:
                scores = validate_classification(output.get('classification'))
                raw = []
            responses.put(('scores', {'scores': scores, 'raw': raw, 'timing': result.get('timing', {})}))
    except Exception as exc:
        responses.put(('error', str(exc)))
    finally:
        if runner:
            try:
                runner.stop()
            except Exception:
                pass

def _serve_app_brick_object_detection(project_id, requests, responses):
    """Use the Object Detection model selected by this Arduino App Lab app."""
    if os.name == 'posix':
        os.setsid()
    try:
        from arduino.app_bricks.object_detection import ObjectDetection
        from PIL import Image
        detector = ObjectDetection(confidence=.001)
        info = detector.get_model_info()
        labels = list(info.labels)
        validate_labels([canonical_label(label) for label in labels])
        metadata = {'source': 'App Lab Object Detection',
                    'project': {'name': getattr(info, 'name', 'Light Up The Tree'),
                                'id': getattr(info, 'project_id', None) or project_id},
                    'model_parameters': {'labels': labels}}
        responses.put(('ready', metadata))
        while True:
            frame = requests.get()
            if frame is None:
                break
            image = Image.fromarray(model_input_rgb(frame))
            result = detector.detect(image, confidence=.001) or {}
            scores, boxes = scores_from_app_brick_detections(result.get('detection', []), labels)
            scores = validate_classification(scores)
            raw = [{'label': box['label'], 'gesture': canonical_label(box['label']),
                    'value': round(box['value'], 4)} for box in boxes]
            responses.put(('scores', {'scores': scores, 'raw': raw, 'timing': {}}))
    except Exception as exc:
        responses.put(('error', str(exc)))

class ModelProcess:
    def __init__(self, path, source='eim', project_id=None):
        self.path = Path(path).resolve() if path else None
        self.source = source
        self.project_id = project_id
        self.proc = None
        self.requests = self.responses = None
        self.stop_lock = threading.Lock()

    def start(self):
        if self.source == 'app_brick_object_detection':
            ctx = mp.get_context('spawn')
            self.requests, self.responses = ctx.Queue(maxsize=1), ctx.Queue(maxsize=2)
            self.proc = ctx.Process(target=_serve_app_brick_object_detection,
                                    args=(self.project_id, self.requests, self.responses), daemon=True)
            self.proc.start()
            return self._receive('ready', 35)
        if not self.path or not self.path.is_file():
            raise RuntimeError('No trained model yet. Place gestures.eim in data/model, then restart the app.')
        with self.path.open('rb') as f:
            header = f.read(20)
        if len(header) < 20 or header[:6] != b'\x7fELF\x02\x01' or int.from_bytes(header[18:20], 'little') != 183:
            raise ValueError('Expected the Edge Impulse Linux AARCH64 .eim executable, not an archive.')
        if not os.access(self.path, os.X_OK):
            raise RuntimeError('Model is not executable. Run chmod +x on gestures.eim on UNO Q.')
        ctx = mp.get_context('spawn')
        self.requests, self.responses = ctx.Queue(maxsize=1), ctx.Queue(maxsize=2)
        self.proc = ctx.Process(target=_serve, args=(str(self.path), self.requests, self.responses), daemon=True)
        self.proc.start()
        info = self._receive('ready', 20)
        if self.project_id and isinstance(info, dict):
            info.setdefault('project', {'name': 'Light Up The Tree', 'id': self.project_id})
        return info

    def _receive(self, expected, timeout):
        try:
            kind, value = self.responses.get(timeout=timeout)
        except queue.Empty:
            self.stop()
            raise RuntimeError('Edge Impulse model timed out; check the deployment target and restart.') from None
        if kind != expected:
            self.stop()
            raise RuntimeError(str(value))
        return value

    def classify(self, frame):
        if self.proc is None or not self.proc.is_alive():
            raise RuntimeError('Model process is not running.')
        try:
            self.requests.put(frame, timeout=1)
        except queue.Full:
            self.stop()
            raise RuntimeError('Model input queue is stalled.') from None
        return self._receive('scores', 4)

    def stop(self):
        with self.stop_lock:
            self._stop()

    def _stop(self):
        if self.proc is not None:
            if self.proc.is_alive():
                try:
                    self.requests.put_nowait(None)
                except queue.Full:
                    pass
                self.proc.join(timeout=.5)
            # Kill any EIM child left behind, even if the SDK worker already exited.
            if os.name == 'posix' and self.proc.pid:
                try:
                    os.killpg(self.proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            if self.proc.is_alive():
                self.proc.kill()
            self.proc.join(timeout=1)
            self.proc.close()
            self.proc = None
        for channel in (self.requests, self.responses):
            if channel:
                channel.cancel_join_thread()
                channel.close()
        self.requests = self.responses = None
