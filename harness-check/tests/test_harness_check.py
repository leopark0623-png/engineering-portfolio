import unittest

from harness_check import (
    DEFAULT_CODES,
    Fault,
    diagnose,
    diagnostic_table,
    drive_patterns,
    fault_catalog,
    minimum_test_lower_bound,
    simulate_signature,
    validate_codes,
)


class HarnessCheckTests(unittest.TestCase):
    def test_normal_case_is_identified(self):
        signature = simulate_signature(Fault("healthy"))
        self.assertEqual(diagnose(signature), Fault("healthy"))

    def test_boundary_conductors_are_diagnosed(self):
        for fault in (Fault("open", 0), Fault("short", 0, 7), Fault("swap", 0, 7)):
            with self.subTest(fault=fault.label):
                self.assertEqual(diagnose(simulate_signature(fault)), fault)

    def test_all_65_classes_have_unique_signatures(self):
        self.assertEqual(len(fault_catalog()), 65)
        self.assertEqual(len(diagnostic_table()), 65)

    def test_four_patterns_are_information_structure_minimum(self):
        self.assertEqual(minimum_test_lower_bound(), 4)
        self.assertEqual(len(drive_patterns()), 4)

    def test_invalid_duplicate_codes_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "distinct"):
            validate_codes((1, 1, 2, 3, 4, 5, 6, 7))

    def test_zero_code_is_rejected_because_open_would_be_invisible(self):
        with self.assertRaisesRegex(ValueError, "nonzero"):
            validate_codes((0, 1, 2, 3, 4, 5, 6, 7))

    def test_unknown_signature_is_not_misclassified(self):
        self.assertIsNone(diagnose(0xDEADBEEF))

    def test_invalid_fault_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsupported"):
            simulate_signature(Fault("intermittent", 0))


if __name__ == "__main__":
    unittest.main()

