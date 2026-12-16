import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model import Scenario, simulate


class PulseModelTests(unittest.TestCase):
    def test_one_event_arrives_once(self):
        self.assertEqual(simulate(Scenario(1, 0, 0))["received"], 1)

    def test_fast_events_can_cancel(self):
        captures = [simulate(Scenario(32, 0, phase))["received"]
                    for phase in range(20)]
        self.assertLess(min(captures), 32)

    def test_wide_spacing_is_lossless_for_all_phases(self):
        for phase in range(20):
            self.assertEqual(simulate(Scenario(32, 2, phase))["lost"], 0)

    def test_result_is_deterministic(self):
        scenario = Scenario(47, 3, 11)
        self.assertEqual(simulate(scenario), simulate(scenario))

    def test_rejects_zero_events(self):
        with self.assertRaises(ValueError):
            simulate(Scenario(0, 1, 0))

    def test_rejects_negative_gap(self):
        with self.assertRaises(ValueError):
            simulate(Scenario(2, -1, 0))


class ArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(ROOT / "verify.py")], check=True,
                       cwd=ROOT, capture_output=True, text=True)

    def test_cross_model_sweep_has_expected_size(self):
        summary = json.loads((ROOT / "examples" / "summary.json").read_text())
        self.assertEqual(summary["scenario_count"], 260)
        self.assertEqual(summary["model_mismatches"], 0)

    def test_report_contains_no_measured_claim(self):
        summary = json.loads((ROOT / "examples" / "summary.json").read_text())
        self.assertEqual(summary["data_kind"], "synthetic timing model")

    def test_rtl_declares_two_async_stages(self):
        rtl = (ROOT / "rtl" / "cdc_pulse_toggle.sv").read_text()
        self.assertEqual(rtl.count('ASYNC_REG = "TRUE"'), 2)
        self.assertIn("sync_value ^ sync_value_d", rtl)


if __name__ == "__main__":
    unittest.main()
