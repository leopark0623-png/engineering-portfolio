import test from 'node:test';
import assert from 'node:assert/strict';
import { parseCSV, analyzeSpecimen, summarizeGroups, compareGroups } from '../dist/engine.mjs';

function near(actual, expected, tolerance = 1e-8) {
  assert.equal(typeof actual, 'number', `Expected finite number near ${expected}, got ${actual}`);
  assert.ok(Number.isFinite(actual), `Non-finite value ${actual}`);
  assert.ok(Math.abs(actual - expected) <= tolerance * Math.max(1, Math.abs(expected)), `${actual} differs from ${expected}`);
}
function rows(xs, ys) { return xs.map((x, i) => ({ x: String(x), y: String(ys[i]) })); }
const base = { id: 'specimen', mode: 'tensile', group: 'Control', columns: { x: 'x', y: 'y' }, xUnit: 'strain', yUnit: 'MPa', area_mm2: 10, gauge_mm: 50, fitMin: 0.05, fitMax: 0.25 };
const xs = [0, .0005, .001, .0015, .002, .0025, .003];
const ys = xs.map(x => 5000 * x);
function analyze(data, config = {}) { return analyzeSpecimen(data, { ...base, ...config }); }
function fitUnavailable(data, config = {}) {
  let result;
  try { result = analyze(data, config); }
  catch (err) { assert.ok(err instanceof Error); return; }
  assert.equal(result.metrics.modulus_GPa, null);
  assert.ok(result.warnings.length > 0, 'Unusable fit must be explained');
}

test('CSV accepts BOM, CRLF, quoted commas, escaped quotes and embedded newlines', () => {
  const r = parseCSV('\uFEFFsample,x,y,note\r\n"S,1",0.1,12,"line 1\nline 2"\r\nS2,0.2,15,"said ""hello"""\r\n');
  assert.deepEqual(r.headers, ['sample', 'x', 'y', 'note']);
  assert.equal(r.rows.length, 2);
  assert.equal(r.rows[0].sample, 'S,1');
  assert.equal(r.rows[0].note, 'line 1\nline 2');
  assert.equal(r.rows[1].note, 'said "hello"');
});

test('CSV rejects ambiguous duplicate headers', () => {
  assert.throws(() => parseCSV('x,x\n1,2'));
});

test('CSV rejects unterminated quoted fields', () => {
  assert.throws(() => parseCSV('x,y\n"1,2'));
});

test('engineering tensile modulus is correct for direct strain and MPa', () => {
  const r = analyze(rows(xs, ys));
  near(r.metrics.modulus_GPa, 5);
  near(r.metrics.uts_MPa, 15);
  near(r.metrics.strainAtUTS_pct, .3);
  near(r.metrics.energyToUTS_MJ_m3, .0225);
  near(r.metrics.fitR2, 1);
  near(r.metrics.modulusSE_GPa, 0);
  assert.equal(r.counts.used, xs.length);
});

test('percent strain and kN produce the same tensile values', () => {
  const r = analyze(rows(xs.map(x => 100 * x), ys.map(y => y * 10 / 1000)), { xUnit: 'percent', yUnit: 'kN' });
  near(r.metrics.modulus_GPa, 5);
  near(r.metrics.uts_MPa, 15);
});

test('microstrain and force in N use original specimen area', () => {
  const r = analyze(rows(xs.map(x => 1e6 * x), ys.map(y => y * 10)), { xUnit: 'microstrain', yUnit: 'N' });
  near(r.metrics.modulus_GPa, 5);
  near(r.metrics.uts_MPa, 15);
});

test('displacement in mm is converted using gauge length', () => {
  const r = analyze(rows(xs.map(x => 50 * x), ys.map(y => y * 10)), { xUnit: 'mm', yUnit: 'N' });
  near(r.metrics.modulus_GPa, 5);
  near(r.metrics.strainAtUTS_pct, .3);
});

test('GPa stresses are converted to MPa before analysis', () => {
  const r = analyze(rows(xs, ys.map(y => y / 1000)), { yUnit: 'GPa' });
  near(r.metrics.modulus_GPa, 5);
  near(r.metrics.uts_MPa, 15);
});

test('load conversion refuses zero or negative area', () => {
  for (const area_mm2 of [0, -2]) assert.throws(() => analyze(rows(xs, ys), { yUnit: 'N', area_mm2 }));
});

