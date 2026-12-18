"""Detect downward corner-frequency drift in synthetic RC sweeps."""
from pathlib import Path
import subprocess
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FREQ = np.array([100, 500, 800, 1000, 1500, 2500])
COLS = [f"db_{f}" for f in FREQ]
FEATURES = COLS[1:]


def response(fc):
    return -10 * np.log10(1 + (FREQ / np.asarray(fc)[..., None]) ** 2)


def simulate(seed, boards, noise):
    rng = np.random.default_rng(seed)
    # Three sweeps per board share the true corner and a gain offset.
    fc = rng.uniform(700, 1150, boards).repeat(3)
    gain = rng.normal(0, 0.7, boards).repeat(3)
    y = response(fc) + gain[:, None] + rng.normal(0, noise, (len(fc), len(FREQ)))
    frame = pd.DataFrame(y, columns=COLS)
    frame["board"] = np.arange(boards).repeat(3)
    frame["drift"] = (fc < 900).astype(int)
    return frame


def features(frame):
    # Subtract low-frequency reference to cancel constant gain offsets.
    return frame[FEATURES].sub(frame[COLS[0]], axis=0)


def export(model, x):
    scale, clf = model.steps[0][1], model.steps[1][1]
    weights = clf.coef_[0] / scale.scale_
    bias = clf.intercept_[0] - weights @ scale.mean_
    np.savetxt("model.csv", [np.r_[bias, weights]], delimiter=",",
               header="bias," + ",".join(FEATURES), comments="")
    x.to_csv("examples.csv", index=False)
    output = subprocess.check_output(
        ["java", "Score.java", "model.csv", "examples.csv"], text=True)
    scores = np.array([float(line) for line in output.splitlines()])
    expected = model.predict_proba(x)[:, 1]
    np.testing.assert_allclose(scores, expected, atol=1e-12, rtol=0)
    return np.max(abs(scores - expected))


def main():
    np.testing.assert_allclose(response(1000)[3], -3.01029995664, atol=1e-10, rtol=0)
    data = simulate(42, 1000, 0.12)
    train = data[data.board < 800]
    test = data[data.board >= 800]
    assert set(train.board).isdisjoint(test.board)
    x = features(train)
    np.testing.assert_allclose(features(train.assign(**{c: train[c]+5 for c in COLS})),
                               x, atol=1e-12)
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    model.fit(x, train.drift)
    boundary = response(900)
    lines = ["scenario,method,tn,fp,fn,tp,f1"]
    for name, frame in [("holdout", test), ("high_noise", simulate(73, 200, 0.40))]:
        inputs = features(frame)
        baseline = inputs.db_1000 < boundary[3] - boundary[0]
        for method, prediction in [("one_ratio", baseline), ("logistic", model.predict(inputs))]:
            counts = confusion_matrix(frame.drift, prediction, labels=[0, 1]).ravel()
            score = f1_score(frame.drift, prediction)
            lines.append(",".join(map(str, [name, method, *counts, f"{score:.4f}"])))
    error = export(model, features(test))
    report = "\n".join(lines) + "\n"
    Path("metrics.csv").write_text(report, encoding="utf-8")
    print(report, end="")
    print(f"Java parity: {len(test)} scores, max absolute difference {error:.3g}")


if __name__ == "__main__":
    main()
