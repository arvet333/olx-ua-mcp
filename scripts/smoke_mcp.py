"""Spawn the MCP server over stdio, initialize, list tools — no network to OLX."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> int:
    params = StdioServerParameters(command=sys.executable,
                                   args=["-m", "olxscraper.mcp_server"],
                                   env={"PYTHONPATH": "src"})
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as s:
            init = await s.initialize()
            tools = await s.list_tools()
            print("server:", init.server_info.name)
            print("tools:", sorted(t.name for t in tools.tools))
            return 0 if len(tools.tools) == 6 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
