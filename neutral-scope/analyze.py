"""Estimate three-phase harmonic phasors from synchronous offline captures."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

COLUMNS = ("time_s", "va_v", "vb_v", "vc_v", "ia_a", "ib_a", "ic_a")
MAX_ORDER = 15
EPS = 1e-6


def read_csv(path):
    with Path(path).open(encoding="utf-8", newline="") as source:
        rows = csv.reader(source, strict=True)
        if next(rows, []) != list(COLUMNS):
            raise ValueError("expected CSV header " + ",".join(COLUMNS))
        result = []
        for n, row in enumerate(rows, 2):
            if len(row) != 7 or n > 4097:
                raise ValueError(f"row {n} must have seven fields, maximum 4096 samples")
            try:
                result.append([float(v) for v in row])
            except ValueError as exc:
                raise ValueError(f"invalid number on row {n}") from exc
    return np.asarray(result, dtype=float)


def validated(data, nominal):
    x = np.asarray(data, dtype=float)
    if nominal not in (50, 60):
        raise ValueError("nominal frequency must be 50 or 60 Hz")
    if x.ndim != 2 or x.shape[1] != 7 or not 200 <= len(x) <= 4096:
        raise ValueError("expected 200 to 4096 rows with seven columns")
    if not np.isfinite(x).all() or np.max(np.abs(x[:, 1:])) > 1e6:
        raise ValueError("non-finite or out-of-range signal")
    if np.max(np.abs(x[:, 0])) > 1e6:
        raise ValueError("use relative timestamps")
    t = x[:, 0] - x[0, 0]
    dt = t[-1] / (len(t) - 1)
    if dt <= 0 or np.max(np.abs(np.diff(t) - dt)) > 1e-4 * dt:
        raise ValueError("timestamps must be increasing and equally spaced")
    if not 0.1 - 1e-10 <= len(t)*dt <= 0.5 + 1e-10:
        raise ValueError("expected 0.10 to 0.50 seconds of samples")
    if 1/dt <= 2 * MAX_ORDER * (nominal + 1) + 1e-6:
        raise ValueError("insufficient sample rate for the highest fitted frequency")
    return t, x[:, 1:], 1/dt


def basis(t, hz):
    angles = (2*np.pi*hz*t[:, None]) * np.arange(1, MAX_ORDER + 1)
    return np.column_stack((np.ones(len(t)), np.cos(angles), np.sin(angles)))


def fit(t, channels, hz):
    design = basis(t, hz)
    coeff, _, rank, _ = np.linalg.lstsq(design, channels, rcond=None)
    if rank != design.shape[1]:
        raise ValueError("rank-deficient harmonic fit")
    return coeff, channels - design @ coeff


def frequency(t, volts, nominal):
    # A coarse scan brackets the best voltage fit before the local search.
    def cost(hz):
        _, error = fit(t, volts, hz)
        return float(np.sum(error * error))

    grid = np.linspace(nominal-1, nominal+1, 17)
    best = int(np.argmin([cost(f) for f in grid]))
    interval = (grid[max(0, best-1)], grid[min(len(grid)-1, best+1)])
    # Search in offsets. This keeps the relative stopping term small near 60 Hz.
    center = grid[best]
    result = minimize_scalar(lambda df: cost(center + df), method="bounded",
                             bounds=(interval[0]-center, interval[1]-center),
                             options={"xatol": 1e-10})
    if not result.success:
        raise ValueError("frequency search failed")
    hz = float(center + result.x)
    if abs(hz - nominal) >= 1 - 1e-6:
        raise ValueError("frequency at search boundary, check nominal frequency")
    return hz


def rms(x):
    return np.sqrt(np.mean(x*x, axis=0))


def ratio(top, bottom):
    return float(top / bottom) if bottom > EPS else None


def sequences(abc):
    a = np.exp(2j*np.pi/3)
    x, y, z = abc
    return np.abs([(x+y+z)/3, (x+a*y+a*a*z)/3, (x+a*a*y+a*z)/3])


def analyze(data, nominal=60):
    t, channels, fs = validated(data, nominal)
    volts, amps = channels[:, :3], channels[:, 3:]
    if np.max(np.std(volts, axis=0)) <= EPS:
        raise ValueError("missing AC voltage reference")
    hz = frequency(t, volts, nominal)
    coeff, error = fit(t, channels, hz)
    # With a cosine reference, Re{(c - j*s) exp(j*w*t)} = c*cos + s*sin.
    ph = (coeff[1:MAX_ORDER+1] - 1j*coeff[MAX_ORDER+1:]) / np.sqrt(2)
    mag = np.abs(ph)
    if max(mag[0, :3]) <= EPS:
        raise ValueError("missing voltage fundamental")
    zero, pos, neg = sequences(ph[0, :3])
    neutral = -ph[:, 3:].sum(axis=1)
    observed = -amps.sum(axis=1)
    phases = {}
    flags = []
    residual = rms(error)
    for k, label in enumerate("ABC"):
        phase = {}
        for idx, kind in ((k, "v"), (k+3, "i")):
            base = mag[0, idx]
            phase[kind + "_rms"] = float(rms(channels[:, idx]))
            phase[kind + "_fund_rms"] = float(base)
            phase[kind + "_thd_pct"] = ratio(100*np.linalg.norm(mag[1:, idx]), base)
            phase[kind + "_residual_rms"] = float(residual[idx])
            if base <= EPS:
                flags.append(f"{label}_{kind}_no_fundamental")
            if residual[idx] > max(EPS, .01 * base):
                flags.append(f"{label}_{kind}_high_residual")
        phase["active_w"] = float(np.mean(volts[:, k] * amps[:, k]))
        phases[label] = phase

    if pos <= EPS:
        flags.append("positive_sequence_too_small")
    if neg > pos:
        flags.append("negative_sequence_dominant")
    harmonics = [{"order": i+1, "v_rms": row[:3].tolist(), "i_rms": row[3:].tolist(),
                  "neutral_rms_a": float(abs(neutral[i]))} for i, row in enumerate(mag)]
    return {
        "samples": len(t), "sample_rate_hz": float(fs), "frequency_hz": hz,
        "phases": phases, "total_active_w": sum(p["active_w"] for p in phases.values()),
        "fundamental_v": {"zero": float(zero), "positive": float(pos), "negative": float(neg)},
        "negative_over_positive_pct": ratio(100*neg, pos),
        "neutral_sample_rms_a": float(rms(observed)),
        "neutral_sample_mean_a": float(np.mean(observed)),
        "neutral_model_ac_rms_a": float(np.linalg.norm(neutral)),
        "harmonics": harmonics, "flags": flags,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--nominal", type=int, choices=(50, 60), default=60)
    args = parser.parse_args()
    try:
        report = analyze(read_csv(args.capture), args.nominal)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (ValueError, OSError, csv.Error, np.linalg.LinAlgError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
