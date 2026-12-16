import contextlib
import io
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from buck_loop import (
    Config,
    _settling_time,
    build_report,
    equilibrium_duty,
    load_config,
    main,
    metrics,
    reference_reachable,
    rk4_step,
    simulate,
    validate,
    write_artifacts,
)


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "examples" / "config.json"


class BuckLoopTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config(CONFIG_PATH)

    def test_initial_state_is_the_pre_step_equilibrium(self):
        samples = simulate(self.config)
        self.assertAlmostEqual(samples[0].output_voltage_v, self.config.vref_v)
        self.assertAlmostEqual(
            samples[0].inductor_current_a,
            self.config.vref_v / self.config.load_before_ohm,
        )

    def test_equilibrium_remains_constant_without_load_step(self):
        config = replace(
            self.config,
            load_after_ohm=self.config.load_before_ohm,
            duration_s=0.002,
            step_time_s=0.001,
        )
        samples = simulate(config, closed_loop=False)
        self.assertLess(
            max(abs(sample.output_voltage_v - config.vref_v) for sample in samples),
            1e-10,
        )

    def test_pi_reduces_final_error(self):
        fixed = metrics(self.config, simulate(self.config, closed_loop=False))
        closed = metrics(self.config, simulate(self.config, closed_loop=True))
        fixed_error = abs(float(fixed["final_voltage_v"]) - self.config.vref_v)
        closed_error = abs(float(closed["final_voltage_v"]) - self.config.vref_v)
        self.assertLess(closed_error, 0.1 * fixed_error)

    def test_pi_reduces_peak_deviation(self):
        fixed = metrics(self.config, simulate(self.config, closed_loop=False))
        closed = metrics(self.config, simulate(self.config, closed_loop=True))
        self.assertLess(
            float(closed["peak_deviation_v"]), float(fixed["peak_deviation_v"])
        )

    def test_duty_always_respects_limits(self):
        samples = simulate(self.config)
        self.assertTrue(
            all(
                self.config.duty_min <= sample.duty <= self.config.duty_max
                for sample in samples
            )
        )

    def test_fixed_duty_final_value_matches_dc_equation(self):
        samples = simulate(self.config, closed_loop=False)
        result = metrics(self.config, samples)
        duty = equilibrium_duty(self.config, self.config.load_before_ohm)
        expected = (
            duty
            * self.config.vin_v
            / (1 + self.config.series_resistance_ohm / self.config.load_after_ohm)
        )
        self.assertAlmostEqual(float(result["final_voltage_v"]), expected, places=4)

    def test_half_step_convergence(self):
        coarse = self.config
        fine = replace(
            self.config,
            dt_s=self.config.dt_s / 2,
            duration_s=0.015,
        )
        coarse = replace(coarse, duration_s=0.015)
        a = simulate(coarse)
        b = simulate(fine)
        aligned = b[::2]
        self.assertEqual(len(a), len(aligned))
        self.assertLess(
            max(
                abs(left.output_voltage_v - right.output_voltage_v)
                for left, right in zip(a, aligned, strict=True)
            ),
            2e-5,
        )

    def test_unreachable_reference_is_reported(self):
        config = replace(
            self.config,
            vref_v=11.8,
            load_before_ohm=1.0,
            load_after_ohm=0.8,
            duty_max=0.90,
        )
        self.assertFalse(reference_reachable(config, config.load_after_ohm))
        result = metrics(config, simulate(config))
        self.assertFalse(result["reference_reachable_after_step"])
        self.assertGreater(float(result["saturation_fraction"]), 0)

    def test_reachable_reference_is_reported(self):
        self.assertTrue(reference_reachable(self.config, self.config.load_after_ohm))

    def test_nonpositive_component_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "inductance_h"):
            validate(replace(self.config, inductance_h=0))

    def test_invalid_duty_limits_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duty limits"):
            validate(replace(self.config, duty_min=0.8, duty_max=0.4))

    def test_misaligned_control_period_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "integer multiple"):
            validate(replace(self.config, control_period_s=21e-6))

    def test_unknown_config_field_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text('{"unknown": 2}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unknown"):
                load_config(path)

    def test_settling_time_reports_none_when_tail_is_outside(self):
        samples = simulate(self.config, closed_loop=False)
        self.assertIsNone(
            _settling_time(samples, self.config.step_time_s, self.config.vref_v, 0.001)
        )

    def test_rk4_equilibrium_derivative_is_zero(self):
        duty = equilibrium_duty(self.config, self.config.load_before_ohm)
        current, voltage = rk4_step(
            self.config,
            self.config.vref_v / self.config.load_before_ohm,
            self.config.vref_v,
            duty,
            self.config.load_before_ohm,
        )
        self.assertAlmostEqual(current, self.config.vref_v / self.config.load_before_ohm)
        self.assertAlmostEqual(voltage, self.config.vref_v)

    def test_saved_summary_matches_fresh_report(self):
        saved = json.loads((ROOT / "examples" / "summary.json").read_text())
        self.assertEqual(saved, build_report(self.config))

    def test_artifact_generation_is_reproducible(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            write_artifacts(self.config, Path(first))
            write_artifacts(self.config, Path(second))
            for name in ("summary.json", "response.csv", "response.svg"):
                self.assertEqual(
                    (Path(first) / name).read_bytes(), (Path(second) / name).read_bytes()
                )

    def test_cli_writes_all_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    main([str(CONFIG_PATH), "--output", directory]),
                    0,
                )
            self.assertEqual(
                {path.name for path in Path(directory).iterdir()},
                {"summary.json", "response.csv", "response.svg"},
            )


if __name__ == "__main__":
    unittest.main()
