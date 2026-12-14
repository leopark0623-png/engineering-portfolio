# Numerical methods and interpretation

Version 1.1.0. This document describes the intended analysis contract. The saved specimen settings, diagnostics and exact software version are part of the result. Review the engine and validation outputs when changing the method.

## Data acceptance and units

Each input file represents one specimen. CSV headers are mapped explicitly. Nonnumeric and blank measurements are excluded and counted; zero is a valid value. Original input hashes and settings are retained by the batch runner. The program does not silently convert a missing measurement to zero.

The generic instrument importer checks a bounded beginning of the file for a data header, delimiter, optional preamble and units row. It returns suggestions, not a certified device profile. Explicit manifest settings take precedence; required unresolved physical units block CLI analysis. Changing an inferred channel does not carry its previous unit silently to a different column. The detected header, unit suggestions and explicit overrides are recorded. Raw byte hashes are computed before UTF-8 decoding, so they identify the actual supplied bytes rather than a normalized text representation. Reading the original bytes does not establish valid encoding or experimental provenance.

Engineering strain is dimensionless. Percent strain is divided by 100; microstrain is divided by 1,000,000; displacement in millimetres is divided by the initial gauge length in millimetres. Force in kilonewtons is multiplied by 1,000. Engineering stress in MPa is force in N divided by initial cross-sectional area in mm². For hollow tubes, use the measured material cross-section, not the solid circle enclosed by the outside diameter. No specimen geometry is inferred from the braid-angle label.

Grip/crosshead displacement is not equivalent to local extensometer or DIC strain. If displacement is used, machine and grip compliance may bias the modulus. This prototype has no machine-compliance correction or automatic toe correction. Record the strain source and use an independently validated procedure when corrections are required.

## Linear regression

Fits use ordinary least squares with a free intercept and numerically centred x values. At least three usable points and nonzero variation in x are required. The selected interval, number of included points, R² and available slope standard error should be reviewed. A high R² does not prove that the selected region represents the desired physical phenomenon.

Within-specimen regression residuals may be serially correlated. Slope standard errors describe the regression assumptions; they must not be treated as a replacement for between-specimen uncertainty.

## Tensile analysis

The operator chooses an inclusive fit interval in percent engineering strain. Modulus is the fitted engineering-stress/engineering-strain slope, converted from MPa to GPa. A negative or unusable slope is not an acceptable tensile modulus.

Ultimate tensile strength is the largest observed engineering stress, not a model extrapolation. Strain at that point is reported as **strain at UTS**, not elongation at break: a file ending near the peak may not include fracture. A post-peak response alone does not identify a valid failure location.

Energy to the observed UTS is the trapezoidal integral of engineering stress with respect to dimensionless engineering strain, using sample order. Its units MPa are equivalent to MJ/m³. This is not fracture toughness, a material-level critical energy-release rate, or total energy to fracture. Reversing strain or unloading makes the simple monotonic energy interpretation inappropriate; check the resulting diagnostic rather than silently sorting points.

The fit interval is not automatically certified as a standards interval. No ASTM D3039, ISO or tubular-specimen compliance claim is made. Standards may require material-specific procedures, gripping, dimension measurements, strain instrumentation and failure-mode checks absent from a CSV-only analysis.

## Thermal expansion

Temperature is supplied in Celsius and strain as dimensionless strain after conversion. Effective axial coefficient of thermal expansion is the fitted slope dε/dT multiplied by 1,000,000, reported in ppm/K. A temperature difference of 1°C equals 1 K, so Celsius is suitable for this slope.

This estimates an effective coefficient over the chosen temperature interval and branch. It does not separately identify constituent CTE, irreversible shrinkage, moisture effects, cure effects or thermal drift. A single fit over mixed heating and cooling branches can obscure hysteresis. Analyze individual equilibrated branches; inspect temperature direction and dwell behavior. Temperature sensor lag and spatial thermal gradients are outside the model.

An apparently near-zero slope does not establish orbital durability, thermally induced interface stress, cycle life or retained mechanical strength. Those require separate experiments.

## Affine sensor calibration

A separate calibration table contains paired raw readings and known reference physical values. Ordinary least squares fits reference = gain × raw + offset. The supplied raw and reference column names, valid-pair count, rejected rows, raw range, residual standard deviation, R² and slope standard error make the fit reviewable. The CLI calibration input is a clean comma-separated table, not a direct driver for an instrument.

The OLS calculation treats the raw predictor as exact and models independent constant-variance residuals in the reference-value direction; it does not implement errors-in-variables regression. Actual raw-channel error and reference-standard uncertainty are not established by this fit. Correlation, hysteresis, drift, nonlinearity, temperature dependence and extrapolation outside the calibrated range require separate evaluation. A high R² does not establish traceability or metrological adequacy. Calibration coefficients are not automatically applied to experimental data by the CLI; the operator must review the units and produce a validated physical channel.

