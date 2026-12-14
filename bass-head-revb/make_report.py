#!/usr/bin/env python3
"""Build the engineering report from the verified design results."""
from pathlib import Path
import json, csv, html
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,Image,KeepTogether,Flowable
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4

BASE=Path(__file__).resolve().parent
E=json.loads((BASE/'verification/eq_results.json').read_text())
V=json.loads((BASE/'verification/design_results.json').read_text())
CAL=V['calculated_values']
for n,f in [('D','DejaVuSans.ttf'),('DB','DejaVuSans-Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(n,'/usr/share/fonts/truetype/dejavu/'+f))
pdfmetrics.registerFontFamily('D',normal='D',bold='DB',italic='D',boldItalic='DB')
NAVY=colors.HexColor('#123146');TEAL=colors.HexColor('#147F7B');GRAY=colors.HexColor('#526373')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='Body',fontName='D',fontSize=9.2,leading=13.8,spaceAfter=7,textColor=NAVY))
styles.add(ParagraphStyle(name='SmallX',parent=styles['Body'],fontSize=7.6,leading=11,spaceAfter=5))
styles.add(ParagraphStyle(name='H1X',fontName='DB',fontSize=21,leading=26,spaceAfter=14,textColor=NAVY))
styles.add(ParagraphStyle(name='H2X',fontName='DB',fontSize=12.4,leading=17,spaceBefore=10,spaceAfter=7,textColor=TEAL))
styles.add(ParagraphStyle(name='Kicker',fontName='DB',fontSize=8.5,leading=12,spaceAfter=8,textColor=TEAL))
styles.add(ParagraphStyle(name='Eq',fontName='D',fontSize=10,leading=15,spaceBefore=3,spaceAfter=9,leftIndent=12,textColor=NAVY))
story=[]
def P(t,style='Body'):return Paragraph(t,styles[style])
def p(t,style='Body'):story.append(P(t,style))
def h(t):p(t,'H2X')
def page(k,t):
    if story:story.append(PageBreak())
    p(k.upper(),'Kicker');p(t,'H1X')
def tab(rows,widths=None,small=False):
    data=[[P(str(x),'SmallX' if small else 'Body') for x in row] for row in rows]
    t=Table(data,colWidths=widths or [145,366],hAlign='LEFT',repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('TEXTCOLOR',(0,0),(-1,0),colors.white),
        ('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
        ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),5),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#F1F5F7'),colors.white]),
        ('LINEBELOW',(0,0),(-1,0),.6,TEAL),('LINEBELOW',(0,-1),(-1,-1),.4,colors.HexColor('#CAD5DC'))]))
    # Paragraph text owns color, so explicitly set white header text.
    for i,x in enumerate(rows[0]):data[0][i]=P('<font color="#FFFFFF"><b>'+str(x)+'</b></font>','SmallX' if small else 'Body')
    t._cellvalues=data
    story.append(t);story.append(Spacer(1,8))

class SignalDiagram(Flowable):
    def __init__(self):super().__init__();self.width=510;self.height=152
    def draw(self):
        c=self.canv
        def box(x,y,w,t,sub=''):
            c.setFillColor(colors.HexColor('#EEF5F5'));c.setStrokeColor(TEAL);c.roundRect(x,y,w,37,4,fill=1,stroke=1)
            c.setFillColor(NAVY);c.setFont('DB',8);c.drawCentredString(x+w/2,y+23,t)
            if sub:c.setFont('D',7);c.drawCentredString(x+w/2,y+10,sub)
        def arrow(x,y,xx,yy):
            c.setStrokeColor(GRAY);c.setFillColor(GRAY);c.line(x,y,xx,yy)
            if y==yy:
                q=c.beginPath();q.moveTo(xx,yy);q.lineTo(xx-4,yy+2.5);q.lineTo(xx-4,yy-2.5);q.close();c.drawPath(q,fill=1)
            else:
                q=c.beginPath();q.moveTo(xx,yy);q.lineTo(xx-2.5,yy+4);q.lineTo(xx+2.5,yy+4);q.close();c.drawPath(q,fill=1)
        for x,t,sub in [(0,'INPUT','PAD + gain'),(108,'HPF','25 / 40 Hz'),(216,'EQ','bass / mid / treble'),(324,'MASTER','level + buffer')]:box(x,103,92,t,sub)
        arrow(92,121,108,121);arrow(200,121,216,121);arrow(308,121,324,121)
        box(324,28,92,'NC500MP','speakON output');arrow(370,103,370,65)
        box(108,28,190,'PRE / POST DI','relay mute + Jensen + XLR')
        c.setStrokeColor(GRAY);c.line(154,103,154,84);c.line(262,103,262,84);c.line(154,84,262,84);arrow(208,84,208,65)
        c.setFillColor(GRAY);c.setFont('D',7.4);c.drawString(0,6,'DI level is independent of MASTER. PRE includes input gain and HPF.')

