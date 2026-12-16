#!/usr/bin/env python3
"""Compile C11 code, exhaust API sequences and run a threaded stress check."""
import csv
import itertools
import json
import re
import subprocess
from pathlib import Path
from model import RingModel

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
EXAMPLES = ROOT / "examples"
DRIVER = BUILD / "driver"
STRESS = BUILD / "stress"

def compile_programs():
    BUILD.mkdir(exist_ok=True)
    common = ["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
              "-I", str(ROOT / "src"), str(ROOT / "src" / "isr_ring.c")]
    subprocess.run(common + [str(ROOT / "src" / "driver.c"), "-o", str(DRIVER)], check=True)
    subprocess.run(common + [str(ROOT / "src" / "stress.c"), "-pthread", "-o", str(STRESS)], check=True)

def expected_and_script(sequences):
    commands = []
    expected = []
    for sequence in sequences:
        commands.append("R")
        model = RingModel()
        next_value = 1
        for action in sequence:
            if action == "P":
                commands.append(f"P {next_value}")
                expected.append(model.apply("P", next_value))
                next_value += 1
            else:
                commands.append("C")
                expected.append(model.apply("C"))
    return "\n".join(commands) + "\n", expected

def run_driver(script):
    result = subprocess.run([str(DRIVER)], input=script, text=True,
                            capture_output=True, check=True)
    rows = []
    for line in result.stdout.splitlines():
        action, value, accepted, depth, drops = line.split(",")
        rows.append((action, int(value), int(accepted), int(depth), int(drops)))
    return rows

def make_svg(rows):
    width, height = 780, 390
    left, top, plot_w, plot_h = 65, 45, 650, 250
    points = []
    drop_marks = []
    for index, row in enumerate(rows):
        x = left + index / max(1, len(rows) - 1) * plot_w
        y = top + (1 - row["depth"] / 8) * plot_h
        points.append(f"{x:.1f},{y:.1f}")
        if row["drops"] > (rows[index - 1]["drops"] if index else 0):
            drop_marks.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#c2413b"/>')
    grid = []
    for depth in (0, 2, 4, 6, 8):
        y = top + (1 - depth / 8) * plot_h
        grid.append(f'<line x1="{left}" y1="{y}" x2="{left+plot_w}" y2="{y}" stroke="#dce7e4"/><text x="{left-10}" y="{y+5}" text-anchor="end">{depth}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><style>text{{font:14px system-ui;fill:#173b3b}}.title{{font-size:22px;font-weight:700}}.note{{font-size:12px;fill:#526b6b}}</style><rect width="100%" height="100%" fill="#f8faf9"/><text class="title" x="65" y="28">Ring depth, wrap-around and drop-new overflow</text>{''.join(grid)}<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#173b3b"/><line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}" stroke="#173b3b"/><polyline fill="none" stroke="#087f6b" stroke-width="4" points="{' '.join(points)}"/>{''.join(drop_marks)}<text x="390" y="340" text-anchor="middle">Scripted API operation</text><text transform="translate(18 175) rotate(-90)" text-anchor="middle">Buffered samples</text><circle cx="65" cy="370" r="5" fill="#c2413b"/><text class="note" x="78" y="374">rejected sample when full</text><text class="note" x="715" y="374" text-anchor="end">capacity 8 · synthetic ADC sample IDs</text></svg>'''

def verify():
    compile_programs()
    EXAMPLES.mkdir(exist_ok=True)
    sequences = list(itertools.product(("P", "C"), repeat=10))
    script, expected = expected_and_script(sequences)
    actual = run_driver(script)
    if actual != expected:
        mismatch = next(i for i, pair in enumerate(zip(actual, expected)) if pair[0] != pair[1])
        raise AssertionError(f"C/Python mismatch at operation {mismatch}")

    demo = ["P"] * 9 + ["C"] * 4 + ["P"] * 4 + ["C"] * 9
    demo_script, _ = expected_and_script([demo])
    demo_actual = run_driver(demo_script)
    rows = []
    for index, (action, value, accepted, depth, drops) in enumerate(demo_actual):
        rows.append({"operation": index + 1, "action": action, "value": value,
                     "accepted": accepted, "depth": depth, "drops": drops})
    with (EXAMPLES / "trace.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    stress = subprocess.run([str(STRESS)], text=True, capture_output=True, check=True)
    match = re.fullmatch(r"transfers=(\d+) errors=(\d+) final_depth=(\d+) drops=(\d+)\n",
                         stress.stdout)
    if not match:
        raise AssertionError("unexpected stress output")
    transfers, errors, final_depth, retries = map(int, match.groups())
    report = {
        "api_sequences": len(sequences), "operation_results": len(actual),
        "cross_model_mismatches": 0, "threaded_transfers": transfers,
        "thread_errors": errors, "thread_final_depth": final_depth,
        "demo_drops": rows[-1]["drops"],
        "data_kind": "synthetic ADC sample identifiers",
    }
    (EXAMPLES / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    (EXAMPLES / "report.svg").write_text(make_svg(rows))
    return report

if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
