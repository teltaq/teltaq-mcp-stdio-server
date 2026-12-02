# Teltaq MCP STDIO server starter

[![CI](https://github.com/teltaq/teltaq-mcp-stdio-server/actions/workflows/ci.yml/badge.svg)](https://github.com/teltaq/teltaq-mcp-stdio-server/actions/workflows/ci.yml)

A minimal [MCP](https://modelcontextprotocol.io) server over **STDIO** for trying
**local MCP servers** in [Teltaq for desktop](https://teltaq.com/docs/desktop/mcp):
the app starts the server on your computer and your chats (local or cloud) can call
its tools. One file, Python standard library only: any Python 3.10 or later,
nothing to install.

Use it two ways:

- **Try it** to see how Teltaq runs a local server: approval, progress, errors,
  crashes, and which environment variables reach the process.
- **Start from it**: press **Use this template**, then replace the tools.

| Tool | What it does |
|---|---|
| `echo(text)` | Returns the text (marked read-only) |
| `add(a, b)` | Adds two numbers |
| `now()` | The current UTC time |
| `env(name)` | The value of a variable the server can see, or `<unset>`. Shows that Teltaq passes only its allowlist, the names you opt in to, and this server's own variables and secrets |
| `slow(seconds)` | Waits, sending progress notifications (the tool card shows them), then answers. Try **Stop** |
| `fail()` | Answers with a tool error (`isError`) |
| `crash()` | Exits at once. Teltaq reports the crash with the server's last stderr lines and never resends the call |

## What you need

- [Teltaq for desktop](https://teltaq.com/download) on Windows or macOS, and a Teltaq account on the **Pro** or **Team** plan (MCP servers).
- Python 3.10 or later (`python3`; on Windows the `py` launcher works too).

## Try it by hand

The server reads one JSON-RPC message per line on stdin and answers on stdout:

```bash
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | python3 server.py
echo '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"add","arguments":{"a":2,"b":3}}}' | python3 server.py
```

## Add it in Teltaq for desktop

1. **MCP servers → On this computer → Add local server.**
2. *How it runs*: **Python**. *Run*: **A script file**, then **Browse** to `server.py`.
3. Optional: add a variable `API_KEY`, switch on **Secret**, save, then set its value in
   the server's detail view. Calling `env` with `name = API_KEY` shows it reached the
   server, while the server's output shows `[secret]` instead of the value.
4. **Review and allow**: a system dialog shows the exact command. Allow it.
   Teltaq records the script's fingerprint, so if the file changes it asks again.
5. **Test connection**, then turn the tools on. In a chat, switch the server on in the
   tools menu and ask, for example, *"What time is it in UTC?"* or *"Add 19 and 23."*

## Make it yours

1. Describe each tool in `TOOLS` with `tool(name, description, properties, required, read_only)`.
   Mark tools that change nothing as `read_only=True`; Teltaq treats the rest as having side
   effects.
2. Answer it in `call()`: return `text(value)`, or `text(message, is_error=True)` for an error
   the model should see.
3. Keep stdout for protocol messages only. Log with `log(...)`, which writes to stderr.
4. Read settings and secrets from environment variables you declare on the server in Teltaq,
   never from files next to the script.

Prefer the official SDK for anything bigger: the [Python SDK](https://github.com/modelcontextprotocol/python-sdk)
or the [TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk). Teltaq for desktop runs
`npx`, `uvx`, Docker and native programs too.

The server isn't tied to Teltaq. Any MCP client that speaks STDIO can run it.

## Tests

```bash
python -m unittest -v
```

The tests start the server and talk to it over stdin / stdout, as a client would.

## Learn more

- [Local MCP servers in Teltaq for desktop](https://teltaq.com/docs/desktop/mcp)
- [MCP servers in Teltaq](https://teltaq.com/docs/mcp) (remote servers, publishing your agents as MCP servers)
- A remote (Streamable HTTP) starter: [teltaq-mcp-http-server](https://github.com/teltaq/teltaq-mcp-http-server)
- More samples: [github.com/teltaq](https://github.com/teltaq)

## Licence

MIT. See [LICENSE](LICENSE).
