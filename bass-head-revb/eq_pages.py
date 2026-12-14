"""Component-level bridge EQ sheets for the Rev B bass head."""
import re


def _move_last_fields(sh,x,y):
    # Keep pot reference/value away from the wiper wire and its net label.
    for field,dy in [('Reference',0),('Value',2.4)]:
        sh.items[-1]=re.sub(r'(\(property "'+field+r'" "[^"]*" \(at )[^)]+',
            lambda m:m.group(1)+f'{x} {y+dy} 0',sh.items[-1],count=1)


def _pot(sh, ref, value, x, y, xnet, ynet, wnet):
    p=sh.part('Device','R_Potentiometer',ref,value,x,y,desc='10k linear, center detent; lug 3 = clockwise = boost; lug 1 = counterclockwise = cut. Confirm purchased part lug numbering.')
    _move_last_fields(sh,x-18,y-2)
    # These are electrical lug assignments, to be reconciled with the chosen pot.
    sh.terminal(p,'1',ynet,'up')
    sh.terminal(p,'2',wnet,'right')
    sh.terminal(p,'3',xnet,'down')
    return p


def _supply(sh, ref, x, y, cref):
    sh.power(ref,x,y)
    sh.C('C'+str(cref),'100n / 50V',x+35,y-2,'+15V','AGND',desc='X7R, 50 V, local rail bypass within a few mm of IC pin')
    sh.C('C'+str(cref+1),'100n / 50V',x+75,y-2,'AGND','-15V',desc='X7R, 50 V, local rail bypass within a few mm of IC pin')


