"""Synthetic single-fault model and diagnostic table for an 8-wire harness."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Iterable, Sequence


WIRE_COUNT = 8
TEST_COUNT = 4
DEFAULT_CODES = tuple(range(1, WIRE_COUNT + 1))


@dataclass(frozen=True, order=True)
class Fault:
    kind: str
    a: int = -1
    b: int = -1

    @property
    def label(self) -> str:
        if self.kind == "healthy":
            return "healthy"
        if self.kind == "open":
            return f"open:{self.a}"
        return f"{self.kind}:{self.a}-{self.b}"


def fault_catalog(wire_count: int = WIRE_COUNT) -> list[Fault]:
    faults = [Fault("healthy")]
    faults.extend(Fault("open", i) for i in range(wire_count))
    faults.extend(Fault("short", i, j) for i, j in combinations(range(wire_count), 2))
    faults.extend(Fault("swap", i, j) for i, j in combinations(range(wire_count), 2))
    return faults


def validate_codes(codes: Sequence[int], test_count: int = TEST_COUNT) -> None:
    if len(codes) != WIRE_COUNT:
        raise ValueError(f"expected {WIRE_COUNT} conductor codes")
    if len(set(codes)) != len(codes):
        raise ValueError("conductor codes must be distinct")
    if any(code <= 0 or code >= (1 << test_count) for code in codes):
        raise ValueError("codes must be nonzero and fit inside the test count")


def drive_patterns(codes: Sequence[int] = DEFAULT_CODES,
                   test_count: int = TEST_COUNT) -> tuple[int, ...]:
    validate_codes(codes, test_count)
    return tuple(
        sum(((code >> test) & 1) << wire for wire, code in enumerate(codes))
        for test in range(test_count)
    )


def simulate_signature(fault: Fault,
                       codes: Sequence[int] = DEFAULT_CODES,
                       test_count: int = TEST_COUNT) -> int:
    """Pack destination readings as test-major bits in one integer."""
    validate_codes(codes, test_count)
    if fault.kind not in {"healthy", "open", "short", "swap"}:
        raise ValueError(f"unsupported fault kind: {fault.kind}")
    if fault.kind != "healthy" and not 0 <= fault.a < WIRE_COUNT:
        raise ValueError("fault conductor index is out of range")
    if fault.kind in {"short", "swap"}:
        if not 0 <= fault.b < WIRE_COUNT or fault.a >= fault.b:
            raise ValueError("two-conductor faults require ordered distinct indices")

    signature = 0
    for test in range(test_count):
        healthy = [(code >> test) & 1 for code in codes]
        observed = healthy.copy()
        if fault.kind == "open":
            observed[fault.a] = 0
        elif fault.kind == "short":
            merged = healthy[fault.a] | healthy[fault.b]
            observed[fault.a] = merged
            observed[fault.b] = merged
        elif fault.kind == "swap":
            observed[fault.a], observed[fault.b] = observed[fault.b], observed[fault.a]
        for wire, value in enumerate(observed):
            signature |= value << (test * WIRE_COUNT + wire)
    return signature


def diagnostic_table(codes: Sequence[int] = DEFAULT_CODES,
                     test_count: int = TEST_COUNT) -> dict[int, Fault]:
    table: dict[int, Fault] = {}
    for fault in fault_catalog():
        signature = simulate_signature(fault, codes, test_count)
        if signature in table:
            raise ValueError(f"ambiguous signatures: {table[signature]} and {fault}")
        table[signature] = fault
    return table


def diagnose(signature: int,
             codes: Sequence[int] = DEFAULT_CODES,
             test_count: int = TEST_COUNT) -> Fault | None:
    return diagnostic_table(codes, test_count).get(signature)


def minimum_test_lower_bound(wire_count: int = WIRE_COUNT) -> int:
    """Smallest m with at least wire_count distinct nonzero m-bit codes."""
    tests = 0
    while (1 << tests) - 1 < wire_count:
        tests += 1
    return tests

