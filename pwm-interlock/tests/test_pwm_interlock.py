import tempfile
import unittest
from pathlib import Path

from pwm_interlock import Sample, analyze, load_csv, validate


class PwmInterlockTests(unittest.TestCase):
    def test_normal_sequence_passes(self):
        result = analyze([Sample(0, 0, 0), Sample(100, 1, 0), Sample(400, 0, 0),
                          Sample(500, 0, 1), Sample(800, 0, 0)])
        self.assertTrue(result.safe)
        self.assertEqual(result.min_deadtime_ns, 100)

    def test_exact_boundaries_pass(self):
        result = analyze([Sample(0, 0, 0), Sample(100, 1, 0), Sample(300, 0, 0),
                          Sample(400, 0, 1), Sample(600, 0, 0)])
        self.assertTrue(result.safe)
        self.assertEqual(result.min_pulse_ns, 200)

    def test_direct_complementary_transition_fails_deadtime(self):
        result = analyze([Sample(0, 0, 0), Sample(100, 1, 0), Sample(400, 0, 1),
                          Sample(700, 0, 0)])
        self.assertIn("DEADTIME_LOW", result.violations)

    def test_overlap_is_explicitly_reported(self):
        result = analyze([Sample(0, 0, 0), Sample(100, 1, 0), Sample(400, 1, 1),
                          Sample(500, 0, 1), Sample(800, 0, 0)])
        self.assertIn("OVERLAP", result.violations)

    def test_short_high_pulse_is_reported(self):
        result = analyze([Sample(0, 0, 0), Sample(100, 1, 0), Sample(250, 0, 0),
                          Sample(400, 0, 1), Sample(700, 0, 0)])
        self.assertIn("PULSE_HIGH", result.violations)

    def test_estop_at_limit_passes(self):
        result = analyze([Sample(0, 0, 0), Sample(100, 1, 0), Sample(350, 1, 0, 1),
                          Sample(500, 0, 0, 1)])
        self.assertNotIn("ESTOP_RESPONSE", result.violations)
        self.assertEqual(result.estop_latency_ns, 150)

    def test_late_estop_shutdown_fails(self):
        result = analyze([Sample(0, 0, 0), Sample(100, 1, 0), Sample(350, 1, 0, 1),
                          Sample(501, 0, 0, 1)])
        self.assertIn("ESTOP_RESPONSE", result.violations)

    def test_unterminated_pulse_fails(self):
        result = analyze([Sample(0, 0, 0), Sample(100, 1, 0), Sample(400, 1, 0)])
        self.assertIn("UNTERMINATED_HIGH", result.violations)

    def test_nonmonotonic_time_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            validate([Sample(0, 0, 0), Sample(0, 0, 0)])

    def test_nonbinary_input_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "binary"):
            validate([Sample(0, 0, 0), Sample(100, 2, 0)])

    def test_bad_csv_header_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            path.write_text("time,high,low\n0,0,0\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "header"):
                load_csv(path)


if __name__ == "__main__":
    unittest.main()