page('Circuit design / 9 December 2026','BASS HEAD 500\nRevision B')
p('A complete analog front end with a Hypex NC500MP power-module interface, designed around a five-string bass and a 4-ohm-or-higher cabinet. The project replaces the original fixed-band, 30 W head architecture with adjustable input headroom, sweepable mids, deliberate output levels, and sequenced muting.')
tab([['Design element','Revision B'],
 ['Input','Approximately 1 MΩ in both modes; 0 / −12.06 dB PAD before the first opamp'],
 ['Gain / filter','0 to +18.43 dB gain; 24.89 / 40.29 Hz second-order HPF'],
 ['Tone controls','Bass and treble shelving; sweepable 144–1487 Hz mid; approximately ±10 dB per control'],
 ['Outputs','Isolated PRE/POST mic-level DI; master-controlled impedance-balanced power feed'],
 ['Monitoring','Four ±8.04 Vpeak analog warning windows; module clip and DC-fault indicators'],
 ['Power architecture','Regulated ±15 V analog rails from module AUX; power-good sequenced mute'],
 ['Power class','Module-rated maximum 500 W / 4 Ω or 270 W / 8 Ω, at 1 kHz and 1% THD [S1,S2]']])
h('Design status')
p('<b>The circuit design and the linear verification are complete. A PCB and assembled amplifier have not been produced.</b> The manufacturer specifies a thermally limited maximum output and a 100 W continuous figure at 25°C with adequate cooling. Those are module ratings, not measurements of this head. [S1]')
p('The delivered project contains nine editable KiCad sheets, a plotted schematic, the electrical BOM, circuit-generation source, exported netlist, AC models, analysis scripts and their results. Component footprints left blank require final mechanical selection before board layout.')

page('01 / Architecture','What changed, and why')
story.append(SignalDiagram())
h('Sensitivity is controlled before overload occurs')
p('The PAD precedes U101A. A pad placed after the first buffer cannot rescue a buffer that has already clipped. In this design the passive and active switch positions keep almost the same nominal input resistance, while the active position reduces voltage by about four times. GAIN sets the preamp operating level; MASTER sets the speaker level later in the chain.')
h('Frequency controls have explicit transfer functions')
p('Three bridge-controlled EQ cells provide reciprocal boost and cut. A state-variable mid filter moves its center frequency with a dual-gang pot. Approximately ±10 dB is a deliberate range choice: it provides useful tone shaping while reducing extreme headroom demand. The mid bandwidth changes with boost/cut; this is not a constant-Q parametric equalizer.')
h('The DI has its own headroom budget')
p('Both DI taps precede the master. A divider and buffer reduce transformer drive before the specified Jensen source network. Relay contacts mute the two buffer inputs without shorting an opamp output. The transformer winding is floating; chassis shield connections do not lift protective earth.')
tab([['Schematic page','Function'],['1','Project index and electrical-net convention'],['2','Instrument input, PAD, gain and HPF'],['3 / 4 / 5','Bass shelf / sweepable mid / treble shelf and polarity restore'],['6','Four-node peak warning and local bypass'],['7','Master, module input coupling, isolated DI and mute relay'],['8 / 9','Power-module interface and analog rails / mute controller and indicators']],small=True)

