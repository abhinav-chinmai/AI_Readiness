from pathlib import Path
import json
from core.constants import env
from experiments.test_chunking import chunk_directory
from src.chat.indexing.embeddings import EmbeddingGenerator
from src.chat.indexing.vector_store import VectorStore


def main():

    data_dir = Path(env.DATA_DIR)

    generator = EmbeddingGenerator()

    store = VectorStore(
        path="./storage/qdrant",
        collection_name="document_chunks",
        dimension=generator.dimension,
    )

    try:
        all_chunks = []

        all_chunks = chunk_directory(data_dir)

        embeddings = generator.embed_documents(all_chunks)

        store.upsert(all_chunks, embeddings)

        while True:

            query = input("\nEnter query: ").strip()

            if query.lower() in {"exit", "quit"}:
                break

            if not query:
                continue

            query_embedding = generator.embed_query(query)

            results = store.search(
                query_embedding=query_embedding,
                top_k=3,
            )

            for rank, result in enumerate(results, start=1):

                chunk = result.chunk

                print(f"\n{'=' * 80}")
                print(f"Rank: {rank}")
                print(f"Score: {result.score:.4f}")
                print(f"Source: {chunk.source_file}")
                print(f"Pages: {chunk.page_numbers}")
                print(f"Headings: {chunk.headings}")
                print(f"{'=' * 80}")

                print(chunk.contextualized_content)

    finally:
        store.close()


if __name__ == "__main__":
    main()