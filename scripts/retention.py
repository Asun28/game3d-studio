"""Summarise one local, pre-aggregated UTC first-play series. No player-level rows."""
import argparse
from datetime import date
import json
from pathlib import Path
import sys

DAYS = (1, 7, 30)
FIELDS = {"schema", "population", "build", "platform", "variant", "segment",
          "first", "last", "through", "cohorts"}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    out = {}
    for k, v in items:
        check(k not in out, "duplicate field")
        out[k] = v
    return out


def day(value):
    check(type(value) is str, "date required")
    try:
        result = date.fromisoformat(value)
    except ValueError:
        raise ValueError("invalid calendar date") from None
    check(value == result.isoformat(), "use YYYY-MM-DD")
    return result


def count(value, maximum):
    check(type(value) is int and 0 <= value <= maximum, "invalid unique player count")
    return value


def summarise(data):
    check(type(data) is dict and set(data) == FIELDS, "expected one aggregate series")
    check(data["schema"] == "game3d/first-play-utc-exact/v1", "unknown definition")
    kind = data["population"]
    check(kind in ("human", "fixture"), "AI and bot trials are not player cohorts")
    for k in ("build", "platform", "variant", "segment"):
        s = data[k]
        check(type(s) is str and 0 < len(s.strip()) <= 100 and s.isprintable(), "invalid scope")
    start, end, through = (day(data[k]) for k in ("first", "last", "through"))
    rows = data["cohorts"]
    check(start <= end <= through, "date order")
    check(type(rows) is list and len(rows) == (end - start).days + 1, "incomplete date range")
    totals = {n: [0, 0, 0] for n in DAYS}
    for i, row in enumerate(rows):
        check(type(row) is dict and set(row) == {"day0", "players", "d1", "d7", "d30"},
              "expected daily totals only")
        when = day(row["day0"])
        check((when - start).days == i, "dates must be consecutive and unique")
        size = count(row["players"], 10**12)
        for n, t in totals.items():
            value = row["d" + str(n)]
            if (through - when).days < n:
                check(value is None, "future window must be null")
                t[2] += size
            else:
                check(value is not None, "missing closed window")
                t[0] += count(value, size)
                t[1] += size
    result = {}
    for n, (returns, eligible, pending) in totals.items():
        result["D" + str(n)] = {
            "returned": returns if eligible else None, "eligible": eligible,
            "pending": pending, "percent": round(100 * returns / eligible, 4) if eligible else None,
        }
    return {"population": kind, "status": "FIXTURE_ONLY" if kind == "fixture" else "REPORTED_COUNTS",
            "definition": data["schema"], "through": through.isoformat(), "windows": result,
            "scope": "Descriptive only. Verify source, consent, deduplication and scope separately."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("aggregates", type=Path)
    args = parser.parse_args()
    try:
        path = args.aggregates
        check(path.is_file() and not path.is_symlink(), "regular file required")
        with path.open("rb") as fp:
            raw = fp.read(1048577)
        check(0 < len(raw) <= 1048576, "need a file up to 1 MiB")
        result = summarise(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique))
    except (ValueError, OSError, RecursionError, OverflowError):
        print(json.dumps({"status": "INVALID", "error": "Check scope, dates, counts and windows."}),
              file=sys.stderr)
        return 2
    print(json.dumps(result, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
