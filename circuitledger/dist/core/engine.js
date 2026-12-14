/**
 * CircuitLedger's deterministic browser model. All monetary inputs are CAD assumptions.
 * Topology: ideal Vin -> sourceResistance -> rTop -> output, with rBottom,
 * loadResistance, and capNf independently shunting output to ground.
 * No dynamic ADC acquisition, parasitics, hardware ratings, or demand model is implied.
 */
const DESIGN_RULES = {
  vinNominal: [0, 1000], vinMax: [0.001, 1000], adcVref: [0.05, 100],
  adcBits: [1, 24, true], rTop: [1, 1e9], rBottom: [1, 1e9],
  resistorTolerancePct: [0, 50], capNf: [0.001, 1e9],
  capTolerancePct: [0, 90], sourceResistance: [0, 1e9],
  loadResistance: [1, 1e12], signalHz: [0.001, 1e9],
  maxSourceImpedance: [1, 1e9], headroomPct: [0, 99]
};
const ECONOMIC_RULES = {
  batchSize: [1, 1e6, true], sellingPrice: [0, 1e6], yieldPct: [0, 100],
  channelFeePct: [0, 100], shippingPerUnit: [0, 1e6],
  assemblyMinutes: [0, 100000], testMinutes: [0, 100000], laborRate: [0, 100000],
  nre: [0, 1e12], tooling: [0, 1e12], contingencyPct: [0, 100]
};
const BOM_RULES = {
  quantity: [0.000001, 1e6], unitCost: [0, 1e9], moq: [0, 1e9, true],
  leadDays: [0, 3650, true]
};
// A practical scenario ceiling keeps floating-point resolution well below one cent.
const MAX_SCENARIO_CAD = 1e12;
const isRecord = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const parallel = (a, b) => 1 / (1 / a + 1 / b);
const mean = values => values.reduce((a, b) => a + b, 0) / values.length;
// Decimal inputs such as 100 * 0.07 can land one ulp above an integer.
// Normalize only within four floating-point epsilons before count boundaries.
const normalizeIntegerBoundary = value => {
  const nearest = Math.round(value);
  return Math.abs(value - nearest) <= 4 * Number.EPSILON * Math.max(1, Math.abs(value)) ? nearest : value;
};

function checkFields(object, rules, prefix, errors) {
  if (!isRecord(object)) { errors.push(`${prefix} must be an object.`); return; }
  for (const [key, [low, high, integer]] of Object.entries(rules)) {
    const value = object[key];
    if (typeof value !== 'number' || !Number.isFinite(value)) {
      errors.push(`${prefix}.${key} must be a finite number; blank values are not zero.`);
    } else if (value < low || value > high || (integer && !Number.isInteger(value))) {
      errors.push(`${prefix}.${key} must be ${integer ? 'an integer ' : ''}between ${low} and ${high}.`);
    }
  }
}

function designErrors(design) {
  const errors = [];
  checkFields(design, DESIGN_RULES, 'design', errors);
  if (isRecord(design) && typeof design.vinMax === 'number' && typeof design.vinNominal === 'number' && design.vinMax < design.vinNominal) {
    errors.push('design.vinMax must be greater than or equal to design.vinNominal.');
  }
  return errors;
}

