import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from vision import Camera, camera_candidates, has_v4l2_capture_capability, probe_camera_candidates, square_bgr, model_input_rgb

class FakeCapture:
    def __init__(self, opened=True, frame=None, on_read=None):
        self.opened = opened
        self.frame = frame
        self.on_read = on_read
        self.read_count = 0
        self.released = False

    def isOpened(self):
        return self.opened

    def set(self, *_args):
        return True

    def read(self):
        self.read_count += 1
        if self.on_read:
            self.on_read(self)
        return self.frame is not None, self.frame

    def release(self):
        self.released = True

class FakeCV2:
    CAP_V4L2 = 1
    CAP_PROP_FOURCC = 2
    CAP_PROP_FRAME_WIDTH = 3
    CAP_PROP_FRAME_HEIGHT = 4
    CAP_PROP_FPS = 5
    CAP_PROP_BUFFERSIZE = 6

    def __init__(self, captures):
        self.captures = captures

    def VideoCapture(self, path, _backend):
        return self.captures[path]

    def VideoWriter_fourcc(self, *_args):
        return 1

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

    def test_v4l2_codec_nodes_are_not_capture_devices(self):
        self.assertFalse(has_v4l2_capture_capability(0x84204000, 0x04204000))
        self.assertFalse(has_v4l2_capture_capability(0x84A00000, 0x04A00000))
        self.assertTrue(has_v4l2_capture_capability(0x84200001, 0x04200001))
        self.assertTrue(has_v4l2_capture_capability(0x80001000, 0x00001000))

    def test_camera_candidates_prefer_stable_ids_then_video_nodes(self):
        with patch('vision.is_v4l2_capture_device', return_value=True):
            with patch('vision.glob.glob', side_effect=[
                    ['/dev/v4l/by-id/z-camera-video-index0',
                     '/dev/v4l/by-id/a-camera-video-index0'],
                    ['/dev/video1', '/dev/video0']]):
                self.assertEqual(camera_candidates(), [
                    '/dev/v4l/by-id/a-camera-video-index0',
                    '/dev/v4l/by-id/z-camera-video-index0',
                    '/dev/video0',
                    '/dev/video1',
                ])

    def test_camera_candidates_reject_nodes_without_capture_capability(self):
        with patch('vision.glob.glob', side_effect=[
                ['/dev/v4l/by-id/codec-video-index0',
                 '/dev/v4l/by-id/camera-video-index0'],
                ['/dev/video2', '/dev/video0']]):
            with patch('vision.is_v4l2_capture_device',
                       side_effect=lambda path: 'camera-' in path or path == '/dev/video0'):
                self.assertEqual(camera_candidates(), [
                    '/dev/v4l/by-id/camera-video-index0',
                    '/dev/video0',
                ])

    def test_probe_skips_codec_and_camera_nodes_without_frames(self):
        frame = np.zeros((4, 6, 3), dtype=np.uint8)
        captures = {
            '/dev/video0-codec': FakeCapture(opened=False),
            '/dev/video0-metadata': FakeCapture(frame=np.zeros((4, 4))),
            '/dev/video1-webcam': FakeCapture(frame=frame),
        }
        selected = probe_camera_candidates(list(captures), captures.__getitem__)
        self.assertEqual(selected[0], '/dev/video1-webcam')
        self.assertIs(selected[1], captures['/dev/video1-webcam'])
        self.assertIs(selected[2], frame)
        self.assertTrue(captures['/dev/video0-codec'].released)
        self.assertTrue(captures['/dev/video0-metadata'].released)
        self.assertFalse(captures['/dev/video1-webcam'].released)

    def test_probe_releases_all_nodes_when_no_camera_delivers_a_frame(self):
        captures = {
            '/dev/video0': FakeCapture(opened=False),
            '/dev/video1': FakeCapture(frame=None),
        }
        self.assertIsNone(probe_camera_candidates(list(captures), captures.__getitem__))
        self.assertTrue(all(capture.released for capture in captures.values()))

    def test_blank_camera_setting_discovers_a_working_capture_node(self):
        device = '/dev/v4l/by-id/usb-camera-video-index0'
        frame = np.zeros((4, 4, 3), dtype=np.uint8)
        camera = Camera('')
        capture = FakeCapture(frame=frame,
                              on_read=lambda c: camera.stop_event.set() if c.read_count == 2 else None)
        cv2 = FakeCV2({device: capture})
        with patch.dict(sys.modules, {'cv2': cv2}):
            with patch('vision.glob.glob', side_effect=[[device], []]):
                camera._capture()
        self.assertEqual(camera.source, device)
        self.assertTrue(camera.status()['ready'])
        self.assertTrue(capture.released)

if __name__ == '__main__':
    unittest.main()
