# ADC Guard

[Engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio) · [Download the current portfolio](https://github.com/leopark0623-png/engineering-portfolio/archive/refs/heads/main.zip)

ADC Guard is a small C++20 acquisition pipeline for a 12-bit ADC. It converts raw codes to millivolts with integer arithmetic, applies Q15 gain and offset calibration, filters samples with a fixed-size moving average and flags sustained rail readings or implausible steps. A Python reference generates synthetic input, checks the conversion independently and creates a reproducible report.

The included readings are synthetic. No converter, sensor, microcontroller or measurement instrument was connected.

## Problem

An embedded measurement can look plausible while still being wrong. Integer rounding can bias a conversion, filter startup can distort the first readings, calibration can overflow or saturate and a disconnected sensor may sit close to a supply rail. The firmware path should have explicit behavior at every ADC code and diagnostics that are testable without hardware.

## Design choices

- Conversion uses a 64-bit intermediate and nearest-integer rounding. Exhaustive verification covers all 4,096 possible 12-bit input codes.
- Gain is represented in Q15, where 32,768 equals 1.0. Signed rounding is symmetric and the calibrated value is clamped to 0–3,300 mV.
- The moving average uses a 16-element static array and a running sum. The selectable window is 1, 2, 4, 8 or 16, so the class has fixed memory and performs constant work per sample.
- A rail condition must persist for a configurable number of samples. A separate step diagnostic compares consecutive calibrated values before filtering, so smoothing cannot hide a sudden input change.
- Configuration and sample range errors fail explicitly. The command-line program exits with status 2 instead of silently wrapping an invalid code.

## Build and run

Only a C++20 compiler and Python 3.10 or later are required.

    mkdir -p build
    g++ -std=c++20 -O2 -Wall -Wextra -Werror src/adc_guard.cpp src/main.cpp -o build/adc_guard
    ./build/adc_guard examples/synthetic.csv
    python3 -m unittest discover -s tests -v
    python3 verify.py

The CSV input has one code column. Useful options include --offset-mv, --gain-q15, --average, --max-step-mv and --rail-trip.

## Reproducible result

![Synthetic ADC conversion and diagnostic events](examples/report.svg)

The example ramps through a low-voltage region, jumps to a midscale value, then holds full scale long enough to trigger the rail diagnostic. The saved report contains 29 samples, two STEP events and two RAIL events.

The test suite compiles with warnings treated as errors. It checks every input code against the independent ideal equation. The maximum conversion error is **0.5 mV**, the output is monotonic and exact endpoint behavior is verified. Tests also cover calibration, clamp behavior, filter startup and rollover, an exact step boundary, rail persistence and reset, malformed options, invalid windows, empty input and out-of-range codes.

## Design trade-offs

The moving average is inexpensive and deterministic, but it adds latency and does not reject frequency-selective interference as well as a designed FIR or IIR filter. Consecutive rail and step rules are transparent and easy to validate, but their thresholds must be selected from sensor dynamics and the real sampling rate. Q15 avoids floating-point requirements while limiting gain resolution.

## Limits

This release tests host-compiled C++ logic with synthetic data. It does not configure an ADC peripheral, schedule DMA, model sample-and-hold settling, quantify aliasing, include interrupt concurrency, compensate temperature, store calibration constants in nonvolatile memory or validate a physical sensor. The 3,300 mV reference is treated as exact. Production firmware would need measured reference uncertainty, MCU-specific overflow analysis and hardware-in-the-loop tests.
