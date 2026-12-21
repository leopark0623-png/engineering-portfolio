# Electrical engineering portfolio

These projects explore how to check a design against a second source of evidence, from a KiCad netlist to a synthetic sensor sweep and a digital timing graph.

**[Download the portfolio](https://github.com/leopark0623-png/engineering-portfolio/archive/refs/heads/main.zip)** · [Project index](#project-index) · [Verification record](VERIFICATION.md) · [Amplifier schematic](bass-head-revb/Bass_Head_RevB_Schematic.pdf)

Extract the ZIP and open `index.html`. The browser demos run locally without package installation. Motor Replay includes three viewable timelines and a Python command-line tool. Bass EQ Lab includes a level-matched audio player.

## Where to start

- **Computer architecture** — [ArrayScope](array-scope/) replays INT8 products one clock at a time. Compare a fixed tile order with an exact schedule and follow the operand that changes a partial sum.

- **Software and algorithms** — [MNA Bench](mna-bench/) assembles and solves DC circuit matrices with partial pivoting. [TimingGraph](timing-graph/) propagates setup and hold paths in linear time. [Edge Index](edge-index/) compares indexed interval queries with linear log scans. [FaultVector](fault-vector/) simulates stuck-at faults with bit-parallel logic and selects test vectors. [Reg Map Lint](reg-map-lint/) verifies register specifications and generates C headers. [GridDrop](grid-drop/) reuses network solutions across 35 candidate sites. [Bass EQ Lab](bass-eq-lab/) tests a streaming C++ filter against an independent model.
- **Circuit design** — Follow a signal through [Bass Head RevB](bass-head-revb/), protect memory words with [ECC Scrub](ecc-scrub/), explore tolerance and cost in [CircuitLedger](circuitledger/), inspect decoupling anti-resonance with [PDN Sweep](pdn-sweep/), evaluate capacitive-load stability with [Op-Amp Margin](opamp-margin/) and verify asynchronous event transfer with [CDC Pulse](cdc-pulse/).
- **Embedded systems and automation** — Verify fixed-point acquisition in [ADC Guard](adc-guard/), model three-wire temperature acquisition with [RTD Cal](rtd-cal/), estimate rotating speed with [Spin Sense](spin-sense/), diagnose wiring faults with [Harness Check](harness-check/), transfer interrupt samples with [ISR RingCheck](isr-ringcheck/), isolate redundant-sensor faults with [Sensor Vote](sensor-vote/), inspect a dropped sensor frame in [FrameTrace](frame-trace/), check periodic bus deadlines with [CAN Deadline](can-deadline/), replay feedback delays in [Motor Replay](motor-replay/) and review calibration errors in [LoopCheck](loopcheck/).
- **Power and instrumentation** — Compare [NeutralScope](neutral-scope/) harmonic currents, explore DC voltage drop in [GridDrop](grid-drop/), tune a synthetic radial relay chain with [RelayMargin](relay-margin/), inspect load-step control with [BuckLoop](buck-loop/), audit complementary gate timing with [PWM Interlock](pwm-interlock/) and verify DC-link startup faults with [Precharge Guard](precharge-guard/).

## Project index

Select a project name to browse its folder in this portfolio. Use the **Repository** link to clone or download that project on its own.

| Project | Engineering question | Evidence | Standalone |
| --- | --- | --- | --- |
| **[ArrayScope](array-scope/)** · C++17, Python, JavaScript | Can two matrix schedules incur seven cache misses yet finish five cycles apart? | [Separate two cancelling faults](array-scope/docs/TAP.md) · [Trace a one-clock error](array-scope/docs/PINS.md) · [Explore write priority](array-scope/arbitration.html) · [Compare retry ports](array-scope/ports.html) · [Compare lookup timing](array-scope/lookup.html) · [Compare prefetch limits](array-scope/pressure.html) · [Move the sampling window](array-scope/windows.html) · [Stress the controller](array-scope/disturbance.html) · [Edit the retry controller](array-scope/feedback.html) · [Check independent starts](array-scope/alignment.html) · [Inspect retry timing](array-scope/blind.html) · [Compare layouts](array-scope/partition.html) · [Keep a result](array-scope/retention.html) · [Audit a write](array-scope/bank.html) · [Move reset](array-scope/restart.html) · [Trace a byte](array-scope/packed.html) · [Isolate one wait](array-scope/reduction.html) · [Catch a stale byte](array-scope/cache.html) · [Split memory](array-scope/storage.html) · [Choose a tile order](array-scope/orders.html) · [Where stalls land](array-scope/waits.html) · [Deadline lab](array-scope/uncertainty.html) · [One clock apart](array-scope/phase.html) · [First divergence](array-scope/divergence.html) · [Reset sweep](array-scope/recovery.html) · [Port replay](array-scope/handshake.html) · [Memory timing](array-scope/overlap.html) · [Traffic plot](array-scope/examples/traffic.svg) · [Offline inspector](array-scope/index.html) · [Exact planner](array-scope/planner.py) | [Repository](https://github.com/leopark0623-png/array-scope) |
| **[Bass Head RevB](bass-head-revb/)** · KiCad, Python | How much of a five-string bass's low B passes through the switchable high-pass filter? | [Nine schematic sheets](bass-head-revb/Bass_Head_RevB_Schematic.pdf) · [Design report](bass-head-revb/Bass_Head_RevB_Engineering_Report.pdf) · [AC sweep](bass-head-revb/verification/integrated_ac_response.csv) | [Repository](https://github.com/leopark0623-png/bass-head-revb) |
| **[CircuitLedger](circuitledger/)** · JavaScript, C++17 | What do component tolerance and purchasing assumptions change in an electronics design? | [Circuit model](circuitledger/docs/MODEL_NOTES.md) · [Numerical reference](circuitledger/native/reference.cpp) · [RevB parts example](circuitledger/examples/revb.csv) | [Repository](https://github.com/leopark0623-png/circuitledger) |
| **[BraidLab](braidlab/)** · JavaScript, SciPy | How do sample geometry, fit window and calibration affect a composite test result? | [Methods](braidlab/docs/METHODS.md) · [Synthetic specimen data](braidlab/dist/examples/) · [Research context](braidlab/docs/RESEARCH_BRIEF.md) | [Repository](https://github.com/leopark0623-png/braidlab) |
| **[LoopCheck](loopcheck/)** · JavaScript, Node.js | Can a transmitter meet both endpoints and still miss a midrange tolerance? | [Paired readings](loopcheck/examples/drift.csv) · [Decision logic](loopcheck/engine.js) · [Tests](loopcheck/tests/) | [Repository](https://github.com/leopark0623-png/loopcheck) |
| **[Motor Replay](motor-replay/)** · Python | Did a motor miss its deadline, or was feedback missing? | [Normal cycle](motor-replay/examples/cycle.svg) · [Late response](motor-replay/examples/late.svg) · [Gap](motor-replay/examples/gap.svg) | [Repository](https://github.com/leopark0623-png/motor-replay) |
| **[Bass EQ Lab](bass-eq-lab/)** · C++17, Python | Why does an 80 Hz boost of 5 dB produce 4.87 dB with all bands active? | [6.4 s audio comparison](bass-eq-lab/examples/bass-ab.wav) · [Response plot](bass-eq-lab/examples/response.svg) · [Tests](bass-eq-lab/tests/) | [Repository](https://github.com/leopark0623-png/bass-eq-lab) |
| **[FrameTrace](frame-trace/)** · C11, Python | Can a receiver reject a corrupted sensor frame and still count a gap across counter wraparound? | [Annotated trace](frame-trace/examples/trace.svg) · [Event log](frame-trace/examples/events.csv) · [Decoder](frame-trace/src/frame.c) | [Repository](https://github.com/leopark0623-png/frame-trace) |
| **[CAN Deadline](can-deadline/)** · Python, embedded scheduling | Can a moderate-load CAN network still miss deadlines when periodic releases align? | [Latency chart](can-deadline/examples/latency.svg) · [Synthetic network](can-deadline/examples/network.json) · [Event trace](can-deadline/examples/trace.csv) | — |
| **[GridDrop](grid-drop/)** · C++17, NumPy | Where should a second power feed go when the load moves? | [DC drop maps](grid-drop/examples/comparison.svg) · [35 candidate sites](grid-drop/examples/sites.csv) · [Solver](grid-drop/src/mesh.hpp) | [Repository](https://github.com/leopark0623-png/grid-drop) |
| **[NeutralScope](neutral-scope/)** · Python, NumPy, SciPy | Can two loads with 20% phase current THD draw different neutral currents? | [Phasor comparison](neutral-scope/examples/comparison.svg) · [Synthetic capture](neutral-scope/examples/short.csv) · [Results](neutral-scope/examples/summary.csv) | [Repository](https://github.com/leopark0623-png/neutral-scope) |
| **[TimingGraph](timing-graph/)** · Python, graph algorithms | Which path limits setup margin, and can a faster path fail hold timing? | [Slack chart](timing-graph/examples/report.svg) · [Synthetic netlist](timing-graph/examples/pipeline.json) · [Tests](timing-graph/tests/) | [Repository](https://github.com/leopark0623-png/timing-graph) |
| **[FaultVector](fault-vector/)** · Python, digital test | Which input vectors expose every observable single stuck-at fault? | [Coverage chart](fault-vector/examples/coverage.svg) · [Synthetic interlock](fault-vector/examples/safety_interlock.json) · [Fault report](fault-vector/examples/report.json) | — |
| **[ADC Guard](adc-guard/)** · C++20, Python | Can fixed-point ADC conversion stay monotonic while detecting rail and step faults? | [Diagnostic plot](adc-guard/examples/report.svg) · [Synthetic samples](adc-guard/examples/synthetic.csv) · [C++ pipeline](adc-guard/src/adc_guard.cpp) | — |
| **[RelayMargin](relay-margin/)** · C++17, Python | Can adjacent relays retain a 0.300 s coordination margin across a fault-current range? | [Curve report](relay-margin/examples/report.svg) · [Coordination results](relay-margin/examples/coordination.csv) · [C++ optimizer](relay-margin/src/relay_margin.hpp) | — |
| **[BuckLoop](buck-loop/)** · Python, power electronics | How does sampled PI control change a buck converter's response to a doubled load? | [Load-step plot](buck-loop/examples/response.svg) · [Synthetic configuration](buck-loop/examples/config.json) · [Summary](buck-loop/examples/summary.json) | — |
| **[PDN Sweep](pdn-sweep/)** · Python, power integrity | Can a decoupling network meet an 80 mΩ target after component anti-resonance is included? | [Impedance chart](pdn-sweep/examples/impedance.svg) · [Synthetic network](pdn-sweep/examples/network.json) · [Tolerance trials](pdn-sweep/examples/tolerance.csv) | — |
| **[Reg Map Lint](reg-map-lint/)** · Python, C11, verification | Can one register specification produce consistent firmware constants and access behavior? | [Verification report](reg-map-lint/generated/report.svg) · [Generated C header](reg-map-lint/generated/registers.h) · [Transaction trace](reg-map-lint/generated/trace.csv) | — |
| **[Sensor Vote](sensor-vote/)** · C++17, Python, instrumentation | Can redundant sensors reject one fault and stop reporting when redundancy is lost? | [Fault-isolation report](sensor-vote/examples/report.svg) · [Synthetic trace](sensor-vote/examples/result.csv) · [C++ voter](sensor-vote/src/sensor_vote.cpp) | — |
| **[Edge Index](edge-index/)** · Python, algorithms | How much work can an exact-key time index remove from repeated measurement-log queries? | [Operation chart](edge-index/examples/report.svg) · [Event table](edge-index/examples/events.csv) · [Query audit](edge-index/examples/queries.csv) | — |
| **[CDC Pulse](cdc-pulse/)** · SystemVerilog, C++17, Python | When can a toggle synchronizer lose source events before the destination sees them? | [Phase sweep](cdc-pulse/examples/report.svg) · [260 scenarios](cdc-pulse/examples/sweep.csv) · [RTL](cdc-pulse/rtl/cdc_pulse_toggle.sv) | — |
| **[Precharge Guard](precharge-guard/)** · C++17, Python, power control | When may a DC-link main contactor close, and which startup faults must prevent it? | [Scenario chart](precharge-guard/examples/report.svg) · [Decision summary](precharge-guard/examples/summary.csv) · [C++ model](precharge-guard/src/precharge_guard.cpp) | — |
| **[ISR RingCheck](isr-ringcheck/)** · C11 atomics, Python | Can an interrupt producer pass samples to foreground code without blocking, reordering or hiding overload? | [Depth trace](isr-ringcheck/examples/report.svg) · [Operation audit](isr-ringcheck/examples/trace.csv) · [C11 queue](isr-ringcheck/src/isr_ring.c) | — |
| **[Op-Amp Margin](opamp-margin/)** · Python, C++17, analog analysis | How much isolation resistance recovers feedback stability under a capacitive load, and what bandwidth does it cost? | [Margin sweep](opamp-margin/examples/report.svg) · [42 cases](opamp-margin/examples/sweep.csv) · [C++ reference](opamp-margin/src/reference.cpp) | — |
| **[Spin Sense](spin-sense/)** · Python, C++17, vibration DSP | Can an offline vibration log recover shaft speed when sampling is noncoherent or a harmonic is stronger? | [Error report](spin-sense/examples/report.svg) · [Estimate table](spin-sense/examples/estimates.csv) · [Synthetic log](spin-sense/examples/noncoherent.csv) | — |
| **[Harness Check](harness-check/)** · Python, C++17, manufacturing test | Can four safe stimulus patterns uniquely diagnose every modeled single open, short or swapped pair in an eight-wire harness? | [Verification graphic](harness-check/examples/verification.svg) · [65 signatures](harness-check/examples/fault_signatures.csv) · [C++ reference](harness-check/src/reference.cpp) | [Project ZIP](harness-check/harness-check.zip) |
| **[PWM Interlock](pwm-interlock/)** · Python, C++17, power electronics | Do complementary gate-command logs preserve deadtime, pulse-width and emergency-stop timing contracts? | [Scenario audit](pwm-interlock/examples/report.svg) · [Result table](pwm-interlock/examples/results.csv) · [C++ reference](pwm-interlock/src/reference.cpp) | [Project ZIP](pwm-interlock/pwm-interlock.zip) |
| **[MNA Bench](mna-bench/)** · Python, C++17, numerical circuits | Can a compact Modified Nodal Analysis solver handle ideal voltage sources, reject floating networks and expose dense-solver scaling? | [Scaling report](mna-bench/examples/report.svg) · [Solved circuits](mna-bench/examples/solutions.json) · [C++ reference](mna-bench/src/reference.cpp) | [Project ZIP](mna-bench/mna-bench.zip) |
| **[ECC Scrub](ecc-scrub/)** · SystemVerilog, Python, C++17 | Can a 39-bit SECDED word correct every single-bit error, detect every double-bit error and request safe memory scrubbing? | [Coverage report](ecc-scrub/examples/report.svg) · [3,605 vectors](ecc-scrub/examples/vectors.csv) · [SystemVerilog RTL](ecc-scrub/rtl/ecc_secded.sv) | [Project ZIP](ecc-scrub/ecc-scrub.zip) |
| **[RC Drift](rc-drift/)** · Python, pandas, scikit-learn, Java | Can five gain ratios improve detection of downward cutoff drift on simulated RC filters? | [Holdout results](rc-drift/metrics.csv) |
| **[RTD Cal](rtd-cal/)** · Python, C++17, instrumentation | How much do three-wire compensation, ADC quantization and analog-chain corners change a PT100 estimate? | [Error report](rtd-cal/examples/report.svg) · [325 cases](rtd-cal/examples/results.csv) · [C++ reference](rtd-cal/src/reference.cpp) | [Project ZIP](rtd-cal/rtd-cal.zip) |

## A sensor that passes both endpoints

In the synthetic 0–250 kPa example, a 125 kPa input should produce 12 mA. The rising sweep produces 12.0512 mA, so the error is 0.0512 / 16 × 100 = **+0.320% of span**. The falling sweep reads 11.9792 mA at the same pressure. Both endpoints pass the example ±0.25% rule. Testing in both directions reveals a 0.450% gap at midpoint.

![LoopCheck synthetic error across the reference range](loopcheck/preview.svg)

## Follow the amplifier design

Start with the [calculated response](bass-head-revb/verification/eq_response.png). At 30.87 Hz the filter model predicts −1.51 dB in Deep mode and −5.90 dB in Tight mode. The [netlist check](bass-head-revb/verify_design.py) compares actual schematic connectivity to intended pin assignments. The [parts example](circuitledger/examples/revb.csv) maps each reference to a planning cost in CAD. Import it into CircuitLedger to explore purchasing assumptions.

## Reproduce the checks

Run from the repository root with Node.js 20+, a C11 compiler (`cc`), a C++17 compiler (`g++`) and Python 3.10+ with NumPy, SciPy and Matplotlib.

```sh
python3 verify.py
(cd motor-replay && python3 -m unittest discover -s tests -v)
(cd bass-eq-lab && python3 -B -m unittest discover -s tests -v)
(cd frame-trace && python3 -B -m unittest discover -s tests -v)
(cd grid-drop && python3 -B -m unittest discover -s tests -v)
(cd neutral-scope && OPENBLAS_NUM_THREADS=1 python3 -B -m unittest discover -s tests -v)
(cd timing-graph && python3 -B -m unittest discover -s tests -v && python3 -B verify.py)
(cd adc-guard && python3 -B -m unittest discover -s tests -v && python3 -B verify.py)
(cd relay-margin && python3 -B -m unittest discover -s tests -v && python3 -B verify.py)
(cd fault-vector && python3 -B verify.py)
(cd buck-loop && python3 -B verify.py)
(cd can-deadline && python3 -B verify.py)
(cd pdn-sweep && python3 -B verify.py)
(cd reg-map-lint && python3 -B verify.py)
(cd sensor-vote && python3 -B verify.py)
(cd edge-index && python3 -B verify.py)
(cd cdc-pulse && python3 -B verify.py && python3 -B -m unittest discover -s tests -v)
(cd precharge-guard && python3 -B verify.py && python3 -B -m unittest discover -s tests -v)
(cd isr-ringcheck && python3 -B verify.py && python3 -B -m unittest discover -s tests -v)
(cd opamp-margin && python3 -B verify.py && python3 -B -m unittest discover -s tests -v)
(cd spin-sense && OPENBLAS_NUM_THREADS=1 python3 -B verify.py && OPENBLAS_NUM_THREADS=1 python3 -B -m unittest discover -s tests -v)
(cd harness-check && python3 -B verify.py && python3 -B -m unittest discover -s tests -v)
(cd pwm-interlock && python3 -B verify.py && python3 -B -m unittest discover -s tests -v)
(cd mna-bench && python3 -B verify.py && python3 -B -m unittest discover -s tests -v)
(cd ecc-scrub && python3 -B verify.py && python3 -B -m unittest discover -s tests -v)
(cd rtd-cal && python3 -B verify.py && python3 -B -m unittest discover -s tests -v)
(cd array-scope && make check)
```

The second command runs the [Motor Replay checks](motor-replay/README.md#verification-and-limits). The third command builds and tests [Bass EQ Lab](bass-eq-lab/README.md#verification-and-limits). The fourth checks [FrameTrace](frame-trace/README.md#verification-and-limits) against a synthetic byte stream. The fifth compares [GridDrop](grid-drop/README.md#verification-and-limits) with independent circuit solutions. The sixth checks [NeutralScope](neutral-scope/README.md#verification-and-limits) against analytical and FFT references. The seventh checks [TimingGraph](timing-graph/README.md#limits) against exhaustive path enumeration and regenerates its saved reports. The eighth compiles [ADC Guard](adc-guard/README.md#limits), tests every 12-bit code and regenerates its synthetic CSV and SVG. The ninth checks [RelayMargin](relay-margin/README.md#verification) against an exhaustive Python search and reproduces four saved artifacts. The tenth compares [FaultVector](fault-vector/README.md#verification) with an independent scalar simulator and regenerates its JSON and SVG reports. The eleventh checks [BuckLoop](buck-loop/README.md#verification) against an analytical DC result and a half-step numerical convergence run. The twelfth replays [CAN Deadline](can-deadline/README.md#verification) releases before and after phase planning and checks arbitration, blocking and infeasible deadlines. The thirteenth sweeps [PDN Sweep](pdn-sweep/README.md#verification) complex impedance, searches discrete damping ESR and repeats 128 seeded tolerance trials. The fourteenth checks [Reg Map Lint](reg-map-lint/README.md#verification) structure and RW/RO/W1C behavior, generates a C11 header and compiles its static assertions. The fifteenth compiles [Sensor Vote](sensor-vote/README.md#verification), replays 140 synthetic samples and checks trip, recovery and fail-silent decisions. The sixteenth runs [Edge Index](edge-index/README.md#verification), compares 1,000 indexed windows with complete scans and verifies identical event sequences. The seventeenth compiles [CDC Pulse](cdc-pulse/README.md#verification), cross-checks 260 event-rate and phase scenarios in Python and C++, and preserves an intentional event-loss case. The eighteenth compiles [Precharge Guard](precharge-guard/README.md#verification), compares five DC-link startup scenarios in Python and C++, and verifies four distinct fault responses. The nineteenth compiles [ISR RingCheck](isr-ringcheck/README.md#verification), compares 10,240 C/Python queue results and stress-tests 200,000 ordered thread transfers. The twentieth compiles [Op-Amp Margin](opamp-margin/README.md#verification), cross-checks 42 loop-gain cases with independent Python and C++ frequency searches. The twenty-first compiles [Spin Sense](spin-sense/README.md#verification), compares six vibration estimates from a Python FFT and C++ direct DFT, and rejects a noise-only control. The twenty-second compiles [Harness Check](harness-check/README.md), verifies 65 unique single-fault signatures, and compares every result with an independent C++ reference. The twenty-third compiles [PWM Interlock](pwm-interlock/README.md), audits seven synthetic gate-command scenarios, and cross-checks timing metrics and violation codes with C++17. The twenty-fourth compiles [MNA Bench](mna-bench/README.md), solves eight synthetic DC circuits in Python and C++, rejects a floating network, and records residual and scaling evidence. The twenty-fifth compiles [ECC Scrub](ecc-scrub/README.md), compares 3,605 injected-error vectors in Python and C++, and preserves a three-bit miscorrection as an explicit limit. The twenty-sixth compiles [RTD Cal](rtd-cal/README.md), compares 325 three-wire PT100 and ADC-chain cases in Python and C++, and records the uncompensated lead error beside the compensated corner error. Add `--kicad` to the first command to export a new netlist and run KiCad electrical rules checks using KiCad CLI 10. The [verification record](VERIFICATION.md) separates software tests, numerical comparisons and schematic checks. Hardware performance and laboratory use remain unverified. All example measurements are synthetic and all pricing is illustrative.











