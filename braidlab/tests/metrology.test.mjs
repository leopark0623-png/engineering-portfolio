import test from 'node:test';
import assert from 'node:assert/strict';
import {fitCalibration,propagateTensileUncertainty,retentionByAngle} from '../dist/metrology.mjs';
import {parseCSV,analyzeSpecimen} from '../dist/engine.mjs';
import {createDemo} from '../dist/demo.mjs';

function near(actual,expected,tol=1e-10){assert.ok(Number.isFinite(actual),`Expected finite ${expected}, got ${actual}`);assert.ok(Math.abs(actual-expected)<=tol*Math.max(1,Math.abs(expected)),`${actual} differs from ${expected}`);}
const rows=(x,y)=>x.map((v,i)=>({raw:String(v),reference:String(y[i])}));
const calibration=rows([0,1,2,3,4],[3,5,7,9,11]);
const opts={rawColumn:'raw',referenceColumn:'reference'};
const tensile=(xUnit='mm',yUnit='N')=>({mode:'tensile',metrics:{modulus_GPa:10,modulusSE_GPa:.1},config:{xUnit,yUnit}});
const budgets={signalRel_pct:2,areaRel_pct:3,gaugeRel_pct:4,strainRel_pct:5};
function specimen(id,angle,exposure,group,E=10,other={}){return{id,angle,exposure,group,mode:'tensile',metrics:{modulus_GPa:E,uts_MPa:E*10},...other};}

test('calibration recovers known gain and offset with no invented uncertainty',()=>{
 const r=fitCalibration(calibration,opts);near(r.gain,2);near(r.offset,3);near(r.r2,1);near(r.slopeSE,0);near(r.residualSD,0);assert.equal(r.n,5);assert.equal(r.rejected,0);assert.ok(r.warnings.length);
});
test('calibration supports a verified negative sensor polarity',()=>{
 const r=fitCalibration(rows([0,1,2,3],[4,2,0,-2]),opts);near(r.gain,-2);near(r.offset,4);assert.ok(r.warnings.some(w=>/negative/i.test(w)));
});
test('noisy calibration slope, intercept, SE and residual SD match independent OLS values',()=>{
 const x=[0,25,50,75,100],y=[0,310,595,900,1210];
 const r=fitCalibration(rows(x,y),opts);near(r.gain,12.04);near(r.offset,1);near(r.r2,.9998123993025667);near(r.slopeSE,.09521904571393175);near(r.residualSD,7.52772652709081);
});
test('invalid calibration pairs are excluded, never converted to zero',()=>{
 const r=fitCalibration([...calibration,{raw:'',reference:'100'},{raw:'1',reference:' '},{raw:'NaN',reference:'3'},{raw:'1V',reference:'3'},null,{raw:Infinity,reference:4}],opts);
 assert.equal(r.rejected,6);assert.equal(r.n,5);near(r.gain,2);near(r.offset,3);assert.ok(r.warnings.some(w=>/6 calibration row/.test(w)));
});
test('calibration rejects insufficient valid pairs and repeated raw levels',()=>{
 assert.throws(()=>fitCalibration(rows([1,2],[3,5]),opts));assert.throws(()=>fitCalibration(rows([1,1,1],[3,5,7]),opts));assert.throws(()=>fitCalibration(rows([1,1,2],[3,3,5]),opts));
});
test('zero calibration gain is unusable and rejected',()=>{assert.throws(()=>fitCalibration(rows([1,2,3],[5,5,5]),opts));});
test('calibration rejects missing columns and self-reference',()=>{
 assert.throws(()=>fitCalibration(calibration,{rawColumn:'missing',referenceColumn:'reference'}));assert.throws(()=>fitCalibration(calibration,{rawColumn:'raw',referenceColumn:'raw'}));assert.throws(()=>fitCalibration(calibration,{}));
});

