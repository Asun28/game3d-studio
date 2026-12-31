"""Summarise local observations. An exit code of zero never grants acceptance."""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

HEADERS = {
    "timing": ["seq", "input_clock", "input_ms", "feedback_clock", "feedback_ms"],
    "choices": ["seq", "signature"],
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def timestamp(value):
    try:
        value = float(value)
    except ValueError:
        raise ValueError("invalid timestamp") from None
    check(math.isfinite(value) and value >= 0, "invalid timestamp")
    return value


def summarise(mode, stream, expected):
    check(expected > 0, "expected count must be positive")
    rows = csv.reader(stream, strict=True)
    fields = HEADERS[mode]
    check(next(rows, None) == fields, "expected header " + ",".join(fields))
    clock = previous_choice = None
    last_input = -1
    count = missing = adjacent = pairs = 0
    intervals, unique = [], set()
    for count, row in enumerate(rows, 1):
        check(count <= expected, "too many rows")
        check(len(row) == len(fields) and row[0] == str(count), f"invalid row or sequence at {count}")
        if mode == "choices":
            choice = row[1].strip()
            if not choice:
                missing += 1
                previous_choice = None
                continue
            if previous_choice is not None:
                pairs += 1
                adjacent += previous_choice == choice
            unique.add(choice)
            previous_choice = choice
            continue

        _, source, start, target, stop = row
        clock = clock or source
        check(source.strip() and source == clock, "missing or mixed input clocks")
        start = timestamp(start)
        check(start >= last_input, "out-of-order input")
        last_input = start
        if not target and not stop:
            missing += 1
            continue
        check(target == clock, "feedback clock mismatch")
        stop = timestamp(stop)
        check(stop >= start, "feedback precedes input")
        intervals.append(stop - start)

    observed = count - missing
    result = dict(mode=mode, expected=expected, rows=count, observed=observed,
                  missing_values=missing, missing_rows=expected - count,
                  coverage="COMPLETE" if observed == expected else "INCOMPLETE")
    if mode == "choices":
        result.update(distinct=len(unique), repeat_occurrences=observed - len(unique),
                      adjacent_repeats=adjacent, known_pairs=pairs)
    else:
        intervals.sort()
        for percentile in (50, 95):
            index = (percentile * observed + 99) // 100 - 1
            result[f"p{percentile}_ms"] = intervals[index] if observed else None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=HEADERS)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--expect", type=int, required=True, help="independent planned row count")
    args = parser.parse_args()
    try:
        with args.trace.open(encoding="utf-8-sig", newline="") as stream:
            result = summarise(args.mode, stream, args.expect)
    except (OSError, ValueError, csv.Error) as exc:
        print(json.dumps({"coverage": "INVALID", "error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, allow_nan=False))
    return 0 if result["coverage"] == "COMPLETE" else 2


if __name__ == "__main__":
    sys.exit(main())
