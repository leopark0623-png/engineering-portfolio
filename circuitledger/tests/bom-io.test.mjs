import test from 'node:test';
import assert from 'node:assert/strict';
import {parseCsv, parseBomCsv, BOM_CSV_TEMPLATE, exportEditableBomCsv} from '../dist/core/bom-io.js';
import {cloneProject} from '../dist/core/defaults.js';

test('template imports explicit costs and default sources', () => {
  const bom = parseBomCsv(BOM_CSV_TEMPLATE);
  assert.equal(bom.length, 3);
  assert.equal(bom[0].unitCost, 6.5);
  assert.equal(bom[0].moq, 10);
});
test('quoted commas, quotes and CRLF within a field are preserved', () => {
  assert.deepEqual(parseCsv('a,b\r\n"a,b","line1\r\nline2"\r\n"one ""quote""",z'), [['a','b'],['a,b','line1\r\nline2'],['one "quote"','z']]);
});
test('UTF-8 marker and header aliases are supported', () => {
  const rows = parseBomCsv('\uFEFFDescription,Qty,Unit cost (CAD)\r\nResistor,2,0.02');
  assert.equal(rows[0].name, 'Resistor');
  assert.equal(rows[0].quantity, 2);
  assert.equal(rows[0].moq, 1);
});
test('missing costs and spreadsheet formulas are not evaluated', () => {
  assert.throws(() => parseBomCsv('name,qty,cost\nA,1,'), /blank cost/);
  assert.throws(() => parseBomCsv('name,qty,cost\nA,1,=1+1'), /must be a number/);
  const rows = parseBomCsv('name,qty,cost\n=HYPERLINK(x),1,2');
  assert.equal(rows[0].name, '=HYPERLINK(x)'); // Text only; CSV exporter handles formula escaping.
});
test('malformed CSV is rejected rather than silently shifting costs', () => {
  assert.throws(() => parseBomCsv('name,qty,cost\nA,B,1,2'), /expected 3/);
  assert.throws(() => parseCsv('a,"b'), /unclosed/);
  assert.throws(() => parseCsv('a,"b"oops'), /Unexpected/);
  assert.throws(() => parseBomCsv('name,qty,cost,unitCost\nA,1,2,3'), /duplicate/);
});
test('bad quantities and non-finite values are rejected', () => {
  for (const q of ['0','-1','Infinity','NaN','1e999']) assert.throws(() => parseBomCsv(`name,qty,cost\nA,${q},1`));
  assert.throws(() => parseBomCsv('name,qty,cost,moq\nA,1,2,1.5'), /whole number/);
});
test('zero explicit cost and fractional consumption are valid', () => {
  const [row] = parseBomCsv('name,qty,cost\nSolder,0.01,0');
  assert.equal(row.unitCost, 0);
  assert.equal(row.quantity, 0.01);
});
test('oversized input and excessive components are bounded', () => {
  assert.throws(() => parseBomCsv('x'.repeat(1000001)), /smaller than/);
  assert.throws(() => parseBomCsv('name,qty,cost\n' + 'A,1,2\n'.repeat(201)), /at most 200/);
});
test('blank lines are skipped and unknown metadata columns ignored', () => {
  assert.equal(parseBomCsv('name,qty,cost,reference\n\nA,1,2,R1\n').length, 1);
});
test('editable costed BOM round-trips without losing procurement assumptions', () => {
  const project = cloneProject();
  project.bom[0].name = 'Module, "revision B"';
  const restored = parseBomCsv(exportEditableBomCsv(project));
  const withoutId = rows => rows.map(({id,...rest}) => rest);
  assert.deepEqual(withoutId(restored), withoutId(project.bom));
});
test('export protects spreadsheet formula prefixes in imported text', () => {
  const project = cloneProject();
  project.bom[0].name = '=HYPERLINK("malicious")';
  assert.match(exportEditableBomCsv(project), /'=HYPERLINK/);
});
test('CSV supports the same text bounds as valid saved projects', () => {
  const project = cloneProject();
  Object.assign(project.bom[0], {name: 'A'.repeat(200), category: 'B'.repeat(100), note: 'C'.repeat(2000)});
  const [restored] = parseBomCsv(exportEditableBomCsv(project));
  assert.equal(restored.name, project.bom[0].name);
  assert.equal(restored.category, project.bom[0].category);
  assert.equal(restored.note, project.bom[0].note);
});
