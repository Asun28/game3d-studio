"""Repository pre-tool filter. Inspect literal operations without executing their input."""
import json
import posixpath
import re
import shlex
import sys
from pathlib import Path

LOCKS = frozenset({"package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml",
                   "yarn.lock", "bun.lock", "bun.lockb", "packages-lock.json",
                   "cargo.lock", "poetry.lock", "pipfile.lock", "uv.lock", "composer.lock"})
WRITE = "Edit the source and use the reviewed generator for lock files or generated output."
GIT = "Use normal verification and a fast-forward push. Reconcile branch divergence first."
STOP = "Use the task owner's child-process handle, not a raw process termination command."
UNKNOWN = "Cannot classify this operation. Use a direct, explicit command or edit."
SHELL = {"bash", "sh", "zsh", "dash", "ksh", "pwsh", "powershell", "cmd"}
TERMINATE = {"kill", "killall", "pkill", "taskkill", "tskill", "killall5", "xkill", "skill", "pskill"}
PS_ALIASES = {"spps": "stop-process", "cpi": "copy-item", "mi": "move-item",
              "ri": "remove-item", "erase": "remove-item", "ren": "rename-item",
              "rni": "rename-item", "ni": "new-item", "clc": "clear-content",
              "sc": "set-content", "ac": "add-content"}
PS_WRITE = {"set-content", "add-content", "out-file", "tee-object", "copy-item",
            "move-item", "rename-item", "remove-item", "new-item", "clear-content"}
TOOLS = {"bash", "powershell", "exec_command", "run_command", "shell"}
EDITS = {"write", "edit", "multiedit", "edit_file", "write_file", "notebookedit"}
HEADER = re.compile(r"^\*\*\* (?:Add File|Delete File|Update File|Move to): (.+)$", re.M)


def protected(path):
    """Match complete path segments, including paths supplied by Windows clients."""
    norm = posixpath.normpath(path.replace("\\", "/").strip().casefold())
    parts = norm.split("/")
    return (parts[-1] in LOCKS or parts[-2:] == ["game3d", "lock.json"]
            or "generated" in parts)


def joined(cwd, path):
    """Keep a client drive root absolute even on a non-Windows test host."""
    path = path.replace("\\", "/")
    return path if re.match("[A-Za-z]:/", path) else posixpath.join(str(cwd).replace("\\", "/"), path)


def target(path, cwd):
    if not isinstance(path, str) or not path.strip() or "\x00" in path:
        return UNKNOWN
    full = joined(cwd, path)
    if protected(path) or protected(full):
        return WRITE
    # Resolve existing local aliases as an additional check. No file contents are read.
    if not full.startswith("//") and protected(str(Path(full).resolve())):
        return WRITE
    return ""


def git_guard(args, cwd):
    # Identify the subcommand before interpreting short options. Push -n is a dry run.
    skip = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env",
            "--super-prefix", "--exec-path"}
    hook_override = False
    while args and args[0].startswith("-"):
        arg = args.pop(0)
        if arg in skip and args:
            arg += args.pop(0)
        if arg.startswith("-C"):
            cwd = joined(cwd, arg[2:])
        hook_override |= "core.hookspath=" in arg.lower()
    if not args:
        return ""
    sub, *opts = args
    if sub in {"rm", "mv"}:
        switches = opts[:opts.index("--")] if "--" in opts else opts
        if ("--dry-run" in switches or (sub == "rm" and "--cached" in switches)
                or any(re.fullmatch("-[fqkrv]*n[fqkrv]*", v) for v in switches)):
            return ""
        return WRITE if any(target(v, cwd) for v in opts if not v.startswith("-")) else ""
    if sub not in {"push", "commit", "merge", "rebase", "am", "cherry-pick", "tag"}:
        return ""
    if hook_override:
        return GIT
    takes_value = {"--message", "--file", "--author", "--date", "--trailer",
                   "--reuse-message", "--reedit-message", "--fixup",
                   "--strategy", "--strategy-option", "--push-option", "--receive-pack",
                   "--repo", "--exec", "--upload-pack", "--config", "--cleanup"}
    if sub == "commit":
        takes_value.add("--squash")
    values = "mFCct" if sub == "commit" else "o" if sub == "push" else "m"
    flags, force, dry_run = True, False, False
    while opts:
        arg = opts.pop(0)
        if flags and arg == "--":
            flags = False
        elif flags and arg in takes_value:
            if opts:
                opts.pop(0)
        elif flags and arg.startswith("--"):
            flag = arg.split("=", 1)[0]
            if re.fullmatch("--no-ver(i(f(y)?)?)?", flag):
                return GIT
            if sub == "push":
                if flag in {"--dry-run", "--no-dry-run"}:
                    dry_run = flag == "--dry-run"
                force |= flag in {"--force", "--force-with-lease", "--mirror"}
        elif flags and arg.startswith("-"):
            for i, ch in enumerate(arg[1:], 1):
                if ch in values:
                    if i == len(arg)-1 and opts:
                        opts.pop(0)
                    break
                if ch == "n" and sub == "commit":
                    return GIT
                if sub == "push":
                    force |= ch == "f"
                    dry_run |= ch == "n"
        elif sub == "push" and arg.startswith("+"):
            force = True
    return GIT if force and not dry_run else ""


