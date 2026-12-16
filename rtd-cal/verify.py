#!/usr/bin/env python3
"""Build deterministic RTD corners and cross-check Python with C++17."""

from __future__ import annotations

import csv
import itertools
import json
import shutil
import subprocess
from pathlib import Path

from rtd_cal import MeasurementCase, NOMINAL_CURRENT_A, NOMINAL_GAIN, measure


ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"
BUILD = ROOT / "build"
TEMPERATURES = (-100.0, 0.0, 100.0, 300.0, 600.0)


def cases() -> list[tuple[str, MeasurementCase, str]]:
    result: list[tuple[str, MeasurementCase, str]] = []
    for temperature in TEMPERATURES:
        result.append((f"nominal_{temperature:+.0f}", MeasurementCase(temperature, 1.0, 1.0, 1.0), "nominal"))
        for signs in itertools.product((-1, 1), repeat=6):
            mismatch, current, gain, reference, total_offset, lead_offset = signs
            result.append((
                f"corner_{temperature:+.0f}_{''.join('p' if value > 0 else 'm' for value in signs)}",
                MeasurementCase(
                    temperature,
                    1.0 + mismatch * 0.025,
                    1.0 - mismatch * 0.025,
                    1.0,
                    NOMINAL_CURRENT_A * (1 + current * 0.001),
                    NOMINAL_GAIN * (1 + gain * 0.0005),
                    2.5 * (1 + reference * 0.0002),
                    total_offset * 0.5,
                    lead_offset * 0.5,
                ),
                "corner",
            ))
    return result


def compile_reference() -> Path:
    compiler = shutil.which("g++")
    if compiler is None: raise RuntimeError("g++ is required")
    BUILD.mkdir(exist_ok=True)
    binary = BUILD / "reference"
    subprocess.run([compiler, "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
                    str(ROOT / "src" / "reference.cpp"), "-o", str(binary)], check=True)
    return binary


def write_svg(rows: list[dict[str, object]]) -> None:
    aggregate = []
    for temperature in TEMPERATURES:
        selected = [row for row in rows if row["kind"] == "corner" and row["truth_c"] == temperature]
        worst_comp = max(abs(float(row["compensated_error_c"])) for row in selected)
        nominal = next(row for row in rows if row["kind"] == "nominal" and row["truth_c"] == temperature)
        uncomp = abs(float(nominal["uncompensated_error_c"]))
        aggregate.append((temperature, worst_comp, uncomp))
    maximum = max(value for _, comp, uncomp in aggregate for value in (comp, uncomp))
    bars = []
    for index, (temperature, compensated, uncompensated) in enumerate(aggregate):
        y = 105 + index * 52
        comp_width = 470 * compensated / maximum
        uncomp_width = 470 * uncompensated / maximum
        bars.append(f'<text x="32" y="{y+18}" font-family="sans-serif" font-size="13" fill="#1f2937">{temperature:+.0f} °C</text>')
        bars.append(f'<rect x="105" y="{y}" width="{max(comp_width,2):.1f}" height="14" fill="#15803d"/>')
        bars.append(f'<rect x="105" y="{y+19}" width="{max(uncomp_width,2):.1f}" height="14" fill="#b91c1c"/>')
        bars.append(f'<text x="{120+max(comp_width,2):.1f}" y="{y+12}" font-family="sans-serif" font-size="11" fill="#166534">corner ±{compensated:.3f} °C</text>')
        bars.append(f'<text x="{120+max(uncomp_width,2):.1f}" y="{y+31}" font-family="sans-serif" font-size="11" fill="#991b1b">uncompensated {uncompensated:.3f} °C</text>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="410" viewBox="0 0 900 410">
<rect width="900" height="410" fill="#f8fafc"/>
<text x="32" y="42" font-family="sans-serif" font-size="25" font-weight="700" fill="#111827">RTD Cal three-wire compensation</text>
<text x="32" y="70" font-family="sans-serif" font-size="13" fill="#4b5563">Green: worst deterministic compensated corner · Red: nominal uncompensated lead error</text>
{''.join(bars)}
<text x="32" y="392" font-family="sans-serif" font-size="12" fill="#64748b">Synthetic PT100 and ADC model; no physical sensor measurements.</text>
</svg>'''
    (EXAMPLES / "report.svg").write_text(svg, encoding="utf-8")


def main() -> None:
    EXAMPLES.mkdir(exist_ok=True)
    vectors = cases()
    vector_path = EXAMPLES / "vectors.csv"
    fields = ["id", "temperature_c", "lead_high_ohm", "lead_sense_ohm", "lead_return_ohm",
              "current_a", "gain", "vref_v", "offset_total_lsb", "offset_lead_lsb"]
    with vector_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle); writer.writerow(fields)
        for identifier, case, _ in vectors:
            writer.writerow([identifier, case.temperature_c, case.lead_high_ohm, case.lead_sense_ohm,
                             case.lead_return_ohm, case.current_a, case.gain, case.vref_v,
                             case.offset_total_lsb, case.offset_lead_lsb])

    binary = compile_reference()
    cpp = subprocess.run([str(binary), str(vector_path)], check=True, text=True, capture_output=True)
    cpp_rows = {row["id"]: row for row in csv.DictReader(cpp.stdout.splitlines())}
    rows = []
    mismatches = []
    for identifier, case, kind in vectors:
        result = measure(case)
        reference = cpp_rows[identifier]
        if result.status != reference["status"] or result.total_code != int(reference["total_code"]) or result.lead_code != int(reference["lead_code"]):
            mismatches.append(identifier)
        if result.status == "ok":
            numeric = ((result.resistance_ohm, "resistance_ohm"), (result.temperature_c, "temperature_c"),
                       (result.uncompensated_temperature_c, "uncompensated_temperature_c"))
            if any(abs(float(value) - float(reference[key])) > 1e-9 for value, key in numeric):
                mismatches.append(identifier)
            rows.append({
                "id": identifier, "kind": kind, "truth_c": case.temperature_c,
                "estimated_c": result.temperature_c,
                "compensated_error_c": float(result.temperature_c) - case.temperature_c,
                "uncompensated_error_c": float(result.uncompensated_temperature_c) - case.temperature_c,
                "total_code": result.total_code, "lead_code": result.lead_code,
            })

    with (EXAMPLES / "results.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    nominal = [row for row in rows if row["kind"] == "nominal"]
    corners = [row for row in rows if row["kind"] == "corner"]
    summary = {
        "model": "synthetic PT100 three-wire and 16-bit ADC",
        "vector_count": len(vectors),
        "python_cpp_matches": len(vectors) - len(set(mismatches)),
        "max_nominal_compensated_error_c": max(abs(float(row["compensated_error_c"])) for row in nominal),
        "max_nominal_uncompensated_error_c": max(abs(float(row["uncompensated_error_c"])) for row in nominal),
        "max_corner_compensated_error_c": max(abs(float(row["compensated_error_c"])) for row in corners),
        "mismatches": sorted(set(mismatches)),
        "data": "synthetic model, no physical measurements",
    }
    (EXAMPLES / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_svg(rows)
    if mismatches: raise SystemExit(f"cross-check mismatches: {sorted(set(mismatches))[:5]}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

