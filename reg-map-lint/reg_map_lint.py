#!/usr/bin/env python3
"""Strict register-map linter, transaction model and C-header generator."""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path


IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
ACCESS = {"rw", "ro", "w1c"}


def integer(value: int | str) -> int:
    if isinstance(value, bool):
        raise ValueError("boolean is not an integer value")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value, 0)
    raise ValueError("integer values must be numbers or base-prefixed strings")


@dataclass(frozen=True)
class Field:
    name: str
    lsb: int
    width: int
    access: str
    reset: int

    @property
    def value_mask(self) -> int:
        return (1 << self.width) - 1

    @property
    def mask(self) -> int:
        return self.value_mask << self.lsb


@dataclass(frozen=True)
class Register:
    name: str
    offset: int
    reset: int
    fields: tuple[Field, ...]


@dataclass(frozen=True)
class Spec:
    peripheral: str
    base_address: int
    word_size_bits: int
    registers: tuple[Register, ...]

    @property
    def word_bytes(self) -> int:
        return self.word_size_bits // 8

    @property
    def word_mask(self) -> int:
        return (1 << self.word_size_bits) - 1


def _strict_keys(row: dict, allowed: set[str], path: str) -> None:
    unknown = set(row) - allowed
    if unknown:
        raise ValueError(f"{path} has unknown key {sorted(unknown)[0]}")


def load_spec(path: str | Path) -> Spec:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("specification must be an object")
    _strict_keys(raw, {"peripheral", "base_address", "word_size_bits", "registers"}, "spec")
    registers = []
    for ri, register_row in enumerate(raw["registers"]):
        _strict_keys(register_row, {"name", "offset", "reset", "fields"}, f"register {ri}")
        fields = []
        for fi, field_row in enumerate(register_row["fields"]):
            _strict_keys(field_row, {"name", "lsb", "width", "access", "reset"}, f"field {ri}:{fi}")
            values = dict(field_row)
            values["reset"] = integer(values["reset"])
            fields.append(Field(**values))
        registers.append(
            Register(
                name=register_row["name"],
                offset=integer(register_row["offset"]),
                reset=integer(register_row["reset"]),
                fields=tuple(fields),
            )
        )
    return Spec(
        peripheral=raw["peripheral"],
        base_address=integer(raw["base_address"]),
        word_size_bits=raw["word_size_bits"],
        registers=tuple(registers),
    )


def issue(code: str, path: str, message: str) -> dict[str, str]:
    return {"severity": "error", "code": code, "path": path, "message": message}


def lint(spec: Spec) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    if not IDENTIFIER.fullmatch(spec.peripheral):
        issues.append(issue("identifier", "peripheral", "must be a C identifier"))
    if spec.word_size_bits not in {8, 16, 32, 64}:
        issues.append(issue("word_size", "word_size_bits", "must be 8, 16, 32 or 64"))
        return issues
    if spec.base_address < 0 or spec.base_address % spec.word_bytes:
        issues.append(issue("base_alignment", "base_address", "must be non-negative and word aligned"))
    names: set[str] = set()
    offsets: set[int] = set()
    for register in spec.registers:
        path = f"registers.{register.name}"
        if not IDENTIFIER.fullmatch(register.name):
            issues.append(issue("identifier", path, "register name must be a C identifier"))
        if register.name in names:
            issues.append(issue("duplicate_register", path, "register name is duplicated"))
        names.add(register.name)
        if register.offset in offsets:
            issues.append(issue("duplicate_offset", path, f"offset 0x{register.offset:X} is already used"))
        offsets.add(register.offset)
        if register.offset < 0 or register.offset % spec.word_bytes:
            issues.append(issue("register_alignment", path, "offset must be non-negative and word aligned"))
        if register.reset < 0 or register.reset > spec.word_mask:
            issues.append(issue("register_reset_range", path, "reset exceeds the register width"))
        used = 0
        expected_reset = 0
        field_names: set[str] = set()
        for field in register.fields:
            field_path = f"{path}.{field.name}"
            if not IDENTIFIER.fullmatch(field.name):
                issues.append(issue("identifier", field_path, "field name must be a C identifier"))
            if field.name in field_names:
                issues.append(issue("duplicate_field", field_path, "field name is duplicated"))
            field_names.add(field.name)
            if field.access not in ACCESS:
                issues.append(issue("access", field_path, "access must be rw, ro or w1c"))
            if field.lsb < 0 or field.width <= 0 or field.lsb + field.width > spec.word_size_bits:
                issues.append(issue("field_range", field_path, "field must fit inside the register"))
                continue
            if used & field.mask:
                issues.append(issue("field_overlap", field_path, "field overlaps an earlier field"))
            used |= field.mask
            if field.reset < 0 or field.reset > field.value_mask:
                issues.append(issue("field_reset_range", field_path, "reset exceeds the field width"))
            else:
                expected_reset |= field.reset << field.lsb
        if register.reset & ~used:
            issues.append(issue("reserved_reset", path, "reserved bits are non-zero at reset"))
        if register.reset & used != expected_reset:
            issues.append(issue("reset_mismatch", path, "register reset disagrees with field resets"))
    return issues


