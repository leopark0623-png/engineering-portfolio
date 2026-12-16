#!/usr/bin/env python3
"""Verify checked-in example outputs against a fresh build."""

from __future__ import annotations

import filecmp
from pathlib import Path
import tempfile

import demo

ROOT = Path(__file__).resolve().parent


def main() -> None:
    expected = ROOT / "examples"
    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary) / "fresh"
        old = __import__("sys").argv
        try:
            __import__("sys").argv = ["demo.py", str(output)]
            demo.main()
        finally:
            __import__("sys").argv = old
        for name in ("curves.csv", "coordination.csv", "summary.json", "report.svg"):
            if not filecmp.cmp(expected / name, output / name, shallow=False):
                raise SystemExit(f"saved example differs: {name}")
    print("4 saved example files reproduced exactly")


if __name__ == "__main__":
    main()

