import sqlite3
from contextlib import closing
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient

from app.core.constants import env
from app.features.structured_data import mcp_client, mcp_server
from app.features.structured_data.policy import TABLES, checked_sql, verify_grants
from app.main import app


@pytest.mark.parametrize("sql", [
    "DELETE FROM client", "UPDATE project SET project_budget=0",
    "SELECT client_id FROM client; SELECT project_id FROM project",
    "SELECT * FROM employee", "SELECT user FROM mysql.user",
    "SELECT client_id FROM other.client", "SELECT SLEEP(1) FROM client",
    "SELECT LOAD_FILE('x') FROM office", "SELECT client_id FROM client FOR UPDATE",
    "SELECT client_id FROM client INTO OUTFILE 'x'", "SELECT @@version FROM client",
    "SELECT client_id FROM client /* hint */", "SELECT client_id FROM client UNION SELECT 1",
    "SELECT (SELECT COUNT(*) FROM employee) FROM client",
    "SELECT client_id FROM client JOIN office ON 1=1 JOIN hidden ON 1=1",
])
def test_tool_rejects_before_database(sql, monkeypatch):
    read = Mock()
    monkeypatch.setattr(mcp_server, "read_rows", read)
    assert mcp_server.query_vertex(sql) == {"error": "rejected"}
    read.assert_not_called()


def test_grants():
    account = " TO 'reader'@'localhost'"
    grants = ["GRANT USAGE ON *.*" + account] + [
        "GRANT SELECT ON vertex_organization." + name + account for name in TABLES
    ]
    verify_grants(grants)
    for unsafe in ["GRANT SELECT ON *.*", "GRANT SELECT ON vertex_organization.*",
                   "GRANT INSERT ON vertex_organization.client", "GRANT role",
                   "GRANT SELECT ON vertex_organization.private"]:
        with pytest.raises(PermissionError):
            verify_grants(grants + [unsafe + account])
    with pytest.raises(PermissionError):
        verify_grants(grants[:-1])
    with pytest.raises(PermissionError):
        verify_grants(grants + [grants[1] + " WITH GRANT OPTION"])


def test_seven_table_fixture_and_full_aggregation():
    with closing(sqlite3.connect(":memory:")) as db:
        for name in TABLES:
            db.execute(f"CREATE TABLE {name} (id INTEGER, amount INTEGER)")
            db.executemany(f"INSERT INTO {name} VALUES (?,?)", [(n, n) for n in range(140)])
        joins = " ".join(f"JOIN {name} ON {name}.id=client.id" for name in TABLES[1:])
        sql = checked_sql("SELECT SUM(project.amount) FROM client " + joins)
        assert db.execute(sql).fetchone() == (sum(range(140)),)
        assert len(db.execute(checked_sql("SELECT id FROM project LIMIT 300")).fetchall()) == 101
        assert len(db.execute(checked_sql("SELECT id FROM project LIMIT 5")).fetchall()) == 5


def test_modes_and_bounded_summary(monkeypatch):
    generator = Mock()
    generator.generate.return_value = "SELECT project_id FROM project"
    monkeypatch.setattr(env, "build_sql_generator", Mock(return_value=generator))
    tool = AsyncMock()
    monkeypatch.setattr(mcp_client, "query_vertex", tool)
    ai = Mock()
    ai.complete.return_value.text = "First few project IDs"
    monkeypatch.setattr(env, "build_ai", Mock(return_value=ai))
    with TestClient(app) as client:
        def ask(mode="database"):
            return client.post("/api/v2/chat", json={"mode": mode, "question": "List projects"})
        assert ask("sql").json()["executed"] is False
        tool.assert_not_called()
        result = dict(sql="SELECT project_id FROM project LIMIT 101", columns=["project_id"],
                      rows=[], truncated=False)
        tool.return_value = result
        assert "No matching" in ask().json()["answer"]
        ai.complete.assert_not_called()
        result.update(rows=[[i] for i in range(100)], truncated=True)
        data = ask().json()
        assert data["summarized_rows"] == 10 and data["truncated"]
        prompt = ai.complete.call_args.args[0]
        assert "[9]" in prompt and "[10]" not in prompt and "SELECT" not in prompt
        tool.return_value = {"error": "rejected"}
        assert ask().status_code == 422
        tool.return_value = {"error": "database"}
        assert ask().status_code == 503
