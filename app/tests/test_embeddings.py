from pathlib import Path

import numpy as np

from experiments.test_chunking import chunk_document
from src.chat.indexing.embeddings import EmbeddingGenerator


if __name__ == "__main__":

    file_path = Path("./data/PDF_with_selectable_text.json")

    chunks = chunk_document(file_path)

    generator = EmbeddingGenerator()

    embeddings = generator.embed_documents(chunks)

    print("Total chunks:", len(chunks))
    print("Embedding dimension:", generator.dimension)
    print("Embedding shape:", embeddings.shape)
    print("Embedding dtype:", embeddings.dtype)

    print("\nFirst 10 embedding values:")
    print(embeddings[0][:10])

    print("\nVector norms:")
    print(np.linalg.norm(embeddings, axis=1))

    query = "What are the customer onboarding steps?"

    query_embedding = generator.embed_query(query)

    print("\nQuery embedding shape:")
    print(query_embedding.shape)

    similarities = embeddings @ query_embedding

    print("\nSimilarity scores:")
    print(similarities)