#!/usr/bin/env python3
"""Deterministic Classic CAN deadline replay and phase-planning tool."""

from __future__ import annotations

import argparse
import csv
import heapq
import json
import math
from dataclasses import dataclass, replace
from pathlib import Path


@dataclass(frozen=True)
class Message:
    name: str
    can_id: int
    payload_bytes: int
    period_us: int
    deadline_us: int
    phase_us: int = 0


@dataclass(frozen=True)
class Config:
    bitrate_bps: int
    horizon_us: int
    phase_grid_us: int
    messages: tuple[Message, ...]


@dataclass(frozen=True)
class FrameResult:
    name: str
    can_id: int
    sequence: int
    release_us: int
    start_us: int
    finish_us: int
    deadline_us: int
    transmission_us: int

    @property
    def latency_us(self) -> int:
        return self.finish_us - self.release_us

    @property
    def lateness_us(self) -> int:
        return self.finish_us - self.deadline_us

    @property
    def missed(self) -> bool:
        return self.lateness_us > 0


def frame_bits(payload_bytes: int) -> int:
    if not isinstance(payload_bytes, int) or not 0 <= payload_bytes <= 8:
        raise ValueError("payload_bytes must be an integer from 0 to 8")
    stuffed_region = 34 + 8 * payload_bytes
    stuff_bits = (stuffed_region - 1) // 4
    return 47 + 8 * payload_bytes + stuff_bits


def transmission_time_us(message: Message, bitrate_bps: int) -> int:
    if bitrate_bps <= 0:
        raise ValueError("bitrate_bps must be positive")
    return math.ceil(1_000_000 * frame_bits(message.payload_bytes) / bitrate_bps)


def validate(config: Config) -> None:
    if config.bitrate_bps <= 0:
        raise ValueError("bitrate_bps must be positive")
    if config.horizon_us <= 0:
        raise ValueError("horizon_us must be positive")
    if config.phase_grid_us <= 0:
        raise ValueError("phase_grid_us must be positive")
    if not config.messages:
        raise ValueError("messages must not be empty")
    ids: set[int] = set()
    names: set[str] = set()
    for message in config.messages:
        if not message.name:
            raise ValueError("message name must not be empty")
        if message.name in names:
            raise ValueError(f"duplicate message name: {message.name}")
        names.add(message.name)
        if not 0 <= message.can_id <= 0x7FF:
            raise ValueError(f"{message.name} has an invalid 11-bit CAN ID")
        if message.can_id in ids:
            raise ValueError(f"duplicate CAN ID: {message.can_id:#x}")
        ids.add(message.can_id)
        frame_bits(message.payload_bytes)
        if message.period_us <= 0 or message.deadline_us <= 0:
            raise ValueError(f"{message.name} period and deadline must be positive")
        if not 0 <= message.phase_us < message.period_us:
            raise ValueError(f"{message.name} phase must be inside its period")


def load_config(path: str | Path) -> Config:
    with Path(path).open(encoding="utf-8") as source:
        raw = json.load(source)
    if not isinstance(raw, dict):
        raise ValueError("configuration must be a JSON object")
    allowed = {"bitrate_bps", "horizon_us", "phase_grid_us", "messages"}
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"unknown configuration field: {sorted(unknown)[0]}")
    raw_messages = raw.get("messages")
    if not isinstance(raw_messages, list):
        raise ValueError("messages must be a list")
    messages: list[Message] = []
    for index, item in enumerate(raw_messages):
        if not isinstance(item, dict):
            raise ValueError(f"message {index} must be an object")
        values = dict(item)
        can_id = values.get("can_id")
        if isinstance(can_id, str):
            values["can_id"] = int(can_id, 0)
        messages.append(Message(**values))
    config = Config(
        bitrate_bps=raw["bitrate_bps"],
        horizon_us=raw["horizon_us"],
        phase_grid_us=raw["phase_grid_us"],
        messages=tuple(messages),
    )
    validate(config)
    return config


def bus_load(config: Config) -> float:
    return sum(
        transmission_time_us(message, config.bitrate_bps) / message.period_us
        for message in config.messages
    )


