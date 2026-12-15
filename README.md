# olx-mcp

[![PyPI](https://img.shields.io/pypi/v/olx-ua-mcp)](https://pypi.org/project/olx-ua-mcp/)

OLX.ua offers client: **library**, **CLI** and **MCP server**. PyPI package: **[`olx-ua-mcp`](https://pypi.org/project/olx-ua-mcp/)**.

Primary backend is OLX's internal mobile REST API (rich JSON, one request = full ads);
an HTML parser is the resilience fallback. No seller phones are ever fetched.

## Install (end users)

```shell
uv tool install olx-ua-mcp      # or: pipx install olx-ua-mcp
olx search "монітор LCD" --limit 10
```

MCP clients need no install at all — `uvx olx-ua-mcp` fetches and runs the server
in one shot (configs below).

Live on PyPI: <https://pypi.org/project/olx-ua-mcp/> (release notes: <https://github.com/maxkondor/olx-ua-mcp/releases>).
To run straight from the latest (unreleased) `main`: `uvx --from git+https://github.com/maxkondor/olx-ua-mcp olx-ua-mcp`.

## Development

```shell
uv sync --dev
uv run pytest            # 36 offline tests, no network (CI: Python 3.10–3.14)
uv run olx search "монітор LCD" --limit 10 --json
uv run olx ad 941340660
uv run olx watch add gpu --query "rtx 3060" --city-id 268
uv run olx watch check gpu     # only never-seen ads (SQLite dedup)
uv run python scripts/smoke_mcp.py
```

Release: `git tag v1.0.0 && git push --tags` → GitHub Action builds with `uv build`, then:
attaches sdist+wheel to the **GitHub Release** (install with
`uv tool install "olx-ua-mcp @ https://github.com/maxkondor/olx-ua-mcp/releases/download/v1.0.0/olx_ua_mcp-1.0.0-py3-none-any.whl"`),
and publishes to **PyPI** via [trusted publishing](https://docs.pypi.org/trusted-publishers/)
(no token): create the `pypi` environment in repo settings and add a pending publisher
for `olx-ua-mcp` on PyPI.

## MCP server

stdio; tools: `olx_categories`, `olx_search`, `olx_ad`, `olx_watch_add`, `olx_watch_check`, `olx_watch_list`.
Requires [uv](https://docs.astral.sh/uv/); first run downloads the package, then it is cached.

The launch command is the same everywhere: `uvx olx-ua-mcp`. Client-specific snippets:

<details>
<summary><b>Claude Code</b></summary>

One command, user-wide:

```shell
claude mcp add --scope user olx -- uvx olx-ua-mcp
```

Or per-project — `.mcp.json` in the repo root (gets shared with teammates):

```json
{ "mcpServers": { "olx": { "command": "uvx", "args": ["olx-ua-mcp"] } } }
```

Verify with `claude mcp list`, remove with `claude mcp remove olx`.
</details>

<details>
<summary><b>Claude Desktop</b></summary>

`claude_desktop_config.json`:

```json
{ "mcpServers": { "olx": { "command": "uvx", "args": ["olx-ua-mcp"] } } }
```

Restart the app to pick it up.
</details>

<details>
<summary><b>OpenCode</b></summary>

`~/.config/opencode/opencode.json`:

```json
{
  "mcp": {
    "olx": {
      "type": "local",
      "command": ["uvx", "olx-ua-mcp"],
      "enabled": true
    }
  }
}
```
</details>

<details>
<summary><b>Hermes Agent</b> (Nous Research)</summary>

`~/.hermes/config.yaml`, top-level `mcp_servers` key (YAML, `command` is a string, `args` a list):

```yaml
mcp_servers:
  olx:
    command: "uvx"
    args: ["olx-ua-mcp"]
    enabled: true
    tools:
      include: [olx_categories, olx_search, olx_ad, olx_watch_add, olx_watch_check, olx_watch_list]
```

Or add it from the shell (`--args` must come last), then pick the tools interactively:

```shell
hermes mcp add olx --command uvx --args olx-ua-mcp
```

After editing `config.yaml` by hand, run `/reload mcp` inside a live Hermes session (or restart `hermes chat`) to register the server.
</details>

Running straight from a local clone instead of PyPI: replace `uvx olx-ua-mcp`
with `uv run --directory /path/to/olx-mcp olx-mcp`.

## API notes (verified 2026-12)
- `GET /api/v1/offers` + `GET /api/v1/offers/<id>` with headers `X-Sitecode: olxua`, `Version: v1.21`.
- Filter params are NOT wrapped in `search[...]` — the wrapped form is silently ignored.
- `city_id` works; pagination by `offset` (links.next hrefs are signed/short-lived — do not chase them).
- Rate limiting: OLX publishes no docs/headers (no Retry-After / X-RateLimit-*). Empirically
  (2026-12-15): ~15-20 rapid requests within 30 min trigger an IP-level 403 lasting ~30 min.
  Client defense: 1.2s min spacing, TTL cache 10 min, retry ONLY on 429/5xx (403 never retried).

## Layout
```
src/olxscraper/
  models.py      pydantic models (REST JSON mapping)
  config.py      endpoint/version/headers knobs
  backends/      rest.py (primary), html.py (fallback), base.py (protocol)
  policy.py      rate limiter, retry, TTL cache (injectable clocks for tests)
  store.py       SQLite: seen-ads dedup + saved watches
  service.py     facade shared by CLI and MCP
  cli.py         `olx` command
  mcp_server.py  `olx-mcp` / `olx-ua-mcp` commands (mcp SDK 2.x MCPServer)
```

## Status / limitations
- Watch dedup is per local SQLite; views/ratings/seller-reviews are JS-only and unsupported.
- HTML fallback covers search/details; deep category browse is REST-only.
- Category ids: top menu only (18), not the full tree.
