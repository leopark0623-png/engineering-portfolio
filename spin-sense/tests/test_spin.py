import json
import subprocess
import sys
import unittest
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from spin import estimate, generate

class EstimatorTests(unittest.TestCase):
    def test_noncoherent_frequency(self):
        result = estimate(generate(29.37, seed=2), 1000)
        self.assertLess(abs(result["frequency_hz"] - 29.37), 0.05)
    def test_dominant_second_harmonic_keeps_fundamental(self):
        result = estimate(generate(41.2, a1=0.7, a2=1.0, seed=3), 1000)
        self.assertLess(abs(result["frequency_hz"] - 41.2), 0.05)
    def test_low_snr_case(self):
        result = estimate(generate(17.8, a1=0.3, a2=0.12, noise=0.2, seed=4), 1000)
        self.assertLess(abs(result["frequency_hz"] - 17.8), 0.10)
    def test_lower_boundary_case(self):
        self.assertLess(abs(estimate(generate(5.5, seed=5), 1000)["frequency_hz"] - 5.5), 0.10)
    def test_noise_only_rejected(self):
        with self.assertRaises(ValueError):
            estimate(np.random.default_rng(9).normal(size=4096), 1000)
    def test_too_short_rejected(self):
        with self.assertRaises(ValueError):
            estimate(np.zeros(255), 1000)
    def test_nonfinite_rejected(self):
        data = np.zeros(4096); data[3] = np.nan
        with self.assertRaises(ValueError):
            estimate(data, 1000)
    def test_bad_sample_rate_rejected(self):
        with self.assertRaises(ValueError):
            estimate(np.zeros(4096), 0)

class ArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(ROOT / "verify.py")], cwd=ROOT,
                       text=True, capture_output=True, check=True)
        cls.summary = json.loads((ROOT / "examples" / "summary.json").read_text())
    def test_all_synthetic_cases_pass(self):
        self.assertEqual(self.summary["accepted_cases"], 6)
        self.assertLess(self.summary["maximum_absolute_error_hz"], 0.10)
    def test_independent_solvers_agree(self):
        self.assertEqual(self.summary["cross_solver_mismatches"], 0)
        self.assertLess(self.summary["maximum_cpp_difference_hz"], 1e-8)
    def test_noise_case_is_rejected(self):
        self.assertEqual(self.summary["rejected_noise_cases"], 1)
    def test_data_label(self):
        self.assertEqual(self.summary["data_kind"], "synthetic vibration signals")

if __name__ == "__main__":
    unittest.main()
