"""Independent Python model of a DC-link precharge controller and plant."""

from dataclasses import dataclass
from math import exp


SCENARIOS = {"normal", "open_resistor", "shorted_bus", "welded_main", "sensor_stuck"}


@dataclass(frozen=True)
class Config:
    pack_v: float = 400.0
    capacitance_f: float = 0.002
    precharge_ohm: float = 50.0
    dt_s: float = 0.001
    command_s: float = 0.010
    timeout_s: float = 0.500
    ready_ratio: float = 0.90
    max_current_a: float = 7.0
    ready_current_a: float = 1.0
    off_bus_limit_v: float = 20.0
    duration_s: float = 0.800

    def validate(self) -> None:
        positives = (self.pack_v, self.capacitance_f, self.precharge_ohm,
                     self.dt_s, self.timeout_s, self.duration_s)
        if any(value <= 0 for value in positives):
            raise ValueError("physical and timing parameters must be positive")
        if not 0 < self.ready_ratio < 1:
            raise ValueError("ready_ratio must be between zero and one")


def simulate(scenario: str, cfg: Config = Config()) -> tuple[dict, list[dict]]:
    cfg.validate()
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario}")
    state, fault = "OFF", "NONE"
    actual_v = cfg.pack_v if scenario == "welded_main" else 0.0
    precharge_closed = False
    main_closed = scenario == "welded_main"
    precharge_start = None
    trip_ms = main_close_ms = -1
    peak_current = 0.0
    overcurrent_samples = 0
    trace = []
    steps = round(cfg.duration_s / cfg.dt_s) + 1

    for index in range(steps):
        time_s = index * cfg.dt_s
        command = time_s >= cfg.command_s
        measured_v = 0.0 if scenario == "sensor_stuck" else actual_v
        current_a = 0.0
        if precharge_closed:
            if scenario == "open_resistor":
                current_a = 0.0
            else:
                current_a = (cfg.pack_v / cfg.precharge_ohm if scenario == "shorted_bus"
                             else (cfg.pack_v - actual_v) / cfg.precharge_ohm)
        peak_current = max(peak_current, current_a)
        overcurrent_samples = overcurrent_samples + 1 if current_a > cfg.max_current_a else 0

        if state == "OFF":
            if measured_v > cfg.off_bus_limit_v:
                state, fault = "FAULT", "WELDED_CONTACTOR"
                trip_ms = round(time_s * 1000)
            elif command:
                state, precharge_closed, precharge_start = "PRECHARGE", True, time_s
        elif state == "PRECHARGE":
            elapsed = time_s - precharge_start
            if overcurrent_samples >= 20:
                state, fault, trip_ms = "FAULT", "OVERCURRENT", round(time_s * 1000)
                precharge_closed = False
            elif elapsed >= cfg.timeout_s:
                state, fault, trip_ms = "FAULT", "PRECHARGE_TIMEOUT", round(time_s * 1000)
                precharge_closed = False
            elif (measured_v >= cfg.ready_ratio * cfg.pack_v
                  and current_a <= cfg.ready_current_a):
                state, main_closed, precharge_closed = "RUN", True, False
                main_close_ms = round(time_s * 1000)

        trace.append({
            "time_ms": round(time_s * 1000), "actual_bus_v": actual_v,
            "measured_bus_v": measured_v, "precharge_current_a": current_a,
            "state": state, "fault": fault,
            "precharge_closed": int(precharge_closed), "main_closed": int(main_closed),
        })

        if main_closed and scenario != "welded_main":
            actual_v = 0.0 if scenario == "shorted_bus" else cfg.pack_v
        elif precharge_closed:
            if scenario == "open_resistor":
                pass
            elif scenario == "shorted_bus":
                actual_v = 0.0
            else:
                decay = exp(-cfg.dt_s / (cfg.precharge_ohm * cfg.capacitance_f))
                actual_v = cfg.pack_v - (cfg.pack_v - actual_v) * decay

    return ({
        "scenario": scenario, "final_state": state, "fault": fault,
        "trip_ms": trip_ms, "main_close_ms": main_close_ms,
        "peak_current_a": peak_current, "final_bus_v": actual_v,
    }, trace)
