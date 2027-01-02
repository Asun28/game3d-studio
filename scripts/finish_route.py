"""Check one reviewed, continuous offline route using existing verify.py evidence."""
import json
import re
from pathlib import Path

import check_game as play
import verify
from verify import require


def validate(spec):
    verify.keys(spec, ("case", "html", "suite", "sha256", "via", "effect", "controls"))
    for key in ("html", "suite", "case", "sha256"):
        require(isinstance(spec[key], str) and spec[key].strip(), "Missing finish route " + key)
    require(re.fullmatch("[a-f0-9]{64}", spec["sha256"]), "Invalid finish suite SHA-256")
    via, effect = spec["via"], spec["effect"]
    require(isinstance(via, list) and len(via) >= 3 and isinstance(effect, list) and len(effect) == 3
            and all(type(n) is int and 1 <= n <= 300 for n in via + effect)
            and via == sorted(set(via)) and effect[0] < via[1] and via[-2] < effect[1] < effect[2] and effect[2] > via[-1],
            "Need ordered start, waypoint, arrival and separate effect observations")
    controls = spec["controls"]
    require(isinstance(controls, list) and controls and all(isinstance(c, dict) and len(c) == 1
            and set(c) <= verify.INPUTS for c in controls), "Specify allowed player controls")


def route_case(spec, suite):
    validate(spec)
    verify.validate(suite)
    cases = [c for c in suite["cases"] if c["id"] == spec["case"]]
    require(len(cases) == 1, "Missing finish case")
    case = cases[0]
    steps, via, effect = case["steps"], spec["via"], spec["effect"]
    require(effect[-1] < len(steps) and "shot" in steps[-1], "Need a finish capture after the effect")
    inputs = [i for i, step in enumerate(steps, 1) if verify.INPUTS.intersection(step)]
    require(inputs and inputs[0] > max(via[0], effect[0]) and inputs[-1] < effect[-1]
            and all(steps[i-1] in spec["controls"] for i in inputs)
            and all("reload" not in step for step in steps), "Use one continuous route with reviewed controls")
    require(steps[effect[0]-1] == steps[effect[1]-1] and effect[1] != via[-1],
            "Recheck the pending effect immediately before the decisive action")
    if effect[1] < via[-1]:
        require(inputs[-1] < via[-1], "Automatic effect must follow arrival without more input")
    for a, b in [*zip(via, via[1:]), (effect[0], effect[-1]), (effect[1], effect[-1])]:
        verify.transition(steps, [a, b])
        require([a, b] in case["transitions"], "Declare every finish transition")
    fields = [next(iter(steps[n-1].values())) for n in via]
    outcome = next(iter(steps[effect[-1]-1].values()))
    require(len({f[-1] for f in fields}) >= 3 and fields[-1][-1] != fields[0][-1]
            and fields[0][:-1] != outcome[:-1], "Separate route progress from its final effect")
    return case


def check(root, spec, proof, evidence):
    """Called after world.checked_evidence verifies the receipt and its inventory."""
    require(root and "verified_suite" in proof, "Missing finish replay")
    link = proof["verified_suite"]
    path = Path(link["path"])
    sha, raw = evidence(root, str(path))
    data = json.loads(raw, object_pairs_hook=play.unique)
    context = data["context"]
    require(sha == link["sha256"] and data["status"] == "PASS" and not data["errors"]
            and evidence(root, spec["html"])[0] == data["build"] == proof["build"], "Wrong finish build")
    suite_sha, suite_bytes = evidence(root, spec["suite"])
    require(suite_sha == spec["sha256"] == context["suite"]
            and context["runner"] == play.fingerprint(verify.RUNNER)
            and context["verifier"] == play.fingerprint(verify.SCRIPT), "Finish suite or runner changed")
    suite = json.loads(suite_bytes, object_pairs_hook=play.unique)
    case = route_case(spec, suite)

    def file(name):
        stamp, payload = evidence(root, str(path.parent / name))
        require(data["files"].get(name) == stamp, "Missing finish artefact " + name)
        return payload

    def read(name):
        return json.loads(file(name), object_pairs_hook=play.unique)

    folder = "case-" + case["id"]
    steps, opts = case["steps"], verify.DEFAULTS | case["options"]
    report = read(folder + "/play.json")
    results = [r for r in data["cases"] if r["id"] == case["id"]]
    require(read("suite.json") == suite and report["schema"] == "game3d/play/v1"
            and report["game_sha256"] == proof["build"] and report["runner_sha256"] == context["runner"]
            and report["passed"] is True and report["options"] == opts and report["plan"] == steps
            and len(results) == 1 and not results[0]["errors"]
            and len(report["runs"]) == opts["rounds"] == len(results[0]["rounds"]), "Wrong finish replay")
    shot = steps[-1]["shot"]
    for i, (run, row) in enumerate(zip(report["runs"], results[0]["rounds"]), 1):
        base = f"{folder}/run-{i:02}/"
        require(run["passed"] is True and not run["issues"] and run["chromium"]
                and run["iteration"] == row["round"] == i and read(base+"checks.json") == run
                and len(run["actions"]) == len(steps), "Incomplete finish round")
        for j, (step, action) in enumerate(zip(steps, run["actions"]), 1):
            op, value = next(iter(step.items()))
            require(action["index"] == j and action["op"] == op and action["passed"] is True
                    and (op not in ("attribute", "exact") or action["observed"] == value[-1]),
                    f"Wrong finish observation in round {i}, step {j}")
        expected = [dict(steps=pair, observed=[run["actions"][j-1]["observed"] for j in pair])
                    for pair in case["transitions"]]
        require(row["transitions"] == expected and row["assertions"] == run["assertions"]
                and not row.get("issues") and "failed_step" not in row, "Finish summary contradicts replay")
        for key, region in case["views"].items():
            if region.get("shot", key) == shot:
                contrast = row["views"][key]["sd"]
                require(verify.number(contrast, region["min_sd"], 128), "Invalid finish region")
        name = base + "shot-" + shot + ".jpg"
        file(name)
        require(data["files"][name] == run["shots"][shot]["sha256"], "Changed finish capture")
