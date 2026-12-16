import unittest

from mna_bench import parse_netlist, solve


class MnaBenchTests(unittest.TestCase):
    def test_voltage_divider(self):
        result = solve(parse_netlist("V1 in 0 12\nR1 in out 1000\nR2 out 0 2000\n"))
        self.assertAlmostEqual(result.values["V(out)"], 8.0, places=10)

    def test_current_source_direction(self):
        result = solve(parse_netlist("I1 0 n 0.002\nR1 n 0 1000\n"))
        self.assertAlmostEqual(result.values["V(n)"], 2.0, places=10)

    def test_supernode_voltage_constraint(self):
        result = solve(parse_netlist("V1 left 0 5\nV2 right left 2\nR1 right 0 1000\n"))
        self.assertAlmostEqual(result.values["V(right)"], 7.0, places=10)

    def test_partial_pivoting_handles_voltage_source_stamp(self):
        result = solve(parse_netlist("V1 n 0 3.3\nR1 n 0 1000\n"))
        self.assertLess(result.residual_inf, 1e-12)

    def test_comments_and_blank_lines(self):
        elements = parse_netlist("# source\n\nV1 n 0 1 # one volt\nR1 n 0 1000\n")
        self.assertEqual(len(elements), 2)

    def test_zero_resistance_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "positive"):
            parse_netlist("R1 a 0 0\n")

    def test_duplicate_name_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            parse_netlist("R1 a 0 1000\nR1 b 0 1000\n")

    def test_unknown_element_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsupported"):
            parse_netlist("C1 a 0 1e-6\n")

    def test_malformed_line_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "expected"):
            parse_netlist("R1 a 0\n")

    def test_floating_network_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "singular"):
            solve(parse_netlist("R1 a b 1000\n"))


if __name__ == "__main__":
    unittest.main()

