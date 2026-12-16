# CDC Pulse

CDC Pulse checks when a one-cycle event can cross between unrelated clock domains through a toggle synchronizer. The repository pairs synthesizable SystemVerilog with independent Python and C++17 timing models so that event capture can be swept across relative phase and source-event rate.

[Integrated portfolio](https://github.com/leopark0623-png/engineering-portfolio/tree/main/cdc-pulse) · [Download this project](https://github.com/leopark0623-png/cdc-pulse/archive/refs/heads/main.zip)

## Problem

A pulse that is shorter than a destination clock period may never be sampled. Converting each source event into a toggle makes the change persistent, but it does not create an unlimited event queue: two changes between destination observations can cancel. The engineering question is therefore not only whether the synchronizer works, but how event spacing and relative clock phase constrain it.

## Design choices

`rtl/cdc_pulse_toggle.sv` changes a source-domain bit for every pulse, passes it through two destination flip-flops marked as asynchronous-register stages, and XORs the synchronized value with its delayed copy. The included models preserve nonblocking-assignment update order at every destination edge. Python is the readable reference; C++ is compiled separately and receives only the scenario parameters. Agreement between them catches implementation mistakes in either model.

The example uses a 6 ns source clock and a 20 ns destination clock. Each pulse lasts one source cycle, followed by a configurable number of idle cycles. All data is synthetic; no FPGA, oscilloscope or hardware measurement was used.

## Run

Python 3.10+ and a C++17 compiler are sufficient.

```sh
python3 -B verify.py
python3 -B -m unittest discover -s tests -v
```

The first command compiles the C++ model, evaluates 260 scenarios (13 event gaps × 20 phase offsets), requires exact agreement with Python, and regenerates `examples/sweep.csv`, `examples/summary.json` and `examples/report.svg`.

## Results

![Worst-case event capture across clock phase](examples/report.svg)

For the supplied clock ratio and 32-event bursts, the sweep identifies the first source gap that captures every event at all 20 phase offsets. The fastest burst also provides a deliberate failure case in which source toggles cancel before the destination observes them. Exact values are regenerated in `examples/summary.json`; the complete auditable sweep is in `examples/sweep.csv`.

## Verification

Tests cover a single event, deterministic replay, a lossless spaced case, a lossy high-rate case, invalid counts and gaps, RTL structure, artifact labeling, and the full Python/C++ cross-model sweep. The C++ build uses `-Wall -Wextra -Werror`.

## Limits

The timing models are digital and do not estimate metastability probability, mean time between failures, routing skew or device-specific constraints. The SystemVerilog was structurally checked in this environment but not compiled by an HDL simulator because one was unavailable. Before hardware use, run the RTL through the selected FPGA or ASIC toolchain, add clock-domain-crossing analysis, constrain the asynchronous path, verify reset release, and use an acknowledged handshake or asynchronous FIFO when every high-rate event must be retained.
