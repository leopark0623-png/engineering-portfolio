# PWM Interlock

PWM Interlock is an offline verification tool for complementary high-side and low-side gate-command logs. It detects shoot-through overlap, inadequate deadtime, runt pulses, unterminated commands, and late emergency-stop shutdown before a command sequence is considered safe.

[Back to the integrated engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio) · [Download this project ZIP](https://github.com/leopark0623-png/engineering-portfolio/raw/main/pwm-interlock/pwm-interlock.zip)

## Problem

A PWM duty cycle can look numerically correct while unsafe edge timing remains hidden. Complementary switches need a guaranteed off interval, pulses must be long enough for a chosen driver, and an emergency stop must remove both commands within a defined deadline. This project audits those timing contracts from a timestamped log without operating hardware.

## Design choices

- The input is a simple CSV state timeline in integer nanoseconds, avoiding floating-point comparisons.
- Falling edges are evaluated before rising edges at the same timestamp. A direct complementary transition therefore has zero deadtime and fails a positive requirement.
- Limits are inclusive: exactly 100 ns deadtime, 200 ns pulse width, or 150 ns emergency-stop latency passes the supplied example contract.
- Python provides the reusable analyzer. A separately written C++17 reference parses the same CSV files and reports the same metrics and violation codes.
- The checker fails closed on overlap, short deadtime, short pulses, unterminated pulses, and missed emergency-stop response.

## Run

Requirements: Python 3.10+ and `g++` with C++17 support. No third-party Python packages are used.

```bash
python3 verify.py
python3 -m unittest discover -s tests -v
```

The verifier regenerates seven synthetic scenario logs, compiles the independent C++ reference with warnings treated as errors, and writes the comparison artifacts in `examples/`.

## Results

With the supplied illustrative limits of 100 ns deadtime, 200 ns minimum pulse width, and 150 ns emergency-stop response:

- normal and exact-boundary sequences pass;
- short-deadtime, overlap, runt-pulse, and late-stop sequences fail with specific codes;
- Python and C++ agree on all seven scenarios;
- 11 automated tests cover normal, boundary, error, malformed-input, and fail-closed conditions.

See [`examples/results.csv`](examples/results.csv), [`examples/summary.json`](examples/summary.json), and [`examples/report.svg`](examples/report.svg).

## Limitations

All command logs and limits are synthetic and illustrative. The project does not drive a gate driver, inverter, motor, battery, or any physical device. It does not model propagation-delay mismatch, driver UVLO, Miller turn-on, switching-node ringing, device current, desaturation, thermal behavior, ADC/comparator timing, MCU jitter, or hardware interlocks. Passing this checker is not evidence of electrical safety or power-stage validation. Real use requires device-specific limits, protected measurement equipment, independent hardware interlocks, fault insertion, and qualified review.

## Repository structure

```text
pwm_interlock.py          Python timing-contract analyzer
src/reference.cpp         independent C++17 analyzer
verify.py                 scenario generator and cross-check
tests/                    normal, boundary, fault, and input tests
examples/scenarios/       reproducible synthetic command logs
examples/                 result table, summary, and SVG report
```

