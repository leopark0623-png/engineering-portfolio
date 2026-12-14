/**
 * BraidLab Research — numerical engine v1.0.0
 * Dependency-free ES module. No network, storage, or file-system access.
 * Engineering quantities only; methods are not a claim of ASTM compliance.
 */
export const ENGINE_VERSION = '1.0.0';

const finite = Number.isFinite;
const unique = (a) => [...new Set(a)];
const cleanZero = (v) => Object.is(v, -0) ? 0 : v;
const safe = (v) => finite(v) ? cleanZero(v) : null;
const meanOf = (a) => a.length ? a.reduce((s, v) => s + (v - a[0]), 0) / a.length + a[0] : null;
const numeric = (v) => {
  if (typeof v === 'number') return finite(v) ? v : null;
  if (typeof v !== 'string' || !v.trim()) return null;
  // Number('0xFF'), commas, units, Infinity and NaN are intentionally rejected.
  const s = v.trim();
  if (!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(s)) return null;
  const n = Number(s);
  return finite(n) ? n : null;
};

/** Detect comma, tab or semicolon from the first nonempty logical header record. */
function detectDelimiter(text) {
  const candidates = [',', '\t', ';'];
  let counts = [0, 0, 0], quoted = false, nonempty = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '"') {
      nonempty = true;
      if (quoted && text[i + 1] === '"') i++;
      else quoted = !quoted;
    } else if (!quoted && (c === '\r' || c === '\n')) {
      if (nonempty) break;
      counts = [0, 0, 0];
    } else {
      if (!quoted) {
        const index = candidates.indexOf(c);
        if (index >= 0) counts[index]++;
      }
      if (c.trim()) nonempty = true;
    }
  }
  // Stable preference comma > tab > semicolon resolves genuinely ambiguous headers.
  const highest = Math.max(...counts);
  return highest ? candidates[counts.indexOf(highest)] : ',';
}

/** Delimited text with quoted fields, escaped quotes, BOM and CRLF support. */
export function parseCSV(text) {
  if (typeof text !== 'string') throw new TypeError('CSV input must be text.');
  text = text.replace(/^\uFEFF/, '');
  const delimiter = detectDelimiter(text);
  const table = [];
  let row = [], field = '', quoted = false, closedQuote = false, started = false;
  const endField = () => { row.push(field); field = ''; closedQuote = false; started = false; };
  const endRow = () => { endField(); if (row.some((cell) => cell.trim() !== '')) table.push(row); row = []; };
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c === '"') {
        if (text[i + 1] === '"') { field += '"'; i++; }
        else { quoted = false; closedQuote = true; }
      } else field += c;
      continue;
    }
    if (closedQuote && c !== delimiter && c !== '\r' && c !== '\n') {
      throw new Error(`Invalid CSV: unexpected character after a closing quote near position ${i + 1}.`);
    }
    if (c === '"') {
      if (started || field) throw new Error(`Invalid CSV: quote in an unquoted field near position ${i + 1}.`);
      quoted = true; started = true;
    } else if (c === delimiter) endField();
    else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++;
      endRow();
    } else { field += c; started = true; }
  }
  if (quoted) throw new Error('Invalid CSV: unclosed quoted field.');
  if (field !== '' || row.length || closedQuote) endRow();
  if (!table.length) throw new Error('CSV is empty.');
  const headers = table.shift().map((h) => h.trim());
  if (headers.some((h) => !h)) throw new Error('CSV headers must not be empty.');
  if (unique(headers).length !== headers.length) throw new Error('CSV headers must be unique.');
  const rows = table.map((cells, i) => {
    if (cells.length !== headers.length) throw new Error(`CSV record ${i + 2} has ${cells.length} fields; expected ${headers.length}.`);
    // Object.fromEntries safely retains headers such as __proto__ as data.
    return Object.fromEntries(headers.map((h, j) => [h, cells[j]]));
  });
  return { headers, rows, delimiter };
}

