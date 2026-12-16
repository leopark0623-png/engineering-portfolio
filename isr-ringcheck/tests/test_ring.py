import json
import subprocess
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model import RingModel

class ModelTests(unittest.TestCase):
    def test_fifo_order(self):
        ring = RingModel(3)
        for value in (7, 8, 9):
            self.assertTrue(ring.push(value))
        self.assertEqual([ring.pop()[1] for _ in range(3)], [7, 8, 9])
    def test_drop_new_preserves_old_samples(self):
        ring = RingModel(2)
        ring.push(1); ring.push(2)
        self.assertFalse(ring.push(3))
        self.assertEqual(ring.drops, 1)
        self.assertEqual([ring.pop()[1], ring.pop()[1]], [1, 2])
    def test_empty_pop_is_non_destructive(self):
        ring = RingModel()
        self.assertEqual(ring.pop(), (False, 0))
        self.assertEqual(ring.depth, 0)
    def test_wrap_equivalent_sequence(self):
        ring = RingModel(2)
        ring.push(1); self.assertEqual(ring.pop(), (True, 1))
        ring.push(2); ring.push(3)
        self.assertEqual([ring.pop()[1], ring.pop()[1]], [2, 3])
    def test_invalid_capacity(self):
        with self.assertRaises(ValueError):
            RingModel(0)
    def test_invalid_action(self):
        with self.assertRaises(ValueError):
            RingModel().apply("X")

class VerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(ROOT / "verify.py")], cwd=ROOT,
                       text=True, capture_output=True, check=True)
        cls.report = json.loads((ROOT / "examples" / "summary.json").read_text())
    def test_exhaustive_api_sequences_match(self):
        self.assertEqual(self.report["api_sequences"], 1024)
        self.assertEqual(self.report["cross_model_mismatches"], 0)
    def test_threaded_transfer_keeps_order(self):
        self.assertEqual(self.report["threaded_transfers"], 200000)
        self.assertEqual(self.report["thread_errors"], 0)
        self.assertEqual(self.report["thread_final_depth"], 0)
    def test_demo_exercises_overflow(self):
        self.assertEqual(self.report["demo_drops"], 1)
    def test_data_is_labeled_synthetic(self):
        self.assertIn("synthetic", self.report["data_kind"])

if __name__ == "__main__":
    unittest.main()
