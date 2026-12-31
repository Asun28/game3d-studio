#!/usr/bin/env python3
"""Recompute native frame budgets from native timing traces.

Supply one file per round. Dreamlife 09 results.tsv needs adjacent config.txt.
Unity BayProbe frames.csv needs adjacent probe.txt. Generic CSV uses frame,ms
columns with contiguous frame IDs starting at 0 and a required --count.
Exit 0 within budget, 1 over budget, 2 malformed or incomplete input.
These diagnostics cannot establish build identity, device FPS or release readiness.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import sys
from types import SimpleNamespace

MODES = ["Native-TAA"] + [f"{vendor}-{tier}" for tier in ("Quality", "Balanced", "Performance")
                         for vendor in ("DLSS", "FSR2")]
ACTIONS = ("Reset Left StopLeft Up Pier Chase Forward Turn Straight Halt Overhead Map CloseMap "
           "Job Jump Wind Home Q Revoke JobAgain Map2 CloseMap2").split()
STARTS = (0, 1, 3.4, 4.1, 5.52, 11, 12, 15, 18, 20, 22, 25, 27, 29, 32, 36, 39, 44, 47, 50, 54, 57)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 32 * 1024**2,
            f"Missing, linked or oversized input {path.name}")
    data = path.read_bytes()
    return data.decode("utf-8-sig"), hashlib.sha256(data).hexdigest()


def number(text):
    value = float(text)
    require(math.isfinite(value) and 0 < value <= 3_600_000, "Invalid time")
    return value


def table(text, header, delimiter):
    reader = csv.reader(io.StringIO(text), delimiter=delimiter, strict=True)
    require(next(reader, None) == header.split(), "Unexpected columns")
    for row in reader:
        require(len(row) == len(header.split()) and all(row), f"Malformed row {reader.line_num}")
        yield row


def metadata(lines, keys):
    fields = {}
    for line in lines:
        key, _, value = line.partition("=")
        if key in keys:
            require(key not in fields and value.strip(), f"Duplicate or empty {key}")
            fields[key] = value.strip()
    require(fields.keys() == set(keys), f"Missing metadata {sorted(set(keys) - fields.keys())}")
    return fields


def bayprobe(text, sidecar):
    lines = sidecar.splitlines()
    config = metadata(lines, "gpu api driver unity cpu os build output vsync target_fps clock warmup sequence status".split())
    require(config["status"] == "PASS" and config["output"] == "1920x1080"
            and config["api"] == "Direct3D12" and config["vsync"] == "0" and config["target_fps"] == "-1"
            and config["warmup"].startswith("128 frames") and config["sequence"].startswith("720 fixed")
            and config["clock"].startswith("Stopwatch end-of-frame"), "Failed or incompatible BayProbe")
    require([line for line in lines if line.startswith("case=")] == [f"case={m} PASS" for m in MODES],
            "Missing, reordered or failed cases in probe.txt")
    groups = {mode: [] for mode in MODES}
    count = 0
    for mode, preset, index, ms in table(text, "mode preset frame ms", ","):
        name = f"{mode}-{preset}"
        require(count < len(MODES)*720 and name == MODES[count//720] and index == str(count % 720),
                f"Unexpected mode or frame at sample {count}")
        groups[name].append(number(ms))
        count += 1
    require(count == len(MODES)*720, "Expected 720 frames for each of seven modes")
    return config, groups


def dreamlife(text, sidecar):
    config = metadata(sidecar.strip().split("\t"), "GPU client msaa visible layers frequency sync max_hz polish".split())
    require(config["visible"] == "False" and config["sync"] == "1" and config["client"] == "1920x1080",
            "Expected hidden 1080p window with sync=1")
    gaps, phases = [], []
    prev = 0.0
    for row in table(text, "elapsed_s submit_ms gap_ms loop_ms action gc0 gc2", "\t"):
        now, gap, action = number(row[0]), number(row[2]), row[4]
        require(now > prev and abs((now - prev)*1000 - gap) <= 0.002, "Clock mismatch or missing sample")
        if not phases or phases[-1] != action:
            i = len(phases)
            require(i < len(ACTIONS) and action == ACTIONS[i] and abs(prev - STARTS[i]) <= 0.5,
                    f"Unexpected phase or timing at {action}")
            phases.append(action)
        if prev:  # The first return has no preceding Present.
            gaps.append(gap)
        prev = now
    require(phases == ACTIONS and 60 <= prev <= 60.5 and len(gaps) >= 100, "Incomplete 60 s route")
    return config, {"route": gaps}


def generic(text, count):
    values = []
    for index, ms in table(text, "frame ms", ","):
        require(index == str(len(values)), "Missing, repeated or out-of-order frame")
        values.append(number(ms))
    require(len(values) == count, f"Expected {count} intervals")
    return {"configuration": "unverified", "count": count}, {"scenario": values}


def stats(values, limit, nearest):
    series = sorted(values)
    n = len(series)
    if nearest:
        p50, p95, p99 = [series[math.ceil(n*q/100)-1] for q in (50, 95, 99)]
    else:
        # Match the original DX11 host's linearly interpolated percentiles.
        quantiles = statistics.quantiles(series, n=100, method="inclusive")
        p50, p95, p99 = [quantiles[i] for i in (49, 94, 98)]
    return dict(intervals=n, elapsed_ms=math.fsum(series), p50_ms=p50, p95_ms=p95, p99_ms=p99,
                max_ms=series[-1], worst_interval_index=values.index(series[-1]),
                over_100ms=sum(v > 100 for v in series), over_budget=sum(v > limit for v in series),
                within_p95_budget=p95 <= limit)


def analyse(args):
    require(1 <= args.rounds <= 20 and len(args.inputs) == args.rounds, "Expected one input per round")
    require(math.isfinite(args.p95_ms) and args.p95_ms > 0, "Expected a finite positive P95 budget")
    unity = args.workload == "bayprobe"
    generic_csv = args.workload == "csv"
    if generic_csv:
        require(args.count is not None and args.count >= 100, "Use --count of at least 100 for CSV")
    else:
        require(args.count is None, "--count applies to generic CSV only")
    nearest = unity or generic_csv
    parser, metadata_file = (bayprobe, "probe.txt") if unity else (dreamlife, "config.txt")
    runs, signatures, failures = [], set(), []
    settings = None
    for index, path in enumerate(args.inputs, 1):
        try:
            raw, digest = load(path)
            if generic_csv:
                meta_digest = None
                config, groups = generic(raw, args.count)
            else:
                meta, meta_digest = load(path.with_name(metadata_file))
                config, groups = parser(raw, meta)
            require(settings is None or settings == config, "Mixed configurations")
            settings = config
            signature = hashlib.sha256(json.dumps(groups, sort_keys=True).encode()).hexdigest()
            require(signature not in signatures, "Repeated interval series")
            signatures.add(signature)
            results = {name: stats(values, args.p95_ms, nearest) for name, values in groups.items()}
            failures.extend(f"round {index} {k}" for k, v in results.items() if not v["within_p95_budget"])
            runs.append(dict(round=index, raw_sha256=digest, metadata_sha256=meta_digest, cases=results))
            if getattr(args, "profile", None):
                runs[-1]["series_sha256"] = signature
        except (ValueError, OSError, csv.Error) as exc:
            raise ValueError(f"Round {index} ({path.name}): {exc}") from exc
    medians = {k: statistics.median(r["cases"][k]["p95_ms"] for r in runs) for k in runs[0]["cases"]}
    return dict(schema="game3d/frames/v1", workload=args.workload, settings=settings,
                scope="Timing diagnostic only. Build and gameplay unverified. No display FPS or release claim.",
                clock=("Unverified CSV intervals" if generic_csv else "Unity end-of-frame wall time" if unity
                       else "Hidden DX11 Present return gaps excluding first"),
                percentile="nearest rank" if nearest else "inclusive linear interpolation",
                limit_p95_ms=args.p95_ms, rounds=runs, median_p95_ms=medians,
                over_limit=failures, within_p95_budget=not failures,
                analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


PROFILE = {"build", "device", "engine", "display", "quality", "clock", "route", "warmup"}


def fields(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, f"Repeated key {k}")
        result[k] = v
    return result


def capture(a):
    report = analyse(a)
    if not a.profile:
        return report
    require(a.workload == "csv", "Use profiled comparison only for generic CSV")
    text, sha = load(a.profile)
    config = json.loads(text, object_pairs_hook=fields)
    require(isinstance(config, dict) and set(config) == PROFILE | {"max_regression_pct"}
            and all(isinstance(config[k], str) and config[k].strip()
                    and not config[k].strip().startswith("REPLACE_") for k in PROFILE),
            "Complete every field of the frame profile")
    pct = config["max_regression_pct"]
    require(type(pct) in (int, float) and math.isfinite(pct) and pct >= 0, "Invalid P95 tolerance")
    require(all(p.parent.resolve() == a.out.parent.resolve() for p in [a.profile, *a.inputs]),
            "Keep the profile, raw CSVs and receipt in one fresh directory per build")
    report.update(build=config.pop("build"), conditions=config, profile_sha256=sha,
                  profile_file=a.profile.name, csv_files=[p.name for p in a.inputs],
                  comparison=None, diagnostic_passed=report["within_p95_budget"])
    return report


def replay(path, baseline=None):
    """Recompute the entire profiled receipt from archived local inputs."""
    saved = json.loads(load(path)[0], object_pairs_hook=fields)
    def adjacent(name):
        require(isinstance(name, str) and Path(name).name == name and name not in ("", ".", ".."),
                "Use adjacent trace files")
        return path.parent / name
    args = SimpleNamespace(workload="csv", rounds=len(saved["rounds"]), count=saved["settings"]["count"],
                           p95_ms=saved["limit_p95_ms"], profile=adjacent(saved["profile_file"]),
                           inputs=[adjacent(f) for f in saved["csv_files"]], out=path)
    try:
        report = capture(args)
    except csv.Error as exc:
        raise ValueError("Invalid archived trace") from exc
    if baseline:
        compare(report, baseline)
    require(report == saved, "Timing receipt, comparison, raw data or analyser changed")
    return report


def compare(report, path):
    old = replay(path)
    require(old["diagnostic_passed"] and len(old["rounds"]) == len(report["rounds"])
            and all(report[k] == old[k] for k in ("conditions", "limit_p95_ms", "settings", "clock")),
            "Need a passing baseline and matching profile, sample count, rounds and budget")
    seen = {r["series_sha256"] for r in old["rounds"]}
    require(all(r["series_sha256"] not in seen for r in report["rounds"]), "Baseline data reused")
    before = old["median_p95_ms"]["scenario"]
    delta = 100 * (report["median_p95_ms"]["scenario"] / before - 1)
    passed = delta <= report["conditions"]["max_regression_pct"] + 1e-9
    report["comparison"] = dict(baseline_sha256=load(path)[1], baseline_build=old["build"],
                                median_p95_delta_pct=delta, within_tolerance=passed)
    report["diagnostic_passed"] &= passed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workload", required=True, choices=("dreamlife09", "bayprobe", "csv"))
    p.add_argument("--count", type=int, help="Required intervals per generic CSV, at least 100")
    p.add_argument("--p95-ms", required=True, type=float, help="Maximum P95 in every case and round")
    p.add_argument("--rounds", type=int, default=3, help="Expected independent runs (default 3)")
    p.add_argument("--profile", type=Path, help="CSV run profile beside raw data and receipt")
    p.add_argument("--against", type=Path, help="Reviewed standalone profiled receipt, with original CSVs")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("inputs", nargs="+", type=Path)
    args = p.parse_args()
    try:
        require(not args.against or args.profile, "--against requires --profile")
        result = capture(args)
        if args.against:
            compare(result, args.against)
        payload = json.dumps(result, indent=2, allow_nan=False) + "\n"
        with args.out.open("x", encoding="utf-8") as fp:
            fp.write(payload)
    except (ValueError, OSError, KeyError, TypeError, OverflowError, IndexError) as exc:
        p.error(str(exc))
    passed = result.get("diagnostic_passed", result["within_p95_budget"])
    print("Diagnostic:", "within limits" if passed else "over budget or regression", args.out)
    return int(not passed)


if __name__ == "__main__":
    sys.exit(main())
