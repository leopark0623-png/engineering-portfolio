# RelayMargin

[Download this project ZIP](https://github.com/leopark0623-png/relay-margin/archive/refs/heads/main.zip)

An offline C++17 tool that checks and tunes inverse-time overcurrent relay coordination across a configurable fault-current sweep. A separate Python implementation exhaustively searches the allowed time-multiplier settings (TMS) to verify the optimized C++ result.

[Integrated engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio)

![Synthetic coordination sweep](examples/report.svg)

## Problem

A radial protection chain should let the device nearest a fault operate first while upstream devices retain a defined time margin. Checking only one fault current can hide a coordination failure elsewhere on the curve. RelayMargin evaluates every adjacent pair over a logarithmic current sweep and raises upstream TMS values, in discrete setting steps, until the requested minimum margin is met.

The included case is synthetic. It is intended to demonstrate numerical modeling, constrained tuning, independent verification, and failure reporting—not to specify settings for real equipment.

## Design choices

- **Small C++17 core:** the production path uses only the standard library and emits machine-readable CSV.
- **Explicit curve model:** standard-, very-, and extremely-inverse curves use `t = TMS × k / ((I / pickup)^alpha - 1)`. The constants are visible in `src/relay_margin.hpp` rather than hidden in a dependency.
- **Range, not a single point:** the example uses 161 logarithmically spaced values from 500 A to 8000 A.
- **Discrete settings:** each upstream result is rounded upward to its configured TMS step and rejected if it exceeds `tms_max`.
- **Downstream-first propagation:** a tuned relay becomes the downstream reference for the next upstream pair.
- **Independent oracle:** `reference.py` tries every permitted TMS value instead of reusing the optimizer's bound equation.
- **Strict inputs:** malformed CSV, duplicate or misordered devices, unsupported curves, invalid sweeps, impossible limits, and non-integer point counts fail explicitly.

Input rows must be ordered from the farthest downstream relay to the source:

```csv
name,downstream,curve,pickup_a,tms,tms_step,tms_max
Branch,,very_inverse,220,0.10,0.01,1.00
Feeder,Branch,standard_inverse,300,0.18,0.01,1.00
Main,Feeder,standard_inverse,420,0.22,0.01,1.20
```

## Run

Requirements: Python 3.10+ and a C++17 compiler (`g++` by default). No third-party packages are required.

```bash
python3 -B demo.py examples/generated
```

The command compiles the solver with warnings treated as errors and writes:

- `coordination.csv`: baseline and tuned minimum margins for each adjacent pair
- `curves.csv`: baseline and tuned trip times at every sweep point
- `summary.json`: configuration and results for programmatic review
- `report.svg`: a portable time-current plot

Run the C++ program directly with:

```bash
g++ -std=c++17 -O2 -Wall -Wextra -Wconversion -Werror -pedantic src/main.cpp -o relay-margin
./relay-margin examples/devices.csv 500 8000 161 0.30
```

## Reproduced result

For the saved synthetic example, the Feeder–Branch pair already meets the 0.300 s requirement with a minimum margin of 0.333 s. The Main–Feeder pair fails at its baseline TMS of 0.22: its minimum margin is 0.136 s at 8000 A. Raising Main to the next sufficient discrete setting, TMS 0.30, produces a minimum margin of 0.321 s at 8000 A.

| Pair | Baseline TMS | Baseline minimum | Tuned TMS | Tuned minimum | Result |
|---|---:|---:|---:|---:|---|
| Feeder–Branch | 0.18 | 0.333 s | 0.18 | 0.333 s | Already coordinated |
| Main–Feeder | 0.22 | 0.136 s | 0.30 | 0.321 s | Repaired |

See the exact [coordination results](examples/coordination.csv), [JSON summary](examples/summary.json), and [curve report](examples/report.svg).

## Verification

```bash
python3 -B -m unittest discover -s tests -v
python3 -B verify.py
```

The 20 automated tests compile the C++ program and cover:

- known analytical points for all three curve families and the pickup boundary;
- agreement with the independent Python brute-force search;
- a baseline coordination failure and its repaired margin;
- propagation of a tuned downstream setting;
- two-point, reversed, fractional, and excessive sweep requests;
- negative margins, unknown curves, duplicate or missing devices, invalid ordering, malformed or non-numeric CSV, and an impossible TMS maximum.

`verify.py` regenerates all four saved example artifacts in a temporary directory and requires byte-for-byte equality.

## Limitations

RelayMargin uses generic inverse-time equations and a simple radial chain. It does not model manufacturer-specific tolerances, CT saturation, breaker clearing time, instantaneous elements, fault asymmetry, topology changes, communication-assisted protection, or measured field data. A finite sweep is not proof of continuous-curve coordination. The output is an educational software result and must not be used as a real protection study or equipment setting recommendation.

## Repository layout

```text
examples/                 synthetic input and reproduced outputs
src/relay_margin.hpp      curve model and coordination optimizer
src/main.cpp              strict CSV command-line interface
reference.py              independent exhaustive-search oracle
demo.py                   reproducible build and artifact generator
verify.py                 saved-artifact reproducibility check
tests/                    automated normal, boundary, and error tests
```

MIT licensed.
