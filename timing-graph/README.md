# TimingGraph

[Engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio) · [Download this project](https://github.com/leopark0623-png/timing-graph/archive/refs/heads/main.zip)

TimingGraph is a dependency-free static timing analyzer for small synchronous digital designs. It reads a constrained JSON timing graph, propagates minimum and maximum arrival times, reports setup and hold slack at every register or output and preserves the critical path that produced each result.

The included model is synthetic. It represents an eight-node pipeline fragment with a register launch path, an asynchronous configuration input and two constrained endpoints. The values are illustrative cell and interconnect delays, not characterized silicon or FPGA timing data.

## Problem

Checking only the longest combinational delay can hide two important details. Interconnect and input arrival time also consume the setup budget, while the fastest parallel path can violate hold time. A useful review tool should identify both paths, apply clock skew and uncertainty consistently and reject malformed timing graphs before reporting a number.

## Design choices

- A topological traversal propagates both earliest and latest arrivals in `O(V + E)` time. It retains a predecessor path for each extreme instead of enumerating every path.
- Register data inputs terminate paths. The same register's clock-to-Q delay starts paths leaving its Q output, which separates consecutive timing stages.
- Setup uses `period + capture skew - setup - setup uncertainty`. Hold uses `capture skew + hold + hold uncertainty`. Negative clock skew is allowed because it can improve hold while reducing setup margin.
- Validation rejects combinational cycles, duplicate or unknown connections, negative delays, inverted min/max ranges, illegal output-to-logic edges and nodes that cannot be reached from a timing startpoint.
- The implementation uses Python's standard library so the analyzer and all tests run offline without package installation.

## Run

Python 3.10 or later is sufficient.

```sh
python3 timing_graph.py examples/pipeline.json
python3 timing_graph.py examples/pipeline.json \
  --json build/report.json --csv build/report.csv --svg build/report.svg
python3 -m unittest discover -s tests -v
python3 verify.py
```

The command exits with `0` when setup and hold pass, `1` when a valid design has negative slack and `2` for an invalid model or command input. This makes the analyzer usable in a local verification script.

## Reproducible result

![Setup and hold slack for the synthetic endpoints](examples/report.svg)

The checked-in example passes. Its worst setup slack is **+0.260 ns** at `dst_reg`, produced by `src_reg → decode → add0 → select → dst_reg`. Its worst hold slack is **+0.100 ns** at the same endpoint, produced by the faster `cfg → select → dst_reg` path. Increasing `add0` maximum delay by 0.400 ns creates a **−0.140 ns setup failure**. Increasing the destination hold time to 0.250 ns creates a **−0.080 ns hold failure**.

The test suite compares propagated arrivals with an independent exhaustive path enumerator on the fixture. It also covers exact-zero slack, parallel paths, negative skew, setup and hold failures, malformed JSON, graph cycles, disconnected logic, illegal edges and report generation.

## Input contract

Each node has an `id` and one of four kinds.

| Kind | Required timing values | Role |
| --- | --- | --- |
| `input` | `arrival_min_ns`, `arrival_max_ns` | External timing startpoint |
| `register` | `clock_to_q_min_ns`, `clock_to_q_max_ns`, `setup_ns`, `hold_ns`, optional `clock_skew_ns` | Launch startpoint and capture endpoint |
| `gate` | `delay_min_ns`, `delay_max_ns` | Combinational cell |
| `output` | `required_setup_ns`, `required_hold_ns` | Constrained external endpoint |

Edges contain `from`, `to` and optional minimum and maximum interconnect delay. All time values are nanoseconds.

## Limits

TimingGraph is an educational and portfolio-scale verifier. It does not parse HDL or standard-delay files, model rise and fall arcs separately, apply process-voltage-temperature libraries, analyze generated or multiple clocks, handle multicycle and false paths, calculate clock trees or replace FPGA and ASIC sign-off tools. The example demonstrates graph construction and timing arithmetic with synthetic values. It does not claim a fabricated, measured or vendor-certified design.
