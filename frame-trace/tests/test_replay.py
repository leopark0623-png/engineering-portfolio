"""Offline test suite. Run with unittest discovery from the project directory."""
import csv
import io
import os
from pathlib import Path
import random
import shlex
import subprocess
import tempfile
import unittest

import demo

ROOT = Path(__file__).resolve().parents[1]


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.exe = Path(tmp.name) / "replay"
        cls.state = Path(tmp.name) / "state"
        flags = shlex.split(os.getenv("CFLAGS", "-O2"))
        for target, source in ((cls.exe, "src/replay.c"), (cls.state, "tests/state.c")):
            subprocess.run([os.getenv("CC", "cc"), "-std=c11", "-pedantic", "-Wall",
                            "-Wextra", "-Wconversion", "-Werror", *flags, "src/frame.c",
                            source, "-o", target], cwd=ROOT, check=True)

    def decode(self, data):
        raw = subprocess.check_output([self.exe], input=data).decode("ascii")
        rows = list(csv.DictReader(io.StringIO(raw)))
        for r in rows:
            self.assertEqual(len(r), 6)
            self.assertNotIn(None, r.values())
            if r["status"] not in ("first", "ok", "gap"):
                self.assertEqual((r["temp_centi_c"], r["bus_mv"], r["missing"]), ("", "", ""))
        return rows

    def expect(self, data, *statuses):
        rows = self.decode(data)
        self.assertEqual([r["status"] for r in rows], list(statuses))
        return rows

    def test_saved_trace(self):
        saved = (ROOT / "examples/events.csv").read_bytes()
        self.assertEqual(subprocess.check_output([self.exe], input=demo.capture()), saved)
        rows = self.expect(demo.capture(), "first", "ok", "bad_crc", "gap", "duplicate",
                           "uncertain", "bad_escape", "ok", "truncated")
        self.assertEqual([r["bytes_consumed"] for r in rows],
                         "13 24 34 44 54 64 70 80 85".split())
        self.assertEqual(rows[3]["missing"], "1")
        self.assertEqual(rows[7]["seq"], "2")

    def test_independent_streams_and_finish_reset(self):
        subprocess.run([self.state], check=True)

    def test_idle_and_noise(self):
        for data in (b"", b"\x7d\x5e\x01", b"noise" + demo.FLAG * 8):
            self.expect(data)

    def test_signed_extremes_and_shared_boundary(self):
        wire = demo.frame(255, -32768, 0) + demo.frame(0, 32767, 65535)[1:]
        rows = self.expect(wire, "first", "ok")
        self.assertEqual([(r["temp_centi_c"], r["bus_mv"]) for r in rows],
                         [("-32768", "0"), ("32767", "65535")])

    def test_markers_in_fields_and_checksum(self):
        wires = [demo.frame(i, 0x7d7e, 0x7e7d) for i in range(256)]
        for marker in (125, 126):
            self.assertTrue(any(marker in demo.body(i, 0x7d7e, 0x7e7d)[6:] for i in range(256)))
        rows = self.expect(b"".join(wires), "first", *(["ok"] * 255))
        self.assertEqual([int(r["seq"]) for r in rows], list(range(256)))
        for r in rows:
            self.assertEqual((int(r["temp_centi_c"]), int(r["bus_mv"])), (0x7d7e, 0x7e7d))

    def test_every_sequence_delta(self):
        last = 253
        packets = [demo.frame(last)]
        expected = []
        for delta in range(256):
            seq = (last + delta) % 256
            packets.append(demo.frame(seq))
            if 1 <= delta <= 127:
                expected.append(("ok" if delta == 1 else "gap", str(delta - 1)))
                last = seq
            else:
                expected.append(("duplicate" if delta == 0 else "uncertain", ""))
        rows = self.decode(b"".join(packets))
        self.assertEqual([(r["status"], r["missing"]) for r in rows[1:]], expected)

    def test_all_single_bit_errors_in_decoded_body(self):
        packets = [demo.frame(8)]
        for bit in range(64):
            data = bytearray(demo.body(9))
            data[bit // 8] ^= 1 << (bit % 8)
            packets.append(demo.FLAG + demo.stuff(data) + demo.FLAG)
        packets.append(demo.frame(10))
        rows = self.expect(b"".join(packets), "first", *(["bad_crc"] * 64), "gap")
        self.assertTrue(all(r["seq"] == "" for r in rows[1:-1]))
        self.assertEqual(rows[-1]["missing"], "1")

    def test_missing_and_extra_bytes(self):
        data = demo.body(2)
        for i in range(8):
            short = data[:i] + data[i + 1:]
            long = data[:i] + b"\x40" + data[i:]
            for payload, status in ((short, "short"), (long, "overflow")):
                wire = demo.FLAG + demo.stuff(payload) + demo.frame(3)
                self.expect(wire, status, "first")

    def test_eof_at_each_interior_position(self):
        data = demo.frame(125, 126, 125)
        for end in range(2, len(data)):
            self.expect(data[:end], "truncated")

    def test_invalid_escape_and_immediate_recovery(self):
        for broken in (b"\x7d", b"\x7d\x7d", b"\x7d\x01", b"\x7d\x00" + demo.body(3)):
            self.expect(demo.FLAG + broken + demo.frame(4), "bad_escape", "first")

    def test_long_unterminated_input(self):
        wire = demo.FLAG + b"a" * 1000000
        self.expect(wire, "overflow")
        self.expect(wire + demo.frame(1), "overflow", "first")

    def test_unsupported_version_cannot_change_anchor(self):
        data = demo.frame(1) + demo.frame(15, version=2) + demo.frame(2)
        self.expect(data, "first", "bad_version", "ok")

    def test_seeded_reference_stream(self):
        rng = random.Random(147)
        reference = [(i % 256, rng.randrange(-32768, 32768), rng.randrange(65536))
                     for i in range(4096)]
        rows = self.decode(b"".join(demo.frame(*x) for x in reference))
        self.assertEqual([(int(r["seq"]), int(r["temp_centi_c"]), int(r["bus_mv"]))
                          for r in rows], reference)
        self.assertTrue(all(r["status"] == "ok" for r in rows[1:]))

    def test_saved_illustration_from_replay(self):
        import sys
        import xml.etree.ElementTree as ET
        data = subprocess.check_output([self.exe], input=demo.capture())
        svg = subprocess.check_output([sys.executable, "-B", "trace.py"], input=data, cwd=ROOT)
        self.assertEqual(svg, (ROOT / "examples/trace.svg").read_bytes())
        labels = list(ET.fromstring(svg).itertext())
        for label in ("4  Keep", "2  Hold", "3  Reject", "24.45 °C", "3.288 V"):
            self.assertIn(label, labels)