/** Centered ordinary least-squares with intercept. At least 3 distinct x values. */
export function linearRegression(x, y) {
  if (!Array.isArray(x) || !Array.isArray(y) || x.length !== y.length || x.length < 3) {
    throw new Error('A regression requires at least 3 paired observations.');
  }
  if (!x.every(finite) || !y.every(finite)) throw new Error('Regression data must be finite numbers.');
  if (unique(x).length < 3) throw new Error('A regression requires at least 3 distinct x values.');
  const n = x.length, mx = meanOf(x), my = meanOf(y);
  let sxx = 0, sxy = 0, syy = 0;
  for (let i = 0; i < n; i++) {
    const dx = x[i] - mx, dy = y[i] - my;
    sxx += dx * dx; sxy += dx * dy; syy += dy * dy;
  }
  if (!(sxx > 0) || !finite(sxx) || !finite(sxy)) throw new Error('Regression x range is numerically unusable.');
  const slope = sxy / sxx, intercept = my - slope * mx;
  let sse = 0;
  for (let i = 0; i < n; i++) sse += (y[i] - (my + slope * (x[i] - mx))) ** 2;
  const slopeSE = Math.sqrt(Math.max(0, sse / (n - 2) / sxx));
  const r2 = syy > 0 ? Math.max(0, Math.min(1, 1 - sse / syy)) : null;
  if (![slope, intercept, slopeSE].every(finite)) throw new Error('Regression overflow; rescale the input.');
  return { n, slope: cleanZero(slope), intercept: cleanZero(intercept), r2, slopeSE,
    xMean: mx, yMean: my, xMin: x.reduce((m, v) => Math.min(m, v), Infinity), xMax: x.reduce((m, v) => Math.max(m, v), -Infinity), sse };
}

// Lanczos approximation + continued-fraction incomplete beta for Student t.
function logGamma(z) {
  const p = [676.5203681218851, -1259.1392167224028, 771.32342877765313,
    -176.61502916214059, 12.507343278686905, -0.13857109526572012,
    9.984369578019572e-6, 1.5056327351493116e-7];
  if (z < 0.5) return Math.log(Math.PI) - Math.log(Math.sin(Math.PI * z)) - logGamma(1 - z);
  z--;
  let x = 0.99999999999980993;
  for (let i = 0; i < p.length; i++) x += p[i] / (z + i + 1);
  const t = z + p.length - 0.5;
  return 0.9189385332046727 + (z + 0.5) * Math.log(t) - t + Math.log(x);
}
function betaContinuedFraction(a, b, x) {
  const min = 1e-300, eps = 3e-14;
  const qab = a + b, qap = a + 1, qam = a - 1;
  let c = 1, d = 1 - qab * x / qap;
  if (Math.abs(d) < min) d = min;
  d = 1 / d;
  let h = d;
  for (let m = 1; m <= 300; m++) {
    const m2 = 2 * m;
    let aa = m * (b - m) * x / ((qam + m2) * (a + m2));
    d = 1 + aa * d; if (Math.abs(d) < min) d = min;
    c = 1 + aa / c; if (Math.abs(c) < min) c = min;
    d = 1 / d; h *= d * c;
    aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2));
    d = 1 + aa * d; if (Math.abs(d) < min) d = min;
    c = 1 + aa / c; if (Math.abs(c) < min) c = min;
    d = 1 / d;
    const delta = d * c; h *= delta;
    if (Math.abs(delta - 1) < eps) return h;
  }
  throw new Error('Student t computation did not converge.');
}
function regularizedBeta(x, a, b) {
  if (x <= 0) return 0;
  if (x >= 1) return 1;
  const bt = Math.exp(logGamma(a + b) - logGamma(a) - logGamma(b) + a * Math.log(x) + b * Math.log1p(-x));
  const r = x < (a + 1) / (a + b + 2)
    ? bt * betaContinuedFraction(a, b, x) / a
    : 1 - bt * betaContinuedFraction(b, a, 1 - x) / b;
  return Math.max(0, Math.min(1, r));
}
export function studentTCDF(t, df) {
  if (!(df > 0) || !finite(df)) throw new Error('Student t degrees of freedom must be positive and finite.');
  if (t === Infinity) return 1;
  if (t === -Infinity) return 0;
  if (!finite(t)) throw new Error('Student t value must be finite.');
  if (t === 0) return 0.5;
  const tail = 0.5 * regularizedBeta(df / (df + t * t), df / 2, 0.5);
  return t > 0 ? 1 - tail : tail;
}
export function studentTTwoSidedP(t, df) {
  if (!(df > 0) || !finite(df)) throw new Error('Student t degrees of freedom must be positive and finite.');
  if (Math.abs(t) === Infinity) return 0;
  if (!finite(t)) throw new Error('Student t value must be finite.');
  return regularizedBeta(df / (df + t * t), df / 2, 0.5);
}
export function studentTQuantile(p, df) {
  if (!(p > 0 && p < 1)) throw new Error('Quantile probability must be between 0 and 1.');
  if (!(df > 0) || !finite(df)) throw new Error('Student t degrees of freedom must be positive and finite.');
  if (p === 0.5) return 0;
  if (p < 0.5) return -studentTQuantile(1 - p, df);
  let lo = 0, hi = 1;
  while (studentTCDF(hi, df) < p && hi < 1e16) hi *= 2;
  if (studentTCDF(hi, df) < p) throw new Error('Student t quantile exceeds supported range.');
  for (let i = 0; i < 100; i++) {
    const mid = (lo + hi) / 2;
    if (studentTCDF(mid, df) < p) lo = mid; else hi = mid;
  }
  return (lo + hi) / 2;
}

