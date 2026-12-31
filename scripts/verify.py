"""Replay a trusted offline game against a fixed JSON suite. See references/automation.md."""
import argparse
import json
import math
import os
from pathlib import Path
import platform
import re
import statistics
import subprocess
import sys

import check_game as play


SCRIPT = Path(__file__).resolve()
RUNNER = SCRIPT.with_name("check_game.py")
INPUTS = {"click", "tap", "click_at", "tap_at", "key", "down", "up"}
DEFAULTS = dict(width=1440, height=900, dpr=1, graphics="default", touch=False,
                reduced_motion=False, timeout=20000, rounds=1, warmup=1, seconds=6)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path):
    require(not path.is_symlink() and path.is_file(), f"Missing or linked {path.name}")
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=play.unique,
                      parse_constant=lambda x: invalid(x))


def invalid(x):
    raise ValueError(f"Invalid number {x}")


def keys(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= obj.keys() <= set(required) | set(optional),
            f"Expected {required}, optional {optional}. Got {list(obj) if isinstance(obj, dict) else type(obj)}")


def number(x, lo, hi):
    return type(x) in (int, float) and math.isfinite(x) and lo <= x <= hi


def transition(steps, pair):
    require(isinstance(pair, list) and len(pair) == 2 and all(type(i) is int for i in pair),
            "Transition needs two one-based step numbers")
    i, j = pair
    require(1 <= i < j <= len(steps) and any(INPUTS.intersection(s) for s in steps[i:j-1]),
            f"Need player input between steps {i} and {j}")
    op, start = next(iter(steps[i-1].items()))
    end = steps[j-1].get(op)
    require(op in ("exact", "attribute") and end and start[:-1] == end[:-1] and start[-1] != end[-1]
            and max(len(start[-1]), len(end[-1])) <= 460,
            f"Use two distinct exact values for the same visible field at {i} and {j}")


def validate(suite):
    keys(suite, ("schema", "device", "cases"))
    require(suite["schema"] == "game3d/suite/v1" and isinstance(suite["device"], str)
            and suite["device"].strip(), "Specify suite schema and device profile")
    cases = suite["cases"]
    require(isinstance(cases, list) and 1 <= len(cases) <= 100, "Need 1..100 cases")
    seen = set()
    relative = False
    for c in cases:
        keys(c, ("id", "options", "steps", "transitions"), ("views", "budget"))
        name = c["id"]
        require(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]{0,47}", name) and name.lower() not in seen,
                "Use unique short case IDs")
        seen.add(name.lower())
        keys(c["options"], (), tuple(DEFAULTS))
        opts = DEFAULTS | c["options"]
        for k, lo, hi in (("width", 100, 4096), ("height", 100, 4096), ("timeout", 1000, 120000),
                          ("rounds", 1, 10), ("seconds", 1, 300), ("warmup", 0, 180)):
            require(type(opts[k]) is int and lo <= opts[k] <= hi, "Invalid " + k)
        require(number(opts["dpr"], .5, 3) and opts["graphics"] in ("software", "canvas", "default")
                and type(opts["touch"]) is type(opts["reduced_motion"]) is bool, "Invalid browser options")
        steps = play.validate_plan(c["steps"], opts["width"], opts["height"], opts["touch"])
        require(isinstance(c["transitions"], list) and c["transitions"], "Require an observable transition")
        for pair in c["transitions"]:
            transition(steps, pair)
        shots = {s["shot"] for s in steps if "shot" in s}
        samples = {s["sample"] for s in steps if "sample" in s}
        require(not (shots and samples), "Use a separate case for timing, without screenshots")
        views = c.get("views", {})
        require(isinstance(views, dict), "Views must be an object")
        require({v.get("shot", k) for k, v in views.items() if isinstance(v, dict)} == shots,
                "Declare at least one named region per shot")
        for v in views.values():
            keys(v, ("rect", "min_sd"), ("max_changed", "shot"))
            x, y, w, h = v["rect"]
            require(all(type(n) is int for n in (x, y, w, h)) and min(x, y) >= 0 and min(w, h) >= 8
                    and x+w <= opts["width"] and y+h <= opts["height"]
                    and number(v["min_sd"], .01, 128), "Check CSS pixel rect and minimum contrast")
            if "max_changed" in v:
                require(number(v["max_changed"], 0, .999999), "max_changed must be a fraction below 1")
                relative = True
        budget = c.get("budget")
        require(bool(samples) == ("budget" in c), "Pair sample steps with a timing budget")
        if samples:
            keys(budget, ("p95_ms",), ("p99_ms", "over_100ms", "max_regression_pct"))
            require(all(number(v, 0, 1e6) for v in budget.values()) and budget["p95_ms"] > 0,
                    "Invalid budget")
            relative |= "max_regression_pct" in budget
    return relative


def inventory(root):
    files = {}
    for f in root.rglob("*"):
        require(not f.is_symlink(), "Linked evidence")
        if f.is_file() and f not in (root / "verify.json", root / "verify.sha256"):
            files[f.relative_to(root).as_posix()] = play.fingerprint(f)
    return files


