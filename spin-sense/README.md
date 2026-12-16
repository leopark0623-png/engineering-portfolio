# Spin Sense

Spin Sense estimates rotating speed from an offline vibration log. It combines a Hann-windowed Python FFT estimator with an independent C++17 direct-DFT reference and explicitly checks noncoherent sampling, a dominant second harmonic, low signal-to-noise ratio and noise-only rejection.

[Integrated portfolio](https://github.com/leopark0623-png/engineering-portfolio/tree/main/spin-sense) · [Download this project](https://github.com/leopark0623-png/spin-sense/archive/refs/heads/main.zip)

## Problem

The largest spectral peak is not always shaft speed. A fan, pump or motor can produce a stronger twice-per-revolution component, and the real speed rarely lands exactly at an FFT bin. Reporting the tallest bin can therefore double the speed or introduce resolution-sized error.

## Design choices

The estimator covers 5–100 Hz, equivalent to 300–6000 rpm. It removes the mean, applies a Hann window and scores each candidate using its fundamental plus weighted neighborhoods around the second and third harmonics. Three-bin parabolic interpolation refines the selected fundamental. A peak-to-median spectral confidence threshold rejects noise-only input.

The Python implementation uses a real FFT. The C++17 reference independently calculates the required DFT bins with a complex oscillator. Synthetic cases contain 4096 samples at 1000 Hz with deterministic noise seeds.

## Run

NumPy and a C++17 compiler are required.

```sh
python3 -B verify.py
python3 -B -m unittest discover -s tests -v
```

The commands regenerate a six-case estimate table, a complete noncoherent example log, JSON summary and SVG error report.

## Results

![Synthetic vibration frequency error](examples/report.svg)

All six accepted cases remain below the 0.10 Hz error criterion, including a case where the second harmonic is stronger than the fundamental. Both estimators reject the deterministic noise-only negative control instead of reporting a plausible-looking speed.

## Verification

Tests cover noncoherent frequency, harmonic ambiguity, low SNR, the lower supported boundary, noise-only rejection, short and malformed inputs, sample-rate validation, six Python/C++ comparisons and reproducible outputs.

## Limits

Every waveform is synthetic; no accelerometer or rotating machine was measured. The model contains stationary sinusoids and white noise, not speed ramps, bearing impulses, structural resonances or variable sample timing. The estimator assumes the fundamental remains observable and is limited to the documented range. Field use requires calibrated sensors, anti-alias filtering, timestamp validation, mounting studies and comparison with an independent tachometer.
