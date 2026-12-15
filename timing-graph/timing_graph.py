#!/usr/bin/env python3
"""Dependency-free static timing analysis for small educational netlists."""

from __future__ import annotations

import argparse
import csv
import html
import io
import json
import math
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class TimingError(ValueError):
    """Raised when a timing model is malformed or cannot be analyzed."""


@dataclass(frozen=True)
class Arrival:
    minimum: float
    maximum: float
    min_path: tuple[str, ...]
    max_path: tuple[str, ...]


def _number(value: Any, label: str, *, nonnegative: bool = True) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise TimingError(f"{label} must be a finite number")
    value = float(value)
    if nonnegative and value < 0:
        raise TimingError(f"{label} must be non-negative")
    return value


def _validate(model: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    if not isinstance(model, dict):
        raise TimingError("model must be a JSON object")
    period = _number(model.get("clock_period_ns"), "clock_period_ns")
    if period <= 0:
        raise TimingError("clock_period_ns must be positive")
    for key in ("setup_uncertainty_ns", "hold_uncertainty_ns"):
        _number(model.get(key, 0), key)
    raw_nodes = model.get("nodes")
    raw_edges = model.get("edges")
    if not isinstance(raw_nodes, list) or not raw_nodes:
        raise TimingError("nodes must be a non-empty array")
    if not isinstance(raw_edges, list):
        raise TimingError("edges must be an array")

    nodes: dict[str, dict[str, Any]] = {}
    allowed = {"input", "gate", "register", "output"}
    for index, item in enumerate(raw_nodes):
        if not isinstance(item, dict):
            raise TimingError(f"nodes[{index}] must be an object")
        name = item.get("id")
        kind = item.get("kind")
        if not isinstance(name, str) or not name or name in nodes:
            raise TimingError(f"nodes[{index}].id must be unique and non-empty")
        if kind not in allowed:
            raise TimingError(f"{name}.kind must be one of {sorted(allowed)}")
        nodes[name] = item
        if kind == "input":
            amin = _number(item.get("arrival_min_ns"), f"{name}.arrival_min_ns")
            amax = _number(item.get("arrival_max_ns"), f"{name}.arrival_max_ns")
            if amin > amax:
                raise TimingError(f"{name} minimum arrival exceeds maximum")
        elif kind == "gate":
            dmin = _number(item.get("delay_min_ns"), f"{name}.delay_min_ns")
            dmax = _number(item.get("delay_max_ns"), f"{name}.delay_max_ns")
            if dmin > dmax:
                raise TimingError(f"{name} minimum delay exceeds maximum")
        elif kind == "register":
            for key in ("clock_to_q_min_ns", "clock_to_q_max_ns", "setup_ns", "hold_ns"):
                _number(item.get(key), f"{name}.{key}")
            if item["clock_to_q_min_ns"] > item["clock_to_q_max_ns"]:
                raise TimingError(f"{name} minimum clock-to-Q exceeds maximum")
            _number(item.get("clock_skew_ns", 0), f"{name}.clock_skew_ns", nonnegative=False)
        else:
            _number(item.get("required_setup_ns"), f"{name}.required_setup_ns")
            _number(item.get("required_hold_ns"), f"{name}.required_hold_ns")

    edges: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for index, item in enumerate(raw_edges):
        if not isinstance(item, dict):
            raise TimingError(f"edges[{index}] must be an object")
        source, target = item.get("from"), item.get("to")
        if source not in nodes or target not in nodes:
            raise TimingError(f"edges[{index}] references an unknown node")
        if (source, target) in seen:
            raise TimingError(f"duplicate edge {source} -> {target}")
        if nodes[source]["kind"] == "output" or nodes[target]["kind"] == "input":
            raise TimingError(f"illegal edge {source} -> {target}")
        dmin = _number(item.get("delay_min_ns", 0), f"edge {source}->{target} delay_min_ns")
        dmax = _number(item.get("delay_max_ns", 0), f"edge {source}->{target} delay_max_ns")
        if dmin > dmax:
            raise TimingError(f"edge {source}->{target} minimum delay exceeds maximum")
        edges.append({"from": source, "to": target, "delay_min_ns": dmin, "delay_max_ns": dmax})
        seen.add((source, target))
    return nodes, edges


def analyze(model: dict[str, Any]) -> dict[str, Any]:
    """Analyze setup and hold slack with a linear-time DAG traversal."""
    nodes, edges = _validate(model)
    incoming: dict[str, list[dict[str, Any]]] = {name: [] for name in nodes}
    outgoing: dict[str, list[dict[str, Any]]] = {name: [] for name in nodes}
    indegree = {name: 0 for name in nodes}

    # Register Q is a timing startpoint, so edges into registers terminate a path.
    for edge in edges:
        incoming[edge["to"]].append(edge)
        outgoing[edge["from"]].append(edge)
        if nodes[edge["to"]]["kind"] != "register":
            indegree[edge["to"]] += 1

    ready = deque(sorted(name for name, degree in indegree.items() if degree == 0))
    order: list[str] = []
    while ready:
        name = ready.popleft()
        order.append(name)
        for edge in outgoing[name]:
            target = edge["to"]
            if nodes[target]["kind"] == "register":
                continue
            indegree[target] -= 1
            if indegree[target] == 0:
                ready.append(target)
    unresolved = sorted(name for name, degree in indegree.items() if degree > 0)
    if unresolved:
        raise TimingError("combinational cycle detected: " + ", ".join(unresolved))

    arrivals: dict[str, Arrival] = {}
    for name in order:
        node = nodes[name]
        kind = node["kind"]
        if kind == "input":
            arrivals[name] = Arrival(float(node["arrival_min_ns"]), float(node["arrival_max_ns"]), (name,), (name,))
            continue
        if kind == "register":
            skew = float(node.get("clock_skew_ns", 0))
            arrivals[name] = Arrival(
                skew + float(node["clock_to_q_min_ns"]),
                skew + float(node["clock_to_q_max_ns"]),
                (name,),
                (name,),
            )
            continue
        candidates = [edge for edge in incoming[name] if edge["from"] in arrivals]
        if not candidates:
            raise TimingError(f"{name} is not reachable from an input or register")
        min_edge = min(candidates, key=lambda e: arrivals[e["from"]].minimum + e["delay_min_ns"])
        max_edge = max(candidates, key=lambda e: arrivals[e["from"]].maximum + e["delay_max_ns"])
        cell_min = float(node.get("delay_min_ns", 0)) if kind == "gate" else 0.0
        cell_max = float(node.get("delay_max_ns", 0)) if kind == "gate" else 0.0
        arrivals[name] = Arrival(
            arrivals[min_edge["from"]].minimum + min_edge["delay_min_ns"] + cell_min,
            arrivals[max_edge["from"]].maximum + max_edge["delay_max_ns"] + cell_max,
            arrivals[min_edge["from"]].min_path + (name,),
            arrivals[max_edge["from"]].max_path + (name,),
        )

    period = float(model["clock_period_ns"])
    setup_uncertainty = float(model.get("setup_uncertainty_ns", 0))
    hold_uncertainty = float(model.get("hold_uncertainty_ns", 0))
    endpoints: list[dict[str, Any]] = []
    for name, node in nodes.items():
        if node["kind"] not in {"register", "output"} or not incoming[name]:
            continue
        candidates = [edge for edge in incoming[name] if edge["from"] in arrivals]
        if not candidates:
            raise TimingError(f"endpoint {name} has no reachable data path")
        min_edge = min(candidates, key=lambda e: arrivals[e["from"]].minimum + e["delay_min_ns"])
        max_edge = max(candidates, key=lambda e: arrivals[e["from"]].maximum + e["delay_max_ns"])
        earliest = arrivals[min_edge["from"]].minimum + min_edge["delay_min_ns"]
        latest = arrivals[max_edge["from"]].maximum + max_edge["delay_max_ns"]
        if node["kind"] == "register":
            skew = float(node.get("clock_skew_ns", 0))
            setup_required = period + skew - float(node["setup_ns"]) - setup_uncertainty
            hold_required = skew + float(node["hold_ns"]) + hold_uncertainty
        else:
            setup_required = float(node["required_setup_ns"])
            hold_required = float(node["required_hold_ns"])
        endpoints.append({
            "endpoint": name,
            "setup_arrival_ns": round(latest, 9),
            "setup_required_ns": round(setup_required, 9),
            "setup_slack_ns": round(setup_required - latest, 9),
            "setup_path": list(arrivals[max_edge["from"]].max_path + (name,)),
            "hold_arrival_ns": round(earliest, 9),
            "hold_required_ns": round(hold_required, 9),
            "hold_slack_ns": round(earliest - hold_required, 9),
            "hold_path": list(arrivals[min_edge["from"]].min_path + (name,)),
        })
    if not endpoints:
        raise TimingError("model contains no constrained endpoint with a data path")
    endpoints.sort(key=lambda item: item["endpoint"])
    worst_setup = min(endpoints, key=lambda item: item["setup_slack_ns"])
    worst_hold = min(endpoints, key=lambda item: item["hold_slack_ns"])
    return {
        "clock_period_ns": period,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "endpoint_count": len(endpoints),
        "status": "PASS" if worst_setup["setup_slack_ns"] >= 0 and worst_hold["hold_slack_ns"] >= 0 else "FAIL",
        "worst_setup_slack_ns": worst_setup["setup_slack_ns"],
        "worst_setup_endpoint": worst_setup["endpoint"],
        "worst_hold_slack_ns": worst_hold["hold_slack_ns"],
        "worst_hold_endpoint": worst_hold["endpoint"],
        "endpoints": endpoints,
    }


def report_csv(report: dict[str, Any]) -> str:
    out = io.StringIO()
    fields = ["endpoint", "setup_arrival_ns", "setup_required_ns", "setup_slack_ns", "hold_arrival_ns", "hold_required_ns", "hold_slack_ns"]
    writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(report["endpoints"])
    return out.getvalue()


def report_svg(report: dict[str, Any]) -> str:
    rows = report["endpoints"]
    width, left, right = 920, 190, 55
    span = width - left - right
    max_abs = max(0.25, *(abs(float(row[key])) for row in rows for key in ("setup_slack_ns", "hold_slack_ns")))
    zero = left + span / 2
    scale = span / (2 * max_abs)
    height = 95 + 62 * len(rows)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<rect width="100%" height="100%" fill="#f7faf9"/>',
             '<style>text{font:14px system-ui,sans-serif;fill:#163c3e}.title{font-size:20px;font-weight:700}.axis{stroke:#71908d;stroke-width:1}.setup{fill:#087f5b}.hold{fill:#1971c2}.bad{fill:#c92a2a}</style>',
             '<text class="title" x="24" y="31">Timing slack by endpoint</text>',
             f'<line class="axis" x1="{zero:.2f}" x2="{zero:.2f}" y1="48" y2="{height-25}"/>',
             f'<text x="{zero-7:.2f}" y="49">0</text>']
    for index, row in enumerate(rows):
        y = 78 + index * 62
        parts.append(f'<text x="24" y="{y+18}">{html.escape(row["endpoint"])}</text>')
        for offset, key, label, cls in ((0, "setup_slack_ns", "setup", "setup"), (23, "hold_slack_ns", "hold", "hold")):
            value = float(row[key]); end = zero + value * scale
            x = min(zero, end); bar_width = max(1.0, abs(end-zero))
            color = "bad" if value < 0 else cls
            parts.append(f'<rect class="{color}" x="{x:.2f}" y="{y+offset}" width="{bar_width:.2f}" height="16" rx="3"/>')
            parts.append(f'<text x="{right+left+span-18}" y="{y+offset+13}" text-anchor="end">{label} {value:+.3f} ns</text>')
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze setup and hold timing in a constrained DAG")
    parser.add_argument("model", type=Path)
    parser.add_argument("--json", dest="json_path", type=Path)
    parser.add_argument("--csv", dest="csv_path", type=Path)
    parser.add_argument("--svg", dest="svg_path", type=Path)
    args = parser.parse_args(argv)
    try:
        model = json.loads(args.model.read_text(encoding="utf-8"))
        report = analyze(model)
    except (OSError, json.JSONDecodeError, TimingError) as exc:
        parser.exit(2, f"timing-graph: {exc}\n")
    body = json.dumps(report, indent=2) + "\n"
    if args.json_path:
        args.json_path.write_text(body, encoding="utf-8")
    else:
        print(body, end="")
    if args.csv_path:
        args.csv_path.write_text(report_csv(report), encoding="utf-8")
    if args.svg_path:
        args.svg_path.write_text(report_svg(report), encoding="utf-8")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