def register_by_name(spec: Spec, name: str) -> Register:
    for register in spec.registers:
        if register.name == name:
            return register
    raise ValueError(f"unknown register {name}")


def apply_write(spec: Spec, register: Register, current: int, value: int) -> int:
    if value < 0 or value > spec.word_mask:
        raise ValueError("write value exceeds register width")
    result = current & spec.word_mask
    for field in register.fields:
        current_field = (result & field.mask) >> field.lsb
        written = (value & field.mask) >> field.lsb
        if field.access == "rw":
            updated = written
        elif field.access == "w1c":
            updated = current_field & ~written
        else:
            updated = current_field
        result = (result & ~field.mask) | ((updated & field.value_mask) << field.lsb)
    return result


def run_transactions(spec: Spec, path: str | Path) -> list[dict[str, object]]:
    transactions = json.loads(Path(path).read_text(encoding="utf-8"))
    states = {register.name: register.reset for register in spec.registers}
    rows: list[dict[str, object]] = []
    for index, transaction in enumerate(transactions):
        _strict_keys(transaction, {"op", "register", "value", "expected"}, f"transaction {index}")
        register = register_by_name(spec, transaction["register"])
        op = transaction["op"]
        before = states[register.name]
        value = integer(transaction.get("value", 0))
        if op == "write":
            states[register.name] = apply_write(spec, register, before, value)
        elif op == "inject":
            states[register.name] = (before | value) & spec.word_mask
        elif op != "read":
            raise ValueError(f"unknown transaction operation {op}")
        actual = states[register.name]
        expected = integer(transaction["expected"]) if "expected" in transaction else actual
        rows.append(
            {
                "index": index,
                "operation": op,
                "register": register.name,
                "value_hex": f"0x{value:08X}",
                "before_hex": f"0x{before:08X}",
                "actual_hex": f"0x{actual:08X}",
                "expected_hex": f"0x{expected:08X}",
                "match": actual == expected,
            }
        )
    return rows


def generate_header(spec: Spec) -> str:
    prefix = spec.peripheral.upper()
    lines = [
        "#ifndef REG_MAP_LINT_GENERATED_H",
        "#define REG_MAP_LINT_GENERATED_H",
        "",
        "#include <stdint.h>",
        "",
        f"#define {prefix}_BASE UINT32_C(0x{spec.base_address:08X})",
    ]
    for register in spec.registers:
        reg = register.name.upper()
        lines.extend(
            [
                f"#define {prefix}_{reg}_OFFSET UINT32_C(0x{register.offset:08X})",
                f"#define {prefix}_{reg}_ADDR ({prefix}_BASE + {prefix}_{reg}_OFFSET)",
                f"#define {prefix}_{reg}_RESET UINT32_C(0x{register.reset:08X})",
            ]
        )
        for field in register.fields:
            name = f"{prefix}_{reg}_{field.name.upper()}"
            lines.append(f"#define {name}_POS {field.lsb}u")
            lines.append(f"#define {name}_MASK UINT32_C(0x{field.mask:08X})")
    lines.extend(["", "#endif", ""])
    return "\n".join(lines)


