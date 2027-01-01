"""Offline contact regressions. Set GAME3D_BLENDER for a fresh synthetic scene."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import contact_trace as ct
import world

S = Path(__file__).resolve().parent
BLENDER = os.environ.get("GAME3D_BLENDER")


def dump(obj):
    return json.dumps(obj).encode()


class Motion(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.build = ct.fingerprint(b"game")
        self.plan = dict(card="foundation", conditions="test", unit="css_px", contacts=[
            dict(name="hold", marker="palm", target="bowl", window_ms=[0,100], limit=.5, min_motion=5, max_gap_ms=50)])
        self.samples = [dict(ms=i*50, marker=[4*i,2], target=[4*i,2], visible=True) for i in range(3)]
        self.trace = dict(build=self.build, conditions="test", unit="css_px", contacts=dict(hold=self.samples),
                          plan_sha256=ct.fingerprint(dump(self.plan)))

    def check(self):
        return ct.replay(dump(self.plan),dump(self.trace),self.build)

    def test_peak_and_return(self):
        self.assertEqual(self.check()["status"], "PASS")
        self.samples[1]["marker"][0] += 1
        r = self.check()
        self.assertEqual(r["status"],"FAIL")
        self.assertEqual(r["contacts"][0]["worst_ms"],50)
        self.assertEqual(len(r["contacts"][0]["neighbours"]),3)

    def test_bad_observations(self):
        for patch in (dict(visible=False),dict(visible=1),dict(marker=[1]),dict(marker=[True,0]),
                      dict(ms=0),dict(ms=67),dict(target=[float("inf"),1]),dict(extra=True)):
            with self.subTest(patch=patch):
                self.trace["contacts"]["hold"]=[self.samples[0],dict(self.samples[1], **patch), self.samples[2]]
                self.assertEqual(self.check()["status"], "BLOCKED")
        for data in ([],self.samples[:1],[self.samples[0],self.samples[2]],self.samples[::-1]):
            self.trace["contacts"]["hold"]=data
            self.assertEqual(self.check()["status"],"BLOCKED")
        del self.trace["contacts"]["hold"]
        self.assertEqual(self.check()["status"],"BLOCKED")

    def test_static_target_and_mixed(self):
        self.plan["contacts"].append(dict(self.plan["contacts"][0],name="other"))
        self.trace["plan_sha256"]=ct.fingerprint(dump(self.plan))
        self.trace["contacts"]["other"]=[dict(s,target=[0,0]) for s in self.samples]
        self.samples[0]["marker"][1]=8
        r=self.check()
        self.assertTrue(r["contains_failure"])
        self.assertEqual(r["status"],"BLOCKED")

    def test_wrong_sources(self):
        for k in ("plan_sha256","conditions","unit","build"):
            with self.subTest(k=k),self.assertRaisesRegex(ValueError,"wrong build"):
                ct.replay(dump(self.plan), dump(dict(self.trace,**{k:"bad"})),self.build)
        with self.assertRaisesRegex(ValueError,"duplicate"):
            ct.read(b'{"x":1,"x":1}')
        self.plan["contacts"][0]["marker"]="bowl"
        self.trace["plan_sha256"]=ct.fingerprint(dump(self.plan))
        with self.assertRaisesRegex(ValueError,"rule"):
            self.check()

    def test_time_bounds_and_roundoff(self):
        for t in (0,25,50):
            self.trace["contacts"]["hold"]=[dict(self.samples[i],ms=t+50*i) for i in range(2)]
            self.assertEqual(self.check()["status"],"BLOCKED")
        self.plan["contacts"][0]["max_gap_ms"]=1000/60
        self.trace["plan_sha256"]=ct.fingerprint(dump(self.plan))
        self.trace["contacts"]["hold"]=[dict(marker=[i,0],target=[i,0],ms=i*1000/60,visible=True) for i in range(7)]
        self.assertEqual(self.check()["status"],"PASS")
        self.plan["contacts"][0]["target"]="palm "
        self.trace["plan_sha256"]=ct.fingerprint(dump(self.plan))
        with self.assertRaisesRegex(ValueError,"rule"):
            self.check()

    def test_precision_and_partial(self):
        self.samples[0].update(marker=[2**60,0],target=[2**60+2,0])
        self.assertIn("precision", self.check()["contacts"][0]["reason"])
        self.samples[0].update(marker=[9,0],target=[0,0])
        self.samples[2]["visible"]=False
        result=self.check()
        self.assertEqual(result["status"],"BLOCKED")
        self.assertTrue(result["contains_failure"])
        self.assertEqual(result["contacts"][0]["first_over_ms"],0)

    def test_metric(self):
        self.trace["unit"]=self.plan["unit"]="mm"
        self.trace["plan_sha256"]=ct.fingerprint(dump(self.plan))
        self.assertEqual(self.check()["status"],"BLOCKED")
        for s in self.samples:
            for k in ("marker","target"):
                s[k].append(0)
        self.assertEqual(self.check()["status"],"PASS")

    def test_cli(self):
        r=self.root
        (r/"build").write_bytes(b"game")
        (r/"plan").write_bytes(dump(self.plan))
        for i,expected in enumerate(("PASS","FAIL","BLOCKED")):
            if i==1:self.samples[1]["marker"][0]+=2
            if i==2:self.samples[1]["visible"]=False
            (r/"trace").write_bytes(dump(self.trace))
            argv=[sys.executable,"-B"]+["-O"]*sys.flags.optimize+[str(S/"contact_trace.py"),
                  "--build","build","--plan","plan","--trace","trace","--out",str(i)]
            run=subprocess.run(argv,cwd=r,capture_output=True,timeout=10)
            self.assertEqual(run.returncode,i,run.stderr)
            self.assertEqual(json.loads((r/str(i)).read_bytes())["status"],expected)
        attempt=subprocess.run(argv,cwd=r,capture_output=True,timeout=10)
        self.assertEqual(attempt.returncode,2)
        self.assertIn(b"File exists",attempt.stderr)

    def test_checkpoint_reopens(self):
        d=self.root/"game3d"
        d.mkdir()
        cards={k:dict(phase=k,check="Check the contact") for k in world.PHASES if k!="world"}
        cards["foundation"]["contact_sha256"]=self.trace["plan_sha256"]
        plan=dict(schema=1,game="g",engine="e",target="t",start="a",areas={"a":"area"},routes=[],cards=cards)
        typo=copy.deepcopy(plan)
        typo["cards"]["foundation"]["contacts_sha256"]="a"*64
        with self.assertRaisesRegex(ValueError,"Use contact_sha256"):
            world.compile_plan(typo)
        (d/"plan.json").write_bytes(dump(plan))
        for path, obj in (("raw",self.trace),("criteria",self.plan),("report",self.check())):
            (self.root/path).write_bytes(dump(obj))
        proof=dict(build=self.build,source="s",passed=True,run="browser",
                   checks=dict(foundation=dict(passed=True,observed="marker")))
        def save():
            (self.root/"proof").write_bytes(dump(proof))
            return world.run(SimpleNamespace(root=self.root,command="save",source="s",build=self.build,
                 passed=["foundation"],proof="proof",block=[],reopen=[],note="smoke"))
        with self.assertRaisesRegex(ValueError,"Missing contact"):save()
        proof["contact_trace"]=dict(path="report",sha256=ct.fingerprint(dump(self.check())),plan="criteria",trace="raw")
        self.assertEqual(save()["passed"],1)
        for filename in ("report","raw","criteria"):
            p=self.root/filename
            original=p.read_bytes()
            p.write_bytes(original+b" ")
            result=world.run(SimpleNamespace(root=self.root,command="next",source=None))
            self.assertIn("foundation",result["stale"])
            p.write_bytes(original)


@unittest.skipUnless(BLENDER,"set GAME3D_BLENDER to a trusted local Blender")
class BlenderMotion(unittest.TestCase):
    def test_blender(self):
        with TemporaryDirectory() as folder:
            cwd=Path(folder)
            def run(script, args, expected=0, source=()):
                path=S/script
                # Use the embedded interpreter, including its selected optimisation mode.
                expr=(f"p={str(path)!r};exec(compile(open(p,'rb').read(),p,'exec',optimize={sys.flags.optimize}),"
                      "{'__name__':'__main__','__file__':p})")
                res=subprocess.run([BLENDER,"-b","--factory-startup","--disable-autoexec",*source,
                                    "--python-exit-code","17","--python-expr",expr,"--",*args],
                                   cwd=cwd,timeout=100,capture_output=True,text=True)
                self.assertEqual(res.returncode,expected,res.stdout+res.stderr)
                return res.stdout
            run("contact_fixture.py",["test.blend"])
            scene=ct.fingerprint((cwd/"test.blend").read_bytes())
            plan=json.loads((S.parent/"assets/contact-example.json").read_bytes())
            def check(name, status):
                (cwd/"plan.json").write_bytes(dump(plan))
                out=run("contact_check.py",[str(cwd/"plan.json"),str(cwd/name)],0 if status=="PASS" else 17,
                        [str(cwd/"test.blend")])
                self.assertIn("CONTACT CHECK "+status,out)
                r=json.loads((cwd/name).read_bytes())
                self.assertEqual((r["status"],r["source_sha256"],r["plan_sha256"]),(status,scene,ct.fingerprint(dump(plan))))
                self.assertEqual(ct.fingerprint((cwd/"test.blend").read_bytes()),scene)
                return r
            base=copy.deepcopy(plan)
            stable=check("clean","PASS")
            grip,foot=plan["contacts"]
            grip["marker"]["object"]="GripSlip"
            foot["travel"]["object"]="TooFast"
            plan["contacts"]+=[dict(grip,name="seat",marker=dict(object="OffsetGrip"),expected=[.1,0,0]),
                               dict(grip,name="thumb",marker=dict(object="HandRig",bone="Thumb"))]
            failed=check("negative","FAIL")
            for r,(peak,first) in zip(failed["contacts"],[(12,7),(45,2),(10,1),(5,4)],strict=True):
                self.assertEqual((r["status"],r["first_over_frame"]),("FAIL",first))
                self.assertAlmostEqual(r["peak_mm"],peak,places=2)
            plan["contacts"].append(dict(grip,name="absent",marker=dict(object="absent")))
            plan["contacts"].append(dict(name="remote", frames=[1,4], marker=dict(object="Remote"),
                                         expected=[10000000.01,0,0],limit_mm=2))
            mixed=check("partial","BLOCKED")
            self.assertTrue(mixed["contains_failure"])
            self.assertIn("Missing",mixed["contacts"][-2]["reason"])
            self.assertIn("Rebase",mixed["contacts"][-1]["reason"])
            plan=base
            self.assertEqual(check("repeat","PASS")["contacts"],stable["contacts"])


if __name__ == "__main__":
    unittest.main()
