#!/usr/bin/env python3
"""Check saved Edge Index artifacts and run the complete test suite."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from edge_index import write_artifacts


ROOT = Path(__file__).resolve().parent


def main() -> int:
    with TemporaryDirectory() as tmp:
        summary = write_artifacts(Path(tmp))
        for name in ("events.csv", "queries.csv", "report.svg", "summary.json"):
            saved = ROOT / "examples" / name
            if not saved.is_file() or saved.read_bytes() != (Path(tmp) / name).read_bytes():
                print(f"Missing or stale artifact: {name}", file=sys.stderr)
                return 1
    completed = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT, check=False)
    if completed.returncode:
        return completed.returncode
    print(f"verified {summary['queries']} matching queries; operation ratio {summary['operation_ratio']:.1f}x")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
