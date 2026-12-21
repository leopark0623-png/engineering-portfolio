# CAN Deadline

CAN Deadline is an offline Classic CAN schedule replay and phase-planning tool. It models periodic frame releases, non-preemptive transmission and 11-bit identifier arbitration, then checks every completion against its deadline.

**[Open the full engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio)** · **[Download the CAN Deadline ZIP](https://github.com/leopark0623-png/can-deadline/archive/refs/heads/main.zip)**

![Worst latency before and after synthetic phase planning](examples/latency.svg)

## Problem

Average bus load alone cannot prove that periodic CAN traffic meets its deadlines. Several frames can be released together, and lower-priority identifiers may wait behind multiple non-preemptive transmissions even when the long-term load is modest.

The supplied **synthetic** network contains six periodic messages at 250 kbit/s. It represents control, sensing, status and diagnostic traffic without using a vehicle capture or proprietary database.

## Design choices

- **Deterministic event replay.** Every release in a 100 ms horizon is scheduled once. If the bus is idle, the smallest ready 11-bit identifier wins arbitration. A frame already transmitting cannot be preempted.
- **Explicit conservative bit model.** Transmission time uses 47 + 8n + floor((34 + 8n - 1)/4) bits for an n-byte payload. This includes a worst-case stuffing allowance within the stated simplified frame model.
- **Coordinate phase planning.** The planner keeps identifiers, periods, payloads and deadlines unchanged. It moves one message phase at a time over a 250 µs grid and minimizes deadline misses, maximum lateness, maximum deadline ratio and total latency in that order.
- **Reproducible trace.** Every baseline and planned release, start, finish, latency and deadline decision is written to CSV.
- **Infeasibility check.** A test includes a frame whose transmission time alone exceeds its deadline. Phase planning correctly leaves that case failing.

The planner is intentionally deterministic and easy to inspect. It is a scheduling heuristic rather than a proof of globally optimal offsets.

## Run

Python 3.10 or newer is sufficient. No third-party packages are required.

\`\`\`sh
python3 -B can_deadline.py examples/network.json --output examples
python3 -B verify.py
\`\`\`

The first command regenerates the [event trace](examples/trace.csv), [summary](examples/summary.json) and [latency chart](examples/latency.svg). Run the second command on a clean checkout to compare all three saved artifacts with a fresh replay in a temporary directory and run the test suite. It leaves the saved files untouched. Use the first command only to refresh them intentionally.

## Results

The synthetic network has 65 frame releases over 100 ms and a modeled worst-case bus load of 34.3%.

| Result | All phases zero | Planned phases |
| --- | ---: | ---: |
| Deadline misses | 10 | 0 |
| Maximum lateness | 480 µs | 0 µs |
| Maximum deadline ratio | 1.185 | 0.600 |
| Diagnostic worst latency | 3,080 µs | 540 µs |
| Thermal-status worst latency | 2,540 µs | 380 µs |

The baseline misses are concentrated in the two lowest-priority messages. The planner removes those collisions by distributing releases while leaving the total bus load unchanged.

This result also illustrates a useful failure case. A 34.3% average load can still miss deadlines when bursts align, so utilization and worst-case latency answer different engineering questions.

## Verification

The 18 automated tests cover:

- simultaneous arbitration by identifier;
- non-preemptive blocking when a high-priority frame arrives mid-transmission;
- zero-byte and eight-byte frame-length boundaries;
- manual bus-load agreement;
- removal of all ten demo deadline misses;
- an infeasible deadline that remains missed after planning;
- invalid IDs, payloads, duplicate IDs, phases and configuration fields;
- one-to-one scheduling of every generated release;
- deterministic phase plans, CSV, JSON and SVG artifacts;
- equality between the saved summary and a fresh replay.

The standalone ZIP is also executed after extraction to verify relative paths and the full test command.

## Limits

- The model covers periodic Classic CAN data frames with standard 11-bit identifiers and payloads up to eight bytes.
- It does not simulate CAN FD, extended identifiers, error frames, retransmission, clock drift, oscillator tolerance or physical-layer faults.
- The stuffing calculation is a documented conservative timing model, not a bit-accurate encoding of a specific payload.
- Release jitter, sporadic traffic and gateway delays are outside the current model.
- The phase planner finds a good deterministic schedule but does not prove a global optimum or replace formal response-time analysis.
- All messages and results are synthetic. No physical bus, production vehicle or certified network was tested.
