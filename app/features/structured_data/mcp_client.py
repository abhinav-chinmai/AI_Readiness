import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.core.constants import env


async def query_vertex(sql: str) -> dict:
    reader = env.database_reader()
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "app.features.structured_data.mcp_server"],
        cwd=str(env.ROOT_DIR),
        env={"MYSQL_HOST": reader["host"], "MYSQL_PORT": str(reader["port"]),
             "MYSQL_READ_USER": reader["user"], "MYSQL_READ_PASSWORD": reader["password"]},
    )
    async with asyncio.timeout(30):
        async with stdio_client(params) as streams:
            async with ClientSession(*streams) as session:
                await session.initialize()
                response = await session.call_tool("query_vertex", {"sql": sql})
                if response.isError or not response.structuredContent:
                    raise RuntimeError("MCP query failed")
                return response.structuredContent
