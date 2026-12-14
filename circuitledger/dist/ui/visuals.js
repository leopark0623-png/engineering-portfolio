export const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
export const finite = value => typeof value === 'number' && Number.isFinite(value);
export function number(value, digits = 1) { return finite(value) ? new Intl.NumberFormat('en-CA', { maximumFractionDigits: digits, minimumFractionDigits: digits }).format(value) : '—'; }
export function integer(value) { return finite(value) ? new Intl.NumberFormat('en-CA', {maximumFractionDigits:0}).format(value) : '—'; }
export function money(value, digits = 2) { return finite(value) ? new Intl.NumberFormat('en-CA', {style:'currency',currency:'CAD',maximumFractionDigits:digits,minimumFractionDigits:digits}).format(value) : '—'; }
export function compactMoney(value) { if(!finite(value)) return '—'; return Math.abs(value)>=10000 ? `${value<0?'−':''}$${number(Math.abs(value)/1000,1)}k` : money(value,0); }
export function ohms(value) { if(!finite(value)) return '—'; if(value >= 1e6) return `${number(value/1e6,2).replace(/\.00$/,'')} MΩ`; if(value>=1000) return `${number(value/1000,2).replace(/\.00$/,'')} kΩ`; return `${number(value,0)} Ω`; }
export function frequency(value) { if(!finite(value))return '—'; return value >= 1000 ? `${number(value/1000,2)} kHz` : `${number(value,1)} Hz`; }
export const colors = ['#386bed','#70a2f7','#e8a04c','#8b7bd5','#9ac5bc','#a3b1ca'];
const paths = {
 overview:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
 circuit:'<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4m6-4v4M9 18v4m6-4v4M2 9h4m-4 6h4m12-6h4m-4 6h4"/><path d="M9 12h6m-3-3v6"/>',
 bom:'<path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 12 9 5 9-5M3 16l9 5 9-5"/>',
 compare:'<path d="M4 19V9m8 10V4m8 15v-7M2 21h20"/><path d="m3 5 4-3m10 4 4-3"/>',
 report:'<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6Z"/><path d="M14 2v6h6M8 12h8m-8 4h8"/>',
 save:'<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h12l4 4v12a2 2 0 0 1-2 2Z"/><path d="M7 3v6h10V3M7 21v-8h10v8"/>',
 download:'<path d="M12 3v12m-4-4 4 4 4-4M4 16v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4"/>',
 upload:'<path d="M12 16V4m-4 4 4-4 4 4M4 16v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4"/>',
 check:'<path d="m5 12 4 4L19 6"/>',x:'<path d="m6 6 12 12M6 18 18 6"/>',
 info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7h.01"/>',
 alert:'<path d="m10.3 3.7-8 14a2 2 0 0 0 1.7 3h16a2 2 0 0 0 1.7-3l-8-14a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4m0 4h.01"/>',
 shield:'<path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3Z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
 local:'<rect x="3" y="3" width="18" height="14" rx="2"/><path d="M8 21h8m-4-4v4m-5-11 3 3 6-6"/>',
 dollar:'<path d="M12 2v20m5-16H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>',
 box:'<path d="m12 3 9 5v10l-9 4-9-4V8l9-5Z"/><path d="m3 8 9 5 9-5M12 13v9M7.5 5.5l9 5"/>',
 target:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
 flask:'<path d="M9 3h6m-5 0v6l-6 10a1 1 0 0 0 1 2h14a1 1 0 0 0 1-2L14 9V3M7 15h10"/>',
 plus:'<path d="M12 5v14M5 12h14"/>',reset:'<path d="M3 10a9 9 0 1 1 2 8M3 4v6h6"/>',
 external:'<path d="M15 3h6v6m0-6L10 14M10 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-5"/>',
 menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',trash:'<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/>',
 edit:'<path d="m16 3 5 5-12 12-6 1 1-6L16 3ZM13 6l5 5"/>',
 print:'<path d="M6 9V3h12v6M6 17H4a2 2 0 0 1-2-2v-4a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-2M6 14h12v8H6zM18 12h.01"/>',
 table:'<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 9v12M3 15h18"/>',
 chart:'<path d="M3 3v18h18M6 15l4-5 4 3 6-8"/>',
 bolt:'<path d="m13 2-9 12h7l-1 8 10-13h-7l1-7Z"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 code:'<path d="m8 7-5 5 5 5m8-10 5 5-5 5M14 3l-4 18"/>',
 book:'<path d="M12 5C9 2 4 3 2 4v16c3-2 7-2 10 0 3-2 7-2 10 0V4c-3-1-7-2-10 1Zm0 0v15"/>',
 lock:'<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V6a4 4 0 0 1 8 0v4M12 14v3"/>',
 pin:'<path d="M5 5h14M7 5v6l-3 4h16l-3-4V5M12 15v7"/>',
 briefcase:'<rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V3h8v4M3 12l9 3 9-3M10 14v3h4v-3"/>'
};
export function icon(name, classes='') { return `<svg class="icon ${esc(classes)}" aria-hidden="true" viewBox="0 0 24 24">${paths[name] || paths.info}</svg>`; }
export function logo() { return '<svg viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="10" fill="#2c62ed"/><path d="M11 11v9h10v10M11 20h18v-9" stroke="white" stroke-width="2.5" fill="none" stroke-linejoin="round"/><circle cx="11" cy="11" r="2.3" fill="white"/><circle cx="29" cy="11" r="2.3" fill="white"/><circle cx="21" cy="30" r="2.3" fill="white"/></svg>'; }
export function schematic(d, a, compact=false) {
 return `<svg class="schematic" viewBox="0 0 590 235" role="img" aria-label="Loaded resistor-divider sensing circuit with a shunt capacitor. ${esc(number(d.vinMax,1))} volts maximum input, ${esc(number(a.voutMax,3))} volts nominal-divider output at maximum input.">
 <defs><pattern id="schematic-grid" x="0" y="0" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".6" fill="#dbe5f5"/></pattern></defs><rect x="0" y="0" width="590" height="235" fill="url(#schematic-grid)"/>
 <text x="31" y="30" class="tag">INPUT</text><text x="31" y="51" class="reading">${esc(number(d.vinMax,1))} V max</text>
 <path class="wire" d="M50 85h55m62 0h67m58 0h55m0 0h147M50 85v36m0 36v43h452M347 85v24m0 47v44M418 85v36m0 20v60M502 115v86"/>
 <circle class="component" cx="50" cy="139" r="18"/><path class="wire" d="M43 133h14m-7-7v14m-7 7h14"/>
 <rect class="component" x="105" y="78" width="62" height="14" rx="1"/><text x="136" y="64" text-anchor="middle" class="small-text">Rs ${esc(ohms(d.sourceResistance))}</text>
 <rect class="component" x="234" y="77" width="58" height="16" rx="1"/><text x="263" y="49" text-anchor="middle" class="part">R1</text><text x="263" y="66" text-anchor="middle">${esc(ohms(d.rTop))}</text>
 <rect class="component" x="339" y="109" width="16" height="47" rx="1"/><text x="327" y="129" text-anchor="end" class="part">R2</text><text x="327" y="147" text-anchor="end">${esc(ohms(d.rBottom))}</text>
 <path class="wire" d="M405 122h26m-26 18h26"/><text x="436" y="127" class="part">C</text><text x="436" y="145">${esc(number(d.capNf,0))} nF</text>
 <rect class="adc" x="478" y="60" width="88" height="55" rx="7"/><text x="522" y="81" text-anchor="middle" class="part">ADC</text><text x="522" y="100" text-anchor="middle" class="small-text">${esc(integer(d.adcBits))}-bit · ${esc(number(d.adcVref,1))} V</text>
 <circle class="node" cx="347" cy="85" r="4"/><circle class="node" cx="418" cy="85" r="3"/><text x="399" y="43" text-anchor="middle" class="reading">${esc(number(a.voutMax,3))} V</text><text x="399" y="61" text-anchor="middle" class="tag">AT MAX INPUT</text>
 <path class="wire" d="M275 200v12m-13 0h26m-22 5h18m-14 5h10"/>
 <text x="53" y="222" class="small-text">ADC load: ${esc(ohms(d.loadResistance))}</text><text x="567" y="222" text-anchor="end" class="small-text">${esc(compact?'Ideal passive model':'Capacitor in parallel with R2 and ADC load')}</text>
 </svg>`;
}
function pointPath(points) { return points.map((p,i)=>`${i?'L':'M'}${p[0].toFixed(2)},${p[1].toFixed(2)}`).join(' '); }
export function lineChart(data, options={}) {
 const {xKey='x',yKey='y',xLog=false,yLabel='',xLabel='',color='#386bed',yFormat=v=>number(v,1),xFormat=v=>number(v,0),height=230,area=true,reference=null}=options;
 const clean=data.filter(p=>finite(p[xKey])&&finite(p[yKey])&&(!xLog||p[xKey]>0));
 if(!clean.length) return '<div class="empty-state empty-compact">No finite data to display.</div>';
 const W=620,H=height,L=60,R=24,T=22,B=42,plotW=W-L-R,plotH=H-T-B;
 const xv=clean.map(p=>xLog?Math.log10(p[xKey]):p[xKey]),yv=clean.map(p=>p[yKey]);
 let xmin=Math.min(...xv),xmax=Math.max(...xv),ymin=Math.min(...yv),ymax=Math.max(...yv);
 if(reference&&finite(reference.value)){ymin=Math.min(ymin,reference.value);ymax=Math.max(ymax,reference.value);}
 if(xmax===xmin)xmax=xmin+1;
 if(ymax===ymin){ymin-=Math.max(1,Math.abs(ymin)*.1);ymax+=Math.max(1,Math.abs(ymax)*.1);}
 const pad=(ymax-ymin)*.08;ymin-=pad;ymax+=pad;
 const sx=x=>L+(x-xmin)/(xmax-xmin)*plotW, sy=y=>T+(ymax-y)/(ymax-ymin)*plotH;
 const points=clean.map((p,i)=>[sx(xv[i]),sy(p[yKey])]);let grid='';
 for(let i=0;i<=4;i++){const y=ymin+(ymax-ymin)*i/4;grid+=`<line class="grid-line" x1="${L}" y1="${sy(y)}" x2="${W-R}" y2="${sy(y)}"/><text x="${L-10}" y="${sy(y)+4}" text-anchor="end">${esc(yFormat(y))}</text>`;}
 for(let i=0;i<=4;i++){const x=xmin+(xmax-xmin)*i/4;grid+=`<text x="${sx(x)}" y="${H-19}" text-anchor="middle">${esc(xFormat(xLog?10**x:x))}</text>`;}
 const path=pointPath(points);const id=`gradient-${Math.random().toString(36).slice(2,9)}`;
 let ref='';if(reference&&finite(reference.value)){ref=`<line x1="${L}" x2="${W-R}" y1="${sy(reference.value)}" y2="${sy(reference.value)}" stroke="${reference.color||'#e4a14e'}" stroke-dasharray="6 5"/><text x="${W-R}" y="${sy(reference.value)-6}" text-anchor="end" style="fill:#a57b3b;font-size:11px">${esc(reference.label)}</text>`;}
 return `<svg class="chart-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(`${yLabel} by ${xLabel}`)}"><title>${esc(`${yLabel} by ${xLabel}`)}</title><defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${color}" stop-opacity=".16"/><stop offset="1" stop-color="${color}" stop-opacity=".015"/></linearGradient></defs>${grid}${area?`<path d="${path} L${points.at(-1)[0]},${H-B} L${points[0][0]},${H-B} Z" fill="url(#${id})"/>`:''}${ref}<path d="${path}" stroke="${color}" fill="none" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/><text x="${L}" y="12" class="axis-label">${esc(yLabel)}</text><text x="${W-R}" y="${H-1}" text-anchor="end" class="axis-label">${esc(xLabel)}</text></svg>`;
}
export function histogramChart(result,limit) {
 const bins=result.histogram; if(!bins.length)return '';
 const W=620,H=220,L=52,R=20,T=22,B=39,pw=W-L-R,ph=H-T-B;
 const lo=Math.min(...bins.map(b=>b.low)),hi=Math.max(...bins.map(b=>b.high));
 const range=(hi-lo)||.001;const xMin=lo-range*.05,xMax=hi+range*.05;
 const sx=x=>L+(x-xMin)/(xMax-xMin)*pw;const maxCount=Math.max(1,...bins.map(b=>b.count));const sy=y=>T+ph*(1-y/maxCount);
 let grid='';for(let i=0;i<=4;i++){let c=maxCount*i/4;grid+=`<line class="grid-line" x1="${L}" x2="${W-R}" y1="${sy(c)}" y2="${sy(c)}"/><text x="${L-10}" y="${sy(c)+4}" text-anchor="end">${esc(integer(c))}</text>`;}
 for(let i=0;i<=4;i++){const x=lo+range*i/4;grid+=`<text x="${sx(x)}" y="${H-18}" text-anchor="middle">${esc(number(x,3))}</text>`;}
 const bars=bins.map(b=>`<rect x="${sx(b.low)+1}" y="${sy(b.count)}" width="${Math.max(.5,sx(b.high)-sx(b.low)-2)}" height="${H-B-sy(b.count)}" rx="2" fill="${b.high>limit?'#e5a04b':'#759cfa'}"><title>${esc(number(b.low,4))}–${esc(number(b.high,4))} V: ${b.count} samples</title></rect>`).join('');
 const threshold=limit>=xMin&&limit<=xMax?`<line x1="${sx(limit)}" x2="${sx(limit)}" y1="${T}" y2="${H-B}" stroke="#c06b39" stroke-width="1.5" stroke-dasharray="5 4"/><text x="${sx(limit)-5}" y="15" text-anchor="end">ADC limit</text>`:'';
 return `<svg class="chart-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Distribution of modeled divider output voltage across ${result.samples} component tolerance samples"><title>Component-tolerance samples at maximum input</title>${grid}${bars}${threshold}<text x="${L}" y="12" class="axis-label">Samples</text><text x="${W-R}" y="${H-1}" text-anchor="end" class="axis-label">Output voltage (V)</text></svg>`;
}
export function costDonut(items,total) {
 const clean=items.filter(v=>finite(v.value)&&v.value>0);const sum=clean.reduce((a,v)=>a+v.value,0);let off=0;
 const arcs=sum?clean.map((v,i)=>{let len=v.value/sum*100;const out=`<circle cx="75" cy="75" r="59" fill="none" stroke="${colors[i%colors.length]}" stroke-width="16" pathLength="100" stroke-dasharray="${Math.max(0,len-.8)} ${100-Math.max(0,len-.8)}" stroke-dashoffset="${-off}"/>`;off+=len;return out;}).join(''):'';
 return `<div class="donut-row"><div class="donut-visual"><svg viewBox="0 0 150 150" role="img" aria-label="Production cost per saleable unit: ${esc(money(total))}"><circle cx="75" cy="75" r="59" fill="none" stroke="#eef2f8" stroke-width="16"/>${arcs}</svg><div class="donut-center"><span>Production cost</span><strong>${esc(money(total))}</strong><span>per saleable unit</span></div></div><div class="donut-legend">${clean.map((v,i)=>`<div><span><i style="background:${colors[i%colors.length]}"></i>${esc(v.label)}</span><strong>${esc(money(v.value))}</strong></div>`).join('')||`<span class="small muted">${total===null?'No saleable units; per-unit cost is undefined.':'No positive production costs.'}</span>`}</div></div>`;
}
export function sensitivityBars(rows) {
 if(!rows.length)return '';
 const max=Math.max(1,...rows.flatMap(r=>[Math.abs(r.lowProfit-r.baseProfit),Math.abs(r.highProfit-r.baseProfit)]));
 return rows.map(r=>{const a=r.lowProfit-r.baseProfit,b=r.highProfit-r.baseProfit;const low=Math.min(a,b),high=Math.max(a,b);const left=50+Math.min(0,low)/max*46,right=50+Math.max(0,high)/max*46;
 return `<div class="sensitivity-row"><div class="sensitivity-label">${esc(r.factor)}<small>${esc(r.lowLabel)} / ${esc(r.highLabel)}</small></div><div class="sensitivity-range" aria-hidden="true">${low<0?`<i class="loss" style="left:${left}%;width:${50-left}%"></i>`:''}${high>0?`<i style="left:50%;width:${right-50}%"></i>`:''}</div><div class="sensitivity-values"><strong>${esc(compactMoney(Math.min(r.lowProfit,r.highProfit)))}–${esc(compactMoney(Math.max(r.lowProfit,r.highProfit)))}</strong>scenario result</div></div>`;
 }).join('');
}