test('displacement conversion refuses zero or negative gauge length', () => {
  for (const gauge_mm of [0, -2]) assert.throws(() => analyze(rows(xs, ys), { xUnit: 'mm', gauge_mm }));
});

test('unrecognized units are rejected instead of guessed', () => {
  assert.throws(() => analyze(rows(xs, ys), { xUnit: 'radians' }));
  assert.throws(() => analyze(rows(xs, ys), { yUnit: 'kgf' }));
});

test('blank, NaN, infinity and malformed numeric cells are not interpreted as zero', () => {
  const r = analyze([...rows(xs, ys), { x: '', y: '12' }, { x: ' ', y: '12' }, { x: '.002', y: '' }, { x: 'NaN', y: '12' }, { x: 'Infinity', y: '12' }, { x: '2mm', y: '12' }]);
  assert.equal(r.counts.rejected, 6);
  assert.equal(r.counts.used, xs.length);
  near(r.metrics.modulus_GPa, 5);
  assert.ok(r.warnings.length > 0);
});

test('insufficient regression observations cannot produce a modulus', () => {
  fitUnavailable(rows([0, .001], [0, 5]), { fitMin: 0, fitMax: .2 });
});

test('constant x cannot produce a modulus', () => {
  fitUnavailable(rows([.001, .001, .001], [3, 4, 5]));
});

test('fit window outside observed data cannot produce a modulus', () => {
  fitUnavailable(rows(xs, ys), { fitMin: 5, fitMax: 10 });
});

test('tensile integration does not silently sort reversed loading history', () => {
  const r = analyze(rows([0, .001, .002, .0015, .003], [0, 5, 10, 8, 15]), { fitMin: 0, fitMax: .3 });
  assert.ok(r.warnings.length > 0, 'A reversal in loading history must be flagged');
  assert.equal(r.metrics.energyToUTS_MJ_m3, null, 'Reversed history must not be converted into sorted monotonic energy');
});

test('thermal CTE slope is correct for microstrain and Celsius', () => {
  const temperatures = [-20, 0, 20, 40, 60, 80];
  const strain = temperatures.map(t => 100 + 12 * t);
  const r = analyze(rows(temperatures, strain), { mode: 'thermal', strainUnit: 'microstrain', fitMin: -20, fitMax: 80 });
  near(r.metrics.cte_ppm_K, 12);
  near(r.metrics.fitR2, 1);
  near(r.metrics.cteSE_ppm_K, 0);
});

test('thermal percent strain uses the same CTE scale', () => {
  const ts = [0, 20, 40, 60, 80];
  const r = analyze(rows(ts, ts.map(t => (100 + 12 * t) / 10000)), { mode: 'thermal', strainUnit: 'percent', fitMin: 0, fitMax: 80 });
  near(r.metrics.cte_ppm_K, 12);
});

test('thermal mixed heating/cooling branch is flagged', () => {
  const ts = [0, 20, 40, 20, 0];
  const r = analyze(rows(ts, ts.map(t => 12 * t)), { mode: 'thermal', strainUnit: 'microstrain', fitMin: 0, fitMax: 40 });
  assert.ok(r.warnings.length > 0);
});

test('creep slope has correct time and strain units and compliance', () => {
  const hours = [0, 1, 2, 3, 4, 5];
  const strain = hours.map(t => .001 + t * .0002);
  const r = analyze(rows(hours.map(t => t * 3600), strain.map(e => e * 1e6)), { mode: 'creep', strainUnit: 'microstrain', timeUnit: 's', fitMin: 1, fitMax: 5, stress_MPa: 20 });
  near(r.metrics.duration_h, 5);
  near(r.metrics.initialStrain_pct, .1);
  near(r.metrics.finalStrain_pct, .2);
  near(r.metrics.creepIncrement_pct, .1);
  near(r.metrics.secondaryRate_pct_h, .02);
  near(r.metrics.compliance_1_MPa, .002 / 20);
  near(r.metrics.fitR2, 1);
});

