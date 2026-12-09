import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from vision import square_bgr, model_input_rgb

class VisionTests(unittest.TestCase):
    def test_crop_excludes_outer_background_and_does_not_mirror(self):
        frame = np.zeros((2, 4, 3), dtype=np.uint8)
        frame[:, 1] = [0, 0, 255]
        frame[:, 2] = [255, 0, 0]
        crop = square_bgr(frame)
        self.assertEqual(crop.shape, (2, 2, 3))
        self.assertEqual(crop[0, 0].tolist(), [0, 0, 255])
        self.assertEqual(crop[0, 1].tolist(), [255, 0, 0])

    def test_red_remains_red_in_edge_impulse_rgb_input(self):
        frame = np.array([[[0, 0, 255]]], dtype=np.uint8)
        self.assertEqual(model_input_rgb(frame)[0, 0].tolist(), [255, 0, 0])

    def test_invalid_camera_image_rejected(self):
        for frame in [None, np.zeros((0, 3, 3)), np.zeros((4, 4))]:
            with self.assertRaises(ValueError):
                square_bgr(frame)

if __name__ == '__main__':
    unittest.main()
