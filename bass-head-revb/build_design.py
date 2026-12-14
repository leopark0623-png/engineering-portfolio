#!/usr/bin/env python3
"""Generate the editable Bass Head Rev B engineering schematics.

Uses KiCad's installed open symbol libraries, embeds fully resolved symbols, and
exports a local project library. Does not generate a PCB or fabrication files.
"""
from pathlib import Path
import re, json, math, copy, uuid, csv

BASE=Path(__file__).resolve().parent
OUT=BASE/'kicad'; OUT.mkdir(exist_ok=True)
NS=uuid.UUID('d3d0be54-89c5-4bae-aac8-de499c180c40')
def uid(s):return str(uuid.uuid5(NS,str(s)))
ROOT_ID=uid('Bass_Head_RevB')
def q(s):return json.dumps(str(s),ensure_ascii=False)
class Atom(str):pass
def parse(s):
    toks=re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s)
    stack=[]; result=None
    for t in toks:
        if t=='(':
            a=[]
            if stack:stack[-1].append(a)
            stack.append(a)
        elif t==')':result=stack.pop()
        else:stack[-1].append(json.loads(t) if t.startswith('"') else Atom(t))
    return result
def ser(a):
    if isinstance(a,list):return '('+' '.join(ser(x) for x in a)+')'
    if re.fullmatch(r'[+-]?\d+(?:\.\d+)?',str(a)):return str(a)
    # Quoting atoms is accepted for string positions, but not keywords.
    return q(a)
def dump(a):
    if not isinstance(a,list):return str(a) if isinstance(a,Atom) else q(a)
    out=[]
    for i,x in enumerate(a):
        if isinstance(x,list):out.append(dump(x))
        elif i==0 or isinstance(x,Atom):out.append(str(x))
        else:out.append(q(x))
    return '('+' '.join(out)+')'
def child(a,k):return next((x for x in a[1:] if isinstance(x,list) and x[0]==k),None)
def props(a):return {x[1]:x for x in a[1:] if isinstance(x,list) and x[0]=='property'}
LIBCACHE={}; USED={}
def getlib(lib,name):
    if lib not in LIBCACHE:
        p=parse(Path('/usr/share/kicad/symbols',lib+'.kicad_sym').read_text())
        LIBCACHE[lib]={x[1]:x for x in p if isinstance(x,list) and x[0]=='symbol'}
    x=copy.deepcopy(LIBCACHE[lib][name]); ext=child(x,'extends')
    if ext:
        parent=getlib(lib,ext[1]); old=parent[1]; parent[1]=name
        for a in parent:
            if isinstance(a,list) and a[0]=='symbol':a[1]=a[1].replace(old+'_',name+'_',1)
        pp=props(parent)
        for k,v in props(x).items():
            if k in pp:parent.remove(pp[k])
            parent.append(v)
        return parent
    return x
def symdef(lib,name,alias=None):
    alias=alias or name
    if alias not in USED:
        x=getlib(lib,name);old=x[1];x[1]=alias
        for a in x:
            if isinstance(a,list) and a[0]=='symbol':a[1]=a[1].replace(old+'_',alias+'_',1)
        USED[alias]=x
    return USED[alias]
def pins_for(s,unit):
    r={}
    for a in s:
        if not isinstance(a,list) or a[0]!='symbol':continue
        m=re.search(r'_(\d+)_(\d+)$',a[1])
        if not m or int(m[1]) not in (0,unit) or int(m[2]) not in (0,1):continue
        for p in a:
            if isinstance(p,list) and p[0]=='pin':
                at=child(p,'at');n=child(p,'number')[1]
                r[n]=(float(at[1]),float(at[2]),float(at[3]),p[1])
    return r

