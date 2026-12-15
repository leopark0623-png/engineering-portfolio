#!/usr/bin/env python3
"""Independent reference and synthetic example generator for ADC Guard."""

from __future__ import annotations

import csv
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def ideal_mv(code: int, full_scale: int = 4095, vref_mv: int = 3300) -> float:
    return code * vref_mv / full_scale


def make_example(path: Path) -> list[int]:
    codes = [round(620 + 15 * i + 4 * math.sin(i * 0.7)) for i in range(20)]
    codes += [1500, 1520, 1535, 4095, 4095, 4095, 4095, 2200, 2210]
    path.write_text("code\n" + "\n".join(map(str, codes)) + "\n")
    return codes


def plot(report_path: Path, output_path: Path) -> None:
    rows = list(csv.DictReader(report_path.open()))
    values = [int(row["filtered_mv"]) for row in rows]
    width, height, left, top = 920, 360, 70, 42
    xscale = (width - left - 35) / max(1, len(rows) - 1)
    yscale = (height - top - 55) / 3300
    points = " ".join(f"{left+i*xscale:.1f},{height-45-v*yscale:.1f}" for i, v in enumerate(values))
    flags = [(i, row["status"]) for i, row in enumerate(rows) if row["status"] != "OK"]
    markers = "\n".join(
        f'<circle cx="{left+i*xscale:.1f}" cy="{height-45-values[i]*yscale:.1f}" r="5" fill="#c92a2a"><title>{status}</title></circle>'
        for i, status in flags
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<rect width="100%" height="100%" fill="#f7faf9"/>
<style>text{{font:14px system-ui,sans-serif;fill:#163c3e}}.title{{font-size:20px;font-weight:700}}.axis{{stroke:#71908d}}.signal{{fill:none;stroke:#087f5b;stroke-width:3}}</style>
<text class="title" x="24" y="28">Synthetic ADC conversion and diagnostics</text>
<line class="axis" x1="{left}" y1="{height-45}" x2="{width-25}" y2="{height-45}"/>
<line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{height-45}"/>
<text x="18" y="{top+5}">3300 mV</text><text x="37" y="{height-40}">0</text>
<text x="{width-160}" y="{height-15}">sample index</text>
<polyline class="signal" points="{points}"/>
{markers}
<text x="{left+15}" y="{top+25}" fill="#c92a2a">Red markers indicate STEP or RAIL diagnostics</text>
</svg>
"""
    output_path.write_text(svg)


def main() -> int:
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    example = ROOT / "examples" / "synthetic.csv"
    make_example(example)
    binary = build / "adc_guard"
    subprocess.run(
        ["g++", "-std=c++20", "-O2", "-Wall", "-Wextra", "-Werror",
         str(ROOT / "src/adc_guard.cpp"), str(ROOT / "src/main.cpp"), "-o", str(binary)],
        check=True,
    )
    report = ROOT / "examples" / "report.csv"
    with report.open("w") as output:
        subprocess.run([binary, example], stdout=output, check=True)
    plot(report, ROOT / "examples" / "report.svg")
    print(f"Generated {report.relative_to(ROOT)} and examples/report.svg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
