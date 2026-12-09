import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from dataset import Dataset

class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = Dataset(Path(self.temp.name))

    def test_session_cannot_leak_between_training_and_test(self):
        self.data.save(b'jpeg-data', 'peace', 'training', 'person1-room1')
        with self.assertRaises(ValueError):
            self.data.save(b'jpeg-data', 'fist', 'testing', 'person1-room1')

    def test_reopening_dataset_preserves_session_split(self):
        self.data.save(b'jpeg-data', 'peace', 'training', 'session-a')
        other = Dataset(Path(self.temp.name))
        with self.assertRaises(ValueError):
            other.save(b'jpeg-data', 'peace', 'testing', 'session-a')

    def test_path_traversal_is_rejected(self):
        for label, split, session in [('../bad','training','a'), ('peace','../test','a'),
                                      ('peace','training','../a')]:
            with self.assertRaises(ValueError):
                self.data.save(b'jpeg-data', label, split, session)

    def test_saved_bytes_and_counts_are_correct(self):
        p = self.data.save(b'jpeg-data', 'fist', 'testing', 'person2')
        self.assertEqual(p.read_bytes(), b'jpeg-data')
        self.assertEqual(self.data.counts()['testing']['fist'], 1)

if __name__ == '__main__':
    unittest.main()
