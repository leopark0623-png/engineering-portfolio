# CircuitLedger release verification

Verification date: **9 December 2026**. Version: **1.0.0**.

This record distinguishes calculation checks, browser observations and tests that could not be completed. A numerical match does not establish physical hardware performance or business demand.

## Automated result

The final complete Node test run reported:

- **48 named tests passed; 0 failed; 0 skipped.**
- **12 CSV interoperability tests.**
- **33 calculation, validation and export tests.**
- **3 native-reference tests**, including **30 circuit scenarios and 30 economics scenarios** compared against a separately compiled C++17 implementation.

The 60 native scenario comparisons occur inside the named test suite; they are not an additional 60 named tests. Compilation used `g++` with C++17, optimization and warning flags. Native numerical agreement uses a relative/absolute tolerance of `2e-10 × max(1, |reference|)`.

Commands:

```bash
npm test
npm run verify:native
```

`npm run test:unit` runs the JavaScript-only cases when a C++ compiler is unavailable. The app does not require the native compiler to run in a browser.

## What the tests establish

| Area | Concrete checks |
| --- | --- |
| Circuit equations | Independent conductance derivation, loaded divider, loaded RC pole, separate external source impedance, response at the pole, step endpoint and resistor-tolerance corners. |
| Tolerance experiment | Fixed-seed reproducibility, exact-corner bounds, histogram sample conservation, zero tolerance, one sample, and requested-headroom versus raw-reference compliance. |
| Production economics | All attempted assemblies are charged, saleable units are whole counts, contribution includes selling costs, fixed cost recovery, positive/negative contribution, zero/one good unit. |
| Procurement | MOQ as a minimum, whole component rounding, leftover inventory, consumed cost versus purchased cash, and fractional material quantities. |
| Numerical robustness | Finite inputs, bounded totals, no silent blank-to-zero coercion, null for undefined unit quantities, and integer-boundary regression cases. |
| File handling | Quoted CSV commas/newlines/quotes, UTF-8 marker, header aliases, missing-price rejection, size/row limits, schema-consistent text bounds, round-trip costed BOM, and spreadsheet formula neutralization. |
| C++ reference | 60 comparisons plus malformed-input rejection and valid JSON/null output for zero-good-unit conditions. |

### Real defects found and corrected

- `100 × 0.07` originally rounded a component requirement up to 8 because of binary floating-point noise. It now produces 7.
- `375 × 18.4%` now produces 69 whole saleable units rather than 68.
- `0.28 / 0.02` now yields 14 break-even units rather than 15.
- A small modeled ADC load no longer appears to improve external source-driving capability: loaded RC resistance and external ADC-driving resistance are separately represented.
- Valid CSV text field bounds now match the project schema, preserving round-trip behavior.
- The browser view now describes zero-good-unit cost as undefined rather than implying that no production cost was incurred.

## Desktop browser checks completed

Using the actual application in the managed Chrome preview:

1. The overview, Circuit Lab, BOM/Production, Compare and Report pages rendered and navigated.
2. A baseline snapshot was named and saved through the displayed prompt.
3. Raising the maximum input from 16.8 V to 24 V changed worst-case output from approximately 2.972 V to 4.245 V and produced a failed ADC limit check.
4. A 2,000-sample tolerance experiment ran and reported zero compliance for that deliberately over-range scenario.
5. E24 alternatives were generated, and applying a displayed candidate changed the resistor inputs and restored modeled headroom compliance.
6. The comparison table retained the original snapshot independently of current inputs.
7. Setting production yield to zero displayed undefined per-unit results without Infinity or NaN.
8. Reloading the page retained the edited scenario and saved snapshot.
9. Loading the baseline restored its circuit and production inputs.
10. The report displayed assumptions, formulas, model limitations and references.
11. Project JSON and editable BOM CSV downloads completed. Their returned files were read, with the expected project wrapper and BOM column structure present.

Application JavaScript syntax checks passed for the app, calculation layer and SVG visual helpers. Browser extension metadata errors were observed from the automation environment; they were not application-source errors.

## Verification limits

- **End-to-end file chooser import was not verified.** The cloud browser/tool timed out during the test and reset its JavaScript session. The importer/parser and validation behavior are covered by automated tests, but a completed interactive import is not claimed.
- **The narrow mobile viewport was not visually verified.** A local responsive-preview navigation failed in the browser environment. Responsive CSS is implemented; no workaround around browser access policy was attempted.
- **Browser PDF output was not captured.** The print action and dedicated print CSS are implemented. PDF pagination and a saved browser PDF have not been certified by this release record.
- No actual hardware was built or measured. No SPICE run was executed in this environment. No supplier API, customer transaction, paid account or real revenue was tested.
- C++ and JavaScript implement the same intended model. Their agreement helps find implementation discrepancies; shared modeling assumptions can still be wrong for a specific physical device.

## Reproducing the default scenario

All values below are calculated from the shipped **illustrative** inputs:

| Result | Value |
| --- | ---: |
| Nominal output | 2.088045937 V |
| Worst-high output at maximum input | 2.971631168 V |
| Nominal filter cutoff | 194.609246 Hz |
| Modeled saleable units | 475 |
| Production cost per saleable unit | CAD 24.072632 |
| Contribution per saleable unit | CAD 51.527368 |
| Constant-unit-cost break-even | 179 saleable units |
| Upfront scenario cash | CAD 20,634.50 |
| Batch result, all saleable units sold | CAD 15,275.50 |

These figures demonstrate reproducibility, not product-market viability or expected earnings.