ALL_PARTS={}; EXPECTED={}; SHEETS=[]
class Sheet:
    def __init__(self,name,title,page):
        self.name=name;self.title=title;self.page=page;self.id=uid(name);self.sheetid=uid('sheet:'+name)
        self.items=[];self.aliases=set();self.count=0;self.symbols=[]
        self.text(title,15,16,2.5,True)
        self.text('BASS HEAD 500 | REV B | Circuit design - prototype validation pending',15,23,1.25)
        SHEETS.append(self)
    def uuid(self):self.count+=1;return uid(self.name+str(self.count))
    def text(self,t,x,y,size=1.35,bold=False):
        self.items.append(f'(text {q(t)} (at {x} {y} 0) (effects (font (size {size} {size})'+(' (bold yes)' if bold else '')+f') (justify left top)) (uuid {q(self.uuid())}))')
    def line(self,a,b):
        if a==b:return
        self.items.append(f'(wire (pts (xy {a[0]:.4f} {a[1]:.4f}) (xy {b[0]:.4f} {b[1]:.4f})) (stroke (width 0) (type default)) (uuid {q(self.uuid())}))')
    def route(self,*points):
        for a,b in zip(points,points[1:]):self.line(a,b)
    def dot(self,p):self.items.append(f'(junction (at {p[0]:.4f} {p[1]:.4f}) (diameter 0) (color 0 0 0 0) (uuid {q(self.uuid())}))')
    def label(self,net,p,angle=0):
        self.items.append(f'(global_label {q(net)} (shape passive) (at {p[0]:.4f} {p[1]:.4f} {angle}) (effects (font (size 1.05 1.05)) (justify '+('right' if angle==180 else 'left')+f')) (uuid {q(self.uuid())}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {p[0]} {p[1]} {angle}) (effects (font (size 1 1)) (hide yes))))')
    def nc(self,p):self.items.append(f'(no_connect (at {p[0]:.4f} {p[1]:.4f}) (uuid {q(self.uuid())}))')
    def part(self,lib,name,ref,value,x,y,angle=0,unit=1,alias=None,footprint=None,desc='',show_value=True):
        x=round(round(x/1.27)*1.27,4);y=round(round(y/1.27)*1.27,4)
        s=symdef(lib,name,alias);alias=s[1];self.aliases.add(alias);ident=self.uuid()
        fp=footprint if footprint is not None else props(s).get('Footprint',['','',''])[2]
        p={};theta=math.radians(angle)
        for pin,(a,b,ang,typ) in pins_for(s,unit).items():
            p[pin]=(round(x+a*math.cos(theta)-b*math.sin(theta),4),round(y-a*math.sin(theta)-b*math.cos(theta),4))
        if ref not in ALL_PARTS:
            ALL_PARTS[ref]={'Reference':ref,'Value':value,'Footprint':fp,'Description':desc,'Sheet':self.page,'Symbol':alias}
        identpath=f'/{ROOT_ID}/{self.sheetid}'
        dx=0;dy=-8.0 if name.startswith(('OPA','LM393','74')) else -6.0
        if name.startswith(('R','C','D')) and angle==0:dx=7.5;dy=-1.8
        if name=='R_Potentiometer':dx=-12;dy=-6.2
        reftext=ref
        self.items.append(f'(symbol (lib_id "BH:{alias}") (at {x} {y} {angle}) (unit {unit}) (in_bom yes) (on_board yes) (dnp no) (uuid {q(ident)})'
          f'(property "Reference" {q(reftext)} (at {x+dx} {y+dy} {angle}) (effects (font (size 1.2 1.2))))'
          f'(property "Value" {q(value)} (at {x+dx} {y+dy+2.4} {angle}) (effects (font (size 1.05 1.05))'+('' if show_value else '(hide yes)')+'))'
          f'(property "Footprint" {q(fp)} (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))'
          f'(property "Datasheet" {q(props(s).get("Datasheet",["","",""])[2])} (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))'
          +''.join(f'(pin {q(n)} (uuid {q(uid(ident+n))}))' for n in p)
          +f'(instances (project "Bass_Head_RevB" (path {q(identpath)} (reference {q(ref)}) (unit {unit})))) )')
        obj={'ref':ref,'unit':unit,'pins':p,'name':name,'alias':alias,'xy':(x,y)};self.symbols.append(obj);return obj
    def terminal(self,obj,pin,net,direction=None,length=6.35):
        length=round(round(length/1.27)*1.27,4)
        pin=str(pin);p=obj['pins'][pin];x,y=p
        if net is None:self.nc(p);EXPECTED[(obj['ref'],pin)]='NC';return p
        if direction is None:
            cx,cy=obj['xy'];direction='left' if x<cx else ('right' if x>cx else ('up' if y<cy else 'down'))
        dx,dy={'left':(-length,0),'right':(length,0),'up':(0,-length),'down':(0,length)}[direction]
        end=(x+dx,y+dy);self.line(p,end);self.label(net,end,180 if direction=='left' else 0)
        key=(obj['ref'],pin)
        if key in EXPECTED and EXPECTED[key]!=net:raise ValueError((key,EXPECTED[key],net))
        EXPECTED[key]=net;return end
    def terminals(self,obj,nets):
        for pin,net in nets.items():self.terminal(obj,pin,net)
        return obj
    def expect(self,obj,pin,net):
        EXPECTED[(obj['ref'],str(pin))]=net
        return obj['pins'][str(pin)]
    def connect(self,net,*ports,path=None,label=False):
        pp=[self.expect(o,p,net) for o,p in ports]
        if path is None:
            for p in pp[1:]:self.route(pp[0],(p[0],pp[0][1]),p)
        else:self.route(*path)
        if label:self.label(net,pp[0])
        return pp
    def R(self,ref,value,x,y,n1,n2,angle=90,desc='1% metal film; 0.25 W',footprint='Resistor_SMD:R_0805_2012Metric'):
        p=self.part('Device','R',ref,value,x,y,angle,footprint=footprint,desc=desc);return self.terminals(p,{'1':n1,'2':n2})
    def C(self,ref,value,x,y,n1,n2,angle=90,polar=False,desc='Film or C0G as specified; rating per value'):
        p=self.part('Device','C_Polarized' if polar else 'C',ref,value,x,y,angle,desc=desc);return self.terminals(p,{'1':n1,'2':n2})
    def amp(self,ref,unit,x,y,plus,minus,out):
        p=self.part('Amplifier_Operational','OPA1656ID',ref,'OPA1656ID',x,y,unit=unit)
        return self.terminals(p,dict(zip(['3','2','1'] if unit==1 else ['5','6','7'],[plus,minus,out])))
    def buffer(self,ref,unit,x,y,src,out):
        p=self.part('Amplifier_Operational','OPA1656ID',ref,'OPA1656ID',x,y,unit=unit)
        x,y=p['xy']
        pp,mp,op=['3','2','1'] if unit==1 else ['5','6','7']
        self.terminal(p,pp,src)
        m=self.expect(p,mp,out);o=self.expect(p,op,out)
        self.route(m,(x-12.7,m[1]),(x-12.7,y+12.7),(x+12.7,y+12.7),(x+12.7,y),o)
        self.line((x+12.7,y),(x+20.32,y));self.label(out,(x+20.32,y));self.dot((x+12.7,y))
        return p
    def power(self,ref,x,y):
        p=self.part('Amplifier_Operational','OPA1656ID',ref,'OPA1656ID',x,y,unit=3,show_value=False)
        self.terminals(p,{'8':'+15V','4':'-15V'})
    def save(self):
        lib=[]
        for n in sorted(self.aliases):
            s=copy.deepcopy(USED[n]);s[1]='BH:'+n;lib.append(dump(s))
        header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {q(self.id)}) (paper "User" 420 330) (title_block (title {q(self.title)}) (date "2026-12-09") (rev "B") (company "Bass Head 500") (comment 1 "Engineering schematic; hardware validation pending")) (lib_symbols '+''.join(lib)+')'
        footer=f'(sheet_instances (path "/" (page {q(self.page)}))) (embedded_fonts no))'
        (OUT/(self.name+'.kicad_sch')).write_text(header+'\n'+'\n'.join(self.items)+'\n'+footer)

