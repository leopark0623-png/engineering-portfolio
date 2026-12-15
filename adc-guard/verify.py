#!/usr/bin/env python3
"""Rebuild ADC Guard in a temporary directory and verify saved examples."""

import csv
import subprocess
import tempfile
from pathlib import Path

import reference

ROOT = Path(__file__).resolve().parent

with tempfile.TemporaryDirectory() as directory:
    out = Path(directory)
    binary = out / "adc_guard"
    subprocess.run(
        ["g++", "-std=c++20", "-O2", "-Wall", "-Wextra", "-Werror",
         str(ROOT / "src/adc_guard.cpp"), str(ROOT / "src/main.cpp"),
         "-o", str(binary)], check=True)
    generated_input = out / "synthetic.csv"
    reference.make_example(generated_input)
    result = subprocess.run([binary, generated_input], capture_output=True,
                            text=True, check=True)
    generated_report = out / "report.csv"
    generated_report.write_text(result.stdout)
    generated_svg = out / "report.svg"
    reference.plot(generated_report, generated_svg)
    assert generated_input.read_text() == (ROOT / "examples/synthetic.csv").read_text()
    assert generated_report.read_text() == (ROOT / "examples/report.csv").read_text()
    assert generated_svg.read_text() == (ROOT / "examples/report.svg").read_text()
    rows = list(csv.DictReader(result.stdout.splitlines()))
    assert len(rows) == 29
    assert sum(row["status"] == "STEP" for row in rows) == 2
    assert sum(row["status"] == "RAIL" for row in rows) == 2
    print("Verified 29 synthetic samples, saved CSV output and SVG report.")
