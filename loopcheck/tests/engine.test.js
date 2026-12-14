'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {spawnSync} = require('node:child_process');
const {analyze,exportCsv,parse} = require('../engine');
const input = name => readFileSync(join(__dirname, '../examples',name+'.csv'),'utf8');
const drift = input('drift'), clean = input('within');
const ideal = 'reference,up_mA,down_mA\n0,4,4\n125,12,12\n250,20,20';
const near = (a,b) => assert.ok(Math.abs(a-b)<1e-9, a+' differs from '+b);
test('ideal current and physical endpoints', () => {
  const r = analyze(ideal);
  assert.deepEqual(r.points.map(p=>p.ideal),[4,12,20]);
  assert.deepEqual(r.counts,{within:6,review:0,outside:0});
  assert.deepEqual([r.zero,r.span,r.nonlinearity,r.hysteresis],[0,0,0,0]);
});
test('negative and nonuniform reference scale', () => {
  const r = analyze('reference,up_mA,down_mA\n-40,4,4\n-15,8,8\n60,20,20',{low:-40,high:60});
  near(r.worst.error,0);
});
test('uses 16 mA span, never divides by a zero process reference', () => {
  const r = analyze(ideal.replace('0,4,4','0,4.16,4.16'));
  near(r.zero,1); near(r.span,-1); near(r.nonlinearity,0.5);
});
test('paired hysteresis and directional peak', () => {
  const r = analyze(drift);
  near(r.hysteresis,0.45); near(r.worst.error,0.32);
  assert.equal(r.worst.ref,125); assert.equal(r.worst.direction,'up');
  assert.deepEqual(r.counts,{within:8,review:1,outside:1});
});
test('high-side and low-side limits have the same decision', () => {
  for (const v of [11.96,12.04]) {
    const csv = ideal.replace('12,12',v+',12');
    assert.equal(analyze(csv,{guard:0}).status,'within');
    assert.equal(analyze(csv).status,'review');
  }
});
test('an interval just touching tolerance from outside needs review', () => {
  const r = analyze(ideal.replace('12,12','12.044,12'),{guard:0.025});
  assert.equal(r.status,'review');
});
test('a large allowance cannot force an acceptance', () => {
  assert.equal(analyze(ideal,{guard:0.4}).status,'review');
});
test('clean example and deliberate drift have distinct outcomes', () => {
  assert.equal(analyze(clean).status,'within'); assert.equal(analyze(drift).status,'outside');
});
test('affine bias and span error do not masquerade as nonlinearity', () => {
  const r = analyze('reference,up_mA,down_mA\n0,4.016,4.016\n125,12.032,12.032\n250,20.048,20.048');
  near(r.zero,0.1); near(r.span,0.2); near(r.nonlinearity,0);
});
test('numeric inputs allow BOM, CRLF, scientific notation', () => {
  assert.deepEqual(parse('\ufeff'+ideal.replaceAll('\n','\r\n').replace('12,12','1.2e1,12')),parse(ideal));
});
test('reports numeric results with explicit directions and decisions', () => {
  const lines = exportCsv(analyze(drift)).trim().split('\r\n');
  assert.equal(lines.length,11);
  assert.equal(lines[5],'125,up,12,12.0512,0.32,0.45,0.25,0.015,outside');
});
for (const [title,invalid] of Object.entries({
  'missing required cell':'', 'invalid number':'12foo', 'nonfinite input':'Infinity',
  'a spreadsheet expression':'=SUM(A2)', 'an extra column':'12,13', 'oversized current':'99999'
})) test('rejects '+title,()=>assert.throws(()=>analyze(ideal.replace('12,12',invalid+',12'))));
test('rejects repeated, reversed and missing points',()=>{
  for (const v of [-1,0,251]) assert.throws(()=>analyze(ideal.replace('125,',v+',')));
  assert.throws(()=>analyze(ideal.replace('125,12,12\n','')));
  assert.throws(()=>analyze(ideal,{high:100}));
});
test('rejects invalid limits, ranges and unit columns',()=>{
  for (const p of [{guard:-1},{limit:0},{low:250},{high:Infinity},{low:''}]) assert.throws(()=>analyze(ideal,p));
  assert.throws(()=>analyze(ideal.replace('up_mA','up_A')));
});
test('bounded input length and point count',()=>{
  assert.throws(()=>parse('x'.repeat(65537)));assert.throws(()=>parse(ideal+'\n1,2,3'.repeat(102)));
});
test('command line distinguishes good, failed, ambiguous, and malformed runs',()=>{
  for (const [name,tol,exit] of [['within','.25',0],['drift','.25',1],['drift','.32',3],['drift','-1',2]]) {
    const result = spawnSync(process.execPath,['cli.js','examples/'+name+'.csv','0','250',tol,'.015'],
      {cwd:join(__dirname,'..'),encoding:'utf8'});
    assert.equal(result.status,exit);
    assert.equal(result.stdout.startsWith('reference,'),exit!==2);
  }
});
