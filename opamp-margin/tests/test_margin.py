import json
import subprocess
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from margin import loop_gain, margin

class MarginTests(unittest.TestCase):
    def test_dc_loop_gain(self):
        self.assertAlmostEqual(abs(loop_gain(1e-6, 0, 0)), 10000, places=2)
    def test_no_load_has_large_margin(self):
        self.assertGreater(margin(0, 0)["phase_margin_deg"], 85)
    def test_heavy_load_reduces_margin(self):
        self.assertLess(margin(100e-9, 0)["phase_margin_deg"], 35)
    def test_isolation_recovers_margin(self):
        self.assertGreater(margin(100e-9, 22)["phase_margin_deg"], 60)
    def test_isolation_adds_load_side_pole(self):
        self.assertGreater(margin(100e-9, 22)["load_side_pole_hz"], 70000)
    def test_negative_capacitance_rejected(self):
        with self.assertRaises(ValueError):
            margin(-1e-9, 0)
    def test_negative_resistance_rejected(self):
        with self.assertRaises(ValueError):
            margin(1e-9, -1)

class ArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(ROOT / "verify.py")], cwd=ROOT,
                       text=True, capture_output=True, check=True)
        cls.summary = json.loads((ROOT / "examples" / "summary.json").read_text())
    def test_all_cases_cross_checked(self):
        self.assertEqual(self.summary["cases"], 42)
        self.assertEqual(self.summary["solver_mismatches"], 0)
        self.assertLess(self.summary["max_phase_error_deg"], 0.002)
    def test_selected_value_meets_target(self):
        self.assertEqual(self.summary["selected_isolation_ohm"], 22)
        self.assertGreaterEqual(self.summary["selected_phase_margin_deg"], 60)
    def test_model_is_labeled(self):
        self.assertEqual(self.summary["data_kind"], "analytical small-signal model")

if __name__ == "__main__":
    unittest.main()
