#!/usr/bin/env python3
"""Regenerate PDN artifacts and run the automated checks."""

from pathlib import Path
import subprocess
import sys

from pdn_sweep import load_config, write_artifacts


ROOT = Path(__file__).resolve().parent


def main() -> int:
    report = write_artifacts(load_config(ROOT / "examples" / "network.json"), ROOT / "examples")
    completed = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=ROOT,
        check=False,
    )
    if completed.returncode:
        return completed.returncode
    baseline = report["nominal"]["baseline"]["peak_impedance_ohm"]
    damped = report["nominal"]["damped"]["peak_impedance_ohm"]
    print(f"verified nominal peak {baseline:.4f} -> {damped:.4f} ohm")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
