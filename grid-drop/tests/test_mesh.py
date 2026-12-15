import json
import os
from pathlib import Path
import random
import shlex
import subprocess
import tempfile
import unittest

from reference import verify

ROOT = Path(__file__).resolve().parents[1]
DEMO = (ROOT / "examples/board.grid").read_text(encoding="utf-8")
PAIR = """mesh 2 2
mohm 10 15 5
fixed 0 0
baseline 0 1
case pair
load 1 0 1
load 1 1 1
"""


def candidate(result, which):
    return next(p for p in result["options"] if p["site"] == result[which])


class GridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        work = tempfile.TemporaryDirectory()
        cls.addClassCleanup(work.cleanup)
        cls.folder = Path(work.name)
        cls.exe = cls.folder / "grid-drop"
        flags = shlex.split(os.environ.get("CXXFLAGS", "-O2"))
        subprocess.run([os.getenv("CXX", "g++"), "-std=c++17", "-Wall", "-Wextra",
                        "-Wconversion", "-pedantic", "-Werror", *flags, "src/main.cpp",
                        "-o", cls.exe], check=True, cwd=ROOT)

    def run_input(self, source, *, fail=False):
        path = self.folder / "test.grid"
        path.write_text(source, encoding="utf-8")
        proc = subprocess.run([self.exe, path], capture_output=True, text=True, timeout=15)
        if fail:
            self.assertEqual(proc.returncode, 2)
            self.assertTrue(proc.stderr)
            self.assertFalse(proc.stdout)
        else:
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(proc.stdout)

    def test_all_demo_maps_against_dense_solve(self):
        r = self.run_input(DEMO)
        stats = verify(DEMO, r)
        self.assertEqual((stats["networks"], stats["node_values"]), (105, 10080))
        self.assertEqual((r["selected"], r["solves"]), (59, 38))

    def test_hand_solved_symmetric_rows(self):
        p = candidate(self.run_input(PAIR), "baseline")["cases"]["pair"]
        for a, b in zip(p["drop_mv"], [5, 15, 5, 15]):
            self.assertAlmostEqual(a, b, places=9)
        self.assertAlmostEqual(p["loss_mw"], 30.0)

    def test_zero_load_ties_follow_row_major_order(self):
        data = PAIR.replace("load 1 0 1\nload 1 1 1", "load 1 0 0")
        r = self.run_input(data)
        self.assertEqual(r["selected"], 1)
        self.assertTrue(all(opt["worst_mv"] == 0 for opt in r["options"]))
        verify(data, r)

    def test_linearity_and_quadratic_loss(self):
        a = candidate(self.run_input(PAIR), "baseline")["cases"]["pair"]
        b = candidate(self.run_input(PAIR.replace("load 1 0 1", "load 1 0 2")
                                     .replace("load 1 1 1", "load 1 1 2")), "baseline")["cases"]["pair"]
        self.assertAlmostEqual(b["peak_mv"], 2 * a["peak_mv"])
        self.assertAlmostEqual(b["loss_mw"], 4 * a["loss_mw"])

    def test_case_order_and_baseline_do_not_bias_minimax(self):
        header, *cases = DEMO.split("\ncase ")
        other = header.replace("baseline 4 0", "baseline 11 7") + "".join(
            "\ncase " + c for c in reversed(cases))
        a, b = self.run_input(DEMO), self.run_input(other)
        self.assertEqual(a["selected"], b["selected"])
        self.assertEqual(a["options"], b["options"])

    def test_random_non_square_meshes_and_contact_loads(self):
        rng = random.Random(2027)
        for w, h in [(2, 6), (7, 3), (4, 5), (8, 7), (3, 9), (9, 2)]:
            with self.subTest(w=w, h=h):
                rows = [f"mesh {w} {h}", f"mohm {rng.randint(1,40)} {rng.randint(1,40)} 2",
                        f"fixed {w-1} {h-1}", "baseline 0 0"]
                for case in range(3):
                    rows.append(f"case c{case}")
                    rows += [f"load {x} {y} {rng.randrange(20)/100}"
                             for x in range(w) for y in range(h)]
                source = "\n".join(rows)
                verify(source, self.run_input(source))

    def test_detect_corrupted_output(self):
        r = self.run_input(PAIR)
        r["options"][0]["cases"]["pair"]["drop_mv"][1] += .1
        with self.assertRaisesRegex(ValueError, "voltage disagreement"):
            verify(PAIR, r)

    def test_maximum_dimension_and_case_limits(self):
        data = "mesh 64 2\nmohm 2 1 3\nfixed 0 0\nbaseline 63 1\n"
        data += "".join(f"case c{i}\nload 31 0 0.1\n" for i in range(16))
        report = self.run_input(data)
        self.assertEqual(len(report["options"]), 127)
        self.assertEqual(report["solves"], 143)
        self.run_input(data + "case extra\nload 0 0 0\n", fail=True)

    def test_denies_oversized_output(self):
        data = PAIR.replace("mesh 2 2", "mesh 64 64") + "case two\nload 3 4 1\n"
        self.run_input(data, fail=True)

    def test_invalid_geometry_and_contacts(self):
        for before, after in [("12 8", "1 8"), ("12 8", "65 8"), ("0 3", "2 3"),
                              ("4 0", "0 3"), ("4 0", "12 0"), ("5 3 0.65", "-1 3 0.65")]:
            with self.subTest(after=after):
                self.run_input(DEMO.replace(before, after, 1), fail=True)

    def test_invalid_numbers_and_syntax(self):
        for value in ("nan", "inf", "1.0V", "-1", "1e-14", "101", "1e800"):
            self.run_input(PAIR.replace("load 1 0 1", "load 1 0 " + value), fail=True)
        for r in ("0", "0.009", "2000", "-20", "nan"):
            self.run_input(PAIR.replace("10 15", r + " 15"), fail=True)
        for line in ("load 0 1.5", "load 1 1 2", "case pair", "case z", "case /bad",
                     "load 0 0 1.4 extra", "other", "load 0 0"):
            self.run_input(PAIR + line, fail=True)

    def test_underflow_cannot_silently_disable_a_load(self):
        self.run_input(PAIR.replace("load 1 0 1", "load 1 0 1e-999"), fail=True)
        self.run_input(PAIR.replace("load 1 0 1", "load 1 0 1e-9"))

    def test_missing_records_or_file(self):
        for invalid in ("", "mesh 4 4\n", PAIR.split("load")[0], PAIR.replace("case pair", "")):
            self.run_input(invalid, fail=True)
        for args in ([], [self.folder / "absent"]):
            p = subprocess.run([self.exe, *args], capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (2, b""))

    def test_analytic_resistance_scaling(self):
        higher = PAIR.replace("10 15 5", "20 30 10")
        a = self.run_input(PAIR)
        b = self.run_input(higher)
        self.assertEqual(a["selected"], b["selected"])
        for x, y in zip(a["options"], b["options"]):
            self.assertAlmostEqual(2*x["worst_mv"], y["worst_mv"])

    def test_viewer_selection_and_load_switching(self):
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib.backend_bases import KeyEvent, MouseEvent
        import view

        viewer = view.Viewer(self.run_input(DEMO))
        self.addCleanup(view.plt.close, viewer.fig)
        canvas = viewer.fig.canvas
        canvas.draw()

        def click(x, y, panel=1):
            a, b = viewer.axes[panel].transData.transform((x, y))
            event = MouseEvent("button_press_event", canvas, a, b, button=1)
            canvas.callbacks.process("button_press_event", event)

        def key(value):
            canvas.callbacks.process("key_press_event", KeyEvent("key_press_event", canvas, key=value))

        self.assertEqual(viewer.site, 59)
        click(0, 3)   # fixed
        click(6, 2)   # interior
        click(0, 0, 0)  # baseline panel
        self.assertEqual(viewer.site, 59)
        click(11, 2)
        self.assertEqual(viewer.site, 35)
        key(" ")
        key(" ")
        self.assertEqual(viewer.names[viewer.mode], "io")
        self.assertAlmostEqual(viewer.values(viewer.site).max(), 30.188608, places=5)
        key("]")
        key("[")
        self.assertEqual(viewer.site, 35)
        key("m")
        self.assertEqual((viewer.site, viewer.mode), (59, 0))
        self.assertEqual(len(viewer.fig.axes), 3)
        self.assertAlmostEqual(viewer.values(59).max(), 42.570396, places=5)

    def test_saved_plot_and_rankings(self):
        import matplotlib
        matplotlib.use("Agg")
        import view
        import xml.etree.ElementTree as ET
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "report"
            r = self.run_input(DEMO)
            view.export(r, out)
            with self.assertRaises(FileExistsError):
                view.export(r, out)
            self.assertEqual((out / "sites.csv").read_text(),
                             (ROOT / "examples/sites.csv").read_text())
            for folder in (out, ROOT / "examples"):
                doc = ET.parse(folder / "comparison.svg")
                words = " ".join(doc.getroot().itertext())
                for label in ("55.63 mV", "42.57 mV", "-23.5%", "Minimax  (11, 4)"):
                    self.assertIn(label, words)
                self.assertGreaterEqual(len(doc.findall(".//{*}image")), 2)

    def test_viewer_handles_unloaded_grid(self):
        import matplotlib
        matplotlib.use("Agg")
        import view
        r = self.run_input(PAIR.replace("load 1 0 1\nload 1 1 1", "load 1 0 0"))
        v = view.Viewer(r)
        self.addCleanup(view.plt.close, v.fig)
        self.assertEqual(v.values(v.site).max(), 0.0)
        self.assertGreater(v.limit, 0.0)
        self.assertIn("0 mV reference", [t.get_text() for t in v.fig.texts])
