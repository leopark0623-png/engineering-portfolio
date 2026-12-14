import test from 'node:test';
import assert from 'node:assert/strict';
import { inspectInstrumentCSV } from '../dist/importer.mjs';

const simple = 'strain_pct,load_N\n0.1,10\n0.2,20\n0.3,30\n';

test('plain CSV infers exact semantic channels and explicit suffix units', () => {
  const r = inspectInstrumentCSV(simple);
  assert.deepEqual(r.configPatch, { columns: { x: 'strain_pct', y: 'load_N' }, xUnit: 'percent', yUnit: 'N' });
  assert.equal(r.detected.headerLine, 1);
  assert.equal(r.detected.unitsRow, null);
  assert.equal(r.detected.confidence, 'high');
  assert.equal(r.detected.needsReview, true);
  assert.equal(r.rows.length, 3);
});

test('metadata preamble and separate instrument-style units row are recognized', () => {
  const r = inspectInstrumentCSV('Instrument export\r\nOperator,"Smith, A"\r\nForce,Extension,Time\r\n(kN),(mm),(s)\r\n1,0.1,0\r\n2,0.2,1\r\n3,0.3,2\r\n');
  assert.equal(r.detected.headerLine, 3);
  assert.equal(r.detected.unitsRow, 4);
  assert.equal(r.detected.profile, 'generic-unit-row');
  assert.deepEqual(r.headers, ['Force (kN)', 'Extension (mm)', 'Time (s)']);
  assert.deepEqual(r.configPatch, { columns: { x: 'Extension (mm)', y: 'Force (kN)' }, xUnit: 'mm', yUnit: 'kN' });
  assert.equal(r.rows[0]['Force (kN)'], '1');
});

test('quoted metadata newlines retain physical header line positions', () => {
  const r = inspectInstrumentCSV('Operator,"Smith\nAlice"\n' + simple);
  assert.equal(r.detected.headerLine, 3);
  assert.equal(r.rows.length, 3);
});

test('quoted header newlines are treated as part of a logical header', () => {
  const r = inspectInstrumentCSV('"Engineering\nstrain (%)",Stress (MPa)\n0.1,10\n0.2,20\n0.3,30');
  assert.equal(r.configPatch.columns.x, 'Engineering\nstrain (%)');
  assert.equal(r.configPatch.xUnit, 'percent');
  assert.equal(r.rows.length, 3);
});

test('tab-delimited DAQ text supports Unicode microstrain and Celsius', () => {
  for (const micro of ['µε', 'με', 'µstrain', 'microstrain']) {
    const r = inspectInstrumentCSV(`temperature_C\tstrain_${micro}\n20\t0\n30\t120\n40\t240`, 'thermal');
    assert.equal(r.delimiter, '\t');
    assert.equal(r.configPatch.strainUnit, 'microstrain');
    assert.equal(r.configPatch.temperatureUnit, 'C');
  }
});

test('creep input infers elapsed time in hours and dimensionless strain', () => {
  const r = inspectInstrumentCSV('Elapsed time [h];Strain [dimensionless]\n0;0.01\n1;0.02\n2;0.03', 'creep');
  assert.equal(r.configPatch.timeUnit, 'h');
  assert.equal(r.configPatch.strainUnit, 'strain');
});

test('semicolon decimal commas are normalized only in unambiguous numeric cells', () => {
  const r = inspectInstrumentCSV('strain_pct;load_N;note\n0,1;1,5;keep,text\n0,2;2,50;fine\n0,3;3,125e-2;fine');
  assert.equal(r.delimiter, ';');
  assert.equal(r.rows[0].strain_pct, '0.1');
  assert.equal(r.rows[0].load_N, '1.5');
  assert.equal(r.rows[0].note, 'keep,text');
  assert.equal(r.rows[2].load_N, '3.125e-2');
  assert.ok(r.warnings.some((s) => /Normalized/.test(s)));
});

test('ambiguous decimal-versus-thousands values remain unchanged with warning', () => {
  const r = inspectInstrumentCSV('strain_pct;load_N\n0,125;1,234\n0,250;2,345\n0,375;3,456');
  assert.equal(r.rows[0].strain_pct, '0.125');
  assert.equal(r.rows[0].load_N, '1,234');
  assert.ok(r.warnings.some((s) => /ambiguous/.test(s)));
});

test('comma-delimited quoted comma numbers are never silently normalized', () => {
  const r = inspectInstrumentCSV('strain_pct,load_N\n"0,1",10\n"0,2",20\n"0,3",30');
  assert.equal(r.rows[0].strain_pct, '0,1');
  assert.ok(r.warnings.some((s) => /unchanged/.test(s)));
});

test('quoted delimiters and escaped quotes survive inspection', () => {
  const r = inspectInstrumentCSV('strain_pct;load_N;"note;extra"\n0.1;10;"said ""hello""; extra"\n0.2;20;fine\n0.3;30;fine');
  assert.equal(r.rows[0]['note;extra'], 'said "hello"; extra');
});

test('malformed quote errors are surfaced', () => {
  assert.throws(() => inspectInstrumentCSV('strain_pct,load_N\n"0.1,10\n0.2,20'), /quote/i);
  assert.throws(() => inspectInstrumentCSV('strain_pct,load_N\n"0.1"oops,10\n0.2,20'), /quote|character/i);
});

