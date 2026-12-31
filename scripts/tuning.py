#!/usr/bin/env python3
"""Compare two standalone frames.py profiles. Diagnostic only, no installs or project writes."""
import argparse
import json
import math
from pathlib import Path
import sys

from frames import replay, require


def compare(base, candidate, min_gain, max_tail):
    require(math.isfinite(min_gain) and 0 < min_gain < 100, "Specify a positive P95 gain below 100%")
    require(math.isfinite(max_tail) and max_tail >= 0, "Invalid P99 regression limit")
    a, b = replay(base), replay(candidate)
    require(all(item["build"].strip().lower() != "unbuilt" for item in (a, b)), "Need playable builds")
    require(a["build"].strip() != b["build"].strip(), "Use distinct build IDs")
    require(all(a[k] == b[k] for k in ("conditions", "settings", "limit_p95_ms", "clock")),
            "Unmatched profiles or budgets")
    require(len(a["rounds"]) == len(b["rounds"]) >= 2, "Need equally many repeated rounds")
    old_series = {r["series_sha256"] for r in a["rounds"]}
    require(all(r["series_sha256"] not in old_series for r in b["rounds"]), "Reused frame series")

    def times(profile, metric):
        return [r["cases"]["scenario"][metric] for r in profile["rounds"]]

    before, after = times(a, "p95_ms"), times(b, "p95_ms")
    gain = 100 * (1 - b["median_p95_ms"]["scenario"] / a["median_p95_ms"]["scenario"])
    tail = 100 * (max(times(b, "p99_ms")) / max(times(a, "p99_ms")) - 1)
    require(math.isfinite(gain) and math.isfinite(tail), "Non-finite timing delta")
    reasons = []
    if not b["within_p95_budget"]:
        reasons.append("candidate missed the P95 budget")
    if tail > max_tail + 1e-9:
        reasons.append("worst round P99 regressed beyond tolerance")
    if gain + 1e-9 < min_gain:
        reasons.append("median P95 gain below minimum")
    status = "KEEP_BASELINE" if reasons else "REVIEW_CANDIDATE"
    if max(after) >= min(before):
        reasons.append("round P95 ranges overlap or candidate is slower")
        if status == "REVIEW_CANDIDATE":
            status = "RETEST"
    return dict(status=status, reasons=reasons, baseline=a["build"], candidate=b["build"],
                baseline_within_budget=a["within_p95_budget"], candidate_within_budget=b["within_p95_budget"],
                before_p95_ms=before, after_p95_ms=after, median_gain_pct=gain, min_gain_pct=min_gain,
                worst_p99_delta_pct=tail, max_p99_regression_pct=max_tail,
                scope="Timing evidence only. Verify same-build noise, provenance, gameplay, image quality and other budgets separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--min-gain-pct", required=True, type=float)
    parser.add_argument("--max-p99-regression-pct", required=True, type=float)
    args = parser.parse_args()
    try:
        result = compare(args.baseline, args.candidate, args.min_gain_pct, args.max_p99_regression_pct)
        print(json.dumps(result, indent=2, allow_nan=False))
        return {"REVIEW_CANDIDATE": 0, "KEEP_BASELINE": 1, "RETEST": 2}[result["status"]]
    except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
