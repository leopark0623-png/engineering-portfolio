"""Linear component-level validation of Rev B's three bridge EQ cells.

Not a vendor OPA1656 model, distortion prediction, or hardware measurement.
MNA uses ideal op amps, or optional generic 120 dB / 53 MHz single-pole op amps.
The RC, pot loading, leakage, and component wiring are represented explicitly.
"""
from pathlib import Path
import json
import numpy as np
from scipy.linalg import eigvals
from scipy.optimize import minimize_scalar
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent/'verification'
OUT.mkdir(exist_ok=True)
K = 10000.0 / 4640.0
GAIN = 1.0 + K


class Circuit:
    def __init__(self):
        self.nodes = {}
        self.passives = []
        self.sources = []

    def n(self, name):
        if name == '0':
            return None
        if name not in self.nodes:
            self.nodes[name] = len(self.nodes)
        return self.nodes[name]

    def r(self, a, b, value):
        self.passives.append(('R', self.n(a), self.n(b), value))

    def c(self, a, b, value):
        self.passives.append(('C', self.n(a), self.n(b), value))

    def v(self, output, value):
        self.sources.append(('V', self.n(output), None, None, value))

    def op(self, plus, minus, output):
        self.sources.append(('OP', self.n(output), self.n(plus), self.n(minus), 0))

    def buffer(self, inp, out):
        self.op(inp, out, out)

    def solve(self, freq, finite=False):
        nn = len(self.nodes)
        size = nn + len(self.sources)
        aa = np.zeros((size, size), dtype=complex)
        zz = np.zeros(size, dtype=complex)
        s = 2j * np.pi * freq
        for kind, a, b, value in self.passives:
            yy = 1/value if kind == 'R' else s*value
            if a is not None:
                aa[a, a] += yy
            if b is not None:
                aa[b, b] += yy
            if a is not None and b is not None:
                aa[a, b] -= yy
                aa[b, a] -= yy
        for j, (kind, o, p, m, value) in enumerate(self.sources):
            rr = nn + j
            aa[o, rr] += 1
            if kind == 'V':
                aa[rr, o] += 1
                zz[rr] = value
            elif finite:
                # Generic model: A0=1e6, dominant pole 53 Hz, GBP=53 MHz.
                aol = 1e6 / (1+s/(2*np.pi*53))
                aa[rr, o] += 1/aol
                if p is not None:
                    aa[rr, p] -= 1
                if m is not None:
                    aa[rr, m] += 1
            else:
                if p is not None:
                    aa[rr, p] += 1
                if m is not None:
                    aa[rr, m] -= 1
        vv = np.linalg.solve(aa, zz)
        return {name: vv[i] for name, i in self.nodes.items()}

    def generic_finite_poles(self):
        """Descriptor poles with a generic single-pole op-amp model only."""
        nn=len(self.nodes)
        size=nn+len(self.sources)
        gg=np.zeros((size,size))
        cc=np.zeros((size,size))
        for kind,a,b,value in self.passives:
            mat=gg if kind=='R' else cc
            yy=1/value if kind=='R' else value
            if a is not None: mat[a,a]+=yy
            if b is not None: mat[b,b]+=yy
            if a is not None and b is not None:
                mat[a,b]-=yy;mat[b,a]-=yy
        for j,(kind,o,p,m,value) in enumerate(self.sources):
            rr=nn+j
            gg[o,rr]+=1
            if kind=='V':
                gg[rr,o]+=1
            else:
                gg[rr,o]+=1e-6
                cc[rr,o]+=1/(2*np.pi*53e6)
                if p is not None:gg[rr,p]-=1
                if m is not None:gg[rr,m]+=1
        pp=eigvals(-gg,cc)
        return pp[np.isfinite(pp)]


def make_eq(kind, a=0.5, sweep=0.5, leakage=True):
    c = Circuit()
    c.v('X', 1)
    # a=0 full BOOST, a=1 full CUT. Limit 0-ohm pot end to 1 mOhm.
    c.r('X', 'W', max(a*10000, 0.001))
    c.r('W', 'Y', max((1-a)*10000, 0.001))
    c.buffer('W', 'WB')
    if kind == 'bass':
        c.r('WB', 'LP_RC', 35700)
        c.c('LP_RC', '0', 100e-9)
        c.buffer('LP_RC', 'B')
    elif kind == 'treble':
        c.c('WB', 'HP_RC', 1e-9)
        c.r('HP_RC', '0', 22600)
        c.buffer('HP_RC', 'B')
    elif kind == 'mid':
        # KHN H=-WB+B-L. B=-H/(sRC), L=-B/(sRC).
        c.r('WB', 'SUM_N', 10000)
        c.r('L', 'SUM_N', 10000)
        c.r('H', 'SUM_N', 10000)
        c.r('B', 'SUM_P', 20000)
        c.r('SUM_P', '0', 10000)
        c.op('SUM_P', 'SUM_N', 'H')
        rf = 1070 + 10000*sweep
        c.r('H', 'I1_N', rf)
        c.c('I1_N', 'B', 100e-9)
        c.op('0', 'I1_N', 'B')
        c.r('B', 'I2_N', rf)
        c.c('I2_N', 'L', 100e-9)
        c.op('0', 'I2_N', 'L')
        if leakage:
            c.r('I1_N', 'B', 10e6)
            c.r('I2_N', 'L', 10e6)
    else:
        raise ValueError(kind)
    # Inverting output summer: Y=-X-(10k/4.64k)B.
    c.r('X', 'Y_N', 10000)
    c.r('B', 'Y_N', 4640)
    c.r('Y', 'Y_N', 10000)
    c.op('0', 'Y_N', 'Y')
    return c


