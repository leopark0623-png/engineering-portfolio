#!/usr/bin/env python3
"""Offline averaged-model simulation for a voltage-mode buck controller."""

from __future__ import annotations

import argparse
import csv
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    vin_v: float = 12.0
    vref_v: float = 5.0
    inductance_h: float = 100e-6
    capacitance_f: float = 470e-6
    series_resistance_ohm: float = 0.22
    load_before_ohm: float = 5.0
    load_after_ohm: float = 2.5
    step_time_s: float = 0.010
    duration_s: float = 0.030
    dt_s: float = 2e-6
    control_period_s: float = 20e-6
    kp: float = 0.085
    ki_per_s: float = 180.0
    duty_min: float = 0.02
    duty_max: float = 0.95


@dataclass(frozen=True)
class Sample:
    time_s: float
    load_ohm: float
    inductor_current_a: float
    output_voltage_v: float
    duty: float
    saturated: bool


def validate(config: Config) -> None:
    positive = {
        "vin_v": config.vin_v,
        "vref_v": config.vref_v,
        "inductance_h": config.inductance_h,
        "capacitance_f": config.capacitance_f,
        "load_before_ohm": config.load_before_ohm,
        "load_after_ohm": config.load_after_ohm,
        "duration_s": config.duration_s,
        "dt_s": config.dt_s,
        "control_period_s": config.control_period_s,
    }
    for name, value in positive.items():
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and positive")
    if config.series_resistance_ohm < 0:
        raise ValueError("series_resistance_ohm cannot be negative")
    if not 0 <= config.step_time_s < config.duration_s:
        raise ValueError("step_time_s must fall inside the simulation")
    if not 0 <= config.duty_min < config.duty_max <= 1:
        raise ValueError("duty limits must satisfy 0 <= min < max <= 1")
    if config.kp < 0 or config.ki_per_s < 0:
        raise ValueError("controller gains cannot be negative")
    ratio = config.control_period_s / config.dt_s
    if abs(ratio - round(ratio)) > 1e-9:
        raise ValueError("control_period_s must be an integer multiple of dt_s")
    steps = config.duration_s / config.dt_s
    if abs(steps - round(steps)) > 1e-9:
        raise ValueError("duration_s must be an integer multiple of dt_s")


def load_config(path: str | Path) -> Config:
    with Path(path).open(encoding="utf-8") as source:
        data = json.load(source)
    if not isinstance(data, dict):
        raise ValueError("configuration must be a JSON object")
    known = set(Config.__dataclass_fields__)
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"unknown configuration field: {sorted(unknown)[0]}")
    config = Config(**data)
    validate(config)
    return config


def equilibrium_duty(config: Config, load_ohm: float) -> float:
    return config.vref_v * (1.0 + config.series_resistance_ohm / load_ohm) / config.vin_v


def reference_reachable(config: Config, load_ohm: float) -> bool:
    required = equilibrium_duty(config, load_ohm)
    return config.duty_min <= required <= config.duty_max


def _derivatives(
    config: Config, current_a: float, voltage_v: float, duty: float, load_ohm: float
) -> tuple[float, float]:
    di_dt = (
        duty * config.vin_v
        - voltage_v
        - current_a * config.series_resistance_ohm
    ) / config.inductance_h
    dv_dt = (current_a - voltage_v / load_ohm) / config.capacitance_f
    return di_dt, dv_dt


def rk4_step(
    config: Config,
    current_a: float,
    voltage_v: float,
    duty: float,
    load_ohm: float,
    dt_s: float | None = None,
) -> tuple[float, float]:
    dt = config.dt_s if dt_s is None else dt_s
    k1_i, k1_v = _derivatives(config, current_a, voltage_v, duty, load_ohm)
    k2_i, k2_v = _derivatives(
        config, current_a + 0.5 * dt * k1_i, voltage_v + 0.5 * dt * k1_v, duty, load_ohm
    )
    k3_i, k3_v = _derivatives(
        config, current_a + 0.5 * dt * k2_i, voltage_v + 0.5 * dt * k2_v, duty, load_ohm
    )
    k4_i, k4_v = _derivatives(
        config, current_a + dt * k3_i, voltage_v + dt * k3_v, duty, load_ohm
    )
    return (
        current_a + dt * (k1_i + 2 * k2_i + 2 * k3_i + k4_i) / 6,
        voltage_v + dt * (k1_v + 2 * k2_v + 2 * k3_v + k4_v) / 6,
    )