function economicErrors(economics, bom) {
  const errors = [];
  checkFields(economics, ECONOMIC_RULES, 'economics', errors);
  if (!Array.isArray(bom)) { errors.push('bom must be an array.'); return errors; }
  if (bom.length > 200) errors.push('bom must contain no more than 200 lines.');
  const ids = new Set();
  for (const [index, line] of bom.slice(0, 201).entries()) {
    checkFields(line, BOM_RULES, `bom[${index}]`, errors);
    if (!isRecord(line)) continue;
    for (const field of ['id', 'name']) {
      if (typeof line[field] !== 'string' || !line[field].trim() || line[field].length > (field === 'id' ? 100 : 200)) errors.push(`bom[${index}].${field} must be a nonempty string of at most ${field === 'id' ? 100 : 200} characters.`);
    }
    for (const [field, length] of [['category', 100], ['note', 2000]]) {
      if (line[field] !== undefined && (typeof line[field] !== 'string' || line[field].length > length)) errors.push(`bom[${index}].${field} must be a string of at most ${length} characters.`);
    }
    if (typeof line.id === 'string' && ids.has(line.id)) errors.push(`bom[${index}].id must be unique.`);
    ids.add(line.id);
  }
  if (errors.length === 0) {
    const materialPerAttempt = bom.reduce((sum, part) => sum + part.quantity * part.unitCost, 0);
    const laborPerAttempt = (economics.assemblyMinutes + economics.testMinutes) / 60 * economics.laborRate;
    const contingency = (materialPerAttempt + laborPerAttempt) * economics.contingencyPct / 100;
    const productionCost = economics.batchSize * (materialPerAttempt + laborPerAttempt + contingency);
    const procurementCash = bom.reduce((sum, part) => sum + Math.max(Math.ceil(normalizeIntegerBoundary(economics.batchSize * part.quantity)), part.moq) * part.unitCost, 0);
    const good = Math.floor(normalizeIntegerBoundary(economics.batchSize * economics.yieldPct / 100));
    const revenue = good * economics.sellingPrice;
    const fixed = economics.nre + economics.tooling;
    const upfront = procurementCash + economics.batchSize * (laborPerAttempt + contingency) + fixed;
    const variable = productionCost + revenue * economics.channelFeePct / 100 + good * economics.shippingPerUnit;
    if ([productionCost, procurementCash, revenue, fixed, upfront, variable].some(total => total > MAX_SCENARIO_CAD)) {
      errors.push('Economic scenario totals must not exceed CAD 1 trillion; this model limit preserves numeric precision.');
    }
  }
  return errors;
}

function assertErrors(errors) {
  if (errors.length) throw new RangeError(errors.join(' '));
}

export function validateProject(project) {
  const errors = [];
  if (!isRecord(project)) return { valid: false, errors: ['Project must be an object.'] };
  if (project.schemaVersion !== 1) errors.push('schemaVersion must be 1.');
  if (typeof project.name !== 'string' || !project.name.trim() || project.name.length > 200) errors.push('Project name must be a nonempty string of at most 200 characters.');
  if (project.currency !== 'CAD') errors.push('currency must be CAD; no exchange-rate conversion is provided.');
  errors.push(...designErrors(project.design), ...economicErrors(project.economics, project.bom));
  return { valid: errors.length === 0, errors };
}

function circuitAt(design, top = design.rTop, bottom = design.rBottom) {
  const series = design.sourceResistance + top;
  const shunt = parallel(bottom, design.loadResistance);
  const gain = shunt / (series + shunt);
  return {
    gain, shunt, series,
    rThevenin: parallel(series, shunt),
    rSource: parallel(series, bottom),
    current: design.vinMax / (series + shunt)
  };
}

function circuitBasics(design) {
  const nominal = circuitAt(design);
  const tolerance = design.resistorTolerancePct / 100;
  const high = circuitAt(design, design.rTop * (1 - tolerance), design.rBottom * (1 + tolerance));
  const low = circuitAt(design, design.rTop * (1 + tolerance), design.rBottom * (1 - tolerance));
  const rHigh = circuitAt(design, design.rTop * (1 + tolerance), design.rBottom * (1 + tolerance));
  const rLow = circuitAt(design, design.rTop * (1 - tolerance), design.rBottom * (1 - tolerance));
  const capacitance = design.capNf * 1e-9;
  const tau = nominal.rThevenin * capacitance;
  const cutoffHz = 1 / (2 * Math.PI * tau);
  const voutWorstHigh = design.vinMax * high.gain;
  return {
    ...nominal, tau, cutoffHz,
    voutWorstHigh, voutWorstLow: design.vinMax * low.gain,
    headroomV: design.adcVref - voutWorstHigh,
    headroomPct: (1 - voutWorstHigh / design.adcVref) * 100,
    rSourceWorstHigh: rHigh.rSource,
    cutoffWorstLowHz: 1 / (2 * Math.PI * rHigh.rThevenin * capacitance * (1 + design.capTolerancePct / 100)),
    cutoffWorstHighHz: 1 / (2 * Math.PI * rLow.rThevenin * capacitance * (1 - design.capTolerancePct / 100))
  };
}

