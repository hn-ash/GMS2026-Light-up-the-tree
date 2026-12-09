"""Persistent captures with session-level train/test separation."""
import json
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from gestures import PATTERNS

class Dataset:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()

    def save(self, jpeg, label, split, session):
        if label not in PATTERNS or split not in ('training', 'testing'):
            raise ValueError('Choose a listed label and training or testing split.')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', session):
            raise ValueError('Session: 1-64 letters, numbers, underscores or hyphens.')
        with self.lock:
            session_dir = self.root / 'sessions' / session
            session_dir.mkdir(parents=True, exist_ok=True)
            info = session_dir / 'session.json'
            if info.exists():
                if json.loads(info.read_text())['split'] != split:
                    raise ValueError('This session already belongs to the other split. Start a new session.')
            else:
                info.write_text(json.dumps({'session': session, 'split': split,
                    'created_utc': datetime.now(timezone.utc).isoformat()}, indent=2))
            folder = session_dir / label
            folder.mkdir(exist_ok=True)
            path = folder / f'{label}.{uuid.uuid4().hex}.jpg'
            temporary = path.with_suffix('.tmp')
            temporary.write_bytes(jpeg)
            temporary.replace(path)
            return path

    def images(self):
        with self.lock:
            result = []
            for info in sorted((self.root / 'sessions').glob('*/session.json')):
                session = json.loads(info.read_text())
                for label in PATTERNS:
                    for path in sorted((info.parent / label).glob('*.jpg')):
                        result.append((path, label, session['split'], session['session']))
            return result

    def counts(self):
        counts = {s: {label: 0 for label in PATTERNS} for s in ('training', 'testing')}
        for _, label, split, _ in self.images():
            counts[split][label] += 1
        return counts
