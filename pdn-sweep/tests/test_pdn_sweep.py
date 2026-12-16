import contextlib
import io
import json
import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from pdn_sweep import (
    Capacitor,
    build_report,
    capacitor_impedance,
    choose_damping,
    load_config,
    logspace,
    main,
    sweep,
    sweep_metrics,
    tolerance_trials,
    total_impedance,
    validate,
    write_artifacts,
)


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "examples" / "network.json"


class PdnSweepTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config(CONFIG_PATH)

    def test_capacitor_reactance_matches_equation(self):
        capacitor = Capacitor("idealish", 1e-6, 1e-9, 1e-15)
        frequency = 1000.0
        result = capacitor_impedance(capacitor, frequency)
        expected = -1 / (2 * math.pi * frequency * capacitor.capacitance_f)
        self.assertAlmostEqual(result.imag, expected, places=6)

    def test_parallel_identical_count_halves_branch_impedance(self):
        single = Capacitor("single", 1e-6, 0.01, 1e-9, 1)
        double = replace(single, count=2)
        frequency = 1e6
        self.assertAlmostEqual(
            abs(capacitor_impedance(single, frequency)) / 2,
            abs(capacitor_impedance(double, frequency)) / double.count,
        )

    def test_logspace_includes_endpoints(self):
        values = logspace(1e3, 1e8, 11)
        self.assertAlmostEqual(values[0], 1e3)
        self.assertAlmostEqual(values[-1], 1e8)
        self.assertTrue(all(a < b for a, b in zip(values, values[1:])))

    def test_total_impedance_is_finite_over_sweep(self):
        self.assertTrue(
            all(math.isfinite(abs(total_impedance(self.config, frequency))) for frequency, _ in sweep(self.config))
        )

    def test_damping_search_reduces_nominal_peak(self):
        chosen, _ = choose_damping(self.config)
        baseline = sweep_metrics(self.config, sweep(self.config))
        damped = sweep_metrics(
            self.config, sweep(self.config, self.config.capacitors + (chosen,))
        )
        self.assertLess(damped["peak_impedance_ohm"], baseline["peak_impedance_ohm"])

    def test_selected_network_meets_target_after_baseline_fails(self):
        report = build_report(self.config)
        self.assertGreater(
            report["nominal"]["baseline"]["peak_impedance_ohm"],
            self.config.target_impedance_ohm,
        )
        self.assertLessEqual(
            report["nominal"]["damped"]["peak_impedance_ohm"],
            self.config.target_impedance_ohm,
        )

    def test_damping_choice_is_deterministic(self):
        self.assertEqual(choose_damping(self.config), choose_damping(self.config))

    def test_tolerance_trials_are_seeded(self):
        chosen, _ = choose_damping(self.config)
        self.assertEqual(
            tolerance_trials(self.config, chosen),
            tolerance_trials(self.config, chosen),
        )

    def test_damped_p95_is_lower(self):
        report = build_report(self.config)
        self.assertLess(
            report["tolerance"]["damped"]["p95_peak_ohm"],
            report["tolerance"]["baseline"]["p95_peak_ohm"],
        )

    def test_trial_count_matches_config(self):
        chosen, _ = choose_damping(self.config)
        self.assertEqual(len(tolerance_trials(self.config, chosen)), self.config.tolerance_trials)

    def test_invalid_frequency_range_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "frequency_stop_hz"):
            validate(replace(self.config, frequency_stop_hz=100))

    def test_invalid_capacitor_is_rejected(self):
        bad = replace(self.config.capacitors[0], capacitance_f=0)
        with self.assertRaisesRegex(ValueError, "positive"):
            validate(replace(self.config, capacitors=(bad,)))

    def test_duplicate_capacitor_name_is_rejected(self):
        duplicate = replace(self.config.capacitors[1], name=self.config.capacitors[0].name)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate(replace(self.config, capacitors=(self.config.capacitors[0], duplicate)))

    def test_invalid_tolerance_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "capacitance_tolerance"):
            validate(replace(self.config, capacitance_tolerance=1.0))

    def test_unknown_config_field_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text('{"unknown": 1}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unknown"):
                load_config(path)

    def test_saved_summary_matches_fresh_report(self):
        saved = json.loads((ROOT / "examples" / "summary.json").read_text())
        self.assertEqual(saved, build_report(self.config))

    def test_artifacts_are_reproducible(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            write_artifacts(self.config, Path(first))
            write_artifacts(self.config, Path(second))
            for name in ("summary.json", "sweep.csv", "tolerance.csv", "impedance.svg"):
                self.assertEqual(
                    (Path(first) / name).read_bytes(),
                    (Path(second) / name).read_bytes(),
                )

    def test_cli_writes_all_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(CONFIG_PATH), "--output", directory]), 0)
            self.assertEqual(
                {path.name for path in Path(directory).iterdir()},
                {"summary.json", "sweep.csv", "tolerance.csv", "impedance.svg"},
            )


if __name__ == "__main__":
    unittest.main()