test('force and extension inputs include all five independent uncertainty terms',()=>{
 const r=propagateTensileUncertainty(tensile(),budgets);assert.equal(r.available,true);near(r.relativeCombined_pct,Math.sqrt(55));near(r.standardUncertainty_GPa,Math.sqrt(55)/10);near(r.expandedUncertainty_GPa,Math.sqrt(55)/5);assert.equal(r.coverageFactor,2);assert.equal(r.components.filter(c=>c.included).length,5);
});
test('direct stress and strain exclude area and gauge geometry uncertainty',()=>{
 const r=propagateTensileUncertainty(tensile('percent','MPa'),budgets);near(r.relativeCombined_pct,Math.sqrt(30));assert.equal(r.components.find(c=>c.key==='areaRel_pct').included,false);assert.equal(r.components.find(c=>c.key==='gaugeRel_pct').included,false);assert.ok(r.warnings.some(w=>/Area uncertainty is excluded/.test(w)));assert.ok(r.warnings.some(w=>/Gauge-length uncertainty is excluded/.test(w)));
});
test('force with direct strain includes area but excludes gauge',()=>{const r=propagateTensileUncertainty(tensile('microstrain','kN'),budgets);near(r.relativeCombined_pct,Math.sqrt(39));});
test('direct stress with displacement includes gauge but excludes area',()=>{const r=propagateTensileUncertainty(tensile('mm','GPa'),budgets);near(r.relativeCombined_pct,Math.sqrt(46));});
test('missing budgets are explicitly zero assumptions and regression SE remains included',()=>{
 const r=propagateTensileUncertainty(tensile(),{});near(r.relativeCombined_pct,1);near(r.standardUncertainty_GPa,.1);assert.ok(r.warnings.some(w=>/Unspecified components were assigned zero/.test(w)));assert.ok(r.warnings.some(w=>/covariance/.test(w)));
});
test('negative or nonfinite uncertainty inputs are rejected',()=>{
 for(const bad of [-1,NaN,Infinity,'wrong','5 percent'])assert.throws(()=>propagateTensileUncertainty(tensile(),{signalRel_pct:bad}));
});
test('unavailable regression SE is not treated as exact zero',()=>{
 for(const bad of [null,undefined,NaN,-1]){const s=tensile();s.metrics.modulusSE_GPa=bad;const r=propagateTensileUncertainty(s,budgets);assert.equal(r.available,false);assert.equal(r.standardUncertainty_GPa,null);}
});
test('nonpositive modulus, unknown units and other experiment modes return unavailable',()=>{
 for(const s of [{...tensile(),mode:'thermal'},{...tensile(),metrics:{modulus_GPa:0,modulusSE_GPa:0}},{...tensile(),config:{xUnit:'V',yUnit:'N'}}]){const r=propagateTensileUncertainty(s,budgets);assert.equal(r.available,false);assert.equal(r.expandedUncertainty_GPa,null);}
});
test('high uncertainty warns that first-order RSS may be inadequate',()=>{const r=propagateTensileUncertainty(tensile(),{signalRel_pct:30});assert.ok(r.warnings.some(w=>/exceeds 10%/.test(w)));});

