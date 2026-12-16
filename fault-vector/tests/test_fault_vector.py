import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from fault_vector import (
    analyze,
    fault_coverage,
    load_circuit,
    main,
    parse_circuit,
    render_svg,
    simulate_scalar,
    simulate_words,
)


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "safety_interlock.json"


class FaultVectorTests(unittest.TestCase):
    def setUp(self):
        self.circuit = load_circuit(EXAMPLE)

    def test_example_shape(self):
        report = analyze(self.circuit)
        self.assertEqual(report["patterns"], 16)
        self.assertEqual(report["faults_total"], 26)
        self.assertEqual(report["undetectable_faults"], ["contradiction/sa0"])

    def test_bit_parallel_matches_independent_scalar_model(self):
        pattern_count = 1 << len(self.circuit.inputs)
        faults = [None]
        faults.extend(
            (name, stuck) for name in self.circuit.signals for stuck in (0, 1)
        )
        for fault in faults:
            words = simulate_words(self.circuit, fault)
            for pattern in range(pattern_count):
                scalar = simulate_scalar(self.circuit, pattern, fault)
                for output in self.circuit.outputs:
                    self.assertEqual((words[output] >> pattern) & 1, scalar[output])

    def test_selected_vectors_cover_every_detectable_fault(self):
        coverage = fault_coverage(self.circuit)
        report = analyze(self.circuit)
        selected = {item["pattern"] for item in report["selected_patterns"]}
        for patterns in coverage.values():
            if patterns:
                self.assertTrue(selected.intersection(patterns))

    def test_greedy_result_is_deterministic(self):
        self.assertEqual(analyze(self.circuit), analyze(self.circuit))

    def test_primary_input_fault_is_detected(self):
        coverage = fault_coverage(self.circuit)
        self.assertIn(15, coverage["enable/sa0"])

    def test_output_fault_is_detected(self):
        coverage = fault_coverage(self.circuit)
        self.assertTrue(coverage["drive/sa0"])
        self.assertTrue(coverage["drive/sa1"])

    def test_unsorted_acyclic_gates_are_topologically_ordered(self):
        circuit = parse_circuit({
            "inputs": ["a", "b"],
            "outputs": ["y"],
            "gates": [
                {"out": "y", "op": "NOT", "in": ["n"]},
                {"out": "n", "op": "AND", "in": ["a", "b"]},
            ],
        })
        self.assertEqual([gate.out for gate in circuit.gates], ["n", "y"])

    def test_all_supported_operations(self):
        for op in ("AND", "OR", "XOR", "NAND", "NOR"):
            circuit = parse_circuit({
                "inputs": ["a", "b"], "outputs": ["y"],
                "gates": [{"out": "y", "op": op, "in": ["a", "b"]}],
            })
            self.assertEqual(len(simulate_words(circuit)), 3)
        for op in ("NOT", "BUF"):
            circuit = parse_circuit({
                "inputs": ["a"], "outputs": ["y"],
                "gates": [{"out": "y", "op": op, "in": ["a"]}],
            })
            self.assertEqual(len(simulate_words(circuit)), 2)

    def test_unknown_signal_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown signal"):
            parse_circuit({
                "inputs": ["a"], "outputs": ["y"],
                "gates": [{"out": "y", "op": "AND", "in": ["a", "missing"]}],
            })

    def test_cycle_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "cycle"):
            parse_circuit({
                "inputs": ["a"], "outputs": ["x"],
                "gates": [
                    {"out": "x", "op": "OR", "in": ["a", "y"]},
                    {"out": "y", "op": "NOT", "in": ["x"]},
                ],
            })

    def test_duplicate_signal_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate signal"):
            parse_circuit({
                "inputs": ["a"], "outputs": ["a"],
                "gates": [{"out": "a", "op": "NOT", "in": ["a"]}],
            })

    def test_invalid_gate_arity_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "invalid arity"):
            parse_circuit({
                "inputs": ["a", "b"], "outputs": ["y"],
                "gates": [{"out": "y", "op": "NOT", "in": ["a", "b"]}],
            })

    def test_input_limit_is_enforced(self):
        with self.assertRaisesRegex(ValueError, "at most 16"):
            parse_circuit({
                "inputs": [f"i{index}" for index in range(17)],
                "outputs": ["y"],
                "gates": [{"out": "y", "op": "BUF", "in": ["i0"]}],
            })

    def test_svg_contains_result_labels(self):
        svg = render_svg(analyze(self.circuit))
        self.assertIn("Greedy test-vector coverage", svg)
        self.assertIn("contradiction/sa0", svg)

    def test_cli_writes_reproducible_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            first_json = Path(directory) / "first.json"
            first_svg = Path(directory) / "first.svg"
            second_json = Path(directory) / "second.json"
            second_svg = Path(directory) / "second.svg"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(EXAMPLE), "--json", str(first_json), "--svg", str(first_svg)]), 0)
                self.assertEqual(main([str(EXAMPLE), "--json", str(second_json), "--svg", str(second_svg)]), 0)
            self.assertEqual(first_json.read_bytes(), second_json.read_bytes())
            self.assertEqual(first_svg.read_bytes(), second_svg.read_bytes())

    def test_saved_report_matches_fresh_analysis(self):
        saved = json.loads((ROOT / "examples" / "report.json").read_text())
        self.assertEqual(saved, analyze(self.circuit))


if __name__ == "__main__":
    unittest.main()
