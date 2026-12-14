# BraidLab Research Workbench

Version 1.1.0.

A research software prototype for turning tensile, thermal-expansion and creep CSV files into auditable specimen metrics and independent-specimen comparisons. Browser and command line use the same dependency-free JavaScript analysis engine.

## Start

This independent project uses synthetic examples inspired by published research on braided composites. See the [research brief](docs/RESEARCH_BRIEF.md) for the papers and the scope of the analysis.

Serve the `dist` directory locally with Python 3.

```bash
python3 -m http.server 8000 --directory dist
```

Open http://localhost:8000. The browser reads imported data locally; the application does not upload specimen CSV contents. An internet connection is unnecessary when serving the downloaded files locally.

For a zero-setup offline browser version, download and open `dist/BraidLab_Offline.html` directly in a modern browser. It bundles the interface, numerical engine and synthetic generator into one file. The source, CLI, test cases and [example inputs](dist/examples) are all in this directory.

In the interface, select an analysis mode, load its clearly labeled synthetic demo or import your own specimen CSVs, map the measurement columns and units, and set an explicit fit interval. Inspect the selected specimen curve and warnings before comparing groups. Export the results and settings for an audit trail. Each CSV must represent one independent specimen; a repeated acquisition from the same specimen must not be entered as another independent replicate.

For reproducible batch analysis, use Node.js 18 or later. No package installation is required:

```bash
node cli.mjs demo --mode tensile --out ./results/tensile
node cli.mjs demo --mode thermal --out ./results/thermal
node cli.mjs demo --mode creep --out ./results/creep
node --test tests/*.test.mjs
```

Each run writes `report.html`, `analysis.json`, `specimens.csv`, `groups.csv` and `comparisons.csv`. The HTML report is standalone and can be opened directly, archived or printed. Demo runs also write the exact input CSVs and their manifest under `inputs/`.

Large CLI inputs retain every accepted row for numerical analysis and the JSON export. HTML traces use at most 1,600 display points, preserving endpoints and local y extrema in acquisition order; the report states when display sampling was used. The plotted simplification never changes a calculated metric.

## Analyze actual files

Prepare one manifest per analysis mode, with one entry per independently tested specimen:

```json
{
  "specimens": [
    {
      "file": "specimen-01.csv",
      "config": {
        "id": "specimen-01",
        "mode": "tensile",
        "group": "35 deg / control",
        "angle": 35,
        "exposure": 0,
        "columns": {"x": "strain_pct", "y": "load_N"},
        "xUnit": "percent",
        "yUnit": "N",
        "area_mm2": 12,
        "gauge_mm": 50,
        "fitMin": 0.05,
        "fitMax": 0.25
      }
    }
  ]
}
```

```bash
node cli.mjs analyze --manifest ./manifest.json --out ./results
node cli.mjs analyze --manifest ./manifest.json --metric uts_MPa --out ./results/strength
node cli.mjs analyze --manifest ./manifest.json --metric uts_MPa --baseline 0 --out ./results/retention
```

File paths are relative to the manifest. Specimen IDs must be unique. The fit interval is a deliberate operator input and must be inspected on each curve. Do not apply the tensile example interval to a different material without reviewing its response.

## Instrument export import

The importer inspects a bounded header region for generic delimited measurement tables, optional metadata/preamble lines and a separate units row. It suggests channel mappings and physical units only where labels make them recognizable. Every specimen result records the detected header/profile, importer suggestions, explicit manifest settings and warnings. The explicit manifest settings take precedence, including individual x/y column overrides.

If a physical unit remains unresolved, CLI analysis stops and asks for the corresponding manifest field. Changing a suggested column manually requires its unit to be stated explicitly when the new column's unit has not been established. Thermal input requires Celsius (`temperatureUnit: "C"`); no silent Fahrenheit conversion is performed. Generic table recognition is not a certified integration with any instrument model, vendor or firmware.

An example tensile file with separate units can contain:

```text
Exported test: specimen 01
Strain,Load
%,N
0.05,36
0.10,72
0.15,108
0.20,144
0.25,180
```

The manifest may map `columns` to `Strain` and `Load`. Set `xUnit: "percent"` and `yUnit: "N"` explicitly if the file labels or suggested mapping are ambiguous. Review the import audit rather than treating recognition confidence as proof of a correct measurement channel.

## Calibration and measurement uncertainty

Fit a clean comma-separated table of reference loads against raw sensor readings:

