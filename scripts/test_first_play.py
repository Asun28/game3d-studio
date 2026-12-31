"""Synthetic controls for blind packets. No actual play or participants are implied."""
import json
from pathlib import Path
import tempfile
import unittest

import playtest


class FirstPlayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "one"
        example = Path(__file__).resolve().parents[1] / "assets/design-card.json"
        self.card = dict(playtest.read(example)[0], build="v1", assigned_tester="P007")
        self.stamp = playtest.prepare(self.card, self.folder)
        packet = self.folder / "packet"
        self.trial = playtest.read(packet / "brief.json")[0]["trial"]
        self.response = dict(trial=self.trial, tester="p007", kind="ai", first_play=True,
                             player_view_only=True, outside_help=False, clean_start=True,
                             stop="finished", events=[dict(noticed="tilt", action="wait", result="level")],
                             understood="weight matters", next="compare")
        self.decision = dict(trial=self.trial, verdict="observed", event=1, reason="test",
                             action="keep", next_test="contrast")

    def check(self, **changes):
        for name, data in (("response", {**self.response, **changes}), ("decision", self.decision)):
            (self.folder / (name + ".json")).write_text(json.dumps(data), encoding="utf-8")
        return playtest.evaluate(self.folder, self.stamp)["status"]

    def test_neutral_and_frozen(self):
        public = self.folder / "packet"
        self.assertEqual({p.name for p in public.iterdir()}, {"brief.json", "response.json"})
        data = "".join(p.read_text(encoding="utf-8") for p in public.iterdir())
        for key in ("prediction", "assigned_tester", "conditions", "signal"):
            self.assertNotIn(self.card[key], data)
        self.assertEqual(self.check(), "SUPPORTED")
        with self.assertRaisesRegex(ValueError, "Design changed"):
            playtest.evaluate(self.folder, "0" * 64)
        (public / "hint.txt").write_text("answer", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "packet"):
            self.check()

    def test_unexposed_assignee(self):
        with self.assertRaisesRegex(ValueError, "prior exposure"):
            playtest.validate(dict(self.card, assigned_tester=self.card["team"][0].upper()))
        for patch in (dict(tester="Other"), dict(tester=self.card["team"][0]), dict(first_play=1),
                      dict(player_view_only=False), dict(outside_help=True), dict(clean_start=False),
                      dict(stop="interrupted"), dict(trial="other"), dict(stop="limit"), dict(events=[])):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.check(**patch)

    def test_miss_and_uncertainty_survive(self):
        self.decision.update(verdict="missed", action="revise")
        self.assertEqual(self.check(stop="stuck"), "MISSED")
        self.decision.update(verdict="inconclusive", action="retest")
        self.assertEqual(self.check(stop="interrupted"), "BLOCKED")
        self.decision.update(action="keep")
        with self.assertRaises(ValueError):
            self.check()
        self.decision.update(verdict="observed", event=True)
        with self.assertRaises(ValueError):
            self.check()


if __name__ == "__main__":
    unittest.main()