test('group statistics count specimens, not sampled curve rows', () => {
  const samples = [10, 12, 9, 11, 13].map((v, i) => ({ id: `A-${i}`, group: 'A', mode: 'tensile', metrics: { modulus_GPa: v }, curve: { x: Array(500).fill(0), y: Array(500).fill(0) } }));
  const [s] = summarizeGroups(samples, 'modulus_GPa');
  assert.equal(s.n, 5);
  near(s.mean, 11);
  near(s.sd, 1.5811388300841898);
  near(s.se, .7071067811865476);
  near(s.ciLow, 9.036756838522443, 1e-6);
  near(s.ciHigh, 12.963243161477557, 1e-6);
});

const groups = { A: [10, 12, 9, 11, 13], B: [7, 8, 6, 9], C: [14, 13, 15, 16, 14] };
const results = Object.entries(groups).flatMap(([group, values]) => values.map((v, i) => ({ id: `${group}-${i}`, mode: 'tensile', group, metrics: { modulus_GPa: v } })));

test('Welch comparison matches SciPy reference for unequal sample sizes', () => {
  const pair = compareGroups(results.filter(r => r.group !== 'C'), 'modulus_GPa')[0];
  const sign = pair.a === 'A' ? 1 : -1;
  near(pair.difference, sign * 3.5);
  near(pair.t, sign * 3.6556307750696546, 1e-6);
  near(pair.df, 6.980769230769232, 1e-6);
  near(pair.p, .008156170828391863, 1e-6);
  near(pair.pAdjusted, pair.p);
  if (sign === 1) {
    near(pair.ciLow, 1.2347797182464744, 1e-6);
    near(pair.ciHigh, 5.765220281753526, 1e-6);
  } else {
    near(pair.ciLow, -5.765220281753526, 1e-6);
    near(pair.ciHigh, -1.2347797182464744, 1e-6);
  }
});

test('all pairwise p-values receive monotone Holm correction', () => {
  const pairs = compareGroups(results, 'modulus_GPa');
  assert.equal(pairs.length, 3);
  const sorted = [...pairs].sort((a,b) => a.p - b.p);
  near(sorted[0].pAdjusted, .00042067702435340304, 1e-6);
  near(sorted[1].pAdjusted, .01094043031436543, 1e-6);
  near(sorted[2].pAdjusted, .01094043031436543, 1e-6);
  for (const p of pairs) assert.ok(p.pAdjusted >= p.p && p.pAdjusted <= 1);
});

test('a singleton has no sample SD or inferential confidence interval', () => {
  const [s] = summarizeGroups([{ id: 'solo', group: 'A', metrics: { modulus_GPa: 7 } }], 'modulus_GPa');
  assert.equal(s.n, 1);
  near(s.mean, 7);
  assert.equal(s.sd, null);
  assert.equal(s.ciLow, null);
  assert.equal(s.ciHigh, null);
  const p = compareGroups([...results.filter(r => r.group === 'B'), { id: 'solo', group: 'A', metrics: { modulus_GPa: 7 } }], 'modulus_GPa');
  assert.equal(p.length, 0);
});

test('missing and invalid metric values do not become observations', () => {
  const values = [null, undefined, NaN, Infinity, '5'];
  const [s] = summarizeGroups([{ id: 'ok', group: 'A', metrics: { modulus_GPa: 7 } }, ...values.map((v, i) => ({ id: `bad-${i}`, group: 'A', metrics: { modulus_GPa: v } }))], 'modulus_GPa');
  assert.equal(s.n, 1);
  near(s.mean, 7);
});

test('analysis results contain no non-finite JSON numbers', () => {
  const r = analyze(rows(xs, ys));
  const all = { specimen: r, groups: summarizeGroups(results, 'modulus_GPa'), pairs: compareGroups(results, 'modulus_GPa') };
  function walk(value) {
    if (typeof value === 'number') assert.ok(Number.isFinite(value));
    else if (value && typeof value === 'object') Object.values(value).forEach(walk);
  }
  walk(all);
  assert.ok(JSON.parse(JSON.stringify(all)).specimen);
});

test('OLS fits an intercept and returns independently verified slope uncertainty', () => {
  const r = analyze(rows([.0005, .001, .0015, .002, .0025], [5.1, 7.4, 10.3, 12.2, 15.1]));
  near(r.metrics.modulus_GPa, 4.96);
  near(r.metrics.modulusSE_GPa, .1649242250247076);
  near(r.metrics.fitR2, .996694107733195);
});

