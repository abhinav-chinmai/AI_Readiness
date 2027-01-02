from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import numpy as np
from fastapi.testclient import TestClient

from app.api.v2 import dependencies
from app.features.indexing.models import DocumentChunk
from app.main import app
from app.providers.ai import gemini
from app.providers.vector_db.qdrant import VectorStore


def test_chat_with_temporary_index(tmp_path, monkeypatch):
    store = VectorStore(tmp_path / "chat", dimension=2)
    vector = np.array([1.0, 0.0])
    encoder = Mock()
    encoder.embed_query.return_value = vector
    monkeypatch.setattr(dependencies, "_index", SimpleNamespace(
        vector_store=store, embedding_generator=encoder))
    provider = Mock()
    monkeypatch.setattr(gemini, "GeminiClient", provider)
    generate = provider.return_value.generate
    with TestClient(app) as client:
        def ask(question, mode="rag"):
            return client.post("/api/v2/chat", json={"question": question, "mode": mode})

        assert ask("  ").status_code == 422
        assert ask("test", "hybrid").status_code == 422
        empty = ask("How much leave?").json()
        assert empty["sources"] == [] and "not contain enough" in empty["answer"]
        provider.assert_not_called()

        text = "Annual leave is 20 days."
        chunk = DocumentChunk(chunk_id=str(uuid4()), document_id="doc",
                              source_file="policy.pdf", mime_type="application/pdf",
                              content=text, contextualized_content=text,
                              token_count=5, page_numbers=[4])
        store.upsert([chunk], vector[None, :])
        generate.return_value = "20 days [Source 1]"
        data = ask("  How much leave? ").json()
        assert data["answer"] == "20 days [Source 1]"
        assert text in generate.call_args.kwargs["context"]
        assert generate.call_args.kwargs["query"] == "How much leave?"
        source, = data["sources"]
        assert source["id"] == chunk.chunk_id and source["source_id"] == 1
        assert source["source_file"] == "policy.pdf" and source["page_numbers"] == [4]
        assert source["excerpt"] == text

        generate.return_value = "The documents do not contain enough information."
        assert "not contain enough" in ask("What is the rent?").json()["answer"]
        generate.side_effect = RuntimeError("private details")
        failure = ask("How much leave?")
        assert failure.status_code == 503 and "private details" not in failure.text
