import test from 'node:test';
import assert from 'node:assert/strict';
import { DEFAULT_PROJECT, PRESETS, cloneProject } from '../dist/core/defaults.js';
import { validateProject, analyzeCircuit, runTolerance, analyzeEconomics, recommendDivider, sensitivityAnalysis, csvEncode, exportBomCsv, exportReportText } from '../dist/core/engine.js';

function near(actual, expected, tolerance = 1e-10) {
  assert.ok(Math.abs(actual - expected) <= tolerance * Math.max(1, Math.abs(expected)), `${actual} ≉ ${expected}`);
}
function finiteTree(value, path = 'result') {
  if (typeof value === 'number') assert.ok(Number.isFinite(value), `${path} must be finite`);
  else if (Array.isArray(value)) value.forEach((entry, index) => finiteTree(entry, `${path}[${index}]`));
  else if (value && typeof value === 'object') for (const [key, entry] of Object.entries(value)) finiteTree(entry, `${path}.${key}`);
}
const baseDesign = () => cloneProject().design;
const baseEconomics = () => cloneProject().economics;
const line = changes => ({ id: 'part', name: 'Component', category: 'Electronics', quantity: 1, unitCost: 2, moq: 0, leadDays: 7, note: '', ...changes });
const simpleEconomics = changes => ({ ...baseEconomics(), batchSize: 10, yieldPct: 100, sellingPrice: 20, channelFeePct: 10, shippingPerUnit: 1, assemblyMinutes: 6, testMinutes: 0, laborRate: 20, nre: 20, tooling: 10, contingencyPct: 0, ...changes });

test('all shipped presets validate and cloneProject does not alias defaults', () => {
  for (const preset of PRESETS) assert.deepEqual(validateProject(preset.project), { valid: true, errors: [] });
  const project = cloneProject();
  project.design.rTop = 1;
  project.bom[0].name = 'Changed';
  assert.equal(DEFAULT_PROJECT.design.rTop, 47000);
  assert.equal(DEFAULT_PROJECT.bom[0].name, 'Microcontroller module');
});

test('validation rejects missing, blank, string, nonfinite, and out-of-range numbers', () => {
  for (const value of ['', '12', null, undefined, NaN, Infinity, -Infinity, -1]) {
    const project = cloneProject();
    project.design.rTop = value;
    assert.equal(validateProject(project).valid, false, String(value));
  }
  assert.equal(validateProject(null).valid, false);
  assert.equal(validateProject([]).valid, false);
  const project = cloneProject();
  project.design.vinMax = 5;
  project.design.adcBits = 12.5;
  project.economics.batchSize = 1.1;
  assert.equal(validateProject(project).errors.length, 3);
});

test('validation is read-only and rejects duplicated BOM ids and oversized text', () => {
  const project = cloneProject();
  const before = JSON.stringify(project);
  validateProject(project);
  assert.equal(JSON.stringify(project), before);
  project.bom.push({ ...project.bom[0] });
  project.name = 'x'.repeat(201);
  assert.equal(validateProject(project).valid, false);
  assert.ok(validateProject(project).errors.some(error => error.includes('unique')));
});

test('blank BOM is a valid explicit zero-component-cost scenario with warning', () => {
  const project = cloneProject();
  project.bom = [];
  assert.equal(validateProject(project).valid, true);
  const e = analyzeEconomics(project.economics, project.bom);
  assert.equal(e.bomPerAttempt, 0);
  assert.ok(e.warnings.some(message => message.includes('No BOM')));
});

test('loaded circuit matches an independently derived conductance solution', () => {
  const d = { ...baseDesign(), vinNominal: 4, vinMax: 6, rTop: 1000, rBottom: 1000, sourceResistance: 1000, loadResistance: 1000, capNf: 1000, resistorTolerancePct: 0 };
  const c = analyzeCircuit(d);
  // 2k upper branch; 1k bottom || 1k ADC load => gain = 1/5.
  near(c.gain, 0.2);
  near(c.voutNominal, 0.8);
  near(c.voutMax, 1.2);
  near(c.rThevenin, 400);
  near(c.rSource, 2000 / 3);
  near(c.cutoffHz, 1 / (2 * Math.PI * 400 * 1e-6));
  near(c.powerTopMw, 5.76);
  near(c.powerBottomMw, 1.44);
  near(c.adcLsbInputMv, d.adcVref / 4096 / 0.2 * 1000);
});

