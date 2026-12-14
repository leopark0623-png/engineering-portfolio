#!/usr/bin/env node
import {readFile, writeFile, mkdir} from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {parseCSV, analyzeSpecimen, summarizeGroups, compareGroups} from './dist/engine.mjs';
import {createDemo} from './dist/demo.mjs';
import {inspectInstrumentCSV} from './dist/importer.mjs';
import {fitCalibration, propagateTensileUncertainty, retentionByAngle} from './dist/metrology.mjs';

const escape = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const finite = v => typeof v === 'number' && Number.isFinite(v);
const format = v => finite(v) ? Number(v.toPrecision(6)).toString() : (v == null ? '—' : String(v));
function csvCell(value) {
  let s = value == null ? '' : String(value);
  if (typeof value === 'string' && /^[=+\-@\t\r]/.test(s)) s = `'${s}`;
  return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}
function toCSV(records) {
  if (!records.length) return '';
  const keys = [...new Set(records.flatMap(r => Object.keys(r)))];
  return keys.map(csvCell).join(',') + '\n' + records.map(r => keys.map(k => csvCell(r[k])).join(',')).join('\n') + '\n';
}
function flattenRecord(value,prefix='',output={}) {
  for (const [key,item] of Object.entries(value||{})) {
    const name=prefix?`${prefix}.${key}`:key;
    if (item&&typeof item==='object'&&!Array.isArray(item)) flattenRecord(item,name,output);
    else output[name]=Array.isArray(item)?JSON.stringify(item):item;
  }
  return output;
}
function mergeSettings(inferred,explicit) {
  const patch={...inferred};
  // Units inferred for one suggested channel must not silently follow a manual
  // change to another channel. A manifest may always state the actual unit.
  const axisUnits={tensile:{x:'xUnit',y:'yUnit'},thermal:{x:'temperatureUnit',y:'strainUnit'},creep:{x:'timeUnit',y:'strainUnit'}}[explicit.mode]||{};
  for(const [axis,unit] of Object.entries(axisUnits)) {
    if(explicit.columns?.[axis]&&explicit.columns[axis]!==inferred?.columns?.[axis]&&!explicit[unit]) delete patch[unit];
  }
  return {...patch,...explicit,columns:{...(inferred?.columns||{}),...(explicit?.columns||{})}};
}
function requireUnits(config,id) {
  const needed={tensile:['xUnit','yUnit'],thermal:['temperatureUnit','strainUnit'],creep:['timeUnit','strainUnit']}[config.mode];
  if(!needed) throw new Error(`${id}: unknown analysis mode ${config.mode}.`);
  for(const key of needed) if(!config[key]) throw new Error(`${id}: unresolved physical unit ${key}; specify config.${key} in the manifest after checking the instrument export.`);
  if(config.mode==='thermal'&&config.temperatureUnit!=='C') throw new Error(`${id}: temperatureUnit must be C; convert temperatures explicitly before analysis.`);
}
function svgCurve(result) {
  const c = result.curve;
  if (!c || !c.x?.length || !c.y?.length) return '';
  // Compute all-data bounds without spreading large arrays onto the JS stack.
  // Plot sampling is strictly a display optimization: the engine and JSON retain
  // every accepted row. Each bin keeps its y extrema in acquisition order.
  let xmin=Infinity, xmax=-Infinity, ymin=0, ymax=-Infinity, count=0;
  for (let i=0;i<c.x.length;i++) {
    const x=c.x[i], y=c.y[i];
    if (!finite(x)||!finite(y)) continue;
    if (x<xmin) xmin=x;
    if (x>xmax) xmax=x;
    if (y<ymin) ymin=y;
    if (y>ymax) ymax=y;
    count++;
  }
  if (!count) return '';
  const maxPoints=1600, points=[];
  if (count<=maxPoints) {
    for (let i=0;i<c.x.length;i++) if (finite(c.x[i])&&finite(c.y[i])) points.push([c.x[i],c.y[i]]);
  } else {
    const bins=Math.floor((maxPoints-2)/2);
    let sequence=0, bin=-1, low=null, high=null;
    const flush=()=>{
      if (!low) return;
      if (low.i===high.i) points.push([low.x,low.y]);
      else for (const p of low.i<high.i?[low,high]:[high,low]) points.push([p.x,p.y]);
    };
    for (let i=0;i<c.x.length;i++) {
      const x=c.x[i], y=c.y[i];
      if (!finite(x)||!finite(y)) continue;
      const index=sequence++;
      if (index===0) {points.push([x,y]);continue;}
      if (index===count-1) {flush();points.push([x,y]);continue;}
      const nextBin=Math.min(bins-1,Math.floor((index-1)*bins/(count-2)));
      const p={x,y,i:index};
      if (nextBin!==bin) {flush();bin=nextBin;low=p;high=p;}
      else {if(y<low.y) low=p;if(y>high.y) high=p;}
    }
  }
  const X = x=>55 + 570 * (x-xmin)/(xmax-xmin || 1), Y = y=>240-200*(y-ymin)/(ymax-ymin || 1);
  const d = points.map(([x,y],i)=>`${i?'L':'M'}${X(x).toFixed(2)},${Y(y).toFixed(2)}`).join(' ');
  let fit = '';
  if (result.fit?.x?.length) {
    const line = result.fit.x.map((x,i)=>`${i?'L':'M'}${X(x).toFixed(2)},${Y(result.fit.y[i]).toFixed(2)}`).join(' ');
    fit = `<path d="${line}" fill="none" stroke="#ee9b34" stroke-width="2" stroke-dasharray="6 4"/>`;
  }
  return `<svg viewBox="0 0 660 290" role="img" data-source-points="${count}" data-rendered-points="${points.length}" aria-label="${escape(result.id)} curve"><path d="M55,35 V240 H625" fill="none" stroke="#b0bfca"/><path d="${d}" fill="none" stroke="#168b80" stroke-width="2"/>${fit}<text x="340" y="278" text-anchor="middle">${escape(c.xLabel)}</text><text x="18" y="138" text-anchor="middle" transform="rotate(-90 18 138)">${escape(c.yLabel)}</text><text x="55" y="258">${escape(format(xmin))}</text><text x="625" y="258" text-anchor="end">${escape(format(xmax))}</text><text x="48" y="42" text-anchor="end">${escape(format(ymax))}</text><text x="48" y="240" text-anchor="end">${escape(format(ymin))}</text></svg>${count>points.length?`<p class="muted">Display reduced to ${points.length} points from ${count}; all accepted rows remain in the numerical analysis and JSON export.</p>`:''}`;
}
function table(records) {
  if (!records.length) return '<p>No supported estimates. At least two independent specimens per group are needed for inferential comparisons.</p>';
  const keys = [...new Set(records.flatMap(r=>Object.keys(r)))].filter(k=>k!=='values');
  return `<div class="scroll"><table><thead><tr>${keys.map(k=>`<th>${escape(k)}</th>`).join('')}</tr></thead><tbody>${records.map(r=>`<tr>${keys.map(k=>`<td>${escape(format(r[k]))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}
function htmlReport(report) {
  const metric = report.summaryMetric;
  return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BraidLab analysis report</title><style>body{margin:0;background:#f3f7fa;color:#142d3b;font:16px system-ui,sans-serif}main{max-width:1180px;margin:auto;padding:44px 24px}h1{font-size:38px;letter-spacing:-1px}h2{margin-top:40px}section{background:white;border:1px solid #d9e2e8;border-radius:14px;padding:24px;margin:20px 0}p{line-height:1.6}.badge{display:inline-block;padding:5px 10px;background:#fff0cb;border-radius:6px;font-weight:600}.muted{color:#547080}table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:left;padding:10px;border-bottom:1px solid #dbe5ec;white-space:nowrap}.scroll{overflow:auto}svg{width:100%;max-width:700px;background:#fafcfd;border-radius:8px}svg text{fill:#547080;font:12px system-ui}li{line-height:1.6}code{overflow-wrap:anywhere}.note{border-left:4px solid #e3a03c;padding-left:16px}</style><main><p class="muted">BRAIDLAB / RESEARCH WORKBENCH / v${escape(report.version)}</p><h1>Specimen analysis report</h1><p class="badge">${report.synthetic ? 'SYNTHETIC DEMONSTRATION DATA' : 'USER-SUPPLIED DATA · RESEARCH PROTOTYPE'}</p><p>Generated ${escape(report.generatedAt)}. ${report.results.length} specimens. Shared browser/CLI numerical engine.</p><p class="note">${report.synthetic ? 'These curves were generated for software testing. They are not measurements, published datasets or evidence about any material.' : 'Input data and material metadata were supplied by the operator. Results require review of calibration, specimen geometry, strain source and fit windows.'} No standards-compliance or service-life claim is made.</p><h2>Specimen metrics</h2>${table(report.results.map(r=>({id:r.id,mode:r.mode,group:r.group,...r.metrics,input:r.counts?.input,used:r.counts?.used,rejected:r.counts?.rejected}))) }<h2>Group summary: ${escape(metric)}</h2><p>Independent specimen estimates; 95% Student t intervals. A group with n = 1 has no inferential interval.</p>${table(report.groups)}<h2>Pairwise comparisons</h2><p>Welch t tests; two-sided p values; Holm correction over all displayed group pairs. Difference follows the engine's stated A minus B convention. Comparisons across distinct material conditions require scientific justification.</p>${table(report.comparisons)}${report.uncertainty.length?`<h2>Declared measurement uncertainty</h2><p>Propagation uses the operator's uncertainty budget. This is distinct from between-specimen confidence intervals; inspect budget assumptions and coverage factor.</p>${table(report.uncertainty.map(r=>flattenRecord(r)))}`:''}${report.retention?`<h2>Retention by matched braid angle</h2><p>Reference exposure: ${escape(report.baselineExposure)}. Ratios use independently sampled condition means at the same supplied angle; they are not paired measurements or proof of durability.</p>${table(report.retention.rows||report.retention)}${report.retention.warnings?.length?`<ul>${report.retention.warnings.map(w=>`<li>${escape(w)}</li>`).join('')}</ul>`:''}`:''}<h2>Curves and fit audit</h2>${report.results.map(r=>`<section><h3>${escape(r.id)}</h3><p>${escape(r.group)} · blue-green: measurement; orange dashed: regression.</p>${svgCurve(r)}<p>Fit interval: ${escape(r.config?.fitMin)} to ${escape(r.config?.fitMax)} (${r.mode==='tensile'?'% strain':r.mode==='thermal'?'°C':'h'}).</p>${r.warnings?.length?`<ul>${r.warnings.map(w=>`<li>${escape(typeof w==='string'?w:JSON.stringify(w))}</li>`).join('')}</ul>`:'<p>No automated warnings. This does not establish experimental validity.</p>'}<details><summary>Source provenance and settings</summary><pre><code>${escape(JSON.stringify({source:report.sources.find(s=>s.id===r.id),config:r.config},null,2))}</code></pre></details></section>`).join('')}<h2>Interpretation limits</h2><p>Tensile results use engineering stress and explicit strain windows. Energy is to the observed UTS, not fracture toughness. Thermal results are effective CTE over a selected branch and interval. Creep rates describe the observed fit interval; they do not predict time to failure. Rows are not independent replicates. Read docs/METHODS.md in the source package before using this prototype in a research workflow.</p></main></html>`;
}
function options(args) {
  const result = {};
  for (let i=0;i<args.length;i++) {
    if (!args[i].startsWith('--') || !args[i+1] || args[i+1].startsWith('--')) throw new Error(`Expected --option value; received ${args[i]}`);
    result[args[i].slice(2)] = args[++i];
  }
  return result;
}

async function main() {
  const [command,...rest] = process.argv.slice(2);
  if (!command || command==='help' || command==='--help') {
    console.log('BraidLab research prototype v1.1.0\n\nnode cli.mjs demo --mode tensile|thermal|creep --out ./results\nnode cli.mjs analyze --manifest ./manifest.json --out ./results [--metric uts_MPa] [--baseline 0]\nnode cli.mjs calibrate --file ./calibration.csv --raw raw_V --reference force_N --out ./calibration\n\nManifest: {"specimens":[{"file":"sample.csv","config":{...}}]}. Paths are relative to the manifest. Explicit settings override importer suggestions.\nNo dependencies or network access required.'); return;
  }
  const opts = options(rest);
  const allowed={demo:['mode','out','metric','baseline'],analyze:['manifest','out','metric','baseline'],calibrate:['file','raw','reference','out']}[command];
  if(!allowed) throw new Error(`Unknown command: ${command}`);
  for(const key of Object.keys(opts)) if(!allowed.includes(key)) throw new Error(`Unknown option --${key} for ${command}.`);
  const out = path.resolve(opts.out || 'results');
  if(command==='calibrate') {
    if(!opts.file||!opts.raw||!opts.reference) throw new Error('calibrate requires --file, --raw and --reference. Use a clean comma-separated calibration table.');
    const bytes=await readFile(path.resolve(opts.file));
    const parsed=parseCSV(bytes.toString('utf8'));
    const fit=fitCalibration(parsed.rows,{rawColumn:opts.raw,referenceColumn:opts.reference});
    const report={software:'BraidLab',version:'1.1.0',generatedAt:new Date().toISOString(),source:{file:opts.file,bytes:bytes.length,sha256:createHash('sha256').update(bytes).digest('hex')},columns:{raw:opts.raw,reference:opts.reference},calibration:fit};
    await mkdir(out,{recursive:true});
    await writeFile(path.join(out,'calibration.json'),JSON.stringify(report,null,2)+'\n');
    await writeFile(path.join(out,'calibration.csv'),toCSV([flattenRecord(fit)]));
    console.log(`Fitted reference = intercept + slope × raw. Review calibration.json, residuals, units and calibration range before applying coefficients. Results: ${out}`);
    return;
  }
  let entries;
  if (command==='demo') {
    const mode = opts.mode || 'tensile';
    const demo = createDemo(mode);
    const inputDir = path.join(out,'inputs');
    await mkdir(inputDir,{recursive:true});
    for (const entry of demo) await writeFile(path.join(inputDir,entry.filename),entry.text);
    await writeFile(path.join(inputDir,'manifest.json'),JSON.stringify({synthetic:true,specimens:demo.map(e=>({file:e.filename,config:e.config}))},null,2)+'\n');
    entries = demo.map(e=>({...e,file:e.filename,bytes:Buffer.from(e.text,'utf8')}));
  } else if (command==='analyze') {
    if (!opts.manifest) throw new Error('analyze requires --manifest');
    const manifestPath = path.resolve(opts.manifest);
    const data = JSON.parse(await readFile(manifestPath,'utf8'));
    const specimens = Array.isArray(data) ? data : data.specimens;
    if (!Array.isArray(specimens) || !specimens.length) throw new Error('Manifest must contain a nonempty specimens array.');
    entries = [];
    for (const e of specimens) {
      if (!e.file || !e.config) throw new Error('Each manifest specimen needs file and config.');
      const bytes = await readFile(path.resolve(path.dirname(manifestPath),e.file));
      entries.push({...e,bytes,text:bytes.toString('utf8')});
    }
  } else throw new Error(`Unknown command: ${command}`);
  const ids = new Set();
  for (const e of entries) { if (!e.config.id || ids.has(e.config.id)) throw new Error(`Specimen IDs must be nonempty and unique: ${e.config.id}`); ids.add(e.config.id); }
  const results = entries.map(e=>{
    const inspected=inspectInstrumentCSV(e.text,e.config.mode);
    const config=mergeSettings(inspected.configPatch,e.config);
    requireUnits(config,e.config.id);
    const result=analyzeSpecimen(inspected.rows,config);
    result.warnings=[...new Set([...(inspected.warnings||[]),...(result.warnings||[])])];
    result.importAudit={delimiter:inspected.delimiter,detected:inspected.detected,inferredSettings:inspected.configPatch,explicitSettings:e.config};
    return result;
  });
  const modes = [...new Set(results.map(r=>r.mode))];
  if (modes.length!==1) throw new Error('Use a separate manifest for each analysis mode.');
  const defaultMetric = {tensile:'modulus_GPa',thermal:'cte_ppm_K',creep:'secondaryRate_pct_h'}[modes[0]];
  const summaryMetric = opts.metric || defaultMetric;
  if (!results.some(r=>finite(r.metrics?.[summaryMetric]))) throw new Error(`No finite specimen values for metric ${summaryMetric}.`);
  const uncertainty=results.filter(r=>r.config?.uncertaintyBudget).map(r=>{
    if(r.mode!=='tensile') throw new Error(`${r.id}: uncertaintyBudget currently supports tensile analysis only.`);
    return {id:r.id,...propagateTensileUncertainty(r,r.config.uncertaintyBudget)};
  });
  let baselineExposure=null,retention=null;
  if(opts.baseline!==undefined) {
    baselineExposure=String(opts.baseline).trim();
    if(!baselineExposure) throw new Error('--baseline must be an explicit nonempty exposure label.');
    if(modes[0]!=='tensile'||!['modulus_GPa','uts_MPa'].includes(summaryMetric)) throw new Error('--baseline requires tensile analysis and modulus_GPa or uts_MPa (--metric).');
    retention=retentionByAngle(results,summaryMetric,baselineExposure);
  }
  const report = {software:'BraidLab',version:'1.1.0',generatedAt:new Date().toISOString(),synthetic:entries.every(e=>e.config.provenance?.kind==='synthetic'),summaryMetric,results,groups:summarizeGroups(results,summaryMetric),comparisons:compareGroups(results,summaryMetric),uncertainty,baselineExposure,retention,sources:entries.map(e=>({id:e.config.id,file:e.file,bytes:e.bytes.length,sha256:createHash('sha256').update(e.bytes).digest('hex'),provenance:e.config.provenance||{kind:'user-supplied'}}))};
  await mkdir(out,{recursive:true});
  await writeFile(path.join(out,'analysis.json'),JSON.stringify(report,null,2)+'\n');
  await writeFile(path.join(out,'specimens.csv'),toCSV(results.map(r=>({id:r.id,mode:r.mode,group:r.group,...r.metrics,input:r.counts?.input,used:r.counts?.used,rejected:r.counts?.rejected,warnings:(r.warnings||[]).map(w=>typeof w==='string'?w:JSON.stringify(w)).join(' | ')}))));
  await writeFile(path.join(out,'groups.csv'),toCSV(report.groups.map(({values,...r})=>r)));
  await writeFile(path.join(out,'comparisons.csv'),toCSV(report.comparisons));
  if(uncertainty.length) await writeFile(path.join(out,'uncertainty.csv'),toCSV(uncertainty.map(r=>flattenRecord(r))));
  if(retention) await writeFile(path.join(out,'retention_by_angle.csv'),toCSV((retention.rows||retention).map(r=>flattenRecord(r))));
  await writeFile(path.join(out,'report.html'),htmlReport(report));
  console.log(`Analyzed ${results.length} ${modes[0]} specimens. ${report.synthetic?'SYNTHETIC DATA. ':''}Results: ${out}\nOpen report.html; use analysis.json for the full fit and provenance audit.`);
}
main().catch(error=>{console.error(`BraidLab: ${error.message}`);process.exitCode=1;});