export function analyzeCircuit(design) {
  assertErrors(designErrors(design));
  const b = circuitBasics(design);
  const voutNominal = design.vinNominal * b.gain;
  const voutMax = design.vinMax * b.gain;
  const relativeSignalGain = 1 / Math.sqrt(1 + (design.signalHz / b.cutoffHz) ** 2);
  const signalGain = b.gain * relativeSignalGain;
  const signalAttenuationDb = 20 * Math.log10(relativeSignalGain);
  const powerTopMw = b.current ** 2 * design.rTop * 1000;
  const powerBottomMw = voutMax ** 2 / design.rBottom * 1000;
  const checks = [
    { id: 'adc-limit', label: 'ADC reference limit', status: b.voutWorstHigh <= design.adcVref ? 'pass' : 'fail', detail: `Worst-case DC output ${b.voutWorstHigh.toFixed(4)} V; reference ${design.adcVref.toFixed(4)} V. This is a model limit, not an absolute-maximum hardware rating.` },
    { id: 'headroom', label: 'Requested output headroom', status: b.headroomPct + 1e-10 >= design.headroomPct ? 'pass' : (b.headroomV < 0 ? 'fail' : 'warn'), detail: `${b.headroomPct.toFixed(2)}% worst-case margin versus ${design.headroomPct}% requested.` },
    { id: 'source-impedance', label: 'ADC drive impedance target', status: b.rSourceWorstHigh <= design.maxSourceImpedance ? 'pass' : 'warn', detail: `${b.rSourceWorstHigh.toFixed(1)} ohm worst-case source resistance, excluding ADC load; target ${design.maxSourceImpedance} ohm. Check the ADC datasheet for acquisition requirements.` },
    { id: 'bandwidth', label: 'Signal versus nominal filter cutoff', status: design.signalHz <= b.cutoffHz ? 'pass' : 'warn', detail: `${design.signalHz} Hz signal; ${b.cutoffHz.toFixed(2)} Hz nominal cutoff; ${signalAttenuationDb.toFixed(2)} dB filter attenuation relative to DC. This is not an accuracy specification.` }
  ];
  const warnings = [
    'Ideal passive model only: ADC acquisition, input clamps, parasitics, noise, temperature drift, and component voltage/power ratings are not verified.',
    'The ADC drive-impedance target is a user assumption, not a universal ADC requirement.'
  ];
  if (b.voutWorstHigh > design.adcVref) warnings.push('Worst-case output exceeds the selected ADC reference. Revise the divider before considering a hardware implementation.');
  const unloadedGain = design.rBottom / (design.sourceResistance + design.rTop + design.rBottom);
  const loadingErrorPct = (1 - b.gain / unloadedGain) * 100;
  if (loadingErrorPct > 1) warnings.push(`Static loading reduces DC gain by ${loadingErrorPct.toFixed(2)}% relative to the same divider without the ADC load.`);
  const logStart = Math.log10(Math.min(b.cutoffHz, design.signalHz) / 100);
  const logEnd = Math.log10(Math.max(b.cutoffHz, design.signalHz) * 100);
  const response = Array.from({ length: 81 }, (_, i) => {
    const frequency = 10 ** (logStart + (logEnd - logStart) * i / 80);
    return { frequency, gainDb: 20 * Math.log10(b.gain / Math.sqrt(1 + (frequency / b.cutoffHz) ** 2)) };
  });
  const step = Array.from({ length: 61 }, (_, i) => ({
    timeMs: 5 * b.tau * 1000 * i / 60,
    voltage: voutNominal * -Math.expm1(-5 * i / 60)
  }));
  return {
    gain: b.gain, voutNominal, voutMax, voutWorstLow: b.voutWorstLow, voutWorstHigh: b.voutWorstHigh,
    headroomV: b.headroomV, headroomPct: b.headroomPct,
    rThevenin: b.rThevenin, rSource: b.rSource, rSourceWorstHigh: b.rSourceWorstHigh,
    cutoffHz: b.cutoffHz, cutoffWorstLowHz: b.cutoffWorstLowHz, cutoffWorstHighHz: b.cutoffWorstHighHz,
    timeConstantMs: b.tau * 1000, signalGain, relativeSignalGain, signalAttenuationDb,
    adcLsbInputMv: design.adcVref / (2 ** design.adcBits) / b.gain * 1000,
    powerTopMw, powerBottomMw, quiescentCurrentUa: b.current * 1e6,
    loadCurrentUa: voutMax / design.loadResistance * 1e6, loadingErrorPct,
    checks, response, step, warnings
  };
}