test('a low ADC load cannot falsely satisfy a driving-impedance target', () => {
  const d = { ...baseDesign(), rTop: 1e6, rBottom: 1e6, loadResistance: 100, maxSourceImpedance: 10000 };
  const c = analyzeCircuit(d);
  assert.ok(c.rThevenin < 100);
  assert.ok(c.rSource > 10000);
  assert.equal(c.checks.find(check => check.id === 'source-impedance').status, 'warn');
});

test('filter is -3.0103 dB relative to DC at the nominal pole', () => {
  const d = baseDesign();
  d.signalHz = analyzeCircuit(d).cutoffHz;
  const c = analyzeCircuit(d);
  near(c.relativeSignalGain, 1 / Math.sqrt(2));
  near(c.signalAttenuationDb, -10 * Math.log10(2));
  near(c.signalGain, c.gain / Math.sqrt(2));
});

test('step response starts at zero and reaches the five-time-constant analytic result', () => {
  const c = analyzeCircuit(baseDesign());
  assert.equal(c.step[0].timeMs, 0);
  assert.equal(c.step[0].voltage, 0);
  near(c.step.at(-1).voltage, c.voutNominal * (1 - Math.exp(-5)));
  near(c.step.at(-1).timeMs, 5 * c.timeConstantMs);
  assert.ok(c.response.every((point, index, list) => index === 0 || point.frequency > list[index - 1].frequency));
});

test('worst-high and worst-low voltage use opposite resistor corners', () => {
  const d = baseDesign();
  const c = analyzeCircuit(d);
  const t = d.resistorTolerancePct / 100;
  const corner = (rt, rb) => {
    const lower = 1 / (1 / rb + 1 / d.loadResistance);
    return d.vinMax * lower / (d.sourceResistance + rt + lower);
  };
  near(c.voutWorstHigh, corner(d.rTop * (1 - t), d.rBottom * (1 + t)));
  near(c.voutWorstLow, corner(d.rTop * (1 + t), d.rBottom * (1 - t)));
  assert.ok(c.voutWorstLow < c.voutMax && c.voutMax < c.voutWorstHigh);
  assert.ok(c.cutoffWorstLowHz < c.cutoffHz && c.cutoffHz < c.cutoffWorstHighHz);
});

test('output overreference is explicitly failed and invalid circuits throw', () => {
  const d = { ...baseDesign(), rTop: 1000, rBottom: 100000 };
  const c = analyzeCircuit(d);
  assert.ok(c.headroomV < 0);
  assert.equal(c.checks.find(check => check.id === 'adc-limit').status, 'fail');
  assert.throws(() => analyzeCircuit({ ...d, capNf: 0 }), RangeError);
});

test('tolerance samples are deterministic, bounded by exact corners, and conserved in histogram', () => {
  const d = baseDesign();
  const a = runTolerance(d, { samples: 5000, seed: 7 });
  const b = runTolerance(d, { samples: 5000, seed: 7 });
  assert.deepEqual(a, b);
  assert.notDeepEqual(a.values, runTolerance(d, { samples: 5000, seed: 8 }).values);
  const c = analyzeCircuit(d);
  assert.ok(a.min >= c.voutWorstLow && a.max <= c.voutWorstHigh);
  assert.equal(a.histogram.reduce((sum, bin) => sum + bin.count, 0), 5000);
  assert.ok(a.min <= a.p05 && a.p05 <= a.mean && a.mean <= a.p95 && a.p95 <= a.max);
  assert.equal(a.limitVoltage, d.adcVref * (1 - d.headroomPct / 100));
  assert.match(a.assumption, /not manufacturing yield/);
});

