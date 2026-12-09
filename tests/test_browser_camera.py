import sys
import unittest
from pathlib import Path
import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from vision import Camera

def jpeg(width=8, height=4):
    frame = np.full((height, width, 3), 120, dtype=np.uint8)
    ok, data = cv2.imencode('.jpg', frame)
    assert ok
    return data.tobytes()

class BrowserCameraTests(unittest.TestCase):
    def test_pushed_frame_becomes_fresh_square_frame(self):
        camera = Camera('browser')
        camera.start()
        self.assertFalse(camera.status()['ready'])
        camera.push(jpeg())
        frame, _, seq = camera.latest()
        self.assertEqual(frame.shape[:2], (4, 4))
        self.assertEqual(seq, 1)
        self.assertTrue(camera.status()['ready'])

    def test_bad_images_rejected(self):
        camera = Camera('browser')
        for data in [b'', b'not a jpeg', b'x' * 2_000_001]:
            with self.assertRaises(ValueError):
                camera.push(data)

    def test_push_refused_for_board_camera(self):
        with self.assertRaises(RuntimeError):
            Camera('/dev/video2').push(jpeg())

if __name__ == '__main__':
    unittest.main()
