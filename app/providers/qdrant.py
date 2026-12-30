from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient, models

from app.features.indexing.models import DocumentChunk, RetrievalResult


class VectorStore:

    def __init__(
        self,
        path: str | Path = "./storage/qdrant",
        collection_name: str = "document_chunks",
        dimension: int = 384,
    ):
        self.collection_name = collection_name
        self.dimension = dimension

        self.client = QdrantClient(path=str(path))

        self._initialize_collection()

    def _initialize_collection(self) -> None:

        if not self.client.collection_exists(
            self.collection_name
        ):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=self.dimension,
                    distance=models.Distance.COSINE,
                ),
            )

    def upsert(
        self,
        chunks: list[DocumentChunk],
        embeddings: np.ndarray,
    ) -> None:

        expected_shape = (len(chunks), self.dimension)

        if embeddings.shape != expected_shape:
            raise ValueError(
                f"Expected {expected_shape}, "
                f"received {embeddings.shape}"
            )

        if not np.isfinite(embeddings).all():
            raise ValueError(
                "Embeddings contain non-finite values"
            )

        if not chunks:
            return

        points = [
            models.PointStruct(
                id=chunk.chunk_id,
                vector=embedding.tolist(),
                payload=chunk.model_dump(mode="json"),
            )
            for chunk, embedding in zip(chunks, embeddings)
        ]

        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True,
        )

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        score_threshold: float | None = None,
    ) -> list[RetrievalResult]:

        if query_embedding.shape != (self.dimension,):
            raise ValueError("Invalid query embedding shape")

        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_embedding.tolist(),
            limit=top_k,
            score_threshold=score_threshold,
            with_payload=True,
            with_vectors=False,
        )

        return [
            RetrievalResult(
                chunk=DocumentChunk.model_validate(
                    point.payload
                ),
                score=point.score,
            )
            for point in response.points
        ]

    def count(self) -> int:

        return self.client.count(
            collection_name=self.collection_name,
            exact=True,
        ).count

    def close(self) -> None:
        self.client.close()