test('zero tolerance and a single sample have finite valid histogram bins', () => {
  const d = { ...baseDesign(), resistorTolerancePct: 0 };
  for (const samples of [1, 2000]) {
    const result = runTolerance(d, { samples });
    finiteTree(result);
    near(result.min, analyzeCircuit(d).voutMax);
    assert.equal(result.min, result.max);
    assert.equal(result.histogram.reduce((sum, bin) => sum + bin.count, 0), samples);
  }
});

test('tolerance rate measures headroom compliance, separately from raw ADC reference', () => {
  const d = { ...baseDesign(), resistorTolerancePct: 0, headroomPct: 20 };
  const t = runTolerance(d, { samples: 50 });
  assert.equal(t.withinLimitPct, 0);
  assert.equal(t.withinAdcReferencePct, 100);
  assert.throws(() => runTolerance(d, { samples: 0 }), RangeError);
  assert.throws(() => runTolerance(d, { samples: 50001 }), RangeError);
  assert.throws(() => runTolerance(d, { seed: -1 }), RangeError);
});

test('circuit analysis and tolerance never mutate project inputs', () => {
  const d = baseDesign();
  const before = JSON.stringify(d);
  analyzeCircuit(d); runTolerance(d); recommendDivider(d);
  assert.equal(JSON.stringify(d), before);
});

test('unit economics reconcile costs, contribution, fees, fixed cost, and curve', () => {
  const e = analyzeEconomics(simpleEconomics(), [line()]);
  assert.equal(e.goodUnits, 10);
  near(e.bomPerAttempt, 2);
  near(e.laborPerAttempt, 2);
  near(e.productionCost, 40);
  near(e.unitCost, 4);
  near(e.contributionPerUnit, 13);
  near(e.contributionMarginPct, 65);
  near(e.batchProfit, 100);
  assert.equal(e.breakEvenUnits, 3);
  near(e.costBreakdown.reduce((sum, item) => sum + item.value, 0), e.unitCost);
  near(e.profitCurve.find(point => point.units === 10).profit, e.batchProfit);
});

test('yield loss charges production cost for all attempts and uses floor saleable count', () => {
  const e = analyzeEconomics(simpleEconomics({ batchSize: 11, yieldPct: 85 }), [line()]);
  assert.equal(e.goodUnits, 9);
  near(e.productionCost, 44);
  near(e.unitCost, 44 / 9);
  near(e.revenue, 180);
  near(e.batchProfit, 79);
});

test('MOQ is a minimum, not an order multiple; inventory is excluded from consumed cost', () => {
  const e = analyzeEconomics(simpleEconomics({ batchSize: 120 }), [line({ moq: 100 })]);
  assert.equal(e.purchasePlan[0].required, 120);
  assert.equal(e.purchasePlan[0].purchased, 120);
  assert.equal(e.purchasePlan[0].excess, 0);
  const small = analyzeEconomics(simpleEconomics({ batchSize: 10 }), [line({ moq: 100 })]);
  assert.equal(small.purchasePlan[0].purchased, 100);
  near(small.procurementCash, 200);
  near(small.excessInventoryValue, 180);
  near(small.productionCost, 40);
  near(small.upfrontCash, 250);
});

test('fractional consumption separates rounded purchasing from unconsumed inventory', () => {
  const e = analyzeEconomics(simpleEconomics({ batchSize: 3 }), [line({ quantity: 0.5, unitCost: 4 })]);
  assert.equal(e.purchasePlan[0].required, 2);
  assert.equal(e.purchasePlan[0].purchased, 2);
  assert.equal(e.purchasePlan[0].excess, 0);
  assert.equal(e.purchasePlan[0].roundingReserve, 0.5);
  near(e.procurementCash, 8);
  near(e.excessInventoryValue, 2);
  near(e.roundingReserveValue, 2);
  near(e.bomPerAttempt, 2);
  near(e.procurementCash - e.bomPerAttempt * 3, e.excessInventoryValue);
});

