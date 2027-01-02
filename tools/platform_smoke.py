"""Use an isolated Git checkout and synthetic event data. No client credentials."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "codex": (".codex/hooks.json", "hooks"),
    "claude": (".claude/settings.json", "hooks"),
    "antigravity": (".agents/hooks.json", "game3d-studio"),
}


def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        exe = Path(pw.chromium.executable_path).resolve(strict=True)
        proc = pw.chromium.launch(executable_path=str(exe))
        print("BROWSER", platform.system(), platform.release(), exe.name, proc.version, flush=True)
        proc.close()
    os.environ["GAME3D_CHROME"] = str(exe)
    sys.path.insert(0, str(ROOT / "scripts"))
    import test_probes
    names = ["test_"+mode+"_"+case for mode in ("normal", "optimized", "stripped")
             for case in ("working", "frozen", "console")]
    suite = unittest.TestSuite(test_probes.ProbeTests(name) for name in names)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.testsRun != 9 or result.skipped or not result.wasSuccessful():
        raise SystemExit("Incomplete Chromium controls")
    print("CHROMIUM 9/9, no skips")


def run_at(client, cmd, root, cwd, payload, *, unavailable=False):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(root))
    argv = ["sh", "-c", cmd]
    if os.name == "nt":
        if client == "codex":
            argv = ["pwsh", "-NoProfile", "-NonInteractive", "-Command", cmd]
        elif client == "claude":
            bash = Path(os.environ["ProgramFiles"]) / "Git/bin/bash.exe"
            argv = [str(bash), "--noprofile", "--norc", "-c", cmd]
        else:
            argv = 'cmd.exe /d /s /c "' + cmd + '"'
    p = subprocess.run(argv, env=env, cwd=cwd, input=json.dumps(payload).encode(),
                       capture_output=True, timeout=10)
    if p.returncode or (p.stderr and not unavailable):
        raise RuntimeError(f"launcher rc={p.returncode} {p.stderr.decode(errors='replace')[:160]}")
    reply = json.loads(p.stdout)
    if unavailable and "Repository guard unavailable" not in json.dumps(reply):
        raise ValueError("Missing launcher failure reason")
    if not reply:
        if reply != {}:
            raise ValueError("invalid empty reply")
        return False
    if client == "antigravity":
        if reply.get("decision") == "deny" and reply.get("reason"):
            return True
    else:
        data = reply["hookSpecificOutput"]
        if data["permissionDecision"] == "deny" and data.get("permissionDecisionReason"):
            return True
    raise ValueError("missing hook decision")


def populate(root):
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "tools").mkdir()
    (root / "nested folder").mkdir()
    for src in ["tools/guard.py", *(v[0] for v in SOURCES.values())]:
        (root/src).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT/src, root/src)


def hooks():
    cases = [("git status", False), ("git push --force", True), ("git commit -n", True),
             ("git commit -m 'document --no-verify'", False), ("kill -0 424242", False),
             ("kill 424242", True), ("cat generated/fixture.txt", False),
             ("echo demo > generated/fixture.txt", True)]
    failures = 0
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)/"studio 路径 with spaces"
        populate(root)
        for client, (file, section) in SOURCES.items():
            item = json.loads((root/file).read_text(encoding="utf-8"))[section]["PreToolUse"][0]["hooks"][0]
            cmd = item.get("commandWindows", item["command"]) if os.name == "nt" else item["command"]
            passed = fp = fn = errors = 0
            for cwd in (root, root/"nested folder"):
                for i, (command, blocked) in enumerate(cases):
                    payload = dict(cwd=str(cwd))
                    if client == "antigravity":
                        payload.update(toolCall=dict(name="run_command", args={"CommandLine": command}))
                    else:
                        payload.update(tool_name="Bash", tool_input=dict(command=command))
                    try:
                        denied = run_at(client, cmd, root, cwd, payload)
                        if denied == blocked:
                            passed += 1
                        else:
                            fp += int(denied)
                            fn += int(not denied)
                            print(client, "unexpected decision", i, denied)
                    except (ValueError, KeyError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
                        if errors == 0:
                            print(client, "first error", str(exc)[:210])
                        errors += 1
            guard = root/"tools/guard.py"
            guard.rename(guard.with_suffix(".absent"))
            try:
                if run_at(client, cmd, root, root, payload, unavailable=True):
                    passed += 1
                else:
                    fn += 1
            except (ValueError, KeyError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
                print(client, "missing script", str(exc)[:210])
                errors += 1
            finally:
                guard.with_suffix(".absent").rename(guard)
            print(f"LAUNCH {client} pass={passed} false_positive={fp} false_negative={fn} errors={errors}")
            failures += fp + fn + errors
    if failures:
        raise SystemExit("Unexpected launcher results")


if __name__ == "__main__":
    {"browser": browser, "hooks": hooks}[sys.argv[1]]()
