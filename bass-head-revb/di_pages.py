"""Master attenuation, impedance-balanced power feed and transformer DI page."""
import copy
import re


def _install_custom(B):
    # G6K-2P-Y pin mapping verified against Omron K106-E1 bottom view:
    # coil 1 positive, 8 negative; pole A 3 common / 2 NC / 4 NO;
    # pole B 6 common / 7 NC / 5 NO. Drawing is a schematic, not a footprint.
    name = 'G6K_2P_Y_5V_Split'
    sections = []
    for unit, com, nc, no in [(1,3,2,4),(2,6,7,5)]:
        sections.append(f'''(symbol "{name}_{unit}_1"
          (polyline (pts (xy -2.54 0) (xy 2.0 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))
          (circle (center -2.54 0) (radius 0.4) (stroke (width 0.2) (type default)) (fill (type none)))
          (circle (center 2.54 2.54) (radius 0.4) (stroke (width 0.2) (type default)) (fill (type none)))
          (circle (center 2.54 -2.54) (radius 0.4) (stroke (width 0.2) (type default)) (fill (type none)))
          (pin passive line (at -7.62 0 0) (length 5.08) (name "COM" (effects (font (size 1 1)))) (number "{com}" (effects (font (size 1.1 1.1)))))
          (pin passive line (at 7.62 2.54 180) (length 5.08) (name "NC" (effects (font (size 1 1)))) (number "{nc}" (effects (font (size 1.1 1.1)))))
          (pin passive line (at 7.62 -2.54 180) (length 5.08) (name "NO" (effects (font (size 1 1)))) (number "{no}" (effects (font (size 1.1 1.1)))))
        )''')
    sections.append(f'''(symbol "{name}_3_1"
       (rectangle (start -3.81 2.54) (end 3.81 -2.54) (stroke (width 0.254) (type default)) (fill (type none)))
       (polyline (pts (xy -2.54 -2.54) (xy 2.54 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))
       (pin passive line (at -7.62 0 0) (length 3.81) (name "+" (effects (font (size 1 1)))) (number "1" (effects (font (size 1.1 1.1)))))
       (pin passive line (at 7.62 0 180) (length 3.81) (name "-" (effects (font (size 1 1)))) (number "8" (effects (font (size 1.1 1.1)))))
    )''')
    B.USED[name] = B.parse(f'''(symbol "{name}"
      (pin_names (offset 0) (hide yes)) (in_bom yes) (on_board yes)
      (property "Reference" "K" (at 0 6 0) (effects (font (size 1.27 1.27))))
      (property "Value" "G6K-2P-Y DC5" (at 0 4 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "Relay_THT:Relay_DPDT_Omron_G6K-2P-Y" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "https://components.omron.com/sites/default/files/datasheet_pdf/K106-E1.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      {''.join(sections)} )''')

    # Preserve a real transformer coil symbol; add the separate shield pins and
    # the unconnected physical pin. All winding pins are renumbered to Jensen.
    t = B.getlib('Device', 'Transformer_Audio')
    t[1] = 'JT_DB_EPC'
    mapping = {'0':'7','1':'5','2':'8','3':'4','4':'1'}
    for sec in t:
        if not isinstance(sec,list) or sec[0] != 'symbol': continue
        sec[1] = sec[1].replace('Transformer_Audio_', 'JT_DB_EPC_', 1)
        for p in sec:
            if not isinstance(p,list) or p[0] != 'pin': continue
            num = B.child(p,'number')
            num[1] = mapping[num[1]]
            p[1] = B.Atom('passive')
    ps=B.props(t)
    ps['Value'][2]='JT-DB-EPC'
    ps['Datasheet'][2]='https://www.jensen-transformers.com/wp-content/uploads/2014/08/jt-db-epc.pdf'
    ps['Description'][2]='12:1 nominal DI transformer; separate Faraday shields; physical footprint verification required'
    unit=next(x for x in t if isinstance(x,list) and x[0]=='symbol' and x[1]=='JT_DB_EPC_1_1')
    for num, pname, x, y, angle, length in [('6','PRIMARY_SHIELD',-5.08,-15.24,90,7.62),('3','SECONDARY_SHIELD',5.08,-15.24,90,7.62),('2','NC',10.16,0,180,2.54)]:
        unit.append(B.parse(f'''(pin passive line (at {x} {y} {angle}) (length {length})
            (name "{pname}" (effects (font (size 1 1)))) (number "{num}" (effects (font (size 1.1 1.1)))))'''))
    B.USED['JT_DB_EPC']=t


