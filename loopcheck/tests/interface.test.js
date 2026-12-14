'use strict';
// A small DOM fixture exercises events and SVG output in Node. It does not test browser layout.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const file = name => fs.readFileSync(path.join(__dirname,'..',name),'utf8');
const {fixture} = require('./fixture');
test('demo, tolerance edits and reset reflect actual fixture contents',()=>{
  const {nodes:n} = fixture();
  assert.equal(n.data.value,file('examples/drift.csv').trim());
  assert.equal(n.peak.textContent,'+0.320%');
  assert.equal(n.total.textContent,'8 within · 1 to review · 1 outside');
  n.guard.value='0'; n.guard.oninput();
  assert.match(n.total.textContent,/9 within/);
  n.example.value='within';n.example.onchange();
  assert.equal(n.data.value,file('examples/within.csv').trim());
  assert.equal(n.verdict.className,'within');
  n.reset.onclick();assert.equal(n.verdict.className,'outside');
});
test('bad data suppresses export and local file import recovers',async()=>{
  const {nodes:n, downloads}=fixture();
  n.data.value='bad input';n.data.oninput();
  assert.equal(n.export.disabled,true);
  assert.equal(n.plot.hidden,true);
  n.export.onclick();assert.equal(downloads.length,0);
  n.file.files=[new Blob([file('examples/drift.csv')])];
  await n.file.onchange();n.export.onclick();
  assert.equal(n.export.disabled,false);
  assert.match(await downloads[0].text(),/125,up,12,12.0512,0.32,0.45/);
  n.file.files=[new Blob(['x'.repeat(65537)])];await n.file.onchange();
  assert.equal(n.export.disabled,true);
});
test('two SVG traces stay inside the plot at six simulated widths',()=>{
  for(const width of [240,320,390,520,768,1030]){
    const {nodes:n}=fixture(width);
    const svg=n.chart.innerHTML;
    assert.doesNotMatch(svg,/NaN|Infinity|undefined/);
    const paths=Array.from(svg.matchAll(/points="([^"]+)"/g));
    assert.equal(paths.length,2);
    for(const [,path] of paths){
      const xy=path.split(' ').map(s=>s.split(',').map(Number));
      assert.equal(xy.length,5);
      for(const [x,y] of xy) assert.ok(x>=0&&x<=width&&y>=0&&y<=280);
    }
  }
});