page('02 / Input','Input impedance and gain')
tab([['Elements','Electrical role'],['J101, D101','Insulated switched TS jack; bidirectional ESD suppressor near the connector'],['R101, C101, C102','6.81 kΩ series resistance; 47 pF RF shunt; 100 nF / 100 V film DC block'],['R102–R104, SW101','750 kΩ series PAD, permanent 1 MΩ bias, switched 332 kΩ shunt'],['U101A, R105, RV101','OPA1656 noninverting gain; 6.81 kΩ ground leg; 50 kΩ feedback rheostat'],['C103','22 pF across feedback to reduce excessive high-frequency gain']],small=True)
p('In active mode, the lower divider resistance is 1 MΩ || 332 kΩ = 249.249 kΩ. Including R101, the input resistance is 1.00606 MΩ active and 1.00681 MΩ passive. The −12.06 dB number is relative to the passive position and assumes a low-impedance source. A real pickup and cable change the total response.')
p('G = 1 + R<sub>V101</sub> / 6.81 kΩ = 1 … 8.342','Eq')
p('The feedback-pot wiper is tied to the output-side terminal. Loss of wiper contact leaves finite feedback rather than an open feedback loop. The 47 pF RF capacitor is intentionally before the 750 kΩ PAD resistor; putting it after that resistor would create a much lower unintended low-pass corner.')
h('Operating level')
p('The analog chain uses ±15 V supplies and a 10 Vpeak working headroom budget. The warning windows operate at about ±8.04 Vpeak. OPA1656 is not a rail-to-rail-input device: its positive common-mode limit is 2.25 V below its positive supply. Keeping input and internal nodes inside the design budget provides useful margin. [S3]')
p('Start with EQ controls centered, GAIN low and MASTER low. Increase GAIN until normal playing remains below the red PEAK warning. Use the active PAD when the first stage approaches the warning threshold with GAIN near minimum. Reduce GAIN again after substantial EQ boosts.')
h('Protection boundary')
p('D101 is the PESD12VL1BA-Q, a low-capacitance bidirectional transient protector. Its 12 V stand-off is not a 12 V hard clip. The network is an ESD mitigation design; a complete product-level ESD result, sustained-overvoltage tolerance and power-off behavior remain unmeasured. [S8]')

page('03 / Low frequencies','A selectable HPF for a five-string bass')
p('C104 and C105 are 220 nF film capacitors. R106 connects the junction between the capacitors to the follower output. R107 connects the noninverting input to ground. In TIGHT mode, SW102 adds R108 and R109 in parallel with the permanent resistors, retaining a DC path during switch transfer.')
tab([['Mode','R feedback / R shunt','f₀ / Q'],['DEEP','20.5 kΩ / 41.2 kΩ','24.893 Hz / 0.70883'],['TIGHT','20.5 kΩ || 33.2 kΩ / 41.2 kΩ || 66.5 kΩ','40.289 Hz / 0.70837']],[78,281,152],small=True)
p('H<sub>HPF</sub>(s) = s² R₁R₂C² / (s² R₁R₂C² + 2sR₁C + 1)','Eq')
p('f₀ = 1 / (2πC√(R₁R₂));  Q = ½√(R₂/R₁)','Eq')
tab([['At a 30.8677 Hz low B','Calculated attenuation'],['DEEP','−1.513 dB'],['TIGHT','−5.900 dB']])
p('DEEP is the intended starting point for preserving a low B. TIGHT intentionally removes more of its fundamental and reduces subsonic excursion demand. This is useful when a cabinet or stage condition benefits from less very-low-frequency energy. It does not mean that the speaker is protected against every possible excursion limit: the cabinet and driver still determine safe operating levels.')
h('Tolerance and switching')
p('The nominal values use standard resistors and matched capacitors. Use 2% or better capacitors here, match the pair where possible, and measure both switch positions. Switch HPF and PAD while muted because contact transfer and bias offsets can produce audible steps. No pop-free switching claim is made.')
h('Why the corners are not exact round numbers')
p('The values were chosen from practical component values and solved as a circuit. Panel labels can read 25 Hz and 40 Hz, while the engineering report retains the computed nominal results. Pot and capacitor tolerances are not hidden by excessive precision on a front panel.')

