#!/usr/bin/env python3
"""Check saved CAN artifacts without overwriting them and run the complete test suite."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from can_deadline import load_config, write_artifacts


ROOT = Path(__file__).resolve().parent


def main() -> int:
    examples = ROOT / "examples"
    with TemporaryDirectory() as tmp:
        report = write_artifacts(load_config(examples / "network.json"), Path(tmp))
        for name in ("trace.csv", "summary.json", "latency.svg"):
            saved = examples / name
            if not saved.is_file() or saved.read_bytes() != (Path(tmp) / name).read_bytes():
                print(f"Missing or stale artifact: {name}", file=sys.stderr)
                return 1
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
