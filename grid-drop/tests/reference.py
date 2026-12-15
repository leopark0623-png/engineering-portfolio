"""Independent dense reference for small, well-formed examples. Requires NumPy."""
from pathlib import Path
import json
import subprocess
import sys

import numpy as np


def parse(text):
    lines = [line.partition("#")[0].split() for line in text.splitlines()]
    shape, resistance, fixed, baseline, *commands = [row for row in lines if row]
    w, h = map(int, shape[1:])

    def node(row):
        return int(row[2]) * w + int(row[1])

    cases = {}
    for row in commands:
        if row[0] == "case":
            current = np.zeros(w*h)
            cases[row[1]] = current
        else:
            current[node(row)] = float(row[3])
    return w, h, list(map(float, resistance[1:])), node(fixed), node(baseline), cases


def verify(text, report):
    """Stamp both contacts explicitly, solve each network and audit all outputs."""
    w, h, (rx, ry, rc), fixed, baseline, loads = parse(text)
    n = w*h
    eye = np.eye(n)
    # Differences of basis vectors produce the node-to-branch incidence matrix.
    basis = eye.reshape(h, w, n)
    dx = np.diff(basis, axis=1).reshape(-1, n)
    dy = np.diff(basis, axis=0).reshape(-1, n)
    wire = dx.T @ dx / rx + dy.T @ dy / ry
    perimeter = np.ones((h, w), dtype=bool)
    perimeter[1:-1, 1:-1] = False
    perimeter.flat[fixed] = False
    sites = np.flatnonzero(perimeter).tolist()

    def require(ok, what):
        if not ok:
            raise ValueError(what)

    require((report["width"], report["height"], report["fixed"], report["baseline"]) ==
            (w, h, fixed, baseline), "design metadata differs")
    require([p["site"] for p in report["options"]] == sites, "wrong candidate set")
    require(report["solves"] == len(sites) + len(loads), "unexpected solve count")
    peaks = {}
    stats = {"networks": 0, "node_values": 0, "max_error_mv": 0.0,
             "max_kcl_a": 0.0, "max_power_error_mw": 0.0}
    for p in report["options"]:
        k = p["site"]
        feeds = eye[[fixed, k]]
        matrix = wire + feeds.T @ feeds / rc
        require(set(p["cases"]) == set(loads), "workload set differs")
        worst = 0.0
        for name, amps in loads.items():
            expected = np.linalg.solve(matrix, amps)
            result = p["cases"][name]
            drops = np.asarray(result["drop_mv"])
            require(drops.shape == (n,) and np.all(np.isfinite(drops)), "invalid map")
            error = float(np.max(np.abs(expected - drops)))
            require(error < 1e-7, f"voltage disagreement at {k}/{name}")
            peak = float(np.max(expected))
            worst = max(peak, worst)
            require(abs(peak - result["peak_mv"]) < 1e-7, "incorrect peak")
            require(0 <= result["hot_node"] < n and
                    abs(peak - expected[result["hot_node"]]) < 1e-7, "incorrect peak node")
            kcl = float(np.max(np.abs(matrix @ drops - amps)))
            require(kcl < 1e-8 and abs(kcl - result["kcl_a"]) < 1e-9, "KCL mismatch")
            require(abs((feeds @ drops).sum() / rc - amps.sum()) < 1e-8, "contact current")
            # Sum local I^2 R losses in every branch and contact.
            loss = sum(float(np.sum((a @ drops)**2)) / r
                       for a, r in ((dx, rx), (dy, ry), (feeds, rc)))
            power_error = abs(loss - result["loss_mw"])
            require(power_error < 1e-6, "power balance mismatch")
            stats["networks"] += 1
            stats["node_values"] += n
            stats["max_error_mv"] = max(stats["max_error_mv"], error)
            stats["max_kcl_a"] = max(stats["max_kcl_a"], kcl)
            stats["max_power_error_mw"] = max(stats["max_power_error_mw"], power_error)
        require(abs(worst - p["worst_mv"]) < 1e-7, "incorrect worst case")
        peaks[k] = worst
    minimum = min(peaks.values())
    selected = next(k for k, v in peaks.items() if v <= minimum + 1e-9 * max(1, minimum))
    require(report["selected"] == selected, "incorrect minimax site")
    return stats


if __name__ == "__main__":
    exe, fixture = sys.argv[1:]
    source = Path(fixture).read_text(encoding="utf-8")
    w, h, *_ = parse(source)
    if w*h > 256:
        raise SystemExit("Use the dense reference on small examples only (up to 256 nodes).")
    data = json.loads(subprocess.check_output([exe, fixture]))
    print(json.dumps(verify(source, data), indent=2))
