import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,writeFile,readFile,rm,stat} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';

const root=fileURLToPath(new URL('../',import.meta.url));
const baseConfig={id:'large-specimen',mode:'tensile',group:'control',columns:{x:'strain_pct',y:'load_N'},xUnit:'percent',yUnit:'N',area_mm2:12,fitMin:.05,fitMax:.25};
const run=args=>spawnSync(process.execPath,['cli.mjs',...args],{cwd:root,encoding:'utf8',timeout:45000,maxBuffer:2*1024*1024});
async function fixture(t,text,config=baseConfig) {
  const dir=await mkdtemp(path.join(os.tmpdir(),'braidlab-cli-'));
  t.after(()=>rm(dir,{recursive:true,force:true}));
  await writeFile(path.join(dir,'sample.csv'),text);
  await writeFile(path.join(dir,'manifest.json'),JSON.stringify({specimens:[{file:'sample.csv',config}]}));
  return {dir,manifest:path.join(dir,'manifest.json'),out:path.join(dir,'out')};
}

test('CLI analyzes 150,000 rows without stack overflow and only downsamples the report trace',async t=>{
  const size=150000;
  const lines=['strain_pct,load_N'];
  for(let i=0;i<size;i++) {const strain=4*i/(size-1);lines.push(`${strain},${6000*strain/100*12}`);}
  const f=await fixture(t,lines.join('\n')+'\n');
  const result=run(['analyze','--manifest',f.manifest,'--out',f.out]);
  assert.equal(result.status,0,result.stderr||String(result.error));
  const json=JSON.parse(await readFile(path.join(f.out,'analysis.json'),'utf8'));
  assert.equal(json.results[0].counts.used,size);
  assert.equal(json.results[0].curve.x.length,size);
  assert.equal(json.results[0].curve.y.length,size);
  assert.ok(Math.abs(json.results[0].metrics.modulus_GPa-6)<1e-9);
  assert.ok(Math.abs(json.results[0].metrics.uts_MPa-240)<1e-9);
  const html=await readFile(path.join(f.out,'report.html'),'utf8');
  assert.match(html,/data-source-points="150000"/);
  const rendered=Number(html.match(/data-rendered-points="(\d+)"/)?.[1]);
  assert.ok(rendered>0&&rendered<=1600);
  assert.match(html,/all accepted rows remain in the numerical analysis/);
  assert.ok((await stat(path.join(f.out,'report.html'))).size<150000,'HTML should not embed all raw samples');
});

test('CLI reports malformed CSV as a failure before creating a report',async t=>{
  const f=await fixture(t,'strain_pct,load_N\n"0.1,72\n');
  const result=run(['analyze','--manifest',f.manifest,'--out',f.out]);
  assert.equal(result.status,1);
  assert.match(result.stderr,/BraidLab:.*(?:quote|quoted)/i);
  await assert.rejects(stat(path.join(f.out,'report.html')),{code:'ENOENT'});
});

test('CLI escapes user specimen labels in HTML and protects CSV formula strings',async t=>{
  const id='=SUM(1,2)<img src=x onerror=alert(1)>';
  const f=await fixture(t,'strain_pct,load_N\n0.05,36\n0.10,72\n0.15,108\n0.20,144\n0.25,180\n',{...baseConfig,id});
  const result=run(['analyze','--manifest',f.manifest,'--out',f.out]);
  assert.equal(result.status,0,result.stderr);
  const html=await readFile(path.join(f.out,'report.html'),'utf8');
  assert.ok(!html.includes('<img src=x'));
  assert.ok(html.includes('&lt;img src=x'));
  const csv=await readFile(path.join(f.out,'specimens.csv'),'utf8');
  assert.ok(csv.includes('"\'=SUM(1,2)<img'));
});

test('CLI imports a metadata preamble and separate units row and records its import audit',async t=>{
  const f=await fixture(t,'Exported test: specimen 01\nStrain,Load\n%,N\n0.05,36\n0.10,72\n0.15,108\n0.20,144\n0.25,180\n',{id:'units-row',mode:'tensile',group:'control',area_mm2:12,fitMin:.05,fitMax:.25});
  const result=run(['analyze','--manifest',f.manifest,'--out',f.out]);
  assert.equal(result.status,0,result.stderr);
  const json=JSON.parse(await readFile(path.join(f.out,'analysis.json'),'utf8'));
  assert.equal(json.version,'1.1.0');
  assert.equal(json.results[0].counts.used,5);
  assert.equal(json.results[0].config.xUnit,'percent');
  assert.equal(json.results[0].config.yUnit,'N');
  assert.equal(json.results[0].importAudit.detected.headerLine,2);
  assert.ok(Math.abs(json.results[0].metrics.modulus_GPa-6)<1e-9);
});

test('CLI explicit physical units override importer suggestions',async t=>{
  const f=await fixture(t,'Strain (%),Force (kN)\n0.05,36\n0.10,72\n0.15,108\n0.20,144\n0.25,180\n',{...baseConfig,columns:{x:'Strain (%)',y:'Force (kN)'},yUnit:'N'});
  const result=run(['analyze','--manifest',f.manifest,'--out',f.out]);
  assert.equal(result.status,0,result.stderr);
  const json=JSON.parse(await readFile(path.join(f.out,'analysis.json'),'utf8'));
  assert.equal(json.results[0].config.yUnit,'N');
  assert.ok(Math.abs(json.results[0].metrics.modulus_GPa-6)<1e-9);
});

