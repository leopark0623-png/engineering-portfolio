/** BraidLab metrology v1.1.0 — calibration, first-order uncertainty and matched-angle retention.
 * All uncertainty budgets are operator-supplied relative STANDARD uncertainties (one sigma).
 * This module does not infer sensor specifications or claim GUM/ASTM certification.
 */
import { linearRegression, summarizeGroups } from './engine.mjs';

export const METROLOGY_VERSION = '1.1.0';
const finite = Number.isFinite;
function numeric(value) {
  if (typeof value === 'number') return finite(value) ? value : null;
  if (typeof value !== 'string' || !value.trim()) return null;
  const s = value.trim();
  if (!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(s)) return null;
  const n = Number(s);
  return finite(n) ? n : null;
}
const cleanLabel = value => typeof value === 'string' ? value.trim() : '';
// Exposure identifiers can be textual labels or finite acquisition metadata such as 0/10 cycles.
const exposureLabel = value => typeof value === 'string' ? value.trim() : typeof value === 'number' && finite(value) ? String(value) : '';
const normalizedExposure = value => exposureLabel(value).replace(/\s+/g, ' ').toLowerCase();

/** OLS calibration with intercept: reference physical value = raw channel × gain + offset.
 * Missing, blank and malformed pairs are excluded with an explicit warning; at least three
 * valid pairs with distinct raw values must remain. ResidualSD uses n−2 degrees of freedom.
 */
export function fitCalibration(rows, options = {}) {
  if (!Array.isArray(rows) || !rows.length) throw new Error('Calibration requires paired reference readings.');
  const {rawColumn, referenceColumn} = options;
  if (typeof rawColumn !== 'string' || !rawColumn.trim() || typeof referenceColumn !== 'string' || !referenceColumn.trim()) {
    throw new Error('Select both raw and reference calibration columns.');
  }
  if (rawColumn === referenceColumn) throw new Error('Raw and reference calibration columns must be different.');
  for (const key of [rawColumn, referenceColumn]) {
    if (!rows.some(row => row && typeof row === 'object' && Object.hasOwn(row, key))) throw new Error(`Calibration column not found: ${key}.`);
  }
  const x = [], y = [];
  let rejected = 0;
  for (const row of rows) {
    const raw = numeric(row?.[rawColumn]), ref = numeric(row?.[referenceColumn]);
    if (raw === null || ref === null) { rejected++; continue; }
    x.push(raw); y.push(ref);
  }
  if (x.length < 3) throw new Error('Calibration needs at least three valid paired readings.');
  const fit = linearRegression(x, y);
  if (fit.slope === 0) throw new Error('Calibration gain is zero; the reference channel does not support a usable conversion.');
  const residualSD = Math.sqrt(Math.max(0, fit.sse / (fit.n - 2)));
  if (![fit.slope, fit.intercept, fit.slopeSE, residualSD].every(finite)) throw new Error('Calibration overflow; rescale the reference readings.');
  const warnings = [
    'Ordinary least squares treats the raw channel as exact and assumes independent, constant-variance reference residuals. This fit is not a complete calibration uncertainty budget.',
    'Use independent reference readings spanning the intended measurement range. Check traceability, hysteresis, drift and lack of fit before applying the conversion.',
    'Slope standard error and residual SD describe regression scatter; they exclude reference-standard uncertainty and raw-channel measurement error.'
  ];
  if (rejected) warnings.unshift(`${rejected} calibration row(s) were excluded because a required value was missing, blank, malformed or nonfinite. No zero substitution was used.`);
  if (fit.r2 === null || fit.r2 < .99) warnings.push('Calibration R² is below 0.99 or undefined. Inspect residuals and the physical model; R² alone cannot validate calibration.');
  if (fit.slope < 0) warnings.push('Calibration gain is negative. Confirm the physical sensor polarity before applying it.');
  if (fit.n < 5) warnings.push('Fewer than five valid calibration readings remain; regression uncertainty is weakly estimated.');
  return { gain: fit.slope, offset: fit.intercept, r2: fit.r2, slopeSE: fit.slopeSE,
    residualSD, n: fit.n, input: rows.length, rejected,
    rawMin: fit.xMin, rawMax: fit.xMax, referenceUnit: 'operator-defined', warnings };
}

/** Independent first-order RSS propagation for E = (signal / area)/(strain scale),
 * with gauge-length uncertainty additionally included when strain = extension / gauge.
 * signalRel_pct: stress/force CHANNEL GAIN only, never the geometric area uncertainty.
 * strainRel_pct: strain/extension CHANNEL GAIN only, never the gauge uncertainty.
 */
