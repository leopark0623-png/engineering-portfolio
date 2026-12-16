# ECC Scrub

ECC Scrub is an offline SECDED memory-protection demonstrator for 32-bit data words. It builds a 39-bit extended Hamming code, corrects any single-bit error, detects any double-bit error, and produces a scrub-write decision that can replace a corrected memory word.

[Back to the integrated engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio) · [Download this project ZIP](https://github.com/leopark0623-png/engineering-portfolio/raw/main/ecc-scrub/ecc-scrub.zip)

## Problem

Memory arrays and communication buffers can experience bit flips. A SECDED code adds Hamming parity plus one overall parity bit so a reader can correct one flipped bit and flag two flipped bits. A scrubber then writes corrected code back before another fault accumulates. The implementation must also state what it cannot guarantee: three or more flipped bits can be misclassified.

## Design choices

- Six Hamming parity positions protect 32 data bits in positions 1 through 38; bit 39 is overall even parity.
- The syndrome identifies a single failed position. Overall parity separates a single error from a double error.
- Correctable words request a scrub write. Double-error words are marked invalid and are not rewritten.
- Python and C++17 implement encoding, extraction, syndrome calculation, classification, correction, and scrub decisions independently.
- Synthesizable combinational SystemVerilog encoder and decoder modules mirror the same bit placement. RTL simulation is not claimed because an RTL simulator is not available in the verification environment.
- A deliberate three-bit injection demonstrates a real SECDED limitation rather than hiding it.

## Run

Requirements: Python 3.10+ and a C++17 compiler (`g++`). No third-party Python packages are used.

```bash
python3 verify.py
python3 -m unittest discover -s tests -v
```

The verifier compiles the C++ reference, regenerates deterministic fault vectors, compares every output field, and writes the result summary and coverage SVG.

## Results

The checked synthetic run includes:

- 16 clean round trips;
- every one of 39 single-bit positions across 16 data patterns;
- every pair of 39 bit positions across four data patterns;
- exact Python/C++ agreement on all generated vectors;
- nine automated tests, including exhaustive single- and double-bit checks;
- one three-bit example that is miscorrected, as allowed outside the SECDED guarantee.

See [`examples/summary.json`](examples/summary.json), [`examples/vectors.csv`](examples/vectors.csv), and [`examples/report.svg`](examples/report.svg).

## Limitations

All data and bit flips are synthetic. The project does not use SRAM, DRAM, FPGA, radiation testing, timing analysis, synthesis, place-and-route, or physical fault injection. SECDED guarantees apply only to one- and two-bit errors within one protected word; some higher-order errors can appear correctable and corrupt data. The included SystemVerilog is not simulator-verified in this environment. A production design also needs reset behavior, registered timing, address and metadata protection, arbitration, error counters, escalation policy, formal properties, and implementation-specific reliability analysis.

## Repository structure

```text
ecc_scrub.py              Python SECDED and scrub model
src/reference.cpp         independent C++17 reference
rtl/ecc_secded.sv         combinational SystemVerilog encoder/decoder
verify.py                 deterministic fault-injection cross-check
tests/                    exhaustive guarantee and error tests
examples/                 vectors, summary, and coverage SVG
```

