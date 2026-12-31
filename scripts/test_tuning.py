"""Synthetic standalone CSV controls for tuning.py. No engine or recorded player data needed."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from types import SimpleNamespace
import unittest

import frames
import tuning


class TuningTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.base = self.profile("old", (18, 22))

    def profile(self, build="new", rounds=(15, 17), tail=24, count=100, budget=25, **settings):
        folder = Path(mkdtemp(dir=self.root))
        profile = folder / "profile.json"
        config = dict(build=build, device="fixture", engine="local", display="1080p",
                      quality="normal", clock="app", route="A", warmup="100 frames",
                      max_regression_pct=5)
        profile.write_text(json.dumps({**config, **settings}), encoding="utf-8")
        inputs = []
        for i, p95 in enumerate(rounds):
            csv = folder / f"round{i}.csv"
            # The two slowest frames determine P99, without moving nearest-rank P95.
            values = [p95] * (count - 2) + [tail, tail]
            csv.write_text("frame,ms\n" + "".join(f"{j},{ms}\n" for j, ms in enumerate(values)),
                           encoding="utf-8")
            inputs.append(csv)
        out = folder / "frames.json"
        args = SimpleNamespace(workload="csv", count=count, rounds=len(inputs), inputs=inputs,
                               p95_ms=budget, profile=profile, out=out)
        out.write_text(json.dumps(frames.capture(args)), encoding="utf-8")
        return out

    def test_gain_and_tail_boundaries(self):
        candidate = self.profile(tail=30)
        result = tuning.compare(self.base, candidate, 20, 25)
        self.assertEqual(result["status"], "REVIEW_CANDIDATE")
        self.assertAlmostEqual(result["median_gain_pct"], 20)
        self.assertAlmostEqual(result["worst_p99_delta_pct"], 25)
        for gain, tail in [(20.1, 25), (20, 24.9)]:
            with self.subTest(gain=gain, tail=tail):
                self.assertEqual(tuning.compare(self.base, candidate, gain, tail)["status"], "KEEP_BASELINE")

    def test_overlap_slower_and_budget(self):
        for rounds, status in [((13, 18), "RETEST"), ((23, 24), "KEEP_BASELINE")]:
            # Distinct tails keep tied P95 values independent from old round data.
            result = tuning.compare(self.base, self.profile(rounds=rounds, tail=25), 10, 5)
            self.assertEqual(result["status"], status)
        old = self.profile("old", (18, 22), budget=16)
        self.assertEqual(tuning.compare(old, self.profile(budget=16), 10, 0)["status"], "KEEP_BASELINE")
        self.assertEqual(tuning.compare(old, self.profile(budget=16, rounds=(14, 16)), 10, 0)["status"],
                         "REVIEW_CANDIDATE")

    def test_unmatched_or_reused(self):
        for change in (dict(build=" old "), dict(build=" UnBuilt "), dict(rounds=(15, 18)), dict(rounds=(15,)),
                       dict(rounds=(14, 15, 16)), dict(count=101), dict(budget=24),
                       dict(route="B"), dict(clock="gpu"), dict(quality="low"), dict(max_regression_pct=9)):
            with self.subTest(change=change):
                candidate = self.profile(**change)
                with self.assertRaises(ValueError):
                    tuning.compare(self.base, candidate, 10, 5)

    def test_replay_detects_tampering(self):
        for name in ("frames.json", "profile.json", "round0.csv"):
            with self.subTest(file=name):
                candidate = self.profile()
                path = candidate.with_name(name)
                if path == candidate:
                    record = json.loads(path.read_text(encoding="utf-8"))
                    record["median_p95_ms"]["scenario"] = 1
                    path.write_text(json.dumps(record), encoding="utf-8")
                elif path.suffix == ".csv":
                    # Keep the CSV and its P95/P99 valid while altering a single interval.
                    text = path.read_text(encoding="utf-8")
                    path.write_text(text.replace("0,15", "0,14", 1), encoding="utf-8")
                else:
                    with path.open("a", encoding="utf-8") as f:
                        f.write(" ")
                with self.assertRaises(ValueError):
                    tuning.compare(self.base, candidate, 10, 5)

    def test_compared_receipt_is_not_standalone(self):
        candidate = self.profile()
        report = frames.replay(candidate)
        frames.compare(report, self.base)
        candidate.write_text(json.dumps(report), encoding="utf-8")
        with self.assertRaises(ValueError):
            tuning.compare(self.base, candidate, 10, 5)

    def test_invalid_limits(self):
        candidate = self.profile()
        for gain, tail in ((0, 0), (100, 0), (float("nan"), 1), (10, -1), (10, float("inf"))):
            with self.subTest(gain=gain, tail=tail), self.assertRaises(ValueError):
                tuning.compare(self.base, candidate, gain, tail)


if __name__ == "__main__":
    unittest.main()
