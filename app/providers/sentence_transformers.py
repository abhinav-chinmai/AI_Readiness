import numpy as np
from sentence_transformers import SentenceTransformer

from app.features.indexing.models import DocumentChunk


class EmbeddingGenerator:

    def __init__(
        self,
        model_id: str = "BAAI/bge-small-en-v1.5",
        batch_size: int = 32,
    ):
        self.model_id = model_id
        self.batch_size = batch_size

        self.model = SentenceTransformer(model_id)

    @property
    def dimension(self) -> int:
        return self.model.get_embedding_dimension()

    def embed_documents(
        self,
        chunks: list[DocumentChunk],
    ) -> np.ndarray:

        texts = [
            chunk.contextualized_content
            for chunk in chunks
        ]

        if not texts:
            return np.empty(
                (0, self.dimension),
                dtype=np.float32,
            )

        return self.model.encode(
            texts,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

    def embed_query(self, query: str) -> np.ndarray:

        instruction = (
            "Represent this sentence for searching "
            "relevant passages: "
        )

        return self.model.encode(
            instruction + query,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )