import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from reg_map_lint import (
    Field,
    apply_write,
    build_report,
    generate_header,
    lint,
    load_spec,
    main,
    run_transactions,
    write_artifacts,
)


ROOT = Path(__file__).resolve().parents[1]
GOOD = ROOT / "examples" / "device.json"
BAD = ROOT / "examples" / "broken_device.json"
TX = ROOT / "examples" / "transactions.json"


class RegisterMapTests(unittest.TestCase):
    def setUp(self):
        self.spec = load_spec(GOOD)
        self.control = self.spec.registers[0]

    def test_valid_spec_has_no_lint_errors(self):
        self.assertEqual(lint(self.spec), [])

    def test_broken_spec_exposes_multiple_failure_classes(self):
        codes = {row["code"] for row in lint(load_spec(BAD))}
        self.assertTrue({"duplicate_offset", "register_alignment", "field_overlap", "field_range", "access", "reset_mismatch"} <= codes)

    def test_full_width_mask_boundary(self):
        field = Field("ALL", 0, 32, "rw", 0)
        self.assertEqual(field.mask, 0xFFFFFFFF)

    def test_rw_fields_take_written_value(self):
        self.assertEqual(apply_write(self.spec, self.control, 0, 5), 5)

    def test_ro_field_ignores_write(self):
        identity = self.spec.registers[3]
        self.assertEqual(apply_write(self.spec, identity, identity.reset, 0), 0xA5)

    def test_w1c_field_clears_only_when_one_is_written(self):
        self.assertEqual(apply_write(self.spec, self.control, 0x105, 0x105), 5)

    def test_reserved_bits_are_preserved(self):
        self.assertEqual(apply_write(self.spec, self.control, 0x80000000, 0), 0x80000000)

    def test_write_over_word_width_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "exceeds"):
            apply_write(self.spec, self.control, 0, 1 << 32)

    def test_unknown_spec_key_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unknown.json"
            raw = json.loads(GOOD.read_text())
            raw["unexpected"] = 1
            path.write_text(json.dumps(raw))
            with self.assertRaisesRegex(ValueError, "unknown key"):
                load_spec(path)

    def test_duplicate_register_name_is_detected(self):
        duplicate = replace(self.spec, registers=self.spec.registers + (self.spec.registers[0],))
        self.assertIn("duplicate_register", {row["code"] for row in lint(duplicate)})

    def test_transaction_trace_has_no_mismatch(self):
        self.assertTrue(all(row["match"] for row in run_transactions(self.spec, TX)))

    def test_expected_mismatch_is_visible(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tx.json"
            path.write_text('[{"op":"read","register":"CONTROL","expected":1}]')
            self.assertFalse(run_transactions(self.spec, path)[0]["match"])

    def test_unknown_register_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tx.json"
            path.write_text('[{"op":"read","register":"MISSING"}]')
            with self.assertRaisesRegex(ValueError, "unknown register"):
                run_transactions(self.spec, path)

    def test_header_contains_addresses_masks_and_resets(self):
        header = generate_header(self.spec)
        self.assertIn("MOTOR_CTRL_CONTROL_ADDR", header)
        self.assertIn("MOTOR_CTRL_SETPOINT_TARGET_MASK UINT32_C(0x00000FFF)", header)
        self.assertIn("MOTOR_CTRL_IDENTITY_RESET UINT32_C(0x000000A5)", header)

    def test_generated_header_compiles_as_c11(self):
        write_artifacts(GOOD, TX, BAD, ROOT / "generated")
        result = subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", str(ROOT / "examples" / "smoke.c"), "-o", str(ROOT / "generated" / "test-smoke")], cwd=ROOT, check=False)
        self.assertEqual(result.returncode, 0)

    def test_saved_summary_matches_fresh_report(self):
        rows = run_transactions(self.spec, TX)
        expected = build_report(self.spec, load_spec(BAD), rows)
        saved = json.loads((ROOT / "generated" / "summary.json").read_text())
        self.assertEqual(saved, expected)

    def test_artifacts_are_reproducible(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            write_artifacts(GOOD, TX, BAD, Path(first))
            write_artifacts(GOOD, TX, BAD, Path(second))
            for name in ("registers.h", "summary.json", "trace.csv", "report.svg"):
                self.assertEqual((Path(first) / name).read_bytes(), (Path(second) / name).read_bytes())

    def test_cli_writes_complete_artifact_set(self):
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([str(GOOD), str(TX), "--bad-spec", str(BAD), "--output", directory]), 0)
            self.assertEqual({path.name for path in Path(directory).iterdir()}, {"registers.h", "summary.json", "trace.csv", "report.svg"})


if __name__ == "__main__":
    unittest.main()
