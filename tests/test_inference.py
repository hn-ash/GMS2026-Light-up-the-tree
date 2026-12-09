import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'python'))
from inference import ModelProcess, validate_model_info, validate_classification

class InferenceTests(unittest.TestCase):
    def test_missing_model_fails_without_a_worker(self):
        with tempfile.TemporaryDirectory() as folder:
            model = ModelProcess(Path(folder)/'missing.eim')
            with self.assertRaisesRegex(RuntimeError, 'No trained model'):
                model.start()
            self.assertIsNone(model.proc)

    def test_zip_cannot_be_executed_as_model(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'gestures.eim'
            path.write_bytes(b'PK'+b'0'*30)
            model = ModelProcess(path)
            with self.assertRaisesRegex(ValueError, 'AARCH64'):
                model.start()
            self.assertIsNone(model.proc)

    def test_model_must_have_rgb_inputs_and_gesture_labels(self):
        info={'model_parameters':{'labels':['background','open_palm','peace','thumbs_up','fist'],
                                'image_channel_count':3,'image_input_width':96,'image_input_height':96}}
        self.assertEqual(validate_model_info(info)['image_input_width'],96)
        info['model_parameters']['image_channel_count']=1
        with self.assertRaisesRegex(ValueError, 'RGB'):
            validate_model_info(info)

    def test_fomo_effect_labels_map_to_gestures(self):
        from inference import scores_from_detections
        labels = ['Christmas classic', 'Holiday party', 'Let it snow', 'OH OH OHHH!!', 'Unknown']
        info = {'model_parameters': {'labels': labels, 'model_type': 'constrained_object_detection',
                                     'image_channel_count': 3, 'image_input_width': 96, 'image_input_height': 96}}
        validate_model_info(info)
        boxes = [{'label': 'Let it snow', 'value': .9}, {'label': 'Let it snow', 'value': .5}]
        scores = validate_classification(scores_from_detections(boxes, labels))
        self.assertEqual(scores['peace'], .9)
        self.assertAlmostEqual(scores['background'], .1)
        empty = validate_classification(scores_from_detections([], labels))
        self.assertEqual(empty['background'], 1.0)
        self.assertEqual(empty['fist'], 0.0)

    def test_bad_model_probabilities_never_reach_dashboard_json(self):
        scores={'background':.01,'open_palm':.01,'peace':.96,'thumbs_up':.01,'fist':.01}
        self.assertEqual(validate_classification(scores)['peace'],.96)
        for bad in [float('nan'),float('inf'),-1,2,'bad']:
            with self.assertRaises(ValueError):
                validate_classification({**scores,'peace':bad})

if __name__ == '__main__':
    unittest.main()
