# olx-mcp

OLX.ua offers client: **library**, **CLI** and **MCP server**.

Primary backend is OLX's internal mobile REST API (rich JSON, one request = full ads);
an HTML parser is the resilience fallback. No seller phones are ever fetched.

## Quick start

```shell
uv sync --dev
uv run pytest            # 35 offline tests, no network
uv run olx search "монітор LCD" --limit 10 --json
uv run olx ad 941340660
uv run olx watch add gpu --query "rtx 3060" --city-id 268
uv run olx watch check gpu     # only never-seen ads (SQLite dedup)
uv run python scripts/smoke_mcp.py
```

## MCP server

stdio; tools: `olx_categories`, `olx_search`, `olx_ad`, `olx_watch_add`, `olx_watch_check`, `olx_watch_list`.

OpenCode (`~/.config/opencode/opencode.json`):
```json
{
  "mcp": {
    "olx": {
      "type": "local",
      "command": ["uv", "run", "--directory", "/home/eslua/Projects/olx-mcp", "olx-mcp"],
      "enabled": true
    }
  }
}
```

Claude Desktop (`claude_desktop_config.json`):
```json
{ "mcpServers": { "olx": { "command": "uv", "args": ["run", "--directory", "/path/to/olx-mcp", "olx-mcp"] } } }
```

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
  mcp_server.py  `olx-mcp` command (mcp SDK 2.x MCPServer)
```

## Status / limitations
- Watch dedup is per local SQLite; views/ratings/seller-reviews are JS-only and unsupported.
- HTML fallback covers search/details; deep category browse is REST-only.
- Category ids: top menu only (18), not the full tree.
