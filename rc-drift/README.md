# RC Drift | From Python training to Java inference

Can five gain ratios flag a low cutoff frequency more reliably than one? This experiment uses a simulated first-order RC low-pass filter with a nominal 1 kHz corner. A sweep is positive when the true corner falls below 900 Hz. The test covers downward drift only.

## Results

Each row summarizes 600 synthetic sweeps from 200 boards. F1 refers to the low-corner class.

| Noise (dB RMS) | Detector | False alarms | Missed low corners | F1 |
|---|---|---:|---:|---:|
| 0.12 | Single ratio | 19 | 18 | 0.9301 |
| 0.12 | Logistic regression | 10 | 10 | 0.9621 |
| 0.40 | Single ratio | 52 | 52 | 0.8194 |
| 0.40 | Logistic regression | 29 | 34 | 0.8897 |

On the standard holdout, using five ratios reduced errors from 37 to 20. Under higher noise the model still missed 34 of 288 positive sweeps. An engineering deployment would need measured sweeps, an agreed cost for missed faults and a comparison against a full curve fit.

[Confusion counts](metrics.csv) · [Training and evaluation](experiment.py) · [Java scorer](Score.java)

## Experiment design

1. Draw one corner frequency per board uniformly from 700 to 1150 Hz. Generate three sweeps per board using gain in dB of −10 log10(1 + (f/fc)²). Add a shared Gaussian gain offset with 0.7 dB standard deviation and independent Gaussian measurement noise.
2. In pandas, subtract the 100 Hz reading from every other reading. The offset cancels, but the shared reference introduces correlated noise. The baseline compares the 1 kHz ratio against the theoretical ratio at a 900 Hz corner.
3. Reserve 200 of 1,000 boards before fitting the scaler and logistic regression. Keep all repeats together. Train on 2,400 sweeps using only the five ratios. Classify at 0.5. Generate a separate higher-noise population with a second seed.
4. Fold the scaler into the fitted coefficients and export a CSV. Java computes the sigmoid of the weighted sum. The Python experiment checks all 600 holdout scores against scikit-learn with absolute tolerance 1e-12.

The scores describe a synthetic population. Repeats from one board are correlated. The model cannot distinguish resistor changes from capacitor changes or establish performance on physical hardware.

## Reproduce

Tested with Python 3.12 and OpenJDK 21. Run in this directory in a fresh Python environment.

```sh
python -m pip install -r requirements.txt
python experiment.py
```

The experiment regenerates model.csv, examples.csv and metrics.csv. It checks the −3 dB corner, offset cancellation, disjoint boards and Python/Java agreement. Two local runs produced identical CSV files.

For inference alone, run `java Score.java model.csv examples.csv`. Each output line is the estimated probability of a low corner. The input must match the example header exactly. Supply five finite numeric dB differences relative to 100 Hz, in order of increasing frequency. The CSV reader accepts plain numeric fields without quoting.
