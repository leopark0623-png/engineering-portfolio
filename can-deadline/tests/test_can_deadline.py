import contextlib
import io
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from can_deadline import (
    Config,
    Message,
    build_report,
    bus_load,
    frame_bits,
    load_config,
    main,
    plan_phases,
    replay,
    summarize,
    transmission_time_us,
    validate,
    write_artifacts,
)


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "examples" / "network.json"


class CanDeadlineTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config(CONFIG_PATH)

    def test_lower_identifier_wins_simultaneous_arbitration(self):
        results = replay(self.config)
        first = [frame.can_id for frame in results[:6]]
        self.assertEqual(first, sorted(first))

    def test_transmission_is_nonpreemptive(self):
        low = Message("low", 0x700, 8, 5000, 5000, 0)
        high = Message("high", 0x010, 1, 5000, 5000, 100)
        config = Config(250000, 1000, 100, (low, high))
        results = replay(config)
        self.assertEqual(results[0].name, "low")
        self.assertEqual(results[1].name, "high")
        self.assertEqual(results[1].start_us, results[0].finish_us)

    def test_frame_bit_model_known_boundaries(self):
        self.assertEqual(frame_bits(0), 55)
        self.assertEqual(frame_bits(8), 135)
        self.assertLess(frame_bits(0), frame_bits(8))

    def test_payload_out_of_range_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "0 to 8"):
            frame_bits(9)

    def test_bus_load_matches_manual_sum(self):
        expected = sum(
            transmission_time_us(message, self.config.bitrate_bps) / message.period_us
            for message in self.config.messages
        )
        self.assertAlmostEqual(bus_load(self.config), expected)

    def test_planner_removes_demo_deadline_misses(self):
        baseline = summarize(self.config, replay(self.config))
        planned = plan_phases(self.config)
        result = summarize(planned, replay(planned))
        self.assertGreater(baseline["deadline_misses"], 0)
        self.assertEqual(result["deadline_misses"], 0)

    def test_planner_is_deterministic(self):
        self.assertEqual(plan_phases(self.config), plan_phases(self.config))

    def test_planner_keeps_phases_inside_periods(self):
        planned = plan_phases(self.config)
        self.assertTrue(
            all(0 <= message.phase_us < message.period_us for message in planned.messages)
        )

    def test_infeasible_message_still_misses(self):
        impossible = Config(
            125000,
            5000,
            100,
            (Message("impossible", 0x001, 8, 1000, 100, 0),),
        )
        planned = plan_phases(impossible)
        summary = summarize(planned, replay(planned))
        self.assertGreater(summary["deadline_misses"], 0)

    def test_duplicate_id_is_rejected(self):
        config = replace(
            self.config,
            messages=(
                Message("a", 0x100, 1, 1000, 1000),
                Message("b", 0x100, 1, 1000, 1000),
            ),
        )
        with self.assertRaisesRegex(ValueError, "duplicate CAN ID"):
            validate(config)

    def test_invalid_identifier_is_rejected(self):
        config = replace(
            self.config,
            messages=(Message("bad", 0x800, 1, 1000, 1000),),
        )
        with self.assertRaisesRegex(ValueError, "11-bit"):
            validate(config)

    def test_invalid_phase_is_rejected(self):
        config = replace(
            self.config,
            messages=(Message("bad", 0x100, 1, 1000, 1000, 1000),),
        )
        with self.assertRaisesRegex(ValueError, "phase"):
            validate(config)

    def test_unknown_config_field_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text('{"unknown": 1}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unknown"):
                load_config(path)

    def test_every_release_is_scheduled_once(self):
        results = replay(self.config)
        expected = sum(
            (self.config.horizon_us - 1 - message.phase_us) // message.period_us + 1
            for message in self.config.messages
        )
        self.assertEqual(len(results), expected)
        self.assertEqual(len({(f.name, f.sequence) for f in results}), expected)

    def test_report_contains_per_message_results(self):
        planned = plan_phases(self.config)
        report = build_report(self.config, planned)
        self.assertEqual(
            set(report["baseline"]["messages"]),
            {message.name for message in self.config.messages},
        )

    def test_saved_summary_matches_fresh_report(self):
        saved = json.loads((ROOT / "examples" / "summary.json").read_text())
        planned = plan_phases(self.config)
        self.assertEqual(saved, build_report(self.config, planned))

    def test_artifacts_are_reproducible(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            write_artifacts(self.config, Path(first))
            write_artifacts(self.config, Path(second))
            for name in ("summary.json", "trace.csv", "latency.svg"):
                self.assertEqual(
                    (Path(first) / name).read_bytes(),
                    (Path(second) / name).read_bytes(),
                )

    def test_cli_writes_all_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(CONFIG_PATH), "--output", directory]), 0)
            self.assertEqual(
                {path.name for path in Path(directory).iterdir()},
                {"summary.json", "trace.csv", "latency.svg"},
            )


if __name__ == "__main__":
    unittest.main()