function seededRandom(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6D2B79F5) >>> 0;
    let x = state;
    x = Math.imul(x ^ (x >>> 15), x | 1);
    x ^= x + Math.imul(x ^ (x >>> 7), x | 61);
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

function quantile(sorted, p) {
  const offset = (sorted.length - 1) * p;
  const lower = Math.floor(offset);
  return sorted[lower] + (sorted[Math.ceil(offset)] - sorted[lower]) * (offset - lower);
}

export function runTolerance(design, { samples = 2000, seed = 42 } = {}) {
  assertErrors(designErrors(design));
  if (!Number.isInteger(samples) || samples < 1 || samples > 50000) throw new RangeError('samples must be an integer from 1 to 50000.');
  if (!Number.isInteger(seed) || seed < 0 || seed > 4294967295) throw new RangeError('seed must be a uint32 integer.');
  const random = seededRandom(seed);
  const tolerance = design.resistorTolerancePct / 100;
  const values = Array.from({ length: samples }, () => {
    const top = design.rTop * (1 + tolerance * (2 * random() - 1));
    const bottom = design.rBottom * (1 + tolerance * (2 * random() - 1));
    return design.vinMax * circuitAt(design, top, bottom).gain;
  });
  const sorted = [...values].sort((a, b) => a - b);
  const min = sorted[0];
  const max = sorted.at(-1);
  const padding = min === max ? Math.max(Math.abs(min) * 0.001, 0.000001) : 0;
  const lowEdge = min - padding;
  const highEdge = max + padding;
  const binCount = Math.min(24, Math.max(1, Math.ceil(Math.sqrt(samples))));
  const width = (highEdge - lowEdge) / binCount;
  const histogram = Array.from({ length: binCount }, (_, i) => ({ low: lowEdge + width * i, high: lowEdge + width * (i + 1), count: 0 }));
  for (const value of values) histogram[Math.min(binCount - 1, Math.max(0, Math.floor((value - lowEdge) / width)))].count++;
  const limit = design.adcVref * (1 - design.headroomPct / 100);
  return {
    samples, seed, min, max, mean: mean(values), p05: quantile(sorted, 0.05), p95: quantile(sorted, 0.95),
    withinLimitPct: values.filter(value => value <= limit).length / samples * 100,
    withinAdcReferencePct: values.filter(value => value <= design.adcVref).length / samples * 100,
    limitVoltage: limit, histogram, values,
    assumption: 'Independent uniform top/bottom resistor tolerances; fixed source/load resistance and maximum input voltage. Capacitance does not affect DC. Sampled headroom compliance is not manufacturing yield.'
  };
}