def replay(config: Config) -> list[FrameResult]:
    validate(config)
    pending: list[tuple[int, int, int, Message]] = []
    serial = 0
    for message in config.messages:
        sequence = 0
        release = message.phase_us
        while release < config.horizon_us:
            pending.append((release, serial, sequence, message))
            serial += 1
            sequence += 1
            release = message.phase_us + sequence * message.period_us
    pending.sort(key=lambda item: (item[0], item[1]))

    ready: list[tuple[int, int, int, int, Message]] = []
    cursor = 0
    current = 0
    results: list[FrameResult] = []
    while cursor < len(pending) or ready:
        if not ready and cursor < len(pending) and pending[cursor][0] > current:
            current = pending[cursor][0]
        while cursor < len(pending) and pending[cursor][0] <= current:
            release, order, sequence, message = pending[cursor]
            heapq.heappush(
                ready, (message.can_id, release, order, sequence, message)
            )
            cursor += 1
        can_id, release, _, sequence, message = heapq.heappop(ready)
        duration = transmission_time_us(message, config.bitrate_bps)
        start = current
        finish = start + duration
        results.append(
            FrameResult(
                name=message.name,
                can_id=can_id,
                sequence=sequence,
                release_us=release,
                start_us=start,
                finish_us=finish,
                deadline_us=release + message.deadline_us,
                transmission_us=duration,
            )
        )
        current = finish
    return results


def summarize(config: Config, results: list[FrameResult]) -> dict[str, object]:
    by_name: dict[str, list[FrameResult]] = {
        message.name: [] for message in config.messages
    }
    for frame in results:
        by_name[frame.name].append(frame)
    message_results = {}
    for message in config.messages:
        frames = by_name[message.name]
        worst = max(frames, key=lambda frame: frame.latency_us)
        message_results[message.name] = {
            "can_id": f"0x{message.can_id:03X}",
            "phase_us": message.phase_us,
            "frames": len(frames),
            "transmission_us": transmission_time_us(message, config.bitrate_bps),
            "worst_latency_us": worst.latency_us,
            "deadline_us": message.deadline_us,
            "deadline_misses": sum(frame.missed for frame in frames),
        }
    misses = [frame for frame in results if frame.missed]
    worst_ratio = max(
        frame.latency_us
        / next(m.deadline_us for m in config.messages if m.name == frame.name)
        for frame in results
    )
    return {
        "bus_load_percent": 100 * bus_load(config),
        "total_frames": len(results),
        "deadline_misses": len(misses),
        "maximum_lateness_us": max((frame.lateness_us for frame in misses), default=0),
        "maximum_deadline_ratio": worst_ratio,
        "messages": message_results,
    }


def _score(config: Config) -> tuple[float, ...]:
    results = replay(config)
    summary = summarize(config, results)
    total_latency = sum(frame.latency_us for frame in results)
    return (
        float(summary["deadline_misses"]),
        float(summary["maximum_lateness_us"]),
        float(summary["maximum_deadline_ratio"]),
        float(total_latency),
    )


def plan_phases(config: Config, passes: int = 3) -> Config:
    validate(config)
    messages = list(config.messages)
    for _ in range(passes):
        changed = False
        for message_index in sorted(
            range(len(messages)), key=lambda index: messages[index].can_id, reverse=True
        ):
            message = messages[message_index]
            candidates = set(range(0, message.period_us, config.phase_grid_us))
            candidates.add(message.phase_us)
            best_phase = message.phase_us
            best_score: tuple[float, ...] | None = None
            for phase in sorted(candidates):
                trial_messages = list(messages)
                trial_messages[message_index] = replace(message, phase_us=phase)
                trial = replace(config, messages=tuple(trial_messages))
                score = _score(trial) + (float(phase),)
                if best_score is None or score < best_score:
                    best_score = score
                    best_phase = phase
            if best_phase != message.phase_us:
                messages[message_index] = replace(message, phase_us=best_phase)
                changed = True
        if not changed:
            break
    return replace(config, messages=tuple(messages))


def write_trace(path: Path, baseline: list[FrameResult], planned: list[FrameResult]) -> None:
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(
            [
                "schedule",
                "name",
                "can_id",
                "sequence",
                "release_us",
                "start_us",
                "finish_us",
                "latency_us",
                "deadline_us",
                "missed",
            ]
        )
        for schedule_name, frames in (("baseline", baseline), ("planned", planned)):
            for frame in frames:
                writer.writerow(
                    [
                        schedule_name,
                        frame.name,
                        f"0x{frame.can_id:03X}",
                        frame.sequence,
                        frame.release_us,
                        frame.start_us,
                        frame.finish_us,
                        frame.latency_us,
                        frame.deadline_us,
                        str(frame.missed).lower(),
                    ]
                )


