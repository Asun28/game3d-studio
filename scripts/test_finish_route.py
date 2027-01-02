"""Offline contract tests. GAME3D_CHROME adds a live, isolated fail-repair replay."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import check_game as play
import finish_route as finish
import verify
import world

ASSETS = Path(__file__).resolve().parents[1] / "assets"


class FinishTests(unittest.TestCase):
    def setUp(self):
        self.suite = verify.read(ASSETS / "finish-suite.json")
        self.case = self.suite["cases"][0]
        self.spec = dict(case="beacon", html="build.html", suite="suite.json",
                         sha256=play.fingerprint(ASSETS / "finish-suite.json"), via=[1, 4, 6],
                         effect=[2, 7, 9], controls=[{"key": "ArrowRight"}, {"key": "Enter"}])
        self.plan = verify.read(ASSETS / "plan.json")
        self.card = self.plan["cards"]["BOOT"]
        self.card["finish_route"] = self.spec

    def test_scope_changes_and_legacy_card(self):
        def sig():
            return world.compile_plan(self.plan)[1]["BOOT"]
        self.assertEqual(finish.route_case(self.spec, self.suite)["id"], "beacon")
        before = sig()
        self.spec["case"] = "another"
        self.assertNotEqual(sig(), before)
        del self.card["finish_route"]
        self.assertNotEqual(sig(), before)
        self.card["finishRoute"] = self.spec
        with self.assertRaisesRegex(ValueError, "finish_route"):
            sig()

    def test_cannot_replace_goal_with_ordinary_pass(self):
        proof = dict(build="b", source="s", passed=True, run="QA",
                     checks={"BOOT":dict(passed=True, observed="menu")})
        with self.assertRaisesRegex(ValueError, "Missing finish replay"):
            world.check_card(self.plan, "BOOT", proof, None, "s", "b", Path.cwd())
        with self.assertRaisesRegex(ValueError, "Missing finish case"):
            finish.route_case({**self.spec, "case":"other"}, self.suite)

    def test_no_skip_or_spliced_replay(self):
        for bad in [{"key":"F9"}, {"click":"#warp"}]:
            self.case["steps"][2] = bad
            with self.assertRaisesRegex(ValueError, "continuous route"):
                finish.route_case(self.spec, self.suite)
        self.case["steps"][2] = {"key":"ArrowRight"}
        self.case["steps"][6] = {"reload":True}
        self.case["transitions"].pop()
        with self.assertRaisesRegex(ValueError, "continuous route"):
            finish.route_case(self.spec, self.suite)

    def test_need_start_mid_end_consequence_and_picture(self):
        for patch in (dict(via=[1,6]), dict(via=[1,4,4]), dict(via=[True,4,6]),
                      dict(effect=[1,6]), dict(effect=[2,7,100]), dict(controls=[])):
            with self.assertRaises(ValueError):
                finish.route_case({**self.spec, **patch}, self.suite)
        self.case["steps"].pop()
        del self.case["views"]
        with self.assertRaisesRegex(ValueError, "capture"):
            finish.route_case(self.spec, self.suite)

    def test_pending_effect_and_automatic_finish(self):
        # A reward already pocketed before the player reaches the goal is insufficient.
        self.case["steps"][6] = {"exact":["#bonus","Off"]}
        self.case["transitions"].pop()
        with self.assertRaisesRegex(ValueError, "pending effect"):
            finish.route_case(self.spec, self.suite)
        self.case["steps"][4:8] = [{"exact":["#signal","Off"]}, {"key":"ArrowRight"},
                                  {"exact":["#zone","Tower"]}]
        self.case["transitions"] = [[1,4],[4,7],[2,8],[5,8]]
        auto = {**self.spec, "via":[1,4,7], "effect":[2,5,8]}
        self.assertEqual(finish.route_case(auto, self.suite)["id"],"beacon")

    def test_need_separate_observable(self):
        for n in (2, 7, 9):
            self.case["steps"][n-1]["exact"][0] = "#zone"
        with self.assertRaisesRegex(ValueError, "Separate route"):
            finish.route_case(self.spec, self.suite)

    @unittest.skipUnless(os.getenv("GAME3D_CHROME"), "set GAME3D_CHROME to test a live route")
    def test_real_controls_failure_repair_resume(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "game3d").mkdir()
            play.write(root / "game3d/plan.json", self.plan)
            game = root / self.spec["html"]
            suite = root / self.spec["suite"]
            suite.write_bytes((ASSETS / "finish-suite.json").read_bytes())
            good = (ASSETS / "finish-fixture.html").read_bytes()
            game.write_bytes(good.replace(b"position===2", b"position===3"))
            env = {**os.environ, "PYTHONDONTWRITEBYTECODE":"1", "PYTHONOPTIMIZE":str(sys.flags.optimize)}

            def run(dest, code, *args):
                p = subprocess.run([sys.executable, "-B", str(verify.SCRIPT), game.name,
                                    "--suite", suite.name, "--chromium", os.environ["GAME3D_CHROME"],
                                    "--out", dest, *args], cwd=root, timeout=100, env=env,
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, code, p.stderr + p.stdout)
                return verify.read(root / dest / "verify.json")

            bad = run("broken", 1)
            self.assertEqual(bad["status"], "FAIL")
            self.assertEqual([r["failed_step"]["observed"] for r in bad["cases"][0]["rounds"]], ["Off"]*2)
            # Keep the text and objective state correct, but suppress the visible lamp.
            game.write_bytes(good.replace(b"toggle('lit',lit)", b"toggle('lit',false)"))
            dark = run("dark", 1)
            self.assertEqual(dark["status"], "FAIL")
            self.assertEqual(len(dark["errors"]), 2)
            self.assertTrue(all("lamp contrast" in msg for msg in dark["errors"]))
            game.write_bytes(good)
            fixed = run("fixed", 0, "--after", "broken")
            self.assertEqual(fixed["previous"], play.fingerprint(root / "broken/verify.json"))
            link = dict(path="fixed/verify.json", sha256=play.fingerprint(root / "fixed/verify.json"))
            proof = dict(source="test", build=play.fingerprint(game), run="beacon", passed=True,
                         checks={"BOOT":dict(passed=True, observed="Tower lit")}, verified_suite=link)
            play.write(root / "proof.json", proof)
            save = SimpleNamespace(root=root, command="save", source="test", build=proof["build"],
                                   note="fixture", passed=["BOOT"], proof="proof.json", block=[], reopen=[])
            self.assertEqual(world.run(save)["passed"], 1)

            def resume():
                return world.run(SimpleNamespace(root=root, command="next", source="test"))

            self.assertEqual(resume()["passed"], 1)
            for path in [game, suite, root/"fixed/case-beacon/run-02/shot-lit.jpg"]:
                raw = path.read_bytes()
                path.write_bytes(raw+b" ")
                self.assertIn("BOOT", resume()["stale"])
                path.write_bytes(raw)
                self.assertEqual(resume()["passed"], 1)

            def update_receipt():
                (root/link["path"]).write_text(json.dumps(fixed),encoding="utf-8")
                link["sha256"] = play.fingerprint(root/link["path"])
                (root/"proof.json").write_text(json.dumps(proof),encoding="utf-8")
            row = fixed["cases"][0]["rounds"][1]["transitions"][-1]
            row["observed"][-1] = "Off"
            update_receipt()
            with self.assertRaisesRegex(ValueError, "contradicts"):
                world.run(save)
            row["observed"][-1] = "On"
            # Even a self-consistent file inventory must not splice half-runs.
            path = root/"fixed/case-beacon/play.json"
            report = verify.read(path)
            report["runs"][1]["actions"] = report["runs"][1]["actions"][4:]
            path.write_text(json.dumps(report),encoding="utf-8")
            fixed["files"]["case-beacon/play.json"] = play.fingerprint(path)
            update_receipt()
            with self.assertRaisesRegex(ValueError, "Incomplete finish round"):
                world.run(save)


if __name__ == "__main__":
    unittest.main()
