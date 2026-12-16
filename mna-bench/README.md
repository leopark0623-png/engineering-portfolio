# MNA Bench

MNA Bench is a small, offline DC circuit solver for resistor networks with independent current and voltage sources. It turns a compact text netlist into a Modified Nodal Analysis system, solves it with partial-pivoted Gaussian elimination, checks the residual, and compares the result with an independently written C++17 implementation.

[Back to the integrated engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio) · [Download this project ZIP](https://github.com/leopark0623-png/engineering-portfolio/raw/main/mna-bench/mna-bench.zip)

## Problem

Nodal analysis handles resistor and current-source circuits directly, but ideal voltage sources add unknown source currents and constraint equations. Modified Nodal Analysis provides a systematic matrix formulation. This project demonstrates that formulation, numerical pivoting, residual checks, error handling, and deterministic scaling evidence without depending on a circuit-simulation package.

## Design choices

- The netlist supports `R`, `I`, and `V` elements with ground node `0`. Current sources are positive from their first node to their second.
- Node-voltage unknowns are followed by one current unknown per ideal voltage source.
- Partial pivoting avoids failure on the zero diagonal introduced by common voltage-source stamps.
- A fixed `1e-12` absolute pivot threshold rejects singular or floating examples instead of returning plausible-looking values.
- The residual infinity norm checks the assembled equations after the solve.
- Python and C++ use separate parsers, matrix assembly, elimination, and residual code. Their results and deterministic update counts are compared.

## Run

Requirements: Python 3.10+ and a C++17 compiler (`g++`). No third-party Python packages are required.

```bash
python3 verify.py
python3 -m unittest discover -s tests -v
```

The verifier regenerates four hand-checkable circuits, four resistor ladders, one singular circuit, the CSV comparison, and the SVG scaling report.

## Results

The checked synthetic run:

- solves eight circuits in both implementations;
- rejects the deliberately floating circuit in both implementations;
- compares every node voltage and voltage-source current;
- records residuals, cross-implementation differences, and dense-solver update counts;
- uses 10 automated normal, boundary, parser-error, pivoting, and singularity tests.

See [`examples/solutions.json`](examples/solutions.json), [`examples/results.csv`](examples/results.csv), [`examples/summary.json`](examples/summary.json), and [`examples/report.svg`](examples/report.svg).

## Limitations

All netlists are synthetic. This is an educational linear DC solver, not SPICE and not a substitute for schematic review or laboratory validation. It supports only ideal resistors and independent DC current and voltage sources. It omits capacitors, inductors, controlled sources, semiconductor nonlinearities, AC/transient analysis, sparse storage, scaling, condition-number estimation, units suffixes, and production-grade convergence diagnostics. The absolute pivot threshold is illustrative and can reject or accept poorly scaled matrices incorrectly. Dense Gaussian elimination has cubic-time and quadratic-memory growth.

## Netlist format

```text
# name positive-node negative-node value
V1 in 0 12
R1 in out 1000
R2 out 0 2000
```

## Repository structure

```text
mna_bench.py              parser, MNA assembly, dense solver
src/reference.cpp         independent C++17 implementation
verify.py                 scenario generator and cross-check
tests/                    analytical, boundary, and error tests
examples/netlists/        reproducible synthetic circuits
examples/                 results, summary, and scaling SVG
```

