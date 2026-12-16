#!/usr/bin/env python3
"""Regenerate BuckLoop artifacts and run the automated checks."""

from pathlib import Path
import subprocess
import sys

from buck_loop import load_config, write_artifacts


ROOT = Path(__file__).resolve().parent


def main() -> int:
    report = write_artifacts(load_config(ROOT / "examples" / "config.json"), ROOT / "examples")
    completed = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=ROOT,
        check=False,
    )
    if completed.returncode:
        return completed.returncode
    closed = report["closed_loop_pi"]
    print(
        f"verified PI final voltage {closed['final_voltage_v']:.4f} V and "
        f"peak deviation {closed['peak_deviation_v']:.4f} V"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
