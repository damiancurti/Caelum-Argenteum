"""Exercise the timing and roster checks against the stored observation format."""

from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report


class TimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        runs = json.loads(gzip.decompress((HERE / "traces.json.gz").read_bytes()))
        cls.sample = next(run for run in runs if run["case"].isdecimal())
        cls.mansion = next(run for run in runs if run["case"] == "mansion")

    def setUp(self):
        self.run_data = deepcopy(self.sample)
        self.view = self.run_data["views"]["gate_ground"]

    def test_exact_budget_and_rolling_window(self):
        start = round((self.view["marker_qpc_ms"][0] + 200) * 10000)
        self.view.update(
            qpc_100ns=[start + 125000 * i for i in range(61)],
            frames=60,
            fps=80,
            p95_ms=12.5,
            p99_ms=12.5,
            max_ms=12.5,
        )
        row = next(
            r for r in report.rows([self.run_data]) if r["view"] == "gate_ground"
        )
        self.assertEqual(
            (row["mean_fps"], row["slowest_60_frame_fps"], row["over_budget_pct"]),
            (80, 80, 0),
        )
        # The first 60 intervals are fast. The last full rolling window includes a stall.
        self.view["qpc_100ns"].append(start + 11000000)
        self.view.update(frames=61, fps=55.455, p99_ms=350, max_ms=350)
        row = next(
            r for r in report.rows([self.run_data]) if r["view"] == "gate_ground"
        )
        self.assertEqual(
            row["slowest_60_frame_fps"], round(60000 / (59 * 12.5 + 350), 3)
        )
        self.assertEqual(row["over_budget_pct"], 1.64)

    def test_missing_or_duplicate_presentation(self):
        self.view["qpc_100ns"][5] = self.view["qpc_100ns"][4]
        with self.assertRaises(ValueError):
            list(report.rows([self.run_data]))

    def test_roster_drift(self):
        self.view["end"]["defenders"] -= 1
        with self.assertRaises(ValueError):
            list(report.rows([self.run_data]))

    def test_camera_movement(self):
        self.view["end"]["yaw"] += 90
        with self.assertRaises(ValueError):
            list(report.rows([self.run_data]))

    def test_stale_gate_camera(self):
        run = deepcopy(self.mansion)
        for marker in ("begin", "end"):
            run["views"]["gate_front"][marker].update(x=-4352, y=-14016)
        with self.assertRaises(ValueError):
            list(report.rows([run]))

    def test_unmatched_repeats(self):
        for key in ("checkpoint_sha256", "game_sha256", "layer_sha256"):
            changed = deepcopy(self.run_data)
            changed["repeat"] += 1
            changed[key] = "different"
            with self.subTest(key=key), self.assertRaises(ValueError):
                list(report.rows([self.run_data, changed]))


if __name__ == "__main__":
    unittest.main()