def ps_operation(name, words, cwd):
    """Keep parameter values separate from positional paths and switches."""
    values = {"-path", "-literalpath", "-filepath", "-destination", "-newname", "-name",
              "-encoding", "-value", "-itemtype", "-type", "-width", "-inputobject",
              "-filter", "-include", "-exclude", "-erroraction", "-stream", "-variable"}
    args, params, switches = [], {}, set()
    rest = iter(words)
    for word in rest:
        flag, sep, inline = word.partition(":")
        flag = flag.casefold()
        if flag in values:
            value = inline if sep and inline else next(rest, "")
            while value.endswith(",") and (more := next(rest, "")):
                value += more
            params[flag] = value
        elif flag.startswith("-"):
            switches.add(word.casefold())
        else:
            args.append(word)
    if switches & {"-?", "-whatif", "-whatif:$true"} and "-whatif:$false" not in switches:
        return ""
    if name == "stop-process":
        return STOP
    paths = [params[k] for k in ("-path", "-literalpath", "-filepath") if k in params]
    if name == "copy-item":
        paths = [params["-destination"]] if "-destination" in params else args[-1:]
    elif name in {"move-item", "rename-item"}:
        paths += args + [params[k] for k in ("-destination", "-newname") if k in params]
    elif name == "new-item":
        paths += args
        if "-name" in params:
            paths = [posixpath.join(p, params["-name"]) for p in paths or [""]]
    elif not paths:
        paths = args if name in {"remove-item", "clear-content"} else args[:1]
    # PowerShell accepts comma-separated paths. A quoted comma is part of a filename.
    for path in paths:
        parts = re.findall(r"""(?:[^'",]|'[^']*'|"[^"]*")+""", path) if "," in path else [path]
        for part in parts:
            if target(part.strip("'\""), cwd):
                return WRITE
    return ""