test('retention uses same-angle control mean with unequal specimen counts',()=>{
 const data=[specimen('c1',35,'0 cycles','Control35',10),specimen('c2',35,'0 cycles','Control35',14),specimen('t1',35,'10 cycles','Treated35',6),specimen('t2',35,'10 cycles','Treated35',9),specimen('t3',35,'10 cycles','Treated35',12),specimen('c3',55,'0 cycles','Control55',100),specimen('t4',55,'10 cycles','Treated55',80)];
 const rr=retentionByAngle(data,'modulus_GPa','0 cycles'),r=rr.find(r=>r.group==='Treated35');assert.equal(r.available,true);near(r.mean,9);near(r.controlMean,12);near(r.retention_pct,75);near(r.deltaPct,-25);assert.equal(r.n,3);assert.equal(r.nControl,2);near(rr.find(r=>r.group==='Treated55').retention_pct,80);
});
test('exposure matching normalizes case and whitespace without fuzzy matching',()=>{
 const data=[specimen('c',35,'  ZERO   cycles  ','Control',10),specimen('t',35,'10 cycles','Treated',8)];const r=retentionByAngle(data,'modulus_GPa','zero cycles').find(r=>r.group==='Treated');near(r.retention_pct,80);const wrong=retentionByAngle(data,'modulus_GPa','0 cycles').find(r=>r.group==='Treated');assert.equal(wrong.available,false);assert.equal(wrong.controlMean,null);
});
test('missing or nonfinite angles do not match a control or become zero',()=>{
 const data=[specimen('c',0,'0','C',10),...['',undefined,null,'?',Infinity].map((a,i)=>specimen('t'+i,a,'1','T'+i,8))];
 const rr=retentionByAngle(data,'modulus_GPa','0');for(const r of rr.filter(r=>r.group.startsWith('T'))){assert.equal(r.available,false);assert.equal(r.retention_pct,null);assert.equal(r.angle,null);}
});
test('a control at a different angle is never substituted',()=>{
 const r=retentionByAngle([specimen('c',35,'0','C',10),specimen('t',55,'1','T',8)],'modulus_GPa','0').find(r=>r.group==='T');assert.equal(r.available,false);assert.equal(r.nControl,0);
});
test('distinct baseline groups at the same angle are ambiguous and not pooled',()=>{
 const rr=retentionByAngle([specimen('c1',35,'0','C1',10),specimen('c2',35,'0','C2',20),specimen('t',35,'1','T',8)],'modulus_GPa','0');const r=rr.find(r=>r.group==='T');assert.equal(r.available,false);assert.equal(r.controlMean,null);assert.ok(r.warnings.some(w=>/Multiple distinct baseline groups/.test(w)));
});
test('distinct treatment groups sharing angle and exposure are not pooled',()=>{
 const rr=retentionByAngle([specimen('c',35,'0','C',10),specimen('t1',35,'1','T1',8),specimen('t2',35,'1','T2',6)],'modulus_GPa','0');near(rr.find(r=>r.group==='T1').retention_pct,80);near(rr.find(r=>r.group==='T2').retention_pct,60);
});
test('nonpositive or near-zero baseline means produce no ratio',()=>{
 for(const c of [0,-10,1e-15]){const r=retentionByAngle([specimen('c',35,'0','C',c),specimen('t',35,'1','T',8)],'modulus_GPa','0').find(r=>r.group==='T');assert.equal(r.available,false);assert.equal(r.retention_pct,null);}
});
test('invalid property observations do not become specimens and negative treatments are unsupported',()=>{
 const rr=retentionByAngle([specimen('c',35,'0','C',10),specimen('t1',35,'1','T',8),specimen('bad',35,'1','T',NaN),specimen('negative',35,'2','N',-1)],'modulus_GPa','0');assert.equal(rr.find(r=>r.group==='T').n,1);assert.equal(rr.find(r=>r.group==='N').available,false);
});
test('baseline identity is labeled descriptive and singleton ratios carry a warning',()=>{
 const rr=retentionByAngle([specimen('c',35,'0','C',10),specimen('t',35,'1','T',8)],'uts_MPa','0');near(rr.find(r=>r.group==='C').retention_pct,100);assert.ok(rr.find(r=>r.group==='C').warnings.some(w=>/own mean/.test(w)));assert.ok(rr.find(r=>r.group==='T').warnings.some(w=>/fewer than two/.test(w)));
});
test('unsupported CTE retention, missing baseline and non-array data are rejected',()=>{
 assert.throws(()=>retentionByAngle([],'cte_ppm_K','0'));assert.throws(()=>retentionByAngle([],'modulus_GPa',''));assert.throws(()=>retentionByAngle(null,'modulus_GPa','0'));
});
test('metrology outputs serialize without nonfinite numerical values',()=>{
 const all=[fitCalibration(calibration,opts),propagateTensileUncertainty(tensile(),budgets),retentionByAngle([specimen('c',35,'0','C',10),specimen('t',35,'1','T',8)],'modulus_GPa','0')];
 const walk=v=>{if(typeof v==='number')assert.ok(Number.isFinite(v));else if(v&&typeof v==='object')Object.values(v).forEach(walk);};walk(all);assert.ok(JSON.parse(JSON.stringify(all)));
});


