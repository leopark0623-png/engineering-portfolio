#!/usr/bin/env python3
"""Generate synthetic vibration cases and cross-check Python/C++ estimators."""
import csv
import json
import subprocess
from pathlib import Path
import numpy as np
from spin import estimate, generate

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
EXAMPLES = ROOT / "examples"
BINARY = BUILD / "reference"
SAMPLE_RATE = 1000.0
CASES = [
    ("coherent", 30.0, 1.0, 0.20, 0.02, 11),
    ("noncoherent", 29.37, 1.0, 0.30, 0.05, 22),
    ("harmonic_dominant", 41.2, 0.70, 1.00, 0.05, 33),
    ("low_snr", 17.8, 0.30, 0.12, 0.20, 44),
    ("upper_range", 96.4, 1.0, 0.30, 0.08, 55),
    ("lower_range", 5.5, 1.0, 0.20, 0.05, 66),
]

def compile_reference():
    BUILD.mkdir(exist_ok=True)
    subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
                    str(ROOT / "src" / "reference.cpp"), "-o", str(BINARY)],
                   check=True)

def cpp_estimate(samples, name):
    path = BUILD / f"{name}.txt"
    np.savetxt(path, samples, fmt="%.17g")
    result = subprocess.run([str(BINARY), str(SAMPLE_RATE), str(path)],
                            text=True, capture_output=True, check=True)
    frequency, rpm, confidence = map(float, result.stdout.strip().split(","))
    return {"frequency_hz": frequency, "rpm": rpm, "confidence": confidence}

def make_svg(rows):
    width, height = 820, 420
    left, top, plot_w, plot_h = 75, 50, 670, 270
    max_error = 0.10
    bars = []
    for index, row in enumerate(rows):
        slot = plot_w / len(rows)
        x = left + index * slot + slot * 0.2
        bar_w = slot * 0.6
        bar_h = min(row["absolute_error_hz"] / max_error, 1) * plot_h
        y = top + plot_h - bar_h
        bars.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" fill="#087f6b"/><text x="{x+bar_w/2:.1f}" y="{top+plot_h+18}" text-anchor="middle" transform="rotate(25 {x+bar_w/2:.1f} {top+plot_h+18})">{row["scenario"].replace("_"," ")}</text><text class="value" x="{x+bar_w/2:.1f}" y="{max(y-5,top+12):.1f}" text-anchor="middle">{row["absolute_error_hz"]:.3f}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><style>text{{font:13px system-ui;fill:#173b3b}}.title{{font-size:22px;font-weight:700}}.value{{font-size:11px}}</style><rect width="100%" height="100%" fill="#f8faf9"/><text class="title" x="75" y="28">Synthetic vibration speed estimation error</text><line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#173b3b"/><line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}" stroke="#173b3b"/><line x1="{left}" y1="{top}" x2="{left+plot_w}" y2="{top}" stroke="#c2413b" stroke-dasharray="7 5"/><text x="{left+plot_w-4}" y="{top-7}" text-anchor="end">0.10 Hz acceptance limit</text>{''.join(bars)}<text transform="translate(20 190) rotate(-90)" text-anchor="middle">Absolute error (Hz)</text><text x="745" y="402" text-anchor="end">4096 samples · 1000 Hz · Hann window</text></svg>'''

def verify():
    compile_reference()
    EXAMPLES.mkdir(exist_ok=True)
    rows = []
    for name, truth, a1, a2, noise, seed in CASES:
        samples = generate(truth, a1, a2, noise, seed, SAMPLE_RATE)
        python = estimate(samples, SAMPLE_RATE)
        cpp = cpp_estimate(samples, name)
        cross_error = abs(python["frequency_hz"] - cpp["frequency_hz"])
        absolute_error = abs(python["frequency_hz"] - truth)
        if cross_error > 1e-8 or absolute_error > 0.10:
            raise AssertionError(f"failed case {name}")
        rows.append({"scenario": name, "truth_hz": truth,
                     "estimated_hz": python["frequency_hz"],
                     "estimated_rpm": python["rpm"],
                     "absolute_error_hz": absolute_error,
                     "confidence": python["confidence"],
                     "cpp_difference_hz": cross_error})
        if name == "noncoherent":
            with (EXAMPLES / "noncoherent.csv").open("w", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(("time_s", "acceleration_g"))
                writer.writerows((index / SAMPLE_RATE, value)
                                 for index, value in enumerate(samples))
    rng = np.random.default_rng(999)
    noise_only = rng.normal(size=4096)
    rejected_python = False
    try:
        estimate(noise_only, SAMPLE_RATE)
    except ValueError:
        rejected_python = True
    noise_path = BUILD / "noise.txt"
    np.savetxt(noise_path, noise_only, fmt="%.17g")
    rejected_cpp = subprocess.run([str(BINARY), str(SAMPLE_RATE), str(noise_path)],
                                  text=True, capture_output=True).returncode == 3
    if not rejected_python or not rejected_cpp:
        raise AssertionError("noise-only rejection failed")
    with (EXAMPLES / "estimates.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "accepted_cases": len(rows), "rejected_noise_cases": 1,
        "cross_solver_mismatches": 0,
        "maximum_absolute_error_hz": max(row["absolute_error_hz"] for row in rows),
        "maximum_cpp_difference_hz": max(row["cpp_difference_hz"] for row in rows),
        "supported_hz": [5, 100], "sample_rate_hz": SAMPLE_RATE,
        "data_kind": "synthetic vibration signals",
    }
    (EXAMPLES / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (EXAMPLES / "report.svg").write_text(make_svg(rows))
    return summary

if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
