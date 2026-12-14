# Numeric verification record

Run on 2026-12-09 using Node 24.22.3 and GCC 14.2.0 in the project execution environment. Results below are **computed model outputs for illustrative inputs**, not measurements or business results.

## Executed checks

- `npm test`: 48 named tests passed at this checkpoint, including circuit analytical checks, validation, deterministic sampling, procurement/yield/break-even boundaries, zero-good-unit behavior, spreadsheet-safe CSV handling, and native verification. The test count can change as subsequent UI/integration work adds tests.
- `npm run verify:native`: 30 circuit scenarios and 30 economic scenarios matched the separately compiled C++17 reference within the documented relative/absolute numerical tolerance. Reference outputs include nullable zero-good-unit metrics, procurement counts, and sell-through stress outcomes.
- The C++ implementation uses conductance equations for the circuit, while the browser uses equivalent loaded-divider equations. Agreement checks implementation consistency; it does not validate the physical model against hardware.

## Default illustrative project

| Computed quantity | Value |
| --- | ---: |
| Loaded DC gain | 0.17400382808421788 |
| Output at nominal 12 V input | 2.0880459370106146 V |
| Output at maximum 16.8 V input, nominal components | 2.9232643118148607 V |
| Maximum-input, worst-high resistor corner output | 2.971631167542292 V |
| Loaded RC Thevenin resistance | 8178.179919958239 ohm |
| Worst-case ADC driving resistance, excluding ADC load | 8328.070175438595 ohm |
| Nominal filter cutoff | 194.6092463721537 Hz |
| Ideal ADC input-referred LSB | 4.630151367187499 mV |
| Saleable units from 500 attempts at assumed 95% yield | 475 |
| Components consumed per attempt | CAD 16.28 |
| Labor per attempt | CAD 5.50 |
| Production cost, including assumed contingency | CAD 11434.50 |
| Production cost per good unit | CAD 24.07263157894737 |
| Contribution per good unit | CAD 51.52736842105264 |
| Fixed-cost break-even, constant unit cost assumption | 179 good units |
| Component procurement cash | CAD 8140.00 |
| Upfront procurement, production and fixed-cost cash | CAD 20634.50 |
| Batch result if every saleable unit sells | CAD 15275.50 |

The break-even count is a constant-unit-economics approximation and differs from recovering the full committed cost of this specific 500-attempt batch. The sell-through stress model explicitly charges that full batch production cost and fixed costs:

| Assumed share of good units sold | Units sold (floor) | Full-batch cost-recovery result |
| --- | ---: | ---: |
| 25% | 118 | CAD -11713.70 |
| 50% | 237 | CAD -2717.30 |
| 75% | 356 | CAD 6279.10 |
| 100% | 475 | CAD 15275.50 |

These are hypothetical sensitivity cases, not forecasts, historical sales, accounting net profit, or claims of recoverable inventory value.

## Deterministic tolerance example

For 2,000 samples and seed 42, independent uniform top/bottom resistor variations within their entered tolerances give: minimum 2.877511652821997 V; maximum 2.9693826880196608 V; mean 2.9238547492764555 V; fifth percentile 2.8910426426106293 V; ninety-fifth percentile 2.95731205069289 V. All sampled outputs meet this example's requested headroom threshold. This sample fraction is **not manufacturing yield**, and the deterministic worst-case calculation remains separate.

## Boundary regressions

- 100 attempts × 0.07 parts per attempt requires 7 parts, not 8.
- 375 attempts × 18.4% yield produces 69 modeled good units, not 68.
- CAD 0.28 fixed cost ÷ CAD 0.02 contribution breaks even at 14 units, not 15.
- A 120-unit requirement with MOQ 100 purchases 120 units, not 200.
- Zero saleable units returns `null` for undefined per-unit cost/contribution and break-even; committed production and fixed costs remain visible.
- Aggregate scenario totals above CAD 1 trillion are rejected to preserve useful monetary precision.

The first three cases normalize only floating-point noise within four machine epsilons of an integer. Genuine fractional quantities beyond that bound keep their required floor/ceiling treatment.