test('noisy thermal slope and uncertainty match SciPy OLS', () => {
  const r = analyze(rows([0, 25, 50, 75, 100], [0, 310, 595, 900, 1210]), { mode: 'thermal', strainUnit: 'microstrain', fitMin: 0, fitMax: 100 });
  near(r.metrics.cte_ppm_K, 12.04);
  near(r.metrics.cteSE_ppm_K, .09521904571393175);
  near(r.metrics.fitR2, .9998123993025667);
});

test('backwards creep timestamps are rejected rather than sorted', () => {
  assert.throws(() => analyze(rows([0, 2, 1, 3], [.1, .12, .11, .13]), { mode: 'creep', strainUnit: 'percent', timeUnit: 'h', fitMin: 0, fitMax: 3 }));
});

test('negative elapsed creep timestamps are rejected', () => {
  assert.throws(() => analyze(rows([-1, 0, 1, 2], [.1, .12, .14, .16]), { mode: 'creep', strainUnit: 'percent', timeUnit: 'h', fitMin: 0, fitMax: 2 }));
});

test('one zero-variance group can be compared to a varying group', () => {
  const data = [5, 5, 5].map((v,i)=>({id:`A-${i}`,group:'A',metrics:{modulus_GPa:v}})).concat([2,3,4,5].map((v,i)=>({id:`B-${i}`,group:'B',metrics:{modulus_GPa:v}})));
  const [p] = compareGroups(data, 'modulus_GPa');
  near(p.df, 3);
  near(Math.abs(p.t), 2.32379000772445);
  near(p.p, .10272807885839903, 1e-6);
});

test('two zero-variance groups do not fabricate an inferential test', () => {
  const data = [5, 5, 5].map((v,i)=>({id:`A-${i}`,group:'A',metrics:{modulus_GPa:v}})).concat([3,3,3].map((v,i)=>({id:`B-${i}`,group:'B',metrics:{modulus_GPa:v}})));
  assert.equal(compareGroups(data, 'modulus_GPa').length, 0);
});

test('large acquisition files are supported without argument-stack overflow', () => {
  const data = Array.from({ length: 150000 }, (_, i) => ({ x: String(i / 50000000), y: String(i / 10000) }));
  const r = analyze(data);
  near(r.metrics.modulus_GPa, 5);
  assert.equal(r.counts.used, 150000);
});

test('affine sensor calibration precedes unit conversion', () => {
  const rawX = xs.map(e => (e * 50 - .01) / 2);
  const rawY = ys.map(stress => (stress * 10 - 3) / 4);
  const r = analyze(rows(rawX, rawY), { xUnit: 'mm', yUnit: 'N', xScale: 2, xOffset: .01, yScale: 4, yOffset: 3 });
  near(r.metrics.modulus_GPa, 5);
  near(r.metrics.uts_MPa, 15);
  near(r.metrics.strainAtUTS_pct, .3);
  assert.ok(r.warnings.some(w => /calibrat/i.test(w)));
});

test('invalid calibration cannot silently zero or corrupt a channel', () => {
  for (const settings of [{ xScale: 0 }, { yScale: Infinity }, { xOffset: NaN }, { yOffset: 'zero' }]) {
    assert.throws(() => analyze(rows(xs, ys), settings));
  }
});

test('two-specimen confidence interval uses the heavy-tailed df=1 t distribution', () => {
  const data = [1, 3].map((v,i)=>({id:`A-${i}`,group:'A',metrics:{modulus_GPa:v}}));
  const [s] = summarizeGroups(data, 'modulus_GPa');
  near(s.ciLow, -10.706204736174694, 1e-6);
  near(s.ciHigh, 14.706204736174694, 1e-6);
});

test('Welch comparison remains accurate at fractional degrees of freedom near one', () => {
  const data = [1,3].map((v,i)=>({id:`A-${i}`,group:'A',metrics:{modulus_GPa:v}})).concat([0,5].map((v,i)=>({id:`B-${i}`,group:'B',metrics:{modulus_GPa:v}})));
  const [p] = compareGroups(data, 'modulus_GPa');
  near(p.df, 1.31201248049922, 1e-6);
  near(p.p, .8772302183884418, 1e-6);
  near(p.ciLow, -20.386331273708237, 1e-6);
  near(p.ciHigh, 19.386331273708237, 1e-6);
});