page('04 / EQ theory','Reciprocal shelves and a sweepable mid')
p('Each cell forms an inverting output Y = −X − kF(W), where W is a buffered mixture of its input and output. The level pot has X at the boost end and Y at the cut end. With a = 0 at maximum boost and a = 1 at maximum cut:')
p('W = (1 − a)X + aY;  k = 10.0 kΩ / 4.64 kΩ = 2.155172','Eq')
p('Y/X = −[1 + k(1 − a)F(s)] / [1 + kaF(s)]','Eq')
p('At the electrical midpoint, numerator and denominator are identical and the gain is exactly −1 in the ideal component model. Endpoint curves are reciprocal. Three inverting cells plus U107B restore overall polarity. The resistor ratios for these paths use 0.1% parts.')
tab([['Cell','Filter inside the bridge','Nominal result'],['BASS','35.7 kΩ and 100 nF low-pass','±9.980 dB asymptote; full-control midpoint 79.19 Hz'],['MID','Two 100 nF integrators; each 1.07 kΩ + 0…10 kΩ','144–1487 Hz; approximately ±10 dB'],['TREBLE','1 nF and 22.6 kΩ high-pass','±9.980 dB asymptote; full-control midpoint 3964.61 Hz']],[64,220,227],small=True)
h('Mid filter implementation')
p('The KHN core uses H = −W + B − L. The two inverting integrators give B = −H/(sRC) and L = −B/(sRC). The divider into U104A is B/3, while its three equal resistors produce the required local sum. Each integrator has 10 MΩ in parallel with 100 nF to provide a defined DC feedback path.')
p('F<sub>mid</sub>(s) = ω(s + λ) / [(s + λ)² + ω(s + λ) + ω²]<br/>ω = 1 / [(1.07 kΩ + R<sub>sweep</sub>) × 100 nF];  λ = 1 s⁻¹','Eq')
p('The finite leakage is included in the calculations. The endpoint boost is 9.967 dB near 144 Hz and 9.979 dB near 1487 Hz. Core Q is nominally one; the finished bell bandwidth changes with the level setting. A dual linear pot makes the frequency scale nonlinear, so the panel dial should be calibrated on the prototype.')

page('05 / Calculated response','The model results')
img=BASE/'verification/eq_response.png'
story.append(Image(str(img),width=511,height=325))
p('Solid/dashed curves show boost/cut. These are calculated small-signal responses. They are not sound-quality measurements or a distortion plot. A high shelf approaches its asymptotic gain above its transition region; its value at exactly 20 kHz need not equal the asymptote.','SmallX')
h('Combined headroom matters')
p('With all three controls at full boost, the largest computed gain after the DEEP HPF is <b>4.3217× (+12.713 dB)</b>, near 126.34 Hz when the mid is at its low-frequency end. A 2.314 Vpeak sine wave at GAIN_OUT would therefore reach the 10 Vpeak output budget in that worst-frequency setting. MASTER is downstream and cannot repair earlier clipping.')
p('The four peak windows monitor GAIN_OUT, BASS_OUT, MID_OUT and EQ_OUT. The mid core HP/LP states remain below about 1.155 times the mid input in the nominal model. A BASS_OUT warning at 8.04 Vpeak therefore leaves useful margin for those internal states. This is a steady-state linear bound, not a guarantee for every transient or component fault.')
h('Control accuracy')
p('A centered knob is only as accurate as its electrical midpoint. A ±2% midpoint-ratio error can leave roughly ±0.36 dB of residual EQ shaping. Select center-detent level pots, verify the electrical midpoint and match the two frequency-pot gangs. Resistance tolerance shifts the actual sweep endpoints.')

page('06 / Levels and isolation','Master, DI and headroom indication')
tab([['Path','Design'],['MASTER','10 kΩ series resistor + 10 kΩ audio pot; 1 MΩ bleed; U108A follower'],['Power input','Matched 4.7 µF film / 47 Ω hot and cold paths; separate signal reference'],['DI select','PRE_HPF or EQ_OUT, both before MASTER'],['DI driver','10 kΩ / 10 kΩ divider, relay contact, 1 MΩ bleed and U108B follower'],['DI coupling','10 µF nonpolar film, 6.81 kΩ source resistor, JT-DB-EPC transformer']])
p(f'The maximum master gain including its bleed resistor is {CAL["master_max_gain"]:.6f}. With the module at its nominal factory gain, about {CAL["eq_500W_required_Vpk_at_full_master"]:.3f} Vpeak at EQ_OUT reaches the rated 4 Ω maximum at full MASTER. This is a sensitivity calculation, not a measurement of achieved output power.')
p('The module feed is impedance-balanced: hot and cold have matched source impedances, and only hot carries the intentional signal. It is not an actively driven differential pair. The coupling corner with the buffered module input is about 0.72 Hz. Preserve the factory input-buffer configuration used by these calculations. [S1]')
h('DI winding and shield assignment')
tab([['Jensen pin','Connection'],['5 / 8','Primary drive / AGND return'],['6 / 7','Primary shield and can to AGND'],['1 / 4','Secondary hot to XLR2 / cold to XLR3'],['3 / 2','Secondary shield to CHASSIS / no connection'],['XLR1 and shell','Short direct connection to CHASSIS']],[145,366],small=True)
p('The manufacturer source network gives approximately −22 dB loaded transformer gain into 1 kΩ. The preceding divider brings the intended total to approximately −28 dB. An 11 Vpeak selected signal drives the primary-side source network at approximately +14 dBu. Actual low-frequency distortion, phase and the effect of the added coupling capacitor require measurement. [S4]')
p('Balanced phantom voltage normally appears in common mode on the floating secondary. That topology alone does not establish survival of cable faults, unequal phantom feeds or hot-plug transients. The transformer provides audio isolation, not a mains safety barrier.')