def f_filter(kind, freq, sweep=0.5, leakage=True):
    s = 2j*np.pi*np.asarray(freq)
    if kind == 'bass':
        return 1/(1+s*35700*100e-9)
    if kind == 'treble':
        return s*22600*1e-9/(1+s*22600*1e-9)
    if kind == 'mid':
        w1 = 1/((1070+10000*sweep)*100e-9)
        lam = 1/(10e6*100e-9) if leakage else 0
        return w1*(s+lam)/((s+lam)**2+w1*(s+lam)+w1*w1)
    raise ValueError(kind)


def response(kind, freq, a=0.5, sweep=0.5, leakage=True):
    ff = f_filter(kind, freq, sweep, leakage)
    return -(1+K*(1-a)*ff)/(1+K*a*ff)


def hpf_response(freq, tight=False):
    c = 220e-9
    r1 = 1/(1/20500+1/33200) if tight else 20500
    r2 = 1/(1/41200+1/66500) if tight else 41200
    s = 2j*np.pi*np.asarray(freq)
    return (s*s*r1*r2*c*c)/(s*s*r1*r2*c*c+s*r1*2*c+1)


def db(x):
    return 20*np.log10(np.maximum(np.abs(x), 1e-30))


def internal_headroom_audit():
    ff=np.geomspace(.1,100000,20000)
    maxima={node:dict(gain=0) for node in ['PRE_HPF','BASS_OUT','M_WB','M_HP','M_BP','M_LP','MID_OUT','T_WB','T_F','EQ_OUT']}
    # These F(s) have nonnegative real part. Thus |W/X|<=1 for all a,
    # and a=0 (full boost) bounds every filter drive and stage output.
    for sw in np.linspace(0,1,101):
        hh=hpf_response(ff)
        bass=hh*response('bass',ff,0)
        bf=f_filter('mid',ff,sw)
        ww=1/((1070+sw*10000)*100e-9)
        it=ww/(2j*np.pi*ff+1)
        mid=bass*response('mid',ff,0,sw)
        tf=f_filter('treble',ff)
        nd={'PRE_HPF':hh,'BASS_OUT':bass,'M_WB':bass,'M_HP':-bass*bf/it,
            'M_BP':bass*bf,'M_LP':-bass*bf*it,'MID_OUT':mid,'T_WB':mid,
            'T_F':mid*tf,'EQ_OUT':-mid*response('treble',ff,0)}
        for node,val in nd.items():
            i=np.argmax(abs(val));pk=float(abs(val[i]))
            if pk>maxima[node]['gain']:
                maxima[node]=dict(gain=pk,db=float(db(val[i])),frequency_hz=float(ff[i]),sweep=float(sw))
    return maxima


def actual_mid_peaks():
    rows=[]
    for sw in [0,.25,.5,.75,1]:
        fn=1/(2*np.pi*(1070+sw*10000)*100e-9)
        res=minimize_scalar(lambda f:-float(db(response('mid',f,0,sw))),bounds=(.99*fn,1.01*fn),method='bounded')
        rows.append(dict(sweep=sw,nominal_hz=fn,actual_peak_hz=float(res.x),boost_db=float(-res.fun),cut_db=float(res.fun)))
    return rows


