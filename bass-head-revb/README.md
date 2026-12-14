# Bass Head 500 - Revision B

This release contains a component-level analog bass-head design with a purchased
Hypex NC500MP power-module interface. It is an editable circuit design, not a
fabrication-ready PCB or measured prototype.

## Open these first

- [Bass_Head_RevB_Schematic.pdf](Bass_Head_RevB_Schematic.pdf): all nine circuit sheets.
- [Bass_Head_RevB_Engineering_Report.pdf](Bass_Head_RevB_Engineering_Report.pdf): design choices, equations, measured-versus-calculated boundaries and bring-up plan.
- [Editable KiCad project](kicad/Bass_Head_RevB.kicad_pro): the editable KiCad 10 project.
- [BOM.csv](BOM.csv): electrical BOM; blank footprints still need mechanical selection.

The maximum output rating comes from the module manufacturer: 500 W / 4 ohm and
270 W / 8 ohm at 1 kHz, 1% THD, with duration limited by thermal behavior. The
manufacturer also specifies 100 W continuous at 25 C with adequate cooling.
No assembled-head output-power, distortion or noise measurement is claimed.

## Calculated response

![RevB calculated gain response for EQ and high-pass settings](verification/eq_response.png)

The [AC sweep](verification/integrated_ac_response.csv) contains 150 frequencies per setting.
At the low B of a five-string bass (30.87 Hz), the high-pass model predicts
−1.51 dB in Deep mode and −5.90 dB in Tight mode. These figures refer to the
filter alone. The [verification record](verification/design_results.json)
compares the exported netlist with independent equations.

The [CircuitLedger example](../circuitledger/examples/revb.csv) maps every BOM
reference to an illustrative CAD allowance. These inputs cover electrical parts only.

## Main functions

- About 1 Mohm instrument input; 0 / -12.06 dB pad before the first opamp.
- 0 to +18.43 dB gain; 24.89 / 40.29 Hz second-order HPF.
- Approximately +/-10 dB bass, sweepable mid (144-1487 Hz) and treble.
- Four-node analog peak warning near +/-8.04 Vpeak.
- Master-independent PRE/POST transformer DI; PRE is after input gain and HPF.
- Master-controlled impedance-balanced module input.
- Power-good sequenced mute, signal relay, power clip and DC-fault indicators.

Identical named labels in the schematic are electrically connected, including
across different pages. Module pins keep their original connector prefixes,
for example J4.1 and J6.8. Panel-pot pin assignments are electrical definitions;
check the chosen manufacturer's physical lug orientation before layout.

## Rebuild / verify

The ready-made KiCad project is self-contained with an embedded local symbol
library. It was opened and exported with KiCad 10.0.8.

Generating the drawings from Python currently expects Linux KiCad libraries at
`/usr/share/kicad/symbols`. Opening and editing the delivered project does not
require those generation scripts.

Python dependencies: numpy, scipy, matplotlib, reportlab. The report script uses
DejaVu Sans from the standard Linux font path. Commands from this directory:

```bash
python3 build_design.py
kicad-cli sch export pdf -o Bass_Head_RevB_Schematic.pdf kicad/Bass_Head_RevB.kicad_sch
kicad-cli sch export netlist --format kicadxml -o verification/Bass_Head_RevB.xml kicad/Bass_Head_RevB.kicad_sch
kicad-cli sch erc --format json -o verification/ERC.json kicad/Bass_Head_RevB.kicad_sch
python3 verify_design.py
python3 verify_eq.py
python3 make_report.py
```

The Python analysis uses modified nodal analysis and independently derived
equations. The finite-bandwidth sensitivity model is a generic single-pole
opamp, not the TI macromodel. It does not establish THD+N, real stability margin,
transformer saturation, EMC or thermal performance.

`verification/*.cir` are generated linear AC decks using ideal controlled-source
opamps. They can be opened in an external SPICE simulator. A SPICE engine was
not executed for this release; the recorded results are from Python MNA.

## Files and evidence

- `verification/ERC.json`: KiCad electrical-rules result.
- `verification/expected_pin_nets.json`: intended pin-net definitions.
- `verification/Bass_Head_RevB.xml`: actual exported design connectivity.
- `verification/connectivity_results.json`: comparison of the two.
- `verification/design_results.json`: integrated circuit checks and calculations.
- `verification/eq_results.json`: EQ model checks and internal headroom audit.
- `verification/integrated_ac_response.csv`: nominal input-to-EQ AC curves.
- `verification/eq_response.png` and `.svg`: plotted calculated responses.
- `docs/bench_results_template.csv`: blank measurement log for a real prototype.

## Scope before fabrication

PCB placement/routing, remaining footprint assignments, final connector and
control part numbers, enclosure cooling, fuse coordination and mains-entry
integration still need implementation and review. The power module is kept
intact in its factory buffered configuration. Do not reinterpret its symbol as
a discrete Class D or mains supply design.

The analog board can first be evaluated from a current-limited split bench
supply, with the mains module disconnected. The mains-powered assembly requires
the manufacturer's installation precautions and qualified handling. Protective
earth is permanently bonded to the metal chassis and is never lifted by a
signal-ground switch. See the report for the complete staged validation plan.