test('inconsistent footer width raises an error instead of dropping records', () => {
  assert.throws(() => inspectInstrumentCSV(simple + 'End of test\n'), /fields/i);
});

test('malformed measurement rows retain their data rather than becoming a units row', () => {
  const r = inspectInstrumentCSV('strain_pct,load_N\nbad,bad\n0.2,20\n0.3,30');
  assert.equal(r.detected.unitsRow, null);
  assert.equal(r.rows[0].strain_pct, 'bad');
  assert.equal(r.rows.length, 3);
});

test('numeric all-one first data row is not misidentified as dimensionless units', () => {
  const r = inspectInstrumentCSV('Strain (%),Stress (MPa)\n1,1\n2,2\n3,3');
  assert.equal(r.detected.unitsRow, null);
  assert.equal(r.rows.length, 3);
});

test('unknown units are never replaced with convenient defaults', () => {
  const r = inspectInstrumentCSV('Strain (banana),Force (kg)\n0.1,10\n0.2,20\n0.3,30');
  assert.equal(r.configPatch.xUnit, undefined);
  assert.equal(r.configPatch.yUnit, undefined);
  assert.ok(r.warnings.some((s) => /unrecognized/.test(s)));
  assert.equal(r.detected.confidence, 'medium');
});

test('conflicting header and separate-row units remain unresolved', () => {
  const r = inspectInstrumentCSV('Strain (%),Force (N)\n(%),(kN)\n0.1,10\n0.2,20\n0.3,30');
  assert.equal(r.configPatch.xUnit, 'percent');
  assert.equal(r.configPatch.yUnit, undefined);
  assert.ok(r.warnings.some((s) => /conflicting/.test(s)));
});

test('voltage-only DAQ channels are not assigned force or displacement units', () => {
  const r = inspectInstrumentCSV('AI0 (V),AI1 (V),Time (s)\n1,2,0\n2,3,1\n3,4,2');
  assert.deepEqual(r.configPatch, {});
  assert.equal(r.detected.confidence, 'low');
});

test('even semantically named force/extension voltage channels need calibration first', () => {
  const r = inspectInstrumentCSV('Extension (V),Force (V)\n1,2\n2,3\n3,4');
  assert.deepEqual(r.configPatch, {});
  assert.ok(r.warnings.some((s) => /voltage/.test(s)));
});

test('direct strain and stress take precedence over extension and force', () => {
  const r = inspectInstrumentCSV('Extension (mm),Strain (%),Force (N),Stress (MPa)\n1,1,10,10\n2,2,20,20\n3,3,30,30');
  assert.equal(r.configPatch.columns.x, 'Strain (%)');
  assert.equal(r.configPatch.columns.y, 'Stress (MPa)');
});

test('multiple equally appropriate strain channels are ambiguous', () => {
  const r = inspectInstrumentCSV('Strain (%),Axial strain (%),Force (N)\n1,1,10\n2,2,20\n3,3,30');
  assert.equal(r.configPatch.columns.x, undefined);
  assert.equal(r.configPatch.columns.y, 'Force (N)');
  assert.equal(r.detected.confidence, 'low');
  assert.ok(r.warnings.some((s) => /Ambiguous x/.test(s)));
});

test('bare known semantic names do not imply units', () => {
  const r = inspectInstrumentCSV('Strain,Stress\n0.1,10\n0.2,20\n0.3,30');
  assert.deepEqual(r.configPatch.columns, { x: 'Strain', y: 'Stress' });
  assert.equal(r.configPatch.xUnit, undefined);
  assert.equal(r.configPatch.yUnit, undefined);
});

test('geometry, fit limits and calibration are never invented', () => {
  const r = inspectInstrumentCSV(simple);
  for (const key of ['area_mm2', 'gauge_mm', 'fitMin', 'fitMax', 'xScale', 'yScale', 'id', 'group']) assert.equal(r.configPatch[key], undefined);
});

test('duplicate source headers are rejected', () => {
  assert.throws(() => inspectInstrumentCSV('strain_pct,strain_pct\n0.1,0.1\n0.2,0.2'));
});

test('header search never extends beyond 100 logical records', () => {
  assert.throws(() => inspectInstrumentCSV(Array.from({ length: 100 }, () => 'metadata').join('\n') + '\n' + simple), /100/);
});

test('very long labels do not trigger semantic inference or regex backtracking', () => {
  const r = inspectInstrumentCSV(`strain${'a'.repeat(100000)},Force (N)\n1,10\n2,20\n3,30`);
  assert.equal(r.configPatch.columns.x, undefined);
  assert.equal(r.detected.confidence, 'low');
});

test('trailing blank lines are accepted but header-only files fail', () => {
  assert.equal(inspectInstrumentCSV(simple + '\n\r\n').rows.length, 3);
  assert.throws(() => inspectInstrumentCSV('strain_pct,load_N\n'));
});

test('empty input and invalid modes fail clearly', () => {
  assert.throws(() => inspectInstrumentCSV(' \n\n'), /empty/);
  assert.throws(() => inspectInstrumentCSV(simple, 'fatigue'), /Choose/);
});

test('malformed quotes in a metadata preamble also fail instead of being hidden', () => {
  assert.throws(() => inspectInstrumentCSV('Operator,"Smith"oops\n' + simple), /quote/i);
  assert.throws(() => inspectInstrumentCSV('Operator,Smi"th\n' + simple), /quote/i);
});
