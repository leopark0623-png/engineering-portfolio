# PDN Sweep

PDN Sweep is an offline power-distribution-network impedance analyzer. It sweeps a synthetic lumped RLC decoupling model, identifies anti-resonance peaks, searches a discrete damping-capacitor ESR set and repeats the comparison under seeded component tolerances.

**[Open the full engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio)** · **[Download the portfolio ZIP](https://github.com/leopark0623-png/engineering-portfolio/archive/refs/heads/main.zip)**

![Synthetic PDN impedance before and after damping](examples/impedance.svg)

## Problem

Adding low-ESR capacitors at several values does not guarantee low impedance over frequency. Parallel RLC branches can form a high-Q anti-resonance that violates a target impedance even though each capacitor looks appropriate in isolation. That failure can be hidden by a parts list that reports only total capacitance.

The supplied network is **synthetic**. It contains a source, a shared plane/interconnect impedance, one 22 µF branch and two parallel 100 nF branches. The 1 kHz to 30 MHz sweep is intended to make the model, failure and damping trade-off reproducible without proprietary PCB data.

## Design choices

- **Complex impedance model.** Each capacitor is represented by series ESR, ESL and capacitance. Identical parts divide their branch impedance by count, while the source and all capacitor branches combine by complex admittance.
- **Shared interconnect.** Plane resistance and inductance are placed in series with the complete parallel network. This prevents a local branch from incorrectly bypassing the modeled interconnect.
- **Discrete damping search.** A 470 nF candidate is evaluated at seven available ESR values from 5 mΩ to 200 mΩ. The objective is the lowest maximum impedance across the full sweep rather than the deepest single resonance.
- **Deterministic tolerance trials.** A fixed seed generates 128 trials with ±20% capacitance, ±15% inductance and ±30% resistance variation. Baseline and damped networks use the same perturbation in each trial.
- **Auditable artifacts.** The tool writes every sweep point and tolerance trial to CSV, plus a machine-readable summary and dependency-free SVG plot.

The selected 40 mΩ ESR accepts a slightly higher impedance away from the original notch in exchange for strongly reducing the anti-resonance peak.

## Run

Python 3.10 or newer is sufficient. No third-party packages are required.

```sh
python3 -B pdn_sweep.py examples/network.json --output examples
python3 -B verify.py
```

The first command regenerates the [frequency sweep](examples/sweep.csv), [tolerance trials](examples/tolerance.csv), [summary](examples/summary.json) and [impedance chart](examples/impedance.svg). The second command regenerates all artifacts and runs the test suite.

## Results

The discrete search selects a 470 nF branch with 40 mΩ ESR.

| Result | Baseline | With damping |
| --- | ---: | ---: |
| Nominal peak impedance | 657.3 mΩ | 53.2 mΩ |
| Nominal peak frequency | 10.98 MHz | 6.07 MHz |
| Points at or below 80 mΩ target | 94.0% | 100.0% |
| Tolerance-trial p95 peak | 903.6 mΩ | 73.7 mΩ |
| Worst of 128 tolerance trials | 1,070.5 mΩ | 90.7 mΩ |

The nominal maximum falls by 91.9% and changes from a target failure to a target pass. The p95 tolerance result also remains below the 80 mΩ target. The single worst damped tolerance trial reaches 90.7 mΩ, which exposes the remaining margin risk rather than hiding it.

## Verification

The 18 automated tests cover:

- the series RLC capacitor equation and logarithmic sweep endpoints;
- finite complex impedance across every frequency point;
- deterministic damping selection and seeded tolerance trials;
- lower nominal and p95 peaks after damping;
- a baseline target failure followed by a damped nominal pass;
- invalid frequency ranges, capacitor values, duplicate names, tolerances and unknown fields;
- exact trial count and equality between the saved and freshly computed summary;
- byte-for-byte reproducibility of CSV, JSON and SVG artifacts;
- command-line generation of the complete artifact set.

The standalone ZIP is also executed after extraction to verify relative paths and the complete test command.

## Limits

- This is a linear lumped model. It does not include distributed plane modes, mounting-via geometry, package inductance, voltage-dependent capacitance or regulator control-loop impedance.
- Component values are illustrative and synthetic, not measured values from a physical PCB or a vendor simulation.
- The ESR search uses a finite user-supplied candidate set and does not optimize capacitance, placement or cost.
- The nominal result passes the target, but the worst tolerance trial does not. A real design would need more margin and correlation against measured S-parameters or VNA data.
- The model does not establish hardware safety, regulatory compliance or production readiness.