export function propagateTensileUncertainty(result, budget = {}) {
  if (!budget || typeof budget !== 'object' || Array.isArray(budget)) throw new Error('Provide a relative standard uncertainty budget.');
  const keys = ['signalRel_pct', 'areaRel_pct', 'gaugeRel_pct', 'strainRel_pct'];
  const values = {}, unspecified = [];
  for (const key of keys) {
    if (!Object.hasOwn(budget, key) || budget[key] === undefined || budget[key] === null || budget[key] === '') {
      values[key] = 0; unspecified.push(key);
    } else {
      const value = numeric(budget[key]);
      if (value === null || value < 0) throw new Error(`${key} must be a nonnegative finite one-sigma relative uncertainty in percent.`);
      values[key] = value;
    }
  }
  const warnings = [
    'Independent small-uncertainty, first-order propagation is assumed. Unknown covariance, calibration offset, nonlinearity, machine compliance and specimen/model bias are not included.',
    'Channel budgets describe gain uncertainty only: do not include area in the signal budget or gauge length in the strain/extension budget. Review any shared calibration correlations.',
    'Expanded uncertainty uses coverage factor k = 2. It is an approximate 95% interval only under suitable distribution and effective-degrees-of-freedom assumptions; no small-sample coverage guarantee is made.'
  ];
  if (unspecified.length) warnings.push(`Unspecified components were assigned zero, not measured as zero: ${unspecified.join(', ')}. Supply applicable one-sigma budgets before interpretation.`);
  const modulus = result?.metrics?.modulus_GPa;
  const response = { available: false, modulus_GPa: finite(modulus) ? modulus : null,
    standardUncertainty_GPa: null, expandedUncertainty_GPa: null, coverageFactor: 2,
    relativeCombined_pct: null, components: [], warnings };
  if (result?.mode !== 'tensile' || !(finite(modulus) && modulus > 0)) {
    warnings.push('A valid positive tensile modulus is required.');
    return response;
  }
  const se = result?.metrics?.modulusSE_GPa;
  if (!(finite(se) && se >= 0)) {
    warnings.push('OLS modulus standard error is unavailable; regression uncertainty is not silently assumed zero.');
    return response;
  }
  const {xUnit, yUnit} = result.config || {};
  if (!['strain', 'percent', 'microstrain', 'mm'].includes(xUnit) || !['N', 'kN', 'MPa', 'GPa'].includes(yUnit)) {
    warnings.push('Explicit recognized input units are required to select the applicable geometry components.');
    return response;
  }
  const forceInput = yUnit === 'N' || yUnit === 'kN';
  const extensionInput = xUnit === 'mm';
  const fitRelative = se / modulus * 100;
  if (!finite(fitRelative)) {
    warnings.push('Relative regression uncertainty overflowed; the modulus is too small for stable propagation.');
    return response;
  }
  response.components = [
    {key:'fit', name:'OLS slope fit', relative_pct:fitRelative, included:true},
    {key:'signalRel_pct', name:forceInput ? 'Force channel gain' : 'Stress channel gain', relative_pct:values.signalRel_pct, included:true},
    {key:'areaRel_pct', name:'Original material cross-sectional area', relative_pct:values.areaRel_pct, included:forceInput},
    {key:'gaugeRel_pct', name:'Gauge length', relative_pct:values.gaugeRel_pct, included:extensionInput},
    {key:'strainRel_pct', name:extensionInput ? 'Extension channel gain' : 'Strain channel gain', relative_pct:values.strainRel_pct, included:true}
  ];
  const relative = Math.hypot(...response.components.filter(c => c.included).map(c => c.relative_pct));
  const standard = modulus * relative / 100;
  const expanded = 2 * standard;
  if (![relative, standard, expanded].every(finite)) {
    warnings.push('Uncertainty propagation overflowed; check magnitudes and units.');
    return response;
  }
  if (values.areaRel_pct > 0 && !forceInput) warnings.push('Area uncertainty is excluded because the input channel is already stress. Include any embedded area uncertainty in the stress-channel budget only once.');
  if (values.gaugeRel_pct > 0 && !extensionInput) warnings.push('Gauge-length uncertainty is excluded because the input channel is already strain. Include any embedded gauge uncertainty in the strain-channel budget only once.');
  if (relative > 10) warnings.push('Combined relative standard uncertainty exceeds 10%; first-order propagation may be inadequate. Consider covariance-aware or Monte Carlo analysis.');
  return {...response, available:true, standardUncertainty_GPa:standard, expandedUncertainty_GPa:expanded, relativeCombined_pct:relative};
}

/** Descriptive ratio of specimen means, matched by finite braid angle and exact
 * normalized exposure within the same comparison series. Distinct group labels
 * and explicit comparison-series labels are NEVER silently pooled.
 * Returned means are specimen-level, not means of instrument rows.
 */
