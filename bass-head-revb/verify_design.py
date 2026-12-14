#!/usr/bin/env python3
"""Check exported KiCad connectivity and solve its actual analog netlist.

The AC engine is independent of the analytic transfer-function equations.
It models passives and opamps, not transistor noise, clipping, magnetics, mains,
or Class D switching. SPICE decks are provided for external reproducibility;
this script does not claim an installed SPICE engine was executed.
"""
from pathlib import Path
import json,re,xml.etree.ElementTree as ET
import numpy as np
from verify_eq import Circuit,response,hpf_response,db
BASE=Path(__file__).resolve().parent
OUT=BASE/'verification'

def value(s):
    m=re.match(r'\s*(\d+(?:\.\d+)?)([pnuMkR]?)',s)
    if not m:raise ValueError(s)
    return float(m[1])*{'':1,'p':1e-12,'n':1e-9,'u':1e-6,'M':1e6,'k':1e3,'R':1}[m[2]]

def read_netlist():
    xml=ET.parse(OUT/'Bass_Head_RevB.xml').getroot()
    nets={}
    for net in xml.findall('nets/net'):
        for node in net.findall('node'):nets[(node.attrib['ref'],node.attrib['pin'])]=net.attrib['name']
    comps={c.attrib['ref']:c.findtext('value') for c in xml.findall('components/comp')}
    return xml,nets,comps

def check_connectivity(nets,comps):
    expected=json.loads((OUT/'expected_pin_nets.json').read_text())
    failures=[]
    for p in expected:
        r,n,w=p['reference'],p['pin'],p['net'];got=nets.get((r,n))
        if r.startswith('#FLG'):continue # KiCad omits virtual flags from export.
        if w=='NC':
            if got is not None and not got.startswith('unconnected-'):failures.append([r,n,w,got])
        elif got!=w:failures.append([r,n,w,got])
    covered={(p['reference'],p['pin']) for p in expected}
    uncovered=[list(p) for p in nets if p not in covered]
    erc=json.loads((OUT/'ERC.json').read_text())
    violations=[v for s in erc.get('sheets',[]) for v in s.get('violations',[])]
    out={'checked_pins':sum(not p['reference'].startswith('#FLG') for p in expected),
         'virtual_power_flags':sum(p['reference'].startswith('#FLG') for p in expected),
         'component_count':len(comps),'mismatches':failures,
         'uncovered_exported_pins':uncovered,'erc_errors':sum(v['severity']=='error' for v in violations),
         'erc_warnings':sum(v['severity']=='warning' for v in violations),
         'erc_items':violations}
    (OUT/'connectivity_results.json').write_text(json.dumps(out,indent=2))
    assert not failures,failures
    assert not uncovered,uncovered
    assert out['erc_errors']==0,out['erc_items']
    return out

def make_actual(nets,comps,pad=False,gain=0,tight=False,eq=(.5,.5,.5),sweep=.5):
    c=Circuit();deck=[]
    def nn(ref,pin):
        n=nets[(ref,str(pin))]
        return '0' if n=='AGND' else n
    def r(name,a,b,v):
        if a==b:return
        c.r(a,b,v);deck.append(f'{name} {a} {b} {v:.12g}')
    def cap(name,a,b,v):
        if a==b:return
        c.c(a,b,v);deck.append(f'{name} {a} {b} {v:.12g}')
    for ref,val in comps.items():
        if not re.fullmatch(r'[RC]\d+',ref) or int(ref[1:])>=500:continue
        a,b=nn(ref,1),nn(ref,2)
        if any(n in ('+15V','-15V') for n in (a,b)):continue
        (r if ref[0]=='R' else cap)(ref,a,b,value(val))
    # Physical switch closure. Non-closed legs remain open, not shorted away.
    sw=[('SW101','5','6')] if pad else [('SW101','2','1')]
    if tight:sw += [('SW102','2','3'),('SW102','5','6')]
    for i,(ref,a,b) in enumerate(sw):r('RSW'+str(i),nn(ref,a),nn(ref,b),.001)
    r('RGain',nn('RV101',1),nn('RV101',3),max(gain*50000,.001))
    for ref,a in zip(['RV201','RV301','RV401'],eq):
        r(ref+'X',nn(ref,3),nn(ref,2),max(a*10000,.001))
        r(ref+'Y',nn(ref,2),nn(ref,1),max((1-a)*10000,.001))
    r('RV302A',nn('RV302',1),nn('RV302',3),max(sweep*10000,.001))
    r('RV302B',nn('RV302',4),nn('RV302',6),max(sweep*10000,.001))
    for i in range(101,108):
        ref='U'+str(i)
        for unit,p,m,o in [('A',3,2,1),('B',5,6,7)]:
            plus,minus,out=nn(ref,p),nn(ref,m),nn(ref,o)
            c.op(plus,minus,out)
            deck.append(f'E{ref}{unit} {out} 0 {plus} {minus} 1e8')
    c.v('JACK_TIP',1)
    deck.insert(0,'VINPUT JACK_TIP 0 AC 1')
    return c,deck

