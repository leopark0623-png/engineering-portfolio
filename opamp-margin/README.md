# Op-Amp Margin

Op-Amp Margin explores how a capacitive output load changes feedback stability and how a small series isolation resistor trades load-side bandwidth for phase margin. Python and C++17 solve the same analytical loop model by different numerical routes.

[Integrated portfolio](https://github.com/leopark0623-png/engineering-portfolio/tree/main/opamp-margin) · [Download this project](https://github.com/leopark0623-png/opamp-margin/archive/refs/heads/main.zip)

## Problem

An op-amp that is stable with a resistive load can lose phase margin when its output resistance and a cable, ADC input or MOSFET gate capacitance add a pole inside the feedback loop. A series output resistor can introduce a compensating zero, but it also isolates the external load and limits its bandwidth.

## Design choices

The example uses an illustrative two-pole op-amp model: 100 dB DC open-loop gain, 10 Hz dominant pole, 2 MHz second pole, 40 ohm output resistance and noise gain of ten. The feedback senses the amplifier side of the isolation resistor. The output-path factor is therefore `(1 + s Riso Cload) / (1 + s (Rout + Riso) Cload)`.

Python finds the unity-loop-gain crossing by 90 iterations of logarithmic bisection. The C++17 reference scans 200,001 logarithmically spaced frequencies and interpolates the 0 dB crossing. `verify.py` compares both solutions for six capacitances and seven resistor values.

## Run

```sh
python3 -B verify.py
python3 -B -m unittest discover -s tests -v
```

The commands compile the reference solver, check all 42 combinations and regenerate the CSV, JSON and SVG evidence.

## Results

![Isolation resistance and phase margin sweep](examples/report.svg)

For the illustrative 100 nF load, the zero-ohm case falls below 35 degrees of phase margin. Among the supplied values, 22 ohms is the smallest that reaches the 60-degree design target. The result also reports the unity-gain crossover and the load-side RC pole, making the stability/bandwidth trade explicit rather than presenting the resistor as a free improvement.

## Verification

Tests cover low-frequency loop gain, unloaded margin, the destabilizing load case, compensation recovery, load-side pole calculation, invalid components, 42 cross-solver cases and deterministic reports.

## Limits

This is an analytical small-signal model, not a SPICE macromodel or bench measurement. It omits slew rate, output current limit, nonlinear capacitance, package and board parasitics, temperature, tolerance and device-specific open-loop behavior. A real design requires the selected amplifier's data, vendor stability guidance, SPICE analysis and oscilloscope verification using safe low-voltage hardware.
