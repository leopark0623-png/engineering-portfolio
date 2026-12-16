import unittest

from rtd_cal import (
    MeasurementCase, ideal_compensated_resistance, measure, quantize,
    resistance_from_temperature, temperature_from_resistance,
)


class RtdCalTests(unittest.TestCase):
    def test_cvd_round_trip_at_boundaries_and_zero(self):
        for temperature in (-200.0, 0.0, 850.0):
            self.assertAlmostEqual(temperature_from_resistance(resistance_from_temperature(temperature)), temperature, places=9)

    def test_equal_three_wire_leads_cancel_ideally(self):
        self.assertAlmostEqual(ideal_compensated_resistance(100.0, 1.25, 1.25, 0.8), 100.0)

    def test_lead_mismatch_becomes_resistance_error(self):
        self.assertAlmostEqual(ideal_compensated_resistance(100.0, 1.05, 0.95, 1.0), 100.1)

    def test_nominal_measurement_reduces_lead_error(self):
        result = measure(MeasurementCase(100.0, 1.0, 1.0, 1.0))
        compensated = abs(float(result.temperature_c) - 100.0)
        uncompensated = abs(float(result.uncompensated_temperature_c) - 100.0)
        self.assertLess(compensated, 0.02)
        self.assertGreater(uncompensated, 4.0)

    def test_quantizer_half_up_rule(self):
        code, saturated = quantize(0.5 / 65535 * 2.5, 2.5)
        self.assertEqual(code, 1)
        self.assertFalse(saturated)

    def test_adc_saturation_is_reported(self):
        result = measure(MeasurementCase(850.0, 100.0, 100.0, 100.0))
        self.assertEqual(result.status, "saturated")

    def test_invalid_excitation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "positive"):
            measure(MeasurementCase(0.0, 1.0, 1.0, 1.0, current_a=0.0))

    def test_negative_lead_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            measure(MeasurementCase(0.0, -1.0, 1.0, 1.0))

    def test_temperature_outside_model_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            resistance_from_temperature(851.0)

    def test_resistance_outside_model_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            temperature_from_resistance(1.0)


if __name__ == "__main__":
    unittest.main()