test('floating-point noise at a whole-unit boundary does not purchase an extra part', () => {
  for (const [batchSize, quantity, expected] of [[100, 0.07, 7], [300, 0.07, 21], [100, 0.14, 14]]) {
    const e = analyzeEconomics(simpleEconomics({ batchSize }), [line({ quantity, unitCost: 1 })]);
    assert.equal(e.purchasePlan[0].required, expected);
    assert.equal(e.purchasePlan[0].purchased, expected);
    assert.equal(e.excessInventoryValue, 0);
  }
  // A real fractional requirement, well beyond arithmetic rounding error, still rounds up.
  const fractional = analyzeEconomics(simpleEconomics({ batchSize: 100 }), [line({ quantity: 0.070000001 })]);
  assert.equal(fractional.purchasePlan[0].required, 8);
});

test('whole saleable counts and break-even normalize floating-point boundary noise', () => {
  for (const [yieldPct, expected] of [[18.4, 69], [32.8, 123]]) {
    assert.equal(analyzeEconomics(simpleEconomics({ batchSize: 375, yieldPct }), [line()]).goodUnits, expected);
  }
  const tiny = analyzeEconomics(simpleEconomics({ sellingPrice: 0.02, channelFeePct: 0, shippingPerUnit: 0, assemblyMinutes: 0, testMinutes: 0, nre: 0.28, tooling: 0 }), []);
  assert.equal(tiny.breakEvenUnits, 14);
});

test('contingency applies to consumed materials and labor, not fees or fixed costs', () => {
  const e = analyzeEconomics(simpleEconomics({ contingencyPct: 10 }), [line()]);
  near(e.contingencyPerAttempt, 0.4);
  near(e.productionCost, 44);
  near(e.fixedCost, 30);
  near(e.channelFees, 20);
  near(e.upfrontCash, 74);
});

test('zero good units return null per-unit metrics and preserve real scenario outlay', () => {
  const e = analyzeEconomics(simpleEconomics({ batchSize: 1, yieldPct: 50 }), [line()]);
  assert.equal(e.goodUnits, 0);
  assert.equal(e.unitCost, null);
  assert.equal(e.contributionPerUnit, null);
  assert.equal(e.contributionMarginPct, null);
  assert.equal(e.breakEvenUnits, null);
  assert.deepEqual(e.costBreakdown, []);
  assert.deepEqual(e.profitCurve, []);
  near(e.batchProfit, -34);
  assert.ok(e.salesStress.every(row => row.soldUnits === 0 && row.batchResult === -34));
  finiteTree(e);
});

test('one good unit is defined and absorbs failed-assembly costs', () => {
  const e = analyzeEconomics(simpleEconomics({ batchSize: 3, yieldPct: 50 }), [line()]);
  assert.equal(e.goodUnits, 1);
  near(e.unitCost, 12);
  near(e.contributionPerUnit, 5);
  assert.equal(e.breakEvenUnits, 6);
  finiteTree(e);
});

test('zero or negative contribution has no positive fixed-cost break-even', () => {
  for (const price of [0, 4, 5]) {
    const e = analyzeEconomics(simpleEconomics({ sellingPrice: price, channelFeePct: 0 }), [line()]);
    assert.equal(e.breakEvenUnits, null);
    assert.ok(e.contributionPerUnit <= 0);
    finiteTree(e);
  }
  const positive = analyzeEconomics(simpleEconomics({ nre: 0, tooling: 0 }), [line()]);
  assert.equal(positive.breakEvenUnits, 0);
});

test('sell-through stress charges full production and fixed cost but only sold-unit fees', () => {
  const e = analyzeEconomics(simpleEconomics(), [line()]);
  assert.deepEqual(e.salesStress.map(row => row.soldUnits), [2, 5, 7, 10]);
  const half = e.salesStress[1];
  assert.equal(half.unsoldGoodUnits, 5);
  near(half.revenue, 100);
  near(half.channelFees, 10);
  near(half.shipping, 5);
  near(half.batchResult, 15);
  near(e.salesStress.at(-1).batchResult, e.batchProfit);
  assert.match(e.salesStressMethod, /not accounting net profit/);
});

