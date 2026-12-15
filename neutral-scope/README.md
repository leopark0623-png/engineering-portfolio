# NeutralScope

**Can two loads have the same phase current distortion and draw different neutral currents?** In the synthetic example below, each phase has a 10 A fundamental and a 2 A harmonic. The phase current total harmonic distortion (THD) is 20% in both cases. The neutral carries 6 A RMS in one case and almost zero in the other.

NeutralScope reads a synchronized six-channel CSV, fits the line frequency and harmonic phasors, and reports neutral current, voltage unbalance and active power. Everything runs offline.

[Input example](examples/short.csv) · [Four-case summary](examples/summary.csv) · [Analyzer](analyze.py) · [Tests](tests/test_power.py)

![At 20% phase current THD, three in-phase third harmonics sum to 6 A. The fifth harmonics form a closed triangle and cancel.](examples/comparison.svg)

## Reproduce the analysis

Use Python 3.10+ with NumPy and SciPy. From this folder, run the following commands in a POSIX shell. The first command limits thread overhead for small matrices.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -B analyze.py examples/short.csv
out=$(mktemp -d)
python3 -B demo.py "$out/cases"
python3 -B analyze.py "$out/cases/drift.csv" --nominal 60
python3 -B plot.py "$out/cases"
python3 -B -m unittest discover -s tests -v
```

The [generator](demo.py) writes four 0.2 s records at 3,840 samples/s, a summary CSV and a 0.1 s example at 2,400 samples/s. It requires a new output folder. The [figure script](plot.py) uses the two standard 60 Hz captures to recreate the SVG and refuses to overwrite it. For other data, use the analyzer directly. It prints JSON to standard output and returns status 2 for input or fitting errors. Inspect the `flags` array even on a successful run.

## Interpreting the experiment

The model uses a four-wire system, 120 V RMS line-to-neutral and a 30° lagging current fundamental. Phase angles are 0°, −120° and +120°. Each current waveform is a time-shifted copy of the others. A harmonic of order h therefore rotates by h times the fundamental phase shift. The arrows show the three harmonic phasors rotated together so that A points right.

| Synthetic case | Fitted frequency | A-phase current THD | Neutral RMS from samples | Negative / positive voltage |
| --- | ---: | ---: | ---: | ---: |
| 2 A third harmonic | 60 Hz | 20% | 6 A | 0% |
| 2 A fifth harmonic | 60 Hz | 20% | ≈ 0 A | 0% |
| Fifth harmonic off the nominal frequency | 59.7 Hz | 20% | ≈ 0 A | 0% |
| Phase B at 108 V, sinusoidal currents | 60 Hz | ≈ 0% | ≈ 0 A | 3.448% |

At the third harmonic, 3 × 120° is a full turn. All three 2 A vectors align. At the fifth harmonic, the effective separations are 120° and the sum cancels. This depends on the relative angles and equal amplitudes in the example. THD contains no cross-phase angle information.

**A failure case.** The 59.7 Hz record spans 11.94 cycles. Sampling the rectangular-window FFT at 60, 120, …, 900 Hz gives **17.45%** current THD on phase A. Fitting a common frequency and all harmonic pairs gives **20.00%**, matching the injected ratio. The [fixed-bin comparison](tests/test_power.py) is deliberately simple. The extra least-squares solves cost more than reading fixed bins.

## Method and input contract

- Supply columns `time_s,va_v,vb_v,vc_v,ia_a,ib_a,ic_a` in that order. Voltages reference neutral. Positive currents point toward the load. All six samples in a row must share a timestamp. No missing rows, interpolation or channel realignment.
- Provide 200–4,096 samples over 0.10–0.50 s using duration N × Δt. Use relative seconds within ±1,000,000 and finite channel values within ±1,000,000 in volts or amperes. Step deviations may be at most 0.01% of the mean interval. Choose `--nominal 50` or `--nominal 60`. Sampling must exceed twice the highest modeled harmonic over the full frequency search band.
- The analyzer tries 17 evenly spaced frequencies within ±1 Hz of nominal, then refines the best interval by minimizing voltage residual energy. An optimum within 1 µHz of the search edge is rejected. This is a local estimate for a stationary record.
- At the fitted frequency, one least-squares basis with DC and sine/cosine pairs through order 15 fits all channels. A cosine coefficient c and sine coefficient s become the RMS phasor `(c − j s) / √2`. The harmonic arrays use A, B, C order. THD is 100 times the root-sum-square of orders 2–15 divided by the fundamental RMS.
- The sample neutral is `−(iA + iB + iC)`. Its RMS includes any offset, noise and out-of-model energy. The fitted AC estimate sums the phase phasors at each order first, then combines the orders by root-sum-square. This represents a complete period. For a non-integer record the sample mean need not equal physical DC. Total active power is the sample mean of the sum of the three instantaneous voltage-current products.
- For `a = exp(j 2π/3)`, positive and negative voltage sequences use the respective weights `(1, a, a²)/3` and `(1, a², a)/3`. The zero sequence is the phase average. A ratio with a denominator at or below 10⁻⁶ in the input unit becomes JSON `null` with a flag. The analyzer also flags dominant negative sequence and channel residual RMS above the greater of 10⁻⁶ and 1% of fundamental RMS. These are diagnostic choices.

## Verification and limits

All 19 automated tests passed on the development host. Independent checks include an inverse-FFT fixture with 90 harmonic magnitudes across six channels, a direct time-domain neutral sum, the analytical power of a balanced sinusoidal load and a one-phase voltage reduction with 4 V negative and 116 V positive sequence. Other tests cover reversed order, missing current, DC offsets, interharmonics, seeded noise, irregular timestamps, insufficient sample rate and invalid CSV input.

The examples are synthetic. No hardware, field recordings or compliance testing were involved. The neutral estimate assumes one shared return path. A missing channel, channel skew, alternate return paths or sensor errors can invalidate it. The model assumes one constant frequency per window and excludes harmonics above order 15 from THD. It cannot undo aliasing or diagnose the physical cause of an imbalance.
