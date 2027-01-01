import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import retention

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parent / "assets" / "retention-example.json"


class Retention(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(SAMPLE.read_text(encoding="utf-8"))

    def invalid(self, obj):
        with self.assertRaises(ValueError):
            retention.summarise(obj)

    def test_weight_by_players_and_close_windows(self):
        r = retention.summarise(self.data)
        self.assertEqual(r["status"], "FIXTURE_ONLY")
        a = r["windows"]
        self.assertEqual(a["D1"]["percent"], 12.0)
        self.assertEqual(a["D7"], dict(returned=4, eligible=10, pending=90, percent=40))
        self.assertIsNone(a["D30"]["percent"])
        self.assertIsNone(a["D30"]["returned"])

    def test_exact_day_can_rise(self):
        self.data.update(population="human", through="2026-12-02")
        a, b, c = self.data["cohorts"]
        a["d30"], b["d30"], b["d7"], c["d7"] = 9, 50, 0, 0
        r = retention.summarise(self.data)
        self.assertEqual(r["status"], "REPORTED_COUNTS")
        self.assertEqual(r["windows"]["D30"]["percent"], 59)

    def test_zero_not_missing(self):
        a = self.data["cohorts"][0]
        a["d7"] = 0
        self.assertEqual(retention.summarise(self.data)["windows"]["D7"]["percent"], 0)
        a["d7"] = None
        self.invalid(self.data)

    def test_no_prediction_or_mixed_source(self):
        for k, v in [("population", "ai"), ("population", "mixed"), ("population", "bot"),
                     ("schema", "rolling"), ("through", "2026-11-02"), ("last", "2026-11-04"),
                     ("variant", ""), ("first", "2026-11-02"), ("segment", True)]:
            self.invalid({**self.data, k: v})

    def test_bad_counts_dates_and_unexpected_fields(self):
        for k, v in [("d1", True), ("d1", -1), ("d1", 11), ("players", 1.5),
                     ("d7", "4"), ("day0", "2026-11-02"), ("d30", 0),
                     ("id", "private"), ("day0", "2026-02-30")]:
            data = copy.deepcopy(self.data)
            data["cohorts"][0][k] = v
            self.invalid(data)

    def test_cli_optimised_failures_never_echo_private_data(self):
        raw = SAMPLE.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "private-name"
            for content in ('{"x":"private-name"}', raw.replace('"players":10', '"players":10,"players":10'),
                            raw.replace('"d1":3', '"d1":true')):
                f.write_text(content, encoding="utf-8")
                p = subprocess.run([sys.executable, "-B", "-OO", str(HERE / "retention.py"), str(f)],
                                   text=True, capture_output=True)
                self.assertEqual(p.returncode, 2)
                self.assertEqual(p.stdout, "")
                self.assertNotIn("private-name", p.stderr)
                self.assertEqual(json.loads(p.stderr)["status"], "INVALID")


if __name__ == "__main__":
    unittest.main()
