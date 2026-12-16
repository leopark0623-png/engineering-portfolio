#!/usr/bin/env python3
"""Regenerate artifacts, compile the generated header and run all tests."""

from pathlib import Path
import subprocess
import sys

from reg_map_lint import write_artifacts


ROOT = Path(__file__).resolve().parent


def main() -> int:
    report = write_artifacts(
        ROOT / "examples" / "device.json",
        ROOT / "examples" / "transactions.json",
        ROOT / "examples" / "broken_device.json",
        ROOT / "generated",
    )
    compile_result = subprocess.run(
        ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", str(ROOT / "examples" / "smoke.c"), "-o", str(ROOT / "generated" / "smoke")],
        cwd=ROOT,
        check=False,
    )
    tests = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=ROOT,
        check=False,
    )
    if compile_result.returncode or tests.returncode:
        return 1
    print(f"verified {report['registers']} registers, {report['fields']} fields, {report['transactions']} transactions; caught {report['broken_spec_errors']} broken-spec errors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
