import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from analyze import analyze, read_csv, COLUMNS
from demo import generate, synth

ROOT = Path(__file__).resolve().parents[1]


def fft_rms(x, bins):
    return np.abs(np.fft.rfft(x, axis=0)[bins]) * np.sqrt(2) / len(x)


class Analysis(unittest.TestCase):
    def test_balanced_energy_and_displacement(self):
        r = analyze(synth(0))
        self.assertAlmostEqual(r["total_active_w"], 3*120*10*np.cos(np.pi/6), places=6)
        self.assertAlmostEqual(r["fundamental_v"]["positive"], 120)
        self.assertLess(r["neutral_sample_rms_a"], 1e-10)
        self.assertEqual(r["flags"], [])
        for phase in r["phases"].values():
            self.assertAlmostEqual(phase["v_rms"], 120)
            self.assertAlmostEqual(phase["i_rms"], 10)
            self.assertLess(phase["i_thd_pct"], 1e-6)

    def test_same_thd_different_neutral(self):
        for order, expected in [(3, 6), (5, 0), (9, 6), (15, 6)]:
            with self.subTest(order=order):
                r = analyze(synth(order))
                for p in r["phases"].values():
                    self.assertAlmostEqual(p["i_thd_pct"], 20, places=5)
                    self.assertAlmostEqual(p["i_rms"], np.sqrt(104))
                for name in ("neutral_sample_rms_a", "neutral_model_ac_rms_a"):
                    self.assertAlmostEqual(r[name], expected, places=6)
                self.assertAlmostEqual(r["harmonics"][order-1]["neutral_rms_a"], expected,
                                       places=6)

    def test_independent_fft_on_arbitrary_multitone_data(self):
        # Construct channels directly in the frequency domain, with unrelated phases.
        rng = np.random.default_rng(4007)
        n = 768
        freqs = np.zeros((n//2 + 1, 6), dtype=complex)
        bins = 12*np.arange(1, 16)
        freqs[bins] = (rng.normal(size=(15, 6)) + 1j*rng.normal(size=(15, 6))) * n
        freqs[12] *= 20
        channels = np.fft.irfft(freqs, n=n, axis=0)
        report = analyze(np.column_stack([np.arange(n)/3840, channels]))
        expected = fft_rms(channels, bins)
        for h, record in enumerate(report["harmonics"]):
            np.testing.assert_allclose(record["v_rms"] + record["i_rms"], expected[h],
                                       atol=1e-6, rtol=0)
        neutral = fft_rms(-channels[:, 3:].sum(axis=1), bins)
        np.testing.assert_allclose([r["neutral_rms_a"] for r in report["harmonics"]],
                                   neutral, atol=1e-6, rtol=0)

    def test_underfrequency_against_fixed_bin_estimator(self):
        x = synth(5, hz=59.7)
        fixed = fft_rms(x[:, 4], 12*np.arange(1, 16))
        naive = 100*np.linalg.norm(fixed[1:])/fixed[0]
        self.assertAlmostEqual(naive, 17.44846554, places=6)
        r = analyze(x)
        self.assertAlmostEqual(r["frequency_hz"], 59.7, places=6)
        self.assertAlmostEqual(r["phases"]["A"]["i_thd_pct"], 20, places=5)

    def test_fifty_hz_mode_and_noise(self):
        x = synth(3, hz=50.35)
        x[:, 1:] += np.random.default_rng(7).normal(0, .005, x[:, 1:].shape)
        r = analyze(x, nominal=50)
        self.assertAlmostEqual(r["frequency_hz"], 50.35, delta=.001)
        self.assertAlmostEqual(r["neutral_model_ac_rms_a"], 6, delta=.003)
        self.assertEqual(r["flags"], [])

    def test_b_phase_sag_components(self):
        r = analyze(synth(0, b_scale=.9))
        for name, expected in [("zero", 4), ("positive", 116), ("negative", 4)]:
            self.assertAlmostEqual(r["fundamental_v"][name], expected, places=6)
        self.assertAlmostEqual(r["negative_over_positive_pct"], 100/29, places=6)

    def test_reversed_order_and_zero_denominator(self):
        x = synth()
        x[:, [2, 3, 5, 6]] = x[:, [3, 2, 6, 5]]
        r = analyze(x)
        self.assertIsNone(r["negative_over_positive_pct"])
        self.assertIn("negative_sequence_dominant", r["flags"])
        self.assertAlmostEqual(r["fundamental_v"]["negative"], 120, places=6)

    def test_zero_current_and_missing_phase(self):
        x = synth(0)
        x[:, 4:] = 0
        r = analyze(x)
        self.assertIsNone(r["phases"]["A"]["i_thd_pct"])
        self.assertIn("A_i_no_fundamental", r["flags"])
        self.assertEqual(r["total_active_w"], 0)
        x = synth(0)
        x[:, 6] = 0
        r = analyze(x)
        self.assertAlmostEqual(r["neutral_sample_rms_a"], 10)
        self.assertAlmostEqual(r["harmonics"][0]["neutral_rms_a"], 10, places=6)

    def test_dc_is_separate(self):
        x = synth(3)
        x[:, 4] += 2
        r = analyze(x)
        self.assertAlmostEqual(r["neutral_sample_mean_a"], -2)
        self.assertAlmostEqual(r["neutral_sample_rms_a"], np.sqrt(40))
        self.assertAlmostEqual(r["neutral_model_ac_rms_a"], 6, places=6)
        self.assertAlmostEqual(r["phases"]["A"]["i_thd_pct"], 20, places=5)

    def test_unmodelled_tone_sets_residual_flag(self):
        x = synth(0)
        x[:, 4] += 2 * np.sin(2*np.pi*217*x[:, 0])
        r = analyze(x)
        self.assertIn("A_i_high_residual", r["flags"])
        self.assertGreater(r["phases"]["A"]["i_residual_rms"], 1)

    def test_sign_of_power(self):
        r = analyze(synth(0, lag_deg=180))
        self.assertAlmostEqual(r["total_active_w"], -3600)

    def test_timestamp_origin_and_window_limits(self):
        for n, fs in [(200, 2000), (4096, 8192)]:
            x = synth(3, count=n, fs=fs)
            x[:, 0] += 12.5
            self.assertAlmostEqual(analyze(x)["frequency_hz"], 60, places=6)

    def test_invalid_signals_and_time(self):
        for value in [np.nan, np.inf, -np.inf, 1e7]:
            x = synth()
            x[10, 4] = value
            with self.assertRaises(ValueError):
                analyze(x)
        for delta in [1/3840, -1/3840, .001]:
            x = synth()
            x[123, 0] += delta
            with self.assertRaisesRegex(ValueError, "timestamps"):
                analyze(x)
        x = synth()
        x[:, 1:4] = 1
        with self.assertRaisesRegex(ValueError, "reference"):
            analyze(x)

    def test_out_of_band_and_nyquist(self):
        for x in [synth(hz=58.5), synth(hz=61), synth(count=366, fs=1830),
                  synth(count=200, fs=4000), synth(count=4097, fs=9000), synth()[:, :5]]:
            with self.assertRaises(ValueError):
                analyze(x)
        with self.assertRaises(ValueError):
            analyze(synth(), nominal=55)

    def test_cli_good_capture_and_errors(self):
        cmd = [sys.executable, "-B", ROOT / "analyze.py"]
        good = subprocess.check_output(cmd + [ROOT / "examples/short.csv"])
        self.assertAlmostEqual(json.loads(good)["neutral_sample_rms_a"], 6)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "bad.csv"
            for data in ["wrong\n", ",".join(COLUMNS) + "\n1,2,3\n",
                         ",".join(COLUMNS) + "\n1,2,3,4,5,6,wat\n"]:
                path.write_text(data, encoding="utf-8")
                with self.assertRaises(ValueError):
                    read_csv(path)
            failed = subprocess.run(cmd + [path], capture_output=True)
            self.assertEqual((failed.returncode, failed.stdout), (2, b""))
            self.assertIn(b"row 2", failed.stderr)

    def test_demo_rebuild(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "capture"
            generate(out)
            with self.assertRaises(FileExistsError):
                generate(out)
            np.testing.assert_allclose(read_csv(out/"short.csv"), read_csv(ROOT/"examples/short.csv"),
                                       atol=1e-9, rtol=0)
            def rows(folder):
                with (folder / "summary.csv").open(encoding="utf-8") as fp:
                    return list(csv.reader(fp))
            a, b = rows(out), rows(ROOT / "examples")
            self.assertEqual(a[0], b[0])
            self.assertEqual([r[0] for r in a[1:]], ["third", "fifth", "drift", "sag"])
            self.assertEqual([r[0] for r in a], [r[0] for r in b])
            np.testing.assert_allclose(np.array(a)[1:, 1:].astype(float),
                                       np.array(b)[1:, 1:].astype(float), atol=1e-6, rtol=0)

    def test_missing_voltage_fundamental(self):
        x = synth()
        x[:, 1:4] = 100*np.cos(2*np.pi*180*x[:, :1])
        with self.assertRaisesRegex(ValueError, "voltage fundamental"):
            analyze(x)

    def test_model_and_sample_window_differ(self):
        x = synth(3, hz=59.7)
        r = analyze(x)
        self.assertAlmostEqual(r["neutral_model_ac_rms_a"], 6, places=6)
        actual = np.sqrt(np.mean((x[:, 4:].sum(axis=1))**2))
        self.assertAlmostEqual(r["neutral_sample_rms_a"], actual)
        self.assertGreater(abs(actual - 6), .001)

    def test_figure_rebuild_and_wrong_input(self):
        import xml.etree.ElementTree as ET
        from plot import graphic
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "demo"
            generate(out)
            svg = graphic(out)
            self.assertEqual(svg, (ROOT/"examples/comparison.svg").read_text(encoding="utf-8"))
            tree = ET.fromstring(svg)
            self.assertEqual(len(tree.findall("{*}polygon")), 6)
            self.assertEqual(len(tree.findall("{*}polyline")), 2)
            for result in ("6.00 A neutral RMS", "0.00 A neutral RMS"):
                self.assertIn(result, list(tree.itertext()))
            (out/"third.csv").write_bytes((out/"fifth.csv").read_bytes())
            with self.assertRaises(ValueError):
                graphic(out)
