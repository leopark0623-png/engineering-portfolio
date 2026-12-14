'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {fixture} = require('../tests/fixture');
const {nodes:n}=fixture(802);
const plot=n.chart.innerHTML.replace('<svg ','<svg x="34" y="100" width="802" height="280" ');
const label=(x,y,t,size=15,c='#476665',w=400)=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+w+'" fill="'+c+'">'+t+'</text>';
const metrics=['Peak error','Hysteresis','Zero error','Span error'].map((labelText,i)=>{
  const x=34+210*i;
  return label(x,425,labelText,16)+label(x,462,n[['peak','hysteresis','zero','span'][i]].textContent,28,'#112f32',600);
}).join('');
const output='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 876 500" width="876" height="500" font-family="Arial, sans-serif">'+
'<title>LoopCheck synthetic midpoint drift · 0–250 kPa</title>'+
'<rect width="876" height="500" rx="12" fill="#fff" stroke="#d7e5e3"/>'+
'<rect width="876" height="76" rx="12" fill="#112f32"/><rect width="876" height="18" y="58" fill="#112f32"/>'+
label(32,46,'LoopCheck',25,'#77ebd0',700)+label(195,45,'Synthetic data  /  0–250 kPa',17,'#effaf6')+
'<circle cx="559" cy="39" r="6" fill="#55dcc7"/>'+label(573,45,'Rising',16,'#ffffff')+
'<path d="M651 32l7 7-7 7-7-7z" fill="#a5adff"/>'+label(667,45,'Falling',16,'#ffffff')+
'<path d="M741 39h22" stroke="#fbb870" stroke-dasharray="6 3" stroke-width="2"/>'+label(770,45,'±0.25%',16,'#ffffff')+
'<g font-size="14" fill="#456463">'+plot+'</g><path d="M32 395H844" stroke="#dce5e3"/>'+metrics+'</svg>\n';
fs.writeFileSync(path.join(__dirname,'../preview.svg'),output);