def literal_command(words, cwd, depth, dialect):
    while words:
        head = words.pop(0)
        name = head.replace("\\", "/").split("/")[-1].casefold().removesuffix(".exe")
        if dialect == "cmd" and name in {"call", "if", "start"}:
            if name == "if":
                if words and words[0].casefold() == "not":
                    words.pop(0)
                if words and words[0].casefold() == "exist":
                    del words[:2]
            if name == "start":
                while words and (not words[0] or words[0].startswith("/")):
                    if words.pop(0).casefold() == "/d" and words:
                        cwd = joined(cwd, words.pop(0))
            continue
        if re.match(r"^[A-Za-z_]\w*=", head) or name in {
                "command", "exec", "env", "sudo", "nohup", "builtin", "time", "then", "do", "if", "!"}:
            if name in {"command", "exec", "env", "sudo", "time"}:
                while words and words[0].startswith("-"):
                    if words.pop(0) in {"-u", "-g", "-C", "--user", "--group"} and words:
                        words.pop(0)
            continue
        break
    else:
        return ""
    if name == "git":
        return git_guard(words, cwd)
    if name in {"timeout", "gtimeout"}:
        while words and words[0].startswith("-"):
            if words.pop(0) in {"-k", "-s", "--kill-after", "--signal"} and words:
                words.pop(0)
        return literal_command(words[1:], cwd, depth+1, dialect) if depth < 5 else UNKNOWN
    if name in {"stop-process", "spps"} and words in (["--help"], ["/?"], ["--version"]):
        return ""
    if name == "kill" and (words[:1] in (["-0"], ["-l"], ["-L"], ["--list"])
                           or words[:2] in (["-s", "0"], ["--signal", "0"])):
        return ""
    name = PS_ALIASES.get(name, name)
    # Codex may label Windows PowerShell actions as Bash. Keep Git Bash escapes
    # intact and only infer these aliases when a PowerShell switch is present.
    ps_flags = {"-force", "-whatif", "-whatif:$true", "-literalpath", "-verbose", "-recurse", "-destination"}
    if dialect == "ps" or (sys.platform == "win32" and dialect == "sh" and "--" not in words
                           and any(v.casefold() in ps_flags for v in words)):
        name = {"cp": "copy-item", "copy": "copy-item", "mv": "move-item", "rm": "remove-item",
                "rd": "remove-item", "rmdir": "remove-item",
                "del": "remove-item", "tee": "tee-object", "kill": "stop-process"}.get(name, name)
    if name in PS_WRITE or name == "stop-process":
        return ps_operation(name, words, cwd)
    if name in TERMINATE:
        if words in (["--help"], ["/?"], ["--version"], ["-?"]):
            return ""
        return STOP
    if name in SHELL:
        for i, option in enumerate(words):
            if (option.casefold() in {"/c", "/k", "-command", "-c"} or
                    (name not in {"pwsh", "powershell", "cmd"} and re.fullmatch("-[a-z]*c[a-z]*", option))):
                if i+1 == len(words):
                    return UNKNOWN
                child = "ps" if name in {"pwsh", "powershell"} else "cmd" if name == "cmd" else "sh"
                return shell(" ".join(words[i+1:]), cwd, depth+1, child)
    if name in {"eval", "invoke-expression", "iex"}:
        return shell(" ".join(words), cwd, depth+1)
    if name == "xargs":
        while words and words[0].startswith("-"):
            if words.pop(0) in {"-n", "-I", "-P", "-L"} and words:
                words.pop(0)
        return literal_command(words, cwd, depth+1, dialect) if depth < 5 else UNKNOWN
    if name == "apply_patch":
        return patch_guard("\n".join(words), cwd)
    dests = []
    if name in {"cp", "copy", "install", "ln", "scp"}:
        if name == "copy":
            words = [w for w in words if w.casefold() not in {"/y", "/-y", "/v", "/b", "/a", "/z"}]
        dests = words[-1:]
        for i, opt in enumerate(words):
            if opt.startswith("--target-directory="):
                dests = [opt.split("=", 1)[1]]
            elif opt.lower() in {"-t", "--target-directory", "-destination"}:
                dests = words[i+1:i+2]
    elif name in {"xcopy", "robocopy"}:
        if any(w.casefold() in {"/l", "/?"} for w in words):
            return ""
        dests = [w for w in words if not w.startswith("/")][1:2]
    elif name in {"tee", "rm", "rd", "rmdir", "del", "unlink", "touch", "truncate", "mv", "move"}:
        dests = words
    elif name in {"sed", "perl"} and any(re.match(r"^(-[a-zA-Z]*i|--in-place)", a) for a in words):
        dests = words
    elif name == "dd":
        dests = [a[3:] for a in words if a.startswith("of=")]
    for value in dests:
        if value and not value.startswith("-") and target(value, cwd):
            return WRITE
    return ""


# Retain whether an operator or comment was quoted. Never interpolate input.
_SEPS = r"""[ \t\r]+|&>>?|>\||<>|>>?|<+|&&|\|\||[;&|()\n]"""
_OPS = r"""#[^\n]*|""" + _SEPS
_TOKEN = re.compile(_OPS + r"""|(?:[^ \t\r\n"'\\;&|<>()]|\\.|'[^']*'|"(?:[^"\\]|\\.)*")+""")
_WIN_TOKEN = re.compile(_OPS + r"""|(?:[^ \t\r\n"';&|<>()]|'[^']*'|"[^"]*")+""")
_CMD_TOKEN = re.compile(_SEPS + r"""|(?:[^ \t\r\n";&|<>()]|"[^"]*")+""")
_DOC = re.compile(r"""(?m)^([ \t]*cat[ \t]+[^\n]*?<<[ \t]*(['"])(\w+)\2[^\n]*)\n(?:.*\n)*?^\3[ \t]*$""")


def lex(text, dialect):
    pattern = {"cmd": _CMD_TOKEN, "ps": _WIN_TOKEN, "sh": _TOKEN}[dialect]
    pos = 0
    while pos < len(text):
        match = pattern.match(text, pos)
        if not match:
            raise ValueError("unbalanced quote")
        raw = match[0]
        pos = match.end()
        if raw[0] in " \t\r" or (raw[0] == "#" and dialect != "cmd"):
            continue
        if raw[0] in ";&|()<>\n":
            yield True, raw
        elif dialect == "cmd":
            yield False, raw.replace('"', "")
        else:
            lexer = shlex.shlex(raw, posix=True)
            lexer.whitespace_split = True
            lexer.commenters = ""
            if dialect == "ps":
                lexer.escape = ""
            value = lexer.get_token()
            # A quoted string such as '-WhatIf' can be the content being written.
            if raw != value and (value.casefold() in {"-?", "-whatif", "-whatif:$true"}
                                 or (dialect == "ps" and "," in value)):
                value = raw
            yield False, value


