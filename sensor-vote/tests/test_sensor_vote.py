import csv
import json
import math
import subprocess
import tempfile
import unittest
from pathlib import Path

import verify


ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build" / "sensor_vote"


def run_rows(rows):
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "input.csv"
        result = Path(directory) / "output.csv"
        with source.open("w", newline="", encoding="utf-8") as destination:
            writer = csv.writer(destination)
            writer.writerow(["time_s", "true_value", "sensor_a", "sensor_b", "sensor_c"])
            writer.writerows(rows)
        completed = subprocess.run([str(BINARY), str(source), str(result)], capture_output=True, text=True, check=False)
        if result.exists():
            with result.open(encoding="utf-8") as source_stream:
                output = list(csv.DictReader(source_stream))
        else:
            output = []
        return completed, output


class SensorVoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        verify.build()

    def test_normal_three_channel_median(self):
        completed, rows = run_rows([(0, 10, 9, 10, 11)])
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(float(rows[0]["fused"]), 10)

    def test_even_two_channel_median(self):
        completed, rows = run_rows([(0, 10, 9, 11, 200)])
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(float(rows[0]["fused"]), 10)

    def test_single_spike_does_not_isolate(self):
        _, rows = run_rows([(0, 10, 10, 10, 30), (1, 10, 10, 10, 10)])
        self.assertEqual(rows[0]["isolated_c"], "false")

    def test_persistent_disagreement_isolates_on_third_sample(self):
        _, rows = run_rows([(i, 10, 10, 10, 30) for i in range(3)])
        self.assertEqual([row["isolated_c"] for row in rows], ["false", "false", "true"])

    def test_out_of_range_channel_isolates(self):
        _, rows = run_rows([(i, 10, -1, 10, 10) for i in range(3)])
        self.assertEqual(rows[-1]["isolated_a"], "true")

    def test_rw_fusion_continues_with_one_isolated(self):
        _, rows = run_rows([(i, 10, 10, 10.2, 50) for i in range(4)])
        self.assertEqual(rows[-1]["fused_valid"], "true")
        self.assertAlmostEqual(float(rows[-1]["fused"]), 10.1)

    def test_dual_failure_becomes_fail_silent(self):
        data = [(i, 10, -1, 10, 50) for i in range(4)]
        _, rows = run_rows(data)
        self.assertEqual(rows[-1]["fused_valid"], "false")
        self.assertEqual(rows[-1]["fused"], "")

    def test_recovery_requires_five_good_samples(self):
        data = [(i, 10, 10, 10, 50) for i in range(3)] + [(i + 3, 10, 10, 10, 10) for i in range(5)]
        _, rows = run_rows(data)
        self.assertEqual(rows[-2]["isolated_c"], "true")
        self.assertEqual(rows[-1]["isolated_c"], "false")

    def test_boundary_values_are_in_range(self):
        _, rows = run_rows([(0, 50, 0, 50, 100)])
        self.assertEqual(rows[0]["fused_valid"], "true")

    def test_bad_header_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.csv"
            source.write_text("wrong\n1\n")
            result = subprocess.run([str(BINARY), str(source), str(Path(directory) / 'out.csv')], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("header", result.stderr)

    def test_non_monotonic_time_is_rejected(self):
        completed, _ = run_rows([(1, 10, 10, 10, 10), (1, 10, 10, 10, 10)])
        self.assertNotEqual(completed.returncode, 0)

    def test_wrong_column_count_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.csv"
            source.write_text("time_s,true_value,sensor_a,sensor_b,sensor_c\n0,1,2\n")
            result = subprocess.run([str(BINARY), str(source), str(Path(directory) / 'out.csv')], capture_output=True, text=True)
            self.assertIn("five columns", result.stderr)

    def test_non_numeric_value_is_rejected(self):
        completed, _ = run_rows([(0, 10, "bad", 10, 10)])
        self.assertNotEqual(completed.returncode, 0)

    def test_demo_trace_has_expected_isolations(self):
        summary = verify.generate()
        self.assertEqual(summary["first_isolation_s"]["b"], 4.0)
        self.assertEqual(summary["first_isolation_s"]["c"], 10.2)

    def test_demo_spike_is_not_isolated(self):
        self.assertFalse(verify.generate()["single_spike_isolated"])

    def test_demo_fusion_improves_rmse(self):
        summary = verify.generate()
        self.assertLess(summary["valid_fused_rmse"], summary["naive_mean_rmse"] / 10)

    def test_saved_summary_matches_regeneration(self):
        expected = verify.generate()
        saved = json.loads((ROOT / "examples" / "summary.json").read_text())
        self.assertEqual(saved, expected)

    def test_outputs_are_reproducible(self):
        verify.generate()
        first = {name: (ROOT / "examples" / name).read_bytes() for name in ("synthetic.csv", "result.csv", "summary.json", "report.svg")}
        verify.generate()
        second = {name: (ROOT / "examples" / name).read_bytes() for name in first}
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
