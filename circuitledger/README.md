# CircuitLedger

**An electronics feasibility workbench: analog input decisions, component tolerance, and production economics in one reviewable project.**

CircuitLedger combines a bounded circuit model, an interactive planning application and reproducible numerical verification. Calculations use documented assumptions and illustrative inputs; physical hardware validation and commercial deployment are outside this release.

## The problem

An early electronics builder needs to answer two related questions: will a proposed voltage-sensing input stay inside the intended ADC range, and what happens to manufacturing cost and cash requirements under different build assumptions?

This application lets the builder change a passive input circuit, inspect worst-case resistor tolerance and a seeded Monte Carlo sample, enter a costed BOM, compare snapshots, and export a report. Circuit parameters and prices are explicit assumptions. Component choices do not silently fetch prices or update the BOM: the user must enter a real quotation when available.

## Try the RevB parts list

Open [CircuitLedger Offline](dist/CircuitLedger_Offline.html) from a downloaded
copy. In **BOM & Production**, import [examples/revb.csv](examples/revb.csv).
Each of the 157 rows starts with a [Bass Head RevB](../bass-head-revb/) reference.
The example totals **CAD 1,077.00** for one set of electrical parts. This is a
planning scenario using fixed allowances. The example excludes the chassis,
assembly, freight and tax. Any preloaded selling price or production settings
in the app are independent of this parts list. The divider model remains
separate from the amplifier design.

## Implemented workflow

- **Overview:** modeled circuit checks, production metrics, cost composition, and decision-oriented findings.
- **Circuit Lab:** a loaded resistor-divider/RC-filter model, frequency and step responses, ideal ADC input resolution, separate source-impedance checks, reproducible tolerance sampling, and constrained E24 suggestions.
- **BOM & Production:** editable component costs, assembly/testing labor, yield, MOQ procurement, inventory value, upfront cash, contribution, break-even and lower sell-through scenarios.
- **Compare:** browser-local project snapshots with electrical and financial comparisons.
- **Report & Method:** model assumptions, formulas, interpretation, editable JSON, costed BOM CSV, procurement CSV and a browser-printable report.

All example amounts are **illustrative CAD inputs**. Every saleable unit is assumed sold in the main financial result. The separate sell-through stress view explores lower sales without pretending to predict demand. This is a feasibility prototype, not a validated EDA or accounting product.

## Run locally

Use Node.js 20 or newer for tests. The app itself has no runtime package dependencies and uses standard browser ES modules.

```bash
npm test
npm run verify:native
npm run serve
```

Open `http://localhost:8080`. The serve command requires Python 3. A static HTTP server is needed; opening the HTML directly as a `file:` URL is not the supported workflow. The complete `npm test` suite and `verify:native` require a C++17 compiler (`g++`). Use `npm run test:unit` for the JavaScript-only tests. No package installation is required to run the app or tests. Regenerating the optional documentation/source bundle with `npm run build:materials` requires `npm install` for the pinned Markdown renderer and Python 3.

## Architecture

```text
dist/index.html / styles.css       application shell and responsive presentation
dist/app.js                       views, user actions and browser-local state
dist/core/engine.js                validated, deterministic engineering/cost model
dist/core/defaults.js              explicitly illustrative project presets
dist/core/bom-io.js                bounded CSV import/export with validation
native/                           independent C++17 numerical reference
tests/                            analytical, invalid-input and edge-case checks
scripts/verify-native.mjs          C++/JavaScript comparison workflow
docs/                             model notes and verification record
```

The browser calculation engine is **JavaScript**. The C++ program is a separately compiled reference used for cross-language verification; it is not secretly running in the browser or compiled to WebAssembly. Neither implementation is a substitute for a physical measurement or an independent device-model simulation.

## Model boundaries that matter

The electrical model is an ideal source, source resistance, upper divider resistor, and an output shunted by a lower resistor, a fixed load resistance and a capacitor. It includes static loading and one-pole response. ADC sampling acquisition, nonlinear input protection, noise, parasitics, temperature drift and real component ratings require additional modeling and testing.

The Monte Carlo distribution samples independent, uniform resistor tolerances with a known seed. A modeled compliance fraction is not factory yield. Production yield is a separate user-entered economic assumption.

MOQ is a minimum purchase quantity, not a reel/pack multiple. Unconsumed components are tracked separately from the material consumed in production. Break-even holds unit contribution constant. Taxes, financing, depreciation, actual market demand and many operational costs are outside this release.

## Data and privacy

Project calculations and local saves happen in the browser. This app has no analytics, payment integration, supplier API, remote project database or custom account system. Clearing browser storage removes locally saved work. Export JSON for a portable backup. Hosting authentication and access are managed by the deployment platform separately from the application.

CSV import accepts a header followed by up to 200 rows. Required columns are `name`, `quantity` and `unitCost`; optional columns include `category`, `moq`, `leadDays` and `note`. Costs must be explicit numbers in CAD. A missing price is rejected instead of treated as free. CSV export neutralizes formula-prefixed text for spreadsheet safety.

## Documentation

- [Model and equations](docs/MODEL_NOTES.md)
- [Release validation](docs/VALIDATION.md)

## Primary references

- [Analog Devices: ADC source resistance, loading and acquisition](https://www.analog.com/en/resources/technical-articles/analysis-of-adc-system-distortion-caused-by-source-resistance.html)
- [Analog Devices: statistical tolerance analysis and worst-case analysis](https://www.analog.com/en/resources/technical-articles/how-to-model-statistical-tolerance-analysis.html)
- [U.S. SBA: break-even point calculator](https://www.sba.gov/counseling/plan-your-business/break-even-point-calculator/)

References inform the equations and stated limitations. They do not certify, endorse or validate this implementation.
