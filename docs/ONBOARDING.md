# Onboarding Guide

Get the (experimental) Google Workspace MCP server running and connected to an AI client in about 10 minutes.

## 1. Prerequisites

| Tool | Why | Check |
| --- | --- | --- |
| Python 3.12+ | Runtime | `python --version` |
| [uv](https://docs.astral.sh/uv/) | Dependency management and runner | `uv --version` |
| [`gws` CLI](https://github.com/googleworkspace/cli) | All Google API calls go through it | `gws --version` |

## 2. Install

```bash
git clone https://github.com/sumedh908/google-workspace-mcp.git
cd google-workspace-mcp
uv sync
```

## 3. Authenticate `gws`

The server never handles credentials. Authenticate `gws` once on the machine that runs the server:

```bash
gws auth login
```

If `gws` is not on your `PATH` (common on Windows with npm installs), set `GWS_PATH` to the full binary path.

## 4. Verify the install

```bash
uv run python -m pytest -q        # 76 tests, all `gws` calls are mocked
uv run python -c "
import asyncio
from google_mcp.server import create_server
print([t.name for t in asyncio.run(create_server().list_tools())])
"                                  # should list 16 tools
```

## 5. Run the server

| Mode | Command | Use for |
| --- | --- | --- |
| stdio | `uv run google-mcp --transport stdio` | Claude Desktop, MCP CLI |
| SSE | `uv run google-mcp --transport sse --port 8080` | Remote/programmatic clients |
| HTTP | `uv run google-mcp --transport http --port 8080` | Streamable HTTP clients |

HTTP modes bind to `127.0.0.1:8000` by default. There is no authentication on the HTTP transports, so do not expose them on `0.0.0.0` on an untrusted network.

## 6. Connect Claude Desktop

Add to `claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`, Windows: `%APPDATA%\Claude\`):

```json
{
  "mcpServers": {
    "google-workspace": {
      "command": "uv",
      "args": ["run", "--directory", "/absolute/path/to/google-workspace-mcp", "google-mcp", "--transport", "stdio"]
    }
  }
}
```

On Windows use escaped backslashes or forward slashes in the path. Restart Claude Desktop, then try: *"List my 5 most recent unread emails."*

## 7. How it works

```
AI client -> FastMCP tool -> run_gws(args) -> gws subprocess -> Google API
```

- `src/google_mcp/runner.py` is the only place that spawns subprocesses.
- Each service (`gmail`, `calendar`, `drive`) has its own `tools.py` (FastMCP router) and `schemas.py`; `server.py` mounts all three without a namespace.
- Tools never raise; failures return `{"error", "stderr", "hint"}`.

## 8. Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `gws binary not found on PATH` | Install `gws` or set `GWS_PATH`. |
| Error with `hint` about `gws auth login` (exit code 2) | Credentials missing or expired; re-run `gws auth login`. |
| Exit code 1 | Google API error (bad ID, permissions, quota); see `stderr`. |
| Exit code 3 | Invalid arguments passed to `gws`. |
| Exit codes 4 / 5 | `gws` discovery or internal error; update `gws` and retry. |
| `gws timed out after 30.0s` | Large or slow request; retry with a narrower query. |
| Drive download/upload path rejected | `gws` only writes inside its working directory; set `GWS_WORKDIR`. |

## 9. Contributing

1. Read `AGENTS.md` (conventions, testing patterns) and `docs/gws-commands.md` (verified `gws` command surface).
2. Add a tool: write it in `<service>/tools.py` with `@router.tool()`, add a TypedDict in `schemas.py` if needed, follow the docstring standard in `CLAUDE.md`, and add tests (happy path, edge case, `GwsError` path). No `server.py` change is needed.
3. Tests mock at the `run_gws` boundary: `uv run python -m pytest`.

## 10. License

[Unlicense](../LICENSE): public domain, free for any use, no warranty.