def finalize():
    for sh in SHEETS:sh.save()
    root=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {q(ROOT_ID)}) (paper "User" 420 330) (title_block (title "BASS HEAD 500 - Rev B") (date "2026-12-09") (rev "B")) (lib_symbols)'
    texts=[('BASS HEAD 500',18,18,4),('Analog preamplifier + NC500MP Class D module',18,28,2),('Editable circuit design | 4 ohm minimum cabinet | prototype validation pending',18,36,1.6),('Module rating: 500 W / 4 ohm and 270 W / 8 ohm at 1 kHz, 1% THD; duration is thermally limited.',18,44,1.3),('No PCB, Gerber, assembled amplifier, measured THD+N or safety approval is supplied.',18,51,1.3)]
    for t,x,y,sz in texts:root+=f'(text {q(t)} (at {x} {y} 0) (effects (font (size {sz} {sz})) (justify left top)) (uuid {q(uid(t))}))'
    summaries=[('01  INPUT + HPF','1 Mohm; PAD 0 / -12 dB','Gain 0..18.4 dB; HPF 25 / 40 Hz'),
               ('02  BASS','Reciprocal +/-10 dB shelf','Full-control midpoint about 79 Hz'),
               ('03  MID','Sweep about 144..1487 Hz','State-variable filter; +/-10 dB'),
               ('04  TREBLE','Reciprocal +/-10 dB shelf','About 4 kHz midpoint; phase restored'),
               ('05  HEADROOM','Four analog peak windows','Warning threshold about +/-8.04 Vpk'),
               ('06  MASTER + DI','Isolated PRE / POST mic-level DI','Master-independent; relay input mute'),
               ('07  POWER + RAILS','NC500MP module / 4 ohm minimum','+/-15 V analog supply; 150 mA budget'),
               ('08  MUTE + CONTROL','Power-good sequenced release','Immediate manual mute; clip / fault LEDs')]
    for i,sh in enumerate(SHEETS):
        x=20+(i%3)*128;y=70+(i//3)*50
        root+=f'(sheet (at {x} {y}) (size 118 35) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0)) (uuid {q(sh.sheetid)}) (property "Sheetname" {q(sh.title)} (at {x} {y-2} 0) (effects (font (size 1.3 1.3)) (justify left bottom))) (property "Sheetfile" {q(sh.name+".kicad_sch")} (at {x} {y+36} 0) (effects (font (size 1.2 1.2)) (justify left top))) (instances (project "Bass_Head_RevB" (path {q("/"+ROOT_ID)} (page {q(sh.page)})))))'
        if i<len(summaries):
            for k,t in enumerate(summaries[i]):
                sz=1.8 if k==0 else 1.4
                root+=f'(text {q(t)} (at {x+6} {y+7+k*7} 0) (effects (font (size {sz} {sz})) (justify left top)) (uuid {q(uid(t))}))'
    for t,x,y,sz in [('Reading the drawings',20,232,1.8),('Identical named labels are electrically connected across all sheets.',20,242,1.4),('The power module is a purchased assembly. Its internal Class D and mains circuits are not redesigned here.',20,250,1.3),('Capacitor and control footprints are intentionally left open where mechanical selection is still required.',20,258,1.3)]:
        root+=f'(text {q(t)} (at {x} {y} 0) (effects (font (size {sz} {sz})) (justify left top)) (uuid {q(uid(t))}))'
    root+='(sheet_instances (path "/" (page "1"))) (embedded_fonts no))'
    (OUT/'Bass_Head_RevB.kicad_sch').write_text(root)
    (OUT/'BH.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor")\n'+'\n'.join(dump(s) for s in USED.values())+'\n)')
    (OUT/'sym-lib-table').write_text('(sym_lib_table (lib (name "BH")(type "KiCad")(uri "${KIPRJMOD}/BH.kicad_sym")(options "")(descr "Embedded resolved symbols for Bass Head Rev B")))')
    (OUT/'Bass_Head_RevB.kicad_pro').write_text(json.dumps({'meta':{'filename':'Bass_Head_RevB.kicad_pro','version':1}},indent=2))
    cats=sorted({p['Footprint'].split(':')[0] for p in ALL_PARTS.values() if ':' in p['Footprint']})
    (OUT/'fp-lib-table').write_text('(fp_lib_table\n'+'\n'.join(f'(lib (name {q(c)})(type "KiCad")(uri "${{KICAD10_FOOTPRINT_DIR}}/{c}.pretty")(options "")(descr "KiCad standard library"))' for c in cats)+')')
    with (BASE/'BOM.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=['Reference','Value','Footprint','Description','Sheet','Symbol']);w.writeheader();w.writerows(ALL_PARTS.values())
    (BASE/'verification'/'expected_pin_nets.json').write_text(json.dumps([{'reference':r,'pin':p,'net':n} for (r,p),n in EXPECTED.items()],indent=2))

if __name__=='__main__':
    from circuit_pages import build_pages
    build_pages(__import__(__name__))
    finalize()