function positive(v, label) {
  const n = numeric(v);
  if (!(n > 0)) throw new Error(`${label} must be a positive finite number.`);
  return n;
}
function strainConversion(unit, gauge) {
  if (unit === 'strain') return (v) => v;
  if (unit === 'percent') return (v) => v / 100;
  if (unit === 'microstrain') return (v) => v / 1e6;
  if (unit === 'mm') { const g = positive(gauge, 'Gauge length (mm)'); return (v) => v / g; }
  throw new Error(`Unsupported strain unit: ${unit}.`);
}
function forceConversion(unit, area) {
  if (unit === 'MPa') return (v) => v;
  if (unit === 'GPa') return (v) => v * 1000;
  if (unit === 'N' || unit === 'kN') {
    const a = positive(area, 'Cross-sectional area (mm²)');
    return (v) => v * (unit === 'kN' ? 1000 : 1) / a;
  }
  throw new Error(`Unsupported load/stress unit: ${unit}.`);
}
const ranges = (arr) => arr.reduce((a, v) => [Math.min(a[0], v), Math.max(a[1], v)], [Infinity, -Infinity]);

/** Analyze one specimen's ordered instrument readings; fit limits are explicitly supplied. */
export function analyzeSpecimen(rows, config) {
  if (!Array.isArray(rows) || !rows.length) throw new Error('No data rows were supplied.');
  if (!config || typeof config !== 'object') throw new Error('An analysis configuration is required.');
  const mode = config.mode;
  if (!['tensile', 'thermal', 'creep'].includes(mode)) throw new Error('Choose tensile, thermal, or creep analysis.');
  if (!config.columns || typeof config.columns.x !== 'string' || typeof config.columns.y !== 'string') {
    throw new Error('Select the x and y data columns.');
  }
  if (config.columns.x === config.columns.y) throw new Error('Select different x and y columns.');
  for (const col of [config.columns.x, config.columns.y]) {
    if (!rows.some((row) => Object.hasOwn(row, col))) throw new Error(`Column not found: ${col}.`);
  }
  const min = numeric(config.fitMin), max = numeric(config.fitMax);
  if (min === null || max === null || !(min < max)) throw new Error('Specify finite fit limits with minimum less than maximum.');
  const warnings = [];
  const calibration = {};
  for (const key of ['xScale', 'xOffset', 'yScale', 'yOffset']) {
    const defaultValue = key.endsWith('Scale') ? 1 : 0;
    const value = config[key] === undefined || config[key] === null || config[key] === '' ? defaultValue : numeric(config[key]);
    if (value === null || (key.endsWith('Scale') && value === 0)) throw new Error(`${key} must be finite${key.endsWith('Scale') ? ' and nonzero' : ''}.`);
    calibration[key] = value;
  }
  if (calibration.xScale !== 1 || calibration.xOffset !== 0 || calibration.yScale !== 1 || calibration.yOffset !== 0) {
    warnings.push('Affine channel calibration is applied in configured physical units before unit conversion: calibrated = raw × scale + offset. Verify factors, offsets and calibration traceability.');
  }
  let xconvert, yconvert, xLabel, yLabel;
  if (mode === 'tensile') {
    xconvert = strainConversion(config.xUnit || 'percent', config.gauge_mm);
    const rawY = forceConversion(config.yUnit || 'N', config.area_mm2);
    yconvert = rawY; xLabel = 'Engineering strain (%)'; yLabel = 'Engineering stress (MPa)';
    if (config.xUnit === 'mm') warnings.push('Displacement-derived strain may include machine and grip compliance. Modulus requires an extensometer/DIC or compliance correction for material interpretation.');
  } else if (mode === 'thermal') {
    if (config.temperatureUnit && !['C', '°C'].includes(config.temperatureUnit)) throw new Error('Thermal temperature must be in °C.');
    xconvert = (v) => v;
    yconvert = strainConversion(config.strainUnit || 'microstrain', config.gauge_mm);
    xLabel = 'Temperature (°C)'; yLabel = 'Strain (µε)';
    warnings.push('CTE is the fitted effective slope over the selected temperature window. Verify the thermal branch, reference strain, equilibration and instrument drift.');
  } else {
    const tu = config.timeUnit || 's';
    if (!['s', 'min', 'h'].includes(tu)) throw new Error(`Unsupported time unit: ${tu}.`);
    xconvert = (v) => v / (tu === 's' ? 3600 : tu === 'min' ? 60 : 1);
    yconvert = strainConversion(config.strainUnit || 'percent', config.gauge_mm);
    xLabel = 'Elapsed time (h)'; yLabel = 'Engineering strain (%)';
    if (config.stress_MPa !== undefined && config.stress_MPa !== null && config.stress_MPa !== '') positive(config.stress_MPa, 'Applied constant stress (MPa)');
    warnings.push('The fitted creep rate describes only the selected time window. Confirm constant load/stress and a secondary creep regime; no lifetime extrapolation is performed.');
  }
  const points = [];
  let rejected = 0;
  for (let i = 0; i < rows.length; i++) {
    const a = numeric(rows[i]?.[config.columns.x]), b = numeric(rows[i]?.[config.columns.y]);
    if (a === null || b === null) { rejected++; continue; }
    const x = xconvert(a * calibration.xScale + calibration.xOffset), y = yconvert(b * calibration.yScale + calibration.yOffset);
    if (!finite(x) || !finite(y)) { rejected++; continue; }
    points.push({ x, y, index: i });
  }
  if (points.length < 3) throw new Error(`Only ${points.length} usable numeric rows remain; at least 3 are required.`);
  if (rejected) warnings.push(`${rejected} row(s) were excluded because a required value was blank, nonnumeric or nonfinite. No interpolation was performed.`);
  const x = points.map((p) => p.x), y = points.map((p) => p.y);
  let reversals = 0, up = 0, down = 0, duplicates = 0;
  for (let i = 1; i < x.length; i++) {
    const d = x[i] - x[i - 1];
    if (d < 0) { reversals++; down++; }
    if (d > 0) up++;
    if (d === 0) duplicates++;
  }
  const [xmin, xmax] = ranges(x);
  if (mode === 'creep' && reversals) throw new Error('Creep time decreases within the file. Split specimens or repair acquisition timestamps; records are never silently sorted.');
  if (mode === 'creep' && xmin < 0) throw new Error('Creep elapsed time must not be negative.');
  if (duplicates && mode === 'creep') warnings.push('Duplicate timestamps are present. Check acquisition records; regression retains these observations.');
  if (mode === 'thermal' && up && down) warnings.push('Heating and cooling branches are mixed. Separate branches before interpreting a single fitted CTE.');
  if (mode === 'tensile' && reversals) warnings.push('Strain reversals are present. Inspect unloading, grip slip or noise. Energy to UTS is unavailable when the path before UTS reverses.');
  if (min < (mode === 'tensile' ? xmin * 100 : xmin) || max > (mode === 'tensile' ? xmax * 100 : xmax)) {
    warnings.push('The requested fit window extends beyond observed data. The fit uses measured points only; no extrapolated points were added.');
  }
  // Tensile fit window is given in percent strain; other windows in °C or hours.
  const fitPoints = points.filter((p) => {
    const value = mode === 'tensile' ? p.x * 100 : p.x;
    return value >= min && value <= max;
  });
  let regression = null;
  try { regression = linearRegression(fitPoints.map((p) => p.x), fitPoints.map((p) => p.y)); }
  catch (err) { warnings.push(`Fit unavailable: ${err.message}`); }
  if (regression && regression.r2 !== null && regression.r2 < 0.95) warnings.push('Fit R² is below 0.95. Inspect curvature, noise, chosen window and specimen behavior before interpreting the slope.');
  if (regression?.r2 === null) warnings.push('The selected fit window has no response variation; R² is undefined.');
  const metrics = {};
  if (mode === 'tensile') {
    const uts = y.reduce((m, v) => Math.max(m, v), -Infinity), peak = y.indexOf(uts);
    if (uts <= 0) warnings.push('The file has no positive tensile stress. Check load sign, units and tare before interpretation.');
    let modulus = regression?.slope ?? null;
    if (modulus !== null && modulus <= 0) { warnings.push('The fitted tensile modulus is not positive and is withheld. Check sign, units and fit window.'); modulus = null; }
    let energy = 0;
    for (let i = 1; i <= peak; i++) {
      if (x[i] < x[i - 1] || points[i].index !== points[i - 1].index + 1) { energy = null; break; }
      energy += (y[i] + y[i - 1]) * (x[i] - x[i - 1]) / 2;
    }
    if (peak === 0) { energy = null; warnings.push('Peak stress occurs at the first usable row; the loading curve before peak is missing.'); }
    else if (energy === null) warnings.push('Energy to UTS is withheld because the pre-peak path reverses or contains excluded-row gaps.');
    if (x[0] > 0 && energy !== null) warnings.push('Energy to UTS integrates the recorded loading segment only; a missing zero-strain origin is not extrapolated.');
    if (peak === y.length - 1) warnings.push('Peak stress occurs at the final row. UTS is the observed maximum; specimen failure may not have been captured.');
    if (fitPoints.some((p) => p.index > points[peak].index)) warnings.push('The modulus fit includes observations after observed UTS. Restrict the fit to the initial loading segment.');
    Object.assign(metrics, { modulus_GPa: modulus === null ? null : safe(modulus / 1000),
      uts_MPa: safe(uts), strainAtUTS_pct: safe(x[peak] * 100), energyToUTS_MJ_m3: safe(energy),
      fitR2: regression?.r2 ?? null, modulusSE_GPa: modulus === null ? null : safe(regression.slopeSE / 1000) });
  } else if (mode === 'thermal') {
    Object.assign(metrics, { cte_ppm_K: regression ? safe(regression.slope * 1e6) : null,
      fitR2: regression?.r2 ?? null, cteSE_ppm_K: regression ? safe(regression.slopeSE * 1e6) : null });
  } else {
    Object.assign(metrics, { duration_h: safe(x.at(-1) - x[0]), initialStrain_pct: safe(y[0] * 100), finalStrain_pct: safe(y.at(-1) * 100),
      creepIncrement_pct: safe((y.at(-1) - y[0]) * 100), secondaryRate_pct_h: regression ? safe(regression.slope * 100) : null,
      fitR2: regression?.r2 ?? null });
    if (regression && regression.slope < 0) warnings.push('The fitted creep rate is negative. Check recovery/unloading, drift and the selected window.');
    const stress = numeric(config.stress_MPa);
    if (stress > 0) metrics.compliance_1_MPa = safe(y.at(-1) / stress);
  }
  const xDisplay = (v) => mode === 'tensile' ? v * 100 : v;
  const yDisplay = (v) => mode === 'thermal' ? v * 1e6 : mode === 'creep' ? v * 100 : v;
  const fit = regression ? {
    x: [regression.xMin, regression.xMax].map(xDisplay),
    y: [regression.xMin, regression.xMax].map((v) => yDisplay(regression.yMean + regression.slope * (v - regression.xMean))),
  } : null;
  return { id: String(config.id || 'Specimen'), mode, group: String(config.group || 'Ungrouped'),
    angle: config.angle ?? null, exposure: config.exposure ?? null, metrics,
    curve: { x: x.map(xDisplay), y: y.map(yDisplay), xLabel, yLabel }, fit,
    warnings: unique(warnings), counts: { input: rows.length, used: points.length, rejected, fit: fitPoints.length },
    config: JSON.parse(JSON.stringify(config)), engineVersion: ENGINE_VERSION };
}

