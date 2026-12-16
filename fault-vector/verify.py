#!/usr/bin/env python3
"""Regenerate artifacts and run the project test suite."""

from pathlib import Path
import subprocess
import sys

from fault_vector import load_circuit, write_report


ROOT = Path(__file__).resolve().parent


def main() -> int:
    circuit = load_circuit(ROOT / "examples" / "safety_interlock.json")
    report = write_report(
        circuit, ROOT / "examples" / "report.json", ROOT / "examples" / "coverage.svg"
    )
    completed = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=ROOT,
        check=False,
    )
    if completed.returncode:
        return completed.returncode
    print(
        f"verified {report['detectable_faults']} detectable faults with "
        f"{len(report['selected_patterns'])} selected vectors"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
