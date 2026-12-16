#!/usr/bin/env python3
"""Generate circuits, compare independent solvers, and record scaling."""

from __future__ import annotations

import csv
import json
import math
import shutil
import subprocess
from pathlib import Path

from mna_bench import load_netlist, solve


ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"
NETLISTS = EXAMPLES / "netlists"
BUILD = ROOT / "build"


FIXED = {
    "divider": "V1 in 0 12\nR1 in out 1000\nR2 out 0 2000\n",
    "current": "I1 0 n 0.002\nR1 n 0 1000\n",
    "bridge": "V1 in 0 10\nR1 in a 1000\nR2 a 0 2000\nR3 in b 1500\nR4 b 0 1500\nR5 a b 5000\n",
    "supernode": "V1 left 0 5\nV2 right left 2\nR1 right 0 1000\n",
}


def ladder(section_count: int) -> str:
    lines = ["V1 n0 0 5"]
    for index in range(1, section_count + 1):
        lines.append(f"Rseries{index} n{index-1} n{index} 1000")
        lines.append(f"Rshunt{index} n{index} 0 10000")
    return "\n".join(lines) + "\n"


def write_netlists() -> None:
    NETLISTS.mkdir(parents=True, exist_ok=True)
    for name, text in FIXED.items():
        (NETLISTS / f"{name}.cir").write_text(text, encoding="utf-8")
    for size in (10, 20, 40, 80):
        (NETLISTS / f"ladder_{size}.cir").write_text(ladder(size), encoding="utf-8")
    (NETLISTS / "singular.cir").write_text("R1 floating_a floating_b 1000\n", encoding="utf-8")


def compile_reference() -> Path:
    compiler = shutil.which("g++")
    if compiler is None:
        raise RuntimeError("g++ is required")
    BUILD.mkdir(exist_ok=True)
    binary = BUILD / "reference"
    subprocess.run([compiler, "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
                    str(ROOT / "src" / "reference.cpp"), "-o", str(binary)], check=True)
    return binary


def cpp_solve(binary: Path, path: Path) -> dict[str, object]:
    result = subprocess.run([str(binary), str(path)], check=True, text=True, capture_output=True)
    output: dict[str, object] = {}
    for line in result.stdout.strip().splitlines():
        key, value = line.split("=", 1)
        output[key] = int(value) if key == "elimination_updates" else float(value)
    return output


def write_svg(rows: list[dict[str, object]]) -> None:
    scale = [row for row in rows if str(row["case"]).startswith("ladder")]
    max_ops = max(int(row["updates"]) for row in scale)
    bars = []
    for index, row in enumerate(scale):
        y = 110 + index * 58
        width = 520 * math.log10(int(row["updates"]) + 1) / math.log10(max_ops + 1)
        bars.append(f'<text x="38" y="{y+20}" font-family="sans-serif" font-size="14" fill="#1f2937">{row["variables"]} variables</text>')
        bars.append(f'<rect x="170" y="{y}" width="{width:.1f}" height="28" rx="5" fill="#2563eb"/>')
        bars.append(f'<text x="{180+width:.1f}" y="{y+20}" font-family="sans-serif" font-size="13" fill="#374151">{row["updates"]:,} updates</text>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="860" height="390" viewBox="0 0 860 390">
<rect width="860" height="390" fill="#f8fafc"/>
<text x="38" y="44" font-family="sans-serif" font-size="25" font-weight="700" fill="#111827">MNA Bench dense-solver scaling</text>
<text x="38" y="74" font-family="sans-serif" font-size="13" fill="#4b5563">Deterministic elimination/back-substitution update count · logarithmic bar length</text>
{''.join(bars)}
<text x="38" y="365" font-family="sans-serif" font-size="12" fill="#64748b">Synthetic resistor ladders; counts are algorithm operations, not hardware measurements.</text>
</svg>'''
    (EXAMPLES / "report.svg").write_text(svg, encoding="utf-8")


def main() -> None:
    write_netlists()
    binary = compile_reference()
    rows: list[dict[str, object]] = []
    fixed_solutions: dict[str, dict[str, float]] = {}
    mismatches: list[str] = []
    for path in sorted(NETLISTS.glob("*.cir")):
        if path.name == "singular.cir":
            python_rejected = cpp_rejected = False
            try:
                solve(load_netlist(path))
            except ValueError:
                python_rejected = True
            result = subprocess.run([str(binary), str(path)], text=True, capture_output=True)
            cpp_rejected = result.returncode != 0
            if not (python_rejected and cpp_rejected):
                mismatches.append(path.stem)
            continue
        python = solve(load_netlist(path))
        if path.stem in FIXED:
            fixed_solutions[path.stem] = python.values
        cpp = cpp_solve(binary, path)
        differences = [abs(value - float(cpp[label])) for label, value in python.values.items()]
        maximum_difference = max(differences, default=0.0)
        if maximum_difference > 1e-9 or int(cpp["elimination_updates"]) != python.elimination_updates:
            mismatches.append(path.stem)
        rows.append({
            "case": path.stem,
            "variables": len(python.values),
            "updates": python.elimination_updates,
            "max_python_cpp_difference": maximum_difference,
            "python_residual_inf": python.residual_inf,
            "cpp_residual_inf": float(cpp["residual_inf"]),
        })

    with (EXAMPLES / "results.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (EXAMPLES / "solutions.json").write_text(
        json.dumps(fixed_solutions, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    summary = {
        "data": "synthetic DC netlists",
        "solved_cases": len(rows),
        "singular_cases_rejected_by_both": 1,
        "python_cpp_matches": len(rows) - len(mismatches),
        "max_python_cpp_difference": max(float(row["max_python_cpp_difference"]) for row in rows),
        "max_residual_inf": max(max(float(row["python_residual_inf"]), float(row["cpp_residual_inf"])) for row in rows),
        "largest_case_variables": max(int(row["variables"]) for row in rows),
        "largest_case_updates": max(int(row["updates"]) for row in rows),
        "mismatches": mismatches,
    }
    (EXAMPLES / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_svg(rows)
    if mismatches:
        raise SystemExit(f"cross-check mismatches: {mismatches}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

