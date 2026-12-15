"""Run from the project directory with python3 -B -m unittest discover -s tests -v."""
import io
import json
import math
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import wave
import xml.etree.ElementTree as ET

import demo


def wav(codes, channels=1, rate=48000):
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setparams((channels, 2, rate, 0, "NONE", ""))
        out.writeframes(struct.pack(f"<{len(codes)}h", *codes))
    return data.getvalue()


def samples(path):
    with wave.open(str(path), "rb") as src:
        count = src.getnframes() * src.getnchannels()
        return struct.unpack(f"<{count}h", src.readframes(src.getnframes()))


class AudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build = tempfile.TemporaryDirectory()
        cls.addClassCleanup(build.cleanup)
        cls.bin = Path(build.name)
        for source in ("src/render.cpp", "tests/stream.cpp", "tests/probe.cpp"):
            demo.compile_cpp(source, cls.bin / Path(source).stem)

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.src = self.work / "input.wav"
        self.out = self.work / "output.wav"

    def render(self, *args, status=0, dest=None):
        cmd = [self.bin / "render", self.src, dest or self.out, *map(str, args)]
        p = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(status, p.returncode, p.stderr)
        if status == 2:
            self.assertTrue(p.stderr)
            return None
        return json.loads(p.stdout)

    def stream(self, check):
        subprocess.run([self.bin / "stream", check], check=True)

    def test_partition_invariance(self):
        self.stream("blocks")

    def test_stereo_matches_two_mono_instances(self):
        self.stream("stereo")

    def test_bypass_ramp_and_warm_state(self):
        self.stream("bypass")

    def test_mid_ramp_reversal(self):
        self.stream("reverse")

    def test_rejected_blocks_are_atomic(self):
        self.stream("reject")

    def test_reset(self):
        self.stream("reset")

    def test_extreme_gain_impulses_decay(self):
        self.stream("tails")

    def test_inverse_settings(self):
        self.stream("symmetry")

    def test_single_band_center_gain(self):
        self.stream("center")

    def test_every_pcm16_code_is_preserved_at_zero_gain(self):
        self.src.write_bytes(wav(range(-32768, 32768)))
        result = self.render(0, 0, 0)
        self.assertEqual(result["clipped_samples"], 0)
        self.assertEqual(self.out.read_bytes(), self.src.read_bytes())

    def test_short_last_block_and_silent_channel(self):
        self.src.write_bytes(wav([6000, 0] + [0, 0] * 1002, 2, 44100))
        for width in (1, 127, 8192):
            path = self.work / f"{width}.wav"
            result = self.render(*demo.GAINS, width, dest=path)
            self.assertEqual((result["frames"], result["channels"]), (1003, 2))
            self.assertEqual(path.read_bytes(), (self.work / "1.wav").read_bytes())
            self.assertFalse(any(samples(path)[1::2]))
            self.assertTrue(any(samples(path)[2::2]))

    def test_clipping_is_reported_and_saturates(self):
        tone = [round(24000 * math.sin(math.tau * i / 600)) for i in range(4800)]
        self.src.write_bytes(wav(tone))
        result = self.render(12, 0, 0, 67, status=3)
        out = samples(self.out)
        self.assertGreater(result["peak_before_pcm"], 2)
        self.assertGreater(result["clipped_samples"], 0)
        self.assertEqual((min(out), max(out)), (-32768, 32767))
        self.assertEqual((out[-450], out[-150]), (32767, -32768))

    def test_padded_metadata_is_skipped(self):
        plain = wav([100, -200, 300])
        chunk = b"JUNK" + struct.pack("<I", 3) + b"abc\x00"
        size = struct.pack("<I", len(plain) + len(chunk) - 8)
        self.src.write_bytes(b"RIFF" + size + plain[8:36] + chunk + plain[36:])
        self.render(0, 0, 0)
        self.assertEqual(plain, self.out.read_bytes())

    def test_reject_invalid_or_inconsistent_formats(self):
        data = wav([50, -50])
        def append(chunk):
            return b"RIFF" + struct.pack("<I", len(data) + len(chunk) - 8) + data[8:] + chunk
        cases = [b"", data[:-1], b"RIFX" + data[4:], wav([]), wav([1], 2),
                 wav([1, 2, 3], 3), wav([1], 1, 15999), wav([1], 1, 192001),
                 data[:20] + b"\x03" + data[21:], data[:34] + b"\x18" + data[35:],
                 data[:40] + b"\xff" * 4 + data[44:], append(data[12:36]),
                 append(data[36:]), append(b"bad")]
        for i, bad in enumerate(cases):
            with self.subTest(case=i):
                self.src.write_bytes(bad)
                self.render(0, 0, 0, status=2)
                self.assertFalse(self.out.exists())

    def test_reject_invalid_controls_before_creating_output(self):
        self.src.write_bytes(wav([0]))
        for args in ((), (0, "nan", 0), ("inf", 0, 0), (0, 0, "2dB"), (12.01, 0, 0),
                     (0, -13, 0), (0, 0, 0, 0), (0, 0, 0, 8193), (0, 0, 0, "1.5")):
            with self.subTest(args=args):
                self.render(*args, status=2)
                self.assertFalse(self.out.exists())

    def test_never_overwrite_input_or_existing_output(self):
        self.src.write_bytes(wav([1, -1]))
        self.out.write_bytes(b"keep")
        for path in (self.src, self.out):
            before = path.read_bytes()
            self.render(*demo.GAINS, status=2, dest=path)
            self.assertEqual(path.read_bytes(), before)

    def test_probe_against_analytic_reference_and_saved_csv(self):
        fresh = demo.compare(subprocess.check_output([self.bin / "probe"], text=True))
        saved = demo.compare((demo.ROOT / "examples/response.csv").read_text())
        self.assertEqual([r[:2] for r in fresh], [r[:2] for r in saved])
        pairs = {r[:2] for r in fresh}
        for rate in (16000, 24000, 44100, 48000, 96000, 192000):
            for f in (0, 80, 450, 2400, rate // 2):
                self.assertIn((rate, f), pairs)
        chart = (demo.ROOT / "examples/response.svg").read_text(encoding="utf-8")
        self.assertEqual(ET.fromstring(chart).tag, "{http://www.w3.org/2000/svg}svg")
        self.assertEqual(demo.figure(saved), chart)

    def test_recreate_level_matched_synthetic_example(self):
        stats = demo.listening_test(self.work, self.bin / "render", self.out)
        self.assertEqual(stats["clipped_samples"], 0)
        with wave.open(str(demo.ROOT / "examples/bass-ab.wav"), "rb") as record:
            self.assertEqual(record.getparams()[:4], (1, 2, 24000, 153600))
        codes = samples(demo.ROOT / "examples/bass-ab.wav")
        dry, wet = codes[:76800], codes[76800:]
        self.assertLess(abs(20 * math.log10(demo.rms(wet) / demo.rms(dry))), .001)
        self.assertGreater(demo.rms([a-b for a, b in zip(dry, wet)]), 100)
        self.assertLessEqual(max(abs(a-b) for a, b in zip(codes, samples(self.out))), 2)


if __name__ == "__main__":
    unittest.main()
