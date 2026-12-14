"""Power-module interface, auxiliary rails and mute controller for Rev B.
Module pin numbers retain their manufacturer connector prefixes. The module
symbol is an electrical harness abstraction, not a physical PCB footprint.
"""

def _module_symbol(B):
    def pin(name,num,x,y,angle,typ='passive'):
        return (f'(pin {typ} line (at {x} {y} {angle}) (length 7.62) '
                f'(name "{name}" (effects (font (size 1.0 1.0)))) '
                f'(number "{num}" (effects (font (size 0.9 0.9)))))')
    def unit(n,title,left,right,halfheight=45.72):
        ps=[]
        for name,num,y,typ in left:ps.append(pin(name,num,-30.48,y,0,typ))
        for name,num,y,typ in right:ps.append(pin(name,num,30.48,y,180,typ))
        return (f'(symbol "NC500MP_04xx_{n}_1" '
                f'(rectangle (start -22.86 {halfheight}) (end 22.86 {-halfheight}) '
                '(stroke (width 0.254) (type default)) (fill (type background))) '
                f'(text "{title}" (at 0 {halfheight-4} 0) (effects (font (size 1.2 1.2)))) '
                +''.join(ps)+')')
    a=[('IN-','J4.1',30.48,'input'),('IN+','J4.2',20.32,'input'),('GND','J4.3',10.16,'power_in'),
       ('MUTE','J4.4',0,'input'),('CLIP','J4.5',-10.16,'open_collector'),('NTC','J4.8',-20.32,'passive')]
    b=[('UNUSED',f'J4.{n}',35.56-i*7.62,'no_connect') for i,n in enumerate([6,7,9,10,11,12,15,16])]
    b += [('MUTE','J4.13',-30.48,'input'),('GND','J4.14',-38.10,'power_in')]
    c=[('+VAUX','J6.1',25.4,'power_out'),('-VAUX','J6.2',15.24,'power_out'),('+5V STBY','J6.3',5.08,'power_out'),
       ('GND','J6.4',-5.08,'power_in'),('DC ERROR','J6.7',-15.24,'open_collector'),
       ('POWER GOOD','J6.8',-25.4,'open_collector'),('PS ENABLE','J6.9',-35.56,'input')]
    d=[('UNUSED',f'J6.{n}',20.32-i*20.32,'no_connect') for i,n in enumerate([5,6,10])]
    e=[]
    f=[('LS2-','J5.1',15.24,'passive'),('LS2+','J5.2',5.08,'output'),
       ('LS1-','J5.3',-5.08,'passive'),('LS1+','J5.4',-15.24,'output')]
    g=[('NEUTRAL','J3.1',5.08,'power_in'),('LINE','J3.2',-5.08,'power_in')]
    text='(symbol "NC500MP_04xx" (pin_names (offset 1.016)) (in_bom yes) (on_board yes) '
    text+='(property "Reference" "M" (at 0 0 0) (effects (font (size 1.27 1.27)))) '
    text+='(property "Value" "NC500MP_04xx" (at 0 0 0) (effects (font (size 1.27 1.27)))) '
    text+='(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) '
    text+='(property "Datasheet" "https://cdn.hypex.nl/media/27/e5/d9/1786438833/Hypex_NC500MP_04xx_R14.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) '
    text+=unit(1,'J4 / SIGNAL',a,b)+unit(2,'J6 / CONTROL',c,d)
    text+=unit(3,'J5 / SPEAKER',e,f,27.94)+unit(4,'J3 / AC',g,[],20.32)+')'
    B.USED['NC500MP_04xx']=B.parse(text)

def _fields(s,x,y):
    import re
    for name,dy in [('Reference',0),('Value',2.4)]:
        pat=r'(\(property "'+name+r'" "[^"\n]*" \(at )[^)]+(\))'
        s.items[-1]=re.sub(pat,lambda m:m.group(1)+f'{x} {y+dy} 0'+m.group(2),s.items[-1])

