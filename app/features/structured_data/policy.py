"""Closed SQL grammar for the local synthetic Vertex database."""
import re

import sqlglot
from sqlglot import exp
from sqlglot.errors import ErrorLevel

SCHEMA = "vertex_organization"
TABLES = ("client", "project", "employee_project", "employee",
          "department", "job_title", "office")
MAX_ROWS = 100
ALLOWED = set("""
select from table tablealias identifier column alias join where group having order
ordered limit distinct star literal null boolean paren and or not eq neq gt gte
lt lte is in between like add sub mul div neg count sum avg min max round
coalesce lower upper length abs concat
""".split())


class Rejected(ValueError):
    pass


def checked_sql(sql: str) -> str:
    if not 0 < len(sql) <= 8000 or re.search(r"[/][*]|[*]/|--|#|@|\\|\x00", sql):
        raise Rejected()
    try:
        statements = sqlglot.parse(sql, read="mysql", error_level=ErrorLevel.RAISE)
        if len(statements) != 1 or not isinstance(statements[0], exp.Select):
            raise Rejected()
        query = statements[0]
        tables = list(query.find_all(exp.Table))
        if not tables or len(tables) > len(TABLES) or len(query.expressions) > 32:
            raise Rejected()
        for table in tables:
            if (not isinstance(table.this, exp.Identifier) or table.catalog
                    or table.db not in ("", SCHEMA) or table.name not in TABLES):
                raise Rejected()
        for node in query.walk():
            if node.key not in ALLOWED or node.comments:
                raise Rejected()
            if isinstance(node, exp.Select) and node is not query:
                raise Rejected()
            if isinstance(node, exp.Identifier) and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", node.name):
                raise Rejected()
            if isinstance(node, exp.Star) and not isinstance(node.parent, exp.Count):
                raise Rejected()
            if isinstance(node, exp.Column) and (node.catalog or node.db):
                raise Rejected()
            if isinstance(node, exp.Join) and (not node.args.get("on") or node.side not in ("", "LEFT")):
                raise Rejected()
            if isinstance(node, exp.Literal) and (len(node.this) > 256 or "'" in node.this):
                raise Rejected()
        # Cap only the final projection, preserving aggregate inputs and smaller limits.
        limit = query.args.get("limit")
        if limit and not (isinstance(limit.expression, exp.Literal) and limit.expression.is_int):
            raise Rejected()
        if not limit or int(limit.expression.this) > MAX_ROWS + 1:
            query = query.limit(MAX_ROWS + 1)
        return query.sql(dialect="mysql", identify=True, unsupported_level=ErrorLevel.RAISE)
    except Exception as exc:
        raise Rejected() from exc


def verify_grants(grants: list[str]) -> None:
    """Require direct SELECT coverage. Reject roles, grant options and global reads."""
    covered = set()
    for grant in grants:
        match = re.fullmatch(r"GRANT (USAGE|SELECT) ON (\S+) TO [\x60'][^\x60']+[\x60']@[\x60'][^\x60']+[\x60']", grant)
        if not match:
            raise PermissionError()
        privilege, scope = match.groups()
        if privilege == "USAGE" and scope == "*.*":
            continue
        db, _, table = scope.replace(chr(96), "").partition(".")
        if privilege != "SELECT" or db.replace(r"\_", "_") != SCHEMA:
            raise PermissionError()
        if table in TABLES:
            covered.add(table)
        else:
            raise PermissionError()
    if covered != set(TABLES):
        raise PermissionError()
