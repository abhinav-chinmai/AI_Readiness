from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.core.constants import env
from app.main import app


def test_preview_uses_schema_only(monkeypatch):
    import llama_index.core as core
    from app.providers.nl_to_sql import llama_index

    for key in ("MYSQL_USER", "MYSQL_PASSWORD", "GEMINI_API_KEY"):
        monkeypatch.setattr(env, key, "fixture")
    monkeypatch.setattr(env, "MYSQL_READ_USER", None)
    monkeypatch.setattr(env, "MYSQL_READ_PASSWORD", None)
    engine = Mock()
    db = Mock()
    db.dialect = "mysql"
    db.get_single_table_info.side_effect = lambda table: f"schema for {table}"
    schema = Mock(return_value=db)
    llm = Mock()
    llm.predict.return_value = "SQLQuery: SELECT COUNT(*) FROM client"
    ai = Mock(return_value=llm)
    monkeypatch.setattr(env, "build_ai", ai)
    monkeypatch.setattr(llama_index, "create_engine", Mock(return_value=engine))
    monkeypatch.setattr(core, "SQLDatabase", schema)
    with TestClient(app) as client:
        res = client.post("/api/v2/chat", json={"mode": "sql", "question": "Count clients"})
    assert res.json() == {"mode": "sql", "sql": "SELECT COUNT(*) FROM client", "executed": False}
    ai.assert_called_once_with("sql", model=None)
    schema.assert_called_once_with(engine, include_tables=list(env.SQL_TABLES), sample_rows_in_table_info=0)
    assert "schema for client" in llm.predict.call_args.kwargs["schema"]
    db.run_sql.assert_not_called()
    engine.connect.assert_not_called()
    engine.dispose.assert_called_once()


def test_unconfigured_preview_does_not_expose_backend(monkeypatch):
    monkeypatch.setattr(env, "MYSQL_READ_USER", None)
    monkeypatch.setattr(env, "MYSQL_READ_PASSWORD", None)
    monkeypatch.setattr(env, "MYSQL_PASSWORD", None)
    with TestClient(app) as client:
        response = client.post("/api/v2/chat", json={"mode": "sql", "question": "Count clients"})
    assert response.status_code == 503
    assert "password" not in response.text.lower()


@pytest.mark.parametrize("setting,method,args", [
    ("AI_PROVIDER", "build_ai", ("response",)),
    ("AI_PROVIDER", "build_ai", ("ingestion",)),
    ("AI_PROVIDER", "build_ai", ("sql",)),
    ("EMBEDDING_PROVIDER", "build_embeddings", ()),
    ("VECTOR_DB_PROVIDER", "build_vector_store", (3,)),
    ("NL_TO_SQL_PROVIDER", "build_sql_generator", ()),
])
def test_unknown_provider_fails_closed(monkeypatch, setting, method, args):
    monkeypatch.setattr(env, setting, "unknown")
    with pytest.raises(ValueError, match=setting):
        getattr(env, method)(*args)
