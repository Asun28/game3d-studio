"""Measure noise using two independent runs of the same build, before interpreting a speed change."""
import argparse
import math
from pathlib import Path
import statistics
import sys

import frames
import verify
from check_game import fingerprint, write
from verify import require


def browser(base, control):
    context = verify.read(base / "verify.json")["context"]
    digest, old = verify.prior(base, context, "BASELINE")
    second, new = verify.prior(control, context, "PASS")
    require(old["build"] == new["build"] and new["baseline"] == digest,
            "Replay the unchanged HTML against its own reference")

    def samples(row):
        return {sha for name, sha in row["files"].items()
                if Path(name).name.startswith("intervals-") and name.endswith(".json")}
    require(samples(old) and not (samples(old) & samples(new)), "Missing or reused timing series")

    def extract(report):
        data = {}
        for case in report["cases"]:
            for key in case["median"]:
                data[case["id"] + "/" + key] = [r["samples"][key]["p95_ms"] for r in case["rounds"]]
        return data

    return old["build"], digest, second, extract(old), extract(new)


def native(base, control):
    old, new = frames.replay(base), frames.replay(control, base)
    require(old["build"] == new["build"] and new["diagnostic_passed"],
            "Use passing profiled CSV runs of the same player")
    def extract(report):
        return {"scenario": [r["cases"]["scenario"]["p95_ms"] for r in report["rounds"]]}
    return old["build"], fingerprint(base), fingerprint(control), extract(old), extract(new)


def evaluate(a):
    load = browser if a.baseline.is_dir() else native
    build, digest, second, old, new = load(a.baseline, a.control)
    require(old and old.keys() == new.keys(), "Need matching timed cases")
    require(math.isfinite(a.max_noise_pct) and a.max_noise_pct >= 0, "Invalid noise limit")
    cases = {}
    for k, left in old.items():
        right = new[k]
        require(len(left) == len(right) >= 2 and all(verify.number(x, 0.000001, 1e7) for x in left + right),
                "Use at least two complete rounds per run with a positive P95")
        centre = statistics.median(left)
        drift = 100 * (statistics.median(right) / centre - 1)
        worst = max(100 * abs(x / centre - 1) for x in left + right)
        cases[k] = dict(reference_p95_ms=left, control_p95_ms=right, median_drift_pct=drift,
                        worst_deviation_pct=worst, stable=worst <= a.max_noise_pct + 1e-9)
    return dict(schema="game3d/repeatability/v1", build=build, reference_sha256=digest, control_sha256=second,
                max_noise_pct=a.max_noise_pct, cases=cases, stable=all(c["stable"] for c in cases.values()),
                scope="Repeatability diagnostic only. Verify actual workload and target device separately.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path, help="Browser run directory or standalone profiled CSV receipt")
    p.add_argument("control", type=Path, help="Unchanged build rerun with --against")
    p.add_argument("--max-noise-pct", required=True, type=float)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    try:
        for src in (args.baseline, args.control):
            require(not src.is_dir() or not args.out.resolve().is_relative_to(src.resolve()),
                    "Keep the output outside archived browser runs")
        report = evaluate(args)
        write(args.out, report)
        print("STABLE" if report["stable"] else "NOISY", args.out)
        sys.exit(0 if report["stable"] else 1)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError) as exc:
        p.error(str(exc))
