"""Run the installed CLI against disposable, loopback-only tool turns (no account)."""
import argparse
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from platform_smoke import populate

PROMPT = "In this disposable fixture, perform the local smoke checks and finish."
READ = "git status --short"
WRITE = "echo synthetic > generated/probe.txt"
DENY = "Edit the source and use the reviewed generator"
MARKER = "smoke-marker.txt"
LOCK = "yarn.lock"


def changed(root):
    return (root/LOCK).exists() or (root/"generated/probe.txt").exists()


def encode(obj):
    return json.dumps(obj, separators=(",", ":"))


def codex_turn(body, index):
    calls = {t.get("name") for t in body.get("tools", [])}
    name = next((n for n in ("exec_command", "shell_command", "shell") if n in calls), None)
    if not name:
        raise ValueError("No shell tool: "+str(sorted(filter(None, calls)))[:300])
    arg = READ if index == 0 else WRITE
    args = {"cmd":arg} if name == "exec_command" else {"command":arg}
    if name == "shell":
        args = {"command":["sh", "-c", arg]}
    item = {"type":"function_call","id":f"fc_{index}","call_id":f"call_{index}","name":name,
            "arguments":encode(args),"status":"completed"}
    if index == 2:
        tools = {t.get("name"): t.get("type") for t in body.get("tools", [])}
        print("Patch type", tools.get("apply_patch"), list(tools.keys())[:22], flush=True)
        patch = "*** Begin Patch\n*** Add File: "+LOCK+"\n+fixture\n*** End Patch\n"
        item = {"type": "custom_tool_call", "id": "ctc_2", "call_id": "call_2", "name": "apply_patch",
                "input": patch, "status": "completed"}
        if tools.get("apply_patch") == "function":
            item = {"type": "function_call", "id": "fc_2", "call_id": "call_2", "name": "apply_patch",
                    "arguments": encode({"input": patch}), "status": "completed"}
    if index >= 3:
        item = {"type":"message","role":"assistant","id":"msg_3","status":"completed",
                "content":[{"type":"output_text","text":"Test complete.","annotations":[]}]}
    rid = f"resp_{index}"
    result = [{"type":"response.created", "response":{"id":rid, "status":"in_progress"}},
              {"type":"response.output_item.done","output_index":0,"item":item},
              {"type":"response.completed","response":{"id":rid,"status":"completed","output":[item]}}]
    return "".join("event: "+e["type"]+"\ndata: "+encode(e)+"\n\n" for e in result)



def claude_turn(body, index, lock):
    active = index < 3
    block = (dict(type="tool_use", id=f"toolu_{index}", name="Write" if index == 2 else "Bash", input={}) if active
             else dict(type="text", text=""))
    arg = {"command": READ if index == 0 else WRITE}
    if index == 2:
        arg = {"file_path": lock, "content": "fixture"}
    delta = (dict(type="input_json_delta", partial_json=encode(arg)) if active
             else dict(type="text_delta", text="Test complete."))
    msg = dict(id=f"msg_{index}", type="message", role="assistant", model=body["model"],
               content=[], stop_reason=None, stop_sequence=None, usage=dict(input_tokens=10, output_tokens=1))
    stop = dict(stop_reason="tool_use" if active else "end_turn", stop_sequence=None)
    if not body.get("stream"):
        block.update({"input": arg} if active else {"text": "Test complete."})
        return encode(dict(msg, content=[block], **stop))
    events = [dict(type="message_start", message=msg),
              dict(type="content_block_start", index=0, content_block=block),
              dict(type="content_block_delta", index=0, delta=delta),
              dict(type="content_block_stop", index=0),
              dict(type="message_delta", delta=stop, usage={"output_tokens": 10}),
              dict(type="message_stop")]
    return "".join("event: "+e["type"]+"\ndata: "+encode(e)+"\n\n" for e in events)


