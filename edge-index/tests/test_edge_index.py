import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from edge_index import Detector, Event, EventIndex, Query, benchmark, generate_events, generate_queries, linear_query, lower_bound, main, upper_bound, write_artifacts


ROOT = Path(__file__).resolve().parents[1]


class EdgeIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = generate_events(5000)
        cls.index = EventIndex(cls.events)

    def test_high_boundary_is_inclusive(self):
        detector = Detector(2, 8)
        self.assertEqual(detector.update(8), "high")

    def test_low_boundary_is_inclusive(self):
        detector = Detector(2, 8)
        self.assertEqual(detector.update(2), "low")

    def test_hysteresis_ignores_in_band_chatter(self):
        detector = Detector(2, 8)
        self.assertIsNone(detector.update(5))
        self.assertIsNone(detector.update(7.9))

    def test_repeated_high_does_not_duplicate_event(self):
        detector = Detector(2, 8)
        self.assertEqual(detector.update(9), "high")
        self.assertIsNone(detector.update(10))

    def test_invalid_threshold_order_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "below"):
            Detector(5, 5)

    def test_nonfinite_sample_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            Detector(0, 1).update(float("nan"))

    def test_generated_events_are_time_sorted(self):
        self.assertTrue(all(a.time_s <= b.time_s for a, b in zip(self.events, self.events[1:])))

    def test_event_sequences_are_contiguous(self):
        self.assertEqual([event.sequence for event in self.events], list(range(len(self.events))))

    def test_lower_bound_at_start(self):
        self.assertEqual(lower_bound([1, 2, 3], 0)[0], 0)

    def test_upper_bound_includes_equal_endpoint(self):
        self.assertEqual(upper_bound([1, 2, 2, 3], 2)[0], 3)

    def test_index_matches_linear_reference(self):
        query = Query("current", "high", 0.5, 1.5)
        self.assertEqual(self.index.query(query)[0], linear_query(self.events, query)[0])

    def test_empty_window_matches(self):
        query = Query("temperature", "low", 100, 101)
        self.assertEqual(self.index.query(query)[0], [])

    def test_unknown_key_returns_empty(self):
        self.assertEqual(self.index.query(Query("missing", "high", 0, 1))[0], [])

    def test_reversed_window_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "stop"):
            self.index.query(Query("current", "high", 2, 1))

    def test_seeded_queries_are_reproducible(self):
        self.assertEqual(generate_queries(10, 5), generate_queries(10, 5))

    def test_index_reduces_operation_count(self):
        _, summary = benchmark(self.events, generate_queries(100, 5))
        self.assertGreater(summary["operation_ratio"], 20)

    def test_saved_summary_matches_regeneration(self):
        with tempfile.TemporaryDirectory() as tmp:
            expected = write_artifacts(Path(tmp))
            for name in ("events.csv", "queries.csv", "summary.json", "report.svg"):
                self.assertEqual((ROOT / "examples" / name).read_bytes(), (Path(tmp) / name).read_bytes(), name)
        saved = json.loads((ROOT / "examples" / "summary.json").read_text())
        self.assertEqual(saved, expected)

    def test_artifacts_are_reproducible(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            write_artifacts(Path(first))
            write_artifacts(Path(second))
            for name in ("events.csv", "queries.csv", "summary.json", "report.svg"):
                self.assertEqual((Path(first) / name).read_bytes(), (Path(second) / name).read_bytes())

    def test_cli_writes_complete_artifact_set(self):
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--output", directory]), 0)
            self.assertEqual({path.name for path in Path(directory).iterdir()}, {"events.csv", "queries.csv", "summary.json", "report.svg"})


if __name__ == "__main__":
    unittest.main()