export function retentionByAngle(results, metricKey, baselineExposure) {
  if (!Array.isArray(results)) throw new Error('Retention analysis requires specimen results.');
  if (!['modulus_GPa', 'uts_MPa'].includes(metricKey)) throw new Error('Retention ratios are supported only for positive tensile modulus or observed UTS.');
  const baseline = normalizedExposure(baselineExposure);
  if (!baseline) throw new Error('Choose an explicit nonempty baseline exposure label.');
  const buckets = new Map();
  for (const result of results) {
    if (result?.mode !== 'tensile') continue;
    const value = result?.metrics?.[metricKey];
    if (!finite(value)) continue;
    const angle = numeric(result.angle);
    const group = cleanLabel(result.group) || 'Ungrouped';
    const exposure = exposureLabel(result.exposure);
    const normExposure = normalizedExposure(exposure);
    const explicitSeries = cleanLabel(result?.config?.comparisonSeries);
    const comparisonSeries = explicitSeries || 'Unspecified series';
    const key = JSON.stringify([comparisonSeries, angle, normExposure, group]);
    if (!buckets.has(key)) buckets.set(key, {comparisonSeries, hasUnspecifiedSeries:false, angle, exposure, normalizedExposure:normExposure, group, results:[]});
    const bucket = buckets.get(key);
    if (!explicitSeries) bucket.hasUnspecifiedSeries = true;
    bucket.results.push(result);
  }
  const grouped = [...buckets.values()].map(b => {
    // Use the established specimen-level summary implementation, with a temporary
    // common label so this already-homogeneous bucket yields exactly one mean.
    const [summary] = summarizeGroups(b.results.map(r=>({...r,group:'matched bucket'})), metricKey);
    return {...b, summary};
  });
  const output = [];
  for (const b of grouped) {
    const warnings = ['Descriptive ratio of independent specimen means only. No ratio confidence interval, hypothesis test, pairing or causal effect is inferred.'];
    const row = {available:false, retention_pct:null, ratioPct:null, deltaPct:null,
      controlMean:null, mean:b.summary.mean, nControl:0, n:b.summary.n,
      comparisonSeries:b.comparisonSeries, angle:b.angle, exposure:b.exposure, group:b.group, baselineExposure:String(baselineExposure).trim(), warnings};
    if (b.hasUnspecifiedSeries) warnings.push('Comparison series is unspecified. Matching braid angle alone does not establish comparable fiber, resin, manufacturing batch or test conditions. Assign an explicit compatible comparison series before interpretation.');
    if (b.angle === null) { warnings.push('Braid angle is missing or nonfinite; no automatic baseline matching was attempted.'); output.push(row); continue; }
    if (!b.normalizedExposure) { warnings.push('Exposure label is missing; no baseline matching was attempted.'); output.push(row); continue; }
    const controls = grouped.filter(c => c.comparisonSeries === b.comparisonSeries && c.angle === b.angle && c.normalizedExposure === baseline);
    if (!controls.length) { warnings.push('No baseline group with the same comparison series, braid angle and selected exposure label was found.'); output.push(row); continue; }
    if (controls.length > 1) { warnings.push('Multiple distinct baseline groups match this comparison series, angle and exposure. Resolve the comparison groups; they were not pooled.'); output.push(row); continue; }
    if (controls[0].hasUnspecifiedSeries && !b.hasUnspecifiedSeries) warnings.push('The control comparison series was unspecified; verify fiber, resin, batch and test-condition comparability.');
    const control = controls[0].summary;
    row.controlMean = control.mean; row.nControl = control.n;
    const scale = Math.max(1, Math.abs(row.mean), Math.abs(control.mean));
    if (!(finite(control.mean) && control.mean > 0) || control.mean <= 1e-12 * scale) {
      warnings.push('The matched baseline mean is nonpositive or too close to zero for a stable retention ratio.'); output.push(row); continue;
    }
    if (!(finite(row.mean) && row.mean > 0)) { warnings.push('The treatment mean must be positive for tensile-property retention.'); output.push(row); continue; }
    const ratio = row.mean / control.mean * 100;
    if (!finite(ratio)) { warnings.push('Retention ratio overflowed; check property magnitudes.'); output.push(row); continue; }
    row.available=true; row.retention_pct=ratio; row.ratioPct=ratio; row.deltaPct=ratio-100;
    if (b.normalizedExposure === baseline) warnings.push('This baseline row references its own mean; 100% is a descriptive identity, not independent evidence.');
    if (row.n < 2 || row.nControl < 2) warnings.push('A treatment or control has fewer than two specimens; variability cannot be estimated for that group.');
    output.push(row);
  }
  return output;
}
