# Verification record

Local checks on 14 December 2026 used Node.js 24.24.0, g++ 14.2.0, Python 3.12, SciPy 1.17.0 and KiCad CLI 10.0.8. Run `python3 verify.py --kicad` from the repository root. A temporary working copy keeps regenerated plots and netlists separate from the archived design.

| Project | Reproducible checks | Interpretation |
| --- | --- | --- |
| Bass Head RevB | 157 components, 473 pin checks, 0 mismatches. KiCad returned 0 errors and 0 warnings under the supplied ERC settings. Four AC cases each cover 150 frequencies. | Largest complex relative disagreement between the linear netlist solver and analytic response was 1.47 × 10⁻⁶ or less. SPICE decks are supplied for further work. Bench measurements are outstanding. |
| CircuitLedger | 49 Node tests including the RevB parts import. Numerical comparisons cover 30 circuit scenarios and 30 cost scenarios using a C++17 reference. | The 157 reference/value pairs match the RevB BOM. CAD 1,077.00 is the example cost of electrical parts for one unit. Pricing, labor and production assumptions need independent confirmation. |
| BraidLab | 109 Node tests and 62 additional SciPy comparisons. The CLI generated tensile, thermal and creep reports from synthetic fixtures. | The software is an independent project inspired by published work. No lab data, instrument validation or research endorsement is claimed. |
| LoopCheck | 24 Node tests cover arithmetic, decision boundaries, CSV and CLI handling, and interface events with a small DOM fixture. SVG coordinates are checked at six widths. | The tests run without an installed browser. They cover simulated events and plot geometry. Browser rendering and physical calibration remain separate checks. |

The 182 Node tests count each named test once. The 60 C++ cases are already exercised inside CircuitLedger's suite. The SciPy comparisons and KiCad results are reported separately.

## Project verification added 15 December 2026

These project-level suites were run from their published source directories. TimingGraph uses only the Python standard library. The other tools use the dependencies stated in their READMEs.

| Project | Reproducible checks | Interpretation |
| --- | --- | --- |
| Motor Replay | 25 Python tests cover timing thresholds, chatter, gaps, invalid logs and CLI status codes. | All example signals are synthetic. PLC, drive and motor behavior remain unverified. |
| Bass EQ Lab | 18 Python tests compile the C++17 processor and compare its response with an independent frequency-domain model. | The audio and filter response are generated examples. Converter and analog performance are outside the model. |
| FrameTrace | 14 Python tests compile the C11 decoder and replay CRC errors, sequence gaps and counter wraparound. | Captures are synthetic byte streams. Hardware UART timing and electrical levels are unverified. |
| GridDrop | 17 Python tests compile the C++17 solver and compare 10,080 demo node voltages with direct NumPy solutions. | The resistor mesh and load cases are synthetic. Layout extraction and measured rail behavior are outside scope. |
| NeutralScope | 19 Python tests compare phasor, analytical waveform and FFT results. | The captures are synthetic. Instrument calibration and field power-quality conclusions are outside scope. |
| TimingGraph | 23 Python tests cover setup, hold, exact-zero slack, negative skew, parallel paths, invalid graphs and report output. An independent exhaustive path enumerator checks the example arrivals. | The cell and net delays are synthetic. HDL parsing, timing libraries, multiple clocks and sign-off analysis are outside scope. |
| ADC Guard | 20 Python tests compile the C++20 pipeline with warnings treated as errors. Exhaustive coverage compares all 4,096 ADC codes with the independent ideal equation. | The example contains 29 synthetic samples. ADC reference uncertainty, peripheral timing and physical sensor behavior are unverified. |
| RelayMargin | 20 Python tests compile the C++17 solver and compare its discrete TMS choices with an independent exhaustive Python search. A 161-point example and four saved outputs reproduce byte for byte. | The inverse-time curves and radial chain are synthetic. Manufacturer tolerances, CT saturation, breaker clearing time and field settings are outside scope. |
| FaultVector | 16 Python tests compare all 16 patterns and 26 single stuck-at faults with an independent scalar simulator. Five selected vectors cover all 25 detectable faults. | The interlock netlist is synthetic. Sequential logic, delay faults, bridging faults and physical production test remain outside scope. |
| BuckLoop | 18 Python tests check the analytical DC equilibrium, 2 µs versus 1 µs numerical convergence, controller limits, invalid configurations and reproducible reports. | The averaged buck model and load step are synthetic. Switching ripple, nonlinear magnetics, thermal behavior and hardware stability measurements are outside scope. |
| CAN Deadline | 18 Python tests cover arbitration, non-preemptive blocking, frame-length boundaries, 65 scheduled releases, ten resolved demo misses and an intentionally infeasible deadline. | All traffic is synthetic. CAN FD, extended identifiers, jitter, retransmission, clock drift and physical-layer behavior are outside scope. |
| PDN Sweep | 18 Python tests cover complex impedance, endpoint generation, discrete damping search, seeded tolerances, invalid inputs and reproducible CSV, JSON and SVG artifacts. The nominal peak falls from 657.3 mΩ to 53.2 mΩ. | All values are synthetic. Distributed plane modes, package parasitics, regulator impedance, voltage-dependent capacitance and physical VNA correlation are outside scope. |
| Reg Map Lint | 18 Python tests cover structure, masks, RW/RO/W1C semantics, negative cases and reproducible artifacts. A generated header also compiles as C11 with warnings treated as errors. | The four-register peripheral and all transactions are synthetic. Bus timing, HDL, side-effect registers, silicon behavior and vendor-qualified generation are outside scope. |
| Sensor Vote | 18 Python tests compile the C++17 voter and cover median boundaries, transient and persistent faults, trip/recovery persistence, malformed CSV and reproducible artifacts. The valid fused RMSE is 0.111 versus 6.611 for the raw mean. | The 140 samples and faults are synthetic. Common-mode faults, plant dynamics, real sensor noise, bus timing and functional-safety claims are outside scope. |
| Edge Index | 19 Python tests cover hysteresis boundaries, sorted events, binary-search endpoints, invalid windows, 1,000-query equality with linear scans and reproducible artifacts. Indexed queries use 35,268 operations versus 21,391,000 full-scan inspections. | The signals and queries are synthetic. The in-memory exact-key index excludes disk persistence, compression, wildcard queries, missing samples and wall-clock performance claims. |

