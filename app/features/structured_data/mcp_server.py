"""Local stdio server. No model or general application credentials required."""
import os

from mcp.server.fastmcp import FastMCP
from .policy import Rejected, SCHEMA, checked_sql
from .reader import read_rows

server = FastMCP("Vertex")


@server.tool()
def query_vertex(sql: str) -> dict[str, object]:
    """Run one approved, bounded SELECT over synthetic Vertex tables."""
    try:
        statement = checked_sql(sql)
        host = os.environ.get("MYSQL_HOST")
        if host not in ("localhost", "127.0.0.1", "::1"):
            raise PermissionError()
        config = dict(host=host, port=int(os.environ["MYSQL_PORT"]), database=SCHEMA,
                      user=os.environ["MYSQL_READ_USER"], password=os.environ["MYSQL_READ_PASSWORD"])
        if not config["user"] or not config["password"]:
            raise PermissionError()
        return dict(sql=statement, **read_rows(config, statement))
    except Rejected:
        return {"error": "rejected"}
    except (PermissionError, KeyError):
        return {"error": "reader"}
    except Exception:
        return {"error": "database"}


if __name__ == "__main__":
    server.run(transport="stdio")
