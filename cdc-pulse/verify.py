#!/usr/bin/env python3
"""Cross-check two implementations and regenerate deterministic artifacts."""

import csv
import json
import subprocess
from pathlib import Path

from model import Scenario, simulate

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
EXAMPLES = ROOT / "examples"
BINARY = BUILD / "cdc_model"


def compile_cpp() -> None:
    BUILD.mkdir(exist_ok=True)
    subprocess.run([
        "g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
        str(ROOT / "src" / "cdc_pulse_model.cpp"), "-o", str(BINARY),
    ], check=True)


def cpp_result(s: Scenario) -> dict[str, int]:
    result = subprocess.run([
        str(BINARY), str(s.event_count), str(s.gap_cycles),
        str(s.start_phase_ns),
    ], check=True, text=True, capture_output=True)
    values = [int(value) for value in result.stdout.strip().split(",")]
    return dict(zip(("sent", "received", "lost", "separation_ns"), values))


def make_svg(rows: list[dict[str, int]]) -> str:
    width, height = 760, 390
    left, top, plot_w, plot_h = 70, 45, 630, 270
    by_gap: dict[int, list[int]] = {}
    for row in rows:
        by_gap.setdefault(row["gap_cycles"], []).append(row["received"])
    points = []
    max_gap = max(by_gap)
    count = rows[0]["sent"]
    for gap, received in sorted(by_gap.items()):
        x = left + gap / max_gap * plot_w
        y = top + (1 - min(received) / count) * plot_h
        points.append(f"{x:.1f},{y:.1f}")
    grid = []
    for fraction in (0, .25, .5, .75, 1):
        y = top + (1 - fraction) * plot_h
        grid.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left+plot_w}" y2="{y:.1f}" class="grid"/>')
        grid.append(f'<text x="{left-12}" y="{y+5:.1f}" text-anchor="end">{fraction:.0%}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<style>text{{font:14px system-ui;fill:#173b3b}}.title{{font-size:21px;font-weight:700}}.grid{{stroke:#d8e5e2}}.axis{{stroke:#173b3b;stroke-width:1.5}}.line{{fill:none;stroke:#087f6b;stroke-width:4}}.note{{font-size:12px;fill:#4d6767}}</style>
<rect width="100%" height="100%" fill="#f7faf9"/><text class="title" x="70" y="28">Worst-case event capture across clock phase</text>
{''.join(grid)}<line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}"/><line class="axis" x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}"/>
<polyline class="line" points="{' '.join(points)}"/><text x="385" y="365" text-anchor="middle">Idle source cycles between one-cycle pulses</text><text transform="translate(18 185) rotate(-90)" text-anchor="middle">Minimum capture ratio</text>
<text class="note" x="700" y="337" text-anchor="end">32 events · 20 phase offsets · synthetic timing model</text></svg>'''


def run() -> dict[str, int]:
    compile_cpp()
    EXAMPLES.mkdir(exist_ok=True)
    rows = []
    for gap in range(13):
        for phase in range(20):
            scenario = Scenario(32, gap, phase)
            py = simulate(scenario)
            cpp = cpp_result(scenario)
            if py != cpp:
                raise AssertionError(f"model disagreement: {scenario}: {py} != {cpp}")
            rows.append({"gap_cycles": gap, "start_phase_ns": phase, **py})

    with (EXAMPLES / "sweep.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    guaranteed_gap = next(gap for gap in range(13)
                          if all(row["lost"] == 0 for row in rows
                                 if row["gap_cycles"] == gap))
    summary = {
        "scenario_count": len(rows),
        "model_mismatches": 0,
        "events_per_scenario": 32,
        "guaranteed_gap_cycles": guaranteed_gap,
        "guaranteed_separation_ns": (guaranteed_gap + 2) * 6,
        "fastest_case_min_received": min(row["received"] for row in rows
                                          if row["gap_cycles"] == 0),
        "data_kind": "synthetic timing model",
    }
    (EXAMPLES / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (EXAMPLES / "report.svg").write_text(make_svg(rows))
    return summary


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
