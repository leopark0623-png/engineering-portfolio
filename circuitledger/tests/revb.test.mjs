import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {parseBomCsv, parseCsv} from '../dist/core/bom-io.js';
import {cloneProject} from '../dist/core/defaults.js';
import {analyzeEconomics, validateProject} from '../dist/core/engine.js';

const read = name => readFileSync(new URL(name, import.meta.url), 'utf8');
const rows = parseBomCsv(read('../examples/revb.csv'));
test('RevB import totals the electrical parts in CAD for one assembly', () => {
  const project = cloneProject();
  project.bom = rows;
  assert.deepEqual(validateProject(project).errors, []);
  assert.equal(rows.length, 157);
  const costs = analyzeEconomics(project.economics, rows);
  assert.equal(Math.round(costs.bomPerAttempt * 100), 107700);
});
