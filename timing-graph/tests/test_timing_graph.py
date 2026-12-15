import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from timing_graph import TimingError, analyze, report_csv, report_svg


def load_model():
    return json.loads((ROOT / "examples/pipeline.json").read_text())


def node(model, name):
    return next(item for item in model["nodes"] if item["id"] == name)


def exhaustive_arrivals(model, endpoint):
    """Independent exhaustive reference for the small synthetic fixture."""
    nodes = {item["id"]: item for item in model["nodes"]}
    outgoing = {name: [] for name in nodes}
    for edge in model["edges"]:
        outgoing[edge["from"]].append(edge)
    found = []

    def visit(name, minimum, maximum, path):
        if name == endpoint:
            found.append((minimum, maximum, path))
            return
        for edge in outgoing[name]:
            target = nodes[edge["to"]]
            if target["kind"] == "register" and edge["to"] != endpoint:
                continue
            dmin = edge.get("delay_min_ns", 0)
            dmax = edge.get("delay_max_ns", 0)
            if target["kind"] == "gate":
                dmin += target["delay_min_ns"]
                dmax += target["delay_max_ns"]
            visit(edge["to"], minimum + dmin, maximum + dmax, path + [edge["to"]])

    for name, item in nodes.items():
        if name == endpoint:
            continue
        if item["kind"] == "input":
            visit(name, item["arrival_min_ns"], item["arrival_max_ns"], [name])
        elif item["kind"] == "register":
            skew = item.get("clock_skew_ns", 0)
            visit(name, skew + item["clock_to_q_min_ns"], skew + item["clock_to_q_max_ns"], [name])
    return min(found, key=lambda x: x[0]), max(found, key=lambda x: x[1])


class AnalysisTests(unittest.TestCase):
    def test_nominal_model_passes(self):
        report = analyze(load_model())
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["node_count"], 8)
        self.assertEqual(report["edge_count"], 7)
        self.assertEqual(report["endpoint_count"], 2)

    def test_expected_worst_slacks(self):
        report = analyze(load_model())
        self.assertEqual(report["worst_setup_slack_ns"], 0.26)
        self.assertEqual(report["worst_hold_slack_ns"], 0.1)
        self.assertEqual(report["worst_setup_endpoint"], "dst_reg")
        self.assertEqual(report["worst_hold_endpoint"], "dst_reg")

    def test_setup_critical_path(self):
        endpoint = analyze(load_model())["endpoints"][0]
        self.assertEqual(endpoint["setup_path"], ["src_reg", "decode", "add0", "select", "dst_reg"])

    def test_hold_critical_path_uses_input(self):
        endpoint = analyze(load_model())["endpoints"][0]
        self.assertEqual(endpoint["hold_path"], ["cfg", "select", "dst_reg"])

    def test_independent_exhaustive_reference(self):
        model = load_model()
        report = {row["endpoint"]: row for row in analyze(model)["endpoints"]}
        for endpoint in report:
            earliest, latest = exhaustive_arrivals(model, endpoint)
            self.assertAlmostEqual(earliest[0], report[endpoint]["hold_arrival_ns"])
            self.assertAlmostEqual(latest[1], report[endpoint]["setup_arrival_ns"])

    def test_setup_violation(self):
        model = load_model()
        node(model, "add0")["delay_max_ns"] += 0.4
        report = analyze(model)
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["worst_setup_slack_ns"], -0.14)

    def test_hold_violation(self):
        model = load_model()
        node(model, "dst_reg")["hold_ns"] = 0.25
        report = analyze(model)
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["worst_hold_slack_ns"], -0.08)

    def test_zero_setup_slack_passes_boundary(self):
        model = load_model()
        node(model, "dst_reg")["setup_ns"] += 0.26
        report = analyze(model)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["worst_setup_slack_ns"], 0.0)

    def test_negative_capture_skew_is_supported(self):
        model = load_model()
        node(model, "dst_reg")["clock_skew_ns"] = -0.05
        report = analyze(model)
        self.assertEqual(report["worst_setup_slack_ns"], 0.16)
        self.assertEqual(report["worst_hold_slack_ns"], 0.2)

    def test_faster_parallel_path_changes_hold_only(self):
        model = load_model()
        node(model, "cfg")["arrival_min_ns"] = 0.0
        node(model, "cfg")["arrival_max_ns"] = 0.22
        report = analyze(model)
        self.assertEqual(report["worst_setup_slack_ns"], 0.26)
        self.assertEqual(report["worst_hold_slack_ns"], 0.02)


class ValidationTests(unittest.TestCase):
    def assert_bad(self, model, phrase):
        with self.assertRaisesRegex(TimingError, phrase):
            analyze(model)

    def test_cycle_rejected(self):
        model = load_model()
        model["edges"].append({"from": "select", "to": "decode"})
        self.assert_bad(model, "cycle")

    def test_unknown_node_rejected(self):
        model = load_model()
        model["edges"].append({"from": "missing", "to": "decode"})
        self.assert_bad(model, "unknown node")

    def test_duplicate_node_rejected(self):
        model = load_model()
        model["nodes"].append(copy.deepcopy(model["nodes"][0]))
        self.assert_bad(model, "unique")

    def test_duplicate_edge_rejected(self):
        model = load_model()
        model["edges"].append(copy.deepcopy(model["edges"][0]))
        self.assert_bad(model, "duplicate edge")

    def test_negative_delay_rejected(self):
        model = load_model()
        node(model, "decode")["delay_min_ns"] = -0.1
        self.assert_bad(model, "non-negative")

    def test_inverted_delay_range_rejected(self):
        model = load_model()
        node(model, "decode")["delay_min_ns"] = 0.5
        self.assert_bad(model, "minimum delay exceeds")

    def test_floating_gate_rejected(self):
        model = load_model()
        model["nodes"].append({"id": "floating", "kind": "gate", "delay_min_ns": 0.1, "delay_max_ns": 0.2})
        self.assert_bad(model, "not reachable")

    def test_no_endpoint_rejected(self):
        model = {"clock_period_ns": 1, "nodes": [{"id": "a", "kind": "input", "arrival_min_ns": 0, "arrival_max_ns": 0}], "edges": []}
        self.assert_bad(model, "no constrained endpoint")

    def test_output_cannot_drive_logic(self):
        model = load_model()
        model["edges"].append({"from": "status_out", "to": "select"})
        self.assert_bad(model, "illegal edge")


class OutputTests(unittest.TestCase):
    def test_csv_has_one_row_per_endpoint(self):
        text = report_csv(analyze(load_model()))
        self.assertEqual(len(text.strip().splitlines()), 3)
        self.assertIn("setup_slack_ns", text.splitlines()[0])

    def test_svg_marks_negative_slack(self):
        model = load_model()
        node(model, "add0")["delay_max_ns"] += 0.4
        svg = report_svg(analyze(model))
        self.assertIn('class="bad"', svg)
        self.assertIn('setup -0.140 ns', svg)

    def test_cli_writes_three_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            command = [sys.executable, str(ROOT / "timing_graph.py"), str(ROOT / "examples/pipeline.json"), "--json", str(out / "r.json"), "--csv", str(out / "r.csv"), "--svg", str(out / "r.svg")]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads((out / "r.json").read_text())["status"], "PASS")
            self.assertTrue((out / "r.csv").read_text().startswith("endpoint,"))
            self.assertTrue((out / "r.svg").read_text().startswith("<svg"))

    def test_cli_returns_two_for_bad_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("{")
            result = subprocess.run([sys.executable, str(ROOT / "timing_graph.py"), str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("timing-graph:", result.stderr)


if __name__ == "__main__":
    unittest.main()
