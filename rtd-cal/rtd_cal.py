"""Synthetic PT100, three-wire compensation, and ADC conversion model."""

from __future__ import annotations

import math
from dataclasses import dataclass


R0 = 100.0
A = 3.9083e-3
B = -5.775e-7
C = -4.183e-12
ADC_MAX = 65535
NOMINAL_CURRENT_A = 0.75e-3
NOMINAL_GAIN = 8.0
NOMINAL_VREF_V = 2.5


@dataclass(frozen=True)
class MeasurementCase:
    temperature_c: float
    lead_high_ohm: float
    lead_sense_ohm: float
    lead_return_ohm: float
    current_a: float = NOMINAL_CURRENT_A
    gain: float = NOMINAL_GAIN
    vref_v: float = NOMINAL_VREF_V
    offset_total_lsb: float = 0.0
    offset_lead_lsb: float = 0.0


@dataclass(frozen=True)
class MeasurementResult:
    total_code: int
    lead_code: int
    resistance_ohm: float | None
    temperature_c: float | None
    uncompensated_temperature_c: float | None
    status: str


def resistance_from_temperature(temperature_c: float) -> float:
    if not -200.0 <= temperature_c <= 850.0:
        raise ValueError("temperature is outside the modeled -200 to 850 C range")
    if temperature_c >= 0:
        return R0 * (1 + A * temperature_c + B * temperature_c**2)
    return R0 * (1 + A * temperature_c + B * temperature_c**2
                 + C * (temperature_c - 100) * temperature_c**3)


def temperature_from_resistance(resistance_ohm: float) -> float:
    minimum = resistance_from_temperature(-200.0)
    maximum = resistance_from_temperature(850.0)
    if not minimum <= resistance_ohm <= maximum:
        raise ValueError("resistance is outside the modeled PT100 range")
    low, high = -200.0, 850.0
    for _ in range(80):
        midpoint = (low + high) / 2
        if resistance_from_temperature(midpoint) < resistance_ohm:
            low = midpoint
        else:
            high = midpoint
    return (low + high) / 2


def ideal_compensated_resistance(rtd_ohm: float, lead_high_ohm: float,
                                 lead_sense_ohm: float, lead_return_ohm: float) -> float:
    total_path = rtd_ohm + lead_high_ohm + lead_return_ohm
    lead_path = lead_sense_ohm + lead_return_ohm
    return total_path - lead_path


def quantize(voltage_v: float, vref_v: float, offset_lsb: float = 0.0) -> tuple[int, bool]:
    if voltage_v < 0 or vref_v <= 0 or not math.isfinite(voltage_v + vref_v + offset_lsb):
        raise ValueError("ADC inputs must be finite and nonnegative with positive reference")
    raw_code = voltage_v / vref_v * ADC_MAX + offset_lsb
    rounded = math.floor(raw_code + 0.5)
    saturated = rounded < 0 or rounded > ADC_MAX
    return max(0, min(ADC_MAX, rounded)), saturated


def measure(case: MeasurementCase) -> MeasurementResult:
    if min(case.current_a, case.gain, case.vref_v) <= 0:
        raise ValueError("current, gain, and reference must be positive")
    if min(case.lead_high_ohm, case.lead_sense_ohm, case.lead_return_ohm) < 0:
        raise ValueError("lead resistance must be nonnegative")
    rtd = resistance_from_temperature(case.temperature_c)
    total_voltage = case.current_a * case.gain * (rtd + case.lead_high_ohm + case.lead_return_ohm)
    lead_voltage = case.current_a * case.gain * (case.lead_sense_ohm + case.lead_return_ohm)
    total_code, total_saturated = quantize(total_voltage, case.vref_v, case.offset_total_lsb)
    lead_code, lead_saturated = quantize(lead_voltage, case.vref_v, case.offset_lead_lsb)
    if total_saturated or lead_saturated:
        return MeasurementResult(total_code, lead_code, None, None, None, "saturated")

    volts_per_code = NOMINAL_VREF_V / ADC_MAX
    total_resistance = total_code * volts_per_code / (NOMINAL_CURRENT_A * NOMINAL_GAIN)
    lead_resistance = lead_code * volts_per_code / (NOMINAL_CURRENT_A * NOMINAL_GAIN)
    compensated = total_resistance - lead_resistance
    try:
        estimated_temperature = temperature_from_resistance(compensated)
        uncompensated_temperature = temperature_from_resistance(total_resistance)
    except ValueError:
        return MeasurementResult(total_code, lead_code, compensated, None, None, "out_of_range")
    return MeasurementResult(total_code, lead_code, compensated, estimated_temperature,
                             uncompensated_temperature, "ok")

