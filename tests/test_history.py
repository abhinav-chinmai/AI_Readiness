from uuid import uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.v2 import chat
from app.core.constants import env
from app.features.response import history
from app.features.response.models import RAGResponse, SourceReference
from app.features.structured_data.service import DatabaseAnswer, SQLPreview
from app.main import app


def test_snapshots_reopen_without_generation(tmp_path, monkeypatch):
    monkeypatch.setattr(env, "DATA_DIR", tmp_path)
    first, second = str(uuid4()), str(uuid4())
    replies = {
        "rag": RAGResponse(query="Leave", answer="Twenty days", sources=[
            SourceReference(id="a", chunk_id="a", source_id=1, document_id="doc",
                            source_file="policy.pdf", page_numbers=[2], score=.9, excerpt="Leave")
        ]),
        "sql": SQLPreview(sql="SELECT 1\nFROM client"),
        "database": DatabaseAnswer(sql="SELECT COUNT(*) FROM client", columns=["count"],
                                   rows=[[7]], truncated=False, answer="Seven", summarized_rows=1),
    }
    calls = []

    def answer(body):
        calls.append(body.mode)
        return replies[body.mode]

    monkeypatch.setattr(chat, "answer", answer)
    with TestClient(app) as client:
        for mode in replies:
            response = client.post("/api/v2/chat", json={
                "question": mode, "conversation_id": second if mode == "sql" else first, "mode": mode
            })
            assert response.status_code == 200
    with TestClient(app) as client:
        recent = client.get("/api/v2/conversations").json()
        assert [item["id"] for item in recent] == [first, second]
        assert recent[0]["title"] == "rag"
        for key, modes in [(first, ["rag", "database"]), (second, ["sql"])]:
            turns = client.get("/api/v2/conversations/" + key).json()
            assert [t["mode"] for t in turns] == modes
            assert [t["response"] for t in turns] == [replies[m].model_dump() for m in modes]
        assert calls == ["rag", "sql", "database"]


def test_out_of_order_and_error(tmp_path, monkeypatch):
    monkeypatch.setattr(env, "DATA_DIR", tmp_path)
    a, b = str(uuid4()), str(uuid4())
    first = history.start(a, "A", "rag")
    other = history.start(b, "B", "sql")
    last = history.start(a, "C", "database")
    history.finish(last, error="C failed")
    assert history.turns(a)[0]["response"] is None
    history.finish(other, error="B failed")
    history.finish(first, error="A failed")
    assert [turn["error"] for turn in history.turns(a)] == ["A failed", "C failed"]
    assert history.turns(b)[0]["error"] == "B failed"

    def fail(body):
        raise HTTPException(503, "Provider unavailable")

    monkeypatch.setattr(chat, "answer", fail)
    with TestClient(app) as client:
        assert client.post("/api/v2/chat", json={"question":"D","conversation_id":b}).status_code == 503
        assert history.turns(b)[-1]["error"] == "Provider unavailable"
