# Precharge Guard

Precharge Guard is an offline model of a high-voltage DC-link startup sequence. It combines a C++17 controller/plant executable with an independent Python implementation to check when the main contactor may close and how four abnormal conditions are rejected.

[Integrated portfolio](https://github.com/leopark0623-png/engineering-portfolio/tree/main/precharge-guard) · [Download this project](https://github.com/leopark0623-png/precharge-guard/archive/refs/heads/main.zip)

## Problem

Closing a main contactor directly onto an uncharged DC-link capacitor produces a large current. A precharge resistor limits that current while the capacitor voltage rises, but the controller must not assume that every rising or non-rising voltage is safe. It needs separate responses for an open resistor, a shorted bus, a welded main contactor and a misleading sensor.

## Design choices

The synthetic example uses a 400 V source, 2 mF DC-link capacitor, 50 ohm precharge resistor and 1 ms control interval. The controller closes the main path only after measured bus voltage reaches 90% of source voltage and current falls to 1 A or less. It trips when current remains above 7 A for 20 samples, times out after 500 ms and checks for more than 20 V on the supposedly disconnected bus. The persistence rule separates the expected initial RC current from a sustained short.

`model.py` uses an exact discrete RC update. `src/precharge_guard.cpp` independently implements the same requirements and is compiled with warnings treated as errors. `verify.py` compares state, fault, event time, current and final voltage for every scenario.

## Run

```sh
python3 -B verify.py
python3 -B -m unittest discover -s tests -v
```

The verification command regenerates five complete CSV traces, `examples/summary.csv`, `examples/summary.json` and the SVG report.

## Results

![Synthetic precharge scenario comparison](examples/report.svg)

The normal sequence reaches the 90% voltage and low-current criteria before closing the main contactor. The negative cases demonstrate overcurrent, timeout and welded-contactor decisions rather than merely showing successful startup. Exact event times and peak currents are recorded in `examples/summary.csv`.

## Verification

Tests cover normal startup, open resistor, shorted bus, welded main contactor, stuck voltage feedback, invalid configuration, deterministic replay, artifact labeling and exact agreement between the C++ and Python result sets.

## Limits

All voltages, currents and faults are synthetic. This project does not drive contactors or interact with a real high-voltage system. The plant omits inductance, contact bounce, arc behavior, isolation monitoring, measurement noise, thermal limits and component tolerances. Thresholds are illustrative rather than vehicle- or product-qualified. Hardware use would require a hazard analysis, redundant shutdown path, appropriately rated components, isolation, calibrated sensing and review against the applicable safety standards.
