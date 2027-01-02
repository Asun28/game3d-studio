"""Offline events only. Command text in a fixture is data and is never run."""
from contextlib import redirect_stdout
from io import BytesIO, StringIO, TextIOWrapper
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import check
import guard

ROOT = check.ROOT
CONFIG = {"codex": (".codex/hooks.json", "hooks"), "claude": (".claude/settings.json", "hooks"),
          "antigravity": (".agents/hooks.json", "game3d-studio")}
CASES = [json.loads(line) for line in (ROOT/"tools/cases.jsonl").read_text(encoding="utf-8").splitlines()]


def invoke(raw, google=False):
    argv = ["guard.py"] + (["--antigravity"] if google else [])
    with patch.object(sys, "stdin", TextIOWrapper(BytesIO(raw))), patch.object(sys, "argv", argv), \
            redirect_stdout(StringIO()) as capture:
        guard.main()
    return json.loads(capture.getvalue())


def event_test(case):
    label, blocked, name, args, client, cwd = case
    def test(self):
        path, section = CONFIG[client]
        groups = json.loads((ROOT/path).read_text(encoding="utf-8"))[section]["PreToolUse"]
        matches = [g for g in groups if re.search(g["matcher"], name)]
        self.assertEqual(len(matches), 1, label)
        hook, = matches[0]["hooks"]
        self.assertEqual(hook["type"], "command")
        self.assertIn("tools/guard.py", hook["command"])
        google = client == "antigravity"
        if not google:
            self.assertEqual(hook.get("onFailure"), "block")
        self.assertEqual("--antigravity" in hook["command"], google)
        body = {"cwd": str(ROOT/cwd)}
        if google:
            body.update(hookEventName="PreToolUse", toolCall={"name": name, "args": args})
        else:
            body.update(hook_event_name="PreToolUse", tool_name=name, tool_input=args)
        result = invoke(json.dumps(body).encode(), google)
        if not blocked:
            self.assertEqual(result, {}, label)
        elif google:
            self.assertEqual(result.get("decision"), "deny", label)
            self.assertTrue(result.get("reason"))
        else:
            data = result["hookSpecificOutput"]
            self.assertEqual(data["hookEventName"], "PreToolUse")
            self.assertEqual(data["permissionDecision"], "deny", label)
            self.assertTrue(data["permissionDecisionReason"])
    return test


class Events(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len({q[0] for q in CASES}), len(CASES))
        self.assertGreaterEqual(sum(q[1] for q in CASES), 178)
        self.assertGreaterEqual(sum(not q[1] for q in CASES), 142)

    def test_bad_input(self):
        for raw in (b"{", b"[]", b"null", b"{}", b"\xff", b"0"*2_000_001):
            self.assertEqual(invoke(raw)["hookSpecificOutput"]["permissionDecision"], "deny")
            self.assertEqual(invoke(raw, True)["decision"], "deny")

    def test_no_reflected_input(self):
        secret = "synthetic-test-only"
        body = {"tool_name": "Bash", "tool_input": {"command": "git push -f "+secret}}
        result = invoke(json.dumps(body).encode())
        self.assertNotIn(secret, json.dumps(result))
        self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_symlink_target(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            try:
                (path/"alias").symlink_to("yarn.lock")
            except OSError:
                # Some systems require privileges for symlinks. Lexical checks still apply.
                self.assertTrue(guard.target("yarn.lock", path))
                return
            self.assertTrue(guard.target("alias", path))


for idx, row in enumerate(CASES):
    name = re.sub(r"\W+", "_", row[0])
    setattr(Events, f"test_{idx:03d}_{name}", event_test(row))


class Navigation(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        for file in ("AGENTS.md", "SKILL.md"):
            shutil.copy(ROOT/file, self.root/file)
        for directory in ("docs", "references", "scripts", "assets", "agents", "tools", ".github"):
            shutil.copytree(ROOT/directory, self.root/directory, ignore=shutil.ignore_patterns("__pycache__"))

    def test_length_and_local_references(self):
        check.validate_map(self.root)
        file = self.root/"AGENTS.md"
        body = file.read_text(encoding="utf-8")
        for mutation in (body*2, "too short", body+" $S", body.replace("scripts/world.py", "scripts/lost.py")):
            file.write_text(mutation, encoding="utf-8")
            with self.assertRaises(ValueError):
                check.validate_map(self.root)

    def test_missing_interval_or_archive(self):
        check.verify_migration(self.root)
        file = self.root/"docs/migration.md"
        body = file.read_text(encoding="utf-8")
        for changed in (body.replace("15–20", "16–20"), body.replace("23–43", "21–43")):
            file.write_text(changed, encoding="utf-8")
            with self.assertRaises(ValueError):
                check.verify_migration(self.root)
        file.write_text(body, encoding="utf-8")
        (self.root/check.ARCHIVE).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            check.verify_migration(self.root)

    def test_unregistered_outputs(self):
        check.tracked_outputs(self.root)
        for name in ("generated/dist.js", "game3d/lock.json", "Packages/packages-lock.json", "yarn.lock"):
            path = self.root/name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.touch()
            with self.assertRaises(ValueError):
                check.tracked_outputs(self.root)
            path.unlink()
