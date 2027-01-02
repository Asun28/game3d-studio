"""Run from a checkout. No installations, network access or personal configuration."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys

from guard import protected

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "docs/archive/game-visual-4.4.zh.md"
ORIGINAL = "1b677c7039af58fd2569c9f1caa76c935ff4b6e3978a14f3d7d7c1ea6c22fcc1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def local(root, path):
    dest = (root / path).resolve()
    require(dest.is_relative_to(root) and dest.is_file(), f"Missing or external path: {path}")
    return dest


def validate_map(root):
    body = (root / "AGENTS.md").read_text(encoding="utf-8")
    require(50 <= len(body.splitlines()) <= 100 and len(body.encode()) < 24000,
            "Keep AGENTS.md at 50–100 lines and below the smallest supported client cap.")
    require(not re.search(r"(?i)\$S\b|\$game3d-studio|gamecraft|(?:[A-Z]:[\\/]|~/|/home/|/Users/)", body),
            "Use portable repository paths. Keep private integrations out of the route map.")
    links = set(re.findall(r"[\x60 ]((?:scripts|docs|tools|references|agents|assets)/[\w./-]+|SKILL\.md)", body))
    for path in links:
        local(root, path)
    required = {"SKILL.md", "tools/check.py", "docs/maintenance.md", "docs/migration.md"}
    required.update(str(p.relative_to(root).as_posix()) for p in (root / "references").glob("*.md")
                    if not p.name.startswith("source-audit-"))
    require(required <= links, f"Restore navigation to {sorted(required - links)}")
    require(all(x in body for x in ("technology", "contact_sha256", "blind_play", "adopt", "授权")),
            "Keep card evidence triggers and the distinction between eligibility and approval.")
    require("tools/check.py --policy-only" in body, "Document the repository policy command.")
    return len(links)


def verify_migration(root):
    archive = local(root, ARCHIVE).read_bytes()
    require(sha256(archive).hexdigest() == ORIGINAL, "Restore the byte-exact 4.4 archive.")
    table = (root / "docs/migration.md").read_text(encoding="utf-8")
    cursor = 1
    for start, end, row in re.findall(r"^\| (\d+)–(\d+) \| ([^\n]+)", table, re.M):
        require(int(start) == cursor and int(end) >= cursor, f"Check coverage at old line {cursor}.")
        require(re.search(r"\]\(\.\./(?:SKILL\.md|references/[^)]+\.md)\)", row),
                f"Missing active destination for {start}.")
        cursor = int(end)+1
    require(cursor == len(archive.splitlines())+1, "Incomplete migration map.")
    docs = [root/"SKILL.md", *(root/"references").glob("*.md"),
            root/"docs/maintenance.md", root/"docs/migration.md"]
    for file in docs:
        for link in re.findall(r"\[[^\]\n]+\]\(([^)\n ]+)\)", file.read_text(encoding="utf-8")):
            if link.startswith(("https://", "http://", "mailto:")):
                continue
            relative, _, anchor = link.partition("#")
            target = local(root, file.parent / relative) if relative else file
            if anchor and target.suffix == ".md":
                heads = re.findall(r"^#+ (.+)$", target.read_text(encoding="utf-8"), re.M)
                require(anchor in {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in heads},
                        f"Broken section in {file.name}: {link}")
    active = "\n".join(d.read_text(encoding="utf-8") for d in docs
                       if d.parent.name != "docs" and not d.name.startswith("source-audit-"))
    tokens = r"(?:references|assets)/[\w.-]+|[\w-]+\.(?:py|cjs|mjs)\b|--[A-Za-z][\w-]*|\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b"
    wanted = set(re.findall(tokens, archive.decode()))
    missing = [word for word in wanted if word not in active]
    require(not missing, f"Review displaced identifiers: {sorted(missing)}")
    for key in ("IMPLEMENTED", "PRE_RENDERED", "APPROXIMATED", "UNVERIFIED", "UNSUPPORTED",
                "NOT_APPLICABLE", "human_approval", "quality-report.json", "RETEST", "NOISY",
                "BLOCKED", "P95", "--expect-revision", "blind_play", "contact_sha256"):
        require(key in active, f"Restore active documentation for {key}.")
    return len(wanted)


def tracked_outputs(root):
    if (root / ".git").exists():
        names = subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=root, timeout=15)
        paths = names.decode(errors="surrogateescape").split("\0")
        require("AGENTS.md" in paths, "Run from a complete checkout with a populated index.")
    else:
        paths = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    for p in paths:
        require(not (p and protected(p)), "New generated or lock file needs a reviewed reproduction check: "+p)


def run(root, argv, strict=False, timeout=300):
    # Only fixed arguments are passed to the child. Timeout cleanup owns this child alone.
    print("+", *argv, flush=True)
    child = subprocess.run(argv, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout, text=True, errors="replace")
    print(child.stdout, end="", flush=True)
    require(child.returncode == 0, f"Check failed with status {child.returncode}")
    if "unittest" in argv:
        require(re.search(r"Ran [1-9]\d* tests? in ", child.stdout), "No tests collected.")
        require(not strict or "skipped=" not in child.stdout, "Strict run requires all device probes.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy-only", action="store_true")
    parser.add_argument("--strict", action="store_true", help="Fail on any skipped integration probe.")
    opts = parser.parse_args()
    print("Navigation paths:", validate_map(ROOT), "Migration identifiers:", verify_migration(ROOT))
    tracked_outputs(ROOT)
    for folder in ("scripts", "tools"):
        for path in (ROOT/folder).rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            require(not any(isinstance(n, ast.Assert) for n in ast.walk(tree)),
                    f"Use explicit checks that survive -O in {path.name}.")
    py = [sys.executable, "-B"]
    run(ROOT, py + ["-m", "unittest", "discover", "-s", "tools", "-p", "test_*.py"], True)
    if opts.policy_only:
        return
    version = subprocess.check_output(["node", "--version"], text=True, timeout=10)
    require(int(version.strip().lstrip("v").split(".")[0]) >= 22, "Use existing Node.js 22+.")
    for path in sorted((ROOT / "scripts").rglob("*")):
        if path.suffix in (".mjs", ".cjs"):
            run(ROOT, ["node", "--check", str(path.relative_to(ROOT))])
    for mode in ([], ["-O"], ["-OO"]):
        run(ROOT, py + mode + ["-m", "unittest", "discover", "-s", "scripts", "-p", "test_*.py", "-v"],
            opts.strict, timeout=600)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, SyntaxError, subprocess.SubprocessError) as exc:
        sys.exit(f"CHECK FAILED: {exc}")
