"""Small-signal loop-gain model for an op-amp driving a capacitive load."""
import cmath
import math

A0 = 100_000.0
FP1_HZ = 10.0
FP2_HZ = 2_000_000.0
OUTPUT_OHM = 40.0
NOISE_GAIN = 10.0

def loop_gain(frequency_hz, capacitance_f, isolation_ohm):
    if frequency_hz <= 0 or capacitance_f < 0 or isolation_ohm < 0:
        raise ValueError("frequency must be positive and components non-negative")
    s = 2j * math.pi * frequency_hz
    amplifier = A0 / ((1 + s / (2 * math.pi * FP1_HZ))
                      * (1 + s / (2 * math.pi * FP2_HZ)))
    if capacitance_f == 0:
        output_path = 1.0
    else:
        output_path = ((1 + s * isolation_ohm * capacitance_f)
                       / (1 + s * (OUTPUT_OHM + isolation_ohm) * capacitance_f))
    return amplifier * output_path / NOISE_GAIN

def margin(capacitance_f, isolation_ohm):
    if capacitance_f < 0 or isolation_ohm < 0:
        raise ValueError("components must be non-negative")
    low, high = 0.0, 9.0
    if abs(loop_gain(10 ** low, capacitance_f, isolation_ohm)) < 1:
        raise ValueError("no unity crossing in search range")
    for _ in range(90):
        middle = (low + high) / 2
        if abs(loop_gain(10 ** middle, capacitance_f, isolation_ohm)) > 1:
            low = middle
        else:
            high = middle
    crossover = 10 ** ((low + high) / 2)
    phase = math.degrees(cmath.phase(loop_gain(crossover, capacitance_f,
                                                isolation_ohm)))
    load_pole = (0.0 if isolation_ohm == 0 or capacitance_f == 0
                 else 1 / (2 * math.pi * isolation_ohm * capacitance_f))
    return {
        "crossover_hz": crossover,
        "phase_margin_deg": 180 + phase,
        "load_side_pole_hz": load_pole,
    }