def build_power(B):
    _module_symbol(B)
    s=B.Sheet('07_Power_and_Rails','Power module and +/-15 V analog rails','8')
    s.text('M701 = one NC500MP 04xx module; four connector views below.',15,33,1.35,True)
    s.text('Factory buffered gain: 25.5 dB. 500 W / 4 ohm maximum; 100 W continuous at 25 C per manufacturer.',15,40,1.15)
    s.text('Symbol pin numbers are connector.pin. J7 is unused. Harness views are not footprint drawings.',15,46,1.05)
    m=s.part('BH','NC500MP_04xx','M701','NC500MP 04xx',65,109,unit=1,
             alias='NC500MP_04xx',desc='Hypex power amplifier with SMPS; factory buffered gain; one module, four connector views')
    s.terminals(m,{'J4.1':'PA_IN-','J4.2':'PA_IN+','J4.3':'AGND','J4.4':'PA_MUTE','J4.5':'PA_CLIP','J4.8':None})
    for n in [6,7,9,10,11,12,13,14,15,16]:s.terminal(m,f'J4.{n}',None)
    m=s.part('BH','NC500MP_04xx','M701','NC500MP 04xx',166,109,unit=2,alias='NC500MP_04xx')
    s.terminals(m,{'J6.1':'+20V_AUX','J6.2':'-20V_AUX','J6.3':'+5V_STBY','J6.4':'AGND',
                   'J6.7':'PA_DCERR_N','J6.8':'PA_PG_N','J6.9':'PA_ENABLE','J6.5':None,'J6.6':None,'J6.10':None})
    m=s.part('BH','NC500MP_04xx','M701','NC500MP 04xx',65,207,unit=3,alias='NC500MP_04xx')
    s.terminals(m,{'J5.1':None,'J5.2':None,'J5.3':'SPK-','J5.4':'SPK+'})
    m=s.part('BH','NC500MP_04xx','M701','NC500MP 04xx',166,207,unit=4,alias='NC500MP_04xx')
    s.terminals(m,{'J3.1':'AC_N','J3.2':'AC_L'})
    s.text('SPK+ -> speakON 1+; SPK- -> speakON 1-.',15,246,1.2)
    s.text('Use approved module harness; speaker return goes directly to J5.3.',15,252,1.05)
    s.text('Mains: approved switched/fused IEC assembly -> AC_L / AC_N.',15,258,1.1)
    s.text('PE bonds permanently to CHASSIS. No ground-lift in PE.',15,264,1.1,True)
    s.text('NC500MP built-in OC / DC / thermal protection; no speaker relay.',15,270,1.05)
    s.text('500 W maximum is time limited at 1 kHz, 1% THD; not measured head output.',15,276,1.05)
    s.text('AUX +/-19..21 V -> +/-15 V; design budget <=150 mA / rail',225,33,1.2,True)
    s.text('47 uF capacitors are aluminum electrolytic, 105 C.',225,40,1.05)
    s.text('Separate heatsinks: design >=1.1 W each; L7915 tab is -INPUT.',225,46,1.0,True)
    # Fuses represent the low-voltage branches only, not a complete mains safety circuit.
    for ref,x,src,dst in [('F701',265,'+20V_AUX','+20V_F'),('F702',365,'-20V_AUX','-20V_F')]:
        f=s.part('Device','Fuse',ref,'T250mA / 125VDC',x,62,angle=90,desc='Auxiliary branch fuse;125VDC or greater; qualify breaking capacity and inrush against available fault current')
        s.terminals(f,{'1':src,'2':dst})
    reg=s.part('Regulator_Linear','L7815','U702','L7815ACV',265,91,desc='TO220:1IN2GND3OUT; tabGND; separate heatsink')
    _fields(s,265,78)
    s.terminals(reg,{'1':'+20V_F','2':'AGND','3':'+15V'})
    reg=s.part('Regulator_Linear','L7915','U703','L7915ACV',365,91,desc='TO220:1GND2IN3OUT; tab negative input; separate insulated heatsink')
    _fields(s,384,80)
    s.terminals(reg,{'1':'AGND','2':'-20V_F','3':'-15V'})
    s.C('C701','47u / 35V Al',245,126,'+20V_F','AGND',angle=0,polar=True)
    s.C('C702','330n / 50V',286,126,'+20V_F','AGND',angle=0)
    s.C('C703','47u / 35V Al',345,126,'AGND','-20V_F',angle=0,polar=True)
    s.C('C704','100n / 50V',386,126,'AGND','-20V_F',angle=0)
    s.C('C705','47u / 25V Al',245,164,'+15V','AGND',angle=0,polar=True)
    s.C('C706','100n / 50V',286,164,'+15V','AGND',angle=0)
    s.C('C707','47u / 25V Al',345,164,'AGND','-15V',angle=0,polar=True)
    s.C('C708','100n / 50V',386,164,'AGND','-15V',angle=0)
    s.R('R701','2.7k / 0.25W',265,195,'+15V','AGND',footprint='Resistor_SMD:R_1206_3216Metric')
    s.R('R702','2.7k / 0.25W',365,195,'AGND','-15V',footprint='Resistor_SMD:R_1206_3216Metric')
    for ref,x,y,k,a in [('D701',265,221,'+20V_F','+15V'),('D702',365,221,'-15V','-20V_F'),
                         ('D703',265,247,'+15V','AGND'),('D704',365,247,'AGND','-15V')]:
        d=s.part('Device','D',ref,'1N4004',x,y,desc='Rail reverse polarity or regulator reverse discharge protection')
        _fields(s,x,y-10)
        s.terminals(d,{'1':k,'2':a})
    s.text('No large series R before regulators: AUX minimum is 19 V.',225,263,1.0)
    s.text('OUTPUT CONNECTIONS / MECHANICAL EARTH BONDS',15,284,1.15,True)
    # Panel connector numbering is preserved explicitly; no guessed PCB footprint.
    for alias,oldname,mapping in [('SPEAKON_PANEL','Conn_01x04',{'1':'1+','2':'1-','3':'2+','4':'2-'}),
                                  ('APPROVED_MAINS_ENTRY','Conn_01x03',{'1':'L','2':'N','3':'PE'})]:
        sym=B.symdef('Connector_Generic',oldname,alias=alias)
        for sub in sym:
            if not isinstance(sub,list) or sub[0]!='symbol':continue
            for pn in sub:
                if isinstance(pn,list) and pn[0]=='pin':
                    num=B.child(pn,'number');nm=B.child(pn,'name')
                    num[1]=mapping[str(num[1])];nm[1]=num[1]
    p=s.part('BH','SPEAKON_PANEL','J701','NL4MPXX',65,305,alias='SPEAKON_PANEL',footprint='',desc='Panel speakON;1+/1- in use;25Arms contacts; verify manufacturer harness')
    _fields(s,65,294)
    s.terminals(p,{'1+':'SPK+','1-':'SPK-','2+':None,'2-':None})
    p=s.part('BH','APPROVED_MAINS_ENTRY','J702','Approved entry assembly',166,305,alias='APPROVED_MAINS_ENTRY',footprint='',desc='Approved switched/fused mains entry assembly outputs L/N/PE; final fuse/inrush/mechanical integration to be qualified')
    _fields(s,170,293)
    s.terminals(p,{'L':'AC_L','N':'AC_N','PE':'PE'})
    n=s.part('Device','NetTie_2','NT701','Audio bond at module',237,290,footprint='',desc='Single planned AGND/chassis bond at module reference; existing conductive module mounting implements this bond rather than a second strap')
    _fields(s,237,280)
    s.terminals(n,{'1':'AGND','2':'CHASSIS'})
    n=s.part('Device','NetTie_2','NT702','Permanent PE stud',237,315,footprint='',desc='Mechanical protective-earth bolt/strap to enclosure; not a PCB net tie; never switched or fused; qualified mains assembly')
    _fields(s,237,304)
    s.terminals(n,{'1':'PE','2':'CHASSIS'})
    s.text('NT701: check module/mount continuity; do not add a duplicate bond.',15,316,1.0)
    # Flags identify harness-fed nets for ERC. These are annotation symbols, not BOM parts.
    for idx,net,x,y in [(701,'AC_L',199,238),(702,'AC_N',215,238),(703,'+20V_F',235,62),(704,'-20V_F',335,62),(705,'AGND',214,255)]:
        p=s.part('power','PWR_FLAG',f'#FLG{idx}','PWR_FLAG',x,y,show_value=False)
        s.terminal(p,'1',net,length=2.54)
        B.ALL_PARTS.pop(f'#FLG{idx}',None)

    s=B.Sheet('08_Mute_and_Control','Power sequencing, manual mute and status','9')
    s.text('Power-good is active LOW. Separate enable path keeps preamp alive while muted.',15,34,1.2,True)
    s.text('MUTE defaults HIGH; RUN_GATE must be actively driven to unmute and energize the small-signal relay.',15,41,1.15)
    # Enable is independent of the mute chain.
    s.R('R801','1.00k',48,64,'+5V_STBY','PA_ENABLE')
    s.R('R802','100k',48,90,'PA_ENABLE','AGND')
    s.text('Mains switch controls power. Audio MUTE leaves AUX on.',15,110,1.05)
    s.R('R803','10.0k',48,141,'+5V_STBY','PA_PG_N')
    gate=s.part('74xx','74HC14','U801','SN74HC14D',104,141,unit=1)
    s.terminals(gate,{'1':'PA_PG_N','2':'PG_OK'})
    s.R('R804','100k',164,141,'PG_OK','MUTE_DELAY')
    s.C('C801','22u / 16V low leak',164,180,'MUTE_DELAY','AGND',angle=0,polar=True,desc='Low-leakage aluminum electrolytic; RC nominal2.2s; timing not precision')
    d=s.part('Device','D_Schottky','D801','BAT54',105,180)
    _fields(s,105,169)
    s.terminals(d,{'1':'DELAY_RESET','2':'MUTE_DELAY'})
    s.R('R805','1.00k',48,180,'DELAY_RESET','PG_OK')
    gate=s.part('74xx','74HC14','U801','SN74HC14D',225,141,unit=2)
    s.terminals(gate,{'3':'MUTE_DELAY','4':'DELAY_INV'})
    gate=s.part('74xx','74HC14','U801','SN74HC14D',282,141,unit=3)
    s.terminals(gate,{'5':'DELAY_INV','6':'RUN_DELAY'})
    s.R('R806','4.70k',350,141,'RUN_DELAY','RUN_GATE')
    s.R('R807','100k',350,180,'RUN_GATE','AGND')
    # Immediate power-good failure clamp: G=PA_PG_N, S=AGND, D=RUN_GATE.
    q=s.part('Transistor_FET','2N7002','Q803','2N7002',282,184,desc='Immediate gate clamp on power-good failure')
    _fields(s,282,170)
    s.terminals(q,{'1':'PA_PG_N','2':'AGND','3':'RUN_GATE'})
    s.text('RC release about 1-3 s; verify timing across part tolerance.',15,210,1.1)
    s.text('Q803 immediately removes RUN if power-good fails.',15,216,1.1)
    # DPDT toggle grounds delay and gate concurrently in MUTE, open in RUN.
    s.R('R808','1.00k',52,244,'MUTE_DELAY','SW_DELAY')
    s.R('R809','100R',171,244,'RUN_GATE','SW_GATE')
    sw=s.part('Switch','SW_DPDT_x2','SW801','MUTE / RUN',106,248,unit=1,desc='DPDT maintained toggle; both upper throws are MUTE, other throws unconnected')
    _fields(s,106,232)
    s.terminals(sw,{'1':'SW_DELAY','2':'AGND','3':None})
    sw=s.part('Switch','SW_DPDT_x2','SW801','MUTE / RUN',225,248,unit=2)
    _fields(s,225,232)
    s.terminals(sw,{'4':'SW_GATE','5':'AGND','6':None})
    s.text('MUTE = both upper throws. RUN = both open throws.',15,272,1.05)
    # Positive sink transistor drivers. Relay diode lives with K601 on the output page.
    q=s.part('Transistor_FET','2N7002','Q801','2N7002',276,75,desc='Default-muted module interface; gate high pulls PA_MUTE low')
    _fields(s,276,60)
    s.terminals(q,{'1':'RUN_GATE','2':'AGND','3':'PA_MUTE'})
    s.R('R810','1.00k',221,64,'+5V_STBY','PA_MUTE')
    q=s.part('Transistor_FET','2N7002','Q802','2N7002',366,75,desc='Low-side coil driver for K601 5V signal relay, about21mA')
    _fields(s,366,60)
    s.terminals(q,{'1':'RUN_GATE','2':'AGND','3':'RELAY_LOW'})
    s.text('K601 coil + flyback diode on output sheet.',304,105,1.0)
    # Standby power unit / decoupling. Gates4-6 have defined logic inputs.
    p=s.part('74xx','74HC14','U801','SN74HC14D',272,244,unit=7,show_value=False)
    _fields(s,287,246)
    s.terminals(p,{'14':'+5V_STBY','7':'AGND'})
    s.C('C802','100n / 25V',315,233,'+5V_STBY','AGND',angle=0)
    s.C('C803','10u / 16V',351,233,'+5V_STBY','AGND',angle=0,polar=True)
    for unit,x,y,pin_in,pin_out in [(4,395,170,'9','8'),(5,395,196,'11','10'),(6,395,222,'13','12')]:
        g=s.part('74xx','74HC14','U801','SN74HC14D',x,y,unit=unit,show_value=False)
        s.terminals(g,{pin_in:'AGND',pin_out:None})
    # Status is kept simple; open-collector current remains a few mA.
    # Status components on unused upper-middle real estate.
    s.R('R811','1.50k',137,64,'+5V_STBY','CLIP_LED_A')
    d=s.part('Device','LED','D802','POWER CLIP amber',137,91,desc='Direct module clip pulse indication; not a limiter')
    s.terminals(d,{'1':'PA_CLIP','2':'CLIP_LED_A'})
    s.text('Clip LED reports module clipping; no automatic limiting.',112,111,1.0)

    # Latched DC fault status; rated sink limit is 100mA, this LED uses ~2mA.
    s.R('R812','1.50k',318,269,'+5V_STBY','FAULT_LED_A')
    d=s.part('Device','LED','D803','DC FAULT red',366,269,desc='Latched module DC error indication; about2mA open-collector load')
    _fields(s,366,257)
    s.terminals(d,{'1':'PA_DCERR_N','2':'FAULT_LED_A'})
