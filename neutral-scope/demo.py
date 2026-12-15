"""Create deterministic four-wire synthetic examples and replay them offline."""
import argparse
import csv
from pathlib import Path

import numpy as np

from analyze import COLUMNS, analyze, read_csv


def synth(order=3, hz=60, fs=3840, count=768, b_scale=1, lag_deg=30):
    t = np.arange(count) / fs
    theta = 2*np.pi * (hz*t[:, None] + np.array([0, -1/3, 1/3]))
    volt = np.sqrt(2) * np.array([120, 120*b_scale, 120]) * np.cos(theta)
    current = np.sqrt(2) * 10 * np.cos(theta - np.deg2rad(lag_deg))
    if order:
        current += np.sqrt(2) * 2 * np.cos(order*theta + .35)
    return np.column_stack([t, volt, current])


def write(path, samples):
    with path.open("x", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows([f"{x:.12f}" for x in row] for row in samples)


def generate(out):
    out.mkdir(parents=True, exist_ok=False)
    scenarios = {"third": synth(), "fifth": synth(5), "drift": synth(5, 59.7),
                 "sag": synth(0, b_scale=.9)}
    write(out / "short.csv", synth(fs=2400, count=240))
    metrics = []
    for name, samples in scenarios.items():
        path = out / (name + ".csv")
        write(path, samples)
        report = analyze(read_csv(path))
        metrics.append([name, report["frequency_hz"], report["phases"]["A"]["i_thd_pct"],
                        report["neutral_sample_rms_a"], report["neutral_model_ac_rms_a"],
                        report["negative_over_positive_pct"], report["total_active_w"]])
    with (out / "summary.csv").open("x", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp, lineterminator="\n")
        writer.writerow(["case", "fit_hz", "phase_a_thd_pct", "neutral_sample_a",
                         "neutral_model_ac_a", "negative_over_positive_pct", "sample_power_w"])
        for name, *values in metrics:
            writer.writerow([name, *(f"{x:.6f}" for x in values)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for synthetic captures and summary")
    generate(parser.parse_args().output)
