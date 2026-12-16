#!/usr/bin/env python3
"""Offline PDN impedance sweep with discrete damping search and tolerance trials."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from dataclasses import asdict, dataclass, replace
from pathlib import Path


@dataclass(frozen=True)
class Capacitor:
    name: str
    capacitance_f: float
    esr_ohm: float
    esl_h: float
    count: int = 1


@dataclass(frozen=True)
class DampingCandidate:
    name: str
    capacitance_f: float
    esl_h: float
    esr_options_ohm: tuple[float, ...]


@dataclass(frozen=True)
class Config:
    source_r_ohm: float
    source_l_h: float
    plane_r_ohm: float
    plane_l_h: float
    frequency_start_hz: float
    frequency_stop_hz: float
    points: int
    target_impedance_ohm: float
    tolerance_trials: int
    seed: int
    capacitance_tolerance: float
    inductance_tolerance: float
    resistance_tolerance: float
    capacitors: tuple[Capacitor, ...]
    damping_candidate: DampingCandidate


def validate(config: Config) -> None:
    positive = {
        "source_r_ohm": config.source_r_ohm,
        "source_l_h": config.source_l_h,
        "frequency_start_hz": config.frequency_start_hz,
        "frequency_stop_hz": config.frequency_stop_hz,
        "target_impedance_ohm": config.target_impedance_ohm,
    }
    for name, value in positive.items():
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and positive")
    if config.plane_r_ohm < 0 or config.plane_l_h < 0:
        raise ValueError("plane resistance and inductance cannot be negative")
    if config.frequency_stop_hz <= config.frequency_start_hz:
        raise ValueError("frequency_stop_hz must exceed frequency_start_hz")
    if config.points < 3:
        raise ValueError("points must be at least 3")
    if config.tolerance_trials < 1:
        raise ValueError("tolerance_trials must be positive")
    for name, value in (
        ("capacitance_tolerance", config.capacitance_tolerance),
        ("inductance_tolerance", config.inductance_tolerance),
        ("resistance_tolerance", config.resistance_tolerance),
    ):
        if not 0 <= value < 1:
            raise ValueError(f"{name} must be in [0, 1)")
    if not config.capacitors:
        raise ValueError("capacitors must not be empty")
    seen: set[str] = set()
    for capacitor in config.capacitors:
        _validate_capacitor(capacitor)
        if capacitor.name in seen:
            raise ValueError(f"duplicate capacitor name: {capacitor.name}")
        seen.add(capacitor.name)
    candidate = config.damping_candidate
    if (
        not candidate.name
        or candidate.capacitance_f <= 0
        or candidate.esl_h <= 0
        or not candidate.esr_options_ohm
        or any(value <= 0 for value in candidate.esr_options_ohm)
    ):
        raise ValueError("damping candidate values must be positive and non-empty")


def _validate_capacitor(capacitor: Capacitor) -> None:
    if not capacitor.name:
        raise ValueError("capacitor name must not be empty")
    if (
        capacitor.capacitance_f <= 0
        or capacitor.esr_ohm <= 0
        or capacitor.esl_h <= 0
        or capacitor.count < 1
    ):
        raise ValueError(f"{capacitor.name} values must be positive")


def load_config(path: str | Path) -> Config:
    with Path(path).open(encoding="utf-8") as source:
        raw = json.load(source)
    if not isinstance(raw, dict):
        raise ValueError("configuration must be a JSON object")
    allowed = set(Config.__dataclass_fields__)
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"unknown configuration field: {sorted(unknown)[0]}")
    capacitor_rows = raw.get("capacitors")
    candidate_row = raw.get("damping_candidate")
    if not isinstance(capacitor_rows, list) or not isinstance(candidate_row, dict):
        raise ValueError("capacitors and damping_candidate must be structured values")
    data = dict(raw)
    data["capacitors"] = tuple(Capacitor(**row) for row in capacitor_rows)
    candidate_data = dict(candidate_row)
    candidate_data["esr_options_ohm"] = tuple(candidate_data["esr_options_ohm"])
    data["damping_candidate"] = DampingCandidate(**candidate_data)
    config = Config(**data)
    validate(config)
    return config


def logspace(start_hz: float, stop_hz: float, points: int) -> list[float]:
    start = math.log10(start_hz)
    step = (math.log10(stop_hz) - start) / (points - 1)
    return [10 ** (start + index * step) for index in range(points)]


def capacitor_impedance(capacitor: Capacitor, frequency_hz: float) -> complex:
    omega = 2 * math.pi * frequency_hz
    return complex(
        capacitor.esr_ohm,
        omega * capacitor.esl_h - 1 / (omega * capacitor.capacitance_f),
    )


def total_impedance(
    config: Config,
    frequency_hz: float,
    capacitors: tuple[Capacitor, ...] | None = None,
) -> complex:
    parts = config.capacitors if capacitors is None else capacitors
    omega = 2 * math.pi * frequency_hz
    source = complex(config.source_r_ohm, omega * config.source_l_h)
    admittance = 1 / source
    for capacitor in parts:
        admittance += capacitor.count / capacitor_impedance(capacitor, frequency_hz)
    parallel = 1 / admittance
    return complex(config.plane_r_ohm, omega * config.plane_l_h) + parallel


def sweep(
    config: Config, capacitors: tuple[Capacitor, ...] | None = None
) -> list[tuple[float, float]]:
    return [
        (frequency, abs(total_impedance(config, frequency, capacitors)))
        for frequency in logspace(
            config.frequency_start_hz, config.frequency_stop_hz, config.points
        )
    ]


def sweep_metrics(config: Config, values: list[tuple[float, float]]) -> dict[str, float]:
    peak_frequency, peak_impedance = max(values, key=lambda item: item[1])
    minimum_frequency, minimum_impedance = min(values, key=lambda item: item[1])
    passing = sum(
        impedance <= config.target_impedance_ohm for _, impedance in values
    )
    return {
        "peak_impedance_ohm": peak_impedance,
        "peak_frequency_hz": peak_frequency,
        "minimum_impedance_ohm": minimum_impedance,
        "minimum_frequency_hz": minimum_frequency,
        "points_at_or_below_target_percent": 100 * passing / len(values),
    }


def damping_capacitor(config: Config, esr_ohm: float) -> Capacitor:
    candidate = config.damping_candidate
    return Capacitor(
        candidate.name,
        candidate.capacitance_f,
        esr_ohm,
        candidate.esl_h,
        1,
    )


def choose_damping(config: Config) -> tuple[Capacitor, list[dict[str, float]]]:
    results = []
    for esr in config.damping_candidate.esr_options_ohm:
        capacitor = damping_capacitor(config, esr)
        metrics = sweep_metrics(config, sweep(config, config.capacitors + (capacitor,)))
        results.append(
            {
                "esr_ohm": esr,
                "peak_impedance_ohm": metrics["peak_impedance_ohm"],
                "peak_frequency_hz": metrics["peak_frequency_hz"],
            }
        )
    best = min(results, key=lambda row: (row["peak_impedance_ohm"], row["esr_ohm"]))
    return damping_capacitor(config, best["esr_ohm"]), results


def _vary(value: float, tolerance: float, generator: random.Random) -> float:
    return value * generator.uniform(1 - tolerance, 1 + tolerance)


def _sample_config(config: Config, generator: random.Random) -> Config:
    sampled = tuple(
        replace(
            capacitor,
            capacitance_f=_vary(
                capacitor.capacitance_f, config.capacitance_tolerance, generator
            ),
            esr_ohm=_vary(
                capacitor.esr_ohm, config.resistance_tolerance, generator
            ),
            esl_h=_vary(
                capacitor.esl_h, config.inductance_tolerance, generator
            ),
        )
        for capacitor in config.capacitors
    )
    return replace(
        config,
        source_r_ohm=_vary(
            config.source_r_ohm, config.resistance_tolerance, generator
        ),
        source_l_h=_vary(
            config.source_l_h, config.inductance_tolerance, generator
        ),
        plane_r_ohm=_vary(
            config.plane_r_ohm, config.resistance_tolerance, generator
        )
        if config.plane_r_ohm
        else 0.0,
        plane_l_h=_vary(
            config.plane_l_h, config.inductance_tolerance, generator
        )
        if config.plane_l_h
        else 0.0,
        capacitors=sampled,
    )


def tolerance_trials(
    config: Config, damping: Capacitor
) -> list[dict[str, float]]:
    generator = random.Random(config.seed)
    rows = []
    for trial in range(config.tolerance_trials):
        sampled = _sample_config(config, generator)
        sampled_damping = replace(
            damping,
            capacitance_f=_vary(
                damping.capacitance_f, config.capacitance_tolerance, generator
            ),
            esr_ohm=_vary(
                damping.esr_ohm, config.resistance_tolerance, generator
            ),
            esl_h=_vary(damping.esl_h, config.inductance_tolerance, generator),
        )
        baseline = sweep_metrics(sampled, sweep(sampled))
        damped = sweep_metrics(
            sampled, sweep(sampled, sampled.capacitors + (sampled_damping,))
        )
        rows.append(
            {
                "trial": float(trial),
                "baseline_peak_ohm": baseline["peak_impedance_ohm"],
                "damped_peak_ohm": damped["peak_impedance_ohm"],
            }
        )
    return rows


def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(fraction * len(ordered)) - 1)
    return ordered[index]


def tolerance_summary(rows: list[dict[str, float]]) -> dict[str, object]:
    baseline = [row["baseline_peak_ohm"] for row in rows]
    damped = [row["damped_peak_ohm"] for row in rows]
    return {
        "baseline": {
            "p95_peak_ohm": _percentile(baseline, 0.95),
            "worst_peak_ohm": max(baseline),
        },
        "damped": {
            "p95_peak_ohm": _percentile(damped, 0.95),
            "worst_peak_ohm": max(damped),
        },
        "trials": len(rows),
    }


def render_svg(
    config: Config,
    baseline: list[tuple[float, float]],
    damped: list[tuple[float, float]],
    chosen: Capacitor,
) -> str:
    width, height = 1040, 590
    left, top, chart_w, chart_h = 100, 145, 850, 330
    all_values = [value for _, value in baseline + damped] + [
        config.target_impedance_ohm
    ]
    y_min = 10 ** math.floor(math.log10(min(all_values)))
    y_max = 10 ** math.ceil(math.log10(max(all_values)))
    x0 = math.log10(config.frequency_start_hz)
    x1 = math.log10(config.frequency_stop_hz)
    y0 = math.log10(y_min)
    y1 = math.log10(y_max)

    def points(values: list[tuple[float, float]]) -> str:
        result = []
        for frequency, impedance in values:
            x = left + chart_w * (math.log10(frequency) - x0) / (x1 - x0)
            y = top + chart_h * (y1 - math.log10(impedance)) / (y1 - y0)
            result.append(f"{x:.2f},{y:.2f}")
        return " ".join(result)

    target_y = top + chart_h * (
        y1 - math.log10(config.target_impedance_ohm)
    ) / (y1 - y0)
    baseline_metric = sweep_metrics(config, baseline)
    damped_metric = sweep_metrics(config, damped)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<style>text{{font-family:Inter,Arial,sans-serif;fill:#17324d}}.title{{font-size:27px;font-weight:700}}.sub{{font-size:15px;fill:#526779}}.label{{font-size:14px}}.value{{font-size:15px;font-weight:700}}.grid{{stroke:#d7e2e8;stroke-width:1}}</style>
<rect width="100%" height="100%" fill="#fbfdff"/>
<text x="50" y="50" class="title">Synthetic PDN impedance sweep</text>
<text x="50" y="80" class="sub">{config.frequency_start_hz:.0f} Hz to {config.frequency_stop_hz/1e6:.0f} MHz · chosen damping ESR {chosen.esr_ohm*1000:.0f} mΩ</text>
<text x="50" y="112" class="value">Peak {baseline_metric["peak_impedance_ohm"]:.3f} Ω → {damped_metric["peak_impedance_ohm"]:.3f} Ω</text>
<line x1="{left}" y1="{target_y:.2f}" x2="{left+chart_w}" y2="{target_y:.2f}" stroke="#b42318" stroke-dasharray="7 5"/>
<polyline points="{points(baseline)}" fill="none" stroke="#9c684f" stroke-width="3"/>
<polyline points="{points(damped)}" fill="none" stroke="#087f73" stroke-width="3"/>
<line x1="{left}" y1="{top+chart_h}" x2="{left+chart_w}" y2="{top+chart_h}" stroke="#8ca1ae"/>
<line x1="{left}" y1="{top}" x2="{left}" y2="{top+chart_h}" stroke="#8ca1ae"/>
<text x="{left-12}" y="{top+6}" text-anchor="end" class="label">{y_max:g} Ω</text>
<text x="{left-12}" y="{top+chart_h}" text-anchor="end" class="label">{y_min:g} Ω</text>
<text x="{left+chart_w-8}" y="{target_y-8:.2f}" text-anchor="end" class="label">target {config.target_impedance_ohm:.3f} Ω</text>
<line x1="105" y1="520" x2="145" y2="520" stroke="#9c684f" stroke-width="3"/><text x="157" y="525" class="label">baseline network</text>
<line x1="340" y1="520" x2="380" y2="520" stroke="#087f73" stroke-width="3"/><text x="392" y="525" class="label">with damping candidate</text>
<text x="50" y="565" class="sub">Lumped RLC model with synthetic values. No VNA or oscilloscope measurement.</text>
</svg>
'''


def build_report(config: Config) -> dict[str, object]:
    chosen, candidates = choose_damping(config)
    baseline_values = sweep(config)
    damped_values = sweep(config, config.capacitors + (chosen,))
    trials = tolerance_trials(config, chosen)
    baseline = sweep_metrics(config, baseline_values)
    damped = sweep_metrics(config, damped_values)
    return {
        "model": "synthetic lumped RLC power-distribution network",
        # Normalize tuples to JSON arrays so the in-memory report is identical
        # to the persisted, independently reloadable artifact.
        "config": json.loads(json.dumps(asdict(config))),
        "chosen_damping": asdict(chosen),
        "candidate_results": candidates,
        "nominal": {"baseline": baseline, "damped": damped},
        "tolerance": tolerance_summary(trials),
        "improvement": {
            "nominal_peak_reduction_percent": 100
            * (baseline["peak_impedance_ohm"] - damped["peak_impedance_ohm"])
            / baseline["peak_impedance_ohm"]
        },
    }


def write_artifacts(config: Config, output_dir: Path) -> dict[str, object]:
    chosen, _ = choose_damping(config)
    baseline = sweep(config)
    damped = sweep(config, config.capacitors + (chosen,))
    trials = tolerance_trials(config, chosen)
    report = build_report(config)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    with (output_dir / "sweep.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(["frequency_hz", "baseline_ohm", "damped_ohm"])
        for base, improved in zip(baseline, damped, strict=True):
            writer.writerow([f"{base[0]:.9g}", f"{base[1]:.12g}", f"{improved[1]:.12g}"])
    with (output_dir / "tolerance.csv").open(
        "w", newline="", encoding="utf-8"
    ) as output:
        writer = csv.DictWriter(output, fieldnames=list(trials[0]))
        writer.writeheader()
        writer.writerows(trials)
    (output_dir / "impedance.svg").write_text(
        render_svg(config, baseline, damped, chosen), encoding="utf-8"
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--output", type=Path, default=Path("examples"))
    args = parser.parse_args(argv)
    try:
        report = write_artifacts(load_config(args.config), args.output)
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        parser.exit(2, f"pdn-sweep: {error}\n")
    nominal = report["nominal"]
    assert isinstance(nominal, dict)
    baseline = nominal["baseline"]
    damped = nominal["damped"]
    assert isinstance(baseline, dict) and isinstance(damped, dict)
    print(
        f"nominal peak {baseline['peak_impedance_ohm']:.4f} -> "
        f"{damped['peak_impedance_ohm']:.4f} ohm"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
