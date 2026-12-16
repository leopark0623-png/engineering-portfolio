# FaultVector

FaultVector is a small combinational-circuit test generator. It reads a JSON gate netlist, models every single stuck-at-0 and stuck-at-1 signal fault, exhaustively applies all input patterns and selects a compact set of vectors that detects every observable fault.

**[Open the full engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio)** · **[Download the portfolio ZIP](https://github.com/leopark0623-png/engineering-portfolio/archive/refs/heads/main.zip)**

![Cumulative stuck-at fault coverage for the synthetic interlock](examples/coverage.svg)

## Problem

A truth table can show that a logic function works in its fault-free state while missing whether an internal node can be tested. Manual vector selection also becomes difficult as inputs and modeled faults increase. FaultVector makes that reasoning reproducible for small teaching and design-review examples.

The included example is a **synthetic** dual-guard safety interlock. Its `drive` output requires both guards, an enable signal and a reset condition. Its `alarm` output reports an open guard. A deliberately redundant `guard_a AND NOT guard_a` term demonstrates an unobservable fault.

## Design choices

- **Bit-parallel simulation.** Each signal is represented by one Python integer. Bit position `p` stores the signal value for input pattern `p`, so one gate operation evaluates every pattern at once.
- **Independent scalar reference.** The test suite evaluates the same netlist one pattern at a time through separate code and compares every output for the fault-free circuit and all 26 injected faults.
- **Topological ordering.** Gates may appear out of order in JSON. The loader orders an acyclic graph and rejects unknown signals or combinational cycles before simulation.
- **Greedy set cover.** After exhaustive fault detection, the selector repeatedly chooses the input pattern that covers the most remaining faults. This is deterministic and easy to audit, although it does not guarantee the mathematically smallest vector set.

Supported gates are `AND`, `OR`, `XOR`, `NAND`, `NOR`, `NOT` and `BUF`. Multi-input gates are accepted where appropriate.

## Run

Python 3.10 or newer is sufficient. No third-party packages are required.

```sh
python3 -B fault_vector.py examples/safety_interlock.json \
  --json examples/report.json --svg examples/coverage.svg
python3 -B verify.py
```

The first command regenerates the machine-readable [fault report](examples/report.json) and [coverage chart](examples/coverage.svg). The second command regenerates both artifacts and runs all tests.

## Results

The synthetic interlock has four inputs, two observed outputs and 13 modeled signals. Exhaustive analysis covers 16 input patterns and 26 single stuck-at faults.

| Result | Value |
| --- | ---: |
| Detectable faults | 25 / 26 |
| Greedy test vectors | 5 / 16 patterns |
| First vector coverage | 13 faults |
| Undetectable fault | `contradiction/sa0` |

The undetectable fault is intentional. The `contradiction` signal is always zero in valid Boolean logic, so forcing that signal to zero cannot change either observed output. This is a concrete example of redundant logic reducing testability.

## Verification

The 16 automated tests cover:

- fault-free and all-fault comparison between the bit-parallel and scalar simulators;
- coverage of every detectable fault by the selected vectors;
- primary-input and primary-output faults;
- every supported gate type and gates supplied out of order;
- cycle, unknown-signal, duplicate-name, arity and input-limit errors;
- deterministic JSON and SVG regeneration.

The saved report is also compared with a fresh analysis so published results cannot drift from the implementation unnoticed.

## Limits

- The model is limited to combinational logic with at most 16 primary inputs.
- It covers one stuck-at fault at a time. Bridging faults, delay faults, multiple simultaneous faults and analog behavior are outside scope.
- The greedy selector is a practical heuristic rather than a minimum-set proof.
- The gate netlist and all results are synthetic. They are not derived from a safety-certified design, physical hardware or production test data.
- A larger design would need structural fault collapsing, cone-based simulation or SAT/ATPG techniques instead of exhaustive input enumeration.
