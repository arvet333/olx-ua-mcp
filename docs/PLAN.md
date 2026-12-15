# Plan (from planner, 2026-12-15)

Goal: standalone repo olx-mcp — library + CLI + MCP server over OLX.ua.
Key decision: REST api/v1/offers is primary (full ads in one call); HTML parser fallback only.

Phases: 1 scaffold ✅ · 2 models+fixtures ✅ · 3 REST backend ✅ · 4 policy ✅ · 5 store ✅ ·
6 MCP server ✅ · 7 HTML fallback ✅ (parses verified selectors; deep browse unsupported by design) ·
8 CLI+docs+OpenCode wiring ✅ (live smoke pending cooldown) · 9 review (self-review done; external reviewer recommended).

Validated API facts: filter params without search[...] wrapper; city_id works; links.next is signed;
/api/v1/categories deprecated; single offer = /api/v1/offers/{id}; 403 on bursts = temporary IP backoff.