page('07 / Power and control','Module integration and controlled muting')
p('M701 is a purchased NC500MP assembly. Its connector-prefix pin numbers are preserved in the schematic, avoiding ambiguous bare numbers across different headers. The project designs the external analog and control circuits; it does not recreate the module’s Class D switching stage or mains SMPS.')
tab([['Interface','Assigned connections'],['J4 audio/control','1 IN−, 2 IN+, 3 AGND, 4 MUTE, 5 CLIP'],['J6 supply/control','1 +AUX, 2 −AUX, 3 +5 V standby, 4 ground, 7 DC error, 8 power good, 9 enable'],['J5 speaker','4 to speakON 1+; 3 to speakON 1−'],['Other pins','Unused pins are explicitly marked NC in the schematic']],[145,366],small=True)
p('These connector assignments are specific to the 04xx module revision and were checked against R14. Do not substitute an earlier or different module by connector appearance alone. [S1]')
h('Analog power')
p('L7815ACV and L7915ACV supply ±15 V from AUX. The board budget is 150 mA per rail. At a 21 V input magnitude, pass-element dissipation is 0.9 W per regulator before its ground-current loss; size each separate heatsink for at least 1.1 W under the intended enclosure temperature. The negative regulator tab is its input, so bare shared mounting would be incorrect. [S6,S7]')
p('F701/F702 are 250 mA time-delay branches with an explicitly adequate DC voltage and breaking rating; 125 VDC is specified. A rail-to-rail fault can expose a clearing fuse to about 42 V. Final fuse selection must match available fault current and capacitor inrush. The 47 µF input/output capacitors and reverse diodes are shown explicitly.')
h('Mute sequence')
p('A low power-good signal produces PG_OK high. U801 and the 100 kΩ / 22 µF network delay RUN. Q801 then pulls the active-high module mute low, while Q802 energizes K601. If power-good is released, Q803 immediately clamps RUN low. The manual DPDT switch grounds both RUN and the timer node, giving immediate mute and delayed restoration. [S1,S5]')
p('K601 switches small-signal buffer inputs, not loudspeaker current. Its released contacts connect the buffer inputs to ground; its energized contacts select the two audio paths. Bleed resistors retain a defined input during contact travel. A flyback diode is included across the 5 V coil. [S9]')

