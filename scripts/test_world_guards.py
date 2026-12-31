"""Local synthetic checkpoint regressions. Run with python3 -B scripts/test_world_guards.py."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import playtest
import world


class WorldGuards(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.directory = self.root / "game3d"
        self.directory.mkdir()
        self.plan_path = self.directory / "plan.json"
        self.path = self.directory / "checkpoint.json"
        self.cards = {p: dict(phase=p, check="Observe the cue") for p in world.PHASES if p != "world"}
        self.cards["gameplay"]["needs"] = ["WORLD"]
        self.plan = dict(schema=1, game="test", engine="test", target="test", start="A",
                         areas={"A": "play"}, routes=[], cards=self.cards)
        self.write_plan()

    def write_plan(self):
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")

    def current(self):
        return world.run(SimpleNamespace(root=self.root, command="next", source=None))

    def save(self, *keys, **updates):
        fields = dict(root=self.root, command="save", source="s1", build="b1", note="test",
                      passed=list(keys), proof="proof.json" if keys else None, block=[], reopen=[])
        return world.run(SimpleNamespace(**{**fields, **updates}))

    def proof(self, key, name="proof.json", **attachments):
        playtest.write(self.root / name, dict(source="s1", build="b1", run="synthetic",
                       passed=True, checks={key: dict(passed=True, observed="cue")}, **attachments))

    def test_writer_lock_and_stale_revision(self):
        before = self.current()["revision"]
        write = world.write

        def overlapping_save(path, state):
            with self.assertRaisesRegex(ValueError, "locked"):
                self.save(note="conflict")
            write(path, state)

        with patch.object(world, "write", overlapping_save):
            after = self.save(expect_revision=before)["revision"]
        self.assertEqual(after, self.current()["revision"])
        preserved = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "Stale revision"):
            self.save(expect_revision=before)
        self.cards["art"]["check"] = "New goal"
        self.write_plan()
        with self.assertRaisesRegex(ValueError, "Stale revision"):
            self.save(expect_revision=after)
        self.assertEqual(self.path.read_bytes(), preserved)
        self.assertFalse((self.directory / ".checkpoint.lock").exists())

    def test_external_edit_during_save(self):
        report = world.report

        def change_plan(*args):
            self.cards["art"]["check"] = "New goal"
            self.write_plan()
            return report(*args)

        with patch.object(world, "report", change_plan):
            with self.assertRaisesRegex(ValueError, "changed during save"):
                self.save()
        self.assertFalse(self.path.exists())

    def test_sweep_and_dependents_reopen(self):
        for key in ("foundation", "area:A", "WORLD", "gameplay"):
            filename = key.replace(":", "-") + ".json"
            self.proof(key, filename)
            self.save(key, proof=filename)
        (self.root / "area-A.json").unlink()
        result = self.current()
        self.assertEqual(result["passed"], 1)
        self.assertEqual(set(result["stale"]), {"area:A", "WORLD", "gameplay"})
        self.assertFalse(result["world_replayed"])

    def test_participant_kind_on_save_and_resume(self):
        key = "foundation"
        plan_card = self.cards[key]
        plan_card.update(blind_play=True, blind_kind="human")
        self.write_plan()
        card = dict.fromkeys(playtest.FIELDS, "test")
        card.update(source="s1", build="b1", card=key, team=["author"], max_actions=1,
                    prediction=plan_card["check"])
        folder = self.root / "trial"
        stamp = playtest.prepare(card, folder)
        response, _ = playtest.read(folder / "packet" / "response.json")
        response.update(tester="observer", kind="ai", first_play=True, player_view_only=True,
                        clean_start=True, outside_help=False, stop="finished", understood="jump",
                        next="go", events=[dict(noticed="cue", action="jump", result="crossed")])
        playtest.write(folder / "response.json", response)
        playtest.write(folder / "decision.json", dict(trial=response["trial"], verdict="observed",
                       action="keep", event=1, reason="saw cue", next_test="no cue"))
        receipt = folder / "receipt.json"
        playtest.write(receipt, playtest.evaluate(folder, stamp))
        self.proof(key, blind_play=dict(path="trial/receipt.json", sha256=playtest.read(receipt)[1]))
        with self.assertRaisesRegex(ValueError, "Wrong participant kind"):
            self.save(key)
        plan_card.update(blind_kind="ai")
        self.write_plan()
        self.assertEqual(self.save(key)["passed"], 1)
        self.assertEqual(self.current()["passed"], 1)
        plan_card.update(blind_kind="human")
        self.write_plan()
        self.assertEqual(self.current()["stale"][key], "scope changed")
        plan_card.update(blind_kind="any")
        self.write_plan()
        with self.assertRaisesRegex(ValueError, "blind_kind"):
            self.current()


if __name__ == "__main__":
    unittest.main()