def report_svg(good_errors: int, bad_errors: int, transactions: int, matches: int) -> str:
    bad_width = min(540, 36 * bad_errors)
    match_width = 540 * matches / max(1, transactions)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="470" viewBox="0 0 900 470">
<style>text{{font-family:Inter,Arial,sans-serif;fill:#17324d}}.title{{font-size:28px;font-weight:700}}.sub{{font-size:16px;fill:#526779}}.label{{font-size:17px}}.value{{font-size:18px;font-weight:700}}</style>
<rect width="100%" height="100%" fill="#fbfdff"/><text x="55" y="58" class="title">Synthetic register-map verification</text>
<text x="55" y="88" class="sub">Structural lint, access semantics, generated C header and transaction replay</text>
<text x="55" y="145" class="label">Valid specification lint errors</text><rect x="305" y="122" width="540" height="32" rx="5" fill="#d8e5e9"/><rect x="305" y="122" width="{good_errors * 36}" height="32" rx="5" fill="#b42318"/><text x="820" y="145" class="value">{good_errors}</text>
<text x="55" y="215" class="label">Broken specification caught</text><rect x="305" y="192" width="540" height="32" rx="5" fill="#d8e5e9"/><rect x="305" y="192" width="{bad_width}" height="32" rx="5" fill="#b42318"/><text x="800" y="215" class="value">{bad_errors} errors</text>
<text x="55" y="285" class="label">Transaction expectations</text><rect x="305" y="262" width="540" height="32" rx="5" fill="#d8e5e9"/><rect x="305" y="262" width="{match_width}" height="32" rx="5" fill="#087f73"/><text x="785" y="285" class="value">{matches}/{transactions}</text>
<text x="55" y="365" class="value">Failure example</text><text x="55" y="397" class="sub">Overlapping fields, duplicate offsets, reset conflicts and alignment defects are rejected.</text>
<text x="55" y="435" class="sub">All register values and transaction data are synthetic. No physical device was accessed.</text></svg>\n'''


def build_report(spec: Spec, bad_spec: Spec, rows: list[dict[str, object]]) -> dict[str, object]:
    good = lint(spec)
    bad = lint(bad_spec)
    fields = sum(len(register.fields) for register in spec.registers)
    return {
        "model": "synthetic memory-mapped peripheral",
        "peripheral": spec.peripheral,
        "registers": len(spec.registers),
        "fields": fields,
        "valid_spec_errors": len(good),
        "broken_spec_errors": len(bad),
        "broken_issue_codes": sorted({item["code"] for item in bad}),
        "transactions": len(rows),
        "transaction_matches": sum(bool(row["match"]) for row in rows),
    }


def write_artifacts(spec_path: Path, transactions_path: Path, bad_path: Path, output: Path) -> dict[str, object]:
    spec = load_spec(spec_path)
    bad_spec = load_spec(bad_path)
    rows = run_transactions(spec, transactions_path)
    report = build_report(spec, bad_spec, rows)
    output.mkdir(parents=True, exist_ok=True)
    (output / "registers.h").write_text(generate_header(spec), encoding="utf-8")
    (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with (output / "trace.csv").open("w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (output / "report.svg").write_text(
        report_svg(report["valid_spec_errors"], report["broken_spec_errors"], report["transactions"], report["transaction_matches"]),
        encoding="utf-8",
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("transactions", type=Path)
    parser.add_argument("--bad-spec", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=Path("generated"))
    args = parser.parse_args(argv)
    report = write_artifacts(args.spec, args.transactions, args.bad_spec, args.output)
    print(json.dumps(report, indent=2))
    return 0 if report["valid_spec_errors"] == 0 and report["transaction_matches"] == report["transactions"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
