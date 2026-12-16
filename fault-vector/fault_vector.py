#!/usr/bin/env python3
"""Bit-parallel single stuck-at fault analysis for combinational circuits."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


OPS = {
    "AND": (2, None),
    "OR": (2, None),
    "XOR": (2, None),
    "NAND": (2, None),
    "NOR": (2, None),
    "NOT": (1, 1),
    "BUF": (1, 1),
}


@dataclass(frozen=True)
class Gate:
    out: str
    op: str
    inputs: tuple[str, ...]


@dataclass(frozen=True)
class Circuit:
    name: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    gates: tuple[Gate, ...]

    @property
    def signals(self) -> tuple[str, ...]:
        return self.inputs + tuple(gate.out for gate in self.gates)


def _names(value: object, field: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise ValueError(f"{field} must be a non-empty list")
    if not all(isinstance(item, str) and item for item in value):
        raise ValueError(f"{field} must contain non-empty names")
    if len(set(value)) != len(value):
        raise ValueError(f"{field} contains a duplicate name")
    return tuple(value)


def parse_circuit(data: object) -> Circuit:
    if not isinstance(data, dict):
        raise ValueError("circuit must be a JSON object")
    name = data.get("name", "unnamed circuit")
    if not isinstance(name, str) or not name:
        raise ValueError("name must be a non-empty string")
    inputs = _names(data.get("inputs"), "inputs")
    outputs = _names(data.get("outputs"), "outputs")
    if len(inputs) > 16:
        raise ValueError("at most 16 primary inputs are supported")

    raw_gates = data.get("gates")
    if not isinstance(raw_gates, list) or not raw_gates:
        raise ValueError("gates must be a non-empty list")

    unsorted: list[Gate] = []
    produced = set(inputs)
    gate_outputs: set[str] = set()
    for index, raw in enumerate(raw_gates):
        if not isinstance(raw, dict):
            raise ValueError(f"gate {index} must be an object")
        out = raw.get("out")
        op = raw.get("op")
        gate_inputs = raw.get("in")
        if not isinstance(out, str) or not out:
            raise ValueError(f"gate {index} has an invalid output")
        if out in produced or out in gate_outputs:
            raise ValueError(f"duplicate signal: {out}")
        if not isinstance(op, str) or op.upper() not in OPS:
            raise ValueError(f"gate {out} has unsupported operation: {op}")
        op = op.upper()
        if not isinstance(gate_inputs, list) or not all(
            isinstance(item, str) and item for item in gate_inputs
        ):
            raise ValueError(f"gate {out} has invalid inputs")
        minimum, maximum = OPS[op]
        if len(gate_inputs) < minimum or (maximum is not None and len(gate_inputs) > maximum):
            raise ValueError(f"gate {out} has invalid arity for {op}")
        unsorted.append(Gate(out, op, tuple(gate_inputs)))
        gate_outputs.add(out)

    known_names = set(inputs) | gate_outputs
    for gate in unsorted:
        missing = set(gate.inputs) - known_names
        if missing:
            raise ValueError(f"gate {gate.out} references unknown signal: {sorted(missing)[0]}")
    missing_outputs = set(outputs) - known_names
    if missing_outputs:
        raise ValueError(f"unknown primary output: {sorted(missing_outputs)[0]}")

    ordered: list[Gate] = []
    ready = set(inputs)
    pending = list(unsorted)
    while pending:
        progress = [gate for gate in pending if set(gate.inputs) <= ready]
        if not progress:
            raise ValueError("gate graph contains a combinational cycle")
        for gate in progress:
            ordered.append(gate)
            ready.add(gate.out)
            pending.remove(gate)

    return Circuit(name, inputs, outputs, tuple(ordered))


def load_circuit(path: str | Path) -> Circuit:
    with Path(path).open(encoding="utf-8") as source:
        return parse_circuit(json.load(source))


def _logic(op: str, values: Iterable[int], mask: int) -> int:
    items = tuple(values)
    if op in {"AND", "NAND"}:
        result = mask
        for value in items:
            result &= value
        return result if op == "AND" else (~result & mask)
    if op in {"OR", "NOR"}:
        result = 0
        for value in items:
            result |= value
        return result if op == "OR" else (~result & mask)
    if op == "XOR":
        result = 0
        for value in items:
            result ^= value
        return result
    if op == "NOT":
        return ~items[0] & mask
    return items[0]


def _input_word(input_index: int, pattern_count: int) -> int:
    word = 0
    for pattern in range(pattern_count):
        word |= ((pattern >> input_index) & 1) << pattern
    return word


def simulate_words(circuit: Circuit, fault: tuple[str, int] | None = None) -> dict[str, int]:
    pattern_count = 1 << len(circuit.inputs)
    mask = (1 << pattern_count) - 1
    values: dict[str, int] = {}
    for index, name in enumerate(circuit.inputs):
        values[name] = _input_word(index, pattern_count)
        if fault and fault[0] == name:
            values[name] = mask if fault[1] else 0
    for gate in circuit.gates:
        values[gate.out] = _logic(gate.op, (values[name] for name in gate.inputs), mask)
        if fault and fault[0] == gate.out:
            values[gate.out] = mask if fault[1] else 0
    return values


def simulate_scalar(
    circuit: Circuit, pattern: int, fault: tuple[str, int] | None = None
) -> dict[str, int]:
    values = {
        name: (pattern >> index) & 1 for index, name in enumerate(circuit.inputs)
    }
    if fault and fault[0] in values:
        values[fault[0]] = fault[1]
    for gate in circuit.gates:
        values[gate.out] = _logic(gate.op, (values[name] for name in gate.inputs), 1)
        if fault and fault[0] == gate.out:
            values[gate.out] = fault[1]
    return values


def all_faults(circuit: Circuit) -> tuple[tuple[str, int], ...]:
    return tuple((signal, stuck) for signal in circuit.signals for stuck in (0, 1))


def fault_name(fault: tuple[str, int]) -> str:
    return f"{fault[0]}/sa{fault[1]}"


def fault_coverage(circuit: Circuit) -> dict[str, tuple[int, ...]]:
    pattern_count = 1 << len(circuit.inputs)
    golden = simulate_words(circuit)
    coverage: dict[str, tuple[int, ...]] = {}
    for fault in all_faults(circuit):
        faulty = simulate_words(circuit, fault)
        difference = 0
        for output in circuit.outputs:
            difference |= golden[output] ^ faulty[output]
        coverage[fault_name(fault)] = tuple(
            pattern for pattern in range(pattern_count) if (difference >> pattern) & 1
        )
    return coverage


def greedy_vectors(coverage: dict[str, tuple[int, ...]], pattern_count: int) -> list[dict[str, object]]:
    uncovered = {name for name, patterns in coverage.items() if patterns}
    selected: list[dict[str, object]] = []
    while uncovered:
        candidates = []
        for pattern in range(pattern_count):
            detected = {name for name in uncovered if pattern in coverage[name]}
            candidates.append((len(detected), -pattern, pattern, detected))
        count, _, pattern, detected = max(candidates)
        if count == 0:
            break
        selected.append(
            {"pattern": pattern, "new_faults": count, "faults": sorted(detected)}
        )
        uncovered -= detected
    return selected


def pattern_bits(circuit: Circuit, pattern: int) -> dict[str, int]:
    return {
        name: (pattern >> index) & 1 for index, name in enumerate(circuit.inputs)
    }


def analyze(circuit: Circuit) -> dict[str, object]:
    pattern_count = 1 << len(circuit.inputs)
    coverage = fault_coverage(circuit)
    selected = greedy_vectors(coverage, pattern_count)
    detectable = sorted(name for name, patterns in coverage.items() if patterns)
    undetectable = sorted(name for name, patterns in coverage.items() if not patterns)
    cumulative = 0
    selected_patterns = []
    for item in selected:
        cumulative += int(item["new_faults"])
        selected_patterns.append(
            {
                "pattern": item["pattern"],
                "inputs": pattern_bits(circuit, int(item["pattern"])),
                "new_faults": item["new_faults"],
                "cumulative_faults": cumulative,
            }
        )
    return {
        "circuit": circuit.name,
        "inputs": list(circuit.inputs),
        "outputs": list(circuit.outputs),
        "patterns": pattern_count,
        "faults_total": len(coverage),
        "detectable_faults": len(detectable),
        "undetectable_faults": undetectable,
        "selected_patterns": selected_patterns,
        "coverage": {name: list(patterns) for name, patterns in sorted(coverage.items())},
    }


def render_svg(report: dict[str, object]) -> str:
    selected = report["selected_patterns"]
    assert isinstance(selected, list)
    detectable = int(report["detectable_faults"])
    width, height = 960, 500
    chart_x, chart_y, chart_w, chart_h = 90, 165, 790, 220
    bars = []
    step = chart_w / max(len(selected), 1)
    for index, item in enumerate(selected):
        assert isinstance(item, dict)
        cumulative = int(item["cumulative_faults"])
        bar_h = chart_h * cumulative / max(detectable, 1)
        x = chart_x + index * step + step * 0.18
        y = chart_y + chart_h - bar_h
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{step * 0.64:.1f}" height="{bar_h:.1f}" rx="5" fill="#087f73"/>'
            f'<text x="{x + step * 0.32:.1f}" y="{y - 10:.1f}" text-anchor="middle" class="value">{cumulative}</text>'
            f'<text x="{x + step * 0.32:.1f}" y="{chart_y + chart_h + 28:.1f}" text-anchor="middle" class="label">vector {item["pattern"]}</text>'
        )
    undetectable = ", ".join(report["undetectable_faults"]) or "none"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<style>text{{font-family:Inter,Arial,sans-serif;fill:#17324d}}.title{{font-size:27px;font-weight:700}}.sub{{font-size:15px;fill:#526779}}.label{{font-size:14px}}.value{{font-size:15px;font-weight:700}}.axis{{stroke:#9bb0bf;stroke-width:1}}</style>
<rect width="100%" height="100%" fill="#fbfdff"/>
<text x="50" y="55" class="title">Greedy test-vector coverage</text>
<text x="50" y="84" class="sub">{report["circuit"]} · exhaustive single stuck-at analysis</text>
<text x="50" y="118" class="value">{report["patterns"]} input patterns</text>
<text x="270" y="118" class="value">{report["faults_total"]} modeled faults</text>
<text x="500" y="118" class="value">{detectable} detectable</text>
<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" class="axis"/>
<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" class="axis"/>
<text x="58" y="{chart_y + 5}" class="label">{detectable}</text>
<text x="70" y="{chart_y + chart_h + 5}" class="label">0</text>
{''.join(bars)}
<text x="50" y="465" class="sub">Undetectable under the modeled outputs: {undetectable}</text>
</svg>
'''


def write_report(circuit: Circuit, json_path: Path, svg_path: Path) -> dict[str, object]:
    report = analyze(circuit)
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    svg_path.write_text(render_svg(report), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("netlist", type=Path)
    parser.add_argument("--json", type=Path, default=Path("report.json"))
    parser.add_argument("--svg", type=Path, default=Path("coverage.svg"))
    args = parser.parse_args(argv)
    try:
        circuit = load_circuit(args.netlist)
        report = write_report(circuit, args.json, args.svg)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        parser.exit(2, f"fault-vector: {error}\n")
    print(
        f"{report['detectable_faults']}/{report['faults_total']} faults detectable; "
        f"{len(report['selected_patterns'])} vectors selected"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
