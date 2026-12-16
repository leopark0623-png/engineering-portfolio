# Harness Check

Harness Check is an offline diagnostic-pattern demonstrator for an eight-conductor wiring harness. It creates a compact set of current-limited/high-impedance stimulus patterns and classifies a healthy harness plus every modeled single open, inter-conductor short, and swapped pair.

[Back to the integrated engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio) · [Download this project ZIP](https://github.com/leopark0623-png/engineering-portfolio/raw/main/harness-check/harness-check.zip)

## Problem

Checking one conductor at a time is easy to explain but requires eight stimulus steps. A production fixture benefits from fewer steps, provided faults remain distinguishable and unsafe source contention is avoided. This project asks whether an eight-wire harness can be uniquely diagnosed with fewer synthetic test patterns.

## Design choices

- Each conductor receives a distinct, nonzero four-bit code. The four code bits become four fixture patterns.
- Destination inputs are modeled with pull-downs. A logical one means a current-limited source is enabled; zero means high impedance. A short therefore combines two source states with Boolean OR rather than modeling two ideal voltage sources fighting each other.
- The diagnostic signature packs all 32 destination readings. A lookup table rejects collisions instead of silently choosing one fault.
- Python implements the fixture model and decoder. A separately written C++ program evaluates the same 65 classes as an independent reference.

Four patterns are minimal under this code structure: three bits provide only seven distinct nonzero codes, but all eight conductors need different codes to expose swaps and a nonzero code to expose an open. Codes 1 through 8 produce 65 unique signatures: one healthy, eight opens, 28 shorts, and 28 swaps.

## Run

Requirements: Python 3.10+ and a C++17 compiler (`g++`). No third-party Python packages are used.

```bash
python3 verify.py
python3 -m unittest discover -s tests -v
```

`verify.py` compiles the independent reference, checks all 65 fault classes, and regenerates the reproducible files in `examples/`.

## Results

The checked synthetic run produced:

- 4 stimulus patterns, down from 8 one-at-a-time continuity steps;
- 65 unique signatures for all modeled single-fault classes;
- 65/65 exact signature matches between Python and C++;
- automated normal, boundary, invalid-input, ambiguity, and unknown-signature tests.

See [`examples/summary.json`](examples/summary.json), [`examples/patterns.csv`](examples/patterns.csv), and [`examples/verification.svg`](examples/verification.svg).

## Limitations

All results are synthetic. This is not a physical fixture, safety-certified tester, SPICE model, or measured harness result. The model assumes one stable fault at a time, ideal digital thresholds, known pin mapping, current-limited/high-impedance excitation, and pull-down destination sensing. It does not model contact resistance, leakage, intermittent faults, shielding, connector mechanics, multiple simultaneous faults, EMC, or safe limits for a particular cable. A real implementation would require protected drivers, voltage/current limits, isolation as applicable, calibration, and hardware fault-insertion tests.

## Repository structure

```text
harness_check.py          Python model and diagnosis table
src/reference.cpp         independent C++ signature generator
verify.py                 compiler, cross-check, and artifact generator
tests/                    automated normal/boundary/error tests
examples/                 reproducible patterns, signatures, summary, SVG
```

