# RTD Cal

RTD Cal is an offline PT100 and measurement-chain demonstrator. It models a three-wire dual-channel resistance measurement, 16-bit ADC quantization, lead mismatch, excitation-current error, amplifier-gain error, reference error, and channel offsets, then converts compensated resistance back to temperature.

[Back to the integrated engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio) · [Download this project ZIP](https://github.com/leopark0623-png/engineering-portfolio/raw/main/rtd-cal/rtd-cal.zip)

## Problem

A two-wire RTD measurement includes both sensor and lead resistance. In the modeled three-wire method, one channel measures the RTD plus high and return leads while a second measures sense and return leads. Subtraction cancels the common return lead and cancels the other lead when the high and sense leads match. ADC and analog-chain errors determine what remains.

## Design choices

- A PT100 Callendar–Van Dusen model covers the illustrative -200 to 850 °C range.
- A 0.75 mA nominal excitation, gain of 8, 2.5 V reference, and 16-bit unipolar ADC preserve headroom through the modeled 850 °C boundary; the lower gain trades some code resolution for input range.
- Integer ADC codes use an explicit round-half-up rule so Python and C++ agree at code boundaries.
- Temperature inversion uses a bounded monotonic bisection rather than a positive-temperature-only quadratic shortcut.
- Five temperatures are checked at nominal conditions and at all 64 corners formed by lead mismatch, current, gain, reference, and two independent channel-offset signs.
- Python and C++17 independently implement the RTD law, ADC conversion, compensation, and inverse conversion.

## Run

Requirements: Python 3.10+ and a C++17 compiler (`g++`). No third-party Python packages are required.

```bash
python3 verify.py
python3 -m unittest discover -s tests -v
```

The verifier regenerates 325 deterministic synthetic cases, compiles the C++ reference with warnings treated as errors, and writes the result table, summary, and SVG comparison.

## Results

The saved verification reports:

- exact Python/C++ agreement for all 325 cases;
- nominal compensated and uncompensated errors at five temperatures;
- worst deterministic compensated error across 320 error corners;
- 10 automated tests for temperature boundaries, lead cancellation and mismatch, quantization, saturation, and invalid inputs.

See [`examples/results.csv`](examples/results.csv), [`examples/summary.json`](examples/summary.json), and [`examples/report.svg`](examples/report.svg).

## Limitations

All sensor values and ADC readings are synthetic. No RTD, transmitter, bridge, current source, amplifier, ADC, wiring, calibration bath, or reference thermometer was measured. The dual-channel model is one conceptual three-wire measurement arrangement, not a claim about every industrial transmitter. The model omits self-heating, thermal lag, noise, common-mode limits, input bias, EMI, open-sensor detection, long-term drift, correlation between errors, polynomial coefficient tolerance, and traceable calibration uncertainty. The corner limits are illustrative engineering assumptions rather than a certified uncertainty budget.

## Repository structure

```text
rtd_cal.py                PT100, ADC, compensation, and inversion model
src/reference.cpp         independent C++17 implementation
verify.py                 deterministic corner generator and comparison
tests/                    normal, boundary, saturation, and error tests
examples/                 vectors, results, summary, and SVG report
```

