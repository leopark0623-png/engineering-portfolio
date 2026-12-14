'use strict';
const $ = id => document.getElementById(id);
const samples = {
  drift:'reference,up_mA,down_mA\n0,4.008,3.9936\n62.5,8.0256,7.9904\n125,12.0512,11.9792\n187.5,16.0384,15.9936\n250,20.0176,20.0112',
  within:'reference,up_mA,down_mA\n0,4.0032,3.9984\n62.5,8.008,7.9968\n125,12.0096,11.9904\n187.5,16.0128,15.9952\n250,20.0048,20.0016'
};
const labels = {outside:'Outside',review:'Review',within:'Within'};
const directions = {up:'rising',down:'falling'};
let result;
const fmt = (n,plus=false) => {
  const v = Math.abs(n)<1e-12 ? 0 : n;
  return (plus && v>0?'+':'') + (v && Math.abs(v)<.0005 ? v.toExponential(2) : v.toFixed(3)) + '%';
};
const unit = n => Number(n.toPrecision(7)).toString();
function draw(){
  if (!result || $('plot').hidden) return;
  const {points,limit,guard,worst}=result;
  const w=$('chart').clientWidth, h=$('chart').clientHeight;
  if (w<100 || h<80) return;
  const left=60, right=w-18, top=28, bottom=h-47;
  const range = Math.max(limit + guard, Math.abs(worst.error))*1.22;
  const x=f=>left+f*(right-left), y=v=>top+(bottom-top)*(.5-v/(2*range));
  const line=(a,b,c,d,color,dash='')=>'<line x1="'+a+'" y1="'+b+'" x2="'+c+'" y2="'+d+'" stroke="'+color+'" stroke-dasharray="'+dash+'"/>';
  const text=(a,b,s,anchor='middle')=>'<text x="'+a+'" y="'+b+'" text-anchor="'+anchor+'">'+s+'</text>';
  let svg=text(0,13,'Error (% span)','start');
  const ticks=w<470 ? 2 : 4;
  for(let i=0;i<=ticks;i++){
    const pos=x(i/ticks);
    svg+=line(pos,top,pos,bottom,'#e2e9e8')+text(pos,bottom+18,100*i/ticks+'%');
  }
  svg+=text((left+right)/2,h-3,'Reference (% of range)');
  for(const sign of [-1,1]){
    const a=y(sign*(limit-guard)),b=y(sign*(limit+guard));
    svg+='<rect x="'+left+'" y="'+Math.min(a,b)+'" width="'+(right-left)+'" height="'+Math.abs(a-b)+'" fill="#e4a348" opacity=".15"/>';
    svg+=line(left,y(sign*limit),right,y(sign*limit),'#af661a','6 5');
  }
  for (let i=-2;i<=2;i++){
    const v=range*i/2;
    const label=Math.abs(v)>999 || (v && Math.abs(v)<.01) ? v.toExponential(1) : Number(v.toPrecision(2));
    svg+=line(left,y(v),right,y(v),i?'#d1dcda':'#92a6a4',i?'2 4':'')+text(left-9,y(v)+4,label,'end');
  }
  for (const dir of [0,1]) {
    const color=dir?'#4e57bd':'#007866';
    const xy=points.map(p=>[x(p.fraction),y(p.readings[dir].error)]);
    svg+='<polyline fill="none" stroke="'+color+'" stroke-width="2.6" stroke-linejoin="round" points="'+xy.map(p=>p.join(',')).join(' ')+'"/>';
    xy.forEach(([a,b],i)=>{
      const reading=points[i].readings[dir];
      const tip='<title>'+reading.ref+' · '+directions[reading.direction]+' · '+fmt(reading.error,true)+' · '+labels[reading.status]+'</title>';
      svg+='<g transform="translate('+a+','+b+')" fill="'+color+'" stroke="white" stroke-width="1.6">'+tip;
      if(reading.status==='outside') svg+='<circle r="9" stroke="#c04e20" stroke-width="1.8" fill="none"/>';
      svg+=dir?'<path d="M0 -6L6 0 0 6 -6 0Z"/>':'<circle r="5.3"/>';
      svg+='</g>';
    });
  }
  $('chart').innerHTML='<svg role="img" aria-label="Current error in percent of span for rising and falling sweeps. Values follow in the table." viewBox="0 0 '+w+' '+h+'">'+svg+'</svg>';
}
function invalid(message){
  result=null;
  $('validation').textContent=message;
  $('validation').hidden=false;
  $('plot').hidden=$('detail').hidden=$('export').disabled=true;
}
function refresh(){
  const args=Object.fromEntries(['low','high','limit','guard'].map(id=>[id,$(id).value]));
  try {result=LoopCheck.analyze($('data').value,args);}
  catch(err){invalid(err.message);return;}
  $('validation').hidden=true;
  $('plot').hidden=$('detail').hidden=$('export').disabled=false;
  const {points,counts,status,worst,span,zero,hysteresis,nonlinearity}=result;
  $('verdict').className=status;
  $('verdict').innerHTML='<b>'+labels[status]+(status==='review'?' required':' tolerance')+'</b>Peak at '+worst.ref+' on the '+directions[worst.direction]+' sweep ('+unit(worst.mA)+' mA, ideal '+unit(4+16*(worst.ref-result.low)/(result.high-result.low))+' mA).';
  $('peak').textContent=fmt(worst.error,true);
  $('hysteresis').textContent=fmt(hysteresis);
  $('span').textContent=fmt(span,true);
  $('zero').textContent=fmt(zero,true);
  $('total').textContent=counts.within+' within · '+counts.review+' to review · '+counts.outside+' outside';
  $('rows').innerHTML=points.map(p=>{
    const states=p.readings.map(r=>r.status);
    const state=states.includes('outside')?'outside':states.includes('review')?'review':'within';
    const cells=p.readings.map(r=>'<td>'+r.mA+'</td><td data-state="'+r.status+'">'+fmt(r.error,true)+'</td>').join('');
    return '<tr><td>'+p.ref+'</td><td>'+unit(p.ideal)+'</td>'+cells+'<td>'+fmt(p.hysteresis)+'</td><td><span class="'+state+'">'+labels[state]+'</span></td></tr>';
  }).join('');
  $('note').textContent='Endpoint nonlinearity '+fmt(nonlinearity)+'. The shaded bands show the specified allowance around each limit. Decisions use unrounded errors.';
  draw();
}
function sample(name){
  $('example').value=name;
  $('source').textContent='Synthetic example';
  $('low').value=0;$('high').value=250;$('limit').value=0.25;$('guard').value=0.015;
  $('data').value=samples[name]; refresh();
}
function custom(){
  $('source').textContent='Local data';
  $('example').value='custom';refresh();
}
$('method').onclick=()=>$('info').showModal();
$('reset').onclick=()=>sample('drift');
$('example').onchange=()=>sample($('example').value);
$('data').oninput=custom;
for (const id of ['low','high','limit','guard']) $(id).oninput=refresh;
$('import').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const f=$('file').files[0]; if (!f) return;
  $('file').value='';
  if(f.size>65536) return invalid('Please select a CSV smaller than 64 KiB. The earlier input has been retained.');
  try{$('data').value=await f.text();custom();}
  catch{invalid('Unable to read file. Select a valid CSV.');}
};
$('export').onclick=()=>{
  if(!result)return;
  const url=URL.createObjectURL(new Blob([LoopCheck.exportCsv(result)],{type:'text/csv'}));
  const a=document.createElement('a');a.href=url;a.download='loopcheck-results.csv';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
};
new ResizeObserver(draw).observe($('chart'));
sample('drift');