function economicsCore(economics, bom, withCurve = true) {
  const goodUnits = Math.floor(normalizeIntegerBoundary(economics.batchSize * economics.yieldPct / 100));
  const bomPerAttempt = bom.reduce((sum, line) => sum + line.quantity * line.unitCost, 0);
  const laborPerAttempt = (economics.assemblyMinutes + economics.testMinutes) / 60 * economics.laborRate;
  const contingencyPerAttempt = (bomPerAttempt + laborPerAttempt) * economics.contingencyPct / 100;
  const productionPerAttempt = bomPerAttempt + laborPerAttempt + contingencyPerAttempt;
  const productionCost = economics.batchSize * productionPerAttempt;
  const unitCost = goodUnits > 0 ? productionCost / goodUnits : null;
  const revenue = economics.sellingPrice * goodUnits;
  const channelFees = revenue * economics.channelFeePct / 100;
  const shipping = goodUnits * economics.shippingPerUnit;
  const variableCost = productionCost + channelFees + shipping;
  const fixedCost = economics.nre + economics.tooling;
  const batchProfit = revenue - variableCost - fixedCost;
  const contributionPerUnit = unitCost === null ? null : economics.sellingPrice * (1 - economics.channelFeePct / 100) - economics.shippingPerUnit - unitCost;
  const contributionMarginPct = contributionPerUnit !== null && economics.sellingPrice > 0 ? contributionPerUnit / economics.sellingPrice * 100 : null;
  const rawBreakEven = contributionPerUnit !== null && contributionPerUnit > 0 ? Math.ceil(normalizeIntegerBoundary(fixedCost / contributionPerUnit)) : null;
  const breakEvenUnits = rawBreakEven !== null && Number.isSafeInteger(rawBreakEven) ? rawBreakEven : null;
  const purchasePlan = bom.map(line => {
    const consumed = normalizeIntegerBoundary(economics.batchSize * line.quantity);
    const required = Math.ceil(consumed);
    const purchased = Math.max(required, line.moq);
    return {
      id: line.id, name: line.name, required, purchased, excess: purchased - required,
      consumed, inventory: purchased - consumed,
      roundingReserve: required - consumed,
      cost: purchased * line.unitCost, unitCost: line.unitCost, leadDays: line.leadDays
    };
  });
  const procurementCash = purchasePlan.reduce((sum, line) => sum + line.cost, 0);
  const excessInventoryValue = purchasePlan.reduce((sum, line) => sum + line.inventory * line.unitCost, 0);
  const roundingReserveValue = purchasePlan.reduce((sum, line) => sum + line.roundingReserve * line.unitCost, 0);
  const upfrontCash = procurementCash + economics.batchSize * (laborPerAttempt + contingencyPerAttempt) + fixedCost;
  const costBreakdown = goodUnits === 0 ? [] : [
    { label: 'Consumed components', value: bomPerAttempt * economics.batchSize / goodUnits },
    { label: 'Assembly & test labor', value: laborPerAttempt * economics.batchSize / goodUnits },
    { label: 'Production contingency', value: contingencyPerAttempt * economics.batchSize / goodUnits }
  ].filter(item => item.value > 0);
  const warnings = [
    'Scenario assumes every saleable unit is sold at the entered price. This is not a sales forecast.',
    'Break-even and the profit curve hold current production cost per good unit constant; they do not model changing volumes, MOQ cash, or demand.',
    'Upfront cash includes purchases, production labor, production contingency, and fixed costs; shipping and channel fees are excluded until sale.'
  ];
  if (bom.length === 0) warnings.push('No BOM lines: component material costs are excluded. Add the parts needed for this design.');
  if (goodUnits === 0) warnings.push('No saleable units at this batch size and yield. Per-unit cost and break-even are undefined.');
  if (contributionPerUnit !== null && contributionPerUnit <= 0) warnings.push('Contribution per unit is not positive. Increasing sales cannot recover fixed cost under these constant assumptions.');
  if (roundingReserveValue > 0) warnings.push('Inventory value includes fractional-quantity rounding reserves as well as MOQ surplus. MOQ is a minimum order quantity, not a pack multiple.');
  if (rawBreakEven !== null && breakEvenUnits === null) warnings.push('Calculated break-even exceeds the exact integer range; no reliable unit count is reported.');
  const profitCurve = [];
  if (withCurve && contributionPerUnit !== null) {
    const curveMax = Math.max(10, goodUnits * 2, Math.min(2e6, (breakEvenUnits ?? 0) * 1.25));
    const unitSteps = new Set(Array.from({ length: 41 }, (_, i) => Math.round(curveMax * i / 40)));
    unitSteps.add(goodUnits);
    if (breakEvenUnits !== null && breakEvenUnits <= curveMax) unitSteps.add(breakEvenUnits);
    for (const units of [...unitSteps].sort((a, b) => a - b)) profitCurve.push({ units, profit: units * contributionPerUnit - fixedCost });
  }
  const salesStress = [25, 50, 75, 100].map(sellThroughPct => {
    const soldUnits = Math.floor(normalizeIntegerBoundary(goodUnits * sellThroughPct / 100));
    const salesRevenue = soldUnits * economics.sellingPrice;
    const salesChannelFees = salesRevenue * economics.channelFeePct / 100;
    const salesShipping = soldUnits * economics.shippingPerUnit;
    return {
      sellThroughPct, soldUnits, unsoldGoodUnits: goodUnits - soldUnits,
      revenue: salesRevenue, channelFees: salesChannelFees, shipping: salesShipping,
      batchResult: salesRevenue - salesChannelFees - salesShipping - productionCost - fixedCost
    };
  });
  return {
    goodUnits, bomPerAttempt, laborPerAttempt, contingencyPerAttempt, productionPerAttempt,
    productionCost, unitCost, contributionPerUnit, contributionMarginPct, revenue, channelFees,
    shipping, variableCost, fixedCost, batchProfit, breakEvenUnits, procurementCash,
    excessInventoryValue, roundingReserveValue, upfrontCash, purchasePlan, costBreakdown,
    profitCurve, curveMethod: 'Constant current contribution per saleable unit',
    salesStress, salesStressMethod: 'Batch cost-recovery scenario charging full production and fixed cost; not accounting net profit or a demand forecast', warnings
  };
}

