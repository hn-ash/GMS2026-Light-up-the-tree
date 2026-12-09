"""Pure gesture arbitration. Pattern zero is the safe idle state."""
import math

PATTERNS = {'background': 0, 'open_palm': 1, 'peace': 2, 'thumbs_up': 3, 'fist': 4}

def validate_labels(labels):
    if len(labels) != len(PATTERNS) or set(labels) != set(PATTERNS):
        raise ValueError('Model must classify exactly: ' + ', '.join(PATTERNS))

class GestureFilter:
    def __init__(self, confidence=.60, margin=.15, hold=.35, frames=1, idle=2.0, gap=1.0):
        self.confidence, self.margin = confidence, margin
        self.hold, self.frames, self.idle, self.gap = hold, frames, idle, gap
        self.reset()

    def reset(self):
        self.pattern = 0
        self.candidate = None
        self.count = 0
        self.since = None
        self.last_observation = None
        self.last_good = None

    def current(self, now):
        if self.last_good is None or now - self.last_good >= self.idle:
            self.pattern = 0
        return self.pattern

    def is_confident(self, scores, expected):
        try:
            validate_labels(list(scores))
            values = [(k, float(v)) for k, v in scores.items()]
            if any(not math.isfinite(v) or not 0 <= v <= 1 for _, v in values):
                return False
            values.sort(key=lambda item: item[1], reverse=True)
            return (values[0][0] == expected and values[0][1] >= self.confidence and
                    values[0][1] - values[1][1] >= self.margin)
        except (TypeError, ValueError, AttributeError):
            return False

    def observe(self, scores, now):
        discontinuous = (self.last_observation is not None and
                         (now < self.last_observation or now-self.last_observation > self.gap))
        self.last_observation = now
        if discontinuous:
            self.candidate, self.count = None, 0
        try:
            validate_labels(list(scores))
            values = [(k, float(v)) for k, v in scores.items()]
            if any(not math.isfinite(v) or not 0 <= v <= 1 for _, v in values):
                raise ValueError('Invalid probability')
            values.sort(key=lambda item: item[1], reverse=True)
            label, score = values[0]
            valid = score >= self.confidence and score-values[1][1] >= self.margin
        except (TypeError, ValueError, AttributeError):
            label, valid = None, False
        if not valid or label == 'background':
            # One missed frame costs progress but does not erase it; detectors often flicker.
            self.count = max(0, self.count-1)
            if self.count == 0:
                self.candidate = None
            return self.current(now)
        if label != self.candidate:
            self.candidate, self.count, self.since = label, 1, now
        else:
            self.count += 1
        if self.count >= self.frames and now-self.since >= self.hold:
            self.pattern = PATTERNS[label]
            self.last_good = now
        return self.current(now)
