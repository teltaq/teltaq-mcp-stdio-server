"""A minimal MCP server over STDIO: a starter for local MCP servers in Teltaq for desktop.

No dependencies: the Python standard library only, so it runs with any Python 3.10+. It speaks
newline-delimited JSON-RPC on stdin / stdout, the MCP STDIO transport, and logs to stderr only.
To make it yours, replace the tools in TOOLS and call(), and keep the loop in main() as it is.

Tools:
  echo(text)            returns the text (a read-only tool)
  add(a, b)             adds two numbers
  now()                 the current UTC time
  env(name)             the value of an environment variable the server got, or "<unset>"
                        (shows which variables Teltaq passes: try a secret)
  slow(seconds)         waits, sending progress notifications, then answers (try Stop)
  fail()                answers with a tool error (isError)
  crash()               exits at once (Teltaq reports the crash and never resends the call)

Run it by hand to see the protocol:
  echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | python3 server.py

In Teltaq for desktop: MCP servers → Local → Add local server → Python → A script file, then this file.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone

PROTOCOL = "2025-06-18"
SUPPORTED = ["2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"]


def log(*parts):
    print("[mcp-stdio-sample]", *parts, file=sys.stderr, flush=True)


def send(message):
    sys.stdout.write(json.dumps(message) + "\n")
    sys.stdout.flush()


def tool(name, description, properties=None, required=None, read_only=False):
    schema = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = required
    return {"name": name, "description": description, "inputSchema": schema, "annotations": {"readOnlyHint": read_only}}


TOOLS = [
    tool("echo", "Return the text you send.", {"text": {"type": "string"}}, ["text"], read_only=True),
    tool("add", "Add two numbers.", {"a": {"type": "number"}, "b": {"type": "number"}}, ["a", "b"], read_only=True),
    tool("now", "The current time in UTC.", read_only=True),
    tool("env", "The value of one environment variable this server can see.", {"name": {"type": "string"}}, ["name"], read_only=True),
    tool("slow", "Wait a few seconds, reporting progress, then answer.", {"seconds": {"type": "integer", "minimum": 1, "maximum": 30}}),
    tool("fail", "Answer with a tool error."),
    tool("crash", "Exit at once (to see how Teltaq reports a crash)."),
]


def text(value, is_error=False):
    return {"content": [{"type": "text", "text": str(value)}], "isError": is_error}


def call(name, args, progress_token):
    if name == "echo":
        return text(args.get("text", ""))
    if name == "add":
        return text(float(args.get("a", 0)) + float(args.get("b", 0)))
    if name == "now":
        return text(datetime.now(timezone.utc).isoformat())
    if name == "env":
        return text(os.environ.get(str(args.get("name", "")), "<unset>"))
    if name == "slow":
        seconds = max(1, min(30, int(args.get("seconds", 3))))
        for i in range(seconds):
            if progress_token is not None:
                send({"jsonrpc": "2.0", "method": "notifications/progress",
                      "params": {"progressToken": progress_token, "progress": i + 1, "total": seconds,
                                 "message": f"{i + 1} of {seconds} seconds"}})
            time.sleep(1)
        return text(f"Waited {seconds} seconds.")
    if name == "fail":
        return text("Something the tool couldn't do.", is_error=True)
    if name == "crash":
        log("crashing on purpose")
        sys.exit(3)
    return None


def main():
    log("started; pid", os.getpid())
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            log("ignored a line that isn't JSON")
            continue
        method, mid, params = msg.get("method"), msg.get("id"), msg.get("params") or {}
        if mid is None:
            continue  # a notification (initialized, cancelled …)
        if method == "initialize":
            asked = params.get("protocolVersion", PROTOCOL)
            version = asked if asked in SUPPORTED else PROTOCOL
            send({"jsonrpc": "2.0", "id": mid, "result": {
                "protocolVersion": version,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "teltaq-stdio-sample", "version": "1.0.0"},
                "instructions": "A sample server for trying local MCP servers in Teltaq for desktop.",
            }})
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}})
        elif method == "tools/call":
            token = (params.get("_meta") or {}).get("progressToken")
            result = call(params.get("name"), params.get("arguments") or {}, token)
            if result is None:
                send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "Unknown tool"}})
            else:
                send({"jsonrpc": "2.0", "id": mid, "result": result})
        elif method == "ping":
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        else:
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}})
    log("stdin closed; exiting")


if __name__ == "__main__":
    main()
