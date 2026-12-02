"""Drive server.py over its real STDIO transport, the way an MCP client does.

Standard library only:  python -m unittest -v
"""
import json
import os
import subprocess
import sys
import unittest

SERVER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server.py")


def run(*messages, env=None, raw_lines=()):
    """Send messages (and optional raw lines) to a fresh server; return (responses, returncode, stderr)."""
    lines = list(raw_lines) + [json.dumps(m) for m in messages]
    proc = subprocess.run(
        [sys.executable, SERVER],
        input="\n".join(lines) + "\n",
        capture_output=True,
        text=True,
        timeout=30,
        env={**os.environ, **(env or {})},
    )
    out = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    return out, proc.returncode, proc.stderr


def call(mid, name, arguments=None, progress_token=None):
    params = {"name": name, "arguments": arguments or {}}
    if progress_token is not None:
        params["_meta"] = {"progressToken": progress_token}
    return {"jsonrpc": "2.0", "id": mid, "method": "tools/call", "params": params}


class ServerTest(unittest.TestCase):
    def test_initialize_negotiates_a_supported_version(self):
        out, code, _ = run(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}},
            {"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"protocolVersion": "1999-01-01"}},
        )
        self.assertEqual(code, 0)
        self.assertEqual(out[0]["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(out[1]["result"]["protocolVersion"], "2025-06-18")
        self.assertIn("tools", out[0]["result"]["capabilities"])

    def test_tools_list_has_schemas_and_read_only_hints(self):
        out, _, _ = run({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        tools = {t["name"]: t for t in out[0]["result"]["tools"]}
        self.assertEqual(set(tools), {"echo", "add", "now", "env", "slow", "fail", "crash"})
        self.assertTrue(tools["echo"]["annotations"]["readOnlyHint"])
        self.assertFalse(tools["crash"]["annotations"]["readOnlyHint"])
        self.assertEqual(tools["add"]["inputSchema"]["required"], ["a", "b"])

    def test_simple_tools(self):
        out, _, _ = run(call(1, "echo", {"text": "hi"}), call(2, "add", {"a": 2, "b": 3.5}),
                        call(3, "env", {"name": "SAMPLE_VALUE"}), call(4, "env", {"name": "NOT_SET_ANYWHERE_X"}),
                        env={"SAMPLE_VALUE": "visible"})
        texts = [m["result"]["content"][0]["text"] for m in out]
        self.assertEqual(texts, ["hi", "5.5", "visible", "<unset>"])

    def test_slow_sends_progress_before_the_answer(self):
        out, _, _ = run(call(1, "slow", {"seconds": 2}, progress_token="p1"))
        progress = [m for m in out if m.get("method") == "notifications/progress"]
        self.assertEqual([p["params"]["progress"] for p in progress], [1, 2])
        self.assertEqual(progress[0]["params"]["progressToken"], "p1")
        self.assertEqual(out[-1]["id"], 1)

    def test_fail_is_a_tool_error_not_a_protocol_error(self):
        out, _, _ = run(call(1, "fail"))
        self.assertTrue(out[0]["result"]["isError"])

    def test_unknown_tool_and_method_are_json_rpc_errors(self):
        out, _, _ = run(call(1, "nope"), {"jsonrpc": "2.0", "id": 2, "method": "resources/list"})
        self.assertEqual(out[0]["error"]["code"], -32602)
        self.assertEqual(out[1]["error"]["code"], -32601)

    def test_notifications_and_bad_lines_get_no_answer(self):
        out, _, err = run({"jsonrpc": "2.0", "method": "notifications/initialized"},
                          {"jsonrpc": "2.0", "id": 1, "method": "ping"}, raw_lines=["not json"])
        self.assertEqual(out, [{"jsonrpc": "2.0", "id": 1, "result": {}}])
        self.assertIn("isn't JSON", err)

    def test_crash_exits_with_a_message_on_stderr(self):
        _, code, err = run(call(1, "crash"))
        self.assertEqual(code, 3)
        self.assertIn("crashing on purpose", err)


if __name__ == "__main__":
    unittest.main()