page('08 / Verification','Checks that were actually run')
tab([['Check','Result'],['KiCad electrical rules',f'{V["connectivity"]["erc_errors"]} errors / {V["connectivity"]["erc_warnings"]} warnings'],['Pin-to-net comparison',f'{V["connectivity"]["checked_pins"]} physical-pin definitions checked; zero mismatches; no uncovered exported pins'],['Exported analog netlist','Input + gain + HPF + EQ solved directly from the KiCad XML'],['Integrated AC cases','Flat, all boost, all cut, active input with maximum gain; 150 frequencies each'],['EQ validation','25 level/sweep cases, each at 190 frequencies'],['Generic finite-bandwidth check',f'Maximum audio-band magnitude difference {E["finite_generic_model_max_audio_db_error"]:.5f} dB; stable model poles for checked cases'],['Internal-state audit','101 sweep settings; component leakage represented explicitly']],small=True)
p('The largest complex-response difference between the exported-netlist solver and the independent integrated equations was 1.47 × 10⁻⁶. The individual EQ comparison was 2.84 × 10⁻⁷. These small numbers establish agreement between circuit wiring and equations within the chosen model; they do not establish similarly small hardware error.')
h('Model boundary')
p('The main AC solver treats opamps as ideal controlled sources. A separate sensitivity check uses a generic 120 dB / 53 MHz dominant-pole opamp. Neither is the manufacturer’s transistor/macromodel. The code does not calculate real THD+N, opamp noise, transformer saturation, switching losses, PCB parasitics, relay timing or EMC.')
p('Four SPICE-compatible AC decks are included for reproduction in an external simulator. They were generated from the exported analog netlist. No SPICE engine was executed for this release; the reported simulations were performed by the included Python modified-nodal-analysis solver.')
h('Reproducing the results')
p('Open <b>kicad/Bass_Head_RevB.kicad_pro</b> in KiCad 10. To rebuild on Linux, run build_design.py, export the XML netlist and ERC JSON with KiCad CLI, then run verify_design.py and verify_eq.py. README.md lists the exact commands and dependencies. The files in verification/ retain the actual results of this release.')

page('09 / Layout and prototype','Implementation decisions before fabrication')
h('Board and enclosure partition')
p('Place the input jack and its high-impedance node close to U101. Keep the PAD node short and clean, away from switching fields. Put EQ opamps, feedback components and their bypass capacitors close together. Long panel wiring on 53 MHz opamp loops is an avoidable stability risk; mount the control board behind the front panel or use short controlled harnesses. [S3]')
p('Keep the Jensen transformer and input area away from the power module, mains wiring and speaker-current loop. Route the loudspeaker pair directly to the module output connector. Do not share its return conductor with preamp signal current. Matched power-input lines should travel as a pair, with the reference conductor routed according to the module application guidance. [S10]')
h('Chassis and protective earth')
p('J702 represents the outputs of an approved mains-entry assembly. The final inlet, switch, external fuse coordination, insulation, strain relief and enclosure are still mechanical/electrical integration work. NT702 is a permanent protective-earth stud, not a small PCB net tie. Protective earth is never switched or lifted.')
p('NT701 marks the intended single analog-reference/chassis bond. Verify whether the actual module mounting already provides that connection; if so, that mounting implements the bond and a second strap must not be added. A named ground net does not prove that a real assembly has only one physical chassis path.')
h('Parts still needing a mechanical selection')
tab([['Item','Selection requirement'],['Panel controls','Actual pot and switch mounting dimensions, lug numbering, center detents and gang tracking'],['Signal capacitors','Film/C0G values and tolerances shown; determine body size and lead spacing'],['Transformer','Verify Jensen bottom-view footprint, pin1 orientation and can insulation'],['Fuses / heatsinks','Confirm DC breaking capacity, inrush tolerance and enclosure thermal resistance'],['Connectors / harness','Approved mains entry; current-rated speaker wiring; module connector orientation'],['PCB','Place, route, assign remaining footprints, review return currents, then run PCB DRC']],small=True)
p('Unless a higher rating is stated, use at least 50 V capacitors for analog bypass and signal positions. Choose resistor power ratings from the stated BOM requirement, not from package size alone. R101, R505 and the two preload resistors use 1206 footprints to provide practical rating options.')

page('10 / Bring-up','A staged bench validation plan')
tab([['Stage','Measurement and acceptance direction'],
 ['1. Unpowered inspection','Verify rail polarity, regulator tabs, transformer orientation, fuse ratings, contacts and the planned ground/chassis paths.'],
 ['2. Analog board only','Use a current-limited split bench supply without the mains module. Start with no audio and confirm rails, supply current and DC offsets.'],
 ['3. Small-signal sweep','Measure input impedance, PAD ratio, gain range and both HPF positions. Sweep each EQ alone and in combination; compare with model curves.'],
 ['4. Headroom and mute','Probe all four monitored nodes and the mid states. Check warning thresholds, actual clipping, manual mute and relay transfer behavior.'],
 ['5. DI loading','Test 1 kΩ and representative mixer loads; verify polarity, PRE/POST selection, master independence, low-frequency phase and distortion.'],
 ['6. Module integration','After qualified mains/mechanical review, test into a rated dummy load. Confirm mute polarity, fault indication and power-good release.'],
 ['7. Thermal and operating tests','Record output, distortion and temperature over time under stated conditions. Test the actual cabinet only after dummy-load validation.']],[104,407],small=True)