def simulate(config: Config, closed_loop: bool = True) -> list[Sample]:
    validate(config)
    step_count = round(config.duration_s / config.dt_s)
    control_steps = round(config.control_period_s / config.dt_s)
    duty = equilibrium_duty(config, config.load_before_ohm)
    duty = min(max(duty, config.duty_min), config.duty_max)
    current = config.vref_v / config.load_before_ohm
    voltage = config.vref_v
    integral = duty / config.ki_per_s if config.ki_per_s > 0 else 0.0
    samples: list[Sample] = []

    for step in range(step_count + 1):
        time_s = step * config.dt_s
        load = (
            config.load_before_ohm
            if time_s < config.step_time_s
            else config.load_after_ohm
        )
        saturated = False
        if closed_loop and step % control_steps == 0:
            error = config.vref_v - voltage
            candidate_integral = integral + error * config.control_period_s
            raw = config.kp * error + config.ki_per_s * candidate_integral
            limited = min(max(raw, config.duty_min), config.duty_max)
            saturated = limited != raw
            drives_out = (raw > config.duty_max and error < 0) or (
                raw < config.duty_min and error > 0
            )
            if not saturated or drives_out:
                integral = candidate_integral
            raw = config.kp * error + config.ki_per_s * integral
            duty = min(max(raw, config.duty_min), config.duty_max)
            saturated = duty != raw
        samples.append(Sample(time_s, load, current, voltage, duty, saturated))
        if step < step_count:
            current, voltage = rk4_step(config, current, voltage, duty, load)
            if not math.isfinite(current) or not math.isfinite(voltage):
                raise RuntimeError("simulation became non-finite")
    return samples


def _settling_time(
    samples: list[Sample], step_time_s: float, target_v: float, tolerance_v: float
) -> float | None:
    after = [sample for sample in samples if sample.time_s >= step_time_s]
    last_outside = -1
    for index, sample in enumerate(after):
        if abs(sample.output_voltage_v - target_v) > tolerance_v:
            last_outside = index
    if last_outside == len(after) - 1:
        return None
    index = max(last_outside + 1, 0)
    return after[index].time_s - step_time_s


def metrics(config: Config, samples: list[Sample]) -> dict[str, float | bool | None]:
    after = [sample for sample in samples if sample.time_s >= config.step_time_s]
    tail_count = max(1, round(0.002 / config.dt_s))
    tail = after[-tail_count:]
    minimum = min(sample.output_voltage_v for sample in after)
    maximum = max(sample.output_voltage_v for sample in after)
    peak_deviation = max(abs(minimum - config.vref_v), abs(maximum - config.vref_v))
    return {
        "minimum_voltage_v": minimum,
        "maximum_voltage_v": maximum,
        "peak_deviation_v": peak_deviation,
        "final_voltage_v": sum(sample.output_voltage_v for sample in tail) / len(tail),
        "maximum_current_a": max(sample.inductor_current_a for sample in after),
        "settling_time_s_1pct": _settling_time(
            samples, config.step_time_s, config.vref_v, 0.01 * config.vref_v
        ),
        "saturation_fraction": sum(sample.saturated for sample in after) / len(after),
        "reference_reachable_after_step": reference_reachable(
            config, config.load_after_ohm
        ),
    }


def _sample_for_csv(samples: list[Sample], interval_s: float) -> list[Sample]:
    selected: list[Sample] = []
    next_time = 0.0
    for sample in samples:
        if sample.time_s + 1e-15 >= next_time:
            selected.append(sample)
            next_time += interval_s
    if selected[-1] != samples[-1]:
        selected.append(samples[-1])
    return selected


def write_csv(path: Path, open_loop: list[Sample], closed_loop: list[Sample]) -> None:
    open_rows = _sample_for_csv(open_loop, 0.0001)
    closed_rows = _sample_for_csv(closed_loop, 0.0001)
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(
            [
                "time_ms",
                "load_ohm",
                "open_voltage_v",
                "closed_voltage_v",
                "closed_current_a",
                "closed_duty",
            ]
        )
        for fixed, controlled in zip(open_rows, closed_rows, strict=True):
            writer.writerow(
                [
                    f"{controlled.time_s * 1000:.3f}",
                    f"{controlled.load_ohm:.6f}",
                    f"{fixed.output_voltage_v:.9f}",
                    f"{controlled.output_voltage_v:.9f}",
                    f"{controlled.inductor_current_a:.9f}",
                    f"{controlled.duty:.9f}",
                ]
            )


