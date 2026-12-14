'use strict';
// A small DOM fixture exercises events and SVG output in Node. It does not test browser layout.
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const file = name => fs.readFileSync(path.join(__dirname,'..',name),'utf8');
function fixture(width=800) {
  const nodes = {};
  for(const m of file('index.html').matchAll(/ id="([^"]+)"/g)) {
    nodes[m[1]]={value:'',clientHeight:280,clientWidth:width};
  }
  const downloads=[];
  const document = {getElementById:id=>nodes[id],createElement:()=>({click(){}})};
  const URL = {createObjectURL:blob=>{downloads.push(blob);return 'blob:test';},revokeObjectURL(){}};
  const context = vm.createContext({document,URL,Blob,setTimeout:f=>f(),ResizeObserver:class{observe(){}}});
  for(const name of ['engine.js','app.js']) vm.runInContext(file(name),context);
  return {nodes,downloads};
}
module.exports={fixture};
