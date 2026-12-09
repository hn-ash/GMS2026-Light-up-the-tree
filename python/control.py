import threading
from gestures import GestureFilter

SEQUENCE_SECONDS = {1: 2.4, 2: 1.8, 3: 3.1, 4: 7.4}

class Control:
    def __init__(self, **filter_options):
        self.lock = threading.RLock()
        self.filter = GestureFilter(**filter_options)
        self.mode = 'idle'
        self.manual_pattern = 0
        self.manual_until = 0
        self.revision = 0
        self.sequence_pattern = 0
        self.sequence_until = 0
        self.armed = True

    def _finish_sequence(self, now):
        if self.sequence_pattern and now >= self.sequence_until:
            self.sequence_pattern = 0
            self.sequence_until = 0
            self.armed = False
            self.filter.reset()

    def manual(self, pattern, now):
        if type(pattern) is not int or not 0 <= pattern <= 4:
            raise ValueError('Pattern must be an integer from 0 to 4.')
        with self.lock:
            self.revision += 1
            self.mode = 'manual' if pattern else 'idle'
            self.manual_pattern, self.manual_until = pattern, now + 10
            self.sequence_pattern, self.sequence_until, self.armed = 0, 0, True
            self.filter.reset()

    def live(self, enabled):
        with self.lock:
            self.revision += 1
            self.mode = 'live' if enabled else 'idle'
            self.sequence_pattern, self.sequence_until, self.armed = 0, 0, True
            self.filter.reset()

    def observe(self, scores, captured_at, revision=None):
        with self.lock:
            if self.mode == 'live' and (revision is None or revision == self.revision):
                self._finish_sequence(captured_at)
                if self.sequence_pattern:
                    return
                if not self.armed:
                    if self.filter.is_confident(scores, 'background'):
                        self.armed = True
                    return
                self.filter.observe(scores, captured_at)
                pattern = self.filter.current(captured_at)
                if pattern:
                    self.sequence_pattern = pattern
                    self.sequence_until = captured_at + SEQUENCE_SECONDS[pattern]
                    self.filter.reset()

    def pattern(self, now):
        with self.lock:
            self._finish_sequence(now)
            if self.mode == 'manual':
                if now < self.manual_until:
                    return self.manual_pattern
                self.mode = 'idle'
            return self.sequence_pattern if self.mode == 'live' else 0

    def state(self, now):
        with self.lock:
            pattern = self.pattern(now)
            sequence_active = self.mode == 'live' and self.sequence_pattern != 0
            return {'mode': self.mode, 'pattern': pattern, 'revision': self.revision,
                    'sequence_active': sequence_active,
                    'awaiting_neutral': self.mode == 'live' and not self.armed and not sequence_active,
                    'sequence_remaining': max(0, int(self.sequence_until - now + .999)) if sequence_active else 0}