def shell(command, cwd, depth=0, dialect="sh"):
    if depth > 5 or not isinstance(command, str) or not command.strip() or "\x00" in command:
        return UNKNOWN
    # Make newline a command separator without losing quoted message strings.
    text = command.replace("\r\n", "\n")
    if dialect == "sh":
        if re.match(r"(?i)^\s*cmd(?:\.exe)?\s+/", text):
            dialect = "cmd"
        elif (re.search(r"[A-Za-z]:\\|(?:^|\s)\.?\.?\\\w", text)
              or (sys.platform == "win32" and re.search(r"""(?:^|[\s"'=])[\w.-]+\\\w|\x60\n""", text))):
            dialect = "ps"
    if dialect == "ps":
        text = text.replace("\x60\n", "")
    elif dialect == "sh":
        text = text.replace("\\\n", "")
    if re.match(r"^\s*apply_patch\s+<<", text):
        first, end, tail = text.partition("*** End Patch")
        reason = patch_guard(first, cwd)
        if reason or not end:
            return reason or UNKNOWN
        return shell(tail, cwd, depth+1, dialect) if tail.strip() else ""
    # Only a quoted cat delimiter is inert. Inspect redirections and following commands.
    if "<<" in text:
        text = _DOC.sub(r"\1", text)
    words, stack = [], []
    tokens = lex(text, dialect)
    for operator, token in tokens:
        if operator and token[0] in ";&|()\n" and token not in {"&>", "&>>"}:
            result = literal_command(words.copy(), cwd, depth, dialect)
            if result:
                return result
            head = words[0].casefold() if words else ""
            if head in {"popd", "pop-location"} and stack:
                cwd = stack.pop()
            elif head in {"cd", "chdir", "set-location", "sl", "pushd", "push-location"} and len(words) > 1:
                if head in {"pushd", "push-location"}:
                    stack.append(cwd)
                path = next((w for w in words[1:] if not w.startswith("-") and w.casefold() != "/d"), "")
                cwd = joined(cwd, path)
            words.clear()
        elif operator and token in {">", ">>", ">|", "&>", "&>>", "<>"}:
            result = target(next(tokens, (False, ""))[1], cwd)
            if result:
                return result
        else:
            words.append(token)
    return literal_command(words, cwd, depth, dialect)


def patch_guard(patch, cwd):
    if not isinstance(patch, str):
        return UNKNOWN
    names = HEADER.findall(patch)
    if not names:
        return UNKNOWN
    return next((reason for p in names if (reason := target(p.strip(), cwd))), "")


def decide(tool_name, tool_input, cwd="."):
    if not isinstance(tool_name, str) or not isinstance(tool_input, dict):
        return UNKNOWN
    name = tool_name.casefold()
    if name in TOOLS:
        command = tool_input.get("command", tool_input.get("CommandLine", tool_input.get("cmd")))
        try:
            workdir = tool_input.get("Cwd" if name == "run_command" else "workdir")
            if isinstance(workdir, str) and workdir.strip() and "\x00" not in workdir:
                cwd = joined(cwd, workdir)
            ps = name == "powershell" or (sys.platform == "win32" and name != "bash")
            return shell(command, cwd, dialect="ps" if ps else "sh")
        except (ValueError, RuntimeError, OSError):
            return UNKNOWN
    if name == "apply_patch":
        return patch_guard(tool_input.get("command", tool_input.get("patch", tool_input.get("input"))), cwd)
    if name in EDITS:
        fields = ("file_path", "Path", "path", "notebook_path")
        return target(next((tool_input[k] for k in fields if k in tool_input), None), cwd)
    if name == "manage_task" and tool_input.get("Action") == "kill":
        return STOP
    return ""


def main():
    google = "--antigravity" in sys.argv
    reason = UNKNOWN
    try:
        data = sys.stdin.buffer.read(2_000_001)
        if len(data) <= 2_000_000:
            event = json.loads(data)
            if google:
                call = event["toolCall"]
                tool, args = call["name"], call["args"]
            else:
                tool, args = event["tool_name"], event["tool_input"]
            reason = decide(tool, args, event.get("cwd", "."))
    except (ValueError, TypeError, KeyError, OSError, RuntimeError, AttributeError):
        pass
    # Abstain on a safe event. Never grant permission or echo the command.
    result = {}
    if reason:
        result = ({"decision": "deny", "reason": reason} if google else
                  {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                    "permissionDecision": "deny", "permissionDecisionReason": reason}})
    print(json.dumps(result))


if __name__ == "__main__":
    main()