/** Confidence intervals use specimens as independent units, never sensor rows. */
export function summarizeGroups(results, metricKey) {
  if (!Array.isArray(results)) throw new Error('Results must be an array.');
  const buckets = new Map();
  for (const result of results) {
    const value = result.metrics?.[metricKey];
    if (!finite(value)) continue;
    const group = String(result.group || 'Ungrouped');
    if (!buckets.has(group)) buckets.set(group, []);
    buckets.get(group).push(value);
  }
  return [...buckets].map(([group, values]) => {
    const n = values.length, mean = meanOf(values);
    const sd = n > 1 ? Math.sqrt(values.reduce((s, v) => s + (v - mean) ** 2, 0) / (n - 1)) : null;
    const se = sd === null ? null : sd / Math.sqrt(n);
    const margin = se === null ? null : studentTQuantile(0.975, n - 1) * se;
    return { group, n, mean: safe(mean), sd: safe(sd), se: safe(se),
      ciLow: margin === null ? null : safe(mean - margin), ciHigh: margin === null ? null : safe(mean + margin), values,
      ciLevel: 0.95, unitOfReplication: 'specimen' };
  });
}

/** Pairwise Welch t tests with Holm family-wise multiplicity correction. */
export function compareGroups(results, metricKey) {
  const groups = summarizeGroups(results, metricKey).filter((g) => g.n >= 2 && g.sd !== null);
  const tests = [];
  for (let i = 0; i < groups.length; i++) for (let j = i + 1; j < groups.length; j++) {
    const a = groups[i], b = groups[j];
    const va = a.sd ** 2 / a.n, vb = b.sd ** 2 / b.n;
    const se2 = va + vb;
    // Two zero-variance groups do not support a Welch test or an estimated df.
    if (!(se2 > 0) || !finite(se2)) continue;
    const se = Math.sqrt(se2), difference = a.mean - b.mean;
    const df = se2 ** 2 / (va ** 2 / (a.n - 1) + vb ** 2 / (b.n - 1));
    const t = difference / se, p = studentTTwoSidedP(t, df);
    const margin = studentTQuantile(0.975, df) * se;
    tests.push({ a: a.group, b: b.group, nA: a.n, nB: b.n,
      difference: safe(difference), t: safe(t), df: safe(df), p: safe(p), pAdjusted: null,
      ciLow: safe(difference - margin), ciHigh: safe(difference + margin),
      ciLevel: 0.95, ciAdjustment: 'none (pointwise)', pAdjustment: 'Holm', direction: 'a - b' });
  }
  const order = tests.map((test, index) => ({ index, p: test.p })).sort((a, b) => a.p - b.p);
  let previous = 0;
  for (let i = 0; i < order.length; i++) {
    previous = Math.max(previous, Math.min(1, (order.length - i) * order[i].p));
    tests[order[i].index].pAdjusted = previous;
  }
  return tests;
}
