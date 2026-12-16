"""SECDED (39,32) software model and memory-scrub decision logic."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


DATA_BITS = 32
HAMMING_BITS = 38
TOTAL_BITS = 39
PARITY_POSITIONS = (1, 2, 4, 8, 16, 32)
DATA_POSITIONS = tuple(position for position in range(1, HAMMING_BITS + 1)
                       if position not in PARITY_POSITIONS)
CODEWORD_MASK = (1 << TOTAL_BITS) - 1


@dataclass(frozen=True)
class DecodeResult:
    data: int
    status: str
    syndrome: int
    corrected_codeword: int
    data_valid: bool
    scrub_write: bool


def _parity(value: int) -> int:
    return value.bit_count() & 1


def encode(data: int) -> int:
    if not 0 <= data < (1 << DATA_BITS):
        raise ValueError("data must fit in 32 bits")
    codeword = 0
    for bit, position in enumerate(DATA_POSITIONS):
        codeword |= ((data >> bit) & 1) << (position - 1)
    for parity_position in PARITY_POSITIONS:
        parity = 0
        for position in range(1, HAMMING_BITS + 1):
            if position & parity_position:
                parity ^= (codeword >> (position - 1)) & 1
        codeword |= parity << (parity_position - 1)
    codeword |= _parity(codeword) << HAMMING_BITS
    return codeword


def extract_data(codeword: int) -> int:
    data = 0
    for bit, position in enumerate(DATA_POSITIONS):
        data |= ((codeword >> (position - 1)) & 1) << bit
    return data


def decode(received: int) -> DecodeResult:
    if not 0 <= received <= CODEWORD_MASK:
        raise ValueError("codeword must fit in 39 bits")
    syndrome = 0
    for position in range(1, HAMMING_BITS + 1):
        if (received >> (position - 1)) & 1:
            syndrome ^= position
    overall_mismatch = _parity(received)
    corrected = received
    status = "clean"
    valid = True
    scrub_write = False

    if syndrome and overall_mismatch:
        if syndrome <= HAMMING_BITS:
            corrected ^= 1 << (syndrome - 1)
            status = "corrected"
            scrub_write = True
        else:
            status = "uncorrectable"
            valid = False
    elif not syndrome and overall_mismatch:
        corrected ^= 1 << HAMMING_BITS
        status = "corrected"
        scrub_write = True
    elif syndrome and not overall_mismatch:
        status = "double_error"
        valid = False

    return DecodeResult(
        data=extract_data(corrected),
        status=status,
        syndrome=syndrome,
        corrected_codeword=corrected,
        data_valid=valid,
        scrub_write=scrub_write,
    )


def scrub(codewords: Iterable[int]) -> tuple[list[int], dict[str, int]]:
    output: list[int] = []
    counts = {"clean": 0, "corrected": 0, "double_error": 0, "uncorrectable": 0}
    for codeword in codewords:
        result = decode(codeword)
        counts[result.status] += 1
        output.append(result.corrected_codeword if result.scrub_write else codeword)
    return output, counts

