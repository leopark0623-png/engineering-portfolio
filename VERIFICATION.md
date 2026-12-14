# Verification record

Local checks on 14 December 2026 used Node.js 24.24.0, g++ 14.2.0, Python 3.12, SciPy 1.17.0 and KiCad CLI 10.0.8. Run `python3 verify.py --kicad` from the repository root. A temporary working copy keeps regenerated plots and netlists separate from the archived design.

| Project | Reproducible checks | Interpretation |
| --- | --- | --- |
| Bass Head RevB | 157 components, 473 pin checks, 0 mismatches. KiCad returned 0 errors and 0 warnings under the supplied ERC settings. Four AC cases each cover 150 frequencies. | Largest complex relative disagreement between the linear netlist solver and analytic response was 1.47 × 10⁻⁶ or less. SPICE decks are supplied for further work. Bench measurements are outstanding. |
| CircuitLedger | 49 Node tests including the RevB parts import. Numerical comparisons cover 30 circuit scenarios and 30 cost scenarios using a C++17 reference. | The 157 reference/value pairs match the RevB BOM. CAD 1,077.00 is the example cost of electrical parts for one unit. Pricing, labor and production assumptions need independent confirmation. |
| BraidLab | 109 Node tests and 62 additional SciPy comparisons. The CLI generated tensile, thermal and creep reports from synthetic fixtures. | The software is an independent project inspired by published work. No lab data, instrument validation or research endorsement is claimed. |
| LoopCheck | 24 Node tests cover arithmetic, decision boundaries, CSV and CLI handling, and interface events with a small DOM fixture. SVG coordinates are checked at six widths. | The tests run without an installed browser. They cover simulated events and plot geometry. Browser rendering and physical calibration remain separate checks. |

The 182 Node tests count each named test once. The 60 C++ cases are already exercised inside CircuitLedger's suite. The SciPy comparisons and KiCad results are reported separately.
