# BuckLoop

BuckLoop is an offline load-step simulator for a voltage-mode buck converter. It compares a fixed initial duty cycle with a sampled PI controller on the same averaged continuous-conduction plant.

**[Open the full engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio)** · **[Download the portfolio ZIP](https://github.com/leopark0623-png/engineering-portfolio/archive/refs/heads/main.zip)**

![Fixed-duty and PI-controlled synthetic load-step response](examples/response.svg)

## Problem

A nominal duty ratio of Vout/Vin ignores winding and switch-path resistance. It can also hide what happens when load current changes. BuckLoop makes the transient and controller trade-offs reproducible without requiring hardware.

The included **synthetic** example starts at 12 V input, 5 V output and a 5 Ω load. At 10 ms, the load changes to 2.5 Ω. A 100 µH inductor, 470 µF capacitor and 0.22 Ω series resistance form the averaged plant.

## Design choices

- **Averaged state-space plant.** Inductor current and capacitor voltage follow the continuous-conduction differential equations. The model includes one lumped series resistance so fixed duty has a realistic DC load error.
- **Fourth-order Runge–Kutta integration.** The plant uses a 2 µs integration interval. A separate test repeats the run at 1 µs and compares every aligned output sample.
- **Sampled controller.** The PI controller updates every 20 µs while the plant continues between updates. Duty is limited to 0.02–0.95.
- **Conditional integration.** The controller stops accumulating error when saturation would push the integrator farther into a limit, but permits integration that moves it out of saturation.
- **Explicit failure condition.** A requested operating point is flagged when its calculated steady-state duty lies outside the configured duty range.

This separation exposes the effect of plant integration, controller sampling and actuator limits instead of treating the system as one continuous transfer function.

## Run

Python 3.10 or newer is sufficient. No third-party packages are required.

\`\`\`sh
python3 -B buck_loop.py examples/config.json --output examples
python3 -B verify.py
\`\`\`

The first command regenerates the [response CSV](examples/response.csv), [summary JSON](examples/summary.json) and [SVG comparison](examples/response.svg). The second command regenerates those artifacts and runs all automated checks.

## Results

| Metric after the 10 ms load step | Fixed initial duty | Sampled PI |
| --- | ---: | ---: |
| Minimum output | 4.559 V | 4.690 V |
| Final output | 4.798 V | 5.000 V |
| Peak deviation from 5 V | 0.441 V | 0.310 V |
| 1% settling time | Did not settle | 2.246 ms |
| Maximum inductor current | 2.241 A | 2.660 A |

The PI controller removes the modeled DC error and reduces peak voltage deviation by **29.7%**, but it produces a higher current peak. That is an engineering trade-off rather than an unconditional improvement.

The saved example remains inside its duty limits. An automated error case raises the reference and lowers the load until the required duty exceeds the configured maximum; the report then marks the reference as unreachable and confirms controller saturation.

## Verification

The 18 tests cover:

- exact preservation of the analytical pre-step equilibrium;
- fixed-duty final voltage against the independent DC equation;
- 2 µs versus 1 µs Runge–Kutta convergence;
- PI final-error and peak-deviation improvement;
- controller duty limits and an unreachable-reference saturation case;
- invalid components, duty limits, sample periods and configuration fields;
- deterministic CSV, JSON and SVG regeneration;
- equality between the saved summary and a fresh simulation.

The ZIP package is also executed after extraction so relative paths and project-level verification are checked independently.

## Limits

- The converter is an averaged continuous-conduction model. Switching ripple, discontinuous conduction, dead time, diode recovery and PWM quantization are not represented.
- One series resistance represents several physical losses. Temperature, component tolerance and nonlinear magnetic effects are outside scope.
- The PI gains are an illustrative stable setting, not a proof of robust stability over production variation.
- The circuit and load step are synthetic. Results are simulated rather than measured, and the project does not claim hardware validation or certification.
- Physical design would additionally require switch ratings, thermal analysis, compensation measurements, EMI review and protection design.