def prior(root, context, status):
    require(root.is_dir() and not root.is_symlink(), "Expected a real evidence directory")
    receipt = root / "verify.json"
    stamp = play.fingerprint(receipt)
    require((root / "verify.sha256").read_text().strip() == stamp, "Changed receipt")
    data = read(receipt)
    require(data["context"] == context, "Suite, runner or environment changed. Re-establish the comparison.")
    require(data["status"] == status and inventory(root) == data["files"], f"Need intact {status} evidence")
    return stamp, data


def region(path, spec, dpr):
    from PIL import Image
    x, y, w, h = spec["rect"]
    box = tuple(round(p*dpr) for p in (x, y, x+w, y+h))
    with Image.open(path) as image:
        require(box[2] <= image.width and box[3] <= image.height, "Cropped view exceeds rendering")
        return image.crop(box).convert("RGB")


def view(path, other, spec, dpr):
    from PIL import ImageChops, ImageStat
    image = region(path, spec, dpr)
    result = {"sd": ImageStat.Stat(image.convert("L")).stddev[0]}
    if other is not None:
        channels = ImageChops.difference(image, region(other, spec, dpr)).split()
        hist = ImageChops.lighter(ImageChops.lighter(*channels[:2]), channels[2]).histogram()
        result["changed"] = sum(hist[25:]) / sum(hist)
    return result


def run_case(case, args, context, target, baseline):
    steps, name = case["steps"], case["id"]
    plan = args.out / (target.name + ".json")
    play.write(plan, steps)
    options = DEFAULTS | case["options"]
    cmd = [sys.executable, str(RUNNER), str(args.html.resolve()), "--plan", str(plan), "--out", str(target)]
    if args.chromium:
        cmd += ["--chromium", args.chromium]
    for k, v in options.items():
        flag = "--" + k.replace("_", "-")
        if type(v) is bool:
            if v:
                cmd.append(flag)
        else:
            cmd.extend((flag, str(v)))
    proc = subprocess.run(cmd, timeout=args.limit, capture_output=True, text=True, errors="replace")
    require(proc.returncode in (0, 1) and (target / "play.json").is_file(),
            "Runner unavailable or interrupted. " + proc.stderr[-360:])
    report = read(target / "play.json")
    runs = report["runs"]
    require(report["runner_sha256"] == context["runner"] and report["game_sha256"] == args.build
            and report["plan"] == steps and report["options"] == options
            and len(runs) == options["rounds"], "Build, harness or workload changed")
    old = read(baseline / "play.json") if baseline else None
    errors, rounds = [], []
    for i, r in enumerate(runs, 1):
        folder = target / f"run-{i:02}"
        require(read(folder / "checks.json") == r and r["iteration"] == i, "Inconsistent run record")
        row = dict(round=i, assertions=r["assertions"], transitions=[], views={}, samples={})
        rounds.append(row)
        actions = r["actions"]
        if r.get("chromium") is None:
            raise ValueError("Browser did not launch. " + str(r["issues"])[:340])
        if old:
            require(r["chromium"] == old["runs"][i-1]["chromium"], "Different browser version")
        if not r["passed"] or r["issues"]:
            row["failed_step"] = next((a for a in actions if not a["passed"]), None)
            row["issues"] = r["issues"]
            errors.append(f"{name} round {i}, step {len(actions)}. {str(r['issues'])[:300]}")
            continue
        require(len(actions) == len(steps) and all(a["passed"] and a["index"] == n
                and a["op"] in steps[n-1] for n, a in enumerate(actions, 1)), "Incomplete input replay")
        for s, t in case["transitions"]:
            observed = [actions[n-1]["observed"] for n in (s, t)]
            require(observed == [next(iter(steps[n-1].values()))[-1] for n in (s, t)], "Missing transition")
            row["transitions"].append(dict(steps=[s, t], observed=observed))
        for key, spec in case.get("views", {}).items():
            shot = spec.get("shot", key)
            path = folder / f"shot-{shot}.jpg"
            require(play.fingerprint(path) == r["shots"][shot]["sha256"], "Capture mismatch")
            ref = None
            if "max_changed" in spec:
                ref = (baseline or target) / "run-01" / path.name
            v = row["views"][key] = view(path, ref, spec, options["dpr"])
            if v["sd"] < spec["min_sd"]:
                errors.append(f"{name} round {i} {key} contrast {v['sd']:.3f} below {spec['min_sd']}")
            if ref and v["changed"] > spec["max_changed"]:
                errors.append(f"{name} round {i} {key} changed {v['changed']:.2%} > {spec['max_changed']:.2%}")
        for key in [s["sample"] for s in steps if "sample" in s]:
            raw = folder / f"intervals-{key}.json"
            require(play.fingerprint(raw) == r["measurements"][key]["sha256"], "Interval digest mismatch")
            seq = read(raw)
            require(seq and all(number(n, 0, 1e7) for n in seq) and sum(seq) >= options["seconds"]*1000-1,
                    "Missing timing window")
            stats = row["samples"][key] = play.stats(seq)
            budget = case["budget"]
            for metric in ("p95_ms", "p99_ms", "over_100ms"):
                if metric in budget and stats[metric] > budget[metric]:
                    errors.append(f"{name} round {i} {key} {metric} {stats[metric]} > {budget[metric]}")
    require(report["passed"] == (proc.returncode == 0) == all(r["passed"] for r in runs),
            "Exit code disagrees with replay")
    medians = {}
    if report["passed"]:
        for key in rounds[0]["samples"]:
            med = statistics.median(r["samples"][key]["p95_ms"] for r in rounds)
            summary = medians[key] = {"p95_ms": med}
            if old:
                base = old["median_by_sample"][key]["p95_ms"]
                require(base > 0, "Invalid baseline P95")
                delta = summary["delta_pct"] = 100 * (med-base) / base
                if delta > case["budget"].get("max_regression_pct", math.inf):
                    errors.append(f"{name} {key} median P95 slower by {delta:.2f}%")
    return dict(id=name, rounds=rounds, median=medians, errors=errors)