test('economics input validation rejects negative costs, out-of-range yield, malformed BOM', () => {
  assert.throws(() => analyzeEconomics(simpleEconomics({ yieldPct: 101 }), [line()]), RangeError);
  assert.throws(() => analyzeEconomics(simpleEconomics(), [line({ unitCost: -1 })]), RangeError);
  assert.throws(() => analyzeEconomics(simpleEconomics(), [line({ moq: 1.5 })]), RangeError);
  assert.throws(() => analyzeEconomics(simpleEconomics(), null), RangeError);
});

test('aggregate scenario bounds reject magnitudes that would lose meaningful monetary precision', () => {
  const project = cloneProject();
  project.economics.batchSize = 1000000;
  project.bom = [line({ quantity: 1000000, unitCost: 1e9 })];
  assert.equal(validateProject(project).valid, false);
  assert.throws(() => analyzeEconomics(project.economics, project.bom), /trillion/);
});

test('sensitivity compares deterministic assumptions, clamps yield, and leaves inputs intact', () => {
  const e = simpleEconomics({ yieldPct: 99 });
  const bom = [line()];
  const before = JSON.stringify({ e, bom });
  const rows = sensitivityAnalysis(e, bom);
  assert.equal(rows.length, 4);
  assert.ok(rows[0].highProfit > rows[0].lowProfit);
  assert.ok(rows[1].highProfit < rows[1].lowProfit);
  assert.equal(rows[2].highLabel, '100%');
  assert.equal(JSON.stringify({ e, bom }), before);
});

test('recommended E24 candidates satisfy resistor-corner margin and unloaded drive constraint', () => {
  const d = baseDesign();
  const values = recommendDivider(d);
  assert.ok(values.length > 0 && values.length <= 5);
  assert.deepEqual(values, recommendDivider(d));
  for (const item of values) {
    const c = analyzeCircuit({ ...d, rTop: item.rTop, rBottom: item.rBottom });
    assert.ok(c.voutWorstHigh <= d.adcVref * (1 - d.headroomPct / 100) + 1e-12);
    assert.ok(c.rSourceWorstHigh <= d.maxSourceImpedance + 1e-9);
    near(c.gain, item.gain);
  }
});

test('unachievable divider constraints return an empty list rather than relaxing requirements', () => {
  const d = { ...baseDesign(), sourceResistance: 1e9, maxSourceImpedance: 1 };
  assert.deepEqual(recommendDivider(d), []);
});

test('CSV quoting handles commas, quotes, newlines, and spreadsheet formula injection', () => {
  assert.equal(csvEncode([['name', 'value'], ['a,b', 'x"y'], ['line\nnext', '=1+1'], [12, -3], ['  @SUM(A1)', '+cmd'], ['\t=2', null]]), 'name,value\r\n"a,b","x""y"\r\n"line\nnext",\'=1+1\r\n12,-3\r\n\'  @SUM(A1),\'+cmd\r\n\'\t=2,');
  assert.throws(() => csvEncode(['bad']), TypeError);
});

test('exports include assumptions and neutralize an injected BOM label', () => {
  const p = cloneProject();
  p.bom[0].name = '=HYPERLINK("https://example.invalid")';
  const csv = exportBomCsv(p);
  assert.ok(csv.includes("'=HYPERLINK"));
  assert.match(exportReportText(p), /Not measured hardware results/);
  assert.match(exportReportText(p), /saleable units: 475/);
});

test('extreme but valid bounded inputs produce finite or explicitly null outputs', () => {
  const d = { ...baseDesign(), vinNominal: 0, vinMax: 1000, rTop: 1e9, rBottom: 1, sourceResistance: 1e9, loadResistance: 1, capNf: 1e9, signalHz: 1e9, resistorTolerancePct: 50, capTolerancePct: 90 };
  finiteTree(analyzeCircuit(d));
  finiteTree(runTolerance(d, { samples: 2, seed: 4294967295 }));
  const e = { ...baseEconomics(), batchSize: 1000000, sellingPrice: 1000000, nre: 1e8, tooling: 1e8, yieldPct: 0 };
  finiteTree(analyzeEconomics(e, [line({ quantity: 100, unitCost: 100, moq: 1e9 })]));
});