def build_eq(B):
    sh=B.Sheet('02_Bass','Bass shelf - reciprocal boost and cut','3')
    sh.text('CONTROL BRIDGE AND LOW-PASS CELL',15,36,1.7,True)
    sh.text('CW = boost; center = flat; CCW = cut. Each EQ cell inverts once.',15,43,1.25)
    _pot(sh,'RV201','10k linear / BASS',45,76,'PRE_HPF','BASS_OUT','B_W')
    sh.buffer('U102',1,125,76,'B_W','B_WB')
    sh.R('R201','35.7k / 0.1%',215,76,'B_WB','B_RC',desc='0.1% metal film; bass pole with C201 = 44.581 Hz')
    sh.C('C201','100n / 1% / 50V',215,113,'B_RC','AGND',desc='1% film, 50 V; bass filter capacitor')
    sh.buffer('U102',2,325,95,'B_RC','B_F')
    sh.text('INVERTING SUMMER',15,138,1.7,True)
    sh.R('R202','10.0k / 0.1%',65,163,'PRE_HPF','B_SUM',desc='0.1% metal film; dry input summing resistor')
    sh.R('R203','4.64k / 0.1%',185,163,'B_F','B_SUM',desc='0.1% metal film; EQ coefficient k = R204/R203 = 2.155172')
    sh.R('R204','10.0k / 0.1%',65,195,'BASS_OUT','B_SUM',desc='0.1% metal film; summer feedback; match R202')
    sh.amp('U103',1,325,174,'AGND','B_SUM','BASS_OUT')
    sh.text('Y = -X - (10k / 4.64k) F(W); buffered pot W mixes X and Y without loading.',15,213,1.25)
    sh.text('H = -[1 + k(1-a)F] / [1 + kaF], where a = 0 at full boost and a = 1 at full cut.',15,220,1.25)
    sh.text('Nominal low-frequency range +/-9.980 dB; full-boost/cut shelf midpoint 79.19 Hz.',15,227,1.25)
    _supply(sh,'U102',40,255,202)
    _supply(sh,'U103',205,255,204)

    sh=B.Sheet('03_Mid','Sweepable mid - state-variable filter','4')
    sh.text('MID LEVEL BRIDGE / INVERTING SUMMER',15,35,1.7,True)
    _pot(sh,'RV301','10k linear / MID',45,66,'BASS_OUT','MID_OUT','M_W')
    sh.buffer('U103',2,140,66,'M_W','M_WB')
    sh.amp('U105',2,255,66,'AGND','M_SUM','MID_OUT')
    sh.R('R301','10.0k / 0.1%',350,47,'BASS_OUT','M_SUM',desc='0.1% metal film; dry summing input')
    sh.R('R302','4.64k / 0.1%',350,73,'M_BP','M_SUM',desc='0.1% metal film; k = 10k/4.64k')
    sh.R('R303','10.0k / 0.1%',350,99,'MID_OUT','M_SUM',desc='0.1% metal film; summer feedback')

    sh.text('STATE-VARIABLE CORE: H = -W + B - L',15,99,1.65,True)
    sh.R('R304','10.0k / 0.1%',45,122,'M_WB','M_N',desc='0.1% metal film; KHN input')
    sh.R('R305','10.0k / 0.1%',45,151,'M_LP','M_N',desc='0.1% metal film; KHN low-pass feedback')
    sh.R('R306','10.0k / 0.1%',45,209,'M_HP','M_N',desc='0.1% metal film; KHN local feedback')
    sh.R('R307','20.0k / 0.1%',130,122,'M_BP','M_P',desc='0.1% metal film; BP/3 divider; Q = 1 nominal')
    sh.R('R308','10.0k / 0.1%',130,151,'M_P','AGND',desc='0.1% metal film; BP/3 divider')
    sh.amp('U104',1,110,186,'M_P','M_N','M_HP')

    sh.text('INTEGRATOR 1',177,113,1.5,True)
    sh.R('R309','1.07k / 0.1%',210,133,'M_HP','M_F1',desc='0.1% metal film; series stop resistor for sweep gang 1')
    sh.amp('U104',2,222,175,'AGND','M_I1','M_BP')
    sh.C('C301','100n / 1% / 50V',210,209,'M_BP','M_I1',desc='1% film; integrator 1; match C302')
    sh.R('R310','10.0M / 1%',210,237,'M_BP','M_I1',desc='Local DC leakage path; 0.159 Hz integrator leakage corner')

    sh.text('INTEGRATOR 2',292,113,1.5,True)
    sh.R('R311','1.07k / 0.1%',335,133,'M_BP','M_F2',desc='0.1% metal film; series stop resistor for sweep gang 2')
    sh.amp('U105',1,347,175,'AGND','M_I2','M_LP')
    sh.C('C302','100n / 1% / 50V',335,209,'M_LP','M_I2',desc='1% film; integrator 2; match C301')
    sh.R('R312','10.0M / 1%',335,237,'M_LP','M_I2',desc='Local DC leakage path; 0.159 Hz integrator leakage corner')

    p=sh.part('Device','R_Potentiometer_Dual','RV302','2 x 10k linear / FREQ',73,249,desc='Dual-gang linear pot; each wiper tied to CCW end. CW gives high frequency. Prefer <=2% gang tracking; nominal resistance tolerance shifts dial frequency.')
    _move_last_fields(sh,43,241)
    sh.terminal(p,'1','M_I1','left')
    sh.terminal(p,'2','M_I1','up',length=10)
    sh.terminal(p,'3','M_F1','down',length=7)
    sh.terminal(p,'4','M_I2','down',length=16)
    sh.terminal(p,'5','M_I2','up',length=16)
    sh.terminal(p,'6','M_F2','right')
    sh.text('FREQ: nominal 144-1487 Hz; turn CW for higher frequency.',15,277,1.1)
    sh.text('Wipers strapped to end lugs; nominal Q=1. Center gain +/-9.98 dB. Pole Q changes with boost/cut.',150,277,1.1)
    # Dedicated power-unit symbols placed on this sheet. Bypass parts remain
    # at the far right and bottom, with explicitly named global rail nodes.
    _supply(sh,'U104',170,260,303)
    sh.power('U105',205,65)
    sh.C('C305','100n / 50V',225,95,'+15V','AGND',desc='X7R, 50 V, local U105 positive rail bypass')
    sh.C('C306','100n / 50V',280,95,'AGND','-15V',desc='X7R, 50 V, local U105 negative rail bypass')

    sh=B.Sheet('04_Treble','Treble shelf and signal polarity restoration','5')
    sh.text('CONTROL BRIDGE AND HIGH-PASS CELL',15,36,1.7,True)
    sh.text('CW = boost; center = flat; CCW = cut. HP cell below sets shelf shape; audio dry path remains present.',15,43,1.25)
    _pot(sh,'RV401','10k linear / TREBLE',45,76,'MID_OUT','T_INV','T_W')
    sh.buffer('U106',1,125,76,'T_W','T_WB')
    sh.C('C401','1.00n / 1% / 50V',215,76,'T_WB','T_RC',desc='1% C0G, 50 V; treble filter capacitor')
    sh.R('R401','22.6k / 0.1%',215,113,'T_RC','AGND',desc='0.1% metal film; high-pass pole with C401 = 7042.254 Hz')
    sh.buffer('U106',2,325,95,'T_RC','T_F')
    sh.text('INVERTING SUMMER',15,138,1.7,True)
    sh.R('R402','10.0k / 0.1%',65,163,'MID_OUT','T_SUM',desc='0.1% metal film; dry summing input')
    sh.R('R403','4.64k / 0.1%',185,163,'T_F','T_SUM',desc='0.1% metal film; k = 10k/4.64k')
    sh.R('R404','10.0k / 0.1%',65,195,'T_INV','T_SUM',desc='0.1% metal film; summer feedback')
    sh.amp('U107',1,325,174,'AGND','T_SUM','T_INV')
    sh.text('POLARITY RESTORE',15,220,1.65,True)
    sh.R('R405','10.0k / 0.1%',65,243,'T_INV','E_SUM',desc='0.1% metal film; final unity inverter input')
    sh.R('R406','10.0k / 0.1%',170,243,'EQ_OUT','E_SUM',desc='0.1% metal film; final unity inverter feedback')
    sh.amp('U107',2,325,243,'AGND','E_SUM','EQ_OUT')
    sh.text('EQ polarity: 3 inverting EQ cells + final inverter = non-inverting dry path.',15,275,1.15)
    sh.text('HF shelf asymptote +/-9.980 dB; full-boost/cut midpoint 3964.61 Hz.',15,282,1.15)
    # Small bypass cluster between upper and lower signal sections.
    _supply(sh,'U106',165,202,402)
    _supply(sh,'U107',165,269,404)
