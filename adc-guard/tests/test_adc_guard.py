import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import reference


class AdcGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.binary = Path(cls.temp.name) / "adc_guard"
        result = subprocess.run(
            ["g++", "-std=c++20", "-O2", "-Wall", "-Wextra", "-Werror",
             str(ROOT / "src/adc_guard.cpp"), str(ROOT / "src/main.cpp"),
             "-o", str(cls.binary)], capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_codes(self, codes, *options):
        path = Path(self.temp.name) / "input.csv"
        path.write_text("code\n" + "\n".join(map(str, codes)) + "\n")
        result = subprocess.run([str(self.binary), *map(str, options), str(path)],
                                capture_output=True, text=True)
        rows = list(csv.DictReader(io.StringIO(result.stdout))) if result.stdout else []
        return result, rows

    def test_zero_code_converts_to_zero(self):
        result, rows = self.run_codes([0])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(int(rows[0]["calibrated_mv"]), 0)

    def test_full_scale_converts_to_vref(self):
        _, rows = self.run_codes([4095])
        self.assertEqual(int(rows[0]["calibrated_mv"]), 3300)

    def test_exhaustive_conversion_within_half_mv(self):
        _, rows = self.run_codes(range(4096), "--max-step-mv", 3300)
        error = max(abs(int(row["calibrated_mv"]) - reference.ideal_mv(code))
                    for code, row in enumerate(rows))
        self.assertEqual(len(rows), 4096)
        self.assertLessEqual(error, 0.5)

    def test_conversion_is_monotonic(self):
        _, rows = self.run_codes(range(4096), "--max-step-mv", 3300)
        values = [int(row["calibrated_mv"]) for row in rows]
        self.assertEqual(values, sorted(values))

    def test_offset_and_gain_calibration(self):
        _, rows = self.run_codes([2048], "--offset-mv", 25, "--gain-q15", 33161)
        self.assertEqual(int(rows[0]["calibrated_mv"]), 1644)

    def test_calibration_clamps_low(self):
        _, rows = self.run_codes([0], "--offset-mv", 100)
        self.assertEqual(int(rows[0]["calibrated_mv"]), 0)

    def test_filter_startup_uses_available_samples(self):
        _, rows = self.run_codes([0, 4095], "--max-step-mv", 3300)
        self.assertEqual([int(r["filtered_mv"]) for r in rows], [0, 1650])

    def test_filter_drops_oldest_sample(self):
        _, rows = self.run_codes([0] * 8 + [4095], "--max-step-mv", 3300)
        self.assertEqual(int(rows[-1]["filtered_mv"]), 413)

    def test_average_one_is_bypass(self):
        _, rows = self.run_codes([100, 200, 300], "--average", 1)
        self.assertEqual([r["filtered_mv"] for r in rows],
                         [r["calibrated_mv"] for r in rows])

    def test_rail_fault_trips_on_third_sample(self):
        _, rows = self.run_codes([4095, 4095, 4095], "--max-step-mv", 3300)
        self.assertEqual([r["status"] for r in rows], ["OK", "OK", "RAIL"])

    def test_rail_fault_resets(self):
        _, rows = self.run_codes([4095, 4095, 2000, 4095], "--max-step-mv", 3300)
        self.assertTrue(all(r["status"] == "OK" for r in rows))

    def test_step_fault(self):
        _, rows = self.run_codes([1000, 2500])
        self.assertEqual(rows[-1]["status"], "STEP")

    def test_exact_step_limit_passes(self):
        _, rows = self.run_codes([0, 869])
        self.assertEqual(int(rows[-1]["calibrated_mv"]), 700)
        self.assertEqual(rows[-1]["status"], "OK")

    def test_combined_sequence_reports_both_fault_types(self):
        _, rows = self.run_codes([0, 0, 4095, 4095, 4095])
        statuses = [r["status"] for r in rows]
        self.assertTrue(any("STEP" in status for status in statuses))
        self.assertIn("RAIL", statuses)

    def test_code_above_full_scale_rejected(self):
        result, _ = self.run_codes([4096])
        self.assertEqual(result.returncode, 2)
        self.assertIn("exceeds full scale", result.stderr)

    def test_negative_code_rejected(self):
        result, _ = self.run_codes([-1])
        self.assertEqual(result.returncode, 2)
        self.assertIn("outside uint16", result.stderr)

    def test_invalid_average_rejected(self):
        result, _ = self.run_codes([100], "--average", 3)
        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid ADC configuration", result.stderr)

    def test_empty_input_rejected(self):
        result, _ = self.run_codes([])
        self.assertEqual(result.returncode, 2)
        self.assertIn("no samples", result.stderr)

    def test_unknown_option_rejected(self):
        result, _ = self.run_codes([100], "--wat")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown option", result.stderr)

    def test_synthetic_example_contains_diagnostics(self):
        path = Path(self.temp.name) / "example.csv"
        codes = reference.make_example(path)
        _, rows = self.run_codes(codes)
        statuses = [row["status"] for row in rows]
        self.assertIn("STEP", statuses)
        self.assertIn("RAIL", statuses)


if __name__ == "__main__":
    unittest.main()
