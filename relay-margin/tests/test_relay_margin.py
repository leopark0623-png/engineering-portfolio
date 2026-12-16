from __future__ import annotations

import csv
import math
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import reference

ROOT = Path(__file__).resolve().parents[1]


class RelayMarginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.binary = Path(cls.temp.name) / "relay-margin"
        subprocess.run([
            os.getenv("CXX", "g++"), "-std=c++17", "-O2", "-Wall", "-Wextra", "-Wconversion",
            "-Werror", "-pedantic", str(ROOT / "src/main.cpp"), "-o", str(cls.binary)
        ], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_solver(self, config=ROOT / "examples/devices.csv", *args):
        command = [str(self.binary), str(config), *(args or ("500", "8000", "161", "0.30"))]
        return subprocess.run(command, text=True, capture_output=True)

    def temporary_config(self, text):
        handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        handle.write(text)
        handle.close()
        return Path(handle.name)

    def test_example_matches_independent_brute_force(self):
        result = self.run_solver()
        self.assertEqual(result.returncode, 0, result.stderr)
        actual = list(csv.DictReader(result.stdout.splitlines()))
        devices = reference.load_devices(ROOT / "examples/devices.csv")
        _, expected = reference.brute_force(devices, reference.log_sweep(500, 8000, 161), 0.30)
        self.assertEqual([float(row["tuned_tms"]) for row in actual],
                         [row["tuned_tms"] for row in expected])

    def test_example_exposes_and_repairs_minimum_margin(self):
        rows = list(csv.DictReader(self.run_solver().stdout.splitlines()))
        main = next(row for row in rows if row["upstream"] == "Main")
        self.assertLess(float(main["baseline_min_margin_s"]), 0.30)
        self.assertGreaterEqual(float(main["tuned_min_margin_s"]), 0.30)
        self.assertEqual(float(main["tuned_tms"]), 0.30)

    def test_downstream_tuning_propagates_to_next_pair(self):
        text = "name,downstream,curve,pickup_a,tms,tms_step,tms_max\n"
        text += "D,,very_inverse,220,0.04,0.01,1\nU,D,standard_inverse,300,0.05,0.01,1\nM,U,standard_inverse,420,0.05,0.01,1.2\n"
        result = self.run_solver(self.temporary_config(text))
        rows = list(csv.DictReader(result.stdout.splitlines()))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreater(float(rows[1]["tuned_tms"]), float(rows[1]["baseline_tms"]))

    def test_standard_inverse_known_point(self):
        device = {"curve": "standard_inverse", "pickup_a": 100.0, "tms": 0.1}
        expected = 0.1 * 0.14 / (2**0.02 - 1)
        self.assertAlmostEqual(reference.trip_time(device, 200), expected, places=12)

    def test_very_inverse_known_point(self):
        device = {"curve": "very_inverse", "pickup_a": 100.0, "tms": 0.2}
        self.assertAlmostEqual(reference.trip_time(device, 200), 2.7)

    def test_extremely_inverse_known_point(self):
        device = {"curve": "extremely_inverse", "pickup_a": 100.0, "tms": 0.15}
        self.assertAlmostEqual(reference.trip_time(device, 300), 1.5)

    def test_at_pickup_does_not_trip(self):
        device = {"curve": "very_inverse", "pickup_a": 100.0, "tms": 0.2}
        self.assertTrue(math.isinf(reference.trip_time(device, 100)))

    def test_two_points_are_allowed(self):
        result = self.run_solver(ROOT / "examples/devices.csv", "500", "8000", "2", "0.30")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_one_point_is_rejected(self):
        result = self.run_solver(ROOT / "examples/devices.csv", "500", "8000", "1", "0.30")
        self.assertEqual(result.returncode, 2)

    def test_fractional_point_count_is_rejected(self):
        result = self.run_solver(ROOT / "examples/devices.csv", "500", "8000", "2.5", "0.30")
        self.assertEqual(result.returncode, 2)
        self.assertIn("must be an integer", result.stderr)

    def test_excessive_point_count_is_rejected(self):
        result = self.run_solver(ROOT / "examples/devices.csv", "500", "8000", "100001", "0.30")
        self.assertEqual(result.returncode, 2)

    def test_reversed_sweep_is_rejected(self):
        result = self.run_solver(ROOT / "examples/devices.csv", "8000", "500", "10", "0.30")
        self.assertEqual(result.returncode, 2)

    def test_negative_margin_is_rejected(self):
        result = self.run_solver(ROOT / "examples/devices.csv", "500", "8000", "20", "-0.1")
        self.assertEqual(result.returncode, 2)

    def test_unknown_curve_is_rejected(self):
        text = "name,downstream,curve,pickup_a,tms,tms_step,tms_max\nD,,unknown,100,0.1,0.01,1\n"
        self.assertEqual(self.run_solver(self.temporary_config(text)).returncode, 2)

    def test_duplicate_device_is_rejected(self):
        text = "name,downstream,curve,pickup_a,tms,tms_step,tms_max\nD,,very_inverse,100,0.1,0.01,1\nD,,very_inverse,100,0.1,0.01,1\n"
        self.assertEqual(self.run_solver(self.temporary_config(text)).returncode, 2)

    def test_missing_child_is_rejected(self):
        text = "name,downstream,curve,pickup_a,tms,tms_step,tms_max\nU,missing,very_inverse,100,0.1,0.01,1\n"
        self.assertEqual(self.run_solver(self.temporary_config(text)).returncode, 2)

    def test_upstream_before_downstream_is_rejected(self):
        text = "name,downstream,curve,pickup_a,tms,tms_step,tms_max\nU,D,very_inverse,200,0.1,0.01,1\nD,,very_inverse,100,0.1,0.01,1\n"
        self.assertEqual(self.run_solver(self.temporary_config(text)).returncode, 2)

    def test_impossible_maximum_is_reported(self):
        text = "name,downstream,curve,pickup_a,tms,tms_step,tms_max\nD,,very_inverse,100,0.9,0.01,1\nU,D,standard_inverse,110,0.1,0.01,0.1\n"
        result = self.run_solver(self.temporary_config(text), "150", "1000", "30", "0.30")
        self.assertEqual(result.returncode, 2)
        self.assertIn("above maximum", result.stderr)

    def test_malformed_header_is_rejected(self):
        self.assertEqual(self.run_solver(self.temporary_config("bad,header\n")).returncode, 2)

    def test_non_numeric_setting_is_rejected(self):
        text = "name,downstream,curve,pickup_a,tms,tms_step,tms_max\nD,,very_inverse,no,0.1,0.01,1\n"
        self.assertEqual(self.run_solver(self.temporary_config(text)).returncode, 2)


if __name__ == "__main__":
    unittest.main()
