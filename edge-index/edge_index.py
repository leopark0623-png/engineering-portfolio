#!/usr/bin/env python3
"""Deterministic threshold-event index and interval-query benchmark."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Signal:
    name: str
    low: float
    high: float
    offset: float
    amplitude: float
    angular_step: float
    ripple: float
    ripple_step: float


@dataclass(frozen=True)
class Event:
    sequence: int
    sample: int
    time_s: float
    signal: str
    kind: str
    value: float


@dataclass(frozen=True)
class Query:
    signal: str
    kind: str
    start_s: float
    stop_s: float


SIGNALS = (
    Signal("current", 40.0, 60.0, 50.0, 15.0, 0.18, 3.0, 0.013),
    Signal("vibration", 0.75, 1.25, 1.0, 0.45, 0.31, 0.10, 0.017),
    Signal("temperature", 62.0, 78.0, 70.0, 12.0, 0.07, 1.5, 0.009),
)
KINDS = ("high", "low")


class Detector:
    def __init__(self, low: float, high: float):
        if not low < high:
            raise ValueError("low threshold must be below high threshold")
        self.low = low
        self.high = high
        self.state = "mid"

    def update(self, value: float) -> str | None:
        if not math.isfinite(value):
            raise ValueError("signal values must be finite")
        if value >= self.high and self.state != "high":
            self.state = "high"
            return "high"
        if value <= self.low and self.state != "low":
            self.state = "low"
            return "low"
        return None


def signal_value(signal: Signal, sample: int) -> float:
    return signal.offset + signal.amplitude * math.sin(sample * signal.angular_step) + signal.ripple * math.sin(sample * signal.ripple_step)


def generate_events(samples: int = 120_000, sample_period_s: float = 0.001) -> list[Event]:
    if samples < 1 or sample_period_s <= 0:
        raise ValueError("sample count and period must be positive")
    detectors = {signal.name: Detector(signal.low, signal.high) for signal in SIGNALS}
    events: list[Event] = []
    for sample in range(samples):
        for signal in SIGNALS:
            value = signal_value(signal, sample)
            kind = detectors[signal.name].update(value)
            if kind:
                events.append(Event(len(events), sample, sample * sample_period_s, signal.name, kind, value))
    return events


def lower_bound(values: list[float], target: float) -> tuple[int, int]:
    low, high, comparisons = 0, len(values), 0
    while low < high:
        comparisons += 1
        middle = (low + high) // 2
        if values[middle] < target:
            low = middle + 1
        else:
            high = middle
    return low, comparisons


def upper_bound(values: list[float], target: float) -> tuple[int, int]:
    low, high, comparisons = 0, len(values), 0
    while low < high:
        comparisons += 1
        middle = (low + high) // 2
        if values[middle] <= target:
            low = middle + 1
        else:
            high = middle
    return low, comparisons


class EventIndex:
    def __init__(self, events: list[Event]):
        self.events = tuple(events)
        self.by_key: dict[tuple[str, str], tuple[list[float], list[Event]]] = {}
        for signal in (item.name for item in SIGNALS):
            for kind in KINDS:
                selected = [event for event in events if event.signal == signal and event.kind == kind]
                self.by_key[(signal, kind)] = ([event.time_s for event in selected], selected)

    def query(self, query: Query) -> tuple[list[Event], int]:
        if query.stop_s < query.start_s:
            raise ValueError("query stop must not precede start")
        times, events = self.by_key.get((query.signal, query.kind), ([], []))
        start, start_comparisons = lower_bound(times, query.start_s)
        stop, stop_comparisons = upper_bound(times, query.stop_s)
        result = events[start:stop]
        return result, start_comparisons + stop_comparisons + len(result)


def linear_query(events: list[Event], query: Query) -> tuple[list[Event], int]:
    if query.stop_s < query.start_s:
        raise ValueError("query stop must not precede start")
    result = [event for event in events if event.signal == query.signal and event.kind == query.kind and query.start_s <= event.time_s <= query.stop_s]
    return result, len(events)


def generate_queries(count: int, duration_s: float, seed: int = 20261216) -> list[Query]:
    if count < 1 or duration_s <= 0:
        raise ValueError("query count and duration must be positive")
    rng = random.Random(seed)
    queries = []
    names = [signal.name for signal in SIGNALS]
    for _ in range(count):
        width = rng.uniform(0.02, 0.75)
        start = rng.uniform(0.0, max(0.0, duration_s - width))
        queries.append(Query(rng.choice(names), rng.choice(KINDS), start, start + width))
    return queries


def benchmark(events: list[Event], queries: list[Query]) -> tuple[list[dict[str, object]], dict[str, object]]:
    index = EventIndex(events)
    rows = []
    linear_total = 0
    indexed_total = 0
    for number, query in enumerate(queries):
        linear, linear_ops = linear_query(events, query)
        indexed, indexed_ops = index.query(query)
        if linear != indexed:
            raise AssertionError(f"query {number} differs from linear reference")
        linear_total += linear_ops
        indexed_total += indexed_ops
        rows.append({
            "query": number,
            "signal": query.signal,
            "kind": query.kind,
            "start_s": f"{query.start_s:.6f}",
            "stop_s": f"{query.stop_s:.6f}",
            "results": len(indexed),
            "linear_operations": linear_ops,
            "indexed_operations": indexed_ops,
        })
    summary = {
        "model": "synthetic high-rate measurement event log",
        "samples": 120_000,
        "events": len(events),
        "queries": len(queries),
        "all_queries_match": True,
        "linear_operations": linear_total,
        "indexed_operations": indexed_total,
        "operation_reduction_percent": 100.0 * (linear_total - indexed_total) / linear_total,
        "operation_ratio": linear_total / indexed_total,
        "index_keys": len(index.by_key),
    }
    return rows, summary


def report_svg(summary: dict[str, object]) -> str:
    ratio = summary["indexed_operations"] / summary["linear_operations"]
    indexed_width = max(2.0, 650 * ratio)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="940" height="460" viewBox="0 0 940 460">
<style>text{{font-family:Inter,Arial,sans-serif;fill:#17324d}}.title{{font-size:28px;font-weight:700}}.sub{{font-size:15px;fill:#526779}}.label{{font-size:17px}}.value{{font-size:17px;font-weight:700}}</style>
<rect width="100%" height="100%" fill="#fbfdff"/><text x="55" y="58" class="title">Synthetic event-log interval queries</text>
<text x="55" y="87" class="sub">{summary['events']:,} threshold events · {summary['queries']:,} exact-filter time windows · identical result sets</text>
<text x="55" y="155" class="label">Repeated linear scan</text><rect x="245" y="130" width="650" height="38" rx="6" fill="#b16b47"/><text x="760" y="155" class="value">{summary['linear_operations']:,} operations</text>
<text x="55" y="230" class="label">Indexed queries</text><rect x="245" y="205" width="650" height="38" rx="6" fill="#dbe7eb"/><rect x="245" y="205" width="{indexed_width:.2f}" height="38" rx="6" fill="#087f73"/><text x="700" y="230" class="value">{summary['indexed_operations']:,} operations</text>
<text x="55" y="310" class="value">{summary['operation_ratio']:.1f}× fewer inspected/comparison operations</text>
<text x="55" y="344" class="sub">The count includes both binary-search comparisons and every returned event.</text>
<text x="55" y="390" class="sub">Complexity: repeated scan O(qn); indexed exact-key windows O(q log n + k) after O(n) construction.</text>
<text x="55" y="425" class="sub">Synthetic signals only. Wall-clock speed depends on hardware and is not claimed.</text></svg>\n'''


def write_artifacts(output: Path) -> dict[str, object]:
    events = generate_events()
    queries = generate_queries(1_000, 120.0)
    query_rows, summary = benchmark(events, queries)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "events.csv").open("w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=list(asdict(events[0])))
        writer.writeheader()
        writer.writerows(asdict(event) for event in events)
    with (output / "queries.csv").open("w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=list(query_rows[0]))
        writer.writeheader()
        writer.writerows(query_rows)
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (output / "report.svg").write_text(report_svg(summary), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("examples"))
    args = parser.parse_args(argv)
    summary = write_artifacts(args.output)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