def render_svg(
    config: Config,
    open_loop: list[Sample],
    closed_loop: list[Sample],
    open_metrics: dict[str, object],
    closed_metrics: dict[str, object],
) -> str:
    width, height = 1040, 580
    left, top, chart_w, chart_h = 90, 150, 860, 300
    v_min = min(
        min(sample.output_voltage_v for sample in open_loop),
        min(sample.output_voltage_v for sample in closed_loop),
        config.vref_v - 0.1,
    )
    v_max = max(
        max(sample.output_voltage_v for sample in open_loop),
        max(sample.output_voltage_v for sample in closed_loop),
        config.vref_v + 0.1,
    )
    pad = max(0.05, 0.08 * (v_max - v_min))
    v_min -= pad
    v_max += pad

    def points(samples: list[Sample]) -> str:
        chosen = _sample_for_csv(samples, 0.00005)
        result = []
        for sample in chosen:
            x = left + chart_w * sample.time_s / config.duration_s
            y = top + chart_h * (v_max - sample.output_voltage_v) / (v_max - v_min)
            result.append(f"{x:.2f},{y:.2f}")
        return " ".join(result)

    step_x = left + chart_w * config.step_time_s / config.duration_s
    target_y = top + chart_h * (v_max - config.vref_v) / (v_max - v_min)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<style>text{{font-family:Inter,Arial,sans-serif;fill:#17324d}}.title{{font-size:27px;font-weight:700}}.sub{{font-size:15px;fill:#526779}}.label{{font-size:14px}}.value{{font-size:15px;font-weight:700}}.grid{{stroke:#d7e2e8;stroke-width:1}}</style>
<rect width="100%" height="100%" fill="#fbfdff"/>
<text x="50" y="52" class="title">Synthetic buck-converter load step</text>
<text x="50" y="82" class="sub">{config.vin_v:.1f} V input · {config.vref_v:.1f} V target · {config.load_before_ohm:.1f} Ω to {config.load_after_ohm:.1f} Ω at {config.step_time_s*1000:.1f} ms</text>
<text x="50" y="113" class="value">Fixed duty final: {float(open_metrics["final_voltage_v"]):.3f} V</text>
<text x="330" y="113" class="value">PI final: {float(closed_metrics["final_voltage_v"]):.3f} V</text>
<line x1="{left}" y1="{target_y:.2f}" x2="{left+chart_w}" y2="{target_y:.2f}" class="grid"/>
<line x1="{step_x:.2f}" y1="{top}" x2="{step_x:.2f}" y2="{top+chart_h}" stroke="#b55d2d" stroke-dasharray="6 5"/>
<polyline points="{points(open_loop)}" fill="none" stroke="#8a5a44" stroke-width="3"/>
<polyline points="{points(closed_loop)}" fill="none" stroke="#087f73" stroke-width="3"/>
<line x1="{left}" y1="{top+chart_h}" x2="{left+chart_w}" y2="{top+chart_h}" stroke="#8ca1ae"/>
<line x1="{left}" y1="{top}" x2="{left}" y2="{top+chart_h}" stroke="#8ca1ae"/>
<text x="{left-14}" y="{top+8}" text-anchor="end" class="label">{v_max:.2f} V</text>
<text x="{left-14}" y="{top+chart_h}" text-anchor="end" class="label">{v_min:.2f} V</text>
<text x="{step_x+8:.2f}" y="{top+24}" class="label">load step</text>
<line x1="110" y1="500" x2="150" y2="500" stroke="#8a5a44" stroke-width="3"/><text x="162" y="505" class="label">fixed initial duty</text>
<line x1="370" y1="500" x2="410" y2="500" stroke="#087f73" stroke-width="3"/><text x="422" y="505" class="label">sampled PI controller</text>
<text x="50" y="550" class="sub">Averaged continuous-conduction model. Values are simulated, not measured.</text>
</svg>
'''


def build_report(config: Config) -> dict[str, object]:
    open_loop = simulate(config, closed_loop=False)
    closed_loop = simulate(config, closed_loop=True)
    open_metrics = metrics(config, open_loop)
    closed_metrics = metrics(config, closed_loop)
    return {
        "model": "synthetic averaged continuous-conduction buck converter",
        "config": asdict(config),
        "fixed_duty": open_metrics,
        "closed_loop_pi": closed_metrics,
        "improvement": {
            "final_error_reduction_percent": 100
            * (
                abs(float(open_metrics["final_voltage_v"]) - config.vref_v)
                - abs(float(closed_metrics["final_voltage_v"]) - config.vref_v)
            )
            / abs(float(open_metrics["final_voltage_v"]) - config.vref_v),
            "peak_deviation_reduction_percent": 100
            * (
                float(open_metrics["peak_deviation_v"])
                - float(closed_metrics["peak_deviation_v"])
            )
            / float(open_metrics["peak_deviation_v"]),
        },
    }


def write_artifacts(config: Config, output_dir: Path) -> dict[str, object]:
    output_dir.mkdir(parents=True, exist_ok=True)
    open_loop = simulate(config, closed_loop=False)
    closed_loop = simulate(config, closed_loop=True)
    open_metrics = metrics(config, open_loop)
    closed_metrics = metrics(config, closed_loop)
    report = build_report(config)
    (output_dir / "summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    write_csv(output_dir / "response.csv", open_loop, closed_loop)
    (output_dir / "response.svg").write_text(
        render_svg(config, open_loop, closed_loop, open_metrics, closed_metrics),
        encoding="utf-8",
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--output", type=Path, default=Path("examples"))
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        report = write_artifacts(config, args.output)
    except (OSError, ValueError, TypeError, json.JSONDecodeError, RuntimeError) as error:
        parser.exit(2, f"buck-loop: {error}\n")
    fixed = report["fixed_duty"]
    closed = report["closed_loop_pi"]
    assert isinstance(fixed, dict) and isinstance(closed, dict)
    print(
        f"fixed duty {float(fixed['final_voltage_v']):.3f} V; "
        f"PI {float(closed['final_voltage_v']):.3f} V; "
        f"PI peak deviation {float(closed['peak_deviation_v']):.3f} V"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
