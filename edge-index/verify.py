#!/usr/bin/env python3
"""Regenerate Edge Index artifacts and run the complete test suite."""

from pathlib import Path
import subprocess
import sys

from edge_index import write_artifacts


ROOT = Path(__file__).resolve().parent


def main() -> int:
    summary = write_artifacts(ROOT / "examples")
    completed = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT, check=False)
    if completed.returncode:
        return completed.returncode
    print(f"verified {summary['queries']} matching queries; operation ratio {summary['operation_ratio']:.1f}x")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
