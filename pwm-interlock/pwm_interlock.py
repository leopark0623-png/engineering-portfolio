"""Offline checker for complementary PWM gate-command logs."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence


@dataclass(frozen=True)
class Sample:
    time_ns: int
    high_gate: int
    low_gate: int
    estop: int = 0


@dataclass(frozen=True)
class Analysis:
    safe: bool
    min_deadtime_ns: int | None
    min_pulse_ns: int | None
    estop_latency_ns: int | None
    violations: tuple[str, ...]


def load_csv(path: str | Path) -> list[Sample]:
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"time_ns", "high_gate", "low_gate", "estop"}
        if set(reader.fieldnames or ()) != required:
            raise ValueError("CSV header must be time_ns,high_gate,low_gate,estop")
        rows = [
            Sample(int(row["time_ns"]), int(row["high_gate"]),
                   int(row["low_gate"]), int(row["estop"]))
            for row in reader
        ]
    return rows


def validate(samples: Sequence[Sample]) -> None:
    if len(samples) < 2:
        raise ValueError("at least two samples are required")
    if any(value not in (0, 1) for s in samples for value in
           (s.high_gate, s.low_gate, s.estop)):
        raise ValueError("gate and estop values must be binary")
    if any(b.time_ns <= a.time_ns for a, b in zip(samples, samples[1:])):
        raise ValueError("timestamps must be strictly increasing")
    if samples[0].high_gate or samples[0].low_gate:
        raise ValueError("log must begin with both gates off")


def analyze(samples: Sequence[Sample], *, deadtime_ns: int = 100,
            min_pulse_ns: int = 200, estop_limit_ns: int = 150) -> Analysis:
    validate(samples)
    if min(deadtime_ns, min_pulse_ns, estop_limit_ns) < 0:
        raise ValueError("limits must be nonnegative")

    violations: set[str] = set()
    deadtimes: list[int] = []
    pulses: list[int] = []
    high_on: int | None = None
    low_on: int | None = None
    high_off = samples[0].time_ns
    low_off = samples[0].time_ns
    estop_time: int | None = None
    shutdown_time: int | None = None

    for index, sample in enumerate(samples):
        previous = samples[index - 1] if index else sample

        if sample.high_gate and sample.low_gate:
            violations.add("OVERLAP")

        if index:
            # Falling edges are processed before rising edges at the same timestamp.
            if previous.high_gate and not sample.high_gate:
                high_off = sample.time_ns
                if high_on is not None:
                    width = sample.time_ns - high_on
                    pulses.append(width)
                    if width < min_pulse_ns:
                        violations.add("PULSE_HIGH")
                high_on = None
            if previous.low_gate and not sample.low_gate:
                low_off = sample.time_ns
                if low_on is not None:
                    width = sample.time_ns - low_on
                    pulses.append(width)
                    if width < min_pulse_ns:
                        violations.add("PULSE_LOW")
                low_on = None

            if not previous.high_gate and sample.high_gate:
                gap = sample.time_ns - low_off
                deadtimes.append(gap)
                if gap < deadtime_ns:
                    violations.add("DEADTIME_HIGH")
                high_on = sample.time_ns
            if not previous.low_gate and sample.low_gate:
                gap = sample.time_ns - high_off
                deadtimes.append(gap)
                if gap < deadtime_ns:
                    violations.add("DEADTIME_LOW")
                low_on = sample.time_ns

        if estop_time is None and sample.estop:
            estop_time = sample.time_ns
        if estop_time is not None and shutdown_time is None and not sample.high_gate and not sample.low_gate:
            shutdown_time = sample.time_ns

    if high_on is not None:
        violations.add("UNTERMINATED_HIGH")
    if low_on is not None:
        violations.add("UNTERMINATED_LOW")

    estop_latency = None
    if estop_time is not None:
        if shutdown_time is None:
            violations.add("ESTOP_RESPONSE")
        else:
            estop_latency = shutdown_time - estop_time
            if estop_latency > estop_limit_ns:
                violations.add("ESTOP_RESPONSE")

    ordered = tuple(sorted(violations))
    return Analysis(
        safe=not ordered,
        min_deadtime_ns=min(deadtimes) if deadtimes else None,
        min_pulse_ns=min(pulses) if pulses else None,
        estop_latency_ns=estop_latency,
        violations=ordered,
    )

