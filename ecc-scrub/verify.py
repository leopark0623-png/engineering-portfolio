#!/usr/bin/env python3
"""Generate fault-injection vectors and cross-check Python with C++17."""

from __future__ import annotations

import csv
import json
import shutil
import subprocess
from itertools import combinations
from pathlib import Path

from ecc_scrub import TOTAL_BITS, decode, encode


ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"
BUILD = ROOT / "build"


def patterns() -> list[int]:
    values = [0, 0xFFFFFFFF, 0xAAAAAAAA, 0x55555555]
    state = 0x12345678
    for _ in range(12):
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        values.append(state)
    return values


def make_vectors() -> list[tuple[str, int, int]]:
    values = patterns()
    vectors: list[tuple[str, int, int]] = []
    for index, data in enumerate(values):
        vectors.append((f"clean_{index}", data, 0))
        for bit in range(TOTAL_BITS):
            vectors.append((f"single_{index}_{bit}", data, 1 << bit))
    for index, data in enumerate(values[:4]):
        for first, second in combinations(range(TOTAL_BITS), 2):
            vectors.append((f"double_{index}_{first}_{second}", data, (1 << first) | (1 << second)))
    vectors.append(("triple_limit", 0, 0b111))
    return vectors


def compile_reference() -> Path:
    compiler = shutil.which("g++")
    if compiler is None:
        raise RuntimeError("g++ is required")
    BUILD.mkdir(exist_ok=True)
    binary = BUILD / "reference"
    subprocess.run([compiler, "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
                    str(ROOT / "src" / "reference.cpp"), "-o", str(binary)], check=True)
    return binary


def write_svg(summary: dict[str, object]) -> None:
    categories = [
        ("Clean round trips", int(summary["clean_vectors"]), "#2563eb"),
        ("Single-bit corrected", int(summary["single_bit_vectors"]), "#15803d"),
        ("Double-bit detected", int(summary["double_bit_vectors"]), "#b45309"),
        ("Known triple-bit limit", 1, "#b91c1c"),
    ]
    maximum = max(count for _, count, _ in categories)
    bars = []
    for index, (label, count, colour) in enumerate(categories):
        y = 105 + index * 62
        width = 560 * count / maximum
        bars.append(f'<text x="34" y="{y+20}" font-family="sans-serif" font-size="14" fill="#1f2937">{label}</text>')
        bars.append(f'<rect x="205" y="{y}" width="{max(width, 3):.1f}" height="28" rx="5" fill="{colour}"/>')
        bars.append(f'<text x="{220+max(width, 3):.1f}" y="{y+20}" font-family="sans-serif" font-size="13" fill="#374151">{count:,}</text>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="390" viewBox="0 0 900 390">
<rect width="900" height="390" fill="#f8fafc"/>
<text x="34" y="43" font-family="sans-serif" font-size="25" font-weight="700" fill="#111827">ECC Scrub fault-injection coverage</text>
<text x="34" y="72" font-family="sans-serif" font-size="13" fill="#4b5563">Synthetic SECDED (39,32) vectors · Python/C++ exact comparison</text>
{''.join(bars)}
<text x="34" y="365" font-family="sans-serif" font-size="12" fill="#64748b">Triple-bit errors are outside the SECDED guarantee and may be miscorrected.</text>
</svg>'''
    (EXAMPLES / "report.svg").write_text(svg, encoding="utf-8")


def main() -> None:
    EXAMPLES.mkdir(exist_ok=True)
    vectors = make_vectors()
    vector_path = EXAMPLES / "vectors.csv"
    with vector_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "data_hex", "flip_mask_hex"])
        writer.writerows((identifier, f"{data:08x}", f"{mask:010x}") for identifier, data, mask in vectors)

    binary = compile_reference()
    result = subprocess.run([str(binary), str(vector_path)], check=True, text=True, capture_output=True)
    cpp_rows = {row["id"]: row for row in csv.DictReader(result.stdout.splitlines())}
    mismatches = []
    clean = single = double = 0
    triple_observation: dict[str, object] = {}
    for identifier, data, mask in vectors:
        encoded = encode(data)
        received = encoded ^ mask
        decoded = decode(received)
        expected = {
            "encoded_hex": f"{encoded:x}", "received_hex": f"{received:x}",
            "decoded_hex": f"{decoded.data:x}", "status": decoded.status,
            "corrected_hex": f"{decoded.corrected_codeword:x}",
            "syndrome": str(decoded.syndrome), "valid": str(int(decoded.data_valid)),
            "scrub": str(int(decoded.scrub_write)),
        }
        if any(cpp_rows[identifier][key] != value for key, value in expected.items()):
            mismatches.append(identifier)
        if identifier.startswith("clean_"):
            clean += 1
            if decoded.data != data or decoded.status != "clean": mismatches.append(identifier + "_guarantee")
        elif identifier.startswith("single_"):
            single += 1
            if decoded.data != data or decoded.status != "corrected" or decoded.corrected_codeword != encoded:
                mismatches.append(identifier + "_guarantee")
        elif identifier.startswith("double_"):
            double += 1
            if decoded.status != "double_error" or decoded.data_valid:
                mismatches.append(identifier + "_guarantee")
        else:
            triple_observation = {
                "status": decoded.status,
                "decoded_data_hex": f"0x{decoded.data:08x}",
                "matches_original": decoded.data == data,
                "note": "outside SECDED guarantee",
            }

    summary = {
        "model": "synthetic SECDED (39,32)",
        "total_vectors": len(vectors),
        "clean_vectors": clean,
        "single_bit_vectors": single,
        "double_bit_vectors": double,
        "python_cpp_matches": len(vectors) - len([item for item in mismatches if not item.endswith("_guarantee")]),
        "mismatches": mismatches,
        "triple_bit_observation": triple_observation,
        "rtl_simulated": False,
    }
    (EXAMPLES / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_svg(summary)
    if mismatches:
        raise SystemExit(f"verification mismatches: {mismatches[:5]}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

