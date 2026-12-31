#!/usr/bin/env python3
"""Prepare a neutral first-play brief and check a private director's evidence. Python 3.10+."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import secrets
import sys

FIELDS = ("card", "source", "build", "conditions", "player", "intention", "choice",
          "signal", "prediction", "counterexample", "recovery", "decision_rule", "rollback")
BRIEF = ("Play from a clean start. Use only normal player controls, sights, sounds and "
         "player-facing accessibility features. Explore as you would on your own. "
         "Stop when satisfied, stuck, interrupted or at the action limit. "
         "Record what you noticed, tried and saw happen in order, including mistakes. "
         "Say what you understood and what you would try next. Report outside help or "
         "prior exposure honestly. Use a pseudonym. Return a filled copy of response.json.")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, item in pairs:
        require(key not in result, "Duplicate JSON field")
        result[key] = item
    return result


def read(path):
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= 2_000_000,
            f"Need a small regular file: {path.name}")
    data = path.read_bytes()
    obj = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
    require(type(obj) is dict, f"Expected object: {path.name}")
    return obj, sha256(data).hexdigest()


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=2, allow_nan=False)
        fp.write("\n")


def text_fields(row, names):
    require(isinstance(row, dict) and all(isinstance(row.get(k), str) and row[k].strip()
                                          for k in names), f"Supply non-empty text for {names}")


def identity(name):
    require(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name),
            "Use short ASCII pseudonyms")
    return name.lower()


def validate(card):
    text_fields(card, FIELDS)
    require(set(card) - {"assigned_tester"} == {*FIELDS, "team", "max_actions"}, "Unexpected or missing design field")
    require(card["build"].lower().strip() != "unbuilt", "Use a playable build")
    require(type(card["max_actions"]) is int and 0 < card["max_actions"] <= 10000,
            "Set a bounded positive action limit")
    team = card["team"]
    require(isinstance(team, list) and team and len({identity(x) for x in team}) == len(team),
            "List distinct authors and anyone already briefed")
    if "assigned_tester" in card:
        require(identity(card["assigned_tester"]) not in {identity(x) for x in team},
                "Assigned tester has prior exposure")


def packet(trial, limit):
    return {
        "brief.json": {"trial": trial, "instructions": BRIEF, "max_actions": limit},
        "response.json": {
            "trial": trial, "tester": "", "kind": "human|ai", "first_play": None,
            "player_view_only": None, "outside_help": None, "clean_start": None,
            "stop": "finished|limit|stuck|interrupted",
            "events": [{"noticed": "", "action": "", "result": ""}],
            "understood": "", "next": ""
        }
    }


def prepare(card, folder):
    validate(card)
    folder.mkdir(parents=True, exist_ok=False)
    public = folder / "packet"
    public.mkdir()
    trial = secrets.token_hex(16)
    # No free text or file from the project is copied to the participant.
    for name, content in packet(trial, card["max_actions"]).items():
        write(public / name, content)
    write(folder / "design.json", {"trial": trial, "design": card})
    write(folder / "decision-template.json", {
        "trial": trial, "verdict": "observed|missed|inconclusive",
        "event": None, "reason": "", "action": "keep|revise|revert|retest", "next_test": ""
    })
    return read(folder / "design.json")[1]


def evaluate(folder, frozen):
    private, stamp = read(folder / "design.json")
    require(stamp == frozen, "Design changed since preparation")
    card, trial = private["design"], private["trial"]
    validate(card)
    require(isinstance(trial, str) and re.fullmatch("[a-f0-9]{32}", trial), "Invalid trial")
    public = folder / "packet"
    templates = packet(trial, card["max_actions"])
    require(not public.is_symlink() and {p.name for p in public.iterdir()} == set(templates),
            "Keep the packet isolated and unchanged")
    for name, expected in templates.items():
        found, _ = read(public / name)
        require(json.dumps(found, sort_keys=True) == json.dumps(expected, sort_keys=True), "Packet changed")
    response, response_sha = read(folder / "response.json")
    review, review_sha = read(folder / "decision.json")
    require(set(review) == {"trial", "verdict", "event", "reason", "action", "next_test"},
            "Unexpected or missing decision field")
    require(set(response) == set(templates["response.json"]) and
            response["trial"] == review["trial"] == trial, "Wrong response or trial")
    require(identity(response["tester"]) not in {identity(x) for x in card["team"]},
            "Choose an independent participant")
    if "assigned_tester" in card:
        require(identity(response["tester"]) == identity(card["assigned_tester"]),
                "Participant does not match the frozen assignment")
    require(response["kind"] in ("ai", "human") and response["first_play"] is True
            and response["player_view_only"] is True and response["clean_start"] is True
            and response["outside_help"] is False, "Missing or contaminated first play")
    text_fields(response, ("understood", "next"))
    events = response["events"]
    require(isinstance(events, list) and 0 < len(events) <= card["max_actions"], "Invalid action trace")
    for event in events:
        text_fields(event, ("noticed", "action", "result"))
        require(set(event) == {"noticed", "action", "result"}, "Unexpected event field")
    stop = response["stop"]
    require(stop in ("finished", "limit", "stuck", "interrupted")
            and (stop != "limit" or len(events) == card["max_actions"]), "Invalid stop")
    text_fields(review, ("reason", "next_test"))
    index = review["event"]
    require(type(index) is int and 1 <= index <= len(events), "Cite a 1-based event")
    verdict = review["verdict"]
    actions = {"observed": ("keep",), "missed": ("revise", "revert"), "inconclusive": ("retest",)}
    require(verdict in actions and review["action"] in actions[verdict], "Unresolved design decision")
    require(stop != "interrupted" or verdict == "inconclusive", "Interrupted run needs retest")
    status = {"observed": "SUPPORTED", "missed": "MISSED", "inconclusive": "BLOCKED"}[verdict]
    return {"schema": "game3d/first-play/v1", "trial": trial, "status": status,
            "source": card["source"], "build": card["build"], "card": card["card"],
            "prediction": card["prediction"], "tester": identity(response["tester"]),
            "kind": response["kind"], "events": len(events), "stop": stop, "action": review["action"],
            "design_sha256": stamp, "response_sha256": response_sha, "decision_sha256": review_sha}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    start = sub.add_parser("prepare")
    start.add_argument("card", type=Path)
    start.add_argument("--out", type=Path, required=True)
    check = sub.add_parser("check")
    check.add_argument("folder", type=Path)
    check.add_argument("--design-sha256", required=True)
    try:
        args = cli.parse_args()
        if args.command == "prepare":
            print(prepare(read(args.card)[0], args.out))
            return 0
        receipt = evaluate(args.folder, args.design_sha256)
        target = args.folder / "receipt.json"
        write(target, receipt)
        print(json.dumps({"status": receipt["status"], "sha256": read(target)[1]}))
        return {"SUPPORTED": 0, "MISSED": 1, "BLOCKED": 2}[receipt["status"]]
    except (KeyError, TypeError, ValueError, OSError, RecursionError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