export function analyzeEconomics(economics, bom) {
  assertErrors(economicErrors(economics, bom));
  return economicsCore(economics, bom);
}

const E24 = [10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91];
const E24_VALUES = Array.from({ length: 6 }, (_, decade) => E24.map(value => value * 10 ** (decade + 1))).flat();

export function recommendDivider(design) {
  assertErrors(designErrors(design));
  const target = design.adcVref * (1 - design.headroomPct / 100);
  const candidates = [];
  for (const rTop of E24_VALUES) for (const rBottom of E24_VALUES) {
    const candidate = { ...design, rTop, rBottom };
    const b = circuitBasics(candidate);
    if (b.voutWorstHigh > target + 1e-12 || b.rSourceWorstHigh > design.maxSourceImpedance + 1e-9) continue;
    // Prioritize ADC range utilization; modest current penalty avoids needlessly low resistances.
    const quiescentCurrentUa = b.current * 1e6;
    const rangeError = (target - b.voutWorstHigh) / target;
    const score = rangeError * 100 + Math.log10(1 + quiescentCurrentUa) * 0.1;
    candidates.push({ rTop, rBottom, gain: b.gain, voutWorstHigh: b.voutWorstHigh, headroomPct: b.headroomPct, quiescentCurrentUa, cutoffHz: b.cutoffHz, rSourceWorstHigh: b.rSourceWorstHigh, score });
  }
  return candidates.sort((a, b) => a.score - b.score || a.rTop - b.rTop || a.rBottom - b.rBottom).slice(0, 5);
}

export function sensitivityAnalysis(economics, bom) {
  assertErrors(economicErrors(economics, bom));
  const baseProfit = economicsCore(economics, bom, false).batchProfit;
  const profit = (changes, lines = bom) => economicsCore({ ...economics, ...changes }, lines, false).batchProfit;
  const scaleBom = factor => bom.map(line => ({ ...line, unitCost: line.unitCost * factor }));
  const lowerYield = Math.max(0, economics.yieldPct - 5);
  const upperYield = Math.min(100, economics.yieldPct + 5);
  const lowVolume = Math.max(1, Math.round(economics.batchSize * 0.8));
  const highVolume = Math.min(1e6, Math.round(economics.batchSize * 1.2));
  return [
    { factor: 'Selling price', lowLabel: '-10%', highLabel: '+10%', lowProfit: profit({ sellingPrice: economics.sellingPrice * 0.9 }), highProfit: profit({ sellingPrice: economics.sellingPrice * 1.1 }), baseProfit },
    { factor: 'Component costs', lowLabel: '-10%', highLabel: '+10%', lowProfit: profit({}, scaleBom(0.9)), highProfit: profit({}, scaleBom(1.1)), baseProfit },
    { factor: 'Production yield', lowLabel: `${lowerYield}%`, highLabel: `${upperYield}%`, lowProfit: profit({ yieldPct: lowerYield }), highProfit: profit({ yieldPct: upperYield }), baseProfit },
    { factor: 'Attempted batch size', lowLabel: `${lowVolume} attempts`, highLabel: `${highVolume} attempts`, lowProfit: profit({ batchSize: lowVolume }), highProfit: profit({ batchSize: highVolume }), baseProfit }
  ];
}