def verify(a):
    suite_hash = play.fingerprint(a.suite)
    suite = read(a.suite)
    relative = validate(suite)
    require(not relative or a.against or a.record, "Supply --against or explicitly --record a baseline")
    require(not (a.record and a.after), "A repair must rerun the checks, not record a new baseline")
    require(1 <= a.limit <= 7200, "Specify a case timeout in seconds (1..7200)")
    context = dict(suite=suite_hash, runner=play.fingerprint(RUNNER),
                   verifier=play.fingerprint(SCRIPT), system=platform.system(), arch=platform.machine(),
                   device=suite["device"])
    if not a.chromium:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            a.chromium = pw.chromium.executable_path
    if a.chromium:
        require(Path(a.chromium).is_absolute(), "Use an absolute Chromium path")
        context["executable"] = play.fingerprint(Path(a.chromium))
    if any(c.get("views") for c in suite["cases"]):
        import PIL
        context["pillow"] = PIL.__version__
    a.build = play.fingerprint(a.html)
    output = dict(schema="game3d/verify/v1", context=context, build=a.build, cases=[],
                  baseline=None, previous=None, status="BLOCKED", errors=[])
    if a.against:
        output["baseline"], _ = prior(a.against, context, "BASELINE")
    if a.after:
        output["previous"], earlier = prior(a.after, context, "FAIL")
        require(earlier["baseline"] == output["baseline"] and earlier["build"] != a.build,
                "Need a changed build and the original comparison target")
    require(not any(p and a.out.resolve().is_relative_to(p.resolve()) for p in [a.against, a.after]),
            "Keep new output outside archived evidence")
    a.out.mkdir(exist_ok=False, parents=True)
    play.write(a.out / "suite.json", suite)
    blocked = False
    for case in suite["cases"]:
        sub = "case-" + case["id"]
        try:
            result = run_case(case, a, context, a.out / sub, a.against / sub if a.against else None)
            output["cases"].append(result)
            output["errors"].extend(result["errors"])
        except (OSError, ValueError, KeyError, IndexError, TypeError, ImportError, subprocess.TimeoutExpired) as exc:
            blocked = True
            output["errors"].append(case["id"] + " blocked. " + str(exc)[:420])
    if (a.build != play.fingerprint(a.html) or context["suite"] != play.fingerprint(a.suite)
            or context["runner"] != play.fingerprint(RUNNER) or context["verifier"] != play.fingerprint(SCRIPT)
            or (a.chromium and context["executable"] != play.fingerprint(Path(a.chromium)))):
        blocked = True
        output["errors"].append("Build, suite or tool changed during verification")
    if not blocked:
        output["status"] = "FAIL" if output["errors"] else ("BASELINE" if a.record else "PASS")
    output["files"] = inventory(a.out)
    receipt = a.out / "verify.json"
    play.write(receipt, output)
    with (a.out / "verify.sha256").open("x") as f:
        f.write(play.fingerprint(receipt) + "\n")
    print(output["status"], receipt)
    for msg in output["errors"][:10]:
        print(msg)
    return 2 if blocked else int(bool(output["errors"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("html", type=Path)
    p.add_argument("--suite", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--chromium", default=os.environ.get("CHROMIUM"))
    p.add_argument("--limit", type=int, default=300, help="Wall-clock seconds per case, all rounds")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--against", type=Path, help="Intact reference run")
    mode.add_argument("--record", action="store_true", help="Create a reference, never an acceptance")
    p.add_argument("--after", type=Path, help="Link this repair to an intact failing run")
    try:
        sys.exit(verify(p.parse_args()))
    except (ValueError, OSError, TypeError, KeyError, IndexError, OverflowError, RecursionError, ImportError) as exc:
        print("BLOCKED", exc, file=sys.stderr)
        sys.exit(2)