def main():
    fs = np.geomspace(5, 100000, 190)
    max_rel_err = 0
    max_finite_audio_db = 0
    validation=[]
    least_stable_pole=-np.inf
    for kind in ['bass', 'mid', 'treble']:
        for a in [0, 0.25, 0.5, 0.75, 1]:
            for sweep in ([0, 0.5, 1] if kind == 'mid' else [0.5]):
                cc=make_eq(kind,a,sweep)
                nodal=np.array([cc.solve(f)['Y'] for f in fs])
                analytic=response(kind,fs,a,sweep)
                rel=np.max(np.abs(nodal/analytic-1))
                max_rel_err=max(max_rel_err, float(rel))
                finite=np.array([cc.solve(f,finite=True)['Y'] for f in fs])
                pp=cc.generic_finite_poles()
                least_stable_pole=max(least_stable_pole,float(np.max(pp.real)))
                sel=fs<=20000
                err=np.max(np.abs(db(finite[sel])-db(analytic[sel])))
                max_finite_audio_db=max(max_finite_audio_db,float(err))
                validation.append(dict(kind=kind,a=a,sweep=sweep,max_nodal_relative_error=float(rel),max_finite_audio_db_error=float(err)))
    assert max_rel_err<2e-5, max_rel_err
    assert max_finite_audio_db<0.1, max_finite_audio_db
    assert least_stable_pole<0, least_stable_pole
    f=np.geomspace(20,20000,1601)
    all_boost=[]
    internal=[]
    for sweep in np.linspace(0,1,21):
        hb=response('bass',f,0)
        hm=response('mid',f,0,sweep)
        ht=response('treble',f,0)
        hh=hpf_response(f)
        total=-hh*hb*hm*ht
        ix=np.argmax(np.abs(total))
        all_boost.append(dict(sweep=float(sweep),max_db=float(db(total[ix])),freq_hz=float(f[ix])))
    report={
      'status':'component-level linear model; not measured hardware',
      'k':K,
      'nominal_endpoint_db':float(db(GAIN)),
      'bass_lp_pole_hz':float(1/(2*np.pi*35700*100e-9)),
      'bass_max_setting_midpoint_hz':float(np.sqrt(GAIN)/(2*np.pi*35700*100e-9)),
      'treble_hp_pole_hz':float(1/(2*np.pi*22600*1e-9)),
      'treble_max_setting_midpoint_hz':float(1/np.sqrt(GAIN)/(2*np.pi*22600*1e-9)),
      'mid_range_hz':[float(1/(2*np.pi*11070*100e-9)),float(1/(2*np.pi*1070*100e-9))],
      'mna_max_relative_error':max_rel_err,
      'finite_generic_model_max_audio_db_error':max_finite_audio_db,
      'generic_single_pole_model_largest_pole_real_rad_per_sec':least_stable_pole,
      'low_b_hpf_db_wide':float(db(hpf_response(30.867706))),
      'low_b_hpf_db_tight':float(db(hpf_response(30.867706,True))),
      'all_boost_worst_21_sweeps':max(all_boost,key=lambda x:x['max_db']),
      'case_validation':validation,
      'all_boost_envelope':all_boost,
      'internal_headroom_maxima':internal_headroom_audit(),
      'actual_mid_peaks_with_leakage':actual_mid_peaks(),
    }
    (OUT/'eq_results.json').write_text(json.dumps(report,indent=2))

    plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
    fig,axs=plt.subplots(2,2,figsize=(11,7),constrained_layout=True)
    colors={'bass':'#1869a8','mid':'#c27b20','treble':'#17856a'}
    for kind in ['bass','mid','treble']:
        for a in [0,1]:
            axs[0,0].semilogx(f,db(response(kind,f,a,0.2)),color=colors[kind],linestyle='-' if a==0 else '--',label=kind.capitalize() if a==0 else None)
    axs[0,0].set(title='Individual EQ: maximum boost / cut',ylabel='Gain / dB',ylim=(-11,11))
    axs[0,0].legend(ncol=3,loc='lower center',fontsize=8)
    for sw in [0,0.2,0.5,1]:
        fc=1/(2*np.pi*(1070+10000*sw)*100e-9)
        axs[0,1].semilogx(f,db(response('mid',f,0,sw)),label=f'{fc:.0f} Hz')
    axs[0,1].set(title='Sweepable mid: max boost, nominal Q=1',ylim=(-.5,11),ylabel='Gain / dB')
    axs[0,1].legend(ncol=2,fontsize=8)
    for tight in [False,True]:
        axs[1,0].semilogx(f,db(hpf_response(f,tight)),label='40.29 Hz / TIGHT' if tight else '24.89 Hz / DEEP')
    axs[1,0].axvline(30.867706,color='0.5',ls=':',lw=.8,label='Low B 30.87 Hz')
    axs[1,0].set(title='Second-order high-pass filter',ylim=(-14,1),ylabel='Gain / dB')
    axs[1,0].legend(fontsize=8)
    for sw in [0,.2,.5,1]:
        y=-hpf_response(f)*response('bass',f,0)*response('mid',f,0,sw)*response('treble',f,0)
        axs[1,1].semilogx(f,db(y),label=f'Mid {1/(2*np.pi*(1070+10000*sw)*100e-9):.0f} Hz')
    axs[1,1].set(title='All EQ controls at full boost: headroom demand',ylabel='Gain / dB',ylim=(-1,14))
    axs[1,1].legend(ncol=2,fontsize=8)
    for ax in axs.flat:
        ax.grid(which='both',alpha=.17)
        ax.set(xlabel='Frequency / Hz',xlim=(20,20000))
    fig.suptitle('REV B — calculated linear response, not measured audio performance',fontsize=12)
    fig.savefig(OUT/'eq_response.png',dpi=180)
    fig.savefig(OUT/'eq_response.svg')
    print(json.dumps({k:v for k,v in report.items() if k not in ('case_validation','all_boost_envelope','internal_headroom_maxima','actual_mid_peaks_with_leakage')},indent=2))


if __name__=='__main__':
    main()
