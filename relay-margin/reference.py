#!/usr/bin/env python3
"""Independent Python reference for the relay-margin C++ optimizer."""

from __future__ import annotations

import csv
import math
from pathlib import Path

CURVES = {
    "standard_inverse": (0.14, 0.02),
    "very_inverse": (13.5, 1.0),
    "extremely_inverse": (80.0, 2.0),
}


def load_devices(path: str | Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        for field in ("pickup_a", "tms", "tms_step", "tms_max"):
            row[field] = float(row[field])
    return rows


def base_time(device: dict, current_a: float) -> float:
    if current_a <= device["pickup_a"]:
        return math.inf
    k, alpha = CURVES[device["curve"]]
    return k / ((current_a / device["pickup_a"]) ** alpha - 1.0)


def trip_time(device: dict, current_a: float) -> float:
    return device["tms"] * base_time(device, current_a)


def log_sweep(low_a: float, high_a: float, points: int) -> list[float]:
    ratio = high_a / low_a
    return [low_a * ratio ** (i / (points - 1)) for i in range(points)]


def brute_force(devices: list[dict], currents: list[float], margin_s: float) -> tuple[list[dict], list[dict]]:
    """Try every quantized TMS. This intentionally does not use the C++ bound equation."""
    tuned = [dict(row) for row in devices]
    pairs = []
    for index, upstream in enumerate(tuned):
        if not upstream["downstream"]:
            continue
        downstream_index = next((i for i, row in enumerate(tuned)
                                 if row["name"] == upstream["downstream"]), None)
        if downstream_index is None or downstream_index >= index:
            raise ValueError("invalid downstream ordering")
        downstream = tuned[downstream_index]
        candidates = []
        steps = math.floor((upstream["tms_max"] - upstream["tms"]) / upstream["tms_step"] + 1e-10)
        for step in range(steps + 1):
            trial = upstream["tms"] + step * upstream["tms_step"]
            gaps = [
                trial * base_time(upstream, current) - trip_time(downstream, current)
                for current in currents
                if math.isfinite(base_time(upstream, current)) and math.isfinite(trip_time(downstream, current))
            ]
            if gaps and min(gaps) + 1e-10 >= margin_s:
                candidates.append((trial, min(gaps)))
                break
        if not candidates:
            raise ValueError("no feasible TMS")
        upstream["tms"] = candidates[0][0]
        pairs.append({"upstream": upstream["name"], "downstream": downstream["name"],
                      "tuned_tms": upstream["tms"], "minimum_margin_s": candidates[0][1]})
    return tuned, pairs