test('CLI rejects unresolved physical units rather than defaulting to strain and force',async t=>{
  const f=await fixture(t,'x,y\n0.05,36\n0.10,72\n0.15,108\n0.20,144\n0.25,180\n',{id:'unknown-units',mode:'tensile',group:'control',columns:{x:'x',y:'y'},area_mm2:12,fitMin:.05,fitMax:.25});
  const result=run(['analyze','--manifest',f.manifest,'--out',f.out]);
  assert.equal(result.status,1);
  assert.match(result.stderr,/unresolved physical unit/i);
});

test('CLI does not transfer a suggested unit to a manually changed channel',async t=>{
  const f=await fixture(t,'Strain (%),Extension,Force (N)\n0.05,0.025,36\n0.10,0.05,72\n0.15,0.075,108\n0.20,0.10,144\n0.25,0.125,180\n',{id:'changed-channel',mode:'tensile',group:'control',columns:{x:'Extension',y:'Force (N)'},yUnit:'N',area_mm2:12,gauge_mm:50,fitMin:.05,fitMax:.25});
  const result=run(['analyze','--manifest',f.manifest,'--out',f.out]);
  assert.equal(result.status,1);
  assert.match(result.stderr,/unresolved physical unit xUnit/i);
});

test('CLI original-byte SHA-256 is unaffected by lossy text decoding in an ignored preamble',async t=>{
  const bytes=Buffer.concat([Buffer.from([0xff]),Buffer.from(' instrument metadata\nstrain_pct,load_N\n0.05,36\n0.10,72\n0.15,108\n0.20,144\n0.25,180\n')]);
  const f=await fixture(t,bytes);
  const result=run(['analyze','--manifest',f.manifest,'--out',f.out]);
  assert.equal(result.status,0,result.stderr);
  const json=JSON.parse(await readFile(path.join(f.out,'analysis.json'),'utf8'));
  assert.equal(json.sources[0].sha256,createHash('sha256').update(bytes).digest('hex'));
  assert.notEqual(json.sources[0].sha256,createHash('sha256').update(bytes.toString('utf8')).digest('hex'));
  assert.equal(json.sources[0].bytes,bytes.length);
});

test('CLI calibration exports the known affine gain and offset with original-byte provenance',async t=>{
  const f=await fixture(t,'raw_V,force_N\n0,3\n1,5\n2,7\n3,9\n');
  const result=run(['calibrate','--file',path.join(f.dir,'sample.csv'),'--raw','raw_V','--reference','force_N','--out',f.out]);
  assert.equal(result.status,0,result.stderr);
  const json=JSON.parse(await readFile(path.join(f.out,'calibration.json'),'utf8'));
  assert.equal(json.calibration.gain,2);
  assert.equal(json.calibration.offset,3);
  assert.equal(json.calibration.n,4);
  assert.equal(json.source.sha256,createHash('sha256').update(await readFile(path.join(f.dir,'sample.csv'))).digest('hex'));
});

test('CLI carries an explicit one-sigma budget to separate modulus uncertainty exports',async t=>{
  const f=await fixture(t,'strain_pct,load_N\n0.05,36\n0.10,72\n0.15,108\n0.20,144\n0.25,180\n',{...baseConfig,uncertaintyBudget:{signalRel_pct:.5,areaRel_pct:1,gaugeRel_pct:.3,strainRel_pct:.4}});
  const result=run(['analyze','--manifest',f.manifest,'--out',f.out]);
  assert.equal(result.status,0,result.stderr);
  const json=JSON.parse(await readFile(path.join(f.out,'analysis.json'),'utf8'));
  const u=json.uncertainty[0];
  assert.equal(u.id,'large-specimen');
  assert.equal(u.available,true);
  assert.ok(Math.abs(u.relativeCombined_pct-Math.hypot(.5,1,.4))<1e-10);
  assert.equal(u.coverageFactor,2);
  assert.equal(u.components.find(c=>c.key==='gaugeRel_pct').included,false);
  assert.ok((await stat(path.join(f.out,'uncertainty.csv'))).size>0);
});

test('CLI baseline option creates descriptive matched-angle retention for numeric demo exposures',async t=>{
  const dir=await mkdtemp(path.join(os.tmpdir(),'braidlab-retention-'));
  t.after(()=>rm(dir,{recursive:true,force:true}));
  const result=run(['demo','--mode','tensile','--metric','uts_MPa','--baseline','0','--out',dir]);
  assert.equal(result.status,0,result.stderr);
  const json=JSON.parse(await readFile(path.join(dir,'analysis.json'),'utf8'));
  assert.equal(json.retention.length,6);
  assert.ok(json.retention.every(r=>r.available));
  assert.equal(json.retention.filter(r=>Number(r.exposure)===0).length,3);
  for(const row of json.retention.filter(r=>Number(r.exposure)===0)) assert.equal(row.retention_pct,100);
  assert.ok((await stat(path.join(dir,'retention_by_angle.csv'))).size>0);
});

test('CLI baseline option also accepts an explicit nonnumeric exposure label',async t=>{
  const f=await fixture(t,'strain_pct,load_N\n0.05,36\n0.10,72\n0.15,108\n0.20,144\n0.25,180\n');
  await writeFile(f.manifest,JSON.stringify({specimens:[
    {file:'sample.csv',config:{...baseConfig,id:'control',angle:35,exposure:'unexposed',group:'control'}},
    {file:'sample.csv',config:{...baseConfig,id:'treated',angle:35,exposure:'UV14d',group:'treated'}}
  ]}));
  const result=run(['analyze','--manifest',f.manifest,'--baseline','unexposed','--out',f.out]);
  assert.equal(result.status,0,result.stderr);
  const json=JSON.parse(await readFile(path.join(f.out,'analysis.json'),'utf8'));
  assert.equal(json.retention.length,2);
  assert.ok(json.retention.every(r=>r.available&&r.retention_pct===100));
});
