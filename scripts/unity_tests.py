"""Run the pinned, installed Unity Editor on an isolated trusted Unity Test Framework project."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from xml.etree import ElementTree as ET


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for data in iter(lambda: f.read(1 << 20), b""):
            h.update(data)
    return h.hexdigest()


def inspect_results(path, expected):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size < 64 * 1024**2,
            "Missing, linked or oversized results.xml")
    xml = ET.fromstring(path.read_bytes())
    require(xml.tag == "test-run", "Expected a Unity NUnit 3 test-run")
    cases = list(xml.iter("test-case"))
    require(cases and int(xml.get("total", "-1")) == len(cases), "Missing tests or total count mismatch")
    names = [node.get("fullname") for node in cases]
    require(all(names) and len(names) == len(set(names)), "Missing or ambiguous test names")
    issues = [{"name": name, "result": node.get("result"),
               "reason": (node.findtext("failure/message") or node.findtext("reason/message") or "")[:360]}
              for name, node in zip(names, cases) if node.get("result") != "Passed"]
    counts_ok = (int(xml.get("passed", "-1")) == len(cases)
                 and all(int(xml.get(k, "0")) == 0 for k in ("failed", "skipped", "inconclusive")))
    suites_ok = all(node.get("result") == "Passed" for node in xml.iter("test-suite"))
    missing = sorted(set(expected) - set(names))
    passed = not missing and not issues and counts_ok and suites_ok and xml.get("result") == "Passed"
    return dict(tests=names, missing=missing, issues=issues, xml_passed=passed, xml_sha256=digest(path))


def run(a):
    require(a.editor.is_absolute() and a.editor.is_file() and a.editor.name.lower() in ("unity", "unity.exe"),
            "Supply the absolute path to a trusted installed Unity Editor")
    project = a.project.resolve(strict=True)
    require((project / "Assets").is_dir() and not a.out.resolve().is_relative_to(project),
            "Use an isolated project and an external results directory")
    require(1 <= a.timeout <= 7200 and a.source.strip() and all(n.strip() for n in a.expect),
            "Supply a source identifier, required full test names and a timeout in seconds")
    version = (project / "ProjectSettings/ProjectVersion.txt").read_text(encoding="utf-8-sig")
    pinned = re.findall(r"^m_EditorVersion:[ \t]*(\S+)", version, re.M)
    require(len(pinned) == 1, "Project must pin its Editor")
    package = "com.unity.test-framework"
    deps = json.loads((project / "Packages/manifest.json").read_text(encoding="utf-8-sig"))["dependencies"]
    lock = project / "Packages/packages-lock.json"
    if package not in deps and lock.is_file():
        deps = json.loads(lock.read_text(encoding="utf-8-sig"))["dependencies"]
    require(package in deps, "Unity Test Framework missing. Use existing player probes if available.")
    ver = subprocess.run([str(a.editor), "-version"], timeout=30, capture_output=True, text=True, errors="replace")
    require(ver.returncode == 0 and pinned[0] in (ver.stdout + "\n" + ver.stderr).split(),
            f"Editor version unverified. Expected {pinned[0]}")
    out = a.out.resolve()
    require(not a.out.is_symlink(), "Use a fresh real directory")
    out.mkdir(parents=True, exist_ok=False)
    xml, log = out / "results.xml", out / "editor.log"
    cmd = [str(a.editor), "-batchmode", "-runTests", "-forgetProjectPath", "-projectPath", str(project),
           "-testPlatform", a.mode, "-testResults", str(xml), "-logFile", str(log)]
    evidence = dict(schema="game3d/unity/v1", source=a.source, editor=pinned[0], mode=a.mode,
                    required=a.expect, runner_sha256=digest(Path(__file__)), status="BLOCKED",
                    scope="Editor tests only. Source ID supplied by caller. Player and device unverified.")
    try:
        proc = subprocess.run(cmd, cwd=project, timeout=a.timeout, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        evidence["exit"] = proc.returncode
        evidence.update(inspect_results(xml, a.expect))
        evidence["status"] = "PASS" if proc.returncode == 0 and evidence["xml_passed"] else "FAIL"
    except (OSError, ValueError, ET.ParseError, subprocess.TimeoutExpired) as exc:
        evidence["error"] = str(exc)[:400]
    if log.is_file() and not log.is_symlink():
        evidence["log_sha256"] = digest(log)
    with (out / "unity.json").open("x", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2, ensure_ascii=False)
    print(evidence["status"], out / "unity.json")
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[evidence["status"]]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", type=Path, required=True)
    p.add_argument("--editor", type=Path, required=True)
    p.add_argument("--mode", choices=["EditMode", "PlayMode"], required=True)
    p.add_argument("--source", required=True, help="Verified game source ID including local changes")
    p.add_argument("--expect", action="append", required=True, help="Required exact NUnit full name, repeatable")
    p.add_argument("--timeout", default=900, type=int)
    p.add_argument("--out", type=Path, required=True)
    try:
        sys.exit(run(p.parse_args()))
    except (ValueError, TypeError, OSError, KeyError, subprocess.TimeoutExpired) as exc:
        p.error(str(exc))
