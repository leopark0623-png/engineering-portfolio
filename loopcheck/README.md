# LoopCheck

A pressure transmitter looks close to ideal at both endpoints. At midrange the rising reading is 12.0512 mA and the falling reading is 11.9792 mA. Would an endpoint check catch the difference?

[Open the browser tool](index.html) from a downloaded copy of the directory. Both examples are synthetic. The interface, calculator and CLI run locally without dependencies.

![LoopCheck showing rising and falling errors for the midpoint drift example](preview.svg)

## Reproduce the finding

1. Start with **Midpoint drift** at 0–250 kPa. The example tolerance is ±0.25% of the 16 mA span. The illustrative allowance is 0.015% of span.
2. At 125 kPa the 0.0512 mA rising residual is +0.320% of span. The falling residual is −0.130%. Their difference is 0.450% of span. Both endpoints are within the tolerance, yet the rising midpoint exceeds it.
3. Change the allowance to zero. The rising 187.5 kPa reading moves from review to within tolerance. Its +0.240% error sits close to the decision boundary.
4. Switch to **Within tolerance** to compare with a second dataset. Export the per-reading results, or paste your own paired measurements.

## Batch use

Run with Node.js 20 or later from this directory.

```sh
node --test tests/*.test.js
node cli.js examples/within.csv 0 250 0.25 0.015 > results.csv
```

Arguments in order are the input file, lower and upper reference, tolerance and allowance. The last two are percentages of span. The CLI writes a result CSV to stdout and a JSON summary to stderr for valid runs. Exit codes are 0 for within, 1 for outside, 2 for invalid input and 3 for review. The [midpoint drift fixture](examples/drift.csv) deliberately returns 1.

## Data and calculations

Use the exact header in [the example](examples/within.csv) with 3–101 paired rows including both endpoints. The plain numeric CSV accepts a decimal point, optional exponent and no quoted fields. Match sweeps by reference and sort in ascending reference order. The input uses a linear increasing range and mA readings. Values outside 4–20 mA remain visible. Files are limited to 64 KiB.

For normalized reference fraction *f*, the ideal current is 4 + 16*f* mA. The signed error in percent of span is 100 × (observed − ideal) / 16. Given absolute error *e*, allowance *a* and tolerance *t*, the rule accepts *e + a ≤ t*, rejects *e − a > t* and flags all other cases for review. Comparisons allow 10⁻¹⁰ percentage points of floating-point roundoff. The most severe point determines the run.

| Metric | Definition in current units before normalization |
| --- | --- |
| Hysteresis | Largest absolute rising–falling gap at the same reference |
| Zero error | Mean lower-end reading minus 4 mA |
| Span error | Difference between endpoint means minus 16 mA |
| Endpoint nonlinearity | Largest absolute departure of the paired mean from the line through its endpoint means |

The allowance is a declared input. This procedure does not determine traceability or estimate an uncertainty budget. One sweep pair cannot establish repeatability, drift over time or physical cause. The software never controls hardware.
