import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { cloneProject } from '../dist/core/defaults.js';
import { createNativeRunner, verifyAll, DESIGN_KEYS, ECONOMIC_KEYS } from '../scripts/verify-native.mjs';

let runner;
before(() => { runner = createNativeRunner(); });
after(() => { runner?.cleanup(); });

test('independent C++17 conductance/economics reference agrees with JS across 60 scenario runs', () => {
  assert.deepEqual(verifyAll(runner), { circuitCases: 30, economicCases: 30 });
});

test('native reference rejects missing, malformed, nonfinite and invalid-range input', () => {
  assert.notEqual(runner.raw(['circuit', '']).status, 0);
  const project = cloneProject();
  for (const invalid of ['NaN', 'Infinity', '', '4abc', '-1']) {
    const args = DESIGN_KEYS.map(key => project.design[key]);
    args[4] = invalid;
    assert.notEqual(runner.raw(['circuit', ...args]).status, 0, invalid);
  }
  const economicArgs = ECONOMIC_KEYS.map(key => project.economics[key]);
  economicArgs[2] = 101;
  assert.notEqual(runner.raw(['economics', ...economicArgs]).status, 0);
});

test('native zero-good-unit output is valid JSON with null per-unit metrics', () => {
  const project = cloneProject();
  project.economics.batchSize = 1;
  project.economics.yieldPct = 0;
  const output = runner.economics(project.economics, project.bom);
  assert.equal(output.goodUnits, 0);
  assert.equal(output.unitCost, null);
  assert.equal(output.contributionPerUnit, null);
  assert.equal(output.breakEvenUnits, null);
  assert.equal(typeof output.batchProfit, 'number');
});