def _fields(sheet, x, ref_y, val_y):
    """Relocate the just-added symbol's property text, without changing pins."""
    item=sheet.items[-1]
    item=re.sub(r'(\(property "Reference" "[^"]*" \(at )[^)]*',rf'\g<1>{x} {ref_y} 0',item,count=1)
    item=re.sub(r'(\(property "Value" "[^"]*" \(at )[^)]*',rf'\g<1>{x} {val_y} 0',item,count=1)
    sheet.items[-1]=item


def build_di(B):
    _install_custom(B)
    s=B.Sheet('06_Master_DI','Master / power input / isolated DI','7')

    s.text('MASTER: maximum nominal 0.5x gain; the buffered power feed is impedance-balanced.',15,33,1.35,True)
    s.R('R601','10.0k',45,55,'EQ_OUT','MASTER_CW')
    p=s.part('Device','R_Potentiometer','RV601','10k audio',107,59,
             desc='Panel MASTER; pin1 CW, pin2 wiper, pin3 CCW; verify physical lug numbering')
    _fields(s,127,52,55)
    s.terminals(p,{'1':'MASTER_CW','2':'MASTER_WIPER','3':'AGND'})
    s.buffer('U108',1,205,57,'MASTER_BUFFER_INPUT','MASTER_DRV')
    s.C('C601','4.7u / 63V film',280,55,'MASTER_DRV','PA_AC_PLUS')
    s.R('R602','47.0R / 0.1%',350,55,'PA_AC_PLUS','PA_IN+')
    s.C('C602','4.7u / 63V film',280,82,'AGND','PA_AC_MINUS')
    s.R('R603','47.0R / 0.1%',350,82,'PA_AC_MINUS','PA_IN-')
    s.text('Use matched C601/C602 (2% or selected). Each NC500MP buffered input is 47k to ground.',15,78,1.2)
    s.text('Hot and cold RC paths have matching source impedance. AGND runs separately to J4.3.',15,84,1.2)
    s.text('At 47k loading, each coupling pole is about 0.72 Hz; R602 loading loss is <0.01 dB.',15,90,1.2)
    s.text('Maximum master gain is 0.4975 including R607; about 6.76 Vpk EQ_OUT reaches 500 W module rating.',15,96,1.2)

    s.text('DI: PRE is after gain and HPF; POST is after EQ. Both taps are before MASTER.',15,108,1.35,True)
    p=s.part('Switch','SW_SPDT','SW601','DI PRE / POST',43,130,
             desc='Gold-contact SPDT ON-ON; pin2 common; pin1 PRE_HPF; pin3 EQ_OUT')
    _fields(s,43,116,119)
    s.terminals(p,{'1':'PRE_HPF','2':'DI_SELECT','3':'EQ_OUT'})
    s.R('R604','10.0k',112,128,'DI_SELECT','DI_HALF')
    s.R('R605','10.0k',112,153,'DI_HALF','AGND')
    s.buffer('U108',2,205,130,'DI_BUFFER_INPUT','DI_DRV')
    s.C('C603','10u / 63V film',280,128,'DI_DRV','DI_AC')
    s.R('R606','6.81k',350,128,'DI_AC','DI_PRIMARY')
    s.text('The 10k/10k divider and U108B preserve the Jensen 6.81k source network.',15,170,1.2)
    s.text('DI_SELECT to XLR: about -28 dB loaded into 1k. Final LF response and THD require measurement.',15,176,1.2)
    s.text('11 Vpk selected signal gives about +14 dBu transformer drive; transformer is audio isolation only.',15,182,1.2)
    s.text('XLR pin1 + shell: short, direct CHASSIS bond. Winding remains floating; PE is never lifted.',15,188,1.2)

    p=s.part('Device','Transformer_Audio','T601','JT-DB-EPC / 12:1',290,179,
             alias='JT_DB_EPC',footprint='',
             desc='Jensen 12:1 nominal DI; pin1 marker viewed from top; custom footprint must be checked against bottom-view drawing')
    _fields(s,290,155,158)
    s.terminal(p,'5','DI_PRIMARY','left',5.08)
    s.terminal(p,'8','AGND','left',5.08)
    s.terminal(p,'1','DI_HOT','right',5.08)
    s.terminal(p,'4','DI_COLD','right',5.08)
    s.terminal(p,'7','AGND','down',12.7)
    s.terminal(p,'6','AGND','left',5.08)
    s.terminal(p,'3','CHASSIS','right',5.08)
    s.terminal(p,'2',None)
    p=s.part('Connector_Audio','XLR3_Ground','J601','DI OUT / XLR3 male',375,179,
             footprint='',desc='Panel XLR male; pin1 chassis, pin2 hot, pin3 cold, G shell to chassis; pinG is not pin4')
    _fields(s,375,159,162)
    s.terminal(p,'1','CHASSIS','left',5.08)
    s.terminal(p,'2','DI_HOT','right',5.08)
    s.terminal(p,'3','DI_COLD','down',5.08)
    s.terminal(p,'G','CHASSIS','down',15.24)

    s.text('K601: low-level, normally muted contacts; coil drive and sequence are on the control sheet.',15,209,1.35,True)
    p=s.part('Relay','G6S-2','K601','G6K-2P-Y DC5',67,231,unit=1,alias='G6K_2P_Y_5V_Split',
             desc='5V signal relay, 237 ohm / 21.1mA nominal coil; not a loudspeaker relay')
    _fields(s,67,218,221)
    s.terminals(p,{'3':'MASTER_BUFFER_INPUT','2':'AGND','4':'MASTER_WIPER'})
    p=s.part('Relay','G6S-2','K601','G6K-2P-Y DC5',177,231,unit=2,alias='G6K_2P_Y_5V_Split')
    _fields(s,177,218,221)
    s.terminals(p,{'6':'DI_BUFFER_INPUT','7':'AGND','5':'DI_HALF'})
    p=s.part('Relay','G6S-2','K601','G6K-2P-Y DC5',285,231,unit=3,alias='G6K_2P_Y_5V_Split')
    _fields(s,285,218,221)
    s.terminals(p,{'1':'+5V_STBY','8':'RELAY_LOW'})
    p=s.part('Device','D','D601','1N4148W',285,251,angle=0,
             footprint='Diode_SMD:D_SOD-123',desc='Coil flyback: cathode to +5V_STBY, anode to RELAY_LOW')
    _fields(s,285,241,244)
    s.terminals(p,{'1':'+5V_STBY','2':'RELAY_LOW'})
    s.R('R607','1.00M',65,256,'MASTER_BUFFER_INPUT','AGND')
    s.R('R608','1.00M',175,256,'DI_BUFFER_INPUT','AGND')
    s.text('R607/R608 define inputs during contact transfer; mute cannot guarantee zero switching click.',15,269,1.15)
    s.text('Jensen pins6/7 go to AGND; pin3 goes to chassis; pin2 NC. Use supplied can insulation.',15,275,1.15)

    s.power('U108',360,231)
    s.C('C604','100n',225,244,'+15V','AGND')
    s.C('C605','100n',225,264,'AGND','-15V')
    return s

