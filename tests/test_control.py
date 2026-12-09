import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from control import Control
from test_gestures import scores

class ControlTests(unittest.TestCase):
    def test_manual_mode_expires_to_idle(self):
        c = Control()
        c.manual(3, 10)
        self.assertEqual(c.pattern(19), 3)
        self.assertEqual(c.pattern(20.01), 0)

    def test_switching_to_live_resets_previous_predictions(self):
        c = Control()
        c.live(True)
        for t in [0, .2, .4]:
            c.observe(scores('fist'), t)
        self.assertEqual(c.pattern(.5), 4)
        c.manual(1, 1)
        c.live(True)
        self.assertEqual(c.pattern(1.2), 0)

    def test_predictions_cannot_override_manual_tests(self):
        c = Control()
        c.manual(2, 0)
        for t in [0, .2, .4]:
            c.observe(scores('fist'), t)
        self.assertEqual(c.pattern(.5), 2)

    def test_gesture_sequence_uses_effect_duration_then_waits_for_neutral(self):
        c = Control(confidence=.6, idle=10)
        c.live(True)
        for t in [0, .2, .4]:
            c.observe(scores('peace', .7), t)
        self.assertEqual(c.pattern(.5), 2)
        c.observe(scores('background'), 1)  # input is ignored while the sequence plays
        self.assertEqual(c.pattern(2.19), 2)
        self.assertEqual(c.pattern(2.21), 0)
        self.assertTrue(c.state(2.21)['awaiting_neutral'])
        c.observe(scores('background'), 2.3)
        self.assertFalse(c.state(2.3)['awaiting_neutral'])

    def test_new_gesture_waits_for_neutral_after_sequence(self):
        c = Control(confidence=.6, idle=10)
        c.live(True)
        for t in [0, .2, .4]:
            c.observe(scores('peace', .7), t)
        for t in [2.3, 2.5, 2.7]:
            c.observe(scores('fist', .7), t)
        self.assertEqual(c.pattern(2.71), 0)
        self.assertTrue(c.state(2.71)['awaiting_neutral'])
        c.observe(scores('background'), 2.8)
        for t in [3, 3.2, 3.4]:
            c.observe(scores('fist', .7), t)
        self.assertEqual(c.pattern(3.5), 4)
        self.assertEqual(c.pattern(10.7), 4)
        self.assertEqual(c.pattern(10.81), 0)

    def test_single_dropped_frame_does_not_reset_detection(self):
        c = Control(confidence=.6, idle=10)
        c.live(True)
        for t, s in [(0, scores('open_palm', .7)), (.2, scores('open_palm', .7)),
                     (.4, scores('background')), (.6, scores('open_palm', .7)),
                     (.8, scores('open_palm', .7))]:
            c.observe(s, t)
        self.assertEqual(c.pattern(.9), 1)

    def test_bad_pattern_cannot_reach_hardware(self):
        c = Control()
        for p in [-1, 5, '3', True, 1.4]:
            with self.assertRaises(ValueError):
                c.manual(p, 0)

    def test_inflight_prediction_from_previous_live_session_is_discarded(self):
        c = Control()
        c.live(True)
        revision = c.state(0)['revision']
        c.live(False)
        c.live(True)
        for t in [0, .2, .4]:
            c.observe(scores('fist'), t, revision)
        self.assertEqual(c.pattern(.5), 0)

if __name__ == '__main__':
    unittest.main()
