"""Offline synthetic integration tests. No project or package manager is invoked."""
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import world

CLI = Path(__file__).resolve().with_name("technology.cjs")


class TechnologyTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.card = self.root / "game3d/technology/FX"
        self.card.mkdir(parents=True)
        self.profile = dict(format="npm", platform="web", target="device-a", offline=True,
                            commercial=True, selected=["terrain"])
        self.manifest = dict(name="test", dependencies={"three": "~0.185.1", "procedural-terrains": "2.1.0"})
        self.lock = dict(lockfileVersion=3, packages={
            "": self.manifest, "node_modules/three": dict(version="0.185.1", license="MIT"),
            "node_modules/procedural-terrains": dict(version="2.1.0", peerDependencies=dict(three="~0.185.1"))
        })
        self.plan = json.loads((CLI.parent.parent / "assets/plan.json").read_text(encoding="utf-8"))
        cards = self.plan["cards"]
        cards["FX"] = cards.pop("BOOT")
        cards["FX"]["technology"] = ["terrain"]
        self.write("game3d/plan.json", self.plan)
        self.configure()

    def write(self, name, data):
        (self.root / name).write_text(json.dumps(data), encoding="utf-8")

    def configure(self):
        self.write(self.card / "profile.json", self.profile)
        self.write("package.json", self.manifest)
        self.write("package-lock.json", self.lock)

    def cli(self, phase="recommend", expect=0, selection=None):
        proc = subprocess.run(["node", str(CLI), phase, "--root", str(self.root), "--card", "FX",
                               "--select", selection or ",".join(self.profile["selected"])],
                              capture_output=True, timeout=15, encoding="utf-8")
        self.assertEqual(proc.returncode, expect, proc.stderr + proc.stdout)
        return json.loads(proc.stdout)

    def synthetic(self):
        doc = self.cli("template")
        doc.update(source="s1", build="b1")
        for e in doc["items"].values():
            for key in ("toolchain", "source", "baselineRevision", "outcome", "risks", "migration",
                        "pilot", "rollback", "recheck"):
                e[key] = "synthetic"
            for key in e["baseline"].keys() - {"device"}:
                e["baseline"][key] = e["candidate"][key] = "fixture"
            e.update(sourceCommit="a"*40, reviewDate="2027-01-01", runtime="target",
                     artifactPath="sample.dat", artifactSHA256=hashlib.sha256(b"sample").hexdigest(),
                     measurement=dict(metric="p95", unit="ms", bound="max", baseline=18,
                                      predicted=16, actual=15, budget=17))
            (self.root / "sample.dat").write_bytes(b"sample")
            for key, gate in e["gates"].items():
                path = "proof-" + key
                (self.root / path).write_bytes(key.encode())
                gate.update(result="pass", ref=path, sha256=hashlib.sha256(key.encode()).hexdigest())
        self.write(self.card / "evidence.json", doc)
        return doc

    def state(self):
        return world.run(SimpleNamespace(root=self.root, command="next", source=None))

    def save(self, receipt, build="b1"):
        proof = dict(source="s1", build=build, passed=True, run="synthetic",
                     checks=dict(FX=dict(passed=True, observed="ok", technology=receipt)))
        self.write("proof.json", proof)
        return world.run(SimpleNamespace(root=self.root, command="save", source="s1", build=build,
                                        passed=["FX"], proof="proof.json", note="trial", reopen=[], block=[]))

    def test_next_preflight_and_pilot_rejection(self):
        self.assertEqual(self.state()["technology"]["decision"]["status"], "pilot")
        with self.assertRaises(ValueError):
            self.save("invented")
        self.assertFalse((self.root / "game3d/checkpoint.json").exists())

    def test_resume_recomputes_receipt(self):
        self.synthetic()
        token = self.cli("adopt")["receipt"]["sha256"]
        self.assertEqual(self.save(token)["passed"], 1)
        self.assertEqual(self.state()["passed"], 1)
        (self.root / "proof-negativeControl").write_text("changed")
        self.assertIn("FX", self.state()["stale"])

    def test_wrong_identity_and_token(self):
        self.synthetic()
        token = self.cli("adopt")["receipt"]["sha256"]
        with self.assertRaises(ValueError):
            self.save(token, "other")
        with self.assertRaises(ValueError):
            self.save("0"*64)

    def test_stale_lock(self):
        self.synthetic()
        self.lock["packages"]["node_modules/three"]["version"] = "0.185.2"
        self.configure()
        self.assertIn("EVIDENCE_STALE", self.cli("adopt", 3)["candidates"][0]["failed"])

    def test_no_runtime_fails_closed_only_for_marked_work(self):
        with patch.object(world.shutil, "which", return_value=None):
            self.assertEqual(self.state()["technology"]["decision"]["status"], "blocked")
            with self.assertRaises(ValueError):
                self.save("invented")
            del self.plan["cards"]["FX"]["technology"]
            self.write("game3d/plan.json", self.plan)
            self.assertNotIn("technology", self.state())

    def test_shared_version_conflict(self):
        self.profile["selected"].append("vfx")
        self.configure()
        out = self.cli(expect=3)
        self.assertIn("COMBINATION_DISJOINT/three", out["decision"]["blockers"])
        self.assertIsNone(out["receipt"])

    def test_selection_and_path_scope(self):
        self.cli("adopt", 4, "vfx")
        doc = self.synthetic()
        doc["items"]["terrain"]["artifactPath"] = "../outside.dat"
        self.write(self.card / "evidence.json", doc)
        self.assertIn("terrain/PATH_INVALID", self.cli("adopt", 3)["decision"]["blockers"])

    def test_hash_and_permissions(self):
        doc = self.synthetic()
        (self.root / "sample.dat").write_bytes(b"changed")
        self.assertIn("terrain/PROOF_HASH_MISMATCH", self.cli("adopt", 3)["decision"]["blockers"])
        doc["items"]["terrain"]["gates"]["permissions"]["result"] = "fail"
        self.write(self.card / "evidence.json", doc)
        self.assertIn("FAILED/permissions", self.cli("adopt", 3)["candidates"][0]["failed"])

    def test_material_evidence_roundtrip(self):
        self.profile["materialReview"] = True
        self.configure()
        doc = self.synthetic()
        entry = doc["items"]["terrain"]
        self.assertIsNone(self.cli()["receipt"])
        token = self.cli("adopt")["receipt"]["sha256"]
        self.assertEqual(self.save(token)["passed"], 1)
        (self.root / "proof-reflectionMotion").unlink()
        self.assertIn("FX", self.state()["stale"])
        self.assertIsNone(self.cli("adopt", 3)["receipt"])
        self.assertIn("materialBefore", entry["gates"])

    def test_material_mismatches(self):
        self.profile["materialReview"] = True
        self.configure()
        doc = self.synthetic()
        entry = doc["items"]["terrain"]
        for field in ["renderer", "displayTransform", "lighting", "exposure"]:
            with self.subTest(field=field):
                entry["candidate"][field] = "changed"
                self.write(self.card / "evidence.json", doc)
                self.assertIn("MATCHED_TARGET", self.cli("adopt", 2)["candidates"][0]["missing"])
                entry["candidate"][field] = "fixture"
        gates = entry["gates"]
        gates["materialAfter"] = gates["materialBefore"]
        self.write(self.card / "evidence.json", doc)
        self.assertIn("IDENTICAL_MATERIAL_CAPTURES", self.cli("adopt", 3)["candidates"][0]["failed"])

    def test_material_inventory_does_not_pass_visual(self):
        import pbr_audit
        doc = self.synthetic()
        raw = json.dumps(pbr_audit.audit({"asset": {"version": "2.0"}})).encode()
        (self.root / "proof-visual").write_bytes(raw)
        doc["items"]["terrain"]["gates"]["visual"]["sha256"] = hashlib.sha256(raw).hexdigest()
        self.write(self.card / "evidence.json", doc)
        self.assertIn("terrain/INVENTORY_IS_NOT_VISUAL_PROOF", self.cli("adopt", 3)["decision"]["blockers"])

    def test_sorted_inventory_stays_diagnostic(self):
        import pbr_audit
        self.profile['materialReview'] = True
        self.configure()
        doc = self.synthetic()
        raw = json.dumps(pbr_audit.audit({"asset": {"version": "2.0"}}), sort_keys=True).encode()
        (self.root / "proof-materialAfter").write_bytes(raw)
        doc["items"]["terrain"]["gates"]["materialAfter"]["sha256"] = hashlib.sha256(raw).hexdigest()
        self.write(self.card / "evidence.json", doc)
        self.assertIn("terrain/INVENTORY_IS_NOT_VISUAL_PROOF", self.cli("adopt", 3)["decision"]["blockers"])

    def test_reuse_of_stills_as_motion_or_fallback(self):
        self.profile["materialReview"] = True
        self.configure()
        for role in ("reflectionMotion", "materialFallback"):
            doc = self.synthetic()
            gates = doc["items"]["terrain"]["gates"]
            gates[role] = gates["materialAfter"]
            self.write(self.card / "evidence.json", doc)
            self.assertIn("STILL_REUSED/" + role, self.cli("adopt", 3)["candidates"][0]["failed"])

    def test_required_engine_peer_with_different_direct_engine(self):
        del self.manifest["dependencies"]["three"]
        self.manifest["dependencies"]["@babylonjs/core"] = "8.0.0"
        self.lock["packages"]["node_modules/@babylonjs/core"] = {"version":"8.0.0"}
        self.configure()
        self.synthetic()
        self.assertIn("ENGINE_MIX", self.cli("adopt", 3)["decision"]["blockers"])

    def test_material_policy_change_reopens(self):
        self.synthetic()
        self.profile["materialReview"] = True
        self.configure()
        self.assertIn("EVIDENCE_STALE", self.cli("adopt", 3)["candidates"][0]["failed"])
        doc = self.synthetic()
        del doc["items"]["terrain"]["gates"]["materialFallback"]
        self.write(self.card / "evidence.json", doc)
        self.assertIn("GATE/materialFallback", self.cli("adopt", 2)["candidates"][0]["missing"])

    def test_changed_build_reopens_technology(self):
        self.synthetic()
        self.save(self.cli("adopt")["receipt"]["sha256"])
        state = world.run(SimpleNamespace(root=self.root, command="save", source="s2", build="b2",
                                          passed=[], proof=None, note="new", reopen=[], block=[]))
        self.assertIn("FX", state["stale"])
        self.assertEqual(state["passed"], 0)

    def test_selected_optional_on_wrong_host(self):
        self.profile["os"] = "linux"
        self.manifest["optionalDependencies"] = {"procedural-terrains":
                                                  self.manifest["dependencies"].pop("procedural-terrains")}
        self.lock["packages"]["node_modules/procedural-terrains"].update(optional=True, os=["win32"])
        self.configure()
        self.synthetic()
        self.assertIn("HOST_MISMATCH/procedural-terrains", self.cli("adopt", 3)["project"]["issues"])

    def test_combined_license_policy(self):
        self.profile["denyLicenses"] = ["GPL-3.0-only"]
        for expression in ["MIT AND GPL-3.0-only", "(MIT OR GPL-3.0-only)"]:
            self.lock["packages"]["node_modules/three"]["license"] = expression
            self.configure()
            self.synthetic()
            self.assertIn("DENIED_LOCK_LICENSE/three", self.cli("adopt", 3)["project"]["issues"])

    def test_future_evidence_or_missing_selection(self):
        doc = self.synthetic()
        proc = subprocess.run(["node", str(CLI), "adopt", "--root", str(self.root), "--card", "FX"],
                              capture_output=True, timeout=15, check=False)
        self.assertEqual(proc.returncode, 4)
        doc["items"]["terrain"]["reviewDate"] = "9999-12-31"
        self.write(self.card / "evidence.json", doc)
        self.assertIn("terrain/FUTURE_REVIEW", self.cli("adopt", 3)["decision"]["blockers"])

    def test_keep_never_authorises_adoption(self):
        self.profile["selected"] = []
        self.configure()
        proc = subprocess.run(["node", str(CLI), "adopt", "--root", str(self.root), "--card", "FX"],
                              capture_output=True, timeout=15, check=False)
        self.assertEqual(proc.returncode, 3)
        self.assertIsNone(json.loads(proc.stdout)["receipt"])

    def test_unity_and_neutral_without_three(self):
        for fmt, manifest, lock in [("upm", "Packages/manifest.json", "Packages/packages-lock.json"),
                                    ("neutral", "game3d/manifest.json", "game3d/lock.json")]:
            with self.subTest(fmt=fmt):
                (self.root / "Packages").mkdir(exist_ok=True)
                (self.card / "evidence.json").unlink(missing_ok=True)
                self.profile.update(format=fmt, platform="native", selected=["fx"],
                                    custom=[dict(id="fx", name="fixture", package="example.fx", version="1.0.0",
                                                 peers={}, platform="native", offline="verify", license="MIT")])
                self.configure()
                self.write(manifest, {"dependencies": {"example.fx": "1.0.0"}})
                self.write(lock, {"dependencies": {"example.fx": {"source": "registry", "version": "1.0.0"}}})
                self.synthetic()
                self.assertEqual(self.cli("adopt")["decision"]["admission"], "eligible")

    def test_no_script_execution(self):
        self.manifest["scripts"] = {"postinstall": "echo example > SHOULD_NOT_EXIST"}
        self.configure()
        self.assertEqual(self.cli(expect=2)["project"]["hookCount"], 1)
        self.assertFalse((self.root / "SHOULD_NOT_EXIST").exists())

    def test_no_empty_or_misspelled_card(self):
        for field, value in [("technology", []), ("technologies", ["new"]), ("technology", ["fx", "fx"])]:
            self.plan["cards"]["FX"].pop("technology", None)
            self.plan["cards"]["FX"][field] = value
            with self.assertRaises(ValueError):
                world.compile_plan(self.plan)
            self.plan["cards"]["FX"].pop(field)

if __name__ == "__main__":
    unittest.main()
