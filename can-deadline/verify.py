#!/usr/bin/env python3
"""Regenerate CAN artifacts and run the complete test suite."""

from pathlib import Path
import subprocess
import sys

from can_deadline import load_config, write_artifacts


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
    print(
        f"verified {report['baseline']['deadline_misses']} -> "
        f"{report['planned']['deadline_misses']} deadline misses"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
