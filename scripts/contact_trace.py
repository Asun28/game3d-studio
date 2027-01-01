"""Replay measured contact points in a common coordinate system. Standard library only."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys


def require(ok, why):
    if not ok:
        raise ValueError(why)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate field")
    return obj


EPS_MS = 1e-7


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def label(s):
    return type(s) is str and 0 < len(s) <= 140 and s == s.strip()


def read(data):
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)


def fingerprint(data):
    return sha256(data).hexdigest()


def interval(rule, samples, dims, seen):
    require(type(samples) is list and len(samples) >= 2, "missing contact samples")
    require(type(rule["window_ms"]) is list and len(rule["window_ms"]) == 2, "invalid window")
    start, end = rule["window_ms"]
    require(number(start) and number(end) and start < end, "invalid contact window")
    gap, limit, movement = (rule[k] for k in ("max_gap_ms", "limit", "min_motion"))
    require(all(number(v) for v in (gap, limit, movement)) and
            0 < gap <= end-start and limit > 0 and movement >= 0, "invalid threshold")
    errors, times, targets = [], [], []
    for sample in samples:
        require(type(sample) is dict and set(sample) == {"ms", "marker", "target", "visible"},
                "invalid sample keys")
        t = sample["ms"]
        require(number(t) and start-EPS_MS <= t <= end+EPS_MS, "outside window")
        require(sample["visible"] is True, f"invisible marker or target at {t}")
        require(not times or 0 < t-times[-1] <= gap + EPS_MS, f"gap or unordered samples at {t}")
        for p in (sample["marker"], sample["target"]):
            require(type(p) is list and len(p) == dims and all(map(number,p)), "bad point or units")
            require(max(map(math.ulp, p)) < limit, "insufficient coordinate precision")
        dist = math.dist(sample["marker"], sample["target"])
        require(number(dist), "overflow")
        if dist > limit:
            seen.setdefault("first_over_ms", t)
            seen["observed_over_limit"] = max(seen.get("observed_over_limit", 0), dist)
        times.append(t)
        targets.append(sample["target"])
        errors.append(dist)
    require(times[0]-start < gap and end-times[-1] < gap and
            times[-1]-times[0] + EPS_MS >= (end-start)*0.75, "incomplete interval")
    excursion = max(math.dist(targets[0], x) for x in targets)
    require(number(excursion) and excursion >= movement, "target motion missing")
    worst = max(range(len(errors)), key=errors.__getitem__)
    return dict(name=rule["name"], count=len(samples), observed_ms=[times[0], times[-1]],
                peak=errors[worst], worst_ms=times[worst],
                first_over_ms=next((t for t,e in zip(times, errors) if e > limit), None),
                max_gap_ms=max(b-a for a,b in zip(times,times[1:])), excursion=excursion,
                neighbours=[dict(ms=times[i],error=errors[i])
                            for i in range(max(0,worst-1), min(len(times),worst+2))],
                status="FAIL" if errors[worst] > limit else "PASS")


def replay(plan_bytes, trace_bytes, build):
    plan, trace = read(plan_bytes), read(trace_bytes)
    require(type(build) is str and re.fullmatch("[0-9a-f]{64}", build), "build digest required")
    require(type(plan) is dict and set(plan)=={"card","unit","conditions","contacts"} and
            label(plan["card"]) and label(plan["conditions"]), "invalid plan")
    require(type(trace) is dict and set(trace)=={"build","unit","conditions","contacts","plan_sha256"}
            and trace["build"]==build and trace["plan_sha256"]==fingerprint(plan_bytes)
            and trace["unit"]==plan["unit"] and trace["conditions"]==plan["conditions"],
            "wrong build, plan, units or conditions")
    dims = {"css_px":2,"mm":3,"m":3}.get(plan["unit"])
    data, rules = trace["contacts"], plan["contacts"]
    require(dims and type(rules) is list and rules and type(data) is dict, "missing contacts or invalid units")
    names, rows = set(), []
    for rule in rules:
        require(type(rule) is dict and set(rule)=={"name","marker","target","window_ms","max_gap_ms","limit","min_motion"}
                and all(label(rule[k]) for k in ("name","marker","target"))
                and rule["marker"] != rule["target"] and rule["name"] not in names, "invalid contact rule")
        name = rule["name"]
        names.add(name)
        seen = {}
        try:
            rows.append(interval(rule, data.get(name), dims, seen))
        except (ValueError, TypeError, OverflowError) as err:
            rows.append(dict(status="BLOCKED", name=name, reason=str(err), **seen))
    require(not (data.keys()-names), "undeclared contact")
    states = {r["status"] for r in rows}
    status = "BLOCKED" if "BLOCKED" in states else "FAIL" if "FAIL" in states else "PASS"
    return dict(schema="game3d/contact/v1", card=plan["card"], build=build, conditions=plan["conditions"],
                unit=plan["unit"], plan_sha256=fingerprint(plan_bytes), trace_sha256=fingerprint(trace_bytes),
                checker_sha256=fingerprint(Path(__file__).read_bytes()), status=status,
                contains_failure="FAIL" in states or any("observed_over_limit" in r for r in rows),
                contacts=rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("plan","trace","build","out"):
        ap.add_argument("--"+key, required=True, type=Path)
    a = ap.parse_args()
    try:
        h = sha256()
        with a.build.open("rb") as f:
            for chunk in iter(lambda: f.read(1048576), b""):
                h.update(chunk)
        require(a.build.stat().st_size > 0, "empty build")
        result = replay(a.plan.read_bytes(), a.trace.read_bytes(), h.hexdigest())
        with a.out.open("x", encoding="utf-8") as out:
            json.dump(result, out, indent=2, ensure_ascii=False, allow_nan=False)
            out.write("\n")
        print(result["status"], len(result["contacts"]), result["unit"])
        return {"PASS":0,"FAIL":1,"BLOCKED":2}[result["status"]]
    except (ValueError, TypeError, OSError, OverflowError, RecursionError) as e:
        print("BLOCKED:", e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
