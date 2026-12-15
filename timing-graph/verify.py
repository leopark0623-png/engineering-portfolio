#!/usr/bin/env python3
"""Regenerate the example and compare it with checked-in reports."""

import json
from pathlib import Path

from timing_graph import analyze, report_csv, report_svg

ROOT = Path(__file__).resolve().parent
model = json.loads((ROOT / "examples/pipeline.json").read_text())
report = analyze(model)
expected = json.loads((ROOT / "examples/report.json").read_text())
assert report == expected
assert report_csv(report) == (ROOT / "examples/report.csv").read_text()
assert report_svg(report) == (ROOT / "examples/report.svg").read_text()
assert report["status"] == "PASS"
assert report["worst_setup_endpoint"] == "dst_reg"
assert report["worst_setup_slack_ns"] == 0.26
assert report["worst_hold_endpoint"] == "dst_reg"
assert report["worst_hold_slack_ns"] == 0.1
print("Verified checked-in JSON, CSV and SVG reports against the analyzer.")
