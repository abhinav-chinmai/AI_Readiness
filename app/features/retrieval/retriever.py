from __future__ import annotations

from typing import TYPE_CHECKING
from app.features.indexing.models import RetrievalResult

if TYPE_CHECKING:
    from app.providers.ai.sentence_transformers import EmbeddingGenerator
    from app.providers.vector_db.qdrant import VectorStore


class Retriever:

    def __init__(
        self,
        embedding_generator: EmbeddingGenerator,
        vector_store: VectorStore,
    ):
        self.embedding_generator = embedding_generator
        self.vector_store = vector_store

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        score_threshold: float | None = None,
    ) -> list[RetrievalResult]:

        query = query.strip()

        if not query:
            raise ValueError("Query cannot be empty")

        query_embedding = (
            self.embedding_generator.embed_query(query)
        )

        return self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            score_threshold=score_threshold,
        )