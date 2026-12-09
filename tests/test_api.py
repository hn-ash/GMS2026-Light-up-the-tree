import sys
import tempfile
import time
import unittest
from pathlib import Path
import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from runtime import Runtime
from routes import register_routes

class CameraFixture:
    def __init__(self):
        self.sequence = 0
    def latest(self):
        self.sequence += 1
        return np.full((16,16,3), [0,0,255], dtype=np.uint8), time.monotonic(), self.sequence
    def status(self):
        return {'ready': True, 'error': None}

class WebFixture:
    def __init__(self):
        self.app = FastAPI()
    def expose_api(self, method, path, function):
        self.app.add_api_route(path, function, methods=[method])

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime = Runtime(self.temp.name, {'camera_device':'', 'model_file':'missing.eim'}, None)
        self.runtime.camera = CameraFixture()
        web = WebFixture()
        register_routes(web, self.runtime)
        self.client = TestClient(web.app)

    def test_manual_command_changes_real_control_state(self):
        r = self.client.post('/api/manual', json={'pattern': 2})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.runtime.control.pattern(time.monotonic()), 2)

    def test_invalid_pattern_rejected_before_changing_state(self):
        self.assertEqual(self.client.post('/api/manual', json={'pattern': 7}).status_code, 422)
        self.assertEqual(self.runtime.control.pattern(time.monotonic()), 0)

    def test_live_mode_requires_real_model(self):
        r = self.client.post('/api/live', json={'enabled': True})
        self.assertEqual(r.status_code, 409)
        self.assertEqual(self.runtime.control.state(time.monotonic())['mode'], 'idle')

    def test_capture_saves_a_decodable_photo_and_zip(self):
        r = self.client.post('/api/capture', json={'label':'peace', 'split':'testing', 'session':'new-person'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['counts']['testing']['peace'], 1)
        photo = list(Path(self.temp.name).rglob('*.jpg'))[0]
        import cv2
        image = cv2.imread(str(photo))
        self.assertEqual(image.shape, (16,16,3))
        self.assertGreater(int(image[0,0,2]), 240)
        import io, zipfile
        z = zipfile.ZipFile(io.BytesIO(self.client.get('/api/dataset.zip').content))
        self.assertTrue(z.namelist()[0].startswith('testing/peace/new-person/'))

    def test_capture_rejects_bad_label(self):
        r = self.client.post('/api/capture', json={'label':'../evil','split':'training','session':'a'})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(len(list(Path(self.temp.name).rglob('*.jpg'))), 0)

    def test_camera_preview_is_jpeg(self):
        r = self.client.get('/api/frame.jpg')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers['content-type'], 'image/jpeg')
        self.assertEqual(r.content[:2], b'\xff\xd8')

if __name__ == '__main__':
    unittest.main()