/** RFC-style quoting plus formula-prefix neutralization for untrusted string cells. */
export function csvEncode(rows) {
  if (!Array.isArray(rows)) throw new TypeError('CSV rows must be an array.');
  return rows.map(row => {
    if (!Array.isArray(row)) throw new TypeError('Each CSV row must be an array.');
    return row.map(value => {
      if (value === null || value === undefined) return '';
      let cell = String(value);
      if (typeof value === 'string' && (/^[\s\uFEFF]*[=+\-@]/u.test(cell) || /^[\t\r\n]/u.test(cell))) cell = "'" + cell;
      return /[",\r\n]/u.test(cell) ? '"' + cell.replaceAll('"', '""') + '"' : cell;
    }).join(',');
  }).join('\r\n');
}

export function exportBomCsv(project) {
  assertErrors(validateProject(project).errors);
  const result = analyzeEconomics(project.economics, project.bom);
  return csvEncode([
    ['CircuitLedger illustrative BOM scenario', project.name, project.currency],
    ['All prices are user assumptions; no supplier quotes. MOQ is a minimum quantity, not a pack multiple.'],
    ['Part', 'Category', 'Qty / attempt', 'Unit cost CAD', 'Required whole units', 'Purchased units', 'Whole-unit surplus', 'Purchase cash CAD', 'Lead days', 'Notes'],
    ...project.bom.map((line, i) => [line.name, line.category || '', line.quantity, line.unitCost, result.purchasePlan[i].required, result.purchasePlan[i].purchased, result.purchasePlan[i].excess, result.purchasePlan[i].cost, line.leadDays, line.note || ''])
  ]);
}

export function exportReportText(project) {
  assertErrors(validateProject(project).errors);
  const c = analyzeCircuit(project.design);
  const e = analyzeEconomics(project.economics, project.bom);
  return [
    `CircuitLedger — ${project.name}`,
    'Illustrative, editable CAD scenario. Not measured hardware results, supplier quotes, or a sales forecast.',
    '', 'CIRCUIT',
    `Nominal output: ${c.voutNominal.toFixed(6)} V`,
    `Worst-high output at maximum input: ${c.voutWorstHigh.toFixed(6)} V`,
    `Worst-high headroom: ${c.headroomPct.toFixed(3)}%`,
    `Nominal cutoff: ${c.cutoffHz.toFixed(4)} Hz`,
    `Loaded RC Thevenin resistance: ${c.rThevenin.toFixed(3)} ohm`,
    `Worst-case ADC source resistance excluding load: ${c.rSourceWorstHigh.toFixed(3)} ohm`,
    '', 'PRODUCTION SCENARIO',
    `Attempted assemblies: ${project.economics.batchSize}; saleable units: ${e.goodUnits}`,
    `Production cost: CAD ${e.productionCost.toFixed(2)}`,
    `Production cost per good unit: ${e.unitCost === null ? 'Undefined (zero good units)' : 'CAD ' + e.unitCost.toFixed(2)}`,
    `Procurement cash: CAD ${e.procurementCash.toFixed(2)}`,
    `Unconsumed inventory value: CAD ${e.excessInventoryValue.toFixed(2)}`,
    `Upfront cash: CAD ${e.upfrontCash.toFixed(2)}`,
    `Scenario batch result: CAD ${e.batchProfit.toFixed(2)}`,
    `Constant-unit-cost break-even: ${e.breakEvenUnits === null ? 'No finite positive-contribution result' : e.breakEvenUnits + ' good units'}`,
    '', 'ASSUMPTIONS & LIMITATIONS', ...c.warnings, ...e.warnings
  ].join('\n');
}