def render_svg(report: dict[str, object]) -> str:
    baseline = report["baseline"]
    planned = report["planned"]
    assert isinstance(baseline, dict) and isinstance(planned, dict)
    base_messages = baseline["messages"]
    plan_messages = planned["messages"]
    assert isinstance(base_messages, dict) and isinstance(plan_messages, dict)
    names = list(base_messages)
    width = 1040
    height = 190 + 58 * len(names)
    left, chart_w = 255, 650
    max_deadline = max(
        float(item["deadline_us"]) for item in base_messages.values()  # type: ignore[union-attr]
    )
    rows = []
    for index, name in enumerate(names):
        base = base_messages[name]
        plan = plan_messages[name]
        assert isinstance(base, dict) and isinstance(plan, dict)
        y = 165 + index * 58
        deadline = float(base["deadline_us"])
        scale = chart_w / max_deadline
        base_w = float(base["worst_latency_us"]) * scale
        plan_w = float(plan["worst_latency_us"]) * scale
        deadline_x = left + deadline * scale
        rows.append(
            f'<text x="45" y="{y + 5}" class="label">{name}</text>'
            f'<rect x="{left}" y="{y - 16}" width="{base_w:.1f}" height="13" rx="3" fill="#9c684f"/>'
            f'<rect x="{left}" y="{y + 4}" width="{plan_w:.1f}" height="13" rx="3" fill="#087f73"/>'
            f'<line x1="{deadline_x:.1f}" y1="{y - 22}" x2="{deadline_x:.1f}" y2="{y + 22}" stroke="#b42318" stroke-width="2"/>'
            f'<text x="{left + chart_w + 18}" y="{y + 5}" class="small">{int(base["worst_latency_us"])} → {int(plan["worst_latency_us"])} µs</text>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<style>text{{font-family:Inter,Arial,sans-serif;fill:#17324d}}.title{{font-size:27px;font-weight:700}}.sub{{font-size:15px;fill:#526779}}.label{{font-size:14px;font-weight:650}}.small{{font-size:13px}} </style>
<rect width="100%" height="100%" fill="#fbfdff"/>
<text x="45" y="48" class="title">Synthetic CAN deadline replay</text>
<text x="45" y="78" class="sub">{report["bitrate_bps"]} bit/s · {float(baseline["bus_load_percent"]):.1f}% modeled worst-case bus load · red marker is each deadline</text>
<rect x="45" y="103" width="34" height="10" rx="2" fill="#9c684f"/><text x="88" y="113" class="small">all phases zero</text>
<rect x="230" y="103" width="34" height="10" rx="2" fill="#087f73"/><text x="273" y="113" class="small">planned phases</text>
<text x="500" y="113" class="label">misses {baseline["deadline_misses"]} → {planned["deadline_misses"]}</text>
{''.join(rows)}
<text x="45" y="{height - 28}" class="sub">Worst-case bit-stuffing model and synthetic periodic traffic. No physical bus capture.</text>
</svg>
'''


def build_report(config: Config, planned: Config) -> dict[str, object]:
    baseline_frames = replay(config)
    planned_frames = replay(planned)
    return {
        "model": "synthetic periodic Classic CAN with 11-bit identifiers",
        "bitrate_bps": config.bitrate_bps,
        "horizon_us": config.horizon_us,
        "frame_bit_model": "47 + 8*payload + floor((34 + 8*payload - 1)/4)",
        "baseline": summarize(config, baseline_frames),
        "planned": summarize(planned, planned_frames),
        "planned_phases_us": {
            message.name: message.phase_us for message in planned.messages
        },
    }


def write_artifacts(config: Config, output_dir: Path) -> dict[str, object]:
    planned = plan_phases(config)
    baseline_frames = replay(config)
    planned_frames = replay(planned)
    report = build_report(config, planned)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    write_trace(output_dir / "trace.csv", baseline_frames, planned_frames)
    (output_dir / "latency.svg").write_text(render_svg(report), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--output", type=Path, default=Path("examples"))
    args = parser.parse_args(argv)
    try:
        report = write_artifacts(load_config(args.config), args.output)
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        parser.exit(2, f"can-deadline: {error}\n")
    baseline = report["baseline"]
    planned = report["planned"]
    assert isinstance(baseline, dict) and isinstance(planned, dict)
    print(
        f"bus load {float(baseline['bus_load_percent']):.1f}%; "
        f"deadline misses {baseline['deadline_misses']} -> {planned['deadline_misses']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