## First-order modulus uncertainty

An optional declared budget contains relative standard uncertainties (one-sigma percentages) for load/stress signal, cross-sectional area, gauge length and strain. Included independent contributions combine in quadrature with the regression-slope contribution where available. The result provides combined standard uncertainty and expanded uncertainty at coverage factor k = 2. Gauge-length uncertainty is relevant only for displacement converted through a gauge length; stress already supplied in MPa/GPa does not need an additional force-to-area conversion.

This is a limited, first-order, uncorrelated measurement model. Manufacturer limits must be converted to standard uncertainties before entry; a ± accuracy bound is not automatically one sigma. Covariance, calibration coefficient uncertainty, common systematic error and a full effective degrees-of-freedom coverage calculation are not implemented. The k = 2 interval is not a guaranteed exact 95% interval. It concerns the modulus estimate for one specimen and must remain separate from a confidence interval for the mean of independent specimens.

## Creep

Time is converted to hours and measurements are retained in acquisition order. Initial and final strain refer to valid first and last observations. Creep increment is the observed difference. A linear fit over a user-selected later-time interval estimates strain rate in percent per hour.

The field name `secondaryRate_pct_h` is a convenience for the chosen late-time fit: the software cannot establish that genuine steady-state secondary creep has been reached. Primary creep, drift, temperature variation, load ramp and ongoing relaxation can contaminate that estimate. The demo intentionally includes primary creep, so changing the late-time interval changes the rate.

If a positive constant applied engineering stress is provided, final observed strain/stress gives apparent creep compliance in 1/MPa. No loading-history convolution or viscoelastic parameter identification is performed. The operator must establish a constant sustained load and a defensible time origin.

The tool does **not** extrapolate creep rupture time, infer an endurance limit, estimate fatigue life or identify tertiary creep from these fits.

## Independent specimen groups

Each accepted specimen contributes at most one selected property value to its group. Time samples and repeated camera frames are not independent replicates. Groups with only one specimen have a mean but no estimated sample standard deviation, standard error or Student t confidence interval.

For n ≥ 2, the sample standard deviation uses n − 1 degrees of freedom. The two-sided 95% confidence interval for the group mean uses the Student t critical value with n − 1 degrees of freedom. It describes sampling uncertainty under independent, approximately normal specimen estimates; it is not a population tolerance interval or the prediction interval for the next specimen.

Pairwise comparisons use two-sided Welch t tests and Welch–Satterthwaite degrees of freedom, without assuming equal variances. Mean differences follow A minus B. Holm's step-down adjustment is applied across all testable pairs for the currently selected property. Report both unadjusted and adjusted p values. Pairwise confidence intervals are pointwise 95% intervals, not simultaneous familywise intervals. They therefore do not correspond directly to Holm-adjusted p values.

Extremely small sample sizes, dependence between specimens, nonnormal distributions, batch effects, calibration bias and systematic changes in geometry are not repaired by a t test. Multiple angle/conditioning groups may require factorial or hierarchical models rather than an indiscriminate set of pairwise tests. A statistically significant result is not necessarily important for design.

This prototype supplies comparisons for exploration and auditing. The experimental design determines whether any causal or material-performance conclusion is warranted.

## Matched-angle property retention

For positive tensile modulus or UTS, retention is 100 × exposed-condition mean / baseline-condition mean. The numerator and denominator must have known identical braid-angle metadata. An unambiguous baseline group is required; distinct groups are never pooled solely because their angle or exposure is equal. Missing, ambiguous or invalid controls produce an unavailable estimate with diagnostic warnings. A baseline compared with itself is 100% by definition and carries no inferential evidence.

These descriptive ratios have no propagated ratio confidence interval and are not paired specimen comparisons. Between-batch differences, moisture, manufacture, strain measurement, geometry or test-rate changes can confound the conditioning effect. Never pool different angles to establish retained strength. Retention above 100% may reflect sampling variation, further cure or a stiffer but more brittle material; it does not alone establish improved safety, damage tolerance or service life.

## Reproducibility and export

The CLI uses exactly the same engine as the browser. JSON retains per-specimen configurations and analysis diagnostics. CLI reports also record SHA-256 of the exact input CSV text. These hashes identify the supplied bytes; they do not certify laboratory provenance. CSV outputs contain specimen estimates and independent-specimen summaries. CSV text cells are protected against common spreadsheet-formula prefixes; numeric negative values remain numbers.

Synthetic fixtures use a fixed pseudorandom generator and explicit seed. No generated values should be cited as experimental results. When preparing real work, retain the original instrument files, calibration records, operator notes and material geometry alongside this output.
