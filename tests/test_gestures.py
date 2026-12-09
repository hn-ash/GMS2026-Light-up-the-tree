import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from gestures import GestureFilter, validate_labels

LABELS = ['open_palm', 'peace', 'thumbs_up', 'fist', 'background']

def scores(label, confidence=0.96):
    return {k: confidence if k == label else (1-confidence)/4 for k in LABELS}

class GestureTests(unittest.TestCase):
    def test_holds_pose_before_switching(self):
        f = GestureFilter()
        self.assertEqual(f.observe(scores('peace'), 0), 0)
        self.assertEqual(f.observe(scores('peace'), .2), 0)
        self.assertEqual(f.observe(scores('peace'), .4), 2)

    def test_one_ambiguous_frame_reduces_but_does_not_erase_candidate(self):
        f = GestureFilter()
        f.observe(scores('peace'), 0)
        f.observe(scores('peace'), .2)
        self.assertEqual(f.observe(scores('peace', .55), .4), 0)
        self.assertEqual(f.observe(scores('peace'), .6), 2)

    def test_background_expires_a_previous_effect(self):
        f = GestureFilter()
        for t in [0, .2, .4]:
            f.observe(scores('fist'), t)
        self.assertEqual(f.observe(scores('background'), 1), 4)
        self.assertEqual(f.observe(scores('background'), 2.41), 0)

    def test_capture_gap_cannot_complete_an_old_candidate(self):
        f = GestureFilter()
        f.observe(scores('open_palm'), 0)
        f.observe(scores('open_palm'), .2)
        self.assertEqual(f.observe(scores('open_palm'), 5), 0)

    def test_stale_inference_expires_without_more_frames(self):
        f = GestureFilter()
        for t in [0, .2, .4]:
            f.observe(scores('thumbs_up'), t)
        self.assertEqual(f.current(2.41), 0)

    def test_malformed_scores_do_not_trigger(self):
        for invalid in [{}, {'peace': 1.0}, scores('peace', float('nan')),
                        {**scores('peace'), 'unexpected': .99}]:
            f = GestureFilter()
            for t in [0, .2, .4]:
                self.assertEqual(f.observe(invalid, t), 0)

    def test_model_with_wrong_labels_fails_explicitly(self):
        with self.assertRaises(ValueError):
            validate_labels(['person', 'no_person'])
        validate_labels(LABELS)

if __name__ == '__main__':
    unittest.main()