p('Begin at low output. The calculated 4 Ω maximum corresponds to 44.72 Vrms and 11.18 Arms, so the dummy load, connector and wiring must be selected for the test duration and heat. A nominal “500 W” label alone does not establish a continuous bench rating for the entire system.')
p('For unpowered and analog-only work the power module remains disconnected. Work on the mains-powered assembly requires the manufacturer’s installation precautions and qualified handling. The module’s component approvals do not certify the completed metal head. [S1]')
h('Record measurements separately')
p('The package includes a bench-results CSV template with blank measured fields. Fill it with instrument settings, load, bandwidth, temperature and duration. Do not replace calculated values with claimed measurements. Final commercial performance depends strongly on PCB layout, grounding, enclosure cooling and the specific parts selected.')

page('11 / References','Primary sources and design records')
sources=[
 ('S1','Hypex NC500MP 04xx R14, 11 Aug 2026','https://cdn.hypex.nl/media/27/e5/d9/1786438833/Hypex_NC500MP_04xx_R14.pdf?ts=1786438847'),
 ('S2','Hypex NC500MP product specification','https://www.hypex.nl/products/amplifier-families/mains-powered-ncore-family/nc500mp-oem'),
 ('S3','Texas Instruments OPA1655 / OPA1656, Rev C','https://www.ti.com/lit/ds/symlink/opa1656.pdf'),
 ('S4','Jensen JT-DB-EPC manufacturer data sheet','https://www.jensen-transformers.com/wp-content/uploads/2014/08/jt-db-epc.pdf#page=2'),
 ('S5','Texas Instruments SN74HC14','https://www.ti.com/lit/ds/symlink/sn74hc14.pdf'),
 ('S6','STMicroelectronics L78 positive regulator','https://www.st.com/resource/en/datasheet/l78.pdf'),
 ('S7','STMicroelectronics L79 negative regulator','https://www.st.com/resource/en/datasheet/l79.pdf'),
 ('S8','Nexperia PESD12VL1BA-Q','https://assets.nexperia.com/documents/data-sheet/PESD12VL1BA-Q.pdf'),
 ('S9','Omron G6K relay, K106-E1','https://components.omron.com/sites/default/files/datasheet_pdf/K106-E1.pdf'),
 ('S10','Hypex: Dealing with legacy pin 1 problems','https://www.hypexdirect.com/media/c8/3d/26/1648383450/Application%20note%20Legacy%20pin%201%20problems.pdf'),
 ('S11','Texas Instruments LM393B comparator','https://www.ti.com/lit/ds/symlink/lm393.pdf')]
for key,title,url in sources:
    p('<b>['+key+'] '+title+'</b><br/><link href="'+html.escape(url,quote=True)+'" color="#147F7B">'+html.escape(url)+'</link>','SmallX')
h('Design and verification records')
p('BOM.csv contains every electrical component row and its selected value. The source and editable schematics are the design record. verification/ERC.json, connectivity_results.json, design_results.json and eq_results.json are the evidence for the checks described here. The plotted PDF is generated from the same editable schematic used for the exported-netlist checks.')
p('The EQ values and transfer functions are derived for this design. Primary datasheets establish device limits, package pinouts and module interfaces. The calculated plots, pin-check results and headroom estimates are original engineering calculations for Revision B, not manufacturer guarantees.')

def footer(c,doc):
    c.saveState();w,h=A4
    c.setStrokeColor(colors.HexColor('#D4DEE4'));c.line(42,35,w-42,35)
    c.setFont('D',7);c.setFillColor(GRAY)
    c.drawString(42,24,'BASS HEAD 500  /  REV B  /  CIRCUIT DESIGN & VERIFICATION')
    c.drawRightString(w-42,24,str(doc.page));c.restoreState()
doc=SimpleDocTemplate(str(BASE/'Bass_Head_RevB_Engineering_Report.pdf'),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=40,bottomMargin=48,
    title='Bass Head 500 Revision B - Circuit Design and Verification',author='')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(BASE/'Bass_Head_RevB_Engineering_Report.pdf')
