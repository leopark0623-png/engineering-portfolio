# Sensor Vote

Sensor Vote is an offline C++17 fault-tolerant acquisition pipeline for three redundant industrial sensors. It uses median fusion, persistent disagreement counters, channel recovery and a fail-silent output rule when fewer than two healthy measurements remain.

**[Open the full engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio)** · **[Download the portfolio ZIP](https://github.com/leopark0623-png/engineering-portfolio/archive/refs/heads/main.zip)**

![Synthetic redundant-sensor fault isolation](examples/report.svg)

## Problem

A simple average is easily corrupted by one drifting, stuck or out-of-range sensor. A control system also needs to distinguish a one-sample spike from a persistent failure and must not continue reporting a plausible-looking value after redundancy is lost.

The included 14-second trace is **synthetic**. It contains normal bounded noise, one transient spike, a gradual bias on sensor B, recovery of B, a stuck-high sensor C and a later out-of-range sensor A. It does not contain plant or company data.

## Design choices

- **Median reference.** With three channels, the median rejects one extreme value without requiring a process model.
- **Persistent isolation.** A channel is isolated only after three consecutive range or disagreement failures. This prevents one spike from causing a trip.
- **Hysteretic recovery.** An isolated channel must agree with the healthy reference for five consecutive samples before rejoining. Trip and recovery thresholds therefore do not chatter around one sample.
- **Fail-silent behavior.** A fused value is valid only when at least two non-isolated, in-range channels remain. The pipeline leaves the fused field empty after redundancy is lost.
- **Auditable trace.** Every input, residual, isolation state and fused decision is written to CSV.
- **Independent test harness.** Python generates the deterministic input, runs the compiled C++ program and computes summary metrics from the resulting trace.

The thresholds are explicit demonstration choices: 0–100 valid range, 2.5 units maximum disagreement, three samples to isolate and five to recover.

## Run

Python 3.10 or newer and a C++17 compiler are sufficient. No third-party packages are required.

```sh
python3 -B verify.py
```

The command compiles `src/sensor_vote.cpp` with warnings treated as errors, regenerates the [synthetic input](examples/synthetic.csv), [decision trace](examples/result.csv), [summary](examples/summary.json) and [report](examples/report.svg), then runs the complete test suite.

## Results

| Result | Outcome |
| --- | ---: |
| Synthetic samples | 140 |
| Naive three-sensor mean RMSE | 6.611 |
| Valid fused-output RMSE | 0.111 |
| Sensor B drift first isolated | 4.0 s |
| Sensor C stuck-high first isolated | 10.2 s |
| One-sample spike isolated C | No |
| Fail-silent samples after redundancy loss | 18 |

The valid fused output reduces RMSE by 98.3% relative to the raw three-channel mean in this synthetic scenario. The comparison is intentionally paired with the failure case: after sensor C is isolated and sensor A moves out of range, the voter withholds output instead of pretending that sensor B alone is redundant evidence.

## Verification

The 18 automated tests cover:

- three-channel and two-channel median boundaries;
- a transient spike that does not isolate a channel;
- isolation on exactly the third persistent disagreement;
- out-of-range detection, recovery after five good samples and continued fusion with one isolated sensor;
- fail-silent behavior under dual failure;
- inclusive minimum and maximum range boundaries;
- malformed headers, wrong column counts, nonnumeric values and non-monotonic time;
- expected isolation times, RMSE improvement and saved-summary agreement;
- byte-for-byte reproducibility of the input, output, JSON and SVG artifacts.

The standalone ZIP is also compiled and tested after extraction to verify all relative paths.

## Limits

- Median voting assumes that no more than one channel is faulty while a fused value is reported. Common-mode faults can move all channels together without creating disagreement.
- Thresholds are fixed and are not tuned from real sensor noise, process dynamics or safety requirements.
- The synthetic hardware-side faults are injected in a CSV trace. No ADC, PLC, fieldbus or physical sensor was exercised.
- The model does not include timestamp jitter, sample loss, calibration uncertainty, sensor correlation or a plant observer.
- Fail-silent output is a diagnostic decision only; it does not implement a certified safe state or actuator shutdown.
- Results do not establish functional-safety compliance or production readiness.
