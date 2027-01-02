#!/usr/bin/env python3
"""Plan connected gameplay and checkpoint local evidence. Python 3.10+, standard library."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

PHASES = ("foundation", "world", "gameplay", "content", "art", "performance", "polish")
ID = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]*")
SWEEP = "Traverse every planned area and link in the build. Check actions, recovery and state."
FINAL = "Replay the complete game, regressions and release checks on the same candidate."


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate key {key}")
        result[key] = value
    return result


def read(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    require(isinstance(data, dict) and type(data.get("schema")) is int and data["schema"] == 1,
            f"Expected schema 1 in {path}")
    return data


def nonempty(text):
    return isinstance(text, str) and bool(text.strip())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def reach(start, routes):
    found = {start}
    outgoing = {}
    for a, b in routes:
        outgoing.setdefault(a, []).append(b)
    todo = [start]
    while todo:
        for dest in outgoing.get(todo.pop(), []):
            if dest not in found:
                found.add(dest)
                todo.append(dest)
    return found


def compile_plan(plan):
    identity = [plan[k] for k in ("game", "engine", "target", "start")]
    areas, routes, cards = (plan[k] for k in ("areas", "routes", "cards"))
    require(all(map(nonempty, identity)) and isinstance(areas, dict) and plan["start"] in areas,
            "Define game, engine, target and a start in areas")
    require(isinstance(routes, list) and isinstance(cards, dict), "Expected routes list and cards object")
    tasks = {}
    for area, goal in areas.items():
        require(ID.fullmatch(area) and nonempty(goal), f"Invalid area {area}")
        tasks["area:" + area] = ("world", goal, [])
    for pair in routes:
        require(isinstance(pair, list) and len(pair) == 2 and all(x in areas for x in pair),
                f"Unknown or malformed route {pair}")
        a, b = pair
        key = f"go:{a}:{b}"
        require(key not in tasks and a != b, f"Duplicate or self route {pair}")
        tasks[key] = ("world", f"Travel {a} to {b} with player controls. Check arrival and state.", ["area:" + a])
    missing = areas.keys() - reach(plan["start"], routes)
    require(not missing, f"Declare a route from the start to {sorted(missing)}")
    geography = digest([areas, sorted(routes)])
    for key, card in cards.items():
        require(ID.fullmatch(key) and key not in ("WORLD", "FINAL") and isinstance(card, dict),
                f"Invalid card {key}")
        phase, check, needs = card["phase"], card["check"], card.get("needs", [])
        require(phase in PHASES and nonempty(check) and isinstance(needs, list)
                and all(map(nonempty, needs)), f"Invalid phase, check or needs for {key}")
        require(type(card.get("blind_play", False)) is bool and not any(
            field != "blind_play" and re.fullmatch(r"blind[-_ ]?plays?", field, re.I) for field in card
        ), f"Use the boolean blind_play flag for {key}")
        require(not any(field != "blind_kind" and re.fullmatch(r"blind[-_ ]?kinds?", field, re.I)
                        for field in card), f"Use blind_kind for {key}")
        if "blind_kind" in card:
            require(card.get("blind_play") and card["blind_kind"] in ("human", "ai"),
                    f"blind_kind requires blind_play and either human or ai for {key}")
        require(not any(k != "technology" and re.fullmatch(r"technolog(y|ies)", k, re.I)
                        for k in card), f"Use technology for {key}")
        if "technology" in card:
            ids = card["technology"]
            require(isinstance(ids, list) and 0 < len(ids) <= 85 and
                    all(nonempty(i) and "," not in i and len(i) <= 110 for i in ids)
                    and len(set(ids)) == len(ids), f"Invalid technology selection for {key}")
        require(not any(k != "contact_sha256" and re.fullmatch(r"contacts?[-_ ]?sha[-_ ]?256", k, re.I)
                        for k in card), f"Use contact_sha256 for {key}")
        if "contact_sha256" in card:
            stamp = card["contact_sha256"]
            require(isinstance(stamp, str) and re.fullmatch("[0-9a-f]{64}", stamp),
                    f"Invalid contact plan digest for {key}")
        require(not any(k != "finish_route" and re.fullmatch(r"finish[-_ ]?routes?", k, re.I)
                        for k in card), f"Use finish_route for {key}")
        if "finish_route" in card:
            from finish_route import validate
            validate(card["finish_route"])
        tasks[key] = (phase, check, needs)
    for phase in PHASES:
        require(any(p == phase for p, _, _ in tasks.values()), f"Add an acceptance card for {phase}")
    tasks["WORLD"] = ("world", SWEEP, [])
    tasks["FINAL"] = ("polish", FINAL, [])
    signatures = {}
    visiting = set()

    def signature(key):
        if key in signatures:
            return signatures[key]
        require(key not in visiting, f"Dependency cycle at {key}")
        visiting.add(key)
        phase, _, needs = tasks[key]
        for dep in needs:
            require(dep in tasks and dep != "FINAL" and not (dep == "WORLD" and phase == "world")
                    and PHASES.index(tasks[dep][0]) <= PHASES.index(phase), f"Invalid dependency {key} -> {dep}")
        scope = tasks[key]
        if key == "FINAL":
            scope = plan
        elif key == "WORLD" or phase in PHASES[2:]:
            scope = [geography, scope]
        if cards.get(key, {}).get("blind_play"):
            scope = [scope, "first-play/v1"]
            if "blind_kind" in cards[key]:
                scope.append(cards[key]["blind_kind"])
        if "technology" in cards.get(key, {}):
            scope = [scope, "game3d/technology/v1", sorted(cards[key]["technology"])]
        if "contact_sha256" in cards.get(key, {}):
            scope = [scope, "game3d/contact/v1", cards[key]["contact_sha256"]]
        if "finish_route" in cards.get(key, {}):
            scope = [scope, "game3d/finish-route/v1", cards[key]["finish_route"]]
        signatures[key] = digest([identity, scope, [signature(dep) for dep in needs]])
        visiting.remove(key)
        return signatures[key]

    for key in tasks:
        signature(key)
    return tasks, signatures


def evidence(root, name):
    try:
        path = (root / name).resolve()
    except RuntimeError as exc:
        raise ValueError("Unresolvable evidence path") from exc
    require(path.is_relative_to(root) and not Path(name).is_absolute() and path.is_file()
            and path.stat().st_size > 0 and path not in (root / "game3d" / "checkpoint.json",
                                                        root / "game3d" / "plan.json"),
            f"Need a nonempty project-relative evidence file for {name}")

    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest(), data


def check_attachments(root, proof):
    """Re-check any cited specialist evidence. Old proofs work without attachments."""
    def linked(ref):
        sha, payload = evidence(root, ref["path"])
        require(sha == ref["sha256"], "Changed attachment")
        return (root / ref["path"]).resolve(), json.loads(payload.decode("utf-8-sig"), object_pairs_hook=unique)

    review = None
    if "blind_play" in proof:
        from playtest import evaluate as first_play
        path, review = linked(proof["blind_play"])
        require(path.name == "receipt.json" and review["status"] == "SUPPORTED"
                and review["card"] in proof["checks"] and review["source"] == proof["source"]
                and review["build"] == proof["build"]
                and digest(review) == digest(first_play(path.parent, review["design_sha256"])),
                "First-play evidence changed or does not support this design")
    if "contact_trace" in proof:
        from contact_trace import replay as replay_contact
        ref = proof["contact_trace"]
        _, measured = linked(ref)
        _, plan = evidence(root, ref["plan"])
        _, samples = evidence(root, ref["trace"])
        require(measured["status"] == "PASS" and measured["card"] in proof["checks"]
                and digest(measured) == digest(replay_contact(plan, samples, proof["build"])),
                "Invalid or changed contact evidence")
    if "art_review" in proof:
        from art_review import evaluate
        path, art = linked(proof["art_review"])
        require(art["status"] == "CLEAR" and art["build"] == proof["build"]
                and art == evaluate(path.parent, art["response"]), "Art review missing or no longer clear")
    if "frame_run" in proof:
        import frames
        ref = proof["frame_run"]
        path, timing = linked(ref)
        base = linked(ref["baseline"])[0] if "baseline" in ref else None
        require(timing["build"] == proof["build"] and timing["diagnostic_passed"] is True
                and timing == frames.replay(path, base), "Timing evidence invalid or over limits")
    if "timing_control" in proof:
        import repeatability
        from types import SimpleNamespace
        ref = proof["timing_control"]
        _, noise = linked(ref)
        original, _ = linked(ref["reference"])
        control, _ = linked(ref["control"])
        if original.name == "verify.json":
            _, candidate = linked(proof["verified_suite"])
            expected = candidate["baseline"]
            require(control.name == "verify.json", "Expected browser control receipt")
            original, control = original.parent, control.parent
        else:
            expected = proof["frame_run"]["baseline"]["sha256"]
        args = SimpleNamespace(baseline=original, control=control, max_noise_pct=noise["max_noise_pct"])
        require(expected == noise["reference_sha256"] and noise["stable"] is True
                and noise == repeatability.evaluate(args), "Unstable control or incorrect reference")
    if "editor_runs" in proof:
        import unity_tests
        runs = proof["editor_runs"]
        require(isinstance(runs, list) and runs, "Missing Editor runs")
        modes = set()
        for ref in runs:
            path, row = linked(ref)
            mode = row["mode"]
            require(mode in ("EditMode", "PlayMode") and mode not in modes
                    and row["schema"] == "game3d/unity/v1" and row["status"] == "PASS" and row["exit"] == 0
                    and row["source"] == proof["source"] and row["required"], "Invalid Unity receipt")
            modes.add(mode)
            results = unity_tests.inspect_results(path.with_name("results.xml"), row["required"])
            require(results["xml_passed"] and all(row[k] == v for k, v in results.items()), "Unity results changed")
            if "log_sha256" in row:
                log = path.with_name("editor.log")
                require(not log.is_symlink() and unity_tests.digest(log) == row["log_sha256"], "Editor log changed")
    return review


def checked_evidence(root, name):
    sha, data = evidence(root, name)
    proof = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
    if "verified_suite" in proof:
        # A reviewed card may cite a complete verify.py run. Keep the raw run immutable.
        link = proof["verified_suite"]
        rel = Path(link["path"])
        report_sha, payload = evidence(root, link["path"])
        require(rel.name == "verify.json" and report_sha == link["sha256"], "Changed replay receipt")
        replay = json.loads(payload.decode("utf-8-sig"), object_pairs_hook=unique)
        require(replay["schema"] == "game3d/verify/v1" and replay["status"] == "PASS"
                and replay["build"] == proof["build"] and replay["cases"] and replay["files"]
                and not replay["errors"], "Expected passing replay of the same HTML build")
        for path, expected in replay["files"].items():
            require(not Path(path).is_absolute() and ".." not in Path(path).parts,
                    "Invalid replay evidence path")
            actual, _ = evidence(root, str(rel.parent / path))
            require(actual == expected, f"Replay file changed: {path}")
    try:
        review = check_attachments(root, proof)
    except (ImportError, SyntaxError, IndexError, OverflowError, RecursionError) as exc:
        raise ValueError("Cannot validate evidence attachment") from exc
    return sha, proof, review


def technology(root, key, ids, phase):
    """Only marked cards need the bundled inspector. Ignore project startup hooks."""
    script = Path(__file__).resolve().with_name("technology.cjs")
    search = os.pathsep.join(p for p in os.get_exec_path() if Path(p).is_absolute()
                             and not Path(p).resolve().is_relative_to(root))
    node = shutil.which("node", path=search)
    env = {k: v for k, v in os.environ.items() if k.upper() in
           {"SYSTEMROOT", "WINDIR", "TEMP", "TMP", "LANG", "LC_ALL"}}
    try:
        require(node and not Path(node).resolve().is_relative_to(root), "Trusted Node unavailable")
        cmd = [node, str(script), phase, "--root", str(root), "--card", key,
               "--select", ",".join(ids)]
        proc = subprocess.run(cmd, cwd=script.parent, env=env, capture_output=True,
                              stdin=subprocess.DEVNULL, timeout=25, check=False)
        result = json.loads(proc.stdout.decode("utf-8"), object_pairs_hook=unique)
        require(result["schema"] == "game3d/technology/v1" and result["phase"] == phase
                and sorted(ids) == result["profile"]["selected"], "Inspector input unavailable")
        decision = result["decision"]
        if phase == "adopt":
            require(proc.returncode == 0 and decision["admission"] == decision["status"] == "eligible"
                    and decision["autoApply"] is False and isinstance(result["receipt"], dict),
                    "Technology not eligible")
        return result
    except (ValueError, OSError, subprocess.SubprocessError, KeyError, TypeError) as exc:
        if phase == "recommend":
            return dict(decision=dict(status="blocked", admission="blocked", autoApply=False,
                                      blockers=["INSPECTOR_OR_INPUT_UNAVAILABLE"]))
        raise ValueError(f"Cannot validate technology for {key}. Recheck the project and evidence.") from exc


def check_card(plan, key, proof, review, source, build, root=None):
    require(proof["source"] == source and proof["build"] == build and build.strip().lower() != "unbuilt",
            "Evidence must match a playable source and build")
    require(proof.get("passed") is True and nonempty(proof.get("run")),
            "Evidence needs a passing result and reproducible run details")
    row = proof["checks"][key]
    require(row.get("passed") is True and nonempty(row.get("observed")),
            f"Need a passing observation for {key}")
    card = plan["cards"].get(key, {})
    if "technology" in card:
        require(root is not None, "Technology check needs project root")
        actual = technology(root, key, card["technology"], "adopt")["receipt"]
        require(actual["source"] == source and actual["build"] == build
                and row.get("technology") == actual["sha256"], f"Stale technology proof for {key}")
    if "finish_route" in card:
        try:
            from finish_route import check
            check(root, card["finish_route"], proof, evidence)
        except (ImportError, IndexError, OverflowError, RecursionError, SyntaxError) as exc:
            raise ValueError("Cannot validate finish evidence") from exc
    if "contact_sha256" in card:
        require(root is not None and "contact_trace" in proof, f"Missing contact trace for {key}")
        ref = proof["contact_trace"]
        sha, raw = evidence(root, ref["path"])
        measured = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
        require(sha == ref["sha256"] and measured["card"] == key and
                measured["plan_sha256"] == card["contact_sha256"], f"Wrong contact plan for {key}")
    if card.get("blind_play"):
        require(review and review["card"] == key and review["prediction"] == card["check"],
                f"Need independent first play matching the frozen prediction for {key}")
        if "blind_kind" in card:
            require(review["kind"] == card["blind_kind"], f"Wrong participant kind for {key}")


def verify_proof(root, args, plan, state):
    sha, proof, review = checked_evidence(root, args.proof)
    for key in args.passed:
        check_card(plan, key, proof, review, args.source, args.build, root)
        if plan["cards"].get(key, {}).get("blind_play"):
            # Retain pseudonyms across reopens. Rechecking on resume does not consume a trial.
            history = state.setdefault("first_plays", {})
            require(review["tester"] not in history and review["trial"] not in history.values(),
                    "A required new first play needs a fresh participant and trial")
            history[review["tester"]] = review["trial"]
    return sha


def report(root, plan, tasks, signatures, state):
    passed, stale, cache = set(), {}, {}
    blocks = state["blocked"]
    require(not (blocks.keys() & state["passed"].keys()), "Blocked and passed IDs overlap")
    for key, receipt in state["passed"].items():
        if key not in tasks or receipt["spec"] != signatures[key]:
            stale[key] = "scope changed"
            continue
        proof = receipt["proof"]
        if proof not in cache:
            try:
                cache[proof] = checked_evidence(root, proof)
            except (ValueError, OSError, KeyError, TypeError, AttributeError):
                cache[proof] = None
        blind = plan["cards"].get(key, {}).get("blind_play")
        try:
            sha, record, review = cache[proof]
            require(sha == receipt["sha256"], "Changed proof")
            check_card(plan, key, record, review, receipt["source"], receipt["build"], root)
            if blind:
                require(state["first_plays"][review["tester"]] == review["trial"], "Unrecorded trial")
        except (ValueError, KeyError, TypeError, AttributeError):
            stale[key] = "evidence missing or changed"
            continue
        if ((key in ("WORLD", "FINAL") or blind or plan["cards"].get(key, {}).get("technology")
                or "finish_route" in plan["cards"].get(key, {})
                or "contact_sha256" in plan["cards"].get(key, {}))
                and (receipt["source"], receipt["build"]) != (state["source"], state["build"])):
            stale[key] = "replay on current candidate"
        else:
            passed.add(key)
    while True:
        valid_links = [(a, b) for a, b in plan["routes"] if f"go:{a}:{b}" in passed]
        visited = reach(plan["start"], valid_links)
        invalid = {k for k in passed if not set(tasks[k][2]) <= passed}
        invalid.update(k for k in passed if k.startswith(("area:", "go:")) and k.split(":")[1] not in visited)
        # The sweep and release have implicit dependencies. Propagate losses to their consumers too.
        if "WORLD" in passed and any(k not in passed for k, task in tasks.items()
                                     if task[0] in ("foundation", "world") and k != "WORLD"):
            invalid.add("WORLD")
        if "FINAL" in passed and len(passed) != len(tasks):
            invalid.add("FINAL")
        if not invalid:
            break
        passed -= invalid
        stale.update(dict.fromkeys(invalid, "dependency incomplete"))
    links, reached = valid_links, visited
    playable = {area for area in reached if "area:" + area in passed}
    phase, choices = "complete", []
    for p in PHASES:
        pending = [k for k, task in tasks.items() if task[0] == p and k not in passed]
        if pending:
            phase = p
            for key in pending:
                if key in ("WORLD", "FINAL") and len(pending) > 1:
                    continue
                if key.startswith("area:") and key.split(":")[1] not in reached:
                    continue
                if key.startswith("go:") and key.split(":")[1] not in playable:
                    continue
                if key not in blocks and set(tasks[key][2]) <= passed:
                    choices.append(key)
            break
    pick = choices[0] if choices else None
    carried = sum((state["passed"][k]["source"], state["passed"][k]["build"]) !=
                  (state["source"], state["build"]) for k in passed)
    return dict(game=plan["game"], source=state["source"], build=state["build"], note=state["note"],
                phase=phase, next=pick, check=tasks[pick][1] if pick else None,
                playable=[len(playable), len(plan["areas"])], routes=[len(links), len(plan["routes"])],
                remaining=sorted(plan["areas"].keys() - playable), passed=len(passed), total=len(tasks),
                carried_checks=carried, world_replayed="WORLD" in passed, blocked=blocks, stale=stale)


def write(path, state):
    payload = json.dumps(state, ensure_ascii=False, indent=2) + "\n"
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as out:
        temp = Path(out.name)
        out.write(payload)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def run(args):
    root = args.root.resolve()
    directory = root / "game3d"
    require(not directory.is_symlink(), "Use a real game3d directory")
    if args.command != "save":
        return run_snapshot(args, root)
    # Atomic replacement alone would lose one of two concurrent read-modify-write operations.
    lock = directory / ".checkpoint.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("Checkpoint locked. Check for another writer and re-read before retrying.") from None
    try:
        return run_snapshot(args, root)
    finally:
        lock.rmdir()


def snapshot(path):
    require(not path.is_symlink(), "Use a real checkpoint")
    plan = read(path.with_name("plan.json"))
    state = read(path) if path.exists() else dict(schema=1, game=plan["game"], source=None,
                                                 build=None, passed={}, blocked={}, note="")
    return plan, state, digest([plan, state])


def run_snapshot(args, root):
    path = root / "game3d" / "checkpoint.json"
    plan, state, revision = snapshot(path)
    tasks, signatures = compile_plan(plan)
    require(state["game"] == plan["game"], "Different game. Reconcile the project first.")
    if args.command == "save":
        expected = getattr(args, "expect_revision", None)
        require(expected is None or expected == revision,
                "Stale revision. Run next and reconcile the plan and checkpoint before saving.")
        require(all(map(nonempty, (args.source, args.build, args.note))), "Supply --source, --build and --note")
        require(bool(args.passed) == bool(args.proof), "Pair --passed with --proof")
        require(not args.passed or args.build.strip().lower() != "unbuilt", "Cannot pass an unbuilt candidate")
        touched = args.passed + args.reopen + [k for k, _ in args.block]
        require(len(touched) == len(set(touched)), "Conflicting updates")
        require(set(touched) <= tasks.keys(), f"Unknown IDs {sorted(set(touched) - tasks.keys())}")
        previous = report(root, plan, tasks, signatures, state)
        state.update(source=args.source, build=args.build, note=args.note)
        for key in touched:
            state["blocked"].pop(key, None)
            state["passed"].pop(key, None)
        changed = {k for k, _ in args.block} | set(args.reopen)
        changed.update(k for k in args.passed if k in previous["stale"] and
                       previous["stale"][k] != "replay on current candidate")
        if changed:
            changed.add("FINAL")
            if any(tasks[key][0] in ("foundation", "world") for key in changed):
                changed.add("WORLD")
            while True:
                deps = {k for k, task in tasks.items() if changed.intersection(task[2])}
                if deps <= changed:
                    break
                changed |= deps
            for key in changed:
                state["passed"].pop(key, None)
        for key, reason in args.block:
            require(nonempty(reason), "Supply a blocker and recovery step")
            state["blocked"][key] = reason
        if args.passed:
            sha = verify_proof(root, args, plan, state)
            for key in args.passed:
                state["passed"][key] = dict(spec=signatures[key], source=args.source, build=args.build,
                                            proof=args.proof, sha256=sha)
    result = report(root, plan, tasks, signatures, state)
    if args.command == "save":
        unmet = set(args.passed).intersection(result["stale"])
        require(not unmet, f"Check reachability and dependencies before accepting {sorted(unmet)}")
        if result["phase"] != "complete":
            limit = PHASES.index(result["phase"])
            premature = [k for k in args.passed if PHASES.index(tasks[k][0]) > limit
                         or k == "FINAL" or (k == "WORLD" and limit <= 1)]
            require(not premature, f"Finish {result['phase']} checks before accepting {premature}")
        require(snapshot(path)[2] == revision, "Plan or checkpoint changed during save. Reconcile before retrying.")
        write(path, state)
    elif args.source and args.source != state["source"]:
        raise ValueError("Source differs from checkpoint. Reconcile edits and replay before resuming.")
    key = result["next"]
    ids = plan["cards"].get(key, {}).get("technology")
    if ids and args.command == "next":
        result["technology"] = technology(root, key, ids, "recommend")
    result["revision"] = digest([plan, state])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("next").add_argument("--source")
    save = sub.add_parser("save")
    for name in ("source", "build", "note"):
        save.add_argument("--" + name, required=True)
    save.add_argument("--expect-revision", help="Require the plan and checkpoint revision returned by next")
    save.add_argument("--passed", nargs="+", default=[])
    save.add_argument("--proof")
    save.add_argument("--block", nargs=2, metavar=("ID", "REASON"), action="append", default=[])
    save.add_argument("--reopen", nargs="+", default=[])
    try:
        print(json.dumps(run(parser.parse_args()), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, OSError) as exc:
        sys.exit(f"Check the game plan and checkpoint: {exc}")


if __name__ == "__main__":
    main()
