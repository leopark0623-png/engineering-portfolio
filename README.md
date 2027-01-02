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
| **[ArrayScope](array-scope/)** · C++17, Python, JavaScript | Can two matrix schedules incur seven cache misses yet finish five cycles apart? | [Offline inspector](array-scope/index.html) · [Packing comparison](array-scope/docs/PACKING.md) · [Two read ports](array-scope/docs/TWO_PORTS.md) · [Output banks](array-scope/docs/OUTPUT_BANKS.md) · [Bank timing](array-scope/docs/BANK_TIMING.md) · [Output lookahead](array-scope/docs/PACK_AHEAD.md) · [Three-policy replay](array-scope/guarded.html) · [Fair bus](array-scope/fair-bus.html) · [Wait bounds](array-scope/wait-bounds.html) · [Launch grid](array-scope/phase-risk.html) · [Commit replay](array-scope/commit-risk.html) · [Receiver replay](array-scope/observed.html) · [Atomic publication](array-scope/retained.html) · [Bank swap](array-scope/bank-reader.html) · [Two vs three banks](array-scope/producer-banks.html) · [Output arbitration](array-scope/output-port.html) · [Paired store forecasts](array-scope/store-bound.html) · [Fixed-rate publication](array-scope/docs/STORE_BOUND.md#from-a-byte-to-a-batch) · [Workload sweep](array-scope/commit-sweep.html) · [Input phase replay](array-scope/phase-guard.html) · [Schedule memory](array-scope/slot-rom.html) · [Terminal slot replay](array-scope/tail.html) · [Two batches](array-scope/batch-recovery.html) · [Matrix launch](array-scope/batch-recovery.html#shape) · [Reader phase](array-scope/batch-recovery.html#drain) · [Lookahead](array-scope/lookahead.html) · [Tile replay](array-scope/tile-forecast.html) · [Decision budget](array-scope/decision-work.html) · [Index reuse](array-scope/grant-reuse.html) · [First-use budget](array-scope/lazy-grant.html) · [Grant scheduling lab](array-scope/staged-grant.html) · [Table allocation](array-scope/grant-pool.html) · [Grant replay](array-scope/late-grant.html) · [Grant cost lab](array-scope/hybrid-grant.html) · [Pulse timing](array-scope/pulse-phase.html) · [Pulse port replay](array-scope/pulse-port.html) · [Decision deadlines](array-scope/clocked-pair.html) · [Shared timeline](array-scope/forecast-window.html) · [Check a stalled request](array-scope/docs/DUPLEX.md) · [Trace diagram](array-scope/examples/duplex.svg) · [Exact planner](array-scope/planner.py) · [Late feedback](array-scope/late-feedback.html) · [Reset replay](array-scope/stream-pins.html) · [Pin checks](array-scope/docs/STREAM_PINS.md) · [Cancelled half-word](array-scope/docs/PIN_BUS.md) · [Byte replay](array-scope/byte-replay.html) · [Cancelled offers](array-scope/docs/OFFER_SOURCES.md) · [Source vs. value](array-scope/examples/source_window.svg) · [Tile boundaries](array-scope/tile-carry.html) · [Two-tile trace](array-scope/docs/TILE_CARRY.md) · [Multiplier pins](array-scope/operand-isolation.html) · [Switching comparison](array-scope/docs/OPERAND_ISOLATION.md) · [Registered timer](array-scope/registered-timer.html) · [Capacity comparison](array-scope/docs/REGISTERED_TIMER.md) · [Timer FIFO](array-scope/timer-fifo.html) · [Reset replay](array-scope/docs/TIMER_FIFO.md) · [Read channel](array-scope/read-channel.html) · [Read deadlines](array-scope/docs/READ_CHANNEL.md) · [Job 51 decision](array-scope/docs/LATE_READ.md) · [Timestamp experiment](array-scope/timestamp-margin.html) · [Error bound](array-scope/docs/TIMESTAMP_MARGIN.md) · [Timing lab](array-scope/window-pair.html) · [Timing bit](array-scope/docs/WINDOW_PAIR.md) · [Seven futures](array-scope/fallback-map.html) · [Unseen reports](array-scope/docs/FALLBACK.md) · [Causal limit](array-scope/docs/CAUSAL_FEEDBACK.md) · [Schedule bounds](array-scope/docs/LATE_FEEDBACK.md) · [Report timing lab](array-scope/sample-time.html) · [Switch-direction tests](array-scope/docs/SAMPLE_TIME.md) · [One bit of history](array-scope/pause-history.html) · [Storage comparison](array-scope/docs/PAUSE_HISTORY.md) · [Pause tradeoffs](array-scope/pause-frontier.html) · [Worst-case bounds](array-scope/docs/PAUSE_FRONTIER.md) · [Launch phase atlas](array-scope/launch-window.html) · [Transfer results](array-scope/docs/LAUNCH_WINDOW.md) · [Decision window](array-scope/pause-revision.html) · [One-clock counterexample](array-scope/docs/PAUSE_REVISION.md) · [Mid-batch timing lab](array-scope/calendar-switch.html) · [Switch analysis](array-scope/docs/CALENDAR_SWITCH.md) · [Change memory timing](array-scope/phase-gaps.html#transfer) · [36-byte controller](array-scope/docs/PAUSE_TRANSFER.md) · [Compare two readings](array-scope/phase-gaps.html#paired) · [Storage and worst case](array-scope/docs/PAIRED_PAUSE.md) · [Sensor feedback](array-scope/phase-gaps.html#feedback) · [Controller proof](array-scope/docs/PAUSE_FEEDBACK.md) · [Plan pauses](array-scope/phase-gaps.html#finite) · [Minimax search](array-scope/docs/FINITE_SCHEDULE.md) · [Schedule gaps](array-scope/phase-gaps.html) · [False winner](array-scope/docs/PHASE_GAPS.md) · [Chain jobs](array-scope/phase-chain.html) · [Phase graph](array-scope/docs/PHASE_CHAIN.md) · [Vary retry setup](array-scope/phase-setup.html) · [Setup costs](array-scope/docs/PHASE_SETUP.md) · [Replay clock 571](array-scope/phase-progress.html) · [Bank planning](array-scope/docs/PHASE_PROGRESS.md) · [Vary hint errors](array-scope/phase-drift.html#hint) · [Workload results](array-scope/docs/PHASE_HINT.md) · [Test the first-wait rule](array-scope/phase-drift.html#policy) · [Held-out results](array-scope/docs/PHASE_POLICY.md) · [Compare probe costs](array-scope/phase-drift.html#probe) · [Move the slow phase](array-scope/phase-drift.html) · [Learn from replies](array-scope/retry-modes.html#learning) · [Compare issue policies](array-scope/retry-modes.html#experiment) · [Explore bank timing](array-scope/retry-modes.html) · [Inspect response swaps](array-scope/retry-swaps.html) · [Inject a recorder fault](array-scope/latency-order.html#integrity) · [Test sparse capture](array-scope/latency-order.html#capture) · [Trace grant 7](array-scope/latency-order.html) · [Compare slot feedback](array-scope/docs/FREE_SLOT.md) · [Inspect two cancellations](array-scope/double-reset.html) · [Compare commit and quiet](array-scope/retirement.html) · [Inspect a cancelled reply](array-scope/response-restart.html) · [Compare panel resets](array-scope/panel-restart.html) · [Reset a held read](array-scope/launch-restart.html) · [Replay a reset fault](array-scope/launch-gate.html) · [Replay a 36-clock penalty](array-scope/launch-risk.html#registered) · [Test a one-clock read shift](array-scope/launch-risk.html#phase) · [Set a slowdown limit](array-scope/launch-risk.html) · [Same matrix, different start](array-scope/fixed-launch.html) · [Two latency changes](array-scope/latency-pair.html) · [One-clock boundary](array-scope/latency-step.html) · [Hidden latency](array-scope/selector-phase.html) · [Variable waits](array-scope/selector-jitter.html) · [Lookup timing](array-scope/selector-lookup.html) · [Shared branches](array-scope/selector-dag.html) · [Selector storage](array-scope/selector-rom.html) · [Selector timing](array-scope/selector.html) · [When to launch](array-scope/ready.html) · [Timing planner](array-scope/lane-watch.html#planner) · [Corner test](array-scope/lane-watch.html#corner) | [Repository](https://github.com/leopark0623-png/array-scope) |
| **[Bass Head RevB](bass-head-revb/)** · KiCad, Python | How much of a five-string bass's low B passes through the switchable high-pass filter? | [Nine schematic sheets](bass-head-revb/Bass_Head_RevB_Schematic.pdf) · [Design report](bass-head-revb/Bass_Head_RevB_Engineering_Report.pdf) · [AC sweep](bass-head-revb/verification/integrated_ac_response.csv) | [Repository](https://github.com/leopark0623-png/bass-head-revb) |
| **[CircuitLedger](circuitledger/)** · JavaScript, C++17 | What do component tolerance and purchasing assumptions change in an electronics design? | [Circuit model](circuitledger/docs/MODEL_NOTES.md) · [Numerical reference](circuitledger/native/reference.cpp) · [RevB parts example](circuitledger/examples/revb.csv) | [Repository](https://github.com/leopark0623-png/circuitledger) |
| **[BraidLab](braidlab/)** · JavaScript, SciPy | How do sample geometry, fit window and calibration affect a composite test result? | [Methods](braidlab/docs/METHODS.md) · [Synthetic specimen data](braidlab/dist/examples/) · [Research context](braidlab/docs/RESEARCH_BRIEF.md) | [Repository](https://github.com/leopark0623-png/braidlab) |
| **[LoopCheck](loopcheck/)** · JavaScript, Node.js | Can a transmitter meet both endpoints and still miss a midrange tolerance? | [Paired readings](loopcheck/examples/drift.csv) · [Decision logic](loopcheck/engine.js) · [Tests](loopcheck/tests/) | [Repository](https://github.com/leopark0623-png/loopcheck) |
| **[Motor Replay](motor-replay/)** · Python | Did a motor miss its deadline, or was feedback missing? | [Normal cycle](motor-replay/examples/cycle.svg) · [Late response](motor-replay/examples/late.svg) · [Gap](motor-replay/examples/gap.svg) | [Repository](https://github.com/leopark0623-png/motor-replay) |
| **[Bass EQ Lab](bass-eq-lab/)** · C++17, Python | Why does an 80 Hz boost of 5 dB produce 4.87 dB with all bands active? | [6.4 s audio comparison](bass-eq-lab/examples/bass-ab.wav) · [Response plot](bass-eq-lab/examples/response.svg) · [Tests](bass-eq-lab/tests/) | [Repository](https://github.com/leopark0623-png/bass-eq-lab) |
| **[FrameTrace](frame-trace/)** · C11, Python | Can a receiver reject a corrupted sensor frame and still count a gap across counter wraparound? | [Annotated trace](frame-trace/examples/trace.svg) · [Event log](frame-trace/examples/events.csv) · [Decoder](frame-trace/src/frame.c) | [Repository](https://github.com/leopark0623-png/frame-trace) |
| **[CAN Deadline](can-deadline/)** · Python, embedded scheduling | Can a moderate-load CAN network still miss deadlines when periodic releases align? | [Latency chart](can-deadline/examples/latency.svg) · [Synthetic network](can-deadline/examples/network.json) · [Event trace](can-deadline/examples/trace.csv) | [Repository](https://github.com/leopark0623-png/can-deadline) |
| **[GridDrop](grid-drop/)** · C++17, NumPy | Where should a second power feed go when the load moves? | [DC drop maps](grid-drop/examples/comparison.svg) · [35 candidate sites](grid-drop/examples/sites.csv) · [Solver](grid-drop/src/mesh.hpp) | [Repository](https://github.com/leopark0623-png/grid-drop) |
| **[NeutralScope](neutral-scope/)** · Python, NumPy, SciPy | Can two loads with 20% phase current THD draw different neutral currents? | [Phasor comparison](neutral-scope/examples/comparison.svg) · [Synthetic capture](neutral-scope/examples/short.csv) · [Results](neutral-scope/examples/summary.csv) | [Repository](https://github.com/leopark0623-png/neutral-scope) |
| **[TimingGraph](timing-graph/)** · Python, graph algorithms | Which path limits setup margin, and can a faster path fail hold timing? | [Slack chart](timing-graph/examples/report.svg) · [Synthetic netlist](timing-graph/examples/pipeline.json) · [Tests](timing-graph/tests/) | [Repository](https://github.com/leopark0623-png/timing-graph) |
| **[FaultVector](fault-vector/)** · Python, digital test | Which input vectors expose every observable single stuck-at fault? | [Coverage chart](fault-vector/examples/coverage.svg) · [Synthetic interlock](fault-vector/examples/safety_interlock.json) · [Fault report](fault-vector/examples/report.json) | [Repository](https://github.com/leopark0623-png/fault-vector) |
| **[ADC Guard](adc-guard/)** · C++20, Python | Can fixed-point ADC conversion stay monotonic while detecting rail and step faults? | [Diagnostic plot](adc-guard/examples/report.svg) · [Synthetic samples](adc-guard/examples/synthetic.csv) · [C++ pipeline](adc-guard/src/adc_guard.cpp) | [Repository](https://github.com/leopark0623-png/adc-guard) |
| **[RelayMargin](relay-margin/)** · C++17, Python | Can adjacent relays retain a 0.300 s coordination margin across a fault-current range? | [Curve report](relay-margin/examples/report.svg) · [Coordination results](relay-margin/examples/coordination.csv) · [C++ optimizer](relay-margin/src/relay_margin.hpp) | [Repository](https://github.com/leopark0623-png/relay-margin) |
| **[BuckLoop](buck-loop/)** · Python, power electronics | How does sampled PI control change a buck converter's response to a doubled load? | [Load-step plot](buck-loop/examples/response.svg) · [Synthetic configuration](buck-loop/examples/config.json) · [Summary](buck-loop/examples/summary.json) | [Repository](https://github.com/leopark0623-png/buck-loop) |
| **[PDN Sweep](pdn-sweep/)** · Python, power integrity | Can a decoupling network meet an 80 mΩ target after component anti-resonance is included? | [Impedance chart](pdn-sweep/examples/impedance.svg) · [Synthetic network](pdn-sweep/examples/network.json) · [Tolerance trials](pdn-sweep/examples/tolerance.csv) | [Repository](https://github.com/leopark0623-png/pdn-sweep) |
| **[Reg Map Lint](reg-map-lint/)** · Python, C11, verification | Can one register specification produce consistent firmware constants and access behavior? | [Verification report](reg-map-lint/generated/report.svg) · [Generated C header](reg-map-lint/generated/registers.h) · [Transaction trace](reg-map-lint/generated/trace.csv) | [Repository](https://github.com/leopark0623-png/reg-map-lint) |
| **[Sensor Vote](sensor-vote/)** · C++17, Python, instrumentation | Can redundant sensors reject one fault and stop reporting when redundancy is lost? | [Fault-isolation report](sensor-vote/examples/report.svg) · [Synthetic trace](sensor-vote/examples/result.csv) · [C++ voter](sensor-vote/src/sensor_vote.cpp) | [Repository](https://github.com/leopark0623-png/sensor-vote) |
| **[Edge Index](edge-index/)** · Python, algorithms | How much work can an exact-key time index remove from repeated measurement-log queries? | [Operation chart](edge-index/examples/report.svg) · [Event table](edge-index/examples/events.csv) · [Query audit](edge-index/examples/queries.csv) | [Repository](https://github.com/leopark0623-png/edge-index) |
| **[CDC Pulse](cdc-pulse/)** · SystemVerilog, C++17, Python | When can a toggle synchronizer lose source events before the destination sees them? | [Phase sweep](cdc-pulse/examples/report.svg) · [260 scenarios](cdc-pulse/examples/sweep.csv) · [RTL](cdc-pulse/rtl/cdc_pulse_toggle.sv) | [Repository](https://github.com/leopark0623-png/cdc-pulse) |
| **[Precharge Guard](precharge-guard/)** · C++17, Python, power control | When may a DC-link main contactor close, and which startup faults must prevent it? | [Scenario chart](precharge-guard/examples/report.svg) · [Decision summary](precharge-guard/examples/summary.csv) · [C++ model](precharge-guard/src/precharge_guard.cpp) | [Repository](https://github.com/leopark0623-png/precharge-guard) |
| **[ISR RingCheck](isr-ringcheck/)** · C11 atomics, Python | Can an interrupt producer pass samples to foreground code without blocking, reordering or hiding overload? | [Depth trace](isr-ringcheck/examples/report.svg) · [Operation audit](isr-ringcheck/examples/trace.csv) · [C11 queue](isr-ringcheck/src/isr_ring.c) | [Repository](https://github.com/leopark0623-png/isr-ringcheck) |
| **[Op-Amp Margin](opamp-margin/)** · Python, C++17, analog analysis | How much isolation resistance recovers feedback stability under a capacitive load, and what bandwidth does it cost? | [Margin sweep](opamp-margin/examples/report.svg) · [42 cases](opamp-margin/examples/sweep.csv) · [C++ reference](opamp-margin/src/reference.cpp) | [Repository](https://github.com/leopark0623-png/opamp-margin) |
| **[Spin Sense](spin-sense/)** · Python, C++17, vibration DSP | Can an offline vibration log recover shaft speed when sampling is noncoherent or a harmonic is stronger? | [Error report](spin-sense/examples/report.svg) · [Estimate table](spin-sense/examples/estimates.csv) · [Synthetic log](spin-sense/examples/noncoherent.csv) | [Repository](https://github.com/leopark0623-png/spin-sense) |
| **[Harness Check](harness-check/)** · Python, C++17, manufacturing test | Can four safe stimulus patterns uniquely diagnose every modeled single open, short or swapped pair in an eight-wire harness? | [Verification graphic](harness-check/examples/verification.svg) · [65 signatures](harness-check/examples/fault_signatures.csv) · [C++ reference](harness-check/src/reference.cpp) | [Repository](https://github.com/leopark0623-png/harness-check) · [Project ZIP](harness-check/harness-check.zip) |
| **[PWM Interlock](pwm-interlock/)** · Python, C++17, power electronics | Do complementary gate-command logs preserve deadtime, pulse-width and emergency-stop timing contracts? | [Scenario audit](pwm-interlock/examples/report.svg) · [Result table](pwm-interlock/examples/results.csv) · [C++ reference](pwm-interlock/src/reference.cpp) | [Repository](https://github.com/leopark0623-png/pwm-interlock) · [Project ZIP](pwm-interlock/pwm-interlock.zip) |
| **[MNA Bench](mna-bench/)** · Python, C++17, numerical circuits | Can a compact Modified Nodal Analysis solver handle ideal voltage sources, reject floating networks and expose dense-solver scaling? | [Scaling report](mna-bench/examples/report.svg) · [Solved circuits](mna-bench/examples/solutions.json) · [C++ reference](mna-bench/src/reference.cpp) | [Repository](https://github.com/leopark0623-png/mna-bench) · [Project ZIP](mna-bench/mna-bench.zip) |
| **[ECC Scrub](ecc-scrub/)** · SystemVerilog, Python, C++17 | Can a 39-bit SECDED word correct every single-bit error, detect every double-bit error and request safe memory scrubbing? | [Coverage report](ecc-scrub/examples/report.svg) · [3,605 vectors](ecc-scrub/examples/vectors.csv) · [SystemVerilog RTL](ecc-scrub/rtl/ecc_secded.sv) | [Repository](https://github.com/leopark0623-png/ecc-scrub) · [Project ZIP](ecc-scrub/ecc-scrub.zip) |
| **[RC Drift](rc-drift/)** · Python, pandas, scikit-learn, Java | Can five gain ratios improve detection of downward cutoff drift on simulated RC filters? | [Holdout results](rc-drift/metrics.csv) | [Repository](https://github.com/leopark0623-png/rc-drift) |
| **[RTD Cal](rtd-cal/)** · Python, C++17, instrumentation | How much do three-wire compensation, ADC quantization and analog-chain corners change a PT100 estimate? | [Error report](rtd-cal/examples/report.svg) · [325 cases](rtd-cal/examples/results.csv) · [C++ reference](rtd-cal/src/reference.cpp) | [Repository](https://github.com/leopark0623-png/rtd-cal) · [Project ZIP](rtd-cal/rtd-cal.zip) |

<details>
<summary>ArrayScope · Offline demos (100)</summary>

- [Replay a same-clock lane swap](array-scope/lane-watch.html) · [Compare timestamps, source lanes and test patterns](array-scope/docs/LANE_WATCH.md)
- [Trace an obsolete operand through a correct bus transfer](array-scope/input-watch.html) · [Experiment](array-scope/docs/INPUT_WATCH.md)
- [Compare waiting and tagging after reset](array-scope/link-watch.html)
- [Replay a missed bank refill](array-scope/bank-watch.html)
- [Inspect a lost cache hit](array-scope/cache-boundary.html) · [Flip the write phase](array-scope/cache-boundary.html#stage)
- [Step through a shifted hold](array-scope/cadence.html)
- [Explore which errors cancel](array-scope/sum-guard.html)
- [Catch a one-clock error across tiles](array-scope/flight.html)
- [Switch faults between executions](array-scope/compact.html)
- [Distinguish pairs of missing additions](array-scope/pair-faults.html)
- [Explore simultaneous accumulator errors](array-scope/mac-loss.html#moments)
- [Replay a missing multiply-accumulate event](array-scope/mac-loss.html)
- [Edit a product tap layout](array-scope/tap-plan.html)
- [Did the mesh move or did a recorded bit flip?](array-scope/masked.html#witness)
- [Compare identical traces under different schedules](array-scope/masked.html#phase)
- [Catch a register changing during a hold](array-scope/masked.html#holds)
- [Check a register CSV against its own input pins](array-scope/masked.html#capture)
- [Trace a multiplier fault that disappears from the final matrix](array-scope/masked.html)
- [Share a counter across clipped tiles](array-scope/tile-origin.html#sharedPhase)
- [Rotate one address check per accepted transfer](array-scope/tile-origin.html#laneRotation)
- [Redirect writes between equal matrix entries](array-scope/tile-origin.html#addressWatch)
- [Distinguish two faults with the same final matrix](array-scope/tile-origin.html#snapshotCheck)
- [Replay a stable wrong byte across reset](array-scope/tile-origin.html#storeReference)
- [Toggle faults during a held write](array-scope/tile-origin.html#storeWatch)
- [Step through a wider port and a delayed tile](array-scope/tile-origin.html#port)
- [Flip reset bits and replay a false timeout](array-scope/retry-hints.html)
- [Compare two resets with each reset alone](array-scope/reset-origin.html) · [Adjust capture duration](array-scope/reset-origin.html#visibility)
- [Freeze a mismatch and trade recent history for reset context](array-scope/sink-trigger.html)
- [Choose trace sink probes and find a missed byte](array-scope/sink-probes.html)
- [Find the first read-port mismatch or missing retry](array-scope/peer-audit.html) · [Inspect a stale refill](array-scope/peer-audit.html#refillFault)
- [Return order and head-of-line blocking](array-scope/peer-order.html)
- [Read window and sink backpressure](array-scope/peer-window.html)
- [Two competing readers](array-scope/two-clients.html)
- [Shared port timing](array-scope/port-phase.html)
- [Trace reader, ring storage and matrix stalls](array-scope/trace-reader.html#coupled) · [Diagnose one output](array-scope/trace-reader.html#cell) · [Check a cancelled job](array-scope/trace-reader.html#generations) · [Compare restart timing](array-scope/trace-reader.html#spillSource) · [Reuse idle slots](array-scope/trace-reader.html#spare) · [Explain read waits](array-scope/trace-reader.html#reloadWait) · [Reads across reset](array-scope/trace-reader.html#readState) · [Compare finish times](array-scope/trace-reader.html#bufferedRead) · [Size the ring](array-scope/trace-reader.html#ringSize) · [Test a deadline](array-scope/trace-reader.html#resetDepth) · [Check late resets](array-scope/trace-reader.html#recoveryGrid) · [Choose port timing](array-scope/trace-reader.html#serviceSearch) · [Share the port](array-scope/trace-reader.html#sharedDeadline) · [Check both deadlines](array-scope/trace-reader.html#dualDeadline) · [Vary read latency](array-scope/trace-reader.html#latencyJitter) · [Hold one reply](array-scope/trace-reader.html#sinkStall) · [Compare output storage](array-scope/trace-reader.html#outputBuffer) · [Split a stall](array-scope/trace-reader.html#splitStall)
- [Step through the capture](array-scope/holds.html)
- [Replay a cancelled read](array-scope/operands.html)
- [Collection timing](array-scope/collection.html)
- [Return port replay](array-scope/share.html)
- [Two-reply map](array-scope/pair.html)
- [Reply ID replay](array-scope/pool_guard.html)
- [Slot replay](array-scope/allocation.html)
- [Return bus lab](array-scope/live.html)
- [Return evidence](array-scope/filter.html)
- [Learning from stalls](array-scope/history.html)
- [Startup bounds](array-scope/pause.html)
- [Deployment test](array-scope/deployment.html)
- [Five decisions](array-scope/issue_window.html)
- [Policy port](array-scope/port.html)
- [Table reads](array-scope/directory.html)
- [Controller budget](array-scope/rom.html)
- [READY preview](array-scope/preview.html)
- [Refresh explorer](array-scope/refresh.html)
- [Decision costs](array-scope/regret.html)
- [Clock 23](array-scope/range.html)
- [Hidden latency](array-scope/offer.html)
- [Feedback demo](array-scope/predict.html)
- [Issue replay](array-scope/launch.html)
- [Slot priority](array-scope/rotation.html)
- [Issue timing](array-scope/issue.html)
- [Read latency](array-scope/pace.html)
- [Reset deadlines](array-scope/reserve.html)
- [Burst arbitration](array-scope/burst.html)
- [Shared port](array-scope/echo.html)
- [Slot comparison](array-scope/guard.html)
- [Reply lab](array-scope/wire.html)
- [Tag replay](array-scope/series.html)
- [12-byte comparison](array-scope/credits.html)
- [Reorder buffer](array-scope/reorder.html)
- [Restart timing](array-scope/return-path.html)
- [Tag explorer](array-scope/late.html)
- [Reset sweep](array-scope/bank-reset.html)
- [Response explorer](array-scope/responses.html)
- [Compare read patterns](array-scope/words.html)
- [Lane explorer](array-scope/lanes.html)
- [Heatmap](array-scope/gaps.html)
- [Budget lab](array-scope/scaling.html)
- [Explore write priority](array-scope/arbitration.html)
- [Compare retry ports](array-scope/ports.html)
- [Compare lookup timing](array-scope/lookup.html)
- [Compare prefetch limits](array-scope/pressure.html)
- [Move the sampling window](array-scope/windows.html)
- [Stress the controller](array-scope/disturbance.html)
- [Edit the retry controller](array-scope/feedback.html)
- [Check independent starts](array-scope/alignment.html)
- [Inspect retry timing](array-scope/blind.html)
- [Compare layouts](array-scope/partition.html)
- [Keep a result](array-scope/retention.html)
- [Audit a write](array-scope/bank.html)
- [Move reset](array-scope/restart.html)
- [Trace a byte](array-scope/packed.html)
- [Isolate one wait](array-scope/reduction.html)
- [Catch a stale byte](array-scope/cache.html)
- [Split memory](array-scope/storage.html)
- [Choose a tile order](array-scope/orders.html)
- [Where stalls land](array-scope/waits.html)
- [Deadline lab](array-scope/uncertainty.html)
- [One clock apart](array-scope/phase.html)
- [First divergence](array-scope/divergence.html)
- [Reset sweep](array-scope/recovery.html)
- [Port replay](array-scope/handshake.html)
- [Memory timing](array-scope/overlap.html)

</details>

<details>
<summary>ArrayScope · Technical notes (188)</summary>

- [Verify response ownership after reset](array-scope/docs/LINK_WATCH.md)
- [Detect missing bank grants despite identical mesh samples](array-scope/docs/BANK_WATCH.md)
- [Explain a two-clock prefetch reversal](array-scope/docs/STAGING_WATCH.md)
- [Find a redundant read in the same 202 clocks](array-scope/docs/CACHE_BOUNDARY.md)
- [Check advance timing from accepted transfers](array-scope/docs/CADENCE.md)
- [Fit a second check in 36 bits](array-scope/docs/SUM_GUARD.md)
- [Measure a triggered register window](array-scope/docs/FLIGHT.md)
- [Diagnose the original edge with 36 bits](array-scope/docs/COMPACT.md)
- [Diagnose ambiguous pairs with three readings](array-scope/docs/PAIR_FAULTS.md)
- [Check arithmetic with two accumulator sums](array-scope/docs/SUM_MOMENTS.md)
- [Locate a missing product from nine recorded bits](array-scope/docs/MAC_LOSS.md)
- [Cover every advance with minimum product taps](array-scope/docs/TAP_PLAN.md)
- [Separate timing errors from capture damage](array-scope/docs/PHASE_EVIDENCE.md)
- [Recover mesh advances from one bit per clock](array-scope/docs/MESH_PHASE.md)
- [Find timing errors when every sum is zero](array-scope/docs/HOLD_TIMING.md)
- [Separate input changes from register errors at the same nine locations](array-scope/docs/CAPTURE_IMPORT.md)
- [Find the shortest depth subset that hides a signed multiply error](array-scope/docs/MASKED.md)
- [Compare phase storage and coverage under repeated resets](array-scope/docs/SHARED_PHASE.md)
- [Bound detection time under periodic backpressure](array-scope/docs/LANE_ROTATION.md)
- [Compare address sampling for word and byte swaps](array-scope/docs/ADDRESS_WATCH.md)
- [Bound changes between acceptance and publication](array-scope/docs/SNAPSHOT_CHECK.md)
- [Check accepted bytes and count reference dot products](array-scope/docs/STORE_REFERENCE.md)
- [Compare exact and indexed store checks without a clock log](array-scope/docs/STORE_WATCH.md)
- [Audit port backpressure and replay timed mesh samples](array-scope/docs/PORT_CAPTURE.md)
- [Recover a missing tile number across resets and retries](array-scope/docs/TILE_ORIGIN.md)
- [Identify late writes and separate recorder errors with one byte per clock](array-scope/docs/WRITE_CAPTURE.md)
- [Distinguish one late accumulator write from two with five trace bits](array-scope/docs/LOCAL_WRITE.md)
- [Find a one-clock mesh delay even when every final sum is right](array-scope/docs/ADVANCE.md)
- [Distinguish burst losses with 24 independent recorder counts](array-scope/docs/BURST_CAPTURE.md)
- [Locate a dropped and repeated sample during a stalled read](array-scope/docs/SAMPLE_GAP.md)
- [Find the one sample that cuts worst peer turnaround from 54 to 52 clocks](array-scope/docs/SAMPLE38.md)
- [Bound peer turnaround when any one ready pulse can slip](array-scope/docs/UNKNOWN_SLIP.md)
- [Test when a scheduling decision must precede its evidence](array-scope/docs/PHASE_SLIP.md)
- [Meet both deadlines with one ready sample](array-scope/docs/PHASE_ADMISSION.md)
- [Compare one extra word under sustained backpressure](array-scope/docs/OUTPUT_BUFFER.md)
- [Track a stalled receiver and slot reuse](array-scope/docs/SINK_STALL.md)
- [Protect deadlines against variable read latency](array-scope/docs/LATENCY_JITTER.md)
- [Meet two deadlines with overlapping reads](array-scope/docs/DUAL_DEADLINE.md)
- [Share the port while meeting a joint deadline](array-scope/docs/SHARED_DEADLINE.md)
- [Meet a 147-clock deadline at fixed port bandwidth](array-scope/docs/SERVICE_SEARCH.md)
- [Test reader resets through trace delivery](array-scope/docs/RECOVERY_GRID.md)
- [When a larger ring misses a deadline](array-scope/docs/RESET_DEPTH.md)
- [Size a trace ring across sink phases](array-scope/docs/RING_SIZE.md)
- [Compare matrix publication and trace completion](array-scope/docs/BUFFERED_READ.md)
- [Detect a stale response with an unchanged matrix](array-scope/docs/READ_STATE.md)
- [Explain opposite outcomes at equal bandwidth](array-scope/docs/RELOAD_WAIT.md)
- [Reuse idle slots for partial sums](array-scope/docs/SPARE.md)
- [Trace a partial sum across a change in matrix shape](array-scope/docs/SPILL_SOURCE.md)
- [Catch a stale output even when its value is correct](array-scope/docs/GENERATIONS.md)
- [Separate a wrong matrix entry from a lost descriptor](array-scope/docs/CELL_TRACE.md)
- [Compare retry deadlines and observation costs](array-scope/docs/RETRY_HINTS.md)
- [Catch a late byte error after matrix publication](array-scope/docs/VISIBILITY.md)
- [Trace a skipped byte offset clear across two resets](array-scope/docs/RESET_ORIGIN.md)
- [Predict stalled bytes and compare equal capture budgets](array-scope/docs/SINK_TRIGGER.md)
- [Select a minimum set of probes and test it on unseen inputs](array-scope/docs/SINK_PROBES.md)
- [Predict retries and compare reset visibility across 96 positions](array-scope/docs/ISSUE_PLAN.md)
- [Split three blocked clocks across two replies](array-scope/docs/SPLIT_STALL.md)
- [Catch stale data on an output register refill](array-scope/docs/STORAGE_AUDIT.md)
- [Replay a stalled response fault in four edges](array-scope/docs/PEER_AUDIT.md)
- [Compare variable-latency return policies with four slots](array-scope/docs/PEER_ORDER.md)
- [Compare read concurrency and sink backpressure across 930 phase pairs](array-scope/docs/PEER_WINDOW.md)
- [Compare fixed slots and round robin with two competing readers](array-scope/docs/TWO_CLIENTS.md)
- [Shift a memory grant by one clock and compare both readers](array-scope/docs/PORT_PHASE.md)
- [Keep out-of-order trace replies and test when fewer reads cost more clocks](array-scope/docs/KEEP_SLOTS.md)
- [Protect accepted trace bytes across a reader reset](array-scope/docs/KEEP_HEAD.md)
- [Replay a partial trace word and compare three link widths](array-scope/docs/TRACE_LINK.md)
- [Compare short and long waits after cancellation](array-scope/docs/COOLDOWN.md)
- [Isolate the timing effect of one retry decision](array-scope/docs/RETRY_PATH.md)
- [Minimize a reader reset counterexample](array-scope/docs/RESET_SUBSET.md)
- [Trace useful reads through repeated cancellations](array-scope/docs/RETRY_GUARD.md)
- [Compare trace storage and cancelled read IDs](array-scope/docs/TRACE_BUDGET.md)
- [Share one reply port and check grant bounds](array-scope/docs/REPLY_BURST.md)
- [Separate descriptor replies and test address reuse](array-scope/docs/DESCRIPTOR_LANE.md)
- [When read priority delays publication](array-scope/docs/BOUNDED_REPLY.md)
- [Separate read data from write acknowledgements](array-scope/docs/SPLIT_REPLY.md)
- [Reserve spill replies and compare two delay assignments](array-scope/docs/SPILL_CREDITS.md)
- [Size the response buffer while the producer is stopped](array-scope/docs/SPILL_ARRIVALS.md)
- [Compare equal trace storage budgets on a live matrix job](array-scope/docs/COUPLED.md)
- [Reuse a trace address while a cancelled read is outstanding](array-scope/docs/RING.md)
- [Reserve response slots and trace a reply after the end marker](array-scope/docs/TRACE_READER.md)
- [Size a trace FIFO and compare drop versus hold](array-scope/docs/CAPTURE.md)
- [Recover a missing job and distinguish ambiguous wiring faults](array-scope/docs/LOST_ROW.md)
- [Find a hidden data error and diagnose descriptor wiring with six jobs](array-scope/docs/PAYLOAD.md)
- [Check every receiver clock and replay a two-clock failure](array-scope/docs/RECEIVER.md)
- [Trace a cancelled descriptor reply across tag reuse](array-scope/docs/SHADOW.md)
- [Check which matrix actually reaches the consumer](array-scope/docs/HANDOFF.md)
- [Separate two identical traces with one reset bit](array-scope/docs/DIAGNOSE.md)
- [Inspect a width-aware replacement and a false speedup](array-scope/docs/WIDE.md)
- [Separate response order from skipped read delays](array-scope/docs/TAIL_ORDER.md)
- [Track partial-sum reuse and eviction](array-scope/docs/CLEAN_PAIR.md)
- [Compare two fair round-robin policies](array-scope/docs/TURNS.md)
- [Catch a stale grant after reset](array-scope/docs/LANE_RESET.md)
- [Predict the reset edge that changes the faster layout](array-scope/docs/READ_BOUNDARY.md)
- [Compare queue depth and local partial sums at 28 bytes](array-scope/docs/PAIR_REPLAY.md)
- [Isolate the cost of a cancelled write](array-scope/docs/JOB_LATENCY.md)

- [Compare spill banks and reproduce a stale write](array-scope/docs/SPILL_BANKS.md)

- [Check reset timing at publication](array-scope/docs/COMMIT_WINDOW.md)

- [Find the shortest reset burst that breaks a budget](array-scope/docs/RESET_GRAPH.md)
- [Check a paired recovery budget](array-scope/docs/ISSUE_GUARD.md)
- [Compare setup arbitration](array-scope/docs/SETUP_PORT.md)
- [Find a missed deadline](array-scope/docs/ADVERSARY.md)
- [Change the return phase](array-scope/docs/FORECAST.md)
- [Replay a second reset](array-scope/docs/DEFER.md)
- [Compare one and two tags](array-scope/docs/TAGGED.md)
- [Replay a response collision](array-scope/docs/FETCH.md)
- [Explore setup timing](array-scope/docs/DESCRIPTOR.md)
- [Check a recovery deadline](array-scope/docs/DEADLINE.md)
- [Replay a late write](array-scope/docs/RESHAPE.md)
- [Compare job replacement](array-scope/docs/JOB_SWITCH.md)
- [Trace a double reset](array-scope/docs/RESET_TRAIN.md)
- [Check response arbitration](array-scope/docs/RETURN_LANE.md)
- [Compare store forwarding](array-scope/docs/POSTED.md)
- [Replay a late store](array-scope/docs/SPILL.md)
- [Size a read queue](array-scope/docs/PANEL_QUEUE.md)
- [Trace an early overwrite](array-scope/docs/REFILL.md)
- [Compare split-K passes](array-scope/docs/SPLIT_K.md)
- [Size an accumulator](array-scope/docs/ACCUMULATOR.md)
- [Inspect a transient](array-scope/docs/WAVE.md)
- [Match the bus](array-scope/docs/GRANT_SEARCH.md)
- [Reduce an ID conflict](array-scope/docs/BURSTS.md)
- [Explore return stalls](array-scope/docs/CREDIT_SINK.md)
- [Trace credit returns](array-scope/docs/RETURN_CREDITS.md)
- [Compare queue placement](array-scope/docs/CAPACITY.md)
- [Compare response buffers](array-scope/docs/ELASTIC.md)
- [Investigate reset timing](array-scope/docs/LEND.md)
- [Compare early replay](array-scope/docs/ROLLING.md)
- [Size reply ID lifetimes](array-scope/docs/REPLAY_SIZE.md)
- [Control read latency](array-scope/docs/READ_DELAY.md)
- [Compare parity links](array-scope/docs/PARITY.md)
- [Trace a wrong operand](array-scope/docs/SOURCE_BYTES.md)
- [Inspect raw responses](array-scope/docs/INGRESS.md)
- [Check a stalled response](array-scope/docs/HOLDS.md)
- [Reduce a failure](array-scope/docs/REPLY_REDUCTION.md)
- [Trace a stale byte](array-scope/docs/WITNESS.md)
- [Matrix shapes](array-scope/docs/SHAPE.md)
- [Grant timing](array-scope/docs/REGISTERED.md)
- [Service order](array-scope/docs/OLDEST.md)
- [Memory link study](array-scope/docs/QUEUE.md)
- [ID allocation study](array-scope/docs/REUSE.md)
- [Sharing proof](array-scope/docs/SHARE.md)
- [Service guarantees](array-scope/docs/GUARANTEE.md)
- [Deadline analysis](array-scope/docs/PAIR.md)
- [Duplicate handling](array-scope/docs/POOL_GUARD.md)
- [Allocation study](array-scope/docs/ALLOCATION.md)
- [Tagged replies](array-scope/docs/WATCH.md)
- [Monitor design](array-scope/docs/LIVE.md)
- [Observation costs](array-scope/docs/EPOCH.md)
- [Filter study](array-scope/docs/FILTER.md)
- [History study](array-scope/docs/HISTORY.md)
- [Bound study](array-scope/docs/PAUSE.md)
- [Screening study](array-scope/docs/DEPLOYMENT.md)
- [Phase study](array-scope/docs/ISSUE_WINDOW.md)
- [Port timing](array-scope/docs/PORT.md)
- [Lookup study](array-scope/docs/DIRECTORY.md)
- [Packed policies](array-scope/docs/POLICY_ROM.md)
- [Policy search](array-scope/docs/PREVIEW.md)
- [Wait budgets](array-scope/docs/REFRESH.md)
- [Analysis](array-scope/docs/REGRET.md)
- [Interval study](array-scope/docs/RANGE.md)
- [Sampling study](array-scope/docs/OFFER.md)
- [Prediction study](array-scope/docs/PREDICT.md)
- [Timing proof](array-scope/docs/LAUNCH.md)
- [Capacity bound](array-scope/docs/ROTATION.md)
- [Matched reads](array-scope/docs/ISSUE.md)
- [Queue analysis](array-scope/docs/PACE.md)
- [Feasibility search](array-scope/docs/RESERVE.md)
- [Deadline tradeoff](array-scope/docs/BURST.md)
- [Duplicate replay](array-scope/docs/ECHO.md)
- [Reuse costs](array-scope/docs/GUARD.md)
- [28 substitutions](array-scope/docs/WIRE.md)
- [Reset counterexample](array-scope/docs/SERIES.md)
- [Read credits](array-scope/docs/CREDITS.md)
- [Depth comparison](array-scope/docs/REORDER.md)
- [Shared port](array-scope/docs/RETURN_PATH.md)
- [Late replies](array-scope/docs/LATE.md)
- [Commit boundary](array-scope/docs/BANK_RESET.md)
- [Registered reads](array-scope/docs/RESPONSES.md)
- [Word boundaries](array-scope/docs/WORDS.md)
- [Bank conflicts](array-scope/docs/BANKING.md)
- [Copy scheduling](array-scope/docs/COPY.md)
- [Panel reuse](array-scope/docs/RECYCLE.md)
- [Buffer sizing](array-scope/docs/ENVELOPE.md)
- [One-clock reversal](array-scope/docs/SHIFTS.md)
- [Read stalls](array-scope/docs/HOLES.md)
- [Size the array](array-scope/docs/SCALING.md)
- [Replay packed inputs](array-scope/docs/REPLAY.md)
- [Separate two cancelling faults](array-scope/docs/TAP.md)
- [Trace a one-clock error](array-scope/docs/PINS.md)

</details>

<details>
<summary>ArrayScope · Plots, source and supporting files (3)</summary>

- [Drain comparison](array-scope/examples/watch.svg)
- [Budget graph](array-scope/examples/epoch.svg)
- [Traffic plot](array-scope/examples/traffic.svg)

</details>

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
