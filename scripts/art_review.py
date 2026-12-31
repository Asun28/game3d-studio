"""Prepare a local, unlabelled comparison, then check a separate reviewer's observations."""
import argparse
import base64
import json
from pathlib import Path
import secrets
import shutil
import struct
import subprocess
import sys

import review
from check_game import fingerprint, unique, write
from review import require


def read(path):
    return json.loads(review.blob(path).decode("utf-8-sig"), object_pairs_hook=unique)


def words(x):
    return isinstance(x, str) and bool(x.strip())


def capture(path):
    require(not path.is_symlink(), "Use a local capture")
    if path.is_file():
        image = review.image(path)
        return "still", {}, [image], image["sha256"]
    if (path / "play.json").exists():
        settings, shots, meta = review.browser(path)
        require(shots, "No browser captures")
        return "browser", settings, list(shots.values()), meta["game_sha256"]
    settings, image, meta = review.render(path)
    return "blender", settings, [image], meta["source_sha256"]


def clip_info(path):
    require(path.is_file() and not path.is_symlink() and path.suffix.lower() == ".mp4", "Use local MP4")
    cmd = ["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-select_streams", "v:0",
           "-show_entries", "stream=width,height,avg_frame_rate,duration", "-of", "json", str(path.resolve())]
    row, = json.loads(subprocess.check_output(cmd, timeout=30))["streams"]
    require(row["width"] > 0 and row["height"] > 0 and 0 < float(row["duration"]) < 86400,
            "Missing video dimensions or duration")
    return row


def inventory(folder):
    items = {}
    require(folder.is_dir() and not folder.is_symlink(), "Missing packet")
    for path in folder.iterdir():
        require(path.is_file() and not path.is_symlink(), "Unexpected packet item")
        items[path.name] = fingerprint(path)
    return items


def prepare(a):
    require(words(a.task) and words(a.author), "Supply neutral task and author ID")
    old, new = capture(a.before), capture(a.candidate)
    require(old[:2] == new[:2] and len(old[2]) == len(new[2]), "Different capture settings or views")
    if old[0] == "still":
        require(words(a.build), "Supply the actual player build ID for standalone captures")
    elif a.build:
        require(a.build == new[3], "Build must match HTML or .blend digest")
    if a.clips:
        left, right = map(clip_info, a.clips)
        require(left == right, "Match video dimensions, frame rate and duration")
    candidate = secrets.choice(("A", "B"))
    labels = ("B", "A") if candidate == "A" else ("A", "B")
    packet = a.out / "packet"
    a.out.mkdir(parents=True, exist_ok=False)
    packet.mkdir()
    for i, pair in enumerate(zip(old[2], new[2]), 1):
        require(all(pair[0][k] == pair[1][k] for k in ("width", "height")), "Different image dimensions")
        for key, img in zip(labels, pair):
            mime, data = img["url"].split(",", 1)
            ext = "png" if "png" in mime else "jpg"
            (packet / f"{key}-{i:02}.{ext}").write_bytes(base64.b64decode(data, validate=True))
    if a.clips:
        for key, path in zip(labels, a.clips):
            shutil.copyfile(path, packet / (key + ".mp4"))
    token = secrets.token_hex(12)
    brief = dict(id=token, task=a.task, pairs=len(old[2]), motion=bool(a.clips),
                 instructions="Inspect all pairs at play size and full scale. Cite visible locations or timecodes. "
                 "Assess contact, silhouette, materials, light, framing, readability and motion where available. "
                 "Use P0 for a blocker, P1 for serious impact, P2 for local defects, P3 for suggestions. "
                 "Return the filled response separately. Use [] if no issues. Set complete=false for missing evidence.",
                 response=dict(id=token, reviewer="", kind="ai or human", independent=False, complete=False,
                               observations={"A": "", "B": ""}, motion_notes="", limits="",
                               findings=[dict(view="A or B or both", severity="P0 to P3", where="", issue="")]))
    write(packet / "brief.json", brief)
    write(a.out / "private.json", dict(id=token, author=a.author, candidate=candidate,
          build=a.build or new[3], type=new[0], before=old[3], after=new[3], files=inventory(packet)))
    print("Pending independent review", packet)
    return 0


def evaluate(root, response):
    meta = read(root / "private.json")
    files = inventory(root / "packet")
    require(files == meta["files"], "Packet changed")
    brief = read(root / "packet" / "brief.json")
    require(response["id"] == meta["id"] == brief["id"] and meta["candidate"] in ("A", "B"),
            "Review does not match this pair")
    require(response["independent"] is True and response["kind"] in ("ai", "human")
            and words(response["reviewer"]) and response["reviewer"].strip().casefold()
            != meta["author"].strip().casefold(), "Need a separate reviewer")
    require(set(response) == set(brief["response"]) and type(response["complete"]) is bool
            and isinstance(response["findings"], list) and words(response["limits"])
            and all(words(response["observations"][key]) for key in ("A", "B"))
            and (not brief["motion"] or words(response["motion_notes"])), "Incomplete review")
    severe = []
    for finding in response["findings"]:
        require(finding["view"] in ("A", "B", "both") and finding["severity"] in ("P0", "P1", "P2", "P3")
                and words(finding["where"]) and words(finding["issue"]), "Incomplete finding")
        if finding["severity"] in ("P0", "P1") and finding["view"] in (meta["candidate"], "both"):
            severe.append(finding)
    status = "FAIL" if severe else "CLEAR" if response["complete"] else "BLOCKED"
    return dict(schema="game3d/art/v1", status=status, candidate=meta["candidate"], build=meta["build"],
                capture=meta["type"], motion=brief["motion"], files=files, response=response,
                record_sha256=fingerprint(root / "private.json"), human_approval=False,
                scope="Reviewer observations only. Independence declared, identity and sign-off unverified.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True, dest="action")
    prep = sub.add_parser("prepare")
    prep.add_argument("before", type=Path)
    prep.add_argument("candidate", type=Path)
    prep.add_argument("--clips", type=Path, nargs=2, metavar=("OLD_MP4", "NEW_MP4"))
    prep.add_argument("--author", required=True)
    prep.add_argument("--build", help="Required player ID for loose captures. Otherwise inferred.")
    prep.add_argument("--task", required=True)
    check = sub.add_parser("check")
    check.add_argument("run", type=Path)
    check.add_argument("--response", type=Path, required=True)
    for cmd in (prep, check):
        cmd.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.action == "prepare":
        return prepare(a)
    require(a.out.resolve().parent == a.run.resolve(), "Write the receipt beside private.json")
    result = evaluate(a.run, read(a.response))
    write(a.out, result)
    print(result["status"], a.out)
    return {"CLEAR": 0, "FAIL": 1, "BLOCKED": 2}[result["status"]]


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, IndexError, AttributeError,
            subprocess.SubprocessError, struct.error) as exc:
        print("BLOCKED", exc, file=sys.stderr)
        sys.exit(2)