```bash
node cli.mjs calibrate --file ./calibration.csv --raw raw_V --reference force_N --out ./calibration
```

The result uses **reference = gain × raw + offset**. The command writes coefficients, residual diagnostics, calibration range and an original-byte SHA-256 in JSON/CSV. It does not silently apply the coefficients to specimen files. Review units, reference uncertainty, traceability, hysteresis, range and residuals before using a calibration to prepare physical-unit channels.

To propagate a declared relative standard uncertainty budget into tensile modulus, add this to the specimen's `config`:

```json
"uncertaintyBudget": {
  "signalRel_pct": 0.5,
  "areaRel_pct": 1.0,
  "gaugeRel_pct": 0.3,
  "strainRel_pct": 0.4
}
```

Values are **one-standard-deviation relative percentages**, not absolute sensor units or manufacturer accuracy limits. The output includes component contributions, combined standard uncertainty and expanded uncertainty with coverage factor k = 2. Gauge-length uncertainty contributes only when displacement/gauge conversion is used. These estimates appear in `analysis.json`, `uncertainty.csv` and the report; they do not replace independent-specimen confidence intervals. This limited uncorrelated first-order budget does not model all systematic error or guarantee 95% coverage.

## Matched-angle retention

`--baseline 0` adds `retention_by_angle.csv` for `modulus_GPa` or `uts_MPa`. Each exposed-condition mean is compared against the unambiguous baseline-condition mean at the same supplied braid angle. Distinct groups are not silently pooled. Missing or ambiguous controls and unknown angle labels produce unavailable estimates with warnings. Baseline self-reference rows show 100% for description only.

The ratio is descriptive, without a ratio confidence interval. It is not a paired-subject effect, an orbital qualification or a causal durability claim. Confirm the same material, dimensions, test rate, strain source, manufacture batch and conditioning protocol before interpreting a retention difference.

## Data contracts

| Mode | CSV columns in examples | Required unit/geometry choices | Fit bounds |
| --- | --- | --- | --- |
| Tensile | `strain_pct,load_N` | `xUnit` = `strain`, `percent`, `microstrain`, or `mm`; `yUnit` = `N`, `kN`, `MPa`, or `GPa`. Force requires positive `area_mm2`; displacement requires positive `gauge_mm`. | Percent engineering strain |
| Thermal | `temperature_C,strain_microstrain` | `strainUnit` = `strain`, `percent`, `microstrain`, or `mm`; displacement requires gauge length. Temperature must be Celsius. | Celsius |
| Creep | `time_s,strain_microstrain` | `timeUnit` = `s`, `min`, or `h`; `strainUnit` as above. Positive `stress_MPa` optionally enables compliance. | Hours |

Use `columns.x` and `columns.y` to map different column names. Empty or nonnumeric rows are rejected and counted. Review warnings; lack of an automated warning does not establish good calibration, strain measurement or experimental design.

## Included synthetic fixtures

- 18 tensile curves: three braid-angle labels, two thermal-cycle labels and three independent synthetic specimens per combination.
- 6 monotonic heating curves: three angle labels and two independent synthetic specimens per group.
- 6 creep curves: three angle labels and two independent synthetic specimens per group.

Every fixture is deterministically generated and marked **synthetic**. They demonstrate software behavior only. Their values are neither material-property claims nor reconstructions of published data.

## Interpretation

The tool calculates engineering-property estimates, not certified ASTM/ISO results. It cannot establish strain-source accuracy, machine-compliance correction, calibration validity, dimensions, failure location, specimen independence, normality or a valid causal comparison. It does not estimate fatigue life, extrapolate creep rupture time or infer long-term orbital qualification.

Read [METHODS.md](docs/METHODS.md) before interpreting results. [RESEARCH_BRIEF.md](docs/RESEARCH_BRIEF.md) explains the research connection and a concrete path to laboratory validation.

## Project structure

```text
dist/engine.mjs        shared numerical methods
dist/importer.mjs      bounded generic export inspection and unit suggestions
dist/metrology.mjs     calibration, declared uncertainty and retention
dist/demo.mjs          deterministic synthetic generator
dist/examples/         example CSVs and manifest files
dist/index.html        browser interface
cli.mjs               batch runner and standalone report export
tests/                 analytical and statistical verification
scripts/validate_scipy.py  independent numerical reference checks
docs/                  methods and research brief
```

The software should be checked against the laboratory's reference workflow before use in publications.