def analytic_input(freq,pad,gain):
    s=2j*np.pi*freq;rb=1/(1/1e6+1/332e3) if pad else 1e6
    rp=750e3 if pad else 0
    zc=1/(s*100e-9)
    zin=rp+rb+zc
    zrf=1/(1/zin+s*47e-12)
    front=zrf/(6810+zrf)*rb/zin
    zfb=(gain*50000)/(1+s*gain*50000*22e-12)
    return front*(1+zfb/6810)

def simulate(nets,comps):
    ff=np.geomspace(10,40000,150)
    cases=[('flat',False,0,False,(.5,.5,.5),.5),
           ('all_boost',False,0,False,(0,0,0),1),
           ('all_cut',False,0,True,(1,1,1),0),
           ('active_gain',True,1,False,(.5,.25,.75),.2)]
    results=[];curves={'frequency_Hz':ff}
    for name,pad,gain,tight,eq,sw in cases:
        c,deck=make_actual(nets,comps,pad,gain,tight,eq,sw)
        got=np.array([c.solve(f)['EQ_OUT'] for f in ff])
        expected=-analytic_input(ff,pad,gain)*hpf_response(ff,tight)
        for kind,a in zip(['bass','mid','treble'],eq):expected*=response(kind,ff,a,sw)
        error=float(np.max(np.abs(got/expected-1)))
        assert error<3e-5,(name,error)
        results.append({'case':name,'max_complex_relative_error':error,'frequencies':len(ff)})
        curves[name+'_dB']=db(got)
        text='Bass Head Rev B - '+name+' - ideal opamp linear AC export\n'
        text+='* Derived from the actual KiCad XML netlist. No measured THD/noise.\n'
        text+='\n'.join(deck)+'\n.ac dec 100 10 100k\n.print ac vm(EQ_OUT) vp(EQ_OUT)\n.end\n'
        (OUT/(name+'.cir')).write_text(text)
    np.savetxt(OUT/'integrated_ac_response.csv',np.column_stack(list(curves.values())),delimiter=',',header=','.join(curves),comments='')
    return {'engine':'complex modified nodal analysis of exported KiCad passives and ideal opamps',
            'cases':results,'spice_decks_generated_not_executed':True}

def engineering():
    rf=10000.;pot=10000.;bleed=1e6
    master=(pot*bleed/(pot+bleed))/(rf+pot*bleed/(pot+bleed))
    pa=10**(25.5/20)
    v500=np.sqrt(500*4)/pa
    sh=1/(1/1e6+1/332e3)
    data={'input_passive_ohm':1e6+6810,'input_active_ohm':750e3+sh+6810,
          'active_pad_relative_db':20*np.log10((sh/(750e3+sh+6810))/(1e6/(1e6+6810))),
          'gain_max_db':20*np.log10(1+50e3/6810),
          'peak_warning_Vpk':15*10000/(8660+10000),
          'master_max_gain':master,'pa_nominal_voltage_gain':pa,
          'pa_500W_input_Vrms':float(v500),
          'eq_500W_required_Vpk_at_full_master':float(v500*np.sqrt(2)/master*(47000+47)/47000),
          'speaker_500W_voltage_Vrms':float(np.sqrt(500*4)),
          'speaker_500W_current_Arms':float(np.sqrt(500/4)),
          'master_coupling_fc_Hz':1/(2*np.pi*4.7e-6*(47000+47)),
          'regulator_design_load_mA':150,'regulator_max_pass_loss_W':.15*(21-15),
          'regulator_min_preload_mA':15/2700*1000,'relay_nominal_mA':5/237*1000}
    return data

def main():
    _,nets,comps=read_netlist()
    a=check_connectivity(nets,comps)
    b=simulate(nets,comps)
    out={'connectivity':{k:v for k,v in a.items() if k!='erc_items'},'exported_netlist_AC':b,'calculated_values':engineering()}
    (OUT/'design_results.json').write_text(json.dumps(out,indent=2))
    print(json.dumps(out,indent=2))

if __name__=='__main__':main()
