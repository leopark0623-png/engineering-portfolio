#!/usr/bin/env python3
"""Rebuild the checked-in synthetic coordination example and SVG report."""

from __future__ import annotations

import argparse
import csv
import html
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

from reference import load_devices, log_sweep, trip_time

ROOT = Path(__file__).resolve().parent


def compile_solver(destination: Path) -> None:
    subprocess.run([
        os.getenv("CXX", "g++"), "-std=c++17", "-O2", "-Wall", "-Wextra", "-Wconversion",
        "-Werror", "-pedantic", str(ROOT / "src/main.cpp"), "-o", str(destination)
    ], check=True)


def run_solver(binary: Path, config: Path) -> list[dict]:
    result = subprocess.run([
        str(binary), str(config), "500", "8000", "161", "0.30"
    ], text=True, capture_output=True, check=True)
    return list(csv.DictReader(result.stdout.splitlines()))


def write_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def report_svg(devices: list[dict], tuned: list[dict], currents: list[float], pairs: list[dict]) -> str:
    width, height = 960, 540
    left, right, top, bottom = 82, 36, 58, 70
    plot_w, plot_h = width - left - right, height - top - bottom
    times = []
    for group in (devices, tuned):
        for device in group:
            times.extend(trip_time(device, current) for current in currents if math.isfinite(trip_time(device, current)))
    y_min, y_max = 0.05, max(10.0, max(times))

    def x(current: float) -> float:
        return left + plot_w * math.log(current / currents[0]) / math.log(currents[-1] / currents[0])

    def y(seconds: float) -> float:
        return top + plot_h * (1 - math.log(seconds / y_min) / math.log(y_max / y_min))

    colors = {"Branch": "#147d72", "Feeder": "#2364aa", "Main": "#c44e2b"}
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Synthetic relay coordination curves before and after tuning">',
        '<rect width="960" height="540" fill="#f6f9fa"/>',
        '<style>text{font-family:system-ui,sans-serif;fill:#263f50}.title{font-weight:700;font-size:21px}'
        '.label{font-size:13px}.small{font-size:12px;fill:#526d7b}</style>',
        '<text x="82" y="31" class="title">RelayMargin synthetic coordination sweep</text>',
    ]
    for seconds in (0.05, 0.1, 0.3, 1, 3, 10):
        yy = y(seconds)
        parts.append(f'<path d="M{left},{yy:.2f}H{width-right}" stroke="#d4e0e5"/>')
        parts.append(f'<text x="{left-10}" y="{yy+4:.2f}" text-anchor="end" class="small">{seconds:g}s</text>')
    for current in (500, 1000, 2000, 4000, 8000):
        xx = x(current)
        parts.append(f'<path d="M{xx:.2f},{top}V{height-bottom}" stroke="#e2eaed"/>')
        parts.append(f'<text x="{xx:.2f}" y="{height-bottom+25}" text-anchor="middle" class="small">{current:g} A</text>')
    parts.append(f'<path d="M{left},{top}V{height-bottom}H{width-right}" fill="none" stroke="#78909b"/>')
    for group, dash, opacity in ((devices, "7 5", 0.42), (tuned, "", 1.0)):
        for device in group:
            points = []
            for current in currents:
                value = trip_time(device, current)
                if math.isfinite(value) and y_min <= value <= y_max:
                    points.append(f'{x(current):.2f},{y(value):.2f}')
            if points:
                parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{colors[device["name"]]}" '
                             f'stroke-width="3" stroke-dasharray="{dash}" opacity="{opacity}"/>')
    legend_x = 600
    for index, device in enumerate(tuned):
        yy = 28 + index * 19
        parts.append(f'<path d="M{legend_x},{yy}h22" stroke="{colors[device["name"]]}" stroke-width="3"/>')
        parts.append(f'<text x="{legend_x+29}" y="{yy+4}" class="small">{html.escape(device["name"])} TMS {device["tms"]:.2f}</text>')
    parts.append('<path d="M795,28h22" stroke="#546e7a" stroke-width="3" stroke-dasharray="7 5" opacity=".55"/>')
    parts.append('<text x="824" y="32" class="small">baseline</text>')
    main = next(pair for pair in pairs if pair["upstream"] == "Main")
    parts.append(f'<text x="82" y="518" class="label">Main–Feeder minimum margin: '
                 f'{float(main["baseline_min_margin_s"]):.3f} s baseline → '
                 f'{float(main["tuned_min_margin_s"]):.3f} s tuned</text>')
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    devices = load_devices(ROOT / "examples/devices.csv")
    with tempfile.TemporaryDirectory() as temporary:
        binary = Path(temporary) / "relay-margin"
        compile_solver(binary)
        pairs = run_solver(binary, ROOT / "examples/devices.csv")
    tuned = [dict(device) for device in devices]
    by_name = {row["upstream"]: float(row["tuned_tms"]) for row in pairs}
    for device in tuned:
        device["tms"] = by_name.get(device["name"], device["tms"])
    currents = log_sweep(500, 8000, 161)
    rows = []
    for current in currents:
        row = {"current_a": f"{current:.9f}"}
        for device in devices:
            row[f"baseline_{device['name'].lower()}_s"] = f"{trip_time(device, current):.9f}"
        for device in tuned:
            row[f"tuned_{device['name'].lower()}_s"] = f"{trip_time(device, current):.9f}"
        rows.append(row)
    write_csv(args.output / "curves.csv", rows)
    write_csv(args.output / "coordination.csv", pairs)
    summary = {
        "model": "synthetic radial overcurrent coordination example",
        "sweep": {"low_a": 500, "high_a": 8000, "points": 161, "required_margin_s": 0.30},
        "pairs": pairs,
        "limitations": ["not a protection study", "no CT saturation", "no breaker clearing time"],
    }
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (args.output / "report.svg").write_text(report_svg(devices, tuned, currents, pairs), encoding="utf-8")


if __name__ == "__main__":
    main()

