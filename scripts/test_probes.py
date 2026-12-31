"""Run with python3 scripts/test_probes.py. Set GAME3D_CHROME for optional Playwright tests."""
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent
CHROME = os.getenv("GAME3D_CHROME")
MODES = {"normal": (), "optimized": ("-O",), "stripped": ("-OO",)}
HTML = """<!doctype html><canvas width=160 height=100></canvas><script>
const ctx = document.querySelector('canvas').getContext('2d');
function draw(x) {
  ctx.clearRect(0, 0, 160, 100);
  ctx.fillStyle='#00ff00';
  ctx.fillRect(x-10, 40, 20, 20);
}
window.pixel=(x,y)=>Array.from(ctx.getImageData(x,y,1,1).data);
draw(40);
addEventListener('keydown', e => {
  if (e.code==='ArrowRight') draw(120);
  if (e.code==='KeyR') draw(40);
});
</script>"""


class ProbeTests(unittest.TestCase):
    def test_no_removable_checks(self):
        failures = []
        for path in sorted(SCRIPTS.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            failures.extend(f"{path.name}:{n.lineno}" for n in ast.walk(tree)
                            if isinstance(n, ast.Assert))
        self.assertEqual(failures, [], "Replace removable checks with explicit failures")

    def exercise(self, mode, case):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = case if case in ("scene", "asset", "gnm") else "singlefile"
            if case == "scene":
                (root / "bad.blend").write_bytes(b"corrupt")
                args, reason = ["--", "bad.blend", "new.png"], "scene SHA-256 mismatch"
            elif case == "asset":
                args, reason = ["--"], "expected -- NEW_OUTPUT_DIRECTORY"
            elif case == "gnm":
                (root / "gnm_head.npz").write_bytes(b"corrupt")
                args, reason = ["."], "gnm_head.npz: size or SHA-256 mismatch"
            else:
                html = HTML.replace("draw(120)", "draw(40)") if case == "frozen" else HTML
                if case == "console":
                    html += "<script>console.error('deliberate control')</script>"
                (root / "index.html").write_text(html, encoding="utf-8")
                args = ["index.html", str(Path(CHROME).resolve()) if CHROME else "unused"]
                reason = "move: pixel check failed" if case == "frozen" else None
                if case == "console":
                    reason = "browser errors"
                if case == "singlefile":
                    (root / "extra.txt").touch()
                    reason = "fixture directory must contain only the HTML file"

            env = os.environ.copy()
            env.pop("PYTHONOPTIMIZE", None)
            cmd = [sys.executable, "-B", *MODES[mode], str(SCRIPTS / f"{script}_probe.py"), *args]
            run = subprocess.run(cmd, cwd=root, env=env, timeout=45, capture_output=True, text=True)
            if reason:
                self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
                self.assertIn(f"FAIL {script}_probe: ", run.stderr)
                self.assertIn(reason, run.stderr)
                self.assertFalse((root / "new.png").exists())
            else:
                self.assertEqual(run.returncode, 0, run.stderr)
                report = json.loads(run.stdout)
                self.assertEqual(report["checks"], "initial,input,reset,reload")
                self.assertEqual((report["errors"], report["external_requests"]), (0, 0))


def make_case(mode, case):
    def test(self):
        self.exercise(mode, case)
    if case in ("frozen", "working", "console"):
        test = unittest.skipUnless(CHROME, "GAME3D_CHROME not set")(test)
    return test


for mode in MODES:
    for case in ("scene", "asset", "gnm", "singlefile", "frozen", "working", "console"):
        setattr(ProbeTests, f"test_{mode}_{case}", make_case(mode, case))

if __name__ == "__main__":
    unittest.main()
