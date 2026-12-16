"""Cycle-accurate reference model for a toggle pulse synchronizer."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    event_count: int
    gap_cycles: int
    start_phase_ns: int
    src_period_ns: int = 6
    dst_period_ns: int = 20
    dst_phase_ns: int = 3

    def validate(self) -> None:
        if self.event_count < 1:
            raise ValueError("event_count must be positive")
        if self.gap_cycles < 0:
            raise ValueError("gap_cycles must be non-negative")
        if self.src_period_ns < 1 or self.dst_period_ns < 1:
            raise ValueError("clock periods must be positive")
        if self.start_phase_ns < 0:
            raise ValueError("start_phase_ns must be non-negative")


def simulate(s: Scenario) -> dict[str, int]:
    """Sample the source toggle on destination edges using RTL update order."""
    s.validate()
    separation = (s.gap_cycles + 2) * s.src_period_ns
    events = [s.start_phase_ns + s.src_period_ns + i * separation
              for i in range(s.event_count)]
    end_time = events[-1] + 6 * s.dst_period_ns
    destination_edges = range(s.dst_phase_ns, end_time + 1, s.dst_period_ns)

    src_toggle = 0
    sync_meta = 0
    sync_value = 0
    sync_value_d = 0
    received = 0
    event_index = 0

    for edge in destination_edges:
        while event_index < len(events) and events[event_index] <= edge:
            src_toggle ^= 1
            event_index += 1

        old_meta = sync_meta
        old_value = sync_value
        old_delayed = sync_value_d
        sync_meta = src_toggle
        sync_value = old_meta
        sync_value_d = old_value
        received += old_value ^ old_delayed

    return {
        "sent": s.event_count,
        "received": received,
        "lost": s.event_count - received,
        "separation_ns": separation,
    }
