"""Small Modified Nodal Analysis DC solver with partial pivoting."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class Element:
    name: str
    positive: str
    negative: str
    value: float


@dataclass(frozen=True)
class Solution:
    values: dict[str, float]
    residual_inf: float
    elimination_updates: int


def parse_netlist(text: str) -> list[Element]:
    elements: list[Element] = []
    names: set[str] = set()
    for line_number, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 4:
            raise ValueError(f"line {line_number}: expected NAME NODE+ NODE- VALUE")
        name, positive, negative, token = parts
        kind = name[0].upper()
        if kind not in {"R", "I", "V"}:
            raise ValueError(f"line {line_number}: unsupported element {name}")
        if name in names:
            raise ValueError(f"line {line_number}: duplicate element name {name}")
        try:
            value = float(token)
        except ValueError as error:
            raise ValueError(f"line {line_number}: invalid numeric value") from error
        if not math.isfinite(value):
            raise ValueError(f"line {line_number}: value must be finite")
        if kind == "R" and value <= 0:
            raise ValueError(f"line {line_number}: resistance must be positive")
        names.add(name)
        elements.append(Element(name, positive, negative, value))
    if not elements:
        raise ValueError("netlist is empty")
    return elements


def load_netlist(path: str | Path) -> list[Element]:
    return parse_netlist(Path(path).read_text(encoding="utf-8"))


def assemble(elements: Sequence[Element]) -> tuple[list[list[float]], list[float], list[str]]:
    node_names = sorted({node for e in elements for node in (e.positive, e.negative) if node != "0"})
    voltage_sources = [e for e in elements if e.name[0].upper() == "V"]
    labels = [f"V({node})" for node in node_names] + [f"I({e.name})" for e in voltage_sources]
    node_index = {node: index for index, node in enumerate(node_names)}
    size = len(labels)
    matrix = [[0.0] * size for _ in range(size)]
    rhs = [0.0] * size

    def node(node_name: str) -> int | None:
        return None if node_name == "0" else node_index[node_name]

    source_index = 0
    for element in elements:
        kind = element.name[0].upper()
        positive, negative = node(element.positive), node(element.negative)
        if kind == "R":
            conductance = 1.0 / element.value
            if positive is not None:
                matrix[positive][positive] += conductance
            if negative is not None:
                matrix[negative][negative] += conductance
            if positive is not None and negative is not None:
                matrix[positive][negative] -= conductance
                matrix[negative][positive] -= conductance
        elif kind == "I":
            if positive is not None:
                rhs[positive] -= element.value
            if negative is not None:
                rhs[negative] += element.value
        else:
            column = len(node_names) + source_index
            source_index += 1
            if positive is not None:
                matrix[positive][column] += 1.0
                matrix[column][positive] += 1.0
            if negative is not None:
                matrix[negative][column] -= 1.0
                matrix[column][negative] -= 1.0
            rhs[column] = element.value
    return matrix, rhs, labels


def gaussian_solve(matrix: Sequence[Sequence[float]], rhs: Sequence[float],
                   pivot_tolerance: float = 1e-12) -> tuple[list[float], int]:
    size = len(rhs)
    if size == 0:
        raise ValueError("circuit has no unknowns")
    augmented = [list(row) + [float(rhs[index])] for index, row in enumerate(matrix)]
    updates = 0
    for pivot in range(size):
        best = max(range(pivot, size), key=lambda row: abs(augmented[row][pivot]))
        if abs(augmented[best][pivot]) <= pivot_tolerance:
            raise ValueError("singular or floating circuit")
        augmented[pivot], augmented[best] = augmented[best], augmented[pivot]
        for row in range(pivot + 1, size):
            factor = augmented[row][pivot] / augmented[pivot][pivot]
            augmented[row][pivot] = 0.0
            for column in range(pivot + 1, size + 1):
                augmented[row][column] -= factor * augmented[pivot][column]
                updates += 1

    result = [0.0] * size
    for row in range(size - 1, -1, -1):
        total = augmented[row][size]
        for column in range(row + 1, size):
            total -= augmented[row][column] * result[column]
            updates += 1
        result[row] = total / augmented[row][row]
    return result, updates


def solve(elements: Sequence[Element]) -> Solution:
    matrix, rhs, labels = assemble(elements)
    values, updates = gaussian_solve(matrix, rhs)
    residual = max(
        abs(sum(coefficient * value for coefficient, value in zip(row, values)) - target)
        for row, target in zip(matrix, rhs)
    )
    return Solution(dict(zip(labels, values)), residual, updates)

