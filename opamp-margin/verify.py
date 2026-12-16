#!/usr/bin/env python3
"""Cross-check loop margins and regenerate the component sweep."""
import csv
import json
import subprocess
from pathlib import Path
from margin import margin

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
EXAMPLES = ROOT / "examples"
BINARY = BUILD / "reference"
CAPACITANCES_NF = [0, 10, 47, 68, 100, 220]
RESISTORS_OHM = [0, 2.2, 4.7, 10, 22, 47, 100]

def compile_reference():
    BUILD.mkdir(exist_ok=True)
    subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
                    str(ROOT / "src" / "reference.cpp"), "-o", str(BINARY)],
                   check=True)

def cpp_margin(capacitance_nf, resistance):
    result = subprocess.run([str(BINARY), str(capacitance_nf), str(resistance)],
                            text=True, capture_output=True, check=True)
    values = [float(value) for value in result.stdout.strip().split(",")]
    return dict(zip(("crossover_hz", "phase_margin_deg", "load_side_pole_hz"),
                    values))

def make_svg(rows):
    width, height = 800, 450
    left, top, plot_w, plot_h = 70, 50, 650, 290
    colors = ["#173b3b", "#087f6b", "#2b6cb0", "#7b61a8", "#d97706", "#c2413b"]
    lines = []
    legends = []
    for series, capacitance in enumerate(CAPACITANCES_NF):
        selected = [row for row in rows if row["capacitance_nf"] == capacitance]
        points = []
        for row in selected:
            x = left + row["isolation_ohm"] / 100 * plot_w
            y = top + (100 - row["phase_margin_deg"]) / 100 * plot_h
            points.append(f"{x:.1f},{y:.1f}")
        lines.append(f'<polyline fill="none" stroke="{colors[series]}" stroke-width="3" points="{" ".join(points)}"/>')
        lx = left + (series % 3) * 210
        ly = 380 + (series // 3) * 24
        legends.append(f'<line x1="{lx}" y1="{ly-5}" x2="{lx+25}" y2="{ly-5}" stroke="{colors[series]}" stroke-width="4"/><text x="{lx+32}" y="{ly}">{capacitance} nF</text>')
    grid = []
    for phase in (0, 20, 40, 60, 80, 100):
        y = top + (100 - phase) / 100 * plot_h
        grid.append(f'<line x1="{left}" y1="{y}" x2="{left+plot_w}" y2="{y}" stroke="#dce7e4"/><text x="{left-10}" y="{y+5}" text-anchor="end">{phase}°</text>')
    target_y = top + (100 - 60) / 100 * plot_h
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><style>text{{font:14px system-ui;fill:#173b3b}}.title{{font-size:22px;font-weight:700}}.note{{font-size:12px;fill:#526b6b}}</style><rect width="100%" height="100%" fill="#f8faf9"/><text class="title" x="70" y="28">Output isolation resistance versus phase margin</text>{''.join(grid)}<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#173b3b"/><line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}" stroke="#173b3b"/><line x1="{left}" y1="{target_y}" x2="{left+plot_w}" y2="{target_y}" stroke="#555" stroke-dasharray="7 5"/><text class="note" x="{left+plot_w-4}" y="{target_y-6}" text-anchor="end">60° design target</text>{''.join(lines)}<text x="395" y="435" text-anchor="middle">Isolation resistance (ohm)</text><text transform="translate(20 195) rotate(-90)" text-anchor="middle">Phase margin</text>{''.join(legends)}</svg>'''

def verify():
    compile_reference()
    EXAMPLES.mkdir(exist_ok=True)
    rows = []
    for capacitance_nf in CAPACITANCES_NF:
        for resistance in RESISTORS_OHM:
            python = margin(capacitance_nf * 1e-9, resistance)
            cpp = cpp_margin(capacitance_nf, resistance)
            frequency_error = abs(python["crossover_hz"] - cpp["crossover_hz"]) / python["crossover_hz"]
            phase_error = abs(python["phase_margin_deg"] - cpp["phase_margin_deg"])
            if frequency_error > 2e-5 or phase_error > 0.002:
                raise AssertionError("independent solvers disagree")
            rows.append({"capacitance_nf": capacitance_nf,
                         "isolation_ohm": resistance, **python,
                         "frequency_relative_error": frequency_error,
                         "phase_error_deg": phase_error})
    with (EXAMPLES / "sweep.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    heavy = [row for row in rows if row["capacitance_nf"] == 100]
    selected = next(row for row in heavy if row["phase_margin_deg"] >= 60)
    baseline = heavy[0]
    summary = {
        "cases": len(rows), "solver_mismatches": 0,
        "max_frequency_relative_error": max(row["frequency_relative_error"] for row in rows),
        "max_phase_error_deg": max(row["phase_error_deg"] for row in rows),
        "heavy_load_nf": 100,
        "baseline_phase_margin_deg": round(baseline["phase_margin_deg"], 3),
        "selected_isolation_ohm": selected["isolation_ohm"],
        "selected_phase_margin_deg": round(selected["phase_margin_deg"], 3),
        "selected_crossover_hz": round(selected["crossover_hz"], 1),
        "selected_load_side_pole_hz": round(selected["load_side_pole_hz"], 1),
        "data_kind": "analytical small-signal model",
    }
    (EXAMPLES / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (EXAMPLES / "report.svg").write_text(make_svg(rows))
    return summary

if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
