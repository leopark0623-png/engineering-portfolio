#!/usr/bin/env python3
"""Generate the synthetic scenario, run C++ voting and produce evidence."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"
BUILD = ROOT / "build"


def synthetic_rows():
    rows = []
    for index in range(140):
        truth = 50.0 + 8.0 * math.sin(index * 0.09)
        a = truth + (0.12 if index % 2 else -0.12)
        b = truth + (0.09 if index % 3 else -0.09)
        c = truth + (0.15 if index % 4 else -0.15)
        if index == 20:
            c += 18.0
        if 35 <= index < 75:
            b += 0.7 * (index - 34)
        if 100 <= index:
            c = 90.0
        if 122 <= index:
            a = -10.0
        rows.append((index * 0.1, truth, a, b, c))
    return rows


def write_input(path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as destination:
        writer = csv.writer(destination)
        writer.writerow(["time_s", "true_value", "sensor_a", "sensor_b", "sensor_c"])
        writer.writerows((f"{t:.1f}", f"{truth:.8f}", f"{a:.8f}", f"{b:.8f}", f"{c:.8f}") for t, truth, a, b, c in synthetic_rows())


def read_output(path: Path):
    with path.open(encoding="utf-8") as source:
        return list(csv.DictReader(source))


def first_isolation(rows, channel):
    key = f"isolated_{channel}"
    for row in rows:
        if row[key] == "true":
            return float(row["time_s"])
    return None


def metrics(rows):
    fused_errors = []
    mean_errors = []
    invalid = 0
    for row in rows:
        truth = float(row["true_value"])
        raw_mean = sum(float(row[name]) for name in ("sensor_a", "sensor_b", "sensor_c")) / 3.0
        mean_errors.append((raw_mean - truth) ** 2)
        if row["fused_valid"] == "true":
            fused_errors.append((float(row["fused"]) - truth) ** 2)
        else:
            invalid += 1
    return {
        "model": "synthetic triple-redundant industrial sensor",
        "samples": len(rows),
        "naive_mean_rmse": math.sqrt(sum(mean_errors) / len(mean_errors)),
        "valid_fused_rmse": math.sqrt(sum(fused_errors) / len(fused_errors)),
        "fused_valid_samples": len(fused_errors),
        "fail_silent_samples": invalid,
        "first_isolation_s": {name: first_isolation(rows, name) for name in "abc"},
        "single_spike_isolated": rows[20]["isolated_c"] == "true",
    }


def svg(rows, summary):
    width, height = 960, 560
    left, top, chart_w, chart_h = 65, 110, 840, 330
    y_min, y_max = -12.0, 95.0
    def points(key):
        result = []
        for index, row in enumerate(rows):
            if key == "fused" and row["fused_valid"] != "true":
                continue
            value = float(row[key])
            x = left + chart_w * index / (len(rows) - 1)
            y = top + chart_h * (y_max - value) / (y_max - y_min)
            result.append(f"{x:.2f},{y:.2f}")
        return " ".join(result)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<style>text{{font-family:Inter,Arial,sans-serif;fill:#17324d}}.title{{font-size:27px;font-weight:700}}.sub{{font-size:15px;fill:#526779}}.label{{font-size:14px}}.value{{font-size:16px;font-weight:700}}</style>
<rect width="100%" height="100%" fill="#fbfdff"/><text x="55" y="52" class="title">Synthetic redundant-sensor fault isolation</text>
<text x="55" y="80" class="sub">Median fusion with persistent disagreement, recovery and fail-silent output</text>
<rect x="{left}" y="{top}" width="{chart_w}" height="{chart_h}" fill="#f4f8fa" stroke="#cddbe2"/>
<polyline points="{points('true_value')}" fill="none" stroke="#17324d" stroke-width="3"/>
<polyline points="{points('sensor_b')}" fill="none" stroke="#c17c20" stroke-width="1.5" opacity="0.8"/>
<polyline points="{points('sensor_c')}" fill="none" stroke="#b42318" stroke-width="1.5" opacity="0.75"/>
<polyline points="{points('fused')}" fill="none" stroke="#087f73" stroke-width="3"/>
<text x="65" y="478" class="value">Naive mean RMSE {summary['naive_mean_rmse']:.2f} → valid fused RMSE {summary['valid_fused_rmse']:.2f}</text>
<text x="65" y="508" class="sub">Sensor B drift isolates at {summary['first_isolation_s']['b']:.1f} s; sensor C fault at {summary['first_isolation_s']['c']:.1f} s; {summary['fail_silent_samples']} samples are withheld after redundancy is lost.</text>
<text x="65" y="538" class="sub">Synthetic data only. No physical sensor, process or safety-certified controller was tested.</text>
</svg>\n'''


def build() -> Path:
    BUILD.mkdir(exist_ok=True)
    binary = BUILD / "sensor_vote"
    subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror", str(ROOT / "src" / "sensor_vote.cpp"), "-o", str(binary)], check=True)
    return binary


def generate() -> dict:
    EXAMPLES.mkdir(exist_ok=True)
    input_path = EXAMPLES / "synthetic.csv"
    output_path = EXAMPLES / "result.csv"
    write_input(input_path)
    binary = build()
    subprocess.run([str(binary), str(input_path), str(output_path)], check=True)
    rows = read_output(output_path)
    summary = metrics(rows)
    (EXAMPLES / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (EXAMPLES / "report.svg").write_text(svg(rows, summary), encoding="utf-8")
    return summary


def main() -> int:
    summary = generate()
    tests = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT, check=False)
    if tests.returncode:
        return tests.returncode
    print(f"verified RMSE {summary['naive_mean_rmse']:.3f} -> {summary['valid_fused_rmse']:.3f}; fail-silent samples {summary['fail_silent_samples']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