test('numeric zero baseline and numeric exposures retain their labels',()=>{
 const r=retentionByAngle([specimen('c',35,0,'Control',10),specimen('t',35,10,'Treatment',8)],'modulus_GPa',0).find(r=>r.group==='Treatment');
 assert.equal(r.available,true);assert.equal(r.exposure,'10');assert.equal(r.baselineExposure,'0');near(r.retention_pct,80);
});

test('actual synthetic tensile demo integrates with analysis and same-angle retention',()=>{
 const samples=createDemo('tensile').map(d=>analyzeSpecimen(parseCSV(d.text).rows,d.config));
 const rr=retentionByAngle(samples,'modulus_GPa',0);
 assert.equal(rr.length,6);
 for(const angle of [35,45,55]){
  const control=rr.find(r=>r.angle===angle&&r.exposure==='0');
  const treated=rr.find(r=>r.angle===angle&&r.exposure==='10');
  assert.ok(control?.available);assert.ok(treated?.available);near(control.retention_pct,100);
  assert.equal(treated.n,3);assert.equal(treated.nControl,3);
  assert.ok(treated.retention_pct>75&&treated.retention_pct<90,'Synthetic83% target plus specimen noise should remain in a plausible range');
  const baselineSamples=samples.filter(r=>r.angle===angle&&r.exposure===0),treatmentSamples=samples.filter(r=>r.angle===angle&&r.exposure===10);
  const average=xs=>xs.reduce((s,r)=>s+r.metrics.modulus_GPa,0)/xs.length;
  near(treated.retention_pct,average(treatmentSamples)/average(baselineSamples)*100);
 }
});


test('retention never borrows a same-angle baseline from a different material series',()=>{
 const data=[specimen('c',35,0,'Control',10,{config:{comparisonSeries:'Carbon epoxy'}}),specimen('t',35,10,'Treatment',8,{config:{comparisonSeries:'Kevlar epoxy'}})];
 const r=retentionByAngle(data,'modulus_GPa',0).find(r=>r.group==='Treatment');
 assert.equal(r.comparisonSeries,'Kevlar epoxy');assert.equal(r.available,false);assert.equal(r.nControl,0);assert.equal(r.retention_pct,null);
});

test('separate same-angle controls are matched within each comparison series',()=>{
 const data=[specimen('ca',35,0,'Control',10,{config:{comparisonSeries:'A'}}),specimen('ta',35,10,'Treatment',8,{config:{comparisonSeries:'A'}}),specimen('cb',35,0,'Control',100,{config:{comparisonSeries:'B'}}),specimen('tb',35,10,'Treatment',60,{config:{comparisonSeries:'B'}})];
 const rr=retentionByAngle(data,'modulus_GPa',0);assert.equal(rr.length,4);
 near(rr.find(r=>r.group==='Treatment'&&r.comparisonSeries==='A').retention_pct,80);
 near(rr.find(r=>r.group==='Treatment'&&r.comparisonSeries==='B').retention_pct,60);
});

test('unspecified comparison series remains explicit and warns about material comparability',()=>{
 const r=retentionByAngle([specimen('c',35,0,'Control',10),specimen('t',35,10,'Treatment',8)],'modulus_GPa',0).find(r=>r.group==='Treatment');
 assert.equal(r.comparisonSeries,'Unspecified series');near(r.retention_pct,80);assert.ok(r.warnings.some(w=>/angle alone does not establish comparable fiber/.test(w)));
});