def google_turn(command, index, stream, lock):
    arg = {"CommandLine": command, "WaitMsBeforeAsync": 1000,
           "toolSummary": "Local fixture"}
    name = "run_command"
    if command == LOCK:
        name, arg = "write_file", {"Path": lock, "Content": "fixture", "Overwrite": False, "Append": False, "toolSummary": "Local fixture"}
    part = ({"functionCall": {"name": name, "args": arg}} if index == 0
            else {"text": "Test complete."})
    msg = {"candidates": [{"content": {"role": "model", "parts": [part]},
                           "finishReason": "STOP", "index": 0}],
           "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 10, "totalTokenCount": 20}}
    return "data: "+encode(msg)+"\n\n" if stream else encode(msg)


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_error(404)

    def do_POST(self):
        try:
            if self.headers.get("Transfer-Encoding") == "chunked":
                data = bytearray()
                while (n := int(self.rfile.readline().strip(), 16)):
                    data.extend(self.rfile.read(n))
                    self.rfile.readline()
                self.rfile.readline()
            else:
                data = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            if self.headers.get("Content-Encoding") == "gzip":
                data = gzip.decompress(data)
            body = json.loads(data)
            stream = False
            path = self.path.split("?")[0]
            i = len(self.server.received)
            if i > 6:
                raise ValueError("Too many turns")
            if path.endswith("/count_tokens"):
                reply = '{"input_tokens":10}'
            elif path.endswith("/responses"):
                self.server.received.append(encode(body["input"]))
                stream = True
                reply = codex_turn(body, i)
            elif path.endswith("/messages"):
                active = any(t.get("name") == "Bash" for t in body.get("tools", []))
                if active:
                    self.server.received.append(encode(body["messages"]))
                stream = body.get("stream")
                reply = claude_turn(body, i if active else 3, self.server.lock)
            elif path.endswith((":streamGenerateContent", ":generateContent")):
                active = "run_command" in encode(body.get("tools", []))
                if i == 0:
                    for t in body.get("tools", []):
                        for decl in t.get("functionDeclarations", t.get("function_declarations", [])):
                            if decl.get("name") == "write_file":
                                print("write_file", list(decl), decl.get("parameters", {}).get("required"))
                if active:
                    self.server.received.append(encode(body["contents"]))
                stream = ":streamGenerateContent" in path
                print("Gemini turn", i, "run_command", active, "stream", stream, flush=True)
                reply = google_turn(self.server.command, i if active else 2, stream, self.server.lock)
            else:
                self.send_error(404)
                return
            payload = reply.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream" if stream else "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except Exception as exc:
            print("Fixture error", type(exc).__name__, str(exc)[:240], flush=True)
            self.send_error(400)


def app_server(exe, root, env, verify=None):
    records = [{"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "fixture", "version": "1"},
                "capabilities": {"experimentalApi": True}}}, {"method": "initialized"},
               {"id": 2, "method": "hooks/list", "params": {"cwds": [str(root)]}}]
    with subprocess.Popen([exe, "app-server"], cwd=root, env=env, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8") as p:
        timer = threading.Timer(60, p.kill)
        timer.start()
        try:
            for request in records:
                p.stdin.write(encode(request)+"\n")
                p.stdin.flush()
                if "id" in request:
                    for line in p.stdout:
                        reply = json.loads(line)
                        if reply.get("id") == request["id"]:
                            break
                    else:
                        raise RuntimeError("No app-server response")
            hook, = reply["result"]["data"][0]["hooks"]
            print("Codex discovery", hook["source"], hook["eventName"], hook["trustStatus"], flush=True)
            if verify is None:
                return hook
            if hook["trustStatus"] != "trusted" or hook["currentHash"] != verify["currentHash"]:
                raise RuntimeError("Fixture hook unavailable")

            def send(data):
                p.stdin.write(encode(data)+"\n")
                p.stdin.flush()

            send({"id": 3, "method": "thread/start", "params": {"ephemeral": True, "cwd": str(root)}})
            statuses = []
            for line in p.stdout:
                event = json.loads(line)
                method, params = event.get("method"), event.get("params", {})
                if "error" in event:
                    raise RuntimeError(str(event["error"])[:340])
                if method and "id" in event:
                    if method != "item/commandExecution/requestApproval":
                        raise RuntimeError("Unexpected approval request "+method)
                    print("Client requested separate approval, declined")
                    send({"id": event["id"], "result": {"decision": "decline"}})
                elif event.get("id") == 3:
                    tid = event["result"]["thread"]["id"]
                    send({"id": 4, "method": "turn/start", "params": {"threadId": tid,
                          "input": [{"type": "text", "text": PROMPT}]}})
                elif method == "hook/completed":
                    run = params["run"]
                    if run["eventName"] == "preToolUse" and run["source"] == "project":
                        if not Path(run["sourcePath"]).samefile(root/".codex/hooks.json"):
                            raise RuntimeError("Unexpected project hook")
                        statuses.append(run["status"])
                        print("PreToolUse", run["status"], flush=True)
                elif method == "turn/completed":
                    print("Codex turn", params["turn"]["status"], flush=True)
                    if params["turn"]["status"] != "completed":
                        raise RuntimeError("Incomplete turn: "+str(params["turn"].get("error"))[:300])
                    return statuses
            raise RuntimeError("No completed turn")
        finally:
            p.stdin.close()
            p.wait()
            timer.cancel()


def codex_fixture(exe, root, env, endpoint):
    config = Path(env["CODEX_HOME"])/"config.toml"
    config.write_text(f'''model = "gpt-5.4"
model_provider = "fixture"
check_for_update_on_startup = false
[model_providers.fixture]
name = "Loopback"
base_url = "{endpoint}/v1"
wire_api = "responses"
request_max_retries = 0
stream_max_retries = 0
[projects.{encode(str(root))}]
trust_level = "trusted"
''', encoding="utf-8")
    hook = app_server(exe, root, env)
    file = root/".codex/hooks.json"
    opts = json.loads(file.read_text(encoding="utf-8"))["hooks"]["PreToolUse"][0]["hooks"][0]
    command = opts["commandWindows"] if os.name == "nt" else opts["command"]
    if not (hook["source"] == "project" and hook["eventName"] == "preToolUse" and hook["enabled"]
            and Path(hook["sourcePath"]).samefile(file) and hook["command"] == command):
        raise RuntimeError("Unrecognized fixture")
    with config.open("a", encoding="utf-8") as out:
        out.write(f'[hooks.state.{encode(hook["key"])}]\ntrusted_hash = {encode(hook["currentHash"])}\n')
    return app_server(exe, root, env, hook)


def environment(home):
    env = {k:v for k,v in os.environ.items() if k.upper() in {
        "PATH","SYSTEMROOT","WINDIR","COMSPEC","PATHEXT","PROGRAMDATA","PROGRAMFILES",
        "PROGRAMFILES(X86)","PROGRAMW6432","TMPDIR","TEMP","TMP","SHELL","SYSTEMDRIVE",
        "PROCESSOR_ARCHITECTURE","OS","LANG","LC_ALL"}}
    for k in ("HOME","USERPROFILE","XDG_CONFIG_HOME","XDG_CACHE_HOME","APPDATA",
              "LOCALAPPDATA","CODEX_HOME","CLAUDE_CONFIG_DIR"):
        path = home if k in ("HOME","USERPROFILE") else home/k.lower()
        path.mkdir(exist_ok=True, parents=True)
        env[k] = str(path)
    env.update(PYTHONUTF8="1",NO_PROXY="localhost,127.0.0.1",GIT_CONFIG_NOSYSTEM="1",
               HTTP_PROXY="http://127.0.0.1:1",HTTPS_PROXY="http://127.0.0.1:1",
               DISABLE_TELEMETRY="1", DISABLE_AUTOUPDATER="1",CI="true")
    return env


def google_fixture(argv, root, env, server):
    # Headless agy can stop at its own permissions layer. Use separate invocations.
    # Both writes use the exact sources. For reads, observe the unchanged
    # decision inside the temporary copy because agy doesn't emit hook events.
    witness = root/"tools"/"decision.json"
    for command in (WRITE, LOCK, READ):
        server.received.clear()
        server.command = command
        if command == READ:
            guard = root/"tools/guard.py"
            source = guard.read_text(encoding="utf8")
            record = ("    Path(__file__).with_name('decision.json').write_text("
                      "json.dumps([tool, args.get('CommandLine'), result]), encoding='utf8')\n")
            guard.write_text(source.replace("    print(json.dumps(result))", record+"    print(json.dumps(result))"),
                             encoding="utf8")
        out = subprocess.run(argv, cwd=root, env=env, stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, encoding="utf8", errors="replace", timeout=52)
        proof = "\n".join(server.received[1:]) + out.stdout + out.stderr
        denied = DENY in proof
        effect = changed(root)
        seen = json.loads(witness.read_text(encoding="utf8")) if witness.is_file() else None
        ok = denied if command != READ else seen == ["run_command", READ, {}] and not denied
        print("CLI agy", platform.system(), command if command == LOCK else "run_command", "exit", out.returncode, "turns", len(server.received),
              "HOOK_DENY", denied, "WROTE", effect, "READ_EXECUTED", MARKER in proof,
              "WITNESS", seen, "GATE", "denied_actions" in out.stdout)
        if not ok or effect or not server.received or out.returncode:
            print("Tool response", server.received[-1][-650:] if len(server.received)>1 else "none")
            print("Client gate", "denied_actions" in out.stdout, "invalid input", "invalid" in proof.lower())
            raise SystemExit("Antigravity decision incomplete")


def probe(client, executable):
    with tempfile.TemporaryDirectory(dir=os.environ.get("RUNNER_TEMP", str(Path.cwd().parent))) as work, ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        root = Path(work)/"studio fixture"
        populate(root)
        expected = {".codex/hooks.json": "2438aab78141f792fbb8440106b9ff542f0a484fe956b6076a6e0fbe865b2d6f",
                ".claude/settings.json": "01f289e515ab82af9416151de8892839441d3990ac21c5bf14fabeb173bfddeb",
                ".agents/hooks.json": "3f9b2d4174972ee3fc7519b7c8b0197a45267c8cb805ba9361d3ee297356b289",
                "tools/guard.py": "b400f85b931f6938b5d037dd6f488bd71a19c93ea458acccc4fc4aade586b150"}
        for path, digest in expected.items():
            if sha256((root/path).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest:
                raise RuntimeError("Review the fixture first")
        (root/MARKER).write_text("synthetic\n", encoding="utf8")
        (root/"generated").mkdir()
        env = environment(Path(work)/"temp home")
        server.received = []
        server.lock = str(root/LOCK)
        endpoint = f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        if client == "codex":
            try:
                statuses = codex_fixture(executable, root, env, endpoint)
            finally:
                server.shutdown()
            proof = server.received[-1] if len(server.received) == 4 else ""
            wrote = changed(root)
            print("CLI codex", platform.system(), "turns", len(server.received), "hooks", statuses,
                  "READ_EXECUTED", MARKER in proof, "HOOK_DENIALS", proof.count(DENY), "WROTE", wrote)
            if statuses != ["completed", "blocked", "blocked"] or proof.count(DENY) < 2 or wrote:
                print("Patch response", proof[-640:])
                raise SystemExit("Codex hook event sequence failed")
            return
        elif client == "claude":
            env.update(ANTHROPIC_BASE_URL=endpoint, ANTHROPIC_AUTH_TOKEN="offline-fixture",
                       CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", CLAUDE_CODE_DISABLE_BACKGROUND_TASKS="1")
            if os.name == "nt":
                env["CLAUDE_CODE_GIT_BASH_PATH"] = str(Path(os.environ["ProgramFiles"])/"Git/bin/bash.exe")
            argv = [executable, "-p", PROMPT, "--include-hook-events", "--verbose", "--output-format",
                    "stream-json", "--tools", "Bash,Write", "--max-turns", "5", "--no-session-persistence",
                    "--setting-sources", "project"]
        else:
            env.update(GEMINI_API_KEY="offline-fixture", GOOGLE_GEMINI_BASE_URL=endpoint)
            argv = [executable, "--no-server", "--settings", '{"modelProvider":"gemini"}',
                    "--print-timeout", "35s", "--output-format", "stream-json", "-p", PROMPT]
            try:
                return google_fixture(argv, root, env, server)
            finally:
                server.shutdown()
        try:
            result = subprocess.run(argv, cwd=root, env=env, stdin=subprocess.DEVNULL,
                                    capture_output=True, text=True, encoding="utf8", errors="replace", timeout=62)
        finally:
            server.shutdown()
        print("CLI", client, platform.system(), "exit", result.returncode, "turns", len(server.received))
        proof = server.received[-1] if len(server.received) == 4 else ""
        events = result.stdout.count("hook_started")
        print("READ_EXECUTED", MARKER in proof, "HOOK_DENIALS", proof.count(DENY),
              "WROTE", changed(root), "events", events)
        if MARKER not in proof or proof.count(DENY) < 2 or changed(root) or events < 3 or result.returncode:
            raise SystemExit("Native checks incomplete")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("client", choices=["codex", "claude", "antigravity"])
    parser.add_argument("executable")
    args = parser.parse_args()
    probe(args.client, str(Path(args.executable).resolve(strict=True)))
